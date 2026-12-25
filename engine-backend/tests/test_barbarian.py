"""Classes → Barbarian / Path of the Berserker, SRD_CC_v5.2.pdf; see NOTICE."""
import pytest

from models import Unit, Vec3
from srd.barbarian import (enter_rage, end_turn, extend_rage, start_turn,
    rage_capacity, raging, record_attack_roll, frenzy_damage, unarmored_ac)
from srd.dice import Dice, ScriptedRng
from srd.saves import resolve_save
from srd.status import damage_after_traits
from combat import resolve_unit_attack


def barbarian(**kwargs):
    fields = dict(id='barbarian', name='Test', kind='fighter', class_kit='barbarian',
        controller='player', position=Vec3(x=0, y=0, z=0), class_level=3,
        subclass='berserker', strength=16, dexterity=14, constitution=15,
        armor_category='none', feature_uses={'rage': 3}, damage_modifier=3,
        attack_name='Greataxe', attack_bonus=5, damage_dice=1, damage_die=12, damage_type='slashing')
    fields.update(kwargs)
    return Unit(**fields)


def test_rage_cost_duration_and_extension_do_not_reset_ten_minute_limit():
    unit = barbarian()
    enter_rage(unit)
    assert unit.feature_uses['rage'] == 2 and not unit.bonus_available
    end_turn(unit)
    start_turn(unit)
    assert raging(unit)
    end_turn(unit)
    assert not raging(unit)
    unit.bonus_available = True
    enter_rage(unit)
    for _ in range(100):
        extend_rage(unit)
        end_turn(unit)
    assert not raging(unit)
    assert unit.feature_uses['rage'] == 1


@pytest.mark.parametrize('changes', [dict(armor_category='heavy'), dict(hp=0),
    dict(conditions=['incapacitated']), dict(bonus_available=False), dict(feature_uses={'rage': 0})])
def test_invalid_rage_is_atomic(changes):
    unit = barbarian(**changes)
    before = unit.model_dump()
    with pytest.raises(ValueError):
        enter_rage(unit)
    assert unit.model_dump() == before


def test_resistance_applies_once_and_stops_immediately_when_incapacitated():
    unit = barbarian(damage_resistances=['slashing'])
    enter_rage(unit)
    assert damage_after_traits(unit, 11, 'slashing') == 5
    assert damage_after_traits(unit, 11, 'piercing') == 5
    assert damage_after_traits(unit, 11, 'fire') == 11
    unit.conditions.append('incapacitated')
    assert damage_after_traits(unit, 11, 'piercing') == 11
    end_turn(unit)
    assert 'rage' not in unit.conditions


def test_reckless_first_roll_and_frenzy_own_turn_once_with_critical_dice():
    unit = barbarian()
    enter_rage(unit)
    record_attack_roll(unit, reckless=True, own_turn=True, enemy=True)
    with pytest.raises(ValueError):
        record_attack_roll(unit, reckless=True, own_turn=True, enemy=True)
    assert frenzy_damage(unit, Dice(ScriptedRng([3, 4])), own_turn=False) == 0
    assert frenzy_damage(unit, Dice(ScriptedRng([1, 2, 3, 4])), own_turn=True, critical=True) == 10
    assert frenzy_damage(unit, Dice(ScriptedRng([])), own_turn=True) == 0
    start_turn(unit)
    assert 'reckless_attack' not in unit.conditions
    assert 'frenzy_used' not in unit.feature_uses


def test_reckless_strength_weapon_advantage_and_rage_damage():
    unit = barbarian()
    enemy = barbarian(id='enemy', controller='ai', armor_class=10)
    enter_rage(unit)
    record_attack_roll(unit, reckless=True, own_turn=True, enemy=True)
    result = resolve_unit_attack(unit, enemy, Dice(ScriptedRng([2, 15, 6])))
    assert result.advantage and result.d20 == 15
    assert result.damage == 11  # d12 roll 6 + Strength 3 + Rage 2.


def test_danger_sense_and_rage_saves():
    unit = barbarian()
    enter_rage(unit)
    for ability in ('STR', 'DEX'):
        save = resolve_save(Dice(ScriptedRng([2, 16])), score=14, dc=15, ability=ability, target=unit)
        assert save.success and save.advantage
    unit.conditions.append('incapacitated')
    save = resolve_save(Dice(ScriptedRng([2])), score=14, dc=15, ability='DEX', target=unit)
    assert not save.advantage and not save.success


def test_rage_capacity_and_unarmored_defense():
    assert [rage_capacity(n) for n in (1, 2, 3, 4)] == [2, 2, 3, 3]
    assert unarmored_ac(14, 15) == 14
    assert unarmored_ac(14, 15, shield=True) == 16


