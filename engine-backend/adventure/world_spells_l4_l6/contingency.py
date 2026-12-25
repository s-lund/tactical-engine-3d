"""Exploration runtime consumer for Level 6 Contingency (`contingency`, TKT-98).

Canonical rules sources (`rules/SRD_CC_v5.2.pdf`; attribution in repo-root NOTICE):
- Spell Descriptions -> Contingency, `rules/SRD_CC_v5.2.pdf`, p. 119
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105
- User-approved adaptation contracts A2 + A4 (`docs/c5-l4-l6-spell-adaptations.md`)
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from game_spells_l4_l6.contingency import apply_contingent_spell_in_combat
from models import CharacterRecord, Unit, WorldActionView
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots
from srd.spells_l4_l6.contingency import (
    CONTINGENCY_CAST_ROUNDS,
    CONTINGENCY_COST_GP,
    CONTINGENCY_ENDED_MOD_KEY,
    CONTINGENCY_MOD_KEY,
    CONTINGENCY_TRIGGERS,
    SPELL_ID,
    SPELL_LIST_ENTRY,
    SPELL_SPEC,
    ContingencyState,
    available_contingent_ranks,
    commit_dual_contingency_slots,
    eligible_contingent_spells,
    install_abilities,
    set_statuette_on_person,
    statuette_on_person,
    validate_contingent_spell,
)

if TYPE_CHECKING:
    from adventure.world import WorldSession

STATE_KEY = "contingencies"


def _unit_has_contingency(unit: Unit) -> bool:
    if SPELL_ID in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    return sel is not None and SPELL_ID in (sel.prepared or ())


def _record_for(session: WorldSession, unit_id: str) -> CharacterRecord | None:
    for slot in session.party_slots:
        if slot.id == unit_id:
            return slot.record
    return None


def _caster_eligible(session: WorldSession, caster: Unit) -> tuple[bool, str | None]:
    if caster.dead or caster.hp <= 0:
        return False, f"{caster.name} cannot cast spells while incapacitated."
    if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
        return False, f"{caster.name} cannot cast spells right now."
    return True, None


def _gp_afford(session: WorldSession, gp: int, label: str) -> tuple[bool, str | None, str]:
    if hasattr(session, "_w5_gp_afford"):
        return session._w5_gp_afford(gp, label)
    if hasattr(session, "_w4_gp_afford"):
        return session._w4_gp_afford(gp, label)
    if session.currency >= gp:
        return True, None, f"{gp} gp"
    return False, f"Requires {label} worth {gp} gp.", f"{gp} gp"


def _gp_spend(session: WorldSession, gp: int, label: str) -> str:
    if hasattr(session, "_w5_gp_spend"):
        return session._w5_gp_spend(gp, label)
    if hasattr(session, "_w4_gp_spend"):
        return session._w4_gp_spend(gp, label)
    ok, reason, lbl = _gp_afford(session, gp, label)
    if not ok:
        raise ValueError(reason or f"Not enough funds for {label}.")
    session.currency -= gp
    return lbl


def _ensure_world_state(session: WorldSession) -> dict[str, Any]:
    raw = session.equipment_state.get(STATE_KEY)
    if not isinstance(raw, dict):
        raw = {}
        session.equipment_state[STATE_KEY] = raw
    raw.setdefault("active", {})
    raw.setdefault("pending", None)
    raw.setdefault("stashed_statuettes", {})
    raw.setdefault("history", [])
    return raw


def _is_deep_water_in_world(session: WorldSession, unit: Unit) -> bool:
    if getattr(unit, "submerged", False):
        return True
    depth = ""
    if hasattr(session, "_water_depth"):
        try:
            depth = str(session._water_depth() or "").lower()
        except Exception:
            depth = ""
    return depth in {"chest", "deep", "submerged", "flooded", "underwater"}


def _trigger_matches_world(
    session: WorldSession,
    unit: Unit,
    trigger_id: str,
    *,
    damaged: bool = False,
) -> bool:
    if trigger_id == "on_damaged":
        return damaged
    if trigger_id == "hp_half_or_below":
        return unit.hp_max > 0 and unit.hp <= (unit.hp_max // 2)
    if trigger_id == "hp_quarter_or_below":
        return unit.hp_max > 0 and unit.hp <= max(1, unit.hp_max // 4)
    if trigger_id == "charmed_or_frightened":
        return any(c in unit.conditions for c in ("charmed", "frightened"))
    if trigger_id == "restrained_or_grappled":
        return any(c in unit.conditions for c in ("restrained", "grappled"))
    if trigger_id == "engulfed_in_water":
        return _is_deep_water_in_world(session, unit)
    # `combat_starts` and `turn_start_engaged` only match inside live combat.
    return False


def _apply_contingent_spell_in_world(
    session: WorldSession,
    caster: Unit,
    state: ContingencyState,
) -> None:
    """Apply `state.contingent_spell_id` ONLY to `caster` in exploration, reusing combat self-dispatch."""
    from game import GameSession

    sim = GameSession(rng=session.rng)
    sim.clear_arena()
    sim.campaign_round_origin = session.elapsed_rounds
    sim.units = {caster.id: caster}
    apply_contingent_spell_in_combat(sim, caster, state)
    session.party_hp[caster.id] = (caster.hp, caster.hp_max)
    rec = _record_for(session, caster.id)
    if rec is not None:
        rec.hp = caster.hp
        rec.hp_max = caster.hp_max


def sync_world_contingencies(
    session: WorldSession,
    units: dict[str, Unit] | None = None,
) -> dict[str, ContingencyState]:
    """Reconcile `equipment_state['contingencies']` with `party_combatants` and component ownership."""
    raw = _ensure_world_state(session)
    active_map: dict[str, dict[str, Any]] = raw["active"]
    if units is None:
        units = session._resource_units()

    out: dict[str, ContingencyState] = {}
    for uid, unit in units.items():
        rec = _record_for(session, uid)
        on_person = statuette_on_person(unit, rec)
        unit_raw = unit.spell_modifiers.get(CONTINGENCY_MOD_KEY)
        ended_raw = unit.spell_modifiers.get(CONTINGENCY_ENDED_MOD_KEY)
        stored_raw = active_map.get(uid)

        # If combat already fired/expired/ended the stored contingency, clear the world mirror!
        if isinstance(stored_raw, dict) and isinstance(ended_raw, dict):
            if ended_raw.get("contingency_id") == stored_raw.get("contingency_id"):
                active_map.pop(uid, None)
                raw["history"].append(dict(ended_raw))
                stored_raw = None

        chosen_raw = unit_raw if isinstance(unit_raw, dict) else (stored_raw if isinstance(stored_raw, dict) else None)
        if chosen_raw is None:
            active_map.pop(uid, None)
            continue

        cstate = ContingencyState.from_dict(chosen_raw)
        if not on_person:
            unit.spell_modifiers.pop(CONTINGENCY_MOD_KEY, None)
            active_map.pop(uid, None)
            ended = {
                "contingency_id": cstate.contingency_id,
                "caster_id": uid,
                "reason": "lost_component",
                "round": int(session.elapsed_rounds),
                "spell_id": cstate.contingent_spell_id,
                "trigger_id": cstate.trigger_id,
            }
            unit.spell_modifiers[CONTINGENCY_ENDED_MOD_KEY] = ended
            raw["history"].append(ended)
            session._note_learned(
                f"Contingency on {unit.name} ends immediately because the 1,500 gp statuette "
                "is no longer on their person."
            )
            continue

        active_map[uid] = cstate.to_dict()
        unit.spell_modifiers[CONTINGENCY_MOD_KEY] = cstate.to_dict()
        out[uid] = cstate
    return out


def get_active_contingency(session: WorldSession, caster_id: str) -> ContingencyState | None:
    return sync_world_contingencies(session).get(caster_id)


def evaluate_world_contingencies(
    session: WorldSession,
    *,
    new_round: int | None = None,
    damaged_unit_ids: Iterable[str] = (),
) -> list[dict[str, Any]]:
    """Check component loss, 10-day clock expiry, and exploration triggers; fire at most once."""
    units = session._resource_units()
    active = sync_world_contingencies(session, units)
    raw = _ensure_world_state(session)
    check_round = int(session.elapsed_rounds if new_round is None else new_round)
    damaged_set = set(damaged_unit_ids)
    fired: list[dict[str, Any]] = []

    for uid, cstate in list(active.items()):
        unit = units.get(uid)
        if unit is None or unit.dead:
            continue
        if check_round >= cstate.expires_round:
            unit.spell_modifiers.pop(CONTINGENCY_MOD_KEY, None)
            raw["active"].pop(uid, None)
            ended = {
                "contingency_id": cstate.contingency_id,
                "caster_id": uid,
                "reason": "expired",
                "round": check_round,
                "spell_id": cstate.contingent_spell_id,
                "trigger_id": cstate.trigger_id,
            }
            unit.spell_modifiers[CONTINGENCY_ENDED_MOD_KEY] = ended
            raw["history"].append(ended)
            session._note_learned(f"Contingency on {unit.name} expires after 10 days.")
            continue

        if _trigger_matches_world(session, unit, cstate.trigger_id, damaged=uid in damaged_set):
            # Pop BEFORE applying so it can never fire twice.
            unit.spell_modifiers.pop(CONTINGENCY_MOD_KEY, None)
            raw["active"].pop(uid, None)
            outcome = {
                "contingency_id": cstate.contingency_id,
                "caster_id": uid,
                "reason": "triggered",
                "round": check_round,
                "spell_id": cstate.contingent_spell_id,
                "slot_level": cstate.contingent_slot_level,
                "trigger_id": cstate.trigger_id,
            }
            unit.spell_modifiers[CONTINGENCY_ENDED_MOD_KEY] = outcome
            raw["history"].append(outcome)
            _apply_contingent_spell_in_world(session, unit, cstate)
            ab = ABILITIES.get(cstate.contingent_spell_id)
            lbl = ab.label if ab is not None else cstate.contingent_spell_id
            session._note_learned(
                f"Contingency triggers on {unit.name}: {lbl} (L{cstate.contingent_slot_level}) "
                "takes effect on them alone, and Contingency ends."
            )
            fired.append(outcome)

    return fired


def acquire_contingency_statuette(session: WorldSession, caster: Unit) -> None:
    """Craft/purchase the 1,500+ GP personal gem-encrusted statuette and carry it on `caster`."""
    if session.mode != "explore" or session.dialogue_node:
        raise ValueError("Can only acquire the Contingency statuette during quiet exploration.")
    rec = _record_for(session, caster.id)
    if statuette_on_person(caster, rec):
        raise ValueError(f"{caster.name} already carries their 1,500 gp Contingency statuette.")
    raw = _ensure_world_state(session)
    stashed = int((raw.get("stashed_statuettes") or {}).get(caster.id, 0))
    if stashed > 0:
        raw["stashed_statuettes"][caster.id] = stashed - 1
        set_statuette_on_person(caster, True, record=rec)
        session._note_learned(f"{caster.name} places their gem-encrusted statuette back on their person.")
        return
    cost_lbl = _gp_spend(session, CONTINGENCY_COST_GP, "a gem-encrusted statuette of yourself")
    set_statuette_on_person(caster, True, record=rec)
    session._note_learned(
        f"{caster.name} acquires a gem-encrusted personal statuette ({cost_lbl}) for Contingency."
    )


def remove_statuette_from_person(session: WorldSession, caster: Unit) -> bool:
    """Remove the 1,500+ GP statuette from `caster`'s person (stashing it), ending Contingency."""
    rec = _record_for(session, caster.id)
    if not statuette_on_person(caster, rec):
        raise ValueError(f"{caster.name} does not currently carry a Contingency statuette on their person.")
    raw = _ensure_world_state(session)
    raw["stashed_statuettes"][caster.id] = int(raw["stashed_statuettes"].get(caster.id, 0)) + 1
    set_statuette_on_person(caster, False, record=rec)
    sync_world_contingencies(session, {caster.id: caster})
    return True


