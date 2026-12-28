"""Deterministic X2 Monte Carlo balance checks for Blackmarsh Northeast Wilds & Crimson Hills (L7–11)."""
from __future__ import annotations

from adventure.northeast_wilds_balance import run_northeast_wilds_balance_suite


def test_northeast_wilds_x2_balance_all_four_party_compositions() -> None:
    results = run_northeast_wilds_balance_suite(trials_per_cell=100, seed=2306)
    assert len(results) == 32  # 8 scenarios × 4 party compositions = 3,200 trials

    by_scenario: dict[str, list] = {}
    for row in results:
        by_scenario.setdefault(row.scenario, []).append(row)

    # Every prepared encounter and baseline L7 Ravine skirmish must be strongly winnable across all 4 party archetypes.
    for sc in (
        "2306_crimson_ravine_l7",
        "2203_pixie_canopy_prep_l8",
        "2201_cursed_castle_salts_l9",
        "2401_ant_queen_balm_l10",
        "2401_cube_sentinel_prep_l10",
    ):
        for row in by_scenario[sc]:
            assert row.win_rate >= 0.85, f"Low win rate in {row}"
            assert row.tpk_rate <= 0.15, f"High TPK rate in {row}"

    # Verify tactical preparations materially improve or preserve survival over unprepared runs.
    for unprep, prep in (
        ("2203_pixie_canopy_unprep_l8", "2203_pixie_canopy_prep_l8"),
        ("2201_cursed_castle_unprep_l9", "2201_cursed_castle_salts_l9"),
        ("2401_ant_queen_unprep_l10", "2401_ant_queen_balm_l10"),
    ):
        u_mean = sum(r.win_rate for r in by_scenario[unprep]) / len(by_scenario[unprep])
        p_mean = sum(r.win_rate for r in by_scenario[prep]) / len(by_scenario[prep])
        assert p_mean >= u_mean, f"Prep {prep} ({p_mean:.2f}) did not outperform {unprep} ({u_mean:.2f})"
