"""TKT-119: Verify and complete the four SRD 5.2 Fighting Style feats.

Grounded strictly in Feats -> Fighting Style Feats (Archery, Defense, Great
Weapon Fighting, Two-Weapon Fighting), rules/SRD_CC_v5.2.pdf pp. 87-88,
Fighter (p. 47), Champion Additional Fighting Style (p. 49), Paladin (p. 54),
and Ranger (p. 59); see NOTICE.
"""
from __future__ import annotations

import pytest

from adventure.level_choices import apply_level_choices, choices_for
from combat import attack_roll_preview, effective_ac, resolve_unit_attack
from combat_preview import weapon_target_preview
from game import GameSession
from gear import WeaponSet, normalize
from models import (
    AttackAction,
    CharacterDraft,
    CharacterRecord,
    ItemStack,
    SelectAction,
    Unit,
    Vec3,
)
from persist import JsonStore
from srd.c1_choices import STYLES
from srd.c5_l6_12_classes import (
    all_fighting_styles,
    has_fighting_style,
    has_fighting_style_feature,
    is_two_handed_melee_grip,
)
from srd.character import armor_class, finalize_character, unit_from_character
from srd.dice import Dice, ScriptedRng


def _make_record(
    class_id: str,
    *,
    name: str = "Hero",
    fighting_style: str = "",
    armor: str | None = None,
    weapon: str | None = None,
    off_hand: str | None = None,
    level: int = 1,
    subclass: str = "",
    scores: dict[str, int] | None = None,
):
    draft = CharacterDraft(
        name=name,
        species_id="human",
        background_id="soldier",
        class_id=class_id,
        score_method="standard" if scores else "class_array",
        scores=scores,
        fighting_style=fighting_style,
    )
    record = finalize_character(draft)
    record.class_level = level
    if subclass:
        record.subclass = subclass
    if armor is not None:
        if armor == "":
            record.equipped.armor = None
        else:
            record.equipped.armor = armor
            if not any(i.id == armor for i in record.carried):
                record.carried.append(ItemStack(id=armor, name=armor))
    if weapon is not None:
        record.equipped.weapon = weapon
        if not any(i.id == weapon for i in record.carried):
            record.carried.append(ItemStack(id=weapon, name=weapon))
        record.equipped.weapon_sets = [WeaponSet(main_hand=weapon, off_hand=off_hand), WeaponSet()]
        record.equipped.active_set = 0
        record.equipped.shield = off_hand == "shield"
        if off_hand and not any(i.id == off_hand for i in record.carried):
            record.carried.append(ItemStack(id=off_hand, name=off_hand))
        normalize(record)
    return record


def _dummy_target(x: int = 5, y: int = 4, ac: int = 10, hp: int = 50) -> Unit:
    return Unit(
        id="goblin-1",
        name="Goblin",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
        hp=hp,
        hp_max=hp,
        armor_class=ac,
    )


# ---------------------------------------------------------------------------
# AC1: Eligibility, prerequisites, duplicates, replacement & save/reload
# ---------------------------------------------------------------------------


def test_fighting_style_prerequisite_and_class_alternatives_separate():
    """Feats -> Fighting Style Feats (pp. 87-88): prerequisite & class alternatives."""
    wizard = unit_from_character(_make_record("wizard", level=3), (4, 4), "N")
    assert not has_fighting_style_feature(wizard, 4)
    wiz_asi = next(g for g in choices_for(wizard, 4) if g.id == "ability_score_improvement")
    assert not any(opt.startswith("Fighting Style:") for opt in wiz_asi.options)
    with pytest.raises(ValueError):
        apply_level_choices(wizard, 4, {"ability_score_improvement": ["Fighting Style: Archery"]})

    # Paladin at L2 with Blessed Warrior: class alternative stays separate from the 4 feats,
    # yet Paladin still meets the Fighting Style Feature prerequisite at L4.
    pal_rec = _make_record("paladin", level=2)
    pal = unit_from_character(pal_rec, (4, 4), "N")
    apply_level_choices(pal, 2, {"fighting_style": ["blessed_warrior"]})
    assert pal.fighting_style == "blessed_warrior"
    assert all_fighting_styles(pal) == ()  # Blessed Warrior is NOT one of the 4 feats.
    assert has_fighting_style_feature(pal, 4)
    pal.class_level = 3
    pal_asi = next(g for g in choices_for(pal, 4) if g.id == "ability_score_improvement")
    assert {
        "Fighting Style: Archery",
        "Fighting Style: Defense",
        "Fighting Style: Great Weapon Fighting",
        "Fighting Style: Two-Weapon Fighting",
    } <= set(pal_asi.options)


