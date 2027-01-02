"""Shared combat movement planning, quiet movement, and flight policies (R6 C3b).

Separates movement reachability, path/cost evaluation, opportunity-attack and
web segmentation, support-top egress planning, quiet movement prefix planning,
and measured flight prefix/event planning from session mutation.

Zero top-level runtime imports from `game` or `game_*` mixins to avoid circular
imports.
"""
from __future__ import annotations

from dataclasses import replace
from functools import cache
import math
from typing import Callable

from ai import chase_to_shot, chase_unit
from combat import chebyshev_distance, facing_toward, is_ranged
from grid import NEIGHBOR_STEPS
from models import MoveInfoView, Unit, Vec2
from pathfinding import PathResult, dijkstra_reachable
from srd.c5_species import halfling_can_pass_through
from srd.feature_rules import incapacitated
from srd.focused_spells import aquatic
from srd.grapple import drag_surcharge, held_by
from srd.mastery import effective_speed
from srd.monsters_v5 import incorporeal
from srd.opportunity import above_reach, can_make_opportunity, split_path_at_opportunity
from srd.sheets import squares_from_speed
from srd.status import charmed_by
from srd.wave_d import (
    has_climb_speed,
    is_levitated,
    levitate_adjacent_to_anchor,
    levitate_anchor_cells,
)

_EPS = 1e-9
_UNIT_SIZES = ("tiny", "small", "medium", "large", "huge", "gargantuan")


def format_squares(value: float) -> str:
    """Format square distances without trailing `.0` for integer values."""
    if float(value).is_integer():
        return str(int(value))
    return f"{value:g}"


def build_move_info(selected: Unit | None, *, maximum: float | None = None) -> MoveInfoView | None:
    """Project `MoveInfoView` from the currently selected player unit."""
    if selected is None or selected.controller != "player":
        return None
    remaining = selected.movement_remaining
    if remaining <= _EPS:
        label = "No Speed left this turn."
    else:
        n = format_squares(remaining)
        noun = "square" if n == "1" else "squares"
        label = (
            f"{n} {noun} left. Choose a destination height and a highlighted tile."
            if selected.movement_mode == "flight"
            else f"{n} {noun} left. Click a highlighted tile to walk."
        )
    return MoveInfoView(
        remaining=remaining,
        maximum=selected.movement_max if maximum is None else maximum,
        label=label,
    )


def occupied_cells(session, *, except_unit_id: str | None = None) -> set[tuple[int, int]]:
    """Return blocked botanical cells plus cells occupied by all other units."""
    blocked: set[tuple[int, int]] = set()
    if session.botanical_context is not None:
        blocked.update((cell.x, cell.y) for cell in session.botanical_context.geometry.blocked_cells)
    for unit in session.units.values():
        if (except_unit_id is not None and unit.id == except_unit_id) or unit.summon_kind == "arcane_hand":
            continue
        blocked.update(unit.occupied_cells())
    return blocked


def movement_grid_for_unit(session, unit: Unit, *, levitating: bool = False):
    """Build a grid view configured with `unit`'s swim/climb speeds and movement surcharge."""
    return replace(
        session.grid,
        swim_speed=aquatic(unit) or "wind_walk" in unit.conditions,
        climb_speed=has_climb_speed(unit) or "wind_walk" in unit.conditions,
        movement_surcharge=(
            int("prone" in unit.conditions)
            + int(levitating)
            + drag_surcharge(unit, session.units.values())
        ),
    )


