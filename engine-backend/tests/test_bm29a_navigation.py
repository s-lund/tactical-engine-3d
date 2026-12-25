"""Actual Game-source graph checks; hand-authored diagnostic IR, not admission.

Movement/Size pp14–16, Climbing pp178–179, Crawling p179, Prone p186,
Speed p188, rules/SRD_CC_v5.2.pdf; see NOTICE. Shared intent hooks are not installed.
"""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import math

import pytest

from adventure.botanical_navigation import (as_path_result, botanical_legal_prefix,
    botanical_path_cost, botanical_reachable, navigation_context, navigation_frame)
from adventure.progression import apply_class_level
from models import AreaEffect, Vec2, Vec3
from pathfinding import dijkstra_reachable
from srd.grapple import apply_grapple
from test_bm29a_arena import active, build


def arena(*, actor='fighter', gallery=True, tree=False):
    host, state = active(gallery=gallery, tree=tree)
    game = build(host, state)
    unit = game.units[actor]
    if actor != 'enemy':
        game.units['enemy'].position = Vec3(x=9, y=5, z=0)
    game.units['enemy.other'].position = Vec3(x=9 if not tree else 14, y=8, z=0)
    unit.position = Vec3(x=3, y=3, z=0)
    return game, unit


def check_cost(game, unit, path, expected, *, kind='ordinary'):
    frame = navigation_frame(game, unit, movement_kind=kind)
    assert botanical_path_cost(frame, path) == expected
    prefix = botanical_legal_prefix(frame, path, expected)
    assert prefix.last_index == len(path)-1 and prefix.cost == expected
    route = prefix.route
    assert route.path == tuple(path) and route.edges
    assert sum(edge.cost for edge in route.edges) == expected
    assert len(route.facings) == len(path)-1
    assert botanical_legal_prefix(frame, path, expected-0.01).last_index < len(path)-1
    return frame, route


@pytest.mark.parametrize('actor,normal,climb', [('fighter',5,False), ('rogue',3,True), ('enemy',4,True)])
def test_real_medium_thief_and_native_large_source_costs(actor, normal, climb):
    game, unit = arena(actor=actor)
    if actor == 'rogue':
        apply_class_level(unit, 3)
        assert unit.subclass == 'thief'
    end = (3,1) if actor == 'enemy' else (3,2)
    before, rng = deepcopy(game.units), game.rng.getstate()
    frame, route = check_cost(game, unit, [(3,3),end], normal)
    assert (frame.climb_speed_feet > 0) == climb
    assert route.edges[0].kind == 'climb'
    assert route.edges[0].link_id == ('link.two.3' if actor == 'enemy' else 'link.one.3')
    reachable = botanical_reachable(frame, normal)
    assert reachable[end] == route
    assert game.units == before and game.rng.getstate() == rng
    unit.position = Vec3(x=end[0],y=end[1],z=0)
    check_cost(game, unit, [end,(3,3)], normal)


def test_actual_large_without_climb_speed_pays_thirty_feet():
    game, unit = arena()
    unit.size = 'large'
    unit.footprint_w = unit.footprint_h = 2  # Explicit footprint diagnostic.
    check_cost(game, unit, [(3,3),(3,1)],6)


@pytest.mark.parametrize('actor,end', [('fighter',(5,2)), ('enemy',(4,1)), ('enemy',(3,2))])
def test_unlisted_climb_or_mixed_large_support_never_becomes_edge(actor,end):
    game, unit = arena(actor=actor)
    with pytest.raises(ValueError,match='invalid_retained_path'):
        botanical_path_cost(navigation_frame(game,unit),[(3,3),end])


def test_actual_huge_tree_has_ground_routes_but_no_gallery_link():
    game, tree = arena(actor='enemy',tree=True)
    reachable = botanical_reachable(navigation_frame(game,tree),20)
    assert (3,4) in reachable
    assert all(origin[1]>=3 for origin in reachable)
    assert all(edge.kind=='walk' for route in reachable.values() for edge in route.edges)


@pytest.mark.parametrize('actor,end,expected', [('fighter',(3,2),8),('rogue',(3,2),6),('enemy',(3,1),8)])
def test_difficult_cost_is_physical_horizontal_plus_vertical_once(actor,end,expected):
    game, unit = arena(actor=actor)
    if actor == 'rogue':apply_class_level(unit,3)
    cells={(end[0]+x,end[1]+y) for x in range(unit.footprint_w) for y in range(unit.footprint_h)}
    game.difficult_terrain.update(cells)
    unit.area_effects.append(AreaEffect(id='probe.entangle',ability_id='entangle',source_id=unit.id,
        origin=Vec2(x=end[0],y=end[1]),tiles=[Vec2(x=x,y=y) for x,y in cells],slot_level=1))
    check_cost(game,unit,[(3,3),end],expected)


def test_full_large_flat_dt_is_not_paid_four_times():
    game, spider = arena(actor='enemy')
    game.difficult_terrain.update({(3,4),(4,4),(3,5),(4,5)})
    check_cost(game,spider,[(3,3),(3,4)],2)


