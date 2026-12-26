"""R6 Task P5: Borders progression preservation, safe launcher options, and idempotent advancement.

Verifies `docs/restructuring/tasks.yaml` (`P5`), `docs/restructuring/PLAN.md`, and
`docs/restructuring/save-compatibility.md` Section 5 (`P5`):
- Explicit first entry to either Borders Slice 1 or Borders Slice 2 works cleanly.
- Re-entering Slice 1 resumes the existing Slice 1 snapshot without resetting.
- Upgrading Slice 1 -> Slice 2 preserves all Slice 1 progress (quests, discoveries/flags/caches,
  clocks, signals, inventory, K1 faction standings/knowledge/witness reports, salvage, and
  one-time claimed rewards) plus campaign-wide K1/K3 state.
- Repeating `enter_borders(slice="slice2")` or `advance_borders_slice2` is strictly idempotent.
- Requesting `enter_borders(slice="slice1")` when a Slice 2 snapshot already exists NEVER
  overwrites or downgrades; it prefers and resumes the existing progressed Slice 2 snapshot
  with a clear informational message.
- Invalid slices, destructive reset/downgrade parameters, and non-gameplay Borders methods
  (such as `__init__`, `from_snapshot_json`, `from_slice1_snapshot`) are rejected cleanly on
  the backend without mutating live or durable state.
- Safe launcher options (`available_arcs` and `hub_hooks`) reflect Slice 2 resume cleanly once
  Slice 2 has been entered, omitting the unsafe Slice 1 fresh-start card while preserving
  REST wire schema compatibility.
- Full preservation across `PlayerCampaignSession.resume` restarts and named manual-save
  branches (`campaign_manual_saves.write` + `load_branch`).

All tests run on disposable `tmp_path` roots and never touch real saves or S1 fixtures.
Existing SRD 5.2 consumers are exercised unchanged; see repository `NOTICE`.
"""
from __future__ import annotations

from pathlib import Path
import random
from typing import Any

from fastapi.testclient import TestClient
import pytest

from adventure import district_state as d
from adventure.borders_operations import (
    BordersSlice1Session,
    BordersSlice2Session,
    resolve_borders_slice_entry,
)
from adventure.campaign_state import RandomState
from adventure.campaign_store import CampaignStore
from adventure.k1_factions import is_factual_gate_satisfied, is_rumor_refuted
import campaign_api
import campaign_api_models as m
from campaign_arcs import (
    execute_regional_arc_intent,
    project_regional_arcs,
    read_authoritative_region,
)
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project
from models import CharacterDraft
from persist import JsonStore, set_store
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from test_campaign_api import current
from test_session_runtime import Tab


def _make_l5_campaign(root: Path, *, seed: int = 505) -> tuple[PlayerCampaignSession, CampaignStore]:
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
        party_name="P5 Borders Vanguard",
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


def _step_arc(session: PlayerCampaignSession, arc: str, method: str, params: dict[str, Any] | None = None) -> None:
    req = m.IntentRequest(
        revision=session.state.revision,
        intent=m.RegionalArcIntent(type="regional_arc", arc=arc, method=method, params=params or {}),
    )
    manual.record_event(session, req, campaign_api.dispatch)


def _send_arc(session: PlayerCampaignSession, arc: str, method: str, params: dict[str, Any] | None = None):
    _step_arc(session, arc, method, params)
    return project(session)


def _capture_borders_state(session: PlayerCampaignSession) -> dict[str, Any]:
    region = read_authoritative_region(session)
    assert region is not None and region.borders is not None
    bstate = region.borders.state
    sigrun_clock = bstate.k3_travel.clocks["clock.bm.0107.sigrun_march"]
    sigrun_force = bstate.k3_travel.large_forces["force.bm.0107.sigrun"]
    return {
        "slice": region.borders.slice,
        "location": bstate.location,
        "elapsed_rounds": bstate.elapsed_rounds,
        "party_xp": bstate.party_xp,
        "party_gp": bstate.party_gp,
        "inventory": list(bstate.inventory),
        "claimed_rewards": dict(sorted(bstate.claimed_rewards.items())),
        "salvage_pool": {k: list(v) for k, v in sorted(bstate.salvage_pool.items())},
        "encounters": dict(sorted(bstate.encounters.items())),
        "sigrun_clock": (
            sigrun_clock.status,
            sigrun_clock.elapsed_rounds,
            sigrun_clock.stage,
            list(sigrun_clock.stages_fired),
        ),
        "sigrun_force": (
            list(sigrun_force.completed_stages),
            sigrun_force.morale_disruption,
            sigrun_force.resolved,
            sigrun_force.outcome,
        ),
        "k1_knowledge": {
            kid: entry.status
            for kid, entry in sorted(bstate.k1_factions.knowledge.items())
            if entry.status != "unheard"
        },
        "k1_standings": {
            fid: (row.reputation, row.tier)
            for fid, row in sorted(bstate.k1_factions.standings.items())
        },
        "k1_reports": sorted(bstate.k1_factions.witness_reports.keys()),
        "sigrun_dispatch_accepted": getattr(bstate, "sigrun_dispatch_accepted", None),
        "keep_plaque_inspected": getattr(bstate, "keep_plaque_inspected", None),
        "jorvik_intel_verified": getattr(bstate, "jorvik_intel_verified", None),
        "ooze_bounty_settled": getattr(bstate, "ooze_bounty_settled", None),
        "sigrun_bounty_settled": getattr(bstate, "sigrun_bounty_settled", None),
        "slice1_quests": dict(sorted(getattr(bstate, "slice1_quests", {}).items())),
        "slice1_flags": dict(sorted(getattr(bstate, "slice1_flags", {}).items())),
        "slice1_cache_revealed": dict(sorted(getattr(bstate, "slice1_cache_revealed", {}).items())),
    }


