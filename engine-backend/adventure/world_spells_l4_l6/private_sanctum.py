"""WorldSession exploration consumer for Private Sanctum (Level 4 Abjuration, Wizard).

Canonical source: Spell Descriptions → Private Sanctum (p. 156),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1, A4).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterable

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.private_sanctum import (
    ALL_PROTECTIONS,
    PRIVATE_SANCTUM_CASTING_ROUNDS,
    PRIVATE_SANCTUM_DURATION_ROUNDS,
    PRIVATE_SANCTUM_PERMANENCE_DAYS,
    PROTECTION_LABELS,
    BoundaryQueryKind,
    PrivateSanctumState,
    blocks_boundary,
    max_sanctum_side_feet,
    validate_sanctum_cast,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession

SANCTUM_STORE_KEY = "private_sanctums"
SANCTUM_PENDING_KEY = "private_sanctum_pending"
SANCTUM_SIZE_CHOICES: tuple[int, ...] = (5, 20, 50, 100, 200, 300)

# Preset protection bundles exposed as clean backend-supported menu actions.
SANCTUM_PRESETS: dict[str, tuple[str, tuple[str, ...]]] = {
    "full": ("Full Ward (all 6 protections)", ALL_PROTECTIONS),
    "stealth": ("Silence & Fog (sound + vision/Darkvision)", ("sound_barrier", "vision_barrier")),
    "anti_divination": (
        "Anti-Divination (sensors + targeting)",
        ("block_divination_sensors", "block_divination_targeting"),
    ),
    "anti_travel": (
        "Dimensional Lock (teleportation + planar travel)",
        ("block_teleportation", "block_planar_travel"),
    ),
}


def _unit_has_private_sanctum(unit: Unit) -> bool:
    if "private_sanctum" in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    return sel is not None and "private_sanctum" in (sel.prepared or [])


def _sanctum_store(session: WorldSession) -> dict[str, dict[str, Any]]:
    raw = session.equipment_state.get(SANCTUM_STORE_KEY)
    if not isinstance(raw, dict):
        raw = {}
        session.equipment_state[SANCTUM_STORE_KEY] = raw
    return raw


def active_sanctum(session: WorldSession, location_id: str | None = None) -> PrivateSanctumState | None:
    """Return active PrivateSanctumState at `location_id` (or current location), or None."""
    loc_id = location_id or getattr(session, "location_id", "")
    raw = session.equipment_state.get(SANCTUM_STORE_KEY)
    if not isinstance(raw, dict) or loc_id not in raw:
        return None
    sanctum = PrivateSanctumState.from_dict(raw[loc_id])
    if not sanctum.permanent and sanctum.expires_round is not None:
        if session.elapsed_rounds >= sanctum.expires_round:
            return None
    return sanctum


def sanctum_blocks(
    session: Any,
    query: BoundaryQueryKind,
    *,
    location_id: str | None = None,
    crosses_boundary: bool = True,
    target_inside: bool = True,
) -> bool:
    """Return True iff an active Private Sanctum at `location_id` blocks `query`."""
    if session is None or not hasattr(session, "equipment_state"):
        return False
    ward = active_sanctum(session, location_id=location_id)
    if ward is None:
        return False
    return blocks_boundary(
        ward,
        query,
        crosses_boundary=crosses_boundary,
        target_inside=target_inside,
        current_round=int(getattr(session, "elapsed_rounds", 0)),
    )


def dispel_private_sanctum(session: WorldSession, location_id: str | None = None) -> bool:
    """Remove a Private Sanctum (including permanent wards) when dispelled."""
    loc_id = location_id or getattr(session, "location_id", "")
    store = _sanctum_store(session)
    if loc_id in store:
        store.pop(loc_id)
        return True
    return False


def cast_private_sanctum(
    session: WorldSession,
    caster: Unit,
    *,
    protections: Iterable[str],
    side_feet: int = 100,
    slot_level: int | None = None,
    distance_feet: int = 0,
    location_id: str | None = None,
) -> PrivateSanctumState:
    """Validate and cast Private Sanctum atomically on the single campaign world clock."""
    if not _unit_has_private_sanctum(caster):
        raise ValueError(f"{caster.name} does not have Private Sanctum prepared.")
    ranks = available_l4_l6_ranks(caster, 4)
    if not ranks:
        raise ValueError("No level 4+ spell slots remaining.")
    if slot_level is None:
        chosen_rank = next((r for r in ranks if max_sanctum_side_feet(r) >= side_feet), ranks[0])
    else:
        if slot_level not in ranks:
            raise ValueError(f"No level {slot_level} spell slot available.")
        chosen_rank = slot_level

    selected = validate_sanctum_cast(
        slot_level=chosen_rank,
        side_feet=side_feet,
        protections=protections,
        distance_feet=distance_feet,
    )

    # Spend chosen slot explicitly (never double-spend), honoring Boon of Spell Recall on L4.
    from srd.epic_boons import spend_cast_spell_slot
    ps_rng = getattr(session, "rng", None) or getattr(getattr(session, "dice", None), "rng", None)
    if ps_rng is None:
        import random
        ps_rng = random.Random()
    spend_cast_spell_slot(
        caster, chosen_rank, ps_rng,
        log_fn=(session._note_learned if hasattr(session, "_note_learned") else None),
    )

    loc_id = location_id or getattr(session, "location_id", "")
    # Read before the casting time passes: yesterday's ward may lapse during it, but its streak counts.
    earlier = _sanctum_store(session).get(loc_id)
    if hasattr(session, "_elapse"):
        session._elapse(PRIVATE_SANCTUM_CASTING_ROUNDS)  # Running effects age during the casting.
    else:
        session.elapsed_rounds += PRIVATE_SANCTUM_CASTING_ROUNDS
    current_day = session.elapsed_rounds // PRIVATE_SANCTUM_DURATION_ROUNDS
    store = _sanctum_store(session)
    prev = PrivateSanctumState.from_dict(earlier) if earlier else None

    if prev is not None and prev.permanent:
        consecutive_days = prev.consecutive_days
        permanent = True
    elif prev is not None and current_day == prev.last_cast_day:
        consecutive_days = prev.consecutive_days
        permanent = consecutive_days >= PRIVATE_SANCTUM_PERMANENCE_DAYS
    elif prev is not None and current_day == prev.last_cast_day + 1:
        consecutive_days = prev.consecutive_days + 1
        permanent = consecutive_days >= PRIVATE_SANCTUM_PERMANENCE_DAYS
    else:
        consecutive_days = 1
        permanent = False

    expires_round = None if permanent else session.elapsed_rounds + PRIVATE_SANCTUM_DURATION_ROUNDS
    sanctum = PrivateSanctumState(
        location_id=loc_id,
        caster_id=caster.id,
        slot_level=chosen_rank,
        side_feet=side_feet,
        protections=selected,
        cast_round=session.elapsed_rounds,
        expires_round=expires_round,
        consecutive_days=consecutive_days,
        last_cast_day=current_day,
        permanent=permanent,
    )
    store[loc_id] = sanctum.to_dict()
    dur_text = "permanent until dispelled (365-day streak)" if permanent else "24 hours"
    session._note_learned(
        f"{caster.name} casts Private Sanctum (L{chosen_rank}, {side_feet}-ft Cube, 10 min, {dur_text}): "
        f"{len(selected)} protection(s) active at {session.ir.location(loc_id).name}."
    )
    return sanctum


def utility_actions(session: WorldSession, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Private Sanctum open/configure/dispel actions without showing an idle Cancel button."""
    rows: list[WorldActionView] = []
    pending = session.equipment_state.get(SANCTUM_PENDING_KEY)
    if isinstance(pending, dict):
        caster_id = str(pending.get("caster_id", ""))
        caster = units.get(caster_id)
        if caster is not None and not caster.dead and caster.hp > 0:
            ranks = available_l4_l6_ranks(caster, 4)
            selected_slot = int(pending.get("slot_level") or (ranks[0] if ranks else 4))
            if ranks and selected_slot not in ranks:
                selected_slot = ranks[0]
            max_side = max_sanctum_side_feet(selected_slot) if selected_slot in (4, 5, 6) else 100
            selected_side = min(int(pending.get("side_feet") or 100), max_side)
            chosen_prots = list(pending.get("protections") or [])
            chosen_set = set(chosen_prots)

            for pkey in ALL_PROTECTIONS:
                state_tag = "ON" if pkey in chosen_set else "OFF"
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:private_sanctum:{caster_id}:toggle:{pkey}",
                        label=f"[{state_tag}] {PROTECTION_LABELS[pkey]}",
                        verb="utility_spell",
                        enabled=True,
                        reason=None,
                    )
                )
            for sz in SANCTUM_SIZE_CHOICES:
                if sz <= max_side:
                    mark = " *" if sz == selected_side else ""
                    rows.append(
                        WorldActionView(
                            id=f"spell-w5:private_sanctum:{caster_id}:size:{sz}",
                            label=f"Set Cube Size: {sz} ft{mark}",
                            verb="utility_spell",
                            enabled=True,
                            reason=None,
                        )
                    )
            for rk in ranks:
                mark = " *" if rk == selected_slot else ""
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:private_sanctum:{caster_id}:slot:{rk}",
                        label=f"Use Level {rk} Slot (max {max_sanctum_side_feet(rk)} ft){mark}",
                        verb="utility_spell",
                        enabled=True,
                        reason=None,
                    )
                )
            for preset_key, (preset_label, _prots) in SANCTUM_PRESETS.items():
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:private_sanctum:{caster_id}:{preset_key}",
                        label=f"Quick Cast — {preset_label} ({selected_side} ft, L{selected_slot})",
                        verb="utility_spell",
                        enabled=bool(ranks),
                        reason=None if ranks else "No level 4+ spell slots remaining.",
                    )
                )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:private_sanctum:{caster_id}:confirm",
                    label=(
                        f"Confirm Private Sanctum ({caster.name}, L{selected_slot}, "
                        f"{selected_side}-ft Cube, {len(chosen_prots)} protections)"
                    ),
                    verb="utility_spell",
                    enabled=bool(ranks),
                    reason=None if ranks else "No level 4+ spell slots remaining.",
                )
            )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:private_sanctum:{caster_id}:cancel",
                    label=f"Cancel Private Sanctum ({caster.name}, no spend)",
                    verb="utility_spell",
                    enabled=True,
                    reason=None,
                )
            )
            return rows

    current_ward = active_sanctum(session)
    for caster in units.values():
        if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
            continue
        if not _unit_has_private_sanctum(caster):
            continue
        ranks = available_l4_l6_ranks(caster, 4)
        reason = None if ranks else "No level 4+ spell slots remaining."
        slot_lbl = f"L{ranks[0]}+ slot" if ranks else "L4+ slot"
        rows.append(
            WorldActionView(
                id=f"spell-w5:private_sanctum:{caster.id}:open",
                label=f"Cast Private Sanctum ({caster.name}, {slot_lbl}, 10 min)",
                verb="utility_spell",
                enabled=reason is None,
                reason=reason,
            )
        )
        if current_ward is not None:
            rows.append(
                WorldActionView(
                    id=f"spell-w5:private_sanctum:{caster.id}:dispel",
                    label=f"Dispel Private Sanctum at {session.ir.location(current_ward.location_id).name} ({caster.name})",
                    verb="utility_spell",
                    enabled=True,
                    reason=None,
                )
            )
    return rows


