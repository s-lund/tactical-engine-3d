"""SRD 5.2 Levels 13–20 (Tier 4) class features, Epic Boons, and L7–L9 spells.

Canonical source: Classes (pp. 27–83), Feats → Epic Boon Feats (p. 88),
Spell Descriptions (pp. 108–176), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.

All durable and tactical Tier-4 state lives inside existing `Unit.feature_uses`,
`Unit.level_choices`, `Unit.conditions`, `Unit.timed_conditions`,
`Unit.status_sources`, and `Unit.spell_modifiers["c5_tier4"]` so
`Unit.model_fields` stays closed (Schema 14).
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from models import Unit
from srd.classes import kit_of_kind
from srd.dice import ability_modifier
from srd.feature_rules import has_feat, incapacitated, is_subclass
from srd.grapple import distance as footprint_distance

TIER4_META_KEY = "c5_tier4"

TIER4_FEATURE_IDS: frozenset[str] = frozenset({
    "intimidating_presence",
    "natures_sanctuary",
    "move_natures_sanctuary",
    "nature_magician",
    "quivering_palm_end",
    "superior_defense",
    "holy_nimbus",
    "end_holy_nimbus",
    "natures_veil",
    "dragon_wings",
    "end_dragon_wings",
    "overchannel",
    "font_convert_slot_7",
    "font_convert_slot_8",
    "font_convert_slot_9",
    "merge_with_shadows",
    "blink_steps",
    "end_etherealness",
})

TIER4_SPELL_IDS: frozenset[str] = frozenset({
    "etherealness",
})

TIER4_ALL_ACTIVE_IDS: frozenset[str] = TIER4_FEATURE_IDS | TIER4_SPELL_IDS

TIER4_AREAS: frozenset[str] = frozenset({
    "natures_sanctuary",
    "move_natures_sanctuary",
})

TIER4_CHOICE_IDS: frozenset[str] = frozenset({
    "nature_magician",
    "intimidating_presence",
    "dragon_wings",
    "holy_nimbus",
})

TIER4_ICON_IDS: tuple[str, ...] = (
    "intimidating_presence",
    "natures_sanctuary",
    "nature_magician",
    "quivering_palm",
    "superior_defense",
    "holy_nimbus",
    "natures_veil",
    "dragon_wings",
    "overchannel",
    "merge_with_shadows",
    "hurl_through_hell",
    "stroke_of_luck",
    "finger_of_death",
    "forcecage",
    "etherealness",
    "fire_storm",
    "power_word_stun",
    "dominate_monster",
    "befuddlement",
    "sunburst",
    "power_word_heal",
    "power_word_kill",
    "wish",
    "weird",
    "foresight",
    "meteor_swarm",
    "mass_heal",
)

# Paladin Level 14: Restoring Touch (SRD 5.2 p. 55) — 5 HP per condition.
RESTORING_TOUCH_CONDITIONS: frozenset[str] = frozenset({
    "blinded",
    "charmed",
    "deafened",
    "frightened",
    "paralyzed",
    "stunned",
})

# Rogue Level 14: Devious Strikes (SRD 5.2 p. 63) — Sneak Attack dice costs.
DEVIOUS_STRIKE_COSTS: dict[str, int] = {
    "cunning_strike_daze": 2,
    "cunning_strike_obscure": 3,
    "cunning_strike_knock_out": 6,
}

# Barbarian Level 13: Improved Brutal Strike options (SRD 5.2 p. 30).
IMPROVED_BRUTAL_STRIKE_OPTIONS: tuple[str, ...] = (
    "staggering_blow",
    "sundering_blow",
)

# Wish (p. 175) combat-ready L1–L8 duplicate options + Major Restoration.
WISH_DUPLICATE_SPELLS: tuple[tuple[str, str], ...] = (
    ("heal", "Duplicate Heal (70 HP + cure conditions)"),
    ("sunburst", "Duplicate Sunburst (12d6 Radiant + Blinded)"),
    ("fire_storm", "Duplicate Fire Storm (7d10 Fire area)"),
    ("power_word_stun", "Duplicate Power Word Stun"),
    ("dominate_monster", "Duplicate Dominate Monster"),
    ("finger_of_death", "Duplicate Finger of Death (7d8+30 Necrotic)"),
    ("greater_restoration", "Duplicate Greater Restoration"),
    ("wish_party_restore", "Major Wish: Full Heal & Cleanse Party"),
)


def _kit(unit: Any) -> str:
    return kit_of_kind(
        getattr(unit, "kind", ""),
        getattr(unit, "class_kit", getattr(unit, "class_id", "")),
    )


def _lvl(unit: Any) -> int:
    return int(getattr(unit, "class_level", 1) or 1)


def tier4_meta(unit: Unit) -> dict[str, Any]:
    raw = unit.spell_modifiers.get(TIER4_META_KEY)
    return dict(raw) if isinstance(raw, dict) else {}


def update_tier4_meta(unit: Unit, **updates: Any) -> dict[str, Any]:
    data = tier4_meta(unit)
    for k, v in updates.items():
        if v is None:
            data.pop(k, None)
        else:
            data[k] = v
    if data:
        unit.spell_modifiers[TIER4_META_KEY] = data
    else:
        unit.spell_modifiers.pop(TIER4_META_KEY, None)
    return data


# ---------------------------------------------------------------------------
# Class & Subclass Level 13–20 Predicates
# ---------------------------------------------------------------------------

# Barbarian / Berserker (pp. 28–30)
def has_improved_brutal_strike_13(unit: Unit) -> bool:
    return _kit(unit) == "barbarian" and _lvl(unit) >= 13


def has_intimidating_presence(unit: Unit) -> bool:
    return _lvl(unit) >= 14 and is_subclass(unit, "barbarian", "berserker")


def has_persistent_rage(unit: Unit) -> bool:
    return _kit(unit) == "barbarian" and _lvl(unit) >= 15


def has_improved_brutal_strike_17(unit: Unit) -> bool:
    return _kit(unit) == "barbarian" and _lvl(unit) >= 17


def has_indomitable_might(unit: Unit) -> bool:
    return _kit(unit) == "barbarian" and _lvl(unit) >= 18


def apply_indomitable_might(unit: Unit, total: int) -> int:
    """Barbarian Level 18: Indomitable Might (p. 30) — STR check/save total min = STR score."""
    if has_indomitable_might(unit):
        return max(total, int(unit.strength))
    return total


# Bard / College of Lore (pp. 31–35)
def has_peerless_skill(unit: Unit) -> bool:
    return _lvl(unit) >= 14 and is_subclass(unit, "bard", "college_of_lore")


def has_superior_inspiration(unit: Unit) -> bool:
    return _kit(unit) == "bard" and _lvl(unit) >= 18


def has_words_of_creation(unit: Unit) -> bool:
    return _kit(unit) == "bard" and _lvl(unit) >= 20


# Cleric / Life Domain (pp. 36–40)
def divine_spark_dice_count(level: int) -> int:
    """Cleric → Channel Divinity → Divine Spark (p. 37): 1d8 / 2d8 (L7) / 3d8 (L13) / 4d8 (L18)."""
    if level >= 18:
        return 4
    if level >= 13:
        return 3
    if level >= 7:
        return 2
    return 1


def has_improved_blessed_strikes(unit: Unit) -> bool:
    return _kit(unit) == "cleric" and _lvl(unit) >= 14


def has_supreme_healing(unit: Unit) -> bool:
    """Cleric → Life Domain → Level 17: Supreme Healing (p. 40)."""
    return _lvl(unit) >= 17 and is_subclass(unit, "cleric", "life_domain")


def has_greater_divine_intervention(unit: Unit) -> bool:
    """Cleric → Level 20: Greater Divine Intervention (p. 38)."""
    return _kit(unit) == "cleric" and _lvl(unit) >= 20


# Druid / Circle of the Land (pp. 41–46)
def has_natures_sanctuary(unit: Unit) -> bool:
    return _lvl(unit) >= 14 and is_subclass(unit, "druid", "circle_of_the_land")


def has_improved_elemental_fury(unit: Unit) -> bool:
    return _kit(unit) == "druid" and _lvl(unit) >= 15


def druid_cantrip_range_bonus(caster: Unit, ability: Any) -> int:
    """Druid Level 15: Improved Elemental Fury (p. 43) — Potent Spellcasting +300 ft cantrip range."""
    from srd.c5_l6_12_classes import elemental_fury_choice, is_druid_cantrip
    aid = getattr(ability, "id", "")
    if (
        has_improved_elemental_fury(caster)
        and elemental_fury_choice(caster) == "potent_spellcasting"
        and (is_druid_cantrip(aid) or aid == "hurl_flame")
        and getattr(ability, "range_feet", 0) >= 10
    ):
        return 300
    return 0


def has_beast_spells(unit: Unit) -> bool:
    """Druid Level 18: Beast Spells (p. 43)."""
    return _kit(unit) == "druid" and _lvl(unit) >= 18


def can_cast_in_wild_shape(unit: Unit, ability: Any) -> bool:
    """Druid L18 Beast Spells: cast spells in Wild Shape unless costly/consumed Material component."""
    if not has_beast_spells(unit):
        return False
    from srd.components import has_costly_or_consumed_material
    return not has_costly_or_consumed_material(getattr(ability, "id", ""), getattr(ability, "kind", "spell"))


def has_archdruid(unit: Unit) -> bool:
    """Druid Level 20: Archdruid (p. 43)."""
    return _kit(unit) == "druid" and _lvl(unit) >= 20


# Fighter / Champion (pp. 47–49)
def has_studied_attacks(unit: Unit) -> bool:
    return _kit(unit) == "fighter" and _lvl(unit) >= 13


def mark_studied_attack(attacker: Unit, target_id: str) -> None:
    """Fighter Level 13: Studied Attacks (p. 48) — miss grants Adv on next attack vs target before end of next turn."""
    if not has_studied_attacks(attacker) or not target_id:
        return
    marks = dict(tier4_meta(attacker).get("studied_targets") or {})
    marks[target_id] = 2  # expires at end of attacker's next turn
    update_tier4_meta(attacker, studied_targets=marks)


def has_studied_attack_advantage(attacker: Unit, defender: Unit) -> bool:
    if not has_studied_attacks(attacker):
        return False
    marks = tier4_meta(attacker).get("studied_targets") or {}
    return int(marks.get(defender.id, 0)) > 0


def consume_studied_attack(attacker: Unit, target_id: str) -> None:
    marks = dict(tier4_meta(attacker).get("studied_targets") or {})
    if target_id in marks:
        marks.pop(target_id, None)
        update_tier4_meta(attacker, studied_targets=marks or None)


def tick_studied_attacks_turn_end(attacker: Unit) -> None:
    marks = dict(tier4_meta(attacker).get("studied_targets") or {})
    if not marks:
        return
    updated = {tid: rem - 1 for tid, rem in marks.items() if rem - 1 > 0}
    update_tier4_meta(attacker, studied_targets=updated or None)


def has_superior_critical(unit: Unit) -> bool:
    return _lvl(unit) >= 15 and is_subclass(unit, "fighter", "champion")


def has_survivor(unit: Unit) -> bool:
    """Fighter → Champion → Level 18: Survivor (p. 49)."""
    return _lvl(unit) >= 18 and is_subclass(unit, "fighter", "champion")


# Monk / Warrior of the Open Hand (pp. 49–52)
def has_deflect_energy(unit: Unit) -> bool:
    """Monk Level 13: Deflect Energy (p. 51) — Deflect Attacks vs any damage type."""
    return _kit(unit) == "monk" and _lvl(unit) >= 13


def has_disciplined_survivor(unit: Unit) -> bool:
    """Monk Level 14: Disciplined Survivor (p. 51) — proficiency in all saves + 1 FP reroll."""
    return _kit(unit) == "monk" and _lvl(unit) >= 14


def has_perfect_focus(unit: Unit) -> bool:
    """Monk Level 15: Perfect Focus (p. 52)."""
    return _kit(unit) == "monk" and _lvl(unit) >= 15


def has_quivering_palm(unit: Unit) -> bool:
    """Monk → Warrior of the Open Hand → Level 17: Quivering Palm (p. 52)."""
    return _lvl(unit) >= 17 and is_subclass(unit, "monk", "warrior_of_the_open_hand")


def has_superior_defense(unit: Unit) -> bool:
    """Monk Level 18: Superior Defense (p. 52)."""
    return _kit(unit) == "monk" and _lvl(unit) >= 18


# Paladin / Oath of Devotion (pp. 54–56)
def has_restoring_touch(unit: Unit) -> bool:
    """Paladin Level 14: Restoring Touch (p. 55)."""
    return _kit(unit) == "paladin" and _lvl(unit) >= 14


def has_smite_of_protection(unit: Unit) -> bool:
    """Paladin → Oath of Devotion → Level 15: Smite of Protection (p. 56)."""
    return _lvl(unit) >= 15 and is_subclass(unit, "paladin", "devotion")


def has_holy_nimbus(unit: Unit) -> bool:
    """Paladin → Oath of Devotion → Level 20: Holy Nimbus (p. 56)."""
    return _lvl(unit) >= 20 and is_subclass(unit, "paladin", "devotion")


def holy_nimbus_active(unit: Unit) -> bool:
    return "holy_nimbus" in unit.conditions and not incapacitated(unit)


def holy_nimbus_radiant_damage(paladin: Unit) -> int:
    """Holy Nimbus (p. 56): CHA modifier + Proficiency Bonus Radiant damage."""
    return max(1, ability_modifier(paladin.charisma) + paladin.proficiency_bonus)


def holy_ward_save_advantage(target: Unit, source: Unit | None, units: Iterable[Unit]) -> bool:
    """Holy Nimbus → Holy Ward (p. 56): Advantage on saves forced by Fiends or Undead."""
    if source is None:
        return False
    from srd.w4_wards import effective_creature_type
    if effective_creature_type(source) not in {"fiend", "undead"}:
        return False
    if holy_nimbus_active(target):
        return True
    return False


def smite_of_protection_cover(target: Unit, units: Iterable[Unit]) -> bool:
    """Devotion L15 Smite of Protection (p. 56): Half Cover while inside active Paladin's aura."""
    from srd.c5_l6_12_classes import in_paladin_aura
    return any(
        "smite_of_protection" in pal.conditions and in_paladin_aura(pal, target)
        for pal in units
    )


