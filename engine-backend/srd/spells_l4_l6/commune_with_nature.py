"""Commune with Nature (Level 5 Divination Ritual — Druid, Ranger).

Spell Descriptions -> Commune with Nature, rules/SRD_CC_v5.2.1.pdf, pp. 116-117.
Longer Casting Times & Rituals, rules/SRD_CC_v5.2.1.pdf, p. 105:
  - Casting Time: 1 minute (10 rounds, paid L5+ slot) or Ritual (11 minutes =
    110 rounds, 0 slots). Combat-restricted.
  - Range: Self; Components: V, S; Duration: Instantaneous.
  - Radius: 3 miles (15,840 ft) outdoors; 300 ft in caves and other natural
    underground settings; does not function in built/constructed environments
    (castles, settlements, constructed dungeons).
  - Choose 3 facts from the SRD categories (adaptation A2: grounded in authored
    location/territory data; unrelated locations and identities remain hidden).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

COMMUNE_WITH_NATURE_ID = "commune_with_nature"
COMMUNE_WITH_NATURE_PAID_ROUNDS = 10  # 1 minute
COMMUNE_WITH_NATURE_RITUAL_ROUNDS = 110  # 1 minute + 10 minutes (Rituals, p. 105)
COMMUNE_WITH_NATURE_MAX_CHOICES = 3
OUTDOOR_RADIUS_FEET = 3 * 5280  # 3 miles = 15,840 ft
UNDERGROUND_RADIUS_FEET = 300

ENVIRONMENT_RADIUS_FEET: dict[str, int | None] = {
    "outdoor": OUTDOOR_RADIUS_FEET,
    "natural_underground": UNDERGROUND_RADIUS_FEET,
    "built": None,
}

COMMUNE_WITH_NATURE_FACT_CATEGORIES: dict[str, str] = {
    "settlements": "Locations of settlements",
    "portals": "Locations of portals to other planes of existence",
    "powerful_creature": "Location of one CR 10+ Celestial, Elemental, Fey, Fiend, or Undead",
    "prevalent_plant": "Most prevalent kind of plant",
    "prevalent_mineral": "Most prevalent kind of mineral",
    "prevalent_beast": "Most prevalent kind of Beast",
    "bodies_of_water": "Locations of bodies of water",
}

SPELL_SPEC = SpellSpec(
    id=COMMUNE_WITH_NATURE_ID,
    name="Commune with Nature",
    level=5,
    school="divination",
    srd_page=116,
    casting_time="1 minute or Ritual",
    range_feet=0,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=0,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="restricted_1m",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    COMMUNE_WITH_NATURE_ID: {
        "name": "Commune with Nature",
        "level": 5,
        "school": "divination",
        "classes": ["druid", "ranger"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (COMMUNE_WITH_NATURE_ID,)


@dataclass(frozen=True)
class TerritoryFact:
    """Single authored territory fact scoped by category and distance in feet."""

    category: str
    summary: str
    distance_feet: int
    region_id: str = ""


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build the combat-restricted AbilityDef for Commune with Nature."""
    return {
        COMMUNE_WITH_NATURE_ID: definition(
            id=COMMUNE_WITH_NATURE_ID,
            label="Commune with Nature",
            kind="spell",
            cost="action",
            slot_level=5,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=COMMUNE_WITH_NATURE_ID,
            delivery="buff",
            requires_los=False,
            disabled_reason=(
                "Casting Time is 1 minute or Ritual — cast in exploration "
                "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
            ),
            description=(
                "1 minute or Ritual (exploration). Outdoors (3 miles) or natural "
                "underground (300 ft), learn 3 facts about settlements, portals, "
                "CR 10+ outsiders, prevalent plants/minerals/Beasts, or water."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Auto-discovery hook for srd.spells_l4_l6."""
    abilities.update(build_ability_defs(definition))


def radius_for_environment(environment: str) -> int:
    """Return applicable radius in feet, or raise ValueError for built/unknown environments."""
    env = environment.strip().lower()
    if env not in ENVIRONMENT_RADIUS_FEET:
        raise ValueError(
            f"Unknown environment {environment!r}; expected one of {tuple(ENVIRONMENT_RADIUS_FEET)}."
        )
    radius = ENVIRONMENT_RADIUS_FEET[env]
    if radius is None:
        raise ValueError(
            "Commune with Nature doesn't function where nature has been replaced by "
            "construction (castles, settlements, or built interiors)."
        )
    return radius


def validate_fact_choices(choices: list[str] | tuple[str, ...]) -> tuple[str, ...]:
    """Validate up to 3 distinct permitted fact categories (SRD 5.2 p. 117)."""
    normalized = tuple(c.strip().lower() for c in choices)
    if not normalized:
        raise ValueError("Choose up to three facts to learn with Commune with Nature.")
    if len(normalized) > COMMUNE_WITH_NATURE_MAX_CHOICES:
        raise ValueError(
            f"Commune with Nature reveals at most {COMMUNE_WITH_NATURE_MAX_CHOICES} facts; "
            f"got {len(normalized)}."
        )
    if len(set(normalized)) != len(normalized):
        raise ValueError("Each chosen Commune with Nature fact category must be distinct.")
    for cat in normalized:
        if cat not in COMMUNE_WITH_NATURE_FACT_CATEGORIES:
            raise ValueError(
                f"Unknown Commune with Nature fact category {cat!r}; "
                f"permitted: {tuple(COMMUNE_WITH_NATURE_FACT_CATEGORIES)}."
            )
    return normalized


def filter_territory_facts(
    facts: list[TerritoryFact],
    *,
    choices: tuple[str, ...],
    environment: str,
    region_id: str,
) -> dict[str, list[str]]:
    """Return truthful facts within `region_id` and applicable radius; hide outside/unrelated data."""
    max_radius = radius_for_environment(environment)
    results: dict[str, list[str]] = {}
    for cat in choices:
        matching = [
            f.summary
            for f in facts
            if f.category == cat
            and f.distance_feet <= max_radius
            and (not f.region_id or f.region_id == region_id)
        ]
        if cat == "powerful_creature" and len(matching) > 1:
            matching = matching[:1]  # SRD p. 117: location of ONE CR 10+ creature
        results[cat] = matching if matching else [f"None sensed within {max_radius} feet."]
    return results
