"""Exact SRD 5.2 aquatic/elemental stat blocks & X1 Smoking Bay adaptations (L8–12).

Every numeric value for unmodified SRD 5.2 blocks is transcribed directly from
``rules/SRD_CC_v5.2.pdf`` (CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Monsters -> Water Elemental (p. 334): CR 5, HP 114, Swim 90, Freeze, Water Form, Whelm.
- Monsters -> Dragon Turtle (p. 278): CR 17, HP 356, AC 20, Swim 50, Amphibious,
  Multiattack (3 Bite / Tail), Bite & Steam Breath bypass underwater Fire Resistance.
- Monsters -> Merfolk Skirmisher (p. 305): CR 1/8, Amphibious, returning Ocean Spear.
- Monsters -> Merrow (p. 305): CR 2, Large, Amphibious, Harpoon 15-ft pull, Poisoned Bite.
- Animals -> Reef Shark (p. 356), Hunter Shark (p. 353), Giant Shark (p. 350):
  Pack Tactics / Blood Frenzy / Water Breathing.
- Animals -> Giant Octopus (p. 349): Tentacles Grapple/Restrain, Ink Cloud Reaction.
- Animals -> Plesiosaurus (p. 355): Hold Breath 1 hr, 10-ft reach Bite.
- Monsters -> Chuul (p. 270): Amphibious, Sense Magic, Pincer Grapple, Paralyzing Tentacles.
- Monsters -> Harpy (p. 294): Luring Song (WIS save Charmed).
- Monsters -> Archmage (p. 302): CR 12, Magic Resistance, Arcane Burst x4, Protective Magic.
- Monsters -> Stone Golem (p. 327): CR 10, Immutable Form, Magic Resistance, Slam/Force Bolt, Slow.

X1-documented Smoking Bay adaptations (explicitly marked ``is_x1_adaptation=True``;
``docs/adventures/blackmarsh/smoking_bay/GRILL_DECISIONS.md``):
- ``maelstrom_water_elemental`` (0909, 16 HD Water Elemental, RTF L216): CR 9 Huge Elemental.
- ``giant_sea_serpent`` (1112, 12 HD Sea Serpent, RTF L286): CR 8 Huge Monstrosity.
- ``king_neptar`` (1107, Ftr4 Merman Chief, RTF L284): CR 3 Amphibious chief.
- ``smoking_bay_mermaid`` (2114, HD 1 charm, RTF L374): CR 1 Merfolk + Luring Song.
- ``azure_king`` (2416, Ftr12 Merman Lord, RTF L392): CR 10 Amphibious sovereign.
- ``sapphire_enchantress`` (2416, Mu12 Merman Advisor, RTF L392): CR 12 Amphibious Archmage.
- ``lord_travvarn`` (2618, Ftr7 Myrmidon of Sarrath, RTF L404): CR 6 commander.
- ``archon_devers`` (2618, Clr5 of Sarrath, RTF L404): CR 4 battle-cleric.
- ``crystalline_skeleton_partial`` / ``crystalline_skeleton_colossus`` (2714, RTF L414):
  CR 8 partial vs CR 11 rebuilt crystalline construct/undead (Bludgeoning vulnerability).

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.dice import Dice, ability_modifier
from srd.monsters import Attack, Rider, Spellcasting, StatBlock, apply_block
from srd.underwater import (
    can_breathe_underwater,
    set_underwater_meta,
    underwater_fire_resistance,
    underwater_meta,
)

WHELM_META_KEY = "whelm"
FREEZE_META_KEY = "water_elemental_freeze"


@dataclass(frozen=True)
class WhelmSpec:
    """Water Elemental Whelm (Recharge 4–6), p. 334, rules/SRD_CC_v5.2.pdf."""

    save_dc: int = 15
    escape_dc: int = 14
    damage_dice: int = 4
    damage_die: int = 8
    damage_flat: int = 4
    ongoing_dice: int = 2
    ongoing_die: int = 8
    recharge_min: int = 4
    max_medium: int = 2
    max_large: int = 1


@dataclass(frozen=True)
class SteamBreathSpec:
    """Dragon Turtle Steam Breath (Recharge 5–6), p. 278, rules/SRD_CC_v5.2.pdf."""

    save_dc: int = 19
    cone_feet: int = 60
    damage_dice: int = 16
    damage_die: int = 6
    damage_type: str = "fire"
    recharge_min: int = 5
    bypasses_underwater_fire_resistance: bool = True


@dataclass(frozen=True)
class LuringSongSpec:
    """Harpy / Mermaid Luring Song, p. 294, rules/SRD_CC_v5.2.pdf."""

    save_dc: int = 11
    range_feet: int = 300


@dataclass(frozen=True)
class ConstrictSpec:
    """Sea Serpent / Giant Constrictor Constrict grapple, p. 347, rules/SRD_CC_v5.2.pdf."""

    save_dc: int = 16
    escape_dc: int = 16
    damage_dice: int = 3
    damage_die: int = 8
    damage_flat: int = 5


@dataclass(frozen=True)
class SmokingBayBlock(StatBlock):
    """Exact SRD 5.2 or X1-documented creature block for Smoking Bay (L8–12)."""

    damage_resistances: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    damage_vulnerabilities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    swim_feet: int = 0
    fly_feet: int = 0
    blindsight_feet: int = 0
    darkvision_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    amphibious: bool = False
    water_breathing: bool = False
    hold_breath_minutes: int = 0
    blood_frenzy: bool = False
    pack_tactics: bool = False
    magic_resistance: bool = False
    freeze_on_cold: bool = False
    water_form: bool = False
    parry_ac_bonus: int = 0
    indomitable_per_day: int = 0
    bypasses_underwater_fire_resistance: bool = False
    harpoon_pull_feet: int = 0
    ink_cloud_per_day: int = 0
    whelm: WhelmSpec | None = None
    steam_breath: SteamBreathSpec | None = None
    luring_song: LuringSongSpec | None = None
    constrict: ConstrictSpec | None = None
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

WATER_ELEMENTAL = SmokingBayBlock(
    id="water_elemental",
    srd_ref="Water Elemental",
    page=334,
    size="large",
    creature_type="elemental",
    armor_class=14,
    hp=114,
    hit_dice="12d10 + 48",
    speed_feet=30,
    swim_feet=90,
    footprint_squares=2,
    scores=(18, 14, 18, 5, 10, 8),
    saves=dict(STR=4, DEX=2, CON=4, INT=-3, WIS=0, CHA=-1),
    initiative=2,
    damage_resistances=("acid", "fire"),
    damage_immunities=("poison",),
    condition_immunities=(
        "exhaustion",
        "grappled",
        "paralyzed",
        "petrified",
        "poisoned",
        "prone",
        "restrained",
        "unconscious",
    ),
    darkvision_feet=60,
    passive_perception=10,
    languages=("primordial_aquan",),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    attacks=(
        Attack("slam", "Slam", "melee", 7, 2, 8, 4, "bludgeoning", reach_feet=5),
    ),
    multiattack=("slam", "slam"),
    traits=("freeze", "water_form", "whelm"),
    water_breathing=True,
    freeze_on_cold=True,
    water_form=True,
    whelm=WhelmSpec(save_dc=15, escape_dc=14, damage_dice=4, damage_die=8, damage_flat=4),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0909 (RTF L216)",
)

DRAGON_TURTLE = SmokingBayBlock(
    id="dragon_turtle",
    srd_ref="Dragon Turtle",
    page=278,
    size="gargantuan",
    creature_type="dragon",
    armor_class=20,
    hp=356,
    hit_dice="23d20 + 115",
    speed_feet=20,
    swim_feet=50,
    footprint_squares=4,
    scores=(25, 10, 20, 10, 12, 12),
    saves=dict(STR=7, DEX=0, CON=11, INT=0, WIS=7, CHA=1),
    initiative=6,
    damage_resistances=("fire",),
    darkvision_feet=120,
    passive_perception=11,
    languages=("draconic", "primordial_aquan"),
    cr="17",
    xp=18000,
    proficiency_bonus=6,
    amphibious=True,
    bypasses_underwater_fire_resistance=True,
    attacks=(
        Attack(
            "bite",
            "Bite",
            "melee",
            13,
            3,
            10,
            7,
            "piercing",
            reach_feet=15,
            rider=Rider(2, 6, 0, "fire"),
        ),
        Attack("tail", "Tail", "melee", 13, 2, 10, 7, "bludgeoning", reach_feet=15),
    ),
    multiattack=("bite", "bite", "tail"),
    traits=("amphibious", "steam_breath"),
    steam_breath=SteamBreathSpec(
        save_dc=19,
        cone_feet=60,
        damage_dice=16,
        damage_die=6,
        damage_type="fire",
        recharge_min=5,
        bypasses_underwater_fire_resistance=True,
    ),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1914 (RTF L363)",
)

MERFOLK_SKIRMISHER = SmokingBayBlock(
    id="merfolk_skirmisher",
    srd_ref="Merfolk Skirmisher",
    page=305,
    size="medium",
    creature_type="elemental",
    armor_class=11,
    hp=11,
    hit_dice="2d8 + 2",
    speed_feet=10,
    swim_feet=40,
    scores=(10, 13, 12, 11, 14, 12),
    saves=dict(STR=0, DEX=1, CON=1, INT=0, WIS=2, CHA=1),
    initiative=1,
    passive_perception=12,
    languages=("common", "primordial_aquan"),
    cr="1/8",
    xp=25,
    proficiency_bonus=2,
    amphibious=True,
    attacks=(
        Attack(
            "ocean_spear",
            "Ocean Spear",
            "melee",
            2,
            1,
            6,
            0,
            "piercing",
            reach_feet=5,
            rider=Rider(1, 4, 0, "cold"),
        ),
        Attack(
            "ocean_spear_thrown",
            "Ocean Spear (Thrown)",
            "ranged_weapon",
            2,
            1,
            6,
            0,
            "piercing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
            rider=Rider(1, 4, 0, "cold"),
        ),
    ),
    traits=("amphibious", "ocean_spear_slow"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1107 / 2416 (RTF L284, L392)",
)

MERROW = SmokingBayBlock(
    id="merrow",
    srd_ref="Merrow",
    page=305,
    size="large",
    creature_type="monstrosity",
    armor_class=13,
    hp=45,
    hit_dice="6d10 + 12",
    speed_feet=10,
    swim_feet=40,
    footprint_squares=2,
    scores=(18, 15, 15, 8, 10, 9),
    saves=dict(STR=4, DEX=2, CON=2, INT=-1, WIS=0, CHA=-1),
    initiative=2,
    darkvision_feet=60,
    passive_perception=10,
    languages=("abyssal", "primordial_aquan"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    amphibious=True,
    harpoon_pull_feet=15,
    attacks=(
        Attack("bite", "Bite", "melee", 6, 1, 4, 4, "piercing", reach_feet=5),
        Attack("claw", "Claw", "melee", 6, 2, 4, 4, "slashing", reach_feet=5),
        Attack(
            "harpoon",
            "Harpoon",
            "ranged_weapon",
            6,
            2,
            6,
            4,
            "piercing",
            reach_feet=5,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    multiattack=("claw", "bite"),
    traits=("amphibious", "harpoon_pull"),
    is_x1_adaptation=False,
    source_anchor="Smoking Bay reef predator",
)

REEF_SHARK = SmokingBayBlock(
    id="reef_shark",
    srd_ref="Reef Shark",
    page=356,
    size="medium",
    creature_type="beast",
    armor_class=12,
    hp=22,
    hit_dice="4d8 + 4",
    speed_feet=5,
    swim_feet=30,
    scores=(14, 15, 13, 1, 10, 4),
    saves=dict(STR=2, DEX=2, CON=1, INT=-5, WIS=0, CHA=-3),
    initiative=2,
    skills=dict(perception=2),
    blindsight_feet=30,
    passive_perception=12,
    cr="1/2",
    xp=100,
    proficiency_bonus=2,
    water_breathing=True,
    pack_tactics=True,
    attacks=(
        Attack("bite", "Bite", "melee", 4, 2, 4, 2, "piercing", reach_feet=5),
    ),
    traits=("pack_tactics", "water_breathing"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1112 (RTF L286)",
)

HUNTER_SHARK = SmokingBayBlock(
    id="hunter_shark",
    srd_ref="Hunter Shark",
    page=353,
    size="large",
    creature_type="beast",
    armor_class=12,
    hp=45,
    hit_dice="6d10 + 12",
    speed_feet=5,
    swim_feet=40,
    footprint_squares=2,
    scores=(18, 14, 15, 1, 10, 4),
    saves=dict(STR=4, DEX=2, CON=2, INT=-5, WIS=0, CHA=-3),
    initiative=2,
    skills=dict(perception=2),
    blindsight_feet=60,
    passive_perception=12,
    cr="2",
    xp=450,
    proficiency_bonus=2,
    water_breathing=True,
    blood_frenzy=True,
    attacks=(
        Attack("bite", "Bite", "melee", 6, 3, 6, 4, "piercing", reach_feet=5),
    ),
    traits=("blood_frenzy", "water_breathing"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1112 (RTF L286)",
)

GIANT_SHARK = SmokingBayBlock(
    id="giant_shark",
    srd_ref="Giant Shark",
    page=350,
    size="huge",
    creature_type="beast",
    armor_class=13,
    hp=92,
    hit_dice="8d12 + 40",
    speed_feet=5,
    swim_feet=60,
    footprint_squares=3,
    scores=(23, 11, 21, 1, 10, 5),
    saves=dict(STR=6, DEX=0, CON=5, INT=-5, WIS=0, CHA=-3),
    initiative=3,
    skills=dict(perception=3),
    blindsight_feet=60,
    passive_perception=13,
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    water_breathing=True,
    blood_frenzy=True,
    attacks=(
        Attack("bite", "Bite", "melee", 9, 3, 10, 6, "piercing", reach_feet=5),
    ),
    multiattack=("bite", "bite"),
    traits=("blood_frenzy", "water_breathing"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1112 (RTF L286)",
)

GIANT_OCTOPUS = SmokingBayBlock(
    id="giant_octopus",
    srd_ref="Giant Octopus",
    page=349,
    size="large",
    creature_type="beast",
    armor_class=11,
    hp=45,
    hit_dice="7d10 + 7",
    speed_feet=10,
    swim_feet=60,
    footprint_squares=2,
    scores=(17, 13, 13, 5, 10, 4),
    saves=dict(STR=3, DEX=1, CON=1, INT=-3, WIS=0, CHA=-3),
    initiative=1,
    skills=dict(perception=4, stealth=5),
    darkvision_feet=60,
    passive_perception=14,
    cr="1",
    xp=200,
    proficiency_bonus=2,
    water_breathing=True,
    hold_breath_minutes=60,
    ink_cloud_per_day=1,
    attacks=(
        Attack("tentacles", "Tentacles", "melee", 5, 2, 6, 3, "bludgeoning", reach_feet=10),
    ),
    traits=("water_breathing", "ink_cloud", "tentacle_grapple"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1816 (RTF L355)",
)

PLESIOSAURUS = SmokingBayBlock(
    id="plesiosaurus",
    srd_ref="Plesiosaurus",
    page=355,
    size="large",
    creature_type="beast",
    armor_class=13,
    hp=68,
    hit_dice="8d10 + 24",
    speed_feet=20,
    swim_feet=40,
    footprint_squares=2,
    scores=(18, 15, 16, 2, 12, 5),
    saves=dict(STR=4, DEX=2, CON=3, INT=-4, WIS=1, CHA=-3),
    initiative=2,
    skills=dict(perception=3, stealth=4),
    passive_perception=13,
    cr="2",
    xp=450,
    proficiency_bonus=2,
    hold_breath_minutes=60,
    attacks=(
        Attack("bite", "Bite", "melee", 6, 2, 6, 4, "piercing", reach_feet=10),
    ),
    traits=("hold_breath",),
    is_x1_adaptation=False,
    source_anchor="Smoking Bay pelagic fauna",
)

CHUUL = SmokingBayBlock(
    id="chuul",
    srd_ref="Chuul",
    page=270,
    size="large",
    creature_type="aberration",
    armor_class=16,
    hp=76,
    hit_dice="9d10 + 27",
    speed_feet=30,
    swim_feet=30,
    footprint_squares=2,
    scores=(19, 10, 16, 5, 11, 5),
    saves=dict(STR=4, DEX=0, CON=3, INT=-3, WIS=0, CHA=-3),
    initiative=0,
    skills=dict(perception=4),
    damage_immunities=("poison",),
    condition_immunities=("poisoned",),
    darkvision_feet=60,
    passive_perception=14,
    languages=("deep_speech",),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    amphibious=True,
    attacks=(
        Attack("pincer", "Pincer", "melee", 6, 1, 10, 4, "bludgeoning", reach_feet=10),
    ),
    multiattack=("pincer", "pincer"),
    traits=("amphibious", "sense_magic", "paralyzing_tentacles"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1816 / 2410 (RTF L355, L386)",
)

HARPY = SmokingBayBlock(
    id="harpy",
    srd_ref="Harpy",
    page=294,
    size="medium",
    creature_type="monstrosity",
    armor_class=11,
    hp=38,
    hit_dice="7d8 + 7",
    speed_feet=20,
    fly_feet=40,
    scores=(12, 13, 12, 7, 10, 13),
    saves=dict(STR=1, DEX=1, CON=1, INT=-2, WIS=0, CHA=1),
    initiative=1,
    passive_perception=10,
    languages=("common",),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    attacks=(
        Attack("claw", "Claw", "melee", 3, 2, 4, 1, "slashing", reach_feet=5),
    ),
    traits=("luring_song",),
    luring_song=LuringSongSpec(save_dc=11, range_feet=300),
    is_x1_adaptation=False,
    source_anchor="SRD 5.2 charm-song reference for 2114",
)

ARCHMAGE = SmokingBayBlock(
    id="archmage",
    srd_ref="Archmage",
    page=302,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=170,
    hit_dice="31d8 + 31",
    speed_feet=30,
    scores=(10, 14, 12, 20, 15, 16),
    saves=dict(STR=0, DEX=2, CON=1, INT=9, WIS=6, CHA=3),
    initiative=7,
    skills=dict(arcana=13, history=9, perception=6),
    damage_immunities=("psychic",),
    condition_immunities=("charmed",),
    gear=("wand",),
    passive_perception=16,
    languages=("common", "elvish", "draconic", "primordial_aquan"),
    cr="12",
    xp=8000,
    proficiency_bonus=4,
    magic_resistance=True,
    attacks=(
        Attack(
            "arcane_burst",
            "Arcane Burst",
            "ranged_spell",
            9,
            4,
            10,
            5,
            "force",
            reach_feet=5,
            range_feet=150,
            long_range_feet=150,
        ),
    ),
    multiattack=("arcane_burst", "arcane_burst", "arcane_burst", "arcane_burst"),
    spellcasting=Spellcasting(
        ability="intelligence",
        save_dc=17,
        attack_bonus=9,
        at_will=("detect_magic", "invisibility", "light", "mage_armor"),
        per_day={"fly": 2, "lightning_bolt": 2, "cone_of_cold": 1},
        bonus_per_day={"misty_step": 3},
    ),
    traits=("magic_resistance", "protective_magic"),
    is_x1_adaptation=False,
    source_anchor="SRD 5.2 Archmage template for 2416 Sapphire Enchantress",
)

STONE_GOLEM = SmokingBayBlock(
    id="stone_golem",
    srd_ref="Stone Golem",
    page=327,
    size="large",
    creature_type="construct",
    armor_class=18,
    hp=220,
    hit_dice="21d10 + 105",
    speed_feet=30,
    footprint_squares=2,
    scores=(22, 9, 20, 3, 11, 1),
    saves=dict(STR=6, DEX=-1, CON=5, INT=-4, WIS=0, CHA=-5),
    initiative=3,
    damage_immunities=("poison", "psychic"),
    condition_immunities=(
        "charmed",
        "exhaustion",
        "frightened",
        "paralyzed",
        "petrified",
        "poisoned",
    ),
    darkvision_feet=120,
    passive_perception=10,
    cr="10",
    xp=5900,
    proficiency_bonus=4,
    magic_resistance=True,
    attacks=(
        Attack(
            "slam",
            "Slam",
            "melee",
            10,
            2,
            8,
            6,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(2, 8, 0, "force"),
        ),
        Attack(
            "force_bolt",
            "Force Bolt",
            "ranged_spell",
            9,
            4,
            10,
            0,
            "force",
            reach_feet=0,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("slam", "slam"),
    traits=("immutable_form", "magic_resistance", "golem_slow"),
    is_x1_adaptation=False,
    source_anchor="SRD 5.2 Stone Golem template for 2714 Crystalline Skeleton",
)


# ---------------------------------------------------------------------------
# X1-Documented Smoking Bay Boss & NPC Adaptations (Transparent SRD 5.2 Basis)
# ---------------------------------------------------------------------------

MAELSTROM_WATER_ELEMENTAL = SmokingBayBlock(
    id="maelstrom_water_elemental",
    srd_ref="Water Elemental",
    page=334,
    size="huge",
    creature_type="elemental",
    armor_class=15,
    hp=184,
    hit_dice="16d12 + 80",
    speed_feet=30,
    swim_feet=90,
    footprint_squares=3,
    scores=(21, 14, 20, 6, 11, 8),
    saves=dict(STR=9, DEX=2, CON=9, INT=-2, WIS=0, CHA=-1),
    initiative=2,
    damage_resistances=("acid", "fire"),
    damage_immunities=("poison",),
    condition_immunities=(
        "exhaustion",
        "grappled",
        "paralyzed",
        "petrified",
        "poisoned",
        "prone",
        "restrained",
        "unconscious",
    ),
    darkvision_feet=60,
    passive_perception=10,
    languages=("primordial_aquan",),
    cr="9",
    xp=5000,
    proficiency_bonus=4,
    water_breathing=True,
    freeze_on_cold=True,
    water_form=True,
    attacks=(
        Attack("slam", "Maelstrom Slam", "melee", 9, 3, 8, 5, "bludgeoning", reach_feet=10),
    ),
    multiattack=("slam", "slam"),
    traits=("freeze", "water_form", "whelm", "maelstrom_vortex"),
    whelm=WhelmSpec(
        save_dc=16,
        escape_dc=15,
        damage_dice=5,
        damage_die=8,
        damage_flat=5,
        ongoing_dice=3,
        ongoing_die=8,
        recharge_min=4,
        max_medium=3,
        max_large=1,
    ),
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Water Elemental (p. 334) scaled to 16 HD per RTF L216 (0909).",
    source_anchor="blackmarsh.hex.0909 (RTF L216)",
)

GIANT_SEA_SERPENT = SmokingBayBlock(
    id="giant_sea_serpent",
    srd_ref="Giant Constrictor Snake",
    page=347,
    size="huge",
    creature_type="monstrosity",
    armor_class=15,
    hp=152,
    hit_dice="16d12 + 48",
    speed_feet=20,
    swim_feet=60,
    footprint_squares=3,
    scores=(21, 14, 17, 3, 12, 6),
    saves=dict(STR=8, DEX=5, CON=6, INT=-4, WIS=1, CHA=-2),
    initiative=2,
    skills=dict(perception=4, stealth=5),
    blindsight_feet=30,
    darkvision_feet=60,
    passive_perception=14,
    cr="8",
    xp=3900,
    proficiency_bonus=3,
    water_breathing=True,
    attacks=(
        Attack("bite", "Serpent Bite", "melee", 8, 3, 8, 5, "piercing", reach_feet=10),
        Attack("tail_sweep", "Tail Sweep", "melee", 8, 2, 10, 5, "bludgeoning", reach_feet=15),
    ),
    multiattack=("bite", "tail_sweep"),
    traits=("water_breathing", "constrict"),
    constrict=ConstrictSpec(save_dc=16, escape_dc=16, damage_dice=3, damage_die=8, damage_flat=5),
    is_x1_adaptation=True,
    adaptation_basis=(
        "SRD 5.2 Giant Constrictor Snake (p. 347) + Giant Crocodile (p. 347) scaled to "
        "12 HD sea serpent per RTF L286 (1112)."
    ),
    source_anchor="blackmarsh.hex.1112 (RTF L286)",
)

KING_NEPTAR = SmokingBayBlock(
    id="king_neptar",
    srd_ref="Merfolk Skirmisher",
    page=305,
    size="medium",
    creature_type="elemental",
    armor_class=15,
    hp=58,
    hit_dice="9d8 + 18",
    speed_feet=10,
    swim_feet=40,
    scores=(16, 14, 14, 11, 14, 14),
    saves=dict(STR=5, DEX=2, CON=4, INT=0, WIS=2, CHA=2),
    initiative=2,
    skills=dict(athletics=5, perception=4, persuasion=4),
    passive_perception=14,
    languages=("common", "primordial_aquan"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    amphibious=True,
    parry_ac_bonus=2,
    attacks=(
        Attack(
            "reef_trident",
            "Reef Trident",
            "melee",
            5,
            1,
            8,
            3,
            "piercing",
            reach_feet=5,
            rider=Rider(1, 4, 0, "cold"),
        ),
    ),
    multiattack=("reef_trident", "reef_trident"),
    traits=("amphibious", "parry"),
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Merfolk Skirmisher (p. 305) + Warrior Veteran (p. 334) for King Neptar Ftr4 (RTF L284).",
    source_anchor="blackmarsh.hex.1107 (RTF L284)",
)

SMOKING_BAY_MERMAID = SmokingBayBlock(
    id="smoking_bay_mermaid",
    srd_ref="Merfolk Skirmisher",
    page=305,
    size="medium",
    creature_type="elemental",
    armor_class=12,
    hp=22,
    hit_dice="4d8 + 4",
    speed_feet=10,
    swim_feet=40,
    scores=(10, 14, 12, 11, 14, 15),
    saves=dict(STR=0, DEX=2, CON=1, INT=0, WIS=2, CHA=4),
    initiative=2,
    skills=dict(perception=4, performance=4),
    passive_perception=14,
    languages=("common", "primordial_aquan"),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    amphibious=True,
    attacks=(
        Attack(
            "shell_spear",
            "Shell-Tipped Spear",
            "melee",
            4,
            1,
            6,
            2,
            "piercing",
            reach_feet=5,
            rider=Rider(1, 4, 0, "cold"),
        ),
    ),
    traits=("amphibious", "luring_song"),
    luring_song=LuringSongSpec(save_dc=12, range_feet=120),
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Merfolk Skirmisher (p. 305) + Harpy Luring Song (p. 294) for 2114 mermaids (RTF L374).",
    source_anchor="blackmarsh.hex.2114 (RTF L374)",
)

AZURE_KING = SmokingBayBlock(
    id="azure_king",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="elemental",
    armor_class=18,
    hp=168,
    hit_dice="16d10 + 80",
    speed_feet=20,
    swim_feet=50,
    scores=(20, 16, 18, 13, 15, 17),
    saves=dict(STR=9, DEX=7, CON=8, INT=1, WIS=6, CHA=7),
    initiative=3,
    skills=dict(athletics=9, intimidation=7, perception=6, persuasion=7),
    damage_resistances=("cold",),
    darkvision_feet=60,
    passive_perception=16,
    languages=("common", "primordial_aquan", "draconic"),
    cr="10",
    xp=5900,
    proficiency_bonus=4,
    amphibious=True,
    parry_ac_bonus=3,
    indomitable_per_day=2,
    attacks=(
        Attack(
            "azure_trident",
            "Azure Trident",
            "melee",
            9,
            2,
            8,
            5,
            "piercing",
            reach_feet=10,
            rider=Rider(1, 6, 0, "cold"),
        ),
    ),
    multiattack=("azure_trident", "azure_trident", "azure_trident"),
    traits=("amphibious", "parry", "indomitable"),
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Gladiator (p. 286) + Merfolk Amphibious/Swim for Azure King Ftr12 (RTF L392).",
    source_anchor="blackmarsh.hex.2416 (RTF L392)",
)

SAPPHIRE_ENCHANTRESS = SmokingBayBlock(
    id="sapphire_enchantress",
    srd_ref="Archmage",
    page=302,
    size="medium",
    creature_type="elemental",
    armor_class=17,
    hp=170,
    hit_dice="31d8 + 31",
    speed_feet=20,
    swim_feet=40,
    scores=(10, 14, 12, 20, 15, 16),
    saves=dict(STR=0, DEX=2, CON=1, INT=9, WIS=6, CHA=3),
    initiative=7,
    skills=dict(arcana=13, history=9, perception=6),
    damage_resistances=("cold",),
    damage_immunities=("psychic",),
    condition_immunities=("charmed",),
    darkvision_feet=60,
    passive_perception=16,
    languages=("common", "primordial_aquan", "elvish", "draconic"),
    cr="12",
    xp=8000,
    proficiency_bonus=4,
    amphibious=True,
    magic_resistance=True,
    attacks=(
        Attack(
            "sapphire_burst",
            "Sapphire Arcane Burst",
            "ranged_spell",
            9,
            4,
            10,
            5,
            "force",
            reach_feet=5,
            range_feet=150,
            long_range_feet=150,
        ),
    ),
    multiattack=("sapphire_burst", "sapphire_burst", "sapphire_burst", "sapphire_burst"),
    spellcasting=Spellcasting(
        ability="intelligence",
        save_dc=17,
        attack_bonus=9,
        at_will=("detect_magic", "invisibility", "light", "mage_armor"),
        per_day={"fly": 2, "lightning_bolt": 2, "cone_of_cold": 1},
        bonus_per_day={"misty_step": 3},
    ),
    traits=("amphibious", "magic_resistance", "protective_magic"),
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Archmage (p. 302) with Merman Amphibious + Swim 40 for Mu12 advisor (RTF L392).",
    source_anchor="blackmarsh.hex.2416 (RTF L392)",
)

LORD_TRAVVARN = SmokingBayBlock(
    id="lord_travvarn",
    srd_ref="Knight",
    page=299,
    size="medium",
    creature_type="humanoid",
    armor_class=18,
    hp=112,
    hit_dice="15d8 + 45",
    speed_feet=30,
    scores=(18, 12, 16, 12, 13, 15),
    saves=dict(STR=7, DEX=1, CON=6, INT=1, WIS=4, CHA=5),
    initiative=1,
    skills=dict(athletics=7, intimidation=5, perception=4),
    gear=("plate_armor", "greatsword", "heavy_crossbow"),
    passive_perception=14,
    languages=("common", "draconic"),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    parry_ac_bonus=3,
    indomitable_per_day=1,
    attacks=(
        Attack(
            "sarrath_blade",
            "Sarrath Longsword",
            "melee",
            7,
            2,
            8,
            4,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 6, 0, "fire"),
        ),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            4,
            1,
            10,
            1,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
        ),
    ),
    multiattack=("sarrath_blade", "sarrath_blade"),
    traits=("parry", "indomitable"),
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Knight (p. 299) / Gladiator (p. 286) for Lord Travvarn Ftr7 of Sarrath (RTF L404).",
    source_anchor="blackmarsh.hex.2618 (RTF L404)",
)

ARCHON_DEVERS = SmokingBayBlock(
    id="archon_devers",
    srd_ref="Priest",
    page=313,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=65,
    hit_dice="10d8 + 20",
    speed_feet=30,
    scores=(16, 10, 14, 13, 17, 14),
    saves=dict(STR=3, DEX=0, CON=2, INT=1, WIS=5, CHA=4),
    initiative=0,
    skills=dict(insight=5, intimidation=4, perception=5, religion=5),
    gear=("breastplate", "mace", "holy_symbol"),
    passive_perception=15,
    languages=("common", "draconic"),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    attacks=(
        Attack(
            "mace",
            "Dragon-Headed Mace",
            "melee",
            5,
            1,
            8,
            3,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(2, 4, 0, "radiant"),
        ),
        Attack(
            "radiant_flame",
            "Flame of Sarrath",
            "ranged_spell",
            5,
            2,
            6,
            3,
            "radiant",
            reach_feet=0,
            range_feet=60,
            long_range_feet=60,
        ),
    ),
    multiattack=("mace", "radiant_flame"),
    spellcasting=Spellcasting(
        ability="wisdom",
        save_dc=13,
        attack_bonus=5,
        at_will=("light", "thaumaturgy"),
        per_day={"command": 2, "hold_person": 1, "spirit_guardians": 1},
    ),
    traits=("spellcasting",),
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Priest (p. 313) scaled to Clr5 Archon Devers of Sarrath (RTF L404).",
    source_anchor="blackmarsh.hex.2618 (RTF L404)",
)

CRYSTALLINE_SKELETON_PARTIAL = SmokingBayBlock(
    id="crystalline_skeleton_partial",
    srd_ref="Stone Golem",
    page=327,
    size="huge",
    creature_type="construct",
    armor_class=16,
    hp=145,
    hit_dice="15d12 + 45",
    speed_feet=25,
    swim_feet=25,
    footprint_squares=3,
    scores=(20, 9, 17, 3, 10, 1),
    saves=dict(STR=5, DEX=-1, CON=3, INT=-4, WIS=0, CHA=-5),
    initiative=1,
    damage_vulnerabilities=("bludgeoning",),
    damage_immunities=("poison", "psychic"),
    condition_immunities=(
        "charmed",
        "exhaustion",
        "frightened",
        "paralyzed",
        "petrified",
        "poisoned",
    ),
    darkvision_feet=120,
    passive_perception=10,
    cr="8",
    xp=3900,
    proficiency_bonus=3,
    water_breathing=True,
    magic_resistance=True,
    attacks=(
        Attack(
            "crystal_slam",
            "Crystalline Slam",
            "melee",
            8,
            2,
            8,
            5,
            "bludgeoning",
            reach_feet=10,
            rider=Rider(1, 8, 0, "force"),
        ),
        Attack(
            "prism_bolt",
            "Prismatic Viz Bolt",
            "ranged_spell",
            8,
            3,
            10,
            0,
            "force",
            reach_feet=0,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("crystal_slam", "crystal_slam"),
    traits=("immutable_form", "magic_resistance", "crystalline_lattice"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "Explicitly labeled adaptation (SOURCE_REVIEW.md L78): Stone Golem (p. 327) + "
        "Skeleton Bludgeoning Vulnerability (p. 322) for partially assembled 2714 skeleton (RTF L414)."
    ),
    source_anchor="blackmarsh.hex.2714 (RTF L414)",
)

CRYSTALLINE_SKELETON_COLOSSUS = SmokingBayBlock(
    id="crystalline_skeleton_colossus",
    srd_ref="Stone Golem",
    page=327,
    size="huge",
    creature_type="construct",
    armor_class=18,
    hp=225,
    hit_dice="21d12 + 84",
    speed_feet=30,
    swim_feet=30,
    footprint_squares=3,
    scores=(22, 9, 20, 4, 11, 1),
    saves=dict(STR=6, DEX=-1, CON=5, INT=-3, WIS=0, CHA=-5),
    initiative=3,
    damage_vulnerabilities=("bludgeoning",),
    damage_immunities=("poison", "psychic"),
    condition_immunities=(
        "charmed",
        "exhaustion",
        "frightened",
        "paralyzed",
        "petrified",
        "poisoned",
    ),
    darkvision_feet=120,
    passive_perception=10,
    cr="11",
    xp=7200,
    proficiency_bonus=4,
    water_breathing=True,
    magic_resistance=True,
    attacks=(
        Attack(
            "crystal_slam",
            "Colossal Crystal Slam",
            "melee",
            10,
            2,
            10,
            6,
            "bludgeoning",
            reach_feet=10,
            rider=Rider(2, 8, 0, "force"),
        ),
        Attack(
            "prism_bolt",
            "Prismatic Viz Bolt",
            "ranged_spell",
            9,
            4,
            10,
            0,
            "force",
            reach_feet=0,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("crystal_slam", "crystal_slam"),
    traits=("immutable_form", "magic_resistance", "golem_slow", "crystalline_lattice"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "Explicitly labeled adaptation (SOURCE_REVIEW.md L78): Stone Golem (p. 327) + "
        "Skeleton Bludgeoning Vulnerability (p. 322) for fully rebuilt 2714 colossus (RTF L414)."
    ),
    source_anchor="blackmarsh.hex.2714 (RTF L414)",
)


SMOKING_BAY_EXACT_BLOCKS: dict[str, SmokingBayBlock] = {
    b.id: b
    for b in (
        WATER_ELEMENTAL,
        DRAGON_TURTLE,
        MERFOLK_SKIRMISHER,
        MERROW,
        REEF_SHARK,
        HUNTER_SHARK,
        GIANT_SHARK,
        GIANT_OCTOPUS,
        PLESIOSAURUS,
        CHUUL,
        HARPY,
        ARCHMAGE,
        STONE_GOLEM,
    )
}

SMOKING_BAY_X1_BLOCKS: dict[str, SmokingBayBlock] = {
    b.id: b
    for b in (
        MAELSTROM_WATER_ELEMENTAL,
        GIANT_SEA_SERPENT,
        KING_NEPTAR,
        SMOKING_BAY_MERMAID,
        AZURE_KING,
        SAPPHIRE_ENCHANTRESS,
        LORD_TRAVVARN,
        ARCHON_DEVERS,
        CRYSTALLINE_SKELETON_PARTIAL,
        CRYSTALLINE_SKELETON_COLOSSUS,
    )
}

SMOKING_BAY_BY_ID: dict[str, SmokingBayBlock] = {
    **SMOKING_BAY_EXACT_BLOCKS,
    **SMOKING_BAY_X1_BLOCKS,
}

# Verified synced stand-in sprite kinds for initial live playable rendering
# (zero edits to assets_index.json; dedicated sprite packages queued in ART_SPECS.md).
SMOKING_BAY_STANDIN_KINDS: dict[str, str] = {
    "water_elemental": "water_elemental",
    "maelstrom_water_elemental": "water_elemental",
    "dragon_turtle": "dragon_turtle",
    "giant_sea_serpent": "giant_sea_serpent",
    "merfolk_skirmisher": "vasan_huscarl",
    "merrow": "troll",
    "reef_shark": "giant_crab",
    "hunter_shark": "giant_crab",
    "giant_shark": "hydra",
    "giant_octopus": "black_pudding",
    "plesiosaurus": "hydra",
    "chuul": "giant_crab",
    "harpy": "specter",
    "archmage": "elf_mage",
    "stone_golem": "awakened_tree_natural",
    "king_neptar": "vasan_huscarl",
    "smoking_bay_mermaid": "coven_warlock",
    "azure_king": "azure_king",
    "sapphire_enchantress": "sapphire_enchantress",
    "lord_travvarn": "vasan_berserker",
    "archon_devers": "cleric",
    "crystalline_skeleton_partial": "crystalline_skeleton",
    "crystalline_skeleton_colossus": "crystalline_skeleton",
}


def resolve_smoking_bay_creature(creature_id: str) -> SmokingBayBlock:
    block = SMOKING_BAY_BY_ID.get(creature_id)
    if block is None:
        raise KeyError(f"Unknown Smoking Bay creature id: {creature_id}")
    return block


def apply_smoking_bay_block(unit, block: SmokingBayBlock) -> None:
    """Apply a SmokingBayBlock onto a Unit cleanly, setting Swim/Amphibious/Footprint."""
    apply_block(unit, block)
    unit.damage_resistances = list(block.damage_resistances)
    unit.damage_immunities = list(block.damage_immunities)
    unit.damage_vulnerabilities = list(block.damage_vulnerabilities)
    unit.condition_immunities = list(block.condition_immunities)
    unit.darkvision_feet = max(unit.darkvision_feet, block.darkvision_feet)
    if block.blindsight_feet > 0 and "blindsight" not in unit.senses:
        unit.senses.append("blindsight")
    unit.footprint_w = block.footprint_squares
    unit.footprint_h = block.footprint_squares
    set_underwater_meta(
        unit,
        swim_feet=block.swim_feet,
        amphibious=block.amphibious,
        water_breathing=block.water_breathing,
        bypasses_underwater_fire_resistance=block.bypasses_underwater_fire_resistance,
    )
    if block.amphibious and "amphibious" not in unit.conditions:
        unit.conditions.append("amphibious")
    if block.water_breathing and "water_breathing" not in unit.conditions:
        unit.conditions.append("water_breathing")
    return unit


# ---------------------------------------------------------------------------
# Pure SRD 5.2 Aquatic & Elemental Trait Resolvers
# ---------------------------------------------------------------------------

def blood_frenzy_active(attacker, defender) -> bool:
    """SRD 5.2 Hunter Shark (p. 353) / Giant Shark (p. 350): Advantage vs damaged targets."""
    if not getattr(attacker, "stat_block", None):
        return False
    blk = SMOKING_BAY_BY_ID.get(attacker.stat_block)
    if blk is None or not blk.blood_frenzy:
        return False
    return int(defender.hp) < int(defender.hp_max)


def apply_water_elemental_freeze(unit, damage_type: str, amount: int) -> bool:
    """SRD 5.2 Water Elemental -> Freeze (p. 334): Cold damage reduces Speed by 20 ft."""
    if amount <= 0 or str(damage_type).lower() != "cold":
        return False
    blk = SMOKING_BAY_BY_ID.get(getattr(unit, "stat_block", "") or "")
    if blk is None or not blk.freeze_on_cold:
        return False
    if "frozen_slow" not in unit.conditions:
        unit.conditions.append("frozen_slow")
    unit.spell_modifiers[FREEZE_META_KEY] = {"speed_penalty_feet": 20, "turns": 1}
    unit.speed_feet = max(0, unit.speed_feet - 20)
    return True


def tick_water_elemental_freeze_end_of_turn(unit) -> bool:
    """Expire Water Elemental Freeze penalty at the end of its next turn (p. 334)."""
    meta = unit.spell_modifiers.get(FREEZE_META_KEY)
    if not isinstance(meta, dict):
        return False
    penalty = int(meta.get("speed_penalty_feet", 20))
    unit.speed_feet += penalty
    unit.spell_modifiers.pop(FREEZE_META_KEY, None)
    unit.conditions = [c for c in unit.conditions if c != "frozen_slow"]
    return True


def resolve_whelm_save(
    elemental,
    target,
    dice: Dice,
    *,
    spec: WhelmSpec | None = None,
) -> dict[str, Any]:
    """Resolve SRD 5.2 Water Elemental -> Whelm (p. 334) on one target."""
    blk = SMOKING_BAY_BY_ID.get(getattr(elemental, "stat_block", "") or "")
    whelm = spec or (blk.whelm if blk is not None else None) or WhelmSpec()
    str_save = ability_modifier(target.strength)
    pb = int(getattr(target, "proficiency_bonus", 2) or 2)
    if "STR" in getattr(target, "save_proficiencies", ()):
        str_save += pb
    roll = dice.d20()
    total = roll + str_save
    saved = total >= whelm.save_dc
    raw_dmg = dice.roll(whelm.damage_dice, whelm.damage_die) + whelm.damage_flat
    dmg = raw_dmg // 2 if saved else raw_dmg

    grappled = False
    suffocating = False
    if not saved and getattr(target, "size", "medium") in {"tiny", "small", "medium", "large"}:
        if "grappled" not in target.condition_immunities:
            grappled = True
            for cond in ("grappled", "restrained", "whelmed"):
                if cond not in target.conditions:
                    target.conditions.append(cond)
            target.spell_modifiers[WHELM_META_KEY] = {
                "source_id": elemental.id,
                "escape_dc": whelm.escape_dc,
                "ongoing_dice": whelm.ongoing_dice,
                "ongoing_die": whelm.ongoing_die,
            }
            suffocating = not can_breathe_underwater(target)
            if suffocating:
                set_underwater_meta(target, choking=True)
    return {
        "roll": roll,
        "total": total,
        "save_dc": whelm.save_dc,
        "saved": saved,
        "damage": dmg,
        "grappled": grappled,
        "suffocating": suffocating,
    }


def resolve_whelm_ongoing_damage(target, dice: Dice) -> int:
    """Start-of-elemental-turn 2d8 (or 3d8 elder) Bludgeoning to Whelmed creature."""
    meta = target.spell_modifiers.get(WHELM_META_KEY)
    if not isinstance(meta, dict):
        return 0
    return dice.roll(int(meta.get("ongoing_dice", 2)), int(meta.get("ongoing_die", 8)))


def release_whelm(target) -> None:
    """Release a target from Water Elemental Whelm."""
    target.spell_modifiers.pop(WHELM_META_KEY, None)
    target.conditions = [
        c for c in target.conditions if c not in {"grappled", "restrained", "whelmed"}
    ]
    meta = underwater_meta(target)
    if meta.get("choking") and can_breathe_underwater(target):
        set_underwater_meta(target, choking=False)


def resolve_steam_breath(
    dragon_turtle,
    targets: list[Any],
    dice: Dice,
    *,
    underwater: bool = True,
) -> list[dict[str, Any]]:
    """SRD 5.2 Dragon Turtle -> Steam Breath (p. 278): CON DC 19, 16d6 Fire.

    Explicitly notes: *"Being underwater doesn't grant Resistance to this Fire damage."*
    """
    blk = SMOKING_BAY_BY_ID.get(getattr(dragon_turtle, "stat_block", "") or "")
    spec = (blk.steam_breath if blk is not None else None) or SteamBreathSpec()
    base_damage = dice.roll(spec.damage_dice, spec.damage_die)
    results: list[dict[str, Any]] = []
    for target in targets:
        con_mod = ability_modifier(target.constitution)
        pb = int(getattr(target, "proficiency_bonus", 2) or 2)
        if "CON" in getattr(target, "save_proficiencies", ()):
            con_mod += pb
        roll = dice.d20()
        total = roll + con_mod
        saved = total >= spec.save_dc
        dmg = base_damage // 2 if saved else base_damage
        # Native Fire Resistance still applies (e.g. Draconic Sorcerer / Tiefling),
        # but underwater does NOT grant Fire Resistance!
        uw_res = underwater_fire_resistance(
            underwater=underwater,
            damage_type="fire",
            bypass_underwater_fire_resistance=spec.bypasses_underwater_fire_resistance,
        )
        has_native_fire_res = "fire" in getattr(target, "damage_resistances", ())
        has_fire_imm = "fire" in getattr(target, "damage_immunities", ())
        if has_fire_imm:
            dmg = 0
        elif has_native_fire_res or uw_res:
            dmg //= 2
        results.append(
            {
                "unit_id": target.id,
                "roll": roll,
                "total": total,
                "save_dc": spec.save_dc,
                "saved": saved,
                "damage": dmg,
                "underwater_resistance_bypassed": spec.bypasses_underwater_fire_resistance,
            }
        )
    return results


def resolve_luring_song_save(singer, target, dice: Dice) -> dict[str, Any]:
    """SRD 5.2 Harpy / 2114 Mermaid Luring Song (p. 294): WIS save or Charmed."""
    blk = SMOKING_BAY_BY_ID.get(getattr(singer, "stat_block", "") or "")
    spec = (blk.luring_song if blk is not None else None) or LuringSongSpec()
    wis_mod = ability_modifier(target.wisdom)
    pb = int(getattr(target, "proficiency_bonus", 2) or 2)
    if "WIS" in getattr(target, "save_proficiencies", ()):
        wis_mod += pb
    roll = dice.d20()
    total = roll + wis_mod
    immune = "charmed" in getattr(target, "condition_immunities", ())
    saved = immune or total >= spec.save_dc
    if not saved and "charmed" not in target.conditions:
        target.conditions.append("charmed")
    return {
        "unit_id": target.id,
        "roll": roll,
        "total": total,
        "save_dc": spec.save_dc,
        "saved": saved,
        "charmed": not saved,
    }


def resolve_smoking_bay_parry(defender, incoming_roll_total: int) -> tuple[bool, int]:
    """SRD 5.2 Parry reaction for Azure King / King Neptar / Lord Travvarn."""
    if not defender.reaction_available or defender.hp <= 0 or defender.dead:
        return False, 0
    blk = SMOKING_BAY_BY_ID.get(getattr(defender, "stat_block", "") or "")
    bonus = int(getattr(blk, "parry_ac_bonus", 0) or 0)
    if bonus <= 0:
        return False, 0
    if defender.armor_class <= incoming_roll_total < defender.armor_class + bonus:
        defender.reaction_available = False
        return True, bonus
    return False, 0
