"""W4 Batch A — Detection, Divination & Identification (7 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Augury p. 111, Comprehend Languages p. 117,
Detect Evil and Good p. 123, Detect Poison and Disease p. 123, Identify p. 142,
Locate Animals or Plants p. 144, Locate Object p. 145), Spellcasting → Rituals
(p. 104), and Wizard → Ritual Adept (p. 78), rules/SRD_CC_v5.2.pdf; attribution
in NOTICE.
"""

from __future__ import annotations

from collections.abc import Iterable

from los import has_los, occluder_cells
from models import Unit

W4_BATCH_A_SPELLS: frozenset[str] = frozenset({
    "detect_evil_and_good",
    "detect_poison_and_disease",
    "identify",
    "comprehend_languages",
    "augury",
    "locate_object",
    "locate_animals_or_plants",
})

# SRD 5.2 Ritual tags for Batch A:
# - Detect Poison and Disease (p. 123): Action or Ritual
# - Identify (p. 142): 1 minute or Ritual
# - Comprehend Languages (p. 117): Action or Ritual
# - Augury (p. 111): 1 minute or Ritual
# - Locate Animals or Plants (p. 144): Action or Ritual
# (Detect Evil and Good and Locate Object are NOT Rituals.)
W4_BATCH_A_RITUALS: frozenset[str] = frozenset({
    "detect_poison_and_disease",
    "identify",
    "comprehend_languages",
    "augury",
    "locate_animals_or_plants",
})

# Casting time constants (1 round = 6 seconds; 1 minute = 10 rounds; Ritual = +100 rounds).
ONE_MINUTE_ROUNDS = 10
ONE_HOUR_ROUNDS = 600
TEN_MINUTES_ROUNDS = 100

# SRD 5.2 p. 123 — Detect Evil and Good creature types.
DETECT_EVIL_GOOD_TYPES: frozenset[str] = frozenset({
    "aberration",
    "celestial",
    "elemental",
    "fey",
    "fiend",
    "undead",
})

# Known venomous / poisonous creature kinds in the engine catalog.
VENOMOUS_CREATURE_KINDS: frozenset[str] = frozenset({
    "giant_spider_natural",
    "giant_insect_centipede",
    "giant_insect_wasp",
})

# Truthful combat disabled reasons (A3 accepted contract).
DETECT_EVIL_GOOD_EMPTY_REASON = (
    "No Aberrations, Celestials, Elementals, Fey, Fiends, or Undead within 30 ft."
)
DETECT_POISON_EMPTY_REASON = (
    "No poisons, venomous creatures, or magical contagions within 30 ft."
)
IDENTIFY_COMBAT_REASON = "1-minute casting time; cast outside combat."
COMPREHEND_LANGUAGES_COMBAT_REASON = "No foreign languages to translate in this fight."
AUGURY_COMBAT_REASON = "1-minute casting time; cast outside combat."
LOCATE_OBJECT_COMBAT_REASON = "Cast outside combat to locate objects."
LOCATE_ANIMALS_PLANTS_COMBAT_REASON = "Cast outside combat to track beasts or plants."


def is_detect_evil_and_good_active(unit: Unit) -> bool:
    return (
        "detect_evil_and_good" in unit.conditions
        or unit.concentrating_ability == "detect_evil_and_good"
        or any(e.get("spell") == "detect_evil_and_good" for e in unit.status_sources)
    )


def is_detect_poison_and_disease_active(unit: Unit) -> bool:
    return (
        "detect_poison_and_disease" in unit.conditions
        or unit.concentrating_ability == "detect_poison_and_disease"
        or any(e.get("spell") == "detect_poison_and_disease" for e in unit.status_sources)
    )


def is_comprehend_languages_active(unit: Unit) -> bool:
    return "comprehend_languages" in unit.conditions or any(
        e.get("spell") == "comprehend_languages" for e in unit.status_sources
    )


def is_locate_object_active(unit: Unit) -> bool:
    return (
        "locate_object" in unit.conditions
        or unit.concentrating_ability == "locate_object"
        or any(e.get("spell") == "locate_object" for e in unit.status_sources)
    )


