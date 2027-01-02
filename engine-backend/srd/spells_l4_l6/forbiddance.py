"""Spell Descriptions → Forbiddance, rules/SRD_CC_v5.2.1.pdf, p. 133; see NOTICE.

Level 6 Abjuration (Cleric)
Casting Time: 10 minutes or Ritual | Range: Touch | Duration: 1 day (permanent after 30 daily casts)
Components: V, S, M (ruby dust worth 1,000+ GP — consumed only on the 30th consecutive casting)

Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
"""
from __future__ import annotations

from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "forbiddance"
RUBY_DUST_MIN_GP: int = 1000
CAST_TIME_ROUNDS: int = 100          # 10 minutes (SRD p. 133)
RITUAL_CAST_ROUNDS: int = 200        # 10 min + 10 min Ritual (Rules Glossary -> Ritual)
ONE_DAY_ROUNDS: int = 14400          # 24 hours
MAX_FLOOR_SQ_FEET: int = 40000       # up to 40,000 sq ft
MAX_HEIGHT_FEET: int = 30            # 30 feet above the floor
PERMANENCE_DAYS: int = 30            # 30 consecutive daily castings -> permanent until dispelled

ELIGIBLE_CREATURE_TYPES: frozenset[str] = frozenset(
    {"aberration", "celestial", "elemental", "fey", "fiend", "undead"}
)
DAMAGE_TYPES: frozenset[str] = frozenset({"radiant", "necrotic"})
BLOCKED_TRAVEL_MODES: frozenset[str] = frozenset(
    {"teleport", "portal", "gate", "planar", "astral", "ethereal", "feywild", "shadowfell", "plane_shift"}
)

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Forbiddance",
    level=6,
    school="abjuration",
    srd_page=133,
    casting_time="10 minutes or Ritual",
    range_feet=5,
    components="V, S, M (ruby dust worth 1,000+ GP)",
    material_cost_gp=RUBY_DUST_MIN_GP,
    material_consumed=False,
    concentration=False,
    duration_rounds=ONE_DAY_ROUNDS,
    save_ability=None,
    damage_dice="5d10",
    damage_type="radiant/necrotic",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="restricted_10m",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Forbiddance",
        "level": 6,
        "school": "abjuration",
        "classes": ["cleric"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


def validate_forbiddance_params(
    *,
    floor_sq_feet: int,
    creature_types: list[str] | tuple[str, ...],
    damage_type: str,
) -> tuple[list[str], str]:
    """Validate floor area (<=40,000 sq ft), chosen creature types, and Radiant/Necrotic damage."""
    if int(floor_sq_feet) <= 0 or int(floor_sq_feet) > MAX_FLOOR_SQ_FEET:
        raise ValueError(
            f"Forbiddance protects 1 to {MAX_FLOOR_SQ_FEET:,} sq ft of floor space (got {floor_sq_feet})."
        )
    if not creature_types:
        raise ValueError("Choose at least one creature type for Forbiddance.")
    normalized = sorted({str(t).strip().lower() for t in creature_types})
    invalid = [t for t in normalized if t not in ELIGIBLE_CREATURE_TYPES]
    if invalid:
        raise ValueError(
            f"Invalid Forbiddance creature type(s): {invalid}; choose from {sorted(ELIGIBLE_CREATURE_TYPES)}."
        )
    dtype = str(damage_type).strip().lower()
    if dtype not in DAMAGE_TYPES:
        raise ValueError(f"Forbiddance damage type must be 'radiant' or 'necrotic', got {damage_type!r}.")
    return normalized, dtype


def point_in_ward(
    ward_tiles: set[tuple[int, int]],
    *,
    x: int,
    y: int,
    altitude_feet: float = 0.0,
) -> bool:
    """True when `(x, y)` is inside `ward_tiles` and within 0..30 ft above the floor (SRD p. 133)."""
    if altitude_feet < 0 or altitude_feet > MAX_HEIGHT_FEET:
        return False
    return (int(x), int(y)) in ward_tiles


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Forbiddance in the spell ability catalog (combat-restricted by 10-min cast time)."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Forbiddance",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=ONE_DAY_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        disabled_reason=(
            "Casting Time is 10 minutes or Ritual — cast in exploration "
            "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
        ),
        description=(
            "10 minutes or Ritual (exploration). Touch, 1 day (permanent after 30 daily casts, "
            "consuming 1,000+ GP ruby dust on the 30th). Ward up to 40,000 sq ft (30 ft high) "
            "against teleportation, portals, and planar travel; deals 5d10 Radiant or Necrotic "
            "to chosen creature types on first entry per turn or turn end unless password spoken."
        ),
    )
