"""Declared grounded botanical movement graph; no shared hooks installed here.

Movement/Size pp14–16, Climbing pp178–179, Crawling p179, Prone p186,
Speed p188, rules/SRD_CC_v5.2.pdf; NOTICE. G1 declares the exact gallery links.
The caller owns source/award admission, spending, OA, Web, discovery and playback.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
import heapq
import math
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from adventure.botanical_geometry import BotanicalArenaContext
from adventure.candidate_v6 import ArenaGeometry
from game_botanical_creatures import botanical_climb_speed_feet
from grid import DIAGONAL_COST, Grid, NEIGHBOR_STEPS, ORTHO_COST
from models import Facing, Unit
from pathfinding import PathResult, _line_deviation
from srd.c1_support import thief
from srd.feature_rules import incapacitated
from srd.grapple import drag_surcharge, held_by
from srd.mastery import effective_speed

if TYPE_CHECKING:
    from game import GameSession

Origin = tuple[int, int]
MovementKind = Literal['ordinary', 'feature', 'forced']
_EPS = 1e-9
_FACING_BY_DELTA: dict[tuple[int, int], Facing] = {
    (dx, dy): facing for dx, dy, _, facing in NEIGHBOR_STEPS
}


@dataclass(frozen=True, slots=True)
class NavigationLink:
    id: str
    footprint: int
    start: Origin
    end: Origin
    columns: tuple[int, ...]
    horizontal_feet: int
    vertical_feet: int
    normal_cost_feet: int
    climb_cost_feet: int


@dataclass(frozen=True, slots=True)
class BotanicalNavigationContext:
    encounter_id: str
    width: int
    height: int
    surfaces: tuple[tuple[int, int, int], ...]
    walls: frozenset[Origin]
    ceiling_feet: int | None
    links: tuple[NavigationLink, ...]


@dataclass(frozen=True, slots=True)
class NavigationBody:
    id: str
    origin: Origin
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class BotanicalNavigationFrame:
    context: BotanicalNavigationContext
    actor: NavigationBody
    companions: tuple[NavigationBody, ...]
    blocked: frozenset[Origin]
    no_stand: frozenset[Origin]
    difficult: frozenset[Origin]
    occupied: frozenset[Origin]
    climb_speed_feet: float
    prone: bool
    drag_multiplier: int
    unavailable: bool
    movement_kind: MovementKind


@dataclass(frozen=True, slots=True)
class NavigationEdge:
    start: Origin
    end: Origin
    facing: Facing
    kind: Literal['walk', 'climb']
    link_id: str | None
    cost: float  # Existing backend square units, not a second resource budget.


@dataclass(frozen=True, slots=True)
class BotanicalRoute:
    cost: float
    path: tuple[Origin, ...]
    facings: tuple[Facing, ...]
    edges: tuple[NavigationEdge, ...]


@dataclass(frozen=True, slots=True)
class BotanicalWalkPrefix:
    last_index: int
    cost: float
    route: BotanicalRoute | None


def _origin(value) -> Origin:
    if (not isinstance(value, (tuple, list)) or len(value) != 2
            or any(type(n) is not int or n < 0 for n in value)):
        raise ValueError('botanical_invalid_origin')
    return value[0], value[1]


def _budget(value) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError('botanical_invalid_movement_budget')
    return float(value)


def _cells(body: NavigationBody, origin: Origin) -> frozenset[Origin]:
    return frozenset((origin[0] + x, origin[1] + y)
                     for x in range(body.width) for y in range(body.height))


from collections import OrderedDict as _OrderedDict
from threading import RLock as _RLock

_SUPPORTS_CACHE_LOCK = _RLock()
_SUPPORTS_BY_ID: _OrderedDict[int, tuple[tuple, MappingProxyType]] = _OrderedDict()
_SUPPORTS_BY_ID_MAX = 64


@lru_cache(maxsize=128)
def _supports_by_value(rows):
    return MappingProxyType({(x, y): feet for x, y, feet in rows})


def _supports(rows):
    """Strong-ref identity fast path over immutable surface tuples (avoids hashing 225-tuples per lookup)."""
    key = id(rows)
    cached = _SUPPORTS_BY_ID.get(key)
    if cached is not None and cached[0] is rows:
        return cached[1]
    mapping = _supports_by_value(rows)
    with _SUPPORTS_CACHE_LOCK:
        _SUPPORTS_BY_ID[key] = (rows, mapping)
        _SUPPORTS_BY_ID.move_to_end(key)
        while len(_SUPPORTS_BY_ID) > _SUPPORTS_BY_ID_MAX:
            _SUPPORTS_BY_ID.popitem(last=False)
    return mapping


_GEOM_CACHE_LOCK = _RLock()
_GEOM_CACHE: _OrderedDict[int, tuple] = _OrderedDict()
_GEOM_CACHE_MAX = 64
_GEOM_EQ_CACHE: _OrderedDict[tuple[int, int], tuple] = _OrderedDict()
_GEOM_EQ_CACHE_MAX = 128


def _get_cached_arena_geometry_guard(raw_geometry):
    """Return verified cached ``GraphStorageGuard`` for ``raw_geometry`` if warm, else ``None``."""
    if type(raw_geometry) is not ArenaGeometry:
        return None
    key = id(raw_geometry)
    with _GEOM_CACHE_LOCK:
        cached = _GEOM_CACHE.get(key)
        if cached is not None and cached[0] is raw_geometry:
            guard = cached[1]
            try:
                ok = guard.unchanged()
            except (AttributeError, RuntimeError, TypeError):
                ok = False
            if ok:
                _GEOM_CACHE.move_to_end(key)
                return guard
            _GEOM_CACHE.pop(key, None)
    return None


def _validated_arena_geometry_with_guard(raw_geometry):
    """Return ``(payload, guard_or_none)`` with fail-closed storage guard."""
    from adventure.program_identity import compile_graph_storage_guard
    key = id(raw_geometry)
    with _GEOM_CACHE_LOCK:
        cached = _GEOM_CACHE.get(key)
        if cached is not None and cached[0] is raw_geometry:
            guard = cached[1]
            try:
                ok = guard.unchanged()
            except (AttributeError, RuntimeError, TypeError):
                ok = False
            if ok:
                _GEOM_CACHE.move_to_end(key)
                return cached[2], guard
            _GEOM_CACHE.pop(key, None)
    guard = compile_graph_storage_guard(
        (raw_geometry,),
        node_limit=20_000,
        max_node_limit=20_000,
        reuse_program_guard=False,
        strict_models=True,
        allow_enums_and_paths=False,
    ) if type(raw_geometry) is ArenaGeometry else None
    geometry = ArenaGeometry.model_validate(raw_geometry.model_dump())
    surfaces = tuple(sorted((r.x, r.y, r.height_feet) for r in geometry.surfaces))
    walls = frozenset((r.x, r.y) for r in geometry.blocked_cells)
    keys = frozenset((x, y) for x, y, _ in surfaces)
    links = tuple(NavigationLink(r.id, r.footprint, (r.start.x, r.start.y),
        (r.end.x, r.end.y), tuple(r.swept_columns), r.horizontal_feet,
        r.vertical_feet, r.normal_cost_feet, r.climb_cost_feet) for r in geometry.climb_links)
    all_pts = keys | walls
    if all_pts:
        xs = [x for x, _ in all_pts]
        ys = [y for _, y in all_pts]
        bounds = (min(xs), max(xs), min(ys), max(ys))
    else:
        bounds = (0, -1, 0, -1)
    max_surface_height = max((h for _, _, h in surfaces), default=-1)
    payload = (surfaces, walls, keys, len(geometry.blocked_cells), geometry.ceiling_feet, links, bounds, max_surface_height)
    if guard is not None:
        try:
            clean = guard.unchanged()
        except (AttributeError, RuntimeError, TypeError):
            clean = False
        if clean:
            with _GEOM_CACHE_LOCK:
                _GEOM_CACHE[key] = (raw_geometry, guard, payload)
                _GEOM_CACHE.move_to_end(key)
                while len(_GEOM_CACHE) > _GEOM_CACHE_MAX:
                    _GEOM_CACHE.popitem(last=False)
            return payload, guard
    return payload, None


def _validated_arena_geometry_full(raw_geometry):
    """Return validated 8-tuple including precomputed bounds and max surface height."""
    payload, _ = _validated_arena_geometry_with_guard(raw_geometry)
    return payload


def _validated_arena_geometry(raw_geometry):
    """Return validated ``(surfaces, walls, surface_keys, raw_wall_count, ceiling_feet, links)`` with fail-closed guard."""
    payload, _ = _validated_arena_geometry_with_guard(raw_geometry)
    return payload[:6]


def _arena_geometry_equal(a, b, *, _b_verified: bool = False) -> bool:
    """Fail-closed guarded equality check for two ``ArenaGeometry`` instances."""
    if a is b:
        return type(a) is ArenaGeometry and type(a.ceiling_feet) in (int, type(None))
    if type(a) is not ArenaGeometry or type(b) is not ArenaGeometry:
        return bool(a == b)
    pair = (id(a), id(b))
    with _GEOM_CACHE_LOCK:
        cached = _GEOM_EQ_CACHE.get(pair)
        if cached is not None and cached[0] is a and cached[1] is b:
            ga, gb, equal = cached[2], cached[3], cached[4]
            try:
                ok = ga.unchanged() and (_b_verified or gb.unchanged())
            except (AttributeError, RuntimeError, TypeError):
                ok = False
            if ok:
                _GEOM_EQ_CACHE.move_to_end(pair)
                return equal
            _GEOM_EQ_CACHE.pop(pair, None)
    try:
        _, ga = _validated_arena_geometry_with_guard(a)
        _, gb = _validated_arena_geometry_with_guard(b)
    except Exception:
        return bool(a == b)
    equal = bool(a == b)
    if ga is not None and gb is not None:
        try:
            clean = ga.unchanged() and gb.unchanged()
        except (AttributeError, RuntimeError, TypeError):
            clean = False
        if clean:
            with _GEOM_CACHE_LOCK:
                _GEOM_EQ_CACHE[pair] = (a, b, ga, gb, equal)
                _GEOM_EQ_CACHE.move_to_end(pair)
                while len(_GEOM_EQ_CACHE) > _GEOM_EQ_CACHE_MAX:
                    _GEOM_EQ_CACHE.popitem(last=False)
    return equal


def _height(context: BotanicalNavigationContext, body: NavigationBody, origin: Origin) -> int:
    supports = _supports(context.surfaces)
    if body.width == 1 and body.height == 1:
        if origin in context.walls:
            raise ValueError('botanical_unsupported_navigation_body')
        height = supports.get(origin)
        if height is None:
            raise ValueError('botanical_unsupported_navigation_body')
        return height
    cells = _cells(body, origin)
    if cells & context.walls or not cells <= supports.keys():
        raise ValueError('botanical_unsupported_navigation_body')
    heights = {supports[cell] for cell in cells}
    if len(heights) != 1:
        raise ValueError('botanical_mixed_navigation_support')
    return heights.pop()


def navigation_context(arena: BotanicalArenaContext, grid: Grid) -> BotanicalNavigationContext:
    """Compile only actual declarations into frozen scalar/tuple children."""
    if not isinstance(arena, BotanicalArenaContext) or not isinstance(grid, Grid):
        raise ValueError('botanical_actual_navigation_context_required')
    if type(grid.width) is not int or type(grid.height) is not int or min(grid.width, grid.height) < 3:
        raise ValueError('botanical_invalid_navigation_grid')
    surfaces, walls, keys, raw_wall_count, ceiling_feet, links, bounds, max_h = _validated_arena_geometry_full(arena.geometry)
    min_x, max_x, min_y, max_y = bounds
    grid_heights = grid.heights
    heights_match = (grid_heights == surfaces) or (tuple(sorted(grid_heights)) == surfaces)
    if (len(keys) != len(surfaces) or len(walls) != raw_wall_count
            or keys & walls
            or len(keys) + len(walls) != grid.width * grid.height
            or min_x < 0 or max_x >= grid.width or min_y < 0 or max_y >= grid.height
            or not heights_match):
        raise ValueError('botanical_navigation_grid_geometry_mismatch')
    if ceiling_feet is not None and max_h >= ceiling_feet:
        raise ValueError('botanical_navigation_ceiling')
    context = BotanicalNavigationContext(arena.encounter_id, grid.width, grid.height,
        surfaces, walls, ceiling_feet, links)
    arcs, ids = set(), set()
    for link in links:
        body = NavigationBody('declared-link', link.start, link.footprint, link.footprint)
        a, b = _height(context, body, link.start), _height(context, body, link.end)
        horizontal = 5 * max(abs(link.start[0] - link.end[0]), abs(link.start[1] - link.end[1]))
        swept = _swept(body, link.start, link.end)
        if (link.id in ids or link.start[0] != link.end[0]
                or abs(a - b) != link.vertical_feet or horizontal != link.horizontal_feet
                or link.normal_cost_feet != horizontal + 2 * abs(a - b)
                or link.climb_cost_feet != horizontal + abs(a - b)
                or set(link.columns) != {x for x, _ in swept}
                or len(link.columns) != len(set(link.columns))
                or not swept <= keys):
            raise ValueError('botanical_invalid_declared_navigation_link')
        ids.add(link.id)
        for start, end in ((link.start, link.end), (link.end, link.start)):
            arc = (link.footprint, start, end)
            if arc in arcs:
                raise ValueError('botanical_ambiguous_navigation_link')
            arcs.add(arc)
    return context


def _body(unit: Unit) -> NavigationBody:
    if (unit.flight_altitude_feet != 0 or unit.movement_mode != 'ground'
            or type(unit.footprint_w) is not int or type(unit.footprint_h) is not int
            or min(unit.footprint_w, unit.footprint_h) < 1):
        raise ValueError('botanical_grounded_navigation_body_required')
    return NavigationBody(unit.id, _origin((unit.position.x, unit.position.y)),
                          unit.footprint_w, unit.footprint_h)


def navigation_frame(game: GameSession, actor: Unit, *,
                     movement_kind: MovementKind = 'ordinary') -> BotanicalNavigationFrame:
    """Fresh actual Game-derived layers; no client/source permission is granted."""
    from game import GameSession
    if not isinstance(game, GameSession):
        raise ValueError('botanical_actual_navigation_game_required')
    if movement_kind not in ('ordinary', 'feature', 'forced'):
        raise ValueError('botanical_invalid_movement_kind')
    if not isinstance(actor, Unit) or game.units.get(actor.id) is not actor:
        raise ValueError('botanical_actual_navigation_unit_required')
    context = navigation_context(game.botanical_context, game.grid)
    roster = tuple(game.units.values())
    if any(not isinstance(u, Unit) or game.units.get(u.id) is not u for u in roster):
        raise ValueError('botanical_navigation_roster_identity')
    body = _body(actor)
    held = tuple(held_by(actor, roster)) if actor.dragging and movement_kind != 'forced' else ()
    companions = tuple(_body(u) for u in held)
    moving = {actor.id, *(u.id for u in held)}
    others = tuple(_body(u) for u in roster if u.id not in moving)
    for participant in (body, *companions, *others):
        _height(context, participant, participant.origin)
    occupied = frozenset(cell for other in others for cell in _cells(other, other.origin))
    if movement_kind == 'forced':
        blocked, no_stand, hard = set(occupied), set(), set()
    else:
        blocked, no_stand, hard = (set(row) for row in game._move_layers(actor))
        held_cells = {cell for u in companions for cell in _cells(u, u.origin)}
        # Remove concurrent bodies, retaining actual underlying terrain/effect DT.
        # The root owns actual registered Web/contact-height filtering before
        # these canonical Game layers are collected. Nothing is re-added unless
        # the current real layer already contains it.
        terrain = set(game.difficult_terrain)
        terrain.update((t.x, t.y) for u in roster for area in u.area_effects
                       if area.ability_id in {'entangle', 'web'} for t in area.tiles)
        blocked -= held_cells
        no_stand -= held_cells
        hard = (hard - held_cells) | (hard & held_cells & terrain)
    blocked |= set(context.walls)
    current_speed = effective_speed(actor) * 5
    printed_climb = botanical_climb_speed_feet(actor)
    # Released special climb speeds equal their source's ordinary Speed. Actual
    # modifiers/zero-Speed remain the current Game authority (Speed, PDF188).
    climb = current_speed if thief(actor) or 'spider_climb' in actor.conditions or printed_climb > 0 else 0.0
    frame = BotanicalNavigationFrame(context, body, companions, frozenset(blocked),
        frozenset(no_stand), frozenset(hard), occupied, climb,
        'prone' in actor.conditions, 1 + drag_surcharge(actor, roster),
        movement_kind != 'forced' and (incapacitated(actor) or current_speed <= 0), movement_kind)
    if not _legal_origin(frame, body.origin, standing=False):
        raise ValueError('botanical_invalid_navigation_start')
    return frame


def _positions(frame, origin):
    yield frame.actor, origin
    for body in frame.companions:
        yield body, (origin[0] + body.origin[0] - frame.actor.origin[0],
                     origin[1] + body.origin[1] - frame.actor.origin[1])


def _legal_origin(frame, origin, *, standing):
    if not frame.companions and frame.actor.width == 1 and frame.actor.height == 1:
        if origin in frame.blocked or origin in frame.context.walls:
            return False
        if standing and origin in frame.no_stand:
            return False
        return origin in _supports(frame.context.surfaces)
    occupied = set()
    try:
        for index, (body, position) in enumerate(_positions(frame, origin)):
            _height(frame.context, body, position)
            cells = _cells(body, position)
            obstruction = frame.blocked if index == 0 else frame.occupied | frame.context.walls
            if cells & obstruction or cells & occupied:
                return False
            if standing and index == 0 and cells & frame.no_stand:
                return False
            occupied |= cells
    except ValueError:
        return False
    return True


def _swept(body, a, b):
    return frozenset((x, y) for x in range(min(a[0], b[0]), max(a[0], b[0]) + body.width)
                     for y in range(min(a[1], b[1]), max(a[1], b[1]) + body.height))


def _link(context, body, a, b):
    if body.width != body.height:
        return None
    return next((link for link in context.links if link.footprint == body.width
        and (a, b) in ((link.start, link.end), (link.end, link.start))), None)


def _primitive(frame, body, a, b):
    before, after = _height(frame.context, body, a), _height(frame.context, body, b)
    if before == after:
        return None if max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1 else False
    if frame.movement_kind == 'forced' or frame.prone:
        return False
    link = _link(frame.context, body, a, b)
    if link is None or _swept(body, a, b) & (frame.context.walls | frame.occupied):
        return False
    return link


def _edge(frame, a, b):
    if frame.unavailable or a == b or not _legal_origin(frame, b, standing=False):
        return None
    try:
        parts, vertical_steps = [], []
        for (body, start), (_, finish) in zip(_positions(frame, a), _positions(frame, b)):
            primitive = _primitive(frame, body, start, finish)
            if primitive is False:
                return None
            parts.append(primitive)
            vertical_steps.append(_height(frame.context, body, finish)
                                  - _height(frame.context, body, start))
        if any(step != vertical_steps[0] for step in vertical_steps[1:]):
            return None  # A translated hold retains its actual height offset.
        dx, dy = b[0] - a[0], b[1] - a[1]
        if parts[0] is None and dx and dy:
            if (not _legal_origin(frame, (a[0] + dx, a[1]), standing=False)
                    or not _legal_origin(frame, (a[0], a[1] + dy), standing=False)):
                return None
        link = parts[0]
        hard = (b in frame.difficult if frame.actor.width == 1 and frame.actor.height == 1
                else bool(_cells(frame.actor, b) & frame.difficult))
        if frame.movement_kind == 'forced':
            cost = 1.0  # Physical forced allowance; caller spends zero movement.
        elif link is None:
            step = DIAGONAL_COST if (dx and dy) else ORTHO_COST
            cost = step * (1 + int(hard) + int(frame.prone)) * frame.drag_multiplier
        else:
            physical = link.horizontal_feet + link.vertical_feet
            base = link.climb_cost_feet if frame.climb_speed_feet > 0 else link.normal_cost_feet
            cost = (base + int(hard) * physical) * frame.drag_multiplier / 5
        facing = _FACING_BY_DELTA[((dx > 0) - (dx < 0), (dy > 0) - (dy < 0))]
        return NavigationEdge(a, b, facing, 'climb' if link is not None else 'walk',
                              link.id if link is not None else None, float(cost))
    except ValueError:
        return None


def _neighbors(frame, a):
    candidates = [(a[0] + dx, a[1] + dy) for dx, dy, _, _ in NEIGHBOR_STEPS]
    for link in frame.context.links:
        if frame.actor.width == frame.actor.height == link.footprint:
            if a == link.start:candidates.append(link.end)
            elif a == link.end:candidates.append(link.start)
    for b in dict.fromkeys(candidates):
        if b[0] < 0 or b[1] < 0:
            continue
        edge = _edge(frame, a, b)
        if edge is not None:
            yield edge


def _route(path, edges):
    checked = tuple(edges)
    return BotanicalRoute(sum(e.cost for e in checked), tuple(path),
                           tuple(e.facing for e in checked), checked)


def _preferred(frame, goal, best, adjacency):
    start = frame.actor.origin
    keys, parents, hops = {start: (0, 0.0, 0, 0)}, {start: None}, {start: 0}
    heap = [(0, 0.0, 0, 0, 0, start)]
    sequence = 0
    while heap:
        turns, deviation, diagonals, late, _, a = heapq.heappop(heap)
        key = turns, deviation, diagonals, late
        if key > keys[a]:continue
        if a == goal:break
        prior = parents[a]
        for edge in adjacency[a]:
            b = edge.end
            if b not in best or abs(best[b] - best[a] - edge.cost) > _EPS:continue
            diagonal = edge.facing in ('NE', 'NW', 'SE', 'SW')
            new = (turns + int(prior is not None and prior.facing != edge.facing),
                deviation + _line_deviation(*b, start, goal), diagonals + int(diagonal),
                late - (hops[a] if diagonal else 0))
            if b not in keys or new < keys[b]:
                keys[b], parents[b], hops[b] = new, edge, hops[a] + 1
                sequence += 1
                heapq.heappush(heap, (*new, sequence, b))
    path, edges = [goal], []
    while parents[path[-1]] is not None:
        edge = parents[path[-1]]
        edges.append(edge)
        path.append(edge.start)
    return _route(reversed(path), reversed(edges))


def botanical_reachable(frame: BotanicalNavigationFrame, budget_squares: float) -> dict[Origin, BotanicalRoute]:
    budget = _budget(budget_squares)
    if frame.unavailable:return {}
    start, best = frame.actor.origin, {frame.actor.origin: 0.0}
    heap, adjacency = [(0.0, start)], {}
    while heap:
        cost, a = heapq.heappop(heap)
        if cost > best[a] + _EPS:continue
        adjacency[a] = tuple(_neighbors(frame, a))
        for edge in adjacency[a]:
            next_cost = cost + edge.cost
            if next_cost <= budget + _EPS and next_cost < best.get(edge.end, math.inf) - _EPS:
                best[edge.end] = next_cost
                heapq.heappush(heap, (next_cost, edge.end))
    return {origin: _preferred(frame, origin, best, adjacency) for origin in sorted(best)
            if _legal_origin(frame, origin, standing=True)}


def botanical_legal_prefix(frame: BotanicalNavigationFrame, path: Sequence[Origin],
                           budget_squares: float) -> BotanicalWalkPrefix:
    budget = _budget(budget_squares)
    points = tuple(_origin(p) for p in path)
    if frame.unavailable or not points or points[0] != frame.actor.origin:
        return BotanicalWalkPrefix(0, 0.0, None)
    edges, cost, last = [], 0.0, 0
    for index, (a, b) in enumerate(zip(points, points[1:]), 1):
        edge = _edge(frame, a, b)
        if edge is None or cost + edge.cost > budget + _EPS:break
        edges.append(edge)
        cost += edge.cost
        if _legal_origin(frame, b, standing=True):last = index
    if last == 0:return BotanicalWalkPrefix(0, 0.0, None)
    route = _route(points[:last + 1], edges[:last])
    return BotanicalWalkPrefix(last, route.cost, route)


def botanical_path_cost(frame: BotanicalNavigationFrame, path: Sequence[Origin]) -> float:
    points = tuple(_origin(p) for p in path)
    if not points or points[0] != frame.actor.origin:
        raise ValueError('botanical_invalid_retained_path_start')
    if len(points) == 1:
        return 0.0
    edges = tuple(_edge(frame, a, b) for a, b in zip(points, points[1:]))
    if any(edge is None for edge in edges) or not _legal_origin(frame, points[-1], standing=True):
        raise ValueError('botanical_invalid_retained_path')
    return sum(edge.cost for edge in edges)


def as_path_result(route: BotanicalRoute) -> PathResult:
    return PathResult(route.cost, list(route.path), list(route.facings))
