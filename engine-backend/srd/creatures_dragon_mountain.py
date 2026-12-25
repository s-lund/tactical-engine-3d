"""Exact SRD 5.2 stat blocks & X1 adaptations for Blackmarsh — Dragon Alliances & the Mountain (L10–12).

Every numeric value for unmodified SRD 5.2 blocks is transcribed verbatim from
``rules/SRD_CC_v5.2.pdf`` (CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Monsters -> Red Dragons (pp. 315–316):
  * ``Red Dragon Wyrmling`` (CR 4, Medium 1×1, AC 17, HP 75, Fire Breath DC 13 7d6)
  * ``Young Red Dragon`` (CR 10, Large 2×2, AC 18, HP 178, Fire Breath DC 17 16d6, 3× Rend)
  * ``Adult Red Dragon`` (CR 17, Huge 3×3, AC 19, HP 256, Legendary Resistance 3/4,
    Fire Breath DC 21 17d6, 3× Rend / Scorching Ray, Legendary Actions 3/4) — **Dakack** (2105)
  * ``Ancient Red Dragon`` (CR 24, Gargantuan 4×4, AC 22, HP 507, Legendary Resistance 4/5,
    Fire Breath DC 24 26d6, 3× Rend / Scorching Ray L3, Legendary Actions 3/4) — **Scytheback** (2105)
- Monsters -> Gargoyle (p. 283): CR 2, Medium Elemental, AC 15, HP 67, Fly 60, Flyby, 2× Claw.
- Monsters -> Manticore (p. 303): CR 3, Large 2×2 Monstrosity, AC 14, HP 68, Fly 50, 3× Rend/Tail Spike.
- Monsters -> Chimera (p. 270): CR 6, Large 2×2 Monstrosity, AC 14, HP 114, Fly 60,
  Ram (Prone) + Bite (Adv 4d6+4) + Claw / Fire Breath (DC 15, 15-ft Cone, 7d8 Fire).
- Monsters -> Wyvern (p. 340): CR 6, Large 2×2 Dragon, AC 14, HP 127, Fly 80,
  Bite + Sting (2d6+4 Piercing + 7d6 Poison + Poisoned until start of next turn).
- Monsters -> Pegasus (p. 310): CR 2, Large 2×2 Celestial, AC 12, HP 59, Fly 90, Hooves.
- Monsters -> Dryad (p. 279): CR 1, Medium Fey, AC 16, HP 22, Magic Resistance, Charm Monster DC 14.
- Monsters -> Mages -> Archmage (p. 302): CR 12, Medium Humanoid (Wizard), AC 17, HP 170,
  Magic Resistance, 4× Arcane Burst (+9, 4d10+5 Force), Protective Magic 3/Day (Shield/Counterspell),
  Misty Step 3/Day.
- Monsters -> Shield Guardian (p. 320): CR 7, Large 2×2 Construct, AC 17, HP 142,
  Bound (half damage transfer within 60 ft), Regeneration (+10 HP/turn), 2× Fist, Protection (+5 AC).

X1-documented named adaptations (explicitly marked ``is_x1_adaptation=True``;
``docs/adventures/blackmarsh/dragon_mountain/GRILL_DECISIONS.md``):
- ``wizard_of_the_isle`` (1309 Mu18 guardian, RTF L314–316): exact unmodified Archmage (p. 302)
  carrying Cee-Three's binding amulet.
- ``cee_three`` (1309 golden mechanical servant, RTF L316): exact Shield Guardian (p. 320)
  with articulate Common speech and bound master link to ``wizard_of_the_isle``.
- ``naomi_sorceress`` (1307 Sorceress Naomi Mu9, RTF L310): CR 8 arcane caster bridged
  strictly between Mage (CR 6, p. 302) and Archmage (CR 12, p. 302).

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.dice import Dice, ability_modifier
from srd.monsters import Attack, Rider, Spellcasting, StatBlock, apply_block


@dataclass(frozen=True)
class FireBreathSpec:
    """SRD 5.2 Cone Fire Breath (Recharge 5–6), pp. 270, 315–316, rules/SRD_CC_v5.2.pdf."""

    save_dc: int
    cone_feet: int
    damage_dice: int
    damage_die: int
    damage_type: str = "fire"
    recharge_min: int = 5


@dataclass(frozen=True)
class LegendaryProfile:
    """SRD 5.2 Legendary Resistance & Legendary Actions (pp. 315–316, rules/SRD_CC_v5.2.pdf)."""

    resistance_uses: int
    resistance_uses_lair: int
    action_uses: int = 3
    action_uses_lair: int = 4
    command_dc: int = 20
    scorching_ray_bonus: int = 12
    scorching_ray_rays: int = 3
    pounce_attack_id: str = "rend"


@dataclass(frozen=True)
class WyvernStingSpec:
    """SRD 5.2 Wyvern Sting rider (p. 340, rules/SRD_CC_v5.2.pdf)."""

    attack_id: str = "sting"
    condition: str = "poisoned"


@dataclass(frozen=True)
class ShieldGuardianSpec:
    """SRD 5.2 Shield Guardian Bound, Regeneration, Protection (p. 320, rules/SRD_CC_v5.2.pdf)."""

    bound_range_feet: int = 60
    regeneration_hp: int = 10
    protection_ac_bonus: int = 5
    protection_range_feet: int = 5


@dataclass(frozen=True)
class DragonMountainBlock(StatBlock):
    """Exact SRD 5.2 or X1-documented creature block for Dragon Alliances & the Mountain."""

    damage_resistances: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    fly_feet: int = 0
    climb_feet: int = 0
    blindsight_feet: int = 0
    darkvision_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    flyby: bool = False
    hover: bool = False
    magic_resistance: bool = False
    protective_magic_uses: int = 0
    fire_breath: FireBreathSpec | None = None
    legendary: LegendaryProfile | None = None
    wyvern_sting: WyvernStingSpec | None = None
    ram_prone_max_sizes: tuple[str, ...] = ()
    chimera_adv_bite_extra_dice: int = 0
    shield_guardian: ShieldGuardianSpec | None = None
    charm_monster_dc: int = 0
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

RED_DRAGON_WYRMLING = DragonMountainBlock(
    id="red_dragon_wyrmling",
    srd_ref="Red Dragon Wyrmling",
    page=315,
    size="medium",
    creature_type="dragon",
    armor_class=17,
    hp=75,
    hit_dice="10d8 + 30",
    speed_feet=30,
    climb_feet=30,
    fly_feet=60,
    footprint_squares=1,
    scores=(19, 10, 17, 12, 11, 15),
    saves=dict(STR=4, DEX=2, CON=3, INT=1, WIS=2, CHA=2),
    initiative=2,
    skills=dict(perception=4, stealth=2),
    damage_immunities=("fire",),
    blindsight_feet=10,
    darkvision_feet=60,
    passive_perception=14,
    languages=("draconic",),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    attacks=(
        Attack(
            "rend",
            "Rend",
            "melee",
            6,
            1,
            10,
            4,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 6, 0, "fire"),
        ),
    ),
    multiattack=("rend", "rend"),
    traits=("fire_breath",),
    fire_breath=FireBreathSpec(save_dc=13, cone_feet=15, damage_dice=7, damage_die=6),
    is_x1_adaptation=False,
    source_anchor="SRD 5.2 Red Dragons (p. 315)",
)

YOUNG_RED_DRAGON = DragonMountainBlock(
    id="young_red_dragon",
    srd_ref="Young Red Dragon",
    page=315,
    size="large",
    creature_type="dragon",
    armor_class=18,
    hp=178,
    hit_dice="17d10 + 85",
    speed_feet=40,
    climb_feet=40,
    fly_feet=80,
    footprint_squares=2,
    scores=(23, 10, 21, 14, 11, 19),
    saves=dict(STR=6, DEX=4, CON=5, INT=2, WIS=4, CHA=4),
    initiative=4,
    skills=dict(perception=8, stealth=4),
    damage_immunities=("fire",),
    blindsight_feet=30,
    darkvision_feet=120,
    passive_perception=18,
    languages=("common", "draconic"),
    cr="10",
    xp=5900,
    proficiency_bonus=4,
    attacks=(
        Attack(
            "rend",
            "Rend",
            "melee",
            10,
            2,
            6,
            6,
            "slashing",
            reach_feet=10,
            rider=Rider(1, 6, 0, "fire"),
        ),
    ),
    multiattack=("rend", "rend", "rend"),
    traits=("fire_breath",),
    fire_breath=FireBreathSpec(save_dc=17, cone_feet=30, damage_dice=16, damage_die=6),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2105 sub-adult young (RTF L369); 1706 fallen sibling (L347)",
)

ADULT_RED_DRAGON = DragonMountainBlock(
    id="adult_red_dragon",
    srd_ref="Adult Red Dragon",
    page=315,  # Spans pp. 315-316 in rules/SRD_CC_v5.2.pdf
    size="huge",
    creature_type="dragon",
    armor_class=19,
    hp=256,
    hit_dice="19d12 + 133",
    speed_feet=40,
    climb_feet=40,
    fly_feet=80,
    footprint_squares=3,
    scores=(27, 10, 25, 16, 13, 23),
    saves=dict(STR=8, DEX=6, CON=7, INT=3, WIS=7, CHA=6),
    initiative=12,
    skills=dict(perception=13, stealth=6),
    damage_immunities=("fire",),
    blindsight_feet=60,
    darkvision_feet=120,
    passive_perception=23,
    languages=("common", "draconic"),
    cr="17",
    xp=18000,
    proficiency_bonus=6,
    attacks=(
        Attack(
            "rend",
            "Rend",
            "melee",
            14,
            1,
            10,
            8,
            "slashing",
            reach_feet=10,
            rider=Rider(2, 4, 0, "fire"),
        ),
        Attack(
            "scorching_ray",
            "Scorching Ray",
            "ranged_spell",
            12,
            6,
            6,
            0,
            "fire",
            reach_feet=0,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("rend", "rend", "rend"),
    spellcasting=Spellcasting(
        ability="charisma",
        save_dc=20,
        attack_bonus=12,
        at_will=("command", "detect_magic", "scorching_ray"),
        per_day={"fireball": 1},
    ),
    traits=("legendary_resistance", "fire_breath", "legendary_actions"),
    fire_breath=FireBreathSpec(save_dc=21, cone_feet=60, damage_dice=17, damage_die=6),
    legendary=LegendaryProfile(
        resistance_uses=3,
        resistance_uses_lair=4,
        action_uses=3,
        action_uses_lair=4,
        command_dc=20,
        scorching_ray_bonus=12,
        scorching_ray_rays=3,
        pounce_attack_id="rend",
    ),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2105 Dakack, adult red dragon mate (RTF L369)",
)

ANCIENT_RED_DRAGON = DragonMountainBlock(
    id="ancient_red_dragon",
    srd_ref="Ancient Red Dragon",
    page=316,
    size="gargantuan",
    creature_type="dragon",
    armor_class=22,
    hp=507,
    hit_dice="26d20 + 234",
    speed_feet=40,
    climb_feet=40,
    fly_feet=80,
    footprint_squares=4,
    scores=(30, 10, 29, 18, 15, 27),
    saves=dict(STR=10, DEX=7, CON=9, INT=4, WIS=9, CHA=8),
    initiative=14,
    skills=dict(perception=16, stealth=7),
    damage_immunities=("fire",),
    blindsight_feet=60,
    darkvision_feet=120,
    passive_perception=26,
    languages=("common", "draconic"),
    cr="24",
    xp=62000,
    proficiency_bonus=7,
    attacks=(
        Attack(
            "rend",
            "Rend",
            "melee",
            17,
            2,
            8,
            10,
            "slashing",
            reach_feet=15,
            rider=Rider(3, 6, 0, "fire"),
        ),
        Attack(
            "scorching_ray",
            "Scorching Ray (L3)",
            "ranged_spell",
            15,
            8,
            6,
            0,
            "fire",
            reach_feet=0,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("rend", "rend", "rend"),
    spellcasting=Spellcasting(
        ability="charisma",
        save_dc=23,
        attack_bonus=15,
        at_will=("command", "detect_magic", "scorching_ray"),
        per_day={"fireball": 1, "scrying": 1},
    ),
    traits=("legendary_resistance", "fire_breath", "legendary_actions"),
    fire_breath=FireBreathSpec(save_dc=24, cone_feet=90, damage_dice=26, damage_die=6),
    legendary=LegendaryProfile(
        resistance_uses=4,
        resistance_uses_lair=5,
        action_uses=3,
        action_uses_lair=4,
        command_dc=23,
        scorching_ray_bonus=15,
        scorching_ray_rays=4,
        pounce_attack_id="rend",
    ),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2105 Scytheback, very old red dragon (RTF L367)",
)

GARGOYLE = DragonMountainBlock(
    id="gargoyle",
    srd_ref="Gargoyle",
    page=283,
    size="medium",
    creature_type="elemental",
    armor_class=15,
    hp=67,
    hit_dice="9d8 + 27",
    speed_feet=30,
    fly_feet=60,
    footprint_squares=1,
    scores=(15, 11, 16, 6, 11, 7),
    saves=dict(STR=2, DEX=0, CON=3, INT=-2, WIS=0, CHA=-2),
    initiative=2,
    skills=dict(stealth=4),
    damage_immunities=("poison",),
    condition_immunities=("exhaustion", "petrified", "poisoned"),
    darkvision_feet=60,
    passive_perception=10,
    languages=("primordial_terran",),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    attacks=(Attack("claw", "Claw", "melee", 4, 2, 4, 2, "slashing", reach_feet=5),),
    multiattack=("claw", "claw"),
    traits=("flyby",),
    flyby=True,
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1309 Mountain That Fell slope flyers (RTF L312)",
)

MANTICORE = DragonMountainBlock(
    id="manticore",
    srd_ref="Manticore",
    page=303,
    size="large",
    creature_type="monstrosity",
    armor_class=14,
    hp=68,
    hit_dice="8d10 + 24",
    speed_feet=30,
    fly_feet=50,
    footprint_squares=2,
    scores=(17, 16, 17, 7, 12, 8),
    saves=dict(STR=3, DEX=3, CON=3, INT=-2, WIS=1, CHA=-1),
    initiative=3,
    darkvision_feet=60,
    passive_perception=11,
    languages=("common",),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    attacks=(
        Attack("rend", "Rend", "melee", 5, 1, 8, 3, "slashing", reach_feet=5),
        Attack(
            "tail_spike",
            "Tail Spike",
            "ranged_weapon",
            5,
            1,
            8,
            3,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=200,
        ),
    ),
    multiattack=("rend", "rend", "rend"),
    traits=("tail_spike_volley",),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1309 Mountain That Fell slope flyers (RTF L312); 1902 ash ruins",
)

CHIMERA = DragonMountainBlock(
    id="chimera",
    srd_ref="Chimera",
    page=270,
    size="large",
    creature_type="monstrosity",
    armor_class=14,
    hp=114,
    hit_dice="12d10 + 48",
    speed_feet=30,
    fly_feet=60,
    footprint_squares=2,
    scores=(19, 11, 19, 3, 14, 10),
    saves=dict(STR=4, DEX=0, CON=4, INT=-4, WIS=2, CHA=0),
    initiative=0,
    skills=dict(perception=8),
    darkvision_feet=60,
    passive_perception=18,
    languages=("draconic",),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    attacks=(
        Attack("ram", "Ram", "melee", 7, 1, 12, 4, "bludgeoning", reach_feet=5),
        Attack("bite", "Bite", "melee", 7, 2, 6, 4, "piercing", reach_feet=5),
        Attack("claw", "Claw", "melee", 7, 1, 6, 4, "slashing", reach_feet=5),
    ),
    multiattack=("ram", "bite", "claw"),
    traits=("ram_prone", "fire_breath"),
    fire_breath=FireBreathSpec(save_dc=15, cone_feet=15, damage_dice=7, damage_die=8),
    ram_prone_max_sizes=("tiny", "small", "medium"),
    chimera_adv_bite_extra_dice=2,
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1309 Mountain That Fell slope flyers (RTF L312)",
)

WYVERN = DragonMountainBlock(
    id="wyvern",
    srd_ref="Wyvern",
    page=340,
    size="large",
    creature_type="dragon",
    armor_class=14,
    hp=127,
    hit_dice="15d10 + 45",
    speed_feet=30,
    fly_feet=80,
    footprint_squares=2,
    scores=(19, 10, 16, 5, 12, 6),
    saves=dict(STR=4, DEX=0, CON=3, INT=-3, WIS=1, CHA=-2),
    initiative=0,
    skills=dict(perception=4),
    darkvision_feet=120,
    passive_perception=14,
    languages=(),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    attacks=(
        Attack("bite", "Bite", "melee", 7, 2, 8, 4, "piercing", reach_feet=5),
        Attack(
            "sting",
            "Sting",
            "melee",
            7,
            2,
            6,
            4,
            "piercing",
            reach_feet=10,
            rider=Rider(7, 6, 0, "poison"),
        ),
    ),
    multiattack=("bite", "sting"),
    traits=("wyvern_sting",),
    wyvern_sting=WyvernStingSpec(attack_id="sting", condition="poisoned"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1309 slope flyers (RTF L312); 1902 abandoned silver mines",
)

PEGASUS = DragonMountainBlock(
    id="pegasus",
    srd_ref="Pegasus",
    page=310,
    size="large",
    creature_type="celestial",
    armor_class=12,
    hp=59,
    hit_dice="7d10 + 21",
    speed_feet=60,
    fly_feet=90,
    footprint_squares=2,
    scores=(18, 15, 16, 10, 15, 13),
    saves=dict(STR=4, DEX=4, CON=5, INT=0, WIS=4, CHA=3),
    initiative=2,
    skills=dict(perception=6),
    passive_perception=16,
    languages=("celestial", "common", "elvish", "sylvan"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    attacks=(
        Attack(
            "hooves",
            "Hooves",
            "melee",
            6,
            1,
            6,
            4,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(2, 4, 0, "radiant"),
        ),
    ),
    multiattack=("hooves",),
    traits=("celestial_steed",),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1309 Mountain That Fell slope flyers (RTF L312)",
)

DRYAD = DragonMountainBlock(
    id="dryad",
    srd_ref="Dryad",
    page=279,
    size="medium",
    creature_type="fey",
    armor_class=16,
    hp=22,
    hit_dice="5d8",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 12, 11, 14, 15, 18),
    saves=dict(STR=0, DEX=1, CON=0, INT=2, WIS=2, CHA=4),
    initiative=1,
    skills=dict(perception=4, stealth=5),
    darkvision_feet=60,
    passive_perception=14,
    languages=("elvish", "sylvan"),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    magic_resistance=True,
    charm_monster_dc=14,
    attacks=(
        Attack("vine_lash", "Vine Lash", "melee", 6, 1, 8, 4, "slashing", reach_feet=10),
        Attack(
            "thorn_burst",
            "Thorn Burst",
            "ranged_spell",
            6,
            1,
            6,
            4,
            "piercing",
            reach_feet=0,
            range_feet=60,
            long_range_feet=60,
        ),
    ),
    multiattack=("vine_lash",),
    spellcasting=Spellcasting(
        ability="charisma",
        save_dc=14,
        attack_bonus=6,
        at_will=("animal_friendship", "charm_monster", "druidcraft"),
        per_day={"entangle": 1, "pass_without_trace": 1},
    ),
    traits=("magic_resistance", "tree_stride", "charm_monster"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1307 Naomi's Island dryads (RTF L310–311)",
)

SHIELD_GUARDIAN = DragonMountainBlock(
    id="shield_guardian",
    srd_ref="Shield Guardian",
    page=320,
    size="large",
    creature_type="construct",
    armor_class=17,
    hp=142,
    hit_dice="15d10 + 60",
    speed_feet=30,
    footprint_squares=2,
    scores=(18, 8, 18, 7, 10, 3),
    saves=dict(STR=4, DEX=-1, CON=4, INT=-2, WIS=0, CHA=-4),
    initiative=-1,
    damage_immunities=("poison",),
    condition_immunities=("charmed", "exhaustion", "frightened", "paralyzed", "petrified", "poisoned"),
    blindsight_feet=10,
    darkvision_feet=60,
    passive_perception=10,
    languages=("common",),
    cr="7",
    xp=2900,
    proficiency_bonus=3,
    attacks=(
        Attack(
            "fist",
            "Fist",
            "melee",
            7,
            2,
            6,
            4,
            "bludgeoning",
            reach_feet=10,
            rider=Rider(2, 6, 0, "force"),
        ),
    ),
    multiattack=("fist", "fist"),
    traits=("bound", "regeneration", "protection"),
    shield_guardian=ShieldGuardianSpec(
        bound_range_feet=60,
        regeneration_hp=10,
        protection_ac_bonus=5,
        protection_range_feet=5,
    ),
    is_x1_adaptation=False,
    source_anchor="SRD 5.2 Shield Guardian (p. 320); template for 1309 Cee-Three",
)

DM_ARCHMAGE = DragonMountainBlock(
    id="dm_archmage",
    srd_ref="Archmage",
    page=302,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=170,
    hit_dice="31d8 + 31",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 14, 12, 20, 15, 16),
    saves=dict(STR=0, DEX=2, CON=1, INT=9, WIS=6, CHA=3),
    initiative=7,
    skills=dict(arcana=13, history=9, perception=6),
    damage_immunities=("psychic",),
    condition_immunities=("charmed",),
    passive_perception=16,
    languages=("common", "draconic", "elvish", "primordial", "sylvan", "celestial"),
    cr="12",
    xp=8000,
    proficiency_bonus=4,
    magic_resistance=True,
    protective_magic_uses=3,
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
        at_will=("detect_magic", "invisibility", "light", "mage_armor", "mage_hand"),
        per_day={"fly": 2, "lightning_bolt": 2, "cone_of_cold": 1},
        bonus_per_day={"misty_step": 3},
    ),
    traits=("magic_resistance", "protective_magic"),
    is_x1_adaptation=False,
    source_anchor="SRD 5.2 Archmage (p. 302); exact chassis for 1309 Wizard of the Isle",
)


# ---------------------------------------------------------------------------
# X1-Documented Named Adaptations (Transparent SRD 5.2 Basis)
# ---------------------------------------------------------------------------

WIZARD_OF_THE_ISLE = DragonMountainBlock(
    id="wizard_of_the_isle",
    srd_ref="Archmage",
    page=302,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=170,
    hit_dice="31d8 + 31",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 14, 12, 20, 15, 16),
    saves=dict(STR=0, DEX=2, CON=1, INT=9, WIS=6, CHA=3),
    initiative=7,
    skills=dict(arcana=13, history=9, perception=6),
    damage_immunities=("psychic",),
    condition_immunities=("charmed",),
    passive_perception=16,
    languages=("common", "draconic", "elvish", "primordial", "sylvan", "celestial"),
    cr="12",
    xp=8000,
    proficiency_bonus=4,
    magic_resistance=True,
    protective_magic_uses=3,
    attacks=DM_ARCHMAGE.attacks,
    multiattack=DM_ARCHMAGE.multiattack,
    spellcasting=DM_ARCHMAGE.spellcasting,
    traits=("magic_resistance", "protective_magic", "amulet_bearer"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "Unmodified SRD 5.2 Archmage (CR 12, p. 302) representing the Wizard of the Isle (Mu18, "
        "RTF L314–316) wearing Cee-Three's Shield Guardian amulet."
    ),
    source_anchor="blackmarsh.hex.1309 Wizard of the Isle (RTF L314–316)",
)

CEE_THREE = DragonMountainBlock(
    id="cee_three",
    srd_ref="Shield Guardian",
    page=320,
    size="large",
    creature_type="construct",
    armor_class=17,
    hp=142,
    hit_dice="15d10 + 60",
    speed_feet=30,
    footprint_squares=2,
    scores=(18, 8, 18, 12, 12, 10),
    saves=dict(STR=4, DEX=-1, CON=4, INT=1, WIS=1, CHA=0),
    initiative=-1,
    damage_immunities=("poison",),
    condition_immunities=("charmed", "exhaustion", "frightened", "paralyzed", "petrified", "poisoned"),
    blindsight_feet=10,
    darkvision_feet=60,
    passive_perception=11,
    languages=("common", "draconic", "elvish"),
    cr="7",
    xp=2900,
    proficiency_bonus=3,
    attacks=SHIELD_GUARDIAN.attacks,
    multiattack=SHIELD_GUARDIAN.multiattack,
    traits=("bound", "regeneration", "protection"),
    shield_guardian=SHIELD_GUARDIAN.shield_guardian,
    is_x1_adaptation=True,
    adaptation_basis=(
        "Exact SRD 5.2 Shield Guardian (CR 7, p. 320) adapted as Cee-Three, the Wizard of the Isle's "
        "articulate golden mechanical servant (RTF L316) with speaking Common/courtesy protocol."
    ),
    source_anchor="blackmarsh.hex.1309 Cee-Three (RTF L316)",
)

NAOMI_SORCERESS = DragonMountainBlock(
    id="naomi_sorceress",
    srd_ref="Mage",
    page=302,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=112,
    hit_dice="20d8 + 22",
    speed_feet=30,
    footprint_squares=1,
    scores=(9, 14, 12, 19, 14, 16),
    saves=dict(STR=-1, DEX=2, CON=1, INT=7, WIS=5, CHA=3),
    initiative=4,
    skills=dict(arcana=7, insight=5, perception=5),
    passive_perception=15,
    languages=("common", "elvish", "sylvan", "primordial_aquan"),
    cr="8",
    xp=3900,
    proficiency_bonus=3,
    magic_resistance=True,
    protective_magic_uses=3,
    charm_monster_dc=15,
    attacks=(
        Attack(
            "arcane_burst",
            "Arcane Burst",
            "ranged_spell",
            7,
            3,
            10,
            4,
            "force",
            reach_feet=5,
            range_feet=120,
            long_range_feet=120,
        ),
    ),
    multiattack=("arcane_burst", "arcane_burst", "arcane_burst"),
    spellcasting=Spellcasting(
        ability="intelligence",
        save_dc=15,
        attack_bonus=7,
        at_will=("detect_magic", "light", "mage_armor", "charm_monster"),
        per_day={"fireball": 2, "cone_of_cold": 1, "invisibility": 2},
        bonus_per_day={"misty_step": 3},
    ),
    traits=("magic_resistance", "protective_magic", "charm_monster"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "SRD 5.2 Mage (CR 6, p. 302) bridged toward Archmage (CR 12, p. 302) for Sorceress Naomi "
        "(Mu9, RTF L310–311), spurned former lover of the Wizard of the Isle."
    ),
    source_anchor="blackmarsh.hex.1307 Sorceress Naomi (RTF L310–311)",
)


# ---------------------------------------------------------------------------
# Registry & Sprite Kind Mapping
# ---------------------------------------------------------------------------

DRAGON_MOUNTAIN_EXACT_BLOCKS: dict[str, DragonMountainBlock] = {
    b.srd_ref: b
    for b in (
        RED_DRAGON_WYRMLING,
        YOUNG_RED_DRAGON,
        ADULT_RED_DRAGON,
        ANCIENT_RED_DRAGON,
        GARGOYLE,
        MANTICORE,
        CHIMERA,
        WYVERN,
        PEGASUS,
        DRYAD,
        SHIELD_GUARDIAN,
        DM_ARCHMAGE,
    )
}

DRAGON_MOUNTAIN_BY_ID: dict[str, DragonMountainBlock] = {
    b.id: b
    for b in (
        RED_DRAGON_WYRMLING,
        YOUNG_RED_DRAGON,
        ADULT_RED_DRAGON,
        ANCIENT_RED_DRAGON,
        GARGOYLE,
        MANTICORE,
        CHIMERA,
        WYVERN,
        PEGASUS,
        DRYAD,
        SHIELD_GUARDIAN,
        DM_ARCHMAGE,
        WIZARD_OF_THE_ISLE,
        CEE_THREE,
        NAOMI_SORCERESS,
    )
}

DRAGON_MOUNTAIN_SPRITE_KINDS: dict[str, str] = {
    "red_dragon_wyrmling": "red_dragon",
    "young_red_dragon": "red_dragon",
    "adult_red_dragon": "red_dragon",
    "ancient_red_dragon": "red_dragon",
    "gargoyle": "gargoyle",
    "manticore": "manticore",
    "chimera": "chimera",
    "wyvern": "wyvern",
    "pegasus": "hippogriff",  # Non-combat celestial ally; reuses hippogriff fallback if spawned
    "dryad": "dryad",
    "shield_guardian": "cee_three",
    "dm_archmage": "wizard_of_the_isle",
    "wizard_of_the_isle": "wizard_of_the_isle",
    "cee_three": "cee_three",
    "naomi_sorceress": "naomi",
}


def resolve_dragon_mountain_creature(key: str) -> DragonMountainBlock:
    """Resolve by block id or canonical SRD ref, failing loudly if unknown."""
    if key in DRAGON_MOUNTAIN_BY_ID:
        return DRAGON_MOUNTAIN_BY_ID[key]
    if key in DRAGON_MOUNTAIN_EXACT_BLOCKS:
        return DRAGON_MOUNTAIN_EXACT_BLOCKS[key]
    raise KeyError(f"unknown_dragon_mountain_creature:{key}")


def has_dragon_mountain_flyby(unit: Any) -> bool:
    """True when unit has SRD 5.2 Flyby from DragonMountainBlock (Gargoyle p. 283)."""
    from srd.creatures_legacy import block_for_any

    block = block_for_any(unit)
    return isinstance(block, DragonMountainBlock) and bool(block.flyby)


def apply_dragon_mountain_block(
    unit: Any,
    block: DragonMountainBlock,
    *,
    in_lair: bool = False,
    bound_master_id: str | None = None,
) -> Any:
    """Overlay a DragonMountainBlock onto a Unit cleanly, initializing live traits."""
    apply_block(unit, block)
    unit.footprint_w = block.footprint_squares
    unit.footprint_h = block.footprint_squares
    unit.damage_resistances = list(block.damage_resistances)
    unit.damage_immunities = list(block.damage_immunities)
    unit.condition_immunities = list(block.condition_immunities)

    # Fix ranged_spell attack_profile range & projectile asset cleanly.
    first = block.attacks[0]
    if first.kind == "ranged_spell":
        unit.range_feet = first.range_feet
        unit.projectile_asset = "fire_bolt" if first.damage_type == "fire" else "mage_bolt"
        unit.projectile_style = "orb"

    meta = dict(getattr(unit, "spell_modifiers", None) or {})
    meta["flight_traits"] = {
        "fly_feet": int(block.fly_feet),
        "hover": bool(block.hover),
        "flyby": bool(block.flyby),
    }
    dm_traits: dict[str, Any] = {
        "in_lair": bool(in_lair),
        "magic_resistance": bool(block.magic_resistance),
    }
    if block.fire_breath is not None:
        dm_traits["fire_breath_ready"] = True
    if block.legendary is not None:
        lr = block.legendary.resistance_uses_lair if in_lair else block.legendary.resistance_uses
        la = block.legendary.action_uses_lair if in_lair else block.legendary.action_uses
        unit.feature_uses["legendary_resistance"] = lr
        unit.feature_uses["legendary_resistance_max"] = lr
        unit.feature_uses["legendary_actions"] = la
        unit.feature_uses["legendary_actions_max"] = la
        dm_traits["legendary_command_used"] = False
        dm_traits["legendary_rays_used"] = False
    if block.protective_magic_uses > 0:
        unit.feature_uses["protective_magic"] = block.protective_magic_uses
    if block.shield_guardian is not None:
        dm_traits["bound_master_id"] = bound_master_id or ""
        dm_traits["regeneration_hp"] = block.shield_guardian.regeneration_hp
        dm_traits["protection_ac_bonus"] = block.shield_guardian.protection_ac_bonus
    meta["dragon_mountain_traits"] = dm_traits
    unit.spell_modifiers = meta
    return unit


# ---------------------------------------------------------------------------
# Pure Deterministic Combat Trait Resolvers (Reusable in Live Combat & X2)
# ---------------------------------------------------------------------------


def roll_breath_recharge(dice: Dice, recharge_min: int = 5) -> bool:
    """Roll 1d6 at start of turn for Fire Breath (Recharge 5–6)."""
    return dice.roll(1, 6) >= int(recharge_min)


def resolve_fire_breath_damage(
    spec: FireBreathSpec,
    target: Any,
    dice: Dice,
    *,
    raw_roll: int | None = None,
) -> dict[str, Any]:
    """Resolve one target's DEX saving throw & Fire damage against a Cone Fire Breath."""
    from srd.saves import resolve_save

    roll_total = int(raw_roll) if raw_roll is not None else dice.roll(spec.damage_dice, spec.damage_die)
    save = resolve_save(
        dice,
        score=int(getattr(target, "dexterity", 10)),
        dc=spec.save_dc,
        ability="DEX",
        target=target,
    )
    damage = roll_total // 2 if save.success else roll_total
    return {
        "dc": spec.save_dc,
        "cone_feet": spec.cone_feet,
        "saved": save.success,
        "save_total": save.total,
        "raw_roll": roll_total,
        "damage": damage,
        "damage_type": spec.damage_type,
    }