def _capture_campaign_guard(root: Path, session: PlayerCampaignSession) -> dict[str, Any]:
    rec, region = CampaignStore(root).get_with_region(session.instance_id)
    return {
        "live_revision": session.state.revision,
        "disk_revision": rec.revision,
        "elapsed_rounds": session.state.elapsed_rounds,
        "live_rng": RandomState.capture(session.rng_state()).model_dump(mode="json"),
        "disk_rng": rec.snapshot.rng.model_dump(mode="json"),
        "region": region.canonical_dump() if region is not None else None,
    }


@pytest.fixture
def isolated_client(tmp_path: Path):
    import main

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(main.app) as client:
            yield client, tmp_path
    finally:
        set_store(None)


def _send_regional_http(
    tab: Tab,
    arc: str,
    method: str,
    params: dict[str, Any] | None = None,
    *,
    expected_status: int | None = 200,
):
    state = current(tab)
    response = tab.post(
        f"/campaigns/{state['id']}/intent",
        {
            "revision": state["revision"],
            "intent": {
                "type": "regional_arc",
                "arc": arc,
                "method": method,
                "params": params or {},
            },
        },
    )
    if expected_status is not None:
        assert response.status_code == expected_status, response.text
    return response


# ---------------------------------------------------------------------------
# 1. Pure borders_operations unit tests: lossless promotion & fail-closed entry
# ---------------------------------------------------------------------------


def test_resolve_borders_slice_entry_first_entry_both_slices_and_fail_closed_validation():
    s1, eff1, out1 = resolve_borders_slice_entry(
        current_slice=None,
        current_snapshot_json=None,
        requested_slice="slice1",
        party_gp=120,
        party_size=4,
    )
    assert isinstance(s1, BordersSlice1Session)
    assert eff1 == "slice1" and out1 == "created_slice1"
    assert s1.state.location == "loc.bm.harbor"
    assert s1.state.party_gp == 120

    s2, eff2, out2 = resolve_borders_slice_entry(
        current_slice=None,
        current_snapshot_json=None,
        requested_slice="slice2",
        party_gp=250,
        party_size=4,
    )
    assert isinstance(s2, BordersSlice2Session)
    assert eff2 == "slice2" and out2 == "created_slice2"
    assert s2.state.location == "loc.bmb1.blackoak_gate"
    assert s2.state.party_gp == 250

    # Unknown or non-string requested slices fail closed.
    for bad in ("slice3", "slice0", "", "SLICE1", 1, True, None):
        with pytest.raises(ValueError, match="invalid_borders_slice"):
            resolve_borders_slice_entry(
                current_slice=None,
                current_snapshot_json=None,
                requested_slice=bad,  # type: ignore[arg-type]
            )

    # Inconsistent stored (slice, snapshot) pairs fail closed instead of silently resetting.
    with pytest.raises(ValueError, match="invalid_stored_borders_slice"):
        resolve_borders_slice_entry(
            current_slice=None,
            current_snapshot_json=s2.dump_snapshot_json(),
            requested_slice="slice1",
        )
    with pytest.raises(ValueError, match="missing_stored_borders_snapshot"):
        resolve_borders_slice_entry(
            current_slice="slice2",
            current_snapshot_json=None,
            requested_slice="slice2",
        )
    with pytest.raises(ValueError, match="invalid_stored_borders_slice"):
        resolve_borders_slice_entry(
            current_slice="slice9",
            current_snapshot_json=s2.dump_snapshot_json(),
            requested_slice="slice2",
        )


