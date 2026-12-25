"""End-to-end route tests across Vasan Slice 1 (L6->L8) and Slice 2 (L8->L10)."""
from __future__ import annotations

from adventure.vasan_operations import VasanSlice1Session, VasanSlice2Session


def _run_slice1_full_sabotage_and_truce() -> VasanSlice1Session:
    s1 = VasanSlice1Session.create_new(party_xp=56_000, party_gp=600, initial_rations=10)
    assert s1.state.current_party_level() == 6

    # 2411 Ysby briefing (+6,000 XP)
    s1.talk_bjarni_ysby()

    # 2707 Kostbera omen (+8,000 XP, trades 2 rations)
    s1.travel_to("leg.bmv.2411_to_2707")
    s1.consult_kostbera_omen("failing_heart_2704", pay_with="rations")
    assert s1.state.k3_travel.clocks["clock.bm.2704.daretop_succession"].status == "active"
    s1.travel_to("leg.bmv.2707_to_2411")

    # 2706 Giant-Crab Hunting Island sport trial + cache (+14,000 XP)
    s1.travel_to("leg.bmv.2411_to_2706")
    crab = s1.resolve_crab_island_trial(method="drive_off_sport", check_total=16)
    assert crab["resolved"] is True
    cache = s1.search_cache("cache.bmv.crab_wreck", perception_rolls=[15, 9, 10, 8], party_needs=["longbow"])
    assert cache.revealed is True and cache.selected_item == "longbow"
    s1.travel_to("leg.bmv.2706_to_2411")

    # 1515 Tavis shrine briefing + non-Cleric restoration (+8,000 XP)
    s1.travel_to("leg.bmv.2411_to_1515")
    s1.tavis_shrine_service("briefing")
    s1.tavis_shrine_service("restore")

    # 2015 Supply Cove stealth sabotage (+16,000 XP) -> weakens & delays 1406
    s1.travel_to("leg.bmv.1515_to_2015")
    cove = s1.sabotage_or_clear_supply_cove(method="stealth_sabotage", check_total=17)
    assert cove["resolved"] is True

    # 1406 Egil Longhair vanguard + sabotaged truce (+12,000 + 16,000 XP)
    s1.travel_to("leg.bmv.2015_to_1406")
    vanguard = s1.resolve_egil_fleet_stage("vanguard", method="stealth_evade", check_total=18)
    assert vanguard["resolved"] is True
    cmd = s1.resolve_egil_fleet_stage("command", method="truce_withdrawal")
    assert cmd["egil_alive"] is True
    assert s1.state.egil_truced is True

    # Verify full Slice 1 XP reached L8 (14,000 + 20,000 = 34,000/hero -> 136,000 party XP)
    assert s1.state.party_xp == 136_000
    assert s1.state.current_party_level() == 8
    return s1


def test_full_noncombat_l6_to_l10_daretop_accord_route() -> None:
    s1 = _run_slice1_full_sabotage_and_truce()
    s2 = VasanSlice2Session.from_slice1_snapshot(s1.export_schema13_payload())
    assert s2.state.current_party_level() == 8

    # Optional 0913 jeweler signet recovery (+14,000 XP)
    s2.resolve_signet_ring_hook("inquire")
    s2.resolve_signet_ring_hook("redeem", persuasion_total=16)

    # 2505 Castle Taldane: deliver signet ring (+16,000 XP)
    aud = s2.taldane_ragnar_audience(action="deliver_signet")
    assert aud["ragnar_sober"] is True

    # 2704 Daretop: broker compact sparing Kalfvald & Hamdir (+26,000 XP)
    s2.travel_to("leg.bmv.2505_to_2704")
    dare = s2.resolve_daretop_crisis(action="broker_daretop_compact", check_total=16)
    assert dare["grain_pledge"] == "accord"

    # 2509 Gamla: Thingstead parley with Chief Yngvar using Daretop + Egil leverage (+32,000 XP)
    s2.travel_to("leg.bmv.2704_to_2509")
    gam = s2.resolve_gamla_reckoning(action="thingstead_parley", check_total=17)
    assert gam["yngvar_alive"] is True

    # Thingstead Council: Daretop Accord settlement (+32,000 XP)
    s2.travel_to("leg.bmv.2509_to_moot")
    end = s2.settle_vasan_succession("daretop_accord", report_to_rangers=True)
    assert end["outcome"] == "daretop_accord"
    assert s2.state.party_xp == 256_000  # 56k start + 200k new XP = 64k/hero = Level 10!
    assert s2.state.current_party_level() == 10
    assert s2.state.ragnar_alive and s2.state.yngvar_alive and s2.state.kalfvald_alive and s2.state.hamdir_alive


