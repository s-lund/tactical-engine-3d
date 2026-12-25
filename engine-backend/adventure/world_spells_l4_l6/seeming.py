"""Exploration consumer and single-clock bridge for Seeming (TKT-94).

Grounded in:
  - Spell Descriptions -> Seeming, rules/SRD_CC_v5.2.pdf, pp. 160-161
  - Illusion precedent in docs/c2-combat-spells.md (explicit disguise presets)
  - Persists per-recipient disguises in `session.equipment_state['seeming_disguises']`
    across `WorldSnapshot` reload on the single 8-hour (4800-round) clock and
    carries them seamlessly across exploration->combat transitions.
"""
from __future__ import annotations

from typing import Any

from models import Unit, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.seeming import (
    SEEMING_DURATION_ROUNDS,
    SEEMING_ID,
    SEEMING_PRESETS,
    SeemingDisguise,
    validate_seeming_preset,
)

SEEMING_STATE_KEY = "seeming_disguises"


def _caster_knows_seeming(caster: Unit) -> bool:
    if SEEMING_ID in (caster.granted_abilities or ()):
        return True
    sel = caster.spell_selection
    if sel is None:
        return False
    # Seeming is NOT a Ritual spell (SRD p. 160), so Wizards must have it prepared.
    return SEEMING_ID in (sel.prepared or ())


def utility_actions(session: Any, units: dict[str, Unit] | list[Unit]) -> list[WorldActionView]:
    """Expose Seeming disguise preset actions (`verb='utility_spell'`) in WorldSession."""
    del session
    unit_list = list(units.values()) if isinstance(units, dict) else list(units)
    rows: list[WorldActionView] = []
    for caster in unit_list:
        if caster.hp <= 0 or caster.dead or not _caster_knows_seeming(caster):
            continue
        has_slot = bool(available_l4_l6_ranks(caster, 5))
        for pid, label in list(SEEMING_PRESETS.items())[:3]:
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SEEMING_ID}:{caster.id}:{pid}",
                    label=f"Cast Seeming: {label} ({caster.name}, Level 5 slot, 8 hr)",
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
    """Handle `spell-w5:seeming:<caster_id>:<preset>` in WorldSession."""
    del target
    if spell_id != SEEMING_ID or caster is None:
        return False
    parts = action_id.split(":", 3)
    if len(parts) < 4:
        raise ValueError(f"Malformed Seeming world action: {action_id!r}")
    preset = validate_seeming_preset(parts[3])
    ranks = available_l4_l6_ranks(caster, 5)
    if not ranks:
        raise ValueError(f"{caster.name} has no level 5+ spell slot available.")
    spend_l4_l6_slot(caster, ranks[0])

    dc = unit_spell_save_dc(caster, SEEMING_ID)
    party_units = (
        list(units.values())
        if isinstance(units, dict)
        else (list(session._resource_units().values()) if hasattr(session, "_resource_units") else [caster])
    )
    persisted: dict[str, dict[str, Any]] = {}
    for member in party_units:
        if member.hp <= 0 or member.dead:
            continue
        disguise = SeemingDisguise(
            target_id=member.id,
            caster_id=caster.id,
            spell_save_dc=dc,
            preset=preset,
            rounds_left=SEEMING_DURATION_ROUNDS,
            disbelieved_by=[caster.id],
        )
        persisted[member.id] = disguise.to_dict()
        member.spell_modifiers[SEEMING_ID] = disguise.to_dict()
        if "seeming_disguised" not in member.conditions:
            member.conditions.append("seeming_disguised")
    if hasattr(session, "_elapse"):
        session._elapse(1)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds += 1
    session.equipment_state[SEEMING_STATE_KEY] = persisted
    if hasattr(session, "log") and isinstance(session.log, list):
        session.log.append(
            f"{caster.name} casts Seeming ({SEEMING_PRESETS[preset]}, 8 hours) on {len(persisted)} party member(s)."
        )
    return True


def tick_effects(session: Any, rounds: int) -> None:
    """Advance the single 8-hour clock for Seeming disguises; clear on expiry."""
    raw = session.equipment_state.get(SEEMING_STATE_KEY)
    if not isinstance(raw, dict) or not raw:
        return
    kept: dict[str, dict[str, Any]] = {}
    units = session._resource_units() if hasattr(session, "_resource_units") else {}
    for uid, entry in raw.items():
        if not isinstance(entry, dict):
            continue
        disguise = SeemingDisguise.from_dict(entry)
        disguise.rounds_left = max(0, disguise.rounds_left - max(0, int(rounds)))
        if disguise.rounds_left > 0:
            data = disguise.to_dict()
            kept[uid] = data
            u = units.get(uid)
            if u is not None:
                u.spell_modifiers[SEEMING_ID] = dict(data)
        else:
            u = units.get(uid)
            if u is not None:
                u.spell_modifiers.pop(SEEMING_ID, None)
                u.conditions = [c for c in u.conditions if c != "seeming_disguised"]
    if kept:
        session.equipment_state[SEEMING_STATE_KEY] = kept
    else:
        session.equipment_state.pop(SEEMING_STATE_KEY, None)


def carry_seeming_to_combat(world_session: Any, combat_session: Any) -> int:
    """Carry active exploration Seeming disguises with remaining rounds into combat."""
    raw = getattr(world_session, "equipment_state", {}).get(SEEMING_STATE_KEY)
    if not isinstance(raw, dict):
        return 0
    carried = 0
    for uid, entry in raw.items():
        if not isinstance(entry, dict) or int(entry.get("rounds_left", 0)) <= 0:
            continue
        unit = combat_session.units.get(uid)
        if unit is not None:
            unit.spell_modifiers[SEEMING_ID] = dict(entry)
            if "seeming_disguised" not in unit.conditions:
                unit.conditions.append("seeming_disguised")
            carried += 1
    if carried > 0:
        from game_spells_l4_l6.seeming import _sync_seeming_study_presence
        _sync_seeming_study_presence(combat_session)
    return carried
