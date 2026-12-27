"""Exact SRD 5.2 stat blocks & X1 adaptations for Blackmarsh — Southern Frontier & Swamp Monolith (L6–10).

Every numeric value for unmodified SRD 5.2 blocks is transcribed verbatim from
``rules/SRD_CC_v5.2.pdf`` (CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Monsters -> Hill Giant (p. 295):
  * ``Hill Giant`` (CR 5, Huge 3×3 Giant, AC 13, HP 105, 10d12 + 40, Speed 40,
    Perception +2, Passive Perception 12, Giant; Multiattack 2× Tree Club +8 reach 10 ft
    3d8+5 Bludgeoning + Large/smaller Prone, or Trash Lob +8 range 60/240 ft 2d10+5
    Bludgeoning + Poisoned until end of next turn) — 1217 Hill Giant Steading.
- Monsters -> Weretiger (p. 336):
  * ``Weretiger`` (CR 4, Large 2×2 tiger-humanoid hybrid per Shape-Shift, Monstrosity
    [Lycanthrope], AC 12, HP 120, 16d8 + 48, Speed 30, Perception +5, Stealth +4,
    Darkvision 60, Passive Perception 15; Multiattack 2× Scratch +5 2d6+3 Slashing or
    Longbow +4 150/600 2d8+2 Piercing, replacing one with Bite +5 2d8+3 Piercing +
    DC 13 CON Lycanthrope Curse; Bonus Action Prowl: move Speed without OAs + Hide)
    — 1709 Full-Moon Weretiger Monolith.
- Monsters -> Pirates (p. 311) & Bandits (pp. 258–259):
  * ``Pirate Captain`` (CR 6, Medium 1×1 Humanoid, AC 17, HP 84, 13d8 + 26, Speed 30,
    3× Rapier +7 2d8+4 Piercing granting Advantage on next attack this turn / Pistol +7
    30/90 2d10+4 Piercing; Bonus Captain's Charm DC 14 WIS; Reaction Riposte +3 AC)
    — 1306 Smuggler Fishing Isles.
  * ``Pirate`` (CR 1, Medium 1×1 Humanoid, AC 14, HP 33, 6d8 + 6, 2× Dagger +5 1d4+3 or
    replace one with Enthralling Panache DC 12 WIS) — 1306 Smuggler Fishing Isles.
  * ``Bandit Captain`` (CR 2, Medium 1×1 Humanoid, AC 15, HP 52, 8d8 + 16, 2× Scimitar +5
    1d6+3 / Pistol +5 30/90 1d10+3; Reaction Parry +2 AC) — 1306 Smuggler Fishing Isles.
- Reused verbatim SRD 5.2 blocks (zero duplication):
  * ``Chimera`` (CR 6, Large 2×2, p. 270, from ``srd/creatures_dragon_mountain.py``) — 1014 Chimera Island.
  * ``Kobold Warrior`` (CR 1/8, Small 1×1, p. 299, from ``srd/creatures_western_wilds.py``) — 1609 Shelleaters.

X1-documented Southern Frontier adaptations (explicitly marked ``is_x1_adaptation=True``;
``docs/adventures/blackmarsh/southern_frontier/GRILL_DECISIONS.md``):
- ``shelleater_chief`` (CR 3) & ``shelleater_trapmaster`` (CR 1): coastal marsh Shelleater
  Kobold clan leaders (1609, RTF L343–344) grounded on Goblin Boss (p. 287) + Kobold
  Warrior (p. 299) with Pack Tactics, Sunlight Sensitivity, and Nimble Escape.
- ``weretiger_rite_elder`` (CR 6): veteran Tave Marsh monolith rite-keeper (1709, RTF L349)
  grounded on Weretiger (p. 336) preserving Prowl and DC 14 CON Bite lycanthropy curse.

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.creatures_dragon_mountain import CHIMERA, DragonMountainBlock
from srd.creatures_western_wilds import KOBOLD_WARRIOR, WesternWildsBlock
from srd.monsters import Attack, Rider, StatBlock, apply_block


@dataclass(frozen=True)
class SouthernFrontierBlock(StatBlock):
    """Exact SRD 5.2 or X1-documented creature block for Southern Frontier & Swamp Monolith."""

    damage_vulnerabilities: tuple[str, ...] = ()
    damage_resistances: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    fly_feet: int = 0
    swim_feet: int = 0
    darkvision_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    pack_tactics: bool = False
    sunlight_sensitivity: bool = False
    nimble_escape: bool = False
    tree_club_prone_max_sizes: tuple[str, ...] = ()
    trash_lob_poisoned: bool = False
    lycanthrope_curse_dc: int = 0
    prowl_bonus_action: bool = False
    rapier_grants_next_adv: bool = False
    charm_dc: int = 0
    charm_name: str = ""
    charm_is_bonus: bool = False
    parry_ac_bonus: int = 0
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

HILL_GIANT = SouthernFrontierBlock(
    id="hill_giant",
    srd_ref="Hill Giant",
    page=295,
    size="huge",
    creature_type="giant",
    armor_class=13,
    hp=105,
    hit_dice="10d12 + 40",
    speed_feet=40,
    footprint_squares=3,
    scores=(21, 8, 19, 5, 9, 6),
    saves=dict(STR=5, DEX=-1, CON=4, INT=-3, WIS=-1, CHA=-2),
    initiative=2,
    skills=dict(perception=2),
    passive_perception=12,
    languages=("giant",),
    cr="5",
    xp=1800,
    proficiency_bonus=3,
    tree_club_prone_max_sizes=("tiny", "small", "medium", "large"),
    trash_lob_poisoned=True,
    attacks=(
        Attack(
            "tree_club",
            "Tree Club",
            "melee",
            8,
            3,
            8,
            5,
            "bludgeoning",
            reach_feet=10,
        ),
        Attack(
            "trash_lob",
            "Trash Lob",
            "ranged_weapon",
            8,
            2,
            10,
            5,
            "bludgeoning",
            reach_feet=0,
            range_feet=60,
            long_range_feet=240,
        ),
    ),
    multiattack=("tree_club", "tree_club"),
    traits=("tree_club_prone", "trash_lob_poisoned"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1217 Hill Giant Steading (8 hill giants, RTF L296–297)",
)

WERETIGER = SouthernFrontierBlock(
    id="weretiger",
    srd_ref="Weretiger",
    page=336,
    # SRD 5.2 p. 336 Shape-Shift: "The weretiger shape-shifts into a Large tiger-humanoid
    # hybrid or a Large tiger... Its game statistics, other than its size, are the same."
    size="large",
    creature_type="monstrosity",
    armor_class=12,
    hp=120,
    hit_dice="16d8 + 48",
    speed_feet=30,
    footprint_squares=2,
    scores=(17, 15, 16, 10, 13, 11),
    saves=dict(STR=3, DEX=2, CON=3, INT=0, WIS=1, CHA=0),
    initiative=2,
    skills=dict(perception=5, stealth=4),
    darkvision_feet=60,
    passive_perception=15,
    languages=("common",),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    lycanthrope_curse_dc=13,
    prowl_bonus_action=True,
    attacks=(
        Attack("scratch", "Scratch", "melee", 5, 2, 6, 3, "slashing", reach_feet=5),
        Attack("bite", "Bite", "melee", 5, 2, 8, 3, "piercing", reach_feet=5),
        Attack(
            "longbow",
            "Longbow",
            "ranged_weapon",
            4,
            2,
            8,
            2,
            "piercing",
            reach_feet=0,
            range_feet=150,
            long_range_feet=600,
        ),
    ),
    multiattack=("bite", "scratch"),
    traits=("lycanthrope_bite", "prowl", "shape_shift"),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1709 Full-Moon Weretiger Monolith (RTF L349–350)",
)

PIRATE_CAPTAIN = SouthernFrontierBlock(
    id="sf_pirate_captain",
    srd_ref="Pirate Captain",
    page=311,
    size="medium",
    creature_type="humanoid",
    armor_class=17,
    hp=84,
    hit_dice="13d8 + 26",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 18, 14, 10, 14, 17),
    saves=dict(STR=3, DEX=7, CON=2, INT=0, WIS=5, CHA=6),
    initiative=7,
    skills=dict(acrobatics=7, perception=5),
    passive_perception=15,
    languages=("common", "thieves_cant"),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    rapier_grants_next_adv=True,
    charm_dc=14,
    charm_name="Captain's Charm",
    charm_is_bonus=True,
    parry_ac_bonus=3,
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
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1306 Smuggler Fishing Isles captain (RTF L308–309)",
)

PIRATE = SouthernFrontierBlock(
    id="sf_pirate",
    srd_ref="Pirate",
    page=311,
    size="medium",
    creature_type="humanoid",
    armor_class=14,
    hp=33,
    hit_dice="6d8 + 6",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 16, 12, 8, 12, 14),
    saves=dict(STR=0, DEX=5, CON=1, INT=-1, WIS=1, CHA=4),
    initiative=5,
    passive_perception=11,
    languages=("common", "thieves_cant"),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    charm_dc=12,
    charm_name="Enthralling Panache",
    charm_is_bonus=False,
    attacks=(
        Attack("dagger", "Dagger", "melee", 5, 1, 4, 3, "piercing", reach_feet=5),
        Attack(
            "thrown_dagger",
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
    source_anchor="blackmarsh.hex.1306 Smuggler Fishing Isles crew (RTF L308–309)",
)

BANDIT_CAPTAIN = SouthernFrontierBlock(
    id="sf_bandit_captain",
    srd_ref="Bandit Captain",
    page=258,  # Spans pp. 258–259 in rules/SRD_CC_v5.2.pdf
    size="medium",
    creature_type="humanoid",
    armor_class=15,
    hp=52,
    hit_dice="8d8 + 16",
    speed_feet=30,
    footprint_squares=1,
    scores=(15, 16, 14, 14, 11, 14),
    saves=dict(STR=4, DEX=5, CON=2, INT=2, WIS=2, CHA=2),
    initiative=3,
    skills=dict(athletics=4, deception=4),
    passive_perception=10,
    languages=("common", "thieves_cant"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    parry_ac_bonus=2,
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
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1306 Smuggler Fishing Isles mate (RTF L308–309)",
)


# ---------------------------------------------------------------------------
# X1-Documented Named Adaptations (Transparent SRD 5.2 Basis)
# ---------------------------------------------------------------------------

SHELLEATER_CHIEF = SouthernFrontierBlock(
    id="shelleater_chief",
    srd_ref="Goblin Boss",
    page=287,
    size="small",
    creature_type="dragon",
    armor_class=17,
    hp=55,
    hit_dice="10d6 + 20",
    speed_feet=30,
    footprint_squares=1,
    scores=(10, 17, 14, 11, 12, 12),
    saves=dict(STR=0, DEX=5, CON=2, INT=0, WIS=1, CHA=1),
    initiative=3,
    skills=dict(stealth=7, survival=3),
    darkvision_feet=60,
    passive_perception=11,
    languages=("common", "draconic"),
    cr="3",
    xp=700,
    proficiency_bonus=2,
    pack_tactics=True,
    sunlight_sensitivity=True,
    nimble_escape=True,
    attacks=(
        Attack(
            "marsh_spear",
            "Barbed Marsh Spear",
            "melee",
            5,
            1,
            8,
            3,
            "piercing",
            reach_feet=5,
            rider=Rider(1, 6, 0, "poison"),
        ),
        Attack(
            "shell_dart",
            "Poisoned Shell Dart",
            "ranged_weapon",
            5,
            1,
            6,
            3,
            "piercing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
            rider=Rider(1, 6, 0, "poison"),
        ),
    ),
    multiattack=("marsh_spear", "marsh_spear"),
    traits=("pack_tactics", "sunlight_sensitivity", "nimble_escape"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 3 coastal Shelleater Kobold Clan Chief built on SRD 5.2 Goblin Boss (p. 287), "
        "Hobgoblin Captain (p. 296), and Kobold Warrior (p. 299) Pack Tactics & Sunlight Sensitivity."
    ),
    source_anchor="blackmarsh.hex.1609 Shelleater Kobold Clans (RTF L343–344)",
)

SHELLEATER_TRAPMASTER = SouthernFrontierBlock(
    id="shelleater_trapmaster",
    srd_ref="Goblin Boss",
    page=287,
    size="small",
    creature_type="dragon",
    armor_class=16,
    hp=24,
    hit_dice="6d6 + 3",
    speed_feet=30,
    footprint_squares=1,
    scores=(9, 15, 11, 11, 10, 9),
    saves=dict(STR=-1, DEX=4, CON=0, INT=0, WIS=0, CHA=-1),
    initiative=2,
    skills=dict(stealth=6),
    darkvision_feet=60,
    passive_perception=10,
    languages=("common", "draconic"),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    pack_tactics=True,
    sunlight_sensitivity=True,
    nimble_escape=True,
    attacks=(
        Attack("barbed_harpoon", "Barbed Harpoon", "melee", 4, 1, 6, 2, "piercing", reach_feet=5),
        Attack(
            "shell_dart",
            "Poisoned Shell Dart",
            "ranged_weapon",
            4,
            1,
            4,
            2,
            "piercing",
            reach_feet=0,
            range_feet=20,
            long_range_feet=60,
            rider=Rider(1, 4, 0, "poison"),
        ),
    ),
    multiattack=("barbed_harpoon", "barbed_harpoon"),
    traits=("pack_tactics", "sunlight_sensitivity", "nimble_escape"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 1 coastal Shelleater Trap-Master built on SRD 5.2 Goblin Boss (p. 287) and "
        "Kobold Warrior (p. 299) Pack Tactics & Sunlight Sensitivity."
    ),
    source_anchor="blackmarsh.hex.1609 Shelleater Kobold trap-masters (RTF L343–344)",
)

WERETIGER_RITE_ELDER = SouthernFrontierBlock(
    id="weretiger_rite_elder",
    srd_ref="Weretiger",
    page=336,
    size="large",
    creature_type="monstrosity",
    armor_class=14,
    hp=152,
    hit_dice="19d8 + 66",
    speed_feet=30,
    footprint_squares=2,
    scores=(19, 16, 17, 12, 15, 13),
    saves=dict(STR=4, DEX=3, CON=6, INT=1, WIS=5, CHA=1),
    initiative=3,
    skills=dict(perception=6, stealth=6),
    darkvision_feet=60,
    passive_perception=16,
    languages=("common", "elvish", "draconic"),
    cr="6",
    xp=2300,
    proficiency_bonus=3,
    lycanthrope_curse_dc=14,
    prowl_bonus_action=True,
    attacks=(
        Attack("scratch", "Scratch", "melee", 7, 2, 6, 4, "slashing", reach_feet=5),
        Attack("bite", "Bite", "melee", 7, 2, 8, 4, "piercing", reach_feet=5),
        Attack(
            "longbow",
            "Longbow",
            "ranged_weapon",
            6,
            2,
            8,
            3,
            "piercing",
            reach_feet=0,
            range_feet=150,
            long_range_feet=600,
        ),
    ),
    multiattack=("bite", "scratch"),
    traits=("lycanthrope_bite", "prowl", "shape_shift"),
    is_x1_adaptation=True,
    adaptation_basis=(
        "CR 6 veteran Tave Marsh Monolith Rite-Elder built strictly on SRD 5.2 Weretiger (p. 336), "
        "preserving Large hybrid form, Bonus Action Prowl, and CON save Bite lycanthropy curse."
    ),
    source_anchor="blackmarsh.hex.1709 Full-Moon Weretiger Monolith elder (RTF L349–350)",
)


# ---------------------------------------------------------------------------
# Registries, Sprite Mapping & Mechanical Helpers
# ---------------------------------------------------------------------------

SOUTHERN_FRONTIER_BLOCKS: tuple[SouthernFrontierBlock, ...] = (
    HILL_GIANT,
    WERETIGER,
    PIRATE_CAPTAIN,
    PIRATE,
    BANDIT_CAPTAIN,
    SHELLEATER_CHIEF,
    SHELLEATER_TRAPMASTER,
    WERETIGER_RITE_ELDER,
)

SOUTHERN_FRONTIER_BY_ID: dict[str, SouthernFrontierBlock] = {
    b.id: b for b in SOUTHERN_FRONTIER_BLOCKS
}

SOUTHERN_FRONTIER_SPRITE_KINDS: dict[str, str] = {
    "hill_giant": "hill_giant",
    "weretiger": "weretiger",
    "weretiger_rite_elder": "weretiger",
    "chimera": "chimera",
    "shelleater_chief": "shelleater_chief",
    "shelleater_trapmaster": "shelleater_chief",
    "kobold_warrior": "kobold_warrior",
    "sf_pirate_captain": "bandit_short_sword",
    "pirate_captain": "bandit_short_sword",
    "sf_bandit_captain": "bandit_short_sword",
    "bandit_captain": "bandit_short_sword",
    "sf_pirate": "river_bandit",
    "pirate": "river_bandit",
}


def resolve_southern_frontier_creature(
    creature_id: str,
) -> SouthernFrontierBlock | DragonMountainBlock | WesternWildsBlock:
    """Resolve a Southern Frontier creature by id (including reused Chimera & Kobold Warrior)."""
    if creature_id == "chimera":
        return CHIMERA
    if creature_id == "kobold_warrior":
        return KOBOLD_WARRIOR
    alias = {
        "pirate_captain": "sf_pirate_captain",
        "pirate": "sf_pirate",
        "bandit_captain": "sf_bandit_captain",
    }.get(creature_id, creature_id)
    block = SOUTHERN_FRONTIER_BY_ID.get(alias)
    if block is None:
        raise KeyError(f"unknown_southern_frontier_creature:{creature_id}")
    return block


def has_pirate_rapier_advantage(attacker: Any) -> bool:
    """SRD 5.2 Pirate Captain Rapier (p. 311): Advantage on next attack roll this turn after hit."""
    if attacker is None:
        return False
    meta = getattr(attacker, "spell_modifiers", None) or {}
    sf = meta.get("southern_frontier_traits")
    return bool(isinstance(sf, dict) and sf.get("pirate_rapier_adv", False))


def set_pirate_rapier_advantage(attacker: Any, active: bool) -> None:
    """Set or clear Pirate Captain's same-turn Rapier Advantage flag."""
    if attacker is None:
        return
    meta = dict(getattr(attacker, "spell_modifiers", None) or {})
    sf = dict(meta.get("southern_frontier_traits") or {})
    sf["pirate_rapier_adv"] = bool(active)
    meta["southern_frontier_traits"] = sf
    attacker.spell_modifiers = meta


def apply_southern_frontier_block(
    unit: Any,
    block: SouthernFrontierBlock,
) -> Any:
    """Overlay an exact SRD 5.2 / X1 SouthernFrontierBlock onto a live tactical Unit."""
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

    uses = dict(getattr(unit, "feature_uses", None) or {})
    meta = dict(getattr(unit, "spell_modifiers", None) or {})
    if block.parry_ac_bonus > 0:
        uses["parry_ac_bonus"] = block.parry_ac_bonus
    meta["southern_frontier_traits"] = {
        "pack_tactics": block.pack_tactics,
        "sunlight_sensitivity": block.sunlight_sensitivity,
        "nimble_escape": block.nimble_escape,
        "tree_club_prone": bool(block.tree_club_prone_max_sizes),
        "trash_lob_poisoned": block.trash_lob_poisoned,
        "lycanthrope_curse_dc": block.lycanthrope_curse_dc,
        "prowl_bonus_action": block.prowl_bonus_action,
        "rapier_grants_next_adv": block.rapier_grants_next_adv,
        "pirate_rapier_adv": False,
        "charm_dc": block.charm_dc,
        "charm_name": block.charm_name,
    }
    unit.feature_uses = uses
    unit.spell_modifiers = meta
    return unit
