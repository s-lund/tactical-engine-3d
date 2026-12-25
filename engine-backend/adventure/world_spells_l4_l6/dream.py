"""Dream (Level 5 Illusion) — exploration world consumer (TKT-86).

Canonical source: Spell Descriptions -> Dream (p. 126),
Spellcasting -> Longer Casting Times (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptations A1 + A2 in docs/c5-l4-l6-spell-adaptations.md; attribution in NOTICE.
"""
from __future__ import annotations

from typing import Any

from models import Unit, WorldActionView
from srd.abilities import unit_spell_save_dc
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.dice import Dice, ability_modifier
from srd.spells_l4_l6.dream import (
    DREAM_CAST_ROUNDS,
    DREAM_DURATION_ROUNDS,
    DREAM_NIGHTMARE_DICE,
    DREAM_PRESETS,
    target_can_sleep,
)

DREAM_PENDING_KEY = "dream_pending"
DREAM_ACTIVE_KEY = "dream_active"
DREAM_RECORDS_KEY = "dream_records"
DREAM_TARGETS_KEY = "dream_known_targets"


def _unit_has_dream(unit: Unit) -> bool:
    if "dream" in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    return bool(sel is not None and "dream" in (sel.prepared or ()))


def _known_targets(session: Any) -> dict[str, dict[str, Any]]:
    """Build known-target registry from real AdventureIR actors + any scenario overrides."""
    targets: dict[str, dict[str, Any]] = {}
    ir = getattr(session, "ir", None)
    if ir is not None:
        for actor in getattr(ir, "actors", ()) or ():
            aid = getattr(actor, "id", "")
            if not aid or "dead" in aid.lower():
                continue
            targets[aid] = {
                "id": aid,
                "name": str(getattr(actor, "name", aid)),
                "plane": str(getattr(actor, "plane", "material") or "material"),
                "asleep": True,
                "sleeps": True,
                "wisdom": int(getattr(actor, "wisdom", 10) or 10),
                "save_bonus": 0,
                "hp": int(getattr(actor, "hp", 30) or 30),
                "creature_type": str(getattr(actor, "creature_type", "humanoid") or "humanoid"),
            }
    custom = session.equipment_state.get(DREAM_TARGETS_KEY)
    if isinstance(custom, dict):
        for tid, info in custom.items():
            if isinstance(info, dict):
                targets[tid] = {**targets.get(tid, {"id": tid, "name": tid, "plane": "material"}), **info}
    return targets


def _apply_trance_restrictions(messenger: Unit) -> dict[str, Any]:
    """SRD p. 126: While in the trance, the messenger is Incapacitated and has Speed 0."""
    backup = {
        "movement_max": messenger.movement_max,
        "movement_remaining": messenger.movement_remaining,
    }
    if "incapacitated" not in messenger.conditions:
        messenger.conditions = [*messenger.conditions, "incapacitated"]
    if "dream_trance" not in messenger.conditions:
        messenger.conditions = [*messenger.conditions, "dream_trance"]
    messenger.movement_max = 0.0
    messenger.movement_remaining = 0.0
    return backup


def _clear_trance_restrictions(messenger: Unit, backup: dict[str, Any] | None) -> None:
    messenger.conditions = [c for c in messenger.conditions if c not in {"dream_trance", "incapacitated"}]
    if isinstance(backup, dict):
        messenger.movement_max = float(backup.get("movement_max", 6.0))
        messenger.movement_remaining = float(backup.get("movement_remaining", messenger.movement_max))


