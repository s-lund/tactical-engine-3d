"""Dream (Level 5 Illusion, Bard/Warlock/Wizard) — fail-closed combat guard (1-min cast).

Canonical source: Spell Descriptions -> Dream (p. 126) and Longer Casting Times
(p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit

DREAM_COMBAT_RESTRICTED_REASON = "Casting time is 1 minute; cast outside combat."


def _reject_dream_in_combat(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> GameState:
    del session, caster, ability, targets
    raise ValueError(DREAM_COMBAT_RESTRICTED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:dream",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("dream",),
        match=lambda ability: ability.id == "dream",
        resolve=_reject_dream_in_combat,
    ),
)
