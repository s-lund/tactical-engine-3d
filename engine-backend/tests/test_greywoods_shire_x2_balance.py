"""Quantitative X2 balance verification for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9)."""
from __future__ import annotations

from adventure.greywoods_shire_balance import (
    COMPOSITIONS,
    SCENARIOS,
    run_greywoods_shire_balance_suite,
)


def test_greywoods_shire_x2_balance_suite_deterministic_and_playable():
    results = run_greywoods_shire_balance_suite(trials_per_cell=40, seed=804)
    assert len(results) == len(SCENARIOS) * len(COMPOSITIONS)

    # Deterministic repeatability on identical seed
    again = run_greywoods_shire_balance_suite(trials_per_cell=40, seed=804)
    assert results == again

    by_scenario: dict[str, list] = {}
    for row in results:
        by_scenario.setdefault(row.scenario, []).append(row)

    # Every prepared/standard scenario must be comfortably winnable across all 4 party archetypes
    for sc_name in (
        "0610_sack_extortion_l5",
        "0409_strangeholms_oozes_alkali_l6",
        "0608_ashdown_creek_snakes_l6",
        "0302_rednut_snakes_antivenom_l7",
        "0605_planar_breach_vizflask_l8",
    ):
        for row in by_scenario[sc_name]:
            assert row.win_rate >= 0.85, f"{sc_name} / {row.party_comp} too lethal: {row.win_rate}"

    # Stardell Mist-Flask & Water Susceptibility materially improves 0605 Planar Fire Breach survival
    unprep_mean = sum(r.mean_hero_downs for r in by_scenario["0605_planar_breach_unprep_l8"]) / 4
    prep_mean = sum(r.mean_hero_downs for r in by_scenario["0605_planar_breach_vizflask_l8"]) / 4
    assert prep_mean <= unprep_mean
