"""Geas (Level 5 Enchantment) — exploration cast, command menu and combat carry (TKT-115).

Canonical source: Spell Descriptions -> Geas (p. 135) and Spellcasting ->
Casting a Spell -> Longer Casting Times (p. 105), rules/SRD_CC_v5.2.pdf;
attribution in repo-root NOTICE. Adaptation A2/A4 in
docs/c5-l4-l6-spell-adaptations.md: a fixed command menu, no free text.

A creature of a waiting encounter keeps its Geas in `creature_spell_effects`,
which already carries timed effects into and out of that fight. An actor who has
no combat unit keeps it in `equipment_state`.
"""
from __future__ import annotations

from typing import Any

from models import Unit, Vec3, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.dice import Dice
from srd.geas import COMMANDS, DURATION_ROUNDS, SPELL_ID, geas_source
from srd.saves import resolve_save
from srd.spells_l4_l6.mass_suggestion import can_hear, is_immune_to_charmed, shares_language

CAST_ROUNDS = 10  # 1 minute.
STORE_KEY = "geas"
PENDING_KEY = "geas_pending"


def _knows(unit: Unit) -> bool:
    prepared = unit.spell_selection.prepared if unit.spell_selection is not None else ()
    return SPELL_ID in unit.granted_abilities or SPELL_ID in prepared


def _waiting_creatures(session: Any) -> dict[str, Unit]:
    """Creatures of an encounter the party can see here but has not engaged."""
    custom = getattr(session, "_waiting_creatures", None)
    if callable(custom):
        return custom()
    from adventure.arena import load_encounter
    from game import GameSession

    if session.mode != "explore":
        return {}
    found: dict[str, Unit] = {}
    for encounter_id in session._location().contains:
        if not encounter_id.startswith("encounter.") or encounter_id in session.cleared_encounters:
            continue
        encounter = session.ir.encounter(encounter_id)
        # Others start on arrival, so nobody is standing there to be commanded.
        if not session._encounter_is_manual(encounter):
            continue
        arena = GameSession()
        load_encounter(
            arena, encounter, party_hp=session.party_hp, water_depth=session._water_depth(),
            party=session.party_slots, party_level=session.party_level,
            actors={actor.id: actor for actor in session.ir.actors},
        )
        for unit in arena.units.values():
            if unit.controller == "ai" and not unit.dead and unit.hp > 0:
                found[f"{encounter_id}:{unit.id}"] = unit
    from adventure.world_spells_l4_l6.magic_jar import apply_fates
    apply_fates(session._resource_units(), found, lambda key: key)
    return found


def _local_actors(session: Any, taken: set[str]) -> dict[str, Unit]:
    """Living people at this location who are not already a waiting creature."""
    from adventure.world_spells_l4_l6.mass_suggestion import _local_actors as local

    return {
        row["id"]: Unit(
            id=row["id"], name=row["name"], kind="cultist", controller="ai", position=Vec3(x=0, y=0, z=0),
            creature_type=row["creature_type"], species_id=row["species_id"], wisdom=row["wisdom"],
            conditions=row["conditions"], condition_immunities=row["condition_immunities"],
        )
        for row in local(session) if row["name"] not in taken
    }


def geas_targets(session: Any) -> dict[str, Unit]:
    waiting = _waiting_creatures(session)
    return {**_local_actors(session, {unit.name for unit in waiting.values()}), **waiting}


