"""Exploration/world runtime for Telepathic Bond (paid & Ritual, single clock, reload).

Source: Spell Descriptions → Telepathic Bond, rules/SRD_CC_v5.2.pdf, p. 168; see NOTICE.

Follows the exact #56 auto-discovery world loader contract:
- `utility_actions(session, units) -> list[WorldActionView]` (`verb="utility_spell"`)
- `handle_action(session, action_id, *, spell_id, caster, target, units) -> bool`
- `tick_effects(session, rounds) -> None`
- Persists active bond, members, planes, messages, and 1-hour expiry in `session.equipment_state['telepathic_bond']`.
"""
from __future__ import annotations

from typing import Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.spells_l4_l6.telepathic_bond import (
    DURATION_ROUNDS,
    MAX_PARTICIPANTS,
    RITUAL_CAST_ROUNDS,
    SPELL_ID,
    TELEPATHIC_SIGNALS,
    can_communicate_in_any_language,
)

_EQUIP_KEY = "telepathic_bond"
_PENDING_KEY = "telepathic_bond_pending"


def _has_prepared_spell(unit: Unit) -> bool:
    if SPELL_ID in unit.granted_abilities:
        return True
    sel = unit.spell_selection
    return sel is not None and SPELL_ID in (sel.prepared or [])


def _has_ritual_spell(unit: Unit) -> bool:
    """SRD 5.2 p. 78 (Ritual Adept): Wizards may cast Ritual spells from their spellbook unprepared."""
    if _has_prepared_spell(unit):
        return True
    sel = unit.spell_selection
    return (
        getattr(unit, "class_kit", "") == "wizard"
        and sel is not None
        and SPELL_ID in (sel.spellbook or [])
    )


def _has_spell(unit: Unit) -> bool:
    return _has_ritual_spell(unit)


def _store(session: Any) -> dict[str, Any]:
    eq = getattr(session, "equipment_state", None)
    if not isinstance(eq, dict):
        return {"bond": None}
    box = eq.get(_EQUIP_KEY)
    if not isinstance(box, dict):
        box = {"bond": None}
        eq[_EQUIP_KEY] = box
    return box


