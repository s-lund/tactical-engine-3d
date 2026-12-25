"""Fabricate (Level 4 Transmutation, Wizard) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions → Fabricate (p. 129),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Bounded recipe/item catalog adaptation: docs/c5-l4-l6-spell-adaptations.md (A3, A4).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from srd.c5_l4_l6_spells import SpellSpec

MaterialClass = Literal["non_mineral", "mineral"]
QualityTier = Literal["poor", "standard", "fine"]

FABRICATE_RANGE_FEET = 120
FABRICATE_CASTING_ROUNDS = 100  # 10 minutes (10 rounds/minute)
MAX_NON_MINERAL_CUBES = 8  # Large or smaller: 10-ft Cube or eight connected 5-ft Cubes
MAX_MINERAL_CUBES = 1  # Metal, stone, or mineral: Medium or smaller (5-ft Cube)

VALID_QUALITIES: frozenset[str] = frozenset({"poor", "standard", "fine"})
MINERAL_MATERIALS: frozenset[str] = frozenset({"metal", "stone", "mineral", "iron", "steel"})


@dataclass(frozen=True)
class FabricateRecipe:
    """One bounded raw-material → usable-object conversion for Fabricate (SRD p. 129)."""

    id: str
    label: str
    input_item_id: str
    input_label: str
    input_qty: int
    material: str
    material_class: MaterialClass
    cubes_5ft: int
    size: Literal["small", "medium", "large"]
    output_item_id: str
    output_name: str
    output_qty: int = 1
    requires_high_skill: bool = False
    required_tool: str | None = None
    is_creature: bool = False
    is_magic_item: bool = False


FABRICATE_RECIPES: dict[str, FabricateRecipe] = {
    "hempen_rope": FabricateRecipe(
        id="hempen_rope",
        label="Hempen Rope (50 ft) from Raw Hemp",
        input_item_id="raw_hemp",
        input_label="Raw Hemp",
        input_qty=1,
        material="hemp",
        material_class="non_mineral",
        cubes_5ft=1,
        size="small",
        output_item_id="rope",
        output_name="Hempen Rope (50 ft)",
        output_qty=1,
    ),
    "travelers_clothes": FabricateRecipe(
        id="travelers_clothes",
        label="Traveler's Clothes from Raw Wool",
        input_item_id="raw_wool",
        input_label="Raw Wool",
        input_qty=1,
        material="wool",
        material_class="non_mineral",
        cubes_5ft=1,
        size="small",
        output_item_id="travelers_clothes",
        output_name="Traveler's Clothes",
        output_qty=1,
    ),
    "torches_bundle": FabricateRecipe(
        id="torches_bundle",
        label="Torches (×4) from Timber",
        input_item_id="raw_timber",
        input_label="Raw Timber",
        input_qty=1,
        material="wood",
        material_class="non_mineral",
        cubes_5ft=1,
        size="small",
        output_item_id="torch",
        output_name="Torch",
        output_qty=4,
    ),
    "wooden_bridge": FabricateRecipe(
        id="wooden_bridge",
        label="Wooden Bridge (10-ft span) from Timber",
        input_item_id="raw_timber",
        input_label="Raw Timber",
        input_qty=2,
        material="wood",
        material_class="non_mineral",
        cubes_5ft=8,
        size="large",
        output_item_id="wooden_bridge",
        output_name="Wooden Bridge",
        output_qty=1,
    ),
    "stone_barricade": FabricateRecipe(
        id="stone_barricade",
        label="Stone Barricade (5-ft block) from Raw Stone",
        input_item_id="raw_stone",
        input_label="Raw Stone",
        input_qty=1,
        material="stone",
        material_class="mineral",
        cubes_5ft=1,
        size="medium",
        output_item_id="stone_barricade",
        output_name="Stone Barricade",
        output_qty=1,
    ),
    "wooden_shield": FabricateRecipe(
        id="wooden_shield",
        label="Shield from Timber (Carpenter's Tools)",
        input_item_id="raw_timber",
        input_label="Raw Timber",
        input_qty=1,
        material="wood",
        material_class="non_mineral",
        cubes_5ft=1,
        size="medium",
        output_item_id="shield",
        output_name="Shield",
        output_qty=1,
        requires_high_skill=True,
        required_tool="carpenters_tools",
    ),
    "leather_armor": FabricateRecipe(
        id="leather_armor",
        label="Leather Armor from Raw Hide (Leatherworker's Tools)",
        input_item_id="raw_hide",
        input_label="Raw Hide",
        input_qty=2,
        material="leather",
        material_class="non_mineral",
        cubes_5ft=1,
        size="medium",
        output_item_id="leather_armor",
        output_name="Leather Armor",
        output_qty=1,
        requires_high_skill=True,
        required_tool="leatherworkers_tools",
    ),
    "iron_dagger": FabricateRecipe(
        id="iron_dagger",
        label="Dagger from Iron Ingot (Smith's Tools)",
        input_item_id="raw_iron_ingot",
        input_label="Iron Ingot",
        input_qty=1,
        material="metal",
        material_class="mineral",
        cubes_5ft=1,
        size="small",
        output_item_id="dagger",
        output_name="Dagger",
        output_qty=1,
        requires_high_skill=True,
        required_tool="smiths_tools",
    ),
    "iron_longsword": FabricateRecipe(
        id="iron_longsword",
        label="Longsword from Iron Ingots (Smith's Tools)",
        input_item_id="raw_iron_ingot",
        input_label="Iron Ingot",
        input_qty=2,
        material="metal",
        material_class="mineral",
        cubes_5ft=1,
        size="medium",
        output_item_id="longsword",
        output_name="Longsword",
        output_qty=1,
        requires_high_skill=True,
        required_tool="smiths_tools",
    ),
    "chain_shirt": FabricateRecipe(
        id="chain_shirt",
        label="Chain Shirt from Iron Ingots (Smith's Tools)",
        input_item_id="raw_iron_ingot",
        input_label="Iron Ingot",
        input_qty=3,
        material="metal",
        material_class="mineral",
        cubes_5ft=1,
        size="medium",
        output_item_id="chain_shirt",
        output_name="Chain Shirt",
        output_qty=1,
        requires_high_skill=True,
        required_tool="smiths_tools",
    ),
}


def validate_fabricate_constraints(
    recipe: FabricateRecipe,
    *,
    caster_tools: set[str] | list[str] | tuple[str, ...],
    available_qty: int,
    input_material: str | None = None,
    cubes_5ft: int | None = None,
    distance_feet: int = 5,
    can_see_material: bool = True,
    caster_blinded: bool = False,
    quality: str = "standard",
    is_creature: bool | None = None,
    is_magic_item: bool | None = None,
) -> str | None:
    """Return an English refusal string if Fabricate constraints fail, or None if legal.

    Spell Descriptions → Fabricate, rules/SRD_CC_v5.2.pdf p. 129.
    """
    if caster_blinded or not can_see_material:
        return "You must be able to see the raw materials to cast Fabricate."
    if distance_feet > FABRICATE_RANGE_FEET or distance_feet < 0:
        return f"Raw materials must be within {FABRICATE_RANGE_FEET} feet."
    if recipe.is_creature if is_creature is None else is_creature:
        return "Fabricate cannot create creatures."
    if recipe.is_magic_item if is_magic_item is None else is_magic_item:
        return "Fabricate cannot create magic items."
    if quality not in VALID_QUALITIES:
        return "Raw material quality must be poor, standard, or fine."
    mat = recipe.material if input_material is None else input_material
    if mat != recipe.material:
        return f"Fabricate requires {recipe.material} raw materials for {recipe.output_name}."
    vol = recipe.cubes_5ft if cubes_5ft is None else cubes_5ft
    is_mineral = recipe.material_class == "mineral" or mat in MINERAL_MATERIALS
    max_cubes = MAX_MINERAL_CUBES if is_mineral else MAX_NON_MINERAL_CUBES
    if vol < 1 or vol > max_cubes:
        if is_mineral:
            return "Metal, stone, or mineral fabrications cannot exceed Medium size (one 5-foot Cube)."
        return "Fabricated objects cannot exceed Large size (eight connected 5-foot Cubes)."
    if recipe.requires_high_skill:
        if not recipe.required_tool or recipe.required_tool not in set(caster_tools):
            tool_label = (recipe.required_tool or "Artisan's Tools").replace("_", " ").title()
            return f"Requires proficiency with {tool_label} to fabricate {recipe.output_name}."
    if available_qty < recipe.input_qty:
        return f"Requires {recipe.input_qty}× {recipe.input_label} (have {available_qty})."
    return None


SPELL_SPEC = SpellSpec(
    id="fabricate",
    name="Fabricate",
    level=4,
    school="transmutation",
    srd_page=129,
    casting_time="10 minutes",
    range_feet=FABRICATE_RANGE_FEET,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=0,
    save_ability="",
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="restricted",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "fabricate": {
        "name": "Fabricate",
        "level": 4,
        "school": "transmutation",
        "classes": ["wizard"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({"fabricate"})
ICON_IDS: tuple[str, ...] = ("fabricate",)


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Fabricate (combat-restricted 10-minute exploration transmutation)."""
    abilities["fabricate"] = definition(
        id="fabricate",
        label="Fabricate",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=0,
        range_feet=FABRICATE_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="fabricate",
        delivery="buff",
        disabled_reason="Casting time is 10 minutes; cast outside combat.",
        description=(
            "10 minutes. Convert raw materials you can see within 120 ft into a usable "
            "product of the same material (Large / 10-ft Cube max; Medium / 5-ft Cube "
            "for metal, stone, or minerals). High-skill items require Artisan's Tools proficiency."
        ),
    )
