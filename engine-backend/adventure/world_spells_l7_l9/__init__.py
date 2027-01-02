"""Exploration-mode consumers for Level 7–9 SRD 5.2 spells.

Covers all 6 longer-casting-time L7–L9 spells (Regenerate, Resurrection,
Antipathy/Sympathy, Tsunami, Foresight, True Resurrection) plus exploration
utility casts of Mind Blank, Glibness, Mass Heal, Power Word Heal, and Wish.

Canonical authority: Spell Descriptions, rules/SRD_CC_v5.2.pdf (pp. 109–175);
verbatim CC-BY-4.0 attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from adventure.world_spells_l7_l9.exploration import (
    EXPLORATION_L7_L9_SPELLS,
    collect_utility_actions,
    dispatch_l7_l9_world_action,
    tick_effects,
)

__all__ = [
    "EXPLORATION_L7_L9_SPELLS",
    "collect_utility_actions",
    "dispatch_l7_l9_world_action",
    "tick_effects",
]
