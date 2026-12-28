"""Deterministic state-machine tests for Blackmarsh — Northeast Wilds & Crimson Hills (L7–11).

Verifies:
- Exact L7→L9 Slice 1 (100,000 party XP) and L9→L11 Slice 2 (148,000 party XP; 248,000 total)
  with 100% combat vs. noncombat XP parity across all 4 hexes (2306, 2203, 2201, 2401).
- Strict refutation of Rumor 18 (FALSE: orc spectres haunting the Crimson Hills) — never verified_true.
- Direct reuse of adventure/lunar_calendar.py at 2201 Cursed Black-Stone Castle (Full-Moon gate).
- Exact 1-in-20 ant-egg Viz math (60 eggs -> +3 Shared Viz) plus +2 Viz at 2201 & +2 Viz at 2401 Cube
  (+7 Shared Viz total into VizLedger).
- Cross-arc recognition of Raven 2207 Suduk alliance, 1807 Raven cipher, and 1309/1709 star-fallen stone.
"""
from __future__ import annotations

import pytest

from adventure.k1_factions import (
    KnowledgeEntry,
    is_factual_gate_satisfied,
    is_rumor_refuted,
    verify_knowledge,
)
from adventure.northeast_wilds_operations import (
    ANT_EGG_CLUTCH_SIZE,
    ANT_EGGS_PER_VIZ,
    NORTHEAST_WILDS_KNOWLEDGE,
    NortheastWildsSession,
)
from adventure.progression import XP_TO_LEVEL


def test_northeast_wilds_full_noncombat_journey_xp_viz_lunar_and_rumor18() -> None:
    sess = NortheastWildsSession.new_slice1(party_gp=1200, elapsed_rounds=0)

    # Slice 1: 2306 Crimson Hills — scout & strictly refute Rumor 18 (FALSE)
    msg_scout = sess.scout_crimson_ravine_2306()
    assert "Rumor 18 (FALSE)" in msg_scout
    assert sess.state.rumor18_refuted is True
    assert is_rumor_refuted(sess.state.k1_factions, "rumor.bm.18")
    assert not is_factual_gate_satisfied(sess.state.k1_factions, "rumor.bm.18")
    with pytest.raises(ValueError, match="cannot_verify_false_rumor"):
        verify_knowledge(
            sess.state.k1_factions,
            knowledge_id="rumor.bm.18",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note="invalid attempt",
            current_round=0,
        )

    # Outfitter purchase & parley rescue of 15 Taldane berserkers
    sess.buy_field_supply("pixie_honey_bells")
    sess.buy_field_supply("silvered_moon_salts")
    sess.parley_ravine_escape_2306()
    assert sess.state.ravine_2306_outcome == "parley_relieved"
    assert sess.state.party_xp == 50_000

    # 2203 Pixie Village — social/riddle truce earns Pixie Pollen-Musk & 2201 Raven lore
    sess.travel_to("loc.bmnw.pixie_village_2203")
    sess.observe_pixie_village_2203()
    sess.play_pixie_riddles_2203()
    assert sess.state.pixie_2203_outcome == "riddle_truce"
    assert sess.state.pixie_pollen_musk_owned is True
    assert sess.state.pixie_2201_lore_heard is True
    assert sess.state.party_xp == 86_000

    # Slice 2 locked until March Warrant sealed back at 2306
    with pytest.raises(ValueError, match="northeast_wilds_slice2_locked"):
        sess.travel_to("loc.bmnw.black_stone_castle_2201")

    sess.travel_to("loc.bmnw.crimson_hills_2306")
    sess.seal_slice1_warrant_2306()
    assert sess.state.slice2_unlocked is True
    assert sess.state.party_xp == 100_000  # Exact L7->L9 (+25,000/hero × 4)
    assert (XP_TO_LEVEL[9] - XP_TO_LEVEL[7]) * 4 == 100_000

    # Slice 2: 2201 Cursed Black-Stone Castle — Lunar Calendar gate
    sess.travel_to("loc.bmnw.black_stone_castle_2201")
    sess.inspect_black_stone_castle_2201()
    assert sess.state.castle_2201_raven_log_recovered is True
    assert sess.state.castle_2201_stone_linked is True
    assert not sess.lunar().is_full_moon
    with pytest.raises(ValueError, match="full_moon_required_at_black_stone_castle_2201"):
        sess.consecrate_black_stone_castle_2201()

    sess.wait_for_full_moon_2201()
    assert sess.lunar().is_full_moon is True
    assert len(sess.state.castle_2201_full_moon_cycles_witnessed) == 1
    sess.consecrate_black_stone_castle_2201()
    assert sess.state.castle_2201_outcome == "consecrated_banished"
    assert sess.state.viz_ledger.total_viz == 2

    # 2401 Giant Ant Warrens & Buried 10'×10'×10' Cube
    sess.travel_to("loc.bmnw.ant_warrens_2401")
    with pytest.raises(ValueError, match="survey_ant_warrens_before_entering_queens_chamber"):
        sess.toggle_warren_view_2401("queens_chamber")
    sess.survey_ant_warrens_2401()
    sess.toggle_warren_view_2401("queens_chamber")
    assert sess.state.warren_view == "queens_chamber"
    sess.cull_ant_eggs_pollen_2401()
    assert sess.state.warrens_2401_eggs_sorted == ANT_EGG_CLUTCH_SIZE
    assert sess.state.warrens_2401_egg_viz_yielded == ANT_EGG_CLUTCH_SIZE // ANT_EGGS_PER_VIZ == 3
    assert sess.state.viz_ledger.total_viz == 5

    sess.assay_buried_cube_sealed_2401()
    assert sess.state.cube_2401_outcome == "sealed_assayed"
    assert sess.state.viz_ledger.total_viz == 7

    # Final Chronicle Debrief back at 2306
    sess.travel_to("loc.bmnw.crimson_hills_2306")
    sess.debrief_northeast_wilds()
    assert sess.state.arc_debriefed is True
    assert sess.state.party_xp == 248_000  # Exact L7->L11 (+62,000/hero × 4)
    assert (XP_TO_LEVEL[11] - XP_TO_LEVEL[7]) * 4 == 248_000

    # Round-trip JSON persistence preserves every field identically
    restored = NortheastWildsSession.from_snapshot_json(sess.to_snapshot_json())
    assert restored.state == sess.state


