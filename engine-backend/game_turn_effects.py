"""Ordered turn lifecycle hooks, initiative flow, and encounter turn contexts (R6 C4b).

Isolates:
- Explicit encounter context containers (`UnderwaterEncounterContext`, `EncounterTurnContext`)
  so regional underwater rules (`game_smoking_bay.py`) and native monster web hooks
  (`game_monster_web.py`) consume explicit context instead of implicit global state.
- Ordered phase registries (`TURN_START_PHASES`, `TURN_END_PHASES`, `END_CONDITION_PHASES`,
  `ROUND_WRAP_PHASES`) with a per-boundary double-tick guard ensuring no turn effect ticks twice.
- Initiative rolling, Alert swaps, steed attachment, tie resolution, view projection, and
  turn advancement behind explicit callbacks (`InitiativeCallbacks`, `TurnStartHooks`,
  `TurnEndHooks`, `EndTurnConditionHooks`, `RoundWrapHooks`).

Zero top-level runtime imports from `game` or `game_*` mixins to avoid circular imports.
Rules grounding: SRD 5.2 The Order of Combat / Reactions / Underwater Combat / Swimming /
Suffocation (rules/SRD_CC_v5.2.pdf; attribution: NOTICE).
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any, Callable

from los import has_los, occluder_cells
from models import DeathSaveCallout, DecisionOption
from srd.abilities import unit_spell_save_dc
from srd.barbarian import end_turn as barbarian_end_turn, start_turn as barbarian_start_turn
from srd.creatures_smoking_bay import (
    SMOKING_BAY_BY_ID,
    WHELM_META_KEY,
    apply_water_elemental_freeze,
    release_whelm,
    resolve_whelm_ongoing_damage,
    tick_water_elemental_freeze_end_of_turn,
)
from srd.dice import Dice, ability_modifier
from srd.hide import observer_can_see
from srd.mastery import (
    effective_speed as mastery_effective_speed,
    turn_end as mastery_end,
    turn_start as mastery_start,
)
from srd.saves import resolve_save
from srd.status import remove_status
from srd.underwater import (
    effective_underwater_speed_feet,
    has_freedom_of_movement,
    tick_underwater_breath_end_of_turn,
    unit_swim_speed_feet,
)


def _noop(*args: Any, **kwargs: Any) -> None:
    return None


def _return_false(*args: Any, **kwargs: Any) -> bool:
    return False


def _return_none(*args: Any, **kwargs: Any) -> Any:
    return None


TURN_START_PHASES: tuple[str, ...] = (
    "reset_spell_slot_turn",
    "pop_attack_actions",
    "reset_aim",
    "clear_command_turn",
    "activate_turn_owner",
    "botanical_turn_start",
    "raven_turn_start",
    "borders_turn_start",
    "smoking_bay_turn_start",
    "dragon_mountain_turn_start",
    "clear_per_turn_flags",
    "mastery_turn_start",
    "barbarian_turn_start",
    "reset_weapon_hit_and_movement",
    "measured_turn_start",
    "reset_action_economy",
    "tick_concentration",
    "tick_timed_conditions",
    "status_tick_start",
    "measured_project_remaining",
    "native_death_save",
    "log_turn_start",
    "c5_l3_turn_start",
    "c5_l3_rem_turn_start",
    "c5_l4_l6_turn_start",
    "l6_12_turn_start",
    "warlock_tick_phantasmal_force",
    "species_cleanup_expired",
    "fear_turn_start",
)

TURN_END_PHASES: tuple[str, ...] = (
    "fear_turn_end",
    "measured_shared_space_end",
    "pop_attack_actions",
    "reset_aim",
    "restore_block_profile",
    "mastery_turn_end",
    "barbarian_turn_end",
    "status_tick_end",
    "end_turn_conditions",
    "raven_turn_end",
    "borders_turn_end",
    "smoking_bay_turn_end",
    "dragon_mountain_turn_end",
    "tick_guiding_bolt_sources",
    "clear_disengage",
    "clear_selection_and_disarm",
)

END_CONDITION_PHASES: tuple[str, ...] = (
    "clear_vicious_mockery",
    "acid_arrow_tick",
    "hold_person_save",
    "ray_of_enfeeblement_save",
    "wave_b_end_turn",
    "wave_c_end_turn",
    "c5_l3_turn_end",
    "c5_l3_rem_turn_end",
    "c5_l4_l6_turn_end",
    "l6_12_turn_end",
    "monk_end_of_turn",
    "species_cleanup_expired",
)

ROUND_WRAP_PHASES: tuple[str, ...] = (
    "aid_elapsed",
    "orphan_poison_round",
    "native_combat_round_wrap",
)


@dataclass(frozen=True)
class UnderwaterEncounterContext:
    """Explicit underwater encounter parameters passed to Smoking Bay turn/damage hooks."""

    underwater: bool = False
    depth_feet: int = 0
    rough_water: bool = False
    pillar_blessing_active: bool = False
    encounter_id: str | None = None


@dataclass(frozen=True)
class EncounterTurnContext:
    """Explicit read-only encounter snapshot passed into ordered turn and hook pipelines."""

    encounter_id: str | None = None
    round_number: int = 0
    botanical_context: Any = None
    underwater: UnderwaterEncounterContext = field(default_factory=UnderwaterEncounterContext)
    web_context: Any = None


def build_underwater_encounter_context(session: Any) -> UnderwaterEncounterContext:
    """Construct an explicit `UnderwaterEncounterContext` from authoritative session state."""
    return UnderwaterEncounterContext(
        underwater=bool(getattr(session, "underwater", False)),
        depth_feet=max(0, int(getattr(session, "underwater_depth_feet", 0))),
        rough_water=bool(getattr(session, "rough_water", False)),
        pillar_blessing_active=bool(getattr(session, "_pillar_blessing_active", False)),
        encounter_id=getattr(session, "arena_encounter_id", None),
    )


def build_encounter_turn_context(
    session: Any,
    *,
    underwater: UnderwaterEncounterContext | None = None,
    web_context: Any = None,
) -> EncounterTurnContext:
    """Construct an explicit `EncounterTurnContext` without mutating session state."""
    uw = underwater if underwater is not None else build_underwater_encounter_context(session)
    wc = web_context if web_context is not None else getattr(session, "_monster_web_context", None)
    return EncounterTurnContext(
        encounter_id=getattr(session, "arena_encounter_id", None),
        round_number=int(getattr(session, "round_number", 0)),
        botanical_context=getattr(session, "botanical_context", None),
        underwater=uw,
        web_context=wc,
    )


@dataclass(frozen=True)
class TurnStartHooks:
    """Explicit ordered callbacks for `_start_individual_turn`."""

    reset_spell_slot_turn: Callable[[], None] = _noop
    pop_attack_actions: Callable[[str], None] = _noop
    reset_aim: Callable[[Any], None] = _noop
    start_botanical_turn: Callable[[Any], None] = _noop
    start_raven_turn: Callable[[Any], None] = _noop
    start_borders_turn: Callable[[Any], None] = _noop
    start_smoking_bay_turn: Callable[[Any, UnderwaterEncounterContext], None] = _noop
    start_dragon_mountain_turn: Callable[[Any], None] = _noop
    clear_per_turn_flags: Callable[[], None] = _noop
    mastery_start: Callable[[Any, Any], None] = mastery_start
    is_phase_consumed: Callable[[str, str], bool] = _return_false
    barbarian_start_turn: Callable[[Any], None] = barbarian_start_turn
    effective_speed: Callable[[Any], float] = mastery_effective_speed
    measured_turn_start: Callable[[Any], None] = _noop
    project_measured_remaining: Callable[[Any], None] = _noop
    reset_weapon_interaction: Callable[[Any], None] = _noop
    tick_concentration: Callable[[str, str], None] = _noop
    tick_timed_conditions: Callable[[str, str], None] = _noop
    status_tick: Callable[[str, str], None] = _noop
    native_death_save: Callable[[Any, Dice], Any] = _return_none
    build_death_save_callout: Callable[..., DeathSaveCallout] = _return_none
    push_log: Callable[..., None] = _noop
    c5_l3_turn_start: Callable[[Any], None] = _noop
    c5_l3_rem_turn_start: Callable[[Any], None] = _noop
    c5_l4_l6_turn_start: Callable[[Any], None] = _noop
    l6_12_turn_start: Callable[[Any], None] = _noop
    warlock_tick_phantasmal_force: Callable[[Any], None] = _noop
    species_cleanup_expired: Callable[[Any], None] = _noop
    start_fear_turn: Callable[[Any], Any] = _return_none


@dataclass(frozen=True)
class TurnEndHooks:
    """Explicit ordered callbacks for `_end_individual_turn`."""

    end_fear_turn: Callable[[Any], None] = _noop
    measured_shared_space_end: Callable[[Any], None] = _noop
    pop_attack_actions: Callable[[str], None] = _noop
    reset_aim: Callable[[Any], None] = _noop
    restore_block_profile: Callable[[Any], None] = _noop
    mastery_end: Callable[[Any, Any], None] = mastery_end
    is_phase_consumed: Callable[[str, str], bool] = _return_false
    barbarian_end_turn: Callable[[Any], None] = barbarian_end_turn
    status_tick: Callable[[str, str], None] = _noop
    end_turn_conditions: Callable[[Any, EncounterTurnContext], None] = _noop
    end_raven_turn: Callable[[str], None] = _noop
    end_borders_turn: Callable[[], None] = _noop
    end_smoking_bay_turn: Callable[[Any, UnderwaterEncounterContext], None] = _noop
    end_dragon_mountain_turn: Callable[[str], None] = _noop
    clear_selection_and_disarm: Callable[[], None] = _noop


@dataclass(frozen=True)
class EndTurnConditionHooks:
    """Explicit ordered callbacks for `_end_turn_conditions`."""

    is_phase_consumed: Callable[[str, str], bool] = _return_false
    acid_arrow_tick: Callable[[Any, Any], None] = _noop
    resolve_save: Callable[..., Any] = resolve_save
    push_log: Callable[..., None] = _noop
    end_concentration: Callable[[str], None] = _noop
    wave_b_end_turn: Callable[[Any], None] = _noop
    wave_c_end_turn: Callable[[Any], None] = _noop
    c5_l3_turn_end: Callable[[Any], None] = _noop
    c5_l3_rem_turn_end: Callable[[Any], None] = _noop
    c5_l4_l6_turn_end: Callable[[Any], None] = _noop
    l6_12_turn_end: Callable[[Any], None] = _noop
    monk_end_of_turn: Callable[[Any], None] = _noop
    species_cleanup_expired: Callable[[Any], None] = _noop


@dataclass(frozen=True)
class RoundWrapHooks:
    """Explicit ordered callbacks executed when initiative wraps to round N+1."""

    aid_elapsed: Callable[[int, int | None], None] = _noop
    aid_now_round: Callable[[], int | None] = _return_none
    tick_orphan_poison_round: Callable[[], None] = _noop
    native_combat_round_wrap: Callable[[], Any] = _return_none


@dataclass(frozen=True)
class InitiativeCallbacks:
    """Explicit callbacks used by initiative rolling, tie resolution, and turn stepping."""

    initiative_advantage: Callable[[Any], bool] = _return_false
    has_los: Callable[..., bool] = has_los
    occluder_cells: Callable[..., Any] = occluder_cells
    observer_can_see: Callable[..., bool] = observer_can_see
    block_for: Callable[[Any], Any] = _return_none
    has_feat: Callable[[Any, str], bool] = _return_false
    untrained_armor: Callable[[Any], bool] = _return_false
    is_incapacitated: Callable[[Any], bool] = _return_false
    enhance_ability_adv: Callable[[Any, str], bool] = _return_false
    is_champion: Callable[[Any], bool] = _return_false
    offer_decision: Callable[..., Any] = _return_none
    disarm: Callable[[], None] = _noop
    to_state: Callable[[], Any] = _return_none
    require_no_pending: Callable[[], None] = _noop
    check_combat_over: Callable[[], None] = _noop
    obey_command: Callable[[Any], bool] = _return_false
    recompute_reachable: Callable[[Any], None] = _noop
    plan_enemy_turn: Callable[[list[Any]], Any] = _return_none


def _guard_phase(
    phase: str,
    unit_id: str,
    executed: set[tuple[str, str]],
    fn: Callable[[], None],
    *,
    is_consumed: Callable[[], bool] | None = None,
) -> bool:
    """Execute a single ordered turn phase at most once per `(phase, unit_id)`."""
    key = (phase, unit_id)
    if key in executed:
        return False
    if is_consumed is not None and is_consumed():
        return False
    executed.add(key)
    fn()
    return True


def reset_initiative_state(session: Any) -> None:
    session.initiative_order = []
    session.initiative_counts = {}
    session.initiative_rolls = {}
    session.initiative_ties = []
    session.initiative_index = -1
    session.round_number = 0
    session.active_unit_id = None
    session.surprised_unit_ids = set()
    session._alert_actors = []
    session._death_save_callout = None


def roll_initiative(session: Any, callbacks: InitiativeCallbacks) -> Any:
    if session.initiative_order or session.initiative_counts:
        raise ValueError("Initiative has already been rolled.")
    participants = [
        u
        for u in session.units.values()
        if u.controller in {"player", "ai"}
        and not u.bystander
        and not u.surrendered
        and u.summon_kind not in {"unseen_servant", "steed"}
    ]
    groups: dict[tuple[Any, ...], list[int]] = {}
    for unit in sorted(participants, key=lambda u: u.id):
        conditions = set(unit.conditions)
        advantage = (
            "invisible" in conditions
            or callbacks.is_champion(unit)
            or callbacks.enhance_ability_adv(unit, "dexterity")
            or callbacks.initiative_advantage(unit)
        )
        fear = session.units.get(unit.frightened_of)
        disadvantage = bool(
            unit.id in session.surprised_unit_ids
            or callbacks.untrained_armor(unit)
            or conditions & {"poisoned", "incapacitated", "paralyzed", "unconscious", "stunned", "petrified"}
            or (
                "frightened" in conditions
                and fear
                and callbacks.observer_can_see(
                    unit,
                    fear,
                    session.units.values(),
                    botanical_context=session.botanical_context,
                )
                and callbacks.has_los(
                    (unit.position.x, unit.position.y),
                    (fear.position.x, fear.position.y),
                    callbacks.occluder_cells(session.units.values(), unit.id, fear.id),
                )
            )
        )
        # Identical monsters share one roll; different stat/loadout or surprise
        # states are separate groups. Heroes always roll individually.
        key: tuple[Any, ...] = (
            unit.kind,
            unit.dexterity,
            unit.attack_name,
            unit.armor_class,
            unit.hp_max,
            advantage,
            disadvantage,
        )
        if unit.controller == "player":
            key = (unit.id,)
        if key not in groups:
            rolls = [session.rng.randint(1, 20)]
            if advantage != disadvantage:
                rolls.append(session.rng.randint(1, 20))
            groups[key] = rolls
        rolls = groups[key]
        session.initiative_rolls[unit.id] = list(rolls)
        chosen = max(rolls) if advantage and not disadvantage else min(rolls)
        # An exact stat block's printed Initiative modifier (Monsters, e.g. Wight
        # +4 with Dex 14); every BM12 block prints its Dex modifier (BM20).
        block = callbacks.block_for(unit) if unit.stat_block else None
        session.initiative_counts[unit.id] = chosen + (
            block.initiative if block else ability_modifier(unit.dexterity)
        )
        if callbacks.has_feat(unit, "alert"):
            session.initiative_counts[unit.id] += unit.proficiency_bonus
        on_init_t4 = getattr(session, "_tier4_on_initiative", None)
        if on_init_t4 is not None:
            on_init_t4(unit)
    session.selected_unit_id = None
    session._reachable = {}
    session._death_save_callout = None
    callbacks.disarm()
    session._alert_actors = [
        u.id
        for u in sorted(participants, key=lambda u: u.id)
        if u.controller == "player" and callbacks.has_feat(u, "alert")
    ]
    return next_alert_swap(session, callbacks)


def next_alert_swap(session: Any, callbacks: InitiativeCallbacks) -> Any:
    """Feats -> Alert, rules/SRD_CC_v5.2.pdf. Player controls willing allies."""
    while session._alert_actors:
        actor = session.units[session._alert_actors.pop(0)]
        if callbacks.is_incapacitated(actor):
            continue
        options = [
            DecisionOption(
                id=uid,
                target_id=uid,
                label=f"Swap with {session.units[uid].name} ({count})",
            )
            for uid, count in session.initiative_counts.items()
            if uid != actor.id
            and session.units[uid].controller == actor.controller
            and not callbacks.is_incapacitated(session.units[uid])
        ]
        if options:
            return callbacks.offer_decision(
                actor,
                "Alert: Initiative Swap",
                f"Your Initiative is {session.initiative_counts[actor.id]}. Swap with one willing ally or Skip.",
                kind="alert_swap",
                options=options,
            )
    return finish_initiative_roll(session, callbacks)


def attach_steeds_to_initiative(session: Any) -> None:
    """Find Steed p. 130: steed shares owner's Initiative count and acts immediately after."""
    steeds = [
        u
        for u in sorted(session.units.values(), key=lambda x: x.id)
        if u.summon_kind == "steed"
        and u.hp > 0
        and not u.dead
        and u.id not in session.initiative_order
    ]
    for steed in steeds:
        owner_id = steed.summon_owner_id
        if owner_id and owner_id in session.initiative_order:
            idx = session.initiative_order.index(owner_id) + 1
            session.initiative_order.insert(idx, steed.id)
            session.initiative_counts[steed.id] = session.initiative_counts.get(owner_id, 10)
            session.initiative_rolls[steed.id] = list(session.initiative_rolls.get(owner_id, [10]))


