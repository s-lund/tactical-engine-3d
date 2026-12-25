"""Contact Other Plane (Level 5 Divination, Warlock and Wizard) — exploration cast (TKT-115).

Canonical source: Spell Descriptions -> Contact Other Plane (p. 119),
Spellcasting -> Casting a Spell -> Rituals (p. 105), Classes -> Warlock ->
Contact Patron (p. 72), Classes -> Wizard -> Ritual Adept, rules/SRD_CC_v5.2.pdf;
attribution in repo-root NOTICE. Answers come from the campaign's own state:
adaptation A2 in docs/c5-l4-l6-spell-adaptations.md.
"""
from __future__ import annotations

from typing import Any

from adventure.world_spells_l4_l6.commune import CommuneQuestion, commune_questions
from models import Unit, WorldActionView
from srd.c5_l4_l6_spells import available_l4_l6_ranks, spend_l4_l6_slot
from srd.c5_warlock import consume_warlock_free_cast, warlock_free_cast_available
from srd.classes import kit_of_kind
from srd.dice import Dice
from srd.saves import resolve_save

SPELL_ID = "contact_other_plane"
PENDING_KEY = "contact_other_plane_pending"
ACTIVE_KEY = "contact_other_plane_active"
SAVE_DC = 15
MAX_QUESTIONS = 5
DURATION_ROUNDS = 10  # 1 minute.
CAST_ROUNDS = {"paid": 10, "patron": 10, "ritual": 110}  # A Ritual takes 10 minutes longer.


def _prepared(unit: Unit) -> bool:
    chosen = unit.spell_selection.prepared if unit.spell_selection is not None else ()
    return SPELL_ID in unit.granted_abilities or SPELL_ID in chosen


def _in_spellbook(unit: Unit) -> bool:
    return (kit_of_kind(unit.kind, unit.class_kit) == "wizard" and unit.spell_selection is not None
            and SPELL_ID in [*unit.spell_selection.spellbook, *unit.spell_selection.savant])


def _modes(unit: Unit) -> list[str]:
    """Contact Patron needs the feature, a slot needs preparation, and a Wizard may read a Ritual."""
    modes = []
    if warlock_free_cast_available(unit, SPELL_ID):
        modes.append("patron")
    if _prepared(unit):
        modes.append("paid")
    if _prepared(unit) or _in_spellbook(unit):
        modes.append("ritual")
    return modes


def contact_questions(session: Any) -> list[CommuneQuestion]:
    location = session._location()
    containers = [session.ir.container(ref) for ref in location.contains if ref.startswith("container.")]
    hidden = any((c.hidden_under or c.perception_dc) and c.id not in session.revealed_containers for c in containers)
    return [
        *(q for q in commune_questions(session) if q.id != "beyond_divine_ken"),
        CommuneQuestion("hidden_here", f"Is something still hidden in {location.name}?", "yes" if hidden else "no", ""),
        CommuneQuestion("fate", "Will we all live to see this finished?", "unclear", ""),
    ]


def _active(session: Any) -> dict[str, Any] | None:
    active = session.equipment_state.get(ACTIVE_KEY)
    return active if isinstance(active, dict) else None


def utility_actions(session: Any, units: dict[str, Unit]) -> list[WorldActionView]:
    def row(caster: Unit, suffix: str, label: str, reason: str | None = None) -> WorldActionView:
        return WorldActionView(id=f"spell-w5:{SPELL_ID}:{caster.id}:{suffix}", label=label,
                               verb="utility_spell", enabled=reason is None, reason=reason)

    active = _active(session)
    if active and active["caster_id"] in units:
        caster = units[active["caster_id"]]
        left = MAX_QUESTIONS - len(active["asked"])
        return [
            *(row(caster, f"ask:{q.id}", f"Contact Other Plane ({left} left): {q.prompt}")
              for q in contact_questions(session) if q.id not in active["asked"]),
            row(caster, "end", f"End Contact Other Plane ({caster.name})"),
        ]
    pending = session.equipment_state.get(PENDING_KEY)
    if isinstance(pending, dict) and pending.get("caster_id") in units:
        caster = units[pending["caster_id"]]
        risk = ("your patron answers safely" if pending["mode"] == "patron"
                else f"INT save DC {SAVE_DC}, or 6d6 Psychic and Incapacitated until a Long Rest")
        return [row(caster, "confirm", f"Confirm Contact Other Plane ({caster.name}: {risk})"),
                row(caster, "cancel", f"Cancel Contact Other Plane ({caster.name}, no cost)")]
    rows = []
    for caster in units.values():
        if caster.dead or caster.hp <= 0:
            continue
        blocked = None if session._w4_caster_eligible(caster) else f"{caster.name} cannot cast spells right now."
        ranks = available_l4_l6_ranks(caster, 5)
        for mode in _modes(caster):
            detail = {"patron": "Contact Patron, no slot, 1 min", "ritual": "Ritual, 11 min, no slot",
                      "paid": f"L{ranks[0] if ranks else 5} slot, 1 min"}[mode]
            reason = blocked or ("No level 5+ spell slots remaining." if mode == "paid" and not ranks else None)
            rows.append(row(caster, f"open:{mode}", f"Cast Contact Other Plane ({caster.name}, {detail})", reason))
    return rows


