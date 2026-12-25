"""Find the Path (Level 6 Divination) — exploration world consumer (TKT-100).

Canonical source: Spell Descriptions -> Find the Path (p. 131),
rules/SRD_CC_v5.2.pdf (SRD 5.2); adaptation contracts A1 + A4 in
docs/c5-l4-l6-spell-adaptations.md; attribution in repo-root NOTICE.

Exports the #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]`
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `tick_effects(session, rounds) -> None`
"""
from __future__ import annotations

from collections import deque
import heapq
from typing import Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import get_spell_slots, has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.find_the_path import (
    FIND_THE_PATH_CASTING_ROUNDS,
    FIND_THE_PATH_DURATION_ROUNDS,
    FIND_THE_PATH_FOCUS_MIN_GP,
    FIND_THE_PATH_ID,
    has_divination_tools_focus,
    validate_find_the_path_destination,
)

FIND_THE_PATH_PENDING_KEY = "find_the_path_pending"
FIND_THE_PATH_ACTIVE_KEY = "find_the_path_active"


def _unit_has_find_the_path(unit: Unit) -> bool:
    if FIND_THE_PATH_ID in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    return bool(sel is not None and FIND_THE_PATH_ID in (sel.prepared or ()))


def _site_name(ir: Any, site_id: str) -> str:
    for site in getattr(ir, "sites", ()) or ():
        if getattr(site, "id", None) == site_id:
            return str(getattr(site, "name", site_id))
    return site_id


def _safe_location(ir: Any, loc_id: str) -> Any | None:
    if ir is None or not hasattr(ir, "location"):
        return None
    try:
        return ir.location(loc_id)
    except KeyError:
        return None


def _location_name(ir: Any, loc_id: str) -> str:
    loc = _safe_location(ir, loc_id)
    if loc is not None and getattr(loc, "name", ""):
        return str(loc.name)
    return loc_id


def _familiar_location_ids(session: Any) -> set[str]:
    """Return fixed location IDs the party is familiar with (visited, current, or explicitly familiar)."""
    familiar: set[str] = set(getattr(session, "visited_locations", ()) or ())
    cur = getattr(session, "location_id", "")
    if cur:
        familiar.add(cur)
    eq_familiar = session.equipment_state.get("familiar_locations") or ()
    if isinstance(eq_familiar, (list, tuple, set)):
        familiar.update(str(x) for x in eq_familiar if x)
    return familiar


def _shortest_site_route(
    ir: Any, start_site: str, target_site: str
) -> tuple[list[str], int] | None:
    """Weighted shortest physical route (Dijkstra by cost_halfdays, then hops) over `ir.travel.edges`."""
    travel = getattr(ir, "travel", None) if ir is not None else None
    edges = getattr(travel, "edges", ()) or () if travel is not None else ()
    if not edges:
        return None
    adj: dict[str, list[tuple[str, int]]] = {}
    for edge in edges:
        a = getattr(edge, "from_", None) or getattr(edge, "from_id", None)
        b = getattr(edge, "to", None)
        cost = int(getattr(edge, "cost_halfdays", 1) or 0)
        if a and b:
            adj.setdefault(str(a), []).append((str(b), cost))
            adj.setdefault(str(b), []).append((str(a), cost))

    heap: list[tuple[int, int, str, list[str]]] = [(0, 0, start_site, [start_site])]
    best: dict[str, tuple[int, int]] = {start_site: (0, 0)}
    while heap:
        cost, hops, cur, path = heapq.heappop(heap)
        if cur == target_site:
            return path, cost
        if (cost, hops) > best.get(cur, (10**9, 10**9)):
            continue
        for nxt, edge_cost in adj.get(cur, ()):
            cand = (cost + edge_cost, hops + 1)
            if cand < best.get(nxt, (10**9, 10**9)):
                best[nxt] = cand
                heapq.heappush(heap, (cand[0], cand[1], nxt, path + [nxt]))
    return None