def compass_direction(dx: int, dy: int) -> str:
    """Grid direction where -y is North and +x is East."""
    if dx == 0 and dy == 0:
        return "here"
    ns = "N" if dy < 0 else ("S" if dy > 0 else "")
    ew = "E" if dx > 0 else ("W" if dx < 0 else "")
    return ns + ew


def combat_evil_good_findings(game, caster: Unit) -> list[str]:
    """Detect Evil and Good (p. 123): sense location of 6 creature types & Hallow within 30 ft."""
    origin = (caster.position.x, caster.position.y)
    blockers = occluder_cells(
        (u for u in game.units.values() if u.controller == "scenery"),
        caster.id,
        "",
    )
    findings: list[str] = []
    for unit in sorted(game.units.values(), key=lambda u: u.id):
        if unit.controller == "scenery" or unit.dead or unit.id == caster.id:
            continue
        from srd.w4_wards import effective_creature_type
        ctype = effective_creature_type(unit)
        if ctype not in DETECT_EVIL_GOOD_TYPES:
            continue
        pos = (unit.position.x, unit.position.y)
        dist_sq = max(abs(pos[0] - origin[0]), abs(pos[1] - origin[1]))
        if dist_sq > 6:
            continue
        if pos != origin and not has_los(origin, pos, blockers):
            continue
        dist_ft = dist_sq * 5
        direction = compass_direction(pos[0] - origin[0], pos[1] - origin[1])
        from srd.epic_boons import blindsight_range_squares, has_truesight_to
        unseen = (
            unit.controller != caster.controller
            and ("invisible" in unit.conditions or "hidden" in unit.conditions)
            and "see_invisibility" not in caster.conditions
            and not has_truesight_to(caster, unit)
            and dist_sq > blindsight_range_squares(caster)
        )
        type_label = ctype.title()
        if unseen:
            findings.append(
                f"Unseen {type_label} {dist_ft} ft {direction} at ({pos[0]}, {pos[1]})"
            )
        else:
            findings.append(
                f"{type_label} ({unit.name}) {dist_ft} ft {direction} at ({pos[0]}, {pos[1]})"
            )

    hallow_note = getattr(game, "arena_hallow", None)
    if hallow_note:
        findings.append(f"Hallow effect sensed: {hallow_note}")
    return findings


def _unit_poison_details(unit: Unit) -> list[str]:
    """Return concrete poison/venom/contagion markers on a combat unit."""
    tags: list[str] = []
    if "poisoned" in unit.conditions:
        tags.append("Poisoned condition")
    if unit.kind in VENOMOUS_CREATURE_KINDS or (unit.damage_type or "").lower() == "poison":
        tags.append("venomous creature (Poison)")
    elif any(
        (atk.damage_type or "").lower() == "poison"
        for atk in getattr(unit, "attacks", []) or []
    ):
        tags.append("venomous attack (Poison)")
    for src in unit.status_sources:
        sp = src.get("spell", "")
        if sp in {"ray_of_sickness", "poison_spray"} and "poison magic" not in tags:
            tags.append(f"poison effect ({sp.replace('_', ' ').title()})")
    for cond in unit.conditions:
        if "contagion" in cond or "disease" in cond:
            tags.append(f"magical contagion ({cond.replace('_', ' ')})")
    return tags


def combat_poison_disease_findings(game, caster: Unit) -> list[str]:
    """Detect Poison and Disease (p. 123): sense poisons, venomous creatures, and contagions within 30 ft."""
    origin = (caster.position.x, caster.position.y)
    blockers = occluder_cells(
        (u for u in game.units.values() if u.controller == "scenery"),
        caster.id,
        "",
    )
    findings: list[str] = []
    for unit in sorted(game.units.values(), key=lambda u: u.id):
        if unit.controller == "scenery" or unit.dead:
            continue
        pos = (unit.position.x, unit.position.y)
        dist_sq = max(abs(pos[0] - origin[0]), abs(pos[1] - origin[1]))
        if dist_sq > 6:
            continue
        if pos != origin and not has_los(origin, pos, blockers):
            continue
        details = _unit_poison_details(unit)
        if details:
            findings.append(
                f"{unit.name}: {', '.join(details)} at ({pos[0]}, {pos[1]})"
            )

    for extra in getattr(game, "arena_poisons", None) or ():
        findings.append(str(extra))
    return findings