def test_slice1_to_slice2_promotion_is_lossless_and_idempotent_across_repeat_calls():
    s1 = BordersSlice1Session(party_gp=200, seed=7)
    # 0912 Signal Watch (clocks, signals, salvage, one-time rewards, K1 facts)
    s1.travel_regional("leg.bm.0913_to_0912")
    s1.accept_signal_watch()
    s1.move_local("loc.bmb1.signal_tower")
    s1.light_south_signal_tower(wait_for_relay=True)
    s1.resolve_shore_scouts(method="combat")
    s1.move_local("loc.bmb1.fishing_dock")
    s1.settle_signal_watch()
    s1.travel_regional("leg.bm.0913_to_0912", reverse=True)

    # 1113 Inuacus Keep (flags, Rumor 10 refutation, witness report, one-time reward)
    s1.hear_causari_rumor10()
    s1.travel_regional("leg.bm.0913_to_1113")
    s1.inspect_inuacus_muster()
    s1.move_local("loc.bmb1.inuacus_hall")
    s1.question_sir_causari()
    s1.move_local("loc.bmb1.inuacus_gate")
    s1.travel_regional("leg.bm.0913_to_1113", reverse=True)
    s1.file_causari_witness_report(stance="truthful")

    # 0407 Doran inventory + 0702 Troll Caravan cache & ledger discovery
    s1.travel_regional("leg.bm.0913_to_0407")
    s1.move_local("loc.bmb1.blackoak_stores")
    s1.buy_from_doran("offer.oil_flask")
    s1.move_local("loc.bmb1.blackoak_gate")
    s1.move_local("loc.bmb1.blackoak_hall")
    s1.accept_caravan_commission()
    s1.move_local("loc.bmb1.blackoak_gate")
    s1.travel_regional("leg.bm.0407_to_0702", scouting_succeeded=True)
    s1.move_local("loc.bmb1.caravan_wagons")
    s1.resolve_troll_pack_with_srd_check("encounter.bmb1.troll_wagon_pack", used_fire_or_acid=True)
    s1.collect_muncaester_ledger()
    assert s1.inspect_caravan_cache(best_perception_total=16) is not None

    snap1 = s1.dump_snapshot_json()

    # Re-entering Slice 1 resumes without resetting.
    resumed_s1, eff_r1, out_r1 = resolve_borders_slice_entry(
        current_slice="slice1",
        current_snapshot_json=snap1,
        requested_slice="slice1",
    )
    assert eff_r1 == "slice1" and out_r1 == "resumed_slice1"
    assert resumed_s1.dump_snapshot_json() == snap1

    # Promoting Slice 1 -> Slice 2 preserves every Slice 1 discovery, quest, clock, inventory, K1, salvage & reward!
    promoted_s2, eff_p, out_p = resolve_borders_slice_entry(
        current_slice="slice1",
        current_snapshot_json=snap1,
        requested_slice="slice2",
    )
    assert isinstance(promoted_s2, BordersSlice2Session)
    assert eff_p == "slice2" and out_p == "promoted_slice1_to_slice2"
    assert promoted_s2.state.party_xp == s1.state.party_xp
    assert promoted_s2.state.party_gp == s1.state.party_gp
    assert promoted_s2.state.elapsed_rounds == s1.state.elapsed_rounds
    assert promoted_s2.state.inventory == s1.state.inventory
    assert "oil_flask" in promoted_s2.state.inventory
    assert "item.bmb1.muncaester_ledger" in promoted_s2.state.inventory
    assert promoted_s2.state.claimed_rewards == s1.state.claimed_rewards
    assert set(promoted_s2.state.claimed_rewards) >= {
        "reward.bmb1.shore_scouts",
        "reward.bmb1.signal_settlement",
        "reward.bmb1.causari_inquiry",
        "reward.bmb1.troll_wagon_pack",
    }
    assert promoted_s2.state.salvage_pool == s1.state.salvage_pool
    assert "encounter.bmb1.shore_scouts" in promoted_s2.state.salvage_pool
    assert promoted_s2.state.slice1_quests == s1.state.quests
    assert promoted_s2.state.slice1_flags == s1.state.flags
    assert promoted_s2.state.slice1_cache_attempted == s1.state.cache_attempted
    assert promoted_s2.state.slice1_cache_revealed == s1.state.cache_revealed
    assert promoted_s2.state.slice1_cache_collected == s1.state.cache_collected
    assert is_rumor_refuted(promoted_s2.state.k1_factions, "rumor.bm.10")
    assert is_factual_gate_satisfied(promoted_s2.state.k1_factions, "fact.bm.0912.signal_chain_verified")
    assert is_factual_gate_satisfied(promoted_s2.state.k1_factions, "fact.bm.0702.muncaester_ledger")
    assert "report.bmb1.causari_rumor10" in promoted_s2.state.k1_factions.witness_reports
    assert promoted_s2.state.k3_travel.clocks["clock.bm.0912.raider_watch"].status == "resolved"
    assert promoted_s2.state.k3_travel.signals["signal.bm.0912.south_tower"].status == "relayed"

    # Progress Slice 2, then verify repeat Slice 2 and Slice 1 requests are strictly lossless & idempotent!
    promoted_s2.move_local("loc.bmb1.blackoak_hall")
    promoted_s2.accept_sigrun_dispatch()
    snap2 = promoted_s2.dump_snapshot_json()

    again_s2, eff_a2, out_a2 = resolve_borders_slice_entry(
        current_slice="slice2",
        current_snapshot_json=snap2,
        requested_slice="slice2",
    )
    assert eff_a2 == "slice2" and out_a2 == "resumed_slice2"
    assert again_s2.dump_snapshot_json() == snap2

    kept_s2, eff_k2, out_k2 = resolve_borders_slice_entry(
        current_slice="slice2",
        current_snapshot_json=snap2,
        requested_slice="slice1",
    )
    assert eff_k2 == "slice2" and out_k2 == "preserved_slice2_over_slice1"
    assert kept_s2.dump_snapshot_json() == snap2

    # Slice 2 travel guard refuses stranding the party on Slice-1-only destinations.
    s2_harbor = BordersSlice2Session(party_gp=150)
    s2_harbor.travel_regional("leg.bm.0913_to_0407", reverse=True)
    assert s2_harbor.state.location == "loc.bm.harbor"
    with pytest.raises(ValueError, match="unsupported_slice2_destination"):
        s2_harbor.travel_regional("leg.bm.0913_to_0912")
    assert s2_harbor.state.location == "loc.bm.harbor"


# ---------------------------------------------------------------------------
# 2. Direct-session campaign regressions (exact P5 sequence + deep progress)
# ---------------------------------------------------------------------------


