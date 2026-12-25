from __future__ import annotations

from adventure.world import (
    HEADING_ENTERED,
    HEADING_FIGHT,
    HEADING_LEARNED,
    WorldSession,
    _travel_label,
    information_from_heading,
    suddenly_realizes_heading,
)
from models import WorldDoAction
from srd.dice import ScriptedRng


def _world(rolls: list[int] | None = None) -> WorldSession:
    rng = ScriptedRng(rolls or [20] * 80)
    return WorldSession(rng=rng)


def _crush(world: WorldSession, *, leave_one: bool = False) -> None:
    assert world.mode == "combat"
    enemies = [
        unit
        for unit in world.game.units.values()
        if unit.controller == "ai" and unit.hp > 0
    ]
    victims = enemies[1:] if leave_one else enemies
    if leave_one and not victims:
        victims = enemies[:1]
        leave_one = False
    for unit in victims:
        unit.hp = 0
        world.game._remove_dead(unit.id)
    world.game._check_surrender()
    world.game._check_combat_over()
    assert world.game.combat_over
    world._finish_combat()
    assert world.mode == "explore"


def test_never_talk_to_wren_can_finish() -> None:
    world = _world()
    world.do("travel:loc.grain_store")
    _crush(world)
    world.do("take:item.pry_bar")
    world.do("travel:loc.sluice_gate")
    world.do("solve:obstacle.sluice:sol.lever")
    world.do("travel:loc.millers_room")
    world.do("search:container.strongbox")
    world.do("search:actor.dead_miller")
    world.do("open:container.strongbox:key")
    world.do("travel:loc.sluice_gate")
    world.do("travel:loc.undercroft")
    _crush(world, leave_one=True)
    assert world.to_state().world.location_art.startswith('bandits_surrendered')
    world.do("travel:loc.wheel_pit")
    assert world.kessel_arena_entered is False
    world.do("recite:res.ledger")
    assert world.to_state().world.location_art == 'kessel_departed'
    assert world.mode == "explore"
    world.do("interact:interactable.drive_shaft")
    assert "flag.wheel_running" in world.flags
    assert "flag.kessel_departed" in world.flags
    assert "flag.kessel_dead" not in world.flags
    assert world.quest_rewarded

    # Repeated restoration must disappear and stay rejected after checkpoint
    # recovery, without changing rewards, resources or authored world state.
    import pytest
    restored = WorldSession(snapshot=world.snapshot())
    for candidate in (world, restored):
        assert not any(a.id == "interact:interactable.drive_shaft"
                       for a in candidate.to_state().world.actions)
        before = candidate.snapshot().model_dump()
        with pytest.raises(ValueError, match="not available"):
            candidate.do("interact:interactable.drive_shaft")
        assert candidate.snapshot().model_dump() == before


def test_never_take_pry_bar_can_finish_via_wren_chain() -> None:
    world = _world()
    world.do("talk:actor.wren")
    world.do("dialogue:opt.promise_escort")
    assert "flag.knows_sluice_trick" in world.flags
    world.do("travel:loc.grain_store")
    _crush(world)
    # Leave the pry bar.
    world.do("travel:loc.sluice_gate")
    world.do("solve:obstacle.sluice:sol.chain")
    world.do("travel:loc.millers_room")
    world.do("search:container.strongbox")
    world.do("search:actor.dead_miller")
    world.do("open:container.strongbox:key")
    world.do("travel:loc.sluice_gate")
    world.do("travel:loc.undercroft")
    _crush(world, leave_one=True)
    world.do("travel:loc.wheel_pit")
    world.do("recite:res.ledger")
    world.do("interact:interactable.drive_shaft")
    assert world.quest_rewarded
    assert "item.pry_bar" not in world.inventory


def test_ledger_resolution_never_enters_kessel_arena() -> None:
    world = _world()
    world.do("talk:actor.wren")
    world.do("dialogue:opt.promise_escort")
    world.do("travel:loc.grain_store")
    _crush(world)
    world.do("take:item.pry_bar")
    world.do("travel:loc.sluice_gate")
    world.do("solve:obstacle.sluice:sol.lever")
    world.do("travel:loc.millers_room")
    world.do("search:container.strongbox")
    world.do("search:actor.dead_miller")
    world.do("open:container.strongbox:key")
    world.do("travel:loc.sluice_gate")
    world.do("travel:loc.undercroft")
    _crush(world, leave_one=True)
    world.do("travel:loc.wheel_pit")
    world.do("recite:res.ledger")
    assert world.kessel_arena_entered is False
    assert world.game.arena_encounter_id is None


