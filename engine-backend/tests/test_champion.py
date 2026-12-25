"""Classes → Fighter → Champion, rules/SRD_CC_v5.2.pdf. See NOTICE."""
import pytest

from combat import hit_chance, resolve_unit_attack
from models import Unit, Vec3
from srd.checks import resolve_skill_check
from srd.dice import Dice, ScriptedRng
from adventure.progression import apply_class_level


def fighter(**overrides):
    fields = dict(id='f', name='Champion', kind='fighter', class_kit='fighter',
                  class_level=3, subclass='champion', controller='player',
                  position=Vec3(x=0, y=0, z=0), strength=16,
                  attack_bonus=5, damage_dice=1, damage_die=8, damage_modifier=3)
    fields.update(overrides)
    return Unit(**fields)


@pytest.mark.parametrize('kind,critical', [('melee', True), ('ranged_weapon', True), ('ranged_spell', False)])
def test_improved_critical_only_weapon_rolls_and_estimate_agree(kind, critical):
    attacker = fighter(attack_kind=kind)
    defender = fighter(id='enemy', controller='ai', armor_class=99, position=Vec3(x=5, y=0, z=0))
    result = resolve_unit_attack(attacker, defender, Dice(ScriptedRng([19, 4, 5])))
    assert result.critical is critical
    assert result.damage == (12 if critical else 0)
    assert hit_chance(attacker, defender) == (10 if critical else 5)


def test_natural_one_misses_and_disadvantage_selects_before_critical():
    attacker, defender = fighter(), fighter(id='enemy', armor_class=5)
    result = resolve_unit_attack(attacker, defender, Dice(ScriptedRng([19, 1])), extra_disadvantage=True)
    assert result.outcome == 'miss' and not result.critical


def test_athletics_advantage_cancels_poison_and_does_not_apply_to_other_skills():
    actor = fighter()
    result = resolve_skill_check(Dice(ScriptedRng([2, 17])), actor, 'athletics', dc=15)
    assert result.advantage and result.success and result.d20 == 17
    actor.conditions = ['poisoned']
    result = resolve_skill_check(Dice(ScriptedRng([12])), actor, 'athletics', dc=15)
    assert not result.advantage and not result.disadvantage and result.success
    actor.conditions = []
    assert not resolve_skill_check(Dice(ScriptedRng([12])), actor, 'acrobatics', dc=15).advantage


def test_fighter_subclass_granted_at_three_and_earlier_levels_do_not_crit_on_nineteen():
    actor = fighter(class_level=2, subclass='')
    defender = fighter(id='enemy', armor_class=99)
    assert not resolve_unit_attack(actor, defender, Dice(ScriptedRng([19]))).critical
    apply_class_level(actor, 3)
    assert actor.subclass == 'champion'
    assert resolve_unit_attack(actor, defender, Dice(ScriptedRng([19, 2, 3]))).critical
    legacy = fighter(class_level=4, subclass='', feature_uses={'second_wind': 0})
    from adventure.resources import advance_level
    advance_level(legacy, 4)
    assert legacy.subclass == 'champion'
    assert legacy.feature_uses['second_wind'] == 0
