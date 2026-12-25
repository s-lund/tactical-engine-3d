"""Exploration runtime consumer for Level 5 Teleportation Circle (`teleportation_circle`, TKT-96).

Canonical rules sources (`rules/SRD_CC_v5.2.pdf`; attribution in repo-root NOTICE):
- Spell Descriptions -> Teleportation Circle, `rules/SRD_CC_v5.2.pdf`, pp. 168-169
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105
- User-approved adaptation contracts A1 + A4 (`docs/c5-l4-l6-spell-adaptations.md`)
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.teleportation_circle import (
    RARE_INKS_ITEM_IDS,
    SPELL_ID,
    SPELL_LIST_ENTRY,
    SPELL_SPEC,
    TELEPORTATION_CIRCLE_APERTURE_ROUNDS,
    TELEPORTATION_CIRCLE_CAST_ROUNDS,
    TELEPORTATION_CIRCLE_COST_GP,
    TELEPORTATION_CIRCLE_PERMANENCE_DAYS,
    TELEPORTATION_CIRCLE_STUDY_ROUNDS,
    PermanentCircleDef,
    PermanenceProgress,
    advance_daily_permanence,
    authored_circles_for_ir,
    day_index_from_rounds,
    deterministic_sigil_sequence,
    initial_known_sigils_for_circles,
    install_abilities,
    resolve_party_arrival_spaces,
    validate_circle_destination,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession

STATE_KEY = "teleportation_circles"
UNIT_SIGILS_KEY = "teleportation_circle_sigils"


def _unit_has_teleportation_circle(unit: Unit) -> bool:
    if SPELL_ID in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    return sel is not None and SPELL_ID in (sel.prepared or ())


def _caster_eligible(session: WorldSession, caster: Unit) -> tuple[bool, str | None]:
    if caster.dead or caster.hp <= 0:
        return False, f"{caster.name} cannot cast spells while incapacitated."
    if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
        return False, f"{caster.name} cannot cast spells right now."
    return True, None


def _slot_status(session: WorldSession, caster: Unit) -> tuple[bool, str | None, str]:
    if hasattr(session, "_w5_slot_status"):
        return session._w5_slot_status(caster, 5)
    ranks = available_l4_l6_ranks(caster, 5)
    if ranks:
        return True, None, f"L{ranks[0]} slot"
    return False, "No level 5+ spell slots remaining.", "L5+ slot"


def _inks_afford(session: WorldSession) -> tuple[bool, str | None, str]:
    for item_id in RARE_INKS_ITEM_IDS:
        if int(session.inventory.get(item_id, 0)) > 0:
            return True, None, "rare inks (carried)"
    for slot in session.party_slots:
        if slot.record is None:
            continue
        for stack in slot.record.carried:
            if stack.id in RARE_INKS_ITEM_IDS and stack.qty > 0:
                return True, None, "rare inks (carried)"
    if hasattr(session, "_w5_gp_afford"):
        return session._w5_gp_afford(TELEPORTATION_CIRCLE_COST_GP, "rare inks")
    if hasattr(session, "_w4_gp_afford"):
        return session._w4_gp_afford(TELEPORTATION_CIRCLE_COST_GP, "rare inks")
    if session.currency >= TELEPORTATION_CIRCLE_COST_GP:
        return True, None, f"{TELEPORTATION_CIRCLE_COST_GP} gp"
    return (
        False,
        f"Requires rare inks worth {TELEPORTATION_CIRCLE_COST_GP} gp (consumed by the spell).",
        f"{TELEPORTATION_CIRCLE_COST_GP} gp",
    )


def _inks_spend(session: WorldSession) -> str:
    for item_id in RARE_INKS_ITEM_IDS:
        qty = int(session.inventory.get(item_id, 0))
        if qty > 0:
            if qty == 1:
                session.inventory.pop(item_id, None)
            else:
                session.inventory[item_id] = qty - 1
            return "rare inks (50 gp component consumed)"
    for slot in session.party_slots:
        if slot.record is None:
            continue
        for stack in slot.record.carried:
            if stack.id in RARE_INKS_ITEM_IDS and stack.qty > 0:
                stack.qty -= 1
                slot.record.carried = [s for s in slot.record.carried if s.qty > 0]
                return "rare inks (50 gp component consumed)"
    if hasattr(session, "_w5_gp_spend"):
        return session._w5_gp_spend(TELEPORTATION_CIRCLE_COST_GP, "rare inks")
    if hasattr(session, "_w4_gp_spend"):
        return session._w4_gp_spend(TELEPORTATION_CIRCLE_COST_GP, "rare inks")
    ok, reason, lbl = _inks_afford(session)
    if not ok:
        raise ValueError(reason or "Not enough funds for rare inks.")
    session.currency -= TELEPORTATION_CIRCLE_COST_GP
    return lbl


def _ward_teleportation_block_reason(session: WorldSession, location_id: str) -> str | None:
    """Respect Private Sanctum (`block_teleportation`) and Hallow (`extradimensional_interference`)."""
    sanctums = session.equipment_state.get("private_sanctums")
    if isinstance(sanctums, dict):
        row = sanctums.get(location_id)
        if isinstance(row, dict) and "block_teleportation" in (row.get("protections") or ()):
            return f"Teleportation is blocked at {location_id} by Private Sanctum."
    elif isinstance(sanctums, list):
        for row in sanctums:
            if isinstance(row, dict) and row.get("location_id") == location_id:
                if "block_teleportation" in (row.get("protections") or ()):
                    return f"Teleportation is blocked at {location_id} by Private Sanctum."
    hallows = session.equipment_state.get("hallow_wards")
    if isinstance(hallows, dict):
        row = hallows.get(location_id)
        if isinstance(row, dict) and row.get("extra_effect") == "extradimensional_interference":
            return f"Teleportation is blocked at {location_id} by Hallow (Extradimensional Interference)."
    return None


def ensure_circle_state(session: WorldSession, units: dict[str, Unit] | None = None) -> dict[str, Any]:
    """Initialize and return the reload-safe `equipment_state['teleportation_circles']` dict."""
    raw = session.equipment_state.get(STATE_KEY)
    if not isinstance(raw, dict):
        raw = {}
        session.equipment_state[STATE_KEY] = raw

    circles_map = raw.setdefault("permanent_circles", {})
    authored = authored_circles_for_ir(session.ir)
    for cdef in authored:
        circles_map.setdefault(cdef.circle_id, cdef.to_dict())

    raw.setdefault("known_sigils", {})
    raw.setdefault("permanence_progress", {})
    raw.setdefault("active_aperture", None)
    raw.setdefault("pending_cast", None)
    raw.setdefault("current_plane", "material")
    raw.setdefault("last_arrival", None)
    raw.setdefault("destination_occupancy", {})

    if units is None:
        units = session._resource_units()
    all_circles = [PermanentCircleDef.from_dict(v) for v in circles_map.values() if isinstance(v, dict)]
    initial_sigils = initial_known_sigils_for_circles(all_circles)

    known_map: dict[str, list[str]] = raw["known_sigils"]
    for unit in units.values():
        if not _unit_has_teleportation_circle(unit):
            continue
        existing = list(known_map.get(unit.id) or ())
        from_unit = unit.spell_modifiers.get(UNIT_SIGILS_KEY)
        if isinstance(from_unit, dict):
            for sig in (from_unit.get("sigils") or ()):
                if isinstance(sig, str) and sig not in existing:
                    existing.append(sig)
        if not existing:
            for sig in initial_sigils:
                if sig not in existing:
                    existing.append(sig)
        known_map[unit.id] = existing
        unit.spell_modifiers[UNIT_SIGILS_KEY] = {"sigils": list(existing)}

    return raw


def get_registered_circles(session: WorldSession) -> dict[str, PermanentCircleDef]:
    """Return all permanent teleportation circles (authored + 365-day player-created)."""
    state = ensure_circle_state(session)
    out: dict[str, PermanentCircleDef] = {}
    for cid, payload in (state.get("permanent_circles") or {}).items():
        if isinstance(payload, dict):
            out[str(cid)] = PermanentCircleDef.from_dict(payload)
    return out


def register_permanent_circle(session: WorldSession, circle: PermanentCircleDef) -> None:
    """Register or update an authored/custom permanent circle in `session.equipment_state`."""
    state = ensure_circle_state(session)
    state["permanent_circles"][circle.circle_id] = circle.to_dict()


def get_known_sigils(session: WorldSession, caster: Unit) -> list[str]:
    """Return ordered sigil sequences known by `caster`."""
    state = ensure_circle_state(session, {caster.id: caster})
    return list(state["known_sigils"].get(caster.id) or ())


def grant_sigil_sequence(session: WorldSession, caster: Unit, sigil_sequence: str) -> bool:
    """Directly add a sigil sequence to `caster`'s memory. Returns True if newly learned."""
    state = ensure_circle_state(session, {caster.id: caster})
    known: list[str] = list(state["known_sigils"].get(caster.id) or ())
    added = False
    if sigil_sequence not in known:
        known.append(sigil_sequence)
        added = True
    state["known_sigils"][caster.id] = known
    caster.spell_modifiers[UNIT_SIGILS_KEY] = {"sigils": list(known)}
    return added