def test_duplicate_style_rejected_across_all_paths():
    """Feats -> Parts of a Feat -> Repeatable (p. 87): cannot take same style twice."""
    rec = _make_record("fighter", fighting_style="defense", level=3, subclass="champion")
    fighter = unit_from_character(rec, (4, 4), "N")

    # L4 feat pool excludes Defense (already owned), rejects duplicate submission.
    asi4 = next(g for g in choices_for(fighter, 4) if g.id == "ability_score_improvement")
    assert "Fighting Style: Defense" not in asi4.options
    assert "Fighting Style: Archery" in asi4.options
    with pytest.raises(ValueError):
        apply_level_choices(fighter, 4, {"ability_score_improvement": ["Fighting Style: Defense"]})

    # Take Archery at L4, then verify Champion L7 Additional Fighting Style excludes both.
    apply_level_choices(fighter, 4, {"ability_score_improvement": ["Fighting Style: Archery"]})
    fighter.class_level = 6
    add7 = next(g for g in choices_for(fighter, 7) if g.id == "additional_fighting_style")
    assert set(add7.options) == {"great_weapon_fighting", "two_weapon_fighting"}
    with pytest.raises(ValueError):
        apply_level_choices(fighter, 7, {"additional_fighting_style": ["archery"]})

    # Choose Great Weapon Fighting at L7, then verify L8 replacement cannot duplicate L4/L7 styles.
    apply_level_choices(fighter, 7, {"additional_fighting_style": ["great_weapon_fighting"]})
    fighter.class_level = 7
    fs8 = next(g for g in choices_for(fighter, 8) if g.id == "fighting_style")
    assert "archery" not in fs8.options
    assert "great_weapon_fighting" not in fs8.options
    assert set(fs8.options) == {"defense", "two_weapon_fighting"}
    with pytest.raises(ValueError):
        apply_level_choices(fighter, 8, {"fighting_style": ["great_weapon_fighting"]})


def test_legal_replacement_and_two_simultaneous_styles_persist_across_reload(tmp_path):
    """Fighter replacement (p. 47) & Champion L7 (p. 49) survive PartyStore save/reload."""
    # Start with Great Weapon Fighting primary; at L7 replace with Archery and take Defense as Additional Style.
    rec = _make_record("fighter", name="Alden", fighting_style="great_weapon_fighting", armor="chain_mail", level=6, subclass="champion")
    unit = unit_from_character(rec, (4, 4), "N")
    assert unit.armor_class == 16  # Chain Mail 16, no Defense yet.
    assert effective_ac(unit) == 16

    apply_level_choices(
        unit,
        7,
        {
            "fighting_style": ["archery"],
            "additional_fighting_style": ["defense"],
        },
    )
    unit.class_level = 7
    assert all_fighting_styles(unit) == ("archery", "defense")
    assert unit.armor_class == 17  # Chain Mail 16 + Defense 1
    assert effective_ac(unit) == 17  # No double-counting!

    # Persist to CharacterRecord JSON on disk and reload.
    rec.class_level = 7
    rec.fighting_style = unit.fighting_style
    rec.style_choice_level = unit.style_choice_level
    rec.level_choices = dict(unit.level_choices)
    path = tmp_path / "hero.json"
    path.write_text(rec.model_dump_json(), encoding="utf-8")
    reloaded_rec = CharacterRecord.model_validate_json(path.read_text(encoding="utf-8"))

    assert armor_class(reloaded_rec) == 17
    reloaded = unit_from_character(reloaded_rec, (4, 4), "N")
    assert all_fighting_styles(reloaded) == ("archery", "defense")
    assert reloaded.armor_class == 17
    assert effective_ac(reloaded) == 17

    # Also test Fighter L4 feat granting a second distinct style across save/reload.
    rec2 = _make_record("fighter", name="Bryn", fighting_style="archery", armor="chain_mail", level=3)
    u2 = unit_from_character(rec2, (4, 4), "N")
    assert u2.armor_class == 16
    apply_level_choices(u2, 4, {"ability_score_improvement": ["Fighting Style: Defense"]})
    u2.class_level = 4
    assert all_fighting_styles(u2) == ("archery", "defense")
    assert u2.armor_class == 17
    assert effective_ac(u2) == 17
    rec2.class_level = 4
    rec2.level_four_feat = u2.level_four_feat
    rec2.advancement_feats = dict(u2.advancement_feats)
    path2 = tmp_path / "hero2.json"
    path2.write_text(rec2.model_dump_json(), encoding="utf-8")
    reloaded2_rec = CharacterRecord.model_validate_json(path2.read_text(encoding="utf-8"))
    assert armor_class(reloaded2_rec) == 17
    reloaded2 = unit_from_character(reloaded2_rec, (4, 4), "N")
    assert all_fighting_styles(reloaded2) == ("archery", "defense")
    assert reloaded2.armor_class == 17
    assert effective_ac(reloaded2) == 17


