"""Exact SRD 5.2 creature stat blocks, X1 Vasan leaders & trait resolvers (L6–10).

Every numeric value and rule below is transcribed directly from ``rules/SRD_CC_v5.2.pdf``
(CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Animals -> Giant Crab (p. 347) — exact unmodified SRD 5.2 stat block (3d8 = 3 HD).
- Monsters -> Berserker (p. 260) — exact unmodified SRD 5.2 stat block (Bloodied Frenzy).
- Monsters -> Druid (p. 279) — exact unmodified SRD 5.2 stat block.
- Monsters -> Pirates: Pirate, Pirate Captain (p. 311) — exact unmodified SRD 5.2 blocks.
- Monsters -> Priests: Priest (p. 313) — exact unmodified SRD 5.2 stat block.
- Monsters -> Warriors -> Warrior Infantry (pp. 333–334) — exact unmodified SRD 5.2 block.
- Reused read-only from ``srd/creatures_borders.py``: Gladiator (p. 286), Knight (p. 299),
  Guard / Guard Captain (p. 293), Scout (p. 319), Warrior Veteran (p. 334), Tough Boss (p. 329).

X1-reviewed Vasan adaptations (locked in ``docs/adventures/blackmarsh/vasan/GRILL_DECISIONS.md``):
- Chief Bjarni (``chief_bjarni``, Ftr5, 2411 Ysby, RTF L388–391): X1 CR 4 martial chief.
- Hamdir (``hamdir``, Ftr7, 2704 Daretop, RTF L406–409): X1 CR 5 disloyal heir.
- Chief Kalfvald (``chief_kalfvald``, Ftr8, 2704 Daretop, RTF L406–409): X1 CR 5 aging veteran.
- Egil Longhair (``egil_longhair``, Ftr8, 1406 Fleet, RTF L324–325): X1 CR 6 raider war-chief.
- King Ragnar the Ringless (``king_ragnar``, Ftr9, 2505 Castle Taldane, RTF L394–399): X1 CR 7 king.
- Chief Yngvar (``chief_yngvar``, Ftr12, 2509 Gamla, RTF L400–403): X1 CR 9 challenger warlord.
- Tavis of Mannann (``tavis_mannann``, Clr8, 1515 Shrine, RTF L332–333): X1 CR 5 sea-priest.
- Kostbera (``kostbera_seeress``, 2707 Driftwood Hut, RTF L412–413): Druid + Augury omen ritual.
- Vasan Huscarl (``vasan_huscarl``): X1 CR 4 sea-raider / jarl guard.
- Reef Crab Matriarch (``reef_crab_matriarch``, 2706 Hunting Island, RTF L410–411): X1 CR 4 Large crab.

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
Standalone phase-1 module: zero edits to shared ``srd/monsters*.py``, ``creatures_borders.py``,
or ``models.py``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from srd.creatures_borders import (
    BORDERS_BY_ID,
    GLADIATOR,
    GUARD,
    GUARD_CAPTAIN,
    KNIGHT,
    SCOUT,
    TOUGH_BOSS,
    WARRIOR_VETERAN,
    BordersBlock,
    ShieldBashSpec,
    apply_borders_block,
)
from srd.monsters import Attack, Rider, Spellcasting, StatBlock, apply_block


@dataclass(frozen=True)
class ClawGrappleSpec:
    """Giant Crab Claw Grapple (p. 347, rules/SRD_CC_v5.2.pdf)."""

    escape_dc: int = 11
    max_grapples: int = 2
    eligible_sizes: tuple[str, ...] = ("tiny", "small", "medium")


@dataclass(frozen=True)
class RiposteSpec:
    """Pirate Captain Riposte Reaction (p. 311, rules/SRD_CC_v5.2.pdf)."""

    ac_bonus: int = 3
    counter_attack_id: str = "rapier"
    requires_weapon: bool = True


@dataclass(frozen=True)
class BonusSpellAction:
    """Printed monster Bonus Action spellcasting (e.g., Priest Divine Aid p. 313)."""

    name: str
    spells: tuple[str, ...]
    uses_per_day: int


@dataclass(frozen=True)
class VasanBlock(StatBlock):
    """Exact SRD 5.2 or X1-documented creature block for Blackmarsh Vasan & Coast."""

    damage_resistances: tuple[str, ...] = ()
    swim_feet: int = 0
    blindsight_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ("common",)
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""
    amphibious: bool = False
    bloodied_frenzy: bool = False
    pack_tactics: bool = False
    parry_ac_bonus: int = 0
    indomitable_per_day: int = 0
    holmgang_yield_fraction: float | None = None
    claw_grapple: ClawGrappleSpec | None = None
    riposte: RiposteSpec | None = None
    shield_bash: ShieldBashSpec | None = None
    bonus_spell_action: BonusSpellAction | None = None


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (`rules/SRD_CC_v5.2.pdf`)
# ---------------------------------------------------------------------------

# Animals -> Giant Crab (p. 347, rules/SRD_CC_v5.2.pdf) — exact 3d8 = 3 HD match for 2706
GIANT_CRAB = VasanBlock(
    id="giant_crab",
    srd_ref="Giant Crab",
    page=347,
    size="medium",
    creature_type="beast",
    armor_class=15,
    hp=13,
    hit_dice="3d8",
    speed_feet=30,
    swim_feet=30,
    scores=(13, 13, 11, 1, 9, 3),
    saves=dict(STR=1, DEX=1, CON=0, INT=-5, WIS=-1, CHA=-4),
    initiative=1,
    skills=dict(stealth=3),
    blindsight_feet=30,
    passive_perception=9,
    cr="1/8",
    xp=25,
    proficiency_bonus=2,
    languages=(),
    amphibious=True,
    attacks=(
        Attack("claw", "Claw", "melee", 3, 1, 6, 1, "bludgeoning", reach_feet=5),
    ),
    traits=("amphibious", "claw_grapple"),
    claw_grapple=ClawGrappleSpec(escape_dc=11, max_grapples=2, eligible_sizes=("tiny", "small", "medium")),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2706 (RTF L410–411)",
)

# Monsters -> Berserker (p. 260, rules/SRD_CC_v5.2.pdf)
BERSERKER = VasanBlock(
    id="berserker",
    srd_ref="Berserker",
    page=260,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=67,
    hit_dice="9d8 + 27",
    speed_feet=30,
    scores=(16, 12, 17, 9, 11, 9),
    saves=dict(STR=3, DEX=1, CON=3, INT=-1, WIS=0, CHA=-1),
    initiative=1,
    passive_perception=10,
    gear=("greataxe", "hide_armor"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("greataxe", "Greataxe", "melee", 5, 1, 12, 3, "slashing", reach_feet=5),
    ),
    traits=("bloodied_frenzy",),
    bloodied_frenzy=True,
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1406 / 2306 (RTF L324–325)",
)

# Monsters -> Warriors -> Warrior Infantry (pp. 333–334, rules/SRD_CC_v5.2.pdf)
WARRIOR_INFANTRY = VasanBlock(
    id="warrior_infantry",
    srd_ref="Warrior Infantry",
    page=333,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=9,
    hit_dice="2d8",
    speed_feet=30,
    scores=(13, 11, 11, 8, 11, 8),
    saves=dict(STR=1, DEX=0, CON=0, INT=-1, WIS=0, CHA=-1),
    initiative=0,
    passive_perception=10,
    gear=("chain_shirt", "spear"),
    cr="1/8",
    xp=25,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("spear", "Spear", "melee", 3, 1, 6, 1, "piercing", reach_feet=5),
        Attack(
            "spear_thrown",
            "Spear (Thrown)",
            "ranged_weapon",
            3,
            1,
            6,
            1,
            "piercing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    traits=("pack_tactics",),
    pack_tactics=True,
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2015 (RTF L365–366)",
)

# Monsters -> Priests -> Priest (p. 313, rules/SRD_CC_v5.2.pdf)
PRIEST = VasanBlock(
    id="priest",
    srd_ref="Priest",
    page=313,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=38,
    hit_dice="7d8 + 7",
    speed_feet=30,
    scores=(16, 10, 12, 13, 16, 13),
    saves=dict(STR=3, DEX=0, CON=1, INT=1, WIS=3, CHA=1),
    initiative=0,
    skills=dict(medicine=7, perception=5, religion=5),
    passive_perception=15,
    gear=("chain_shirt", "holy_symbol", "mace"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack(
            "mace",
            "Mace",
            "melee",
            5,
            1,
            6,
            3,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(2, 4, 0, "radiant"),
        ),
        Attack(
            "radiant_flame",
            "Radiant Flame",
            "ranged_weapon",
            5,
            2,
            10,
            0,
            "radiant",
            reach_feet=0,
            range_feet=60,
            long_range_feet=60,
        ),
    ),
    multiattack=("mace", "mace"),
    spellcasting=Spellcasting(
        ability="wisdom",
        save_dc=13,
        attack_bonus=5,
        at_will=("light", "thaumaturgy"),
        per_day={"spirit_guardians": 1},
        bonus_per_day={"bless": 1, "dispel_magic": 1, "healing_word": 1, "lesser_restoration": 1},
    ),
    bonus_spell_action=BonusSpellAction(
        "Divine Aid", ("bless", "dispel_magic", "healing_word", "lesser_restoration"), 3
    ),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1515 (RTF L332–333)",
)

# Monsters -> Druid (p. 279, rules/SRD_CC_v5.2.pdf)
DRUID = VasanBlock(
    id="druid",
    srd_ref="Druid",
    page=279,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=44,
    hit_dice="8d8 + 8",
    speed_feet=30,
    scores=(10, 12, 13, 12, 16, 11),
    saves=dict(STR=0, DEX=1, CON=1, INT=1, WIS=3, CHA=0),
    initiative=1,
    skills=dict(medicine=5, nature=3, perception=5),
    passive_perception=15,
    gear=("studded_leather",),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    languages=("common", "druidic", "sylvan"),
    attacks=(
        Attack(
            "vine_staff",
            "Vine Staff",
            "melee",
            5,
            1,
            8,
            3,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(1, 4, 0, "poison"),
        ),
        Attack(
            "verdant_wisp",
            "Verdant Wisp",
            "ranged_weapon",
            5,
            3,
            6,
            0,
            "radiant",
            reach_feet=0,
            range_feet=90,
            long_range_feet=90,
        ),
    ),
    multiattack=("vine_staff", "vine_staff"),
    spellcasting=Spellcasting(
        ability="wisdom",
        save_dc=13,
        attack_bonus=5,
        at_will=("druidcraft", "speak_with_animals"),
        per_day={
            "entangle": 2,
            "thunderwave": 2,
            "animal_messenger": 1,
            "longstrider": 1,
            "moonbeam": 1,
        },
    ),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2707 (RTF L412–413)",
)

# Monsters -> Pirates -> Pirate (p. 311, rules/SRD_CC_v5.2.pdf)
PIRATE = VasanBlock(
    id="pirate",
    srd_ref="Pirate",
    page=311,
    size="medium",
    creature_type="humanoid",
    armor_class=14,
    hp=33,
    hit_dice="6d8 + 6",
    speed_feet=30,
    scores=(10, 16, 12, 8, 12, 14),
    saves=dict(STR=0, DEX=5, CON=1, INT=-1, WIS=1, CHA=4),
    initiative=5,
    passive_perception=11,
    gear=("dagger", "leather"),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("dagger", "Dagger", "melee", 5, 1, 4, 3, "piercing", reach_feet=5),
        Attack(
            "dagger_thrown",
            "Dagger (Thrown)",
            "ranged_weapon",
            5,
            1,
            4,
            3,
            "piercing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    multiattack=("dagger", "dagger"),
    traits=("enthralling_panache",),
    is_x1_adaptation=False,
    source_anchor="Grey Sea / Sheltered Bay coastal raider baseline (RTF L94–108)",
)

# Monsters -> Pirates -> Pirate Captain (p. 311, rules/SRD_CC_v5.2.pdf)
PIRATE_CAPTAIN = VasanBlock(
    id="pirate_captain",
    srd_ref="Pirate Captain",
    page=311,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=84,
    hit_dice="13d8 + 26",
    speed_feet=30,
    scores=(10, 18, 14, 10, 14, 17),
    saves=dict(STR=3, DEX=7, CON=2, INT=0, WIS=5, CHA=6),
    initiative=7,
    skills=dict(acrobatics=7, perception=5),
    passive_perception=15,
    gear=("pistol", "rapier"),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    languages=("common",),
    attacks=(
        Attack("rapier", "Rapier", "melee", 7, 2, 8, 4, "piercing", reach_feet=5),
        Attack(
            "pistol",
            "Pistol",
            "ranged_weapon",
            7,
            2,
            10,
            4,
            "piercing",
            reach_feet=0,
            range_feet=30,
            long_range_feet=90,
        ),
    ),
    multiattack=("rapier", "rapier", "rapier"),
    traits=("captains_charm", "riposte"),
    riposte=RiposteSpec(ac_bonus=3, counter_attack_id="rapier", requires_weapon=True),
    is_x1_adaptation=False,
    source_anchor="Grey Sea coastal captain reference (RTF L107)",
)


# ---------------------------------------------------------------------------
# X1 Reviewed Vasan Leaders & Coastal Variants (Grounded in SRD 5.2)
# ---------------------------------------------------------------------------

# 2706 Hunting Island: Large Matriarch Crab (X1 CR 4, built on Giant Crab p. 347 + Giant Scorpion p. 350)
REEF_CRAB_MATRIARCH = VasanBlock(
    id="reef_crab_matriarch",
    srd_ref="Giant Crab",
    page=347,
    size="large",
    creature_type="beast",
    armor_class=16,
    hp=78,
    hit_dice="12d10 + 12",
    speed_feet=30,
    swim_feet=30,
    scores=(18, 12, 13, 1, 10, 3),
    saves=dict(STR=4, DEX=1, CON=1, INT=-5, WIS=0, CHA=-4),
    initiative=1,
    skills=dict(stealth=3),
    blindsight_feet=30,
    passive_perception=10,
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    footprint_squares=2,
    languages=(),
    amphibious=True,
    attacks=(
        Attack("crushing_claw", "Crushing Claw", "melee", 6, 2, 6, 4, "bludgeoning", reach_feet=5),
    ),
    multiattack=("crushing_claw", "crushing_claw"),
    traits=("amphibious", "claw_grapple"),
    claw_grapple=ClawGrappleSpec(escape_dc=14, max_grapples=2, eligible_sizes=("tiny", "small", "medium", "large")),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 4 Large Giant Crab Matriarch for 2706 L6–8 coastal hunting trial, built on exact "
        "SRD 5.2 Giant Crab (p. 347) Amphibious/Claw Grapple chassis with Multiattack scale from "
        "Giant Scorpion (p. 350) / Archelon (p. 342)."
    ),
    source_anchor="blackmarsh.hex.2706 (RTF L410–411)",
)

# Vasan Huscarl / Longship Hearth-Guard (X1 CR 4, Warrior Veteran p. 334 + Guard Captain p. 293)
VASAN_HUSCARL = VasanBlock(
    id="vasan_huscarl",
    srd_ref="Warrior Veteran",
    page=334,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=75,
    hit_dice="10d8 + 30",
    speed_feet=30,
    scores=(17, 12, 16, 10, 11, 11),
    saves=dict(STR=5, DEX=1, CON=5, INT=0, WIS=0, CHA=0),
    initiative=1,
    skills=dict(athletics=5, perception=2),
    passive_perception=12,
    gear=("chain_mail", "javelin", "longsword", "shield"),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("battleaxe", "Battleaxe", "melee", 5, 1, 10, 3, "slashing", reach_feet=5),
        Attack(
            "javelin",
            "Javelin",
            "ranged_weapon",
            5,
            1,
            6,
            3,
            "piercing",
            reach_feet=0,
            range_feet=30,
            long_range_feet=120,
        ),
    ),
    multiattack=("battleaxe", "battleaxe"),
    traits=("parry", "shield_wall"),
    parry_ac_bonus=2,
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 4 Vasan Huscarl built on Warrior Veteran (p. 334) and Guard Captain (p. 293), "
        "representing non-gunpowder shield-wall warriors of 1406, 2505, and 2509."
    ),
    source_anchor="blackmarsh.hex.1406 / 2505 / 2509 (RTF L324–403)",
)

# 2411 Ysby — Chief Bjarni (Ftr5, N): X1 CR 4
CHIEF_BJARNI = VasanBlock(
    id="chief_bjarni",
    srd_ref="Guard Captain",
    page=293,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=68,
    hit_dice="8d8 + 32",
    speed_feet=30,
    scores=(16, 14, 16, 10, 12, 13),
    saves=dict(STR=5, DEX=2, CON=5, INT=0, WIS=1, CHA=1),
    initiative=2,
    skills=dict(athletics=5, perception=3),
    passive_perception=13,
    gear=("chain_shirt", "handaxe", "longsword", "shield"),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("longsword", "Longsword", "melee", 5, 1, 8, 3, "slashing", reach_feet=5),
        Attack(
            "handaxe",
            "Handaxe",
            "ranged_weapon",
            5,
            1,
            6,
            3,
            "slashing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    multiattack=("longsword", "longsword"),
    traits=("parry",),
    parry_ac_bonus=2,
    holmgang_yield_fraction=0.25,
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 4 Chief Bjarni (legacy Ftr5, Ysby 2411) built on Guard Captain (p. 293) and "
        "Warrior Veteran (p. 334); primarily a pragmatic harbor leader and Thing witness."
    ),
    source_anchor="blackmarsh.hex.2411 (RTF L388–391)",
)

# 1406 Raiding Fleet — Chief Egil Longhair (Ftr8): X1 CR 6
EGIL_LONGHAIR = VasanBlock(
    id="egil_longhair",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=119,
    hit_dice="14d8 + 56",
    speed_feet=30,
    scores=(18, 14, 18, 10, 11, 14),
    saves=dict(STR=7, DEX=2, CON=7, INT=0, WIS=3, CHA=2),
    initiative=5,
    skills=dict(athletics=7, intimidation=5),
    passive_perception=10,
    gear=("chain_mail", "greataxe", "handaxe"),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    languages=("common",),
    attacks=(
        Attack("greataxe", "Greataxe", "melee", 7, 1, 12, 4, "slashing", reach_feet=5),
        Attack(
            "handaxe",
            "Handaxe",
            "ranged_weapon",
            7,
            2,
            6,
            4,
            "slashing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    multiattack=("greataxe", "greataxe", "greataxe"),
    traits=("bloodied_frenzy", "parry"),
    bloodied_frenzy=True,
    parry_ac_bonus=3,
    holmgang_yield_fraction=0.25,
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 6 Egil Longhair (legacy Ftr8, 1406 fleet) built on Gladiator (p. 286) and "
        "Berserker (p. 260) with Greataxe Multiattack, Bloodied Frenzy, and Parry +3."
    ),
    source_anchor="blackmarsh.hex.1406 (RTF L324–325)",
)

# 2704 Daretop — Hamdir (Ftr7): X1 CR 5 disloyal son of Kalfvald
HAMDIR = VasanBlock(
    id="hamdir",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=90,
    hit_dice="12d8 + 36",
    speed_feet=30,
    scores=(18, 14, 16, 11, 11, 15),
    saves=dict(STR=7, DEX=5, CON=6, INT=0, WIS=0, CHA=2),
    initiative=5,
    skills=dict(athletics=7, deception=5, intimidation=5),
    passive_perception=10,
    gear=("greatsword", "javelin", "shield", "spear"),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    languages=("common",),
    attacks=(
        Attack("greatsword", "Greatsword", "melee", 7, 2, 6, 4, "slashing", reach_feet=5),
        Attack(
            "javelin",
            "Javelin",
            "ranged_weapon",
            7,
            1,
            6,
            4,
            "piercing",
            reach_feet=0,
            range_feet=30,
            long_range_feet=120,
        ),
    ),
    multiattack=("greatsword", "greatsword"),
    traits=("parry", "shield_bash"),
    parry_ac_bonus=3,
    shield_bash=ShieldBashSpec(dc=15, dice=2, die=4, modifier=4),
    holmgang_yield_fraction=0.25,
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 5 Hamdir (legacy Ftr7, Daretop 2704) built on Gladiator (p. 286) and Warrior "
        "Veteran (p. 334), representing Kalfvald's ambitious disloyal son."
    ),
    source_anchor="blackmarsh.hex.2704 (RTF L406–409)",
)

# 2704 Daretop — Chief Kalfvald (Ftr8, N): X1 CR 5 aging loyal veteran
CHIEF_KALFVALD = VasanBlock(
    id="chief_kalfvald",
    srd_ref="Warrior Veteran",
    page=334,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=84,
    hit_dice="13d8 + 26",
    speed_feet=30,
    scores=(17, 11, 14, 10, 14, 14),
    saves=dict(STR=6, DEX=0, CON=5, INT=0, WIS=5, CHA=2),
    initiative=0,
    skills=dict(athletics=6, insight=5, perception=5),
    condition_immunities=("frightened",),
    passive_perception=15,
    gear=("greatsword", "javelin"),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    languages=("common",),
    attacks=(
        Attack("greatsword", "Greatsword", "melee", 6, 2, 6, 3, "slashing", reach_feet=5),
        Attack(
            "javelin",
            "Javelin",
            "ranged_weapon",
            6,
            1,
            6,
            3,
            "piercing",
            reach_feet=0,
            range_feet=30,
            long_range_feet=120,
        ),
    ),
    multiattack=("greatsword", "greatsword"),
    traits=("parry", "aging_stalwart"),
    parry_ac_bonus=3,
    holmgang_yield_fraction=0.25,
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 5 Chief Kalfvald (legacy Ftr8, Daretop 2704) built on Warrior Veteran (p. 334) "
        "and Knight (p. 299, Frightened immunity), tuned with CON 14 for an aging chief past his prime."
    ),
    source_anchor="blackmarsh.hex.2704 (RTF L406–409)",
)

# 2505 Castle Taldane — King Ragnar the Ringless (Ftr9, N): X1 CR 7
KING_RAGNAR = VasanBlock(
    id="king_ragnar",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="humanoid",
    armor_class=18,
    hp=136,
    hit_dice="16d8 + 64",
    speed_feet=30,
    scores=(18, 13, 18, 10, 12, 15),
    saves=dict(STR=7, DEX=1, CON=7, INT=0, WIS=4, CHA=5),
    initiative=4,
    skills=dict(athletics=7, intimidation=5, perception=4),
    condition_immunities=("frightened",),
    passive_perception=14,
    gear=("greatsword", "javelin"),
    cr="7",
    xp=2900,
    proficiency_bonus=3,
    languages=("common",),
    attacks=(
        Attack("greatsword", "Greatsword", "melee", 7, 2, 6, 4, "slashing", reach_feet=5),
        Attack(
            "javelin",
            "Javelin",
            "ranged_weapon",
            7,
            1,
            6,
            4,
            "piercing",
            reach_feet=0,
            range_feet=30,
            long_range_feet=120,
        ),
    ),
    multiattack=("greatsword", "greatsword", "greatsword"),
    traits=("parry", "indomitable"),
    parry_ac_bonus=3,
    indomitable_per_day=1,
    holmgang_yield_fraction=0.25,
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 7 King Ragnar the Ringless (legacy Ftr9, Castle Taldane 2505) built on Gladiator "
        "(p. 286), Knight (p. 299), and SRD Fighter L9 Indomitable (p. 48); never downscaled."
    ),
    source_anchor="blackmarsh.hex.2505 (RTF L394–399)",
)

# 2509 Gamla (PDF alias 2508) — Chief Yngvar (Ftr12, N): X1 CR 9 Challenger Warlord
CHIEF_YNGVAR = VasanBlock(
    id="chief_yngvar",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="humanoid",
    armor_class=18,
    hp=170,
    hit_dice="20d8 + 80",
    speed_feet=30,
    scores=(20, 14, 18, 11, 14, 16),
    saves=dict(STR=9, DEX=6, CON=8, INT=0, WIS=6, CHA=3),
    initiative=6,
    skills=dict(athletics=9, intimidation=7, perception=6),
    condition_immunities=("frightened",),
    passive_perception=16,
    gear=("greataxe", "handaxe", "shield"),
    cr="9",
    xp=5000,
    proficiency_bonus=4,
    languages=("common",),
    attacks=(
        Attack(
            "skeggox_greataxe",
            "Skeggox Greataxe",
            "melee",
            9,
            1,
            12,
            5,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 6, 0, "slashing"),
        ),
        Attack(
            "handaxe",
            "Handaxe",
            "ranged_weapon",
            9,
            2,
            6,
            5,
            "slashing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    multiattack=("skeggox_greataxe", "skeggox_greataxe", "skeggox_greataxe"),
    traits=("parry", "indomitable", "shield_bash"),
    parry_ac_bonus=4,
    indomitable_per_day=1,
    shield_bash=ShieldBashSpec(dc=17, dice=2, die=4, modifier=5),
    holmgang_yield_fraction=0.25,
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 9 Chief Yngvar (legacy Ftr12, Gamla 2509 / PDF alias 2508) built on Gladiator "
        "(p. 286) and SRD Fighter L9–11 Two Extra Attacks + Indomitable (pp. 48–49); never downscaled."
    ),
    source_anchor="blackmarsh.hex.2509 (RTF L400–403)",
)

# 1515 Shrine to Mannann — Tavis (Clr8): X1 CR 5 sea-priest
TAVIS_MANNANN = VasanBlock(
    id="tavis_mannann",
    srd_ref="Priest",
    page=313,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=78,
    hit_dice="12d8 + 24",
    speed_feet=30,
    scores=(16, 12, 14, 12, 18, 14),
    saves=dict(STR=3, DEX=1, CON=5, INT=1, WIS=7, CHA=5),
    initiative=1,
    skills=dict(medicine=10, perception=7, religion=4),
    passive_perception=17,
    gear=("chain_shirt", "holy_symbol", "mace", "shield"),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    languages=("common",),
    attacks=(
        Attack(
            "sea_mace",
            "Sea-Mace",
            "melee",
            6,
            1,
            6,
            3,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(2, 8, 0, "radiant"),
        ),
        Attack(
            "radiant_flame",
            "Radiant Flame",
            "ranged_weapon",
            7,
            3,
            10,
            0,
            "radiant",
            reach_feet=0,
            range_feet=60,
            long_range_feet=60,
        ),
    ),
    multiattack=("sea_mace", "sea_mace"),
    spellcasting=Spellcasting(
        ability="wisdom",
        save_dc=15,
        attack_bonus=7,
        at_will=("light", "thaumaturgy"),
        per_day={"spirit_guardians": 1, "daylight": 1, "control_water": 1, "revivify": 1},
        bonus_per_day={"bless": 1, "dispel_magic": 1, "healing_word": 1, "lesser_restoration": 1},
    ),
    bonus_spell_action=BonusSpellAction(
        "Divine Aid", ("bless", "dispel_magic", "healing_word", "lesser_restoration"), 3
    ),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 CR 5 Tavis of Mannann (legacy Clr8, 1515 Shrine) built on exact SRD 5.2 Priest "
        "(p. 313) with L8 Cleric Wis 18 / Spirit Guardians / Control Water / Revivify support."
    ),
    source_anchor="blackmarsh.hex.1515 (RTF L332–333)",
)

# 2707 Driftwood Hut — Kostbera the Seeress: Druid + Augury omen ritual
KOSTBERA_SEERESS = VasanBlock(
    id="kostbera_seeress",
    srd_ref="Druid",
    page=279,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=44,
    hit_dice="8d8 + 8",
    speed_feet=30,
    scores=(10, 12, 13, 12, 16, 11),
    saves=dict(STR=0, DEX=1, CON=1, INT=1, WIS=3, CHA=0),
    initiative=1,
    skills=dict(medicine=5, nature=3, perception=5),
    passive_perception=15,
    gear=("studded_leather",),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    languages=("common", "druidic", "sylvan"),
    attacks=DRUID.attacks,
    multiattack=DRUID.multiattack,
    spellcasting=Spellcasting(
        ability="wisdom",
        save_dc=13,
        attack_bonus=5,
        at_will=("druidcraft", "speak_with_animals"),
        per_day={
            "augury": 2,
            "entangle": 2,
            "thunderwave": 2,
            "animal_messenger": 1,
            "longstrider": 1,
            "moonbeam": 1,
        },
    ),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1 Kostbera the Seeress (2707 Driftwood Hut) built directly on exact SRD 5.2 Druid "
        "(p. 279) plus Augury (p. 111) omen-reading ritual over driftwood and seaweed fires."
    ),
    source_anchor="blackmarsh.hex.2707 (RTF L412–413)",
)


# ---------------------------------------------------------------------------
# Registries & Unit Overlay
# ---------------------------------------------------------------------------

VASAN_EXACT_BLOCKS: dict[str, VasanBlock | BordersBlock] = {
    "Giant Crab": GIANT_CRAB,
    "Berserker": BERSERKER,
    "Warrior Infantry": WARRIOR_INFANTRY,
    "Priest": PRIEST,
    "Druid": DRUID,
    "Pirate": PIRATE,
    "Pirate Captain": PIRATE_CAPTAIN,
    "Warrior Veteran": WARRIOR_VETERAN,
    "Gladiator": GLADIATOR,
    "Knight": KNIGHT,
    "Guard": GUARD,
    "Guard Captain": GUARD_CAPTAIN,
    "Scout": SCOUT,
    "Tough Boss": TOUGH_BOSS,
}

VASAN_ADAPTED_BLOCKS: dict[str, VasanBlock] = {
    "reef_crab_matriarch": REEF_CRAB_MATRIARCH,
    "vasan_huscarl": VASAN_HUSCARL,
    "chief_bjarni": CHIEF_BJARNI,
    "egil_longhair": EGIL_LONGHAIR,
    "hamdir": HAMDIR,
    "chief_kalfvald": CHIEF_KALFVALD,
    "king_ragnar": KING_RAGNAR,
    "chief_yngvar": CHIEF_YNGVAR,
    "tavis_mannann": TAVIS_MANNANN,
    "kostbera_seeress": KOSTBERA_SEERESS,
}

VASAN_BY_ID: dict[str, StatBlock] = {
    "giant_crab": GIANT_CRAB,
    "berserker": BERSERKER,
    "warrior_infantry": WARRIOR_INFANTRY,
    "priest": PRIEST,
    "druid": DRUID,
    "pirate": PIRATE,
    "pirate_captain": PIRATE_CAPTAIN,
    "reef_crab_matriarch": REEF_CRAB_MATRIARCH,
    "vasan_huscarl": VASAN_HUSCARL,
    "chief_bjarni": CHIEF_BJARNI,
    "egil_longhair": EGIL_LONGHAIR,
    "hamdir": HAMDIR,
    "chief_kalfvald": CHIEF_KALFVALD,
    "king_ragnar": KING_RAGNAR,
    "chief_yngvar": CHIEF_YNGVAR,
    "tavis_mannann": TAVIS_MANNANN,
    "kostbera_seeress": KOSTBERA_SEERESS,
    # Reused read-only from Borders registry
    "warrior_veteran": WARRIOR_VETERAN,
    "gladiator": GLADIATOR,
    "knight": KNIGHT,
    "guard": GUARD,
    "guard_captain": GUARD_CAPTAIN,
    "scout": SCOUT,
    "tough_boss": TOUGH_BOSS,
}


def resolve_vasan_creature(id_or_srd_ref: str) -> StatBlock:
    """Resolve an exact Vasan creature ID or exact pinned SRD 5.2 ref; fail loudly otherwise."""
    if id_or_srd_ref in VASAN_BY_ID:
        return VASAN_BY_ID[id_or_srd_ref]
    if id_or_srd_ref in VASAN_EXACT_BLOCKS:
        return VASAN_EXACT_BLOCKS[id_or_srd_ref]
    raise ValueError(f"Unknown Vasan SRD reference: {id_or_srd_ref}")


def vasan_block_for(unit: Any) -> StatBlock | None:
    key = getattr(unit, "stat_block", "") or ""
    return VASAN_BY_ID.get(key) or BORDERS_BY_ID.get(key)


def apply_vasan_block(unit: Any, block: StatBlock, *, ragnar_sober: bool = True) -> Any:
    """Overlay a VasanBlock (or reused BordersBlock) onto a fresh arena Unit."""
    if isinstance(block, BordersBlock):
        return apply_borders_block(unit, block)
    apply_block(unit, block)
    from srd.checks import SKILL_ABILITY
    from srd.dice import ability_modifier

    unit.expertise_skills = [
        skill
        for skill, bonus in block.skills.items()
        if bonus == ability_modifier(getattr(unit, SKILL_ABILITY[skill])) + 2 * block.proficiency_bonus
    ]
    if isinstance(block, VasanBlock):
        unit.damage_resistances = list(block.damage_resistances)
        unit.footprint_w = unit.footprint_h = block.footprint_squares
        if hasattr(unit, "languages"):
            unit.languages = list(block.languages)
        if block.parry_ac_bonus > 0:
            unit.feature_uses["parry_ac_bonus"] = block.parry_ac_bonus
        if block.indomitable_per_day > 0:
            unit.feature_uses["indomitable"] = block.indomitable_per_day
        if block.riposte is not None:
            unit.feature_uses["riposte_ac_bonus"] = block.riposte.ac_bonus
        if block.bonus_spell_action is not None:
            unit.feature_uses["divine_aid"] = block.bonus_spell_action.uses_per_day
        if block.claw_grapple is not None:
            unit.feature_uses["claws_free"] = block.claw_grapple.max_grapples
        if block.id == "king_ragnar":
            apply_ragnar_stupor_state(unit, sober=ragnar_sober)
    for slot_rank in (3, 4, 5, 6):
        if hasattr(unit, f"spell_slots_{slot_rank}"):
            setattr(unit, f"spell_slots_{slot_rank}", 0)
            setattr(unit, f"spell_slots_{slot_rank}_max", 0)
    return unit


# ---------------------------------------------------------------------------
# Pure SRD 5.2 & X1 Mechanical Resolvers
# ---------------------------------------------------------------------------


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CrabGrappleOutcome(_Strict):
    grappled: bool
    escape_dc: int | None = None
    claws_used: int = Field(ge=0, le=2)
    reason: str = ""


def resolve_giant_crab_claw_grapple(
    block: StatBlock | None,
    *,
    target_size: str,
    currently_grappled_ids: list[str],
    target_id: str,
) -> CrabGrappleOutcome:
    """SRD 5.2 Giant Crab Claw Grapple (p. 347): max 2 claws, Medium/smaller (Large for Matriarch)."""
    spec = getattr(block, "claw_grapple", None)
    if not isinstance(spec, ClawGrappleSpec):
        return CrabGrappleOutcome(grappled=False, claws_used=len(currently_grappled_ids), reason="lacks_claw_grapple")
    if target_size.lower() not in spec.eligible_sizes:
        return CrabGrappleOutcome(
            grappled=False,
            claws_used=len(currently_grappled_ids),
            reason="target_too_large",
        )
    if target_id in currently_grappled_ids:
        return CrabGrappleOutcome(
            grappled=True,
            escape_dc=spec.escape_dc,
            claws_used=len(currently_grappled_ids),
            reason="already_grappled",
        )
    if len(currently_grappled_ids) >= spec.max_grapples:
        return CrabGrappleOutcome(
            grappled=False,
            claws_used=len(currently_grappled_ids),
            reason="both_claws_occupied",
        )
    return CrabGrappleOutcome(
        grappled=True,
        escape_dc=spec.escape_dc,
        claws_used=len(currently_grappled_ids) + 1,
        reason="ok",
    )


def berserker_bloodied_frenzy(block: StatBlock | None, *, hp: int, hp_max: int) -> bool:
    """SRD 5.2 Berserker Bloodied Frenzy (p. 260): Advantage on attacks & saves while Bloodied."""
    if block is None or not getattr(block, "bloodied_frenzy", False):
        return False
    return 0 < hp <= (hp_max // 2)


def bloodied_frenzy_active(unit: Any) -> bool:
    """Live-arena Bloodied Frenzy check for any stat-block unit (Berserker p. 260, rules/SRD_CC_v5.2.pdf).

    "While Bloodied, the berserker has Advantage on attack rolls and saving throws."
    Bloodied = half its Hit Points or fewer remaining (Rules Glossary, rules/SRD_CC_v5.2.pdf).
    """
    if unit is None or not getattr(unit, "stat_block", ""):
        return False
    from srd.creatures_legacy import block_for_any

    return berserker_bloodied_frenzy(block_for_any(unit), hp=int(unit.hp), hp_max=int(unit.hp_max))


def warrior_pack_tactics(
    block: StatBlock | None, *, ally_within_5ft_non_incapacitated: bool
) -> bool:
    """SRD 5.2 Warrior Infantry Pack Tactics (p. 334): Advantage with non-Incapacitated adjacent ally."""
    if block is None or not getattr(block, "pack_tactics", False):
        return False
    return bool(ally_within_5ft_non_incapacitated)


def resolve_vasan_parry(
    block: StatBlock | None,
    *,
    attack_total: int,
    base_ac: int,
    is_melee_attack: bool = True,
    is_critical: bool = False,
    reaction_available: bool = True,
    holding_weapon: bool = True,
) -> tuple[bool, int, bool]:
    """Resolve Parry / Pirate Captain Riposte AC bonus (+2/+3/+4; never stops Nat 20)."""
    riposte = getattr(block, "riposte", None)
    ac_bonus = riposte.ac_bonus if riposte is not None else int(getattr(block, "parry_ac_bonus", 0))
    if ac_bonus <= 0 or not is_melee_attack or not reaction_available or not holding_weapon or is_critical:
        return False, base_ac, False
    if attack_total < base_ac:
        return False, base_ac, False
    boosted = base_ac + ac_bonus
    if attack_total < boosted:
        return True, boosted, riposte is not None
    return False, base_ac, False


def apply_ragnar_stupor_state(unit: Any, *, sober: bool) -> Any:
    """Apply or clear King Ragnar's 2505 drunken stupor (RTF L398) without erasing Ftr9 stats."""
    mods = dict(getattr(unit, "spell_modifiers", {}) or {})
    if sober:
        mods.pop("ragnar_drunken_stupor", None)
        unit.spell_modifiers = mods
        if hasattr(unit, "feature_uses"):
            unit.feature_uses["indomitable"] = KING_RAGNAR.indomitable_per_day
            unit.feature_uses["ragnar_sober"] = 1
    else:
        mods["ragnar_drunken_stupor"] = {
            "source": "blackmarsh.hex.2505",
            "initiative_disadvantage": True,
            "persuasion_dc_shift": -2,
        }
        unit.spell_modifiers = mods
        if hasattr(unit, "feature_uses"):
            unit.feature_uses["indomitable"] = 0
            unit.feature_uses["ragnar_sober"] = 0
    return unit


