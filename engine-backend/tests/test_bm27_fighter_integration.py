"""Real action consumers: Fighter/Attack/Unarmed Strike, SRD_CC_v5.2.pdf pp48,177,190.

These deterministic engine cases prove mechanics, not earned campaign/UI use.
See NOTICE.
"""
import random

import pytest

from game import GameSession, _hero
from grid import Grid
from models import (AreaEffect, ArmAction, AttackAction, CastAction, DecideAction, SelectAction,
                    SettleCombatAction, SettleMoveAction, Unit, Vec2, Vec3)
from srd.dice import ScriptedRng


def encounter(*, level=5, light=False, one_handed=False):
    game = GameSession(random.Random(7))
    game._clear_arena_hooks()
    game.grid = Grid(width=8, height=8)
    hero = _hero('champion', 'Champion', 'fighter', (2, 2), 'S')
    hero.class_level, hero.subclass = level, 'champion'
    hero.feature_uses['second_wind'] = 3
    hero.feature_uses['action_surge'] = 1
    hero.granted_abilities = ['second_wind', 'action_surge']
    hero.mastery_weapons = []
    hero.origin_feat = ''
    hero.free_hands = 1
    if one_handed:
        hero.attack_name = 'Longsword'
        hero.damage_dice, hero.damage_die = 1, 8
        hero.weapon_properties = ['versatile']
    if light:
        hero.attack_name = 'Shortsword'
        hero.damage_dice, hero.damage_die = 1, 6
        hero.weapon_properties = ['light']
        hero.offhand_profile = dict(attack_name='Dagger', damage_dice=1, damage_die=4,
                                    damage_modifier=3, damage_type='piercing')
    target = Unit(id='enemy', name='Target', kind='goblin_spear', controller='ai',
                  position=Vec3(x=3, y=2, z=0), hp=300, hp_max=300, armor_class=10)
    game.units = {hero.id: hero, target.id: target}
    game.active_side = 'player'
    game.initiative_order = [hero.id, target.id]
    game.initiative_counts = {hero.id: 12, target.id: 6}
    game.initiative_rolls = {hero.id: [12], target.id: [6]}
    game.active_unit_id = hero.id
    game.selected_unit_id = hero.id
    game.deployment_pending = False
    game.rng = ScriptedRng(([10, 3] if light or one_handed else [10, 3, 3]) * 100)
    return game, hero, target


def strike(game, hero, target, attack_id=None):
    game.apply(AttackAction(unit_id=hero.id, target_id=target.id, attack_id=attack_id))
    game.apply(SettleCombatAction())


def test_two_real_strikes_use_one_action_then_refuse_third_without_rng_or_damage():
    game, hero, target = encounter()
    strike(game, hero, target)
    assert not hero.action_available and game._remaining_attack_strikes(hero) == 1
    state = game.apply(SelectAction(unit_id=hero.id))
    weapon = next(row for row in state.combat_actions if row.group == 'attack')
    assert weapon.enabled and weapon.detail == 'Attack action: 1 attack remaining.'
    assert any(row.unit_id == target.id for row in state.attackable_unit_ids)
    strike(game, hero, target)
    before = target.hp, list(game.combat_log), list(game.rng._rolls)
    with pytest.raises(ValueError, match='Cannot attack'):
        strike(game, hero, target)
    assert (target.hp, list(game.combat_log), list(game.rng._rolls)) == before


def test_level_four_keeps_one_attack():
    game, hero, target = encounter(level=4)
    strike(game, hero, target)
    assert game._remaining_attack_strikes(hero) == 0
    with pytest.raises(ValueError):
        strike(game, hero, target)


def test_armed_weapon_retains_guidance_for_remaining_strike_then_clears_after_last():
    from combat import attack_action_id
    game, hero, target = encounter()
    action_id = attack_action_id(hero.attack_name)
    game.apply(ArmAction(unit_id=hero.id, action_id=action_id))
    strike(game, hero, target)
    assert game.to_state().armed_action_id == action_id
    strike(game, hero, target)
    state = game.to_state()
    assert state.armed_action_id is None and not state.attackable_unit_ids


def test_action_surge_gives_its_own_two_strikes_and_no_magic_from_a_remainder():
    game, hero, target = encounter()
    game.apply(CastAction(unit_id=hero.id, ability_id='action_surge'))
    game.apply(SettleCombatAction())
    for remaining in [1, 0, 1, 0]:
        strike(game, hero, target)
        assert game._remaining_attack_strikes(hero) == remaining
    assert not hero.action_available and not hero.extra_action
    with pytest.raises(ValueError):
        strike(game, hero, target)
    game, hero, target = encounter()
    hero.granted_abilities.append('fire_bolt')
    strike(game, hero, target)
    with pytest.raises(ValueError, match='Action'):
        game.apply(CastAction(unit_id=hero.id, ability_id='fire_bolt', target_id=target.id))
    assert game._remaining_attack_strikes(hero) == 1


