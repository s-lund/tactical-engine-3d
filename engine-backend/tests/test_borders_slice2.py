"""End-to-end backend tests for Blackmarsh Borders Slice 2 (`0309`, `0107`, `1316`).

Verifies every expectation in `docs/adventures/blackmarsh/borders/slice2-expectations.json`:
- Standalone L6 entry AND seamless Slice 1 -> Slice 2 Schema-13 snapshot handoff (52,000 XP / 1,100 gp combined)
- Dormant trigger-on-hook `clock.bm.0107.sigrun_march`
- 0309 Bright Empire Keep: Ochre Jelly SRD 5.2 Split (Slashing/Lightning vs Bludgeoning), Black Pudding
  Corrosive Form (-1 weapon, destroyed at -5) + Dissolving Pseudopod (-1 armor, destroyed at AC 10) +
  Mending repair of non-destroyed gear and refusal of destroyed gear
- 0107 Sigrun's Brigand March: 3-stage bounded skirmishes (<=5 enemies/fight, never 115), Ranger cordial+
  opening ambush bonus, Stage 2 stealth/oil sabotage, Stage 3 Sigrun parley/surrender, and fail-forward
  Blackoak outer palisade defense when the 3-day clock expires
- 1316 Jorvik & Lord Maracan: Evidence-backed counter-briefing to Grand Kingdom envoy Master Corin,
  pragmatic Cold-Peace Trade Accord, Manor Court Confrontation, non-blocking Jorvik Market K1 pricing,
  and strict false-rumor protection (`rumor.bm.10`, `rumor.bm.13`)
"""
from __future__ import annotations

import pytest

from adventure.borders_operations import (
    BordersSlice1Session,
    BordersSlice2Session,
    load_slice2_fixture,
)
from adventure.k1_factions import (
    BLACKMARSH_BORDERS_KNOWLEDGE,
    standing_tier,
    verify_knowledge,
)
from adventure.k3_travel import ROUNDS_PER_DAY


def test_slice2_fixture_validation_and_dormant_clock():
    fixture, catalog = load_slice2_fixture()
    assert fixture.optional_entry is True
    assert fixture.entry_level_band == [6, 7]
    assert catalog.id == "blackmarsh_borders_slice2"
    assert fixture.reward_review["total_full_route_xp"] == 32_000
    assert fixture.reward_review["total_full_route_gp"] == 700

    session = BordersSlice2Session(party_gp=150)
    assert session.state.location == "loc.bmb1.blackoak_gate"
    assert session.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "dormant"
    # Advancing time while dormant must NOT tick the clock (Grill Q2).
    session.advance_time(ROUNDS_PER_DAY * 2)
    assert session.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "dormant"
    assert session.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].elapsed_rounds == 0


