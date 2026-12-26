"""Actual measured C2 areas, SRD5.2 Areas177/Cone-Cube179/Sphere188; NOTICE.

This extends the accepted five-foot tile masks into bounded measured volumes:
floor-centered max-axis spheres, upward voxel cubes and horizontal voxel cones.
Energy probes use a boundary tolerance; the stored origin never moves. Uniform
five-foot creature sight points remain a separate observer sampling policy.
"""
from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict

from adventure.botanical_flight_reach import physical_foot_height
from adventure.botanical_sight import _hits, floor_point, obstacles, sight_points, _cover

_EPS = 1e-6
SPHERES = {'sleep': 5, 'acid_splash': 5, 'shatter': 10, 'fog_cloud': 20}
CUBES = {'faerie_fire': 20, 'thunderwave': 15}
CONES = {'color_spray', 'burning_hands', 'exhale_dragon_breath'}
SUPPORTED = frozenset(SPHERES) | frozenset(CUBES) | CONES


class ActualSpellVolume(BaseModel):
    """Immutable derivation from admitted aim, actual emitter and effective cast."""
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)
    ability_id: str
    source_id: str
    shape: Literal['sphere', 'cube', 'cone']
    origin: tuple[float, float, int]
    aim: tuple[int, int]
    extent_feet: int
    direction: tuple[float, float] = (0., 0.)
    bottom_feet: int = 0

    def includes(self, cell, feet):
        x, y = cell
        px, py = (x + .5) * 5, (y + .5) * 5
        ox, oy, oz = self.origin
        if self.shape == 'sphere':
            return max(abs(px-ox), abs(py-oy), abs(feet-oz)) <= self.extent_feet
        if self.shape == 'cube':
            width = self.extent_feet // 5
            return (self.aim[0] <= x < self.aim[0]+width
                and self.aim[1] <= y < self.aim[1]+width
                and self.bottom_feet <= feet < self.bottom_feet+self.extent_feet)
        dx, dy = self.direction
        along, across = (px-ox)*dx + (py-oy)*dy, abs((px-ox)*dy-(py-oy)*dx)
        return (0 < along <= self.extent_feet+.005
            and across <= along/2+.005 and abs(feet-oz) <= along/2+.005)


def actual_volume(game, caster, ability, aim):
    if game.units.get(caster.id) is not caster or game.botanical_context is None:
        raise ValueError('Measured area requires its actual emitter and geometry.')
    if ability.id not in SUPPORTED:
        raise ValueError('This spell requires its separately released measured area.')
    ax, ay = aim.x, aim.y
    center = floor_point(game.botanical_context, (ax, ay))
    feet = physical_foot_height(game.botanical_context.geometry, caster)
    if ability.id in SPHERES:
        radius = SPHERES[ability.id] * (ability.slot_level if ability.id == 'fog_cloud' else 1)
        return ActualSpellVolume(ability_id=ability.id, source_id=caster.id,
            shape='sphere', origin=center, aim=(ax, ay), extent_feet=radius)
    if ability.id in CUBES:
        side = CUBES[ability.id]
        origin, bottom = center, center[2]
        if ability.id == 'thunderwave':
            if not game._thunderwave_anchor(caster, ax, ay):
                raise ValueError('Thunderwave requires its actual adjacent face.')
            # Existing self-origin direction chooses the nearest side face. The
            # true point is on that face, rather than the caster tile's center.
            px, py = (caster.position.x+.5)*5, (caster.position.y+.5)*5
            origin = (float(min(max(px, ax*5), ax*5+side)),
                      float(min(max(py, ay*5), ay*5+side)), feet)
            bottom = feet
        return ActualSpellVolume(ability_id=ability.id, source_id=caster.id,
            shape='cube', origin=origin, aim=(ax, ay), extent_feet=side, bottom_feet=bottom)
    dx, dy = ax-caster.position.x, ay-caster.position.y
    length = math.hypot(dx, dy)
    if not length:
        raise ValueError('Choose a horizontal cone direction.')
    return ActualSpellVolume(ability_id=ability.id, source_id=caster.id, shape='cone',
        origin=((caster.position.x+.5)*5, (caster.position.y+.5)*5, feet),
        aim=(ax, ay), extent_feet=15, direction=(dx/length, dy/length))


def energy_blocks(game, caster, target=None):
    return tuple(box for degree, boxes in obstacles(game.botanical_context,
        caster, target, game.units.values()) if degree == 'total' for box in boxes)


