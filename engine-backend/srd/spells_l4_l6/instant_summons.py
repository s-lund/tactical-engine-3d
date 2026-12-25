"""Instant Summons (Level 6 Conjuration Ritual, Wizard) — pure SRD 5.2 spec & helpers (TKT-104).

Canonical source: Spell Descriptions -> Instant Summons (p. 143),
Spellcasting -> Rituals (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptation contracts A1 + A4 in docs/c5-l4-l6-spell-adaptations.md;
attribution in repo-root NOTICE.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

INSTANT_SUMMONS_ID = "instant_summons"
INSTANT_SUMMONS_SAPPHIRE_MIN_GP = 1000
INSTANT_SUMMONS_MAX_WEIGHT_LB = 10.0
INSTANT_SUMMONS_MAX_DIMENSION_FT = 6.0
INSTANT_SUMMONS_PAID_ROUNDS = 10  # 1 minute
INSTANT_SUMMONS_RITUAL_ROUNDS = 110  # 1 minute + 10 minutes (Ritual, SRD 5.2 p. 105)

SPELL_SPEC = SpellSpec(
    id=INSTANT_SUMMONS_ID,
    name="Instant Summons",
    level=6,
    school="conjuration",
    srd_page=143,
    casting_time="1 minute or Ritual",
    range_feet=5,
    components="V, S, M",
    material_cost_gp=INSTANT_SUMMONS_SAPPHIRE_MIN_GP,
    material_consumed=False,  # Consumed when crushed on recall, not on initial cast
    concentration=False,
    duration_rounds=0,  # Until dispelled
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="exploration_only",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    INSTANT_SUMMONS_ID: {
        "name": "Instant Summons",
        "level": 6,
        "school": "conjuration",
        "classes": ["wizard"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({INSTANT_SUMMONS_ID})
ICON_IDS: frozenset[str] = frozenset({INSTANT_SUMMONS_ID})
SAPPHIRE_ITEM_ID = "sapphire_1000gp"


@dataclass(frozen=True)
class ItemValidation:
    valid: bool
    reason: str | None = None
    message: str = ""


def validate_instant_summons_item(
    item_id: str | None,
    *,
    weight_lb: float,
    longest_dimension_ft: float,
    sapphire_id: str | None = None,
    bound_sapphires: set[str] | frozenset[str] = frozenset(),
) -> ItemValidation:
    """Validate item weight (<=10 lb), longest dimension (<=6 ft), and unique sapphire (SRD 5.2 p. 143)."""
    if not item_id or not str(item_id).strip():
        return ItemValidation(False, "missing_item", "Instant Summons requires a specific touched object.")
    if float(weight_lb) < 0 or float(longest_dimension_ft) < 0:
        return ItemValidation(False, "invalid_measure", "Object weight and dimension must be nonnegative.")
    if float(weight_lb) > INSTANT_SUMMONS_MAX_WEIGHT_LB:
        return ItemValidation(
            False,
            "too_heavy",
            f"Object weighs {weight_lb} lb, exceeding Instant Summons' {INSTANT_SUMMONS_MAX_WEIGHT_LB:g}-pound limit.",
        )
    if float(longest_dimension_ft) > INSTANT_SUMMONS_MAX_DIMENSION_FT:
        return ItemValidation(
            False,
            "too_large",
            f"Object is {longest_dimension_ft} ft long, exceeding Instant Summons' {INSTANT_SUMMONS_MAX_DIMENSION_FT:g}-foot limit.",
        )
    if sapphire_id is not None:
        sid = str(sapphire_id).strip()
        if not sid:
            return ItemValidation(False, "missing_sapphire", "Instant Summons requires a 1,000+ GP sapphire.")
        if sid in bound_sapphires:
            return ItemValidation(
                False,
                "duplicate_sapphire",
                f"Sapphire {sid!r} is already bound; each casting of Instant Summons requires a different sapphire.",
            )
    return ItemValidation(True)


def can_cast_instant_summons_ritual(unit: Any) -> bool:
    """SRD 5.2 p. 105 & p. 143: Wizard with Instant Summons prepared, granted, or in spellbook."""
    kit = str(getattr(unit, "class_kit", "") or "").strip().lower()
    if kit != "wizard":
        return False
    if INSTANT_SUMMONS_ID in (getattr(unit, "granted_abilities", None) or ()):
        return True
    sel = getattr(unit, "spell_selection", None)
    if sel is None:
        return False
    if INSTANT_SUMMONS_ID in (getattr(sel, "prepared", None) or ()):
        return True
    return INSTANT_SUMMONS_ID in (getattr(sel, "spellbook", None) or ())


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Instant Summons in the shared ability catalog (combat-restricted 1-minute/Ritual cast)."""
    abilities[INSTANT_SUMMONS_ID] = definition(
        id=INSTANT_SUMMONS_ID,
        label="Instant Summons",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=INSTANT_SUMMONS_ID,
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        disabled_reason=(
            "Instant Summons takes 1 minute (or 11 minutes as a Ritual) to cast and can only be cast during exploration."
        ),
        description=(
            "1 minute or Ritual (Wizard; SRD 5.2 p. 143). Touch a 1,000+ GP sapphire and an object "
            "weighing <=10 lb and <=6 ft. Later crush the sapphire to recall the object from any distance "
            "or learn who holds it and where."
        ),
    )