def get_current_plane(session: WorldSession) -> str:
    state = ensure_circle_state(session)
    return str(state.get("current_plane") or "material")


def set_current_plane(session: WorldSession, plane: str) -> None:
    state = ensure_circle_state(session)
    state["current_plane"] = str(plane)


def get_active_aperture(session: WorldSession) -> dict[str, Any] | None:
    """Return the currently open 1-round portal aperture, or None if absent/expired."""
    state = ensure_circle_state(session)
    aperture = state.get("active_aperture")
    if not isinstance(aperture, dict):
        return None
    if int(session.elapsed_rounds) >= int(aperture.get("expires_round", 0)):
        state["active_aperture"] = None
        return None
    return aperture


def get_permanence_progress(
    session: WorldSession,
    caster_id: str,
    location_id: str,
) -> PermanenceProgress | None:
    state = ensure_circle_state(session)
    raw = (state.get("permanence_progress") or {}).get(f"{caster_id}@{location_id}")
    if not isinstance(raw, dict):
        return None
    return PermanenceProgress.from_dict(raw)


def disrupt_permanence_progress(
    session: WorldSession,
    *,
    caster_id: str,
    location_id: str,
) -> PermanenceProgress | None:
    """Disrupt an unfinished (< 365-day) daily permanence sequence at `location_id`."""
    state = ensure_circle_state(session)
    key = f"{caster_id}@{location_id}"
    raw = (state.get("permanence_progress") or {}).get(key)
    if not isinstance(raw, dict):
        return None
    prog = PermanenceProgress.from_dict(raw)
    if prog.permanent_circle_id is not None:
        return prog
    broken = prog.broken_at_streak if prog.disrupted else prog.streak_days
    disrupted = PermanenceProgress(
        caster_id=prog.caster_id,
        location_id=prog.location_id,
        plane=prog.plane,
        streak_days=0,
        last_cast_day=prog.last_cast_day,
        disrupted=True,
        broken_at_streak=broken,
        permanent_circle_id=None,
    )
    state["permanence_progress"][key] = disrupted.to_dict()
    return disrupted


