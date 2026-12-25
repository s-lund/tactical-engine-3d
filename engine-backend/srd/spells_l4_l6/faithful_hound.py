"""Spell Descriptions → Faithful Hound, rules/SRD_CC_v5.2.pdf, p. 129; see NOTICE.

Level 4 Conjuration (Wizard)
Casting Time: Action | Range: 30 feet | Components: V, S, M (a silver whistle) | Duration: 8 hours

You conjure an intangible, invulnerable phantom watchdog visible only to you in an unoccupied space
you can see within 30 feet:
- Remains for 8 hours (4800 rounds) or until you and the hound are more than 300 feet apart.
- Truesight 30 ft; barks loudly when any Small or larger creature comes within 30 ft without first
  speaking the specified password.
- At the start of each of your turns, attempts to bite one enemy within 5 ft: DEX save or 4d8 Force.
- On later turns, you can take a Magic action to move the hound up to 30 ft.
"""
from __future__ import annotations

from typing import Any

from models import AreaEffect, Unit
from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "faithful_hound"
MOVE_FOLLOWUP_ID: str = "faithful_hound_move"

CAST_RANGE_FEET: int = 30
CAST_RANGE_SQUARES: int = 6
BARK_RANGE_FEET: int = 30
BARK_RANGE_SQUARES: int = 6
TRUESIGHT_FEET: int = 30
BITE_RANGE_FEET: int = 5
BITE_RANGE_SQUARES: int = 1
MOVE_RANGE_FEET: int = 30
MOVE_RANGE_SQUARES: int = 6
MAX_SEPARATION_FEET: int = 300
MAX_SEPARATION_SQUARES: int = 60
EIGHT_HOURS_ROUNDS: int = 4800
DEFAULT_PASSWORD: str = "silver_whistle"

# Rules Glossary → Size, rules/SRD_CC_v5.2.pdf: Small or larger triggers barking; Tiny does not.
TRIGGERING_SIZES: frozenset[str] = frozenset(
    {"small", "medium", "large", "huge", "gargantuan"}
)

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Faithful Hound",
    level=4,
    school="conjuration",
    srd_page=129,
    casting_time="Action",
    range_feet=CAST_RANGE_FEET,
    components="V, S, M (a silver whistle)",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=EIGHT_HOURS_ROUNDS,
    save_ability="DEX",
    damage_dice="4d8",
    damage_type="force",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="summon_hazard",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Faithful Hound",
        "level": 4,
        "school": "conjuration",
        "classes": ["wizard"],
    },
}

FOLLOWUP_IDS: tuple[str, ...] = (MOVE_FOLLOWUP_ID,)
AREA_IDS: tuple[str, ...] = (SPELL_ID, MOVE_FOLLOWUP_ID)
EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


def active_hound_area(unit: Unit) -> AreaEffect | None:
    """Return the active Faithful Hound AreaEffect owned by `unit`, if any."""
    for area in unit.area_effects:
        if area.ability_id == SPELL_ID:
            return area
    return None


def is_hound_visible_to(hound_owner_id: str, observer: Unit) -> bool:
    """SRD p. 129: 'No one but you can see the hound, and it is intangible and invulnerable.'"""
    return observer.id == hound_owner_id


def creature_triggers_bark(unit: Unit) -> bool:
    """SRD p. 129: Small or larger creatures trigger barking; Tiny creatures do not."""
    size = (getattr(unit, "size", "medium") or "medium").strip().lower()
    return size in TRIGGERING_SIZES


def granted_followups(unit: Unit) -> tuple[str, ...]:
    """Expose the Magic-action reposition follow-up while the caster has an active hound."""
    return (MOVE_FOLLOWUP_ID,) if active_hound_area(unit) is not None else ()


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Faithful Hound and its Magic-action reposition follow-up."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Faithful Hound",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=False,
        duration_rounds=EIGHT_HOURS_ROUNDS,
        range_feet=CAST_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        save_ability="DEX",
        requires_los=True,
        description=(
            "Action. 30 ft, 8 hours (no Concentration). Conjure an intangible, invulnerable "
            "phantom watchdog visible only to you in an unoccupied space. Truesight 30 ft; barks "
            "at Small or larger intruders without the password. Start of your turn: enemy within "
            "5 ft makes a DEX save or takes 4d8 Force damage. Later Magic action moves it 30 ft. "
            "Ends if more than 300 ft apart."
        ),
    )
    abilities[MOVE_FOLLOWUP_ID] = definition(
        id=MOVE_FOLLOWUP_ID,
        label="Move Faithful Hound",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=MOVE_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        description=(
            "Action (Magic action). Move your Faithful Hound up to 30 feet to an unoccupied "
            "space (ends if more than 300 feet from you)."
        ),
    )
