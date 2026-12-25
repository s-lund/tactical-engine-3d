"""Passwall (Level 5 Transmutation — Wizard).

Spell Descriptions -> Passwall, rules/SRD_CC_v5.2.pdf, p. 151.
Adaptation contract A1 in docs/c5-l4-l6-spell-adaptations.md:
  - Casting Time: Action
  - Range: 30 feet (6 squares)
  - Components: V, S, M (a pinch of sesame seeds)
  - Duration: 1 hour (600 rounds, non-Concentration)
  - Supported surfaces: wood, plaster, or stone (rejects metal, force, creatures, empty air).
  - Dimensions: up to 5 ft wide, 8 ft tall, 20 ft deep (no structural instability).
  - Expiry: safely ejects any creatures/objects inside the passage to the nearest
    unoccupied space to the cast surface (0 damage) and restores original obstruction.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

PASSWALL_ID = "passwall"
PASSWALL_DURATION_ROUNDS = 600  # 1 hour
PASSWALL_RANGE_FEET = 30
PASSWALL_RANGE_SQUARES = 6
PASSWALL_MAX_WIDTH_FEET = 5
PASSWALL_MAX_HEIGHT_FEET = 8
PASSWALL_MAX_DEPTH_FEET = 20

PASSWALL_ALLOWED_SURFACES: frozenset[str] = frozenset({"wood", "plaster", "stone"})
ELIGIBLE_PASSWALL_SCENERY_KINDS: frozenset[str] = frozenset({
    "cracked_menhir",
    "mossy_cobble",
    "huge_boulder",
    "oak_tree",
    "birch_tree",
    "pine_tree",
})

SPELL_SPEC = SpellSpec(
    id=PASSWALL_ID,
    name="Passwall",
    level=5,
    school="transmutation",
    srd_page=151,
    casting_time="Action",
    range_feet=PASSWALL_RANGE_FEET,
    components="V, S, M",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=PASSWALL_DURATION_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="temporary_passage",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    PASSWALL_ID: {
        "name": "Passwall",
        "level": 5,
        "school": "transmutation",
        "classes": ["wizard"],
    },
}

AREA_IDS: tuple[str, ...] = (PASSWALL_ID,)
EXPLORATION_IDS: tuple[str, ...] = (PASSWALL_ID,)


@dataclass(frozen=True)
class PasswallSurface:
    """Bounded surface descriptor for Passwall validation."""

    target_id: str
    material: str = "stone"
    x: int = 0
    y: int = 0
    width_feet: int = 5
    height_feet: int = 8
    depth_feet: int = 5
    is_creature: bool = False
    is_force: bool = False


@dataclass
class PasswallPassage:
    """Active 1-hour Passwall passage state persisted across save/reload (A1)."""

    passage_id: str
    caster_id: str
    location_id: str
    surface_origin: tuple[int, int]
    entry_safe_cell: tuple[int, int]
    cells: list[tuple[int, int]] = field(default_factory=list)
    material: str = "stone"
    width_feet: int = 5
    height_feet: int = 8
    depth_feet: int = 5
    rounds_left: int = PASSWALL_DURATION_ROUNDS
    removed_scenery: list[dict[str, Any]] = field(default_factory=list)
    removed_walls: list[list[int]] = field(default_factory=list)
    occupant_ids: list[str] = field(default_factory=list)
    creates_instability: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "spell": PASSWALL_ID,
            "passage_id": self.passage_id,
            "caster_id": self.caster_id,
            "location_id": self.location_id,
            "surface_origin": list(self.surface_origin),
            "entry_safe_cell": list(self.entry_safe_cell),
            "cells": [list(c) for c in self.cells],
            "material": self.material,
            "width_feet": self.width_feet,
            "height_feet": self.height_feet,
            "depth_feet": self.depth_feet,
            "rounds_left": self.rounds_left,
            "removed_scenery": [dict(s) for s in self.removed_scenery],
            "removed_walls": [list(w) for w in self.removed_walls],
            "occupant_ids": list(self.occupant_ids),
            "creates_instability": False,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> PasswallPassage:
        return cls(
            passage_id=str(raw["passage_id"]),
            caster_id=str(raw["caster_id"]),
            location_id=str(raw["location_id"]),
            surface_origin=(int(raw["surface_origin"][0]), int(raw["surface_origin"][1])),
            entry_safe_cell=(int(raw["entry_safe_cell"][0]), int(raw["entry_safe_cell"][1])),
            cells=[(int(c[0]), int(c[1])) for c in raw.get("cells", [])],
            material=str(raw.get("material", "stone")),
            width_feet=int(raw.get("width_feet", 5)),
            height_feet=int(raw.get("height_feet", 8)),
            depth_feet=int(raw.get("depth_feet", 5)),
            rounds_left=int(raw.get("rounds_left", PASSWALL_DURATION_ROUNDS)),
            removed_scenery=[dict(s) for s in raw.get("removed_scenery", [])],
            removed_walls=[[int(w[0]), int(w[1])] for w in raw.get("removed_walls", [])],
            occupant_ids=[str(o) for o in raw.get("occupant_ids", [])],
            creates_instability=False,
        )


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build the AbilityDef for Passwall."""
    return {
        PASSWALL_ID: definition(
            id=PASSWALL_ID,
            label="Passwall",
            kind="spell",
            cost="action",
            slot_level=5,
            concentration=False,
            duration_rounds=PASSWALL_DURATION_ROUNDS,
            range_feet=PASSWALL_RANGE_FEET,
            touch=False,
            max_targets=0,
            target_filter="area",
            multi_confirm=False,
            icon=PASSWALL_ID,
            delivery="buff",
            requires_los=True,
            description=(
                "Action. Range 30 ft, 1 hour (no Concentration). Open a traversable "
                "passage (up to 5 ft wide, 8 ft tall, 20 ft deep) in wood, plaster, or "
                "stone without instability; safely ejects occupants when it closes."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Auto-discovery hook for srd.spells_l4_l6."""
    abilities.update(build_ability_defs(definition))


def validate_passwall_surface(
    surface: PasswallSurface,
    *,
    width_feet: int | None = None,
    height_feet: int | None = None,
    depth_feet: int | None = None,
) -> tuple[int, int, int]:
    """Validate SRD 5.2 p. 151 surface material and passage dimensions."""
    if surface.is_creature:
        raise ValueError("Passwall cannot target a creature.")
    if surface.is_force:
        raise ValueError("Passwall cannot open a wall of force.")
    mat = (surface.material or "").strip().lower()
    if mat not in PASSWALL_ALLOWED_SURFACES:
        raise ValueError(
            f"Passwall only works on wood, plaster, or stone surfaces; got {surface.material!r}."
        )
    w = surface.width_feet if width_feet is None else int(width_feet)
    h = surface.height_feet if height_feet is None else int(height_feet)
    d = surface.depth_feet if depth_feet is None else int(depth_feet)
    if w <= 0 or w > PASSWALL_MAX_WIDTH_FEET:
        raise ValueError(f"Passwall width must be 1-{PASSWALL_MAX_WIDTH_FEET} feet; got {w}.")
    if h <= 0 or h > PASSWALL_MAX_HEIGHT_FEET:
        raise ValueError(f"Passwall height must be 1-{PASSWALL_MAX_HEIGHT_FEET} feet; got {h}.")
    if d <= 0 or d > PASSWALL_MAX_DEPTH_FEET:
        raise ValueError(f"Passwall depth must be 1-{PASSWALL_MAX_DEPTH_FEET} feet; got {d}.")
    return w, h, d
