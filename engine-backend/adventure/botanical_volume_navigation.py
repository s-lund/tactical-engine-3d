"""Grounded movement beside real airborne bodies, without granting flight.

Moving around Other Creatures pp14–16 / Climbing pp178–179 / Speed p188,
rules/SRD_CC_v5.2.pdf; see NOTICE. All body heights and supports are the
player-approved authored geometry. Original ground/flight packets stay frozen.
"""
from __future__ import annotations

from dataclasses import dataclass
import heapq
import math

from adventure.botanical_flight import FlightBody
from adventure.botanical_runtime_bodies import runtime_body_facts
from adventure.botanical_navigation import (NavigationBody, NavigationEdge,
    BotanicalNavigationContext, BotanicalRoute, BotanicalWalkPrefix,
    _height, _link, _supports, _swept, navigation_context)
from game_botanical_creatures import botanical_climb_speed_feet
from grid import DIAGONAL_COST, NEIGHBOR_STEPS, ORTHO_COST
from srd.c1_support import thief
from srd.feature_rules import incapacitated
from srd.grapple import held_by
from srd.mastery import effective_speed


@dataclass(frozen=True, slots=True)
class VolumeGroundFrame:
    context: BotanicalNavigationContext
    actor: FlightBody
    bodies: tuple[FlightBody, ...]
    floor_difficult: frozenset[tuple[int, int]]
    climb_speed: bool
    prone: bool
    movement_kind: str
    unavailable: bool


_SIZES = ('tiny', 'small', 'medium', 'large', 'huge', 'gargantuan')
_SIZE_INDEX = {name: idx for idx, name in enumerate(_SIZES)}
_FACING_BY_DELTA = {(dx, dy): facing for dx, dy, _, facing in NEIGHBOR_STEPS}


def _navigation_body(body):
    return NavigationBody(body.id, (body.x, body.y), body.width, body.height)


def volume_ground_frame(game, actor, *, movement_kind='ordinary'):
    from game import GameSession
    if not isinstance(game, GameSession) or game.units.get(actor.id) is not actor:
        raise ValueError('Measured ground movement requires the actual arena actor.')
    if movement_kind not in ('ordinary', 'feature', 'forced'):
        raise ValueError('Unknown measured ground movement kind.')
    if actor.movement_mode != 'ground' or actor.flight_altitude_feet:
        raise ValueError('Ground movement cannot move an airborne actor.')
    if actor.dragging or held_by(actor, game.units.values()):
        raise ValueError('Measured vertical carrying requires its own released consumer.')
    from adventure.botanical_effect_volumes import actual_floor_layers
    layers = actual_floor_layers(game)
    _,actor_body,bodies = runtime_body_facts(game,actor)
    context = navigation_context(game.botanical_context, game.grid)
    if any(key != u.id for key, u in game.units.items()):
        raise ValueError('Measured ground movement requires actual roster identities.')
    return VolumeGroundFrame(context, actor_body, bodies,
        frozenset(game.difficult_terrain).union(*(cells for _, _, cells, _ in layers)),
        thief(actor) or 'spider_climb' in actor.conditions or botanical_climb_speed_feet(actor) > 0,
        'prone' in actor.conditions, movement_kind,
        movement_kind != 'forced' and (incapacitated(actor) or effective_speed(actor) <= 0))


def _cells(body, cell):
    return {(cell[0] + dx, cell[1] + dy)
            for dx in range(body.width) for dy in range(body.height)}


def _contacts(frame, cell, *, low=None, high=None, foot=None):
    actor = frame.actor
    if low is None or high is None:
        if foot is None:
            foot = _height(frame.context, _navigation_body(actor), cell)
        if low is None:
            low = foot
        if high is None:
            high = foot + actor.body_feet
    ax, ay = cell
    ax2, ay2 = ax + actor.width, ay + actor.height
    return tuple(
        b for b in frame.bodies
        if ax < b.x + b.width and b.x < ax2 and ay < b.y + b.height and b.y < ay2
        and (low if low > b.foot_feet else b.foot_feet) < (high if high < b.foot_feet + b.body_feet else b.foot_feet + b.body_feet)
    )


def _passable(frame, other):
    return (frame.actor.side == other.side or other.incapacitated or other.size == 'tiny'
            or abs(_SIZE_INDEX[frame.actor.size] - _SIZE_INDEX[other.size]) >= 2)


def _cell_height(context, actor, cell, supports=None):
    if supports is None:
        supports = _supports(context.surfaces)
    if actor.width == 1 and actor.height == 1:
        if cell in context.walls:
            raise ValueError('botanical_unsupported_navigation_body')
        height = supports.get(cell)
        if height is None:
            raise ValueError('botanical_unsupported_navigation_body')
        return height
    return _height(context, _navigation_body(actor), cell)


def _legal(frame, cell, *, standing):
    actor = frame.actor
    try:
        feet = _cell_height(frame.context, actor, cell)
        if frame.context.ceiling_feet is not None and feet + actor.body_feet > frame.context.ceiling_feet:
            return False
        contacts = _contacts(frame, cell, foot=feet)
        if standing:
            return not contacts
        if frame.movement_kind == 'forced':
            return not contacts
        return all(_passable(frame, other) for other in contacts)
    except ValueError:
        return False


