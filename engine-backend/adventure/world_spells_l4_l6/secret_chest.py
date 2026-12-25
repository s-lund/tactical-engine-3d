"""Exploration/world runtime for Secret Chest (single clock, exclusive possession, reload).

Source: Spell Descriptions -> Secret Chest, rules/SRD_CC_v5.2.pdf, p. 160;
docs/c5-l4-l6-spell-adaptations.md (A1 + A4). See NOTICE.

Follows the #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]`
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `handle_world_action(session, action_id) -> bool`
- `tick_effects(session, rounds) -> None`
"""
from __future__ import annotations

import random
from typing import Any

from models import Unit, WorldActionView
from srd.spells_l4_l6.secret_chest import (
    CHEST_MIN_GP,
    MAX_CAPACITY_CUBIC_FEET,
    REPLICA_MIN_GP,
    ROUNDS_PER_DAY,
    SPELL_ID,
    ChestComponentPair,
    ChestItem,
    cumulative_loss_chance_percent,
    validate_components,
    validate_contents,
)

TOTAL_COMPONENT_COST_GP: int = CHEST_MIN_GP + REPLICA_MIN_GP  # 5,050 GP (SRD p. 160; A4)


def _session_location(session: Any) -> str:
    return str(getattr(session, "location_id", "") or getattr(session, "location", "") or "")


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


def _party_inventory(caster: Unit) -> dict[str, dict[str, Any]]:
    """Exclusive possession inventory map keyed by unique item_id on caster.spell_modifiers."""
    bag = caster.spell_modifiers.setdefault("secret_chest_inventory", {})
    return bag


def _has_valid_components(caster: Unit) -> bool:
    raw = caster.spell_modifiers.get("secret_chest_components")
    if not isinstance(raw, dict):
        return False
    try:
        validate_components(
            ChestComponentPair(
                chest_id=str(raw.get("chest_id", "")),
                chest_gp=int(raw.get("chest_gp", 0)),
                replica_id=str(raw.get("replica_id", "")),
                replica_gp=int(raw.get("replica_gp", 0)),
                linked=bool(raw.get("linked", False)),
                replica_intact=bool(raw.get("replica_intact", False)),
            )
        )
        return True
    except ValueError:
        return False


def _world_can_afford(session: Any, gp: int) -> tuple[bool, str | None]:
    if hasattr(session, "_w5_gp_afford"):
        ok, reason, _ = session._w5_gp_afford(gp, "5,000 GP chest and 50 GP Tiny replica")
        return ok, reason
    cur = int(getattr(session, "currency", 0))
    if cur >= gp:
        return True, None
    return False, f"Requires {gp:,} gp for the linked chest and Tiny replica."


def _world_spend_gp(session: Any, gp: int) -> None:
    if hasattr(session, "_w5_gp_spend"):
        session._w5_gp_spend(gp, "5,000 GP chest and 50 GP Tiny replica")
        return
    ok, reason = _world_can_afford(session, gp)
    if not ok:
        raise ValueError(reason or f"Requires {gp:,} gp.")
    session.currency = int(getattr(session, "currency", 0)) - gp


def acquire_linked_components(session: Any, caster: Unit) -> ChestComponentPair:
    """Purchase and link the 5,000 GP chest + 50 GP Tiny replica via real party currency (A4)."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot acquire Secret Chest components right now.")
    if _has_valid_components(caster):
        raise ValueError(f"{caster.name} already has a linked Secret Chest and intact Tiny replica.")
    ok, reason = _world_can_afford(session, TOTAL_COMPONENT_COST_GP)
    if not ok:
        raise ValueError(reason or f"Requires {TOTAL_COMPONENT_COST_GP:,} gp.")
    _world_spend_gp(session, TOTAL_COMPONENT_COST_GP)
    meta = caster.spell_modifiers.setdefault("secret_chest_meta", {})
    seq = int(meta.get("pair_seq", 0)) + 1
    meta["pair_seq"] = seq
    pair = ChestComponentPair(
        chest_id=f"secret-chest-{caster.id}-{seq}",
        chest_gp=CHEST_MIN_GP,
        replica_id=f"secret-replica-{caster.id}-{seq}",
        replica_gp=REPLICA_MIN_GP,
        linked=True,
        replica_intact=True,
    )
    set_linked_components(caster, pair)
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} acquires and links a {CHEST_MIN_GP:,} GP chest and {REPLICA_MIN_GP} GP Tiny replica."
        )
    return pair


def register_inventory_item(caster: Unit, item: ChestItem) -> None:
    """Register a uniquely identified item in the caster's carried inventory (exclusive ownership)."""
    chest = caster.spell_modifiers.get(SPELL_ID)
    if isinstance(chest, dict) and any(
        row["item_id"] == item.item_id for row in chest.get("items", [])
    ):
        raise ValueError(f"Item {item.item_id} is already exclusively inside Secret Chest.")
    _party_inventory(caster)[item.item_id] = {
        "item_id": item.item_id,
        "name": item.name,
        "cubic_feet": float(item.cubic_feet),
        "living": bool(item.living),
    }


