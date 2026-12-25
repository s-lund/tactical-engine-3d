"""Spell Descriptions → Wind Walk, rules/SRD_CC_v5.2.pdf p. 174.

One record per traveler lives in ``unit.spell_modifiers["wind_walk"]``. Times are
absolute campaign rounds, so exploration, combat and reload share one clock.

Phases: ``cloud`` → ``reverting`` (Stunned, 1 minute) → ``solid`` → ``forming``
(1 minute) → ``cloud``. ``descending`` is the safe descent after the spell ends.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable

from srd.c5_l4_l6_spells import SpellSpec
from srd.status import remove_status, sync_status

ID = "wind_walk"
LABEL = "Wind Walk"
REVERT = "wind_walk_revert"
CLOUD = "wind_walk_cloud"
HEIGHT = "wind_walk_height"
ICON = "gaseous_form"  # Existing cloud-form art. No Wind Walk thumbnail has been painted.

CAST_ROUNDS = 10
CHANGE_ROUNDS = 10
DURATION_ROUNDS = 8 * 600
FLY_FEET = 300
FLY_SQUARES = FLY_FEET // 5
MAX_COMPANIONS = 10
DESCENT_FEET = 60
DESCENT_ROUNDS = 10
HEIGHTS = (0, 20, 60, 300, 600, 900)
LOW_CEILING_FEET = 20  # Under a roof, and the top of effects aimed at the ground.

COMBAT_REASON = "Wind Walk takes 1 minute to cast and can only be cast during exploration."
FORM_REASON = "In cloud form you can only Dash or begin reverting."

SPELL_SPEC = SpellSpec(
    ID, LABEL, 6, "transmutation", 174, "1 minute", 30, "V, S, M", 0, False,
    False, DURATION_ROUNDS, None, "", "", "", True, "exploration_only",
)
CLASS_LIST_ENTRIES = {
    ID: {"name": LABEL, "level": 6, "school": "transmutation", "classes": ["druid"]},
}
EXPLORATION_IDS = (ID,)
FOLLOWUP_IDS = (REVERT, CLOUD, HEIGHT)
CHOICE_IDS = (HEIGHT,)
ICON_IDS = (ICON,)


def state(unit) -> dict | None:
    row = unit.spell_modifiers.get(ID)
    return row if isinstance(row, dict) and row.get("phase") else None


def in_cloud(unit) -> bool:
    """Cloud form, including the Stunned minute spent leaving it."""
    return ID in unit.conditions


def granted_followups(unit):
    row = state(unit)
    if row is None:
        return ()
    return {"cloud": (HEIGHT, REVERT), "solid": (CLOUD,)}.get(row["phase"], ())


def install_abilities(abilities, definition):
    for key, label, kind, cost, slot, reason, description in (
        (ID, LABEL, "spell", "action", 6, COMBAT_REASON,
         "1 minute to cast, 8 hours. You and up to ten willing creatures within 30 feet become "
         "clouds with a Fly Speed of 300 feet and Resistance to Bludgeoning, Piercing and "
         "Slashing damage. Clouds can only Dash or begin reverting."),
        (REVERT, "Begin reverting", "class_feature", "action", 0, None,
         "Magic action. You are Stunned for 1 minute, then return to your normal form. "
         "Aloft, you fall when the change finishes."),
        (CLOUD, "Return to cloud form", "class_feature", "action", 0, None,
         "Magic action. You become a cloud again after 1 minute."),
        (HEIGHT, "Change height", "class_feature", "free", 0, None,
         "Spend movement to rise or descend while hovering."),
    ):
        abilities[key] = definition(
            id=key, label=label, kind=kind, cost=cost, slot_level=slot, concentration=False,
            duration_rounds=DURATION_ROUNDS if slot else 0, touch=False,
            range_feet=30 if slot else 0, target_filter="self", max_targets=0,
            multi_confirm=False, icon=ICON, delivery="buff", requires_los=False,
            disabled_reason=reason, description=description,
        )


def set_height(unit, feet: int) -> None:
    unit.flight_altitude_feet = feet
    unit.hover_z = 2 if feet else 0


def _present(unit, row: dict, now: int) -> None:
    """Project the phase onto conditions, the dispellable source and Prone immunity."""
    phase = row["phase"]
    conditions = {
        "cloud": [ID], "reverting": [ID, "stunned"], "descending": ["wind_walk_descent"],
    }.get(phase, ["wind_walk_solid"])
    unit.status_sources = [e for e in unit.status_sources if e.get("spell") != ID]
    unit.status_sources.append({
        "spell": ID, "source": row["caster_id"], "side": unit.controller,
        "conditions": conditions, "rounds": max(0, row["expires_round"] - now), "concentration": False, "slot": 6,
        "permanent": True,  # The absolute round in the record owns expiry.
    })
    cloud = ID in conditions
    if cloud and "prone" not in unit.condition_immunities:
        unit.condition_immunities = [*unit.condition_immunities, "prone"]
        row["prone_immunity"] = True
    elif not cloud and row.pop("prone_immunity", False):
        unit.condition_immunities = [c for c in unit.condition_immunities if c != "prone"]
    if cloud:
        unit.timed_conditions.pop("prone", None)
    sync_status(unit)


def status_detail(unit, rounds: int) -> str:
    """HUD line with the form, height and time left."""
    row = state(unit)
    if row is None:
        return ""
    feet = unit.flight_altitude_feet
    if row["phase"] == "descending":
        return f"The spell has ended. Descending safely, {feet} feet up."
    form = {
        "cloud": "Cloud form", "reverting": "Reverting, Stunned for up to 1 minute",
        "solid": "Normal form", "forming": "Returning to cloud form within 1 minute",
    }[row["phase"]]
    place = f", hovering at {feet} feet" if feet else ""
    minutes = -(-rounds // 10)
    left = f"{minutes // 60} h {minutes % 60} min" if minutes >= 60 else f"{minutes} min"
    return f"{form}{place}. {left} left."


def _clear(unit, row: dict) -> None:
    unit.spell_modifiers.pop(ID, None)
    if row.get("prone_immunity"):
        unit.condition_immunities = [c for c in unit.condition_immunities if c != "prone"]
    remove_status(unit, spell=ID)
    set_height(unit, 0)


def begin(unit, caster_id: str, now: int) -> None:
    """Assume cloud form now. A repeat casting replaces the earlier one."""
    if old := state(unit):
        height = unit.flight_altitude_feet
        _clear(unit, old)
        set_height(unit, height)
    row = {"caster_id": caster_id, "phase": "cloud", "until": None,
           "expires_round": now + DURATION_ROUNDS}
    unit.spell_modifiers[ID] = row
    _present(unit, row, now)


def change_form(unit, now: int) -> str:
    """Start the one-minute change that is legal from the present form."""
    row = state(unit)
    target = {"cloud": "reverting", "solid": "forming"}.get(row["phase"]) if row else None
    if target is None:
        raise ValueError("That form change is unavailable.")
    row.update(phase=target, until=now + CHANGE_ROUNDS)
    _present(unit, row, now)
    return target


def advance(unit, now: int, fall: Callable[[object, int], None]) -> list[str]:
    """Settle every transition due by ``now`` in order and return log lines.

    ``fall(unit, feet)`` applies the Falling hazard (Rules Glossary, p. 182).
    """
    lines: list[str] = []
    while (row := state(unit)) is not None:
        if unit.dead:
            _clear(unit, row)
            break
        phase = row["phase"]
        if phase == "descending":
            start, top = row["started"], row["from_feet"]
            passed = min(DESCENT_ROUNDS, max(0, now - start))
            height = max(0, top - DESCENT_FEET * passed)
            set_height(unit, height)
            if height == 0:
                _clear(unit, row)
                lines.append(f"{unit.name} lands safely.")
            elif passed >= DESCENT_ROUNDS:
                _clear(unit, row)
                lines.append(f"The descent ends with {unit.name} still {height} feet up.")
                fall(unit, height)
            break
        dispelled = not any(e.get("spell") == ID for e in unit.status_sources)
        ends = now if dispelled else row["expires_round"]
        change = row.get("until")
        if not dispelled and change is not None and change <= min(now, ends):
            row.update(phase="solid" if phase == "reverting" else "cloud", until=None)
            _present(unit, row, now)
            if phase == "reverting":
                lines.append(f"{unit.name} returns to normal form.")
                if height := unit.flight_altitude_feet:
                    set_height(unit, 0)
                    fall(unit, height)
            else:
                lines.append(f"{unit.name} becomes a cloud again.")
            continue
        if ends > now:
            for entry in unit.status_sources:
                if entry.get("spell") == ID:
                    entry["rounds"] = ends - now
            break
        lines.append(f"Wind Walk ends for {unit.name}.")
        if unit.flight_altitude_feet:
            row.update(phase="descending", until=None, started=ends,
                       from_feet=unit.flight_altitude_feet)
            _present(unit, row, now)
            continue
        _clear(unit, row)
        break
    return lines


def action_block(unit, action_type: str, ability_id: str | None = None) -> str | None:
    """Reason a cloud cannot do this. Only Dash, form changes and height stay legal."""
    if not in_cloud(unit) or action_type not in {
        "attack", "dodge", "disengage", "hide", "cunning_hide", "search", "escape", "cast", "arm",
    }:
        return None
    if ability_id in FOLLOWUP_IDS:
        return None
    return FORM_REASON


def above_ground_effects(unit) -> bool:
    return state(unit) is not None and unit.flight_altitude_feet > LOW_CEILING_FEET


def climb_choices(unit, movement: float, *, sky: bool = True) -> Iterable[tuple[int, float]]:
    """Heights reachable with the remaining movement and their cost in squares."""
    for feet in HEIGHTS:
        if feet > LOW_CEILING_FEET and not sky:
            break
        cost = abs(feet - unit.flight_altitude_feet) / 5
        if 0 < cost <= movement:
            yield feet, cost
