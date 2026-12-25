"""Declared botanical support geometry, without movement/flight admission.

G1 measured-height grid adaptation; Creature Size and Space, p16,
rules/SRD_CC_v5.2.pdf. The full occupied footprint owns support and distance.
Shared movement, sight, spell-volume and playback consumers are separate.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator

from adventure.candidate import Id
from adventure.candidate_v6 import ArenaGeometry
from models import Unit, Vec2, Vec3


class BotanicalArenaContext(BaseModel):
    """Server-only declared arena context; never another durable state owner."""
    model_config = ConfigDict(extra='forbid', frozen=True)
    encounter_id: Id
    location: Id
    geometry: ArenaGeometry

    @field_validator('geometry')
    @classmethod
    def independent_geometry(cls, value):
        return value.model_copy(deep=True)


def footprint_cells(unit: Unit, origin: Vec2 | Vec3 | None = None) -> set[tuple[int, int]]:
    """Actual whole footprint, with no painted-size or origin-only shortcut."""
    position = origin if origin is not None else unit.position
    if (type(position.x) is not int or type(position.y) is not int
            or min(position.x, position.y) < 0
            or type(unit.footprint_w) is not int or type(unit.footprint_h) is not int
            or min(unit.footprint_w, unit.footprint_h) < 1):
        raise ValueError('botanical_invalid_footprint')
    return {(position.x + dx, position.y + dy)
            for dx in range(unit.footprint_w) for dy in range(unit.footprint_h)}


def stand_height(geometry: ArenaGeometry, unit: Unit,
                 origin: Vec2 | Vec3 | None = None) -> int:
    """Return supported feet only for a complete uniform grounded footprint.

    G0 Fly remains held. An actual airborne state refuses; metadata cannot
    silently project it onto the floor or grant general climbing from heights.
    """
    if unit.flight_altitude_feet != 0 or unit.movement_mode != 'ground':
        raise ValueError('botanical_flight_consumer_not_released')
    supports = {(row.x, row.y): row.height_feet for row in geometry.surfaces}
    blocked = {(row.x, row.y) for row in geometry.blocked_cells}
    if len(supports) != len(geometry.surfaces) or len(blocked) != len(geometry.blocked_cells):
        raise ValueError('botanical_duplicate_surface')
    cells = footprint_cells(unit, origin)
    if cells & blocked or not cells <= supports.keys():
        raise ValueError('botanical_unsupported_footprint')
    heights = {supports[cell] for cell in cells}
    if len(heights) != 1:
        raise ValueError('botanical_mixed_support_height')
    return heights.pop()


def footprint_distance_feet(geometry: ArenaGeometry, a: Unit, b: Unit) -> int:
    """G1: minimum occupied-cell-pair max(5*dx, 5*dy, support difference).

    This extends the reviewed equal-cost grid metric to the measured surfaces.
    It proves distance, not sight, clear path, legal targets or movement.
    """
    vertical = abs(stand_height(geometry, a) - stand_height(geometry, b))
    return min(max(5 * abs(ax - bx), 5 * abs(ay - by), vertical)
               for ax, ay in footprint_cells(a) for bx, by in footprint_cells(b))
