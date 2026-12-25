"""Deterministic X2 Life Drain, Retreat & Recovery Balance Tests for Atacyl's Legacy.

Exercises ``adventure/legacy_balance.py`` across 4 distinct L5–L8 party compositions
(including two no-Cleric parties) under strict SRD 5.2 rules (``rules/SRD_CC_v5.2.pdf``):
- ``Wraith`` (pp. 339–340), ``Wight`` (p. 338), ``Specter`` (p. 324)
- ``Aura of Life`` (p. 111), ``Daylight`` (p. 122), ``Death Ward`` (p. 122),
  ``Greater Restoration`` (p. 137), ``Revivify`` (p. 159), ``Sunbeam`` (pp. 166–167),
  ``Spell Scroll`` class-list rules (pp. 241–242).
"""
from __future__ import annotations

import pytest

from adventure.legacy_balance import (
    SLICE1_ENCOUNTERS,
    build_party_composition,
    encounter_srd_xp,
    run_balance_probe,
    scroll_legal_for_class,
)


def test_slice1_encounter_srd_xp_matches_budget():
    assert encounter_srd_xp("gatehouse") == 1200
    assert encounter_srd_xp("scriptorium") == 2300
    assert encounter_srd_xp("barracks") == 3200
    assert encounter_srd_xp("darkheart_sanctum") == 5000
    assert encounter_srd_xp("coven_shrine_hostile") == 2000
    # Total combat/coven XP = 13,700; with 6,800 quest/delivery XP = 20,500 party XP (inside Q4 15k-22k window).
    assert sum(encounter_srd_xp(k) for k in SLICE1_ENCOUNTERS) == 13700


def test_strict_srd_5_2_scroll_class_list_audit():
    """Verify no-Cleric / no-Paladin scroll constraints match SRD 5.2 spell lists."""
    # Daylight (p. 122): Cleric, Druid, Paladin, Ranger, Sorcerer (NOT Wizard/Bard/Fighter/Rogue)
    assert scroll_legal_for_class("cleric", "daylight") is True
    assert scroll_legal_for_class("ranger", "daylight") is True
    assert scroll_legal_for_class("sorcerer", "daylight") is True
    assert scroll_legal_for_class("wizard", "daylight") is False
    assert scroll_legal_for_class("bard", "daylight") is False

    # Aura of Life & Death Ward (pp. 111, 122): Cleric, Paladin ONLY
    assert scroll_legal_for_class("cleric", "aura_of_life") is True
    assert scroll_legal_for_class("paladin", "aura_of_life") is True
    assert scroll_legal_for_class("wizard", "aura_of_life") is False
    assert scroll_legal_for_class("druid", "death_ward") is False

    # Sunbeam (pp. 166-167): Cleric, Druid, Sorcerer, Wizard (gives Wizard legal sunlight!)
    assert scroll_legal_for_class("wizard", "sunbeam") is True
    assert scroll_legal_for_class("sorcerer", "sunbeam") is True

    # Greater Restoration (p. 137): Bard, Cleric, Druid, Paladin, Ranger
    assert scroll_legal_for_class("bard", "greater_restoration") is True
    assert scroll_legal_for_class("ranger", "greater_restoration") is True
    assert scroll_legal_for_class("wizard", "greater_restoration") is False


def test_four_party_compositions_build_across_l5_to_l8():
    for comp in ("canonical_quartet", "no_cleric_vanguard", "radiant_oath", "arcane_skirmishers"):
        for lvl in (5, 6, 7, 8):
            party = build_party_composition(comp, lvl)
            assert len(party) == 4
            assert all(h.hp_max() >= 30 for h in party)
        # Confirm no-Cleric rosters truly lack a Cleric
        if comp in {"no_cleric_vanguard", "arcane_skirmishers"}:
            assert all(h.class_kit != "cleric" for h in build_party_composition(comp, 6))
        if comp == "arcane_skirmishers":
            assert all(h.class_kit not in {"cleric", "paladin"} for h in build_party_composition(comp, 6))


