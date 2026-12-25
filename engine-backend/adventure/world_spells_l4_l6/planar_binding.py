"""World/exploration consumer for Planar Binding (SRD 5.2, pp. 152-153).

Rules baseline:
- Spell Descriptions -> Planar Binding, rules/SRD_CC_v5.2.pdf, pp. 152-153.
- Casting a Spell -> Longer Casting Times, rules/SRD_CC_v5.2.pdf, p. 105.
- Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A2 + A4).
See NOTICE for verbatim CC-BY-4.0 attribution.

All state persists in ``session.equipment_state`` so bindings, linked summoning
durations, and service state survive ``WorldSnapshot`` save/reload on the single
campaign world clock without duplication.
"""
from __future__ import annotations

import random
from typing import Any

from models import Unit, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import available_l4_l6_ranks
from srd.dice import Dice
from srd.saves import SaveResult, resolve_save
from srd.spells_l4_l6.planar_binding import (
    CASTING_TIME_ROUNDS,
    ELIGIBLE_CREATURE_TYPES,
    MATERIAL_COST_GP,
    RANGE_FEET,
    SERVICE_OPTIONS,
    SPELL_ID,
    BindingTarget,
    duration_days_for_slot,
    duration_rounds_for_slot,
    validate_continuous_range,
    validate_creature_type,
    validate_service_option,
)

_TARGETS_KEY = "planar_binding_targets"
_CASTING_KEY = "planar_binding_casting"
_BINDINGS_KEY = "planar_bindings"
_META_KEY = "planar_binding_meta"


def _has_spell(unit: Unit) -> bool:
    if SPELL_ID in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    return sel is not None and SPELL_ID in (sel.prepared or [])


def _session_location(session: Any) -> str:
    return str(getattr(session, "location_id", "") or getattr(session, "location", "") or "")


def _session_plane(session: Any) -> str:
    eq = getattr(session, "equipment_state", None)
    if isinstance(eq, dict) and eq.get("current_plane"):
        return str(eq["current_plane"])
    return "material"


def _eq(session: Any) -> dict[str, Any]:
    return session.equipment_state


def _targets_store(session: Any) -> dict[str, dict[str, Any]]:
    store = _eq(session).setdefault(_TARGETS_KEY, {})
    if not isinstance(store, dict):
        store = {}
        _eq(session)[_TARGETS_KEY] = store
    return store


def _bindings_store(session: Any) -> dict[str, dict[str, Any]]:
    store = _eq(session).setdefault(_BINDINGS_KEY, {})
    if not isinstance(store, dict):
        store = {}
        _eq(session)[_BINDINGS_KEY] = store
    return store


def _meta_store(session: Any) -> dict[str, Any]:
    store = _eq(session).setdefault(_META_KEY, {})
    if not isinstance(store, dict):
        store = {}
        _eq(session)[_META_KEY] = store
    return store


def _world_can_afford(session: Any, gp: int) -> tuple[bool, str | None]:
    if hasattr(session, "_w5_gp_afford"):
        ok, reason, _ = session._w5_gp_afford(gp, f"{gp:,} GP jewel")
        return ok, reason
    cur = int(getattr(session, "currency", 0))
    if cur >= gp:
        return True, None
    return False, f"Requires a jewel worth {gp:,}+ GP (consumed by the spell)."


def _world_spend_gp(session: Any, gp: int) -> None:
    if hasattr(session, "_w5_gp_spend"):
        session._w5_gp_spend(gp, f"{gp:,} GP jewel")
        return
    ok, reason = _world_can_afford(session, gp)
    if not ok:
        raise ValueError(reason or f"Requires {gp:,} GP.")
    session.currency = int(getattr(session, "currency", 0)) - gp


def _available_l5_plus_ranks(caster: Unit) -> list[int]:
    ranks = list(available_l4_l6_ranks(caster, 5))
    for lvl in (7, 8, 9):
        if int(getattr(caster, f"spell_slots_{lvl}", 0)) > 0 and lvl not in ranks:
            ranks.append(lvl)
    return sorted(ranks)


