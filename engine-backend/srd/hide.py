"""Hide, Invisible, and Search. Rules Glossary, rules/SRD_CC_v5.2.pdf.

Hide [Action]: DC 15 Dexterity (Stealth) while Heavily Obscured or behind
Three-Quarters / Total Cover, and out of any enemy's line of sight. Success
grants the Invisible condition; the check total is the DC to find you.

Cover AC math is not live. Eligibility uses existing attack LOS occluders
(trees, stones, units; bushes are transparent) as the out-of-sight stand-in.
"""

from __future__ import annotations

from collections.abc import Iterable

from los import has_los, occluder_cells, ray_blocked
from models import Unit
from srd.checks import HIDE_DC, check_bonus, passive_perception

HIDE_SEEN_REASON = "An enemy can see you."
HIDE_ALREADY_REASON = "You are already hidden."
HIDE_DOWNED_REASON = "Downed units cannot Hide."
SEARCH_DESCRIPTION = (
    "Spend your Action. Make a Wisdom (Perception) check to find a hidden creature."
)
HIDE_DESCRIPTION = (
    "Spend your Action. DC 15 Dexterity (Stealth) while out of every enemy's "
    "line of sight. On a success you have the Invisible condition while hidden."
)
CUNNING_HIDE_DESCRIPTION = (
    "Bonus Action (Cunning Action). Take the Hide action."
)


def _living(unit: Unit) -> bool:
    return (
        unit.controller in ("player", "ai")
        and unit.hp > 0
        and not unit.surrendered
        and not unit.bystander
        and "downed" not in unit.conditions
    )


def living_opponents(unit: Unit, units: Iterable[Unit]) -> list[Unit]:
    return [
        other
        for other in units
        if other.id != unit.id
        and _living(other)
        and other.controller != unit.controller
    ]


def has_hide_condition(unit: Unit) -> bool:
    return "invisible" in unit.conditions or "hidden" in unit.conditions


def observer_can_see(
    observer: Unit, target: Unit, units: Iterable[Unit], *, botanical_context=None
) -> bool:
    """True if observer is not blocked by Invisible/Hide against this target."""
    if botanical_context is not None:
        from adventure.botanical_sight import measured_can_see
        return measured_can_see(botanical_context, observer, target, list(units))
    if observer.id == target.id:
        return True
    if "blinded" in observer.conditions or "unconscious" in observer.conditions:
        return False
    # Character Species → Dwarf → Stonecunning (p. 84): Tremorsense 60 ft detects grounded creatures.
    from srd.c5_species import has_stonecunning_tremorsense
    from srd.grapple import distance as _fp_dist
    if (
        has_stonecunning_tremorsense(observer)
        and observer.flight_altitude_feet == 0
        and target.flight_altitude_feet == 0
        and getattr(target, "hover_z", 0) == 0
        and _fp_dist(observer, target) <= 12
    ):
        return True
    # Warlock → Eldritch Invocations → Devil's Sight (p. 72): see normally in Darkness within 120 ft.
    # Ranger L18 Feral Senses (Blindsight 30 ft), Warlock L15 Witch Sight (Truesight 30 ft),
    # Epic Boon of Truesight (Truesight 60 ft).
    from srd.c5_tier4 import tier4_sense_range_squares
    dist_sq = _fp_dist(observer, target)
    devils_sight = "devils_sight" in observer.senses and dist_sq <= 24
    bs_range = tier4_sense_range_squares(observer, "blindsight")
    ts_range = tier4_sense_range_squares(observer, "truesight")
    has_blindsight = bs_range > 0 and dist_sq <= bs_range
    has_truesight = ts_range > 0 and dist_sq <= ts_range
    if has_blindsight:
        return True
    # Darkness obscures the target, not rays through intervening unlit air.
    # Vision and Light, rules/SRD_CC_v5.2.pdf. Truesight & Devil's Sight see in Darkness within range.
    if not devils_sight and not has_truesight and set(target.occupied_cells()).issubset(observer.unlit_cells):
        return False
    # Physical heavy obscurement (Fog Cloud, Stinking Cloud, Cloudkill, Sleet Storm, Walls)
    # blocks sight INCLUDING Truesight (Rules Glossary → Truesight p. 192).
    # In-range Darkness & visual illusions are excluded from observer.obscured_cells in _refresh_area_projection.
    if observer.obscured_cells:
        if ray_blocked((observer.position.x+.5, observer.position.y+.5),
                       (target.position.x+.5, target.position.y+.5), observer.obscured_cells):
            return False
    if has_truesight:
        return True
    if 'faerie_fire' in target.conditions or 'starry_wisp' in target.conditions:
        return True
    # Mind Spike p149, rules/SRD_CC_v5.2.pdf: target cannot benefit from Invisible
    # against the concentrating caster or become hidden from them.
    if (
        observer.concentrating_ability == "mind_spike"
        and target.id in observer.concentration_target_ids
    ):
        return True
    if "invisible" in target.conditions and ("see_invisibility" in observer.conditions or has_truesight):
        return True
    magical = any(e["spell"] == "invisibility" for e in target.status_sources)
    if magical:
        return "see_invisibility" in observer.conditions or has_truesight
    if not has_hide_condition(target):
        return True
    if observer.id in target.revealed_to:
        return True
    if observer.controller == "player":
        roster = list(units)
        if any(
            ally.controller == "player" and ally.id in target.revealed_to
            for ally in roster
        ):
            return True
    return False


