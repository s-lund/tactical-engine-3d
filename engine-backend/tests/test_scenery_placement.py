"""Scenery is a projection of an adventure encounter, never extra game objects."""

import random

import pytest

from adventure.arena import project_scenery
from adventure.catalog import load_adventure
from adventure.world import WorldSession
from models import Vec2


@pytest.mark.parametrize(("adventure", "name", "family", "cells"), [
    ("drowned_mill", "bandits", "grain_sacks", {(4, 0), (5, 0), (7, 9), (8, 9)}),
    ("hollowbeck", "row_skeletons", "headstone", {(x, 2) for x in range(1, 11, 2)}),
    ("hollowbeck", "adit", "crate", {(2, 2), (6, 3), (7, 3)}),
])
def test_scenery_is_a_stable_view(adventure, name, family, cells, monkeypatch):
    ir = load_adventure(adventure)
    encounter = ir.encounter(f"encounter.{name}")
    world = WorldSession(ir, random.Random(19))
    world.location_id = encounter.location
    assert not world.to_state().scenery_placements
    checkpoint = world.snapshot()
    world._start_combat(encounter)
    state = world.to_state()
    placed = state.scenery_placements
    assert {p.family for p in placed} == {family}
    assert {(p.tile.x, p.tile.y) for p in placed} == cells
    assert {(p.x, p.y) for p in state.cover_tiles} == world.game.cover_tiles == cells
    assert cells.isdisjoint((p.x, p.y) for p in state.deployment_tiles)
    assert len(placed) == len({p.feature_id for p in placed}) == len(cells)
    if name == "bandits":
        assert {p.unit_id for p in placed} == {u.id for u in state.units if u.kind == family}
        assert [(p.unit_id, p.tile.x, p.tile.y, p.facing) for p in placed] == [
            ("sacks-1", 4, 0, "S"), ("sacks-2", 5, 0, "S"),
            ("sacks-3", 7, 9, "N"), ("sacks-4", 8, 9, "N"),
        ]
        assert all((p.tile.x, p.tile.y) in world.game.units[p.unit_id].occupied_cells() for p in placed)
        assert cells <= world.game.elevation_tiles and cells.isdisjoint(world.game.water_tiles)
        assert all(state.support_heights_feet[f"{x},{y}"] == 3 for x, y in cells)
    else:
        assert all(p.anchor == "edge" and not p.unit_id and p.facing == "S" for p in placed)
        assert world.game.mechanical_cover == {f"{x},{y}": "half" for x, y in cells}
    if name == "adit":
        assert {p.feature_id.split("/")[-1]: (p.tile.x, p.tile.y) for p in placed} == {
            "ore": (2, 2), "chest": (6, 3), "tools": (7, 3),
        }
        assert any(u.kind == "cultist" and (u.position.x, u.position.y) == (5, 3) for u in state.units)
        assert any(u.kind == "zombie" and (u.position.x, u.position.y) == (2, 2) for u in state.units)

    restored = WorldSession(ir, random.Random(19), snapshot=checkpoint)
    restored._start_combat(encounter)
    assert restored.to_state().scenery_placements == placed
    rng = world.rng.getstate()
    with monkeypatch.context() as patch:
        patch.setattr("adventure.arena.project_scenery", lambda *_: None)
        plain = world.to_state()
    # Includes all legal actions, routes, visibility, cover, deployment, units and targeting.
    presentation = {"scenery_placements", "support_heights_feet"}
    assert state.model_dump(exclude=presentation) == plain.model_dump(exclude=presentation)
    assert world.rng.getstate() == rng
    plain.visible_tiles = []
    project_scenery(plain, world.game, ir.adventure.id, encounter)
    assert not plain.scenery_placements and not plain.support_heights_feet


def test_feature_edges_require_both_visible_cells_and_their_own_source():
    ir = load_adventure("hollowbeck")
    encounter = ir.encounter("encounter.row_skeletons")
    world = WorldSession(ir, random.Random(19))
    world.location_id = encounter.location
    world._start_combat(encounter)
    plain = world.game.to_state()
    plain.visible_tiles = [Vec2(x=1, y=2), Vec2(x=3, y=1), Vec2(x=3, y=2)]
    project_scenery(plain, world.game, ir.adventure.id, encounter)
    assert [(p.tile.x, p.tile.y, p.facing) for p in plain.scenery_placements] == [(3, 2, "S")]
    assert not world.game.to_state().scenery_placements
    world.game.cover_tiles.remove((3, 2))
    assert (3, 2) not in {(p.tile.x, p.tile.y) for p in world.to_state().scenery_placements}
    other = ir.encounter("encounter.ghoul")
    world.location_id = other.location
    world._start_combat(other)
    assert not world.to_state().scenery_placements


@pytest.mark.parametrize(("name", "groups", "cover"), [
    ("dig_floor", 6, {(2, 7), (5, 7), (8, 7), (11, 7)}),
    ("pen_guard", 8, {(4, 1)}),
    ("ghoul", 4, set()),
])
def test_hollowbeck_room_anchors_follow_the_game(name, groups, cover, monkeypatch):
    ir = load_adventure("hollowbeck")
    encounter = ir.encounter(f"encounter.{name}")
    world = WorldSession(ir, random.Random(19))
    world.location_id = encounter.location
    world._start_combat(encounter)
    state = world.to_state()
    rng = world.rng.getstate()
    with monkeypatch.context() as patch:
        patch.setattr("adventure.arena.project_scenery", lambda *_: None)
        plain = world.to_state()
    assert state.model_dump(exclude={"scenery_placements"}) == plain.model_dump(exclude={"scenery_placements"})
    assert world.rng.getstate() == rng
    assert world.game.cover_tiles == cover
    if name == "ghoul":
        # A party without a light cannot see the shelves at the opening.
        assert not state.scenery_placements
    else:
        assert len(state.scenery_placements) == groups
    plain.visible_tiles = None
    project_scenery(plain, world.game, ir.adventure.id, encounter)
    hints = {p.feature_id.split("/")[-1]: p for p in plain.scenery_placements}
    assert len(hints) == len(plain.scenery_placements) == groups
    assert {(p.cover_tile.x, p.cover_tile.y) for p in hints.values() if p.cover_tile} == cover
    if name == "dig_floor":
        assert hints["bench"].tile == Vec2(x=2, y=7)
        assert {(i.x, i.y) for i in world.game.tactical_interactions} == {(2, 7), (3, 7)}
        assert hints["ramp"].anchor == "deck"
        world.game.elevation_tiles.remove((8, 2))
        assert "ramp" not in {p.family for p in world.to_state().scenery_placements}
    elif name == "pen_guard":
        assert hints["entry"].tile == Vec2(x=4, y=0)
        assert hints["entry"].cover_tile == Vec2(x=4, y=1)
        assert hints["west_wall"].tile.y == hints["east_wall"].tile.y == 0
        assert any(u.kind == "cultist" and (u.position.x, u.position.y) == (4, 2) for u in state.units)
    else:
        assert {p.family for p in hints.values()} == {"shelf"}
        assert hints["biers"].facing == "E"
    # Seeing the centre alone must not disclose a neighbouring cell's contents.
    plain.scenery_placements.clear()
    plain.visible_tiles = [next(iter(hints.values())).tile]
    project_scenery(plain, world.game, ir.adventure.id, encounter)
    assert not plain.scenery_placements