def active_geas(session: Any, target_key: str) -> dict[str, Any] | None:
    for effect in session.creature_spell_effects.get(target_key, []):
        if effect.get("spell") == SPELL_ID:
            return effect
    return (session.equipment_state.get(STORE_KEY) or {}).get(target_key)


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    casters = [unit for unit in units.values() if _knows(unit) and not unit.dead and unit.hp > 0]
    if not casters:
        return []

    def row(suffix: str, label: str, reason: str | None = None) -> WorldActionView:
        return WorldActionView(id=f"spell-w5:{SPELL_ID}:{suffix}", label=label, verb="utility_spell",
                               enabled=reason is None, reason=reason)

    targets = geas_targets(session)
    pending = session.equipment_state.get(PENDING_KEY)
    if isinstance(pending, dict) and pending.get("target") in targets:
        caster = next((unit for unit in casters if unit.id == pending.get("caster_id")), None)
        if caster is not None:
            name = targets[pending["target"]].name
            return [
                *(row(f"{caster.id}:cast:{command.id}", f"Geas on {name}: “{command.text}”")
                  for command in COMMANDS.values()),
                row(f"{caster.id}:cancel", f"Cancel Geas ({caster.name}, no cost)"),
            ]
    rows = []
    for caster in casters:
        ranks = available_l4_l6_ranks(caster, 5)
        reason = None
        if not session._w4_caster_eligible(caster):
            reason = f"{caster.name} cannot cast spells right now."
        elif "silenced" in caster.conditions:
            reason = f"{caster.name} cannot speak the command."
        elif not ranks:
            reason = "No level 5+ spell slots remaining."
        rows.extend(
            row(f"{caster.id}:open:{key}",
                f"Cast Geas on {target.name} ({caster.name}, 1 min, L{ranks[0] if ranks else 5} slot, 30 days)", reason)
            for key, target in targets.items() if active_geas(session, key) is None
        )
    return rows


def _cast(session: Any, caster: Unit, target_key: str, command_id: str) -> None:
    target = geas_targets(session).get(target_key)
    if target is None:
        raise ValueError("Choose a creature you can see within 60 feet for Geas.")
    if command_id not in COMMANDS:
        raise ValueError("Choose one of the offered commands for Geas.")
    if not _knows(caster):
        raise ValueError(f"{caster.name} does not have Geas prepared.")
    command = COMMANDS[command_id]
    rank = spend_l4_l6_slot(caster, 5)
    session._elapse(CAST_ROUNDS)
    dc = unit_spell_save_dc(caster, SPELL_ID)
    lead = f"{caster.name} casts Geas (L{rank}, 1 minute) on {target.name}"
    # "The target automatically succeeds if it can't understand your command."
    if not can_hear(target, caster) or not shares_language(caster, target):
        session._note_learned(f"{lead}, who cannot understand the command. The spell has no effect.")
        return
    if is_immune_to_charmed(target):
        session._note_learned(f"{lead}, who cannot be Charmed. The spell has no effect.")
        return
    save = resolve_save(Dice(session.rng), target=target, score=target.wisdom, dc=dc, ability="WIS",
                        source=caster, condition="charmed", units=[caster, target])
    if save.success:
        session._note_learned(f"{lead}, who resists the command (WIS {save.total} vs DC {dc}).")
        return
    effect = geas_source(caster, command_id, rank)
    if ":" in target_key:
        session.creature_spell_effects.setdefault(target_key, []).append(effect)
    else:
        session.equipment_state.setdefault(STORE_KEY, {})[target_key] = {
            **effect, "expires_round": session.elapsed_rounds + DURATION_ROUNDS}
    session._note_learned(
        f"{lead}: “{command.text}” {target.name} fails the save (WIS {save.total} vs DC {dc}) "
        "and is Charmed for 30 days. Defying the command costs 5d10 Psychic damage, once each day.")


def handle_action(session: Any, action_id: str, *, spell_id: str, caster: Unit, target: Any,
                  units: dict[str, Unit]) -> bool:
    """`spell-w5:geas:<caster>:<open:<target>|cast:<command>|cancel>`; the target key may contain colons."""
    del target, units
    if spell_id != SPELL_ID:
        return False
    _, _, _, verb, *rest = [*action_id.split(":", 4), ""][:5]
    argument = rest[0] if rest else ""
    if verb == "open":
        if argument not in geas_targets(session):
            raise ValueError("Choose a creature you can see within 60 feet for Geas.")
        session.equipment_state[PENDING_KEY] = {"caster_id": caster.id, "target": argument}
        return True
    pending = session.equipment_state.get(PENDING_KEY)
    if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
        raise ValueError("Choose a target for Geas first.")
    if verb == "cast":
        _cast(session, caster, pending["target"], argument)
    elif verb != "cancel":
        raise ValueError(f"Malformed Geas action: {action_id!r}.")
    session.equipment_state.pop(PENDING_KEY, None)
    return True


def tick_effects(session: Any, rounds: int) -> None:
    store = session.equipment_state.get(STORE_KEY)
    if isinstance(store, dict):
        for key in [k for k, e in store.items() if int(e["expires_round"]) <= session.elapsed_rounds + rounds]:
            del store[key]
