"""Knowledge controls both map data and coarse illustration sections."""
import pytest
from pydantic import ValidationError
from adventure.catalog import ADVENTURE_FILES
from adventure.loader import load_ir
from adventure.world import WorldSession
from adventure.ir import Item, MapReveal
from models import WorldSnapshot


def world_at(location):
    world = WorldSession(ir=load_ir(ADVENTURE_FILES["hollowbeck"]))
    world.location_id = location
    world.visited_locations = {location}
    return world


def test_cemetery_shows_crypt_door_but_no_chamber_or_stairs():
    world = world_at("loc.grounds")
    view = world._site_map_view()
    crypt = next(node for node in view.nodes if node.id == "loc.crypt")
    assert (crypt.x, crypt.y) == (62, 20)
    assert crypt.name == "Crypt entrance"
    assert crypt.level == "Interior unknown"
    assert not crypt.mapped and not crypt.visited and not crypt.cleared
    assert crypt.art_source == "exterior" and not crypt.art
    assert not view.reveals
    assert not crypt.travel_action
    edge = next(edge for edge in view.edges if "loc.crypt" in (edge.a, edge.b))
    assert edge.blocked and not edge.via
    world._grant_item("item.crypt_key")
    assert next(node for node in world._site_map_view().nodes if node.id == "loc.crypt").travel_action
    world.do("map-travel:loc.crypt")
    view = world._site_map_view()
    assert len(view.reveals) == 1
    assert next(edge for edge in view.edges if "loc.crypt" in (edge.a, edge.b)).via == [(62, 20)]


def test_mine_entry_does_not_reveal_depth_names_or_hidden_connections():
    world = world_at("loc.m1")
    view = world._site_map_view()
    assert {node.id for node in view.nodes} == {"loc.m1", "loc.m2"}
    assert not view.reveals
    assert len(view.edges) == 1
    assert view.rows == 1
    exit_node = next(node for node in view.nodes if node.id == "loc.m2")
    assert exit_node.name == "Unexplored passage" and exit_node.level == "Interior unknown"
    assert exit_node.art_source == "unknown" and not exit_node.art
    text = view.model_dump_json()
    assert "Deep workings" not in text and "loc.m7" not in text and "Sorting Floor" not in text


def test_entering_room_reveals_only_that_room_and_its_exits():
    world = world_at("loc.m2")
    view = world._site_map_view()
    assert {node.id for node in view.nodes} == {"loc.m1", "loc.m2", "loc.m3"}
    assert len(view.reveals) == 1
    room = next(node for node in view.nodes if node.id == "loc.m2")
    assert room.mapped and room.visited
    unknown = next(node for node in view.nodes if node.id == "loc.m3")
    assert unknown.water == "none" and not unknown.mapped


def test_visible_tower_height_does_not_reveal_its_interior():
    world = WorldSession()
    view = world._site_map_view()
    loft = next(node for node in view.nodes if node.id == "loc.loft")
    assert loft.level == "Visible upper storey" and not loft.mapped
    assert "loc.undercroft" not in {node.id for node in view.nodes}


def test_map_item_remembers_only_declared_layout_after_item_is_gone_and_save_load():
    world = world_at("loc.m1")
    world.ir.items.append(Item(id="item.partial_plan", name="A torn mine plan", map_reveals=[
        MapReveal(location="loc.m5", detail="known", label="A chamber below"),
        MapReveal(location="loc.m2", detail="mapped"),
    ]))
    world._grant_item("item.partial_plan")
    world.inventory.pop("item.partial_plan")
    restored = WorldSession(ir=world.ir, snapshot=world.snapshot())
    view = restored._site_map_view()
    assert {node.id for node in view.nodes} == {"loc.m1", "loc.m2", "loc.m5"}
    rumour = next(node for node in view.nodes if node.id == "loc.m5")
    assert rumour.name == "A chamber below" and not rumour.mapped
    plan = next(node for node in view.nodes if node.id == "loc.m2")
    assert plan.mapped and not plan.visited and not plan.cleared
    assert not rumour.travel_action
    assert len(view.reveals) == 1
    assert not any("loc.m5" in (edge.a, edge.b) for edge in view.edges)


def test_testimony_is_specific_and_does_not_mark_visit():
    world = world_at("loc.m1")
    fact = world.ir.actors[0].knowledge[0]
    fact.map_reveals = [MapReveal(location="loc.m5", label="A prison somewhere inside")]
    world.knowledge.add(fact.id)
    node = next(node for node in world._site_map_view().nodes if node.id == "loc.m5")
    assert node.name == "A prison somewhere inside" and not node.mapped and not node.visited
    assert "loc.m7" not in {node.id for node in world._site_map_view().nodes}


def test_invalid_reveal_fails_ir_validation_and_legacy_save_is_conservative():
    data = load_ir(ADVENTURE_FILES["hollowbeck"]).model_dump()
    data["items"][0]["map_reveals"] = [{"location": "loc.typo"}]
    with pytest.raises(ValidationError, match="Unknown map reveal"):
        type(load_ir(ADVENTURE_FILES["hollowbeck"])).model_validate(data)
    world = world_at("loc.m1")
    old = world.snapshot().model_dump()
    for key in ("map_known", "map_mapped", "visited_locations"):
        old.pop(key)
    restored = WorldSession(ir=world.ir, snapshot=WorldSnapshot.model_validate(old))
    assert not restored._site_map_view().reveals


def test_authored_sightline_can_reveal_unreachable_space_without_visiting_it():
    world = world_at("loc.m1")
    world.ir.location("loc.m1").map_reveals = [MapReveal(location="loc.m7", detail="mapped")]
    node = next(node for node in world._site_map_view().nodes if node.id == "loc.m7")
    assert node.mapped and not node.visited and not node.travel_action
    assert len(world._site_map_view().reveals) == 1


def test_mapped_thumbnail_is_bounded_to_revealed_section():
    world = world_at("loc.m4")
    view = world._site_map_view()
    node = next(node for node in view.nodes if node.id == "loc.m4")
    region = view.reveals[0]
    assert node.art_width == region.width and node.art_height == region.height
    assert node.art_x == region.x + region.width / 2
    assert node.art_y == region.y + region.height / 2