def test_slice2_full_32000xp_route_oozes_mending_sigrun_and_jorvik_evidence():
    session = BordersSlice2Session(party_gp=150, seed=107)

    # 1) 0309 Ruined Wizard's Keep: plaque + Ochre Jelly (Slashing triggers Split) + Black Pudding + Mending.
    session.travel_regional("leg.bm.0407_to_0309")
    assert "Bright Empire" in session.current_description()
    plaque = session.inspect_keep_plaque()
    assert "Mending" in plaque
    assert session.state.party_xp == 1_000

    session.move_local("loc.bmb2.keep_alembic_wing")
    oj_res = session.resolve_ochre_jelly_encounter(primary_damage_type="slashing")
    assert oj_res["split_occurred"] is True
    assert oj_res["split_children"] == 2
    assert oj_res["child_hp"] == 26  # SRD 5.2 p. 309: 52 // 2
    assert "dried ochre smears" in session.current_description()

    session.move_local("loc.bmb2.keep_great_hall")
    bp_res = session.resolve_black_pudding_encounter(
        split_damage_type="bludgeoning",
        melee_nonmagical_hits=2,
        pseudopod_hits_on_armor=2,
        weapon_id="longsword",
        armor_id="chain_mail",
        armor_base_ac=16,
    )
    assert bp_res["split_occurred"] is False
    assert bp_res["weapon_penalty"] == -2 and bp_res["weapon_destroyed"] is False
    assert bp_res["armor_ac"] == 14 and bp_res["armor_destroyed"] is False
    assert "Bright Empire containment ledger" in session.current_description()

    # Mending restores both corroded non-destroyed items cleanly (SRD 5.2 pp. 262-263).
    mended = session.cast_mending_on_gear(weapon_id="longsword", armor_id="chain_mail")
    assert mended == {"longsword": True, "chain_mail": True}
    assert session.state.corroded_weapons["longsword"].attack_penalty == 0
    assert session.state.corroded_armors["chain_mail"].effective_ac == 16

    # Return to Blackoak Hall and settle 0309 bounty (total 0309 = 9,000 XP / 300 gp).
    session.move_local("loc.bmb2.keep_alembic_wing")
    session.move_local("loc.bmb2.keep_portico")
    session.travel_regional("leg.bm.0407_to_0309", reverse=True)
    session.move_local("loc.bmb1.blackoak_hall")
    ooze_pay = session.settle_ooze_bounty()
    assert ooze_pay["xp"] == 2_000 and ooze_pay["gp"] == 150
    assert session.state.party_xp == 9_000
    assert standing_tier(session.state.k1_factions, "faction.bm.rangers") == "cordial"

    # 2) 0107 Sigrun's Brigand March: 3 bounded stages (<=5 enemies), sabotage + surrender parley.
    dispatch = session.accept_sigrun_dispatch()
    assert "one hundred fifteen brigands" in dispatch
    assert session.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "active"

    session.move_local("loc.bmb1.blackoak_gate")
    session.travel_regional("leg.bm.0407_to_0107")
    s1 = session.resolve_sigrun_stage1_vanguard()
    assert s1["tactical_enemies"] == 5
    assert s1["enemy_surprised_by_rangers"] is True  # cordial Ranger standing bonus

    session.move_local("loc.bmb2.march_baggage")
    s2 = session.resolve_sigrun_stage2_baggage(method="sabotage", stealth_total=16)
    assert s2["tactical_enemies"] == 0
    assert s2["xp"] == 3_500
    assert "burning supply wagons" in session.current_description()

    session.move_local("loc.bmb2.march_command")
    s3 = session.resolve_sigrun_stage3_command(method="parley_surrender", captains_down=True)
    assert s3["tactical_enemies"] == 3
    assert s3["clock_status"] == "resolved"
    assert s3["force_resolved"] is True
    assert "yield my blade" in s3["dialogue"]

    session.move_local("loc.bmb2.march_baggage")
    session.move_local("loc.bmb2.march_ridge")
    session.travel_regional("leg.bm.0407_to_0107", reverse=True)
    session.move_local("loc.bmb1.blackoak_hall")
    sigrun_pay = session.settle_sigrun_bounty()
    assert sigrun_pay["xp"] == 3_500 and sigrun_pay["gp"] == 250
    assert standing_tier(session.state.k1_factions, "faction.bm.rangers") == "allied"
    assert session.state.party_xp == 24_000

    # 3) 1316 Jorvik & Lord Maracan: Evidence counter-briefing + non-blocking Market + false rumors guarded.
    session.move_local("loc.bmb1.blackoak_gate")
    session.travel_regional("leg.bm.0913_to_0407", reverse=True)
    session.travel_regional("leg.bm.0913_to_1316")
    session.move_local("loc.bmb2.jorvik_market")
    corin_q = session.inspect_jorvik_market()
    assert "signed facts" in corin_q

    # False rumors remain strictly unverifiable even in Jorvik.
    with pytest.raises(ValueError, match="cannot_verify_false_rumor"):
        verify_knowledge(
            session.state.k1_factions,
            knowledge_id="rumor.bm.13",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="Maracan hearsay",
            current_round=session.state.elapsed_rounds,
        )

    brief = session.brief_grand_kingdom_envoy()
    assert brief["resolution"] == "evidence"
    assert brief["xp"] == 6_500 and brief["gp"] == 150
    assert standing_tier(session.state.k1_factions, "faction.bm.grand_kingdom") == "cordial"
    assert standing_tier(session.state.k1_factions, "faction.bm.jorvik") == "wary"

    # Jorvik Market stays open even when Jorvik is wary (1.15x multiplier, never hard-locked).
    purchase = session.buy_jorvik_market_item("offer.jorvik.rations_3d")
    assert purchase["paid_gp"] == 12  # 10 gp * 1.15 rounded up/nearest -> 12

    # Exact Slice 2 full-route budget: 32,000 party XP / 700 gp gross (+150 start - 12 purchase = 838 gp).
    assert session.state.party_xp == 32_000
    assert session.state.party_gp == 150 + 700 - 12

    # Mutually exclusive Jorvik endings and duplicate claims fail loudly.
    session.move_local("loc.bmb2.jorvik_manor")
    with pytest.raises(ValueError, match="jorvik_already_resolved"):
        session.negotiate_maracan_accord()

    # Schema-13 JSON snapshot round-trip persistence.
    restored = BordersSlice2Session.from_snapshot_json(session.to_snapshot_json())
    assert restored.state.party_xp == 32_000
    assert restored.state.jorvik_resolution == "evidence"
    assert restored.state.k3_travel.large_forces["force.bm.0107.sigrun"].resolved is True