def handle_action(
    session: WorldSession,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit,
    target: Any,
    units: dict[str, Unit],
) -> bool:
    """Resolve `spell-w5:private_sanctum:<caster>:<open|toggle|size|slot|confirm|dispel|cancel|preset>[:...]`."""
    del target, units
    if spell_id != "private_sanctum":
        return False
    parts = action_id.split(":")
    if len(parts) < 4 or not parts[3]:
        raise ValueError("Choose a Private Sanctum action.")
    choice = parts[3]

    if choice == "open":
        ranks = available_l4_l6_ranks(caster, 4)
        if not ranks:
            raise ValueError("No level 4+ spell slots remaining.")
        session.equipment_state[SANCTUM_PENDING_KEY] = {
            "caster_id": caster.id,
            "protections": list(ALL_PROTECTIONS),
            "side_feet": 100,
            "slot_level": ranks[0],
        }
        return True

    if choice == "cancel":
        session.equipment_state.pop(SANCTUM_PENDING_KEY, None)
        session._note_learned(f"{caster.name} cancels Private Sanctum; no spell slot spent.")
        return True

    if choice == "dispel":
        removed = dispel_private_sanctum(session)
        if not removed:
            raise ValueError("No active Private Sanctum at this location to dispel.")
        session._note_learned(f"{caster.name} dispels the Private Sanctum at {session._location().name}.")
        return True

    if choice == "toggle":
        pending = session.equipment_state.get(SANCTUM_PENDING_KEY)
        if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
            raise ValueError("Open Private Sanctum configuration before toggling protections.")
        pkey = parts[4] if len(parts) >= 5 else ""
        if pkey not in ALL_PROTECTIONS:
            raise ValueError(f"Unknown Private Sanctum protection: {pkey!r}.")
        prots = list(pending.get("protections") or [])
        if pkey in prots:
            prots.remove(pkey)
        else:
            prots.append(pkey)
        pending["protections"] = prots
        return True

    if choice == "size":
        pending = session.equipment_state.get(SANCTUM_PENDING_KEY)
        if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
            raise ValueError("Open Private Sanctum configuration before choosing cube size.")
        side_feet = int(parts[4]) if len(parts) >= 5 and parts[4] else 100
        slot_level = int(pending.get("slot_level") or 4)
        validate_sanctum_cast(slot_level=slot_level, side_feet=side_feet, protections=())
        pending["side_feet"] = side_feet
        return True

    if choice == "slot":
        pending = session.equipment_state.get(SANCTUM_PENDING_KEY)
        if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
            raise ValueError("Open Private Sanctum configuration before choosing a spell slot.")
        slot_level = int(parts[4]) if len(parts) >= 5 and parts[4] else 4
        ranks = available_l4_l6_ranks(caster, 4)
        if slot_level not in ranks:
            raise ValueError(f"No level {slot_level} spell slot available.")
        pending["slot_level"] = slot_level
        pending["side_feet"] = min(int(pending.get("side_feet") or 100), max_sanctum_side_feet(slot_level))
        return True

    if choice == "confirm":
        pending = session.equipment_state.get(SANCTUM_PENDING_KEY)
        if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
            raise ValueError("No Private Sanctum configuration is open.")
        cast_private_sanctum(
            session,
            caster,
            protections=tuple(pending.get("protections") or ()),
            side_feet=int(pending.get("side_feet") or 100),
            slot_level=int(pending.get("slot_level") or 4),
        )
        session.equipment_state.pop(SANCTUM_PENDING_KEY, None)
        return True

    pending = session.equipment_state.get(SANCTUM_PENDING_KEY)
    if choice in SANCTUM_PRESETS:
        protections = SANCTUM_PRESETS[choice][1]
    else:
        protections = tuple(p for p in choice.split(",") if p)
    default_side = int(pending.get("side_feet") or 100) if isinstance(pending, dict) else 100
    default_slot = int(pending["slot_level"]) if isinstance(pending, dict) and pending.get("slot_level") else None
    side_feet = int(parts[4]) if len(parts) >= 5 and parts[4] else default_side
    slot_level = int(parts[5]) if len(parts) >= 6 and parts[5] else default_slot
    cast_private_sanctum(
        session,
        caster,
        protections=protections,
        side_feet=side_feet,
        slot_level=slot_level,
    )
    session.equipment_state.pop(SANCTUM_PENDING_KEY, None)
    return True


def tick_effects(session: WorldSession, rounds: int) -> None:
    """Expire non-permanent Private Sanctum wards whose 24-hour world-clock deadline passed."""
    if rounds <= 0:
        return
    raw = session.equipment_state.get(SANCTUM_STORE_KEY)
    if not isinstance(raw, dict):
        return
    new_round = session.elapsed_rounds + rounds
    expired = [
        loc_id
        for loc_id, entry in raw.items()
        if isinstance(entry, dict)
        and not entry.get("permanent", False)
        and entry.get("expires_round") is not None
        and int(entry["expires_round"]) <= new_round
    ]
    for loc_id in expired:
        raw.pop(loc_id, None)


__all__ = [
    "SANCTUM_PENDING_KEY",
    "SANCTUM_PRESETS",
    "SANCTUM_SIZE_CHOICES",
    "SANCTUM_STORE_KEY",
    "active_sanctum",
    "blocks_boundary",
    "cast_private_sanctum",
    "dispel_private_sanctum",
    "handle_action",
    "sanctum_blocks",
    "tick_effects",
    "utility_actions",
]
