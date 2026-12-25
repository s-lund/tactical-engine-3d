from __future__ import annotations

import random

from models import Cardinal, EncounterKind, Facing

ZONE_SIZE = 3
PREFERRED_SKELETON = (7, 0)
WARBAND_COUNT = 6
# Spread bins across the enemy half (not a packed 3×2). 3 along the party line,
# 2 in depth toward/away from the heroes. E/W approaches swap those axes.
SCATTER_ALONG = 3
SCATTER_DEPTH = 2
MIN_SCATTER_GAP = 2

# Sandbox default until the strategic map exists.
DEFAULT_ENCOUNTER: EncounterKind = "attacking"
DEFAULT_APPROACH: Cardinal = "S"


def deployment_origin(
    width: int,
    height: int,
    encounter: EncounterKind,
    approach: Cardinal,
) -> tuple[int, int]:
    """Top-left (min x, min y) of the 3x3 zone."""
    if width < ZONE_SIZE or height < ZONE_SIZE:
        raise ValueError("Grid too small for a 3x3 deployment zone")
    cx = (width - ZONE_SIZE) // 2
    cy = (height - ZONE_SIZE) // 2
    if encounter == "defended":
        return (cx, cy)
    if approach == "N":
        return (cx, 0)
    if approach == "S":
        return (cx, height - ZONE_SIZE)
    if approach == "W":
        return (0, cy)
    return (width - ZONE_SIZE, cy)


def deployment_tiles(origin: tuple[int, int]) -> frozenset[tuple[int, int]]:
    ox, oy = origin
    return frozenset(
        (ox + dx, oy + dy)
        for dx in range(ZONE_SIZE)
        for dy in range(ZONE_SIZE)
    )


def party_spawns(
    origin: tuple[int, int],
    encounter: EncounterKind,
    approach: Cardinal,
) -> dict[str, tuple[tuple[int, int], Facing]]:
    """Place the party on the inward-most rank, facing the fight.

    fighter → mage → cleric west-to-east on a row, or north-to-south on a
    column. The 4th hero (elf rogue) sits centered on the next rank behind
    the mage. Defended (map center) uses the middle rank facing south, rogue
    on the north rank behind them.
    """
    ox, oy = origin
    if encounter == "defended":
        y = oy + 1
        facing: Facing = "S"
        return _row(ox, y, facing, back_y=oy)
    if approach == "S":
        return _row(ox, oy, "N", back_y=oy + 1)
    if approach == "N":
        return _row(ox, oy + ZONE_SIZE - 1, "S", back_y=oy + ZONE_SIZE - 2)
    if approach == "W":
        return _column(ox + ZONE_SIZE - 1, oy, "E", back_x=ox + ZONE_SIZE - 2)
    return _column(ox, oy, "W", back_x=ox + 1)


def _row(
    x: int, y: int, facing: Facing, back_y: int
) -> dict[str, tuple[tuple[int, int], Facing]]:
    return {
        "fighter-1": ((x, y), facing),
        "mage-1": ((x + 1, y), facing),
        "cleric-1": ((x + 2, y), facing),
        "rogue-1": ((x + 1, back_y), facing),
    }


FORMATION_IDS: tuple[str, ...] = ("fighter-1", "mage-1", "cleric-1", "rogue-1")


def party_spawn_slots(
    origin: tuple[int, int],
    encounter: EncounterKind,
    approach: Cardinal,
) -> list[tuple[tuple[int, int], Facing]]:
    """Inward-most rank then the centered rear slot. First N heroes use first N tiles."""

    spawns = party_spawns(origin, encounter, approach)
    return [spawns[unit_id] for unit_id in FORMATION_IDS]


def _column(
    x: int, y: int, facing: Facing, back_x: int
) -> dict[str, tuple[tuple[int, int], Facing]]:
    return {
        "fighter-1": ((x, y), facing),
        "mage-1": ((x, y + 1), facing),
        "cleric-1": ((x, y + 2), facing),
        "rogue-1": ((back_x, y + 1), facing),
    }


def pick_skeleton_tile(
    width: int,
    height: int,
    reserved: set[tuple[int, int]],
    preferred: tuple[int, int] = PREFERRED_SKELETON,
) -> tuple[int, int]:
    """Keep the north-edge preferred tile unless it sits in the hero zone."""
    px, py = preferred
    if 0 <= px < width and 0 <= py < height and preferred not in reserved:
        return preferred
    center_x = width // 2
    candidates = [
        (x, y)
        for x in range(width)
        for y in range(height)
        if (x, y) not in reserved
    ]
    if not candidates:
        raise ValueError("No free tile for skeleton")
    candidates.sort(key=lambda tile: (tile[1], abs(tile[0] - center_x), tile[0]))
    return candidates[0]


def opposite_half_rect(
    width: int,
    height: int,
    encounter: EncounterKind,
    approach: Cardinal,
) -> tuple[int, int, int, int]:
    """Enemy spawn rectangle (x0, y0, x1, y1) exclusive of x1/y1.

    Edge approaches skip the middle row/col so the halves do not meet.
    Defended: party is centered facing south, so enemies use the south half
    they are looking at (not a hardcoded south-edge pack).
    """
    mid_x = width // 2
    mid_y = height // 2
    far_x = (width + 1) // 2
    far_y = (height + 1) // 2
    if encounter == "defended":
        return (0, far_y, width, height)
    if approach == "S":
        return (0, 0, width, mid_y)
    if approach == "N":
        return (0, far_y, width, height)
    if approach == "W":
        return (far_x, 0, width, height)
    return (0, 0, mid_x, height)