def natures_sanctuary_info(target: Unit, units: Iterable[Unit]) -> tuple[bool, set[str]]:
    """Land Druid L14 Nature's Sanctuary (p. 46): (half_cover, resistance_types) for allies inside cube."""
    from srd.c5_l6_12_classes import NATURES_WARD_RESISTANCE, druid_land_type
    target_cells = set(target.occupied_cells())
    covered = False
    resistances: set[str] = set()
    for unit in units:
        if unit.controller != target.controller or unit.dead:
            continue
        for area in unit.area_effects:
            if area.ability_id != "natures_sanctuary":
                continue
            area_cells = {(t.x, t.y) for t in area.tiles}
            if target_cells.intersection(area_cells):
                covered = True
                land = str(area.meta.get("land") or druid_land_type(unit) or "")
                res = NATURES_WARD_RESISTANCE.get(land)
                if res:
                    resistances.add(res)
    return covered, resistances


def tier4_half_cover_bonus(target: Unit, units: Iterable[Unit]) -> int:
    """+2 AC / +2 DEX saves from Smite of Protection or Nature's Sanctuary (Half Cover)."""
    if not units:
        return 0
    if smite_of_protection_cover(target, units):
        return 2
    covered, _ = natures_sanctuary_info(target, units)
    return 2 if covered else 0


