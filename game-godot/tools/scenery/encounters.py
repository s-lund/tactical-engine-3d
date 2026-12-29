"""Recreate the placement viewer's opening frames with the real adventure projection."""

import json
from pathlib import Path
import random
import sys

GAME = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GAME.parent / "engine-backend"))

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from models import Vec2


# Only comparison views override the adventure. The default opening is always
# the live projection, including its original feature IDs and actor positions.
PREVIOUS = {
    "encounter.bandits": {(4, 0): (1, 0), (5, 0): (10, 0), (7, 9): (1, 9), (8, 9): (10, 9)},
    "encounter.adit": {(6, 3): (2, 7), (7, 3): (7, 2)},
}
BEHIND_GUARD = {(6, 3): (5, 3), (7, 3): (6, 3)}


def comparison(world, current, moves):
    """Reproject a disposable encounter with its cover and models moved together."""
    game = world.game
    before = {(p.tile.x, p.tile.y) for p in current.scenery_placements}
    after = {moves.get(tile, tile) for tile in before}
    if not moves.keys() <= before or len(after) != len(before) or before != game.cover_tiles:
        raise ValueError("Preview no longer matches the encounter's cover")
    if any(not game.grid.in_bounds(*tile) for tile in after):
        raise ValueError("Preview extends beyond the encounter")
    moved = []
    for hint in current.scenery_placements:
        old = hint.tile.x, hint.tile.y
        x, y = moves.get(old, old)
        if hint.unit_id:
            unit = game.units[hint.unit_id]
            if (x, y) not in game.elevation_tiles or any(
                (other.position.x, other.position.y) == (x, y) for other in game.units.values()
            ):
                raise ValueError("Sacks need an unoccupied ledge")
            unit.position = unit.position.model_copy(update={"x": x, "y": y})
        else:
            facing = "S" if y < current.height // 2 else "N"
            moved.append(hint.model_copy(update={"tile": Vec2(x=x, y=y), "facing": facing}))
    if moved:
        # The second crate can move into the first one's former cell.
        original = game.mechanical_cover.copy()
        game.mechanical_cover.clear()
        for x, y in before:
            tx, ty = moves.get((x, y), (x, y))
            game.mechanical_cover[f"{tx},{ty}"] = original[f"{x},{y}"]
    game.cover_tiles = after
    preview = world.to_state()
    preview.session_instance = current.session_instance
    if moved:
        visible = {(p.x, p.y) for p in preview.visible_tiles} if preview.visible_tiles is not None else None
        for hint in moved:
            x, y = hint.tile.x, hint.tile.y
            other_y = y - 1 if hint.facing == "S" else y + 1
            if visible is not None and not {(x, y), (x, other_y)} <= visible:
                raise ValueError("The crate edge must be visible")
        preview.scenery_placements = moved
    if {p.feature_id for p in preview.scenery_placements} != {p.feature_id for p in current.scenery_placements}:
        raise ValueError("Preview lost a scenery anchor")
    return preview


def setup(adventure, encounter_id):
    ir = load_adventure(adventure)
    encounter = ir.encounter(encounter_id)
    world = WorldSession(ir, random.Random(19))
    world.location_id = encounter.location
    world._start_combat(encounter)
    state = world.to_state()
    if not state.scenery_placements:
        raise ValueError(f"No visible anchors in {encounter_id}")
    state.session_instance = f"review-{encounter_id}"
    return world, state


def opening(adventure, encounter_id):
    world, state = setup(adventure, encounter_id)
    views = {"live": state.model_dump(mode="json")}
    if encounter_id in PREVIOUS:
        views["previous"] = comparison(world, state, PREVIOUS[encounter_id]).model_dump(mode="json")
    if encounter_id == "encounter.adit":
        # A second disposable world keeps the cover changes independent.
        world, state = setup(adventure, encounter_id)
        views["behind"] = comparison(world, state, BEHIND_GUARD).model_dump(mode="json")
    return views


if __name__ == "__main__":
    states = [opening("drowned_mill", "encounter.bandits"),
              opening("hollowbeck", "encounter.row_skeletons"),
              opening("hollowbeck", "encounter.adit")]
    path = GAME / "build" / "encounters.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(states, separators=(",", ":")), encoding="utf-8")
    print(f"Prepared {len(states)} encounters in {path}")
