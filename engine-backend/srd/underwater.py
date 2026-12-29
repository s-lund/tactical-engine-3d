"""SRD 5.2 Underwater Exploration, Combat, Swimming & Suffocation Rules.

Canonical rules (``rules/SRD_CC_v5.2.pdf``, CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Playing the Game -> Combat -> Underwater Combat (p. 16):
  * Impeded Weapons: Melee weapon attacks underwater have Disadvantage if the
    attacker lacks a Swim Speed, unless the weapon deals Piercing damage.
  * Ranged weapon attacks underwater automatically miss targets beyond normal
    range, and have Disadvantage against targets within normal range.
  * Fire Resistance: Anything underwater has Resistance to Fire damage (except
    effects that explicitly state otherwise, e.g. Dragon Turtle p. 278 and
    Steam Mephit p. 305).
- Rules Glossary -> Swimming & Swim Speed (p. 189):
  * Each foot of swimming costs 1 extra foot of movement (+2 extra feet in
    Difficult Terrain) unless the creature has a Swim Speed (or Freedom of Movement).
  * Moving in rough water may require a DC 15 Strength (Athletics) check.
- Rules Glossary -> Suffocation [Hazard] (p. 189):
  * A creature can hold its breath for ``1 + CON modifier`` minutes (minimum 30
    seconds = 5 rounds; 1 minute = 10 rounds).
  * When out of breath or choking, the creature gains 1 Exhaustion level at the
    end of each of its turns (dying at Exhaustion 6).
  * Regaining breath removes all Exhaustion levels gained from suffocating.
- Spell Descriptions -> Water Breathing (p. 173), Water Walk (pp. 173-174),
  Freedom of Movement (p. 134).

All per-unit underwater combat/breath metadata is stored cleanly inside
``Unit.spell_modifiers["underwater"]`` so ``Unit.model_fields`` stays closed and
Schema-13 compatible.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from models import AttackKind, Unit
from srd.dice import Dice, ability_modifier

UNDERWATER_META_KEY = "underwater"
ROUGH_WATER_ATHLETICS_DC = 15
ROUNDS_PER_MINUTE = 10
MIN_HOLD_BREATH_ROUNDS = 5  # 30 seconds (SRD 5.2 p. 189)
EXHAUSTION_DEATH_THRESHOLD = 6  # SRD 5.2 Rules Glossary -> Exhaustion

# Creature types that naturally do not breathe air or cannot suffocate underwater.
_NO_BREATH_TYPES: frozenset[str] = frozenset({"construct", "elemental", "undead"})

# Conditions or traits that grant underwater respiration.
_WATER_BREATHING_CONDITIONS: frozenset[str] = frozenset({
    "water_breathing",
    "amphibious",
    "pillar_tide_blessing",
    "cloak_of_the_tides",
})

# Conditions or spells that negate underwater melee/movement impediments.
_FREEDOM_CONDITIONS: frozenset[str] = frozenset({"freedom_of_movement"})


@dataclass(frozen=True, slots=True)
class UnderwaterAttackRule:
    """Result of SRD 5.2 Underwater Combat -> Impeded Weapons (p. 16)."""

    auto_miss: bool = False
    disadvantage: bool = False
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class BreathTickResult:
    """Result of ticking a creature's breath/suffocation at end of turn (p. 189)."""

    can_breathe: bool
    breath_rounds_remaining: int
    suffocating: bool
    exhaustion_gained: int
    total_suffocation_exhaustion: int
    died_of_suffocation: bool
    note: str = ""


@dataclass(frozen=True, slots=True)
class RoughWaterCheckResult:
    """Result of a DC 15 Strength (Athletics) rough-water swim check (p. 189)."""

    auto_passed: bool
    succeeded: bool
    roll: int | None
    total: int | None
    dc: int
    reason: str


@dataclass(frozen=True, slots=True)
class DiveReadinessReport:
    """Deterministic assessment of a party's readiness to dive to a target depth."""

    depth_feet: int
    rough_water: bool
    all_can_breathe: bool
    breathing_hero_ids: tuple[str, ...]
    breath_hold_only_ids: tuple[str, ...]
    min_hold_breath_rounds: int
    impeded_melee_hero_ids: tuple[str, ...]
    warnings: tuple[str, ...]
    can_attempt_dive: bool


def underwater_meta(unit: Unit) -> dict[str, Any]:
    raw = unit.spell_modifiers.get(UNDERWATER_META_KEY)
    return dict(raw) if isinstance(raw, dict) else {}