def test_drive_shaft_blocked_while_kessel_present() -> None:
    world = _world()
    world.flags.add("flag.knows_sluice_trick")
    world.do("travel:loc.grain_store")
    _crush(world)
    world.do("take:item.pry_bar")
    world.do("travel:loc.sluice_gate")
    world.do("solve:obstacle.sluice:sol.chain")
    world.do("travel:loc.millers_room")
    world.do("search:container.strongbox")
    world.do("search:actor.dead_miller")
    world.do("open:container.strongbox:key")
    world.do("travel:loc.sluice_gate")
    world.do("travel:loc.undercroft")
    _crush(world, leave_one=True)
    world.do("travel:loc.wheel_pit")
    blocked = next(
        item
        for item in world.to_state().world.actions  # type: ignore[union-attr]
        if item.id == "interact:interactable.drive_shaft"
    )
    assert blocked.enabled is False
    try:
        world.do("interact:interactable.drive_shaft")
        raise AssertionError("drive shaft should refuse")
    except ValueError:
        pass


def test_sluice_open_raises_undercroft_for_later_encounter() -> None:
    world = _world()
    world.flags.add("flag.knows_sluice_trick")
    world.do("travel:loc.grain_store")
    _crush(world)
    world.do("travel:loc.sluice_gate")
    world.do("solve:obstacle.sluice:sol.chain")
    assert "flag.sluice_open" in world.flags
    world.do("travel:loc.undercroft")
    assert world.mode == "combat"
    assert world.arena_water_depth == "waist"
    assert world.to_state().world.water_depth == "waist"  # type: ignore[union-attr]


def test_loft_is_empty() -> None:
    world = _world()
    world.do("travel:loc.loft")
    takes = [
        item for item in world.to_state().world.actions if item.verb == "take"  # type: ignore[union-attr]
    ]
    assert takes == []
    assert world._location().contains == []


def test_mill_quest_title_is_reeve() -> None:
    view = _world().to_state().world
    assert view is not None
    assert view.quests[0].title == "The reeve's commission"


def test_force_sluice_failure_injures_shoulder() -> None:
    world = WorldSession(rng=ScriptedRng([1, 1]))
    world.do("travel:loc.grain_store")
    _crush(world)
    world.do("travel:loc.sluice_gate")
    world.do("solve:obstacle.sluice:sol.force")
    assert "injured_shoulder" in world.party_conditions
    assert "obstacle.sluice" not in world.open_obstacles
    assert any("Strength" in line for line in world.log)


def test_killing_kessel_unlocks_the_shaft() -> None:
    world = _world()
    world.flags.add("flag.knows_sluice_trick")
    world.do("travel:loc.grain_store")
    _crush(world)
    world.do("travel:loc.sluice_gate")
    world.do("solve:obstacle.sluice:sol.chain")
    world.do("travel:loc.undercroft")
    _crush(world, leave_one=True)
    world.do("travel:loc.wheel_pit")
    world.do("engage:encounter.kessel")
    assert world.kessel_arena_entered is True
    _crush(world)
    assert "flag.kessel_dead" in world.flags
    world.inventory["item.wheel_key"] = 1
    world.item_names["item.wheel_key"] = "Bronze Wheel-Key"
    world.item_types["item.wheel_key"] = "quest_item"
    world.do("interact:interactable.drive_shaft")
    assert "flag.wheel_running" in world.flags


def test_world_action_rejected_in_sandbox_parser() -> None:
    from game import GameSession

    session = GameSession(rng=ScriptedRng([10]))
    try:
        session.apply(WorldDoAction(action_id="travel:loc.loft"))
        raise AssertionError("sandbox must reject world actions")
    except ValueError:
        pass


def test_description_is_this_room_not_log() -> None:
    world = _world()
    state = world.to_state()
    view = state.world
    assert view is not None
    seed = world.ir.location("loc.mill_floor").description_seed.strip()
    assert seed in view.description
    assert "wedged behind the gear housing" in view.description
    assert view.location_art == "mill_floor"
    assert seed not in view.log
    assert view.log_new == []
    assert view.log_new_heading is None
    for line in view.log:
        assert seed not in line
        assert "wedged behind the gear housing" not in line
    assert (state.width, state.height) == (0, 0)
    assert state.units == []
    assert state.mode == "explore"