def compute_direct_route(session: Any, destination_id: str) -> dict[str, Any]:
    """Compute shortest physical route, distance, and junction exit over the real adventure travel graph.

    Never mutates location or grants free travel.
    """
    cur_id = str(getattr(session, "location_id", "") or "")
    ir = getattr(session, "ir", None)
    dest_name = _location_name(ir, destination_id)
    if cur_id == destination_id:
        return {
            "reachable": True,
            "arrived": True,
            "hops": 0,
            "cost_halfdays": 0,
            "distance_text": "0 steps (arrived)",
            "direction": "You have arrived at the destination.",
            "next_step_id": None,
            "next_step_name": None,
            "route_ids": [cur_id],
            "junction_choices": [],
        }

    # 1. BFS over authored Location.exits within the location graph.
    cur_loc = _safe_location(ir, cur_id)
    junction_choices = [
        str(ex.to) for ex in (getattr(cur_loc, "exits", ()) or ()) if getattr(ex, "to", None)
    ]

    if ir is not None and hasattr(ir, "location"):
        queue: deque[tuple[str, list[str]]] = deque([(cur_id, [cur_id])])
        visited = {cur_id}
        while queue:
            node_id, path = queue.popleft()
            node = _safe_location(ir, node_id)
            if node is None:
                continue
            for ex in getattr(node, "exits", ()) or ():
                nxt = str(ex.to)
                if nxt in visited:
                    continue
                new_path = path + [nxt]
                if nxt == destination_id:
                    next_id = new_path[1]
                    next_name = _location_name(ir, next_id)
                    hops = len(new_path) - 1
                    step_word = "step" if hops == 1 else "steps"
                    return {
                        "reachable": True,
                        "arrived": False,
                        "hops": hops,
                        "cost_halfdays": 0,
                        "distance_text": f"{hops} {step_word}",
                        "direction": f"Toward {next_name}",
                        "next_step_id": next_id,
                        "next_step_name": next_name,
                        "route_ids": new_path,
                        "junction_choices": junction_choices,
                    }
                visited.add(nxt)
                queue.append((nxt, new_path))

        # 2. Cross-site weighted shortest route over ir.travel.edges.
        target_loc = _safe_location(ir, destination_id)
        start_site = getattr(cur_loc, "site", None) if cur_loc is not None else None
        target_site = getattr(target_loc, "site", None) if target_loc is not None else None
        # Also allow direct site-ID targeting when destination_id is itself a site ID.
        site_ids = {str(getattr(s, "id", "")) for s in (getattr(ir, "sites", ()) or ())}
        if target_site is None and destination_id in site_ids:
            target_site = destination_id
        if start_site and target_site and str(start_site) != str(target_site):
            site_res = _shortest_site_route(ir, str(start_site), str(target_site))
            if site_res is not None:
                site_path, halfdays = site_res
                next_site_id = site_path[1]
                next_site_name = _site_name(ir, next_site_id)
                hops = len(site_path) - 1
                dist_txt = (
                    f"{halfdays} half-day(s) ({hops} leg(s))"
                    if halfdays > 0
                    else f"{hops} leg(s)"
                )
                return {
                    "reachable": True,
                    "arrived": False,
                    "hops": hops,
                    "cost_halfdays": halfdays,
                    "distance_text": dist_txt,
                    "direction": f"Overland toward {next_site_name}",
                    "next_step_id": next_site_id,
                    "next_step_name": next_site_name,
                    "route_ids": site_path,
                    "junction_choices": junction_choices,
                }

    return {
        "reachable": False,
        "arrived": False,
        "hops": None,
        "cost_halfdays": None,
        "distance_text": "no physical route",
        "direction": f"No direct physical route to {dest_name} from here.",
        "next_step_id": None,
        "next_step_name": None,
        "route_ids": [],
        "junction_choices": junction_choices,
    }