def test_p5_exact_sequence_slice2_to_slice1_to_slice2_restart_and_manual_save_branch(tmp_path: Path):
    """Exact P5 reproduction sequence verified end-to-end across switch, restart, and named save."""
    session, store = _make_l5_campaign(tmp_path, seed=505)

    v_s2_start = _send_arc(session, "hub", "enter_borders", {"slice": "slice2"})
    assert v_s2_start.regional_arcs is not None
    assert v_s2_start.regional_arcs.active_arc == "borders"
    assert v_s2_start.regional_arcs.borders is not None
    assert v_s2_start.regional_arcs.borders.slice == "slice2"
    assert v_s2_start.regional_arcs.borders.location_id == "loc.bmb1.blackoak_gate"

    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    v_accepted = _send_arc(session, "borders", "accept_sigrun_dispatch")

    expected = _capture_borders_state(session)
    assert expected["slice"] == "slice2"
    assert expected["location"] == "loc.bmb1.blackoak_hall"
    assert expected["sigrun_dispatch_accepted"] is True
    assert expected["sigrun_clock"][0] == "active"
    assert v_accepted.regional_arcs.borders.quests["quest.bmb2.sigrun_march"] == "active"
    assert is_factual_gate_satisfied(session.state.k1_factions, "fact.bm.0107.sigrun_march_spotted")
    assert is_factual_gate_satisfied(session.state.k1_factions, "fact.bm.0407.rangers_multiracial_accord")

    # Request Slice 1 while already in Slice 2: MUST prefer and preserve existing Slice 2 snapshot!
    v_after_s1_req = _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    assert v_after_s1_req.regional_arcs.active_arc == "borders"
    assert v_after_s1_req.regional_arcs.borders.slice == "slice2"
    assert v_after_s1_req.regional_arcs.borders.location_id == "loc.bmb1.blackoak_hall"
    assert v_after_s1_req.regional_arcs.borders.quests["quest.bmb2.sigrun_march"] == "active"
    assert any("Bright Ruins, Brigand March & Jorvik" in msg and "earlier watch" in msg for msg in v_after_s1_req.regional_arcs.borders.messages)
    assert _capture_borders_state(session) == expected

    # Reopen Slice 2 & repeat advance_borders_slice2: strictly idempotent!
    v_reopen = _send_arc(session, "hub", "enter_borders", {"slice": "slice2"})
    assert v_reopen.regional_arcs.borders.slice == "slice2"
    assert v_reopen.regional_arcs.borders.quests["quest.bmb2.sigrun_march"] == "active"
    assert _capture_borders_state(session) == expected

    v_repeat_adv = _send_arc(session, "hub", "advance_borders_slice2")
    assert v_repeat_adv.regional_arcs.borders.slice == "slice2"
    assert _capture_borders_state(session) == expected

    # Verify durable CampaignStore snapshot directly.
    disk_region = CampaignStore(tmp_path).get_region(session.instance_id)
    assert disk_region is not None and disk_region.borders is not None
    assert disk_region.borders.slice == "slice2"
    assert disk_region.borders.state.sigrun_dispatch_accepted is True
    assert disk_region.borders.state.location == "loc.bmb1.blackoak_hall"
    assert disk_region.borders.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "active"

    # Restart from fresh CampaignStore(tmp_path).
    restarted = _resume_fresh(tmp_path, session.instance_id)
    v_restarted = project(restarted)
    assert v_restarted.regional_arcs.active_arc == "borders"
    assert v_restarted.regional_arcs.borders.slice == "slice2"
    assert v_restarted.regional_arcs.borders.location_id == "loc.bmb1.blackoak_hall"
    assert v_restarted.regional_arcs.borders.quests["quest.bmb2.sigrun_march"] == "active"
    assert _capture_borders_state(restarted) == expected

    # Create named manual save and load a fresh branch -> all Slice 2 state stays intact!
    save_summary = manual.write(
        restarted,
        manual.SaveRequest(name="P5 Sigrun Accepted", revision=restarted.state.revision),
        tmp_path,
    )
    branched, v_branch = manual.load_branch(save_summary.id, tmp_path, store, campaign_api.dispatch)
    assert branched.instance_id != restarted.instance_id
    assert branched.party_id != restarted.party_id
    assert v_branch.regional_arcs.active_arc == "borders"
    assert v_branch.regional_arcs.borders.slice == "slice2"
    assert v_branch.regional_arcs.borders.location_id == "loc.bmb1.blackoak_hall"
    assert v_branch.regional_arcs.borders.quests["quest.bmb2.sigrun_march"] == "active"
    assert _capture_borders_state(branched) == expected

    # Even on the loaded branch, requesting Slice 1 preserves Slice 2!
    v_branch_s1 = _send_arc(branched, "hub", "enter_borders", {"slice": "slice1"})
    assert v_branch_s1.regional_arcs.borders.slice == "slice2"
    assert _capture_borders_state(branched) == expected