# ---------------------------------------------------------------------------
# AC2: Qualifying & nonqualifying attacks, armor, grips, damage & extra attack
# ---------------------------------------------------------------------------


def test_archery_qualifying_ranged_vs_nonqualifying_melee_and_additional_style():
    """Archery (p. 87): +2 to Ranged weapon attack rolls only, including additional style."""
    target = _dummy_target(x=5, y=2, ac=15)
    # Champion with Defense primary + Archery as L7 Additional Fighting Style.
    rec = _make_record("fighter", fighting_style="defense", weapon="longbow", level=7, subclass="champion")
    archer = unit_from_character(rec, (5, 5), "N")
    apply_level_choices(archer, 7, {"additional_fighting_style": ["archery"]})
    assert has_fighting_style(archer, "archery")

    preview_ranged = attack_roll_preview(archer, target, [archer, target])
    assert preview_ranged.effective_attack_bonus == archer.attack_bonus + 2
    res_ranged = resolve_unit_attack(archer, target, Dice(ScriptedRng([10, 4])), [archer, target])
    assert res_ranged.d20_total == 10 + archer.attack_bonus + 2

    # Nonqualifying: melee weapon gets +0 from Archery.
    melee_rec = _make_record("fighter", fighting_style="archery", weapon="longsword", level=1)
    melee = unit_from_character(melee_rec, (5, 3), "N")
    preview_melee = attack_roll_preview(melee, target, [melee, target])
    assert preview_melee.effective_attack_bonus == melee.attack_bonus
    res_melee = resolve_unit_attack(melee, target, Dice(ScriptedRng([10, 4])), [melee, target])
    assert res_melee.d20_total == 10 + melee.attack_bonus


@pytest.mark.parametrize("armor_id,expected_no_def,expected_with_def", [
    ("leather", 12, 13),       # Light armor: 11 + DEX(+1) = 12 -> +1 = 13
    ("chain_shirt", 14, 15),   # Medium armor: 13 + DEX(+1) = 14 -> +1 = 15
    ("chain_mail", 16, 17),    # Heavy armor: 16 -> +1 = 17
    ("", 11, 11),              # Unarmored: 10 + DEX(+1) = 11 -> +0 = 11
])
def test_defense_qualifying_armors_vs_unarmored(armor_id, expected_no_def, expected_with_def):
    """Defense (p. 88): +1 AC while wearing Light, Medium, or Heavy armor; +0 unarmored."""
    scores = {"strength": 15, "dexterity": 12, "constitution": 14, "intelligence": 10, "wisdom": 13, "charisma": 8}
    rec_off = _make_record("fighter", fighting_style="archery", armor=armor_id, scores=scores)
    rec_on = _make_record("fighter", fighting_style="defense", armor=armor_id, scores=scores)
    assert armor_class(rec_off) == expected_no_def
    assert armor_class(rec_on) == expected_with_def
    u_off = unit_from_character(rec_off, (4, 4), "N")
    u_on = unit_from_character(rec_on, (4, 4), "N")
    assert effective_ac(u_off) == expected_no_def
    assert effective_ac(u_on) == expected_with_def


