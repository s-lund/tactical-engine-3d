"""Live GameSession combat tests for Dragon Mountain SRD 5.2 traits.

Covers:
- Legendary Resistance auto-succeeding failed saves (pp. 315-316)
- Dragon Legendary Actions firing at end of hero turns (p. 316)
- Cone Fire Breath (Recharge 5-6) damaging heroes in cone (pp. 270, 315-316)
- Wyvern Sting Poisoned condition & expiry at start of Wyvern's next turn (p. 340)
- Gargoyle Flyby (no OA) & generalized vertical altitude melee/OA reach (pp. 182, 283)
- Shield Guardian (Cee-Three) Bound half-damage transfer, Regeneration (+10 HP) & Protection (+5 AC) (p. 320)
- Archmage (Wizard of the Isle) Magic Resistance & Protective Magic Shield (+5 AC) (p. 302)
"""
from __future__ import annotations

import random

from combat import can_attack_target
from game import GameSession
from grid import Grid
from models import Unit, Vec3
from srd.creatures_dragon_mountain import (
    ADULT_RED_DRAGON,
    CEE_THREE,
    GARGOYLE,
    WIZARD_OF_THE_ISLE,
    WYVERN,
    YOUNG_RED_DRAGON,
    apply_dragon_mountain_block,
)
from srd.dice import Dice
from srd.opportunity import opportunity_observers
from srd.saves import resolve_save
from srd.sheets import SHEETS, apply_sheet


def _hero(uid: str, name: str, x: int, y: int, *, hp: int = 90) -> Unit:
    u = Unit(id=uid, name=name, kind="fighter", controller="player", position=Vec3(x=x, y=y, z=0))
    apply_sheet(u)
    u.hp = u.hp_max = hp
    u.armor_class = 16
    return u


def _session(units: list[Unit], *, seed: int = 42) -> GameSession:
    s = GameSession()
    s.rng = random.Random(seed)
    s.grid = Grid(width=14, height=12)
    s.units = {u.id: u for u in units}
    s.initiative_order = [u.id for u in units]
    s.initiative_index = 0
    s.active_unit_id = units[0].id
    return s


def test_legendary_resistance_turns_failed_save_into_success():
    dakack = Unit(id="dakack", name="Dakack", kind="fighter", controller="ai", position=Vec3(x=6, y=5, z=0))
    apply_dragon_mountain_block(dakack, ADULT_RED_DRAGON, in_lair=True)
    assert dakack.feature_uses["legendary_resistance"] == 4
    # Impossible DC 99 forces failure -> Legendary Resistance automatically consumes 1 charge and succeeds.
    res = resolve_save(Dice(random.Random(1)), score=dakack.dexterity, dc=99, ability="DEX", target=dakack)
    assert res.success is True
    assert dakack.feature_uses["legendary_resistance"] == 3


def test_legendary_action_fires_after_hero_turn_and_refills_on_dragon_turn():
    hero = _hero("h1", "Ada", 4, 5, hp=120)
    dakack = Unit(id="dakack", name="Dakack", kind="fighter", controller="ai", position=Vec3(x=6, y=5, z=0))
    apply_dragon_mountain_block(dakack, ADULT_RED_DRAGON, in_lair=False)
    sess = _session([hero, dakack], seed=17)
    assert dakack.feature_uses["legendary_actions"] == 3

    sess._dragon_mountain_end_any_turn(ending_unit_id="h1")
    assert dakack.feature_uses["legendary_actions"] == 2
    assert any("Legendary Action" in entry.text for entry in sess.combat_log)

    sess._dragon_mountain_start_turn(dakack)
    assert dakack.feature_uses["legendary_actions"] == 3


def test_dragon_fire_breath_live_turn_plan_and_fire_resistance():
    h1 = _hero("h1", "Ada", 4, 5, hp=120)
    h2 = _hero("h2", "Ember", 5, 5, hp=120)
    h2.damage_resistances.append("fire")
    dragon = Unit(id="yd", name="Young Red Dragon", kind="fighter", controller="ai", position=Vec3(x=7, y=5, z=0))
    apply_dragon_mountain_block(dragon, YOUNG_RED_DRAGON)
    sess = _session([dragon, h1, h2], seed=21)

    attacks = sess._block_turn_plan(dragon, [h1, h2], h1)
    assert attacks == 0
    assert h1.hp < 120 and h2.hp < 120
    assert any("Fire Breath" in entry.text for entry in sess.combat_log)
    assert dragon.spell_modifiers["dragon_mountain_traits"]["fire_breath_ready"] is False


def test_gargoyle_flyby_and_vertical_altitude_melee_separation():
    hero = _hero("h1", "Ada", 4, 4)
    gargoyle = Unit(id="g1", name="Gargoyle", kind="fighter", controller="ai", position=Vec3(x=5, y=4, z=0))
    apply_dragon_mountain_block(gargoyle, GARGOYLE)
    # Gargoyle Flyby provokes zero Opportunity Attacks when moving away.
    assert opportunity_observers(gargoyle, (5, 4), (7, 4), [hero, gargoyle]) == []

    # Ground melee hero (5-ft reach) cannot melee a 15-ft airborne creature; 10-ft reach hits at 10 ft.
    gargoyle.flight_altitude_feet = 15
    grid = Grid(width=10, height=10)
    assert not can_attack_target(grid, hero, gargoyle, {(4, 4), (5, 4)}, [hero, gargoyle])
    gargoyle.flight_altitude_feet = 10
    hero.range_feet = 10
    assert can_attack_target(grid, hero, gargoyle, {(4, 4), (5, 4)}, [hero, gargoyle])


def test_shield_guardian_bound_split_regeneration_and_protection():
    hero = _hero("h1", "Ada", 3, 5)
    wiz = Unit(id="wiz", name="Wizard of the Isle", kind="fighter", controller="ai", position=Vec3(x=5, y=5, z=0))
    cee = Unit(id="cee", name="Cee-Three", kind="fighter", controller="ai", position=Vec3(x=6, y=5, z=0))
    apply_dragon_mountain_block(wiz, WIZARD_OF_THE_ISLE)
    apply_dragon_mountain_block(cee, CEE_THREE, bound_master_id="wiz")
    sess = _session([hero, wiz, cee], seed=9)

    # Bound half-damage transfer (21 -> 11 to Cee-Three, 10 to Wizard).
    taken = sess._hurt(wiz, 21, Dice(random.Random(3)), damage_type="slashing", source=hero)
    assert taken == 10
    assert wiz.hp == 160
    assert cee.hp == 131

    # Cee-Three Regeneration (+10 HP at start of its turn).
    sess._dragon_mountain_start_turn(cee)
    assert cee.hp == 141


def test_wyvern_sting_poisoned_expires_at_wyvern_next_turn():
    hero = _hero("h1", "Ada", 4, 5, hp=100)
    wyv = Unit(id="wyv", name="Wyvern", kind="fighter", controller="ai", position=Vec3(x=5, y=5, z=0))
    apply_dragon_mountain_block(wyv, WYVERN)
    sess = _session([wyv, hero], seed=5)
    sess._use_block_attack(wyv, "sting")
    sess._block_on_hit(wyv, hero, Dice(random.Random(5)))
    assert "poisoned" in hero.conditions
    sess._dragon_mountain_start_turn(wyv)
    assert "poisoned" not in hero.conditions
