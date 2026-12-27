"""Exact SRD 5.2 stat blocks for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9).

Every numeric value for unmodified SRD 5.2 blocks is transcribed verbatim from
``rules/SRD_CC_v5.2.pdf`` (CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Monsters -> Fire Elemental (pp. 281–282):
  * ``Fire Elemental`` (CR 5, Large 2×2 Elemental, AC 13, Initiative +3, HP 93, 11d10 + 33,
    Speed 50, Resist Bludgeoning/Piercing/Slashing, Immune Fire/Poison & Exhaustion/Grappled/
    Paralyzed/Petrified/Poisoned/Prone/Restrained/Unconscious, Darkvision 60, Primordial [Ignan];
    Fire Aura 10-ft end-of-turn 1d10 Fire + burning; Fire Form; Water Susceptibility 1d6 Cold
    per 5 ft in water / gallon splashed; Multiattack 2× Burn +6 reach 5 ft 2d6+3 Fire + burning)
    — 0605 Planar Fire Breach (closes Rumor 03).
- Monsters -> Salamander (p. 318):
  * ``Salamander`` (CR 5, Large 2×2 Elemental, AC 15, Initiative +2, HP 90, 12d10 + 24,
    Speed 30 / Climb 30, Vulnerability Cold, Immunity Fire, Darkvision 60, Primordial [Ignan];
    Fire Aura 5-ft end-of-turn 2d6 Fire to chosen creatures; Multiattack 2× Flame Spear +7
    reach 5 ft or range 20/60 ft returning 2d8+4 Piercing + 2d6 Fire, replacing one with
    Constrict DC 15 STR within 10 ft 2d6+4 Bludgeoning + 2d6 Fire + Grappled escape DC 14 +
    Restrained) — 0605 Planar Fire Breach vanguard.
- Animals -> Giant Constrictor Snake (p. 347):
  * ``Giant Constrictor Snake`` (CR 2, Huge 3×3 Beast, AC 12, Initiative +2, HP 60, 8d12 + 8,
    Speed 30 / Swim 30, Perception +2, Blindsight 10; Multiattack Bite +6 reach 10 ft
    2d6+4 Piercing + Constrict DC 14 STR within 10 ft 2d8+4 Bludgeoning + Grappled escape
    DC 14) — 0302 Rednut River Snake Dens & 0608 Ashdown creek bank.
- Animals -> Giant Venomous Snake (p. 351):
  * ``Giant Venomous Snake`` (CR 1/4, Medium 1×1 Beast, AC 14, Initiative +4, HP 11, 2d8 + 2,
    Speed 40 / Swim 40, Perception +2, Blindsight 10; Bite +6 reach 10 ft 1d4+4 Piercing +
    1d8 Poison) — 0608 Ashdown creek bank & 0302 Rednut River.
- Animals -> Swarm of Venomous Snakes (p. 359):
  * ``Swarm of Venomous Snakes`` (CR 2, Medium 1×1 Swarm, AC 14, Initiative +4, HP 36, 8d8,
    Speed 30 / Swim 30, Resist Bludgeoning/Piercing/Slashing, Immune Charmed/Frightened/
    Grappled/Paralyzed/Petrified/Prone/Restrained/Stunned, Blindsight 10; Bites +6 reach 5 ft
    1d8+4 Piercing [1d4+4 if Bloodied] + 3d6 Poison) — 0302 Rednut River Snake Dens.
- Reused verbatim unmodified SRD 5.2 blocks (zero duplication):
  * ``Ochre Jelly`` (CR 2, p. 309) & ``Black Pudding`` (CR 4, pp. 262–263) from
    ``srd/creatures_borders.py`` — 0409 Strangeholms spillover from 0309 Ruined Wizard's Keep.
  * ``Griffon`` (CR 2, p. 292) & ``Hippogriff`` (CR 1, p. 295) from ``srd/creatures_ostrobard.py``
    — 0302 Rednut River autumn rednut swoopers.
  * ``Bandit Captain`` (CR 2, pp. 258–259) & ``Pirate`` (CR 1, p. 311) from
    ``srd/creatures_southern_frontier.py`` — 0610 Sack Market extortion ring.

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.creatures_borders import BLACK_PUDDING, OCHRE_JELLY, BordersBlock
from srd.creatures_ostrobard import GRIFFON, HIPPOGRIFF, OstrobardBlock
from srd.creatures_southern_frontier import BANDIT_CAPTAIN, PIRATE, SouthernFrontierBlock
from srd.monsters import Attack, Rider, StatBlock, apply_block


@dataclass(frozen=True)
class FireAuraSpec:
    """End-of-turn Fire Aura emanation (Fire Elemental p. 281 / Salamander p. 318)."""

    radius_feet: int
    damage_dice: int
    damage_die: int
    applies_burning: bool = False
    friendly_selective: bool = False


@dataclass(frozen=True)
class ConstrictSpec:
    """Save-based Constrict action (Giant Constrictor Snake p. 347 / Salamander p. 318)."""

    id: str = "constrict"
    name: str = "Constrict"
    reach_feet: int = 10
    save_dc: int = 14
    escape_dc: int = 14
    max_target_sizes: tuple[str, ...] = ("tiny", "small", "medium", "large")
    bludgeoning_dice: int = 2
    bludgeoning_die: int = 8
    bludgeoning_modifier: int = 4
    fire_dice: int = 0
    fire_die: int = 0
    applies_restrained: bool = False


@dataclass(frozen=True)
class GreywoodsShireBlock(StatBlock):
    """Exact verbatim SRD 5.2 creature block for Greywoods, Stardell Falls & the Halfling Shire."""

    damage_vulnerabilities: tuple[str, ...] = ()
    damage_resistances: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    climb_feet: int = 0
    swim_feet: int = 0
    darkvision_feet: int = 0
    blindsight_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    fire_aura: FireAuraSpec | None = None
    burn_applies_burning: bool = False
    fire_form: bool = False
    water_susceptibility_cold_dice: int = 0
    constrict: ConstrictSpec | None = None
    swarm_bloodied_die: int = 0
    is_swarm: bool = False
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

FIRE_ELEMENTAL = GreywoodsShireBlock(
    id="fire_elemental",
    srd_ref="Fire Elemental",
    page=281,  # Spans pp. 281–282 in rules/SRD_CC_v5.2.pdf
    size="large",
    creature_type="elemental",
    armor_class=13,
    hp=93,
    hit_dice="11d10 + 33",
    speed_feet=50,
    footprint_squares=2,
    scores=(10, 17, 16, 6, 10, 7),
    saves=dict(STR=0, DEX=3, CON=3, INT=-2, WIS=0, CHA=-2),
    initiative=3,
    damage_resistances=("bludgeoning", "piercing", "slashing"),
    damage_immunities=("fire", "poison"),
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
    languages=("primordial",),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    fire_aura=FireAuraSpec(radius_feet=10, damage_dice=1, damage_die=10, applies_burning=True, friendly_selective=False),
    burn_applies_burning=True,
    fire_form=True,
    water_susceptibility_cold_dice=1,
    attacks=(
        Attack("burn", "Burn", "melee", 6, 2, 6, 3, "fire", reach_feet=5),
    ),
    multiattack=("burn", "burn"),
    traits=("fire_aura", "fire_form", "illumination", "water_susceptibility"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0605 Planar Fire Breach (12 flame demons / Fire Elementals, RTF L192–193; Rumor 03 L129)",
)

SALAMANDER = GreywoodsShireBlock(
    id="salamander",
    srd_ref="Salamander",
    page=318,
    size="large",
    creature_type="elemental",
    armor_class=15,
    hp=90,
    hit_dice="12d10 + 24",
    speed_feet=30,
    climb_feet=30,
    footprint_squares=2,
    scores=(18, 14, 15, 11, 10, 12),
    saves=dict(STR=4, DEX=2, CON=2, INT=0, WIS=0, CHA=1),
    initiative=2,
    damage_vulnerabilities=("cold",),
    damage_immunities=("fire",),
    darkvision_feet=60,
    passive_perception=10,
    languages=("primordial",),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    fire_aura=FireAuraSpec(radius_feet=5, damage_dice=2, damage_die=6, applies_burning=False, friendly_selective=True),
    constrict=ConstrictSpec(
        id="constrict",
        name="Constrict",
        reach_feet=10,
        save_dc=15,
        escape_dc=14,
        max_target_sizes=("tiny", "small", "medium", "large"),
        bludgeoning_dice=2,
        bludgeoning_die=6,
        bludgeoning_modifier=4,
        fire_dice=2,
        fire_die=6,
        applies_restrained=True,
    ),
    attacks=(
        Attack(
            "flame_spear",
            "Flame Spear",
            "melee",
            7,
            2,
            8,
            4,
            "piercing",
            reach_feet=5,
            rider=Rider(2, 6, 0, "fire"),
        ),
        Attack(
            "flame_spear_thrown",
            "Flame Spear (Thrown)",
            "ranged_weapon",
            7,
            2,
            8,
            4,
            "piercing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
            rider=Rider(2, 6, 0, "fire"),
        ),
    ),
    multiattack=("flame_spear", "constrict"),
    traits=("fire_aura", "constrict_restrained", "cold_vulnerability"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0605 Planar Fire Breach elemental vanguard (RTF L192–193; Rumor 03 L129)",
)

GIANT_CONSTRICTOR_SNAKE = GreywoodsShireBlock(
    id="giant_constrictor_snake",
    srd_ref="Giant Constrictor Snake",
    page=347,
    size="huge",
    creature_type="beast",
    armor_class=12,
    hp=60,
    hit_dice="8d12 + 8",
    speed_feet=30,
    swim_feet=30,
    footprint_squares=3,
    scores=(19, 14, 12, 1, 10, 3),
    saves=dict(STR=4, DEX=2, CON=1, INT=-5, WIS=0, CHA=-4),
    initiative=2,
    skills=dict(perception=2),
    blindsight_feet=10,
    passive_perception=12,
    languages=(),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    constrict=ConstrictSpec(
        id="constrict",
        name="Constrict",
        reach_feet=10,
        save_dc=14,
        escape_dc=14,
        max_target_sizes=("tiny", "small", "medium", "large"),
        bludgeoning_dice=2,
        bludgeoning_die=8,
        bludgeoning_modifier=4,
        fire_dice=0,
        fire_die=0,
        applies_restrained=False,
    ),
    attacks=(
        Attack("bite", "Bite", "melee", 6, 2, 6, 4, "piercing", reach_feet=10),
    ),
    multiattack=("bite", "constrict"),
    traits=("constrict", "blindsight"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0302 Rednut River Snake Dens (RTF L164–165)",
)

GIANT_VENOMOUS_SNAKE = GreywoodsShireBlock(
    id="giant_venomous_snake",
    srd_ref="Giant Venomous Snake",
    page=351,
    size="medium",
    creature_type="beast",
    armor_class=14,
    hp=11,
    hit_dice="2d8 + 2",
    speed_feet=40,
    swim_feet=40,
    footprint_squares=1,
    scores=(10, 18, 13, 2, 10, 3),
    saves=dict(STR=0, DEX=4, CON=1, INT=-4, WIS=0, CHA=-4),
    initiative=4,
    skills=dict(perception=2),
    blindsight_feet=10,
    passive_perception=12,
    languages=(),
    cr="1/4",
    xp=50,
    proficiency_bonus=2,
    attacks=(
        Attack(
            "bite",
            "Bite",
            "melee",
            6,
            1,
            4,
            4,
            "piercing",
            reach_feet=10,
            rider=Rider(1, 8, 0, "poison"),
        ),
    ),
    multiattack=("bite",),
    traits=("blindsight",),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0302 Rednut River Snake Dens & 0608 Ashdown creek (RTF L164–165)",
)

SWARM_OF_VENOMOUS_SNAKES = GreywoodsShireBlock(
    id="swarm_of_venomous_snakes",
    srd_ref="Swarm of Venomous Snakes",
    page=359,
    size="medium",
    creature_type="beast",
    armor_class=14,
    hp=36,
    hit_dice="8d8",
    speed_feet=30,
    swim_feet=30,
    footprint_squares=1,
    scores=(8, 18, 11, 1, 10, 3),
    saves=dict(STR=-1, DEX=4, CON=0, INT=-5, WIS=0, CHA=-4),
    initiative=4,
    damage_resistances=("bludgeoning", "piercing", "slashing"),
    condition_immunities=(
        "charmed",
        "frightened",
        "grappled",
        "paralyzed",
        "petrified",
        "prone",
        "restrained",
        "stunned",
    ),
    blindsight_feet=10,
    passive_perception=10,
    languages=(),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    swarm_bloodied_die=4,
    is_swarm=True,
    attacks=(
        Attack(
            "bites",
            "Bites",
            "melee",
            6,
            1,
            8,
            4,
            "piercing",
            reach_feet=5,
            rider=Rider(3, 6, 0, "poison"),
        ),
    ),
    multiattack=("bites",),
    traits=("swarm", "blindsight"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.0302 Rednut River Snake Dens brood swarm (RTF L164–165)",
)


# ---------------------------------------------------------------------------
# Registries, Sprite Mapping & Mechanical Helpers
# ---------------------------------------------------------------------------

GREYWOODS_SHIRE_BLOCKS: tuple[GreywoodsShireBlock, ...] = (
    FIRE_ELEMENTAL,
    SALAMANDER,
    GIANT_CONSTRICTOR_SNAKE,
    GIANT_VENOMOUS_SNAKE,
    SWARM_OF_VENOMOUS_SNAKES,
)

GREYWOODS_SHIRE_BY_ID: dict[str, GreywoodsShireBlock] = {
    b.id: b for b in GREYWOODS_SHIRE_BLOCKS
}

GREYWOODS_SHIRE_SPRITE_KINDS: dict[str, str] = {
    "fire_elemental": "fire_elemental",
    "salamander": "salamander",
    "giant_constrictor_snake": "giant_constrictor_snake",
    "giant_venomous_snake": "giant_constrictor_snake",
    "swarm_of_venomous_snakes": "giant_constrictor_snake",
    "ochre_jelly": "ochre_jelly",
    "black_pudding": "black_pudding",
    "griffon": "griffon",
    "hippogriff": "hippogriff",
    "sf_bandit_captain": "bandit_short_sword",
    "bandit_captain": "bandit_short_sword",
    "sf_pirate": "river_bandit",
    "pirate": "river_bandit",
}


def resolve_greywoods_shire_creature(
    creature_id: str,
) -> GreywoodsShireBlock | BordersBlock | OstrobardBlock | SouthernFrontierBlock:
    """Resolve any Greywoods & Halfling Shire creature by id (including reused SRD 5.2 blocks)."""
    if creature_id == "ochre_jelly":
        return OCHRE_JELLY
    if creature_id == "black_pudding":
        return BLACK_PUDDING
    if creature_id == "griffon":
        return GRIFFON
    if creature_id == "hippogriff":
        return HIPPOGRIFF
    if creature_id in {"bandit_captain", "sf_bandit_captain"}:
        return BANDIT_CAPTAIN
    if creature_id in {"pirate", "sf_pirate"}:
        return PIRATE
    block = GREYWOODS_SHIRE_BY_ID.get(creature_id)
    if block is None:
        raise KeyError(f"unknown_greywoods_shire_creature:{creature_id}")
    return block


def is_water_susceptible_fire_elemental(unit: Any) -> bool:
    """True when unit carries SRD 5.2 Fire Elemental Water Susceptibility (p. 282)."""
    if unit is None:
        return False
    meta = getattr(unit, "spell_modifiers", None) or {}
    gw = meta.get("greywoods_shire_traits")
    return bool(isinstance(gw, dict) and int(gw.get("water_susceptibility_cold_dice", 0)) > 0)


def apply_greywoods_shire_block(
    unit: Any,
    block: GreywoodsShireBlock,
) -> Any:
    """Overlay an exact SRD 5.2 GreywoodsShireBlock onto a live tactical Unit."""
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

    meta = dict(getattr(unit, "spell_modifiers", None) or {})
    meta["greywoods_shire_traits"] = {
        "fire_aura": (
            {
                "radius_feet": block.fire_aura.radius_feet,
                "damage_dice": block.fire_aura.damage_dice,
                "damage_die": block.fire_aura.damage_die,
                "applies_burning": block.fire_aura.applies_burning,
                "friendly_selective": block.fire_aura.friendly_selective,
            }
            if block.fire_aura is not None
            else None
        ),
        "burn_applies_burning": block.burn_applies_burning,
        "fire_form": block.fire_form,
        "water_susceptibility_cold_dice": block.water_susceptibility_cold_dice,
        "constrict": (
            {
                "reach_feet": block.constrict.reach_feet,
                "save_dc": block.constrict.save_dc,
                "escape_dc": block.constrict.escape_dc,
                "bludgeoning_dice": block.constrict.bludgeoning_dice,
                "bludgeoning_die": block.constrict.bludgeoning_die,
                "bludgeoning_modifier": block.constrict.bludgeoning_modifier,
                "fire_dice": block.constrict.fire_dice,
                "fire_die": block.constrict.fire_die,
                "applies_restrained": block.constrict.applies_restrained,
            }
            if block.constrict is not None
            else None
        ),
        "swarm_bloodied_die": block.swarm_bloodied_die,
        "is_swarm": block.is_swarm,
    }
    unit.spell_modifiers = meta
    return unit
