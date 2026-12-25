"""Exploration consumer and reload persistence for Stone Shape (TKT-78).

Grounded in:
  - Spell Descriptions -> Stone Shape, rules/SRD_CC_v5.2.pdf, p. 165
  - Adaptation contract A1 in docs/c5-l4-l6-spell-adaptations.md:
    permanent stone reshaping (open passage, seal door, reshape usable object)
    persisted in `session.equipment_state['stone_shape_changes']` across
    `WorldSnapshot` reload and restored into combat on revisit.
"""
from __future__ import annotations

from typing import Any

from models import ItemStack, Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.stone_shape import (
    STONE_SHAPE_ID,
    STONE_SHAPE_OUTPUT_ITEMS,
    StoneShapeChange,
    StoneShapeTarget,
    apply_stone_shape_changes_to_session,
    validate_stone_shape_target,
)

STONE_SHAPE_STATE_KEY = "stone_shape_changes"

#: Authored stone masonry / object targets available in exploration locations (A1).
_DEFAULT_LOCATION_TARGETS: dict[str, tuple[StoneShapeTarget, ...]] = {
    "drowned_mill": (
        StoneShapeTarget(
            target_id="mill_masonry",
            material="stone",
            kind="wall_section",
            max_dimension_feet=5,
            x=4,
            y=3,
        ),
        StoneShapeTarget(
            target_id="mill_cobble",
            material="stone",
            kind="object",
            size="medium",
            max_dimension_feet=5,
            x=2,
            y=3,
        ),
    ),
}


def _caster_knows_stone_shape(caster: Unit) -> bool:
    if STONE_SHAPE_ID in (caster.granted_abilities or ()):
        return True
    sel = caster.spell_selection
    if sel is None:
        return False
    if STONE_SHAPE_ID in (sel.prepared or ()):
        return True
    return (caster.class_kit or "").lower() == "wizard" and STONE_SHAPE_ID in (sel.spellbook or ())


def _grant_carried_item(session: Any, caster_id: str, item_id: str, name: str) -> None:
    """Grant one reshaped stone item to the caster's carried inventory (or equipment_state)."""
    slots = getattr(session, "party_slots", ()) or ()
    target_slot = next((s for s in slots if s.id == caster_id and s.record is not None), None)
    if target_slot is None:
        target_slot = next((s for s in slots if s.record is not None), None)
    if target_slot is not None and target_slot.record is not None:
        rec = target_slot.record
        for idx, stack in enumerate(rec.carried):
            if stack.id == item_id:
                rec.carried[idx] = stack.model_copy(update={"qty": int(stack.qty) + 1})
                return
        rec.carried.append(ItemStack(id=item_id, name=name, qty=1))


def _location_stone_targets(session: Any) -> list[StoneShapeTarget]:
    """Return eligible authored stone targets at `session.location_id`."""
    loc_id = str(getattr(session, "location_id", "") or "")
    custom = getattr(session, "stone_shape_targets", None)
    if isinstance(custom, dict) and loc_id in custom:
        return list(custom[loc_id])
    targets: list[StoneShapeTarget] = []
    loc = session._location() if hasattr(session, "_location") else None
    opened = set(getattr(session, "open_obstacles", set()) or ())
    ir = getattr(session, "ir", None)
    for obs in (getattr(ir, "obstacles", ()) or ()):
        if str(getattr(obs, "location", "") or "") != loc_id:
            continue
        obs_id = str(getattr(obs, "id", "") or "")
        obs_text = (
            f"{obs_id} {getattr(obs, 'label', '') or ''} {getattr(obs, 'closed_text', '') or ''}"
        ).lower()
        if (
            obs_id
            and obs_id not in opened
            and not any(wood_tok in obs_text for wood_tok in ("oak", "wooden", "timber"))
            and any(
                tok in obs_text
                for tok in ("stone", "wall", "masonry", "door", "rubble", "arch", "weir", "rock", "boulder", "slab")
            )
        ):
            targets.append(
                StoneShapeTarget(
                    target_id=obs_id,
                    material="stone",
                    kind="wall_section",
                    max_dimension_feet=5,
                    x=4,
                    y=3,
                )
            )
    if not targets:
        if loc_id in _DEFAULT_LOCATION_TARGETS:
            targets.extend(_DEFAULT_LOCATION_TARGETS[loc_id])
        elif loc is not None:
            loc_text = (
                f"{getattr(loc, 'id', '')} {getattr(loc, 'name', '')} {getattr(loc, 'description_seed', '')}"
            ).lower()
            if any(
                tok in loc_text
                for tok in ("stone", "mill", "masonry", "wall", "cobble", "crypt", "cellar", "bridge", "weir", "ruin", "arch", "rock")
            ):
                targets.extend(_DEFAULT_LOCATION_TARGETS["drowned_mill"])
    return targets


