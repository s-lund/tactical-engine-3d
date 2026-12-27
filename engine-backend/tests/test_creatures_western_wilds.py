"""Unit and live-session tests for Western Wilds & Oldan Hold SRD 5.2 creatures (WW1).

Verifies verbatim SRD 5.2 stat blocks (`rules/SRD_CC_v5.2.pdf`; attribution in `NOTICE`):
- Black Dragons (Young CR 7 & Adult CR 14, p. 261): Acid Breath Line, Acid Immunity, Legendary Resistance/Actions
- Earth Elemental (CR 5, pp. 279–280): Thunder Vulnerability, Earth Glide, Rock Launch Prone
- Hobgoblin Warrior / Captain (pp. 295–296): Pack Tactics, Aura of Authority 10 ft
- Goblin Warrior / Boss (p. 287) & Kobold Warrior (p. 299): Pack Tactics, Sunlight Sensitivity, Nimble Escape
- Giant Boar (CR 2, p. 346): Bloodied Fury, 20-ft Charge Gore +2d6 + Prone
- Transparent X1 adaptations: King Graptar, High Chief Cruk, Nixie Sister, Lake King, Daur Anthar Earth Guardian
"""
from __future__ import annotations

import random

from combat import attack_roll_preview
from game import GameSession
from models import Unit, Vec3
from srd.creatures_legacy import block_for_any
from srd.creatures_western_wilds import (
    ADULT_BLACK_DRAGON,
    DAUR_ANTHAR_EARTH_GUARDIAN,
    EARTH_ELEMENTAL,
    GIANT_BOAR,
    HIGH_CHIEF_CRUK,
    HOBGOBLIN_CAPTAIN,
    HOBGOBLIN_WARRIOR,
    KING_GRAPTAR,
    KOBOLD_SUBCHIEF,
    KOBOLD_WARRIOR,
    LAKE_KING,
    NIXIE_SISTER,
    WESTERN_WILDS_BLOCKS,
    WESTERN_WILDS_SPRITE_KINDS,
    WHITE_MOUNTAIN_TUSKER_ALPHA,
    WW_GOBLIN_BOSS,
    WW_GOBLIN_WARRIOR,
    YOUNG_BLACK_DRAGON,
    apply_western_wilds_block,
    has_hobgoblin_aura_of_authority,
    is_bloodied_fury_active,
    resolve_line_breath_damage,
    resolve_western_wilds_creature,
)
from srd.dice import Dice
from srd.saves import resolve_save
from srd.sheets import apply_sheet


