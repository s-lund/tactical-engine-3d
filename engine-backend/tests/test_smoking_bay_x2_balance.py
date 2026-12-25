"""X2 Quantitative Balance Tests for Blackmarsh — Smoking Bay & Viz (L8–12)."""
from __future__ import annotations

from adventure.smoking_bay_balance import (
    run_smoking_bay_balance_suite,
    simulate_smoking_bay_encounter,
)


def test_smoking_bay_x2_full_matrix():
    results = run_smoking_bay_balance_suite(trials_per_cell=60)
    assert len(results) == 44  # 11 scenarios x 4 distinct L8-12 party builds

    by_key = {(r.encounter_id, r.regime, r.comp_id): r for r in results}

    # Prepared underwater play + 2410 Pillar weakening outperform unprepared dives at 0909
    unprep_0909 = sum(
        by_key[("encounter.bmsb.0909_maelstrom", "unprepared_underwater", c)].party_win_rate
        for c in ("canonical_quartet", "no_cleric_vanguard", "radiant_oath_druid", "arcane_diving_crew")
    ) / 4.0
    pillar_0909 = sum(
        by_key[("encounter.bmsb.0909_maelstrom", "pillar_weakened", c)].party_win_rate
        for c in ("canonical_quartet", "no_cleric_vanguard", "radiant_oath_druid", "arcane_diving_crew")
    ) / 4.0
    assert pillar_0909 >= unprep_0909
    assert pillar_0909 >= 0.70

    # Prepared 1112 Imperial Wreck, 1816 Lagoon, and 2618 Ochre Ship are winnable across builds
    for enc_id, regime in (
        ("encounter.bmsb.1112_wreck", "prepared_underwater"),
        ("encounter.bmsb.1816_lagoon", "prepared_underwater"),
        ("encounter.bmsb.2618_ochre_ship", "surface_deck"),
        ("encounter.bmsb.2714_skeleton_partial", "prepared_underwater"),
    ):
        avg_win = sum(
            by_key[(enc_id, regime, c)].party_win_rate
            for c in ("canonical_quartet", "no_cleric_vanguard", "radiant_oath_druid", "arcane_diving_crew")
        ) / 4.0
        assert avg_win >= 0.65, f"{enc_id} ({regime}) win rate too low: {avg_win}"

    # Unmodified CR 17 Dragon Turtle remains genuinely dangerous (non-trivial casualties / wipes)
    dt_downed = sum(
        by_key[("encounter.bmsb.1914_dragon_turtle", "prepared_underwater", c)].avg_heroes_downed
        for c in ("canonical_quartet", "no_cleric_vanguard", "radiant_oath_druid", "arcane_diving_crew")
    ) / 4.0
    assert dt_downed >= 0.5, f"CR 17 Dragon Turtle should threaten L12 parties, got avg_downed={dt_downed}"


def test_smoking_bay_balance_determinism():
    r1 = simulate_smoking_bay_encounter("encounter.bmsb.0909_maelstrom", "canonical_quartet", 9, "prepared_underwater", trials=40, seed=99)
    r2 = simulate_smoking_bay_encounter("encounter.bmsb.0909_maelstrom", "canonical_quartet", 9, "prepared_underwater", trials=40, seed=99)
    assert r1 == r2
