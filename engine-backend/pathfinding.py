from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass, field

from grid import DIFFICULT_COST, Grid, step_cost

# Melee is one hop on the same 8-dir graph as movement (not a Chebyshev circle).
MELEE_RANGE_STEPS = 1

# Tie-break among equal-cost routes: fewest turns, then stay on the start→goal
# line, then fewer diagonals, then delay leftover diagonal steps (straight then
# one diagonal). Does not change movement costs.
_TIE_EPS = 1e-9


@dataclass(frozen=True, slots=True)
class _ReachableContext:
    """Private immutable search snapshot shared by lazy PathResult entries."""

    grid: Grid
    start: tuple[int, int]
    best_cost: dict[tuple[int, int], float]
    blocked: frozenset[tuple[int, int]]
    hard: frozenset[tuple[int, int]]
    height_map: dict[tuple[int, int], int] | None
    # Answers that follow from the fields above, remembered on first use. Copies of a
    # fight share this context, so the second view of the same turn finds them here.
    edges: dict[tuple[int, int], list[tuple[tuple[int, int], str]]] = field(
        default_factory=dict, compare=False, repr=False
    )
    previews: dict[tuple[int, int], tuple[tuple[int, int], ...]] = field(
        default_factory=dict, compare=False, repr=False
    )


class _LazyPathSlot:
    __slots__ = ("_lazy",)


@dataclass(frozen=True, slots=True)
class PathResult(_LazyPathSlot):
    """Cheapest cost + straight-biased path/facings (optionally lazy-resolved).

    Remains a frozen dataclass with ``(cost, path, facings)`` fields so
    introspection (``dataclasses.is_dataclass``/``fields``/``asdict`` and
    replay fingerprinting) matches eager ``PathResult`` instances exactly.
    """

    cost: float
    path: list[tuple[int, int]]
    facings: list[str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "_lazy", None)

    @classmethod
    def _from_lazy(
        cls,
        cost: float,
        ctx: _ReachableContext,
        goal: tuple[int, int],
    ) -> PathResult:
        res = object.__new__(cls)
        object.__setattr__(res, "cost", cost)
        object.__setattr__(res, "_lazy", (ctx, goal))
        # Leave `path` and `facings` slots unset so first access invokes __getattr__.
        return res

    def _resolve(self) -> None:
        lazy = self._lazy
        if lazy is not None:
            ctx, goal = lazy
            path, facings = _preferred_route(
                ctx.grid,
                ctx.start,
                goal,
                ctx.best_cost,
                ctx.blocked,
                ctx.hard,
                height_map=ctx.height_map,
                edges=ctx.edges,
            )
            object.__setattr__(self, "path", path)
            object.__setattr__(self, "facings", facings)
            object.__setattr__(self, "_lazy", None)

    def preview_path(self) -> list[tuple[int, int]]:
        """Read-only route lookup that preserves lazy storage for presentation views."""
        lazy = self._lazy
        if lazy is None:
            return self.path
        ctx, goal = lazy
        known = ctx.previews.get(goal)
        if known is None:
            path, _ = _preferred_route(
                ctx.grid,
                ctx.start,
                goal,
                ctx.best_cost,
                ctx.blocked,
                ctx.hard,
                height_map=ctx.height_map,
                edges=ctx.edges,
            )
            known = ctx.previews[goal] = tuple(path)
        return list(known)

    def __getattr__(self, name: str) -> object:
        if name in ("path", "facings") and self._lazy is not None:
            self._resolve()
            return object.__getattribute__(self, name)
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")

    def __copy__(self) -> PathResult:
        lazy = self._lazy
        if lazy is not None:
            return PathResult._from_lazy(self.cost, lazy[0], lazy[1])
        return PathResult(self.cost, self.path, self.facings)

    def __deepcopy__(self, memo: dict[int, object]) -> PathResult:
        lazy = self._lazy
        if lazy is not None:
            # Snapshot context (and frozen Grid) is immutable; defer route resolution on copies too.
            res = PathResult._from_lazy(self.cost, lazy[0], lazy[1])
            memo[id(self)] = res
            return res
        res = PathResult(self.cost, list(self.path), list(self.facings))
        memo[id(self)] = res
        return res

    def __reduce__(self) -> tuple[object, tuple[float, list[tuple[int, int]], list[str]]]:
        return (PathResult, (self.cost, self.path, self.facings))


