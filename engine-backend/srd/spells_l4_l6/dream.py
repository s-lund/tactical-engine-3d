"""Dream (Level 5 Illusion, Bard/Warlock/Wizard) — pure SRD 5.2 specification and helpers.

Canonical source: Spell Descriptions -> Dream (p. 126),
Spellcasting -> Longer Casting Times (p. 105), rules/SRD_CC_v5.2.pdf (SRD 5.2);
adaptations A1 + A2 in docs/c5-l4-l6-spell-adaptations.md; attribution in NOTICE.
"""
from __future__ import annotations

from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

DREAM_CAST_ROUNDS = 10         # 1-minute casting time
DREAM_DURATION_ROUNDS = 4800   # 8 hours
DREAM_NIGHTMARE_DICE = (3, 6)  # 3d6 Psychic damage on wake after failed WIS save

# Backend-supported message presets (A2, no free-form text; nightmare presets <= 10 words per p. 126).
DREAM_PRESETS: dict[str, dict[str, Any]] = {
    "peaceful_warn": {
        "mode": "peaceful",
        "label": "Peaceful: Warn of approaching danger",
        "message": "Danger nears your sanctuary; prepare defenses before dawn.",
    },
    "peaceful_rendezvous": {
        "mode": "peaceful",
        "label": "Peaceful: Arrange a safe rendezvous",
        "message": "Meet our company at the crossing at first light.",
    },
    "nightmare_dread": {
        "mode": "nightmare",
        "label": "Nightmare: Terrifying omen (<=10 words, WIS save or 3d6 Psychic)",
        "message": "Your schemes unravel tonight; no rest awaits you.",
    },
    "nightmare_pursuit": {
        "mode": "nightmare",
        "label": "Nightmare: Relentless pursuit (<=10 words, WIS save or 3d6 Psychic)",
        "message": "We know where you hide; flee before sunrise.",
    },
}

SPELL_SPEC = SpellSpec(
    id="dream",
    name="Dream",
    level=5,
    school="illusion",
    srd_page=126,
    casting_time="1 minute",
    range_feet=0,
    components="V, S, M",
    material_cost_gp=0,
    material_consumed=False,
    concentration=False,
    duration_rounds=DREAM_DURATION_ROUNDS,
    save_ability="WIS",
    damage_dice="3d6",
    damage_type="psychic",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="exploration_only",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "dream": {
        "name": "Dream",
        "level": 5,
        "school": "illusion",
        "classes": ["bard", "warlock", "wizard"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({"dream"})


def target_can_sleep(target_info: dict[str, Any]) -> bool:
    """True if the target sleeps (Elves with sleeps=False, Constructs, and Undead do not)."""
    if target_info.get("sleeps") is False:
        return False
    ctype = str(target_info.get("creature_type", "humanoid") or "humanoid").strip().lower()
    species = str(target_info.get("species_id", "") or "").strip().lower()
    if ctype in {"undead", "construct"} or species == "elf":
        return False
    return True


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Dream in the shared ability catalog (combat-restricted per Longer Casting Times)."""
    abilities["dream"] = definition(
        id="dream",
        label="Dream",
        kind="spell",
        cost="action",
        slot_level=5,
        concentration=False,
        duration_rounds=DREAM_DURATION_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="dream",
        delivery="buff",
        save_ability="WIS",
        requires_los=False,
        requires_seen=False,
        disabled_reason="Dream requires a 1-minute casting time during exploration.",
        description=(
            "1 minute (Bard, Warlock, Wizard; SRD 5.2 p. 126). Enter an 8-hour trance "
            "(Incapacitated, Speed 0) as or through a willing messenger to visit a known "
            "sleeping creature on the same plane. Peaceful message or terrifying nightmare "
            "(WIS save or no rest benefit + 3d6 Psychic damage upon waking)."
        ),
    )
