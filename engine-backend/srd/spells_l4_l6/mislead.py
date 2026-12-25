"""Mislead (Level 5 Illusion — Bard, Warlock, Wizard).

Spell Descriptions -> Mislead, rules/SRD_CC_v5.2.pdf, p. 150.
  - Casting Time: Action
  - Range: Self
  - Components: S
  - Duration: Concentration, up to 1 hour (600 rounds)
  - Effect: You gain the Invisible condition at the same time an intangible,
    invulnerable illusory double appears where you are standing. The double
    lasts for the duration, but invisibility ends immediately after you make
    an attack roll, deal damage, or cast a spell.
  - Magic action: Move the double up to twice your Speed and make it gesture,
    speak, and behave as you choose. You can see through its eyes and hear
    through its ears as if located where it is.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from models import AreaEffect, Unit
from srd.c5_l4_l6_spells import SpellSpec

MISLEAD_ID = "mislead"
MISLEAD_MOVE_ID = "mislead_move"
MISLEAD_INVIS_STATUS = "mislead_invisibility"
MISLEAD_DURATION_ROUNDS = 600  # 1 hour

SPELL_SPEC = SpellSpec(
    id=MISLEAD_ID,
    name="Mislead",
    level=5,
    school="illusion",
    srd_page=150,
    casting_time="Action",
    range_feet=0,
    components="S",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=MISLEAD_DURATION_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="illusion_double",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    MISLEAD_ID: {
        "name": "Mislead",
        "level": 5,
        "school": "illusion",
        "classes": ["bard", "warlock", "wizard"],
    },
}

FOLLOWUP_IDS: tuple[str, ...] = (MISLEAD_MOVE_ID,)
AREA_IDS: tuple[str, ...] = (MISLEAD_MOVE_ID,)
EXPLORATION_IDS: tuple[str, ...] = (MISLEAD_ID,)


def build_ability_defs(definition: Any) -> dict[str, Any]:
    """Build AbilityDefs for Mislead and its Magic-action double movement."""
    return {
        MISLEAD_ID: definition(
            id=MISLEAD_ID,
            label="Mislead",
            kind="spell",
            cost="action",
            slot_level=5,
            concentration=True,
            duration_rounds=MISLEAD_DURATION_ROUNDS,
            range_feet=0,
            touch=False,
            max_targets=0,
            target_filter="self",
            multi_confirm=False,
            icon=MISLEAD_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Action. Concentration, 1 hour. Become Invisible while creating an "
                "intangible, invulnerable illusory double at your space. Invisibility "
                "breaks on attack/damage/spell, leaving the double intact."
            ),
        ),
        MISLEAD_MOVE_ID: definition(
            id=MISLEAD_MOVE_ID,
            label="Move Illusory Double",
            kind="spell",
            cost="action",
            slot_level=0,
            concentration=False,
            duration_rounds=0,
            range_feet=120,
            touch=False,
            max_targets=0,
            target_filter="area",
            multi_confirm=False,
            icon=MISLEAD_ID,
            delivery="buff",
            requires_los=False,
            description=(
                "Magic action (no slot). Move your Mislead illusory double up to "
                "twice your Speed; see and hear through its senses."
            ),
        ),
    }


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Auto-discovery hook for srd.spells_l4_l6."""
    abilities.update(build_ability_defs(definition))


def granted_followups(unit: Unit) -> Iterable[str]:
    """Grant Move Illusory Double while concentrating on Mislead."""
    if unit.concentrating_ability == MISLEAD_ID:
        return FOLLOWUP_IDS
    return ()


def mislead_double_speed_squares(caster: Unit) -> int:
    """Twice the caster's Speed in 5-ft squares (SRD 5.2 p. 150)."""
    from srd.mastery import effective_speed
    base = caster.model_copy(update={"movement_max": max(0, caster.speed_feet) / 5})
    return int(2 * effective_speed(base))


def active_mislead_double(caster: Unit) -> AreaEffect | None:
    """Return the caster's active Mislead illusory double AreaEffect, if concentrating."""
    if caster.hp <= 0 or caster.dead:
        return None
    if caster.concentrating_ability != MISLEAD_ID:
        return None
    for area in caster.area_effects:
        if area.ability_id == MISLEAD_ID:
            return area
    return None


def mislead_senses_origin(caster: Unit) -> tuple[int, int] | None:
    """Return `(x, y)` of the active Mislead double for remote sight/hearing, or None."""
    area = active_mislead_double(caster)
    if area is None:
        return None
    return (area.origin.x, area.origin.y)


def mislead_observer(caster: Unit) -> Unit | None:
    """A sensory viewpoint only. Never insert it into the combat roster."""
    origin = mislead_senses_origin(caster)
    if origin is None:
        return None
    position = caster.position.model_copy(update={"x": origin[0], "y": origin[1]})
    return caster.model_copy(update={"position": position})


def hears_through_double(listener: Unit, roster: list[Unit]) -> bool:
    """Silence at the listener's body does not silence distant ears."""
    from srd.wave_b import in_silence_sphere
    observer = mislead_observer(listener)
    if observer is None or not in_silence_sphere(listener, roster):
        return False
    if any("deafened" in s.get("conditions", ()) and s.get("spell") != "silence"
           for s in listener.status_sources):
        return False
    return not in_silence_sphere(observer, roster)
