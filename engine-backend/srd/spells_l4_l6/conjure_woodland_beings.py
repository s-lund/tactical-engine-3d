"""Spell Descriptions → Conjure Woodland Beings, rules/SRD_CC_v5.2.pdf, pp. 118–119; see NOTICE.

Level 4 Conjuration (Druid, Ranger)
Casting Time: Action | Range: Self | Components: V, S | Duration: Concentration, up to 10 minutes

10-foot Emanation of nature spirits that moves with the caster:
- Whenever the Emanation enters the space of a creature you can see, or a creature you can see
  enters the Emanation or ends its turn there, you can force that creature to make a Wisdom
  saving throw: 5d8 Force damage on a failed save or half as much on a success.
- A creature makes this save only once per turn.
- Bonus Action Disengage is available for the spell's duration and disappears when the emanation ends.
- Using a Higher-Level Spell Slot: +1d8 Force damage per spell slot level above 4.
"""
from __future__ import annotations

from typing import Any

from models import AreaEffect, Unit
from srd.c5_l3_spells import emanation_cells
from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID: str = "conjure_woodland_beings"
DISENGAGE_FOLLOWUP_ID: str = "conjure_woodland_beings_disengage"
EMANATION_RADIUS_SQUARES: int = 2  # 10-foot Emanation (2 × 5-ft squares), rules/SRD_CC_v5.2.pdf p. 118.

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Conjure Woodland Beings",
    level=4,
    school="conjuration",
    srd_page=118,
    casting_time="Action",
    range_feet=0,
    components="V, S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=100,
    save_ability="WIS",
    damage_dice="5d8",
    damage_type="force",
    upcast_scaling="+1d8 per slot above 4",
    exploration_consumer=False,
    combat_mode="emanation_damage",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": "Conjure Woodland Beings",
        "level": 4,
        "school": "conjuration",
        "classes": ["druid", "ranger"],
    },
}

SPELL_LIST_ENTRY: dict[str, Any] = {
    "id": SPELL_ID,
    "name": "Conjure Woodland Beings",
    "level": 4,
    "school": "conjuration",
    "classes": ["druid", "ranger"],
}

FOLLOWUP_SPELLS: dict[str, str] = {
    DISENGAGE_FOLLOWUP_ID: SPELL_ID,
}

EFFECT_METADATA: dict[str, tuple[str, str, str]] = {
    SPELL_ID: (
        SPELL_ID,
        "10-ft Emanation of nature spirits (5d8+ Force WIS save once/turn, Bonus Action Disengage)",
        SPELL_ID,
    ),
}


def woodland_beings_dice_count(slot_level: int) -> int:
    """5d8 Force at Level 4, +1d8 per spell slot level above 4 (SRD p. 119)."""
    return 5 + max(0, int(slot_level) - 4)


def woodland_beings_cells(caster: Unit, grid: Any) -> list[tuple[int, int]]:
    """10-foot Emanation (2 squares) around `caster` (SRD pp. 118, 181)."""
    return emanation_cells(caster, EMANATION_RADIUS_SQUARES, grid)


def active_woodland_beings_area(unit: Unit) -> AreaEffect | None:
    """Return the active Conjure Woodland Beings emanation owned by `unit`, if any."""
    if unit.concentrating_ability != SPELL_ID or unit.hp <= 0 or unit.dead:
        return None
    for area in unit.area_effects:
        if area.ability_id == SPELL_ID:
            return area
    return None


def has_woodland_beings_disengage(unit: Unit) -> bool:
    """True while `unit` maintains Conjure Woodland Beings (Bonus Action Disengage, SRD p. 119)."""
    return active_woodland_beings_area(unit) is not None


def extra_granted_abilities(unit: Unit) -> tuple[str, ...]:
    """Expose Bonus Action Disengage only while the Conjure Woodland Beings emanation is active."""
    return (DISENGAGE_FOLLOWUP_ID,) if has_woodland_beings_disengage(unit) else ()


granted_followups = extra_granted_abilities


def build_abilities(definition: Any) -> dict[str, Any]:
    """Build AbilityDef entries for Conjure Woodland Beings and its Bonus Action Disengage."""
    return {
        SPELL_ID: definition(
            id=SPELL_ID,
            label="Conjure Woodland Beings",
            kind="spell",
            cost="action",
            slot_level=4,
            concentration=True,
            duration_rounds=100,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=SPELL_ID,
            delivery="buff",
            save_ability="WIS",
            requires_los=False,
            description=(
                "Action. Concentration, 10 min. 10-ft Emanation of nature spirits follows you. "
                "When the Emanation enters a seen creature's space, or a seen creature enters or "
                "ends its turn inside, you can force a Wisdom save (once per turn): 5d8 Force "
                "damage (+1d8/slot above 4), half on success. You can take Disengage as a Bonus "
                "Action for the duration."
            ),
        ),
        DISENGAGE_FOLLOWUP_ID: definition(
            id=DISENGAGE_FOLLOWUP_ID,
            label="Woodland Spirits: Disengage",
            kind="class_feature",
            cost="bonus",
            slot_level=0,
            concentration=False,
            duration_rounds=1,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=SPELL_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Bonus Action. While concentrating on Conjure Woodland Beings, take the "
                "Disengage action (your movement does not provoke Opportunity Attacks for "
                "the rest of the turn)."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Conjure Woodland Beings and its follow-up into the central catalog."""
    abilities.update(build_abilities(definition))


def _default_ability_defs() -> dict[str, Any]:
    from srd.abilities import AbilityDef

    return build_abilities(AbilityDef)


def __getattr__(name: str) -> Any:
    if name == "ABILITY_DEFS":
        defs = _default_ability_defs()
        globals()["ABILITY_DEFS"] = defs
        return defs
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
