"""TKT-125: atomic revision-bound live checkpoint persistence and recovery isolation.

Contract: docs/live-combat-checkpoints.md Sections 2, 3, and 5; adventure/campaign_live_storage.py;
campaign_live_checkpoint.py; adventure/campaign_store.py.

Covers:
- AC1: Legacy v1 and new v2 saves default to disabled without mutating v1 bytes; enabled live
  checkpoints pair atomically with their exact committed revision (district rev N->N+1 and
  regional launch + same-rev N->N updates); interrupted writes and stale/non-successor owners
  roll back all tables and preserve the previous recovery path.
- AC2: Replace, disable, settlement/exit, and explicit clear across reopen; damaged live
  payloads/indexes/preferences/tables never hide a valid precombat record, adjacent campaign,
  or independent manual branch.
- AC3: Old-format v1 read + transactional v1->v2 upgrade, current-format round trips, and
  rollback reverse export (`export_campaigns_to_legacy_v1`) in disposable stores.

Combat rules are unchanged; SRD 5.2 consumers retain repository NOTICE.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from threading import Barrier
from uuid import uuid4

import pytest

import campaign_live_checkpoint as live
from adventure import campaign_live_storage as storage
from adventure.campaign_regions import RegionalSnapshot
from adventure.campaign_state import CampaignRecord, Snapshot
from adventure.campaign_store import (
    DB_VERSION_CURRENT,
    DB_VERSION_V1,
    CampaignConflict,
    CampaignStore,
    export_campaigns_to_legacy_v1,
)
from campaign_manual_saves import CombatEvent, IntentEvent, engine_fingerprint
from campaign_api_models import CombatRequest, IntentRequest, RegionalArcIntent
from models import MoveAction, Vec2
from storage_records import RecordUnavailable
from test_campaign_atomic_store import _advanced, _borders_region, _new_record


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _enter_district_combat(origin: CampaignRecord, *, encounter_id: str = "mill_courtyard") -> CampaignRecord:
    """Create a committed district-combat revision with durable precombat snapshot.

    Per CampaignRecord invariants (`campaign_state.py:533`), while `interrupted_combat=True`,
    `record.revision` advances while `record.snapshot == record.precombat` stays at the quiet
    precombat snapshot.
    """
    del encounter_id
    rec = origin.model_copy(deep=True)
    rec.revision += 1
    rec.interrupted_combat = True
    rec.precombat = origin.snapshot.model_copy(deep=True)
    return rec


def _next_district_combat_rev(current: CampaignRecord) -> CampaignRecord:
    """Advance an active district-combat record by 1 revision, keeping precombat intact."""
    rec = current.model_copy(deep=True)
    rec.revision += 1
    rec.interrupted_combat = True
    return rec


def _settle_district_combat(current: CampaignRecord) -> CampaignRecord:
    """Settle district combat back to quiet exploration (victory / withdraw / precombat recover)."""
    rec = current.model_copy(deep=True)
    rec.revision += 1
    rec.interrupted_combat = False
    rec.precombat = None
    rec.snapshot.state.revision = rec.revision
    rec.snapshot.state.elapsed_rounds += 1
    rec.snapshot.state.mode = "explore"
    rec.snapshot.state.active_encounter = None
    return rec


def _dummy_combat_event(revision: int) -> CombatEvent:
    return CombatEvent(
        request=CombatRequest(
            revision=revision,
            action=MoveAction(unit_id="u1", target=Vec2(x=1, y=1)),
        ),
        identities=[],
    )


def _dummy_regional_launch_event(origin_revision: int, arc: str = "borders") -> IntentEvent:
    return IntentEvent(
        request=IntentRequest(
            revision=origin_revision,
            intent=RegionalArcIntent(type="regional_arc", arc=arc, method="enter_combat"),  # type: ignore[arg-type]
        ),
        identities=[],
    )


def _make_district_checkpoint(
    origin: CampaignRecord,
    record: CampaignRecord,
    *,
    region: RegionalSnapshot | None = None,
    event_count: int = 1,
    parent_checkpoint_id: str | None = None,
    fingerprint: str | None = None,
    encounter_id: str = "mill_courtyard",
) -> live.LiveCombatCheckpoint:
    return live.LiveCombatCheckpoint(
        checkpoint_id=str(uuid4()),
        parent_checkpoint_id=parent_checkpoint_id,
        campaign_id=record.id,
        party_id=record.party_id,
        revision=record.revision,
        record_sha256=live.canonical_sha256(record),
        region_sha256=live.canonical_sha256(region) if region is not None else None,
        packages=[pin.model_copy() for pin in record.packages],
        owner="district",
        encounter_id=encounter_id,
        origin=origin.model_copy(deep=True),
        origin_region=region.with_revision(origin.revision) if region is not None else None,
        events=[_dummy_combat_event(origin.revision + i) for i in range(event_count)],
        rng=record.snapshot.rng.model_copy(deep=True),
        digest="b" * 64,
        digest_kind="district-manual-v1",
        engine_fingerprint=fingerprint or engine_fingerprint(),
        created_at=datetime.now(timezone.utc).isoformat(),
    )


def _make_regional_checkpoint(
    origin: CampaignRecord,
    origin_region: RegionalSnapshot,
    launch_record: CampaignRecord,
    launch_region: RegionalSnapshot,
    *,
    extra_combat_events: int = 0,
    parent_checkpoint_id: str | None = None,
    fingerprint: str | None = None,
    arc: str = "borders",
    encounter_id: str = "borders_skirmish",
) -> live.LiveCombatCheckpoint:
    events = [_dummy_regional_launch_event(origin.revision, arc=arc)] + [
        _dummy_combat_event(launch_record.revision) for _ in range(extra_combat_events)
    ]
    return live.LiveCombatCheckpoint(
        checkpoint_id=str(uuid4()),
        parent_checkpoint_id=parent_checkpoint_id,
        campaign_id=launch_record.id,
        party_id=launch_record.party_id,
        revision=launch_record.revision,
        record_sha256=live.canonical_sha256(launch_record),
        region_sha256=live.canonical_sha256(launch_region),
        packages=[pin.model_copy() for pin in launch_record.packages],
        owner="regional",
        encounter_id=encounter_id,
        arc=arc,  # type: ignore[arg-type]
        origin=origin.model_copy(deep=True),
        origin_region=origin_region.model_copy(deep=True),
        events=events,
        rng=launch_record.snapshot.rng.model_copy(deep=True),
        digest="c" * 64,
        digest_kind="regional-arena-v1",
        engine_fingerprint=fingerprint or engine_fingerprint(),
        created_at=datetime.now(timezone.utc).isoformat(),
    )


def _create_legacy_v1_db(root: Path, record: CampaignRecord) -> Path:
    """Create a strict `PRAGMA user_version = 1` campaigns-only database."""
    root.mkdir(parents=True, exist_ok=True)
    db_path = root / "campaigns.sqlite3"
    con = sqlite3.connect(db_path, isolation_level=None)
    try:
        con.execute("BEGIN IMMEDIATE")
        CampaignStore._create_campaigns_table(con, with_region_required=False)
        con.execute(f"PRAGMA user_version = {DB_VERSION_V1}")
        con.execute(
            "INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)",
            (record.id, record.party_id, record.revision, record.model_dump_json()),
        )
        con.commit()
    finally:
        con.close()
    return db_path


# ---------------------------------------------------------------------------
# AC1: Defaults, revision-bound publication, rollback, and stale-owner guards
# ---------------------------------------------------------------------------


def test_old_v1_and_new_v2_saves_default_to_disabled_without_mutating_v1_bytes(tmp_path: Path) -> None:
    """Legacy v1 and fresh v2 campaigns default to autosave OFF; reading v1 preserves byte identity."""
    v1_root = tmp_path / "v1"
    rec_v1 = _new_record()
    v1_db = _create_legacy_v1_db(v1_root, rec_v1)
    before_sha = _sha256(v1_db)

    for opener in (CampaignStore.open_readonly, CampaignStore):
        store = opener(v1_root)
        prefs = store.get_preferences(rec_v1.id)
        assert prefs.source == "absent"
        assert prefs.preferences.live_combat_autosave is False
        cp_read = store.get_live_checkpoint(rec_v1.id)
        assert cp_read.table_status == "absent"
        assert cp_read.row_present is False
        loaded, reg, prefs2, cp2 = store.get_with_live_state(rec_v1.id)
        assert loaded == rec_v1 and reg is None
        assert prefs2 == prefs and cp2 == cp_read
        assert _sha256(v1_db) == before_sha

    # Offering a live checkpoint while autosave is disabled does NOT persist it or upgrade v1 -> v2.
    writable_v1 = CampaignStore(v1_root)
    combat_v1 = _enter_district_combat(rec_v1)
    cp_v1 = _make_district_checkpoint(rec_v1, combat_v1, event_count=1)
    writable_v1.put(combat_v1, expected_revision=0, live_checkpoint=cp_v1)
    assert writable_v1.get_live_checkpoint(rec_v1.id).table_status == "absent"
    with sqlite3.connect(v1_db) as con:
        assert con.execute("PRAGMA user_version").fetchone()[0] == DB_VERSION_V1

    # Fresh v2 campaign also defaults to disabled and skips publishing when OFF.
    v2_root = tmp_path / "v2"
    v2_store = CampaignStore(v2_root)
    rec_v2 = _new_record()
    v2_store.create(rec_v2)
    assert v2_store.get_preferences(rec_v2.id).preferences.live_combat_autosave is False
    combat_v2 = _enter_district_combat(rec_v2)
    cp_v2 = _make_district_checkpoint(rec_v2, combat_v2, event_count=1)
    v2_store.put(combat_v2, expected_revision=0, live_checkpoint=cp_v2)
    assert v2_store.get_live_checkpoint(rec_v2.id).row_present is False


def test_enabled_checkpoint_paired_with_committed_revision_district_and_regional(tmp_path: Path) -> None:
    """Enabled live checkpoints bind atomically to their committed revision across reopen."""
    store = CampaignStore(tmp_path)
    origin = _new_record()
    store.create(origin)

    # Enabling does NOT advance campaigns.revision.
    prefs = store.set_live_combat_autosave(origin.id, enabled=True)
    assert prefs.live_combat_autosave is True
    assert store.get(origin.id).revision == 0

    # District combat rev 0 -> 1 paired with cp1.
    rev1 = _enter_district_combat(origin)
    cp1 = _make_district_checkpoint(origin, rev1, event_count=1)
    store.put(rev1, expected_revision=0, live_checkpoint=cp1)

    # Successor rev 1 -> 2 paired with cp2 (parent = cp1).
    rev2 = _next_district_combat_rev(rev1)
    cp2 = _make_district_checkpoint(origin, rev2, event_count=2, parent_checkpoint_id=cp1.checkpoint_id)
    store.put(rev2, expected_revision=1, live_checkpoint=cp2)

    # Reopen from disk and assess.
    reopened = CampaignStore(tmp_path)
    loaded, reg, pref_read, live_read = reopened.get_with_live_state(origin.id)
    assert loaded.revision == 2
    assert loaded.interrupted_combat is True and loaded.precombat is not None
    assert reg is None
    assert pref_read.source == "stored" and pref_read.preferences.live_combat_autosave is True
    assert live_read.row_present is True and live_read.index is not None
    assert live_read.index.revision == 2 and live_read.index.event_count == 2
    assert live_read.index.checkpoint_id == cp2.checkpoint_id
    assessment = live.assess_live_checkpoint(
        loaded,
        reg,
        index=live_read.index,
        row_present=live_read.row_present,
        payload=live_read.payload,
        current_engine_fingerprint=engine_fingerprint(),
        setting_on=pref_read.preferences.live_combat_autosave,
    )
    assert assessment.status == "available"
    assert assessment.revision == 2 and assessment.event_count == 2

    # Mismatched revision on proposed checkpoint is rejected without mutating campaigns.
    rev3 = _next_district_combat_rev(rev2)
    wrong_rev_cp = _make_district_checkpoint(origin, rev2, event_count=3, parent_checkpoint_id=cp2.checkpoint_id)
    with pytest.raises(CampaignConflict):
        reopened.put(rev3, expected_revision=2, live_checkpoint=wrong_rev_cp)
    assert reopened.get(origin.id).revision == 2
    assert reopened.get_live_checkpoint(origin.id).index.checkpoint_id == cp2.checkpoint_id

    # Regional combat: launch at rev 0 -> 1 with event_count=1, then same-revision action rev 1 -> 1 (event_count=2).
    reg_origin = _new_record()
    reg_origin_region = _borders_region(reg_origin, active_arc="borders")
    reopened.create_with_region(reg_origin, reg_origin_region)
    reopened.set_live_combat_autosave(reg_origin.id, enabled=True)

    launch_rec = _advanced(reg_origin, elapsed_delta=0)
    launch_reg = _borders_region(launch_rec, active_arc="borders")
    reg_cp1 = _make_regional_checkpoint(reg_origin, reg_origin_region, launch_rec, launch_reg, extra_combat_events=0)
    reopened.put_with_region(launch_rec, launch_reg, expected_revision=0, live_checkpoint=reg_cp1)

    reg_cp2 = _make_regional_checkpoint(
        reg_origin,
        reg_origin_region,
        launch_rec,
        launch_reg,
        extra_combat_events=1,
        parent_checkpoint_id=reg_cp1.checkpoint_id,
    )
    assert reopened.put_live_checkpoint(reg_cp2, expected_revision=1) is True

    r_rec, r_reg, r_pref, r_live = CampaignStore(tmp_path).get_with_live_state(reg_origin.id)
    assert r_rec.revision == 1
    assert r_live.index is not None and r_live.index.owner == "regional"
    assert r_live.index.revision == 1 and r_live.index.event_count == 2
    r_assess = live.assess_live_checkpoint(
        r_rec,
        r_reg,
        index=r_live.index,
        row_present=r_live.row_present,
        payload=r_live.payload,
        current_engine_fingerprint=engine_fingerprint(),
        setting_on=r_pref.preferences.live_combat_autosave,
    )
    assert r_assess.status == "available"


def test_interrupted_writes_roll_back_all_tables_atomically(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Failures mid-transaction or before COMMIT leave campaigns, prefs, and live checkpoints consistent."""
    store = CampaignStore(tmp_path)
    origin = _new_record()
    store.create(origin)
    store.set_live_combat_autosave(origin.id, enabled=True)

    rev1 = _enter_district_combat(origin)
    cp1 = _make_district_checkpoint(origin, rev1, event_count=1)
    store.put(rev1, expected_revision=0, live_checkpoint=cp1)

    # 1. Failure inside _write_live_checkpoint rolls back the campaigns UPDATE too.
    rev2 = _next_district_combat_rev(rev1)
    cp2 = _make_district_checkpoint(origin, rev2, event_count=2, parent_checkpoint_id=cp1.checkpoint_id)

    def boom_live(*_args, **_kwargs):
        raise RuntimeError("simulated crash during live checkpoint write")

    monkeypatch.setattr(store, "_write_live_checkpoint", boom_live)
    with pytest.raises(RuntimeError, match="simulated crash"):
        store.put(rev2, expected_revision=1, live_checkpoint=cp2)
    monkeypatch.undo()

    loaded, _, prefs, live_read = CampaignStore(tmp_path).get_with_live_state(origin.id)
    assert loaded.revision == 1
    assert loaded.precombat is not None
    assert prefs.preferences.live_combat_autosave is True
    assert live_read.index is not None and live_read.index.checkpoint_id == cp1.checkpoint_id

    # 2. Failure before COMMIT during disable rolls back BOTH preference change AND checkpoint deletion.
    def boom_commit(*_args, **_kwargs):
        raise RuntimeError("simulated power loss before commit")

    monkeypatch.setattr(store, "_commit", boom_commit)
    with pytest.raises(RuntimeError, match="simulated power loss"):
        store.set_live_combat_autosave(origin.id, enabled=False)
    monkeypatch.undo()

    loaded2, _, prefs2, live_read2 = CampaignStore(tmp_path).get_with_live_state(origin.id)
    assert loaded2.revision == 1
    assert prefs2.preferences.live_combat_autosave is True
    assert live_read2.row_present is True and live_read2.index.checkpoint_id == cp1.checkpoint_id


