"""Deployment comparisons for the placement viewer only. No campaign registration."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from ai_tactical import hazard_aware_reachable
from campaign_player import project
from los import cover_between
from models import Unit, Vec3
from srd.hide import would_have_los

# Region, encounter, slice, party level, sample trip (both endpoints are fixed).
SITES = {
    "rednut": ("greywoods_shire", "encounter.bmgw.0302_rednut_snakes", 2, 7, (7, 9), (7, 5)),
    "thornbrush": ("castle_intrigue", "encounter.bmci.thornbrush_boars", 1, 6, (7, 9), (7, 5)),
    "scriptorium": ("castle_intrigue", "encounter.bmci.deep_vault_scriptorium", 2, 9, (6, 9), (6, 3)),
}

# Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Use the same authored
# objects as Smoking Bay. A bramble clump has one footprint even when rotated.
# Model, label, NW tile, width, depth, facing. No decorative banks in the grid.
BLOCKS = {
    "rednut": [
        ("flood_log", "Stranded trunk", 6, 6, 3, 1, "S"),
        ("rednut_tree", "Rooted Rednut", 0, 8, 2, 2, "S"),
    ],
    "thornbrush": [
        ("blackthorn", "Trail fork", 6, 6, 2, 1, "S"),
        ("blackthorn", "West spur", 3, 5, 1, 2, "E"),
        ("blackthorn", "West thicket", 1, 6, 2, 1, "N"),
        ("blackthorn", "East spur", 10, 5, 2, 1, "S"),
        ("blackthorn", "East thicket", 10, 6, 1, 2, "W"),
        ("blackthorn", "North thicket", 4, 1, 1, 2, "E"),
    ],
    "scriptorium": [
        ("scriptorium_table", "Writing table", 5, 6, 3, 1, "S"),
    ],
}


def _measure(game, site, start, target):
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
        if site == "rednut" and w == 3:
            flanks = {(3, 6), (9, 6)}
        elif site == "thornbrush" and w == 2:
            flanks = {(4, 5), (8, 5)}
        elif site == "scriptorium":
            flanks = {(4, 6), (8, 6)}
        else:
            flanks = set()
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


def proposal_opening(site):
    tests = str(Path(__file__).resolve().parents[3] / "engine-backend/tests")
    if tests not in sys.path:
        sys.path.append(tests)
    from regional_fix_helpers import encounter_specs, enter, warp
    from test_regional_downed_recovery import _send_arc

    arc, eid, part, level, start, target = SITES[site]
    with TemporaryDirectory() as root:
        session = enter(Path(root), arc, level=level)
        warp(session, arc, part=f"slice{part}", location_id=encounter_specs(arc)[eid]["location"],
             **({"slice2_unlocked": True, "slice_id": "slice2"} if part == 2 else {}))
        if site == "scriptorium":
            _send_arc(session, arc, "survey_blood_scriptorium")
        view = _send_arc(session, arc, "start_tactical_combat", {"encounter_id": eid})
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
        if game.tactical_interactions or game.interaction_loot or any(u.controller == "scenery" for u in state.units):
            raise ValueError(f"Recheck existing objects and interactions in {eid}")
        direct, old_cost, old, sight, approaches = _measure(game, site, start, target)
        taken = {(t.x, t.y) for t in state.deployment_tiles}
        for u in game.units.values():
            taken.update(u.occupied_cells())
        models = {}
        for model, name, x, y, w, h, facing in BLOCKS[site]:
            key = f"{site}-{name.lower().replace(' ', '-')}"
            unit = Unit(id=key, name=name, kind="authored_object", controller="scenery",
                        position=Vec3(x=x, y=y, z=0), footprint_w=w, footprint_h=h,
                        facing=facing, cover_degree="half")
            cells = set(unit.occupied_cells())
            if key in game.units or cells & taken or not all(game.grid.in_bounds(*c) for c in cells):
                raise ValueError(f"Bad footprint for {key}")
            taken.update(cells)
            models[key] = model
            game.units[key] = unit

        proposal = project(session)
        after = proposal.combat
        if (any(getattr(state, field) != getattr(after, field) for field in (
                "deployment_tiles", "deployment_targets", "deployment_pending", "visible_tiles",
                "bright_light_tiles", "dim_light_tiles", "combat_actions", "scenery_placements"))
                or [u for u in after.units if u.id not in models] != state.units
                or {u.id for u in after.units if u.controller == "scenery"} != set(models)
                or game.tactical_interactions or game.interaction_loot):
            raise ValueError(f"Opening changed outside proposed objects in {site}")
        detour, new_cost, new, lines, reachable = _measure(game, site, start, target)
        if approaches != reachable:
            raise ValueError(f"Changed approaches in {site}: {approaches ^ reachable}")
        if sight != lines or new_cost <= old_cost:
            raise ValueError(f"Review sight lines and sample route for {site}: {direct} -> {detour}")
        n = len(old)//2
        changes = [a != b for a, b in zip(old, new, strict=True)]
        print(f"{site}: {sum(changes[:n])}/{n} enemy and {sum(changes[n:])}/{n} hero lines change cover, "
              f"{sum(lines)}/{len(lines)} clear. {old_cost:.2f} -> {new_cost:.2f} squares. "
              f"{direct} -> {detour}", flush=True)
        return dict(campaign=live, proposal=proposal.combat.model_dump(mode="json"), site=site,
                    models=models, routes=[direct, detour], costs=[old_cost, new_cost],
                    changed=sum(changes[:n]), pairs=n)
