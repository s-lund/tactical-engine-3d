"""Genuine diagnostic Game/records; no quiet Source or gameplay admission.

Movement/Other Creatures p14, Climbing/Crawling pp178-179, Speed p188,
rules/SRD_CC_v5.2.pdf; NOTICE. Source-v5 owns the minimum-one-round policy.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
import math

import pytest
from pydantic import ValidationError

from adventure.botanical_quiet_approach import (GroundApproachPoint as Point,
    QuietGroundApproachPlan, plan_quiet_ground_approach, revalidate_quiet_ground_approach)
from adventure.progression import apply_class_level
from game import GameSession
from models import CastAction, FlightMoveAction, SettleCombatAction, SettleMoveAction, Unit, Vec3
from test_bm29a_arena import active, build


def actual_game(*, level=5):
    host, state = active(gallery=True)
    for key, unit in state.party.units.items():
        if level >= 3:
            apply_class_level(unit, 3)
        apply_class_level(unit, level)
        record = state.party.records[key]
        record.class_level, record.subclass = unit.class_level, unit.subclass
        record.hp, record.hp_max = unit.hp, unit.hp_max
    game = build(host, state)
    assert type(game) is GameSession
    positions = {'fighter': (6,12), 'sorcerer': (7,12), 'cleric': (8,12),
                 'rogue': (7,13), 'enemy': (10,5), 'enemy.other': (10,8)}
    for key, (x,y) in positions.items():
        game.units[key].position = Vec3(x=x,y=y,z=0)
    game.deployment_pending, game.show_deployment_zone = False, False
    return game, game.units['fighter']


def point(x, y, feet=0):
    return Point(x=x,y=y,z=0,support_feet=feet)


def plan(game, actor, endpoint):
    supports = {(x,y):feet for x,y,feet in game.grid.heights}
    origin = point(actor.position.x,actor.position.y,
                   supports[(actor.position.x,actor.position.y)])
    return plan_quiet_ground_approach(game,actor,endpoint,
        expected_origin=origin,expected_context=game.botanical_context)


@contextmanager
def unchanged(game):
    before = deepcopy((game.units,game.consumable_stock.characters,game.grid,
                       game.botanical_context,game.difficult_terrain,game.rng.getstate()))
    identities = game.units,game.rng,game.consumable_stock
    units,records = dict(game.units),dict(game.consumable_stock.characters)
    try:
        yield
    finally:
        assert (game.units,game.consumable_stock.characters,game.grid,
                game.botanical_context,game.difficult_terrain,game.rng.getstate()) == before
        assert all(a is b for a,b in zip(identities,(game.units,game.rng,game.consumable_stock)))
        assert all(game.units[key] is unit for key,unit in units.items())
        assert all(game.consumable_stock.characters[key] is record for key,record in records.items())


def test_long_actual_route_is_planned_without_resetting_spent_movement_or_actions():
    game, actor = actual_game()
    actor.movement_remaining,actor.action_available,actor.bonus_available = 0,False,False
    actor.feature_uses['second_wind'] = 0
    with unchanged(game):
        value = plan(game,actor,point(6,4))
        assert value.path[0] == point(6,12) and value.path[-1] == point(6,4)
        assert value.cost_squares == 8 and value.cost_feet == 40
        assert value.effective_speed_feet == 30 and value.duration_rounds == 2
        assert revalidate_quiet_ground_approach(value,game,actor) == value
    assert actor.movement_remaining == 0 and not actor.action_available and not actor.bonus_available


def test_legal_same_origin_has_zero_distance_and_explicit_one_round_proposal():
    game, actor = actual_game()
    with unchanged(game):
        value = plan(game,actor,point(6,12))
        assert value.path == (point(6,12),) and value.edges == ()
        assert value.cost_squares == value.cost_feet == 0 and value.duration_rounds == 1


@pytest.mark.parametrize('level',[1,2,3,4,5])
def test_actual_owned_ground_heroes_retain_runtime_compatibility(level):
    game,actor = actual_game(level=level)
    with unchanged(game):
        value = plan(game,actor,point(6,11))
        assert value.cost_squares == 1 and value.duration_rounds == 1
    assert actor.class_level == game.consumable_stock.characters[actor.id].class_level == level


@pytest.mark.parametrize('prone,expected',[(False,2),(True,3)])
def test_actual_difficult_terrain_and_crawling_cost(prone,expected):
    game, actor = actual_game()
    game.difficult_terrain.add((6,11))
    if prone:
        actor.conditions.append('prone')
    with unchanged(game):
        value = plan(game,actor,point(6,11))
        assert value.cost_squares == expected and value.cost_feet == expected*5


@pytest.mark.parametrize('hero,cost',[('fighter',5),('rogue',3)])
def test_only_declared_climb_link_uses_actual_thief_speed(hero,cost):
    game,_ = actual_game()
    actor = game.units[hero]
    actor.position = Vec3(x=3,y=3,z=0)
    with unchanged(game):
        value = plan(game,actor,point(3,2,10))
        assert value.cost_squares == cost
        assert len(value.edges) == 1 and value.edges[0].kind == 'climb'
        assert value.edges[0].link_id is not None
        assert value.edges[0].start.support_feet == 0 and value.edges[0].end.support_feet == 10


def test_source_gallery_has_no_undeclared_vertical_shortcut():
    game,actor = actual_game()
    actor.position = Vec3(x=5,y=3,z=0)
    with unchanged(game):
        value = plan(game,actor,point(5,2,10))
        assert len(value.edges) > 1 and value.cost_squares > 5
        assert any(edge.kind == 'climb' and edge.link_id for edge in value.edges)


def test_actual_effective_speed_changes_the_real_round_proposal():
    game,actor = actual_game()
    actor.conditions.append('frost_slow')
    with unchanged(game):
        value = plan(game,actor,point(3,3))
        assert value.effective_speed_feet == 20
        assert value.duration_rounds == max(1,math.ceil(value.cost_feet/20))
        assert value.duration_rounds >= 3


@pytest.mark.parametrize('defect',[
    'hp0','dead','unconscious','incapacitated','paralyzed','stunned','petrified',
    'restrained','grappled','speed0','nonfinite_speed','boolean_speed','tiny_speed','dragging',
    'airborne','ground_altitude','actor_z','other_z','copied_actor','missing_record',
    'unsupported_footprint','roster_alias','unknown_scenery',
])
def test_actual_ineligible_or_corrupt_input_refuses_without_spending(defect):
    game,actor = actual_game()
    if defect == 'hp0':
        actor.hp = 0
    elif defect == 'dead':
        actor.dead = True
    elif defect in {'unconscious','incapacitated','paralyzed','stunned','petrified','restrained','grappled'}:
        actor.conditions.append(defect)
    elif defect == 'speed0':
        actor.movement_max = 0
    elif defect == 'nonfinite_speed':
        actor.movement_max = math.inf
    elif defect == 'boolean_speed':
        actor.movement_max = True
    elif defect == 'tiny_speed':
        actor.movement_max = 5e-324
    elif defect == 'dragging':
        actor.dragging = True
    elif defect == 'airborne':
        actor.movement_mode,actor.flight_altitude_feet = 'flight',5
    elif defect == 'ground_altitude':
        actor.flight_altitude_feet = 5
    elif defect == 'actor_z':
        actor.position.z = 1
    elif defect == 'other_z':
        game.units['rogue'].position.z = 1
    elif defect == 'copied_actor':
        actor = actor.model_copy(deep=True)
    elif defect == 'missing_record':
        del game.consumable_stock.characters[actor.id]
    elif defect == 'unsupported_footprint':
        actor.footprint_w = 2  # No invented body/size grant.
    elif defect == 'roster_alias':
        game.units['alias'] = game.units['rogue']
    elif defect == 'unknown_scenery':
        game.units['unknown'] = Unit(id='unknown',name='Undeclared diagnostic prop',
            kind='grain_sacks',controller='scenery',position=Vec3(x=5,y=11,z=0))
    with unchanged(game),pytest.raises(ValueError):
        plan(game,actor,point(6,11))


def test_actual_source_owned_hold_refuses_without_drag_or_free_release():
    from srd.grapple import apply_grapple
    game,actor = actual_game()
    apply_grapple(actor,game.units['sorcerer'],game.units.values(),dc=13,free_hands=1)
    assert not actor.dragging
    with unchanged(game),pytest.raises(ValueError,match='carrying'):
        plan(game,actor,point(6,11))


@pytest.mark.parametrize('endpoint',[point(0,1),point(15,5),point(10,6),point(6,11,10)])
def test_wall_bounds_native_full_footprint_and_wrong_support_refuse(endpoint):
    game,actor = actual_game()
    with unchanged(game),pytest.raises(ValueError):
        plan(game,actor,endpoint)


def test_dead_actual_body_blocks_endpoint_without_a_new_corpse_rule():
    game,actor = actual_game()
    body = game.units['rogue']
    body.position,body.hp,body.dead = Vec3(x=6,y=11,z=0),0,True
    with unchanged(game),pytest.raises(ValueError,match='unreachable'):
        plan(game,actor,point(6,11))


def test_actual_paid_flyer_body_can_be_cleared_without_ground_actor_flight_grant():
    game,actor = actual_game()
    caster = game.units['sorcerer']
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    slots = caster.spell_slots_3
    game.apply(CastAction(unit_id=caster.id,ability_id='fly',target_ids=[caster.id],confirm=True))
    while game._pending is not None:
        game.apply(SettleCombatAction())
    assert caster.spell_slots_3 == slots-1
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    game.apply(FlightMoveAction(unit_id=caster.id,target={'x':7,'y':12,'height_feet':5}))
    game.apply(SettleMoveAction())
    assert caster.movement_mode == 'flight' and caster.flight_altitude_feet == 5
    with unchanged(game):
        value = plan(game,actor,point(7,12))
        assert value.cost_squares == 1
    assert actor.movement_mode == 'ground' and actor.flight_altitude_feet == 0


def test_actual_frightened_prefix_refuses_closer_path_and_allows_away_path():
    game,actor = actual_game()
    actor.conditions.append('frightened')
    actor.frightened_of = 'enemy.other'
    with unchanged(game),pytest.raises(ValueError,match='frightened_path'):
        plan(game,actor,point(7,11))
    with unchanged(game):
        assert plan(game,actor,point(5,13)).path[-1] == point(5,13)


@pytest.mark.parametrize('change',['origin','speed','terrain','body','context','grid'])
def test_actual_plan_revalidation_refuses_changed_spatial_facts(change):
    game,actor = actual_game()
    value = plan(game,actor,point(6,11))
    if change == 'origin':
        actor.position = Vec3(x=5,y=12,z=0)
    elif change == 'speed':
        actor.conditions.append('frost_slow')
    elif change == 'terrain':
        game.difficult_terrain.add((6,11))
    elif change == 'body':
        game.units['rogue'].position = Vec3(x=5,y=13,z=0)
    elif change == 'context':
        game.botanical_context = game.botanical_context.model_copy(update={'location':'elsewhere'})
    elif change == 'grid':
        game.grid = replace(game.grid,heights=game.grid.heights[:-1])
    with unchanged(game),pytest.raises(ValueError):
        revalidate_quiet_ground_approach(value,game,actor)


@pytest.mark.parametrize('field,value',[('x',True),('x',6.0),('x','6'),('y',-1),
    ('z',False),('z',0.0),('z','0'),('support_feet',True),('support_feet',0.0)])
def test_point_scalar_types_are_strict(field,value):
    raw = point(6,12).model_dump()
    raw[field] = value
    with pytest.raises(ValidationError):
        Point.model_validate(raw)


def test_plan_is_closed_recursively_immutable_and_json_reloads_for_actual_revalidation():
    game,actor = actual_game()
    with unchanged(game):
        value = plan(game,actor,point(6,11))
        loaded = QuietGroundApproachPlan.model_validate_json(value.model_dump_json())
        assert revalidate_quiet_ground_approach(loaded,game,actor) == value
    with pytest.raises(ValidationError,match='frozen'):
        value.path[0].x = 0
    with pytest.raises(ValidationError,match='frozen'):
        value.edges[0].cost_squares = 0
    raw = value.model_dump()
    raw['permission'] = True
    with pytest.raises(ValidationError):
        QuietGroundApproachPlan.model_validate(raw)
    for field in ('path', 'edges'):
        mutable = value.model_dump()
        mutable[field] = list(mutable[field])
        with pytest.raises(ValidationError):
            QuietGroundApproachPlan.model_validate(mutable)
    for field in ('duration_rounds','cost_feet','geometry_sha256'):
        corrupt = value.model_dump()
        corrupt[field] = 99 if field != 'geometry_sha256' else 'not-a-digest'
        with pytest.raises(ValidationError):
            QuietGroundApproachPlan.model_validate(corrupt)