def compute_move_layers(
    session, unit: Unit
) -> tuple[set[tuple[int, int]], set[tuple[int, int]], set[tuple[int, int]]]:
    """Split occupancy for Playing on a Grid movement.

    Returns (blocked scenery, no-stand creature cells, difficult tiles).
    Ally spaces cost 1 and may be passed; enemy spaces are Difficult Terrain
    (cost 2). Neither may be a move destination.
    """
    blocked: set[tuple[int, int]] = set()
    if session.botanical_context is not None:
        blocked.update((cell.x, cell.y) for cell in session.botanical_context.geometry.blocked_cells)
    no_stand: set[tuple[int, int]] = set()
    # Only the authored Specter currently consumes hovering over a shaft.
    if unit.kind != "specter":
        blocked.update(session.void_tiles)
    from game_spells_l4_l6.control_water import parted_water_cells

    difficult: set[tuple[int, int]] = set(session.difficult_terrain) - parted_water_cells(session)
    # SRD 5.2 Earth Elemental Earth Glide (p. 279): moves through unworked earth/stone freely.
    ww_traits = (getattr(unit, "spell_modifiers", None) or {}).get("western_wilds_traits")
    if isinstance(ww_traits, dict) and ww_traits.get("earth_glide"):
        difficult = set()
    # Shelleater Bog-Wader Stakes: the arena's own bog and snares do not slow the wearer.
    from srd.regional_preps import BOG_WADERS
    if BOG_WADERS in unit.conditions:
        difficult = set()
    # Ring of Free Action (SRD 5.2.1 p. 238): Difficult Terrain doesn't cost extra movement.
    from srd.magic_items import unit_magic_meta
    if unit_magic_meta(unit).get("ignore_difficult_terrain"):
        difficult = set()
    from game_botanical_scene_elapsed import local_source_areas

    for _, area in local_source_areas(session):
        cells = {(tile.x, tile.y) for tile in area.tiles}
        if area.ability_id in {"wall_of_stone", "wall_of_force"}:
            blocked.update(cells)
        if area.ability_id == "wall_of_ice":
            from srd.spells_l4_l6.wall_of_ice import solid
            blocked.update(solid(area))
        if area.ability_id in {
            "entangle",
            "web",
            "spike_growth",
            "grease",
            "sleet_storm",
            "ice_storm",
            "black_tentacles",
            "insect_plague",
            "blade_barrier",
            "wall_of_thorns",
        }:
            difficult.update(cells)
        if area.ability_id == "flaming_sphere":
            no_stand.update(cells)
    from game_spells_l4_l6 import (
        collect_blocked_movement as _collect_l4_l6_blocked,
        collect_difficult_terrain as _collect_l4_l6_difficult,
    )
    from game_spells_l7_l9 import (
        collect_blocked_movement as _collect_l7_l9_blocked,
        collect_difficult_terrain as _collect_l7_l9_difficult,
    )

    difficult.update(_collect_l4_l6_difficult(session, unit))
    blocked.update(_collect_l4_l6_blocked(session, unit))
    difficult.update(_collect_l7_l9_difficult(session, unit))
    blocked.update(_collect_l7_l9_blocked(session, unit))
    ghost = incorporeal(unit)
    for other in session.units.values():
        if other.id == unit.id or other.summon_kind == "arcane_hand":
            continue
        cells = other.occupied_cells()
        if other.controller == "scenery":
            blocked.update(cells)
            continue
        no_stand.update(cells)
        if "wind_walk" in unit.conditions and abs(
            unit.flight_altitude_feet - other.flight_altitude_feet
        ) >= 10:
            continue  # Flying clear over (or under) the other creature.
        if ghost:
            # Monsters -> Specter, Incorporeal Movement: other creatures are
            # Difficult Terrain and never block (district arenas have no objects).
            difficult.update(cells)
            continue
        if (
            other.controller != unit.controller
            and other.size != "tiny"
            and "incapacitated" not in other.conditions
            and other.hp > 0
            and abs(_UNIT_SIZES.index(other.size) - _UNIT_SIZES.index(unit.size)) < 2
            and not halfling_can_pass_through(unit, other)
        ):
            blocked.update(cells)
        if other.controller != unit.controller and other.size != "tiny":
            difficult.update(cells)
    # Wind Walk p. 174: a hovering cloud flies over terrain on the ground.
    if {"freedom_of_movement", "wind_walk"}.intersection(unit.conditions):
        difficult.clear()
    return blocked, no_stand, difficult


def filter_fear_reachable(
    session, unit: Unit, paths: dict[tuple[int, int], PathResult]
) -> dict[tuple[int, int], PathResult]:
    """Keep only routes whose entire prefix obeys Frightened retreat rules."""
    from game_c5_fear import fear_approach_prefix, frightened_sources

    if not frightened_sources(session, unit):
        return paths
    return {
        cell: result
        for cell, result in paths.items()
        if fear_approach_prefix(session, unit, result.path) == len(result.path) - 1
    }


def recompute_reachable(session, unit: Unit) -> None:
    """Compute and store reachable ground routes on `session._reachable`."""
    if (
        set(unit.conditions)
        & {"restrained", "grappled", "paralyzed", "unconscious", "stunned", "petrified"}
        or unit.hp <= 0
    ):
        session._reachable = {}
        return
    if unit.movement_mode == "flight":
        session._reachable = {}
        session._project_measured_remaining(unit)
        return
    if session.botanical_context is not None:
        paths = session._botanical_paths(unit, unit.movement_remaining)
        session._reachable = filter_fear_reachable(session, unit, paths)
        return
    levitating = is_levitated(unit)
    if levitating and not levitate_adjacent_to_anchor(unit, session.units.values()):
        session._reachable = {}
        return
    start = (unit.position.x, unit.position.y)
    blocked, no_stand, difficult = session._move_layers(unit)
    if levitating:
        anchors = levitate_anchor_cells(
            unit, width=session.grid.width, height=session.grid.height, units=session.units.values()
        )
        anchors.add(start)
        blocked = set(blocked) | {
            (x, y)
            for x in range(session.grid.width)
            for y in range(session.grid.height)
            if (x, y) not in anchors
        }
    held = held_by(unit, session.units.values()) if unit.dragging else []
    reachable = dijkstra_reachable(
        movement_grid_for_unit(session, unit, levitating=levitating),
        start,
        unit.movement_remaining,
        blocked,
        no_stand=no_stand,
        difficult=difficult,
    )
    if held:
        # Preserve each held footprint's offset; no squeezing or teleporting
        # through obstacles. The backend owns the complete companion paths.
        moving = {unit.id, *(u.id for u in held)}
        occupied = {
            cell
            for u in session.units.values()
            if u.id not in moving and u.summon_kind != "arcane_hand"
            for cell in u.occupied_cells()
        }

        def fits(path):
            for target in held:
                dx, dy = target.position.x - start[0], target.position.y - start[1]
                for x, y in path[1:]:
                    if not all(
                        session.grid.is_walkable(x + dx + ox, y + dy + oy, occupied)
                        for ox in range(target.footprint_w)
                        for oy in range(target.footprint_h)
                    ):
                        return False
            return True

        reachable = {cell: result for cell, result in reachable.items() if fits(result.path)}
    session._reachable = filter_fear_reachable(session, unit, reachable)


