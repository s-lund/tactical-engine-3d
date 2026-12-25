"""Exact SRD 5.2 stat blocks & X1 adaptations for Blackmarsh — Ostrobard Heartland & Dragonbane (L5–10).

Every numeric value for unmodified SRD 5.2 blocks is transcribed verbatim from
``rules/SRD_CC_v5.2.pdf`` (CC-BY-4.0; verbatim attribution in ``NOTICE``):
- Monsters -> Centaur Trooper (p. 269): CR 2, Large Fey (2x2), AC 16, HP 45 (6d10+12),
  Speed 50 ft, Multiattack x2 (Pike +6 10 ft 1d10+4 / Longbow +4 150/600 1d8+2),
  Bonus Action Trampling Charge (Recharge 5-6, DC 14 STR, 1d6+4 Bludgeoning + Prone, no OA).
- Monsters -> Hippogriff (p. 295): CR 1, Large Monstrosity (2x2), AC 11, HP 26 (4d10+4),
  Speed 40 ft / Fly 60 ft, Flyby (no OA when flying out of reach), Multiattack 2x Rend (+5, 1d8+3).
- Monsters -> Griffon (p. 292): CR 2, Large Monstrosity (2x2), AC 12, HP 59 (7d10+21),
  Speed 30 ft / Fly 80 ft, Multiattack 2x Rend (+6, 1d8+4 Piercing + Medium/smaller Grappled DC 14).
- Monsters -> Roc (p. 317): CR 11, Gargantuan Monstrosity (4x4), AC 15, HP 248 (16d20+80),
  Speed 20 ft / Fly 120 ft, Initiative +8, Multiattack 2x Beak (+13, 10 ft, 3d12+9 Piercing;
  may replace 1 with Talons +13, 5 ft, 4d6+9 Slashing + Huge/smaller Grappled & Restrained DC 19),
  Bonus Action Swoop (Recharge 5-6, flies up to 60 ft without OA & drops Grappled creature).

X1-documented Ostrobard adaptations (explicitly marked ``is_x1_adaptation=True``;
``docs/adventures/blackmarsh/ostrobard/GRILL_DECISIONS.md``):
- ``centaur_outrider_captain`` (1103 Rustler Leader, RTF L282): CR 4 Large Fey built on
  Centaur Trooper (p. 269) + Warrior Veteran (p. 334).
- ``ironhills_raider_boss`` & ``camden_iron_raider`` (1302 Camden Iron Mines threat, RTF L300):
  built on Tough Boss (p. 329) & Bandit Captain (p. 258).
- Allied Ostrobard lord provenance records (``duke_caedwine`` 1305 Ftr4, ``lord_octa`` 1002 Ftr5,
  ``lord_varxis`` 1302 Ftr8, ``lord_ingwold`` 1506 Ftr6) kept strictly non-hostile.

Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.dice import Dice, ability_modifier
from srd.monsters import Attack, StatBlock, apply_block


@dataclass(frozen=True)
class TramplingChargeSpec:
    """Centaur Trooper Trampling Charge (Recharge 5-6), p. 269, rules/SRD_CC_v5.2.pdf."""

    save_dc: int = 14
    damage_dice: int = 1
    damage_die: int = 6
    damage_flat: int = 4
    damage_type: str = "bludgeoning"
    recharge_min: int = 5
    max_target_sizes: tuple[str, ...] = ("tiny", "small", "medium")


@dataclass(frozen=True)
class ClawGrappleSpec:
    """Griffon Rend / Roc Talons grapple rider, pp. 292 & 317, rules/SRD_CC_v5.2.pdf."""

    attack_id: str
    escape_dc: int
    applies_restrained: bool = False
    max_target_sizes: tuple[str, ...] = ("tiny", "small", "medium")


@dataclass(frozen=True)
class RocSwoopSpec:
    """Roc Swoop (Recharge 5-6), p. 317, rules/SRD_CC_v5.2.pdf (Falling p. 182)."""

    recharge_min: int = 5
    drop_height_feet: int = 40  # Bounded tactical lift within 60-ft half Fly Speed
    fall_dice: int = 4
    fall_die: int = 6


@dataclass(frozen=True)
class OstrobardBlock(StatBlock):
    """Exact SRD 5.2 or X1-documented creature block for Ostrobard Heartland & Dragonbane."""

    damage_resistances: tuple[str, ...] = ()
    damage_immunities: tuple[str, ...] = ()
    condition_immunities: tuple[str, ...] = ()
    fly_feet: int = 0
    darkvision_feet: int = 0
    footprint_squares: int = 1
    languages: tuple[str, ...] = ()
    flyby: bool = False
    parry_ac_bonus: int = 0
    pack_tactics: bool = False
    trampling_charge: TramplingChargeSpec | None = None
    claw_grapple: ClawGrappleSpec | None = None
    roc_swoop: RocSwoopSpec | None = None
    is_x1_adaptation: bool = False
    adaptation_basis: str = ""
    source_anchor: str = ""


# ---------------------------------------------------------------------------
# Exact Unmodified SRD 5.2 Stat Blocks (rules/SRD_CC_v5.2.pdf)
# ---------------------------------------------------------------------------

CENTAUR_TROOPER = OstrobardBlock(
    id="centaur_trooper",
    srd_ref="Centaur Trooper",
    page=269,
    size="large",
    creature_type="fey",
    armor_class=16,
    hp=45,
    hit_dice="6d10 + 12",
    speed_feet=50,
    footprint_squares=2,
    scores=(18, 14, 14, 9, 13, 11),
    saves=dict(STR=4, DEX=2, CON=2, INT=-1, WIS=1, CHA=0),
    initiative=2,
    passive_perception=13,
    languages=("elvish", "sylvan"),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    attacks=(
        Attack("pike", "Pike", "melee", 6, 1, 10, 4, "piercing", reach_feet=10),
        Attack("longbow", "Longbow", "ranged_weapon", 4, 1, 8, 2, "piercing", range_feet=150, long_range_feet=600),
    ),
    multiattack=("pike", "pike"),
    traits=("trampling_charge",),
    trampling_charge=TramplingChargeSpec(save_dc=14, damage_dice=1, damage_die=6, damage_flat=4),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1103 (RTF L282–283)",
)

HIPPOGRIFF = OstrobardBlock(
    id="hippogriff",
    srd_ref="Hippogriff",
    page=295,
    size="large",
    creature_type="monstrosity",
    armor_class=11,
    hp=26,
    hit_dice="4d10 + 4",
    speed_feet=40,
    fly_feet=60,
    footprint_squares=2,
    scores=(17, 13, 13, 2, 12, 8),
    saves=dict(STR=3, DEX=1, CON=1, INT=-4, WIS=1, CHA=-1),
    initiative=1,
    passive_perception=15,
    languages=(),
    cr="1",
    xp=200,
    proficiency_bonus=2,
    attacks=(
        Attack("rend", "Rend", "melee", 5, 1, 8, 3, "slashing", reach_feet=5),
    ),
    multiattack=("rend", "rend"),
    traits=("flyby",),
    flyby=True,
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1503 (RTF L326–327); Rednut River (L89)",
)

GRIFFON = OstrobardBlock(
    id="griffon",
    srd_ref="Griffon",
    page=292,
    size="large",
    creature_type="monstrosity",
    armor_class=12,
    hp=59,
    hit_dice="7d10 + 21",
    speed_feet=30,
    fly_feet=80,
    footprint_squares=2,
    scores=(18, 15, 16, 2, 13, 8),
    saves=dict(STR=4, DEX=2, CON=3, INT=-4, WIS=1, CHA=-1),
    initiative=2,
    darkvision_feet=60,
    passive_perception=15,
    languages=(),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    attacks=(
        Attack("rend", "Rend", "melee", 6, 1, 8, 4, "piercing", reach_feet=5),
    ),
    multiattack=("rend", "rend"),
    traits=("claw_grapple",),
    claw_grapple=ClawGrappleSpec(
        attack_id="rend",
        escape_dc=14,
        applies_restrained=False,
        max_target_sizes=("tiny", "small", "medium"),
    ),
    is_x1_adaptation=False,
    source_anchor="Rednut River (RTF L89); White Mountains (L118); 1302 Camden Hills (L298–301)",
)

ROC = OstrobardBlock(
    id="roc",
    srd_ref="Roc",
    page=317,
    size="gargantuan",
    creature_type="monstrosity",
    armor_class=15,
    hp=248,
    hit_dice="16d20 + 80",
    speed_feet=20,
    fly_feet=120,
    footprint_squares=4,
    scores=(28, 10, 20, 3, 10, 9),
    saves=dict(STR=9, DEX=4, CON=5, INT=-4, WIS=4, CHA=-1),
    initiative=8,
    passive_perception=18,
    languages=(),
    cr="11",
    xp=7200,
    proficiency_bonus=4,
    attacks=(
        Attack("beak", "Beak", "melee", 13, 3, 12, 9, "piercing", reach_feet=10),
        Attack("talons", "Talons", "melee", 13, 4, 6, 9, "slashing", reach_feet=5),
    ),
    multiattack=("beak", "talons"),
    traits=("talons_grapple", "swoop"),
    claw_grapple=ClawGrappleSpec(
        attack_id="talons",
        escape_dc=19,
        applies_restrained=True,
        max_target_sizes=("tiny", "small", "medium", "large", "huge"),
    ),
    roc_swoop=RocSwoopSpec(recharge_min=5, drop_height_feet=40, fall_dice=4, fall_die=6),
    is_x1_adaptation=False,
    source_anchor="blackmarsh.hex.1706 (RTF L347–348); 1309 The Mountain That Fell (L312)",
)


# ---------------------------------------------------------------------------
# X1-Documented Ostrobard Named / Leader Adaptations
# ---------------------------------------------------------------------------

CENTAUR_OUTRIDER_CAPTAIN = OstrobardBlock(
    id="centaur_outrider_captain",
    srd_ref="Centaur Trooper",
    page=269,
    size="large",
    creature_type="fey",
    armor_class=17,
    hp=82,
    hit_dice="11d10 + 22",
    speed_feet=50,
    footprint_squares=2,
    scores=(19, 14, 15, 10, 14, 13),
    saves=dict(STR=6, DEX=2, CON=4, INT=0, WIS=4, CHA=1),
    initiative=2,
    passive_perception=14,
    languages=("common", "elvish", "sylvan"),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    attacks=(
        Attack("pike", "War Pike", "melee", 7, 1, 10, 4, "piercing", reach_feet=10),
        Attack("longbow", "Composite Longbow", "ranged_weapon", 5, 1, 8, 2, "piercing", range_feet=150, long_range_feet=600),
    ),
    multiattack=("pike", "pike"),
    traits=("trampling_charge", "parry"),
    parry_ac_bonus=2,
    trampling_charge=TramplingChargeSpec(save_dc=15, damage_dice=2, damage_die=6, damage_flat=4),
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Centaur Trooper (p. 269) + Warrior Veteran Parry (p. 334) for 1103 rustler leader.",
    source_anchor="blackmarsh.hex.1103 (RTF L282–283)",
)

IRONHILLS_RAIDER_BOSS = OstrobardBlock(
    id="ironhills_raider_boss",
    srd_ref="Tough Boss",
    page=329,
    size="medium",
    creature_type="humanoid",
    armor_class=16,
    hp=82,
    hit_dice="11d8 + 33",
    speed_feet=30,
    footprint_squares=1,
    scores=(17, 14, 16, 10, 11, 11),
    saves=dict(STR=5, DEX=2, CON=5, INT=0, WIS=0, CHA=0),
    initiative=2,
    passive_perception=12,
    languages=("common",),
    cr="4",
    xp=1100,
    proficiency_bonus=2,
    attacks=(
        Attack("warhammer", "Iron Pick-Hammer", "melee", 5, 2, 8, 3, "bludgeoning", reach_feet=5),
        Attack("crossbow", "Heavy Crossbow", "ranged_weapon", 4, 2, 10, 2, "piercing", range_feet=100, long_range_feet=400),
    ),
    multiattack=("warhammer", "warhammer"),
    traits=("pack_tactics", "parry"),
    pack_tactics=True,
    parry_ac_bonus=2,
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Tough Boss (p. 329) + Warrior Veteran Parry (p. 334) for 1302 Camden mine raider captain.",
    source_anchor="blackmarsh.hex.1302 (RTF L298–301)",
)

CAMDEN_IRON_RAIDER = OstrobardBlock(
    id="camden_iron_raider",
    srd_ref="Bandit Captain",
    page=258,
    size="medium",
    creature_type="humanoid",
    armor_class=15,
    hp=52,
    hit_dice="8d8 + 16",
    speed_feet=30,
    footprint_squares=1,
    scores=(15, 16, 14, 12, 11, 12),
    saves=dict(STR=4, DEX=5, CON=2, INT=1, WIS=2, CHA=1),
    initiative=3,
    passive_perception=12,
    languages=("common",),
    cr="2",
    xp=450,
    proficiency_bonus=2,
    attacks=(
        Attack("scimitar", "Mine-Axe", "melee", 5, 1, 6, 3, "slashing", reach_feet=5),
        Attack("shortbow", "Shortbow", "ranged_weapon", 5, 1, 6, 3, "piercing", range_feet=80, long_range_feet=320),
    ),
    multiattack=("scimitar", "scimitar"),
    traits=("parry",),
    parry_ac_bonus=2,
    is_x1_adaptation=True,
    adaptation_basis="SRD 5.2 Bandit Captain (pp. 258–259) melee/bow loadout without gunpowder pistol.",
    source_anchor="blackmarsh.hex.1302 (RTF L298–301)",
)


OSTROBARD_EXACT_BLOCKS: dict[str, OstrobardBlock] = {
    b.srd_ref: b for b in (CENTAUR_TROOPER, HIPPOGRIFF, GRIFFON, ROC)
}

OSTROBARD_BY_ID: dict[str, OstrobardBlock] = {
    b.id: b
    for b in (
        CENTAUR_TROOPER,
        HIPPOGRIFF,
        GRIFFON,
        ROC,
        CENTAUR_OUTRIDER_CAPTAIN,
        IRONHILLS_RAIDER_BOSS,
        CAMDEN_IRON_RAIDER,
    )
}

# Native 8-direction 4-pose sprite kinds wired for all four Ostrobard monster families.
OSTROBARD_SPRITE_KINDS: dict[str, str] = {
    "centaur_trooper": "centaur_trooper",
    "centaur_outrider_captain": "centaur_trooper",
    "hippogriff": "hippogriff",
    "griffon": "griffon",
    "roc": "roc",
    "ironhills_raider_boss": "vasan_berserker",
    "camden_iron_raider": "river_bandit",
}


def resolve_ostrobard_creature(ref_or_id: str) -> OstrobardBlock:
    if ref_or_id in OSTROBARD_BY_ID:
        return OSTROBARD_BY_ID[ref_or_id]
    if ref_or_id in OSTROBARD_EXACT_BLOCKS:
        return OSTROBARD_EXACT_BLOCKS[ref_or_id]
    raise KeyError(f"unknown_ostrobard_creature:{ref_or_id}")


def apply_ostrobard_block(unit: Any, block: OstrobardBlock) -> Any:
    """Apply an exact SRD 5.2 or X1 Ostrobard stat block onto a tactical Unit."""
    apply_block(unit, block)
    unit.size = block.size
    unit.footprint_w = block.footprint_squares
    unit.footprint_h = block.footprint_squares
    unit.damage_resistances = list(block.damage_resistances)
    unit.damage_immunities = list(block.damage_immunities)
    unit.condition_immunities = list(block.condition_immunities)
    unit.darkvision_feet = block.darkvision_feet
    unit.languages = list(block.languages)
    effective_speed_feet = max(block.speed_feet, block.fly_feet)
    unit.speed_feet = effective_speed_feet
    unit.movement_max = float(effective_speed_feet // 5)
    unit.movement_remaining = float(effective_speed_feet // 5)
    meta = dict(getattr(unit, "spell_modifiers", None) or {})
    traits_meta: dict[str, Any] = {
        "block_id": block.id,
        "fly_feet": block.fly_feet,
        "flyby": bool(block.flyby),
        "parry_ac_bonus": int(block.parry_ac_bonus),
        "pack_tactics": bool(block.pack_tactics),
    }
    if block.trampling_charge is not None:
        traits_meta["trampling_charge_ready"] = True
    if block.roc_swoop is not None:
        traits_meta["roc_swoop_ready"] = True
    meta["ostrobard_traits"] = traits_meta
    unit.spell_modifiers = meta
    return unit


def resolve_ostrobard_parry(defender: Any, incoming_roll_total: int) -> tuple[bool, int]:
    """SRD 5.2 Parry reaction for Centaur Outrider Captain & Camden Raider leaders."""
    if not defender.reaction_available or defender.hp <= 0 or defender.dead:
        return False, 0
    blk = OSTROBARD_BY_ID.get(getattr(defender, "stat_block", "") or "")
    bonus = int(getattr(blk, "parry_ac_bonus", 0) or 0)
    if bonus <= 0:
        return False, 0
    if defender.armor_class <= incoming_roll_total < defender.armor_class + bonus:
        defender.reaction_available = False
        return True, bonus
    return False, 0


# ---------------------------------------------------------------------------
# Pure SRD 5.2 Trait Resolvers (Testable Standalone & Live-Wired in GameSession)
# ---------------------------------------------------------------------------


def has_flyby(unit: Any) -> bool:
    """True when unit has SRD 5.2 Flyby (Hippogriff p. 295) — no Opportunity Attacks on departure."""
    block = OSTROBARD_BY_ID.get(getattr(unit, "stat_block", ""))
    if block is not None and block.flyby:
        return True
    mods = getattr(unit, "spell_modifiers", None) or {}
    traits_meta = mods.get("ostrobard_traits")
    if isinstance(traits_meta, dict) and traits_meta.get("flyby"):
        return True
    return bool(mods.get("flyby"))


def resolve_trampling_charge(
    attacker: Any,
    defender: Any,
    dice: Dice,
    *,
    spec: TramplingChargeSpec | None = None,
) -> dict[str, Any]:
    """Resolve SRD 5.2 Centaur Trooper Trampling Charge (p. 269, rules/SRD_CC_v5.2.pdf).

    Affects Medium or smaller creatures: DC 14 STR save -> Failure: 1d6+4 Bludgeoning + Prone.
    """
    block = OSTROBARD_BY_ID.get(getattr(attacker, "stat_block", ""))
    charge = spec or (block.trampling_charge if block is not None else TramplingChargeSpec())
    assert charge is not None
    size = str(getattr(defender, "size", "medium")).lower()
    if size not in charge.max_target_sizes:
        return {"eligible": False, "saved": True, "damage": 0, "prone": False, "dc": charge.save_dc}
    str_score = int(getattr(defender, "strength", 10))
    save_bonus = ability_modifier(str_score)
    roll = dice.roll(1, 20)
    total = roll + save_bonus
    saved = total >= charge.save_dc
    if saved:
        return {"eligible": True, "saved": True, "roll": roll, "total": total, "dc": charge.save_dc, "damage": 0, "prone": False}
    dmg = dice.roll(charge.damage_dice, charge.damage_die) + charge.damage_flat
    prone_immune = "prone" in (getattr(defender, "condition_immunities", None) or ())
    return {
        "eligible": True,
        "saved": False,
        "roll": roll,
        "total": total,
        "dc": charge.save_dc,
        "damage": dmg,
        "damage_type": charge.damage_type,
        "prone": not prone_immune,
    }


def resolve_claw_grapple(
    attacker: Any,
    defender: Any,
    *,
    attack_id: str,
) -> dict[str, Any]:
    """Resolve SRD 5.2 Griffon Rend (p. 292) or Roc Talons (p. 317) automatic grapple on hit."""
    block = OSTROBARD_BY_ID.get(getattr(attacker, "stat_block", ""))
    if block is None or block.claw_grapple is None:
        return {"applied": False}
    spec = block.claw_grapple
    if attack_id != spec.attack_id:
        return {"applied": False}
    size = str(getattr(defender, "size", "medium")).lower()
    if size not in spec.max_target_sizes:
        return {"applied": False, "reason": "target_too_large"}
    immunities = set(getattr(defender, "condition_immunities", None) or ())
    if "grappled" in immunities:
        return {"applied": False, "reason": "immune_grappled"}
    conditions = ["grappled"]
    if spec.applies_restrained and "restrained" not in immunities:
        conditions.append("restrained")
    return {
        "applied": True,
        "escape_dc": spec.escape_dc,
        "conditions": conditions,
        "applies_restrained": "restrained" in conditions,
    }


def resolve_roc_swoop_drop(
    roc: Any,
    grappled_target: Any,
    dice: Dice,
    *,
    feather_fall_active: bool = False,
) -> dict[str, Any]:
    """Resolve SRD 5.2 Roc Swoop (Recharge 5-6, p. 317) lift-and-drop falling damage (p. 182)."""
    block = OSTROBARD_BY_ID.get(getattr(roc, "stat_block", ""))
    spec = block.roc_swoop if (block is not None and block.roc_swoop is not None) else RocSwoopSpec()
    if feather_fall_active:
        return {
            "dropped": True,
            "drop_height_feet": spec.drop_height_feet,
            "damage": 0,
            "prone": False,
            "mitigated_by": "feather_fall",
        }
    dmg = dice.roll(spec.fall_dice, spec.fall_die)
    prone_immune = "prone" in (getattr(grappled_target, "condition_immunities", None) or ())
    return {
        "dropped": True,
        "drop_height_feet": spec.drop_height_feet,
        "damage": dmg,
        "damage_type": "bludgeoning",
        "prone": not prone_immune,
        "mitigated_by": None,
    }


def roll_recharge(dice: Dice, recharge_min: int = 5) -> bool:
    """Standard SRD 5.2 Monster Recharge roll (1d6 >= recharge_min)."""
    return dice.roll(1, 6) >= recharge_min