def _end_concentration_other_spells(session: Any, caster: Unit) -> None:
    if hasattr(session, "_w4_end_concentration"):
        session._w4_end_concentration(caster)
        return
    prev = getattr(caster, "concentrating_ability", None)
    if prev and prev != FIND_THE_PATH_ID:
        caster.concentrating_ability = None
        caster.concentration_rounds_left = 0
        caster.concentration_target_ids = []


def _clear_active_find_the_path(session: Any, caster: Unit | None = None, *, note: str | None = None) -> None:
    session.equipment_state.pop(FIND_THE_PATH_ACTIVE_KEY, None)
    session.equipment_state.pop(FIND_THE_PATH_PENDING_KEY, None)
    if caster is not None and getattr(caster, "concentrating_ability", None) == FIND_THE_PATH_ID:
        if hasattr(session, "_w4_end_concentration"):
            session._w4_end_concentration(caster)
        else:
            caster.concentrating_ability = None
            caster.concentration_rounds_left = 0
            caster.concentration_target_ids = []
    if note and hasattr(session, "_note_learned"):
        session._note_learned(note)


def cast_find_the_path(
    session: Any,
    caster: Unit,
    destination_id: str,
    *,
    destination_name: str = "",
    plane: str = "material",
    caster_plane: str = "material",
    moving: bool = False,
    unspecific: bool = False,
    familiar: bool | None = None,
    slot_level: int | None = None,
) -> dict[str, Any]:
    """Cast Find the Path during exploration (SRD 5.2 p. 131).

    Validates destination, non-consumed 100+ GP divination tools focus, and L6+ slot
    atomically before spending the slot or advancing the 1-minute (10-round) casting time.
    """
    if caster.dead or caster.hp <= 0 or not _unit_has_find_the_path(caster):
        raise ValueError("Caster cannot cast Find the Path right now.")
    if not has_divination_tools_focus(caster, session):
        raise ValueError(
            f"Find the Path requires non-consumed divination tools worth {FIND_THE_PATH_FOCUS_MIN_GP}+ GP."
        )

    ir = getattr(session, "ir", None)
    resolved_name = destination_name or _location_name(ir, destination_id)
    if familiar is None:
        familiar_ids = _familiar_location_ids(session)
        is_familiar = destination_id in familiar_ids
    else:
        is_familiar = bool(familiar)

    check = validate_find_the_path_destination(
        destination_id,
        destination_name=resolved_name,
        familiar=is_familiar,
        plane=plane,
        caster_plane=caster_plane,
        moving=moving,
        unspecific=unspecific,
    )
    if not check.valid:
        raise ValueError(check.message)

    if slot_level is not None:
        if int(slot_level) < 6 or get_spell_slots(caster, int(slot_level)) <= 0:
            raise ValueError(f"No level {slot_level} spell slot available for Find the Path.")
        spent_rank = int(slot_level)
        spend_l4_l6_slot(caster, spent_rank)
    else:
        if not has_l4_l6_slot(caster, 6):
            raise ValueError(f"{caster.name} has no level 6+ spell slot for Find the Path.")
        spent_rank = spend_l4_l6_slot(caster, 6)

    # Advance single backend clock by 1-minute (10-round) casting time via _elapse.
    if hasattr(session, "_elapse"):
        session._elapse(FIND_THE_PATH_CASTING_ROUNDS)
    else:
        session.elapsed_rounds = int(getattr(session, "elapsed_rounds", 0)) + FIND_THE_PATH_CASTING_ROUNDS
    now = int(getattr(session, "elapsed_rounds", 0))

    _end_concentration_other_spells(session, caster)
    caster.concentrating_ability = FIND_THE_PATH_ID
    caster.concentration_rounds_left = FIND_THE_PATH_DURATION_ROUNDS
    caster.concentration_target_ids = [caster.id]

    route = compute_direct_route(session, destination_id)
    active = {
        "caster_id": caster.id,
        "destination_id": destination_id,
        "destination_name": resolved_name,
        "destination_plane": plane,
        "caster_plane": caster_plane,
        "slot_level": spent_rank,
        "started_round": now,
        "expires_round": now + FIND_THE_PATH_DURATION_ROUNDS,
        "rounds_left": FIND_THE_PATH_DURATION_ROUNDS,
        "last_location_id": str(getattr(session, "location_id", "") or ""),
        "route": route,
    }
    session.equipment_state[FIND_THE_PATH_ACTIVE_KEY] = active
    session.equipment_state.pop(FIND_THE_PATH_PENDING_KEY, None)

    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} casts Find the Path to {resolved_name}: "
            f"{route['direction']} ({route['distance_text']})."
        )
    return active