def compute_walk_cost(
    session, unit: Unit, walked: list[tuple[int, int]], *, forced: bool = False
) -> float:
    """Compute movement cost for `walked` across botanical or grid terrain."""
    if session.botanical_context is not None:
        return 0 if forced else session._walk_path_cost(unit, walked)
    _, _, difficult = session._move_layers(unit)
    move_grid = movement_grid_for_unit(session, unit)
    cost = sum(move_grid.hop_cost(a, b, difficult=difficult) for a, b in zip(walked, walked[1:]))
    cost += sum(session._wave_b_gust_extra_cost(a, b) for a, b in zip(walked, walked[1:]))
    cost += sum(session._c5_l4_l6_thorns_extra_cost(unit, a, b) for a, b in zip(walked, walked[1:]))
    return cost


def has_newly_spotted_enemy(
    units: dict[str, Unit],
    initial_seen: frozenset[str] | set[str],
    current_seen: frozenset[str] | set[str],
) -> bool:
    """True when `current_seen` contains a living AI unit absent from `initial_seen`."""
    return any(
        key not in initial_seen
        and (unit := units.get(key)) is not None
        and unit.controller == "ai"
        and not unit.dead
        for key in current_seen
    )


def enters_web_at_step(
    game,
    actor: Unit,
    before_cells,
    before_height_feet: int | None,
    after_cells,
    after_height_feet: int | None,
    *,
    web_areas=None,
) -> bool:
    """True if moving from `before_cells`/`before_height_feet` to `after` enters a Web layer."""
    areas = game._web_areas() if web_areas is None else web_areas
    return any(
        not game._web_contact(actor, area, before_cells, height_feet=before_height_feet)
        and game._web_contact(actor, area, after_cells, height_feet=after_height_feet)
        for _, area in areas
    )


def split_events_on_web_entry(
    events,
    *,
    is_move_event: Callable[[object], bool],
    edge_count: Callable[[object], int],
    step_enters_web: Callable[[object, int], bool],
    slice_move_event: Callable[[object, int, int], object],
) -> list:
    """Split move playback events at any step entering a Web zone."""
    result = []
    for event in events:
        if not is_move_event(event):
            result.append(event)
            continue
        last = 0
        count = edge_count(event)
        for index in range(1, count + 1):
            if step_enters_web(event, index):
                result.append(slice_move_event(event, last, index))
                last = index
        if last < count:
            result.append(slice_move_event(event, last, count))
    return result


def leaving_reach_opportunity_observers(
    game,
    mover: Unit,
    before_body,
    after_body,
    bodies,
    roster,
    *,
    distance_fn: Callable[[object, object], int | float],
    visible_fn: Callable[[object, Unit, Unit, dict], bool],
    allow_flyby: bool = True,
) -> list[Unit]:
    """Return sorted observers provoked when `mover` leaves their reach on `before -> after`."""
    if "disengage" in mover.conditions or (allow_flyby and mover.kind == "familiar_owl"):
        return []
    frame = dict(bodies, **{mover.id: before_body})
    observers = [
        unit
        for unit in roster
        if unit.id in bodies
        and unit.controller != mover.controller
        and unit.id != mover.id
        and can_make_opportunity(unit)
        and not above_reach(unit, mover)
        and not charmed_by(unit, mover)
        and distance_fn(bodies[unit.id], before_body) <= unit.range_feet < distance_fn(bodies[unit.id], after_body)
        and visible_fn(game, unit, mover, frame)
    ]
    return sorted(observers, key=lambda unit: unit.id)


