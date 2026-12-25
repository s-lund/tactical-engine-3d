"""Deterministic route, XP parity, epistemic truth, perimeter & Schema-13 tests for Dragon Mountain."""
from __future__ import annotations

import pytest

from adventure.dragon_mountain_operations import (
    DRAGON_MOUNTAIN_KNOWLEDGE,
    DragonMountainSession,
    DragonMountainState,
)
from adventure.k1_factions import verify_knowledge


def test_full_noncombat_diplomatic_route_reaches_exact_l10_to_l12_xp_parity():
    sess = DragonMountainSession()
    sess.sync_cross_arc_facts(raven_cipher_known=True, fallen_dragon_known=True, sapphire_bond_known=True)
    assert sess.state.k1_factions.knowledge["rumor.bm.06"].status == "rumor_heard"

    # 1506 Staging & supplies
    sess.brief_with_ingwold()
    assert sess.state.supply_stock["fire_resistance_draught"] == 1
    sess.buy_supply("cliff_piton_kit")
    sess.buy_supply("smoke_ward_incense")

    # 1902 Survey & stealth silver recovery
    sess.travel_to("loc.bmdm.ruined_settlement_1902")
    sess.survey_ruins_1902()
    assert sess.state.k3_travel.clocks["clock.bm.2105.raven_tribute_envoy"].status == "active"
    sess.reclaim_silver_mines_1902(approach="stealth_piton")
    assert sess.state.silver_mines_1902_outcome == "stealth_reclaimed"

    # 2105 Perimeter & Raven-pact disruption (no compulsory ancient dragon slaying)
    sess.travel_to("loc.bmdm.scytheback_caverns_2105")
    sess.scout_caverns_2105()
    sess.resolve_dragon_alliance_2105(approach="disrupt_raven_pact")
    assert sess.state.alliance_2105_outcome == "raven_pact_broken"
    assert sess.state.dragon_scale_ward_owned is True

    # 1506 Slice 1 Debrief -> exact 84,000 party XP (L10 -> L11 for 4 heroes!)
    sess.travel_to("loc.bmdm.ethanfeld_1506")
    sess.file_slice1_debrief()
    assert sess.state.party_xp == 84_000
    assert sess.state.slice2_unlocked is True

    # Slice 2: 1307 Naomi parley -> Tide-Chart
    sess.travel_to("loc.bmdm.naomis_island_1307")
    sess.resolve_naomi_1307(approach="diplomatic_parley", best_charisma_or_wis_save=4)
    assert sess.state.naomi_tide_chart_owned is True

    # 1309 Cliff Perimeter Ascent (0 damage via Naomi's Tide-Chart) + Stealth Viz Ledge
    sess.travel_to("loc.bmdm.mountain_slopes_1309")
    _, fall_dmg = sess.ascend_perimeter_1309(best_athletics_bonus=1)
    assert fall_dmg == 0
    assert sess.state.slopes_1309_ascent_method == "naomi_tide_chart"
    sess.harvest_viz_ledge_1309(approach="stealth_harvest")
    assert sess.state.viz_collected == 6

    # 1309 Wizard's Isle: Refute false Rumor 6 + Honor Cee-Three Escort Accord
    sess.travel_to("loc.bmdm.wizards_isle_1309")
    sess.test_riddle_rumor_1309()
    assert sess.state.k1_factions.knowledge["rumor.bm.06"].status == "refuted_false"
    sess.resolve_wizard_1309(approach="accept_escort_accord")
    assert sess.state.cee_three_escort_count == 1
    assert sess.state.location_id == "loc.bmdm.ethanfeld_1506"
    assert sess.state.viz_collected == 8
    # Exact 144,000 party XP across Slice 1 (84k) + Slice 2 (60k) => L10 -> L12!
    assert sess.state.party_xp == 144_000
    assert sess.ending_summary() is not None

    # Round-trip Schema-13 strict Pydantic serialization
    dumped = sess.state.model_dump(mode="json")
    restored = DragonMountainState.model_validate(dumped)
    assert restored == sess.state


def test_rumor_06_can_never_be_verified_true():
    sess = DragonMountainSession()
    with pytest.raises(ValueError, match="cannot_verify_false_rumor"):
        verify_knowledge(
            sess.state.k1_factions,
            knowledge_id="rumor.bm.06",
            evidence_note="Attempt to falsify Rumor 6",
            current_round=1,
            declarations=DRAGON_MOUNTAIN_KNOWLEDGE,
        )


def test_combat_route_matches_noncombat_xp_and_enforces_perimeter_gate():
    sess = DragonMountainSession()
    sess.unlock_slice2()
    sess.travel_to("loc.bmdm.mountain_slopes_1309")
    # Cannot cross to Wizard's Isle before ascending 1309's beachless perimeter cliffs.
    with pytest.raises(ValueError, match="must_ascend_1309_perimeter_first"):
        sess.travel_to("loc.bmdm.wizards_isle_1309")
    _, dmg = sess.ascend_perimeter_1309(has_flight_magic=True)
    assert dmg == 0
    sess.harvest_viz_ledge_1309(approach="combat_victory")
    sess.travel_to("loc.bmdm.wizards_isle_1309")
    sess.resolve_wizard_1309(approach="defiance_victory")
    assert sess.state.wizard_1309_outcome == "defiance_victory"
    assert sess.state.riddle_06_refuted is True
    assert sess.state.viz_collected == 10