def energy_reaches(volume, point, blocks):
    # Ground/support-top rays sample the legal upper side of the boundary. This
    # tiny tolerance cannot turn a below-surface ray into an above-surface one.
    origin = (*volume.origin[:2], volume.origin[2]+_EPS)
    target = (*point[:2], point[2]+_EPS)
    return not any(_hits(origin, target, box) for box in blocks)


def exposed_cells(game, caster, volume, unit, *, entire=False):
    feet = physical_foot_height(game.botanical_context.geometry, unit)
    cells = tuple(unit.occupied_cells())
    blocks = energy_blocks(game, caster, unit)
    admitted = tuple(cell for cell in cells if volume.includes(cell, feet)
        and energy_reaches(volume, ((cell[0]+.5)*5, (cell[1]+.5)*5, feet), blocks))
    return admitted if not entire or len(admitted) == len(cells) else ()


def layer_exposed(volume, cell, bottom, depth, blocks):
    """Intersect real half-open Web depth with spell energy, including its top.

    Web p174, rules/SRD_CC_v5.2.pdf. A floor paint sample is not the entire
    flammable layer. Pure boundary tangency to its excluded top cannot ignite it.
    """
    px, py = (cell[0]+.5)*5, (cell[1]+.5)*5
    ox, oy, oz = volume.origin
    if volume.shape == 'sphere':
        if max(abs(px-ox),abs(py-oy)) > volume.extent_feet:
            return False
        low, high = oz-volume.extent_feet, oz+volume.extent_feet
    elif volume.shape == 'cube':
        side = volume.extent_feet//5
        if not (volume.aim[0] <= cell[0] < volume.aim[0]+side
                and volume.aim[1] <= cell[1] < volume.aim[1]+side):
            return False
        low, high = volume.bottom_feet, volume.bottom_feet+volume.extent_feet
    else:
        dx,dy = volume.direction
        along = (px-ox)*dx+(py-oy)*dy
        across = abs((px-ox)*dy-(py-oy)*dx)
        if not (0 < along <= volume.extent_feet+.005 and across <= along/2+.005):
            return False
        low, high = oz-along/2, oz+along/2
    low, high = max(low,bottom), min(high,bottom+depth)
    if high-low <= _EPS:
        return False
    cuts = {low,high}
    # For fixed X/Y, admission changes only when a ray crosses a solid's
    # vertical boundary at its X/Y entry or exit. Probe every open interval.
    for box in blocks:
        enter, leave = 0.,1.
        for axis,start,end in ((0,ox,px),(1,oy,py)):
            if abs(end-start) < 1e-12:
                if not box[axis] < start < box[axis+3]:
                    enter,leave=1.,0.
                    break
            else:
                a,b=sorted(((box[axis]-start)/(end-start),(box[axis+3]-start)/(end-start)))
                enter,leave=max(enter,a),min(leave,b)
        if enter >= leave:
            continue
        for fraction in (enter,leave):
            if fraction > 0:
                for boundary in (box[2],box[5]):
                    height = oz+(boundary-oz-_EPS)/fraction
                    if low < height < high:
                        cuts.add(height)
    ordered=sorted(cuts)
    return any(energy_reaches(volume,(px,py,(a+b)/2),blocks)
               for a,b in zip(ordered,ordered[1:]) if b-a > _EPS)


def floor_projection(game, caster, volume):
    from models import Vec2
    blocked = {(p.x, p.y) for p in game.botanical_context.geometry.blocked_cells}
    blocks = energy_blocks(game, caster)
    return [Vec2(x=p.x, y=p.y) for p in game.botanical_context.geometry.surfaces
        if (p.x, p.y) not in blocked and volume.includes((p.x, p.y), p.height_feet)
        and energy_reaches(volume, ((p.x+.5)*5, (p.y+.5)*5, p.height_feet), blocks)]


def effect_origin_cover(game, caster, volume, target):
    """Save cover from the real effect point; no fake caster or roster mutation."""
    origin = (*volume.origin[:2], volume.origin[2]+_EPS)
    return _cover((origin,), sight_points(game.botanical_context, target),
        obstacles(game.botanical_context, caster, target, game.units.values()))


def fog_ray_test(game_context, source, area, roster):
    """Existing local caster admission; unchanged fixed-source Fog geometry."""
    volume = _fog_volume(game_context, source.id, area)
    blocks = tuple(box for degree, boxes in obstacles(game_context, source, None, roster)
                   if degree == 'total' for box in boxes)
    return _fog_ray_query(volume, blocks)


