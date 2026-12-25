"""Explicit combat action dispatch pipeline for GameSession.apply (R6 C2a/C2b).

Pipeline stages in strict execution order:
1. Interception: mode-specific transaction/guard scopes (BotanicalSupportFlight,
   BotanicalSupportAction, BotanicalSceneRuntime, AuthoredObjectAttack, and
   MonsterWeb) followed by optional-checks speculative replay
   (`tactical_checks.optional_checks`), where each branch returns handled
   state or delegates once.
2. Validation: pre-mutation phase/gate checks resolving to one unique route
   per action type.
3. Mutation & Playback Ordering: single-owner handler execution that mutates
   session state, preserves/advances the existing playback queue, and returns
   handled `GameState`.

Zero runtime imports from `game` or `game_*` mixins to avoid circular imports.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Literal

from pydantic import BaseModel

from models import (
    AcceptDefeatAction,
    ArmAction,
    AttackAction,
    CancelMoveAction,
    CastAction,
    ConfirmDeploymentAction,
    CunningHideAction,
    DashAction,
    DecideAction,
    DeployAction,
    DeselectAction,
    DisengageAction,
    DodgeAction,
    EndTurnAction,
    EscapeAction,
    FlightCancelAction,
    FlightMoveAction,
    GameAction,
    GameState,
    HideAction,
    InitiativeOrderAction,
    LevelUpAction,
    MoveAction,
    SearchAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    SpellChoicesAction,
    WorldDoAction,
)
from tactical_checks import optional_checks


@dataclass(frozen=True)
class DispatchResult:
    """Explicit branch outcome: handled with a GameState or delegated once."""

    kind: Literal["handled", "delegate"]
    state: GameState | None = None

    @classmethod
    def handled(cls, state: GameState) -> DispatchResult:
        return cls(kind="handled", state=state)

    @classmethod
    def delegate(cls) -> DispatchResult:
        return cls(kind="delegate")


@dataclass(frozen=True)
class CombatActionRoute:
    """Single declarative dispatch route for one GameAction type."""

    action_type: str
    action_cls: type[BaseModel]
    handler: Callable[[Any, Any], DispatchResult]
    playback_role: Literal[
        "phase",
        "decision",
        "combat",
        "enqueue",
        "settle",
        "cancel",
        "reject",
    ]
    bypasses_pending_decision: bool = False
    bypasses_initiative_ties: bool = False
    bypasses_initiative_turn: bool = False
    bypasses_deployment_pending: bool = False
    checks_confirm_deployment_early: bool = False
    reject_early_message: str | None = None


# Mode-specific interception hooks executed outer-to-inner before
# `@optional_checks`, matching the exact GameSession MRO order.
INTERCEPTOR_HOOKS: tuple[str, ...] = (
    "_intercept_botanical_support_flight_action",
    "_intercept_botanical_support_action",
    "_intercept_botanical_scene_runtime_action",
    "_intercept_authored_object_action",
    "_intercept_monster_web_action",
)

# Mode-specific state projection wrappers executed outer-to-inner around
# `_GameSessionBase._project_core_state`, matching the exact GameSession MRO order.
STATE_PROJECTION_HOOKS: tuple[str, ...] = (
    "_project_botanical_support_state",
    "_project_botanical_scene_runtime_state",
    "_project_botanical_fireball_state",
    "_project_authored_object_state",
)

# Ordered walk & flight queue validation hooks executed outer-to-inner;
# each hook returns `bool` when handled or `None` to delegate.
WALK_QUEUE_VALIDATOR_HOOKS: tuple[str, ...] = (
    "_validate_quiet_queued_walk",
    "_validate_support_flight_queued_walk",
    "_validate_support_action_queued_walk",
)

FLIGHT_QUEUE_VALIDATOR_HOOKS: tuple[str, ...] = (
    "_validate_support_flight_queued",
    "_validate_support_action_queued_flight",
)

# Ordered damage/hurt interceptors executed outer-to-inner ahead of creature hurt.
HURT_INTERCEPTOR_HOOKS: tuple[str, ...] = (
    "_intercept_authored_object_hurt",
    "_intercept_monster_web_hurt",
)

# Ordered targeting-list wrapper hooks `(selected, proceed)` executed outer-to-inner.
TARGETING_LIST_HOOKS: tuple[str, ...] = (
    "_quiet_targeting_lists",
    "_support_targeting_lists",
)

# Ordered measured-remaining projection guards `(actor) -> bool` (True suppresses).
MEASURED_REMAINING_GUARD_HOOKS: tuple[str, ...] = (
    "_quiet_project_measured_remaining",
    "_support_flight_project_measured_remaining",
)

# Ordered flight route / event hooks returning value when handled or `None` to delegate.
FLIGHT_ROUTES_HOOKS: tuple[str, ...] = (
    "_support_flight_routes",
    "_support_action_flight_routes",
)

FLIGHT_EVENTS_HOOKS: tuple[str, ...] = (
    "_support_flight_events",
    "_support_action_flight_events",
)

# Ordered ability-enablement post-adjusters executed inner-to-outer after core enablement.
ABILITY_ENABLEMENT_ADJUSTERS: tuple[str, ...] = (
    "_adjust_c5_flight_ability_enablement",
    "_adjust_c5_fireball_ability_enablement",
    "_adjust_wave_d2_ability_enablement",
)

# Ordered area shape / occupant hooks executed outer-to-inner ahead of StatusAbilityMixin.
AREA_SHAPE_HOOKS: tuple[str, ...] = (
    "_measured_fireball_area_shape",
    "_c5_fireball_area_shape",
)

AREA_OCCUPANTS_HOOKS: tuple[str, ...] = (
    "_measured_fireball_area_occupants",
    "_c5_fireball_area_occupants",
)


def _handle_accept_defeat(session: Any, action: AcceptDefeatAction) -> DispatchResult:
    raise ValueError(
        "Accept defeat is only available in adventures when every hero is down in combat."
    )


def _handle_decide(session: Any, action: DecideAction) -> DispatchResult:
    return DispatchResult.handled(session._decide(action))


def _handle_confirm_deployment(
    session: Any, action: ConfirmDeploymentAction
) -> DispatchResult:
    return DispatchResult.handled(session.confirm_deployment())


def _handle_initiative_order(
    session: Any, action: InitiativeOrderAction
) -> DispatchResult:
    return DispatchResult.handled(session.choose_initiative(action.unit_ids))


def _handle_deploy(session: Any, action: DeployAction) -> DispatchResult:
    return DispatchResult.handled(session.place_deployment(action.unit_id, action.target))


def _handle_select(session: Any, action: SelectAction) -> DispatchResult:
    return DispatchResult.handled(session._select(action.unit_id))


def _handle_deselect(session: Any, action: DeselectAction) -> DispatchResult:
    return DispatchResult.handled(session._deselect())


def _handle_move(session: Any, action: MoveAction) -> DispatchResult:
    return DispatchResult.handled(session._move(action.unit_id, action.target))


def _handle_flight_move(session: Any, action: FlightMoveAction) -> DispatchResult:
    return DispatchResult.handled(session._move_flight(action.unit_id, action.target))


def _handle_flight_cancel(session: Any, action: FlightCancelAction) -> DispatchResult:
    return DispatchResult.handled(session._cancel_flight(action.stop))


def _handle_attack(session: Any, action: AttackAction) -> DispatchResult:
    return DispatchResult.handled(
        session._attack(action.unit_id, action.target_id, action.attack_id)
    )


def _handle_arm(session: Any, action: ArmAction) -> DispatchResult:
    return DispatchResult.handled(session._arm(action.unit_id, action.action_id))


def _handle_cast(session: Any, action: CastAction) -> DispatchResult:
    return DispatchResult.handled(session._cast(action))


def _handle_dash(session: Any, action: DashAction) -> DispatchResult:
    return DispatchResult.handled(session._dash(action.unit_id))


def _handle_dodge(session: Any, action: DodgeAction) -> DispatchResult:
    return DispatchResult.handled(session._dodge(action.unit_id))


def _handle_disengage(session: Any, action: DisengageAction) -> DispatchResult:
    return DispatchResult.handled(session._disengage(action.unit_id))


def _handle_hide(session: Any, action: HideAction) -> DispatchResult:
    return DispatchResult.handled(
        session._hide(action.unit_id, primal_knowledge=action.primal_knowledge)
    )


def _handle_cunning_hide(session: Any, action: CunningHideAction) -> DispatchResult:
    return DispatchResult.handled(session._cunning_hide(action.unit_id))


def _handle_search(session: Any, action: SearchAction) -> DispatchResult:
    return DispatchResult.handled(
        session._search(action.unit_id, primal_knowledge=action.primal_knowledge)
    )


def _handle_end_turn(session: Any, action: EndTurnAction) -> DispatchResult:
    return DispatchResult.handled(session._end_turn())


def _handle_settle_move(session: Any, action: SettleMoveAction) -> DispatchResult:
    return DispatchResult.handled(session._settle_move())


def _handle_settle_combat(session: Any, action: SettleCombatAction) -> DispatchResult:
    return DispatchResult.handled(session._settle_combat())


def _handle_cancel_move(session: Any, action: CancelMoveAction) -> DispatchResult:
    return DispatchResult.handled(session._cancel_move(action.stop))


def _handle_escape(session: Any, action: EscapeAction) -> DispatchResult:
    return DispatchResult.handled(session._escape(action.unit_id))


def _handle_world(session: Any, action: WorldDoAction) -> DispatchResult:
    raise ValueError("World actions need an adventure session")


def _handle_unsupported(session: Any, action: Any) -> DispatchResult:
    raise ValueError(f"Unsupported action: {action}")


_ROUTE_SPECS: tuple[CombatActionRoute, ...] = (
    CombatActionRoute(
        action_type="accept_defeat",
        action_cls=AcceptDefeatAction,
        handler=_handle_accept_defeat,
        playback_role="reject",
        bypasses_pending_decision=True,
        bypasses_initiative_ties=True,
        bypasses_initiative_turn=True,
        bypasses_deployment_pending=True,
        reject_early_message=(
            "Accept defeat is only available in adventures when every hero is down in combat."
        ),
    ),
    CombatActionRoute(
        action_type="decide",
        action_cls=DecideAction,
        handler=_handle_decide,
        playback_role="decision",
        bypasses_pending_decision=True,
        bypasses_initiative_ties=True,
        bypasses_initiative_turn=True,
        bypasses_deployment_pending=True,
    ),
    CombatActionRoute(
        action_type="confirm_deployment",
        action_cls=ConfirmDeploymentAction,
        handler=_handle_confirm_deployment,
        playback_role="phase",
        bypasses_pending_decision=False,
        bypasses_initiative_ties=True,
        bypasses_initiative_turn=True,
        bypasses_deployment_pending=True,
        checks_confirm_deployment_early=True,
    ),
    CombatActionRoute(
        action_type="initiative_order",
        action_cls=InitiativeOrderAction,
        handler=_handle_initiative_order,
        playback_role="phase",
        bypasses_pending_decision=False,
        bypasses_initiative_ties=True,
        bypasses_initiative_turn=True,
        bypasses_deployment_pending=True,
    ),
    CombatActionRoute(
        action_type="deploy",
        action_cls=DeployAction,
        handler=_handle_deploy,
        playback_role="phase",
        bypasses_pending_decision=False,
        bypasses_initiative_ties=False,
        bypasses_initiative_turn=False,
        bypasses_deployment_pending=True,
    ),
    CombatActionRoute(
        action_type="select",
        action_cls=SelectAction,
        handler=_handle_select,
        playback_role="combat",
        bypasses_deployment_pending=True,
    ),
    CombatActionRoute(
        action_type="deselect",
        action_cls=DeselectAction,
        handler=_handle_deselect,
        playback_role="combat",
        bypasses_deployment_pending=True,
    ),
    CombatActionRoute(
        action_type="move",
        action_cls=MoveAction,
        handler=_handle_move,
        playback_role="enqueue",
    ),
    CombatActionRoute(
        action_type="flight_move",
        action_cls=FlightMoveAction,
        handler=_handle_flight_move,
        playback_role="enqueue",
    ),
    CombatActionRoute(
        action_type="flight_cancel",
        action_cls=FlightCancelAction,
        handler=_handle_flight_cancel,
        playback_role="cancel",
    ),
    CombatActionRoute(
        action_type="attack",
        action_cls=AttackAction,
        handler=_handle_attack,
        playback_role="enqueue",
    ),
    CombatActionRoute(
        action_type="arm",
        action_cls=ArmAction,
        handler=_handle_arm,
        playback_role="combat",
    ),
    CombatActionRoute(
        action_type="cast",
        action_cls=CastAction,
        handler=_handle_cast,
        playback_role="enqueue",
    ),
    CombatActionRoute(
        action_type="dash",
        action_cls=DashAction,
        handler=_handle_dash,
        playback_role="combat",
    ),
    CombatActionRoute(
        action_type="dodge",
        action_cls=DodgeAction,
        handler=_handle_dodge,
        playback_role="combat",
    ),
    CombatActionRoute(
        action_type="disengage",
        action_cls=DisengageAction,
        handler=_handle_disengage,
        playback_role="combat",
    ),
    CombatActionRoute(
        action_type="hide",
        action_cls=HideAction,
        handler=_handle_hide,
        playback_role="combat",
    ),
    CombatActionRoute(
        action_type="cunning_hide",
        action_cls=CunningHideAction,
        handler=_handle_cunning_hide,
        playback_role="combat",
    ),
    CombatActionRoute(
        action_type="search",
        action_cls=SearchAction,
        handler=_handle_search,
        playback_role="combat",
    ),
    CombatActionRoute(
        action_type="end_turn",
        action_cls=EndTurnAction,
        handler=_handle_end_turn,
        playback_role="enqueue",
    ),
    CombatActionRoute(
        action_type="settle_move",
        action_cls=SettleMoveAction,
        handler=_handle_settle_move,
        playback_role="settle",
        bypasses_pending_decision=True,
        bypasses_initiative_turn=True,
    ),
    CombatActionRoute(
        action_type="settle_combat",
        action_cls=SettleCombatAction,
        handler=_handle_settle_combat,
        playback_role="settle",
        bypasses_pending_decision=True,
        bypasses_initiative_turn=True,
    ),
    CombatActionRoute(
        action_type="cancel_move",
        action_cls=CancelMoveAction,
        handler=_handle_cancel_move,
        playback_role="cancel",
        bypasses_initiative_turn=True,
    ),
    CombatActionRoute(
        action_type="escape",
        action_cls=EscapeAction,
        handler=_handle_escape,
        playback_role="combat",
    ),
    CombatActionRoute(
        action_type="world",
        action_cls=WorldDoAction,
        handler=_handle_world,
        playback_role="reject",
    ),
    CombatActionRoute(
        action_type="spell_choices",
        action_cls=SpellChoicesAction,
        handler=_handle_unsupported,
        playback_role="reject",
    ),
    CombatActionRoute(
        action_type="level_up",
        action_cls=LevelUpAction,
        handler=_handle_unsupported,
        playback_role="reject",
    ),
)


def _build_route_table(
    specs: tuple[CombatActionRoute, ...],
) -> dict[str, CombatActionRoute]:
    routes: dict[str, CombatActionRoute] = {}
    for route in specs:
        if route.action_type in routes:
            raise RuntimeError(f"Duplicate combat action route: {route.action_type}")
        routes[route.action_type] = route
    return routes


COMBAT_ACTION_ROUTES: dict[str, CombatActionRoute] = _build_route_table(_ROUTE_SPECS)


def validate_combat_action(session: Any, action: Any) -> CombatActionRoute:
    """Validate phase and turn gates in exact precedence order before mutation."""
    if isinstance(action, AcceptDefeatAction):
        raise ValueError(
            "Accept defeat is only available in adventures when every hero is down in combat."
        )

    route = COMBAT_ACTION_ROUTES.get(getattr(action, "type", None))
    if route is not None and not isinstance(action, route.action_cls):
        raise ValueError(f"Unsupported action: {action}")
    if route is not None and route.reject_early_message is not None:
        raise ValueError(route.reject_early_message)

    bypasses_pending = route.bypasses_pending_decision if route is not None else False
    bypasses_ties = route.bypasses_initiative_ties if route is not None else False
    bypasses_turn = route.bypasses_initiative_turn if route is not None else False
    bypasses_deploy = route.bypasses_deployment_pending if route is not None else False

    if (
        route is not None
        and route.checks_confirm_deployment_early
        and not session.deployment_pending
    ):
        raise ValueError("Formation has already been confirmed.")

    if not bypasses_pending and session.pending_decision is not None:
        raise ValueError("Resolve the pending decision before continuing.")

    if not bypasses_ties and session.initiative_ties:
        raise ValueError("Choose the order of tied heroes before combat begins.")

    if not bypasses_turn and session.initiative_order:
        if session.active_unit_id is None:
            raise ValueError("Combat has ended.")
        if hasattr(action, "unit_id") and action.unit_id != session.active_unit_id:
            raise ValueError("Only the active combatant can act.")

    if not bypasses_deploy and session.deployment_pending:
        raise ValueError("Confirm formation before taking combat actions.")

    if route is None:
        raise ValueError(f"Unsupported action: {action}")
    return route


def execute_combat_route(
    session: Any, action: GameAction, route: CombatActionRoute
) -> DispatchResult:
    """Execute the single validated handler and return a handled result."""
    return route.handler(session, action)


@optional_checks
def _run_checked_combat_action(session: Any, action: GameAction) -> GameState:
    route = validate_combat_action(session, action)
    # Wind Walk, rules/SRD_CC_v5.2.pdf p. 174. Arming None only clears the choice.
    actor = session.units.get(getattr(action, "unit_id", None))
    if actor is not None and getattr(action, "action_id", "") is not None:
        from srd.spells_l4_l6.wind_walk import action_block
        chosen = getattr(action, "ability_id", None) or getattr(action, "action_id", None)
        from srd.spells_l4_l6.magic_jar import action_block as jar_block
        if reason := action_block(actor, action.type, chosen) or jar_block(actor, action.type, chosen):
            raise ValueError(reason)
    outcome = execute_combat_route(session, action, route)
    if outcome.kind != "handled" or outcome.state is None:
        raise ValueError(f"Unsupported action: {action}")
    return outcome.state


def _invoke_interceptor_chain(
    session: Any,
    action: GameAction,
    hooks: tuple[str, ...],
    core_proceed: Callable[[], GameState],
) -> GameState:
    """Run mode-specific interceptors once in order; each handles or delegates."""
    if not hooks:
        return core_proceed()
    hook_name, remaining = hooks[0], hooks[1:]

    def proceed() -> GameState:
        return _invoke_interceptor_chain(session, action, remaining, core_proceed)

    interceptor = getattr(session, hook_name, None)
    if interceptor is None:
        return proceed()
    outcome = interceptor(action, proceed)
    if not isinstance(outcome, DispatchResult):
        raise TypeError(
            f"Interceptor {hook_name} must return DispatchResult, got {type(outcome).__name__}"
        )
    if outcome.kind == "handled":
        if outcome.state is None:
            raise ValueError(f"Interceptor {hook_name} returned handled without GameState.")
        return outcome.state
    return proceed()


def dispatch_combat_action(session: Any, action: GameAction) -> GameState:
    """Execute the explicit combat action pipeline for GameSession.apply."""
    return _invoke_interceptor_chain(
        session,
        action,
        INTERCEPTOR_HOOKS,
        lambda: _run_checked_combat_action(session, action),
    )


def _invoke_wrapper_chain(
    session: Any,
    hooks: tuple[str, ...],
    core_proceed: Callable[[], Any],
) -> Any:
    """Run outer-to-inner wrapper hooks `(proceed) -> result` in exact order."""
    if not hooks:
        return core_proceed()
    hook_name, remaining = hooks[0], hooks[1:]

    def proceed() -> Any:
        return _invoke_wrapper_chain(session, remaining, core_proceed)

    wrapper = getattr(session, hook_name, None)
    if wrapper is None:
        return proceed()
    return wrapper(proceed)


def dispatch_state_projection(
    session: Any, core_project: Callable[[], GameState]
) -> GameState:
    """Execute the explicit outer-to-inner state projection pipeline for `to_state`."""
    return _invoke_wrapper_chain(session, STATE_PROJECTION_HOOKS, core_project)


def dispatch_queue_validator(
    session: Any,
    hooks: tuple[str, ...],
    pending: Any,
    actor: Any,
    core_validate: Callable[[], bool],
) -> bool:
    """Run outer-to-inner queue validation hooks returning `bool | None`."""
    for hook_name in hooks:
        validator = getattr(session, hook_name, None)
        if validator is None:
            continue
        outcome = validator(pending, actor)
        if outcome is not None:
            return bool(outcome)
    return core_validate()


def _invoke_arg_wrapper_chain(
    session: Any,
    hooks: tuple[str, ...],
    args: tuple[Any, ...],
    core_proceed: Callable[[], Any],
) -> Any:
    """Run outer-to-inner wrapper hooks `(*args, proceed) -> result`."""
    if not hooks:
        return core_proceed()
    hook_name, remaining = hooks[0], hooks[1:]

    def proceed() -> Any:
        return _invoke_arg_wrapper_chain(session, remaining, args, core_proceed)

    wrapper = getattr(session, hook_name, None)
    if wrapper is None:
        return proceed()
    return wrapper(*args, proceed)


def dispatch_targeting_lists(
    session: Any,
    selected: Any,
    core_project: Callable[[], Any],
) -> Any:
    """Execute the explicit outer-to-inner targeting-list projection pipeline."""
    return _invoke_arg_wrapper_chain(
        session, TARGETING_LIST_HOOKS, (selected,), core_project
    )


def dispatch_first_handled(
    session: Any,
    hooks: tuple[str, ...],
    *args: Any,
    **kwargs: Any,
) -> Any:
    """Invoke outer-to-inner hooks until one returns a non-None result."""
    for hook_name in hooks:
        hook = getattr(session, hook_name, None)
        if hook is None:
            continue
        outcome = hook(*args, **kwargs)
        if outcome is not None:
            return outcome
    return None


def dispatch_ability_enablement(
    session: Any,
    caster: Any,
    ability: Any,
    units: Any,
    base_result: tuple[bool, str | None, str | None],
) -> tuple[bool, str | None, str | None]:
    """Run ordered ability-enablement post-adjusters inner-to-outer."""
    result = base_result
    for hook_name in ABILITY_ENABLEMENT_ADJUSTERS:
        adjuster = getattr(session, hook_name, None)
        if adjuster is not None:
            result = adjuster(caster, ability, units, result)
    return result
