"""Unit & live-combat tests for Blackmarsh Northeast Wilds & Crimson Hills SRD 5.2 creatures.

Verifies exact verbatim stat-block transcription against ``rules/SRD_CC_v5.2.pdf``:
- Sprite (p. 326), Treant (p. 330), Ghost (pp. 284–285), Ankheg (p. 256),
  Giant Scorpion (p. 350), Stone Golem (p. 327), plus X1 Giant Ant Queen and
  verbatim reused Orc Gladiator / Tough Boss / Berserker / Wraith / Wight.
"""
from __future__ import annotations

import random

import pytest

from game import GameSession
from models import Unit, Vec3
from srd.creatures_legacy import block_for_any
from srd.creatures_northeast_wilds import (
    ANKHEG,
    GHOST,
    GIANT_ANT_QUEEN,
    GIANT_SCORPION,
    NORTHEAST_WILDS_BY_ID,
    NORTHEAST_WILDS_SPRITE_KINDS,
    ORC_RAVINE_WARCHIEF,
    SPRITE,
    STONE_GOLEM,
    TREANT,
    apply_northeast_wilds_block,
    resolve_northeast_wilds_creature,
)
from srd.dice import Dice
from srd.saves import resolve_save


def test_verbatim_srd_52_northeast_wilds_stat_blocks() -> None:
    # Sprite (SRD 5.2 p. 326)
    assert SPRITE.page == 326 and SPRITE.cr == "1/4" and SPRITE.xp == 50
    assert SPRITE.size == "tiny" and SPRITE.armor_class == 15 and SPRITE.hp == 10
    assert SPRITE.speed_feet == 10 and SPRITE.fly_feet == 40
    assert SPRITE.enchanting_bow_charmed is True and SPRITE.is_x1_adaptation is False

    # Treant (SRD 5.2 p. 330)
    assert TREANT.page == 330 and TREANT.cr == "9" and TREANT.xp == 5000
    assert TREANT.size == "huge" and TREANT.footprint_squares == 3
    assert TREANT.armor_class == 16 and TREANT.hp == 138
    assert "fire" in TREANT.damage_vulnerabilities
    assert set(TREANT.damage_resistances) == {"bludgeoning", "piercing"}
    assert TREANT.is_x1_adaptation is False

    # Ghost (SRD 5.2 pp. 284–285)
    assert GHOST.page == 284 and GHOST.cr == "4" and GHOST.xp == 1100
    assert GHOST.armor_class == 11 and GHOST.hp == 45 and GHOST.fly_feet == 40
    assert GHOST.incorporeal_movement is True and GHOST.horrific_visage is not None
    assert GHOST.horrific_visage.save_dc == 13 and GHOST.horrific_visage.cone_feet == 60
    assert "necrotic" in GHOST.damage_immunities and "frightened" in GHOST.condition_immunities
    assert GHOST.is_x1_adaptation is False

    # Ankheg (SRD 5.2 p. 256)
    assert ANKHEG.page == 256 and ANKHEG.cr == "2" and ANKHEG.xp == 450
    assert ANKHEG.size == "large" and ANKHEG.footprint_squares == 2
    assert ANKHEG.armor_class == 14 and ANKHEG.hp == 45 and ANKHEG.burrow_feet == 10
    assert ANKHEG.acid_spray is not None and ANKHEG.acid_spray.save_dc == 12
    assert ANKHEG.grapple_on_hit_dc == 13 and ANKHEG.is_x1_adaptation is False

    # Giant Scorpion (SRD 5.2 p. 350)
    assert GIANT_SCORPION.page == 350 and GIANT_SCORPION.cr == "3" and GIANT_SCORPION.xp == 700
    assert GIANT_SCORPION.size == "large" and GIANT_SCORPION.footprint_squares == 2
    assert GIANT_SCORPION.armor_class == 15 and GIANT_SCORPION.hp == 52
    assert GIANT_SCORPION.multiattack == ("claw", "claw", "sting")
    assert GIANT_SCORPION.is_x1_adaptation is False

    # Stone Golem (SRD 5.2 p. 327)
    assert STONE_GOLEM.page == 327 and STONE_GOLEM.cr == "10" and STONE_GOLEM.xp == 5900
    assert STONE_GOLEM.size == "large" and STONE_GOLEM.footprint_squares == 2
    assert STONE_GOLEM.armor_class == 18 and STONE_GOLEM.hp == 220
    assert STONE_GOLEM.magic_resistance is True and STONE_GOLEM.bonus_slow is not None
    assert STONE_GOLEM.bonus_slow.save_dc == 17 and STONE_GOLEM.is_x1_adaptation is False

    # Transparent X1 Giant Ant Queen
    assert GIANT_ANT_QUEEN.is_x1_adaptation is True
    assert GIANT_ANT_QUEEN.size == "huge" and GIANT_ANT_QUEEN.footprint_squares == 3
    assert GIANT_ANT_QUEEN.cr == "6" and GIANT_ANT_QUEEN.hp == 133


