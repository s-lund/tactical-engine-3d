"""SRD 5.2 The Order of Combat, Reactions and Spell Descriptions.

Canonical source: rules/SRD_CC_v5.2.pdf; attribution: NOTICE.
"""
import random
import pytest
from game import GameSession, _hero
from combat import apply_kind_stats
from models import Unit, Vec3, EndTurnAction, SelectAction, InitiativeOrderAction, ConfirmDeploymentAction, SettleCombatAction, SettleMoveAction
from srd.dice import ScriptedRng
from srd.abilities import get_ability


def arena(rolls=(18, 12, 9)):
    game = GameSession(random.Random(1))
    game.reset_arena(15, 15)
    a = _hero('a', 'First hero', 'mage', (7, 12), 'N')
    b = _hero('b', 'Second hero', 'fighter', (8, 12), 'N')
    enemy = apply_kind_stats(Unit(id='c', name='Enemy', kind='goblin_spear', controller='ai', position=Vec3(x=7,y=1,z=0), facing='S'))
    for u in (a, b, enemy):
        u.dexterity = 10
        u.hp = u.hp_max = 100
    game.units = {u.id: u for u in (a, b, enemy)}
    game.ai_policy = 'hold_and_shoot'
    game.rng = ScriptedRng(list(rolls) + [1]*100)
    return game, a, b, enemy


def settle(game):
    for _ in range(50):
        playback = game.to_state().playback
        if playback is None:
            return
        game.apply(SettleMoveAction() if playback.kind == 'move' else SettleCombatAction())
    pytest.fail('Playback did not terminate')


def test_roll_once_group_identical_monsters_choose_hero_tie_and_validate():
    game, a, b, c = arena((12, 12, 19))
    d = c.model_copy(deep=True, update={'id': 'd', 'position': Vec3(x=8,y=1,z=0)})
    game.units[d.id] = d
    game.deployment_pending = True
    state = game.apply(ConfirmDeploymentAction())
    assert state.initiative_ties == [['a', 'b']]
    assert game.initiative_counts == {'a':12, 'b':12, 'c':19, 'd':19}
    assert game.initiative_order == ['c', 'd', 'a', 'b']
    before = game.to_state().model_dump()
    with pytest.raises(ValueError):
        game.apply(InitiativeOrderAction(unit_ids=['a','a']))
    assert game.to_state().model_dump() == before
    with pytest.raises(ValueError, match='tied heroes'):
        game.apply(EndTurnAction())
    game.apply(InitiativeOrderAction(unit_ids=['b','a']))
    assert game.active_unit_id == 'b'
    assert game.round_number == 1
    with pytest.raises(ValueError, match='no Initiative tie'):
        game.apply(InitiativeOrderAction(unit_ids=['b','a']))
    with pytest.raises(ValueError, match='already been confirmed'):
        game.apply(ConfirmDeploymentAction())


def test_only_active_hero_acts_and_resources_reset_at_own_turn():
    game, a, b, c = arena()
    b.action_available = b.bonus_available = b.reaction_available = False
    b.movement_remaining = 0
    b.spell_slots_1 = 0
    game._roll_initiative()
    assert game.active_unit_id == 'a'
    assert not b.action_available and not b.reaction_available
    with pytest.raises(ValueError, match='active combatant'):
        game.apply(SelectAction(unit_id='b'))
    a.action_available = a.reaction_available = False
    game.apply(EndTurnAction())
    assert game.active_unit_id == 'b'
    assert b.action_available and b.bonus_available and b.reaction_available
    assert b.spell_slots_1 == 0
    assert not a.reaction_available
    game.apply(EndTurnAction())
    assert game.active_unit_id == 'a' and game.round_number == 2
    assert a.action_available and a.reaction_available


def test_surprise_is_explicit_and_uses_disadvantage_without_losing_turn():
    game, a, b, c = arena((18, 2, 12, 9))
    game.encounter = 'stumble'
    game.surprised_unit_ids = {'a'}
    game._roll_initiative()
    assert game.initiative_counts['a'] == 2
    assert game.initiative_rolls['a'] == [18,2]
    assert game.initiative_rolls['b'] == [12]
    assert game.active_unit_id == 'b'
    game.apply(EndTurnAction())
    assert game.active_unit_id == 'a' and a.action_available


@pytest.mark.parametrize('conditions,expected,rolls', [
    (['invisible'], 18, [2,18]),
    (['poisoned'], 2, [2,18]),
    (['incapacitated'], 2, [2,18]),
    (['invisible','poisoned'], 2, [2]),
])
def test_initiative_uses_existing_condition_check_rules(conditions, expected, rolls):
    game, a, b, c = arena(tuple(rolls) + (12,9))
    a.conditions = conditions
    game._roll_initiative()
    assert game.initiative_counts['a'] == expected
    assert game.initiative_rolls['a'] == rolls


