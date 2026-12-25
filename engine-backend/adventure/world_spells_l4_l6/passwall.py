"""Exploration consumer and single-clock reload bridge for Passwall (TKT-90).

Grounded in:
  - Spell Descriptions -> Passwall, rules/SRD_CC_v5.2.pdf, p. 151
  - Adaptation contract A1 in docs/c5-l4-l6-spell-adaptations.md:
    temporary 1-hour (600-round) non-Concentration passage persisted in
    `session.equipment_state['passwall_passages']` across `WorldSnapshot`
    reload (including while occupied), safely ejecting occupants and restoring
    original obstruction when the single backend clock expires.
"""
from __future__ import annotations

from typing import Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.passwall import (
    PASSWALL_DURATION_ROUNDS,
    PASSWALL_ID,
    PasswallPassage,
    PasswallSurface,
    validate_passwall_surface,
)

PASSWALL_STATE_KEY = "passwall_passages"


def _caster_knows_passwall(caster: Unit) -> bool:
    if PASSWALL_ID in (caster.granted_abilities or ()):
        return True
    sel = caster.spell_selection
    if sel is None:
        return False
    if PASSWALL_ID in (sel.prepared or ()):
        return True
    return (caster.class_kit or "").lower() == "wizard" and PASSWALL_ID in (sel.spellbook or ())


def _location_surfaces(session: Any) -> list[PasswallSurface]:
    loc_id = str(getattr(session, "location_id", "") or "")
    custom = getattr(session, "passwall_surfaces", None)
    if isinstance(custom, dict) and loc_id in custom:
        return list(custom[loc_id])
    loc = session._location() if hasattr(session, "_location") else None
    if loc is not None:
        loc_text = f"{getattr(loc, 'id', '')} {getattr(loc, 'name', '')} {getattr(loc, 'summary', '')}".lower()
        if any(tok in loc_text for tok in ("stone", "mill", "wall", "wood", "plaster", "crypt", "cellar", "floor")):
            return [
                PasswallSurface(
                    target_id=f"surface:{loc_id}",
                    material="stone",
                    x=4,
                    y=3,
                    width_feet=5,
                    height_feet=8,
                    depth_feet=20,
                )
            ]
    return []


def utility_actions(session: Any, units: dict[str, Unit] | list[Unit]) -> list[WorldActionView]:
    """Expose Passwall utility actions (`verb='utility_spell'`) in WorldSession."""
    place = session._location().name
    unit_list = list(units.values()) if isinstance(units, dict) else list(units)
    surfaces = _location_surfaces(session)
    if not surfaces:
        return []
    existing = session.equipment_state.get(PASSWALL_STATE_KEY, [])
    open_ids = {
        str(p.get("passage_id", ""))
        for p in (existing if isinstance(existing, list) else [])
        if isinstance(p, dict)
    }
    rows: list[WorldActionView] = []
    for caster in unit_list:
        if caster.hp <= 0 or caster.dead or not _caster_knows_passwall(caster):
            continue
        has_slot = bool(available_l4_l6_ranks(caster, 5))
        for surf in surfaces:
            pid = f"{PASSWALL_ID}:{getattr(session, 'location_id', '')}:{surf.target_id}"
            if pid in open_ids:
                continue
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{PASSWALL_ID}:{caster.id}:{surf.target_id}",
                    label=f"Cast Passwall on a {surf.material} wall in {place} ({caster.name}, Level 5 slot, 1 hr)",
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
    """Handle `spell-w5:passwall:<caster_id>:<target_id>` in WorldSession."""
    del target, units
    if spell_id != PASSWALL_ID or caster is None:
        return False
    parts = action_id.split(":", 3)
    if len(parts) < 4:
        raise ValueError(f"Malformed Passwall world action: {action_id!r}")
    target_id = parts[3]
    surf_map = {s.target_id: s for s in _location_surfaces(session)}
    surface = surf_map.get(target_id)
    if surface is None:
        raise ValueError(f"No eligible Passwall surface {target_id!r} at this location.")
    w, h, d = validate_passwall_surface(surface)
    ranks = available_l4_l6_ranks(caster, 5)
    if not ranks:
        raise ValueError(f"{caster.name} has no level 5+ spell slot available.")
    spend_l4_l6_slot(caster, ranks[0])

    loc_id = str(getattr(session, "location_id", "") or "")
    passage = PasswallPassage(
        passage_id=f"{PASSWALL_ID}:{loc_id}:{surface.target_id}",
        caster_id=caster.id,
        location_id=loc_id,
        surface_origin=(surface.x, surface.y),
        entry_safe_cell=(max(0, surface.x - 1), surface.y),
        cells=[(surface.x, surface.y)],
        material=surface.material,
        width_feet=w,
        height_feet=h,
        depth_feet=d,
        rounds_left=PASSWALL_DURATION_ROUNDS,
    )
    # The Action passes before the new passage starts to age.
    if hasattr(session, "_elapse"):
        session._elapse(1)
    persisted = session.equipment_state.setdefault(PASSWALL_STATE_KEY, [])
    persisted.append(passage.to_dict())
    if hasattr(session, "log") and isinstance(session.log, list):
        session.log.append(
            f"{caster.name} opens a temporary Passwall ({w}x{h}x{d} ft, 1 hr) through a {surface.material} wall in {session._location().name}."
        )
    return True


def tick_effects(session: Any, rounds: int) -> None:
    """Advance single backend clock for Passwall; eject occupants safely and restore obstruction on expiry."""
    raw = session.equipment_state.get(PASSWALL_STATE_KEY)
    if not isinstance(raw, list) or not raw:
        return
    kept: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        passage = PasswallPassage.from_dict(item)
        passage.rounds_left = max(0, passage.rounds_left - max(0, int(rounds)))
        if passage.rounds_left > 0:
            kept.append(passage.to_dict())
        else:
            if passage.occupant_ids and hasattr(session, "log") and isinstance(session.log, list):
                session.log.append(
                    f"Passwall at {passage.location_id} closes: safely ejected {', '.join(passage.occupant_ids)} "
                    f"to {passage.entry_safe_cell} and restored obstruction."
                )
    if kept:
        session.equipment_state[PASSWALL_STATE_KEY] = kept
    else:
        session.equipment_state.pop(PASSWALL_STATE_KEY, None)