def study_circle_sigil(
    session: WorldSession,
    caster: Unit,
    circle_id: str,
) -> PermanentCircleDef:
    """SRD 5.2 p. 169: study a permanent circle at the current location for 1 minute to learn its sigils."""
    if session.mode != "explore" or session.dialogue_node:
        raise ValueError("Teleportation Circle sigils can only be studied during quiet exploration.")
    if not _unit_has_teleportation_circle(caster):
        raise ValueError(f"{caster.name} does not know Teleportation Circle.")
    ok_c, r_c = _caster_eligible(session, caster)
    if not ok_c:
        raise ValueError(r_c or f"{caster.name} cannot study sigils right now.")

    circles = get_registered_circles(session)
    circle = circles.get(circle_id)
    if circle is None:
        raise ValueError(f"Unknown permanent teleportation circle: {circle_id!r}.")
    if circle.location_id != session.location_id:
        raise ValueError(f"{circle.name} is not at the party's current location.")
    if circle.plane != get_current_plane(session):
        raise ValueError(f"{circle.name} is not on the current plane of existence.")
    known = get_known_sigils(session, caster)
    if circle.sigil_sequence in known:
        raise ValueError(f"{caster.name} already committed {circle.name}'s sigil sequence to memory.")

    if hasattr(session, "_elapse"):
        session._elapse(TELEPORTATION_CIRCLE_STUDY_ROUNDS)
    else:
        session.elapsed_rounds += TELEPORTATION_CIRCLE_STUDY_ROUNDS
    grant_sigil_sequence(session, caster, circle.sigil_sequence)
    session._note_learned(
        f"{caster.name} studies {circle.name} for 1 minute and commits sigil sequence "
        f"[{circle.sigil_sequence}] to memory."
    )
    return circle