def _spend_slot_rank(caster: Unit, rank: int) -> None:
    attr = f"spell_slots_{rank}"
    cur = int(getattr(caster, attr, 0))
    if cur > 0:
        setattr(caster, attr, cur - 1)
        return
    if int(getattr(caster, "pact_slots", 0)) > 0 and int(getattr(caster, "pact_slot_level", 0)) >= rank:
        caster.pact_slots -= 1
        return
    raise ValueError(f"{caster.name} has no level {rank} spell slot available.")


def _resolve_slot_rank(caster: Unit, requested_slot: int | None) -> int:
    ranks = _available_l5_plus_ranks(caster)
    if requested_slot is not None:
        duration_days_for_slot(requested_slot)
        if requested_slot not in ranks:
            raise ValueError(
                f"{caster.name} has no level {requested_slot} spell slot available for Planar Binding."
            )
        return requested_slot
    if not ranks:
        raise ValueError(f"{caster.name} has no level 5+ spell slot available for Planar Binding.")
    return ranks[0]


def register_binding_target(session: Any, target: BindingTarget) -> dict[str, Any]:
    """Register an authored/summoned target at the current location for Planar Binding."""
    row: dict[str, Any] = {
        "target_id": target.target_id,
        "name": target.name,
        "creature_type": target.creature_type.strip().lower(),
        "charisma_score": int(target.charisma_score),
        "save_bonus": int(target.save_bonus),
        "distance_feet": float(target.distance_feet),
        "same_location": bool(target.same_location),
        "still_present": bool(target.still_present),
        "hostile": bool(target.hostile),
        "summoning_spell": target.summoning_spell,
        "summon_expires_round": (
            int(target.summon_expires_round) if target.summon_expires_round is not None else None
        ),
        "plane": str(target.plane),
        "location_id": _session_location(session),
    }
    _targets_store(session)[target.target_id] = row
    return row


def update_binding_target_position(
    session: Any,
    target_id: str,
    *,
    distance_feet: float | None = None,
    same_location: bool | None = None,
    still_present: bool | None = None,
) -> dict[str, Any]:
    """Update a registered target's position/presence (e.g. target leaves range early)."""
    row = _targets_store(session).get(target_id)
    if not isinstance(row, dict):
        raise ValueError(f"Unknown Planar Binding target: {target_id}")
    if distance_feet is not None:
        row["distance_feet"] = float(distance_feet)
    if same_location is not None:
        row["same_location"] = bool(same_location)
    if still_present is not None:
        row["still_present"] = bool(still_present)
    return row


def _infer_actor_creature_type(actor: Any) -> str | None:
    meta = getattr(actor, "metadata", None) or {}
    raw = str(
        getattr(actor, "creature_type", "")
        or meta.get("creature_type", "")
        or ""
    ).strip().lower()
    if raw in ELIGIBLE_CREATURE_TYPES:
        return raw
    kind = str(getattr(actor, "kind", "") or getattr(actor, "stat_block", "") or "").strip().lower()
    if "elemental" in kind:
        return "elemental"
    if "fey" in kind or "dryad" in kind or "sprite" in kind:
        return "fey"
    if "fiend" in kind or "imp" in kind or "devil" in kind or "demon" in kind:
        return "fiend"
    if "celestial" in kind or "deva" in kind or "steed" in kind:
        return "celestial"
    return None


