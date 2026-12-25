"""Actual floor aim versus creature eyes, Targets106, SRD_CC_v5.2.pdf; NOTICE."""
from copy import deepcopy

from adventure.botanical_sight import (clear_path_to_floor,
    floor_point_distance_feet, sight_points)
from models import Vec3
from srd.abilities import get_ability
from test_bm29a_flight_consumers import ready


def test_floor_aim_counts_absolute_flight_height_and_preserves_actor():
    game, caster, _ = ready()
    caster.movement_mode, caster.flight_altitude_feet = 'flight', 15
    cell = (caster.position.x, caster.position.y)
    assert floor_point_distance_feet(game.botanical_context, caster, cell) == 15
    before = deepcopy((game.units, game.rng.getstate()))
    assert cell in {(v.x, v.y) for v in game._area_aim_tiles(caster, get_ability('web'))}
    assert before == (game.units, game.rng.getstate())
    assert {p[2] for p in sight_points(game.botanical_context, caster)} == {20}


def test_real_gallery_solid_blocks_floor_aim_until_actor_has_clear_height():
    game, caster, _ = ready()
    caster.position = Vec3(x=3, y=3, z=0)
    gallery = (3, 2)
    assert not clear_path_to_floor(game.botanical_context, caster, gallery, game.units.values())
    assert gallery not in {(v.x, v.y) for v in game._area_aim_tiles(caster, get_ability('web'))}
    caster.movement_mode, caster.flight_altitude_feet = 'flight', 15
    assert clear_path_to_floor(game.botanical_context, caster, gallery, game.units.values())
    assert gallery in {(v.x, v.y) for v in game._area_aim_tiles(caster, get_ability('web'))}
    assert floor_point_distance_feet(game.botanical_context, caster, gallery) == 5


def test_unsupported_wall_floor_aim_is_absent_without_source_mutation():
    game, caster, _ = ready()
    blocked = {(p.x, p.y) for p in game.botanical_context.geometry.blocked_cells}
    before = deepcopy((game.units, game.rng.getstate()))
    assert blocked.isdisjoint((v.x, v.y) for v in game._area_aim_tiles(caster, get_ability('web')))
    assert before == (game.units, game.rng.getstate())
