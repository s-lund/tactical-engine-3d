"""Exploration-world runtime, persistence, and combat carryover for Guards and Wards (TKT-103).

Source: Spell Descriptions → Guards and Wards, rules/SRD_CC_v5.2.1.pdf, pp. 137–138;
docs/c5-l4-l6-spell-adaptations.md (A1 + A4). See NOTICE.

- Persisted in `session.equipment_state["guards_and_wards"]` on the single campaign world clock
  (`session.elapsed_rounds`) so wards survive `WorldSnapshot` save/reload and site re-entry.
- 1-hour casting time (600 rounds), 24-hour duration (14,400 rounds), 10+ GP silver rod focus
  (NOT consumed), 365 consecutive daily casts on the same site for permanence.
- Four independently dispellable layers (`corridors`, `doors`, `stairs`, `other_effect`);
  `Dispel Magic` has no effect on `Guards and Wards` itself, and the spell ends when all four
  layers are dispelled. Destroyed stair webs and dispersed Stinking Cloud vapors regrow/return
  after 10 minutes (100 rounds) while the spell lasts.
"""
from __future__ import annotations

from typing import Any, Iterable

from adventure.world_spells_l4_l6.find_the_path import _location_name
from models import AreaEffect, Unit, Vec2, WorldActionView
from srd.abilities import ABILITIES, unit_spell_save_dc
from srd.spells_l4_l6.guards_and_wards import (
    CAST_DURATION_ROUNDS,
    EXTRA_EFFECT_LIMITS,
    LAYER_NAMES,
    MAX_HEIGHT_FEET,
    MIN_SILVER_ROD_GP,
    PERMANENCE_DAYS,
    REGROW_ROUNDS,
    SPELL_ID,
    WARD_DURATION_ROUNDS,
    validate_guards_and_wards_params,
)

STATE_KEY = "guards_and_wards"


def _state(session: Any) -> dict[str, Any]:
    raw = session.equipment_state.setdefault(STATE_KEY, {"wards": {}, "pending": {}, "focus_gp": {}})
    raw.setdefault("wards", {})
    raw.setdefault("pending", {})
    raw.setdefault("focus_gp", {})
    return raw


def _effect_label(effect: str) -> str:
    """The player-facing name of an extra effect id."""
    ability = ABILITIES.get(effect)
    return ability.label if ability else effect.replace("_", " ").title()


def _visible_protections(ward: dict[str, Any]) -> list[str]:
    if not ward.get("active", False):
        return []
    layers = ward.get("layers", {})
    out: list[str] = []
    if layers.get("corridors", False):
        out.append("corridor_fog")
    if layers.get("doors", False):
        out.append("locked_doors")
        if ward.get("illusory_doors"):
            out.append("illusory_doors")
    if layers.get("stairs", False) and not ward.get("stairs_webs_destroyed", False):
        out.append("stair_webs")
    if layers.get("other_effect", False):
        eff = str(ward.get("other_effect", ""))
        if not (eff == "stinking_cloud" and ward.get("stinking_cloud_dispersed", False)):
            out.append(f"extra:{eff}")
    return out


def _has_guards_and_wards(unit: Unit) -> bool:
    if unit.dead or unit.hp <= 0:
        return False
    if SPELL_ID in set(getattr(unit, "granted_abilities", []) or []):
        return True
    sel = getattr(unit, "spell_selection", None)
    if sel is not None and SPELL_ID in (sel.prepared or []):
        return True
    return False


def _available_l6_plus_slot(unit: Unit) -> int | None:
    for lvl in (6, 7, 8, 9):
        if int(getattr(unit, f"spell_slots_{lvl}", 0) or 0) > 0:
            return lvl
    return None


def _spend_slot(unit: Unit, slot_level: int) -> None:
    attr = f"spell_slots_{slot_level}"
    cur = int(getattr(unit, attr, 0) or 0)
    if cur <= 0:
        raise ValueError(f"{unit.name} has no level-{slot_level} spell slot available.")
    setattr(unit, attr, cur - 1)


