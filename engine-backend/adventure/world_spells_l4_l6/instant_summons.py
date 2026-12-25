"""Instant Summons (Level 6 Conjuration Ritual) — exploration world consumer (TKT-104).

Canonical source: Spell Descriptions -> Instant Summons (p. 143),
Spellcasting -> Rituals (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptation contracts A1 + A4 in docs/c5-l4-l6-spell-adaptations.md;
attribution in repo-root NOTICE.

Exports the #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]`
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `tick_effects(session, rounds) -> None`
"""
from __future__ import annotations

from typing import Any

import gear
from adventure.world_spells_l4_l6.find_the_path import _location_name
from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import get_spell_slots, has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.instant_summons import (
    INSTANT_SUMMONS_ID,
    INSTANT_SUMMONS_PAID_ROUNDS,
    INSTANT_SUMMONS_RITUAL_ROUNDS,
    INSTANT_SUMMONS_SAPPHIRE_MIN_GP,
    SAPPHIRE_ITEM_ID,
    can_cast_instant_summons_ritual,
    validate_instant_summons_item,
)

INSTANT_SUMMONS_STATE_KEY = "instant_summons"
INSTANT_SUMMONS_PENDING_KEY = "instant_summons_pending"

# SRD 5.2 Equipment tables (pp. 90-99, rules/SRD_CC_v5.2.pdf): weights (lb) & longest dimensions (ft)
# for items exceeding or bordering Instant Summons' 10-lb / 6-ft limits that are absent from L1 gear.WEIGHTS.
_SRD_ITEM_MEASURES: dict[str, tuple[float, float]] = {
    # Armor (SRD p. 92)
    "padded": (8.0, 3.5),
    "leather": (10.0, 3.5),
    "studded_leather": (13.0, 3.5),
    "hide": (12.0, 3.5),
    "chain_shirt": (20.0, 3.5),
    "scale_mail": (45.0, 4.0),
    "breastplate": (20.0, 3.0),
    "half_plate": (40.0, 4.5),
    "ring_mail": (40.0, 4.0),
    "chain_mail": (55.0, 4.5),
    "splint": (60.0, 5.0),
    "plate": (65.0, 5.5),
    "plate_armor": (65.0, 5.5),
    "full_plate": (65.0, 5.5),
    # Weapons (SRD p. 91)
    "pike": (18.0, 10.0),
    "long_pike": (18.0, 10.0),
    "glaive": (6.0, 7.0),
    "halberd": (6.0, 7.0),
    "lance": (6.0, 8.0),
    "heavy_crossbow": (18.0, 3.5),
    "maul": (10.0, 4.5),
    "greatclub": (10.0, 4.5),
    "greataxe": (7.0, 4.5),
    "greatsword": (6.0, 5.0),
    "quarterstaff": (4.0, 5.5),
    "oak_staff": (4.0, 5.5),
    "spear": (3.0, 5.5),
    "longbow": (2.0, 5.5),
    # Adventuring gear & heavy/oversized objects (SRD pp. 95-96)
    "anvil": (100.0, 3.0),
    "heavy_anvil": (100.0, 3.0),
    "barrel": (70.0, 3.5),
    "chest": (25.0, 3.0),
    "ladder": (25.0, 10.0),
    "ladder_10ft": (25.0, 10.0),
    "pole": (7.0, 10.0),
    "pole_10ft": (7.0, 10.0),
    "10_foot_pole": (7.0, 10.0),
    "ten_foot_pole": (7.0, 10.0),
    "portable_ram": (35.0, 4.0),
    "hunting_trap": (25.0, 2.0),
    "tent": (20.0, 6.5),
    "iron_pot": (10.0, 1.5),
    "chain": (10.0, 10.0),
    "diplomats_pack": (39.0, 2.5),
}


def _place(session: Any, location_id: Any) -> str:
    """A location's name for the story log."""
    return _location_name(getattr(session, "ir", None), str(location_id))


