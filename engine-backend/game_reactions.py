"""Suspend a resolver before damage and resume its original roll exactly once (R6 C4a).

Shield, Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution: root NOTICE.
Copyable server-only contexts retain the completed roll and its continuation.
Clients receive only stable decision IDs and legal options. No suspended Python
frames are stored: named-party transactional rollback must deepcopy the world.

Zero top-level runtime imports from `game` or `game_*` mixins to avoid circular imports.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Callable, Iterable

from models import DecisionOption, Unit
from srd.abilities import granted_ability_ids_for
from srd.feature_rules import incapacitated


PROFILE_FIELDS = (
    "attack_name",
    "attack_kind",
    "attack_bonus",
    "damage_dice",
    "damage_die",
    "damage_modifier",
    "damage_type",
    "weapon_properties",
    "range_feet",
    "projectile_style",
    "projectile_asset",
    "equipped_weapon_id",
)


def _noop(*args: Any, **kwargs: Any) -> None:
    return None


def _return_false(*args: Any, **kwargs: Any) -> bool:
    return False


@dataclass(frozen=True)
class ReactionCallbacks:
    """Explicit callbacks for reaction eligibility, interruption, logging, and continuation."""

    is_own_turn: Callable[[Unit], bool] = _return_false
    offer_decision: Callable[..., Any] = _noop
    to_state: Callable[[], Any] = _noop
    push_log: Callable[..., None] = _noop
    enqueue: Callable[[Any], None] = _noop
    status_break_invisibility: Callable[[Unit], None] = _noop
    end_hide: Callable[[Unit, str], None] = _noop
    add_status: Callable[..., None] = _noop
    record_spell_slot_turn: Callable[[str, int], None] = _noop
    clear_pending_decision: Callable[[], None] = _noop
    resolve_continuation: Callable[[str, dict[str, Any]], Any] = _noop
    parry_reaction: Callable[[Unit, Unit, Any], Any] | None = None
    counterspell_check: Callable[[Unit, Any], bool] | None = None
    on_monk_attack_damage_reaction: Callable[..., None] | None = None
    rng: Any = None


def session_reaction_callbacks(session: Any) -> ReactionCallbacks:
    """Bind explicit reaction lifecycle callbacks to a `GameSession`-compatible instance."""

    def _clear_pending_decision() -> None:
        session.pending_decision = None
        session._decision_data = {}

    def _resolve_continuation(continuation: str, context: dict[str, Any]) -> Any:
        return getattr(session, continuation)(**context)

    return ReactionCallbacks(
        is_own_turn=session._is_own_turn,
        offer_decision=session._offer_decision,
        to_state=session.to_state,
        push_log=session._push_log,
        enqueue=session._enqueue,
        status_break_invisibility=session._status_break_invisibility,
        end_hide=session._end_hide_if_any,
        add_status=session._add_status,
        record_spell_slot_turn=session._spell_slot_turn.record,
        clear_pending_decision=_clear_pending_decision,
        resolve_continuation=_resolve_continuation,
        parry_reaction=getattr(session, "_block_parry_reaction", None),
        counterspell_check=getattr(session, "_offer_counterspell", None),
        on_monk_attack_damage_reaction=getattr(session, "_monk_on_attack_damage_reaction", None),
        rng=getattr(session, "rng", None),
    )


def shield_requires_subtle(unit: Unit, units: Iterable[Unit]) -> bool:
    """Return True if casting Shield requires Subtle Spell due to component restrictions."""
    from srd.abilities import get_ability
    from srd.components import component_block_reason

    return (
        component_block_reason(unit, get_ability("shield"), units, subtle=False)
        is not None
    )


def shield_slots(
    unit: Unit,
    units: Iterable[Unit],
    *,
    is_own_turn: Callable[[Unit], bool],
    paid_casts: Iterable[str],
) -> list[int | str]:
    """Return legal Shield reaction slot options (`'free'` and/or slot ranks 1-3)."""
    from srd.abilities import get_ability
    from srd.components import component_block_reason

    unit_list = list(units)
    if (
        unit.controller != "player"
        or unit.hp <= 0
        or incapacitated(unit)
        or not unit.reaction_available
        or "shield" in unit.conditions
        or {"rage", "wild_shape"} & set(unit.conditions)
        or "shield" not in granted_ability_ids_for(unit)
        or (is_own_turn(unit) and "quickened_used" in unit.conditions)
    ):
        return []
    shield_ability = get_ability("shield")
    if component_block_reason(unit, shield_ability, unit_list, subtle=False) is not None:
        from srd.metamagic import COSTS, known

        if not (
            known(unit, "subtle")
            and unit.feature_uses.get("sorcery_points", 0) >= COSTS["subtle"]
        ):
            return []
        if component_block_reason(unit, shield_ability, unit_list, subtle=True) is not None:
            return []
    from srd.magic_initiate import free_cast_available

    options: list[int | str] = []
    if free_cast_available(unit, "shield"):
        options.append("free")
    if unit.id not in paid_casts:
        for level in (1, 2, 3):
            if getattr(unit, f"spell_slots_{level}") > 0:
                if level == 1 and "free" in options:
                    continue  # User decision (25 Nov 2026): free cast first at level 1.
                options.append(level)
    return options


def offer_shield_reaction(
    target: Unit,
    result: Any,
    continuation: str,
    context: dict[str, Any],
    *,
    units: Iterable[Unit],
    paid_casts: Iterable[str],
    callbacks: ReactionCallbacks,
    weapon: bool = False,
    profile_unit: Unit | None = None,
    slots_fn: Callable[[Unit], list[int | str]] | None = None,
    requires_subtle_fn: Callable[[Unit], bool] | None = None,
) -> Any:
    """Offer a Shield reaction decision before damage, or invoke `continuation` immediately."""
    unit_list = list(units)
    if result is None or result.outcome == "hit":
        slots = (
            slots_fn(target)
            if slots_fn is not None
            else shield_slots(
                target,
                unit_list,
                is_own_turn=callbacks.is_own_turn,
                paid_casts=paid_casts,
            )
        )
    else:
        slots = []
    if not slots:
        return callbacks.resolve_continuation(continuation, context)
    needs_subtle = (
        requires_subtle_fn(target)
        if requires_subtle_fn is not None
        else shield_requires_subtle(target, unit_list)
    )
    suffix = " (Subtle Spell, 1 SP)" if needs_subtle else ""
    extra = (
        " Uses Subtle Spell (1 Sorcery Point) to bypass component restrictions."
        if needs_subtle
        else ""
    )
    trigger = (
        "Magic Missile targets you."
        if result is None
        else f"Attack total {result.d20_total} hits AC {result.target_ac}"
        + (" (critical hit)." if result.critical else ".")
    )
    callbacks.offer_decision(
        target,
        "Shield",
        target.name
        + ": "
        + trigger
        + " Spend your Reaction and a spell slot (or Magic Initiate free cast) for +5 AC until your next turn starts; blocks Magic Missile."
        + extra,
        kind="shield",
        options=[
            DecisionOption(id="use_free", label="Use Magic Initiate free cast" + suffix)
            if level == "free"
            else DecisionOption(id=f"use_{level}", label=f"Use level-{level} slot" + suffix)
            for level in slots
        ],
        data={
            "continuation": continuation,
            "context": context,
            "result": result,
            "weapon": weapon,
            "subtle": needs_subtle,
            "profile_unit": profile_unit,
            "profile": {key: getattr(profile_unit, key) for key in PROFILE_FIELDS}
            if profile_unit
            else {},
        },
    )
    return None if weapon else callbacks.to_state()


def resolve_shield_decision(
    caster: Unit,
    option: Any,
    data: dict[str, Any],
    action: Any,
    *,
    units: Iterable[Unit],
    paid_casts: Iterable[str],
    callbacks: ReactionCallbacks,
    slots_fn: Callable[[Unit], list[int | str]] | None = None,
    requires_subtle_fn: Callable[[Unit], bool] | None = None,
) -> Any:
    """Resolve a pending Shield reaction decision and resume its stored continuation."""
    if action.allocations:
        raise ValueError("Shield does not allocate resources.")
    unit_list = list(units)
    result = data["result"]
    if option.id != "skip":
        available = (
            slots_fn(caster)
            if slots_fn is not None
            else shield_slots(
                caster,
                unit_list,
                is_own_turn=callbacks.is_own_turn,
                paid_casts=paid_casts,
            )
        )
        use_subtle = bool(data.get("subtle")) or (
            requires_subtle_fn(caster)
            if requires_subtle_fn is not None
            else shield_requires_subtle(caster, unit_list)
        )
        if use_subtle:
            from srd.metamagic import COSTS, known

            if not (
                known(caster, "subtle")
                and caster.feature_uses.get("sorcery_points", 0) >= COSTS["subtle"]
            ):
                raise ValueError("Subtle Spell requires 1 Sorcery Point to cast Shield here.")
        if option.id == "use_free":
            if "free" not in available:
                raise ValueError("That Shield free cast or Reaction is no longer available.")
            from srd.magic_initiate import free_use_key_for_spell

            mi_key = free_use_key_for_spell(caster, "shield")
            assert mi_key is not None
            caster.feature_uses[mi_key] -= 1
            slot_level = 1
        else:
            level = int(option.id.rsplit("_", 1)[1])
            if level not in available:
                raise ValueError("That Shield slot or Reaction is no longer available.")
            from srd.epic_boons import spend_cast_spell_slot
            ctx_dice = data["context"].get("dice")
            rng = callbacks.rng if callbacks.rng is not None else getattr(ctx_dice, "rng", None)
            recalled = (
                spend_cast_spell_slot(
                    caster, level, rng,
                    log_fn=lambda msg: callbacks.push_log("buff", actor=caster.name, text=msg),
                )
                if rng is not None
                else False
            )
            if rng is None:
                setattr(caster, f"spell_slots_{level}", getattr(caster, f"spell_slots_{level}") - 1)
            if not recalled:
                callbacks.record_spell_slot_turn(caster.id, level)
            slot_level = level
        if use_subtle:
            from srd.metamagic import COSTS

            caster.feature_uses["sorcery_points"] -= COSTS["subtle"]
            if caster.metamagic_readied == "subtle":
                caster.metamagic_readied = ""
        caster.reaction_available = False
        from srd.epic_boons import end_merge_with_shadows
        end_merge_with_shadows(
            caster,
            log_fn=lambda msg: callbacks.push_log("buff", actor=caster.name, text=msg),
            reason="Reaction",
        )
        if callbacks.is_own_turn(caster):
            caster.leveled_spell_this_turn = True
        callbacks.status_break_invisibility(caster)
        if not use_subtle:
            callbacks.end_hide(caster, "Verbal spell")
        callbacks.add_status(caster, caster, "shield", ["shield"], rounds=1, slot=slot_level)
        subtle_note = " with Subtle Spell" if use_subtle else ""
        callbacks.push_log(
            "spell",
            actor=caster.name,
            text=(
                f"{caster.name} casts Shield{subtle_note}: "
                "+5 AC; Magic Missile cannot damage them until their next turn starts."
            ),
        )
        if result is not None:
            blocked = not result.critical and result.d20_total < result.target_ac + 5
            result = replace(
                result,
                target_ac=result.target_ac + 5,
                outcome="miss" if blocked else result.outcome,
                damage=0 if blocked else result.damage,
                damage_faces=() if blocked else result.damage_faces,
                deferred_damage=None if blocked else result.deferred_damage,
            )
    callbacks.clear_pending_decision()
    context = {**data["context"], "result": result}
    unit, profile = data["profile_unit"], data["profile"]
    previous = {key: getattr(unit, key) for key in profile}
    try:
        for key, value in profile.items():
            setattr(unit, key, value)
        from tactical_checks import _checks

        roll_context = _checks.get()
        source = context.get("caster")
        if source is not None and roll_context is not None:
            roll_context["spell_source"] = source.id
        if (
            source is not None
            and result is not None
            and result.outcome == "miss"
            and data["result"].outcome == "hit"
        ):
            # Seeking's missed-spell-attack trigger also occurs when Shield
            # changes the original hit into a miss. Metamagic Options, SRD 5.2.
            from srd.grapple import distance
            from srd.metamagic import seeking

            # Continue the original source roll, including the paid/effective
            # count. Shield never replaces it with a catalog default.
            count, die, modifier = (
                context["damage_dice"],
                context["damage_die"],
                context["damage_modifier"],
            )
            context["result"] = seeking(
                source,
                result,
                context["dice"],
                damage_dice=count,
                damage_die=die,
                damage_modifier=modifier,
                auto_crit=bool(set(caster.conditions) & {"paralyzed", "unconscious"})
                and distance(source, caster) <= 1,
            )
        # Epic Boon: Boon of Combat Prowess (p. 88) can also turn a Shield-blocked
        # weapon or spell attack miss into a hit (1/turn).
        cp_actor = source if source is not None else context.get("attacker")
        cur_res = context.get("result")
        if (
            cp_actor is not None
            and cur_res is not None
            and cur_res.outcome == "miss"
            and data["result"] is not None
            and data["result"].outcome == "hit"
        ):
            from bard_checks import ask as _ask_check, combat_prowess_ready as _cp_ready
            from srd.grapple import distance as _cp_dist

            if _cp_ready(cp_actor) and _ask_check(
                cp_actor,
                ("boon_of_combat_prowess_shield", cur_res),
                "Boon of Combat Prowess",
                f"{cp_actor.name}: Shield caused attack ({cur_res.d20_total} vs AC {cur_res.target_ac}) to miss. Use Boon of Combat Prowess (1/turn) to hit instead?",
                "boon_of_combat_prowess",
            ):
                cp_actor.feature_uses["combat_prowess_used"] = 1
                auto_crit = bool(set(caster.conditions) & {"paralyzed", "unconscious"}) and _cp_dist(cp_actor, caster) <= 1
                orig_deferred = data["result"].deferred_damage
                if orig_deferred is not None:
                    d_count, d_die, d_mod, d_gwf = orig_deferred
                    context["result"] = replace(
                        cur_res,
                        outcome="hit",
                        critical=auto_crit,
                        damage=0,
                        damage_faces=(),
                        deferred_damage=(d_count, d_die, d_mod, d_gwf),
                    )
                else:
                    if source is not None and "damage_dice" in context:
                        d_count, d_die, d_mod = context["damage_dice"], context["damage_die"], context["damage_modifier"]
                        d_gwf = False
                    else:
                        d_count, d_die, d_mod = unit.damage_dice, unit.damage_die, unit.damage_modifier
                        from srd.c5_l6_12_classes import has_fighting_style, is_two_handed_melee_grip
                        d_gwf = has_fighting_style(cp_actor, "great_weapon_fighting") and is_two_handed_melee_grip(unit, unit.attack_kind)
                    faces = tuple(context["dice"].roll_faces(d_count * (2 if auto_crit else 1), d_die))
                    if d_gwf:
                        faces = tuple(max(3, face) for face in faces)
                    context["result"] = replace(
                        cur_res,
                        outcome="hit",
                        critical=auto_crit,
                        damage=max(0, sum(faces) + d_mod),
                        damage_faces=faces,
                        deferred_damage=None,
                    )
                callbacks.push_log("check", actor=cp_actor.name, text=f"{cp_actor.name} uses Boon of Combat Prowess: Shield-blocked attack hits instead!")
        answer = callbacks.resolve_continuation(data["continuation"], context)
        if data["weapon"] and answer is not None:
            callbacks.enqueue(answer)
            return callbacks.to_state()
    finally:
        for key, value in previous.items():
            setattr(unit, key, value)
    return answer if answer is not None else callbacks.to_state()


def resolve_pre_damage_attack_reactions(
    attacker: Unit,
    defender: Unit,
    result: Any,
    continuation: str,
    context: dict[str, Any],
    *,
    units: Iterable[Unit],
    paid_casts: Iterable[str],
    callbacks: ReactionCallbacks,
    weapon: bool = False,
    profile_unit: Unit | None = None,
    shield_attack_fn: Callable[..., Any] | None = None,
) -> Any:
    """Run Parry then Shield pre-damage reactions for a weapon attack roll."""
    if callbacks.parry_reaction is not None:
        result = callbacks.parry_reaction(attacker, defender, result)
    next_context = {**context, "result": result}
    if shield_attack_fn is not None:
        return shield_attack_fn(
            defender,
            result,
            continuation,
            next_context,
            weapon=weapon,
            profile_unit=profile_unit,
        )
    return offer_shield_reaction(
        defender,
        result,
        continuation,
        next_context,
        units=units,
        paid_casts=paid_casts,
        callbacks=callbacks,
        weapon=weapon,
        profile_unit=profile_unit,
    )


def run_magic_missile_reactions(
    *,
    caster: Unit,
    ability: Any,
    per_target: list[Any],
    index: int,
    units: Iterable[Unit],
    paid_casts: Iterable[str],
    callbacks: ReactionCallbacks,
    on_finish: Callable[[Unit, Any, list[Any]], Any],
    shield_attack_fn: Callable[..., Any] | None = None,
) -> Any:
    """Walk Magic Missile targets sequentially, offering Shield reactions before finishing."""
    if index < len(per_target):
        context = {
            "caster": caster,
            "ability": ability,
            "per_target": per_target,
            "index": index + 1,
            "result": None,
        }
        if shield_attack_fn is not None:
            return shield_attack_fn(
                per_target[index][0],
                None,
                "_magic_missile_reactions",
                context,
            )
        return offer_shield_reaction(
            per_target[index][0],
            None,
            "_magic_missile_reactions",
            context,
            units=units,
            paid_casts=paid_casts,
            callbacks=callbacks,
        )
    return on_finish(caster, ability, per_target)


def spend_opportunity_reaction(attacker: Unit) -> None:
    """Spend the Reaction (or Hydra Reactive Heads allowance) for an Opportunity Attack."""
    from srd.creatures_raven import (
        HydraState,
        get_hydra_state,
        raven_block_for,
        save_hydra_state,
        spend_hydra_opportunity_reaction,
    )

    r_block = raven_block_for(attacker)
    if r_block is not None and r_block.multiple_heads is not None:
        h_state: HydraState = get_hydra_state(attacker)
        allowed, std_left = spend_hydra_opportunity_reaction(
            h_state, attacker.reaction_available
        )
        attacker.reaction_available = std_left if allowed else False
        save_hydra_state(attacker, h_state)
    else:
        attacker.reaction_available = False
    from srd.epic_boons import end_merge_with_shadows
    end_merge_with_shadows(attacker, reason="Reaction")


def spend_familiar_touch_reaction(
    familiar_relay: Unit | None,
    caster: Unit,
    ability: Any,
    target: Unit,
    *,
    units: dict[str, Unit],
    pending_decision: Any,
    push_log: Callable[..., None],
) -> bool:
    """Spend a familiar's Reaction after relaying a Touch spell; returns True if spent."""
    if (
        familiar_relay is not None
        and familiar_relay.id in units
        and pending_decision is None
    ):
        familiar_relay.reaction_available = False
        push_log(
            "spell",
            actor=familiar_relay.name,
            target=target.name,
            text=(
                f"{familiar_relay.name} uses its Reaction to deliver "
                f"{caster.name}'s {ability.label} to {target.name}."
            ),
        )
        return True
    return False


