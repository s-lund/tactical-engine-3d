"""Disposable Smoking Bay comparisons. Neither the campaign nor its saves are edited."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from campaign_player import project
from los import cover_between
from pathfinding import dijkstra_reachable

# The live encounter defines all scenery. Select a trip worth comparing
# through the centre of each site, from a starting hero to an open tile.
TRIPS = {
    "fleet": ("1112_wreck", (5, 9), (5, 5)),
    "garden": ("2416_azure_trial", (5, 9), (3, 5)),
    "trench": ("2714_skeleton", (6, 9), (6, 5)),
}


def _sample(game, start, target):
    """Same start and destination in both layouts, ignoring turn distance only."""
    hero = next(u for u in game.units.values() if u.controller == "player"
                and (u.position.x, u.position.y) == start)
    blocked, bodies, difficult = game._move_layers(hero)
    paths = dijkstra_reachable(game.grid, start, 100, blocked, no_stand=bodies, difficult=difficult)
    route = [start] + [cell for cell in paths[target].path if cell != start]
    if set(route) & blocked:
        raise ValueError("Path enters a scenery footprint")
    enemies = [u for u in game.units.values() if u.controller == "ai"]
    cover = [cover_between(u, player, game.units.values()) for u in enemies
             for player in game.units.values() if player.controller == "player"]
    return {"route": route, "cover": cover}


def _check_passage(game, unit):
    """Test the entire footprint against the scenery on a path across the arena."""
    blocked, _, _ = game._move_layers(unit)
    w, h = unit.footprint_w, unit.footprint_h
    invalid = {(x, y) for x in range(game.grid.width) for y in range(game.grid.height)
               if x+w > game.grid.width or y+h > game.grid.height
               or any((x+i, y+j) in blocked for i in range(w) for j in range(h))}
    start = unit.position.x, unit.position.y
    routes = dijkstra_reachable(game.grid, start, 100, invalid)
    if not any(y == game.grid.height-h for x, y in routes):
        raise ValueError(f"No {w} by {h} passage left for {unit.id}")


def bay_opening(site):
    sys.path.append(str(Path(__file__).resolve().parents[3] / "engine-backend/tests"))
    from regional_fix_helpers import encounter_specs, enter, warp
    from test_regional_downed_recovery import _send_arc

    arc = "smoking_bay"
    name, start, target = TRIPS[site]
    eid = "encounter.bmsb." + name
    with TemporaryDirectory() as root:
        session = enter(Path(root), arc, level=9)
        loc = encounter_specs(arc)[eid]["location"]
        second = site != "fleet"
        warp(session, arc, part="slice2" if second else "slice1", location_id=loc,
             **({"slice_unlocked": 2} if second else {}))
        view = _send_arc(session, arc, "start_tactical_combat", {"encounter_id": eid})
        state = view.combat
        if not state or not state.underwater or view.regional_arcs.active_combat.encounter_id != eid:
            raise ValueError(f"Expected underwater combat for {eid}")
        if (state.width, state.height) != (14, 12) or state.void_tiles or state.elevation_tiles or state.cover_tiles:
            raise ValueError(f"Review terrain for {eid}")
        live = view.model_dump(mode="json")
        game = session._arc_combat.game
        obstacles = [u.id for u in state.units if u.controller == "scenery"]
        if not obstacles or not all(key.startswith(site + "-") for key in obstacles):
            raise ValueError(f"Unexpected obstacles in {site}")
        for unit in game.units.values():
            if unit.controller == "ai":
                _check_passage(game, unit)
        current = _sample(game, start, target)
        # Preserve the campaign projection above. Only the comparison drops
        # the obstacles, in this temporary game, for the previous open floor.
        for key in obstacles:
            del game.units[key]
        previous = project(session).combat
        original = _sample(game, start, target)
        if state.deployment_tiles != previous.deployment_tiles or original["route"] == current["route"]:
            raise ValueError(f"Check the comparison trip and deployment in {site}")
        changed = sum(a != b for a, b in zip(original["cover"], current["cover"], strict=True))
        print(f"{site}: {changed}/{len(original['cover'])} opening lines differ. "
              f"{original['route']} -> {current['route']}")
        return {"campaign": live, "bay": site, "open_floor": previous.model_dump(mode="json"),
                "obstacles": obstacles, "routes": [original["route"], current["route"]],
                "changed": changed, "pairs": len(original["cover"])}
