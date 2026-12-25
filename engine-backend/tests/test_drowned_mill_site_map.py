from __future__ import annotations

from adventure.site_map import build_site_map, layout_locations
from adventure.world import WorldSession
from srd.dice import ScriptedRng
from tests.test_drowned_mill_world import _crush, _world


def _node(world: WorldSession, location_id: str):
    view = world.to_state().world
    assert view is not None
    assert view.site_map is not None
    return next(item for item in view.site_map.nodes if item.id == location_id)


def test_layout_loft_above_floor_wheel_west() -> None:
    world = _world()
    pos = layout_locations(world.ir)
    floor_east, floor_up = pos["loc.mill_floor"]
    loft_east, loft_up = pos["loc.loft"]
    grain_east, grain_up = pos["loc.grain_store"]
    wheel_east, _wheel_up = pos["loc.wheel_pit"]
    under_east, _under_up = pos["loc.undercroft"]
    sluice_east, _ = pos["loc.sluice_gate"]
    assert loft_up > floor_up
    assert grain_up < floor_up
    assert loft_east == floor_east
    assert grain_east == floor_east
    assert wheel_east < under_east < sluice_east


def test_site_map_marks_water_and_blocked_sluice() -> None:
    world = _world()
    world.map_mapped.update(loc.id for loc in world.ir.locations)
    view = world.to_state().world
    assert view is not None
    mill = view.site_map
    assert mill is not None
    ids = {node.id for node in mill.nodes}
    assert ids == {loc.id for loc in world.ir.locations}
    loft = _node(world, "loc.loft")
    floor = _node(world, "loc.mill_floor")
    grain = _node(world, "loc.grain_store")
    assert loft.row < floor.row
    assert floor.col == grain.col
    assert grain.row > floor.row
    assert floor.current is True
    assert loft.water == "none"
    assert grain.water == "ankle"
    assert _node(world, "loc.undercroft").water == "knee"
    blocked = next(
        edge
        for edge in mill.edges
        if set((edge.a, edge.b)) == {"loc.sluice_gate", "loc.undercroft"}
    )
    assert blocked.blocked is True


def test_location_art_and_sluice_variants() -> None:
    world = _world()
    world.map_mapped.update(loc.id for loc in world.ir.locations)
    assert world.to_state().world.location_art == "mill_floor"  # type: ignore[union-attr]
    world.do("travel:loc.loft")
    assert world.to_state().world.location_art == "loft"  # type: ignore[union-attr]
    world.do("travel:loc.mill_floor")
    world.do("travel:loc.grain_store")
    assert world.to_state().world.location_art == "grain_store"  # type: ignore[union-attr]
    _crush(world)
    world.do("travel:loc.sluice_gate")
    sluice = world.to_state().world
    assert sluice is not None
    assert sluice.location_art == "sluice_closed"
    world.do("solve:obstacle.sluice:sol.force")
    opened = world.to_state().world
    assert opened is not None
    assert opened.location_art == "sluice_open"
    assert _node(world, "loc.undercroft").water == "waist"
    edge = next(
        item
        for item in opened.site_map.edges  # type: ignore[union-attr]
        if set((item.a, item.b)) == {"loc.sluice_gate", "loc.undercroft"}
    )
    assert edge.blocked is False
    world.do("travel:loc.millers_room")
    assert world.to_state().world.location_art == "millers_room"  # type: ignore[union-attr]
    world.do("travel:loc.sluice_gate")
    world.do("travel:loc.undercroft")
    assert world.to_state().world.location_art == "undercroft_waist"  # type: ignore[union-attr]
    _crush(world, leave_one=True)
    world.do("travel:loc.wheel_pit")
    pit = world.to_state().world
    assert pit is not None
    assert pit.location_art == "wheel_jammed"
    world.flags.add("flag.wheel_running")
    running = world.to_state().world
    assert running is not None
    assert running.location_art == "wheel_turning"
    assert _node(world, "loc.wheel_pit").water == "chest"


def test_build_site_map_matches_ir_without_session() -> None:
    world = WorldSession(rng=ScriptedRng([20] * 8))
    mill = build_site_map(
        world.ir,
        current_id="loc.mill_floor",
        water={loc.id: loc.water_depth for loc in world.ir.locations},
        open_obstacles=set(),
    )
    assert mill.cols >= 3
    assert mill.rows >= 3
    assert len(mill.nodes) == len(world.ir.locations)
