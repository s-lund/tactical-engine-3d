"""Control Water (Level 4 Transmutation — Cleric, Druid, Wizard).

Spell Descriptions -> Control Water, rules/SRD_CC_v5.2.pdf, pp. 119-120.
Adaptation contract: A1 in docs/c5-l4-l6-spell-adaptations.md (scoped to
authored locations, routes, and combat arenas; single backend clock; transient
water changes clear when Concentration ends).
  - Casting Time: Action
  - Range: 300 feet (60 five-foot squares), Cube up to 100 feet on a side
  - Components: V, S, M (a mixture of water and dust)
  - Duration: Concentration, up to 10 minutes (100 rounds)
  - Effects: Flood, Part Water, Redirect Flow, Whirlpool
  - Later turns: Magic action to repeat or switch effect with no second slot.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from models import AreaEffect, Unit
from srd.c5_l4_l6_spells import SpellSpec

CONTROL_WATER_ID = "control_water"
CONTROL_WATER_REPEAT_ID = "control_water_repeat"
CONTROL_WATER_ESCAPE_ID = "control_water_escape"
CONTROL_WATER_DURATION_ROUNDS = 100  # 10 minutes
CONTROL_WATER_RANGE_FEET = 300
CONTROL_WATER_CUBE_MAX_FEET = 100
CONTROL_WATER_FLOOD_RISE_FEET = 20
CONTROL_WATER_CAPSIZE_PERCENT = 25
CONTROL_WATER_WHIRLPOOL_MIN_WIDTH_FEET = 50
CONTROL_WATER_WHIRLPOOL_MIN_DEPTH_FEET = 25
CONTROL_WATER_WHIRLPOOL_PULL_RANGE_SQUARES = 5  # 25 feet
CONTROL_WATER_WHIRLPOOL_PULL_SQUARES = 2  # 10 feet
CONTROL_WATER_WHIRLPOOL_DAMAGE_DICE = (2, 8)  # 2d8 Bludgeoning

CONTROL_WATER_MODES: tuple[str, ...] = (
    "flood",
    "part_water",
    "redirect_flow",
    "whirlpool",
)
CARDINAL_DIRECTIONS: tuple[str, ...] = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
DIRECTION_VECTORS: dict[str, tuple[int, int]] = {
    "N": (0, -1),
    "NE": (1, -1),
    "E": (1, 0),
    "SE": (1, 1),
    "S": (0, 1),
    "SW": (-1, 1),
    "W": (-1, 0),
    "NW": (-1, -1),
}
HUGE_OR_SMALLER_SIZES: frozenset[str] = frozenset({"tiny", "small", "medium", "large", "huge"})
AREA_IDS: frozenset[str] = frozenset({CONTROL_WATER_ID})
CHOICE_IDS: frozenset[str] = frozenset({CONTROL_WATER_ID})
EXPLORATION_IDS: frozenset[str] = frozenset({CONTROL_WATER_ID})

SPELL_SPEC = SpellSpec(
    id=CONTROL_WATER_ID,
    name="Control Water",
    level=4,
    school="transmutation",
    srd_page=119,
    casting_time="Action",
    range_feet=CONTROL_WATER_RANGE_FEET,
    components="V, S, M",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=CONTROL_WATER_DURATION_ROUNDS,
    save_ability="STR",
    damage_dice="2d8",
    damage_type="bludgeoning",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="persistent_area",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    CONTROL_WATER_ID: {
        "name": "Control Water",
        "level": 4,
        "school": "transmutation",
        "classes": ["cleric", "druid", "wizard"],
    },
}


@dataclass
class WaterGeometry:
    """Bounded water geometry for a combat arena or authored exploration site."""

    cells: set[tuple[int, int]] = field(default_factory=set)
    depth_feet: int = 5
    width_feet: int = 20
    flowing: bool = False
    large_body: bool = False
    flow_direction: str = "E"
    vehicles: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "cells": sorted(self.cells),
            "depth_feet": self.depth_feet,
            "width_feet": self.width_feet,
            "flowing": self.flowing,
            "large_body": self.large_body,
            "flow_direction": self.flow_direction,
            "vehicles": [dict(v) for v in self.vehicles],
        }


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build the AbilityDefs for Control Water, its Magic-action repeat, and Whirlpool escape."""
    return {
        CONTROL_WATER_ID: definition(
            id=CONTROL_WATER_ID,
            label="Control Water",
            kind="spell",
            cost="action",
            slot_level=4,
            concentration=True,
            duration_rounds=CONTROL_WATER_DURATION_ROUNDS,
            range_feet=CONTROL_WATER_RANGE_FEET,
            touch=False,
            max_targets=0,
            target_filter="area",
            multi_confirm=False,
            icon=CONTROL_WATER_ID,
            delivery="buff",
            requires_los=True,
            save_ability="STR",
            description=(
                "Action. Range 300 ft, up to 100-ft Cube, Concentration 10 min. "
                "Control water with Flood, Part Water, Redirect Flow, or Whirlpool; "
                "use a Magic action on later turns to repeat or switch effects."
            ),
        ),
        CONTROL_WATER_REPEAT_ID: definition(
            id=CONTROL_WATER_REPEAT_ID,
            label="Control Water (Repeat/Switch)",
            kind="spell",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=CONTROL_WATER_RANGE_FEET,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=CONTROL_WATER_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Magic action (no slot). Repeat or switch your active Control Water "
                "effect (Flood, Part Water, Redirect Flow, or Whirlpool)."
            ),
        ),
        CONTROL_WATER_ESCAPE_ID: definition(
            id=CONTROL_WATER_ESCAPE_ID,
            label="Swim Out of Whirlpool",
            kind="spell",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=CONTROL_WATER_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Action. Make a Strength (Athletics) check against the caster's "
                "spell save DC to pull away from a Control Water whirlpool."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Control Water and its follow-ups into the central ability catalog."""
    abilities.update(build_ability_defs(definition))


def _default_ability_defs() -> tuple[Any, ...]:
    from srd.abilities import AbilityDef

    return tuple(build_ability_defs(AbilityDef).values())


def __getattr__(name: str) -> Any:
    if name == "ABILITY_DEFS":
        defs = _default_ability_defs()
        globals()["ABILITY_DEFS"] = defs
        return defs
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def validate_control_water_mode(
    mode: str,
    geometry: WaterGeometry,
    *,
    direction: str | None = None,
) -> str:
    """Validate that `mode` is legal for `geometry` per SRD 5.2 pp. 119-120."""
    normalized = mode.strip().lower()
    if normalized not in CONTROL_WATER_MODES:
        raise ValueError(
            f"Control Water mode must be one of {CONTROL_WATER_MODES}, got {mode!r}."
        )
    if not geometry.cells:
        raise ValueError("Control Water requires freestanding or flowing water in the target area.")
    if normalized == "redirect_flow":
        if not geometry.flowing:
            raise ValueError("Redirect Flow requires flowing water in the target area.")
        if direction is not None and direction.upper() not in CARDINAL_DIRECTIONS:
            raise ValueError(f"Invalid flow direction {direction!r}; expected one of {CARDINAL_DIRECTIONS}.")
    elif normalized == "whirlpool":
        if (
            geometry.width_feet < CONTROL_WATER_WHIRLPOOL_MIN_WIDTH_FEET
            or geometry.depth_feet < CONTROL_WATER_WHIRLPOOL_MIN_DEPTH_FEET
        ):
            raise ValueError(
                "Whirlpool requires a body of water at least 50 feet square and 25 feet deep."
            )
    return normalized


def active_control_water_area(caster: Unit) -> AreaEffect | None:
    """Return the caster's active Control Water AreaEffect, if concentrating."""
    if caster.hp <= 0 or caster.dead:
        return None
    if caster.concentrating_ability != CONTROL_WATER_ID:
        return None
    for area in caster.area_effects:
        if area.ability_id == CONTROL_WATER_ID:
            return area
    return None


def granted_followups(unit: Unit) -> tuple[str, ...]:
    """Surface the later-turn Magic action and the whirlpool escape while they apply."""
    found = []
    if active_control_water_area(unit) is not None:
        found.append(CONTROL_WATER_REPEAT_ID)
    if "whirlpool_trapped" in unit.conditions:
        found.append(CONTROL_WATER_ESCAPE_ID)
    return tuple(found)


def water_cube_cells(cells: set[tuple[int, int]], aim: tuple[int, int]) -> list[tuple[int, int]]:
    """Water inside a Cube up to 100 feet (20 squares) on a side around `aim`."""
    half = CONTROL_WATER_CUBE_MAX_FEET // 10
    return sorted((x, y) for x, y in cells
                  if -half <= x - aim[0] < half and -half <= y - aim[1] < half)


def apply_mode_meta(area: AreaEffect, mode: str) -> None:
    """Set the terrain flags shared by combat casts and effects carried from exploration."""
    area.meta["mode"] = mode
    area.meta["water_level_delta_feet"] = CONTROL_WATER_FLOOD_RISE_FEET if mode == "flood" else 0
    area.meta["difficult_terrain"] = mode in {"flood", "whirlpool"}
    area.meta["trench_dry"] = mode == "part_water"
    area.meta["wave_active"] = False


def control_water_movement_modifiers(
    areas: list[AreaEffect],
) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    """Return `(extra_difficult_cells, parted_dry_cells)` from active Control Water areas."""
    difficult: set[tuple[int, int]] = set()
    parted_dry: set[tuple[int, int]] = set()
    for area in areas:
        if area.ability_id != CONTROL_WATER_ID:
            continue
        mode = area.meta.get("mode")
        cells = {(t.x, t.y) for t in area.tiles}
        if mode in {"flood", "whirlpool"}:
            difficult.update(cells)
        elif mode == "part_water":
            parted_dry.update(cells)
    return difficult, parted_dry
