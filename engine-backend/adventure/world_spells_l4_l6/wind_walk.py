"""Exploration consumer for Wind Walk. Spell Descriptions, rules/SRD_CC_v5.2.pdf p. 174.

Adaptation A1 (docs/c5-l4-l6-spell-adaptations.md): clouds follow authored routes.
A party made only of clouds covers overland routes at ten times walking speed
(Fly Speed 300 feet against Speed 30). The slowest traveler sets the pace, so a
mixed party gains nothing. Locations with an overland exit count as open sky.
"""
from __future__ import annotations

from adventure.resources import stand_outside_combat
from models import WorldActionView
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.wind_walk import (
    CAST_ROUNDS, CHANGE_ROUNDS, FLY_FEET, FORM_REASON, HEIGHTS, ID, LABEL, LOW_CEILING_FEET,
    MAX_COMPANIONS, advance, begin, change_form, in_cloud, set_height, state,
)

PENDING = "wind_walk_pending"
FORM = "spell-wind-walk"
SPEEDUP = FLY_FEET // 30
FREE_VERBS = {"travel", "light", "dialogue", "stash", "walkaway"}
_HALFDAY = 12 * 600


def open_sky(session, location_id: str | None = None) -> bool:
    location = session.ir.location(location_id or session.location_id)
    return any(exit_spec.via == "travel" for exit_spec in location.exits)


def heights(session):
    return HEIGHTS if open_sky(session) else tuple(h for h in HEIGHTS if h <= LOW_CEILING_FEET)


def _living(units):
    return [u for u in units.values() if u.hp > 0 and not u.dead]


def _hovering(units):
    return [u for u in _living(units) if (state(u) or {}).get("phase") == "cloud"]


def _companions(caster, units):
    return [u for u in _living(units) if u.id != caster.id][:MAX_COMPANIONS]


def _row(action_id, label, reason=None):
    return WorldActionView(id=action_id, label=label, verb="utility_spell",
                           enabled=reason is None, reason=reason)


def utility_actions(session, units):
    rows = []
    pending = session.equipment_state.get(PENDING)
    caster = units.get(pending["caster_id"]) if isinstance(pending, dict) else None
    if caster is not None and session._w4_caster_eligible(caster):
        prefix = f"spell-w5:{ID}:{caster.id}"
        names = [u.name for u in _companions(caster, units) if u.id in pending["ids"]]
        rows.append(_row(f"{prefix}:cast", f"{LABEL} — cast on {', '.join([caster.name, *names])}"))
        for unit in _companions(caster, units):
            verb = "leave out" if unit.id in pending["ids"] else "include"
            rows.append(_row(f"{prefix}:toggle:{unit.id}", f"{LABEL} — {verb} {unit.name}"))
        rows.append(_row(f"{prefix}:cancel", f"{LABEL} — cancel"))
    else:
        for unit in units.values():
            if ID not in unit.granted_abilities or not session._w4_caster_eligible(unit):
                continue
            rows.append(_row(
                f"spell-w5:{ID}:{unit.id}:open", f"{LABEL} ({unit.name}, 1 minute, 8 hours)",
                None if has_l4_l6_slot(unit, 6) else "No level 6 spell slot remaining."))
    for unit in _living(units):
        phase = (state(unit) or {}).get("phase")
        if phase == "cloud":
            falls = f", then fall {unit.flight_altitude_feet} feet" if unit.flight_altitude_feet else ""
            rows.append(_row(f"{FORM}:revert:{unit.id}",
                             f"{LABEL} — {unit.name} reverts (1 minute, Stunned{falls})"))
        elif phase == "solid":
            rows.append(_row(f"{FORM}:cloud:{unit.id}",
                             f"{LABEL} — {unit.name} returns to cloud form (1 minute)"))
        elif phase is not None:
            rows.append(_row(f"{FORM}:wait:{unit.id}", f"{LABEL} — wait 1 minute for {unit.name}"))
    if clouds := _hovering(units):
        for feet in heights(session):
            if any(u.flight_altitude_feet != feet for u in clouds):
                rows.append(_row(f"{FORM}:height:{feet}", (
                    f"{LABEL} — clouds hover at {feet} feet" if feet else f"{LABEL} — clouds land")))
    return rows


