"""Hallucinatory Terrain (Level 4 Illusion — Bard, Druid, Warlock, Wizard).

Spell Descriptions -> Hallucinatory Terrain, rules/SRD_CC_v5.2.1.pdf, p. 139.
Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105: Casting Time is 10 minutes,
so combat casting is restricted; exploration casts persist for 24 hours (14400
rounds, non-Concentration) on the single backend world clock and project into
combat arenas without altering physical collision, objects, or legal movement.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from models import Unit
from srd.c5_l4_l6_spells import SpellSpec

HALLUCINATORY_TERRAIN_ID = "hallucinatory_terrain"
HALLUCINATORY_TERRAIN_STUDY_ID = "hallucinatory_terrain_study"
HALLUCINATORY_TERRAIN_DURATION_ROUNDS = 14400  # 24 hours
HALLUCINATORY_TERRAIN_CAST_ROUNDS = 100  # 10 minutes
HALLUCINATORY_TERRAIN_RANGE_FEET = 300
HALLUCINATORY_TERRAIN_CUBE_FEET = 150

#: Explicit backend-supported natural terrain illusion presets (p. 139; no free-form text).
HALLUCINATORY_TERRAIN_PRESETS: dict[str, dict[str, Any]] = {
    "swamp": {
        "label": "Treacherous Swamp",
        "tactile_obvious_on": ("road", "open_field", "meadow"),
    },
    "hill": {
        "label": "Steep Hill",
        "tactile_obvious_on": ("open_field", "road", "pond"),
    },
    "crevasse": {
        "label": "Impassable Crevasse",
        "tactile_obvious_on": ("open_field", "road", "meadow"),
    },
    "grassy_meadow": {
        "label": "Grassy Meadow",
        "tactile_obvious_on": ("pond", "swamp", "gully"),
    },
    "gentle_slope": {
        "label": "Gentle Slope",
        "tactile_obvious_on": ("precipice", "cliff", "gully"),
    },
    "smooth_road": {
        "label": "Wide Smooth Road",
        "tactile_obvious_on": ("gully", "swamp", "pond", "precipice"),
    },
}

NATURAL_TERRAIN_KINDS: frozenset[str] = frozenset({
    "open_field",
    "road",
    "meadow",
    "pond",
    "swamp",
    "hill",
    "precipice",
    "cliff",
    "gully",
    "forest",
    "riverbank",
})

SPELL_SPEC = SpellSpec(
    id=HALLUCINATORY_TERRAIN_ID,
    name="Hallucinatory Terrain",
    level=4,
    school="illusion",
    srd_page=139,
    casting_time="10 minutes",
    range_feet=HALLUCINATORY_TERRAIN_RANGE_FEET,
    components="V, S, M",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=HALLUCINATORY_TERRAIN_DURATION_ROUNDS,
    save_ability="INT",
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="restricted_10m",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    HALLUCINATORY_TERRAIN_ID: {
        "name": "Hallucinatory Terrain",
        "level": 4,
        "school": "illusion",
        "classes": ["bard", "druid", "warlock", "wizard"],
    },
}

EXPLORATION_IDS: tuple[str, ...] = (HALLUCINATORY_TERRAIN_ID,)
FOLLOWUP_IDS: tuple[str, ...] = (HALLUCINATORY_TERRAIN_STUDY_ID,)


@dataclass
class HallucinatoryTerrainEffect:
    """Persistent 24-hour illusory terrain overlay (never alters collision or objects)."""

    caster_id: str
    spell_save_dc: int
    location_id: str
    real_terrain: str
    illusory_preset: str
    cells: list[tuple[int, int]] = field(default_factory=list)
    rounds_left: int = HALLUCINATORY_TERRAIN_DURATION_ROUNDS
    disbelieved_by: list[str] = field(default_factory=list)
    tactile_obvious: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "spell": HALLUCINATORY_TERRAIN_ID,
            "caster_id": self.caster_id,
            "spell_save_dc": self.spell_save_dc,
            "location_id": self.location_id,
            "real_terrain": self.real_terrain,
            "illusory_preset": self.illusory_preset,
            "cells": [list(c) for c in self.cells],
            "rounds_left": self.rounds_left,
            "disbelieved_by": list(self.disbelieved_by),
            "tactile_obvious": self.tactile_obvious,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> HallucinatoryTerrainEffect:
        return cls(
            caster_id=str(raw["caster_id"]),
            spell_save_dc=int(raw["spell_save_dc"]),
            location_id=str(raw["location_id"]),
            real_terrain=str(raw["real_terrain"]),
            illusory_preset=str(raw["illusory_preset"]),
            cells=[(int(c[0]), int(c[1])) for c in raw.get("cells", [])],
            rounds_left=int(raw["rounds_left"]),
            disbelieved_by=[str(u) for u in raw.get("disbelieved_by", [])],
            tactile_obvious=bool(raw.get("tactile_obvious", False)),
        )


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build AbilityDefs for Hallucinatory Terrain (combat-restricted 10m) and Study check."""
    return {
        HALLUCINATORY_TERRAIN_ID: definition(
            id=HALLUCINATORY_TERRAIN_ID,
            label="Hallucinatory Terrain",
            kind="spell",
            cost="action",
            slot_level=4,
            concentration=False,
            duration_rounds=HALLUCINATORY_TERRAIN_DURATION_ROUNDS,
            range_feet=HALLUCINATORY_TERRAIN_RANGE_FEET,
            touch=False,
            max_targets=0,
            target_filter="area",
            multi_confirm=False,
            icon=HALLUCINATORY_TERRAIN_ID,
            delivery="buff",
            requires_los=True,
            disabled_reason=(
                "Casting Time is 10 minutes — cast in exploration "
                "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
            ),
            description=(
                "10 minutes (exploration). 150-ft Cube, 24 hours. Make natural terrain "
                "look, sound, and smell like another natural terrain without altering "
                "physical terrain, structures, equipment, or creatures."
            ),
        ),
        HALLUCINATORY_TERRAIN_STUDY_ID: definition(
            id=HALLUCINATORY_TERRAIN_STUDY_ID,
            label="Study Illusory Terrain",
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
            icon=HALLUCINATORY_TERRAIN_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Study action. Make an Intelligence (Investigation) check against "
                "the caster's spell save DC to discern Hallucinatory Terrain."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Auto-discovery hook for srd.spells_l4_l6."""
    abilities.update(build_ability_defs(definition))


def granted_followups(unit: Unit) -> tuple[str, ...]:
    """Surface Study Illusory Terrain in combat when Hallucinatory Terrain is active."""
    if any(a.ability_id == HALLUCINATORY_TERRAIN_ID for a in unit.area_effects):
        return (HALLUCINATORY_TERRAIN_STUDY_ID,)
    marker = unit.spell_modifiers.get("hallucinatory_terrain_present")
    if isinstance(marker, dict) and marker.get("active"):
        return (HALLUCINATORY_TERRAIN_STUDY_ID,)
    return ()


def validate_hallucinatory_terrain_inputs(real_terrain: str, illusory_preset: str) -> tuple[str, str, bool]:
    """Validate natural terrain & preset; return `(real, preset, tactile_obvious)`."""
    real = real_terrain.strip().lower()
    preset = illusory_preset.strip().lower()
    if real not in NATURAL_TERRAIN_KINDS:
        raise ValueError(
            f"Hallucinatory Terrain only affects natural terrain (not manufactured structures); "
            f"got {real_terrain!r}."
        )
    if preset not in HALLUCINATORY_TERRAIN_PRESETS:
        raise ValueError(
            f"Unknown Hallucinatory Terrain preset {illusory_preset!r}; "
            f"choose from {tuple(HALLUCINATORY_TERRAIN_PRESETS)}."
        )
    obvious = real in HALLUCINATORY_TERRAIN_PRESETS[preset]["tactile_obvious_on"]
    return real, preset, obvious


def perceived_terrain_for(effect: HallucinatoryTerrainEffect, observer: Unit) -> dict[str, Any]:
    """Observer-specific perception of a Hallucinatory Terrain area (p. 139).

    Observers with Truesight, the caster, or creatures who have discerned the
    illusion see a vague image superimposed on the real terrain. Other
    observers perceive the illusory preset. Physical terrain and objects are
    never altered.
    """
    from srd.epic_boons import truesight_range_squares
    discerned = (
        observer.id == effect.caster_id
        or observer.id in effect.disbelieved_by
        or truesight_range_squares(observer) > 0
    )
    if discerned:
        return {
            "perceived": effect.real_terrain,
            "vague_overlay": effect.illusory_preset,
            "discerned": True,
            "real_terrain": effect.real_terrain,
        }
    return {
        "perceived": effect.illusory_preset,
        "vague_overlay": None,
        "discerned": False,
        "real_terrain": effect.real_terrain,
    }
