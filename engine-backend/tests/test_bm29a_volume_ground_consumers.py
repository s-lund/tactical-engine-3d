"""Actual ground collision under flight; SRD_CC_v5.2.pdf pp14–16; NOTICE."""
from copy import deepcopy

import pytest

from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_reachable
from models import Vec3
from test_bm29a_flight_consumers import ready


def test_actual_ground_ally_can_stop_below_nonoverlapping_flyer():
    game, _, target = ready()
    flyer = game.units['rogue']
    flyer.position = Vec3(x=12, y=11, z=0)
    flyer.movement_mode, flyer.flight_altitude_feet = 'flight', 5
    before, rng = deepcopy(game.units), game.rng.getstate()
    routes = game._botanical_paths(target, 1)
    assert routes[(12, 11)].cost == 1
    assert game._walk_path_cost(target, [(11, 11), (12, 11)]) == 1
    assert game._legal_walk_prefix(target, [(11, 11), (12, 11)], 1) == 1
    assert game.units == before and game.rng.getstate() == rng
    game._apply_walk(target, [(11, 11), (12, 11)], ['E'], 1)
    assert target.position.x == flyer.position.x == 12
    assert target.movement_mode == 'ground' and flyer.movement_mode == 'flight'
    assert target.movement_remaining == 5


def test_real_low_flight_and_same_floor_body_are_distinct_occupancy():
    game, _, target = ready()
    flyer = game.units['rogue']
    flyer.position = Vec3(x=12, y=11, z=0)
    assert (12, 11) not in game._botanical_paths(target, 1)
    flyer.movement_mode, flyer.flight_altitude_feet = 'flight', 5
    assert (12, 11) in game._botanical_paths(target, 1)
    flyer.position = Vec3(x=3, y=2, z=0)
    flyer.flight_altitude_feet = 15
    target.position = Vec3(x=3, y=3, z=0)
    # Landing on the gallery is legal underneath its nonoverlapping flyer,
    # but the swept climbing body must still clear the declared link column.
    assert (3, 2) in game._botanical_paths(target, 5)


def test_native_spider_ground_actor_uses_full_volume_without_hero_grant():
    game, _, _ = ready()
    spider = game.units['enemy']
    flyer = game.units['rogue']
    flyer.position = Vec3(x=4, y=7, z=0)
    flyer.movement_mode, flyer.flight_altitude_feet = 'flight', 10
    routes = game._botanical_paths(spider, 1)
    assert (4, 7) in routes  # Spider top10 and hero foot10 touch, not overlap.
    flyer.flight_altitude_feet = 5
    assert (4, 7) not in game._botanical_paths(spider, 1)


def test_airborne_actor_has_no_ground_permission_and_stale_body_blocks_prefix():
    game, _, target = ready()
    flyer = game.units['rogue']
    flyer.position = Vec3(x=12, y=11, z=0)
    flyer.movement_mode, flyer.flight_altitude_feet = 'flight', 5
    with pytest.raises(ValueError, match='airborne actor'):
        volume_ground_frame(game, flyer)
    path = [(11, 11), (12, 11)]
    assert game._legal_walk_prefix(target, path, 1) == 1
    flyer.movement_mode, flyer.flight_altitude_feet = 'ground', 0
    assert game._legal_walk_prefix(target, path, 1) == 0


def test_pure_frozen_navigation_still_refuses_air_roster():
    from adventure.botanical_navigation import navigation_frame
    game, _, target = ready()
    flyer = game.units['rogue']
    flyer.movement_mode, flyer.flight_altitude_feet = 'flight', 5
    with pytest.raises(ValueError, match='grounded_navigation'):
        navigation_frame(game, target)
    frame = volume_ground_frame(game, target)
    assert volume_ground_reachable(frame, 1)