def finish_initiative_roll(session: Any, callbacks: InitiativeCallbacks) -> Any:
    participants = [session.units[uid] for uid in session.initiative_counts]
    # The engine's GM policy puts monsters before heroes on a mixed tie.
    session.initiative_order = [
        u.id
        for u in sorted(
            participants,
            key=lambda u: (-session.initiative_counts[u.id], u.controller == "player", u.id),
        )
    ]
    for count in sorted(set(session.initiative_counts.values()), reverse=True):
        tied = [
            uid
            for uid in session.initiative_order
            if session.initiative_counts[uid] == count and session.units[uid].controller == "player"
        ]
        if len(tied) > 1:
            session.initiative_ties.append(tied)
    session.selected_unit_id = None
    session._reachable = {}
    session._death_save_callout = None
    # Rogue → Thief → Level 17: Thief's Reflexes (p. 64) — 2nd turn in Round 1 at Init - 10.
    from srd.c5_tier4 import has_thiefs_reflexes
    session._thief_reflexes_round1 = sorted(
        [
            (u.id, session.initiative_counts[u.id] - 10)
            for u in participants
            if has_thiefs_reflexes(u) and not u.dead and u.hp > 0
        ],
        key=lambda pair: (-pair[1], pair[0]),
    )
    callbacks.disarm()
    if session.initiative_ties:
        return callbacks.to_state()
    attach_steeds_to_initiative(session)
    return session._advance_initiative()


