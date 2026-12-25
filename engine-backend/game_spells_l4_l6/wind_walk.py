"""Combat consumer for Wind Walk. Spell Descriptions, rules/SRD_CC_v5.2.pdf p. 174.

The 1-minute casting is exploration only. Travelers who enter a fight keep their
form, height and remaining time, and change form with a Magic action.
"""
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from game_playback import PendingCombat
from models import DecisionOption
from srd.mastery import effective_speed
from srd.opportunity import can_make_opportunity, opportunity_observers
from srd.spells_l4_l6.wind_walk import (
    CLOUD, COMBAT_REASON, HEIGHT, ID, LABEL, REVERT, advance, change_form, climb_choices,
    in_cloud, set_height, state,
)


def clock(session) -> int:
    return int(session.campaign_round_origin or 0) + max(0, session.round_number - 1)


def climbs(session, unit) -> dict:
    if not in_cloud(unit):
        return {}
    return dict(climb_choices(unit, unit.movement_remaining, sky=session.wind_walk_sky))


def height_reason(session, unit) -> str | None:
    if not climbs(session, unit):
        return "No movement left to change height."
    return None


def _provoked(session, unit, feet):
    """Rising past reach provokes like any other movement (Playing the Game → Opportunity Attacks)."""
    if "disengage" in unit.conditions:
        return []
    here = (unit.position.x, unit.position.y)
    away = (here[0] + 1000, here[1])
    return [o for o in opportunity_observers(unit, here, away, session.units.values())
            if can_make_opportunity(o)
            and abs(feet - o.flight_altitude_feet) > max(5, o.range_feet or 5)]


def resolve(session, caster, ability, _targets=(), *, aim=None):
    if ability.id == ID:
        raise ValueError(COMBAT_REASON)
    if ability.id == HEIGHT:
        choices = climbs(session, caster)
        if not choices:
            raise ValueError(height_reason(session, caster))
        answer, _ = choose(caster, HEIGHT, ability.label, "Choose a height. Skip to cancel.", [
            DecisionOption(id=str(feet), label=(
                f"{'Descend to the ground' if not feet else f'Hover at {feet} feet'} "
                f"({cost * 5:g} feet of movement)"))
            for feet, cost in choices.items()])
        session._disarm()
        if answer == "skip":
            return session.to_state()
        feet = int(answer)
        if feet not in choices:
            raise ValueError("That height is unavailable.")
        observers = _provoked(session, caster, feet)
        caster.movement_remaining = round(caster.movement_remaining - choices[feet], 4)
        state(caster)["climb_to"] = feet
        for observer in observers:
            session._enqueue(PendingCombat(
                attacker_id=observer.id, defender_id=caster.id, opportunity=True))
        if not observers:
            finish_climbs(session)
            session._recompute_reachable(caster)
        return session.to_state()
    wanted = {REVERT: "cloud", CLOUD: "solid"}[ability.id]
    if (state(caster) or {}).get("phase") != wanted:
        raise ValueError("That form change is unavailable.")
    session._consume_action(caster, magic=True)
    phase = change_form(caster, clock(session))
    session._disarm()
    session._recompute_reachable(caster)
    session._push_log("spell", actor=caster.name, attack_name=LABEL, text=(
        f"{caster.name} begins reverting and is Stunned for 1 minute." if phase == "reverting"
        else f"{caster.name} begins the 1-minute change to cloud form."))
    return session.to_state()


def finish_climbs(session) -> None:
    """Commit a height change once any Opportunity Attack against it has resolved."""
    for unit in session.units.values():
        row = state(unit)
        if row is None or "climb_to" not in row:
            continue
        feet = row.pop("climb_to")
        if row["phase"] != "cloud" or unit.dead or unit.hp <= 0:
            continue
        verb = "rises to" if feet > unit.flight_altitude_feet else "descends to"
        set_height(unit, feet)
        session._push_log("spell", actor=unit.name, attack_name=LABEL, text=(
            f"{unit.name} {verb} {feet} feet." if feet else f"{unit.name} descends to the ground."))


def settle(session, unit) -> None:
    if state(unit) is None:
        return

    def fall(actor, feet):
        # Offers Feather Fall before any damage (Rules Glossary → Falling, p. 182).
        set_height(actor, feet)
        if session._trigger_fall([(actor.id, feet)]) is None:
            return
        set_height(actor, 0)

    for line in advance(unit, clock(session), fall):
        session._push_log("spell", actor=unit.name, attack_name=LABEL, text=line)


def on_turn_start(session, unit) -> None:
    before = (state(unit) or {}).get("phase")
    settle(session, unit)
    if (state(unit) or {}).get("phase") != before:
        unit.movement_remaining = effective_speed(unit)


RESOLVERS = tuple(ResolverEntry(
    name=f"c5_l4_l6:{key}", phase="mixin", order=220,
    match=lambda ability, key=key: ability.id == key, resolve=resolve,
    group="c5_l4_l6", catalog_ids=(key,),
) for key in (ID, REVERT, CLOUD, HEIGHT))
