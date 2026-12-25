"""Cleric Spell List and Spell Descriptions → Word of Recall, rules/SRD_CC_v5.2.pdf."""

import pytest

from adventure.catalog import load_adventure
from adventure.progression import LEVEL_FIVE_SUBCLASSES
from adventure.resources import advance_level
from adventure.world import WorldSession
from game import GameSession
from models import (
    CastAction, CharacterDraft, DecideAction, SpellSelection, Vec3, WorldDoAction, WorldSnapshot,
)
from srd.c5_l4_l6_spells import set_spell_slots
from srd.character import finalize_character
from srd.spell_access import apply_choices, grant_selection, pending_view
from srd.spells_l4_l6.word_of_recall import ID, nearest_spaces


def prepare_recall_cleric(session: GameSession):
    record = finalize_character(CharacterDraft(
        name="Mira", species_id="human", class_id="cleric", background_id="criminal"
    ))
    session.reset(party=[record])
    caster = session.units[record.id]
    for level in range(2, 12):
        if level == 3:
            caster.subclass = LEVEL_FIVE_SUBCLASSES["cleric"]
        advance_level(caster, level)
        view = pending_view(caster)
        assert view is not None and view.level == level
        assert ("word_of_recall" in {option.id for option in view.options}) == (level == 11)
        selection = view.recommended.model_copy(deep=True)
        if level == 11 and "word_of_recall" not in selection.prepared:
            selection.prepared[-1] = "word_of_recall"
        apply_choices(caster, selection, view.revision)
    assert "word_of_recall" in caster.granted_abilities
    session.active_unit_id = session.selected_unit_id = caster.id
    session.deployment_pending = session.show_deployment_zone = False
    session._refresh_visibility()
    session._recompute_reachable(caster)
    return caster


def choose(session, option):
    game = getattr(session, "game", session)
    session.apply(DecideAction(decision_id=game.pending_decision.id, option_id=option))


def cast(session, cid):
    session.apply(CastAction(unit_id=cid, ability_id=ID, confirm=True))


def test_cleric_prepares_cancels_then_designates():
    game = GameSession()
    cid = prepare_recall_cleric(game).id
    cast(game, cid)
    choose(game, "skip")
    assert game.units[cid].action_available and game.units[cid].spell_slots_6 == 1
    cast(game, cid)
    choose(game, "designate")
    caster = game.units[cid]
    assert not caster.action_available and caster.spell_slots_6 == 0
    assert caster.spell_modifiers[ID]["spot"] == [caster.position.x, caster.position.y]


CID = "cleric-1"
PREFIX = f"spell-w5:{ID}:{CID}:"


def expedition():
    world = WorldSession(ir=load_adventure("hollowbeck"))
    caster = world._resource_units()[CID]
    caster.class_level = 11
    caster.spell_selection = SpellSelection(prepared=[ID])
    grant_selection(caster)
    set_spell_slots(caster, 6, 1)
    return world


def reload_world(world):
    snapshot = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    return WorldSession(ir=world.ir, snapshot=snapshot)


def do(world, option):
    world.apply(WorldDoAction(action_id=PREFIX + option))


def test_no_destination_spends_but_forgery_does_not():
    world = expedition()
    start = world.elapsed_rounds
    with pytest.raises(ValueError):
        do(world, "return:forged")
    assert world.elapsed_rounds == start
    do(world, "return")
    assert world._resource_units()[CID].spell_slots_6 == 0
    assert world.location_id == "loc.tavern" and ID not in world.equipment_state
    assert world.elapsed_rounds == start + 1


def test_tavern_route_restart_once():
    world = expedition()
    do(world, "designate")
    world.apply(WorldDoAction(action_id="travel:loc.street"))
    assert world.location_id == "loc.street"
    world = reload_world(world)
    set_spell_slots(world._resource_units()[CID], 6, 1)
    do(world, "return")
    assert world.location_id == "loc.tavern"
    spaces = world.equipment_state[ID]["spaces"]
    assert spaces[CID] == [4, 4]
    assert set(spaces) == set(world.party_hp)
    assert len(set(map(tuple, spaces.values()))) == len(spaces)
    restored = reload_world(world)
    assert restored.equipment_state[ID]["spaces"] == spaces
    assert restored._resource_units()[CID].spell_modifiers[ID]["location"] == "loc.tavern"
    assert restored._resource_units()[CID].spell_slots_6 == 0
    assert restored.elapsed_rounds == world.elapsed_rounds and restored.log == world.log