def choose_initiative_order(session: Any, unit_ids: list[str], callbacks: InitiativeCallbacks) -> Any:
    callbacks.require_no_pending()
    if not session.initiative_ties:
        raise ValueError("There is no Initiative tie to resolve.")
    tied = session.initiative_ties[0]
    if len(unit_ids) != len(tied) or set(unit_ids) != set(tied):
        raise ValueError("Order every hero in this tie exactly once.")
    positions = [session.initiative_order.index(uid) for uid in tied]
    for index, uid in zip(sorted(positions), unit_ids):
        session.initiative_order[index] = uid
    session.initiative_ties.pop(0)
    if session.initiative_ties:
        return callbacks.to_state()
    attach_steeds_to_initiative(session)
    return session._advance_initiative()


def build_initiative_views(session: Any) -> list[dict[str, Any]]:
    return [
        dict(
            unit_id=uid,
            name=session.units[uid].name,
            controller=session.units[uid].controller,
            count=session.initiative_counts[uid],
            rolls=session.initiative_rolls[uid],
            surprised=uid in session.surprised_unit_ids,
            downed=session.units[uid].hp <= 0,
            inactive=session.units[uid].surrendered or session.units[uid].bystander,
        )
        for uid in session.initiative_order
        if uid in session.units
    ]


