from __future__ import annotations

from ai import is_adjacent
from grid import Grid
from pathfinding import MELEE_RANGE_STEPS, dijkstra_reachable, in_step_range


def test_diagonal_does_not_cut_blocked_corner() -> None:
    grid = Grid(5, 5)
    start = (0, 0)
    wall = {(1, 0)}
    reached = dijkstra_reachable(grid, start, 1.5, wall)
    assert (1, 1) not in reached
    assert (0, 1) in reached


def test_move_range_is_path_cost_not_chebyshev_through_wall() -> None:
    grid = Grid(15, 15)
    start = (5, 4)
    wall = {(3, 2), (4, 2), (5, 2)}
    reached = dijkstra_reachable(grid, start, 3.0, wall)
    assert (5, 2) not in reached
    # Chebyshev radius 3 would include (5, 1) through the wall.
    assert (5, 1) not in reached
    assert (6, 2) in reached
    path = reached[(6, 2)].path
    assert (5, 2) not in path


def test_move_range_wraps_around_partial_wall() -> None:
    grid = Grid(15, 15)
    start = (7, 10)
    wall = {(x, 7) for x in range(5, 15)}
    reached = dijkstra_reachable(grid, start, 8.0, wall)
    assert all(not (x >= 5 and y == 7) for (x, y) in reached)
    assert (4, 7) in reached
    assert (4, 6) in reached
    # Wrapping around the wall re-enters the far row within Euclidean cost 8.
    assert (6, 6) in reached
    assert (7, 6) not in reached  # 3*sqrt(2) + 1 + 3 = 8.24 > 8.0


def test_full_wall_cuts_flood_fill() -> None:
    grid = Grid(15, 15)
    start = (7, 12)
    wall = {(x, 8) for x in range(15)}
    reached = dijkstra_reachable(grid, start, 5.0, wall)
    assert all(y > 8 for (_x, y) in reached)


def test_occupied_tile_is_not_standable() -> None:
    grid = Grid(7, 7)
    start = (3, 3)
    occupied = {(3, 2)}
    reached = dijkstra_reachable(grid, start, 4.0, occupied)
    assert (3, 2) not in reached
    assert (3, 1) in reached
    assert (3, 2) not in reached[(3, 1)].path


def test_melee_does_not_cut_corner_through_scenery() -> None:
    grid = Grid(8, 8)
    origin = (5, 5)
    enemy = (6, 4)
    bush = {(6, 5)}
    assert not is_adjacent(grid, origin, enemy, bush)
    assert not in_step_range(grid, origin, enemy, MELEE_RANGE_STEPS, bush)


def test_melee_orthogonal_with_adjacent_bush_still_works() -> None:
    grid = Grid(8, 8)
    origin = (5, 5)
    enemy = (5, 4)
    bush = {(6, 5)}
    assert is_adjacent(grid, origin, enemy, bush)


def test_melee_does_not_reach_through_wall_gap_of_two() -> None:
    grid = Grid(8, 8)
    origin = (3, 5)
    enemy = (3, 3)
    wall = {(3, 4)}
    assert not is_adjacent(grid, origin, enemy, wall)