def test_l5_scouting_retreat_is_safe_on_gatehouse_and_reliable_on_bluff():
    """All 4 L5 parties can scout and withdraw safely to the sunlit Bluff Overlook."""
    for comp in ("canonical_quartet", "no_cleric_vanguard", "radiant_oath", "arcane_skirmishers"):
        gh = run_balance_probe("gatehouse", comp, 5, "scouting_retreat", trials=60)
        assert gh.retreat_rate == 1.0
        assert gh.any_death_rate == 0.0
        assert gh.mean_total_drain < 10.0

        dh = run_balance_probe("darkheart_sanctum", comp, 5, "scouting_retreat", trials=60)
        assert dh.retreat_rate == 1.0


def test_unprepared_darkheart_rush_is_genuinely_lethal_no_downscaling():
    """Unprepared L5/L6 rush into Darkheart's Sanctum suffers severe drain, deaths, and Create Specter."""
    l5_rush = run_balance_probe("darkheart_sanctum", "canonical_quartet", 5, "unprepared_rush", trials=80)
    assert l5_rush.defeat_rate >= 0.60, f"Expected L5 unprepared rush wipe >=60%, got {l5_rush.defeat_rate}"
    assert l5_rush.hp_max_zero_death_rate >= 0.35
    assert l5_rush.create_specter_rate >= 0.25
    assert l5_rush.mean_total_drain >= 60.0

    l6_rush = run_balance_probe("darkheart_sanctum", "canonical_quartet", 6, "unprepared_rush", trials=80)
    assert l6_rush.defeat_rate >= 0.40
    assert l6_rush.hp_max_zero_death_rate >= 0.25


def test_prepared_counterplay_drastically_reduces_lethality_across_all_four_parties():
    """Daylight, skylights, Turn/Sear Undead, Sunbeam, Aura of Life & Coven aid reward preparation."""
    for comp in ("canonical_quartet", "no_cleric_vanguard", "radiant_oath", "arcane_skirmishers"):
        rush = run_balance_probe("darkheart_sanctum", comp, 7, "unprepared_rush", trials=80)
        temple = run_balance_probe(
            "darkheart_sanctum", comp, 7, "prepared_temple_only", trials=80, skylight_opened=True
        )
        coven = run_balance_probe(
            "darkheart_sanctum", comp, 7, "prepared_with_coven", trials=80, skylight_opened=True
        )

        # Prepared Temple + skylight wins reliably, halves drain, and cuts total hero mortality
        assert temple.victory_rate >= 0.90
        assert temple.defeat_rate <= rush.defeat_rate
        assert temple.mean_total_drain < rush.mean_total_drain
        assert temple.any_death_rate < rush.any_death_rate

        # 1214 Coven alliance ward closes the no-Cleric / no-Paladin Aura of Life gap
        assert coven.victory_rate >= 0.95
        assert coven.hp_max_zero_death_rate == 0.0
        assert coven.mean_total_drain == 0.0


def test_scriptorium_wraith_proves_sunlight_counterplay_at_l5_and_l6():
    """Scriptorium Wraith Outpost punishes unprepared L5 rush but is cleanly solvable with prep."""
    rush = run_balance_probe("scriptorium", "no_cleric_vanguard", 5, "unprepared_rush", trials=80)
    prep = run_balance_probe(
        "scriptorium", "no_cleric_vanguard", 5, "prepared_temple_only", trials=80, skylight_opened=True
    )
    assert rush.hp_max_zero_death_rate >= 0.20
    assert prep.victory_rate == 1.0
    assert prep.mean_total_drain < rush.mean_total_drain
    assert prep.hp_max_zero_death_rate < rush.hp_max_zero_death_rate


def test_aura_of_life_concentration_can_actually_break_under_darkheart_pressure():
    """Real SRD 5.2 Concentration saves keep Aura of Life from being an invincible toggle."""
    l7_temple = run_balance_probe(
        "darkheart_sanctum", "canonical_quartet", 7, "prepared_temple_only", trials=100, skylight_opened=True
    )
    assert l7_temple.aura_of_life_rate == 1.0
    assert l7_temple.aura_break_rate > 0.15
    assert l7_temple.mean_total_drain > 0.0


def test_deterministic_reproducibility():
    a = run_balance_probe("darkheart_sanctum", "no_cleric_vanguard", 6, "prepared_temple_only", trials=40, seed_base=5000)
    b = run_balance_probe("darkheart_sanctum", "no_cleric_vanguard", 6, "prepared_temple_only", trials=40, seed_base=5000)
    assert a == b