def apply_world_damage_to_unit(session: WorldSession, unit: Unit, amount: int) -> list[dict[str, Any]]:
    """Apply exploration/trap damage to `unit` and immediately check Contingency triggers."""
    dmg = max(0, int(amount))
    if dmg <= 0 or unit.dead:
        return []
    if unit.temp_hp > 0:
        absorbed = min(unit.temp_hp, dmg)
        unit.temp_hp -= absorbed
        dmg -= absorbed
    if dmg > 0:
        unit.hp = max(0, unit.hp - dmg)
    session.party_hp[unit.id] = (unit.hp, unit.hp_max)
    rec = _record_for(session, unit.id)
    if rec is not None:
        rec.hp = unit.hp
    return evaluate_world_contingencies(session, damaged_unit_ids=(unit.id,))


def cast_contingency_in_world(
    session: WorldSession,
    caster: Unit,
    *,
    contingent_spell_id: str,
    trigger_id: str,
    contingent_slot_level: int | None = None,
    spell_mode: str = "",
) -> ContingencyState:
    """Validate and cast Contingency (10 min, 1,500 GP statuette on person, L6 + L1-L5 slots)."""
    if session.mode != "explore" or session.dialogue_node:
        raise ValueError("Contingency can only be cast during quiet exploration.")
    if not _unit_has_contingency(caster):
        raise ValueError(f"{caster.name} does not have Contingency prepared.")
    ok_c, r_c = _caster_eligible(session, caster)
    if not ok_c:
        raise ValueError(r_c or f"{caster.name} cannot cast Contingency right now.")

    rec = _record_for(session, caster.id)
    if not statuette_on_person(caster, rec):
        raise ValueError(
            f"Contingency requires a gem-encrusted statuette of yourself worth {CONTINGENCY_COST_GP}+ gp on your person."
        )

    if trigger_id not in CONTINGENCY_TRIGGERS:
        raise ValueError(f"Unsupported Contingency trigger: {trigger_id!r}.")

    base_level, err = validate_contingent_spell(
        caster,
        contingent_spell_id,
        contingent_slot_level=contingent_slot_level,
    )
    if err is not None:
        raise ValueError(err)

    # Atomically verify and commit BOTH spell slots together before mutating clock/state!
    c6_rank, c_sub_rank = commit_dual_contingency_slots(
        caster,
        contingent_base_level=base_level,
        requested_contingent_rank=contingent_slot_level,
    )

    raw = _ensure_world_state(session)
    raw["pending"] = None

    # SRD 5.2 p. 119: "You can use only one Contingency spell at a time. If you cast this
    # spell again, the effect of another Contingency spell on you ends."
    prior_active = get_active_contingency(session, caster.id)
    if prior_active is not None:
        caster.spell_modifiers.pop(CONTINGENCY_MOD_KEY, None)
        raw["active"].pop(caster.id, None)
        raw["history"].append({
            "contingency_id": prior_active.contingency_id,
            "caster_id": caster.id,
            "reason": "replaced_by_new_cast",
            "round": int(session.elapsed_rounds),
            "spell_id": prior_active.contingent_spell_id,
            "trigger_id": prior_active.trigger_id,
        })

    if hasattr(session, "_elapse"):
        session._elapse(CONTINGENCY_CAST_ROUNDS)
    else:
        session.elapsed_rounds += CONTINGENCY_CAST_ROUNDS

    # Re-verify statuette stayed on person through the 10-minute cast.
    raw = _ensure_world_state(session)
    cstate = ContingencyState.create(
        caster_id=caster.id,
        contingent_spell_id=contingent_spell_id,
        contingent_slot_level=c_sub_rank,
        contingency_slot_level=c6_rank,
        trigger_id=trigger_id,
        created_round=int(session.elapsed_rounds),
        spell_mode=spell_mode,
    )
    caster.spell_modifiers[CONTINGENCY_MOD_KEY] = cstate.to_dict()
    raw["active"][caster.id] = cstate.to_dict()

    ab = ABILITIES[contingent_spell_id]
    trig = CONTINGENCY_TRIGGERS[trigger_id]
    replaced_note = " (replacing prior Contingency)" if prior_active is not None else ""
    session._note_learned(
        f"{caster.name} casts Contingency (L{c6_rank} + L{c_sub_rank} {ab.label}, 10 min, "
        f"1,500 gp statuette focus){replaced_note}: {ab.label} will trigger '{trig.label}' for up to 10 days."
    )

    # If the chosen trigger is already true upon finishing the cast (e.g. cast while already submerged),
    # SRD 5.2 p. 119 states it takes effect when the trigger occurs for the first time after casting.
    return cstate


