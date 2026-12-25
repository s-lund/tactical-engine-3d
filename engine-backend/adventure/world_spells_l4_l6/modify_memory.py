"""Exploration/world runtime for Modify Memory (authored menu, persistence, restoration, reload).

Source: Spell Descriptions → Modify Memory, rules/SRD_CC_v5.2.pdf, p. 150;
docs/c5-l4-l6-spell-adaptations.md (A1 + A2). See NOTICE.

Follows the #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]` (`verb="utility_spell"`)
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- Persists historical events (untouched) and per-target memory overlays in `session.equipment_state`
  across `WorldSnapshot` reload.
"""
from __future__ import annotations

from typing import Any

from models import Unit, Vec3, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l4_l6.modify_memory import (
    MEMORY_EDIT_PRESETS,
    RESTORATION_SPELLS,
    SPELL_ID,
    HistoricalEvent,
    validate_event_window,
)

_EQUIP_KEY = "modify_memory"
_PENDING_KEY = "modify_memory_pending"


def _has_spell(unit: Unit) -> bool:
    if SPELL_ID in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    return sel is not None and SPELL_ID in (sel.prepared or [])


def _store(session: Any) -> dict[str, Any]:
    eq = getattr(session, "equipment_state", None)
    if not isinstance(eq, dict):
        return {"events": {}, "memories": {}}
    box = eq.get(_EQUIP_KEY)
    if not isinstance(box, dict):
        box = {"events": {}, "memories": {}}
        eq[_EQUIP_KEY] = box
    box.setdefault("events", {})
    box.setdefault("memories", {})
    return box


def register_historical_event(session: Any, event: HistoricalEvent) -> None:
    """Record an immutable historical event in `session.equipment_state`."""
    _store(session)["events"][event.event_id] = {
        "event_id": event.event_id,
        "summary": event.summary,
        "days_ago": float(event.days_ago),
        "duration_minutes": int(event.duration_minutes),
    }


def get_historical_event(session: Any, event_id: str) -> HistoricalEvent | None:
    raw = _store(session)["events"].get(event_id)
    if not isinstance(raw, dict):
        return None
    return HistoricalEvent(
        event_id=str(raw["event_id"]),
        summary=str(raw["summary"]),
        days_ago=float(raw["days_ago"]),
        duration_minutes=int(raw["duration_minutes"]),
    )


