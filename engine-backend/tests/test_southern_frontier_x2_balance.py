"""Deterministic X2 Monte Carlo balance checks for Southern Frontier & Swamp Monolith (L6–10)."""
from __future__ import annotations

from adventure.southern_frontier_balance import run_southern_frontier_balance_suite


def test_southern_frontier_x2_balance_curve():
    rows = run_southern_frontier_balance_suite(trials_per_cell=60, seed=1518)
    by_key = {(r.scenario, r.party_comp): r for r in rows}

    # Slice 1 encounters are winnable across all 4 party archetypes without downscaling SRD blocks.
    for comp in ("canonical_quartet", "no_cleric_rangers", "paladin_aura", "norbury_company"):
        assert by_key[("1217_hill_giants_unprep_l6", comp)].win_rate >= 0.85
        assert by_key[("1306_smuggler_cove_l7", comp)].win_rate >= 0.85
        assert by_key[("1609_shelleater_ambush_l8", comp)].win_rate >= 0.90
        assert by_key[("1709_weretiger_monolith_unprep_l9", comp)].win_rate >= 0.85

        # 1014 Chimera Fire-Ward prep materially improves survival & lowers downs vs unprepared.
        unprep = by_key[("1014_chimera_pair_unprep_l8", comp)]
        prep = by_key[("1014_chimera_pair_fireward_l8", comp)]
        assert prep.win_rate >= unprep.win_rate
        assert prep.win_rate >= 0.95
        assert prep.mean_hero_downs <= unprep.mean_hero_downs
