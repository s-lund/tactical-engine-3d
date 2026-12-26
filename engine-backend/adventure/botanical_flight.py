"""Pure measured quartet flight geometry; no cast, spend or fall settlement.

Fly p133, Flying/Falling p182, Hover p183, Prone p186, Speed p188,
rules/SRD_CC_v5.2.pdf; NOTICE. Absolute heights and body solids are the
explicit authored flight-geometry-v2 adaptation, not Size-derived SRD heights.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import heapq
import math
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from adventure.botanical_geometry import BotanicalArenaContext
from adventure.candidate_v6 import ArenaGeometry
from consumables import ConsumableStock
from game_botanical_flight_sources import CheckedFlySource, checked_fly_source
from grid import Grid, NEIGHBOR_STEPS
from models import CharacterRecord, Facing, Unit
from srd.feature_rules import incapacitated
from srd.grapple import held_by
from srd.monsters_v6 import AWAKENED_TREE, GIANT_SPIDER, block_for

if TYPE_CHECKING:
    from game import GameSession

MovementKind = Literal['ordinary', 'feature']
Mode = Literal['ground', 'flight']
_QUARTET = {'fighter': 'champion', 'sorcerer': 'draconic_sorcery',
            'cleric': 'life_domain', 'rogue': 'thief'}
_EPS = 1e-9
_SIZES = ('tiny', 'small', 'medium', 'large', 'huge', 'gargantuan')
_SIZE_INDEX = {name: idx for idx, name in enumerate(_SIZES)}
_FACING_BY_DELTA: dict[tuple[int, int], Facing] = {
    (dx, dy): facing for dx, dy, _, facing in NEIGHBOR_STEPS
}


@dataclass(frozen=True, slots=True, order=True)
class FlightWaypoint:
    x: int
    y: int
    height_feet: int
    mode: Mode


@dataclass(frozen=True, slots=True)
class FlightContext:
    encounter_id: str
    location: str
    width: int
    height: int
    surfaces: tuple[tuple[int, int, int], ...]
    walls: frozenset[tuple[int, int]]
    ceiling_feet: int | None


@dataclass(frozen=True, slots=True)
class FlightBody:
    id: str
    x: int
    y: int
    width: int
    height: int
    foot_feet: int
    body_feet: int
    side: str
    size: str
    incapacitated: bool


@dataclass(frozen=True, slots=True)
class BotanicalFlightFrame:
    context: FlightContext
    actor: FlightBody
    start: FlightWaypoint
    bodies: tuple[FlightBody, ...]
    floor_difficult: frozenset[tuple[int, int]]
    source: CheckedFlySource | None
    movement_kind: MovementKind
    unavailable: bool


@dataclass(frozen=True, slots=True)
class FlightEdge:
    start: FlightWaypoint
    end: FlightWaypoint
    kind: Literal['planar', 'vertical']
    facing: Facing | None
    cost: float

    @property
    def speed_mode(self) -> Literal['ground', 'flight']:
        # Derived physical leg selection; never another movement budget owner.
        return ('ground' if self.kind == 'planar' and self.start.mode == 'ground'
                and self.end.mode == 'ground' else 'flight')


@dataclass(frozen=True, slots=True)
class FlightRoute:
    actor_id: str
    context: FlightContext
    movement_kind: MovementKind
    cost: float
    path: tuple[FlightWaypoint, ...]
    edges: tuple[FlightEdge, ...]


@dataclass(frozen=True, slots=True)
class FlightPrefix:
    last_index: int
    cost: float
    route: FlightRoute | None


@dataclass(frozen=True, slots=True)
class BotanicalFallPlan:
    actor_id: str
    context: FlightContext
    start: FlightWaypoint
    landing: FlightWaypoint
    drop_feet: int
    descent_body_ids: tuple[str, ...]
    landing_overlap_ids: tuple[str, ...]


def _budget(value) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError('botanical_flight_invalid_budget')
    return float(value)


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


def _cells(body: FlightBody, x: int, y: int):
    if body.width == 1 and body.height == 1:
        return frozenset(((x, y),))
    return frozenset((x + dx, y + dy) for dx in range(body.width)
                     for dy in range(body.height))


def _support(context: FlightContext, body: FlightBody, x: int, y: int) -> int:
    supports = _supports(context.surfaces)
    if body.width == 1 and body.height == 1:
        pt = (x, y)
        if pt in context.walls:
            raise ValueError('botanical_flight_unsupported_support')
        height = supports.get(pt)
        if height is None:
            raise ValueError('botanical_flight_unsupported_support')
        return height
    cells = _cells(body, x, y)
    if cells & context.walls or not cells <= supports.keys():
        raise ValueError('botanical_flight_unsupported_support')
    heights = {supports[cell] for cell in cells}
    if len(heights) != 1:
        raise ValueError('botanical_flight_mixed_support')
    return heights.pop()


def _context(game) -> FlightContext:
    arena, grid = game.botanical_context, game.grid
    if not isinstance(arena, BotanicalArenaContext) or not isinstance(grid, Grid):
        raise ValueError('botanical_flight_actual_context_required')
    if game.arena_encounter_id != arena.encounter_id:
        raise ValueError('botanical_flight_encounter_mismatch')
    from adventure.botanical_navigation import _validated_arena_geometry_full
    surfaces, walls, keys, raw_wall_count, ceiling_feet, _, bounds, _ = _validated_arena_geometry_full(arena.geometry)
    min_x, max_x, min_y, max_y = bounds
    grid_heights = grid.heights
    heights_match = (grid_heights == surfaces) or (tuple(sorted(grid_heights)) == surfaces)
    if (type(grid.width) is not int or type(grid.height) is not int
            or min(grid.width, grid.height) < 3 or len(keys) != len(surfaces)
            or len(walls) != raw_wall_count or keys & walls
            or len(keys) + len(walls) != grid.width * grid.height
            or min_x < 0 or max_x >= grid.width or min_y < 0 or max_y >= grid.height
            or not heights_match):
        raise ValueError('botanical_flight_grid_geometry_mismatch')
    if game.void_tiles or game.water_tiles or grid.swimming_tiles:
        raise ValueError('botanical_flight_unmeasured_pit_or_liquid')
    return FlightContext(arena.encounter_id, arena.location, grid.width, grid.height,
                         surfaces, walls, ceiling_feet)


def _hero_body_height(game, unit: Unit) -> int:
    stock = game.consumable_stock
    record = stock.characters.get(unit.id) if isinstance(stock, ConsumableStock) else None
    if (not isinstance(record, CharacterRecord) or record.id != unit.id
            or record.class_id not in _QUARTET or unit.class_kit != record.class_id
            or unit.subclass != _QUARTET[record.class_id] or record.subclass != unit.subclass
            or unit.class_level != record.class_level or not 3 <= unit.class_level <= 5
            or unit.kind != record.kind or unit.controller != 'player'
            or unit.size != record.size or unit.wild_shape_backup
            or getattr(unit, 'stat_block', '')
            or getattr(unit, 'species_id', '') != record.species_id
            or unit.footprint_w != 1 or unit.footprint_h != 1):
        raise ValueError('botanical_flight_checked_quartet_required')
    return 5


def _body(game, context: FlightContext, unit: Unit) -> FlightBody:
    if (not isinstance(unit, Unit) or game.units.get(unit.id) is not unit
            or any(type(value) is not int or value < 0 for value in
                   (unit.position.x, unit.position.y, unit.flight_altitude_feet))
            or any(type(value) is not int or value < 1 for value in
                   (unit.footprint_w, unit.footprint_h))):
        raise ValueError('botanical_flight_body_identity')
    native = {'giant_spider_natural': (GIANT_SPIDER, 10),
              'awakened_tree_natural': (AWAKENED_TREE, 15)}.get(unit.kind)
    if native:
        block, body_feet = native
        if (block_for(unit) is not block or unit.controller != 'ai'
                or unit.size != block.size or unit.wild_shape_backup
                or unit.footprint_w != block.footprint_squares
                or unit.footprint_h != block.footprint_squares
                or unit.movement_mode != 'ground' or unit.flight_altitude_feet != 0):
            raise ValueError('botanical_flight_exact_native_body_required')
    else:
        body_feet = _hero_body_height(game, unit)
    body = FlightBody(unit.id, unit.position.x, unit.position.y,
        unit.footprint_w, unit.footprint_h, 0, body_feet,
        unit.controller, unit.size, incapacitated(unit))
    support = _support(context, body, body.x, body.y)
    if unit.movement_mode == 'ground':
        if unit.flight_altitude_feet != 0:
            raise ValueError('botanical_flight_ground_sentinel')
        feet = support
    elif unit.movement_mode == 'flight':
        feet = unit.flight_altitude_feet
        if feet <= support or feet % 5:
            raise ValueError('botanical_flight_invalid_airborne_height')
    else:
        raise ValueError('botanical_flight_invalid_mode')
    if context.ceiling_feet is not None and feet + body_feet > context.ceiling_feet:
        raise ValueError('botanical_flight_current_body_penetrates_ceiling')
    return FlightBody(body.id, body.x, body.y, body.width, body.height, feet, body_feet,
                      body.side, body.size, body.incapacitated)


def _facts(game, actor: Unit):
    from game import GameSession
    if not isinstance(game, GameSession):
        raise ValueError('botanical_flight_actual_game_required')
    if not isinstance(actor, Unit) or game.units.get(actor.id) is not actor:
        raise ValueError('botanical_flight_actual_actor_required')
    _hero_body_height(game, actor)
    if any(not isinstance(u, Unit) or key != u.id for key, u in game.units.items()):
        raise ValueError('botanical_flight_roster_identity')
    context = _context(game)
    body = _body(game, context, actor)
    others = tuple(_body(game, context, u) for u in game.units.values() if u is not actor)
    return context, body, others


def flight_frame(game: GameSession, actor: Unit, *,
                 movement_kind: MovementKind = 'ordinary') -> BotanicalFlightFrame:
    """Snapshot real bodies/source, with no caller-supplied ready/source flag.

    Unmeasured existing spell Web/Entangle areas refuse this preparation slice.
    Root must supply their actual volume/contact consumer before admitting it.
    Grounded legacy graphs and source-owned movement allowances are unchanged.
    """
    if movement_kind not in ('ordinary', 'feature'):
        raise ValueError('botanical_flight_invalid_movement_kind')
    context, body, others = _facts(game, actor)
    if actor.dragging or held_by(actor, game.units.values()):
        raise ValueError('botanical_flight_vertical_carry_not_released')
    if any(area.ability_id in {'entangle', 'web'} for u in game.units.values()
           for area in u.area_effects):
        raise ValueError('botanical_flight_effect_volume_not_released')
    floor = frozenset(game.difficult_terrain)
    if not floor <= _supports(context.surfaces).keys():
        raise ValueError('botanical_flight_invalid_floor_layer')
    source = checked_fly_source(game, actor)
    start = FlightWaypoint(body.x, body.y, body.foot_feet, actor.movement_mode)
    return BotanicalFlightFrame(context, body, start, others, floor, source,
        movement_kind, source is None or source.effective_fly_speed_feet <= 0
        or incapacitated(actor) or 'prone' in actor.conditions)


def _check_support_adapter(frame, support_adapter):
    # Default pure-query contract remains terrain-only. The optional actual
    # Source-bound consumer cannot be replaced with a caller callback.
    if support_adapter is not None:
        from game_botanical_support_flight import _checked_adapter
        _checked_adapter(frame, support_adapter)




def _overlap(low, high, body):
    return max(low, body.foot_feet) < min(high, body.foot_feet + body.body_feet)


def _contacts(frame, point, low, high):
    actor = frame.actor
    px, py = point.x, point.y
    px2, py2 = px + actor.width, py + actor.height
    return tuple(
        b for b in frame.bodies
        if px < b.x + b.width and b.x < px2 and py < b.y + b.height and b.y < py2
        and (low if low > b.foot_feet else b.foot_feet) < (high if high < b.foot_feet + b.body_feet else b.foot_feet + b.body_feet)
    )


def _can_pass(actor, other):
    # Moving around Other Creatures, PDF14. Actual body overlap can be transit,
    # but never a willing endpoint; ally/Tiny transit has no creature DT.
    return (actor.side == other.side or other.incapacitated or other.size == 'tiny'
            or abs(_SIZE_INDEX[actor.size] - _SIZE_INDEX[other.size]) >= 2)












def _route(frame, path, edges):
    edges = tuple(edges)
    return FlightRoute(frame.actor.id, frame.context, frame.movement_kind,
                       sum(e.cost for e in edges), tuple(path), edges)


def _allowance(edge, fly_allowance, ground_allowance):
    return (ground_allowance if edge.speed_mode == 'ground' and ground_allowance is not None
            else fly_allowance)






def fall_plan(game: GameSession, actor: Unit) -> BotanicalFallPlan:
    """Same-column required fall, including dead/source-less recipients.

    Occupants are not support surfaces; retain affected IDs without rolling,
    relocation, damage to another creature, collision saves or cancellation.
    Root owns once-only settlement and involuntary shared-space end-turn rules.
    """
    context, body, others = _facts(game, actor)
    if actor.movement_mode != 'flight':
        raise ValueError('botanical_flight_actual_airborne_fall_required')
    support = _support(context, body, body.x, body.y)
    cells = _cells(body, body.x, body.y)
    descent = tuple(sorted(b.id for b in others if cells & _cells(b, b.x, b.y)
        and _overlap(support, body.foot_feet + body.body_feet, b)))
    overlaps = tuple(sorted(b.id for b in others if cells & _cells(b, b.x, b.y)
        and _overlap(support, support + body.body_feet, b)))
    return BotanicalFallPlan(body.id, context,
        FlightWaypoint(body.x, body.y, body.foot_feet, 'flight'),
        FlightWaypoint(body.x, body.y, support, 'ground'), body.foot_feet - support,
        descent, overlaps)

# V5: unchanged checked fallback bodies, exact scalar geometry, checked public entries.

def _legacy_valid_point(frame, point, *, support_adapter=None):
    _check_support_adapter(frame, support_adapter)
    if not isinstance(point, FlightWaypoint) or point.mode not in ('ground', 'flight') or any((type(v) is not int or v < 0 for v in (point.x, point.y, point.height_feet))) or point.height_feet % 5:
        return False
    try:
        support = _support(frame.context, frame.actor, point.x, point.y)
    except ValueError:
        return False
    if support_adapter is None:
        return point.height_feet == support if point.mode == 'ground' else point.height_feet > support
    from game_botanical_support_flight import _ground_point
    return _ground_point(frame, support_adapter, point, support) if point.mode == 'ground' else point.height_feet > support

def _legacy_clear(frame, point, *, bottom=None, top=None, standing=True, support_adapter=None):
    _check_support_adapter(frame, support_adapter)
    if not _valid_point(frame, point, support_adapter=support_adapter):
        return False
    low = point.height_feet if bottom is None else bottom
    high = point.height_feet + frame.actor.body_feet if top is None else top
    if low < _support(frame.context, frame.actor, point.x, point.y):
        return False
    if frame.context.ceiling_feet is not None and high > frame.context.ceiling_feet:
        return False
    contacts = _contacts(frame, point, low, high)
    if support_adapter is not None and any((b.side == 'scenery' for b in contacts)):
        return False
    return not contacts if standing else all((_can_pass(frame.actor, b) for b in contacts))

def _legacy_point(frame, x, y, feet, *, support_adapter=None):
    _check_support_adapter(frame, support_adapter)
    support = _support(frame.context, frame.actor, x, y)
    if support_adapter is None:
        return FlightWaypoint(x, y, feet, 'ground' if feet == support else 'flight')
    from game_botanical_support_flight import _ground_point
    point = FlightWaypoint(x, y, feet, 'flight')
    return FlightWaypoint(x, y, feet, 'ground' if _ground_point(frame, support_adapter, point, support) else 'flight')

def _legacy_landing_reason(frame: BotanicalFlightFrame, destination: FlightWaypoint, *, support_adapter=None) -> str | None:
    _check_support_adapter(frame, support_adapter)
    if not _valid_point(frame, destination, support_adapter=support_adapter) or destination.mode != 'ground':
        return 'botanical_flight_supported_ground_required'
    return None if _clear(frame, destination, support_adapter=support_adapter) else 'botanical_flight_landing_obstructed'

def _legacy_edge(frame, a, b, *, support_adapter=None):
    _check_support_adapter(frame, support_adapter)
    if frame.unavailable or not _valid_point(frame, a, support_adapter=support_adapter) or (not _clear(frame, b, standing=False, support_adapter=support_adapter)):
        return None
    dx, dy, dz = (b.x - a.x, b.y - a.y, b.height_feet - a.height_feet)
    if dz:
        if dx or dy or abs(dz) != 5:
            return None
        if not _clear(frame, b, bottom=min(a.height_feet, b.height_feet), top=max(a.height_feet, b.height_feet) + frame.actor.body_feet, standing=False, support_adapter=support_adapter):
            return None
        kind, facing = ('vertical', None)
    else:
        if max(abs(dx), abs(dy)) != 1:
            return None
        if dx and dy:
            try:
                corners = (_point(frame, a.x + dx, a.y, a.height_feet, support_adapter=support_adapter), _point(frame, a.x, a.y + dy, a.height_feet, support_adapter=support_adapter))
            except ValueError:
                return None
            if any((not _clear(frame, corner, standing=False, support_adapter=support_adapter) for corner in corners)):
                return None
        kind = 'planar'
        facing = next((f for sx, sy, _, f in NEIGHBOR_STEPS if (sx, sy) == (dx, dy)))
    creature_hard = any((other.side != frame.actor.side and other.size != 'tiny' for other in _contacts(frame, b, b.height_feet, b.height_feet + frame.actor.body_feet)))
    cost = 1.0 + int(creature_hard or (b.mode == 'ground' and (b.x, b.y) in frame.floor_difficult and (support_adapter is None or b.height_feet == _support(frame.context, frame.actor, b.x, b.y))))
    return FlightEdge(a, b, kind, facing, cost)

def _legacy_neighbors(frame, a, *, support_adapter=None):
    _check_support_adapter(frame, support_adapter)
    for dx, dy, _, _ in NEIGHBOR_STEPS:
        try:
            point = _point(frame, a.x + dx, a.y + dy, a.height_feet, support_adapter=support_adapter)
        except ValueError:
            continue
        edge = _edge(frame, a, point, support_adapter=support_adapter)
        if edge is not None:
            yield edge
    for dz in (-5, 5):
        if a.height_feet + dz < 0:
            continue
        point = _point(frame, a.x, a.y, a.height_feet + dz, support_adapter=support_adapter)
        edge = _edge(frame, a, point, support_adapter=support_adapter)
        if edge is not None:
            yield edge

def _legacy_flight_reachable(frame: BotanicalFlightFrame, budget_squares: float, *, ground_allowance_squares: float | None=None, support_adapter=None) -> dict[FlightWaypoint, FlightRoute]:
    """Use allowances after the same actual spent distance, without resetting.

    Root's runtime caller always supplies remaining actual walking allowance.
    None retains the held v1 pure-call behavior, not runtime mode certification.
    """
    _check_support_adapter(frame, support_adapter)
    budget = _budget(budget_squares)
    ground = None if ground_allowance_squares is None else _budget(ground_allowance_squares)
    if frame.unavailable:
        return {}
    if support_adapter is not None and (not _clear(frame, frame.start, standing=False, support_adapter=support_adapter)):
        return {}
    start, best, parent = (frame.start, {frame.start: 0.0}, {})
    heap = [(0.0, start)]
    while heap:
        cost, point = heapq.heappop(heap)
        if cost > best[point] + _EPS:
            continue
        for edge in _neighbors(frame, point, support_adapter=support_adapter):
            value = cost + edge.cost
            if value <= _allowance(edge, budget, ground) + _EPS and value < best.get(edge.end, math.inf) - _EPS:
                best[edge.end], parent[edge.end] = (value, edge)
                heapq.heappush(heap, (value, edge.end))
    routes = {}
    for point in sorted(best):
        path, edges = ([point], [])
        while path[-1] in parent:
            edge = parent[path[-1]]
            path.append(edge.start)
            edges.append(edge)
        if _clear(frame, point, support_adapter=support_adapter):
            routes[point] = _route(frame, reversed(path), reversed(edges))
    return routes

def _legacy_flight_legal_prefix(frame: BotanicalFlightFrame, route: FlightRoute, budget_squares: float, *, ground_allowance_squares: float | None=None, support_adapter=None) -> FlightPrefix:
    _check_support_adapter(frame, support_adapter)
    budget = _budget(budget_squares)
    ground = None if ground_allowance_squares is None else _budget(ground_allowance_squares)
    if frame.unavailable or not isinstance(route, FlightRoute) or route.actor_id != frame.actor.id or (route.context != frame.context) or (route.movement_kind != frame.movement_kind) or (not route.path) or (route.path[0] != frame.start):
        return FlightPrefix(0, 0.0, None)
    if support_adapter is not None and (not _clear(frame, frame.start, standing=False, support_adapter=support_adapter)):
        return FlightPrefix(0, 0.0, None)
    edges, cost, last = ([], 0.0, 0)
    for index, (a, b) in enumerate(zip(route.path, route.path[1:]), 1):
        edge = _edge(frame, a, b, support_adapter=support_adapter)
        if edge is None or cost + edge.cost > _allowance(edge, budget, ground) + _EPS:
            break
        edges.append(edge)
        cost += edge.cost
        if _clear(frame, b, support_adapter=support_adapter):
            last = index
    if not last:
        return FlightPrefix(0, 0.0, None)
    checked = _route(frame, route.path[:last + 1], edges[:last])
    return FlightPrefix(last, checked.cost, checked)


def _pure_integer_tuple(value, length):
    return type(value) is tuple and len(value) == length and all(type(part) is int for part in value)


def _pure_waypoint(value):
    return (type(value) is FlightWaypoint and type(value.x) is int and type(value.y) is int
        and type(value.height_feet) is int and type(value.mode) is str)


def _pure_body(value):
    return (type(value) is FlightBody and type(value.id) is str
        and all(type(getattr(value, name)) is int for name in
            ('x', 'y', 'width', 'height', 'foot_feet', 'body_feet'))
        and type(value.side) is str and type(value.size) is str and type(value.incapacitated) is bool)


def _pure_context(value):
    return (type(value) is FlightContext and type(value.encounter_id) is str and type(value.location) is str
        and type(value.width) is int and type(value.height) is int
        and type(value.surfaces) is tuple and all(_pure_integer_tuple(row, 3) for row in value.surfaces)
        and type(value.walls) is frozenset and all(_pure_integer_tuple(row, 2) for row in value.walls)
        and (value.ceiling_feet is None or type(value.ceiling_feet) is int))


def _pure_frame_tops(frame, adapter):
    """Scalar forecast inputs only, constructed after the full actual entry guard.

    None selects the original checked implementation. This local tuple never
    grants access to a public entry or a physical consumer.
    """
    from game_botanical_object_support import ObjectSupportRef
    if (type(frame) is not BotanicalFlightFrame or not _pure_context(frame.context)
            or not _pure_body(frame.actor) or not _pure_waypoint(frame.start)
            or type(frame.bodies) is not tuple or not all(_pure_body(body) for body in frame.bodies)
            or type(frame.floor_difficult) is not frozenset
            or not all(_pure_integer_tuple(row, 2) for row in frame.floor_difficult)
            or frame.source is not None and type(frame.source) is not CheckedFlySource
            or type(frame.movement_kind) is not str or type(frame.unavailable) is not bool
            or type(adapter.tops) is not tuple):
        return None
    rows=[]
    for row in adapter.tops:
        if (type(row) is not tuple or len(row) != 3 or type(row[0]) is not int
                or type(row[1]) is not int or type(row[2]) is not ObjectSupportRef
                or type(row[2].top_feet) is not int):
            return None
        rows.append((row[0],row[1],row[2].top_feet))
    return frozenset(rows)


def _pure_route_input(route):
    return (type(route) is FlightRoute and type(route.actor_id) is str and _pure_context(route.context)
        and type(route.movement_kind) is str and type(route.cost) in (int,float)
        and type(route.path) is tuple and all(_pure_waypoint(point) for point in route.path)
        and type(route.edges) is tuple and all(type(edge) is FlightEdge
            and _pure_waypoint(edge.start) and _pure_waypoint(edge.end)
            and type(edge.kind) is str and (edge.facing is None or type(edge.facing) is str)
            and type(edge.cost) in (int,float) for edge in route.edges))


def _pure_ground_point(point, terrain, tops):
    return point.height_feet == terrain or (point.x,point.y,point.height_feet) in tops


def _pure_valid_point(frame, point, *, tops):
    if not isinstance(point, FlightWaypoint) or point.mode not in ('ground', 'flight') or any((type(v) is not int or v < 0 for v in (point.x, point.y, point.height_feet))) or point.height_feet % 5:
        return False
    try:
        support = _support(frame.context, frame.actor, point.x, point.y)
    except ValueError:
        return False
    return _pure_ground_point(point, support, tops) if point.mode == 'ground' else point.height_feet > support

def _pure_clear(frame, point, *, bottom=None, top=None, standing=True, tops):
    if not isinstance(point, FlightWaypoint) or point.mode not in ('ground', 'flight') or any((type(v) is not int or v < 0 for v in (point.x, point.y, point.height_feet))) or point.height_feet % 5:
        return False
    try:
        support = _support(frame.context, frame.actor, point.x, point.y)
    except ValueError:
        return False
    if not (_pure_ground_point(point, support, tops) if point.mode == 'ground' else point.height_feet > support):
        return False
    low = point.height_feet if bottom is None else bottom
    high = point.height_feet + frame.actor.body_feet if top is None else top
    if low < support:
        return False
    if frame.context.ceiling_feet is not None and high > frame.context.ceiling_feet:
        return False
    contacts = _contacts(frame, point, low, high)
    if any((b.side == 'scenery' for b in contacts)):
        return False
    return not contacts if standing else all((_can_pass(frame.actor, b) for b in contacts))

def _pure_point(frame, x, y, feet, *, tops):
    support = _support(frame.context, frame.actor, x, y)
    point = FlightWaypoint(x, y, feet, 'flight')
    return FlightWaypoint(x, y, feet, 'ground' if _pure_ground_point(point, support, tops) else 'flight')

def _pure_landing_reason(frame: BotanicalFlightFrame, destination: FlightWaypoint, *, tops) -> str | None:
    if not _pure_valid_point(frame, destination, tops=tops) or destination.mode != 'ground':
        return 'botanical_flight_supported_ground_required'
    return None if _pure_clear(frame, destination, tops=tops) else 'botanical_flight_landing_obstructed'

def _pure_edge(frame, a, b, *, tops):
    if frame.unavailable or not _pure_valid_point(frame, a, tops=tops) or (not _pure_clear(frame, b, standing=False, tops=tops)):
        return None
    dx, dy, dz = (b.x - a.x, b.y - a.y, b.height_feet - a.height_feet)
    if dz:
        if dx or dy or abs(dz) != 5:
            return None
        if not _pure_clear(frame, b, bottom=min(a.height_feet, b.height_feet), top=max(a.height_feet, b.height_feet) + frame.actor.body_feet, standing=False, tops=tops):
            return None
        kind, facing = ('vertical', None)
    else:
        if max(abs(dx), abs(dy)) != 1:
            return None
        if dx and dy:
            try:
                corners = (_pure_point(frame, a.x + dx, a.y, a.height_feet, tops=tops), _pure_point(frame, a.x, a.y + dy, a.height_feet, tops=tops))
            except ValueError:
                return None
            if any((not _pure_clear(frame, corner, standing=False, tops=tops) for corner in corners)):
                return None
        kind = 'planar'
        facing = _FACING_BY_DELTA[(dx, dy)]
    creature_hard = any((other.side != frame.actor.side and other.size != 'tiny' for other in _contacts(frame, b, b.height_feet, b.height_feet + frame.actor.body_feet)))
    cost = 1.0 + int(creature_hard or (b.mode == 'ground' and (b.x, b.y) in frame.floor_difficult and (b.height_feet == _support(frame.context, frame.actor, b.x, b.y))))
    return FlightEdge(a, b, kind, facing, cost)

def _pure_neighbors(frame, a, *, tops):
    for dx, dy, _, _ in NEIGHBOR_STEPS:
        try:
            point = _pure_point(frame, a.x + dx, a.y + dy, a.height_feet, tops=tops)
        except ValueError:
            continue
        edge = _pure_edge(frame, a, point, tops=tops)
        if edge is not None:
            yield edge
    for dz in (-5, 5):
        if a.height_feet + dz < 0:
            continue
        point = _pure_point(frame, a.x, a.y, a.height_feet + dz, tops=tops)
        edge = _pure_edge(frame, a, point, tops=tops)
        if edge is not None:
            yield edge

def _pure_flight_reachable(frame: BotanicalFlightFrame, budget_squares: float, *, ground_allowance_squares: float | None=None, tops) -> dict[FlightWaypoint, FlightRoute]:
    """Use allowances after the same actual spent distance, without resetting.

    Root's runtime caller always supplies remaining actual walking allowance.
    None retains the held v1 pure-call behavior, not runtime mode certification.
    """
    budget = _budget(budget_squares)
    ground = None if ground_allowance_squares is None else _budget(ground_allowance_squares)
    if frame.unavailable:
        return {}
    if not _pure_clear(frame, frame.start, standing=False, tops=tops):
        return {}

    actor = frame.actor
    aw, ah, abody = actor.width, actor.height, actor.body_feet
    actor_side = actor.side
    actor_size_idx = _SIZE_INDEX[actor.size]
    context = frame.context
    walls = context.walls
    ceiling = context.ceiling_feet
    supports = _supports(context.surfaces)
    floor_difficult = frame.floor_difficult
    # Pre-unpack static body tuples for fast C-level inner-loop intersection.
    body_rows = tuple(
        (
            b.x, b.y, b.x + b.width, b.y + b.height,
            b.foot_feet, b.foot_feet + b.body_feet,
            b.side == 'scenery',
            b.side == actor_side or b.incapacitated or b.size == 'tiny'
            or abs(actor_size_idx - _SIZE_INDEX[b.size]) >= 2,
            b.side != actor_side and b.size != 'tiny',
        )
        for b in frame.bodies
    )

    unit_1x1 = aw == 1 and ah == 1
    support_cache: dict[tuple[int, int], int | None] = {}

    def get_support(x: int, y: int) -> int | None:
        pt = (x, y)
        res = support_cache.get(pt, -1)
        if res != -1:
            return res
        if unit_1x1:
            val = None if pt in walls else supports.get(pt)
            support_cache[pt] = val
            return val
        cells = _cells(actor, x, y)
        if cells & walls or not cells <= supports.keys():
            support_cache[pt] = None
            return None
        heights = {supports[c] for c in cells}
        val = heights.pop() if len(heights) == 1 else None
        support_cache[pt] = val
        return val

    # Per-call cache for (x, y, feet) -> (waypoint, passable_clear, standing_clear, creature_hard) or None if invalid/blocked.
    cell_cache: dict[tuple[int, int, int], tuple | None] = {}

    def eval_cell(x: int, y: int, feet: int):
        key = (x, y, feet)
        hit = cell_cache.get(key, False)
        if hit is not False:
            return hit
        if x < 0 or y < 0 or feet < 0 or feet % 5:
            cell_cache[key] = None
            return None
        sup = get_support(x, y)
        if sup is None:
            cell_cache[key] = None
            return None
        if feet < sup:
            cell_cache[key] = None
            return None
        high = feet + abody
        if ceiling is not None and high > ceiling:
            cell_cache[key] = None
            return None
        is_ground = feet == sup or key in tops
        mode = 'ground' if is_ground else 'flight'
        px2, py2 = x + aw, y + ah
        passable = True
        standing = True
        creature_hard = False
        for bx, by, bx2, by2, bfoot, btop, is_scenery, can_pass, is_hard in body_rows:
            if x < bx2 and bx < px2 and y < by2 and by < py2 and (feet if feet > bfoot else bfoot) < (high if high < btop else btop):
                standing = False
                if is_scenery or not can_pass:
                    passable = False
                    break
                if is_hard:
                    creature_hard = True
        if not passable:
            cell_cache[key] = None
            return None
        wp = FlightWaypoint(x, y, feet, mode)
        entry = (wp, standing, creature_hard, sup)
        cell_cache[key] = entry
        return entry

    def vertical_clear(x: int, y: int, low: int, high: int) -> bool:
        if ceiling is not None and high > ceiling:
            return False
        px2, py2 = x + aw, y + ah
        for bx, by, bx2, by2, bfoot, btop, is_scenery, can_pass, _ in body_rows:
            if x < bx2 and bx < px2 and y < by2 and by < py2 and (low if low > bfoot else bfoot) < (high if high < btop else btop):
                if is_scenery or not can_pass:
                    return False
        return True

    start, best, parent = (frame.start, {frame.start: 0.0}, {})
    heap = [(0.0, start)]
    while heap:
        cost, point = heapq.heappop(heap)
        if cost > best[point] + _EPS:
            continue
        ax, ay, afeet, amode = point.x, point.y, point.height_feet, point.mode
        # Planar neighbors
        for dx, dy, _, facing in NEIGHBOR_STEPS:
            nx, ny = ax + dx, ay + dy
            dest = eval_cell(nx, ny, afeet)
            if dest is None:
                continue
            if dx and dy:
                if eval_cell(ax + dx, ay, afeet) is None or eval_cell(ax, ay + dy, afeet) is None:
                    continue
            wp, _, creature_hard, sup = dest
            ec = 1.0 + int(creature_hard or (wp.mode == 'ground' and (nx, ny) in floor_difficult and afeet == sup))
            limit = ground if (ground is not None and amode == 'ground' and wp.mode == 'ground') else budget
            value = cost + ec
            if value <= limit + _EPS and value < best.get(wp, math.inf) - _EPS:
                best[wp] = value
                parent[wp] = FlightEdge(point, wp, 'planar', facing, ec)
                heapq.heappush(heap, (value, wp))
        # Vertical neighbors
        for dz in (-5, 5):
            nfeet = afeet + dz
            if nfeet < 0:
                continue
            dest = eval_cell(ax, ay, nfeet)
            if dest is None:
                continue
            vlow = afeet if afeet < nfeet else nfeet
            vhigh = (afeet if afeet > nfeet else nfeet) + abody
            if not vertical_clear(ax, ay, vlow, vhigh):
                continue
            wp, _, creature_hard, sup = dest
            ec = 1.0 + int(creature_hard or (wp.mode == 'ground' and (ax, ay) in floor_difficult and nfeet == sup))
            value = cost + ec
            if value <= budget + _EPS and value < best.get(wp, math.inf) - _EPS:
                best[wp] = value
                parent[wp] = FlightEdge(point, wp, 'vertical', None, ec)
                heapq.heappush(heap, (value, wp))
    routes = {}
    for point in sorted(best):
        entry = eval_cell(point.x, point.y, point.height_feet)
        if entry is None or not entry[1]:
            continue
        path, edges = ([point], [])
        while path[-1] in parent:
            edge = parent[path[-1]]
            path.append(edge.start)
            edges.append(edge)
        routes[point] = _route(frame, reversed(path), reversed(edges))
    return routes

def _pure_flight_legal_prefix(frame: BotanicalFlightFrame, route: FlightRoute, budget_squares: float, *, ground_allowance_squares: float | None=None, tops) -> FlightPrefix:
    budget = _budget(budget_squares)
    ground = None if ground_allowance_squares is None else _budget(ground_allowance_squares)
    if frame.unavailable or not isinstance(route, FlightRoute) or route.actor_id != frame.actor.id or (route.context != frame.context) or (route.movement_kind != frame.movement_kind) or (not route.path) or (route.path[0] != frame.start):
        return FlightPrefix(0, 0.0, None)
    if not _pure_clear(frame, frame.start, standing=False, tops=tops):
        return FlightPrefix(0, 0.0, None)
    edges, cost, last = ([], 0.0, 0)
    for index, (a, b) in enumerate(zip(route.path, route.path[1:]), 1):
        edge = _pure_edge(frame, a, b, tops=tops)
        if edge is None or cost + edge.cost > _allowance(edge, budget, ground) + _EPS:
            break
        edges.append(edge)
        cost += edge.cost
        if _pure_clear(frame, b, tops=tops):
            last = index
    if not last:
        return FlightPrefix(0, 0.0, None)
    checked = _route(frame, route.path[:last + 1], edges[:last])
    return FlightPrefix(last, checked.cost, checked)

def _valid_point(frame, point, *, support_adapter=None):
    """Actual entry/return proof; exact immutable geometry stays inside this call."""
    _check_support_adapter(frame, support_adapter)
    try:
        tops = None if support_adapter is None else _pure_frame_tops(frame, support_adapter)
        if tops is not None and (_pure_waypoint(point)):
            return _pure_valid_point(frame, point, tops=tops)
        return _legacy_valid_point(frame, point, support_adapter=support_adapter)
    finally:
        _check_support_adapter(frame, support_adapter)


def _clear(frame, point, *, bottom=None, top=None, standing=True, support_adapter=None):
    """Actual entry/return proof; exact immutable geometry stays inside this call."""
    _check_support_adapter(frame, support_adapter)
    try:
        tops = None if support_adapter is None else _pure_frame_tops(frame, support_adapter)
        if tops is not None and (_pure_waypoint(point) and (bottom is None or type(bottom) in (int,float)) and (top is None or type(top) in (int,float)) and type(standing) is bool):
            return _pure_clear(frame, point, bottom=bottom, top=top, standing=standing, tops=tops)
        return _legacy_clear(frame, point, bottom=bottom, top=top, standing=standing, support_adapter=support_adapter)
    finally:
        _check_support_adapter(frame, support_adapter)


def _point(frame, x, y, feet, *, support_adapter=None):
    """Actual entry/return proof; exact immutable geometry stays inside this call."""
    _check_support_adapter(frame, support_adapter)
    try:
        tops = None if support_adapter is None else _pure_frame_tops(frame, support_adapter)
        if tops is not None and (type(x) is int and type(y) is int and type(feet) is int):
            return _pure_point(frame, x, y, feet, tops=tops)
        return _legacy_point(frame, x, y, feet, support_adapter=support_adapter)
    finally:
        _check_support_adapter(frame, support_adapter)


def landing_reason(frame: BotanicalFlightFrame, destination: FlightWaypoint, *, support_adapter=None) -> str | None:
    """Actual entry/return proof; exact immutable geometry stays inside this call."""
    _check_support_adapter(frame, support_adapter)
    try:
        tops = None if support_adapter is None else _pure_frame_tops(frame, support_adapter)
        if tops is not None and (_pure_waypoint(destination)):
            return _pure_landing_reason(frame, destination, tops=tops)
        return _legacy_landing_reason(frame, destination, support_adapter=support_adapter)
    finally:
        _check_support_adapter(frame, support_adapter)


def _edge(frame, a, b, *, support_adapter=None):
    """Actual entry/return proof; exact immutable geometry stays inside this call."""
    _check_support_adapter(frame, support_adapter)
    try:
        tops = None if support_adapter is None else _pure_frame_tops(frame, support_adapter)
        if tops is not None and (_pure_waypoint(a) and _pure_waypoint(b)):
            return _pure_edge(frame, a, b, tops=tops)
        return _legacy_edge(frame, a, b, support_adapter=support_adapter)
    finally:
        _check_support_adapter(frame, support_adapter)


def flight_reachable(frame: BotanicalFlightFrame, budget_squares: float, *, ground_allowance_squares: float | None=None, support_adapter=None) -> dict[FlightWaypoint, FlightRoute]:
    """Actual entry/return proof; exact immutable geometry stays inside this call."""
    _check_support_adapter(frame, support_adapter)
    try:
        tops = None if support_adapter is None else _pure_frame_tops(frame, support_adapter)
        if tops is not None and (type(budget_squares) in (int,float) and (ground_allowance_squares is None or type(ground_allowance_squares) in (int,float))):
            return _pure_flight_reachable(frame, budget_squares, ground_allowance_squares=ground_allowance_squares, tops=tops)
        return _legacy_flight_reachable(frame, budget_squares, ground_allowance_squares=ground_allowance_squares, support_adapter=support_adapter)
    finally:
        _check_support_adapter(frame, support_adapter)


def flight_legal_prefix(frame: BotanicalFlightFrame, route: FlightRoute, budget_squares: float, *, ground_allowance_squares: float | None=None, support_adapter=None) -> FlightPrefix:
    """Actual entry/return proof; exact immutable geometry stays inside this call."""
    _check_support_adapter(frame, support_adapter)
    try:
        tops = None if support_adapter is None else _pure_frame_tops(frame, support_adapter)
        if tops is not None and (_pure_route_input(route) and type(budget_squares) in (int,float) and (ground_allowance_squares is None or type(ground_allowance_squares) in (int,float))):
            return _pure_flight_legal_prefix(frame, route, budget_squares, ground_allowance_squares=ground_allowance_squares, tops=tops)
        return _legacy_flight_legal_prefix(frame, route, budget_squares, ground_allowance_squares=ground_allowance_squares, support_adapter=support_adapter)
    finally:
        _check_support_adapter(frame, support_adapter)


def _neighbors(frame, a, *, support_adapter=None):
    """A public generator rechecks every external resume and delivered edge."""
    _check_support_adapter(frame, support_adapter)
    try:
        tops = None if support_adapter is None else _pure_frame_tops(frame, support_adapter)
        iterator = (_pure_neighbors(frame, a, tops=tops) if tops is not None and _pure_waypoint(a)
            else _legacy_neighbors(frame, a, support_adapter=support_adapter))
        while True:
            _check_support_adapter(frame, support_adapter)
            try:
                edge = next(iterator)
            except StopIteration:
                return
            _check_support_adapter(frame, support_adapter)
            yield edge
    finally:
        _check_support_adapter(frame, support_adapter)