def test_stale_owner_concurrent_race_and_supersede_rules(tmp_path: Path) -> None:
    """`may_replace` rejects stale/non-successor writers, serializes races, and allows valid supersedes."""
    store = CampaignStore(tmp_path)
    origin = _new_record()
    store.create(origin)
    store.set_live_combat_autosave(origin.id, enabled=True)

    rev1 = _enter_district_combat(origin)
    cp1 = _make_district_checkpoint(origin, rev1, event_count=1)
    store.put(rev1, expected_revision=0, live_checkpoint=cp1)

    # Stale owner (wrong parent_checkpoint_id or None) is refused and rolls back campaigns.
    rev2 = _next_district_combat_rev(rev1)
    stale_none = _make_district_checkpoint(origin, rev2, event_count=2, parent_checkpoint_id=None)
    stale_other = _make_district_checkpoint(origin, rev2, event_count=2, parent_checkpoint_id=str(uuid4()))
    for bad_cp in (stale_none, stale_other):
        with pytest.raises(CampaignConflict, match="owner or successor"):
            store.put(rev2, expected_revision=1, live_checkpoint=bad_cp)
        assert store.get(origin.id).revision == 1
        assert store.get_live_checkpoint(origin.id).index.checkpoint_id == cp1.checkpoint_id

    # Concurrent same-revision regional checkpoint race: exactly one winner.
    reg_origin = _new_record()
    reg_origin_region = _borders_region(reg_origin, active_arc="borders")
    store.create_with_region(reg_origin, reg_origin_region)
    store.set_live_combat_autosave(reg_origin.id, enabled=True)
    launch_rec = _advanced(reg_origin, elapsed_delta=0)
    launch_reg = _borders_region(launch_rec, active_arc="borders")
    reg_cp1 = _make_regional_checkpoint(reg_origin, reg_origin_region, launch_rec, launch_reg, extra_combat_events=0)
    store.put_with_region(launch_rec, launch_reg, expected_revision=0, live_checkpoint=reg_cp1)

    racer_a = _make_regional_checkpoint(
        reg_origin, reg_origin_region, launch_rec, launch_reg, extra_combat_events=1,
        parent_checkpoint_id=reg_cp1.checkpoint_id,
    )
    racer_b = _make_regional_checkpoint(
        reg_origin, reg_origin_region, launch_rec, launch_reg, extra_combat_events=1,
        parent_checkpoint_id=reg_cp1.checkpoint_id,
    )
    barrier = Barrier(2)

    def race(cp: live.LiveCombatCheckpoint) -> str:
        worker_store = CampaignStore(tmp_path)
        barrier.wait()
        try:
            worker_store.put_live_checkpoint(cp, expected_revision=1)
            return cp.checkpoint_id
        except CampaignConflict:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(race, [racer_a, racer_b]))
    assert outcomes.count("conflict") == 1
    winner_id = [o for o in outcomes if o != "conflict"][0]
    assert store.get_live_checkpoint(reg_origin.id).index.checkpoint_id == winner_id

    # Superseding an available regional row on a revision-advancing commit (N -> N+1, e.g. new combat after default resume).
    # First park the regional arc (active_arc="none") so a district combat launch is legal at rev 2.
    next_rec = _enter_district_combat(launch_rec)
    next_reg = _borders_region(next_rec, active_arc="none")
    new_district_cp = _make_district_checkpoint(launch_rec, next_rec, region=next_reg, event_count=1, parent_checkpoint_id=None)
    store.put_with_region(next_rec, next_reg, expected_revision=1, live_checkpoint=new_district_cp)
    assert store.get_live_checkpoint(reg_origin.id).index.checkpoint_id == new_district_cp.checkpoint_id

    # Incompatible build row is replaceable by `any_owner_commit` without matching parent.
    old_build_fp = "0" * 64
    with sqlite3.connect(store.path) as con:
        con.execute(
            "UPDATE campaign_live_checkpoints SET engine_fingerprint=? WHERE campaign_id=?",
            (old_build_fp, origin.id),
        )
        con.commit()
    fresh_cp2 = _make_district_checkpoint(origin, rev2, event_count=2, parent_checkpoint_id=None)
    store.put(rev2, expected_revision=1, live_checkpoint=fresh_cp2)
    assert store.get_live_checkpoint(origin.id).index.checkpoint_id == fresh_cp2.checkpoint_id


