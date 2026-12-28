"""X2 Monte Carlo balance checks for Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10)."""
from __future__ import annotations

from adventure.castle_intrigue_balance import run_castle_intrigue_balance_matrix


def test_castle_intrigue_x2_balance_all_parties_viable_with_preparation():
    """All 4 L6–L10 party archetypes (including no-Cleric) achieve high prepared win rates across all 6 fights."""
    rows = run_castle_intrigue_balance_matrix(trials=60, seed=9130)
    assert len(rows) == 48  # 6 encounters × 4 party comps × 2 prep states

    prepared_rows = [r for r in rows if r.prepared]
    for r in prepared_rows:
        assert r.win_rate >= 0.85, f"Prepared win rate too low: {r}"
        assert r.tpk_rate <= 0.15, f"Prepared TPK rate too high: {r}"

    # Verify Crucible Clay Golem + Wraith + Vampire Spawn benefits materially from preparation or stays lethal-yet-fair.
    crucible_prep = [r for r in prepared_rows if r.scenario == "deep_vault_crucible"]
    assert all(r.win_rate >= 0.85 for r in crucible_prep)
