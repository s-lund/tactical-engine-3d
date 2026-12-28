"""Exact SRD 5.2 stat blocks & X1 Giant Ant Queen for Blackmarsh — Northeast Wilds & Crimson Hills (L7–11).

Every numeric value for unmodified SRD 5.2 blocks is transcribed verbatim from
``rules/SRD_CC_v5.2.pdf`` (CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Monsters -> Sprite (p. 326):
  * ``Sprite`` (CR 1/4, Tiny 1×1 Fey, AC 15, Initiative +4, HP 10, 4d4, Speed 10 / Fly 40,
    Stealth +8, Perception +3, Common/Elvish/Sylvan; Needle Sword +6 1d4+4 Piercing;
    Enchanting Bow +6 40/160 ft 1 Piercing + Charmed until start of sprite's next turn;
    Heart Sight; Invisibility) — 2203 Pixie Village canopy archers (SRD 5.2 prints Sprite, not Pixie).
- Monsters -> Treant (p. 330):
  * ``Treant`` (CR 9, Huge 3×3 Plant, AC 16, Initiative +3, HP 138, 12d12 + 60, Speed 30,
    Fire Vulnerability, B/P Resistance, Common/Druidic/Elvish/Sylvan; Siege Monster;
    Multiattack 2× Slam +10 3d6+6 Bludgeoning; Hail of Bark +10 180 ft 4d10+6 Piercing)
    — 2203 Pixie Village canopy guardian.
- Monsters -> Ghost (pp. 284–285):
  * ``Ghost`` (CR 4, Medium 1×1 Undead, AC 11, Initiative +1, HP 45, 10d8, Speed 5 / Fly 40 hover,
    Resist Acid/B/Cold/Fire/Lightning/P/S/Thunder, Immune Necrotic/Poison & 9 conditions,
    Darkvision 60; Incorporeal Movement; Multiattack 2× Withering Touch +5 3d10+3 Necrotic;
    Horrific Visage 60-ft Cone DC 13 WIS 2d6+3 Psychic + Frightened + 24h immunity on save)
    — 2201 Cursed Black-Stone Castle full-moon curse haunts.
- Monsters -> Ankheg (p. 256):
  * ``Ankheg`` (CR 2, Large 2×2 Monstrosity, AC 14, Initiative +0, HP 45, 6d10 + 12,
    Speed 30 / Burrow 10, Darkvision 60 / Tremorsense 60; Tunneler; Bite +5 [Advantage vs Grappled]
    2d6+3 Slashing + 1d6 Acid + Grappled escape DC 13; Acid Spray Recharge 6 30×5-ft Line
    DC 12 DEX 4d6 Acid) — 2401 Giant Ant Warrens formic-acid giant ant soldiers.
- Animals -> Giant Scorpion (p. 350):
  * ``Giant Scorpion`` (CR 3, Large 2×2 Beast, AC 15, Initiative +1, HP 52, 7d10 + 14, Speed 40,
    Blindsight 60; Multiattack 2× Claw +5 1d6+3 Bludgeoning + Grappled escape DC 13 +
    Sting +5 1d8+3 Piercing + 2d10 Poison) — 2401 Giant Ant Warrens mandible brood guards.
- Monsters -> Stone Golem (p. 327):
  * ``Stone Golem`` (CR 10, Large 2×2 Construct, AC 18, Initiative +3, HP 220, 21d10 + 105, Speed 30,
    Immune Poison/Psychic & 6 conditions, Darkvision 120; Immutable Form, Magic Resistance;
    Multiattack 2× Slam +10 2d8+6 Bludgeoning + 2d8 Force or Force Bolt +9 120 ft 4d10 Force;
    Bonus Slow Recharge 5–6 DC 17 WIS) — 2401 Buried 10'×10'×10' Cube star-fallen threshold sentinel.
- Reused verbatim unmodified SRD 5.2 blocks (zero duplication):
  * ``GLADIATOR`` (CR 5, p. 286), ``ORC_BRUISER`` (Tough Boss CR 4, p. 329),
    ``ORC_BERSERKER`` (Berserker CR 2, p. 260), ``ORC_GUARD_VETERAN`` (Warrior Veteran CR 3, p. 334)
    from ``srd/creatures_raven.py`` — 2306 Crimson Hills Bloodcrusher besiegers.
  * ``WRAITH`` (CR 5, pp. 339–340) from ``srd/creatures_legacy.py`` & ``WIGHT`` (CR 3, p. 338)
    from ``srd/monsters_v5.py`` — 2201 Cursed Black-Stone Castle Raven castellan & fallen guards.
- Transparent X1 adaptation (``is_x1_adaptation=True``):
  * ``giant_ant_queen`` (CR 6, Huge 3×3 Monstrosity strictly grounded on Ankheg p. 256,
    Giant Scorpion p. 350, and Bulette p. 269) — 2401 Queen's Chamber brood sovereign.

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.creatures_legacy import WRAITH, LegacyBlock
from srd.creatures_raven import (
    GLADIATOR,
    ORC_BERSERKER,
    ORC_BRUISER,
    ORC_GUARD_VETERAN,
    RavenBlock,
    _with_species,
)
from srd.monsters import Attack, Rider, StatBlock, apply_block
from srd.monsters_v5 import WIGHT, DrainBlock


@dataclass(frozen=True)
class AcidSpraySpec:
    """Recharge Acid Spray line (Ankheg p. 256 / X1 Giant Ant Queen)."""

    name: str = "Acid Spray"
    line_feet: int = 30
    save_dc: int = 12
    damage_dice: int = 4
    damage_die: int = 6
    recharge_min: int = 6


@dataclass(frozen=True)
class HorrificVisageSpec:
    """Ghost Horrific Visage 60-ft cone (SRD 5.2 p. 285)."""

    name: str = "Horrific Visage"
    cone_feet: int = 60
    save_dc: int = 13
    damage_dice: int = 2
    damage_die: int = 6
    damage_modifier: int = 3


@dataclass(frozen=True)
class BonusSlowSpec:
    """Stone Golem Bonus Action Slow (Recharge 5–6, DC 17 WIS, SRD 5.2 p. 327)."""

    name: str = "Slow"
    range_feet: int = 60
    save_dc: int = 17
    recharge_min: int = 5


@dataclass(frozen=True)
class NortheastWildsBlock(StatBlock):
    """Exact verbatim SRD 5.2 or X1-documented block for Northeast Wilds & Crimson Hills."""

    damage_vulnerabilities: tuple[str, ...] = ()
    damage_resistances: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    fly_feet: int = 0
    hover: bool = False
    burrow_feet: int = 0
    darkvision_feet: int = 0
    blindsight_feet: int = 0
    tremorsense_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    magic_resistance: bool = False
    incorporeal_movement: bool = False
    enchanting_bow_charmed: bool = False
    at_will_invisibility: bool = False
    grapple_on_hit_dc: int = 0
    advantage_vs_grappled: bool = False
    acid_spray: AcidSpraySpec | None = None
    horrific_visage: HorrificVisageSpec | None = None
    bonus_slow: BonusSlowSpec | None = None
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

# Monsters -> Sprite (p. 326, rules/SRD_CC_v5.2.pdf)
SPRITE = NortheastWildsBlock(
    id="pixie_sprite",
    srd_ref="Sprite",
    page=326,
    size="tiny",
    creature_type="fey",
    armor_class=15,
    hp=10,
    hit_dice="4d4",
    speed_feet=10,
    fly_feet=40,
    footprint_squares=1,
    scores=(3, 18, 10, 14, 13, 11),
    saves=dict(STR=-4, DEX=4, CON=0, INT=2, WIS=1, CHA=0),
    initiative=4,
    skills=dict(perception=3, stealth=8),
    passive_perception=13,
    languages=("common", "elvish", "sylvan"),
    cr="1/4",
    xp=50,
    proficiency_bonus=2,
    enchanting_bow_charmed=True,
    at_will_invisibility=True,
    attacks=(
        Attack("needle_sword", "Needle Sword", "melee", 6, 1, 4, 4, "piercing", reach_feet=5),
        Attack(
            "enchanting_bow",
            "Enchanting Bow",
            "ranged_weapon",
            6,
            1,
            1,
            0,
            "piercing",
            reach_feet=0,
            range_feet=40,
            long_range_feet=160,
        ),
    ),
    multiattack=("enchanting_bow",),
    traits=("heart_sight", "invisibility", "enchanting_bow_charm"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2203 Pixie Village (85 pixies on tree platforms, RTF L378–379)",
)

# Monsters -> Treant (p. 330, rules/SRD_CC_v5.2.pdf)
TREANT = NortheastWildsBlock(
    id="treant",
    srd_ref="Treant",
    page=330,
    size="huge",
    creature_type="plant",
    armor_class=16,
    hp=138,
    hit_dice="12d12 + 60",
    speed_feet=30,
    footprint_squares=3,
    scores=(23, 8, 21, 12, 16, 12),
    saves=dict(STR=6, DEX=-1, CON=5, INT=1, WIS=3, CHA=1),
    initiative=3,
    damage_vulnerabilities=("fire",),
    damage_resistances=("bludgeoning", "piercing"),
    passive_perception=13,
    languages=("common", "druidic", "elvish", "sylvan"),
    cr="9",
    xp=5000,
    proficiency_bonus=4,
    attacks=(
        Attack("slam", "Slam", "melee", 10, 3, 6, 6, "bludgeoning", reach_feet=5),
        Attack(
            "hail_of_bark",
            "Hail of Bark",
            "ranged_weapon",
            10,
            4,
            10,
            6,
            "piercing",
            reach_feet=0,
            range_feet=180,
            long_range_feet=180,
        ),
    ),
    multiattack=("slam", "slam"),
    traits=("siege_monster", "animate_trees"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2203 Pixie Village canopy guardian (RTF L378–379)",
)

# Monsters -> Ghost (pp. 284–285, rules/SRD_CC_v5.2.pdf)
GHOST = NortheastWildsBlock(
    id="cursed_ghost",
    srd_ref="Ghost",
    page=284,  # Spans pp. 284–285 in rules/SRD_CC_v5.2.pdf
    size="medium",
    creature_type="undead",
    armor_class=11,
    hp=45,
    hit_dice="10d8",
    speed_feet=5,
    fly_feet=40,
    hover=True,
    footprint_squares=1,
    scores=(7, 13, 10, 10, 12, 17),
    saves=dict(STR=-2, DEX=1, CON=0, INT=0, WIS=1, CHA=3),
    initiative=1,
    damage_resistances=(
        "acid",
        "bludgeoning",
        "cold",
        "fire",
        "lightning",
        "piercing",
        "slashing",
        "thunder",
    ),
    damage_immunities=("necrotic", "poison"),
    condition_immunities=(
        "charmed",
        "exhaustion",
        "frightened",
        "grappled",
        "paralyzed",
        "petrified",
        "poisoned",
        "prone",
        "restrained",
    ),
    darkvision_feet=60,
    passive_perception=11,
    languages=("common", "elvish"),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    incorporeal_movement=True,
    horrific_visage=HorrificVisageSpec(),
    attacks=(
        Attack("withering_touch", "Withering Touch", "melee", 5, 3, 10, 3, "necrotic", reach_feet=5),
    ),
    multiattack=("withering_touch", "withering_touch"),
    traits=("ethereal_sight", "incorporeal_movement", "horrific_visage"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2201 Cursed Black-Stone Castle full-moon curse haunts (RTF L376–377)",
)

# Monsters -> Ankheg (p. 256, rules/SRD_CC_v5.2.pdf)
ANKHEG = NortheastWildsBlock(
    id="ankheg",
    srd_ref="Ankheg",
    page=256,
    size="large",
    creature_type="monstrosity",
    armor_class=14,
    hp=45,
    hit_dice="6d10 + 12",
    speed_feet=30,
    burrow_feet=10,
    footprint_squares=2,
    scores=(17, 11, 14, 1, 13, 6),
    saves=dict(STR=3, DEX=0, CON=2, INT=-5, WIS=1, CHA=-2),
    initiative=0,
    darkvision_feet=60,
    tremorsense_feet=60,
    passive_perception=11,
    languages=(),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    grapple_on_hit_dc=13,
    advantage_vs_grappled=True,
    acid_spray=AcidSpraySpec(name="Acid Spray", line_feet=30, save_dc=12, damage_dice=4, damage_die=6, recharge_min=6),
    attacks=(
        Attack(
            "bite",
            "Bite",
            "melee",
            5,
            2,
            6,
            3,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 6, 0, "acid"),
        ),
    ),
    multiattack=("bite",),
    traits=("tunneler", "acid_spray", "mandible_grapple"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2401 Giant Ant Warrens formic-acid soldiers (RTF L384–385)",
)

# Animals -> Giant Scorpion (p. 350, rules/SRD_CC_v5.2.pdf)
GIANT_SCORPION = NortheastWildsBlock(
    id="giant_scorpion",
    srd_ref="Giant Scorpion",
    page=350,
    size="large",
    creature_type="beast",
    armor_class=15,
    hp=52,
    hit_dice="7d10 + 14",
    speed_feet=40,
    footprint_squares=2,
    scores=(16, 13, 15, 1, 9, 3),
    saves=dict(STR=3, DEX=1, CON=2, INT=-5, WIS=-1, CHA=-4),
    initiative=1,
    blindsight_feet=60,
    passive_perception=9,
    languages=(),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    grapple_on_hit_dc=13,
    attacks=(
        Attack("claw", "Claw", "melee", 5, 1, 6, 3, "bludgeoning", reach_feet=5),
        Attack(
            "sting",
            "Sting",
            "melee",
            5,
            1,
            8,
            3,
            "piercing",
            reach_feet=5,
            rider=Rider(2, 10, 0, "poison"),
        ),
    ),
    multiattack=("claw", "claw", "sting"),
    traits=("blindsight", "claw_grapple"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2401 Giant Ant Warrens mandible brood guards (RTF L384–385)",
)

# Monsters -> Stone Golem (p. 327, rules/SRD_CC_v5.2.pdf)
# Uses unique block id ``cube_stone_golem`` so lookup never collides with Smoking Bay's
# internal Stone Golem template while keeping every SRD 5.2 statistic 100% verbatim.
STONE_GOLEM = NortheastWildsBlock(
    id="cube_stone_golem",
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
    languages=("common", "elvish", "draconic"),
    cr="10",
    xp=5900,
    proficiency_bonus=4,
    magic_resistance=True,
    bonus_slow=BonusSlowSpec(),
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
    traits=("immutable_form", "magic_resistance", "slow_recharge"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.2401 Buried 10'×10'×10' Cube threshold sentinel (RTF L384–385; 1309/1709 stone link)",
)

# ---------------------------------------------------------------------------
# Reused Species-Tagged Orc War-Captain (Exact Gladiator p. 286 + Orc p. 86)
# ---------------------------------------------------------------------------

ORC_RAVINE_WARCHIEF = _with_species(
    GLADIATOR,
    block_id="orc_ravine_warchief",
    species_overlay="orc",
    source_anchor="blackmarsh.hex.2306 Berserkers Surrounded by Orcs (30 Bloodcrusher orcs, RTF L382–383)",
    extra_languages=("orcish",),
)

# ---------------------------------------------------------------------------
# Transparent X1 Adaptation — 2401 Giant Ant Queen (CR 6, Huge 3×3)
# ---------------------------------------------------------------------------

GIANT_ANT_QUEEN = NortheastWildsBlock(
    id="giant_ant_queen",
    srd_ref="Ankheg",
    page=256,
    size="huge",
    creature_type="monstrosity",
    armor_class=16,
    hp=133,
    hit_dice="14d10 + 56",
    speed_feet=35,
    burrow_feet=20,
    footprint_squares=3,
    scores=(20, 12, 18, 3, 14, 7),
    saves=dict(STR=5, DEX=1, CON=4, INT=-4, WIS=2, CHA=-2),
    initiative=1,
    damage_resistances=("acid",),
    darkvision_feet=60,
    tremorsense_feet=60,
    passive_perception=12,
    languages=(),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    grapple_on_hit_dc=15,
    advantage_vs_grappled=True,
    acid_spray=AcidSpraySpec(
        name="Formic Acid Spray",
        line_feet=30,
        save_dc=15,
        damage_dice=6,
        damage_die=6,
        recharge_min=5,
    ),
    attacks=(
        Attack(
            "mandible_crush",
            "Mandible Crush",
            "melee",
            8,
            2,
            8,
            5,
            "slashing",
            reach_feet=10,
            rider=Rider(1, 8, 0, "acid"),
        ),
    ),
    multiattack=("mandible_crush", "mandible_crush"),
    traits=("tunneler", "acid_spray", "mandible_grapple"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "X1-reviewed CR 6 Huge Monstrosity representing the 2401 Giant Ant Queen "
        "built strictly on Ankheg (p. 256, Acid Spray + Grapple Bite), Giant Scorpion "
        "(p. 350, chitinous brood defense), and Bulette (p. 269, subterranean burrowing durability)."
    ),
    source_anchor="blackmarsh.hex.2401 Giant Ant Warrens Queen's Chamber (RTF L384–385)",
)


# ---------------------------------------------------------------------------
# Registries, Sprite Mapping & Mechanical Helpers
# ---------------------------------------------------------------------------

NORTHEAST_WILDS_BLOCKS: tuple[NortheastWildsBlock, ...] = (
    SPRITE,
    TREANT,
    GHOST,
    ANKHEG,
    GIANT_SCORPION,
    STONE_GOLEM,
    GIANT_ANT_QUEEN,
)

NORTHEAST_WILDS_BY_ID: dict[str, NortheastWildsBlock] = {
    b.id: b for b in NORTHEAST_WILDS_BLOCKS
}

NORTHEAST_WILDS_SPRITE_KINDS: dict[str, str] = {
    "pixie_sprite": "pixie_sprite",
    "treant": "treant",
    "cursed_ghost": "cursed_ghost",
    "ankheg": "giant_ant",
    "giant_scorpion": "giant_ant",
    "giant_ant_queen": "giant_ant",
    "cube_stone_golem": "stone_golem",
    "stone_golem": "stone_golem",
    "orc_ravine_warchief": "king_suduk",
    "orc_bruiser": "orc_warrior",
    "orc_berserker": "orc_warrior",
    "orc_guard_veteran": "orc_warrior",
    "wraith": "wraith",
    "wight": "wight",
}


def resolve_northeast_wilds_creature(
    creature_id: str,
) -> NortheastWildsBlock | RavenBlock | LegacyBlock | DrainBlock:
    """Resolve any Northeast Wilds & Crimson Hills creature by id (including reused SRD 5.2 blocks)."""
    if creature_id in {"stone_golem", "cube_stone_golem"}:
        return STONE_GOLEM
    if creature_id == "orc_ravine_warchief":
        return ORC_RAVINE_WARCHIEF
    if creature_id == "orc_bruiser":
        return ORC_BRUISER
    if creature_id == "orc_berserker":
        return ORC_BERSERKER
    if creature_id == "orc_guard_veteran":
        return ORC_GUARD_VETERAN
    if creature_id == "wraith":
        return WRAITH
    if creature_id == "wight":
        return WIGHT
    block = NORTHEAST_WILDS_BY_ID.get(creature_id)
    if block is None:
        raise KeyError(f"unknown_northeast_wilds_creature:{creature_id}")
    return block


def roll_recharge(dice: Any, recharge_min: int) -> bool:
    """SRD 5.2 Recharge X–6 roll on 1d6."""
    return int(dice.roll(1, 6)) >= int(recharge_min)


def apply_northeast_wilds_block(
    unit: Any,
    block: NortheastWildsBlock,
) -> Any:
    """Overlay an exact SRD 5.2 NortheastWildsBlock onto a live tactical Unit."""
    apply_block(unit, block)
    unit.footprint_w = block.footprint_squares
    unit.footprint_h = block.footprint_squares
    effective_speed = max(block.speed_feet, block.fly_feet)
    unit.speed_feet = effective_speed
    unit.movement_max = max(1, effective_speed // 5)
    unit.movement_remaining = unit.movement_max
    unit.damage_vulnerabilities = list(block.damage_vulnerabilities)
    unit.damage_resistances = list(block.damage_resistances)
    unit.damage_immunities = list(block.damage_immunities)
    unit.condition_immunities = list(block.condition_immunities)
    unit.darkvision_feet = block.darkvision_feet
    if hasattr(unit, "languages"):
        unit.languages = list(block.languages)

    meta = dict(getattr(unit, "spell_modifiers", None) or {})
    meta["northeast_wilds_traits"] = {
        "magic_resistance": block.magic_resistance,
        "incorporeal_movement": block.incorporeal_movement,
        "enchanting_bow_charmed": block.enchanting_bow_charmed,
        "at_will_invisibility": block.at_will_invisibility,
        "grapple_on_hit_dc": block.grapple_on_hit_dc,
        "advantage_vs_grappled": block.advantage_vs_grappled,
        "acid_spray_ready": block.acid_spray is not None,
        "horrific_visage_used": False,
        "slow_ready": block.bonus_slow is not None,
    }
    unit.spell_modifiers = meta
    return unit
