"""Exploration consumer and single-clock bridge for Mislead (TKT-88).

Grounded in Spell Descriptions -> Mislead, rules/SRD_CC_v5.2.pdf, p. 150:
  - Spends L5+ slot, starts 1-hour (600-round) Concentration tracked in
    `session.equipment_state['mislead_state']` across `WorldSnapshot` reload.
  - Intangible illusory double can scout adjacent exits through remote senses
    without moving the party, expires on the single backend clock, and carries
    into combat cleanly.
"""
from __future__ import annotations

from typing import Any

from models import AreaEffect, Unit, Vec2, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.mislead import (
    MISLEAD_DURATION_ROUNDS,
    MISLEAD_ID,
    MISLEAD_INVIS_STATUS,
)
from srd.status import remove_status, sync_status

MISLEAD_STATE_KEY = "mislead_state"


def _caster_knows_mislead(caster: Unit) -> bool:
    if MISLEAD_ID in (caster.granted_abilities or ()):
        return True
    sel = caster.spell_selection
    return sel is not None and MISLEAD_ID in sel.prepared


def _destinations(session: Any, state: dict[str, Any]):
    # Exploration abstracts a Magic action as one open local exit from the double.
    origin = session.ir.location(state["double_location_id"])
    return {
        ex.to: session.ir.location(ex.to)
        for ex in origin.exits
        if ex.via != "travel" and not session._blocked(ex.blocked_by)
    }


def _get_mislead_state(session: Any) -> dict[str, Any] | None:
    raw = getattr(session, "equipment_state", {}).get(MISLEAD_STATE_KEY)
    return raw if isinstance(raw, dict) else None


def utility_actions(session: Any, units: dict[str, Unit] | list[Unit]) -> list[WorldActionView]:
    """Expose Mislead cast / double-scout / end-concentration actions (`verb='utility_spell'`)."""
    unit_list = list(units.values()) if isinstance(units, dict) else list(units)
    rows: list[WorldActionView] = []
    active = _get_mislead_state(session)

    if active is not None:
        cid = str(active.get("caster_id", ""))
        for dest in _destinations(session, active).values():
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{MISLEAD_ID}:{cid}:scout:{dest.id}",
                    label=f"Scout {dest.name} with the Mislead double",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{MISLEAD_ID}:{cid}:end",
                label="End Mislead Concentration (dismiss double)",
                verb="utility_spell",
                enabled=True,
            )
        )
        return rows

    for caster in unit_list:
        if not _caster_knows_mislead(caster) or not session._w4_caster_eligible(caster):
            continue
        has_slot = bool(available_l4_l6_ranks(caster, 5))
        rows.append(
            WorldActionView(
                id=f"spell-w5:{MISLEAD_ID}:{caster.id}:cast",
                label=f"Cast Mislead ({caster.name}, Level 5 slot, Conc 1 hr)",
                verb="utility_spell",
                enabled=has_slot,
                reason=None if has_slot else "No level 5+ spell slots remaining.",
            )
        )
    return rows


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit | None,
    target: Unit | None = None,
    units: Any = None,
) -> bool:
    """Handle `spell-w5:mislead:<caster_id>:<cast|scout:<loc>|end>` in WorldSession."""
    del target, units
    if spell_id != MISLEAD_ID or caster is None:
        return False
    parts = action_id.split(":")
    verb = parts[3] if len(parts) > 3 else ""

    state = _get_mislead_state(session)
    if verb == "cast" and len(parts) == 4:
        if state is not None:
            raise ValueError("A Mislead double is already active.")
        if caster.hp <= 0 or caster.dead:
            raise ValueError("A downed or dead character cannot cast Mislead.")
        if not _caster_knows_mislead(caster):
            raise ValueError(f"{caster.name} does not have Mislead prepared.")
        ranks = available_l4_l6_ranks(caster, 5)
        if not ranks:
            raise ValueError(f"{caster.name} has no level 5+ spell slot available.")
        chosen_rank = ranks[0]
        spend_l4_l6_slot(caster, chosen_rank)
        session._w4_end_concentration(caster)
        session._elapse(1)
        caster.concentrating_ability = MISLEAD_ID
        caster.concentration_target_ids = [caster.id]
        caster.concentration_rounds_left = MISLEAD_DURATION_ROUNDS
        if MISLEAD_ID not in caster.conditions:
            caster.conditions.append(MISLEAD_ID)
        from adventure.w4_spells import _apply_status
        _apply_status(caster, caster, MISLEAD_INVIS_STATUS, ["invisible"],
                      rounds=MISLEAD_DURATION_ROUNDS, slot=chosen_rank)
        session.equipment_state[MISLEAD_STATE_KEY] = {
            "caster_id": caster.id,
            "slot_level": chosen_rank,
            "rounds_left": MISLEAD_DURATION_ROUNDS,
            "double_location_id": str(getattr(session, "location_id", "") or ""),
            "invisibility_active": True,
        }
        session._note_learned(f"{caster.name} casts Mislead and becomes Invisible. An illusory double appears.")
        return True

    if state is None or state["caster_id"] != caster.id or caster.concentrating_ability != MISLEAD_ID:
        raise ValueError("You are not concentrating on Mislead.")
    if verb == "scout" and len(parts) == 5:
        dest = _destinations(session, state).get(parts[4])
        if dest is None:
            raise ValueError("Choose an open exit near the double.")
        state["double_location_id"] = dest.id
        session._note_learned(f"Through the double's senses - {dest.name}. {dest.description_seed}".strip())
        session._elapse(1)
        return True

    if verb == "end" and len(parts) == 4:
        session._w4_end_concentration(caster)
        session._note_learned(f"{caster.name} ends Mislead. The illusory double vanishes.")
        return True

    raise ValueError(f"Unknown Mislead world action: {action_id!r}")


