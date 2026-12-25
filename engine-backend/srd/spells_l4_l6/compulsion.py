"""Compulsion (Level 4 Enchantment, Bard) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions -> Compulsion (p. 117),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

import math
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

COMPULSION_DIRECTIONS: tuple[tuple[str, str, tuple[int, int]], ...] = (
    ("north", "North", (0, -1)),
    ("northeast", "Northeast", (1, -1)),
    ("east", "East", (1, 0)),
    ("southeast", "Southeast", (1, 1)),
    ("south", "South", (0, 1)),
    ("southwest", "Southwest", (-1, 1)),
    ("west", "West", (-1, 0)),
    ("northwest", "Northwest", (-1, -1)),
)

DIRECTION_VECTORS: dict[str, tuple[float, float]] = {
    key: (dx / math.hypot(dx, dy), dy / math.hypot(dx, dy))
    for key, _label, (dx, dy) in COMPULSION_DIRECTIONS
}

DIRECTION_LABELS: dict[str, str] = {key: label for key, label, _vec in COMPULSION_DIRECTIONS}

SPELL_SPEC = SpellSpec(
    id="compulsion",
    name="Compulsion",
    level=4,
    school="enchantment",
    srd_page=117,
    casting_time="Action",
    range_feet=30,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=10,
    save_ability="WIS",
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=False,
    combat_mode="multi_save_control",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "compulsion": {
        "name": "Compulsion",
        "level": 4,
        "school": "enchantment",
        "classes": ["bard"],
    },
}

FOLLOWUP_IDS: frozenset[str] = frozenset({"compulsion_direct"})
CHOICE_IDS: frozenset[str] = frozenset({"compulsion_direct"})


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Compulsion and its Bonus Action direction follow-up."""
    abilities["compulsion"] = definition(
        id="compulsion",
        label="Compulsion",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=10,
        range_feet=30,
        touch=False,
        max_targets=12,
        target_filter="creature",
        multi_confirm=True,
        icon="compulsion",
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description=(
            "Action. Concentration, 1 min. Choose creatures you can see within 30 ft "
            "(WIS save or Charmed). Use a Bonus Action to designate a horizontal "
            "direction; each Charmed target uses as much movement as possible along "
            "the safest route on its next turn, then repeats the save."
        ),
    )
    abilities["compulsion_direct"] = definition(
        id="compulsion_direct",
        label="Compulsion: Direct",
        kind="spell",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="compulsion",
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        description=(
            "Bonus Action. While concentrating on Compulsion, designate a horizontal "
            "direction for Charmed targets to move toward on their next turn."
        ),
    )


def granted_followups(unit: Any) -> tuple[str, ...]:
    if getattr(unit, "concentrating_ability", None) == "compulsion":
        return ("compulsion_direct",)
    return ()
