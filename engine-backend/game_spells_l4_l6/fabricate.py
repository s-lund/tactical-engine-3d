"""Fabricate (Level 4 Transmutation) — fail-closed combat guard (10-min cast).

Canonical source: Spell Descriptions -> Fabricate (p. 129) and
Longer Casting Times (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit

FABRICATE_COMBAT_RESTRICTED_REASON = "Casting time is 10 minutes; cast outside combat."


def _reject_fabricate_in_combat(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> GameState:
    del session, caster, ability, targets
    raise ValueError(FABRICATE_COMBAT_RESTRICTED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:fabricate",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("fabricate",),
        match=lambda ability: ability.id == "fabricate",
        resolve=_reject_fabricate_in_combat,
    ),
)
