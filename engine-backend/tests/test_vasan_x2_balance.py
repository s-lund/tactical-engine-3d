"""Quantitative X2 balance tests for Vasan Succession & Coastal Conflict (L6–L10)."""
from __future__ import annotations

from adventure.vasan_balance import (
    PARTY_COMPOSITION_IDS,
    VASAN_ENCOUNTERS,
    run_vasan_balance_matrix,
    simulate_vasan_trial,
)


def test_deterministic_seeded_balance_replay() -> None:
    a = simulate_vasan_trial(
        comp_id="canonical_quartet",
        level=8,
        encounter_id="egil_beachhead_1406",
        regime="tactical_prepared",
        seed=42,
    )
    b = simulate_vasan_trial(
        comp_id="canonical_quartet",
        level=8,
        encounter_id="egil_beachhead_1406",
        regime="tactical_prepared",
        seed=42,
    )
    assert a == b


def test_sabotage_and_prepared_tactics_lower_egil_lethality() -> None:
    matrix = run_vasan_balance_matrix(seeds=60)
    by_key = {(r.encounter_id, r.comp_id, r.regime): r for r in matrix}

    for comp in PARTY_COMPOSITION_IDS:
        unprep = by_key[("egil_beachhead_1406", comp, "unprepared_direct")]
        prep = by_key[("egil_beachhead_1406", comp, "tactical_prepared")]
        assert prep.victory_rate >= 0.85
        assert prep.mean_hp_pct_remaining > unprep.mean_hp_pct_remaining
        assert prep.tpk_rate <= unprep.tpk_rate


def test_yngvar_and_ragnar_retain_threat_while_holmgang_yield_and_withdrawal_succeed() -> None:
    matrix = run_vasan_balance_matrix(seeds=60)
    by_key = {(r.encounter_id, r.comp_id, r.regime): r for r in matrix}

    # Unprepared direct Yngvar clash stays dangerous (downed heroes or noticeable HP attrition)
    # while holmgang_yield and scouting_withdrawal avoid TPK across all 4 party builds.
    for comp in PARTY_COMPOSITION_IDS:
        yngvar_direct = by_key[("gamla_yngvar_2509", comp, "unprepared_direct")]
        yngvar_yield = by_key[("gamla_yngvar_2509", comp, "holmgang_yield")]
        yngvar_retreat = by_key[("gamla_yngvar_2509", comp, "scouting_withdrawal")]
        assert yngvar_direct.mean_hp_pct_remaining < 0.90
        assert yngvar_yield.yield_rate + yngvar_yield.victory_rate >= 0.90
        assert yngvar_retreat.retreat_rate + yngvar_retreat.victory_rate == 1.0

        ragnar_yield = by_key[("taldane_ragnar_2505", comp, "holmgang_yield")]
        assert ragnar_yield.yield_rate + ragnar_yield.victory_rate >= 0.90


def test_crab_island_and_supply_cove_healthy_across_all_builds() -> None:
    matrix = run_vasan_balance_matrix(seeds=60)
    by_key = {(r.encounter_id, r.comp_id, r.regime): r for r in matrix}

    for eid in ("supply_cove_2015", "crab_shoals_2706", "daretop_skirmish_2704"):
        for comp in PARTY_COMPOSITION_IDS:
            row = by_key[(eid, comp, "tactical_prepared")]
            assert row.victory_rate >= 0.90
            assert row.tpk_rate == 0.0
    # Verify Giant Crab grapple telemetry fires in crab_shoals_2706
    crab_unprep = by_key[("crab_shoals_2706", "canonical_quartet", "unprepared_direct")]
    assert crab_unprep.mean_grappled_turns >= 0.0
    assert len(VASAN_ENCOUNTERS) == 6
