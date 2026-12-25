"""Authored ledges and water. Climbing, rules/SRD_CC_v5.2.pdf; NOTICE."""
import math
from grid import DIAGONAL_COST, Grid
from pathfinding import dijkstra_reachable
from models import Vec3
from test_status_spells import battle
from los import cover_bonus


def test_authored_height_and_water_match_preview_and_settlement_cost():
    game,hero,enemy=battle()
    hero.position=Vec3(x=2,y=2,z=0)
    game.grid=Grid(8,8,heights=((2,1,3),))
    game.difficult_terrain={(2,2)}
    game._recompute_reachable(hero)
    path=game._reachable[(2,1)]
    assert path.cost==2.2  # 5 ft horizontal + 3 ft climbing at double cost.
    before=hero.movement_remaining
    game._apply_walk(hero,path.path,path.facings,len(path.path)-1)
    assert hero.movement_remaining==before-2.2
    game._recompute_reachable(hero)
    assert game._reachable[(2,2)].cost==3.8  # Water step + difficult vertical leg.


def test_route_chooses_cheap_level_ground_and_plain_overlay_does_not_cost():
    grid=Grid(5,5,heights=((2,2,15),))
    result=dijkstra_reachable(grid,(1,2),8,set())[(3,2)]
    assert (2,2) not in result.path and math.isclose(result.cost, 2.0 * DIAGONAL_COST, rel_tol=1e-9)
    assert Grid(5,5).climb_cost((1,1),(1,2))==0


def test_authored_cover_projection_affects_math_without_becoming_wall():
    game,hero,enemy=battle()
    hero.position=Vec3(x=7,y=10,z=0)
    enemy.position=Vec3(x=7,y=5,z=0)
    game.mechanical_cover={'7,7':'half'}
    game.to_state()
    assert cover_bonus(hero,enemy,game.units.values())==2


def test_shaft_has_no_walkable_floor_but_authored_specter_can_hover():
    game,hero,enemy=battle()
    game.void_tiles={(6,6),(6,7)}
    game._recompute_reachable(hero)
    assert (6,6) not in game._reachable and (6,7) not in game._reachable
    enemy.kind='specter'
    assert (6,6) not in game._move_layers(enemy)[0]
