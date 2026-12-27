"""Deterministic operations & XP/parity tests for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9)."""
from __future__ import annotations

import pytest

from adventure.greywoods_shire_operations import GreywoodsShireSession
from adventure.k1_factions import is_factual_gate_satisfied, is_rumor_refuted


def test_greywoods_shire_noncombat_full_route_l5_to_l9_exact_xp_and_rumors():
    sess = GreywoodsShireSession.new_slice1(party_gp=900)
    assert sess.state.location_id == "loc.bmgw.greenton_sack_0610"

    # Slice 1: Greenton & Sack Market -> Strangeholms -> Ashdown -> Warrant
    sess.brief_greenton_0610()
    sess.mediate_sack_market_0610()
    sess.travel_to("loc.bmgw.strangeholms_0409")
    sess.consult_holbein_0409()
    assert sess.state.holbein_painting_status == "requested"
    sess.seal_strangeholms_seepage_0409()
    sess.travel_to("loc.bmgw.ashdown_0608")
    sess.brief_ashdown_0608()
    sess.muster_ashdown_watch_0608()
    assert sess.state.supply_stock.get("ashdown_antivenom", 0) >= 1
    sess.travel_to("loc.bmgw.greenton_sack_0610")
    sess.seal_slice1_warrant_0610()

    # Exact Slice 1 XP budget: 18,000 + 16,000 + 16,000 + 16,000 = 66,000 party XP (L5->L7)
    assert sess.state.party_xp == 66_000
    assert sess.state.slice2_unlocked is True

    # Slice 2: Stardell Falls (Towers <-> Temple Behind Falls, Rumor 04 refuted, +3 Viz)
    sess.travel_to("loc.bmgw.stardell_falls_0804")
    sess.audience_stardell_court_0804()
    assert is_rumor_refuted(sess.state.k1_factions, "rumor.bm.04")
    sess.toggle_stardell_view_0804("temple_behind_falls")
    assert sess.state.stardell_view == "temple_behind_falls"
    sess.claim_silvanus_zenith_blessing_0804()
    assert sess.state.holbein_painting_status == "sketched_at_falls"
    assert sess.state.supply_stock.get("stardell_viz_flask", 0) >= 1
    sess.toggle_stardell_view_0804("towers_and_falls")
    sess.seal_stardell_viz_pact_0804()
    assert sess.state.viz_ledger.total_viz == 3

    # 0605 Planar Fire Breach (closes Rumor 03 TRUE, +2 Viz -> 5 total)
    sess.travel_to("loc.bmgw.planar_fire_breach_0605")
    sess.scout_planar_breach_0605()
    assert is_factual_gate_satisfied(sess.state.k1_factions, "rumor.bm.03")
    sess.seal_planar_breach_sluice_0605()
    assert sess.state.viz_ledger.total_viz == 5

    # 0302 Rednut River Snake Dens
    sess.travel_to("loc.bmgw.rednut_snake_dens_0302")
    sess.survey_rednut_dens_0302()
    sess.guide_rednut_convoy_0302()

    # Deliver Holbein's Stardell Falls painting sketches & seal chronicle
    sess.travel_to("loc.bmgw.stardell_falls_0804")
    sess.debrief_greywoods_shire()
    assert sess.state.party_xp == 166_000  # Exact L5 -> L9 party XP!

    sess.travel_to("loc.bmgw.ashdown_0608")
    sess.travel_to("loc.bmgw.strangeholms_0409")
    gp_before = sess.state.party_gp
    sess.deliver_holbein_stardell_sketches_0409()
    assert sess.state.holbein_painting_status == "delivered"
    assert sess.state.party_gp == gp_before + 150


def test_greywoods_shire_combat_path_exact_xp_parity_and_snapshot_roundtrip():
    sess = GreywoodsShireSession.new_slice1(party_gp=900)
    sess.record_sack_combat_victory_0610()
    sess.travel_to("loc.bmgw.strangeholms_0409")
    sess.record_strangeholms_ooze_victory_0409()
    sess.travel_to("loc.bmgw.ashdown_0608")
    sess.record_ashdown_creek_victory_0608()
    sess.travel_to("loc.bmgw.greenton_sack_0610")
    sess.seal_slice1_warrant_0610()
    assert sess.state.party_xp == 66_000

    sess.travel_to("loc.bmgw.stardell_falls_0804")
    sess.audience_stardell_court_0804()
    sess.seal_stardell_viz_pact_0804()
    sess.travel_to("loc.bmgw.planar_fire_breach_0605")
    sess.record_planar_breach_victory_0605()
    assert is_factual_gate_satisfied(sess.state.k1_factions, "rumor.bm.03")
    sess.travel_to("loc.bmgw.rednut_snake_dens_0302")
    sess.record_rednut_brood_victory_0302()
    sess.travel_to("loc.bmgw.stardell_falls_0804")
    sess.debrief_greywoods_shire()
    assert sess.state.party_xp == 166_000
    assert sess.state.viz_ledger.total_viz == 5

    # Roundtrip strict JSON serialization
    raw = sess.dump_snapshot_json()
    restored = GreywoodsShireSession.from_snapshot_json(raw)
    assert restored.state == sess.state


def test_greywoods_shire_supplies_and_guards():
    sess = GreywoodsShireSession.new_slice1(party_gp=500)
    with pytest.raises(ValueError, match="greywoods_shire_slice2_locked"):
        sess.travel_to("loc.bmgw.stardell_falls_0804")
    sess.buy_shire_supply("stardell_viz_flask")
    assert sess.state.supply_stock["stardell_viz_flask"] == 1
    sess.arm_tactical_prep("stardell_viz_flask")
    assert sess.state.viz_flask_armed is True
    assert sess.state.supply_stock["stardell_viz_flask"] == 0
