"""Atomic operation, refusal, once-only reward, and Schema-13 persistence tests for Vasan."""
from __future__ import annotations

import pytest

from adventure.vasan_operations import (
    CASTLE_BLACKMARSH_SIGNET_HOOK,
    KOSTBERA_SUPPLY_GP,
    KOSTBERA_SUPPLY_RATIONS,
    TAVIS_RESTORE_GP,
    VasanSlice1Session,
    VasanSlice2Session,
)


def test_clocks_stay_dormant_until_discovered_by_authored_hook() -> None:
    s1 = VasanSlice1Session.create_new(initial_rations=12)
    assert s1.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "dormant"
    assert s1.state.k3_travel.clocks["clock.bm.2704.daretop_succession"].status == "dormant"

    # Elapsing 50,000 rounds (or traveling / resting repeatedly) NEVER ticks dormant clocks.
    s1.elapse_committed_rounds(50_000)
    assert s1.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].elapsed_rounds == 0
    assert s1.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "dormant"

    # Traveling to Tavis (1515) and taking his briefing activates ONLY clock.bm.1406.sunrise_raid.
    s1.travel_to("leg.bmv.2411_to_1515")
    res = s1.tavis_shrine_service("briefing")
    assert res["clock_status"] == "active"
    assert s1.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "active"
    assert s1.state.k3_travel.clocks["clock.bm.2704.daretop_succession"].status == "dormant"


def test_atomic_refusals_leave_state_unchanged() -> None:
    s1 = VasanSlice1Session.create_new(party_gp=10, initial_rations=1)

    # Travel charter failure leaves location, gp, and elapsed_rounds unchanged.
    s1 = VasanSlice1Session.create_new(party_gp=5, initial_rations=1)
    before = s1.export_schema13_payload()
    with pytest.raises(ValueError, match="insufficient_charter_gp"):
        s1.travel_to("leg.bmv.2411_to_1515")  # costs 10 gp
    assert s1.export_schema13_payload() == before

    # Kostbera with insufficient rations/gp refuses atomically.
    s1_kost = VasanSlice1Session.create_new(party_gp=50, initial_rations=5)
    s1_kost.travel_to("leg.bmv.2411_to_2707")  # spends 5 gp and 1 ration -> 45 gp, 4 rations
    s1_kost.state.k3_travel.supplies.rations_days = 1
    s1_kost.state.party_gp = 5
    before_k = s1_kost.export_schema13_payload()
    with pytest.raises(ValueError, match="insufficient_rations_for_kostbera"):
        s1_kost.consult_kostbera_omen("red_tide_1406", pay_with="rations")
    with pytest.raises(ValueError, match="insufficient_gp_for_kostbera"):
        s1_kost.consult_kostbera_omen("red_tide_1406", pay_with="gp")
    assert s1_kost.export_schema13_payload() == before_k

    # Tavis scroll shop enforces SRD 5.2 class-list eligibility upfront.
    s1_tav = VasanSlice1Session.create_new(party_gp=500, initial_rations=5)
    s1_tav.travel_to("leg.bmv.2411_to_1515")
    before_t = s1_tav.export_schema13_payload()
    with pytest.raises(ValueError, match="scroll_class_ineligible"):
        s1_tav.tavis_shrine_service("buy_scroll", spell_id="revivify", buyer_class="fighter")
    assert s1_tav.export_schema13_payload() == before_t
    # Legal buyer (ranger / cleric / druid / paladin) succeeds cleanly.
    bought = s1_tav.tavis_shrine_service("buy_scroll", spell_id="revivify", buyer_class="ranger")
    assert bought["scroll"] == "spell_scroll:revivify"
    assert s1_tav.state.party_gp == 500 - 10 - 300


def test_once_only_rewards_and_single_attempt_caches() -> None:
    s1 = VasanSlice1Session.create_new(party_gp=500, initial_rations=8)
    first = s1.talk_bjarni_ysby()
    second = s1.talk_bjarni_ysby()
    assert first["xp_awarded"] == 6_000
    assert second["xp_awarded"] == 0
    assert s1.state.party_xp == 56_000 + 6_000

    # Shared lock across 2015 supply cove (combat vs sabotage cannot double-claim).
    s1.travel_to("leg.bmv.2411_to_1515")
    s1.travel_to("leg.bmv.1515_to_2015")
    missed = s1.sabotage_or_clear_supply_cove(method="stealth_sabotage", check_total=10)
    assert missed["resolved"] is False
    ok = s1.sabotage_or_clear_supply_cove(method="stealth_sabotage", check_total=15)
    assert ok["resolved"] is True and ok["xp_awarded"] == 16_000
    with pytest.raises(ValueError, match="supply_cove_already_resolved"):
        s1.sabotage_or_clear_supply_cove(method="combat")

    # Crab wreck cache allows only one persisted party roll attempt.
    s1.travel_to("leg.bmv.2015_to_1406")
    s1.travel_to("leg.bmv.1406_to_2411")
    s1.travel_to("leg.bmv.2411_to_2706")
    miss_cache = s1.search_cache("cache.bmv.crab_wreck", perception_rolls=[8, 11, 10, 12])
    assert miss_cache.attempted is True and miss_cache.revealed is False
    retry_cache = s1.search_cache("cache.bmv.crab_wreck", perception_rolls=[25, 25, 25, 25])
    assert retry_cache.revealed is False and retry_cache.rolls == [8, 11, 10, 12]