def _height_map(grid: Grid) -> dict[tuple[int, int], int] | None:
    if not grid.heights:
        return None
    return {(x, y): height for x, y, height in grid.heights}


def dijkstra_reachable(
    grid: Grid,
    start: tuple[int, int],
    max_cost: float,
    blocked: set[tuple[int, int]] | None = None,
    *,
    no_stand: set[tuple[int, int]] | None = None,
    difficult: set[tuple[int, int]] | None = None,
) -> dict[tuple[int, int], PathResult]:
    """Return all tiles reachable within max_cost, with cheapest path to each.

    `blocked` tiles are impassable (scenery / walls). `no_stand` tiles may be
    entered while passing through but are omitted from the result (cannot end
    a move stacked). `difficult` tiles cost 2 squares to enter.

    When several routes share the same cost, the path is the geometrically
    straight one (fewest turns / along the line toward the goal / cardinal
    bias). Costs are unchanged. Individual routes are materialized lazily on
    `.path` / `.facings` access so reachability queries do not compute unused
    secondary searches for every reachable tile.
    """
    start_x, start_y = start
    if not grid.in_bounds(start_x, start_y):
        return {}

    blocked_set = set(blocked or ())
    blocked_set.discard(start)
    skip_stand = set(no_stand or ())
    skip_stand.discard(start)
    hard_set = set(difficult or ())
    heights = _height_map(grid)

    best_cost = _best_costs(
        grid,
        start,
        blocked_set,
        hard_set,
        max_cost=max_cost,
        stop_at_goal=None,
        height_map=heights,
    )

    ctx = _ReachableContext(
        grid=grid,
        start=start,
        best_cost=best_cost,
        blocked=frozenset(blocked_set),
        hard=frozenset(hard_set),
        height_map=heights,
    )

    results: dict[tuple[int, int], PathResult] = {}
    for tile, total_cost in best_cost.items():
        if tile in skip_stand:
            continue
        if tile == start:
            results[tile] = PathResult(cost=total_cost, path=[start], facings=[])
        else:
            results[tile] = PathResult._from_lazy(total_cost, ctx, tile)
    return results


def cheapest_path(
    grid: Grid,
    start: tuple[int, int],
    goals: set[tuple[int, int]],
    blocked: set[tuple[int, int]] | None = None,
    *,
    difficult: set[tuple[int, int]] | None = None,
) -> PathResult | None:
    """Cheapest path from start to any goal tile. Goals themselves must be walkable."""
    if not goals:
        return None
    if start in goals:
        return PathResult(cost=0.0, path=[start], facings=[])

    blocked_set = set(blocked or ())
    blocked_set.discard(start)
    hard_set = set(difficult or ())
    heights = _height_map(grid)

    best_cost = _best_costs(
        grid,
        start,
        blocked_set,
        hard_set,
        max_cost=None,
        stop_at_goal=goals,
        height_map=heights,
    )
    found: tuple[int, int] | None = None
    found_cost: float | None = None
    for goal in goals:
        cost = best_cost.get(goal)
        if cost is None:
            continue
        if found_cost is None or cost < found_cost - _TIE_EPS:
            found = goal
            found_cost = cost
            continue
        if found is not None and abs(cost - found_cost) <= _TIE_EPS and goal < found:
            found = goal
    if found is None or found_cost is None:
        return None
    path, facings = _preferred_route(
        grid, start, found, best_cost, blocked_set, hard_set, height_map=heights
    )
    return PathResult(cost=found_cost, path=path, facings=facings)


def reachable_in_steps(
    grid: Grid,
    start: tuple[int, int],
    max_steps: int,
    blocked: set[tuple[int, int]] | None = None,
    *,
    allow: set[tuple[int, int]] | None = None,
) -> set[tuple[int, int]]:
    """Tiles within max_steps hops on the movement graph.

    `allow` tiles are walkable for this search even if they are in `blocked`
    (enemy-occupied attack destinations). Other blocked tiles still cut the fill.
    This is hop count, not movement-point cost — melee is one hop.
    """
    start_x, start_y = start
    if not grid.in_bounds(start_x, start_y) or max_steps < 0:
        return set()

    blocked_walk = set(blocked or ())
    blocked_walk.difference_update(allow or ())
    blocked_walk.discard(start)

    seen: set[tuple[int, int]] = {start}
    queue: deque[tuple[int, int, int]] = deque([(start_x, start_y, 0)])
    while queue:
        x, y, steps = queue.popleft()
        if steps >= max_steps:
            continue
        for nx, ny, _cost, _facing in grid.neighbors(x, y, blocked_walk):
            if (nx, ny) in seen:
                continue
            seen.add((nx, ny))
            queue.append((nx, ny, steps + 1))
    return seen


