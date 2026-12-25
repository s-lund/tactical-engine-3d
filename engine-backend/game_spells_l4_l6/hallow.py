"""Hallow (Level 5 Abjuration, Cleric) — combat restriction guard (24-hour cast).

Canonical source: Spell Descriptions -> Hallow (p. 138) and Longer Casting Times
(p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit
from srd.spells_l4_l6.hallow import HALLOW_COMBAT_RESTRICTED_REASON


def _reject_hallow_in_combat(session: Any, caster: Unit, ability: Any, targets: list[Unit]) -> GameState:
    raise ValueError(HALLOW_COMBAT_RESTRICTED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:hallow",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("hallow",),
        match=lambda ability: ability.id == "hallow",
        resolve=_reject_hallow_in_combat,
    ),
)
