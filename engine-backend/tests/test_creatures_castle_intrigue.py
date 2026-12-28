"""Tests verifying exact verbatim SRD 5.2 stat blocks and live combat hooks for Castle Blackmarsh Intrigue."""
from __future__ import annotations

import random

from combat import attack_roll_preview
from game import GameSession
from models import Unit, Vec3
from srd.creatures_castle_intrigue import (
    ASSASSIN,
    BOAR,
    CASTLE_INTRIGUE_BY_ID,
    CASTLE_INTRIGUE_SPRITE_KINDS,
    CLAY_GOLEM,
    FLESH_GOLEM,
    MIMIC,
    SHADOW,
    SPY,
    TOUGH_BOSS,
    VAMPIRE_SPAWN,
    apply_castle_intrigue_block,
    resolve_castle_intrigue_creature,
)
from srd.creatures_legacy import block_for_any
from srd.dice import Dice
from srd.saves import estimated_save_fail_chance


def _make_unit(uid: str, block_id: str, x: int = 4, y: int = 4, controller: str = "ai") -> Unit:
    block = CASTLE_INTRIGUE_BY_ID[block_id]
    u = Unit(id=uid, name=block.srd_ref, kind="skeleton", controller=controller, position=Vec3(x=x, y=y, z=0), facing="S")
    apply_castle_intrigue_block(u, block)
    return u


def test_exact_srd52_numbers_castle_intrigue():
    """Every Castle Intrigue block matches rules/SRD_CC_v5.2.pdf verbatim with zero X1 downscaling."""
    assert all(not b.is_x1_adaptation for b in CASTLE_INTRIGUE_BY_ID.values())

    # Assassin (p. 257)
    assert (ASSASSIN.page, ASSASSIN.cr, ASSASSIN.xp, ASSASSIN.armor_class, ASSASSIN.hp) == (257, "8", 3900, 16, 97)
    assert ASSASSIN.evasion and ASSASSIN.poisoned_on_hit and len(ASSASSIN.multiattack) == 3

    # Spy (p. 326) & Tough Boss (p. 329) & Boar (p. 343)
    assert (SPY.page, SPY.cr, SPY.xp, SPY.armor_class, SPY.hp) == (326, "1", 200, 12, 27)
    assert (TOUGH_BOSS.page, TOUGH_BOSS.cr, TOUGH_BOSS.xp, TOUGH_BOSS.armor_class, TOUGH_BOSS.hp) == (329, "4", 1100, 16, 82)
    assert TOUGH_BOSS.pack_tactics and len(TOUGH_BOSS.multiattack) == 2
    assert (BOAR.page, BOAR.cr, BOAR.xp, BOAR.armor_class, BOAR.hp) == (343, "1/4", 50, 11, 13)

    # Flesh Golem (p. 282)
    assert (FLESH_GOLEM.page, FLESH_GOLEM.cr, FLESH_GOLEM.xp, FLESH_GOLEM.armor_class, FLESH_GOLEM.hp) == (282, "5", 1800, 9, 127)
    assert FLESH_GOLEM.lightning_absorption and FLESH_GOLEM.aversion_to_fire and FLESH_GOLEM.magic_resistance

    # Mimic (pp. 305–306)
    assert (MIMIC.page, MIMIC.cr, MIMIC.xp, MIMIC.armor_class, MIMIC.hp) == (305, "2", 450, 12, 58)
    assert MIMIC.adhesive_grapple_dc == 13 and MIMIC.advantage_vs_grappled

    # Vampire Spawn (pp. 331–332) & Shadow (pp. 319–320)
    assert (VAMPIRE_SPAWN.page, VAMPIRE_SPAWN.cr, VAMPIRE_SPAWN.xp, VAMPIRE_SPAWN.armor_class, VAMPIRE_SPAWN.hp) == (331, "5", 1800, 16, 90)
    assert VAMPIRE_SPAWN.sunlight_radiant_damage == 20 and VAMPIRE_SPAWN.vampire_bite is not None
    assert (SHADOW.page, SHADOW.cr, SHADOW.xp, SHADOW.armor_class, SHADOW.hp) == (319, "1/2", 100, 12, 27)
    assert "radiant" in SHADOW.damage_vulnerabilities and SHADOW.str_drain_die == 4

    # Clay Golem (p. 271)
    assert (CLAY_GOLEM.page, CLAY_GOLEM.cr, CLAY_GOLEM.xp, CLAY_GOLEM.armor_class, CLAY_GOLEM.hp, CLAY_GOLEM.footprint_squares) == (271, "9", 5000, 14, 123, 2)
    assert CLAY_GOLEM.acid_absorption and CLAY_GOLEM.magic_resistance and CLAY_GOLEM.bonus_hasten is not None

    for cid in CASTLE_INTRIGUE_BY_ID:
        assert resolve_castle_intrigue_creature(cid) is CASTLE_INTRIGUE_BY_ID[cid]
        assert cid in CASTLE_INTRIGUE_SPRITE_KINDS


def test_block_for_any_magic_resistance_and_golem_absorption():
    """Live combat hooks resolve Absorption, Aversion to Fire, Magic Resistance, and Sunlight Disadvantage."""
    golem = _make_unit("fg", "ci_flesh_golem")
    clay = _make_unit("cg", "ci_clay_golem", x=6, y=4)
    vamp = _make_unit("vs", "ci_vampire_spawn", x=4, y=6)
    hero = Unit(id="hero1", name="Ada", kind="human_male_fighter_two_handed_sword", controller="player", position=Vec3(x=3, y=4, z=0), facing="E")
    hero.hp = hero.hp_max = 65

    assert block_for_any(golem) is FLESH_GOLEM
    assert block_for_any(clay) is CLAY_GOLEM
    assert block_for_any(vamp) is VAMPIRE_SPAWN

    # Magic Resistance grants Advantage on saves vs magical sources (p. 271 / p. 282).
    prev_fg = estimated_save_fail_chance(score=golem.wisdom, dc=15, ability="WIS", target=golem, source=hero)
    prev_cg = estimated_save_fail_chance(score=clay.wisdom, dc=15, ability="WIS", target=clay, source=hero)
    assert prev_fg.target_advantage is True
    assert prev_cg.target_advantage is True

    # Lightning Absorption heals Flesh Golem; Fire triggers Aversion to Fire Disadvantage.
    game = GameSession(rng=random.Random(7))
    game.units = {golem.id: golem, clay.id: clay, vamp.id: vamp, hero.id: hero}
    golem.hp = 100
    assert game._hurt(golem, 15, Dice(random.Random(1)), damage_type="lightning", source=hero) == 0
    assert golem.hp == 115

    game._hurt(golem, 10, Dice(random.Random(2)), damage_type="fire", source=hero)
    assert "fire_aversion" in golem.conditions
    p_fg = attack_roll_preview(golem, hero, game.units.values())
    assert not p_fg.advantage and p_fg.disadvantage

    # Acid Absorption heals Clay Golem.
    clay.hp = 90
    assert game._hurt(clay, 20, Dice(random.Random(3)), damage_type="acid", source=hero) == 0
    assert clay.hp == 110

    # Temple of Thoth Solar-Prism Lantern triggers Vampire Spawn sunlight Disadvantage.
    hero.conditions.append("ci_thoth_sun_lens")
    p_vs = attack_roll_preview(vamp, hero, game.units.values())
    assert not p_vs.advantage and p_vs.disadvantage
