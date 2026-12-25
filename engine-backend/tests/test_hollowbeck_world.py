from __future__ import annotations

import pytest

from adventure.loader import load_hollowbeck
from adventure.world import WorldSession
from models import WorldDoAction
from srd.dice import ScriptedRng


def _world() -> WorldSession:
    return WorldSession(ir=load_hollowbeck(), rng=ScriptedRng([20] * 120))


def _accept(world: WorldSession) -> None:
    world.do("talk:actor.bettan")
    world.do("dialogue:opt.accept")
    world.do("dialogue:opt.leave_terms")


def _crush(world: WorldSession) -> None:
    assert world.mode == "combat"
    for unit in list(world.game.units.values()):
        if unit.controller == "ai" and not unit.bystander:
            unit.hp = 0
            world.game._remove_dead(unit.id)
    world.game._check_combat_over()
    assert world.game.combat_over
    world._finish_combat()
    assert world.mode == "explore"


def test_quest_not_preaccepted() -> None:
    world = _world()
    view = world.to_state().world
    assert view is not None
    assert view.quests == []
    assert view.location_id == "loc.tavern"
    assert view.clock_day is None


def test_mine_blocked_until_two_clues() -> None:
    world = _world()
    _accept(world)
    world.do("travel:loc.street")
    mine = next(item for item in world.to_state().world.actions if item.id == "travel:loc.m1")
    assert mine.enabled is False
    assert "map" in (mine.reason or "").lower()
    world.do("travel:loc.grounds")
    world.do("travel:loc.desecrated_row")
    _crush(world)
    world.do("examine:clue.tailings")
    world.do("travel:loc.grounds")
    world.do("travel:loc.street")
    world.do("travel:loc.tavern")
    world.do("talk:actor.wat")
    world.do("dialogue:opt.take_key")
    world.do("travel:loc.street")
    world.do("travel:loc.chapel")
    world.do("talk:actor.ilve")
    world.do("dialogue:opt.ask_name")
    world.do("dialogue:opt.leave_named")
    assert "gate.mine_located" in world.open_gates
    world.do("travel:loc.street")
    mine = next(item for item in world.to_state().world.actions if item.id == "travel:loc.m1")
    assert mine.enabled is True


def test_gate_without_crypt() -> None:
    world = _world()
    _accept(world)
    world.do("travel:loc.street")
    world.do("travel:loc.grounds")
    world.do("travel:loc.desecrated_row")
    _crush(world)
    world.do("examine:clue.tailings")
    world.do("travel:loc.grounds")
    world.do("travel:loc.street")
    world.do("travel:loc.tavern")
    world.do("talk:actor.wat")
    world.do("dialogue:opt.take_key")
    world.do("travel:loc.street")
    world.do("travel:loc.chapel")
    world.do("talk:actor.ilve")
    world.do("dialogue:opt.ask_name")
    assert "gate.mine_located" in world.open_gates
    assert "loc.crypt" not in {world.location_id}


def test_clock_terminates() -> None:
    world = _world()
    _accept(world)
    world.clock_started = True
    world._advance_clock(12)
    assert "flag.too_late" in world.flags
    assert world.quest_failed
    assert "The digging runs out the clock." in world.log


def test_wipe_does_not_claim_the_clock_expired() -> None:
    world = _world()
    _accept(world)
    world._set_flag("flag.party_wiped")
    assert world.quest_failed
    assert "flag.too_late" not in world.flags
    assert "The party is wiped." in world.log
    assert not any("runs out the clock" in line for line in world.log)
    restored = WorldSession(ir=load_hollowbeck(), snapshot=world.snapshot())
    assert restored.quest_failed and restored.log == world.log


def test_sphere_refusal() -> None:
    world = _world()
    world.location_id = "loc.m7"
    world.cleared_encounters.add("encounter.vale")
    world.inventory["item.sphere"] = 1
    world.do("interact:interactable.stone_door")
    assert any("does not open" in line.lower() for line in world.log)


@pytest.mark.parametrize("flag,reason", [
    ("flag.too_late", "The digging ran out of time."),
    ("flag.party_wiped", "The party is wiped."),
])
def test_failed_adventure_disables_mutations_with_actual_reason(flag, reason):
    from models import CharacterDraft
    from srd.character import finalize_character
    record = finalize_character(CharacterDraft(name="Failure check", species_id="human",
        background_id="soldier", class_id="fighter"))
    world = WorldSession(ir=load_hollowbeck(), party=[record])
    _accept(world)
    world.inventory["item.potion_healing"] = 1
    world.item_types["item.potion_healing"] = "consumable"
    world._set_flag(flag)
    for current in (world, WorldSession(ir=world.ir, party=[record.model_copy(deep=True)],
                                      snapshot=world.snapshot())):
        state = current.to_state()
        assert state.world.actions
        assert all(not action.enabled and action.reason == reason for action in state.world.actions)
        assert all(not row["can_manage"] and not row["can_switch"] for row in state.world.equipment)
        assert all(not stash.actions for stash in state.world.stashes)
        before = current.snapshot().model_dump()
        with pytest.raises(ValueError, match=reason):
            current.apply(WorldDoAction(action_id="travel:loc.street"))
        with pytest.raises(ValueError, match=reason):
            current.do("travel:loc.street")
        assert current.snapshot().model_dump() == before