def end_find_the_path_concentration(session: Any, caster: Unit | None = None) -> bool:
    """Drop Concentration on Find the Path and clear active route guidance."""
    active = session.equipment_state.get(FIND_THE_PATH_ACTIVE_KEY)
    if not isinstance(active, dict):
        return False
    _clear_active_find_the_path(
        session,
        caster,
        note="Find the Path ends as Concentration is lost.",
    )
    return True


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Find the Path exploration actions in the Utility Spells drawer (`verb='utility_spell'`)."""
    rows: list[WorldActionView] = []
    pending = session.equipment_state.get(FIND_THE_PATH_PENDING_KEY)
    active = session.equipment_state.get(FIND_THE_PATH_ACTIVE_KEY)

    if isinstance(pending, dict):
        cid = str(pending.get("caster_id", ""))
        caster = units.get(cid)
        if caster is not None and not caster.dead and caster.hp > 0:
            ir = getattr(session, "ir", None)
            familiar_ids = sorted(_familiar_location_ids(session))
            for loc_id in familiar_ids:
                label_name = _location_name(ir, loc_id)
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{FIND_THE_PATH_ID}:{caster.id}:dest:{loc_id}",
                        label=f"Find the Path -> {label_name}",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{FIND_THE_PATH_ID}:{caster.id}:cancel",
                    label="Cancel Find the Path",
                    verb="utility_spell",
                    enabled=True,
                )
            )
            return rows

    if isinstance(active, dict):
        cid = str(active.get("caster_id", ""))
        dest_name = str(active.get("destination_name", active.get("destination_id", "destination")))
        rows.append(
            WorldActionView(
                id=f"spell-w5:{FIND_THE_PATH_ID}:{cid}:end",
                label=f"End Find the Path ({dest_name})",
                verb="utility_spell",
                enabled=True,
            )
        )

    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _unit_has_find_the_path(unit):
            continue
        has_slot = has_l4_l6_slot(unit, 6)
        has_focus = has_divination_tools_focus(unit, session)
        enabled = has_slot and has_focus
        reason = None
        if not has_slot:
            reason = "Requires a level 6+ spell slot."
        elif not has_focus:
            reason = f"Requires divination tools worth {FIND_THE_PATH_FOCUS_MIN_GP}+ GP."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{FIND_THE_PATH_ID}:{unit.id}:open",
                label=f"Cast Find the Path ({unit.name}, 1 min, Conc)",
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
    """Handle `spell-w5:find_the_path:<caster_id>:<subaction>[:<arg>]` via WorldDoAction."""
    del target
    if spell_id != FIND_THE_PATH_ID:
        return False
    parts = action_id.split(":")
    # Format: spell-w5:find_the_path:<caster_id>:<subaction>[:<dest_id>]
    if len(parts) < 4:
        return False
    sub = parts[3]

    if sub == "cancel":
        session.equipment_state.pop(FIND_THE_PATH_PENDING_KEY, None)
        return True

    if sub == "end":
        cid = parts[2]
        unit = caster or units.get(cid)
        end_find_the_path_concentration(session, unit)
        return True

    if caster is None or caster.dead or caster.hp <= 0 or not _unit_has_find_the_path(caster):
        raise ValueError("Caster cannot cast Find the Path right now.")

    if sub == "acquire_focus":
        if hasattr(session, "_w5_gp_spend"):
            session._w5_gp_spend(FIND_THE_PATH_FOCUS_MIN_GP, "divination tools")
        else:
            need_sp = FIND_THE_PATH_FOCUS_MIN_GP * 10
            cur_sp = int(getattr(session, "currency", 0) or 0)
            if cur_sp < need_sp:
                raise ValueError(f"Requires {FIND_THE_PATH_FOCUS_MIN_GP} GP for divination tools.")
            session.currency = cur_sp - need_sp
        if isinstance(getattr(session, "inventory", None), dict):
            session.inventory["divination_tools_100gp"] = int(session.inventory.get("divination_tools_100gp", 0) or 0) + 1
        else:
            session.equipment_state["divination_tools_gp"] = FIND_THE_PATH_FOCUS_MIN_GP
        if hasattr(session, "_note_learned"):
            session._note_learned(f"{caster.name} acquires divination tools ({FIND_THE_PATH_FOCUS_MIN_GP} GP).")
        return True

    if sub == "open":
        if not has_l4_l6_slot(caster, 6):
            raise ValueError(f"{caster.name} has no level 6+ spell slot for Find the Path.")
        if not has_divination_tools_focus(caster, session):
            raise ValueError(
                f"Find the Path requires non-consumed divination tools worth {FIND_THE_PATH_FOCUS_MIN_GP}+ GP."
            )
        session.equipment_state[FIND_THE_PATH_PENDING_KEY] = {"caster_id": caster.id}
        return True

    if sub == "dest":
        dest_id = ":".join(parts[4:]) if len(parts) >= 5 else ""
        cast_find_the_path(session, caster, dest_id)
        return True

    return False


def tick_effects(session: Any, rounds: int) -> None:
    """Sync Find the Path Concentration, 1-day expiry, plane check, and travel-triggered route updates."""
    active = session.equipment_state.get(FIND_THE_PATH_ACTIVE_KEY)
    if not isinstance(active, dict):
        return

    units_fn = getattr(session, "_resource_units", None)
    units = units_fn() if callable(units_fn) else {}
    caster = units.get(str(active.get("caster_id", "")))
    if caster is not None:
        if caster.dead or caster.hp <= 0 or getattr(caster, "concentrating_ability", None) != FIND_THE_PATH_ID:
            _clear_active_find_the_path(
                session,
                caster,
                note="Find the Path ends (Concentration lost).",
            )
            return

    now = int(getattr(session, "elapsed_rounds", 0)) + max(0, int(rounds))
    expires_round = int(active.get("expires_round", 0))
    if now >= expires_round:
        _clear_active_find_the_path(
            session,
            caster,
            note="Find the Path fades after 1 day.",
        )
        return
    active["rounds_left"] = max(0, expires_round - now)

    caster_plane = str(session.equipment_state.get("current_plane", active.get("caster_plane", "material")))
    dest_plane = str(active.get("destination_plane", "material"))
    if caster_plane.lower() != dest_plane.lower():
        _clear_active_find_the_path(
            session,
            caster,
            note="Find the Path guidance vanishes on another plane of existence.",
        )
        return

    cur_loc = str(getattr(session, "location_id", "") or "")
    if cur_loc and cur_loc != str(active.get("last_location_id", "")):
        dest_id = str(active.get("destination_id", ""))
        dest_name = str(active.get("destination_name", dest_id))
        route = compute_direct_route(session, dest_id)
        active["last_location_id"] = cur_loc
        active["route"] = route
        if hasattr(session, "_note_learned"):
            session._note_learned(
                f"Find the Path ({dest_name}): {route['direction']} ({route['distance_text']})."
            )
