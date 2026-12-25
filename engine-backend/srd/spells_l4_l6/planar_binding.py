"""Spell Descriptions -> Planar Binding, rules/SRD_CC_v5.2.pdf, pp. 152-153; see NOTICE.

Level 5 Abjuration (Bard, Cleric, Druid, Warlock, Wizard)
Casting Time: 1 hour | Range: 60 feet | Duration: 24 hours (non-Concentration)
Components: V, S, M (a jewel worth 1,000+ GP, which the spell consumes)
Using a Higher-Level Spell Slot: L6 (10 days), L7 (30 days), L8 (180 days), L9 (366 days).

Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A2 + A4).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "planar_binding"
MATERIAL_COST_GP: int = 1000  # Jewel worth 1,000+ GP, consumed (SRD p. 152)
CASTING_TIME_ROUNDS: int = 600  # 1 hour = 60 min * 10 rounds/min (SRD p. 152)
RANGE_FEET: int = 60
ROUNDS_PER_DAY: int = 14400  # 24 hours * 600 rounds/hour

ELIGIBLE_CREATURE_TYPES: frozenset[str] = frozenset(
    {"celestial", "elemental", "fey", "fiend"}
)

# SRD p. 153: Using a Higher-Level Spell Slot
DURATION_DAYS_BY_SLOT: dict[int, int] = {
    5: 1,    # 24 hours
    6: 10,   # 10 days
    7: 30,   # 30 days
    8: 180,  # 180 days
    9: 366,  # 366 days
}

# A2 backend-supported service menu (no free-form text; SRD p. 153 examples).
SERVICE_OPTIONS: dict[str, dict[str, str]] = {
    "accompany": {
        "label": "Accompany on adventure",
        "description": "Follow the caster on the adventure and assist in combat.",
    },
    "guard_location": {
        "label": "Guard this location",
        "description": "Stand watch over the binding site and deter intruders.",
    },
    "deliver_message": {
        "label": "Deliver a message",
        "description": "Deliver an authored message and report back upon completion.",
    },
}

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Planar Binding",
    level=5,
    school="abjuration",
    srd_page=152,
    casting_time="1 hour",
    range_feet=RANGE_FEET,
    components="V, S, M (a jewel worth 1,000+ GP, which the spell consumes)",
    material_cost_gp=MATERIAL_COST_GP,
    material_consumed=True,
    concentration=False,
    duration_rounds=ROUNDS_PER_DAY,
    save_ability="CHA",
    damage_dice="",
    damage_type="",
    upcast_scaling="L6 10 days, L7 30 days, L8 180 days, L9 366 days",
    exploration_consumer=True,
    combat_mode="utility_noncombat",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Planar Binding",
        "level": 5,
        "school": "abjuration",
        "classes": ["bard", "cleric", "druid", "warlock", "wizard"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


@dataclass(frozen=True, slots=True)
class BindingTarget:
    """Eligible extraplanar target metadata for Planar Binding (SRD pp. 152-153)."""

    target_id: str
    name: str
    creature_type: str
    charisma_score: int = 10
    save_bonus: int = 0
    distance_feet: float = 10.0
    same_location: bool = True
    still_present: bool = True
    hostile: bool = False
    summoning_spell: str | None = None
    summon_expires_round: int | None = None
    plane: str = "material"


def validate_creature_type(creature_type: str) -> str:
    """SRD p. 153: only Celestial, Elemental, Fey, or Fiend creatures can be bound."""
    normalized = creature_type.strip().lower()
    if normalized not in ELIGIBLE_CREATURE_TYPES:
        allowed = ", ".join(sorted(ELIGIBLE_CREATURE_TYPES))
        raise ValueError(
            f"Planar Binding only targets {allowed} creatures (got '{creature_type}')."
        )
    return normalized


def validate_service_option(service_id: str) -> str:
    """Validate an A2 backend-supported service instruction."""
    normalized = service_id.strip().lower()
    if normalized not in SERVICE_OPTIONS:
        allowed = ", ".join(sorted(SERVICE_OPTIONS))
        raise ValueError(
            f"Unsupported Planar Binding service '{service_id}' (allowed: {allowed})."
        )
    return normalized


def duration_days_for_slot(slot_level: int) -> int:
    """Return binding duration in days for slot level 5..9 (SRD p. 153)."""
    if slot_level not in DURATION_DAYS_BY_SLOT:
        raise ValueError(
            f"Planar Binding requires a level 5-9 spell slot (got level {slot_level})."
        )
    return DURATION_DAYS_BY_SLOT[slot_level]


def duration_rounds_for_slot(slot_level: int) -> int:
    """Return binding duration in rounds for slot level 5..9 (SRD p. 153)."""
    return duration_days_for_slot(slot_level) * ROUNDS_PER_DAY


def validate_continuous_range(
    distance_feet: float,
    *,
    same_location: bool = True,
    still_present: bool = True,
) -> None:
    """SRD p. 153: target must remain within 60 feet for the entire 1-hour casting."""
    if not still_present or not same_location:
        raise ValueError(
            "Target left the location before the 1-hour casting of Planar Binding completed."
        )
    if float(distance_feet) > RANGE_FEET + 1e-9:
        raise ValueError(
            f"Target moved beyond {RANGE_FEET} feet ({distance_feet:.1f} ft) during Planar Binding casting."
        )


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Planar Binding in ABILITIES via the isolated L4-L6 auto-discovery loader."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Planar Binding",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=ROUNDS_PER_DAY,
        range_feet=RANGE_FEET,
        touch=False,
        max_targets=1,
        target_filter="enemy",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="save",
        save_ability="CHA",
        requires_los=True,
        disabled_reason=(
            "1-hour casting time - cast outside combat to bind a Celestial, Elemental, Fey, or Fiend."
        ),
        description=(
            "1 hour. 60 ft, 24 hours (L6 10d, L7 30d, L8 180d, L9 366d). Consumes a 1,000+ GP "
            "jewel. Bind a Celestial, Elemental, Fey, or Fiend on a failed CHA save, extending "
            "any linked summoning spell duration to match."
        ),
    )