def set_linked_components(caster: Unit, pair: ChestComponentPair) -> None:
    """Attach the caster's 5,000+ GP chest and 50+ GP Tiny replica metadata."""
    caster.spell_modifiers["secret_chest_components"] = {
        "chest_id": pair.chest_id,
        "chest_gp": int(pair.chest_gp),
        "replica_id": pair.replica_id,
        "replica_gp": int(pair.replica_gp),
        "linked": bool(pair.linked),
        "replica_intact": bool(pair.replica_intact),
    }


def _load_components(caster: Unit) -> ChestComponentPair:
    raw = caster.spell_modifiers.get("secret_chest_components")
    if not isinstance(raw, dict):
        raise ValueError(
            f"Secret Chest requires a linked {CHEST_MIN_GP:,}+ GP chest and {REPLICA_MIN_GP}+ GP Tiny replica."
        )
    return ChestComponentPair(
        chest_id=str(raw.get("chest_id", "")),
        chest_gp=int(raw.get("chest_gp", 0)),
        replica_id=str(raw.get("replica_id", "")),
        replica_gp=int(raw.get("replica_gp", 0)),
        linked=bool(raw.get("linked", False)),
        replica_intact=bool(raw.get("replica_intact", False)),
    )


def cast_secret_chest(
    session: Any,
    caster: Unit,
    *,
    item_ids: list[str] | None = None,
    components: ChestComponentPair | None = None,
) -> dict[str, Any]:
    """Cast Secret Chest: validate components + contents atomically, spend L4+ slot, hide on Ethereal Plane."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Secret Chest right now.")
    from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

    if sanctum_blocks(session, "planar_travel", crosses_boundary=True, target_inside=True):
        raise ValueError("Private Sanctum blocks planar travel within the warded area.")
    pair = components if components is not None else _load_components(caster)
    validate_components(pair)

    inv = _party_inventory(caster)
    world_inv = getattr(session, "inventory", None)
    chosen_ids = list(item_ids or [])
    items: list[ChestItem] = []
    source_map: dict[str, str] = {}
    for iid in chosen_ids:
        if iid in inv:
            row = inv[iid]
            items.append(
                ChestItem(
                    item_id=str(row["item_id"]),
                    name=str(row["name"]),
                    cubic_feet=float(row["cubic_feet"]),
                    living=bool(row.get("living", False)),
                )
            )
            source_map[iid] = "unit"
        elif isinstance(world_inv, dict) and int(world_inv.get(iid, 0)) > 0:
            items.append(ChestItem(item_id=iid, name=iid, cubic_feet=1.0, living=False))
            source_map[iid] = "world"
        else:
            raise ValueError(f"Item {iid} is not in {caster.name}'s inventory.")
    total_volume = validate_contents(items)

    rank = _lowest_l4_plus_slot(caster)
    if rank is None:
        raise ValueError(f"{caster.name} has no level 4+ spell slot for Secret Chest.")

    # Atomic spend only after all component, content, and slot checks pass.
    _spend_slot(caster, rank)
    if components is not None:
        set_linked_components(caster, components)

    # Recasting Secret Chest ends any previous active Secret Chest spell (SRD p. 160).
    prev = caster.spell_modifiers.get(SPELL_ID)
    if isinstance(prev, dict) and prev.get("state") == "ethereal":
        stranded = caster.spell_modifiers.setdefault("secret_chest_stranded", [])
        stranded.append(
            {
                "chest_id": prev.get("chest_id"),
                "items": list(prev.get("items", [])),
                "reason": "recast",
            }
        )

    # Exclusive possession transfer: remove stored items from carried/world inventory into the chest.
    stored_rows: list[dict[str, Any]] = []
    for iid in chosen_ids:
        if source_map[iid] == "unit":
            stored_rows.append(inv.pop(iid))
        else:
            assert isinstance(world_inv, dict)
            rem = int(world_inv.get(iid, 0)) - 1
            if rem > 0:
                world_inv[iid] = rem
            else:
                world_inv.pop(iid, None)
            stored_rows.append(
                {
                    "item_id": iid,
                    "world_item_id": iid,
                    "name": iid,
                    "cubic_feet": 1.0,
                    "living": False,
                    "source": "world_inventory",
                }
            )

    now = int(getattr(session, "elapsed_rounds", 0))
    state_dict: dict[str, Any] = {
        "active": True,
        "state": "ethereal",
        "caster_id": caster.id,
        "chest_id": pair.chest_id,
        "replica_id": pair.replica_id,
        "replica_intact": True,
        "cast_round": now,
        "last_day_checked": 0,
        "volume_cubic_feet": total_volume,
        "max_capacity_cubic_feet": MAX_CAPACITY_CUBIC_FEET,
        "items": stored_rows,
        "location": _session_location(session),
    }
    caster.spell_modifiers[SPELL_ID] = state_dict
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} hides Secret Chest ({len(stored_rows)} items, "
            f"{total_volume:.1f}/{MAX_CAPACITY_CUBIC_FEET:.0f} cu ft) on the Ethereal Plane."
        )
    return state_dict


def recall_secret_chest(session: Any, caster: Unit) -> dict[str, Any]:
    """Magic action: touch intact Tiny replica to recall the hidden chest from the Ethereal Plane."""
    chest = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(chest, dict) or not chest.get("active"):
        raise ValueError("No active Secret Chest spell to recall.")
    if not chest.get("replica_intact", False):
        raise ValueError("The Tiny replica chest is destroyed; the chest cannot be recalled.")
    if chest.get("state") != "ethereal":
        raise ValueError("Secret Chest is not currently on the Ethereal Plane.")
    from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

    if sanctum_blocks(session, "planar_travel", crosses_boundary=True, target_inside=True):
        raise ValueError("Private Sanctum blocks planar travel within the warded area.")
    chest["state"] = "recalled"
    chest["location"] = _session_location(session)
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} recalls Secret Chest to {chest['location'] or 'their side'}."
        )
    return chest


def dismiss_secret_chest(session: Any, caster: Unit) -> dict[str, Any]:
    """Magic action: touch recalled chest and intact replica to return it to the Ethereal Plane."""
    chest = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(chest, dict) or not chest.get("active"):
        raise ValueError("No active Secret Chest spell to dismiss.")
    if not chest.get("replica_intact", False):
        raise ValueError("The Tiny replica chest is destroyed.")
    if chest.get("state") != "recalled":
        raise ValueError("Secret Chest must be recalled before sending it back to the Ethereal Plane.")
    from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

    if sanctum_blocks(session, "planar_travel", crosses_boundary=True, target_inside=True):
        raise ValueError("Private Sanctum blocks planar travel within the warded area.")
    chest["state"] = "ethereal"
    if hasattr(session, "_note_learned"):
        session._note_learned(f"{caster.name} sends Secret Chest back to the Ethereal Plane.")
    return chest


def withdraw_item_from_chest(
    caster: Unit, item_id: str, *, session: Any | None = None
) -> dict[str, Any]:
    """Move a single item from a recalled chest back to real/caster inventory (exclusive possession)."""
    chest = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(chest, dict) or chest.get("state") not in {"recalled", "ended_material"}:
        raise ValueError("Secret Chest must be present on the Material Plane to withdraw items.")
    items: list[dict[str, Any]] = chest.get("items", [])
    for idx, row in enumerate(items):
        if row["item_id"] == item_id:
            removed = items.pop(idx)
            chest["volume_cubic_feet"] = round(
                sum(float(i["cubic_feet"]) for i in items), 4
            )
            world_inv = getattr(session, "inventory", None) if session is not None else None
            if removed.get("source") == "world_inventory" and isinstance(world_inv, dict):
                wkey = str(removed.get("world_item_id") or item_id)
                world_inv[wkey] = int(world_inv.get(wkey, 0)) + 1
            else:
                _party_inventory(caster)[item_id] = removed
            if session is not None and hasattr(session, "_note_learned"):
                session._note_learned(f"{caster.name} withdraws {removed['name']} from Secret Chest.")
            return removed
    raise ValueError(f"Item {item_id} is not in Secret Chest.")


def deposit_item_into_chest(
    caster: Unit, item_id: str, *, session: Any | None = None
) -> dict[str, Any]:
    """Move a single nonliving item from real/caster inventory into a recalled chest (capacity-checked)."""
    chest = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(chest, dict) or chest.get("state") not in {"recalled", "ended_material"}:
        raise ValueError("Secret Chest must be present on the Material Plane to deposit items.")
    inv = _party_inventory(caster)
    world_inv = getattr(session, "inventory", None) if session is not None else None
    from_world = False
    if item_id in inv:
        entry = dict(inv[item_id])
    elif isinstance(world_inv, dict) and int(world_inv.get(item_id, 0)) > 0:
        from_world = True
        meta = caster.spell_modifiers.get("secret_chest_meta")
        seq = int(meta.get("item_seq", 0) if isinstance(meta, dict) else 0) + 1
        entry = {
            "item_id": f"{item_id}#{seq}",
            "world_item_id": item_id,
            "name": item_id,
            "cubic_feet": 1.0,
            "living": False,
            "source": "world_inventory",
        }
    else:
        raise ValueError(f"Item {item_id} is not in {caster.name}'s inventory.")

    candidate_rows = [*chest.get("items", []), entry]
    total_volume = validate_contents(
        [
            ChestItem(
                item_id=str(r["item_id"]),
                name=str(r["name"]),
                cubic_feet=float(r["cubic_feet"]),
                living=bool(r.get("living", False)),
            )
            for r in candidate_rows
        ]
    )
    if from_world:
        assert isinstance(world_inv, dict)
        meta = caster.spell_modifiers.setdefault("secret_chest_meta", {})
        meta["item_seq"] = int(meta.get("item_seq", 0)) + 1
        rem = int(world_inv.get(item_id, 0)) - 1
        if rem > 0:
            world_inv[item_id] = rem
        else:
            world_inv.pop(item_id, None)
        moved = entry
    else:
        moved = inv.pop(item_id)
    chest.setdefault("items", []).append(moved)
    chest["volume_cubic_feet"] = total_volume
    if session is not None and hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} stores {moved['name']} in Secret Chest ({total_volume:.1f}/{MAX_CAPACITY_CUBIC_FEET:.0f} cu ft)."
        )
    return moved


def end_secret_chest(session: Any, caster: Unit, *, reason: str) -> dict[str, Any]:
    """End Secret Chest (dispelled, replica destroyed, or 60+ day loss check)."""
    chest = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(chest, dict) or not chest.get("active"):
        raise ValueError("No active Secret Chest spell to end.")
    chest["active"] = False
    chest["end_reason"] = reason
    if reason == "replica_destroyed":
        chest["replica_intact"] = False
        comp = caster.spell_modifiers.get("secret_chest_components")
        if isinstance(comp, dict):
            comp["replica_intact"] = False
    if chest.get("state") == "ethereal":
        # SRD p. 160: chest remains stranded on the Ethereal Plane (items NOT duplicated!).
        chest["state"] = "stranded_ethereal"
    else:
        chest["state"] = "ended_material"
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name}'s Secret Chest spell ended ({reason}; state: {chest['state']})."
        )
    return chest


def destroy_replica(session: Any, caster: Unit) -> dict[str, Any]:
    """Destroy the Tiny replica chest, ending the spell per SRD p. 160."""
    return end_secret_chest(session, caster, reason="replica_destroyed")


def check_elapsed_day_loss(
    session: Any,
    caster: Unit,
    *,
    rng: Any | None = None,
) -> bool:
    """Evaluate cumulative 5%/day loss checks after day 60 on the single world clock.

    Returns True if the spell ended on a failed day-end check.
    """
    chest = caster.spell_modifiers.get(SPELL_ID)
    if not isinstance(chest, dict) or not chest.get("active"):
        return False
    now = int(getattr(session, "elapsed_rounds", 0))
    cast_round = int(chest.get("cast_round", 0))
    elapsed_days = max(0, (now - cast_round) // ROUNDS_PER_DAY)
    last_checked = int(chest.get("last_day_checked", 0))
    if elapsed_days <= last_checked:
        return False
    roller = rng if rng is not None else getattr(session, "rng", random.Random(0))
    for day in range(last_checked + 1, elapsed_days + 1):
        chest["last_day_checked"] = day
        chance = cumulative_loss_chance_percent(day)
        if chance <= 0:
            continue
        roll = roller.randint(1, 100)
        if roll <= chance:
            end_secret_chest(session, caster, reason=f"day_{day}_ethereal_loss")
            return True
    return False


def tick_effects(session: Any, rounds: int) -> None:
    """Run elapsed-day loss checks for every party member with an active Secret Chest."""
    del rounds
    units_fn = getattr(session, "_resource_units", None)
    units = units_fn() if callable(units_fn) else {}
    for unit in units.values():
        check_elapsed_day_loss(session, unit)


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Secret Chest component acquisition, cast, recall, dismiss, deposit & withdraw actions."""
    rows: list[WorldActionView] = []
    world_inv = getattr(session, "inventory", None)
    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _has_spell(unit):
            continue
        has_comp = _has_valid_components(unit)
        if not has_comp:
            ok_gp, gp_reason = _world_can_afford(session, TOTAL_COMPONENT_COST_GP)
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:acquire_components",
                    label=f"Acquire Secret Chest & Replica ({unit.name}, {TOTAL_COMPONENT_COST_GP:,} gp)",
                    verb="utility_spell",
                    enabled=ok_gp,
                    reason=gp_reason,
                )
            )
        chest = unit.spell_modifiers.get(SPELL_ID)
        if isinstance(chest, dict) and chest.get("active"):
            if chest.get("state") == "ethereal":
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:recall",
                        label=f"Recall Secret Chest ({unit.name})",
                        verb="utility_spell",
                        enabled=bool(chest.get("replica_intact", False)),
                        reason=None if chest.get("replica_intact", False) else "Replica destroyed.",
                    )
                )
            elif chest.get("state") == "recalled":
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:dismiss",
                        label=f"Return Secret Chest to Ethereal Plane ({unit.name})",
                        verb="utility_spell",
                        enabled=bool(chest.get("replica_intact", False)),
                        reason=None if chest.get("replica_intact", False) else "Replica destroyed.",
                    )
                )
                cur_vol = float(chest.get("volume_cubic_feet", 0.0))
                if isinstance(world_inv, dict):
                    for wkey in sorted(world_inv):
                        if int(world_inv.get(wkey, 0)) > 0:
                            fits = cur_vol + 1.0 <= MAX_CAPACITY_CUBIC_FEET + 1e-9
                            rows.append(
                                WorldActionView(
                                    id=f"spell-w5:{SPELL_ID}:{unit.id}:deposit:{wkey}",
                                    label=f"Store {wkey} in Secret Chest ({unit.name})",
                                    verb="utility_spell",
                                    enabled=fits,
                                    reason=None if fits else "Secret Chest is full (12 cu ft).",
                                )
                            )
                for row in chest.get("items", []):
                    iid = str(row["item_id"])
                    rows.append(
                        WorldActionView(
                            id=f"spell-w5:{SPELL_ID}:{unit.id}:withdraw:{iid}",
                            label=f"Withdraw {row['name']} from Secret Chest ({unit.name})",
                            verb="utility_spell",
                            enabled=True,
                        )
                    )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:end",
                    label=f"End Secret Chest ({unit.name})",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        rank = _lowest_l4_plus_slot(unit)
        enabled = rank is not None and has_comp
        reason = None
        if rank is None:
            reason = "Requires a level 4+ spell slot."
        elif not has_comp:
            reason = f"Requires linked {CHEST_MIN_GP:,}+ GP chest and {REPLICA_MIN_GP}+ GP replica."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{unit.id}",
                label=f"Cast Secret Chest ({unit.name})",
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
    """Handle `spell-w5:secret_chest:<caster_id>[:<subaction>[:<item_id>]]`."""
    del target, units
    if spell_id != SPELL_ID or caster is None:
        return False
    parts = action_id.split(":", 4)
    if len(parts) == 3:
        cast_secret_chest(session, caster)
        return True
    subaction = parts[3]
    if subaction == "acquire_components":
        acquire_linked_components(session, caster)
        return True
    if subaction == "recall":
        recall_secret_chest(session, caster)
        return True
    if subaction == "dismiss":
        dismiss_secret_chest(session, caster)
        return True
    if subaction == "deposit" and len(parts) == 5:
        deposit_item_into_chest(caster, parts[4], session=session)
        return True
    if subaction == "withdraw" and len(parts) == 5:
        withdraw_item_from_chest(caster, parts[4], session=session)
        return True
    if subaction == "end":
        end_secret_chest(session, caster, reason="voluntary_end")
        return True
    raise ValueError(f"Unsupported Secret Chest action: {action_id}")


def handle_world_action(session: Any, action_id: str) -> bool:
    """Backward-compatible wrapper for legacy `secret-chest:<subaction>:<caster_id>` calls."""
    if not action_id.startswith("secret-chest:"):
        return False
    parts = action_id.split(":")
    if len(parts) != 3:
        return False
    _, subaction, caster_id = parts
    units_fn = getattr(session, "_resource_units", None)
    units = units_fn() if callable(units_fn) else {}
    caster = units.get(caster_id)
    if caster is None:
        raise ValueError("Caster not found in party.")
    if subaction == "recall":
        recall_secret_chest(session, caster)
        return True
    if subaction == "dismiss":
        dismiss_secret_chest(session, caster)
        return True
    return False
