"""Deterministic X2 Monte Carlo balance verification for Western Wilds & Oldan Hold (L6–11)."""
from __future__ import annotations

from adventure.western_wilds_balance import COMPOSITIONS, SCENARIOS, run_western_wilds_balance_suite


def test_western_wilds_x2_balance_suite():
    rows = run_western_wilds_balance_suite(trials_per_cell=60, seed=2170)
    assert len(rows) == len(SCENARIOS) * len(COMPOSITIONS)

    by_scenario: dict[str, list] = {}
    for row in rows:
        by_scenario.setdefault(row.scenario, []).append(row)

    # Slice 1 core encounters (L6-8): winnable across all 4 comps including no-Cleric.
    for sc in ("0318_boar_valley_l6", "0211_king_graptar_l7", "0413_cruk_kobolds_l6", "0415_nixie_sisters_l7", "0515_lake_king_court_l8"):
        mean_win = sum(r.win_rate for r in by_scenario[sc]) / len(COMPOSITIONS)
        assert mean_win >= 0.70, f"{sc} mean win rate too low: {mean_win}"

    # Slice 2 core encounters (L9-10): winnable and preparation meaningfully helps.
    for sc in ("0616_ruchill_burn_l9", "0214_young_black_dragon_l10"):
        mean_win = sum(r.win_rate for r in by_scenario[sc]) / len(COMPOSITIONS)
        assert mean_win >= 0.75, f"{sc} mean win rate too low: {mean_win}"

    # 0105 Daur Anthar: Thunder-Chime Bomb prep (exploiting SRD 5.2 Thunder Vulnerability) improves win rate or speed.
    unprep = by_scenario["0105_daur_anthar_unprep_l9"]
    prep = by_scenario["0105_daur_anthar_thunder_l9"]
    assert sum(r.win_rate for r in prep) >= sum(r.win_rate for r in unprep)
    assert (sum(r.mean_rounds for r in prep) / len(prep)) <= (sum(r.mean_rounds for r in unprep) / len(unprep))

    # 0214 Adult Black Dragon (CR 14) with Acid-Ward prep is dangerous but beatable at L11;
    # Mother + Child together (CR 14 + CR 7) is a genuinely lethal optional apex encounter.
    adult_mean = sum(r.win_rate for r in by_scenario["0214_adult_black_dragon_prep_l11"]) / len(COMPOSITIONS)
    both_mean = sum(r.win_rate for r in by_scenario["0214_mother_and_child_lethal_l11"]) / len(COMPOSITIONS)
    assert adult_mean >= 0.40, f"Prepared L11 Adult Black Dragon should be viable: {adult_mean}"
    assert both_mean <= adult_mean, "Mother + Child together should be deadlier than Adult Mother alone"
