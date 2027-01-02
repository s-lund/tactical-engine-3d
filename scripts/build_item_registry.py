#!/usr/bin/env python3
"""Generates content/items/registry.json — the single canonical item & visual-asset registry.

Grounded in rules/SRD_CC_v5.2.1.pdf (Equipment pp. 89–103; Magic Items pp. 204–253; see NOTICE).
Consumed by:
- engine-backend/srd/item_registry.py (runtime catalog, stats, pricing, attunement, charges, tags)
- engine-backend/adventure/merchants.py (tag-driven dynamic merchant stock resolution)
- game-godot/tools/import_bodies.py (3D outfits, head/cloak slot pieces, held weapons/shields/lights, keep_head/hide_hair)
- game-godot/scripts/hero_gear.gd & hero_model.gd (3D visual refs, magic shaders, non_metallic hints)
- scripts/build_item_icons.py (automated 3D->2D icons, tinted variants, scroll composites)
- scripts/gear_parity.py (docs/gear-parity.md missing-asset & stand-in audit report)

Additive gear waves live as declarative JSON files under `content/items/waves/*.json` and are
validated & merged automatically on every run (no Python generator edits needed for future waves).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WAVES_DIR = ROOT / "content/items/waves"
sys.path.insert(0, str(ROOT / "engine-backend"))

from srd.equipment import ARMOR, WEAPONS  # noqa: E402
from srd.gear_pool import (  # noqa: E402
    EXTRA_ARMOR,
    EXTRA_SHIELDS,
    EXTRA_WEAPONS,
    REGIONAL_MERCHANT_STOCK,
    WEAPON_META,
)
from srd.prices import ARMOR_COST_CP, WEAPON_COST_CP  # noqa: E402

# SRD 5.2.1 Magic Item Rarities and Values (p. 205–206)
RARITY_BASE_GP: dict[str, int] = {
    "mundane": 0,
    "common": 100,
    "uncommon": 400,
    "rare": 4000,
    "very_rare": 40000,
    "legendary": 200000,
}

# Declarative distribution & taxonomy vocabulary (validated across base registry and all wave JSONs)
VALID_POOLS: frozenset[str] = frozenset({
    "merchant_core",
    "merchant_rotating",
    "major_hoard",
    "diegetic_only",
})
VALID_REGIONS: frozenset[str] = frozenset({
    "castle_intrigue",
    "dragon_mountain",
    "western_wilds",
    "southern_frontier",
    "ostrobard",
    "raven",
    "northeast_wilds",
    "greywoods_shire",
    "smoking_bay",
})
VALID_MERCHANT_TAGS: frozenset[str] = frozenset({
    "martial",
    "arcane",
    "divine",
    "apothecary",
    "outfitter",
}) | frozenset(f"region:{r}" for r in VALID_REGIONS)

VALID_THEME_TAGS: frozenset[str] = frozenset({
    "fire",
    "cold",
    "lightning",
    "acid",
    "poison",
    "radiant",
    "necrotic",
    "force",
    "thunder",
    "aquatic",
    "stealth",
    "undercastle",
    "frontier",
    "fey",
    "steppe",
    "nordic",
    "holy",
    "cult",
    "arcane",
    "martial",
    "healing",
    "mobility",
    "utility",
    "wilds",
})
VALID_CATEGORIES: frozenset[str] = frozenset({
    "weapon",
    "armor",
    "shield",
    "apparel",
    "potion",
    "consumable",
    "gear",
    "wand",
    "staff",
    "rod",
    "wondrous",
    "scroll",
})
VALID_SLOTS: frozenset[str | None] = frozenset({
    None,
    "main_hand",
    "off_hand",
    "armor",
    "head",
    "neck",
    "cloak",
    "hands",
    "belt",
    "boots",
    "ring",
})
VALID_MESH_KINDS: frozenset[str] = frozenset({"none", "outfit", "held", "head", "cloak"})
VALID_MODEL_STATUS: frozenset[str] = frozenset({"dedicated", "standin", "tinted_standin", "icon_only"})
VALID_ICON_SOURCES: frozenset[str] = frozenset({"rendered_3d", "tinted_3d", "painted_2d", "scroll_composite"})
FORBIDDEN_TRADEMARK_RE = re.compile(r"\bdungeons\s*(?:&|and)\s*dragons\b|\bd&d\b", re.IGNORECASE)

# Runtime shader presets interpreted by game-godot/scripts/hero_model.gd and scripts/build_item_icons.py.
# Metallic mask gating (metal > 0.5 / ORM.b) keeps wooden shafts & leather grips natural.
SHADER_PRESETS: dict[str, dict] = {
    "none": {"preset": "none"},
    "dax": {"preset": "dax", "metal_tint": [1.08, 1.04, 0.96], "emissive": [0.0, 0.0, 0.0], "strength": 0.0},
    "plus1": {"preset": "plus1", "metal_tint": [1.18, 1.12, 0.92], "emissive": [0.95, 0.85, 0.55], "strength": 0.22},
    "plus2": {"preset": "plus2", "metal_tint": [1.30, 1.15, 0.72], "emissive": [1.00, 0.82, 0.35], "strength": 0.42},
    "plus3": {"preset": "plus3", "metal_tint": [1.45, 1.25, 0.62], "emissive": [1.00, 0.90, 0.48], "strength": 0.68, "aura_light": "#f7d56c"},
    "mithral": {"preset": "mithral", "metal_tint": [1.15, 1.22, 1.32], "emissive": [0.75, 0.88, 1.0], "strength": 0.22},
    "adamantine": {"preset": "adamantine", "metal_tint": [0.72, 0.78, 0.86], "emissive": [0.38, 0.48, 0.65], "strength": 0.24},
    "fire": {"preset": "fire", "metal_tint": [1.35, 0.78, 0.45], "emissive": [1.0, 0.36, 0.08], "strength": 0.95, "pulse": 2.4, "aura_light": "#ff6a26"},
    "cold": {"preset": "cold", "metal_tint": [0.80, 1.15, 1.38], "emissive": [0.32, 0.82, 1.0], "strength": 0.82, "pulse": 1.6, "aura_light": "#5ed4ff"},
    "lightning": {"preset": "lightning", "metal_tint": [0.88, 1.08, 1.40], "emissive": [0.46, 0.76, 1.0], "strength": 0.88, "pulse": 4.2, "aura_light": "#70b7ff"},
    "radiant": {"preset": "radiant", "metal_tint": [1.45, 1.32, 0.82], "emissive": [1.0, 0.92, 0.55], "strength": 1.05, "pulse": 1.8, "aura_light": "#fff09c"},
    "force": {"preset": "force", "metal_tint": [1.05, 0.92, 1.35], "emissive": [0.72, 0.52, 1.0], "strength": 0.82, "pulse": 2.2, "aura_light": "#b58cff"},
    "thunder": {"preset": "thunder", "metal_tint": [0.95, 1.05, 1.25], "emissive": [0.55, 0.72, 1.0], "strength": 0.72, "pulse": 3.0, "aura_light": "#84aaff"},
    "necrotic": {"preset": "necrotic", "metal_tint": [0.82, 0.95, 0.78], "emissive": [0.45, 0.92, 0.38], "strength": 0.75, "pulse": 1.5, "aura_light": "#6ae062"},
    "acid": {"preset": "acid", "metal_tint": [0.86, 1.18, 0.65], "emissive": [0.48, 0.95, 0.28], "strength": 0.65, "pulse": 1.7},
    "water": {"preset": "water", "metal_tint": [0.78, 1.18, 1.25], "emissive": [0.24, 0.85, 0.92], "strength": 0.55, "pulse": 1.4},
    "stealth": {"preset": "stealth", "metal_tint": [0.78, 0.88, 0.80], "emissive": [0.22, 0.45, 0.28], "strength": 0.20},
    "arcane": {"preset": "arcane", "metal_tint": [1.10, 0.95, 1.32], "emissive": [0.68, 0.45, 1.0], "strength": 0.62, "pulse": 1.9, "aura_light": "#a978ff"},
}

# Non-metallic base mesh hints (wood/bone/cloth/shell) so magic shaders tint the whole piece
# without relying on hardcoded lists in Godot's hero_model.gd.
DEFAULT_NON_METALLIC_HELD: frozenset[str] = frozenset({
    "bow_long",
    "bow_short",
    "bow_recurve",
    "bow_woodland",
    "staff_quarter",
    "staff_birch_orb",
    "staff_antler",
    "staff_blossom",
    "staff_lily",
    "staff_skull",
    "staff_owl",
    "club",
    "shield_shell",
    "shield_kobold",
})
DEFAULT_NON_METALLIC_HEAD: frozenset[str] = frozenset({
    "beret_feathered_in_bard",
    "hood_raised",
})
# Base outfits whose built-in headpiece should stay visible (and optionally hide hair) when no separate head item is worn.
BASE_KEEP_HEAD_OUTFITS: frozenset[str] = frozenset({"naomi", "lake_king", "honorable_assassin", "hobgoblin_warlord"})
BASE_HIDE_HAIR_OUTFITS: frozenset[str] = frozenset({"honorable_assassin", "hobgoblin_warlord"})

CORE_WEAPON_MESH: dict[str, str] = {
    "club": "club",
    "dagger": "dagger_long",
    "handaxe": "axe_hand",
    "javelin": "javelin",
    "mace": "mace_flanged",
    "quarterstaff": "staff_quarter",
    "sickle": "sickle",
    "spear": "spear_winged",
    "light_crossbow": "crossbow_light",
    "shortbow": "bow_short",
    "flail": "flail",
    "greataxe": "axe_two_handed",
    "greatsword": "sword_great",
    "longsword": "sword_arming",
    "scimitar": "scimitar",
    "shortsword": "sword_short",
    "longbow": "bow_long",
}

CORE_WEAPON_MASTERY: dict[str, str] = {
    "club": "Slow", "dagger": "Nick", "handaxe": "Vex", "javelin": "Slow",
    "mace": "Sap", "quarterstaff": "Topple", "sickle": "Nick", "spear": "Sap",
    "light_crossbow": "Slow", "shortbow": "Vex", "flail": "Sap", "greataxe": "Cleave",
    "greatsword": "Graze", "longsword": "Sap", "scimitar": "Nick", "shortsword": "Vex",
    "longbow": "Slow",
}

CORE_WEAPON_WEIGHT: dict[str, float] = {
    "club": 2, "dagger": 1, "handaxe": 2, "javelin": 2, "mace": 4,
    "quarterstaff": 4, "sickle": 2, "spear": 3, "light_crossbow": 5,
    "shortbow": 2, "flail": 2, "greataxe": 7, "greatsword": 6,
    "longsword": 3, "scimitar": 3, "shortsword": 2, "longbow": 2,
}

CORE_ARMOR_MESH: dict[str, str] = {
    "leather": "as_elf_rogue",
    "studded_leather": "studded",
    "chain_shirt": "tunic_mail",
    "chain_mail": "mail_gambeson",
}

CORE_ARMOR_WEIGHT: dict[str, float] = {
    "leather": 10, "studded_leather": 13, "chain_shirt": 20, "chain_mail": 55,
}

# Newly wired baseline SRD 5.2.1 weapons (p. 91) backed by existing workshop-3d held/*.glb meshes
NEW_BASELINE_WEAPONS: list[dict] = [
    {"id": "greatclub", "name": "Greatclub", "attack_kind": "melee", "damage_dice": 1, "damage_die": 8, "damage_type": "bludgeoning", "range_feet": 5, "two_handed": True, "mastery": "Push", "weight_lb": 10.0, "cost_gp": 1, "mesh": "club", "model_status": "standin"},
    {"id": "battleaxe", "name": "Battleaxe", "attack_kind": "melee", "damage_dice": 1, "damage_die": 8, "damage_type": "slashing", "range_feet": 5, "versatile": True, "mastery": "Topple", "weight_lb": 4.0, "cost_gp": 10, "mesh": "axe_broad", "model_status": "dedicated"},
    {"id": "glaive", "name": "Glaive", "attack_kind": "melee", "damage_dice": 1, "damage_die": 10, "damage_type": "slashing", "range_feet": 10, "two_handed": True, "reach": True, "mastery": "Graze", "weight_lb": 6.0, "cost_gp": 20, "mesh": "glaive", "model_status": "dedicated"},
    {"id": "halberd", "name": "Halberd", "attack_kind": "melee", "damage_dice": 1, "damage_die": 10, "damage_type": "slashing", "range_feet": 10, "two_handed": True, "reach": True, "mastery": "Cleave", "weight_lb": 6.0, "cost_gp": 20, "mesh": "halberd", "model_status": "dedicated"},
    {"id": "maul", "name": "Maul", "attack_kind": "melee", "damage_dice": 2, "damage_die": 6, "damage_type": "bludgeoning", "range_feet": 5, "two_handed": True, "mastery": "Topple", "weight_lb": 10.0, "cost_gp": 10, "mesh": "maul", "model_status": "dedicated"},
    {"id": "morningstar", "name": "Morningstar", "attack_kind": "melee", "damage_dice": 1, "damage_die": 8, "damage_type": "piercing", "range_feet": 5, "mastery": "Sap", "weight_lb": 4.0, "cost_gp": 15, "mesh": "morningstar", "model_status": "dedicated"},
    {"id": "rapier", "name": "Rapier", "attack_kind": "melee", "damage_dice": 1, "damage_die": 8, "damage_type": "piercing", "range_feet": 5, "finesse": True, "mastery": "Vex", "weight_lb": 2.0, "cost_gp": 25, "mesh": "rapier", "model_status": "dedicated"},
    {"id": "trident", "name": "Trident", "attack_kind": "melee", "damage_dice": 1, "damage_die": 8, "damage_type": "piercing", "range_feet": 5, "versatile": True, "mastery": "Topple", "weight_lb": 4.0, "cost_gp": 5, "mesh": "trident", "model_status": "dedicated"},
    {"id": "warhammer", "name": "Warhammer", "attack_kind": "melee", "damage_dice": 1, "damage_die": 8, "damage_type": "bludgeoning", "range_feet": 5, "versatile": True, "mastery": "Push", "weight_lb": 5.0, "cost_gp": 15, "mesh": "hammer_war", "model_status": "dedicated"},
    {"id": "war_pick", "name": "War Pick", "attack_kind": "melee", "damage_dice": 1, "damage_die": 8, "damage_type": "piercing", "range_feet": 5, "versatile": True, "mastery": "Sap", "weight_lb": 2.0, "cost_gp": 5, "mesh": "pick_war", "model_status": "dedicated"},
]

# Newly wired baseline SRD 5.2.1 armors (p. 92) backed by existing workshop-3d gear.json outfit sets
NEW_BASELINE_ARMORS: list[dict] = [
    {"id": "padded", "name": "Padded Armor", "armor_category": "light", "base_ac": 11, "add_dex": True, "dex_max": None, "strength_min": None, "stealth_disadvantage": True, "weight_lb": 8.0, "cost_gp": 5, "outfit": "gambeson", "model_status": "dedicated"},
    {"id": "hide", "name": "Hide Armor", "armor_category": "medium", "base_ac": 12, "add_dex": True, "dex_max": 2, "strength_min": None, "stealth_disadvantage": False, "weight_lb": 12.0, "cost_gp": 10, "outfit": "hide", "model_status": "dedicated"},
    {"id": "scale_mail", "name": "Scale Mail", "armor_category": "medium", "base_ac": 14, "add_dex": True, "dex_max": 2, "strength_min": None, "stealth_disadvantage": True, "weight_lb": 45.0, "cost_gp": 50, "outfit": "scale", "model_status": "dedicated"},
    {"id": "breastplate", "name": "Breastplate", "armor_category": "medium", "base_ac": 14, "add_dex": True, "dex_max": 2, "strength_min": None, "stealth_disadvantage": False, "weight_lb": 20.0, "cost_gp": 400, "outfit": "as_fighter", "model_status": "standin"},
    {"id": "half_plate", "name": "Half Plate Armor", "armor_category": "medium", "base_ac": 15, "add_dex": True, "dex_max": 2, "strength_min": None, "stealth_disadvantage": True, "weight_lb": 40.0, "cost_gp": 750, "outfit": "half_plate", "model_status": "dedicated"},
    {"id": "ring_mail", "name": "Ring Mail", "armor_category": "heavy", "base_ac": 14, "add_dex": False, "dex_max": None, "strength_min": None, "stealth_disadvantage": True, "weight_lb": 40.0, "cost_gp": 30, "outfit": "mail", "model_status": "standin"},
    {"id": "splint", "name": "Splint Armor", "armor_category": "heavy", "base_ac": 17, "add_dex": False, "dex_max": None, "strength_min": 15, "stealth_disadvantage": True, "weight_lb": 60.0, "cost_gp": 200, "outfit": "splint", "model_status": "dedicated"},
    {"id": "plate", "name": "Plate Armor", "armor_category": "heavy", "base_ac": 18, "add_dex": False, "dex_max": None, "strength_min": 15, "stealth_disadvantage": True, "weight_lb": 65.0, "cost_gp": 1500, "outfit": "harness", "model_status": "dedicated"},
]

NEW_BASELINE_SHIELDS: list[dict] = [
    {"id": "shield_buckler", "name": "Buckler Shield", "weight_lb": 6.0, "cost_gp": 10, "mesh": "shield_buckler", "model_status": "dedicated"},
    {"id": "shield_heater", "name": "Heater Shield", "weight_lb": 6.0, "cost_gp": 12, "mesh": "shield_heater", "model_status": "dedicated"},
    {"id": "shield_kite", "name": "Kite Shield", "weight_lb": 6.0, "cost_gp": 15, "mesh": "shield_kite_chevron", "model_status": "dedicated"},
]

# Regional extras tagged directly onto baseline/magic registry items so merchants.py resolves stock purely by tags.
# Every Blackmarsh region gets a rich 12-16 item thematic rotating curio pool spanning Tiers 1-4.
REGION_EXTRA_MERCHANT_TAGS: dict[str, list[str]] = {
    "gloves_of_thievery": ["region:castle_intrigue"],
    "cloak_of_elvenkind": ["region:castle_intrigue", "region:northeast_wilds"],
    "dagger_plus1": ["region:castle_intrigue"],
    "dagger_plus2": ["region:castle_intrigue"],
    "rapier_plus1": ["region:castle_intrigue", "region:smoking_bay"],
    "vicious_rapier": ["region:castle_intrigue"],
    "hat_of_disguise": ["region:castle_intrigue"],
    "helm_of_telepathy": ["region:castle_intrigue"],
    "ring_of_evasion": ["region:castle_intrigue"],
    "cloak_of_displacement": ["region:castle_intrigue"],
    "cloak_of_invisibility": ["region:castle_intrigue"],
    "studded_leather_plus1": ["region:castle_intrigue", "region:northeast_wilds"],
    "potion_of_invisibility": ["region:castle_intrigue"],
    "potion_of_resistance_fire": ["region:dragon_mountain", "region:greywoods_shire"],
    "potion_greater_healing": ["region:dragon_mountain", "region:southern_frontier", "region:raven", "region:smoking_bay", "region:greywoods_shire"],
    "dragon_slayer_longsword": ["region:dragon_mountain"],
    "ring_of_resistance_fire": ["region:dragon_mountain"],
    "circlet_of_blasting": ["region:dragon_mountain"],
    "wand_of_fireballs": ["region:dragon_mountain", "region:greywoods_shire"],
    "flame_tongue_greatsword": ["region:dragon_mountain"],
    "frost_brand_longsword": ["region:dragon_mountain"],
    "belt_of_fire_giant_strength": ["region:dragon_mountain"],
    "potion_of_fire_giant_strength": ["region:dragon_mountain"],
    "winged_boots": ["region:dragon_mountain"],
    "mithral_plate": ["region:dragon_mountain"],
    "plate_plus1": ["region:dragon_mountain"],
    "staff_of_power": ["region:dragon_mountain"],
    "potion_of_resistance_acid": ["region:western_wilds"],
    "boots_of_striding_and_springing": ["region:western_wilds", "region:ostrobard"],
    "giant_slayer_greataxe": ["region:western_wilds"],
    "ring_of_resistance_acid": ["region:western_wilds"],
    "warhammer_plus1": ["region:western_wilds"],
    "warhammer_plus2": ["region:western_wilds"],
    "shield_plus1": ["region:western_wilds"],
    "javelin_of_lightning": ["region:western_wilds"],
    "periapt_of_proof_against_poison": ["region:western_wilds"],
    "adamantine_half_plate": ["region:western_wilds"],
    "vicious_greataxe": ["region:western_wilds"],
    "staff_of_striking": ["region:western_wilds"],
    "longbow_plus1": ["region:southern_frontier", "region:ostrobard", "region:northeast_wilds"],
    "longbow_plus2": ["region:southern_frontier", "region:ostrobard"],
    "sentinel_shield": ["region:southern_frontier"],
    "shield_plus2": ["region:southern_frontier"],
    "boots_of_speed": ["region:southern_frontier", "region:ostrobard"],
    "potion_of_heroism": ["region:southern_frontier"],
    "weapon_of_warning_longsword": ["region:southern_frontier"],
    "breastplate_plus1": ["region:southern_frontier"],
    "energy_bow": ["region:southern_frontier"],
    "elixir_of_health": ["region:southern_frontier", "region:greywoods_shire"],
    "spear_plus1": ["region:ostrobard"],
    "cloak_of_protection": ["region:ostrobard"],
    "shield_of_the_cavalier": ["region:ostrobard"],
    "shortbow_plus1": ["region:northeast_wilds", "region:ostrobard"],
    "shortbow_plus2": ["region:ostrobard"],
    "scimitar_plus1": ["region:ostrobard", "region:smoking_bay"],
    "chain_shirt_plus1": ["region:ostrobard"],
    "potion_of_speed": ["region:ostrobard"],
    "battleaxe_plus1": ["region:raven"],
    "greataxe_plus1": ["region:raven"],
    "greataxe_plus2": ["region:raven"],
    "chain_mail_plus1": ["region:raven"],
    "adamantine_plate": ["region:raven"],
    "gauntlets_of_ogre_power": ["region:raven"],
    "belt_of_hill_giant_strength": ["region:raven", "region:southern_frontier"],
    "belt_of_frost_giant_strength": ["region:raven"],
    "frost_brand_greatsword": ["region:raven"],
    "potion_of_hill_giant_strength": ["region:raven"],
    "potion_of_frost_giant_strength": ["region:raven"],
    "thunderous_greatclub": ["region:raven"],
    "boots_of_elvenkind": ["region:northeast_wilds"],
    "ring_of_free_action": ["region:northeast_wilds", "region:smoking_bay"],
    "wand_of_web": ["region:northeast_wilds"],
    "staff_of_healing": ["region:northeast_wilds"],
    "quarterstaff_of_the_acrobat": ["region:northeast_wilds"],
    "sun_blade": ["region:northeast_wilds"],
    "potion_of_flying": ["region:northeast_wilds"],
    "pearl_of_power": ["region:northeast_wilds"],
    "antitoxin": ["region:greywoods_shire"],
    "flame_tongue_longsword": ["region:greywoods_shire"],
    "potion_superior_healing": ["region:greywoods_shire"],
    "potion_of_resistance_poison": ["region:greywoods_shire"],
    "periapt_of_wound_closure": ["region:greywoods_shire"],
    "mace_plus1": ["region:greywoods_shire"],
    "ring_of_protection": ["region:greywoods_shire"],
    "potion_of_vitality": ["region:greywoods_shire"],
    "potion_of_water_breathing": ["region:smoking_bay", "region:western_wilds"],
    "cloak_of_the_manta_ray": ["region:smoking_bay"],
    "trident_plus1": ["region:smoking_bay"],
    "potion_of_resistance_lightning": ["region:smoking_bay"],
    "potion_of_resistance_cold": ["region:smoking_bay"],
    "ring_of_resistance_cold": ["region:smoking_bay"],
    "wand_of_lightning_bolts": ["region:smoking_bay"],
    "spellguard_shield": ["region:smoking_bay"],
    "half_plate_plus1": ["region:smoking_bay"],
}

# Build reverse lookup for existing 32 gear_pool regional items
_REGIONAL_POOL_TAGS: dict[str, list[str]] = {}
for _arc, _ids in REGIONAL_MERCHANT_STOCK.items():
    for _iid in _ids:
        _REGIONAL_POOL_TAGS.setdefault(_iid, []).append(f"region:{_arc}")

_REGION_THEME_DEFAULTS: dict[str, list[str]] = {
    "castle_intrigue": ["undercastle", "stealth"],
    "dragon_mountain": ["fire", "arcane"],
    "western_wilds": ["wilds", "aquatic"],
    "southern_frontier": ["frontier", "aquatic"],
    "ostrobard": ["steppe", "frontier"],
    "raven": ["nordic", "frontier"],
    "northeast_wilds": ["fey", "wilds"],
    "greywoods_shire": ["fire", "cult"],
    "smoking_bay": ["aquatic"],
}


def _dedup_list(values: list[str] | tuple[str, ...] | None) -> list[str]:
    out: list[str] = []
    for v in values or ():
        if v not in out:
            out.append(v)
    return out


def _default_non_metallic(mesh_kind: str, mesh_id: str | None) -> bool:
    if mesh_kind == "cloak":
        return True
    if mesh_kind == "head" and mesh_id in DEFAULT_NON_METALLIC_HEAD:
        return True
    if mesh_kind == "held" and mesh_id in DEFAULT_NON_METALLIC_HELD:
        return True
    return False


def _infer_srd_base_armor(armor: dict | None, aid: str | None = None) -> str | None:
    if not armor:
        return None
    cat = armor.get("armor_category", "none")
    if cat == "none":
        return "none"
    if aid and aid in {"padded", "leather", "studded_leather", "hide", "chain_shirt", "scale_mail", "breastplate", "half_plate", "ring_mail", "chain_mail", "splint", "plate"}:
        return aid
    ac = int(armor.get("base_ac", 10))
    stealth = bool(armor.get("stealth_disadvantage", False))
    if cat == "light":
        if ac == 12:
            return "studded_leather"
        return "padded" if stealth else "leather"
    if cat == "medium":
        if ac == 12:
            return "hide"
        if ac == 13:
            return "chain_shirt"
        if ac == 14:
            return "scale_mail" if stealth else "breastplate"
        return "half_plate"
    if cat == "heavy":
        if ac == 14:
            return "ring_mail"
        if ac == 16:
            return "chain_mail"
        if ac == 17:
            return "splint"
        return "plate"
    return None


def _entry(
    *,
    id: str,
    name: str,
    category: str,
    slot: str | None,
    rarity: str = "mundane",
    base_gp: int = 0,
    weight_lb: float = 1.0,
    srd_ref: str = "",
    magic: bool = False,
    consumable: bool = False,
    stackable: bool = True,
    requires_attunement: bool = False,
    attunement_classes: list[str] | None = None,
    attunement_spellcaster: bool = False,
    max_charges: int | None = None,
    recharge_dice: str | None = None,
    burnout_on_one: bool = False,
    weapon: dict | None = None,
    armor: dict | None = None,
    shield_ac_bonus: int = 0,
    modifiers: dict | None = None,
    granted_abilities: list[str] | None = None,
    exploration_effect: dict | None = None,
    description: str = "",
    mesh_kind: str = "none",
    mesh_id: str | None = None,
    keep_head: bool | None = None,
    hide_hair: bool | None = None,
    non_metallic: bool | None = None,
    shader_fx: str = "none",
    model_status: str = "icon_only",
    icon_source: str = "painted_2d",
    icon_key: str | None = None,
    tier: int = 1,
    shop_tier: int | None = None,
    pools: list[str] | None = None,
    merchant_tags: list[str] | None = None,
    theme_tags: list[str] | None = None,
    srd_base_weapon: str | None = None,
    srd_base_armor: str | None = None,
) -> dict:
    resolved_keep_head = (
        bool(keep_head)
        if keep_head is not None
        else (mesh_kind == "outfit" and mesh_id in BASE_KEEP_HEAD_OUTFITS)
    )
    resolved_hide_hair = (
        bool(hide_hair)
        if hide_hair is not None
        else (mesh_kind == "outfit" and mesh_id in BASE_HIDE_HAIR_OUTFITS)
    )
    resolved_non_metallic = (
        bool(non_metallic)
        if non_metallic is not None
        else _default_non_metallic(mesh_kind, mesh_id)
    )
    mtags = _dedup_list(list(merchant_tags or []) + list(REGION_EXTRA_MERCHANT_TAGS.get(id, [])))
    # Propagate regional theme affinity onto regionally tagged magic items for Loot Director matching.
    inferred_region_themes = (
        [
            t
            for rt in REGION_EXTRA_MERCHANT_TAGS.get(id, ())
            for t in _REGION_THEME_DEFAULTS.get(rt.removeprefix("region:"), ())
        ]
        if magic
        else []
    )
    ttags = _dedup_list(list(theme_tags or []) + inferred_region_themes)
    base_w = srd_base_weapon if srd_base_weapon is not None else (weapon.get("base_weapon") if isinstance(weapon, dict) else None)
    base_a = srd_base_armor if srd_base_armor is not None else _infer_srd_base_armor(armor, id)
    return {
        "id": id,
        "name": name,
        "category": category,
        "slot": slot,
        "rarity": rarity,
        "base_gp": int(base_gp),
        "weight_lb": float(weight_lb),
        "srd_ref": srd_ref,
        "magic": bool(magic),
        "consumable": bool(consumable),
        "stackable": bool(stackable),
        "requires_attunement": bool(requires_attunement),
        "attunement_classes": list(attunement_classes or []),
        "attunement_spellcaster": bool(attunement_spellcaster),
        "max_charges": max_charges,
        "recharge_dice": recharge_dice,
        "burnout_on_one": bool(burnout_on_one),
        "weapon": weapon,
        "armor": armor,
        "shield_ac_bonus": int(shield_ac_bonus),
        "modifiers": dict(modifiers or {}),
        "granted_abilities": list(granted_abilities or []),
        "exploration_effect": exploration_effect,
        "description": description,
        "mesh_ref": {
            "kind": mesh_kind,
            "id": mesh_id,
            "keep_head": resolved_keep_head,
            "hide_hair": resolved_hide_hair,
            "non_metallic": resolved_non_metallic,
        },
        "shader_fx": SHADER_PRESETS[shader_fx],
        "model_status": model_status,
        "icon_source": icon_source,
        "icon_key": icon_key or id.replace(".", "_"),
        "tier": int(tier),
        "shop_tier": int(shop_tier) if shop_tier is not None else None,
        "pools": _dedup_list(pools),
        "merchant_tags": mtags,
        "theme_tags": ttags,
        "srd_base_weapon": base_w,
        "srd_base_armor": base_a,
    }


# ---------------------------------------------------------------------------
# Declarative Wave Loader & Strict Schema Validator (content/items/waves/*.json)
# ---------------------------------------------------------------------------

_WAVE_TOP_KEYS = frozenset({"wave_id", "description", "srd_pin", "overrides", "items"})
_WAVE_OVERRIDE_KEYS = frozenset({
    "name",
    "base_gp",
    "weight_lb",
    "srd_ref",
    "description",
    "mesh_ref",
    "shader_fx",
    "model_status",
    "icon_source",
    "icon_key",
    "tier",
    "shop_tier",
    "pools",
    "merchant_tags",
    "theme_tags",
    "weapon",
    "armor",
    "modifiers",
    "srd_base_weapon",
    "srd_base_armor",
})


def _check_text_trademarks(text: str, ctx: str) -> None:
    if FORBIDDEN_TRADEMARK_RE.search(text or ""):
        raise ValueError(f"{ctx}: forbidden trademark string detected")


def _validate_tags(pools: list[str], merchant_tags: list[str], theme_tags: list[str], ctx: str) -> None:
    bad_p = [p for p in pools if p not in VALID_POOLS]
    if bad_p:
        raise ValueError(f"{ctx}: invalid pools {bad_p}; allowed={sorted(VALID_POOLS)}")
    bad_m = [t for t in merchant_tags if t not in VALID_MERCHANT_TAGS]
    if bad_m:
        raise ValueError(f"{ctx}: invalid merchant_tags {bad_m}")
    bad_t = [t for t in theme_tags if t not in VALID_THEME_TAGS]
    if bad_t:
        raise ValueError(f"{ctx}: invalid theme_tags {bad_t}; allowed={sorted(VALID_THEME_TAGS)}")


def _resolve_shader_fx(raw: Any, ctx: str) -> dict[str, Any]:
    if raw is None:
        return dict(SHADER_PRESETS["none"])
    if isinstance(raw, str):
        if raw not in SHADER_PRESETS:
            raise ValueError(f"{ctx}: unknown shader_fx preset '{raw}'")
        return dict(SHADER_PRESETS[raw])
    if isinstance(raw, dict):
        preset = str(raw.get("preset", "none"))
        if preset not in SHADER_PRESETS:
            raise ValueError(f"{ctx}: unknown shader_fx preset '{preset}'")
        return {**SHADER_PRESETS[preset], **raw}
    raise ValueError(f"{ctx}: shader_fx must be a preset name or dict")


def _normalize_mesh_ref(raw: Any, ctx: str) -> dict[str, Any]:
    if raw is None:
        return {"kind": "none", "id": None, "keep_head": False, "hide_hair": False, "non_metallic": False}
    if not isinstance(raw, dict):
        raise ValueError(f"{ctx}: mesh_ref must be an object")
    kind = str(raw.get("kind", "none"))
    if kind not in VALID_MESH_KINDS:
        raise ValueError(f"{ctx}: invalid mesh_ref.kind '{kind}'")
    mid = raw.get("id")
    if kind != "none" and not (isinstance(mid, str) and mid.strip()):
        raise ValueError(f"{ctx}: mesh_ref.id is required when mesh_ref.kind='{kind}'")
    non_metallic = (
        bool(raw["non_metallic"])
        if "non_metallic" in raw
        else _default_non_metallic(kind, mid)
    )
    out = {
        "kind": kind,
        "id": str(mid) if mid is not None else None,
        "keep_head": bool(raw.get("keep_head", False)),
        "hide_hair": bool(raw.get("hide_hair", False)),
        "non_metallic": non_metallic,
    }
    if raw.get("base_hose"):
        out["base_hose"] = True
    return out


def validate_and_expand_wave(
    payload: dict[str, Any],
    *,
    weapon_lookup: dict[str, dict[str, Any]],
    armor_lookup: dict[str, dict[str, Any]],
    existing_by_id: dict[str, dict[str, Any]],
    source_name: str = "<wave>",
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Validate a declarative wave JSON payload and return (override_patches, expanded_items)."""
    if not isinstance(payload, dict):
        raise ValueError(f"{source_name}: wave root must be a JSON object")
    extra_top = set(payload) - _WAVE_TOP_KEYS
    if extra_top:
        raise ValueError(f"{source_name}: unknown top-level keys {sorted(extra_top)}")
    wave_id = payload.get("wave_id")
    if not isinstance(wave_id, str) or not wave_id.strip():
        raise ValueError(f"{source_name}: missing non-empty 'wave_id'")
    srd_pin = payload.get("srd_pin", "")
    if srd_pin != "rules/SRD_CC_v5.2.1.pdf":
        raise ValueError(f"{source_name}: srd_pin must be 'rules/SRD_CC_v5.2.1.pdf', got {srd_pin!r}")

    overrides_out: dict[str, dict[str, Any]] = {}
    raw_overrides = payload.get("overrides") or {}
    if not isinstance(raw_overrides, dict):
        raise ValueError(f"{source_name}: 'overrides' must be a dict")
    for target_id, patch in raw_overrides.items():
        ctx = f"{source_name}:overrides.{target_id}"
        if target_id not in existing_by_id:
            raise ValueError(f"{ctx}: unknown target item id '{target_id}'")
        if not isinstance(patch, dict):
            raise ValueError(f"{ctx}: patch must be an object")
        bad_keys = set(patch) - _WAVE_OVERRIDE_KEYS
        if bad_keys:
            raise ValueError(f"{ctx}: unsupported override keys {sorted(bad_keys)}")
        clean_patch = dict(patch)
        if "name" in clean_patch:
            _check_text_trademarks(str(clean_patch["name"]), ctx)
        if "description" in clean_patch:
            _check_text_trademarks(str(clean_patch["description"]), ctx)
        if "srd_ref" in clean_patch:
            _check_text_trademarks(str(clean_patch["srd_ref"]), ctx)
        if "mesh_ref" in clean_patch:
            merged_mr = {**existing_by_id[target_id]["mesh_ref"], **clean_patch["mesh_ref"]}
            clean_patch["mesh_ref"] = _normalize_mesh_ref(merged_mr, ctx)
        if "shader_fx" in clean_patch:
            clean_patch["shader_fx"] = _resolve_shader_fx(clean_patch["shader_fx"], ctx)
        if "model_status" in clean_patch and clean_patch["model_status"] not in VALID_MODEL_STATUS:
            raise ValueError(f"{ctx}: invalid model_status '{clean_patch['model_status']}'")
        if "icon_source" in clean_patch and clean_patch["icon_source"] not in VALID_ICON_SOURCES:
            raise ValueError(f"{ctx}: invalid icon_source '{clean_patch['icon_source']}'")
        _validate_tags(
            list(clean_patch.get("pools", ())),
            list(clean_patch.get("merchant_tags", ())),
            list(clean_patch.get("theme_tags", ())),
            ctx,
        )
        overrides_out[target_id] = clean_patch

    raw_items = payload.get("items") or []
    if not isinstance(raw_items, list):
        raise ValueError(f"{source_name}: 'items' must be a list")
    seen_wave_ids: set[str] = set()
    expanded: list[dict[str, Any]] = []

    for idx, raw in enumerate(raw_items):
        if not isinstance(raw, dict):
            raise ValueError(f"{source_name}:items[{idx}] must be an object")
        iid = raw.get("id")
        if not isinstance(iid, str) or not iid.strip():
            raise ValueError(f"{source_name}:items[{idx}] missing non-empty 'id'")
        ctx = f"{source_name}:items[{iid}]"
        if iid in existing_by_id or iid in seen_wave_ids:
            raise ValueError(f"{ctx}: duplicate item id '{iid}'")
        seen_wave_ids.add(iid)

        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{ctx}: missing non-empty 'name'")
        category = str(raw.get("category", ""))
        if category not in VALID_CATEGORIES:
            raise ValueError(f"{ctx}: invalid category '{category}'")
        rarity = str(raw.get("rarity", "mundane"))
        if rarity not in RARITY_BASE_GP:
            raise ValueError(f"{ctx}: invalid rarity '{rarity}'")
        srd_ref = str(raw.get("srd_ref", ""))
        if "SRD_CC_v5.2.1.pdf" not in srd_ref and "SRD 5.2.1" not in srd_ref:
            raise ValueError(f"{ctx}: srd_ref must cite rules/SRD_CC_v5.2.1.pdf")
        description = str(raw.get("description", ""))
        _check_text_trademarks(name, ctx)
        _check_text_trademarks(description, ctx)
        _check_text_trademarks(srd_ref, ctx)

        srd_base_weapon = raw.get("srd_base_weapon")
        srd_base_armor = raw.get("srd_base_armor")
        slot = raw.get("slot")
        weight_lb = raw.get("weight_lb")
        base_gp = raw.get("base_gp")
        weapon = raw.get("weapon")
        armor = raw.get("armor")
        shield_ac_bonus = int(raw.get("shield_ac_bonus", 2 if category == "shield" else 0))

        # Inherit canonical SRD 5.2.1 weapon stats from srd_base_weapon
        if srd_base_weapon is not None:
            if srd_base_weapon not in weapon_lookup:
                raise ValueError(f"{ctx}: unknown srd_base_weapon '{srd_base_weapon}'")
            base_w = weapon_lookup[srd_base_weapon]
            wspec = {
                k: v for k, v in base_w.items() if k not in ("cost_gp", "weight_lb", "mesh", "name")
            }
            if isinstance(weapon, dict):
                wspec.update(weapon)
            wspec["base_weapon"] = srd_base_weapon
            weapon = wspec
            if slot is None and "slot" not in raw:
                slot = "main_hand"
            if weight_lb is None:
                weight_lb = base_w["weight_lb"]
            if base_gp is None:
                base_gp = base_w["cost_gp"]
            if not description:
                description = f"{wspec['damage_dice']}d{wspec['damage_die']} {wspec['damage_type']} weapon ({wspec['mastery']} mastery)."

        # Inherit canonical SRD 5.2.1 armor stats from srd_base_armor
        if srd_base_armor is not None:
            if srd_base_armor == "none":
                aspec = {
                    "armor_category": "none",
                    "base_ac": 10,
                    "add_dex": True,
                    "dex_max": None,
                    "strength_min": None,
                    "stealth_disadvantage": False,
                    "ac_bonus": 0,
                }
                if weight_lb is None:
                    weight_lb = 4.0
                if base_gp is None:
                    base_gp = 10
            elif srd_base_armor in armor_lookup:
                base_a = armor_lookup[srd_base_armor]
                aspec = {
                    k: v for k, v in base_a.items() if k not in ("cost_gp", "weight_lb", "outfit", "name")
                }
                if weight_lb is None:
                    weight_lb = base_a["weight_lb"]
                if base_gp is None:
                    base_gp = base_a["cost_gp"]
            else:
                raise ValueError(f"{ctx}: unknown srd_base_armor '{srd_base_armor}'")
            if isinstance(armor, dict):
                aspec.update(armor)
            armor = aspec
            if slot is None and "slot" not in raw:
                slot = "armor"
            if not description:
                if aspec["armor_category"] == "none":
                    description = "Unarmored attire (keeps Unarmored Defense)."
                else:
                    ac_s = f"AC {aspec['base_ac']}" + (" + DEX" if aspec["add_dex"] else "") + (f", max {aspec['dex_max']}" if aspec["dex_max"] is not None else "")
                    description = f"{aspec['armor_category'].title()} armor ({ac_s})."

        if category == "shield":
            if slot is None and "slot" not in raw:
                slot = "off_hand"
            if weight_lb is None:
                weight_lb = 6.0
            if base_gp is None:
                base_gp = 10
            if not description:
                description = f"Shield (+{shield_ac_bonus} AC; Utilize Action to don/doff)."

        if slot not in VALID_SLOTS:
            raise ValueError(f"{ctx}: invalid slot '{slot}'")
        if weight_lb is None or float(weight_lb) < 0:
            raise ValueError(f"{ctx}: weight_lb must be >= 0")
        if base_gp is None or int(base_gp) < 0:
            raise ValueError(f"{ctx}: base_gp must be >= 0")

        mesh_ref = _normalize_mesh_ref(raw.get("mesh_ref"), ctx)
        shader_fx = _resolve_shader_fx(raw.get("shader_fx", "none"), ctx)
        model_status = str(raw.get("model_status", "icon_only" if mesh_ref["kind"] == "none" else "dedicated"))
        if model_status not in VALID_MODEL_STATUS:
            raise ValueError(f"{ctx}: invalid model_status '{model_status}'")
        if model_status != "icon_only" and mesh_ref["kind"] == "none":
            raise ValueError(f"{ctx}: model_status='{model_status}' requires a 3D mesh_ref")
        icon_source = str(
            raw.get(
                "icon_source",
                "painted_2d"
                if mesh_ref["kind"] == "none"
                else ("tinted_3d" if shader_fx.get("preset", "none") not in ("none", "dax") else "rendered_3d"),
            )
        )
        if icon_source not in VALID_ICON_SOURCES:
            raise ValueError(f"{ctx}: invalid icon_source '{icon_source}'")

        pools = _dedup_list(list(raw.get("pools") or ()))
        merchant_tags = _dedup_list(list(raw.get("merchant_tags") or ()))
        theme_tags = _dedup_list(list(raw.get("theme_tags") or ()))
        if not pools:
            raise ValueError(f"{ctx}: 'pools' must contain at least one pool tag")
        _validate_tags(pools, merchant_tags, theme_tags, ctx)

        magic = bool(raw.get("magic", rarity != "mundane"))
        stackable = bool(raw.get("stackable", not magic))
        tier = int(raw.get("tier", 1 if int(base_gp) <= 200 and rarity in ("mundane", "common") else 2))
        shop_tier = raw.get("shop_tier")

        expanded.append({
            "id": iid,
            "name": name,
            "category": category,
            "slot": slot,
            "rarity": rarity,
            "base_gp": int(base_gp),
            "weight_lb": float(weight_lb),
            "srd_ref": srd_ref,
            "magic": magic,
            "consumable": bool(raw.get("consumable", False)),
            "stackable": stackable,
            "requires_attunement": bool(raw.get("requires_attunement", False)),
            "attunement_classes": list(raw.get("attunement_classes") or ()),
            "attunement_spellcaster": bool(raw.get("attunement_spellcaster", False)),
            "max_charges": raw.get("max_charges"),
            "recharge_dice": raw.get("recharge_dice"),
            "burnout_on_one": bool(raw.get("burnout_on_one", False)),
            "weapon": weapon,
            "armor": armor,
            "shield_ac_bonus": shield_ac_bonus,
            "modifiers": dict(raw.get("modifiers") or {}),
            "granted_abilities": list(raw.get("granted_abilities") or ()),
            "exploration_effect": raw.get("exploration_effect"),
            "description": description,
            "mesh_ref": mesh_ref,
            "shader_fx": shader_fx,
            "model_status": model_status,
            "icon_source": icon_source,
            "icon_key": str(raw.get("icon_key") or iid.replace(".", "_")),
            "tier": tier,
            "shop_tier": int(shop_tier) if shop_tier is not None else None,
            "pools": pools,
            "merchant_tags": merchant_tags,
            "theme_tags": theme_tags,
            "srd_base_weapon": srd_base_weapon if srd_base_weapon is not None else (weapon.get("base_weapon") if isinstance(weapon, dict) else None),
            "srd_base_armor": srd_base_armor if srd_base_armor is not None else _infer_srd_base_armor(armor, iid),
        })

    return overrides_out, expanded


