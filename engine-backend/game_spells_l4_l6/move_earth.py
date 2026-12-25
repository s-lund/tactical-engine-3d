"""Move Earth combat choices and timing. Spell Descriptions, rules/SRD_CC_v5.2.pdf p. 151."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, Unit, Vec2
from srd.c5_l4_l6_spells import has_l4_l6_slot
from srd.spells_l4_l6.move_earth import (
    DURATION_ROUNDS, FOLLOWUP_ID, MOVE_EARTH_ID, PRESETS, STEP_ROUNDS,
    complete_change, granted_followups, plan_change,
)

if TYPE_CHECKING:
    from game import GameSession


_IDS = (MOVE_EARTH_ID, FOLLOWUP_ID)


def _plans(session: GameSession, caster: Unit, x: int, y: int):
    for preset in PRESETS:
        try:
            yield plan_change(session, caster, x, y, preset)
        except ValueError:
            continue


def valid_area_origins(session: GameSession, caster: Unit, ability: Any):
    if ability.id not in _IDS:
        return None
    if ability.id == FOLLOWUP_ID and not granted_followups(caster):
        return []
    return [
        (x, y)
        for x in range(session.grid.width)
        for y in range(session.grid.height)
        if _legal_origin(session, caster, x, y)
    ]


def _legal_origin(session: GameSession, caster: Unit, x: int, y: int) -> bool:
    # All presets share the same area and material checks.
    try:
        plan_change(session, caster, x, y, "raise")
    except ValueError:
        return False
    return True


def area_preview(session: GameSession, caster: Unit, ability: Any, aim: Vec2):
    if ability.id not in _IDS:
        return None
    plan = next(_plans(session, caster, aim.x, aim.y), None)
    return ([tuple(cell) for cell in plan["tiles"]] if plan else []), []


def resolve_move_earth(
    session: GameSession, caster: Unit, ability: Any, _targets=(), *, aim: Vec2 | None = None,
) -> GameState:
    if aim is None:
        raise ValueError("Choose an area of earth.")
    if ability.id == FOLLOWUP_ID:
        if not granted_followups(caster):
            raise ValueError("You cannot start another change yet.")
    elif not has_l4_l6_slot(caster, 6):
        raise ValueError("No level 6+ spell slot available.")
    plans = {p["preset"]: p for p in _plans(session, caster, aim.x, aim.y)}
    if not plans:
        raise ValueError("Choose dirt, sand or clay within 120 feet.")
    choice, _ = choose(
        caster, "move_earth_shape", "Move Earth",
        "How should the ground change? Concentrate for 10 minutes to finish. Skip to cancel.",
        [DecisionOption(id=name, label=name.title()) for name in plans],
    )
    if choice == "skip":
        session._disarm()
        return session.to_state()
    if choice not in plans:
        raise ValueError("Choose an available terrain change.")
    if ability.id == MOVE_EARTH_ID:
        session._spend_l4_l6_cast(caster, ability)
        session._begin_concentration(caster, ability, [caster])
        caster.concentration_rounds_left = DURATION_ROUNDS
    if session.arena_encounter_id:
        plans[choice]["encounter_id"] = session.arena_encounter_id
    caster.spell_modifiers[MOVE_EARTH_ID] = {"plan": plans[choice], "remaining": STEP_ROUNDS}
    session._disarm()
    session.show_deployment_zone = False
    session._push_log("spell", actor=caster.name, attack_name="Move Earth",
                      text=f"{caster.name} starts reshaping the ground at ({aim.x}, {aim.y}). "
                           f"{choice.title()} takes 100 rounds.")
    return session.to_state()


def tick_move_earth(session: GameSession, caster: Unit) -> None:
    """Run after the native decrement, including the final round before expiry."""
    work = caster.spell_modifiers.get(MOVE_EARTH_ID)
    if not work:
        return
    work["remaining"] -= 1
    if work["remaining"] > 0:
        return
    plan = caster.spell_modifiers.pop(MOVE_EARTH_ID)["plan"]
    callback = getattr(session, "complete_move_earth", None)
    if callback is not None and (
        not session.arena_encounter_id or plan.get("encounter_id") != session.arena_encounter_id
    ):
        callback(plan)
        return
    complete_change(session, plan)
    session._refresh_area_projection()
    session._refresh_visibility()
    if session.selected_unit_id in session.units:
        session._recompute_reachable(session.units[session.selected_unit_id])
    session._push_log("spell", actor=caster.name, attack_name="Move Earth",
                      text=f"{plan['preset'].title()} complete at ({plan['x']}, {plan['y']}).")


def on_end_concentration(session: GameSession, caster_id: str, ability_id: str, **_kwargs) -> None:
    if ability_id == MOVE_EARTH_ID and caster_id in session.units:
        session.units[caster_id].spell_modifiers.pop(MOVE_EARTH_ID, None)


RESOLVERS = (
    ResolverEntry(
        name="c5_l4_l6:move_earth", phase="mixin", order=220,
        match=lambda ability: ability.id in _IDS, resolve=resolve_move_earth,
        group="c5_l4_l6", catalog_ids=_IDS,
    ),
)
