"""Reusable SRD 5.2 tactical flight, altitude, falling, and cliff-perimeter rules.

Grounded exclusively in ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``):
- Rules Glossary -> Flying (p. 182): A flying creature falls if it has the
  Incapacitated or Prone condition or its Speed is reduced to 0, unless it can
  hover or is being held aloft by magic that prevents falling.
- Rules Glossary -> Falling (p. 182): Takes 1d6 Bludgeoning damage per 10 feet
  fallen (max 20d6) and lands with the Prone condition unless taking 0 damage.
- Rules Glossary -> Speed (p. 188) & Hover (p. 183).
- Spells -> Feather Fall (p. 130) & Fly (p. 133).

Also provides deterministic perimeter-ascent resolution for the beachless basalt
cliffs of 1309 The Mountain That Fell (Blackmarsh RTF L312-313, Robert S. Conley,
CC BY 4.0).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.dice import Dice

FALL_DICE_CAP = 20  # SRD 5.2 Falling p. 182: maximum 20d6 Bludgeoning.
GROUNDING_CONDITIONS: frozenset[str] = frozenset(
    {
        "prone",
        "incapacitated",
        "paralyzed",
        "stunned",
        "unconscious",
        "grappled",
        "restrained",
        "petrified",
    }
)
HOVER_CONDITIONS: frozenset[str] = frozenset({"wind_walk", "wind_walk_descent", "hovering"})
FEATHER_FALL_CONDITIONS: frozenset[str] = frozenset({"feather_fall", "feather_fall_charm"})


@dataclass(frozen=True)
class AerialFallOutcome:
    """Result of evaluating SRD 5.2 Flying / Falling (p. 182) for an airborne unit."""

    fell: bool
    reason: str
    drop_feet: int = 0
    fall_dice: int = 0
    damage: int = 0
    lands_prone: bool = False
    mitigated_by: str = ""


@dataclass(frozen=True)
class PerimeterAscentOutcome:
    """Deterministic result of ascending the beachless cliffs of 1309 The Mountain That Fell."""

    succeeded: bool
    method: str
    hp_damage_each: int
    mitigated_by: str
    summary: str


def unit_altitude_feet(unit: Any) -> int:
    """Return a unit's current altitude in feet (>= 0)."""
    return max(0, int(getattr(unit, "flight_altitude_feet", 0) or 0))


def unit_can_hover(unit: Any) -> bool:
    """True if the unit can hover (never falls solely from Prone or Speed 0)."""
    conds = set(getattr(unit, "conditions", ()) or ())
    if conds & HOVER_CONDITIONS:
        return True
    meta = getattr(unit, "spell_modifiers", None) or {}
    flight_meta = meta.get("flight_traits")
    if isinstance(flight_meta, dict) and flight_meta.get("hover"):
        return True
    return False


def unit_fly_speed_feet(unit: Any) -> int:
    """Return the unit's active flying speed in feet (0 if grounded/flightless)."""
    conds = set(getattr(unit, "conditions", ()) or ())
    sources = getattr(unit, "status_sources", None) or ()
    source_spells = {
        str(entry.get("spell", ""))
        for entry in sources
        if isinstance(entry, dict)
    }
    if "wind_walk" in conds or "wind_walk" in source_spells:
        return 300
    if "fly" in conds or "fly" in source_spells:
        return max(60, _block_fly_speed(unit))
    if "levitate" in conds or "levitate" in source_spells:
        return max(20, _block_fly_speed(unit))
    return _block_fly_speed(unit)


def _block_fly_speed(unit: Any) -> int:
    meta = getattr(unit, "spell_modifiers", None) or {}
    flight_meta = meta.get("flight_traits")
    if isinstance(flight_meta, dict) and int(flight_meta.get("fly_feet", 0) or 0) > 0:
        return int(flight_meta["fly_feet"])
    from srd.creatures_legacy import block_for_any

    block = block_for_any(unit)
    return int(getattr(block, "fly_feet", 0) or 0) if block is not None else 0


def vertical_reach_gap_ok(attacker: Any, defender: Any, reach_feet: int) -> bool:
    """SRD 5.2 vertical melee / reach check across flight_altitude_feet."""
    gap = abs(unit_altitude_feet(attacker) - unit_altitude_feet(defender))
    return gap <= max(5, int(reach_feet or 5))