def test_great_weapon_fighting_two_handed_and_versatile_grips_vs_nonqualifying():
    """Great Weapon Fighting (p. 88): 1 or 2 -> 3 for Two-Handed or two-handed Versatile melee only."""
    target = _dummy_target(x=5, y=4, ac=10)

    # 1. Qualifying: Two-Handed Greatsword (2d6) via Champion L7 Additional Fighting Style.
    gs_rec = _make_record("fighter", fighting_style="defense", weapon="greatsword", level=7, subclass="champion")
    gs_unit = unit_from_character(gs_rec, (5, 5), "N")
    apply_level_choices(gs_unit, 7, {"additional_fighting_style": ["great_weapon_fighting"]})
    assert is_two_handed_melee_grip(gs_unit, "melee") is True
    res_gs = resolve_unit_attack(gs_unit, target, Dice(ScriptedRng([15, 1, 2])), [gs_unit, target])
    assert res_gs.damage_faces == (3, 3)
    assert res_gs.damage == 6 + gs_unit.damage_modifier

    # 2. Qualifying: Versatile Longsword held with two hands (empty off-hand -> free_hands == 1).
    ls2_rec = _make_record("fighter", fighting_style="great_weapon_fighting", weapon="longsword", off_hand=None)
    ls2_unit = unit_from_character(ls2_rec, (5, 5), "N")
    assert ls2_unit.free_hands == 1
    assert is_two_handed_melee_grip(ls2_unit, "melee") is True
    res_ls2 = resolve_unit_attack(ls2_unit, target, Dice(ScriptedRng([15, 2])), [ls2_unit, target])
    assert res_ls2.damage_faces == (3,)
    assert res_ls2.damage == 3 + ls2_unit.damage_modifier

    # 3. Nonqualifying: Versatile Longsword held ONE-handed with Shield (free_hands == 0).
    ls1_rec = _make_record("fighter", fighting_style="great_weapon_fighting", weapon="longsword", off_hand="shield")
    ls1_unit = unit_from_character(ls1_rec, (5, 5), "N")
    assert ls1_unit.free_hands == 0
    assert is_two_handed_melee_grip(ls1_unit, "melee") is False
    res_ls1 = resolve_unit_attack(ls1_unit, target, Dice(ScriptedRng([15, 1])), [ls1_unit, target])
    assert res_ls1.damage_faces == (1,)
    assert res_ls1.damage == 1 + ls1_unit.damage_modifier

    # 4. Nonqualifying: One-handed non-Versatile weapon (Shortsword, even with empty off-hand).
    ss_rec = _make_record("fighter", fighting_style="great_weapon_fighting", weapon="shortsword", off_hand=None)
    ss_unit = unit_from_character(ss_rec, (5, 5), "N")
    assert is_two_handed_melee_grip(ss_unit, "melee") is False
    res_ss = resolve_unit_attack(ss_unit, target, Dice(ScriptedRng([15, 1])), [ss_unit, target])
    assert res_ss.damage_faces == (1,)

    # 5. Nonqualifying: Ranged Two-Handed weapon (Longbow).
    bow_rec = _make_record("fighter", fighting_style="great_weapon_fighting", weapon="longbow")
    bow_unit = unit_from_character(bow_rec, (5, 6), "N")
    assert is_two_handed_melee_grip(bow_unit, "ranged_weapon") is False
    res_bow = resolve_unit_attack(bow_unit, target, Dice(ScriptedRng([15, 1])), [bow_unit, target])
    assert res_bow.damage_faces == (1,)