def add_silver_rod(session: Any, caster: Unit, value_gp: int = MIN_SILVER_ROD_GP) -> None:
    """Equip/record a non-consumed silver rod worth `value_gp` GP on `caster` (A4)."""
    gp_val = int(value_gp)
    caster.spell_modifiers["guards_and_wards_focus"] = {"value_gp": gp_val}
    if hasattr(session, "equipment_state") and isinstance(getattr(session, "equipment_state", None), dict):
        _state(session)["focus_gp"][caster.id] = gp_val


def _silver_rod_gp(caster: Unit, session: Any = None) -> int:
    mod_gp = int(caster.spell_modifiers.get("guards_and_wards_focus", {}).get("value_gp", 0) or 0)
    if session is not None and hasattr(session, "equipment_state") and isinstance(getattr(session, "equipment_state", None), dict):
        st_gp = int(_state(session).get("focus_gp", {}).get(caster.id, 0) or 0)
        return max(mod_gp, st_gp)
    return mod_gp


def _has_silver_rod_focus(session: Any, caster: Unit) -> bool:
    if _silver_rod_gp(caster, session) >= MIN_SILVER_ROD_GP:
        return True
    afford_fn = getattr(session, "_w5_gp_afford", None)
    if callable(afford_fn):
        ok, _, _ = afford_fn(MIN_SILVER_ROD_GP, "focus")
        if ok:
            return True
    return False


def acquire_silver_rod_focus(session: Any, caster: Unit) -> None:
    """Purchase a non-consumed 10 GP silver rod focus from party currency."""
    spend_fn = getattr(session, "_w5_gp_spend", None)
    if callable(spend_fn):
        spend_fn(MIN_SILVER_ROD_GP, "silver rod")
    else:
        cur = int(getattr(session, "currency", 0) or 0)
        if cur < MIN_SILVER_ROD_GP:
            raise ValueError(f"Requires a silver rod worth at least {MIN_SILVER_ROD_GP} GP.")
        session.currency = cur - MIN_SILVER_ROD_GP
    add_silver_rod(session, caster, MIN_SILVER_ROD_GP)
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} acquires a silver rod focus ({MIN_SILVER_ROD_GP} gp, not consumed by Guards and Wards)."
        )


