"""Awaken (Level 5 Transmutation, Bard/Druid) — fail-closed combat guard (8-hour cast).

Canonical source: Spell Descriptions -> Awaken (p. 111) and Longer Casting Times
(p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit

AWAKEN_COMBAT_RESTRICTED_REASON = "Casting time is 8 hours; cast outside combat."


def _reject_awaken_in_combat(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> GameState:
    del session, caster, ability, targets
    raise ValueError(AWAKEN_COMBAT_RESTRICTED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:awaken",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("awaken",),
        match=lambda ability: ability.id == "awaken",
        resolve=_reject_awaken_in_combat,
    ),
)
