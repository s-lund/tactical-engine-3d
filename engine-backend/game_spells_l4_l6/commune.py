"""Commune (Level 5 Divination Ritual, Cleric) — fail-closed combat guard (1-min cast).

Canonical source: Spell Descriptions -> Commune (p. 116) and Longer Casting Times
(p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit

COMMUNE_COMBAT_RESTRICTED_REASON = "Casting time is 1 minute; cast outside combat."


def _reject_commune_in_combat(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> GameState:
    del session, caster, ability, targets
    raise ValueError(COMMUNE_COMBAT_RESTRICTED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:commune",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("commune",),
        match=lambda ability: ability.id == "commune",
        resolve=_reject_commune_in_combat,
    ),
)