def vertical_ranged_ok(attacker: Any, defender: Any, range_feet: int) -> bool:
    """Vertical clearance check for ranged weapons and spells."""
    gap = abs(unit_altitude_feet(attacker) - unit_altitude_feet(defender))
    return gap <= max(0, int(range_feet or 0))


def should_fall_from_flight(unit: Any) -> tuple[bool, str]:
    """SRD 5.2 Rules Glossary -> Flying (p. 182): check if an airborne unit must fall."""
    altitude = unit_altitude_feet(unit)
    if altitude <= 0:
        return False, "already_grounded"
    if getattr(unit, "dead", False) or int(getattr(unit, "hp", 0) or 0) <= 0:
        return True, "downed_or_dead"
    if unit_can_hover(unit):
        return False, "hovering"
    conds = set(getattr(unit, "conditions", ()) or ())
    blocking = sorted(conds & GROUNDING_CONDITIONS)
    if blocking:
        return True, f"condition:{blocking[0]}"
    if int(getattr(unit, "speed_feet", 0) or 0) <= 0:
        return True, "speed_zero"
    if unit_fly_speed_feet(unit) <= 0:
        return True, "lost_flight"
    return False, "airborne"


def resolve_falling_damage(drop_feet: int, dice: Dice) -> int:
    """SRD 5.2 Rules Glossary -> Falling (p. 182): 1d6 Bludgeoning per 10 ft fallen (max 20d6)."""
    fall_dice = min(FALL_DICE_CAP, max(0, int(drop_feet)) // 10)
    return dice.roll(fall_dice, 6) if fall_dice > 0 else 0


def resolve_aerial_grounding(
    unit: Any,
    dice: Dice,
    *,
    feather_fall_active: bool = False,
) -> AerialFallOutcome:
    """Resolve SRD 5.2 Flying / Falling (p. 182) for a unit that loses aerial support.

    Mutates ``unit.flight_altitude_feet = 0`` and adds ``prone`` if falling damage > 0
    (caller applies HP damage through ``_hurt`` so resistances/death hooks fire cleanly).
    """
    falls, reason = should_fall_from_flight(unit)
    if not falls:
        return AerialFallOutcome(fell=False, reason=reason)
    drop_feet = unit_altitude_feet(unit)
    unit.flight_altitude_feet = 0
    if getattr(unit, "movement_mode", "ground") == "flight":
        unit.movement_mode = "ground"
    conds = set(getattr(unit, "conditions", ()) or ())
    has_ff = bool(feather_fall_active or (conds & FEATHER_FALL_CONDITIONS))
    if has_ff:
        return AerialFallOutcome(
            fell=True,
            reason=reason,
            drop_feet=drop_feet,
            fall_dice=0,
            damage=0,
            lands_prone=False,
            mitigated_by="feather_fall",
        )
    fall_dice = min(FALL_DICE_CAP, drop_feet // 10)
    damage = dice.roll(fall_dice, 6) if fall_dice > 0 else 0
    lands_prone = damage > 0 and "prone" not in getattr(unit, "condition_immunities", ())
    return AerialFallOutcome(
        fell=True,
        reason=reason,
        drop_feet=drop_feet,
        fall_dice=fall_dice,
        damage=damage,
        lands_prone=lands_prone,
        mitigated_by="",
    )


def compute_flyer_altitude_step(
    unit: Any,
    *,
    prefer_melee: bool,
    melee_reach_feet: int = 5,
    breath_or_ranged_ready: bool = False,
    ceiling_feet: int = 40,
) -> tuple[int, int]:
    """Compute a bounded SRD 5.2 tactical altitude adjustment for a flying creature.

    Returns ``(old_altitude_feet, new_altitude_feet)`` and updates ``unit.flight_altitude_feet``.
    Keeps melee fights engageable (swoops down to strike reach when closing for melee,
    ascends to 15-25 ft within ``ceiling_feet`` when breathing fire or loosing ranged volleys).
    """
    old_alt = unit_altitude_feet(unit)
    if unit_fly_speed_feet(unit) <= 0:
        return old_alt, old_alt
    falls, _ = should_fall_from_flight(unit)
    if falls:
        return old_alt, old_alt
    conds = set(getattr(unit, "conditions", ()) or ())
    if conds & GROUNDING_CONDITIONS:
        return old_alt, old_alt
    max_alt = max(10, min(int(ceiling_feet), unit_fly_speed_feet(unit) // 2))
    if breath_or_ranged_ready and not prefer_melee:
        # Rise to tactical vantage (15-25 ft), still inside bow/spell/Fly reach.
        target_alt = min(max_alt, 20)
    elif prefer_melee:
        # Swoop into strike altitude so melee reach engages honestly (and heroes can strike back).
        target_alt = 0 if melee_reach_feet <= 5 else min(5, melee_reach_feet - 5)
    else:
        target_alt = min(max_alt, 15)
    unit.flight_altitude_feet = target_alt
    return old_alt, target_alt


def resolve_perimeter_ascent(
    *,
    has_flight_magic: bool,
    has_naomi_tide_chart: bool,
    has_piton_kit: bool,
    best_athletics_bonus: int,
    has_feather_fall: bool,
    roll_d20: int = 12,
) -> PerimeterAscentOutcome:
    """Deterministic cliff-perimeter landing & ascent for 1309 The Mountain That Fell.

    Blackmarsh 1309 (RTF L312-313): no beach, sheer volcanic slopes teeming with flyers.
    Guaranteed safe paths:
    1. ``Fly`` / ``Wind Walk`` spell access -> effortless aerial approach (0 damage).
    2. Naomi's Tide-Chart (from 1307) -> hidden leeward basalt cleft (0 damage).
    3. Piton-Rope Climbing Kit (+4 bonus) + Athletics DC 15 -> safe on success; on slip,
       20-ft cliff fall (7 Bludgeoning, or 0 with Feather Fall / Feather-Fall Charm),
       still reaching the lower viz-ledge without softlocking the expedition.
    """
    if has_flight_magic:
        return PerimeterAscentOutcome(
            succeeded=True,
            method="flight_magic",
            hp_damage_each=0,
            mitigated_by="flight_magic",
            summary=(
                "Arcane flight lifts the party cleanly over the churning basalt surf of The Mountain That Fell, "
                "landing directly on the lower viz-veined shelf."
            ),
        )
    if has_naomi_tide_chart:
        return PerimeterAscentOutcome(
            succeeded=True,
            method="naomi_tide_chart",
            hp_damage_each=0,
            mitigated_by="naomi_tide_chart",
            summary=(
                "Following Naomi's centuries-old tide chart, your skiff slips through a hidden leeward cleft "
                "beneath the surf to a dry volcanic ledge without drawing the summit rocs."
            ),
        )
    effective_total = int(roll_d20) + int(best_athletics_bonus) + (4 if has_piton_kit else 0)
    if effective_total >= 15:
        gear_note = "with Ethanfeld pitons and anchor-ropes" if has_piton_kit else "free-climbing the wet basalt"
        return PerimeterAscentOutcome(
            succeeded=True,
            method="athletics_climb",
            hp_damage_each=0,
            mitigated_by="piton_kit" if has_piton_kit else "",
            summary=(
                f"Securing handholds {gear_note} (Athletics total {effective_total} vs DC 15), "
                "the party crests the lower cliff shelf of The Mountain That Fell unharmed."
            ),
        )
    if has_feather_fall:
        return PerimeterAscentOutcome(
            succeeded=True,
            method="cliff_slip_feather_fall",
            hp_damage_each=0,
            mitigated_by="feather_fall",
            summary=(
                f"Wet volcanic scree gives way mid-climb (Athletics total {effective_total} vs DC 15), "
                "but Feather Fall catches the slip gently onto a lower basalt shelf for 0 damage."
            ),
        )
    return PerimeterAscentOutcome(
        succeeded=True,
        method="cliff_slip_bruised",
        hp_damage_each=7,
        mitigated_by="",
        summary=(
            f"Slick volcanic scree gives way on the beachless cliff (Athletics total {effective_total} vs DC 15); "
            "each hero takes 7 Bludgeoning fall damage before hauling up onto the lower viz shelf."
        ),
    )
