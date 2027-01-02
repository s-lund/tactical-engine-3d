"""Measured sight/cover with the approved uniform five-foot sight point.

Targets/clear path p106, Cover p16 and Areas of Effect p176,
rules/SRD_CC_v5.2.pdf; NOTICE. Solids and eye heights are authored geometry.
The existing footprint sample/cover thresholds and nonstacking policy remain.
"""
from functools import lru_cache

from adventure.botanical_flight_reach import physical_foot_height
from los import BUSH_KINDS, tile_samples
from game_botanical_support_actions import (
    scoped_sight_points as _support_sight_reader,
    scoped_obstacles as _support_obstacles_reader)


def sight_points(context, unit):
    supported = _support_sight_reader(context, unit)
    if supported is not None:
        return supported
    offset=5
    if unit.kind=='authored_object':
        from game_authored_object_measured import _projection_type, checked_projection_body
        if type(unit) is _projection_type():
            checked_projection_body(context,unit)
            offset=unit.measured_placement.target_sample_offset_feet
    height = physical_foot_height(context.geometry, unit) + offset
    return tuple((x * 5, y * 5, height)
                 for cell in unit.occupied_cells() for x, y in tile_samples(cell))


def _hits(start, end, box):
    """Intersect open solid interiors; touching a support top is legal."""
    sx, sy, sz = start
    ex, ey, ez = end
    x0, y0, z0, x1, y1, z1 = box
    # Fast conservative AABB reject (strictly outside open interior [lo, hi]).
    if ((sx <= x0 and ex <= x0) or (sx >= x1 and ex >= x1)
            or (sy <= y0 and ey <= y0) or (sy >= y1 and ey >= y1)
            or (sz <= z0 and ez <= z0) or (sz >= z1 and ez >= z1)):
        return False
    # X slab
    lo = x0 + 1e-7
    hi = x1 - 1e-7
    if hi <= lo:
        return False
    dx = ex - sx
    if -1e-12 < dx < 1e-12:
        if not (lo < sx < hi):
            return False
        low, high = 0.0, 1.0
    else:
        inv = 1.0 / dx
        t0 = (lo - sx) * inv
        t1 = (hi - sx) * inv
        if t0 > t1:
            t0, t1 = t1, t0
        low = t0 if t0 > 0.0 else 0.0
        high = t1 if t1 < 1.0 else 1.0
        if high <= low:
            return False
    # Y slab
    lo = y0 + 1e-7
    hi = y1 - 1e-7
    if hi <= lo:
        return False
    dy = ey - sy
    if -1e-12 < dy < 1e-12:
        if not (lo < sy < hi):
            return False
    else:
        inv = 1.0 / dy
        t0 = (lo - sy) * inv
        t1 = (hi - sy) * inv
        if t0 > t1:
            t0, t1 = t1, t0
        if t0 > low:
            low = t0
        if t1 < high:
            high = t1
        if high <= low:
            return False
    # Z slab
    lo = z0 + 1e-7
    hi = z1 - 1e-7
    if hi <= lo:
        return False
    dz = ez - sz
    if -1e-12 < dz < 1e-12:
        if not (lo < sz < hi):
            return False
    else:
        inv = 1.0 / dz
        t0 = (lo - sz) * inv
        t1 = (hi - sz) * inv
        if t0 > t1:
            t0, t1 = t1, t0
        if t0 > low:
            low = t0
        if t1 < high:
            high = t1
        if high <= low:
            return False
    return high > (low if low > 1e-7 else 1e-7) and low < 1.0 - 1e-7


def _boxes(cells, low, high):
    return tuple((x * 5, y * 5, low, (x + 1) * 5, (y + 1) * 5, high)
                 for x, y in sorted(cells))


def obstacles(context, observer, target, roster):
    supported = _support_obstacles_reader(context, observer, target, roster)
    if supported is not None:
        return supported
    geometry = context.geometry
    ceiling = geometry.ceiling_feet or 20
    result = [('total', _boxes(((p.x, p.y) for p in geometry.blocked_cells), 0, ceiling))]
    supports = tuple(box for p in geometry.surfaces if p.height_feet
                     for box in _boxes(((p.x, p.y),), 0, p.height_feet))
    result.append(('total', supports))
    result.extend((degree, _boxes((tuple(map(int, key.split(','))),), 0, ceiling))
                  for key, degree in observer.terrain_cover.items() if degree != 'none')
    for unit in roster:
        if unit.id == observer.id or target is not None and unit.id == target.id:
            continue
        degree = unit.cover_degree
        if degree is None:
            degree = ('none' if unit.summon_kind == 'unseen_servant'
                      else 'half' if unit.controller != 'scenery' or unit.kind == 'grain_sacks'
                      else 'none' if unit.kind in BUSH_KINDS else 'total')
        if degree == 'none':
            continue
        from game_authored_object_measured import _projection_type, checked_projection_body
        if type(unit) is _projection_type():
            physical=checked_projection_body(context,unit)
            if unit.hp<=0:
                continue
            feet,body=physical.foot_feet,physical.body_feet
            result.append((degree,_boxes(unit.occupied_cells(),feet,feet+body)))
            continue
        feet = physical_foot_height(geometry, unit)
        body = (10 if unit.summon_kind == 'steed'
                else {'giant_spider_natural': 10, 'giant_insect_centipede': 10, 'giant_insect_wasp': 10,
                      'awakened_tree_natural': 15}.get(unit.kind, 5))
        result.append((degree, _boxes(unit.occupied_cells(), feet, feet + body)))
    return tuple(result)


