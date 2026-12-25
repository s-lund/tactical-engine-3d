"""Live GameSession tests for Ostrobard SRD 5.2 monster traits & ?check= demos.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``):
- Centaur Trooper Trampling Charge (p. 269)
- Hippogriff Flyby (p. 295)
- Griffon Rend Claw Grapple (p. 292)
- Roc Talons Grapple/Restrained DC 19 & Swoop Drop + Feather Fall mitigation (pp. 129, 317)
"""
from __future__ import annotations

import random

from game import GameSession
from models import Unit, Vec3
from srd.creatures_ostrobard import (
    CENTAUR_TROOPER,
    GRIFFON,
    HIPPOGRIFF,
    ROC,
    apply_ostrobard_block,
)
from srd.dice import Dice
from srd.opportunity import opportunity_observers


def test_hippogriff_flyby_provokes_no_opportunity_attacks() -> None:
    game = GameSession(random.Random(11))
    fighter = game.units["fighter-1"]
    fighter.position = Vec3(x=5, y=5, z=0)
    fighter.reaction_available = True

    hip = apply_ostrobard_block(
        Unit(id="hip-1", name="Hippogriff", kind="hippogriff", controller="ai", position=Vec3(x=6, y=5, z=0)),
        HIPPOGRIFF,
    )
    game.units[hip.id] = hip
    # Moving from adjacent (6, 5) out of melee reach to (8, 5) provokes ZERO OAs due to Flyby!
    observers = opportunity_observers(hip, (6, 5), (8, 5), game.units.values())
    assert observers == []


def test_griffon_rend_applies_grappled_on_hit() -> None:
    game = GameSession(random.Random(13))
    hero = game.units["fighter-1"]
    hero.hp = hero.hp_max = 60
    griff = apply_ostrobard_block(
        Unit(id="griff-1", name="Highland Griffon", kind="griffon", controller="ai", position=Vec3(x=5, y=4, z=0)),
        GRIFFON,
    )
    game.units[griff.id] = griff
    game._use_block_attack(griff, "rend")
    game._block_on_hit(griff, hero, Dice(random.Random(13)))
    assert "grappled" in hero.conditions
    assert "restrained" not in hero.conditions
    assert hero.spell_modifiers["ostrobard_grapple"]["escape_dc"] == 14


def test_centaur_trampling_charge_live_bonus_action() -> None:
    # Pick a seed where the hero fails the DC 14 STR save cleanly
    triggered = False
    for seed in range(40):
        game = GameSession(random.Random(seed))
        hero = game.units["mage-1"]
        hero.strength = 8
        hero.hp = hero.hp_max = 45
        hero.position = Vec3(x=6, y=6, z=0)
        centaur = apply_ostrobard_block(
            Unit(id="cent-1", name="Centaur Trooper", kind="centaur_trooper", controller="ai", position=Vec3(x=6, y=4, z=0)),
            CENTAUR_TROOPER,
        )
        game.units[centaur.id] = centaur
        game._block_turn_plan(centaur, [hero], hero)
        if "prone" in hero.conditions and hero.hp < 45:
            triggered = True
            assert centaur.bonus_available is False
            assert centaur.spell_modifiers["ostrobard_traits"]["trampling_charge_ready"] is False
            break
    assert triggered is True


def test_roc_talons_grapple_restrained_and_swoop_drop_with_and_without_feather_fall() -> None:
    # 1. Without Feather Fall -> takes 4d6 Bludgeoning + Prone + releases grapple
    game = GameSession(random.Random(21))
    hero = game.units["fighter-1"]
    hero.hp = hero.hp_max = 90
    hero.position = Vec3(x=5, y=6, z=0)
    roc = apply_ostrobard_block(
        Unit(id="roc-1", name="Mountain That Fell Roc", kind="roc", controller="ai", position=Vec3(x=5, y=2, z=0)),
        ROC,
    )
    game.units[roc.id] = roc
    game._use_block_attack(roc, "talons")
    game._block_on_hit(roc, hero, Dice(random.Random(21)))
    assert "grappled" in hero.conditions and "restrained" in hero.conditions
    assert hero.spell_modifiers["ostrobard_grapple"]["escape_dc"] == 19

    # Roc's turn: fires Bonus Action Swoop, drops hero for falling damage + Prone, then plans Multiattack!
    attacks = game._block_turn_plan(roc, [hero], hero)
    assert hero.hp < 90
    assert "prone" in hero.conditions
    assert "grappled" not in hero.conditions and "restrained" not in hero.conditions
    assert attacks == ["beak", "talons"]  # Ready to grapple again after releasing!

    # 2. With Ethanfeld Feather-Fall Charm -> 0 falling damage, not Prone!
    game2 = GameSession(random.Random(21))
    hero2 = game2.units["fighter-1"]
    hero2.hp = hero2.hp_max = 90
    hero2.conditions.append("feather_fall_charm")
    roc2 = apply_ostrobard_block(
        Unit(id="roc-2", name="Mountain That Fell Roc", kind="roc", controller="ai", position=Vec3(x=5, y=2, z=0)),
        ROC,
    )
    game2.units[roc2.id] = roc2
    game2._use_block_attack(roc2, "talons")
    game2._block_on_hit(roc2, hero2, Dice(random.Random(21)))
    game2._block_turn_plan(roc2, [hero2], hero2)
    assert hero2.hp == 90
    assert "prone" not in hero2.conditions
    assert "grappled" not in hero2.conditions


def test_ostrobard_check_demos_place_all_four_species() -> None:
    expected = {
        "centaur_trooper": ("place_centaur_trooper_demo", 2, 45),
        "hippogriff": ("place_hippogriff_demo", 2, 26),
        "griffon": ("place_griffon_demo", 2, 59),
        "roc": ("place_roc_demo", 4, 248),
    }
    for kind, (method_name, footprint, hp) in expected.items():
        game = GameSession(random.Random(100))
        getattr(game, method_name)()
        spawned = [u for u in game.units.values() if u.kind == kind]
        assert len(spawned) == 1
        unit = spawned[0]
        assert unit.footprint_w == footprint and unit.footprint_h == footprint
        assert unit.hp_max == hp
        assert unit.facing == "S"
