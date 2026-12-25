"""R6 Task P2: atomic campaign + regional arc transaction integration tests.

Verifies `docs/restructuring/save-compatibility.md` Section 4.2 & Section 5 (`P2`):
- Stage-before-commit regional transaction flow (`validate -> stage Work, RNG, and
  RegionalSnapshot together -> validate outgoing CampaignView -> commit once with
  expected_revision CAS -> publish live state`).
- Fault injection on the Borders harbor trip (`leg.bm.0913_to_0912`) — both direct
  session and HTTP API — at:
  (a) outgoing view projection (`campaign_player.project` raising `RuntimeError`),
  (b) SQL write between `campaigns` and `campaign_regions` (`CampaignStore._write_region`
      raising `OSError`),
  (c) pre-commit (`CampaignStore._commit` raising `OSError`).
- Fault injection + duplicate retries on `start_tactical_combat`, victory settlement,
  defeat concession, and tactical withdrawal/retreat.
- Zero live runtime calls to `ArcStore.put` and zero creation of `campaign_arcs.sqlite3`
  on new campaigns.
- Read-only legacy `campaign_arcs.sqlite3` fallback & atomic v1 -> v2 first-write upgrade
  leaving legacy sidecar bytes SHA-256 byte-identical.
- Exported Wave-4 interfaces for P3 (`create_campaign_branch_with_region`,
  `publish_campaign_branch`, `project_staged_view`, `read_authoritative_region`,
  `read_legacy_arc_record`) and P4 (`session.arc_combat_action`,
  `stage_and_commit_arc_combat_action`, `session.validate_revision_and_owner`,
  `ArcPlaybackConflict`).

All tests run on isolated `tmp_path` directories and never modify real saves or S1 fixtures.
Existing SRD 5.2 consumers are exercised unchanged; see repository `NOTICE`.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random
import shutil
import sqlite3
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from adventure import district_state as d
from adventure.campaign import create_campaign_branch_with_region
from adventure.campaign_regions import RegionalSnapshot, RegionMigrationProvenance
from adventure.campaign_state import RandomState
from adventure.campaign_store import (
    DB_VERSION_CURRENT,
    DB_VERSION_V1,
    CampaignConflict,
    CampaignStore,
)
from adventure.district import IntentError
import campaign_api
import campaign_api_models as m
import campaign_arcs
from campaign_arcs import (
    ArcPlaybackConflict,
    ArcStore,
    concede_active_arc_combat,
    execute_regional_arc_intent,
    project_regional_arcs,
    read_authoritative_region,
    read_legacy_arc_record,
    retreat_active_arc_combat,
    settle_active_arc_combat_if_done,
    stage_and_commit_arc_combat_action,
)
import campaign_packages
import campaign_player
from campaign_player import (
    PlayerCampaignSession,
    project,
    project_staged_view,
    publish_campaign_branch,
)
from models import CharacterDraft, ConfirmDeploymentAction, EndTurnAction, SettleMoveAction
from persist import JsonStore, set_store
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from test_campaign_api import current
from test_session_runtime import Tab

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


def _make_l5_campaign(root: Path, *, seed: int = 502) -> tuple[PlayerCampaignSession, CampaignStore]:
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
        rec.class_level = 5
        rec.subclass = subclass
        rec.hp = rec.hp_max = 48 if cls_id == "fighter" else 38
        rec.xp = 6500
        rec.gold_gp = 600 if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            rec.spell_selection = recommended(
                cls_id,
                level=5,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 5
        records[hid] = rec
        unit = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        unit.hp = unit.hp_max = rec.hp_max
        units[hid] = unit
    party = d.Party(records=records, units=units, currency_gp=600, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="P2 Atomicity Vanguard",
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    return session, store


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


def _capture_live_state(session: PlayerCampaignSession) -> dict[str, Any]:
    st = session.state
    region = read_authoritative_region(session)
    return {
        "revision": st.revision,
        "record_revision": session.saved_record().revision,
        "location": st.location,
        "elapsed_rounds": st.elapsed_rounds,
        "rng": RandomState.capture(session.rng_state()).model_dump(mode="json"),
        "party_gp": st.party.currency_gp,
        "party_xp": {hid: rec.xp for hid, rec in sorted(st.party.records.items())},
        "party_hp": {
            hid: (u.hp, u.hp_max, u.hp_max_reduction, u.dead)
            for hid, u in sorted(st.party.units.items())
        },
        "party_resources": {
            hid: (
                u.hit_dice_spent,
                u.spell_slots_1,
                u.spell_slots_2,
                u.spell_slots_3,
                dict(sorted(u.feature_uses.items())),
            )
            for hid, u in sorted(st.party.units.items())
        },
        "flags": dict(sorted(st.flags.items())),
        "claimed_rewards": sorted(st.claimed_rewards),
        "k1_factions": st.k1_factions.model_dump(mode="json"),
        "k3_travel": st.k3_travel.model_dump(mode="json"),
        "region": region.canonical_dump() if region is not None else None,
        "has_arc_combat": getattr(session, "_arc_combat", None) is not None,
    }


def _capture_disk_state(root: Path, instance_id: str) -> dict[str, Any]:
    rec, region = CampaignStore(root).get_with_region(instance_id)
    st = rec.snapshot.state
    return {
        "revision": rec.revision,
        "state_revision": st.revision,
        "location": st.location,
        "elapsed_rounds": st.elapsed_rounds,
        "rng": rec.snapshot.rng.model_dump(mode="json"),
        "party_gp": st.party.currency_gp,
        "party_xp": {hid: r.xp for hid, r in sorted(st.party.records.items())},
        "party_hp": {
            hid: (u.hp, u.hp_max, u.hp_max_reduction, u.dead)
            for hid, u in sorted(st.party.units.items())
        },
        "flags": dict(sorted(st.flags.items())),
        "claimed_rewards": sorted(st.claimed_rewards),
        "k1_factions": st.k1_factions.model_dump(mode="json"),
        "k3_travel": st.k3_travel.model_dump(mode="json"),
        "region": region.canonical_dump() if region is not None else None,
    }


def _inject_fault(monkeypatch: pytest.MonkeyPatch, fault: str) -> type[Exception]:
    if fault == "projection":
        def fail_project(*args, **kwargs):
            raise RuntimeError("Injected outgoing CampaignView projection failure")

        monkeypatch.setattr(campaign_player, "project", fail_project)
        return RuntimeError
    if fault == "write_region":
        def fail_write_region(self, connection, region, expected_revision):
            raise OSError("Injected SQL failure between campaigns and campaign_regions")

        monkeypatch.setattr(CampaignStore, "_write_region", fail_write_region)
        return OSError
    if fault == "commit":
        def fail_commit(self, connection):
            raise OSError("Injected pre-commit SQLite failure")

        monkeypatch.setattr(CampaignStore, "_commit", fail_commit)
        return OSError
    raise ValueError(f"unknown_fault:{fault}")


def _forbid_arc_store_put(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden_put(self, owner_id, record):
        raise AssertionError(f"ArcStore.put must never be called in live runtime (owner={owner_id})")

    monkeypatch.setattr(ArcStore, "put", forbidden_put)


# ---------------------------------------------------------------------------
# 1. Borders harbor trip (leg.bm.0913_to_0912) — direct session fault matrix
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("fault", ["projection", "write_region", "commit"])
def test_borders_harbor_trip_fault_injection_preserves_live_and_disk_and_retries_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
):
    _forbid_arc_store_put(monkeypatch)
    session, _ = _make_l5_campaign(tmp_path, seed=502)
    execute_regional_arc_intent(
        session,
        arc="hub",
        method="enter_borders",
        params={"slice": "slice1"},
        expected_revision=0,
    )
    assert session.state.revision == 1
    assert project_regional_arcs(session).borders.location_id == "loc.bm.harbor"
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()

    live_before = _capture_live_state(session)
    disk_before = _capture_disk_state(tmp_path, session.instance_id)

    expected_exc = _inject_fault(monkeypatch, fault)
    with pytest.raises(expected_exc):
        execute_regional_arc_intent(
            session,
            arc="borders",
            method="travel_regional",
            params={"leg_id": "leg.bm.0913_to_0912"},
            expected_revision=1,
        )
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)

    # Live session, reopened CampaignStore, and fresh resume are 100% untouched.
    assert _capture_live_state(session) == live_before
    assert _capture_disk_state(tmp_path, session.instance_id) == disk_before
    reopened = _resume_fresh(tmp_path, session.instance_id)
    assert _capture_live_state(reopened) == live_before
    assert project(session).regional_arcs.borders.location_id == "loc.bm.harbor"
    assert project(reopened).regional_arcs.borders.location_id == "loc.bm.harbor"
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()

    # Retrying ONCE after fault clears applies exactly ONE travel change.
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="travel_regional",
        params={"leg_id": "leg.bm.0913_to_0912"},
        expected_revision=1,
    )
    assert session.state.revision == 2
    assert session.state.elapsed_rounds == 1200
    assert project(session).regional_arcs.borders.location_id == "loc.bmb1.fishing_dock"
    assert len(session.state.k3_travel.travel_log) == 1

    rec_after, reg_after = CampaignStore(tmp_path).get_with_region(session.instance_id)
    assert rec_after.revision == 2
    assert rec_after.snapshot.state.elapsed_rounds == 1200
    assert reg_after is not None and reg_after.revision == 2
    assert reg_after.borders is not None and reg_after.borders.state.location == "loc.bmb1.fishing_dock"
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()

    # Duplicate stale retry must fail with stale_revision and spend nothing twice.
    live_after_success = _capture_live_state(session)
    with pytest.raises(IntentError, match="stale_revision"):
        execute_regional_arc_intent(
            session,
            arc="borders",
            method="travel_regional",
            params={"leg_id": "leg.bm.0913_to_0912"},
            expected_revision=1,
        )
    assert _capture_live_state(session) == live_after_success


# ---------------------------------------------------------------------------
# 2. Combat launch, victory settlement, defeat concession & retreat faults
# ---------------------------------------------------------------------------


def _prepare_borders_shore_scouts(root: Path, *, seed: int = 510) -> PlayerCampaignSession:
    session, _ = _make_l5_campaign(root, seed=seed)
    execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=session.state.revision
    )
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="travel_regional",
        params={"leg_id": "leg.bm.0913_to_0912"},
        expected_revision=session.state.revision,
    )
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.signal_tower"},
        expected_revision=session.state.revision,
    )
    return session


@pytest.mark.parametrize("fault", ["projection", "write_region", "commit"])
def test_start_tactical_combat_fault_injection_never_publishes_live_arena(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
):
    _forbid_arc_store_put(monkeypatch)
    session = _prepare_borders_shore_scouts(tmp_path)
    live_before = _capture_live_state(session)
    disk_before = _capture_disk_state(tmp_path, session.instance_id)

    expected_exc = _inject_fault(monkeypatch, fault)
    with pytest.raises(expected_exc):
        execute_regional_arc_intent(
            session,
            arc="borders",
            method="start_tactical_combat",
            params={"encounter_id": "encounter.bmb1.shore_scouts"},
            expected_revision=session.state.revision,
        )
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)

    assert getattr(session, "_arc_combat", None) is None
    assert _capture_live_state(session) == live_before
    assert _capture_disk_state(tmp_path, session.instance_id) == disk_before

    # Retry once launches combat cleanly.
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=session.state.revision,
    )
    assert getattr(session, "_arc_combat", None) is not None
    assert project(session).combat is not None
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()


@pytest.mark.parametrize("fault", ["projection", "write_region", "commit"])
def test_victory_settlement_fault_injection_preserves_arena_and_avoids_double_reward(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
):
    _forbid_arc_store_put(monkeypatch)
    session = _prepare_borders_shore_scouts(tmp_path)
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=session.state.revision,
    )
    ctx = session._arc_combat
    assert ctx is not None
    ctx.game.deployment_pending = False
    hero_id = sorted(session.state.party.units)[0]
    ctx.game.units[hero_id].conditions.append("dodge")
    for unit in ctx.game.units.values():
        if unit.controller == "ai":
            unit.hp = 0
            unit.dead = True
    ctx.game._check_combat_over()

    live_before = _capture_live_state(session)
    disk_before = _capture_disk_state(tmp_path, session.instance_id)
    xp_before = sum(r.xp for r in session.state.party.records.values())

    expected_exc = _inject_fault(monkeypatch, fault)
    with pytest.raises(expected_exc):
        settle_active_arc_combat_if_done(session)
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)

    # Arena stays live & unmutated (even temporary 'dodge' condition intact!) and disk is untouched.
    assert session._arc_combat is ctx
    assert "dodge" in ctx.game.units[hero_id].conditions
    assert _capture_live_state(session) == live_before
    assert _capture_disk_state(tmp_path, session.instance_id) == disk_before

    # Retrying once settles atomically and awards XP strictly once.
    assert settle_active_arc_combat_if_done(session) is True
    assert session._arc_combat is None
    assert session.state.revision == live_before["revision"] + 1
    xp_after = sum(r.xp for r in session.state.party.records.values())
    assert xp_after > xp_before
    assert project(session).regional_arcs.borders.encounters["encounter.bmb1.shore_scouts"] == "combat"
    reopened = _resume_fresh(tmp_path, session.instance_id)
    assert project(reopened).regional_arcs.borders.encounters["encounter.bmb1.shore_scouts"] == "combat"
    assert sum(r.xp for r in reopened.state.party.records.values()) == xp_after
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()

    # Duplicate settlement retry is a strict no-op (zero double award).
    state_after = _capture_live_state(session)
    assert settle_active_arc_combat_if_done(session) is False
    assert _capture_live_state(session) == state_after


@pytest.mark.parametrize("fault", ["projection", "write_region", "commit"])
def test_defeat_concession_fault_injection_and_duplicate_retry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
):
    _forbid_arc_store_put(monkeypatch)
    session = _prepare_borders_shore_scouts(tmp_path)
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=session.state.revision,
    )
    ctx = session._arc_combat
    assert ctx is not None
    for unit in ctx.game.units.values():
        if unit.controller == "player":
            unit.hp = 0

    rev_before = session.state.revision
    live_before = _capture_live_state(session)
    disk_before = _capture_disk_state(tmp_path, session.instance_id)

    expected_exc = _inject_fault(monkeypatch, fault)
    with pytest.raises(expected_exc):
        concede_active_arc_combat(session, confirmed=True, expected_revision=rev_before)
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)

    assert session._arc_combat is ctx
    assert _capture_live_state(session) == live_before
    assert _capture_disk_state(tmp_path, session.instance_id) == disk_before

    # Retry once succeeds cleanly.
    concede_active_arc_combat(session, confirmed=True, expected_revision=rev_before)
    assert session._arc_combat is None
    assert session.state.revision == rev_before + 1
    assert all(u.hp >= 1 and not u.dead for u in session.state.party.units.values())
    rec_after, reg_after = CampaignStore(tmp_path).get_with_region(session.instance_id)
    assert rec_after.revision == rev_before + 1
    assert reg_after is not None and reg_after.revision == rev_before + 1
    assert any("Conceded" in msg for msg in reg_after.messages.borders)
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()

    # Duplicate stale retry gets stale_revision; retry at current rev gets accept_defeat_unavailable.
    with pytest.raises(IntentError, match="stale_revision"):
        concede_active_arc_combat(session, confirmed=True, expected_revision=rev_before)
    with pytest.raises(ValueError, match="accept_defeat_unavailable"):
        concede_active_arc_combat(session, confirmed=True, expected_revision=session.state.revision)


@pytest.mark.parametrize("fault", ["projection", "write_region", "commit"])
def test_tactical_retreat_fault_injection_and_duplicate_retry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
):
    _forbid_arc_store_put(monkeypatch)
    session, _ = _make_l5_campaign(tmp_path, seed=520)
    # Move to Legacy 0918 Gatehouse where retreat advances clock_delta AND moves to Bluff Overlook.
    session._work.state.location = "loc.bm.temple"
    session._work.state.known_locations.add("loc.bm.temple")
    session._work.state.visited_locations.add("loc.bm.temple")
    for arc, method, params in (
        ("hub", "enter_legacy", {}),
        ("legacy", "offer_commission", {}),
        ("legacy", "accept_commission", {}),
        ("legacy", "travel", {"destination": "loc.bmu.gate"}),
        ("legacy", "travel", {"destination": "loc.bml.bluff_overlook"}),
        ("legacy", "travel", {"destination": "loc.bml.gatehouse"}),
        ("legacy", "start_tactical_combat", {"encounter_id": "encounter.bml.gatehouse"}),
    ):
        execute_regional_arc_intent(
            session, arc=arc, method=method, params=params, expected_revision=session.state.revision
        )

    ctx = session._arc_combat
    assert ctx is not None and ctx.can_retreat_bluff is True
    lead_id = sorted(session.state.party.units)[0]
    ctx.game.units[lead_id].hp_max_reduction = 12
    ctx.game.units[lead_id].hp_max -= 12
    ctx.game.units[lead_id].hp = min(ctx.game.units[lead_id].hp, ctx.game.units[lead_id].hp_max)

    rev_before = session.state.revision
    elapsed_before = session.state.elapsed_rounds
    live_before = _capture_live_state(session)
    disk_before = _capture_disk_state(tmp_path, session.instance_id)

    expected_exc = _inject_fault(monkeypatch, fault)
    with pytest.raises(expected_exc):
        retreat_active_arc_combat(session, expected_revision=rev_before)
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)

    assert session._arc_combat is ctx
    assert session.state.party.units[lead_id].hp_max_reduction == 0
    assert _capture_live_state(session) == live_before
    assert _capture_disk_state(tmp_path, session.instance_id) == disk_before

    # Retry once retreats cleanly to Bluff Overlook with exact clock delta and hp_max_reduction.
    retreat_active_arc_combat(session, expected_revision=rev_before)
    assert session._arc_combat is None
    assert session.state.revision == rev_before + 1
    assert session.state.elapsed_rounds > elapsed_before
    assert session.state.party.units[lead_id].hp_max_reduction == 12
    assert project(session).regional_arcs.legacy.location_id == "loc.bml.bluff_overlook"
    reopened = _resume_fresh(tmp_path, session.instance_id)
    assert project(reopened).regional_arcs.legacy.location_id == "loc.bml.bluff_overlook"
    assert reopened.state.party.units[lead_id].hp_max_reduction == 12
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()

    # Duplicate stale retry raises stale_revision; retry at current rev raises retreat_not_available.
    with pytest.raises(IntentError, match="stale_revision"):
        retreat_active_arc_combat(session, expected_revision=rev_before)
    with pytest.raises(ValueError, match="retreat_not_available"):
        retreat_active_arc_combat(session, expected_revision=session.state.revision)


# ---------------------------------------------------------------------------
# 3. Zero ArcStore.put across full lifecycle & no sidecar created on new saves
# ---------------------------------------------------------------------------


def test_full_regional_lifecycle_never_calls_arc_store_put_or_creates_sidecar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    _forbid_arc_store_put(monkeypatch)
    session, store = _make_l5_campaign(tmp_path, seed=530)
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()
    assert project(session).regional_arcs.active_arc == "none"
    assert not (tmp_path / "campaign_arcs.sqlite3").exists()

    # Ordinary intents, start combat, retreat, concede, settle victory, return to castle, ordinary move!
    execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=session.state.revision
    )
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="travel_regional",
        params={"leg_id": "leg.bm.0913_to_0912"},
        expected_revision=session.state.revision,
    )
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.signal_tower"},
        expected_revision=session.state.revision,
    )
    # Start -> withdraw
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=session.state.revision,
    )
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="retreat_active_combat",
        params={},
        expected_revision=session.state.revision,
    )
    # Start -> concede
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=session.state.revision,
    )
    for u in session._arc_combat.game.units.values():
        if u.controller == "player":
            u.hp = 0
    concede_active_arc_combat(session, confirmed=True, expected_revision=session.state.revision)
    # Start -> settle victory
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=session.state.revision,
    )
    session._arc_combat.game.deployment_pending = False
    for u in session._arc_combat.game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    session._arc_combat.game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True

    # Return to castle and execute an ordinary non-regional district move (must preserve regional progress!)
    execute_regional_arc_intent(
        session, arc="hub", method="return_to_castle", params={}, expected_revision=session.state.revision
    )
    first_exit = project(session).view.exits[0]
    session.travel(first_exit.id, expected_revision=session.state.revision)

    assert not (tmp_path / "campaign_arcs.sqlite3").exists()
    rec, region = store.get_with_region(session.instance_id)
    assert rec.revision == session.state.revision
    assert region is not None
    assert region.revision == rec.revision
    assert region.active_arc == "none"
    assert region.borders is not None
    assert region.borders.state.encounters["encounter.bmb1.shore_scouts"] == "combat"


# ---------------------------------------------------------------------------
# 4. Read-only legacy sidecar fallback & atomic v1 -> v2 first regional write
# ---------------------------------------------------------------------------


def test_legacy_sidecar_readonly_fallback_and_atomic_v1_to_v2_upgrade(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    _forbid_arc_store_put(monkeypatch)
    entry = MANIFEST["fixtures"]["regional_borders"]
    campaign_id = entry["ids"]["campaign_id"]
    for rel in entry["files"]:
        shutil.copy2(FIXTURES_ROOT / rel, tmp_path / Path(rel).name)

    campaigns_path = tmp_path / "campaigns.sqlite3"
    arcs_path = tmp_path / "campaign_arcs.sqlite3"
    campaigns_sha_before = _sha256(campaigns_path)
    arcs_sha_before = _sha256(arcs_path)
    assert _db_user_version(campaigns_path) == DB_VERSION_V1

    # Read-only resume & projection reads legacy sidecar without modifying either SQLite file.
    resumed = _resume_fresh(tmp_path, campaign_id)
    view_before = project(resumed)
    assert view_before.regional_arcs.active_arc == "borders"
    assert view_before.regional_arcs.borders.location_id == "loc.bmb1.signal_tower"
    assert _sha256(campaigns_path) == campaigns_sha_before
    assert _sha256(arcs_path) == arcs_sha_before
    assert _db_user_version(campaigns_path) == DB_VERSION_V1

    # Injected _write_region failure rolls back v1 -> v2 upgrade and preserves both files.
    live_before = _capture_live_state(resumed)
    _inject_fault(monkeypatch, "write_region")
    with pytest.raises(OSError, match="Injected SQL failure"):
        execute_regional_arc_intent(
            resumed,
            arc="borders",
            method="move_local",
            params={"destination": "loc.bmb1.fishing_dock"},
            expected_revision=resumed.state.revision,
        )
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)
    assert _capture_live_state(resumed) == live_before
    assert _db_user_version(campaigns_path) == DB_VERSION_V1
    assert _sha256(arcs_path) == arcs_sha_before

    # Retry succeeds: atomically upgrades campaigns.sqlite3 to v2, writes campaign_regions
    # with legacy_arc_sidecar provenance, and keeps campaign_arcs.sqlite3 SHA-256 identical.
    execute_regional_arc_intent(
        resumed,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.fishing_dock"},
        expected_revision=resumed.state.revision,
    )
    assert _db_user_version(campaigns_path) == DB_VERSION_CURRENT
    assert _sha256(arcs_path) == arcs_sha_before

    rec, region = CampaignStore(tmp_path).get_with_region(campaign_id)
    assert region is not None
    assert region.revision == rec.revision
    assert region.borders is not None and region.borders.state.location == "loc.bmb1.fishing_dock"
    assert region.provenance == RegionMigrationProvenance(
        source="legacy_arc_sidecar",
        source_owner_id=campaign_id,
        source_file="campaign_arcs.sqlite3",
        source_sha256=arcs_sha_before,
        imported_at_revision=live_before["revision"],
    )

    # Fresh resume reads authoritative campaigns.sqlite3 (ignoring stale signal_tower in legacy sidecar).
    reopened = _resume_fresh(tmp_path, campaign_id)
    assert project(reopened).regional_arcs.borders.location_id == "loc.bmb1.fishing_dock"
    # Legacy reader remains honest and strictly reads campaign_arcs.sqlite3.
    legacy_row, legacy_sha = read_legacy_arc_record(tmp_path, campaign_id)
    assert legacy_row is not None and legacy_sha == arcs_sha_before
    assert json.loads(legacy_row.borders_json)["location"] == "loc.bmb1.signal_tower"


# ---------------------------------------------------------------------------
# 5. Exported Wave-4 interfaces for P3 (atomic branch creation & projection)
# ---------------------------------------------------------------------------


def test_p3_exported_atomic_branch_creation_and_staged_projection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    _forbid_arc_store_put(monkeypatch)
    source_root = tmp_path / "src"
    target_root = tmp_path / "dst"
    session, _ = _make_l5_campaign(source_root, seed=540)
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
    src_region = read_authoritative_region(session)
    assert src_region is not None

    # Build a forked candidate branch record + rebound RegionalSnapshot.
    branch_store = CampaignStore(target_root)
    new_id, new_party_id = str(uuid4()), str(uuid4())
    fork_record = session.saved_record()
    fork_record.id = new_id
    fork_record.party_id = new_party_id
    fork_record.snapshot.state.instance_id = new_id
    rebound_region = src_region.rebind(
        campaign_id=new_id,
        revision=fork_record.revision,
        provenance=RegionMigrationProvenance(
            source="manual_save_branch",
            source_owner_id=session.instance_id,
            imported_at_revision=fork_record.revision,
        ),
    )

    # Mismatched owner id or revision fails closed before touching SQLite.
    with pytest.raises(CampaignConflict):
        create_campaign_branch_with_region(branch_store, fork_record, src_region)
    with pytest.raises(CampaignConflict):
        create_campaign_branch_with_region(
            branch_store,
            fork_record,
            rebound_region.with_revision(fork_record.revision + 1),
        )
    assert branch_store.list_records() == []

    # Prepare an unpublished branch session; verify projection / SQL / commit faults leave 0 rows.
    ir, catalog, bindings, _ = campaign_packages.package()
    from campaign_manual_saves import ReplayStore

    branch_session = PlayerCampaignSession.resume(
        ReplayStore(fork_record),
        new_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )
    staged_view = project_staged_view(branch_session, staged_record=fork_record, staged_region=rebound_region)
    assert staged_view.id == new_id
    assert staged_view.regional_arcs.borders.location_id == "loc.bmb1.fishing_dock"

    for fault in ("projection", "write_region", "commit"):
        expected_exc = _inject_fault(monkeypatch, fault)
        with pytest.raises(expected_exc):
            publish_campaign_branch(branch_session, branch_store, fork_record, rebound_region)
        monkeypatch.undo()
        _forbid_arc_store_put(monkeypatch)
        assert branch_store.list_records() == []
        assert branch_session._store is not branch_store

    # Clean atomic publication writes both tables once and binds session._store.
    published_session, published_view = publish_campaign_branch(
        branch_session, branch_store, fork_record, rebound_region
    )
    assert published_session._store is branch_store
    assert published_view.regional_arcs.borders.location_id == "loc.bmb1.fishing_dock"
    stored_rec, stored_reg = CampaignStore(target_root).get_with_region(new_id)
    assert stored_rec.id == new_id
    assert stored_reg == rebound_region
    assert not (target_root / "campaign_arcs.sqlite3").exists()


# ---------------------------------------------------------------------------
# 6. Exported Wave-4 interfaces for P4 (revision-aware staged arc combat)
# ---------------------------------------------------------------------------


def test_p4_exported_staged_arc_combat_action_and_revision_guards(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    _forbid_arc_store_put(monkeypatch)
    session = _prepare_borders_shore_scouts(tmp_path, seed=550)
    execute_regional_arc_intent(
        session,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=session.state.revision,
    )
    rev = session.state.revision
    ctx = session._arc_combat
    assert ctx is not None and ctx.game.deployment_pending is True

    # 1. Stale campaign body revision is rejected BEFORE touching the live arena!
    with pytest.raises(IntentError, match="stale_revision"):
        session.arc_combat_action(ConfirmDeploymentAction(), expected_revision=rev - 1)
    assert session._arc_combat is ctx
    assert ctx.game.deployment_pending is True

    # 2. Invalid playback acknowledgment is rejected with ArcPlaybackConflict (subclass of CampaignConflict).
    with pytest.raises(ArcPlaybackConflict):
        session.arc_combat_action(
            SettleMoveAction(),
            expected_revision=rev,
            playback_id=999,
            playback_epoch="wrong-epoch",
        )
    assert session._arc_combat is ctx
    assert ctx.game.deployment_pending is True

    # 3. Rejection after internal mutation AND failed outgoing projection NEVER leak live arena mutations!
    orig_apply_1 = ctx.game.__class__.apply

    def mutate_then_reject(game_self, action):
        game_self.deployment_pending = False
        raise ValueError("rejected_after_mutation")

    monkeypatch.setattr(ctx.game.__class__, "apply", mutate_then_reject)
    with pytest.raises(ValueError, match="rejected_after_mutation"):
        session.arc_combat_action(ConfirmDeploymentAction(), expected_revision=rev)
    monkeypatch.setattr(ctx.game.__class__, "apply", orig_apply_1)
    assert session._arc_combat is ctx
    assert ctx.game.deployment_pending is True

    _inject_fault(monkeypatch, "projection")
    with pytest.raises(RuntimeError, match="Injected outgoing CampaignView projection failure"):
        session.arc_combat_action(ConfirmDeploymentAction(), expected_revision=rev)
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)
    assert session._arc_combat is ctx
    assert ctx.game.deployment_pending is True

    # 4. Valid confirm_deployment succeeds on staged copy, validates projection, and publishes!
    view_deployed, settled = session.arc_combat_action(ConfirmDeploymentAction(), expected_revision=rev)
    assert settled is False
    assert view_deployed.combat is not None
    assert view_deployed.combat.deployment_pending is False
    assert session._arc_combat is not None and session._arc_combat.game.deployment_pending is False

    # 5. Durable store drift (another tab/process advanced CampaignStore) is rejected BEFORE touching arena!
    rec = CampaignStore(tmp_path).get(session.instance_id)
    drifted = rec.model_copy(deep=True)
    drifted.revision += 1
    drifted.snapshot.state.revision += 1
    CampaignStore(tmp_path).put(drifted, expected_revision=rec.revision)
    with pytest.raises(CampaignConflict):
        stage_and_commit_arc_combat_action(
            session, EndTurnAction(), expected_revision=rev
        )
    assert session._arc_combat is not None

    # 6. Fresh combat where the final action triggers atomic settlement: SQL/commit fault keeps pre-action arena!
    session2 = _prepare_borders_shore_scouts(tmp_path / "settle_p4", seed=551)
    execute_regional_arc_intent(
        session2,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=session2.state.revision,
    )
    rev2 = session2.state.revision
    live_ctx = session2._arc_combat
    assert live_ctx is not None
    live_ctx.game.deployment_pending = False
    for unit in live_ctx.game.units.values():
        if unit.controller == "ai":
            unit.hp = 0
            unit.dead = True
    # Trigger combat resolution inside apply via a deterministic hook on the staged copy.
    orig_apply = live_ctx.game.__class__.apply

    def finish_on_end_turn(game_self, action):
        if getattr(action, "type", None) == "end_turn":
            game_self._check_combat_over()
            return game_self.to_state()
        return orig_apply(game_self, action)

    monkeypatch.setattr(live_ctx.game.__class__, "apply", finish_on_end_turn)
    _inject_fault(monkeypatch, "write_region")
    with pytest.raises(OSError, match="Injected SQL failure"):
        session2.arc_combat_action(EndTurnAction(), expected_revision=rev2)
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)
    monkeypatch.setattr(live_ctx.game.__class__, "apply", finish_on_end_turn)

    # Pre-action arena is STILL live (combat_over still False!) and SQLite stayed at rev2.
    assert session2._arc_combat is live_ctx
    assert live_ctx.game.combat_over is False
    assert CampaignStore(tmp_path / "settle_p4").get(session2.instance_id).revision == rev2

    # Retrying once settles atomically in one commit and returns (view, True).
    final_view, settled2 = session2.arc_combat_action(EndTurnAction(), expected_revision=rev2)
    assert settled2 is True
    assert session2._arc_combat is None
    assert final_view.revision == rev2 + 1
    assert final_view.combat is None
    assert final_view.regional_arcs.borders.encounters["encounter.bmb1.shore_scouts"] == "combat"
    assert not (tmp_path / "settle_p4" / "campaign_arcs.sqlite3").exists()


# ---------------------------------------------------------------------------
# 7. HTTP API fault injection on Borders harbor trip (requires loopback)
# ---------------------------------------------------------------------------


@pytest.fixture
def isolated_http_client(tmp_path: Path):
    import main

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(main.app, raise_server_exceptions=False) as client:
            yield client, tmp_path
    finally:
        set_store(None)


def _send_regional_http(
    tab: Tab,
    arc: str,
    method: str,
    params: dict | None = None,
    *,
    campaign_id: str | None = None,
    revision: int | None = None,
    expected_status: int | None = 200,
    raw_post: bool = False,
):
    if campaign_id is None or revision is None:
        state = current(tab)
        campaign_id = state["id"] if campaign_id is None else campaign_id
        revision = state["revision"] if revision is None else revision
    payload = {
        "revision": revision,
        "intent": {
            "type": "regional_arc",
            "arc": arc,
            "method": method,
            "params": params or {},
        },
    }
    path = f"/campaigns/{campaign_id}/intent"
    if raw_post:
        response = tab.client.post(path, json=payload, headers=tab.headers())
    else:
        response = tab.post(path, payload)
    if expected_status is not None:
        assert response.status_code == expected_status, response.text
    return response


@pytest.mark.parametrize(
    ("fault", "expected_status"),
    [
        ("projection", 500),
        ("write_region", 503),
        ("commit", 503),
    ],
)
def test_http_borders_harbor_trip_fault_injection_and_single_retry(
    isolated_http_client,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
    expected_status: int,
):
    client, root = isolated_http_client
    _forbid_arc_store_put(monkeypatch)
    session, _ = _make_l5_campaign(root, seed=502)

    tab = Tab(client)
    resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
    assert resumed.status_code == 200, resumed.text
    entered = _send_regional_http(
        tab, "hub", "enter_borders", {"slice": "slice1"}, campaign_id=session.instance_id, revision=0
    ).json()
    assert entered["revision"] == 1
    assert entered["view"]["elapsed_rounds"] == 0
    assert entered["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"
    assert not (root / "campaign_arcs.sqlite3").exists()

    tab_rev_before = tab.revision
    disk_before = _capture_disk_state(root, session.instance_id)

    _inject_fault(monkeypatch, fault)
    failed = _send_regional_http(
        tab,
        "borders",
        "travel_regional",
        {"leg_id": "leg.bm.0913_to_0912"},
        campaign_id=session.instance_id,
        revision=1,
        expected_status=None,
        raw_post=True,
    )
    assert failed.status_code == expected_status, failed.text
    if "x-state-revision" in failed.headers:
        assert failed.headers["x-state-revision"] == tab_rev_before
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)

    # Confirm SessionMiddleware rolled back runtime.revision on both 500 and 503!
    tab.read()
    assert tab.revision == tab_rev_before

    # Live GET /campaigns/active, reopened CampaignStore, and fresh second Tab resume all match rev 1!
    assert _capture_disk_state(root, session.instance_id) == disk_before
    live = current(tab)
    assert live["revision"] == 1
    assert live["view"]["elapsed_rounds"] == 0
    assert live["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"

    other_tab = Tab(client)
    independent_resume = other_tab.post(f"/campaigns/{session.instance_id}/resume", {})
    assert independent_resume.status_code == 200, independent_resume.text
    resumed_view = independent_resume.json()
    assert resumed_view["revision"] == 1
    assert resumed_view["view"]["elapsed_rounds"] == 0
    assert resumed_view["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"
    assert not (root / "campaign_arcs.sqlite3").exists()

    # Retrying ONCE on the original tab applies exactly one harbor trip!
    retried = _send_regional_http(
        tab,
        "borders",
        "travel_regional",
        {"leg_id": "leg.bm.0913_to_0912"},
        campaign_id=session.instance_id,
        revision=1,
        expected_status=200,
    ).json()
    assert retried["revision"] == 2
    assert retried["view"]["elapsed_rounds"] == 1200
    assert retried["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.fishing_dock"
    assert not (root / "campaign_arcs.sqlite3").exists()

    # Duplicate stale retry with revision=1 returns HTTP 409 and changes nothing.
    stale = _send_regional_http(
        tab,
        "borders",
        "travel_regional",
        {"leg_id": "leg.bm.0913_to_0912"},
        campaign_id=session.instance_id,
        revision=1,
        expected_status=409,
    )
    assert stale.status_code == 409
    assert current(tab)["revision"] == 2
    assert current(tab)["view"]["elapsed_rounds"] == 1200


# ---------------------------------------------------------------------------
# 8. Blocker 1 regressions: legacy ordinary updates, active-arc rejection,
#    atomic store put/migrate import, candidate view validation & HTTP 409
# ---------------------------------------------------------------------------


def _copy_regional_borders_fixture(dst: Path) -> tuple[str, Path, Path]:
    entry = MANIFEST["fixtures"]["regional_borders"]
    cid = entry["ids"]["campaign_id"]
    dst.mkdir(parents=True, exist_ok=True)
    for rel in entry["files"]:
        shutil.copy2(FIXTURES_ROOT / rel, dst / Path(rel).name)
    return cid, dst / "campaigns.sqlite3", dst / "campaign_arcs.sqlite3"


def test_blocker1_legacy_ordinary_travel_rejected_before_mutation_and_stays_resumable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Exact Blocker 1 reproducer: resume legacy regional_borders rev 5, send ordinary harbor->temple travel."""
    from session_runtime import SessionMiddleware
    from test_campaign_regional_combat_api import _SyncCampaignASGIApp, _SyncTab

    _forbid_arc_store_put(monkeypatch)
    cid, campaigns_path, arcs_path = _copy_regional_borders_fixture(tmp_path)
    campaigns_sha_before = _sha256(campaigns_path)
    arcs_sha_before = _sha256(arcs_path)
    assert _db_user_version(campaigns_path) == DB_VERSION_V1

    set_store(JsonStore(tmp_path))
    try:
        mw = SessionMiddleware(_SyncCampaignASGIApp())
        tab = _SyncTab(mw)

        r_resume = tab.post(f"/campaigns/{cid}/resume", {})
        assert r_resume.status_code == 200, r_resume.text
        v5 = r_resume.json()
        assert v5["revision"] == 5
        assert v5["view"]["elapsed_rounds"] == 1240
        assert v5["regional_arcs"]["active_arc"] == "borders"
        assert v5["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.signal_tower"

        # Read-only resume must preserve v1 byte identity.
        assert _sha256(campaigns_path) == campaigns_sha_before
        assert _sha256(arcs_path) == arcs_sha_before

        # Ordinary Castle Blackmarsh travel while Borders is active MUST be rejected before mutation.
        r_travel = tab.post(
            f"/campaigns/{cid}/intent",
            {"revision": 5, "intent": {"type": "travel", "route": "route.bm.harbor_temple"}},
        )
        assert r_travel.status_code == 400, r_travel.text

        # Both SQLite files remain byte-identical (still v1 rev 5), and live view stays at rev 5.
        assert _sha256(campaigns_path) == campaigns_sha_before
        assert _sha256(arcs_path) == arcs_sha_before
        assert _db_user_version(campaigns_path) == DB_VERSION_V1

        live = tab.request("GET", "/campaigns/active").json()
        assert live["revision"] == 5
        assert live["view"]["location"] == "loc.bm.harbor"
        assert live["view"]["elapsed_rounds"] == 1240
        assert live["regional_arcs"]["active_arc"] == "borders"
        assert live["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.signal_tower"

        # Direct store list_entries and fresh restart resume MUST succeed cleanly.
        entries = {e.id: e for e in CampaignStore(tmp_path).list_entries()}
        assert entries[cid].unavailable_reason is None
        assert entries[cid].record is not None and entries[cid].record.revision == 5

        other_tab = _SyncTab(mw)
        r_resume2 = other_tab.post(f"/campaigns/{cid}/resume", {})
        assert r_resume2.status_code == 200, r_resume2.text
        assert r_resume2.json()["revision"] == 5
        assert r_resume2.json()["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.signal_tower"

        # Direct Python session call while active regional arc is active ALSO rejects before mutation.
        direct_sess = _resume_fresh(tmp_path, cid)
        with pytest.raises(IntentError):
            direct_sess.travel("route.bm.harbor_temple", expected_revision=5)
        assert _sha256(campaigns_path) == campaigns_sha_before
        assert direct_sess.state.revision == 5

        # After explicit return_to_castle, ordinary harbor->temple travel succeeds and preserves Borders progress.
        r_park = tab.post(
            f"/campaigns/{cid}/intent",
            {"revision": 5, "intent": {"type": "regional_arc", "arc": "hub", "method": "return_to_castle", "params": {}}},
        )
        assert r_park.status_code == 200, r_park.text
        assert r_park.json()["revision"] == 6
        assert r_park.json()["regional_arcs"]["active_arc"] == "none"

        r_travel_ok = tab.post(
            f"/campaigns/{cid}/intent",
            {"revision": 6, "intent": {"type": "travel", "route": "route.bm.harbor_temple"}},
        )
        assert r_travel_ok.status_code == 200, r_travel_ok.text
        v7 = r_travel_ok.json()
        assert v7["revision"] == 7
        assert v7["view"]["location"] == "loc.bm.temple"
        assert v7["view"]["elapsed_rounds"] == 1250
        assert v7["regional_arcs"]["active_arc"] == "none"
        assert v7["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.signal_tower"
        assert _sha256(arcs_path) == arcs_sha_before

        # Unavailable legacy record returns documented HTTP 409 conflict on resume (preserving bytes).
        bad_dir = tmp_path / "unavailable_legacy"
        bad_cid, bad_campaigns, bad_arcs = _copy_regional_borders_fixture(bad_dir)
        with sqlite3.connect(bad_arcs) as adb:
            adb.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", ("{corrupt", bad_cid))
        bad_c_sha = _sha256(bad_campaigns)
        bad_a_sha = _sha256(bad_arcs)
        set_store(JsonStore(bad_dir))
        mw_bad = SessionMiddleware(_SyncCampaignASGIApp())
        tab_bad = _SyncTab(mw_bad)
        r_bad = tab_bad.post(f"/campaigns/{bad_cid}/resume", {})
        assert r_bad.status_code == 409, r_bad.text
        assert _sha256(bad_campaigns) == bad_c_sha
        assert _sha256(bad_arcs) == bad_a_sha
    finally:
        set_store(None)


@pytest.mark.parametrize("fault", ["projection", "write_region", "commit"])
def test_blocker1_legacy_parked_arc_ordinary_travel_atomically_imports_with_fault_and_retry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
):
    """Ordinary travel on a legacy v1 campaign with a parked regional sidecar validates view, imports atomically, and rolls back on fault."""
    _forbid_arc_store_put(monkeypatch)
    cid, campaigns_path, arcs_path = _copy_regional_borders_fixture(tmp_path)
    # Park the legacy sidecar row (`active_arc = "none"`) while keeping campaigns.sqlite3 at v1 rev 5.
    with sqlite3.connect(arcs_path) as adb:
        raw_arc = json.loads(adb.execute("SELECT payload FROM arc_states WHERE owner_id=?", (cid,)).fetchone()[0])
        raw_arc["active_arc"] = "none"
        adb.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(raw_arc), cid))
        adb.commit()

    campaigns_sha_before = _sha256(campaigns_path)
    arcs_sha_before = _sha256(arcs_path)
    assert _db_user_version(campaigns_path) == DB_VERSION_V1

    session = _resume_fresh(tmp_path, cid)
    assert _sha256(campaigns_path) == campaigns_sha_before
    assert _sha256(arcs_path) == arcs_sha_before

    # Inject fault during ordinary travel -> zero commit, v1 DB stays at rev 5, live session stays at rev 5.
    _inject_fault(monkeypatch, fault)
    expected_exc = RuntimeError if fault == "projection" else OSError
    with pytest.raises(expected_exc):
        session.travel("route.bm.harbor_temple", expected_revision=5)
    monkeypatch.undo()
    _forbid_arc_store_put(monkeypatch)

    assert _db_user_version(campaigns_path) == DB_VERSION_V1
    assert session.state.revision == 5
    assert session.state.location == "loc.bm.harbor"
    assert CampaignStore(tmp_path).get_with_region(cid)[0].revision == 5
    assert _sha256(arcs_path) == arcs_sha_before

    # Retry once: atomically upgrades v1 -> v2, commits rev 6, and imports parked Borders progress!
    session.travel("route.bm.harbor_temple", expected_revision=5)
    assert _db_user_version(campaigns_path) == DB_VERSION_CURRENT
    assert _sha256(arcs_path) == arcs_sha_before

    restarted_store = CampaignStore(tmp_path)
    rec6, reg6 = restarted_store.get_with_region(cid)
    assert rec6.revision == 6
    assert rec6.snapshot.state.location == "loc.bm.temple"
    assert rec6.snapshot.state.elapsed_rounds == 1250
    assert reg6 is not None
    assert reg6.revision == 6
    assert reg6.active_arc == "none"
    assert reg6.borders is not None
    assert reg6.borders.state.location == "loc.bmb1.signal_tower"
    assert reg6.provenance is not None and reg6.provenance.source == "legacy_arc_sidecar"

    restarted = _resume_fresh(tmp_path, cid)
    view6 = project(restarted)
    assert view6.revision == 6
    assert view6.view.location == "loc.bm.temple"
    assert view6.regional_arcs.active_arc == "none"
    assert view6.regional_arcs.borders is not None
    assert view6.regional_arcs.borders.location_id == "loc.bmb1.signal_tower"


@pytest.mark.parametrize("fault", ["write", "write_region", "commit"])
def test_blocker1_legacy_store_put_and_migrate_preserve_region_atomically_with_fault_injection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
):
    """Direct CampaignStore.put and migrate resolve legacy sidecars, reject drifting puts, and import atomically on valid writes."""
    from adventure.campaign_state import PackagePin, join_migration

    # 1. Drifting ordinary store.put on active legacy Borders rejects with CampaignConflict before touching v1 DB.
    drift_dir = tmp_path / "drift"
    cid, campaigns_path, arcs_path = _copy_regional_borders_fixture(drift_dir)
    c_sha = _sha256(campaigns_path)
    a_sha = _sha256(arcs_path)
    store = CampaignStore(drift_dir)
    rec5 = store.get(cid)
    assert _sha256(campaigns_path) == c_sha

    drifted = rec5.model_copy(deep=True)
    drifted.revision = 6
    drifted.snapshot.state.revision = 6
    drifted.snapshot.state.elapsed_rounds += 10
    drifted.snapshot.state.location = "loc.bm.temple"
    with pytest.raises(CampaignConflict, match="borders_elapsed_rounds_drift"):
        store.put(drifted, expected_revision=5)
    assert _sha256(campaigns_path) == c_sha
    assert _sha256(arcs_path) == a_sha
    assert _db_user_version(campaigns_path) == DB_VERSION_V1

    # 2. Consistent ordinary store.put (unchanged clock/gp/k1/k3) atomically imports legacy sidecar + rolls back on fault.
    put_dir = tmp_path / "consistent_put"
    p_cid, p_campaigns, p_arcs = _copy_regional_borders_fixture(put_dir)
    p_arcs_sha = _sha256(p_arcs)
    p_store = CampaignStore(put_dir)
    p_rec5 = p_store.get(p_cid)
    consistent = p_rec5.model_copy(deep=True)
    consistent.revision = 6
    consistent.snapshot.state.revision = 6

    orig_write = CampaignStore._write
    if fault == "write":
        def fail_write(self, conn, rec, exp):
            orig_write(self, conn, rec, exp)
            raise OSError("Injected write fault")
        monkeypatch.setattr(CampaignStore, "_write", fail_write)
    else:
        _inject_fault(monkeypatch, fault)
    with pytest.raises(OSError):
        p_store.put(consistent, expected_revision=5)
    monkeypatch.undo()
    assert _db_user_version(p_campaigns) == DB_VERSION_V1
    assert CampaignStore(put_dir).get_with_region(p_cid) == (p_rec5, None)
    assert _sha256(p_arcs) == p_arcs_sha

    p_store.put(consistent, expected_revision=5)
    assert _db_user_version(p_campaigns) == DB_VERSION_CURRENT
    got_rec, got_reg = CampaignStore(put_dir).get_with_region(p_cid)
    assert got_rec.revision == 6
    assert got_reg is not None and got_reg.revision == 6 and got_reg.active_arc == "borders"
    assert got_reg.borders is not None and got_reg.borders.state.location == "loc.bmb1.signal_tower"
    assert _sha256(p_arcs) == p_arcs_sha

    # 3. store.migrate (e.g. district join) on legacy v1 atomically upgrades and imports sidecar + rolls back on fault.
    mig_dir = tmp_path / "migrate"
    m_cid, m_campaigns, m_arcs = _copy_regional_borders_fixture(mig_dir)
    m_arcs_sha = _sha256(m_arcs)
    m_store = CampaignStore(mig_dir)
    m_rec5 = m_store.get(m_cid)
    migrated = m_rec5.model_copy(deep=True)
    migrated.revision = 6
    migrated.snapshot.state.revision = 6
    migrated.packages.append(PackagePin(id="blackmarsh_future_district", version=1, fingerprint="f" * 64))
    migrated.migrations.append(join_migration("blackmarsh_future_district", 1))

    if fault == "write":
        def fail_write2(self, conn, rec, exp):
            orig_write(self, conn, rec, exp)
            raise OSError("Injected migrate write fault")
        monkeypatch.setattr(CampaignStore, "_write", fail_write2)
    else:
        _inject_fault(monkeypatch, fault)
    with pytest.raises(OSError):
        m_store.migrate(migrated, expected_revision=5)
    monkeypatch.undo()
    assert _db_user_version(m_campaigns) == DB_VERSION_V1
    assert CampaignStore(mig_dir).get_with_region(m_cid) == (m_rec5, None)

    m_store.migrate(migrated, expected_revision=5)
    assert _db_user_version(m_campaigns) == DB_VERSION_CURRENT
    m_got_rec, m_got_reg = CampaignStore(mig_dir).get_with_region(m_cid)
    assert m_got_rec.revision == 6 and m_got_rec.packages[-1].id == "blackmarsh_future_district"
    assert m_got_reg is not None and m_got_reg.revision == 6 and m_got_reg.active_arc == "borders"
    assert m_got_reg.borders is not None and m_got_reg.borders.state.location == "loc.bmb1.signal_tower"
    assert _sha256(m_arcs) == m_arcs_sha


def test_blocker1_v2_active_regional_arc_rejects_ordinary_travel_and_allows_zero_clock_gear(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """On migrated v2 campaigns, active regional arcs reject ordinary Castle travel before mutation while allowing zero-clock gear/hero management."""
    from session_runtime import SessionMiddleware
    from test_campaign_regional_combat_api import _SyncCampaignASGIApp, _SyncTab

    _forbid_arc_store_put(monkeypatch)
    session, store = _make_l5_campaign(tmp_path, seed=551)
    execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
    )
    execute_regional_arc_intent(
        session, arc="borders", method="travel_regional", params={"leg_id": "leg.bm.0913_to_0912"}, expected_revision=1
    )

    set_store(JsonStore(tmp_path))
    try:
        mw = SessionMiddleware(_SyncCampaignASGIApp())
        tab = _SyncTab(mw)
        resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
        assert resumed.status_code == 200, resumed.text
        v2 = resumed.json()
        assert v2["revision"] == 2
        assert v2["regional_arcs"]["active_arc"] == "borders"

        disk_before = _capture_disk_state(tmp_path, session.instance_id)
        rejected = tab.post(
            f"/campaigns/{session.instance_id}/intent",
            {"revision": 2, "intent": {"type": "travel", "route": "route.bm.harbor_temple"}},
        )
        assert rejected.status_code == 400, rejected.text
        assert _capture_disk_state(tmp_path, session.instance_id) == disk_before
        assert tab.request("GET", "/campaigns/active").json()["revision"] == 2

        # Zero-clock hero weapon preset switch succeeds while in Borders and keeps region revision aligned!
        hero_id = v2["party"][0]["record"]["id"]
        cur_preset = v2["equipment"][0]["equipped"]["active_set"]
        switched = tab.post(
            f"/campaigns/{session.instance_id}/intent",
            {"revision": 2, "intent": {"type": "switch_weapons", "hero": hero_id, "preset": 1 - cur_preset}},
        )
        assert switched.status_code == 200, switched.text
        v3 = switched.json()
        assert v3["revision"] == 3
        assert v3["regional_arcs"]["active_arc"] == "borders"
        rec3, reg3 = CampaignStore(tmp_path).get_with_region(session.instance_id)
        assert rec3.revision == 3 and reg3 is not None and reg3.revision == 3
    finally:
        set_store(None)


# ---------------------------------------------------------------------------
# 9. Blocker 5 regressions: two-session revision coherence & staged projections
# ---------------------------------------------------------------------------


def test_blocker5_two_sessions_and_stale_tab_never_mix_campaign_and_regional_revisions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """Exact Blocker 5 reproducer: two sessions resumed at rev 5; session 1 advances to fishing_dock; session 2 must never display rev 5 with rev 6's location."""
    from session_runtime import SessionMiddleware
    from test_campaign_regional_combat_api import _SyncCampaignASGIApp, _SyncTab

    _forbid_arc_store_put(monkeypatch)

    # 1. Exact reproduction on disposable copy of legacy regional_borders (rev 5 -> rev 6).
    legacy_dir = tmp_path / "legacy_two_sessions"
    cid, _, _ = _copy_regional_borders_fixture(legacy_dir)
    sess_a = _resume_fresh(legacy_dir, cid)
    sess_b = _resume_fresh(legacy_dir, cid)
    assert sess_a.state.revision == 5 and sess_b.state.revision == 5
    assert project(sess_b).regional_arcs.borders.location_id == "loc.bmb1.signal_tower"

    # Session A advances to fishing dock (rev 5 -> 6, upgrading v1 -> v2).
    execute_regional_arc_intent(
        sess_a,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.fishing_dock"},
        expected_revision=5,
    )
    v_a = project(sess_a)
    assert v_a.revision == 6
    assert v_a.regional_arcs.borders.location_id == "loc.bmb1.fishing_dock"

    # Session B is still at rev 5: projection and saved_region MUST stay coherently bound to rev 5!
    v_b = project(sess_b)
    assert v_b.revision == 5
    assert v_b.regional_arcs.active_arc == "borders"
    assert v_b.regional_arcs.borders is not None
    assert v_b.regional_arcs.borders.location_id == "loc.bmb1.signal_tower"
    reg_b = sess_b.saved_region()
    assert reg_b is not None and reg_b.revision == 5
    assert reg_b.borders is not None and reg_b.borders.state.location == "loc.bmb1.signal_tower"

    # Stale Session B attempting a write fails cleanly with CampaignConflict (not RecordUnavailable).
    with pytest.raises(CampaignConflict):
        execute_regional_arc_intent(
            sess_b,
            arc="borders",
            method="move_local",
            params={"destination": "loc.bmb1.fishing_dock"},
            expected_revision=5,
        )

    # 2. Same check on a migrated v2 non-regional -> regional transition across two sessions!
    v2_dir = tmp_path / "v2_two_sessions"
    s1, _ = _make_l5_campaign(v2_dir, seed=651)
    s2 = _resume_fresh(v2_dir, s1.instance_id)
    assert s1.state.revision == 0 and s2.state.revision == 0
    execute_regional_arc_intent(
        s1, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=0
    )
    assert project(s1).revision == 1 and project(s1).regional_arcs.active_arc == "borders"
    # s2 at rev 0 MUST NOT see rev 1's newly-entered Borders arc!
    v_s2 = project(s2)
    assert v_s2.revision == 0
    assert v_s2.regional_arcs.active_arc == "none"
    assert v_s2.regional_arcs.borders is None
    assert s2.saved_region() is None

    # 3. Staged pre-commit projection stays independent of later durable commits.
    staged_work = deepcopy(sess_a._work)
    staged_work.state.revision = 7
    staged_rec = sess_a.saved_record().model_copy(update={"revision": 7})
    staged_reg = sess_a.saved_region().with_revision(7)
    # Advance durable store independently to rev 7 via a third session!
    sess_c = _resume_fresh(legacy_dir, cid)
    execute_regional_arc_intent(
        sess_c,
        arc="borders",
        method="move_local",
        params={"destination": "loc.bmb1.signal_tower"},
        expected_revision=6,
    )
    assert CampaignStore(legacy_dir).get_region(cid).borders.state.location == "loc.bmb1.signal_tower"
    # Staged probe still projects its own staged fishing_dock snapshot at rev 7!
    staged_view = project_staged_view(
        sess_a,
        staged_work=staged_work,
        staged_record=staged_rec,
        staged_region=staged_reg,
    )
    assert staged_view.revision == 7
    assert staged_view.regional_arcs.borders.location_id == "loc.bmb1.fishing_dock"

    # 4. Stale ASGI tab with no revision-bound cached snapshot gets proper HTTP 409 conflict (never mixed revisions or corruption)!
    set_store(JsonStore(legacy_dir))
    try:
        mw = SessionMiddleware(_SyncCampaignASGIApp())
        tab = _SyncTab(mw)
        r_res = tab.post(f"/campaigns/{cid}/resume", {})
        assert r_res.status_code == 200 and r_res.json()["revision"] == 7
        # Advance durable store behind tab's back to rev 8.
        sess_d = _resume_fresh(legacy_dir, cid)
        execute_regional_arc_intent(
            sess_d,
            arc="borders",
            method="move_local",
            params={"destination": "loc.bmb1.fishing_dock"},
            expected_revision=7,
        )
        # Tab's live GET /campaigns/active returns coherent rev 7 (signal_tower, NOT rev 8's fishing_dock!).
        stale_get = tab.request("GET", "/campaigns/active")
        assert stale_get.status_code == 200, stale_get.text
        assert stale_get.json()["revision"] == 7
        assert stale_get.json()["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.signal_tower"
        # Tab attempting an intent at stale rev 7 gets HTTP 409!
        stale_post = tab.post(
            f"/campaigns/{cid}/intent",
            {
                "revision": 7,
                "intent": {"type": "regional_arc", "arc": "borders", "method": "move_local", "params": {"destination": "loc.bmb1.fishing_dock"}},
            },
        )
        assert stale_post.status_code == 409, stale_post.text

        # If a stale session has no revision-bound snapshot cache, GET /campaigns/active returns 409 (never mixes rev 7 + rev 8)!
        active_sess = tab.runtime().campaign_session
        assert active_sess is not None
        if hasattr(active_sess, "_region_snapshot_revision"):
            delattr(active_sess, "_region_snapshot_revision")
        if hasattr(active_sess, "_region_snapshot"):
            delattr(active_sess, "_region_snapshot")
        conflict_get = tab.request("GET", "/campaigns/active")
        assert conflict_get.status_code == 409, conflict_get.text
    finally:
        set_store(None)


# ---------------------------------------------------------------------------
# 10. Recheck Finding 1: active-arc invariants on ordinary store updates (v1 & v2)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("db_version", [1, 2])
@pytest.mark.parametrize("op", ["put", "migrate"])
def test_recheck1_ordinary_store_put_and_migrate_enforce_active_arc_invariants_across_v1_and_v2(
    tmp_path: Path,
    db_version: int,
    op: str,
):
    """Ordinary store.put and store.migrate enforce active-arc invariants uniformly on v1 and migrated v2, and every written quiet named save branches."""
    from adventure.campaign_state import PackagePin, join_migration
    from adventure.campaign_store import migrate_legacy_arc_sidecar
    from storage_records import RecordUnavailable
    import campaign_manual_saves as manual

    work = tmp_path / f"v{db_version}_{op}"
    cid, campaigns_path, arcs_path = _copy_regional_borders_fixture(work)
    if db_version == 2:
        assert migrate_legacy_arc_sidecar(work, cid).status == "imported"

    store = CampaignStore(work)
    orig_rec, orig_reg = store.get_with_region(cid)
    orig_rng = orig_rec.snapshot.rng.as_tuple()
    campaigns_sha = _sha256(campaigns_path)
    arcs_sha = _sha256(arcs_path)

    def _candidate(drift_kind: str):
        cand = orig_rec.model_copy(deep=True)
        cand.revision = cand.snapshot.state.revision = 6
        if op == "migrate":
            cand.packages.append(PackagePin(id="blackmarsh_future_district", version=1, fingerprint="f" * 64))
            cand.migrations.append(join_migration("blackmarsh_future_district", 1))
        st = cand.snapshot.state
        if drift_kind == "clock":
            st.elapsed_rounds += 10
        elif drift_kind == "location":
            st.location = "loc.bm.temple"
            st.visited_locations.add("loc.bm.temple")
        elif drift_kind == "gold":
            st.party.currency_gp += 25
        elif drift_kind == "mode":
            st.mode = "defeated"
        elif drift_kind == "interrupted_combat":
            cand.snapshot = orig_rec.snapshot.model_copy(deep=True)
            cand.precombat = orig_rec.snapshot.model_copy(deep=True)
            cand.interrupted_combat = True
        elif drift_kind == "k1":
            first_fid = next(iter(st.k1_factions.standings))
            st.k1_factions.standings[first_fid].reputation += 5
        elif drift_kind == "k3":
            first_clk = next(iter(st.k3_travel.clocks))
            st.k3_travel.clocks[first_clk].elapsed_rounds += 10
        return cand

    for drift_kind in ("clock", "location", "gold", "mode", "interrupted_combat", "k1", "k3"):
        cand = _candidate(drift_kind)
        with pytest.raises(CampaignConflict):
            getattr(store, op)(cand, expected_revision=5)
        assert _sha256(campaigns_path) == campaigns_sha, f"{drift_kind} mutated campaigns.sqlite3"
        assert _sha256(arcs_path) == arcs_sha, f"{drift_kind} mutated campaign_arcs.sqlite3"
        check_rec, check_reg = CampaignStore(work).get_with_region(cid)
        assert check_rec.revision == 5
        assert check_rec.snapshot.rng.as_tuple() == orig_rng
        assert check_reg == orig_reg

    # Valid zero-clock put / valid district migration succeeds cleanly and yields a loadable named save!
    valid_cand = _candidate("none")
    getattr(store, op)(valid_cand, expected_revision=5)
    assert _sha256(arcs_path) == arcs_sha
    rec6, reg6 = CampaignStore(work).get_with_region(cid)
    assert rec6.revision == 6
    assert reg6 is not None and reg6.revision == 6
    assert reg6.active_arc == "borders"
    assert reg6.borders is not None and reg6.borders.state.location == "loc.bmb1.signal_tower"

    if op == "put":
        resumed = _resume_fresh(work, cid)
        saved = manual.write(resumed, manual.SaveRequest(name="Consistent Put Save", revision=6), work)
        branched, view = manual.load_branch(saved.id, work, CampaignStore(work), campaign_api.dispatch)
        assert view.revision == 6
        assert view.regional_arcs.active_arc == "borders"
        assert view.regional_arcs.borders is not None
        assert view.regional_arcs.borders.location_id == "loc.bmb1.signal_tower"
        assert branched.saved_region() is not None and branched.saved_region().revision == 6

        # Even if a caller mutates an in-memory session out of sync with its active region,
        # manual.write refuses to persist an unloadable quiet named save.
        before_bad_saves = len(manual.ManualStore(work).summaries())
        resumed._work.state.elapsed_rounds += 10
        resumed._record.snapshot.state.elapsed_rounds += 10
        with pytest.raises(RecordUnavailable):
            manual.write(resumed, manual.SaveRequest(name="Drifted Quiet Save", revision=6), work)
        assert len(manual.ManualStore(work).summaries()) == before_bad_saves

    # Parked arc allows ordinary travel (clock + location advance) AND rejects clock rewind behind parked arc.
    parked_dir = tmp_path / f"parked_v{db_version}_{op}"
    p_cid, _, p_arcs = _copy_regional_borders_fixture(parked_dir)
    if db_version == 2:
        p_sess = _resume_fresh(parked_dir, p_cid)
        execute_regional_arc_intent(p_sess, arc="hub", method="return_to_castle", params={}, expected_revision=5)
        p_rev = 6
    else:
        with sqlite3.connect(p_arcs) as adb:
            raw_arc = json.loads(adb.execute("SELECT payload FROM arc_states WHERE owner_id=?", (p_cid,)).fetchone()[0])
            raw_arc["active_arc"] = "none"
            adb.execute("UPDATE arc_states SET payload=? WHERE owner_id=?", (json.dumps(raw_arc), p_cid))
            adb.commit()
        p_rev = 5

    p_store = CampaignStore(parked_dir)
    p_rec = p_store.get(p_cid)
    rewound = p_rec.model_copy(deep=True)
    rewound.revision = rewound.snapshot.state.revision = p_rev + 1
    rewound.snapshot.state.elapsed_rounds = 100  # Behind parked Borders elapsed_rounds (1240)!
    with pytest.raises(CampaignConflict):
        p_store.put(rewound, expected_revision=p_rev)

    parked_ok = p_rec.model_copy(deep=True)
    parked_ok.revision = parked_ok.snapshot.state.revision = p_rev + 1
    parked_ok.snapshot.state.elapsed_rounds += 10
    parked_ok.snapshot.state.location = "loc.bm.temple"
    parked_ok.snapshot.state.visited_locations.add("loc.bm.temple")
    p_store.put(parked_ok, expected_revision=p_rev)
    p_resumed = _resume_fresh(parked_dir, p_cid)
    p_save = manual.write(p_resumed, manual.SaveRequest(name="Parked Travel Save", revision=p_rev + 1), parked_dir)
    _, p_view = manual.load_branch(p_save.id, parked_dir, CampaignStore(parked_dir), campaign_api.dispatch)
    assert p_view.view.location == "loc.bm.temple"
    assert p_view.regional_arcs.active_arc == "none"
    assert p_view.regional_arcs.borders is not None and p_view.regional_arcs.borders.location_id == "loc.bmb1.signal_tower"


# ---------------------------------------------------------------------------
# 11. Recheck-2 Blockers 1 & 2: quiet save live/RNG drift & parked clock rewind
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("target_kind", ["v1_borders", "v2_borders", "non_regional"])
def test_recheck2_blocker1_quiet_named_save_rejects_live_record_combined_and_rng_drift(
    tmp_path: Path,
    target_kind: str,
):
    """Blocker 1: quiet manual.write rejects live-only, record-only, combined, and RNG-only drift before persisting."""
    from adventure.campaign_store import migrate_legacy_arc_sidecar
    from storage_records import RecordUnavailable
    import campaign_manual_saves as manual

    work = tmp_path / f"quiet_{target_kind}"
    if target_kind == "non_regional":
        bundle = FIXTURES_ROOT / "exploration"
        work.mkdir(parents=True, exist_ok=True)
        for fname in ("campaigns.sqlite3", "campaign_manual_saves.sqlite3"):
            shutil.copy2(bundle / fname, work / fname)
        cid = MANIFEST["fixtures"]["exploration"]["ids"]["campaign_id"]
        expected_rev = 5
    else:
        cid, _, _ = _copy_regional_borders_fixture(work)
        if target_kind == "v2_borders":
            assert migrate_legacy_arc_sidecar(work, cid).status == "imported"
        expected_rev = 5

    def _dir_hashes(root: Path) -> dict[str, tuple[int, str]]:
        return {p.name: (p.stat().st_size, _sha256(p)) for p in root.iterdir() if p.is_file()}

    for drift_mode in ("live_only", "record_only", "combined", "rng_only"):
        sess = _resume_fresh(work, cid)
        orig_rec = CampaignStore(work).get(cid)
        orig_rng = orig_rec.snapshot.rng.as_tuple()
        before_hashes = _dir_hashes(work)
        before_saves = [row.id for row in manual.ManualStore(work).summaries()]

        if drift_mode in ("live_only", "combined"):
            sess._work.state.elapsed_rounds += 10
        if drift_mode in ("record_only", "combined"):
            sess._record.snapshot.state.elapsed_rounds += 10
        if drift_mode == "rng_only":
            sess._work.rng.random()

        with pytest.raises(RecordUnavailable):
            manual.write(sess, manual.SaveRequest(name=f"Drifted {drift_mode}", revision=expected_rev), work)

        assert _dir_hashes(work) == before_hashes, f"{target_kind}/{drift_mode} mutated files on disk"
        after_rec = CampaignStore(work).get(cid)
        assert after_rec.revision == expected_rev
        assert after_rec.snapshot.rng.as_tuple() == orig_rng
        assert [row.id for row in manual.ManualStore(work).summaries()] == before_saves

    # Every accepted quiet named save MUST branch cleanly with matching revision, RNG, and region.
    clean_sess = _resume_fresh(work, cid)
    clean_rng = clean_sess.rng_state()
    saved = manual.write(clean_sess, manual.SaveRequest(name="Verified Clean Quiet Save", revision=expected_rev), work)
    branched, view = manual.load_branch(saved.id, work, CampaignStore(work), campaign_api.dispatch)
    assert view.revision == expected_rev
    assert branched.rng_state() == clean_rng
    if target_kind != "non_regional":
        assert view.regional_arcs.active_arc == "borders"
        assert view.regional_arcs.borders is not None
        assert view.regional_arcs.borders.location_id == "loc.bmb1.signal_tower"


@pytest.mark.parametrize("db_version", [1, 2])
@pytest.mark.parametrize("op", ["put", "migrate"])
def test_recheck2_blocker2_parked_campaign_rejects_partial_and_full_clock_rewinds_across_put_and_migrate(
    tmp_path: Path,
    db_version: int,
    op: str,
):
    """Blocker 2: parked regional campaigns reject both partial (above parked) and full (below parked) clock rewinds on v1/v2 put and migrate."""
    from adventure.campaign_state import PackagePin, join_migration
    from adventure.campaign_store import DB_VERSION_V1, export_campaigns_to_legacy_v1
    import campaign_manual_saves as manual

    # 1. Real gameplay sequence: Borders rev 5 (1240) -> return_to_castle rev 6 -> travel Harbor to Temple rev 7 (1250).
    base_dir = tmp_path / f"base_v{db_version}_{op}"
    cid, _, _ = _copy_regional_borders_fixture(base_dir)
    sess = _resume_fresh(base_dir, cid)
    execute_regional_arc_intent(sess, arc="hub", method="return_to_castle", params={}, expected_revision=5)
    sess.travel("route.bm.harbor_temple", expected_revision=6)
    rec7, reg7 = CampaignStore(base_dir).get_with_region(cid)
    assert rec7.revision == 7
    assert rec7.snapshot.state.location == "loc.bm.temple"
    assert rec7.snapshot.state.elapsed_rounds == 1250
    assert reg7 is not None and reg7.active_arc == "none"
    assert reg7.borders is not None and reg7.borders.state.elapsed_rounds == 1240

    work = tmp_path / f"work_v{db_version}_{op}"
    if db_version == 1:
        export_campaigns_to_legacy_v1(base_dir, work)
        with sqlite3.connect(work / "campaigns.sqlite3") as db:
            assert db.execute("PRAGMA user_version").fetchone()[0] == DB_VERSION_V1
    else:
        shutil.copytree(base_dir, work)

    def _dir_hashes(root: Path) -> dict[str, tuple[int, str]]:
        return {p.name: (p.stat().st_size, _sha256(p)) for p in root.iterdir() if p.is_file()}

    store = CampaignStore(work)
    orig_rec = store.get(cid)
    orig_rng = orig_rec.snapshot.rng.as_tuple()
    before_hashes = _dir_hashes(work)

    def _build_candidate(source_rec, *, elapsed_rounds: int, location: str | None = None):
        cand = source_rec.model_copy(deep=True)
        cand.revision = cand.snapshot.state.revision = source_rec.revision + 1
        if op == "migrate":
            tag = f"blackmarsh_future_district_{cand.revision}"
            cand.packages.append(PackagePin(id=tag, version=1, fingerprint="f" * 64))
            cand.migrations.append(join_migration(tag, 1))
        cand.snapshot.state.elapsed_rounds = elapsed_rounds
        if location is not None:
            cand.snapshot.state.location = location
            cand.snapshot.state.visited_locations.add(location)
        return cand

    # 2. Partial rewind STILL ABOVE parked Borders (1250 -> 1249, parked=1240) AND rewind BELOW parked (1250 -> 1239) both fail closed.
    for rewound_rounds in (1249, 1239):
        cand_bad = _build_candidate(orig_rec, elapsed_rounds=rewound_rounds)
        with pytest.raises(CampaignConflict):
            getattr(store, op)(cand_bad, expected_revision=7)
        assert _dir_hashes(work) == before_hashes, f"v{db_version}/{op}/{rewound_rounds} mutated files"
        check_rec = CampaignStore(work).get(cid)
        assert check_rec.revision == 7
        assert check_rec.snapshot.state.elapsed_rounds == 1250
        assert check_rec.snapshot.rng.as_tuple() == orig_rng

    # 3. Valid zero-clock update (1250 -> 1250) and genuine forward travel (1250 -> 1260) both succeed cleanly.
    cand_zero = _build_candidate(orig_rec, elapsed_rounds=1250)
    getattr(store, op)(cand_zero, expected_revision=7)
    rec8, reg8 = CampaignStore(work).get_with_region(cid)
    assert rec8.revision == 8 and rec8.snapshot.state.elapsed_rounds == 1250
    assert reg8 is not None and reg8.revision == 8 and reg8.active_arc == "none"

    cand_fwd = _build_candidate(rec8, elapsed_rounds=1260, location="loc.bm.harbor")
    getattr(store, op)(cand_fwd, expected_revision=8)
    rec9, reg9 = CampaignStore(work).get_with_region(cid)
    assert rec9.revision == 9 and rec9.snapshot.state.elapsed_rounds == 1260
    assert reg9 is not None and reg9.revision == 9 and reg9.active_arc == "none"

    if op == "put":
        resumed = _resume_fresh(work, cid)
        saved = manual.write(resumed, manual.SaveRequest(name="Parked Forward Save", revision=9), work)
        _, branched_view = manual.load_branch(saved.id, work, CampaignStore(work), campaign_api.dispatch)
        assert branched_view.revision == 9
        assert branched_view.view.elapsed_rounds == 1260
        assert branched_view.regional_arcs.active_arc == "none"

        # 4. Exact precombat defeat restoration (defeated at 1263 with precombat at 1260) is permitted,
        #    while a forged defeat restore (1259 != precombat 1260) is rejected with CampaignConflict.
        defeated = rec9.model_copy(deep=True)
        defeated.revision = defeated.snapshot.state.revision = 10
        defeated.precombat = rec9.snapshot.model_copy(deep=True)
        defeated.snapshot.state.mode = "defeated"
        defeated.snapshot.state.elapsed_rounds = 1263
        store.put(defeated, expected_revision=9)

        forged_restore = rec9.model_copy(deep=True)
        forged_restore.revision = forged_restore.snapshot.state.revision = 11
        forged_restore.precombat = None
        forged_restore.snapshot.state.elapsed_rounds = 1259
        with pytest.raises(CampaignConflict):
            store.put(forged_restore, expected_revision=10)

        valid_restore = rec9.model_copy(deep=True)
        valid_restore.revision = valid_restore.snapshot.state.revision = 11
        valid_restore.precombat = None
        store.put(valid_restore, expected_revision=10)
        rec11, reg11 = CampaignStore(work).get_with_region(cid)
        assert rec11.revision == 11 and rec11.snapshot.state.mode == "explore"
        assert rec11.snapshot.state.elapsed_rounds == 1260
        assert reg11 is not None and reg11.revision == 11