def test_two_weapon_fighting_extra_attack_modifier_applied_once_and_nonqualifying():
    """Two-Weapon Fighting (p. 88): Light extra attack adds ability modifier exactly once."""
    # Standard Array with Soldier background (+2 STR / +1 DEX or +1 CON): STR 15+2=17 (+3), DEX 14+1=15 (+2) -> mod +3.
    scores = {"strength": 15, "dexterity": 14, "constitution": 13, "intelligence": 12, "wisdom": 10, "charisma": 8}

    def _run_two_attacks(fighting_style: str, *, extra_style: str = "", low_scores: dict[str, int] | None = None):
        rec = _make_record(
            "fighter",
            fighting_style=fighting_style,
            weapon="shortsword",
            off_hand="scimitar",
            level=7 if extra_style else 1,
            subclass="champion" if extra_style else "",
            scores=low_scores or scores,
        )
        hero = unit_from_character(rec, (5, 5), "N")
        hero.origin_feat = ""  # Avoid Savage Attacker decision prompt interrupting scripted rolls.
        if extra_style:
            apply_level_choices(hero, 7, {"additional_fighting_style": [extra_style]})
        target = _dummy_target(x=5, y=4, ac=10, hp=60)
        game = GameSession(rng=ScriptedRng([15, 4, 15, 4]))
        game.deployment_pending = False
        game.show_deployment_zone = False
        game.units = {hero.id: hero, target.id: target}
        game.active_side = "player"
        game.apply(SelectAction(unit_id=hero.id))
        # 1st attack: main hand (consumes action, grants Light bonus attack).
        game.apply(AttackAction(unit_id=hero.id, target_id=target.id))
        hp_after_main = target.hp
        # Preview of off-hand Light extra attack before resolving it.
        game.settle_combat() if hasattr(game, "settle_combat") else None
        from models import SettleCombatAction
        game.apply(SettleCombatAction())
        # Force bonus-only Light extra attack (consume any remaining Extra Attack strikes).
        hero.action_available = False
        game._attack_actions.clear()
        assert game._uses_light_attack(hero) is True
        offhand_preview = weapon_target_preview(game, hero, target)
        game.apply(AttackAction(unit_id=hero.id, target_id=target.id))
        return 60 - hp_after_main, hp_after_main - target.hp, offhand_preview

    # With TWF (primary): main = 4 + 3 = 7, off-hand = 4 + 3 = 7 (modifier added ONCE, not +6).
    main_twf, off_twf, prev_twf = _run_two_attacks("two_weapon_fighting")
    assert main_twf == 7
    assert off_twf == 7
    assert prev_twf.damage_min == 1 + 3  # 1d6 + 3

    # With TWF via Champion L7 Additional Fighting Style: same exact +3 once.
    main_add, off_add, _ = _run_two_attacks("defense", extra_style="two_weapon_fighting")
    assert main_add == 7
    assert off_add == 7

    # Without TWF (positive mod +3): main = 4 + 3 = 7, off-hand = 4 + 0 = 4.
    main_no, off_no, prev_no = _run_two_attacks("defense")
    assert main_no == 7
    assert off_no == 4
    assert prev_no.damage_min == 1  # 1d6 + 0

    # Without TWF (negative mod -1): off-hand keeps negative modifier (4 - 1 = 3).
    neg_scores = {"strength": 8, "dexterity": 8, "constitution": 14, "intelligence": 12, "wisdom": 10, "charisma": 10}
    rec_neg = _make_record("fighter", fighting_style="defense", weapon="shortsword", off_hand="scimitar")
    rec_neg.strength, rec_neg.dexterity = 8, 8  # SYNTHETIC -1 modifier for negative-mod Light rule check.
    hero_neg = unit_from_character(rec_neg, (5, 5), "N")
    hero_neg.origin_feat = ""
    target_neg = _dummy_target(x=5, y=4, ac=5, hp=60)
    game_neg = GameSession(rng=ScriptedRng([15, 4, 15, 4]))
    game_neg.deployment_pending = False
    game_neg.show_deployment_zone = False
    game_neg.units = {hero_neg.id: hero_neg, target_neg.id: target_neg}
    game_neg.active_side = "player"
    game_neg.apply(SelectAction(unit_id=hero_neg.id))
    game_neg.apply(AttackAction(unit_id=hero_neg.id, target_id=target_neg.id))
    hp_after_main_neg = target_neg.hp
    from models import SettleCombatAction
    game_neg.apply(SettleCombatAction())
    hero_neg.action_available = False
    game_neg._attack_actions.clear()
    assert game_neg._uses_light_attack(hero_neg) is True
    prev_neg = weapon_target_preview(game_neg, hero_neg, target_neg)
    game_neg.apply(AttackAction(unit_id=hero_neg.id, target_id=target_neg.id))
    assert 60 - hp_after_main_neg == 3
    assert hp_after_main_neg - target_neg.hp == 3
    assert prev_neg.damage_min == 0  # max(0, 1 - 1)
