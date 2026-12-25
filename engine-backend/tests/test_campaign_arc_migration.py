"""R6 Task P3: legacy sidecar migration, atomic format-v2 manual saves, and rollback tests.

Verifies `docs/restructuring/save-compatibility.md` Section 4.3:
- Atomic format-v2 `ManualSave` embedding typed `RegionalSnapshot` under versioned integrity
  `digest` in one `ManualStore.create` SQLite transaction (zero `ArcStore.copy` / `campaign_arcs.sqlite3` writes).
- Atomic `campaign_manual_saves.load_branch` publishing forked `CampaignRecord` + rebound
  `RegionalSnapshot` via P2's `publish_campaign_branch` (zero partial branches on projection,
  join, SQL write, or pre-commit faults; preserves all legacy v1..v13 & fingerprint replay gates).
- Explicit idempotent legacy sidecar migration (`migrate_legacy_arc_sidecar`,
  `import_legacy_sidecar_if_present`, `migrate_all_legacy_arc_sidecars`) covering every row of
  Section 4.3: absent file, absent row, healthy import with provenance, idempotent re-entry,
  corrupt DB/schema/JSON/extra-fields/future-version fail-closed, split-store mismatch fail-closed,
  and pre-/post-commit interruption recovery.
- Listing resilience (`CampaignStore.list_entries`, `ManualStore.summaries`) surfacing explicit
  `unavailable_reason` without crashing or mutating original bytes.
- True multi-process (`sys.executable`) migration/save/branch checks and pre-/post-cutover
  rollback rehearsal via `export_to_legacy_v1_layout`.

All tests run on disposable `tmp_path` directories and never modify `engine-backend/data/` or
S1 baseline fixtures under `tests/fixtures/restructuring/`.
Existing SRD 5.2 consumers are exercised unchanged; see repository `NOTICE`.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sqlite3
import subprocess
import sys
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from adventure import district_state as d
from adventure.campaign import pin
from adventure.campaign_regions import (
    CURRENT_REGION_SCHEMA,
    LEGACY_ARC_SIDECAR_FILENAME,
    RegionalSnapshot,
    RegionMigrationProvenance,
    read_legacy_arc_sidecar_raw,
    read_legacy_arc_sidecar_snapshot,
    validate_legacy_sidecar_consistency,
)
from adventure.campaign_state import CURRENT_SCHEMA, CampaignRecord
from adventure.campaign_store import (
    DB_VERSION_CURRENT,
    DB_VERSION_V1,
    CampaignConflict,
    CampaignStore,
    export_campaigns_to_legacy_v1,
    import_legacy_sidecar_if_present,
    migrate_all_legacy_arc_sidecars,
    migrate_legacy_arc_sidecar,
)
import campaign_api
import campaign_api_models as m
import campaign_arcs
from campaign_arcs import ArcStore, execute_regional_arc_intent, read_authoritative_region
import campaign_manual_saves as manual
from campaign_manual_saves import (
    CURRENT_MANUAL_SAVE_FORMAT,
    LEGACY_MANUAL_SAVE_FORMAT,
    ManualSave,
    ManualStore,
    SaveRequest,
    export_to_legacy_v1_layout,
)
import campaign_packages
import campaign_player
from campaign_player import PlayerCampaignSession, project
from models import CharacterDraft
from persist import JsonStore, set_store
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from storage_records import RecordUnavailable
from test_campaign_api import current
from test_session_runtime import Tab

BACKEND = Path(__file__).resolve().parents[1]
FIXTURES_ROOT = Path(__file__).resolve().parent / "fixtures" / "restructuring"
MANIFEST = json.loads((FIXTURES_ROOT / "manifest.json").read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _db_user_version(path: Path) -> int:
    con = sqlite3.connect(path)
    try:
        return int(con.execute("PRAGMA user_version").fetchone()[0])
    finally:
        con.close()


def _db_tables(path: Path) -> set[str]:
    con = sqlite3.connect(path)
    try:
        rows = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        return {row[0] for row in rows}
    finally:
        con.close()


def _copy_fixture_bundle(fixture_name: str, dst: Path) -> dict[str, str]:
    dst.mkdir(parents=True, exist_ok=True)
    entry = MANIFEST["fixtures"][fixture_name]
    digests: dict[str, str] = {}
    for rel, meta in entry["files"].items():
        src = FIXTURES_ROOT / rel
        target = dst / Path(rel).name
        shutil.copy2(src, target)
        actual = _sha256(target)
        assert actual == meta["sha256"]
        digests[target.name] = actual
    return digests


def _forbid_legacy_arc_writes(monkeypatch: pytest.MonkeyPatch) -> None:
    def _forbidden_put(self, owner_id, record):
        raise AssertionError(f"ArcStore.put must never be called (owner={owner_id})")

    def _forbidden_copy(self, src_owner_id, dst_owner_id):
        raise AssertionError(f"ArcStore.copy must never be called ({src_owner_id} -> {dst_owner_id})")

    monkeypatch.setattr(ArcStore, "put", _forbidden_put)
    monkeypatch.setattr(ArcStore, "copy", _forbidden_copy)


def _make_l5_campaign(
    root: Path,
    *,
    seed: int = 530,
    party_name: str = "P3 Migration Vanguard",
    level: int = 5,
    xp: int = 6500,
    gp: int = 600,
) -> tuple[PlayerCampaignSession, CampaignStore]:
    store = CampaignStore(root)
    ir, catalog, bindings, _ = campaign_packages.package()
    specs = [
        ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    records = {}
    units = {}
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = level
        rec.subclass = subclass
        rec.hp = rec.hp_max = (48 if cls_id == "fighter" else 38) if level == 5 else (76 if cls_id == "fighter" else 62)
        rec.xp = xp
        rec.gold_gp = gp if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            rec.spell_selection = recommended(
                cls_id,
                level=level,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = level
        records[hid] = rec
        unit = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        unit.hp = unit.hp_max = rec.hp_max
        units[hid] = unit
    party = d.Party(records=records, units=units, currency_gp=gp, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name=party_name,
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    return session, store


def _run_subprocess(code: str, *args: str, data_dir: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONHASHSEED": "714"}
    if data_dir is not None:
        env["ENGINE_DATA_DIR"] = str(data_dir)
    return subprocess.run(
        [sys.executable, "-c", code, *args],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )


def _resume_fresh(root: Path, instance_id: str) -> PlayerCampaignSession:
    store = CampaignStore(root)
    ir, catalog, bindings, _ = campaign_packages.package()
    return PlayerCampaignSession.resume(
        store,
        instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )


# ---------------------------------------------------------------------------
# 1. Atomic format-v2 manual saves: write, digest, self-containment & load_branch
# ---------------------------------------------------------------------------


def test_atomic_manual_save_embeds_regional_snapshot_and_never_touches_legacy_sidecar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    _forbid_legacy_arc_writes(monkeypatch)
    session, store = _make_l5_campaign(tmp_path, seed=531)

    # Non-regional format-v2 save keeps version=13 and legacy-compatible 4-element digest.
    non_reg_summary = manual.write(
        session,
        SaveRequest(name="Harbor Quiet Baseline", revision=session.state.revision),
        tmp_path,
    )
    non_reg_save = ManualStore(tmp_path).get(non_reg_summary.id)
    assert non_reg_save.version == CURRENT_SCHEMA == 13
    assert non_reg_save.format_version == CURRENT_MANUAL_SAVE_FORMAT == 2
    assert non_reg_save.regional_snapshot is None
    assert non_reg_save.digest == manual.digest(session, non_reg_save.version)
    assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()

    # Enter Borders, travel to Fishing Island, move to Signal Tower, and light beacon.
    execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
    )
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="travel_regional",
        params={"leg_id": "leg.bm.0913_to_0912"},
        expected_revision=1,
    )
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.signal_tower"},
        expected_revision=2,
    )
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="light_south_signal_tower",
        params={"wait_for_relay": True},
        expected_revision=3,
    )

    reg_summary = manual.write(
        session,
        SaveRequest(name="South Watchtower Beacon Relayed", revision=session.state.revision),
        tmp_path,
    )
    assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()

    reg_save = ManualStore(tmp_path).get(reg_summary.id)
    assert reg_save.version == CURRENT_SCHEMA == 13
    assert reg_save.format_version == CURRENT_MANUAL_SAVE_FORMAT == 2
    assert reg_save.regional_snapshot is not None
    assert reg_save.regional_snapshot.campaign_id == session.instance_id
    assert reg_save.regional_snapshot.revision == session.state.revision == 4
    assert reg_save.regional_snapshot.active_arc == "borders"
    assert reg_save.regional_snapshot.borders is not None
    assert reg_save.regional_snapshot.borders.state.location == "loc.bmb1.signal_tower"
    # Integrity digest covers the embedded RegionalSnapshot (differs from 4-element digest).
    assert reg_save.digest == manual.digest(session, reg_save.version, regional=reg_save.regional_snapshot)
    assert reg_save.digest != manual.digest(session, reg_save.version, regional=None)

    manual_sha_before = _sha256(tmp_path / "campaign_manual_saves.sqlite3")

    # Advance original campaign further to prove branch reload forks at the saved checkpoint.
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.fishing_dock"},
        expected_revision=4,
    )
    assert session.state.revision == 5

    branched, branch_view = manual.load_branch(reg_summary.id, tmp_path, store, campaign_api.dispatch)
    assert branched.instance_id != session.instance_id
    assert branched.party_id != session.party_id
    assert branch_view.revision == 4
    assert branch_view.regional_arcs.active_arc == "borders"
    assert branch_view.regional_arcs.borders is not None
    assert branch_view.regional_arcs.borders.location_id == "loc.bmb1.signal_tower"
    assert any(s.status == "relayed" for s in branch_view.regional_arcs.borders.signals)

    stored_branch_rec, stored_branch_reg = CampaignStore(tmp_path).get_with_region(branched.instance_id)
    assert stored_branch_rec.revision == 4
    assert stored_branch_reg is not None
    assert stored_branch_reg.campaign_id == branched.instance_id
    assert stored_branch_reg.revision == 4
    assert stored_branch_reg.provenance is not None
    assert stored_branch_reg.provenance.source == "manual_save_branch"
    assert stored_branch_reg.provenance.source_owner_id == reg_summary.id
    assert stored_branch_reg.provenance.source_file == "campaign_manual_saves.sqlite3"
    assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()
    assert _sha256(tmp_path / "campaign_manual_saves.sqlite3") == manual_sha_before


@pytest.mark.parametrize(
    "tamper_kind",
    [
        "mutate_region_location",
        "strip_regional_snapshot",
        "inject_region_into_non_regional",
        "downgrade_format_with_region",
        "future_format_version",
        "bool_format_version",
        "future_save_version",
        "future_region_schema",
        "missing_region_top_key",
        "extra_top_level_field",
        "nan_json_constant",
    ],
)
def test_manual_save_v2_tampering_and_unknown_versions_fail_closed_preserving_bytes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tamper_kind: str,
):
    _forbid_legacy_arc_writes(monkeypatch)
    session, store = _make_l5_campaign(tmp_path, seed=532)
    non_reg_summary = manual.write(
        session, SaveRequest(name="Quiet", revision=session.state.revision), tmp_path
    )
    execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
    )
    reg_summary = manual.write(
        session, SaveRequest(name="Borders", revision=session.state.revision), tmp_path
    )

    mstore = ManualStore(tmp_path)
    target_id = non_reg_summary.id if tamper_kind == "inject_region_into_non_regional" else reg_summary.id
    raw_reg = json.loads(mstore.get(reg_summary.id).model_dump_json())
    raw_target = json.loads(mstore.get(target_id).model_dump_json())

    if tamper_kind == "mutate_region_location":
        raw_target["regional_snapshot"]["borders"]["state"]["location"] = "loc.bmb1.fishing_dock"
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "strip_regional_snapshot":
        raw_target["regional_snapshot"] = None
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "inject_region_into_non_regional":
        injected = deepcopy(raw_reg["regional_snapshot"])
        injected["revision"] = 0
        raw_target["regional_snapshot"] = injected
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "downgrade_format_with_region":
        raw_target["format_version"] = 1
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "future_format_version":
        raw_target["format_version"] = 3
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "bool_format_version":
        raw_target["format_version"] = True
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "future_save_version":
        raw_target["version"] = 14
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "future_region_schema":
        raw_target["regional_snapshot"]["schema_version"] = CURRENT_REGION_SCHEMA + 1
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "missing_region_top_key":
        del raw_target["regional_snapshot"]["provenance"]
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "extra_top_level_field":
        raw_target["unexpected_field"] = "rogue"
        tampered_text = json.dumps(raw_target)
    elif tamper_kind == "nan_json_constant":
        tampered_text = json.dumps(raw_target).replace('"version": 13', '"version": NaN', 1)
    else:
        raise AssertionError(tamper_kind)

    with sqlite3.connect(mstore.path) as db:
        db.execute("UPDATE saves SET payload=? WHERE id=?", (tampered_text, target_id))

    campaigns_before = _sha256(tmp_path / "campaigns.sqlite3")
    manual_before = _sha256(mstore.path)
    count_before = len(store.list_records())

    with pytest.raises(ValueError):
        manual.load_branch(target_id, tmp_path, store, campaign_api.dispatch)

    # Zero branches created; both SQLite files byte-identical.
    assert len(store.list_records()) == count_before
    assert _sha256(tmp_path / "campaigns.sqlite3") == campaigns_before
    assert _sha256(mstore.path) == manual_before

    # summaries() remains available without crashing and surfaces damage on schema-invalid saves.
    summaries = {row.id: row for row in ManualStore(tmp_path).summaries()}
    assert target_id in summaries
    if tamper_kind in {
        "downgrade_format_with_region",
        "future_format_version",
        "bool_format_version",
        "future_save_version",
        "future_region_schema",
        "missing_region_top_key",
        "extra_top_level_field",
        "nan_json_constant",
    }:
        assert summaries[target_id].unavailable_reason is not None


def test_manual_save_v2_is_self_contained_and_ignores_corrupt_sidecar_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    _forbid_legacy_arc_writes(monkeypatch)
    src_root = tmp_path / "src"
    dst_root = tmp_path / "dst"
    session, _ = _make_l5_campaign(src_root, seed=533)
    execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
    )
    summary = manual.write(
        session, SaveRequest(name="Self-Contained V2", revision=session.state.revision), src_root
    )

    # Drop corrupt legacy campaign_arcs.sqlite3 bytes right next to the v2 manual save!
    corrupt_sidecar = src_root / LEGACY_ARC_SIDECAR_FILENAME
    corrupt_sidecar.write_bytes(b"NOT A SQLITE DATABASE - CORRUPT BYTES")
    corrupt_sha = _sha256(corrupt_sidecar)

    # summaries() reports v2 save healthy because v2 never consults campaign_arcs.sqlite3.
    summaries = {row.id: row for row in ManualStore(src_root).summaries()}
    assert summaries[summary.id].unavailable_reason is None
    assert summaries[summary.id].name == "Self-Contained V2"

    # Loading the v2 save into a clean target CampaignStore succeeds without reading the sidecar!
    dst_store = CampaignStore(dst_root)
    branched, view = manual.load_branch(summary.id, src_root, dst_store, campaign_api.dispatch)
    assert view.regional_arcs.active_arc == "borders"
    assert dst_store.get_region(branched.instance_id) is not None
    assert _sha256(corrupt_sidecar) == corrupt_sha
    assert not (dst_root / LEGACY_ARC_SIDECAR_FILENAME).exists()


@pytest.mark.parametrize("fault", ["write", "commit"])
def test_manual_save_write_fault_injection_rolls_back_atomically(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
):
    _forbid_legacy_arc_writes(monkeypatch)
    session, _ = _make_l5_campaign(tmp_path, seed=534)
    execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
    )
    campaigns_sha_before = _sha256(tmp_path / "campaigns.sqlite3")

    if fault == "write":
        monkeypatch.setattr(
            ManualStore,
            "_write",
            lambda self, db, save, payload: (_ for _ in ()).throw(OSError("injected manual write failure")),
        )
    else:
        monkeypatch.setattr(
            ManualStore,
            "_commit",
            lambda self, db: (_ for _ in ()).throw(OSError("injected manual commit failure")),
        )

    with pytest.raises(OSError, match="injected manual"):
        manual.write(session, SaveRequest(name="Must Roll Back", revision=session.state.revision), tmp_path)

    monkeypatch.undo()
    _forbid_legacy_arc_writes(monkeypatch)
    assert ManualStore(tmp_path).summaries() == []
    assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()
    assert _sha256(tmp_path / "campaigns.sqlite3") == campaigns_sha_before

    # Clean retry writes exactly one atomic save.
    summary = manual.write(session, SaveRequest(name="Clean Retry", revision=session.state.revision), tmp_path)
    assert [row.id for row in ManualStore(tmp_path).summaries()] == [summary.id]
    assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()


@pytest.mark.parametrize("source_kind", ["v2_embedded", "v1_legacy_sidecar"])
@pytest.mark.parametrize("fault", ["projection", "join", "write", "write_region", "commit"])
def test_manual_save_load_branch_fault_injection_leaves_zero_partial_branches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    source_kind: str,
    fault: str,
):
    _forbid_legacy_arc_writes(monkeypatch)
    if source_kind == "v2_embedded":
        session, store = _make_l5_campaign(tmp_path, seed=535)
        execute_regional_arc_intent(
            session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
        )
        save_id = manual.write(
            session, SaveRequest(name="Atomic V2 Branch Fault", revision=session.state.revision), tmp_path
        ).id
        arcs_before = None
    else:
        digests = _copy_fixture_bundle("regional_borders", tmp_path)
        save_id = MANIFEST["fixtures"]["regional_borders"]["ids"]["manual_save_id"]
        store = CampaignStore(tmp_path)
        arcs_before = digests[LEGACY_ARC_SIDECAR_FILENAME]

    manual_before = _sha256(tmp_path / "campaign_manual_saves.sqlite3")
    records_before = store.list_records()
    db_version_before = _db_user_version(tmp_path / "campaigns.sqlite3")

    join_fn = None
    if fault == "projection":
        monkeypatch.setattr(
            campaign_player,
            "project",
            lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("injected branch projection failure")),
        )
        expected_exc: type[Exception] = RuntimeError
    elif fault == "join":
        def fail_join(instance_id, *, campaign_store):
            raise RuntimeError("injected district join failure")

        join_fn = fail_join
        expected_exc = RuntimeError
    elif fault == "write":
        monkeypatch.setattr(
            CampaignStore,
            "_write",
            lambda self, conn, rec, exp: (_ for _ in ()).throw(OSError("injected campaigns write failure")),
        )
        expected_exc = OSError
    elif fault == "write_region":
        monkeypatch.setattr(
            CampaignStore,
            "_write_region",
            lambda self, conn, reg, exp: (_ for _ in ()).throw(OSError("injected campaign_regions write failure")),
        )
        expected_exc = OSError
    elif fault == "commit":
        monkeypatch.setattr(
            CampaignStore,
            "_commit",
            lambda self, conn: (_ for _ in ()).throw(OSError("injected branch commit failure")),
        )
        expected_exc = OSError
    else:
        raise AssertionError(fault)

    with pytest.raises(expected_exc, match="injected"):
        manual.load_branch(save_id, tmp_path, store, campaign_api.dispatch, join_registered=join_fn)

    monkeypatch.undo()
    _forbid_legacy_arc_writes(monkeypatch)

    # Zero half-created branches, zero orphan regional rows, original files byte-identical!
    reopened_store = CampaignStore(tmp_path)
    assert reopened_store.list_records() == records_before
    assert _db_user_version(tmp_path / "campaigns.sqlite3") == db_version_before
    assert _sha256(tmp_path / "campaign_manual_saves.sqlite3") == manual_before
    if arcs_before is None:
        assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()
    else:
        assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == arcs_before

    # Retrying once after fault clears publishes one complete branch atomically!
    branched, view = manual.load_branch(save_id, tmp_path, reopened_store, campaign_api.dispatch)
    assert len(CampaignStore(tmp_path).list_records()) == len(records_before) + 1
    assert view.regional_arcs.active_arc == "borders"
    assert CampaignStore(tmp_path).get_region(branched.instance_id) is not None
    assert _sha256(tmp_path / "campaign_manual_saves.sqlite3") == manual_before
    if arcs_before is None:
        assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()
    else:
        assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == arcs_before


def test_load_branch_preserves_and_realigns_region_when_join_registered_advances_revision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    _forbid_legacy_arc_writes(monkeypatch)
    # Create a campaign missing the newest district (botanical) so join_registered actually upgrades it!
    store = CampaignStore(tmp_path)
    ir, catalog, bindings, _ = campaign_packages.package()
    partial_districts = [
        p for p in campaign_packages.registered_districts() if p.id != "blackmarsh_botanical"
    ]
    specs = [
        ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    records = {}
    units = {}
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = 5
        rec.subclass = subclass
        rec.hp = rec.hp_max = 48 if cls_id == "fighter" else 38
        rec.xp = 6500
        rec.gold_gp = 600 if idx == 0 else 0
        records[hid] = rec
        u = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        u.hp = u.hp_max = rec.hp_max
        units[hid] = u
    party = d.Party(records=records, units=units, currency_gp=600, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="Join+Region Vanguard",
        districts=partial_districts,
        rng=random.Random(536),
    )
    execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
    )
    assert session.state.revision == 1
    save_summary = manual.write(
        session, SaveRequest(name="Pre-Join Borders", revision=session.state.revision), tmp_path
    )

    branched, view = manual.load_branch(
        save_summary.id,
        tmp_path,
        store,
        campaign_api.dispatch,
        join_registered=campaign_api.join_registered,
    )
    # join_registered appended blackmarsh_botanical and bumped revision from 1 -> 2!
    rec_after, reg_after = CampaignStore(tmp_path).get_with_region(branched.instance_id)
    assert rec_after.revision == 2
    assert "blackmarsh_botanical" in [p.id for p in rec_after.packages]
    assert reg_after is not None
    assert reg_after.campaign_id == branched.instance_id
    assert reg_after.revision == 2
    assert reg_after.active_arc == "borders"
    assert view.revision == 2
    assert view.regional_arcs.active_arc == "borders"
    assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()


# ---------------------------------------------------------------------------
# 2. Explicit idempotent legacy sidecar migration (Section 4.3 matrix)
# ---------------------------------------------------------------------------


def test_legacy_sidecar_absent_and_missing_owner_row_are_clean_noops(tmp_path: Path):
    session, store = _make_l5_campaign(tmp_path, seed=537)
    cid = session.instance_id

    # Case 1: campaign_arcs.sqlite3 file absent.
    assert import_legacy_sidecar_if_present(tmp_path, store, cid) is None
    outcome_absent = migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    assert outcome_absent.status == "absent"
    assert outcome_absent.region is None
    assert not (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).exists()

    # Case 2: campaign_arcs.sqlite3 present with valid arc_states table, but no row for cid.
    sidecar = tmp_path / LEGACY_ARC_SIDECAR_FILENAME
    with sqlite3.connect(sidecar) as db:
        db.execute("CREATE TABLE arc_states (owner_id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        db.execute(
            "INSERT INTO arc_states (owner_id, payload) VALUES (?, ?)",
            (str(uuid4()), json.dumps({"active_arc": "none"})),
        )
    sidecar_sha = _sha256(sidecar)

    assert import_legacy_sidecar_if_present(tmp_path, store, cid) is None
    outcome_missing = migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    assert outcome_missing.status == "absent"
    assert outcome_missing.region is None
    assert store.get_region(cid) is None
    assert _sha256(sidecar) == sidecar_sha


@pytest.mark.parametrize(
    ("bundle_name", "expected_arc"),
    [
        ("regional_borders", "borders"),
        ("regional_smoking_bay", "smoking_bay"),
        ("regional_vasan", "vasan"),
    ],
)
def test_legacy_sidecar_healthy_s1_bundles_import_once_and_reentry_is_idempotent(
    tmp_path: Path,
    bundle_name: str,
    expected_arc: str,
):
    digests = _copy_fixture_bundle(bundle_name, tmp_path)
    entry = MANIFEST["fixtures"][bundle_name]
    cid = entry["ids"]["campaign_id"]

    assert _db_user_version(tmp_path / "campaigns.sqlite3") == DB_VERSION_V1
    store = CampaignStore(tmp_path)
    assert store.get_region(cid) is None

    # First migration imports atomically, upgrades DB v1 -> v2, records provenance, preserves sidecar.
    outcome = migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    assert outcome.status == "imported"
    assert outcome.region is not None
    assert outcome.region.active_arc == expected_arc
    assert outcome.region.provenance == RegionMigrationProvenance(
        source="legacy_arc_sidecar",
        source_owner_id=cid,
        source_file=LEGACY_ARC_SIDECAR_FILENAME,
        source_sha256=digests[LEGACY_ARC_SIDECAR_FILENAME],
        imported_at_revision=outcome.revision,
    )
    assert _db_user_version(tmp_path / "campaigns.sqlite3") == DB_VERSION_CURRENT
    assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == digests[LEGACY_ARC_SIDECAR_FILENAME]
    assert _sha256(tmp_path / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]

    # Immediate re-entry is a strict idempotent no-op.
    assert import_legacy_sidecar_if_present(tmp_path, store, cid) is None
    repeat = migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    assert repeat.status == "already_imported"
    assert repeat.region == outcome.region

    # Advance imported campaign to newer revision & regional progress, then re-run migration:
    # stale sidecar bytes MUST NEVER clobber newer post-import progress!
    rec, reg = store.get_with_region(cid)
    assert reg is not None
    newer_rec = rec.model_copy(deep=True)
    newer_rec.revision += 1
    newer_rec.snapshot.state.revision += 1
    newer_rec.snapshot.state.elapsed_rounds += 60
    newer_reg = reg.with_revision(newer_rec.revision)
    newer_reg.messages.borders.append("Post-import progress marker")
    # Only a parked arc may lag the owner. An active split would be unreadable
    # on the very next quiet save, even though its revision matches.
    with pytest.raises(CampaignConflict):
        store.put_with_region(newer_rec, newer_reg, expected_revision=rec.revision)
    assert CampaignStore(tmp_path).get_with_region(cid) == (rec, reg)
    newer_reg.active_arc = "none"
    store.put_with_region(newer_rec, newer_reg, expected_revision=rec.revision)

    assert import_legacy_sidecar_if_present(tmp_path, store, cid) is None
    post_repeat = migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    assert post_repeat.status == "already_imported"
    assert post_repeat.revision == newer_rec.revision
    assert post_repeat.region == newer_reg
    assert "Post-import progress marker" in store.get_region(cid).messages.borders
    assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == digests[LEGACY_ARC_SIDECAR_FILENAME]

    # Even if the abandoned legacy sidecar file is damaged AFTER import, campaigns.sqlite3 stays authoritative!
    (tmp_path / LEGACY_ARC_SIDECAR_FILENAME).write_bytes(b"DAMAGED_POST_IMPORT_SIDECAR")
    assert CampaignStore(tmp_path).get_with_region(cid) == (newer_rec, newer_reg)
    entries = {e.id: e for e in CampaignStore(tmp_path).list_entries()}
    assert entries[cid].record == newer_rec and entries[cid].unavailable_reason is None


@pytest.mark.parametrize(
    "corruption_mode",
    [
        "truncated_non_sqlite",
        "unsupported_db_user_version",
        "missing_arc_states_table",
        "damaged_arc_states_schema",
        "invalid_json",
        "nan_json_constant",
        "unknown_extra_field",
        "active_arc_missing_state",
        "malformed_inner_borders_json",
        "unsupported_future_inner_legacy_schema",
        "borders_slice_state_mismatch",
        "smoking_bay_slice_unlocked_mismatch",
    ],
)
def test_legacy_sidecar_corrupt_db_and_rows_fail_closed_preserving_all_files(
    tmp_path: Path,
    corruption_mode: str,
):
    _copy_fixture_bundle("regional_borders", tmp_path)
    entry = MANIFEST["fixtures"]["regional_borders"]
    cid = entry["ids"]["campaign_id"]
    save_id = entry["ids"]["manual_save_id"]

    # Add a second sibling campaign ALREADY imported into campaigns.sqlite3 (v2) to verify
    # list_entries keeps already-imported campaigns available even if campaign_arcs.sqlite3 is damaged.
    sibling_session, store = _make_l5_campaign(tmp_path, seed=538, party_name="Already Imported Sibling")
    execute_regional_arc_intent(
        sibling_session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
    )
    sibling_id = sibling_session.instance_id

    sidecar = tmp_path / LEGACY_ARC_SIDECAR_FILENAME

    if corruption_mode == "truncated_non_sqlite":
        sidecar.write_bytes(b"SQLite format 3\x00truncated_corrupt_bytes")
    elif corruption_mode == "unsupported_db_user_version":
        with sqlite3.connect(sidecar) as db:
            db.execute("PRAGMA user_version = 7")
    elif corruption_mode == "missing_arc_states_table":
        sidecar.unlink()
        with sqlite3.connect(sidecar) as db:
            db.execute("CREATE TABLE other_table (k TEXT PRIMARY KEY, v TEXT)")
    elif corruption_mode == "damaged_arc_states_schema":
        sidecar.unlink()
        with sqlite3.connect(sidecar) as db:
            db.execute("CREATE TABLE arc_states (wrong_id TEXT PRIMARY KEY, blob_data BLOB)")
    else:
        with sqlite3.connect(sidecar) as db:
            orig_raw = db.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0]
        orig = json.loads(orig_raw)
        if corruption_mode == "invalid_json":
            bad_payload = "{unterminated"
        elif corruption_mode == "nan_json_constant":
            bad_payload = '{"active_arc":"none","extra":NaN}'
        elif corruption_mode == "unknown_extra_field":
            orig["unknown_extra_key"] = 123
            bad_payload = json.dumps(orig)
        elif corruption_mode == "active_arc_missing_state":
            bad_payload = json.dumps({"active_arc": "borders"})
        elif corruption_mode == "malformed_inner_borders_json":
            orig["borders_json"] = "{corrupt_inner_json"
            bad_payload = json.dumps(orig)
        elif corruption_mode == "unsupported_future_inner_legacy_schema":
            bad_payload = json.dumps({
                "active_arc": "legacy",
                "legacy_json": json.dumps({"schema_version": 99, "package_id": "blackmarsh_legacy_slice1", "legacy_state": {}}),
            })
        elif corruption_mode == "borders_slice_state_mismatch":
            inner = json.loads(orig["borders_json"])
            inner["sigrun_dispatch_accepted"] = True  # Slice-2 field inside Slice-1 state
            orig["borders_slice"] = "slice1"
            orig["borders_json"] = json.dumps(inner)
            bad_payload = json.dumps(orig)
        elif corruption_mode == "smoking_bay_slice_unlocked_mismatch":
            sb_src = FIXTURES_ROOT / "regional_smoking_bay" / LEGACY_ARC_SIDECAR_FILENAME
            with sqlite3.connect(sb_src) as sdb:
                sb_row = json.loads(sdb.execute("SELECT payload FROM arc_states LIMIT 1").fetchone()[0])
            sb_inner = json.loads(sb_row["smoking_bay_json"])
            sb_inner["slice_unlocked"] = 2
            sb_row["smoking_bay_slice"] = "slice1"
            sb_row["smoking_bay_json"] = json.dumps(sb_inner)
            bad_payload = json.dumps(sb_row)
        else:
            raise AssertionError(corruption_mode)

        with sqlite3.connect(sidecar) as db:
            db.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (bad_payload, cid))
            db.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (bad_payload, save_id))

    campaigns_before = _sha256(tmp_path / "campaigns.sqlite3")
    arcs_before = _sha256(sidecar)
    manual_before = _sha256(tmp_path / "campaign_manual_saves.sqlite3")

    # Every direct read, migration, and legacy manual load MUST fail closed with RecordUnavailable!
    with pytest.raises(RecordUnavailable, match="preserved"):
        migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    with pytest.raises(RecordUnavailable, match="preserved"):
        import_legacy_sidecar_if_present(tmp_path, store, cid)
    with pytest.raises(RecordUnavailable, match="preserved"):
        store.get(cid)
    with pytest.raises(RecordUnavailable, match="preserved"):
        manual.load_branch(save_id, tmp_path, store, campaign_api.dispatch)

    # Listing endpoints remain available and surface explicit unavailable_reason!
    entries = {e.id: e for e in store.list_entries()}
    assert entries[cid].record is None and entries[cid].unavailable_reason is not None
    assert entries[sibling_id].record is not None and entries[sibling_id].unavailable_reason is None

    summaries = {s.id: s for s in ManualStore(tmp_path).summaries()}
    assert save_id in summaries and summaries[save_id].unavailable_reason is not None

    # ALL original files stay 100% SHA-256 byte-identical!
    assert _sha256(tmp_path / "campaigns.sqlite3") == campaigns_before
    assert _sha256(sidecar) == arcs_before
    assert _sha256(tmp_path / "campaign_manual_saves.sqlite3") == manual_before


@pytest.mark.parametrize(
    ("bundle_name", "mismatch_kind"),
    [
        ("regional_borders", "elapsed_drift"),
        ("regional_borders", "gp_drift"),
        ("regional_borders", "signal_drift"),
        ("regional_borders", "clock_drift"),
        ("regional_borders", "parked_arc_ahead"),
        ("regional_borders", "uninitialized_k1_k3"),
        ("regional_smoking_bay", "elapsed_drift"),
        ("regional_vasan", "elapsed_drift"),
    ],
)
def test_legacy_sidecar_split_store_mismatch_fails_closed_preserving_all_files(
    tmp_path: Path,
    bundle_name: str,
    mismatch_kind: str,
):
    _copy_fixture_bundle(bundle_name, tmp_path)
    entry = MANIFEST["fixtures"][bundle_name]
    cid = entry["ids"]["campaign_id"]
    save_id = entry["ids"]["manual_save_id"]

    campaigns_db = tmp_path / "campaigns.sqlite3"
    sidecar = tmp_path / LEGACY_ARC_SIDECAR_FILENAME
    manual_db = tmp_path / "campaign_manual_saves.sqlite3"

    with sqlite3.connect(campaigns_db) as db:
        raw_campaign = json.loads(db.execute("SELECT payload FROM campaigns WHERE id=?", (cid,)).fetchone()[0])
    with sqlite3.connect(sidecar) as adb:
        raw_arc = json.loads(adb.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0])

    state = raw_campaign["snapshot"]["state"]
    if mismatch_kind == "elapsed_drift":
        # Simulate pre-P2 crash where campaigns.sqlite3 committed +1200 rounds while sidecar did not!
        state["elapsed_rounds"] += 1200
    elif mismatch_kind == "gp_drift":
        state["party"]["currency_gp"] += 50
    elif mismatch_kind == "signal_drift":
        state["k3_travel"]["signals"]["signal.bm.0912.south_tower"]["status"] = "unlit"
    elif mismatch_kind == "clock_drift":
        state["k3_travel"]["clocks"]["clock.bm.0912.raider_watch"]["elapsed_rounds"] += 120
    elif mismatch_kind == "parked_arc_ahead":
        raw_arc["active_arc"] = "none"
        borders_inner = json.loads(raw_arc["borders_json"])
        borders_inner["elapsed_rounds"] = state["elapsed_rounds"] + 600
        raw_arc["borders_json"] = json.dumps(borders_inner)
    elif mismatch_kind == "uninitialized_k1_k3":
        state["k1_factions"]["standings"] = {}
        state["k3_travel"]["clocks"] = {}
    else:
        raise AssertionError(mismatch_kind)

    with sqlite3.connect(campaigns_db) as db:
        db.execute("UPDATE campaigns SET payload=? WHERE id=?", (json.dumps(raw_campaign), cid))
    with sqlite3.connect(sidecar) as adb:
        adb.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(raw_arc), cid))
        if mismatch_kind == "parked_arc_ahead":
            adb.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(raw_arc), save_id))

    campaigns_before = _sha256(campaigns_db)
    arcs_before = _sha256(sidecar)
    manual_before = _sha256(manual_db)

    store = CampaignStore(tmp_path)
    with pytest.raises(RecordUnavailable, match="disagrees with campaign record"):
        migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    with pytest.raises(RecordUnavailable, match="disagrees with campaign record"):
        store.get(cid)
    entries = {e.id: e for e in store.list_entries()}
    assert entries[cid].record is None and "disagrees with campaign record" in (entries[cid].unavailable_reason or "")

    if mismatch_kind == "parked_arc_ahead":
        with pytest.raises(RecordUnavailable, match="disagrees with campaign record"):
            manual.load_branch(save_id, tmp_path, store, campaign_api.dispatch)

    assert _sha256(campaigns_db) == campaigns_before
    assert _sha256(sidecar) == arcs_before
    assert _sha256(manual_db) == manual_before


def test_legitimately_parked_legacy_sidecar_imports_cleanly_after_castle_exploration(tmp_path: Path):
    """Returning to Castle Blackmarsh (`active_arc='none'`) and elapsing time is NOT a split mismatch."""
    _copy_fixture_bundle("regional_borders", tmp_path)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]

    with sqlite3.connect(tmp_path / "campaigns.sqlite3") as db:
        raw_campaign = json.loads(db.execute("SELECT payload FROM campaigns WHERE id=?", (cid,)).fetchone()[0])
    with sqlite3.connect(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) as adb:
        raw_arc = json.loads(adb.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0])

    # Party returned to Castle Blackmarsh (active_arc='none') and spent 600 rounds / 10 gp there.
    raw_arc["active_arc"] = "none"
    raw_campaign["snapshot"]["state"]["elapsed_rounds"] += 600
    raw_campaign["snapshot"]["state"]["party"]["currency_gp"] -= 10
    with sqlite3.connect(tmp_path / "campaigns.sqlite3") as db:
        db.execute("UPDATE campaigns SET payload=? WHERE id=?", (json.dumps(raw_campaign), cid))
    with sqlite3.connect(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) as adb:
        adb.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(raw_arc), cid))

    arcs_sha = _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME)
    outcome = migrate_legacy_arc_sidecar(tmp_path, cid)
    assert outcome.status == "imported"
    assert outcome.region is not None
    assert outcome.region.active_arc == "none"
    assert outcome.region.borders is not None
    assert outcome.region.borders.state.location == "loc.bmb1.signal_tower"
    assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == arcs_sha


@pytest.mark.parametrize("fault_seam", ["_write_region", "_commit"])
def test_legacy_sidecar_interruption_before_and_after_commit_recovers_cleanly(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault_seam: str,
):
    digests = _copy_fixture_bundle("regional_borders", tmp_path)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    store = CampaignStore(tmp_path)

    # Interruption BEFORE commit rolls back both DB upgrade and regional row cleanly.
    monkeypatch.setattr(
        store,
        fault_seam,
        lambda *a, **kw: (_ for _ in ()).throw(OSError(f"injected crash at {fault_seam}")),
    )
    with pytest.raises(OSError, match="injected crash"):
        migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)

    monkeypatch.undo()
    assert _db_user_version(tmp_path / "campaigns.sqlite3") == DB_VERSION_V1
    assert _db_tables(tmp_path / "campaigns.sqlite3") == {"campaigns"}
    assert store.get_region(cid) is None
    assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == digests[LEGACY_ARC_SIDECAR_FILENAME]

    # Retry succeeds ONCE and upgrades v1 -> v2 atomically.
    first_ok = migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    assert first_ok.status == "imported"
    assert _db_user_version(tmp_path / "campaigns.sqlite3") == DB_VERSION_CURRENT
    rec_after_first, reg_after_first = CampaignStore(tmp_path).get_with_region(cid)

    # Interruption AFTER commit (caller lost ack and retries): strictly idempotent!
    retry_after = migrate_legacy_arc_sidecar(tmp_path, cid, campaign_store=store)
    assert retry_after.status == "already_imported"
    assert CampaignStore(tmp_path).get_with_region(cid) == (rec_after_first, reg_after_first)
    assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == digests[LEGACY_ARC_SIDECAR_FILENAME]


# ---------------------------------------------------------------------------
# 3. True multi-process migration, format-v2 manual save, and branch reload
# ---------------------------------------------------------------------------


def test_multiprocess_legacy_import_v2_manual_save_and_branch_reload(tmp_path: Path):
    digests = _copy_fixture_bundle("regional_borders", tmp_path)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]

    # Process 1: import legacy sidecar, resume, advance Borders, write atomic format-v2 manual save.
    proc1_code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore, migrate_all_legacy_arc_sidecars
from campaign_arcs import execute_regional_arc_intent
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession

root = Path(sys.argv[1])
cid = sys.argv[2]
outcomes = migrate_all_legacy_arc_sidecars(root)
assert len(outcomes) == 1 and outcomes[0].status == 'imported'

store = CampaignStore(root)
ir, catalog, bindings, _ = campaign_packages.package()
session = PlayerCampaignSession.resume(
    store, cid, ir, catalog=catalog, bindings=bindings, districts=campaign_packages.readable_districts()
)
execute_regional_arc_intent(
    session, arc='borders', method='move_local', params={'destination': 'loc.bmb1.fishing_dock'},
    expected_revision=session.state.revision,
)
summary = manual.write(session, manual.SaveRequest(name='Post-Import Subproc V2', revision=session.state.revision), root)
save = manual.ManualStore(root).get(summary.id)
print(json.dumps({
    'save_id': summary.id,
    'format_version': save.format_version,
    'revision': session.state.revision,
    'location': save.regional_snapshot.borders.state.location,
}))
"""
    p1 = _run_subprocess(proc1_code, str(tmp_path), cid, data_dir=tmp_path)
    assert p1.returncode == 0, p1.stderr
    out1 = json.loads(p1.stdout)
    assert out1["format_version"] == CURRENT_MANUAL_SAVE_FORMAT == 2
    assert out1["location"] == "loc.bmb1.fishing_dock"
    assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == digests[LEGACY_ARC_SIDECAR_FILENAME]

    manual_sha_after_p1 = _sha256(tmp_path / "campaign_manual_saves.sqlite3")

    # Process 2: fresh process loads format-v2 manual save into a branch and verifies idempotent re-migration.
    proc2_code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore, migrate_legacy_arc_sidecar