def test_p5_deep_slice2_progress_stage_clock_inventory_discoveries_and_rewards_preserved(tmp_path: Path):
    """Deep Slice 2 state (dispatch, stage 1, running clock, inventory, discoveries, K1, rewards) survives all transitions."""
    session, store = _make_l5_campaign(tmp_path, seed=507)

    _step_arc(session, "hub", "enter_borders", {"slice": "slice2"})
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _step_arc(session, "borders", "accept_sigrun_dispatch")
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_gate"})

    # 0309 Ruined Wizard's Keep: plaque discovery + Ochre Jelly inventory & one-time rewards
    _step_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0309"})
    _step_arc(session, "borders", "inspect_keep_plaque")
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_alembic_wing"})
    _step_arc(session, "borders", "resolve_ochre_jelly_encounter", {"primary_damage_type": "bludgeoning"})
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_portico"})
    _step_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0309", "reverse": True})

    # 0107 Sigrun's March: Stage 1 vanguard (large-force stage + salvage + running clock with elapsed rounds!)
    _step_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0107"})
    _step_arc(session, "borders", "resolve_sigrun_stage1_vanguard")

    expected = _capture_borders_state(session)
    assert expected["slice"] == "slice2"
    assert expected["location"] == "loc.bmb2.march_ridge"
    assert expected["sigrun_dispatch_accepted"] is True
    assert expected["keep_plaque_inspected"] is True
    assert expected["sigrun_clock"][0] == "active"
    assert expected["sigrun_clock"][1] > 0  # running clock accumulated real travel rounds
    assert expected["sigrun_force"][0] == ["stage.0107.vanguard_outriders"]
    assert expected["sigrun_force"][1] > 0
    assert {"item.bmb2.scroll_mending", "item.bmb2.acid_vial_1", "item.bmb2.acid_vial_2"} <= set(expected["inventory"])
    assert set(expected["claimed_rewards"]) == {
        "reward.bmb2.keep_plaque",
        "reward.bmb2.ochre_jellies",
        "reward.bmb2.sigrun_stage1",
    }
    assert "encounter.bm.0107.vanguard" in expected["salvage_pool"]
    assert expected["k1_knowledge"]["fact.bm.0107.sigrun_march_spotted"] in {"verified_true", "witnessed"}
    assert expected["k1_knowledge"]["fact.bm.0309.bright_empire_containment"] in {"verified_true", "witnessed"}
    assert expected["k1_knowledge"]["fact.bm.0309.ooze_spillover"] in {"verified_true", "witnessed"}

    # Exercise every re-entry & switch path: hub return, Slice 1 request, Slice 2 reopen,
    # repeated hub/borders advancement, default-slice enter_borders({}).
    _send_arc(session, "hub", "return_to_castle")
    v_s1 = _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    assert v_s1.regional_arcs.borders.slice == "slice2"
    assert any("Bright Ruins, Brigand March & Jorvik" in msg for msg in v_s1.regional_arcs.borders.messages)
    assert _capture_borders_state(session) == expected

    _send_arc(session, "hub", "enter_borders", {"slice": "slice2"})
    assert _capture_borders_state(session) == expected

    _send_arc(session, "hub", "advance_borders_slice2")
    assert _capture_borders_state(session) == expected

    _send_arc(session, "borders", "advance_borders_slice2")
    assert _capture_borders_state(session) == expected

    _send_arc(session, "hub", "enter_borders", {})
    assert _capture_borders_state(session) == expected

    # One-time rewards and resolved encounters cannot be re-claimed after switches.
    with pytest.raises(ValueError, match="encounter_already_resolved"):
        execute_regional_arc_intent(
            session,
            arc="borders",
            method="resolve_sigrun_stage1_vanguard",
            params={},
            expected_revision=session.state.revision,
        )
    assert _capture_borders_state(session) == expected

    # Restart + named manual-save branch both preserve 100% of deep Slice 2 state.
    restarted = _resume_fresh(tmp_path, session.instance_id)
    assert _capture_borders_state(restarted) == expected

    save_summary = manual.write(
        restarted,
        manual.SaveRequest(name="P5 Deep Slice 2 Progress", revision=restarted.state.revision),
        tmp_path,
    )
    branched, v_branch = manual.load_branch(save_summary.id, tmp_path, store, campaign_api.dispatch)
    assert v_branch.regional_arcs.borders.slice == "slice2"
    assert v_branch.regional_arcs.borders.location_id == "loc.bmb2.march_ridge"
    assert _capture_borders_state(branched) == expected