def handle_action(session, action_id, *, spell_id, caster, target, units):
    if spell_id != ID:
        return False
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, units)):
        raise ValueError("That Wind Walk choice is unavailable.")
    op, *rest = action_id.split(":")[3:]
    pending = session.equipment_state.get(PENDING)
    if op == "open":
        session.equipment_state[PENDING] = {
            "caster_id": caster.id, "ids": [u.id for u in _companions(caster, units)]}
    elif op == "toggle":
        chosen = set(pending["ids"]) ^ {rest[0]}
        pending["ids"] = [u.id for u in _companions(caster, units) if u.id in chosen]
    elif op == "cancel":
        session.equipment_state.pop(PENDING)
    else:
        session.equipment_state.pop(PENDING)
        travelers = [caster, *(u for u in _companions(caster, units) if u.id in pending["ids"])]
        spend_l4_l6_slot(caster, 6)
        session._elapse(CAST_ROUNDS)
        for unit in travelers:
            if not unit.dead:
                begin(unit, caster.id, session.elapsed_rounds)
        session._note_learned(
            f"{', '.join(u.name for u in travelers)} become wisps of cloud for 8 hours.")
    return True


def handle_world_action(session, action_id):
    if not action_id.startswith(f"{FORM}:"):
        return False
    units = session._resource_units()
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, units)):
        raise ValueError("That Wind Walk choice is unavailable.")
    _, op, value = action_id.split(":", 2)
    if op == "height":
        feet = int(value)
        clouds = _hovering(units)
        climb = max(abs(feet - u.flight_altitude_feet) for u in clouds)
        for unit in clouds:
            set_height(unit, feet)
        session._elapse(max(1, -(-climb // FLY_FEET)))
        session._note_learned(
            f"The clouds hover {feet} feet up." if feet else "The clouds settle to the ground.")
    elif op == "wait":
        session._elapse(CHANGE_ROUNDS)
    else:
        unit = units[value]
        change_form(unit, session.elapsed_rounds)
        session._note_learned(
            f"{unit.name} begins to {'revert' if op == 'revert' else 'return to cloud form'}.")
        session._elapse(CHANGE_ROUNDS)
    return True


def _fall(session, unit, feet):
    """Falling [Hazard] and Feather Fall, rules/SRD_CC_v5.2.pdf pp. 182, 130."""
    for reactor in _living(session._resource_units()):
        if "feather_fall" in reactor.granted_abilities and not in_cloud(reactor) \
                and session._w4_caster_eligible(reactor) \
                and session._w4_slot_status(reactor, "feather_fall", 1)[0]:
            session._w4_spend_slot_or_free(reactor, "feather_fall", 1)
            session._note_learned(f"{reactor.name} casts Feather Fall. {unit.name} lands safely.")
            return
    from game import GameSession
    simulation = GameSession(rng=session.rng)
    simulation.clear_arena()
    simulation.units = {unit.id: unit}
    rolled = session.dice.roll(min(20, feet // 10), 6)
    dealt = simulation._hurt(unit, rolled, session.dice, damage_type="bludgeoning")
    session.party_hp[unit.id] = (unit.hp, unit.hp_max)
    stand_outside_combat(unit)
    session._note_learned(f"{unit.name} falls {feet} feet and takes {dealt} Bludgeoning damage.")


def tick_effects(session, rounds):
    now = session.elapsed_rounds + rounds
    for unit in session._resource_units().values():
        if state(unit) is None:
            continue
        for line in advance(unit, now, lambda actor, feet: _fall(session, actor, feet)):
            session._note_learned(line)


def travel_rounds(session, halfdays: int) -> int:
    """Time for an overland route, flying only while every traveler stays a cloud."""
    full = halfdays * _HALFDAY
    party = _living(session._resource_units())
    if not party or session.escort or any((state(u) or {}).get("phase") != "cloud" for u in party):
        return full
    left = min(state(u)["expires_round"] for u in party) - session.elapsed_rounds
    flying = full // SPEEDUP
    if left >= flying:
        return flying
    return max(0, left) + (full - max(0, left) * SPEEDUP)


def on_arrival(session) -> None:
    """Clouds come down to the ceiling when a route leads under a roof."""
    ceiling = max(heights(session))
    for unit in _hovering(session._resource_units()):
        if unit.flight_altitude_feet > ceiling:
            set_height(unit, ceiling)


def restrict(session, actions):
    """Clouds can only Dash or change form, so other tasks need a solid hero."""
    units = session._resource_units()
    clouds = {u.id for u in _living(units) if in_cloud(u)}
    if not clouds:
        return actions
    solid = any(u.id not in clouds for u in _living(units))
    for row in actions:
        if not row.enabled or row.id.startswith((f"{FORM}:", "rest:", "short-rest:")):
            continue
        actor = next((p for p in row.id.split(":")[1:] if p in units), None)
        if actor in clouds or (actor is None and not solid and row.verb not in FREE_VERBS):
            row.enabled, row.reason = False, (
                FORM_REASON if actor in clouds else "Someone must return to normal form first.")
    return actions
