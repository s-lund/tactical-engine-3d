"""Spell Descriptions → Secret Chest, rules/SRD_CC_v5.2.pdf, p. 160; see NOTICE.

Level 4 Conjuration (Wizard)
Casting Time: Action | Range: Touch | Duration: Until dispelled
Components: V, S, M (a chest, 3 ft × 2 ft × 2 ft, worth 5,000+ GP, and a Tiny replica worth 50+ GP)

Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "secret_chest"
RECALL_ACTION_ID: str = "secret_chest_recall"
DISMISS_ACTION_ID: str = "secret_chest_dismiss"

CHEST_MIN_GP: int = 5000
REPLICA_MIN_GP: int = 50
MAX_CAPACITY_CUBIC_FEET: float = 12.0  # 3 ft × 2 ft × 2 ft (SRD p. 160)
SAFE_DAYS: int = 60
DAILY_LOSS_STEP_PERCENT: int = 5
ROUNDS_PER_DAY: int = 14400  # 24 hours × 60 min × 10 rounds/min

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Secret Chest",
    level=4,
    school="conjuration",
    srd_page=160,
    casting_time="Action",
    range_feet=5,
    components="V, S, M (5,000+ GP chest and 50+ GP Tiny replica)",
    material_cost_gp=CHEST_MIN_GP + REPLICA_MIN_GP,
    material_consumed=False,
    concentration=False,
    duration_rounds=0,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="utility_noncombat",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Secret Chest",
        "level": 4,
        "school": "conjuration",
        "classes": ["wizard"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


@dataclass(frozen=True, slots=True)
class ChestComponentPair:
    """Linked 5,000+ GP chest and 50+ GP Tiny replica (SRD p. 160; A4)."""

    chest_id: str
    chest_gp: int
    replica_id: str
    replica_gp: int
    linked: bool = True
    replica_intact: bool = True


@dataclass(frozen=True, slots=True)
class ChestItem:
    """Single uniquely identified nonliving item stored inside a Secret Chest."""

    item_id: str
    name: str
    cubic_feet: float
    living: bool = False


def validate_components(pair: ChestComponentPair) -> None:
    """Enforce SRD p. 160 + A4 linked component values and replica integrity."""
    if not pair.linked or not pair.chest_id or not pair.replica_id:
        raise ValueError("Secret Chest requires a linked chest and matching Tiny replica.")
    if pair.chest_gp < CHEST_MIN_GP:
        raise ValueError(f"Secret Chest requires a chest worth at least {CHEST_MIN_GP:,} GP.")
    if pair.replica_gp < REPLICA_MIN_GP:
        raise ValueError(f"Secret Chest requires a Tiny replica worth at least {REPLICA_MIN_GP} GP.")
    if not pair.replica_intact:
        raise ValueError("The Tiny replica chest is destroyed and cannot anchor Secret Chest.")


def validate_contents(items: list[ChestItem]) -> float:
    """Enforce nonliving material only, unique item identity, and <= 12 cubic feet capacity."""
    seen: set[str] = set()
    total_volume = 0.0
    for item in items:
        if item.living:
            raise ValueError(f"Secret Chest cannot hold living material ({item.name}).")
        if item.cubic_feet <= 0:
            raise ValueError(f"Item {item.name} must have a positive volume.")
        if item.item_id in seen:
            raise ValueError(f"Duplicate item identity cannot be stored twice: {item.item_id}")
        seen.add(item.item_id)
        total_volume += float(item.cubic_feet)
    if total_volume > MAX_CAPACITY_CUBIC_FEET + 1e-9:
        raise ValueError(
            f"Secret Chest capacity exceeded ({total_volume:.2f} > {MAX_CAPACITY_CUBIC_FEET:.0f} cu ft)."
        )
    return total_volume


def cumulative_loss_chance_percent(elapsed_days: int) -> int:
    """SRD p. 160: after 60 days, cumulative 5% chance at the end of each day that the spell ends."""
    if elapsed_days <= SAFE_DAYS:
        return 0
    return min(100, (elapsed_days - SAFE_DAYS) * DAILY_LOSS_STEP_PERCENT)


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Secret Chest in the spell ability catalog."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Secret Chest",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        disabled_reason="Exploration/world spell — cast outside combat to hide or recall your chest.",
        description=(
            "Action. Touch, until dispelled. Hide a 5,000+ GP chest (up to 12 cu ft of nonliving "
            "material) on the Ethereal Plane linked to a 50+ GP Tiny replica. Magic action recalls "
            "or returns it. After 60 days, cumulative 5%/day chance the spell ends."
        ),
    )