import campaign_api
import campaign_manual_saves as manual

root = Path(sys.argv[1])
cid = sys.argv[2]
save_id = sys.argv[3]
store = CampaignStore(root)
recheck = migrate_legacy_arc_sidecar(root, cid, campaign_store=store)
assert recheck.status == 'already_imported'
branched, view = manual.load_branch(save_id, root, store, campaign_api.dispatch)
reg = store.get_region(branched.instance_id)
print(json.dumps({
    'branch_id': branched.instance_id,
    'revision': view.revision,
    'active_arc': view.regional_arcs.active_arc,
    'location': view.regional_arcs.borders.location_id,
    'provenance_source': reg.provenance.source if reg and reg.provenance else None,
    'orig_location': store.get_region(cid).borders.state.location,
}))
"""
    p2 = _run_subprocess(proc2_code, str(tmp_path), cid, out1["save_id"], data_dir=tmp_path)
    assert p2.returncode == 0, p2.stderr
    out2 = json.loads(p2.stdout)
    assert out2["branch_id"] != cid
    assert out2["revision"] == out1["revision"]
    assert out2["active_arc"] == "borders"
    assert out2["location"] == "loc.bmb1.fishing_dock"
    assert out2["provenance_source"] == "manual_save_branch"
    assert out2["orig_location"] == "loc.bmb1.fishing_dock"
    assert _sha256(tmp_path / "campaign_manual_saves.sqlite3") == manual_sha_after_p1
    assert _sha256(tmp_path / LEGACY_ARC_SIDECAR_FILENAME) == digests[LEGACY_ARC_SIDECAR_FILENAME]


# ---------------------------------------------------------------------------
# 4. Rollback rehearsal: pre-cutover rollback & post-write reverse exporter
# ---------------------------------------------------------------------------


def test_rollback_rehearsal_pre_cutover_and_post_write_reverse_export(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    # ---- Part A: Pre-cutover rollback rehearsal ----
    pre_root = tmp_path / "pre_cutover"
    digests = _copy_fixture_bundle("regional_borders", pre_root)
    cid_legacy = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    save_legacy_id = MANIFEST["fixtures"]["regional_borders"]["ids"]["manual_save_id"]

    pre_store = CampaignStore(pre_root)
    assert pre_store.get(cid_legacy).id == cid_legacy
    assert len(pre_store.list_entries()) == 1
    assert len(ManualStore(pre_root).summaries()) == 1
    # Abort migration right before commit -> all 3 legacy SQLite files remain byte-identical!
    monkeypatch.setattr(pre_store, "_commit", lambda conn: (_ for _ in ()).throw(OSError("aborted cutover")))
    with pytest.raises(OSError, match="aborted cutover"):
        migrate_legacy_arc_sidecar(pre_root, cid_legacy, campaign_store=pre_store)
    monkeypatch.undo()
    assert _db_user_version(pre_root / "campaigns.sqlite3") == DB_VERSION_V1
    for fname, expected_sha in digests.items():
        assert _sha256(pre_root / fname) == expected_sha

    # ---- Part B: Post-write rollback rehearsal via verified reverse exporter ----
    post_root = tmp_path / "post_cutover"
    rollback_root = tmp_path / "rollback_exported"
    _copy_fixture_bundle("regional_borders", post_root)
    _forbid_legacy_arc_writes(monkeypatch)

    # 1) Migrate legacy Borders campaign and advance it with NEW post-cutover progress!
    assert migrate_legacy_arc_sidecar(post_root, cid_legacy).status == "imported"
    post_store = CampaignStore(post_root)
    resumed_borders = _resume_fresh(post_root, cid_legacy)
    execute_regional_arc_intent(
        resumed_borders,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.fishing_dock"},
        expected_revision=resumed_borders.state.revision,
    )
    save_v2_reg = manual.write(
        resumed_borders,
        SaveRequest(name="Post-Cutover Borders V2", revision=resumed_borders.state.revision),
        post_root,
    )

    # 2) Create a brand-new post-cutover campaign (Smoking Bay) + non-regional v2 save.
    sb_session, _ = _make_l5_campaign(
        post_root, seed=539, party_name="Post-Cutover Smoking Bay", level=8, xp=34000, gp=1500
    )
    save_v2_quiet = manual.write(
        sb_session,
        SaveRequest(name="Post-Cutover Quiet V2", revision=sb_session.state.revision),
        post_root,
    )
    execute_regional_arc_intent(
        sb_session, arc="hub", method="enter_smoking_bay", params={"slice": "slice1"}, expected_revision=0
    )
    execute_regional_arc_intent(
        sb_session,
        arc="smoking_bay",
        method="travel_to",
        params={"destination": "loc.bmsb.neptar_grotto"},
        expected_revision=1,
    )
    cid_sb = sb_session.instance_id

    # Capture SHA-256 of ALL post-cutover source files before reverse export.
    post_shas = {
        fname: _sha256(post_root / fname)
        for fname in ("campaigns.sqlite3", LEGACY_ARC_SIDECAR_FILENAME, "campaign_manual_saves.sqlite3")
    }

    # Exporter refuses overwriting source or non-empty target.
    with pytest.raises(ValueError, match="distinct_target_root"):
        export_to_legacy_v1_layout(post_root, post_root)

    # Run verified reverse export!
    report = export_to_legacy_v1_layout(post_root, rollback_root)
    assert report.campaigns is not None
    assert report.campaigns.target_db_user_version == DB_VERSION_V1
    assert set(report.campaigns.campaign_ids) == {cid_legacy, cid_sb}
    assert set(report.campaigns.exported_arc_owner_ids) == {cid_legacy, cid_sb}
    assert set(report.manual_save_ids) == {save_legacy_id, save_v2_reg.id, save_v2_quiet.id}
    assert set(report.exported_manual_arc_ids) == {save_legacy_id, save_v2_reg.id}

    # Source post-cutover directory stayed 100% SHA-256 byte-identical!
    for fname, expected_sha in post_shas.items():
        assert _sha256(post_root / fname) == expected_sha

    # Refuses second export into the same populated target directory.
    with pytest.raises(FileExistsError):
        export_to_legacy_v1_layout(post_root, rollback_root)

    # Confirm exact v1 schema and legacy 6-key manual save payloads on disk.
    assert _db_user_version(rollback_root / "campaigns.sqlite3") == DB_VERSION_V1
    assert _db_tables(rollback_root / "campaigns.sqlite3") == {"campaigns"}
    with sqlite3.connect(rollback_root / "campaign_manual_saves.sqlite3") as mdb:
        for sid, raw_payload in mdb.execute("SELECT id, payload FROM saves").fetchall():
            parsed = json.loads(raw_payload)
            assert set(parsed.keys()) == {
                "version",
                "summary",
                "origin",
                "events",
                "digest",
                "engine_fingerprint",
            }, f"Manual save {sid} was not exported to strict legacy 6-key format"

    # Fresh subprocess verifies ALL exported campaigns AND manual saves load losslessly from rollback_root!
    verify_code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
import campaign_api
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project

root = Path(sys.argv[1])
cid_legacy, cid_sb, save_legacy_id, save_v2_reg_id, save_v2_quiet_id = sys.argv[2:7]
store = CampaignStore(root)
ir, catalog, bindings, _ = campaign_packages.package()
readable = campaign_packages.readable_districts()

s_borders = PlayerCampaignSession.resume(store, cid_legacy, ir, catalog=catalog, bindings=bindings, districts=readable)
v_borders = project(s_borders)
s_sb = PlayerCampaignSession.resume(store, cid_sb, ir, catalog=catalog, bindings=bindings, districts=readable)
v_sb = project(s_sb)

_, b_legacy = manual.load_branch(save_legacy_id, root, store, campaign_api.dispatch)
_, b_v2_reg = manual.load_branch(save_v2_reg_id, root, store, campaign_api.dispatch)
_, b_v2_quiet = manual.load_branch(save_v2_quiet_id, root, store, campaign_api.dispatch)

print(json.dumps({
    'borders_loc': v_borders.regional_arcs.borders.location_id,
    'borders_rev': v_borders.revision,
    'sb_loc': v_sb.regional_arcs.smoking_bay.location_id,
    'sb_rev': v_sb.revision,
    'branch_legacy_loc': b_legacy.regional_arcs.borders.location_id,
    'branch_v2_reg_loc': b_v2_reg.regional_arcs.borders.location_id,
    'branch_v2_quiet_arc': b_v2_quiet.regional_arcs.active_arc,
}))
"""
    proc = _run_subprocess(
        verify_code,
        str(rollback_root),
        cid_legacy,
        cid_sb,
        save_legacy_id,
        save_v2_reg.id,
        save_v2_quiet.id,
        data_dir=rollback_root,
    )
    assert proc.returncode == 0, proc.stderr
    verified = json.loads(proc.stdout)
    assert verified["borders_loc"] == "loc.bmb1.fishing_dock"
    assert verified["borders_rev"] == resumed_borders.state.revision
    assert verified["sb_loc"] == "loc.bmsb.neptar_grotto"
    assert verified["sb_rev"] == 2
    assert verified["branch_legacy_loc"] == "loc.bmb1.signal_tower"
    assert verified["branch_v2_reg_loc"] == "loc.bmb1.fishing_dock"
    assert verified["branch_v2_quiet_arc"] == "none"