def set_underwater_meta(unit: Unit, **updates: Any) -> dict[str, Any]:
    meta = underwater_meta(unit)
    for key, value in updates.items():
        if value is None:
            meta.pop(key, None)
        else:
            meta[key] = value
    if meta:
        unit.spell_modifiers[UNDERWATER_META_KEY] = meta
    else:
        unit.spell_modifiers.pop(UNDERWATER_META_KEY, None)
    return meta


def has_freedom_of_movement(unit: Unit) -> bool:
    """True when SRD 5.2 Freedom of Movement (p. 134) protects the creature."""
    if _FREEDOM_CONDITIONS.intersection(unit.conditions):
        return True
    return any(e.get("spell") == "freedom_of_movement" for e in unit.status_sources)


def has_water_walk(unit: Unit) -> bool:
    """True when SRD 5.2 Water Walk (pp. 173-174) protects the creature."""
    if "water_walk" in unit.conditions:
        return True
    return any(e.get("spell") == "water_walk" for e in unit.status_sources)


def unit_swim_speed_feet(unit: Unit) -> int:
    """Return the creature's effective Swim Speed in feet (0 if none)."""
    meta = underwater_meta(unit)
    swim = int(meta.get("swim_feet", 0) or 0)
    if "cloak_of_the_tides" in unit.conditions or "pillar_tide_blessing" in unit.conditions:
        swim = max(swim, 40)
    if "ring_of_swimming" in unit.conditions:
        swim = max(swim, 40)
    if unit.stat_block:
        from srd.creatures_legacy import block_for_any

        blk = block_for_any(unit)
        if blk is not None:
            swim = max(swim, int(getattr(blk, "swim_feet", 0) or 0))
    # SRD 5.2 Ranger Level 6 Roving (p. 59) grants Swim Speed equal to Speed.
    if (
        getattr(unit, "class_kit", "") == "ranger"
        and getattr(unit, "class_level", 1) >= 6
        and getattr(unit, "armor_category", "none") != "heavy"
    ):
        swim = max(swim, int(getattr(unit, "speed_feet", 30) or 30))
    return max(0, swim)


def can_breathe_underwater(unit: Unit) -> bool:
    """True when the creature can breathe underwater without holding its breath."""
    if _WATER_BREATHING_CONDITIONS.intersection(unit.conditions):
        return True
    if any(
        e.get("spell") in {"water_breathing", "pillar_tide_blessing"}
        for e in unit.status_sources
    ):
        return True
    meta = underwater_meta(unit)
    if meta.get("amphibious") or meta.get("water_breathing"):
        return True
    if unit.stat_block:
        from srd.creatures_legacy import block_for_any

        blk = block_for_any(unit)
        if blk is not None:
            if getattr(blk, "amphibious", False) or getattr(blk, "water_breathing", False):
                return True
            traits = tuple(getattr(blk, "traits", ()) or ())
            if any(t in {"amphibious", "water_breathing", "limited_amphibiousness"} for t in traits):
                return True
            ctype = str(getattr(blk, "creature_type", "")).lower()
            if ctype in _NO_BREATH_TYPES:
                return True
    return False


def is_unit_underwater(unit: Unit, *, arena_underwater: bool = False) -> bool:
    """True when the unit is currently submerged / fighting underwater."""
    if arena_underwater:
        return True
    if "underwater" in unit.conditions:
        return True
    return bool(underwater_meta(unit).get("submerged", False))


def max_breath_rounds(constitution_score: int) -> int:
    """SRD 5.2 Suffocation (p. 189): 1 + CON modifier minutes (min 30 seconds = 5 rounds)."""
    minutes = 1 + ability_modifier(constitution_score)
    if minutes <= 0:
        return MIN_HOLD_BREATH_ROUNDS
    return max(MIN_HOLD_BREATH_ROUNDS, minutes * ROUNDS_PER_MINUTE)


def initialize_unit_breath(unit: Unit) -> int:
    """Initialize a creature's breath-hold counter if not yet tracked."""
    meta = underwater_meta(unit)
    if "breath_rounds_remaining" in meta:
        return int(meta["breath_rounds_remaining"])
    cap = max_breath_rounds(unit.constitution)
    set_underwater_meta(unit, breath_rounds_remaining=cap, suffocation_exhaustion=0)
    return cap


def recover_breath(unit: Unit) -> int:
    """SRD 5.2 p. 189: When a creature can breathe again, remove all suffocation Exhaustion."""
    meta = underwater_meta(unit)
    removed = int(meta.get("suffocation_exhaustion", 0) or 0)
    cap = max_breath_rounds(unit.constitution)
    set_underwater_meta(
        unit,
        breath_rounds_remaining=cap,
        suffocation_exhaustion=0,
        choking=False,
    )
    if "suffocating" in unit.conditions:
        unit.conditions = [c for c in unit.conditions if c != "suffocating"]
    return removed