def build_registry(*, waves_dir: Path | None = WAVES_DIR) -> dict:
    items: list[dict] = []

    # ------------------------------------------------------------------ 1. Core SRD weapons
    weapon_lookup: dict[str, dict] = {}
    for wid, w in WEAPONS.items():
        cost_gp = max(1, WEAPON_COST_CP.get(wid, 100) // 100)
        wspec = {
            "base_weapon": wid,
            "attack_kind": w.attack_kind,
            "damage_dice": w.damage_dice,
            "damage_die": w.damage_die,
            "damage_type": w.damage_type,
            "range_feet": w.range_feet,
            "finesse": w.finesse,
            "light": w.light,
            "two_handed": w.two_handed,
            "versatile": w.versatile,
            "reach": False,
            "mastery": CORE_WEAPON_MASTERY.get(wid, ""),
            "projectile_asset": w.projectile_asset,
            "projectile_style": w.projectile_style,
            "attack_bonus": 0,
            "damage_bonus": 0,
        }
        weapon_lookup[wid] = {**wspec, "cost_gp": cost_gp, "weight_lb": CORE_WEAPON_WEIGHT[wid], "mesh": CORE_WEAPON_MESH[wid], "name": w.name}
        items.append(_entry(
            id=wid, name=w.name, category="weapon", slot="main_hand",
            rarity="mundane", base_gp=cost_gp, weight_lb=CORE_WEAPON_WEIGHT[wid],
            srd_ref="Equipment -> Weapons (p. 91, rules/SRD_CC_v5.2.1.pdf)",
            weapon=wspec,
            description=f"{w.damage_dice}d{w.damage_die} {w.damage_type} weapon.",
            mesh_kind="held", mesh_id=CORE_WEAPON_MESH[wid], model_status="dedicated",
            icon_source="rendered_3d", tier=1,
            pools=["merchant_core"], merchant_tags=["martial"], theme_tags=["martial"],
            srd_base_weapon=wid,
        ))

    # ------------------------------------------------------------------ 2. New baseline SRD weapons
    for row in NEW_BASELINE_WEAPONS:
        wspec = {
            "base_weapon": row["id"],
            "attack_kind": row["attack_kind"],
            "damage_dice": row["damage_dice"],
            "damage_die": row["damage_die"],
            "damage_type": row["damage_type"],
            "range_feet": row["range_feet"],
            "finesse": bool(row.get("finesse", False)),
            "light": bool(row.get("light", False)),
            "two_handed": bool(row.get("two_handed", False)),
            "versatile": bool(row.get("versatile", False)),
            "reach": bool(row.get("reach", False)),
            "mastery": row["mastery"],
            "projectile_asset": None,
            "projectile_style": None,
            "attack_bonus": 0,
            "damage_bonus": 0,
        }
        weapon_lookup[row["id"]] = {**wspec, "cost_gp": row["cost_gp"], "weight_lb": row["weight_lb"], "mesh": row["mesh"], "name": row["name"]}
        items.append(_entry(
            id=row["id"], name=row["name"], category="weapon", slot="main_hand",
            rarity="mundane", base_gp=row["cost_gp"], weight_lb=row["weight_lb"],
            srd_ref="Equipment -> Weapons (p. 91, rules/SRD_CC_v5.2.1.pdf)",
            weapon=wspec,
            description=f"{row['damage_dice']}d{row['damage_die']} {row['damage_type']} weapon ({row['mastery']} mastery).",
            mesh_kind="held", mesh_id=row["mesh"], model_status=row["model_status"],
            icon_source="rendered_3d", tier=1,
            pools=["merchant_core"], merchant_tags=["martial"], theme_tags=["martial"],
            srd_base_weapon=row["id"],
        ))

    # ------------------------------------------------------------------ 3. Core + new baseline SRD armors & shields
    armor_lookup: dict[str, dict] = {}
    for aid, a in ARMOR.items():
        cost_gp = ARMOR_COST_CP[aid] // 100
        aspec = {
            "armor_category": a.category, "base_ac": a.base_ac, "add_dex": a.add_dex,
            "dex_max": a.dex_max,
            "strength_min": 13 if aid == "chain_mail" else None,
            "stealth_disadvantage": aid == "chain_mail",
            "ac_bonus": 0,
        }
        armor_lookup[aid] = {**aspec, "cost_gp": cost_gp, "weight_lb": CORE_ARMOR_WEIGHT[aid], "outfit": CORE_ARMOR_MESH[aid], "name": a.name}
        items.append(_entry(
            id=aid, name=a.name, category="armor", slot="armor",
            rarity="mundane", base_gp=cost_gp, weight_lb=CORE_ARMOR_WEIGHT[aid],
            srd_ref="Equipment -> Armor (p. 92, rules/SRD_CC_v5.2.1.pdf)",
            armor=aspec,
            description=f"{a.category.title()} armor (AC {a.base_ac}" + (" + DEX" if a.add_dex else "") + (f", max {a.dex_max}" if a.dex_max else "") + ").",
            mesh_kind="outfit", mesh_id=CORE_ARMOR_MESH[aid], model_status="dedicated",
            icon_source="rendered_3d", tier=1,
            pools=["merchant_core"], merchant_tags=["martial"], theme_tags=["martial"],
            srd_base_armor=aid,
        ))

    for row in NEW_BASELINE_ARMORS:
        aspec = {
            "armor_category": row["armor_category"], "base_ac": row["base_ac"],
            "add_dex": row["add_dex"], "dex_max": row["dex_max"],
            "strength_min": row["strength_min"], "stealth_disadvantage": row["stealth_disadvantage"],
            "ac_bonus": 0,
        }
        armor_lookup[row["id"]] = {**aspec, "cost_gp": row["cost_gp"], "weight_lb": row["weight_lb"], "outfit": row["outfit"], "name": row["name"]}
        items.append(_entry(
            id=row["id"], name=row["name"], category="armor", slot="armor",
            rarity="mundane", base_gp=row["cost_gp"], weight_lb=row["weight_lb"],
            srd_ref="Equipment -> Armor (p. 92, rules/SRD_CC_v5.2.1.pdf)",
            armor=aspec,
            description=f"{row['armor_category'].title()} armor (AC {row['base_ac']}" + (" + DEX" if row["add_dex"] else "") + (f", max {row['dex_max']}" if row["dex_max"] else "") + ").",
            mesh_kind="outfit", mesh_id=row["outfit"], model_status=row["model_status"],
            icon_source="rendered_3d", tier=1 if row["cost_gp"] <= 200 else 2,
            pools=["merchant_core"], merchant_tags=["martial"], theme_tags=["martial"],
            srd_base_armor=row["id"],
        ))

    # Core + baseline shields
    items.append(_entry(
        id="shield", name="Shield", category="shield", slot="off_hand",
        rarity="mundane", base_gp=10, weight_lb=6.0,
        srd_ref="Equipment -> Armor (p. 92, rules/SRD_CC_v5.2.1.pdf)",
        shield_ac_bonus=2, description="Shield (+2 AC; Utilize Action to don/doff).",
        mesh_kind="held", mesh_id="shield_round", model_status="dedicated",
        icon_source="rendered_3d", tier=1,
        pools=["merchant_core"], merchant_tags=["martial"], theme_tags=["martial"],
    ))
    for srow in NEW_BASELINE_SHIELDS:
        items.append(_entry(
            id=srow["id"], name=srow["name"], category="shield", slot="off_hand",
            rarity="mundane", base_gp=srow["cost_gp"], weight_lb=srow["weight_lb"],
            srd_ref="Equipment -> Armor (p. 92, rules/SRD_CC_v5.2.1.pdf)",
            shield_ac_bonus=2, description="Shield (+2 AC; Utilize Action to don/doff).",
            mesh_kind="held", mesh_id=srow["mesh"], model_status=srow["model_status"],
            icon_source="rendered_3d", tier=1,
            pools=["merchant_core"], merchant_tags=["martial"], theme_tags=["martial"],
        ))

    # ------------------------------------------------------------------ 4. Existing 32 regional 3D gear_pool items
    for aid, a in EXTRA_ARMOR.items():
        rtags = _REGIONAL_POOL_TAGS.get(aid, [])
        ttags = [t for rt in rtags for t in _REGION_THEME_DEFAULTS.get(rt.removeprefix("region:"), [])]
        aspec = {
            "armor_category": a.category, "base_ac": a.base_ac, "add_dex": a.add_dex,
            "dex_max": a.dex_max, "strength_min": a.strength_min,
            "stealth_disadvantage": a.stealth_disadvantage, "ac_bonus": 0,
        }
        items.append(_entry(
            id=aid, name=a.name, category="armor", slot="armor",
            rarity="mundane", base_gp=a.cost_gp, weight_lb=a.weight_lb,
            srd_ref=f"{a.srd_basis} (rules/SRD_CC_v5.2.1.pdf)",
            armor=aspec,
            description=f"Regional {a.srd_basis}.",
            mesh_kind="outfit", mesh_id=a.outfit_3d, model_status="dedicated",
            icon_source="rendered_3d", tier=1 if a.cost_gp <= 100 else 2,
            pools=["merchant_core", "merchant_rotating", "diegetic_only"],
            merchant_tags=rtags, theme_tags=ttags or ["frontier"],
            srd_base_armor=_infer_srd_base_armor(aspec),
        ))
    for wid, w in EXTRA_WEAPONS.items():
        meta = WEAPON_META[wid]
        rtags = _REGIONAL_POOL_TAGS.get(wid, [])
        ttags = [t for rt in rtags for t in _REGION_THEME_DEFAULTS.get(rt.removeprefix("region:"), [])]
        mastery_label = weapon_lookup.get(meta.mastery_base, {}).get("mastery", meta.mastery_base)
        items.append(_entry(
            id=wid, name=w.name, category="weapon", slot="main_hand",
            rarity="mundane", base_gp=meta.cost_gp, weight_lb=meta.weight_lb,
            srd_ref=f"{meta.srd_basis} (rules/SRD_CC_v5.2.1.pdf)",
            weapon={
                "base_weapon": meta.mastery_base, "attack_kind": w.attack_kind,
                "damage_dice": w.damage_dice, "damage_die": w.damage_die,
                "damage_type": w.damage_type, "range_feet": w.range_feet,
                "finesse": w.finesse, "light": w.light, "two_handed": w.two_handed,
                "versatile": w.versatile, "reach": False, "mastery": mastery_label,
                "projectile_asset": w.projectile_asset, "projectile_style": w.projectile_style,
                "attack_bonus": 0, "damage_bonus": 0,
            },
            description=f"Regional {meta.srd_basis} ({w.damage_dice}d{w.damage_die} {w.damage_type}).",
            mesh_kind="held", mesh_id=wid, model_status="dedicated",
            icon_source="rendered_3d", tier=1,
            pools=["merchant_core", "merchant_rotating", "diegetic_only"],
            merchant_tags=rtags, theme_tags=ttags or ["frontier"],
            srd_base_weapon=meta.mastery_base,
        ))
    for sid, s in EXTRA_SHIELDS.items():
        rtags = _REGIONAL_POOL_TAGS.get(sid, [])
        ttags = [t for rt in rtags for t in _REGION_THEME_DEFAULTS.get(rt.removeprefix("region:"), [])]
        items.append(_entry(
            id=sid, name=s.name, category="shield", slot="off_hand",
            rarity="mundane", base_gp=s.cost_gp, weight_lb=s.weight_lb,
            srd_ref=f"{s.srd_basis} (rules/SRD_CC_v5.2.1.pdf)",
            shield_ac_bonus=2, description="Regional Shield (+2 AC).",
            mesh_kind="held", mesh_id=sid, model_status="dedicated",
            icon_source="rendered_3d", tier=1,
            pools=["merchant_core", "merchant_rotating", "diegetic_only"],
            merchant_tags=rtags, theme_tags=ttags or ["frontier"],
        ))

    # ------------------------------------------------------------------ 5. Mundane 3D Helmets, Cloaks & Adventuring Gear
    for hid, hname, piece_id, hide_hair, gp, hthemes in [
        ("helm_barbute", "Steel Barbute Helm", "helm_barbute_in_half_plate", True, 15, ["martial"]),
        ("helm_kettle", "Iron Kettle Hat", "helm_kettle_in_splint", True, 10, ["martial", "frontier"]),
        ("helm_nasal", "Nasal Helm", "helm_nasal_in_scale", True, 12, ["martial", "nordic"]),
        ("helm_sallet", "Visored Sallet Helm", "helm_sallet_in_harness", True, 25, ["martial"]),
        ("helm_great", "Crusader Great Helm", "helm_great_in_templar", True, 30, ["martial", "holy"]),
        ("beret_feathered", "Feathered Velvet Beret", "beret_feathered_in_bard", False, 8, ["undercastle"]),
        ("hood_traveler", "Green Traveler's Hood", "hood_raised", True, 5, ["frontier", "stealth"]),
    ]:
        items.append(_entry(
            id=hid, name=hname, category="apparel", slot="head",
            rarity="mundane", base_gp=gp, weight_lb=2.0 if "helm" in hid else 0.5,
            srd_ref="Equipment -> Adventuring Gear (p. 95, rules/SRD_CC_v5.2.1.pdf)",
            description="Ordinary headgear; visible in 3D without altering armor AC.",
            mesh_kind="head", mesh_id=piece_id, hide_hair=hide_hair,
            model_status="dedicated", icon_source="rendered_3d", tier=1,
            pools=["merchant_core"], merchant_tags=["martial", "outfitter"], theme_tags=hthemes,
        ))
    for cid, cname, piece_id, gp, cthemes in [
        ("cloak_traveler", "Forest Wool Cloak", "cloak_green_hood_down_in_woodland_druid", 4, ["frontier", "fey"]),
        ("cloak_marcher", "Brooched Half-Cloak", "cloak_marcher_half", 8, ["frontier", "steppe"]),
        ("cloak_crimson_war", "Crimson War-Cloak", "cloak_warlord_crimson_over_greaves_warlord_over_mail_riveted_over_cuirass_warlord", 12, ["martial"]),
    ]:
        items.append(_entry(
            id=cid, name=cname, category="apparel", slot="cloak",
            rarity="mundane", base_gp=gp, weight_lb=3.0,
            srd_ref="Equipment -> Adventuring Gear (p. 95, rules/SRD_CC_v5.2.1.pdf)",
            description="Ordinary traveling cloak; visible in 3D.",
            mesh_kind="cloak", mesh_id=piece_id, model_status="dedicated",
            icon_source="rendered_3d", tier=1,
            pools=["merchant_core"], merchant_tags=["martial", "outfitter"], theme_tags=cthemes,
        ))

    # Held lights & mundane adventuring consumables/tools
    for aid, name, cat, slot, gp, wt, desc, mkind, mid, mstat, isrc, mtags, ttags in [
        ("torch", "Torch", "gear", "off_hand", 1, 1.0, "Burns for 1 hour: 20 ft Bright / 20 ft Dim light.", "held", "torch", "dedicated", "rendered_3d", ["outfitter"], ["utility", "fire"]),
        ("hooded_lantern", "Hooded Lantern", "gear", "off_hand", 5, 2.0, "Burns Oil for 6 hours: 30 ft Bright / 30 ft Dim light; can hood to 5 ft Dim.", "held", "lantern_hooded", "dedicated", "rendered_3d", ["outfitter"], ["utility"]),
        ("lamp", "Oil Lamp", "gear", "off_hand", 1, 1.0, "Burns Oil for 6 hours: 15 ft Bright / 30 ft Dim light.", "held", "lamp_oil", "dedicated", "rendered_3d", ["outfitter"], ["utility"]),
        ("thieves_tools", "Thieves' Tools", "gear", None, 25, 1.0, "Used to pick locks and disarm traps (Dexterity).", "none", None, "icon_only", "painted_2d", ["outfitter"], ["stealth", "utility"]),
        ("healers_kit", "Healer's Kit", "gear", None, 5, 3.0, "10 uses; stabilize a creature at 0 HP without a Medicine check.", "none", None, "icon_only", "painted_2d", ["apothecary", "divine"], ["healing"]),
        ("iron_spikes", "Iron Spikes", "gear", None, 1, 0.5, "Wedge doors or anchor climbing lines.", "none", None, "icon_only", "painted_2d", ["outfitter"], ["utility"]),
        ("rope", "Hempen Rope (50 ft)", "gear", None, 1, 5.0, "50 feet of stout climbing and binding rope.", "none", None, "icon_only", "painted_2d", ["outfitter"], ["utility"]),
        ("crowbar", "Crowbar", "gear", None, 2, 5.0, "Grants Advantage on Strength checks where leverage applies.", "none", None, "icon_only", "painted_2d", ["outfitter"], ["utility"]),
        ("oil_flask", "Oil (Flask)", "consumable", None, 1, 1.0, "Splash a target or coat a tile; +5 Fire damage when ignited.", "none", None, "icon_only", "painted_2d", ["martial", "outfitter"], ["fire", "utility"]),
        ("alchemists_fire", "Alchemist's Fire", "consumable", None, 50, 1.0, "Throw up to 20 ft (DEX save): target catches fire (1d4 Fire per turn).", "none", None, "icon_only", "painted_2d", ["martial", "apothecary"], ["fire"]),
        ("antitoxin", "Antitoxin", "consumable", None, 50, 0.5, "Bonus Action: Advantage on saving throws against Poisoned for 1 hour.", "none", None, "icon_only", "painted_2d", ["apothecary", "divine"], ["poison", "healing"]),
        ("holy_water", "Holy Water (Flask)", "consumable", None, 25, 1.0, "Throw up to 20 ft (DEX save): 2d8 Radiant damage to Fiends and Undead.", "none", None, "icon_only", "painted_2d", ["divine"], ["holy", "radiant"]),
        ("trail_rations", "Rations (1 Day)", "consumable", None, 1, 2.0, "One day of dry wilderness provisions.", "none", None, "icon_only", "painted_2d", ["martial", "outfitter"], ["utility", "frontier"]),
        ("diamond_300gp", "Diamond (300 gp)", "gear", None, 300, 0.0, "Material component consumed by Revivify.", "none", None, "icon_only", "painted_2d", ["divine"], ["holy", "healing"]),
        ("bead_of_nourishment", "Bead of Nourishment", "consumable", None, 50, 0.0, "Dissolves on your tongue to provide 1 full day of nourishment (SRD 5.2.1).", "none", None, "icon_only", "painted_2d", ["divine", "apothecary"], ["healing", "utility"]),
    ]:
        items.append(_entry(
            id=aid, name=name, category=cat, slot=slot,
            rarity="common" if aid == "bead_of_nourishment" else "mundane",
            base_gp=gp, weight_lb=wt,
            srd_ref="Magic Items -> Bead of Nourishment (p. 213, rules/SRD_CC_v5.2.1.pdf)" if aid == "bead_of_nourishment" else "Equipment -> Adventuring Gear (pp. 95–100, rules/SRD_CC_v5.2.1.pdf)",
            magic=(aid == "bead_of_nourishment"),
            consumable=(cat == "consumable"),
            granted_abilities=(
                ["alchemists_fire"] if aid == "alchemists_fire" else
                ["oil_flask"] if aid == "oil_flask" else
                ["drink_antitoxin"] if aid == "antitoxin" else
                ["throw_holy_water"] if aid == "holy_water" else []
            ),
            description=desc, mesh_kind=mkind, mesh_id=mid,
            model_status=mstat, icon_source=isrc, tier=1,
            pools=["merchant_core"], merchant_tags=mtags, theme_tags=ttags,
        ))

    # ------------------------------------------------------------------ 6. Weapon, +1 / +2 / +3 (SRD 5.2.1 p. 253)
    plus_weapons: list[tuple[int, str, int, list[str]]] = [
        (1, "uncommon", 2, [
            "longsword", "shortsword", "greatsword", "dagger", "rapier", "scimitar",
            "battleaxe", "greataxe", "warhammer", "mace", "spear", "trident",
            "quarterstaff", "halberd", "maul", "longbow", "shortbow", "light_crossbow",
        ]),
        (2, "rare", 3, [
            "longsword", "greatsword", "rapier", "dagger", "greataxe", "warhammer",
            "halberd", "maul", "quarterstaff", "longbow", "shortbow", "light_crossbow",
        ]),
        (3, "very_rare", 4, [
            "longsword", "greatsword", "rapier", "greataxe", "warhammer", "longbow", "quarterstaff",
        ]),
    ]
    for bonus, rarity, tier, wids in plus_weapons:
        fx = f"plus{bonus}"
        for wid in wids:
            base = weapon_lookup[wid]
            wspec = {**{k: v for k, v in base.items() if k not in ("cost_gp", "weight_lb", "mesh", "name")},
                     "attack_bonus": bonus, "damage_bonus": bonus}
            items.append(_entry(
                id=f"{wid}_plus{bonus}",
                name=f"+{bonus} {base['name']}",
                category="weapon", slot="main_hand",
                rarity=rarity, base_gp=RARITY_BASE_GP[rarity] + base["cost_gp"],
                weight_lb=base["weight_lb"],
                srd_ref="Magic Items -> Weapon, +1, +2, or +3 (p. 253, rules/SRD_CC_v5.2.1.pdf)",
                magic=True, stackable=False, weapon=wspec,
                description=f"Magic weapon granting +{bonus} to attack rolls and damage rolls.",
                mesh_kind="held", mesh_id=base["mesh"], shader_fx=fx,
                model_status="tinted_standin", icon_source="tinted_3d", tier=tier,
                pools=["merchant_rotating", "major_hoard"],
                merchant_tags=["martial"], theme_tags=["martial"],
                srd_base_weapon=wid,
            ))

    # ------------------------------------------------------------------ 7. Armor +1/+2/+3, Mithral, Adamantine & Shields
    plus_armors: list[tuple[int, str, int, list[str]]] = [
        (1, "rare", 2, ["studded_leather", "chain_shirt", "breastplate", "half_plate", "chain_mail", "plate"]),
        (2, "very_rare", 3, ["studded_leather", "half_plate", "plate"]),
        (3, "legendary", 4, ["studded_leather", "plate"]),
    ]
    for bonus, rarity, tier, aids in plus_armors:
        fx = f"plus{bonus}"
        for aid in aids:
            base = armor_lookup[aid]
            aspec = {**{k: v for k, v in base.items() if k not in ("cost_gp", "weight_lb", "outfit", "name")},
                     "ac_bonus": bonus}
            items.append(_entry(
                id=f"{aid}_plus{bonus}",
                name=f"+{bonus} {base['name']}",
                category="armor", slot="armor",
                rarity=rarity, base_gp=RARITY_BASE_GP[rarity] + base["cost_gp"],
                weight_lb=base["weight_lb"],
                srd_ref="Magic Items -> Armor, +1, +2, or +3 (p. 210, rules/SRD_CC_v5.2.1.pdf)",
                magic=True, stackable=False, armor=aspec,
                description=f"Magic armor granting +{bonus} bonus to Armor Class.",
                mesh_kind="outfit", mesh_id=base["outfit"], shader_fx=fx,
                model_status="tinted_standin", icon_source="tinted_3d", tier=tier,
                pools=["merchant_rotating", "major_hoard"],
                merchant_tags=["martial"], theme_tags=["martial"],
                srd_base_armor=aid,
            ))

    for aid in ("half_plate", "plate"):
        base = armor_lookup[aid]
        items.append(_entry(
            id=f"mithral_{aid}", name=f"Mithral {base['name']}", category="armor", slot="armor",
            rarity="uncommon", base_gp=RARITY_BASE_GP["uncommon"] + base["cost_gp"],
            weight_lb=base["weight_lb"],
            srd_ref="Magic Items -> Mithral Armor (p. 231, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False,
            armor={**{k: v for k, v in base.items() if k not in ("cost_gp", "weight_lb", "outfit", "name")},
                   "strength_min": None, "stealth_disadvantage": False, "ac_bonus": 0},
            description="No Strength requirement and no Disadvantage on Dexterity (Stealth) checks.",
            mesh_kind="outfit", mesh_id=base["outfit"], shader_fx="mithral",
            model_status="tinted_standin", icon_source="tinted_3d", tier=2, shop_tier=2,
            pools=["merchant_rotating", "major_hoard"],
            merchant_tags=["martial"], theme_tags=["martial", "stealth"],
            srd_base_armor=aid,
        ))
        items.append(_entry(
            id=f"adamantine_{aid}", name=f"Adamantine {base['name']}", category="armor", slot="armor",
            rarity="uncommon", base_gp=RARITY_BASE_GP["uncommon"] + base["cost_gp"],
            weight_lb=base["weight_lb"],
            srd_ref="Magic Items -> Adamantine Armor (p. 209, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False,
            armor={**{k: v for k, v in base.items() if k not in ("cost_gp", "weight_lb", "outfit", "name")}, "ac_bonus": 0},
            modifiers={"negate_critical_hits": True},
            description="Any Critical Hit against you becomes a normal hit while worn.",
            mesh_kind="outfit", mesh_id=base["outfit"], shader_fx="adamantine",
            model_status="tinted_standin", icon_source="tinted_3d", tier=2, shop_tier=2,
            pools=["merchant_rotating", "major_hoard"],
            merchant_tags=["martial"], theme_tags=["martial"],
            srd_base_armor=aid,
        ))

    for bonus, rarity, tier, mesh_id in [
        (1, "uncommon", 2, "shield_heater"),
        (2, "rare", 3, "shield_kite_cross"),
        (3, "very_rare", 4, "shield_sun_heater"),
    ]:
        items.append(_entry(
            id=f"shield_plus{bonus}", name=f"+{bonus} Shield", category="shield", slot="off_hand",
            rarity=rarity, base_gp=RARITY_BASE_GP[rarity] + 10, weight_lb=6.0,
            srd_ref="Magic Items -> Shield, +1, +2, or +3 (p. 243, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, shield_ac_bonus=2 + bonus,
            description=f"Grants +{bonus} AC in addition to a Shield's normal +2 AC (+{2 + bonus} total).",
            mesh_kind="held", mesh_id=mesh_id, shader_fx=f"plus{bonus}",
            model_status="tinted_standin", icon_source="tinted_3d", tier=tier,
            pools=["merchant_rotating", "major_hoard"],
            merchant_tags=["martial"], theme_tags=["martial"],
        ))

    items.extend([
        _entry(
            id="sentinel_shield", name="Sentinel Shield", category="shield", slot="off_hand",
            rarity="uncommon", base_gp=410, weight_lb=6.0,
            srd_ref="Magic Items -> Sentinel Shield (p. 243, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, shield_ac_bonus=2,
            modifiers={"initiative_advantage": True, "perception_advantage": True},
            description="While held, grants Advantage on Initiative rolls and Wisdom (Perception) checks.",
            mesh_kind="held", mesh_id="shield_heater_sun", shader_fx="plus1",
            model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"],
            merchant_tags=["martial"], theme_tags=["martial", "frontier"],
        ),
        _entry(
            id="shield_of_the_cavalier", name="Shield of the Cavalier", category="shield", slot="off_hand",
            rarity="very_rare", base_gp=40010, weight_lb=6.0,
            srd_ref="Magic Items -> Shield of the Cavalier (p. 243, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, shield_ac_bonus=4,
            modifiers={"shield_bash_extra_force": "2d6"},
            description="+2 AC on top of Shield's +2 AC (+4 total) and Forceful Bash.",
            mesh_kind="held", mesh_id="shield_sun_heater", shader_fx="plus2",
            model_status="tinted_standin", icon_source="tinted_3d", tier=4,
            pools=["merchant_rotating", "major_hoard"],
            merchant_tags=["martial"], theme_tags=["martial", "steppe"],
        ),
        _entry(
            id="spellguard_shield", name="Spellguard Shield", category="shield", slot="off_hand",
            rarity="very_rare", base_gp=40010, weight_lb=6.0,
            srd_ref="Magic Items -> Spellguard Shield (p. 244, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, shield_ac_bonus=2,
            modifiers={"spell_save_advantage": True, "spell_attack_disadvantage_against": True},
            description="Advantage on saves vs spells/magical effects; spell attacks against you have Disadvantage.",
            mesh_kind="held", mesh_id="shield_sea_wheel", shader_fx="arcane",
            model_status="tinted_standin", icon_source="tinted_3d", tier=4,
            pools=["merchant_rotating", "major_hoard"],
            merchant_tags=["martial"], theme_tags=["martial", "arcane"],
        ),
    ])

    # ------------------------------------------------------------------ 8. Signature & Elemental Weapons + Promoted Relics
    def _sig_weapon(
        item_id: str, name: str, base_wid: str, rarity: str, tier: int, srd_ref: str,
        *, attune: bool = False, atk: int = 0, dmg: int = 0,
        dmg_type_override: str | None = None, finesse_override: bool | None = None,
        extra_dice: str | None = None, extra_type: str | None = None,
        extra_vs_types: list[str] | None = None, extra_vs_dice: str | None = None,
        toggle_fire: bool = False, modifiers: dict | None = None,
        granted: list[str] | None = None, mesh_id: str | None = None,
        shader_fx: str = "plus1", model_status: str = "tinted_standin",
        desc: str = "", base_gp_override: int | None = None,
        pools: list[str] | None = None, merchant_tags: list[str] | None = None,
        theme_tags: list[str] | None = None,
    ) -> dict:
        base = weapon_lookup[base_wid]
        wspec = {
            **{k: v for k, v in base.items() if k not in ("cost_gp", "weight_lb", "mesh", "name")},
            "attack_bonus": atk, "damage_bonus": dmg,
        }
        if dmg_type_override:
            wspec["damage_type"] = dmg_type_override
        if finesse_override is not None:
            wspec["finesse"] = finesse_override
        if extra_dice and extra_type:
            wspec["extra_damage_dice"] = extra_dice
            wspec["extra_damage_type"] = extra_type
        if toggle_fire:
            wspec["flame_tongue"] = True
        if extra_vs_types and extra_vs_dice:
            wspec["slayer_types"] = extra_vs_types
            wspec["slayer_dice"] = extra_vs_dice
        gp = base_gp_override if base_gp_override is not None else (RARITY_BASE_GP[rarity] + base["cost_gp"])
        return _entry(
            id=item_id, name=name, category="weapon", slot="main_hand",
            rarity=rarity, base_gp=gp, weight_lb=base["weight_lb"],
            srd_ref=srd_ref, magic=True, stackable=False, requires_attunement=attune,
            weapon=wspec, modifiers=modifiers, granted_abilities=granted,
            description=desc, mesh_kind="held", mesh_id=mesh_id or base["mesh"],
            shader_fx=shader_fx, model_status=model_status, icon_source="tinted_3d", tier=tier,
            pools=pools if pools is not None else ["merchant_rotating", "major_hoard"],
            merchant_tags=merchant_tags if merchant_tags is not None else ["martial"],
            theme_tags=theme_tags or ["martial"],
            srd_base_weapon=base_wid,
        )

    items.extend([
        _sig_weapon(
            "flame_tongue_longsword", "Flame Tongue Longsword", "longsword", "rare", 3,
            "Magic Items -> Flame Tongue (p. 223, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, extra_dice="2d6", extra_type="fire", toggle_fire=True,
            granted=["flame_tongue_toggle"], shader_fx="fire",
            desc="Bonus Action: ignite flames (+2d6 Fire damage on hit, 40 ft Bright / 40 ft Dim light).",
            theme_tags=["fire", "martial"],
        ),
        _sig_weapon(
            "flame_tongue_greatsword", "Flame Tongue Greatsword", "greatsword", "rare", 3,
            "Magic Items -> Flame Tongue (p. 223, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, extra_dice="2d6", extra_type="fire", toggle_fire=True,
            granted=["flame_tongue_toggle"], shader_fx="fire",
            desc="Bonus Action: ignite flames (+2d6 Fire damage on hit, 40 ft Bright / 40 ft Dim light).",
            theme_tags=["fire", "martial"],
        ),
        _sig_weapon(
            "frost_brand_longsword", "Frost Brand Longsword", "longsword", "very_rare", 4,
            "Magic Items -> Frost Brand (p. 223, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, extra_dice="1d6", extra_type="cold",
            modifiers={"resistances": ["fire"]}, shader_fx="cold",
            desc="Deals +1d6 Cold damage on hits and grants Resistance to Fire damage while held.",
            theme_tags=["cold", "martial"],
        ),
        _sig_weapon(
            "frost_brand_greatsword", "Frost Brand Greatsword", "greatsword", "very_rare", 4,
            "Magic Items -> Frost Brand (p. 223, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, extra_dice="1d6", extra_type="cold",
            modifiers={"resistances": ["fire"]}, shader_fx="cold",
            desc="Deals +1d6 Cold damage on hits and grants Resistance to Fire damage while held.",
            theme_tags=["cold", "martial"],
        ),
        _sig_weapon(
            "sun_blade", "Sun Blade", "longsword", "rare", 3,
            "Magic Items -> Sun Blade (p. 248, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, atk=2, dmg=2, dmg_type_override="radiant", finesse_override=True,
            extra_vs_types=["undead"], extra_vs_dice="1d8",
            mesh_id="sword_sun_guard", shader_fx="radiant", model_status="dedicated",
            desc="Finesse +2 Radiant blade (+1d8 extra Radiant damage against Undead; sheds Sunlight).",
            theme_tags=["radiant", "holy", "martial"],
        ),
        _sig_weapon(
            "weapon_of_warning_longsword", "Longsword of Warning", "longsword", "uncommon", 2,
            "Magic Items -> Weapon of Warning (p. 253, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, modifiers={"initiative_advantage": True}, shader_fx="plus1",
            desc="You and allies within 30 ft have Advantage on Initiative rolls.",
            theme_tags=["martial", "frontier"],
        ),
        _sig_weapon(
            "weapon_of_warning_dagger", "Dagger of Warning", "dagger", "uncommon", 2,
            "Magic Items -> Weapon of Warning (p. 253, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, modifiers={"initiative_advantage": True}, shader_fx="plus1",
            desc="You and allies within 30 ft have Advantage on Initiative rolls.",
            theme_tags=["martial", "stealth"],
        ),
        _sig_weapon(
            "vicious_rapier", "Vicious Rapier", "rapier", "rare", 3,
            "Magic Items -> Vicious Weapon (p. 250, rules/SRD_CC_v5.2.1.pdf)",
            extra_dice="2d6", extra_type="piercing", shader_fx="necrotic",
            desc="Deals an extra 2d6 Piercing damage to any creature it hits.",
            theme_tags=["necrotic", "martial"],
        ),
        _sig_weapon(
            "vicious_greataxe", "Vicious Greataxe", "greataxe", "rare", 3,
            "Magic Items -> Vicious Weapon (p. 250, rules/SRD_CC_v5.2.1.pdf)",
            extra_dice="2d6", extra_type="slashing", shader_fx="necrotic",
            desc="Deals an extra 2d6 Slashing damage to any creature it hits.",
            theme_tags=["necrotic", "martial"],
        ),
        _sig_weapon(
            "energy_bow", "Energy Bow", "longbow", "very_rare", 4,
            "Magic Items -> Energy Bow (p. 220, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, atk=1, dmg=1, dmg_type_override="force",
            mesh_id="bow_recurve", shader_fx="force",
            desc="+1 bow firing arrows of golden Force energy (no ammunition needed).",
            theme_tags=["force", "arcane", "martial"],
        ),
        _sig_weapon(
            "quarterstaff_of_the_acrobat", "Quarterstaff of the Acrobat", "quarterstaff", "very_rare", 4,
            "Magic Items -> Quarterstaff of the Acrobat (p. 237, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, atk=2, dmg=2, modifiers={"acrobatics_advantage": True},
            mesh_id="staff_birch_orb", shader_fx="acid",
            desc="+2 Quarterstaff emitting green Dim Light and granting agile defense.",
            merchant_tags=["arcane"], theme_tags=["mobility", "arcane"],
        ),
        _sig_weapon(
            "thunderous_greatclub", "Thunderous Greatclub", "greatclub", "very_rare", 4,
            "Magic Items -> Thunderous Greatclub (p. 249, rules/SRD_CC_v5.2.1.pdf)",
            attune=True, extra_dice="1d8", extra_type="thunder",
            modifiers={"ability_floor": {"strength": 20}},
            mesh_id="hammer_stone_oak", shader_fx="thunder", model_status="tinted_standin",
            desc="Sets Strength to 20 while attuned and deals +1d8 Thunder damage on hits.",
            theme_tags=["thunder", "martial"],
        ),
        _sig_weapon(
            "javelin_of_lightning", "Javelin of Lightning", "javelin", "uncommon", 2,
            "Magic Items -> Javelin of Lightning (p. 228, rules/SRD_CC_v5.2.1.pdf)",
            dmg_type_override="lightning", granted=["javelin_of_lightning_bolt"],
            shader_fx="lightning",
            desc="Deals Lightning damage on hits; 1/dawn throw as a 120-ft Lightning Bolt (4d6, DC 13 DEX).",
            theme_tags=["lightning", "martial"],
        ),
        _sig_weapon(
            "dragon_slayer_longsword", "Dragon Slayer Longsword", "longsword", "rare", 3,
            "Magic Items -> Dragon Slayer (p. 219, rules/SRD_CC_v5.2.1.pdf)",
            atk=1, dmg=1, extra_vs_types=["dragon"], extra_vs_dice="3d6",
            shader_fx="plus2",
            desc="+1 weapon dealing an extra 3d6 Slashing damage against Dragons.",
            theme_tags=["martial", "fire"],
        ),
        _sig_weapon(
            "giant_slayer_greataxe", "Giant Slayer Greataxe", "greataxe", "rare", 3,
            "Magic Items -> Giant Slayer (p. 223, rules/SRD_CC_v5.2.1.pdf)",
            atk=1, dmg=1, extra_vs_types=["giant"], extra_vs_dice="2d6",
            modifiers={"giant_slayer_prone_dc": 15}, shader_fx="plus2",
            desc="+1 weapon dealing +2d6 damage against Giants (DC 15 STR save or Prone).",
            theme_tags=["martial", "frontier"],
        ),
        # Promoted Blackmarsh relic #1 (not sold by standard merchants)
        _sig_weapon(
            "trident_of_the_reef_plus1", "Reef-Forged +1 Trident", "trident", "uncommon", 2,
            "Blackmarsh Relic / Weapon +1 (p. 253, rules/SRD_CC_v5.2.1.pdf)",
            atk=1, dmg=1, modifiers={"underwater_unimpeded": True},
            mesh_id="trident_sea_barbed", shader_fx="water", model_status="dedicated",
            base_gp_override=600,
            desc="Viz-forged +1 Piercing Trident unimpeded underwater.",
            pools=["major_hoard", "diegetic_only"], merchant_tags=[], theme_tags=["aquatic"],
        ),
    ])

    # ------------------------------------------------------------------ 9. Potions & Elixirs (SRD 5.2.1 pp. 220, 235–236)
    potions: list[tuple[str, str, str, int, int, str, str, dict, list[str], list[str], int | None]] = [
        ("item.potion_healing", "Potion of Healing", "common", 50, 1, "potion_healing", "Magic Items -> Potion of Healing (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"heal_dice": "2d4+2"}, ["divine", "apothecary"], ["healing"], None),
        ("potion_greater_healing", "Potion of Greater Healing", "uncommon", 200, 2, "potion_greater_healing", "Magic Items -> Potion of Healing (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"heal_dice": "4d4+4"}, ["divine", "apothecary"], ["healing"], None),
        ("potion_superior_healing", "Potion of Superior Healing", "rare", 2000, 3, "potion_superior_healing", "Magic Items -> Potion of Healing (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"heal_dice": "8d4+8"}, ["divine", "apothecary"], ["healing"], None),
        ("potion_supreme_healing", "Potion of Supreme Healing", "very_rare", 20000, 4, "potion_supreme_healing", "Magic Items -> Potion of Healing (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"heal_dice": "10d4+20"}, ["divine", "apothecary"], ["healing"], None),
        ("potion_of_heroism", "Potion of Heroism", "rare", 2000, 3, "potion_of_heroism", "Magic Items -> Potion of Heroism (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"temp_hp": 10, "bless": True}, ["divine", "apothecary"], ["holy", "healing"], None),
        ("potion_of_invisibility", "Potion of Invisibility", "rare", 2000, 3, "potion_of_invisibility", "Magic Items -> Potion of Invisibility (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"condition": "invisible", "duration_rounds": 600}, ["arcane"], ["stealth", "arcane"], None),
        ("potion_of_invulnerability", "Potion of Invulnerability", "rare", 2000, 3, "potion_of_invulnerability", "Magic Items -> Potion of Invulnerability (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"resist_all": True, "duration_rounds": 10}, ["divine", "apothecary"], ["holy"], 3),
        ("potion_of_speed", "Potion of Speed", "very_rare", 20000, 4, "potion_of_speed", "Magic Items -> Potion of Speed (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"haste": True, "duration_rounds": 10}, ["arcane"], ["mobility", "arcane"], None),
        ("potion_of_flying", "Potion of Flying", "very_rare", 20000, 4, "potion_of_flying", "Magic Items -> Potion of Flying (p. 235, rules/SRD_CC_v5.2.1.pdf)", {"fly_speed_match": True, "duration_rounds": 600}, ["arcane"], ["mobility", "arcane"], None),
        ("potion_of_vitality", "Potion of Vitality", "very_rare", 20000, 4, "potion_of_vitality", "Magic Items -> Potion of Vitality (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"clear_exhaustion": True, "clear_conditions": ["poisoned"]}, ["divine", "apothecary"], ["healing"], None),
        ("elixir_of_health", "Elixir of Health", "rare", 2000, 3, "elixir_of_health", "Magic Items -> Elixir of Health (p. 220, rules/SRD_CC_v5.2.1.pdf)", {"clear_conditions": ["blinded", "deafened", "paralyzed", "poisoned"]}, ["divine", "apothecary"], ["healing"], None),
        ("potion_of_resistance_fire", "Potion of Fire Resistance", "uncommon", 200, 2, "potion_of_resistance_fire", "Magic Items -> Potion of Resistance (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"resistance": "fire", "duration_rounds": 600}, ["arcane"], ["fire"], None),
        ("potion_of_resistance_cold", "Potion of Cold Resistance", "uncommon", 200, 2, "potion_of_resistance_cold", "Magic Items -> Potion of Resistance (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"resistance": "cold", "duration_rounds": 600}, ["arcane"], ["cold"], None),
        ("potion_of_resistance_acid", "Potion of Acid Resistance", "uncommon", 200, 2, "potion_of_resistance_acid", "Magic Items -> Potion of Resistance (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"resistance": "acid", "duration_rounds": 600}, ["arcane"], ["acid"], None),
        ("potion_of_resistance_lightning", "Potion of Lightning Resistance", "uncommon", 200, 2, "potion_of_resistance_lightning", "Magic Items -> Potion of Resistance (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"resistance": "lightning", "duration_rounds": 600}, ["arcane"], ["lightning"], None),
        ("potion_of_resistance_poison", "Potion of Poison Resistance", "uncommon", 200, 2, "potion_of_resistance_poison", "Magic Items -> Potion of Resistance (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"resistance": "poison", "duration_rounds": 600}, ["divine", "apothecary"], ["poison"], None),
        ("potion_of_hill_giant_strength", "Potion of Hill Giant Strength", "uncommon", 200, 2, "potion_of_hill_giant_strength", "Magic Items -> Potion of Giant Strength (p. 235, rules/SRD_CC_v5.2.1.pdf)", {"strength_floor": 21, "duration_rounds": 600}, ["arcane"], ["martial"], None),
        ("potion_of_frost_giant_strength", "Potion of Frost Giant Strength", "rare", 2000, 3, "potion_of_frost_giant_strength", "Magic Items -> Potion of Giant Strength (p. 235, rules/SRD_CC_v5.2.1.pdf)", {"strength_floor": 23, "duration_rounds": 600}, ["arcane"], ["cold", "martial"], None),
        ("potion_of_fire_giant_strength", "Potion of Fire Giant Strength", "rare", 2000, 3, "potion_of_fire_giant_strength", "Magic Items -> Potion of Giant Strength (p. 235, rules/SRD_CC_v5.2.1.pdf)", {"strength_floor": 25, "duration_rounds": 600}, ["arcane"], ["fire", "martial"], 3),
        ("potion_of_water_breathing", "Potion of Water Breathing", "uncommon", 200, 2, "potion_of_water_breathing", "Magic Items -> Potion of Water Breathing (p. 236, rules/SRD_CC_v5.2.1.pdf)", {"condition": "water_breathing", "duration_rounds": 600}, ["divine", "apothecary"], ["aquatic"], None),
    ]
    for pid, name, rarity, gp, tier, abil, ref, eff, mtags, ttags, stier in potions:
        items.append(_entry(
            id=pid, name=name, category="potion", slot=None,
            rarity=rarity, base_gp=gp, weight_lb=0.5, srd_ref=ref,
            magic=True, consumable=True, stackable=True,
            granted_abilities=[abil], exploration_effect=eff,
            description=f"Bonus Action to drink ({name}).",
            mesh_kind="none", mesh_id=None, model_status="icon_only",
            icon_source="painted_2d", tier=tier, shop_tier=stier,
            pools=["merchant_core" if (rarity == "common" or pid == "potion_greater_healing") else "merchant_rotating", "major_hoard"],
            merchant_tags=mtags, theme_tags=ttags,
        ))

    # ------------------------------------------------------------------ 10. Head (visible 3D) & Cloak (visible 3D) Magic Items
    items.extend([
        _entry(
            id="circlet_of_blasting", name="Circlet of Blasting", category="apparel", slot="head",
            rarity="uncommon", base_gp=400, weight_lb=0.5,
            srd_ref="Magic Items -> Circlet of Blasting (p. 215, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, max_charges=1, recharge_dice="1",
            granted_abilities=["circlet_scorching_ray"],
            description="Cast Scorching Ray (+5 to hit) 1/dawn.",
            mesh_kind="head", mesh_id="circlet_naomi_in_naomi", hide_hair=False,
            shader_fx="fire", model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["fire", "arcane"],
        ),
        _entry(
            id="headband_of_intellect", name="Headband of Intellect", category="apparel", slot="head",
            rarity="uncommon", base_gp=400, weight_lb=0.5,
            srd_ref="Magic Items -> Headband of Intellect (p. 225, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ability_floor": {"intelligence": 19}},
            description="Your Intelligence becomes 19 while worn and attuned.",
            mesh_kind="head", mesh_id="circlet_shore_shell", hide_hair=False,
            shader_fx="arcane", model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane"],
        ),
        _entry(
            id="hat_of_disguise", name="Hat of Disguise", category="apparel", slot="head",
            rarity="uncommon", base_gp=400, weight_lb=0.5,
            srd_ref="Magic Items -> Hat of Disguise (p. 224, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            granted_abilities=["hat_disguise_self"],
            description="Cast Disguise Self at will while worn.",
            mesh_kind="head", mesh_id="beret_feathered_in_bard", hide_hair=False,
            shader_fx="arcane", model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane", "stealth"],
        ),
        _entry(
            id="hat_of_many_spells", name="Hat of Many Spells", category="apparel", slot="head",
            rarity="very_rare", base_gp=40000, weight_lb=0.5,
            srd_ref="Magic Items -> Hat of Many Spells (p. 224, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_classes=["wizard"],
            modifiers={"spell_attack_bonus": 1, "spell_save_dc_bonus": 1},
            description="Wizard Spellcasting Focus (+1 spell attack/DC; draw unknown Wizard spells).",
            mesh_kind="head", mesh_id="hood_raised", hide_hair=True,
            shader_fx="arcane", model_status="tinted_standin", icon_source="tinted_3d", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane"],
        ),
        _entry(
            id="helm_of_comprehending_languages", name="Helm of Comprehending Languages", category="apparel", slot="head",
            rarity="uncommon", base_gp=400, weight_lb=3.0,
            srd_ref="Magic Items -> Helm of Comprehending Languages (p. 226, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False,
            granted_abilities=["helm_comprehend_languages"],
            description="Cast Comprehend Languages at will while wearing this helm.",
            mesh_kind="head", mesh_id="helm_barbute_in_half_plate", hide_hair=True,
            shader_fx="plus1", model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane", "utility"],
        ),
        _entry(
            id="helm_of_telepathy", name="Helm of Telepathy", category="apparel", slot="head",
            rarity="uncommon", base_gp=400, weight_lb=3.0,
            srd_ref="Magic Items -> Helm of Telepathy (p. 226, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, max_charges=2, recharge_dice="2",
            granted_abilities=["helm_detect_thoughts", "helm_suggestion"],
            description="30-ft telepathy; cast Detect Thoughts or Suggestion (DC 13) 1/dawn.",
            mesh_kind="head", mesh_id="helm_sun_guard", hide_hair=True,
            shader_fx="arcane", model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane"],
        ),
        # Cloaks (visible 3D)
        _entry(
            id="cloak_of_protection", name="Cloak of Protection", category="apparel", slot="cloak",
            rarity="uncommon", base_gp=400, weight_lb=3.0,
            srd_ref="Magic Items -> Cloak of Protection (p. 216, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ac_bonus": 1, "save_bonus": 1},
            description="Grants +1 bonus to Armor Class and all saving throws.",
            mesh_kind="cloak", mesh_id="cloak_marcher_half",
            shader_fx="plus1", model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["martial", "frontier"],
        ),
        _entry(
            id="cloak_of_elvenkind", name="Cloak of Elvenkind", category="apparel", slot="cloak",
            rarity="uncommon", base_gp=400, weight_lb=3.0,
            srd_ref="Magic Items -> Cloak of Elvenkind (p. 215, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"stealth_advantage": True},
            description="Grants Advantage on Dexterity (Stealth) checks; Perception checks to spot you have Disadvantage.",
            mesh_kind="cloak", mesh_id="cloak_green_hood_down_in_woodland_druid",
            shader_fx="stealth", model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["stealth", "fey"],
        ),
        _entry(
            id="cloak_of_displacement", name="Cloak of Displacement", category="apparel", slot="cloak",
            rarity="rare", base_gp=4000, weight_lb=3.0,
            srd_ref="Magic Items -> Cloak of Displacement (p. 215, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"displacement": True},
            description="Attack rolls against you have Disadvantage until you take damage (resets at turn start).",
            mesh_kind="cloak", mesh_id="cloak_naomi_over_gown_naomi_over_belt_naomi",
            shader_fx="arcane", model_status="tinted_standin", icon_source="tinted_3d", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["arcane", "stealth"],
        ),
        _entry(
            id="cloak_of_invisibility", name="Cloak of Invisibility", category="apparel", slot="cloak",
            rarity="legendary", base_gp=200000, weight_lb=3.0,
            srd_ref="Magic Items -> Cloak of Invisibility (p. 215, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, max_charges=3, recharge_dice="1d3",
            granted_abilities=["cloak_invisibility_activate"],
            description="3 charges (1d3/dawn): Magic action to become Invisible for 1 hour.",
            mesh_kind="cloak", mesh_id="cloak_tattered_dark_over_legs_gothic_over_cuirass_gothic_over_spaulders_gothic_over_surcoat_tattered_crimson",
            shader_fx="arcane", model_status="tinted_standin", icon_source="tinted_3d", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["stealth", "arcane"],
        ),
        _entry(
            id="cloak_of_the_manta_ray", name="Cloak of the Manta Ray", category="apparel", slot="cloak",
            rarity="uncommon", base_gp=400, weight_lb=3.0,
            srd_ref="Magic Items -> Cloak of the Manta Ray (p. 216, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"water_breathing": True, "swim_speed_feet": 60},
            description="Breathe underwater and gain a Swim Speed of 60 feet.",
            mesh_kind="cloak", mesh_id="cloak_tattered_sea_over_skirt_tattered_sea_over_shirt_scale_over_belt_scale",
            shader_fx="water", model_status="tinted_standin", icon_source="tinted_3d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["aquatic"],
        ),
        # Promoted Blackmarsh Relics #2 & #3
        _entry(
            id="cloak_of_the_tides", name="Cloak of the Tides", category="apparel", slot="cloak",
            rarity="rare", base_gp=1200, weight_lb=3.0,
            srd_ref="Blackmarsh Relic / Cloak of the Manta Ray (p. 216, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"water_breathing": True, "swim_speed_feet": 40},
            description="Viz-woven diving cloak granting 40 ft Swim Speed and underwater breathing.",
            mesh_kind="cloak", mesh_id="cloak_sea_cowl",
            shader_fx="water", model_status="dedicated", icon_source="rendered_3d", tier=3,
            pools=["major_hoard", "diegetic_only"], merchant_tags=[], theme_tags=["aquatic"],
        ),
        _entry(
            id="bolzak_acid_mantle", name="Bolzak Viz-Treated Acid Mantle", category="apparel", slot="cloak",
            rarity="rare", base_gp=1500, weight_lb=3.0,
            srd_ref="Blackmarsh Relic (rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"resistances": ["acid"]},
            description="Permanent mountain mantle infused with Viz granting Acid Resistance.",
            mesh_kind="cloak", mesh_id="cloak_kinkaris_over_mail_riveted_over_belt_plain",
            shader_fx="acid", model_status="tinted_standin", icon_source="tinted_3d", tier=3,
            pools=["major_hoard", "diegetic_only"], merchant_tags=[], theme_tags=["acid"],
        ),
    ])

    # ------------------------------------------------------------------ 11. Neck, Hands, Belt, Boots, Rings & Wondrous (2D icon + stat slots)
    accessories: list[dict] = [
        _entry(
            id="amulet_of_health", name="Amulet of Health", category="apparel", slot="neck",
            rarity="rare", base_gp=4000, weight_lb=0.5,
            srd_ref="Magic Items -> Amulet of Health (p. 209, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ability_floor": {"constitution": 19}},
            description="Your Constitution becomes 19 while worn and attuned.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["healing", "arcane"],
        ),
        _entry(
            id="periapt_of_proof_against_poison", name="Periapt of Proof against Poison", category="apparel", slot="neck",
            rarity="rare", base_gp=4000, weight_lb=0.5,
            srd_ref="Magic Items -> Periapt of Proof against Poison (p. 234, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"immunities": ["poison"], "condition_immunities": ["poisoned"]},
            description="Grants Immunity to Poison damage and the Poisoned condition.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["divine"], theme_tags=["poison", "holy"],
        ),
        _entry(
            id="periapt_of_wound_closure", name="Periapt of Wound Closure", category="apparel", slot="neck",
            rarity="uncommon", base_gp=400, weight_lb=0.5,
            srd_ref="Magic Items -> Periapt of Wound Closure (p. 234, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"death_save_floor": 10, "double_hit_die_healing": True},
            description="Death Saving Throws of 9 or lower become 10; Hit Point Dice heal double HP.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["divine"], theme_tags=["healing", "holy"],
        ),
        _entry(
            id="gauntlets_of_ogre_power", name="Gauntlets of Ogre Power", category="apparel", slot="hands",
            rarity="uncommon", base_gp=400, weight_lb=1.0,
            srd_ref="Magic Items -> Gauntlets of Ogre Power (p. 223, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ability_floor": {"strength": 19}},
            description="Your Strength becomes 19 while worn and attuned.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["martial"],
        ),
        _entry(
            id="bracers_of_defense", name="Bracers of Defense", category="apparel", slot="hands",
            rarity="rare", base_gp=4000, weight_lb=1.0,
            srd_ref="Magic Items -> Bracers of Defense (p. 214, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"unarmored_ac_bonus": 2},
            description="Grants +2 AC while wearing no armor and using no Shield.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["martial", "arcane"],
        ),
        _entry(
            id="gloves_of_thievery", name="Gloves of Thievery", category="apparel", slot="hands",
            rarity="uncommon", base_gp=400, weight_lb=0.5,
            srd_ref="Magic Items -> Gloves of Thievery (p. 224, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False,
            modifiers={"skill_bonus": {"sleight_of_hand": 5}},
            description="Grants +5 bonus to Dexterity (Sleight of Hand) checks.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["stealth", "undercastle"],
        ),
        _entry(
            id="gloves_of_missile_snaring", name="Gloves of Missile Snaring", category="apparel", slot="hands",
            rarity="uncommon", base_gp=400, weight_lb=0.5,
            srd_ref="Magic Items -> Gloves of Missile Snaring (p. 224, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"missile_snaring": True},
            description="Reaction when hit by a Ranged/Thrown weapon with a free hand: reduce damage by 1d10 + DEX.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["martial", "mobility"],
        ),
        _entry(
            id="belt_of_hill_giant_strength", name="Belt of Hill Giant Strength", category="apparel", slot="belt",
            rarity="rare", base_gp=4000, weight_lb=1.0,
            srd_ref="Magic Items -> Belt of Giant Strength (p. 213, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ability_floor": {"strength": 21}},
            description="Your Strength becomes 21 while worn and attuned.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["martial"],
        ),
        _entry(
            id="belt_of_frost_giant_strength", name="Belt of Frost Giant Strength", category="apparel", slot="belt",
            rarity="very_rare", base_gp=40000, weight_lb=1.0,
            srd_ref="Magic Items -> Belt of Giant Strength (p. 213, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ability_floor": {"strength": 23}},
            description="Your Strength becomes 23 while worn and attuned.", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["cold", "martial"],
        ),
        _entry(
            id="belt_of_fire_giant_strength", name="Belt of Fire Giant Strength", category="apparel", slot="belt",
            rarity="very_rare", base_gp=40000, weight_lb=1.0,
            srd_ref="Magic Items -> Belt of Giant Strength (p. 213, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ability_floor": {"strength": 25}},
            description="Your Strength becomes 25 while worn and attuned.", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["fire", "martial"],
        ),
        _entry(
            id="boots_of_elvenkind", name="Boots of Elvenkind", category="apparel", slot="boots",
            rarity="uncommon", base_gp=400, weight_lb=2.0,
            srd_ref="Magic Items -> Boots of Elvenkind (p. 213, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False,
            modifiers={"stealth_advantage": True},
            description="Silent footsteps and Advantage on Dexterity (Stealth) checks.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["stealth", "fey"],
        ),
        _entry(
            id="boots_of_speed", name="Boots of Speed", category="apparel", slot="boots",
            rarity="rare", base_gp=4000, weight_lb=2.0,
            srd_ref="Magic Items -> Boots of Speed (p. 214, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            granted_abilities=["boots_of_speed_click"],
            description="Bonus Action: double Speed and impose Disadvantage on Opportunity Attacks against you.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["martial"], theme_tags=["mobility", "martial"],
        ),
        _entry(
            id="boots_of_striding_and_springing", name="Boots of Striding and Springing", category="apparel", slot="boots",
            rarity="uncommon", base_gp=400, weight_lb=2.0,
            srd_ref="Magic Items -> Boots of Striding and Springing (p. 214, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"min_speed_feet": 30, "ignore_heavy_armor_speed_penalty": True},
            description="Minimum 30 ft Speed and no speed loss from Heavy Armor or encumbrance.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["mobility"],
        ),
        _entry(
            id="winged_boots", name="Winged Boots", category="apparel", slot="boots",
            rarity="uncommon", base_gp=400, weight_lb=2.0,
            srd_ref="Magic Items -> Winged Boots (p. 253, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, max_charges=4, recharge_dice="1d4",
            granted_abilities=["winged_boots_fly"],
            description="4 charges (1d4/dawn): Magic action for 30 ft Fly Speed for 1 hour.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["mobility", "arcane"],
        ),
        _entry(
            id="ring_of_protection", name="Ring of Protection", category="apparel", slot="ring",
            rarity="rare", base_gp=4000, weight_lb=0.0,
            srd_ref="Magic Items -> Ring of Protection (p. 238, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ac_bonus": 1, "save_bonus": 1},
            description="Grants +1 bonus to Armor Class and all saving throws.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["divine"], theme_tags=["holy", "martial"],
        ),
        _entry(
            id="ring_of_resistance_fire", name="Ring of Fire Resistance", category="apparel", slot="ring",
            rarity="rare", base_gp=4000, weight_lb=0.0,
            srd_ref="Magic Items -> Ring of Resistance (p. 238, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, modifiers={"resistances": ["fire"]},
            description="Garnet ring granting Resistance to Fire damage.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["fire", "arcane"],
        ),
        _entry(
            id="ring_of_resistance_cold", name="Ring of Cold Resistance", category="apparel", slot="ring",
            rarity="rare", base_gp=4000, weight_lb=0.0,
            srd_ref="Magic Items -> Ring of Resistance (p. 238, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, modifiers={"resistances": ["cold"]},
            description="Tourmaline ring granting Resistance to Cold damage.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["cold", "arcane"],
        ),
        _entry(
            id="ring_of_resistance_acid", name="Ring of Acid Resistance", category="apparel", slot="ring",
            rarity="rare", base_gp=4000, weight_lb=0.0,
            srd_ref="Magic Items -> Ring of Resistance (p. 238, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, modifiers={"resistances": ["acid"]},
            description="Pearl ring granting Resistance to Acid damage.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["acid", "arcane"],
        ),
        _entry(
            id="ring_of_resistance_poison", name="Ring of Poison Resistance", category="apparel", slot="ring",
            rarity="rare", base_gp=4000, weight_lb=0.0,
            srd_ref="Magic Items -> Ring of Resistance (p. 238, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, modifiers={"resistances": ["poison"]},
            description="Amethyst ring granting Resistance to Poison damage.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["poison", "arcane"],
        ),
        _entry(
            id="ring_of_evasion", name="Ring of Evasion", category="apparel", slot="ring",
            rarity="rare", base_gp=4000, weight_lb=0.0,
            srd_ref="Magic Items -> Ring of Evasion (p. 238, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, max_charges=3, recharge_dice="1d3",
            modifiers={"ring_of_evasion": True},
            description="3 charges (1d3/dawn): Reaction to succeed on a failed Dexterity saving throw.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["mobility", "stealth"],
        ),
        _entry(
            id="ring_of_free_action", name="Ring of Free Action", category="apparel", slot="ring",
            rarity="rare", base_gp=4000, weight_lb=0.0,
            srd_ref="Magic Items -> Ring of Free Action (p. 238, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"ignore_difficult_terrain": True, "magic_freedom": True},
            description="Ignore Difficult Terrain; magic cannot reduce Speed or inflict Paralyzed/Restrained.", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["mobility", "fey"],
        ),
        _entry(
            id="ring_of_regeneration", name="Ring of Regeneration", category="apparel", slot="ring",
            rarity="very_rare", base_gp=40000, weight_lb=0.0,
            srd_ref="Magic Items -> Ring of Regeneration (p. 238, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            modifiers={"regeneration_10min_dice": "1d6"},
            description="Regain 1d6 HP every 10 minutes (and during rests) while at 1+ HP.", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["divine"], theme_tags=["healing", "holy"],
        ),
        _entry(
            id="pearl_of_power", name="Pearl of Power", category="wondrous", slot=None,
            rarity="uncommon", base_gp=400, weight_lb=0.0,
            srd_ref="Magic Items -> Pearl of Power (p. 234, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_spellcaster=True,
            max_charges=1, recharge_dice="1", granted_abilities=["pearl_of_power_recover"],
            description="1/dawn Magic action: regain one expended spell slot of level 3 or lower.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane"],
        ),
        # Promoted Blackmarsh Relic #4
        _entry(
            id="pearl_of_viz_power", name="Viz-Bound Pearl of Power", category="wondrous", slot=None,
            rarity="uncommon", base_gp=1500, weight_lb=0.0,
            srd_ref="Blackmarsh Relic / Pearl of Power (p. 234, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_spellcaster=True,
            max_charges=1, recharge_dice="1", granted_abilities=["pearl_of_power_recover"],
            description="Viz Club relic: 1/dawn Magic action to regain one expended spell slot up to Level 3.", tier=3,
            pools=["major_hoard", "diegetic_only"], merchant_tags=[], theme_tags=["arcane"],
        ),
        _entry(
            id="sending_stones", name="Sending Stones", category="wondrous", slot=None,
            rarity="uncommon", base_gp=400, weight_lb=0.5,
            srd_ref="Magic Items -> Sending Stones (p. 243, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, max_charges=1, recharge_dice="1",
            description="Matched pair of carved stones; cast Sending between bearers 1/dawn.", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane", "utility"],
        ),
    ]
    items.extend(accessories)

    # ------------------------------------------------------------------ 12. Wands, Staves & Rods (SRD 5.2.1)
    qstaff = weapon_lookup["quarterstaff"]
    qbase = {k: v for k, v in qstaff.items() if k not in ("cost_gp", "weight_lb", "mesh", "name")}
    items.extend([
        _entry(
            id="wand_of_magic_missiles", name="Wand of Magic Missiles", category="wand", slot="off_hand",
            rarity="uncommon", base_gp=400, weight_lb=1.0,
            srd_ref="Magic Items -> Wand of Magic Missiles (p. 251, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, max_charges=7, recharge_dice="1d6+1", burnout_on_one=True,
            granted_abilities=["wand_magic_missiles"],
            description="7 charges (1d6+1/dawn): spend 1–3 charges to cast Magic Missile (L1–L3).",
            mesh_kind="held", mesh_id="crystal_focus", shader_fx="force",
            model_status="standin", icon_source="painted_2d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["force", "arcane"],
        ),
        _entry(
            id="wand_of_web", name="Wand of Web", category="wand", slot="off_hand",
            rarity="uncommon", base_gp=400, weight_lb=1.0,
            srd_ref="Magic Items -> Wand of Web (p. 251, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_spellcaster=True,
            max_charges=7, recharge_dice="1d6+1", burnout_on_one=True,
            granted_abilities=["wand_web"],
            description="7 charges (1d6+1/dawn): spend 1 charge to cast Web (Save DC 13).",
            mesh_kind="held", mesh_id="crystal_focus", shader_fx="stealth",
            model_status="standin", icon_source="painted_2d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane", "stealth"],
        ),
        _entry(
            id="wand_of_fireballs", name="Wand of Fireballs", category="wand", slot="off_hand",
            rarity="rare", base_gp=4000, weight_lb=1.0,
            srd_ref="Magic Items -> Wand of Fireballs (p. 250, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_spellcaster=True,
            max_charges=7, recharge_dice="1d6+1", burnout_on_one=True,
            granted_abilities=["wand_fireballs"],
            description="7 charges (1d6+1/dawn): spend 1–3 charges to cast Fireball (L3–L5, Save DC 15).",
            mesh_kind="held", mesh_id="crystal_focus", shader_fx="fire",
            model_status="tinted_standin", icon_source="painted_2d", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["fire", "arcane"],
        ),
        _entry(
            id="wand_of_lightning_bolts", name="Wand of Lightning Bolts", category="wand", slot="off_hand",
            rarity="rare", base_gp=4000, weight_lb=1.0,
            srd_ref="Magic Items -> Wand of Lightning Bolts (p. 251, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_spellcaster=True,
            max_charges=7, recharge_dice="1d6+1", burnout_on_one=True,
            granted_abilities=["wand_lightning_bolts"],
            description="7 charges (1d6+1/dawn): spend 1–3 charges to cast Lightning Bolt (L3–L5, Save DC 15).",
            mesh_kind="held", mesh_id="crystal_focus", shader_fx="lightning",
            model_status="tinted_standin", icon_source="painted_2d", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["lightning", "arcane"],
        ),
        _entry(
            id="wand_of_the_war_mage_plus1", name="Wand of the War Mage, +1", category="wand", slot="off_hand",
            rarity="uncommon", base_gp=400, weight_lb=1.0,
            srd_ref="Magic Items -> Wand of the War Mage, +1, +2, or +3 (p. 251, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_spellcaster=True,
            modifiers={"spell_attack_bonus": 1, "ignore_half_cover_spells": True},
            description="+1 to spell attack rolls and ignore Half Cover with spell attacks.",
            mesh_kind="held", mesh_id="crystal_focus", shader_fx="plus1",
            model_status="tinted_standin", icon_source="painted_2d", tier=2,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane"],
        ),
        _entry(
            id="wand_of_the_war_mage_plus2", name="Wand of the War Mage, +2", category="wand", slot="off_hand",
            rarity="rare", base_gp=4000, weight_lb=1.0,
            srd_ref="Magic Items -> Wand of the War Mage, +1, +2, or +3 (p. 251, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_spellcaster=True,
            modifiers={"spell_attack_bonus": 2, "ignore_half_cover_spells": True},
            description="+2 to spell attack rolls and ignore Half Cover with spell attacks.",
            mesh_kind="held", mesh_id="crystal_focus", shader_fx="plus2",
            model_status="tinted_standin", icon_source="painted_2d", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane"],
        ),
        _entry(
            id="wand_of_the_war_mage_plus3", name="Wand of the War Mage, +3", category="wand", slot="off_hand",
            rarity="very_rare", base_gp=40000, weight_lb=1.0,
            srd_ref="Magic Items -> Wand of the War Mage, +1, +2, or +3 (p. 251, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_spellcaster=True,
            modifiers={"spell_attack_bonus": 3, "ignore_half_cover_spells": True},
            description="+3 to spell attack rolls and ignore Half Cover with spell attacks.",
            mesh_kind="held", mesh_id="crystal_focus", shader_fx="plus3",
            model_status="tinted_standin", icon_source="painted_2d", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane"],
        ),
        _entry(
            id="staff_of_healing", name="Staff of Healing", category="staff", slot="main_hand",
            rarity="rare", base_gp=4000, weight_lb=4.0,
            srd_ref="Magic Items -> Staff of Healing (p. 245, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_classes=["bard", "cleric", "druid"],
            max_charges=10, recharge_dice="1d6+4", burnout_on_one=True,
            weapon={**qbase, "attack_bonus": 0, "damage_bonus": 0},
            granted_abilities=["staff_healing_cure", "staff_healing_restoration", "staff_healing_mass"],
            description="10 charges (1d6+4/dawn): cast Cure Wounds (1 chg), Lesser Restoration (2), or Mass Cure Wounds (5).",
            mesh_kind="held", mesh_id="staff_blossom", shader_fx="radiant",
            model_status="tinted_standin", icon_source="tinted_3d", tier=3,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["divine"], theme_tags=["healing", "holy"],
            srd_base_weapon="quarterstaff",
        ),
        _entry(
            id="staff_of_striking", name="Staff of Striking", category="staff", slot="main_hand",
            rarity="very_rare", base_gp=40000, weight_lb=4.0,
            srd_ref="Magic Items -> Staff of Striking (p. 246, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            max_charges=10, recharge_dice="1d6+4", burnout_on_one=True,
            weapon={**qbase, "attack_bonus": 3, "damage_bonus": 3, "extra_damage_dice": "1d6", "extra_damage_type": "force"},
            description="+3 Quarterstaff; 10 charges (1d6+4/dawn) to add Force damage on melee hits.",
            mesh_kind="held", mesh_id="staff_antler", shader_fx="force",
            model_status="tinted_standin", icon_source="tinted_3d", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["force", "arcane"],
            srd_base_weapon="quarterstaff",
        ),
        _entry(
            id="staff_of_power", name="Staff of Power", category="staff", slot="main_hand",
            rarity="very_rare", base_gp=40000, weight_lb=4.0,
            srd_ref="Magic Items -> Staff of Power (p. 245, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True, attunement_classes=["sorcerer", "warlock", "wizard"],
            max_charges=20, recharge_dice="2d8+4", burnout_on_one=True,
            weapon={**qbase, "attack_bonus": 2, "damage_bonus": 2},
            modifiers={"ac_bonus": 2, "save_bonus": 2, "spell_attack_bonus": 2},
            granted_abilities=["staff_power_fireball", "staff_power_cone_of_cold", "staff_power_magic_missile"],
            description="+2 Quarterstaff; +2 AC, saves, and spell attacks; 20 charges for Fireball/Cone of Cold/Magic Missile.",
            mesh_kind="held", mesh_id="staff_sapphire", shader_fx="arcane",
            model_status="tinted_standin", icon_source="tinted_3d", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["arcane"], theme_tags=["arcane"],
            srd_base_weapon="quarterstaff",
        ),
        _entry(
            id="rod_of_resurrection", name="Rod of Resurrection", category="rod", slot="main_hand",
            rarity="legendary", base_gp=200000, weight_lb=2.0,
            srd_ref="Magic Items -> Rod of Resurrection (p. 242, rules/SRD_CC_v5.2.1.pdf)",
            magic=True, stackable=False, requires_attunement=True,
            max_charges=5, recharge_dice="1", burnout_on_one=True,
            granted_abilities=["rod_resurrection_heal"],
            description="5 charges (1/dawn): cast Heal (1 charge) or Resurrection (5 charges).",
            mesh_kind="held", mesh_id="staff_owl", shader_fx="radiant",
            model_status="tinted_standin", icon_source="painted_2d", tier=4,
            pools=["merchant_rotating", "major_hoard"], merchant_tags=["divine"], theme_tags=["holy", "healing"],
        ),
    ])

    # ------------------------------------------------------------------ 13. Merge declarative wave JSON files
    by_id: dict[str, dict[str, Any]] = {row["id"]: row for row in items}
    loaded_waves: list[str] = []
    if waves_dir is not None and waves_dir.is_dir():
        for wave_path in sorted(waves_dir.glob("*.json")):
            payload = json.loads(wave_path.read_text(encoding="utf-8"))
            overrides, wave_items = validate_and_expand_wave(
                payload,
                weapon_lookup=weapon_lookup,
                armor_lookup=armor_lookup,
                existing_by_id=by_id,
                source_name=wave_path.name,
            )
            for target_id, patch in overrides.items():
                by_id[target_id].update(patch)
            for row in wave_items:
                items.append(row)
                by_id[row["id"]] = row
            loaded_waves.append(str(payload["wave_id"]))

    # Sanity check: unique IDs & valid tags across the merged catalog
    ids = [row["id"] for row in items]
    dups = {x for x in ids if ids.count(x) > 1}
    if dups:
        raise RuntimeError(f"Duplicate item IDs in registry: {sorted(dups)}")
    for row in items:
        _validate_tags(row["pools"], row["merchant_tags"], row["theme_tags"], f"registry:{row['id']}")

    return {
        "schema_version": 2,
        "srd_pin": "rules/SRD_CC_v5.2.1.pdf",
        "waves": loaded_waves,
        "rarity_base_gp": RARITY_BASE_GP,
        "shader_presets": SHADER_PRESETS,
        "items": items,
    }


def main() -> None:
    out = ROOT / "content/items/registry.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    reg = build_registry()
    out.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    magic_n = sum(1 for r in reg["items"] if r["magic"])
    wave_txt = ", ".join(reg["waves"]) if reg["waves"] else "none"
    print(f"Wrote {len(reg['items'])} items ({magic_n} magic, {len(reg['items']) - magic_n} mundane; waves=[{wave_txt}]) to {out}")


if __name__ == "__main__":
    main()