def discover_runtime_binding_targets(
    session: Any,
    units: dict[str, Unit] | None = None,
) -> dict[str, dict[str, Any]]:
    """Discover eligible Celestial/Elemental/Fey/Fiend targets from live WorldSession state.

    Combines:
    1. Explicitly registered targets in `session.equipment_state['planar_binding_targets']`.
    2. Authored `session.ir.actors` present at `session.location_id`.
    3. Active Celestial/Fey/Fiend familiars, steeds, or extraplanar units in `units`.
    """
    out: dict[str, dict[str, Any]] = {}
    stored = _eq(session).get(_TARGETS_KEY)
    if isinstance(stored, dict):
        for tid, trow in stored.items():
            if isinstance(trow, dict):
                out[str(tid)] = trow

    loc_id = _session_location(session)
    ir = getattr(session, "ir", None)
    if ir is not None and hasattr(ir, "actors"):
        loc_contains: set[str] = set()
        try:
            loc_obj = ir.location(loc_id)
            loc_contains = set(getattr(loc_obj, "contains", None) or ())
        except Exception:
            loc_contains = set()
        for actor in getattr(ir, "actors", ()):
            aid = str(getattr(actor, "id", ""))
            if not aid or aid in out:
                continue
            actor_loc = str(getattr(actor, "location", "") or "")
            if actor_loc != loc_id and aid not in loc_contains:
                continue
            ctype = _infer_actor_creature_type(actor)
            if ctype is None:
                continue
            meta = getattr(actor, "metadata", None) or {}
            out[aid] = {
                "target_id": aid,
                "name": str(getattr(actor, "name", aid) or aid),
                "creature_type": ctype,
                "charisma_score": int(meta.get("charisma_score", 10)),
                "save_bonus": int(meta.get("save_bonus", 0)),
                "distance_feet": float(meta.get("distance_feet", 20.0)),
                "same_location": True,
                "still_present": True,
                "hostile": bool(meta.get("hostile", False)),
                "summoning_spell": meta.get("summoning_spell"),
                "summon_expires_round": meta.get("summon_expires_round"),
                "plane": str(meta.get("plane", "material")),
                "location_id": loc_id,
            }

    if units is None and hasattr(session, "_resource_units"):
        units = session._resource_units()
    for u in (units or {}).values():
        if u.dead or u.hp <= 0:
            continue
        # Active Find Familiar (Celestial/Fey/Fiend) — supports both WorldSession & district `familiar_state`.
        fam = u.spell_modifiers.get("find_familiar") or (
            u.familiar_state if isinstance(getattr(u, "familiar_state", None), dict) and u.familiar_state.get("active") and not u.familiar_state.get("dismissed") else None
        )
        if isinstance(fam, dict) and fam.get("active", True):
            ftype = str(fam.get("creature_type") or fam.get("spirit_type") or "fey").strip().lower()
            if ftype in ELIGIBLE_CREATURE_TYPES:
                fid = f"familiar_{u.id}"
                if fid not in out:
                    out[fid] = {
                        "target_id": fid,
                        "name": str(fam.get("name") or f"{u.name}'s Familiar"),
                        "creature_type": ftype,
                        "charisma_score": 8,
                        "save_bonus": 0,
                        "distance_feet": 10.0,
                        "same_location": True,
                        "still_present": True,
                        "hostile": False,
                        "summoning_spell": "find_familiar",
                        "summon_expires_round": None,
                        "plane": "material",
                        "location_id": loc_id,
                    }
        # Active Find Steed (Celestial/Fey/Fiend) — supports both WorldSession & district `steed_state`.
        steed = u.spell_modifiers.get("find_steed") or u.spell_modifiers.get("steed_state")
        if isinstance(steed, dict) and steed.get("active", True):
            stype = str(steed.get("creature_type") or steed.get("spirit_type") or steed.get("steed_type") or "celestial").strip().lower()
            if stype in ELIGIBLE_CREATURE_TYPES:
                sid = f"steed_{u.id}"
                if sid not in out:
                    out[sid] = {
                        "target_id": sid,
                        "name": str(steed.get("name") or f"{u.name}'s Otherworldly Steed"),
                        "creature_type": stype,
                        "charisma_score": 12,
                        "save_bonus": 0,
                        "distance_feet": 10.0,
                        "same_location": True,
                        "still_present": True,
                        "hostile": False,
                        "summoning_spell": "find_steed",
                        "summon_expires_round": None,
                        "plane": "material",
                        "location_id": loc_id,
                    }
        # Any unit directly typed as Celestial/Elemental/Fey/Fiend
        utype = str(getattr(u, "creature_type", "") or "").strip().lower()
        if utype in ELIGIBLE_CREATURE_TYPES and u.id not in out:
            out[u.id] = {
                "target_id": u.id,
                "name": u.name,
                "creature_type": utype,
                "charisma_score": int(getattr(u, "charisma", 10)),
                "save_bonus": 0,
                "distance_feet": 15.0,
                "same_location": True,
                "still_present": True,
                "hostile": u.controller == "ai",
                "summoning_spell": None,
                "summon_expires_round": None,
                "plane": "material",
                "location_id": loc_id,
            }
    return out


