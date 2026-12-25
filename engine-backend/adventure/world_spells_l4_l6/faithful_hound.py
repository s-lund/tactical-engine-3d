"""Exploration/world consumer for Faithful Hound (single backend clock + save/reload).

Source: Spell Descriptions → Faithful Hound, rules/SRD_CC_v5.2.pdf, p. 129; see NOTICE.

Exports the #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]`
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `tick_effects(session, rounds) -> None`
- `carry_hound_to_combat(world_session, combat_session, caster, origin) -> AreaEffect | None`
"""
from __future__ import annotations

from typing import Any

from models import AreaEffect, Unit, Vec2, WorldActionView
from srd.spells_l4_l6.faithful_hound import (
    DEFAULT_PASSWORD,
    EIGHT_HOURS_ROUNDS,
    MAX_SEPARATION_FEET,
    SPELL_ID,
)


def _lowest_l4_plus_slot(unit: Unit) -> int | None:
    for rank in (4, 5, 6):
        if getattr(unit, f"spell_slots_{rank}", 0) > 0:
            return rank
    return None


def _spend_slot(unit: Unit, rank: int) -> None:
    attr = f"spell_slots_{rank}"
    cur = getattr(unit, attr, 0)
    if cur <= 0:
        raise ValueError(f"{unit.name} has no level-{rank} spell slots remaining.")
    setattr(unit, attr, cur - 1)


def _has_spell(unit: Unit) -> bool:
    if SPELL_ID in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    return sel is not None and SPELL_ID in sel.prepared


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Offer Cast Faithful Hound during exploration for eligible casters with L4+ slots."""
    rows: list[WorldActionView] = []
    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _has_spell(unit):
            continue
        rank = _lowest_l4_plus_slot(unit)
        enabled = rank is not None
        reason = None if enabled else "Requires a level 4+ spell slot."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{unit.id}",
                label=f"Cast Faithful Hound ({unit.name}, 8h watchdog)",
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
    """Handle `spell-w5:faithful_hound:<caster_id>` using the single world elapsed clock."""
    del action_id, target, units
    if spell_id != SPELL_ID or caster is None:
        return False
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Faithful Hound right now.")
    rank = _lowest_l4_plus_slot(caster)
    if rank is None:
        raise ValueError(f"{caster.name} has no level 4+ spell slot for Faithful Hound.")
    _spend_slot(caster, rank)
    now = int(getattr(session, "elapsed_rounds", 0))
    location = getattr(session, "location", "")
    caster.spell_modifiers[SPELL_ID] = {
        "active": True,
        "caster_id": caster.id,
        "location": location,
        "expires_round": now + EIGHT_HOURS_ROUNDS,
        "rounds_left": EIGHT_HOURS_ROUNDS,
        "password": DEFAULT_PASSWORD,
        "distance_feet": 0,
        "visible_to": [caster.id],
        "intangible": True,
        "invulnerable": True,
        "truesight_feet": 30,
    }
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} conjures a Faithful Hound to watch {location or 'this area'} "
            f"(8 hours, 30-ft Truesight, ends if >300 ft away)."
        )
    return True


def set_hound_separation_feet(session: Any, caster: Unit, distance_feet: int) -> bool:
    """Update caster-to-hound separation in exploration; returns True if >300 ft expired it."""
    meta = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(meta, dict) or not meta.get("active"):
        return False
    meta["distance_feet"] = max(0, int(distance_feet))
    if meta["distance_feet"] > MAX_SEPARATION_FEET:
        caster.spell_modifiers.pop(SPELL_ID, None)
        if hasattr(session, "_note_learned"):
            session._note_learned(
                f"{caster.name}'s Faithful Hound vanishes (more than 300 feet away)."
            )
        return True
    return False


def tick_effects(session: Any, rounds: int) -> None:
    """Advance Faithful Hound on the single backend clock; expire on 8h or >300 ft separation."""
    del rounds
    now = int(getattr(session, "elapsed_rounds", 0))
    units_fn = getattr(session, "_resource_units", None)
    units = units_fn() if callable(units_fn) else {}
    for unit in units.values():
        meta = unit.spell_modifiers.get(SPELL_ID)
        if not isinstance(meta, dict) or not meta.get("active"):
            continue
        expires_round = int(meta.get("expires_round", 0))
        distance_feet = int(meta.get("distance_feet", 0))
        if now >= expires_round or distance_feet > MAX_SEPARATION_FEET:
            unit.spell_modifiers.pop(SPELL_ID, None)
            if hasattr(session, "_note_learned"):
                reason = "more than 300 feet away" if distance_feet > MAX_SEPARATION_FEET else "8-hour duration ended"
                session._note_learned(f"{unit.name}'s Faithful Hound vanishes ({reason}).")
        else:
            meta["rounds_left"] = max(0, expires_round - now)


def carry_hound_to_combat(
    world_session: Any,
    combat_session: Any,
    caster: Unit,
    origin: Vec2,
) -> AreaEffect | None:
    """Carry an active exploration Faithful Hound into combat with remaining single-clock rounds."""
    meta = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(meta, dict) or not meta.get("active"):
        return None
    now = int(getattr(world_session, "elapsed_rounds", 0))
    expires_round = int(meta.get("expires_round", now + int(meta.get("rounds_left", 0))))
    remaining = expires_round - now
    if remaining <= 0 or int(meta.get("distance_feet", 0)) > MAX_SEPARATION_FEET:
        caster.spell_modifiers.pop(SPELL_ID, None)
        return None
    area = AreaEffect(
        id=f"{SPELL_ID}:{caster.id}",
        ability_id=SPELL_ID,
        source_id=caster.id,
        slot_level=4,
        origin=Vec2(x=origin.x, y=origin.y),
        tiles=[Vec2(x=origin.x, y=origin.y)],
        meta={
            "non_concentration": True,
            "rounds_left": remaining,
            "password": str(meta.get("password", DEFAULT_PASSWORD)),
            "password_holders": [
                u.id for u in combat_session.units.values() if u.controller == caster.controller
            ],
            "barking": False,
            "intangible": True,
            "invulnerable": True,
            "visible_only_to": caster.id,
            "truesight_feet": 30,
        },
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != SPELL_ID] + [area]
    combat_session._refresh_area_projection()
    return area