def resolve_protective_magic_shield(
    defender: Any,
    attack_total: int,
    base_ac: int,
    *,
    is_critical: bool = False,
) -> tuple[bool, int]:
    """SRD 5.2 Archmage / Mage Protective Magic (Shield +5 AC Reaction, p. 302)."""
    if is_critical or not getattr(defender, "reaction_available", False):
        return False, base_ac
    uses = int((getattr(defender, "feature_uses", None) or {}).get("protective_magic", 0))
    if uses <= 0:
        return False, base_ac
    if attack_total < base_ac:
        return False, base_ac
    boosted = base_ac + 5
    if attack_total < boosted:
        defender.reaction_available = False
        defender.feature_uses["protective_magic"] = uses - 1
        return True, boosted
    return False, base_ac


def resolve_shield_guardian_protection(
    guardian: Any,
    master: Any,
    attack_total: int,
    base_ac: int,
    *,
    distance_feet: int,
    is_critical: bool = False,
) -> tuple[bool, int]:
    """SRD 5.2 Shield Guardian Protection Reaction (+5 AC within 5 ft, p. 320)."""
    if is_critical or distance_feet > 5:
        return False, base_ac
    if getattr(guardian, "dead", False) or int(getattr(guardian, "hp", 0)) <= 0:
        return False, base_ac
    if not getattr(guardian, "reaction_available", False):
        return False, base_ac
    conds = set(getattr(guardian, "conditions", ()) or ())
    if conds & {"incapacitated", "paralyzed", "stunned", "unconscious"}:
        return False, base_ac
    if attack_total < base_ac:
        return False, base_ac
    boosted = base_ac + 5
    if attack_total < boosted:
        guardian.reaction_available = False
        return True, boosted
    return False, base_ac


def split_bound_guardian_damage(amount: int) -> tuple[int, int]:
    """SRD 5.2 Shield Guardian Bound trait (p. 320): half damage (round up) transfers to guardian."""
    if amount <= 0:
        return 0, 0
    transferred = (amount + 1) // 2
    remaining_for_master = amount - transferred
    return remaining_for_master, transferred


def consume_legendary_resistance(unit: Any) -> tuple[bool, int]:
    """SRD 5.2 Legendary Resistance (pp. 315–316): expend 1 daily use to succeed on a failed save."""
    uses = getattr(unit, "feature_uses", None)
    if not isinstance(uses, dict):
        return False, 0
    rem = int(uses.get("legendary_resistance", 0) or 0)
    if rem <= 0:
        return False, 0
    uses["legendary_resistance"] = rem - 1
    return True, rem - 1