def utility_actions(
    session: WorldSession,
    units: dict[str, Unit] | None = None,
) -> list[WorldActionView]:
    """Build explore-mode `WorldActionView` rows (`verb='utility_spell'`) for Contingency."""
    if session.mode != "explore" or session.dialogue_node:
        return []
    if units is None:
        units = session._resource_units()
    active_map = sync_world_contingencies(session, units)
    raw = _ensure_world_state(session)
    rows: list[WorldActionView] = []

    pending = raw.get("pending")
    if isinstance(pending, dict):
        p_cid = str(pending.get("caster_id") or "")
        p_caster = units.get(p_cid)
        if p_caster is not None and _unit_has_contingency(p_caster):
            chosen_spell = pending.get("spell_id")
            if not chosen_spell:
                for sid in eligible_contingent_spells(p_caster):
                    ab = ABILITIES[sid]
                    base_lvl, _ = validate_contingent_spell(p_caster, sid)
                    ranks = available_contingent_ranks(p_caster, base_lvl)
                    r_slot = None if ranks else f"No level {base_lvl}-5 spell slot remaining for {ab.label}."
                    slot_lbl = f"L{ranks[0]} slot" if ranks else f"L{base_lvl}-5 slot"
                    rows.append(
                        WorldActionView(
                            id=f"spell-w5:{SPELL_ID}:{p_caster.id}:pick_spell:{sid}",
                            label=f"Contingency Spell: {ab.label} ({slot_lbl})",
                            verb="utility_spell",
                            enabled=r_slot is None,
                            reason=r_slot,
                        )
                    )
            else:
                ab = ABILITIES[str(chosen_spell)]
                base_lvl, err = validate_contingent_spell(p_caster, str(chosen_spell))
                ranks = available_contingent_ranks(p_caster, base_lvl)
                r_c6 = None if get_spell_slots(p_caster, 6) > 0 else "Requires a level 6 spell slot."
                r_sub = None if ranks else f"Requires a level {base_lvl}-5 spell slot."
                reason = err or r_c6 or r_sub
                slot_lbl = f"L6 + L{ranks[0]}" if ranks else f"L6 + L{base_lvl}"
                for trig in CONTINGENCY_TRIGGERS.values():
                    rows.append(
                        WorldActionView(
                            id=f"spell-w5:{SPELL_ID}:{p_caster.id}:cast:{chosen_spell}:{trig.id}",
                            label=f"Set Contingency ({ab.label}, {slot_lbl}, 10 min): {trig.label}",
                            verb="utility_spell",
                            enabled=reason is None,
                            reason=reason,
                        )
                    )
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{p_caster.id}:cancel",
                    label="Cancel Contingency",
                    verb="utility_spell",
                    enabled=True,
                )
            )
            return rows
        raw["pending"] = None

    for slot in session.party_slots:
        caster = units.get(slot.id)
        if caster is None or not _unit_has_contingency(caster):
            continue
        rec = slot.record
        ok_c, r_c = _caster_eligible(session, caster)
        has_statuette = statuette_on_person(caster, rec)
        stashed_qty = int((raw.get("stashed_statuettes") or {}).get(caster.id, 0))

        if not has_statuette:
            if stashed_qty > 0:
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{caster.id}:acquire_statuette",
                        label=f"Carry Contingency Statuette ({caster.name}, from pack)",
                        verb="utility_spell",
                        enabled=ok_c,
                        reason=None if ok_c else r_c,
                    )
                )
            else:
                ok_gp, r_gp, gp_lbl = _gp_afford(
                    session, CONTINGENCY_COST_GP, "a gem-encrusted statuette of yourself"
                )
                acq_reason = (None if ok_c else r_c) or (None if ok_gp else r_gp)
                rows.append(
                    WorldActionView(
                        id=f"spell-w5:{SPELL_ID}:{caster.id}:acquire_statuette",
                        label=f"Acquire Contingency Statuette ({caster.name}, {gp_lbl} focus)",
                        verb="utility_spell",
                        enabled=acq_reason is None,
                        reason=acq_reason,
                    )
                )

        elig_spells = eligible_contingent_spells(caster)
        has_l6 = get_spell_slots(caster, 6) > 0
        has_any_pair = any(
            bool(available_contingent_ranks(caster, validate_contingent_spell(caster, sid)[0]))
            for sid in elig_spells
        )
        open_reason: str | None = None
        if not ok_c:
            open_reason = r_c
        elif not has_statuette:
            open_reason = f"Requires {CONTINGENCY_COST_GP} gp personal statuette on {caster.name}'s person."
        elif not has_l6:
            open_reason = "No level 6 spell slots remaining for Contingency."
        elif not elig_spells:
            open_reason = "Prepare at least one level 1-5 Action spell that can target you."
        elif not has_any_pair:
            open_reason = "No level 1-5 spell slots remaining for a contingent spell."

        active_c = active_map.get(caster.id)
        active_suffix = ""
        if active_c is not None:
            ab_lbl = ABILITIES[active_c.contingent_spell_id].label
            active_suffix = f" [replaces {ab_lbl}]"
        rows.append(
            WorldActionView(
                id=f"spell-w5:{SPELL_ID}:{caster.id}:open",
                label=f"Cast Contingency ({caster.name}, 10 min, L6 + L1-5 slots){active_suffix}",
                verb="utility_spell",
                enabled=open_reason is None,
                reason=open_reason,
            )
        )

        if has_statuette and active_c is not None:
            rows.append(
                WorldActionView(
                    id=f"spell-w5:{SPELL_ID}:{caster.id}:stash_statuette",
                    label=f"Stash Contingency Statuette ({caster.name} — ends active Contingency)",
                    verb="utility_spell",
                    enabled=True,
                )
            )

    return rows


