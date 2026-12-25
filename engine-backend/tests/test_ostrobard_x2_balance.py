"""Deterministic X2 Monte Carlo balance checks for Blackmarsh — Ostrobard Heartland & Dragonbane."""
from __future__ import annotations

from adventure.ostrobard_balance import run_ostrobard_balance_matrix


def test_ostrobard_x2_balance_guardrails_and_zero_downscaling() -> None:
    # Fast 60-trial per cell check in pytest (4,800-trial full table logged in X2_BALANCE_REVIEW.md)
    rows = run_ostrobard_balance_matrix(trials_per_cell=60, seed=1305)
    by_enc: dict[str, list] = {}
    for row in rows:
        by_enc.setdefault(row.scenario, []).append(row)

    # Slice 1 & Slice 2 prepared encounters stay within healthy tactical win/lethality bands
    for enc_id in (
        "1103_centaur_vanguard_l5",
        "1503_hippogriff_flock_l5",
        "1302_camden_mine_raiders_l7",
        "1706_lone_roc_prepared_l9",
    ):
        assert all(r.win_rate >= 0.85 for r in by_enc[enc_id]), enc_id
        assert all(r.tpk_rate <= 0.05 for r in by_enc[enc_id]), enc_id

    # Zero-downscaling check: rushing 2 unmodified CR 11 Rocs unprepared is overwhelmingly lethal!
    assert all(r.tpk_rate >= 0.75 for r in by_enc["1706_two_rocs_unprepared_l9"])