def test_walkaway_from_village() -> None:
    world = _world()
    _accept(world)
    world.prisoners["actor.tam"] = "freed"
    world.escort.add("actor.tam")
    world.do("walkaway")
    assert world.prisoners["actor.tam"] == "returned"
    assert "flag.prisoner_returned" in world.flags


def test_bribe_awards_combat_xp() -> None:
    world = _world()
    world.location_id = "loc.m5"
    world.currency = 40
    world.do("bribe:encounter.pen_guard")
    assert "combat:encounter.pen_guard" in world.xp_awarded
    assert world.party_xp >= 25


def test_eight_arena_sizes() -> None:
    world = _world()
    sizes = {}
    for encounter in world.ir.encounters:
        world.game.clear_arena()
        world._start_combat(encounter)
        sizes[encounter.id] = (world.game.grid.width, world.game.grid.height)
        world.mode = "explore"
        world.game.clear_arena()
    assert sizes["encounter.row_skeletons"] == (12, 12)
    assert sizes["encounter.ghoul"] == (8, 8)
    assert sizes["encounter.adit"] == (10, 10)
    assert sizes["encounter.rats"] == (10, 14)
    assert sizes["encounter.specter"] == (8, 8)
    assert sizes["encounter.pen_guard"] == (8, 8)
    assert sizes["encounter.dig_floor"] == (16, 14)
    assert sizes["encounter.vale"] == (12, 12)
    assert len(set(sizes.values())) >= 5


def test_specter_uses_z() -> None:
    world = _world()
    encounter = world.ir.encounter("encounter.specter")
    world._start_combat(encounter)
    specter = next(unit for unit in world.game.units.values() if unit.kind == "specter")
    assert specter.position.z > 0 or specter.hover_z > 0


def test_dig_floor_bystanders_skip_ai() -> None:
    world = _world()
    encounter = world.ir.encounter("encounter.dig_floor")
    world._start_combat(encounter)
    bystanders = [unit for unit in world.game.units.values() if unit.bystander]
    assert len(bystanders) >= 4
    living = world.game._living("ai")
    assert all(not unit.bystander for unit in living)
    bystander_kinds = {unit.kind for unit in bystanders if not unit.id.startswith("lantern")}
    assert bystander_kinds == {"npc_tam", "npc_sela", "npc_ned", "npc_hessian"}
    assert all(unit.kind != "cultist" for unit in bystanders)
    lanterns = [unit for unit in world.game.units.values() if unit.kind == "hanging_lantern"]
    assert len(lanterns) >= 2


def test_hollowbeck_skeleton_uses_burial_kind() -> None:
    from adventure.srd_ref import resolve_creature

    assert resolve_creature("Skeleton") == "burial_skeleton"
    world = _world()
    encounter = world.ir.encounter("encounter.row_skeletons")
    world._start_combat(encounter)
    kinds = {unit.kind for unit in world.game.units.values() if unit.controller == "ai"}
    assert "burial_skeleton" in kinds
    assert "skeleton" not in kinds


def test_required_path_xp_within_band() -> None:
    world = _world()
    _accept(world)
    world._award("rumour.kellow")
    world._award("rumour.ilve")
    world._award("rumour.gorney")
    world.clues.update({"clue.tailings", "clue.gorney_sighting", "clue.name"})
    world._award("clue.tailings")
    world._award("clue.gorney_sighting")
    world._refresh_gate()
    for encounter_id, xp in (
        ("encounter.row_skeletons", 150),
        ("encounter.adit", 125),
        ("encounter.rats", 100),
        ("encounter.pen_guard", 25),
        ("encounter.dig_floor", 175),
        ("encounter.vale", 650),
    ):
        world._award(f"combat:{encounter_id}", xp)
    for actor_id in ("actor.tam", "actor.sela", "actor.ned", "actor.hessian"):
        world._award(f"prisoner_freed:{actor_id}", 150)
        world._award(f"prisoner_returned:{actor_id}", 100)
    world._award("dig_stopped")
    assert abs(world.party_xp - 3725) <= 50
    assert world.party_level == 2
    world._settle_quest()
    assert world.party_level == 3


def test_bettan_terms_are_english_not_intent() -> None:
    world = _world()
    world.do("talk:actor.bettan")
    world.do("dialogue:opt.accept")
    view = world.to_state().world
    assert view is not None
    assert view.dialogue is not None
    assert "states_terms" not in view.dialogue.text
    assert "fifty gold" in view.dialogue.text.lower()
    assert view.quests[0].title == "The missing"
    assert "reeve" not in view.quests[0].title.lower()
    assert view.clock_day == 1


def test_winch_flank_changes_vale_row() -> None:
    world = _world()
    world.flags.add("flag.winch_flank")
    encounter = world.ir.encounter("encounter.vale")
    world._start_combat(encounter)
    heroes = [unit for unit in world.game.units.values() if unit.controller == "player"]
    assert world.game.approach == 'N'
    assert all(unit.position.y <= 2 for unit in heroes)