def _unit_has_prepared_instant_summons(unit: Unit) -> bool:
    if INSTANT_SUMMONS_ID in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    return bool(sel is not None and INSTANT_SUMMONS_ID in (sel.prepared or ()))


def _unit_has_instant_summons(unit: Unit) -> bool:
    return _unit_has_prepared_instant_summons(unit) or can_cast_instant_summons_ritual(unit)


def _resolve_item_measures(session: Any, item_id: str) -> tuple[float, float]:
    """Resolve real (weight_lb, longest_dimension_ft) for an inventory item."""
    eq = getattr(session, "equipment_state", None)
    if isinstance(eq, dict):
        for bucket_Owner in (eq.get("item_measures"), (eq.get(INSTANT_SUMMONS_STATE_KEY) or {}).get("item_measures")):
            if isinstance(bucket_Owner, dict) and isinstance(bucket_Owner.get(item_id), dict):
                meta = bucket_Owner[item_id]
                w_override = meta.get("weight_lb")
                d_override = meta.get("longest_dimension_ft", meta.get("length_ft"))
                if w_override is not None or d_override is not None:
                    base_w, base_d = _SRD_ITEM_MEASURES.get(item_id.removeprefix("item.").lower(), (1.0, 1.0))
                    return (
                        float(w_override) if w_override is not None else base_w,
                        float(d_override) if d_override is not None else base_d,
                    )

    bare = item_id.strip().lower()
    if bare.startswith("item."):
        bare = bare[5:]

    ir = getattr(session, "ir", None)
    ir_weight: float | None = None
    ir_dim: float | None = None
    if ir is not None:
        found = next((i for i in getattr(ir, "items", ()) if getattr(i, "id", None) == item_id), None)
        if found is not None:
            if getattr(found, "weight_lb", None) is not None:
                ir_weight = float(found.weight_lb)
            raw_dim = getattr(found, "longest_dimension_ft", getattr(found, "length_ft", None))
            if raw_dim is not None:
                ir_dim = float(raw_dim)

    if bare in _SRD_ITEM_MEASURES:
        srd_w, srd_d = _SRD_ITEM_MEASURES[bare]
        return (ir_weight if ir_weight is not None else srd_w, ir_dim if ir_dim is not None else srd_d)

    if ir_weight is not None:
        weight = ir_weight
    elif item_id in gear.WEIGHTS:
        weight = float(gear.WEIGHTS[item_id])
    elif bare in gear.WEIGHTS:
        weight = float(gear.WEIGHTS[bare])
    elif callable(getattr(session, "_item_weight", None)):
        weight = float(session._item_weight(item_id))
    else:
        weight = 1.0

    dim = ir_dim if ir_dim is not None else 1.0
    if ir_weight is None and (bare.startswith("heavy_") or any(tok in bare for tok in ("anvil", "boulder", "statue"))):
        weight = max(weight, 50.0)
    if ir_dim is None and (
        bare.startswith(("long_", "oversized_", "tall_"))
        or any(tok in bare for tok in ("pike", "10ft", "10_ft", "10_foot", "ten_foot", "ladder"))
    ):
        dim = max(dim, 10.0)
    return weight, dim


def _state(session: Any) -> dict[str, Any]:
    raw = session.equipment_state.get(INSTANT_SUMMONS_STATE_KEY)
    if not isinstance(raw, dict):
        raw = {"next_seq": 1, "sapphires": {}}
        session.equipment_state[INSTANT_SUMMONS_STATE_KEY] = raw
    raw.setdefault("next_seq", 1)
    raw.setdefault("sapphires", {})
    return raw


def _available_sapphire_count(session: Any) -> int:
    return int(session.inventory.get(SAPPHIRE_ITEM_ID, 0) or 0)


def _bound_sapphire_ids(session: Any) -> set[str]:
    st = session.equipment_state.get(INSTANT_SUMMONS_STATE_KEY)
    if not isinstance(st, dict):
        return set()
    sapphires = st.get("sapphires")
    if not isinstance(sapphires, dict):
        return set()
    return {str(k) for k in sapphires.keys()}


