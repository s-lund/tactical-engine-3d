"""Spell Descriptions -> Flesh to Stone, rules/SRD_CC_v5.2.pdf, p. 133; see NOTICE.

Level 6 Transmutation (Druid, Sorcerer, Wizard)
Casting Time: Action | Range: 60 feet | Duration: Concentration, up to 1 minute (10 rounds)
Components: V, S, M (a cockatrice feather)

Initial CON save:
- Constructs automatically succeed.
- On success: target's Speed is 0 until the start of the caster's next turn.
- On failure: target has the Restrained condition for the duration and makes another
  CON save at the end of each of its turns (tracking non-consecutive successes & failures):
  - 3 successes -> spell ends.
  - 3 failures -> Petrified for the duration.
  - Maintaining Concentration for the full 1-minute duration makes Petrified permanent
    until ended by Greater Restoration or similar magic.
"""
from __future__ import annotations

from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "flesh_to_stone"
PERMANENT_STATUS_SPELL_ID: str = "flesh_to_stone_permanent"
DURATION_ROUNDS: int = 10  # 1 minute = 10 rounds (SRD p. 133)
RANGE_FEET: int = 60
SAVE_THRESHOLD: int = 3  # 3 successes ends spell; 3 failures petrifies (SRD p. 133)

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Flesh to Stone",
    level=6,
    school="transmutation",
    srd_page=133,
    casting_time="Action",
    range_feet=RANGE_FEET,
    components="V, S, M (a cockatrice feather)",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=DURATION_ROUNDS,
    save_ability="CON",
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=False,
    combat_mode="combat_debuff",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Flesh to Stone",
        "level": 6,
        "school": "transmutation",
        "classes": ["druid", "sorcerer", "wizard"],
    },
}

ICON_IDS: tuple[str, ...] = (SPELL_ID,)


def is_construct_immune(unit: Any) -> bool:
    """SRD p. 133: Constructs automatically succeed on the saving throw."""
    ctype = str(getattr(unit, "creature_type", "") or "").strip().lower()
    if ctype == "construct":
        return True
    tags = getattr(unit, "tags", None) or ()
    return any(str(t).strip().lower() == "construct" for t in tags)


def advance_flesh_to_stone_save(state: dict[str, Any], *, succeeded: bool) -> str:
    """Record a repeated end-of-turn CON save (non-consecutive) and return the resulting phase.

    Returns one of: ``'ended'``, ``'petrified'``, or ``'restrained'``.
    """
    if succeeded:
        state["successes"] = int(state.get("successes", 0)) + 1
        if state["successes"] >= SAVE_THRESHOLD:
            state["phase"] = "ended"
            return "ended"
    else:
        state["failures"] = int(state.get("failures", 0)) + 1
        if state["failures"] >= SAVE_THRESHOLD:
            state["phase"] = "petrified"
            return "petrified"
    state["phase"] = "restrained"
    return "restrained"


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Flesh to Stone in ABILITIES via the isolated L4-L6 auto-discovery loader."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label="Flesh to Stone",
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=True,
        duration_rounds=DURATION_ROUNDS,
        range_feet=RANGE_FEET,
        touch=False,
        max_targets=1,
        target_filter="hostile",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="save",
        save_ability="CON",
        requires_los=True,
        requires_seen=True,
        description=(
            "Action. 60 ft, Conc 1 min. CON save (Constructs auto-succeed): on success, Speed 0 "
            "until start of your next turn; on failure, Restrained and repeats CON save at turn "
            "end (3 successes ends spell; 3 failures Petrifies; full 1-min Concentration makes "
            "Petrified permanent until cured by Greater Restoration)."
        ),
    )