def _fog_volume(game_context, source_id, area):
    """Pure existing fixed-origin volume; source ID grants no local body."""
    if area.source_id != source_id or not 1 <= area.slot_level <= 3:
        raise ValueError('Measured Fog requires its actual source and effective rank.')
    origin = floor_point(game_context, (area.origin.x, area.origin.y))
    volume = ActualSpellVolume(ability_id='fog_cloud', source_id=source_id,
        shape='sphere', origin=origin, aim=(area.origin.x, area.origin.y),
        extent_feet=20*area.slot_level)
    return volume


def _fog_ray_query(volume, blocks):
    """Pure existing ray/energy-shadow kernel, given actual room solids."""
    ox, oy, oz = volume.origin
    r = volume.extent_feet
    bx0, by0, bz0 = ox - r, oy - r, oz - r
    bx1, by1, bz1 = ox + r, oy + r, oz + r
    bounds = (bx0, by0, bz0, bx1, by1, bz1)
    ex, ey, ez = ox, oy, oz + _EPS
    emitter = (ex, ey, ez)
    base_planes = (
        frozenset((bx0, bx1, *(box[0] for box in blocks), *(box[3] for box in blocks))),
        frozenset((by0, by1, *(box[1] for box in blocks), *(box[4] for box in blocks))),
        frozenset((bz0, bz1, *(box[2] for box in blocks), *(box[5] for box in blocks))),
    )
    normals_set = set()
    for box in blocks:
        x0, y0, z0, x1, y1, z1 = box
        corners = (
            (x0, y0, z0), (x1, y0, z0), (x0, y1, z0), (x1, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x0, y1, z1), (x1, y1, z1),
        )
        for bits in range(8):
            cx, cy, cz = corners[bits]
            ux, uy, uz = cx - ex, cy - ey, cz - ez
            for axis in range(3):
                if bits & (1 << axis):
                    continue
                ox2, oy2, oz2 = corners[bits | (1 << axis)]
                vx, vy, vz = ox2 - ex, oy2 - ey, oz2 - ez
                nx = uy * vz - uz * vy
                ny = uz * vx - ux * vz
                nz = ux * vy - uy * vx
                if nx or ny or nz:
                    normals_set.add((nx, ny, nz))
    edge_normals = tuple(normals_set)

    def obscured(a, b):
        if not _hits(a, b, bounds):
            return False
        ax, ay, az = a
        bx, by, bz = b
        dx, dy, dz = bx - ax, by - ay, bz - az
        cuts = {0.0, 1.0}
        # Partition at cloud/solid boundaries and projected solid edges. A
        # shadow changes at the plane through the real emitter and a box edge;
        # box/voxel planes alone miss narrow admitted intervals above solids.
        for axis, start, end, delta_axis in ((0, ax, bx, dx), (1, ay, by, dy), (2, az, bz, dz)):
            if -1e-12 < delta_axis < 1e-12:
                continue
            inv = 1.0 / delta_axis
            for plane in base_planes[axis]:
                t = (plane - start) * inv
                if 0.0 < t < 1.0:
                    cuts.add(t)
            lo_val, hi_val = (start, end) if start < end else (end, start)
            for plane in range(math.floor(lo_val / 5) * 5, math.ceil(hi_val / 5) * 5 + 1, 5):
                t = (plane - start) * inv
                if 0.0 < t < 1.0:
                    cuts.add(t)
        sx, sy, sz = ax - ex, ay - ey, az + _EPS - ez
        for nx, ny, nz in edge_normals:
            denom = nx * dx + ny * dy + nz * dz
            if denom >= 1e-12 or denom <= -1e-12:
                t = -(nx * sx + ny * sy + nz * sz) / denom
                if 0.0 < t < 1.0:
                    cuts.add(t)
        ordered = sorted(cuts)
        prev = ordered[0]
        for curr in ordered[1:]:
            t = (prev + curr) * 0.5
            prev = curr
            px = ax + dx * t
            py = ay + dy * t
            pz = az + dz * t
            if bx0 < px < bx1 and by0 < py < by1 and bz0 < pz < bz1:
                target = (px, py, pz + _EPS)
                blocked = False
                for box in blocks:
                    if _hits(emitter, target, box):
                        blocked = True
                        break
                if not blocked:
                    return True
        return False

    return obscured
