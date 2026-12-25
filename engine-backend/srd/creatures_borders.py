"""Exact SRD 5.2 creature stat blocks & trait resolvers for Blackmarsh Borders (L5–7).

Every numeric value and rule below is transcribed directly from `rules/SRD_CC_v5.2.pdf`
(CC-BY-4.0; verbatim attribution in `NOTICE`):
- Monsters -> Bandits: Bandit (p. 258), Bandit Captain (pp. 258–259)
- Monsters -> Black Pudding (pp. 262–263)
- Monsters -> Gladiator (p. 286)
- Monsters -> Guards: Guard, Guard Captain (p. 293)
- Monsters -> Knight (p. 299; note: printed under errant "Iron Golem" heading in SRD 5.2 PDF)
- Monsters -> Noble (p. 309)
- Monsters -> Ochre Jelly (p. 309)
- Monsters -> Scout (p. 319)
- Monsters -> Toughs: Tough, Tough Boss (p. 329)
- Monsters -> Troll & Troll Limb (p. 330)
- Monsters -> Warriors: Warrior Veteran (p. 334)

Standalone module: does not alter frozen `srd/monsters.py`, `srd/monsters_v5.py`,
`srd/monsters_v6.py`, `srd/sheets.py`, or `models.py`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from srd.monsters import Attack, Rider, StatBlock, apply_block


# ---------------------------------------------------------------------------
# Extended immutable StatBlock for Borders creatures
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ShieldBashSpec:
    """Gladiator Shield Bash (p. 286, rules/SRD_CC_v5.2.pdf)."""

    ability: Literal["STR"] = "STR"
    dc: int = 15
    reach_feet: int = 5
    dice: int = 2
    die: int = 4
    modifier: int = 4
    damage_type: str = "bludgeoning"
    prone_max_size: tuple[str, ...] = ("tiny", "small", "medium")


@dataclass(frozen=True)
class RegenerationSpec:
    """Troll (15 HP) & Troll Limb (5 HP) Regeneration (p. 330, rules/SRD_CC_v5.2.pdf)."""

    hp_per_turn: int
    suppressed_by: tuple[str, ...] = ("acid", "fire")


@dataclass(frozen=True)
class SplitSpec:
    """Ochre Jelly (p. 309) & Black Pudding (pp. 262–263) Reaction Split."""

    min_hp: int = 10
    eligible_sizes: tuple[str, ...] = ("large", "medium")
    trigger_damage_types: tuple[str, ...] = ("lightning", "slashing")
    trigger_on_bloodied: bool = True


@dataclass(frozen=True)
class BordersBlock(StatBlock):
    """Exact SRD 5.2 block with L5–7 traits, senses, climb speed, and footprints."""

    damage_resistances: tuple[str, ...] = ()
    blindsight_feet: int = 0
    climb_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    regeneration: RegenerationSpec | None = None
    loathsome_limbs_per_day: int = 0
    split: SplitSpec | None = None
    corrosive_form: bool = False
    dissolving_armor_on_hit: bool = False
    parry_ac_bonus: int = 0
    pack_tactics: bool = False
    bonus_charge: bool = False
    shield_bash: ShieldBashSpec | None = None
    push_feet_on_hit: dict[str, int] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Exact SRD 5.2 Monster & Humanoid Stat Blocks (`rules/SRD_CC_v5.2.pdf`)
# ---------------------------------------------------------------------------


# Monsters -> Troll (p. 330, rules/SRD_CC_v5.2.pdf)
TROLL = BordersBlock(
    id="troll",
    srd_ref="Troll",
    page=330,
    size="large",
    creature_type="giant",
    armor_class=15,
    hp=94,
    hit_dice="9d10 + 45",
    speed_feet=30,
    scores=(18, 13, 20, 7, 9, 7),
    saves=dict(STR=4, DEX=1, CON=5, INT=-2, WIS=-1, CHA=-2),
    initiative=1,
    skills=dict(perception=5),
    darkvision_feet=60,
    passive_perception=15,
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    footprint_squares=2,
    languages=("giant",),
    attacks=(
        Attack("rend", "Rend", "melee", 7, 2, 6, 4, "slashing", reach_feet=10),
    ),
    multiattack=("rend", "rend", "rend"),
    traits=("loathsome_limbs", "regeneration", "charge"),
    regeneration=RegenerationSpec(hp_per_turn=15, suppressed_by=("acid", "fire")),
    loathsome_limbs_per_day=4,
    bonus_charge=True,
)

# Monsters -> Troll Limb (p. 330, rules/SRD_CC_v5.2.pdf)
TROLL_LIMB = BordersBlock(
    id="troll_limb",
    srd_ref="Troll Limb",
    page=330,
    size="small",
    creature_type="giant",
    armor_class=13,
    hp=14,
    hit_dice="4d6",
    speed_feet=20,
    scores=(18, 12, 10, 1, 9, 1),
    saves=dict(STR=4, DEX=1, CON=0, INT=-5, WIS=-1, CHA=-5),
    initiative=1,
    darkvision_feet=60,
    passive_perception=9,
    cr="1/2",
    xp=100,
    proficiency_bonus=2,
    footprint_squares=1,
    attacks=(
        Attack("rend", "Rend", "melee", 6, 2, 4, 4, "slashing", reach_feet=5),
    ),
    traits=("regeneration", "troll_spawn"),
    regeneration=RegenerationSpec(hp_per_turn=5, suppressed_by=("acid", "fire")),
)

# Monsters -> Ochre Jelly (p. 309, rules/SRD_CC_v5.2.pdf)
OCHRE_JELLY = BordersBlock(
    id="ochre_jelly",
    srd_ref="Ochre Jelly",
    page=309,
    size="large",
    creature_type="ooze",
    armor_class=8,
    hp=52,
    hit_dice="7d10 + 14",
    speed_feet=20,
    climb_feet=20,
    scores=(15, 6, 14, 2, 6, 1),
    saves=dict(STR=2, DEX=-2, CON=2, INT=-4, WIS=-2, CHA=-5),
    initiative=-2,
    damage_resistances=("acid",),
    damage_immunities=("lightning", "slashing"),
    condition_immunities=(
        "charmed",
        "deafened",
        "exhaustion",
        "frightened",
        "grappled",
        "prone",
        "restrained",
    ),
    blindsight_feet=60,
    passive_perception=8,
    cr="2",
    xp=450,
    proficiency_bonus=2,
    footprint_squares=2,
    attacks=(
        Attack("pseudopod", "Pseudopod", "melee", 4, 3, 6, 2, "acid", reach_feet=5),
    ),
    traits=("amorphous", "spider_climb", "split"),
    split=SplitSpec(),
)

# Monsters -> Black Pudding (pp. 262–263, rules/SRD_CC_v5.2.pdf)
BLACK_PUDDING = BordersBlock(
    id="black_pudding",
    srd_ref="Black Pudding",
    page=262,
    size="large",
    creature_type="ooze",
    armor_class=7,
    hp=68,
    hit_dice="8d10 + 24",
    speed_feet=20,
    climb_feet=20,
    scores=(16, 5, 16, 1, 6, 1),
    saves=dict(STR=3, DEX=-3, CON=3, INT=-5, WIS=-2, CHA=-5),
    initiative=-3,
    damage_immunities=("acid", "cold", "lightning", "slashing"),
    condition_immunities=(
        "charmed",
        "deafened",
        "exhaustion",
        "frightened",
        "grappled",
        "prone",
        "restrained",
    ),
    blindsight_feet=60,
    passive_perception=8,
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    footprint_squares=2,
    attacks=(
        Attack(
            "dissolving_pseudopod",
            "Dissolving Pseudopod",
            "melee",
            5,
            4,
            6,
            3,
            "acid",
            reach_feet=10,
        ),
    ),
    traits=("amorphous", "corrosive_form", "spider_climb", "split"),
    split=SplitSpec(),
    corrosive_form=True,
    dissolving_armor_on_hit=True,
)

# Monsters -> Bandits -> Bandit (p. 258, rules/SRD_CC_v5.2.pdf)
BANDIT = BordersBlock(
    id="bandit",
    srd_ref="Bandit",
    page=258,
    size="medium",
    creature_type="humanoid",
    armor_class=12,
    hp=11,
    hit_dice="2d8 + 2",
    speed_feet=30,
    scores=(11, 12, 12, 10, 10, 10),
    saves=dict(STR=0, DEX=1, CON=1, INT=0, WIS=0, CHA=0),
    initiative=1,
    passive_perception=10,
    gear=("leather", "light_crossbow", "scimitar"),
    cr="1/8",
    xp=25,
    proficiency_bonus=2,
    languages=("common", "thieves_cant"),
    attacks=(
        Attack("scimitar", "Scimitar", "melee", 3, 1, 6, 1, "slashing", reach_feet=5),
        Attack(
            "light_crossbow",
            "Light Crossbow",
            "ranged_weapon",
            3,
            1,
            8,
            1,
            "piercing",
            reach_feet=0,
            range_feet=80,
            long_range_feet=320,
        ),
    ),
)

# Monsters -> Bandits -> Bandit Captain (pp. 258–259, rules/SRD_CC_v5.2.pdf)
BANDIT_CAPTAIN = BordersBlock(
    id="bandit_captain",
    srd_ref="Bandit Captain",
    page=258,
    size="medium",
    creature_type="humanoid",
    armor_class=15,
    hp=52,
    hit_dice="8d8 + 16",
    speed_feet=30,
    scores=(15, 16, 14, 14, 11, 14),
    saves=dict(STR=4, DEX=5, CON=2, INT=2, WIS=2, CHA=2),
    initiative=3,
    skills=dict(athletics=4, deception=4),
    passive_perception=10,
    gear=("pistol", "scimitar", "studded_leather"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    languages=("common", "thieves_cant"),
    attacks=(
        Attack("scimitar", "Scimitar", "melee", 5, 1, 6, 3, "slashing", reach_feet=5),
        Attack(
            "pistol",
            "Pistol",
            "ranged_weapon",
            5,
            1,
            10,
            3,
            "piercing",
            reach_feet=0,
            range_feet=30,
            long_range_feet=90,
        ),
    ),
    multiattack=("scimitar", "scimitar"),
    traits=("parry",),
    parry_ac_bonus=2,
)

# Monsters -> Scout (p. 319, rules/SRD_CC_v5.2.pdf)
SCOUT = BordersBlock(
    id="scout",
    srd_ref="Scout",
    page=319,
    size="medium",
    creature_type="humanoid",
    armor_class=13,
    hp=16,
    hit_dice="3d8 + 3",
    speed_feet=30,
    scores=(11, 14, 12, 11, 13, 11),
    saves=dict(STR=0, DEX=2, CON=1, INT=0, WIS=1, CHA=0),
    initiative=2,
    skills=dict(nature=4, perception=5, stealth=6, survival=5),
    passive_perception=15,
    gear=("leather", "longbow", "shortsword"),
    cr="1/2",
    xp=100,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("shortsword", "Shortsword", "melee", 4, 1, 6, 2, "piercing", reach_feet=5),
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
        ),
    ),
    multiattack=("shortsword", "shortsword"),
)

# Monsters -> Guards -> Guard (p. 293, rules/SRD_CC_v5.2.pdf)
GUARD = BordersBlock(
    id="guard",
    srd_ref="Guard",
    page=293,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=11,
    hit_dice="2d8 + 2",
    speed_feet=30,
    scores=(13, 12, 12, 10, 11, 10),
    saves=dict(STR=1, DEX=1, CON=1, INT=0, WIS=0, CHA=0),
    initiative=1,
    skills=dict(perception=2),
    passive_perception=12,
    gear=("chain_shirt", "shield", "spear"),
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
)

# Monsters -> Guards -> Guard Captain (p. 293, rules/SRD_CC_v5.2.pdf)
GUARD_CAPTAIN = BordersBlock(
    id="guard_captain",
    srd_ref="Guard Captain",
    page=293,
    size="medium",
    creature_type="humanoid",
    armor_class=18,
    hp=75,
    hit_dice="10d8 + 30",
    speed_feet=30,
    scores=(18, 14, 16, 12, 14, 13),
    saves=dict(STR=4, DEX=2, CON=3, INT=1, WIS=2, CHA=1),
    initiative=4,
    skills=dict(athletics=6, perception=4),
    passive_perception=14,
    gear=("breastplate", "javelin", "longsword", "shield"),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("longsword", "Longsword", "melee", 6, 2, 10, 4, "slashing", reach_feet=5),
        Attack(
            "javelin",
            "Javelin",
            "ranged_weapon",
            6,
            3,
            6,
            4,
            "piercing",
            reach_feet=0,
            range_feet=30,
            long_range_feet=120,
        ),
    ),
    multiattack=("longsword", "longsword"),
)

# Monsters -> Noble (p. 309, rules/SRD_CC_v5.2.pdf)
NOBLE = BordersBlock(
    id="noble",
    srd_ref="Noble",
    page=309,
    size="medium",
    creature_type="humanoid",
    armor_class=15,
    hp=9,
    hit_dice="2d8",
    speed_feet=30,
    scores=(11, 12, 11, 12, 14, 16),
    saves=dict(STR=0, DEX=1, CON=0, INT=1, WIS=2, CHA=3),
    initiative=1,
    skills=dict(deception=5, insight=4, persuasion=5),
    passive_perception=12,
    gear=("breastplate", "rapier"),
    cr="1/8",
    xp=25,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("rapier", "Rapier", "melee", 3, 1, 8, 1, "piercing", reach_feet=5),
    ),
    traits=("parry",),
    parry_ac_bonus=2,
)

# Monsters -> Warriors -> Warrior Veteran (p. 334, rules/SRD_CC_v5.2.pdf)
WARRIOR_VETERAN = BordersBlock(
    id="warrior_veteran",
    srd_ref="Warrior Veteran",
    page=334,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=65,
    hit_dice="10d8 + 20",
    speed_feet=30,
    scores=(16, 13, 14, 10, 11, 10),
    saves=dict(STR=3, DEX=1, CON=2, INT=0, WIS=0, CHA=0),
    initiative=3,
    skills=dict(athletics=5, perception=2),
    passive_perception=12,
    gear=("greatsword", "heavy_crossbow", "splint"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("greatsword", "Greatsword", "melee", 5, 2, 6, 3, "slashing", reach_feet=5),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            3,
            2,
            10,
            1,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
        ),
    ),
    multiattack=("greatsword", "greatsword"),
    traits=("parry",),
    parry_ac_bonus=2,
)

# Monsters -> Knight (p. 299, printed under errant "Iron Golem" heading in SRD_CC_v5.2.pdf)
KNIGHT = BordersBlock(
    id="knight",
    srd_ref="Knight",
    page=299,
    size="medium",
    creature_type="humanoid",
    armor_class=18,
    hp=52,
    hit_dice="8d8 + 16",
    speed_feet=30,
    scores=(16, 11, 14, 11, 11, 15),
    saves=dict(STR=3, DEX=0, CON=4, INT=0, WIS=2, CHA=2),
    initiative=0,
    condition_immunities=("frightened",),
    passive_perception=10,
    gear=("greatsword", "heavy_crossbow", "plate"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack(
            "greatsword",
            "Greatsword",
            "melee",
            5,
            2,
            6,
            3,
            "slashing",
            reach_feet=5,
            rider=Rider(1, 8, 0, "radiant"),
        ),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            2,
            2,
            10,
            0,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
            rider=Rider(1, 8, 0, "radiant"),
        ),
    ),
    multiattack=("greatsword", "greatsword"),
    traits=("parry",),
    parry_ac_bonus=2,
)

# Monsters -> Toughs -> Tough (p. 329, rules/SRD_CC_v5.2.pdf)
TOUGH = BordersBlock(
    id="tough",
    srd_ref="Tough",
    page=329,
    size="medium",
    creature_type="humanoid",
    armor_class=12,
    hp=32,
    hit_dice="5d8 + 10",
    speed_feet=30,
    scores=(15, 12, 14, 10, 10, 11),
    saves=dict(STR=2, DEX=1, CON=2, INT=0, WIS=0, CHA=0),
    initiative=1,
    passive_perception=10,
    gear=("heavy_crossbow", "leather", "mace"),
    cr="1/2",
    xp=100,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("mace", "Mace", "melee", 4, 1, 6, 2, "bludgeoning", reach_feet=5),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            3,
            1,
            10,
            1,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
        ),
    ),
    traits=("pack_tactics",),
    pack_tactics=True,
)

# Monsters -> Toughs -> Tough Boss (p. 329, rules/SRD_CC_v5.2.pdf)
TOUGH_BOSS = BordersBlock(
    id="tough_boss",
    srd_ref="Tough Boss",
    page=329,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=82,
    hit_dice="11d8 + 33",
    speed_feet=30,
    scores=(17, 14, 16, 11, 10, 11),
    saves=dict(STR=5, DEX=2, CON=5, INT=0, WIS=0, CHA=2),
    initiative=2,
    passive_perception=10,
    gear=("chain_mail", "heavy_crossbow", "warhammer"),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    languages=("common",),
    attacks=(
        Attack("warhammer", "Warhammer", "melee", 5, 2, 8, 3, "bludgeoning", reach_feet=5),
        Attack(
            "heavy_crossbow",
            "Heavy Crossbow",
            "ranged_weapon",
            4,
            2,
            10,
            2,
            "piercing",
            reach_feet=0,
            range_feet=100,
            long_range_feet=400,
        ),
    ),
    multiattack=("warhammer", "warhammer"),
    traits=("pack_tactics",),
    pack_tactics=True,
    push_feet_on_hit={"warhammer": 10},
)

# Monsters -> Gladiator (p. 286, rules/SRD_CC_v5.2.pdf)
GLADIATOR = BordersBlock(
    id="gladiator",
    srd_ref="Gladiator",
    page=286,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=112,
    hit_dice="15d8 + 45",
    speed_feet=30,
    scores=(18, 15, 16, 10, 12, 15),
    saves=dict(STR=7, DEX=5, CON=6, INT=0, WIS=4, CHA=2),
    initiative=5,
    skills=dict(athletics=10, performance=5),
    passive_perception=11,
    gear=("shield", "spear", "studded_leather"),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    languages=("common",),
    attacks=(
        Attack("spear", "Spear", "melee", 7, 2, 6, 4, "piercing", reach_feet=5),
        Attack(
            "spear_thrown",
            "Spear (Thrown)",
            "ranged_weapon",
            7,
            2,
            6,
            4,
            "piercing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
        ),
    ),
    multiattack=("spear", "spear", "spear"),
    traits=("parry", "shield_bash"),
    parry_ac_bonus=3,
    shield_bash=ShieldBashSpec(),
)

BORDERS_BLOCKS: dict[str, BordersBlock] = {
    block.srd_ref: block
    for block in (
        TROLL,
        TROLL_LIMB,
        OCHRE_JELLY,
        BLACK_PUDDING,
        BANDIT,
        BANDIT_CAPTAIN,
        SCOUT,
        GUARD,
        GUARD_CAPTAIN,
        NOBLE,
        WARRIOR_VETERAN,
        KNIGHT,
        TOUGH,
        TOUGH_BOSS,
        GLADIATOR,
    )
}
BORDERS_BY_ID: dict[str, BordersBlock] = {b.id: b for b in BORDERS_BLOCKS.values()}

# Synced UnitKind values for Borders monsters (`troll`, `ochre_jelly`, `black_pudding`)
# and humanoid encounters (reusing synced humanoid sheets; `Troll Limb` reuses `troll`).
BORDERS_STANDIN_KINDS: dict[str, str] = {
    "Troll": "troll",
    "Troll Limb": "troll",
    "Ochre Jelly": "ochre_jelly",
    "Black Pudding": "black_pudding",
    "Bandit": "bandit_short_sword",
    "Bandit Captain": "river_bandit",
    "Scout": "ranger",
    "Guard": "fighter",
    "Guard Captain": "human_male_fighter_two_handed_sword",
    "Noble": "mage",
    "Warrior Veteran": "human_male_fighter_two_handed_sword",
    "Knight": "fighter",
    "Tough": "barbarian",
    "Tough Boss": "barbarian",
    "Gladiator": "human_male_fighter_two_handed_sword",
}


def resolve(srd_ref: str) -> BordersBlock:
    """Resolve an exact pinned SRD 5.2 creature name; fail loudly on unknown refs."""
    try:
        return BORDERS_BLOCKS[srd_ref]
    except KeyError as exc:
        raise ValueError(f"Unknown borders SRD reference: {srd_ref}") from exc


def block_for(unit) -> BordersBlock | None:
    return BORDERS_BY_ID.get(getattr(unit, "stat_block", "") or "")


def apply_borders_block(unit, block: BordersBlock):
    """Overlay an exact SRD 5.2 Borders block onto a fresh arena Unit."""
    if BORDERS_BY_ID.get(block.id) != block:
        raise ValueError("Only exact BordersBlock entries may use apply_borders_block.")
    apply_block(unit, block)
    from srd.checks import SKILL_ABILITY
    from srd.dice import ability_modifier

    unit.expertise_skills = [
        skill
        for skill, bonus in block.skills.items()
        if bonus == ability_modifier(getattr(unit, SKILL_ABILITY[skill])) + 2 * block.proficiency_bonus
    ]
    unit.damage_resistances = list(block.damage_resistances)
    unit.footprint_w = unit.footprint_h = block.footprint_squares
    if hasattr(unit, "languages"):
        unit.languages = list(block.languages)
    if hasattr(unit, "granted_abilities"):
        unit.granted_abilities = []
    for slot_rank in (3, 4, 5, 6):
        if hasattr(unit, f"spell_slots_{slot_rank}"):
            setattr(unit, f"spell_slots_{slot_rank}", 0)
            setattr(unit, f"spell_slots_{slot_rank}_max", 0)
    return unit


# ---------------------------------------------------------------------------
# Pure SRD 5.2 Trait Resolvers (Troll, Oozes, Humanoid Commanders)
# ---------------------------------------------------------------------------


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TrollCombatTracker(_Strict):
    """Per-combatant tracker for Troll Regeneration & Loathsome Limbs (p. 330)."""

    regen_suppressed_next_turn: bool = False
    limbs_severed_today: int = Field(default=0, ge=0, le=4)
    missing_limbs_exhaustion: int = Field(default=0, ge=0, le=4)
    turn_slashing_damage: int = Field(default=0, ge=0)


class RegenerationOutcome(_Strict):
    healed: int = 0
    died: bool = False
    was_suppressed: bool = False
    limbs_regrown: bool = False
    new_hp: int


class LoathsomeLimbOutcome(_Strict):
    severed: bool = False
    spawn_block_id: str | None = None
    exhaustion_levels: int = 0
    uses_remaining: int = 0


def record_troll_damage(
    tracker: TrollCombatTracker,
    block: BordersBlock,
    *,
    damage_type: str,
    amount: int,
) -> TrollCombatTracker:
    """Record Acid/Fire suppression and turn Slashing damage for Loathsome Limbs."""
    if amount <= 0:
        return tracker
    dtype = damage_type.strip().lower()
    if block.regeneration and dtype in block.regeneration.suppressed_by:
        tracker.regen_suppressed_next_turn = True
    if block.loathsome_limbs_per_day > 0 and dtype == "slashing":
        tracker.turn_slashing_damage += amount
    return tracker


def resolve_troll_start_of_turn(
    unit,
    block: BordersBlock,
    tracker: TrollCombatTracker,
) -> RegenerationOutcome:
    """Resolve Troll / Troll Limb Regeneration at the start of its turn (p. 330).

    - Regains 15 HP (Troll) or 5 HP (Troll Limb) unless suppressed by Acid or Fire.
    - Dies ONLY if it starts its turn with 0 HP and doesn't regenerate.
    - Regrowing Hit Points regrows missing limbs and clears missing-limb Exhaustion.
    """
    if block.regeneration is None:
        raise ValueError(f"{block.srd_ref} does not have Regeneration.")
    suppressed = tracker.regen_suppressed_next_turn
    # Suppression applies to "the troll's next turn" only, then resets.
    tracker.regen_suppressed_next_turn = False
    tracker.turn_slashing_damage = 0

    if suppressed:
        if unit.hp <= 0:
            unit.hp = 0
            unit.dead = True
            return RegenerationOutcome(healed=0, died=True, was_suppressed=True, new_hp=0)
        return RegenerationOutcome(healed=0, died=False, was_suppressed=True, new_hp=unit.hp)

    # Not suppressed: regenerates even from 0 HP!
    max_heal = max(0, unit.hp_max - unit.hp)
    healed = min(block.regeneration.hp_per_turn, max_heal)
    unit.hp += healed
    if unit.hp > 0:
        unit.dead = False
    limbs_regrown = False
    if healed > 0 and tracker.missing_limbs_exhaustion > 0:
        tracker.missing_limbs_exhaustion = 0
        limbs_regrown = True
    return RegenerationOutcome(
        healed=healed,
        died=False,
        was_suppressed=False,
        limbs_regrown=limbs_regrown,
        new_hp=unit.hp,
    )


def resolve_troll_loathsome_limbs(
    unit,
    block: BordersBlock,
    tracker: TrollCombatTracker,
) -> LoathsomeLimbOutcome:
    """Resolve Loathsome Limbs (4/Day) at end of any turn (p. 330, SRD_CC_v5.2.pdf).

    Triggers when the troll ends any turn Bloodied (0 < HP <= hp_max // 2) and took
    15+ Slashing damage during that turn.
    """
    uses_left = max(0, block.loathsome_limbs_per_day - tracker.limbs_severed_today)
    slashing = tracker.turn_slashing_damage
    tracker.turn_slashing_damage = 0
    is_bloodied = 0 < unit.hp <= (unit.hp_max // 2)
    if uses_left <= 0 or not is_bloodied or slashing < 15:
        return LoathsomeLimbOutcome(
            severed=False,
            exhaustion_levels=tracker.missing_limbs_exhaustion,
            uses_remaining=uses_left,
        )
    tracker.limbs_severed_today += 1
    tracker.missing_limbs_exhaustion = min(4, tracker.missing_limbs_exhaustion + 1)
    return LoathsomeLimbOutcome(
        severed=True,
        spawn_block_id=TROLL_LIMB.id,
        exhaustion_levels=tracker.missing_limbs_exhaustion,
        uses_remaining=max(0, block.loathsome_limbs_per_day - tracker.limbs_severed_today),
    )


# ---------------------------------------------------------------------------
# Ooze Split & Corrosive Form (pp. 262–263, p. 309, rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------


_NEXT_SMALLER_SIZE: dict[str, tuple[str, int]] = {
    "large": ("medium", 1),
    "medium": ("small", 1),
}


class SplitChildSpec(_Strict):
    block_id: str
    size: Literal["medium", "small"]
    footprint_squares: Literal[1] = 1
    hp: int = Field(ge=1)
    hp_max: int = Field(ge=1)


class OozeSplitOutcome(_Strict):
    split: bool
    reason: str
    children: list[SplitChildSpec] = Field(default_factory=list)


def resolve_ooze_split(
    unit,
    block: BordersBlock,
    *,
    trigger_damage_type: str | None = None,
    became_bloodied: bool = False,
    has_reaction: bool = True,
) -> OozeSplitOutcome:
    """Resolve Ochre Jelly (p. 309) / Black Pudding (pp. 262–263) Reaction Split.

    Trigger: While Large or Medium and has 10+ HP, it becomes Bloodied OR is subjected
    to Lightning or Slashing damage. Splits into two new oozes one size smaller with
    HP divided evenly (round down), acting on the parent's Initiative.
    """
    if block.split is None:
        return OozeSplitOutcome(split=False, reason="block_cannot_split")
    if not has_reaction:
        return OozeSplitOutcome(split=False, reason="no_reaction_available")
    size = str(getattr(unit, "size", block.size)).lower()
    if size not in block.split.eligible_sizes:
        return OozeSplitOutcome(split=False, reason="too_small_to_split")
    if unit.hp < block.split.min_hp:
        return OozeSplitOutcome(split=False, reason="below_minimum_hp")

    dtype = (trigger_damage_type or "").strip().lower()
    triggered = (became_bloodied and block.split.trigger_on_bloodied) or (
        dtype in block.split.trigger_damage_types
    )
    if not triggered:
        return OozeSplitOutcome(split=False, reason="trigger_not_met")

    child_size, child_fp = _NEXT_SMALLER_SIZE[size]
    child_hp = unit.hp // 2
    child = SplitChildSpec(
        block_id=block.id,
        size=child_size,  # type: ignore[arg-type]
        footprint_squares=child_fp,  # type: ignore[arg-type]
        hp=child_hp,
        hp_max=child_hp,
    )
    return OozeSplitOutcome(
        split=True,
        reason="bloodied" if became_bloodied else f"damage:{dtype}",
        children=[child.model_copy(), child.model_copy()],
    )


class CorrodedWeaponState(_Strict):
    item_id: str
    is_magical: bool = False
    attack_penalty: int = Field(default=0, le=0, ge=-5)
    destroyed: bool = False


class CorrosiveWeaponOutcome(_Strict):
    acid_recoil_damage: int
    weapon_penalty_applied: bool
    new_attack_penalty: int
    weapon_destroyed: bool


class CorrodedArmorState(_Strict):
    item_id: str
    base_ac: int = Field(ge=10)
    is_magical: bool = False
    ac_penalty: int = Field(default=0, le=0)
    destroyed: bool = False

    @property
    def effective_ac(self) -> int:
        return max(10, self.base_ac + self.ac_penalty)


class CorrosiveArmorOutcome(_Strict):
    armor_penalty_applied: bool
    effective_ac: int
    armor_destroyed: bool


def resolve_corrosive_form_melee_hit(
    weapon: CorrodedWeaponState,
    *,
    acid_roll_d8: int,
    dealt_damage: bool = True,
) -> CorrosiveWeaponOutcome:
    """Black Pudding Corrosive Form (p. 262, rules/SRD_CC_v5.2.pdf).

    - Melee attacker takes 1d8 Acid damage.
    - Nonmagical weapon that deals damage takes cumulative -1 attack penalty; destroyed at -5.
    """
    if not 1 <= acid_roll_d8 <= 8:
        raise ValueError("acid_roll_d8 must be in 1..8")
    penalty_applied = False
    if dealt_damage and not weapon.is_magical and not weapon.destroyed:
        weapon.attack_penalty = max(-5, weapon.attack_penalty - 1)
        penalty_applied = True
        if weapon.attack_penalty <= -5:
            weapon.destroyed = True
    return CorrosiveWeaponOutcome(
        acid_recoil_damage=acid_roll_d8,
        weapon_penalty_applied=penalty_applied,
        new_attack_penalty=weapon.attack_penalty,
        weapon_destroyed=weapon.destroyed,
    )


def resolve_corrosive_ammunition(*, is_magical: bool, dealt_damage: bool) -> bool:
    """Return True if ammunition is destroyed after hitting a Black Pudding (p. 262)."""
    return dealt_damage and not is_magical


def resolve_dissolving_pseudopod_armor(armor: CorrodedArmorState) -> CorrosiveArmorOutcome:
    """Black Pudding Dissolving Pseudopod armor corrosion (p. 262, rules/SRD_CC_v5.2.pdf).

    Nonmagical worn armor takes -1 AC penalty; destroyed if penalty reduces its AC to 10.
    """
    if armor.is_magical or armor.destroyed:
        return CorrosiveArmorOutcome(
            armor_penalty_applied=False,
            effective_ac=armor.effective_ac,
            armor_destroyed=armor.destroyed,
        )
    armor.ac_penalty -= 1
    if armor.base_ac + armor.ac_penalty <= 10:
        armor.destroyed = True
    return CorrosiveArmorOutcome(
        armor_penalty_applied=True,
        effective_ac=armor.effective_ac,
        armor_destroyed=armor.destroyed,
    )


def mend_corroded_weapon(weapon: CorrodedWeaponState) -> bool:
    """Mending removes non-destroyed weapon corrosion penalty (p. 262, rules/SRD_CC_v5.2.pdf)."""
    if weapon.destroyed or weapon.attack_penalty == 0:
        return False
    weapon.attack_penalty = 0
    return True


def mend_corroded_armor(armor: CorrodedArmorState) -> bool:
    """Mending removes non-destroyed armor corrosion penalty (p. 262, rules/SRD_CC_v5.2.pdf)."""
    if armor.destroyed or armor.ac_penalty == 0:
        return False
    armor.ac_penalty = 0
    return True


# ---------------------------------------------------------------------------
# Humanoid Commander Traits (Parry, Pack Tactics, Shield Bash)
# ---------------------------------------------------------------------------


class ParryOutcome(_Strict):
    used: bool
    effective_ac: int
    caused_miss: bool


def resolve_parry_reaction(
    *,
    defender_ac: int,
    attack_total: int,
    block: BordersBlock,
    holding_weapon: bool = True,
    has_reaction: bool = True,
) -> ParryOutcome:
    """SRD 5.2 Parry reaction (Bandit Captain p. 259, Noble p. 309, Warrior Veteran p. 334,
    Knight p. 299: +2 AC; Gladiator p. 286: +3 AC)."""
    if block.parry_ac_bonus <= 0 or not holding_weapon or not has_reaction:
        return ParryOutcome(used=False, effective_ac=defender_ac, caused_miss=False)
    if attack_total < defender_ac:
        # Already a miss; Parry trigger ("is hit by a melee attack roll") not met.
        return ParryOutcome(used=False, effective_ac=defender_ac, caused_miss=False)
    boosted = defender_ac + block.parry_ac_bonus
    return ParryOutcome(used=True, effective_ac=boosted, caused_miss=attack_total < boosted)


def has_pack_tactics_advantage(block: BordersBlock, *, active_allies_within_5ft: int) -> bool:
    """SRD 5.2 Pack Tactics (Tough / Tough Boss, p. 329)."""
    return block.pack_tactics and active_allies_within_5ft >= 1


class ShieldBashOutcome(_Strict):
    saved: bool
    damage: int
    inflicted_prone: bool


def resolve_gladiator_shield_bash(
    *,
    str_save_total: int,
    target_size: str,
    roll_2d4: int,
    spec: ShieldBashSpec | None = None,
) -> ShieldBashOutcome:
    """SRD 5.2 Gladiator Shield Bash (p. 286): DC 15 STR save, 2d4+4 Bludgeoning + Prone."""
    if not 2 <= roll_2d4 <= 8:
        raise ValueError("roll_2d4 must be in 2..8")
    bash = spec or ShieldBashSpec()
    if str_save_total >= bash.dc:
        return ShieldBashOutcome(saved=True, damage=0, inflicted_prone=False)
    size = target_size.strip().lower()
    return ShieldBashOutcome(
        saved=False,
        damage=roll_2d4 + bash.modifier,
        inflicted_prone=size in bash.prone_max_size,
    )


# ---------------------------------------------------------------------------
# Canonical Aliases & Live Unit.spell_modifiers State Bridges (Schema-13 Safe)
# ---------------------------------------------------------------------------

resolve_troll_regeneration_tick = resolve_troll_start_of_turn
resolve_corrosive_form_hit = resolve_corrosive_form_melee_hit
resolve_dissolving_pseudopod_hit = resolve_dissolving_pseudopod_armor


def is_regenerating_at_zero(unit) -> bool:
    """True when a Troll or Troll Limb is at 0 HP, not yet dead, awaiting start-of-turn Regen."""
    if getattr(unit, "hp", 1) > 0 or getattr(unit, "dead", False):
        return False
    block = block_for(unit)
    return block is not None and block.regeneration is not None


def get_troll_tracker(unit) -> TrollCombatTracker:
    """Read durable TrollCombatTracker from `unit.spell_modifiers` (no new Unit fields)."""
    mods = getattr(unit, "spell_modifiers", None)
    raw = mods.get("troll_tracker") if isinstance(mods, dict) else None
    if isinstance(raw, dict):
        try:
            return TrollCombatTracker.model_validate(raw)
        except Exception:
            pass
    return TrollCombatTracker()


def save_troll_tracker(unit, tracker: TrollCombatTracker) -> None:
    unit.spell_modifiers["troll_tracker"] = tracker.model_dump(mode="json")


def is_unit_weapon_magical(unit) -> bool:
    """SRD 5.2 Black Pudding Corrosive Form (p. 262): magical weapons/ammo do not corrode."""
    conditions = getattr(unit, "conditions", ()) or ()
    mods = getattr(unit, "spell_modifiers", None) or {}
    if "magic_weapon" in conditions or getattr(unit, "concentrating_ability", None) == "magic_weapon":
        return True
    if isinstance(mods, dict) and (mods.get("weapon_magical") or mods.get("shillelagh")):
        return True
    if getattr(unit, "attack_kind", "melee") not in {"melee", "ranged_weapon"}:
        return True
    if getattr(unit, "attack_name", "") in {"Unarmed Strike", "Pact Blade"}:
        return True
    return False


def get_corroded_weapon(unit) -> CorrodedWeaponState | None:
    mods = getattr(unit, "spell_modifiers", None)
    raw = mods.get("corroded_weapon") if isinstance(mods, dict) else None
    if isinstance(raw, dict):
        try:
            return CorrodedWeaponState.model_validate(raw)
        except Exception:
            pass
    return None


def save_corroded_weapon(unit, state: CorrodedWeaponState) -> None:
    unit.spell_modifiers["corroded_weapon"] = state.model_dump(mode="json")


def get_corroded_armor(unit) -> CorrodedArmorState | None:
    mods = getattr(unit, "spell_modifiers", None)
    raw = mods.get("corroded_armor") if isinstance(mods, dict) else None
    if isinstance(raw, dict):
        try:
            return CorrodedArmorState.model_validate(raw)
        except Exception:
            pass
    return None


def save_corroded_armor(unit, state: CorrodedArmorState) -> None:
    unit.spell_modifiers["corroded_armor"] = state.model_dump(mode="json")


def unit_weapon_corrosion_penalty(unit, weapon_name: str | None = None) -> int:
    """Negative attack penalty from Black Pudding Corrosive Form for the active weapon."""
    weapon = get_corroded_weapon(unit)
    if weapon is None or weapon.attack_penalty >= 0:
        return 0
    active_name = weapon_name if weapon_name is not None else getattr(unit, "attack_name", "")
    if weapon.item_id and active_name and weapon.item_id != active_name:
        return 0
    return int(weapon.attack_penalty)


def unit_armor_corrosion_penalty(unit) -> int:
    """Negative AC penalty from Black Pudding Dissolving Pseudopod (p. 262)."""
    armor = get_corroded_armor(unit)
    if armor is None or armor.ac_penalty >= 0:
        return 0
    return int(armor.ac_penalty)


def unit_troll_exhaustion_penalty(unit) -> int:
    """SRD 5.2 Exhaustion (p. 365): -2 to d20 Tests per missing-limb Exhaustion level."""
    mods = getattr(unit, "spell_modifiers", None)
    raw = mods.get("troll_tracker") if isinstance(mods, dict) else None
    if not isinstance(raw, dict):
        return 0
    levels = max(0, int(raw.get("missing_limbs_exhaustion", 0)))
    return -2 * levels


def mend_unit_corroded_gear(unit) -> tuple[list[str], list[str]]:
    """Apply SRD 5.2 Mending (p. 148 & Black Pudding p. 262) to non-destroyed corroded gear.

    Returns `(repaired_items, destroyed_unrepairable_items)`.
    """
    repaired: list[str] = []
    unrepairable: list[str] = []
    weapon = get_corroded_weapon(unit)
    if weapon is not None:
        if weapon.destroyed:
            unrepairable.append(weapon.item_id)
        elif mend_corroded_weapon(weapon):
            unit.spell_modifiers.pop("corroded_weapon", None)
            repaired.append(weapon.item_id)
    armor = get_corroded_armor(unit)
    if armor is not None:
        if armor.destroyed:
            unrepairable.append(armor.item_id)
        elif mend_corroded_armor(armor):
            unit.spell_modifiers.pop("corroded_armor", None)
            repaired.append(armor.item_id)
    return repaired, unrepairable
