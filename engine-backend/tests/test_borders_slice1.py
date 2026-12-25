"""End-to-end backend tests for Blackmarsh Borders Slice 1 (Northern Watch & Trolls).

Verifies every expectation in `docs/adventures/blackmarsh/borders/slice1-expectations.json`:
- Optional entry without Botanical (0814) or Atacyl (0918) prerequisite
- Dormant trigger-on-hook clocks until activated
- Rumor 10 & Rumor 13 strictly false epistemic guards + truthful vs. slanted witness reports
- 0912 Fishing Island coastal charter, 30-round signal relay, shore scout salvage vs. deterrence
- 0407 Blackoak Castle, Sinerian commission, K1 standing discounts & Ranger scout markers
- 0702 Muncaester Troll Caravan 2-mile smoke distant approach, strict SRD 5.2 Troll Regeneration
  (Fire/Acid required to kill at 0 HP), hidden cache once-only Perception, partial & driven-off
  alternate settlements, and exact 20,000 party XP / 400 gp full-route budget
- Schema-13 JSON snapshot round-trip persistence
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from adventure.borders_operations import BordersSlice1Session, load_slice1_fixture
from adventure.k1_factions import (
    BLACKMARSH_BORDERS_KNOWLEDGE,
    is_factual_gate_satisfied,
    is_rumor_refuted,
    standing_tier,
    verify_knowledge,
)
from adventure.k3_travel import ROUNDS_PER_LONG_REST


def _hero(hid: str, *, mods: dict | None = None):
    return SimpleNamespace(id=hid, hp=45, dead=False, spell_modifiers=mods if mods is not None else {})


def test_slice1_fixture_validation_and_optional_entry():
    fixture, catalog = load_slice1_fixture()
    assert fixture.optional_entry is True
    assert fixture.entry_level_band == [5, 7]
    assert catalog.id == "blackmarsh_borders"

    session = BordersSlice1Session(party_gp=100)
    assert session.state.location == "loc.bm.harbor"
    # Both regional clocks start strictly dormant (Grill Q2).
    assert session.state.k3_travel.clocks["clock.bm.0912.raider_watch"].status == "dormant"
    assert session.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "dormant"


def test_slice1_full_20000xp_route_with_k1_k3_srd_trolls_and_snapshot_roundtrip():
    heroes = {
        "h1": _hero(
            "h1",
            mods={
                "district_shelter": {
                    "kind": "tiny_hut",
                    "location": "loc.bmb1.caravan_ridge",
                    "expires_round": 200_000,
                }
            },
        ),
        "h2": _hero("h2"),
        "h3": _hero("h3"),
        "h4": _hero("h4"),
    }
    session = BordersSlice1Session(units=heroes, party_gp=100, seed=7)

    # 1) 0912 Fishing Island: 5 gp coastal charter -> Halvor -> 20' south tower relay + shore scouts.
    r_island = session.travel_regional("leg.bm.0913_to_0912")
    assert r_island.charter_gp_spent == 5
    assert session.state.party_gp == 95
    assert "twenty-foot" not in session.current_description()

    offer_text = session.accept_signal_watch()
    assert "One hundred twenty gold" in offer_text
    assert session.state.k3_travel.clocks["clock.bm.0912.raider_watch"].status == "active"

    session.move_local("loc.bmb1.signal_tower")
    assert "waiting for a spark" in session.current_description()
    relayed = session.light_south_signal_tower(wait_for_relay=True)
    assert relayed == ["signal.bm.0912.south_tower"]
    assert "answering plumes" in session.current_description()
    assert is_factual_gate_satisfied(session.state.k1_factions, "fact.bm.0912.signal_chain_verified")

    scouts_xp = session.resolve_shore_scouts(method="combat")
    assert scouts_xp == 950
    assert "splint" in session.state.salvage_pool["encounter.bmb1.shore_scouts"]

    session.move_local("loc.bmb1.fishing_dock")
    sig_pay = session.settle_signal_watch()
    assert sig_pay["xp"] == 2250 and sig_pay["gp"] == 120
    assert session.state.k3_travel.clocks["clock.bm.0912.raider_watch"].status == "resolved"
    assert standing_tier(session.state.k1_factions, "faction.bm.greywood_court") == "cordial"

    # Return to Castle Blackmarsh Harbor (5 gp charter).
    session.travel_regional("leg.bm.0913_to_0912", reverse=True)

    # 2) 1113 Inuacus Keep: Rumor 10 false guard -> muster + Sir Causari -> truthful witness report.
    session.hear_causari_rumor10()
    with pytest.raises(ValueError, match="cannot_verify_false_rumor"):
        verify_knowledge(
            session.state.k1_factions,
            knowledge_id="rumor.bm.10",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="Invalid promotion",
            current_round=session.state.elapsed_rounds,
        )
    with pytest.raises(ValueError, match="cannot_verify_false_rumor"):
        verify_knowledge(
            session.state.k1_factions,
            knowledge_id="rumor.bm.13",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="Atacyl must stay dead",
            current_round=session.state.elapsed_rounds,
        )

    session.travel_regional("leg.bm.0913_to_1113")
    muster = session.inspect_inuacus_muster()
    assert "no march orders west" in muster
    session.move_local("loc.bmb1.inuacus_hall")
    causari_line = session.question_sir_causari()
    assert "lawful charter" in causari_line
    assert is_rumor_refuted(session.state.k1_factions, "rumor.bm.10")
    assert is_factual_gate_satisfied(session.state.k1_factions, "fact.bm.1113.causari_lawful_advocacy")

    session.move_local("loc.bmb1.inuacus_gate")
    session.travel_regional("leg.bm.0913_to_1113", reverse=True)
    rep = session.file_causari_witness_report(stance="truthful")
    assert rep["xp"] == 2800 and rep["gp"] == 100
    assert standing_tier(session.state.k1_factions, "faction.bm.inuacus") == "cordial"
    assert session.state.k1_factions.standings["faction.bm.rangers"].reputation == 10

    # Duplicate report refused cleanly.
    with pytest.raises(ValueError, match="witness_report_already_filed"):
        session.file_causari_witness_report(stance="truthful")

    # 3) 0407 Blackoak Castle: Sinerian commission, Doran shop, travel to 0702 Muncaester Caravan.
    session.travel_regional("leg.bm.0913_to_0407")
    session.move_local("loc.bmb1.blackoak_stores")
    # Neutral Ranger standing (rep 10) -> full base price 10 gp for 3-day rations/water.
    paid = session.buy_from_doran("offer.rations_3d")
    assert paid == 10

    session.move_local("loc.bmb1.blackoak_gate")
    session.move_local("loc.bmb1.blackoak_hall")
    caravan_offer = session.accept_caravan_commission()
    assert "Muncaester road" in caravan_offer
    assert is_factual_gate_satisfied(session.state.k1_factions, "rumor.bm.09")

    # Snapshot round-trip mid-campaign preserves all K1/K3/quest/inventory/clock state!
    snap = session.dump_snapshot_json()
    session = BordersSlice1Session.from_snapshot_json(snap, units=heroes, seed=7)
    assert session.state.quests["quest.bmb1.caravan_smoke"] == "active"

    session.move_local("loc.bmb1.blackoak_gate")
    session.travel_regional("leg.bm.0407_to_0702", scouting_succeeded=True)
    assert session.state.k3_travel.pending_approach is not None
    assert session.state.k3_travel.pending_approach.scouting_outcome == "spotted_distant"
    assert session.state.k3_travel.pending_approach.enemy_surprised is True

    # Wilderness Long Rest at Smoke-Watched Ridge inside Tiny Hut + Create Food and Water!
    session.cast_create_food_and_water()
    camp = session.camp_rest("long", interrupt_chance_pct=100)
    assert camp.shelter_kind == "tiny_hut"
    assert camp.completed_undisturbed is True
    assert camp.interrupt_blocked_by == "tiny_hut"
    assert camp.provision_source == "create_food_and_water"

    # 4) 0702 Staged Troll Encounters: steel-only fails to kill (regens +15 HP); Fire kills cleanly!
    session.move_local("loc.bmb1.caravan_wagons")
    regen_try = session.resolve_troll_pack_with_srd_check(
        "encounter.bmb1.troll_wagon_pack", used_fire_or_acid=False
    )
    assert regen_try["resolved"] is False
    assert regen_try["regenerated"] is True
    assert regen_try["troll_hp_after_regen"] == 15

    # Cannot enter hollow before wagon pack is cleared.
    with pytest.raises(ValueError, match="wagons_must_be_cleared_before_hollow"):
        session.move_local("loc.bmb1.caravan_hollow")

    wagon_win = session.resolve_troll_pack_with_srd_check(
        "encounter.bmb1.troll_wagon_pack", used_fire_or_acid=True
    )
    assert wagon_win["resolved"] is True and wagon_win["xp"] == 3600
    assert "Charred ash cools" in session.current_description()

    ledger_text = session.collect_muncaester_ledger()
    assert "House Caedwine" in ledger_text
    cache_msg = session.inspect_caravan_cache(best_perception_total=15)
    assert cache_msg is not None and "strongbox" in cache_msg

    # Clear both remaining bounded 2-Troll pairs in Carrion Hollow.
    session.move_local("loc.bmb1.caravan_hollow")
    p_win = session.resolve_troll_pack_with_srd_check("encounter.bmb1.troll_prowlers", used_fire_or_acid=True)
    c_win = session.resolve_troll_pack_with_srd_check("encounter.bmb1.troll_carrion_pair", used_fire_or_acid=True)
    assert p_win["xp"] == 3600 and c_win["xp"] == 3600
    assert "stands empty" in session.current_description()

    # Return to Blackoak and settle full caravan commission -> hits EXACT 20,000 party XP!
    session.move_local("loc.bmb1.caravan_wagons")
    session.move_local("loc.bmb1.caravan_ridge")
    session.travel_regional("leg.bm.0407_to_0702", reverse=True)
    session.move_local("loc.bmb1.blackoak_hall")
    car_pay = session.settle_caravan_commission()
    assert car_pay["xp"] == 3200 and car_pay["gp"] == 180

    # Full Slice 1 route XP budget verified: 950 + 2250 + 2800 + 3600 + 3600 + 3600 + 3200 = 20,000!
    assert session.state.party_xp == 20_000
    # Cordial Ranger standing unlocked -> 10% discount at Doran's store + Sinerian's scout intel!
    assert standing_tier(session.state.k1_factions, "faction.bm.rangers") == "cordial"
    intel = session.claim_ranger_scout_intel()
    assert "scout markers" in intel
    session.move_local("loc.bmb1.blackoak_gate")
    session.move_local("loc.bmb1.blackoak_stores")
    discounted = session.buy_from_doran("offer.rations_3d")
    assert discounted == 9  # 10 gp * 0.90 cordial discount


def test_slice1_alternate_routes_driven_off_slanted_report_and_deterred_scouts():
    session = BordersSlice1Session(party_gp=100, seed=11)

    # Slanted report on Causari lowers Inuacus & Rangers standing without blocking travel.
    session.hear_causari_rumor10()
    session.travel_regional("leg.bm.0913_to_1113")
    session.inspect_inuacus_muster()
    session.move_local("loc.bmb1.inuacus_hall")
    session.question_sir_causari()
    session.move_local("loc.bmb1.inuacus_gate")
    session.travel_regional("leg.bm.0913_to_1113", reverse=True)
    slanted = session.file_causari_witness_report(stance="slanted")
    assert slanted["xp"] == 2000
    assert standing_tier(session.state.k1_factions, "faction.bm.inuacus") == "wary"

    # Deterred shore scouts yield XP but NO slain-enemy gear salvage (docs/equipment-rewards.md).
    session.travel_regional("leg.bm.0913_to_0912")
    session.accept_signal_watch()
    session.move_local("loc.bmb1.signal_tower")
    session.light_south_signal_tower(wait_for_relay=True)
    assert session.resolve_shore_scouts(method="deterred") == 950
    assert "encounter.bmb1.shore_scouts" not in session.state.salvage_pool

    # Travel to Blackoak -> Caravan; drive off carrion pair with fire instead of third brawl.
    session.move_local("loc.bmb1.fishing_dock")
    session.travel_regional("leg.bm.0913_to_0912", reverse=True)
    session.travel_regional("leg.bm.0913_to_0407")
    session.move_local("loc.bmb1.blackoak_hall")
    session.accept_caravan_commission()
    session.move_local("loc.bmb1.blackoak_gate")
    session.travel_regional("leg.bm.0407_to_0702")
    session.move_local("loc.bmb1.caravan_wagons")
    session.resolve_troll_pack_with_srd_check("encounter.bmb1.troll_wagon_pack", used_fire_or_acid=True)
    session.collect_muncaester_ledger()
    # Failed hidden cache Perception check persists and does not reveal on retry.
    assert session.inspect_caravan_cache(best_perception_total=11) is None
    assert session.inspect_caravan_cache(best_perception_total=20) is None

    session.move_local("loc.bmb1.caravan_hollow")
    driven = session.resolve_troll_pack_with_srd_check(
        "encounter.bmb1.troll_carrion_pair", used_fire_or_acid=True, method="driven_off"
    )
    assert driven["resolved"] is True and driven["xp"] == 2400

    session.move_local("loc.bmb1.caravan_wagons")
    session.move_local("loc.bmb1.caravan_ridge")
    session.travel_regional("leg.bm.0407_to_0702", reverse=True)
    session.move_local("loc.bmb1.blackoak_hall")
    settled = session.settle_caravan_commission()
    assert settled["xp"] == 2400 and settled["gp"] == 130
    assert session.state.quests["quest.bmb1.caravan_smoke"] == "driven_off"
