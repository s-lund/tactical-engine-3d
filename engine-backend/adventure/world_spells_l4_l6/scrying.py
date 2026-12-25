"""Exploration/world runtime for Scrying (creature mobile sensor, location fixed sensor, wards, reload).

Source: Spell Descriptions → Scrying, rules/SRD_CC_v5.2.pdf, p. 160;
docs/c5-l4-l6-spell-adaptations.md (A1 + A2 + A4). See NOTICE.

Follows the exact #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]` (`verb="utility_spell"`)
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `tick_effects(session, rounds) -> None`
- Persists active sensor, 24h retry locks, and focus ownership in `session.equipment_state['scrying']`.
- Resolves real `session.ir.actors` and visited `session.ir.locations` (never `loc.npcs`, never leaks concealed IDs).
"""
from __future__ import annotations

from typing import Any

from models import Unit, Vec3, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l4_l6.scrying import (
    CAST_TIME_ROUNDS,
    DURATION_ROUNDS,
    FOCUS_MIN_GP,
    RETRY_LOCK_ROUNDS,
    SPELL_ID,
    scrying_save_modifier,
)

_EQUIP_KEY = "scrying"
_PENDING_KEY = "scrying_pending"


def _has_spell(unit: Unit) -> bool:
    if SPELL_ID in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    return sel is not None and SPELL_ID in (sel.prepared or [])


def _store(session: Any) -> dict[str, Any]:
    eq = getattr(session, "equipment_state", None)
    if not isinstance(eq, dict):
        return {"sensors": {}, "retry_locks": {}, "focus_gp": {}, "warded_targets": [], "warded_locations": []}
    box = eq.get(_EQUIP_KEY)
    if not isinstance(box, dict):
        box = {"sensors": {}, "retry_locks": {}, "focus_gp": {}, "warded_targets": [], "warded_locations": []}
        eq[_EQUIP_KEY] = box
    box.setdefault("sensors", {})
    box.setdefault("retry_locks", {})
    box.setdefault("focus_gp", {})
    box.setdefault("warded_targets", [])
    box.setdefault("warded_locations", [])
    return box


def set_scrying_focus(session: Any, caster: Unit, value_gp: int) -> None:
    """Record a non-consumed scrying focus (crystal ball/mirror/font, >=1,000 GP; A4)."""
    _store(session)["focus_gp"][caster.id] = int(value_gp)


def _has_valid_focus(session: Any, caster: Unit) -> bool:
    if int(_store(session)["focus_gp"].get(caster.id, 0)) >= FOCUS_MIN_GP:
        return True
    afford_fn = getattr(session, "_w5_gp_afford", None)
    if callable(afford_fn):
        ok, _, _ = afford_fn(FOCUS_MIN_GP, "focus")
        if ok:
            return True
    return False


def _is_warded(session: Any, *, target_id: str | None = None, location_id: str | None = None) -> bool:
    box = _store(session)
    if target_id and target_id in box.get("warded_targets", []):
        return True
    if location_id and location_id in box.get("warded_locations", []):
        return True
    # Respect real Nondetection active on target or location.
    nd_fn = getattr(session, "_w5_nondetection_active_for", None)
    if callable(nd_fn):
        if target_id and nd_fn(target_id):
            return True
        if location_id and nd_fn(location_id):
            return True
    # Respect real Private Sanctum protections (block_divination_sensors / block_divination_targeting).
    if location_id:
        try:
            from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

            if sanctum_blocks(session, "divination_sensors", location_id=location_id):
                return True
            if target_id and sanctum_blocks(session, "divination_targeting", location_id=location_id):
                return True
        except Exception:
            pass
    # Fallback for raw equipment_state['private_sanctums'] dicts.
    eq = getattr(session, "equipment_state", None)
    sanctums = eq.get("private_sanctums") if isinstance(eq, dict) else None
    if location_id and isinstance(sanctums, dict) and location_id in sanctums:
        s = sanctums[location_id]
        if isinstance(s, dict):
            prots = set(s.get("protections") or [])
            if prots & {"divination", "block_divination_sensors", "block_divination_targeting"}:
                return True
    return False


