"""Combat resolver and turn/concentration hooks for Flesh to Stone (SRD 5.2, p. 133).

Rules baseline:
- Spell Descriptions -> Flesh to Stone, rules/SRD_CC_v5.2.pdf, p. 133.
See NOTICE for verbatim CC-BY-4.0 attribution.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit, Vec2
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.spells_l4_l6.flesh_to_stone import (
    DURATION_ROUNDS,
    PERMANENT_STATUS_SPELL_ID,
    RANGE_FEET,
    SAVE_THRESHOLD,
    SPELL_ID,
    advance_flesh_to_stone_save,
    is_construct_immune,
)
from srd.status import remove_status, sync_status

_SLOW_MOD_KEY = "flesh_to_stone_slow"


def _chebyshev_feet(a: Unit, b: Unit) -> int:
    return max(abs(a.position.x - b.position.x), abs(a.position.y - b.position.y)) * 5


def _caster_can_see_target(session: Any, caster: Unit, target: Unit) -> bool:
    """SRD 5.2 p. 133: 'You attempt to turn one creature that you can see within range into stone.'"""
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


def resolve_flesh_to_stone(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Flesh to Stone (SRD 5.2, p. 133): Action, 60 ft, Conc up to 1 min."""
    del aim
    if not targets:
        raise ValueError("Flesh to Stone requires a visible creature target within 60 feet.")
    target = targets[0]
    if target.dead or target.hp <= 0:
        raise ValueError("Flesh to Stone requires a living creature target.")
    if not _caster_can_see_target(session, caster, target):
        raise ValueError("Flesh to Stone requires a creature that you can see within range.")
    if _chebyshev_feet(caster, target) > RANGE_FEET:
        raise ValueError("Target is out of range for Flesh to Stone (60 feet).")

    session._spend_l4_l6_cast(caster, ability)
    session._disarm()
    session.show_deployment_zone = False

    dc = unit_spell_save_dc(caster, SPELL_ID)
    if is_construct_immune(target):
        succeeded = True
        save_note = "Construct automatically succeeds on the saving throw"
    else:
        save = resolve_save(
            Dice(session.rng),
            score=target.constitution,
            dc=dc,
            ability="CON",
            target=target,
            source=caster,
            units=list(session.units.values()),
        )
        succeeded = save.success
        save_note = f"CON save {save.total} vs DC {dc}"

    if succeeded:
        # SRD p. 133: On a successful save, Speed is 0 until the start of the caster's next turn.
        target.spell_modifiers[_SLOW_MOD_KEY] = {
            "caster_id": caster.id,
            "active": True,
        }
        target.movement_remaining = 0.0
        session._push_log(
            "spell",
            actor=caster.name,
            attack_name="Flesh to Stone",
            text=f"{target.name} resists Flesh to Stone ({save_note}); Speed is 0 until {caster.name}'s next turn.",
        )
        return session.to_state()

    # Failed initial save: Restrained for the duration (Concentration, up to 10 rounds).
    session._begin_concentration(caster, ability, [target])
    session._add_status(
        caster,
        target,
        SPELL_ID,
        ["restrained"],
        rounds=DURATION_ROUNDS,
        concentration=True,
    )
    target.spell_modifiers[SPELL_ID] = {
        "caster_id": caster.id,
        "phase": "restrained",
        "successes": 0,
        "failures": 0,
        "rounds_remaining": DURATION_ROUNDS,
        "permanent": False,
    }
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Flesh to Stone",
        text=f"{target.name} fails Flesh to Stone ({save_note}) and is Restrained as its body begins to harden.",
    )
    return session.to_state()


def on_turn_start(session: Any, unit: Unit) -> None:
    """Clear initial-save Speed=0 at caster's next turn start, enforce Speed=0 on target's turn, and tick full 1-min duration."""
    # Clear Speed=0 debuffs cast by `unit` at the start of `unit`'s next turn.
    for other in session.units.values():
        slow = other.spell_modifiers.get(_SLOW_MOD_KEY)
        if isinstance(slow, dict) and slow.get("caster_id") == unit.id:
            other.spell_modifiers.pop(_SLOW_MOD_KEY, None)

    # Enforce Speed=0 if `unit` still has the initial-save slow active on its own turn.
    own_slow = unit.spell_modifiers.get(_SLOW_MOD_KEY)
    if isinstance(own_slow, dict) and own_slow.get("active"):
        unit.movement_remaining = 0.0

    # Track full 1-minute (10-round) Concentration duration on caster's turn start.
    if unit.concentrating_ability == SPELL_ID:
        for other in list(session.units.values()):
            state = other.spell_modifiers.get(SPELL_ID)
            if not isinstance(state, dict) or state.get("caster_id") != unit.id:
                continue
            if state.get("permanent"):
                continue
            rem = int(state.get("rounds_remaining", DURATION_ROUNDS)) - 1
            state["rounds_remaining"] = rem
            if rem <= 0:
                session._end_concentration(unit.id, full_duration_elapsed=True)
                break


