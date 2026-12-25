"""Actual Fly dispatch/clock/fall, not earned campaign acceptance.

Fly p133, Falling/Flying p182, Hover p183, Speed p188,
rules/SRD_CC_v5.2.pdf; see NOTICE. Body/support dimensions are authored.
"""
from copy import deepcopy

import pytest

from adventure.progression import apply_class_level
from game_botanical_flight_sources import checked_fly_source
from game_spell_slot_turn import PAID_SPELL_SLOT_TURN_REASON
from models import (ActionRequest, ArmAction, CastAction, FlightMoveAction,
                    SettleCombatAction, SettleMoveAction, Vec3)
from srd.dice import Dice
from test_bm29a_flight import fresh
from test_bm29a_flight_sources import register


def ready():
    game, target = fresh()
    for actor in game.units.values():
        actor.status_sources = []
        actor.concentrating_ability = ''
        actor.concentration_target_ids = []
        actor.concentration_rounds_left = 0
        if actor.controller == 'player':
            apply_class_level(actor, 5)
            record = game.consumable_stock.characters[actor.id]
            record.class_level, record.subclass = actor.class_level, actor.subclass
            record.hp, record.hp_max = actor.hp, actor.hp_max
    caster = game.units['sorcerer']
    target.position = Vec3(x=11, y=11, z=0)
    game.deployment_pending, game.show_deployment_zone = False, False
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    return game, caster, target


def cast(game, caster, *ids):
    return game.apply(CastAction(unit_id=caster.id, ability_id='fly',
                                target_ids=list(ids), confirm=True))


def settle(game):
    while game._pending is not None:
        game.apply(SettleCombatAction())


def test_actual_cast_preview_cancel_confirmation_and_paid_source():
    game, caster, target = ready()
    before, rng = deepcopy(game.units), game.rng.getstate()
    state = game.apply(CastAction(unit_id=caster.id, ability_id='fly', target_id=target.id))
    assert state.selected_target_ids == [target.id]
    assert game.units == before and game.rng.getstate() == rng
    game.apply(ArmAction(unit_id=caster.id, action_id=None))
    assert game.units == before
    result = cast(game, caster, target.id)
    assert caster.spell_slots_3 == before[caster.id].spell_slots_3 - 1
    assert not caster.action_available and caster.bonus_available
    assert caster.concentrating_ability == 'fly' and caster.concentration_rounds_left == 100
    assert caster.concentration_target_ids == [target.id]
    assert target.conditions == before[target.id].conditions
    assert target.movement_mode == 'ground' and target.flight_altitude_feet == 0
    row = target.status_sources[0]
    assert set(row) == {'spell', 'source', 'side', 'conditions', 'concentration',
                        'slot', 'rounds', 'dc', 'metamagic'}
    assert checked_fly_source(game, target).effective_fly_speed_feet == 60
    assert result.playback.ability_id == 'fly' and result.playback.impact.asset == 'fly'


@pytest.mark.parametrize('ids', [('missing',), ('enemy',), ('fighter', 'fighter'),
                              ('fighter', 'cleric'), ()])
def test_refused_targets_preserve_resources_and_rng(ids):
    game, caster, _ = ready()
    before, rng = deepcopy(game.units), game.rng.getstate()
    with pytest.raises(ValueError):
        cast(game, caster, *ids)
    assert game.units == before and game.rng.getstate() == rng


def test_measured_touch_height_rejects_floor_to_gallery_then_distant_allows():
    game, caster, target = ready()
    caster.position = Vec3(x=3, y=3, z=0)
    target.position = Vec3(x=3, y=2, z=0)
    ability = game._effective_ability(caster, __import__('srd.abilities', fromlist=['get_ability']).get_ability('fly'))
    assert target not in game._fly_targets(caster, ability)
    caster.metamagic_choices = ['distant', 'extended']
    caster.metamagic_readied = 'distant'
    caster.feature_uses['sorcery_points'] = 5
    cast(game, caster, target.id)
    assert caster.feature_uses['sorcery_points'] == 4
    assert target.status_sources[0]['metamagic'] == {'option': 'distant'}


def test_twinned_paid_three_effective_four_two_actual_targets():
    game, caster, target = ready()
    caster.metamagic_choices, caster.metamagic_readied = ['twinned'], 'twinned'
    caster.feature_uses['sorcery_points'] = 5
    slots = caster.spell_slots_3
    cast(game, caster, caster.id, target.id)
    assert caster.spell_slots_3 == slots - 1 and caster.feature_uses['sorcery_points'] == 4
    assert set(caster.concentration_target_ids) == {caster.id, target.id}
    assert caster.status_sources[0]['slot'] == target.status_sources[0]['slot'] == 4


