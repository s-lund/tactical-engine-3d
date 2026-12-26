"""Split companion suite for ``test_campaign_arc_migration.py`` (parallel verify balance; 0 dropped tests)."""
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

from test_campaign_arc_migration import (
    BACKEND,
    BASELINE_19D20985_COMMIT,
    BASELINE_19D20985_CONTRACT_PATH,
    FIXTURES_ROOT,
    MANIFEST,
    _SIGNAL_FACT,
    _bundle_hashes,
    _copy_fixture_bundle,
    _damage_shared_copy,
    _db_tables,
    _db_user_version,
    _erase_integration_markers,
    _forbid_legacy_arc_writes,
    _make_l5_campaign,
    _resume_fresh,
    _run_subprocess,
    _sha256,
    _verify_exported_root_against_baseline_19d20985_contract,
    baseline_19d20985_contract,
    isolated_http_client,
)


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