def in_step_range(
    grid: Grid,
    start: tuple[int, int],
    goal: tuple[int, int],
    max_steps: int,
    blocked: set[tuple[int, int]] | None = None,
) -> bool:
    """True if goal is reachable in max_steps hops without crossing blocked tiles."""
    if start == goal:
        return False
    allow = {goal}
    return goal in reachable_in_steps(
        grid, start, max_steps, blocked, allow=allow
    )


def walk_cost(
    path: list[tuple[int, int]],
    *,
    difficult: set[tuple[int, int]] | None = None,
) -> float:
    """Total movement cost along consecutive waypoints."""
    total = 0.0
    for a, b in zip(path, path[1:]):
        total += step_cost(a, b, difficult=difficult)
    return total


def _edge_hop_cost(
    a: tuple[int, int],
    b: tuple[int, int],
    base_cost: float,
    hard: set[tuple[int, int]] | frozenset[tuple[int, int]],
    swimming: frozenset[tuple[int, int]],
    swim_penalty: bool,
    surcharge: float,
    height_map: dict[tuple[int, int], int] | None,
    climb_speed: bool,
) -> float:
    is_hard = b in hard
    hop = base_cost * (
        1.0
        + float(is_hard)
        + (1.0 if swim_penalty and b in swimming else 0.0)
        + surcharge
    )
    if height_map is not None:
        dh = abs(height_map.get(a, 0) - height_map.get(b, 0))
        if dh:
            hop += dh / 5 * ((2 if is_hard else 1) if climb_speed else (3 if is_hard else 2))
    return hop


def _best_costs(
    grid: Grid,
    start: tuple[int, int],
    blocked: set[tuple[int, int]] | frozenset[tuple[int, int]],
    hard: set[tuple[int, int]] | frozenset[tuple[int, int]],
    *,
    max_cost: float | None,
    stop_at_goal: set[tuple[int, int]] | None,
    height_map: dict[tuple[int, int], int] | None = None,
) -> dict[tuple[int, int], float]:
    """Cheapest enter-cost to every visited tile. First-parent is not the path."""
    heights = height_map if height_map is not None else _height_map(grid)
    swimming = grid.swimming_tiles
    swim_penalty = bool(swimming) and not grid.swim_speed
    surcharge = grid.movement_surcharge
    climb_speed = grid.climb_speed

    best_cost: dict[tuple[int, int], float] = {start: 0.0}
    heap: list[tuple[float, int, int]] = [(0.0, start[0], start[1])]
    while heap:
        cost, x, y = heapq.heappop(heap)
        if cost > best_cost[(x, y)]:
            continue
        if stop_at_goal is not None and (x, y) in stop_at_goal and (x, y) != start:
            # Dijkstra pops in cost order, so this is a cheapest goal. Prefixes
            # of every cheapest path are already finalized.
            break
        if max_cost is not None and cost >= max_cost:
            continue
        origin = (x, y)
        for nx, ny, base_cost, _facing in grid.neighbors(x, y, blocked):
            dest = (nx, ny)
            hop = _edge_hop_cost(
                origin, dest, base_cost, hard, swimming, swim_penalty, surcharge, heights, climb_speed
            )
            next_cost = cost + hop
            if max_cost is not None and next_cost > max_cost + _TIE_EPS:
                continue
            prev = best_cost.get(dest)
            if prev is None or next_cost < prev - _TIE_EPS:
                best_cost[dest] = next_cost
                heapq.heappush(heap, (next_cost, nx, ny))
    return best_cost


def _line_deviation(
    px: int, py: int, start: tuple[int, int], goal: tuple[int, int]
) -> float:
    """|cross product| of start→goal vs start→tile (bigger = farther off the line)."""
    dx = goal[0] - start[0]
    dy = goal[1] - start[1]
    if dx == 0 and dy == 0:
        return 0.0
    return float(abs(dx * (py - start[1]) - dy * (px - start[0])))