def cast_guards_and_wards_in_world(
    session: Any,
    caster: Unit,
    *,
    shape: str = "square_50",
    tiles: Iterable[tuple[int, int]] | None = None,
    height_feet: int = MAX_HEIGHT_FEET,
    corridors: Iterable[tuple[int, int]] | None = None,
    doors: Iterable[str] | None = None,
    illusory_doors: Iterable[str] | None = None,
    stairs: Iterable[tuple[int, int]] | None = None,
    other_effect: str = "dancing_lights",
    other_effect_locations: Iterable[tuple[int, int]] | None = None,
    exempt_ids: Iterable[str] | None = None,
    password: str = "",
    location_id: str | None = None,
) -> dict[str, Any]:
    """Cast Guards and Wards in exploration, spending a L6+ slot and advancing 1 hour (600 rounds)."""
    # 1. Validate parameters before any mutation.
    validated = validate_guards_and_wards_params(
        shape=shape,
        tiles=tiles,
        height_feet=height_feet,
        illusory_doors=illusory_doors,
        other_effect=other_effect,
        other_effect_locations=other_effect_locations,
    )
    if not _has_silver_rod_focus(session, caster):
        raise ValueError(
            f"Guards and Wards requires a silver rod worth at least {MIN_SILVER_ROD_GP} GP "
            "(Spell Descriptions → Guards and Wards, rules/SRD_CC_v5.2.1.pdf, p. 137)."
        )
    slot_level = _available_l6_plus_slot(caster)
    if slot_level is None:
        raise ValueError(f"{caster.name} has no level 6+ spell slot to cast Guards and Wards.")

    loc = str(location_id or getattr(session, "location_id", "site"))
    st = _state(session)
    existing = st["wards"].get(loc)
    was_active_same_caster = bool(
        existing and existing.get("active", False) and existing.get("caster_id") == caster.id
    )
    prev_last_cast = (
        int(existing.get("last_cast_round", -WARD_DURATION_ROUNDS))
        if was_active_same_caster
        else -WARD_DURATION_ROUNDS
    )
    prev_consecutive = int(existing.get("consecutive_days", 1)) if was_active_same_caster else 0
    now_before = int(getattr(session, "elapsed_rounds", 0) or 0)

    # 2. Spend spell slot and advance world clock by 1 hour (silver rod is NOT consumed).
    _spend_slot(caster, slot_level)
    elapse_fn = getattr(session, "_elapse", None)
    if callable(elapse_fn):
        elapse_fn(CAST_DURATION_ROUNDS)
    else:
        session.elapsed_rounds = now_before + CAST_DURATION_ROUNDS
    now = int(getattr(session, "elapsed_rounds", 0) or 0)

    # 3. Track consecutive daily castings on the same area for 365-day permanence.
    consecutive_days = 1
    if was_active_same_caster and (now - prev_last_cast <= WARD_DURATION_ROUNDS + CAST_DURATION_ROUNDS):
        consecutive_days = prev_consecutive + 1
    permanent = consecutive_days >= PERMANENCE_DAYS

    tile_list = [[int(x), int(y)] for x, y in validated["tiles"]]
    corridor_list = [[int(x), int(y)] for x, y in (corridors if corridors is not None else validated["tiles"][:4])]
    stair_list = [[int(x), int(y)] for x, y in (stairs if stairs is not None else [])]
    door_list = [str(d) for d in (doors if doors is not None else [])]
    extra_locs = [[int(p[0]), int(p[1])] for p in validated["other_effect_locations"]]
    exempt_list = sorted({str(e) for e in (exempt_ids or [])})

    ward: dict[str, Any] = {
        "active": True,
        "location_id": loc,
        "caster_id": caster.id,
        "caster_name": caster.name,
        "shape": validated["shape"],
        "tiles": tile_list,
        "floor_sq_feet": validated["floor_sq_feet"],
        "height_feet": validated["height_feet"],
        "corridors": corridor_list,
        "doors": door_list,
        "illusory_doors": list(validated["illusory_doors"]),
        "stairs": stair_list,
        "other_effect": validated["other_effect"],
        "other_effect_locations": extra_locs,
        "exempt_ids": exempt_list,
        "password": str(password or ""),
        "password_immune_ids": [],
        "layers": {name: True for name in LAYER_NAMES},
        "stairs_webs_destroyed": False,
        "stairs_regrow_round": None,
        "stinking_cloud_dispersed": False,
        "stinking_cloud_return_round": None,
        "spell_save_dc": int(unit_spell_save_dc(caster, SPELL_ID)),
        "cast_round": now,
        "last_cast_round": now,
        "expires_at_round": None if permanent else now + WARD_DURATION_ROUNDS,
        "consecutive_days": consecutive_days,
        "permanent": permanent,
    }
    ward["visible_protections"] = _visible_protections(ward)
    st["wards"][loc] = ward
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} wards {_location_name(getattr(session, "ir", None), loc)} with Guards and Wards (1 hour, L{slot_level} slot, "
            f"extra effect: {_effect_label(validated['other_effect'])})."
        )
    return ward


def speak_password_in_world(
    session: Any,
    speaker_id: str,
    spoken: str,
    *,
    distance_feet: float = 5.0,
    location_id: str | None = None,
) -> bool:
    """Speak the ward password aloud within 5 feet of the warded area to gain immunity."""
    if float(distance_feet) > 5.0:
        return False
    loc = str(location_id or getattr(session, "location_id", "site"))
    ward = _state(session)["wards"].get(loc)
    if not ward or not ward.get("active", False):
        return False
    password = str(ward.get("password", "") or "")
    if not password or spoken != password:
        return False
    immune = list(ward.get("password_immune_ids", []))
    if speaker_id not in immune:
        immune.append(speaker_id)
        ward["password_immune_ids"] = immune
    return True