def test_wren_facts_go_to_log_not_description() -> None:
    world = _world()
    mill_desc = world.to_state().world.description  # type: ignore[union-attr]
    world.do("talk:actor.wren")
    talking = world.to_state().world
    assert talking is not None
    assert talking.description == mill_desc
    assert talking.dialogue is not None
    world.do("dialogue:opt.promise_escort")
    view = world.to_state().world
    assert view is not None
    assert view.location_id == "loc.mill_floor"
    assert "wedged behind the gear housing" in view.description
    raiders = "Four or five men took the mill five weeks ago."
    kessel = "Their leader is called Kessel. He works the wheel pit and talks to it."
    sluice = "The gate opens by hauling the counterweight chain from the walkway."
    hook = world.ir.quests[0].hook.strip()
    assert raiders in view.log_new
    assert kessel in view.log_new
    assert sluice in view.log_new
    assert view.log_new_heading == "Information from Wren"
    assert view.log_new_heading == information_from_heading("Wren Halloway")
    _assert_player_facing_copy(view.log_new_heading)
    assert raiders not in view.log
    assert kessel not in view.log
    assert sluice not in view.log
    assert hook in view.log
    assert hook not in view.log_new
    assert raiders not in view.description
    assert kessel not in view.description
    assert sluice not in view.description
    assert view.dialogue is None
    seed = world.ir.location("loc.mill_floor").description_seed.strip()
    for line in [*view.log, *view.log_new]:
        assert seed not in line
        assert line != view.description


def test_changing_rooms_replaces_description_log_keeps_growing() -> None:
    world = _world()
    mill = world.to_state().world
    assert mill is not None
    log_len = len(mill.log)
    world.do("travel:loc.loft")
    loft = world.to_state().world
    assert loft is not None
    assert loft.location_art == "loft"
    assert loft.description != mill.description
    assert "Empty. Nothing here." in loft.description
    assert "wedged behind the gear housing" not in loft.description
    mill_seed = world.ir.location("loc.mill_floor").description_seed.strip()
    assert mill_seed not in loft.description
    assert len(loft.log) + len(loft.log_new) >= log_len
    assert loft.log_new == ["Mill Loft."]
    assert loft.log_new_heading == HEADING_ENTERED
    assert loft.log_new_heading == "You entered"
    _assert_player_facing_copy(loft.log_new_heading)
    assert any(line == "Mill Loft." for line in loft.log_new)
    assert "Mill Loft." not in loft.log


def test_log_new_is_latest_batch_not_copied_in_log() -> None:
    world = _world()
    opening = world.to_state().world
    assert opening is not None
    assert opening.log_new == []
    assert opening.log_new_heading is None
    assert opening.log
    world.do("talk:actor.wren")
    talking = world.to_state().world
    assert talking is not None
    assert talking.log_new == []
    assert talking.log_new_heading is None
    world.do("dialogue:opt.promise_escort")
    after = world.to_state().world
    assert after is not None
    raiders = "Four or five men took the mill five weeks ago."
    assert raiders in after.log_new
    assert raiders not in after.log
    assert after.log_new_heading == "Information from Wren"
    world.do("travel:loc.loft")
    loft = world.to_state().world
    assert loft is not None
    assert loft.log_new == ["Mill Loft."]
    assert loft.log_new_heading == "You entered"
    assert raiders in loft.log
    assert raiders not in loft.log_new


def test_explore_after_combat_has_no_orphan_arena() -> None:
    world = _world()
    world.do("travel:loc.grain_store")
    assert world.mode == "combat"
    assert (world.game.grid.width, world.game.grid.height) == (8, 8)
    assert world.to_state().world.location_art == "grain_store"  # type: ignore[union-attr]
    _crush(world)
    state = world.to_state()
    assert state.mode == "explore"
    assert (state.width, state.height) == (0, 0)
    assert state.units == []
    assert state.world is not None
    assert state.world.location_art == "grain_store"


def test_dog_combat_start_note_is_player_facing() -> None:
    world = _world()
    world.do("travel:loc.grain_store")
    view = world.to_state().world
    assert view is not None
    assert world.mode == "combat"
    joined = " ".join(view.log_new)
    assert "encounter.dogs" not in joined
    assert "scavenger dogs" in joined.lower()
    assert "Grain Store." not in view.log_new
    assert view.log_new_heading == HEADING_FIGHT
    assert view.log_new_heading == "The fight begins"
    _assert_player_facing_copy(view.log_new_heading)
    kinds = {unit.kind for unit in world.game.units.values() if unit.controller == "ai"}
    assert kinds == {
        "scavenger_dog",
        "scavenger_dog_lean",
        "scavenger_dog_brindle",
    }


def test_log_headings_never_say_just_now() -> None:
    world = _world()
    views = [world.to_state().world]
    world.do("talk:actor.wren")
    views.append(world.to_state().world)
    world.do("dialogue:opt.promise_escort")
    views.append(world.to_state().world)
    world.do("travel:loc.loft")
    views.append(world.to_state().world)
    for view in views:
        assert view is not None
        heading = view.log_new_heading or ""
        assert "just now" not in heading.lower()
        for line in [*view.log, *view.log_new]:
            assert "just now" not in line.lower()


