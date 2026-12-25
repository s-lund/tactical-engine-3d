"""Real arena/records and explicit diagnostic Fly source rows; no cast claim.

Fly p133, Flying/Falling p182, Hover p183, Prone p186, Speed p188,
rules/SRD_CC_v5.2.pdf; NOTICE. Physical heights are the accepted authored v2.
"""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from types import SimpleNamespace

import pytest

from adventure.botanical_flight import (FlightWaypoint as W, fall_plan, flight_frame,
    flight_legal_prefix, flight_reachable, landing_reason)
from adventure.botanical_geometry import BotanicalArenaContext
from adventure.progression import apply_class_level
from grid import Grid
from models import AreaEffect, Unit, Vec2, Vec3
from test_bm29a_arena import active, build
from test_bm29a_flight_sources import register


def fresh(*, tree=False, gallery=True):
    host, state = active(tree=tree, gallery=gallery)
    # Actual projection of fresh L3 diagnostic records, not an earned journey.
    for key, unit in state.party.units.items():
        apply_class_level(unit, 3)
        record = state.party.records[key]
        record.class_level, record.subclass = unit.class_level, unit.subclass
        record.hp, record.hp_max = unit.hp, unit.hp_max
    game = build(host, state)
    positions = {'fighter': (3, 4), 'sorcerer': (11, 12),
                 'cleric': (12, 12), 'rogue': (13, 12),
                 'enemy': (5, 7), 'enemy.other': (10, 7)}
    for key, (x, y) in positions.items():
        game.units[key].position = Vec3(x=x, y=y, z=0)
    actor = game.units['fighter']
    register(game.units['sorcerer'], actor)
    return game, actor


def fly(actor, feet, x=None, y=None):
    actor.movement_mode, actor.flight_altitude_feet = 'flight', feet
    if x is not None:
        actor.position = Vec3(x=x, y=y, z=0)


def without_effects(game, call):
    units, rng = deepcopy(game.units), game.rng.getstate()
    records = deepcopy(game.consumable_stock.characters)
    try:
        return call()
    finally:
        assert game.units == units and game.rng.getstate() == rng
        assert game.consumable_stock.characters == records


def routes(game, actor, budget=4):
    return without_effects(game, lambda: flight_reachable(flight_frame(game, actor), budget))


def test_ground_to_gallery_route_pays_physical_legs_and_absolute_height():
    game, actor = fresh()
    actor.position = Vec3(x=3, y=3, z=0)
    result = routes(game, actor, 3)
    ground = W(3, 2, 10, 'ground')
    assert result[ground].cost == 3
    assert len(result[ground].edges) == 3
    assert [e.kind for e in result[ground].edges].count('vertical') == 2
    assert W(3, 2, 15, 'flight') not in result
    higher = routes(game, actor, 4)[W(3, 2, 15, 'flight')]
    assert higher.cost == 4 and higher.path[-1].height_feet == 15
    assert landing_reason(flight_frame(game, actor), ground) is None
    assert actor.flight_altitude_feet == 0 and actor.movement_mode == 'ground'


def test_gallery_ground_sentinel_does_not_add_support_twice():
    game, actor = fresh()
    actor.position = Vec3(x=3, y=1, z=0)
    frame = without_effects(game, lambda: flight_frame(game, actor))
    assert frame.start == W(3, 1, 10, 'ground') and actor.flight_altitude_feet == 0
    result = routes(game, actor, 1)
    assert W(3, 1, 15, 'flight') in result
    assert W(3, 1, 20, 'flight') not in routes(game, actor, 5)


def test_constant_height_crossing_canonicalizes_floor_contact():
    game, actor = fresh()
    fly(actor, 10, 3, 3)
    result = routes(game, actor, 1)
    assert W(3, 2, 10, 'ground') in result
    assert W(3, 2, 10, 'flight') not in result
    assert result[W(3, 2, 10, 'ground')].cost == 1


def test_no_combined_three_axis_shortcut():
    game, actor = fresh()
    result = routes(game, actor, 1)
    assert W(4, 5, 5, 'flight') not in result
    assert routes(game, actor, 2)[W(4, 5, 5, 'flight')].cost == 2


def test_floor_difficult_only_at_actual_contact_and_no_mode_evasion():
    game, actor = fresh()
    game.difficult_terrain.add((4, 4))
    ground, airborne = W(4, 4, 0, 'ground'), W(4, 4, 5, 'flight')
    result = routes(game, actor, 2)
    assert result[ground].cost == 2 and result[airborne].cost == 2
    fly(actor, 5)
    frame = flight_frame(game, actor)
    result = flight_reachable(frame, 1)
    assert result[airborne].cost == 1 and ground not in result
    retained = flight_reachable(frame, 3)[ground]
    assert retained.cost == 3
    forged = replace(retained, path=(frame.start, W(4, 4, 0, 'flight')))
    assert flight_legal_prefix(frame, forged, 3).route is None


