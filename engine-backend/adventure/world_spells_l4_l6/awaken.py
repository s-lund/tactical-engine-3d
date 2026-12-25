"""Exploration/world runtime for Awaken (permanent awakened creature + 30-day Charmed clock).

Source: Spell Descriptions -> Awaken, rules/SRD_CC_v5.2.pdf, pp. 111-112;
docs/c5-l4-l6-spell-adaptations.md (A1 + A4). See NOTICE.

Follows the #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]`
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `tick_effects(session, rounds) -> None`
"""
from __future__ import annotations

from typing import Any

from models import Unit, WorldActionView
from srd.spells_l4_l6.awaken import (
    AGATE_MIN_GP,
    AWAKENED_INT,
    CAST_TIME_ROUNDS,
    CHARM_DURATION_ROUNDS,
    SPELL_ID,
    AwakenTarget,
    validate_awaken_target,
)

AGATE_INVENTORY_KEYS: tuple[str, ...] = ("awaken_agate", "agate_1000gp")
_PENDING_KEY = "awaken_pending"
_TARGETS_KEY = "awaken_targets"


def _lowest_l5_plus_slot(unit: Unit) -> int | None:
    for rank in (5, 6):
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


def _session_location(session: Any) -> str:
    return str(getattr(session, "location_id", "") or getattr(session, "location", "") or "wilds")


def _world_can_afford_agate(session: Any) -> tuple[bool, str | None]:
    if hasattr(session, "_w5_gp_afford"):
        ok, reason, _ = session._w5_gp_afford(AGATE_MIN_GP, f"{AGATE_MIN_GP:,} GP agate")
        return ok, reason
    cur = int(getattr(session, "currency", 0))
    if cur >= AGATE_MIN_GP:
        return True, None
    return False, f"Requires {AGATE_MIN_GP:,} GP to acquire an agate for Awaken."


def _world_spend_agate_gp(session: Any) -> None:
    if hasattr(session, "_w5_gp_spend"):
        session._w5_gp_spend(AGATE_MIN_GP, f"{AGATE_MIN_GP:,} GP agate")
        return
    ok, reason = _world_can_afford_agate(session)
    if not ok:
        raise ValueError(reason or f"Requires {AGATE_MIN_GP:,} GP.")
    session.currency = int(getattr(session, "currency", 0)) - AGATE_MIN_GP


def add_agate_component(caster: Unit, value_gp: int) -> None:
    """Add an agate gemstone (valued in GP) to caster's spell components."""
    bag = caster.spell_modifiers.setdefault("awaken_agates", {"values_gp": []})
    bag.setdefault("values_gp", []).append(int(value_gp))