# Ranger / Hunter (pp. 58–61)
def has_relentless_hunter(unit: Unit) -> bool:
    """Ranger Level 13: Relentless Hunter (p. 59) — damage cannot break Hunter's Mark Concentration."""
    return _kit(unit) == "ranger" and _lvl(unit) >= 13


def has_natures_veil(unit: Unit) -> bool:
    """Ranger Level 14: Nature's Veil (p. 59)."""
    return _kit(unit) == "ranger" and _lvl(unit) >= 14


def has_superior_hunters_defense(unit: Unit) -> bool:
    """Ranger → Hunter → Level 15: Superior Hunter's Defense (p. 61)."""
    return _lvl(unit) >= 15 and is_subclass(unit, "ranger", "hunter")


def has_precise_hunter(unit: Unit) -> bool:
    """Ranger Level 17: Precise Hunter (p. 59) — Advantage on attacks vs Hunter's Mark target."""
    return _kit(unit) == "ranger" and _lvl(unit) >= 17


def precise_hunter_advantage(attacker: Unit, defender: Unit) -> bool:
    return (
        has_precise_hunter(attacker)
        and attacker.concentrating_ability == "hunters_mark"
        and defender.id in attacker.concentration_target_ids
    )


def has_feral_senses(unit: Unit) -> bool:
    """Ranger Level 18: Feral Senses (p. 59) — Blindsight 30 ft."""
    return _kit(unit) == "ranger" and _lvl(unit) >= 18


