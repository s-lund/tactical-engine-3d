"""Dropping to 0 Hit Points / Healing, rules/SRD_CC_v5.2.pdf; see NOTICE."""
import pytest
from models import CastAction, EndTurnAction, Unit, Vec3
from srd.dice import Dice, ScriptedRng
from srd.dying import death_save, stabilize, recover_consciousness
from srd.status import damage_after_traits
from test_initiative import arena


def dice(*faces):
    return Dice(ScriptedRng(list(faces)))


def test_massive_damage_monster_death_and_healing_legality():
    game, hero, ally, enemy = arena()
    hero.hp, hero.hp_max = 6, 12
    game._hurt(hero, 18, dice(), damage_type='fire')
    assert hero.dead and hero.hp == 0
    game._hurt(enemy, enemy.hp, dice(), damage_type='fire')
    assert enemy.dead
    from srd.abilities import get_ability, legal_targets
    ally.position = Vec3(x=7, y=12, z=0)
    assert hero not in legal_targets(ally, get_ability('healing_word'), game.units.values())


def test_temp_hp_absorbs_but_damage_at_zero_still_causes_failures():
    game, hero, *_ = arena()
    hero.hp, hero.temp_hp = 0, 10
    game._hurt(hero, 2, dice(), critical=True)
    assert hero.hp == 0 and hero.temp_hp == 8 and hero.death_failures == 2
    game._hurt(hero, 1, dice())
    assert hero.dead


def test_immunity_does_not_break_stability():
    game, hero, *_ = arena()
    hero.hp = 0
    hero.damage_immunities = ['fire']
    stabilize(hero, dice(2))
    game._hurt(hero, 100, dice(), damage_type='fire')
    assert hero.stable and not hero.dead and hero.death_failures == 0


def test_death_rolls_stabilize_reset_and_resume_on_damage():
    game, hero, *_ = arena()
    hero.hp = 0
    for face in (10, 9, 10):
        death_save(hero, dice(face))
    assert (hero.death_successes, hero.death_failures) == (2, 1)
    death_save(hero, dice(10, 3))
    assert hero.stable and hero.recovery_rounds == 1800
    assert hero.death_successes == hero.death_failures == 0
    game._hurt(hero, 1, dice())
    assert not hero.stable and hero.death_failures == 1


def test_natural_twenty_recovers_without_standing_or_clearing_other_sleep():
    game, hero, *_ = arena()
    hero.hp = 0
    hero.status_sources = [dict(spell='sleep', source='other', conditions=['unconscious'])]
    death_save(hero, dice(20))
    assert hero.hp == 1 and not hero.stable
    assert 'prone' in hero.conditions and 'unconscious' in hero.conditions
    assert all(e['spell'] != 'zero_hp' for e in hero.status_sources)


def test_healing_removes_only_zero_hp_source():
    game, hero, *_ = arena()
    hero.hp = 1
    game._hurt(hero, 2, dice())
    assert 'unconscious' in hero.conditions
    hero.hp = 3
    recover_consciousness(hero)
    assert 'unconscious' not in hero.conditions and 'prone' in hero.conditions


def test_all_unconscious_party_gets_death_save_turn_instead_of_defeat():
    game, a, b, _ = arena()
    game.arena_encounter_id = 'test'
    a.hp = b.hp = 0
    game._roll_initiative()
    assert game.active_unit_id == a.id and not game.combat_over
    assert a.death_failures == 2
    game.apply(EndTurnAction())
    assert game.active_unit_id == b.id and not game.combat_over


def test_stabilize_action_and_reject_noop_before_spending():
    from srd.abilities import get_ability
    game, a, b, _ = arena()
    b.hp = 0
    game.rng = ScriptedRng([20, 2])
    game.selected_unit_id = a.id
    game.apply(CastAction(unit_id=a.id, ability_id='stabilize', target_id=b.id))
    assert b.stable and b.recovery_rounds == 1200 and not a.action_available
    a.action_available = True
    with pytest.raises(ValueError):
        game.apply(CastAction(unit_id=a.id, ability_id='stabilize', target_id=b.id))
    assert a.action_available


def test_temp_hp_still_requires_concentration_save():
    game, hero, *_ = arena()
    hero.temp_hp = 20
    hero.concentrating_ability = 'bless'
    hero.concentration_target_ids = [hero.id]
    game._hurt(hero, 2, dice(1), damage_type='fire')
    assert hero.hp == hero.hp_max and hero.temp_hp == 18
    assert not hero.concentrating_ability


@pytest.mark.parametrize('resist,vulnerable,immune,expected', [
    (False, False, False, 7), (True, False, False, 3),
    (False, True, False, 14), (True, True, False, 6), (True, True, True, 0),
])
def test_damage_defenses_order(resist, vulnerable, immune, expected):
    unit = Unit(id='u', name='Unit', kind='fighter', controller='player', position=Vec3(x=0,y=0,z=0))
    unit.damage_resistances = ['fire', 'all'] if resist else []
    unit.damage_vulnerabilities = ['fire', 'fire'] if vulnerable else []
    unit.damage_immunities = ['fire'] if immune else []
    assert damage_after_traits(unit, 7, 'fire') == expected