def test_reverse_exporter_fails_closed_on_corrupt_source_without_creating_target(tmp_path: Path):
    src = tmp_path / "corrupt_src"
    dst = tmp_path / "must_stay_empty"
    _copy_fixture_bundle("regional_borders", src)
    (src / LEGACY_ARC_SIDECAR_FILENAME).write_bytes(b"corrupt_sidecar_bytes")

    with pytest.raises(RecordUnavailable, match="preserved"):
        export_to_legacy_v1_layout(src, dst)
    assert not dst.exists()

    with pytest.raises(RecordUnavailable, match="preserved"):
        export_campaigns_to_legacy_v1(src, dst)
    assert not dst.exists()


# ---------------------------------------------------------------------------
# 5. HTTP API end-to-end atomic manual saves & corrupt sidecar listings (loopback)
# ---------------------------------------------------------------------------


@pytest.fixture
def isolated_http_client(tmp_path: Path):
    import main

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(main.app) as client:
            yield client, tmp_path
    finally:
        set_store(None)


def test_http_atomic_manual_save_branch_and_corrupt_sidecar_fail_closed(
    isolated_http_client,
    monkeypatch: pytest.MonkeyPatch,
):
    client, root = isolated_http_client
    _forbid_legacy_arc_writes(monkeypatch)
    session, _ = _make_l5_campaign(root, seed=540)

    tab = Tab(client)
    assert tab.post(f"/campaigns/{session.instance_id}/resume", {}).status_code == 200
    entered = tab.post(
        f"/campaigns/{session.instance_id}/intent",
        {
            "revision": 0,
            "intent": {"type": "regional_arc", "arc": "hub", "method": "enter_borders", "params": {"slice": "slice1"}},
        },
    )
    assert entered.status_code == 200, entered.text
    traveled = tab.post(
        f"/campaigns/{session.instance_id}/intent",
        {
            "revision": 1,
            "intent": {
                "type": "regional_arc",
                "arc": "borders",
                "method": "travel_regional",
                "params": {"leg_id": "leg.bm.0913_to_0912"},
            },
        },
    )
    assert traveled.status_code == 200, traveled.text
    assert traveled.json()["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.fishing_dock"

    # Atomic HTTP manual save write -> zero campaign_arcs.sqlite3 file!
    saved = tab.post(
        f"/campaigns/{session.instance_id}/saves",
        {"name": "HTTP Atomic Borders", "revision": 2},
    )
    assert saved.status_code == 200, saved.text
    save_id = saved.json()["id"]
    assert not (root / LEGACY_ARC_SIDECAR_FILENAME).exists()
    manual_sha = _sha256(root / "campaign_manual_saves.sqlite3")

    # Listing endpoint shows the save cleanly.
    listed = client.get("/campaign-saves")
    assert listed.status_code == 200
    assert any(row["id"] == save_id and row["unavailable_reason"] is None for row in listed.json())

    # Atomic HTTP manual save branch load -> preserves Borders state in campaigns.sqlite3!
    loaded = tab.post(f"/campaign-saves/{save_id}/load", {})
    assert loaded.status_code == 200, loaded.text
    branch = loaded.json()
    assert branch["id"] != session.instance_id
    assert branch["regional_arcs"]["active_arc"] == "borders"
    assert branch["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.fishing_dock"
    assert not (root / LEGACY_ARC_SIDECAR_FILENAME).exists()
    assert _sha256(root / "campaign_manual_saves.sqlite3") == manual_sha

    # Corrupt sidecar on a second un-imported legacy root surfaces unavailable_reason over HTTP!
    corrupt_root = root / "corrupt_http_dir"
    _copy_fixture_bundle("regional_borders", corrupt_root)
    cid_bad = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    sid_bad = MANIFEST["fixtures"]["regional_borders"]["ids"]["manual_save_id"]
    (corrupt_root / LEGACY_ARC_SIDECAR_FILENAME).write_bytes(b"corrupt_http_sidecar")
    bad_shas = {
        fname: _sha256(corrupt_root / fname)
        for fname in ("campaigns.sqlite3", LEGACY_ARC_SIDECAR_FILENAME, "campaign_manual_saves.sqlite3")
    }

    set_store(JsonStore(corrupt_root))
    list_c = client.get("/campaigns")
    assert list_c.status_code == 200
    bad_c = next(row for row in list_c.json() if row["id"] == cid_bad)
    assert bad_c["unavailable_reason"] is not None

    list_s = client.get("/campaign-saves")
    assert list_s.status_code == 200
    bad_s = next(row for row in list_s.json() if row["id"] == sid_bad)
    assert bad_s["unavailable_reason"] is not None

    tab2 = Tab(client)
    resume_bad = tab2.post(f"/campaigns/{cid_bad}/resume", {})
    assert resume_bad.status_code == 409
    load_bad = tab2.post(f"/campaign-saves/{sid_bad}/load", {})
    assert load_bad.status_code == 409

    for fname, expected_sha in bad_shas.items():
        assert _sha256(corrupt_root / fname) == expected_sha


def test_manual_store_preserves_measured_scene_tuple_fields_across_create_get_and_legacy_export(tmp_path: Path):
    """Regression: ManualStore create/get/reverse-export must accept measured-scene tuple fields with a genuine valid digest."""
    src = tmp_path / "src"
    dst = tmp_path / "exported_v1"
    session, _ = _make_l5_campaign(src, seed=544, party_name="Measured Party")

    def _travel_to(dest: str) -> None:
        exits = session.view().exits
        route = next(e.id for e in exits if e.destination == dest)
        session.travel(route, expected_revision=session.state.revision)

    _travel_to("loc.bmu.gate")
    session.talk("actor.bmu.ilvaren", expected_revision=session.state.revision)
    session.execute("action.bmb.survey.accept", expected_revision=session.state.revision)
    _travel_to("loc.bmb.apron")
    _travel_to("loc.bmb.fork")
    _travel_to("loc.bmb.herbarium")
    assert "loc.bmb.herbarium" in session.state.scene_positions
    assert "loc.bmb.herbarium" in session.state.native_scene_receipts

    summary = manual.write(
        session,
        SaveRequest(name="Measured Tuple Regression", revision=session.state.revision),
        src,
    )
    mstore = ManualStore(src)
    loaded = mstore.get(summary.id)
    assert loaded.digest == manual.digest(session, loaded.version)
    assert isinstance(loaded.origin.snapshot.state.scene_positions["loc.bmb.herbarium"].heroes, tuple)
    assert isinstance(loaded.origin.snapshot.state.scene_positions["loc.bmb.herbarium"].forced_falls, tuple)
    assert isinstance(loaded.origin.snapshot.state.native_scene_receipts["loc.bmb.herbarium"].units, tuple)
    assert isinstance(loaded.origin.snapshot.state.native_scene_receipts["loc.bmb.herbarium"].dead_bodies, tuple)

    # Strict validation still rejects boolean format_version / version in stored JSON.
    bad_id = str(uuid4())
    bad_payload = json.loads(loaded.model_dump_json())
    bad_payload["summary"]["id"] = bad_id
    bad_payload["format_version"] = True
    with sqlite3.connect(mstore.path) as mdb:
        mdb.execute("INSERT INTO saves (id, payload) VALUES (?, ?)", (bad_id, json.dumps(bad_payload)))
        mdb.commit()
    with pytest.raises(RecordUnavailable, match="preserved"):
        mstore.get(bad_id)
    with sqlite3.connect(mstore.path) as mdb:
        mdb.execute("DELETE FROM saves WHERE id=?", (bad_id,))
        mdb.commit()

    # Reverse exporter verifies genuine digest, preserves measured-scene tuple fields under format v1, and reloads cleanly.
    export_to_legacy_v1_layout(src, dst)
    exported = ManualStore(dst).get(summary.id)
    assert exported.format_version == LEGACY_MANUAL_SAVE_FORMAT
    assert exported.digest == loaded.digest
    assert isinstance(exported.origin.snapshot.state.scene_positions["loc.bmb.herbarium"].heroes, tuple)
    assert isinstance(exported.origin.snapshot.state.native_scene_receipts["loc.bmb.herbarium"].units, tuple)
    branched, _ = manual.load_branch(summary.id, dst, CampaignStore(dst), campaign_api.dispatch)
    assert branched.state.location == "loc.bmb.herbarium"
    assert isinstance(branched.state.scene_positions["loc.bmb.herbarium"].heroes, tuple)


# ---------------------------------------------------------------------------
# 6. Blocker 2 regressions: genuine baseline 19d20985 reverse-export compatibility
# ---------------------------------------------------------------------------

BASELINE_19D20985_COMMIT = "19d20985bc20fab1172a63313df64621e35ce6df"


@pytest.fixture(scope="module")
def baseline_19d20985_backend(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Extract genuine baseline `19d20985` engine code into an isolated temp directory."""
    import io
    import tarfile

    repo_root = BACKEND.parent
    extract_dir = tmp_path_factory.mktemp("baseline_19d20985_reader")
    raw_tar = subprocess.check_output(
        ["git", "archive", "--format=tar", BASELINE_19D20985_COMMIT, "engine-backend", "content", "docs"],
        cwd=repo_root,
    )
    with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:") as archive:
        archive.extractall(extract_dir, filter="data")
    baseline_backend = extract_dir / "engine-backend"

    probe = subprocess.run(
        [sys.executable, "-c", "import campaign_manual_saves as m; print(m.engine_fingerprint())"],
        cwd=baseline_backend,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONHASHSEED": "714"},
        timeout=60,
    )
    assert probe.returncode == 0, probe.stderr
    fp = probe.stdout.strip()
    assert fp.startswith("871ce1e5"), f"Expected baseline 19d20985 fingerprint 871ce1e5..., got {fp}"
    assert fp == MANIFEST["engine_fingerprint"]
    return baseline_backend


def _run_in_baseline_19d20985(
    baseline_backend: Path,
    code: str,
    *args: str,
    data_dir: Path,
) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "PYTHONHASHSEED": "714",
        "ENGINE_DATA_DIR": str(data_dir),
    }
    env.pop("PYTHONPATH", None)
    return subprocess.run(
        [sys.executable, "-c", code, *args],
        cwd=baseline_backend,
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )


def test_blocker2_reverse_export_borders_slice2_fresh_and_progressed_verified_by_baseline_19d20985(
    tmp_path: Path,
    baseline_19d20985_backend: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Fresh and progressed Borders Slice 2 campaigns & named saves export losslessly and load in genuine 19d20985."""
    _forbid_legacy_arc_writes(monkeypatch)
    src = tmp_path / "src_slice2"
    dst_campaigns = tmp_path / "rollback_campaigns_only"
    dst_full = tmp_path / "rollback_full"

    # 1. Fresh Slice 2 campaign + named save.
    fresh_sess, _ = _make_l5_campaign(src, seed=621, party_name="Fresh Slice2 Vanguard")
    execute_regional_arc_intent(
        fresh_sess, arc="hub", method="enter_borders", params={"slice": "slice2"}, expected_revision=0
    )
    fresh_save = manual.write(fresh_sess, SaveRequest(name="Fresh Slice 2", revision=1), src)

    # 2. Progressed Slice 2 campaign (Blackoak Hall + Sigrun dispatch accepted) + named save.
    prog_sess, _ = _make_l5_campaign(src, seed=622, party_name="Progressed Slice2 Vanguard")
    execute_regional_arc_intent(
        prog_sess, arc="hub", method="enter_borders", params={"slice": "slice2"}, expected_revision=0
    )
    execute_regional_arc_intent(
        prog_sess,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.blackoak_hall"},
        expected_revision=1,
    )
    execute_regional_arc_intent(
        prog_sess,
        arc="borders",
        method="accept_sigrun_dispatch",
        params={},
        expected_revision=2,
    )
    prog_save = manual.write(prog_sess, SaveRequest(name="Progressed Slice 2", revision=3), src)

    src_shas = {p.name: _sha256(p) for p in src.iterdir() if p.is_file()}

    # Both campaign-only and full-layout reverse export succeed cleanly without touching source.
    camp_report = export_campaigns_to_legacy_v1(src, dst_campaigns)
    assert camp_report.target_db_user_version == DB_VERSION_V1
    assert set(camp_report.exported_arc_owner_ids) == {fresh_sess.instance_id, prog_sess.instance_id}

    full_report = export_to_legacy_v1_layout(src, dst_full)
    assert full_report.campaigns is not None
    assert set(full_report.manual_save_ids) == {fresh_save.id, prog_save.id}
    assert set(full_report.exported_manual_arc_ids) == {fresh_save.id, prog_save.id}
    for fname, sha in src_shas.items():
        assert _sha256(src / fname) == sha

    # Verify BOTH campaign-only AND full rollback directories using the GENUINE 19d20985 baseline reader!
    baseline_verify = """
import json, sys
from pathlib import Path
from adventure.borders_operations import BordersSlice2Session
from adventure.campaign_store import CampaignStore
import campaign_api
from campaign_arcs import ArcStore
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project

camp_only_root = Path(sys.argv[1])
full_root = Path(sys.argv[2])
fresh_cid, prog_cid, fresh_sid, prog_sid = sys.argv[3:7]

fp = manual.engine_fingerprint()
assert fp.startswith("871ce1e5"), fp

# 1. Campaign-only rollback verification in genuine 19d20985 reader.
camp_arcs = ArcStore(camp_only_root)
for owner in (fresh_cid, prog_cid):
    rec = camp_arcs.get(owner)
    assert rec.borders_slice == "slice2" and rec.borders_json is not None
    BordersSlice2Session.from_snapshot_json(rec.borders_json)

# 2. Full rollback verification (campaigns + manual saves) in genuine 19d20985 reader.
full_arcs = ArcStore(full_root)
for owner in (fresh_cid, prog_cid, fresh_sid, prog_sid):
    rec = full_arcs.get(owner)
    assert rec.borders_slice == "slice2" and rec.borders_json is not None
    BordersSlice2Session.from_snapshot_json(rec.borders_json)

store = CampaignStore(full_root)
ir, catalog, bindings, _ = campaign_packages.package()
readable = campaign_packages.readable_districts()

s_fresh = PlayerCampaignSession.resume(store, fresh_cid, ir, catalog=catalog, bindings=bindings, districts=readable)
v_fresh = project(s_fresh)
s_prog = PlayerCampaignSession.resume(store, prog_cid, ir, catalog=catalog, bindings=bindings, districts=readable)
v_prog = project(s_prog)

_, b_fresh = manual.load_branch(fresh_sid, full_root, store, campaign_api.dispatch)
_, b_prog = manual.load_branch(prog_sid, full_root, store, campaign_api.dispatch)

prog_state = BordersSlice2Session.from_snapshot_json(full_arcs.get(prog_cid).borders_json).state
save_state = BordersSlice2Session.from_snapshot_json(full_arcs.get(prog_sid).borders_json).state

print(json.dumps({
    "fp": fp,
    "fresh_loc": v_fresh.regional_arcs.borders.location_id,
    "prog_loc": v_prog.regional_arcs.borders.location_id,
    "prog_sigrun": prog_state.sigrun_dispatch_accepted,
    "save_sigrun": save_state.sigrun_dispatch_accepted,
    "branch_fresh_loc": b_fresh.regional_arcs.borders.location_id,
    "branch_prog_loc": b_prog.regional_arcs.borders.location_id,
    "branch_prog_quest": b_prog.regional_arcs.borders.quests.get("quest.bmb2.sigrun_march"),
}))
"""
    proc = _run_in_baseline_19d20985(
        baseline_19d20985_backend,
        baseline_verify,
        str(dst_campaigns),
        str(dst_full),
        fresh_sess.instance_id,
        prog_sess.instance_id,
        fresh_save.id,
        prog_save.id,
        data_dir=dst_full,
    )
    assert proc.returncode == 0, f"Baseline 19d20985 reader failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}"
    out = json.loads(proc.stdout)
    assert out["fp"].startswith("871ce1e5")
    assert out["fresh_loc"] == "loc.bmb1.blackoak_gate"
    assert out["prog_loc"] == "loc.bmb1.blackoak_hall"
    assert out["prog_sigrun"] is True
    assert out["save_sigrun"] is True
    assert out["branch_fresh_loc"] == "loc.bmb1.blackoak_gate"
    assert out["branch_prog_loc"] == "loc.bmb1.blackoak_hall"
    assert out["branch_prog_quest"] == "active"


def test_blocker2_reverse_export_refuses_promoted_borders_slice2_before_output_and_preserves_forward_recovery(
    tmp_path: Path,
    baseline_19d20985_backend: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Promoted Slice 1->2 snapshots carrying non-empty P5 fields cannot be downgraded losslessly to 19d20985; refuse before creating output."""
    _forbid_legacy_arc_writes(monkeypatch)
    src = tmp_path / "promoted_src"
    _copy_fixture_bundle("regional_borders", src)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]

    # Promote legacy Slice 1 regional_borders to Slice 2 and progress + write named save.
    sess = _resume_fresh(src, cid)
    execute_regional_arc_intent(
        sess, arc="hub", method="enter_borders", params={"slice": "slice2"}, expected_revision=5
    )
    execute_regional_arc_intent(
        sess, arc="borders", method="move_local", params={"destination": "loc.bmb1.blackoak_hall"}, expected_revision=6
    )
    execute_regional_arc_intent(
        sess, arc="borders", method="accept_sigrun_dispatch", params={}, expected_revision=7
    )
    promoted_save = manual.write(sess, SaveRequest(name="Promoted Slice 2", revision=8), src)

    src_shas = {p.name: _sha256(p) for p in src.iterdir() if p.is_file()}

    # 1. Campaign rollback path refuses BEFORE publishing target output.
    dst_camp = tmp_path / "refused_campaigns"
    with pytest.raises(RecordUnavailable, match="19d20985|slice1_"):
        export_campaigns_to_legacy_v1(src, dst_camp)
    assert not dst_camp.exists()

    # 2. Full rollback path (campaigns + manual saves) refuses BEFORE publishing target output.
    dst_full = tmp_path / "refused_full"
    with pytest.raises(RecordUnavailable, match="19d20985|slice1_"):
        export_to_legacy_v1_layout(src, dst_full)
    assert not dst_full.exists()

    # Source remains 100% byte-identical.
    for fname, sha in src_shas.items():
        assert _sha256(src / fname) == sha

    # 3. Manual-save-only rollback refusal: campaign is non-regional, ONLY manual save has promoted Slice 2.
    manual_only_src = tmp_path / "manual_only_src"
    clean_sess, _ = _make_l5_campaign(manual_only_src, seed=623, party_name="Non-Regional Host")
    assert clean_sess.state.revision == 0
    promoted_save_obj = ManualStore(src).get(promoted_save.id)
    ManualStore(manual_only_src).create(promoted_save_obj)
    dst_manual_only = tmp_path / "refused_manual_only"
    with pytest.raises(RecordUnavailable, match="19d20985|slice1_"):
        export_to_legacy_v1_layout(manual_only_src, dst_manual_only)
    assert not dst_manual_only.exists()

    # 4. Documented forward-recovery path on the current post-R6 engine preserves ALL Slice 1 + Slice 2 progress!
    forward_code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
import campaign_api
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project

root = Path(sys.argv[1])
cid, sid = sys.argv[2:4]
store = CampaignStore(root)
ir, catalog, bindings, _ = campaign_packages.package()
readable = campaign_packages.readable_districts()

resumed = PlayerCampaignSession.resume(store, cid, ir, catalog=catalog, bindings=bindings, districts=readable)
reg = store.get_region(cid)
branched, bview = manual.load_branch(sid, root, store, campaign_api.dispatch)
breg = store.get_region(branched.instance_id)

print(json.dumps({
    "camp_slice1_signal": reg.borders.state.slice1_quests.get("quest.bmb1.signal_watch"),
    "camp_sigrun": reg.borders.state.sigrun_dispatch_accepted,
    "branch_slice1_signal": breg.borders.state.slice1_quests.get("quest.bmb1.signal_watch"),
    "branch_sigrun": breg.borders.state.sigrun_dispatch_accepted,
    "branch_loc": bview.regional_arcs.borders.location_id,
}))
"""
    proc = _run_subprocess(forward_code, str(src), cid, promoted_save.id, data_dir=src)
    assert proc.returncode == 0, proc.stderr
    fwd = json.loads(proc.stdout)
    assert fwd["camp_slice1_signal"] == "active"
    assert fwd["camp_sigrun"] is True
    assert fwd["branch_slice1_signal"] == "active"
    assert fwd["branch_sigrun"] is True
    assert fwd["branch_loc"] == "loc.bmb1.blackoak_hall"


# ---------------------------------------------------------------------------
# 7. Blocker 3 regressions: reverse exporter verifies source & target integrity
# ---------------------------------------------------------------------------


def test_blocker3_reverse_export_refuses_tampered_v2_region_stripped_region_and_corrupt_digests(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Exact Blocker 3 reproducer + stripped regional data + corrupt quiet/legacy digests."""
    _forbid_legacy_arc_writes(monkeypatch)

    # Case A: Exact Blocker 3 reproducer — mutate ONLY embedded Borders location without updating digest.
    src_a = tmp_path / "tamper_location"
    _copy_fixture_bundle("regional_borders", src_a)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    sess_a = _resume_fresh(src_a, cid)
    saved_a = manual.write(sess_a, SaveRequest(name="Signal Tower v2", revision=sess_a.state.revision), src_a)
    mpath_a = src_a / "campaign_manual_saves.sqlite3"
    with sqlite3.connect(mpath_a) as mdb:
        payload_a = json.loads(mdb.execute("SELECT payload FROM saves WHERE id=?", (saved_a.id,)).fetchone()[0])
        assert payload_a["regional_snapshot"]["borders"]["state"]["location"] == "loc.bmb1.signal_tower"
        payload_a["regional_snapshot"]["borders"]["state"]["location"] = "loc.bmb1.fishing_dock"
        mdb.execute("UPDATE saves SET payload=? WHERE id=?", (json.dumps(payload_a), saved_a.id))
        mdb.commit()
    sha_a = _sha256(mpath_a)
    with pytest.raises(ValueError, match="does not match"):
        manual.load_branch(saved_a.id, src_a, CampaignStore(src_a), campaign_api.dispatch)
    dst_a = tmp_path / "dst_a"
    with pytest.raises(RecordUnavailable, match="preserved"):
        export_to_legacy_v1_layout(src_a, dst_a, dispatch=campaign_api.dispatch)
    assert not dst_a.exists()
    assert _sha256(mpath_a) == sha_a

    # Case B: Stripped regional_snapshot on v2 regional save without updating digest.
    src_b = tmp_path / "strip_region"
    _copy_fixture_bundle("regional_borders", src_b)
    sess_b = _resume_fresh(src_b, cid)
    saved_b = manual.write(sess_b, SaveRequest(name="Stripped Region v2", revision=sess_b.state.revision), src_b)
    mpath_b = src_b / "campaign_manual_saves.sqlite3"
    with sqlite3.connect(mpath_b) as mdb:
        payload_b = json.loads(mdb.execute("SELECT payload FROM saves WHERE id=?", (saved_b.id,)).fetchone()[0])
        payload_b["regional_snapshot"] = None
        mdb.execute("UPDATE saves SET payload=? WHERE id=?", (json.dumps(payload_b), saved_b.id))
        mdb.commit()
    dst_b = tmp_path / "dst_b"
    with pytest.raises(RecordUnavailable, match="preserved"):
        export_to_legacy_v1_layout(src_b, dst_b, dispatch=campaign_api.dispatch)
    assert not dst_b.exists()

    # Case C: Corrupt digest on a quiet non-regional v2 save.
    src_c = tmp_path / "corrupt_v2_quiet"
    sess_c, _ = _make_l5_campaign(src_c, seed=631)
    saved_c = manual.write(sess_c, SaveRequest(name="Quiet v2", revision=0), src_c)
    mpath_c = src_c / "campaign_manual_saves.sqlite3"
    with sqlite3.connect(mpath_c) as mdb:
        payload_c = json.loads(mdb.execute("SELECT payload FROM saves WHERE id=?", (saved_c.id,)).fetchone()[0])
        payload_c["digest"] = "0" * 64
        mdb.execute("UPDATE saves SET payload=? WHERE id=?", (json.dumps(payload_c), saved_c.id))
        mdb.commit()
    dst_c = tmp_path / "dst_c"
    with pytest.raises(RecordUnavailable, match="preserved"):
        export_to_legacy_v1_layout(src_c, dst_c, dispatch=campaign_api.dispatch)
    assert not dst_c.exists()

    # Case D: Tampered digest on a legacy format-v1 save.
    src_d = tmp_path / "corrupt_v1_legacy"
    _copy_fixture_bundle("exploration", src_d)
    legacy_sid = MANIFEST["fixtures"]["exploration"]["ids"]["manual_save_id"]
    mpath_d = src_d / "campaign_manual_saves.sqlite3"
    with sqlite3.connect(mpath_d) as mdb:
        payload_d = json.loads(mdb.execute("SELECT payload FROM saves WHERE id=?", (legacy_sid,)).fetchone()[0])
        payload_d["digest"] = "f" * 64
        mdb.execute("UPDATE saves SET payload=? WHERE id=?", (json.dumps(payload_d), legacy_sid))
        mdb.commit()
    dst_d = tmp_path / "dst_d"
    with pytest.raises(RecordUnavailable, match="preserved"):
        export_to_legacy_v1_layout(src_d, dst_d, dispatch=campaign_api.dispatch)
    assert not dst_d.exists()


def test_blocker3_reverse_export_event_bearing_legacy_formats_and_no_partial_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Reverse exporter verifies event-bearing saves, preserves engine-fingerprint refusal, exports legacy Schema-12 saves, and leaves zero partial output on failure."""
    _forbid_legacy_arc_writes(monkeypatch)

    # 1. Historical Schema-12 quiet save exports cleanly with full digest verification.
    src_s12 = tmp_path / "legacy_s12"
    dst_s12 = tmp_path / "legacy_s12_out"
    _copy_fixture_bundle("legacy_schema12_exploration", src_s12)
    s12_sid = MANIFEST["fixtures"]["legacy_schema12_exploration"]["ids"]["manual_save_id"]
    report_s12 = export_to_legacy_v1_layout(src_s12, dst_s12, dispatch=campaign_api.dispatch)
    assert report_s12.manual_save_ids == [s12_sid]
    branched_s12, _ = manual.load_branch(s12_sid, dst_s12, CampaignStore(dst_s12), campaign_api.dispatch)
    assert branched_s12.state.revision >= 0

    # 2. Mismatched-engine event-bearing save refuses export BEFORE creating target (preserves fingerprint gate).
    src_mismatch = tmp_path / "mismatch_event"
    dst_mismatch = tmp_path / "mismatch_event_out"
    _copy_fixture_bundle("mismatched_engine_combat", src_mismatch)
    with pytest.raises(RecordUnavailable, match="engine version"):
        export_to_legacy_v1_layout(src_mismatch, dst_mismatch, dispatch=campaign_api.dispatch)
    assert not dst_mismatch.exists()

    # 3. Same-build event-bearing save (live district combat deployment):
    #    - refuses when dispatch=None
    #    - refuses when digest is tampered
    #    - succeeds when genuine + dispatch provided, and reloads identically!
    src_ev = tmp_path / "same_build_event"
    src_ev.mkdir(parents=True, exist_ok=True)
    shutil.copy2(FIXTURES_ROOT / "exploration" / "campaigns.sqlite3", src_ev / "campaigns.sqlite3")
    ev_cid = MANIFEST["fixtures"]["exploration"]["ids"]["campaign_id"]
    sess_ev = _resume_fresh(src_ev, ev_cid)
    attack_act = next(
        a.id
        for a in campaign_packages.package()[0].actions
        if a.location == sess_ev.state.location and a.label.text_id == "bm.choice.attack"
    )
    manual.record_event(
        sess_ev,
        m.IntentRequest(
            revision=sess_ev.state.revision,
            intent=m.Execute(type="execute", action=attack_act, confirmed=True),
        ),
        campaign_api.dispatch,
    )
    assert sess_ev.state.mode == "combat"
    ev_summary = manual.write(sess_ev, SaveRequest(name="Live Deployment Event", revision=sess_ev.state.revision), src_ev)
    assert len(ManualStore(src_ev).get(ev_summary.id).events) >= 1

    dst_ev_no_dispatch = tmp_path / "ev_no_dispatch"
    with pytest.raises(RecordUnavailable, match="dispatch"):
        export_to_legacy_v1_layout(src_ev, dst_ev_no_dispatch, dispatch=None)
    assert not dst_ev_no_dispatch.exists()

    dst_ev_ok = tmp_path / "ev_ok"
    ev_report = export_to_legacy_v1_layout(src_ev, dst_ev_ok, dispatch=campaign_api.dispatch)
    assert ev_report.manual_save_ids == [ev_summary.id]
    ev_branch, ev_view = manual.load_branch(ev_summary.id, dst_ev_ok, CampaignStore(dst_ev_ok), campaign_api.dispatch)
    assert ev_view.combat is not None and ev_view.combat.deployment_pending is True
    assert ev_branch.state.mode == "combat"

    # Tamper digest on event-bearing save -> refused before output.
    mpath_ev = src_ev / "campaign_manual_saves.sqlite3"
    with sqlite3.connect(mpath_ev) as mdb:
        raw_ev = json.loads(mdb.execute("SELECT payload FROM saves WHERE id=?", (ev_summary.id,)).fetchone()[0])
        raw_ev["digest"] = "1" * 64
        mdb.execute("UPDATE saves SET payload=? WHERE id=?", (json.dumps(raw_ev), ev_summary.id))
        mdb.commit()
    dst_ev_bad = tmp_path / "ev_bad"
    with pytest.raises(RecordUnavailable, match="preserved"):
        export_to_legacy_v1_layout(src_ev, dst_ev_bad, dispatch=campaign_api.dispatch)
    assert not dst_ev_bad.exists()

    # 4. Injected failure mid-export (during post-export verification) leaves ZERO selectable partial output in target!
    src_fail = tmp_path / "partial_fail_src"
    dst_fail = tmp_path / "partial_fail_dst"
    _copy_fixture_bundle("regional_borders", src_fail)
    orig_get = ManualStore.get
    calls = {"n": 0}

    def fail_on_target_verify(self, save_id: str):
        calls["n"] += 1
        if self.root.resolve() != src_fail.resolve():
            raise OSError("Injected post-write export failure")
        return orig_get(self, save_id)

    monkeypatch.setattr(ManualStore, "get", fail_on_target_verify)
    with pytest.raises(OSError, match="Injected post-write export failure"):
        export_to_legacy_v1_layout(src_fail, dst_fail, dispatch=campaign_api.dispatch)
    monkeypatch.undo()
    assert not dst_fail.exists()


# ---------------------------------------------------------------------------
# 8. Blocker 4 regressions: strict persisted field completeness, duplicate JSON
#    key rejection, and authoritative regional ownership tracking
# ---------------------------------------------------------------------------


def test_blocker4a_missing_inner_fields_and_duplicate_json_keys_fail_closed_across_all_five_arcs(
    tmp_path: Path,
):
    """Exact Blocker 4A reproducer + missing inner fields & duplicate JSON keys across all 5 arcs."""
    from adventure.borders_operations import BordersSlice2Session, BORDERS_SLICE2_P5_CARRYOVER_FIELDS
    from adventure.campaign_regions import decode_regional_snapshot_json
    from adventure.legacy_operations import LegacySlice1Session
    from adventure.raven_operations import RavenCampaignSession
    from adventure.smoking_bay_operations import SmokingBaySession
    from adventure.vasan_operations import VasanSlice1Session, VasanSlice2Session
    from campaign_arcs import StoredArcRecord
    from pydantic import ValidationError

    # 1. Exact Reproduction A: remove ONLY `quests` from legacy regional_borders inner borders_json.
    repro_dir = tmp_path / "repro_a"
    _copy_fixture_bundle("regional_borders", repro_dir)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    sidecar = repro_dir / LEGACY_ARC_SIDECAR_FILENAME
    with sqlite3.connect(sidecar) as adb:
        raw_outer = json.loads(adb.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0])
        inner_b = json.loads(raw_outer["borders_json"])
        assert inner_b["quests"]["quest.bmb1.signal_watch"] == "active"
        del inner_b["quests"]
        raw_outer["borders_json"] = json.dumps(inner_b)
        adb.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(raw_outer), cid))
        adb.commit()
    campaigns_sha = _sha256(repro_dir / "campaigns.sqlite3")
    arcs_sha = _sha256(sidecar)

    with pytest.raises(RecordUnavailable, match="preserved"):
        migrate_legacy_arc_sidecar(repro_dir, cid)
    with pytest.raises(RecordUnavailable, match="preserved"):
        CampaignStore(repro_dir).get_with_region(cid)
    with pytest.raises(RecordUnavailable, match="preserved"):
        _resume_fresh(repro_dir, cid)
    entries = {e.id: e for e in CampaignStore(repro_dir).list_entries()}
    assert entries[cid].record is None and entries[cid].unavailable_reason is not None
    assert _sha256(repro_dir / "campaigns.sqlite3") == campaigns_sha
    assert _sha256(sidecar) == arcs_sha

    # 2. Missing persisted fields across ALL FIVE ARCS (active AND parked) fail closed!
    owner_id = str(uuid4())

    def _expect_stored_arc_rejected(stored_dict: dict) -> None:
        with pytest.raises((ValueError, ValidationError)):
            RegionalSnapshot.from_stored_arc_json(
                json.dumps(stored_dict),
                campaign_id=owner_id,
                revision=1,
            )

    # 2a. Borders Slice 1 (active & parked): omit top-level inner fields & nested ledger fields.
    b1_raw = json.loads(
        json.loads(
            sqlite3.connect(FIXTURES_ROOT / "regional_borders" / "campaign_arcs.sqlite3")
            .execute("SELECT payload FROM arc_states LIMIT 1")
            .fetchone()[0]
        )["borders_json"]
    )
    for active_mode in ("borders", "none"):
        for drop_key in ("quests", "flags", "encounters", "claimed_rewards", "k1_factions", "k3_travel"):
            mutated = deepcopy(b1_raw)
            del mutated[drop_key]
            base = StoredArcRecord(
                active_arc=active_mode, borders_slice="slice1", borders_json=json.dumps(mutated)
            ).model_dump(mode="json")
            _expect_stored_arc_rejected(base)
        # Nested K1/K3 missing key
        mut_k1 = deepcopy(b1_raw)
        del mut_k1["k1_factions"]["standings"]
        _expect_stored_arc_rejected(
            StoredArcRecord(active_arc=active_mode, borders_slice="slice1", borders_json=json.dumps(mut_k1)).model_dump(mode="json")
        )
        mut_k3 = deepcopy(b1_raw)
        del mut_k3["k3_travel"]["signals"]
        _expect_stored_arc_rejected(
            StoredArcRecord(active_arc=active_mode, borders_slice="slice1", borders_json=json.dumps(mut_k3)).model_dump(mode="json")
        )

    # 2b. Borders Slice 2: valid 18-key historical 19d20985 shape ACCEPTED; missing core field or partial P5 subset REJECTED!
    b2_full = json.loads(BordersSlice2Session().dump_snapshot_json())
    b2_baseline_18 = {k: v for k, v in b2_full.items() if k not in BORDERS_SLICE2_P5_CARRYOVER_FIELDS}
    ok_18 = RegionalSnapshot.from_stored_arc_json(
        StoredArcRecord(active_arc="borders", borders_slice="slice2", borders_json=json.dumps(b2_baseline_18)).model_dump_json(),
        campaign_id=owner_id,
        revision=1,
    )
    assert ok_18.borders is not None and ok_18.borders.slice == "slice2"
    for bad_b2 in (
        {k: v for k, v in b2_full.items() if k != "sigrun_dispatch_accepted"},
        {k: v for k, v in b2_full.items() if k != "slice1_quests"},  # partial P5 subset (4 of 5)
        {**b2_baseline_18, "slice1_quests": {}},  # partial P5 subset (1 of 5)
    ):
        _expect_stored_arc_rejected(
            StoredArcRecord(active_arc="borders", borders_slice="slice2", borders_json=json.dumps(bad_b2)).model_dump(mode="json")
        )

    # 2c. Legacy Slice 1 (active & parked): missing quest/encounter/nested hero field rejected.
    leg_raw = json.loads(LegacySlice1Session().dump_snapshot_json())
    for active_mode in ("legacy", "none"):
        for drop_key in ("quest_conclave", "resolved_encounters", "open_shutters"):
            mut = deepcopy(leg_raw)
            del mut["legacy_state"][drop_key]
            _expect_stored_arc_rejected(
                StoredArcRecord(active_arc=active_mode, legacy_json=json.dumps(mut)).model_dump(mode="json")
            )
        if leg_raw["legacy_state"]["heroes"]:
            mut_h = deepcopy(leg_raw)
            del mut_h["legacy_state"]["heroes"][0]["hp_max_reduction"]
            _expect_stored_arc_rejected(
                StoredArcRecord(active_arc=active_mode, legacy_json=json.dumps(mut_h)).model_dump(mode="json")
            )

    # 2d. Raven Slice 1 & Slice 2: missing state fields rejected.
    for r_slice, drop_key in (("slice1", "fact_hydra_drive_broken"), ("slice2", "slave_revolt_tier")):
        rv_raw = json.loads(RavenCampaignSession(slice_id=r_slice).dump_snapshot_json())
        del rv_raw["raven_state"][drop_key]
        _expect_stored_arc_rejected(
            StoredArcRecord(active_arc="raven", raven_slice=r_slice, raven_json=json.dumps(rv_raw)).model_dump(mode="json")
        )

    # 2e. Vasan Slice 1 & Slice 2: missing state & envelope fields rejected.
    v1_raw = VasanSlice1Session.create_new().export_schema13_payload()
    v2_raw = VasanSlice2Session.create_standalone().export_schema13_payload()
    for v_slice, raw_v, drop_key in (("slice1", v1_raw, "quests"), ("slice2", v2_raw, "succession_outcome")):
        mut_v = deepcopy(raw_v)
        del mut_v["vasan_state"][drop_key]
        _expect_stored_arc_rejected(
            StoredArcRecord(active_arc="vasan", vasan_slice=v_slice, vasan_json=json.dumps(mut_v)).model_dump(mode="json")
        )

    # 2f. Smoking Bay Slice 1 & Slice 2: missing core field & missing nested VizLedger field rejected.
    sb1_raw = SmokingBaySession(slice_unlocked=1).export_schema13_payload()
    sb2_raw = SmokingBaySession(slice_unlocked=2).export_schema13_payload()
    for sb_slice, raw_sb in (("slice1", sb1_raw), ("slice2", sb2_raw)):
        mut_sb = deepcopy(raw_sb)
        del mut_sb["maelstrom_defeated"]
        _expect_stored_arc_rejected(
            StoredArcRecord(active_arc="smoking_bay", smoking_bay_slice=sb_slice, smoking_bay_json=json.dumps(mut_sb)).model_dump(mode="json")
        )
        mut_viz = deepcopy(raw_sb)
        del mut_viz["viz"]["total_viz"]
        _expect_stored_arc_rejected(
            StoredArcRecord(active_arc="smoking_bay", smoking_bay_slice=sb_slice, smoking_bay_json=json.dumps(mut_viz)).model_dump(mode="json")
        )

    # 3. Duplicate JSON keys & malformed scalar coercions (bool-as-int, str-as-int, int-as-bool) rejected!
    dup_outer = (
        '{"active_arc":"borders","active_arc":"none",'
        '"borders_slice":null,"borders_json":null,"borders_messages":[],'
        '"legacy_json":null,"legacy_messages":[],'
        '"raven_slice":null,"raven_json":null,"raven_messages":[],"raven_shared_consumables":{},'
        '"vasan_slice":null,"vasan_json":null,"vasan_messages":[],'
        '"smoking_bay_slice":null,"smoking_bay_json":null,"smoking_bay_messages":[]}'
    )
    with pytest.raises(ValueError, match="duplicate_json_key"):
        RegionalSnapshot.from_stored_arc_json(dup_outer, campaign_id=owner_id, revision=1)

    dup_inner = json.dumps(b1_raw).replace('"location":', '"location":"loc.bm.harbor","location":', 1)
    with pytest.raises(ValueError, match="duplicate_json_key"):
        RegionalSnapshot.from_stored_arc_json(
            StoredArcRecord(active_arc="borders", borders_slice="slice1", borders_json=dup_inner).model_dump_json(),
            campaign_id=owner_id,
            revision=1,
        )

    valid_snap = RegionalSnapshot.from_stored_arc_json(
        StoredArcRecord(active_arc="borders", borders_slice="slice1", borders_json=json.dumps(b1_raw)).model_dump_json(),
        campaign_id=owner_id,
        revision=1,
    )
    dup_snap_json = valid_snap.canonical_json().replace('"active_arc":', '"active_arc":"none","active_arc":', 1)
    with pytest.raises(ValueError, match="duplicate_json_key"):
        decode_regional_snapshot_json(dup_snap_json)

    # Malformed scalar types inside persisted inner arc JSON (bool as int, str as int, int as bool)
    for bad_field, bad_val in (("elapsed_rounds", True), ("party_gp", "600")):
        mut_scalar = deepcopy(b1_raw)
        mut_scalar[bad_field] = bad_val
        _expect_stored_arc_rejected(
            StoredArcRecord(active_arc="borders", borders_slice="slice1", borders_json=json.dumps(mut_scalar)).model_dump(mode="json")
        )
    mut_bool = deepcopy(b2_full)
    mut_bool["sigrun_dispatch_accepted"] = 1
    _expect_stored_arc_rejected(
        StoredArcRecord(active_arc="borders", borders_slice="slice2", borders_json=json.dumps(mut_bool)).model_dump(mode="json")
    )


def test_blocker4b_missing_authoritative_region_row_never_resurrects_stale_sidecar_across_arcs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Exact Blocker 4B reproducer + all 5 arcs (active & parked) + clean non-regional & untouched siblings."""
    from session_runtime import SessionMiddleware
    from test_campaign_regional_combat_api import _SyncCampaignASGIApp, _SyncTab

    _forbid_legacy_arc_writes(monkeypatch)

    # 1. Exact Reproduction B: promote legacy regional_borders to Slice 2, delete its campaign_regions row, then resume!
    repro_b = tmp_path / "repro_b"
    _copy_fixture_bundle("regional_borders", repro_b)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    sess = _resume_fresh(repro_b, cid)
    execute_regional_arc_intent(
        sess, arc="hub", method="enter_borders", params={"slice": "slice2"}, expected_revision=5
    )
    assert CampaignStore(repro_b).get_region(cid).borders.slice == "slice2"

    # Also add a clean non-regional sibling campaign in the same v2 DB to confirm isolation!
    clean_sibling, _ = _make_l5_campaign(repro_b, seed=641, party_name="Clean Sibling")

    # Simulate disappearance of the authoritative campaign_regions row while stale Slice 1 sidecar remains!
    with sqlite3.connect(repro_b / "campaigns.sqlite3") as db:
        deleted = db.execute("DELETE FROM campaign_regions WHERE campaign_id=?", (cid,)).rowcount
        assert deleted == 1
        db.commit()

    campaigns_sha = _sha256(repro_b / "campaigns.sqlite3")
    arcs_sha = _sha256(repro_b / LEGACY_ARC_SIDECAR_FILENAME)
    store_b = CampaignStore(repro_b)

    # Direct store reads, resume, put, import, migration, and reverse export MUST ALL fail closed!
    for op in (
        lambda: store_b.get(cid),
        lambda: store_b.get_region(cid),
        lambda: store_b.get_with_region(cid),
        lambda: store_b.list_records(),
        lambda: _resume_fresh(repro_b, cid),
        lambda: migrate_legacy_arc_sidecar(repro_b, cid),
        lambda: export_campaigns_to_legacy_v1(repro_b, tmp_path / "repro_b_export"),
    ):
        with pytest.raises(RecordUnavailable, match="preserved"):
            op()

    # HTTP resume returns documented 409 and never resurrects the old Slice 1 sidecar.
    set_store(JsonStore(repro_b))
    try:
        mw = SessionMiddleware(_SyncCampaignASGIApp())
        tab = _SyncTab(mw)
        r_res = tab.post(f"/campaigns/{cid}/resume", {})
        assert r_res.status_code == 409, r_res.text
        assert "missing" in r_res.text.lower() or "preserved" in r_res.text.lower()
    finally:
        set_store(None)

    # list_entries surfaces unavailable_reason for cid while keeping the clean non-regional sibling healthy!
    entries = {e.id: e for e in store_b.list_entries()}
    assert entries[cid].record is None and entries[cid].unavailable_reason is not None
    assert entries[clean_sibling.instance_id].record is not None
    assert entries[clean_sibling.instance_id].unavailable_reason is None
    assert store_b.get_with_region(clean_sibling.instance_id)[1] is None
    assert _sha256(repro_b / "campaigns.sqlite3") == campaigns_sha
    assert _sha256(repro_b / LEGACY_ARC_SIDECAR_FILENAME) == arcs_sha

    # 2. All 5 arcs (including parked active_arc='none') fail closed if their authoritative campaign_regions row disappears!
    arc_methods = [
        ("borders_parked", "enter_borders", {"slice": "slice1"}, True),
        ("legacy_active", "enter_legacy", {}, False),
        ("raven_active", "enter_raven", {"slice": "slice1"}, False),
        ("vasan_active", "enter_vasan", {"slice": "slice1"}, False),
        ("smoking_bay_active", "enter_smoking_bay", {"slice": "slice1"}, False),
    ]
    for label, method, params, park in arc_methods:
        arc_dir = tmp_path / f"missing_row_{label}"
        s_arc, st_arc = _make_l5_campaign(arc_dir, seed=642, level=8, xp=34000, gp=1500)
        execute_regional_arc_intent(s_arc, arc="hub", method=method, params=params, expected_revision=0)
        if park:
            execute_regional_arc_intent(s_arc, arc="hub", method="return_to_castle", params={}, expected_revision=1)
        with sqlite3.connect(arc_dir / "campaigns.sqlite3") as db:
            assert db.execute("DELETE FROM campaign_regions WHERE campaign_id=?", (s_arc.instance_id,)).rowcount == 1
            db.commit()
        with pytest.raises(RecordUnavailable, match="preserved"):
            CampaignStore(arc_dir).get_with_region(s_arc.instance_id)

    # 3. Clean non-regional campaign & untouched legacy sibling in a newly upgraded v2 DB both work cleanly!
    multi_dir = tmp_path / "multi_legacy_v1"
    _copy_fixture_bundle("regional_borders", multi_dir)
    cid_borders = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    # Add a second legacy campaign (regional_vasan) into the same v1 campaigns.sqlite3 + campaign_arcs.sqlite3.
    vasan_cid = MANIFEST["fixtures"]["regional_vasan"]["ids"]["campaign_id"]
    with sqlite3.connect(FIXTURES_ROOT / "regional_vasan" / "campaigns.sqlite3") as vdb:
        vasan_row = vdb.execute("SELECT id, party_id, revision, payload FROM campaigns WHERE id=?", (vasan_cid,)).fetchone()
    with sqlite3.connect(FIXTURES_ROOT / "regional_vasan" / "campaign_arcs.sqlite3") as vadb:
        vasan_arc_row = vadb.execute("SELECT owner_id, payload FROM arc_states WHERE owner_id=?", (vasan_cid,)).fetchone()
    with sqlite3.connect(multi_dir / "campaigns.sqlite3") as mdb:
        mdb.execute("INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)", vasan_row)
        mdb.commit()
    with sqlite3.connect(multi_dir / LEGACY_ARC_SIDECAR_FILENAME) as madb:
        madb.execute("INSERT INTO arc_states (owner_id, payload) VALUES (?, ?)", vasan_arc_row)
        madb.commit()

    # Migrate ONLY cid_borders (upgrades DB v1 -> v2, marks cid_borders region_required=1, leaves vasan_cid at 0).
    res_b = migrate_legacy_arc_sidecar(multi_dir, cid_borders)
    assert res_b.status == "imported"
    # Untouched sibling vasan_cid STILL resumes and migrates cleanly from its legacy sidecar!
    resumed_v = _resume_fresh(multi_dir, vasan_cid)
    assert project(resumed_v).regional_arcs.active_arc == "vasan"
    res_v = migrate_legacy_arc_sidecar(multi_dir, vasan_cid)
    assert res_v.status == "imported"

    # Tampering region_required=0 while campaign_regions row still exists fails closed!
    with sqlite3.connect(multi_dir / "campaigns.sqlite3") as mdb:
        mdb.execute("UPDATE campaigns SET region_required=0 WHERE id=?", (cid_borders,))
        mdb.commit()
    with pytest.raises(RecordUnavailable, match="preserved"):
        CampaignStore(multi_dir).get_with_region(cid_borders)

    # Damaged v2 schema missing region_required column fails closed without mutating file bytes!
    bad_v2_dir = tmp_path / "missing_region_required_col"
    bad_v2_dir.mkdir(parents=True, exist_ok=True)
    bad_v2_db = bad_v2_dir / "campaigns.sqlite3"
    with sqlite3.connect(bad_v2_db) as bdb:
        bdb.execute(
            "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, party_id TEXT UNIQUE NOT NULL, "
            "revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)"
        )
        bdb.execute(
            "CREATE TABLE campaign_regions (campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id), "
            "revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)"
        )
        bdb.execute("PRAGMA user_version = 2")
        bdb.commit()
    bad_v2_sha = _sha256(bad_v2_db)
    with pytest.raises(RecordUnavailable, match="regional database ownership constraints"):
        CampaignStore(bad_v2_dir)
    assert _sha256(bad_v2_db) == bad_v2_sha

    # Duplicate JSON key inside campaigns.payload fails closed preserving bytes!
    dup_camp_dir = tmp_path / "dup_campaign_payload"
    dup_sess, _ = _make_l5_campaign(dup_camp_dir, seed=649)
    with sqlite3.connect(dup_camp_dir / "campaigns.sqlite3") as ddb:
        raw_p = ddb.execute("SELECT payload FROM campaigns WHERE id=?", (dup_sess.instance_id,)).fetchone()[0]
        dup_p = raw_p.replace('"revision":', '"revision":99,"revision":', 1)
        ddb.execute("UPDATE campaigns SET payload=? WHERE id=?", (dup_p, dup_sess.instance_id))
        ddb.commit()
    with pytest.raises(RecordUnavailable, match="preserved"):
        CampaignStore(dup_camp_dir).get(dup_sess.instance_id)


# ---------------------------------------------------------------------------
# 9. Recheck Finding 2: fixed map completeness & strict v2 Slice 2 schema
# ---------------------------------------------------------------------------


def test_recheck2_single_entry_fixed_map_deletions_and_v2_slice2_missing_carryover_fail_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Recheck Finding 2: missing fixed quest/encounter/stock/clock keys and v2 Slice 2 missing slice1_* fail closed."""
    from adventure.borders_operations import BordersSlice2Session, BORDERS_SLICE2_P5_CARRYOVER_FIELDS
    from adventure.campaign_regions import decode_regional_snapshot_json
    from adventure.legacy_operations import LegacySlice1Session
    from adventure.raven_operations import RavenCampaignSession
    from adventure.smoking_bay_operations import SmokingBaySession
    from adventure.vasan_operations import VasanSlice1Session, VasanSlice2Session
    from campaign_arcs import StoredArcRecord
    from pydantic import ValidationError
    from session_runtime import SessionMiddleware
    from test_campaign_regional_combat_api import _SyncCampaignASGIApp, _SyncTab

    _forbid_legacy_arc_writes(monkeypatch)

    # 1. Legacy Borders Slice 1: deleting a single quest, encounter, or required signal/clock fails closed
    #    with RecordUnavailable, HTTP 409 on resume (NEVER 200 or 404!), unchanged bytes, and healthy sibling intact.
    def _mutate_borders_legacy(case_name: str, mutator) -> None:
        work = tmp_path / f"legacy_{case_name}"
        _copy_fixture_bundle("regional_borders", work)
        cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
        # Add a healthy sibling campaign into the same v1 campaigns.sqlite3.
        sibling_src = tmp_path / f"sib_src_{case_name}"
        _copy_fixture_bundle("exploration", sibling_src)
        sib_cid = MANIFEST["fixtures"]["exploration"]["ids"]["campaign_id"]
        with sqlite3.connect(sibling_src / "campaigns.sqlite3") as sdb:
            sib_row = sdb.execute(
                "SELECT id, party_id, revision, payload FROM campaigns WHERE id=?", (sib_cid,)
            ).fetchone()
        with sqlite3.connect(work / "campaigns.sqlite3") as wdb:
            wdb.execute("INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)", sib_row)
            wdb.commit()

        sidecar = work / LEGACY_ARC_SIDECAR_FILENAME
        with sqlite3.connect(sidecar) as adb:
            raw_outer = json.loads(
                adb.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0]
            )
            inner_b = json.loads(raw_outer["borders_json"])
            mutator(inner_b)
            raw_outer["borders_json"] = json.dumps(inner_b)
            adb.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(raw_outer), cid))
            adb.commit()

        campaigns_sha = _sha256(work / "campaigns.sqlite3")
        arcs_sha = _sha256(sidecar)
        store = CampaignStore(work)

        for op in (
            lambda: migrate_legacy_arc_sidecar(work, cid),
            lambda: store.get_with_region(cid),
            lambda: _resume_fresh(work, cid),
            lambda: export_campaigns_to_legacy_v1(work, tmp_path / f"exp_{case_name}"),
        ):
            with pytest.raises(RecordUnavailable, match="preserved"):
                op()
        assert not (tmp_path / f"exp_{case_name}").exists()

        set_store(JsonStore(work))
        try:
            mw = SessionMiddleware(_SyncCampaignASGIApp())
            tab = _SyncTab(mw)
            res = tab.post(f"/campaigns/{cid}/resume", {})
            assert res.status_code == 409, f"{case_name}: expected HTTP 409, got {res.status_code} ({res.text})"
            # Healthy sibling still resumes cleanly via HTTP!
            sib_res = tab.post(f"/campaigns/{sib_cid}/resume", {})
            assert sib_res.status_code == 200, sib_res.text
        finally:
            set_store(None)

        entries = {e.id: e for e in CampaignStore(work).list_entries()}
        assert entries[cid].record is None and entries[cid].unavailable_reason is not None
        assert entries[sib_cid].record is not None and entries[sib_cid].unavailable_reason is None
        assert _sha256(work / "campaigns.sqlite3") == campaigns_sha
        assert _sha256(sidecar) == arcs_sha

    _mutate_borders_legacy("drop_signal_watch", lambda b: b["quests"].pop("quest.bmb1.signal_watch"))
    _mutate_borders_legacy("drop_shore_scouts", lambda b: b["encounters"].pop("encounter.bmb1.shore_scouts"))
    _mutate_borders_legacy("drop_south_tower_signal", lambda b: b["k3_travel"]["signals"].pop("signal.bm.0912.south_tower"))
    _mutate_borders_legacy("drop_raider_watch_clock", lambda b: b["k3_travel"]["clocks"].pop("clock.bm.0912.raider_watch"))

    # 2. Promoted Borders Slice 2 in authoritative v2 `campaign_regions`: deleting ALL FIVE `slice1_*` keys
    #    (or any partial subset) MUST fail closed — historical 18-key Slice 2 shape is NEVER accepted in v2!
    for label, drop_keys in (
        ("all_five", BORDERS_SLICE2_P5_CARRYOVER_FIELDS),
        ("partial_one", ("slice1_quests",)),
        ("partial_four", BORDERS_SLICE2_P5_CARRYOVER_FIELDS[:4]),
    ):
        v2_work = tmp_path / f"v2_slice2_{label}"
        _copy_fixture_bundle("regional_borders", v2_work)
        cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
        sess = _resume_fresh(v2_work, cid)
        execute_regional_arc_intent(
            sess, arc="hub", method="enter_borders", params={"slice": "slice2"}, expected_revision=5
        )
        reg6 = CampaignStore(v2_work).get_region(cid)
        assert reg6 is not None and reg6.borders is not None and reg6.borders.slice == "slice2"
        assert reg6.borders.state.slice1_quests.get("quest.bmb1.signal_watch") == "active"

        # Add a healthy sibling campaign into the same v2 DB.
        sib_sess, _ = _make_l5_campaign(v2_work, seed=711, party_name=f"Healthy Sibling {label}")

        # Strip `drop_keys` from `campaign_regions.payload -> borders.state` for `cid` ONLY,
        # leaving `region_required = 1` and the legacy sidecar intact.
        with sqlite3.connect(v2_work / "campaigns.sqlite3") as db:
            raw_reg = json.loads(
                db.execute("SELECT payload FROM campaign_regions WHERE campaign_id=?", (cid,)).fetchone()[0]
            )
            for k in drop_keys:
                raw_reg["borders"]["state"].pop(k)
            db.execute(
                "UPDATE campaign_regions SET payload=? WHERE campaign_id=?",
                (json.dumps(raw_reg), cid),
            )
            db.commit()

        campaigns_sha = _sha256(v2_work / "campaigns.sqlite3")
        arcs_sha = _sha256(v2_work / LEGACY_ARC_SIDECAR_FILENAME)
        store = CampaignStore(v2_work)
        stale_cand = sess.saved_record().model_copy(deep=True)
        stale_cand.revision = stale_cand.snapshot.state.revision = 7

        for op in (
            lambda: store.get_with_region(cid),
            lambda: store.get_region(cid),
            lambda: _resume_fresh(v2_work, cid),
            lambda: migrate_legacy_arc_sidecar(v2_work, cid),
            lambda: store.put(stale_cand, expected_revision=6),
            lambda: export_campaigns_to_legacy_v1(v2_work, tmp_path / f"v2_exp_{label}"),
        ):
            with pytest.raises(RecordUnavailable, match="preserved"):
                op()
        assert not (tmp_path / f"v2_exp_{label}").exists()

        set_store(JsonStore(v2_work))
        try:
            mw = SessionMiddleware(_SyncCampaignASGIApp())
            tab = _SyncTab(mw)
            res = tab.post(f"/campaigns/{cid}/resume", {})
            assert res.status_code == 409, f"{label}: expected HTTP 409, got {res.status_code} ({res.text})"
            sib_res = tab.post(f"/campaigns/{sib_sess.instance_id}/resume", {})
            assert sib_res.status_code == 200, sib_res.text
        finally:
            set_store(None)

        entries = {e.id: e for e in CampaignStore(v2_work).list_entries()}
        assert entries[cid].record is None and entries[cid].unavailable_reason is not None
        assert entries[sib_sess.instance_id].record is not None and entries[sib_sess.instance_id].unavailable_reason is None
        assert _sha256(v2_work / "campaigns.sqlite3") == campaigns_sha
        assert _sha256(v2_work / LEGACY_ARC_SIDECAR_FILENAME) == arcs_sha

    # 3. Format-v2 ManualSave with all five `slice1_*` keys stripped from `regional_snapshot` fails closed too!
    ms_work = tmp_path / "v2_manual_slice2_stripped"
    _copy_fixture_bundle("regional_borders", ms_work)
    ms_cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    ms_sess = _resume_fresh(ms_work, ms_cid)
    execute_regional_arc_intent(
        ms_sess, arc="hub", method="enter_borders", params={"slice": "slice2"}, expected_revision=5
    )
    ms_saved = manual.write(ms_sess, SaveRequest(name="Promoted S2", revision=6), ms_work)
    with sqlite3.connect(ms_work / "campaign_manual_saves.sqlite3") as mdb:
        raw_ms = json.loads(mdb.execute("SELECT payload FROM saves WHERE id=?", (ms_saved.id,)).fetchone()[0])
        for k in BORDERS_SLICE2_P5_CARRYOVER_FIELDS:
            raw_ms["regional_snapshot"]["borders"]["state"].pop(k)
        mdb.execute("UPDATE saves SET payload=? WHERE id=?", (json.dumps(raw_ms), ms_saved.id))
        mdb.commit()
    with pytest.raises(RecordUnavailable, match="preserved"):
        ManualStore(ms_work).get(ms_saved.id)
    with pytest.raises(RecordUnavailable, match="preserved"):
        export_to_legacy_v1_layout(ms_work, tmp_path / "v2_manual_exp_fail", dispatch=campaign_api.dispatch)
    assert not (tmp_path / "v2_manual_exp_fail").exists()

    # 4. Genuine 18-field 19d20985 Slice 2 legacy sidecar MUST still import and normalize to full 23-field v2!
    hist_work = tmp_path / "historical_18_field_slice2"
    hist_sess, _ = _make_l5_campaign(hist_work, seed=719, party_name="Baseline S2 Import")
    # Write a genuine v1 DB + 18-field Slice 2 legacy sidecar (no slice1_* keys).
    execute_regional_arc_intent(
        hist_sess, arc="hub", method="enter_borders", params={"slice": "slice2"}, expected_revision=0
    )
    hist_v1 = tmp_path / "historical_18_field_v1"
    export_campaigns_to_legacy_v1(hist_work, hist_v1)
    with sqlite3.connect(hist_v1 / LEGACY_ARC_SIDECAR_FILENAME) as adb:
        raw_outer = json.loads(
            adb.execute("SELECT payload FROM arc_states WHERE owner_id=?", (hist_sess.instance_id,)).fetchone()[0]
        )
        inner_s2 = json.loads(raw_outer["borders_json"])
        for k in BORDERS_SLICE2_P5_CARRYOVER_FIELDS:
            assert k not in inner_s2
    assert migrate_legacy_arc_sidecar(hist_v1, hist_sess.instance_id).status == "imported"
    with sqlite3.connect(hist_v1 / "campaigns.sqlite3") as db:
        stored_reg = json.loads(
            db.execute(
                "SELECT payload FROM campaign_regions WHERE campaign_id=?", (hist_sess.instance_id,)
            ).fetchone()[0]
        )
        for k in BORDERS_SLICE2_P5_CARRYOVER_FIELDS:
            assert k in stored_reg["borders"]["state"] and stored_reg["borders"]["state"][k] == {}
    resumed_hist = _resume_fresh(hist_v1, hist_sess.instance_id)
    assert project(resumed_hist).regional_arcs.borders is not None
    assert project(resumed_hist).regional_arcs.borders.slice == "slice2"

    # 5. Fixed map single-entry deletions across ALL 5 arcs fail closed, while legitimately sparse maps pass!
    oid = str(uuid4())

    def _expect_rejected(stored_dict: dict) -> None:
        with pytest.raises((ValueError, ValidationError)):
            RegionalSnapshot.from_stored_arc_json(json.dumps(stored_dict), campaign_id=oid, revision=1)

    # Borders Slice 2 fixed encounters + promoted slice1_quests completeness
    b2_full = json.loads(BordersSlice2Session().dump_snapshot_json())
    b2_bad_enc = deepcopy(b2_full)
    b2_bad_enc["encounters"].pop("encounter.bmb2.black_pudding")
    _expect_rejected(
        StoredArcRecord(active_arc="borders", borders_slice="slice2", borders_json=json.dumps(b2_bad_enc)).model_dump(mode="json")
    )
    b2_partial_s1q = deepcopy(b2_full)
    b2_partial_s1q["slice1_quests"] = {"quest.bmb1.caravan_smoke": "offered", "quest.bmb1.causari_inquiry": "unheard"}
    _expect_rejected(
        StoredArcRecord(active_arc="borders", borders_slice="slice2", borders_json=json.dumps(b2_partial_s1q)).model_dump(mode="json")
    )
    # Sparse maps empty on fresh Slice 2 still pass!
    ok_b2 = RegionalSnapshot.from_stored_arc_json(
        StoredArcRecord(active_arc="borders", borders_slice="slice2", borders_json=json.dumps(b2_full)).model_dump_json(),
        campaign_id=oid,
        revision=1,
    )
    assert ok_b2.borders is not None and ok_b2.borders.state.slice1_quests == {}
    # And its canonical JSON round-trips through strict v2 decode!
    assert decode_regional_snapshot_json(ok_b2.canonical_json()) == ok_b2

    # Legacy Slice 1 fixed temple_scroll_stock
    leg_bad = json.loads(LegacySlice1Session().dump_snapshot_json())
    leg_bad["legacy_state"]["temple_scroll_stock"].pop("sunbeam")
    _expect_rejected(
        StoredArcRecord(active_arc="legacy", legacy_json=json.dumps(leg_bad)).model_dump(mode="json")
    )

    # Raven Slice 1 & 2 fixed shop_stock
    for r_slice in ("slice1", "slice2"):
        rv_bad = json.loads(RavenCampaignSession(slice_id=r_slice).dump_snapshot_json())
        rv_bad["raven_state"]["shop_stock"].pop("alchemists_fire")
        _expect_rejected(
            StoredArcRecord(active_arc="raven", raven_slice=r_slice, raven_json=json.dumps(rv_bad)).model_dump(mode="json")
        )

    # Vasan Slice 1 & 2 fixed quests, scroll_stock, and clocks
    v1_raw = VasanSlice1Session.create_new().export_schema13_payload()
    v1_bad_q = deepcopy(v1_raw)
    v1_bad_q["vasan_state"]["quests"].pop("quest.bmv.coastal_raiders")
    _expect_rejected(
        StoredArcRecord(active_arc="vasan", vasan_slice="slice1", vasan_json=json.dumps(v1_bad_q)).model_dump(mode="json")
    )
    v1_bad_scroll = deepcopy(v1_raw)
    v1_bad_scroll["vasan_state"]["scroll_stock"].pop("revivify")
    _expect_rejected(
        StoredArcRecord(active_arc="vasan", vasan_slice="slice1", vasan_json=json.dumps(v1_bad_scroll)).model_dump(mode="json")
    )
    v2_raw = VasanSlice2Session.create_standalone().export_schema13_payload()
    v2_bad_q = deepcopy(v2_raw)
    v2_bad_q["vasan_state"]["quests"].pop("quest.bmv.vasan_succession")
    _expect_rejected(
        StoredArcRecord(active_arc="vasan", vasan_slice="slice2", vasan_json=json.dumps(v2_bad_q)).model_dump(mode="json")
    )
    v2_bad_clk = deepcopy(v2_raw)
    v2_bad_clk["k3_travel"]["clocks"].pop("clock.bm.1406.sunrise_raid")
    _expect_rejected(
        StoredArcRecord(active_arc="vasan", vasan_slice="slice2", vasan_json=json.dumps(v2_bad_clk)).model_dump(mode="json")
    )

    # Smoking Bay Slice 1 & 2 fixed clocks & factions
    sb1_raw = SmokingBaySession(slice_unlocked=1).export_schema13_payload()
    sb1_bad_clk = deepcopy(sb1_raw)
    sb1_bad_clk["k3"]["clocks"].pop("clock.bm.2714.crystalline_rebuild")
    _expect_rejected(
        StoredArcRecord(active_arc="smoking_bay", smoking_bay_slice="slice1", smoking_bay_json=json.dumps(sb1_bad_clk)).model_dump(mode="json")
    )
    sb1_bad_fac = deepcopy(sb1_raw)
    sb1_bad_fac["k1"]["standings"].pop("faction.bm.azure_court")
    _expect_rejected(
        StoredArcRecord(active_arc="smoking_bay", smoking_bay_slice="slice1", smoking_bay_json=json.dumps(sb1_bad_fac)).model_dump(mode="json")
    )


