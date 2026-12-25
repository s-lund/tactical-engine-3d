from __future__ import annotations

import math

from grid import DIAGONAL_COST, Grid
from pathfinding import dijkstra_reachable
from srd.c5_l3_spells import emanation_cells, sphere_cells


def test_diagonal_enter_costs_sqrt2_and_forms_grid_circle() -> None:
    """Euclidean Grid Circle rule: orthogonal = 1, diagonal = sqrt(2)."""
    grid = Grid(15, 15)
    start = (0, 0)
    reached_1 = dijkstra_reachable(grid, start, 1.0)
    assert (1, 0) in reached_1 and reached_1[(1, 0)].cost == 1.0
    assert (1, 1) not in reached_1  # sqrt(2) > 1.0

    reached_diag = dijkstra_reachable(grid, start, 1.5)
    assert (1, 1) in reached_diag
    assert math.isclose(reached_diag[(1, 1)].cost, DIAGONAL_COST, rel_tol=1e-9)

    far = dijkstra_reachable(grid, start, 6.0)
    assert (6, 0) in far and far[(6, 0)].cost == 6.0
    assert (4, 4) in far and math.isclose(far[(4, 4)].cost, 4.0 * DIAGONAL_COST, rel_tol=1e-9)
    # Far square corners exceed Euclidean radius 6.
    assert (5, 4) not in far
    assert (6, 6) not in far


def test_difficult_diagonal_costs_two_sqrt2() -> None:
    grid = Grid(6, 6)
    reached = dijkstra_reachable(grid, (1, 1), 3.0, difficult={(2, 2)})
    assert (2, 2) in reached
    assert math.isclose(reached[(2, 2)].cost, 2.0 * DIAGONAL_COST, rel_tol=1e-9)


def test_circular_spell_areas_exclude_far_square_corners() -> None:
    grid = Grid(15, 15)
    cells = set(sphere_cells((7, 7), 4, grid))
    assert (11, 7) in cells and (7, 11) in cells
    assert (9, 9) in cells  # hypot(2, 2) = 2.83 <= 4
    assert (10, 9) in cells  # hypot(3, 2) = 3.61 <= 4
    assert (11, 11) not in cells  # hypot(4, 4) = 5.66 > 4
    assert (10, 10) not in cells  # hypot(3, 3) = 4.24 > 4

    from models import Unit, Vec3
    caster = Unit(id="c", name="Cleric", kind="cleric", controller="player", position=Vec3(x=7, y=7))
    aura = set(emanation_cells(caster, 3, grid))
    assert (10, 7) in aura and (9, 9) in aura
    assert (10, 10) not in aura  # hypot(3, 3) = 4.24 > 3


def test_difficult_terrain_costs_two_to_enter() -> None:
    grid = Grid(8, 8)
    start = (3, 5)
    # One-tile corridor so the only path north is through the mud.
    walls = {(2, y) for y in range(8)} | {(4, y) for y in range(8)}
    mud = {(3, 4)}
    reached = dijkstra_reachable(grid, start, 2.0, walls, difficult=mud)
    assert (3, 4) in reached
    assert reached[(3, 4)].cost == 2.0
    assert (3, 3) not in reached
    reached3 = dijkstra_reachable(grid, start, 3.0, walls, difficult=mud)
    assert (3, 3) in reached3
    assert reached3[(3, 3)].cost == 3.0


def test_ally_space_is_pass_through_not_standable() -> None:
    """Moving around Other Creatures: pass allies; cannot willingly end stacked."""
    grid = Grid(7, 7)
    start = (3, 5)
    walls = {(2, y) for y in range(7)} | {(4, y) for y in range(7)}
    ally = {(3, 4)}
    reached = dijkstra_reachable(
        grid, start, 4.0, blocked=walls, no_stand=ally
    )
    assert (3, 4) not in reached
    assert (3, 3) in reached
    assert (3, 4) in reached[(3, 3)].path


def test_enemy_space_is_difficult_and_not_standable() -> None:
    grid = Grid(7, 7)
    start = (3, 5)
    walls = {(2, y) for y in range(7)} | {(4, y) for y in range(7)}
    enemy = {(3, 4)}
    reached = dijkstra_reachable(
        grid, start, 2.0, blocked=walls, no_stand=enemy, difficult=enemy
    )
    assert (3, 4) not in reached
    assert (3, 3) not in reached
    reached3 = dijkstra_reachable(
        grid, start, 3.0, blocked=walls, no_stand=enemy, difficult=enemy
    )
    assert (3, 3) in reached3
    assert reached3[(3, 3)].cost == 3.0
    assert (3, 4) in reached3[(3, 3)].path


def test_diagonal_settlement_matches_preview_cost_and_melee_reach_stays_8_way() -> None:
    from game import GameSession, _hero
    from models import MoveAction, SelectAction, SettleMoveAction, Unit, Vec2, Vec3

    game = GameSession()
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    hero = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = Unit(
        id="gob-1",
        name="Goblin",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=8, y=2, z=0),
        facing="S",
        hp=10,
        hp_max=10,
        armor_class=13,
    )
    game.units = {hero.id: hero, goblin.id: goblin}
    state = game.apply(SelectAction(unit_id=hero.id))
    route = state.reachable_routes["7,3"]
    expected_cost = 2.0 * DIAGONAL_COST
    assert math.isclose(route.cost, expected_cost, rel_tol=1e-9)
    assert (10, 10) not in {(t.x, t.y) for t in state.reachable_tiles}

    game.apply(MoveAction(unit_id=hero.id, target=Vec2(x=7, y=3)))
    settled = game.apply(SettleMoveAction())
    fighter_after = next(u for u in settled.units if u.id == hero.id)
    assert math.isclose(
        fighter_after.movement_remaining,
        hero.movement_max - expected_cost,
        abs_tol=1e-4,
    )
    # 5-ft melee reach still covers diagonal adjacent enemy at (8, 2).
    assert "gob-1" in {a.unit_id for a in settled.attackable_unit_ids}