def cast_teleportation_circle(
    session: WorldSession,
    caster: Unit,
    destination_circle_id: str,
) -> dict[str, Any]:
    """Validate and cast Teleportation Circle (1 min, L5+ slot, 50 GP rare inks consumed).

    Opens a 1-round portal aperture at `session.location_id` linked to `destination_circle_id`
    and updates daily casting progress toward 365-day permanence at `session.location_id`.
    """
    if session.mode != "explore" or session.dialogue_node:
        raise ValueError("Teleportation Circle can only be cast during quiet exploration.")
    if not _unit_has_teleportation_circle(caster):
        raise ValueError(f"{caster.name} does not have Teleportation Circle prepared.")
    ok_c, r_c = _caster_eligible(session, caster)
    if not ok_c:
        raise ValueError(r_c or f"{caster.name} cannot cast Teleportation Circle right now.")

    circles = get_registered_circles(session)
    dest_circle = circles.get(destination_circle_id)
    known = get_known_sigils(session, caster)
    plane = get_current_plane(session)
    valid_locs = {loc.id for loc in getattr(session.ir, "locations", ())}
    dest_err = validate_circle_destination(
        dest_circle,
        known_sigils=known,
        caster_plane=plane,
        origin_location_id=session.location_id,
        valid_location_ids=valid_locs,
    )
    if dest_err is not None:
        raise ValueError(dest_err)
    assert dest_circle is not None

    origin_ward = _ward_teleportation_block_reason(session, session.location_id)
    if origin_ward is not None:
        raise ValueError(origin_ward)
    dest_ward = _ward_teleportation_block_reason(session, dest_circle.location_id)
    if dest_ward is not None:
        raise ValueError(dest_ward)

    ok_slot, r_slot, _ = _slot_status(session, caster)
    if not ok_slot:
        raise ValueError(r_slot or "No level 5+ spell slots remaining for Teleportation Circle.")
    ok_inks, r_inks, _ = _inks_afford(session)
    if not ok_inks:
        raise ValueError(
            r_inks or f"Requires rare inks worth {TELEPORTATION_CIRCLE_COST_GP} gp (consumed by the spell)."
        )

    # All preconditions passed -> spend inks + slot, advance 1 minute, then open 1-round aperture.
    state = ensure_circle_state(session)
    state["pending_cast"] = None
    inks_note = _inks_spend(session)
    spent_rank = spend_l4_l6_slot(caster, 5)
    cast_day = day_index_from_rounds(session.elapsed_rounds)

    if hasattr(session, "_elapse"):
        session._elapse(TELEPORTATION_CIRCLE_CAST_ROUNDS)
    else:
        session.elapsed_rounds += TELEPORTATION_CIRCLE_CAST_ROUNDS

    # Update daily permanence progress at origin location using the day the ritual began.
    state = ensure_circle_state(session)
    origin_loc_id = session.location_id
    prog_key = f"{caster.id}@{origin_loc_id}"
    prior_raw = (state.get("permanence_progress") or {}).get(prog_key)
    prior_prog = PermanenceProgress.from_dict(prior_raw) if isinstance(prior_raw, dict) else None
    updated_prog, event_kind = advance_daily_permanence(
        prior_prog,
        caster_id=caster.id,
        location_id=origin_loc_id,
        plane=plane,
        current_day=cast_day,
    )

    created_circle: PermanentCircleDef | None = None
    if event_kind == "completed":
        adv_id = str(getattr(getattr(session.ir, "adventure", None), "id", "") or "custom")
        origin_loc = session.ir.location(origin_loc_id)
        perm_id = f"circle.permanent.{adv_id}.{origin_loc_id}"
        sigil = deterministic_sigil_sequence(adv_id, origin_loc_id, caster.id)
        created_circle = PermanentCircleDef(
            circle_id=perm_id,
            sigil_sequence=sigil,
            name=f"{origin_loc.name} Permanent Circle",
            location_id=origin_loc_id,
            adventure_id=adv_id,
            plane=plane,
            anchor_cell=(4, 4),
            initial_known=False,
            player_created=True,
            creator_id=caster.id,
        )
        updated_prog.permanent_circle_id = perm_id
        state["permanent_circles"][perm_id] = created_circle.to_dict()
        grant_sigil_sequence(session, caster, sigil)

    state["permanence_progress"][prog_key] = updated_prog.to_dict()

    opened_round = int(session.elapsed_rounds)
    aperture = {
        "caster_id": caster.id,
        "origin_location_id": origin_loc_id,
        "destination_circle_id": dest_circle.circle_id,
        "destination_location_id": dest_circle.location_id,
        "destination_name": dest_circle.name,
        "sigil_sequence": dest_circle.sigil_sequence,
        "plane": plane,
        "opened_round": opened_round,
        "expires_round": opened_round + TELEPORTATION_CIRCLE_APERTURE_ROUNDS,
        "slot_level": spent_rank,
        "cost_label": inks_note,
        "permanence_event": event_kind,
        "permanence_streak": updated_prog.streak_days,
    }
    state["active_aperture"] = aperture

    perm_note = f" (permanence day {updated_prog.streak_days}/{TELEPORTATION_CIRCLE_PERMANENCE_DAYS})"
    if created_circle is not None:
        perm_note = (
            f" — 365 daily castings complete! Inscribed permanent circle {created_circle.name} "
            f"[{created_circle.sigil_sequence}]"
        )
    elif event_kind == "restarted_after_disruption":
        perm_note = f" (prior unfinished streak disrupted; restarted day 1/{TELEPORTATION_CIRCLE_PERMANENCE_DAYS})"

    session._note_learned(
        f"{caster.name} inscribes Teleportation Circle (L{spent_rank}, 1 min, {inks_note}) linking to "
        f"{dest_circle.name} [{dest_circle.sigil_sequence}]: a shimmering portal opens for 1 round{perm_note}."
    )
    return aperture