def walk_events_with_oa(
    session,
    unit: Unit,
    path: list[tuple[int, int]],
    facings: list[str],
    *,
    cancellable: bool,
):
    """Segment a ground walk into move and opportunity-attack playback events."""
    from game_playback import PendingCombat, PendingMove

    carried = {u.id for u in held_by(unit, session.units.values())} if unit.dragging else set()
    observers = [u for u in session.units.values() if u.id not in carried]
    hits = (
        session._botanical_opportunity_hits(unit, path, observers)
        if session.botanical_context is not None
        else split_path_at_opportunity(unit, path, observers)
    )
    if not hits:
        return session._split_web_moves(
            [
                PendingMove(
                    unit_id=unit.id,
                    path=list(path),
                    facings=list(facings),
                    cancellable=cancellable,
                )
            ],
            unit,
        )
    events = []
    last = 0
    for idx, hit_observers in hits:
        segment = path[last : idx + 1]
        if len(segment) >= 2:
            events.append(
                PendingMove(
                    unit_id=unit.id,
                    path=segment,
                    facings=facings[last:idx],
                    cancellable=False,
                )
            )
        for observer in hit_observers:
            events.append(
                PendingCombat(
                    attacker_id=observer.id,
                    defender_id=unit.id,
                    opportunity=True,
                )
            )
        last = idx
    rest = path[last:]
    if len(rest) >= 2:
        events.append(
            PendingMove(
                unit_id=unit.id,
                path=rest,
                facings=facings[last:],
                cancellable=False,
            )
        )
    return session._split_web_moves(events, unit)


def commit_queued_player_move(
    session, unit: Unit, path: list[tuple[int, int]], facings: list[str]
):
    """Clear reachability preview, queue player walk with OA/discovery, and project state."""
    session.show_deployment_zone = False
    session._reachable = {}
    session._queue_walk_with_oa(unit, path, facings, cancellable=True)
    return session.to_state()


def plan_player_move(session, unit_id: str, target: Vec2):
    """Validate and queue a player ground move from `session._reachable`."""
    session._require_player_turn()
    session._require_no_pending()
    unit = session.units.get(unit_id)
    if unit is None:
        raise ValueError(f"Unknown unit: {unit_id}")
    if unit.controller != "player":
        raise ValueError("That unit is AI-controlled")
    if session.selected_unit_id != unit_id:
        raise ValueError("Unit must be selected before moving")
    if set(unit.conditions) & {"restrained", "grappled", "paralyzed", "unconscious", "stunned", "petrified"}:
        raise ValueError("Restrained: Speed is 0 until you escape")

    dest = (target.x, target.y)
    if dest == (unit.position.x, unit.position.y):
        raise ValueError("Already at destination")
    if dest in session._occupied(except_unit_id=unit.id):
        raise ValueError("Destination is occupied")

    path_result = session._reachable.get(dest)
    if path_result is None or len(path_result.path) < 2:
        raise ValueError("Destination is not reachable")
    from game_c5_fear import fear_approach_prefix

    if fear_approach_prefix(session, unit, path_result.path) < len(path_result.path) - 1:
        raise ValueError("Frightened creatures cannot move closer to their fear source.")

    return commit_queued_player_move(session, unit, path_result.path, path_result.facings)


def resolve_cancel_move_stop(session, stop: Vec2) -> tuple[Unit, object, int]:
    """Validate an active cancellable ground move and locate `stop` along its path."""
    from game_c5_flight import PendingFlightMove
    from game_playback import PendingMove

    pending = session._pending
    if isinstance(pending, PendingFlightMove):
        raise ValueError("Choose a measured height when stopping flight.")
    if pending is None or not isinstance(pending, PendingMove):
        raise ValueError("No move to cancel")
    if not pending.cancellable:
        raise ValueError("This move cannot be cancelled")
    unit = session.units.get(pending.unit_id)
    if unit is None:
        raise ValueError(f"Unknown unit: {pending.unit_id}")
    if session.botanical_context is not None:
        session._validate_queued_walk(pending, unit)
    stop_xy = (stop.x, stop.y)
    try:
        stop_index = pending.path.index(stop_xy)
    except ValueError as exc:
        raise ValueError("Stop is not on the path") from exc
    return unit, pending, stop_index


def plan_frightened_ai_route(session, hunter: Unit, source: Unit) -> PathResult | None:
    """Choose the farthest legal retreat route for a Frightened AI creature."""
    start = (hunter.position.x, hunter.position.y)
    blocked, no_stand, difficult = session._move_layers(hunter)
    reachable = (
        session._botanical_paths(hunter, hunter.movement_remaining)
        if session.botanical_context is not None
        else dijkstra_reachable(
            session.grid,
            start,
            hunter.movement_remaining,
            blocked,
            no_stand=no_stand,
            difficult=difficult,
        )
    )
    origin = (source.position.x, source.position.y)
    best = None
    best_d = chebyshev_distance(start, origin)
    for dest, result in reachable.items():
        dist = chebyshev_distance(dest, origin)
        if dist > best_d:
            best_d = dist
            best = result
    return best


