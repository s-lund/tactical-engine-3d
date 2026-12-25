"""Combat resolver and runtime hooks for Dominate Beast (TKT-70).

Spell Descriptions -> Dominate Beast, rules/SRD_CC_v5.2.pdf, p. 125:
  - One Beast you can see within 60 feet makes a WIS save (Advantage if you or
    your allies are fighting it) or is Charmed and temporarily controlled.
  - Telepathic commands on your turn (no action required, no extra slot).
  - Commanding the target to take a Reaction spends both the caster's Reaction
    and the target's Reaction.
  - Whenever the target takes damage, it repeats the WIS save, ending the spell
    on itself on a success.
  - Upcast duration: L4 1 min (10r), L5 10 min (100r), L6 1h (600r), L7+ 8h (4800r).
  - Ending Concentration restores original ownership and clears conditions.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from srd.saves import resolve_save
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import DecisionOption, GameState, ImpactSpec, Unit, Vec2
from srd.c5_l4_l6_spells import get_spell_slots
from srd.dice import Dice
from srd.abilities import unit_spell_save_dc
from srd.spells_l4_l6.dominate_beast import (
    DOMINATE_BEAST_COMMAND_ID,
    DOMINATE_BEAST_COMMANDS,
    DOMINATE_BEAST_ID,
    DOMINATE_BEAST_REACTION_ID,
    dominate_beast_duration_rounds,
    is_beast_target,
)
from srd.status import remove_status

if TYPE_CHECKING:
    from game import GameSession


def _is_fighting_target(session: GameSession, caster: Unit, target: Unit) -> bool:
    """True when caster or allies are actively fighting `target` (grants WIS save Advantage)."""
    if getattr(target, "bystander", False):
        return False
    if target.controller == caster.controller:
        return False
    return getattr(session, "mode", "combat") == "combat"


def _find_dominated_beast(session: GameSession, caster: Unit) -> Unit | None:
    if caster.concentrating_ability != DOMINATE_BEAST_ID:
        return None
    for tid in list(caster.concentration_target_ids):
        unit = session.units.get(tid)
        if unit is not None and isinstance(unit.spell_modifiers.get(DOMINATE_BEAST_ID), dict):
            return unit
    return None


def end_dominate_beast(session: GameSession, target: Unit) -> None:
    """Restore original controller and clear Dominate Beast conditions on `target`."""
    meta = target.spell_modifiers.pop(DOMINATE_BEAST_ID, None)
    caster_id = meta.get("caster_id") if isinstance(meta, dict) else None
    if isinstance(meta, dict) and meta.get("original_controller"):
        target.controller = str(meta["original_controller"])
    remove_status(target, spell=DOMINATE_BEAST_ID)
    target.conditions = [c for c in target.conditions if c not in {"dominated", "charmed"}]
    if caster_id:
        caster = session.units.get(str(caster_id))
        if caster is not None and caster.concentrating_ability == DOMINATE_BEAST_ID:
            caster.concentration_target_ids = [
                tid for tid in caster.concentration_target_ids if tid != target.id
            ]
            if not caster.concentration_target_ids:
                caster.concentrating_ability = None


def resolve_dominate_beast(
    session: GameSession,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
    dice: Any | None = None,
) -> GameState:
    """Cast Dominate Beast on a Beast within 60 ft (p. 125, rules/SRD_CC_v5.2.pdf)."""
    del aim
    if not targets:
        raise ValueError("Choose a Beast within 60 feet to dominate.")
    target = targets[0]
    if not is_beast_target(target):
        raise ValueError("Dominate Beast only affects a Beast.")

    # Atomic slot pre-check before spending Action.
    min_rank = max(4, int(ability.slot_level or 4))
    requested = getattr(ability, "paid_slot_level", None)
    if requested is not None:
        if int(requested) < min_rank or get_spell_slots(caster, int(requested)) <= 0:
            raise ValueError(f"No level {requested} spell slot available.")
    elif not any(get_spell_slots(caster, lvl) > 0 for lvl in range(min_rank, 10)):
        raise ValueError(f"No level {min_rank}+ spell slot available.")

    rank = session._spend_l4_l6_cast(caster, ability)
    duration = dominate_beast_duration_rounds(rank)
    session._disarm()
    session.show_deployment_zone = False

    if session._is_blocked_by_globe_of_invulnerability(caster, rank, set(target.occupied_cells())):
        return session.to_state()
    if "charmed" in target.condition_immunities:
        session._push_log(
            "check",
            actor=target.name,
            attack_name=ability.label,
            text=f"{target.name} is immune to Charmed.",
        )
        return session.to_state()

    roller = dice if dice is not None else Dice(session.rng)
    dc = unit_spell_save_dc(caster, ability.id)
    fighting = _is_fighting_target(session, caster, target)
    save = resolve_save(
        roller,
        target=target,
        score=target.wisdom,
        dc=dc,
        ability="WIS",
        advantage=fighting,
        condition="charmed",
        source=caster,
        units=session.units.values(),
    )
    if not save.success:
        session._begin_concentration(caster, ability, [target])
        caster.concentration_rounds_left = duration
        orig_controller = target.controller
        target.spell_modifiers[DOMINATE_BEAST_ID] = {
            "caster_id": caster.id,
            "original_controller": orig_controller,
            "command": "protect_self",
            "slot_level": rank,
            "duration_rounds": duration,
        }
        target.controller = caster.controller
        session._add_status(
            caster,
            target,
            DOMINATE_BEAST_ID,
            ["dominated", "charmed"],
            rounds=duration,
            concentration=True,
        )
        session._push_log(
            "save",
            actor=caster.name,
            target=target.name,
            attack_name=ability.label,
            text=(
                f"{target.name} fails WIS save ({save.total} vs DC {dc}"
                f"{', Advantage' if fighting else ''}) and is Dominated by {caster.name} "
                f"for {duration} rounds!"
            ),
        )
        outcome = "hit"
    else:
        session._push_log(
            "check",
            actor=target.name,
            attack_name=ability.label,
            text=(
                f"{target.name} resists Dominate Beast ({save.total} vs DC {dc}"
                f"{', Advantage' if fighting else ''})."
            ),
        )
        outcome = "miss"

    session._queue_ability_playback(
        caster,
        target,
        ability=ability,
        outcome=outcome,
        impact=ImpactSpec(
            style="buff",
            asset=DOMINATE_BEAST_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=target.position.x, y=target.position.y),
        ),
        target_ids=[target.id],
    )
    return session.to_state()


def resolve_dominate_beast_command(
    session: GameSession,
    caster: Unit,
    _ability: Any = None,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    command: str | None = None,
) -> GameState:
    """Issue a telepathic command to the dominated Beast (no action required, no slot)."""
    del aim
    target = _find_dominated_beast(session, caster)
    if target is None:
        raise ValueError("You are not concentrating on Dominate Beast.")
    if command is not None:
        chosen = command.strip().lower()
        if chosen not in DOMINATE_BEAST_COMMANDS:
            raise ValueError(
                f"Command must be one of {DOMINATE_BEAST_COMMANDS}, got {command!r}."
            )
    else:
        choice, _ = choose(
            caster,
            DOMINATE_BEAST_COMMAND_ID,
            "Command Dominated Beast",
            "Issue a telepathic command (no action required; Skip cancels).",
            [
                DecisionOption(id="attack", label="Attack nearest enemy"),
                DecisionOption(id="move", label="Move to position"),
                DecisionOption(id="defend", label="Protect yourself (Dodge)"),
                DecisionOption(id="fetch", label="Fetch object / retrieve"),
            ],
        )
        if choice == "skip":
            return session.to_state()
        chosen = choice
    target.spell_modifiers[DOMINATE_BEAST_ID]["command"] = chosen
    session._push_log(
        "buff",
        actor=caster.name,
        target=target.name,
        attack_name="Dominate Beast",
        text=f"{caster.name} telepathically commands {target.name}: {chosen.title()}.",
    )
    return session.to_state()


def resolve_dominate_beast_reaction(
    session: GameSession,
    caster: Unit,
    _ability: Any = None,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Command the dominated Beast to take a Reaction (costs BOTH caster & target Reaction)."""
    del aim
    target = _find_dominated_beast(session, caster)
    if target is None:
        raise ValueError("You are not concentrating on Dominate Beast.")
    if not caster.reaction_available:
        raise ValueError("Commanding your dominated Beast's Reaction requires your own Reaction.")
    if not target.reaction_available:
        raise ValueError(f"{target.name} has already used its Reaction this round.")
    caster.reaction_available = False
    target.reaction_available = False
    target.spell_modifiers[DOMINATE_BEAST_ID]["commanded_reaction_used"] = True
    session._push_log(
        "buff",
        actor=caster.name,
        target=target.name,
        attack_name="Dominate Beast",
        text=f"{caster.name} spends a Reaction to command {target.name} to take a Reaction.",
    )
    return session.to_state()