def set_destination_occupancy(
    session: WorldSession,
    circle_id: str,
    *,
    occupied: Iterable[tuple[int, int]] = (),
    blocked: Iterable[tuple[int, int]] = (),
    bounds: tuple[int, int] | None = None,
) -> None:
    """Configure occupied/blocked squares around a destination circle for arrival-space testing & runtime."""
    state = ensure_circle_state(session)
    occ_map = state.setdefault("destination_occupancy", {})
    occ_map[circle_id] = {
        "occupied": [[int(x), int(y)] for x, y in occupied],
        "blocked": [[int(x), int(y)] for x, y in blocked],
        "bounds": [int(bounds[0]), int(bounds[1])] if bounds is not None else None,
    }


def traverse_teleportation_circle(session: WorldSession) -> dict[str, Any]:
    """Step through the active 1-round portal aperture, moving the party atomically to destination."""
    if session.mode != "explore" or session.dialogue_node:
        raise ValueError("Cannot traverse a Teleportation Circle during dialogue or combat.")
    aperture = get_active_aperture(session)
    if aperture is None:
        raise ValueError("No active Teleportation Circle portal is open (or its 1-round aperture expired).")
    if session.location_id != aperture.get("origin_location_id"):
        raise ValueError("The open Teleportation Circle portal is not at the party's current location.")
    if hasattr(session, "_overloaded") and session._overloaded():
        raise ValueError("The party is over carrying capacity. Leave or transfer equipment first.")
    if hasattr(session, "_has_trapped_hero") and session._has_trapped_hero():
        raise ValueError("Free the trapped party member before stepping through the portal.")

    dest_circle_id = str(aperture["destination_circle_id"])
    dest_loc_id = str(aperture["destination_location_id"])
    dest_ward = _ward_teleportation_block_reason(session, dest_loc_id)
    if dest_ward is not None:
        raise ValueError(dest_ward)

    circles = get_registered_circles(session)
    dest_circle = circles.get(dest_circle_id)
    anchor = dest_circle.anchor_cell if dest_circle is not None else (4, 4)

    state = ensure_circle_state(session)
    occ_cfg = (state.get("destination_occupancy") or {}).get(dest_circle_id) or {}
    occupied = {(int(c[0]), int(c[1])) for c in (occ_cfg.get("occupied") or ())}
    blocked = {(int(c[0]), int(c[1])) for c in (occ_cfg.get("blocked") or ())}
    raw_bounds = occ_cfg.get("bounds")
    bounds = (int(raw_bounds[0]), int(raw_bounds[1])) if isinstance(raw_bounds, list) and len(raw_bounds) == 2 else None

    member_ids = [slot.id for slot in session.party_slots] + sorted(getattr(session, "escort", set()) or ())
    placements = resolve_party_arrival_spaces(
        anchor,
        member_ids,
        occupied=occupied,
        blocked=blocked,
        bounds=bounds,
    )

    prev_location = session.location_id
    session.dialogue_node = None
    session.dialogue_actor = None
    if hasattr(session, "_utility_prompt"):
        session._utility_prompt = None
    if dest_loc_id != prev_location:
        if hasattr(session, "_w4_clear_rope_trick"):
            session._w4_clear_rope_trick()
        if hasattr(session, "_w5_on_location_change"):
            session._w5_on_location_change(dest_loc_id)

    # Close the 1-round portal at origin as the expedition steps through into the destination.
    state["active_aperture"] = None
    state["pending_cast"] = None
    session.location_id = dest_loc_id
    session.visited_locations.add(dest_loc_id)
    if hasattr(session, "_perceive_caches"):
        session._perceive_caches()

    arrival = {
        "origin_location_id": prev_location,
        "destination_circle_id": dest_circle_id,
        "destination_location_id": dest_loc_id,
        "anchor_cell": [int(anchor[0]), int(anchor[1])],
        "arrived_member_ids": list(member_ids),
        "arrival_spaces": {mid: [int(pos[0]), int(pos[1])] for mid, pos in placements.items()},
        "round": int(session.elapsed_rounds),
    }
    state["last_arrival"] = arrival

    here = session._location()
    if hasattr(session, "_maybe_start_encounter"):
        session._maybe_start_encounter()
    if session.mode != "combat":
        if hasattr(session, "_note_entered"):
            session._note_entered(here.name)
        session._note_learned(
            f"The party steps through the Teleportation Circle and arrives at {here.name}."
        )
        if hasattr(session, "_w4_trigger_magic_mouths_on_entry"):
            session._w4_trigger_magic_mouths_on_entry(dest_loc_id)
        if hasattr(session, "_reaction_on_enter_location"):
            session._reaction_on_enter_location(prev_location, dest_loc_id)
    return arrival


