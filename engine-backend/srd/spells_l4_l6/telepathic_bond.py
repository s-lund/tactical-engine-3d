"""Spell Descriptions → Telepathic Bond, rules/SRD_CC_v5.2.pdf, p. 168; see NOTICE.

Level 5 Divination (Bard, Wizard)
Casting Time: Action or Ritual | Range: 30 feet | Components: V, S, M (two eggs) | Duration: 1 hour

You forge a telepathic link among up to eight willing creatures of your choice within 30 feet
(non-Concentration, 1 hour / 600 rounds). Creatures that can't communicate in any languages
aren't affected. Bonded members communicate across any distance on the same plane regardless
of shared language; cross-plane creatures and nonmembers receive no messages.
"""
from __future__ import annotations

from typing import Any

from models import Unit
from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "telepathic_bond"
SIGNAL_FOLLOWUP_ID: str = "telepathic_bond_signal"
MAX_PARTICIPANTS: int = 8
CAST_RANGE_FEET: int = 30
CAST_RANGE_SQUARES: int = 6
DURATION_ROUNDS: int = 600        # 1 hour (SRD p. 168)
RITUAL_CAST_ROUNDS: int = 101     # Action + 10 minutes (Rules Glossary -> Ritual)

# Backend-supported telepathic coordination presets (no free-form text parsing).
TELEPATHIC_SIGNALS: dict[str, str] = {
    "regroup": "Regroup on my position.",
    "danger_ahead": "Danger ahead — prepare for ambush.",
    "hold_position": "Hold position and stay quiet.",
    "advance_now": "Advance now on my mark.",
    "all_clear": "Path is clear; proceed safely.",
}

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Telepathic Bond",
    level=5,
    school="divination",
    srd_page=168,
    casting_time="Action or Ritual",
    range_feet=CAST_RANGE_FEET,
    components="V, S, M (two eggs)",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=DURATION_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="party_buff",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Telepathic Bond",
        "level": 5,
        "school": "divination",
        "classes": ["bard", "wizard"],
    },
}

FOLLOWUP_IDS: tuple[str, ...] = (SIGNAL_FOLLOWUP_ID,)
EXPLORATION_IDS: tuple[str, ...] = (SPELL_ID,)
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


def can_communicate_in_any_language(unit: Unit) -> bool:
    """SRD p. 168: 'Creatures that can't communicate in any languages aren't affected by this spell.'"""
    langs = [lang.strip() for lang in (getattr(unit, "languages", None) or []) if str(lang).strip()]
    return bool(langs)


def validate_participants(
    caster: Unit,
    targets: list[Unit],
    *,
    enforce_range: bool = True,
) -> list[Unit]:
    """Validate willing participants (<=8, within 30 ft, living, language-capable; SRD p. 168)."""
    if not targets:
        raise ValueError("Telepathic Bond requires at least one willing creature.")
    seen: set[str] = set()
    unique: list[Unit] = []
    for t in targets:
        if t.id in seen:
            continue
        seen.add(t.id)
        unique.append(t)
    if len(unique) > MAX_PARTICIPANTS:
        raise ValueError(f"Telepathic Bond can link at most {MAX_PARTICIPANTS} willing creatures.")
    eligible: list[Unit] = []
    for t in unique:
        if t.dead or t.hp <= 0 or t.controller == "scenery":
            raise ValueError(f"{t.name} cannot join Telepathic Bond.")
        if t.controller != caster.controller:
            raise ValueError(f"{t.name} is not a willing ally for Telepathic Bond.")
        if enforce_range:
            dist = max(abs(caster.position.x - t.position.x), abs(caster.position.y - t.position.y))
            if dist > CAST_RANGE_SQUARES:
                raise ValueError(f"{t.name} is beyond Telepathic Bond's 30-foot range.")
        if not can_communicate_in_any_language(t):
            # SRD p. 168: creatures that can't communicate in any language aren't affected.
            continue
        eligible.append(t)
    if not eligible:
        raise ValueError("No selected creature can communicate in a language for Telepathic Bond.")
    return eligible


def granted_followups(unit: Unit) -> tuple[str, ...]:
    """Expose telepathic signal follow-up while unit is linked by an active Telepathic Bond."""
    meta = unit.spell_modifiers.get(SPELL_ID)
    if isinstance(meta, dict) and meta.get("active") and int(meta.get("rounds_left", 0)) > 0:
        return (SIGNAL_FOLLOWUP_ID,)
    return ()


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Telepathic Bond and its telepathic signal follow-up."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Telepathic Bond",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=DURATION_ROUNDS,
        range_feet=CAST_RANGE_FEET,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        description=(
            "Action or Ritual. 30 ft, 1 hour (no Concentration). Link up to 8 willing creatures "
            "that know a language. Bonded members communicate telepathically across any distance "
            "on the same plane regardless of shared language."
        ),
    )
    abilities[SIGNAL_FOLLOWUP_ID] = definition(
        id=SIGNAL_FOLLOWUP_ID,
        label="Telepathic Bond: Signal",
        kind="class_feature",
        cost="bonus",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        requires_los=False,
        description=(
            "Send a silent telepathic coordination signal to all bonded members on the same plane."
        ),
    )
