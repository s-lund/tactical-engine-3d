"""Combat resolver and inspection hooks for Seeming (TKT-94).

Spell Descriptions -> Seeming, rules/SRD_CC_v5.2.pdf, pp. 160-161:
  - Action, 30 ft (6 squares), 8 hours (4800 rounds, non-Concentration).
  - Willing targets automatically receive their assigned disguise preset.
  - Unwilling targets make a CHA save (`resolve_save` + `unit_spell_save_dc`):
    failed save gets disguised, successful save remains unchanged.
  - Underlying statistics never change.
  - Physical inspection reveals the disguise to the inspector; Study action
    makes an INT (Investigation) check vs spell save DC.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, ImpactSpec, Unit, Vec2
from srd.abilities import ability_modifier, observer_can_see, unit_spell_save_dc
from srd.c5_l4_l6_spells import get_spell_slots
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l4_l6.seeming import (
    SEEMING_DURATION_ROUNDS,
    SEEMING_ID,
    SEEMING_PRESETS,
    SEEMING_RANGE_SQUARES,
    SEEMING_STUDY_ID,
    SeemingDisguise,
    validate_seeming_preset,
)

if TYPE_CHECKING:
    from game import GameSession


def _choose_default_preset(caster: Unit, explicit_preset: str | None) -> str:
    if explicit_preset is not None:
        return validate_seeming_preset(explicit_preset)
    choice, _ = choose(
        caster,
        SEEMING_ID,
        "Seeming",
        "Choose a disguise preset (Skip cancels before spending).",
        [DecisionOption(id=pid, label=label) for pid, label in SEEMING_PRESETS.items()],
    )
    if choice == "skip":
        return "skip"
    return validate_seeming_preset(choice)


def _caster_can_see_target(session: Any, caster: Unit, target: Unit) -> bool:
    """SRD p. 160: 'each creature of your choice that you can see within range'."""
    if "blinded" in getattr(caster, "conditions", ()):
        return False
    if target.id == caster.id:
        return True
    if bool(getattr(target, "concealed", False)) and caster.id not in (
        getattr(target, "revealed_to", None) or ()
    ):
        return False
    return bool(
        observer_can_see(
            caster,
            target,
            session.units.values(),
            botanical_context=getattr(session, "botanical_context", None),
        )
    )


def _sync_seeming_study_presence(session: Any) -> None:
    """Surface `seeming_study` on observers while any creature is disguised by Seeming."""
    has_disguised = any(
        isinstance(u.spell_modifiers.get(SEEMING_ID), dict)
        and u.hp > 0
        and not u.dead
        for u in session.units.values()
    )
    for u in session.units.values():
        if u.controller == "scenery":
            continue
        if has_disguised:
            u.spell_modifiers["seeming_study_present"] = {"active": True}
        else:
            u.spell_modifiers.pop("seeming_study_present", None)


def resolve_seeming(
    session: GameSession,
    caster: Unit,
    ability: Any,
    targets: list[Unit] = (),  # type: ignore[assignment]
    *,
    aim: Vec2 | None = None,
    preset: str | None = None,
    disguises: dict[str, str] | None = None,
    dice: Any | None = None,
) -> GameState:
    """Cast Seeming (pp. 160-161, rules/SRD_CC_v5.2.pdf)."""
    del aim
    # Validate explicit per-recipient presets before spending anything.
    validated_map: dict[str, str] = {}
    if disguises:
        for uid, p in disguises.items():
            validated_map[uid] = validate_seeming_preset(p)
        default_preset = next(iter(validated_map.values()))
    else:
        chosen = _choose_default_preset(caster, preset)
        if chosen == "skip":
            session._disarm()
            return session.to_state()
        default_preset = chosen

    # Atomic slot pre-check before spending Action.
    min_rank = max(5, int(ability.slot_level or 5))
    requested = getattr(ability, "paid_slot_level", None)
    if requested is not None:
        if int(requested) < min_rank or get_spell_slots(caster, int(requested)) <= 0:
            raise ValueError(f"No level {requested} spell slot available.")
    elif not any(get_spell_slots(caster, lvl) > 0 for lvl in range(min_rank, 10)):
        raise ValueError(f"No level {min_rank}+ spell slot available.")

    # Gather visible recipients within 30 ft (6 squares) (SRD p. 160: "that you can see").
    default_self_cast = len(targets) == 1 and targets[0].id == caster.id and not validated_map
    if targets and not default_self_cast:
        recipients = list(targets)
        explicit_targets = True
    elif validated_map:
        recipients = [session.units[uid] for uid in validated_map if uid in session.units]
        explicit_targets = True
    else:
        recipients = [
            u
            for u in session.units.values()
            if u.controller == caster.controller
            and u.hp > 0
            and not u.dead
            and max(abs(u.position.x - caster.position.x), abs(u.position.y - caster.position.y))
            <= SEEMING_RANGE_SQUARES
            and _caster_can_see_target(session, caster, u)
        ]
        explicit_targets = False

    if not recipients:
        raise ValueError("No visible eligible creatures within 30 feet for Seeming.")
    for u in recipients:
        if max(abs(u.position.x - caster.position.x), abs(u.position.y - caster.position.y)) > SEEMING_RANGE_SQUARES:
            raise ValueError(f"{u.name} is outside Seeming's 30-foot range.")
        if explicit_targets and not _caster_can_see_target(session, caster, u):
            raise ValueError(f"{caster.name} cannot see {u.name} to target them with Seeming.")

    session._spend_l4_l6_cast(caster, ability)
    dc = unit_spell_save_dc(caster, ability.id)
    roller = dice if dice is not None else Dice(session.rng)
    affected_ids: list[str] = []

    for unit in recipients:
        if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
            continue
        unit_preset = validated_map.get(unit.id, default_preset)
        willing = unit.controller == caster.controller
        if not willing:
            save = resolve_save(
                roller,
                target=unit,
                score=unit.charisma,
                dc=dc,
                ability="CHA",
                source=caster,
                units=session.units.values(),
            )
            if save.success:
                session._push_log(
                    "check",
                    actor=unit.name,
                    attack_name=ability.label,
                    text=f"{unit.name} resists Seeming (CHA save {save.total} vs DC {dc}) and stays unchanged.",
                )
                continue
        disguise = SeemingDisguise(
            target_id=unit.id,
            caster_id=caster.id,
            spell_save_dc=dc,
            preset=unit_preset,
            rounds_left=SEEMING_DURATION_ROUNDS,
            disbelieved_by=[caster.id],
        )
        unit.spell_modifiers[SEEMING_ID] = disguise.to_dict()
        if "seeming_disguised" not in unit.conditions:
            unit.conditions.append("seeming_disguised")
        affected_ids.append(unit.id)

    _sync_seeming_study_presence(session)
    session._disarm()
    session.show_deployment_zone = False
    session._push_log(
        "buff",
        actor=caster.name,
        attack_name=ability.label,
        text=f"{caster.name} casts Seeming (8 hours), disguising {len(affected_ids)} creature(s).",
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=SEEMING_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=caster.position.x, y=caster.position.y),
        ),
        target_ids=affected_ids or [caster.id],
    )
    return session.to_state()


def physical_inspect_seeming(session: GameSession, inspector: Unit, target: Unit) -> bool:
    """Physical inspection always reveals a Seeming disguise to `inspector` (p. 161)."""
    raw = target.spell_modifiers.get(SEEMING_ID)
    if not isinstance(raw, dict):
        return False
    disbelieved: list[str] = raw.setdefault("disbelieved_by", [])
    if inspector.id not in disbelieved:
        disbelieved.append(inspector.id)
    session._push_log(
        "check",
        actor=inspector.name,
        target=target.name,
        attack_name="Physical Inspection (Seeming)",
        text=f"{inspector.name}'s hand passes through the illusory outfit on {target.name}, revealing the Seeming disguise.",
    )
    return True


def resolve_seeming_study(
    session: GameSession,
    examiner: Unit,
    _ability: Any = None,
    targets: list[Unit] = (),  # type: ignore[assignment]
    *,
    aim: Vec2 | None = None,
    dice: Any | None = None,
) -> GameState | bool:
    """Study action: INT (Investigation) check vs caster's spell save DC to discern Seeming."""
    del aim
    if not examiner.action_available:
        raise ValueError("Examining a Seeming disguise requires the Study action.")
    if not targets:
        raise ValueError("Choose a disguised creature to examine.")
    target = targets[0]
    raw = target.spell_modifiers.get(SEEMING_ID)
    if not isinstance(raw, dict):
        raise ValueError(f"{target.name} is not disguised by Seeming.")
    session._consume_action(examiner, magic=False)
    dc = int(raw.get("spell_save_dc", 15))
    roller = dice if dice is not None else Dice(session.rng)
    prof = examiner.proficiency_bonus if "investigation" in getattr(examiner, "skills", []) else 0
    total = roller.roll(1, 20) + ability_modifier(examiner.intelligence) + prof
    succeeded = total >= dc
    disbelieved: list[str] = raw.setdefault("disbelieved_by", [])
    if succeeded and examiner.id not in disbelieved:
        disbelieved.append(examiner.id)
    session._push_log(
        "check",
        actor=examiner.name,
        target=target.name,
        attack_name="Study (Seeming)",
        text=(
            f"{examiner.name} {'recognizes' if succeeded else 'is fooled by'} "
            f"{target.name}'s Seeming disguise (Investigation {total} vs DC {dc})."
        ),
    )
    if _ability is not None:
        session._disarm()
        return session.to_state()
    return succeeded


def on_turn_end(session: GameSession, unit: Unit) -> None:
    """Tick 8-hour Seeming duration on `unit` and clear when expired."""
    raw = unit.spell_modifiers.get(SEEMING_ID)
    if not isinstance(raw, dict):
        return
    rem = max(0, int(raw.get("rounds_left", 0)) - 1)
    raw["rounds_left"] = rem
    if rem <= 0:
        unit.spell_modifiers.pop(SEEMING_ID, None)
        unit.conditions = [c for c in unit.conditions if c != "seeming_disguised"]
        _sync_seeming_study_presence(session)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SEEMING_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SEEMING_ID,
        resolve=resolve_seeming,
        group="c5_l4_l6",
        catalog_ids=(SEEMING_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{SEEMING_STUDY_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SEEMING_STUDY_ID,
        resolve=resolve_seeming_study,
        group="c5_l4_l6",
        catalog_ids=(SEEMING_STUDY_ID,),
    ),
)
