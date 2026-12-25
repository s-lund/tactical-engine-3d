"""Actual declared support/footprint helper probes, not movement admission.

Creature Size/Space p16, rules/SRD_CC_v5.2.pdf; measured gallery G1 contract.
All geometry fixtures here are hand-authored diagnostics, not generated IR.
"""
import pytest

from adventure.botanical_geometry import (
    BotanicalArenaContext, footprint_cells, footprint_distance_feet, stand_height,
)
from adventure.candidate_v6 import ArenaGeometry
from models import Unit, Vec2, Vec3
from test_bm26b_contract import geometry


def actor(x, y, *, size=1, kind='fighter'):
    return Unit(id=f'probe.{x}.{y}', name='Probe', kind=kind, controller='player',
        position=Vec3(x=x, y=y, z=0), footprint_w=size, footprint_h=size)


def gallery():
    return ArenaGeometry.model_validate(geometry(gallery=True))


def test_full_large_standing_endpoints_and_exact_cells():
    shape = gallery()
    spider = actor(3, 3, size=2, kind='giant_spider_natural')
    assert footprint_cells(spider) == {(3, 3), (4, 3), (3, 4), (4, 4)}
    assert stand_height(shape, spider) == 0
    assert stand_height(shape, spider, Vec2(x=3, y=1)) == 10
    assert spider.position == Vec3(x=3, y=3, z=0)


@pytest.mark.parametrize('origin,code', [
    ((3, 2), 'mixed_support_height'),
    ((0, 1), 'unsupported_footprint'),
    ((14, 13), 'unsupported_footprint'),
])
def test_partial_or_mixed_large_support_refuses(origin, code):
    with pytest.raises(ValueError, match=code):
        stand_height(gallery(), actor(*origin, size=2))


def test_nearest_whole_footprints_replaces_origin_distance():
    shape = ArenaGeometry.model_validate(geometry(21, 21))
    tree = actor(3, 3, size=3, kind='awakened_tree_natural')
    hero = actor(7, 4)
    assert footprint_distance_feet(shape, tree, hero) == 10
    assert footprint_distance_feet(shape, hero, tree) == 10
    hero.position.x = 8
    assert footprint_distance_feet(shape, tree, hero) == 15


def test_gallery_vertical_difference_controls_bite_and_slam_distance():
    shape = gallery()
    ground = actor(3, 3)
    gallery_actor = actor(3, 2)
    assert footprint_distance_feet(shape, ground, gallery_actor) == 10
    assert footprint_distance_feet(shape, ground, gallery_actor) > 5
    assert footprint_distance_feet(shape, ground, gallery_actor) <= 10


@pytest.mark.parametrize('mode,altitude', [('flight', 0), ('flight', 5), ('ground', 5)])
def test_actual_airborne_state_refuses_instead_of_becoming_grounded(mode, altitude):
    unit = actor(3, 3)
    unit.movement_mode, unit.flight_altitude_feet = mode, altitude
    before = unit.model_copy(deep=True)
    with pytest.raises(ValueError, match='flight_consumer_not_released'):
        stand_height(gallery(), unit)
    with pytest.raises(ValueError, match='flight_consumer_not_released'):
        footprint_distance_feet(gallery(), unit, actor(5, 3))
    assert unit == before


def test_context_has_an_independent_declared_geometry_copy_and_no_clock():
    shape = gallery()
    context = BotanicalArenaContext(encounter_id='encounter.probe', location='room', geometry=shape)
    assert set(context.model_dump()) == {'encounter_id', 'location', 'geometry'}
    index = next(index for index, surface in enumerate(shape.surfaces) if surface.height_feet == 10)
    shape.surfaces[index].height_feet = 0
    assert context.geometry.surfaces[index].height_feet == 10


def test_duplicate_support_is_damage_even_when_the_unit_is_elsewhere():
    shape = gallery()
    shape.surfaces.append(shape.surfaces[0].model_copy())
    with pytest.raises(ValueError, match='duplicate_surface'):
        stand_height(shape, actor(7, 12))