def _resolve_target_row(session: Any, target_id: str) -> dict[str, Any]:
    store = _targets_store(session)
    row = store.get(target_id)
    if isinstance(row, dict):
        return row
    discovered = discover_runtime_binding_targets(session)
    if target_id in discovered:
        store[target_id] = dict(discovered[target_id])
        return store[target_id]
    raise ValueError(f"Unknown Planar Binding target: {target_id}")


def begin_planar_binding(
    session: Any,
    caster: Unit,
    target_id: str,
    *,
    slot_level: int | None = None,
    service_id: str = "accompany",
) -> dict[str, Any]:
    """Start the 1-hour Planar Binding casting without spending slot/GP yet (SRD p. 105).

    Per Longer Casting Times (p. 105), if interrupted or the target leaves 60 ft range
    before the hour completes, the spell fails and no spell slot or jewel is expended.
    """
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Planar Binding right now.")
    row = _resolve_target_row(session, target_id)
    validate_creature_type(str(row.get("creature_type", "")))
    validate_service_option(service_id)
    validate_continuous_range(
        float(row.get("distance_feet", 0.0)),
        same_location=bool(row.get("same_location", True)),
        still_present=bool(row.get("still_present", True)),
    )
    chosen_slot = _resolve_slot_rank(caster, slot_level)
    ok_gp, reason_gp = _world_can_afford(session, MATERIAL_COST_GP)
    if not ok_gp:
        raise ValueError(reason_gp or f"Requires a {MATERIAL_COST_GP:,}+ GP jewel.")

    now = int(getattr(session, "elapsed_rounds", 0))
    pending: dict[str, Any] = {
        "caster_id": caster.id,
        "target_id": target_id,
        "slot_level": chosen_slot,
        "service_id": validate_service_option(service_id),
        "started_round": now,
        "location_id": _session_location(session),
    }
    _eq(session)[_CASTING_KEY] = pending
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} begins the 1-hour casting of Planar Binding on {row['name']} (L{chosen_slot} slot)."
        )
    return pending


def cancel_planar_binding(session: Any, caster: Unit) -> bool:
    """Cancel an in-progress 1-hour casting before completion (zero slot/GP spend)."""
    pending = _eq(session).get(_CASTING_KEY)
    if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
        raise ValueError("No in-progress Planar Binding casting to cancel.")
    _eq(session).pop(_CASTING_KEY, None)
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} cancels Planar Binding before completion (no spell slot or jewel expended)."
        )
    return True


def _advance_casting_hour(session: Any) -> None:
    if hasattr(session, "_elapse"):
        session._elapse(CASTING_TIME_ROUNDS)  # 600 rounds = 1 hour (SRD p. 152)
    else:
        session.elapsed_rounds = int(getattr(session, "elapsed_rounds", 0)) + CASTING_TIME_ROUNDS


