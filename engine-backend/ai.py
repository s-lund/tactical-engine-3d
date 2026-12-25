from __future__ import annotations

from collections.abc import Iterable

from combat import can_ranged_from, chebyshev_distance
from grid import Grid
from models import Unit
from pathfinding import (
    MELEE_RANGE_STEPS,
    PathResult,
    cheapest_path,
    dijkstra_reachable,
    in_step_range,
)


def is_adjacent(
    grid: Grid,
    a: tuple[int, int],
    b: tuple[int, int],
    blocked: set[tuple[int, int]] | None = None,
) -> bool:
    """Melee adjacency: one hop on the walkability graph, not a Chebyshev ring."""
    return in_step_range(grid, a, b, MELEE_RANGE_STEPS, blocked)


def nearest_unit(hunter: Unit, candidates: list[Unit]) -> Unit | None:
    """Pick the closest candidate by orthogonal+diagonal Chebyshev-ish grid distance."""
    if not candidates:
        return None

    def dist(unit: Unit) -> tuple[int, int, str]:
        dx = abs(unit.position.x - hunter.position.x)
        dy = abs(unit.position.y - hunter.position.y)
        return (dx + dy, max(dx, dy), unit.id)

    return min(candidates, key=dist)


def _walk_toward(
    grid: Grid,
    start: tuple[int, int],
    goals: set[tuple[int, int]],
    blocked: set[tuple[int, int]],
    budget: float,
    *,
    difficult: set[tuple[int, int]] | None = None,
    no_stand: set[tuple[int, int]] | None = None,
) -> PathResult | None:
    """Walk toward any goal, ending on a standable tile within budget.

    Creature tiles (`no_stand`) may be passed through but must not be the last
    tile. If a goal is reachable this turn, take the cheapest such goal even
    when that means going around an ally instead of stopping behind them.
    """
    if not goals or budget <= 0:
        return None
    reached = dijkstra_reachable(
        grid,
        start,
        budget,
        blocked,
        no_stand=no_stand,
        difficult=difficult,
    )
    reachable_goals = [
        (tile, result)
        for tile, result in reached.items()
        if tile in goals and tile != start
    ]
    if reachable_goals:
        _tile, best = min(reachable_goals, key=lambda item: (item[1].cost, item[0]))
        return best

    full_path = cheapest_path(
        grid, start, goals, blocked, difficult=difficult
    )
    if full_path is None or len(full_path.path) < 2:
        return None
    for tile in reversed(full_path.path):
        if tile == start:
            return None
        walked = reached.get(tile)
        if walked is not None:
            return walked
    return None


def chase_unit(
    grid: Grid,
    hunter: Unit,
    prey: Unit,
    blocked: set[tuple[int, int]],
    movement_budget: float | None = None,
    *,
    difficult: set[tuple[int, int]] | None = None,
    no_stand: set[tuple[int, int]] | None = None,
) -> PathResult | None:
    """
    Plan hunter movement toward prey using remaining movement.
    Stops adjacent to prey (never ends stacked). No-ops if already adjacent.
    Does not mutate hunter; returns the walked path (including start) when a move exists.
    `movement_budget` caps spend. Defaults to remaining Speed squares.
    `blocked` is impassable scenery. `no_stand` is creature spaces that may be
    passed through but cannot be a destination.
    """
    start = (hunter.position.x, hunter.position.y)
    prey_pos = (prey.position.x, prey.position.y)
    budget = (
        hunter.movement_remaining if movement_budget is None else movement_budget
    )
    melee_block = set(blocked) | set(no_stand or ())
    fw = max(1, int(getattr(hunter, "footprint_w", 1) or 1))
    fh = max(1, int(getattr(hunter, "footprint_h", 1) or 1))
    reach_steps = max(MELEE_RANGE_STEPS, (getattr(hunter, "range_feet", 5) or 5) // 5)

    if fw > 1 or fh > 1 or reach_steps > MELEE_RANGE_STEPS:
        prey_cells = set(prey.occupied_cells()) if hasattr(prey, "occupied_cells") else {prey_pos}
        own_cells = set(hunter.occupied_cells()) if hasattr(hunter, "occupied_cells") else {start}
        clean_block = melee_block - own_cells
        # Already within reach of prey from current footprint
        if any(
            in_step_range(grid, a, b, reach_steps, clean_block)
            for a in own_cells
            for b in prey_cells
        ):
            return None
        goals: set[tuple[int, int]] = set()
        for gx in range(grid.width - fw + 1):
            for gy in range(grid.height - fh + 1):
                cells = {(gx + ox, gy + oy) for ox in range(fw) for oy in range(fh)}
                if any(not grid.is_walkable(cx, cy, blocked) or (cx, cy) in clean_block for cx, cy in cells):
                    continue
                if any(
                    in_step_range(grid, a, b, reach_steps, clean_block)
                    for a in cells
                    for b in prey_cells
                ):
                    goals.add((gx, gy))
        if not goals:
            return None
        return _walk_toward(
            grid,
            start,
            goals,
            blocked,
            budget,
            difficult=difficult,
            no_stand=no_stand,
        )

    if is_adjacent(grid, start, prey_pos, melee_block):
        return None

    goals = {
        tile
        for tile in grid.adjacent_coords(prey_pos[0], prey_pos[1])
        if grid.is_walkable(tile[0], tile[1], blocked)
        and tile not in (no_stand or ())
        and is_adjacent(grid, tile, prey_pos, melee_block)
    }
    if not goals:
        return None
    return _walk_toward(
        grid,
        start,
        goals,
        blocked,
        budget,
        difficult=difficult,
        no_stand=no_stand,
    )


def chase_to_shot(
    grid: Grid,
    hunter: Unit,
    prey: Unit,
    blocked: set[tuple[int, int]],
    units: Iterable[Unit],
    movement_budget: float | None = None,
    *,
    difficult: set[tuple[int, int]] | None = None,
    no_stand: set[tuple[int, int]] | None = None,
) -> PathResult | None:
    """
    Walk toward a tile from which hunter can shoot prey (range + LOS).
    No-ops if already in shot range. Does not mutate hunter.
    """
    start = (hunter.position.x, hunter.position.y)
    prey_pos = (prey.position.x, prey.position.y)
    budget = (
        hunter.movement_remaining if movement_budget is None else movement_budget
    )
    unit_list = list(units)
    if can_ranged_from(
        start, prey_pos, hunter.id, prey.id, unit_list, hunter.range_feet
    ):
        return None

    px, py = prey_pos
    reach = max(1, hunter.range_feet // 5)
    occupied_end = set(no_stand or ())
    goals: set[tuple[int, int]] = set()
    for x in range(max(0, px - reach), min(grid.width, px + reach + 1)):
        for y in range(max(0, py - reach), min(grid.height, py + reach + 1)):
            tile = (x, y)
            if tile == start:
                continue
            if chebyshev_distance(tile, prey_pos) < 1:
                continue
            if not grid.is_walkable(x, y, blocked):
                continue
            if tile in occupied_end:
                continue
            if can_ranged_from(
                tile, prey_pos, hunter.id, prey.id, unit_list, hunter.range_feet
            ):
                goals.add(tile)
    if not goals:
        return None
    return _walk_toward(
        grid,
        start,
        goals,
        blocked,
        budget,
        difficult=difficult,
        no_stand=no_stand,
    )