def _already_shaped(session: Any, location_id: str, target_id: str) -> bool:
    raw = getattr(session, "equipment_state", {}).get(STONE_SHAPE_STATE_KEY, [])
    if not isinstance(raw, list):
        return False
    return any(
        isinstance(item, dict)
        and item.get("location_id") == location_id
        and item.get("target_id") == target_id
        for item in raw
    )


def cast_stone_shape_in_world(
    caster: Unit,
    *,
    location_id: str,
    target: StoneShapeTarget,
    form: str,
    hinges: int | None = None,
    latches: int | None = None,
    fine_mechanism: bool | None = None,
    slot_level: int | None = None,
    persisted_changes: list[dict[str, Any]] | None = None,
    clock_advance_cb: Any = None,
) -> StoneShapeChange:
    """Cast Stone Shape in exploration, validating everything before spending a slot."""
    if caster.hp <= 0 or caster.dead:
        raise ValueError("A downed or dead character cannot cast Stone Shape.")
    if not _caster_knows_stone_shape(caster):
        raise ValueError(f"{caster.name} does not have Stone Shape prepared.")
    validated_form = validate_stone_shape_target(
        target,
        form,
        hinges=hinges,
        latches=latches,
        fine_mechanism=fine_mechanism,
    )
    ranks = available_l4_l6_ranks(caster, 4)
    if not ranks:
        raise ValueError(f"{caster.name} has no level 4+ spell slot available.")
    chosen_rank = int(slot_level) if slot_level is not None else ranks[0]
    if chosen_rank < 4 or chosen_rank not in ranks:
        raise ValueError(f"Spell slot level {chosen_rank} is not available.")

    spend_l4_l6_slot(caster, chosen_rank)
    if callable(clock_advance_cb):
        clock_advance_cb(1)

    output_item = STONE_SHAPE_OUTPUT_ITEMS[validated_form][0] if validated_form in STONE_SHAPE_OUTPUT_ITEMS else None
    change = StoneShapeChange(
        location_id=location_id,
        target_id=target.target_id,
        form=validated_form,
        x=target.x,
        y=target.y,
        caster_id=caster.id,
        output_item=output_item,
    )
    if persisted_changes is not None:
        persisted_changes.append(change.to_dict())
    return change


def restore_stone_shape_changes_to_session(
    session: Any,
    persisted_changes: list[dict[str, Any]],
    *,
    location_id: str | None = None,
) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    """Re-apply persisted Stone Shape route/wall mutations upon location revisit or reload."""
    parsed = [StoneShapeChange.from_dict(raw) for raw in persisted_changes]
    return apply_stone_shape_changes_to_session(session, parsed, location_id=location_id)


def restore_stone_shape_to_combat(
    world_session: Any,
    combat_session: Any,
    *,
    location_id: str | None = None,
) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    """Restore persisted exploration Stone Shape changes for `location_id` into combat."""
    raw = getattr(world_session, "equipment_state", {}).get(STONE_SHAPE_STATE_KEY, [])
    if not isinstance(raw, list) or not raw:
        return set(), set()
    loc_id = str(location_id or getattr(world_session, "location_id", "") or "")
    return restore_stone_shape_changes_to_session(
        combat_session, raw, location_id=loc_id or None
    )


