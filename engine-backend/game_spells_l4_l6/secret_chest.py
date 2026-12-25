"""Secret Chest (Level 4 Conjuration, Wizard) — fail-closed combat registry entry.

Canonical source: Spell Descriptions -> Secret Chest (p. 160),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit
from srd.spells_l4_l6.secret_chest import SPELL_ID

SECRET_CHEST_COMBAT_RESTRICTED_REASON = (
    "Secret Chest is an exploration/world spell — cast outside combat to hide or recall your chest."
)


def _reject_secret_chest_in_combat(
    session: Any, caster: Unit, ability: Any, targets: list[Unit]
) -> GameState:
    raise ValueError(SECRET_CHEST_COMBAT_RESTRICTED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:secret_chest",
        phase="mixin",
        order=235,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
        match=lambda ability: ability.id == SPELL_ID,
        resolve=_reject_secret_chest_in_combat,
    ),
)
