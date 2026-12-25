"""Combat runtime guard for Private Sanctum (Level 4 Abjuration, Wizard) — TKT-76.

Canonical source: Spell Descriptions -> Private Sanctum (p. 156) & Longer Casting Times (p. 105),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from game_ability_dispatch import ResolverEntry
from models import Unit, Vec2

if TYPE_CHECKING:
    from game import GameSession


def resolve_private_sanctum_combat(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> Any:
    """Fail closed in tactical combat: Private Sanctum has a 10-minute casting time."""
    del session, caster, ability, _targets, aim
    raise ValueError("Private Sanctum has a 10-minute casting time and must be cast outside combat.")


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:private_sanctum",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == "private_sanctum",
        resolve=resolve_private_sanctum_combat,
        group="c5_l4_l6",
        catalog_ids=("private_sanctum",),
    ),
)
