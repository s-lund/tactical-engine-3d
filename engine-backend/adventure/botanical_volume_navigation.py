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
    _height, _link, _swept, navigation_context)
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
            or abs(_SIZES.index(frame.actor.size) - _SIZES.index(other.size)) >= 2)


def _legal(frame, cell, *, standing):
    try:
        feet = _height(frame.context, _navigation_body(frame.actor), cell)
        if frame.context.ceiling_feet is not None and feet + frame.actor.body_feet > frame.context.ceiling_feet:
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
    body = _navigation_body(actor)
    try:
        b = _height(frame.context, body, end)
        if frame.context.ceiling_feet is not None and b + actor.body_feet > frame.context.ceiling_feet:
            return None
        end_contacts = _contacts(frame, end, foot=b)
        if frame.movement_kind == 'forced':
            if end_contacts:
                return None
        elif any(not _passable(frame, other) for other in end_contacts):
            return None
        a = _height(frame.context, body, start)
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
            link = _link(frame.context, body, start, end)
            if link is None:
                return None
            swept = _swept(body, start, end)
            if swept & frame.context.walls:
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
        facing = next(f for sx, sy, _, f in NEIGHBOR_STEPS
            if (sx, sy) == ((dx > 0) - (dx < 0), (dy > 0) - (dy < 0)))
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
    start = frame.actor.x, frame.actor.y
    best, parents, queue = {start: 0.}, {}, [(0., start)]
    while queue:
        cost, cell = heapq.heappop(queue)
        if cost > best[cell] + 1e-9:
            continue
        for edge in _neighbors(frame, cell):
            value = cost + edge.cost
            if value <= allowance + 1e-9 and value < best.get(edge.end, math.inf) - 1e-9:
                best[edge.end], parents[edge.end] = value, edge
                heapq.heappush(queue, (value, edge.end))
    result = {}
    for cell in sorted(best):
        if not _legal(frame, cell, standing=True):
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