def test_northeast_wilds_combat_route_matches_exact_xp_and_viz_parity() -> None:
    sess = NortheastWildsSession.new_slice1(party_gp=1200, elapsed_rounds=0)

    # Simulate cross-arc 1309/1807 knowledge present on ledger
    sess.state.k1_factions.knowledge["fact.bm.1807.scytheback_cipher"] = KnowledgeEntry(
        knowledge_id="fact.bm.1807.scytheback_cipher",
        status="verified_true",
        recorded_round=0,
    )
    sess.state.k1_factions.knowledge["fact.bmdm.1309_mountain_viz_and_ward"] = KnowledgeEntry(
        knowledge_id="fact.bmdm.1309_mountain_viz_and_ward",
        status="verified_true",
        recorded_round=0,
    )

    sess.record_ravine_combat_victory_2306()
    assert sess.state.rumor18_refuted is True
    sess.travel_to("loc.bmnw.pixie_village_2203")
    sess.record_pixie_combat_victory_2203()
    sess.travel_to("loc.bmnw.crimson_hills_2306")
    sess.seal_slice1_warrant_2306()
    assert sess.state.party_xp == 100_000

    sess.travel_to("loc.bmnw.black_stone_castle_2201")
    inspect_msg = sess.inspect_black_stone_castle_2201()
    assert "Autarch Elana" in inspect_msg
    assert "The Mountain That Fell" in inspect_msg
    sess.wait_for_full_moon_2201()
    sess.record_black_stone_combat_victory_2201()

    sess.travel_to("loc.bmnw.ant_warrens_2401")
    sess.record_ant_queen_victory_2401()
    sess.record_cube_sentinel_victory_2401()
    sess.travel_to("loc.bmnw.black_stone_castle_2201")
    sess.debrief_northeast_wilds()

    # Exact 100% XP & Shared Viz parity with noncombat path!
    assert sess.state.party_xp == 248_000
    assert sess.state.viz_ledger.total_viz == 7
    assert sess.state.cube_2401_outcome == "sentinel_defeated"
