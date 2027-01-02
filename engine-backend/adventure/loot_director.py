"""Deterministic Party-Fitted Major Loot Director (SRD 5.2.1).

Rules authority: rules/SRD_CC_v5.2.1.pdf
- Classes -> Core Traits (Weapon Proficiencies & Armor Training, pp. 28-77)
- Equipment -> Weapons & Armor (pp. 91-92)
- Magic Items -> Rarities, Attunement, Identification, Spell Scrolls (pp. 204-253)
- Rogue -> Thief -> Level 13: Use Magic Device (p. 64)
See repo-root NOTICE for required CC-BY-4.0 attribution.

Architecture:
- Channel A (Diegetic Foe Drops): `srd/gear_pool.py` `ENCOUNTER_LOOT_DROPS` and
  `diegetic_only` pool items remain 100% diegetic (foes drop what they carried).
- Channel B (Major Loot — Boss Hoards, Vaults, Shrines, Quest Caches): handled here
  via declarative `HoardSpec` budgets queried live from `srd.item_registry.query_items()`
  and `srd.spell_access.SPELLS`. Zero fixed item-drop tables; every future wave item
  tagged `major_hoard` enters automatically with zero code edits.
- Strict 100% party-usable gate: every major hoard drop fits at least one active
  party member using real SRD 5.2.1 rules, distributed via GM "Share the Spotlight"
  weighting with party-wide unique anti-duplication.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import random
from typing import Any

from adventure.district_state import State
from models import CharacterRecord, ItemStack, Unit
from srd import item_registry as reg
from srd import w7_equipment
from srd.c5_scrolls import (
    is_on_class_spell_list,
    make_scroll_id,
    max_castable_spell_level,
    scroll_spell_id,
)
from srd.c5_tier4 import has_use_magic_device
from srd.dice import ability_modifier
from srd.item_registry import (
    RegistryItem,
    get_item,
    item_display_name,
    item_rarity_rank,
    mastery_base_weapon,
    query_items,
)
from srd.magic_items import (
    attunement_eligibility,
    effective_ability_scores,
    equipped_item_ids,
    is_record_spellcaster,
)
from srd.spell_access import SPELLS

# ---------------------------------------------------------------------------
# SRD 5.2.1 Equipment & Weapon Taxonomy (Equipment -> Weapons, p. 91)
# ---------------------------------------------------------------------------

SIMPLE_MELEE_WEAPONS: frozenset[str] = frozenset({
    "club",
    "dagger",
    "greatclub",
    "handaxe",
    "javelin",
    "light_hammer",
    "mace",
    "quarterstaff",
    "sickle",
    "spear",
})
SIMPLE_RANGED_WEAPONS: frozenset[str] = frozenset({
    "dart",
    "light_crossbow",
    "shortbow",
    "sling",
})
SIMPLE_WEAPONS: frozenset[str] = SIMPLE_MELEE_WEAPONS | SIMPLE_RANGED_WEAPONS

MARTIAL_ALL_CLASSES: frozenset[str] = frozenset({
    "barbarian",
    "fighter",
    "paladin",
    "ranger",
})
PURE_ARCANE_CASTERS: frozenset[str] = frozenset({
    "wizard",
    "sorcerer",
    "warlock",
})
FULL_CASTERS: frozenset[str] = frozenset({
    "bard",
    "cleric",
    "druid",
    "sorcerer",
    "warlock",
    "wizard",
})

# Campaign Tier (1-4: L1-4, L5-10, L11-16, L17-20) -> rarity ceiling & scroll spell levels.
RARITY_CAMPAIGN_TIER: dict[str, int] = {
    "mundane": 1,
    "common": 1,
    "uncommon": 1,
    "rare": 2,
    "very_rare": 3,
    "legendary": 4,
    "artifact": 4,
}

TIER_SCROLL_SPELL_LEVELS: dict[int, tuple[int, int]] = {
    1: (1, 2),
    2: (2, 4),
    3: (4, 6),
    4: (6, 9),
}

TIER_CONSUMABLE_RARITIES: dict[int, tuple[str, ...]] = {
    1: ("uncommon", "common"),
    2: ("rare", "uncommon"),
    3: ("very_rare", "rare"),
    4: ("very_rare", "rare"),
}

TIER_FALLBACK_RARITIES: dict[int, tuple[str, ...]] = {
    1: ("uncommon", "common"),
    2: ("rare", "uncommon"),
    3: ("very_rare", "rare", "uncommon"),
    4: ("legendary", "very_rare", "rare"),
}


# ---------------------------------------------------------------------------
# Declarative Hoard Specifications (Budget & Theme Only — Zero Fixed Tables)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class HoardSpec:
    """Declarative budget & thematic flavor for a major treasure hoard."""

    tier: int
    rarities: tuple[str, ...]
    theme_tags: tuple[str, ...] = ()
    major_count: int = 1
    consumable_count: int = 0
    scroll_count: int = 0
    pinned_items: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class HoardDrop:
    """One resolved party-fitted drop from the Major Loot Director."""

    item_id: str
    recipient_hero: str
    kind: str  # "pinned" | "major" | "consumable" | "scroll"
    identified: bool


# Declarative Blackmarsh boss / vault / shrine major hoard specifications.
# Replaces hardcoded `MAGIC_ENCOUNTER_DROPS` with zero-fixed-table budget specs.
ENCOUNTER_HOARD_SPECS: dict[str, HoardSpec] = {
    "encounter.bmci.honorable_men_cellar": HoardSpec(
        tier=2,
        rarities=("uncommon", "rare"),
        theme_tags=("stealth", "undercastle"),
        major_count=2,
    ),
    "encounter.bmdm.1307_naomi_glade": HoardSpec(
        tier=2,
        rarities=("rare", "uncommon"),
        theme_tags=("healing", "fey", "arcane"),
        major_count=1,
        consumable_count=1,
    ),
    "encounter.bmdm.1309_wizard_defiance_lethal": HoardSpec(
        tier=3,
        rarities=("very_rare", "rare"),
        theme_tags=("arcane", "fire"),
        major_count=2,
        scroll_count=1,
    ),
    "encounter.bmww.0515_lake_king_court": HoardSpec(
        tier=2,
        rarities=("uncommon", "rare"),
        theme_tags=("aquatic", "wilds"),
        major_count=2,
    ),
    "encounter.bmww.0616_ruchill_gorge_bridge": HoardSpec(
        tier=2,
        rarities=("rare", "uncommon"),
        theme_tags=("martial", "frontier"),
        major_count=2,
    ),
    "encounter.bmww.0413_cruk_kobolds": HoardSpec(
        tier=1,
        rarities=("uncommon",),
        theme_tags=("lightning", "wilds", "martial"),
        major_count=1,
    ),
    "encounter.bmsf.1609_shelleater_ambush": HoardSpec(
        tier=2,
        rarities=("uncommon", "rare"),
        theme_tags=("aquatic", "frontier", "mobility"),
        major_count=2,
    ),
    "encounter.bmsf.1709_weretiger_monolith": HoardSpec(
        tier=2,
        rarities=("rare", "uncommon"),
        theme_tags=("wilds", "frontier", "holy"),
        major_count=1,
        consumable_count=1,
    ),
    "encounter.bmo.1103_centaurs": HoardSpec(
        tier=2,
        rarities=("uncommon", "rare"),
        theme_tags=("steppe", "mobility", "frontier"),
        major_count=2,
    ),
    "encounter.bmr.bloodcrushers": HoardSpec(
        tier=2,
        rarities=("uncommon", "rare"),
        theme_tags=("nordic", "martial"),
        major_count=1,
        consumable_count=1,
    ),
    "encounter.bmr.rinisar_camp": HoardSpec(
        tier=2,
        rarities=("rare", "uncommon"),
        theme_tags=("nordic", "martial", "frontier"),
        major_count=2,
    ),
    "encounter.bmnw.2203_pixie_canopy": HoardSpec(
        tier=2,
        rarities=("uncommon", "rare"),
        theme_tags=("fey", "stealth", "arcane"),
        major_count=2,
        scroll_count=1,
    ),
    "encounter.bmgw.0605_planar_fire_breach": HoardSpec(
        tier=2,
        rarities=("rare", "uncommon"),
        theme_tags=("fire", "martial"),
        major_count=1,
        consumable_count=1,
    ),
    # High-tier regional boss hoards (Tiers 2-4)
    "encounter.bml.darkheart": HoardSpec(
        tier=2,
        rarities=("rare",),
        theme_tags=("undercastle", "necrotic", "holy"),
        major_count=1,
        consumable_count=1,
    ),
    "encounter.bmci.deep_vault_crucible": HoardSpec(
        tier=3,
        rarities=("rare", "very_rare"),
        theme_tags=("arcane", "undercastle", "radiant"),
        major_count=2,
        scroll_count=1,
    ),
    "encounter.bmnw.2401_cube_sentinel": HoardSpec(
        tier=3,
        rarities=("very_rare", "rare"),
        theme_tags=("arcane", "force", "martial"),
        major_count=2,
    ),
    "encounter.bmdm.2105_young_red_dragon": HoardSpec(
        tier=3,
        rarities=("very_rare", "rare"),
        theme_tags=("fire", "martial", "arcane"),
        major_count=2,
        consumable_count=1,
    ),
    "encounter.bmdm.2105_scytheback_lethal": HoardSpec(
        tier=4,
        rarities=("legendary", "very_rare"),
        theme_tags=("fire", "martial", "arcane"),
        major_count=2,
        consumable_count=1,
        scroll_count=1,
    ),
    "encounter.bmww.0214_young_black_dragon": HoardSpec(
        tier=3,
        rarities=("rare", "very_rare"),
        theme_tags=("acid", "wilds"),
        major_count=2,
        consumable_count=1,
    ),
    "encounter.bmww.0214_adult_black_dragon_lethal": HoardSpec(
        tier=4,
        rarities=("legendary", "very_rare"),
        theme_tags=("acid", "wilds", "arcane"),
        major_count=2,
        consumable_count=1,
        scroll_count=1,
    ),
}


# ---------------------------------------------------------------------------
# Hero Combat Profile & SRD 5.2.1 Usability Gate
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _HeroProfile:
    hero_id: str
    record: CharacterRecord
    unit: Unit | None
    scores: dict[str, int]
    armor_training: frozenset[str]
    shield_training: bool
    is_spellcaster: bool
    has_umd: bool
    mastery_weapons: frozenset[str]
    equipped_weapon_bases: frozenset[str]
    uses_two_handed: bool
    uses_ranged: bool
    uses_shield: bool
    unarmored: bool
    current_armor_ac: int
    current_weapon_bonus: int
    best_slot_rarity: dict[str, int]
    magic_item_count: int


def _has_umd(record: CharacterRecord, unit: Unit | None) -> bool:
    if unit is not None:
        return has_use_magic_device(unit)
    return (
        record.class_id == "rogue"
        and record.subclass == "thief"
        and (record.class_level or 1) >= 13
    )


def _armor_ac_for_hero(scores: dict[str, int], armor_spec: dict[str, Any]) -> int:
    base = int(armor_spec.get("base_ac", 10)) + int(armor_spec.get("ac_bonus", 0))
    if not armor_spec.get("add_dex", True):
        return base
    dex_mod = ability_modifier(scores["dexterity"])
    dex_max = armor_spec.get("dex_max")
    if dex_max is not None:
        dex_mod = min(dex_mod, int(dex_max))
    return base + dex_mod


def _unarmored_ac_for_hero(record: CharacterRecord, scores: dict[str, int]) -> int:
    dex_mod = ability_modifier(scores["dexterity"])
    if record.class_id == "monk":
        return 10 + dex_mod + ability_modifier(scores["wisdom"])
    if record.class_id == "barbarian":
        return 10 + dex_mod + ability_modifier(scores["constitution"])
    return 10 + dex_mod


def _build_hero_profile(record: CharacterRecord, unit: Unit | None) -> _HeroProfile:
    scores = effective_ability_scores(record)
    armor_training = w7_equipment.armor_training_categories(record)
    shield_training = w7_equipment.has_shield_training(record)
    is_caster = is_record_spellcaster(record, unit)
    umd = _has_umd(record, unit)

    masteries = {mastery_base_weapon(w) for w in (record.mastery_weapons or ())}
    if unit is not None:
        masteries |= {mastery_base_weapon(w) for w in (unit.mastery_weapons or ())}
    masteries.discard("")

    eq = record.equipped
    eq_weapon_ids: list[str] = []
    if eq.weapon_sets:
        for ws in eq.weapon_sets:
            if ws.main_hand:
                eq_weapon_ids.append(ws.main_hand)
            if ws.off_hand and not reg.is_shield_item(ws.off_hand):
                eq_weapon_ids.append(ws.off_hand)
    elif eq.weapon:
        eq_weapon_ids.append(eq.weapon)

    eq_weapon_bases: set[str] = set()
    uses_two_handed = False
    uses_ranged = record.fighting_style == "archery"
    current_weapon_bonus = 0
    for wid in eq_weapon_ids:
        it = get_item(wid)
        bw = mastery_base_weapon(wid)
        if bw:
            eq_weapon_bases.add(bw)
        if it and it.weapon:
            if it.weapon.get("two_handed"):
                uses_two_handed = True
            if it.weapon.get("attack_kind") == "ranged_weapon":
                uses_ranged = True
            bonus = int(it.weapon.get("attack_bonus", 0))
            if it.weapon.get("extra_damage_dice"):
                bonus = max(bonus, 2)
            current_weapon_bonus = max(current_weapon_bonus, bonus)
        else:
            wdef = reg.item_weapon_def(wid)
            if wdef:
                if wdef.two_handed:
                    uses_two_handed = True
                if wdef.attack_kind == "ranged_weapon":
                    uses_ranged = True

    uses_shield = bool(eq.shield)
    if eq.weapon_sets:
        for ws in eq.weapon_sets:
            if ws.off_hand and reg.is_shield_item(ws.off_hand):
                uses_shield = True

    armor_id = eq.armor
    armor_meta = get_item(armor_id) if armor_id else None
    unarmored = not armor_id or bool(
        armor_meta and armor_meta.armor and armor_meta.armor.get("armor_category") == "none"
    )
    if not unarmored and armor_meta and armor_meta.armor:
        current_armor_ac = _armor_ac_for_hero(scores, armor_meta.armor)
    else:
        current_armor_ac = _unarmored_ac_for_hero(record, scores)

    best_slot_rarity: dict[str, int] = {}
    magic_item_count = 0
    for stack in record.carried:
        if stack.qty <= 0:
            continue
        meta = get_item(stack.id)
        if meta is None or not meta.magic or meta.consumable:
            continue
        magic_item_count += 1
        if meta.slot:
            rk = item_rarity_rank(meta.id)
            best_slot_rarity[meta.slot] = max(best_slot_rarity.get(meta.slot, 0), rk)

    return _HeroProfile(
        hero_id=record.id,
        record=record,
        unit=unit,
        scores=scores,
        armor_training=armor_training,
        shield_training=shield_training,
        is_spellcaster=is_caster,
        has_umd=umd,
        mastery_weapons=frozenset(masteries),
        equipped_weapon_bases=frozenset(eq_weapon_bases),
        uses_two_handed=uses_two_handed,
        uses_ranged=uses_ranged,
        uses_shield=uses_shield,
        unarmored=unarmored,
        current_armor_ac=current_armor_ac,
        current_weapon_bonus=current_weapon_bonus,
        best_slot_rarity=best_slot_rarity,
        magic_item_count=magic_item_count,
    )


def hero_proficient_with_weapon(record: CharacterRecord, item: RegistryItem) -> bool:
    """Exact SRD 5.2.1 weapon proficiency check (Classes -> Core Traits, pp. 28-77)."""
    if item.weapon is None:
        return False
    base = mastery_base_weapon(item.id) or str(item.weapon.get("base_weapon") or "")
    cls = record.class_id

    # Magic Items -> Sun Blade (p. 248): proficient if proficient with shortswords or longswords.
    if item.id == "sun_blade":
        return (
            cls in MARTIAL_ALL_CLASSES
            or cls in {"rogue", "monk"}
            or (cls == "cleric" and record.divine_order == "protector")
            or (cls == "druid" and record.primal_order == "warden")
        )

    if base in SIMPLE_WEAPONS:
        return True
    if cls in MARTIAL_ALL_CLASSES:
        return True
    if cls == "cleric" and record.divine_order == "protector":
        return True
    if cls == "druid" and record.primal_order == "warden":
        return True
    if cls == "monk":
        # Core Monk Traits (p. 49): Simple weapons and Martial weapons that have the Light property.
        return bool(item.weapon.get("light"))
    if cls == "rogue":
        # Core Rogue Traits (p. 61): Simple weapons and Martial weapons with Finesse or Light.
        return bool(item.weapon.get("finesse") or item.weapon.get("light"))
    return False


def _attunement_prereqs_ok(profile: _HeroProfile, item: RegistryItem) -> bool:
    """Check SRD 5.2.1 class/spellcaster attunement prerequisites via `attunement_eligibility`."""
    if not item.requires_attunement:
        return True
    if profile.has_umd:
        return True
    # Delegate to canonical `attunement_eligibility` on a clean probe copy so class/spellcaster
    # rules stay single-sourced in `srd/magic_items.py` without tripping slot-limit/duplicate checks.
    probe_rec = profile.record.model_copy(update={"carried": []})
    probe_stack = ItemStack(id=item.id, name=item.name, qty=1, identified=True, attuned=False)
    ok, _reason = attunement_eligibility(probe_rec, probe_stack, profile.unit)
    return ok


def _hero_uses_strength(profile: _HeroProfile) -> bool:
    cls = profile.record.class_id
    if cls in {"barbarian", "paladin"}:
        return True
    if cls == "fighter":
        return profile.scores["strength"] >= profile.scores["dexterity"] or (
            profile.record.fighting_style != "archery" and not (profile.uses_ranged and not profile.uses_shield)
        )
    if cls == "cleric" and profile.record.divine_order == "protector":
        return True
    if cls == "ranger":
        return profile.scores["strength"] > profile.scores["dexterity"]
    return False


def _hero_prefers_stealth(profile: _HeroProfile) -> bool:
    rec = profile.record
    if rec.class_id in {"rogue", "ranger", "monk"}:
        return True
    skills = set(rec.skills or ())
    if profile.unit is not None:
        skills |= set(profile.unit.skills or ())
    return "stealth" in skills and "heavy" not in profile.armor_training


def _evaluate_weapon_fit(profile: _HeroProfile, item: RegistryItem) -> tuple[bool, float]:
    """Hard usability gate + registered-variant fitting score for weapons & combat staves."""
    w = item.weapon
    if w is None:
        return False, 0.0
    rec = profile.record
    cls = rec.class_id
    base = mastery_base_weapon(item.id) or str(w.get("base_weapon") or "")
    attack_kind = str(w.get("attack_kind", "melee"))
    is_finesse = bool(w.get("finesse"))
    is_light = bool(w.get("light"))
    is_two_handed = bool(w.get("two_handed"))
    is_ranged = attack_kind == "ranged_weapon"

    # Spellcasting staves (Staff of Healing, Staff of Power): already gated by attunement_classes.
    if item.category == "staff":
        if item.attunement_classes or item.attunement_spellcaster or item.granted_abilities:
            score = 3.5 if cls in FULL_CASTERS else 1.5
            return True, score
        # Staff of Striking (no class restriction): awesome for Monks, quarterstaff users, or staff-bearing casters.
        if cls == "monk":
            return True, 4.5
        if "quarterstaff" in profile.equipped_weapon_bases or "quarterstaff" in profile.mastery_weapons:
            return True, 3.5
        if cls in FULL_CASTERS and cls not in {"cleric", "bard"}:
            return True, 2.2
        if not hero_proficient_with_weapon(rec, item):
            return False, 0.0
        return _hero_uses_strength(profile), 1.5

    # Hard SRD 5.2.1 weapon proficiency gate.
    if not hero_proficient_with_weapon(rec, item):
        return False, 0.0

    # Pure arcane casters (Wizard, Sorcerer, Warlock) want wands/staves/wondrous items, not martial weapons.
    if cls in PURE_ARCANE_CASTERS:
        return False, 0.0

    # Non-martial full casters (Bard, non-Protector Cleric, non-Warden Druid): only simple weapons
    # that genuinely match their combat role (never random javelins/greatclubs unless equipped).
    if cls == "cleric" and rec.divine_order != "protector":
        if is_ranged or is_two_handed or base not in {"mace", "quarterstaff", "spear", "dagger"}:
            return False, 0.0
        score = 2.0 + (2.0 if base in profile.equipped_weapon_bases else 0.0)
        return True, score
    if cls == "druid" and rec.primal_order != "warden":
        if is_ranged or is_two_handed or base not in {"quarterstaff", "spear", "sickle", "dagger", "club"}:
            return False, 0.0
        score = 2.0 + (2.0 if base in profile.equipped_weapon_bases else 0.0)
        return True, score
    if cls == "bard":
        # SRD 5.2.1 Bard: Simple weapons only; prefer Finesse/Ranged light arms if DEX-led.
        if is_two_handed and not is_ranged:
            return False, 0.0
        if not (is_finesse or is_ranged):
            return False, 0.0
        score = 2.0 + (1.5 if base in profile.equipped_weapon_bases else 0.0)
        return True, score

    # Monk (SRD 5.2.1 p. 50): Monk Weapons = Simple melee OR Martial melee with Light property
    # (exclude Two-Handed heavy Simple weapons like Greatclub and pure bows).
    if cls == "monk":
        if is_ranged or is_two_handed:
            return False, 0.0
        if not (base in SIMPLE_MELEE_WEAPONS or is_light or item.id == "sun_blade"):
            return False, 0.0
        score = 2.5
        if base in {"quarterstaff", "shortsword", "scimitar", "dagger", "spear"} or item.id == "sun_blade":
            score += 1.8
        if item.id == "quarterstaff_of_the_acrobat":
            score += 2.5
        if base in profile.equipped_weapon_bases:
            score += 2.5
        return True, score

    # Rogue (SRD 5.2.1 p. 62): Sneak Attack strictly requires a Finesse or Ranged weapon!
    if cls == "rogue":
        if not (is_finesse or is_ranged):
            return False, 0.0
        score = 2.8
        if base in profile.mastery_weapons:
            score += 3.5
        if base in profile.equipped_weapon_bases:
            score += 3.0
        if item.id in {"sun_blade", "vicious_rapier", "weapon_of_warning_dagger"}:
            score += 1.5
        return True, score

    # Martial heroes (Fighter, Paladin, Barbarian, Ranger, Protector Cleric, Warden Druid)
    str_score = profile.scores["strength"]
    dex_score = profile.scores["dexterity"]
    dex_primary = (dex_score >= str_score + 2) or (
        cls == "ranger" and dex_score >= str_score
    ) or (rec.fighting_style == "archery" and dex_score >= str_score)
    str_primary = (str_score >= dex_score + 2) or cls in {"barbarian", "paladin"}

    # Tabletop GM Martial Quality Gate: martial-trained warriors (Fighter, Paladin, Barbarian,
    # Ranger) should not receive plain +1/+2/+3 Simple sticks/knives (e.g. +1 Quarterstaff or
    # +1 Dagger) unless they explicitly chose Weapon Mastery in or currently equip that base.
    # Signature magic weapons (e.g. Javelin of Lightning, Thunderous Greatclub) stay eligible!
    is_plain_plus = item.id.endswith(("_plus1", "_plus2", "_plus3"))
    if cls in MARTIAL_ALL_CLASSES and base in SIMPLE_WEAPONS and is_plain_plus:
        if base not in profile.mastery_weapons and base not in profile.equipped_weapon_bases:
            return False, 0.0
    if cls in {"fighter", "paladin", "barbarian"} and base == "quarterstaff":
        if base not in profile.mastery_weapons and base not in profile.equipped_weapon_bases:
            return False, 0.0

    # Barbarian Rage bonus damage applies to Strength melee attacks (SRD 5.2.1 p. 29).
    if cls == "barbarian":
        if is_ranged:
            return False, 0.0
        if is_light and int(w.get("damage_die", 6)) <= 6 and base not in profile.equipped_weapon_bases:
            return False, 0.0
        if base == "rapier":
            return False, 0.0

    # Strict STR vs DEX alignment (no Heavy Greataxe for DEX Ranger; no Longbow for STR Paladin).
    if dex_primary:
        if not (is_finesse or is_ranged):
            return False, 0.0
    elif str_primary:
        if is_ranged and not profile.uses_ranged:
            return False, 0.0
        if base == "dagger" and base not in profile.equipped_weapon_bases and base not in profile.mastery_weapons:
            return False, 0.0
    else:
        # Balanced STR/DEX (e.g. standard-array Fighter 15 STR / 14 DEX): respect equipped style.
        if is_ranged and not profile.uses_ranged and base not in profile.mastery_weapons:
            return False, 0.0
        if (
            not is_ranged
            and not is_finesse
            and profile.uses_ranged
            and rec.fighting_style == "archery"
            and base not in profile.equipped_weapon_bases
        ):
            return False, 0.0

    # Registered-variant fitting score: strongly prefer hero's Weapon Mastery, equipped base weapon,
    # and Fighting Style.
    score = 2.2
    if base in profile.mastery_weapons:
        score += 4.0
    if base in profile.equipped_weapon_bases:
        score += 3.5

    style = rec.fighting_style
    if style == "archery" and is_ranged:
        score += 2.5
    elif style == "great_weapon_fighting" and is_two_handed and not is_ranged:
        score += 2.5
    elif style == "two_weapon_fighting" and is_light:
        score += 2.5
    elif style == "dueling" and not is_two_handed and not is_ranged:
        score += 2.0
    elif profile.uses_shield and not is_two_handed and not is_ranged:
        score += 1.5
    elif profile.uses_two_handed and is_two_handed and not is_ranged:
        score += 1.5

    # Upgrade awareness: boost genuine upgrades, dampen lateral/downgrades.
    cand_bonus = int(w.get("attack_bonus", 0))
    if w.get("extra_damage_dice") or w.get("slayer_dice"):
        cand_bonus = max(cand_bonus, 2)
    if cand_bonus > profile.current_weapon_bonus:
        score += 1.8
    elif profile.current_weapon_bonus > 0 and cand_bonus <= profile.current_weapon_bonus:
        score *= 0.45

    return True, score


def _evaluate_armor_fit(profile: _HeroProfile, item: RegistryItem) -> tuple[bool, float]:
    """Hard SRD 5.2.1 armor training, STR min, Stealth, and Unarmored Defense gate."""
    a = item.armor
    if a is None:
        return False, 0.0
    rec = profile.record
    cat = str(a.get("armor_category", "none"))
    if cat == "none":
        # Unarmored magic robes/attire fit unarmored heroes.
        return (True, 2.5) if profile.unarmored else (False, 0.0)

    # Hard Armor Training gate (SRD 5.2.1 p. 92; honors Cleric Protector & Druid Warden).
    if cat not in profile.armor_training and not item.modifiers.get("auto_trained_armor"):
        return False, 0.0

    # Hard STR minimum gate (SRD 5.2.1 p. 92; Mithral clears strength_min).
    str_min = a.get("strength_min")
    if str_min is not None and not item.modifiers.get("ignore_strength_min"):
        if profile.scores["strength"] < int(str_min):
            return False, 0.0

    # Hard Stealth sensitivity gate: do not hand Stealth-Disadvantage armor to Rogues / stealth scouts
    # unless it's Mithral (ignore_stealth_disadvantage / stealth_disadvantage=False).
    stealth_disadv = bool(a.get("stealth_disadvantage")) and not bool(
        item.modifiers.get("ignore_stealth_disadvantage")
    )
    if stealth_disadv and _hero_prefers_stealth(profile):
        return False, 0.0

    cand_ac = _armor_ac_for_hero(profile.scores, a)

    # Barbarian Unarmored Defense check: only offer armor if it improves AC or adds crit-immunity/Mithral.
    has_special_trait = bool(item.modifiers.get("negate_critical_hits")) or not stealth_disadv
    if rec.class_id == "barbarian" and profile.unarmored:
        if cand_ac <= profile.current_armor_ac and not item.modifiers.get("negate_critical_hits"):
            return False, 0.0

    # Avoid handing clearly worse armor (e.g., +1 Chain Shirt AC 16 to Plate AC 18 wearer).
    if cand_ac < profile.current_armor_ac and not has_special_trait:
        return False, 0.0
    if cand_ac < profile.current_armor_ac - 1:
        return False, 0.0

    score = 2.4
    if cand_ac > profile.current_armor_ac:
        score += 2.0 + 0.8 * min(4, cand_ac - profile.current_armor_ac)
    if item.modifiers.get("negate_critical_hits"):
        score += 1.5
    if rec.equipped.armor and item.srd_base_armor:
        cur_meta = get_item(rec.equipped.armor)
        if cur_meta and cur_meta.srd_base_armor == item.srd_base_armor:
            score += 1.5
    return True, score


def _evaluate_shield_fit(profile: _HeroProfile, item: RegistryItem) -> tuple[bool, float]:
    """Hard SRD 5.2.1 shield training & playstyle gate."""
    if not profile.shield_training:
        return False, 0.0
    cls = profile.record.class_id
    # Do not give a shield to a dedicated Two-Handed / Archer hero who does not use shields.
    if not profile.uses_shield and (profile.uses_two_handed or profile.uses_ranged):
        if cls not in {"cleric", "druid"}:
            return False, 0.0
    if cls == "barbarian" and not profile.uses_shield:
        return False, 0.0
    score = 3.2 if profile.uses_shield else 1.8
    if cls in {"paladin", "cleric", "druid", "fighter"}:
        score += 1.0
    return True, score


def _evaluate_magic_item_fit(profile: _HeroProfile, item: RegistryItem) -> tuple[bool, float]:
    """Evaluate wands, rods, apparel, wondrous items, and potions against a hero profile."""
    rec = profile.record
    cls = rec.class_id
    mods = item.modifiers

    # Bracers of Defense: strictly for unarmored, shieldless heroes (Monk, Wizard, Sorcerer, unarmored Barbarian).
    if mods.get("unarmored_ac_bonus"):
        if not profile.unarmored or profile.uses_shield:
            return False, 0.0
        return True, 4.2 if cls in {"monk", "wizard", "sorcerer", "barbarian"} else 2.5

    # Ability-floor items (Gauntlets of Ogre Power, Belts of Giant Strength, Headband of Intellect, Amulet of Health).
    floors = mods.get("ability_floor")
    if isinstance(floors, dict) and floors:
        useful = False
        for ab, floor_val in floors.items():
            cur_val = profile.scores.get(ab, 10)
            if int(floor_val) <= cur_val:
                continue
            if ab == "strength":
                if not _hero_uses_strength(profile):
                    continue
                useful = True
            elif ab == "intelligence":
                # Best for Wizards or INT-light tacticians; avoid dead pick if already >= 19.
                if cls == "wizard" or cur_val < 16:
                    useful = True
            else:
                # Constitution (Amulet of Health) etc. benefits any hero below floor!
                useful = True
        if not useful:
            return False, 0.0
        bonus = 4.0 if ("strength" in floors and _hero_uses_strength(profile)) else 3.2
        if "intelligence" in floors and cls == "wizard":
            bonus = 4.5
        return True, bonus

    # Potions (universal except Giant Strength potions which fit STR users).
    if item.category == "potion":
        eff = item.exploration_effect or {}
        if "strength_floor" in eff:
            if not _hero_uses_strength(profile) or int(eff["strength_floor"]) <= profile.scores["strength"]:
                return False, 0.0
            return True, 3.0
        return True, 2.0

    # Wands & Rods
    if item.category == "wand":
        if item.attunement_spellcaster or mods.get("spell_attack_bonus"):
            return (True, 4.0 if cls in FULL_CASTERS else 2.2) if profile.is_spellcaster or profile.has_umd else (False, 0.0)
        # Wand of Magic Missiles (no attunement): great for casters or anyone needing reliable Force range.
        return True, (3.2 if cls in FULL_CASTERS else 1.8)

    if item.category == "rod":
        # Rod of Resurrection (SRD 5.2.1 p. 242: requires attunement, no class restriction; ideal for healers).
        return True, (4.2 if cls in {"cleric", "paladin", "druid", "bard"} else 2.0)

    # Spellcaster wondrous items (Pearl of Power, etc.)
    if item.attunement_spellcaster:
        return True, (4.0 if cls in FULL_CASTERS else 2.5)

    # Stealth / Sleight of Hand apparel
    if mods.get("stealth_advantage") or (isinstance(mods.get("skill_bonus"), dict) and "sleight_of_hand" in mods["skill_bonus"]):
        if _hero_prefers_stealth(profile):
            return True, 3.8
        # Avoid handing stealth gear to a heavy-armor clanker if anyone else is stealthy (still usable as fallback).
        if not profile.unarmored and w7_equipment.armor_stealth_disadvantage(rec):
            return True, 0.6
        return True, 1.8

    # Universal protective / mobility / utility apparel & wondrous items
    score = 2.4
    if mods.get("ac_bonus") or mods.get("save_bonus") or mods.get("displacement"):
        score += 1.0
    if mods.get("ignore_heavy_armor_speed_penalty") and "heavy" in profile.armor_training:
        score += 1.2
    if mods.get("darkvision_bonus_feet") and (profile.unit is None or not (profile.unit.darkvision_feet or 0)):
        score += 1.2
    return True, score


def can_hero_use_item(
    record: CharacterRecord,
    item: RegistryItem,
    unit: Unit | None = None,
) -> tuple[bool, float]:
    """Strict SRD 5.2.1 usability gate + fitness score for `(record, item)`.

    Returns `(eligible, fit_score)`. `eligible=False` strictly blocks dead ("Sai of Death") drops.
    """
    profile = _build_hero_profile(record, unit)
    return _can_profile_use_item(profile, item)


def _can_profile_use_item(profile: _HeroProfile, item: RegistryItem) -> tuple[bool, float]:
    if not _attunement_prereqs_ok(profile, item):
        return False, 0.0
    if item.category == "scroll":
        sid = scroll_spell_id(item.id)
        if not sid:
            return False, 0.0
        return _evaluate_scroll_fit(profile, sid)
    if item.weapon is not None:
        return _evaluate_weapon_fit(profile, item)
    if item.armor is not None:
        return _evaluate_armor_fit(profile, item)
    if item.category == "shield":
        return _evaluate_shield_fit(profile, item)
    return _evaluate_magic_item_fit(profile, item)


def _record_on_class_spell_list(record: CharacterRecord, unit: Unit | None, spell_id: str) -> bool:
    if unit is not None:
        return is_on_class_spell_list(unit, spell_id)
    info = SPELLS.get(spell_id)
    if info is None:
        return False
    cls = record.class_id
    classes = set(info.get("classes", ()))
    if cls in classes:
        return True
    if cls == "bard" and (record.class_level or 1) >= 10 and ({"cleric", "druid", "wizard"} & classes):
        return True
    return False


def _evaluate_scroll_fit(profile: _HeroProfile, spell_id: str) -> tuple[bool, float]:
    """SRD 5.2.1 Spell Scroll usability gate (pp. 64, 241-242): class spell list or Thief L13 UMD."""
    info = SPELLS.get(spell_id)
    if info is None:
        return False, 0.0
    on_list = _record_on_class_spell_list(profile.record, profile.unit, spell_id)
    if not on_list and not profile.has_umd:
        return False, 0.0
    lvl = int(info.get("level", 1))
    score = 2.5 if on_list else 1.5
    # Prefer spells within or near the caster's castable slot tier (less risk of DC check failure).
    if profile.unit is not None:
        max_lvl = max_castable_spell_level(profile.unit)
        if lvl <= max_lvl:
            score += 1.2
        elif lvl <= max_lvl + 1:
            score += 0.5
        # Wizard spellbook transcription bonus (SRD 5.2.1 p. 78, p. 242)!
        if profile.record.class_id == "wizard" and "wizard" in info.get("classes", ()):
            sel = profile.unit.spell_selection
            known = set(sel.spellbook + sel.savant) if sel else set()
            if spell_id not in known:
                score += 2.2
    elif profile.record.class_id == "wizard" and "wizard" in info.get("classes", ()):
        score += 1.5
    return True, score


# ---------------------------------------------------------------------------
# Deterministic Seeding, Candidate Queries & GM Spotlight Selection
# ---------------------------------------------------------------------------


def _deterministic_rng(state: State, encounter_id: str, rng: random.Random | None) -> random.Random:
    if rng is not None:
        return rng
    payload = f"loot_director:v1:{state.elapsed_rounds}:{state.next_acquired_seq}:{encounter_id}"
    seed = int.from_bytes(hashlib.sha256(payload.encode("utf-8")).digest()[:8], "big")
    return random.Random(seed)


def _item_campaign_tier(item: RegistryItem) -> int:
    if item.shop_tier is not None:
        return item.shop_tier
    return RARITY_CAMPAIGN_TIER.get(item.rarity, 1)


def _weighted_pick(rng: random.Random, weighted: list[tuple[Any, float]]) -> Any:
    total = sum(w for _, w in weighted)
    if total <= 0:
        return weighted[0][0]
    target = rng.random() * total
    acc = 0.0
    for val, w in weighted:
        acc += w
        if acc >= target:
            return val
    return weighted[-1][0]


def _playable_scroll_candidates(tier: int) -> list[RegistryItem]:
    """Build dynamic `spell_scroll:<spell_id>` candidates from implemented SRD 5.2.1 spells."""
    from srd.abilities import ABILITIES

    min_lvl, max_lvl = TIER_SCROLL_SPELL_LEVELS.get(tier, (1, 3))
    out: list[RegistryItem] = []
    for sid in sorted(SPELLS):
        info = SPELLS[sid]
        lvl = int(info.get("level", 0))
        if not (min_lvl <= lvl <= max_lvl):
            continue
        ab = ABILITIES.get(sid)
        if ab is None or ab.disabled_reason:
            continue
        item = get_item(make_scroll_id(sid))
        if item is not None:
            out.append(item)
    return out


def _query_hoard_candidates(
    *,
    tier: int,
    rarities: tuple[str, ...],
    consumable: bool,
) -> list[RegistryItem]:
    """Live registry query over `major_hoard` items (zero fixed tables; auto-includes Wave 4+)."""
    raw = query_items(
        pools=("major_hoard",),
        rarities=rarities,
        max_tier=min(4, tier + 1),
    )
    out: list[RegistryItem] = []
    for it in raw:
        if not it.magic:
            continue
        if bool(it.consumable) != consumable:
            continue
        if it.shop_tier is not None and it.shop_tier > tier:
            continue
        if _item_campaign_tier(it) > tier and it.rarity not in rarities:
            continue
        out.append(it)
    out.sort(key=lambda it: it.id)
    return out


def _party_owned_nonconsumables(state: State) -> set[str]:
    owned: set[str] = set()
    for rec in state.party.records.values():
        for stack in rec.carried:
            if stack.qty <= 0:
                continue
            meta = get_item(stack.id)
            if meta and meta.magic and not meta.consumable:
                owned.add(meta.id)
    return owned


def _score_and_pick_pair(
    profiles: list[_HeroProfile],
    candidates: list[RegistryItem],
    *,
    spec: HoardSpec,
    rng: random.Random,
    party_owned: set[str],
    picked_this_hoard: set[str],
    allow_duplicates: bool = False,
) -> tuple[RegistryItem, _HeroProfile] | None:
    """Two-stage GM Spotlight selection:
    1) Pick the spotlight hero weighted by fewest magic items (eliminates catalog-size skew
       when martial gear outnumbers caster/rogue items in registry.json).
    2) Pick the best fitting registered item for that hero by SRD usability, theme, rarity & slot need.
    """
    if not profiles or not candidates:
        return None

    theme_set = set(spec.theme_tags)
    primary_rarity = spec.rarities[0] if spec.rarities else ""

    # Gather eligible (item, item_weight) per hero so catalog size never biases hero selection.
    per_hero: list[tuple[_HeroProfile, list[tuple[RegistryItem, float]], float]] = []
    for prof in profiles:
        hero_items: list[tuple[RegistryItem, float]] = []
        best_theme = 1.0
        for item in candidates:
            if not item.consumable and not allow_duplicates:
                if item.id in party_owned or item.id in picked_this_hoard:
                    continue
            if item.id in picked_this_hoard and not item.consumable:
                continue

            ok, fit_score = _can_profile_use_item(prof, item)
            if not ok or fit_score <= 0.0:
                continue

            theme_overlap = len(theme_set & set(item.theme_tags))
            theme_mult = 1.0 + 1.6 * theme_overlap
            best_theme = max(best_theme, 1.0 + 0.35 * theme_overlap)
            rarity_mult = 1.5 if item.rarity == primary_rarity else 1.0

            slot_mult = 1.0
            if item.slot and not item.consumable:
                existing_rk = prof.best_slot_rarity.get(item.slot, 0)
                cand_rk = item_rarity_rank(item.id)
                if existing_rk == 0:
                    slot_mult = 1.8
                elif cand_rk > existing_rk:
                    slot_mult = 1.3
                else:
                    slot_mult = 0.25

            hero_items.append((item, fit_score * theme_mult * rarity_mult * slot_mult))
        if hero_items:
            per_hero.append((prof, hero_items, best_theme))

    if not per_hero:
        return None

    # Stage 1: GM "Share the Spotlight" hero choice (strong preference for heroes behind on magic items).
    min_magic = min(prof.magic_item_count for prof, _, _ in per_hero)
    hero_weights: list[tuple[tuple[_HeroProfile, list[tuple[RegistryItem, float]]], float]] = []
    for prof, hero_items, best_theme in per_hero:
        delta = max(0, prof.magic_item_count - min_magic)
        spotlight_mult = 1.0 / ((1.0 + 2.5 * delta) ** 2)
        hero_weights.append(((prof, hero_items), spotlight_mult * best_theme))

    chosen_prof, chosen_items = _weighted_pick(rng, hero_weights)
    # Stage 2: Pick best party-fitted item for the spotlight hero.
    chosen_item = _weighted_pick(rng, chosen_items)
    return chosen_item, chosen_prof


def roll_hoard(
    state: State,
    spec: HoardSpec,
    *,
    encounter_id: str = "",
    rng: random.Random | None = None,
    recipient_hero: str | None = None,
) -> list[HoardDrop]:
    """Deterministically roll 100% party-fitted Major Loot drops for `spec`."""
    if not state.party.records:
        return []

    det_rng = _deterministic_rng(state, encounter_id, rng)
    hero_ids = (
        [recipient_hero]
        if recipient_hero and recipient_hero in state.party.records
        else sorted(state.party.records)
    )
    profiles = [
        _build_hero_profile(state.party.records[hid], state.party.units.get(hid))
        for hid in hero_ids
    ]
    party_owned = _party_owned_nonconsumables(state)
    picked_this_hoard: set[str] = set()
    drops: list[HoardDrop] = []

    def _record_pick(item: RegistryItem, prof: _HeroProfile, kind: str) -> None:
        # SRD 5.2.1 p. 205 (Identifying a Magic Item): potions are identified by taste;
        # p. 244 (Spell Scroll): scrolls on a caster's list are intelligible on sight.
        # Permanent magic gear drops unidentified for Identify / Short Rest study.
        identified = True if kind in {"consumable", "scroll"} else (not item.magic)
        drops.append(
            HoardDrop(
                item_id=item.id,
                recipient_hero=prof.hero_id,
                kind=kind,
                identified=identified,
            )
        )
        picked_this_hoard.add(item.id)
        if item.magic and not item.consumable:
            party_owned.add(item.id)
            prof.magic_item_count += 1
            if item.slot:
                rk = item_rarity_rank(item.id)
                prof.best_slot_rarity[item.slot] = max(prof.best_slot_rarity.get(item.slot, 0), rk)

    # 1) Pinned lore-critical story relics (only when explicitly declared on a story HoardSpec)
    for pinned_id in spec.pinned_items:
        item = get_item(pinned_id)
        if item is None:
            continue
        chosen = _score_and_pick_pair(
            profiles,
            [item],
            spec=spec,
            rng=det_rng,
            party_owned=set(),
            picked_this_hoard=set(),
            allow_duplicates=True,
        )
        prof = chosen[1] if chosen is not None else min(profiles, key=lambda p: p.magic_item_count)
        _record_pick(item, prof, "pinned")

    # 2) Major non-consumable magic gear/items (strictly 100% party-usable!)
    rarity_tiers_to_try: list[tuple[str, ...]] = [spec.rarities]
    fallback_rars = TIER_FALLBACK_RARITIES.get(spec.tier, ("uncommon", "rare"))
    if fallback_rars != spec.rarities:
        rarity_tiers_to_try.append(fallback_rars)
    all_magic_rars = ("uncommon", "rare", "very_rare", "legendary", "common")
    rarity_tiers_to_try.append(all_magic_rars)

    for _ in range(max(0, spec.major_count)):
        picked: tuple[RegistryItem, _HeroProfile] | None = None
        for allow_dups in (False, True):
            for rars in rarity_tiers_to_try:
                cands = _query_hoard_candidates(tier=spec.tier, rarities=rars, consumable=False)
                picked = _score_and_pick_pair(
                    profiles,
                    cands,
                    spec=spec,
                    rng=det_rng,
                    party_owned=party_owned,
                    picked_this_hoard=picked_this_hoard,
                    allow_duplicates=allow_dups,
                )
                if picked is not None:
                    break
            if picked is not None:
                break
        if picked is not None:
            _record_pick(picked[0], picked[1], "major")

    # 3) Party-usable Spell Scrolls (gracefully falls back to usable potion if party has 0 casters/UMD)
    extra_consumables = 0
    if spec.scroll_count > 0:
        scroll_cands = _playable_scroll_candidates(spec.tier)
        for _ in range(spec.scroll_count):
            picked = _score_and_pick_pair(
                profiles,
                scroll_cands,
                spec=spec,
                rng=det_rng,
                party_owned=set(),
                picked_this_hoard=picked_this_hoard,
                allow_duplicates=True,
            )
            if picked is not None:
                _record_pick(picked[0], picked[1], "scroll")
            else:
                extra_consumables += 1

    # 4) Magic consumables (potions/elixirs)
    total_consumables = max(0, spec.consumable_count) + extra_consumables
    if total_consumables > 0:
        cons_rars = TIER_CONSUMABLE_RARITIES.get(spec.tier, ("uncommon", "common"))
        cons_cands = _query_hoard_candidates(tier=spec.tier, rarities=cons_rars, consumable=True)
        if not cons_cands:
            cons_cands = _query_hoard_candidates(
                tier=4,
                rarities=("common", "uncommon", "rare", "very_rare"),
                consumable=True,
            )
        for _ in range(total_consumables):
            picked = _score_and_pick_pair(
                profiles,
                cons_cands,
                spec=spec,
                rng=det_rng,
                party_owned=set(),
                picked_this_hoard=set(),
                allow_duplicates=True,
            )
            if picked is not None:
                _record_pick(picked[0], picked[1], "consumable")

    return drops


def grant_hoard(
    state: State,
    spec: HoardSpec,
    *,
    encounter_id: str = "",
    rng: random.Random | None = None,
    recipient_hero: str | None = None,
) -> list[str]:
    """Roll and grant party-fitted Major Loot directly to each fitted hero's inventory."""
    from adventure.merchants import acquire_item

    drops = roll_hoard(
        state,
        spec,
        encounter_id=encounter_id,
        rng=rng,
        recipient_hero=recipient_hero,
    )
    notes: list[str] = []
    for drop in drops:
        record = state.party.records.get(drop.recipient_hero)
        if record is None:
            continue
        stack = acquire_item(
            state,
            record,
            drop.item_id,
            qty=1,
            identified=drop.identified,
        )
        label = item_display_name(stack.id, identified=stack.identified)
        notes.append(f"Found {label} ({record.name}).")
    return notes


def grant_encounter_hoard(
    state: State,
    encounter_id: str,
    *,
    rng: random.Random | None = None,
    recipient_hero: str | None = None,
) -> list[str]:
    """Grant party-fitted Major Loot for a registered Blackmarsh boss/vault encounter."""
    spec = ENCOUNTER_HOARD_SPECS.get(encounter_id)
    if spec is None:
        return []
    return grant_hoard(
        state,
        spec,
        encounter_id=encounter_id,
        rng=rng,
        recipient_hero=recipient_hero,
    )
