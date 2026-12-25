"""Hallow (Level 5 Abjuration, Cleric) — persistent exploration ward runtime.

Canonical source: Spell Descriptions -> Hallow (pp. 138-139),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
"""
from __future__ import annotations

from typing import Any, Iterable

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.hallow import (
    HALLOW_CASTING_ROUNDS,
    HALLOW_COST_GP,
    HALLOW_MAX_RADIUS_FEET,
    HALLOW_WARD_TYPES,
    validate_hallow_config,
)
from srd.status import remove_status, sync_status

HALLOW_FLAG_KEY = "hallow_wards"


def _state_bucket(session: Any) -> dict[str, Any]:
    bucket = getattr(session, "equipment_state", None)
    if isinstance(bucket, dict):
        return bucket
    flags = getattr(session, "flags", None)
    if isinstance(flags, dict):
        return flags
    raise AttributeError("World session has no dict equipment_state store for Hallow wards.")


def _wards_map(session: Any) -> dict[str, dict[str, Any]]:
    raw = _state_bucket(session).get(HALLOW_FLAG_KEY)
    if isinstance(raw, dict):
        return raw
    return {}


def _place_name(session: Any, location_id: str) -> str:
    """Player-facing name; combat-only sessions have no authored locations."""
    ir = getattr(session, "ir", None)
    return ir.location(location_id).name if ir is not None else "this place"


def active_hallow_ward(session: Any, location_id: str | None = None) -> dict[str, Any] | None:
    loc = location_id or getattr(session, "location_id", "")
    ward = _wards_map(session).get(loc)
    return dict(ward) if isinstance(ward, dict) else None


def hallow_area_rules(session: Any, location_id: str | None = None) -> dict[str, Any]:
    """Return active environmental/area rules for a Hallowed location."""
    ward = active_hallow_ward(session, location_id)
    if ward is None:
        return {}
    effect = ward["extra_effect"]
    slot = int(ward.get("slot_level", 5))
    rules: dict[str, Any] = {
        "hallowed": True,
        "excluded_types": list(ward["excluded_types"]),
        "extra_effect": effect,
        "slot_level": slot,
        "radius_feet": int(ward["radius_feet"]),
    }
    if effect == "darkness":
        rules["lighting"] = "dark"
        rules["blocks_light_below_level"] = slot
    elif effect == "daylight":
        rules["lighting"] = "bright"
        rules["blocks_darkness_below_level"] = slot
    elif effect == "peaceful_rest":
        rules["blocks_undead_animation"] = True
    elif effect == "silence":
        rules["silenced"] = True
    elif effect == "tongues":
        rules["universal_tongues"] = True
    elif effect == "extradimensional_interference":
        rules["blocks_teleport_types"] = list(ward.get("affected_types") or ())
    return rules


def _matches_types(unit: Unit, types: Iterable[str]) -> bool:
    allowed = {str(t).strip().lower() for t in types if str(t).strip()}
    if not allowed:
        return True
    ctype = str(getattr(unit, "creature_type", "humanoid") or "humanoid").strip().lower()
    return ctype in allowed


def can_enter_hallow(
    session: Any, unit: Unit, location_id: str | None = None, *, teleport: bool = False
) -> tuple[bool, str | None]:
    """Check whether `unit` may willingly enter (or teleport into) a Hallowed area."""
    ward = active_hallow_ward(session, location_id)
    if ward is None:
        return True, None
    ctype = str(getattr(unit, "creature_type", "humanoid") or "humanoid").strip().lower()
    if ctype in set(ward["excluded_types"]):
        return False, f"Hallow bars {ctype} creatures from willingly entering this area."
    if teleport and ward["extra_effect"] == "extradimensional_interference":
        if _matches_types(unit, ward.get("affected_types") or ()):
            return False, "Hallow's Extradimensional Interference blocks teleportation into this area."
    return True, None


