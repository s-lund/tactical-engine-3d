"""Move Earth in authored arenas (A1), Spell Descriptions, rules/SRD_CC_v5.2.pdf p. 151."""
from __future__ import annotations

from copy import deepcopy
from functools import partial
from typing import TYPE_CHECKING, Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.move_earth import (
    DURATION_ROUNDS, EARTH, MOVE_EARTH_ID, PRESETS, STEP_ROUNDS, complete_change, make_plan,
)

if TYPE_CHECKING:
    from adventure.ir import Encounter
    from adventure.world import WorldSession


CHANGES = "move_earth_changes"
# Hollowbeck's two 20-foot plots sit south of the headstones and open graves.
# Neither is in the party's deployment zone. Only local, authored soil qualifies.
PLOTS = {
    "encounter.row_skeletons": {"west": (1, 5), "east": (7, 5)},
    "encounter.bm.scavengers": {"west": (2, 4), "east": (8, 4)},
    "encounter.bmb.glasshouse": {"west": (3, 7), "east": (12, 7)},
    "encounter.bmb.court": {"west": (3, 7), "east": (12, 7)},
    "encounter.bmb.annex": {"west": (3, 7), "east": (12, 7)},
}


def _plots(encounter: Encounter | None) -> dict[str, tuple[int, int]]:
    if encounter is None or encounter.terrain.surface not in EARTH:
        return {}
    return PLOTS.get(encounter.id, {})


def utility_actions(session: WorldSession, units: dict[str, Unit]) -> list[WorldActionView]:
    if not any(u.concentrating_ability == MOVE_EARTH_ID or MOVE_EARTH_ID in u.granted_abilities
               for u in units.values()):
        return []
    encounter = session.ir.encounter_at(session.location_id)
    plots = _plots(encounter)
    rows = []
    for caster in units.values():
        active = caster.concentrating_ability == MOVE_EARTH_ID
        prefix = f"spell-w5:move_earth:{caster.id}:"
        if active:
            rows.append(WorldActionView(id=prefix + "end", verb="utility_spell",
                                        label=f"End Move Earth ({caster.name})"))
            pending = caster.spell_modifiers.get(MOVE_EARTH_ID)
            wait = pending["remaining"] if pending else caster.concentration_rounds_left % STEP_ROUNDS
            if wait:
                rows.append(WorldActionView(id=prefix + "wait", verb="utility_spell",
                                            label=f"Continue Move Earth for {wait * 6} seconds ({caster.name})"))
                continue
        elif MOVE_EARTH_ID not in caster.granted_abilities:
            continue
        if not plots or not session._w4_caster_eligible(caster):
            continue
        enabled = active or has_l4_l6_slot(caster, 6)
        operation = "next" if active else "cast"
        for plot in plots:
            for preset in PRESETS:
                rows.append(WorldActionView(
                    id=f"{prefix}{operation}:{plot}:{preset}", verb="utility_spell",
                    label=f"Move Earth — {preset.title()}, {plot} plot ({caster.name})",
                    enabled=enabled, reason=None if enabled else "No level 6 spell slot remaining.",
                ))
    return rows


def handle_action(
    session: WorldSession, action_id: str, *, spell_id: str, caster: Unit | None,
    target: Unit | None, units: dict[str, Unit],
) -> bool:
    if spell_id != MOVE_EARTH_ID or caster is None:
        return False
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, {caster.id: caster})):
        raise ValueError("That Move Earth choice is unavailable.")
    parts = action_id.split(":")
    if parts[3] == "end":
        session._w4_end_concentration(caster)
        session._note_learned(f"{caster.name} ends Move Earth. Completed changes remain.")
        return True
    if parts[3] == "wait":
        pending = caster.spell_modifiers.get(MOVE_EARTH_ID)
        session._elapse(pending["remaining"] if pending else caster.concentration_rounds_left % STEP_ROUNDS)
        return True

    operation, plot, preset = parts[3:]
    encounter = session.ir.encounter_at(session.location_id)
    x, y = _plots(encounter)[plot]
    plan = make_plan(x, y, preset, side=4)
    plan["encounter_id"] = encounter.id
    if operation == "cast":
        spend_l4_l6_slot(caster, 6)
        session._w4_end_concentration(caster)
        session._elapse(1)
        caster.concentrating_ability = MOVE_EARTH_ID
        caster.concentration_rounds_left = DURATION_ROUNDS
        caster.concentration_target_ids = [caster.id]
    caster.spell_modifiers[MOVE_EARTH_ID] = {"plan": plan, "remaining": STEP_ROUNDS}
    session._note_learned(f"{caster.name} shapes the {plot} plot. {preset.title()} takes 10 minutes.")
    return True


def complete_world_change(session: WorldSession, plan: dict[str, Any]) -> None:
    """Native concentration ticks deliver each finished change exactly once."""
    encounter_id = plan["encounter_id"]
    session.equipment_state.setdefault(CHANGES, {}).setdefault(encounter_id, []).append(deepcopy(plan))
    encounter = next(item for item in session.ir.encounters if item.id == encounter_id)
    name = session.ir.location(encounter.location).name
    session._note_learned(f"Move Earth finishes at {name} ({plan['preset']}).")


def restore_terrain(session: WorldSession, encounter: Encounter) -> None:
    game = session.game
    surface = encounter.terrain.surface
    game.move_earth_surface = surface if surface in EARTH and (surface != "open_ground" or _plots(encounter)) else ""
    game.move_earth_changes = []
    for plan in session.equipment_state.get(CHANGES, {}).get(encounter.id, []):
        complete_change(game, deepcopy(plan))
    # Pending work may belong to another location. Never apply it to this grid.
    game.complete_move_earth = partial(list.append, game.move_earth_changes)


def save_terrain(session: WorldSession) -> None:
    game = session.game
    local = []
    for plan in game.move_earth_changes:
        if plan["encounter_id"] == game.arena_encounter_id:
            local.append(plan)
        else:
            complete_world_change(session, plan)
    if local:
        session.equipment_state.setdefault(CHANGES, {})[game.arena_encounter_id] = deepcopy(local)
    game.complete_move_earth = None