def _complete_binding_resolution(
    session: Any,
    caster: Unit,
    row: dict[str, Any],
    *,
    slot_level: int,
    service_id: str,
    rng: Any | None = None,
) -> tuple[dict[str, Any] | None, SaveResult]:
    """Validate continuous range at completion, spend slot+1,000 GP, roll CHA save, and bind on fail."""
    # Continuous range check across the full 1-hour casting (SRD p. 153).
    # If target left early, spell fails cleanly with ZERO slot/GP spend (SRD p. 105).
    validate_continuous_range(
        float(row.get("distance_feet", 0.0)),
        same_location=bool(row.get("same_location", True)),
        still_present=bool(row.get("still_present", True)),
    )
    validate_creature_type(str(row.get("creature_type", "")))
    normalized_service = validate_service_option(service_id)
    chosen_slot = _resolve_slot_rank(caster, slot_level)
    ok_gp, reason_gp = _world_can_afford(session, MATERIAL_COST_GP)
    if not ok_gp:
        raise ValueError(reason_gp or f"Requires a {MATERIAL_COST_GP:,}+ GP jewel.")

    # Atomic spend on completion of the 1-hour casting.
    _advance_casting_hour(session)
    _spend_slot_rank(caster, chosen_slot)
    _world_spend_gp(session, MATERIAL_COST_GP)

    dc = unit_spell_save_dc(caster, SPELL_ID)
    dice = Dice(rng if rng is not None else getattr(session, "rng", random.Random(0)))
    save = resolve_save(
        dice,
        score=int(row.get("charisma_score", 10)),
        dc=dc,
        ability="CHA",
        extra=int(row.get("save_bonus", 0)),
    )

    if save.success:
        if hasattr(session, "_note_learned"):
            session._note_learned(
                f"{row['name']} succeeds on its Charisma save ({save.total} vs DC {dc}) and resists Planar Binding."
            )
        return None, save

    now = int(getattr(session, "elapsed_rounds", 0))
    dur_rounds = duration_rounds_for_slot(chosen_slot)
    dur_days = duration_days_for_slot(chosen_slot)
    expires_round = now + dur_rounds

    # Linked summoning duration extension (SRD p. 153).
    summon_spell = row.get("summoning_spell")
    prior_summon_exp = row.get("summon_expires_round")
    extended_summon_exp: int | None = None
    if summon_spell:
        base_exp = int(prior_summon_exp) if prior_summon_exp is not None else now
        extended_summon_exp = max(base_exp, expires_round)
        row["summon_expires_round"] = extended_summon_exp

    meta = _meta_store(session)
    seq = int(meta.get("binding_seq", 0)) + 1
    meta["binding_seq"] = seq
    binding_id = f"pb-{seq}"

    binding: dict[str, Any] = {
        "binding_id": binding_id,
        "active": True,
        "state": "bound",
        "caster_id": caster.id,
        "target_id": str(row["target_id"]),
        "target_name": str(row["name"]),
        "creature_type": str(row["creature_type"]),
        "slot_level": chosen_slot,
        "duration_days": dur_days,
        "duration_rounds": dur_rounds,
        "bound_round": now,
        "expires_round": expires_round,
        "service_id": normalized_service,
        "hostile_twist": bool(row.get("hostile", False)),
        "binding_location": _session_location(session),
        "binding_plane": str(row.get("plane", "material")),
        "extended_summon_spell": summon_spell,
        "extended_summon_expires_round": extended_summon_exp,
        "save_dc": dc,
        "save_total": save.total,
        "release_reason": None,
    }
    _bindings_store(session)[binding_id] = binding
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} binds {row['name']} ({row['creature_type']}) for {dur_days} day(s) "
            f"via Planar Binding (L{chosen_slot} slot, CHA save {save.total} vs DC {dc}; service: {normalized_service})."
        )
    return binding, save


def complete_planar_binding(
    session: Any,
    caster: Unit,
    *,
    rng: Any | None = None,
) -> tuple[dict[str, Any] | None, SaveResult]:
    """Complete an in-progress 1-hour casting; fails with zero spend if target left range early."""
    pending = _eq(session).get(_CASTING_KEY)
    if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
        raise ValueError("No in-progress Planar Binding casting to complete.")
    target_id = str(pending["target_id"])
    row = _targets_store(session).get(target_id)
    if not isinstance(row, dict):
        _eq(session).pop(_CASTING_KEY, None)
        raise ValueError(f"Target {target_id} is no longer present; Planar Binding fails with no slot spent.")
    try:
        result = _complete_binding_resolution(
            session,
            caster,
            row,
            slot_level=int(pending["slot_level"]),
            service_id=str(pending["service_id"]),
            rng=rng,
        )
    finally:
        _eq(session).pop(_CASTING_KEY, None)
    return result


