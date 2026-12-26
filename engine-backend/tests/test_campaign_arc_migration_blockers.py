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