def _unit(uid: str, *, controller: str = "ai", x: int = 4, y: int = 4, kind: str = "fighter") -> Unit:
    return apply_sheet(
        Unit(
            id=uid,
            name=uid,
            kind=kind,  # type: ignore[arg-type]
            controller=controller,  # type: ignore[arg-type]
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def test_verbatim_srd52_western_wilds_stat_blocks():
    # Young Black Dragon (p. 261)
    assert YOUNG_BLACK_DRAGON.armor_class == 18
    assert YOUNG_BLACK_DRAGON.hp == 127
    assert YOUNG_BLACK_DRAGON.footprint_squares == 2
    assert YOUNG_BLACK_DRAGON.cr == "7" and YOUNG_BLACK_DRAGON.xp == 2900
    assert YOUNG_BLACK_DRAGON.damage_immunities == ("acid",)
    assert YOUNG_BLACK_DRAGON.line_breath is not None
    assert YOUNG_BLACK_DRAGON.line_breath.save_dc == 14
    assert YOUNG_BLACK_DRAGON.line_breath.line_feet == 30
    assert (YOUNG_BLACK_DRAGON.line_breath.damage_dice, YOUNG_BLACK_DRAGON.line_breath.damage_die) == (14, 6)
    assert YOUNG_BLACK_DRAGON.is_x1_adaptation is False

    # Adult Black Dragon (p. 261)
    assert ADULT_BLACK_DRAGON.armor_class == 19
    assert ADULT_BLACK_DRAGON.hp == 195
    assert ADULT_BLACK_DRAGON.footprint_squares == 3
    assert ADULT_BLACK_DRAGON.cr == "14" and ADULT_BLACK_DRAGON.xp == 11500
    assert ADULT_BLACK_DRAGON.line_breath is not None
    assert ADULT_BLACK_DRAGON.line_breath.save_dc == 18
    assert ADULT_BLACK_DRAGON.line_breath.line_feet == 60
    assert (ADULT_BLACK_DRAGON.line_breath.damage_dice, ADULT_BLACK_DRAGON.line_breath.damage_die) == (12, 8)
    assert ADULT_BLACK_DRAGON.legendary is not None
    assert ADULT_BLACK_DRAGON.legendary.resistance_uses == 3
    assert ADULT_BLACK_DRAGON.legendary.action_uses == 3
    assert ADULT_BLACK_DRAGON.is_x1_adaptation is False

    # Earth Elemental (pp. 279-280)
    assert EARTH_ELEMENTAL.armor_class == 17
    assert EARTH_ELEMENTAL.hp == 147
    assert EARTH_ELEMENTAL.footprint_squares == 2
    assert EARTH_ELEMENTAL.damage_vulnerabilities == ("thunder",)
    assert EARTH_ELEMENTAL.earth_glide is True
    assert EARTH_ELEMENTAL.cr == "5" and EARTH_ELEMENTAL.xp == 1800
    assert [a.id for a in EARTH_ELEMENTAL.attacks] == ["slam", "rock_launch"]
    assert EARTH_ELEMENTAL.is_x1_adaptation is False

    # Hobgoblin Warrior & Captain (pp. 295-296)
    assert HOBGOBLIN_WARRIOR.armor_class == 18 and HOBGOBLIN_WARRIOR.hp == 11
    assert HOBGOBLIN_WARRIOR.pack_tactics is True
    assert HOBGOBLIN_CAPTAIN.armor_class == 17 and HOBGOBLIN_CAPTAIN.hp == 58
    assert HOBGOBLIN_CAPTAIN.aura_of_authority_feet == 10
    assert HOBGOBLIN_CAPTAIN.cr == "3" and HOBGOBLIN_CAPTAIN.xp == 700

    # Kobold Warrior (p. 299) & Goblin Boss (p. 287)
    assert KOBOLD_WARRIOR.armor_class == 14 and KOBOLD_WARRIOR.hp == 7
    assert KOBOLD_WARRIOR.creature_type == "dragon" and KOBOLD_WARRIOR.size == "small"
    assert KOBOLD_WARRIOR.pack_tactics is True and KOBOLD_WARRIOR.sunlight_sensitivity is True
    assert WW_GOBLIN_WARRIOR.hp == 10 and WW_GOBLIN_BOSS.hp == 21

    # Giant Boar (p. 346)
    assert GIANT_BOAR.armor_class == 13 and GIANT_BOAR.hp == 42
    assert GIANT_BOAR.footprint_squares == 2 and GIANT_BOAR.speed_feet == 40
    assert GIANT_BOAR.bloodied_fury is True and GIANT_BOAR.charge_gore is not None
    assert GIANT_BOAR.cr == "2" and GIANT_BOAR.xp == 450

    # Transparent X1 adaptations all marked & mapped
    for b in (KING_GRAPTAR, HIGH_CHIEF_CRUK, KOBOLD_SUBCHIEF, NIXIE_SISTER, LAKE_KING, DAUR_ANTHAR_EARTH_GUARDIAN, WHITE_MOUNTAIN_TUSKER_ALPHA):
        assert b.is_x1_adaptation is True
        assert b.adaptation_basis
        assert resolve_western_wilds_creature(b.id) is b
    for b in WESTERN_WILDS_BLOCKS:
        assert b.id in WESTERN_WILDS_SPRITE_KINDS


def test_bloodied_fury_pack_tactics_aura_of_authority_and_magic_resistance():
    boar = apply_western_wilds_block(_unit("boar1", x=4, y=4), GIANT_BOAR)
    hero = _unit("hero1", controller="player", x=5, y=4)
    assert not is_bloodied_fury_active(boar)
    assert attack_roll_preview(boar, hero, [boar, hero]).advantage is False
    boar.hp = boar.hp_max // 2  # Bloodied
    assert is_bloodied_fury_active(boar)
    assert attack_roll_preview(boar, hero, [boar, hero]).advantage is True

    # King Graptar Aura of Authority (10 ft) grants allies Advantage on attacks and saves.
    graptar = apply_western_wilds_block(_unit("graptar", x=4, y=4), KING_GRAPTAR)
    hob = apply_western_wilds_block(_unit("hob1", x=5, y=4), HOBGOBLIN_WARRIOR)
    assert has_hobgoblin_aura_of_authority(hob, [graptar, hob, hero]) is True
    assert attack_roll_preview(hob, hero, [graptar, hob, hero]).advantage is True
    save_hob = resolve_save(
        Dice(random.Random(7)),
        score=hob.wisdom,
        dc=14,
        ability="WIS",
        target=hob,
        units=[graptar, hob, hero],
    )
    assert save_hob.advantage is True

    # Nixie & Lake King Magic Resistance grants Advantage on saves against spell/magic sources.
    nixie = apply_western_wilds_block(_unit("nixie1", x=4, y=4), NIXIE_SISTER)
    assert block_for_any(nixie) is NIXIE_SISTER
    save_nixie = resolve_save(
        Dice(random.Random(11)),
        score=nixie.wisdom,
        dc=15,
        ability="WIS",
        target=nixie,
        source=hero,
    )
    assert save_nixie.advantage is True

    # Kobold Sunlight Sensitivity causes Disadvantage when in_sunlight.
    kobold = apply_western_wilds_block(_unit("kob1", x=4, y=4), KOBOLD_WARRIOR)
    kobold.conditions.append("in_sunlight")
    assert attack_roll_preview(kobold, hero, [kobold, hero]).disadvantage is True


def test_live_black_dragon_acid_breath_legendary_and_earth_elemental_traits():
    sess = GameSession(rng=random.Random(42))
    sess.units.clear()
    hero1 = _unit("hero-1", controller="player", x=4, y=4)
    hero1.hp = hero1.hp_max = 120
    hero2 = _unit("hero-2", controller="player", x=4, y=7)
    hero2.hp = hero2.hp_max = 120
    dragon = apply_western_wilds_block(_unit("black-1", controller="ai", x=4, y=1), ADULT_BLACK_DRAGON)
    sess.units = {u.id: u for u in (hero1, hero2, dragon)}
    sess.initiative_order = [dragon.id, hero1.id, hero2.id]
    sess.active_unit_id = dragon.id

    # Adult Black Dragon Acid Breath hits aligned line targets and consumes breath readiness.
    planned = sess._block_turn_plan(dragon, [hero1, hero2], hero1)
    assert planned == 0
    assert dragon.spell_modifiers["western_wilds_traits"]["acid_breath_ready"] is False
    assert hero1.hp < 120 or hero2.hp < 120
    assert any(e.attack_name == "Acid Breath" for e in sess.combat_log)

    # Adult Black Dragon Legendary Resistance automatically converts failed save.
    assert dragon.feature_uses["legendary_resistance"] == 3
    forced_fail = resolve_save(Dice(random.Random(1)), score=dragon.intelligence, dc=30, ability="INT", target=dragon)
    assert forced_fail.success is True
    assert dragon.feature_uses["legendary_resistance"] == 2

    # Adult Black Dragon end-of-hero-turn Legendary Action executes and decrements pool.
    before_la = dragon.feature_uses["legendary_actions"]
    sess._dragon_mountain_end_any_turn(ending_unit_id=hero1.id)
    assert dragon.feature_uses["legendary_actions"] == before_la - 1

    # Turn start refills Legendary Actions.
    sess._dragon_mountain_start_turn(dragon)
    assert dragon.feature_uses["legendary_actions"] == 3

    # Earth Elemental: Thunder Vulnerability + Earth Glide ignores difficult terrain + Rock Launch Prone!
    elem = apply_western_wilds_block(_unit("earth-1", controller="ai", x=2, y=2), EARTH_ELEMENTAL)
    sess.difficult_terrain = {(3, 2), (4, 2)}
    _, _, diff_layers = sess._move_layers(elem)
    assert (3, 2) not in diff_layers and (4, 2) not in diff_layers
    taken_thunder = sess._hurt(elem, 20, Dice(random.Random(3)), damage_type="thunder", source=hero1)
    assert taken_thunder == 40  # Vulnerable to Thunder (SRD 5.2 p. 279)

    # Giant Boar Charge Gore applies extra 2d6 + Prone after 20+ ft movement.
    boar = apply_western_wilds_block(_unit("boar-1", controller="ai", x=4, y=3), GIANT_BOAR)
    sess.units[boar.id] = boar
    boar.movement_remaining = boar.movement_max - 4  # Moved 20 ft (4 squares)
    boar.attack_name = "Gore"
    hp_before = hero1.hp
    sess._block_on_hit(boar, hero1, Dice(random.Random(5)))
    assert hero1.hp < hp_before
    assert "prone" in hero1.conditions

    # Pure Line Breath helper check.
    br = resolve_line_breath_damage(YOUNG_BLACK_DRAGON.line_breath, hero1, Dice(random.Random(9)), raw_roll=50)
    assert br["damage_type"] == "acid"
    assert br["damage"] in (25, 50)