def test_solid_support_wall_and_ceiling_reject_penetration():
    game, actor = fresh()
    fly(actor, 5, 1, 3)
    result = routes(game, actor, 1)
    assert W(1, 2, 5, 'flight') not in result  # Gallery is solid below10.
    fly(actor, 15, 1, 1)
    result = routes(game, actor, 1)
    assert W(0, 1, 15, 'flight') not in result
    assert W(1, 1, 20, 'flight') not in result
    assert W(2, 1, 15, 'flight') in result  # Top touches20, does not penetrate.


def test_diagonal_sweep_cannot_cut_a_wall_corner():
    game, actor = fresh()
    fly(actor, 15, 1, 3)
    assert W(0, 2, 15, 'flight') not in routes(game, actor, 1)
    # A destination that fits may still have a blocked orthogonal corner.
    actor.position = Vec3(x=0, y=3, z=0)
    assert W(1, 2, 15, 'flight') not in routes(game, actor, 1)


def test_actual_spider_body_occupies_all_four_cells_and_height_boundary():
    game, actor = fresh()
    spider = game.units['enemy']
    spider.position = Vec3(x=4, y=4, z=0)
    fly(actor, 5, 3, 4)
    assert W(4, 4, 5, 'flight') not in routes(game, actor, 1)
    fly(actor, 10)
    assert W(4, 4, 10, 'flight') in routes(game, actor, 1)
    assert W(5, 4, 10, 'flight') in routes(game, actor, 2)
    fly(actor, 5, 6, 5)
    assert W(5, 5, 5, 'flight') not in routes(game, actor, 1)


def test_authored_tree_body_fifteen_and_open_sky_has_no_ceiling():
    game, actor = fresh(tree=True, gallery=False)
    tree = game.units['enemy']
    tree.position = Vec3(x=4, y=4, z=0)
    fly(actor, 10, 3, 4)
    assert W(4, 4, 10, 'flight') not in routes(game, actor, 1)
    fly(actor, 15)
    assert W(4, 4, 15, 'flight') in routes(game, actor, 1)
    fly(actor, 25)
    assert W(3, 4, 30, 'flight') in routes(game, actor, 1)


def test_vertical_sweep_cannot_pass_through_actual_body():
    game, actor = fresh()
    other = game.units['cleric']
    other.position = Vec3(x=actor.position.x, y=actor.position.y, z=0)
    fly(other, 5)
    fly(actor, 10)
    assert W(actor.position.x, actor.position.y, 5, 'flight') not in routes(game, actor, 1)
    assert landing_reason(flight_frame(game, actor), W(actor.position.x, actor.position.y, 0, 'ground')) is None


def test_actual_ally_vertical_transit_has_no_willing_shared_endpoint():
    game, actor = fresh()
    other = game.units['cleric']
    other.position = actor.position.model_copy(deep=True)
    fly(other, 5)
    result = routes(game, actor, 2)
    assert W(3,4,5,'flight') not in result
    assert result[W(3,4,10,'flight')].cost == 2
    assert len(result[W(3,4,10,'flight')].edges) == 2


@pytest.mark.parametrize('effect', ['web', 'entangle'])
def test_unmeasured_actual_effect_areas_refuse_instead_of_flattening_layers(effect):
    game, actor = fresh()
    caster = game.units['sorcerer']
    caster.area_effects = [AreaEffect(id='diagnostic.area', ability_id=effect,
        source_id=caster.id, origin=Vec2(x=3,y=4), tiles=[Vec2(x=3,y=4)], slot_level=2)]
    with pytest.raises(ValueError, match='effect_volume_not_released'):
        without_effects(game, lambda: flight_frame(game, actor))
    # Unrelated Fog Cloud is a sight consumer, not invented collision/DT here.
    caster.area_effects[0].ability_id = 'fog_cloud'
    assert flight_frame(game, actor).source is not None


@pytest.mark.parametrize('condition', ['prone', 'incapacitated', 'restrained', 'unconscious'])
def test_current_hover_survives_but_voluntary_route_is_unavailable(condition):
    game, actor = fresh()
    fly(actor, 5)
    actor.conditions.append(condition)
    frame = without_effects(game, lambda: flight_frame(game, actor))
    assert frame.source is not None and frame.source.hover is True
    assert flight_reachable(frame, 10) == {}
    assert actor.movement_mode == 'flight' and actor.flight_altitude_feet == 5