def cast_planar_binding(
    session: Any,
    caster: Unit,
    target_id: str,
    *,
    slot_level: int | None = None,
    service_id: str = "accompany",
    rng: Any | None = None,
) -> tuple[dict[str, Any] | None, SaveResult]:
    """One-shot exploration cast of Planar Binding (validates, spends L5+ slot & 1,000 GP, rolls CHA save)."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Planar Binding right now.")
    row = _resolve_target_row(session, target_id)
    chosen_slot = _resolve_slot_rank(caster, slot_level)
    return _complete_binding_resolution(
        session,
        caster,
        row,
        slot_level=chosen_slot,
        service_id=service_id,
        rng=rng,
    )


def set_binding_service(session: Any, caster: Unit, binding_id: str, service_id: str) -> dict[str, Any]:
    """Update the service instruction of an active bound creature from the A2 menu."""
    binding = _bindings_store(session).get(binding_id)
    if not isinstance(binding, dict) or not binding.get("active") or binding.get("caster_id") != caster.id:
        raise ValueError(f"No active Planar Binding '{binding_id}' for {caster.name}.")
    normalized = validate_service_option(service_id)
    binding["service_id"] = normalized
    binding["state"] = "bound"
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} instructs bound {binding['target_name']} to {SERVICE_OPTIONS[normalized]['label'].lower()}."
        )
    return binding


def complete_binding_service(
    session: Any,
    caster: Unit,
    binding_id: str,
    *,
    caster_plane: str | None = None,
) -> dict[str, Any]:
    """SRD p. 153: when service finishes early, creature reports to caster (same plane) or waits at binding site."""
    binding = _bindings_store(session).get(binding_id)
    if not isinstance(binding, dict) or not binding.get("active") or binding.get("caster_id") != caster.id:
        raise ValueError(f"No active Planar Binding '{binding_id}' for {caster.name}.")
    plane = caster_plane if caster_plane is not None else _session_plane(session)
    if plane == binding.get("binding_plane", "material"):
        binding["state"] = "reporting_to_caster"
    else:
        binding["state"] = "waiting_at_binding_site"
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"Bound {binding['target_name']} completes its service ({binding['state']})."
        )
    return binding


def release_binding(
    session: Any,
    binding_id: str,
    *,
    reason: str = "released_by_caster",
) -> dict[str, Any]:
    """Release an active Planar Binding (expiry, dispel, or voluntary release)."""
    binding = _bindings_store(session).get(binding_id)
    if not isinstance(binding, dict) or not binding.get("active"):
        raise ValueError(f"No active Planar Binding '{binding_id}' to release.")
    binding["active"] = False
    binding["state"] = "released"
    binding["release_reason"] = reason
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"Planar Binding on {binding['target_name']} ends ({reason})."
        )
    return binding


def tick_effects(session: Any, rounds: int) -> None:
    """Expire bindings whose duration has elapsed on the single campaign world clock."""
    del rounds
    bindings = _eq(session).get(_BINDINGS_KEY)
    if not isinstance(bindings, dict):
        return
    now = int(getattr(session, "elapsed_rounds", 0))
    for binding_id, row in list(bindings.items()):
        if not isinstance(row, dict) or not row.get("active"):
            continue
        if now >= int(row.get("expires_round", 0)):
            release_binding(session, binding_id, reason="duration_expired")


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Planar Binding actions in WorldHUD's Spells drawer (verb='utility_spell')."""
    rows: list[WorldActionView] = []
    targets = discover_runtime_binding_targets(session, units)
    pending = _eq(session).get(_CASTING_KEY)
    bindings = _eq(session).get(_BINDINGS_KEY)

    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _has_spell(unit):
            continue

        # In-progress 1-hour casting controls (complete or cancel without spend)
        has_pending = isinstance(pending, dict) and pending.get("caster_id") == unit.id
        if has_pending:
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:complete",
                    label=f"Complete Planar Binding ({unit.name})",
                    verb="utility_spell",
                    enabled=True,
                )
            )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:cancel",
                    label=f"Cancel Planar Binding ({unit.name})",
                    verb="utility_spell",
                    enabled=True,
                )
            )

        # Eligible targets for 1-hour casting (begin -> complete/cancel)
        ranks = _available_l5_plus_ranks(unit)
        ok_gp, reason_gp = _world_can_afford(session, MATERIAL_COST_GP)
        eligible_rows_added = 0
        for tid, trow in sorted(targets.items()):
            if not isinstance(trow, dict) or tid == unit.id:
                continue
            ctype = str(trow.get("creature_type", "")).lower()
            if ctype not in ELIGIBLE_CREATURE_TYPES:
                continue
            in_range = (
                bool(trow.get("still_present", True))
                and bool(trow.get("same_location", True))
                and float(trow.get("distance_feet", 0.0)) <= RANGE_FEET + 1e-9
            )
            enabled = bool(ranks) and ok_gp and in_range and not has_pending
            reason: str | None = None
            if has_pending:
                reason = "Finish or cancel the in-progress Planar Binding casting first."
            elif not ranks:
                reason = "Requires a level 5+ spell slot."
            elif not ok_gp:
                reason = reason_gp
            elif not in_range:
                reason = f"Target must remain within {RANGE_FEET} ft."
            best_slot = ranks[0] if ranks else 5
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:begin:{tid}:{best_slot}:accompany",
                    label=f"Begin Planar Binding: {trow['name']} (L{best_slot}, 1h, {unit.name})",
                    verb="utility_spell",
                    enabled=enabled,
                    reason=reason,
                )
            )
            eligible_rows_added += 1
            for higher_slot in ranks[1:]:
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:begin:{tid}:{higher_slot}:accompany",
                        label=(
                            f"Begin Planar Binding: {trow['name']} (L{higher_slot}, "
                            f"{duration_days_for_slot(higher_slot)}d, 1h, {unit.name})"
                        ),
                        verb="utility_spell",
                        enabled=enabled,
                        reason=reason,
                    )
                )
        if eligible_rows_added == 0 and not has_pending:
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:open",
                    label=f"Planar Binding ({unit.name})",
                    verb="utility_spell",
                    enabled=False,
                    reason="No Celestial, Elemental, Fey, or Fiend within 60 ft to bind.",
                )
            )

        # Active binding management (A2 service menu + release)
        if isinstance(bindings, dict):
            for bid, brow in sorted(bindings.items()):
                if not isinstance(brow, dict) or not brow.get("active"):
                    continue
                if brow.get("caster_id") != unit.id:
                    continue
                for sid, sinfo in sorted(SERVICE_OPTIONS.items()):
                    if brow.get("service_id") == sid:
                        continue
                    rows.append(
                        WorldActionView(
                            id=f"spell-w5:{SPELL_ID}:{unit.id}:service:{bid}:{sid}",
                            label=f"Command {brow['target_name']}: {sinfo['label']} ({unit.name})",
                            verb="utility_spell",
                            enabled=True,
                        )
                    )
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:complete_service:{bid}",
                        label=f"Complete Service: {brow['target_name']} ({unit.name})",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:release:{bid}",
                        label=f"Release {brow['target_name']} ({unit.name})",
                        verb="utility_spell",
                        enabled=True,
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
    """Handle `spell-w5:planar_binding:<caster_id>:<subaction>[:<args...>]`."""
    del target, units
    if spell_id != SPELL_ID or caster is None:
        return False
    parts = action_id.split(":")
    if len(parts) < 4:
        return False
    sub = parts[3]
    if sub == "cast" and len(parts) >= 5:
        tid = parts[4]
        slot_level = int(parts[5]) if len(parts) >= 6 and parts[5].isdigit() else None
        service_id = parts[6] if len(parts) >= 7 else "accompany"
        cast_planar_binding(session, caster, tid, slot_level=slot_level, service_id=service_id)
        return True
    if sub == "begin" and len(parts) >= 5:
        tid = parts[4]
        slot_level = int(parts[5]) if len(parts) >= 6 and parts[5].isdigit() else None
        service_id = parts[6] if len(parts) >= 7 else "accompany"
        begin_planar_binding(session, caster, tid, slot_level=slot_level, service_id=service_id)
        return True
    if sub == "complete":
        complete_planar_binding(session, caster)
        return True
    if sub == "cancel":
        cancel_planar_binding(session, caster)
        return True
    if sub == "service" and len(parts) >= 6:
        set_binding_service(session, caster, parts[4], parts[5])
        return True
    if sub == "complete_service" and len(parts) >= 5:
        complete_binding_service(session, caster, parts[4])
        return True
    if sub == "release" and len(parts) >= 5:
        release_binding(session, parts[4], reason="released_by_caster")
        return True
    return False
