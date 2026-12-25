"""X2 Quantitative Balance Proof tests for Blackmarsh — Dragon Alliances & the Mountain (L10–12)."""
from __future__ import annotations

from adventure.dragon_mountain_balance import run_dragon_mountain_balance_matrix


def test_dragon_mountain_x2_balance_matrix():
    results = run_dragon_mountain_balance_matrix(trials_per_cell=60, seed=2105)
    assert len(results) == 32  # 8 scenarios x 4 compositions

    by_scenario: dict[str, list] = {}
    for row in results:
        by_scenario.setdefault(row.scenario, []).append(row)

    # 1. Core L10-L11 encounters are fair and consistently winnable across all 4 comps.
    for core_key in (
        "1902_silver_mines_wyvern_manticore",
        "1307_naomi_and_dryads",
        "1309_slopes_chimera_gargoyles",
    ):
        avg_win = sum(r.win_rate for r in by_scenario[core_key]) / len(by_scenario[core_key])
        assert avg_win >= 0.70, f"{core_key} avg win rate too low: {avg_win:.2f}"

    # 2. Fire-Resistance Draught + Dragonbane prep materially improves 2105 Young Red Dragon win rate.
    unprep_avg = sum(r.win_rate for r in by_scenario["2105_young_red_dragon_unprepared"]) / 4
    prep_avg = sum(r.win_rate for r in by_scenario["2105_young_red_dragon_fire_prep"]) / 4
    assert prep_avg >= 0.75, f"Prepared Young Red Dragon avg win rate too low: {prep_avg:.2f}"
    assert prep_avg >= unprep_avg

    # 3. Unmodified CR 24 Ancient Red Dragon (Scytheback) remains genuinely lethal to L12 parties.
    ancient_avg = sum(r.win_rate for r in by_scenario["2105_scytheback_ancient_red_lethal"]) / 4
    assert ancient_avg <= 0.50, f"Unmodified Ancient Red Dragon unexpectedly trivial: {ancient_avg:.2f}"
