"""Spell Descriptions → Creation, rules/SRD_CC_v5.2.pdf, p. 121; see NOTICE.

Level 5 Illusion (Sorcerer, Wizard)
Casting Time: 1 minute | Range: 30 feet | Components: V, S, M (a paintbrush) | Duration: Special

Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A3 — bounded item catalog).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "creation"
CAST_TIME_ROUNDS: int = 10  # 1 minute = 10 rounds (SRD p. 121)

# Materials table, Spell Descriptions → Creation, rules/SRD_CC_v5.2.pdf, p. 121.
MATERIAL_DURATION_ROUNDS: dict[str, int] = {
    "vegetable_matter": 14400,      # 24 hours
    "stone_or_crystal": 7200,       # 12 hours
    "precious_metals": 600,         # 1 hour
    "gems": 100,                    # 10 minutes
    "adamantine_or_mithral": 10,    # 1 minute
}

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Creation",
    level=5,
    school="illusion",
    srd_page=121,
    casting_time="1 minute",
    range_feet=30,
    components="V, S, M (a paintbrush)",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=0,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="Cube increases by 5 feet per slot above 5",
    exploration_consumer=True,
    combat_mode="utility_noncombat",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Creation",
        "level": 5,
        "school": "illusion",
        "classes": ["sorcerer", "wizard"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


@dataclass(frozen=True, slots=True)
class CreationTemplate:
    """Bounded catalog entry for Creation (A3)."""

    template_id: str
    name: str
    materials: tuple[str, ...]
    cube_feet: int


# Bounded backend object catalog (docs/c5-l4-l6-spell-adaptations.md A3).
CREATION_CATALOG: dict[str, CreationTemplate] = {
    "hemp_rope": CreationTemplate("hemp_rope", "Hemp Rope (50 ft)", ("vegetable_matter",), 5),
    "wooden_plank": CreationTemplate("wooden_plank", "Wooden Plank", ("vegetable_matter",), 5),
    "stone_block": CreationTemplate("stone_block", "Carved Stone Block", ("stone_or_crystal",), 5),
    "silver_key": CreationTemplate("silver_key", "Silver Key", ("precious_metals",), 5),
    "diamond_prism": CreationTemplate("diamond_prism", "Diamond Prism", ("gems",), 5),
    "jeweled_box": CreationTemplate(
        "jeweled_box", "Jeweled Wooden Box", ("vegetable_matter", "gems"), 5
    ),
    "gilded_stone_seal": CreationTemplate(
        "gilded_stone_seal", "Gilded Stone Seal", ("stone_or_crystal", "precious_metals"), 5
    ),
    "mithral_chain": CreationTemplate("mithral_chain", "Mithral Chain", ("adamantine_or_mithral",), 5),
    "stone_bridge_span": CreationTemplate(
        "stone_bridge_span", "10-ft Stone Bridge Span", ("stone_or_crystal",), 10
    ),
    "adamantine_beam": CreationTemplate(
        "adamantine_beam", "10-ft Adamantine Beam", ("adamantine_or_mithral",), 10
    ),
}


def max_cube_feet(slot_level: int) -> int:
    """5-ft Cube at L5, +5 ft per spell slot level above 5 (SRD p. 121)."""
    return 5 + 5 * max(0, int(slot_level) - 5)


def duration_rounds_for_materials(materials: tuple[str, ...] | list[str]) -> int:
    """SRD p. 121: If composed of multiple materials, use the shortest duration."""
    if not materials:
        raise ValueError("Creation requires at least one eligible material.")
    durations: list[int] = []
    for mat in materials:
        if mat not in MATERIAL_DURATION_ROUNDS:
            raise ValueError(f"Unsupported Creation material: {mat}")
        durations.append(MATERIAL_DURATION_ROUNDS[mat])
    return min(durations)


def validate_creation_request(
    template_id: str,
    *,
    slot_level: int,
    seen_forms: set[str] | None = None,
    seen_materials: set[str] | None = None,
) -> tuple[CreationTemplate, int]:
    """Validate bounded catalog entry, Cube size for slot rank, and caster familiarity."""
    if template_id not in CREATION_CATALOG:
        raise ValueError(f"Unknown Creation template: {template_id}")
    tpl = CREATION_CATALOG[template_id]
    limit = max_cube_feet(slot_level)
    if tpl.cube_feet > limit:
        raise ValueError(
            f"{tpl.name} requires a {tpl.cube_feet}-foot Cube (slot level {slot_level} allows up to {limit} ft)."
        )
    if seen_forms is not None and template_id not in seen_forms:
        raise ValueError(f"Caster has not seen the form '{tpl.name}' (SRD p. 121 familiarity).")
    if seen_materials is not None:
        missing = [m for m in tpl.materials if m not in seen_materials]
        if missing:
            raise ValueError(
                f"Caster has not seen required material(s): {', '.join(missing)} (SRD p. 121)."
            )
    return tpl, duration_rounds_for_materials(tpl.materials)


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Creation in the spell ability catalog (combat-restricted by 1-minute cast time)."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Creation",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        disabled_reason="1-minute casting time — cast outside combat during exploration.",
        description=(
            "1 minute. 30 ft, Special duration (vegetable 24h, stone/crystal 12h, precious metals "
            "1h, gems 10 min, adamantine/mithral 1 min; shortest for mixed materials). Create a "
            "nonliving object up to a 5-ft Cube (+5 ft per slot above 5) of a form and material "
            "you have seen. Using it as another spell's Material component causes that spell to fail."
        ),
    )