def _cast(session: Any, caster: Unit, mode: str) -> None:
    if mode not in _modes(caster):
        raise ValueError(f"{caster.name} cannot cast Contact Other Plane that way.")
    if mode == "paid":
        how = f"L{spend_l4_l6_slot(caster, 5)} slot, 1 minute"
    elif mode == "patron":
        consume_warlock_free_cast(caster, SPELL_ID)
        how = "Contact Patron, 1 minute"
    else:
        how = "Ritual, 11 minutes"
    session._elapse(CAST_ROUNDS[mode])
    lead = f"{caster.name} casts Contact Other Plane ({how})"
    if mode != "patron":
        dice = Dice(session.rng)
        save = resolve_save(dice, target=caster, score=caster.intelligence, dc=SAVE_DC, ability="INT",
                            units=session._resource_units().values())
        if not save.success:
            _break_mind(session, caster, dice, f"{lead} but fails the save (INT {save.total} vs DC {SAVE_DC})")
            return
        lead += f" and holds firm (INT {save.total} vs DC {SAVE_DC})"
    else:
        lead += " and automatically succeeds"
    session.equipment_state[ACTIVE_KEY] = {
        "caster_id": caster.id, "asked": [], "expires_round": session.elapsed_rounds + DURATION_ROUNDS}
    session._note_learned(f"{lead}. The entity will answer up to {MAX_QUESTIONS} questions.")


def _break_mind(session: Any, caster: Unit, dice: Dice, lead: str) -> None:
    from game import GameSession

    simulation = GameSession(rng=session.rng)
    simulation.clear_arena()
    simulation.units = session._resource_units()
    dealt = simulation._hurt(caster, dice.roll(6, 6), dice, damage_type="psychic", spell=SPELL_ID)
    from srd.status import sync_status

    # `permanent` keeps the clock from ending it; a Long Rest or Greater Restoration does.
    caster.status_sources.append({
        "spell": SPELL_ID, "source": caster.id, "side": caster.controller, "conditions": ["incapacitated"],
        "rounds": 1, "concentration": False, "slot": 5, "permanent": True})
    sync_status(caster)
    simulation._end_concentration(caster.id)
    session._w5_sync_hp(caster)
    session._note_learned(f"{lead}: {dealt} Psychic damage, and Incapacitated until a Long Rest or Greater Restoration.")


def handle_action(session: Any, action_id: str, *, spell_id: str, caster: Unit, target: Any,
                  units: dict[str, Unit]) -> bool:
    """`spell-w5:contact_other_plane:<caster>:<open:<mode>|confirm|cancel|ask:<question>|end>`."""
    del target, units
    if spell_id != SPELL_ID:
        return False
    verb, argument = [*action_id.split(":")[3:], "", ""][:2]
    state = session.equipment_state
    if verb == "open":
        if argument not in _modes(caster) or (argument == "paid" and not available_l4_l6_ranks(caster, 5)):
            raise ValueError(f"{caster.name} cannot cast Contact Other Plane that way.")
        state[PENDING_KEY] = {"caster_id": caster.id, "mode": argument}
    elif verb == "cancel":
        state.pop(PENDING_KEY, None)
    elif verb == "confirm" and (state.get(PENDING_KEY) or {}).get("caster_id") == caster.id:
        _cast(session, caster, state.pop(PENDING_KEY)["mode"])
    elif verb == "end":
        state.pop(ACTIVE_KEY, None)
    elif verb == "ask" and (_active(session) or {}).get("caster_id") == caster.id:
        active = _active(session)
        question = next((q for q in contact_questions(session)
                         if q.id == argument and q.id not in active["asked"]), None)
        if question is None:
            raise ValueError("Choose one of the offered questions.")
        # A new dict, so a snapshot taken earlier never changes with it.
        asked = [*active["asked"], question.id]
        session._note_learned(f"Contact Other Plane ({len(asked)}/{MAX_QUESTIONS}): "
                              f"{question.prompt} “{question.answer.capitalize()}.”")
        if len(asked) >= MAX_QUESTIONS:
            state.pop(ACTIVE_KEY, None)
        else:
            state[ACTIVE_KEY] = {**active, "asked": asked}
    else:
        raise ValueError(f"Contact Other Plane is not ready for that: {action_id!r}.")
    return True


def tick_effects(session: Any, rounds: int) -> None:
    active = _active(session)
    if active and active["expires_round"] <= session.elapsed_rounds + rounds:
        session.equipment_state.pop(ACTIVE_KEY, None)