def destroy_stairs_webs_in_world(session: Any, *, location_id: str | None = None) -> bool:
    """Destroy stair webs; they regrow in 10 minutes (100 rounds) while Guards and Wards lasts."""
    loc = str(location_id or getattr(session, "location_id", "site"))
    ward = _state(session)["wards"].get(loc)
    if not ward or not ward.get("active", False) or not ward["layers"].get("stairs", False):
        return False
    now = int(getattr(session, "elapsed_rounds", 0) or 0)
    ward["stairs_webs_destroyed"] = True
    ward["stairs_regrow_round"] = now + REGROW_ROUNDS
    ward["visible_protections"] = _visible_protections(ward)
    return True


def disperse_stinking_cloud_in_world(session: Any, *, location_id: str | None = None) -> bool:
    """Disperse Stinking Cloud vapors; they return within 10 minutes (100 rounds)."""
    loc = str(location_id or getattr(session, "location_id", "site"))
    ward = _state(session)["wards"].get(loc)
    if (
        not ward
        or not ward.get("active", False)
        or not ward["layers"].get("other_effect", False)
        or ward.get("other_effect") != "stinking_cloud"
    ):
        return False
    now = int(getattr(session, "elapsed_rounds", 0) or 0)
    ward["stinking_cloud_dispersed"] = True
    ward["stinking_cloud_return_round"] = now + REGROW_ROUNDS
    ward["visible_protections"] = _visible_protections(ward)
    return True


def dispel_guards_and_wards_in_world(
    session: Any,
    layer: str,
    *,
    location_id: str | None = None,
) -> dict[str, Any]:
    """Dispel a single layer; Dispel Magic fails on Guards and Wards itself (SRD p. 138)."""
    layer_norm = str(layer).strip().lower()
    if layer_norm in ("spell", "guards_and_wards", "all"):
        raise ValueError(
            "Dispel Magic has no effect on Guards and Wards itself; dispel each of its four effects individually "
            "(Spell Descriptions → Guards and Wards, rules/SRD_CC_v5.2.1.pdf, p. 138)."
        )
    if layer_norm not in LAYER_NAMES:
        raise ValueError(f"Unknown Guards and Wards layer: {layer!r} (expected one of {LAYER_NAMES}).")

    loc = str(location_id or getattr(session, "location_id", "site"))
    ward = _state(session)["wards"].get(loc)
    if not ward or not ward.get("active", False):
        return {"dispelled": False, "layer": layer_norm, "ended": False}
    if not ward["layers"].get(layer_norm, False):
        return {"dispelled": False, "layer": layer_norm, "ended": False}

    ward["layers"][layer_norm] = False
    remaining = [k for k in LAYER_NAMES if ward["layers"].get(k, False)]
    ended = len(remaining) == 0
    if ended:
        ward["active"] = False
    ward["visible_protections"] = _visible_protections(ward)
    return {"dispelled": True, "layer": layer_norm, "remaining_layers": remaining, "ended": ended}