def test_grapple_cast_transport_spends_an_attack_strike_and_retains_one_weapon_strike():
    game, hero, target = encounter(one_handed=True)
    game.apply(CastAction(unit_id=hero.id, ability_id='grapple', target_id=target.id))
    game.apply(SettleCombatAction())
    assert not hero.action_available and game._remaining_attack_strikes(hero) == 1
    strike(game, hero, target)
    assert game._remaining_attack_strikes(hero) == 0
    game, hero, target = encounter(one_handed=True)
    strike(game, hero, target)
    grapple = next(row for row in game.to_state().combat_actions if row.id == 'grapple')
    assert grapple.enabled
    game.apply(CastAction(unit_id=hero.id, ability_id='grapple', target_id=target.id))
    assert game._remaining_attack_strikes(hero) == 0


def test_light_extra_attack_follows_two_main_strikes_without_creating_another_budget():
    game, hero, target = encounter(light=True)
    strike(game, hero, target)
    assert game._uses_light_attack(hero) is False
    weapon = next(row for row in game.to_state().combat_actions if row.group == 'attack')
    assert weapon.label == hero.attack_name
    strike(game, hero, target)
    assert game._uses_light_attack(hero)
    strike(game, hero, target)
    assert not hero.bonus_available and game._remaining_attack_strikes(hero) == 0
    with pytest.raises(ValueError):
        strike(game, hero, target)


def test_turn_and_arena_boundaries_close_budget_and_incapacitated_remainder_refuses():
    game, hero, target = encounter()
    strike(game, hero, target)
    hero.conditions.append('stunned')
    before = target.hp
    with pytest.raises(ValueError):
        strike(game, hero, target)
    assert target.hp == before
    hero.conditions.clear()
    game._end_individual_turn(hero)
    assert not game._attack_actions
    game._start_individual_turn(hero)
    game.selected_unit_id = hero.id
    strike(game, hero, target)
    assert game._remaining_attack_strikes(hero) == 1
    game._clear_arena_hooks()
    assert not game._attack_actions


def activate_shift(game, hero):
    game.apply(CastAction(unit_id=hero.id, ability_id='second_wind'))
    state = game.apply(SettleCombatAction())
    assert state.pending_decision.label == 'Tactical Shift'
    return state.pending_decision


@pytest.mark.parametrize('blocked,missing', [(False, 0), (True, 2), (False, 2)])
def test_real_second_wind_last_use_awards_shift_at_full_or_blocked_hp(blocked, missing):
    game, hero, enemy = encounter()
    hero.hp -= missing
    before_hp = hero.hp
    hero.movement_remaining = 0
    hero.feature_uses['second_wind'] = 1
    if blocked:
        hero.conditions.append('healing_blocked')
    pending = activate_shift(game, hero)
    assert hero.hp == (before_hp if blocked else hero.hp_max)
    assert not hero.bonus_available and hero.feature_uses['second_wind'] == 0
    assert hero.action_available
    game.apply(DecideAction(decision_id=pending.id, option_id='2,4'))
    game.apply(SettleMoveAction())
    assert (hero.position.x, hero.position.y) == (2, 4)
    assert hero.movement_remaining == 0 and enemy.reaction_available
    assert game.pending_decision is None
    with pytest.raises(ValueError, match='no longer pending'):
        game.apply(DecideAction(decision_id=pending.id, option_id='2,4'))


def test_shift_skip_keeps_paid_use_and_a_whole_action_no_op_refuses_atomically():
    game, hero, enemy = encounter()
    pending = activate_shift(game, hero)
    game.apply(DecideAction(decision_id=pending.id, option_id='skip'))
    assert hero.feature_uses['second_wind'] == 2 and not hero.bonus_available
    assert (hero.position.x, hero.position.y) == (2, 2)
    for level, movement_max in [(4, 6), (5, 0)]:
        game, hero, enemy = encounter(level=level)
        hero.movement_max = movement_max
        before = hero.model_dump(), list(game.rng._rolls), list(game.combat_log)
        with pytest.raises(ValueError, match='full Hit Points'):
            game.apply(CastAction(unit_id=hero.id, ability_id='second_wind'))
        assert (hero.model_dump(), list(game.rng._rolls), list(game.combat_log)) == before


