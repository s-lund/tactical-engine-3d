"""Combat fail-closed resolver for Instant Summons (TKT-104).

Spell Descriptions -> Instant Summons, rules/SRD_CC_v5.2.pdf, p. 143:
  - Casting Time: 1 minute or Ritual -> cannot be cast as a single combat Action.
  - Registers an explicit fail-closed ResolverEntry in the combat dispatch registry
    so combat parity tests and live CastAction calls reject atomically with zero spend.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit, Vec2
from srd.spells_l4_l6.instant_summons import INSTANT_SUMMONS_ID

if TYPE_CHECKING:
    from game import GameSession


def resolve_instant_summons_combat(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Fail closed in combat: Instant Summons has a 1-minute/Ritual casting time (SRD 5.2 p. 143)."""
    del session, caster, ability, aim
    raise ValueError(
        "Instant Summons takes 1 minute (or 11 minutes as a Ritual) to cast and can only be cast during exploration."
    )


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{INSTANT_SUMMONS_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == INSTANT_SUMMONS_ID,
        resolve=resolve_instant_summons_combat,
        group="c5_l4_l6",
        catalog_ids=(INSTANT_SUMMONS_ID,),
    ),
)
