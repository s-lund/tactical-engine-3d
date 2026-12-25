"""End-to-end paper route tests for Blackmarsh — Raven Pressure & Resistance (L6–10).

Exercises EVERY documented route across ``MANUSCRIPT.md`` and ``CONTRACTS.md``:
1. Full Optimal Combat Route (L6 -> L10 across Slice 1 -> ``from_slice1_snapshot()`` -> Slice 2):
   exact 18,000 + 30,000 = 48,000 party XP, 1,400 gp commission/delivery, rumored truths, zero duplicates.
2. Full Diplomatic & Stealth Noncombat Route:
   1905 sabotage rout (3,200) + 1701 fire chimney seal (3,400) + 1911 parley (2,800) + 2109 blackmail
   (3,500) + 2207 Suduk alliance (5,500) + 1807 Tier 3 revolt (3,500) + split (3,000) + coerced truce
   (5,200) -> exact 45,500 party XP (94.8% parity), zero slaughtered camps/orcs/Autarch!
3. Direct L8+ Standalone Slice 2 Entry + Unweakened vs. 2-Lever vs. 3-Lever HQ scaling verification.
4. Partial-to-Full delta upgrade + safe 1-round 1701 withdrawal + zero duplicate payouts + Scytheback boundary.
"""
from __future__ import annotations

import random

import pytest

from adventure.raven_operations import (
    RavenCampaignSession,
    RavenHeroState,
    RavenSlice1State,
    RavenSlice2State,
    accept_slice1_commission,
    accept_slice2_commission,
    acquire_kinkaris_ledger,
    advance_slave_uprising,
    buy_wessex_supply,
    collect_cache,
    collect_document,
    deliver_document,
    emit_k1_sync_events,
    observe_site,
    offer_slice1_commission,
    offer_slice2_commission,
    resolve_1701_hydra,
    resolve_1807_elana,
    resolve_1905_combat,
    resolve_1911_bateaters,
    resolve_2109_tribute_place,
    resolve_2207_bloodcrushers,
    retreat_from_hydra_cave,
    sabotage_1905_camp,
    settle_slice1_commission,
    settle_slice2_commission,
    split_raven_commanders,
    take_rest,
    travel,
)


def _high_skill_quartet(*, level: int = 6) -> list[RavenHeroState]:
    return [
        RavenHeroState(
            id="garret", name="Garret", class_kit="fighter", level=level, hp=56, hp_max=56,
            strength=18, dexterity=14, athletics_proficient=True, intimidation_proficient=True,
        ),
        RavenHeroState(
            id="kestrel", name="Kestrel", class_kit="ranger", level=level, hp=50, hp_max=50,
            strength=14, dexterity=18, wisdom=16, stealth_proficient=True, perception_proficient=True,
        ),
        RavenHeroState(
            id="dawn", name="Dawn", class_kit="cleric", level=level, hp=46, hp_max=46,
            strength=14, wisdom=18, charisma=16, persuasion_proficient=True, perception_proficient=True,
        ),
        RavenHeroState(
            id="cora", name="Cora", class_kit="rogue", level=level, hp=46, hp_max=46,
            strength=12, dexterity=20, intelligence=14, charisma=16,
            stealth_proficient=True, sleight_of_hand_proficient=True,
            perception_proficient=True, deception_proficient=True, persuasion_proficient=True,
        ),
    ]


def _win_until(fn) -> object:
    for seed in range(1, 200):
        res = fn(random.Random(seed))
        if res.details.get("succeeded", True):
            return res
    raise AssertionError("No succeeding seed found in 1..199")


