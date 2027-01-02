"""Fail-closed combat resolver for Scrying (10-minute casting time, SRD 5.2 p. 105 & p. 160)."""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit, Vec2
from srd.spells_l4_l6.scrying import SPELL_ID


def resolve_scrying_combat(
    session: Any,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    del session, caster, ability, aim
    raise ValueError(
        "Scrying has a 10-minute casting time and cannot be cast during combat "
        "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
    )


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_scrying_combat,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
)