def can_exit_hallow_by_teleport(session: Any, unit: Unit, location_id: str | None = None) -> tuple[bool, str | None]:
    ward = active_hallow_ward(session, location_id)
    if ward is None:
        return True, None
    if ward["extra_effect"] == "extradimensional_interference":
        if _matches_types(unit, ward.get("affected_types") or ()):
            return False, "Hallow's Extradimensional Interference blocks teleportation out of this area."
    return True, None


def enter_hallowed_area(
    session: Any, unit: Unit, location_id: str | None = None, *, teleport: bool = False
) -> dict[str, Any] | None:
    """Apply active Hallow ward & extra effect to `unit` upon entering (atomic on refusal)."""
    ok, reason = can_enter_hallow(session, unit, location_id, teleport=teleport)
    if not ok:
        raise ValueError(reason or "Cannot enter Hallowed area.")
    ward = active_hallow_ward(session, location_id)
    if ward is None:
        return None
    loc = location_id or getattr(session, "location_id", "")
    # Clean any prior Hallow overlay before applying cleanly (idempotent re-entry).
    leave_hallowed_area(unit)

    excluded = set(ward["excluded_types"])
    suppressed: list[str] = []
    # Hallowed Ward (p. 138): suppress Charmed/Frightened/Possessed from excluded types.
    for cond in ("charmed", "frightened", "possessed"):
        if cond in unit.conditions:
            raw_src = unit.spell_modifiers.get(f"{cond}_source_type")
            if isinstance(raw_src, dict):
                raw_src = raw_src.get("type", "")
            src_type = str(raw_src or "").strip().lower()
            if src_type in excluded:
                unit.conditions = [c for c in unit.conditions if c != cond]
                suppressed.append(cond)

    effect = ward["extra_effect"]
    affected = ward.get("affected_types") or ()
    added_conditions: list[str] = []
    added_resistance = ""
    added_vulnerability = ""
    if _matches_types(unit, affected):
        if effect == "courage":
            if "frightened" in unit.conditions:
                unit.conditions = [c for c in unit.conditions if c != "frightened"]
                suppressed.append("frightened")
            if "hallow_courage" not in unit.conditions:
                unit.conditions = [*unit.conditions, "hallow_courage"]
                added_conditions.append("hallow_courage")
        elif effect == "fear":
            unit.status_sources.append({
                "spell": "hallow",
                "source": ward["caster_id"],
                "conditions": ["frightened"],
                "rounds": 0,
            })
            sync_status(unit)
            if "frightened" not in unit.conditions:
                unit.conditions = [*unit.conditions, "frightened"]
            added_conditions.append("frightened")
        elif effect == "resistance":
            dmg = ward["damage_type"]
            if dmg and dmg not in unit.damage_resistances:
                unit.damage_resistances = [*unit.damage_resistances, dmg]
                added_resistance = dmg
        elif effect == "vulnerability":
            dmg = ward["damage_type"]
            if dmg and dmg not in unit.damage_vulnerabilities:
                unit.damage_vulnerabilities = [*unit.damage_vulnerabilities, dmg]
                added_vulnerability = dmg
        elif effect == "tongues":
            if "hallow_tongues" not in unit.conditions:
                unit.conditions = [*unit.conditions, "hallow_tongues"]
                added_conditions.append("hallow_tongues")

    state = {
        "location_id": loc,
        "extra_effect": effect,
        "suppressed_conditions": suppressed,
        "added_conditions": added_conditions,
        "added_resistance": added_resistance,
        "added_vulnerability": added_vulnerability,
    }
    unit.spell_modifiers["hallow_active"] = state
    return state