def utility_actions(
    session: WorldSession,
    units: dict[str, Unit] | None = None,
) -> list[WorldActionView]:
    """Build explore-mode `WorldActionView` rows (`verb='utility_spell'`) for Teleportation Circle."""
    if session.mode != "explore" or session.dialogue_node:
        return []
    if units is None:
        units = session._resource_units()
    state = ensure_circle_state(session, units)
    circles = get_registered_circles(session)
    plane = get_current_plane(session)
    valid_locs = {loc.id for loc in getattr(session.ir, "locations", ())}
    rows: list[WorldActionView] = []

    # 1. Open 1-round portal aperture at the current location -> offer immediate traversal!
    aperture = get_active_aperture(session)
    if aperture is not None and aperture.get("origin_location_id") == session.location_id:
        caster_id = str(aperture["caster_id"])
        traverse_reason: str | None = None
        if hasattr(session, "_overloaded") and session._overloaded():
            traverse_reason = "The party is over carrying capacity. Leave or transfer equipment first."
        elif hasattr(session, "_has_trapped_hero") and session._has_trapped_hero():
            traverse_reason = "Free the trapped party member before stepping through the portal."
        else:
            traverse_reason = _ward_teleportation_block_reason(
                session, str(aperture["destination_location_id"])
            )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{caster_id}:traverse",
                label=f"Step through Teleportation Circle to {aperture['destination_name']} (1-round portal)",
                verb="utility_spell",
                enabled=traverse_reason is None,
                reason=traverse_reason,
            )
        )

    # 2. Destination selection submenu before spending resources (Cancel spends nothing).
    pending = state.get("pending_cast")
    if isinstance(pending, dict):
        p_caster_id = str(pending.get("caster_id") or "")
        p_caster = units.get(p_caster_id)
        if p_caster is not None and _unit_has_teleportation_circle(p_caster):
            ok_c, r_c = _caster_eligible(session, p_caster)
            ok_s, r_s, slot_lbl = _slot_status(session, p_caster)
            ok_i, r_i, inks_lbl = _inks_afford(session)
            origin_ward = _ward_teleportation_block_reason(session, session.location_id)
            known = set(get_known_sigils(session, p_caster))
            for circle in circles.values():
                if circle.sigil_sequence not in known:
                    continue
                dest_err = validate_circle_destination(
                    circle,
                    known_sigils=known,
                    caster_plane=plane,
                    origin_location_id=session.location_id,
                    valid_location_ids=valid_locs,
                )
                dest_ward = _ward_teleportation_block_reason(session, circle.location_id)
                reason = (
                    (None if ok_c else r_c)
                    or dest_err
                    or origin_ward
                    or dest_ward
                    or (None if ok_s else r_s)
                    or (None if ok_i else r_i)
                )
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{p_caster.id}:link:{circle.circle_id}",
                        label=(
                            f"Teleportation Circle -> {circle.name} [{circle.sigil_sequence}] "
                            f"(1 min, {slot_lbl}, {inks_lbl})"
                        ),
                        verb="utility_spell",
                        enabled=reason is None,
                        reason=reason,
                    )
                )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{p_caster.id}:cancel",
                    label="Cancel Teleportation Circle",
                    verb="utility_spell",
                    enabled=True,
                )
            )
            return rows
        state["pending_cast"] = None

    # 3. Idle exploration rows per caster: open destination menu + study unlearned local circle.
    for slot in session.party_slots:
        caster = units.get(slot.id)
        if caster is None or not _unit_has_teleportation_circle(caster):
            continue
        ok_c, r_c = _caster_eligible(session, caster)
        ok_s, r_s, slot_lbl = _slot_status(session, caster)
        ok_i, r_i, inks_lbl = _inks_afford(session)
        origin_ward = _ward_teleportation_block_reason(session, session.location_id)
        known = set(get_known_sigils(session, caster))
        legal_dests = [
            c
            for c in circles.values()
            if validate_circle_destination(
                c,
                known_sigils=known,
                caster_plane=plane,
                origin_location_id=session.location_id,
                valid_location_ids=valid_locs,
            )
            is None
        ]
        no_dest_reason = (
            None
            if legal_dests
            else "No known permanent teleportation circle destination on this plane."
        )
        open_reason = (
            (None if ok_c else r_c)
            or origin_ward
            or no_dest_reason
            or (None if ok_s else r_s)
            or (None if ok_i else r_i)
        )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{caster.id}:open",
                label=f"Cast Teleportation Circle ({caster.name}, 1 min, {slot_lbl}, {inks_lbl})",
                verb="utility_spell",
                enabled=open_reason is None,
                reason=open_reason,
            )
        )

        # Offer 1-minute sigil study when an unlearned permanent circle sits at the current location.
        for circle in circles.values():
            if (
                circle.location_id == session.location_id
                and circle.plane == plane
                and circle.sigil_sequence not in known
            ):
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{caster.id}:study:{circle.circle_id}",
                        label=f"Study Teleportation Circle Sigils: {circle.name} ({caster.name}, 1 min)",
                        verb="utility_spell",
                        enabled=ok_c,
                        reason=None if ok_c else r_c,
                    )
                )

    return rows