def volume_ground_edge(frame, start, end):
    if frame.unavailable or start == end:
        return None
    actor = frame.actor
    context = frame.context
    supports = _supports(context.surfaces)
    try:
        b = _cell_height(context, actor, end, supports)
        if context.ceiling_feet is not None and b + actor.body_feet > context.ceiling_feet:
            return None
        end_contacts = _contacts(frame, end, foot=b)
        if frame.movement_kind == 'forced':
            if end_contacts:
                return None
        elif any(not _passable(frame, other) for other in end_contacts):
            return None
        a = _cell_height(context, actor, start, supports)
        dx, dy = end[0] - start[0], end[1] - start[1]
        link = None
        if a == b:
            if max(abs(dx), abs(dy)) != 1:
                return None
            if dx and dy and (not _legal(frame, (start[0] + dx, start[1]), standing=False)
                    or not _legal(frame, (start[0], start[1] + dy), standing=False)):
                return None
        else:
            if frame.prone or frame.movement_kind == 'forced':
                return None
            body = _navigation_body(actor)
            link = _link(context, body, start, end)
            if link is None:
                return None
            swept = _swept(body, start, end)
            if swept & context.walls:
                return None
            # Keep the released link's conservative full swept-column check,
            # but compare actual vertical solids rather than every planar cell.
            low, high = min(a, b), max(a, b) + actor.body_feet
            if any(swept & _cells(other, (other.x, other.y))
                and max(low, other.foot_feet) < min(high, other.foot_feet + other.body_feet)
                for other in frame.bodies):
                return None
        if actor.width == 1 and actor.height == 1:
            floor_hard = end in frame.floor_difficult
        else:
            floor_hard = bool(_cells(actor, end) & frame.floor_difficult)
        hard = (floor_hard
                or any(other.side != actor.side and other.size != 'tiny'
                       for other in end_contacts))
        if frame.movement_kind == 'forced':
            cost = 1.
        elif link is None:
            step = DIAGONAL_COST if (dx and dy) else ORTHO_COST
            cost = float(step * (1 + int(hard) + int(frame.prone)))
        else:
            base = link.climb_cost_feet if frame.climb_speed else link.normal_cost_feet
            cost = (base + int(hard) * (link.horizontal_feet + link.vertical_feet)) / 5
        facing = _FACING_BY_DELTA[((dx > 0) - (dx < 0), (dy > 0) - (dy < 0))]
        return NavigationEdge(start, end, facing, 'climb' if link else 'walk',
                              link.id if link else None, cost)
    except ValueError:
        return None


def _neighbors(frame, cell):
    candidates = [(cell[0] + dx, cell[1] + dy) for dx, dy, _, _ in NEIGHBOR_STEPS]
    for link in frame.context.links:
        if frame.actor.width == frame.actor.height == link.footprint:
            if cell == link.start:
                candidates.append(link.end)
            elif cell == link.end:
                candidates.append(link.start)
    for candidate in dict.fromkeys(candidates):
        if min(candidate) < 0:
            continue
        edge = volume_ground_edge(frame, cell, candidate)
        if edge:
            yield edge