def is_own_turn(session: Any, unit: Any) -> bool:
    if session.initiative_order:
        return unit.id == session.active_unit_id
    return unit.controller == ("player" if session.active_side == "player" else "ai")


def build_death_save_callout(
    session: Any,
    unit: Any,
    *,
    outcome: str,
    before_hp: int,
    before_stable: bool,
    before_failures: int,
) -> DeathSaveCallout:
    session._death_save_seq = getattr(session, "_death_save_seq", 0) + 1
    roll = None
    match = re.match(r"^death save (\d+)", outcome)
    if match:
        roll = int(match.group(1))
    elif "rolls 20" in outcome:
        roll = 20
    if "Chill Touch prevents" in outcome:
        kind = "blocked"
    elif unit.hp > 0 and before_hp <= 0:
        kind = "revived"
    elif unit.dead:
        kind = "died"
    elif before_stable:
        kind = "stable_tick"
    elif unit.stable:
        kind = "stable"
    elif unit.death_failures >= before_failures + 2:
        kind = "critical_failure"
    elif unit.death_failures > before_failures:
        kind = "failure"
    else:
        kind = "success"
    return DeathSaveCallout(
        seq=session._death_save_seq,
        unit_id=unit.id,
        unit_name=unit.name,
        outcome=kind,
        roll=roll,
        successes=unit.death_successes,
        failures=unit.death_failures,
        text=f"{unit.name}: {outcome}.",
    )


def run_turn_start(
    session: Any,
    unit: Any,
    context: EncounterTurnContext,
    hooks: TurnStartHooks,
    *,
    executed: set[tuple[str, str]] | None = None,
) -> list[str]:
    """Execute ordered start-of-turn phases with explicit context and double-tick guard."""
    seen = executed if executed is not None else set()
    ran: list[str] = []
    uid = unit.id

    def _run(phase: str, fn: Callable[[], None], *, is_consumed: Callable[[], bool] | None = None) -> None:
        if _guard_phase(phase, uid, seen, fn, is_consumed=is_consumed):
            ran.append(phase)

    # p105 restricts payments on any creature's turn, including reactions.
    _run("reset_spell_slot_turn", hooks.reset_spell_slot_turn)
    _run("pop_attack_actions", lambda: hooks.pop_attack_actions(uid))
    _run("reset_aim", lambda: hooks.reset_aim(unit))
    _run("clear_command_turn", lambda: setattr(unit, "command_turn", False))

    def _activate() -> None:
        session.active_unit_id = unit.id
        session.active_side = "player" if unit.controller == "player" else "enemy"

    _run("activate_turn_owner", _activate)
    # Limited Usage / Recharge X-Y; Giant Spider, SRD_CC_v5.2.pdf.
    _run("botanical_turn_start", lambda: hooks.start_botanical_turn(unit))
    _run("raven_turn_start", lambda: hooks.start_raven_turn(unit))
    _run("borders_turn_start", lambda: hooks.start_borders_turn(unit))
    _run("smoking_bay_turn_start", lambda: hooks.start_smoking_bay_turn(unit, context.underwater))
    _run("dragon_mountain_turn_start", lambda: hooks.start_dragon_mountain_turn(unit))
    _run("clear_per_turn_flags", hooks.clear_per_turn_flags)
    _run("mastery_turn_start", lambda: hooks.mastery_start(session.units.values(), unit))
    _run(
        "barbarian_turn_start",
        lambda: hooks.barbarian_start_turn(unit),
        is_consumed=lambda: hooks.is_phase_consumed("barbarian", uid),
    )

    def _reset_hit_and_move() -> None:
        unit.last_weapon_hit_id = ""
        unit.last_weapon_hit_critical = False
        unit.movement_remaining = hooks.effective_speed(unit)

    _run("reset_weapon_hit_and_movement", _reset_hit_and_move)

    if context.botanical_context is not None:
        def _measured_start() -> None:
            hooks.measured_turn_start(unit)
            hooks.project_measured_remaining(unit)

        _run("measured_turn_start", _measured_start)

    def _reset_economy() -> None:
        unit.action_available = unit.bonus_available = unit.hp > 0
        # Reactions p10, rules/SRD_CC_v5.2.pdf. A compelled Fear callback
        # continues its genuine Native own-start; it cannot refill twice.
        if not hooks.is_phase_consumed("reaction_start", uid):
            unit.reaction_available = unit.hp > 0
        unit.extra_action = unit.light_extra_ready = unit.leveled_spell_this_turn = False
        unit.attacked_this_turn = []
        hooks.reset_weapon_interaction(unit)
        unit.conditions = [c for c in unit.conditions if c not in {"quickened", "quickened_used"}]

    _run("reset_action_economy", _reset_economy)
    _run("tick_concentration", lambda: hooks.tick_concentration(unit.controller, uid))
    _run("tick_timed_conditions", lambda: hooks.tick_timed_conditions(unit.controller, uid))
    _run("status_tick_start", lambda: hooks.status_tick(unit.controller, uid))

    if context.botanical_context is not None:
        _run("measured_project_remaining", lambda: hooks.project_measured_remaining(unit))

    def _death_save() -> None:
        session._death_save_callout = None
        before_hp = unit.hp
        before_stable = unit.stable
        before_failures = unit.death_failures
        outcome = hooks.native_death_save(unit, Dice(session.rng))
        if outcome:
            hooks.push_log("save", actor=unit.name, text=f"{unit.name}: {outcome}.")
            session._death_save_callout = hooks.build_death_save_callout(
                unit,
                outcome=outcome,
                before_hp=before_hp,
                before_stable=before_stable,
                before_failures=before_failures,
            )
            if unit.hp > 0:
                unit.movement_remaining = hooks.effective_speed(unit)
                unit.action_available = unit.bonus_available = unit.reaction_available = True

    _run("native_death_save", _death_save)
    _run(
        "log_turn_start",
        lambda: hooks.push_log(
            "end_turn",
            actor=unit.name,
            text=f"Round {session.round_number}: {unit.name} takes a turn.",
        ),
    )
    _run("c5_l3_turn_start", lambda: hooks.c5_l3_turn_start(unit))
    _run("c5_l3_rem_turn_start", lambda: hooks.c5_l3_rem_turn_start(unit))
    _run("c5_l4_l6_turn_start", lambda: hooks.c5_l4_l6_turn_start(unit))
    _run("l6_12_turn_start", lambda: hooks.l6_12_turn_start(unit))
    _run("warlock_tick_phantasmal_force", lambda: hooks.warlock_tick_phantasmal_force(unit))
    _run("species_cleanup_expired", lambda: hooks.species_cleanup_expired(unit))
    _run("fear_turn_start", lambda: hooks.start_fear_turn(unit))
    return ran