def handle_world_action(session: WorldSession, action_id: str) -> bool:
    """Resolve `spell-w5:teleportation_circle:<caster>:...` actions on `WorldSession`."""
    if not action_id.startswith(f"spell-w5:{SPELL_ID}:"):
        return False
    if session.mode != "explore" or session.dialogue_node:
        raise ValueError("Teleportation Circle can only be used during quiet exploration.")

    parts = action_id.split(":", 4)
    if len(parts) < 4:
        raise ValueError(f"Malformed Teleportation Circle action: {action_id!r}.")
    caster_id = parts[2]
    op = parts[3]
    arg = parts[4] if len(parts) == 5 else None

    units = session._resource_units()
    state = ensure_circle_state(session, units)

    if op == "cancel":
        pending = state.get("pending_cast")
        if not isinstance(pending, dict):
            raise ValueError("There is no pending Teleportation Circle cast to cancel.")
        state["pending_cast"] = None
        session._note_learned("Canceled Teleportation Circle without spending a spell slot or rare inks.")
        return True

    if op == "traverse":
        traverse_teleportation_circle(session)
        return True

    caster = units.get(caster_id)
    if caster is None or not _unit_has_teleportation_circle(caster):
        raise ValueError("Caster does not have Teleportation Circle prepared.")

    if op == "open":
        ok_c, r_c = _caster_eligible(session, caster)
        if not ok_c:
            raise ValueError(r_c or f"{caster.name} cannot cast Teleportation Circle right now.")
        origin_ward = _ward_teleportation_block_reason(session, session.location_id)
        if origin_ward is not None:
            raise ValueError(origin_ward)
        ok_s, r_s, _ = _slot_status(session, caster)
        if not ok_s:
            raise ValueError(r_s or "No level 5+ spell slots remaining for Teleportation Circle.")
        ok_i, r_i, _ = _inks_afford(session)
        if not ok_i:
            raise ValueError(
                r_i or f"Requires rare inks worth {TELEPORTATION_CIRCLE_COST_GP} gp (consumed by the spell)."
            )
        state["pending_cast"] = {"caster_id": caster.id}
        return True

    if op == "link":
        if not arg:
            raise ValueError("Missing Teleportation Circle destination circle ID.")
        cast_teleportation_circle(session, caster, arg)
        return True

    if op == "study":
        if not arg:
            raise ValueError("Missing Teleportation Circle ID to study.")
        study_circle_sigil(session, caster, arg)
        return True

    raise ValueError(f"Unsupported Teleportation Circle operation: {op!r}.")