def _cheapest_edges(
    grid: Grid,
    origin: tuple[int, int],
    best_cost: dict[tuple[int, int], float],
    blocked: set[tuple[int, int]] | frozenset[tuple[int, int]],
    hard: set[tuple[int, int]] | frozenset[tuple[int, int]],
    heights: dict[tuple[int, int], int] | None,
) -> list[tuple[tuple[int, int], str]]:
    """Steps from `origin` that lie on some cheapest route, in neighbour order."""
    swimming = grid.swimming_tiles
    swim_penalty = bool(swimming) and not grid.swim_speed
    surcharge = grid.movement_surcharge
    climb_speed = grid.climb_speed
    origin_cost = best_cost[origin]
    edges: list[tuple[tuple[int, int], str]] = []
    for nx, ny, base_cost, facing in grid.neighbors(origin[0], origin[1], blocked):
        dest = (nx, ny)
        dest_cost = best_cost.get(dest)
        if dest_cost is None:
            continue
        hop = _edge_hop_cost(
            origin, dest, base_cost, hard, swimming, swim_penalty, surcharge, heights, climb_speed
        )
        if abs(dest_cost - (origin_cost + hop)) <= _TIE_EPS:
            edges.append((dest, facing))
    return edges


def _preferred_route(
    grid: Grid,
    start: tuple[int, int],
    goal: tuple[int, int],
    best_cost: dict[tuple[int, int], float],
    blocked: set[tuple[int, int]] | frozenset[tuple[int, int]],
    hard: set[tuple[int, int]] | frozenset[tuple[int, int]],
    *,
    height_map: dict[tuple[int, int], int] | None = None,
    edges: dict[tuple[int, int], list[tuple[tuple[int, int], str]]] | None = None,
) -> tuple[list[tuple[int, int]], list[str]]:
    """Among cheapest DAG routes to `goal`, pick the geometrically straight one.

    `edges` may be shared by calls that differ only in `goal`.
    """
    if start == goal:
        return [start], []
    if goal not in best_cost:
        return [start], []

    heights = height_map if height_map is not None else _height_map(grid)
    if edges is None:
        edges = {}

    # Key: (turns, deviation, diagonal_count, -diag_lateness). Minimize.
    # diag_lateness = sum of hop indices that are diagonal so later diagonals win.
    best_key: dict[tuple[int, int], tuple[int, float, int, int]] = {
        start: (0, 0.0, 0, 0)
    }
    came_from: dict[tuple[int, int], tuple[tuple[int, int], str] | None] = {
        start: None
    }
    hops_to: dict[tuple[int, int], int] = {start: 0}
    seq = 0
    heap: list[tuple[int, float, int, int, int, int, int]] = [
        (0, 0.0, 0, 0, 0, start[0], start[1])
    ]

    while heap:
        turns, dev, diags, neg_late, _, x, y = heapq.heappop(heap)
        key = (turns, dev, diags, neg_late)
        if key > best_key[(x, y)]:
            continue
        if (x, y) == goal:
            return _reconstruct_path(came_from, goal)

        origin = (x, y)
        steps = edges.get(origin)
        if steps is None:
            steps = edges[origin] = _cheapest_edges(grid, origin, best_cost, blocked, hard, heights)
        last_facing = None if came_from[origin] is None else came_from[origin][1]
        hop_index = hops_to[origin]
        for dest, facing in steps:
            nx, ny = dest
            n_turns = turns + (0 if last_facing is None or last_facing == facing else 1)
            n_dev = dev + _line_deviation(nx, ny, start, goal)
            is_diag = facing in ("NE", "NW", "SE", "SW")
            n_diags = diags + (1 if is_diag else 0)
            n_late = -neg_late + (hop_index if is_diag else 0)
            n_key = (n_turns, n_dev, n_diags, -n_late)
            prev = best_key.get(dest)
            if prev is None or n_key < prev:
                best_key[dest] = n_key
                came_from[dest] = (origin, facing)
                hops_to[dest] = hop_index + 1
                seq += 1
                heapq.heappush(
                    heap,
                    (n_turns, n_dev, n_diags, -n_late, seq, nx, ny),
                )

    return _reconstruct_path(came_from, goal)


def _reconstruct_path(
    came_from: dict[tuple[int, int], tuple[tuple[int, int], str] | None],
    goal: tuple[int, int],
) -> tuple[list[tuple[int, int]], list[str]]:
    path: list[tuple[int, int]] = [goal]
    facings: list[str] = []
    current = goal
    while True:
        prev = came_from.get(current)
        if prev is None:
            break
        parent, facing = prev
        facings.append(facing)
        path.append(parent)
        current = parent
    path.reverse()
    facings.reverse()
    return path, facings
