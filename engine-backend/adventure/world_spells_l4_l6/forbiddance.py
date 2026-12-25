"""Exploration/world runtime for Forbiddance (wards, Ritual, 30-day permanence, reload, dispel).

Source: Spell Descriptions → Forbiddance, rules/SRD_CC_v5.2.pdf, p. 133;
docs/c5-l4-l6-spell-adaptations.md (A1 + A4). See NOTICE.

Follows the exact #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]` (`verb="utility_spell"`)
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `tick_effects(session, rounds) -> None`
- Persists active/permanent wards and ruby dust components in `session.equipment_state['forbiddance']`.
"""
from __future__ import annotations

from typing import Any

from adventure.world_spells_l4_l6.find_the_path import _location_name
from models import AreaEffect, Unit, Vec2, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.forbiddance import (
    BLOCKED_TRAVEL_MODES,
    CAST_TIME_ROUNDS,
    ONE_DAY_ROUNDS,
    PERMANENCE_DAYS,
    RITUAL_CAST_ROUNDS,
    RUBY_DUST_MIN_GP,
    SPELL_ID,
    validate_forbiddance_params,
)

_EQUIP_KEY = "forbiddance"
_PENDING_KEY = "forbiddance_pending"


def _has_spell(unit: Unit) -> bool:
    if SPELL_ID in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    return sel is not None and SPELL_ID in (sel.prepared or [])


def _store(session: Any) -> dict[str, Any]:
    eq = getattr(session, "equipment_state", None)
    if not isinstance(eq, dict):
        return {"wards": {}, "ruby_dust_gp": {}}
    box = eq.get(_EQUIP_KEY)
    if not isinstance(box, dict):
        box = {"wards": {}, "ruby_dust_gp": {}}
        eq[_EQUIP_KEY] = box
    box.setdefault("wards", {})
    box.setdefault("ruby_dust_gp", {})
    return box


def add_ruby_dust(session: Any, caster: Unit, value_gp: int) -> None:
    """Add ruby dust component (1,000+ GP; consumed only on 30th consecutive day)."""
    dust = _store(session)["ruby_dust_gp"].setdefault(caster.id, [])
    dust.append(int(value_gp))


def _find_ruby_dust_idx(session: Any, caster: Unit) -> int | None:
    dust = _store(session)["ruby_dust_gp"].get(caster.id, [])
    for idx, val in enumerate(dust):
        if int(val) >= RUBY_DUST_MIN_GP:
            return idx
    return None


def _can_afford_ruby_dust_gp(session: Any) -> bool:
    inv = getattr(session, "inventory", None)
    if isinstance(inv, dict) and int(inv.get("ruby_dust_1000gp", 0) or 0) > 0:
        return True
    if hasattr(session, "_w5_gp_afford"):
        ok, _reason, _label = session._w5_gp_afford(RUBY_DUST_MIN_GP, "ruby dust")
        return bool(ok)
    return int(getattr(session, "currency", 0) or 0) >= RUBY_DUST_MIN_GP * 10


def _has_ruby_dust(session: Any, caster: Unit) -> bool:
    return _find_ruby_dust_idx(session, caster) is not None or _can_afford_ruby_dust_gp(session)


