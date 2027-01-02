"""Compare live openings with their last 14×12 deployments, including old props.

Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Only the comparison changes
the disposable game. The live projection comes straight from campaign setup.
"""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

GAME = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(GAME.parent / "engine-backend"))

from ai_tactical import hazard_aware_reachable
from bay_openings import DIVES
from campaign_player import project
from game_movement import movement_grid_for_unit
from grid import Grid
from los import cover_between
from models import Vec3
from regional_openings import SITES
from srd.hide import would_have_los

sys.path.append(str(GAME.parent / "engine-backend/tests"))
from regional_fix_helpers import enter, start_scenery_battle


ROOMS = ("bandits", "row_skeletons", "adit", "dig_floor", "pen_guard", "ghoul")

# Region, encounter, level, flank stops on the live board, former object anchors.
# No live unit placement or grid dimensions are supplied by the viewer.
RESIZED = {
    "holms": ("greywoods_shire", "encounter.bmgw.0409_strangeholms_oozes", 6, ((3, 12), (18, 12)), {}),
    "ashdown": ("greywoods_shire", "encounter.bmgw.0608_ashdown_creek", 6, ((7, 13), (15, 13)), {}),
    "tave": ("southern_frontier", "encounter.bmsf.1709_weretiger_monolith", 9, ((3, 9), (13, 9)), {}),
    **DIVES,
    "rednut": ("greywoods_shire", "encounter.bmgw.0302_rednut_snakes", 7, ((6, 12), (14, 12)),
               {"stranded-trunk": (6, 6), "rooted-rednut": (0, 8)}),
    "thornbrush": ("castle_intrigue", "encounter.bmci.thornbrush_boars", 6, ((6, 9), (10, 9)),
                   {"trail-fork": (6, 6), "west-spur": (3, 5), "west-thicket": (1, 6),
                    "east-spur": (10, 5), "east-thicket": (10, 6), "north-thicket": (4, 1)}),
    "wagons": ("borders", "encounter.bmb1.troll_wagon_pack", 5, ((8, 9), (15, 9)),
               {"overturned-wagon": (6, 5), "broken-axle": (2, 6), "east-wagon": (11, 3)}),
    "cove": ("vasan", "encounter.bmv.supply_guards", 6, ((5, 12), (14, 12)),
             {"long-screen": (5, 6), "water-and-oars": (5, 5), "shore-screen": (9, 4), "pork-barrels": (10, 5)}),
    "brood": ("northeast_wilds", "encounter.bmnw.2401_ant_queen_chamber", 10, ((2, 7), (7, 8)),
              {"central-rib": (5, 6), "east-rib": (10, 5), "west-rib": (2, 8)}),
}
ORDER = ("holms", "ashdown", "tave", "fleet", "garden", "trench", "rednut", "thornbrush",
         "scriptorium", "wagons", "cove", "brood", "farm", "silver", "forge")


def measure(game, stops=()):
    heroes, enemies = game._living("player"), game._living("ai")
    lines, costs, route = {}, {}, []
    best = float("inf")
    for actor in heroes + enemies:
        start = actor.position.x, actor.position.y
        width, depth = actor.footprint_w, actor.footprint_h
        blocked, bodies, hard = game._move_layers(actor)
        paths = hazard_aware_reachable(movement_grid_for_unit(game, actor), start, 100,
                                       blocked, no_stand=bodies, difficult=hard, footprint=(width, depth))
        if stops:
            far = 0 if actor.controller == "player" else game.grid.height - depth
            if not set(stops) <= paths.keys() or not any(y == far for _, y in paths):
                raise ValueError(f"{actor.id} lost a side passage or the far edge")
        for other in (enemies if actor.controller == "player" else heroes):
            pair = actor.id, other.id
            lines[pair] = (cover_between(actor, other, game.units.values()),
                           would_have_los(actor, other, game.units.values()))
            adjacent = {(x+dx, y+dy) for x, y in other.occupied_cells()
                        for dx in range(-width, 2) for dy in range(-depth, 2)}
            choices = paths.keys() & adjacent
            if not choices:
                continue
            finish = min(choices, key=lambda tile: (paths[tile][0].cost, tile))
            path = paths[finish][0]
            costs[pair] = path.cost
            if path.cost < best and actor.controller == "player":
                best = path.cost
                route = [start] + [tile for tile in path.path if tile != start]
    if not route or not all(any(a == u.id for a, _ in costs) for u in heroes + enemies):
        raise ValueError("A combatant has no approach")
    return dict(nearest=min(costs.values()), hero=best, route=route, lines=lines, approaches=costs.keys())


