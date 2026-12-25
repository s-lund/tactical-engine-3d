"""Combat runtime resolver for Level 5 Teleportation Circle (`teleportation_circle`, TKT-96).

Canonical rules sources (`rules/SRD_CC_v5.2.pdf`; attribution in repo-root NOTICE):
- Spell Descriptions -> Teleportation Circle, `rules/SRD_CC_v5.2.pdf`, pp. 168-169 (Casting Time: 1 minute)
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105

Fail-closed combat `ResolverEntry` registered in `DEFAULT_ABILITY_REGISTRY` (`phase="mixin"`,
`group="c5_l4_l6"`) so combat ability parity holds and any attempted combat cast rejects
atomically before mutating Actions or spell slots.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit, Vec2
from srd.spells_l4_l6.teleportation_circle import (
    SPELL_ID,
    TELEPORTATION_CIRCLE_DISABLED_REASON,
)

if TYPE_CHECKING:
    from game import GameSession


def resolve_teleportation_circle_combat(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Reject combat casting of Teleportation Circle (1-minute casting time, SRD 5.2 p. 105 & p. 168)."""
    del session, caster, ability, aim
    raise ValueError(TELEPORTATION_CIRCLE_DISABLED_REASON)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_teleportation_circle_combat,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
)