# ---------------------------------------------------------------------------
# AC2: Replace, disable, settlement, clear, and corrupt-payload isolation
# ---------------------------------------------------------------------------


def test_replace_disable_settlement_and_clear_across_reopen(tmp_path: Path) -> None:
    """Retention stays <=1 row/campaign; disable, settlement, and clear retire rows cleanly across reopen."""
    store = CampaignStore(tmp_path)
    origin = _new_record()
    store.create(origin)
    store.set_live_combat_autosave(origin.id, enabled=True)

    # Launch + replace: strictly 1 row in table.
    rev1 = _enter_district_combat(origin)
    cp1 = _make_district_checkpoint(origin, rev1, event_count=1)
    store.put(rev1, expected_revision=0, live_checkpoint=cp1)
    rev2 = _next_district_combat_rev(rev1)
    cp2 = _make_district_checkpoint(origin, rev2, event_count=2, parent_checkpoint_id=cp1.checkpoint_id)
    store.put(rev2, expected_revision=1, live_checkpoint=cp2)
    with sqlite3.connect(store.path) as con:
        assert con.execute("SELECT COUNT(*) FROM campaign_live_checkpoints").fetchone()[0] == 1

    # Disable retires live row atomically without changing campaigns.revision.
    store.set_live_combat_autosave(origin.id, enabled=False)
    reopened = CampaignStore(tmp_path)
    assert reopened.get(origin.id).revision == 2
    assert reopened.get_preferences(origin.id).preferences.live_combat_autosave is False
    assert reopened.get_live_checkpoint(origin.id).row_present is False

    # Re-enable mid-fight + next action publishes a complete checkpoint again.
    reopened.set_live_combat_autosave(origin.id, enabled=True)
    rev3 = _next_district_combat_rev(rev2)
    cp3 = _make_district_checkpoint(origin, rev3, event_count=3)
    reopened.put(rev3, expected_revision=2, live_checkpoint=cp3)
    assert CampaignStore(tmp_path).get_live_checkpoint(origin.id).index.checkpoint_id == cp3.checkpoint_id

    # Settlement / exit commit (live_checkpoint=None) retires the row atomically.
    settled = _settle_district_combat(rev3)
    reopened.put(settled, expected_revision=3)
    assert CampaignStore(tmp_path).get_live_checkpoint(origin.id).row_present is False
    assert CampaignStore(tmp_path).get(origin.id).revision == 4

    # Explicit clear_live_checkpoint retires a regional row without advancing revision.
    reg_origin = _new_record()
    reg_origin_region = _borders_region(reg_origin, active_arc="borders")
    reopened.create_with_region(reg_origin, reg_origin_region)
    reopened.set_live_combat_autosave(reg_origin.id, enabled=True)
    launch_rec = _advanced(reg_origin, elapsed_delta=0)
    launch_reg = _borders_region(launch_rec, active_arc="borders")
    reg_cp = _make_regional_checkpoint(reg_origin, reg_origin_region, launch_rec, launch_reg)
    reopened.put_with_region(launch_rec, launch_reg, expected_revision=0, live_checkpoint=reg_cp)
    assert reopened.clear_live_checkpoint(reg_origin.id, expected_revision=1) is True
    assert CampaignStore(tmp_path).get(reg_origin.id).revision == 1
    assert CampaignStore(tmp_path).get_live_checkpoint(reg_origin.id).row_present is False