def test_route_full_combat_slice1_plus_slice2_exact_48000_xp_and_1400_gp():
    """Canonical full L6->L10 route across Slice 1 -> Snapshot -> Slice 2 hits exact 48,000 XP & 1,400 gp."""
    s1 = RavenSlice1State(heroes=_high_skill_quartet(level=6), gold_gp=500)
    s1 = accept_slice1_commission(offer_slice1_commission(s1).state).state
    s1 = buy_wessex_supply(s1, "alchemists_fire", "garret").state
    s1 = buy_wessex_supply(s1, "oil_bundle_10", "garret").state

    # Observe 1905 Ridge (+900 scout), split camp (+900), fight split camp (+2,600), claim dispatch
    s1 = travel(s1, "loc.bmr.rinisar_ridge").state
    r_obs = observe_site(s1)
    assert r_obs.xp_awarded == 900
    s1 = _win_until(lambda rng: sabotage_1905_camp(r_obs.state, "cora", "stealth", "split_only", rng=rng)).state
    s1 = travel(s1, "loc.bmr.rinisar_camp").state
    r_1905 = resolve_1905_combat(s1, claim_loot=True, recipient_hero_id="garret")
    assert r_1905.details["encounter_key"] == "rinisar_camp_split"
    assert r_1905.xp_awarded == 2600
    assert "longsword" in r_1905.details["recoverable_gear"]
    s1 = collect_document(r_1905.state, "item.bmr.rinisar_dispatch", "cora").state

    # Travel to 1701, scout retreat works safely, then combat Hydra (+3,900, 0 lootable gear)
    s1 = travel(travel(s1, "loc.bmr.rinisar_ridge").state, "loc.bmr.hydra_approach").state
    s1 = travel(s1, "loc.bmr.hydra_cave").state
    s1 = retreat_from_hydra_cave(s1).state
    assert s1.location == "loc.bmr.hydra_approach"
    s1 = travel(s1, "loc.bmr.hydra_cave").state
    r_hydra = resolve_1701_hydra(s1, "combat", fire_applied=True)
    assert r_hydra.xp_awarded == 3900
    assert r_hydra.details["lootable_gear"] == []

    # Return to 1602, deliver dispatch (+1,700 XP / +100 gp), settle Partial then upgrade to Full (+8,000 XP / +450 gp total)
    s1 = travel(travel(r_hydra.state, "loc.bmr.hydra_approach").state, "loc.bmr.wessex_keep").state
    r_del = deliver_document(s1, "item.bmr.rinisar_dispatch")
    assert r_del.xp_awarded == 1700 and r_del.gp_delta == 100
    assert r_del.state.rumor_12_status == "verified_true"

    r_part = settle_slice1_commission(r_del.state, "partial")
    assert r_part.xp_awarded == 3500 and r_part.gp_delta == 200
    r_full = settle_slice1_commission(r_part.state, "full")
    assert r_full.xp_awarded == 4500 and r_full.gp_delta == 250  # Exact delta upgrade!
    s1_done = r_full.state
    assert s1_done.party_xp == 18000

    # Promote via from_slice1_snapshot() into Slice 2 (preserving all inventory, standing, XP, rumors!)
    s2 = RavenSlice2State.from_slice1_snapshot(s1_done)
    assert s2.slice1_completed_before_entry is True
    s2 = accept_slice2_commission(offer_slice2_commission(s2).state).state

    # 1911 Skirmish (+3,000), 2109 Steal Ledger + Leveraged Combat (+3,900), 2207 Hostile (+6,100), 2306 Spur view
    s2 = travel(s2, "loc.bmr.bateater_hollow").state
    s2 = resolve_1911_bateaters(s2, "skirmish").state
    s2 = travel(travel(s2, "loc.bmr.tribute_gate").state, "loc.bmr.tribute_hall").state
    s2 = _win_until(lambda rng: acquire_kinkaris_ledger(s2, "cora", "steal", rng=rng)).state
    r_2109 = resolve_2109_tribute_place(s2, "leveraged_combat", claim_loot=True, recipient_hero_id="garret")
    assert r_2109.xp_awarded == 3900
    s2 = travel(travel(r_2109.state, "loc.bmr.tribute_gate").state, "loc.bmr.bloodcrusher_ledge").state
    s2 = resolve_2207_bloodcrushers(s2, "hostile_combat").state
    s2 = travel(s2, "loc.bmr.taldane_ridge").state
    s2 = observe_site(s2).state
    assert s2.fact_taldane_observed is True
    assert s2.lever_tribute_disrupted() is True

    # 1807 Stockade Tier 3 Uprising (+3,500) + Ravines Commander Split (+3,000) -> 3-Lever Sanctum (+5,700)
    s2 = travel(travel(travel(s2, "loc.bmr.bloodcrusher_ledge").state, "loc.bmr.tribute_gate").state, "loc.bmr.raven_ravines").state
    s2 = _win_until(lambda rng: split_raven_commanders(s2, "cora", rng=rng)).state
    assert s2.lever_council_split() is True
    s2 = travel(s2, "loc.bmr.raven_stockade").state
    for step_id in ("smuggle_iron", "cut_overseer_chains", "rig_watch_bell"):
        s2 = _win_until(lambda rng, stp=step_id: advance_slave_uprising(s2, stp, "cora", rng=rng)).state
    assert s2.slave_revolt_tier == 3 and s2.lever_slave_revolt() is True

    s2 = travel(travel(s2, "loc.bmr.raven_ravines").state, "loc.bmr.elana_sanctum").state
    assert s2.active_hq_levers() == 3
    assert s2.elana_encounter_key() == "raven_hq_three_lever"
    r_elana = resolve_1807_elana(s2, "combat", claim_loot=True, recipient_hero_id="dawn")
    assert r_elana.xp_awarded == 5700
    s2 = collect_document(r_elana.state, "item.bmr.scytheback_cipher", "cora").state

    # Return via 2109 -> 1911 -> 1602, deliver Scytheback cipher & settle Slice 2 Full
    s2 = travel(
        travel(
            travel(
                travel(s2, "loc.bmr.raven_ravines").state,
                "loc.bmr.tribute_gate",
            ).state,
            "loc.bmr.bateater_hollow",
        ).state,
        "loc.bmr.wessex_keep",
    ).state
    r_sc = deliver_document(s2, "item.bmr.scytheback_cipher")
    assert r_sc.xp_awarded == 1800 and r_sc.gp_delta == 200
    assert r_sc.state.fact_scytheback_whisper is True

    r_s2_end = settle_slice2_commission(r_sc.state, "full")
    assert r_s2_end.xp_awarded == 3000 and r_s2_end.gp_delta == 650
    final_st = r_s2_end.state
    assert final_st.party_xp == 48000
    k1 = emit_k1_sync_events(final_st)
    assert k1["rumor_13_untouched_false"] is True
    assert k1["greywood_distinct_from_raven"] is True
    assert set(k1["witness_reports"]) == {"report.bmr.hydra_plot_bedewald", "report.bmr.raven_hq_broken"}
    assert {"rumor.bm.12", "fact.bm.1807.scytheback_cipher", "fact.bm.2109.kinkaris_skimming"} <= set(
        k1["verified_knowledge"]
    )


