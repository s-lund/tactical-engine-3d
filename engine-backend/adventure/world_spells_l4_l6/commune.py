"""Commune (Level 5 Divination Ritual, Cleric) — exploration world consumer (TKT-82).

Canonical source: Spell Descriptions -> Commune (p. 116),
Spellcasting -> Casting a Spell -> Longer Casting Times & Rituals (p. 105),
rules/SRD_CC_v5.2.pdf (SRD 5.2); adaptation A2 (authored yes/no/unclear topic
menu) in docs/c5-l4-l6-spell-adaptations.md; attribution in repo-root NOTICE.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.commune import (
    COMMUNE_DURATION_ROUNDS,
    COMMUNE_MAX_QUESTIONS,
    COMMUNE_PAID_CAST_ROUNDS,
    COMMUNE_RITUAL_CAST_ROUNDS,
    can_cast_commune_ritual,
    commune_no_answer_chance_pct,
)

# Separate keys from Divination so repeat counters remain strictly independent (AC2).
COMMUNE_STATE_KEY = "commune_state"
COMMUNE_PENDING_KEY = "commune_pending"
COMMUNE_ACTIVE_KEY = "commune_active"
COMMUNE_HISTORY_KEY = "commune_findings"


@dataclass(frozen=True)
class CommuneQuestion:
    id: str
    prompt: str
    answer: str  # "yes" | "no" | "unclear"
    detail: str


def _unit_has_commune(unit: Unit) -> bool:
    if "commune" in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    return bool(sel is not None and "commune" in (sel.prepared or ()))


def _session_last_rest_round(session: Any) -> int:
    return int(getattr(session, "last_rest_round", 0) or 0)


def get_commune_casts_since_long_rest(session: Any, caster_id: str) -> int:
    """Return Commune casts since the last Long Rest (independent of Divination)."""
    state = session.equipment_state.get(COMMUNE_STATE_KEY)
    if not isinstance(state, dict):
        return 0
    rec = state.get(caster_id)
    if not isinstance(rec, dict):
        return 0
    if int(rec.get("last_rest_round", -1)) != _session_last_rest_round(session):
        return 0
    return max(0, int(rec.get("casts", 0)))


def _record_commune_cast(session: Any, caster_id: str) -> int:
    prior = get_commune_casts_since_long_rest(session, caster_id)
    state = session.equipment_state.setdefault(COMMUNE_STATE_KEY, {})
    new_count = prior + 1
    state[caster_id] = {
        "casts": new_count,
        "last_rest_round": _session_last_rest_round(session),
    }
    return new_count


def commune_questions(session: Any) -> list[CommuneQuestion]:
    """Curated authored yes/no/unclear questions grounded in live WorldSession state (A2)."""
    loc = session._location()
    done_enc = set(getattr(session, "cleared_encounters", set()) or ())
    done_obs = set(getattr(session, "open_obstacles", set()) or ())
    ir = getattr(session, "ir", None)
    ir_encounters = list(getattr(ir, "encounters", ()) or ())
    ir_obstacles = list(getattr(ir, "obstacles", ()) or ())

    has_enc_here = any(
        getattr(e, "id", None)
        and getattr(e, "location", None) == loc.id
        and e.id not in done_enc
        for e in ir_encounters
    )
    has_obs_here = any(
        getattr(o, "id", None)
        and getattr(o, "location", None) == loc.id
        and o.id not in done_obs
        for o in ir_obstacles
    )
    can_rest_here = bool(getattr(loc, "rest_allowed", False))
    all_encs = [e.id for e in ir_encounters if getattr(e, "id", None)]
    trials_left = any(eid not in done_enc for eid in dict.fromkeys(all_encs))

    return [
        CommuneQuestion(
            id="danger_here",
            prompt=f"Does an unresolved threat wait in {loc.name}?",
            answer="yes" if has_enc_here else "no",
            detail=f"{'Yes' if has_enc_here else 'No'} — {loc.name} {'holds an unresolved encounter' if has_enc_here else 'has no active encounter'}.",
        ),
        CommuneQuestion(
            id="obstacle_here",
            prompt=f"Does an unresolved obstacle bar the way in {loc.name}?",
            answer="yes" if has_obs_here else "no",
            detail=f"{'Yes' if has_obs_here else 'No'} — {loc.name} {'has an unresolved obstacle' if has_obs_here else 'has no unresolved obstacle'}.",
        ),
        CommuneQuestion(
            id="safe_rest_here",
            prompt=f"Is {loc.name} safe for a Long Rest?",
            answer="yes" if can_rest_here else "no",
            detail=f"{'Yes' if can_rest_here else 'No'} — resting is {'permitted' if can_rest_here else 'not permitted'} in {loc.name}.",
        ),
        CommuneQuestion(
            id="trials_remaining",
            prompt="Do unresolved encounters still remain along this adventure?",
            answer="yes" if trials_left else "no",
            detail=f"{'Yes' if trials_left else 'No'} — unresolved encounters {'still remain' if trials_left else 'are all resolved'}.",
        ),
        CommuneQuestion(
            id="beyond_divine_ken",
            prompt="What hidden mortal whim lies beyond the deity's knowledge?",
            answer="unclear",
            detail="Unclear — this matter lies beyond the deity's knowledge (SRD 5.2 p. 116).",
        ),
    ]


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    rows: list[WorldActionView] = []
    # 1. Pending confirmation before spend.
    pending = session.equipment_state.get(COMMUNE_PENDING_KEY)
    if isinstance(pending, dict):
        cid = str(pending.get("caster_id", ""))
        mode = str(pending.get("mode", "paid"))
        caster = units.get(cid)
        if caster is not None and not caster.dead and caster.hp > 0:
            rows.append(WorldActionView(
                id=f"spell-w5:commune:{cid}:confirm:{mode}",
                label=f"Confirm Commune ({caster.name}, {mode})",
                verb="utility_spell",
                enabled=True,
                reason=None,
            ))
            rows.append(WorldActionView(
                id=f"spell-w5:commune:{cid}:cancel",
                label=f"Cancel Commune ({caster.name}, no cost)",
                verb="utility_spell",
                enabled=True,
                reason=None,
            ))
            return rows
        session.equipment_state.pop(COMMUNE_PENDING_KEY, None)

    # 2. Active 1-minute Commune session (up to 3 yes/no questions).
    active = session.equipment_state.get(COMMUNE_ACTIVE_KEY)
    if isinstance(active, dict):
        if int(active.get("expires_round", 0)) <= session.elapsed_rounds or int(active.get("questions_remaining", 0)) <= 0:
            session.equipment_state.pop(COMMUNE_ACTIVE_KEY, None)
        else:
            cid = str(active.get("caster_id", ""))
            caster = units.get(cid)
            if caster is not None and not caster.dead and caster.hp > 0:
                rem = int(active.get("questions_remaining", 0))
                for q in commune_questions(session):
                    rows.append(WorldActionView(
                        id=f"spell-w5:commune:{cid}:ask:{q.id}",
                        label=f"Commune ({rem} left): {q.prompt}",
                        verb="utility_spell",
                        enabled=True,
                        reason=None,
                    ))
                rows.append(WorldActionView(
                    id=f"spell-w5:commune:{cid}:end",
                    label=f"End Commune ({caster.name})",
                    verb="utility_spell",
                    enabled=True,
                    reason=None,
                ))
                return rows

    # 3. Entry actions per eligible caster.
    for caster in units.values():
        if caster.dead or caster.hp <= 0 or not _unit_has_commune(caster):
            continue
        base_reason: str | None = None
        if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
            base_reason = f"{caster.name} cannot cast spells right now."
        ok_slot, r_slot, _ = session._w5_slot_status(caster, 5)
        chance = commune_no_answer_chance_pct(get_commune_casts_since_long_rest(session, caster.id))
        chance_note = f", {chance}% no-answer risk" if chance > 0 else ""

        paid_reason = base_reason or r_slot
        rows.append(WorldActionView(
            id=f"spell-w5:commune:{caster.id}:open:paid",
            label=f"Cast Commune ({caster.name}, L5+ slot, 1 min{chance_note})",
            verb="utility_spell",
            enabled=paid_reason is None and ok_slot,
            reason=paid_reason,
        ))
        if can_cast_commune_ritual(caster):
            rows.append(WorldActionView(
                id=f"spell-w5:commune:{caster.id}:open:ritual",
                label=f"Ritual Commune ({caster.name}, 11 min, 0 slots{chance_note})",
                verb="utility_spell",
                enabled=base_reason is None,
                reason=base_reason,
            ))
    return rows


def cast_commune_in_world(session: Any, caster: Unit, *, mode: str) -> dict[str, Any]:
    """Commit Commune (paid L5+ or 11-min Ritual); opens a 3-question 1-minute session if answered."""
    if caster.dead or caster.hp <= 0:
        raise ValueError(f"{caster.name} cannot cast Commune right now.")
    if not _unit_has_commune(caster):
        raise ValueError(f"{caster.name} does not have Commune prepared.")
    if mode not in {"paid", "ritual"}:
        raise ValueError(f"Unsupported Commune casting mode: {mode!r}.")
    if mode == "ritual" and not can_cast_commune_ritual(caster):
        raise ValueError(f"{caster.name} cannot cast Commune as a Ritual.")
    if mode == "paid" and not has_l4_l6_slot(caster, 5):
        raise ValueError("Requires a Level 5+ spell slot for paid Commune.")

    session.equipment_state.pop(COMMUNE_PENDING_KEY, None)
    spent_rank = 0
    if mode == "paid":
        spent_rank = spend_l4_l6_slot(caster, 5)
        rounds = COMMUNE_PAID_CAST_ROUNDS
    else:
        rounds = COMMUNE_RITUAL_CAST_ROUNDS
    if hasattr(session, "_elapse"):
        session._elapse(rounds)
    else:
        session.elapsed_rounds += rounds

    prior_casts = get_commune_casts_since_long_rest(session, caster.id)
    chance_pct = commune_no_answer_chance_pct(prior_casts)
    roll_pct: int | None = None
    answered = True
    if chance_pct > 0:
        roll_pct = int(session.rng.randint(1, 100))
        answered = roll_pct > chance_pct
    new_count = _record_commune_cast(session, caster.id)

    record = {
        "caster_id": caster.id,
        "mode": mode,
        "slot_level": spent_rank,
        "answered": answered,
        "no_answer_chance_pct": chance_pct,
        "roll_pct": roll_pct,
        "cast_number": new_count,
        "questions": [],
        "round": session.elapsed_rounds,
    }
    session.equipment_state.setdefault(COMMUNE_HISTORY_KEY, []).append(record)
    cost_label = f"L{spent_rank} slot, 1 min" if mode == "paid" else "Ritual, 11 min"
    if answered:
        session.equipment_state[COMMUNE_ACTIVE_KEY] = {
            "caster_id": caster.id,
            "mode": mode,
            "questions_remaining": COMMUNE_MAX_QUESTIONS,
            "expires_round": session.elapsed_rounds + COMMUNE_DURATION_ROUNDS,
            "asked": [],
        }
        session._note_learned(
            f"{caster.name} casts Commune ({cost_label}): a divine proxy answers (up to 3 yes/no questions within 1 minute)."
        )
    else:
        session.equipment_state.pop(COMMUNE_ACTIVE_KEY, None)
        session._note_learned(
            f"{caster.name} casts Commune ({cost_label}), but receives no answer "
            f"({chance_pct}% cumulative no-answer chance; rolled {roll_pct})."
        )
    return record


def ask_commune_question(session: Any, caster: Unit, question_id: str) -> dict[str, Any]:
    """Ask one of up to 3 timely yes/no questions during an active Commune session."""
    active = session.equipment_state.get(COMMUNE_ACTIVE_KEY)
    if not isinstance(active, dict) or active.get("caster_id") != caster.id:
        raise ValueError(f"{caster.name} has no active Commune session.")
    if session.elapsed_rounds >= int(active.get("expires_round", 0)):
        session.equipment_state.pop(COMMUNE_ACTIVE_KEY, None)
        raise ValueError("Commune's 1-minute duration has expired.")
    rem = int(active.get("questions_remaining", 0))
    if rem <= 0:
        session.equipment_state.pop(COMMUNE_ACTIVE_KEY, None)
        raise ValueError("All three Commune questions have already been asked.")

    qmap = {q.id: q for q in commune_questions(session)}
    q = qmap.get(question_id)
    if q is None:
        raise ValueError(f"Unsupported Commune question: {question_id!r}.")

    entry = {"question_id": q.id, "prompt": q.prompt, "answer": q.answer, "detail": q.detail}
    asked = [*active.get("asked", []), entry]
    new_rem = rem - 1
    if new_rem <= 0:
        session.equipment_state.pop(COMMUNE_ACTIVE_KEY, None)
    else:
        session.equipment_state[COMMUNE_ACTIVE_KEY] = {
            **active,
            "questions_remaining": new_rem,
            "asked": asked,
        }
    history = session.equipment_state.get(COMMUNE_HISTORY_KEY)
    if isinstance(history, list) and history:
        history[-1]["questions"].append(entry)
    session._note_learned(f"Commune answer ({len(asked)}/{COMMUNE_MAX_QUESTIONS}): {q.detail}")
    return entry


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit,
    target: Unit | None,
    units: dict[str, Unit],
) -> bool:
    """Handle `spell-w5:commune:<caster>:<open:<mode>|confirm:<mode>|cancel|ask:<qid>|end>`."""
    del target, units
    if spell_id != "commune":
        return False
    parts = action_id.split(":", 4)
    verb = parts[3] if len(parts) > 3 else "open"
    arg = parts[4] if len(parts) > 4 else ""
    if verb == "open":
        mode = arg or "paid"
        if mode not in {"paid", "ritual"}:
            raise ValueError(f"Unsupported Commune casting mode: {mode!r}.")
        if mode == "ritual" and not can_cast_commune_ritual(caster):
            raise ValueError(f"{caster.name} cannot cast Commune as a Ritual.")
        if mode == "paid" and not has_l4_l6_slot(caster, 5):
            raise ValueError("Requires a Level 5+ spell slot for paid Commune.")
        session.equipment_state[COMMUNE_PENDING_KEY] = {"caster_id": caster.id, "mode": mode}
        return True
    if verb == "cancel":
        session.equipment_state.pop(COMMUNE_PENDING_KEY, None)
        return True
    if verb == "confirm":
        cast_commune_in_world(session, caster, mode=arg or "paid")
        return True
    if verb == "ask":
        ask_commune_question(session, caster, arg)
        return True
    if verb == "end":
        session.equipment_state.pop(COMMUNE_ACTIVE_KEY, None)
        return True
    raise ValueError(f"Malformed Commune action: {action_id!r}.")


def tick_effects(session: Any, rounds: int) -> None:
    if rounds <= 0:
        return
    active = session.equipment_state.get(COMMUNE_ACTIVE_KEY)
    if isinstance(active, dict) and int(active.get("expires_round", 0)) <= session.elapsed_rounds + rounds:
        session.equipment_state.pop(COMMUNE_ACTIVE_KEY, None)
