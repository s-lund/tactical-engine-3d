"""Exact SRD 5.2 stat blocks & X1 adaptations for Blackmarsh — Western Wilds & Oldan Hold (L6–11).

Every numeric value for unmodified SRD 5.2 blocks is transcribed verbatim from
``rules/SRD_CC_v5.2.pdf`` (CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Monsters -> Black Dragons (p. 261):
  * ``Young Black Dragon`` (CR 7, Large 2×2, AC 18, HP 127, Speed 40/Fly 80/Swim 40,
    Acid Immunity, Amphibious, 3× Rend +7 10 ft 2d4+4 Slashing + 1d6 Acid,
    Acid Breath Recharge 5–6 DC 14 DEX 30×5 ft Line 14d6 Acid) — 0214 child dragon.
  * ``Adult Black Dragon`` (CR 14, Huge 3×3, AC 19, HP 195, Speed 40/Fly 80/Swim 40,
    Acid Immunity, Amphibious, Legendary Resistance 3/4, 3× Rend +11 10 ft 2d6+6 Slashing
    + 1d8 Acid / Acid Arrow L3, Acid Breath Recharge 5–6 DC 18 DEX 60×5 ft Line 12d8 Acid,
    Legendary Actions 3/4: Cloud of Insects / Frightful Presence / Pounce) — 0214 mother dragon.
- Monsters -> Earth Elemental (pp. 279–280):
  * ``Earth Elemental`` (CR 5, Large 2×2 Elemental, AC 17, HP 147, Speed 30/Burrow 30,
    Thunder Vulnerability, Poison & Condition Immunities, Earth Glide, Siege Monster,
    2× Slam +8 10 ft 2d8+5 Bludgeoning or Rock Launch +8 60 ft 1d6+5 + Large/smaller Prone).
- Monsters -> Hobgoblins (pp. 295–296):
  * ``Hobgoblin Warrior`` (CR 1/2, Medium Fey, AC 18, HP 11, Pack Tactics, Longsword +3 2d10+1,
    Longbow +3 150/600 1d8+1 + 3d4 Poison).
  * ``Hobgoblin Captain`` (CR 3, Medium Fey, AC 17, HP 58, Aura of Authority 10 ft,
    2× Greatsword +4 2d6+2 + 1d6 Poison / Longbow +4 1d8+2 + 2d4 Poison).
- Monsters -> Goblins (p. 287):
  * ``Goblin Warrior`` (CR 1/4, Small Fey, AC 15, HP 10, Stealth +6, Nimble Escape).
  * ``Goblin Boss`` (CR 1, Small Fey, AC 17, HP 21, Stealth +6, 2× Scimitar/Shortbow,
    Nimble Escape, Redirect Attack).
- Monsters -> Kobold -> Kobold Warrior (p. 299):
  * ``Kobold Warrior`` (CR 1/8, Small Dragon, AC 14, HP 7, Pack Tactics, Sunlight Sensitivity,
    Dagger +4 5 ft / 20/60 ft 1d4+2 Piercing).
- Animals -> Giant Boar (p. 346):
  * ``Giant Boar`` (CR 2, Large 2×2 Beast, AC 13, HP 42, Speed 40, Bloodied Fury,
    Gore +5 5 ft 2d6+3 Piercing; +2d6 Piercing & Prone on 20-ft Charge vs Large/smaller).

X1-documented Western Wilds adaptations (explicitly marked ``is_x1_adaptation=True``;
``docs/adventures/blackmarsh/western_wilds/GRILL_DECISIONS.md``):
- ``king_graptar`` (0211 King Graptar the Stupendous, RTF L154–155): CR 5 Hobgoblin Warlord
  wielding a +1 Warhammer + Aura of Authority, grounded on Hobgoblin Captain (p. 296).
- ``high_chief_cruk`` & ``kobold_subchief`` (0413 Cruk's Kobolds, RTF L186–187): grounded on
  Goblin Boss (p. 287) + Kobold Warrior (p. 299) per source "(treat as goblins)".
- ``nixie`` (0415 Three Nixie Sisters, RTF L188–189) & ``lake_king`` (0515 Lake King, RTF L190–191):
  aquatic Fey charm casters grounded on Dryad (p. 279), Sea Hag (p. 319), Green Hag (p. 292) & Mage (p. 302).
- ``daur_anthar_earth_guardian`` (0105 Gamli Norreshield's 12 HD Earth Elemental, RTF L150–151):
  CR 8 Viz-veined Earth Elemental preserving Thunder Vulnerability, Earth Glide, and Rock Launch.
- ``white_mountain_tusker_alpha`` (0318 Boar Hunting Valley alpha bull, RTF L168–169):
  CR 4 elder boar on Giant Boar (p. 346) preserving Bloodied Fury and 20-ft Charge Gore.

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.dice import Dice, ability_modifier
from srd.monsters import Attack, Rider, Spellcasting, StatBlock, apply_block


@dataclass(frozen=True)
class LineBreathSpec:
    """SRD 5.2 Line Breath Weapon (Recharge 5–6), p. 261, rules/SRD_CC_v5.2.pdf."""

    name: str
    save_dc: int
    line_feet: int
    width_feet: int
    damage_dice: int
    damage_die: int
    damage_type: str = "acid"
    recharge_min: int = 5


@dataclass(frozen=True)
class BlackDragonLegendaryProfile:
    """SRD 5.2 Adult Black Dragon Legendary Resistance & Legendary Actions (p. 261)."""

    resistance_uses: int = 3
    resistance_uses_lair: int = 4
    action_uses: int = 3
    action_uses_lair: int = 4
    cloud_insects_dc: int = 17
    cloud_insects_dice: int = 4
    cloud_insects_die: int = 10
    fear_dc: int = 17
    pounce_attack_id: str = "rend"


@dataclass(frozen=True)
class ChargeGoreSpec:
    """SRD 5.2 Giant Boar Charge Gore (p. 346, rules/SRD_CC_v5.2.pdf)."""

    attack_id: str = "gore"
    min_move_feet: int = 20
    extra_dice: int = 2
    extra_die: int = 6
    max_target_sizes: tuple[str, ...] = ("tiny", "small", "medium", "large")


@dataclass(frozen=True)
class WesternWildsBlock(StatBlock):
    """Exact SRD 5.2 or X1-documented creature block for Western Wilds & Oldan Hold."""

    damage_vulnerabilities: tuple[str, ...] = ()
    damage_resistances: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    fly_feet: int = 0
    swim_feet: int = 0
    burrow_feet: int = 0
    blindsight_feet: int = 0
    darkvision_feet: int = 0
    tremorsense_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    amphibious: bool = False
    earth_glide: bool = False
    pack_tactics: bool = False
    sunlight_sensitivity: bool = False
    bloodied_fury: bool = False
    magic_resistance: bool = False
    nimble_escape: bool = False
    aura_of_authority_feet: int = 0
    rock_launch_prone_max_sizes: tuple[str, ...] = ()
    charge_gore: ChargeGoreSpec | None = None
    line_breath: LineBreathSpec | None = None
    legendary: BlackDragonLegendaryProfile | None = None
    charm_monster_dc: int = 0
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

YOUNG_BLACK_DRAGON = WesternWildsBlock(
    id="young_black_dragon",
    srd_ref="Young Black Dragon",
    page=261,
    size="large",
    creature_type="dragon",
    armor_class=18,
    hp=127,
    hit_dice="15d10 + 45",
    speed_feet=40,
    fly_feet=80,
    swim_feet=40,
    footprint_squares=2,
    scores=(19, 14, 17, 12, 11, 15),
    saves=dict(STR=4, DEX=5, CON=3, INT=1, WIS=3, CHA=2),
    initiative=5,
    skills=dict(perception=6, stealth=5),
    damage_immunities=("acid",),
    blindsight_feet=30,
    darkvision_feet=120,
    passive_perception=16,
    languages=("common", "draconic"),
    cr="7",
    xp=2900,
    proficiency_bonus=3,
    amphibious=True,
    attacks=(
        Attack(
            "rend",
            "Rend",
            "melee",
            7,
            2,
            4,
            4,
            "slashing",
            reach_feet=10,
            rider=Rider(1, 6, 0, "acid"),
        ),
    ),
    multiattack=("rend", "rend", "rend"),
    traits=("amphibious", "acid_breath"),
    line_breath=LineBreathSpec(
        name="Acid Breath",
        save_dc=14,
        line_feet=30,
        width_feet=5,
        damage_dice=14,
        damage_die=6,
        damage_type="acid",
        recharge_min=5,
    ),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0214 young child black dragon (RTF L156–157)",
)

ADULT_BLACK_DRAGON = WesternWildsBlock(
    id="adult_black_dragon",
    srd_ref="Adult Black Dragon",
    page=261,
    size="huge",
    creature_type="dragon",
    armor_class=19,
    hp=195,
    hit_dice="17d12 + 85",
    speed_feet=40,
    fly_feet=80,
    swim_feet=40,
    footprint_squares=3,
    scores=(23, 14, 21, 14, 13, 19),
    saves=dict(STR=6, DEX=7, CON=5, INT=2, WIS=6, CHA=4),
    initiative=12,
    skills=dict(perception=11, stealth=7),
    damage_immunities=("acid",),
    blindsight_feet=60,
    darkvision_feet=120,
    passive_perception=21,
    languages=("common", "draconic"),
    cr="14",
    xp=11500,
    proficiency_bonus=5,
    amphibious=True,
    attacks=(
        Attack(
            "rend",
            "Rend",
            "melee",
            11,
            2,
            6,
            6,
            "slashing",
            reach_feet=10,
            rider=Rider(1, 8, 0, "acid"),
        ),
        Attack(
            "acid_arrow",
            "Acid Arrow (L3)",
            "ranged_spell",
            9,
            5,
            4,
            0,
            "acid",
            reach_feet=0,
            range_feet=90,
            long_range_feet=90,
        ),
    ),
    multiattack=("rend", "rend", "rend"),
    spellcasting=Spellcasting(
        ability="charisma",
        save_dc=17,
        attack_bonus=9,
        at_will=("acid_arrow", "detect_magic", "fear"),
        per_day={"speak_with_dead": 1, "vitriolic_sphere": 1},
    ),
    traits=("amphibious", "legendary_resistance", "acid_breath", "legendary_actions"),
    line_breath=LineBreathSpec(
        name="Acid Breath",
        save_dc=18,
        line_feet=60,
        width_feet=5,
        damage_dice=12,
        damage_die=8,
        damage_type="acid",
        recharge_min=5,
    ),
    legendary=BlackDragonLegendaryProfile(
        resistance_uses=3,
        resistance_uses_lair=4,
        action_uses=3,
        action_uses_lair=4,
        cloud_insects_dc=17,
        cloud_insects_dice=4,
        cloud_insects_die=10,
        fear_dc=17,
        pounce_attack_id="rend",
    ),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0214 old mother black dragon (RTF L156–157)",
)

EARTH_ELEMENTAL = WesternWildsBlock(
    id="earth_elemental",
    srd_ref="Earth Elemental",
    page=279,  # Spans pp. 279–280 in rules/SRD_CC_v5.2.pdf
    size="large",
    creature_type="elemental",
    armor_class=17,
    hp=147,
    hit_dice="14d10 + 70",
    speed_feet=30,
    burrow_feet=30,
    footprint_squares=2,
    scores=(20, 8, 20, 5, 10, 5),
    saves=dict(STR=5, DEX=-1, CON=5, INT=-3, WIS=0, CHA=-3),
    initiative=-1,
    damage_vulnerabilities=("thunder",),
    damage_immunities=("poison",),
    condition_immunities=("exhaustion", "paralyzed", "petrified", "poisoned", "unconscious"),
    darkvision_feet=60,
    tremorsense_feet=60,
    passive_perception=10,
    languages=("primordial_terran",),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    earth_glide=True,
    rock_launch_prone_max_sizes=("tiny", "small", "medium", "large"),
    attacks=(
        Attack("slam", "Slam", "melee", 8, 2, 8, 5, "bludgeoning", reach_feet=10),
        Attack(
            "rock_launch",
            "Rock Launch",
            "ranged_weapon",
            8,
            1,
            6,
            5,
            "bludgeoning",
            reach_feet=0,
            range_feet=60,
            long_range_feet=60,
        ),
    ),
    multiattack=("slam", "slam"),
    traits=("earth_glide", "siege_monster"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0105 Daur Anthar guardian (RTF L150–151); 0616 Ruchill Burn",
)

HOBGOBLIN_WARRIOR = WesternWildsBlock(
    id="hobgoblin_warrior",
    srd_ref="Hobgoblin Warrior",
    page=295,  # Spans pp. 295–296 in rules/SRD_CC_v5.2.pdf
    size="medium",
    creature_type="fey",
    armor_class=18,
    hp=11,
    hit_dice="2d8 + 2",
    speed_feet=30,
    footprint_squares=1,
    scores=(13, 12, 12, 10, 10, 9),
    saves=dict(STR=1, DEX=1, CON=1, INT=0, WIS=0, CHA=-1),
    initiative=3,
    darkvision_feet=60,
    passive_perception=10,
    languages=("common", "goblin"),
    cr="1/2",
    xp=100,
    proficiency_bonus=2,
    pack_tactics=True,
    attacks=(
        Attack("longsword", "Longsword", "melee", 3, 2, 10, 1, "slashing", reach_feet=5),
        Attack(
            "longbow",
            "Longbow",
            "ranged_weapon",
            3,
            1,
            8,
            1,
            "piercing",
            reach_feet=0,
            range_feet=150,
            long_range_feet=600,
            rider=Rider(3, 4, 0, "poison"),
        ),
    ),
    multiattack=("longsword",),
    traits=("pack_tactics",),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0211 King Graptar's twelve hobgoblin guards (RTF L154–155)",
)

HOBGOBLIN_CAPTAIN = WesternWildsBlock(
    id="hobgoblin_captain",
    srd_ref="Hobgoblin Captain",
    page=296,
    size="medium",
    creature_type="fey",
    armor_class=17,
    hp=58,
    hit_dice="9d8 + 18",
    speed_feet=30,
    footprint_squares=1,
    scores=(15, 14, 14, 12, 10, 13),
    saves=dict(STR=2, DEX=2, CON=2, INT=1, WIS=0, CHA=1),
    initiative=4,
    darkvision_feet=60,
    passive_perception=10,
    languages=("common", "goblin"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    aura_of_authority_feet=10,
    attacks=(
        Attack(
            "greatsword",
            "Greatsword",
            "melee",
            4,
            2,
            6,
            2,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 6, 0, "poison"),
        ),
        Attack(
            "longbow",
            "Longbow",
            "ranged_weapon",
            4,
            1,
            8,
            2,
            "piercing",
            reach_feet=0,
            range_feet=150,
            long_range_feet=600,
            rider=Rider(2, 4, 0, "poison"),
        ),
    ),
    multiattack=("greatsword", "greatsword"),
    traits=("aura_of_authority",),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0211 Pendar Hobgoblin guard captain (RTF L154–155)",
)

WW_GOBLIN_WARRIOR = WesternWildsBlock(
    id="ww_goblin_warrior",
    srd_ref="Goblin Warrior",
    page=287,
    size="small",
    creature_type="fey",
    armor_class=15,
    hp=10,
    hit_dice="3d6",
    speed_feet=30,
    footprint_squares=1,
    scores=(8, 15, 10, 10, 8, 8),
    saves=dict(STR=-1, DEX=2, CON=0, INT=0, WIS=-1, CHA=-1),
    initiative=2,
    skills=dict(stealth=6),
    darkvision_feet=60,
    passive_perception=9,
    languages=("common", "goblin"),
    cr="1/4",
    xp=50,
    proficiency_bonus=2,
    nimble_escape=True,
    attacks=(
        Attack("scimitar", "Scimitar", "melee", 4, 1, 6, 2, "slashing", reach_feet=5),
        Attack(
            "shortbow",
            "Shortbow",
            "ranged_weapon",
            4,
            1,
            6,
            2,
            "piercing",
            reach_feet=0,
            range_feet=80,
            long_range_feet=320,
        ),
    ),
    multiattack=("scimitar",),
    traits=("nimble_escape",),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0211 Pendar goblin host (RTF L154–155)",
)

WW_GOBLIN_BOSS = WesternWildsBlock(
    id="ww_goblin_boss",
    srd_ref="Goblin Boss",
    page=287,
    size="small",
    creature_type="fey",
    armor_class=17,
    hp=21,
    hit_dice="6d6",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 15, 10, 10, 8, 10),
    saves=dict(STR=0, DEX=2, CON=0, INT=0, WIS=-1, CHA=0),
    initiative=2,
    skills=dict(stealth=6),
    darkvision_feet=60,
    passive_perception=9,
    languages=("common", "goblin"),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    nimble_escape=True,
    attacks=(
        Attack("scimitar", "Scimitar", "melee", 4, 1, 6, 2, "slashing", reach_feet=5),
        Attack(
            "shortbow",
            "Shortbow",
            "ranged_weapon",
            4,
            1,
            6,
            2,
            "piercing",
            reach_feet=0,
            range_feet=80,
            long_range_feet=320,
        ),
    ),
    multiattack=("scimitar", "scimitar"),
    traits=("nimble_escape", "redirect_attack"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0211 Pendar goblin bosses (RTF L154–155)",
)

KOBOLD_WARRIOR = WesternWildsBlock(
    id="kobold_warrior",
    srd_ref="Kobold Warrior",
    page=299,
    size="small",
    creature_type="dragon",
    armor_class=14,
    hp=7,
    hit_dice="3d6 - 3",
    speed_feet=30,
    footprint_squares=1,
    scores=(7, 15, 9, 8, 7, 8),
    saves=dict(STR=-2, DEX=2, CON=-1, INT=-1, WIS=-2, CHA=-1),
    initiative=2,
    darkvision_feet=60,
    passive_perception=8,
    languages=("common", "draconic"),
    cr="1/8",
    xp=25,
    proficiency_bonus=2,
    pack_tactics=True,
    sunlight_sensitivity=True,
    attacks=(
        Attack("dagger", "Dagger", "melee", 4, 1, 4, 2, "piercing", reach_feet=5),
        Attack(
            "thrown_dagger",
            "Dagger (Thrown)",
            "ranged_weapon",
            4,
            1,
            4,
            2,
            "piercing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    multiattack=("dagger",),
    traits=("pack_tactics", "sunlight_sensitivity"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0413 Cruk's kobold tribe (RTF L186–187); reusable for 1609 Shelleaters",
)

GIANT_BOAR = WesternWildsBlock(
    id="giant_boar",
    srd_ref="Giant Boar",
    page=346,
    size="large",
    creature_type="beast",
    armor_class=13,
    hp=42,
    hit_dice="5d10 + 15",
    speed_feet=40,
    footprint_squares=2,
    scores=(17, 10, 16, 2, 7, 5),
    saves=dict(STR=5, DEX=0, CON=3, INT=-4, WIS=-2, CHA=-3),
    initiative=0,
    passive_perception=8,
    languages=(),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    bloodied_fury=True,
    charge_gore=ChargeGoreSpec(
        attack_id="gore",
        min_move_feet=20,
        extra_dice=2,
        extra_die=6,
        max_target_sizes=("tiny", "small", "medium", "large"),
    ),
    attacks=(Attack("gore", "Gore", "melee", 5, 2, 6, 3, "piercing", reach_feet=5),),
    multiattack=("gore",),
    traits=("bloodied_fury", "charge_gore"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0318 Boar Hunting Valley herd (RTF L168–169)",
)


# ---------------------------------------------------------------------------
# X1-Documented Named Adaptations (Transparent SRD 5.2 Basis)
# ---------------------------------------------------------------------------

KING_GRAPTAR = WesternWildsBlock(
    id="king_graptar",
    srd_ref="Hobgoblin Captain",
    page=296,
    size="medium",
    creature_type="fey",
    armor_class=18,
    hp=97,
    hit_dice="13d8 + 39",
    speed_feet=30,
    footprint_squares=1,
    scores=(17, 14, 16, 12, 11, 14),
    saves=dict(STR=6, DEX=5, CON=6, INT=1, WIS=0, CHA=2),
    initiative=4,
    darkvision_feet=60,
    passive_perception=10,
    languages=("common", "goblin"),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    aura_of_authority_feet=10,
    attacks=(
        Attack(
            "warhammer_plus1",
            "+1 Warhammer",
            "melee",
            7,
            1,
            10,
            4,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(1, 6, 0, "poison"),
        ),
        Attack(
            "longbow",
            "Longbow",
            "ranged_weapon",
            5,
            1,
            8,
            2,
            "piercing",
            reach_feet=0,
            range_feet=150,
            long_range_feet=600,
            rider=Rider(2, 4, 0, "poison"),
        ),
    ),
    multiattack=("warhammer_plus1", "warhammer_plus1"),
    traits=("aura_of_authority",),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 5 Pendar Hobgoblin Warlord built on SRD 5.2 Hobgoblin Captain (p. 296) and "
        "Gladiator (p. 286), wielding King Graptar's +1 Warhammer (RTF L154–155)."
    ),
    source_anchor="blackmarsh.hex.0211 King Graptar the Stupendous (RTF L154–155)",
)

KOBOLD_SUBCHIEF = WesternWildsBlock(
    id="kobold_subchief",
    srd_ref="Goblin Boss",
    page=287,
    size="small",
    creature_type="dragon",
    armor_class=17,
    hp=21,
    hit_dice="6d6",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 15, 10, 10, 8, 10),
    saves=dict(STR=0, DEX=2, CON=0, INT=0, WIS=-1, CHA=0),
    initiative=2,
    skills=dict(stealth=6),
    darkvision_feet=60,
    passive_perception=9,
    languages=("common", "draconic"),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    pack_tactics=True,
    sunlight_sensitivity=True,
    nimble_escape=True,
    attacks=WW_GOBLIN_BOSS.attacks,
    multiattack=("scimitar", "scimitar"),
    traits=("pack_tactics", "sunlight_sensitivity", "nimble_escape"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "Exact SRD 5.2 Goblin Boss chassis (CR 1, p. 287) with Kobold Small Dragon typing, "
        "Pack Tactics & Sunlight Sensitivity (p. 299) per 0413 '(treat as goblins)'."
    ),
    source_anchor="blackmarsh.hex.0413 Cruk's six sub-chiefs (RTF L186–187)",
)

HIGH_CHIEF_CRUK = WesternWildsBlock(
    id="high_chief_cruk",
    srd_ref="Goblin Boss",
    page=287,
    size="small",
    creature_type="dragon",
    armor_class=17,
    hp=52,
    hit_dice="8d6 + 24",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 17, 14, 11, 10, 12),
    saves=dict(STR=0, DEX=5, CON=2, INT=0, WIS=0, CHA=1),
    initiative=3,
    skills=dict(stealth=7),
    darkvision_feet=60,
    passive_perception=10,
    languages=("common", "draconic"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    pack_tactics=True,
    sunlight_sensitivity=True,
    nimble_escape=True,
    attacks=(
        Attack(
            "grove_blade",
            "Grove Scimitar",
            "melee",
            5,
            1,
            8,
            3,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 6, 0, "poison"),
        ),
        Attack(
            "shortbow",
            "Shortbow",
            "ranged_weapon",
            5,
            1,
            6,
            3,
            "piercing",
            reach_feet=0,
            range_feet=80,
            long_range_feet=320,
        ),
    ),
    multiattack=("grove_blade", "grove_blade"),
    traits=("pack_tactics", "sunlight_sensitivity", "nimble_escape"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 3 Kobold High Chief built on SRD 5.2 Goblin Boss (p. 287) and Hobgoblin Captain "
        "(p. 296) with Kobold Warrior (p. 299) Pack Tactics & Sunlight Sensitivity."
    ),
    source_anchor="blackmarsh.hex.0413 High Chief Cruk (RTF L186–187)",
)

NIXIE_SISTER = WesternWildsBlock(
    id="nixie",
    srd_ref="Dryad",
    page=279,
    size="medium",
    creature_type="fey",
    armor_class=15,
    hp=44,
    hit_dice="8d8 + 8",
    speed_feet=30,
    swim_feet=40,
    footprint_squares=1,
    scores=(10, 14, 12, 13, 14, 18),
    saves=dict(STR=0, DEX=2, CON=1, INT=1, WIS=2, CHA=4),
    initiative=2,
    skills=dict(deception=6, perception=4, stealth=4),
    darkvision_feet=60,
    passive_perception=14,
    languages=("common", "elvish", "sylvan", "primordial_aquan"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    amphibious=True,
    magic_resistance=True,
    charm_monster_dc=14,
    attacks=(
        Attack("reed_lash", "Reed Lash", "melee", 6, 1, 8, 4, "slashing", reach_feet=10),
        Attack(
            "water_jet",
            "Water Jet",
            "ranged_spell",
            6,
            2,
            6,
            4,
            "cold",
            reach_feet=0,
            range_feet=60,
            long_range_feet=60,
        ),
    ),
    multiattack=("reed_lash",),
    spellcasting=Spellcasting(
        ability="charisma",
        save_dc=14,
        attack_bonus=6,
        at_will=("charm_monster", "druidcraft"),
        per_day={"entangle": 1},
    ),
    traits=("amphibious", "magic_resistance", "charm_monster"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 2 Aquatic Fey built strictly on SRD 5.2 Dryad (p. 279, Magic Resistance + Charm "
        "Monster DC 14) and Sea Hag (p. 319, Swim 40 + Amphibious) for 0415 Three Sisters."
    ),
    source_anchor="blackmarsh.hex.0415 Three Nixie Sisters (RTF L188–189)",
)

LAKE_KING = WesternWildsBlock(
    id="lake_king",
    srd_ref="Green Hag",
    page=292,
    size="medium",
    creature_type="fey",
    armor_class=17,
    hp=110,
    hit_dice="15d8 + 45",
    speed_feet=30,
    swim_feet=50,
    footprint_squares=1,
    scores=(16, 14, 16, 14, 15, 18),
    saves=dict(STR=3, DEX=2, CON=6, INT=2, WIS=5, CHA=7),
    initiative=2,
    skills=dict(arcana=5, perception=5, persuasion=7),
    damage_resistances=("cold",),
    darkvision_feet=60,
    passive_perception=15,
    languages=("common", "elvish", "sylvan", "primordial_aquan"),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    amphibious=True,
    magic_resistance=True,
    charm_monster_dc=15,
    attacks=(
        Attack(
            "kelp_trident",
            "Kelp Trident",
            "melee",
            7,
            1,
            10,
            4,
            "piercing",
            reach_feet=10,
            rider=Rider(1, 6, 0, "cold"),
        ),
        Attack(
            "tidal_bolt",
            "Tidal Bolt",
            "ranged_spell",
            7,
            3,
            8,
            4,
            "cold",
            reach_feet=0,
            range_feet=90,
            long_range_feet=90,
        ),
    ),
    multiattack=("kelp_trident", "kelp_trident"),
    spellcasting=Spellcasting(
        ability="charisma",
        save_dc=15,
        attack_bonus=7,
        at_will=("charm_monster", "druidcraft"),
        per_day={"entangle": 2, "control_water": 1},
    ),
    traits=("amphibious", "magic_resistance", "charm_monster"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 6 Aquatic Fey Sovereign built on SRD 5.2 Dryad (p. 279), Green Hag (p. 292), and "
        "Mage (p. 302) for 0515 Lake King (HD 5, Charm, court of 80 nixies; RTF L190–191)."
    ),
    source_anchor="blackmarsh.hex.0515 Lake King's Court (RTF L190–191)",
)

DAUR_ANTHAR_EARTH_GUARDIAN = WesternWildsBlock(
    id="daur_anthar_earth_guardian",
    srd_ref="Earth Elemental",
    page=279,
    size="large",
    creature_type="elemental",
    armor_class=18,
    hp=189,
    hit_dice="18d10 + 90",
    speed_feet=30,
    burrow_feet=30,
    footprint_squares=2,
    scores=(22, 8, 20, 6, 10, 6),
    saves=dict(STR=6, DEX=-1, CON=5, INT=-2, WIS=0, CHA=-2),
    initiative=-1,
    damage_vulnerabilities=("thunder",),
    damage_immunities=("poison",),
    condition_immunities=("exhaustion", "paralyzed", "petrified", "poisoned", "unconscious"),
    darkvision_feet=60,
    tremorsense_feet=60,
    passive_perception=10,
    languages=("primordial_terran",),
    cr="8",
    xp=3900,
    proficiency_bonus=3,
    earth_glide=True,
    rock_launch_prone_max_sizes=("tiny", "small", "medium", "large"),
    attacks=(
        Attack("slam", "Viz-Veined Slam", "melee", 9, 3, 8, 6, "bludgeoning", reach_feet=10),
        Attack(
            "rock_launch",
            "Rock Launch",
            "ranged_weapon",
            9,
            2,
            6,
            6,
            "bludgeoning",
            reach_feet=0,
            range_feet=60,
            long_range_feet=60,
        ),
    ),
    multiattack=("slam", "slam"),
    traits=("earth_glide", "siege_monster"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 8 Viz-veined 12 HD Daur Anthar guardian built directly on SRD 5.2 Earth Elemental "
        "(pp. 279–280), strictly preserving Thunder Vulnerability, Earth Glide, and Rock Launch Prone."
    ),
    source_anchor="blackmarsh.hex.0105 Gamli Norreshield's Earth Elemental (RTF L150–151)",
)

WHITE_MOUNTAIN_TUSKER_ALPHA = WesternWildsBlock(
    id="white_mountain_tusker_alpha",
    srd_ref="Giant Boar",
    page=346,
    size="large",
    creature_type="beast",
    armor_class=14,
    hp=76,
    hit_dice="8d10 + 32",
    speed_feet=40,
    footprint_squares=2,
    scores=(19, 10, 18, 2, 8, 6),
    saves=dict(STR=6, DEX=0, CON=4, INT=-4, WIS=-1, CHA=-2),
    initiative=0,
    passive_perception=9,
    languages=(),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    bloodied_fury=True,
    charge_gore=ChargeGoreSpec(
        attack_id="gore",
        min_move_feet=20,
        extra_dice=2,
        extra_die=6,
        max_target_sizes=("tiny", "small", "medium", "large"),
    ),
    attacks=(Attack("gore", "Gore", "melee", 6, 2, 6, 4, "piercing", reach_feet=5),),
    multiattack=("gore", "gore"),
    traits=("bloodied_fury", "charge_gore"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 4 White Mountain Alpha Boar built directly on SRD 5.2 Giant Boar (p. 346), "
        "preserving Bloodied Fury and 20-ft Charge Gore Prone for 0318 Boar Hunting Valley."
    ),
    source_anchor="blackmarsh.hex.0318 White Mountain Boar Hunting Valley (RTF L168–169)",
)


# ---------------------------------------------------------------------------
# Registries & Sprite Kind Mapping
# ---------------------------------------------------------------------------

WESTERN_WILDS_BLOCKS: tuple[WesternWildsBlock, ...] = (
    YOUNG_BLACK_DRAGON,
    ADULT_BLACK_DRAGON,
    EARTH_ELEMENTAL,
    HOBGOBLIN_WARRIOR,
    HOBGOBLIN_CAPTAIN,
    WW_GOBLIN_WARRIOR,
    WW_GOBLIN_BOSS,
    KOBOLD_WARRIOR,
    GIANT_BOAR,
    KING_GRAPTAR,
    KOBOLD_SUBCHIEF,
    HIGH_CHIEF_CRUK,
    NIXIE_SISTER,
    LAKE_KING,
    DAUR_ANTHAR_EARTH_GUARDIAN,
    WHITE_MOUNTAIN_TUSKER_ALPHA,
)

WESTERN_WILDS_BY_ID: dict[str, WesternWildsBlock] = {b.id: b for b in WESTERN_WILDS_BLOCKS}

WESTERN_WILDS_SPRITE_KINDS: dict[str, str] = {
    "young_black_dragon": "black_dragon",
    "adult_black_dragon": "black_dragon",
    "earth_elemental": "earth_elemental",
    "daur_anthar_earth_guardian": "earth_elemental",
    "hobgoblin_warrior": "hobgoblin_warlord",
    "hobgoblin_captain": "hobgoblin_warlord",
    "king_graptar": "hobgoblin_warlord",
    "ww_goblin_warrior": "goblin_spear",
    "ww_goblin_boss": "goblin_club_shield",
    "kobold_warrior": "kobold_warrior",
    "kobold_subchief": "kobold_warrior",
    "high_chief_cruk": "kobold_warrior",
    "giant_boar": "giant_boar",
    "white_mountain_tusker_alpha": "giant_boar",
    "nixie": "nixie",
    "lake_king": "lake_king",
}


def resolve_western_wilds_creature(creature_id: str) -> WesternWildsBlock:
    key = creature_id.strip().lower()
    if key in WESTERN_WILDS_BY_ID:
        return WESTERN_WILDS_BY_ID[key]
    raise ValueError(f"unknown_western_wilds_creature:{creature_id}")


# ---------------------------------------------------------------------------
# Pure SRD 5.2 Mechanical Resolvers
# ---------------------------------------------------------------------------


def roll_acid_breath_recharge(dice: Dice, recharge_min: int = 5) -> bool:
    """SRD 5.2 Recharge 5–6 (p. 261, rules/SRD_CC_v5.2.pdf)."""
    return dice.roll(1, 6) >= recharge_min


def resolve_line_breath_damage(
    spec: LineBreathSpec,
    target: Any,
    dice: Dice,
    *,
    raw_roll: int | None = None,
) -> dict[str, Any]:
    """Resolve DEX saving throw and Acid Line Breath damage against one creature."""
    from srd.saves import resolve_save

    raw = raw_roll if raw_roll is not None else dice.roll(spec.damage_dice, spec.damage_die)
    save = resolve_save(
        dice,
        score=int(getattr(target, "dexterity", 10)),
        dc=spec.save_dc,
        ability="DEX",
        target=target,
    )
    dmg = raw // 2 if save.success else raw
    return {
        "raw_roll": raw,
        "damage": dmg,
        "damage_type": spec.damage_type,
        "saved": bool(save.success),
        "save_total": save.total,
        "dc": spec.save_dc,
    }


def is_bloodied_fury_active(unit: Any) -> bool:
    """SRD 5.2 Giant Boar Bloodied Fury (p. 346): Advantage on melee attacks while Bloodied."""
    if unit is None or getattr(unit, "dead", False):
        return False
    hp = int(getattr(unit, "hp", 0))
    hp_max = int(getattr(unit, "hp_max", 0))
    if hp <= 0 or hp_max <= 0 or hp > (hp_max // 2):
        return False
    block = WESTERN_WILDS_BY_ID.get(str(getattr(unit, "stat_block", "") or ""))
    return bool(block is not None and block.bloodied_fury)


def has_hobgoblin_aura_of_authority(unit: Any, units: Any) -> bool:
    """SRD 5.2 Hobgoblin Captain Aura of Authority (p. 296): Adv on attacks & saves within 10 ft."""
    if unit is None or getattr(unit, "dead", False):
        return False
    from combat import chebyshev_distance

    incap = {"incapacitated", "paralyzed", "stunned", "unconscious"}
    rows = units.values() if isinstance(units, dict) else units
    for ally in rows:
        if getattr(ally, "dead", False) or int(getattr(ally, "hp", 0)) <= 0:
            continue
        if getattr(ally, "controller", None) != getattr(unit, "controller", None):
            continue
        if set(getattr(ally, "conditions", ()) or ()) & incap:
            continue
        block = WESTERN_WILDS_BY_ID.get(str(getattr(ally, "stat_block", "") or ""))
        if block is None or block.aura_of_authority_feet <= 0:
            continue
        dist_ft = chebyshev_distance(
            (int(ally.position.x), int(ally.position.y)),
            (int(unit.position.x), int(unit.position.y)),
        ) * 5
        if dist_ft <= block.aura_of_authority_feet:
            return True
    return False


def has_western_wilds_pack_tactics(attacker: Any, defender: Any, units: Any) -> bool:
    """SRD 5.2 Pack Tactics (Hobgoblin Warrior p. 296, Kobold Warrior p. 299)."""
    if attacker is None or defender is None:
        return False
    block = WESTERN_WILDS_BY_ID.get(str(getattr(attacker, "stat_block", "") or ""))
    if block is None or not block.pack_tactics:
        return False
    from combat import chebyshev_distance

    incap = {"incapacitated", "paralyzed", "stunned", "unconscious"}
    rows = units.values() if isinstance(units, dict) else units
    for ally in rows:
        if ally.id == attacker.id or getattr(ally, "dead", False) or int(getattr(ally, "hp", 0)) <= 0:
            continue
        if getattr(ally, "controller", None) != getattr(attacker, "controller", None):
            continue
        if set(getattr(ally, "conditions", ()) or ()) & incap:
            continue
        if chebyshev_distance(
            (int(ally.position.x), int(ally.position.y)),
            (int(defender.position.x), int(defender.position.y)),
        ) <= 1:
            return True
    return False


def apply_western_wilds_block(
    unit: Any,
    block: WesternWildsBlock,
    *,
    in_lair: bool = False,
) -> Any:
    """Overlay an exact SRD 5.2 / X1 WesternWildsBlock onto a live tactical Unit."""
    apply_block(unit, block)
    unit.footprint_w = block.footprint_squares
    unit.footprint_h = block.footprint_squares
    unit.speed_feet = block.speed_feet
    unit.movement_max = max(1, block.speed_feet // 5)
    unit.movement_remaining = unit.movement_max
    unit.damage_vulnerabilities = list(block.damage_vulnerabilities)
    unit.damage_resistances = list(block.damage_resistances)
    unit.damage_immunities = list(block.damage_immunities)
    unit.condition_immunities = list(block.condition_immunities)
    unit.darkvision_feet = block.darkvision_feet
    if hasattr(unit, "languages"):
        unit.languages = list(block.languages)

    # Normalize ranged_spell primary attacks cleanly (keeping frozen srd/monsters.py untouched).
    if block.attacks and block.attacks[0].kind == "ranged_spell":
        unit.attack_kind = "ranged_spell"
        unit.range_feet = block.attacks[0].range_feet
        unit.projectile_style = "orb"
        unit.projectile_asset = "acid_arrow" if block.attacks[0].damage_type == "acid" else "mage_bolt"

    uses = dict(getattr(unit, "feature_uses", None) or {})
    meta = dict(getattr(unit, "spell_modifiers", None) or {})
    if block.fly_feet > 0:
        meta["flight_traits"] = {
            "fly_feet": int(block.fly_feet),
            "hover": False,
            "flyby": False,
        }
    ww_traits: dict[str, Any] = {
        "amphibious": block.amphibious,
        "swim_feet": int(block.swim_feet),
        "burrow_feet": int(block.burrow_feet),
        "earth_glide": block.earth_glide,
        "pack_tactics": block.pack_tactics,
        "sunlight_sensitivity": block.sunlight_sensitivity,
        "bloodied_fury": block.bloodied_fury,
        "magic_resistance": block.magic_resistance,
        "nimble_escape": block.nimble_escape,
        "aura_of_authority_feet": block.aura_of_authority_feet,
        "in_lair": bool(in_lair),
    }
    if block.line_breath is not None:
        ww_traits["acid_breath_ready"] = True
        ww_traits["acid_breath_dc"] = block.line_breath.save_dc
        ww_traits["acid_breath_line_feet"] = block.line_breath.line_feet
    if block.legendary is not None:
        lr = block.legendary.resistance_uses_lair if in_lair else block.legendary.resistance_uses
        la = block.legendary.action_uses_lair if in_lair else block.legendary.action_uses
        uses["legendary_resistance"] = lr
        uses["legendary_resistance_max"] = lr
        uses["legendary_actions"] = la
        uses["legendary_actions_max"] = la
        ww_traits["legendary_insects_used"] = False
        ww_traits["legendary_fear_used"] = False
    meta["western_wilds_traits"] = ww_traits
    unit.feature_uses = uses
    unit.spell_modifiers = meta
    return unit