def test_actual_speed_projection_does_not_mint_a_budget():
    game, actor = fresh()
    actor.movement_remaining = 0
    actor.mastery_marks = [dict(kind='slow')]
    actor.conditions = ['frost_slow']
    frame = flight_frame(game, actor)
    assert frame.source.effective_fly_speed_feet == 40
    assert routes(game, actor, 1)[W(3, 4, 5, 'flight')].cost == 1
    assert len(routes(game, actor, 0)) == 1
    assert actor.movement_remaining == 0


def test_missing_or_expired_source_has_no_voluntary_route():
    game, actor = fresh()
    fly(actor, 5)
    game.units['sorcerer'].concentration_rounds_left = 0
    frame = flight_frame(game, actor)
    assert frame.source is None and flight_reachable(frame, 10) == {}
    assert fall_plan(game, actor).drop_feet == 5


def test_retained_prefix_recomputes_current_body_and_floor_cost():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    route = flight_reachable(frame, 3)[W(6, 4, 0, 'ground')]
    # Revalidate the actual selected path, independent of equal-cost tie order.
    obstructed = route.path[2]
    game.units['cleric'].position = Vec3(x=obstructed.x, y=obstructed.y, z=0)
    current = flight_frame(game, actor)
    # A newly present ally is legal transit, while its space cannot be an end.
    prefix = flight_legal_prefix(current, route, 3)
    assert prefix.last_index == 3 and prefix.cost == 3
    game.units['cleric'].position = Vec3(x=12, y=12, z=0)
    game.units['enemy'].position = Vec3(x=obstructed.x, y=obstructed.y, z=0)
    current = flight_frame(game, actor)
    prefix = without_effects(game, lambda: flight_legal_prefix(current, route, 3))
    assert prefix.last_index == 1 and prefix.route.path[-1] == route.path[1]
    game.units['enemy'].position = Vec3(x=5, y=7, z=0)
    game.difficult_terrain.add((obstructed.x, obstructed.y))
    prefix = flight_legal_prefix(flight_frame(game, actor), route, 3)
    assert prefix.last_index == 2 and prefix.cost == 3
    assert prefix.route.edges[-1].cost == 2
    assert route.cost == 3  # Original frozen route remains unchanged.


def test_source_valid_ally_transit_has_no_dt_or_willing_endpoint():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    retained = flight_reachable(frame, 2)[W(5, 4, 0, 'ground')]
    retained = replace(retained, path=(frame.start, W(4,4,0,'ground'), W(5,4,0,'ground')))
    game.units['cleric'].position = Vec3(x=4, y=4, z=0)
    current = flight_frame(game, actor)
    assert W(4,4,0,'ground') not in flight_reachable(current, 2)
    prefix = without_effects(game, lambda: flight_legal_prefix(current, retained, 2))
    assert prefix.last_index == 2 and prefix.cost == 2
    assert flight_legal_prefix(current, retained, 1).route is None


def test_incapacitated_enemy_transit_dt_never_doubles_floor_dt():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    retained = flight_reachable(frame, 3)[W(6,4,0,'ground')]
    retained = replace(retained, path=tuple(W(x,4,0,'ground') for x in range(3,7)))
    spider = game.units['enemy']
    spider.position = Vec3(x=4,y=4,z=0)
    spider.conditions = ['incapacitated']
    game.difficult_terrain.update({(4,4),(5,4)})
    current = flight_frame(game, actor)
    prefix = without_effects(game, lambda: flight_legal_prefix(current, retained, 5))
    assert prefix.last_index == 3 and prefix.cost == 5
    assert [e.cost for e in prefix.route.edges] == [2,2,1]
    assert W(4,4,0,'ground') not in flight_reachable(current, 2)
    assert flight_legal_prefix(current, retained, 4).route is None


def test_actual_huge_enemy_is_allowed_transit_with_dt_not_a_willing_stop():
    game, actor = fresh(tree=True, gallery=False)
    frame = flight_frame(game, actor)
    retained = flight_reachable(frame, 4)[W(7,4,0,'ground')]
    retained = replace(retained, path=tuple(W(x,4,0,'ground') for x in range(3,8)))
    tree = game.units['enemy']
    tree.position = Vec3(x=4,y=4,z=0)
    current = flight_frame(game, actor)
    prefix = without_effects(game, lambda: flight_legal_prefix(current, retained, 7))
    assert prefix.last_index == 4 and prefix.cost == 7
    assert W(4,4,0,'ground') not in flight_reachable(current, 2)