def check_floor(state, site):
    zone = {(p.x, p.y) for p in state.deployment_tiles}
    if (len(zone) != 9 or not state.deployment_pending
            or len(state.visible_tiles) != state.width * state.height):
        raise ValueError(f"Review deployment or visibility at {site}")
    used = set()
    for unit in state.units:
        cells = set(unit.occupied_cells())
        if (used & cells or not all(0 <= x < state.width and 0 <= y < state.height for x, y in cells)
                or (unit.controller == "player" and not cells <= zone)
                or (unit.controller != "player" and zone & cells)):
            raise ValueError(f"Check {unit.id} at {site}")
        used.update(cells)


def former_floor(session, site, props, anchors):
    game = session._arc_combat.game
    game.grid = Grid(14, 12)
    game.discovered_cells.clear()
    # The old spawn search moved Rednut's second swarm and griffon to clear
    # the constrictors and trunk. Use their actual resolved positions.
    enemies = game._living("ai")
    points = [(5, 2), (8, 2), (2, 3), (10, 3), (2, 1)]
    if site == "rednut":
        points[3:] = [(2, 1), (11, 2)]
    for actor, (x, y) in zip(enemies, points[:len(enemies)], strict=True):
        actor.position = Vec3(x=x, y=y, z=0)
    for name, (x, y) in anchors.items():
        uid = f"{site}-{name}"
        game.units[uid] = props[uid].model_copy(update={"position": Vec3(x=x, y=y, z=0)})
    game.begin_deployment(encounter="attacking", approach="S")
    previous = project(session).combat
    check_floor(previous, site)
    return previous, measure(game)


def resized_opening(site):
    arc, eid, level, stops, old_props = RESIZED[site]
    with TemporaryDirectory() as root:
        session = enter(Path(root), arc, level=level)
        view = start_scenery_battle(session, arc, eid)
        banner = view.regional_arcs.active_combat
        state = view.combat
        game = session._arc_combat.game
        if ((banner.arc, banner.encounter_id) != (arc, eid) or state.underwater != (site in DIVES)
                or game.tactical_interactions or game.interaction_loot or state.elevation_tiles
                or state.support_heights_feet or state.water_tiles or state.void_tiles
                or state.difficult_tiles or state.cover_tiles):
            raise ValueError(f"Revisit terrain or interactions at {site}")
        check_floor(state, site)
        live = view.model_dump(mode="json")
        after = measure(game, stops)
        # Isolate the cost of solid objects on today's floor before restoring
        # the previous arena for Tab. Nothing is written to a campaign save.
        props = {u.id: u for u in state.units if u.controller == "scenery"}
        for uid in props:
            del game.units[uid]
        empty = measure(game, stops) if props else after
        previous, before = former_floor(session, site, props, old_props)
        if any(getattr(state, k) != getattr(previous, k) for k in (
                "underwater", "arena_biome", "bright_light_tiles", "dim_light_tiles",
                "combat_actions", "scenery_placements")):
            raise ValueError(f"Environment or actions changed at {site}")
        if (before["approaches"] - after["approaches"] or after["nearest"] <= before["nearest"]
                or empty["hero"] > after["hero"] or not all(v for _, v in after["lines"].values())):
            raise ValueError(f"Review approaches and sight lines at {site}")
        lines = before["lines"]
        changes = sum(lines[pair][0] != after["lines"][pair][0] for pair in lines)
        print(f'{site}: {before["hero"]:.2f} -> {after["hero"]:.2f} squares, '
              f'{empty["hero"]:.2f} on empty floor, {changes}/{len(lines)} cover changes', flush=True)
        return dict(campaign=live, open_floor=previous.model_dump(mode="json"), key=site, site=site,
                    bay=site if site in DIVES else "", resized=True, obstacles=list(props),
                    changed=changes, pairs=len(lines), open_cost=empty["hero"],
                    nearest=[before["nearest"], after["nearest"]], costs=[before["hero"], after["hero"]],
                    routes=[before["route"], after["route"]])


def kept(key, game, **record):
    trip = measure(game)
    return dict(**record, key=key, costs=[trip["hero"]], routes=[trip["route"], trip["route"]])


def generate():
    from encounters import setup

    for key in ROOMS:
        world, state = setup("drowned_mill" if key == "bandits" else "hollowbeck", "encounter."+key)
        yield kept(key, world.game, live=state.model_dump(mode="json"))
    for site in ORDER:
        if site in RESIZED:
            yield resized_opening(site)
            continue
        arc, eid, level, *_ = SITES[site]
        with TemporaryDirectory() as root:
            session = enter(Path(root), arc, level=level)
            view = start_scenery_battle(session, arc, eid)
            yield kept(site, session._arc_combat.game, campaign=view.model_dump(mode="json"), site=site)


if __name__ == "__main__":
    path = GAME / "build" / "sizes.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(list(generate()), separators=(",", ":")), encoding="utf-8")