def test_nearest_free_and_limit():
    cells = {(x, y) for x in range(5) for y in range(5)} - {(2, 2)}
    sizes = dict.fromkeys(range(6), (1, 1))
    result = nearest_spaces((2, 2), sizes, cells)
    assert len(set(result.values())) == 6
    assert all(max(abs(x-2), abs(y-2)) == 1 for x, y in result.values())
    with pytest.raises(ValueError):
        nearest_spaces((2, 2), {**sizes, 6: (1, 1)}, cells)


def arena():
    world = expedition()
    do(world, "designate")
    set_spell_slots(world._resource_units()[CID], 6, 1)
    world.location_id = "loc.desecrated_row"
    world._start_combat(world.ir.encounter_at(world.location_id))
    game = world.game
    game.deployment_pending = game.show_deployment_zone = False
    game.active_unit_id = game.selected_unit_id = CID
    for uid, (x, y) in zip(world.party_hp, [(2, 2), (3, 2), (2, 3), (3, 3)], strict=True):
        game.units[uid].position = Vec3(x=x, y=y)
    return world


def test_recall_leaves_encounter_unresolved():
    world = arena()
    encounter = world.game.arena_encounter_id
    cast(world, CID)
    choose(world, "return")
    for _ in range(3):
        choose(world, "take")
    assert world.location_id == "loc.tavern" and world.mode == "explore"
    assert encounter not in world.cleared_encounters
    assert reload_world(world)._resource_units()[CID].spell_slots_6 == 0


def test_distant_ally_prevents_splitting_party():
    world = arena()
    world.game.units["mage-1"].position = Vec3(x=7, y=7)
    cast(world, CID)
    assert "return" not in {o.id for o in world.game.pending_decision.options}
    choose(world, "skip")
    assert world.game.units[CID].spell_slots_6 == 1


def test_local_choice_excludes_distant_and_unwilling():
    world = arena()
    game = world.game
    game.units[CID].spell_modifiers[ID].update(location=world.location_id, spot=[3, 3])
    game.units["mage-1"].position = Vec3(x=7, y=7)
    cast(world, CID)
    choose(world, "return")
    for _ in range(2):
        take = game.units["fighter-1"].name in game.pending_decision.detail
        choose(world, "take" if take else "stay")
    assert game.units["mage-1"].position == Vec3(x=7, y=7)
    assert game.units["rogue-1"].position == Vec3(x=3, y=3)
    assert game.units[CID].position != game.units["fighter-1"].position
    assert game.units[CID].position != game.units["rogue-1"].position
    assert game.units[CID].spell_slots_6 == 0


def test_recall_into_live_encounter_rolls_initiative():
    world = expedition()
    world.location_id = "loc.desecrated_row"
    do(world, "designate")
    world.location_id = "loc.street"
    set_spell_slots(world._resource_units()[CID], 6, 1)
    world.equipment_state["alerted"]["encounter.row_skeletons"] = True
    do(world, "return")
    assert world.mode == "combat" and not world.game.deployment_pending
    assert world.game.initiative_order or world.game.pending_decision
    assert set(world.equipment_state[ID]["spaces"]) == set(world.party_hp)


def test_ward_rejects_before_spend_and_expiry_allows_return():
    world = expedition()
    do(world, "designate")
    world.apply(WorldDoAction(action_id="travel:loc.street"))
    set_spell_slots(world._resource_units()[CID], 6, 1)
    ward = {"active": True, "expires_round": world.elapsed_rounds + 1}
    world.equipment_state["forbiddance"] = {"wards": {"loc.tavern": ward}}
    with pytest.raises(ValueError):
        do(world, "return")
    assert world._resource_units()[CID].spell_slots_6 == 1
    assert world.location_id == "loc.street"
    world._elapse(1)
    do(world, "return")
    assert world.location_id == "loc.tavern"
