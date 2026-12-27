"""Deterministic operations, rumor truth, Viz economy & XP parity tests for Western Wilds (L6–11).

Covers all 9 hexes (0217, 0318, 0211, 0413, 0415, 0515, 0105, 0616, 0214), all 5 newly wired
Blackmarsh rumors (01 F, 02 T, 11 F, 16 T, 19 T), Rumor 7 partial truth (200 gp/Viz at Oldan Hold),
faction.bm.northern_company, 50-ft Ruchill Burn gorge traversal, and exact 80,000 + 204,000 = 284,000
party XP parity between combat and noncombat routes.
"""
from __future__ import annotations

import pytest

from adventure.western_wilds_operations import (
    LOCATIONS_HEX,
    NORTHERN_COMPANY_FACTION,
    WesternWildsSession,
)


def test_western_wilds_noncombat_full_campaign_xp_rumors_and_viz():
    sess = WesternWildsSession()
    assert len(LOCATIONS_HEX) == 9
    assert NORTHERN_COMPANY_FACTION.id == "faction.bm.northern_company"
    assert NORTHERN_COMPANY_FACTION.headquarters_hex == "0217"

    # All 5 rumors start heard (never pre-verified!).
    for rid in ("rumor.bm.01", "rumor.bm.02", "rumor.bm.11", "rumor.bm.16", "rumor.bm.19"):
        assert sess.state.k1_factions.knowledge[rid].status == "rumor_heard"

    # Cannot attend Explorers' Banquet before completing 2 Slice 1 deeds.
    with pytest.raises(ValueError, match="need_two_western_deeds_for_banquet"):
        sess.attend_explorers_banquet_0217()

    # 1. 0217 Oldan Hold briefing (+2,000 XP)
    msg = sess.brief_with_mazardan()
    assert "200 gp" in msg
    assert sess.state.k1_factions.knowledge["fact.bmww.0217_mazardan_viz_rate"].status == "witnessed"

    # 2. 0318 Boar Hunting Valley — noncombat trail bypass (+12,000 XP)
    sess.travel_to("loc.bmww.boar_valley_0318")
    sess.resolve_boar_valley_0318(approach="trail_bypass")
    assert sess.state.boar_0318_outcome == "trail_cleared"
    sess.travel_to("loc.bmww.oldan_hold_0217")

    # 3. 0415 Three Nixie Sisters — refute Rumor 11 (FALSE) & escort sisters (+4,000 + 10,000 XP)
    sess.buy_supply("fey_iron_bell")
    sess.travel_to("loc.bmww.nixie_islands_0415")
    sess.survey_nixie_islands_0415()
    assert sess.state.k1_factions.knowledge["rumor.bm.11"].status == "refuted_false"
    sess.resolve_nixie_islands_0415(approach="sisters_escorted")
    assert sess.state.nixie_0415_outcome == "sisters_escorted"

    # 4. 0515 Lake King's Court — reunion accord (+10,000 XP, +2 Spring-Water Viz)
    sess.travel_to("loc.bmww.lake_king_court_0515")
    sess.audience_lake_king_0515()
    sess.resolve_lake_king_0515(approach="reunion_accord")
    assert sess.state.lake_king_0515_outcome == "reunion_accord"
    assert sess.state.viz_ledger.total_viz == 2
    assert sess.state.k3_travel.large_forces["force.bm.0515.lake_king_court"].resolved is True

    # 5. 0413 Cruk's Kobold Grove — refute Rumor 1 (FALSE) & grove truce (+4,000 + 12,000 XP)
    sess.travel_to("loc.bmww.nixie_islands_0415")
    sess.travel_to("loc.bmww.kobold_grove_0413")
    sess.observe_kobold_grove_0413()
    assert sess.state.k1_factions.knowledge["rumor.bm.01"].status == "refuted_false"
    sess.resolve_kobold_grove_0413(approach="grove_truce")
    assert sess.state.kobold_0413_outcome == "grove_truce"
    assert sess.state.sword_of_law_blessing is True
    assert sess.state.k3_travel.large_forces["force.bm.0413.cruk_kobolds"].resolved is True

    # 6. 0211 King Graptar's Pendar Crags — verify Rumor 2 (TRUE) & usurper split (+4,000 + 16,000 XP)
    sess.travel_to("loc.bmww.pendar_crags_0211")
    sess.scout_pendar_0211()
    assert sess.state.k1_factions.knowledge["rumor.bm.02"].status == "witnessed"
    assert sess.state.k3_travel.clocks["clock.bm.0211.newcombe_raid"].status == "active"
    sess.resolve_pendar_0211(approach="usurper_split")
    assert sess.state.pendar_0211_outcome == "usurper_split"
    assert sess.state.k3_travel.clocks["clock.bm.0211.newcombe_raid"].status == "resolved"
    assert sess.state.k3_travel.large_forces["force.bm.0211.graptar_horde"].resolved is True

    # 7. Return to 0217 Oldan Hold — Annual Explorers' Banquet (+6,000 XP) verifies Rumor 16 (TRUE) & unlocks Slice 2
    sess.travel_to("loc.bmww.oldan_hold_0217")
    sess.attend_explorers_banquet_0217()
    assert sess.state.k1_factions.knowledge["rumor.bm.16"].status == "witnessed"
    assert sess.state.slice2_unlocked is True
    assert sess.state.party_xp == 80_000, f"Slice 1 XP expected 80,000, got {sess.state.party_xp}"

    # 8. Viz economy at Oldan Hold: sell 1 Viz (200 gp), commission Bolzak Viz item, cast slotless spell
    gp_before = sess.state.party_gp
    sess.sell_viz_at_oldan_hold(amount=1)
    assert sess.state.party_gp == gp_before + 200
    assert sess.state.viz_ledger.total_viz == 1
    sess.cast_slotless_viz_spell(spell_level=1, spell_id="feather_fall")
    assert sess.state.viz_ledger.total_viz == 0

    # 9. Slice 2 — 0105 Daur Anthar (+10,000 + 50,000 XP, +4 Viz)
    sess.travel_to("loc.bmww.daur_anthar_0105")
    sess.study_daur_anthar_0105()
    sess.resolve_daur_anthar_0105(approach="terran_accord")
    assert sess.state.daur_0105_outcome == "terran_accord"
    assert sess.state.gamli_ingot_recovered is True
    assert sess.state.viz_ledger.total_viz == 4

    # 10. Slice 2 — 0616 Ruchill Burn Conclave (+10,000 + 50,000 XP, +4 Viz, verifies Rumor 19 TRUE)
    sess.travel_to("loc.bmww.oldan_hold_0217")
    sess.buy_supply("silvered_rope_pitons")
    sess.travel_to("loc.bmww.ruchill_burn_0616")
    sess.survey_ruchill_burn_0616()
    assert sess.state.k1_factions.knowledge["rumor.bm.19"].status == "witnessed"
    with pytest.raises(ValueError, match="cross_ruchill_gorge_0616_first"):
        sess.resolve_ruchill_burn_0616(approach="stealth_vaulted")
    cross_msg, dmg = sess.cross_ruchill_gorge_0616()
    assert dmg == 0 and "pitons" in cross_msg.lower()
    sess.resolve_ruchill_burn_0616(approach="stealth_vaulted")
    assert sess.state.viz_ledger.total_viz == 8

    # 11. Slice 2 — 0214 Black Dragon Mother & Child Fen (+10,000 + 60,000 XP)
    sess.travel_to("loc.bmww.oldan_hold_0217")
    # Commission Bolzak Acid Mantle using 2 Viz + 200 gp
    sess.commission_bolzak_viz_item("bolzak_acid_mantle", viz_to_spend=2)
    assert "bolzak_acid_mantle" in sess.state.bolzak_commissions_owned
    assert sess.state.viz_ledger.total_viz == 6
    sess.arm_acid_resistance()
    assert sess.state.acid_resistance_armed is True
    sess.travel_to("loc.bmww.black_dragon_fen_0214")
    sess.recon_black_dragon_fen_0214()
    assert sess.state.k3_travel.clocks["clock.bm.0214.black_dragon_hunt"].status == "active"
    sess.resolve_black_dragon_fen_0214(approach="tribute_distracted")
    assert sess.state.k3_travel.clocks["clock.bm.0214.black_dragon_hunt"].status == "resolved"

    # 12. Final Debrief at Oldan Hold (+14,000 XP) -> 284,000 total XP
    sess.travel_to("loc.bmww.oldan_hold_0217")
    sess.complete_arc_debrief_0217()
    assert sess.state.arc_debriefed is True
    assert sess.state.party_xp == 284_000

    # Schema-13 roundtrip persistence
    reloaded = WesternWildsSession.from_payload(sess.export_schema13_payload())
    assert reloaded.state == sess.state