def run_turn_end(
    session: Any,
    unit: Any,
    context: EncounterTurnContext,
    hooks: TurnEndHooks,
    *,
    executed: set[tuple[str, str]] | None = None,
) -> list[str]:
    """Execute ordered end-of-turn phases with explicit context and double-tick guard."""
    seen = executed if executed is not None else set()
    ran: list[str] = []
    uid = unit.id

    def _run(phase: str, fn: Callable[[], None], *, is_consumed: Callable[[], bool] | None = None) -> None:
        if _guard_phase(phase, uid, seen, fn, is_consumed=is_consumed):
            ran.append(phase)

    _run("fear_turn_end", lambda: hooks.end_fear_turn(unit))
    if context.botanical_context is not None:
        _run("measured_shared_space_end", lambda: hooks.measured_shared_space_end(unit))
    _run("pop_attack_actions", lambda: hooks.pop_attack_actions(uid))
    _run("reset_aim", lambda: hooks.reset_aim(unit))
    if unit.stat_block:
        _run("restore_block_profile", lambda: hooks.restore_block_profile(unit))
    _run("mastery_turn_end", lambda: hooks.mastery_end(session.units.values(), unit))
    # Spell Descriptions: Hold Person, Acid Arrow, Vicious Mockery and
    # Guiding Bolt use distinct target/source end-of-turn boundaries.
    _run(
        "barbarian_turn_end",
        lambda: hooks.barbarian_end_turn(unit),
        is_consumed=lambda: hooks.is_phase_consumed("barbarian", uid),
    )
    _run("status_tick_end", lambda: hooks.status_tick(unit.controller, uid))
    _run("end_turn_conditions", lambda: hooks.end_turn_conditions(unit, context))
    _run("raven_turn_end", lambda: hooks.end_raven_turn(uid))
    _run("borders_turn_end", hooks.end_borders_turn)
    _run("smoking_bay_turn_end", lambda: hooks.end_smoking_bay_turn(unit, context.underwater))
    _run("dragon_mountain_turn_end", lambda: hooks.end_dragon_mountain_turn(uid))

    def _tick_guiding_bolt() -> None:
        for target in session.units.values():
            if target.guiding_bolt_source_id == unit.id and target.guiding_bolt_advantage_sides:
                target.guiding_bolt_advantage_sides -= 1

    _run("tick_guiding_bolt_sources", _tick_guiding_bolt)

    def _clear_disengage() -> None:
        unit.conditions = [c for c in unit.conditions if c != "disengage"]
        unit.timed_conditions.pop("disengage", None)

    _run("clear_disengage", _clear_disengage)
    _run("clear_selection_and_disarm", hooks.clear_selection_and_disarm)
    return ran