def site_ward_status(
    session: Any,
    *,
    location_id: str | None = None,
    unit_id: str | None = None,
) -> dict[str, Any]:
    """Return synchronized hazards, movement flags, and visible protections for a site."""
    loc = str(location_id or getattr(session, "location_id", "site"))
    ward = _state(session)["wards"].get(loc)
    if not ward or not ward.get("active", False):
        return {
            "active": False,
            "exempt": False,
            "corridor_fog": False,
            "doors_locked": False,
            "illusory_doors": [],
            "stairs_webbed": False,
            "extra_effect": None,
            "visible_protections": [],
            "permanent": False,
        }
    exempt = bool(
        unit_id
        and (
            unit_id in set(ward.get("exempt_ids", []))
            or unit_id in set(ward.get("password_immune_ids", []))
        )
    )
    layers = ward.get("layers", {})
    corridor_fog = bool(layers.get("corridors", False)) and not exempt
    doors_locked = bool(layers.get("doors", False)) and not exempt
    illusory = list(ward.get("illusory_doors", [])) if (layers.get("doors", False) and not exempt) else []
    stairs_webbed = bool(layers.get("stairs", False)) and not ward.get("stairs_webs_destroyed", False) and not exempt
    extra_active = bool(layers.get("other_effect", False)) and not exempt
    eff = str(ward.get("other_effect", ""))
    if eff == "stinking_cloud" and ward.get("stinking_cloud_dispersed", False):
        extra_active = False
    return {
        "active": True,
        "exempt": exempt,
        "corridor_fog": corridor_fog,
        "doors_locked": doors_locked,
        "illusory_doors": illusory,
        "stairs_webbed": stairs_webbed,
        "extra_effect": eff if extra_active else None,
        "visible_protections": _visible_protections(ward),
        "permanent": bool(ward.get("permanent", False)),
    }


def tick_effects(session: Any, rounds: int) -> None:
    """Advance Guards and Wards timers on the single campaign world clock."""
    now = int(getattr(session, "elapsed_rounds", 0) or 0) + int(rounds)
    st = _state(session)
    for ward in st["wards"].values():
        if not ward.get("active", False):
            continue
        # Regrow destroyed stair webs after 10 minutes (100 rounds).
        if (
            ward["layers"].get("stairs", False)
            and ward.get("stairs_webs_destroyed", False)
            and ward.get("stairs_regrow_round") is not None
            and now >= int(ward["stairs_regrow_round"])
        ):
            ward["stairs_webs_destroyed"] = False
            ward["stairs_regrow_round"] = None
        # Return dispersed Stinking Cloud vapors after 10 minutes (100 rounds).
        if (
            ward["layers"].get("other_effect", False)
            and ward.get("other_effect") == "stinking_cloud"
            and ward.get("stinking_cloud_dispersed", False)
            and ward.get("stinking_cloud_return_round") is not None
            and now >= int(ward["stinking_cloud_return_round"])
        ):
            ward["stinking_cloud_dispersed"] = False
            ward["stinking_cloud_return_round"] = None
        # Expire non-permanent wards after 24 hours.
        if not ward.get("permanent", False):
            exp = ward.get("expires_at_round")
            if exp is not None and now >= int(exp):
                ward["active"] = False
        ward["visible_protections"] = _visible_protections(ward)