def plan_ai_chase_route(
    session,
    hunter: Unit,
    prey: Unit,
    *,
    blocked,
    no_stand,
    difficult,
    ranged: bool,
) -> PathResult | None:
    """Plan an AI unit's movement route toward `prey` (botanical, ranged, or melee)."""
    if session.botanical_context is not None:
        walked = session._botanical_chase(hunter, prey)
    elif ranged:
        walked = chase_to_shot(
            session.grid,
            hunter,
            prey,
            blocked,
            session.units.values(),
            difficult=difficult,
            no_stand=no_stand,
        )
    else:
        walked = chase_unit(
            session.grid,
            hunter,
            prey,
            blocked,
            difficult=difficult,
            no_stand=no_stand,
        )
    if walked is None:
        return None
    dest = walked.path[-1]
    if dest in session._occupied(except_unit_id=hunter.id):
        return None
    return walked


def plan_dissonant_whispers_flee_route(session, target: Unit, caster: Unit) -> PathResult | None:
    """Plan a Reaction flee path away from `caster`, avoiding Web hazards when possible."""
    caster_pos = (caster.position.x, caster.position.y)
    start = (target.position.x, target.position.y)
    blocked, no_stand, difficult = session._move_layers(target)
    web_cells = {(t.x, t.y) for _, area in session._web_areas() for t in area.tiles}
    budget = squares_from_speed(target.speed_feet)
    movement_grid = movement_grid_for_unit(session, target)
    paths = dijkstra_reachable(
        movement_grid,
        start,
        budget,
        blocked | (web_cells - {start}),
        no_stand=no_stand,
        difficult=difficult,
    )
    candidates = [
        (pos, path)
        for pos, path in paths.items()
        if pos != start and chebyshev_distance(pos, caster_pos) > chebyshev_distance(start, caster_pos)
    ]
    if not candidates and web_cells:
        paths = dijkstra_reachable(
            movement_grid, start, budget, blocked, no_stand=no_stand, difficult=difficult
        )
        candidates = [
            (pos, path)
            for pos, path in paths.items()
            if pos != start and chebyshev_distance(pos, caster_pos) > chebyshev_distance(start, caster_pos)
        ]
    if not candidates:
        return None
    candidates.sort(key=lambda item: (-chebyshev_distance(item[0], caster_pos), item[1].cost, item[0]))
    return candidates[0][1]


def iter_support_egress_plans(game, actor: Unit):
    """Yield every valid adjacent `SupportEgressPlan` around `actor`'s position."""
    from game_botanical_support_egress import plan_support_egress

    start = (actor.position.x, actor.position.y)
    for dx, dy, _, _ in NEIGHBOR_STEPS:
        cell = (start[0] + dx, start[1] + dy)
        try:
            yield plan_support_egress(game, actor, cell)
        except ValueError:
            continue


def support_top_paths(
    game, actor: Unit, budget: float, *, movement_kind: str = "ordinary"
) -> dict[tuple[int, int], PathResult]:
    """Compute reachable adjacent egress `PathResult`s for a support-top hero."""
    if type(budget) not in (int, float) or not math.isfinite(budget) or budget < 0:
        raise ValueError("support_actions_actual_finite_movement_budget_required")
    if movement_kind != "ordinary":
        return {}  # Native top feature/forced movement has no released consumer.
    start = (actor.position.x, actor.position.y)
    result = {start: PathResult(0.0, [start], [])}
    for plan in iter_support_egress_plans(game, actor):
        if plan.mode == "combat" and plan.cost_squares <= budget + _EPS:
            result[plan.endpoint] = PathResult(plan.cost_squares, [start, plan.endpoint], [plan.facing])
    return result


def support_top_walk_cost(game, actor: Unit, path) -> float:
    """Compute exact cost of a 1-step adjacent egress from an object top."""
    start = (actor.position.x, actor.position.y)
    if path == [start]:
        return 0.0
    if len(path) != 2 or path[0] != start:
        raise ValueError("support_actions_one_adjacent_egress_path_required")
    from game_botanical_support_egress import plan_support_egress

    return plan_support_egress(game, actor, path[1]).cost_squares


def support_top_legal_prefix(
    game,
    actor: Unit,
    path,
    budget: float,
    *,
    forced: bool = False,
    movement_kind: str = "ordinary",
) -> int:
    """Return legal prefix length (0 or 1) for a support-top egress path."""
    if forced or movement_kind != "ordinary" or len(path) != 2:
        return 0
    try:
        return int(support_top_walk_cost(game, actor, path) <= max(0, budget) + _EPS)
    except ValueError:
        return 0


def native_ground_legal_prefix(
    game, actor: Unit, frame, path, budget: float, *, forced: bool = False
) -> int:
    """Revalidate a ground path against native volume navigation and Fear."""
    from adventure.botanical_volume_navigation import volume_ground_prefix

    last = volume_ground_prefix(
        frame, path, max(0, len(path) - 1) if forced else max(0, budget)
    ).last_index
    if not forced:
        from game_c5_fear import fear_approach_prefix

        last = min(last, fear_approach_prefix(game, actor, path))
    return last