def handle_world_action(session: WorldSession, action_id: str) -> bool:
    """Resolve `spell-w5:contingency:<caster>:...` actions on `WorldSession`."""
    if not action_id.startswith(f"spell-w5:{SPELL_ID}:"):
        return False
    if session.mode != "explore" or session.dialogue_node:
        raise ValueError("Contingency actions require quiet exploration.")

    parts = action_id.split(":", 5)
    if len(parts) < 4:
        raise ValueError(f"Malformed Contingency action: {action_id!r}.")
    caster_id = parts[2]
    op = parts[3]

    units = session._resource_units()
    raw = _ensure_world_state(session)

    if op == "cancel":
        if not isinstance(raw.get("pending"), dict):
            raise ValueError("There is no pending Contingency cast to cancel.")
        raw["pending"] = None
        session._note_learned("Canceled Contingency without spending any spell slots.")
        return True

    caster = units.get(caster_id)
    if caster is None or not _unit_has_contingency(caster):
        raise ValueError("Caster does not have Contingency prepared.")

    if op == "acquire_statuette":
        acquire_contingency_statuette(session, caster)
        return True

    if op == "stash_statuette":
        remove_statuette_from_person(session, caster)
        return True

    if op == "open":
        ok_c, r_c = _caster_eligible(session, caster)
        if not ok_c:
            raise ValueError(r_c or f"{caster.name} cannot cast Contingency right now.")
        rec = _record_for(session, caster.id)
        if not statuette_on_person(caster, rec):
            raise ValueError(
                f"Contingency requires a {CONTINGENCY_COST_GP} gp personal statuette on your person."
            )
        if get_spell_slots(caster, 6) <= 0:
            raise ValueError("No level 6 spell slots remaining for Contingency.")
        elig = eligible_contingent_spells(caster)
        if not elig:
            raise ValueError("Prepare at least one level 1-5 Action spell that can target you.")
        raw["pending"] = {"caster_id": caster.id, "spell_id": None}
        return True

    if op == "pick_spell":
        if len(parts) != 5:
            raise ValueError("Malformed Contingency pick_spell action.")
        chosen_sid = parts[4]
        base_lvl, err = validate_contingent_spell(caster, chosen_sid)
        if err is not None:
            raise ValueError(err)
        if not available_contingent_ranks(caster, base_lvl):
            raise ValueError(f"No level {base_lvl}-5 spell slots remaining.")
        raw["pending"] = {"caster_id": caster.id, "spell_id": chosen_sid}
        return True

    if op == "cast":
        if len(parts) != 6:
            raise ValueError("Malformed Contingency cast action.")
        chosen_sid, trig_id = parts[4], parts[5]
        cast_contingency_in_world(
            session,
            caster,
            contingent_spell_id=chosen_sid,
            trigger_id=trig_id,
        )
        return True

    raise ValueError(f"Unsupported Contingency operation: {op!r}.")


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
    """Tick 10-day Contingency duration, component checks, and environmental exploration triggers."""
    if rounds <= 0:
        return
    new_round = int(session.elapsed_rounds) + int(rounds)
    evaluate_world_contingencies(session, new_round=new_round)


def install_contingency_runtime() -> None:
    """Idempotently ensure `contingency` is in live catalogs before `spell_lists.json` batching."""
    from srd import abilities as srd_abilities
    from srd import c5_l4_l6_spells as c5_spells
    from srd import spell_access

    spell_access.SPELLS.setdefault(SPELL_ID, dict(SPELL_LIST_ENTRY))
    c5_spells.L4_L6_SPELL_LISTS.setdefault(SPELL_ID, dict(SPELL_LIST_ENTRY))
    c5_spells.L4_L6_SPELL_SPECS.setdefault(SPELL_ID, SPELL_SPEC)
    if SPELL_ID not in srd_abilities.ABILITIES:
        install_abilities(srd_abilities.ABILITIES, srd_abilities.AbilityDef)
