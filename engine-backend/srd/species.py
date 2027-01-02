"""Character Origins → Character Species. rules/SRD_CC_v5.2.pdf.

Sandbox sheets still use ELF_WOOD. The catalog covers every species in
Character Origins. Combat only consumes Speed, size, Darkvision range, and
Dwarven Toughness HP. Other traits are stored, not resolved.

This work includes material from the System Reference Document 5.2.1
(“SRD 5.2.1”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

from dataclasses import dataclass

from models import CreatureSize


@dataclass(frozen=True, slots=True)
class SpeciesTraits:
    name: str
    lineage: str | None
    speed_feet: int
    size: CreatureSize
    darkvision_feet: int


# Character Origins → Character Species → Elf. Wood Elf lineage: Speed 35.
# Darkvision 60, Fey Ancestry, Keen Senses (Insight/Perception/Survival), Trance, Druidcraft.
# Keen Senses is stored as Perception on the sandbox Wood Elf Rogue.
ELF_WOOD = SpeciesTraits(
    name="Elf",
    lineage="Wood Elf",
    speed_feet=35,
    size="medium",
    darkvision_feet=60,
)


@dataclass(frozen=True, slots=True)
class LineageOption:
    id: str
    name: str
    speed_feet: int | None = None
    darkvision_feet: int | None = None


@dataclass(frozen=True, slots=True)
class SpeciesDef:
    id: str
    name: str
    speed_feet: int
    sizes: tuple[CreatureSize, ...]
    darkvision_feet: int
    toughness_hp: int = 0
    lineages: tuple[LineageOption, ...] = ()
    ancestry_label: str = ""
    ancestries: tuple[tuple[str, str], ...] = ()


# Character Origins → Character Species, rules/SRD_CC_v5.2.pdf.
SPECIES: dict[str, SpeciesDef] = {
    "dragonborn": SpeciesDef(
        id="dragonborn",
        name="Dragonborn",
        speed_feet=30,
        sizes=("medium",),
        darkvision_feet=60,
        ancestry_label="Draconic Ancestry",
        ancestries=(
            ("black", "Black"),
            ("blue", "Blue"),
            ("brass", "Brass"),
            ("bronze", "Bronze"),
            ("copper", "Copper"),
            ("gold", "Gold"),
            ("green", "Green"),
            ("red", "Red"),
            ("silver", "Silver"),
            ("white", "White"),
        ),
    ),
    "dwarf": SpeciesDef(
        id="dwarf",
        name="Dwarf",
        speed_feet=30,
        sizes=("medium",),
        darkvision_feet=120,
        toughness_hp=1,
    ),
    "elf": SpeciesDef(
        id="elf",
        name="Elf",
        speed_feet=30,
        sizes=("medium",),
        darkvision_feet=60,
        lineages=(
            LineageOption(id="drow", name="Drow", darkvision_feet=120),
            LineageOption(id="high_elf", name="High Elf"),
            LineageOption(id="wood_elf", name="Wood Elf", speed_feet=35),
        ),
    ),
    "gnome": SpeciesDef(
        id="gnome",
        name="Gnome",
        speed_feet=30,
        sizes=("small",),
        darkvision_feet=60,
        lineages=(
            LineageOption(id="forest_gnome", name="Forest Gnome"),
            LineageOption(id="rock_gnome", name="Rock Gnome"),
        ),
    ),
    "goliath": SpeciesDef(
        id="goliath",
        name="Goliath",
        speed_feet=35,
        sizes=("medium",),
        darkvision_feet=0,
        ancestry_label="Giant Ancestry",
        ancestries=(
            ("cloud", "Cloud's Jaunt"),
            ("fire", "Fire's Burn"),
            ("frost", "Frost's Chill"),
            ("hill", "Hill's Tumble"),
            ("stone", "Stone's Endurance"),
            ("storm", "Storm's Thunder"),
        ),
    ),
    "halfling": SpeciesDef(
        id="halfling",
        name="Halfling",
        speed_feet=30,
        sizes=("small",),
        darkvision_feet=0,
    ),
    "human": SpeciesDef(
        id="human",
        name="Human",
        speed_feet=30,
        sizes=("medium", "small"),
        darkvision_feet=0,
    ),
    "orc": SpeciesDef(
        id="orc",
        name="Orc",
        speed_feet=30,
        sizes=("medium",),
        darkvision_feet=120,
    ),
    "tiefling": SpeciesDef(
        id="tiefling",
        name="Tiefling",
        speed_feet=30,
        sizes=("medium", "small"),
        darkvision_feet=60,
        ancestry_label="Fiendish Legacy",
        ancestries=(
            ("abyssal", "Abyssal"),
            ("chthonic", "Chthonic"),
            ("infernal", "Infernal"),
        ),
    ),
}


def species_speed(species_id: str, lineage: str | None) -> int:
    spec = SPECIES[species_id]
    if lineage:
        for item in spec.lineages:
            if item.id == lineage and item.speed_feet is not None:
                return item.speed_feet
    return spec.speed_feet


def species_darkvision(species_id: str, lineage: str | None) -> int:
    spec = SPECIES[species_id]
    if lineage:
        for item in spec.lineages:
            if item.id == lineage and item.darkvision_feet is not None:
                return item.darkvision_feet
    return spec.darkvision_feet