def on_damage(
    session: GameSession,
    unit: Unit,
    amount: int,
    *,
    source: Any = None,
    melee: bool = False,
    dice: Any | None = None,
) -> None:
    """Whenever the dominated Beast takes damage, it repeats the WIS save (ends on success)."""
    del source, melee
    if amount <= 0 or unit.hp <= 0 or unit.dead:
        return
    meta = unit.spell_modifiers.get(DOMINATE_BEAST_ID)
    if not isinstance(meta, dict):
        return
    caster = session.units.get(str(meta.get("caster_id", "")))
    if caster is None:
        end_dominate_beast(session, unit)
        return
    dc = unit_spell_save_dc(caster, DOMINATE_BEAST_ID)
    roller = dice if dice is not None else Dice(session.rng)
    save = resolve_save(
        roller,
        target=unit,
        score=unit.wisdom,
        dc=dc,
        ability="WIS",
        condition="charmed",
        source=caster,
        units=session.units.values(),
    )
    if save.success:
        end_dominate_beast(session, unit)
        session._push_log(
            "save",
            actor=unit.name,
            attack_name="Dominate Beast",
            text=f"{unit.name} takes damage and succeeds on WIS save ({save.total} vs DC {dc}) — Dominate Beast ends!",
        )
    else:
        session._push_log(
            "save",
            actor=unit.name,
            attack_name="Dominate Beast",
            text=f"{unit.name} takes damage but fails repeat WIS save ({save.total} vs DC {dc}) — still Dominated.",
        )


