"""WorldSession exploration consumer for Fabricate (Level 4 Transmutation, Wizard).

Canonical source: Spell Descriptions → Fabricate (p. 129),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Bounded recipe/item catalog adaptation: docs/c5-l4-l6-spell-adaptations.md (A3, A4).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from models import ItemStack, Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.fabricate import (
    FABRICATE_CASTING_ROUNDS,
    FABRICATE_RECIPES,
    FabricateRecipe,
    validate_fabricate_constraints,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession


def _unit_has_fabricate(unit: Unit) -> bool:
    if "fabricate" in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    return sel is not None and "fabricate" in (sel.prepared or [])


def _count_carried(session: WorldSession, item_id: str) -> int:
    total = 0
    for slot in getattr(session, "party_slots", ()):
        rec = getattr(slot, "record", None)
        if rec is None:
            continue
        for stack in rec.carried:
            if stack.id == item_id:
                total += int(stack.qty)
    return total


def _consume_carried(session: WorldSession, item_id: str, qty: int) -> None:
    """Remove exactly ``qty`` units of ``item_id`` across party carried inventory."""
    remaining = qty
    for slot in getattr(session, "party_slots", ()):
        rec = getattr(slot, "record", None)
        if rec is None or remaining <= 0:
            continue
        kept: list[ItemStack] = []
        for stack in rec.carried:
            if stack.id == item_id and remaining > 0:
                take = min(int(stack.qty), remaining)
                remaining -= take
                left = int(stack.qty) - take
                if left > 0:
                    kept.append(stack.model_copy(update={"qty": left}))
            else:
                kept.append(stack)
        rec.carried = kept
    if remaining != 0:
        raise ValueError(f"Insufficient {item_id} to complete Fabricate.")


def _grant_carried(session: WorldSession, caster_id: str, item_id: str, name: str, qty: int) -> None:
    """Add ``qty`` units of fabricated output to the caster's carried inventory once."""
    target_slot = next(
        (s for s in getattr(session, "party_slots", ()) if s.id == caster_id and s.record is not None),
        None,
    )
    if target_slot is None:
        target_slot = next(
            (s for s in getattr(session, "party_slots", ()) if s.record is not None),
            None,
        )
    if target_slot is None or target_slot.record is None:
        raise ValueError("No party inventory available to receive fabricated object.")
    rec = target_slot.record
    for idx, stack in enumerate(rec.carried):
        if stack.id == item_id:
            rec.carried[idx] = stack.model_copy(update={"qty": int(stack.qty) + qty})
            return
    rec.carried.append(ItemStack(id=item_id, name=name, qty=qty))


def _caster_can_see_materials(session: WorldSession, caster: Unit) -> bool:
    if "blinded" in caster.conditions:
        return False
    loc = session._location() if hasattr(session, "_location") else None
    lighting = getattr(loc, "lighting", "bright") if loc is not None else "bright"
    if lighting != "dark":
        return True
    if getattr(caster, "darkvision_feet", 0) > 0:
        return True
    if hasattr(session, "_party_has_light"):
        return bool(session._party_has_light())
    return False


def _recipe_reason(session: WorldSession, caster: Unit, recipe: FabricateRecipe) -> tuple[bool, str | None, str]:
    ranks = available_l4_l6_ranks(caster, 4)
    slot_cost = f"L{ranks[0]} slot" if ranks else "L4+ slot"
    if not ranks:
        return False, "No level 4+ spell slots remaining.", slot_cost
    err = validate_fabricate_constraints(
        recipe,
        caster_tools=caster.tools,
        available_qty=_count_carried(session, recipe.input_item_id),
        can_see_material=_caster_can_see_materials(session, caster),
        caster_blinded="blinded" in caster.conditions,
    )
    if err is not None:
        return False, err, slot_cost
    return True, None, f"{slot_cost} · {recipe.input_qty}× {recipe.input_label}"


def utility_actions(session: WorldSession, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose bounded Fabricate conversions for eligible exploration casters."""
    rows: list[WorldActionView] = []
    for caster in units.values():
        if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
            continue
        if not _unit_has_fabricate(caster):
            continue
        for recipe in FABRICATE_RECIPES.values():
            ok, reason, cost = _recipe_reason(session, caster, recipe)
            rows.append(
                WorldActionView(
                    id=f"spell-w5:fabricate:{caster.id}:{recipe.id}",
                    label=f"Cast Fabricate: {recipe.label} ({caster.name}, {cost}, 10 min)",
                    verb="utility_spell",
                    enabled=ok,
                    reason=reason,
                )
            )
        rows.append(
            WorldActionView(
                id=f"spell-w5:fabricate:{caster.id}:cancel",
                label=f"Cancel Fabricate ({caster.name}, no spend)",
                verb="utility_spell",
                enabled=True,
                reason=None,
            )
        )
    return rows


def handle_action(
    session: WorldSession,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit,
    target: Any,
    units: dict[str, Unit],
) -> bool:
    """Resolve `spell-w5:fabricate:<caster>:<recipe_id>` or `:cancel` atomically."""
    if spell_id != "fabricate":
        return False
    parts = action_id.split(":")
    if len(parts) < 4 or not parts[3]:
        raise ValueError("Choose a bounded Fabricate recipe or cancel.")
    choice = parts[3]
    if choice == "cancel":
        session._note_learned(f"{caster.name} cancels Fabricate; no spell slot or materials spent.")
        return True
    if not _unit_has_fabricate(caster):
        raise ValueError(f"{caster.name} does not have Fabricate prepared.")
    recipe = FABRICATE_RECIPES.get(choice)
    if recipe is None:
        raise ValueError(f"Unknown Fabricate recipe: {choice}")
    quality_map = session.equipment_state.get("fabricate_material_quality") or {}
    quality = parts[4] if len(parts) >= 5 and parts[4] else str(quality_map.get(recipe.input_item_id, "standard"))
    ranks = available_l4_l6_ranks(caster, 4)
    if not ranks:
        raise ValueError("No level 4+ spell slots remaining.")
    err = validate_fabricate_constraints(
        recipe,
        caster_tools=caster.tools,
        available_qty=_count_carried(session, recipe.input_item_id),
        can_see_material=_caster_can_see_materials(session, caster),
        caster_blinded="blinded" in caster.conditions,
        quality=quality,
    )
    if err is not None:
        raise ValueError(err)

    # Atomic conversion: spend slot, consume inputs once, create output once, advance clock 10 min.
    rank = spend_l4_l6_slot(caster, 4)
    _consume_carried(session, recipe.input_item_id, recipe.input_qty)
    _grant_carried(session, caster.id, recipe.output_item_id, recipe.output_name, recipe.output_qty)
    if hasattr(session, "_elapse"):
        session._elapse(FABRICATE_CASTING_ROUNDS)  # Running effects age during the casting.
    else:
        session.elapsed_rounds += FABRICATE_CASTING_ROUNDS
    loc = session._location() if hasattr(session, "_location") else None
    session.equipment_state.setdefault("fabricated_objects", []).append({
        "recipe_id": recipe.id,
        "output_item_id": recipe.output_item_id,
        "output_name": recipe.output_name,
        "output_qty": recipe.output_qty,
        "material": recipe.material,
        "quality": quality,
        "caster_id": caster.id,
        "location": getattr(loc, "id", ""),
        "round": session.elapsed_rounds,
    })
    session._note_learned(
        f"{caster.name} casts Fabricate (L{rank}, 10 min): converts {recipe.input_qty}× "
        f"{recipe.input_label} into {recipe.output_qty}× {recipe.output_name} ({quality} quality)."
    )
    return True