def leave_hallowed_area(unit: Unit) -> None:
    """Remove all transient Hallow modifiers when `unit` leaves or the ward is dispelled."""
    state = unit.spell_modifiers.pop("hallow_active", None)
    if not isinstance(state, dict):
        return
    remove_status(unit, spell="hallow")
    for cond in state.get("added_conditions", ()):
        if cond == "frightened" and any("frightened" in e.get("conditions", []) for e in unit.status_sources):
            continue
        unit.conditions = [c for c in unit.conditions if c != cond]
    for cond in state.get("suppressed_conditions", ()):
        if cond not in unit.conditions:
            unit.conditions = [*unit.conditions, cond]
    added_res = state.get("added_resistance", "")
    if added_res:
        unit.damage_resistances = [r for r in unit.damage_resistances if r != added_res]
    added_vuln = state.get("added_vulnerability", "")
    if added_vuln:
        unit.damage_vulnerabilities = [v for v in unit.damage_vulnerabilities if v != added_vuln]


def cast_hallow(
    session: Any,
    caster: Unit,
    *,
    excluded_types: Iterable[str] = ("fiend", "undead"),
    extra_effect: str = "courage",
    radius_feet: int = HALLOW_MAX_RADIUS_FEET,
    affected_types: Iterable[str] = (),
    damage_type: str = "",
    slot_level: int | None = None,
    location_id: str | None = None,
    units: dict[str, Unit] | None = None,
) -> dict[str, Any]:
    """Cast Hallow in exploration: atomic preflight, 5th+ slot, 1,000 GP incense, 24h clock."""
    loc = location_id or getattr(session, "location_id", "")
    if not loc:
        raise ValueError("Hallow requires a valid exploration location.")
    wards = dict(_wards_map(session))
    if loc in wards:
        raise ValueError("Hallow fails: this area is already under the effect of Hallow.")
    cfg = validate_hallow_config(
        excluded_types=excluded_types,
        extra_effect=extra_effect,
        radius_feet=radius_feet,
        affected_types=affected_types,
        damage_type=damage_type,
    )
    ranks = available_l4_l6_ranks(caster, 5)
    if not ranks:
        raise ValueError("No level 5+ spell slots remaining.")
    chosen_rank = ranks[0] if slot_level is None else slot_level
    if chosen_rank not in ranks:
        raise ValueError(f"Level {chosen_rank} spell slot is not available for Hallow.")
    ok_gp, gp_reason, _ = session._w5_gp_afford(HALLOW_COST_GP, "incense")
    if not ok_gp:
        raise ValueError(gp_reason or f"Requires incense worth {HALLOW_COST_GP} gp.")

    # All preconditions validated — now spend slot, 1,000 GP incense, and 24 hours.
    spend_l4_l6_slot(caster, chosen_rank)
    session._w5_gp_spend(HALLOW_COST_GP, "incense")
    if hasattr(session, "_elapse"):
        session._elapse(HALLOW_CASTING_ROUNDS)
    else:
        session.elapsed_rounds = int(getattr(session, "elapsed_rounds", 0)) + HALLOW_CASTING_ROUNDS

    ward = {
        "location_id": loc,
        "caster_id": caster.id,
        "slot_level": chosen_rank,
        "cast_round": int(getattr(session, "elapsed_rounds", 0)),
        **cfg,
    }
    wards[loc] = ward
    _state_bucket(session)[HALLOW_FLAG_KEY] = wards
    for u in (units or {}).values():
        if not u.dead and u.hp > 0:
            ok, _ = can_enter_hallow(session, u, loc)
            if ok:
                enter_hallowed_area(session, u, loc)
    if hasattr(session, "log"):
        session.log.append(
            f"{caster.name} completes Hallow at {_place_name(session, loc)} (24 hours, {HALLOW_COST_GP} gp incense, "
            f"L{chosen_rank} slot): wards {', '.join(cfg['excluded_types'])}; extra effect: {cfg['extra_effect']}."
        )
    return ward