def cast_dream_in_world(
    session: Any,
    caster: Unit,
    *,
    messenger: Unit,
    target_id: str,
    preset_id: str,
    save_modifier: int = 0,
) -> dict[str, Any]:
    """Validate and cast Dream (1 min, L5+ slot), entering messenger trance & handling sleep/wake."""
    if caster.dead or caster.hp <= 0:
        raise ValueError(f"{caster.name} cannot cast Dream right now.")
    if not _unit_has_dream(caster):
        raise ValueError(f"{caster.name} does not have Dream prepared.")
    if messenger.dead or messenger.hp <= 0 or getattr(messenger, "controller", "player") != "player":
        raise ValueError(f"{messenger.name} is not an eligible willing messenger.")
    # SRD p. 126: "you, or a willing creature you touch" — must be present in party/within touch reach.
    if hasattr(session, "_resource_units"):
        party_units = session._resource_units()
        if messenger.id not in party_units:
            raise ValueError(f"{messenger.name} is not within touch range to serve as the Dream messenger.")
    if caster.id != messenger.id and getattr(caster, "position", None) and getattr(messenger, "position", None):
        dx = abs(int(caster.position.x) - int(messenger.position.x))
        dy = abs(int(caster.position.y) - int(messenger.position.y))
        if max(dx, dy) > 1 and (dx != 0 or dy != 0):
            # In exploration party units share default (0, 0) or adjacent tiles; reject distant positions.
            raise ValueError(f"{messenger.name} must be within touch reach (5 ft) to serve as the Dream messenger.")
    if preset_id not in DREAM_PRESETS:
        raise ValueError(f"Unsupported Dream message preset: {preset_id!r}.")
    targets = _known_targets(session)
    target = targets.get(target_id)
    if target is None:
        raise ValueError(f"Unknown target for Dream: {target_id!r}.")
    if str(target.get("plane", "material")).lower() != "material":
        raise ValueError(f"{target['name']} is not on the same plane of existence.")
    if not has_l4_l6_slot(caster, 5):
        raise ValueError("Requires a Level 5+ spell slot for Dream.")

    session.equipment_state.pop(DREAM_PENDING_KEY, None)
    rank = spend_l4_l6_slot(caster, 5)
    if hasattr(session, "_elapse"):
        session._elapse(DREAM_CAST_ROUNDS)
    else:
        session.elapsed_rounds += DREAM_CAST_ROUNDS

    backup = _apply_trance_restrictions(messenger)
    preset = DREAM_PRESETS[preset_id]
    dc = unit_spell_save_dc(caster, "dream")
    dream_id = f"dream-{len(session.equipment_state.get(DREAM_RECORDS_KEY, [])) + 1}"

    can_sleep = target_can_sleep(target)
    asleep = bool(target.get("asleep", False)) and can_sleep
    state = {
        "dream_id": dream_id,
        "caster_id": caster.id,
        "messenger_id": messenger.id,
        "messenger_backup": backup,
        "target_id": target_id,
        "target_name": target.get("name", target_id),
        "preset_id": preset_id,
        "mode": preset["mode"],
        "message": preset["message"],
        "dc": dc,
        "slot_level": rank,
        "save_modifier": int(save_modifier),
        "can_sleep": can_sleep,
        "status": "in_dream" if asleep else ("cannot_sleep" if not can_sleep else "waiting_for_sleep"),
        "delivered": False,
        "save_success": None,
        "rest_benefit_blocked": False,
        "pending_wake_damage": 0,
        "wake_applied": False,
        "expires_round": session.elapsed_rounds + DREAM_DURATION_ROUNDS,
    }
    session.equipment_state[DREAM_ACTIVE_KEY] = state

    if not can_sleep:
        session._note_learned(
            f"{messenger.name} enters a Dream trance for {target['name']}, but senses the target does not sleep."
        )
    elif not asleep:
        session._note_learned(
            f"{messenger.name} enters a Dream trance (Incapacitated, Speed 0): {target['name']} is awake — waiting for sleep or emerge to end."
        )
    else:
        _deliver_dream_message(session, state, target)

    session.equipment_state.setdefault(DREAM_RECORDS_KEY, {})[dream_id] = dict(state)
    return dict(state)


def _deliver_dream_message(session: Any, state: dict[str, Any], target: dict[str, Any]) -> None:
    if state.get("delivered"):
        return
    state["delivered"] = True
    state["status"] = "delivered"
    if state["mode"] == "peaceful":
        state["save_success"] = None
        state["rest_benefit_blocked"] = False
        state["pending_wake_damage"] = 0
        session._note_learned(
            f"Dream delivered peacefully to {state['target_name']}: \"{state['message']}\" (recalled upon waking)."
        )
        return

    # Nightmare: WIS save vs caster DC (with optional modifier); fail -> no rest benefit + 3d6 Psychic on wake!
    dice = Dice(session.rng)
    wis_mod = ability_modifier(int(target.get("wisdom", 10))) + int(target.get("save_bonus", 0)) + int(state.get("save_modifier", 0))
    roll = dice.roll(1, 20)
    total = roll + wis_mod
    passed = total >= int(state["dc"])
    state["save_success"] = passed
    if passed:
        state["rest_benefit_blocked"] = False
        state["pending_wake_damage"] = 0
        session._note_learned(
            f"{state['target_name']} resists the terrifying Dream (WIS {total} vs DC {state['dc']}) and rests normally."
        )
    else:
        dmg = dice.roll(*DREAM_NIGHTMARE_DICE)
        state["rest_benefit_blocked"] = True
        state["pending_wake_damage"] = dmg
        session._note_learned(
            f"{state['target_name']} fails the Dream WIS save ({total} vs DC {state['dc']}): "
            f"gains no benefit from rest and will take {dmg} Psychic damage upon waking!"
        )


