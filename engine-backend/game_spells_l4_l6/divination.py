"""Divination (Level 4 Divination Ritual) — fail-closed combat guard.

Canonical source: Spell Descriptions -> Divination (p. 125) and
Spellcasting -> Rituals (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit

DIVINATION_COMBAT_RESTRICTED_REASON = (
    "Cast Divination during exploration to consult authored omens "
    "(Action or 10-minute Ritual, 25 GP incense consumed)."
)


def _reject_divination_in_combat(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> GameState:
    del session, caster, ability, targets
    raise ValueError(DIVINATION_COMBAT_RESTRICTED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:divination",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=("divination",),
        match=lambda ability: ability.id == "divination",
        resolve=_reject_divination_in_combat,
    ),
)
