from __future__ import annotations

from collections.abc import Iterable
from functools import lru_cache

from models import Unit, UnitKind

BUSH_KINDS: frozenset[UnitKind] = frozenset(
    {"round_shrub", "thorny_hedge", "dead_scrub", "grain_sacks"}
)
SAMPLE_INSET = 0.15
INNER_INSET = 0.05
_SAMPLES: tuple[tuple[float, float], ...] = (
    (0.5, 0.5),
    (SAMPLE_INSET, SAMPLE_INSET),
    (1.0 - SAMPLE_INSET, SAMPLE_INSET),
    (SAMPLE_INSET, 1.0 - SAMPLE_INSET),
    (1.0 - SAMPLE_INSET, 1.0 - SAMPLE_INSET),
)


def tile_samples(tile: tuple[int, int]) -> list[tuple[float, float]]:
    tx, ty = tile
    return [(tx + ox, ty + oy) for ox, oy in _SAMPLES]


def _ice_obstacles(unit: Unit):
    """Cover and Wall of Ice, rules/SRD_CC_v5.2.pdf. Include the caster's own wall."""
    for area in unit.area_effects:
        if area.ability_id == "wall_of_ice":
            from srd.spells_l4_l6.wall_of_ice import solid
            yield tuple(sorted(solid(area)))


def occluder_cells(
    units: Iterable[Unit],
    attacker_id: str,
    defender_id: str,
) -> set[tuple[int, int]]:
    """Occupied cells that can hide a target. Bushes are transparent."""
    skip = {attacker_id, defender_id}
    cells: set[tuple[int, int]] = set()
    for unit in units:
        for wall in _ice_obstacles(unit):
            cells.update(wall)
        cells.update(tuple(map(int,key.split(','))) for key,degree in unit.terrain_cover.items() if degree=='total')
        if unit.id in skip:
            continue
        if unit.kind in BUSH_KINDS and unit.cover_degree is None:
            continue
        if unit.cover_degree in {'none', 'half', 'three_quarters'} or (unit.cover_degree is None and unit.controller != 'scenery'):
            continue
        cells.update(unit.occupied_cells())
    return cells


def _apply_interposing_hand_cover(attacker: Unit, defender: Unit, degree: str) -> str:
    """Interposing Hand (Arcane Hand, rules/SRD_CC_v5.2.pdf p. 110): at least Half Cover."""
    if degree != 'none':
        return degree
    hand_meta = getattr(defender, 'spell_modifiers', {}).get('arcane_hand')
    if isinstance(hand_meta, dict) and hand_meta.get('mode') == 'interposing_hand':
        from srd.spells_l4_l6.arcane_hand import interposing_half_cover_active
        if interposing_half_cover_active(hand_meta, defender, attacker):
            return 'half'
    return degree


def cover_between(attacker: Unit, defender: Unit, units: Iterable[Unit], *, botanical_context=None) -> str:
    """Cover, rules/SRD_CC_v5.2.pdf. Grid sampling is engine presentation geometry.

    Do not stack separate objects' degrees. The attack may originate at any
    sample of the source footprint, matching existing part-visible targeting.
    """
    if botanical_context is not None:
        from adventure.botanical_sight import measured_cover
        return _apply_interposing_hand_cover(
            attacker, defender, measured_cover(botanical_context, attacker, defender, list(units))
        )
    if attacker.id == defender.id:
        return 'none'
    sources = [p for cell in attacker.occupied_cells() for p in tile_samples(cell)]
    targets = [p for cell in defender.occupied_cells() for p in tile_samples(cell)]
    obstacles = []
    obstacles.extend((degree,(tuple(map(int,key.split(','))),)) for key,degree in attacker.terrain_cover.items())
    for unit in units:
        obstacles.extend(("total", wall) for wall in _ice_obstacles(unit))
        if unit.id in {attacker.id, defender.id}:
            continue
        degree = unit.cover_degree
        if degree is None:
            degree = 'half' if unit.controller != 'scenery' or unit.kind == 'grain_sacks' else 'none' if unit.kind in BUSH_KINDS else 'total'
        if degree != 'none':
            obstacles.append((degree, tuple(sorted(unit.occupied_cells()))))
    return _apply_interposing_hand_cover(
        attacker, defender, _cover_geometry(tuple(sources), tuple(targets), tuple(obstacles))
    )