def transition_target_sleep(session: Any, target_id: str, *, asleep: bool) -> dict[str, Any]:
    """Handle target falling asleep (enters dream) or waking up (applies wake damage ONCE)."""
    active = session.equipment_state.get(DREAM_ACTIVE_KEY)
    records = session.equipment_state.setdefault(DREAM_RECORDS_KEY, {})
    target = _known_targets(session).get(target_id)
    if target is None:
        raise ValueError(f"Unknown Dream target: {target_id!r}.")
    if asleep:
        if isinstance(active, dict) and active.get("target_id") == target_id and active.get("status") == "waiting_for_sleep":
            if not target_can_sleep(target):
                active["status"] = "cannot_sleep"
            else:
                active["status"] = "in_dream"
                _deliver_dream_message(session, active, target)
            records[active["dream_id"]] = dict(active)
            return dict(active)
        raise ValueError(f"No waiting Dream trance for {target_id!r}.")

    # Waking up: find matching record (active or persisted) and apply wake event idempotently ONCE!
    rec: dict[str, Any] | None = None
    if isinstance(active, dict) and active.get("target_id") == target_id:
        rec = active
    else:
        for item in records.values():
            if isinstance(item, dict) and item.get("target_id") == target_id and item.get("delivered"):
                rec = item
    if rec is None:
        raise ValueError(f"No Dream record to wake for {target_id!r}.")
    if rec.get("wake_applied"):
        return dict(rec)  # Idempotent: reload / repeat wake NEVER applies wake damage twice!

    rec["wake_applied"] = True
    rec["status"] = "woke"
    dmg = int(rec.get("pending_wake_damage", 0))
    if dmg > 0:
        custom = session.equipment_state.setdefault(DREAM_TARGETS_KEY, {})
        t_rec = dict(custom.get(target_id) or target)
        t_rec["hp"] = max(0, int(t_rec.get("hp", 30)) - dmg)
        t_rec["rest_benefit_blocked"] = True
        custom[target_id] = t_rec
        session._note_learned(
            f"{rec['target_name']} wakes from the nightmare, taking {dmg} Psychic damage and gaining no rest benefit!"
        )
    else:
        session._note_learned(f"{rec['target_name']} wakes recalling the Dream.")

    records[rec["dream_id"]] = dict(rec)
    if isinstance(active, dict) and active.get("dream_id") == rec["dream_id"]:
        end_dream_trance(session)
    return dict(rec)