def cast_forbiddance_in_world(
    session: Any,
    caster: Unit,
    *,
    location_id: str | None = None,
    floor_sq_feet: int = 10000,
    creature_types: list[str] | tuple[str, ...] = ("fiend", "undead"),
    damage_type: str = "radiant",
    password: str = "",
    ritual: bool = False,
    tiles: list[tuple[int, int]] | None = None,
) -> dict[str, Any]:
    """Cast Forbiddance (10 min or Ritual): overlap check, 1,000+ GP ruby dust, 30-day permanence."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Forbiddance right now.")
    norm_types, norm_dmg = validate_forbiddance_params(
        floor_sq_feet=floor_sq_feet,
        creature_types=creature_types,
        damage_type=damage_type,
    )
    dust_idx = _find_ruby_dust_idx(session, caster)
    if dust_idx is None and not _can_afford_ruby_dust_gp(session):
        raise ValueError(f"Forbiddance requires ruby dust worth at least {RUBY_DUST_MIN_GP:,} GP.")

    loc_id = str(location_id or getattr(session, "location_id", "") or "sanctuary")
    box = _store(session)
    prior_raw = box["wards"].get(loc_id)
    existing = dict(prior_raw) if isinstance(prior_raw, dict) else None
    ward_tiles = [list(t) for t in (tiles or [(x, y) for x in range(4, 9) for y in range(4, 9)])]
    tile_set = {(int(t[0]), int(t[1])) for t in ward_tiles}

    # SRD p. 133: area can't overlap with another Forbiddance spell (unless same caster renewing daily).
    for other_loc, other in box["wards"].items():
        if not isinstance(other, dict) or not other.get("active"):
            continue
        if other_loc == loc_id and other.get("caster_id") == caster.id:
            continue  # Daily repetition by the same caster in the same location.
        other_tiles = {(int(t[0]), int(t[1])) for t in other.get("tiles", [])}
        if other_loc == loc_id or (tile_set & other_tiles):
            raise ValueError(
                f"Forbiddance cannot overlap an existing Forbiddance ward at {other_loc}."
            )

    if not ritual:
        ranks = available_l4_l6_ranks(caster, 6)
        if not ranks:
            raise ValueError(f"{caster.name} has no level 6 spell slot available for Forbiddance.")
        spend_l4_l6_slot(caster, ranks[0])
        cast_rounds = CAST_TIME_ROUNDS
    else:
        cast_rounds = RITUAL_CAST_ROUNDS

    if hasattr(session, "_elapse"):
        session._elapse(cast_rounds)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds = int(getattr(session, "elapsed_rounds", 0)) + cast_rounds
    now = int(getattr(session, "elapsed_rounds", 0))

    consecutive = 1
    if isinstance(existing, dict) and existing.get("active") and existing.get("caster_id") == caster.id:
        consecutive = int(existing.get("consecutive_days", 1)) + 1

    permanent = consecutive >= PERMANENCE_DAYS
    consumed_gp = 0
    if permanent:
        # SRD p. 133: Material components are consumed ONLY on the 30th casting!
        cur_dust_idx = _find_ruby_dust_idx(session, caster)
        inv = getattr(session, "inventory", None)
        if cur_dust_idx is not None:
            consumed_gp = int(box["ruby_dust_gp"][caster.id].pop(cur_dust_idx))
        elif isinstance(inv, dict) and int(inv.get("ruby_dust_1000gp", 0) or 0) > 0:
            inv["ruby_dust_1000gp"] = int(inv["ruby_dust_1000gp"]) - 1
            if inv["ruby_dust_1000gp"] <= 0:
                inv.pop("ruby_dust_1000gp", None)
            consumed_gp = RUBY_DUST_MIN_GP
        elif hasattr(session, "_w5_gp_spend"):
            session._w5_gp_spend(RUBY_DUST_MIN_GP, "ruby dust")
            consumed_gp = RUBY_DUST_MIN_GP
        else:
            session.currency = int(getattr(session, "currency", 0) or 0) - RUBY_DUST_MIN_GP * 10
            consumed_gp = RUBY_DUST_MIN_GP

    ward = {
        "active": True,
        "location_id": loc_id,
        "caster_id": caster.id,
        "floor_sq_feet": int(floor_sq_feet),
        "max_height_feet": 30,
        "creature_types": norm_types,
        "damage_type": norm_dmg,
        "password": password,
        "tiles": ward_tiles,
        "ritual": bool(ritual),
        "consecutive_days": consecutive,
        "permanent": permanent,
        "consumed_ruby_dust_gp": consumed_gp,
        "expires_round": None if permanent else now + ONE_DAY_ROUNDS,
    }
    box["wards"][loc_id] = ward
    if hasattr(session, "_note_learned"):
        status = "PERMANENT until dispelled (ruby dust consumed)" if permanent else f"day {consecutive}/30 (24h)"
        session._note_learned(
            f"{caster.name} casts Forbiddance at {_location_name(getattr(session, "ir", None), loc_id)} ({status}; blocks teleport/planar travel; 5d10 {norm_dmg})."
        )
    return ward


def blocks_world_travel(session: Any, *, location_id: str, travel_mode: str) -> bool:
    """True if an active/permanent Forbiddance at `location_id` blocks `travel_mode`."""
    if travel_mode.strip().lower() not in BLOCKED_TRAVEL_MODES:
        return False
    ward = _store(session)["wards"].get(location_id)
    if not isinstance(ward, dict) or not ward.get("active"):
        return False
    if ward.get("permanent"):
        return True
    now = int(getattr(session, "elapsed_rounds", 0))
    return now < int(ward.get("expires_round", 0))


def dispel_forbiddance(session: Any, location_id: str) -> bool:
    """Dispel an active or permanent Forbiddance ward at `location_id`."""
    return _store(session)["wards"].pop(location_id, None) is not None


def carry_forbiddance_to_combat(
    world_session: Any,
    combat_session: Any,
    caster: Unit | None = None,
    *,
    location_id: str | None = None,
) -> AreaEffect | None:
    """Project an active/permanent exploration Forbiddance ward into a combat arena."""
    loc_id = str(location_id or getattr(world_session, "location_id", "") or "")
    ward = _store(world_session)["wards"].get(loc_id)
    if not isinstance(ward, dict) or not ward.get("active"):
        return None
    if not ward.get("permanent"):
        now = int(getattr(world_session, "elapsed_rounds", 0))
        if now >= int(ward.get("expires_round", 0)):
            return None
    if caster is None:
        cid = str(ward.get("caster_id", "") or "")
        combat_units = getattr(combat_session, "units", {}) or {}
        caster = combat_units.get(cid)
        if caster is None:
            caster = next((u for u in combat_units.values() if u.controller == "player"), None)
        if caster is None:
            return None
    grid = getattr(combat_session, "grid", None)
    gw = int(getattr(grid, "width", 999) or 999)
    gh = int(getattr(grid, "height", 999) or 999)
    tiles = [
        Vec2(x=int(t[0]), y=int(t[1]))
        for t in ward.get("tiles", [])
        if 0 <= int(t[0]) < gw and 0 <= int(t[1]) < gh
    ]
    origin = tiles[0] if tiles else Vec2(x=caster.position.x, y=caster.position.y)
    area = AreaEffect(
        id=f"{SPELL_ID}:{loc_id}",
        ability_id=SPELL_ID,
        source_id=caster.id,
        slot_level=6,
        origin=origin,
        tiles=tiles,
        meta={
            "non_concentration": True,
            "location_id": loc_id,
            "creature_types": list(ward.get("creature_types", [])),
            "damage_type": str(ward.get("damage_type", "radiant")),
            "password": str(ward.get("password", "")),
            "permanent": bool(ward.get("permanent", False)),
            "entered_this_turn": [],
        },
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != SPELL_ID] + [area]
    combat_session._refresh_area_projection()
    return area


def tick_effects(session: Any, rounds: int) -> None:
    """Expire non-permanent 24h Forbiddance wards on the single world clock; keep permanent ones."""
    now = int(getattr(session, "elapsed_rounds", 0)) + max(0, int(rounds))
    wards = _store(session)["wards"]
    for loc_id in list(wards.keys()):
        ward = wards[loc_id]
        if not isinstance(ward, dict) or not ward.get("active"):
            wards.pop(loc_id, None)
            continue
        if ward.get("permanent"):
            continue
        if now >= int(ward.get("expires_round", 0)):
            wards.pop(loc_id, None)


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Forbiddance exploration actions (`verb='utility_spell'`)."""
    eq = getattr(session, "equipment_state", None)
    pending = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None
    rows: list[WorldActionView] = []
    if isinstance(pending, dict) and pending.get("caster_id") in units:
        cid = str(pending["caster_id"])
        caster = units[cid]
        has_slot = bool(available_l4_l6_ranks(caster, 6))
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{cid}:paid",
                label=f"Cast Forbiddance ({caster.name}, Level 6 slot, 10 min)",
                verb="utility_spell",
                enabled=has_slot,
                reason=None if has_slot else "Requires a level 6 spell slot.",
            )
        )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{cid}:ritual",
                label=f"Cast Forbiddance as Ritual ({caster.name}, 20 min, 0 slots)",
                verb="utility_spell",
                enabled=True,
            )
        )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{cid}:cancel",
                label="Cancel Forbiddance",
                verb="utility_spell",
                enabled=True,
            )
        )
        return rows

    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _has_spell(unit):
            continue
        has_owned_dust = _find_ruby_dust_idx(session, unit) is not None
        has_dust = _has_ruby_dust(session, unit)
        if not has_owned_dust and _can_afford_ruby_dust_gp(session):
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:acquire_ruby_dust",
                    label=f"Acquire Ruby Dust for Forbiddance ({RUBY_DUST_MIN_GP:,} GP)",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{unit.id}:open",
                label=f"Cast Forbiddance ({unit.name}, 10 min or Ritual)",
                verb="utility_spell",
                enabled=has_dust,
                reason=None if has_dust else f"Requires ruby dust worth {RUBY_DUST_MIN_GP:,}+ GP.",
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
    """Handle `spell-w5:forbiddance:<caster>:acquire_ruby_dust|open|cancel|paid|ritual`."""
    del target, units
    if spell_id != SPELL_ID or caster is None:
        return False
    parts = action_id.split(":")
    sub = parts[3] if len(parts) >= 4 else "open"
    eq = getattr(session, "equipment_state", None)

    if sub == "acquire_ruby_dust":
        if hasattr(session, "_w5_gp_spend"):
            session._w5_gp_spend(RUBY_DUST_MIN_GP, "ruby dust")
        else:
            need_sp = RUBY_DUST_MIN_GP * 10
            cur_sp = int(getattr(session, "currency", 0) or 0)
            if cur_sp < need_sp:
                raise ValueError(f"Forbiddance requires ruby dust worth at least {RUBY_DUST_MIN_GP:,} GP.")
            session.currency = cur_sp - need_sp
        add_ruby_dust(session, caster, RUBY_DUST_MIN_GP)
        if hasattr(session, "_note_learned"):
            session._note_learned(f"{caster.name} acquires ruby dust worth {RUBY_DUST_MIN_GP:,} GP.")
        return True

    if sub == "open":
        if not _has_ruby_dust(session, caster):
            raise ValueError(f"Forbiddance requires ruby dust worth at least {RUBY_DUST_MIN_GP:,} GP.")
        if isinstance(eq, dict):
            eq[_PENDING_KEY] = {"caster_id": caster.id}
        return True

    if sub == "cancel":
        if isinstance(eq, dict):
            eq.pop(_PENDING_KEY, None)
        return True

    if isinstance(eq, dict):
        eq.pop(_PENDING_KEY, None)
    if sub == "ritual":
        cast_forbiddance_in_world(session, caster, ritual=True)
        return True
    if sub == "paid":
        cast_forbiddance_in_world(session, caster, ritual=False)
        return True
    return False