def test_retained_route_refuses_wrong_actor_kind_start_and_current_source():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    route = flight_reachable(frame, 2)[W(4, 4, 5, 'flight')]
    for bad in (replace(route, actor_id='cleric'), replace(route, movement_kind='feature'),
                replace(route, path=(W(3, 4, 5, 'flight'), *route.path[1:]))):
        assert flight_legal_prefix(frame, bad, 2).route is None
    actor.aim_speed_locked = True
    assert flight_legal_prefix(flight_frame(game, actor), route, 2).route is None


def test_frozen_frame_has_only_frozen_snapshot_children():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    with pytest.raises(FrozenInstanceError):
        frame.actor.body_feet = 100
    with pytest.raises(AttributeError):
        frame.floor_difficult.add((0, 0))
    game.units['cleric'].position.x = 5
    game.botanical_context.geometry.surfaces[0].height_feet = 10
    assert next(b for b in frame.bodies if b.id == 'cleric').x == 12
    assert frame.context.surfaces != tuple(sorted((r.x, r.y, r.height_feet)
        for r in game.botanical_context.geometry.surfaces))


@pytest.mark.parametrize('change', ['fake_game', 'copied_actor', 'record', 'class',
    'subclass', 'transform', 'footprint', 'unknown_scenery', 'native_block',
    'encounter', 'grid', 'ground_altitude', 'airborne_at_floor', 'ceiling',
    'fractional_height', 'dragging', 'liquid', 'void', 'hero_block', 'species',
    'roster_alias'])
def test_unsupported_actual_identity_geometry_or_mode_refuses(change):
    game, actor = fresh()
    if change == 'fake_game':game = SimpleNamespace(**game.__dict__)
    elif change == 'copied_actor':actor = actor.model_copy(deep=True)
    elif change == 'record':del game.consumable_stock.characters[actor.id]
    elif change == 'class':actor.class_kit = 'wizard'
    elif change == 'subclass':actor.subclass = 'berserker'
    elif change == 'transform':actor.wild_shape_backup = {'kind': 'fighter'}
    elif change == 'footprint':actor.footprint_w = 2
    elif change == 'unknown_scenery':
        game.units['prop'] = Unit(id='prop', name='Diagnostic prop', kind='huge_boulder',
            controller='scenery', position=Vec3(x=0,y=5,z=0))
    elif change == 'native_block':game.units['enemy'].stat_block = 'goblin'
    elif change == 'encounter':game.arena_encounter_id = 'other'
    elif change == 'grid':game.grid = Grid(10, 10)
    elif change == 'ground_altitude':actor.flight_altitude_feet = 5
    elif change == 'airborne_at_floor':fly(actor, 0)
    elif change == 'ceiling':fly(actor, 20)
    elif change == 'fractional_height':fly(actor, 6)
    elif change == 'dragging':actor.dragging = True
    elif change == 'liquid':game.water_tiles.add((0, 3))
    elif change == 'void':game.void_tiles.add((0, 3))
    elif change == 'hero_block':actor.stat_block = 'giant_spider'
    elif change == 'species':actor.species_id = 'elf'
    elif change == 'roster_alias':game.units['alias'] = game.units['cleric']
    with pytest.raises(ValueError):
        flight_frame(game, actor)


@pytest.mark.parametrize('budget', [-1, True, float('inf'), float('nan'), '3'])
def test_invalid_budget_is_not_free_permission(budget):
    game, actor = fresh()
    with pytest.raises(ValueError, match='invalid_budget'):
        flight_reachable(flight_frame(game, actor), budget)


def test_fall_uses_support_not_creature_top_and_preserves_overlap_obligations():
    game, actor = fresh()
    actor.position = Vec3(x=4, y=4, z=0)
    spider = game.units['enemy']
    spider.position = Vec3(x=4, y=4, z=0)
    fly(actor, 15)
    actor.status_sources = []
    plan = without_effects(game, lambda: fall_plan(game, actor))
    assert plan.start == W(4, 4, 15, 'flight') and plan.landing == W(4, 4, 0, 'ground')
    assert plan.drop_feet == 15
    assert plan.descent_body_ids == plan.landing_overlap_ids == ('enemy',)
    assert actor.flight_altitude_feet == 15 and spider.hp == 26


def test_gallery_fall_uses_actual_absolute_drop_and_dead_actor_still_falls():
    game, actor = fresh()
    fly(actor, 15, 3, 1)
    actor.dead, actor.hp = True, 0
    plan = without_effects(game, lambda: fall_plan(game, actor))
    assert plan.drop_feet == 5 and plan.landing == W(3, 1, 10, 'ground')
    assert actor.dead and actor.hp == 0


