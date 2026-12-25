"""Exploration/world runtime for Creation (bounded catalog, transfer, component failure, reload).

Source: Spell Descriptions → Creation, rules/SRD_CC_v5.2.pdf, p. 121;
docs/c5-l4-l6-spell-adaptations.md (A3). See NOTICE.

Follows the #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]`
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `tick_effects(session, rounds) -> None`
"""
from __future__ import annotations

from typing import Any
from uuid import uuid4

from models import Unit, WorldActionView
from srd.spells_l4_l6.creation import (
    CAST_TIME_ROUNDS,
    CREATION_CATALOG,
    SPELL_ID,
    max_cube_feet,
    validate_creation_request,
)

# Common mundane materials/forms an adventurer has seen prior to exotic rare metals.
# Exotic materials (adamantine_or_mithral) require explicit runtime discovery or carried gear.
DEFAULT_SEEN_MATERIALS: frozenset[str] = frozenset({
    "vegetable_matter",
    "stone_or_crystal",
    "precious_metals",
    "gems",
})
DEFAULT_SEEN_FORMS: frozenset[str] = frozenset({
    "hemp_rope",
    "wooden_plank",
    "stone_block",
    "silver_key",
    "diamond_prism",
    "jeweled_box",
    "gilded_stone_seal",
    "stone_bridge_span",
})


def record_creation_familiarity(
    session: Any,
    *,
    forms: set[str] | list[str] | tuple[str, ...] = (),
    materials: set[str] | list[str] | tuple[str, ...] = (),
    replace: bool = False,
) -> dict[str, list[str]]:
    """Persist caster/party Creation familiarity in `session.equipment_state` (survives reload)."""
    eq = getattr(session, "equipment_state", None)
    if not isinstance(eq, dict):
        raise ValueError("Session does not support equipment_state persistence.")
    state = eq.setdefault("creation_familiarity", {})
    if not isinstance(state, dict):
        state = {}
        eq["creation_familiarity"] = state
    if replace:
        state["strict"] = True
        state["forms"] = sorted(set(forms))
        state["materials"] = sorted(set(materials))
    else:
        existing_forms = set(state.get("forms", ()))
        existing_materials = set(state.get("materials", ()))
        state["forms"] = sorted(existing_forms | set(forms))
        state["materials"] = sorted(existing_materials | set(materials))
    return {"forms": list(state["forms"]), "materials": list(state["materials"])}


def resolve_caster_familiarity(session: Any, caster: Unit) -> tuple[set[str], set[str]]:
    """Derive runtime Creation familiarity from real party/campaign state (SRD p. 121)."""
    eq = getattr(session, "equipment_state", None)
    fam = eq.get("creation_familiarity") if isinstance(eq, dict) else None
    if isinstance(fam, dict) and fam.get("strict"):
        return set(fam.get("forms", ())), set(fam.get("materials", ()))

    seen_forms = set(DEFAULT_SEEN_FORMS)
    seen_materials = set(DEFAULT_SEEN_MATERIALS)
    if isinstance(fam, dict):
        seen_forms.update(fam.get("forms", ()))
        seen_materials.update(fam.get("materials", ()))

    # Inspect real party inventory / caster spell_modifiers for exotic materials (mithral/adamantine).
    inventory = getattr(session, "inventory", None)
    inv_keys: list[str] = []
    if isinstance(inventory, dict):
        inv_keys.extend(str(k).lower() for k, qty in inventory.items() if qty)
    elif isinstance(inventory, (list, set, tuple)):
        inv_keys.extend(str(k).lower() for k in inventory)
    if any("mithral" in k or "adamantine" in k for k in inv_keys):
        seen_materials.add("adamantine_or_mithral")
        if any("mithral" in k for k in inv_keys):
            seen_forms.add("mithral_chain")
        if any("adamantine" in k for k in inv_keys):
            seen_forms.add("adamantine_beam")

    unit_fam = getattr(caster, "spell_modifiers", {}).get("creation_familiarity")
    if isinstance(unit_fam, dict):
        seen_forms.update(unit_fam.get("forms", ()))
        seen_materials.update(unit_fam.get("materials", ()))
    return seen_forms, seen_materials