def test_prone_crawls_with_additive_dt_but_cannot_use_vertical_link():
    game, hero = arena()
    hero.conditions.append('prone')
    game.difficult_terrain.add((3,4))
    check_cost(game,hero,[(3,3),(3,4)],3)
    with pytest.raises(ValueError,match='invalid_retained_path'):
        botanical_path_cost(navigation_frame(game,hero),[(3,3),(3,2)])
    hero.conditions.remove('prone')
    check_cost(game,hero,[(3,3),(3,2)],5)


@pytest.mark.parametrize('condition', ['restrained','grappled','incapacitated','unconscious'])
def test_actual_zero_speed_or_incapacity_blocks_ordinary_and_feature(condition):
    game, hero = arena()
    hero.conditions.append(condition)
    for kind in ('ordinary','feature'):
        frame=navigation_frame(game,hero,movement_kind=kind)
        assert botanical_reachable(frame,20)=={}
        assert botanical_legal_prefix(frame,[(3,3),(3,4)],20).route is None
        with pytest.raises(ValueError,match='invalid_retained_path'):
            botanical_path_cost(frame,[(3,3),(3,4)])
    check_cost(game,hero,[(3,3),(3,4)],1,kind='forced')
    with pytest.raises(ValueError,match='invalid_retained_path'):
        botanical_path_cost(navigation_frame(game,hero,movement_kind='forced'),[(3,3),(3,2)])


def test_speed_modification_is_current_and_budget_is_actual_caller_owned():
    game, spider=arena(actor='enemy')
    spider.mastery_marks.append(dict(kind='slow',source='fighter'))
    frame=navigation_frame(game,spider)
    assert frame.climb_speed_feet==20
    assert (3,1) not in botanical_reachable(frame,3)
    assert (3,1) in botanical_reachable(frame,4)
    # A real later Dash/feature allowance is not silently capped at one Speed.
    assert (3,1) in botanical_reachable(frame,8)
    spider.aim_speed_locked=True
    assert botanical_reachable(navigation_frame(game,spider),8)=={}


def test_allowed_ally_passage_cannot_be_a_standing_endpoint():
    game,hero=arena(gallery=False)
    ally=game.units['cleric'];ally.position=Vec3(x=3,y=4,z=0)
    frame=navigation_frame(game,hero)
    routes=botanical_reachable(frame,2)
    assert (3,4) not in routes and (3,5) in routes
    route=botanical_legal_prefix(frame,[(3,3),(3,4),(3,5)],2)
    assert route.last_index==2 and route.cost==2
    assert botanical_legal_prefix(frame,[(3,3),(3,4)],1).route is None
    with pytest.raises(ValueError,match='invalid_retained_path'):
        botanical_path_cost(frame,[(3,3),(3,4)])


def test_full_body_corner_collision_blocks_diagonal_even_when_destination_clear():
    game,hero=arena(gallery=False)
    hero.position=Vec3(x=4,y=4,z=0)
    spider=game.units['enemy'];spider.position=Vec3(x=5,y=3,z=0)
    frame=navigation_frame(game,hero)
    assert (5,5) not in botanical_reachable(frame,1)
    with pytest.raises(ValueError,match='invalid_retained_path'):
        botanical_path_cost(frame,[(4,4),(5,5)])


def test_size_two_link_checks_intermediate_swept_occupant_not_just_endpoints():
    game,spider=arena(actor='enemy')
    hero=game.units['fighter'];hero.position=Vec3(x=3,y=2,z=0)
    before=deepcopy(game.units)
    frame=navigation_frame(game,spider)
    assert (3,1) not in botanical_reachable(frame,4)
    assert botanical_legal_prefix(frame,[(3,3),(3,1)],4).route is None
    assert game.units==before
    hero.position=Vec3(x=5,y=2,z=0)
    check_cost(game,spider,[(3,3),(3,1)],4)


def test_retained_prefix_revalidates_actual_new_obstruction_without_rerouting():
    game,hero=arena(gallery=False)
    path=[(3,3),(3,4),(3,5),(3,6)]
    original=botanical_reachable(navigation_frame(game,hero),3)[(3,6)]
    assert original.path==tuple(path)
    game.units['enemy'].position=Vec3(x=3,y=5,z=0)
    prefix=botanical_legal_prefix(navigation_frame(game,hero),path,3)
    assert prefix.last_index==1 and prefix.route.path==((3,3),(3,4))
    assert prefix.cost==1 and original.path==tuple(path)


def test_actual_dragged_companion_keeps_offset_and_cost_multiplier():
    game,hero=arena(gallery=False)
    target=game.units['cleric'];target.position=Vec3(x=4,y=3,z=0)
    apply_grapple(hero,target,game.units.values(),dc=12,free_hands=1)
    hero.dragging=True
    game.difficult_terrain.add((3,4))
    frame,route=check_cost(game,hero,[(3,3),(3,4)],4)
    assert frame.drag_multiplier==2 and frame.companions[0].origin==(4,3)
    assert target.position==Vec3(x=4,y=3,z=0)  # Graph never applies movement.
    game.units['enemy'].position=Vec3(x=4,y=4,z=0)
    blocked=navigation_frame(game,hero)
    assert botanical_legal_prefix(blocked,route.path,4).route is None