def dispel_hallow(session: Any, location_id: str | None = None, *, units: dict[str, Unit] | None = None) -> bool:
    """Dispel an active Hallow ward and strip every residual Hallow modifier from units."""
    loc = location_id or getattr(session, "location_id", "")
    wards = dict(_wards_map(session))
    if loc not in wards:
        return False
    wards.pop(loc, None)
    bucket = _state_bucket(session)
    if wards:
        bucket[HALLOW_FLAG_KEY] = wards
    else:
        bucket.pop(HALLOW_FLAG_KEY, None)
    for u in (units or {}).values():
        state = u.spell_modifiers.get("hallow_active")
        if isinstance(state, dict) and state.get("location_id") == loc:
            leave_hallowed_area(u)
    if hasattr(session, "log"):
        session.log.append(f"The Hallow ward at {_place_name(session, loc)} is dispelled.")
    return True


def check_party_can_enter_hallow(
    session: Any,
    dest_location: str,
    units: dict[str, Unit],
    *,
    teleport: bool = False,
) -> None:
    """Validate that no living party unit is barred by an active Hallow ward at `dest_location`."""
    if active_hallow_ward(session, dest_location) is None:
        return
    for u in units.values():
        if u.dead or u.hp <= 0:
            continue
        ok, reason = can_enter_hallow(session, u, dest_location, teleport=teleport)
        if not ok:
            raise ValueError(reason or f"{u.name} cannot enter the Hallowed area.")


def sync_hallow_on_location_change(
    session: Any,
    *,
    prev_location: str,
    dest_location: str,
    units: dict[str, Unit],
) -> None:
    """Strip departed Hallow modifiers and apply active Hallow modifiers on arrival."""
    dest_ward = active_hallow_ward(session, dest_location)
    for u in units.values():
        active_state = u.spell_modifiers.get("hallow_active")
        if isinstance(active_state, dict) and active_state.get("location_id") != dest_location:
            leave_hallowed_area(u)
        if dest_ward is not None and not u.dead and u.hp > 0:
            ok, _ = can_enter_hallow(session, u, dest_location)
            if ok:
                enter_hallowed_area(session, u, dest_location)


def apply_hallow_to_combat(
    session: Any,
    game: Any,
    *,
    location_id: str | None = None,
) -> dict[str, Any]:
    """Apply an active exploration Hallow ward and its rules to combat units at `location_id`."""
    loc = location_id or getattr(session, "location_id", "")
    ward = active_hallow_ward(session, loc)
    if ward is None:
        return {}
    rules = hallow_area_rules(session, loc)
    game.hallow_rules = rules
    for u in game.units.values():
        if u.dead or u.hp <= 0 or u.controller == "scenery":
            continue
        ok, reason = can_enter_hallow(session, u, loc)
        if ok:
            u.spell_modifiers.pop("hallow_barred", None)
            enter_hallowed_area(session, u, loc)
        else:
            leave_hallowed_area(u)
            u.spell_modifiers["hallow_barred"] = {
                "location_id": loc,
                "reason": reason or "Barred by Hallow.",
            }
    return rules


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    rows: list[WorldActionView] = []
    loc = getattr(session, "location_id", "")
    already_hallowed = active_hallow_ward(session, loc) is not None
    for uid, caster in units.items():
        if caster.dead or caster.hp <= 0:
            continue
        has_hallow = "hallow" in caster.granted_abilities or (
            caster.spell_selection is not None and "hallow" in (caster.spell_selection.prepared or [])
        )
        if not has_hallow:
            continue
        ok_slot, slot_reason, slot_label = session._w5_slot_status(caster, 5)
        ok_gp, gp_reason, gp_label = session._w5_gp_afford(HALLOW_COST_GP, "incense")
        enabled = ok_slot and ok_gp and not already_hallowed
        reason = (
            "This area is already under the effect of Hallow."
            if already_hallowed
            else (slot_reason or gp_reason)
        )
        rows.append(
            WorldActionView(
                id=f"spell-w5:hallow:{uid}",
                label=f"{caster.name}: Hallow (24h, {slot_label}, {gp_label})",
                verb="utility_spell",
                enabled=enabled,
                reason=reason,
                detail="Ward this area permanently against chosen creature types and bind one Extra Effect.",
            )
        )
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
    if spell_id != "hallow":
        return False
    cast_hallow(session, caster, units=units)
    return True