# ---------------------------------------------------------------------------
# 10. Recheck Findings 3 & 4: atomic export publication & read-only source
# ---------------------------------------------------------------------------


def test_recheck3_reverse_exporters_publish_atomically_and_report_published_sidecar_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Recheck Finding 3: reverse exporters publish verified outputs in one atomic directory rename and report exact published hashes."""
    import os
    import shutil

    src = tmp_path / "src_pub"
    _copy_fixture_bundle("regional_borders", src)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    assert migrate_legacy_arc_sidecar(src, cid).status == "imported"
    src_shas = {
        fname: _sha256(src / fname)
        for fname in ("campaigns.sqlite3", LEGACY_ARC_SIDECAR_FILENAME, "campaign_manual_saves.sqlite3")
    }

    # 1. Simulated post-copy metadata failure on target / campaigns.sqlite3 must NEVER leave partial output.
    orig_copy2 = shutil.copy2
    for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
        dst_copy = tmp_path / f"fail_copy_{exporter.__name__}"

        def _failing_copy2(s, d, *args, _dst=dst_copy, **kwargs):
            res = orig_copy2(s, d, *args, **kwargs)
            if Path(d).resolve() == (_dst / "campaigns.sqlite3").resolve():
                raise OSError("simulated_metadata_failure_after_copy")
            return res

        with monkeypatch.context() as mp:
            mp.setattr(shutil, "copy2", _failing_copy2)
            try:
                exporter(src, dst_copy)
            except OSError:
                # If an implementation still calls copy2 into dst, it MUST NOT leave selectable partial files!
                assert not (dst_copy / "campaigns.sqlite3").exists()
                assert not dst_copy.exists()
            else:
                # Atomic staging + directory rename bypasses copy2 into dst completely and produces a complete verified layout!
                assert (dst_copy / "campaigns.sqlite3").is_file()
                assert (dst_copy / LEGACY_ARC_SIDECAR_FILENAME).is_file()
                resumed = _resume_fresh(dst_copy, cid)
                assert project(resumed).regional_arcs.active_arc == "borders"

    # 2. Simulated final atomic publication failure (os.rename) leaves ZERO target directory,
    #    ZERO leftover staging directories, and preserves source byte-identically.
    orig_rename = os.rename
    for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
        pub_parent = tmp_path / f"pub_parent_{exporter.__name__}"
        pub_parent.mkdir(parents=True, exist_ok=True)
        dst_fail = pub_parent / "published_target"

        def _failing_rename(s, d, *args, _dst=dst_fail, **kwargs):
            if Path(d).resolve() == _dst.resolve():
                raise OSError("simulated_atomic_rename_failure")
            return orig_rename(s, d, *args, **kwargs)

        with monkeypatch.context() as mp:
            mp.setattr(os, "rename", _failing_rename)
            with pytest.raises(OSError, match="simulated_atomic_rename_failure"):
                exporter(src, dst_fail)
        assert not dst_fail.exists()
        assert list(pub_parent.iterdir()) == [], f"Leftover staging artifacts in {pub_parent}: {list(pub_parent.iterdir())}"
        for fname, sha in src_shas.items():
            assert _sha256(src / fname) == sha

    # 3. Existing-target safeguards: refuse populated directory or existing file without modifying anything.
    existing_dir = tmp_path / "existing_populated"
    existing_dir.mkdir()
    marker = existing_dir / "keep_me.txt"
    marker.write_text("do-not-touch", encoding="utf-8")
    marker_sha = _sha256(marker)
    for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
        with pytest.raises(FileExistsError):
            exporter(src, existing_dir)
    assert marker.is_file() and _sha256(marker) == marker_sha

    existing_file = tmp_path / "existing_file"
    existing_file.write_text("file-target", encoding="utf-8")
    for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
        with pytest.raises(FileExistsError):
            exporter(src, existing_file)
    assert existing_file.read_text(encoding="utf-8") == "file-target"

    # 4. Successful full export reports EXACT published hashes across outer AND nested reports!
    ok_parent = tmp_path / "ok_parent"
    ok_parent.mkdir()
    dst_ok = ok_parent / "final_v1"
    report = export_to_legacy_v1_layout(src, dst_ok)
    assert list(ok_parent.iterdir()) == [dst_ok], f"Unexpected leftover files beside target: {list(ok_parent.iterdir())}"
    final_camp_sha = _sha256(dst_ok / "campaigns.sqlite3")
    final_man_sha = _sha256(dst_ok / "campaign_manual_saves.sqlite3")
    final_arcs_sha = _sha256(dst_ok / LEGACY_ARC_SIDECAR_FILENAME)
    assert report.campaigns is not None
    assert report.campaigns.target_root == str(dst_ok.resolve())
    assert report.campaigns.campaigns_sha256 == final_camp_sha
    assert report.manual_saves_sha256 == final_man_sha
    assert report.arcs_sha256 == final_arcs_sha
    assert report.campaigns.arcs_sha256 == final_arcs_sha
    for fname, sha in src_shas.items():
        assert _sha256(src / fname) == sha


def test_recheck4_reverse_exporters_read_source_strictly_readonly_and_reject_empty_or_unversioned_dbs(
    tmp_path: Path,
):
    """Recheck Finding 4: reverse exporters open source DBs read-only without initializing 0-byte/unversioned files."""
    # 1. 0-byte, VACUUMed table-free user_version=0, and truncated campaigns.sqlite3 all fail closed without mutation.
    for variant in ("zero_byte", "vacuumed_unversioned", "truncated_garbage"):
        for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
            src = tmp_path / f"src_{variant}_{exporter.__name__}"
            src.mkdir()
            db_path = src / "campaigns.sqlite3"
            if variant == "zero_byte":
                db_path.touch()
            elif variant == "vacuumed_unversioned":
                with sqlite3.connect(db_path) as db:
                    db.execute("VACUUM")
            else:
                db_path.write_bytes(b"SQLite format 3\x00truncated")
            size_before = db_path.stat().st_size
            sha_before = _sha256(db_path)
            dst = tmp_path / f"dst_{variant}_{exporter.__name__}"

            with pytest.raises(RecordUnavailable, match="preserved"):
                exporter(src, dst)
            assert db_path.stat().st_size == size_before, f"{variant}/{exporter.__name__} mutated source size!"
            assert _sha256(db_path) == sha_before, f"{variant}/{exporter.__name__} mutated source bytes!"
            assert not dst.exists()

    # 2. 0-byte and VACUUMed table-free campaign_manual_saves.sqlite3 also fail closed without mutating source.
    for variant in ("zero_byte", "vacuumed_unversioned"):
        src_m = tmp_path / f"src_manual_{variant}"
        src_m.mkdir()
        mdb_path = src_m / "campaign_manual_saves.sqlite3"
        if variant == "zero_byte":
            mdb_path.touch()
        else:
            with sqlite3.connect(mdb_path) as mdb:
                mdb.execute("VACUUM")
        size_before = mdb_path.stat().st_size
        sha_before = _sha256(mdb_path)
        dst_m = tmp_path / f"dst_manual_{variant}"
        with pytest.raises(RecordUnavailable, match="preserved"):
            export_to_legacy_v1_layout(src_m, dst_m)
        assert mdb_path.stat().st_size == size_before
        assert _sha256(mdb_path) == sha_before
        assert not dst_m.exists()

    # 3. Manual-only layout (absent campaigns.sqlite3, valid manual saves) still exports cleanly!
    man_only = tmp_path / "manual_only_src"
    _copy_fixture_bundle("regional_borders", man_only)
    (man_only / "campaigns.sqlite3").unlink()
    dst_man_only = tmp_path / "manual_only_dst"
    man_report = export_to_legacy_v1_layout(man_only, dst_man_only)
    assert man_report.campaigns is None
    assert not (dst_man_only / "campaigns.sqlite3").exists()
    assert (dst_man_only / "campaign_manual_saves.sqlite3").is_file()
    assert (dst_man_only / LEGACY_ARC_SIDECAR_FILENAME).is_file()
    assert man_report.arcs_sha256 == _sha256(dst_man_only / LEGACY_ARC_SIDECAR_FILENAME)

    # 4. Normal fresh CampaignStore creation in an empty directory still initializes v2 schema cleanly!
    fresh_dir = tmp_path / "fresh_store_init"
    fresh_store = CampaignStore(fresh_dir)
    assert _db_user_version(fresh_store.path) == DB_VERSION_CURRENT
    assert fresh_store.list_records() == []


# ---------------------------------------------------------------------------
# 11. Recheck-2 Blockers 3 & 4: complete regional ledgers & read-only exporters
# ---------------------------------------------------------------------------


def test_recheck2_blocker3_all_44_regional_ledger_deletions_and_additional_fixed_maps_fail_closed(
    tmp_path: Path,
):
    """Blocker 3: all 44 independent deletion cases plus additional fixed initialized maps fail closed on v1 and v2."""
    from pydantic import ValidationError
    from adventure.borders_operations import BordersSlice2Session
    from adventure.campaign_regions import decode_regional_snapshot_json
    from adventure.legacy_operations import LegacySlice1Session
    from adventure.vasan_operations import VasanSlice1Session, VasanSlice2Session
    from campaign_arcs import StoredArcRecord, execute_regional_arc_intent
    from session_runtime import SessionMiddleware
    from test_campaign_regional_combat_api import _SyncCampaignASGIApp, _SyncTab

    # Prepare one healthy sibling campaign row to insert alongside every damaged test database.
    sib_dir = tmp_path / "healthy_sibling"
    _copy_fixture_bundle("exploration", sib_dir)
    sib_cid = MANIFEST["fixtures"]["exploration"]["ids"]["campaign_id"]
    with sqlite3.connect(sib_dir / "campaigns.sqlite3") as sdb:
        sib_row = sdb.execute(
            "SELECT id, party_id, revision, payload FROM campaigns WHERE id=?", (sib_cid,)
        ).fetchone()
    assert sib_row is not None

    def _dir_hashes(root: Path) -> dict[str, tuple[int, str]]:
        return {p.name: (p.stat().st_size, _sha256(p)) for p in root.iterdir() if p.is_file()}

    def _discover_initialized_maps(obj: Any, path: tuple[str, ...] = ()):
        if not isinstance(obj, dict):
            return
        for key, value in obj.items():
            if (
                key
                in (
                    "clocks",
                    "signals",
                    "standings",
                    "knowledge",
                    "quests",
                    "encounters",
                    "temple_scroll_stock",
                    "shop_stock",
                    "scroll_stock",
                    "large_forces",
                )
                and isinstance(value, dict)
                and value
            ):
                yield path + (key,), value
            else:
                yield from _discover_initialized_maps(value, path + (key,))

    preferred_targets = {
        "quests": "quest.bmb1.signal_watch",
        "encounters": "encounter.bmb1.shore_scouts",
        "signals": "signal.bm.0912.south_tower",
        "shop_stock": "alchemists_fire",
        "temple_scroll_stock": "sunbeam",
        "scroll_stock": "revivify",
        "standings": "faction.bm.azure_court",
    }

    cases_exercised = 0
    for arc_key in ("borders", "legacy", "raven", "vasan", "smoking_bay"):
        orig = tmp_path / f"orig_{arc_key}"
        if arc_key in ("legacy", "raven"):
            seed_dir = tmp_path / f"seed_{arc_key}"
            sess, _ = _make_l5_campaign(seed_dir, level=8, xp=34_000, gp=1500)
            cid = sess.instance_id
            execute_regional_arc_intent(
                sess,
                arc="hub",
                method=f"enter_{arc_key}",
                params={} if arc_key == "legacy" else {"slice": "slice1"},
                expected_revision=sess.state.revision,
            )
            export_campaigns_to_legacy_v1(seed_dir, orig)
        else:
            _copy_fixture_bundle(f"regional_{arc_key}", orig)
            cid = MANIFEST["fixtures"][f"regional_{arc_key}"]["ids"]["campaign_id"]

        with sqlite3.connect(orig / "campaigns.sqlite3") as db:
            db.execute(
                "INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)",
                sib_row,
            )
            db.commit()

        with sqlite3.connect(orig / LEGACY_ARC_SIDECAR_FILENAME) as adb:
            raw_arc = json.loads(
                adb.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0]
            )
        inner = json.loads(raw_arc[f"{arc_key}_json"])

        for idx, (path, mapping) in enumerate(_discover_initialized_maps(inner)):
            # Legacy k1_factions.knowledge is legitimately sparse in standalone LegacySlice1Session;
            # Borders Slice 1, Vasan, and Smoking Bay always initialize fixed knowledge sets.
            if arc_key == "legacy" and path[-1] == "knowledge":
                continue
            if path[-1] == "clocks":
                target = (
                    "clock.bm.0912.raider_watch"
                    if arc_key in ("borders", "legacy")
                    else ("clock.bm.1406.sunrise_raid" if arc_key == "vasan" else "clock.bm.2714.crystalline_rebuild")
                )
            elif path[-1] == "large_forces":
                target = "force.bm.1406.egil_fleet" if arc_key == "vasan" else "force.bm.0107.sigrun"
            else:
                target = preferred_targets.get(path[-1])
            remove_key = target if target in mapping else sorted(mapping)[0]

            for db_ver in (1, 2):
                case_dir = tmp_path / f"del_{arc_key}_{idx}_v{db_ver}"
                shutil.copytree(orig, case_dir)
                if db_ver == 2:
                    assert migrate_legacy_arc_sidecar(case_dir, cid).status == "imported"

                db_file = case_dir / (LEGACY_ARC_SIDECAR_FILENAME if db_ver == 1 else "campaigns.sqlite3")
                table, col = ("arc_states", "owner_id") if db_ver == 1 else ("campaign_regions", "campaign_id")
                with sqlite3.connect(db_file) as db:
                    stored_obj = json.loads(
                        db.execute(f"SELECT payload FROM {table} WHERE {col}=?", (cid,)).fetchone()[0]
                    )
                    inner_obj = (
                        json.loads(stored_obj[f"{arc_key}_json"])
                        if db_ver == 1
                        else stored_obj[arc_key]["state" if arc_key in ("borders", "smoking_bay") else "payload"]
                    )
                    cursor = inner_obj
                    for step in path:
                        cursor = cursor[step]
                    del cursor[remove_key]
                    if db_ver == 1:
                        stored_obj[f"{arc_key}_json"] = json.dumps(inner_obj)
                    db.execute(
                        f"UPDATE {table} SET payload=? WHERE {col}=?",
                        (json.dumps(stored_obj), cid),
                    )
                    db.commit()

                before = _dir_hashes(case_dir)
                store = CampaignStore(case_dir)
                with pytest.raises(RecordUnavailable):
                    store.get_with_region(cid)

                entries = {entry.id: entry for entry in store.list_entries()}
                assert entries[cid].record is None and entries[cid].unavailable_reason
                assert entries[sib_cid].record is not None and entries[sib_cid].unavailable_reason is None

                set_store(JsonStore(case_dir))
                try:
                    tab = _SyncTab(SessionMiddleware(_SyncCampaignASGIApp()))
                    bad_resp = tab.post(f"/campaigns/{cid}/resume", {})
                    assert bad_resp.status_code == 409, (
                        f"{arc_key} v{db_ver} {'.'.join(path)}[{remove_key}] returned {bad_resp.status_code}"
                    )
                    if idx == 0:
                        sib_resp = tab.post(f"/campaigns/{sib_cid}/resume", {})
                        assert sib_resp.status_code == 200
                finally:
                    set_store(None)

                with pytest.raises(RecordUnavailable):
                    migrate_legacy_arc_sidecar(case_dir, cid)
                with pytest.raises(RecordUnavailable):
                    export_campaigns_to_legacy_v1(case_dir, tmp_path / f"exp_{case_dir.name}")
                with pytest.raises(RecordUnavailable):
                    export_to_legacy_v1_layout(case_dir, tmp_path / f"expfull_{case_dir.name}")

                # Ordinary store.put on damaged campaign fails closed with RecordUnavailable (no v2 fallback to legacy sidecar).
                with sqlite3.connect(case_dir / "campaigns.sqlite3") as cdb:
                    raw_camp = cdb.execute("SELECT payload FROM campaigns WHERE id=?", (cid,)).fetchone()[0]
                rec_obj = CampaignRecord.model_validate_json(raw_camp)
                next_rec = rec_obj.model_copy(deep=True)
                next_rec.revision = next_rec.snapshot.state.revision = rec_obj.revision + 1
                with pytest.raises(RecordUnavailable):
                    store.put(next_rec, expected_revision=rec_obj.revision)

                assert _dir_hashes(case_dir) == before, f"{arc_key} v{db_ver} {path} mutated source bytes"
                cases_exercised += 1

    # Covers all 44 matrix cases plus additional fixed knowledge-map cases across Borders/Vasan/Smoking Bay.
    assert cases_exercised >= 52

    # Additional Blocker 3 edge cases:
    # (a) Deleting ALL clocks/signals/forces from an integrated v2 Legacy campaign fails closed on read/resume/export
    #     even though standalone LegacySlice1Session() legitimately starts with empty k3_travel.
    leg_wipe_dir = tmp_path / "legacy_v2_wipe_k3"
    leg_sess, _ = _make_l5_campaign(leg_wipe_dir, level=8, xp=34_000, gp=1500)
    leg_cid = leg_sess.instance_id
    execute_regional_arc_intent(leg_sess, arc="hub", method="enter_legacy", params={}, expected_revision=0)
    leg_save = manual.write(leg_sess, SaveRequest(name="Legacy V2 Checkpoint", revision=1), leg_wipe_dir)
    with sqlite3.connect(leg_wipe_dir / "campaigns.sqlite3") as db:
        reg_obj = json.loads(
            db.execute("SELECT payload FROM campaign_regions WHERE campaign_id=?", (leg_cid,)).fetchone()[0]
        )
        reg_obj["legacy"]["payload"]["k3_travel"]["clocks"] = {}
        reg_obj["legacy"]["payload"]["k3_travel"]["signals"] = {}
        reg_obj["legacy"]["payload"]["k3_travel"]["large_forces"] = {}
        db.execute("UPDATE campaign_regions SET payload=? WHERE campaign_id=?", (json.dumps(reg_obj), leg_cid))
        db.commit()
    with pytest.raises(RecordUnavailable):
        CampaignStore(leg_wipe_dir).get_with_region(leg_cid)

    # (b) Damaged format-v2 manual save (missing force.bm.0107.sigrun in Legacy) fails load_branch with RecordUnavailable.
    with sqlite3.connect(leg_wipe_dir / "campaign_manual_saves.sqlite3") as mdb:
        ms_obj = json.loads(mdb.execute("SELECT payload FROM saves WHERE id=?", (leg_save.id,)).fetchone()[0])
        del ms_obj["regional_snapshot"]["legacy"]["payload"]["k3_travel"]["large_forces"]["force.bm.0107.sigrun"]
        mdb.execute("UPDATE saves SET payload=? WHERE id=?", (json.dumps(ms_obj), leg_save.id))
        mdb.commit()
    with pytest.raises(RecordUnavailable):
        manual.load_branch(leg_save.id, leg_wipe_dir, CampaignStore(leg_wipe_dir), campaign_api.dispatch)

    # (c) Legitimate historical/standalone sparse shapes stay readable!
    oid = str(uuid4())
    # Standalone Vasan Slice 2 has empty large_forces={} and only 2 Slice 2 quests.
    v2_standalone = VasanSlice2Session.create_standalone().export_schema13_payload()
    assert v2_standalone["k3_travel"]["large_forces"] == {}
    ok_v2 = RegionalSnapshot.from_stored_arc_json(
        StoredArcRecord(active_arc="vasan", vasan_slice="slice2", vasan_json=json.dumps(v2_standalone)).model_dump_json(),
        campaign_id=oid,
        revision=1,
    )
    assert decode_regional_snapshot_json(ok_v2.canonical_json()) == ok_v2

    # Standalone LegacySlice1Session has empty k3_travel clocks/signals/large_forces and empty k1 knowledge.
    leg_standalone = LegacySlice1Session().dump_snapshot_json()
    ok_leg = RegionalSnapshot.from_stored_arc_json(
        StoredArcRecord(active_arc="legacy", legacy_json=leg_standalone).model_dump_json(),
        campaign_id=oid,
        revision=1,
    )
    assert decode_regional_snapshot_json(ok_leg.canonical_json()) == ok_leg

    # Standalone Borders Slice 2 has empty k1_factions.knowledge and empty sparse maps, but requires force.bm.0107.sigrun.
    b2_raw = json.loads(BordersSlice2Session().dump_snapshot_json())
    ok_b2 = RegionalSnapshot.from_stored_arc_json(
        StoredArcRecord(active_arc="borders", borders_slice="slice2", borders_json=json.dumps(b2_raw)).model_dump_json(),
        campaign_id=oid,
        revision=1,
    )
    assert decode_regional_snapshot_json(ok_b2.canonical_json()) == ok_b2
    del b2_raw["k3_travel"]["large_forces"]["force.bm.0107.sigrun"]
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.from_stored_arc_json(
            StoredArcRecord(active_arc="borders", borders_slice="slice2", borders_json=json.dumps(b2_raw)).model_dump_json(),
            campaign_id=oid,
            revision=1,
        )

    # Vasan Slice 1 outer vs nested ledger mismatch is rejected cleanly.
    v1_raw = VasanSlice1Session.create_new().export_schema13_payload()
    v1_raw["vasan_state"]["k3_travel"]["clocks"]["clock.bm.1406.sunrise_raid"]["status"] = "active"
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.from_stored_arc_json(
            StoredArcRecord(active_arc="vasan", vasan_slice="slice1", vasan_json=json.dumps(v1_raw)).model_dump_json(),
            campaign_id=oid,
            revision=1,
        )


def test_recheck2_blocker4_both_exporters_reject_damaged_manual_db_readonly_and_preserve_valid_layouts(
    tmp_path: Path,
):
    """Blocker 4: both exporters validate a present manual DB strictly read-only before staging/publishing."""
    src_v1 = tmp_path / "template_v1"
    _copy_fixture_bundle("regional_borders", src_v1)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]

    src_v2 = tmp_path / "template_v2"
    shutil.copytree(src_v1, src_v2)
    assert migrate_legacy_arc_sidecar(src_v2, cid).status == "imported"

    valid_manual_bytes = (src_v1 / "campaign_manual_saves.sqlite3").read_bytes()

    def _dir_hashes(root: Path) -> dict[str, tuple[int, str]]:
        return {p.name: (p.stat().st_size, _sha256(p)) for p in root.iterdir() if p.is_file()}

    # 1. Both exporters refuse zero-byte, VACUUM table-free user_version=0, 137-byte truncated,
    #    1-byte tail-truncated, and corrupt-JSON manual DBs — both alongside healthy v1/v2 campaigns
    #    and when campaigns.sqlite3 is absent — with zero source mutation and zero target/staging artifacts.
    for layout in ("v1_with_campaign", "v2_with_campaign", "manual_only_damaged"):
        for shape in ("zero_byte", "vacuumed_unversioned", "truncated_137", "truncated_minus_1", "corrupt_json"):
            for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
                case_parent = tmp_path / f"b4_{layout}_{shape}_{exporter.__name__}"
                case_parent.mkdir(parents=True, exist_ok=True)
                case_src = case_parent / "source"
                case_src.mkdir()
                if layout == "v1_with_campaign":
                    shutil.copy2(src_v1 / "campaigns.sqlite3", case_src / "campaigns.sqlite3")
                    shutil.copy2(src_v1 / LEGACY_ARC_SIDECAR_FILENAME, case_src / LEGACY_ARC_SIDECAR_FILENAME)
                elif layout == "v2_with_campaign":
                    shutil.copy2(src_v2 / "campaigns.sqlite3", case_src / "campaigns.sqlite3")

                mdb = case_src / "campaign_manual_saves.sqlite3"
                if shape == "zero_byte":
                    mdb.touch()
                elif shape == "vacuumed_unversioned":
                    with sqlite3.connect(mdb) as db:
                        db.execute("VACUUM")
                elif shape == "truncated_137":
                    mdb.write_bytes(valid_manual_bytes[:137])
                elif shape == "truncated_minus_1":
                    mdb.write_bytes(valid_manual_bytes[:-1])
                else:
                    with sqlite3.connect(mdb) as db:
                        db.execute("CREATE TABLE saves (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
                        db.execute("INSERT INTO saves (id, payload) VALUES ('bad-save', '{not-json')")
                        db.commit()

                before = _dir_hashes(case_src)
                dst = case_parent / "target"
                with pytest.raises(RecordUnavailable, match="preserved"):
                    exporter(case_src, dst)
                assert _dir_hashes(case_src) == before, f"{layout}/{shape}/{exporter.__name__} mutated source"
                assert not dst.exists()
                assert list(case_parent.iterdir()) == [case_src], (
                    f"Leftover staging artifacts for {layout}/{shape}/{exporter.__name__}: {list(case_parent.iterdir())}"
                )

    # 2. Healthy campaign-only layout (NO campaign_manual_saves.sqlite3) still exports cleanly with accurate hashes.
    camp_only_parent = tmp_path / "healthy_campaign_only"
    camp_only_parent.mkdir()
    camp_only_src = camp_only_parent / "source"
    camp_only_src.mkdir()
    shutil.copy2(src_v2 / "campaigns.sqlite3", camp_only_src / "campaigns.sqlite3")
    before_co = _dir_hashes(camp_only_src)
    camp_only_dst = camp_only_parent / "target"
    co_report = export_campaigns_to_legacy_v1(camp_only_src, camp_only_dst)
    assert _dir_hashes(camp_only_src) == before_co
    assert co_report.target_db_user_version == DB_VERSION_V1
    assert co_report.campaigns_sha256 == _sha256(camp_only_dst / "campaigns.sqlite3")
    assert co_report.arcs_sha256 == _sha256(camp_only_dst / LEGACY_ARC_SIDECAR_FILENAME)
    assert not (camp_only_dst / "campaign_manual_saves.sqlite3").exists()
    assert project(_resume_fresh(camp_only_dst, cid)).regional_arcs.active_arc == "borders"

    # 3. Healthy manual-only layout still exports cleanly via export_to_legacy_v1_layout.
    man_only_src = tmp_path / "healthy_manual_only_src"
    man_only_src.mkdir()
    shutil.copy2(src_v1 / "campaign_manual_saves.sqlite3", man_only_src / "campaign_manual_saves.sqlite3")
    shutil.copy2(src_v1 / LEGACY_ARC_SIDECAR_FILENAME, man_only_src / LEGACY_ARC_SIDECAR_FILENAME)
    man_only_dst = tmp_path / "healthy_manual_only_dst"
    man_report = export_to_legacy_v1_layout(man_only_src, man_only_dst)
    assert man_report.campaigns is None
    assert man_report.manual_saves_sha256 == _sha256(man_only_dst / "campaign_manual_saves.sqlite3")
    assert man_report.arcs_sha256 == _sha256(man_only_dst / LEGACY_ARC_SIDECAR_FILENAME)

    # 4. Normal fresh CampaignStore initialization in an empty directory still works.
    fresh = CampaignStore(tmp_path / "fresh_v2_dir")
    assert _db_user_version(fresh.path) == DB_VERSION_CURRENT
    assert fresh.list_records() == []


# Recheck 3. Damage is injected only after a normal commit, on disposable databases.
_SIGNAL_FACT = "fact.bm.0912.signal_chain_verified"


def _bundle_hashes(root: Path) -> dict[str, str]:
    return {path.name: _sha256(path) for path in root.iterdir() if path.is_file()}


def _damage_shared_copy(payload: dict, damage: str) -> None:
    if damage == "witnessed":
        fact = payload["k1_factions"]["knowledge"].pop(_SIGNAL_FACT)
        assert fact["status"] == "witnessed" and fact["recorded_round"] == 1240 and fact["evidence_note"]
    elif damage in ("note", "round", "status"):
        fact = payload["k1_factions"]["knowledge"][_SIGNAL_FACT]
        assert fact["status"] == "witnessed" and fact["recorded_round"] == 1240 and fact["evidence_note"]
        field, value = {"note": ("evidence_note", None), "round": ("recorded_round", 0), "status": ("status", "unheard")}[damage]
        fact[field] = value
    elif damage == "knowledge":
        del payload["k1_factions"]["knowledge"]["rumor.bm.17"]
    elif damage == "standing":
        del payload["k1_factions"]["standings"]["faction.bm.azure_court"]
    elif damage == "clock":
        del payload["k3_travel"]["clocks"]["clock.bmr.hydra_drive"]
    elif damage == "force":
        del payload["k3_travel"]["large_forces"]["force.bmr.slaves_1807"]
    elif damage == "wipe":
        for field in ("clocks", "signals", "large_forces"):
            payload["k3_travel"][field].clear()
    elif damage in ("k1_factions", "k3_travel"):
        payload[damage] = None
    else:
        raise AssertionError(damage)


@pytest.mark.parametrize("layout", [1, 2])
@pytest.mark.parametrize("arc", ["borders", "slice2", "legacy", "parked"])
def test_recheck3_integrated_ledger_loss_is_unavailable_before_reentry(tmp_path, layout, arc):
    from session_runtime import SessionMiddleware
    from test_campaign_regional_combat_api import _SyncCampaignASGIApp, _SyncTab

    template = tmp_path / "template"
    if arc == "borders":
        _copy_fixture_bundle("regional_borders", template)
        cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    else:
        session, _ = _make_l5_campaign(tmp_path / "native", level=8, xp=34000, gp=1500)
        cid = session.instance_id
        execute_regional_arc_intent(
            session, arc="hub", method="enter_borders" if arc == "slice2" else "enter_legacy",
            params={"slice": "slice2"} if arc == "slice2" else {}, expected_revision=0,
        )
        if arc == "parked":
            execute_regional_arc_intent(session, arc="hub", method="return_to_castle", params={}, expected_revision=1)
        export_campaigns_to_legacy_v1(tmp_path / "native", template)
    if layout == 2:
        assert migrate_legacy_arc_sidecar(template, cid).status == "imported"
    sib = tmp_path / "sibling"
    _copy_fixture_bundle("exploration", sib)
    with sqlite3.connect(sib / "campaigns.sqlite3") as db:
        sibling = db.execute("SELECT id, party_id, revision, payload FROM campaigns").fetchone()
    with sqlite3.connect(template / "campaigns.sqlite3") as db:
        db.execute("INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)", sibling)

    owner_faults = ["knowledge", "clock", "force", "standing", "wipe"]
    region_faults = ["knowledge", "wipe"]
    if arc == "borders":
        owner_faults.extend(["witnessed", "note", "round", "status"])
        region_faults.extend(["note", "round", "status"])
    if arc in ("legacy", "parked"):
        region_faults.extend(["k1_factions", "k3_travel"])
    for fault in [*("owner-" + name for name in owner_faults), *region_faults]:
        root = shutil.copytree(template, tmp_path / fault)
        resumed = _resume_fresh(root, cid) if fault in ("owner-witnessed", "owner-note") else None
        if resumed:
            original = read_authoritative_region(resumed).borders.state.k1_factions.knowledge[_SIGNAL_FACT]
            assert original.status == "witnessed" and original.recorded_round == 1240 and original.evidence_note
        if fault.startswith("owner-"):
            with sqlite3.connect(root / "campaigns.sqlite3") as db:
                obj = json.loads(db.execute("SELECT payload FROM campaigns WHERE id=?", (cid,)).fetchone()[0])
                _damage_shared_copy(obj["snapshot"]["state"], fault.removeprefix("owner-"))
                db.execute("UPDATE campaigns SET payload=? WHERE id=?", (json.dumps(obj), cid))
        else:
            key = "borders" if arc in ("borders", "slice2") else "legacy"
            if layout == 1:
                with sqlite3.connect(root / LEGACY_ARC_SIDECAR_FILENAME) as db:
                    obj = json.loads(db.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0])
                    inner = json.loads(obj[key + "_json"])
                    _damage_shared_copy(inner, fault)
                    obj[key + "_json"] = json.dumps(inner)
                    db.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(obj), cid))
            else:
                with sqlite3.connect(root / "campaigns.sqlite3") as db:
                    obj = json.loads(db.execute("SELECT payload FROM campaign_regions WHERE campaign_id=?", (cid,)).fetchone()[0])
                    _damage_shared_copy(obj[key]["state" if key == "borders" else "payload"], fault)
                    db.execute("UPDATE campaign_regions SET payload=? WHERE campaign_id=?", (json.dumps(obj), cid))

        before = _bundle_hashes(root)
        store = CampaignStore(root)
        with pytest.raises(RecordUnavailable):
            store.get_with_region(cid)
        listing = {entry.id: entry for entry in store.list_entries()}
        assert listing[cid].record is None and listing[cid].unavailable_reason
        assert listing[sibling[0]].record == store.get(sibling[0])
        set_store(JsonStore(root))
        try:
            tab = _SyncTab(SessionMiddleware(_SyncCampaignASGIApp()))
            assert tab.post(f"/campaigns/{cid}/resume", {}).status_code == 409
            if fault == "owner-knowledge":
                assert tab.post(f"/campaigns/{sibling[0]}/resume", {}).status_code == 200
        finally:
            set_store(None)
        with pytest.raises(RecordUnavailable):
            migrate_legacy_arc_sidecar(root, cid)
        for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
            with pytest.raises(RecordUnavailable):
                exporter(root, tmp_path / "rejected")
            assert not (tmp_path / "rejected").exists()
        if resumed:
            for method, params in [("return_to_castle", {}), ("enter_borders", {"slice": "slice1"})]:
                with pytest.raises(RecordUnavailable):
                    execute_regional_arc_intent(resumed, arc="hub", method=method, params=params, expected_revision=5)
            with pytest.raises(RecordUnavailable):
                manual.write(resumed, SaveRequest(name="Damaged", revision=5), root)
            if layout == 1:
                intact = read_legacy_arc_sidecar_snapshot(root, cid, campaign_id=cid, revision=5)
            else:
                with sqlite3.connect(root / "campaigns.sqlite3") as db:
                    raw = db.execute("SELECT payload FROM campaign_regions WHERE campaign_id=?", (cid,)).fetchone()[0]
                intact = RegionalSnapshot.model_validate_json(raw)
            assert intact.borders.state.k1_factions.knowledge[_SIGNAL_FACT] == original
        assert _bundle_hashes(root) == before, (layout, arc, fault)


def test_recheck3_live_owner_loss_cannot_reseed_a_witnessed_fact(tmp_path):
    _copy_fixture_bundle("regional_borders", tmp_path)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    assert migrate_legacy_arc_sidecar(tmp_path, cid).status == "imported"
    session = _resume_fresh(tmp_path, cid)
    before = _bundle_hashes(tmp_path)
    fact = session._work.state.k1_factions.knowledge.pop(_SIGNAL_FACT)
    assert fact.status == "witnessed" and fact.recorded_round == 1240 and fact.evidence_note
    with pytest.raises(RecordUnavailable):
        execute_regional_arc_intent(
            session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=5,
        )
    assert _bundle_hashes(tmp_path) == before
    record, region = CampaignStore(tmp_path).get_with_region(cid)
    assert record.snapshot.state.k1_factions.knowledge[_SIGNAL_FACT] == fact
    assert region.borders.state.k1_factions.knowledge[_SIGNAL_FACT] == fact


@pytest.mark.parametrize("layout", [1, 2])
def test_live_witness_value_loss_cannot_be_committed_or_parked(tmp_path, layout):
    _copy_fixture_bundle("regional_borders", tmp_path)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    if layout == 2:
        migrate_legacy_arc_sidecar(tmp_path, cid)
    session = _resume_fresh(tmp_path, cid)
    fact = session._work.state.k1_factions.knowledge[_SIGNAL_FACT]
    original = fact.model_copy(deep=True)
    assert original.evidence_note and original.recorded_round == 1240
    before = _bundle_hashes(tmp_path)
    rng = session.rng_state()
    fact.evidence_note = None
    for method, params in [("enter_borders", {"slice": "slice1"}), ("return_to_castle", {})]:
        with pytest.raises(RecordUnavailable):
            execute_regional_arc_intent(session, arc="hub", method=method, params=params, expected_revision=5)
        assert session.state.revision == 5 and session.rng_state() == rng
    assert _bundle_hashes(tmp_path) == before
    reopened = _resume_fresh(tmp_path, cid)
    assert reopened.state.k1_factions.knowledge[_SIGNAL_FACT] == original
    assert reopened.saved_region().borders.state.k1_factions.knowledge[_SIGNAL_FACT] == original
    execute_regional_arc_intent(reopened, arc="hub", method="return_to_castle", params={}, expected_revision=5)
    store = CampaignStore(tmp_path)
    parked, region = store.get_with_region(cid)
    assert region.active_arc == "none"
    proposal = parked.model_copy(deep=True)
    proposal.revision = proposal.snapshot.state.revision = 7
    proposal.snapshot.state.elapsed_rounds += 10
    proposal.snapshot.state.k1_factions.knowledge[_SIGNAL_FACT].evidence_note = None
    parked_bytes = _bundle_hashes(tmp_path)
    with pytest.raises(CampaignConflict):
        store.put(proposal, expected_revision=6)
    assert _bundle_hashes(tmp_path) == parked_bytes
    proposal.snapshot.state.k1_factions.knowledge[_SIGNAL_FACT] = original
    store.put(proposal, expected_revision=6)
    saved, region = CampaignStore(tmp_path).get_with_region(cid)
    assert saved.snapshot.state.elapsed_rounds == 1250
    assert region.borders.state.elapsed_rounds == 1240
    assert region.borders.state.k1_factions.knowledge[_SIGNAL_FACT] == original


@pytest.mark.parametrize("operation", ["put_with_region", "migrate_with_region", "create_with_region", "import_region"])
@pytest.mark.parametrize("layout", [1, 2])
def test_recheck3_inconsistent_proposed_pair_never_commits(tmp_path, monkeypatch, operation, layout):
    from adventure.campaign_state import PackagePin, join_migration

    source = tmp_path / "source"
    session, store = _make_l5_campaign(source, level=8, xp=34000, gp=1500)
    execute_regional_arc_intent(session, arc="hub", method="enter_legacy", params={}, expected_revision=0)
    owner, region = store.get_with_region(session.instance_id)
    root = tmp_path / "target"
    if operation in ("put_with_region", "migrate_with_region"):
        if layout == 1:
            export_campaigns_to_legacy_v1(source, root)
        else:
            shutil.copytree(source, root)
        owner.revision = owner.snapshot.state.revision = region.revision = 2
        if operation == "migrate_with_region":
            tag = "blackmarsh_future_district"
            owner.packages.append(PackagePin(id=tag, version=1, fingerprint="f" * 64))
            owner.migrations.append(join_migration(tag, 1))
    elif layout == 1:
        _copy_fixture_bundle("exploration", root)
    target = CampaignStore(root)
    if operation == "import_region":
        target.create(owner)
    initial = target.list_records()
    before = _bundle_hashes(root)
    broken = region.model_copy(deep=True)
    for field in ("clocks", "signals", "large_forces"):
        getattr(broken.legacy.payload.k3_travel, field).clear()

    def commit(candidate):
        if operation == "create_with_region":
            return target.create_with_region(owner, candidate)
        if operation == "import_region":
            return target.import_region(candidate, expected_revision=1)
        return getattr(target, operation)(owner, candidate, expected_revision=1)

    with pytest.raises(CampaignConflict):
        commit(broken)
    drift = region.model_copy(deep=True)
    clock = "clock.bm.0912.raider_watch"
    assert owner.snapshot.state.k3_travel.clocks[clock].status == "dormant"
    drift.legacy.payload.k3_travel.clocks[clock].status = "active"
    original_rng = owner.snapshot.rng.model_copy(deep=True)
    with monkeypatch.context() as guards:
        for name in ("_upgrade_v1_to_v2", "_write", "_write_region", "_commit"):
            guards.setattr(target, name, lambda *args: pytest.fail("write before proposed pair validation"))
        with pytest.raises(CampaignConflict):
            commit(drift)
    assert owner.snapshot.rng == original_rng
    if operation != "import_region":
        # Matching empty maps must not pass as standalone when the campaign
        # knowledge registry still witnesses a fully integrated Legacy session.
        original = owner.snapshot.state.k3_travel
        owner.snapshot.state.k3_travel = broken.legacy.payload.k3_travel.model_copy(deep=True)
        with pytest.raises(CampaignConflict):
            commit(broken)
        owner.snapshot.state.k3_travel = original
    assert _db_user_version(target.path) == layout
    assert _bundle_hashes(root) == before
    assert CampaignStore(root).list_records() == initial
    target = CampaignStore(root)
    commit(region)
    assert CampaignStore(root).get_with_region(owner.id) == (owner, region)


def _erase_integration_markers(owner, regional, damage):
    from adventure.k3_travel import BLACKMARSH_BORDERS_CLOCKS, BLACKMARSH_BORDERS_LARGE_FORCES

    if damage == "null-both":
        _damage_shared_copy(owner, "wipe")
        regional["k1_factions"] = regional["k3_travel"] = None
        return
    for side in (owner, regional):
        if damage == "local-only":
            travel = side["k3_travel"]
            for name, local in (("clocks", BLACKMARSH_BORDERS_CLOCKS), ("large_forces", BLACKMARSH_BORDERS_LARGE_FORCES)):
                travel[name] = {k: v for k, v in travel[name].items() if k in local}
        else:
            assert damage == "wipe-both"
            _damage_shared_copy(side, "wipe")
    _damage_shared_copy(regional, "knowledge")


@pytest.mark.parametrize("parked", [False, True])
@pytest.mark.parametrize("layout", [1, 2])
def test_legacy_loss_of_initialization_markers_rejected_before_migration_or_export(tmp_path, monkeypatch, layout, parked):
    import tempfile

    source = tmp_path / "source"
    session, _ = _make_l5_campaign(source, level=8, xp=34000, gp=1500)
    cid = session.instance_id
    execute_regional_arc_intent(session, arc="hub", method="enter_legacy", params={}, expected_revision=0)
    if parked:
        execute_regional_arc_intent(session, arc="hub", method="return_to_castle", params={}, expected_revision=1)
    if layout == 1:
        export_campaigns_to_legacy_v1(source, tmp_path / "legacy")
        source = tmp_path / "legacy"
    for damage in ("local-only", "wipe-both", "null-both"):
        root = shutil.copytree(source, tmp_path / damage)
        with sqlite3.connect(root / "campaigns.sqlite3") as db:
            owner = json.loads(db.execute("SELECT payload FROM campaigns WHERE id=?", (cid,)).fetchone()[0])
            state = owner["snapshot"]["state"]
            if layout == 1:
                with sqlite3.connect(root / LEGACY_ARC_SIDECAR_FILENAME) as sidecar:
                    row = json.loads(sidecar.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0])
                    inner = json.loads(row["legacy_json"])
                    _erase_integration_markers(state, inner, damage)
                    row["legacy_json"] = json.dumps(inner)
                    sidecar.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(row), cid))
            else:
                row = json.loads(db.execute("SELECT payload FROM campaign_regions WHERE campaign_id=?", (cid,)).fetchone()[0])
                _erase_integration_markers(state, row["legacy"]["payload"], damage)
                db.execute("UPDATE campaign_regions SET payload=? WHERE campaign_id=?", (json.dumps(row), cid))
            db.execute("UPDATE campaigns SET payload=? WHERE id=?", (json.dumps(owner), cid))
        before = _bundle_hashes(root)
        assert CampaignStore(root).list_entries()[0].unavailable_reason
        with pytest.raises(RecordUnavailable):
            _resume_fresh(root, cid)
        with pytest.raises(RecordUnavailable):
            migrate_legacy_arc_sidecar(root, cid)
        with monkeypatch.context() as guards:
            guards.setattr(tempfile, "mkdtemp", lambda *a, **kw: pytest.fail("staged damaged region"))
            for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
                with pytest.raises(RecordUnavailable):
                    exporter(root, tmp_path / "rejected")
        assert _bundle_hashes(root) == before


@pytest.mark.parametrize("arc", ["smoking_bay", "vasan", "raven"])
def test_owner_travel_wipe_rejected_without_shared_copy(tmp_path, arc):
    if arc == "raven":
        session, _ = _make_l5_campaign(tmp_path, level=8, xp=34000, gp=1500)
        execute_regional_arc_intent(session, arc="hub", method="enter_raven", params={"slice": "slice1"}, expected_revision=0)
        cid = session.instance_id
    else:
        _copy_fixture_bundle("regional_" + arc, tmp_path)
        cid = MANIFEST["fixtures"]["regional_" + arc]["ids"]["campaign_id"]
        assert migrate_legacy_arc_sidecar(tmp_path, cid).status == "imported"
    with sqlite3.connect(tmp_path / "campaigns.sqlite3") as db:
        row = json.loads(db.execute("SELECT payload FROM campaigns WHERE id=?", (cid,)).fetchone()[0])
        _damage_shared_copy(row["snapshot"]["state"], "wipe")
        db.execute("UPDATE campaigns SET payload=? WHERE id=?", (json.dumps(row), cid))
    before = _bundle_hashes(tmp_path)
    assert CampaignStore(tmp_path).list_entries()[0].unavailable_reason
    with pytest.raises(RecordUnavailable):
        _resume_fresh(tmp_path, cid)
    assert _bundle_hashes(tmp_path) == before


@pytest.mark.parametrize("parked", [False, True])
def test_recheck3_embedded_legacy_damage_rejected_before_branch_and_export(isolated_http_client, parked):
    client, root = isolated_http_client
    session, store = _make_l5_campaign(root, level=8, xp=34000, gp=1500)
    execute_regional_arc_intent(session, arc="hub", method="enter_legacy", params={}, expected_revision=0)
    if parked:
        execute_regional_arc_intent(session, arc="hub", method="return_to_castle", params={}, expected_revision=1)
    saves = ManualStore(root)
    ids = {}
    combinations = ("local-only", "wipe-both", "null-both")
    for fault in ("wipe", "k1_factions", "k3_travel", "knowledge", "force", "no-origin", *combinations, "healthy"):
        ids[fault] = manual.write(session, SaveRequest(name=fault, revision=session.state.revision), root).id
    healthy = ids.pop("healthy")
    for fault, sid in ids.items():
        with sqlite3.connect(saves.path) as db:
            raw = db.execute("SELECT payload FROM saves WHERE id=?", (sid,)).fetchone()[0]
            obj = json.loads(raw)
            if fault == "no-origin":
                del obj["origin"]
            elif fault in combinations:
                _erase_integration_markers(obj["origin"]["snapshot"]["state"], obj["regional_snapshot"]["legacy"]["payload"], fault)
            else:
                _damage_shared_copy(obj["regional_snapshot"]["legacy"]["payload"], fault)
            db.execute("UPDATE saves SET payload=? WHERE id=?", (json.dumps(obj), sid))
        before = _bundle_hashes(root)
        rows = {row.id: row for row in saves.summaries()}
        assert rows[sid].unavailable_reason and not rows[healthy].unavailable_reason
        with pytest.raises(RecordUnavailable):
            manual.load_branch(sid, root, store, campaign_api.dispatch)
        assert Tab(client).post(f"/campaign-saves/{sid}/load", {}).status_code == 409
        for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
            with pytest.raises(RecordUnavailable):
                exporter(root, root / "rejected")
            assert not (root / "rejected").exists()
        assert _bundle_hashes(root) == before
        with sqlite3.connect(saves.path) as db:
            db.execute("UPDATE saves SET payload=? WHERE id=?", (raw, sid))
    branch, _ = manual.load_branch(healthy, root, store, campaign_api.dispatch)
    assert branch.instance_id != session.instance_id
    assert branch.saved_region().legacy == session.saved_region().legacy


@pytest.mark.parametrize("layout", ["v1", "v2", "manual-only"])
@pytest.mark.parametrize("damage", ["origin", "digest", "summary-only", "nullable", "version", "wrong-id", "duplicate"])
def test_recheck3_export_requires_a_readable_adjacent_manual_row(tmp_path, monkeypatch, layout, damage):
    import tempfile

    src = tmp_path / "source"
    _copy_fixture_bundle("regional_borders", src)
    cid = MANIFEST["fixtures"]["regional_borders"]["ids"]["campaign_id"]
    if layout == "v2":
        assert migrate_legacy_arc_sidecar(src, cid).status == "imported"
    elif layout == "manual-only":
        (src / "campaigns.sqlite3").unlink()
    with sqlite3.connect(src / "campaign_manual_saves.sqlite3") as db:
        sid, raw = db.execute("SELECT id, payload FROM saves LIMIT 1").fetchone()
        if damage == "nullable":
            db.execute("ALTER TABLE saves RENAME TO originals")
            db.execute("CREATE TABLE saves (id TEXT PRIMARY KEY, payload TEXT)")
            db.execute("INSERT INTO saves SELECT * FROM originals")
            db.execute("DROP TABLE originals")
        elif damage == "version":
            db.execute("PRAGMA user_version=1")
        else:
            obj = json.loads(raw)
            if damage == "summary-only":
                obj = {"summary": {"id": sid}}
            elif damage == "wrong-id":
                obj["summary"]["id"] = str(uuid4())
            elif damage != "duplicate":
                del obj[damage]
            raw = json.dumps(obj)
            if damage == "duplicate":
                raw = '{"summary":{},' + raw[1:]
            db.execute("UPDATE saves SET payload=? WHERE id=?", (raw, sid))
    before = _bundle_hashes(src)
    with pytest.raises(RecordUnavailable):
        ManualStore.open_readonly(src).get(sid)
    monkeypatch.setattr(tempfile, "mkdtemp", lambda *a, **kw: pytest.fail("staged before validating source"))
    for exporter in (export_campaigns_to_legacy_v1, export_to_legacy_v1_layout):
        with pytest.raises(RecordUnavailable):
            exporter(src, tmp_path / "target")
        assert list(tmp_path.iterdir()) == [src]
        assert _bundle_hashes(src) == before
