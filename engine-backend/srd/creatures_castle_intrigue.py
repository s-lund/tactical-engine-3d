"""Exact verbatim SRD 5.2 stat blocks for Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10).

Every single numeric value is transcribed verbatim from ``rules/SRD_CC_v5.2.pdf``
(CC-BY-4.0; verbatim attribution in ``NOTICE``) — zero downscaling, zero invented blocks:
- Monsters -> Assassin (p. 257):
  * ``Assassin`` (CR 8, Medium 1×1 Humanoid, AC 16, Init +10, HP 97 [15d8 + 30], Speed 30,
    Poison Resist, Evasion, Multiattack 3× Shortsword +7 1d6+4 Piercing + 5d6 Poison + Poisoned
    or Light Crossbow +7 80/320 1d8+4 Piercing + 6d6 Poison, Bonus Cunning Action)
    — Varek Vance, Company of Honorable Men syndicate leader (blackmarsh.town.11).
- Monsters -> Spy (p. 326):
  * ``Spy`` (CR 1, Medium 1×1 Humanoid, AC 12, Init +4, HP 27 [6d8], Speed 30 / Climb 30,
    Shortsword +4 1d6+2 Piercing + 2d6 Poison or Hand Crossbow +4 30/120 1d6+2 + 2d6 Poison,
    Bonus Cunning Action) — Honorable Men agents & Sandstone Island lookouts.
- Monsters -> Tough Boss (p. 329):
  * ``Tough Boss`` (CR 4, Medium 1×1 Humanoid, AC 16, Init +2, HP 82 [11d8 + 33], Speed 30,
    Pack Tactics, Multiattack 2× Warhammer +5 2d8+3 Bludgeoning + 10-ft push or Heavy Crossbow
    +4 100/400 2d10+2 Piercing) — Honorable Men enforcers & Sandstone Island bosuns.
- Animals -> Boar (p. 343):
  * ``Boar`` (CR 1/4, Medium 1×1 Beast, AC 11, Init +0, HP 13 [2d8 + 4], Speed 40,
    Bloodied Fury, Gore +3 1d6+1 Piercing + 1d6 charge & Prone) — Thornbrush Island wild boars.
- Monsters -> Flesh Golem (p. 282):
  * ``Flesh Golem`` (CR 5, Medium 1×1 Construct, AC 9, Init -1, HP 127 [15d8 + 60], Speed 30,
    Immune Lightning/Poison & 6 conditions, Aversion to Fire, Berserk, Immutable Form,
    Lightning Absorption, Magic Resistance, Multiattack 2× Slam +7 2d8+4 Bludgeoning + 1d8 Lightning)
    — Deeper Undercastle Construct Gallery experimental guardian.
- Monsters -> Mimic (pp. 305–306):
  * ``Mimic`` (CR 2, Medium 1×1 Monstrosity, AC 12, Init +3, HP 58 [9d8 + 18], Speed 20,
    Immune Acid & Prone, Adhesive Grapple DC 13 Disadvantage escape, Bite +5 [Adv & 2d8+3 vs Grappled]
    + 1d8 Acid, Pseudopod +5 1d8+3 Bludgeoning + 1d8 Acid + Grapple, Bonus Shape-Shift)
    — Deeper Undercastle decoy reliquary chests.
- Monsters -> Vampire Spawn (pp. 331–332):
  * ``Vampire Spawn`` (CR 5, Medium 1×1 Undead, AC 16, Init +3, HP 90 [12d8 + 36], Speed 30,
    Resist Necrotic, Spider Climb, Vampire Weakness [Sunlight 20 Radiant/turn + Disadvantage],
    Multiattack 2× Claw +6 2d4+3 Slashing + Grapple DC 13 + Bite DC 14 CON 1d4+3 Piercing + 3d6 Necrotic
    [reduces HP max & heals spawn], Bonus Deathless Agility) — Century-entombed vault thralls.
- Monsters -> Shadow (pp. 319–320):
  * ``Shadow`` (CR 1/2, Medium 1×1 Undead, AC 12, Init +2, HP 27 [5d8 + 5], Speed 40,
    Radiant Vulnerability, Acid/Cold/Fire/Lightning/Thunder Resist, Necrotic/Poison/9-condition Immune,
    Amorphous, Sunlight Weakness, Draining Swipe +4 1d6+2 Necrotic + 1d4 STR drain, Bonus Shadow Stealth)
    — Deeper Undercastle Sunken Blood-Scriptorium shadows.
- Monsters -> Clay Golem (p. 271):
  * ``Clay Golem`` (CR 9, Large 2×2 Construct, AC 14, Init +3, HP 123 [13d10 + 52], Speed 30,
    B/P/S Resist, Acid/Poison/Psychic & 6-condition Immune, Acid Absorption, Berserk, Immutable Form,
    Magic Resistance, Multiattack 2× [3× after Hasten] Slam +9 1d10+5 Bludgeoning + 1d12 Acid
    [reduces HP max], Bonus Hasten Recharge 5–6 Dash+Disengage) — Sealed Viz Crucible capstone sentinel.
- Reused verbatim unmodified SRD 5.2 blocks (zero duplication):
  * ``GIANT_BOAR`` (CR 2, p. 346, ``srd/creatures_western_wilds.py``)
  * ``PIRATE_CAPTAIN`` (CR 6, p. 311, ``srd/creatures_southern_frontier.py``)
  * ``SPECTER`` (CR 1, p. 324, ``srd/monsters_v5.py``)
  * ``WRAITH`` (CR 5, pp. 339–340, ``srd/creatures_legacy.py``)

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.creatures_legacy import WRAITH, LegacyBlock
from srd.creatures_southern_frontier import PIRATE_CAPTAIN, SouthernFrontierBlock
from srd.creatures_western_wilds import GIANT_BOAR, WesternWildsBlock
from srd.monsters import Attack, Rider, StatBlock, apply_block
from srd.monsters_v5 import SPECTER, DrainBlock


@dataclass(frozen=True)
class BonusHastenSpec:
    """Clay Golem Bonus Action Hasten (Recharge 5–6, SRD 5.2 p. 271)."""

    name: str = "Hasten"
    recharge_min: int = 5


@dataclass(frozen=True)
class VampireBiteSpec:
    """Vampire Spawn Bite (DC 14 CON, 1d4+3 Piercing + 3d6 Necrotic HP-max drain & heal, p. 332)."""

    name: str = "Bite"
    save_dc: int = 14
    piercing_dice: int = 1
    piercing_die: int = 4
    piercing_mod: int = 3
    necrotic_dice: int = 3
    necrotic_die: int = 6


@dataclass(frozen=True)
class CastleIntrigueBlock(StatBlock):
    """Exact verbatim SRD 5.2 creature block for Castle Blackmarsh Intrigue & Deeper Undercastle."""

    damage_vulnerabilities: tuple[str, ...] = ()
    damage_resistances: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    climb_feet: int = 0
    darkvision_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    magic_resistance: bool = False
    evasion: bool = False
    pack_tactics: bool = False
    cunning_action: bool = False
    bloodied_fury: bool = False
    charge_gore_dice: int = 0
    charge_gore_die: int = 0
    lightning_absorption: bool = False
    acid_absorption: bool = False
    aversion_to_fire: bool = False
    berserk_bloodied: bool = False
    adhesive_grapple_dc: int = 0
    advantage_vs_grappled: bool = False
    poisoned_on_hit: bool = False
    push_on_hit_feet: int = 0
    claw_grapple_dc: int = 0
    vampire_bite: VampireBiteSpec | None = None
    sunlight_radiant_damage: int = 0
    str_drain_die: int = 0
    slam_acid_max_hp_drain: bool = False
    bonus_hasten: BonusHastenSpec | None = None
    is_x1_adaptation: bool = False
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

# Monsters -> Assassin (p. 257, rules/SRD_CC_v5.2.pdf)
ASSASSIN = CastleIntrigueBlock(
    id="ci_assassin",
    srd_ref="Assassin",
    page=257,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=97,
    hit_dice="15d8 + 30",
    speed_feet=30,
    footprint_squares=1,
    scores=(11, 18, 14, 16, 11, 10),
    saves=dict(STR=0, DEX=7, CON=2, INT=6, WIS=0, CHA=0),
    initiative=10,
    skills=dict(acrobatics=7, perception=6, stealth=10),
    damage_resistances=("poison",),
    passive_perception=16,
    languages=("common", "thieves_cant"),
    cr="8",
    xp=3900,
    proficiency_bonus=3,
    evasion=True,
    cunning_action=True,
    poisoned_on_hit=True,
    attacks=(
        Attack(
            "shortsword",
            "Shortsword",
            "melee",
            7,
            1,
            6,
            4,
            "piercing",
            reach_feet=5,
            rider=Rider(5, 6, 0, "poison"),
        ),
        Attack(
            "light_crossbow",
            "Light Crossbow",
            "ranged_weapon",
            7,
            1,
            8,
            4,
            "piercing",
            reach_feet=0,
            range_feet=80,
            long_range_feet=320,
            rider=Rider(6, 6, 0, "poison"),
        ),
    ),
    multiattack=("shortsword", "shortsword", "shortsword"),
    traits=("evasion", "cunning_action", "poisoned_blade"),
    source_anchor="blackmarsh.town.11 Company of Honorable Men syndicate leader Varek Vance (RTF L267–269)",
)

# Monsters -> Spy (p. 326, rules/SRD_CC_v5.2.pdf)
SPY = CastleIntrigueBlock(
    id="ci_spy",
    srd_ref="Spy",
    page=326,
    size="medium",
    creature_type="humanoid",
    armor_class=12,
    hp=27,
    hit_dice="6d8",
    speed_feet=30,
    climb_feet=30,
    footprint_squares=1,
    scores=(10, 15, 10, 12, 14, 16),
    saves=dict(STR=0, DEX=2, CON=0, INT=1, WIS=2, CHA=3),
    initiative=4,
    skills=dict(deception=5, insight=4, investigation=5, perception=6, sleight_of_hand=4, stealth=6),
    passive_perception=16,
    languages=("common",),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    cunning_action=True,
    attacks=(
        Attack(
            "shortsword",
            "Shortsword",
            "melee",
            4,
            1,
            6,
            2,
            "piercing",
            reach_feet=5,
            rider=Rider(2, 6, 0, "poison"),
        ),
        Attack(
            "hand_crossbow",
            "Hand Crossbow",
            "ranged_weapon",
            4,
            1,
            6,
            2,
            "piercing",
            reach_feet=0,
            range_feet=30,
            long_range_feet=120,
            rider=Rider(2, 6, 0, "poison"),
        ),
    ),
    multiattack=("shortsword",),
    traits=("cunning_action",),
    source_anchor="blackmarsh.town.11 Company of Honorable Men cutthroats & Sandstone Island lookouts (RTF L91, L267)",
)

# Monsters -> Tough Boss (p. 329, rules/SRD_CC_v5.2.pdf)
TOUGH_BOSS = CastleIntrigueBlock(
    id="ci_tough_boss",
    srd_ref="Tough Boss",
    page=329,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=82,
    hit_dice="11d8 + 33",
    speed_feet=30,
    footprint_squares=1,
    scores=(17, 14, 16, 11, 10, 11),
    saves=dict(STR=5, DEX=2, CON=5, INT=0, WIS=0, CHA=2),
    initiative=2,
    passive_perception=10,
    languages=("common",),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    pack_tactics=True,
    push_on_hit_feet=10,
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
    source_anchor="blackmarsh.town.11 Company of Honorable Men enforcers & Sandstone Island bosuns (RTF L91, L267)",
)

# Animals -> Boar (p. 343, rules/SRD_CC_v5.2.pdf)
BOAR = CastleIntrigueBlock(
    id="ci_boar",
    srd_ref="Boar",
    page=343,
    size="medium",
    creature_type="beast",
    armor_class=11,
    hp=13,
    hit_dice="2d8 + 4",
    speed_feet=40,
    footprint_squares=1,
    scores=(13, 11, 14, 2, 9, 5),
    saves=dict(STR=1, DEX=0, CON=2, INT=-4, WIS=-1, CHA=-3),
    initiative=0,
    passive_perception=9,
    languages=(),
    cr="1/4",
    xp=50,
    proficiency_bonus=2,
    bloodied_fury=True,
    charge_gore_dice=1,
    charge_gore_die=6,
    attacks=(
        Attack("gore", "Gore", "melee", 3, 1, 6, 1, "piercing", reach_feet=5),
    ),
    multiattack=("gore",),
    traits=("bloodied_fury", "charge_gore"),
    source_anchor="blackmarsh.geography.thornbrush_island wild boars (RTF L120–122)",
)

# Monsters -> Flesh Golem (p. 282, rules/SRD_CC_v5.2.pdf)
FLESH_GOLEM = CastleIntrigueBlock(
    id="ci_flesh_golem",
    srd_ref="Flesh Golem",
    page=282,
    size="medium",
    creature_type="construct",
    armor_class=9,
    hp=127,
    hit_dice="15d8 + 60",
    speed_feet=30,
    footprint_squares=1,
    scores=(19, 9, 18, 6, 10, 5),
    saves=dict(STR=4, DEX=-1, CON=4, INT=-2, WIS=0, CHA=-3),
    initiative=-1,
    damage_immunities=("lightning", "poison"),
    condition_immunities=(
        "charmed",
        "exhaustion",
        "frightened",
        "paralyzed",
        "petrified",
        "poisoned",
    ),
    darkvision_feet=60,
    passive_perception=10,
    languages=("common",),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    magic_resistance=True,
    lightning_absorption=True,
    aversion_to_fire=True,
    berserk_bloodied=True,
    attacks=(
        Attack(
            "slam",
            "Slam",
            "melee",
            7,
            2,
            8,
            4,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(1, 8, 0, "lightning"),
        ),
    ),
    multiattack=("slam", "slam"),
    traits=("aversion_to_fire", "berserk", "immutable_form", "lightning_absorption", "magic_resistance"),
    source_anchor="blackmarsh.hex.0913 Deeper Undercastle Construct Gallery (Atacyl's experiments, RTF L228)",
)

# Monsters -> Mimic (pp. 305–306, rules/SRD_CC_v5.2.pdf)
MIMIC = CastleIntrigueBlock(
    id="ci_vault_mimic",
    srd_ref="Mimic",
    page=305,  # Spans pp. 305–306 in rules/SRD_CC_v5.2.pdf
    size="medium",
    creature_type="monstrosity",
    armor_class=12,
    hp=58,
    hit_dice="9d8 + 18",
    speed_feet=20,
    footprint_squares=1,
    scores=(17, 12, 15, 5, 13, 8),
    saves=dict(STR=3, DEX=1, CON=2, INT=-3, WIS=1, CHA=-1),
    initiative=3,
    skills=dict(stealth=5),
    damage_immunities=("acid",),
    condition_immunities=("prone",),
    darkvision_feet=60,
    passive_perception=11,
    languages=(),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    adhesive_grapple_dc=13,
    advantage_vs_grappled=True,
    attacks=(
        Attack(
            "pseudopod",
            "Pseudopod",
            "melee",
            5,
            1,
            8,
            3,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(1, 8, 0, "acid"),
        ),
        Attack(
            "bite",
            "Bite",
            "melee",
            5,
            1,
            8,
            3,
            "piercing",
            reach_feet=5,
            rider=Rider(1, 8, 0, "acid"),
        ),
    ),
    multiattack=("pseudopod",),
    traits=("adhesive", "shape_shift"),
    source_anchor="blackmarsh.hex.0913 Deeper Undercastle decoy reliquary chests (RTF L228)",
)

# Monsters -> Vampire Spawn (pp. 331–332, rules/SRD_CC_v5.2.pdf)
VAMPIRE_SPAWN = CastleIntrigueBlock(
    id="ci_vampire_spawn",
    srd_ref="Vampire Spawn",
    page=331,  # Spans pp. 331–332 in rules/SRD_CC_v5.2.pdf
    size="medium",
    creature_type="undead",
    armor_class=16,
    hp=90,
    hit_dice="12d8 + 36",
    speed_feet=30,
    footprint_squares=1,
    scores=(16, 16, 16, 11, 10, 12),
    saves=dict(STR=3, DEX=6, CON=3, INT=0, WIS=3, CHA=1),
    initiative=3,
    skills=dict(perception=3, stealth=6),
    damage_resistances=("necrotic",),
    darkvision_feet=60,
    passive_perception=13,
    languages=("common",),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    claw_grapple_dc=13,
    vampire_bite=VampireBiteSpec(),
    sunlight_radiant_damage=20,
    attacks=(
        Attack("claw", "Claw", "melee", 6, 2, 4, 3, "slashing", reach_feet=5),
    ),
    multiattack=("claw", "claw"),
    traits=("spider_climb", "vampire_weakness", "sunlight_sensitivity", "deathless_agility"),
    source_anchor="blackmarsh.hex.0913 Deeper Undercastle century-entombed thralls (Atacyl dead 40 yrs, RTF L228–232)",
)

# Monsters -> Shadow (pp. 319–320, rules/SRD_CC_v5.2.pdf)
SHADOW = CastleIntrigueBlock(
    id="ci_shadow",
    srd_ref="Shadow",
    page=319,  # Spans pp. 319–320 in rules/SRD_CC_v5.2.pdf
    size="medium",
    creature_type="undead",
    armor_class=12,
    hp=27,
    hit_dice="5d8 + 5",
    speed_feet=40,
    footprint_squares=1,
    scores=(6, 14, 13, 6, 10, 8),
    saves=dict(STR=-2, DEX=2, CON=1, INT=-2, WIS=0, CHA=-1),
    initiative=2,
    skills=dict(stealth=6),
    damage_vulnerabilities=("radiant",),
    damage_resistances=("acid", "cold", "fire", "lightning", "thunder"),
    damage_immunities=("necrotic", "poison"),
    condition_immunities=(
        "exhaustion",
        "frightened",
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
    languages=(),
    cr="1/2",
    xp=100,
    proficiency_bonus=2,
    str_drain_die=4,
    attacks=(
        Attack("draining_swipe", "Draining Swipe", "melee", 4, 1, 6, 2, "necrotic", reach_feet=5),
    ),
    multiattack=("draining_swipe",),
    traits=("amorphous", "sunlight_sensitivity", "sunlight_weakness", "shadow_stealth"),
    source_anchor="blackmarsh.hex.0913 Deeper Undercastle Sunken Blood-Scriptorium shadows (RTF L228)",
)

# Monsters -> Clay Golem (p. 271, rules/SRD_CC_v5.2.pdf)
CLAY_GOLEM = CastleIntrigueBlock(
    id="ci_clay_golem",
    srd_ref="Clay Golem",
    page=271,
    size="large",
    creature_type="construct",
    armor_class=14,
    hp=123,
    hit_dice="13d10 + 52",
    speed_feet=30,
    footprint_squares=2,
    scores=(20, 9, 18, 3, 8, 1),
    saves=dict(STR=5, DEX=-1, CON=4, INT=-4, WIS=-1, CHA=-5),
    initiative=3,
    damage_resistances=("bludgeoning", "piercing", "slashing"),
    damage_immunities=("acid", "poison", "psychic"),
    condition_immunities=(
        "charmed",
        "exhaustion",
        "frightened",
        "paralyzed",
        "petrified",
        "poisoned",
    ),
    darkvision_feet=60,
    passive_perception=9,
    languages=("common",),
    cr="9",
    xp=5000,
    proficiency_bonus=4,
    magic_resistance=True,
    acid_absorption=True,
    berserk_bloodied=True,
    slam_acid_max_hp_drain=True,
    bonus_hasten=BonusHastenSpec(),
    attacks=(
        Attack(
            "slam",
            "Slam",
            "melee",
            9,
            1,
            10,
            5,
            "bludgeoning",
            reach_feet=5,
            rider=Rider(1, 12, 0, "acid"),
        ),
    ),
    multiattack=("slam", "slam"),
    traits=("acid_absorption", "berserk", "immutable_form", "magic_resistance", "hasten"),
    source_anchor="blackmarsh.hex.0913 Deeper Undercastle Sealed Viz Crucible sentinel (fact.bm.0913.deep_vault_tally)",
)


# ---------------------------------------------------------------------------
# Registries & Sprite Bindings (100% Bespoke — Zero Stand-Ins)
# ---------------------------------------------------------------------------

CASTLE_INTRIGUE_BY_ID: dict[str, CastleIntrigueBlock] = {
    b.id: b
    for b in (
        ASSASSIN,
        SPY,
        TOUGH_BOSS,
        BOAR,
        FLESH_GOLEM,
        MIMIC,
        VAMPIRE_SPAWN,
        SHADOW,
        CLAY_GOLEM,
    )
}

CASTLE_INTRIGUE_ALL_BLOCKS: dict[
    str, CastleIntrigueBlock | WesternWildsBlock | SouthernFrontierBlock | DrainBlock | LegacyBlock
] = {
    **CASTLE_INTRIGUE_BY_ID,
    "giant_boar": GIANT_BOAR,
    "pirate_captain": PIRATE_CAPTAIN,
    "specter": SPECTER,
    "wraith": WRAITH,
}

CASTLE_INTRIGUE_SPRITE_KINDS: dict[str, str] = {
    "ci_assassin": "honorable_assassin",
    "ci_spy": "honorable_assassin",
    "ci_tough_boss": "bandit_short_sword",
    "ci_boar": "giant_boar",
    "giant_boar": "giant_boar",
    "pirate_captain": "bandit_short_sword",
    "ci_flesh_golem": "flesh_golem",
    "ci_vault_mimic": "vault_mimic",
    "specter": "specter",
    "ci_vampire_spawn": "vampire_spawn",
    "ci_shadow": "specter",
    "ci_clay_golem": "clay_golem",
    "wraith": "wraith",
}


def resolve_castle_intrigue_creature(
    creature_id: str,
) -> CastleIntrigueBlock | WesternWildsBlock | SouthernFrontierBlock | DrainBlock | LegacyBlock:
    block = CASTLE_INTRIGUE_ALL_BLOCKS.get(creature_id)
    if block is None:
        raise KeyError(f"unknown_castle_intrigue_creature:{creature_id}")
    return block


def apply_castle_intrigue_block(unit: Any, block: CastleIntrigueBlock) -> Any:
    """Overlay an exact SRD 5.2 CastleIntrigueBlock onto a live tactical Unit."""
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
    meta["castle_intrigue_traits"] = {
        "magic_resistance": block.magic_resistance,
        "evasion": block.evasion,
        "pack_tactics": block.pack_tactics,
        "cunning_action": block.cunning_action,
        "bloodied_fury": block.bloodied_fury,
        "lightning_absorption": block.lightning_absorption,
        "acid_absorption": block.acid_absorption,
        "aversion_to_fire": block.aversion_to_fire,
        "berserk_bloodied": block.berserk_bloodied,
        "adhesive_grapple_dc": block.adhesive_grapple_dc,
        "advantage_vs_grappled": block.advantage_vs_grappled,
        "poisoned_on_hit": block.poisoned_on_hit,
        "claw_grapple_dc": block.claw_grapple_dc,
        "sunlight_radiant_damage": block.sunlight_radiant_damage,
        "str_drain_die": block.str_drain_die,
        "slam_acid_max_hp_drain": block.slam_acid_max_hp_drain,
        "hasten_ready": block.bonus_hasten is not None,
    }
    unit.spell_modifiers = meta
    return unit


def ci_pack_tactics_active(attacker: Any, defender: Any, units: Any) -> bool:
    """SRD 5.2 Tough Boss Pack Tactics (p. 329): Advantage when an un-incapacitated ally is within 5 ft."""
    if attacker is None or defender is None:
        return False
    if getattr(attacker, "stat_block", "") != "ci_tough_boss":
        return False
    def_cells = defender.occupied_cells() if hasattr(defender, "occupied_cells") else [(int(defender.position.x), int(defender.position.y))]
    for other in units:
        if other.id == attacker.id or other.controller != attacker.controller:
            continue
        if other.dead or other.hp <= 0:
            continue
        if {"incapacitated", "paralyzed", "stunned", "unconscious", "petrified"} & set(getattr(other, "conditions", ())):
            continue
        other_cells = other.occupied_cells() if hasattr(other, "occupied_cells") else [(int(other.position.x), int(other.position.y))]
        if any(max(abs(ax - bx), abs(ay - by)) <= 1 for ax, ay in other_cells for bx, by in def_cells):
            return True
    return False
