"""Seeming (Level 5 Illusion — Bard, Sorcerer, Wizard).

Spell Descriptions -> Seeming, rules/SRD_CC_v5.2.pdf, pp. 160-161.
Illusion precedent (docs/c2-combat-spells.md): explicit backend-supported
disguise presets per recipient; underlying statistics never change.
  - Casting Time: Action
  - Range: 30 feet (6 squares)
  - Components: V, S
  - Duration: 8 hours (4800 rounds, non-Concentration)
  - Willing targets automatically disguised; unwilling targets make a CHA save.
  - Fails physical inspection; Study action (INT Investigation vs spell save DC)
    reveals the disguise to that observer.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from models import Unit
from srd.c5_l4_l6_spells import SpellSpec

SEEMING_ID = "seeming"
SEEMING_STUDY_ID = "seeming_study"
SEEMING_DURATION_ROUNDS = 4800  # 8 hours
SEEMING_RANGE_FEET = 30
SEEMING_RANGE_SQUARES = 6

SEEMING_PRESETS: dict[str, str] = {
    "town_guard": "Town Guard Uniform",
    "cloaked_traveler": "Cloaked Traveler",
    "noble_envoy": "Noble Envoy",
    "merchant": "Traveling Merchant",
    "cultist_robe": "Hooded Cultist Robes",
    "peasant": "Common Villager",
}

SPELL_SPEC = SpellSpec(
    id=SEEMING_ID,
    name="Seeming",
    level=5,
    school="illusion",
    srd_page=160,
    casting_time="Action",
    range_feet=SEEMING_RANGE_FEET,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=SEEMING_DURATION_ROUNDS,
    save_ability="CHA",
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="multi_disguise",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SEEMING_ID: {
        "name": "Seeming",
        "level": 5,
        "school": "illusion",
        "classes": ["bard", "sorcerer", "wizard"],
    },
}

FOLLOWUP_IDS: tuple[str, ...] = (SEEMING_STUDY_ID,)
CHOICE_IDS: tuple[str, ...] = (SEEMING_ID,)
EXPLORATION_IDS: tuple[str, ...] = (SEEMING_ID,)


@dataclass
class SeemingDisguise:
    """Per-recipient Seeming illusion record (never alters underlying stats)."""

    target_id: str
    caster_id: str
    spell_save_dc: int
    preset: str
    rounds_left: int = SEEMING_DURATION_ROUNDS
    disbelieved_by: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "spell": SEEMING_ID,
            "target_id": self.target_id,
            "caster_id": self.caster_id,
            "spell_save_dc": self.spell_save_dc,
            "preset": self.preset,
            "rounds_left": self.rounds_left,
            "disbelieved_by": list(self.disbelieved_by),
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> SeemingDisguise:
        return cls(
            target_id=str(raw["target_id"]),
            caster_id=str(raw["caster_id"]),
            spell_save_dc=int(raw["spell_save_dc"]),
            preset=str(raw["preset"]),
            rounds_left=int(raw.get("rounds_left", SEEMING_DURATION_ROUNDS)),
            disbelieved_by=[str(u) for u in raw.get("disbelieved_by", [])],
        )


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build AbilityDefs for Seeming and Study Disguise."""
    return {
        SEEMING_ID: definition(
            id=SEEMING_ID,
            label="Seeming",
            kind="spell",
            cost="action",
            slot_level=5,
            concentration=False,
            duration_rounds=SEEMING_DURATION_ROUNDS,
            range_feet=SEEMING_RANGE_FEET,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=SEEMING_ID,
            delivery="buff",
            requires_los=True,
            save_ability="CHA",
            description=(
                "Action. Range 30 ft, 8 hours (no Concentration). Give illusory "
                "disguises to chosen creatures you can see (unwilling make CHA save). "
                "Fails physical inspection; Study (INT Investigation) discerns."
            ),
        ),
        SEEMING_STUDY_ID: definition(
            id=SEEMING_STUDY_ID,
            label="Study Disguise",
            kind="spell",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=60,
            touch=False,
            max_targets=1,
            target_filter="creature",
            multi_confirm=False,
            icon=SEEMING_ID,
            delivery="buff",
            requires_los=True,
            description=(
                "Study action. Make an Intelligence (Investigation) check against "
                "the caster's spell save DC to discern a Seeming disguise."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Auto-discovery hook for srd.spells_l4_l6."""
    abilities.update(build_ability_defs(definition))


def granted_followups(unit: Unit) -> Iterable[str]:
    """Surface Study (Seeming) when a disguised creature is present in combat."""
    if (unit.spell_modifiers.get("seeming_study_present") or {}).get("active"):
        return (SEEMING_STUDY_ID,)
    return ()


def validate_seeming_preset(preset: str) -> str:
    """Validate an explicit backend-supported disguise preset."""
    norm = preset.strip().lower()
    if norm not in SEEMING_PRESETS:
        raise ValueError(
            f"Unknown Seeming disguise preset {preset!r}; choose from {tuple(SEEMING_PRESETS)}."
        )
    return norm


def perceived_appearance_for(target: Unit, observer: Unit) -> dict[str, Any]:
    """Observer-specific perception of `target`'s appearance (SRD 5.2 pp. 160-161)."""
    raw = target.spell_modifiers.get(SEEMING_ID)
    if not isinstance(raw, dict):
        return {
            "disguised": False,
            "aware": False,
            "perceived_preset": None,
            "real_name": target.name,
        }
    disguise = SeemingDisguise.from_dict(raw)
    aware = (
        observer.id == disguise.caster_id
        or observer.id == target.id
        or observer.id in disguise.disbelieved_by
        or any(str(s).startswith("truesight") for s in getattr(observer, "senses", ()))
    )
    return {
        "disguised": True,
        "aware": aware,
        "perceived_preset": None if aware else disguise.preset,
        "disguise_label": SEEMING_PRESETS.get(disguise.preset, disguise.preset),
        "real_name": target.name,
    }