def acquire_sapphire(session: Any, caster: Unit) -> int:
    """Purchase a 1,000 GP sapphire for Instant Summons into `session.inventory[SAPPHIRE_ITEM_ID]`."""
    if caster.dead or caster.hp <= 0 or not _unit_has_instant_summons(caster):
        raise ValueError("Caster cannot acquire an Instant Summons sapphire right now.")
    spend_fn = getattr(session, "_w5_gp_spend", None)
    if callable(spend_fn):
        spend_fn(INSTANT_SUMMONS_SAPPHIRE_MIN_GP, "a sapphire")
    else:
        cur = int(getattr(session, "currency", 0) or 0)
        if cur < INSTANT_SUMMONS_SAPPHIRE_MIN_GP:
            raise ValueError(f"Requires a sapphire worth {INSTANT_SUMMONS_SAPPHIRE_MIN_GP} gp.")
        session.currency = cur - INSTANT_SUMMONS_SAPPHIRE_MIN_GP
    count = int(session.inventory.get(SAPPHIRE_ITEM_ID, 0) or 0) + 1
    session.inventory[SAPPHIRE_ITEM_ID] = count
    if isinstance(getattr(session, "item_names", None), dict):
        session.item_names[SAPPHIRE_ITEM_ID] = "Sapphire (1,000 gp)"
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} acquires a 1,000 gp sapphire for Instant Summons (unbound sapphires: {count})."
        )
    return count


def bind_instant_summons(
    session: Any,
    caster: Unit,
    item_id: str,
    *,
    item_name: str = "",
    weight_lb: float | None = None,
    longest_dimension_ft: float | None = None,
    sapphire_id: str | None = None,
    ritual: bool = False,
    slot_level: int | None = None,
) -> dict[str, Any]:
    """Bind one qualifying carried object (<=10 lb, <=6 ft) to a unique 1,000+ GP sapphire."""
    if caster.dead or caster.hp <= 0 or not _unit_has_instant_summons(caster):
        raise ValueError("Caster cannot cast Instant Summons right now.")
    if ritual:
        if not can_cast_instant_summons_ritual(caster):
            raise ValueError("Only a Wizard with Instant Summons prepared or in their spellbook may cast it as a Ritual.")
    elif not _unit_has_prepared_instant_summons(caster):
        raise ValueError(
            "Instant Summons must be prepared to cast with a spell slot "
            "(unprepared spellbook casting requires Ritual Adept; SRD 5.2 p. 78)."
        )

    if int(session.inventory.get(item_id, 0) or 0) <= 0:
        raise ValueError(f"Object {item_id!r} is not currently carried in inventory to touch and mark.")
    if item_id == SAPPHIRE_ITEM_ID:
        raise ValueError("Cannot bind the casting sapphire itself as the target object.")

    inferred_w, inferred_dim = _resolve_item_measures(session, item_id)
    resolved_weight = float(inferred_w if weight_lb is None else weight_lb)
    resolved_dim = float(inferred_dim if longest_dimension_ft is None else longest_dimension_ft)

    bound_ids = _bound_sapphire_ids(session)
    if _available_sapphire_count(session) <= 0:
        raise ValueError(
            f"Instant Summons requires an unbound sapphire worth {INSTANT_SUMMONS_SAPPHIRE_MIN_GP}+ GP."
        )

    check = validate_instant_summons_item(
        item_id,
        weight_lb=resolved_weight,
        longest_dimension_ft=resolved_dim,
        sapphire_id=sapphire_id,
        bound_sapphires=bound_ids,
    )
    if not check.valid:
        raise ValueError(check.message)

    # Atomic slot check before mutating inventory or clock.
    spent_rank = 0
    if not ritual:
        if slot_level is not None:
            if int(slot_level) < 6 or get_spell_slots(caster, int(slot_level)) <= 0:
                raise ValueError(f"No level {slot_level} spell slot available for Instant Summons.")
            spent_rank = int(slot_level)
            spend_l4_l6_slot(caster, spent_rank)
        else:
            if not has_l4_l6_slot(caster, 6):
                raise ValueError(f"{caster.name} has no level 6+ spell slot for Instant Summons.")
            spent_rank = spend_l4_l6_slot(caster, 6)

    st = _state(session)
    if sapphire_id is not None:
        assigned_sapphire_id = str(sapphire_id).strip()
    else:
        seq = int(st.get("next_seq", 1))
        assigned_sapphire_id = f"sapphire_{seq}"
        while assigned_sapphire_id in bound_ids:
            seq += 1
            assigned_sapphire_id = f"sapphire_{seq}"
        st["next_seq"] = seq + 1

    # Reserve 1 unbound 1,000+ GP sapphire from inventory into the bound sapphire registry.
    remaining = int(session.inventory.get(SAPPHIRE_ITEM_ID, 0)) - 1
    if remaining <= 0:
        session.inventory.pop(SAPPHIRE_ITEM_ID, None)
    else:
        session.inventory[SAPPHIRE_ITEM_ID] = remaining

    cast_rounds = INSTANT_SUMMONS_RITUAL_ROUNDS if ritual else INSTANT_SUMMONS_PAID_ROUNDS
    elapse_fn = getattr(session, "_elapse", None)
    if callable(elapse_fn):
        elapse_fn(cast_rounds)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds = int(getattr(session, "elapsed_rounds", 0)) + cast_rounds

    label = (item_name or item_id.removeprefix("item.").replace("_", " ").title()).strip()
    entry = {
        "sapphire_id": assigned_sapphire_id,
        "caster_id": caster.id,
        "item_id": item_id,
        "item_name": label,
        "weight_lb": resolved_weight,
        "longest_dimension_ft": resolved_dim,
        "slot_level": spent_rank,
        "ritual": bool(ritual),
        "status": "bound",
        "stashed_location": None,
        "stashed_plane": "material",
        "holder_name": None,
        "holder_location": None,
        "last_report": None,
    }
    st["sapphires"][assigned_sapphire_id] = entry
    session.equipment_state.pop(INSTANT_SUMMONS_PENDING_KEY, None)

    if hasattr(session, "_note_learned"):
        mode_txt = "as a Ritual" if ritual else f"(level {spent_rank} slot)"
        session._note_learned(
            f"{caster.name} casts Instant Summons {mode_txt}, inscribing '{label}' onto {assigned_sapphire_id.replace('_', ' ')}."
        )
    return entry