@lru_cache(maxsize=8192)
def _cover(sources, targets, blocks):
    best = 3
    for start in sources:
        protection = 0
        for degree, boxes in blocks:
            blocked = sum(any(_hits(start, end, b) for b in boxes) for end in targets)
            if degree == 'total':
                current = (3 if blocked == len(targets) else 2 if blocked / len(targets) >= .75
                           else 1 if blocked / len(targets) >= .5 else 0)
            else:
                current = (2 if degree == 'three_quarters' else 1) if blocked / len(targets) >= .5 else 0
            protection = max(protection, current)
        best = min(best, protection)
        if best == 0:
            break
    return ('none', 'half', 'three_quarters', 'total')[best]


def measured_cover(context, observer, target, roster):
    if observer.id == target.id:
        return 'none'
    return _cover(sight_points(context, observer), sight_points(context, target),
                  obstacles(context, observer, target, roster))


def clear_path(context, observer, target, roster):
    if observer.id == target.id:
        return True
    total = tuple(box for degree, boxes in obstacles(context, observer, target, roster)
                  if degree == 'total' for box in boxes)
    return any(not any(_hits(a, b, box) for box in total)
               for a in sight_points(context, observer) for b in sight_points(context, target))


def floor_point(context, cell):
    """A spell's tile aim denotes its declared support, not creature eye height.

    G1's measured floor targeting uses real support feet. Targets and clear
    path, p106, rules/SRD_CC_v5.2.pdf; five-foot eyes are creature sight only.
    """
    x, y = cell
    if type(x) is not int or type(y) is not int:
        raise ValueError('A measured spell point requires integer tile coordinates.')
    from adventure.botanical_navigation import _supports, _validated_arena_geometry
    surfaces, walls, _, _, _, _ = _validated_arena_geometry(context.geometry)
    supports = _supports(surfaces)
    if cell in walls:
        raise ValueError('A measured spell point requires declared support.')
    height = supports.get(cell)
    if height is None:
        raise ValueError('A measured spell point requires declared support.')
    return ((x + .5) * 5, (y + .5) * 5, height)


def floor_point_distance_feet(context, observer, cell):
    point = floor_point(context, cell)
    vertical = abs(physical_foot_height(context.geometry, observer) - point[2])
    x, y = cell
    return min(max(5 * abs(ax - x), 5 * abs(ay - y), vertical)
               for ax, ay in observer.occupied_cells())


def clear_path_to_floor(context, observer, cell, roster):
    point = floor_point(context, cell)
    total = tuple(box for degree, boxes in obstacles(context, observer, None, roster)
                  if degree == 'total' for box in boxes)
    return any(not any(_hits(start, point, box) for box in total)
               for start in sight_points(context, observer))


def measured_can_see(context, observer, target, roster):
    return _measured_can_see(context, observer, target, roster,
                             fog_target=target, fog_roster=roster)


def ground_departure_can_see(game, observer, mover, departure, roster):
    """Observe an ordinary ground route's pre-exit geometry without moving a unit."""
    x, y = departure
    probe = mover.model_copy(update={'position': mover.position.model_copy(update={'x': x, 'y': y})})
    return _departure_can_see(game, observer, mover, probe, roster)


def flight_departure_can_see(game, observer, mover, departure, roster):
    """Observe a flight edge's pre-exit position, mode, and altitude."""
    probe = game._flight_probe(mover, departure)
    return _departure_can_see(game, observer, mover, probe, roster)


def _departure_can_see(game, observer, mover, probe, roster):
    roster = tuple(roster)
    if any(game.units.get(unit.id) is not unit for unit in (observer, mover, *roster)):
        raise ValueError('departure_actual_sight_participant_required')
    # The departure probe contributes only sight geometry and inherited vision
    # conditions. Fog custody sees the actual participants and complete roster.
    return _measured_can_see(game.botanical_context, observer, probe, roster,
                             fog_target=mover, fog_roster=game.units.values())


def _measured_can_see(context, observer, target, roster, *, fog_target, fog_roster):
    if observer.id == target.id:
        return True
    if set(observer.conditions) & {'blinded', 'unconscious'}:
        return False
    if set(target.occupied_cells()).issubset(observer.unlit_cells):
        return False
    if not clear_path(context, observer, target, roster):
        return False
    if 'blindsight' not in observer.senses:
        from game_botanical_foreign_fog import context_fog_ray_tests
        fog = context_fog_ray_tests(context, fog_roster, observer=observer, target=fog_target)
        if fog and not any(not any(test(a, b) for test in fog)
                           for a in sight_points(context, observer)
                           for b in sight_points(context, target)):
            return False
    if 'faerie_fire' in target.conditions:
        return True
    from srd.epic_boons import has_truesight_to
    if 'invisible' in target.conditions and (has_truesight_to(observer, target)
                                             or 'see_invisibility' in observer.conditions):
        return True
    if any(e['spell'] == 'invisibility' for e in target.status_sources):
        return False
    if not set(target.conditions) & {'invisible', 'hidden'}:
        return True
    return (observer.id in target.revealed_to or observer.controller == 'player'
            and any(u.controller == 'player' and u.id in target.revealed_to for u in roster))