def test_slice2_signet_ring_hook_and_succession_invariants() -> None:
    s2 = VasanSlice2Session.create_standalone(party_gp=1_000)

    # Cannot deliver signet ring before recovering it from 0913 hook.
    with pytest.raises(ValueError, match="missing_or_already_delivered_signet_ring"):
        s2.taldane_ragnar_audience(action="deliver_signet")

    inq = s2.resolve_signet_ring_hook("inquire")
    assert inq["hook"]["hook_id"] == CASTLE_BLACKMARSH_SIGNET_HOOK.hook_id
    # Persuasion >= 15 secures 125 gp discount instead of 250 gp.
    red = s2.resolve_signet_ring_hook("redeem", persuasion_total=16)
    assert red["gp_spent"] == 125
    assert "item.bmv.ragnar_signet_ring" in s2.state.items

    # Delivering signet ring clears stupor and boosts Vasan standing.
    aud = s2.taldane_ragnar_audience(action="deliver_signet")
    assert aud["ragnar_sober"] is True
    assert s2.state.k1_factions.standings["faction.bm.vasans"].reputation == 15

    # Cannot commit impossible outcomes (e.g., retaining a dead Ragnar or accord after Yngvar killed).
    s2.travel_to("leg.bmv.2505_to_2704")
    s2.resolve_daretop_crisis(action="stabilize_kalfvald", check_total=16)
    s2.travel_to("leg.bmv.2704_to_2509")
    s2.resolve_gamla_reckoning(action="combat")  # kills Yngvar
    assert s2.state.yngvar_alive is False
    s2.travel_to("leg.bmv.2509_to_moot")

    with pytest.raises(ValueError, match="cannot_crown_deceased_yngvar"):
        s2.settle_vasan_succession("yngvar_ascendant")
    with pytest.raises(ValueError, match="daretop_accord_requires_both_claimants_alive"):
        s2.settle_vasan_succession("daretop_accord")
    res = s2.settle_vasan_succession("ragnar_retained")
    assert res["outcome"] == "ragnar_retained"


def test_schema13_roundtrip_and_slice1_to_slice2_handoff() -> None:
    s1 = VasanSlice1Session.create_new(party_gp=400, initial_rations=8)
    s1.talk_bjarni_ysby()
    s1.travel_to("leg.bmv.2411_to_1515")
    s1.tavis_shrine_service("briefing")
    raw = s1.export_schema13_payload()
    assert raw["schema_version"] == 13

    reloaded = VasanSlice1Session.from_schema13_payload(raw)
    assert reloaded.export_schema13_payload() == raw

    s2 = VasanSlice2Session.from_slice1_snapshot(raw)
    assert s2.state.party_xp == s1.state.party_xp
    assert s2.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "active"
    assert s2.state.k1_factions.knowledge["rumor.bm.08"].status == "rumor_heard"


def test_camp_spells_and_sabotage_stall_clock() -> None:
    s1 = VasanSlice1Session.create_new(party_gp=500, initial_rations=0)
    s1.travel_to("leg.bmv.2411_to_1515")
    s1.tavis_shrine_service("briefing")
    s1.travel_to("leg.bmv.1515_to_2015")
    s1.sabotage_or_clear_supply_cove(method="combat")
    assert s1.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "paused"
    assert s1.state.sunrise_stall_rounds == 3_600

    # Set Tiny Hut + Goodberry on hero_1 unit stub at current location for wilderness camp
    s1.units["hero_1"].spell_modifiers = {
        "district_shelter": {"location": "loc.bmv.supply_cove", "kind": "tiny_hut", "expires_round": s1.state.elapsed_rounds + 10_000},
        "goodberries": {"count": 4, "expires_round": s1.state.elapsed_rounds + 10_000},
    }
    camp = s1.camp_rest("long", seed=1)
    assert camp.shelter_kind == "tiny_hut"
    assert camp.completed_undisturbed is True
    assert camp.provision_source == "goodberry"
    # 4,800-round rest consumed the 3,600 stall and resumed clock with 1,200 overflow rounds.
    assert s1.state.sunrise_stall_rounds == 0
    assert s1.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "active"
