"""Site travel is an engine adaptation: visited + resolved encounters allows transit."""
import pytest

from adventure.world import WorldSession
from adventure.catalog import ADVENTURE_FILES
from adventure.loader import load_ir
from models import WorldSnapshot
from tests.test_drowned_mill_world import _crush, _world


def test_unvisited_intermediate_blocks_and_destination_starts_combat():
    world = _world()
    before = world.snapshot()
    with pytest.raises(ValueError, match="No open route"):
        world.do("map-travel:loc.sluice_gate")
    assert world.snapshot() == before
    world.do("map-travel:loc.grain_store")
    assert world.mode == "combat"
    assert "loc.grain_store" in world.visited_locations
    assert not world._location_cleared("loc.grain_store")
    with pytest.raises(ValueError):
        world.do("map-travel:loc.mill_floor")
    _crush(world)
    assert world._location_cleared("loc.grain_store")
    world.do("map-travel:loc.mill_floor")
    elapsed = world.elapsed_rounds
    world.do("map-travel:loc.sluice_gate")
    assert world.location_id == "loc.sluice_gate"
    assert world.elapsed_rounds == elapsed + 20


def test_progress_round_trip_and_legacy_save():
    world = _world()
    world.do("map-travel:loc.loft")
    restored = WorldSession(snapshot=world.snapshot())
    assert restored.visited_locations == {"loc.mill_floor", "loc.loft"}
    assert restored._location_cleared("loc.loft")
    old = world.snapshot().model_dump()
    old.pop("visited_locations")
    restored = WorldSession(snapshot=WorldSnapshot.model_validate(old))
    assert restored.visited_locations == {"loc.loft"}


def test_dialogue_stale_click_and_blocked_gate_cannot_be_bypassed():
    world = _world()
    world.do("talk:actor.wren")
    assert not world._site_routes()
    with pytest.raises(ValueError):
        world.do("map-travel:loc.loft")
    world.dialogue_actor = world.dialogue_node = None
    world.visited_locations.update(loc.id for loc in world.ir.locations)
    world.cleared_encounters.update(enc.id for enc in world.ir.encounters)
    assert "loc.undercroft" not in world._site_routes()
    world.open_obstacles.add("obstacle.sluice")
    assert "loc.undercroft" in world._site_routes()


def test_village_routes_remain_in_site_and_become_available_after_visit():
    world = WorldSession(ir=load_ir(ADVENTURE_FILES["hollowbeck"]))
    assert "loc.chapel" not in world._site_routes()
    world.do("map-travel:loc.street")
    world.do("map-travel:loc.tavern")
    assert world._site_routes()["loc.chapel"] == ["loc.street", "loc.chapel"]
    assert "loc.grounds" not in world._site_routes()
    assert "loc.m1" not in world._site_routes()
    world.do("map-travel:loc.chapel")
    assert world.location_id == "loc.chapel"


def test_all_sites_have_art_anchors_and_only_backend_travel_actions():
    for adventure in ADVENTURE_FILES:
        world = WorldSession(ir=load_ir(ADVENTURE_FILES[adventure]))
        for loc in world.ir.locations:
            world.location_id = loc.id
            view = world._site_map_view()
            assert view.art in {"mill", "village", "cemetery", "mine"}
            assert view.title
            for node in view.nodes:
                assert 5 <= node.x <= 95 and 5 <= node.y <= 95
                assert node.level and node.art_source
                assert bool(node.travel_action) == (node.id in world._site_routes())