@lru_cache(maxsize=8192)
def _cover_geometry(sources, targets, obstacles):
    # Geometry-only cache: movement, footprints and declaration edits are all
    # part of the key. Resource/condition changes cannot leave stale cover.
    best = 3
    for origin in sources:
        protection = 0
        for degree, cells in obstacles:
            blocked = sum(ray_blocked(origin, target, cells) for target in targets)
            if degree == 'total':
                current = 3 if blocked == len(targets) else 2 if blocked / len(targets) >= .75 else 1 if blocked / len(targets) >= .5 else 0
            else:
                current = (2 if degree == 'three_quarters' else 1) if blocked / len(targets) >= .5 else 0
            protection = max(protection, current)
        best = min(best, protection)
        if best == 0:
            break
    return ('none', 'half', 'three_quarters', 'total')[best]


def cover_bonus(attacker: Unit, defender: Unit, units: Iterable[Unit], *, botanical_context=None) -> int:
    return {'none': 0, 'half': 2, 'three_quarters': 5, 'total': 0}[cover_between(attacker, defender, units, botanical_context=botanical_context)]


def _segment_hits_aabb(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    minx: float,
    miny: float,
    maxx: float,
    maxy: float,
) -> bool:
    """True if the open segment intersects the inclusive AABB (slab test)."""
    t0 = 0.0
    t1 = 1.0
    dx = x1 - x0
    dy = y1 - y0

    if abs(dx) < 1e-12:
        if x0 < minx or x0 > maxx:
            return False
    else:
        inv = 1.0 / dx
        tx_a = (minx - x0) * inv
        tx_b = (maxx - x0) * inv
        t_min, t_max = (tx_a, tx_b) if tx_a <= tx_b else (tx_b, tx_a)
        t0 = max(t0, t_min)
        t1 = min(t1, t_max)
        if t0 > t1:
            return False

    if abs(dy) < 1e-12:
        if y0 < miny or y0 > maxy:
            return False
    else:
        inv = 1.0 / dy
        ty_a = (miny - y0) * inv
        ty_b = (maxy - y0) * inv
        t_min, t_max = (ty_a, ty_b) if ty_a <= ty_b else (ty_b, ty_a)
        t0 = max(t0, t_min)
        t1 = min(t1, t_max)
        if t0 > t1:
            return False

    return t0 <= t1


def segment_hits_inner_cell(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    cell: tuple[int, int],
) -> bool:
    """A cell occludes only if the ray hits its inner ~90% square (corner-grazing is clear)."""
    cx, cy = cell
    return _segment_hits_aabb(
        x0,
        y0,
        x1,
        y1,
        cx + INNER_INSET,
        cy + INNER_INSET,
        cx + 1.0 - INNER_INSET,
        cy + 1.0 - INNER_INSET,
    )


def ray_blocked(
    origin: tuple[float, float],
    dest: tuple[float, float],
    occluders: set[tuple[int, int]],
) -> bool:
    x0, y0 = origin
    x1, y1 = dest
    for cell in occluders:
        if segment_hits_inner_cell(x0, y0, x1, y1, cell):
            return True
    return False


def has_los(
    origin: tuple[int, int],
    target: tuple[int, int],
    occluders: set[tuple[int, int]],
) -> bool:
    """True if any shooter-tile sample sees any target-tile sample."""
    if origin == target:
        return False
    if not occluders:
        return True
    for src in tile_samples(origin):
        for dst in tile_samples(target):
            if not ray_blocked(src, dst, occluders):
                return True
    return False
