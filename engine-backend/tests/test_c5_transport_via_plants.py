"""Druid Spell List and Spell Descriptions → Transport via Plants, rules/SRD_CC_v5.2.pdf."""

import pytest

from adventure.catalog import load_adventure
from adventure.progression import LEVEL_FIVE_SUBCLASSES
from adventure.resources import advance_level
from adventure.world import WorldSession
from game import GameSession
from models import (
    CastAction, CharacterDraft, DecideAction, SpellSelection, Vec3, SettleCombatAction, WorldSnapshot,
)
from srd.c5_l4_l6_spells import set_spell_slots
from srd.character import finalize_character
from srd.spell_access import apply_choices, grant_selection, pending_view
from srd.spells_l4_l6.transport_via_plants import ID, STEP


def prepare_druid(session: GameSession):
    record = finalize_character(CharacterDraft(
        name="Mira", species_id="human", class_id="druid", background_id="criminal"
    ))
    session.reset(party=[record])
    caster = session.units[record.id]
    for level in range(2, 12):
        if level == 3:
            caster.subclass = LEVEL_FIVE_SUBCLASSES["druid"]
        advance_level(caster, level)
        view = pending_view(caster)
        assert view is not None and view.level == level
        assert ("transport_via_plants" in {option.id for option in view.options}) == (level == 11)
        selection = view.recommended.model_copy(deep=True)
        if level == 11 and "transport_via_plants" not in selection.prepared:
            selection.prepared[-1] = "transport_via_plants"
        apply_choices(caster, selection, view.revision)
    assert "transport_via_plants" in caster.granted_abilities
    session.active_unit_id = session.selected_unit_id = caster.id
    session.deployment_pending = session.show_deployment_zone = False
    oak = session.units["oak-tree-1"]
    caster.position = Vec3(x=oak.position.x-1, y=oak.position.y)
    session._refresh_visibility()
    session._recompute_reachable(caster)
    return caster


def choose(session, option):
    game = getattr(session, "game", session)
    session.apply(DecideAction(decision_id=game.pending_decision.id, option_id=option))


def cast(session, cid):
    session.apply(CastAction(unit_id=cid, ability_id=ID, confirm=True))


def step(session, cid):
    session.apply(CastAction(unit_id=cid, ability_id=STEP, confirm=True))


def test_druid_cast_cross_and_cancel():
    game = GameSession()
    cid = prepare_druid(game).id
    cast(game, cid)
    choose(game, "skip")
    assert game.units[cid].action_available and game.units[cid].spell_slots_6 == 1
    cast(game, cid)
    choose(game, "oak-tree-1/birch-tree-1")
    game.apply(SettleCombatAction())
    before = game.units[cid].movement_remaining
    assert game.units[cid].spell_slots_6 == 0 and not game.units[cid].action_available
    step(game, cid)
    choose(game, cid)
    assert game.units[cid].movement_remaining == before - 1
    from game_spells_l4_l6.transport_via_plants import distance
    assert distance(game.units[cid], game.units["birch-tree-1"].occupied_cells()) == 1


CID = "cleric-1"
OPEN = f"spell-w5:{ID}:{CID}:loc.street"
CROSS = f"spell-plant-cross:{CID}:loc.street"


def expedition():
    world = WorldSession(ir=load_adventure("hollowbeck"))
    caster = world._resource_units()[CID]
    caster.class_kit = "druid"
    caster.class_level = 11
    caster.spell_selection = SpellSelection(prepared=[ID])
    grant_selection(caster)
    set_spell_slots(caster, 6, 1)
    world.do("travel:loc.street")
    world.do("travel:loc.grounds")
    return world


def reload_world(world):
    snapshot = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    return WorldSession(ir=world.ir, snapshot=snapshot)


def test_route_reload():
    world = expedition()
    with pytest.raises(ValueError):
        world.do(OPEN.replace("street", "desecrated_row"))
    assert world._resource_units()[CID].spell_slots_6 == 1
    world.do(OPEN)
    world = reload_world(world)
    assert world._resource_units()[CID].spell_slots_6 == 0
    world.do(CROSS)
    assert world.location_id == "loc.street"
    units = world._resource_units()
    assert len(units) == 4 and all(u.movement_remaining == u.movement_max - 1 for u in units.values())
    world = reload_world(world)
    assert set(world._resource_units()) == set(units)
    with pytest.raises(ValueError):
        world.do(CROSS)


def test_expiry():
    world = expedition()
    world.do(OPEN)
    world = reload_world(world)
    world._elapse(9)
    assert world.equipment_state[ID][CID]["expires"] == world.elapsed_rounds + 1
    world._elapse(1)
    assert ID not in world.equipment_state
    with pytest.raises(ValueError):
        reload_world(world).do(CROSS)


def test_leave_combat():
    world = expedition()
    world.do("travel:loc.desecrated_row")
    game = world.game
    encounter = game.arena_encounter_id
    game.deployment_pending = game.show_deployment_zone = False
    game.active_unit_id = game.selected_unit_id = CID
    cast(world, CID)
    choose(world, "loc.street")
    world.apply(SettleCombatAction())
    from game_spells_l4_l6.transport_via_plants import crossings
    game.units["mage-1"].movement_remaining = 0
    assert not dict(crossings(game, game.units[CID]))
    game.units["mage-1"].movement_remaining = 6
    step(world, CID)
    choose(world, CID)
    assert world.mode == "explore" and world.location_id == "loc.street"
    assert encounter not in world.cleared_encounters
    restored = reload_world(world)
    assert restored._resource_units()[CID].spell_slots_6 == 0
    assert all(unit.movement_remaining == unit.movement_max - 1
               for unit in restored._resource_units().values())



def test_landmark_memory_plane_and_group_cost(monkeypatch):
    from adventure.world_spells_l4_l6.transport_via_plants import LANDMARKS, SEEN
    world = expedition()
    units = world._resource_units()
    plants = LANDMARKS[world.ir.adventure.id]
    name, plane, spot = plants["loc.street"]
    monkeypatch.setitem(plants, "loc.street", (name, "other", spot))
    with pytest.raises(ValueError):
        world.do(OPEN)
    monkeypatch.setitem(plants, "loc.street", (name, plane, spot))
    units[CID].spell_modifiers[SEEN].pop("loc.street")
    with pytest.raises(ValueError):
        world.do(OPEN)
    assert units[CID].spell_slots_6 == 1
    units[CID].spell_modifiers[SEEN]["loc.street"] = world.ir.adventure.id
    world.do(OPEN)
    units["mage-1"].movement_max = 0
    with pytest.raises(ValueError):
        world.do(CROSS)
    assert world.location_id == "loc.grounds"


def test_range_size_and_local_expiry():
    from game_spells_l4_l6.transport_via_plants import routes, expire_links, crossings
    game = GameSession()
    caster = prepare_druid(game)
    oak = game.units["oak-tree-1"]
    caster.position.x = oak.position.x - 3
    assert not dict(routes(game, caster))
    action = next(a for a in game._combat_actions(caster) if a.id == ID)
    assert not action.enabled and "10 feet" in action.reason
    caster.position.x += 1
    assert dict(routes(game, caster))
    oak.footprint_w = 1
    assert not dict(routes(game, caster))
    oak.footprint_w = 2
    caster.position.x += 1
    cast(game, caster.id)
    choose(game, "oak-tree-1/birch-tree-1")
    actor = game.units[caster.id]
    for _ in range(9):
        expire_links(game)
    assert dict(crossings(game, actor))
    actor.movement_remaining = 0
    assert not dict(crossings(game, actor))
    expire_links(game)
    assert STEP not in actor.spell_modifiers