def try_counterspell_reaction(
    caster: Unit,
    ability: Any,
    *,
    consume_action: Callable[..., None],
    disarm: Callable[[], None],
    counterspell_check: Callable[[Unit, Any], bool] | None,
) -> bool:
    """Run Counterspell Reaction check; spend action and disarm without spending slot if countered."""
    if counterspell_check is None or not counterspell_check(caster, ability):
        return False
    if ability.cost == "bonus":
        caster.bonus_available = False
    elif ability.cost == "action":
        consume_action(caster, magic=True)
    disarm()
    return True


def try_dissonant_whispers_flee_reaction(
    target: Unit,
    caster: Unit,
    ability: Any,
    *,
    save_success: bool,
    plan_flee_route: Callable[[Unit, Unit], Any],
    push_log: Callable[..., None],
    queue_walk_with_oa: Callable[..., None],
) -> bool:
    """Trigger Dissonant Whispers Reaction flee movement when eligible; returns True if queued."""
    if (
        save_success
        or target.hp <= 0
        or target.dead
        or not target.reaction_available
        or (
            set(target.conditions)
            & {
                "incapacitated",
                "paralyzed",
                "unconscious",
                "stunned",
                "petrified",
                "grappled",
                "restrained",
            }
        )
    ):
        return False
    flee_path = plan_flee_route(target, caster)
    if flee_path is None:
        return False
    target.reaction_available = False
    push_log(
        "spell",
        actor=target.name,
        text=f"{target.name} uses its Reaction to flee from {caster.name}.",
        attack_name=ability.label,
    )
    queue_walk_with_oa(target, flee_path.path, flee_path.facings, cancellable=False)
    return True


