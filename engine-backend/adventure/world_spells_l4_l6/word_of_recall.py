"""Spell Descriptions → Word of Recall, rules/SRD_CC_v5.2.pdf p. 175. A1 authored locations."""
from adventure.world_spells_l4_l6.forbiddance import blocks_world_travel
from adventure.world_spells_l4_l6.hallow import (
    can_exit_hallow_by_teleport, check_party_can_enter_hallow, sync_hallow_on_location_change,
)
from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks
from game_spells_l4_l6.word_of_recall import place
from models import Vec3, WorldActionView
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.word_of_recall import ID, LABEL, nearest_spaces


def party(world, cid):
    return [cid, *(slot.id for slot in world.party_slots if slot.id != cid), *sorted(world.escort)]


def blocked(world, caster, units, *, combat=False):
    anchor = caster.spell_modifiers.get(ID)
    if not anchor:
        return None
    return travel_block(world, anchor["location"], units, combat=combat, recall=True)


def travel_block(world, dest, units, *, combat=False, recall=False):
    if not any(loc.id == dest for loc in world.ir.locations):
        return "The destination is outside this adventure."
    if recall and len(world.party_slots) + len(world.escort) > 6:
        return "Only five companions can travel with you."
    if not combat and any(
        s.id not in units or units[s.id].dead or units[s.id].hp <= 0 for s in world.party_slots
    ):
        return "Every party member must be able to travel."
    if dest != world.location_id:
        if any(sanctum_blocks(world, "teleportation", location_id=loc)
               for loc in (world.location_id, dest)):
            return "Private Sanctum blocks travel across its boundary."
        for unit in units.values():
            allowed, reason = can_exit_hallow_by_teleport(world, unit)
            if not allowed:
                return reason
    if "forbiddance" in world.equipment_state and blocks_world_travel(
        world, location_id=dest, travel_mode="teleport"
    ):
        return "Forbiddance protects the destination."
    try:
        check_party_can_enter_hallow(world, dest, units, teleport=True)
    except ValueError as exc:
        return str(exc)
    return None


def prepare_combat(world):
    game = world.game
    game.recall_location = world.location_id
    game.recall_party = {s.id for s in world.party_slots} | set(world.escort)
    game.recall_departure = None
    roster = {uid: game.units[uid] for uid in game.recall_party if uid in game.units}
    game.recall_blocks = {uid: blocked(world, unit, roster, combat=True)
                          for uid, unit in roster.items() if ID in unit.spell_modifiers}


def arrive(world, cid, *, destination=None):
    units = world._resource_units()
    anchor = destination or units[cid].spell_modifiers[ID]
    dest, spot = anchor["location"], tuple(anchor["spot"])
    previous = world.location_id
    members = party(world, cid)
    if previous != dest:
        world._w4_clear_rope_trick()
        world._w5_on_location_change(dest)
        world._utility_prompt = None
        world.location_id = dest
        world.visited_locations.add(dest)
        sync_hallow_on_location_change(world, prev_location=previous, dest_location=dest, units=units)
        world._perceive_caches()
        world._maybe_start_encounter()
    if world.mode == "combat":
        game = world.game
        travelers = {uid: game.units[uid] for uid in members if uid in game.units}
        spaces = place(game, spot, travelers)
        for uid, (x, y) in spaces.items():
            travelers[uid].position = Vec3(x=x, y=y)
        game._refresh_visibility()
        game.confirm_deployment()
    else:
        # Abstract rooms have no tactical board. Use a local patch around the entry spot.
        x, y = spot
        cells = {(i, j) for i in range(max(0, x-2), x+3) for j in range(max(0, y-2), y+3)}
        encounter = world.ir.encounter_at(dest)
        if encounter:
            cells.difference_update(encounter.terrain.void_tiles)
        spaces = nearest_spaces(spot, dict.fromkeys(members, (1, 1)), cells)
    if destination:
        world._note_learned(f"The party steps through the tree into {world._location().name}.")
    else:
        world.equipment_state[ID] = {"destination": dest, "spaces": {k: list(v) for k, v in spaces.items()}}
        world._note_learned(f"The party returns to the sanctuary at {world._location().name}.")
    if previous != dest and world.mode == "explore":
        world._note_entered(world._location().name)
        world._w4_trigger_magic_mouths_on_entry(dest)
        world._reaction_on_enter_location(previous, dest)


def utility_actions(session, units):
    rows = []
    for caster in units.values():
        if ID not in caster.granted_abilities or not session._w4_caster_eligible(caster):
            continue
        anchor = caster.spell_modifiers.get(ID)
        choices = {"designate": "Replace sanctuary here" if anchor else "Designate this spot",
                   "return": f"Return to {anchor['name']}" if anchor else "Return without a sanctuary (no effect)"}
        for mode, label in choices.items():
            reason = blocked(session, caster, units) if mode == "return" else None
            if not has_l4_l6_slot(caster, 6):
                reason = "No level 6 spell slot remaining."
            rows.append(WorldActionView(
                id=f"spell-w5:{ID}:{caster.id}:{mode}", verb="utility_spell",
                label=f"{LABEL} — {label} ({caster.name})", enabled=not reason, reason=reason,
            ))
    return rows


def handle_action(session, action_id, *, spell_id, caster, target, units):
    if spell_id != ID:
        return False
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, units)):
        raise ValueError("That Word of Recall choice is unavailable.")
    spend_l4_l6_slot(caster, 6)
    session._elapse(1)
    if action_id.endswith(":designate"):
        name = session._location().name
        caster.spell_modifiers[ID] = dict(location=session.location_id, name=name, spot=[4, 4])
        session._note_learned(f"{caster.name} designates {name} as a sanctuary.")
    elif ID not in caster.spell_modifiers:
        session._note_learned("No sanctuary was designated. The spell has no effect.")
    else:
        arrive(session, caster.id)
    return True