def stash_marked_item(
    session: Any,
    sapphire_id: str,
    *,
    location_id: str | None = None,
    plane: str = "material",
) -> dict[str, Any]:
    """Leave a marked object unattended at a location/plane, removing it from party inventory."""
    st = _state(session)
    entry = st["sapphires"].get(sapphire_id)
    if not isinstance(entry, dict) or entry.get("status") != "bound":
        raise ValueError(f"Sapphire {sapphire_id!r} is not an active bound Instant Summons.")
    item_id = str(entry["item_id"])
    qty = int(session.inventory.get(item_id, 0) or 0)
    if qty <= 0:
        raise ValueError(f"Marked object {item_id!r} is not currently in inventory to stash.")
    if qty == 1:
        session.inventory.pop(item_id, None)
    else:
        session.inventory[item_id] = qty - 1
    entry["stashed_location"] = location_id or str(getattr(session, "location_id", "") or "unknown")
    entry["stashed_plane"] = str(plane or "material")
    entry["holder_name"] = None
    entry["holder_location"] = None
    return entry


def transfer_marked_item_to_holder(
    session: Any,
    sapphire_id: str,
    *,
    holder_name: str,
    holder_location: str,
    plane: str = "material",
) -> dict[str, Any]:
    """Record that another creature is holding/carrying the marked object (exclusive ownership)."""
    st = _state(session)
    entry = st["sapphires"].get(sapphire_id)
    if not isinstance(entry, dict) or entry.get("status") != "bound":
        raise ValueError(f"Sapphire {sapphire_id!r} is not an active bound Instant Summons.")
    item_id = str(entry["item_id"])
    # If the party was carrying it (not already stashed), remove from inventory cleanly.
    if entry.get("stashed_location") is None and entry.get("holder_name") is None:
        qty = int(session.inventory.get(item_id, 0) or 0)
        if qty > 0:
            if qty == 1:
                session.inventory.pop(item_id, None)
            else:
                session.inventory[item_id] = qty - 1
    entry["stashed_location"] = None
    entry["stashed_plane"] = str(plane or "material")
    entry["holder_name"] = str(holder_name)
    entry["holder_location"] = str(holder_location)
    return entry


