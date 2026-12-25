"""SRD 5.2 Monk & Warrior of the Open Hand (Levels 1–12).

Canonical source: Classes → Monk & Monk Subclass: Warrior of the Open Hand,
rules/SRD_CC_v5.2.pdf pp. 49–52; attribution in repo-root NOTICE.

All per-unit Monk state lives in existing `Unit.feature_uses` and
`Unit.spell_modifiers["c5_monk"]` so `Unit.model_fields` remains closed.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from models import Unit
from srd.classes import kit_of_kind
from srd.dice import ability_modifier
from srd.equipment import WEAPONS
from srd.feature_rules import incapacitated, is_subclass
from srd.status import damage_after_traits

MONK_META_KEY = "c5_monk"

MONK_ABILITY_IDS: frozenset[str] = frozenset({
    "martial_arts_strike",
    "flurry_of_blows",
    "patient_defense",
    "step_of_the_wind",
    "uncanny_metabolism",
    "wholeness_of_body",
})

MONK_ICON_IDS: tuple[str, ...] = (
    "martial_arts_strike",
    "flurry_of_blows",
    "patient_defense",
    "step_of_the_wind",
    "uncanny_metabolism",
    "deflect_attacks",
    "slow_fall",
    "stunning_strike",
    "wholeness_of_body",
)

# Simple Melee weapons & Martial Melee weapons with the Light property (SRD p. 50).
SIMPLE_MELEE_WEAPON_IDS: frozenset[str] = frozenset({
    "club", "dagger", "greatclub", "handaxe", "javelin",
    "light_hammer", "mace", "quarterstaff", "sickle", "spear",
})
MONK_WEAPON_IDS: frozenset[str] = frozenset(
    wid
    for wid, w in WEAPONS.items()
    if w.attack_kind == "melee" and (wid in SIMPLE_MELEE_WEAPON_IDS or w.light)
)


def is_monk(unit: Unit) -> bool:
    return kit_of_kind(unit.kind, unit.class_kit) == "monk"


def monk_unarmored(unit: Unit) -> bool:
    """True while the Monk wears no armor and wields no Shield (SRD p. 50)."""
    return unit.armor_category in {"none", "unknown"} and not _has_shield(unit)


def _has_shield(unit: Unit) -> bool:
    return "shield_equipped" in unit.conditions or bool(
        (unit.spell_modifiers.get("w7_armor") or {}).get("shield")
    )


def martial_arts_die(level: int) -> int:
    """Monk Features table, rules/SRD_CC_v5.2.pdf p. 50: d6 / d8 (L5) / d10 (L11) / d12 (L17)."""
    if level >= 17:
        return 12
    if level >= 11:
        return 10
    if level >= 5:
        return 8
    return 6


def focus_point_capacity(level: int) -> int:
    """Monk's Focus (p. 50): 0 at L1, equal to Monk level at L2+."""
    return level if level >= 2 else 0


def focus_save_dc(unit: Unit) -> int:
    """Monk's Focus save DC = 8 + WIS mod + Proficiency Bonus (p. 50)."""
    return 8 + ability_modifier(unit.wisdom) + unit.proficiency_bonus


def unarmored_movement_feet(unit: Unit) -> int:
    """Unarmored Movement (p. 50): +10 ft L2, +15 ft L6, +20 ft L10."""
    if not is_monk(unit) or not monk_unarmored(unit):
        return 0
    lvl = unit.class_level
    if lvl >= 18:
        return 30
    if lvl >= 14:
        return 25
    if lvl >= 10:
        return 20
    if lvl >= 6:
        return 15
    if lvl >= 2:
        return 10
    return 0


def monk_speed_bonus_squares(unit: Unit) -> int:
    return unarmored_movement_feet(unit) // 5


def monk_unarmored_ac(unit: Unit) -> int:
    """Level 1: Unarmored Defense (p. 50): 10 + DEX mod + WIS mod."""
    return 10 + ability_modifier(unit.dexterity) + ability_modifier(unit.wisdom)


def is_monk_weapon_id(weapon_id: str) -> bool:
    return not weapon_id or weapon_id in MONK_WEAPON_IDS


