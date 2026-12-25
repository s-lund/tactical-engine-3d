"""Sandbox creature sheets derived from SRD 5.2.

Canonical PDF: rules/SRD_CC_v5.2.pdf. Legal: repo-root NOTICE.

Heroes are level 1 classed PCs using the Standard Array by Class table, then
the matching background +2/+1 (Soldier / Sage / Acolyte / Criminal). Species
is Human for fighter and wizard, Dwarf for the cleric, Wood Elf for the
rogue (matches the elf_rogue sprite). Combat cantrips: Fire Bolt (wizard),
Starry Wisp (goblin shaman). The SRD has no Shaman class; the shaman is a
5E-compatible Goblin Warrior body with Wisdom 14 and a Druid cantrip.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

from models import Unit, UnitKind
from srd.classes import (
    BARD,
    DRUID,
    PALADIN,
    RANGER,
    ROGUE,
    SORCERER,
    kit_of_kind,
)
from srd.kits import apply_loadout_choices
from srd.equipment import properties_for_attack_name
from srd.species import ELF_WOOD

AttackKind = Literal["melee", "ranged_spell", "ranged_weapon"]
CreatureSize = Literal["tiny", "small", "medium", "large", "huge", "gargantuan"]

# Playing on a Grid: Speed ÷ 5 = squares. Ortho and diagonal enter cost 1.
FEET_PER_SQUARE = 5


@dataclass(frozen=True, slots=True)
class AttackProfile:
    name: str
    attack_kind: AttackKind
    attack_bonus: int
    damage_dice: int
    damage_die: int
    damage_modifier: int
    damage_type: str
    range_feet: int
    projectile_asset: str | None = None
    projectile_style: str | None = None
    finesse: bool = False


@dataclass(frozen=True, slots=True)
class CreatureSheet:
    strength: int
    dexterity: int
    constitution: int
    intelligence: int
    wisdom: int
    charisma: int
    proficiency_bonus: int
    armor_class: int
    hp_max: int
    speed_feet: int
    size: CreatureSize
    attack: AttackProfile | None
    skills: tuple[str, ...] = ()
    expertise_skills: tuple[str, ...] = ()
    tools: tuple[str, ...] = ()
    origin_feat: str = ""


def _melee(
    name: str,
    bonus: int,
    n: int,
    die: int,
    modifier: int,
    damage_type: str,
    *,
    finesse: bool = False,
) -> AttackProfile:
    return AttackProfile(
        name=name,
        attack_kind="melee",
        attack_bonus=bonus,
        damage_dice=n,
        damage_die=die,
        damage_modifier=modifier,
        damage_type=damage_type,
        range_feet=5,
        finesse=finesse,
    )


def _spell(
    name: str,
    bonus: int,
    n: int,
    die: int,
    damage_type: str,
    range_feet: int,
    asset: str,
) -> AttackProfile:
    return AttackProfile(
        name=name,
        attack_kind="ranged_spell",
        attack_bonus=bonus,
        damage_dice=n,
        damage_die=die,
        damage_modifier=0,
        damage_type=damage_type,
        range_feet=range_feet,
        projectile_asset=asset,
        projectile_style="orb",
    )


def _ranged_weapon(
    name: str,
    bonus: int,
    n: int,
    die: int,
    modifier: int,
    damage_type: str,
    range_feet: int,
) -> AttackProfile:
    return AttackProfile(
        name=name,
        attack_kind="ranged_weapon",
        attack_bonus=bonus,
        damage_dice=n,
        damage_die=die,
        damage_modifier=modifier,
        damage_type=damage_type,
        range_feet=range_feet,
        projectile_asset="mage_bolt",
        projectile_style="missile",
    )


# Fighter 1 / Human / Soldier. Array 15/14/13/8/10/12 → STR+2 CON+1.
# Chain Mail 16. Defense (+1 AC) is applied from `fighting_style` in kits.py
# so a later creator can pick Archery without a second combat fork.
# Greatsword 2d6+STR. HP 10+CON. Classes → Fighter; Equipment → starting A.
_FIGHTER = CreatureSheet(
    strength=17,
    dexterity=14,
    constitution=14,
    intelligence=8,
    wisdom=10,
    charisma=12,
    proficiency_bonus=2,
    armor_class=16,
    hp_max=12,
    speed_feet=30,
    size="medium",
    attack=_melee("Greatsword", 5, 2, 6, 3, "slashing"),
    skills=("athletics", "intimidation", "acrobatics", "animal_handling", "perception"),
    tools=("gaming_set",),
    origin_feat="savage_attacker",
)

# Wizard 1 / Human / Sage. Array 8/12/13/15/14/10 → INT+2 CON+1.
# Unarmored 10+DEX. Fire Bolt 1d10, +INT+PB, range 120 ft.
# HP 6+CON. Fire Bolt is on the Wizard cantrip list (Ray of Frost is the
# listed recommendation). Projectile art is fire_bolt; Starry Wisp has its own pale stellar mote.
_WIZARD = CreatureSheet(
    strength=8,
    dexterity=12,
    constitution=14,
    intelligence=17,
    wisdom=14,
    charisma=10,
    proficiency_bonus=2,
    armor_class=11,
    hp_max=8,
    speed_feet=30,
    size="medium",
    attack=_spell("Fire Bolt", 5, 1, 10, "fire", 120, "fire_bolt"),
    skills=("arcana", "history", "insight", "investigation", "perception"),
    origin_feat="magic_initiate_wizard",
)

# Cleric 1 / Dwarf / Acolyte. Array 14/8/13/10/15/12 → WIS+2 CHA+1.
# Chain Shirt 13+DEX(max 2) with DEX 8 (−1) = 12, Shield +2 = 14.
# Mace 1d6+STR. HP 8+CON + Dwarven Toughness +1.
# Divine Order: Protector (Classes → Cleric → Level 1: Divine Order).
# Martial + Heavy training unlocked; sandbox gear stays Chain Shirt + Shield + Mace.
_CLERIC = CreatureSheet(
    strength=14,
    dexterity=8,
    constitution=13,
    intelligence=10,
    wisdom=17,
    charisma=13,
    proficiency_bonus=2,
    armor_class=14,
    hp_max=10,
    speed_feet=30,
    size="medium",
    attack=_melee("Mace", 4, 1, 6, 2, "bludgeoning"),
    skills=("insight", "religion", "history", "medicine"),
    origin_feat="magic_initiate_cleric",
)

# Rogue 1 / Wood Elf / Criminal. Array 12/15/13/14/10/8 → DEX+2 CON+1.
# Leather 11+DEX. Dagger 1d4+DEX Finesse. HP 8+CON. Speed 35 (Wood Elf).
# Classes → Rogue; Character Origins → Elf; Equipment → Leather Armor, Dagger.
# Dual daggers are a visual/loadout stand-in. Light extra attack / Nick /
# Two-Weapon Fighting feat are not wired. Sneak Attack is wired with a
# sandbox positional trigger (flank or behind); see srd/sneak.py.
_ELF_ROGUE = CreatureSheet(
    strength=ROGUE.standard_array[0],
    dexterity=ROGUE.standard_array[1] + 2,
    constitution=ROGUE.standard_array[2] + 1,
    intelligence=ROGUE.standard_array[3],
    wisdom=ROGUE.standard_array[4],
    charisma=ROGUE.standard_array[5],
    proficiency_bonus=2,
    armor_class=14,
    hp_max=ROGUE.hit_die + 2,
    speed_feet=ELF_WOOD.speed_feet,
    size=ELF_WOOD.size,
    attack=_melee("Dagger", 5, 1, 4, 3, "piercing", finesse=True),
    skills=(
        "sleight_of_hand",
        "stealth",
        "acrobatics",
        "athletics",
        "deception",
        "insight",
        "perception",
    ),
    expertise_skills=("stealth", "sleight_of_hand"),
    tools=("thieves_tools",),
    origin_feat="alert",
)

# Bard 1 demo. Array 8/14/12/13/10/15 → CHA+2 CON+1.
# Leather 11+DEX. Dagger 1d4+DEX. HP 8+CON.
# Classes → Bard; Equipment → starting A. Subclass is level 3.
_BARD = CreatureSheet(
    strength=BARD.standard_array[0],
    dexterity=BARD.standard_array[1],
    constitution=BARD.standard_array[2] + 1,
    intelligence=BARD.standard_array[3],
    wisdom=BARD.standard_array[4],
    charisma=BARD.standard_array[5] + 2,
    proficiency_bonus=2,
    armor_class=13,
    hp_max=BARD.hit_die + 1,
    speed_feet=30,
    size="medium",
    attack=_melee("Dagger", 4, 1, 4, 2, "piercing", finesse=True),
)

# Sorcerer 1 demo. Array 10/13/14/8/12/15 → CHA+2 CON+1.
# Unarmored 10+DEX. Spear backup. HP 6+CON.
# Subclass is level 3. Classes → Sorcerer.
_SORCERER = CreatureSheet(
    strength=SORCERER.standard_array[0],
    dexterity=SORCERER.standard_array[1],
    constitution=SORCERER.standard_array[2] + 1,
    intelligence=SORCERER.standard_array[3],
    wisdom=SORCERER.standard_array[4],
    charisma=SORCERER.standard_array[5] + 2,
    proficiency_bonus=2,
    armor_class=11,
    hp_max=SORCERER.hit_die + 2,
    speed_feet=30,
    size="medium",
    attack=_melee("Spear", 2, 1, 6, 0, "piercing"),
)

# Paladin 1 demo. Array 15/10/13/8/12/14 → STR+2 CHA+1.
# Chain Mail 16 + Shield +2. Longsword 1d8+STR. HP 10+CON.
# Fighting Style is level 2. Classes → Paladin.
_PALADIN = CreatureSheet(
    strength=PALADIN.standard_array[0] + 2,
    dexterity=PALADIN.standard_array[1],
    constitution=PALADIN.standard_array[2],
    intelligence=PALADIN.standard_array[3],
    wisdom=PALADIN.standard_array[4],
    charisma=PALADIN.standard_array[5] + 1,
    proficiency_bonus=2,
    armor_class=18,
    hp_max=PALADIN.hit_die + 1,
    speed_feet=30,
    size="medium",
    attack=_melee("Longsword", 5, 1, 8, 3, "slashing"),
)

# Druid 1 demo, Primal Order: Warden (sandbox analog of Cleric Protector).
# Array 8/12/14/13/15/10 → WIS+2 CON+1.
# Leather 11+DEX + Shield +2. Sickle 1d4+STR. HP 8+CON.
# Wild Shape is level 2. Classes → Druid → Level 1: Primal Order.
_DRUID = CreatureSheet(
    strength=DRUID.standard_array[0],
    dexterity=DRUID.standard_array[1],
    constitution=DRUID.standard_array[2] + 1,
    intelligence=DRUID.standard_array[3],
    wisdom=DRUID.standard_array[4] + 2,
    charisma=DRUID.standard_array[5],
    proficiency_bonus=2,
    armor_class=14,
    hp_max=DRUID.hit_die + 2,
    speed_feet=30,
    size="medium",
    attack=_melee("Sickle", 1, 1, 4, -1, "slashing"),
)

# Ranger 1 demo. Array 12/15/13/8/14/10 → DEX+2 WIS+1.
# Studded Leather 12+DEX. Longbow 1d8+DEX, 150 ft. HP 10+CON.
# Fighting Style is level 2. Classes → Ranger.
_RANGER = CreatureSheet(
    strength=RANGER.standard_array[0],
    dexterity=RANGER.standard_array[1] + 2,
    constitution=RANGER.standard_array[2],
    intelligence=RANGER.standard_array[3],
    wisdom=RANGER.standard_array[4] + 1,
    charisma=RANGER.standard_array[5],
    proficiency_bonus=2,
    armor_class=15,
    hp_max=RANGER.hit_die + 1,
    speed_feet=30,
    size="medium",
    attack=_ranged_weapon("Longbow", 5, 1, 8, 3, "piercing", 150),
)

# Goblin Warrior, Monsters p.287. Melee is Scimitar +4 / 1d6+2; spear and
# club loadouts keep that math (Finesse DEX) and change damage type to
# match the sprite.
_GOBLIN_WARRIOR = CreatureSheet(
    strength=8,
    dexterity=15,
    constitution=10,
    intelligence=10,
    wisdom=8,
    charisma=8,
    proficiency_bonus=2,
    armor_class=15,
    hp_max=10,
    speed_feet=30,
    size="small",
    attack=_melee("Scimitar", 4, 1, 6, 2, "slashing"),
)

_GOBLIN_SPEAR = replace(
    _GOBLIN_WARRIOR, attack=_melee("Spear", 4, 1, 6, 2, "piercing")
)

_GOBLIN_CLUB = replace(
    _GOBLIN_WARRIOR, attack=_melee("Club", 4, 1, 6, 2, "bludgeoning")
)

# 5E-compatible shaman: Goblin Warrior HP/DEX/gear-less leather AC, WIS 14
# for a Druid cantrip. Starry Wisp (Druid, Action, 60 ft, 1d8 Radiant).
# No Shaman class exists in SRD 5.2.
_GOBLIN_SHAMAN = CreatureSheet(
    strength=8,
    dexterity=15,
    constitution=10,
    intelligence=10,
    wisdom=14,
    charisma=8,
    proficiency_bonus=2,
    armor_class=13,
    hp_max=10,
    speed_feet=30,
    size="small",
    attack=_spell("Starry Wisp", 4, 1, 8, "radiant", 60, "starry_wisp"),
)

# Bandit, Monsters (SRD 5.2 Bandits). Medium Humanoid. AC 12, HP 11 (2d8+2),
# Speed 30, STR 11 DEX 12 CON 12 INT 10 WIS 10 CHA 10, PB +2.
# Gear in the PDF is Leather, Light Crossbow, Scimitar (+3 / 1d6+1 slashing).
# Shortsword loadout keeps Bandit body math and swaps the melee to Shortsword
# (Equipment weapons: 1d6 Piercing, Finesse, Light) → +3 / 1d6+1 piercing.
_BANDIT = CreatureSheet(
    strength=11,
    dexterity=12,
    constitution=12,
    intelligence=10,
    wisdom=10,
    charisma=10,
    proficiency_bonus=2,
    armor_class=12,
    hp_max=11,
    speed_feet=30,
    size="medium",
    attack=_melee("Shortsword", 3, 1, 6, 1, "piercing", finesse=True),
)

# Skeleton, Monsters (Skeletons), rules/SRD_CC_v5.2.pdf ~p.322. Shortsword +5 / 1d6+3.
_SKELETON = CreatureSheet(
    strength=10,
    dexterity=16,
    constitution=15,
    intelligence=6,
    wisdom=8,
    charisma=5,
    proficiency_bonus=2,
    armor_class=14,
    hp_max=13,
    speed_feet=30,
    size="medium",
    attack=_melee("Shortsword", 5, 1, 6, 3, "piercing"),
)

# Zombie, Monsters (Zombies), rules/SRD_CC_v5.2.pdf ~p.340. Slam +3 / 1d8+1. Speed 20.
_ZOMBIE = CreatureSheet(
    strength=13,
    dexterity=6,
    constitution=16,
    intelligence=3,
    wisdom=6,
    charisma=5,
    proficiency_bonus=2,
    armor_class=8,
    hp_max=15,
    speed_feet=20,
    size="medium",
    attack=_melee("Slam", 3, 1, 8, 1, "bludgeoning"),
)

# Ghoul, Monsters, rules/SRD_CC_v5.2.pdf ~p.285. Claw +4 / 1d4+2 (paralysis is PDF; arena uses claw).
_GHOUL = CreatureSheet(
    strength=13,
    dexterity=15,
    constitution=10,
    intelligence=7,
    wisdom=10,
    charisma=6,
    proficiency_bonus=2,
    armor_class=12,
    hp_max=22,
    speed_feet=30,
    size="medium",
    attack=_melee("Claw", 4, 1, 4, 2, "slashing"),
)

# Specter, Monsters, rules/SRD_CC_v5.2.pdf ~p.324. Life Drain +4 / 2d6 necrotic. Fly 50 hover.
_SPECTER = CreatureSheet(
    strength=1,
    dexterity=14,
    constitution=11,
    intelligence=10,
    wisdom=10,
    charisma=11,
    proficiency_bonus=2,
    armor_class=12,
    hp_max=22,
    speed_feet=50,
    size="medium",
    attack=_melee("Life Drain", 4, 2, 6, 0, "necrotic"),
)

# Swarm of Rats, Monsters, rules/SRD_CC_v5.2.pdf ~p.359. Bites +2 / 2d4. Medium swarm.
_RAT_SWARM = CreatureSheet(
    strength=9,
    dexterity=11,
    constitution=9,
    intelligence=2,
    wisdom=10,
    charisma=3,
    proficiency_bonus=2,
    armor_class=10,
    hp_max=14,
    speed_feet=30,
    size="medium",
    attack=_melee("Bites", 2, 2, 4, 0, "piercing"),
)

# Cultist, Monsters (Cultists), rules/SRD_CC_v5.2.pdf ~p.275. Ritual Sickle +3 / 1d4+1 plus 1 necrotic — sandbox uses the sickle dice.
_CULTIST = CreatureSheet(
    strength=11,
    dexterity=12,
    constitution=10,
    intelligence=10,
    wisdom=11,
    charisma=10,
    proficiency_bonus=2,
    armor_class=12,
    hp_max=9,
    speed_feet=30,
    size="medium",
    attack=_melee("Ritual Sickle", 3, 1, 4, 1, "slashing"),
)

# Cultist Fanatic, Monsters (Cultists), rules/SRD_CC_v5.2.pdf ~p.275. Pact Blade +4 / 1d8+2.
_CULTIST_FANATIC = CreatureSheet(
    strength=11,
    dexterity=14,
    constitution=12,
    intelligence=10,
    wisdom=14,
    charisma=13,
    proficiency_bonus=2,
    armor_class=13,
    hp_max=44,
    speed_feet=30,
    size="medium",
    attack=_melee("Pact Blade", 4, 1, 8, 2, "slashing"),
)

# Mill scavenger dogs (fixture stats: AC 12, HP 7, +3 / 1d6). Variants share the sheet.
_SCAVENGER_DOG = CreatureSheet(
    strength=12,
    dexterity=15,
    constitution=12,
    intelligence=3,
    wisdom=12,
    charisma=6,
    proficiency_bonus=2,
    armor_class=12,
    hp_max=7,
    speed_feet=40,
    size="small",
    attack=_melee("Bite", 3, 1, 6, 1, "piercing"),
)

# Mill boss Kessel Vane (fixture stats: AC 14, HP 38, +5 / 1d10). Not a classed PC.
_KESSEL = CreatureSheet(
    strength=16,
    dexterity=12,
    constitution=14,
    intelligence=10,
    wisdom=10,
    charisma=8,
    proficiency_bonus=2,
    armor_class=14,
    hp_max=38,
    speed_feet=30,
    size="medium",
    attack=_melee("Boarding Axe", 5, 1, 10, 3, "slashing"),
)

_VILLAGER = CreatureSheet(
    strength=10,
    dexterity=10,
    constitution=10,
    intelligence=10,
    wisdom=10,
    charisma=10,
    proficiency_bonus=2,
    armor_class=10,
    hp_max=8,
    speed_feet=30,
    size="medium",
    attack=None,
)

_SCENERY = CreatureSheet(
    strength=10,
    dexterity=10,
    constitution=10,
    intelligence=1,
    wisdom=10,
    charisma=1,
    proficiency_bonus=0,
    armor_class=10,
    hp_max=1,
    speed_feet=0,
    size="medium",
    attack=None,
)


SHEETS: dict[UnitKind, CreatureSheet] = {
    "fighter": _FIGHTER,
    "mage": _WIZARD,
    "cleric": _CLERIC,
    "elf_rogue": _ELF_ROGUE,
    "skeleton": _SKELETON,
    "zombie": _ZOMBIE,
    "ghoul": _GHOUL,
    "specter": _SPECTER,
    "rat_swarm": _RAT_SWARM,
    "cultist": _CULTIST,
    "cultist_fanatic": _CULTIST_FANATIC,
    "goblin_shaman": _GOBLIN_SHAMAN,
    "goblin_spear": _GOBLIN_SPEAR,
    "goblin_club_shield": _GOBLIN_CLUB,
    "bandit_short_sword": _BANDIT,
    "river_bandit": _BANDIT,
    "kessel": _KESSEL,
    "scavenger_dog": _SCAVENGER_DOG,
    "scavenger_dog_lean": _SCAVENGER_DOG,
    "scavenger_dog_brindle": _SCAVENGER_DOG,
    "burial_skeleton": _SKELETON,
    "wren": _VILLAGER,
    "miller_corpse": _SCENERY,
    "npc_tam": _VILLAGER,
    "npc_sela": _VILLAGER,
    "npc_ned": _VILLAGER,
    "npc_hessian": _VILLAGER,
    "hanging_lantern": _SCENERY,
    "grain_sacks": _SCENERY,
    "round_shrub": _SCENERY,
    "thorny_hedge": _SCENERY,
    "dead_scrub": _SCENERY,
    "mossy_cobble": _SCENERY,
    "cracked_menhir": _SCENERY,
    "huge_boulder": _SCENERY,
    "oak_tree": _SCENERY,
    "birch_tree": _SCENERY,
    "pine_tree": _SCENERY,
}

KIT_SHEETS: dict[str, CreatureSheet] = {
    # Classes → Barbarian; Standard Array + Soldier background, SRD_CC_v5.2.pdf.
    'barbarian': CreatureSheet(17, 13, 15, 10, 12, 8, 2, 13, 14, 30, 'medium',
        _melee('Greataxe', 5, 1, 12, 3, 'slashing'), skills=('athletics', 'intimidation')),
    "fighter": _FIGHTER,
    "wizard": _WIZARD,
    "cleric": _CLERIC,
    "rogue": _ELF_ROGUE,
    "bard": _BARD,
    "sorcerer": _SORCERER,
    "paladin": _PALADIN,
    "druid": _DRUID,
    "ranger": _RANGER,
}


def sheet_for(unit: Unit) -> CreatureSheet:
    kit = kit_of_kind(unit.kind, unit.class_kit)
    if kit in KIT_SHEETS:
        return KIT_SHEETS[kit]
    return SHEETS[unit.kind]


def squares_from_speed(speed_feet: int) -> float:
    if speed_feet <= 0:
        return 0.0
    return float(speed_feet // FEET_PER_SQUARE)


def range_squares(range_feet: int) -> int:
    return max(1, range_feet // FEET_PER_SQUARE)


def apply_sheet(unit: Unit) -> Unit:
    kit = kit_of_kind(unit.kind, unit.class_kit)
    unit.class_kit = kit
    sheet = sheet_for(unit)
    unit.strength = sheet.strength
    unit.dexterity = sheet.dexterity
    unit.constitution = sheet.constitution
    unit.intelligence = sheet.intelligence
    unit.wisdom = sheet.wisdom
    unit.charisma = sheet.charisma
    unit.proficiency_bonus = sheet.proficiency_bonus
    unit.armor_class = sheet.armor_class
    unit.hp_max = sheet.hp_max
    unit.hp = sheet.hp_max
    unit.speed_feet = sheet.speed_feet
    unit.size = sheet.size
    squares = squares_from_speed(sheet.speed_feet)
    unit.movement_max = squares
    unit.movement_remaining = squares
    unit.action_available = sheet.attack is not None
    unit.bonus_available = sheet.attack is not None
    unit.reaction_available = sheet.attack is not None
    if sheet.attack is None:
        unit.attack_name = ""
        unit.attack_kind = "melee"
        unit.attack_bonus = 0
        unit.damage_dice = 0
        unit.damage_die = 0
        unit.damage_modifier = 0
        unit.damage_type = ""
        unit.range_feet = 0
        unit.projectile_asset = None
        unit.projectile_style = None
        unit.weapon_properties = []
        unit.class_level = 1
        # Keep legacy fields at zero so leftover HUD math cannot fire.
        unit.melee_attack = 0
        unit.melee_defense = 0
        unit.melee_damage = 0
        unit.skills = list(sheet.skills)
        unit.expertise_skills = list(sheet.expertise_skills)
        unit.tools = list(sheet.tools)
        unit.origin_feat = sheet.origin_feat
        _apply_kit_features(unit)
        unit.creature_type = creature_type_for(unit)
        return unit
    attack = sheet.attack
    unit.attack_name = attack.name
    unit.attack_kind = attack.attack_kind
    unit.attack_bonus = attack.attack_bonus
    unit.damage_dice = attack.damage_dice
    unit.damage_die = attack.damage_die
    unit.damage_modifier = attack.damage_modifier
    unit.damage_type = attack.damage_type
    unit.range_feet = attack.range_feet
    unit.projectile_asset = attack.projectile_asset
    unit.projectile_style = attack.projectile_style
    unit.weapon_properties = properties_for_attack_name(
        attack.name, finesse=attack.finesse
    )
    unit.class_level = 1
    unit.melee_attack = attack.attack_bonus
    unit.melee_defense = sheet.armor_class
    unit.melee_damage = attack.damage_modifier
    unit.skills = list(sheet.skills)
    unit.expertise_skills = list(sheet.expertise_skills)
    unit.tools = list(sheet.tools)
    unit.origin_feat = sheet.origin_feat
    _apply_kit_features(unit)
    unit.creature_type = creature_type_for(unit)
    # Monster stat blocks: Skeleton / Zombie, rules/SRD_CC_v5.2.pdf.
    if unit.kind in {"skeleton", "burial_skeleton", "zombie"}:
        unit.condition_immunities = ["exhaustion", "poisoned"]
        unit.damage_immunities = ["poison"]
        unit.sleeps = False
    if unit.kind == "elf_rogue":
        unit.sleeps = False
        unit.save_advantages = ["charmed"]
    return unit


def _apply_kit_features(unit: Unit) -> None:
    """L1 Features tables in rules/SRD_CC_v5.2.pdf.

    Full casters and Paladin/Ranger have 2 first-level slots at level 1.
    Choice fields (orders, fighting style, granted bar) come from `srd/kits.py`.
    Sandbox defaults: Cleric Protector, Druid Warden, Fighter Defense.
    """
    kit = unit.class_kit
    unit.feature_uses = {}
    unit.timed_conditions = {}
    unit.temp_hp = 0
    unit.last_weapon_hit_id = ""
    unit.spellcasting_ability = ""
    unit.spell_slots_1_max = 0
    unit.spell_slots_1 = 0
    unit.spell_slots_2_max = 0
    unit.spell_slots_2 = 0
    if kit == 'barbarian':
        unit.feature_uses['rage'] = 2
        unit.armor_category = 'none'
    if kit == "cleric":
        unit.spellcasting_ability = "wisdom"
        unit.spell_slots_1_max = 2
        unit.spell_slots_1 = 2
    elif kit == "wizard":
        unit.spellcasting_ability = "intelligence"
        unit.spell_slots_1_max = 2
        unit.spell_slots_1 = 2
    elif kit == "fighter":
        unit.feature_uses["second_wind"] = 2
    elif kit == "bard":
        unit.spellcasting_ability = "charisma"
        unit.spell_slots_1_max = 2
        unit.spell_slots_1 = 2
        unit.feature_uses["bardic"] = max(1, (unit.charisma - 10) // 2)
    elif kit == "sorcerer":
        unit.spellcasting_ability = "charisma"
        unit.spell_slots_1_max = 2
        unit.spell_slots_1 = 2
        unit.feature_uses["innate_sorcery"] = 2
    elif kit == "paladin":
        unit.spellcasting_ability = "charisma"
        unit.spell_slots_1_max = 2
        unit.spell_slots_1 = 2
        unit.feature_uses["lay_on_hands"] = 5 * max(1, unit.class_level)
    elif kit == "druid":
        unit.spellcasting_ability = "wisdom"
        unit.spell_slots_1_max = 2
        unit.spell_slots_1 = 2
    elif kit == "ranger":
        unit.spellcasting_ability = "wisdom"
        unit.spell_slots_1_max = 2
        unit.spell_slots_1 = 2
        unit.feature_uses["hunters_mark_free"] = 2
    apply_loadout_choices(unit)


UNDEAD_KINDS = frozenset(
    {"skeleton", "burial_skeleton", "zombie", "ghoul", "specter"}
)
BEAST_KINDS = frozenset(
    {
        "scavenger_dog",
        "scavenger_dog_lean",
        "scavenger_dog_brindle",
        "wild_shape_wolf",
        "rat_swarm",
    }
)
OBJECT_KINDS = frozenset(
    {
        "round_shrub",
        "thorny_hedge",
        "dead_scrub",
        "mossy_cobble",
        "cracked_menhir",
        "huge_boulder",
        "oak_tree",
        "birch_tree",
        "pine_tree",
        "spiritual_weapon",
        "hanging_lantern",
        "grain_sacks",
        "miller_corpse",
    }
)


def creature_type_for(unit: Unit) -> str:
    if unit.kind in UNDEAD_KINDS:
        return "undead"
    if unit.kind in BEAST_KINDS:
        return "beast"
    if unit.kind in OBJECT_KINDS:
        return "object"
    return "humanoid"


DARKVISION_FEET: dict[UnitKind, int] = {
    "skeleton": 60,
    "burial_skeleton": 60,
    "zombie": 60,
    "ghoul": 60,
    "specter": 60,
    "rat_swarm": 30,
}


def has_darkvision(kind: UnitKind) -> bool:
    return DARKVISION_FEET.get(kind, 0) > 0
