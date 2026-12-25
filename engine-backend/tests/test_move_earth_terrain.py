"""Spell Descriptions → Move Earth, rules/SRD_CC_v5.2.pdf p. 151."""
import pytest

from game import GameSession
from game_movement import compute_move_layers
from game_spells_l4_l6.move_earth import tick_move_earth
from game_visibility import has_clear_ray, observer_sees_target
from models import Unit, Vec3
from srd.spells_l4_l6.move_earth import MOVE_EARTH_ID, complete_change, make_plan, plan_change


def _arena():
    game = GameSession()
    game.reset()
    caster = next(u for u in game.units.values() if u.controller == "player")
    caster.position = Vec3(x=1, y=1)
    game.units = {caster.id: caster}
    game.void_tiles.clear()
    game.water_tiles.clear()
    game.difficult_terrain.clear()
    game.elevation_tiles.clear()
    return game, caster


def test_earth_extent_and_shape_limits():
    assert make_plan(0, 0, "raise", 8)["delta"] == 20
    assert make_plan(0, 0, "lower", 8)["delta"] == -20
    assert len(make_plan(0, 0, "wall", 8)["tiles"]) == 8
    assert len(make_plan(0, 0, "pillar", 8)["tiles"]) == 1
    for side, delta in [(9, 5), (8, 21), (4, 11), (4, -5), (0, 0)]:
        with pytest.raises(ValueError):
            make_plan(0, 0, "raise", side, delta=delta)


def test_mixed_terrain_moves_plants_and_changes_movement_without_hurting_creatures():
    game, caster = _arena()
    with pytest.raises(ValueError):
        plan_change(game, caster, 1, 1, "raise")
    game.move_earth_surface = "clay"
    game.move_earth_materials = {(2, 1): "stone", (3, 1): "sand", (4, 1): "dirt"}
    game.water_tiles.add((2, 2))
    game.void_tiles.add((2, 3))
    game.difficult_terrain.add((4, 4))
    tree = Unit(id="tree", name="Birch", kind="birch_tree", controller="scenery",
                position=Vec3(x=3, y=1))
    game.units[tree.id] = tree
    hp = caster.hp
    complete_change(game, plan_change(game, caster, 1, 1, "raise"))
    assert tree.position.z == 10 and caster.hp == hp and caster.position.z == 0
    assert not {(2, 1), (2, 2), (2, 3)} & game.elevation_tiles
    assert (4, 1) in compute_move_layers(game, caster)[2]
    complete_change(game, plan_change(game, caster, 1, 1, "level"))
    assert tree.position.z == 0 and not game.elevation_tiles
    assert compute_move_layers(game, caster)[2] == {(4, 4)}


def test_only_marked_unstable_structure_collapses_when_undermined():
    game, caster = _arena()
    game.move_earth_surface = "sand"
    for x, name in enumerate(("stable", "unstable", "outside"), 2):
        game.units[name] = Unit(id=name, name=name, kind="cracked_menhir", controller="scenery",
                                position=Vec3(x=x, y=2 if name != "outside" else 6))
    game.move_earth_unstable = {"unstable", "outside"}
    complete_change(game, plan_change(game, caster, 2, 2, "trench"))
    assert game.units["stable"].position.z == -10
    assert game.units["outside"].position.z == 0
    assert "unstable" not in game.units
    blocked, _, difficult = compute_move_layers(game, caster)
    assert (3, 2) not in blocked and (3, 2) in difficult


def test_collapsing_occluding_structure_restores_los_and_refreshes_visibility():
    game, caster = _arena()
    caster.position = Vec3(x=1, y=2)
    foe = Unit(id="foe", name="Scout", kind="goblin_spear", controller="ai", position=Vec3(x=5, y=2))
    pillar = Unit(
        id="unstable", name="Unstable Menhir", kind="cracked_menhir",
        controller="scenery", position=Vec3(x=3, y=2),
    )
    game.units[foe.id] = foe
    game.units[pillar.id] = pillar
    game.initiative_order = [caster.id, foe.id]
    game.move_earth_surface = "sand"
    game.move_earth_unstable = {"unstable"}
    game._refresh_visibility()

    assert not has_clear_ray(caster, foe, game.units.values())
    assert not observer_sees_target(caster, foe, game.units.values())
    assert (5, 2) not in (game.visible_cells or set())
    assert foe.id not in game.visible_unit_ids

    plan = plan_change(game, caster, 2, 2, "trench")
    caster.spell_modifiers[MOVE_EARTH_ID] = {"plan": plan, "remaining": 1}
    tick_move_earth(game, caster)

    assert "unstable" not in game.units
    assert has_clear_ray(caster, foe, game.units.values())
    assert observer_sees_target(caster, foe, game.units.values())
    assert (5, 2) in (game.visible_cells or set())
    assert foe.id in game.visible_unit_ids
