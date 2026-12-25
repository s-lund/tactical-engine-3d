from __future__ import annotations

import random

from deployment import (
    deployment_origin,
    deployment_tiles,
    opposite_half_rect,
    party_spawns,
    pick_warband_tiles,
    warband_facing,
)
from models import Cardinal, EncounterKind


def _assert_scattered(
    width: int,
    height: int,
    encounter: EncounterKind,
    approach: Cardinal,
    seed: int = 0,
) -> list[tuple[int, int]]:
    origin = deployment_origin(width, height, encounter, approach)
    reserved = set(deployment_tiles(origin))
    spawns = party_spawns(origin, encounter, approach)
    party = [pos for pos, _facing in spawns.values()]
    tiles = pick_warband_tiles(
        width,
        height,
        reserved,
        encounter,
        approach,
        party_tiles=party,
        count=6,
        rng=random.Random(seed),
    )
    assert len(tiles) == 6
    assert len(set(tiles)) == 6
    x0, y0, x1, y1 = opposite_half_rect(width, height, encounter, approach)
    for x, y in tiles:
        assert x0 <= x < x1 and y0 <= y < y1
        assert (x, y) not in reserved
    xs = [t[0] for t in tiles]
    ys = [t[1] for t in tiles]
    if (x1 - x0) >= (y1 - y0):
        assert max(xs) - min(xs) >= 4
        assert max(ys) - min(ys) >= 1
    else:
        assert max(ys) - min(ys) >= 4
        assert max(xs) - min(xs) >= 1
    return tiles


def test_default_south_party_places_rogue_behind_mage() -> None:
    origin = deployment_origin(15, 15, "attacking", "S")
    spawns = party_spawns(origin, "attacking", "S")
    assert spawns["fighter-1"][0] == (6, 12)
    assert spawns["mage-1"][0] == (7, 12)
    assert spawns["cleric-1"][0] == (8, 12)
    assert spawns["rogue-1"][0] == (7, 13)
    assert all(facing == "N" for _pos, facing in spawns.values())


def test_default_south_attack_scatters_on_north_half() -> None:
    tiles = _assert_scattered(15, 15, "attacking", "S", seed=0)
    assert all(y <= 6 for _x, y in tiles)
    assert any(y >= 3 for _x, y in tiles)
    assert warband_facing("attacking", "S") == "S"


def test_north_approach_scatters_on_south_half() -> None:
    tiles = _assert_scattered(15, 15, "attacking", "N", seed=1)
    assert all(y >= 8 for _x, y in tiles)
    assert warband_facing("attacking", "N") == "N"


def test_west_approach_scatters_on_east_half() -> None:
    tiles = _assert_scattered(15, 15, "attacking", "W", seed=2)
    assert all(x >= 8 for x, _y in tiles)
    assert warband_facing("attacking", "W") == "W"


def test_east_approach_scatters_on_west_half() -> None:
    tiles = _assert_scattered(15, 15, "attacking", "E", seed=3)
    assert all(x <= 6 for x, _y in tiles)
    assert warband_facing("attacking", "E") == "E"


def test_defended_scatters_on_south_half_outside_zone() -> None:
    tiles = _assert_scattered(15, 15, "defended", "S", seed=4)
    assert all(y >= 8 for _x, y in tiles)
    zone = deployment_tiles(deployment_origin(15, 15, "defended", "S"))
    assert zone.isdisjoint(tiles)
    assert warband_facing("defended", "S") == "N"


def test_scatter_not_a_packed_3x2() -> None:
    tiles = _assert_scattered(15, 15, "attacking", "S", seed=5)
    packed = {(6 + dx, 10 + dy) for dy in range(2) for dx in range(3)}
    assert set(tiles) != packed
    gaps = [
        max(abs(a[0] - b[0]), abs(a[1] - b[1]))
        for i, a in enumerate(tiles)
        for b in tiles[i + 1 :]
    ]
    assert max(gaps) >= 4