def test_taken_item_uses_you_just_learned() -> None:
    world = _world()
    world.do("travel:loc.grain_store")
    _crush(world)
    world.do("take:item.pry_bar")
    view = world.to_state().world
    assert view is not None
    assert view.log_new_heading == HEADING_LEARNED
    assert view.log_new_heading == "You just learned"
    assert any("pry" in line.lower() for line in view.log_new)
    _assert_player_facing_copy(view.log_new_heading)


def test_suddenly_realizes_heading_contract() -> None:
    assert suddenly_realizes_heading("Leila") == "Leila suddenly realizes"
    world = _world()
    start = len(world.log)
    world.note_realization("Leila", "The chain takes the gate's weight.")
    world._commit_log_batch(start)
    view = world.to_state().world
    assert view is not None
    assert view.log_new_heading == "Leila suddenly realizes"
    assert view.log_new == ["The chain takes the gate's weight."]
    assert "leila" not in {unit_id.lower() for unit_id in world.party_hp}


def test_information_from_heading_uses_speaker_given_name() -> None:
    assert information_from_heading("Wren Halloway") == "Information from Wren"
    assert information_from_heading("Wren") == "Information from Wren"


_RAW_VIA = {
    "stair_down",
    "stair_up",
    "steps_down",
    "steps_up",
    "ladder",
    "passage_west",
    "passage_east",
    "low_arch",
}


def _assert_player_facing_copy(text: str) -> None:
    assert "_" not in text, text
    for token in _RAW_VIA:
        assert token not in text, text
    for prefix in (
        "loc.",
        "actor.",
        "item.",
        "opt.",
        "sol.",
        "interactable.",
        "obstacle.",
        "container.",
        "encounter.",
    ):
        assert prefix not in text, text


def test_travel_label_helper_covers_mill_vias() -> None:
    assert _travel_label("stair_down", "Grain Store") == "Go down to the Grain Store"
    assert _travel_label("ladder", "Mill Loft") == "Climb up to the Mill Loft"
    assert _travel_label("ladder", "Mill Floor") == "Climb down to the Mill Floor"
    assert _travel_label("stair_up", "Mill Floor") == "Climb up to the Mill Floor"
    assert _travel_label("low_arch", "Sluice Gate") == "Go through the arch to the Sluice Gate"
    assert _travel_label("passage_east", "Grain Store") == "Go east to the Grain Store"
    assert _travel_label("passage_west", "Flooded Undercroft") == (
        "Go west to the Flooded Undercroft"
    )
    assert _travel_label("steps_up", "Miller's Room") == "Climb up to the Miller's Room"
    assert _travel_label("steps_down", "Sluice Gate") == "Go down to the Sluice Gate"
    assert _travel_label("passage_east", "The Wheel Pit") == "Go east to the Wheel Pit"
    assert _travel_label("unknown_hatch", "Grain Store") == "Go to the Grain Store"
    ir = _world().ir
    for location in ir.locations:
        for exit_spec in location.exits:
            dest = ir.location(exit_spec.to)
            label = _travel_label(exit_spec.via, dest.name)
            _assert_player_facing_copy(label)
            assert dest.name.replace("The ", "") in label


def test_mill_floor_travel_labels_are_english() -> None:
    world = _world()
    view = world.to_state().world
    assert view is not None
    by_id = {item.id: item for item in view.actions}
    assert by_id["travel:loc.grain_store"].label == "Go down to the Unexplored passage"
    assert by_id["travel:loc.loft"].label == "Climb up to the Upper storey"
    assert by_id["talk:actor.wren"].label == "Talk to Wren Halloway"
    for action in view.actions:
        if action.verb != "travel":
            continue
        _assert_player_facing_copy(action.label)
        assert action.id.startswith("travel:")


def test_all_mill_explore_action_labels_are_english() -> None:
    world = _world()
    world.mode = "explore"
    world.dialogue_node = None
    world.dialogue_actor = None
    world.revealed_containers.update(item.id for item in world.ir.containers)
    for location in world.ir.locations:
        world.location_id = location.id
        for action in world._available_actions():
            _assert_player_facing_copy(action.label)
            if action.reason:
                _assert_player_facing_copy(action.reason)
            assert action.id != action.label


def test_read_ledger_sets_document_page() -> None:
    world = _world()
    world.inventory["item.ledger"] = 1
    world.do("read:item.ledger")
    view = world.to_state().world
    assert view is not None
    assert view.document_page == "mill_ledger"
    assert view.document_text is not None
    assert "eleven" in view.document_text.lower()