def test_body_touch_is_not_overlap_and_same_column_never_teleports():
    game, actor = fresh()
    fly(actor, 10)
    other = game.units['cleric']
    other.position = Vec3(x=3, y=4, z=0)
    fly(other, 5)
    plan = without_effects(game, lambda: fall_plan(game, actor))
    assert plan.descent_body_ids == ('cleric',) and plan.landing_overlap_ids == ()
    assert (plan.landing.x, plan.landing.y) == (actor.position.x, actor.position.y)
    with pytest.raises(ValueError, match='actual_airborne'):
        fall_plan(game, game.units['rogue'])


def test_explicit_zero_walking_allowance_preserves_paid_flight_and_landing():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    one = flight_reachable(frame, 1, ground_allowance_squares=0)
    assert W(4,4,0,'ground') not in one
    assert one[W(3,4,5,'flight')].cost == 1
    three = flight_reachable(frame, 3, ground_allowance_squares=0)
    route = three[W(4,4,0,'ground')]
    assert route.cost == 3 and all(e.speed_mode == 'flight' for e in route.edges)
    assert [e.kind for e in route.edges].count('vertical') == 2
    assert actor.movement_remaining == 6  # No helper spend or allowance reset.


def test_explicit_walking_allowance_can_exceed_current_fly_allowance():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    route = flight_reachable(frame, 1, ground_allowance_squares=3)[W(6,4,0,'ground')]
    assert route.cost == 3 and all(e.speed_mode == 'ground' for e in route.edges)
    assert W(6,4,5,'flight') not in flight_reachable(frame, 1, ground_allowance_squares=3)


def mixed_route(frame):
    # Checked retained intent; current prefix recalculates every actual leg.
    target = W(6,4,0,'ground')
    route = flight_reachable(frame, 5)[target]
    return replace(route, path=(frame.start, W(4,4,0,'ground'), W(4,4,5,'flight'),
        W(5,4,5,'flight'), W(5,4,0,'ground'), target))


def test_mixed_cost_subtracts_from_both_capacities_without_mode_reset():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    retained = mixed_route(frame)
    accepted = flight_legal_prefix(frame, retained, 4, ground_allowance_squares=5)
    assert accepted.last_index == 5 and accepted.cost == 5
    assert [e.speed_mode for e in accepted.route.edges] == ['ground','flight','flight','flight','ground']
    ground_limited = flight_legal_prefix(frame, retained, 4, ground_allowance_squares=2)
    assert ground_limited.last_index == 4 and ground_limited.cost == 4
    assert ground_limited.route.path[-1] == W(5,4,0,'ground')
    fly_limited = flight_legal_prefix(frame, retained, 2, ground_allowance_squares=5)
    assert fly_limited.last_index == 2 and fly_limited.cost == 2
    assert fly_limited.route.path[-1] == W(4,4,5,'flight')


def test_stale_prefix_uses_current_mode_allowances_and_current_floor_cost():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    retained = mixed_route(frame)
    assert flight_legal_prefix(frame, retained, 4, ground_allowance_squares=5).last_index == 5
    assert flight_legal_prefix(frame, retained, 4, ground_allowance_squares=0).route is None
    game.difficult_terrain.add((4,4))
    current = flight_frame(game, actor)
    limited = without_effects(game, lambda: flight_legal_prefix(current, retained, 4,
        ground_allowance_squares=2))
    assert limited.last_index == 3 and limited.cost == 4
    assert [e.cost for e in limited.route.edges] == [2,1,1]


def test_none_allowance_exactly_preserves_v1_pure_call_behavior():
    game, actor = fresh()
    frame = flight_frame(game, actor)
    old_call = flight_reachable(frame, 3)
    none_call = flight_reachable(frame, 3, ground_allowance_squares=None)
    assert old_call == none_call
    retained = mixed_route(frame)
    assert (flight_legal_prefix(frame, retained, 3)
            == flight_legal_prefix(frame, retained, 3, ground_allowance_squares=None))


@pytest.mark.parametrize('allowance', [-1, True, float('inf'), float('nan'), '3'])
def test_invalid_explicit_ground_allowance_is_not_permission(allowance):
    game, actor = fresh()
    frame = flight_frame(game, actor)
    with pytest.raises(ValueError, match='invalid_budget'):
        flight_reachable(frame, 4, ground_allowance_squares=allowance)
    with pytest.raises(ValueError, match='invalid_budget'):
        flight_legal_prefix(frame, mixed_route(frame), 4, ground_allowance_squares=allowance)