# Rogue / Thief (pp. 62–64)
def has_use_magic_device(unit: Unit) -> bool:
    """Rogue → Thief → Level 13: Use Magic Device (p. 64)."""
    return _lvl(unit) >= 13 and is_subclass(unit, "rogue", "thief")


def has_devious_strikes(unit: Unit) -> bool:
    """Rogue Level 14: Devious Strikes (p. 63)."""
    return _kit(unit) == "rogue" and _lvl(unit) >= 14


def has_slippery_mind(unit: Unit) -> bool:
    """Rogue Level 15: Slippery Mind (p. 63) — WIS & CHA save proficiencies."""
    return _kit(unit) == "rogue" and _lvl(unit) >= 15


def has_thiefs_reflexes(unit: Unit) -> bool:
    """Rogue → Thief → Level 17: Thief's Reflexes (p. 64) — two turns in Round 1."""
    return _lvl(unit) >= 17 and is_subclass(unit, "rogue", "thief")


def has_elusive(unit: Unit) -> bool:
    """Rogue Level 18: Elusive (p. 63) — no attack roll has Advantage against you unless Incapacitated."""
    return _kit(unit) == "rogue" and _lvl(unit) >= 18 and not incapacitated(unit)


def has_stroke_of_luck(unit: Unit) -> bool:
    """Rogue Level 20: Stroke of Luck (p. 63) — 1/SR or LR turn failed D20 Test into a 20."""
    return _kit(unit) == "rogue" and _lvl(unit) >= 20


# Sorcerer / Draconic Sorcery (pp. 64–70)
def has_dragon_wings(unit: Unit) -> bool:
    """Sorcerer → Draconic Sorcery → Level 14: Dragon Wings (p. 70)."""
    return _lvl(unit) >= 14 and is_subclass(unit, "sorcerer", "draconic_sorcery")


def has_dragon_companion(unit: Unit) -> bool:
    """Sorcerer → Draconic Sorcery → Level 18: Dragon Companion (p. 70)."""
    return _lvl(unit) >= 18 and is_subclass(unit, "sorcerer", "draconic_sorcery")


def has_arcane_apotheosis(unit: Unit) -> bool:
    """Sorcerer Level 20: Arcane Apotheosis (p. 66)."""
    return _kit(unit) == "sorcerer" and _lvl(unit) >= 20


def arcane_apotheosis_free_available(unit: Unit) -> bool:
    """True when Sorcerer L20 can apply a Metamagic option for 0 SP this turn."""
    from srd.c5_l6_12_classes import innate_sorcery_active
    return (
        has_arcane_apotheosis(unit)
        and innate_sorcery_active(unit)
        and not bool(unit.feature_uses.get("arcane_apotheosis_used", 0))
    )


# Warlock / Fiend Patron (pp. 70–76)
def has_hurl_through_hell(unit: Unit) -> bool:
    """Warlock → Fiend Patron → Level 14: Hurl Through Hell (p. 76)."""
    return _lvl(unit) >= 14 and is_subclass(unit, "warlock", "fiend_patron")