def carry_guards_and_wards_to_combat(
    world_session: Any,
    combat_session: Any,
    caster: Unit | None = None,
    *,
    location_id: str | None = None,
) -> AreaEffect | None:
    """Project an active exploration Guards and Wards onto `caster` in combat."""
    loc = str(location_id or getattr(world_session, "location_id", "site"))
    ward = _state(world_session)["wards"].get(loc)
    if not ward or not ward.get("active", False):
        return None
    if not ward.get("permanent", False):
        exp = ward.get("expires_at_round")
        now = int(getattr(world_session, "elapsed_rounds", 0) or 0)
        if exp is not None and now >= int(exp):
            ward["active"] = False
            ward["visible_protections"] = _visible_protections(ward)
            return None
    if caster is not None:
        combat_caster: Unit | None = combat_session.units.get(caster.id, caster)
    else:
        cid = str(ward.get("caster_id", ""))
        combat_caster = combat_session.units.get(cid)
        if combat_caster is None:
            combat_caster = next(
                (u for u in combat_session.units.values() if u.controller == "player"),
                next(iter(combat_session.units.values()), None),
            )
    if combat_caster is None:
        return None
    tiles = [Vec2(x=int(t[0]), y=int(t[1])) for t in ward.get("tiles", [])]
    center = tiles[0] if tiles else Vec2(x=int(combat_caster.position.x), y=int(combat_caster.position.y))
    area = AreaEffect(
        id=f"guards_and_wards:{loc}",
        ability_id=SPELL_ID,
        source_id=combat_caster.id,
        origin=center,
        slot_level=6,
        tiles=tiles,
        meta={
            "non_concentration": True,
            "location_id": loc,
            "height_feet": int(ward.get("height_feet", MAX_HEIGHT_FEET)),
            "corridors": list(ward.get("corridors", [])),
            "doors": list(ward.get("doors", [])),
            "illusory_doors": list(ward.get("illusory_doors", [])),
            "stairs": list(ward.get("stairs", [])),
            "other_effect": str(ward.get("other_effect", "dancing_lights")),
            "other_effect_locations": list(ward.get("other_effect_locations", [])),
            "exempt_ids": list(ward.get("exempt_ids", [])),
            "password": str(ward.get("password", "")),
            "password_immune_ids": list(ward.get("password_immune_ids", [])),
            "layers": dict(ward.get("layers", {})),
            "stairs_webs_destroyed": bool(ward.get("stairs_webs_destroyed", False)),
            "stairs_regrow_round": ward.get("stairs_regrow_round"),
            "stinking_cloud_dispersed": bool(ward.get("stinking_cloud_dispersed", False)),
            "stinking_cloud_return_round": ward.get("stinking_cloud_return_round"),
            "spell_save_dc": int(ward.get("spell_save_dc", 15)),
            "permanent": bool(ward.get("permanent", False)),
        },
    )
    combat_caster.area_effects = [a for a in combat_caster.area_effects if a.id != area.id]
    combat_caster.area_effects.append(area)
    return area


def _pending_effect(pending_entry: Any) -> str:
    if isinstance(pending_entry, dict):
        eff = str(pending_entry.get("other_effect", "dancing_lights")).strip().lower()
        if eff in EXTRA_EFFECT_LIMITS:
            return eff
    return "dancing_lights"


def _cast_gate(session: Any, unit: Unit) -> tuple[bool, str | None]:
    if _available_l6_plus_slot(unit) is None:
        return False, "Requires a level 6+ spell slot."
    if not _has_silver_rod_focus(session, unit):
        return False, f"Requires a silver rod worth {MIN_SILVER_ROD_GP}+ GP."
    return True, None


