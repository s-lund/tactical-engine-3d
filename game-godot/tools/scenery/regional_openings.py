"""Compare the live regional deployments on maps 13–18 with the previous open floor."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from ai_tactical import hazard_aware_reachable
from campaign_player import project
from los import cover_between
from srd.hide import would_have_los

# Region, encounter, party level and fixed endpoints of the same hero's trip.
SITES = {
    "rednut": ("greywoods_shire", "encounter.bmgw.0302_rednut_snakes", 7, (7, 9), (7, 5)),
    "thornbrush": ("castle_intrigue", "encounter.bmci.thornbrush_boars", 6, (7, 9), (7, 5)),
    "scriptorium": ("castle_intrigue", "encounter.bmci.deep_vault_scriptorium", 9, (6, 9), (6, 3)),
    "wagons": ("borders", "encounter.bmb1.troll_wagon_pack", 5, (7, 9), (7, 4)),
    "cove": ("vasan", "encounter.bmv.supply_guards", 6, (6, 9), (6, 4)),
    "brood": ("northeast_wilds", "encounter.bmnw.2401_ant_queen_chamber", 10, (6, 9), (6, 5)),
}
# Legal stopping places on both sides, keyed by creature width in squares.
PASSAGES = {
    "rednut": {3: {(3, 6), (9, 6)}},
    "thornbrush": {2: {(4, 5), (8, 5)}},
    "scriptorium": {1: {(4, 6), (8, 6)}},
    "wagons": {2: {(4, 5), (9, 6)}, 1: {(4, 6), (9, 6)}},
    "cove": {1: {(4, 6), (8, 6)}},
    "brood": {3: {(2, 5), (7, 5)}, 2: {(3, 5), (7, 5)}, 1: {(4, 6), (7, 6)}},
}


def measure_opening(game, site, start, target):
    """Check legal stopping places, including both ends of each approach."""
    heroes, foes = game._living("player"), game._living("ai")
    route = None
    approaches = set()
    for unit in heroes + foes:
        origin = unit.position.x, unit.position.y
        w, h = unit.footprint_w, unit.footprint_h
        blocked, bodies, difficult = game._move_layers(unit)
        # Multiple turns, with all other creatures left at their opening positions.
        paths = hazard_aware_reachable(game.grid, origin, 100, blocked, no_stand=bodies,
                                       difficult=difficult, footprint=(w, h))
        # Require both flanks, not just some path along the outside edge.
        flanks = PASSAGES[site].get(w, set())
        if not flanks <= paths.keys():
            raise ValueError(f"{unit.id} lost a flank in {site}")
        opponents = foes if unit.controller == "player" else heroes
        for other in opponents:
            adjacent = {(x+dx, y+dy) for x, y in other.occupied_cells()
                        for dx in range(-w, 2) for dy in range(-h, 2)}
            if paths.keys() & adjacent:
                approaches.add((unit.id, other.id))
        if not any(a == unit.id for a, _ in approaches):
            raise ValueError(f"{unit.id} cannot approach the other side")
        far = 0 if unit.controller == "player" else game.grid.height-h
        if not any(y == far for _, y in paths):
            raise ValueError(f"No {w} by {h} passage across the map for {unit.id}")
        if origin == start and unit.controller == "player":
            path = paths[target][0]
            cost = path.cost
            route = [start] + [p for p in path.path if p != start]
            if set(route) & blocked:
                raise ValueError("Route enters a solid object")
    if route is None:
        raise ValueError(f"No hero at {start}")
    units = game.units.values()
    lines = [(a, b) for a in foes for b in heroes]
    both = lines + [(b, a) for a, b in lines]
    return (route, cost, [cover_between(a, b, units) for a, b in both],
            [would_have_los(a, b, units) for a, b in both], approaches)


def regional_comparison(site):
    tests = str(Path(__file__).resolve().parents[3] / "engine-backend/tests")
    if tests not in sys.path:
        sys.path.append(tests)
    from regional_fix_helpers import enter, start_scenery_battle

    arc, eid, level, start, target = SITES[site]
    with TemporaryDirectory() as root:
        session = enter(Path(root), arc, level=level)
        view = start_scenery_battle(session, arc, eid)
        state = view.combat
        banner = view.regional_arcs.active_combat
        if not state or not banner or (banner.arc, banner.encounter_id) != (arc, eid):
            raise ValueError(f"Wrong battle for {eid}")
        if ((state.width, state.height) != (14, 12) or state.underwater or state.water_tiles
                or state.elevation_tiles or state.void_tiles or state.cover_tiles or state.support_heights_feet
                or not state.deployment_pending or len(state.deployment_tiles) != 9):
            raise ValueError(f"Review terrain or deployment for {eid}")
        if site == "scriptorium" and (banner.sunlight_active or state.bright_light_tiles or state.dim_light_tiles
                or any({"in_sunlight", "ci_thoth_sun_lens"} & set(u.conditions) for u in state.units)):
            raise ValueError("Expected the shuttered room without the solar-prism lantern")
        live = view.model_dump(mode="json")
        game = session._arc_combat.game
        obstacles = [u.id for u in state.units if u.controller == "scenery"]
        if not obstacles or not all(key.startswith(site + "-") for key in obstacles):
            raise ValueError(f"Unexpected obstacles in {site}")
        taken = {(t.x, t.y) for t in state.deployment_tiles}
        for u in state.units:
            if u.controller != "scenery":
                taken.update(u.occupied_cells())
        for key in obstacles:
            cells = set(game.units[key].occupied_cells())
            if cells & taken or not all(game.grid.in_bounds(*c) for c in cells):
                raise ValueError(f"Bad footprint for {key}")
            taken.update(cells)

        detour, new_cost, new, lines, reachable = measure_opening(game, site, start, target)
        # Keep the real campaign projection intact. Remove only the new scenery
        # from this disposable game for the open-floor comparison.
        for key in obstacles:
            del game.units[key]
        previous = project(session).combat
        direct, old_cost, old, sight, approaches = measure_opening(game, site, start, target)
        if (any(getattr(state, field) != getattr(previous, field) for field in (
                "deployment_tiles", "deployment_targets", "deployment_pending", "visible_tiles",
                "bright_light_tiles", "dim_light_tiles", "combat_actions", "scenery_placements"))
                or [u for u in state.units if u.id not in obstacles] != previous.units
                or game.tactical_interactions or game.interaction_loot):
            raise ValueError(f"Opening changed outside the scenery in {site}")
        if approaches != reachable:
            raise ValueError(f"Changed approaches in {site}: {approaches ^ reachable}")
        if sight != lines or new_cost <= old_cost:
            raise ValueError(f"Review sight lines and sample route for {site}: {direct} -> {detour}")
        n = len(old)//2
        changes = [a != b for a, b in zip(old, new, strict=True)]
        print(f"{site}: {sum(changes[:n])}/{n} enemy and {sum(changes[n:])}/{n} hero lines change cover, "
              f"{sum(lines)}/{len(lines)} clear. {old_cost:.2f} -> {new_cost:.2f} squares. "
              f"{direct} -> {detour}", flush=True)
        return dict(campaign=live, open_floor=previous.model_dump(mode="json"), site=site,
                    obstacles=obstacles, routes=[direct, detour], costs=[old_cost, new_cost],
                    changed=sum(changes[:n]), returning=sum(changes[n:]), pairs=n)