def test_ragnar_retained_via_yngvar_holmgang_yield() -> None:
    s2 = VasanSlice2Session.create_standalone(party_xp=136_000, party_gp=1_200)
    s2.resolve_signet_ring_hook("inquire")
    s2.resolve_signet_ring_hook("redeem", persuasion_total=10)  # pays full 250 gp
    s2.taldane_ragnar_audience(action="deliver_signet")

    s2.travel_to("leg.bmv.2505_to_2704")
    s2.resolve_daretop_crisis(action="stabilize_kalfvald", check_total=15)
    assert s2.state.grain_pledge == "taldane"

    s2.travel_to("leg.bmv.2704_to_2509")
    gam = s2.resolve_gamla_reckoning(action="holmgang_yield")
    assert gam["yngvar_alive"] is True and gam["yngvar_yielded"] is True

    s2.travel_to("leg.bmv.2509_to_moot")
    end = s2.settle_vasan_succession("ragnar_retained")
    assert end["outcome"] == "ragnar_retained"
    assert end["party_level"] == 10


def test_yngvar_ascendant_after_unattended_kalfvald_clock_expiry() -> None:
    s2 = VasanSlice2Session.create_standalone(party_xp=136_000, party_gp=1_200)
    s2.resolve_signet_ring_hook("skip_archive_inquiry")

    # Skip delivering signet; let Ragnar yield in formal holmgang at Taldane.
    aud = s2.taldane_ragnar_audience(action="holmgang_yield")
    assert aud["ragnar_yielded"] is True and aud["ragnar_alive"] is True

    # Discover Daretop clock, then let 28,800+ rounds pass unattended -> Kalfvald dies naturally.
    s2.travel_to("leg.bmv.2505_to_2704")
    # Travel triggered Daretop? No, resolve activates or we activate via Kostbera/Daretop observation;
    # let's test direct activation when entering Daretop or checking clock expiry.
    from adventure.k3_travel import activate_clock
    activate_clock(s2.state.k3_travel, "clock.bm.2704.daretop_succession", current_round=s2.state.elapsed_rounds)
    events = s2.elapse_committed_rounds(30_000)
    assert "clock.bm.2704.daretop_succession:kalfvald_died_natural" in events
    assert s2.state.kalfvald_alive is False

    # Now Daretop resolves with back_hamdir (Kalfvald gone) and Ragnar falls/yields -> Yngvar ascends.
    s2.resolve_daretop_crisis(action="back_hamdir")
    assert s2.state.grain_pledge == "gamla"
    s2.travel_to("leg.bmv.2704_to_2509")
    s2.resolve_gamla_reckoning(action="thingstead_parley", check_total=16)
    s2.travel_to("leg.bmv.2509_to_moot")
    end = s2.settle_vasan_succession("yngvar_ascendant")
    assert end["outcome"] == "yngvar_ascendant"
    assert end["party_level"] == 10


def test_sunrise_raid_fail_forward_and_contested_standoff() -> None:
    s1 = VasanSlice1Session.create_new(party_xp=56_000, party_gp=500, initial_rations=12)
    s1.talk_bjarni_ysby()
    s1.travel_to("leg.bmv.2411_to_1515")
    s1.tavis_shrine_service("briefing")

    # Player lets >21,600 rounds pass without stopping Egil -> fail-forward raid executes.
    events = s1.elapse_committed_rounds(22_000)
    assert "clock.bm.1406.sunrise_raid:fail_forward_raid_weathered" in events
    assert s1.state.quests["quest.bmv.coastal_raiders"] == "raid_weathered"

    # Campaign smoothly transitions to Slice 2 and resolves Contested Standoff.
    s2 = VasanSlice2Session.from_slice1_snapshot(s1.export_schema13_payload())
    s2.resolve_signet_ring_hook("skip_archive_inquiry")
    s2.taldane_ragnar_audience(action="parley")
    s2.travel_to("leg.bmv.2505_to_2704")
    s2.resolve_daretop_crisis(action="duel_hamdir_yield")
    s2.travel_to("leg.bmv.2704_to_2509")
    s2.resolve_gamla_reckoning(action="holmgang_yield")
    s2.travel_to("leg.bmv.2509_to_moot")
    end = s2.settle_vasan_succession("contested_standoff")
    assert end["outcome"] == "contested_standoff"
    assert s2.state.ragnar_alive and s2.state.yngvar_alive