def on_end_concentration(
    session: GameSession,
    caster_id: str,
    ability_id: str,
    *,
    full_duration_elapsed: bool = False,
) -> None:
    """Restore ownership and clear Dominate Beast when Concentration ends."""
    del full_duration_elapsed
    if ability_id != DOMINATE_BEAST_ID:
        return
    for unit in list(session.units.values()):
        meta = unit.spell_modifiers.get(DOMINATE_BEAST_ID)
        if isinstance(meta, dict) and str(meta.get("caster_id", "")) == str(caster_id):
            end_dominate_beast(session, unit)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{DOMINATE_BEAST_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == DOMINATE_BEAST_ID,
        resolve=resolve_dominate_beast,
        group="c5_l4_l6",
        catalog_ids=(DOMINATE_BEAST_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{DOMINATE_BEAST_COMMAND_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == DOMINATE_BEAST_COMMAND_ID,
        resolve=resolve_dominate_beast_command,
        group="c5_l4_l6",
        catalog_ids=(DOMINATE_BEAST_COMMAND_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{DOMINATE_BEAST_REACTION_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == DOMINATE_BEAST_REACTION_ID,
        resolve=resolve_dominate_beast_reaction,
        group="c5_l4_l6",
        catalog_ids=(DOMINATE_BEAST_REACTION_ID,),
    ),
)
