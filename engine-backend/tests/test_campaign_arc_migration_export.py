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


def test_blocker2_reverse_export_borders_slice2_fresh_and_progressed_verified_by_baseline_19d20985(
    tmp_path: Path,
    baseline_19d20985_contract: dict,
    monkeypatch: pytest.MonkeyPatch,
):
    """Fresh and progressed Borders Slice 2 campaigns & named saves export losslessly and satisfy the verified baseline 19d20985 contract."""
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

    # 1. Verify BOTH exported directories strictly match the checked-in baseline 19d20985 wire schemas.
    _verify_exported_root_against_baseline_19d20985_contract(
        dst_campaigns,
        baseline_19d20985_contract,
        expected_arc_owners={fresh_sess.instance_id, prog_sess.instance_id},
        expect_manual_saves=False,
    )
    _verify_exported_root_against_baseline_19d20985_contract(
        dst_full,
        baseline_19d20985_contract,
        expected_arc_owners={fresh_sess.instance_id, prog_sess.instance_id, fresh_save.id, prog_save.id},
        expect_manual_saves=True,
    )

    # 2. Verify BOTH exported directories resume & branch losslessly in a fresh Python subprocess.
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

camp_arcs = ArcStore(camp_only_root)
for owner in (fresh_cid, prog_cid):
    rec = camp_arcs.get(owner)
    assert rec.borders_slice == "slice2" and rec.borders_json is not None
    BordersSlice2Session.from_snapshot_json(rec.borders_json)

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
    "fresh_loc": v_fresh.regional_arcs.borders.location_id,
    "prog_loc": v_prog.regional_arcs.borders.location_id,
    "prog_sigrun": prog_state.sigrun_dispatch_accepted,
    "save_sigrun": save_state.sigrun_dispatch_accepted,
    "branch_fresh_loc": b_fresh.regional_arcs.borders.location_id,
    "branch_prog_loc": b_prog.regional_arcs.borders.location_id,
    "branch_prog_quest": b_prog.regional_arcs.borders.quests.get("quest.bmb2.sigrun_march"),
}))
"""
    proc = _run_subprocess(
        baseline_verify,
        str(dst_campaigns),
        str(dst_full),
        fresh_sess.instance_id,
        prog_sess.instance_id,
        fresh_save.id,
        prog_save.id,
        data_dir=dst_full,
    )
    assert proc.returncode == 0, f"Rollback verification subprocess failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}"
    out = json.loads(proc.stdout)
    assert out["fresh_loc"] == "loc.bmb1.blackoak_gate"
    assert out["prog_loc"] == "loc.bmb1.blackoak_hall"
    assert out["prog_sigrun"] is True
    assert out["save_sigrun"] is True
    assert out["branch_fresh_loc"] == "loc.bmb1.blackoak_gate"
    assert out["branch_prog_loc"] == "loc.bmb1.blackoak_hall"
    assert out["branch_prog_quest"] == "active"


def test_blocker2_reverse_export_refuses_promoted_borders_slice2_before_output_and_preserves_forward_recovery(
    tmp_path: Path,
    baseline_19d20985_contract: dict,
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

    # Confirm the promoted snapshot genuinely carries post-baseline P5 fields excluded by 19d20985.
    promoted_reg = CampaignStore(src).get_region(cid)
    assert promoted_reg is not None and promoted_reg.borders is not None
    promoted_keys = set(promoted_reg.borders.state.model_dump(mode="python").keys())
    forbidden_keys = set(baseline_19d20985_contract["campaign_arcs_db"]["forbidden_post_baseline_borders_slice2_keys"])
    assert forbidden_keys <= promoted_keys
    assert any(getattr(promoted_reg.borders.state, key) for key in forbidden_keys)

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
