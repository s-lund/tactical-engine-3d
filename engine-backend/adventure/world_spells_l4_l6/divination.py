"""Divination (Level 4 Divination Ritual) — exploration world consumer (TKT-69).

Canonical source: Spell Descriptions -> Divination (p. 125),
Spellcasting -> Rituals (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptation contracts A2 (authored topic menu) + A4 (25 GP consumed incense)
in docs/c5-l4-l6-spell-adaptations.md; attribution in repo-root NOTICE.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.divination import (
    DIVINATION_COST_GP,
    DIVINATION_PAID_ROUNDS,
    DIVINATION_RITUAL_ROUNDS,
    DIVINATION_WINDOW_DAYS,
    can_cast_divination_ritual,
    divination_no_answer_chance_pct,
    record_unit_divination_cast,
    reset_unit_divination_casts,
    unit_divination_casts,
)

DIVINATION_STATE_KEY = "divination_state"
DIVINATION_PENDING_KEY = "divination_pending"
DIVINATION_HISTORY_KEY = "divination_findings"


@dataclass(frozen=True)
class DivinationTopic:
    id: str
    label: str
    window_days: int
    answer: str


def _unit_has_divination(unit: Unit) -> bool:
    if "divination" in (unit.granted_abilities or ()):
        return True
    sel = unit.spell_selection
    if sel is None:
        return False
    if "divination" in (sel.prepared or ()):
        return True
    return (unit.class_kit or "").lower() == "wizard" and "divination" in (sel.spellbook or ())


def _session_last_rest_round(session: Any) -> int:
    return int(getattr(session, "last_rest_round", 0) or 0)


def _caster_unit(session: Any, caster_id: str) -> Unit | None:
    units_fn = getattr(session, "_resource_units", None)
    if callable(units_fn):
        units = units_fn()
        if isinstance(units, dict):
            return units.get(caster_id)
    return None


def get_divination_casts_since_long_rest(session: Any, caster_id: str) -> int:
    """Return casts since the last Long Rest; shares count across combat & exploration."""
    last_rest = _session_last_rest_round(session)
    eq_count = 0
    state = session.equipment_state.get(DIVINATION_STATE_KEY)
    if isinstance(state, dict):
        rec = state.get(caster_id)
        if isinstance(rec, dict):
            if int(rec.get("last_rest_round", -1)) == last_rest:
                eq_count = max(0, int(rec.get("casts", 0)))
    unit = _caster_unit(session, caster_id)
    unit_count = unit_divination_casts(unit) if unit is not None else 0
    return max(eq_count, unit_count)


def _record_divination_cast(session: Any, caster_id: str) -> int:
    """Increment and persist the per-caster repeat counter for the current Long Rest window."""
    prior = get_divination_casts_since_long_rest(session, caster_id)
    state = session.equipment_state.setdefault(DIVINATION_STATE_KEY, {})
    new_count = prior + 1
    state[caster_id] = {
        "casts": new_count,
        "last_rest_round": _session_last_rest_round(session),
    }
    unit = _caster_unit(session, caster_id)
    if unit is not None:
        record_unit_divination_cast(unit, new_count)
    return new_count


def reset_divination_on_long_rest(session: Any, caster_id: str | None = None) -> None:
    """Explicitly clear cumulative Divination counters (also happens automatically on Long Rest)."""
    state = session.equipment_state.get(DIVINATION_STATE_KEY)
    if isinstance(state, dict):
        if caster_id is None:
            session.equipment_state.pop(DIVINATION_STATE_KEY, None)
        else:
            state.pop(caster_id, None)
    units_fn = getattr(session, "_resource_units", None)
    if callable(units_fn):
        for uid, unit in units_fn().items():
            if caster_id is None or uid == caster_id:
                reset_unit_divination_casts(unit)


def _location_threats(session: Any, loc: Any) -> list[str]:
    done = set(getattr(session, "completed_encounters", set()) or ())
    threats: list[str] = []
    enc_id = getattr(loc, "encounter_id", None)
    if enc_id and enc_id not in done:
        threats.append(f"unresolved encounter ({enc_id})")
    for obs in getattr(loc, "obstacles", ()) or ():
        obs_id = getattr(obs, "id", "")
        if obs_id and obs_id not in set(getattr(session, "resolved_obstacles", set()) or ()):
            threats.append(f"obstacle ({getattr(obs, 'name', obs_id)})")
    return threats


def divination_topics(session: Any) -> list[DivinationTopic]:
    """Build deterministic, authored 7-day event topics grounded in live WorldSession state (A2)."""
    loc = session._location()
    topics: list[DivinationTopic] = []

    here_threats = _location_threats(session, loc)
    if here_threats:
        here_answer = f"Within {loc.name}, danger awaits within 7 days: " + ", ".join(here_threats) + "."
    else:
        here_answer = f"{loc.name} holds no active unresolved encounter within the next 7 days."
    topics.append(DivinationTopic(
        id="current_site_omen",
        label=f"Omen for {loc.name} (within 7 days)",
        window_days=DIVINATION_WINDOW_DAYS,
        answer=here_answer,
    ))

    for ex in (getattr(loc, "exits", ()) or ())[:4]:
        dest = session.ir.location(ex.to) if hasattr(session, "ir") and hasattr(session.ir, "location") else None
        if dest is None:
            continue
        dest_threats = _location_threats(session, dest)
        if dest_threats:
            ans = f"Traveling toward {dest.name} within 7 days meets " + ", ".join(dest_threats) + "."
        elif getattr(dest, "rest_allowed", False):
            ans = f"The road to {dest.name} leads to shelter where the party may safely rest within 7 days."
        else:
            ans = f"The path to {dest.name} shows no unresolved combat encounter within 7 days."
        topics.append(DivinationTopic(
            id=f"route:{dest.id}",
            label=f"Outcome of heading to {dest.name} (within 7 days)",
            window_days=DIVINATION_WINDOW_DAYS,
            answer=ans,
        ))

    completed = set(getattr(session, "completed_encounters", set()) or ())
    all_encs = [
        getattr(l, "encounter_id", None)
        for l in (getattr(getattr(session, "ir", None), "locations", ()) or ())
        if getattr(l, "encounter_id", None)
    ]
    remaining = [e for e in dict.fromkeys(all_encs) if e not in completed]
    title = getattr(getattr(session, "ir", None), "title", "the adventure")
    if remaining:
        horizon_answer = f"In {title}, {len(remaining)} unresolved trial(s) still lie ahead within 7 days ({', '.join(remaining[:3])})."
    else:
        horizon_answer = f"In {title}, the primary trials along this route are already resolved."
    topics.append(DivinationTopic(
        id="quest_horizon",
        label="Primary objective outlook (within 7 days)",
        window_days=DIVINATION_WINDOW_DAYS,
        answer=horizon_answer,
    ))
    return topics


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    """Expose Divination paid/ritual entry actions and (when open) authored topic + Cancel choices."""
    rows: list[WorldActionView] = []
    pending = session.equipment_state.get(DIVINATION_PENDING_KEY)
    if isinstance(pending, dict):
        caster_id = str(pending.get("caster_id", ""))
        mode = str(pending.get("mode", "paid"))
        caster = units.get(caster_id)
        if caster is not None and not caster.dead and caster.hp > 0:
            for topic in divination_topics(session):
                rows.append(WorldActionView(
                    id=f"spell-w5:divination:{caster_id}:ask:{mode}:{topic.id}",
                    label=f"Divination ({caster.name}, {mode}): {topic.label}",
                    verb="utility_spell",
                    enabled=True,
                    reason=None,
                ))
            rows.append(WorldActionView(
                id=f"spell-w5:divination:{caster_id}:cancel",
                label=f"Cancel Divination ({caster.name}, no cost)",
                verb="utility_spell",
                enabled=True,
                reason=None,
            ))
            return rows
        session.equipment_state.pop(DIVINATION_PENDING_KEY, None)

    for caster in units.values():
        if caster.dead or caster.hp <= 0 or not _unit_has_divination(caster):
            continue
        base_reason: str | None = None
        if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
            base_reason = f"{caster.name} cannot cast spells right now."
        ok_gp, r_gp, _ = session._w5_gp_afford(DIVINATION_COST_GP, "incense")
        ok_slot, r_slot, _ = session._w5_slot_status(caster, 4)
        chance = divination_no_answer_chance_pct(get_divination_casts_since_long_rest(session, caster.id))
        chance_note = f", {chance}% no-answer risk" if chance > 0 else ""

        paid_reason = base_reason or r_gp or r_slot
        rows.append(WorldActionView(
            id=f"spell-w5:divination:{caster.id}:paid",
            label=f"Cast Divination ({caster.name}, L4+ slot, {DIVINATION_COST_GP} gp incense{chance_note})",
            verb="utility_spell",
            enabled=paid_reason is None and ok_gp and ok_slot,
            reason=paid_reason,
        ))
        if can_cast_divination_ritual(caster):
            ritual_reason = base_reason or r_gp
            rows.append(WorldActionView(
                id=f"spell-w5:divination:{caster.id}:ritual",
                label=f"Ritual Divination ({caster.name}, 10 min, 0 slots, {DIVINATION_COST_GP} gp incense{chance_note})",
                verb="utility_spell",
                enabled=ritual_reason is None and ok_gp,
                reason=ritual_reason,
            ))
    return rows


def cast_divination_in_world(
    session: Any,
    caster: Unit,
    *,
    mode: str,
    topic_id: str,
) -> dict[str, Any]:
    """Validate and execute Divination (paid or ritual) against an authored 7-day topic."""
    if caster.dead or caster.hp <= 0:
        raise ValueError(f"{caster.name} cannot cast Divination right now.")
    if not _unit_has_divination(caster):
        raise ValueError(f"{caster.name} does not have Divination prepared.")
    if mode not in {"paid", "ritual"}:
        raise ValueError(f"Unsupported Divination casting mode: {mode!r}.")
    if mode == "ritual" and not can_cast_divination_ritual(caster):
        raise ValueError(f"{caster.name} cannot cast Divination as a Ritual.")
    if mode == "paid" and not has_l4_l6_slot(caster, 4):
        raise ValueError("Requires a Level 4+ spell slot for paid Divination.")

    # Validate topic BEFORE spending GP, slot, time, or incrementing repeat counter.
    topics = {t.id: t for t in divination_topics(session)}
    topic = topics.get(topic_id)
    if topic is None or topic.window_days > DIVINATION_WINDOW_DAYS:
        raise ValueError(f"Unsupported or out-of-window Divination topic: {topic_id!r}.")

    ok_gp, r_gp, _ = session._w5_gp_afford(DIVINATION_COST_GP, "incense")
    if not ok_gp:
        raise ValueError(r_gp or f"Requires {DIVINATION_COST_GP} GP of incense for Divination.")

    # All preconditions passed -> commit costs atomically.
    session.equipment_state.pop(DIVINATION_PENDING_KEY, None)
    session._w5_gp_spend(DIVINATION_COST_GP, "incense")
    spent_rank = 0
    if mode == "paid":
        spent_rank = spend_l4_l6_slot(caster, 4)
        rounds = DIVINATION_PAID_ROUNDS
    else:
        rounds = DIVINATION_RITUAL_ROUNDS
    if hasattr(session, "_elapse"):
        session._elapse(rounds)
    else:
        session.elapsed_rounds += rounds

    prior_casts = get_divination_casts_since_long_rest(session, caster.id)
    chance_pct = divination_no_answer_chance_pct(prior_casts)
    roll_pct: int | None = None
    answered = True
    if chance_pct > 0:
        roll_pct = int(session.rng.randint(1, 100))
        answered = roll_pct > chance_pct
    new_count = _record_divination_cast(session, caster.id)

    finding = {
        "caster_id": caster.id,
        "mode": mode,
        "slot_level": spent_rank,
        "topic_id": topic.id,
        "answered": answered,
        "answer": topic.answer if answered else None,
        "no_answer_chance_pct": chance_pct,
        "roll_pct": roll_pct,
        "cast_number": new_count,
        "round": session.elapsed_rounds,
    }
    session.equipment_state.setdefault(DIVINATION_HISTORY_KEY, []).append(finding)
    cost_label = f"L{spent_rank} slot" if mode == "paid" else "Ritual (10 min)"
    if answered:
        session._note_learned(
            f"{caster.name} casts Divination ({cost_label}, {DIVINATION_COST_GP} gp incense): {topic.answer}"
        )
    else:
        session._note_learned(
            f"{caster.name} casts Divination ({cost_label}, {DIVINATION_COST_GP} gp incense), "
            f"but the omen falls silent ({chance_pct}% cumulative no-answer chance; rolled {roll_pct})."
        )
    return finding


def handle_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Unit,
    target: Unit | None,
    units: dict[str, Unit],
) -> bool:
    """Handle `spell-w5:divination:<caster>:<paid|ritual|cancel|ask:<mode>:<topic>>`."""
    del target, units
    if spell_id != "divination":
        return False
    parts = action_id.split(":", 5)
    verb = parts[3] if len(parts) > 3 else "paid"
    if verb == "cancel":
        session.equipment_state.pop(DIVINATION_PENDING_KEY, None)
        return True
    if verb == "ask":
        if len(parts) < 6:
            raise ValueError(f"Malformed Divination action: {action_id!r}.")
        mode, topic_id = parts[4], parts[5]
        cast_divination_in_world(session, caster, mode=mode, topic_id=topic_id)
        return True
    mode = verb
    if mode not in {"paid", "ritual"}:
        raise ValueError(f"Unsupported Divination casting mode: {mode!r}.")
    if mode == "ritual" and not can_cast_divination_ritual(caster):
        raise ValueError(f"{caster.name} cannot cast Divination as a Ritual.")
    if mode == "paid" and not has_l4_l6_slot(caster, 4):
        raise ValueError("Requires a Level 4+ spell slot for paid Divination.")
    ok_gp, r_gp, _ = session._w5_gp_afford(DIVINATION_COST_GP, "incense")
    if not ok_gp:
        raise ValueError(r_gp or f"Requires {DIVINATION_COST_GP} GP of incense for Divination.")
    session.equipment_state[DIVINATION_PENDING_KEY] = {"caster_id": caster.id, "mode": mode}
    return True


def handle_world_action(session: Any, action_id: str) -> bool:
    """Handle `divination:ask:<caster>:<mode>:<topic_id>` and `divination:cancel:<caster>`."""
    if not action_id.startswith("divination:"):
        return False
    parts = action_id.split(":", 4)
    verb = parts[1] if len(parts) > 1 else ""
    if verb == "cancel":
        session.equipment_state.pop(DIVINATION_PENDING_KEY, None)
        return True
    if verb == "ask" and len(parts) == 5:
        _, _, caster_id, mode, topic_id = parts
        units = session._resource_units()
        caster = units.get(caster_id)
        if caster is None:
            raise ValueError("Caster not found in party.")
        if hasattr(session, "_w4_caster_eligible") and not session._w4_caster_eligible(caster):
            raise ValueError(f"{caster.name} cannot cast spells right now.")
        cast_divination_in_world(session, caster, mode=mode, topic_id=topic_id)
        return True
    raise ValueError(f"Malformed Divination action: {action_id!r}.")