def plan_support_top_move(game, unit_id: str, target: Vec2):
    """Validate and queue a player support-top egress move."""
    actor = game.units.get(unit_id)
    game._require_player_turn()
    game._require_no_pending()
    if (
        actor is None
        or actor.controller != "player"
        or game.selected_unit_id != actor.id
        or not game._is_own_turn(actor)
    ):
        raise ValueError("support_actions_actual_selected_player_turn_required")
    result = game._reachable.get((target.x, target.y))
    if result is None or game._legal_walk_prefix(actor, result.path, actor.movement_remaining) != 1:
        raise ValueError("support_actions_choose_executable_adjacent_egress_required")
    return commit_queued_player_move(game, actor, result.path, result.facings)


def transit_interrupts_supported(
    game,
    actor: Unit,
    frame,
    path,
    *,
    opportunity_hits=None,
    enters_web=None,
    edge_fn=None,
    legal_standing_fn=None,
) -> bool:
    """Fresh Speed affordability and the bounded nonstanding stop policy.

    Playing on a Grid p13, rules/SRD_CC_v5.2.pdf and Source G1:435 require
    the full enter cost. An ordinary edge over fresh Speed is unaffordable;
    a longer ally-transit prefix also lacks a supported elapsed standing body.
    Neither case changes the retained quiet distance/round accounting.
    """
    from adventure.botanical_quiet_approach import _point
    from adventure.botanical_volume_navigation import _legal, volume_ground_edge

    if edge_fn is None:
        def edge_fn(start, end):
            return volume_ground_edge(frame, start, end)

    if legal_standing_fn is None:
        def legal_standing_fn(cell):
            return _legal(frame, cell, standing=True)

    if opportunity_hits is None:
        def opportunity_hits(start, end):
            return game._botanical_opportunity_hits(actor, [start, end], list(game.units.values()))

    if enters_web is None:
        def enters_web(before_pt, after_pt):
            before_cells = {
                (before_pt.x + dx, before_pt.y + dy)
                for dx in range(actor.footprint_w)
                for dy in range(actor.footprint_h)
            }
            after_cells = {
                (after_pt.x + dx, after_pt.y + dy)
                for dx in range(actor.footprint_w)
                for dy in range(actor.footprint_h)
            }
            return enters_web_at_step(
                game, actor, before_cells, before_pt.support_feet, after_cells, after_pt.support_feet
            )

    speed_cap = effective_speed(actor) + _EPS
    prefix = 0.0
    for start, end in zip(path, path[1:]):
        edge = edge_fn(start, end)
        if edge is None:
            return False
        prefix += edge.cost
        end_standing = legal_standing_fn(end)
        # Only a nonstanding origin needs this interruption forecast. Actual
        # Opportunity Attacks still resolve through the ordinary move consumer.
        # Ally transit cannot publish an interrupted voluntary overlap.
        if (
            not legal_standing_fn(start)
            and opportunity_hits(start, end)
            or not end_standing
            and enters_web(_point(frame, start), _point(frame, end))
        ):
            return False
        if end_standing:
            # No authored rule currently supplies a Native elapsed body while
            # voluntarily overlapping an ally. Hold only this long transit
            # prefix instead of publishing a fabricated overlap authority.
            if prefix > speed_cap:
                return False
            prefix = 0.0
    return legal_standing_fn(path[-1])


def plan_quiet_ground_prefix(game, actor: Unit, plan, index: int, speed: float):
    """Plan the shortest standing ground prefix starting at `index` along `plan`."""
    from adventure.botanical_volume_navigation import _legal, volume_ground_edge, volume_ground_frame

    frame = volume_ground_frame(game, actor)
    path = [(actor.position.x, actor.position.y)]
    facings = []
    last = index
    # The shortest first standing prefix may pass allies, never stop on them.
    for offset in range(index, len(plan.edges)):
        expected = plan.edges[offset]
        fresh = volume_ground_edge(frame, path[-1], (expected.end.x, expected.end.y))
        if (
            fresh is None
            or fresh.cost != expected.cost_squares
            or fresh.kind != expected.kind
            or fresh.link_id != expected.link_id
            or fresh.kind == "climb"
            and fresh.cost > speed + _EPS
        ):
            break
        path.append(fresh.end)
        facings.append(fresh.facing)
        if _legal(frame, fresh.end, standing=True):
            last = offset + 1
            break
    return path, facings, last, frame