def acquire_agate_component(session: Any, caster: Unit) -> str:
    """Acquire a 1,000+ GP agate via real party currency and store it in real session.inventory (A4)."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot acquire an Awaken agate right now.")
    ok, reason = _world_can_afford_agate(session)
    if not ok:
        raise ValueError(reason or f"Requires {AGATE_MIN_GP:,} GP.")
    _world_spend_agate_gp(session)
    world_inv = getattr(session, "inventory", None)
    if isinstance(world_inv, dict):
        world_inv["awaken_agate"] = int(world_inv.get("awaken_agate", 0)) + 1
    else:
        add_agate_component(caster, AGATE_MIN_GP)
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} acquires a {AGATE_MIN_GP:,} GP agate for Awaken."
        )
    return "awaken_agate"


def _find_eligible_agate_index(caster: Unit) -> int | None:
    bag = caster.spell_modifiers.get("awaken_agates")
    agates = bag.get("values_gp", []) if isinstance(bag, dict) else []
    if not isinstance(agates, list):
        return None
    best_idx: int | None = None
    best_val: int | None = None
    for idx, val in enumerate(agates):
        gp = int(val)
        if gp >= AGATE_MIN_GP and (best_val is None or gp < best_val):
            best_idx, best_val = idx, gp
    return best_idx


def _find_world_inventory_agate_key(session: Any) -> str | None:
    world_inv = getattr(session, "inventory", None)
    if not isinstance(world_inv, dict):
        return None
    for key in AGATE_INVENTORY_KEYS:
        if int(world_inv.get(key, 0)) > 0:
            return key
    return None


def _has_eligible_agate(session: Any, caster: Unit) -> bool:
    return (
        _find_eligible_agate_index(caster) is not None
        or _find_world_inventory_agate_key(session) is not None
    )


def _consume_eligible_agate(session: Any, caster: Unit) -> int:
    idx = _find_eligible_agate_index(caster)
    if idx is not None:
        return int(caster.spell_modifiers["awaken_agates"]["values_gp"].pop(idx))
    wkey = _find_world_inventory_agate_key(session)
    if wkey is not None:
        world_inv = session.inventory
        rem = int(world_inv.get(wkey, 0)) - 1
        if rem > 0:
            world_inv[wkey] = rem
        else:
            world_inv.pop(wkey, None)
        return AGATE_MIN_GP
    raise ValueError(f"Awaken requires a consumed agate worth at least {AGATE_MIN_GP:,} GP.")


def register_awaken_target(session: Any, target: AwakenTarget) -> dict[str, Any]:
    """Register an authored Beast/Plant creature target at the current location."""
    eq = getattr(session, "equipment_state", None)
    if not isinstance(eq, dict):
        raise ValueError("World session does not support equipment_state.")
    targets = eq.setdefault(_TARGETS_KEY, {})
    row = {
        "target_id": target.target_id,
        "name": target.name,
        "kind": target.kind,
        "size": target.size,
        "intelligence": target.intelligence,
        "location_id": _session_location(session),
    }
    targets[target.target_id] = row
    return row


def cast_awaken(
    session: Any,
    caster: Unit,
    target: AwakenTarget,
    *,
    language: str | None = None,
) -> dict[str, Any]:
    """Cast Awaken (8h, L5+ slot, consumes 1,000+ GP agate); persists permanent traits + 30d Charmed."""
    if caster.dead or caster.hp <= 0 or not _has_spell(caster):
        raise ValueError("Caster cannot cast Awaken right now.")
    traits = validate_awaken_target(target)

    known_langs = [lang.lower() for lang in (caster.languages or ["common"])]
    chosen_lang = (language or known_langs[0]).strip().lower()
    if chosen_lang not in known_langs:
        raise ValueError(f"{caster.name} does not know the language '{chosen_lang}'.")

    if not _has_eligible_agate(session, caster):
        raise ValueError(f"Awaken requires a consumed agate worth at least {AGATE_MIN_GP:,} GP.")

    rank = _lowest_l5_plus_slot(caster)
    if rank is None:
        raise ValueError(f"{caster.name} has no level 5+ spell slot for Awaken.")

    # Atomic spend only after target, language, agate, and slot checks all pass.
    _spend_slot(caster, rank)
    consumed_gp = _consume_eligible_agate(session, caster)

    # Advance single backend clock by 8 hours (4,800 rounds) via session._elapse (SRD p. 111).
    if hasattr(session, "_elapse"):
        session._elapse(CAST_TIME_ROUNDS)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds = int(session.elapsed_rounds) + CAST_TIME_ROUNDS
    now = int(getattr(session, "elapsed_rounds", 0))
    loc_id = _session_location(session)

    record: dict[str, Any] = {
        "target_id": target.target_id,
        "name": target.name,
        "location_id": loc_id,
        "awakened": True,
        "intelligence": AWAKENED_INT,
        "language": chosen_lang,
        "creature_type": traits["creature_type"],
        "size": traits["size"],
        "stat_block": traits["stat_block"],
        "human_senses": traits["human_senses"],
        "from_natural_plant": traits["from_natural_plant"],
        "caster_id": caster.id,
        "consumed_agate_gp": consumed_gp,
        "cast_round": now,
        "charmed": True,
        "charmed_until_round": now + CHARM_DURATION_ROUNDS,
        "attitude": "friendly",
        "charm_end_reason": None,
    }
    store: dict[str, dict[str, Any]] = caster.spell_modifiers.setdefault("awakened_creatures", {})
    store[target.target_id] = record
    if hasattr(session, "_note_learned"):
        session._note_learned(
            f"{caster.name} completes the 8-hour Awaken ritual (consumed {consumed_gp:,} GP agate): "
            f"{target.name} gains Intelligence 10, speaks {chosen_lang.title()}, and is Charmed for 30 days."
        )
    return record


def damage_awakened_creature(
    session: Any,
    caster: Unit,
    target_id: str,
    *,
    by_caster_or_ally: bool = True,
) -> dict[str, Any]:
    """Damage by caster or allies ends Charmed early WITHOUT undoing the permanent awakening."""
    store = caster.spell_modifiers.get("awakened_creatures", {})
    if not isinstance(store, dict) or target_id not in store:
        raise ValueError(f"Awakened creature {target_id} not found.")
    rec = store[target_id]
    if by_caster_or_ally and rec.get("charmed"):
        rec["charmed"] = False
        rec["attitude"] = "hostile"
        rec["charm_end_reason"] = "damaged_by_caster_or_ally"
        if hasattr(session, "_note_learned"):
            session._note_learned(
                f"{rec['name']} is no longer Charmed after taking damage from {caster.name}'s party "
                f"(permanent awakening remains intact)."
            )
    return rec


def tick_effects(session: Any, rounds: int) -> None:
    """Expire 30-day Charmed condition on the single world clock while preserving permanent awakening."""
    del rounds
    now = int(getattr(session, "elapsed_rounds", 0))
    units_fn = getattr(session, "_resource_units", None)
    units = units_fn() if callable(units_fn) else {}
    for unit in units.values():
        store = unit.spell_modifiers.get("awakened_creatures")
        if not isinstance(store, dict):
            continue
        for rec in store.values():
            if not isinstance(rec, dict) or not rec.get("charmed"):
                continue
            until = int(rec.get("charmed_until_round", 0))
            if now >= until:
                rec["charmed"] = False
                rec["attitude"] = "indifferent"
                rec["charm_end_reason"] = "30_day_duration_expired"
                if hasattr(session, "_note_learned"):
                    session._note_learned(
                        f"Awaken's 30-day Charmed condition on {rec['name']} has ended; "
                        f"its awakened intellect and language remain."
                    )


def _unique_natural_plant_id(caster: Unit, loc_id: str, form: str) -> str:
    store = caster.spell_modifiers.get("awakened_creatures")
    base = f"natural_plant:{loc_id}:{form}"
    if not isinstance(store, dict) or base not in store:
        return base
    seq = 2
    while f"{base}#{seq}" in store:
        seq += 1
    return f"{base}#{seq}"


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Awaken acquisition, confirm/cancel submenu, and target/form/language choices."""
    rows: list[WorldActionView] = []
    eq = getattr(session, "equipment_state", None)
    pending = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None
    loc_id = _session_location(session)
    registered_targets = eq.get(_TARGETS_KEY) if isinstance(eq, dict) else None

    for unit in units.values():
        if unit.dead or unit.hp <= 0 or not _has_spell(unit):
            continue
        rank = _lowest_l5_plus_slot(unit)
        has_agate = _has_eligible_agate(session, unit)

        if not has_agate:
            can_buy, buy_reason = _world_can_afford_agate(session)
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:acquire_agate",
                    label=f"Acquire Awaken Agate ({AGATE_MIN_GP:,} GP, {unit.name})",
                    verb="utility_spell",
                    enabled=can_buy,
                    reason=buy_reason,
                )
            )

        is_open = isinstance(pending, dict) and pending.get("caster_id") == unit.id
        if is_open:
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:cancel",
                    label=f"Cancel Awaken ({unit.name})",
                    verb="utility_spell",
                    enabled=True,
                )
            )
            langs = [lang.lower() for lang in (unit.languages or ["common"])]
            can_cast = rank is not None and has_agate
            cast_reason = None
            if rank is None:
                cast_reason = "Requires a level 5+ spell slot."
            elif not has_agate:
                cast_reason = f"Requires a consumed agate worth {AGATE_MIN_GP:,}+ GP."
            for lang in langs:
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:cast:shrub:{lang}",
                        label=f"Confirm Awaken: Shrub ({lang.title()}, 8h, {unit.name})",
                        verb="utility_spell",
                        enabled=can_cast,
                        reason=cast_reason,
                    )
                )
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:cast:tree:{lang}",
                        label=f"Confirm Awaken: Tree ({lang.title()}, 8h, {unit.name})",
                        verb="utility_spell",
                        enabled=can_cast,
                        reason=cast_reason,
                    )
                )
            if isinstance(registered_targets, dict):
                for tid, trow in sorted(registered_targets.items()):
                    if not isinstance(trow, dict) or trow.get("location_id") != loc_id:
                        continue
                    for lang in langs:
                        rows.append(
                            WorldActionView(
                                id=f"spell-w5:{SPELL_ID}:{unit.id}:cast:target:{tid}:{lang}",
                                label=f"Confirm Awaken: {trow['name']} ({lang.title()}, 8h, {unit.name})",
                                verb="utility_spell",
                                enabled=can_cast,
                                reason=cast_reason,
                            )
                        )
            continue

        enabled = rank is not None and has_agate
        reason = None
        if rank is None:
            reason = "Requires a level 5+ spell slot."
        elif not has_agate:
            reason = f"Requires a consumed agate worth {AGATE_MIN_GP:,}+ GP."
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{unit.id}:open",
                label=f"Prepare Awaken ({unit.name}, 8 hours, 1,000 GP agate)",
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
    """Handle `spell-w5:awaken:<caster_id>[:acquire_agate|open|cancel|cast:...]`."""
    del units
    if spell_id != SPELL_ID or caster is None:
        return False
    parts = action_id.split(":")
    eq = getattr(session, "equipment_state", None)
    loc_id = _session_location(session)

    if len(parts) >= 4:
        sub = parts[3]
        if sub == "acquire_agate":
            acquire_agate_component(session, caster)
            return True
        if sub == "open":
            if isinstance(eq, dict):
                eq[_PENDING_KEY] = {"caster_id": caster.id, "location_id": loc_id}
            if hasattr(session, "_note_learned"):
                session._note_learned(
                    f"{caster.name} prepares Awaken: choose a Shrub, Tree, or eligible creature and language, or cancel."
                )
            return True
        if sub == "cancel":
            if isinstance(eq, dict):
                eq.pop(_PENDING_KEY, None)
            if hasattr(session, "_note_learned"):
                session._note_learned(f"{caster.name} cancels Awaken without spending any resources.")
            return True
        if sub == "cast" and len(parts) >= 5:
            mode = parts[4]
            if mode in {"shrub", "tree"}:
                lang = parts[5] if len(parts) >= 6 else None
                size = "small" if mode == "shrub" else "huge"
                label = "Awakened Shrub" if mode == "shrub" else "Awakened Tree"
                awaken_target = AwakenTarget(
                    target_id=_unique_natural_plant_id(caster, loc_id, mode),
                    name=label,
                    kind="natural_plant",
                    size=size,
                    intelligence=None,
                )
                cast_awaken(session, caster, awaken_target, language=lang)
                if isinstance(eq, dict):
                    eq.pop(_PENDING_KEY, None)
                return True
            if mode == "target" and len(parts) >= 6:
                tid = parts[5]
                lang = parts[6] if len(parts) >= 7 else None
                targets = eq.get(_TARGETS_KEY) if isinstance(eq, dict) else None
                trow = targets.get(tid) if isinstance(targets, dict) else None
                if not isinstance(trow, dict):
                    raise ValueError(f"Unknown Awaken target: {tid}")
                awaken_target = AwakenTarget(
                    target_id=str(trow["target_id"]),
                    name=str(trow["name"]),
                    kind=str(trow["kind"]),
                    size=str(trow.get("size", "medium")),
                    intelligence=trow.get("intelligence"),
                )
                cast_awaken(session, caster, awaken_target, language=lang)
                if isinstance(eq, dict):
                    eq.pop(_PENDING_KEY, None)
                return True
            return False

    # Backwards-compatible direct 3-part `spell-w5:awaken:<caster_id>` cast
    if target is not None:
        awaken_target = AwakenTarget(
            target_id=target.id,
            name=target.name,
            kind=str(getattr(target, "creature_type", "beast") or "beast"),
            size=str(getattr(target, "size", "medium") or "medium"),
            intelligence=target.intelligence,
        )
    else:
        awaken_target = AwakenTarget(
            target_id=_unique_natural_plant_id(caster, loc_id, "shrub"),
            name="Awakened Shrub",
            kind="natural_plant",
            size="small",
            intelligence=None,
        )
    cast_awaken(session, caster, awaken_target)
    return True