def run_end_turn_conditions(
    session: Any,
    unit: Any,
    context: EncounterTurnContext,
    hooks: EndTurnConditionHooks,
    *,
    executed: set[tuple[str, str]] | None = None,
) -> list[str]:
    """Execute ordered end-of-turn condition ticks/saves with double-tick guard."""
    seen = executed if executed is not None else set()
    ran: list[str] = []
    uid = unit.id

    def _run(phase: str, fn: Callable[[], None]) -> None:
        if _guard_phase(phase, uid, seen, fn):
            ran.append(phase)

    _run(
        "clear_vicious_mockery",
        lambda: setattr(unit, "conditions", [c for c in unit.conditions if c != "vicious_mockery"]),
    )
    if hooks.is_phase_consumed("timed_conditions", uid):
        return ran

    def _acid_arrow() -> None:
        if unit.timed_conditions.pop("acid_arrow", 0):
            unit.conditions = [c for c in unit.conditions if c != "acid_arrow"]
            source = session.units.get(unit.timed_condition_sources.pop("acid_arrow", ""))
            hooks.acid_arrow_tick(unit, source)

    def _hold_person() -> None:
        if "paralyzed" not in unit.conditions:
            return
        holder = next(
            (
                u
                for u in session.units.values()
                if u.concentrating_ability == "hold_person" and unit.id in u.concentration_target_ids
            ),
            None,
        )
        if holder is None:
            return
        effect = next(
            (e for e in unit.status_sources if e["spell"] == "hold_person" and e["source"] == holder.id),
            {},
        )
        dc = effect.get("dc", unit_spell_save_dc(holder, "hold_person"))
        save = hooks.resolve_save(
            Dice(session.rng),
            target=unit,
            score=unit.wisdom,
            dc=dc,
            ability="WIS",
            disadvantage=effect.get("metamagic", {}).get("modifier") == "heightened",
            botanical_context=context.botanical_context,
        )
        hooks.push_log(
            "save",
            actor=unit.name,
            text=f"{unit.name}: Hold Person save — {'success' if save.success else 'failure'}.",
            save_ability="WIS",
            save_dc=dc,
            save_success=save.success,
        )
        if save.success:
            # Without its source entry the next `sync_status` cannot bring Paralyzed back
            # while the caster still holds somebody else.
            remove_status(unit, spell="hold_person", source=holder.id)
            unit.conditions = [c for c in unit.conditions if c not in {"paralyzed", "incapacitated"}]
            holder.concentration_target_ids.remove(unit.id)
            if not holder.concentration_target_ids:
                hooks.end_concentration(holder.id)

    def _ray_of_enfeeblement() -> None:
        # Ray of Enfeeblement p157, rules/SRD_CC_v5.2.pdf: repeat CON save at end of each turn.
        if "enfeebled" not in unit.conditions:
            return
        enfeebler = next(
            (
                u
                for u in session.units.values()
                if u.concentrating_ability == "ray_of_enfeeblement" and unit.id in u.concentration_target_ids
            ),
            None,
        )
        if enfeebler is None:
            return
        dc = unit_spell_save_dc(enfeebler, "ray_of_enfeeblement")
        save = hooks.resolve_save(
            Dice(session.rng),
            target=unit,
            score=unit.constitution,
            dc=dc,
            ability="CON",
            botanical_context=context.botanical_context,
        )
        hooks.push_log(
            "save",
            actor=unit.name,
            text=f"{unit.name}: Ray of Enfeeblement CON save — {'success' if save.success else 'failure'}.",
            save_ability="CON",
            save_dc=dc,
            save_success=save.success,
        )
        if save.success:
            unit.conditions = [c for c in unit.conditions if c != "enfeebled"]
            enfeebler.concentration_target_ids = [
                tid for tid in enfeebler.concentration_target_ids if tid != unit.id
            ]
            if not enfeebler.concentration_target_ids:
                hooks.end_concentration(enfeebler.id)

    _run("acid_arrow_tick", _acid_arrow)
    _run("hold_person_save", _hold_person)
    _run("ray_of_enfeeblement_save", _ray_of_enfeeblement)
    _run("wave_b_end_turn", lambda: hooks.wave_b_end_turn(unit))
    _run("wave_c_end_turn", lambda: hooks.wave_c_end_turn(unit))
    _run("c5_l3_turn_end", lambda: hooks.c5_l3_turn_end(unit))
    _run("c5_l3_rem_turn_end", lambda: hooks.c5_l3_rem_turn_end(unit))
    _run("c5_l4_l6_turn_end", lambda: hooks.c5_l4_l6_turn_end(unit))
    _run("l6_12_turn_end", lambda: hooks.l6_12_turn_end(unit))
    _run("monk_end_of_turn", lambda: hooks.monk_end_of_turn(unit))
    _run("species_cleanup_expired", lambda: hooks.species_cleanup_expired(unit))
    return ran


def run_round_wrap(
    hooks: RoundWrapHooks,
    *,
    round_key: str = "__round__",
    executed: set[tuple[str, str]] | None = None,
) -> list[str]:
    """Execute ordered round-wrap hooks at most once per `(phase, round_key)`."""
    seen = executed if executed is not None else set()
    ran: list[str] = []

    def _run(phase: str, fn: Callable[[], None]) -> None:
        if _guard_phase(phase, round_key, seen, fn):
            ran.append(phase)

    _run("aid_elapsed", lambda: hooks.aid_elapsed(1, hooks.aid_now_round()))
    _run("orphan_poison_round", hooks.tick_orphan_poison_round)
    _run("native_combat_round_wrap", hooks.native_combat_round_wrap)
    return ran


def advance_initiative(
    session: Any,
    callbacks: InitiativeCallbacks,
    *,
    turn_start: Callable[[Any], None],
    turn_end: Callable[[Any], None],
    round_wrap: Callable[[], None],
) -> Any:
    """Iterative initiative loop; skips dead/inactive units and yields on pending decisions."""
    for _ in range(max(1, len(session.initiative_order))):
        callbacks.check_combat_over()
        if session.combat_over or not any(
            u.controller == "player" and not u.dead for u in session.units.values()
        ):
            session.active_unit_id = None
            session.selected_unit_id = None
            session._reachable = {}
            return callbacks.to_state()
        session.initiative_index = (session.initiative_index + 1) % len(session.initiative_order)
        # Rogue → Thief → Level 17: Thief's Reflexes (p. 64) — insert 2nd Round-1 turn at Init - 10.
        thief_r1 = getattr(session, "_thief_reflexes_round1", None)
        if session.round_number == 1 and thief_r1:
            next_uid = session.initiative_order[session.initiative_index]
            next_count = session.initiative_counts.get(next_uid, -999) if session.initiative_index > 0 else -999
            thief_uid, thief_second_count = thief_r1[0]
            if session.initiative_index == 0 or thief_second_count > next_count:
                thief_r1.pop(0)
                session.initiative_index = (session.initiative_index - 1) % len(session.initiative_order)
                t_unit = session.units.get(thief_uid)
                if t_unit is not None and not t_unit.surrendered and not t_unit.bystander and not t_unit.dead:
                    turn_start(t_unit)
                    if t_unit.dead:
                        callbacks.check_combat_over()
                        continue
                    if t_unit.controller == "player":
                        session.selected_unit_id = t_unit.id
                        callbacks.recompute_reachable(t_unit)
                        return callbacks.to_state()
                    if t_unit.hp > 0:
                        callbacks.plan_enemy_turn([t_unit])
                        if session._pending is not None or session.pending_decision is not None:
                            return callbacks.to_state()
                    turn_end(t_unit)
                    continue
        if session.initiative_index == 0:
            session.round_number += 1
            session._thief_reflexes_round1 = []
            from game_spells_l4_l6.transport_via_plants import expire_links
            expire_links(session)
            round_wrap()
        unit = session.units.get(session.initiative_order[session.initiative_index])
        if unit is None or unit.surrendered or unit.bystander or unit.dead:
            continue
        turn_start(unit)
        if unit.dead:
            callbacks.check_combat_over()
            continue
        ongoing = session._fear_turn
        if ongoing is not None and ongoing.actor_id == unit.id and not ongoing.done:
            if session._pending is not None or session.pending_decision is not None:
                return callbacks.to_state()
            turn_end(unit)
            continue
        if unit.controller == "player" and callbacks.obey_command(unit):
            if session._pending is not None or session.pending_decision is not None:
                return callbacks.to_state()
            turn_end(unit)
            continue
        if unit.controller == "player":
            session.selected_unit_id = unit.id
            callbacks.recompute_reachable(unit)
            return callbacks.to_state()
        if unit.hp > 0:
            callbacks.plan_enemy_turn([unit])
            if session._pending is not None or session.pending_decision is not None:
                return callbacks.to_state()
        turn_end(unit)
    return callbacks.to_state()