def warband_facing(encounter: EncounterKind, approach: Cardinal) -> Facing:
    """Face the party. Defended party looks south, so the south-half warband looks north."""
    if encounter == "defended":
        return "N"
    return approach


def pick_warband_tiles(
    width: int,
    height: int,
    reserved: set[tuple[int, int]],
    encounter: EncounterKind,
    approach: Cardinal,
    party_tiles: list[tuple[int, int]] | None = None,
    count: int = WARBAND_COUNT,
    rng: random.Random | None = None,
) -> list[tuple[int, int]]:
    """Scatter `count` enemies across the opposite half from the party."""
    picker = rng if rng is not None else random.Random()
    rect = opposite_half_rect(width, height, encounter, approach)
    candidates = [
        (x, y)
        for x in range(rect[0], rect[2])
        for y in range(rect[1], rect[3])
        if (x, y) not in reserved
    ]
    if len(candidates) < count:
        raise ValueError("No free tiles for enemy warband")

    bins = _scatter_bins(rect, encounter, approach, count)
    placed: list[tuple[int, int]] = []
    remaining = set(candidates)
    for bin_rect in bins:
        if len(placed) >= count:
            break
        picked = _pick_in_bin(
            remaining, bin_rect, placed, width, height, picker
        )
        if picked is None:
            continue
        placed.append(picked)
        remaining.discard(picked)

    while len(placed) < count:
        picked = _farthest_from(remaining, placed, party_tiles or [], picker)
        if picked is None:
            raise ValueError("No free tiles for enemy warband")
        placed.append(picked)
        remaining.discard(picked)

    placed.sort(key=lambda tile: _back_rank_key(tile, party_tiles or []))
    return placed


def _scatter_bins(
    rect: tuple[int, int, int, int],
    encounter: EncounterKind,
    approach: Cardinal,
    count: int,
) -> list[tuple[int, int, int, int]]:
    x0, y0, x1, y1 = rect
    ns_axis = encounter == "defended" or approach in ("N", "S")
    along = SCATTER_ALONG
    depth = SCATTER_DEPTH
    if along * depth < count:
        along = count
        depth = 1
    if ns_axis:
        x_parts = _split_range(x0, x1, along)
        y_parts = _split_range(y0, y1, depth)
        return [(xa, ya, xb, yb) for ya, yb in y_parts for xa, xb in x_parts]
    x_parts = _split_range(x0, x1, depth)
    y_parts = _split_range(y0, y1, along)
    return [(xa, ya, xb, yb) for xa, xb in x_parts for ya, yb in y_parts]


def _split_range(start: int, end: int, n: int) -> list[tuple[int, int]]:
    span = end - start
    if n <= 0 or span <= 0:
        return []
    parts: list[tuple[int, int]] = []
    for i in range(n):
        a = start + (span * i) // n
        b = start + (span * (i + 1)) // n
        if b > a:
            parts.append((a, b))
    return parts


def _chebyshev(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _pick_in_bin(
    remaining: set[tuple[int, int]],
    bin_rect: tuple[int, int, int, int],
    placed: list[tuple[int, int]],
    width: int,
    height: int,
    rng: random.Random,
) -> tuple[int, int] | None:
    x0, y0, x1, y1 = bin_rect
    in_bin = [
        tile
        for tile in remaining
        if x0 <= tile[0] < x1 and y0 <= tile[1] < y1
    ]
    if not in_bin:
        return None
    spaced = [
        tile
        for tile in in_bin
        if all(_chebyshev(tile, other) >= MIN_SCATTER_GAP for other in placed)
    ]
    pool = spaced or in_bin
    inland = [
        tile
        for tile in pool
        if 0 < tile[0] < width - 1 and 0 < tile[1] < height - 1
    ]
    pool = inland or pool
    cx = (x0 + x1 - 1) / 2.0
    cy = (y0 + y1 - 1) / 2.0
    pool.sort(
        key=lambda tile: (abs(tile[0] - cx) + abs(tile[1] - cy), tile[0], tile[1])
    )
    k = min(4, len(pool))
    return rng.choice(pool[:k])


def _farthest_from(
    remaining: set[tuple[int, int]],
    placed: list[tuple[int, int]],
    party_tiles: list[tuple[int, int]],
    rng: random.Random,
) -> tuple[int, int] | None:
    if not remaining:
        return None
    candidates = sorted(remaining)
    if not placed:
        inland = [
            tile
            for tile in candidates
            if 0 < tile[0] and 0 < tile[1]
        ]
        pool = inland or candidates
        return rng.choice(pool)

    def score(tile: tuple[int, int]) -> tuple[int, int, int, int]:
        gap = min(_chebyshev(tile, other) for other in placed)
        party_d = 0
        if party_tiles:
            px = sum(p[0] for p in party_tiles) / len(party_tiles)
            py = sum(p[1] for p in party_tiles) / len(party_tiles)
            party_d = abs(tile[0] - px) + abs(tile[1] - py)
        # Prefer spacing; mild party distance so they do not all hug the far edge.
        return (gap, min(party_d, 8), tile[0], tile[1])

    candidates.sort(key=score, reverse=True)
    k = min(3, len(candidates))
    return rng.choice(candidates[:k])


def _back_rank_key(
    tile: tuple[int, int], party_tiles: list[tuple[int, int]]
) -> tuple[float, int, int]:
    if not party_tiles:
        return (float(tile[1]), tile[0], tile[1])
    px = sum(p[0] for p in party_tiles) / len(party_tiles)
    py = sum(p[1] for p in party_tiles) / len(party_tiles)
    dist = abs(tile[0] - px) + abs(tile[1] - py)
    return (-dist, tile[0], tile[1])
