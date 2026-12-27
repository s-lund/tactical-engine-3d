"""Deterministic state-machine & 28-day Lunar Calendar tests for Southern Frontier (L6–10)."""
from __future__ import annotations

import pytest

from adventure.k1_factions import BLACKMARSH_ALL_KNOWLEDGE, verify_knowledge
from adventure.southern_frontier_operations import SouthernFrontierSession


def test_southern_frontier_noncombat_full_route_reaches_200k_xp_and_lunar_rites():
    sess = SouthernFrontierSession.new_slice1(party_gp=1200, elapsed_rounds=0)

    # 1518 Norbury Castle: brief Sir Dennis & audit Maracan's Jorvik dispatches.
    sess.brief_sir_dennis_1518()
    assert sess.state.dennis_briefed is True
    sess.audit_maracan_dispatches_1518()
    assert sess.state.maracan_dispatches_audited is True
    assert sess.state.party_xp == 16_000

    # Buy supplies & arm Fire-Ward Oil.
    sess.buy_norbury_supply("fire_ward_oil")
    sess.arm_tactical_prep("fire_ward_oil")
    assert sess.state.fire_ward_armed is True

    # 1217 Hill Giant Steading: scout + stampede livestock (noncombat parity).
    sess.travel_to("loc.bmsf.hill_giant_steading_1217")
    sess.scout_giant_steading_1217()
    sess.stampede_giant_steading_1217()
    assert sess.state.giants_1217_outcome == "herd_stampeded"
    assert sess.state.party_xp == 38_000

    # 1306 Smuggler Fishing Isles: survey + Channel Truce (grants Tide Chart + Silvered Moon-Oil).
    sess.travel_to("loc.bmsf.smuggler_isles_1306")
    sess.survey_smuggler_isles_1306()
    sess.broker_smuggler_charter_1306("channel_truce")
    assert sess.state.smuggler_tide_chart_owned is True
    assert sess.state.party_xp == 60_000

    # Return to 1518 Norbury & seal Slice 1 Charter (+20,000 XP -> exact 80,000 XP L6->L8!).
    sess.travel_to("loc.bmsf.norbury_castle_1518")
    sess.seal_slice1_charter_1518()
    assert sess.state.slice2_unlocked is True
    assert sess.state.party_xp == 80_000

    # Slice 2: 1014 Chimera Island (peat-smoke noncombat salvage).
    sess.travel_to("loc.bmsf.chimera_island_1014")
    sess.observe_chimera_island_1014()
    sess.smoke_salvage_chimera_1014()
    assert sess.state.party_xp == 118_000

    # 1609 Shelleater Kobold Clans (arbitrate 6-clan feud).
    sess.travel_to("loc.bmsf.shelleater_clans_1609")
    sess.scout_shelleater_clans_1609()
    sess.arbitrate_shelleater_clans_1609()
    assert sess.state.party_xp == 152_000

    # 1709 Full-Moon Weretiger Monolith: examine stone (links to 1309), wait for Full Moon, watch rites, accord!
    sess.travel_to("loc.bmsf.weretiger_monolith_1709")
    sess.examine_monolith_stone_1709()
    assert sess.state.monolith_1709_mountain_link_verified is True

    # Before Full Moon, watching rites is refused deterministically.
    if not sess.lunar().is_full_moon:
        with pytest.raises(ValueError, match="monolith_rites_require_full_moon"):
            sess.watch_full_moon_rites_1709()
        sess.wait_for_full_moon_1709()
    assert sess.lunar().is_full_moon is True

    sess.watch_full_moon_rites_1709()
    assert sess.state.monolith_1709_rites_watched is True
    sess.parley_monolith_accord_1709()
    assert sess.state.monolith_1709_outcome == "monolith_accord"
    assert sess.state.viz_ledger.total_viz == 3
    assert sess.state.party_xp == 186_000

    # Final debrief at 1518 Norbury (+14,000 XP -> exact 200,000 party XP L6->L10!).
    sess.travel_to("loc.bmsf.norbury_castle_1518")
    sess.debrief_southern_frontier_1518()
    assert sess.state.arc_debriefed is True
    assert sess.state.party_xp == 200_000

    # Snapshot round-trip preserves exact state.
    raw = sess.dump_snapshot_json()
    restored = SouthernFrontierSession.from_snapshot_json(raw)
    assert restored.state == sess.state


def test_southern_frontier_combat_route_matches_exact_200k_xp_parity():
    sess = SouthernFrontierSession.new_slice1(party_gp=1200)
    sess.audit_maracan_dispatches_1518()
    sess.record_giant_steading_victory_1217()
    sess.record_smuggler_raid_victory_1306()
    sess.seal_slice1_charter_1518()
    assert sess.state.party_xp == 80_000

    sess.record_chimera_victory_1014()
    sess.record_shelleater_victory_1609()
    sess.record_weretiger_victory_1709()
    assert sess.state.viz_ledger.total_viz == 3
    sess.debrief_southern_frontier_1518()
    assert sess.state.party_xp == 200_000


def test_southern_frontier_cross_arc_1316_maracan_and_1309_mountain_stone_recognition():
    sess = SouthernFrontierSession.new_slice1(party_gp=1000)
    # Seed Borders Slice 2 Maracan propaganda fact and Dragon Mountain 1309 fact.
    verify_knowledge(
        sess.state.k1_factions,
        knowledge_id="fact.bm.1316.maracan_propaganda",
        declarations=BLACKMARSH_ALL_KNOWLEDGE,
        evidence_note="Verified in Borders Slice 2.",
        current_round=0,
    )
    verify_knowledge(
        sess.state.k1_factions,
        knowledge_id="fact.bmdm.1309_mountain_viz_and_ward",
        declarations=BLACKMARSH_ALL_KNOWLEDGE,
        evidence_note="Visited 1309 Mountain That Fell.",
        current_round=0,
    )
    msg_dennis = sess.brief_sir_dennis_1518()
    assert sess.state.maracan_cross_arc_corroborated is True
    assert "Borders dossier" in msg_dennis

    sess.state.slice2_unlocked = True
    sess.travel_to("loc.bmsf.weretiger_monolith_1709")
    msg_stone = sess.examine_monolith_stone_1709()
    assert "Having climbed The Mountain That Fell" in msg_stone
    assert sess.state.monolith_1709_mountain_link_verified is True
