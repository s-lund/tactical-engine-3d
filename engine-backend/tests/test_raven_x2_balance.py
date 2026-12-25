"""Quantitative X2 balance tests for Blackmarsh — Raven Pressure & Resistance (L6–10)."""
from __future__ import annotations

import pytest

from adventure.raven_balance import (
    RAVEN_ENCOUNTERS,
    build_party_composition,
    encounter_srd_xp,
    run_cell,
    run_raven_balance_matrix,
)


def test_four_party_compositions_and_no_fire_spell_coverage():
    for comp in ("canonical_quartet", "no_fire_radiant", "pure_martial_no_fire", "wild_arcane_pact"):
        party = build_party_composition(comp, 6)
        assert len(party) == 4
        if comp in {"no_fire_radiant", "pure_martial_no_fire"}:
            assert not any(h.has_fire_spells for h in party)


def test_hydra_without_fire_snowballs_more_heads_than_fire_gear():
    blind = run_cell(
        encounter_key="hydra_cave",
        comp_id="no_fire_radiant",
        level=6,
        regime="blind_no_fire",
        trials=120,
        seed_base=2000,
    )
    fire_gear = run_cell(
        encounter_key="hydra_cave",
        comp_id="no_fire_radiant",
        level=6,
        regime="fire_gear_mitigated",
        trials=120,
        seed_base=2000,
    )
    # Without Fire, 2-for-1 head regrowth makes the Hydra balloon and increases party lethality
    assert blind.mean_peak_hydra_heads > fire_gear.mean_peak_hydra_heads
    assert fire_gear.victory_rate >= blind.victory_rate
    assert fire_gear.victory_rate >= 0.85

    # Pure-martial no-heal L6 party faces real tension (recommended L7 or 1905 scouting first),
    # improving sharply at L7 with Fire gear
    martial_l7 = run_cell(
        encounter_key="hydra_cave",
        comp_id="pure_martial_no_fire",
        level=7,
        regime="fire_gear_mitigated",
        trials=120,
        seed_base=2000,
    )
    assert martial_l7.victory_rate >= 0.85


def test_scouting_retreat_from_hydra_is_safe():
    for comp in ("canonical_quartet", "no_fire_radiant", "pure_martial_no_fire", "wild_arcane_pact"):
        ret = run_cell(
            encounter_key="hydra_cave",
            comp_id=comp,
            level=6,
            regime="scouting_retreat",
            trials=100,
            seed_base=2000,
        )
        assert ret.retreat_rate == 1.0
        assert ret.defeat_rate == 0.0


def test_three_lever_model_transforms_1807_raven_hq_viability():
    unweakened = run_cell(
        encounter_key="raven_hq_unweakened",
        comp_id="canonical_quartet",
        level=8,
        regime="alerted_rush",
        trials=120,
        seed_base=2000,
    )
    split = run_cell(
        encounter_key="raven_hq_three_lever",
        comp_id="canonical_quartet",
        level=8,
        regime="leveraged_split",
        trials=120,
        seed_base=2000,
    )
    assert split.victory_rate > unweakened.victory_rate
    assert split.victory_rate >= 0.90
    assert split.defeat_rate <= 0.05


def test_non_fire_radiant_and_1905_2109_bounded_encounters():
    s1_split = run_cell(
        encounter_key="rinisar_camp_split",
        comp_id="no_fire_radiant",
        level=6,
        regime="leveraged_split",
        trials=100,
        seed_base=2000,
    )
    assert s1_split.victory_rate >= 0.90

    tribute_split = run_cell(
        encounter_key="tribute_place_leveraged",
        comp_id="pure_martial_no_fire",
        level=7,
        regime="leveraged_split",
        trials=100,
        seed_base=2000,
    )
    assert tribute_split.victory_rate >= 0.90

    assert encounter_srd_xp("hydra_cave") == 3900
    assert encounter_srd_xp("raven_hq_three_lever") == 5700
    assert encounter_srd_xp("raven_hq_two_lever") == 6400
    assert len(RAVEN_ENCOUNTERS) >= 9


def test_full_balance_matrix_runs_cleanly():
    rows = run_raven_balance_matrix(trials=50, seed_base=2000)
    assert len(rows) >= 50