def test_extended_one_source_clock_and_expiry_fall_exactly_once():
    game, caster, target = ready()
    caster.metamagic_choices, caster.metamagic_readied = ['extended'], 'extended'
    caster.feature_uses['sorcery_points'] = 5
    cast(game, caster, target.id)
    settle(game)
    assert caster.concentration_rounds_left == target.status_sources[0]['rounds'] == 200
    target.movement_mode, target.flight_altitude_feet = 'flight', 15
    hp = target.hp
    caster.concentration_rounds_left = 1
    game._tick_concentration('player', unit_id=caster.id)
    assert target.movement_mode == 'ground' and target.flight_altitude_feet == 0
    assert 1 <= hp - target.hp <= 6 and 'prone' in target.conditions
    after, rng = deepcopy(game.units), game.rng.getstate()
    assert game._settle_lost_flight() == ()
    assert game.units == after and game.rng.getstate() == rng


@pytest.mark.parametrize('condition', ['prone', 'incapacitated', 'restrained'])
def test_other_caster_hover_retained_when_recipient_cannot_move(condition):
    game, caster, target = ready()
    cast(game, caster, target.id)
    settle(game)
    target.movement_mode, target.flight_altitude_feet = 'flight', 10
    target.conditions.append(condition)
    before, rng = deepcopy(game.units), game.rng.getstate()
    assert game._settle_lost_flight() == ()
    assert game.units == before and game.rng.getstate() == rng


def test_recast_replaces_source_atomically_without_false_fall():
    game, caster, target = ready()
    cast(game, caster, target.id)
    settle(game)
    target.movement_mode, target.flight_altitude_feet = 'flight', 5
    # Spellcasting p105, rules/SRD_CC_v5.2.pdf: no second paid cast this turn.
    before, rng = deepcopy(game.units), game.rng.getstate()
    paid = deepcopy(game._spell_slot_turn)
    with pytest.raises(ValueError, match=PAID_SPELL_SLOT_TURN_REASON):
        cast(game, caster, target.id)
    assert game.units == before and game.rng.getstate() == rng
    assert game._spell_slot_turn == paid
    # Optional-check refusal restores the graph; use its current actors.
    caster, target = game.units[caster.id], game.units[target.id]
    # Use the real individual end/start consumers, including source clocks.
    game._end_individual_turn(caster)
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    assert caster.spell_slots_3 == before[caster.id].spell_slots_3
    assert caster.concentration_rounds_left == 99
    assert not game._spell_slot_turn.paid_casts
    hp, rng = target.hp, game.rng.getstate()
    # Distant is necessary to retain actual Touch after target is aloft.
    caster.metamagic_choices, caster.metamagic_readied = ['distant'], 'distant'
    caster.feature_uses['sorcery_points'] = 5
    cast(game, caster, target.id)
    assert target.hp == hp and game.rng.getstate() == rng
    assert target.movement_mode == 'flight' and len(target.status_sources) == 1
    assert caster.spell_slots_3 == before[caster.id].spell_slots_3 - 1
    assert not caster.action_available and caster.bonus_available
    assert caster.feature_uses['sorcery_points'] == 4


def test_remaining_provider_prevents_fall_then_last_loss_settles():
    game, caster, target = ready()
    cast(game, caster, target.id)
    settle(game)
    register(game.units['cleric'], target)
    target.movement_mode, target.flight_altitude_feet = 'flight', 15
    hp = target.hp
    game._end_concentration(caster.id)
    assert target.movement_mode == 'flight' and target.hp == hp
    game._end_concentration('cleric')
    assert target.movement_mode == 'ground' and target.hp < hp


def test_short_fall_avoids_damage_and_prone_and_no_collision_damage():
    game, _, target = ready()
    target.position = Vec3(x=5, y=7, z=0)
    target.movement_mode, target.flight_altitude_feet = 'flight', 5
    enemy = game.units['enemy']
    hp, enemy_before, rng = target.hp, deepcopy(enemy), game.rng.getstate()
    result = game._settle_lost_flight()[0]
    assert result.drop_feet == 5 and result.taken_damage == 0
    assert result.overlapping_ids == ('enemy',)
    assert target.hp == hp and 'prone' not in target.conditions
    assert enemy == enemy_before and game.rng.getstate() == rng
    game._measured_shared_space_end(target)
    assert 'prone' in target.conditions


