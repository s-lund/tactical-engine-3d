"""Commune (Level 5 Divination Ritual, Cleric) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions -> Commune (p. 116),
Spellcasting -> Casting a Spell -> Longer Casting Times & Rituals (p. 105),
Oath of Devotion Spells (p. 56), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptation A2 in docs/c5-l4-l6-spell-adaptations.md; attribution in NOTICE.
"""
from __future__ import annotations

from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

COMMUNE_MAX_QUESTIONS = 3
COMMUNE_DURATION_ROUNDS = 10      # 1 minute to ask up to 3 yes/no questions
COMMUNE_PAID_CAST_ROUNDS = 10     # 1-minute casting time
COMMUNE_RITUAL_CAST_ROUNDS = 110  # 11-minute Ritual casting time (1 min + 10 min)

SPELL_SPEC = SpellSpec(
    id="commune",
    name="Commune",
    level=5,
    school="divination",
    srd_page=116,
    casting_time="1 minute or Ritual",
    range_feet=0,
    components="V, S, M",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=COMMUNE_DURATION_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="exploration_only",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "commune": {
        "name": "Commune",
        "level": 5,
        "school": "divination",
        "classes": ["cleric"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({"commune"})


def commune_no_answer_chance_pct(casts_since_long_rest: int) -> int:
    """SRD p. 116: cumulative 25% chance of no answer for each casting after the first."""
    if casts_since_long_rest <= 0:
        return 0
    return min(100, int(casts_since_long_rest) * 25)


def can_cast_commune_ritual(unit: Any) -> bool:
    """SRD p. 105 & p. 116: Cleric with Commune prepared can cast it as an 11-minute Ritual."""
    kit = str(getattr(unit, "class_kit", "") or "").strip().lower()
    if kit != "cleric":
        return False
    if "commune" in (getattr(unit, "granted_abilities", None) or ()):
        return True
    sel = getattr(unit, "spell_selection", None)
    return bool(sel is not None and "commune" in (getattr(sel, "prepared", None) or ()))


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Commune in the shared ability catalog (combat-restricted per Longer Casting Times)."""
    abilities["commune"] = definition(
        id="commune",
        label="Commune",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=COMMUNE_DURATION_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="commune",
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        disabled_reason=(
            "Commune requires a 1-minute (or 11-minute Ritual) casting time during exploration."
        ),
        description=(
            "1 minute or Ritual (Cleric, SRD 5.2 p. 116). Contact a deity or divine proxy "
            "and ask up to three yes/no questions before the 1-minute duration ends, "
            "receiving truthful yes, no, or unclear answers. Cumulative 25% no-answer "
            "chance per repeat cast before a Long Rest."
        ),
    )