def test_exploration_time_expires_rage_without_refunding_uses():
    from adventure.world import WorldSession
    from models import CharacterDraft
    from srd.character import finalize_character
    record = finalize_character(CharacterDraft(name='Barbarian', species_id='human',
        background_id='soldier', class_id='barbarian'))
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    enter_rage(unit)
    unit.conditions.append('reckless_attack')
    world._elapse(10)
    assert not {'rage', 'reckless_attack'}.intersection(unit.conditions)
    assert unit.feature_uses['rage'] == 1


def test_player_actions_rage_then_reckless_hit_include_frenzy():
    from game import GameSession
    from models import CastAction, SelectAction, AttackAction, SettleCombatAction
    game = GameSession(rng=ScriptedRng([12, 15, 6, 3, 4]))
    unit = barbarian(position=Vec3(x=7, y=7), granted_abilities=['rage', 'extend_rage'])
    enemy = barbarian(id='enemy', controller='ai', position=Vec3(x=7, y=6), hp=100,
        hp_max=100, armor_class=10, class_kit='fighter', subclass='')
    game.units = {unit.id: unit, enemy.id: enemy}
    game.apply(SelectAction(unit_id=unit.id))
    assert next(a for a in game.to_state().combat_actions if a.id == 'rage').enabled
    game.apply(CastAction(unit_id=unit.id, ability_id='rage'))
    game.apply(AttackAction(unit_id=unit.id, target_id=enemy.id, attack_id='reckless_attack'))
    game.apply(SettleCombatAction())
    assert enemy.hp == 82  # 6 + 3 STR + 2 Rage + 7 Frenzy.
    assert unit.feature_uses['rage'] == 2
    assert not unit.action_available and not unit.bonus_available


def test_primal_search_is_optional_and_validated_before_spending():
    from game import GameSession
    from models import SearchAction, SelectAction
    from srd.checks import resolve_skill_check
    unit = barbarian(wisdom=10, strength=18, skills=['perception'])
    game = GameSession()
    game.units = {unit.id: unit}
    game.apply(SelectAction(unit_id=unit.id))
    with pytest.raises(ValueError, match='active Rage'):
        game.apply(SearchAction(unit_id=unit.id, primal_knowledge=True))
    assert unit.action_available
    enter_rage(unit)
    actions = {a.id: a for a in game.to_state().combat_actions}
    assert actions['search'].enabled and actions['search_strength'].enabled
    normal = resolve_skill_check(Dice(ScriptedRng([10])), unit, 'perception', dc=15)
    primal = resolve_skill_check(Dice(ScriptedRng([2, 10])), unit, 'perception', dc=15,
        primal_knowledge=True)
    assert normal.modifier == 2 and not normal.success and not normal.advantage
    assert primal.modifier == 6 and primal.success and primal.advantage
    game.apply(SearchAction(unit_id=unit.id, primal_knowledge=True))
    assert not unit.action_available


def test_gold_only_barbarian_can_attack_and_make_opportunities_without_damage_dice():
    # Rules Glossary → Unarmed Strike / Opportunity Attacks, pinned SRD 5.2.
    from game import GameSession
    from models import CharacterDraft, AttackAction, SettleCombatAction, SelectAction
    from srd.character import finalize_character, unit_from_character
    from srd.opportunity import can_make_opportunity
    from combat import can_afford_attack
    record = finalize_character(CharacterDraft(name='Unarmed', species_id='human',
        background_id='sage', class_id='barbarian', class_equipment='B'))
    unit = unit_from_character(record, (7, 7), 'N')
    assert unit.attack_name == 'Unarmed Strike' and unit.damage_dice == 0
    assert can_afford_attack(unit) and can_make_opportunity(unit)
    enemy = barbarian(id='enemy', controller='ai', position=Vec3(x=7, y=6),
        hp=100, hp_max=100, armor_class=1, class_kit='fighter', subclass='')
    game = GameSession(rng=ScriptedRng([20]))
    game.units = {unit.id: unit, enemy.id: enemy}
    game.apply(SelectAction(unit_id=unit.id))
    game.apply(AttackAction(unit_id=unit.id, target_id=enemy.id))
    game.apply(SettleCombatAction())
    assert enemy.hp == 100 - (1 + (unit.strength - 10) // 2)
    assert not unit.action_available
    unit.strength = 6
    unit.damage_modifier = -1
    assert resolve_unit_attack(unit, enemy, Dice(ScriptedRng([20]))).damage == 0