def tick_underwater_breath_end_of_turn(
    unit: Unit,
    *,
    underwater: bool = True,
    whelmed: bool = False,
) -> BreathTickResult:
    """Resolve SRD 5.2 Suffocation [Hazard] (p. 189) at the end of a unit's turn.

    - If the unit can breathe (on air, or underwater with Water Breathing/Amphibious/etc.),
      any suffocation Exhaustion is cleared immediately.
    - If trapped in Water Elemental ``Whelm`` (p. 334) without Water Breathing, the unit
      is actively suffocating and immediately gains +1 Exhaustion per turn.
    - If submerged without Water Breathing, breath ticks down by 1 round per turn; once
      breath reaches 0, the unit gains +1 Exhaustion level at the end of each turn and
      dies at Exhaustion 6.
    """
    if unit.dead or unit.controller == "scenery":
        return BreathTickResult(
            can_breathe=True,
            breath_rounds_remaining=0,
            suffocating=False,
            exhaustion_gained=0,
            total_suffocation_exhaustion=0,
            died_of_suffocation=False,
        )

    needs_water_air = underwater or whelmed
    if not needs_water_air or can_breathe_underwater(unit):
        removed = recover_breath(unit)
        note = (
            f"{unit.name} breathes freely again (removed {removed} suffocation Exhaustion)."
            if removed > 0
            else ""
        )
        return BreathTickResult(
            can_breathe=True,
            breath_rounds_remaining=max_breath_rounds(unit.constitution),
            suffocating=False,
            exhaustion_gained=0,
            total_suffocation_exhaustion=0,
            died_of_suffocation=False,
            note=note,
        )

    meta = underwater_meta(unit)
    remaining = int(meta.get("breath_rounds_remaining", max_breath_rounds(unit.constitution)))
    exhaustion = int(meta.get("suffocation_exhaustion", 0) or 0)
    choking = bool(meta.get("choking", False)) or whelmed

    gained = 0
    if choking or remaining <= 0:
        remaining = 0 if not whelmed else remaining
        exhaustion = min(EXHAUSTION_DEATH_THRESHOLD, exhaustion + 1)
        gained = 1
        if "suffocating" not in unit.conditions:
            unit.conditions.append("suffocating")
    else:
        remaining = max(0, remaining - 1)
        if remaining == 0:
            choking = True

    died = exhaustion >= EXHAUSTION_DEATH_THRESHOLD
    set_underwater_meta(
        unit,
        breath_rounds_remaining=remaining,
        suffocation_exhaustion=exhaustion,
        choking=choking,
    )
    if died:
        unit.hp = 0
        unit.dead = True
        if "downed" not in unit.conditions:
            unit.conditions.append("downed")
        note = f"{unit.name} dies of suffocation (Exhaustion {exhaustion})."
    elif gained > 0:
        note = (
            f"{unit.name} is suffocating (Exhaustion {exhaustion}/{EXHAUSTION_DEATH_THRESHOLD}; "
            f"-{exhaustion * 2} to D20 Tests, -{exhaustion * 5} ft Speed)."
        )
    else:
        note = f"{unit.name} holds breath underwater ({remaining} rounds remaining)."

    return BreathTickResult(
        can_breathe=False,
        breath_rounds_remaining=remaining,
        suffocating=gained > 0 or choking,
        exhaustion_gained=gained,
        total_suffocation_exhaustion=exhaustion,
        died_of_suffocation=died,
        note=note,
    )


def suffocation_d20_penalty(unit: Unit) -> int:
    """SRD 5.2 Exhaustion [Condition]: -2 per Exhaustion level on D20 Tests."""
    exh = int(underwater_meta(unit).get("suffocation_exhaustion", 0) or 0)
    return -2 * max(0, exh)


def suffocation_speed_penalty_feet(unit: Unit) -> int:
    """SRD 5.2 Exhaustion [Condition]: -5 ft Speed per Exhaustion level."""
    exh = int(underwater_meta(unit).get("suffocation_exhaustion", 0) or 0)
    return 5 * max(0, exh)