def test_damaged_live_payload_does_not_hide_precombat_adjacent_save_or_manual_branch(tmp_path: Path) -> None:
    """Damaged live checkpoint or preference rows stay isolated to that optional feature."""
    store = CampaignStore(tmp_path)

    # Campaign A: active district combat with precombat + live checkpoint.
    origin_a = _new_record()
    store.create(origin_a)
    store.set_live_combat_autosave(origin_a.id, enabled=True)
    combat_a = _enter_district_combat(origin_a)
    cp_a = _make_district_checkpoint(origin_a, combat_a, event_count=1)
    store.put(combat_a, expected_revision=0, live_checkpoint=cp_a)

    # Campaign B (adjacent): healthy active district combat with its own live checkpoint.
    origin_b = _new_record()
    store.create(origin_b)
    store.set_live_combat_autosave(origin_b.id, enabled=True)
    combat_b = _enter_district_combat(origin_b)
    cp_b = _make_district_checkpoint(origin_b, combat_b, event_count=1)
    store.put(combat_b, expected_revision=0, live_checkpoint=cp_b)

    # Manual branch C (fresh campaign created from a manual save): defaults OFF, independent.
    branch_c = _new_record()
    store.create(branch_c)

    # Corrupt Campaign A's live checkpoint payload on disk.
    with sqlite3.connect(store.path) as con:
        con.execute(
            "UPDATE campaign_live_checkpoints SET payload=? WHERE campaign_id=?",
            ("{truncated-json", origin_a.id),
        )
        con.commit()

    reopened = CampaignStore(tmp_path)
    # Campaign A's record, precombat, and listing remain 100% readable!
    rec_a, reg_a, pref_a, live_a = reopened.get_with_live_state(origin_a.id)
    assert rec_a == combat_a
    assert rec_a.interrupted_combat is True and rec_a.precombat is not None
    assert len(reopened.list_records()) == 3
    assert all(e.record is not None for e in reopened.list_entries())

    # Assessment classifies A's live row as damaged without raising; precombat option stays available.
    assess_a = live.assess_live_checkpoint(
        rec_a,
        reg_a,
        index=live_a.index,
        row_present=live_a.row_present,
        payload=live_a.payload,
        current_engine_fingerprint=engine_fingerprint(),
        setting_on=pref_a.preferences.live_combat_autosave,
    )
    assert assess_a.status == "damaged"
    opts_a = live.recovery_options(rec_a, assess_a)
    by_kind = {o.kind: o for o in opts_a}
    assert by_kind["live_checkpoint"].available is False and by_kind["live_checkpoint"].status == "damaged"
    assert by_kind["precombat"].available is True and by_kind["precombat"].rewinds_combat is True

    # Adjacent Campaign B is completely unaffected!
    rec_b, reg_b, pref_b, live_b = reopened.get_with_live_state(origin_b.id)
    assess_b = live.assess_live_checkpoint(
        rec_b,
        reg_b,
        index=live_b.index,
        row_present=live_b.row_present,
        payload=live_b.payload,
        current_engine_fingerprint=engine_fingerprint(),
        setting_on=pref_b.preferences.live_combat_autosave,
    )
    assert assess_b.status == "available"

    # Manual branch C stays OFF and untouched.
    assert reopened.get_preferences(branch_c.id).preferences.live_combat_autosave is False
    assert reopened.get_live_checkpoint(branch_c.id).row_present is False

    # Damaged preference row for A reads as OFF without raising, and can be repaired by toggling.
    with sqlite3.connect(store.path) as con:
        con.execute(
            "UPDATE campaign_preferences SET payload=? WHERE campaign_id=?",
            ("not-json", origin_a.id),
        )
        con.commit()
    damaged_pref = reopened.get_preferences(origin_a.id)
    assert damaged_pref.source == "damaged" and damaged_pref.preferences.live_combat_autosave is False
    reopened.set_live_combat_autosave(origin_a.id, enabled=True)
    assert reopened.get_preferences(origin_a.id).source == "stored"

    # A valid combat commit can also supersede A's damaged live checkpoint row (`any_owner_commit`).
    rev2_a = _next_district_combat_rev(combat_a)
    cp2_a = _make_district_checkpoint(origin_a, rev2_a, event_count=2, parent_checkpoint_id=None)
    reopened.put(rev2_a, expected_revision=1, live_checkpoint=cp2_a)
    assert reopened.get_live_checkpoint(origin_a.id).index.checkpoint_id == cp2_a.checkpoint_id

    # Even if the optional live_checkpoints table schema itself is damaged, get/list/precombat still work.
    with sqlite3.connect(store.path) as con:
        con.execute("DROP TABLE campaign_live_checkpoints")
        con.execute("CREATE TABLE campaign_live_checkpoints (bogus TEXT)")
        con.commit()
    rec_a2, _, _, live_damaged_tbl = CampaignStore(tmp_path).get_with_live_state(origin_a.id)
    assert rec_a2.precombat is not None
    assert live_damaged_tbl.table_status == "damaged"
    assert live.assess_live_checkpoint(
        rec_a2,
        None,
        index=live_damaged_tbl.index,
        row_present=live_damaged_tbl.row_present,
        payload=live_damaged_tbl.payload,
        current_engine_fingerprint=engine_fingerprint(),
        setting_on=True,
    ).status == "damaged"