def cast_modify_memory_in_world(
    session: Any,
    caster: Unit,
    *,
    target_id: str,
    target_name: str,
    event_id: str,
    preset_id: str,
    slot_level: int | None = None,
    target_wisdom: int = 10,
    fighting: bool = False,
    interrupted: bool = False,
    target_understands_language: bool = True,
    rng: Any | None = None,
) -> dict[str, Any]:
    """Cast Modify Memory in exploration: WIS save, event-window check, narration, & reload-safe store."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Modify Memory right now.")
    if preset_id not in MEMORY_EDIT_PRESETS:
        raise ValueError(f"Unknown Modify Memory preset: {preset_id}")
    event = get_historical_event(session, event_id)
    if event is None:
        raise ValueError(f"Unknown authored event: {event_id}")
    ranks = available_l4_l6_ranks(caster, 5)
    if not ranks:
        raise ValueError(f"{caster.name} has no level 5+ spell slot available.")
    rank = int(slot_level) if slot_level is not None else ranks[0]
    if rank < 5 or rank not in ranks:
        raise ValueError(f"Spell slot level {rank} is not available.")
    validate_event_window(event, rank)

    # Atomic slot spend after all validations pass.
    spend_l4_l6_slot(caster, rank)
    dc = unit_spell_save_dc(caster, SPELL_ID)
    dice = Dice(rng if rng is not None else getattr(session, "rng", None))
    probe = Unit(
        id=target_id,
        name=target_name,
        kind="river_bandit",
        controller="ai",
        position=Vec3(x=0, y=0, z=0),
        wisdom=target_wisdom,
    )
    save = resolve_save(
        dice,
        target=probe,
        score=target_wisdom,
        dc=dc,
        ability="WIS",
        advantage=fighting,
    )
    if save.success:
        if hasattr(session, "_note_learned"):
            session._note_learned(
                f"{caster.name} casts Modify Memory (L{rank}), but {target_name} resists "
                f"(WIS {save.total} vs DC {dc}) and remembers everything."
            )
        return {"applied": False, "reason": "saved", "save_total": save.total, "dc": dc}
    if interrupted:
        return {"applied": False, "reason": "interrupted", "save_total": save.total, "dc": dc}
    if not target_understands_language:
        return {"applied": False, "reason": "language_barrier", "save_total": save.total, "dc": dc}

    preset = MEMORY_EDIT_PRESETS[preset_id]
    key = f"{target_id}:{event_id}"
    entry = {
        "target_id": target_id,
        "target_name": target_name,
        "event_id": event_id,
        "preset_id": preset.preset_id,
        "mode": preset.mode,
        "modified_summary": preset.modified_summary,
        "illogical": preset.illogical,
        "active": not preset.illogical,
        "restored": False,
        "slot_level": rank,
    }
    _store(session)["memories"][key] = entry
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} alters {target_name}'s memory of '{event.summary}' ({preset.label})."
        )
    return {"applied": not preset.illogical, "reason": "illogical_dismissed" if preset.illogical else "ok", "entry": entry}


def query_remembered_event(session: Any, target_id: str, event_id: str) -> dict[str, Any]:
    """Return what `target_id` currently recalls vs the untouched historical event."""
    event = get_historical_event(session, event_id)
    if event is None:
        raise ValueError(f"Unknown historical event: {event_id}")
    mem = _store(session)["memories"].get(f"{target_id}:{event_id}")
    if isinstance(mem, dict) and mem.get("active") and not mem.get("restored"):
        return {
            "event_id": event_id,
            "recalled_summary": mem["modified_summary"],
            "is_modified": True,
            "mode": mem["mode"],
            "true_historical_summary": event.summary,
        }
    return {
        "event_id": event_id,
        "recalled_summary": event.summary,
        "is_modified": False,
        "mode": None,
        "true_historical_summary": event.summary,
    }


def restore_world_memory(
    session: Any,
    target_id: str,
    event_id: str,
    *,
    spell_id: str,
) -> bool:
    """SRD p. 150: Remove Curse or Greater Restoration restores the creature's true memory."""
    if spell_id not in RESTORATION_SPELLS:
        raise ValueError("Only Remove Curse or Greater Restoration restores modified memories.")
    mem = _store(session)["memories"].get(f"{target_id}:{event_id}")
    if not isinstance(mem, dict) or not mem.get("active"):
        return False
    mem["active"] = False
    mem["restored"] = True
    mem["restored_by"] = spell_id
    return True


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Modify Memory exploration menu (`verb='utility_spell'`)."""
    eq = getattr(session, "equipment_state", None)
    pending = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None
    rows: list[WorldActionView] = []
    if isinstance(pending, dict) and pending.get("caster_id") in units:
        cid = str(pending["caster_id"])
        caster = units[cid]
        for pid, preset in MEMORY_EDIT_PRESETS.items():
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{cid}:cast:{pid}",
                    label=f"Modify Memory ({caster.name}): {preset.label}",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{cid}:cancel",
                label="Cancel Modify Memory",
                verb="utility_spell",
                enabled=True,
            )
        )
        return rows

    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _has_spell(unit):
            continue
        ranks = available_l4_l6_ranks(unit, 5)
        enabled = bool(ranks)
        reason = None if enabled else "Requires a level 5+ spell slot."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{unit.id}:open",
                label=f"Cast Modify Memory ({unit.name})",
                verb="utility_spell",
                enabled=enabled,
                reason=reason,
            )
        )
    return rows


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit | None,
    target: Unit | None,
    units: dict[str, Unit],
) -> bool:
    """Handle `spell-w5:modify_memory:<caster_id>:open|cancel|cast:<preset_id>`."""
    del target, units
    if spell_id != SPELL_ID or caster is None:
        return False
    parts = action_id.split(":")
    sub = parts[3] if len(parts) >= 4 else "cast"
    eq = getattr(session, "equipment_state", None)

    if sub == "open":
        if not available_l4_l6_ranks(caster, 5):
            raise ValueError(f"{caster.name} has no level 5+ spell slot available.")
        if isinstance(eq, dict):
            eq[_PENDING_KEY] = {"caster_id": caster.id}
        return True

    if sub == "cancel":
        if isinstance(eq, dict):
            eq.pop(_PENDING_KEY, None)
        return True

    preset_id = parts[4] if sub == "cast" and len(parts) >= 5 else "erase_intrusion"
    # Ensure a default authored event exists at the current location if none registered yet.
    events = _store(session)["events"]
    if events:
        event_id = next(iter(events))
    else:
        event_id = f"recent_meeting:{getattr(session, 'location_id', 'here')}"
        register_historical_event(
            session,
            HistoricalEvent(event_id, "Witnessed the party arriving at this location.", 0.1, 5),
        )
    if isinstance(eq, dict):
        eq.pop(_PENDING_KEY, None)
    cast_modify_memory_in_world(
        session,
        caster,
        target_id="witness_npc",
        target_name="Local Witness",
        event_id=event_id,
        preset_id=preset_id,
    )
    return True