class HolmgangYieldOutcome(_Strict):
    yielded: bool
    reason: str
    hp_threshold: int


def check_holmgang_yield(
    block: StatBlock | None,
    *,
    hp: int,
    hp_max: int,
    mode: Literal["holmgang", "lethal"] = "holmgang",
    betrayed: bool = False,
) -> HolmgangYieldOutcome:
    """Check whether a formal honor holmgang ends in non-lethal submission at <= 25% HP."""
    frac = getattr(block, "holmgang_yield_fraction", None)
    threshold = max(1, int(hp_max * (frac if frac is not None else 0.25)))
    if mode != "holmgang" or betrayed:
        return HolmgangYieldOutcome(yielded=False, reason="lethal_or_betrayed_engagement", hp_threshold=threshold)
    if hp <= 0:
        return HolmgangYieldOutcome(yielded=False, reason="already_downed", hp_threshold=threshold)
    if hp <= threshold:
        return HolmgangYieldOutcome(yielded=True, reason="honorable_yield_at_threshold", hp_threshold=threshold)
    return HolmgangYieldOutcome(yielded=False, reason="above_yield_threshold", hp_threshold=threshold)


class EgilRaidProfile(_Strict):
    """Bounded tactical representation of 1406's 150-warrior fleet after 2015 sabotage/warnings."""

    nominal_warriors: int = 150
    sabotage_stages: int = Field(ge=0, le=2)
    signal_warned: bool
    egil_frenzied_start: bool
    vanguard_berserkers: int = Field(ge=1, le=3)
    vanguard_infantry: int = Field(ge=0, le=4)
    anchorage_huscarls: int = Field(ge=1, le=3)
    dawn_deadline_bonus_rounds: int = Field(ge=0)


def compute_egil_raid_modifiers(
    *,
    supply_guards_broken: bool,
    provisions_burned: bool,
    signal_warned: bool,
) -> EgilRaidProfile:
    """Compute bounded tactical forces for 1406 without spawning 150 raiders into one battle."""
    stages = int(supply_guards_broken) + int(provisions_burned)
    return EgilRaidProfile(
        nominal_warriors=150,
        sabotage_stages=stages,
        signal_warned=signal_warned,
        egil_frenzied_start=(stages == 0 and not signal_warned),
        vanguard_berserkers=max(1, 3 - stages),
        vanguard_infantry=max(0, 3 - stages - (1 if signal_warned else 0)),
        anchorage_huscarls=max(1, 3 - stages),
        dawn_deadline_bonus_rounds=1_800 * stages + (1_200 if signal_warned else 0),
    )
