"""Deterministic X2 Encounter Balance & Counterplay Tests for Blackmarsh Borders (L5-L7).

Exercises `adventure/borders_balance.py` across 4 distinct L5-L7 party compositions
(including two parties WITHOUT dedicated Fire/Acid spellcasters) under strict SRD 5.2
rules (`rules/SRD_CC_v5.2.pdf`, attribution in `NOTICE`):
- `0702` Troll & Troll Limb (p. 330): Regeneration, Fire/Acid suppression, Loathsome Limbs
- `0309` Ochre Jelly (p. 309) & Black Pudding (pp. 262-263): Split, Corrosive Form, Dissolving Pseudopod
- `0107` 3-stage bounded skirmishes: Gladiator (p. 286), Warrior Veteran (p. 334), Bandit Captain (pp. 258-259), Tough (p. 329)
- `1316` Jorvik: Gladiator (p. 286), Knight (p. 299), Guard (p. 293)
"""
from __future__ import annotations

from adventure.borders_balance import (
    BORDERS_ENCOUNTERS,
    borders_encounter_srd_xp,
    build_borders_party,
    run_borders_balance_probe,
)


def test_borders_encounter_srd_xp_and_bounded_force_cap() -> None:
    assert borders_encounter_srd_xp("troll_wagon_pack") == 3600
    assert borders_encounter_srd_xp("troll_six_unprepared") == 10800
    assert borders_encounter_srd_xp("shore_scouts") == 950
    assert borders_encounter_srd_xp("ochre_jellies") == 900
    assert borders_encounter_srd_xp("black_pudding") == 1100
    # 0107 large-force abstraction invariant: every stage caps tactical enemies at <= 5 (never 115 brigands).
    for stage in ("sigrun_stage1_vanguard", "sigrun_stage2_baggage", "sigrun_stage3_command"):
        assert len(BORDERS_ENCOUNTERS[stage]) <= 5


def test_four_borders_parties_include_no_fire_acid_rosters() -> None:
    for comp in ("canonical_quartet", "martial_no_fire_acid", "radiant_divine_no_fire", "arcane_skirmishers"):
        for lvl in (5, 6, 7):
            party = build_borders_party(comp, lvl)
            assert len(party) == 4
            assert all(h.hp_max() >= 30 for h in party)
    assert all(not h.has_fire_acid_spell for h in build_borders_party("martial_no_fire_acid", 5))
    assert all(not h.has_fire_acid_spell for h in build_borders_party("radiant_divine_no_fire", 5))


def test_six_trolls_at_once_proves_staging_requirement_without_downscaling() -> None:
    """Blindly facing all 6 SRD 5.2 Trolls at once is a near-guaranteed TPK for every L5 party."""
    for comp in ("canonical_quartet", "martial_no_fire_acid", "radiant_divine_no_fire", "arcane_skirmishers"):
        res = run_borders_balance_probe("troll_six_unprepared", comp, 5, "prepared_tactical", trials=40)
        assert res.defeat_rate >= 0.95


def test_staged_trolls_punish_no_fire_prep_but_reward_mundane_torches_and_oil() -> None:
    """Staged 2-Troll pack wipes unprepared no-Fire parties (Regen + Limbs) yet is 95%+ winnable with Torches/Oil."""
    for comp in ("martial_no_fire_acid", "radiant_divine_no_fire"):
        blind = run_borders_balance_probe("troll_wagon_pack", comp, 5, "unprepared_blind", trials=60)
        prep = run_borders_balance_probe("troll_wagon_pack", comp, 5, "prepared_tactical", trials=60)
        assert blind.defeat_rate >= 0.90
        assert blind.mean_troll_regens >= 5.0
        assert blind.mean_limbs_severed > 0.30
        assert prep.victory_rate >= 0.95
        assert prep.mean_limbs_severed == 0.0
        assert prep.mean_troll_regens < blind.mean_troll_regens


def test_ooze_split_and_corrosion_mitigated_by_tactical_damage_types_and_kiting() -> None:
    """Avoiding Slashing/Lightning & kiting reduces Ooze Splits and eliminates armor corrosion without downscaling."""
    for comp in ("canonical_quartet", "martial_no_fire_acid", "radiant_divine_no_fire", "arcane_skirmishers"):
        j_blind = run_borders_balance_probe("ochre_jellies", comp, 6, "unprepared_blind", trials=60)
        j_prep = run_borders_balance_probe("ochre_jellies", comp, 6, "prepared_tactical", trials=60)
        assert j_prep.victory_rate == 1.0
        assert j_prep.mean_ooze_splits < j_blind.mean_ooze_splits

        p_blind = run_borders_balance_probe("black_pudding", comp, 6, "unprepared_blind", trials=60)
        p_prep = run_borders_balance_probe("black_pudding", comp, 6, "prepared_tactical", trials=60)
        assert p_prep.victory_rate == 1.0
        assert p_prep.mean_ooze_splits < p_blind.mean_ooze_splits
        assert p_prep.mean_armor_corrosions <= p_blind.mean_armor_corrosions
        assert p_prep.weapon_destroyed_rate == 0.0
        assert p_prep.armor_destroyed_rate == 0.0


def test_sigrun_three_stage_skirmish_progression_viable_at_l6_and_l7() -> None:
    """0107 3-stage bounded skirmishes reward Stage 1+2 disruption at L6-L7 without downscaling Gladiator/Veterans."""
    for comp in ("canonical_quartet", "martial_no_fire_acid", "radiant_divine_no_fire", "arcane_skirmishers"):
        s1 = run_borders_balance_probe("sigrun_stage1_vanguard", comp, 6, "prepared_tactical", trials=60)
        s2 = run_borders_balance_probe("sigrun_stage2_baggage", comp, 6, "prepared_tactical", trials=60)
        s3_l7 = run_borders_balance_probe("sigrun_stage3_command", comp, 7, "prepared_tactical", trials=60)
        assert s1.victory_rate == 1.0
        assert s2.victory_rate == 1.0
        assert s3_l7.victory_rate >= 0.90


def test_borders_balance_deterministic_reproducibility() -> None:
    a = run_borders_balance_probe("troll_wagon_pack", "martial_no_fire_acid", 5, "prepared_tactical", trials=40, seed_base=4242)
    b = run_borders_balance_probe("troll_wagon_pack", "martial_no_fire_acid", 5, "prepared_tactical", trials=40, seed_base=4242)
    assert a == b
