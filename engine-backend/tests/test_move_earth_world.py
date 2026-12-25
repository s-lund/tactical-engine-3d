"""Spell Descriptions → Move Earth, rules/SRD_CC_v5.2.pdf p. 151. A1 authored arena scope."""

import pytest

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.move_earth import CHANGES
from models import CastAction, DecideAction, SpellSelection, Vec2, WorldDoAction, WorldSnapshot
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.spell_access import grant_selection

ROW = "loc.desecrated_row"
ARENA = "encounter.row_skeletons"


def _world():
    world = WorldSession(ir=load_adventure("hollowbeck"))
    world.location_id = ROW
    world.cleared_encounters.add(ARENA)
    caster = next(iter(world._resource_units().values()))
    caster.class_kit = "druid"
    caster.class_level = 11
    caster.spell_selection = SpellSelection(prepared=["move_earth"])
    grant_selection(caster)
    set_spell_slots(caster, 6, 1)
    return world, caster.id, f"spell-w5:move_earth:{caster.id}:"


def _reload(world):
    snapshot = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    return WorldSession(ir=world.ir, snapshot=snapshot)


def test_earth_world_persists_work_and_steps_without_refreshing_concentration():
    world, cid, prefix = _world()
    before = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=prefix + "cast:west:raise"))
    assert world.elapsed_rounds == before + 1
    assert get_spell_slots(world._resource_units()[cid], 6) == 0
    world._elapse(99)
    world = _reload(world)
    assert CHANGES not in world.equipment_state
    with pytest.raises(ValueError):
        world.apply(WorldDoAction(action_id=prefix + "next:east:trench"))
    world.apply(WorldDoAction(action_id=prefix + "wait"))
    assert world.elapsed_rounds == before + 101
    assert len(world.equipment_state[CHANGES][ARENA]) == 1
    world.apply(WorldDoAction(action_id=prefix + "next:east:trench"))
    world.apply(WorldDoAction(action_id=prefix + "wait"))
    assert world._resource_units()[cid].concentration_rounds_left == 1000
    world.apply(WorldDoAction(action_id=prefix + "end"))
    world = _reload(world)
    world._start_combat(world.ir.encounter_at(ROW))
    assert world.game.move_earth_heights[1, 5] == 10
    assert world.game.move_earth_heights[7, 5] == -10
    assert (7, 5) in world.game.difficult_terrain
    assert (1, 5) in world.game.elevation_tiles
    world._finish_combat()
    assert len(world.equipment_state[CHANGES][ARENA]) == 2
    world._start_combat(world.ir.encounter_at("loc.crypt"))
    assert not world.game.move_earth_heights
    assert not world.game.move_earth_surface


def test_world_rejects_stone_and_preserves_prior_work_on_interruption():
    world, cid, prefix = _world()
    world.location_id = "loc.crypt"
    before = world.elapsed_rounds
    with pytest.raises(ValueError):
        world.apply(WorldDoAction(action_id=prefix + "cast:west:pillar"))
    assert get_spell_slots(world._resource_units()[cid], 6) == 1
    assert world.elapsed_rounds == before
    world.location_id = ROW
    world.apply(WorldDoAction(action_id=prefix + "cast:west:pillar"))
    world.apply(WorldDoAction(action_id=prefix + "wait"))
    world.apply(WorldDoAction(action_id=prefix + "next:east:wall"))
    world._elapse(99)
    world.apply(WorldDoAction(action_id=prefix + "end"))
    world._elapse(1200)
    assert [p["preset"] for p in world.equipment_state[CHANGES][ARENA]] == ["pillar"]
    assert "move_earth" not in world._resource_units()[cid].spell_modifiers


def test_terrain_progress_crosses_arena_boundary_once():
    world, cid, prefix = _world()
    world.apply(WorldDoAction(action_id=prefix + "cast:west:lower"))
    world._elapse(98)
    world._start_combat(world.ir.encounter_at(ROW))
    world.game._tick_concentration("player")
    assert not world.game.move_earth_changes
    world.game._tick_concentration("player")
    assert world.game.move_earth_heights[1, 5] == -10
    world._finish_combat()
    world = _reload(world)
    assert world._resource_units()[cid].concentration_rounds_left == 1100
    assert len(world.equipment_state[CHANGES][ARENA]) == 1
    world._start_combat(world.ir.encounter_at(ROW))
    assert world.game.move_earth_heights[1, 5] == -10


def test_unfinished_earth_stays_at_its_original_location():
    world, _, prefix = _world()
    world.apply(WorldDoAction(action_id=prefix + "cast:west:wall"))
    world._elapse(99)
    world.location_id = "loc.crypt"
    world._start_combat(world.ir.encounter_at("loc.crypt"))
    world.game._tick_concentration("player")
    assert not world.game.move_earth_heights
    world._finish_combat()
    world = _reload(world)
    assert list(world.equipment_state[CHANGES]) == [ARENA]
    world._start_combat(world.ir.encounter_at(ROW))
    assert world.game.move_earth_heights[1, 5] == 10


def test_combat_cast_finishes_in_exploration_after_reload():
    world, cid, prefix = _world()
    world._start_combat(world.ir.encounter_at(ROW))
    game = world.game
    game.deployment_pending = game.show_deployment_zone = False
    game.active_unit_id = game.selected_unit_id = cid
    game.apply(CastAction(unit_id=cid, ability_id="move_earth", target=Vec2(x=1, y=5), confirm=True))
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="raise"))
    game._tick_concentration("player")
    world._finish_combat()
    world = _reload(world)
    assert CHANGES not in world.equipment_state
    start = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=prefix + "wait"))
    assert world.elapsed_rounds == start + 99
    assert len(world.equipment_state[CHANGES][ARENA]) == 1
    assert get_spell_slots(world._resource_units()[cid], 6) == 0