def dismiss_mislead(session: Any, caster: Unit) -> None:
    session.equipment_state.pop(MISLEAD_STATE_KEY, None)
    caster.conditions = [c for c in caster.conditions if c != MISLEAD_ID]
    remove_status(caster, spell=MISLEAD_INVIS_STATUS)
    sync_status(caster)


def on_other_cast(session: Any, caster: Unit) -> None:
    state = _get_mislead_state(session)
    if not state or state["caster_id"] != caster.id:
        return
    if caster.concentrating_ability != MISLEAD_ID:
        dismiss_mislead(session, caster)
        return
    state["invisibility_active"] = False
    remove_status(caster, spell=MISLEAD_INVIS_STATUS)
    sync_status(caster)


def sync_mislead_clock(session: Any, units: dict[str, Unit]) -> None:
    """Mirror the native Concentration clock after WorldSession._elapse."""
    state = _get_mislead_state(session)
    if state is None:
        return
    caster = units.get(state["caster_id"])
    if caster is None or caster.concentrating_ability != MISLEAD_ID:
        session.equipment_state.pop(MISLEAD_STATE_KEY, None)
    else:
        state["rounds_left"] = caster.concentration_rounds_left


def return_mislead_to_world(session: Any, party_ids: set[str]) -> None:
    """Discard local coordinates before generic encounter teardown ends area spells."""
    session.equipment_state.pop(MISLEAD_STATE_KEY, None)
    for caster in session.game.units.values():
        if caster.id not in party_ids or caster.concentrating_ability != MISLEAD_ID:
            continue
        area = next((a for a in caster.area_effects if a.ability_id == MISLEAD_ID), None)
        if area is None:
            continue
        caster.area_effects.remove(area)
        caster.spell_modifiers.pop(MISLEAD_ID, None)
        session.equipment_state[MISLEAD_STATE_KEY] = {
            "caster_id": caster.id,
            "slot_level": area.slot_level,
            "rounds_left": caster.concentration_rounds_left,
            "double_location_id": session.location_id,
            "invisibility_active": any(s["spell"] == MISLEAD_INVIS_STATUS for s in caster.status_sources),
        }


def carry_mislead_to_combat(world_session: Any, combat_session: Any) -> AreaEffect | None:
    """Carry an active exploration Mislead concentration into combat with remaining rounds."""
    state = _get_mislead_state(world_session)
    if state is None or int(state.get("rounds_left", 0)) <= 0:
        return None
    cid = str(state.get("caster_id", ""))
    caster = combat_session.units.get(cid)
    if caster is None:
        return None
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    rem = int(state["rounds_left"])
    area = AreaEffect(
        id=f"{MISLEAD_ID}:{caster.id}",
        ability_id=MISLEAD_ID,
        source_id=caster.id,
        slot_level=int(state.get("slot_level", 5)),
        origin=origin,
        tiles=[origin],
        meta={
            "intangible": True,
            "invulnerable": True,
            "senses_active": True,
            "rounds_left": rem,
        },
    )
    caster.concentrating_ability = MISLEAD_ID
    caster.concentration_rounds_left = rem
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != MISLEAD_ID] + [area]
    if MISLEAD_ID not in caster.conditions:
        caster.conditions.append(MISLEAD_ID)
    caster.spell_modifiers[MISLEAD_ID] = {
        "invisibility_active": state["invisibility_active"],
        "double_x": origin.x,
        "double_y": origin.y,
        "senses_active": True,
    }
    # arena_copy retains the caster's original status source and remaining time.
    combat_session._refresh_area_projection()
    return area