def on_turn_end(session: Any, unit: Unit) -> None:
    """SRD p. 133: Restrained target repeats CON save at the end of each of its turns (3 successes ends; 3 failures Petrifies)."""
    if unit.dead or unit.hp <= 0:
        return
    state = unit.spell_modifiers.get(SPELL_ID)
    if not isinstance(state, dict) or state.get("phase") != "restrained":
        return
    caster_id = str(state.get("caster_id", ""))
    caster = session.units.get(caster_id)
    if caster is None or caster.dead or caster.hp <= 0 or caster.concentrating_ability != SPELL_ID:
        return

    dc = unit_spell_save_dc(caster, SPELL_ID)
    save = resolve_save(
        Dice(session.rng),
        score=unit.constitution,
        dc=dc,
        ability="CON",
        target=unit,
        source=caster,
        units=list(session.units.values()),
    )
    outcome = advance_flesh_to_stone_save(state, succeeded=save.success)
    if outcome == "ended":
        unit.spell_modifiers.pop(SPELL_ID, None)
        session._push_log(
            "check",
            actor=unit.name,
            attack_name="Flesh to Stone",
            text=(
                f"{unit.name} succeeds on its Flesh to Stone CON save ({save.total} vs DC {dc}; "
                f"{SAVE_THRESHOLD}/{SAVE_THRESHOLD} successes) and breaks free."
            ),
        )
        session._end_concentration(caster.id, full_duration_elapsed=False)
    elif outcome == "petrified":
        remove_status(unit, spell=SPELL_ID, source=caster.id)
        session._add_status(
            caster,
            unit,
            SPELL_ID,
            ["petrified"],
            rounds=max(1, int(state.get("rounds_remaining", 1))),
            concentration=True,
        )
        session._push_log(
            "spell",
            actor=unit.name,
            attack_name="Flesh to Stone",
            text=(
                f"{unit.name} fails its Flesh to Stone CON save ({save.total} vs DC {dc}; "
                f"{SAVE_THRESHOLD}/{SAVE_THRESHOLD} failures) and is Petrified!"
            ),
        )
    else:
        session._push_log(
            "check",
            actor=unit.name,
            attack_name="Flesh to Stone",
            text=(
                f"{unit.name} {'succeeds' if save.success else 'fails'} its Flesh to Stone CON save "
                f"({save.total} vs DC {dc}; {state['successes']}S/{state['failures']}F)."
            ),
        )


def on_end_concentration(
    session: Any,
    caster_id: str,
    ability_id: str,
    *,
    full_duration_elapsed: bool = False,
) -> None:
    """Handle early Concentration interruption vs full 1-minute permanence (SRD p. 133)."""
    if ability_id != SPELL_ID:
        return
    caster = session.units.get(caster_id)
    side = caster.controller if caster is not None else "player"
    for unit in session.units.values():
        state = unit.spell_modifiers.get(SPELL_ID)
        if not isinstance(state, dict) or state.get("caster_id") != caster_id:
            continue
        if full_duration_elapsed and state.get("phase") == "petrified":
            # SRD p. 133: Maintaining Concentration for the full 1-minute duration makes
            # Petrified permanent until ended by Greater Restoration or similar magic.
            # Store under PERMANENT_STATUS_SPELL_ID so game._end_concentration's subsequent
            # remove_status(..., spell="flesh_to_stone") preserves the permanent condition.
            remove_status(unit, spell=SPELL_ID, source=caster_id)
            unit.status_sources.append(
                {
                    "spell": PERMANENT_STATUS_SPELL_ID,
                    "source": caster_id,
                    "side": side,
                    "conditions": ["petrified"],
                    "rounds": 0,
                    "concentration": False,
                    "permanent": True,
                }
            )
            sync_status(unit)
            state["phase"] = "petrified_permanent"
            state["permanent"] = True
            session._push_log(
                "spell",
                actor=unit.name,
                attack_name="Flesh to Stone",
                text=f"Flesh to Stone completes its full duration: {unit.name} is permanently Petrified until cured by Greater Restoration.",
            )
        else:
            # Concentration broke early or target never reached 3 failures -> effect ends cleanly.
            unit.spell_modifiers.pop(SPELL_ID, None)
            remove_status(unit, spell=SPELL_ID, source=caster_id)


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=237,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_flesh_to_stone,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
)