def test_slice2_destroyed_gear_refuses_mending_and_clock_expiry_fail_forward():
    session = BordersSlice2Session(party_gp=150, seed=9)

    # Destroyed gear (-5 weapon / AC 10 armor) cannot be mended per SRD 5.2 pp. 262-263.
    session.travel_regional("leg.bm.0407_to_0309")
    session.move_local("loc.bmb2.keep_alembic_wing")
    oj_safe = session.resolve_ochre_jelly_encounter(primary_damage_type="bludgeoning")
    assert oj_safe["split_occurred"] is False
    session.move_local("loc.bmb2.keep_great_hall")
    bp_destroyed = session.resolve_black_pudding_encounter(
        melee_nonmagical_hits=5,
        pseudopod_hits_on_armor=6,
        weapon_id="greatsword",
        armor_id="chain_mail",
        armor_base_ac=16,
    )
    assert bp_destroyed["weapon_destroyed"] is True
    assert bp_destroyed["armor_destroyed"] is True
    assert session.cast_mending_on_gear(weapon_id="greatsword", armor_id="chain_mail") == {
        "greatsword": False,
        "chain_mail": False,
    }

    # Activate Sigrun's clock, let 3 full days elapse -> expires -> fail-forward palisade defense works!
    session.move_local("loc.bmb2.keep_alembic_wing")
    session.move_local("loc.bmb2.keep_portico")
    session.travel_regional("leg.bm.0407_to_0309", reverse=True)
    session.move_local("loc.bmb1.blackoak_hall")
    session.accept_sigrun_dispatch()
    transitions, _ = session.advance_time(ROUNDS_PER_DAY * 3)
    assert any("expired" in t for t in transitions)
    assert session.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "expired"

    session.move_local("loc.bmb1.blackoak_gate")
    palisade = session.resolve_blackoak_palisade_defense()
    assert palisade["outcome"] == "palisade_repelled"
    assert palisade["xp"] == 5_000 and palisade["gp"] == 150
    assert session.state.k3_travel.large_forces["force.bm.0107.sigrun"].resolved is True


def test_slice2_alternate_jorvik_endings_and_slice1_handoff():
    # A) Cold-Peace Trade Accord at 1316 earns cordial Jorvik discount (0.90x).
    s_accord = BordersSlice2Session(party_gp=150)
    s_accord.travel_regional("leg.bm.0913_to_0407", reverse=True)
    s_accord.travel_regional("leg.bm.0913_to_1316")
    s_accord.move_local("loc.bmb2.jorvik_market")
    s_accord.move_local("loc.bmb2.jorvik_manor")
    res_accord = s_accord.negotiate_maracan_accord()
    assert res_accord["resolution"] == "accord" and res_accord["xp"] == 5_000
    assert standing_tier(s_accord.state.k1_factions, "faction.bm.jorvik") == "cordial"
    s_accord.move_local("loc.bmb2.jorvik_market")
    buy = s_accord.buy_jorvik_market_item("offer.jorvik.rations_3d")
    assert buy["paid_gp"] == 9  # 10% cordial Jorvik discount

    # B) Manor Court Confrontation at 1316 (4 bounded foes) + Slice 1 snapshot handoff continuity.
    s1 = BordersSlice1Session(party_gp=100)
    s1.state.party_xp = 20_000
    s2 = BordersSlice2Session.from_slice1_snapshot(s1.dump_snapshot_json())
    assert s2.state.party_xp == 20_000
    assert s2.state.party_gp == 100
    s2.travel_regional("leg.bm.0913_to_0407", reverse=True)
    s2.travel_regional("leg.bm.0913_to_1316")
    s2.move_local("loc.bmb2.jorvik_market")
    s2.move_local("loc.bmb2.jorvik_manor")
    res_fight = s2.confront_maracan_retainers()
    assert res_fight["resolution"] == "confrontation"
    assert res_fight["tactical_enemies"] == 4
    assert res_fight["xp"] == 6_500
    assert s2.state.party_xp == 26_500
    assert "plate" in s2.state.salvage_pool["encounter.bmb2.maracan_court"]