def crush_sapphire(
    session: Any,
    caster: Unit | None,
    sapphire_id: str,
    *,
    expected_item_id: str | None = None,
) -> dict[str, Any]:
    """Speak the object's name and crush its sapphire (SRD 5.2 p. 143).

    - Consumes that specific sapphire and ends the spell (preventing duplicate retrieval).
    - If unattended: recalls the object exclusively into `session.inventory` across any
      physical or planar distance.
    - If held/carried by another creature: does NOT transport it; reveals who holds it and where.
    """
    st = _state(session)
    entry = st["sapphires"].get(sapphire_id)
    if not isinstance(entry, dict):
        raise ValueError(f"Unknown Instant Summons sapphire: {sapphire_id!r}.")
    if entry.get("status") != "bound":
        raise ValueError(f"Sapphire {sapphire_id!r} has already been crushed or dispelled.")
    item_id = str(entry["item_id"])
    item_name = str(entry.get("item_name", item_id))
    if expected_item_id is not None and expected_item_id != item_id:
        raise ValueError(
            f"Sapphire {sapphire_id!r} is inscribed for {item_id!r}, not {expected_item_id!r}."
        )

    # Consume this specific sapphire immediately (spell ends regardless of held vs unattended).
    entry["status"] = "crushed"
    actor_name = caster.name if caster is not None else "The caster"

    holder_name = entry.get("holder_name")
    if holder_name:
        holder_loc = str(entry.get("holder_location") or "unknown location")
        report = (
            f"{actor_name} crushes {sapphire_id.replace('_', ' ')}: '{item_name}' is held by {holder_name} "
            f"at {_place(session, holder_loc)} and cannot be summoned."
        )
        entry["last_report"] = report
        if hasattr(session, "_note_learned"):
            session._note_learned(report)
        return {
            "outcome": "held_by_creature",
            "recalled": False,
            "sapphire_id": sapphire_id,
            "item_id": item_id,
            "holder_name": str(holder_name),
            "holder_location": holder_loc,
            "report": report,
        }

    # Unattended object: transport from any physical or planar distance exclusively to inventory.
    was_stashed = entry.get("stashed_location") is not None
    origin_desc = f"{_place(session, entry.get('stashed_location'))} ({entry.get('stashed_plane', 'material')})"
    entry["stashed_location"] = None
    if was_stashed:
        session.inventory[item_id] = int(session.inventory.get(item_id, 0) or 0) + 1
    report = (
        f"{actor_name} crushes {sapphire_id.replace('_', ' ')} and speaks '{item_name}': "
        f"the object instantly appears in hand"
        + (f" from {origin_desc}." if was_stashed else ".")
    )
    entry["last_report"] = report
    if hasattr(session, "_note_learned"):
        session._note_learned(report)
    return {
        "outcome": "recalled",
        "recalled": True,
        "sapphire_id": sapphire_id,
        "item_id": item_id,
        "report": report,
    }