def concealed_from_player(unit: Unit, units: Iterable[Unit], *, botanical_context=None) -> bool:
    """Player camera: hide enemy billboards the party has not found."""
    if unit.controller != "ai":
        return False
    roster = list(units)
    if unit.obscured_cells or any(
        ally.controller == 'player' and ally.hp > 0 and ally.obscured_cells
        for ally in roster
    ):
        return not any(ally.controller == 'player' and ally.hp > 0
            and observer_can_see(ally, unit, roster, botanical_context=botanical_context) and would_have_los(ally, unit, roster, botanical_context=botanical_context) for ally in roster)
    if not has_hide_condition(unit):
        return False
    if "invisible" in unit.conditions:
        return not any(ally.controller == "player" and ally.hp > 0
            and observer_can_see(ally, unit, roster, botanical_context=botanical_context) and would_have_los(ally, unit, roster, botanical_context=botanical_context)
            for ally in roster)
    return not any(
        ally.controller == "player" and ally.id in unit.revealed_to for ally in roster
    )


def would_have_los(observer: Unit, target: Unit, units: Iterable[Unit], *, botanical_context=None) -> bool:
    if botanical_context is not None:
        from adventure.botanical_sight import clear_path
        return clear_path(botanical_context, observer, target, list(units))
    origin = (observer.position.x, observer.position.y)
    dest = (target.position.x, target.position.y)
    return has_los(origin, dest, occluder_cells(units, observer.id, target.id))


def can_attempt_hide(hider: Unit, units: Iterable[Unit], *, botanical_context=None) -> tuple[bool, str | None]:
    """Hide eligibility. Cover stand-in: no living enemy has attack LOS."""
    if hider.hp <= 0 or "downed" in hider.conditions:
        return False, HIDE_DOWNED_REASON
    if "incapacitated" in hider.conditions:
        return False, "Incapacitated units cannot Hide"
    if has_hide_condition(hider):
        return False, HIDE_ALREADY_REASON
    roster = list(units)
    from srd.c5_species import halfling_naturally_stealthy
    naturally_stealthy = halfling_naturally_stealthy(hider, roster)
    for enemy in living_opponents(hider, roster):
        if (
            enemy.concentrating_ability == "mind_spike"
            and hider.id in enemy.concentration_target_ids
        ):
            return False, "Mind Spike reveals your location to an enemy."
        if not naturally_stealthy and observer_can_see(enemy, hider, roster, botanical_context=botanical_context) and would_have_los(enemy, hider, roster, botanical_context=botanical_context):
            return False, HIDE_SEEN_REASON
    return True, None


def share_find(finder: Unit, hidden: Unit, units: Iterable[Unit]) -> None:
    """Player side shares a find; each AI tracks its own."""
    if finder.controller == "player":
        for ally in units:
            if ally.controller == "player" and ally.id not in hidden.revealed_to:
                hidden.revealed_to.append(ally.id)
        return
    if finder.id not in hidden.revealed_to:
        hidden.revealed_to.append(finder.id)


def end_hide(unit: Unit) -> None:
    unit.conditions = [
        item for item in unit.conditions if item not in ("invisible", "hidden")
    ]
    unit.stealth_dc = None
    unit.revealed_to = []
    from srd.status import sync_status
    sync_status(unit)


def apply_hide_success(unit: Unit, stealth_total: int) -> None:
    if "invisible" not in unit.conditions:
        unit.conditions.append("invisible")
    if "hidden" not in unit.conditions:
        unit.conditions.append("hidden")
    unit.stealth_dc = stealth_total
    unit.revealed_to = []


def notice_hidden(observer: Unit, hidden: Unit, units: Iterable[Unit]) -> bool:
    """Passive Perception vs stealth DC when the observer would have LOS."""
    if any(e["spell"] == "invisibility" for e in hidden.status_sources):
        return False
    if not has_hide_condition(hidden):
        return False
    if observer.id == hidden.id or not _living(observer):
        return False
    if observer.controller == hidden.controller:
        return False
    if observer_can_see(observer, hidden, units):
        return False
    dc = hidden.stealth_dc
    if dc is None:
        dc = HIDE_DC
    if not would_have_los(observer, hidden, units):
        return False
    return passive_perception(observer) - (5 if sight_lightly_obscured(observer,hidden) else 0) >= dc


def sight_lightly_obscured(observer, target):
    return bool(observer.lightly_obscured_cells and ray_blocked(
        (observer.position.x+.5,observer.position.y+.5),
        (target.position.x+.5,target.position.y+.5),observer.lightly_obscured_cells))


def perception_bonus(unit: Unit) -> int:
    return check_bonus(unit, "perception")