def encounter_evil_good_types(creatures: Iterable) -> list[str]:
    """Return sorted human-readable Detect Evil and Good types present in an encounter spec."""
    found: set[str] = set()
    for cr in creatures:
        ctype = (getattr(cr, "creature_type", None) or "").strip().lower()
        if ctype in DETECT_EVIL_GOOD_TYPES:
            found.add(ctype.title())
    return sorted(found)


def install(catalog: dict, cls) -> None:
    """Register all 7 W4 Batch A divination/detection/identification spells."""
    catalog["detect_evil_and_good"] = cls(
        id="detect_evil_and_good",
        label="Detect Evil and Good",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="detect_evil_and_good",
        delivery="buff",
        description=(
            "Action. Sense the location of any Aberration, Celestial, Elemental, Fey, "
            "Fiend, or Undead within 30 ft and whether Hallow is active there; blocked "
            "by 1 ft of stone/dirt/wood, 1 in of metal, or a thin sheet of lead. "
            "Concentration, up to 10 minutes."
        ),
        requires_los=False,
    )
    catalog["detect_poison_and_disease"] = cls(
        id="detect_poison_and_disease",
        label="Detect Poison and Disease",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=True,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="detect_poison_and_disease",
        delivery="buff",
        description=(
            "Action (or 10-min Ritual in exploration). Sense the location and kind of "
            "poisons, poisonous or venomous creatures, and magical contagions within "
            "30 ft; blocked by stone, metal, or lead. Concentration, up to 10 minutes."
        ),
        requires_los=False,
    )
    catalog["identify"] = cls(
        id="identify",
        label="Identify",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="identify",
        delivery="buff",
        description=(
            "1 minute (or 11-min Ritual in exploration; requires 100+ gp pearl). "
            "Touch an object to learn its magic properties, Attunement, charges, and "
            "ongoing spells, or touch a creature to learn ongoing spells affecting it."
        ),
        requires_los=False,
    )
    catalog["comprehend_languages"] = cls(
        id="comprehend_languages",
        label="Comprehend Languages",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=ONE_HOUR_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="comprehend_languages",
        delivery="buff",
        description=(
            "Action (or 10-min Ritual in exploration). For 1 hour, understand the "
            "literal meaning of any spoken, signed, or touched written language "
            "(1 min/page; does not decode symbols or secret ciphers)."
        ),
        requires_los=False,
    )
    catalog["augury"] = cls(
        id="augury",
        label="Augury",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="augury",
        delivery="buff",
        description=(
            "1 minute (or 11-min Ritual in exploration; requires 25+ gp divinatory "
            "tokens). Receive a Weal, Woe, Weal and woe, or Indifference omen about a "
            "course of action within 30 minutes. Cumulative 25% no-answer chance per "
            "extra casting before a Long Rest."
        ),
        requires_los=False,
    )
    catalog["locate_object"] = cls(
        id="locate_object",
        label="Locate Object",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="locate_object",
        delivery="buff",
        description=(
            "Action (exploration). Sense the direction to a familiar object or nearest "
            "object of a chosen kind within 1,000 ft; blocked by any thickness of lead. "
            "Concentration, up to 10 minutes."
        ),
        requires_los=False,
    )
    catalog["locate_animals_or_plants"] = cls(
        id="locate_animals_or_plants",
        label="Locate Animals or Plants",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="none",
        multi_confirm=False,
        icon="locate_animals_or_plants",
        delivery="buff",
        description=(
            "Action (or 10-min Ritual in exploration). Name a kind of Beast, Plant "
            "creature, or nonmagical plant to learn the direction and distance to the "
            "closest one within 5 miles."
        ),
        requires_los=False,
    )
