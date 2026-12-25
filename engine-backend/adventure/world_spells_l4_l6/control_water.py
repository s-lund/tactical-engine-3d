"""Exploration Control Water, Spell Descriptions, rules/SRD_CC_v5.2.pdf pp. 119-120.

Adaptation A1 (docs/c5-l4-l6-spell-adaptations.md): the spell reaches authored
water at the party's location or an already visited place behind one open exit,
which stands in for the 300-foot range. Unvisited water is never named. The caster's Concentration is the only clock. The chosen effect
follows the caster into a fight at that location and back out again.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from models import AreaEffect, Unit, Vec2, WorldActionView
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.control_water import (
    CONTROL_WATER_DURATION_ROUNDS,
    CONTROL_WATER_ID,
    active_control_water_area,
    apply_mode_meta,
    water_cube_cells,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession

STATE = "control_water"
# No authored site has a measured current or a 25-foot depth, so Redirect Flow
# and Whirlpool are not legal outside an arena.
MODES = {"flood": "Flood", "part_water": "Part Water"}


def active_effect(session: WorldSession, caster: Unit) -> dict[str, Any] | None:
    if caster.concentrating_ability != CONTROL_WATER_ID or caster.hp <= 0 or caster.dead:
        return None
    return session.equipment_state.get(STATE, {}).get(caster.id)


def _set_effect(session: WorldSession, caster: Unit, effect: dict[str, Any] | None) -> None:
    states = dict(session.equipment_state.get(STATE, {}))
    states.pop(caster.id, None)
    if effect is not None:
        states[caster.id] = effect
    if states:
        session.equipment_state[STATE] = states
    else:
        session.equipment_state.pop(STATE, None)


def _water_sites(session: WorldSession) -> list[Any]:
    here = session._location()
    nearby = [here, *(session.ir.location(e.to) for e in here.exits
                      if e.to in session.visited_locations and not session._blocked(e.blocked_by))]
    return [site for site in nearby if session._water_depth(site) != "none"]


def utility_actions(session: WorldSession, units: dict[str, Unit]) -> list[WorldActionView]:
    rows: list[WorldActionView] = []
    for caster in units.values():
        effect = active_effect(session, caster)
        prefix = f"spell-w5:{CONTROL_WATER_ID}:{caster.id}:"
        if effect is not None:
            for mode, label in MODES.items():
                if mode != effect["mode"]:
                    rows.append(WorldActionView(id=f"{prefix}switch:{mode}", verb="utility_spell",
                                                label=f"Control Water: change to {label} ({caster.name})"))
            rows.append(WorldActionView(id=f"{prefix}end", verb="utility_spell",
                                        label=f"End Control Water ({caster.name})"))
            continue
        if CONTROL_WATER_ID not in caster.granted_abilities:
            continue
        reason = (f"{caster.name} cannot cast spells now." if not session._w4_caster_eligible(caster)
                  else None if has_l4_l6_slot(caster, 4) else "No level 4+ spell slots remaining.")
        for site in _water_sites(session):
            for mode, label in MODES.items():
                rows.append(WorldActionView(
                    id=f"{prefix}cast:{mode}:{site.id}", verb="utility_spell",
                    label=f"Control Water: {label} at {site.name} ({caster.name})",
                    enabled=reason is None, reason=reason,
                ))
    return rows


def handle_action(
    session: WorldSession, action_id: str, *, spell_id: str, caster: Unit | None,
    target: Unit | None, units: dict[str, Unit],
) -> bool:
    if spell_id != CONTROL_WATER_ID or caster is None:
        return False
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, {caster.id: caster})):
        raise ValueError("That Control Water choice is unavailable.")
    operation, *choice = action_id.split(":")[3:]
    if operation == "end":
        session._w4_end_concentration(caster)
        _set_effect(session, caster, None)
        session._note_learned(f"{caster.name} ends Control Water. The water settles.")
        return True
    mode = choice[0]
    if operation == "switch":
        effect = {**active_effect(session, caster), "mode": mode}
        session._elapse(1)
        if caster.concentrating_ability != CONTROL_WATER_ID:
            _set_effect(session, caster, None)
            session._note_learned(f"{caster.name}'s Control Water ends. The water settles.")
            return True
    else:
        rank = spend_l4_l6_slot(caster, 4)
        session._w4_end_concentration(caster)
        session._elapse(1)
        caster.concentrating_ability = CONTROL_WATER_ID
        caster.concentration_rounds_left = CONTROL_WATER_DURATION_ROUNDS
        caster.concentration_target_ids = [caster.id]
        effect = {"location_id": choice[1], "mode": mode, "slot_level": rank}
    _set_effect(session, caster, effect)
    site = session.ir.location(effect["location_id"])
    session._note_learned(f"{caster.name} uses Control Water at {site.name}: {MODES[mode]}.")
    return True


def carry_control_water_to_combat(session: WorldSession, game: Any, *, location_id: str) -> None:
    """Project the running effect onto this location's authored water."""
    for caster in game.units.values():
        effect = active_effect(session, caster)
        if effect is None or effect["location_id"] != location_id or not game.water_tiles:
            continue
        water = sorted(game.water_tiles)
        x, y = water[len(water) // 2]
        area = AreaEffect(
            id=f"{CONTROL_WATER_ID}:{caster.id}", ability_id=CONTROL_WATER_ID, source_id=caster.id,
            slot_level=effect["slot_level"], origin=Vec2(x=x, y=y),
            tiles=[Vec2(x=cx, y=cy) for cx, cy in water_cube_cells(game.water_tiles, (x, y))],
            meta={"slot_level": effect["slot_level"], "hit_this_turn": []},
        )
        apply_mode_meta(area, effect["mode"])
        caster.area_effects = [a for a in caster.area_effects if a.ability_id != CONTROL_WATER_ID] + [area]
        if CONTROL_WATER_ID not in caster.conditions:
            caster.conditions.append(CONTROL_WATER_ID)


def return_control_water_to_world(session: WorldSession, party_ids: set[str]) -> None:
    """Keep Concentration when the fight ends; only the arena overlay is discarded."""
    for unit in session.game.units.values():
        if unit.id not in party_ids:
            continue
        if active_effect(session, unit) is None:
            _set_effect(session, unit, None)
        area = active_control_water_area(unit)
        unit.conditions = [c for c in unit.conditions if c != CONTROL_WATER_ID]
        if area is None:
            continue
        if area.meta.get("mode") not in MODES:
            # A current or whirlpool exists only on the arena's measured water.
            session._w4_end_concentration(unit)
            _set_effect(session, unit, None)
            unit.area_effects = [a for a in unit.area_effects if a.ability_id != CONTROL_WATER_ID]
            continue
        _set_effect(session, unit, {"location_id": session.location_id, "mode": area.meta["mode"],
                                    "slot_level": area.slot_level})
        unit.area_effects = [a for a in unit.area_effects if a.ability_id != CONTROL_WATER_ID]