def _resolve_actor_wisdom_and_plane(
    session: Any,
    actor_id: str,
    actor_obj: Any | None,
    units: dict[str, Unit] | None = None,
) -> tuple[int, str]:
    """Read real target Wisdom and plane from live unit, IR actor, or monster sheet."""
    if units and actor_id in units:
        u = units[actor_id]
        return int(getattr(u, "wisdom", 10) or 10), str(getattr(u, "plane", "material") or "material")
    wisdom: int | None = None
    plane = "material"
    if actor_obj is not None:
        raw_wis = getattr(actor_obj, "wisdom", None)
        if isinstance(raw_wis, int):
            wisdom = raw_wis
        raw_plane = getattr(actor_obj, "plane", None)
        if isinstance(raw_plane, str) and raw_plane.strip():
            plane = raw_plane.strip().lower()
        if wisdom is None:
            stat_key = str(getattr(actor_obj, "stat_block", "") or getattr(actor_obj, "kind", "") or "").strip()
            if stat_key:
                try:
                    from srd.monsters import SHEETS

                    sheet = SHEETS.get(stat_key)
                    if sheet is not None and hasattr(sheet, "wisdom"):
                        wisdom = int(sheet.wisdom)
                except Exception:
                    pass
    meta = _store(session).get("target_meta", {})
    if isinstance(meta, dict) and isinstance(meta.get(actor_id), dict):
        row = meta[actor_id]
        if "wisdom" in row:
            wisdom = int(row["wisdom"])
        if "plane" in row:
            plane = str(row["plane"]).strip().lower()
    return (wisdom if wisdom is not None else 10), plane


def _ir_actors(session: Any) -> list[dict[str, Any]]:
    """Resolve real authored actors from `session.ir.actors` (never `loc.npcs`)."""
    ir = getattr(session, "ir", None)
    actors = getattr(ir, "actors", None) if ir is not None else None
    if not actors:
        return []
    out: list[dict[str, Any]] = []
    iterable = actors.values() if isinstance(actors, dict) else actors
    for actor in iterable:
        aid = getattr(actor, "id", None)
        name = getattr(actor, "name", None) or str(aid)
        if not aid:
            continue
        loc_id = str(getattr(actor, "location_id", "") or getattr(actor, "location", "") or "")
        out.append({"id": str(aid), "name": str(name), "location_id": loc_id, "obj": actor})
    return out


def _visited_locations(session: Any) -> list[str]:
    visited = getattr(session, "visited_locations", None) or getattr(session, "visited", None)
    if visited:
        return sorted(str(loc) for loc in visited)
    loc = getattr(session, "location_id", "")
    return [str(loc)] if loc else []


