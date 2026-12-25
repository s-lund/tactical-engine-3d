"""Combat fail-closed resolver for Find the Path (TKT-100).

Spell Descriptions -> Find the Path, rules/SRD_CC_v5.2.pdf, p. 131:
  - Casting Time: 1 minute (10 rounds) -> cannot be cast as a single combat Action.
  - Registers an explicit fail-closed ResolverEntry in the combat dispatch registry
    so combat parity tests and live CastAction calls reject atomically with zero spend.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit, Vec2
from srd.spells_l4_l6.find_the_path import FIND_THE_PATH_ID

if TYPE_CHECKING:
    from game import GameSession


def resolve_find_the_path_combat(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Fail closed in combat: Find the Path has a 1-minute casting time (SRD 5.2 p. 131)."""
    del session, caster, ability, aim
    raise ValueError(
        "Find the Path takes 1 minute to cast and can only be cast during exploration."
    )


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{FIND_THE_PATH_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == FIND_THE_PATH_ID,
        resolve=resolve_find_the_path_combat,
        group="c5_l4_l6",
        catalog_ids=(FIND_THE_PATH_ID,),
    ),
)