def apply_underwater_context_start_turn(
    units: dict[str, Any],
    unit: Any,
    dice: Dice,
    context: UnderwaterEncounterContext,
    *,
    hurt: Callable[..., Any],
    push_log: Callable[..., None],
) -> None:
    """Start-of-turn underwater Swim Speed, Whelm release, and Whelm ongoing damage."""
    # Wind Walk p. 174: a flying cloud hovers over the water and never swims.
    if not unit.dead and context.underwater and "wind_walk" not in unit.conditions:
        eff_ft = effective_underwater_speed_feet(unit, underwater=True)
        # Without a Swim Speed or Freedom of Movement, swimming costs +1 extra ft/ft (p. 189).
        if unit_swim_speed_feet(unit) <= 0 and not has_freedom_of_movement(unit):
            eff_sq = max(0.0, (eff_ft / 5.0) / 2.0)
        else:
            eff_sq = max(0.0, eff_ft / 5.0)
        unit.movement_max = eff_sq
        unit.movement_remaining = eff_sq

    # Release any Whelmed victims if their elemental source died.
    for other in list(units.values()):
        whelm_meta = other.spell_modifiers.get(WHELM_META_KEY)
        if not isinstance(whelm_meta, dict):
            continue
        src = units.get(str(whelm_meta.get("source_id", "")))
        if src is None or src.dead or src.hp <= 0:
            release_whelm(other)
            push_log(
                "buff",
                actor=other.name,
                text=f"{other.name} breaks free as the Water Elemental collapses!",
            )

    # Water Elemental Whelm ongoing start-of-turn Bludgeoning damage (SRD 5.2 p. 334).
    blk = SMOKING_BAY_BY_ID.get(getattr(unit, "stat_block", "") or "")
    if blk is not None and blk.whelm is not None and not unit.dead and unit.hp > 0:
        for victim in list(units.values()):
            whelm_meta = victim.spell_modifiers.get(WHELM_META_KEY)
            if not isinstance(whelm_meta, dict):
                continue
            if whelm_meta.get("source_id") != unit.id or victim.dead or victim.hp <= 0:
                continue
            dmg = resolve_whelm_ongoing_damage(victim, dice)
            if dmg > 0:
                hurt(victim, dmg, dice, damage_type="bludgeoning", source=unit)
                push_log(
                    "damage",
                    actor=unit.name,
                    target=victim.name,
                    damage=dmg,
                    text=f"{unit.name}'s Whelm crushes {victim.name} for {dmg} Bludgeoning damage!",
                )


def apply_underwater_context_end_turn(
    unit: Any,
    context: UnderwaterEncounterContext,
    *,
    push_log: Callable[..., None],
) -> None:
    """End-of-turn Freeze expiry & SRD 5.2 Suffocation [Hazard] breath tick (p. 189)."""
    if tick_water_elemental_freeze_end_of_turn(unit):
        push_log(
            "buff",
            actor=unit.name,
            text=f"{unit.name} shakes off the Chill of Freeze and regains its full Speed.",
        )
    if unit.dead or unit.controller == "scenery":
        return
    whelmed = WHELM_META_KEY in unit.spell_modifiers
    if not context.underwater and not whelmed:
        return
    res = tick_underwater_breath_end_of_turn(
        unit,
        underwater=context.underwater,
        whelmed=whelmed,
    )
    if res.note and (
        res.exhaustion_gained > 0 or res.died_of_suffocation or res.breath_rounds_remaining <= 3
    ):
        push_log(
            "buff",
            actor=unit.name,
            text=res.note,
        )


def apply_underwater_context_damage(
    unit: Any,
    components: list[tuple[int, str]],
    context: UnderwaterEncounterContext,
    *,
    push_log: Callable[..., None],
) -> bool:
    """Trigger Water Elemental Freeze (-20 ft Speed) when taking Cold damage (p. 334)."""
    del context  # Encounter context accepted explicitly; Freeze triggers on cold damage in any arena.
    for value, kind in components:
        if value > 0 and str(kind).lower() == "cold":
            if apply_water_elemental_freeze(unit, "cold", value):
                push_log(
                    "buff",
                    actor=unit.name,
                    text=(
                        f"Freeze (SRD 5.2 p. 334): Cold chills {unit.name}, "
                        "reducing its Speed by 20 ft until the end of its next turn!"
                    ),
                )
                return True
    return False


def session_initiative_callbacks(session: Any) -> InitiativeCallbacks:
    from srd.champion import is_champion
    from srd.creatures_legacy import block_for_any as block_for
    from srd.feature_rules import has_feat, incapacitated as is_incapacitated
    from srd.w7_equipment import unit_untrained_armor
    from srd.wave_b import enhance_ability_adv

    return InitiativeCallbacks(
        initiative_advantage=session._l6_12_initiative_advantage,
        has_los=has_los,
        occluder_cells=occluder_cells,
        observer_can_see=observer_can_see,
        block_for=block_for,
        has_feat=has_feat,
        untrained_armor=unit_untrained_armor,
        is_incapacitated=is_incapacitated,
        enhance_ability_adv=enhance_ability_adv,
        is_champion=is_champion,
        offer_decision=session._offer_decision,
        disarm=session._disarm,
        to_state=session.to_state,
        require_no_pending=session._require_no_pending,
        check_combat_over=session._check_combat_over,
        obey_command=session._obey_command,
        recompute_reachable=session._recompute_reachable,
        plan_enemy_turn=session._plan_enemy_turn,
    )


