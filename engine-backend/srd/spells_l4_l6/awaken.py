"""Spell Descriptions → Awaken, rules/SRD_CC_v5.2.pdf, pp. 111–112; see NOTICE.

Level 5 Transmutation (Bard, Druid)
Casting Time: 8 hours | Range: Touch | Duration: Instantaneous
Components: V, S, M (an agate worth 1,000+ GP, which the spell consumes)

Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "awaken"
AGATE_MIN_GP: int = 1000
CAST_TIME_ROUNDS: int = 4800  # 8 hours = 480 minutes = 4,800 rounds (SRD p. 111)
CHARM_DURATION_DAYS: int = 30
ROUNDS_PER_DAY: int = 14400
CHARM_DURATION_ROUNDS: int = CHARM_DURATION_DAYS * ROUNDS_PER_DAY  # 432,000 rounds
MAX_TARGET_INT: int = 3
AWAKENED_INT: int = 10

ELIGIBLE_CREATURE_TYPES: frozenset[str] = frozenset({"beast", "plant"})
ELIGIBLE_SIZES: frozenset[str] = frozenset({"tiny", "small", "medium", "large", "huge"})

# SRD 5.2 Monsters → Awakened Shrub / Awakened Tree (referenced on p. 112)
NATURAL_PLANT_PROFILES: dict[str, dict[str, Any]] = {
    "awakened_shrub": {
        "stat_block": "awakened_shrub",
        "size": "small",
        "creature_type": "plant",
        "armor_class": 9,
        "hp_max": 10,
        "speed_feet": 20,
        "intelligence": AWAKENED_INT,
        "human_senses": True,
    },
    "awakened_tree": {
        "stat_block": "awakened_tree",
        "size": "huge",
        "creature_type": "plant",
        "armor_class": 13,
        "hp_max": 59,
        "speed_feet": 20,
        "intelligence": AWAKENED_INT,
        "human_senses": True,
    },
}

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Awaken",
    level=5,
    school="transmutation",
    srd_page=111,
    casting_time="8 hours",
    range_feet=5,
    components="V, S, M (an agate worth 1,000+ GP, which the spell consumes)",
    material_cost_gp=AGATE_MIN_GP,
    material_consumed=True,
    concentration=False,
    duration_rounds=0,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="utility_noncombat",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Awaken",
        "level": 5,
        "school": "transmutation",
        "classes": ["bard", "druid"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


@dataclass(frozen=True, slots=True)
class AwakenTarget:
    """Target descriptor for Awaken (Beast/Plant creature with INT <= 3, or natural plant)."""

    target_id: str
    name: str
    kind: str  # "beast" | "plant" | "natural_plant" | other (rejected)
    size: str = "medium"
    intelligence: int | None = 2


def validate_awaken_target(target: AwakenTarget) -> dict[str, Any]:
    """Validate target eligibility per SRD pp. 111–112 and return permanent awakening traits."""
    kind = (target.kind or "").strip().lower()
    size = (target.size or "medium").strip().lower()
    if size not in ELIGIBLE_SIZES:
        raise ValueError(f"Awaken cannot target a {size} creature or plant (Huge or smaller only).")
    if kind == "natural_plant":
        profile_key = "awakened_tree" if size in {"large", "huge"} else "awakened_shrub"
        return {
            **NATURAL_PLANT_PROFILES[profile_key],
            "from_natural_plant": True,
            "original_size": size,
        }
    if kind not in ELIGIBLE_CREATURE_TYPES:
        raise ValueError(
            f"Awaken requires a Beast or Plant creature (INT <= 3) or a natural plant, not {kind}."
        )
    if target.intelligence is None or int(target.intelligence) > MAX_TARGET_INT:
        raise ValueError(
            f"Awaken requires a Beast or Plant creature with Intelligence {MAX_TARGET_INT} or less."
        )
    return {
        "stat_block": "",
        "size": size,
        "creature_type": kind,
        "intelligence": AWAKENED_INT,
        "human_senses": False,
        "from_natural_plant": False,
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Awaken in the spell ability catalog (combat-restricted by 8-hour cast time)."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Awaken",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        disabled_reason="8-hour casting time — cast outside combat during exploration.",
        description=(
            "8 hours. Touch, Instantaneous (consumes a 1,000+ GP agate). Give a Beast or Plant "
            "creature (INT 3 or less) or a natural plant Intelligence 10 and one language you know. "
            "Charmed for 30 days or until you or your allies damage it."
        ),
    )
