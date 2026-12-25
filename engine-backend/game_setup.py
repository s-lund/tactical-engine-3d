"""Shared sandbox unit construction, independent of session ownership. See NOTICE."""
from __future__ import annotations
from combat import apply_kind_stats
from models import Unit, UnitKind, Vec3, Facing

TREE_PINE_TILE = (10, 10)


def _hero(
    unit_id: str,
    name: str,
    kind: UnitKind,
    start: tuple[int, int],
    facing: Facing,
    *,
    class_kit: str = "",
) -> Unit:
    x, y = start
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=name,
            kind=kind,
            class_kit=class_kit,
            controller="player",
            position=Vec3(x=x, y=y, z=0),
            facing=facing,
        )
    )