def underwater_weapon_attack_rule(
    attacker: Unit,
    *,
    attack_kind: AttackKind,
    damage_type: str,
    distance_feet: float | None = None,
    normal_range_feet: int | None = None,
    underwater: bool = True,
) -> UnderwaterAttackRule:
    """Exact SRD 5.2 Underwater Combat -> Impeded Weapons (p. 16).

    - Spell attacks (``ranged_spell`` / melee spell attacks) are unaffected by
      Impeded Weapons (the rule applies specifically to attacks with a weapon).
    - Melee weapon attack: Disadvantage if the attacker lacks a Swim Speed
      (and lacks Freedom of Movement) UNLESS the weapon deals Piercing damage.
    - Ranged weapon attack: automatically misses beyond the weapon's normal
      range, and has Disadvantage within normal range.
    """
    if not underwater:
        return UnderwaterAttackRule()

    if attack_kind == "melee":
        if has_freedom_of_movement(attacker) or unit_swim_speed_feet(attacker) > 0:
            return UnderwaterAttackRule()
        if str(damage_type).lower() == "piercing":
            return UnderwaterAttackRule()
        return UnderwaterAttackRule(
            auto_miss=False,
            disadvantage=True,
            reason=(
                "Underwater Impeded Weapon (SRD 5.2 p. 16): non-Piercing melee weapon "
                "has Disadvantage without a Swim Speed."
            ),
        )

    if attack_kind == "ranged_weapon":
        norm = int(normal_range_feet or getattr(attacker, "range_feet", 0) or 0)
        if distance_feet is not None and norm > 0 and distance_feet > norm + 1e-6:
            return UnderwaterAttackRule(
                auto_miss=True,
                disadvantage=True,
                reason=(
                    f"Underwater Impeded Weapon (SRD 5.2 p. 16): ranged weapon attack beyond "
                    f"normal range ({norm} ft) automatically misses."
                ),
            )
        return UnderwaterAttackRule(
            auto_miss=False,
            disadvantage=True,
            reason=(
                "Underwater Impeded Weapon (SRD 5.2 p. 16): ranged weapon attacks "
                "underwater have Disadvantage within normal range."
            ),
        )

    return UnderwaterAttackRule()


def underwater_fire_resistance(
    *,
    underwater: bool,
    damage_type: str,
    bypass_underwater_fire_resistance: bool = False,
) -> bool:
    """SRD 5.2 Underwater Combat -> Fire Resistance (p. 16).

    Anything underwater has Resistance to Fire damage, except effects that
    explicitly override it (e.g., Dragon Turtle Bite/Steam Breath p. 278,
    Steam Mephit Steam Breath p. 305).
    """
    if not underwater:
        return False
    if str(damage_type).lower() != "fire":
        return False
    return not bypass_underwater_fire_resistance


def swim_movement_cost_multiplier(
    unit: Unit,
    *,
    underwater: bool,
    in_difficult_terrain: bool = False,
) -> int:
    """SRD 5.2 Rules Glossary -> Swimming (p. 189).

    Returns movement cost multiplier per foot (1, 2, or 3):
    - With Swim Speed or Freedom of Movement: 1 (or 2 in Difficult Terrain unless FoM).
    - Without Swim Speed: 2 (+1 extra foot), or 3 (+2 extra feet in Difficult Terrain).
    """
    if not underwater:
        if in_difficult_terrain and not has_freedom_of_movement(unit):
            return 2
        return 1
    if has_freedom_of_movement(unit):
        return 1
    if unit_swim_speed_feet(unit) > 0:
        return 2 if in_difficult_terrain else 1
    return 3 if in_difficult_terrain else 2


def effective_underwater_speed_feet(unit: Unit, *, underwater: bool) -> int:
    """Return effective movement budget in feet when operating underwater."""
    base = max(unit.speed_feet, unit_swim_speed_feet(unit)) if underwater else unit.speed_feet
    penalty = suffocation_speed_penalty_feet(unit)
    return max(0, base - penalty)


def resolve_rough_water_check(
    unit: Unit,
    dice: Dice,
    *,
    dc: int = ROUGH_WATER_ATHLETICS_DC,
    surface_crossing: bool = False,
) -> RoughWaterCheckResult:
    """SRD 5.2 Swimming -> Rough Water (p. 189): DC 15 Strength (Athletics)."""
    if has_freedom_of_movement(unit):
        return RoughWaterCheckResult(
            auto_passed=True,
            succeeded=True,
            roll=None,
            total=None,
            dc=dc,
            reason="Freedom of Movement ignores rough-water drag.",
        )
    if surface_crossing and has_water_walk(unit):
        return RoughWaterCheckResult(
            auto_passed=True,
            succeeded=True,
            roll=None,
            total=None,
            dc=dc,
            reason="Water Walk crosses the churning surface without swimming.",
        )
    if unit_swim_speed_feet(unit) > 0:
        return RoughWaterCheckResult(
            auto_passed=True,
            succeeded=True,
            roll=None,
            total=None,
            dc=dc,
            reason=f"Swim Speed ({unit_swim_speed_feet(unit)} ft) handles rough currents cleanly.",
        )

    str_mod = ability_modifier(unit.strength)
    pb = int(getattr(unit, "proficiency_bonus", 2) or 2)
    profs = set(getattr(unit, "skill_proficiencies", ()) or ())
    exps = set(getattr(unit, "skill_expertise", ()) or ())
    bonus = str_mod + (pb * 2 if "athletics" in exps else (pb if "athletics" in profs else 0))
    bonus += suffocation_d20_penalty(unit)
    roll = dice.d20()
    total = roll + bonus
    ok = total >= dc
    return RoughWaterCheckResult(
        auto_passed=False,
        succeeded=ok,
        roll=roll,
        total=total,
        dc=dc,
        reason=(
            f"Athletics {roll}+{bonus}={total} vs DC {dc} ({'holds course' if ok else 'buffeted by current'})."
        ),
    )