def _highest_l5_plus_slot(unit: Unit) -> int | None:
    for rank in (6, 5):
        if getattr(unit, f"spell_slots_{rank}", 0) > 0:
            return rank
    return None


def _available_l5_plus_slot(unit: Unit, requested_rank: int | None = None, *, min_rank: int = 5) -> int | None:
    if requested_rank is not None:
        if requested_rank not in (5, 6) or requested_rank < min_rank:
            return None
        return requested_rank if getattr(unit, f"spell_slots_{requested_rank}", 0) > 0 else None
    for rank in (5, 6):
        if rank >= min_rank and getattr(unit, f"spell_slots_{rank}", 0) > 0:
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


def _created_bag(unit: Unit) -> dict[str, dict[str, Any]]:
    return unit.spell_modifiers.setdefault("created_objects", {})


def cast_creation(
    session: Any,
    caster: Unit,
    template_id: str,
    *,
    slot_level: int | None = None,
    seen_forms: set[str] | None = None,
    seen_materials: set[str] | None = None,
    object_id: str | None = None,
) -> dict[str, Any]:
    """Cast Creation (1 min, L5+ slot); validates size, materials, and runtime familiarity atomically."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Creation right now.")
    if template_id not in CREATION_CATALOG:
        raise ValueError(f"Unknown Creation template: {template_id}")
    tpl_hint = CREATION_CATALOG[template_id]
    min_rank = 6 if tpl_hint.cube_feet > 5 else 5
    rank = _available_l5_plus_slot(caster, slot_level, min_rank=min_rank if slot_level is None else 5)
    if rank is None:
        raise ValueError(
            f"{caster.name} has no eligible level {slot_level or f'{min_rank}+'} spell slot for Creation."
        )
    if seen_forms is None or seen_materials is None:
        runtime_forms, runtime_materials = resolve_caster_familiarity(session, caster)
        effective_forms = runtime_forms if seen_forms is None else seen_forms
        effective_materials = runtime_materials if seen_materials is None else seen_materials
    else:
        effective_forms, effective_materials = seen_forms, seen_materials

    tpl, duration_rounds = validate_creation_request(
        template_id,
        slot_level=rank,
        seen_forms=effective_forms,
        seen_materials=effective_materials,
    )

    # Atomic spend after all validations succeed.
    _spend_slot(caster, rank)
    if callable(getattr(session, "_elapse", None)):
        session._elapse(CAST_TIME_ROUNDS)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds = int(session.elapsed_rounds) + CAST_TIME_ROUNDS
    now = int(getattr(session, "elapsed_rounds", 0))

    oid = object_id or f"created:{template_id}:{uuid4().hex[:8]}"
    record: dict[str, Any] = {
        "object_id": oid,
        "template_id": tpl.template_id,
        "name": tpl.name,
        "materials": list(tpl.materials),
        "cube_feet": tpl.cube_feet,
        "slot_level": rank,
        "created_by_spell": SPELL_ID,
        "caster_id": caster.id,
        "owner_id": caster.id,
        "created_round": now,
        "duration_rounds": duration_rounds,
        "expires_round": now + duration_rounds,
    }
    _created_bag(caster)[oid] = record
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} creates {tpl.name} ({tpl.cube_feet}-ft Cube, "
            f"{duration_rounds} rounds; cannot serve as a spell Material component)."
        )
    return record


def transfer_created_object(
    from_unit: Unit,
    to_unit: Unit,
    object_id: str,
) -> dict[str, Any]:
    """Transfer a created object exclusively from one party member to another (no duplication)."""
    src = _created_bag(from_unit)
    if object_id not in src:
        raise ValueError(f"Created object {object_id} is not held by {from_unit.name}.")
    obj = src.pop(object_id)
    obj["owner_id"] = to_unit.id
    _created_bag(to_unit)[object_id] = obj
    return obj


def use_as_spell_component(holder: Unit, object_id: str) -> dict[str, Any]:
    """SRD p. 121: Using any object created by Creation as a Material component causes the spell to fail."""
    bag = holder.spell_modifiers.get("created_objects")
    if isinstance(bag, dict) and object_id in bag:
        obj = bag[object_id]
        if obj.get("created_by_spell") == SPELL_ID:
            return {
                "ok": False,
                "spell_failed": True,
                "reason": (
                    f"{obj['name']} was created by Creation; using it as a Material component "
                    f"causes the other spell to fail (SRD p. 121)."
                ),
            }
    return {"ok": True, "spell_failed": False, "reason": None}


def tick_effects(session: Any, rounds: int) -> None:
    """Remove expired Creation objects across ALL party members (even after transfer or reload)."""
    now = int(getattr(session, "elapsed_rounds", 0)) + max(0, int(rounds))
    units_fn = getattr(session, "_resource_units", None)
    units = units_fn() if callable(units_fn) else {}
    for unit in units.values():
        bag = unit.spell_modifiers.get("created_objects")
        if not isinstance(bag, dict):
            continue
        expired_ids = [
            oid
            for oid, obj in bag.items()
            if isinstance(obj, dict) and now >= int(obj.get("expires_round", 0))
        ]
        for oid in expired_ids:
            removed = bag.pop(oid)
            if hasattr(session, "_note_learned"):
                session._note_learned(
                    f"Created {removed.get('name', oid)} held by {unit.name} dissolves into shadow."
                )


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Creation exploration submenu and selectable catalog templates for Sorcerer/Wizard casters."""
    eq = getattr(session, "equipment_state", None)
    pending_uid = eq.get("creation_pending") if isinstance(eq, dict) else None
    rows: list[WorldActionView] = []
    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _has_spell(unit):
            continue
        highest_rank = _highest_l5_plus_slot(unit)
        if pending_uid == unit.id:
            seen_forms, seen_materials = resolve_caster_familiarity(session, unit)
            for tpl in CREATION_CATALOG.values():
                enabled = True
                reason: str | None = None
                if highest_rank is None:
                    enabled = False
                    reason = "Requires a level 5+ spell slot."
                else:
                    try:
                        validate_creation_request(
                            tpl.template_id,
                            slot_level=highest_rank,
                            seen_forms=seen_forms,
                            seen_materials=seen_materials,
                        )
                    except ValueError as exc:
                        enabled = False
                        reason = str(exc)
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:cast:{tpl.template_id}",
                        label=f"Create {tpl.name} ({tpl.cube_feet}-ft Cube, {unit.name})",
                        verb="utility_spell",
                        enabled=enabled,
                        reason=reason,
                    )
                )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:cancel",
                    label=f"Cancel Creation ({unit.name})",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        else:
            enabled = highest_rank is not None
            reason = None if enabled else "Requires a level 5+ spell slot."
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:open",
                    label=f"Cast Creation ({unit.name}, 1 minute)",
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
    """Handle `spell-w5:creation:<caster_id>:(open|cancel|cast:<template_id>[:<slot>]|<template_id>)`."""
    del target, units
    if spell_id != SPELL_ID or caster is None:
        return False
    eq = getattr(session, "equipment_state", None)
    parts = action_id.split(":")
    if len(parts) == 3 or (len(parts) == 4 and parts[3] == "open"):
        if isinstance(eq, dict):
            eq["creation_pending"] = caster.id
        return True
    if len(parts) == 4 and parts[3] == "cancel":
        if isinstance(eq, dict):
            eq.pop("creation_pending", None)
        return True
    if len(parts) >= 5 and parts[3] == "cast":
        template_id = parts[4]
        slot_level = int(parts[5]) if len(parts) >= 6 else None
        if isinstance(eq, dict):
            eq.pop("creation_pending", None)
        cast_creation(session, caster, template_id, slot_level=slot_level)
        return True
    if len(parts) == 4:
        template_id = parts[3]
        if isinstance(eq, dict):
            eq.pop("creation_pending", None)
        cast_creation(session, caster, template_id)
        return True
    raise ValueError(f"Invalid Creation action: {action_id}")
