"""Recreate the placement viewer's opening frames with the real adventure projection."""

import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

GAME = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GAME.parent / "engine-backend"))

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from models import Vec2


# Earlier arrangements of the live mill and mine. The regional maps
# use live campaigns and compare obstacles against the previous open floor.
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


def torch_party():
    """Take a real carried torch into the dark crypt in this disposable session."""
    from models import CharacterDraft
    from parties import begin_adventure, new_party
    from srd.carried_light import PACK_LIGHTS, quantity
    from srd.character import finalize_character

    builds = GAME.parent / "docs/focused-party-builds.json"
    members = json.loads(builds.read_text(encoding="utf-8"))["members"]
    records = [finalize_character(CharacterDraft.model_validate(m["draft"]), character_id=f"review-{i}")
               for i, m in enumerate(members)]
    world = begin_adventure(new_party("Hollowbeck", records), "hollowbeck")
    bearer = world.party_slots[0].record
    pack = next(k for k in PACK_LIGHTS if "torch" in PACK_LIGHTS[k] and quantity(bearer, k))
    world.do(f"light:unpack:{bearer.id}:{pack}")
    world.do(f"gear:equip:{bearer.id}:main_hand:-:0")
    world.do(f"gear:equip:{bearer.id}:off_hand:torch:0")
    world.do(f"light:ignite:{bearer.id}:torch")
    return world


def setup(adventure, encounter_id):
    ir = load_adventure(adventure)
    encounter = ir.encounter(encounter_id)
    world = torch_party() if encounter_id == "encounter.ghoul" else WorldSession(ir, random.Random(19))
    world.location_id = encounter.location
    world._start_combat(encounter)
    state = world.to_state()
    state.session_instance = f"review-{encounter_id}"
    return world, state


def opening(adventure, encounter_id):
    world, state = setup(adventure, encounter_id)
    if not state.scenery_placements:
        raise ValueError(f"No visible anchors in {encounter_id}")
    views = {"live": state.model_dump(mode="json")}
    if encounter_id in PREVIOUS:
        views["previous"] = comparison(world, state, PREVIOUS[encounter_id]).model_dump(mode="json")
    if encounter_id == "encounter.adit":
        # A second disposable world keeps the cover changes independent.
        world, state = setup(adventure, encounter_id)
        views["behind"] = comparison(world, state, BEHIND_GUARD).model_dump(mode="json")
    return views


def regional_opening(arc, encounter_id, level, *, full_moon=False):
    """Run the campaign's normal fight setup in a throwaway regional store."""
    # Reuse the regional QA entry point to skip travel only. No campaign or
    # map annotations are written to the player's store or to the battle state.
    tests = str(GAME.parent / "engine-backend/tests")
    if tests not in sys.path:
        sys.path.append(tests)
    from regional_fix_helpers import encounter_specs, enter, warp
    from test_regional_downed_recovery import _send_arc

    with TemporaryDirectory() as root:
        session = enter(Path(root), arc, level=level)
        location = encounter_specs(arc)[encounter_id]["location"]
        if full_moon:
            warp(session, arc, part="slice2", location_id=location, slice2_unlocked=True, slice_id="slice2")
            _send_arc(session, arc, "wait_for_full_moon_1709")
        else:
            warp(session, arc, part="slice1", location_id=location)
        view = _send_arc(session, arc, "start_tactical_combat", {"encounter_id": encounter_id})
        state = view.combat
        banner = view.regional_arcs.active_combat
        if state is None or banner is None or (banner.arc, banner.encounter_id) != (arc, encounter_id):
            raise ValueError(f"Missing regional opening for {encounter_id}")
        if (state.width, state.height) != (14, 12) or state.water_tiles or state.cover_tiles or state.elevation_tiles or state.void_tiles:
            raise ValueError(f"Review the terrain and shoreline again for {encounter_id}")
        state.session_instance = f"review-{encounter_id}"
        # Give Link.shown the campaign envelope that identifies this battle in play.
        return {"campaign": view.model_dump(mode="json")}


if __name__ == "__main__":
    from bay_openings import bay_opening
    from shire_castle_openings import SITES, shire_castle_opening

    states = [opening("drowned_mill", "encounter.bandits"),
              opening("hollowbeck", "encounter.row_skeletons"),
              opening("hollowbeck", "encounter.adit"),
              opening("hollowbeck", "encounter.dig_floor"),
              opening("hollowbeck", "encounter.pen_guard"),
              opening("hollowbeck", "encounter.ghoul"),
              regional_opening("greywoods_shire", "encounter.bmgw.0409_strangeholms_oozes", 6),
              regional_opening("greywoods_shire", "encounter.bmgw.0608_ashdown_creek", 6),
              regional_opening("southern_frontier", "encounter.bmsf.1709_weretiger_monolith", 9, full_moon=True)]
    states.extend(bay_opening(site) for site in ("fleet", "garden", "trench"))
    states.extend(shire_castle_opening(site) for site in SITES)
    path = GAME / "build" / "encounters.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(states, separators=(",", ":")), encoding="utf-8")
    print(f"Prepared {len(states)} encounters in {path}")
