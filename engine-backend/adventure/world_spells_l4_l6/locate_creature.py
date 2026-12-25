"""Locate Creature (Level 4 Divination) — exploration world consumer (TKT-75).

Canonical source: Spell Descriptions -> Locate Creature (p. 145),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from collections import deque
from typing import Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.locate_creature import LOCATE_CREATURE_DURATION_ROUNDS

LOCATE_PENDING_KEY = "locate_creature_pending"
LOCATE_ACTIVE_KEY = "locate_creature_active"


def _unit_has_locate_creature(unit: Unit) -> bool:
    if "locate_creature" in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    return bool(sel is not None and "locate_creature" in (sel.prepared or ()))


def _site_name(ir: Any, site_id: str) -> str:
    for site in getattr(ir, "sites", ()) or ():
        if getattr(site, "id", None) == site_id:
            return str(getattr(site, "name", site_id))
    return site_id


def _cross_site_route_step(session: Any, start_site: str, target_site: str) -> tuple[str | None, int | None]:
    """BFS across AdventureIR travel.edges when target actor is in another site."""
    ir = getattr(session, "ir", None)
    travel = getattr(ir, "travel", None) if ir is not None else None
    edges = getattr(travel, "edges", ()) or () if travel is not None else ()
    if not edges:
        return None, None
    adj: dict[str, list[str]] = {}
    for edge in edges:
        a = getattr(edge, "from_", None) or getattr(edge, "from_id", None)
        b = getattr(edge, "to", None)
        if a and b:
            adj.setdefault(str(a), []).append(str(b))
            adj.setdefault(str(b), []).append(str(a))
    queue: deque[tuple[str, str | None, int]] = deque([(start_site, None, 0)])
    visited = {start_site}
    while queue:
        cur_site, first_step, hops = queue.popleft()
        for nxt in adj.get(cur_site, ()):
            if nxt in visited:
                continue
            step = first_step or nxt
            if nxt == target_site:
                return _site_name(ir, step), hops + 1
            visited.add(nxt)
            queue.append((nxt, step, hops + 1))
    return None, None


def _world_route_step(session: Any, target_loc_id: str) -> tuple[str | None, int | None]:
    """Return (next_exit_or_site_name_or_here, hops) via BFS over authored exits and travel.edges."""
    start_loc = session._location()
    start_id = start_loc.id
    if start_id == target_loc_id:
        return "here", 0
    ir = getattr(session, "ir", None)
    if ir is None or not hasattr(ir, "location"):
        return None, None
    queue: deque[tuple[str, str | None, int]] = deque([(start_id, None, 0)])
    visited = {start_id}
    while queue:
        cur_id, first_step, hops = queue.popleft()
        cur = ir.location(cur_id)
        if cur is None:
            continue
        for ex in getattr(cur, "exits", ()) or ():
            nxt = ex.to
            if nxt in visited:
                continue
            step = first_step or nxt
            if nxt == target_loc_id:
                dest = ir.location(step)
                return (dest.name if dest else step), hops + 1
            visited.add(nxt)
            queue.append((nxt, step, hops + 1))
    # Cross-site fallback using ir.travel.edges.
    target_loc = ir.location(target_loc_id)
    start_site = getattr(start_loc, "site", None)
    target_site = getattr(target_loc, "site", None) if target_loc is not None else None
    if start_site and target_site and start_site != target_site:
        return _cross_site_route_step(session, str(start_site), str(target_site))
    return None, None


def _actor_location_map(ir: Any) -> dict[str, str]:
    """Map real AdventureIR actor IDs to their location IDs via loc.contains and actor.location."""
    mapping: dict[str, str] = {}
    for loc in getattr(ir, "locations", ()) or ():
        for ref in getattr(loc, "contains", ()) or ():
            if isinstance(ref, str) and ref.startswith("actor."):
                mapping[ref] = loc.id
    for actor in getattr(ir, "actors", ()) or ():
        aid = getattr(actor, "id", "")
        aloc = getattr(actor, "location", None)
        if aid and aloc:
            mapping[aid] = str(aloc)
    return mapping


def _world_targets(session: Any) -> list[tuple[str, str, str]]:
    """Return (query_id, label, location_id) for known/visited ir.actors and explicit overrides."""
    out: list[tuple[str, str, str]] = []
    seen_ids: set[str] = set()
    ir = getattr(session, "ir", None)
    visited = set(getattr(session, "visited_locations", ()) or ())
    cur_loc_id = getattr(session, "location_id", "")
    if cur_loc_id:
        visited.add(cur_loc_id)
    talked = set(getattr(session, "talked_to", ()) or ())
    familiar = set((session.equipment_state.get("familiar_actors") or ()))

    if ir is not None:
        loc_map = _actor_location_map(ir)
        for actor in getattr(ir, "actors", ()) or ():
            aid = getattr(actor, "id", "")
            if not aid or "dead" in aid.lower():
                continue
            loc_id = loc_map.get(aid, "")
            # Filter to actors known/visited/talked/familiar so unvisited hidden actors are never leaked.
            is_known = (
                aid in talked
                or aid in familiar
                or (loc_id and loc_id in visited)
            )
            if not is_known:
                continue
            name = str(getattr(actor, "name", aid))
            out.append((aid, name, loc_id))
            seen_ids.add(aid)

    overrides = session.equipment_state.get("locate_creature_world_overrides") or {}
    if isinstance(overrides, dict):
        for qid, ov in overrides.items():
            if not isinstance(qid, str) or qid in seen_ids or not isinstance(ov, dict):
                continue
            label = str(ov.get("label") or qid.replace("_", " ").title())
            loc_id = str(ov.get("location_id") or "")
            out.append((qid, label, loc_id))
            seen_ids.add(qid)
    return out


def _evaluate_world_cue(session: Any, query: str) -> dict[str, Any]:
    """Compute exploration direction cue from live adventure location state without leaking hidden entities."""
    from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

    cur_loc_id = getattr(session, "location_id", "")
    overrides = session.equipment_state.get("locate_creature_world_overrides") or {}
    ov = overrides.get(query) if isinstance(overrides, dict) else None
    if isinstance(ov, dict):
        if ov.get("lead_blocked"):
            return {"found": False, "reason": "blocked_by_lead", "toward": None, "hops": None}
        if ov.get("different_form"):
            return {"found": False, "reason": "different_form", "toward": None, "hops": None}
        if ov.get("out_of_range"):
            return {"found": False, "reason": "out_of_range", "toward": None, "hops": None}
        if ov.get("location_id"):
            target_loc = str(ov["location_id"])
            if sanctum_blocks(
                session,
                "divination_target",
                location_id=target_loc,
                crosses_boundary=(target_loc != cur_loc_id),
                target_inside=True,
            ):
                return {"found": False, "reason": "blocked_by_private_sanctum", "toward": None, "hops": None}
            toward, hops = _world_route_step(session, target_loc)
            return {
                "found": toward is not None,
                "reason": "located" if toward is not None else "not_found",
                "toward": toward,
                "hops": hops,
                "movement_direction": ov.get("movement_direction"),
            }
    ir = getattr(session, "ir", None)
    if ir is not None:
        loc_map = _actor_location_map(ir)
        loc_id = loc_map.get(query)
        if loc_id:
            if sanctum_blocks(
                session,
                "divination_target",
                location_id=loc_id,
                crosses_boundary=(loc_id != cur_loc_id),
                target_inside=True,
            ):
                return {"found": False, "reason": "blocked_by_private_sanctum", "toward": None, "hops": None}
            toward, hops = _world_route_step(session, loc_id)
            return {
                "found": toward is not None,
                "reason": "located" if toward is not None else "not_found",
                "toward": toward,
                "hops": hops,
                "movement_direction": None,
            }
    return {"found": False, "reason": "not_found", "toward": None, "hops": None}


def _sync_active_locate(session: Any, units: dict[str, Unit] | None = None) -> dict[str, Any] | None:
    """Keep LOCATE_ACTIVE_KEY synced with caster Concentration and auto-refresh on location travel."""
    active = session.equipment_state.get(LOCATE_ACTIVE_KEY)
    if not isinstance(active, dict):
        return None
    if units is None and hasattr(session, "_resource_units"):
        units = session._resource_units()
    cid = str(active.get("caster_id", ""))
    caster = units.get(cid) if units else None
    if (
        caster is None
        or caster.dead
        or caster.hp <= 0
        or caster.concentrating_ability != "locate_creature"
    ):
        session.equipment_state.pop(LOCATE_ACTIVE_KEY, None)
        return None
    cur_loc_id = getattr(session, "location_id", "")
    if cur_loc_id and active.get("last_location_id") != cur_loc_id:
        updated = dict(active)
        updated["last_location_id"] = cur_loc_id
        updated["cue"] = _evaluate_world_cue(session, str(updated.get("query", "")))
        session.equipment_state[LOCATE_ACTIVE_KEY] = updated
        return updated
    return active


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    rows: list[WorldActionView] = []
    pending = session.equipment_state.get(LOCATE_PENDING_KEY)
    if isinstance(pending, dict):
        caster_id = str(pending.get("caster_id", ""))
        caster = units.get(caster_id)
        if caster is not None and not caster.dead and caster.hp > 0:
            for qid, label, _loc_id in _world_targets(session):
                rows.append(WorldActionView(
                    id=f"spell-w5:locate_creature:{caster_id}:track:{qid}",
                    label=f"Locate Creature ({caster.name}): {label}",
                    verb="utility_spell",
                    enabled=True,
                    reason=None,
                ))
            rows.append(WorldActionView(
                id=f"spell-w5:locate_creature:{caster_id}:cancel",
                label=f"Cancel Locate Creature ({caster.name}, no cost)",
                verb="utility_spell",
                enabled=True,
                reason=None,
            ))
            return rows
        session.equipment_state.pop(LOCATE_PENDING_KEY, None)

    active = _sync_active_locate(session, units)
    if isinstance(active, dict):
        cid = str(active.get("caster_id", ""))
        caster = units.get(cid)
        if caster is not None and not caster.dead and caster.hp > 0:
            rows.append(WorldActionView(
                id=f"spell-w5:locate_creature:{cid}:refresh",
                label=f"Refresh Locate Creature ({caster.name})",
                verb="utility_spell",
                enabled=True,
                reason=None,
            ))
            rows.append(WorldActionView(
                id=f"spell-w5:locate_creature:{cid}:end",
                label=f"End Locate Creature Concentration ({caster.name})",
                verb="utility_spell",
                enabled=True,
                reason=None,
            ))

    for caster in units.values():
        if caster.dead or caster.hp <= 0 or not _unit_has_locate_creature(caster):
            continue
        base_reason: str | None = None
        if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
            base_reason = f"{caster.name} cannot cast spells right now."
        ok_slot, r_slot, _ = session._w5_slot_status(caster, 4)
        reason = base_reason or r_slot
        rows.append(WorldActionView(
            id=f"spell-w5:locate_creature:{caster.id}:open",
            label=f"Cast Locate Creature ({caster.name}, L4+ slot, Conc 1 hr)",
            verb="utility_spell",
            enabled=reason is None and ok_slot,
            reason=reason,
        ))
    return rows


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit,
    target: Unit | None,
    units: dict[str, Unit],
) -> bool:
    """Handle `spell-w5:locate_creature:<caster>:<open|cancel|track:<id>|refresh|end>`."""
    del target
    if spell_id != "locate_creature":
        return False
    parts = action_id.split(":", 4)
    verb = parts[3] if len(parts) > 3 else "open"
    if verb == "open":
        if not has_l4_l6_slot(caster, 4):
            raise ValueError("Requires a Level 4+ spell slot for Locate Creature.")
        session.equipment_state[LOCATE_PENDING_KEY] = {"caster_id": caster.id}
        return True
    if verb == "cancel":
        session.equipment_state.pop(LOCATE_PENDING_KEY, None)
        return True
    if verb == "end":
        session.equipment_state.pop(LOCATE_ACTIVE_KEY, None)
        if caster.concentrating_ability == "locate_creature":
            if hasattr(session, "_w4_end_concentration"):
                session._w4_end_concentration(caster)
            else:
                caster.concentrating_ability = None
                caster.concentration_rounds_left = 0
                caster.concentration_target_ids = []
        session._note_learned(f"{caster.name} ends Concentration on Locate Creature; guidance fades.")
        return True
    if verb == "refresh":
        active = _sync_active_locate(session, units)
        if not isinstance(active, dict) or active.get("caster_id") != caster.id:
            raise ValueError(f"{caster.name} is not concentrating on Locate Creature.")
        cue = _evaluate_world_cue(session, str(active.get("query", "")))
        active = dict(active)
        active["cue"] = cue
        active["last_location_id"] = getattr(session, "location_id", "")
        session.equipment_state[LOCATE_ACTIVE_KEY] = active
        if cue["found"]:
            session._note_learned(f"Locate Creature refreshes: sensed toward {cue['toward']}.")
        else:
            session._note_learned(f"Locate Creature refreshes: no signal ({cue['reason']}).")
        return True
    if verb == "track":
        if len(parts) < 5 or not parts[4]:
            raise ValueError("Choose a valid creature to locate.")
        query = parts[4]
        valid_ids = {qid for qid, _lbl, _loc in _world_targets(session)}
        if query not in valid_ids:
            raise ValueError(f"Unknown creature for Locate Creature: {query!r}.")
        if not has_l4_l6_slot(caster, 4):
            raise ValueError("Requires a Level 4+ spell slot for Locate Creature.")
        session.equipment_state.pop(LOCATE_PENDING_KEY, None)
        rank = spend_l4_l6_slot(caster, 4)
        if hasattr(session, "_w4_end_concentration"):
            session._w4_end_concentration(caster)
        caster.concentrating_ability = "locate_creature"
        caster.concentration_rounds_left = LOCATE_CREATURE_DURATION_ROUNDS
        caster.concentration_target_ids = [caster.id]
        cue = _evaluate_world_cue(session, query)
        session.equipment_state[LOCATE_ACTIVE_KEY] = {
            "caster_id": caster.id,
            "query": query,
            "slot_level": rank,
            "expires_round": session.elapsed_rounds + LOCATE_CREATURE_DURATION_ROUNDS,
            "last_location_id": getattr(session, "location_id", ""),
            "cue": cue,
        }
        if cue["found"]:
            session._note_learned(
                f"{caster.name} casts Locate Creature (L{rank}, Conc 1 hr): sensed toward {cue['toward']}."
            )
        else:
            session._note_learned(
                f"{caster.name} casts Locate Creature (L{rank}, Conc 1 hr): no direction ({cue['reason']})."
            )
        return True
    raise ValueError(f"Malformed Locate Creature action: {action_id!r}.")


def tick_effects(session: Any, rounds: int) -> None:
    if rounds <= 0:
        return
    units = session._resource_units() if hasattr(session, "_resource_units") else None
    active = _sync_active_locate(session, units)
    if not isinstance(active, dict):
        return
    if int(active.get("expires_round", 0)) <= session.elapsed_rounds + rounds:
        cid = str(active.get("caster_id", ""))
        session.equipment_state.pop(LOCATE_ACTIVE_KEY, None)
        caster = units.get(cid) if units else None
        if caster is not None and caster.concentrating_ability == "locate_creature":
            if hasattr(session, "_w4_end_concentration"):
                session._w4_end_concentration(caster)
            else:
                caster.concentrating_ability = None
                caster.concentration_rounds_left = 0
                caster.concentration_target_ids = []
