"""Combat runtime resolver and trigger hooks for Level 6 Contingency (`contingency`, TKT-98).

Canonical rules sources (`rules/SRD_CC_v5.2.pdf`; attribution in repo-root NOTICE):
- Spell Descriptions -> Contingency, `rules/SRD_CC_v5.2.pdf`, p. 119
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105

Responsibilities:
1. Fail-closed combat `ResolverEntry` (`c5_l4_l6:contingency`, `phase="mixin"`) rejecting
   10-minute combat casting before mutating Actions or spell slots.
2. Automatic combat trigger checks (`on_damage`, `on_turn_start`, `on_turn_end`,
   `on_unit_moved`) sharing the single backend 10-day clock (`campaign_round_origin`),
   ending `Contingency` immediately without firing if the 1,500+ GP personal statuette
   is ever removed from the caster's person or if 10 days expire, and otherwise firing
   the stored L1-L5 Action spell **only on the caster** and **at most once**.
"""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit, Vec2
from srd.abilities import ABILITIES, spellcasting_modifier
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.dice import Dice
from srd.spells_l4_l6.contingency import (
    CONTINGENCY_DISABLED_REASON,
    CONTINGENCY_ENDED_MOD_KEY,
    CONTINGENCY_MOD_KEY,
    SPELL_ID,
    ContingencyState,
    set_statuette_on_person,
    statuette_on_person,
)
from srd.status import remove_status, sync_status

if TYPE_CHECKING:
    from game import GameSession