def test_dragged_companion_must_have_its_own_declared_link():
    game,hero=arena()
    target=game.units['cleric'];target.position=Vec3(x=4,y=3,z=0)
    apply_grapple(hero,target,game.units.values(),dc=12,free_hands=1)
    hero.dragging=True
    check_cost(game,hero,[(3,3),(3,2)],10)
    target.position=Vec3(x=2,y=3,z=0)
    with pytest.raises(ValueError,match='invalid_retained_path'):
        botanical_path_cost(navigation_frame(game,hero),[(3,3),(3,2)])


@pytest.mark.parametrize('field,value',[('flight_altitude_feet',5),('movement_mode','flight')])
def test_actual_airborne_unit_refuses_the_bounded_grounded_factory(field,value):
    game,hero=arena()
    setattr(hero,field,value)
    with pytest.raises(ValueError,match='grounded_navigation_body_required'):
        navigation_frame(game,hero)


def test_grid_context_identity_and_source_declaration_are_checked():
    game,hero=arena()
    with pytest.raises(ValueError,match='actual_navigation_unit_required'):
        navigation_frame(game,hero.model_copy(deep=True))
    game.grid=replace(game.grid,heights=game.grid.heights[:-1])
    with pytest.raises(ValueError,match='grid_geometry_mismatch'):
        navigation_frame(game,hero)


def test_compiled_children_are_frozen_and_do_not_alias_actual_mutable_geometry():
    game,hero=arena()
    frame=navigation_frame(game,hero)
    old=frame.context.surfaces
    game.botanical_context.geometry.surfaces[0].height_feet=0
    assert frame.context.surfaces==old
    with pytest.raises(FrozenInstanceError):frame.context.width=999
    with pytest.raises(AttributeError):frame.blocked.add((2,2))
    with pytest.raises(FrozenInstanceError):frame.actor.width=999
    game.grid=replace(game.grid,heights=())
    assert botanical_path_cost(frame,[(3,3),(3,2)])==5
    with pytest.raises(ValueError,match='grid_geometry_mismatch'):
        navigation_frame(game,hero)


@pytest.mark.parametrize('budget',[True,-1,math.inf,math.nan,'6'])
def test_invalid_budget_is_refused_without_game_mutation(budget):
    game,hero=arena()
    before,rng=deepcopy(game.units),game.rng.getstate()
    with pytest.raises(ValueError,match='invalid_movement_budget'):
        botanical_reachable(navigation_frame(game,hero),budget)
    assert game.units==before and game.rng.getstate()==rng


def test_flat_same_inputs_match_actual_legacy_cost_path_facing_results():
    game,hero=arena(gallery=False)
    game.difficult_terrain.update({(3,4),(4,4)})
    frame=navigation_frame(game,hero)
    actual=botanical_reachable(frame,3)
    blocked,no_stand,hard=game._move_layers(hero)
    legacy=dijkstra_reachable(game.grid,(3,3),3,blocked,no_stand=no_stand,difficult=hard)
    assert {p:as_path_result(route) for p,route in actual.items()}==legacy
    goal=(3,5)
    exported=as_path_result(actual[goal]);exported.path.clear();exported.facings.clear()
    assert actual[goal].path and actual[goal].facings


def test_drag_cannot_lift_a_companion_on_an_actor_flat_step():
    game,hero=arena()
    hero.position=Vec3(x=3,y=4,z=0)
    target=game.units['cleric'];target.position=Vec3(x=3,y=3,z=0)
    apply_grapple(hero,target,game.units.values(),dc=12,free_hands=1)
    hero.dragging=True
    with pytest.raises(ValueError,match='invalid_retained_path'):
        botanical_path_cost(navigation_frame(game,hero),[(3,4),(3,3)])


def test_forced_flat_large_route_rechecks_every_full_footprint_corner():
    game,spider=arena(actor='enemy',gallery=False)
    hero=game.units['fighter'];hero.position=Vec3(x=5,y=3,z=0)
    frame=navigation_frame(game,spider,movement_kind='forced')
    with pytest.raises(ValueError,match='invalid_retained_path'):
        botanical_path_cost(frame,[(3,3),(4,4)])
    hero.position=Vec3(x=6,y=3,z=0)
    check_cost(game,spider,[(3,3),(4,4)],1,kind='forced')


def test_fake_game_cannot_supply_counterfeit_navigation_layers():
    from types import SimpleNamespace
    game,hero=arena()
    impostor=SimpleNamespace(units=game.units,grid=game.grid,
        botanical_context=game.botanical_context,_move_layers=game._move_layers)
    before,rng=deepcopy(game.units),game.rng.getstate()
    with pytest.raises(ValueError,match='actual_navigation_game_required'):
        navigation_frame(impostor,hero)
    assert game.units==before and game.rng.getstate()==rng
