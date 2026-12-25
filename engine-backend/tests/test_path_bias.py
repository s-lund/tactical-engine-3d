from __future__ import annotations

import math

from grid import DIAGONAL_COST, Grid
from pathfinding import cheapest_path, dijkstra_reachable, walk_cost


def _east_run(start: tuple[int, int], steps: int) -> list[tuple[int, int]]:
    x, y = start
    return [(x + i, y) for i in range(steps + 1)]


def _se_run(start: tuple[int, int], steps: int) -> list[tuple[int, int]]:
    x, y = start
    return [(x + i, y + i) for i in range(steps + 1)]


def test_equal_cost_straight_beats_l_shape_15x15() -> None:
    """Three east is cost 3; NE-then-SE dog-leg is also 3. Prefer the row."""
    grid = Grid(15, 15)
    start = (2, 8)
    goal = (5, 8)
    reached = dijkstra_reachable(grid, start, 6.0)
    assert reached[goal].cost == 3.0
    assert reached[goal].path == _east_run(start, 3)
    assert (3, 7) not in reached[goal].path
    assert (3, 9) not in reached[goal].path
    assert walk_cost(reached[goal].path) == 3.0


def test_equal_cost_straight_beats_l_shape_8x8() -> None:
    grid = Grid(8, 8)
    start = (1, 6)
    goal = (4, 6)
    reached = dijkstra_reachable(grid, start, 7.0)
    assert reached[goal].cost == 3.0
    assert reached[goal].path == _east_run(start, 3)
    assert (2, 5) not in reached[goal].path
    assert (2, 7) not in reached[goal].path


def test_pure_diagonal_stays_on_the_diagonal() -> None:
    grid = Grid(15, 15)
    start = (1, 1)
    goal = (5, 5)
    reached = dijkstra_reachable(grid, start, 6.0)
    assert math.isclose(reached[goal].cost, 4.0 * DIAGONAL_COST, rel_tol=1e-9)
    assert reached[goal].path == _se_run(start, 4)


def test_straight_then_one_diagonal_on_both_grids() -> None:
    """(0,0)→(4,1) cheapest is 3 + sqrt(2). Prefer E,E,E,SE over SE-first or L-shapes."""
    expected = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 1)]
    for size in (8, 15):
        grid = Grid(size, size)
        reached = dijkstra_reachable(grid, (0, 0), 6.0)
        assert math.isclose(reached[(4, 1)].cost, 3.0 + DIAGONAL_COST, rel_tol=1e-9)
        assert reached[(4, 1)].path == expected


def test_bias_does_not_raise_cost_around_a_wall() -> None:
    grid = Grid(15, 15)
    start = (5, 4)
    wall = {(3, 2), (4, 2), (5, 2)}
    reached = dijkstra_reachable(grid, start, 3.0, wall)
    path = reached[(6, 2)].path
    assert (5, 2) not in path
    assert reached[(6, 2)].cost == walk_cost(path)


def test_cheapest_path_uses_the_same_straight_bias() -> None:
    grid = Grid(15, 15)
    result = cheapest_path(grid, (2, 8), {(5, 8)})
    assert result is not None
    assert result.cost == 3.0
    assert result.path == _east_run((2, 8), 3)
