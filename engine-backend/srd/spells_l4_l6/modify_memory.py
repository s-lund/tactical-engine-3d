"""Spell Descriptions → Modify Memory, rules/SRD_CC_v5.2.pdf, p. 150; see NOTICE.

Level 5 Enchantment (Bard, Wizard)
Casting Time: Action | Range: 30 feet | Components: V, S | Duration: Concentration, up to 1 minute

Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A2 — authored memory-event menu).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models import Unit
from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "modify_memory"
NARRATE_FOLLOWUP_ID: str = "modify_memory_narrate"
CAST_RANGE_FEET: int = 30
CAST_RANGE_SQUARES: int = 6
DURATION_ROUNDS: int = 10  # Concentration, up to 1 minute
MAX_EVENT_DURATION_MINUTES: int = 10

# Permitted event age window in days by spell slot level (SRD p. 150; None = any time in past).
RANK_WINDOW_DAYS: dict[int, int | None] = {
    5: 1,     # 24 hours
    6: 7,     # 7 days
    7: 30,    # 30 days
    8: 365,   # 365 days
    9: None,  # any time in the creature's past
}

RESTORATION_SPELLS: frozenset[str] = frozenset({"remove_curse", "greater_restoration"})

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Modify Memory",
    level=5,
    school="enchantment",
    srd_page=150,
    casting_time="Action",
    range_feet=CAST_RANGE_FEET,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=DURATION_ROUNDS,
    save_ability="WIS",
    damage_dice="",
    damage_type="",
    upcast_scaling="Event age window: 7d (L6), 30d (L7), 365d (L8), any past (L9)",
    exploration_consumer=True,
    combat_mode="single_save_control",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Modify Memory",
        "level": 5,
        "school": "enchantment",
        "classes": ["bard", "wizard"],
    },
}

FOLLOWUP_IDS: tuple[str, ...] = (NARRATE_FOLLOWUP_ID,)
EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


@dataclass(frozen=True, slots=True)
class HistoricalEvent:
    """Immutable historical event record (Modify Memory never alters history itself)."""

    event_id: str
    summary: str
    days_ago: float
    duration_minutes: int


@dataclass(frozen=True, slots=True)
class MemoryEditPreset:
    """Backend-supported narrative memory modification choice (A2; no free-form text)."""

    preset_id: str
    label: str
    mode: str  # "eliminate" | "clarity" | "alter_details" | "create_false"
    modified_summary: str
    illogical: bool = False


# Curated backend-supported narrative presets (docs/c5-l4-l6-spell-adaptations.md A2).
MEMORY_EDIT_PRESETS: dict[str, MemoryEditPreset] = {
    "erase_intrusion": MemoryEditPreset(
        "erase_intrusion",
        "Eliminate memory of the party's intrusion",
        "eliminate",
        "No memory of anyone entering the area during that interval.",
    ),
    "alter_culprit": MemoryEditPreset(
        "alter_culprit",
        "Alter details: blame a passing stray instead of the party",
        "alter_details",
        "Recalls only a stray animal knocking over crates before fleeing.",
    ),
    "clarify_witness": MemoryEditPreset(
        "clarify_witness",
        "Restore perfect clarity of the witnessed clue",
        "clarity",
        "Recalls every detail of the witnessed event with perfect clarity.",
    ),
    "implant_safe_passage": MemoryEditPreset(
        "implant_safe_passage",
        "Create memory of granting the party permission to pass",
        "create_false",
        "Remembers personally waving the party through the checkpoint.",
    ),
    "illogical_acid_swim": MemoryEditPreset(
        "illogical_acid_swim",
        "Illogical false memory (enjoyed swimming in acid — dismissed as bad dream)",
        "create_false",
        "Dismissed as a nonsensical bad dream (SRD p. 150).",
        illogical=True,
    ),
}


def permitted_window_days(slot_level: int) -> int | None:
    """Return max event age in days for `slot_level` (None = unlimited at L9; SRD p. 150)."""
    rank = max(5, int(slot_level))
    if rank >= 9:
        return None
    return RANK_WINDOW_DAYS.get(rank, 1)


def validate_event_window(event: HistoricalEvent, slot_level: int) -> None:
    """Validate event duration (<=10 min) and age against spell slot rank (SRD p. 150)."""
    if event.duration_minutes > MAX_EVENT_DURATION_MINUTES:
        raise ValueError(
            f"Modify Memory affects an event lasting at most {MAX_EVENT_DURATION_MINUTES} minutes "
            f"(got {event.duration_minutes} minutes)."
        )
    window = permitted_window_days(slot_level)
    if window is not None and event.days_ago > window + 1e-9:
        raise ValueError(
            f"Level {slot_level} Modify Memory reaches at most {window} day(s) ago "
            f"(event was {event.days_ago} days ago)."
        )


def shares_language(caster: Unit, target: Unit) -> bool:
    """SRD p. 150: target must understand the caster's language for modified memories to take root."""
    c_langs = {lang.strip().lower() for lang in (getattr(caster, "languages", None) or ["common"])}
    t_langs = {lang.strip().lower() for lang in (getattr(target, "languages", None) or ["common"])}
    return bool(c_langs & t_langs)


def granted_followups(unit: Unit) -> tuple[str, ...]:
    """Expose narration completion follow-up while concentrating on Modify Memory."""
    if unit.concentrating_ability == SPELL_ID:
        return (NARRATE_FOLLOWUP_ID,)
    return ()


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Modify Memory and its narration completion follow-up."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Modify Memory",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=True,
        duration_rounds=DURATION_ROUNDS,
        range_feet=CAST_RANGE_FEET,
        touch=False,
        max_targets=1,
        target_filter="creature",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        save_ability="WIS",
        requires_los=True,
        description=(
            "Action. 30 ft, Concentration up to 1 min. Target makes a WIS save (Advantage if "
            "fighting you) or is Charmed and Incapacitated. While Charmed, describe a memory "
            "change of a <=10-min event within 24 hours (7d at L6). Damage or another spell ends "
            "the spell with no memory altered. Restored by Remove Curse or Greater Restoration."
        ),
    )
    abilities[NARRATE_FOLLOWUP_ID] = definition(
        id=NARRATE_FOLLOWUP_ID,
        label="Complete Memory Narration",
        kind="class_feature",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=CAST_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        description=(
            "Finish speaking the modified memory while concentrating on Modify Memory; "
            "the altered memory takes hold when the spell ends."
        ),
    )