# Wizard / Evoker (pp. 77–82)
def has_overchannel(unit: Unit) -> bool:
    """Wizard → Evoker → Level 14: Overchannel (p. 82)."""
    return _lvl(unit) >= 14 and is_subclass(unit, "wizard", "evoker")


def overchannel_armed(unit: Unit) -> bool:
    return bool(tier4_meta(unit).get("overchannel_armed"))


def has_spell_mastery(unit: Unit) -> bool:
    """Wizard Level 18: Spell Mastery (p. 79)."""
    return _kit(unit) == "wizard" and _lvl(unit) >= 18


def spell_mastery_spells(unit: Unit) -> tuple[str, str]:
    lc = getattr(unit, "level_choices", None) or {}
    return str(lc.get("spell_mastery_1", "") or ""), str(lc.get("spell_mastery_2", "") or "")


def has_signature_spells(unit: Unit) -> bool:
    """Wizard Level 20: Signature Spells (p. 79)."""
    return _kit(unit) == "wizard" and _lvl(unit) >= 20


def signature_spells(unit: Unit) -> list[str]:
    lc = getattr(unit, "level_choices", None) or {}
    raw = str(lc.get("signature_spells", "") or "")
    return [tok.strip() for tok in raw.split(",") if tok.strip()][:2]


# ---------------------------------------------------------------------------
# Free-cast hooks (Spell Mastery, Signature Spells, Dragon Companion)
# ---------------------------------------------------------------------------

def tier4_free_cast_available(unit: Unit, spell_id: str, *, rank: int | None = None) -> bool:
    """True if Wizard Spell Mastery, Signature Spells, or Sorcerer Dragon Companion grants a free cast."""
    if has_spell_mastery(unit):
        sm1, sm2 = spell_mastery_spells(unit)
        if spell_id == sm1 and (rank is None or rank == 1):
            return True
        if spell_id == sm2 and (rank is None or rank == 2):
            return True
    if has_signature_spells(unit):
        sigs = signature_spells(unit)
        if spell_id in sigs and (rank is None or rank == 3):
            idx = sigs.index(spell_id) + 1
            if unit.feature_uses.get(f"signature_spell_{idx}", 0) > 0:
                return True
    if (
        spell_id == "summon_dragon"
        and has_dragon_companion(unit)
        and (rank is None or rank == 5)
        and unit.feature_uses.get("dragon_companion_free", 0) > 0
    ):
        return True
    return False


def consume_tier4_free_cast(unit: Unit, spell_id: str, *, rank: int | None = None) -> bool:
    """Spend a Tier-4 free cast if active (Spell Mastery is unlimited at base rank)."""
    if has_spell_mastery(unit):
        sm1, sm2 = spell_mastery_spells(unit)
        if spell_id == sm1 and (rank is None or rank == 1):
            return True
        if spell_id == sm2 and (rank is None or rank == 2):
            return True
    if has_signature_spells(unit):
        sigs = signature_spells(unit)
        if spell_id in sigs and (rank is None or rank == 3):
            idx = sigs.index(spell_id) + 1
            key = f"signature_spell_{idx}"
            if unit.feature_uses.get(key, 0) > 0:
                unit.feature_uses[key] -= 1
                return True
    if (
        spell_id == "summon_dragon"
        and has_dragon_companion(unit)
        and (rank is None or rank == 5)
        and unit.feature_uses.get("dragon_companion_free", 0) > 0
    ):
        unit.feature_uses["dragon_companion_free"] -= 1
        return True
    return False


# ---------------------------------------------------------------------------
# Save Proficiencies, Resistances, Senses & Attack/Damage Riders
# ---------------------------------------------------------------------------

def tier4_extra_save_proficiencies(unit: Unit) -> set[str]:
    """Monk L14 Disciplined Survivor (all 6 saves) + Rogue L15 Slippery Mind (WIS, CHA)."""
    profs: set[str] = set()
    if has_disciplined_survivor(unit):
        profs |= {"STR", "DEX", "CON", "INT", "WIS", "CHA"}
    if has_slippery_mind(unit):
        profs |= {"WIS", "CHA"}
    return profs


def unit_in_dim_or_dark(unit: Unit, *, session: Any = None) -> bool:
    """Authoritative Dim Light / Darkness check for Boon of the Night Spirit (p. 88)."""
    from srd.epic_boons import unit_in_dim_or_dark as _epic_in_dim_or_dark
    return _epic_in_dim_or_dark(unit, session=session)


def has_boon_of_dimensional_travel(unit: Unit | None) -> bool:
    """Epic Boon: Boon of Dimensional Travel (SRD 5.2 p. 88)."""
    from srd.epic_boons import has_boon_of_dimensional_travel as _has_bdt
    return _has_bdt(unit)


