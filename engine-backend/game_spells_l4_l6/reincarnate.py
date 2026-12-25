"""Reincarnate (Level 5 Necromancy, Druid) — fail-closed combat guard (1-hour cast).

Canonical source: Spell Descriptions -> Reincarnate (p. 158) and Longer Casting Times
(p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit
from srd.spells_l4_l6.reincarnate import REINCARNATE_DISABLED_REASON


def _reject_reincarnate_in_combat(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> GameState:
    del session, caster, ability, targets
    raise ValueError(REINCARNATE_DISABLED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:reincarnate",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("reincarnate",),
        match=lambda ability: ability.id == "reincarnate",
        resolve=_reject_reincarnate_in_combat,
    ),
)