def utility_actions(session: Any, units: dict[str, Unit] | list[Unit]) -> list[WorldActionView]:
    """Expose Stone Shape utility actions (`verb='utility_spell'`) for eligible exploration casters."""
    unit_list = list(units.values()) if isinstance(units, dict) else list(units)
    loc_id = str(getattr(session, "location_id", "") or "")
    targets = [t for t in _location_stone_targets(session) if not _already_shaped(session, loc_id, t.target_id)]
    if not targets:
        return []
    rows: list[WorldActionView] = []
    for caster in unit_list:
        if caster.hp <= 0 or caster.dead or not _caster_knows_stone_shape(caster):
            continue
        has_slot = bool(available_l4_l6_ranks(caster, 4))
        reason = None if has_slot else "No level 4+ spell slots remaining."
        for target in targets:
            if target.kind == "object":
                form, verb_label = "shape_weapon", "Shape stone club"
            else:
                form, verb_label = "open_passage", "Open 5-ft stone passage"
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{STONE_SHAPE_ID}:{caster.id}:{target.target_id}:{form}",
                    label=f"Cast Stone Shape: {verb_label} ({target.target_id.replace('_', ' ')}, {caster.name})",
                    verb="utility_spell",
                    enabled=has_slot,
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
    target: Unit | None = None,
    units: Any = None,
) -> bool:
    """Handle `spell-w5:stone_shape:<caster_id>:<target_id>:<form>` in WorldSession."""
    del target, units
    if spell_id != STONE_SHAPE_ID or caster is None:
        return False
    parts = action_id.split(":")
    if len(parts) < 5:
        raise ValueError(f"Malformed Stone Shape action: {action_id!r}")
    target_id = parts[3]
    form = parts[4]
    loc_id = str(getattr(session, "location_id", "") or "")
    available = {t.target_id: t for t in _location_stone_targets(session)}
    stone_target = available.get(target_id)
    if stone_target is None:
        raise ValueError(f"No eligible stone target {target_id!r} at this location.")
    persisted = session.equipment_state.setdefault(STONE_SHAPE_STATE_KEY, [])

    def _advance(rounds: int) -> None:
        if hasattr(session, "_elapse"):
            session._elapse(rounds)
        elif hasattr(session, "elapsed_rounds"):
            session.elapsed_rounds += rounds

    change = cast_stone_shape_in_world(
        caster,
        location_id=loc_id,
        target=stone_target,
        form=form,
        persisted_changes=persisted,
        clock_advance_cb=_advance,
    )
    ir = getattr(session, "ir", None)
    matched_obs = next(
        (o for o in (getattr(ir, "obstacles", ()) or ()) if getattr(o, "id", "") == target_id),
        None,
    )
    if form == "open_passage" and hasattr(session, "open_obstacles") and matched_obs is not None:
        session.open_obstacles.add(target_id)
        if getattr(matched_obs, "on_open", None) and hasattr(session, "_apply_effects"):
            session._apply_effects(matched_obs.on_open)
    elif form == "seal_door" and hasattr(session, "open_obstacles") and matched_obs is not None:
        session.open_obstacles.discard(target_id)
    if form in STONE_SHAPE_OUTPUT_ITEMS:
        item_id, item_label = STONE_SHAPE_OUTPUT_ITEMS[form]
        _grant_carried_item(session, caster.id, item_id, item_label)
    msg = f"{caster.name} casts Stone Shape ({change.form.replace('_', ' ')}) on the {target_id.replace('_', ' ')}."
    if hasattr(session, "_note_learned"):
        session._note_learned(msg)
    elif hasattr(session, "log") and isinstance(session.log, list):
        session.log.append(msg)
    return True
