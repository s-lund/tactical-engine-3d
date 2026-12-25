"""Tests for SRD 5.2 Underwater Combat (p. 16), Swimming (p. 189), and Suffocation (p. 189)."""
from __future__ import annotations

import random

from combat import attack_roll_preview, resolve_unit_attack
from game import GameSession
from models import Unit, Vec3
from srd.creatures_smoking_bay import (
    DRAGON_TURTLE,
    WATER_ELEMENTAL,
    apply_smoking_bay_block,
    resolve_steam_breath,
    resolve_whelm_save,
)
from srd.dice import Dice
from srd.sheets import apply_sheet
from srd.underwater import (
    apply_underwater_arena_state,
    assess_dive_readiness,
    can_breathe_underwater,
    max_breath_rounds,
    recover_breath,
    resolve_rough_water_check,
    set_underwater_meta,
    swim_movement_cost_multiplier,
    tick_underwater_breath_end_of_turn,
    underwater_fire_resistance,
    underwater_weapon_attack_rule,
)


def _hero(uid: str, *, kind: str = "fighter", x: int = 2, y: int = 2, dmg_type: str = "slashing") -> Unit:
    u = apply_sheet(
        Unit(
            id=uid,
            name=uid.title(),
            kind=kind,  # type: ignore[arg-type]
            controller="player",
            position=Vec3(x=x, y=y, z=0),
            facing="E",
        )
    )
    u.damage_type = dmg_type
    return u


def test_impeded_weapons_srd_p16():
    # Melee non-Piercing without Swim Speed -> Disadvantage
    fighter = _hero("f1", dmg_type="slashing")
    r_slash = underwater_weapon_attack_rule(
        fighter, attack_kind="melee", damage_type="slashing", underwater=True
    )
    assert r_slash.disadvantage and not r_slash.auto_miss

    # Melee Piercing without Swim Speed -> Normal (no Disadvantage)
    r_pierce = underwater_weapon_attack_rule(
        fighter, attack_kind="melee", damage_type="piercing", underwater=True
    )
    assert not r_pierce.disadvantage and not r_pierce.auto_miss

    # Melee non-Piercing WITH Swim Speed -> Normal
    set_underwater_meta(fighter, swim_feet=40)
    r_swim = underwater_weapon_attack_rule(
        fighter, attack_kind="melee", damage_type="slashing", underwater=True
    )
    assert not r_swim.disadvantage

    # Ranged weapon within normal range -> Disadvantage; beyond normal range -> Auto-miss!
    archer = _hero("r1", kind="ranger", dmg_type="piercing")
    archer.attack_kind = "ranged_weapon"
    archer.range_feet = 80
    r_near = underwater_weapon_attack_rule(
        archer,
        attack_kind="ranged_weapon",
        damage_type="piercing",
        distance_feet=30.0,
        normal_range_feet=80,
        underwater=True,
    )
    assert r_near.disadvantage and not r_near.auto_miss
    r_far = underwater_weapon_attack_rule(
        archer,
        attack_kind="ranged_weapon",
        damage_type="piercing",
        distance_feet=100.0,
        normal_range_feet=80,
        underwater=True,
    )
    assert r_far.auto_miss and r_far.disadvantage


def test_live_combat_underwater_preview_and_auto_miss():
    attacker = _hero("archer", kind="ranger", x=1, y=1, dmg_type="piercing")
    attacker.attack_kind = "ranged_weapon"
    attacker.range_feet = 20  # 4 squares normal range
    defender = _hero("target", x=8, y=1, dmg_type="piercing")
    defender.controller = "ai"
    set_underwater_meta(attacker, submerged=True)
    set_underwater_meta(defender, submerged=True)

    preview = attack_roll_preview(attacker, defender, [attacker, defender])
    assert preview.hit_chance == 0
    assert preview.disadvantage

    res = resolve_unit_attack(attacker, defender, Dice(random.Random(42)), [attacker, defender])
    assert res.outcome == "miss"
    assert res.damage == 0


def test_underwater_fire_resistance_and_dragon_turtle_bypass():
    assert underwater_fire_resistance(underwater=True, damage_type="fire")
    assert not underwater_fire_resistance(underwater=False, damage_type="fire")
    assert not underwater_fire_resistance(underwater=True, damage_type="cold")
    assert not underwater_fire_resistance(
        underwater=True,
        damage_type="fire",
        bypass_underwater_fire_resistance=True,
    )

    # Live GameSession._hurt verifies underwater Fire halving AND Dragon Turtle bypass!
    game = GameSession(random.Random(7))
    hero = _hero("h1", x=3, y=3)
    hero.hp = hero.hp_max = 100
    hero.damage_resistances = []
    dt = apply_sheet(Unit(id="dt", name="Dragon Turtle", kind="fighter", controller="ai", position=Vec3(x=5, y=3, z=0), facing="W"))
    apply_smoking_bay_block(dt, DRAGON_TURTLE)
    dt.kind = "hydra"
    game.units = {hero.id: hero, dt.id: dt}
    game.configure_underwater_arena(depth_feet=40)

    # Ordinary Fire damage underwater is halved (20 -> 10)
    taken_normal = game._hurt(hero, 20, Dice(random.Random(7)), damage_type="fire")
    assert taken_normal == 10

    # Dragon Turtle Fire damage bypasses underwater Fire Resistance (20 -> 20)
    taken_dt = game._hurt(hero, 20, Dice(random.Random(7)), damage_type="fire", source=dt)
    assert taken_dt == 20