def resolve_contingency_combat(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Reject combat casting of Contingency (10-minute casting time, SRD 5.2 p. 105 & p. 119)."""
    del session, caster, ability, aim
    raise ValueError(CONTINGENCY_DISABLED_REASON)


def current_combat_round(session: GameSession) -> int:
    origin = int(getattr(session, "campaign_round_origin", 0) or 0)
    combat_round = max(1, int(getattr(session, "round", 1) or 1))
    return origin + (combat_round - 1)


def _hostile_within_5ft(session: GameSession, unit: Unit) -> bool:
    ux, uy = unit.position.x, unit.position.y
    for other in session.units.values():
        if other.id == unit.id or other.dead or other.hp <= 0 or other.controller == "scenery":
            continue
        if getattr(other, "bystander", False):
            continue
        if other.controller != unit.controller:
            if max(abs(ux - other.position.x), abs(uy - other.position.y)) <= 1:
                return True
    return False


def _is_submerged_in_combat(session: GameSession, unit: Unit) -> bool:
    if getattr(unit, "submerged", False):
        return True
    depth = str(getattr(session, "water_depth", "") or getattr(session, "arena_water_depth", "") or "").lower()
    return depth in {"deep", "submerged", "underwater"}


def trigger_matches_combat(
    session: GameSession,
    unit: Unit,
    trigger_id: str,
    *,
    event: str,
    amount: int = 0,
) -> bool:
    """Evaluate deterministic trigger predicates from `CONTINGENCY_TRIGGERS`."""
    if trigger_id == "on_damaged":
        return event == "damage" and amount > 0
    if trigger_id == "hp_half_or_below":
        return unit.hp_max > 0 and unit.hp <= (unit.hp_max // 2)
    if trigger_id == "hp_quarter_or_below":
        return unit.hp_max > 0 and unit.hp <= max(1, unit.hp_max // 4)
    if trigger_id == "combat_starts":
        return event in {"combat_start", "turn_start"}
    if trigger_id == "turn_start_engaged":
        return event == "turn_start" and _hostile_within_5ft(session, unit)
    if trigger_id == "charmed_or_frightened":
        return any(c in unit.conditions for c in ("charmed", "frightened"))
    if trigger_id == "restrained_or_grappled":
        return any(c in unit.conditions for c in ("restrained", "grappled"))
    if trigger_id == "engulfed_in_water":
        return _is_submerged_in_combat(session, unit)
    return False


def _end_contingency_without_firing(
    session: GameSession,
    unit: Unit,
    state: ContingencyState,
    *,
    reason: str,
    log_text: str,
) -> None:
    unit.spell_modifiers.pop(CONTINGENCY_MOD_KEY, None)
    unit.spell_modifiers[CONTINGENCY_ENDED_MOD_KEY] = {
        "contingency_id": state.contingency_id,
        "reason": reason,
        "round": current_combat_round(session),
        "spell_id": state.contingent_spell_id,
        "trigger_id": state.trigger_id,
    }
    if hasattr(session, "_push_log"):
        session._push_log("buff", actor=unit.name, text=log_text)


def drop_statuette_in_combat(session: GameSession, unit: Unit) -> bool:
    """Remove the 1,500+ GP personal statuette from `unit`'s person, ending any active Contingency."""
    set_statuette_on_person(unit, False)
    raw = unit.spell_modifiers.get(CONTINGENCY_MOD_KEY)
    if not isinstance(raw, dict):
        return False
    state = ContingencyState.from_dict(raw)
    _end_contingency_without_firing(
        session,
        unit,
        state,
        reason="lost_component",
        log_text=(
            f"Contingency on {unit.name} ends immediately because the gem-encrusted statuette "
            "is no longer on their person."
        ),
    )
    return True


def _apply_self_spell_fallback(
    session: GameSession,
    caster: Unit,
    state: ContingencyState,
) -> None:
    """Deterministic self-only fallback for mode-choice spells (`fire_shield`, `protection_from_energy`)."""
    sid = state.contingent_spell_id
    slot = state.contingent_slot_level
    roller = Dice(session.rng)
    if sid == "false_life":
        # SRD 5.2 p. 130: 2d4 + 4 Temporary Hit Points (+5 per slot level above 1).
        thp = roller.roll(2, 4) + 4 + 5 * max(0, slot - 1)
        caster.temp_hp = max(caster.temp_hp, thp)
        return
    if sid == "fire_shield":
        mode = state.spell_mode if state.spell_mode in {"warm", "chill"} else "warm"
        res = "cold" if mode == "warm" else "fire"
        remove_status(caster, spell="fire_shield")
        caster.status_sources.append({
            "spell": "fire_shield",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["fire_shield"],
            "rounds": 100,
            "concentration": False,
            "slot": slot,
        })
        caster.timed_conditions["fire_shield"] = 100
        caster.spell_modifiers["fire_shield"] = {"mode": mode, "resistance": res}
        if res not in caster.damage_resistances:
            caster.damage_resistances.append(res)
        sync_status(caster)
        return
    if sid == "protection_from_energy":
        energy = (
            state.spell_mode
            if state.spell_mode in {"acid", "cold", "fire", "lightning", "thunder"}
            else "fire"
        )
        if hasattr(session, "_end_concentration") and caster.concentrating_ability:
            session._end_concentration(caster.id, caster.concentrating_ability)
        caster.concentrating_ability = "protection_from_energy"
        caster.concentration_rounds_left = 600
        caster.concentration_target_ids = [caster.id]
        remove_status(caster, spell="protection_from_energy")
        caster.status_sources.append({
            "spell": "protection_from_energy",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["protection_from_energy"],
            "rounds": 600,
            "concentration": True,
            "slot": slot,
        })
        caster.spell_modifiers["protection_from_energy"] = {"damage_type": energy}
        if energy not in caster.damage_resistances:
            caster.damage_resistances.append(energy)
        sync_status(caster)
        return
    if sid == "cure_wounds":
        # SRD 5.2 p. 121: 2d8 + spellcasting ability modifier (+2d8 per slot above 1).
        dice_n = 2 * max(1, slot)
        healed = roller.roll(dice_n, 8) + spellcasting_modifier(caster)
        caster.hp = min(caster.hp_max, caster.hp + max(1, healed))
        return
    # Generic self-status fallback using AbilityDef duration/concentration.
    ab = ABILITIES[sid]
    dur = max(1, int(ab.duration_rounds or 10))
    if ab.concentration:
        if hasattr(session, "_end_concentration") and caster.concentrating_ability:
            session._end_concentration(caster.id, caster.concentrating_ability)
        caster.concentrating_ability = sid
        caster.concentration_rounds_left = dur
        caster.concentration_target_ids = [caster.id]
    remove_status(caster, spell=sid)
    caster.status_sources.append({
        "spell": sid,
        "source": caster.id,
        "side": caster.controller,
        "conditions": [sid],
        "rounds": dur,
        "concentration": bool(ab.concentration),
        "slot": slot,
    })
    caster.timed_conditions[sid] = dur
    sync_status(caster)


def apply_contingent_spell_in_combat(
    session: GameSession,
    caster: Unit,
    state: ContingencyState,
) -> None:
    """Execute `state.contingent_spell_id` ONLY on `caster` with zero extra slot or Action cost."""
    from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY

    sid = state.contingent_spell_id
    if sid in {"fire_shield", "protection_from_energy", "false_life"}:
        _apply_self_spell_fallback(session, caster, state)
        return

    ability = ABILITIES.get(sid)
    if ability is None:
        return
    upcast_ability = replace(ability, slot_level=state.contingent_slot_level)

    saved_action = caster.action_available
    saved_bonus = caster.bonus_available
    saved_reaction = caster.reaction_available
    saved_slots = {r: get_spell_slots(caster, r) for r in range(1, 7)}
    saved_pending = getattr(session, "_pending", None)
    saved_units = session.units

    try:
        caster.action_available = True
        set_spell_slots(caster, state.contingent_slot_level, max(1, saved_slots[state.contingent_slot_level]))
        # Scope `session.units` exclusively to `caster` so multi-ally spells (e.g. Water Breathing,
        # Aid, Bless, upcast Fly/Invisibility) take effect ONLY on `caster` (SRD 5.2 p. 119).
        session.units = {caster.id: caster}
        dispatched = False
        for phase in ("early", "mixin", "special", "core"):
            res = DEFAULT_ABILITY_REGISTRY.dispatch(
                session,
                caster,
                upcast_ability,
                [caster],
                phase=phase,
            )
            if res is not None:
                dispatched = True
                break
        if not dispatched:
            _apply_self_spell_fallback(session, caster, state)
    except Exception:
        _apply_self_spell_fallback(session, caster, state)
    finally:
        merged = dict(saved_units)
        merged[caster.id] = caster
        session.units = merged
        caster.action_available = saved_action
        caster.bonus_available = saved_bonus
        caster.reaction_available = saved_reaction
        for rank, count in saved_slots.items():
            set_spell_slots(caster, rank, count)
        if saved_pending is not None:
            session._pending = saved_pending


def evaluate_combat_contingency(
    session: GameSession,
    unit: Unit,
    *,
    event: str,
    amount: int = 0,
) -> dict[str, Any] | None:
    """Check component, 10-day clock, and trigger for `unit`; fire at most once."""
    raw = unit.spell_modifiers.get(CONTINGENCY_MOD_KEY)
    if not isinstance(raw, dict) or unit.dead:
        return None
    state = ContingencyState.from_dict(raw)

    if not statuette_on_person(unit):
        _end_contingency_without_firing(
            session,
            unit,
            state,
            reason="lost_component",
            log_text=(
                f"Contingency on {unit.name} ends without firing because the 1,500 gp statuette "
                "is not on their person."
            ),
        )
        return None

    now_round = current_combat_round(session)
    if now_round >= state.expires_round:
        _end_contingency_without_firing(
            session,
            unit,
            state,
            reason="expired",
            log_text=f"Contingency on {unit.name} expires after 10 days.",
        )
        return None

    if not trigger_matches_combat(session, unit, state.trigger_id, event=event, amount=amount):
        return None

    # Atomically consume Contingency BEFORE executing so it can never fire twice.
    unit.spell_modifiers.pop(CONTINGENCY_MOD_KEY, None)
    outcome = {
        "contingency_id": state.contingency_id,
        "reason": "triggered",
        "round": now_round,
        "spell_id": state.contingent_spell_id,
        "slot_level": state.contingent_slot_level,
        "trigger_id": state.trigger_id,
    }
    unit.spell_modifiers[CONTINGENCY_ENDED_MOD_KEY] = outcome
    apply_contingent_spell_in_combat(session, unit, state)
    if hasattr(session, "_push_log"):
        ab = ABILITIES.get(state.contingent_spell_id)
        lbl = ab.label if ab is not None else state.contingent_spell_id
        session._push_log(
            "buff",
            actor=unit.name,
            target=unit.name,
            text=f"Contingency triggers on {unit.name}: {lbl} (L{state.contingent_slot_level}) takes effect, and Contingency ends.",
        )
    return outcome


def on_damage(
    session: GameSession,
    unit: Unit,
    amount: int,
    *,
    source: Any = None,
    melee: bool = False,
) -> None:
    del source, melee
    if amount > 0 and not unit.dead and unit.hp > 0:
        evaluate_combat_contingency(session, unit, event="damage", amount=amount)


def on_turn_start(session: GameSession, unit: Unit) -> None:
    if not unit.dead and unit.hp > 0:
        evaluate_combat_contingency(session, unit, event="turn_start")


def on_turn_end(session: GameSession, unit: Unit) -> None:
    if not unit.dead and unit.hp > 0:
        evaluate_combat_contingency(session, unit, event="turn_end")


def on_unit_moved(session: GameSession, unit: Unit) -> None:
    if not unit.dead and unit.hp > 0:
        evaluate_combat_contingency(session, unit, event="moved")


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_contingency_combat,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
)