# ---------------------------------------------------------------------------
# AC3: Old-format v1 upgrade round trip + rollback reverse export compatibility
# ---------------------------------------------------------------------------


def test_v1_transactional_upgrade_current_round_trip_and_rollback_export(tmp_path: Path) -> None:
    """Old v1 store upgrades 1->2 atomically on first optional-table write and exports cleanly back to v1."""
    src_root = tmp_path / "src"
    origin = _new_record()
    v1_db = _create_legacy_v1_db(src_root, origin)

    # First optional-table write upgrades user_version 1 -> 2 in one transaction.
    store = CampaignStore(src_root)
    store.set_live_combat_autosave(origin.id, enabled=True)
    with sqlite3.connect(v1_db) as con:
        assert con.execute("PRAGMA user_version").fetchone()[0] == DB_VERSION_CURRENT

    # Publish combat revision + live checkpoint and round-trip via fresh CampaignStore.
    combat = _enter_district_combat(origin)
    cp = _make_district_checkpoint(origin, combat, event_count=1)
    store.put(combat, expected_revision=0, live_checkpoint=cp)

    reopened = CampaignStore(src_root)
    loaded, _, prefs, live_read = reopened.get_with_live_state(origin.id)
    assert loaded == combat
    assert prefs.preferences.live_combat_autosave is True
    assert live_read.index is not None and live_read.index.checkpoint_id == cp.checkpoint_id

    # Rollback reverse export (`export_campaigns_to_legacy_v1`) preserves compatibility even with optional tables present.
    export_root = tmp_path / "legacy_export"
    report = export_campaigns_to_legacy_v1(src_root, export_root)
    assert report.target_db_user_version == DB_VERSION_V1
    assert report.campaign_ids == [origin.id]
    exported_store = CampaignStore.open_readonly(export_root)
    assert exported_store.get(origin.id) == combat
    assert exported_store.get_preferences(origin.id).source == "absent"
    assert exported_store.get_live_checkpoint(origin.id).table_status == "absent"