def _sensor_view_summary(
    session: Any,
    *,
    location_id: str,
    target_name: str | None = None,
    concealed_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Limited disclosure: visible/audible summary without leaking unrevealed concealed IDs."""
    ir = getattr(session, "ir", None)
    loc_name = location_id
    if ir is not None and hasattr(ir, "locations"):
        locs = ir.locations
        loc_obj = locs.get(location_id) if isinstance(locs, dict) else next((l for l in locs if getattr(l, "id", None) == location_id), None)
        if loc_obj is not None:
            loc_name = str(getattr(loc_obj, "name", location_id))
    # Never disclose concealed unit IDs in the sensor summary!
    hidden = concealed_ids or set()
    visible_names = [
        a["name"] for a in _ir_actors(session)
        if a["location_id"] == location_id and a["id"] not in hidden
    ]
    return {
        "location_id": location_id,
        "location_name": loc_name,
        "target_name": target_name,
        "visible_occupants": visible_names,
        "audible": True,
        "luminous_orb_invisible": True,
    }


def cast_scrying_creature(
    session: Any,
    caster: Unit,
    *,
    target_id: str,
    target_name: str,
    target_location_id: str,
    target_wisdom: int = 10,
    knowledge: str = "firsthand",
    connection: str = "none",
    target_plane: str = "material",
    caster_plane: str = "material",
    target_nondetection: bool = False,
    concealed_ids: set[str] | None = None,
    rng: Any | None = None,
) -> dict[str, Any]:
    """Cast Scrying on a creature (10 min, 1,000+ GP focus, WIS save w/ modifiers, 24h retry lock)."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Scrying right now.")
    if not _has_valid_focus(session, caster):
        raise ValueError(f"Scrying requires a focus worth at least {FOCUS_MIN_GP:,} GP.")
    if target_plane.strip().lower() != caster_plane.strip().lower():
        raise ValueError("Scrying only targets a creature on the same plane of existence.")
    mod = scrying_save_modifier(knowledge, connection)

    now = int(getattr(session, "elapsed_rounds", 0))
    box = _store(session)
    lock_key = f"{caster.id}:{target_id}"
    locked_until = int(box["retry_locks"].get(lock_key, 0))
    if locked_until > now:
        raise ValueError(
            f"{target_name} resisted Scrying and cannot be targeted again for 24 hours."
        )

    ranks = available_l4_l6_ranks(caster, 5)
    if not ranks:
        raise ValueError(f"{caster.name} has no level 5+ spell slot available for Scrying.")

    # Atomic spend after all eligibility, focus, plane, and 24h-lock checks pass.
    spend_l4_l6_slot(caster, ranks[0])
    if hasattr(session, "_elapse"):
        session._elapse(CAST_TIME_ROUNDS)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds = int(session.elapsed_rounds) + CAST_TIME_ROUNDS
    now = int(getattr(session, "elapsed_rounds", 0))

    # Ward check (Nondetection / Private Sanctum): spell fails without disclosing target info.
    if target_nondetection or _is_warded(session, target_id=target_id, location_id=target_location_id):
        return {"connected": False, "reason": "warded", "sensor": None}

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
        extra=mod,
    )
    if save.success:
        box["retry_locks"][lock_key] = now + RETRY_LOCK_ROUNDS
        return {
            "connected": False,
            "reason": "saved",
            "save_total": save.total,
            "dc": dc,
            "modifier": mod,
            "locked_until_round": now + RETRY_LOCK_ROUNDS,
            "sensor": None,
        }

    caster.concentrating_ability = SPELL_ID
    sensor = {
        "active": True,
        "caster_id": caster.id,
        "sensor_kind": "mobile",
        "follows_target_id": target_id,
        "target_name": target_name,
        "location_id": target_location_id,
        "expires_round": now + DURATION_ROUNDS,
        "view": _sensor_view_summary(
            session,
            location_id=target_location_id,
            target_name=target_name,
            concealed_ids=concealed_ids,
        ),
    }
    box["sensors"][caster.id] = sensor
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} scries on {target_name} (mobile sensor within 10 ft, Concentration 10 min)."
        )
    return {
        "connected": True,
        "reason": "ok",
        "save_total": save.total,
        "dc": dc,
        "modifier": mod,
        "sensor": sensor,
    }


def cast_scrying_location(
    session: Any,
    caster: Unit,
    *,
    location_id: str,
    concealed_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Cast Scrying on a familiar (visited) location: fixed sensor, no save required."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Scrying right now.")
    if not _has_valid_focus(session, caster):
        raise ValueError(f"Scrying requires a focus worth at least {FOCUS_MIN_GP:,} GP.")
    if location_id not in _visited_locations(session):
        raise ValueError(f"Scrying requires a location you have seen ({location_id} is unfamiliar).")
    ranks = available_l4_l6_ranks(caster, 5)
    if not ranks:
        raise ValueError(f"{caster.name} has no level 5+ spell slot available for Scrying.")

    spend_l4_l6_slot(caster, ranks[0])
    if hasattr(session, "_elapse"):
        session._elapse(CAST_TIME_ROUNDS)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds = int(session.elapsed_rounds) + CAST_TIME_ROUNDS
    now = int(getattr(session, "elapsed_rounds", 0))

    if _is_warded(session, location_id=location_id):
        return {"connected": False, "reason": "warded", "sensor": None}

    caster.concentrating_ability = SPELL_ID
    sensor = {
        "active": True,
        "caster_id": caster.id,
        "sensor_kind": "fixed",
        "follows_target_id": None,
        "target_name": None,
        "location_id": location_id,
        "expires_round": now + DURATION_ROUNDS,
        "view": _sensor_view_summary(
            session, location_id=location_id, concealed_ids=concealed_ids
        ),
    }
    _store(session)["sensors"][caster.id] = sensor
    if hasattr(session, "_note_learned"):
        place = _sensor_view_summary(session, location_id=location_id)["location_name"]
        session._note_learned(
            f"{caster.name} places a fixed Scrying sensor at {place} (Concentration 10 min)."
        )
    return {"connected": True, "reason": "ok", "sensor": sensor}