def validate_quiet_ground_prefix(
    game,
    actor: Unit,
    plan,
    pending,
    speed: float,
    *,
    endpoint=None,
    transit_fn=None,
) -> bool:
    """Validate a queued quiet-ground prefix against live volume, speed, transit, and Fear."""
    from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_prefix
    from game_c5_fear import fear_approach_prefix

    if transit_fn is None:
        transit_fn = transit_interrupts_supported
    stop = pending.path[-1] if endpoint is None else endpoint
    frame = volume_ground_frame(game, actor)
    if (
        pending.last <= pending.first
        or pending.last > len(plan.edges)
        or pending.path
        != [(point.x, point.y) for point in plan.path[pending.first : pending.last + 1]]
        or pending.facings != [edge.facing for edge in plan.edges[pending.first : pending.last]]
    ):
        return False
    index = pending.path.index(stop)
    part = pending.path[: index + 1]
    if index == 0:
        return True
    checked = volume_ground_prefix(
        frame,
        part,
        sum(edge.cost_squares for edge in plan.edges[pending.first : pending.first + index]),
    )
    return (
        checked.last_index == index
        and sum(edge.cost for edge in checked.route.edges) <= speed + _EPS
        and transit_fn(game, actor, frame, part)
        and fear_approach_prefix(game, actor, part) == index
        and all(
            actual.cost == expected.cost_squares and actual.link_id == expected.link_id
            for actual, expected in zip(
                checked.route.edges, plan.edges[pending.first : pending.first + index], strict=True
            )
        )
    )


def plan_quiet_destinations(
    execution,
    *,
    destination_cls,
    ground_target_cls,
    flight_target_cls,
    web_approach_cls,
    cell_cls,
    transit_fn=None,
):
    """Build legal `QuietDestination` tuples across flight, object-egress, and ground modes."""
    if not execution.movable():
        return ()
    if transit_fn is None:
        transit_fn = transit_interrupts_supported
    flights = []
    for point, route, duration in execution.flight_destination_rows():
        flights.append(
            destination_cls(
                target=flight_target_cls(x=point.x, y=point.y, height_feet=point.height_feet),
                movement_mode=point.mode,
                cost_squares=float(route.cost),
                duration_rounds=duration,
            )
        )
    if execution.actor.movement_mode == "flight":
        return tuple(flights)

    from game_botanical_object_support import current_object_support
    from game_botanical_support_actions import _actual_frame
    from game_botanical_web_approach import adjacent_clear, approach_targets

    targets = tuple(approach_targets(execution))
    context, bodies = _actual_frame(execution.game) if targets else (None, None)

    def web_approaches(endpoint, path):
        return tuple(
            web_approach_cls(
                action=action.id,
                object_id=unit.id,
                path=tuple(cell_cls(x=x, y=y) for x, y in path),
            )
            for action, unit, hero in targets
            if adjacent_clear(execution, context, bodies, unit, hero, endpoint)
        )

    if current_object_support(execution.game, execution.actor) is not None:
        rows = []
        for plan in iter_support_egress_plans(execution.game, execution.actor):
            target = ground_target_cls(
                x=plan.endpoint[0], y=plan.endpoint[1], z=0, support_feet=plan.landing_feet
            )
            path = ((execution.actor.position.x, execution.actor.position.y), plan.endpoint)
            rows.append(
                destination_cls(
                    target=target,
                    cost_squares=plan.cost_squares,
                    duration_rounds=plan.duration_rounds,
                    web_approaches=web_approaches(target, path),
                )
            )
        return (*rows, *flights)

    from adventure.botanical_navigation import NavigationBody, _height
    from adventure.botanical_quiet_approach import _search_allowance
    from adventure.botanical_volume_navigation import (
        _legal,
        volume_ground_edge,
        volume_ground_frame,
        volume_ground_reachable,
    )
    from game_c5_fear import fear_approach_prefix

    frame = volume_ground_frame(execution.game, execution.actor)
    routes = volume_ground_reachable(frame, _search_allowance(frame))
    body = NavigationBody(
        frame.actor.id, (frame.actor.x, frame.actor.y), frame.actor.width, frame.actor.height
    )
    speed = execution.speed()
    roster = tuple(execution.game.units.values())

    @cache
    def edge_fn(start, end):
        return volume_ground_edge(frame, start, end)

    @cache
    def legal_standing_fn(cell):
        return _legal(frame, cell, standing=True)

    def _build_ground_rows(opportunity_hits):
        rows = []
        for cell, route in sorted(routes.items()):
            if (
                len(route.path) < 2
                or fear_approach_prefix(execution.game, execution.actor, route.path) != len(route.path) - 1
            ):
                continue
            if any(edge.kind == "climb" and edge.cost > speed + _EPS for edge in route.edges):
                continue
            if not transit_fn(
                execution.game,
                execution.actor,
                frame,
                route.path,
                opportunity_hits=opportunity_hits,
                edge_fn=edge_fn,
                legal_standing_fn=legal_standing_fn,
            ):
                continue
            target = ground_target_cls(
                x=cell[0], y=cell[1], z=0, support_feet=_height(frame.context, body, cell)
            )
            rows.append(
                destination_cls(
                    target=target,
                    cost_squares=float(route.cost),
                    duration_rounds=max(1, math.ceil(route.cost / speed)),
                    web_approaches=web_approaches(target, route.path),
                )
            )
        return (*rows, *flights)

    if getattr(execution.game, "_botanical_scene_owner", None) is not None:
        from game_botanical_support_actions import (
            _actual_frame_observation,
            _actual_unit,
            _ground_opportunity_observers,
            actual_ground_forecast_body,
        )

        _actual_unit(execution.game, execution.actor)
        with _actual_frame_observation(
            execution.game, "support_actions_opportunity_observation_changed"
        ) as (_, observed_bodies):
            @cache
            def opportunity_hits(start, end):
                before = actual_ground_forecast_body(execution.game, execution.actor, start)
                after = actual_ground_forecast_body(execution.game, execution.actor, end)
                return bool(
                    _ground_opportunity_observers(
                        execution.game, execution.actor, before, after, observed_bodies, roster
                    )
                )

            return _build_ground_rows(opportunity_hits)

    @cache
    def opportunity_hits(start, end):
        # Routes in this read share prefixes. The actual move rechecks every edge.
        return bool(execution.game._botanical_opportunity_hits(execution.actor, [start, end], roster))

    return _build_ground_rows(opportunity_hits)