def apply_underwater_arena_state(
    units: Iterable[Unit],
    *,
    underwater: bool = True,
    pillar_blessing_active: bool = False,
) -> None:
    """Tag all combat units for an underwater arena and initialize breath counters."""
    for unit in units:
        if unit.controller == "scenery":
            continue
        if underwater:
            set_underwater_meta(unit, submerged=True)
            if "underwater" not in unit.conditions:
                unit.conditions.append("underwater")
            if pillar_blessing_active and unit.controller == "player":
                if "pillar_tide_blessing" not in unit.conditions:
                    unit.conditions.append("pillar_tide_blessing")
            initialize_unit_breath(unit)
        else:
            set_underwater_meta(unit, submerged=False)
            if "underwater" in unit.conditions:
                unit.conditions = [c for c in unit.conditions if c != "underwater"]
            recover_breath(unit)


def assess_dive_readiness(
    party_units: Iterable[Unit],
    *,
    depth_feet: int,
    rough_water: bool = False,
    pillar_blessing_active: bool = False,
) -> DiveReadinessReport:
    """Assess party underwater exploration readiness before committing to a dive."""
    living = [u for u in party_units if not u.dead and u.hp > 0]
    breathing: list[str] = []
    breath_only: list[str] = []
    impeded: list[str] = []
    min_rounds = 9999

    for u in living:
        if pillar_blessing_active or can_breathe_underwater(u):
            breathing.append(u.id)
        else:
            breath_only.append(u.id)
            min_rounds = min(min_rounds, max_breath_rounds(u.constitution))
        if (
            u.attack_kind == "melee"
            and str(u.damage_type).lower() != "piercing"
            and not pillar_blessing_active
            and unit_swim_speed_feet(u) == 0
            and not has_freedom_of_movement(u)
        ):
            impeded.append(u.id)

    if not breath_only:
        min_rounds = 14_400  # 24 hr water breathing / amphibious coverage

    warnings: list[str] = []
    surface = depth_feet <= 0  # Quay, deck or beach: nobody holds their breath here.
    if breath_only and not surface:
        warnings.append(
            f"{len(breath_only)} hero(es) lack Water Breathing and must hold breath "
            f"(minimum {min_rounds} rounds; deep dives risk SRD 5.2 Suffocation Exhaustion)."
        )
    if depth_feet >= 80 and breath_only:
        warnings.append(
            f"Deep dive ({depth_feet} ft): Water Breathing ritual, Potion of Water Breathing, "
            "or 2410 Pillar blessing strongly recommended before descending."
        )
    if rough_water:
        warnings.append(
            "Rough water / Maelstrom surge: creatures without a Swim Speed, Freedom of Movement, "
            "or calmed currents face DC 15 Strength (Athletics) checks."
        )
    if impeded and not surface:
        warnings.append(
            f"{len(impeded)} hero(es) wield non-Piercing melee weapons without a Swim Speed "
            "(Disadvantage underwater per SRD 5.2 p. 16)."
        )

    # Even without Water Breathing, a shallow/moderate dive can be attempted on held breath,
    # while abyssal dives (>= 80 ft) require at least 10 rounds of breath or water breathing.
    can_attempt = bool(living) and (not breath_only or depth_feet < 80 or min_rounds >= 10)
    return DiveReadinessReport(
        depth_feet=depth_feet,
        rough_water=rough_water,
        all_can_breathe=len(breath_only) == 0,
        breathing_hero_ids=tuple(breathing),
        breath_hold_only_ids=tuple(breath_only),
        min_hold_breath_rounds=min_rounds if living else 0,
        impeded_melee_hero_ids=tuple(impeded),
        warnings=tuple(warnings),
        can_attempt_dive=can_attempt,
    )
