"""Spell Descriptions → Scrying, rules/SRD_CC_v5.2.1.pdf, p. 160; see NOTICE.

Level 5 Divination (Bard, Cleric, Druid, Warlock, Wizard)
Casting Time: 10 minutes | Range: Self | Duration: Concentration, up to 10 minutes
Components: V, S, M (a focus worth 1,000+ GP, such as a crystal ball, mirror, or water-filled font)

Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A2 + A4).
"""
from __future__ import annotations

from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "scrying"
FOCUS_MIN_GP: int = 1000
CAST_TIME_ROUNDS: int = 100       # 10 minutes (SRD p. 160)
DURATION_ROUNDS: int = 100        # Concentration, up to 10 minutes
RETRY_LOCK_ROUNDS: int = 14400    # 24 hours on successful save

# Knowledge & Connection Save Modifier tables, rules/SRD_CC_v5.2.1.pdf, p. 160.
KNOWLEDGE_MODIFIERS: dict[str, int] = {
    "secondhand": 5,   # heard of the target (+5)
    "firsthand": 0,    # met the target (+0)
    "extensive": -5,   # know the target well (-5)
}

CONNECTION_MODIFIERS: dict[str, int] = {
    "none": 0,
    "likeness": -2,     # picture or other likeness (-2)
    "possession": -4,   # garment or other possession (-4)
    "body_part": -10,   # body part, lock of hair, or bit of nail (-10)
}

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Scrying",
    level=5,
    school="divination",
    srd_page=160,
    casting_time="10 minutes",
    range_feet=0,
    components="V, S, M (a focus worth 1,000+ GP)",
    material_cost_gp=FOCUS_MIN_GP,
    material_consumed=False,
    concentration=True,
    duration_rounds=DURATION_ROUNDS,
    save_ability="WIS",
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="restricted_10m",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Scrying",
        "level": 5,
        "school": "divination",
        "classes": ["bard", "cleric", "druid", "warlock", "wizard"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


def scrying_save_modifier(knowledge: str = "firsthand", connection: str = "none") -> int:
    """Compute exact SRD p. 160 Wisdom save modifier from knowledge + physical connection."""
    k = knowledge.strip().lower()
    c = connection.strip().lower()
    if k not in KNOWLEDGE_MODIFIERS:
        raise ValueError(f"Unknown Scrying knowledge level: {knowledge!r}")
    if c not in CONNECTION_MODIFIERS:
        raise ValueError(f"Unknown Scrying connection level: {connection!r}")
    return KNOWLEDGE_MODIFIERS[k] + CONNECTION_MODIFIERS[c]


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Scrying in the spell ability catalog (combat-restricted by 10-minute cast time)."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Scrying",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=DURATION_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        save_ability="WIS",
        requires_los=False,
        disabled_reason=(
            "Casting Time is 10 minutes — cast in exploration "
            "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
        ),
        description=(
            "10 minutes (exploration). Concentration, 10 min (requires 1,000+ GP focus). Observe "
            "a creature on the same plane (WIS save modified by knowledge & connection; 24h lock "
            "on success; mobile sensor on fail) or a familiar location (fixed sensor)."
        ),
    )