def test_suffocation_srd_p189_exhaustion_and_recovery():
    hero = _hero("diver")
    hero.constitution = 12  # +1 mod -> 2 minutes = 20 rounds
    assert max_breath_rounds(12) == 20
    assert max_breath_rounds(6) == 5  # minimum 30 seconds = 5 rounds

    set_underwater_meta(hero, submerged=True, breath_rounds_remaining=1, suffocation_exhaustion=0)
    t1 = tick_underwater_breath_end_of_turn(hero, underwater=True)
    assert t1.breath_rounds_remaining == 0 and t1.exhaustion_gained == 0

    for expected_exh in range(1, 6):
        res = tick_underwater_breath_end_of_turn(hero, underwater=True)
        assert res.total_suffocation_exhaustion == expected_exh
        assert not res.died_of_suffocation

    # Regaining breath removes ALL suffocation Exhaustion immediately (SRD 5.2 p. 189)!
    removed = recover_breath(hero)
    assert removed == 5
    assert "suffocating" not in hero.conditions

    # Whelm choking without Water Breathing kills at Exhaustion 6
    set_underwater_meta(hero, breath_rounds_remaining=10, suffocation_exhaustion=5, choking=True)
    fatal = tick_underwater_breath_end_of_turn(hero, underwater=True, whelmed=True)
    assert fatal.died_of_suffocation
    assert hero.dead


def test_swimming_cost_rough_water_and_dive_readiness():
    hero = _hero("swimmer", dmg_type="slashing")
    assert swim_movement_cost_multiplier(hero, underwater=True) == 2
    assert swim_movement_cost_multiplier(hero, underwater=True, in_difficult_terrain=True) == 3

    hero.conditions.append("freedom_of_movement")
    assert swim_movement_cost_multiplier(hero, underwater=True, in_difficult_terrain=True) == 1
    chk = resolve_rough_water_check(hero, Dice(random.Random(1)))
    assert chk.auto_passed and chk.succeeded

    hero2 = _hero("diver2", dmg_type="slashing")
    report_unprep = assess_dive_readiness([hero2], depth_feet=80, rough_water=True)
    assert not report_unprep.all_can_breathe
    assert len(report_unprep.warnings) >= 3

    hero2.conditions.append("water_breathing")
    assert can_breathe_underwater(hero2)
    report_prep = assess_dive_readiness([hero2], depth_feet=80, pillar_blessing_active=True)
    assert report_prep.all_can_breathe and report_prep.can_attempt_dive


def test_water_elemental_freeze_and_whelm_live_in_game():
    game = GameSession(random.Random(11))
    hero = _hero("h1", x=2, y=2)
    hero.hp = hero.hp_max = 80
    we = apply_sheet(Unit(id="we1", name="Water Elemental", kind="fighter", controller="ai", position=Vec3(x=3, y=2, z=0), facing="W"))
    apply_smoking_bay_block(we, WATER_ELEMENTAL)
    we.kind = "ochre_jelly"
    game.units = {hero.id: hero, we.id: we}
    game.configure_underwater_arena(depth_feet=50)

    speed_before = we.speed_feet
    game._hurt(we, 12, Dice(random.Random(11)), damage_type="cold")
    assert we.speed_feet == speed_before - 20
    assert "frozen_slow" in we.conditions

    game._smoking_bay_end_turn(we)
    assert we.speed_feet == speed_before
    assert "frozen_slow" not in we.conditions

    # Test Whelm & Steam Breath resolvers
    whelm_res = resolve_whelm_save(we, hero, Dice(random.Random(3)))
    assert whelm_res["save_dc"] == 15
    assert whelm_res["damage"] > 0

    dt = apply_sheet(Unit(id="dt1", name="Dragon Turtle", kind="fighter", controller="ai", position=Vec3(x=5, y=5, z=0), facing="W"))
    apply_smoking_bay_block(dt, DRAGON_TURTLE)
    dt.kind = "hydra"
    breath = resolve_steam_breath(dt, [hero], Dice(random.Random(5)), underwater=True)
    assert breath[0]["save_dc"] == 19
    assert breath[0]["underwater_resistance_bypassed"] is True
    assert breath[0]["damage"] > 0
