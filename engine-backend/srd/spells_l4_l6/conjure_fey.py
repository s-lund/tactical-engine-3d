"""Conjure Fey (Level 6 Conjuration, Druid) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions -> Conjure Fey (p. 118),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any, Iterable

from models import AreaEffect, Unit
from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID = "conjure_fey"
FOLLOWUP_ID = "conjure_fey_command"

CAST_RANGE_FEET = 60
CAST_RANGE_SQUARES = 12
TELEPORT_RANGE_FEET = 30
TELEPORT_RANGE_SQUARES = 6
ATTACK_REACH_SQUARES = 1  # 5 feet
DURATION_ROUNDS = 100  # Concentration, up to 10 minutes
BASE_DAMAGE_DICE = 3  # 3d12 + spellcasting ability modifier Psychic


def conjure_fey_damage_dice_count(slot_level: int) -> int:
    """Using a Higher-Level Spell Slot (SRD p. 118): 3d12 at L6, +1d12 per slot above 6."""
    return BASE_DAMAGE_DICE + max(0, int(slot_level) - 6)


def conjure_fey_damage_dice(slot_level: int) -> str:
    return f"{conjure_fey_damage_dice_count(slot_level)}d12"


def active_fey_spirit(unit: Unit) -> AreaEffect | None:
    """Return the caster's active Conjure Fey spirit AreaEffect, if present."""
    for area in unit.area_effects:
        if area.ability_id == SPELL_ID:
            return area
    return None


def granted_followups(unit: Unit) -> tuple[str, ...]:
    """Grant Bonus Action `conjure_fey_command` while caster concentrates on an active spirit."""
    if unit.dead or unit.hp <= 0:
        return ()
    if unit.concentrating_ability != SPELL_ID:
        return ()
    if active_fey_spirit(unit) is None:
        return ()
    return (FOLLOWUP_ID,)


def frightened_sources_for(target: Unit) -> list[str]:
    """Return the tracked fear source IDs (caster + spirit) applied by Conjure Fey."""
    meta = target.spell_modifiers.get("conjure_fey_frightened")
    if not isinstance(meta, dict):
        return []
    sources = meta.get("sources")
    return list(sources) if isinstance(sources, list) else []


SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Conjure Fey",
    level=6,
    school="conjuration",
    srd_page=118,
    casting_time="Action",
    range_feet=CAST_RANGE_FEET,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=DURATION_ROUNDS,
    save_ability="",
    damage_dice="3d12",
    damage_type="psychic",
    upcast_scaling="+1d12 Psychic damage per slot level above 6",
    exploration_consumer=False,
    combat_mode="full",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Conjure Fey",
        "level": 6,
        "school": "conjuration",
        "classes": ["druid"],
    },
}

AREA_IDS: frozenset[str] = frozenset({SPELL_ID, FOLLOWUP_ID})
FOLLOWUP_IDS: frozenset[str] = frozenset({FOLLOWUP_ID})
CHOICE_IDS: frozenset[str] = frozenset({SPELL_ID, FOLLOWUP_ID})
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Conjure Fey and its Bonus Action teleport-and-attack follow-up."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Conjure Fey",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=DURATION_ROUNDS,
        range_feet=CAST_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=True,
        description=(
            "Action, 60 ft, Conc 10 min. Conjure a Medium Fey spirit in an unoccupied space you "
            "can see and optionally make a melee spell attack against a creature within 5 ft for "
            "3d12 + spellcasting modifier Psychic damage (+1d12/slot above 6) and Frightened "
            "(source: you and the spirit) until the start of your next turn."
        ),
    )
    abilities[FOLLOWUP_ID] = definition(
        id=FOLLOWUP_ID,
        label="Command Fey Spirit",
        kind="spell",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=TELEPORT_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="area",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=True,
        description=(
            "Bonus Action (later turns while concentrating on Conjure Fey): teleport the Fey "
            "spirit to an unoccupied space you can see within 30 ft of its previous space and "
            "make its Psychic melee spell attack against a creature within 5 ft of it."
        ),
    )