def tier4_damage_resistances(
    unit: Unit,
    damage_type: str,
    units: Iterable[Unit] = (),
    *,
    session: Any = None,
) -> bool:
    """True when a Tier-4 defense grants Resistance to `damage_type`."""
    kind = damage_type.lower()
    if not kind:
        return False
    # Monk L18 Superior Defense (p. 52): Resistance to all damage except Force.
    if "superior_defense" in unit.conditions and kind != "force":
        return True
    # Hunter Ranger L15 Superior Hunter's Defense (p. 61): Resistance to triggering damage type until turn end.
    shd_types = tier4_meta(unit).get("superior_hunters_defense_types") or []
    if kind in shd_types:
        return True
    # Epic Boon: Boon of the Night Spirit (p. 88): Resistance to all except Psychic/Radiant in Dim/Dark.
    from srd.epic_boons import shadowy_form_resists
    if shadowy_form_resists(unit, kind, session=session):
        return True
    # Land Druid L14 Nature's Sanctuary (p. 46): allies inside cube gain Nature's Ward Resistance.
    if units:
        _cov, res_set = natures_sanctuary_info(unit, units)
        if kind in res_set:
            return True
    return False


def irresistible_offense_ignores_resistance(attacker: Unit | None, damage_type: str) -> bool:
    """Boon of Irresistible Offense (p. 88): B/P/S damage ignores Resistance."""
    from srd.epic_boons import irresistible_offense_ignores_resistance as _io_res
    return _io_res(attacker, damage_type)


def irresistible_offense_nat20_bonus(attacker: Unit) -> int:
    """Boon of Irresistible Offense (p. 88): on natural 20 attack roll, deal extra damage = increased score."""
    from srd.epic_boons import irresistible_offense_nat20_bonus as _io_bonus
    return _io_bonus(attacker)


def tier4_sense_range_squares(unit: Unit, kind: str) -> int:
    """Return Blindsight / Truesight range in 5-ft squares from Tier-4 features & Epic Boons."""
    from srd.epic_boons import blindsight_range_squares, truesight_range_squares
    if kind == "blindsight":
        return blindsight_range_squares(unit)
    if kind == "truesight":
        return truesight_range_squares(unit)
    return 0


def sync_tier4_traits(unit: Unit) -> None:
    """Idempotently sync Tier-4 passive senses & abilities onto `unit`."""
    if has_feral_senses(unit) and "blindsight_30" not in unit.senses:
        unit.senses = [*unit.senses, "blindsight_30"]
    from srd.epic_boons import sync_epic_boon_traits
    sync_epic_boon_traits(unit)
    if has_words_of_creation(unit):
        for sid in ("power_word_heal", "power_word_kill"):
            if sid not in unit.granted_abilities:
                unit.granted_abilities = [*unit.granted_abilities, sid]


# ---------------------------------------------------------------------------
# Catalog registration (Active Tier-4 Class Features, Boons & L7–L9 Spells)
# ---------------------------------------------------------------------------

def tier4_disabled_reason(caster: Unit, ability: Any, units: Iterable[Unit]) -> str | None:
    aid = ability.id
    if aid not in TIER4_ALL_ACTIVE_IDS:
        return None
    if aid == "intimidating_presence":
        if not has_intimidating_presence(caster):
            return "Requires Path of the Berserker Barbarian level 14."
        if caster.feature_uses.get("intimidating_presence", 0) <= 0 and caster.feature_uses.get("rage", 0) <= 0:
            return "No Intimidating Presence or Rage uses remaining."
    elif aid == "natures_sanctuary":
        if not has_natures_sanctuary(caster):
            return "Requires Circle of the Land Druid level 14."
        if caster.feature_uses.get("wild_shape", 0) <= 0:
            return "Requires a Wild Shape use."
    elif aid == "move_natures_sanctuary":
        if not any(a.ability_id == "natures_sanctuary" for a in caster.area_effects):
            return "Nature's Sanctuary is not currently active."
    elif aid == "nature_magician":
        if not has_archdruid(caster):
            return "Requires Druid level 20 (Archdruid)."
        if caster.feature_uses.get("nature_magician", 0) <= 0:
            return "Nature Magician has already been used since your last Long Rest."
        if caster.feature_uses.get("wild_shape", 0) <= 0:
            return "Requires at least 1 Wild Shape use to convert."
    elif aid == "quivering_palm_end":
        if not has_quivering_palm(caster):
            return "Requires Warrior of the Open Hand Monk level 17."
        tid = str(tier4_meta(caster).get("quivering_palm_target", "") or "")
        tgt = next((u for u in units if u.id == tid and u.hp > 0 and not u.dead), None)
        if tgt is None:
            return "No living creature is marked with Quivering Palm vibrations."
    elif aid == "superior_defense":
        if not has_superior_defense(caster):
            return "Requires Monk level 18."
        if "superior_defense" in caster.conditions:
            return "Superior Defense is already active."
        if caster.feature_uses.get("focus_points", 0) < 3:
            return "Superior Defense requires 3 Focus Points."
    elif aid == "holy_nimbus":
        if not has_holy_nimbus(caster):
            return "Requires Oath of Devotion Paladin level 20."
        if holy_nimbus_active(caster):
            return "Holy Nimbus is already active."
        if caster.feature_uses.get("holy_nimbus", 0) <= 0 and caster.spell_slots_5 <= 0:
            return "No Holy Nimbus use or Level 5 spell slot remaining."
    elif aid == "end_holy_nimbus":
        if "holy_nimbus" not in caster.conditions:
            return "Holy Nimbus is not active."
    elif aid == "natures_veil":
        if not has_natures_veil(caster):
            return "Requires Ranger level 14."
        if caster.feature_uses.get("natures_veil", 0) <= 0:
            return "No Nature's Veil uses remaining until Long Rest."
    elif aid == "dragon_wings":
        if not has_dragon_wings(caster):
            return "Requires Draconic Sorcery Sorcerer level 14."
        if "dragon_wings" in caster.conditions:
            return "Dragon Wings are already manifest."
        if caster.feature_uses.get("dragon_wings", 0) <= 0 and caster.feature_uses.get("sorcery_points", 0) < 3:
            return "No Dragon Wings use or 3 Sorcery Points remaining."
    elif aid == "end_dragon_wings":
        if "dragon_wings" not in caster.conditions:
            return "Dragon Wings are not active."
    elif aid == "overchannel":
        if not has_overchannel(caster):
            return "Requires Evoker Wizard level 14."
        if overchannel_armed(caster):
            return "Overchannel is already armed for your next spell."
    elif aid in {"font_convert_slot_7", "font_convert_slot_8", "font_convert_slot_9"}:
        rank = int(aid.rsplit("_", 1)[1])
        if _kit(caster) != "sorcerer" or _lvl(caster) < 2:
            return "Requires Font of Magic."
        if getattr(caster, f"spell_slots_{rank}", 0) <= 0:
            return f"No Level {rank} spell slot to convert."
    elif aid == "merge_with_shadows":
        from srd.epic_boons import has_merge_with_shadows
        if not has_feat(caster, "boon_of_the_night_spirit"):
            return "Requires the Boon of the Night Spirit feat."
        if has_merge_with_shadows(caster):
            return "You are already merged with the shadows."
        if not unit_in_dim_or_dark(caster):
            return "Merge with Shadows requires Dim Light or Darkness."
    elif aid == "blink_steps":
        if not has_feat(caster, "boon_of_dimensional_travel"):
            return "Requires the Boon of Dimensional Travel feat."
        if not caster.feature_uses.get("blink_steps_ready", 0):
            return "Take the Attack or Magic action on your turn first to trigger Blink Steps."
    elif aid == "end_etherealness":
        if "etherealness" not in caster.conditions:
            return "You are not on the Ethereal Plane."
    return None