def test_shift_use_rechecks_living_state_and_actual_full_footprint_without_clearing_choice():
    game, hero, enemy = encounter()
    enemy.position = Vec3(x=7, y=7, z=0)
    hero.footprint_w = hero.footprint_h = 2
    pending = activate_shift(game, hero)
    assert any(option.id == '5,2' for option in pending.options)
    game.units['wall'] = enemy.model_copy(deep=True, update={
        'id': 'wall', 'controller': 'scenery', 'position': Vec3(x=6, y=2, z=0)})
    before = hero.model_dump(), list(game.rng._rolls)
    with pytest.raises(ValueError, match='no longer available'):
        game.apply(DecideAction(decision_id=pending.id, option_id='5,2'))
    assert game.pending_decision.id == pending.id
    assert (hero.model_dump(), list(game.rng._rolls)) == before
    del game.units['wall']
    # Transactional refusal restores copied live objects; mutate that live actor.
    hero = game.units[hero.id]
    hero.conditions.append('stunned')
    with pytest.raises(ValueError, match='no longer available'):
        game.apply(DecideAction(decision_id=pending.id, option_id='5,2'))
    assert game.pending_decision.id == pending.id


def test_queued_feature_beat_rechecks_current_speed_and_preserves_normal_movement():
    game, hero, enemy = encounter()
    pending = activate_shift(game, hero)
    game.apply(DecideAction(decision_id=pending.id, option_id='2,5'))
    before = hero.movement_remaining
    hero.movement_max = 2
    game.apply(SettleMoveAction())
    assert (hero.position.x, hero.position.y) == (2, 3)
    assert hero.movement_remaining == before and game._pending is None


def test_shift_web_entry_stops_the_next_free_beat_instead_of_bypassing_restraint():
    game, hero, enemy = encounter()
    enemy.position = Vec3(x=7, y=7, z=0)
    enemy.area_effects = [AreaEffect(id='real-web', ability_id='web', source_id=enemy.id,
        origin=Vec2(x=2, y=3), tiles=[Vec2(x=x, y=3) for x in range(8)], slot_level=2)]
    pending = activate_shift(game, hero)
    game.apply(DecideAction(decision_id=pending.id, option_id='2,4'))
    assert game._pending.path[-1] == (2, 3) and game._playback_queue
    before = hero.movement_remaining
    game.rng = ScriptedRng([1] * 20)
    game.apply(SettleMoveAction())
    assert (hero.position.x, hero.position.y) == (2, 3)
    assert 'restrained' in hero.conditions
    assert hero.movement_remaining == before and game._pending is None


@pytest.mark.parametrize('action_available,bonus_available', [(True, False), (False, True)])
def test_quickened_first_grapple_uses_attack_action_admission_and_refuses_atomically(
        action_available, bonus_available):
    game, hero, enemy = encounter(one_handed=True)
    hero.class_kit, hero.class_level, hero.subclass = 'sorcerer', 2, ''
    hero.feature_uses['sorcery_points'] = 2
    hero.metamagic_choices = []  # Existing legacy Quickened transport.
    hero.granted_abilities.extend(['metamagic_quickened', 'grapple'])
    game.apply(CastAction(unit_id=hero.id, ability_id='metamagic_quickened'))
    game.apply(SettleCombatAction())
    hero.action_available, hero.bonus_available = action_available, bonus_available
    assert 'quickened' in hero.conditions
    from srd.abilities import get_ability
    enabled, reason, _ = game._ability_enablement(hero, get_ability('grapple'), game.units.values())
    assert enabled is action_available, reason
    if action_available:
        game.apply(CastAction(unit_id=hero.id, ability_id='grapple', target_id=enemy.id))
        assert not hero.action_available and not hero.bonus_available
        assert game._remaining_attack_strikes(hero) == 0
    else:
        before = hero.model_dump(), enemy.model_dump(), list(game.rng._rolls), list(game.combat_log)
        with pytest.raises(ValueError, match='Action'):
            game.apply(CastAction(unit_id=hero.id, ability_id='grapple', target_id=enemy.id))
        assert (hero.model_dump(), enemy.model_dump(), list(game.rng._rolls), list(game.combat_log)) == before


def test_feature_use_preserves_enemy_discovery_stop_and_paid_award():
    game, hero, enemy = encounter()
    game.grid = Grid(width=12, height=12)
    hero.position = Vec3(x=2, y=5, z=0)
    hero.movement_max = 20
    hero.movement_remaining = 0
    enemy.position = Vec3(x=6, y=5, z=0)
    game.units['wall'] = Unit(id='wall', name='Wall', kind='grain_sacks', controller='scenery',
        position=Vec3(x=4, y=3, z=0), footprint_h=5, cover_degree='total')
    pending = activate_shift(game, hero)
    result = game._decision_data['paths'][(6, 2)]
    clipped, _ = game._discovery_path(hero, result.path, result.facings)
    assert 1 < len(clipped) < len(result.path)
    game.apply(DecideAction(decision_id=pending.id, option_id='6,2'))
    assert game._pending.path == clipped
    game.apply(SettleMoveAction())
    assert (hero.position.x, hero.position.y) == clipped[-1]
    assert hero.movement_remaining == 0 and hero.feature_uses['second_wind'] == 2
    assert not hero.bonus_available and enemy.reaction_available