def handle_action(
    session: WorldSession,
    action_id: str,
    *,
    spell_id: str = SPELL_ID,
    caster: Unit | None = None,
    target: Unit | None = None,
    units: dict[str, Unit] | None = None,
) -> bool:
    del caster, target, units
    if spell_id != SPELL_ID:
        return False
    return handle_world_action(session, action_id)


def tick_effects(session: WorldSession, rounds: int) -> None:
    """Expire the 1-round portal aperture and mark missed-day permanence streaks on world clock ticks."""
    if rounds <= 0:
        return
    raw = session.equipment_state.get(STATE_KEY)
    if not isinstance(raw, dict):
        return
    new_round = int(session.elapsed_rounds) + int(rounds)

    aperture = raw.get("active_aperture")
    if isinstance(aperture, dict) and new_round >= int(aperture.get("expires_round", 0)):
        raw["active_aperture"] = None
        session._note_learned("The shimmering Teleportation Circle portal closes.")

    new_day = day_index_from_rounds(new_round)
    prog_map = raw.get("permanence_progress")
    if isinstance(prog_map, dict):
        for key, entry in list(prog_map.items()):
            if not isinstance(entry, dict):
                continue
            prog = PermanenceProgress.from_dict(entry)
            if prog.permanent_circle_id is None and not prog.disrupted and new_day > prog.last_cast_day + 1:
                disrupted = PermanenceProgress(
                    caster_id=prog.caster_id,
                    location_id=prog.location_id,
                    plane=prog.plane,
                    streak_days=0,
                    last_cast_day=prog.last_cast_day,
                    disrupted=True,
                    broken_at_streak=prog.streak_days,
                    permanent_circle_id=None,
                )
                prog_map[key] = disrupted.to_dict()


def install_teleportation_circle_runtime() -> None:
    """Idempotently ensure `teleportation_circle` is in live catalogs before `spell_lists.json` batching."""
    from srd import abilities as srd_abilities
    from srd import c5_l4_l6_spells as c5_spells
    from srd import spell_access

    spell_access.SPELLS.setdefault(SPELL_ID, dict(SPELL_LIST_ENTRY))
    c5_spells.L4_L6_SPELL_LISTS.setdefault(SPELL_ID, dict(SPELL_LIST_ENTRY))
    c5_spells.L4_L6_SPELL_SPECS.setdefault(SPELL_ID, SPELL_SPEC)
    if SPELL_ID not in srd_abilities.ABILITIES:
        install_abilities(srd_abilities.ABILITIES, srd_abilities.AbilityDef)