def dispel_instant_summons(session: Any, sapphire_id: str) -> bool:
    """End an active Instant Summons binding without crushing its sapphire."""
    st = _state(session)
    entry = st["sapphires"].get(sapphire_id)
    if not isinstance(entry, dict) or entry.get("status") != "bound":
        return False
    entry["status"] = "dispelled"
    return True


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Instant Summons exploration actions in the Utility Spells drawer (`verb='utility_spell'`)."""
    rows: list[WorldActionView] = []
    pending = session.equipment_state.get(INSTANT_SUMMONS_PENDING_KEY)

    if isinstance(pending, dict):
        cid = str(pending.get("caster_id", ""))
        caster = units.get(cid)
        if caster is not None and not caster.dead and caster.hp > 0:
            is_prepared = _unit_has_prepared_instant_summons(caster)
            has_slot = has_l4_l6_slot(caster, 6)
            can_ritual = can_cast_instant_summons_ritual(caster)
            bound_ids = _bound_sapphire_ids(session)
            for item_id, qty in sorted(session.inventory.items()):
                if item_id == SAPPHIRE_ITEM_ID or int(qty or 0) <= 0:
                    continue
                label_name = item_id.removeprefix("item.").replace("_", " ").title()
                item_w, item_dim = _resolve_item_measures(session, item_id)
                item_check = validate_instant_summons_item(
                    item_id,
                    weight_lb=item_w,
                    longest_dimension_ft=item_dim,
                    bound_sapphires=bound_ids,
                )
                if has_slot or is_prepared:
                    if not is_prepared:
                        paid_enabled = False
                        paid_reason = "Must prepare Instant Summons to cast with a spell slot."
                    elif not has_slot:
                        paid_enabled = False
                        paid_reason = "Requires a level 6+ spell slot."
                    elif not item_check.valid:
                        paid_enabled = False
                        paid_reason = item_check.message
                    else:
                        paid_enabled = True
                        paid_reason = None
                    rows.append(
                        WorldActionView(
                            id=f"spell-w5:{INSTANT_SUMMONS_ID}:{caster.id}:bind:{item_id}",
                            label=f"Instant Summons -> Mark {label_name} (L6 slot)",
                            verb="utility_spell",
                            enabled=paid_enabled,
                            reason=paid_reason,
                        )
                    )
                if can_ritual:
                    rows.append(
                        WorldActionView(
                            id=f"spell-w5:{INSTANT_SUMMONS_ID}:{caster.id}:bind_ritual:{item_id}",
                            label=f"Instant Summons -> Mark {label_name} (Ritual, 11 min)",
                            verb="utility_spell",
                            enabled=item_check.valid,
                            reason=None if item_check.valid else item_check.message,
                        )
                    )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{INSTANT_SUMMONS_ID}:{caster.id}:cancel",
                    label="Cancel Instant Summons",
                    verb="utility_spell",
                    enabled=True,
                )
            )
            return rows

    # Offer Stash Marked Item (while carried) and Crush Sapphire for each active bound sapphire.
    st = session.equipment_state.get(INSTANT_SUMMONS_STATE_KEY)
    if isinstance(st, dict):
        sapphires = st.get("sapphires")
        if isinstance(sapphires, dict):
            for sid, entry in sorted(sapphires.items()):
                if not isinstance(entry, dict) or entry.get("status") != "bound":
                    continue
                cid = str(entry.get("caster_id", ""))
                item_id = str(entry.get("item_id", ""))
                item_name = str(entry.get("item_name", item_id or "item"))
                if (
                    item_id
                    and entry.get("stashed_location") is None
                    and entry.get("holder_name") is None
                    and int(session.inventory.get(item_id, 0) or 0) > 0
                ):
                    rows.append(
                        WorldActionView(
                            id=f"spell-w5:{INSTANT_SUMMONS_ID}:{cid}:stash:{sid}",
                            label=f"Stash Marked Item Here ({sid.replace('_', ' ')}: {item_name})",
                            verb="utility_spell",
                            enabled=True,
                        )
                    )
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{INSTANT_SUMMONS_ID}:{cid}:crush:{sid}",
                        label=f"Crush Sapphire ({sid.replace('_', ' ')}: {item_name})",
                        verb="utility_spell",
                        enabled=True,
                    )
                )

    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _unit_has_instant_summons(unit):
            continue
        afford_fn = getattr(session, "_w5_gp_afford", None)
        if callable(afford_fn):
            ok_gp, gp_reason, gp_lbl = afford_fn(INSTANT_SUMMONS_SAPPHIRE_MIN_GP, "a sapphire")
        else:
            cur = int(getattr(session, "currency", 0) or 0)
            ok_gp = cur >= INSTANT_SUMMONS_SAPPHIRE_MIN_GP
            gp_lbl = f"{INSTANT_SUMMONS_SAPPHIRE_MIN_GP} gp"
            gp_reason = None if ok_gp else f"Requires a sapphire worth {INSTANT_SUMMONS_SAPPHIRE_MIN_GP} gp."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{INSTANT_SUMMONS_ID}:{unit.id}:acquire_sapphire",
                label=f"Acquire 1,000 GP Sapphire ({unit.name}, {gp_lbl})",
                verb="utility_spell",
                enabled=ok_gp,
                reason=None if ok_gp else gp_reason,
            )
        )
        has_sapphire = _available_sapphire_count(session) > 0
        can_paid = _unit_has_prepared_instant_summons(unit) and has_l4_l6_slot(unit, 6)
        can_ritual = can_cast_instant_summons_ritual(unit)
        enabled = has_sapphire and (can_paid or can_ritual)
        reason = None
        if not has_sapphire:
            reason = f"Requires an unbound sapphire worth {INSTANT_SUMMONS_SAPPHIRE_MIN_GP}+ GP."
        elif not (can_paid or can_ritual):
            reason = "Requires a prepared level 6+ spell slot or Wizard Ritual casting."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{INSTANT_SUMMONS_ID}:{unit.id}:open",
                label=f"Cast Instant Summons ({unit.name}, 1 min / Ritual)",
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
    """Handle `spell-w5:instant_summons:<caster_id>:<subaction>[:<arg>]` via WorldDoAction."""
    del target
    if spell_id != INSTANT_SUMMONS_ID:
        return False
    parts = action_id.split(":")
    if len(parts) < 4:
        return False
    sub = parts[3]

    if sub == "cancel":
        session.equipment_state.pop(INSTANT_SUMMONS_PENDING_KEY, None)
        return True

    if sub == "stash":
        sid = ":".join(parts[4:]) if len(parts) >= 5 else ""
        entry = stash_marked_item(session, sid)
        if hasattr(session, "_note_learned"):
            session._note_learned(
                f"Left marked '{entry.get('item_name', entry.get('item_id'))}' ({sid.replace('_', ' ')}) at {_place(session, entry.get('stashed_location'))}."
            )
        return True

    if sub == "crush":
        sid = ":".join(parts[4:]) if len(parts) >= 5 else ""
        unit = caster or units.get(parts[2])
        crush_sapphire(session, unit, sid)
        return True

    if caster is None or caster.dead or caster.hp <= 0 or not _unit_has_instant_summons(caster):
        raise ValueError("Caster cannot cast Instant Summons right now.")

    if sub == "acquire_sapphire":
        acquire_sapphire(session, caster)
        return True

    if sub == "open":
        if _available_sapphire_count(session) <= 0:
            raise ValueError(
                f"Instant Summons requires an unbound sapphire worth {INSTANT_SUMMONS_SAPPHIRE_MIN_GP}+ GP."
            )
        can_paid = _unit_has_prepared_instant_summons(caster) and has_l4_l6_slot(caster, 6)
        if not can_paid and not can_cast_instant_summons_ritual(caster):
            raise ValueError(f"{caster.name} has no prepared level 6+ spell slot or Ritual access for Instant Summons.")
        session.equipment_state[INSTANT_SUMMONS_PENDING_KEY] = {"caster_id": caster.id}
        return True

    if sub in ("bind", "bind_ritual"):
        item_id = ":".join(parts[4:]) if len(parts) >= 5 else ""
        bind_instant_summons(session, caster, item_id, ritual=(sub == "bind_ritual"))
        return True

    return False


def tick_effects(session: Any, rounds: int) -> None:
    """Instant Summons lasts Until dispelled (no round-based expiration)."""
    del session, rounds