def utility_actions(session: Any, units: dict[str, Unit] | list[Unit]) -> list[WorldActionView]:
    """Emit exploration utility actions (`verb="utility_spell"`) for Guards and Wards."""
    unit_list = list(units.values()) if isinstance(units, dict) else list(units)
    st = _state(session)
    pending = st["pending"]
    out: list[WorldActionView] = []
    for unit in unit_list:
        if not _has_guards_and_wards(unit):
            continue
        can_cast, cast_reason = _cast_gate(session, unit)
        pending_entry = pending.get(unit.id)
        if pending_entry:
            selected_effect = _pending_effect(pending_entry)
            for eff in EXTRA_EFFECT_LIMITS:
                marker = " [selected]" if eff == selected_effect else ""
                out.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:effect:{eff}",
                        label=f"Guards and Wards Extra Effect ({unit.name}): {_effect_label(eff)}{marker}",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
            out.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:cast",
                    label=f"Confirm Guards and Wards ({unit.name}, 1 hour, L6+ slot, extra: {_effect_label(selected_effect)})",
                    verb="utility_spell",
                    enabled=can_cast,
                    reason=cast_reason,
                )
            )
            out.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:cancel",
                    label=f"Cancel Guards and Wards ({unit.name})",
                    verb="utility_spell",
                    enabled=True,
                )
            )
        else:
            if _silver_rod_gp(unit, session) < MIN_SILVER_ROD_GP:
                afford_fn = getattr(session, "_w5_gp_afford", None)
                if callable(afford_fn):
                    ok_gp, gp_reason, gp_lbl = afford_fn(MIN_SILVER_ROD_GP, "silver rod")
                else:
                    cur = int(getattr(session, "currency", 0) or 0)
                    ok_gp = cur >= MIN_SILVER_ROD_GP
                    gp_lbl = f"{MIN_SILVER_ROD_GP} gp"
                    gp_reason = None if ok_gp else f"Requires {MIN_SILVER_ROD_GP} gp."
                out.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:acquire_focus",
                        label=f"Acquire Silver Rod Focus ({unit.name}, {gp_lbl}, non-consumed)",
                        verb="utility_spell",
                        enabled=ok_gp,
                        reason=None if ok_gp else gp_reason,
                    )
                )
            out.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:open",
                    label=f"Cast Guards and Wards ({unit.name}, 1 hour)",
                    verb="utility_spell",
                    enabled=can_cast,
                    reason=cast_reason,
                )
            )
    return out


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str = "",
    caster: Unit | None = None,
    target: Any = None,
    units: dict[str, Unit] | list[Unit] | None = None,
) -> bool:
    """Handle `spell-w5:guards_and_wards:<caster_id>:open|cancel|acquire_focus|effect:<eff>|cast[:<eff>]` actions."""
    del target
    if spell_id and spell_id != SPELL_ID:
        return False
    prefix = f"spell-w5:{SPELL_ID}:"
    if not action_id.startswith(prefix):
        return False
    parts = action_id[len(prefix):].split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"Malformed Guards and Wards action: {action_id!r}")
    caster_id = parts[0]
    op = parts[1]
    arg = parts[2] if len(parts) == 3 else None
    if caster is None:
        unit_list = list(units.values()) if isinstance(units, dict) else list(units or [])
        caster = next((u for u in unit_list if u.id == caster_id), None)
    if caster is None:
        raise ValueError(f"Unknown caster {caster_id!r} for Guards and Wards.")
    if not _has_guards_and_wards(caster):
        raise ValueError(f"{caster.name} does not have Guards and Wards prepared.")
    st = _state(session)
    if op == "acquire_focus" and arg is None:
        acquire_silver_rod_focus(session, caster)
        return True
    if op == "open" and arg is None:
        if _available_l6_plus_slot(caster) is None:
            raise ValueError(f"{caster.name} has no level 6+ spell slot to cast Guards and Wards.")
        if not _has_silver_rod_focus(session, caster):
            raise ValueError(f"{caster.name} needs a silver rod worth at least {MIN_SILVER_ROD_GP} GP.")
        st["pending"][caster.id] = {"other_effect": "dancing_lights"}
        return True
    if op == "effect" and arg is not None:
        eff_norm = arg.strip().lower()
        if eff_norm not in EXTRA_EFFECT_LIMITS:
            raise ValueError(
                f"Unsupported Guards and Wards extra effect: {arg!r} "
                f"(expected one of {tuple(EXTRA_EFFECT_LIMITS)})."
            )
        cur_pending = st["pending"].get(caster.id)
        if isinstance(cur_pending, dict):
            cur_pending["other_effect"] = eff_norm
        else:
            st["pending"][caster.id] = {"other_effect": eff_norm}
        return True
    if op == "cancel" and arg is None:
        st["pending"].pop(caster.id, None)
        return True
    if op == "cast":
        pending_entry = st["pending"].pop(caster.id, None)
        chosen_effect = arg.strip().lower() if arg is not None else _pending_effect(pending_entry)
        cast_guards_and_wards_in_world(session, caster, other_effect=chosen_effect)
        return True
    raise ValueError(f"Unsupported Guards and Wards op: {op!r}")


__all__ = [
    "STATE_KEY",
    "acquire_silver_rod_focus",
    "add_silver_rod",
    "carry_guards_and_wards_to_combat",
    "cast_guards_and_wards_in_world",
    "destroy_stairs_webs_in_world",
    "dispel_guards_and_wards_in_world",
    "disperse_stinking_cloud_in_world",
    "handle_action",
    "site_ward_status",
    "speak_password_in_world",
    "tick_effects",
    "utility_actions",
]