def install_c5_tier4_abilities(abilities_map: dict, ability_cls) -> None:
    """Register all Tier-4 active class features, Epic Boons, and L7–L9 spells."""
    specs = [
        # ---- Class & Subclass Tier-4 Features ----
        ability_cls(
            id="intimidating_presence",
            label="Intimidating Presence",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=10,
            range_feet=30,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="intimidating_presence",
            delivery="sound",
            save_ability="WIS",
            requires_los=False,
            description=(
                "Berserker Level 14 (SRD 5.2 p. 30). Bonus Action, 1/Long Rest (or 1 Rage): "
                "30-ft Emanation WIS save (DC 8 + STR + PB) or Frightened for 1 minute."
            ),
        ),
        ability_cls(
            id="natures_sanctuary",
            label="Nature's Sanctuary",
            kind="class_feature",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=10,
            range_feet=120,
            touch=False,
            max_targets=0,
            target_filter="area",
            multi_confirm=False,
            icon="natures_sanctuary",
            delivery="buff",
            resource="wild_shape",
            resource_cost=1,
            requires_los=False,
            description=(
                "Circle of the Land Level 14 (SRD 5.2 p. 46). Magic action, 1 Wild Shape: "
                "15-ft Cube within 120 ft for 1 min granting Half Cover (+2 AC/DEX saves) "
                "and Nature's Ward Resistance to you and allies inside."
            ),
        ),
        ability_cls(
            id="move_natures_sanctuary",
            label="Move Nature's Sanctuary",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=120,
            touch=False,
            max_targets=0,
            target_filter="area",
            multi_confirm=False,
            icon="natures_sanctuary",
            delivery="buff",
            requires_los=False,
            description=(
                "Circle of the Land Level 14 (SRD 5.2 p. 46). Bonus Action: move your active "
                "Nature's Sanctuary cube up to 60 feet to a space within 120 feet of you."
            ),
        ),
        ability_cls(
            id="nature_magician",
            label="Nature Magician",
            kind="class_feature",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="nature_magician",
            delivery="buff",
            resource="nature_magician",
            resource_cost=1,
            requires_los=False,
            description=(
                "Druid Level 20 Archdruid (SRD 5.2 p. 43). 1/Long Rest: convert 1–4 Wild Shape "
                "uses into one spell slot of level 2 × uses (L2, L4, L6, or L8)."
            ),
        ),
        ability_cls(
            id="quivering_palm_end",
            label="Quivering Palm",
            kind="class_feature",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=300,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="quivering_palm",
            delivery="column",
            save_ability="CON",
            requires_los=False,
            description=(
                "Open Hand Monk Level 17 (SRD 5.2 p. 52). Action: end lethal vibrations set on a "
                "marked target for a CON save against 10d12 Force damage (half on success)."
            ),
        ),
        ability_cls(
            id="superior_defense",
            label="Superior Defense",
            kind="class_feature",
            cost="free",
            slot_level=0,
            concentration=False,
            duration_rounds=10,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="superior_defense",
            delivery="buff",
            resource="focus_points",
            resource_cost=3,
            requires_los=False,
            description=(
                "Monk Level 18 (SRD 5.2 p. 52). Start of turn, 3 Focus Points: gain Resistance "
                "to all damage except Force for 1 minute (ends if Incapacitated)."
            ),
        ),
        ability_cls(
            id="holy_nimbus",
            label="Holy Nimbus",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=100,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="holy_nimbus",
            delivery="buff",
            requires_los=False,
            description=(
                "Oath of Devotion Level 20 (SRD 5.2 p. 56). Bonus Action, 1/Long Rest or L5 slot "
                "(10 min): Advantage on saves vs Fiends/Undead, enemies starting turn in your "
                "30-ft aura take CHA + PB Radiant damage, and aura shines with Sunlight."
            ),
        ),
        ability_cls(
            id="end_holy_nimbus",
            label="Dismiss Holy Nimbus",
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
            icon="holy_nimbus",
            delivery="buff",
            requires_los=False,
            description="End your active Holy Nimbus aura.",
        ),
        ability_cls(
            id="natures_veil",
            label="Nature's Veil",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=2,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="natures_veil",
            delivery="buff",
            resource="natures_veil",
            resource_cost=1,
            requires_los=False,
            description=(
                "Ranger Level 14 (SRD 5.2 p. 59). Bonus Action (WIS mod/Long Rest): "
                "gain the Invisible condition until the end of your next turn."
            ),
        ),
        ability_cls(
            id="dragon_wings",
            label="Dragon Wings",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=600,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="dragon_wings",
            delivery="buff",
            requires_los=False,
            description=(
                "Draconic Sorcery Level 14 (SRD 5.2 p. 70). Bonus Action, 1/Long Rest or 3 SP: "
                "sprout draconic wings granting Fly Speed 60 feet for 1 hour."
            ),
        ),
        ability_cls(
            id="end_dragon_wings",
            label="Dismiss Dragon Wings",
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
            icon="dragon_wings",
            delivery="buff",
            requires_los=False,
            description="Dismiss your active Dragon Wings.",
        ),
        ability_cls(
            id="overchannel",
            label="Overchannel",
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
            icon="overchannel",
            delivery="buff",
            requires_los=False,
            description=(
                "Evoker Level 14 (SRD 5.2 p. 82). Free before casting: deal maximum damage with "
                "your next level 1–5 Wizard spell on its casting turn. 1st use/Long Rest is free; "
                "each repeat inflicts (1 + prior uses)d12 unresistable Necrotic per slot level."
            ),
        ),
        ability_cls(
            id="merge_with_shadows",
            label="Merge with Shadows",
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
            icon="merge_with_shadows",
            delivery="buff",
            requires_los=False,
            description=(
                "Epic Boon: Boon of the Night Spirit (SRD 5.2 p. 88). Bonus Action in Dim Light "
                "or Darkness: become Invisible until you take an action, Bonus Action, or Reaction."
            ),
        ),
        ability_cls(
            id="blink_steps",
            label="Blink Steps (30 ft)",
            kind="class_feature",
            cost="free",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=30,
            touch=False,
            max_targets=0,
            target_filter="empty_tile",
            multi_confirm=False,
            icon="blink_steps",
            delivery="buff",
            requires_los=True,
            description=(
                "Epic Boon: Boon of Dimensional Travel (SRD 5.2 p. 88). Immediately after taking "
                "the Attack or Magic action, teleport up to 30 feet to an unoccupied visible space."
            ),
        ),
        ability_cls(
            id="end_etherealness",
            label="Return from Ethereal",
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
            icon="etherealness",
            delivery="buff",
            requires_los=False,
            description="End Etherealness and return to the Material Plane.",
        ),
        # Font of Magic L7–L9 slot -> Sorcery Points conversion (SRD p. 65).
        *(
            ability_cls(
                id=f"font_convert_slot_{rank}",
                label=f"Convert L{rank} Slot → {rank} SP",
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
                icon="font_convert_slot",
                delivery="buff",
                requires_los=False,
                description=f"Font of Magic (SRD 5.2 p. 65). Convert one Level {rank} spell slot into {rank} Sorcery Points.",
            )
            for rank in (7, 8, 9)
        ),
        # ---- Level 7 Spell (Etherealness; remaining 35 L7–L9 spells live in srd/spells_l7_l9/) ----
        ability_cls(
            id="etherealness",
            label="Etherealness",
            kind="spell",
            cost="action",
            slot_level=7,
            concentration=False,
            duration_rounds=4800,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon="etherealness",
            delivery="buff",
            requires_los=False,
            description=(
                "Level 7 Conjuration (Bard, Cleric, Sorcerer, Warlock, Wizard, SRD 5.2 p. 129). "
                "8 hours: step into the Border Ethereal, becoming immune to Material Plane attacks "
                "and hazards until you dismiss it."
            ),
        ),
    ]
    for spec in specs:
        abilities_map[spec.id] = spec