def monk_unarmed_profile(unit: Unit, target: Unit | None = None) -> dict[str, Any]:
    """Compute Monk Martial Arts Unarmed Strike attack/damage stats (SRD pp. 50–51)."""
    mod = max(ability_modifier(unit.strength), ability_modifier(unit.dexterity))
    die = martial_arts_die(unit.class_level)
    dtype = "bludgeoning"
    # Level 6: Empowered Strikes (p. 51): Force or Bludgeoning; auto-choose Force if advantageous.
    if unit.class_level >= 6:
        if target is None:
            dtype = "force"
        else:
            bludg = damage_after_traits(target, 10, "bludgeoning")
            force = damage_after_traits(target, 10, "force")
            dtype = "force" if force >= bludg else "bludgeoning"
    return {
        "attack_name": "Unarmed Strike",
        "attack_kind": "melee",
        "attack_bonus": unit.proficiency_bonus + mod,
        "damage_dice": 1,
        "damage_die": die,
        "damage_modifier": mod,
        "damage_type": dtype,
        "range_feet": 5,
        "weapon_properties": [],
    }


def apply_monk_martial_arts_to_unit(unit: Unit) -> None:
    """Upgrade a Monk's active weapon/unarmed profile when using Martial Arts (p. 50)."""
    if not is_monk(unit) or not monk_unarmored(unit):
        return
    wid = unit.equipped_weapon_id
    if wid and wid not in MONK_WEAPON_IDS:
        return
    mod = max(ability_modifier(unit.strength), ability_modifier(unit.dexterity))
    ma_die = martial_arts_die(unit.class_level)
    if not wid or unit.attack_name == "Unarmed Strike":
        unit.attack_name = "Unarmed Strike"
        unit.attack_kind = "melee"
        unit.attack_bonus = unit.proficiency_bonus + mod
        unit.damage_dice = 1
        unit.damage_die = ma_die
        unit.damage_modifier = mod
        unit.damage_type = "force" if unit.class_level >= 6 else "bludgeoning"
        unit.melee_attack = unit.attack_bonus
        unit.melee_damage = mod
        return
    # Monk weapon: Dexterous Attacks + Martial Arts die if larger than weapon die.
    dax_bonus = max(0, unit.attack_bonus - (unit.proficiency_bonus + max(ability_modifier(unit.strength), ability_modifier(unit.dexterity))))
    unit.attack_bonus = unit.proficiency_bonus + mod + dax_bonus
    unit.damage_modifier = mod
    if unit.damage_dice == 1 and unit.damage_die < ma_die:
        unit.damage_die = ma_die
    unit.melee_attack = unit.attack_bonus
    unit.melee_damage = mod


def monk_flurry_strike_count(unit: Unit) -> int:
    """Flurry of Blows (p. 50): 2 Unarmed Strikes; L10 Heightened Focus (p. 51): 3."""
    return 3 if unit.class_level >= 10 else 2


def monk_has_evasion(unit: Unit) -> bool:
    """Level 7: Evasion (p. 51)."""
    return is_monk(unit) and unit.class_level >= 7 and not incapacitated(unit)


def monk_has_acrobatic_movement(unit: Unit) -> bool:
    """Level 9: Acrobatic Movement (p. 51)."""
    return is_monk(unit) and unit.class_level >= 9 and monk_unarmored(unit)


def monk_slow_fall_reduction(unit: Unit) -> int:
    """Level 4: Slow Fall (p. 51): 5 × Monk level."""
    if not is_monk(unit) or unit.class_level < 4:
        return 0
    return 5 * unit.class_level


def monk_wholeness_capacity(unit: Unit) -> int:
    """Warrior of the Open Hand L6: Wholeness of Body (p. 52): max(1, WIS mod)/LR."""
    if not (is_monk(unit) and unit.class_level >= 6 and is_subclass(unit, "monk", "warrior_of_the_open_hand")):
        return 0
    return max(1, ability_modifier(unit.wisdom))


def monk_feature_capacity(unit: Unit) -> dict[str, int]:
    """Return max capacities for Monk limited-use resources."""
    if not is_monk(unit):
        return {}
    caps: dict[str, int] = {}
    if unit.class_level >= 2:
        caps["focus_points"] = focus_point_capacity(unit.class_level)
        caps["uncanny_metabolism"] = 1
    wholeness = monk_wholeness_capacity(unit)
    if wholeness > 0:
        caps["wholeness_of_body"] = wholeness
    return caps


def monk_granted_abilities(level: int, subclass: str = "") -> list[str]:
    """Active HUD buttons granted to a Monk at `level`."""
    out = ["martial_arts_strike"]
    if level >= 2:
        out.extend(["flurry_of_blows", "patient_defense", "step_of_the_wind", "uncanny_metabolism"])
    if level >= 6 and subclass == "warrior_of_the_open_hand":
        out.append("wholeness_of_body")
    return out


