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
    combat_mode="utility_action",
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
FOLLOWUP_IDS: frozenset[str] = frozenset({RECALL_ACTION_ID, DISMISS_ACTION_ID})
AREA_IDS: frozenset[str] = frozenset({RECALL_ACTION_ID})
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


def has_valid_components(unit: Any) -> bool:
    """Return True when `unit` carries a valid linked 5,000+ GP chest and intact 50+ GP Tiny replica."""
    mods = getattr(unit, "spell_modifiers", None)
    if not isinstance(mods, dict):
        return False
    raw = mods.get("secret_chest_components")
    if not isinstance(raw, dict):
        return False
    try:
        validate_components(
            ChestComponentPair(
                chest_id=str(raw.get("chest_id", "")),
                chest_gp=int(raw.get("chest_gp", 0)),
                replica_id=str(raw.get("replica_id", "")),
                replica_gp=int(raw.get("replica_gp", 0)),
                linked=bool(raw.get("linked", False)),
                replica_intact=bool(raw.get("replica_intact", False)),
            )
        )
        return True
    except (TypeError, ValueError):
        return False


def granted_followups(unit: Any) -> tuple[str, ...]:
    """Expose Magic-action Recall or Dismiss while an active Secret Chest has an intact Tiny replica."""
    mods = getattr(unit, "spell_modifiers", None)
    if not isinstance(mods, dict):
        return ()
    chest = mods.get(SPELL_ID)
    if not isinstance(chest, dict) or not chest.get("active") or not chest.get("replica_intact", False):
        return ()
    if chest.get("state") == "ethereal":
        return (RECALL_ACTION_ID,)
    if chest.get("state") == "recalled":
        return (DISMISS_ACTION_ID,)
    return ()


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Secret Chest and its Magic-action Recall/Dismiss follow-ups in the ability catalog."""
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
        description=(
            "Action. Touch, until dispelled (SRD 5.2 p. 160). Hide a linked 5,000+ GP chest "
            "(up to 12 cu ft of nonliving material) on the Ethereal Plane using a 50+ GP Tiny "
            "replica. Take a Magic action to recall or return it. After 60 days, cumulative "
            "5%/day chance the spell ends."
        ),
    )
    abilities[RECALL_ACTION_ID] = definition(
        id=RECALL_ACTION_ID,
        label="Recall Secret Chest",
        kind="spell",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        description=(
            "Magic action (SRD 5.2 p. 160). Touch your intact Tiny replica to recall your "
            "hidden Secret Chest to an unoccupied ground space within 5 feet."
        ),
    )
    abilities[DISMISS_ACTION_ID] = definition(
        id=DISMISS_ACTION_ID,
        label="Dismiss Secret Chest",
        kind="spell",
        cost="action",
        slot_level=0,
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
        requires_seen=False,
        description=(
            "Magic action (SRD 5.2 p. 160). Touch your recalled Secret Chest and intact Tiny "
            "replica to return the chest to the Ethereal Plane."
        ),
    )
