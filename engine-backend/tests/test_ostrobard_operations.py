"""Deterministic state-machine tests for all 7 Ostrobard Heartland & Dragonbane hexes."""
from __future__ import annotations

import pytest

from adventure.k1_factions import is_factual_gate_satisfied, is_rumor_refuted, verify_knowledge
from adventure.ostrobard_operations import OSTROBARD_KNOWLEDGE, OstrobardSession


def test_rumor_epistemic_locks_and_banquet_0702_ledger() -> None:
    sess = OstrobardSession()
    assert sess.state.k1.knowledge["rumor.bm.05"].status == "rumor_heard"
    assert sess.state.k1.knowledge["rumor.bm.15"].status == "rumor_heard"
    assert sess.state.k1.knowledge["rumor.bm.20"].status == "rumor_heard"

    # Rumor 20 is strictly FALSE and must NEVER verify true!
    with pytest.raises(ValueError, match="cannot_verify_false_rumor"):
        verify_knowledge(
            sess.state.k1,
            knowledge_id="rumor.bm.20",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="attempted false elevation",
            current_round=0,
        )

    # Attending Duke Caedwine's banquet verifies Rumor 5 and recognizes 0702 Muncaester caravan ledger
    sess.attend_duke_banquet(tale_style="muncaester_ledger", has_0702_ledger=True)
    assert is_factual_gate_satisfied(sess.state.k1, "rumor.bm.05")
    assert sess.state.muncaester_ledger_presented is True
    assert sess.state.party_xp == 7_000
    assert sess.state.party_gp == 900  # 500 + 150 + 250

    # Refuting Rumor 20 marks it refuted_false cleanly
    sess.inquire_grand_tourney()
    assert is_rumor_refuted(sess.state.k1, "rumor.bm.20")
    assert sess.state.tourney_rumor_refuted is True
    assert sess.state.party_xp == 9_000


def test_all_seven_hexes_noncombat_and_combat_xp_parity() -> None:
    # Path A: Peaceful / tactical-prep route across all 7 hexes
    a = OstrobardSession()
    a.buy_supply("rednut_lure_basket")
    a.travel_to("loc.bmo.wedmor_1002")
    a.hear_wedmor_herders()
    assert a.state.k3.clocks["clock.bm.1103.centaur_rustlers"].status == "active"
    a.aid_wedmor_roundup()
    a.travel_to("loc.bmo.centaur_range_1103")
    a.resolve_centaurs_1103(mode="parley_grazing_accord")
    assert a.state.k3.clocks["clock.bm.1103.centaur_rustlers"].status == "resolved"
    a.travel_to("loc.bmo.wedmor_1002")
    a.settle_wedmor_herd()
    a.travel_to("loc.bmo.muncaester_1305")
    a.travel_to("loc.bmo.egberts_farm_1503")
    a.survey_egberts_farm()
    a.resolve_egberts_farm_1503(mode="lured_with_rednuts")
    assert is_factual_gate_satisfied(a.state.k1, "rumor.bm.15")

    a.unlock_slice2()
    a.travel_to("loc.bmo.camden_1302")
    a.brief_camden_mines()
    a.resolve_camden_mines_1302(mode="patrol_accord")
    a.forge_camden_cold_iron()
    a.travel_to("loc.bmo.ethanfeld_1506")
    a.consult_dragonbane_company()
    a.enlist_dragonbane_volley()
    a.travel_to("loc.bmo.roc_kill_1706")
    a.recon_charred_roc_1706()
    a.trigger_ridge_flare_1706()
    a.resolve_roc_kill_1706(mode="stealth_salvage")
    a.travel_to("loc.bmo.ethanfeld_1506")
    a.travel_to("loc.bmo.muncaester_1305")
    a.file_duke_debrief()

    # Path B: Combat-resolution parity route
    b = OstrobardSession()
    b.travel_to("loc.bmo.wedmor_1002")
    b.hear_wedmor_herders()
    b.aid_wedmor_roundup()
    b.travel_to("loc.bmo.centaur_range_1103")
    b.resolve_centaurs_1103(mode="vanguard_defeated")
    b.travel_to("loc.bmo.wedmor_1002")
    b.settle_wedmor_herd()
    b.travel_to("loc.bmo.egberts_farm_1503" if False else "loc.bmo.muncaester_1305")
    b.travel_to("loc.bmo.egberts_farm_1503")
    b.survey_egberts_farm()
    b.resolve_egberts_farm_1503(mode="flock_defeated")
    b.unlock_slice2()
    b.travel_to("loc.bmo.camden_1302")
    b.brief_camden_mines()
    b.resolve_camden_mines_1302(mode="mines_cleared_combat")
    b.forge_camden_cold_iron()
    b.travel_to("loc.bmo.ethanfeld_1506")
    b.consult_dragonbane_company()
    b.enlist_dragonbane_volley()
    b.travel_to("loc.bmo.roc_kill_1706")
    b.recon_charred_roc_1706()
    b.trigger_ridge_flare_1706()
    b.resolve_roc_kill_1706(mode="lone_roc_slain")
    b.travel_to("loc.bmo.ethanfeld_1506")
    b.travel_to("loc.bmo.muncaester_1305")
    b.file_duke_debrief()

    assert a.state.party_xp == b.state.party_xp
    assert len(set(a.state.visited_locations)) == 7

    # Schema-13 round-trip integrity
    reloaded = OstrobardSession.from_payload(a.export_schema13_payload())
    assert reloaded.export_schema13_payload() == a.export_schema13_payload()