def move_scried_target(session: Any, target_id: str, new_location_id: str) -> None:
    """Mobile creature sensors follow the target; fixed location sensors stay put."""
    sensors = _store(session)["sensors"]
    for sensor in sensors.values():
        if (
            isinstance(sensor, dict)
            and sensor.get("active")
            and sensor.get("sensor_kind") == "mobile"
            and sensor.get("follows_target_id") == target_id
        ):
            if _is_warded(session, location_id=new_location_id):
                sensor["active"] = False
                sensor["view"] = None
                continue
            sensor["location_id"] = new_location_id
            sensor["view"] = _sensor_view_summary(
                session, location_id=new_location_id, target_name=sensor.get("target_name")
            )


def end_scrying_concentration(session: Any, caster: Unit) -> bool:
    """End Concentration on Scrying, terminating the remote sensor view."""
    sensors = _store(session)["sensors"]
    removed = sensors.pop(caster.id, None) is not None
    if caster.concentrating_ability == SPELL_ID:
        caster.concentrating_ability = ""
    return removed


def tick_effects(session: Any, rounds: int) -> None:
    """Expire 10-minute Scrying sensors and prune elapsed 24h retry locks on the single world clock."""
    now = int(getattr(session, "elapsed_rounds", 0)) + int(rounds)
    box = _store(session)
    units_fn = getattr(session, "_resource_units", None)
    units = units_fn() if callable(units_fn) else {}
    for cid in list(box["sensors"].keys()):
        sensor = box["sensors"][cid]
        caster = units.get(cid)
        expired = now >= int(sensor.get("expires_round", 0))
        lost_conc = caster is not None and caster.concentrating_ability != SPELL_ID
        if expired or lost_conc or not sensor.get("active"):
            box["sensors"].pop(cid, None)
            if caster is not None and caster.concentrating_ability == SPELL_ID:
                caster.concentrating_ability = ""
    for lock_key in list(box["retry_locks"].keys()):
        if now >= int(box["retry_locks"][lock_key]):
            box["retry_locks"].pop(lock_key, None)


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Scrying exploration actions (`verb='utility_spell'`)."""
    eq = getattr(session, "equipment_state", None)
    pending = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None
    rows: list[WorldActionView] = []
    if isinstance(pending, dict) and pending.get("caster_id") in units:
        cid = str(pending["caster_id"])
        caster = units[cid]
        cur_knowledge = str(pending.get("knowledge", "firsthand"))
        cur_connection = str(pending.get("connection", "none"))
        cur_mod = scrying_save_modifier(cur_knowledge, cur_connection)
        for k_opt in ("secondhand", "firsthand", "extensive"):
            marker = " [selected]" if k_opt == cur_knowledge else ""
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{cid}:knowledge:{k_opt}",
                    label=f"Scrying Knowledge: {k_opt}{marker}",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        for c_opt in ("none", "likeness", "possession", "body_part"):
            marker = " [selected]" if c_opt == cur_connection else ""
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{cid}:connection:{c_opt}",
                    label=f"Scrying Connection: {c_opt.replace('_', ' ')}{marker}",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        for actor in _ir_actors(session):
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{cid}:creature:{actor['id']}",
                    label=f"Scry Creature ({caster.name}): {actor['name']} (save mod {cur_mod:+d})",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        for loc_id in _visited_locations(session):
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{cid}:location:{loc_id}",
                    label=f"Scry Location ({caster.name}): {session.ir.location(loc_id).name}",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{cid}:cancel",
                label="Cancel Scrying",
                verb="utility_spell",
                enabled=True,
            )
        )
        return rows

    sensors = _store(session)["sensors"]
    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _has_spell(unit):
            continue
        if unit.id in sensors and sensors[unit.id].get("active"):
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:end",
                    label=f"End Scrying ({unit.name})",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        ranks = available_l4_l6_ranks(unit, 5)
        has_focus = _has_valid_focus(session, unit)
        enabled = bool(ranks) and has_focus
        reason = None
        if not ranks:
            reason = "Requires a level 5+ spell slot."
        elif not has_focus:
            reason = f"Requires a focus worth {FOCUS_MIN_GP:,}+ GP."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{unit.id}:open",
                label=f"Cast Scrying ({unit.name}, 10 min)",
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
    """Handle `spell-w5:scrying:<caster>:open|cancel|end|knowledge:<k>|connection:<c>|creature:<id>|location:<id>`."""
    del target
    if spell_id != SPELL_ID or caster is None:
        return False
    parts = action_id.split(":")
    sub = parts[3] if len(parts) >= 4 else "open"
    eq = getattr(session, "equipment_state", None)

    if sub == "open":
        if not available_l4_l6_ranks(caster, 5):
            raise ValueError(f"{caster.name} has no level 5+ spell slot available.")
        if not _has_valid_focus(session, caster):
            raise ValueError(f"Scrying requires a focus worth at least {FOCUS_MIN_GP:,} GP.")
        if isinstance(eq, dict):
            eq[_PENDING_KEY] = {
                "caster_id": caster.id,
                "knowledge": "firsthand",
                "connection": "none",
            }
        return True

    if sub == "knowledge" and len(parts) >= 5:
        scrying_save_modifier(parts[4], "none")  # validate option
        if isinstance(eq, dict):
            pending = eq.get(_PENDING_KEY) if isinstance(eq.get(_PENDING_KEY), dict) else {"caster_id": caster.id}
            pending["knowledge"] = parts[4]
            pending.setdefault("connection", "none")
            eq[_PENDING_KEY] = pending
        return True

    if sub == "connection" and len(parts) >= 5:
        scrying_save_modifier("firsthand", parts[4])  # validate option
        if isinstance(eq, dict):
            pending = eq.get(_PENDING_KEY) if isinstance(eq.get(_PENDING_KEY), dict) else {"caster_id": caster.id}
            pending.setdefault("knowledge", "firsthand")
            pending["connection"] = parts[4]
            eq[_PENDING_KEY] = pending
        return True

    if sub == "cancel":
        if isinstance(eq, dict):
            eq.pop(_PENDING_KEY, None)
        return True

    if sub == "end":
        end_scrying_concentration(session, caster)
        return True

    pending_before = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None
    knowledge = str(pending_before.get("knowledge", "firsthand")) if isinstance(pending_before, dict) else "firsthand"
    connection = str(pending_before.get("connection", "none")) if isinstance(pending_before, dict) else "none"
    if isinstance(eq, dict):
        eq.pop(_PENDING_KEY, None)

    if sub == "creature" and len(parts) >= 5:
        tid = parts[4]
        actor = next((a for a in _ir_actors(session) if a["id"] == tid), None)
        tname = actor["name"] if actor else tid
        tloc = actor["location_id"] if actor else str(getattr(session, "location_id", ""))
        twis, tplane = _resolve_actor_wisdom_and_plane(
            session, tid, actor.get("obj") if actor else None, units
        )
        cplane = str(getattr(caster, "plane", "material") or "material")
        cast_scrying_creature(
            session,
            caster,
            target_id=tid,
            target_name=tname,
            target_location_id=tloc,
            target_wisdom=twis,
            knowledge=knowledge,
            connection=connection,
            target_plane=tplane,
            caster_plane=cplane,
        )
        return True

    if sub == "location" and len(parts) >= 5:
        cast_scrying_location(session, caster, location_id=parts[4])
        return True

    return False