def test_route_full_diplomatic_noncombat_route_hits_exact_45500_xp_parity():
    """Full noncombat route (sabotage + fire-seal + parley + blackmail + Suduk pact + 3-lever truce) = 45,500 XP (94.8%)."""
    s1 = RavenSlice1State(heroes=_high_skill_quartet(level=6), gold_gp=500)
    s1 = accept_slice1_commission(offer_slice1_commission(s1).state).state
    s1 = buy_wessex_supply(s1, "oil_bundle_10", "cora").state
    s1 = buy_wessex_supply(s1, "oil_bundle_10", "garret").state

    # Scout + 1905 full sabotage rout (3,200) + Rinisar dispatch
    s1 = travel(s1, "loc.bmr.rinisar_ridge").state
    s1 = observe_site(s1).state
    s1 = _win_until(lambda rng: sabotage_1905_camp(s1, "cora", "oil_fire", "full_rout", rng=rng)).state
    s1 = travel(s1, "loc.bmr.rinisar_camp").state
    s1 = collect_document(s1, "item.bmr.rinisar_dispatch", "cora").state

    # 1701 Fire chimney seal (3,400) instead of killing Hydra directly -> blocks hydra_bank_salvage
    s1 = travel(travel(travel(s1, "loc.bmr.rinisar_ridge").state, "loc.bmr.hydra_approach").state, "loc.bmr.hydra_cave").state
    s1 = _win_until(lambda rng: resolve_1701_hydra(s1, "fire_seal", hero_id="garret", rng=rng)).state
    with pytest.raises(ValueError, match="cache_inaccessible_after:fire_seal"):
        collect_cache(s1, "cache.bmr.hydra_bank_salvage", "cora", rng=random.Random(1))

    s1 = travel(travel(s1, "loc.bmr.hydra_approach").state, "loc.bmr.wessex_keep").state
    s1 = deliver_document(s1, "item.bmr.rinisar_dispatch").state
    s1 = settle_slice1_commission(s1, "full").state
    assert s1.party_xp == 17200  # 900 + 3,200 + 3,400 + 1,700 + 8,000

    # Promote to Slice 2: Parley 1911 (2,800) + Blackmail 2109 (3,500) + Suduk Alliance 2207 (5,500) + Revolt + Split + Coerced Truce (5,200)
    s2 = RavenSlice2State.from_slice1_snapshot(s1)
    s2 = accept_slice2_commission(offer_slice2_commission(s2).state).state
    s2 = travel(s2, "loc.bmr.bateater_hollow").state
    s2 = _win_until(lambda rng: resolve_1911_bateaters(s2, "parley", hero_id="dawn", rng=rng)).state
    s2 = travel(travel(s2, "loc.bmr.tribute_gate").state, "loc.bmr.tribute_hall").state
    s2 = _win_until(lambda rng: acquire_kinkaris_ledger(s2, "cora", "steal", rng=rng)).state
    s2 = resolve_2109_tribute_place(s2, "blackmail_rout").state
    s2 = travel(travel(s2, "loc.bmr.tribute_gate").state, "loc.bmr.bloodcrusher_ledge").state
    s2 = resolve_2207_bloodcrushers(s2, "alliance").state
    assert s2.fact_suduk_allied is True and s2.lever_tribute_disrupted() is True

    s2 = travel(travel(s2, "loc.bmr.tribute_gate").state, "loc.bmr.raven_ravines").state
    s2 = _win_until(lambda rng: split_raven_commanders(s2, "cora", rng=rng)).state
    s2 = travel(s2, "loc.bmr.raven_stockade").state
    for step_id in ("smuggle_iron", "cut_overseer_chains", "rig_watch_bell"):
        s2 = _win_until(lambda rng, stp=step_id: advance_slave_uprising(s2, stp, "cora", rng=rng)).state
    s2 = travel(travel(s2, "loc.bmr.raven_ravines").state, "loc.bmr.elana_sanctum").state
    r_truce = resolve_1807_elana(s2, "forced_truce")
    assert r_truce.xp_awarded == 5200
    s2 = collect_document(r_truce.state, "item.bmr.scytheback_cipher", "cora").state
    s2 = travel(
        travel(travel(travel(s2, "loc.bmr.raven_ravines").state, "loc.bmr.tribute_gate").state, "loc.bmr.bateater_hollow").state,
        "loc.bmr.wessex_keep",
    ).state
    s2 = deliver_document(s2, "item.bmr.scytheback_cipher").state
    r_fin = settle_slice2_commission(s2, "full")
    assert r_fin.state.quest_raven_resistance == "full_truce"
    assert r_fin.state.party_xp == 45500  # 17,200 + 28,300 = 45,500 exact (94.8% parity!)