def session_turn_start_hooks(session: Any) -> TurnStartHooks:
    from game_botanical_creatures import start_botanical_turn
    from game_botanical_scene_elapsed import native_phase_consumed
    from srd.c1_support import reset_aim
    from srd.w7_equipment import reset_turn_weapon_interaction

    def _clear_flags() -> None:
        session._sneak_used_this_turn.clear()
        session._savage_used_this_turn.clear()
        session._resistance_used_this_turn.clear()

    def _start_smoking_bay(unit: Any, uw_ctx: UnderwaterEncounterContext) -> None:
        fn = getattr(session, "_smoking_bay_start_turn", None)
        if fn is not None:
            fn(unit, context=uw_ctx)

    def _warlock_tick(unit: Any) -> None:
        fn = getattr(session, "_warlock_tick_phantasmal_force", None)
        if fn is not None:
            fn(unit)

    def _species_cleanup(unit: Any) -> None:
        fn = getattr(session, "_species_cleanup_expired", None)
        if fn is not None:
            fn(unit)

    return TurnStartHooks(
        reset_spell_slot_turn=session._spell_slot_turn.reset,
        pop_attack_actions=lambda uid: session._attack_actions.pop(uid, None),
        reset_aim=reset_aim,
        start_botanical_turn=lambda unit: start_botanical_turn(session, unit),
        start_raven_turn=session._raven_start_turn,
        start_borders_turn=session._borders_start_turn,
        start_smoking_bay_turn=_start_smoking_bay,
        start_dragon_mountain_turn=session._dragon_mountain_start_turn,
        clear_per_turn_flags=_clear_flags,
        mastery_start=mastery_start,
        is_phase_consumed=lambda phase, uid: native_phase_consumed(session, phase, uid),
        barbarian_start_turn=barbarian_start_turn,
        effective_speed=mastery_effective_speed,
        measured_turn_start=session._measured_turn_start,
        project_measured_remaining=session._project_measured_remaining,
        reset_weapon_interaction=reset_turn_weapon_interaction,
        tick_concentration=lambda controller, uid: session._tick_concentration(controller, unit_id=uid),
        tick_timed_conditions=lambda controller, uid: session._tick_timed_conditions(controller, unit_id=uid),
        status_tick=lambda controller, uid: session._status_tick(controller, unit_id=uid),
        native_death_save=session._native_death_save,
        build_death_save_callout=session._build_death_save_callout,
        push_log=session._push_log,
        c5_l3_turn_start=session._c5_l3_turn_start,
        c5_l3_rem_turn_start=session._c5_l3_rem_turn_start,
        c5_l4_l6_turn_start=session._c5_l4_l6_turn_start,
        l6_12_turn_start=session._l6_12_turn_start,
        warlock_tick_phantasmal_force=_warlock_tick,
        species_cleanup_expired=_species_cleanup,
        start_fear_turn=session._start_fear_turn,
    )


def session_turn_end_hooks(session: Any) -> TurnEndHooks:
    from game_botanical_scene_elapsed import native_phase_consumed
    from srd.c1_support import reset_aim

    def _end_smoking_bay(unit: Any, uw_ctx: UnderwaterEncounterContext) -> None:
        fn = getattr(session, "_smoking_bay_end_turn", None)
        if fn is not None:
            fn(unit, context=uw_ctx)

    def _end_conditions(unit: Any, ctx: EncounterTurnContext) -> None:
        session._end_turn_conditions(unit, encounter_context=ctx)

    def _clear_selection_and_disarm() -> None:
        session.selected_unit_id = None
        session._reachable = {}
        session._death_save_callout = None
        session._disarm()

    return TurnEndHooks(
        end_fear_turn=session._end_fear_turn,
        measured_shared_space_end=session._measured_shared_space_end,
        pop_attack_actions=lambda uid: session._attack_actions.pop(uid, None),
        reset_aim=reset_aim,
        restore_block_profile=session._restore_block_profile,
        mastery_end=mastery_end,
        is_phase_consumed=lambda phase, uid: native_phase_consumed(session, phase, uid),
        barbarian_end_turn=barbarian_end_turn,
        status_tick=lambda controller, uid: session._status_tick(controller, end=True, unit_id=uid),
        end_turn_conditions=_end_conditions,
        end_raven_turn=lambda uid: session._raven_end_any_turn(ending_unit_id=uid),
        end_borders_turn=session._borders_end_any_turn,
        end_smoking_bay_turn=_end_smoking_bay,
        end_dragon_mountain_turn=lambda uid: session._dragon_mountain_end_any_turn(ending_unit_id=uid),
        clear_selection_and_disarm=_clear_selection_and_disarm,
    )


def session_end_condition_hooks(session: Any) -> EndTurnConditionHooks:
    from game_botanical_scene_elapsed import native_phase_consumed

    def _monk_end(unit: Any) -> None:
        fn = getattr(session, "_monk_end_of_turn", None)
        if fn is not None:
            fn(unit)

    def _species_cleanup(unit: Any) -> None:
        fn = getattr(session, "_species_cleanup_expired", None)
        if fn is not None:
            fn(unit)

    return EndTurnConditionHooks(
        is_phase_consumed=lambda phase, uid: native_phase_consumed(session, phase, uid),
        acid_arrow_tick=session._acid_arrow_tick,
        resolve_save=resolve_save,
        push_log=session._push_log,
        end_concentration=session._end_concentration,
        wave_b_end_turn=session._wave_b_end_turn,
        wave_c_end_turn=session._wave_c_end_turn,
        c5_l3_turn_end=session._c5_l3_turn_end,
        c5_l3_rem_turn_end=session._c5_l3_rem_turn_end,
        c5_l4_l6_turn_end=session._c5_l4_l6_turn_end,
        l6_12_turn_end=session._l6_12_turn_end,
        monk_end_of_turn=_monk_end,
        species_cleanup_expired=_species_cleanup,
    )


def session_round_wrap_hooks(session: Any) -> RoundWrapHooks:
    from game_botanical_scene_elapsed import native_combat_round_wrap

    return RoundWrapHooks(
        aid_elapsed=lambda elapsed, now_round: session._aid_elapsed(elapsed, now_round=now_round),
        aid_now_round=session._aid_now_round,
        tick_orphan_poison_round=session._tick_c5_orphan_poison_round,
        native_combat_round_wrap=lambda: native_combat_round_wrap(session),
    )