def dispatch_attack_damage_reactions(
    defender: Unit,
    attacker: Unit | None,
    amount: int,
    *,
    damage_type: str,
    attack_kind: str = "melee",
    on_monk_attack_damage_reaction: Callable[..., None] | None,
) -> None:
    """Dispatch post-attack damage reaction hooks (e.g., Monk Deflect Attacks)."""
    if on_monk_attack_damage_reaction is not None:
        on_monk_attack_damage_reaction(
            defender,
            attacker,
            amount,
            damage_type,
            attack_kind=attack_kind,
        )


class ReactionMixin:
    def _shield_requires_subtle(self, unit) -> bool:
        return shield_requires_subtle(unit, self.units.values())

    def _shield_slots(self, unit):
        return shield_slots(
            unit,
            self.units.values(),
            is_own_turn=self._is_own_turn,
            paid_casts=self._spell_slot_turn.paid_casts,
        )

    def _shield_attack(
        self,
        target,
        result,
        continuation,
        context,
        *,
        weapon=False,
        profile_unit=None,
    ):
        return offer_shield_reaction(
            target,
            result,
            continuation,
            context,
            units=self.units.values(),
            paid_casts=self._spell_slot_turn.paid_casts,
            callbacks=session_reaction_callbacks(self),
            weapon=weapon,
            profile_unit=profile_unit,
            slots_fn=self._shield_slots,
            requires_subtle_fn=self._shield_requires_subtle,
        )

    def _decide_shield(self, caster, option, data, action):
        return resolve_shield_decision(
            caster,
            option,
            data,
            action,
            units=self.units.values(),
            paid_casts=self._spell_slot_turn.paid_casts,
            callbacks=session_reaction_callbacks(self),
            slots_fn=self._shield_slots,
            requires_subtle_fn=self._shield_requires_subtle,
        )