def test_enemy_playback_stays_on_actor_and_refresh_does_not_advance():
    game, a, b, c = arena((12, 9, 18))
    c.position = Vec3(x=7,y=11,z=0)
    state = game._roll_initiative()
    assert state.active_unit_id == 'c' and state.playback
    assert not game._is_own_turn(a)
    before = game.to_state().model_dump()
    assert game.to_state().model_dump() == before
    with pytest.raises(ValueError):
        game.apply(EndTurnAction())
    settle(game)
    assert game.active_unit_id == 'a'


def test_downed_slot_death_save_healing_does_not_grant_resources():
    game, a, b, c = arena()
    b.hp = 0
    game._roll_initiative()
    game.apply(EndTurnAction())
    assert game.active_unit_id == 'b' and b.death_failures == 2
    game.apply(EndTurnAction())
    assert game.active_unit_id == 'a' and game.round_number == 2
    b.hp = 4
    game._stand_up(b)
    assert not b.action_available
    game.apply(EndTurnAction())
    assert game.active_unit_id == 'b' and b.action_available


def test_source_concentration_and_color_spray_wait_for_source_turn():
    game, a, b, c = arena()
    game._roll_initiative()
    game._begin_concentration(a, get_ability('bless'), [a,b])
    a.concentration_rounds_left = 2
    game._add_status(a, c, 'color_spray', ['blinded'], ends_left=2)
    game.apply(EndTurnAction())
    assert a.concentration_rounds_left == 2 and 'blinded' in c.conditions
    game.apply(EndTurnAction())
    assert a.concentration_rounds_left == 1 and 'blinded' in c.conditions
    game.apply(EndTurnAction())
    assert 'blinded' not in c.conditions


def test_hold_person_repeated_save_at_target_end_not_start():
    game, a, b, c = arena()
    game._roll_initiative()
    a.concentrating_ability = 'hold_person'
    a.concentration_rounds_left = 10
    a.concentration_target_ids = ['b']
    b.conditions += ['paralyzed','incapacitated']
    game.rng = ScriptedRng([20]*30)
    game.apply(EndTurnAction())
    assert game.active_unit_id == 'b' and 'paralyzed' in b.conditions
    game.apply(EndTurnAction())
    assert 'paralyzed' not in b.conditions and not a.concentrating_ability


def test_sleep_second_save_is_next_target_end_even_for_same_side():
    game, a, b, c = arena()
    game._roll_initiative()
    game._add_status(a, b, 'sleep', ['incapacitated'], concentration=True,
                     stage='drowsy', save_ends_left=1)
    game.rng = ScriptedRng([1]*30)
    game.apply(EndTurnAction())
    assert 'unconscious' not in b.conditions
    game.apply(EndTurnAction())
    assert 'unconscious' in b.conditions


def test_guiding_bolt_source_end_acid_target_end_and_dodge_start():
    game, a, b, c = arena()
    game._roll_initiative()
    b.guiding_bolt_advantage_sides = 2
    b.guiding_bolt_source_id = 'a'
    b.conditions += ['acid_arrow', 'vicious_mockery']
    b.timed_conditions['acid_arrow'] = 1
    game._set_timed(a, 'dodge', 1)
    game.apply(EndTurnAction())
    assert b.hp == 100 and b.guiding_bolt_advantage_sides == 1
    assert 'vicious_mockery' in b.conditions and 'dodge' in a.conditions
    game.rng = ScriptedRng([1]*20)
    game.apply(EndTurnAction())
    assert b.hp == 98 and 'vicious_mockery' not in b.conditions
    assert 'dodge' not in a.conditions
    game.apply(EndTurnAction())
    assert b.guiding_bolt_advantage_sides == 0


def test_opportunity_reaction_does_not_become_another_heros_own_turn():
    game, a, b, c = arena()
    game._roll_initiative()
    assert game._is_own_turn(a) and not game._is_own_turn(b)
    b.reaction_available = False
    a.conditions.append('disengage')
    game.apply(EndTurnAction())
    assert 'disengage' not in a.conditions
    assert game._is_own_turn(b) and b.reaction_available
    assert not game._is_own_turn(a)


def test_world_clock_counts_rounds_and_equipment_respects_active_actor():
    from adventure.world import WorldSession
    from adventure.equipment import EquipmentWorld
    game, a, b, c = arena()
    world = WorldSession(rng=random.Random(1))
    world.game = game
    world.mode = 'combat'
    before = world.elapsed_rounds
    game._roll_initiative()
    equipment = EquipmentWorld()
    equipment.game = game
    assert equipment._switch_allowed('a')
    assert not equipment._switch_allowed('b')
    world.apply(EndTurnAction())
    assert world.elapsed_rounds == before
    world.apply(EndTurnAction())
    assert game.round_number == 2
    assert world.elapsed_rounds == before + 1
