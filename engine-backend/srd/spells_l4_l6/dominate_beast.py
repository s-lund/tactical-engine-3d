"""Dominate Beast (Level 4 Enchantment — Druid, Ranger, Sorcerer).

Spell Descriptions -> Dominate Beast, rules/SRD_CC_v5.2.pdf, p. 125.
  - Casting Time: Action
  - Range: 60 feet
  - Components: V, S
  - Duration: Concentration, up to 1 minute (10 rounds)
  - Effect: One Beast you can see within range must succeed on a Wisdom saving
    throw (Advantage if you or your allies are fighting it) or have the Charmed
    condition and obey your telepathic commands (no action on your turn).
    Commanding the target to take a Reaction costs your own Reaction as well.
    Whenever the target takes damage, it repeats the WIS save, ending the spell
    on itself on a success.
  - Using a Higher-Level Spell Slot: Concentration lasts up to 10 minutes (L5),
    1 hour (L6), or 8 hours (L7+).
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from models import Unit
from srd.c5_l4_l6_spells import SpellSpec

DOMINATE_BEAST_ID = "dominate_beast"
DOMINATE_BEAST_COMMAND_ID = "dominate_beast_command"
DOMINATE_BEAST_REACTION_ID = "dominate_beast_reaction"
DOMINATE_BEAST_RANGE_FEET = 60
DOMINATE_BEAST_COMMANDS: tuple[str, ...] = ("attack", "move", "defend", "fetch")

SPELL_SPEC = SpellSpec(
    id=DOMINATE_BEAST_ID,
    name="Dominate Beast",
    level=4,
    school="enchantment",
    srd_page=125,
    casting_time="Action",
    range_feet=DOMINATE_BEAST_RANGE_FEET,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=10,
    save_ability="WIS",
    damage_dice="",
    damage_type="",
    upcast_scaling="Duration: 10 min (L5), 1 hour (L6), 8 hours (L7+)",
    exploration_consumer=False,
    combat_mode="single_save_control",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    DOMINATE_BEAST_ID: {
        "name": "Dominate Beast",
        "level": 4,
        "school": "enchantment",
        "classes": ["druid", "ranger", "sorcerer"],
    },
}

FOLLOWUP_IDS: tuple[str, ...] = (DOMINATE_BEAST_COMMAND_ID, DOMINATE_BEAST_REACTION_ID)
CHOICE_IDS: tuple[str, ...] = (DOMINATE_BEAST_COMMAND_ID,)


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build AbilityDefs for Dominate Beast, telepathic command, and commanded Reaction."""
    return {
        DOMINATE_BEAST_ID: definition(
            id=DOMINATE_BEAST_ID,
            label="Dominate Beast",
            kind="spell",
            cost="action",
            slot_level=4,
            concentration=True,
            duration_rounds=10,
            range_feet=DOMINATE_BEAST_RANGE_FEET,
            touch=False,
            max_targets=1,
            target_filter="creature",
            multi_confirm=False,
            icon=DOMINATE_BEAST_ID,
            delivery="buff",
            requires_los=True,
            requires_seen=True,
            save_ability="WIS",
            description=(
                "Action. Range 60 ft, Concentration 1 min (L5: 10m, L6: 1h, L7+: 8h). "
                "One Beast makes a WIS save (Advantage if fighting) or is Charmed and "
                "obeys telepathic commands; repeats save whenever it takes damage."
            ),
        ),
        DOMINATE_BEAST_COMMAND_ID: definition(
            id=DOMINATE_BEAST_COMMAND_ID,
            label="Command Dominated Beast",
            kind="spell",
            cost="free",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=DOMINATE_BEAST_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "No action required on your turn. Issue a telepathic command "
                "(Attack, Move, Defend, or Fetch) to your dominated Beast."
            ),
        ),
        DOMINATE_BEAST_REACTION_ID: definition(
            id=DOMINATE_BEAST_REACTION_ID,
            label="Command Beast Reaction",
            kind="spell",
            cost="reaction",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=DOMINATE_BEAST_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Reaction. Spend your own Reaction to command your dominated Beast "
                "to take its Reaction."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Auto-discovery hook for srd.spells_l4_l6."""
    abilities.update(build_ability_defs(definition))


def granted_followups(unit: Unit) -> Iterable[str]:
    """Grant telepathic command & reaction followups while concentrating on Dominate Beast."""
    if unit.concentrating_ability == DOMINATE_BEAST_ID:
        return FOLLOWUP_IDS
    return ()


def is_beast_target(target: Unit) -> bool:
    """True only when `target`'s creature_type is Beast (SRD 5.2 p. 125)."""
    return (target.creature_type or "").strip().lower() == "beast"


def dominate_beast_duration_rounds(slot_level: int) -> int:
    """Concentration duration in rounds by slot rank (SRD 5.2 p. 125):
    L4 -> 1 min (10), L5 -> 10 min (100), L6 -> 1 hour (600), L7+ -> 8 hours (4800).
    """
    rank = int(slot_level)
    if rank >= 7:
        return 4800
    if rank == 6:
        return 600
    if rank == 5:
        return 100
    return 10