def test_resolve_and_block_for_any_lookup() -> None:
    for cid in (
        "pixie_sprite",
        "treant",
        "cursed_ghost",
        "ankheg",
        "giant_scorpion",
        "stone_golem",
        "giant_ant_queen",
        "orc_ravine_warchief",
        "orc_bruiser",
        "orc_berserker",
        "orc_guard_veteran",
        "wraith",
        "wight",
    ):
        blk = resolve_northeast_wilds_creature(cid)
        assert blk is not None
        assert cid in NORTHEAST_WILDS_SPRITE_KINDS

    with pytest.raises(KeyError):
        resolve_northeast_wilds_creature("nonexistent_nw_foe")

    golem = Unit(id="sg1", name="Cube Sentinel", kind="wraith", controller="ai", position=Vec3(x=5, y=5, z=0), facing="S")
    apply_northeast_wilds_block(golem, STONE_GOLEM)
    assert block_for_any(golem) is STONE_GOLEM
    assert golem.footprint_w == 2 and golem.footprint_h == 2
    assert golem.armor_class == 18 and golem.hp_max == 220

    # Stone Golem Magic Resistance gives Advantage on magical saves (SRD 5.2 p. 327).
    caster = Unit(id="m1", name="Mage", kind="mage", controller="player", position=Vec3(x=2, y=5, z=0), facing="E")
    save = resolve_save(Dice(random.Random(42)), score=golem.dexterity, dc=15, ability="DEX", target=golem, source=caster)
    assert save.advantage is True


def test_live_ghost_horrific_visage_and_ankheg_acid_spray_and_stone_golem_slow() -> None:
    sess = GameSession()
    sess.rng = random.Random(77)
    hero = next(u for u in sess.units.values() if u.controller == "player")
    hero.hp = hero.hp_max = 80
    hero.position = Vec3(x=4, y=4, z=0)

    # Clear default enemies and spawn Ghost + Ankheg + Stone Golem sequentially to verify live handlers.
    for eid in [k for k, u in list(sess.units.items()) if u.controller == "ai"]:
        sess.units.pop(eid, None)

    ghost = Unit(id="nw_ghost", name="Black-Stone Ghost", kind="wraith", controller="ai", position=Vec3(x=6, y=4, z=0), facing="W")
    apply_northeast_wilds_block(ghost, GHOST)
    sess.units[ghost.id] = ghost
    res_g = sess._block_turn_plan(ghost, [hero], hero)
    assert res_g == 0  # Spent Action on Horrific Visage 60-ft cone
    assert any(entry.attack_name == "Horrific Visage" for entry in sess.combat_log)

    ankheg = Unit(id="nw_ankheg", name="Giant Ant Soldier", kind="wraith", controller="ai", position=Vec3(x=7, y=4, z=0), facing="W")
    apply_northeast_wilds_block(ankheg, ANKHEG)
    sess.units[ankheg.id] = ankheg
    res_a = sess._block_turn_plan(ankheg, [hero], hero)
    assert res_a == 0  # Spent Action on Acid Spray 30-ft line
    assert any(entry.attack_name == "Acid Spray" for entry in sess.combat_log)

    golem = Unit(id="nw_golem", name="Cube Sentinel", kind="wraith", controller="ai", position=Vec3(x=12, y=4, z=0), facing="W")
    apply_northeast_wilds_block(golem, STONE_GOLEM)
    sess.units[golem.id] = golem
    res_s = sess._block_turn_plan(golem, [hero], hero)
    assert res_s == ["force_bolt", "force_bolt"]
    assert any(entry.attack_name == "Slow" for entry in sess.combat_log)
    golem.position = Vec3(x=5, y=4, z=0)
    assert sess._block_turn_plan(golem, [hero], hero) == ["slam", "slam"]

    # Sprite Enchanting Bow charms target on hit (SRD 5.2 p. 326)
    sprite = Unit(id="nw_sprite", name="Canopy Pixie", kind="wraith", controller="ai", position=Vec3(x=6, y=5, z=0), facing="W")
    apply_northeast_wilds_block(sprite, SPRITE)
    sess.units[sprite.id] = sprite
    sess._use_block_attack(sprite, "enchanting_bow")
    sess._block_on_hit(sprite, hero, Dice(random.Random(12)))
    assert "charmed" in hero.conditions

    # Ankheg Bite grapples Large or smaller target on hit (SRD 5.2 p. 256)
    sess._use_block_attack(ankheg, "bite")
    sess._block_on_hit(ankheg, hero, Dice(random.Random(12)))
    assert "grappled" in hero.conditions

    assert ORC_RAVINE_WARCHIEF.cr == "5"
    assert len(NORTHEAST_WILDS_BY_ID) == 7
