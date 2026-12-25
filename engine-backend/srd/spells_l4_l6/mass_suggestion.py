"""Mass Suggestion (Level 6 Enchantment, Bard/Sorcerer/Wizard) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions -> Mass Suggestion (p. 148),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1, A2).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models import Unit
from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID = "mass_suggestion"
CAST_RANGE_FEET = 60
CAST_RANGE_SQUARES = 12
MAX_TARGETS = 12
MAX_WORDS = 25

ROUNDS_PER_DAY = 14_400  # 24 hours * 600 rounds/hour
DURATION_ROUNDS_BY_SLOT: dict[int, int] = {
    6: ROUNDS_PER_DAY,          # 24 hours
    7: ROUNDS_PER_DAY * 10,     # 10 days
    8: ROUNDS_PER_DAY * 30,     # 30 days
    9: ROUNDS_PER_DAY * 366,    # 366 days
}


@dataclass(frozen=True)
class SuggestionPreset:
    id: str
    label: str
    text: str
    completable_early: bool = True


# Adaptation A2: explicit permissible suggestion presets (<= 25 words, achievable, no obvious harm).
SUGGESTION_PRESETS: dict[str, SuggestionPreset] = {
    "lay_down_arms": SuggestionPreset(
        id="lay_down_arms",
        label="Lay Down Arms",
        text="Drop your weapons and stand peacefully aside until we have left.",
        completable_early=True,
    ),
    "retreat_and_depart": SuggestionPreset(
        id="retreat_and_depart",
        label="Retreat and Depart",
        text="Turn back down the road and depart this area immediately.",
        completable_early=True,
    ),
    "assist_villagers": SuggestionPreset(
        id="assist_villagers",
        label="Assist Villagers",
        text="Walk to the village down that road and help the villagers until sunset.",
        completable_early=True,
    ),
    "dance_peacefully": SuggestionPreset(
        id="dance_peacefully",
        label="Dance Peacefully",
        text="Now is not the time for violence. Drop your weapons and dance for an hour.",
        completable_early=True,
    ),
    "hold_post_quietly": SuggestionPreset(
        id="hold_post_quietly",
        label="Hold Post Quietly",
        text="Remain quietly at your post and do not raise the alarm.",
        completable_early=False,
    ),
}

FORBIDDEN_HARM_KEYWORDS: tuple[str, ...] = (
    "stab",
    "kill",
    "harm",
    "hurt",
    "cliff",
    "drown",
    "burn",
    "poison",
    "suicide",
    "attack ally",
    "attack yourself",
)


def duration_rounds_for_slot(slot_level: int) -> int:
    """Using a Higher-Level Spell Slot (SRD p. 148): L6 24h, L7 10d, L8 30d, L9 366d."""
    if type(slot_level) is not int or slot_level < 6 or slot_level > 9:
        raise ValueError("Mass Suggestion requires a level 6 to 9 spell slot.")
    return DURATION_ROUNDS_BY_SLOT[slot_level]


def validate_suggestion_preset(preset_id: str) -> SuggestionPreset:
    """Validate that `preset_id` is a permissible A2 suggestion (achievable, <=25 words, non-harmful)."""
    low = str(preset_id or "").strip().lower()
    if any(word in low for word in FORBIDDEN_HARM_KEYWORDS):
        raise ValueError("Mass Suggestion cannot involve anything that would obviously deal damage to targets or their allies.")
    preset = SUGGESTION_PRESETS.get(low)
    if preset is None:
        raise ValueError(f"Unknown or impermissible Mass Suggestion preset: {preset_id!r}.")
    if len(preset.text.split()) > MAX_WORDS:
        raise ValueError(f"Mass Suggestion must be described in no more than {MAX_WORDS} words.")
    return preset


def unit_languages(unit: Any) -> set[str]:
    """Return normalized languages known by a Unit or actor dict.

    Only humanoids fall back to {'common'} when `languages` is empty;
    non-humanoids (e.g. beast, ooze) with `languages=[]` understand zero languages.
    """
    if isinstance(unit, dict):
        raw = unit.get("languages")
        ctype = str(unit.get("creature_type", "humanoid") or "humanoid").strip().lower()
    else:
        raw = getattr(unit, "languages", None)
        ctype = str(getattr(unit, "creature_type", "humanoid") or "humanoid").strip().lower()
    if raw:
        parsed = {str(lang).strip().lower() for lang in raw if str(lang).strip()}
        if parsed:
            return parsed
    if ctype == "humanoid":
        return {"common"}
    return set()


def shares_language(caster: Any, target: Any) -> bool:
    """Return True iff target can understand at least one language spoken by caster."""
    c_langs = unit_languages(caster)
    t_langs = unit_languages(target)
    if not t_langs:
        return False
    return bool(c_langs & t_langs)


def is_immune_to_charmed(target: Any) -> bool:
    imm = getattr(target, "condition_immunities", None)
    if imm is None and isinstance(target, dict):
        imm = target.get("condition_immunities")
    return any(str(c).strip().lower() == "charmed" for c in (imm or ()))


def can_hear(target: Any, caster: Any = None) -> bool:
    conds = getattr(target, "conditions", None)
    if conds is None and isinstance(target, dict):
        conds = target.get("conditions")
    if any(str(c).strip().lower() in {"deafened", "silenced"} for c in (conds or ())):
        return False
    if caster is not None:
        c_conds = getattr(caster, "conditions", None)
        if c_conds is None and isinstance(caster, dict):
            c_conds = caster.get("conditions")
        if any(str(c).strip().lower() == "silenced" for c in (c_conds or ())):
            return False
    return True


SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Mass Suggestion",
    level=6,
    school="enchantment",
    srd_page=148,
    casting_time="Action",
    range_feet=CAST_RANGE_FEET,
    components="V, M (a snake's tongue)",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=ROUNDS_PER_DAY,
    save_ability="WIS",
    damage_dice="",
    damage_type="",
    upcast_scaling="Duration increases: L7 10 days, L8 30 days, L9 366 days",
    exploration_consumer=True,
    combat_mode="full",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Mass Suggestion",
        "level": 6,
        "school": "enchantment",
        "classes": ["bard", "sorcerer", "wizard"],
    },
}

CHOICE_IDS: frozenset[str] = frozenset({SPELL_ID})
EXPLORATION_IDS: frozenset[str] = frozenset({SPELL_ID})
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Mass Suggestion in the shared ability catalog."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Mass Suggestion",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=ROUNDS_PER_DAY,
        range_feet=CAST_RANGE_FEET,
        touch=False,
        max_targets=MAX_TARGETS,
        target_filter="hostile",
        multi_confirm=True,
        icon=SPELL_ID,
        delivery="save",
        save_ability="WIS",
        requires_los=True,
        requires_seen=True,
        description=(
            "Action, 60 ft, 24 hours (no Concentration; L7 10d / L8 30d / L9 366d). "
            "Suggest an achievable non-harmful course of activity to up to 12 creatures you can "
            "see that can hear and understand you. WIS save or Charmed and pursue the suggestion "
            "until completed, expired, or damaged by you or your allies."
        ),
    )