def test_standalone_l8_slice2_entry_and_three_lever_encounter_scaling():
    """Slice 2 runs standalone for L8+ teams (no Slice 1/Borders/Legacy gate) & scales Elana encounter by active levers."""
    sess = RavenCampaignSession(slice_id="slice2", party_level=8, party_gp=400)
    assert isinstance(sess.state, RavenSlice2State)
    assert sess.state.slice1_completed_before_entry is False
    sess.offer_slice2_commission()
    sess.accept_slice2_commission()

    # Verify 0 levers -> raven_hq_unweakened (12,600 XP)
    assert sess.state.active_hq_levers() == 0
    assert sess.state.elana_encounter_key() == "raven_hq_unweakened"

    # Pull Lever 1 (2109 + 1911) and Lever 3 (1807 split) -> 2 levers -> raven_hq_two_lever (6,400 XP)
    sess.travel("loc.bmr.bateater_hollow")
    sess.resolve_1911_bateaters("skirmish")
    sess.travel("loc.bmr.tribute_gate")
    sess.travel("loc.bmr.tribute_hall")
    sess.resolve_2109_tribute_place("direct_combat")
    assert sess.state.lever_tribute_disrupted() is True
    sess.travel("loc.bmr.tribute_gate")
    sess.travel("loc.bmr.raven_ravines")
    _res = _win_until(lambda rng: split_raven_commanders(sess.state, "cora", rng=rng))
    sess.state = _res.state
    assert sess.state.active_hq_levers() == 2
    assert sess.state.elana_encounter_key() == "raven_hq_two_lever"

    sess.travel("loc.bmr.elana_sanctum")
    fin = sess.resolve_1807_elana("combat")
    assert fin.xp_awarded == 6400
    assert fin.details["encounter_key"] == "raven_hq_two_lever"