def test_western_wilds_combat_route_exact_xp_parity():
    sess = WesternWildsSession()
    sess.brief_with_mazardan()

    sess.travel_to("loc.bmww.boar_valley_0318")
    sess.resolve_boar_valley_0318(approach="combat_victory")
    sess.travel_to("loc.bmww.oldan_hold_0217")

    sess.travel_to("loc.bmww.pendar_crags_0211")
    sess.resolve_pendar_0211(approach="combat_victory")
    assert sess.state.graptar_warhammer_owned is True

    sess.travel_to("loc.bmww.kobold_grove_0413")
    sess.resolve_kobold_grove_0413(approach="combat_victory")

    sess.travel_to("loc.bmww.nixie_islands_0415")
    sess.resolve_nixie_islands_0415(approach="combat_victory")

    # Cannot take reunion_accord at 0515 if sisters were defeated instead of escorted.
    sess.travel_to("loc.bmww.lake_king_court_0515")
    with pytest.raises(ValueError, match="escort_three_sisters_0415_first"):
        sess.resolve_lake_king_0515(approach="reunion_accord")
    sess.resolve_lake_king_0515(approach="combat_victory")

    sess.travel_to("loc.bmww.oldan_hold_0217")
    sess.attend_explorers_banquet_0217()
    assert sess.state.party_xp == 80_000

    # Slice 2 combat route
    sess.travel_to("loc.bmww.daur_anthar_0105")
    sess.resolve_daur_anthar_0105(approach="combat_victory")

    sess.travel_to("loc.bmww.oldan_hold_0217")
    sess.travel_to("loc.bmww.ruchill_burn_0616")
    _, dmg = sess.cross_ruchill_gorge_0616(has_flight=True)
    assert dmg == 0
    sess.resolve_ruchill_burn_0616(approach="combat_victory")

    sess.travel_to("loc.bmww.oldan_hold_0217")
    sess.travel_to("loc.bmww.black_dragon_fen_0214")
    sess.resolve_black_dragon_fen_0214(approach="both_victory")

    sess.travel_to("loc.bmww.oldan_hold_0217")
    sess.complete_arc_debrief_0217()
    assert sess.state.party_xp == 284_000


def test_ruchill_burn_50ft_gorge_falling_and_feather_fall():
    s_fall = WesternWildsSession(slice_unlocked=2)
    s_fall.travel_to("loc.bmww.ruchill_burn_0616")
    msg, dmg = s_fall.cross_ruchill_gorge_0616(best_athletics_or_acrobatics=1, roll_d20=5, has_feather_fall=False)
    assert 5 <= dmg <= 30, f"50-ft SRD 5.2 fall must deal 5d6 (5-30), got {dmg}"
    assert "50-ft" in msg

    s_ff = WesternWildsSession(slice_unlocked=2)
    s_ff.travel_to("loc.bmww.ruchill_burn_0616")
    msg_ff, dmg_ff = s_ff.cross_ruchill_gorge_0616(best_athletics_or_acrobatics=1, roll_d20=5, has_feather_fall=True)
    assert dmg_ff == 0
    assert "Feather Fall" in msg_ff
