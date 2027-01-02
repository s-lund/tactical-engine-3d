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
    assert non_reg_save.version == CURRENT_SCHEMA == 15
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
    assert reg_save.version == CURRENT_SCHEMA == 15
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
        raw_target["version"] = CURRENT_SCHEMA + 1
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
        tampered_text = json.dumps(raw_target).replace(f'"version": {CURRENT_SCHEMA}', '"version": NaN', 1)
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


# ---------------------------------------------------------------------------
# 3. True multi-process migration, format-v2 manual save, and branch reload
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# 4. Rollback rehearsal: pre-cutover rollback & post-write reverse exporter
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# 6. Blocker 2 regressions: verified baseline 19d20985 reverse-export compatibility
# ---------------------------------------------------------------------------

BASELINE_19D20985_COMMIT = "19d20985bc20fab1172a63313df64621e35ce6df"
BASELINE_19D20985_CONTRACT_PATH = FIXTURES_ROOT / "baseline_19d20985_contract.json"


@pytest.fixture(scope="module")
def baseline_19d20985_contract() -> dict:
    """Load and cross-verify the checked-in baseline `19d20985` contract fixture.

    Replaces live `git archive` lookups so rollback compatibility tests pass
    deterministically on fresh clones or forks that do not contain historical
    commit `19d20985`. Cross-checks every schema key against the checked-in
    immutable `19d20985` SQLite bundles under `tests/fixtures/restructuring/`.
    """
    contract = json.loads(BASELINE_19D20985_CONTRACT_PATH.read_text(encoding="utf-8"))
    assert contract["baseline_commit"] == BASELINE_19D20985_COMMIT
    assert contract["baseline_engine_fingerprint"] == MANIFEST["engine_fingerprint"]
    assert contract["baseline_engine_fingerprint"].startswith("871ce1e5")
    assert contract["captured_at_schema"] == MANIFEST["captured_at_schema"] == 13

    # Cross-check contract schemas against the genuine 19d20985 regional_borders SQLite bundle.
    bundle = FIXTURES_ROOT / "regional_borders"
    assert _db_user_version(bundle / "campaigns.sqlite3") == contract["campaigns_db"]["user_version"]
    assert _db_tables(bundle / "campaigns.sqlite3") == set(contract["campaigns_db"]["tables"])
    with sqlite3.connect(bundle / "campaigns.sqlite3") as db:
        raw_camp = json.loads(db.execute("SELECT payload FROM campaigns LIMIT 1").fetchone()[0])
    assert sorted(raw_camp.keys()) == sorted(contract["campaigns_db"]["record_keys"])

    assert _db_user_version(bundle / "campaign_arcs.sqlite3") == contract["campaign_arcs_db"]["user_version"]
    assert _db_tables(bundle / "campaign_arcs.sqlite3") == set(contract["campaign_arcs_db"]["tables"])
    with sqlite3.connect(bundle / "campaign_arcs.sqlite3") as db:
        raw_arc = json.loads(db.execute("SELECT payload FROM arc_states LIMIT 1").fetchone()[0])
    assert sorted(raw_arc.keys()) == sorted(contract["campaign_arcs_db"]["stored_arc_keys"])

    assert _db_user_version(bundle / "campaign_manual_saves.sqlite3") == contract["campaign_manual_saves_db"]["user_version"]
    assert _db_tables(bundle / "campaign_manual_saves.sqlite3") == set(contract["campaign_manual_saves_db"]["tables"])
    with sqlite3.connect(bundle / "campaign_manual_saves.sqlite3") as db:
        raw_save = json.loads(db.execute("SELECT payload FROM saves LIMIT 1").fetchone()[0])
    assert sorted(raw_save.keys()) == sorted(contract["campaign_manual_saves_db"]["format_v1_keys"])

    assert len(contract["campaign_arcs_db"]["borders_slice2_state_keys"]) == 18
    assert not (
        set(contract["campaign_arcs_db"]["borders_slice2_state_keys"])
        & set(contract["campaign_arcs_db"]["forbidden_post_baseline_borders_slice2_keys"])
    )
    return contract