def test_slice1_first_entry_resume_upgrade_to_slice2_idempotency_and_post_upgrade_protection(tmp_path: Path):
    """Explicit Slice 1 entry -> resume -> lossless Slice 2 upgrade -> idempotent repeat -> Slice 1 request."""
    session, _ = _make_l5_campaign(tmp_path, seed=508)

    # 1) Explicit first entry to Slice 1.
    v1 = _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    assert v1.regional_arcs.borders.slice == "slice1"
    assert v1.regional_arcs.borders.location_id == "loc.bm.harbor"

    # Progress Slice 1: 0912 signal watch + 1113 Causari refutation + 0407 Doran purchase.
    _step_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912"})
    _step_arc(session, "borders", "accept_signal_watch")
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb1.signal_tower"})
    _step_arc(session, "borders", "light_south_signal_tower", {"wait_for_relay": True})
    _step_arc(session, "borders", "resolve_shore_scouts", {"method": "combat"})
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb1.fishing_dock"})
    _step_arc(session, "borders", "settle_signal_watch")
    _step_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912", "reverse": True})

    _step_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_1113"})
    _step_arc(session, "borders", "hear_causari_rumor10")
    _step_arc(session, "borders", "inspect_inuacus_muster")
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb1.inuacus_hall"})
    _step_arc(session, "borders", "question_sir_causari")
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb1.inuacus_gate"})
    _step_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_1113", "reverse": True})
    _step_arc(session, "borders", "file_causari_witness_report", {"stance": "truthful"})

    _step_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0407"})
    _step_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_stores"})
    _step_arc(session, "borders", "buy_from_doran", {"offer_id": "offer.oil_flask"})
    s1_state_before_hub = _capture_borders_state(session)

    # 2) Return to Castle and re-enter Slice 1 -> resumes existing Slice 1 without resetting!
    _step_arc(session, "hub", "return_to_castle")
    v1_resumed = _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    assert v1_resumed.regional_arcs.borders.slice == "slice1"
    assert v1_resumed.regional_arcs.borders.location_id == "loc.bmb1.blackoak_stores"
    assert _capture_borders_state(session) == s1_state_before_hub

    # Also update K1 in another arc (Legacy commission) before advancing Borders to Slice 2
    # to prove Slice 1 -> Slice 2 promotion preserves campaign-wide K1/K3 ledgers too.
    _step_arc(session, "hub", "return_to_castle")
    _step_arc(session, "hub", "enter_legacy")
    _step_arc(session, "legacy", "offer_commission")
    _step_arc(session, "hub", "return_to_castle")

    # 3) Upgrade Slice 1 -> Slice 2 via enter_borders(slice="slice2").
    v2 = _send_arc(session, "hub", "enter_borders", {"slice": "slice2"})
    assert v2.regional_arcs.borders.slice == "slice2"
    assert v2.regional_arcs.borders.location_id == "loc.bmb1.blackoak_gate"
    upgraded = _capture_borders_state(session)
    assert "oil_flask" in upgraded["inventory"]
    assert upgraded["claimed_rewards"] == s1_state_before_hub["claimed_rewards"]
    assert upgraded["salvage_pool"] == s1_state_before_hub["salvage_pool"]
    assert upgraded["slice1_quests"]["quest.bmb1.signal_watch"] == "relayed_and_secured"
    assert upgraded["slice1_quests"]["quest.bmb1.causari_inquiry"] == "reported_truthful"
    assert upgraded["slice1_flags"]["read_inuacus_muster"] is True
    assert upgraded["slice1_flags"]["questioned_causari"] is True
    assert is_rumor_refuted(session.state.k1_factions, "rumor.bm.10")
    assert "report.bmb1.causari_rumor10" in upgraded["k1_reports"]
    assert session.state.k3_travel.clocks["clock.bm.0912.raider_watch"].status == "resolved"
    assert session.state.k3_travel.signals["signal.bm.0912.south_tower"].status == "relayed"
    # Legacy state remained untouched in parallel.
    assert v2.regional_arcs.legacy is not None
    assert v2.regional_arcs.legacy.quests["quest.bml.conclave"] == "offered"

    # 4) Progress Slice 2, repeat Slice 2 (idempotent), then request Slice 1 (preserves Slice 2!).
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _send_arc(session, "borders", "accept_sigrun_dispatch")
    progressed_s2 = _capture_borders_state(session)
    assert progressed_s2["sigrun_dispatch_accepted"] is True

    _send_arc(session, "hub", "enter_borders", {"slice": "slice2"})
    assert _capture_borders_state(session) == progressed_s2

    _send_arc(session, "hub", "advance_borders_slice2")
    assert _capture_borders_state(session) == progressed_s2

    v_after_s1 = _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    assert v_after_s1.regional_arcs.borders.slice == "slice2"
    assert _capture_borders_state(session) == progressed_s2


