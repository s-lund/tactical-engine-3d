"""Sandbox class packages from SRD 5.2 Classes.

Canonical PDF: rules/SRD_CC_v5.2.pdf. Legal: repo-root NOTICE.
"""

from __future__ import annotations

from dataclasses import dataclass

# Character Creation → Generate Your Scores → Standard Array by Class.
# Order: Strength, Dexterity, Constitution, Intelligence, Wisdom, Charisma.
AbilityArray = tuple[int, int, int, int, int, int]


@dataclass(frozen=True, slots=True)
class ClassPackage:
    name: str
    hit_die: int
    standard_array: AbilityArray
    armor_training: str


FIGHTER = ClassPackage(
    name="Fighter",
    hit_die=10,
    standard_array=(15, 14, 13, 8, 10, 12),
    armor_training="all",
)

WIZARD = ClassPackage(
    name="Wizard",
    hit_die=6,
    standard_array=(8, 12, 13, 15, 14, 10),
    armor_training="none",
)

CLERIC = ClassPackage(
    name="Cleric",
    hit_die=8,
    standard_array=(14, 8, 13, 10, 15, 12),
    armor_training="medium",
)

# Classes → Rogue → Core Rogue Traits. Level 1 Expertise, Thieves' Cant,
# Weapon Mastery and Equipment Light extra attack are not wired. Sneak
# Attack is in srd/sneak.py (positional sandbox trigger). The sandbox
# still spends one Attack action. Cunning Action is level 2.
ROGUE = ClassPackage(
    name="Rogue",
    hit_die=8,
    standard_array=(12, 15, 13, 14, 10, 8),
    armor_training="light",
)

BARD = ClassPackage(
    name="Bard",
    hit_die=8,
    standard_array=(8, 14, 12, 13, 10, 15),
    armor_training="light",
)

SORCERER = ClassPackage(
    name="Sorcerer",
    hit_die=6,
    standard_array=(10, 13, 14, 8, 12, 15),
    armor_training="none",
)

PALADIN = ClassPackage(
    name="Paladin",
    hit_die=10,
    standard_array=(15, 10, 13, 8, 12, 14),
    armor_training="all",
)

DRUID = ClassPackage(
    name="Druid",
    hit_die=8,
    standard_array=(8, 12, 14, 13, 15, 10),
    armor_training="light",
)

RANGER = ClassPackage(
    name="Ranger",
    hit_die=10,
    standard_array=(12, 15, 13, 8, 14, 10),
    armor_training="medium",
)

# Character Creation → Standard Array by Class.
BARBARIAN = ClassPackage(
    name="Barbarian",
    hit_die=12,
    standard_array=(15, 13, 14, 10, 12, 8),
    armor_training="medium",
)

MONK = ClassPackage(
    name="Monk",
    hit_die=8,
    standard_array=(12, 15, 13, 10, 14, 8),
    armor_training="none",
)

WARLOCK = ClassPackage(
    name="Warlock",
    hit_die=8,
    standard_array=(8, 14, 13, 12, 10, 15),
    armor_training="light",
)

PACKAGES: dict[str, ClassPackage] = {
    "barbarian": BARBARIAN,
    "bard": BARD,
    "cleric": CLERIC,
    "druid": DRUID,
    "fighter": FIGHTER,
    "monk": MONK,
    "paladin": PALADIN,
    "ranger": RANGER,
    "rogue": ROGUE,
    "sorcerer": SORCERER,
    "warlock": WARLOCK,
    "wizard": WIZARD,
}

# Classes → Core Traits → Skill Proficiencies. Bard: any 3 skills.
ALL_SKILLS: tuple[str, ...] = (
    "acrobatics",
    "animal_handling",
    "arcana",
    "athletics",
    "deception",
    "history",
    "insight",
    "intimidation",
    "investigation",
    "medicine",
    "nature",
    "perception",
    "performance",
    "persuasion",
    "religion",
    "sleight_of_hand",
    "stealth",
    "survival",
)

CLASS_SKILLS: dict[str, tuple[int, tuple[str, ...]]] = {
    'barbarian': (2, ('animal_handling', 'athletics', 'intimidation', 'nature', 'perception', 'survival')),
    "fighter": (
        2,
        (
            "acrobatics",
            "animal_handling",
            "athletics",
            "history",
            "insight",
            "intimidation",
            "persuasion",
            "perception",
            "survival",
        ),
    ),
    "wizard": (
        2,
        (
            "arcana",
            "history",
            "insight",
            "investigation",
            "medicine",
            "nature",
            "religion",
        ),
    ),
    "cleric": (2, ("history", "insight", "medicine", "persuasion", "religion")),
    "rogue": (
        4,
        (
            "acrobatics",
            "athletics",
            "deception",
            "insight",
            "intimidation",
            "investigation",
            "perception",
            "persuasion",
            "sleight_of_hand",
            "stealth",
        ),
    ),
    "bard": (3, ALL_SKILLS),
    "sorcerer": (
        2,
        (
            "arcana",
            "deception",
            "insight",
            "intimidation",
            "persuasion",
            "religion",
        ),
    ),
    "paladin": (
        2,
        ("athletics", "insight", "intimidation", "medicine", "persuasion", "religion"),
    ),
    "druid": (
        2,
        (
            "animal_handling",
            "arcana",
            "insight",
            "medicine",
            "nature",
            "perception",
            "religion",
            "survival",
        ),
    ),
    "ranger": (
        3,
        (
            "animal_handling",
            "athletics",
            "insight",
            "investigation",
            "nature",
            "perception",
            "stealth",
            "survival",
        ),
    ),
    "monk": (
        2,
        (
            "acrobatics",
            "athletics",
            "history",
            "insight",
            "religion",
            "stealth",
        ),
    ),
    "warlock": (
        2,
        (
            "arcana",
            "deception",
            "history",
            "intimidation",
            "investigation",
            "nature",
            "religion",
        ),
    ),
}

KIND_TO_KIT: dict[str, str] = {
    "barbarian": "barbarian",
    "elf_mage": "wizard",
    "mage": "wizard",
    "fighter": "fighter",
    "human_male_fighter_two_handed_sword": "fighter",
    "dwarf_paladin": "paladin",
    "cleric": "cleric",
    "human_female_cleric": "cleric",
    "monk": "monk",
    "bard": "bard",
    "sorcerer": "sorcerer",
    "woodland_druid": "druid",
    "elf_rogue": "rogue",
    "ranger": "ranger",
}


def kit_of_kind(kind: str, class_kit: str = "") -> str:
    if class_kit.strip():
        return class_kit.strip()
    return KIND_TO_KIT.get(kind, "")


# Classes → Core [Class] Traits → Saving Throw Proficiencies,
# rules/SRD_CC_v5.2.pdf. Single-class characters; no multiclass inference.
CLASS_SAVE_PROFICIENCIES = {
    'barbarian': ('STR', 'CON'), 'fighter': ('STR', 'CON'),
    'bard': ('DEX', 'CHA'), 'cleric': ('WIS', 'CHA'),
    'druid': ('INT', 'WIS'), 'wizard': ('INT', 'WIS'),
    'monk': ('STR', 'DEX'), 'warlock': ('WIS', 'CHA'),
    'paladin': ('WIS', 'CHA'), 'ranger': ('STR', 'DEX'),
    'rogue': ('DEX', 'INT'), 'sorcerer': ('CON', 'CHA'),
}