def test_walk_fly_allowances_share_spent_distance_and_dash():
    game, caster, target = ready()
    game._record_measured_distance(target, 3)
    assert game._measured_allowances(target) == (3, 0)
    cast(game, caster, target.id)
    assert game._measured_allowances(target) == (3, 9)
    target.movement_mode, target.flight_altitude_feet = 'flight', 5
    game._project_measured_remaining(target)
    assert target.movement_remaining == 9
    target.action_available = True
    game._spend_dash(target)
    assert game._measured_allowances(target) == (15, 21)
    game._record_measured_distance(target, 8)
    assert game._measured_allowances(target) == (7, 13)


def test_actual_vertical_move_has_full_height_playback_and_spends_once():
    game, caster, target = ready()
    cast(game, caster, target.id)
    settle(game)
    game._start_individual_turn(target)
    game.selected_unit_id = target.id
    action = FlightMoveAction(unit_id=target.id,
        target={'x': target.position.x, 'y': target.position.y, 'height_feet': 10})
    state = game.apply(action)
    assert state.playback.altitudes_feet == [0, 5, 10]
    assert len({(p.x, p.y) for p in state.playback.path}) == 1
    assert target.movement_mode == 'ground' and target.flight_altitude_feet == 0
    game.apply(SettleMoveAction())
    assert target.movement_mode == 'flight' and target.flight_altitude_feet == 10
    assert game._measured_allowances(target) == (4, 10)
    assert target.action_available and target.bonus_available
    before, rng = deepcopy(game.units), game.rng.getstate()
    game.apply(SettleMoveAction())
    assert game.units == before and game.rng.getstate() == rng


def test_actual_landing_reuses_same_spent_distance_not_a_new_ground_budget():
    game, caster, target = ready()
    cast(game, caster, target.id)
    settle(game)
    game._start_individual_turn(target)
    game.selected_unit_id = target.id
    x, y = target.position.x, target.position.y
    game.apply(FlightMoveAction(unit_id=target.id, target={'x': x, 'y': y, 'height_feet': 10}))
    game.apply(SettleMoveAction())
    game.apply(FlightMoveAction(unit_id=target.id, target={'x': x, 'y': y, 'height_feet': 0}))
    game.apply(SettleMoveAction())
    assert target.flight_altitude_feet == 0 and target.movement_mode == 'ground'
    assert game._measured_allowances(target) == (2, 8)
    assert target.movement_remaining == 2


def test_source_loss_before_queued_flight_settlement_grants_no_move():
    game, caster, target = ready()
    cast(game, caster, target.id)
    settle(game)
    game._start_individual_turn(target)
    game.selected_unit_id = target.id
    original = target.position.model_copy()
    game.apply(FlightMoveAction(unit_id=target.id,
        target={'x': original.x, 'y': original.y, 'height_feet': 10}))
    game._end_concentration(caster.id)
    game.apply(SettleMoveAction())
    assert target.position == original and target.movement_mode == 'ground'
    assert game._measured_ledger(target).spent == 0


@pytest.mark.parametrize('height', [True, 5., -5, 6, '5'])
def test_invalid_height_intents_cannot_coerce_or_add_unmeasured_layers(height):
    with pytest.raises(ValueError):
        ActionRequest.model_validate({'action': {'type': 'flight_move', 'unit_id': 'fighter',
            'target': {'x': 1, 'y': 1, 'height_feet': height}}})


def test_initial_unconscious_willing_party_recipient_receives_live_hover():
    game, caster, target = ready()
    target.hp, target.conditions = 0, ['unconscious', 'prone']
    cast(game, caster, target.id)
    assert checked_fly_source(game, target).hover
    assert game._flight_routes(target) == {}


def test_absolute_gallery_flight_reach_does_not_add_support_twice():
    from adventure.botanical_flight_reach import footprint_distance_feet
    from combat import can_attack_target
    game, _, target = ready()
    spider = game.units['enemy']
    target.position = Vec3(x=3, y=2, z=0)
    target.movement_mode, target.flight_altitude_feet = 'flight', 15
    spider.position = Vec3(x=3, y=3, z=0)
    assert footprint_distance_feet(game.botanical_context.geometry, target, spider) == 15
    assert not can_attack_target(game.grid, spider, target, game._occupied(),
        game.units.values(), botanical_context=game.botanical_context)