def test_invalid_and_destructive_borders_intents_rejected_without_mutating_state(tmp_path: Path):
    """Unknown slices, destructive params, and non-gameplay methods fail cleanly with zero mutation."""
    session, _ = _make_l5_campaign(tmp_path, seed=509)
    _send_arc(session, "hub", "enter_borders", {"slice": "slice2"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _send_arc(session, "borders", "accept_sigrun_dispatch")

    guard_before = _capture_campaign_guard(tmp_path, session)
    borders_before = _capture_borders_state(session)

    rejected_calls: list[tuple[str, str, dict[str, Any], str]] = [
        ("hub", "enter_borders", {"slice": "slice3"}, "invalid_borders_slice"),
        ("hub", "enter_borders", {"slice": ""}, "invalid_borders_slice"),
        ("hub", "enter_borders", {"slice": None}, "invalid_borders_slice"),
        ("hub", "enter_borders", {"slice": 2}, "invalid_borders_slice"),
        ("hub", "enter_borders", {"slice": True}, "invalid_borders_slice"),
        ("hub", "enter_borders", {"slice": "slice1", "reset": True}, "destructive_borders_transition_rejected"),
        ("hub", "enter_borders", {"slice": "slice1", "force": True}, "destructive_borders_transition_rejected"),
        ("hub", "enter_borders", {"slice": "slice1", "downgrade": True}, "destructive_borders_transition_rejected"),
        ("hub", "enter_borders", {"slice": "slice2", "overwrite": True}, "destructive_borders_transition_rejected"),
        ("hub", "enter_borders", {"slice": "slice2", "fresh": True}, "destructive_borders_transition_rejected"),
        ("hub", "enter_borders", {"slice": "slice2", "unknown_flag": 1}, "unexpected_borders_entry_params"),
        ("hub", "advance_borders_slice2", {"reset": True}, "destructive_borders_transition_rejected"),
        ("hub", "advance_borders_slice2", {"slice": "slice1"}, "unexpected_borders_entry_params"),
        ("hub", "reset_borders", {}, "unknown_hub_arc_method"),
        ("borders", "__init__", {}, "unknown_borders_action"),
        ("borders", "from_snapshot_json", {"raw_json": "{}"}, "unknown_borders_action"),
        ("borders", "from_slice1_snapshot", {"slice1_snapshot_json": "{}"}, "unknown_borders_action"),
        ("borders", "_claim_reward_once", {"event_id": "x", "variant": "y", "xp": 1, "gp": 1}, "unknown_borders_action"),
        ("borders", "accept_signal_watch", {}, "unknown_borders_action"),
    ]

    for arc, method, params, pattern in rejected_calls:
        with pytest.raises(ValueError, match=pattern):
            execute_regional_arc_intent(
                session,
                arc=arc,  # type: ignore[arg-type]
                method=method,
                params=params,
                expected_revision=session.state.revision,
            )
        assert _capture_campaign_guard(tmp_path, session) == guard_before
        assert _capture_borders_state(session) == borders_before


def test_safe_launcher_options_fresh_vs_slice1_vs_slice2(tmp_path: Path):
    """Launcher options expose both slices on fresh start, and only safe Slice 2 resume once in Slice 2."""
    session, _ = _make_l5_campaign(tmp_path, seed=510)
    expected_option_fields = {
        "id",
        "arc",
        "slice",
        "title",
        "subtitle",
        "level_band",
        "map_url",
        "started",
        "active",
        "launch_intent",
    }

    # 1) Fresh hub: both Slice 1 and Slice 2 available for explicit first entry.
    v_fresh = project_regional_arcs(session)
    assert len(v_fresh.available_arcs) == 13
    b_fresh = [o for o in v_fresh.available_arcs if o.arc == "borders"]
    assert [(o.id, o.slice, o.started, o.active) for o in b_fresh] == [
        ("blackmarsh_borders_slice1", "slice1", False, False),
        ("blackmarsh_borders_slice2", "slice2", False, False),
    ]
    assert all(set(o.model_dump().keys()) == expected_option_fields for o in v_fresh.available_arcs)
    assert all(
        o.launch_intent is not None and o.launch_intent.type == "regional_arc"
        for o in v_fresh.available_arcs
    )
    hub_b_fresh = next(h for h in v_fresh.hub_hooks if h.id == "hub:borders:enter")
    assert hub_b_fresh.method == "enter_borders" and hub_b_fresh.params == {"slice": "slice1"}

    # 2) Progressed Slice 1 (active and when returned to Castle Hub): Slice 1 resumes, Slice 2 advances.
    _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    v_s1_active = project_regional_arcs(session)
    assert v_s1_active.borders is not None and v_s1_active.borders.can_advance_slice2 is True
    b_s1_active = [o for o in v_s1_active.available_arcs if o.arc == "borders"]
    assert [(o.id, o.slice, o.started, o.active) for o in b_s1_active] == [
        ("blackmarsh_borders_slice1", "slice1", True, True),
        ("blackmarsh_borders_slice2", "slice2", False, False),
    ]

    _send_arc(session, "hub", "return_to_castle")
    v_s1_hub = project_regional_arcs(session)
    b_s1_hub = [o for o in v_s1_hub.available_arcs if o.arc == "borders"]
    assert [(o.id, o.slice, o.started, o.active) for o in b_s1_hub] == [
        ("blackmarsh_borders_slice1", "slice1", True, False),
        ("blackmarsh_borders_slice2", "slice2", False, False),
    ]
    hub_b_s1 = next(h for h in v_s1_hub.hub_hooks if h.id == "hub:borders:enter")
    assert hub_b_s1.params == {"slice": "slice1"}
    assert "Resume — Northern Watch" in hub_b_s1.label

    # 3) Progressed Slice 2 (active and when returned to Castle Hub):
    # Slice 1 card is omitted; launcher offers ONLY safe Slice 2 continue/resume!
    _send_arc(session, "hub", "enter_borders", {"slice": "slice2"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _send_arc(session, "borders", "accept_sigrun_dispatch")

    v_s2_active = project_regional_arcs(session)
    assert v_s2_active.borders is not None and v_s2_active.borders.can_advance_slice2 is False
    b_s2_active = [o for o in v_s2_active.available_arcs if o.arc == "borders"]
    assert [(o.id, o.slice, o.started, o.active) for o in b_s2_active] == [
        ("blackmarsh_borders_slice2", "slice2", True, True),
    ]
    assert all(o.id != "blackmarsh_borders_slice1" for o in v_s2_active.available_arcs)
    assert all(set(o.model_dump().keys()) == expected_option_fields for o in v_s2_active.available_arcs)

    _send_arc(session, "hub", "return_to_castle")
    v_s2_hub = project_regional_arcs(session)
    b_s2_hub = [o for o in v_s2_hub.available_arcs if o.arc == "borders"]
    assert [(o.id, o.slice, o.started, o.active) for o in b_s2_hub] == [
        ("blackmarsh_borders_slice2", "slice2", True, False),
    ]
    hub_b_s2 = next(h for h in v_s2_hub.hub_hooks if h.id == "hub:borders:enter")
    assert hub_b_s2.method == "enter_borders" and hub_b_s2.params == {"slice": "slice2"}
    assert "Resume — Brigand March & Jorvik" in hub_b_s2.label

    # Clicking the projected hub resume hook re-enters Slice 2 without losing Sigrun dispatch.
    v_resumed = _send_arc(session, hub_b_s2.arc, hub_b_s2.method, hub_b_s2.params)
    assert v_resumed.regional_arcs.borders.slice == "slice2"
    assert v_resumed.regional_arcs.borders.location_id == "loc.bmb1.blackoak_hall"
    assert v_resumed.regional_arcs.borders.quests["quest.bmb2.sigrun_march"] == "active"


# ---------------------------------------------------------------------------
# 3. Live FastAPI HTTP TestClient end-to-end check (requires loopback on Windows)
# ---------------------------------------------------------------------------


@pytest.mark.api
def test_http_borders_slice2_switch_reject_destructive_restart_and_manual_save_branch(isolated_client):
    """End-to-end HTTP verification of P5 switch preservation, rejection, restart, and manual save."""
    client, root = isolated_client
    session, _ = _make_l5_campaign(root, seed=511)
    tab = Tab(client)
    resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
    assert resumed.status_code == 200, resumed.text

    _send_regional_http(tab, "hub", "enter_borders", {"slice": "slice2"})
    _send_regional_http(tab, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    accepted = _send_regional_http(tab, "borders", "accept_sigrun_dispatch").json()

    # Safe launcher in HTTP payload omits Slice 1 once Slice 2 is active.
    borders_opts = [o for o in accepted["regional_arcs"]["available_arcs"] if o["arc"] == "borders"]
    assert [(o["id"], o["slice"], o["started"], o["active"]) for o in borders_opts] == [
        ("blackmarsh_borders_slice2", "slice2", True, True),
    ]
    assert accepted["regional_arcs"]["borders"]["quests"]["quest.bmb2.sigrun_march"] == "active"

    # Requesting Slice 1 via HTTP preserves Slice 2 cleanly (HTTP 200 + informational message).
    after_s1 = _send_regional_http(tab, "hub", "enter_borders", {"slice": "slice1"}).json()
    assert after_s1["regional_arcs"]["borders"]["slice"] == "slice2"
    assert after_s1["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.blackoak_hall"
    assert after_s1["regional_arcs"]["borders"]["quests"]["quest.bmb2.sigrun_march"] == "active"
    assert any("Bright Ruins, Brigand March & Jorvik" in msg for msg in after_s1["regional_arcs"]["borders"]["messages"])

    rev_before_bad = after_s1["revision"]
    # Destructive reset and unknown slice are rejected with HTTP 400 and leave revision untouched.
    bad_reset = _send_regional_http(
        tab, "hub", "enter_borders", {"slice": "slice1", "reset": True}, expected_status=400
    )
    assert "destructive_borders_transition_rejected" in bad_reset.text
    bad_slice = _send_regional_http(
        tab, "hub", "enter_borders", {"slice": "slice3"}, expected_status=400
    )
    assert "invalid_borders_slice" in bad_slice.text
    assert current(tab)["revision"] == rev_before_bad

    # Repeat advancement and reopen Slice 2 remain idempotent.
    _send_regional_http(tab, "hub", "advance_borders_slice2")
    reopened = _send_regional_http(tab, "hub", "enter_borders", {"slice": "slice2"}).json()
    assert reopened["regional_arcs"]["borders"]["slice"] == "slice2"
    assert reopened["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.blackoak_hall"
    assert reopened["regional_arcs"]["borders"]["quests"]["quest.bmb2.sigrun_march"] == "active"

    sigrun_clock = next(
        c for c in reopened["regional_arcs"]["borders"]["clocks"] if c["clock_id"] == "clock.bm.0107.sigrun_march"
    )
    assert sigrun_clock["status"] == "active"

    # Durable CampaignStore snapshot confirms sigrun_dispatch_accepted stayed True.
    disk_region = CampaignStore(root).get_region(session.instance_id)
    assert disk_region is not None and disk_region.borders is not None
    assert disk_region.borders.slice == "slice2"
    assert disk_region.borders.state.sigrun_dispatch_accepted is True

    # Create named manual save and load branch via HTTP.
    save_resp = tab.post(
        f"/campaigns/{session.instance_id}/saves",
        {"name": "HTTP P5 Sigrun Branch", "revision": reopened["revision"]},
    )
    assert save_resp.status_code == 200, save_resp.text
    save_id = save_resp.json()["id"]

    branch_tab = Tab(client)
    loaded = branch_tab.post(f"/campaign-saves/{save_id}/load", {})
    assert loaded.status_code == 200, loaded.text
    branch_view = loaded.json()
    assert branch_view["id"] != session.instance_id
    assert branch_view["regional_arcs"]["active_arc"] == "borders"
    assert branch_view["regional_arcs"]["borders"]["slice"] == "slice2"
    assert branch_view["regional_arcs"]["borders"]["location_id"] == "loc.bmb1.blackoak_hall"
    assert branch_view["regional_arcs"]["borders"]["quests"]["quest.bmb2.sigrun_march"] == "active"
    branch_clock = next(
        c for c in branch_view["regional_arcs"]["borders"]["clocks"] if c["clock_id"] == "clock.bm.0107.sigrun_march"
    )
    assert branch_clock["status"] == "active"