def _budget(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError('Measured movement requires a finite nonnegative allowance.')
    return value


def _route(points, edges):
    return BotanicalRoute(sum(e.cost for e in edges), tuple(points),
                          tuple(e.facing for e in edges), tuple(edges))


def volume_ground_reachable(frame, allowance):
    allowance = _budget(allowance)
    if frame.unavailable:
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
    forced = frame.movement_kind == 'forced'
    prone = frame.prone
    climb_speed = frame.climb_speed
    unit_1x1 = aw == 1 and ah == 1
    body_obj = _navigation_body(actor)

    # Index matching climb links by start cell for O(1) lookup.
    links_by_cell: dict[tuple[int, int], list[tuple[tuple[int, int], object]]] = {}
    if aw == ah and not prone and not forced:
        for link in context.links:
            if link.footprint == aw:
                links_by_cell.setdefault(link.start, []).append((link.end, link))
                links_by_cell.setdefault(link.end, []).append((link.start, link))

    body_rows = tuple(
        (
            b.x, b.y, b.x + b.width, b.y + b.height,
            b.foot_feet, b.foot_feet + b.body_feet,
            b.side == actor_side or b.incapacitated or b.size == 'tiny'
            or abs(actor_size_idx - _SIZE_INDEX[b.size]) >= 2,
            b.side != actor_side and b.size != 'tiny',
        )
        for b in frame.bodies
    )

    # Per-call cache: cell -> (height, standing, creature_hard) or None if impassable/invalid.
    cell_cache: dict[tuple[int, int], tuple[int, bool, bool] | None] = {}

    def eval_cell(cell):
        hit = cell_cache.get(cell, False)
        if hit is not False:
            return hit
        cx, cy = cell
        if cx < 0 or cy < 0:
            cell_cache[cell] = None
            return None
        if unit_1x1:
            if cell in walls:
                cell_cache[cell] = None
                return None
            h = supports.get(cell)
            if h is None:
                cell_cache[cell] = None
                return None
        else:
            try:
                h = _height(context, body_obj, cell)
            except ValueError:
                cell_cache[cell] = None
                return None
        high = h + abody
        if ceiling is not None and high > ceiling:
            cell_cache[cell] = None
            return None
        px2, py2 = cx + aw, cy + ah
        standing = True
        creature_hard = False
        for bx, by, bx2, by2, bfoot, btop, can_pass, is_hard in body_rows:
            if cx < bx2 and bx < px2 and cy < by2 and by < py2 and (h if h > bfoot else bfoot) < (high if high < btop else btop):
                standing = False
                if forced or not can_pass:
                    cell_cache[cell] = None
                    return None
                if is_hard:
                    creature_hard = True
        entry = (h, standing, creature_hard)
        cell_cache[cell] = entry
        return entry

    start = actor.x, actor.y
    try:
        start_h = _cell_height(context, actor, start, supports)
    except ValueError:
        return {}
    best, parents, queue = {start: 0.}, {}, [(0., start)]
    while queue:
        cost, cell = heapq.heappop(queue)
        if cost > best[cell] + 1e-9:
            continue
        cx, cy = cell
        cur_info = eval_cell(cell)
        ah_cur = cur_info[0] if cur_info is not None else start_h
        seen_dests = None
        cell_links = links_by_cell.get(cell)
        if cell_links:
            seen_dests = set()
        for dx, dy, _, facing in NEIGHBOR_STEPS:
            nc = (cx + dx, cy + dy)
            if seen_dests is not None:
                seen_dests.add(nc)
            dest = eval_cell(nc)
            if dest is None:
                continue
            bh, _, creature_hard = dest
            if bh == ah_cur:
                if dx and dy:
                    if eval_cell((cx + dx, cy)) is None or eval_cell((cx, cy + dy)) is None:
                        continue
                floor_hard = nc in floor_difficult if unit_1x1 else bool(_cells(actor, nc) & floor_difficult)
                hard = floor_hard or creature_hard
                if forced:
                    ec = 1.
                else:
                    step = DIAGONAL_COST if (dx and dy) else ORTHO_COST
                    ec = float(step * (1 + int(hard) + int(prone)))
                value = cost + ec
                if value <= allowance + 1e-9 and value < best.get(nc, math.inf) - 1e-9:
                    best[nc], parents[nc] = value, NavigationEdge(cell, nc, facing, 'walk', None, ec)
                    heapq.heappush(queue, (value, nc))
            elif cell_links:
                # Handled by link check below (keep exact deduplicated order)
                edge = volume_ground_edge(frame, cell, nc)
                if edge is not None:
                    value = cost + edge.cost
                    if value <= allowance + 1e-9 and value < best.get(nc, math.inf) - 1e-9:
                        best[nc], parents[nc] = value, edge
                        heapq.heappush(queue, (value, nc))
        if cell_links:
            for nc, _ in cell_links:
                if nc in seen_dests or nc[0] < 0 or nc[1] < 0:
                    continue
                seen_dests.add(nc)
                edge = volume_ground_edge(frame, cell, nc)
                if edge is not None:
                    value = cost + edge.cost
                    if value <= allowance + 1e-9 and value < best.get(nc, math.inf) - 1e-9:
                        best[nc], parents[nc] = value, edge
                        heapq.heappush(queue, (value, nc))
    result = {}
    for cell in sorted(best):
        info = eval_cell(cell)
        if info is None or not info[1]:
            continue
        points, edges = [cell], []
        while points[-1] in parents:
            edge = parents[points[-1]]
            points.append(edge.start)
            edges.append(edge)
        result[cell] = _route(reversed(points), tuple(reversed(edges)))
    return result


def volume_ground_prefix(frame, path, allowance):
    allowance = _budget(allowance)
    points = tuple(path)
    if (frame.unavailable or not points or points[0] != (frame.actor.x, frame.actor.y)
            or any(not isinstance(p, (tuple, list)) or len(p) != 2
                   or any(type(n) is not int or n < 0 for n in p) for p in points)):
        return BotanicalWalkPrefix(0, 0., None)
    edges, cost, last = [], 0., 0
    for index, (a, b) in enumerate(zip(points, points[1:]), 1):
        edge = volume_ground_edge(frame, a, b)
        if edge is None or cost + edge.cost > allowance + 1e-9:
            break
        edges.append(edge)
        cost += edge.cost
        if _legal(frame, b, standing=True):
            last = index
    route = _route(points[:last + 1], edges[:last]) if last else None
    return BotanicalWalkPrefix(last, route.cost if route else 0., route)


def volume_ground_path_cost(frame, path):
    prefix = volume_ground_prefix(frame, path, 1_000_000.)
    if len(path) > 1 and prefix.last_index != len(path) - 1:
        raise ValueError('The retained measured ground path is no longer legal.')
    return prefix.cost