def cast_telepathic_bond_in_world(
    session: Any,
    caster: Unit,
    participants: list[Unit],
    *,
    ritual: bool = False,
    planes: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Cast Telepathic Bond in exploration (paid L5+ slot OR 10-min Ritual at 0 slot cost)."""
    if caster.dead or caster.hp <= 0:
        raise ValueError("Caster cannot cast Telepathic Bond right now.")
    if ritual:
        if not _has_ritual_spell(caster):
            raise ValueError("Caster cannot cast Telepathic Bond right now.")
    elif not _has_prepared_spell(caster):
        raise ValueError("Telepathic Bond must be prepared to cast with a spell slot.")
    unique: list[Unit] = []
    seen: set[str] = set()
    for p in participants:
        if p.id not in seen:
            seen.add(p.id)
            unique.append(p)
    if not unique:
        raise ValueError("Telepathic Bond requires at least one willing creature.")
    if len(unique) > MAX_PARTICIPANTS:
        raise ValueError(f"Telepathic Bond can link at most {MAX_PARTICIPANTS} willing creatures.")
    for p in unique:
        if p.controller != caster.controller or p.dead or p.hp <= 0:
            raise ValueError(f"{p.name} is not an eligible willing participant.")
    linked = [p for p in unique if can_communicate_in_any_language(p)]
    if not linked:
        raise ValueError("No selected creature can communicate in any language.")

    if not ritual:
        ranks = available_l4_l6_ranks(caster, 5)
        if not ranks:
            raise ValueError(f"{caster.name} has no level 5+ spell slot available.")
        spend_l4_l6_slot(caster, ranks[0])
        cast_rounds = 1
    else:
        cast_rounds = RITUAL_CAST_ROUNDS

    if callable(getattr(session, "_elapse", None)):
        session._elapse(cast_rounds)
    elif hasattr(session, "elapsed_rounds"):
        session.elapsed_rounds = int(session.elapsed_rounds) + cast_rounds
    now = int(getattr(session, "elapsed_rounds", 0))

    plane_map = {p.id: str((planes or {}).get(p.id, "material")).strip().lower() for p in linked}
    bond = {
        "active": True,
        "caster_id": caster.id,
        "ritual": bool(ritual),
        "member_ids": [p.id for p in linked],
        "planes": plane_map,
        "cast_round": now,
        "expires_round": now + DURATION_ROUNDS,
        "messages": [],
    }
    _store(session)["bond"] = bond
    if hasattr(session, "_note_learned"):
        mode = "Ritual (10 min, 0 slots)" if ritual else "Level 5+ slot"
        session._note_learned(
            f"{caster.name} casts Telepathic Bond ({mode}, 1 hour) linking {len(linked)} allies."
        )
    return bond


def send_world_telepathic_message(
    session: Any,
    sender_id: str,
    *,
    signal_id: str = "regroup",
) -> dict[str, Any]:
    """Send a preset message over the active world bond; same-plane members only, nonmembers excluded."""
    if signal_id not in TELEPATHIC_SIGNALS:
        raise ValueError(f"Unknown Telepathic Bond signal: {signal_id}")
    bond = _store(session).get("bond")
    now = int(getattr(session, "elapsed_rounds", 0))
    if not isinstance(bond, dict) or not bond.get("active") or now >= int(bond.get("expires_round", 0)):
        raise ValueError("No active Telepathic Bond.")
    members: list[str] = list(bond.get("member_ids", []))
    if sender_id not in members:
        raise ValueError("Nonmembers cannot send messages over Telepathic Bond.")
    planes: dict[str, str] = bond.get("planes", {})
    sender_plane = str(planes.get(sender_id, "material")).strip().lower()
    recipients = [
        mid for mid in members
        if mid != sender_id and str(planes.get(mid, "material")).strip().lower() == sender_plane
    ]
    entry = {
        "sender_id": sender_id,
        "signal_id": signal_id,
        "text": TELEPATHIC_SIGNALS[signal_id],
        "recipients": recipients,
        "round": now,
    }
    bond.setdefault("messages", []).append(entry)
    return entry


def set_member_plane(session: Any, member_id: str, plane: str) -> None:
    """Update a bonded member's current plane (cross-plane members receive no messages)."""
    bond = _store(session).get("bond")
    if isinstance(bond, dict) and bond.get("active"):
        bond.setdefault("planes", {})[member_id] = plane.strip().lower()


def tick_effects(session: Any, rounds: int) -> None:
    """Expire Telepathic Bond once 1 hour (600 rounds) has elapsed on the single world clock."""
    now = int(getattr(session, "elapsed_rounds", 0)) + max(0, int(rounds))
    box = _store(session)
    bond = box.get("bond")
    if isinstance(bond, dict) and bond.get("active") and now >= int(bond.get("expires_round", 0)):
        bond["active"] = False
        box["bond"] = None
        if hasattr(session, "_note_learned"):
            session._note_learned("Telepathic Bond's 1-hour duration has ended.")


def apply_telepathic_bond_to_combat(session: Any, game: Any) -> None:
    """Carry an active exploration Telepathic Bond into combat on the single world clock."""
    bond = _store(session).get("bond")
    if not isinstance(bond, dict) or not bond.get("active"):
        return
    now = int(getattr(session, "elapsed_rounds", 0))
    remaining = int(bond.get("expires_round", 0)) - now
    if remaining <= 0:
        return
    caster_id = str(bond.get("caster_id", ""))
    member_ids = list(bond.get("member_ids", []))
    planes = bond.get("planes", {}) if isinstance(bond.get("planes"), dict) else {}
    bond_id = f"{SPELL_ID}:{caster_id}"
    for uid in member_ids:
        unit = game.units.get(uid)
        if unit is None or unit.dead or unit.hp <= 0:
            continue
        unit.spell_modifiers[SPELL_ID] = {
            "active": True,
            "bond_id": bond_id,
            "caster_id": caster_id,
            "member_ids": list(member_ids),
            "rounds_left": remaining,
            "plane": str(planes.get(uid, "material")).strip().lower(),
            "inbox": [],
        }


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Telepathic Bond paid/Ritual/signal/cancel actions (`verb='utility_spell'`)."""
    eq = getattr(session, "equipment_state", None)
    pending = eq.get(_PENDING_KEY) if isinstance(eq, dict) else None
    rows: list[WorldActionView] = []
    if isinstance(pending, dict) and pending.get("caster_id") in units:
        cid = str(pending["caster_id"])
        caster = units[cid]
        is_prepared = _has_prepared_spell(caster)
        has_slot = bool(available_l4_l6_ranks(caster, 5))
        paid_ok = is_prepared and has_slot
        paid_reason = None if paid_ok else (
            "Must prepare Telepathic Bond to cast with a spell slot."
            if not is_prepared
            else "Requires a level 5+ spell slot."
        )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{cid}:paid",
                label=f"Cast Telepathic Bond ({caster.name}, Level 5+ slot, 1h)",
                verb="utility_spell",
                enabled=paid_ok,
                reason=paid_reason,
            )
        )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{cid}:ritual",
                label=f"Cast Telepathic Bond as Ritual ({caster.name}, 10 min, 0 slots)",
                verb="utility_spell",
                enabled=_has_ritual_spell(caster),
            )
        )
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{cid}:cancel",
                label="Cancel Telepathic Bond",
                verb="utility_spell",
                enabled=True,
            )
        )
        return rows

    bond = _store(session).get("bond")
    now = int(getattr(session, "elapsed_rounds", 0))
    bond_active = (
        isinstance(bond, dict)
        and bool(bond.get("active"))
        and now < int(bond.get("expires_round", 0))
    )
    bonded_members = set(bond.get("member_ids", [])) if bond_active else set()
    for unit in units.values():
        if unit.dead or unit.hp <= 0:
            continue
        if bond_active and unit.id in bonded_members:
            for sig_id, sig_text in TELEPATHIC_SIGNALS.items():
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{unit.id}:signal:{sig_id}",
                        label=f"Telepathic Bond Signal ({unit.name}): {sig_text}",
                        verb="utility_spell",
                        enabled=True,
                    )
                )
        if _has_ritual_spell(unit):
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{unit.id}:open",
                    label=f"Cast Telepathic Bond ({unit.name}, Action or Ritual)",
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
    """Handle `spell-w5:telepathic_bond:<caster>:open|cancel|paid|ritual|signal:<id>`."""
    del target
    if spell_id != SPELL_ID or caster is None:
        return False
    parts = action_id.split(":")
    sub = parts[3] if len(parts) >= 4 else "open"
    eq = getattr(session, "equipment_state", None)

    if sub == "open":
        if isinstance(eq, dict):
            eq[_PENDING_KEY] = {"caster_id": caster.id}
        return True

    if sub == "cancel":
        if isinstance(eq, dict):
            eq.pop(_PENDING_KEY, None)
        return True

    if sub == "signal":
        sig = parts[4] if len(parts) >= 5 else "regroup"
        send_world_telepathic_message(session, caster.id, signal_id=sig)
        return True

    if isinstance(eq, dict):
        eq.pop(_PENDING_KEY, None)
    party = [u for u in units.values() if u.controller == caster.controller and u.hp > 0 and not u.dead]
    if sub == "ritual":
        cast_telepathic_bond_in_world(session, caster, party[:MAX_PARTICIPANTS], ritual=True)
        return True
    if sub == "paid":
        cast_telepathic_bond_in_world(session, caster, party[:MAX_PARTICIPANTS], ritual=False)
        return True
    return False
