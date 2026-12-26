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