def flight_pending_allowances(
    game,
    actor: Unit,
    pending,
    base_allowances: tuple[float, float],
) -> tuple[float, float] | None:
    """Resolve `(ground, air)` allowances for an ordinary or feature-award `PendingFlightMove`."""
    ground, air = base_allowances
    if pending.award is not None:
        award = pending.award
        if award.actor_id != actor.id:
            return None
        budget = max(0.0, min(award.allowance, game._feature_distance(actor, award.feature)) - award.spent)
        return budget, budget
    return ground, air


def validate_flight_prefix(
    frame,
    pending,
    ground: float,
    air: float,
    *,
    actor_facing: str,
    support_adapter=None,
) -> bool:
    """Validate and trim `pending.flight_route` to its legal flight prefix."""
    from adventure.botanical_flight import flight_legal_prefix

    checked = flight_legal_prefix(
        frame,
        pending.flight_route,
        air,
        ground_allowance_squares=ground,
        support_adapter=support_adapter,
    )
    if checked.route is None:
        return False
    pending.flight_route = checked.route
    pending.path = [(point.x, point.y) for point in checked.route.path]
    pending.facings = [edge.facing or actor_facing for edge in checked.route.edges]
    return True


def plan_flight_discovery_route(
    game,
    actor: Unit,
    route,
    *,
    bodies: dict,
    known: set[str],
    seen_fn,
    forecast_body_fn,
    slice_fn,
):
    """Clip a flight route at the first waypoint that discovers a living AI enemy."""
    for index, point in enumerate(route.path[1:], 1):
        forecast = dict(bodies, **{actor.id: forecast_body_fn(point)})
        if has_newly_spotted_enemy(game.units, known, seen_fn(forecast)):
            game._push_log(
                "check", actor=actor.name, text=f"{actor.name} stops after spotting an enemy."
            )
            return slice_fn(route, 0, index)
    return route


def plan_flight_events(
    game,
    actor: Unit,
    route,
    *,
    award=None,
    bodies: dict,
    slice_fn,
    pending_factory,
    combat_factory,
    forecast_body_fn,
    distance_fn,
    visible_fn,
    cells_fn,
):
    """Segment a validated flight route at OA departure triggers and Web entry boundaries."""
    events = []
    last = 0
    roster = list(game.units.values())
    web_areas = tuple(game._web_areas())

    def segment(end: int) -> None:
        nonlocal last
        if end > last:
            part = slice_fn(route, last, end)
            events.append(
                pending_factory(
                    unit_id=actor.id,
                    path=[(p.x, p.y) for p in part.path],
                    facings=[e.facing or actor.facing for e in part.edges],
                    flight_route=part,
                    movement_kind=route.movement_kind,
                    free=award is not None,
                    award=award,
                    cancellable=award is None,
                )
            )
            last = end

    for index, edge in enumerate(route.edges):
        before, after = forecast_body_fn(edge.start), forecast_body_fn(edge.end)
        if award is None:
            observers = leaving_reach_opportunity_observers(
                game,
                actor,
                before,
                after,
                bodies,
                roster,
                distance_fn=distance_fn,
                visible_fn=visible_fn,
                allow_flyby=False,
            )
            if observers:
                segment(index)
                events.extend(
                    combat_factory(attacker_id=unit.id, defender_id=actor.id, opportunity=True)
                    for unit in observers
                )
        if enters_web_at_step(
            game,
            actor,
            cells_fn(before, before.x, before.y),
            before.foot_feet,
            cells_fn(after, after.x, after.y),
            after.foot_feet,
            web_areas=web_areas,
        ):
            segment(index + 1)
    segment(len(route.edges))
    return events


def resolve_flight_cancel_waypoint(route, stop) -> int | None:
    """Return index of exact `(x, y, height_feet)` waypoint on `route.path`, or None."""
    return next(
        (
            i
            for i, point in enumerate(route.path)
            if (point.x, point.y, point.height_feet) == (stop.x, stop.y, stop.height_feet)
        ),
        None,
    )
