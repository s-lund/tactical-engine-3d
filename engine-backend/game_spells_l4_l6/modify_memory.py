"""Combat resolver and lifecycle hooks for Modify Memory (TKT-89).

Source: Spell Descriptions → Modify Memory, rules/SRD_CC_v5.2.pdf, p. 150; see NOTICE.

Follows the exact #56 auto-discovery loader contract:
- `RESOLVERS` (`phase="mixin"`): `modify_memory` and `modify_memory_narrate`
- `on_damage(session, unit, amount, *, source=None, melee=False)`: ends spell immediately on any
  damage with NO memory altered.
- `on_end_concentration(session, caster_id, ability_id, *, full_duration_elapsed=False)`: commits
  modified memory ONLY if narration was completed and target understood caster's language.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, ImpactSpec, Unit, Vec2
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.hide import observer_can_see, would_have_los
from srd.saves import resolve_save
from srd.spells_l4_l6.modify_memory import (
    CAST_RANGE_SQUARES,
    MEMORY_EDIT_PRESETS,
    NARRATE_FOLLOWUP_ID,
    RESTORATION_SPELLS,
    SPELL_ID,
    HistoricalEvent,
    shares_language,
    validate_event_window,
)


def _chebyshev(a: Unit, b: Unit) -> int:
    return max(abs(a.position.x - b.position.x), abs(a.position.y - b.position.y))


def _clear_target_conditions(target: Unit) -> None:
    target.conditions = [
        c for c in target.conditions if c not in {SPELL_ID, "charmed", "incapacitated"}
    ]
    target.spell_modifiers.pop("modify_memory_pending", None)


def resolve_modify_memory(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: Any = (),
    *,
    aim: Vec2 | None = None,
    fighting: bool | None = None,
    event: HistoricalEvent | None = None,
    preset_id: str = "erase_intrusion",
) -> GameState:
    """Cast Modify Memory in combat (WIS save with Advantage when fighting; Charmed + Incapacitated)."""
    del aim
    if not targets:
        raise ValueError("Modify Memory requires one visible creature within 30 feet.")
    target: Unit = targets[0]
    if target.id == caster.id or target.controller == "scenery" or target.hp <= 0 or target.dead:
        raise ValueError("Modify Memory requires another living creature.")
    if _chebyshev(caster, target) > CAST_RANGE_SQUARES:
        raise ValueError("Target is beyond Modify Memory's 30-foot range.")
    botanical = getattr(session, "botanical_context", None)
    if not observer_can_see(caster, target, session.units.values(), botanical_context=botanical):
        raise ValueError("You must be able to see the target for Modify Memory.")
    if not would_have_los(caster, target, session.units.values(), botanical_context=botanical):
        raise ValueError("Line of sight is blocked to the target.")
    if preset_id not in MEMORY_EDIT_PRESETS:
        raise ValueError(f"Unknown Modify Memory preset: {preset_id}")
    rank = max(5, int(getattr(ability, "paid_slot_level", None) or ability.slot_level or 5))
    chosen_event = event or HistoricalEvent("combat_encounter", "Recent encounter", 0.0, 5)
    validate_event_window(chosen_event, rank)
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")

    # Atomic spend after all eligibility checks pass.
    session._spend_cast(caster, ability)

    is_fighting = (target.controller != caster.controller) if fighting is None else bool(fighting)
    dc = unit_spell_save_dc(caster, SPELL_ID)
    dice = Dice(session.rng)
    save = resolve_save(
        dice,
        target=target,
        score=target.wisdom,
        dc=dc,
        ability="WIS",
        advantage=is_fighting,
        source=caster,
        units=session.units.values(),
    )
    session._disarm()
    session.show_deployment_zone = False
    if save.success:
        session._push_log(
            "check",
            actor=caster.name,
            target=target.name,
            attack_name=ability.label,
            text=(
                f"{target.name} succeeds on WIS save ({save.total} vs DC {dc}"
                f"{', Advantage' if is_fighting else ''}) against Modify Memory."
            ),
        )
        return session.to_state()

    session._begin_concentration(caster, ability, [target])
    for cond in (SPELL_ID, "charmed", "incapacitated"):
        if cond not in target.conditions:
            target.conditions.append(cond)
    target.spell_modifiers["modify_memory_pending"] = {
        "caster_id": caster.id,
        "slot_level": rank,
        "event_id": chosen_event.event_id,
        "event_summary": chosen_event.summary,
        "preset_id": preset_id,
        "narration_completed": False,
        "interrupted": False,
        "understood_language": shares_language(caster, target),
    }
    session._push_log(
        "spell",
        actor=caster.name,
        target=target.name,
        attack_name=ability.label,
        text=(
            f"{target.name} fails WIS save ({save.total} vs DC {dc}) and is Charmed and "
            f"Incapacitated by Modify Memory (speak to alter memory before Concentration ends)."
        ),
    )
    session._queue_ability_playback(
        caster,
        target,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=SPELL_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=target.position.x, y=target.position.y),
            tiles=[Vec2(x=target.position.x, y=target.position.y)],
        ),
        target_ids=[target.id],
    )
    return session.to_state()


def resolve_modify_memory_narrate(
    session: Any,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    preset_id: str | None = None,
) -> GameState:
    """Finish describing the modified memory while concentrating; takes hold when spell ends."""
    del aim
    if caster.concentrating_ability != SPELL_ID:
        raise ValueError("You are not concentrating on Modify Memory.")
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")
    target = next(
        (
            u
            for u in session.units.values()
            if isinstance(u.spell_modifiers.get("modify_memory_pending"), dict)
            and u.spell_modifiers["modify_memory_pending"].get("caster_id") == caster.id
        ),
        None,
    )
    if target is None:
        raise ValueError("No Charmed Modify Memory target is available to narrate to.")
    pending = target.spell_modifiers["modify_memory_pending"]
    if preset_id is not None:
        if preset_id not in MEMORY_EDIT_PRESETS:
            raise ValueError(f"Unknown Modify Memory preset: {preset_id}")
        pending["preset_id"] = preset_id
    caster.action_available = False
    pending["narration_completed"] = True
    session._disarm()
    session._push_log(
        "spell",
        actor=caster.name,
        target=target.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} finishes describing the modified memory to {target.name}; "
            f"it will take hold when Modify Memory ends."
        ),
    )
    return session.to_state()


def interrupt_modify_memory(session: Any, target: Unit, *, reason: str) -> bool:
    """SRD p. 150: damage or being targeted by another spell ends Modify Memory with NO change."""
    pending = target.spell_modifiers.get("modify_memory_pending")
    if not isinstance(pending, dict):
        return False
    caster_id = str(pending.get("caster_id", ""))
    pending["interrupted"] = True
    pending["narration_completed"] = False
    _clear_target_conditions(target)
    caster = session.units.get(caster_id)
    if caster is not None and caster.concentrating_ability == SPELL_ID:
        caster.concentrating_ability = ""
        caster.concentration_target_ids = []
    session._push_log(
        "spell",
        actor=target.name,
        attack_name="Modify Memory",
        text=f"Modify Memory on {target.name} ends ({reason}); no memories are modified.",
    )
    return True


def on_damage(
    session: Any,
    unit: Unit,
    amount: int,
    *,
    source: Any = None,
    melee: bool = False,
) -> None:
    """Any damage to the Charmed target immediately ends Modify Memory with no memory altered."""
    del source, melee
    if amount > 0 and SPELL_ID in unit.conditions:
        interrupt_modify_memory(session, unit, reason="target took damage")


def on_end_concentration(
    session: Any,
    caster_id: str,
    ability_id: str,
    *,
    full_duration_elapsed: bool = False,
) -> None:
    """Commit the modified memory ONLY if narration finished cleanly and target understood caster."""
    del full_duration_elapsed
    if ability_id != SPELL_ID:
        return
    for unit in session.units.values():
        pending = unit.spell_modifiers.get("modify_memory_pending")
        if not isinstance(pending, dict) or pending.get("caster_id") != caster_id:
            continue
        completed = bool(pending.get("narration_completed")) and not bool(pending.get("interrupted"))
        understood = bool(pending.get("understood_language", True))
        preset = MEMORY_EDIT_PRESETS[str(pending["preset_id"])]
        _clear_target_conditions(unit)
        if completed and understood:
            memories = unit.spell_modifiers.setdefault("modified_memories", {})
            memories[str(pending["event_id"])] = {
                "event_id": str(pending["event_id"]),
                "true_summary": str(pending["event_summary"]),
                "preset_id": preset.preset_id,
                "mode": preset.mode,
                "modified_summary": preset.modified_summary,
                "illogical": preset.illogical,
                "active": not preset.illogical,
                "restored": False,
            }
            note = (
                "dismissed as a bad dream (illogical)"
                if preset.illogical
                else f"modified memory takes hold ({preset.mode})"
            )
            session._push_log(
                "spell",
                actor=unit.name,
                attack_name="Modify Memory",
                text=f"Modify Memory ends on {unit.name}: {note}.",
            )
        else:
            reason = "narration incomplete" if not completed else "target could not understand language"
            session._push_log(
                "spell",
                actor=unit.name,
                attack_name="Modify Memory",
                text=f"Modify Memory ends on {unit.name} ({reason}); no memories are altered.",
            )


def restore_unit_memory(target: Unit, event_id: str, *, spell_id: str) -> bool:
    """SRD p. 150: Remove Curse or Greater Restoration restores the creature's true memory."""
    if spell_id not in RESTORATION_SPELLS:
        raise ValueError("Only Remove Curse or Greater Restoration restores modified memories.")
    memories = target.spell_modifiers.get("modified_memories")
    if not isinstance(memories, dict) or event_id not in memories:
        return False
    memories[event_id]["active"] = False
    memories[event_id]["restored"] = True
    memories[event_id]["restored_by"] = spell_id
    return True


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_modify_memory,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{NARRATE_FOLLOWUP_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == NARRATE_FOLLOWUP_ID,
        resolve=resolve_modify_memory_narrate,
        group="c5_l4_l6",
        catalog_ids=(NARRATE_FOLLOWUP_ID,),
    ),
)

__all__ = [
    "RESOLVERS",
    "interrupt_modify_memory",
    "on_damage",
    "on_end_concentration",
    "resolve_modify_memory",
    "resolve_modify_memory_narrate",
    "restore_unit_memory",
]