def _verify_exported_root_against_baseline_19d20985_contract(
    root: Path,
    contract: dict,
    *,
    expected_arc_owners: set[str],
    expect_manual_saves: bool,
) -> None:
    """Strictly validate an exported rollback directory against baseline 19d20985 wire schemas."""
    camp_db = root / "campaigns.sqlite3"
    arcs_db = root / LEGACY_ARC_SIDECAR_FILENAME
    assert _db_user_version(camp_db) == contract["campaigns_db"]["user_version"]
    assert _db_tables(camp_db) == set(contract["campaigns_db"]["tables"])
    expected_camp_keys = set(contract["campaigns_db"]["record_keys"])
    with sqlite3.connect(camp_db) as db:
        camp_rows = db.execute("SELECT id, payload FROM campaigns").fetchall()
    assert camp_rows
    for _, payload_text in camp_rows:
        payload = json.loads(payload_text)
        assert set(payload.keys()) == expected_camp_keys

    assert _db_user_version(arcs_db) == contract["campaign_arcs_db"]["user_version"]
    assert _db_tables(arcs_db) == set(contract["campaign_arcs_db"]["tables"])
    expected_arc_keys = set(contract["campaign_arcs_db"]["stored_arc_keys"])
    expected_s2_keys = set(contract["campaign_arcs_db"]["borders_slice2_state_keys"])
    forbidden_s2_keys = set(contract["campaign_arcs_db"]["forbidden_post_baseline_borders_slice2_keys"])
    expected_s2_encounters = set(contract["campaign_arcs_db"]["borders_slice2_encounter_keys"])
    with sqlite3.connect(arcs_db) as db:
        arc_rows = dict(db.execute("SELECT owner_id, payload FROM arc_states").fetchall())
    assert expected_arc_owners <= set(arc_rows.keys())
    for owner in expected_arc_owners:
        arc_payload = json.loads(arc_rows[owner])
        # Strict 16-key baseline StoredArcRecord (extra='forbid' in 19d20985).
        assert set(arc_payload.keys()) == expected_arc_keys
        assert arc_payload["borders_slice"] == "slice2"
        assert isinstance(arc_payload["borders_json"], str)
        s2_payload = json.loads(arc_payload["borders_json"])
        # Strict 18-key baseline BordersSlice2State (extra='forbid' in 19d20985; zero P5 slice1_* keys).
        assert set(s2_payload.keys()) == expected_s2_keys
        assert not (set(s2_payload.keys()) & forbidden_s2_keys)
        assert set(s2_payload["encounters"].keys()) == expected_s2_encounters

    if expect_manual_saves:
        saves_db = root / "campaign_manual_saves.sqlite3"
        assert _db_user_version(saves_db) == contract["campaign_manual_saves_db"]["user_version"]
        assert _db_tables(saves_db) == set(contract["campaign_manual_saves_db"]["tables"])
        expected_save_keys = set(contract["campaign_manual_saves_db"]["format_v1_keys"])
        with sqlite3.connect(saves_db) as db:
            save_rows = db.execute("SELECT id, payload FROM saves").fetchall()
        assert save_rows
        for _, payload_text in save_rows:
            save_payload = json.loads(payload_text)
            # Strict 6-key format-v1 ManualSave (no format_version or regional_snapshot).
            assert set(save_payload.keys()) == expected_save_keys
            assert save_payload["version"] == CURRENT_SCHEMA == 15


# ---------------------------------------------------------------------------
# 7. Blocker 3 regressions: reverse exporter verifies source & target integrity
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# 8. Blocker 4 regressions: strict persisted field completeness, duplicate JSON
#    key rejection, and authoritative regional ownership tracking
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# 9. Recheck Finding 2: fixed map completeness & strict v2 Slice 2 schema
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# 10. Recheck Findings 3 & 4: atomic export publication & read-only source
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# 11. Recheck-2 Blockers 3 & 4: complete regional ledgers & read-only exporters
# ---------------------------------------------------------------------------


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
