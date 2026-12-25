"""Conjure Elemental (Level 5 Conjuration, Druid, Wizard) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions → Conjure Elemental (p. 118),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any, Literal

from srd.c5_l4_l6_spells import SpellSpec

CONJURE_ELEMENTAL_RANGE_FEET = 60
CONJURE_ELEMENTAL_RANGE_SQUARES = 12
CONJURE_ELEMENTAL_DURATION_ROUNDS = 100  # Concentration, up to 10 minutes
CONJURE_ELEMENTAL_FOOTPRINT = 2  # Large (2x2 squares)

ElementKey = Literal["air", "earth", "fire", "water"]

ELEMENT_DAMAGE_TYPE: dict[str, str] = {
    "air": "lightning",
    "earth": "thunder",
    "fire": "fire",
    "water": "cold",
}

ELEMENT_LABELS: dict[str, str] = {
    "air": "Air (Lightning)",
    "earth": "Earth (Thunder)",
    "fire": "Fire (Fire)",
    "water": "Water (Cold)",
}


def initial_damage_dice(slot_level: int) -> int:
    """Conjure Elemental (p. 118): 8d8 on failed initial DEX save, +1d8 per slot above 5."""
    rank = max(5, int(slot_level))
    return 8 + (rank - 5)


def repeat_damage_dice(slot_level: int) -> int:
    """Conjure Elemental (p. 118): 4d8 on failed repeat DEX save, +1d8 per slot above 5."""
    rank = max(5, int(slot_level))
    return 4 + (rank - 5)


def spirit_footprint_cells(origin: tuple[int, int]) -> list[tuple[int, int]]:
    """Return the 2×2 Large intangible spirit cells at `origin`."""
    ox, oy = origin
    return [(ox + dx, oy + dy) for dx in range(CONJURE_ELEMENTAL_FOOTPRINT) for dy in range(CONJURE_ELEMENTAL_FOOTPRINT)]


def unit_in_spirit_space(origin: tuple[int, int], unit: Any) -> bool:
    """True if `unit` overlaps the spirit's Large space."""
    scells = set(spirit_footprint_cells(origin))
    ucells = set(unit.occupied_cells()) if hasattr(unit, "occupied_cells") else {(unit.position.x, unit.position.y)}
    return bool(scells & ucells)


def unit_within_5ft_of_spirit(origin: tuple[int, int], unit: Any) -> bool:
    """True if `unit` is within 5 feet (Chebyshev distance <= 1) of the spirit."""
    scells = spirit_footprint_cells(origin)
    ucells = list(unit.occupied_cells()) if hasattr(unit, "occupied_cells") else [(unit.position.x, unit.position.y)]
    return min(max(abs(sx - ux), abs(sy - uy)) for sx, sy in scells for ux, uy in ucells) <= 1


SPELL_SPEC = SpellSpec(
    id="conjure_elemental",
    name="Conjure Elemental",
    level=5,
    school="conjuration",
    srd_page=118,
    casting_time="Action",
    range_feet=CONJURE_ELEMENTAL_RANGE_FEET,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=CONJURE_ELEMENTAL_DURATION_ROUNDS,
    save_ability="DEX",
    damage_dice="8d8",
    damage_type="lightning",
    upcast_scaling="+1d8 damage per slot level above 5",
    exploration_consumer=False,
    combat_mode="summoned_hazard_restraint",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "conjure_elemental": {
        "name": "Conjure Elemental",
        "level": 5,
        "school": "conjuration",
        "classes": ["druid", "wizard"],
    },
}

AREA_IDS: frozenset[str] = frozenset({"conjure_elemental"})
CHOICE_IDS: frozenset[str] = frozenset({"conjure_elemental", "conjure_elemental_trigger"})
ICON_IDS: tuple[str, ...] = ("conjure_elemental",)


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Conjure Elemental (Action, L5+ slot, Concentration 10 min)."""
    abilities["conjure_elemental"] = definition(
        id="conjure_elemental",
        label="Conjure Elemental",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=CONJURE_ELEMENTAL_DURATION_ROUNDS,
        range_feet=CONJURE_ELEMENTAL_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon="conjure_elemental",
        delivery="area",
        save_ability="DEX",
        requires_los=True,
        requires_seen=True,
        description=(
            "Action. Concentration, 10 min. Summon a Large intangible elemental spirit "
            "(Air/Lightning, Earth/Thunder, Fire/Fire, or Water/Cold) in an unoccupied space "
            "within 60 ft. When a creature you can see enters its space or starts its turn "
            "within 5 ft and no creature is Restrained by it, you can force a DEX save: "
            "8d8 damage (+1d8/slot above 5) and Restrained. At turn start, a Restrained target "
            "repeats the save, taking 4d8 (+1d8/slot) on a fail or freeing itself on a success."
        ),
    )