def recover_monk_short_rest(unit: Unit) -> None:
    """Short Rest: regain all Focus Points (SRD p. 50)."""
    if not is_monk(unit) or unit.dead or unit.hp <= 0:
        return
    if unit.class_level >= 2:
        unit.feature_uses["focus_points"] = focus_point_capacity(unit.class_level)


def recover_monk_long_rest(unit: Unit) -> None:
    """Long Rest: regain Focus Points, Uncanny Metabolism, and Wholeness of Body."""
    if not is_monk(unit) or unit.dead or unit.hp <= 0:
        return
    for key, cap in monk_feature_capacity(unit).items():
        unit.feature_uses[key] = cap


def install_c5_monk_abilities(abilities_map: dict, ability_cls) -> None:
    """Register Monk active abilities into `srd.abilities.ABILITIES`."""
    specs = [
        ability_cls(
            id="martial_arts_strike",
            label="Martial Arts Strike",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=5,
            touch=True,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="martial_arts_strike",
            delivery="melee",
            description=(
                "Monk Level 1 (SRD 5.2 p. 50). Bonus Action: make one Unarmed Strike "
                "using your Martial Arts die (1d6 / 1d8 L5 / 1d10 L11) and Dexterity."
            ),
        ),
        ability_cls(
            id="flurry_of_blows",
            label="Flurry of Blows",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=5,
            touch=True,
            max_targets=1,
            target_filter="hostile",
            multi_confirm=False,
            icon="flurry_of_blows",
            delivery="melee",
            resource="focus_points",
            resource_cost=1,
            description=(
                "Monk Level 2 (SRD 5.2 p. 50). Bonus Action, 1 Focus Point: make two "
                "Unarmed Strikes (three at Level 10). Open Hand L3 adds Addle, Push 15 ft, or Topple."
            ),
        ),
        ability_cls(
            id="patient_defense",
            label="Patient Defense",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=1,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="patient_defense",
            delivery="buff",
            description=(
                "Monk Level 2 (SRD 5.2 p. 50). Bonus Action: Disengage free, or spend "
                "1 Focus Point for both Disengage and Dodge (+2× Martial Arts die Temp HP at L10)."
            ),
        ),
        ability_cls(
            id="step_of_the_wind",
            label="Step of the Wind",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=1,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="step_of_the_wind",
            delivery="buff",
            description=(
                "Monk Level 2 (SRD 5.2 p. 51). Bonus Action: Dash free, or spend 1 Focus Point "
                "for both Dash and Disengage (double jump distance; carry willing ally at L10)."
            ),
        ),
        ability_cls(
            id="uncanny_metabolism",
            label="Uncanny Metabolism",
            kind="class_feature",
            cost="free",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="uncanny_metabolism",
            delivery="heal",
            resource="uncanny_metabolism",
            resource_cost=1,
            description=(
                "Monk Level 2 (SRD 5.2 p. 51). 1/Long Rest when rolling Initiative or on turn 1: "
                "regain all expended Focus Points and heal 1 Martial Arts die + Monk level HP."
            ),
        ),
        ability_cls(
            id="wholeness_of_body",
            label="Wholeness of Body",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="wholeness_of_body",
            delivery="heal",
            resource="wholeness_of_body",
            resource_cost=1,
            description=(
                "Warrior of the Open Hand Level 6 (SRD 5.2 p. 52). Bonus Action: heal "
                "1 Martial Arts die + Wisdom modifier HP (Wisdom modifier uses/Long Rest)."
            ),
        ),
    ]
    for spec in specs:
        abilities_map[spec.id] = spec


def monk_disabled_reason(caster: Unit, ability, units: Iterable[Unit]) -> str | None:
    aid = ability.id
    if aid not in MONK_ABILITY_IDS:
        return None
    if not is_monk(caster):
        return "Requires a Monk."
    if aid in {"martial_arts_strike", "flurry_of_blows"} and not monk_unarmored(caster):
        return "Martial Arts requires wearing no armor and wielding no Shield."
    if aid == "uncanny_metabolism":
        if caster.class_level < 2:
            return "Uncanny Metabolism requires Monk level 2."
        fp_max = focus_point_capacity(caster.class_level)
        if caster.feature_uses.get("focus_points", 0) >= fp_max and caster.hp >= caster.hp_max:
            return "Focus Points and Hit Points are already full."
    if aid == "wholeness_of_body":
        if not (caster.class_level >= 6 and is_subclass(caster, "monk", "warrior_of_the_open_hand")):
            return "Wholeness of Body requires Open Hand Monk level 6."
        if "healing_blocked" in caster.conditions:
            return "Chill Touch prevents regaining Hit Points."
        if caster.hp >= caster.hp_max:
            return "Already at maximum Hit Points."
    return None