def end_dream_trance(session: Any) -> bool:
    """Emerge messenger from trance, ending the spell and restoring Speed / clearing Incapacitated."""
    active = session.equipment_state.pop(DREAM_ACTIVE_KEY, None)
    if not isinstance(active, dict):
        return False
    units = session._resource_units()
    messenger = units.get(str(active.get("messenger_id", "")))
    if messenger is not None:
        _clear_trance_restrictions(messenger, active.get("messenger_backup"))
    return True


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    rows: list[WorldActionView] = []
    active = session.equipment_state.get(DREAM_ACTIVE_KEY)
    if isinstance(active, dict):
        mid = str(active.get("messenger_id", ""))
        rows.append(WorldActionView(
            id=f"spell-w5:dream:{mid}:end_trance",
            label="End Dream Trance (restore messenger)",
            verb="utility_spell",
            enabled=True,
            reason=None,
        ))
        return rows

    pending = session.equipment_state.get(DREAM_PENDING_KEY)
    if isinstance(pending, dict):
        cid = str(pending.get("caster_id", ""))
        caster = units.get(cid)
        if caster is not None and not caster.dead and caster.hp > 0:
            selected_mid = str(pending.get("messenger_id") or cid)
            selected_tid = pending.get("target_id")
            if not selected_tid:
                for member in units.values():
                    if member.dead or member.hp <= 0 or getattr(member, "controller", "player") != "player":
                        continue
                    mark = " *" if member.id == selected_mid else ""
                    rows.append(WorldActionView(
                        id=f"spell-w5:dream:{cid}:messenger:{member.id}",
                        label=f"Dream Messenger: {member.name}{mark}",
                        verb="utility_spell",
                        enabled=True,
                        reason=None,
                    ))
                for tid, info in _known_targets(session).items():
                    same_plane = str(info.get("plane", "material")).lower() == "material"
                    rows.append(WorldActionView(
                        id=f"spell-w5:dream:{cid}:target:{tid}",
                        label=f"Dream Target: {info.get('name', tid)}",
                        verb="utility_spell",
                        enabled=same_plane,
                        reason=None if same_plane else f"{info.get('name', tid)} is not on the same plane of existence.",
                    ))
            else:
                tname = _known_targets(session).get(str(selected_tid), {}).get("name", selected_tid)
                mname = units.get(selected_mid).name if selected_mid in units else selected_mid
                for pid, preset in DREAM_PRESETS.items():
                    mode_tag = "Nightmare, WIS save / 3d6 Psychic" if preset["mode"] == "nightmare" else "Peaceful"
                    rows.append(WorldActionView(
                        id=f"spell-w5:dream:{cid}:preset:{pid}",
                        label=f"Send Dream ({mode_tag}) via {mname} to {tname}: \"{preset['message']}\"",
                        verb="utility_spell",
                        enabled=True,
                        reason=None,
                    ))
            rows.append(WorldActionView(
                id=f"spell-w5:dream:{cid}:cancel",
                label="Cancel Dream (no cost)",
                verb="utility_spell",
                enabled=True,
                reason=None,
            ))
            return rows

    for caster in units.values():
        if caster.dead or caster.hp <= 0 or not _unit_has_dream(caster):
            continue
        ok_slot, r_slot, _ = session._w5_slot_status(caster, 5)
        rows.append(WorldActionView(
            id=f"spell-w5:dream:{caster.id}:open",
            label=f"Cast Dream ({caster.name}, L5+ slot, 1 min)",
            verb="utility_spell",
            enabled=ok_slot,
            reason=r_slot,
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
    """Handle `spell-w5:dream:<caster>:<open|messenger:<id>|target:<id>|preset:<id>|cancel|end_trance>`."""
    del target
    if spell_id != "dream":
        return False
    parts = action_id.split(":", 4)
    verb = parts[3] if len(parts) > 3 else "open"
    if verb == "open":
        if not has_l4_l6_slot(caster, 5):
            raise ValueError("Requires a Level 5+ spell slot for Dream.")
        session.equipment_state[DREAM_PENDING_KEY] = {
            "caster_id": caster.id,
            "messenger_id": caster.id,
            "target_id": None,
        }
        return True
    if verb == "cancel":
        session.equipment_state.pop(DREAM_PENDING_KEY, None)
        return True
    if verb == "end_trance":
        end_dream_trance(session)
        return True
    if verb == "messenger":
        pending = session.equipment_state.get(DREAM_PENDING_KEY)
        if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
            raise ValueError("Open Dream configuration before selecting a messenger.")
        mid = parts[4] if len(parts) >= 5 else ""
        if mid not in units:
            raise ValueError(f"Unknown Dream messenger: {mid!r}.")
        pending["messenger_id"] = mid
        return True
    if verb == "target":
        pending = session.equipment_state.get(DREAM_PENDING_KEY)
        if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
            raise ValueError("Open Dream configuration before selecting a target.")
        tid = parts[4] if len(parts) >= 5 else ""
        if tid not in _known_targets(session):
            raise ValueError(f"Unknown Dream target: {tid!r}.")
        pending["target_id"] = tid
        return True
    if verb == "preset":
        pending = session.equipment_state.get(DREAM_PENDING_KEY)
        if not isinstance(pending, dict) or pending.get("caster_id") != caster.id:
            raise ValueError("Open Dream configuration before choosing a message preset.")
        pid = parts[4] if len(parts) >= 5 else ""
        tid = str(pending.get("target_id") or "")
        mid = str(pending.get("messenger_id") or caster.id)
        messenger = units.get(mid) or caster
        cast_dream_in_world(session, caster, messenger=messenger, target_id=tid, preset_id=pid)
        return True
    raise ValueError(f"Malformed Dream action: {action_id!r}.")


def tick_effects(session: Any, rounds: int) -> None:
    """Drive real WorldSession sleep/wake transitions and 8-hour trance expiry on _elapse / rest."""
    if rounds <= 0:
        return
    new_round = int(getattr(session, "elapsed_rounds", 0)) + rounds
    active = session.equipment_state.get(DREAM_ACTIVE_KEY)
    if isinstance(active, dict) and active.get("status") == "waiting_for_sleep" and rounds >= 600:
        tid = str(active.get("target_id", ""))
        if tid and tid in _known_targets(session):
            transition_target_sleep(session, tid, asleep=True)

    # Trigger idempotent waking for any delivered Dream whose 8-hour sleep/rest window has elapsed.
    records = session.equipment_state.get(DREAM_RECORDS_KEY)
    if isinstance(records, dict):
        for rec in list(records.values()):
            if (
                isinstance(rec, dict)
                and rec.get("delivered")
                and not rec.get("wake_applied")
                and int(rec.get("expires_round", 0)) <= new_round
            ):
                tid = str(rec.get("target_id", ""))
                if tid and tid in _known_targets(session):
                    transition_target_sleep(session, tid, asleep=False)

    active = session.equipment_state.get(DREAM_ACTIVE_KEY)
    if isinstance(active, dict) and int(active.get("expires_round", 0)) <= new_round:
        end_dream_trance(session)
