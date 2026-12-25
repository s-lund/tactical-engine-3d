"""Equipment weapons, armor, and L1 class packages. rules/SRD_CC_v5.2.pdf.

Only items needed to derive AC and a primary attack from starting packages.
Common weapon mastery resolution lives in srd/mastery.py and game_decisions.py.

This work includes material from the System Reference Document 5.2
(“SRD 5.2”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from models import AttackKind, EquipmentPackageId

ArmorCategory = Literal["light", "medium", "heavy"]


@dataclass(frozen=True, slots=True)
class ArmorDef:
    id: str
    name: str
    category: ArmorCategory
    base_ac: int
    add_dex: bool
    dex_max: int | None = None


@dataclass(frozen=True, slots=True)
class WeaponDef:
    id: str
    name: str
    attack_kind: AttackKind
    damage_dice: int
    damage_die: int
    damage_type: str
    range_feet: int
    finesse: bool = False
    projectile_asset: str | None = None
    projectile_style: str | None = None
    light: bool = False
    two_handed: bool = False
    versatile: bool = False


LIGHT_WEAPON_NAMES = frozenset({"dagger", "sickle", "scimitar", "shortsword", "handaxe"})
TWO_HANDED_WEAPON_NAMES = frozenset({"greatsword", "longbow", "greataxe"})
VERSATILE_WEAPON_NAMES = frozenset({"quarterstaff", "spear", "longsword"})


def properties_for_attack_name(name: str, *, finesse: bool = False) -> list[str]:
    """Equipment → Weapons property tags used by Light extra / GWF / TWF."""
    props: list[str] = []
    if finesse:
        props.append("finesse")
    key = name.strip().lower()
    if key in LIGHT_WEAPON_NAMES:
        props.append("light")
    if key in TWO_HANDED_WEAPON_NAMES:
        props.append("two_handed")
    if key in VERSATILE_WEAPON_NAMES:
        props.append("versatile")
    return props


@dataclass(frozen=True, slots=True)
class ClassPackageDef:
    id: EquipmentPackageId
    armor: str | None
    shield: bool
    weapon: str
    gold_gp: int
    extras: tuple[str, ...] = ()


# Equipment → Armor, rules/SRD_CC_v5.2.pdf.
ARMOR: dict[str, ArmorDef] = {
    "leather": ArmorDef("leather", "Leather Armor", "light", 11, True),
    "studded_leather": ArmorDef(
        "studded_leather", "Studded Leather Armor", "light", 12, True
    ),
    "chain_shirt": ArmorDef(
        "chain_shirt", "Chain Shirt", "medium", 13, True, dex_max=2
    ),
    "chain_mail": ArmorDef("chain_mail", "Chain Mail", "heavy", 16, False),
}

# Equipment → Weapons, rules/SRD_CC_v5.2.pdf.
WEAPONS: dict[str, WeaponDef] = {
    'club': WeaponDef('club', 'Club', 'melee', 1, 4, 'bludgeoning', 5, light=True),
    'javelin': WeaponDef('javelin', 'Javelin', 'melee', 1, 6, 'piercing', 5),
    'shortbow': WeaponDef('shortbow', 'Shortbow', 'ranged_weapon', 1, 6, 'piercing', 80,
                          two_handed=True, projectile_asset='mage_bolt', projectile_style='missile'),
    'light_crossbow': WeaponDef('light_crossbow', 'Light Crossbow', 'ranged_weapon', 1, 8, 'piercing', 80,
                          two_handed=True, projectile_asset='mage_bolt', projectile_style='missile'),
    'greataxe': WeaponDef('greataxe', 'Greataxe', 'melee', 1, 12, 'slashing', 5, two_handed=True),
    'handaxe': WeaponDef('handaxe', 'Handaxe', 'melee', 1, 6, 'slashing', 5, light=True),
    "dagger": WeaponDef(
        "dagger", "Dagger", "melee", 1, 4, "piercing", 5, finesse=True, light=True
    ),
    "mace": WeaponDef("mace", "Mace", "melee", 1, 6, "bludgeoning", 5),
    "quarterstaff": WeaponDef(
        "quarterstaff", "Quarterstaff", "melee", 1, 6, "bludgeoning", 5, versatile=True
    ),
    "sickle": WeaponDef("sickle", "Sickle", "melee", 1, 4, "slashing", 5, light=True),
    "spear": WeaponDef("spear", "Spear", "melee", 1, 6, "piercing", 5, versatile=True),
    "flail": WeaponDef("flail", "Flail", "melee", 1, 8, "bludgeoning", 5),
    "greatsword": WeaponDef(
        "greatsword", "Greatsword", "melee", 2, 6, "slashing", 5, two_handed=True
    ),
    "longsword": WeaponDef(
        "longsword", "Longsword", "melee", 1, 8, "slashing", 5, versatile=True
    ),
    "scimitar": WeaponDef(
        "scimitar", "Scimitar", "melee", 1, 6, "slashing", 5, finesse=True, light=True
    ),
    "shortsword": WeaponDef(
        "shortsword", "Shortsword", "melee", 1, 6, "piercing", 5, finesse=True, light=True
    ),
    "longbow": WeaponDef(
        "longbow",
        "Longbow",
        "ranged_weapon",
        1,
        8,
        "piercing",
        150,
        projectile_asset="mage_bolt",
        projectile_style="missile",
        two_handed=True,
    ),
}

ITEM_NAMES: dict[str, str] = {
    **{item.id: item.name for item in ARMOR.values()},
    **{item.id: item.name for item in WEAPONS.values()},
    "shield": "Shield",
    "arrows": "Arrows",
    "quiver": "Quiver",
    "holy_symbol": "Holy Symbol",
    "robe": "Robe",
    "calligraphers_supplies": "Calligrapher's Supplies",
    "book_prayers": "Prayer Book",
    "book_history": "History Book",
    "parchment": "Parchment",
    "travelers_clothes": "Traveler's Clothes",
    "crowbar": "Crowbar",
    "pouch": "Pouch",
    "gaming_set": "Gaming Set",
    "healers_kit": "Healer's Kit",
    "shortbow": "Shortbow",
    "spellbook": "Spellbook",
    "arcane_focus": "Arcane Focus",
    "druidic_focus": "Druidic Focus",
    "thieves_tools": "Thieves' Tools",
    "herbalism_kit": "Herbalism Kit",
    "musical_instrument": "Musical Instrument",
    "dungeoneers_pack": "Dungeoneer's Pack",
    "priests_pack": "Priest's Pack",
    "scholars_pack": "Scholar's Pack",
    "explorers_pack": "Explorer's Pack",
    "burglars_pack": "Burglar's Pack",
    "entertainers_pack": "Entertainer's Pack",
    "javelin": "Javelin",
}

# Classes → Starting Equipment (package A is the sandbox analog).
CLASS_PACKAGES: dict[str, tuple[ClassPackageDef, ...]] = {
    'barbarian': (
        ClassPackageDef('A', None, False, 'greataxe', 15,
            ('handaxe', 'handaxe', 'handaxe', 'handaxe', 'explorers_pack')),
        ClassPackageDef('B', None, False, '', 75),
    ),
    "fighter": (
        ClassPackageDef("A", "chain_mail", False, "greatsword", 4, ("flail", "javelin", "dungeoneers_pack")),
        ClassPackageDef("B", "studded_leather", False, "longbow", 11, ("scimitar", "shortsword", "dungeoneers_pack")),
        ClassPackageDef("C", None, False, "greatsword", 155),
    ),
    "wizard": (
        ClassPackageDef("A", None, False, "dagger", 5, ("quarterstaff", "robe", "spellbook")),
        ClassPackageDef("B", None, False, "dagger", 55),
    ),
    "cleric": (
        ClassPackageDef("A", "chain_shirt", True, "mace", 7, ("holy_symbol", "priests_pack")),
        ClassPackageDef("B", None, False, "mace", 110),
    ),
    "rogue": (
        ClassPackageDef(
            "A", "leather", False, "shortsword", 8, ("dagger", "longbow", "thieves_tools", "burglars_pack")
        ),
        ClassPackageDef("B", None, False, "dagger", 100),
    ),
    "bard": (
        ClassPackageDef("A", "leather", False, "dagger", 19, ("musical_instrument",)),
        ClassPackageDef("B", None, False, "dagger", 90),
    ),
    "sorcerer": (
        ClassPackageDef("A", None, False, "spear", 28, ("dagger", "arcane_focus", "dungeoneers_pack")),
        ClassPackageDef("B", None, False, "spear", 50),
    ),
    "paladin": (
        ClassPackageDef("A", "chain_mail", True, "longsword", 9, ("javelin", "holy_symbol")),
        ClassPackageDef("B", None, False, "longsword", 150),
    ),
    "druid": (
        ClassPackageDef("A", "leather", True, "sickle", 9, ("quarterstaff", "herbalism_kit")),
        ClassPackageDef("B", None, False, "sickle", 50),
    ),
    "ranger": (
        ClassPackageDef(
            "A",
            "studded_leather",
            False,
            "longbow",
            7,
            ("scimitar", "shortsword", "druidic_focus"),
        ),
        ClassPackageDef("B", None, False, "longbow", 150),
    ),
}


def class_package(class_id: str, package: EquipmentPackageId) -> ClassPackageDef | None:
    for item in CLASS_PACKAGES.get(class_id, ()):
        if item.id == package:
            return item
    return None
