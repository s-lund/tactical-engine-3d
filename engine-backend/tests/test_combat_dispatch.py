"""Unit tests for the explicit combat action dispatch pipeline (R6 C2a/C2b)."""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
from random import Random
from types import SimpleNamespace
from typing import get_args

import pytest

from adventure import botanical_arena, candidate_v6 as c6
from adventure.botanical_state import AuthoredObjectState
from adventure.district import DistrictSession
from game import GameSession, _GameSessionBase, _hero
from game_action_dispatch import (
    COMBAT_ACTION_ROUTES,
    INTERCEPTOR_HOOKS,
    DispatchResult,
    _build_route_table,
    _invoke_interceptor_chain,
    dispatch_combat_action,
    validate_combat_action,
)
from game_authored_object_attack import (
    AuthoredObjectAttackMixin,
    AuthoredObjectUnit,
    ObjectPlacement,
    _ObjectOwner,
    _object_work,
)
from game_botanical_scene_runtime import BotanicalSceneRuntimeMixin
from game_botanical_support_actions import (
    _OBSERVATION,
    BotanicalSupportActionMixin,
    _CURRENT as SUPPORT_ACTION_CURRENT,
)
from game_botanical_support_flight import BotanicalSupportFlightMixin
from game_monster_web import MonsterWebMixin, _WebContext, _transaction_owner
from game_playback import PendingCombat, PendingMove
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
    FlightMoveTarget,
    GameAction,
    HideAction,
    InitiativeOrderAction,
    LevelUpAction,
    MoveAction,
    PendingDecisionView,
    DecisionOption,
    SearchAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    SpellChoicesAction,
    SpellSelection,
    Unit,
    Vec2,
    Vec3,
    WorldDoAction,
)
from srd.sheets import apply_sheet

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _bare_combat() -> GameSession:
    session = GameSession(rng=Random(42))
    session.show_deployment_zone = False
    session.deployment_pending = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = apply_sheet(
        Unit(
            id="goblin-1",
            name="Goblin",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=5, y=4, z=0),
            facing="S",
        )
    )
    session.units = {fighter.id: fighter, goblin.id: goblin}
    return session


def _snapshot(session: GameSession) -> tuple[dict, tuple]:
    data = deepcopy({k: v for k, v in session.__dict__.items() if k != "rng"})
    return data, session.rng.getstate()


def _assert_unchanged(session: GameSession, before: tuple[dict, tuple]) -> None:
    before_dict, before_rng = before
    assert session.rng.getstate() == before_rng
    actual_dict = {k: v for k, v in session.__dict__.items() if k != "rng"}
    assert actual_dict == before_dict


def test_dispatch_route_table_covers_all_game_actions_with_no_duplicates() -> None:
    union_type = get_args(GameAction)[0]
    action_models = get_args(union_type)
    assert action_models, "Expected GameAction union variants"

    expected_types = {
        cls.model_fields["type"].default for cls in action_models
    }
    assert set(COMBAT_ACTION_ROUTES.keys()) == expected_types

    route_classes = [route.action_cls for route in COMBAT_ACTION_ROUTES.values()]
    assert len(route_classes) == len(set(route_classes))

    non_reject_handlers = [
        route.handler
        for route in COMBAT_ACTION_ROUTES.values()
        if route.playback_role != "reject"
    ]
    assert len(non_reject_handlers) == len(set(non_reject_handlers))

    assert len(INTERCEPTOR_HOOKS) == len(set(INTERCEPTOR_HOOKS))


def test_duplicate_route_registration_fails_closed() -> None:
    dup_route = COMBAT_ACTION_ROUTES["select"]
    with pytest.raises(RuntimeError, match="Duplicate combat action route: select"):
        _build_route_table((dup_route, dup_route))


def test_all_outer_apply_overrides_retired_and_no_circular_runtime_imports() -> None:
    retired_mixins = (
        BotanicalSupportFlightMixin,
        BotanicalSupportActionMixin,
        BotanicalSceneRuntimeMixin,
        AuthoredObjectAttackMixin,
        MonsterWebMixin,
    )
    for mixin in retired_mixins:
        assert "apply" not in mixin.__dict__, f"Retired apply still on {mixin.__name__}"

    assert GameSession.apply is _GameSessionBase.apply
    apply_owners = [cls for cls in GameSession.__mro__ if "apply" in cls.__dict__]
    assert apply_owners == [_GameSessionBase]

    assert INTERCEPTOR_HOOKS == (
        "_intercept_botanical_support_flight_action",
        "_intercept_botanical_support_action",
        "_intercept_botanical_scene_runtime_action",
        "_intercept_authored_object_action",
        "_intercept_monster_web_action",
    )
    for hook_name, mixin in zip(INTERCEPTOR_HOOKS, retired_mixins, strict=True):
        assert hasattr(mixin, hook_name)
        assert getattr(GameSession, hook_name) is getattr(mixin, hook_name)

    dispatch_tree = ast.parse(
        (BACKEND_DIR / "game_action_dispatch.py").read_text(encoding="utf-8")
    )
    runtime_imports: set[str] = set()
    for node in dispatch_tree.body:
        if isinstance(node, ast.Import):
            runtime_imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            runtime_imports.add(node.module)
    forbidden = {
        name for name in runtime_imports if name == "game" or name.startswith("game_")
    }
    assert forbidden == set(), f"Unexpected game/mixin runtime imports: {forbidden}"

    for module_name in (
        "game_botanical_support_flight.py",
        "game_botanical_support_actions.py",
        "game_botanical_scene_runtime.py",
        "game_authored_object_attack.py",
        "game_monster_web.py",
    ):
        tree = ast.parse((BACKEND_DIR / module_name).read_text(encoding="utf-8"))
        top_level_imports: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                top_level_imports.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_level_imports.add(node.module)
        assert "game" not in top_level_imports, f"Top-level circular import in {module_name}"


def test_interceptor_chain_handles_or_delegates_exactly_once() -> None:
    sentinel_state = object()

    class DelegatingHost:
        def _hook(self, action, proceed):
            return DispatchResult.delegate()

    calls = 0

    def proceed():
        nonlocal calls
        calls += 1
        return sentinel_state  # type: ignore[return-value]

    result = _invoke_interceptor_chain(
        DelegatingHost(),
        DeselectAction(),
        ("_hook",),
        proceed,
    )
    assert result is sentinel_state
    assert calls == 1

    class HandlingHost:
        def _hook(self, action, proceed):
            return DispatchResult.handled(sentinel_state)  # type: ignore[arg-type]

    calls = 0
    result = _invoke_interceptor_chain(
        HandlingHost(),
        DeselectAction(),
        ("_hook",),
        proceed,
    )
    assert result is sentinel_state
    assert calls == 0

    class BadReturnHost:
        def _hook(self, action, proceed):
            return "invalid"

    with pytest.raises(TypeError, match="DispatchResult"):
        _invoke_interceptor_chain(
            BadReturnHost(), DeselectAction(), ("_hook",), proceed
        )


def test_monster_web_interceptor_delegates_unbound_and_restores_on_error() -> None:
    session = _bare_combat()
    action = SelectAction(unit_id="fighter-1")

    delegated = MonsterWebMixin._intercept_monster_web_action(
        session, action, lambda: session.to_state()
    )
    assert delegated.kind == "delegate"

    fake_state = SimpleNamespace(
        monster_webs={"web.1": {"hp": 5}},
        web_aftermath_positions={"fighter-1": (5, 5)},
    )
    fake_program = SimpleNamespace()
    ctx = _WebContext(
        program=fake_program,  # type: ignore[arg-type]
        state=fake_state,  # type: ignore[arg-type]
        encounter="encounter.test",
        elapsed=0,
        arena_round=1,
    )
    session._monster_web_context = ctx
    owner_rng = session.rng

    def failing_proceed():
        assert _transaction_owner.get() == (session, ctx)
        fake_state.monster_webs["web.1"]["hp"] = 0
        fake_state.web_aftermath_positions.clear()
        session.rng = Random(999)
        session.rng.randint(1, 20)
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        MonsterWebMixin._intercept_monster_web_action(session, action, failing_proceed)

    assert _transaction_owner.get() is None
    assert session.rng is owner_rng
    assert session._monster_web_context is ctx
    assert fake_state.monster_webs == {"web.1": {"hp": 5}}
    assert fake_state.web_aftermath_positions == {"fighter-1": (5, 5)}

    # Speculative _tactical_resume also restores native tables while returning handled state.
    def resume_proceed():
        fake_state.monster_webs["web.1"]["hp"] = 1
        session._tactical_resume = {"kind": "tactical_mind"}
        return session.to_state()

    resumed = MonsterWebMixin._intercept_monster_web_action(
        session, action, resume_proceed
    )
    assert resumed.kind == "handled"
    assert resumed.state is not None
    assert fake_state.monster_webs == {"web.1": {"hp": 5}}
    assert fake_state.web_aftermath_positions == {"fighter-1": (5, 5)}


@pytest.mark.parametrize(
    "action,match",
    [
        (AcceptDefeatAction(), "Accept defeat"),
        (WorldDoAction(action_id="look"), "World actions"),
        (
            SpellChoicesAction(
                unit_id="fighter-1", revision=0, selection=SpellSelection()
            ),
            "Unsupported action",
        ),
        (LevelUpAction(unit_id="fighter-1", target_level=2, revision=0), "Unsupported action"),
        (ConfirmDeploymentAction(), "Formation has already been confirmed"),
    ],
)
def test_rejected_top_level_and_unsupported_commands_mutate_nothing(
    action: GameAction, match: str
) -> None:
    session = _bare_combat()
    before = _snapshot(session)
    with pytest.raises(ValueError, match=match):
        session.apply(action)
    _assert_unchanged(session, before)


def test_rejected_phase_gate_commands_mutate_nothing() -> None:
    # 1. Pending decision blocks non-decision/non-settle commands
    session = _bare_combat()
    session.pending_decision = PendingDecisionView(
        id=1,
        unit_id="fighter-1",
        label="Choice",
        detail="Pick",
        options=[DecisionOption(id="skip", label="Skip")],
    )
    before = _snapshot(session)
    for blocked in (
        SelectAction(unit_id="fighter-1"),
        MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=6)),
        AttackAction(unit_id="fighter-1", target_id="goblin-1"),
        CastAction(unit_id="fighter-1", ability_id="second_wind"),
        EndTurnAction(),
        CancelMoveAction(stop=Vec2(x=5, y=5)),
        DeployAction(unit_id="fighter-1", target=Vec2(x=5, y=6)),
        InitiativeOrderAction(unit_ids=["fighter-1"]),
    ):
        with pytest.raises(ValueError, match="pending decision"):
            session.apply(blocked)
        _assert_unchanged(session, before)

    # 2. Deployment pending blocks combat commands (except select/deselect/deploy/confirm)
    dep = _bare_combat()
    dep.deployment_pending = True
    dep.show_deployment_zone = True
    before_dep = _snapshot(dep)
    for blocked in (
        MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=6)),
        FlightMoveAction(
            unit_id="fighter-1", target=FlightMoveTarget(x=5, y=6, height_feet=0)
        ),
        FlightCancelAction(stop=FlightMoveTarget(x=5, y=5, height_feet=0)),
        AttackAction(unit_id="fighter-1", target_id="goblin-1"),
        ArmAction(unit_id="fighter-1", action_id="greatsword"),
        CastAction(unit_id="fighter-1", ability_id="second_wind"),
        DashAction(unit_id="fighter-1"),
        DodgeAction(unit_id="fighter-1"),
        DisengageAction(unit_id="fighter-1"),
        HideAction(unit_id="fighter-1"),
        CunningHideAction(unit_id="fighter-1"),
        SearchAction(unit_id="fighter-1"),
        EndTurnAction(),
        SettleMoveAction(),
        SettleCombatAction(),
        CancelMoveAction(stop=Vec2(x=5, y=5)),
        EscapeAction(unit_id="fighter-1"),
    ):
        with pytest.raises(ValueError, match="Confirm formation"):
            dep.apply(blocked)
        _assert_unchanged(dep, before_dep)

    # 3. Initiative ties block actions
    ties = _bare_combat()
    ties.initiative_ties = [["fighter-1", "fighter-2"]]
    before_ties = _snapshot(ties)
    for blocked in (
        SelectAction(unit_id="fighter-1"),
        MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=6)),
        EndTurnAction(),
        SettleMoveAction(),
        SettleCombatAction(),
        CancelMoveAction(stop=Vec2(x=5, y=5)),
    ):
        with pytest.raises(ValueError, match="tied heroes"):
            ties.apply(blocked)
        _assert_unchanged(ties, before_ties)

    # 4. Initiative order blocks non-active combatant and ended combat
    turn = _bare_combat()
    turn.initiative_order = ["goblin-1", "fighter-1"]
    turn.active_unit_id = "goblin-1"
    before_turn = _snapshot(turn)
    with pytest.raises(ValueError, match="Only the active combatant"):
        turn.apply(SelectAction(unit_id="fighter-1"))
    _assert_unchanged(turn, before_turn)

    turn.active_unit_id = None
    before_ended = _snapshot(turn)
    with pytest.raises(ValueError, match="Combat has ended"):
        turn.apply(EndTurnAction())
    _assert_unchanged(turn, before_ended)


def test_rejected_handler_commands_with_optional_checks_mutate_nothing() -> None:
    session = _bare_combat()
    fighter = session.units["fighter-1"]
    fighter.class_level = 2
    fighter.feature_uses["second_wind"] = 1  # Activates Tactical Mind optional_checks snapshot path
    session.apply(SelectAction(unit_id="fighter-1"))
    before = _snapshot(session)

    invalid_actions: list[GameAction] = [
        MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=4)),  # occupied by goblin
        AttackAction(unit_id="fighter-1", target_id="goblin-1", attack_id="longbow"),
        CastAction(unit_id="fighter-1", ability_id="fireball"),
        HideAction(unit_id="fighter-1"),
        CunningHideAction(unit_id="fighter-1"),
        EscapeAction(unit_id="fighter-1"),
        DecideAction(decision_id=999, option_id="use"),
        CancelMoveAction(stop=Vec2(x=5, y=5)),
    ]
    for action in invalid_actions:
        with pytest.raises(ValueError):
            session.apply(action)
        _assert_unchanged(session, before)


def test_playback_queue_preserved_on_rejected_and_settlement_actions() -> None:
    session = _bare_combat()
    session.units["goblin-1"].position = Vec3(x=10, y=10, z=0)
    session.apply(SelectAction(unit_id="fighter-1"))
    move_state = session.apply(MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=6)))
    assert move_state.playback is not None
    assert isinstance(session._pending, PendingMove)

    # Queue a follow-up combat beat behind the active move.
    follow_up = PendingCombat(
        id=session._next_playback_id(),
        attacker_id="fighter-1",
        defender_id="goblin-1",
        resolved=True,
        outcome="hit",
        damage=3,
    )
    session._enqueue(follow_up)
    assert session._playback_queue == [follow_up]

    # Rejected action while playback is pending leaves queue and state intact.
    before = _snapshot(session)
    with pytest.raises(ValueError, match="playback is still playing"):
        session.apply(DashAction(unit_id="fighter-1"))
    _assert_unchanged(session, before)

    # Settling move advances the queue to the follow-up combat playback.
    after_move = session.apply(SettleMoveAction())
    assert session.units["fighter-1"].position == Vec3(x=5, y=6, z=0)
    assert session._pending is follow_up
    assert session._playback_queue == []
    assert after_move.playback is not None
    assert after_move.playback.kind == "combat"

    # Settling combat clears playback cleanly.
    after_combat = session.apply(SettleCombatAction())
    assert session._pending is None
    assert after_combat.playback is None


def test_alternate_session_subclasses_dispatch_without_duplicate_apply() -> None:
    class AlternateGameSession(GameSession):
        pass

    hook_calls: list[str] = []

    class OrderedHooksSubclass(GameSession):
        def _intercept_botanical_support_flight_action(self, action, proceed):
            hook_calls.append("flight")
            return super()._intercept_botanical_support_flight_action(action, proceed)

        def _intercept_botanical_support_action(self, action, proceed):
            hook_calls.append("support_action")
            return super()._intercept_botanical_support_action(action, proceed)

        def _intercept_botanical_scene_runtime_action(self, action, proceed):
            hook_calls.append("scene_runtime")
            return super()._intercept_botanical_scene_runtime_action(action, proceed)

        def _intercept_authored_object_action(self, action, proceed):
            hook_calls.append("authored_object")
            return super()._intercept_authored_object_action(action, proceed)

        def _intercept_monster_web_action(self, action, proceed):
            hook_calls.append("monster_web")
            return super()._intercept_monster_web_action(action, proceed)

    class PartialInterceptorSession(GameSession):
        _intercept_botanical_support_flight_action = None  # type: ignore[assignment]
        _intercept_botanical_support_action = None  # type: ignore[assignment]
        _intercept_botanical_scene_runtime_action = None  # type: ignore[assignment]

        def _intercept_authored_object_action(self, action, proceed):
            hook_calls.append("partial_authored_object")
            return super()._intercept_authored_object_action(action, proceed)

    for cls in (AlternateGameSession, OrderedHooksSubclass, PartialInterceptorSession):
        session = cls(rng=Random(7))
        session.show_deployment_zone = False
        session.deployment_pending = False
        session.deployment_zone = frozenset()
        hero = _hero("hero-1", "Hero", "fighter", (4, 4), "N")
        session.units = {hero.id: hero}
        state = session.apply(SelectAction(unit_id="hero-1"))
        assert state.selected_unit_id == "hero-1"
        assert dispatch_combat_action(session, DeselectAction()).selected_unit_id is None
        assert validate_combat_action(session, DeselectAction()).action_type == "deselect"
    assert hook_calls == [
        "flight",
        "support_action",
        "scene_runtime",
        "authored_object",
        "monster_web",
        "flight",
        "support_action",
        "scene_runtime",
        "authored_object",
        "monster_web",
        "partial_authored_object",
        "partial_authored_object",
    ]


def test_botanical_support_flight_interceptor_delegates_and_restores_on_error() -> None:
    from models import FlightMoveAction
    from test_bm28_support_flight import paid_top

    session = _bare_combat()
    select = SelectAction(unit_id="fighter-1")
    settle = SettleMoveAction()

    # Non-settle_move and non-PendingFlightMove actions delegate without copying.
    assert (
        BotanicalSupportFlightMixin._intercept_botanical_support_flight_action(
            session, select, lambda: session.to_state()
        ).kind
        == "delegate"
    )
    assert (
        BotanicalSupportFlightMixin._intercept_botanical_support_flight_action(
            session, settle, lambda: session.to_state()
        ).kind
        == "delegate"
    )

    # Matching settle_move + PendingFlightMove + live _SceneOwner rolls back on error.
    _, work, game, _, actor = paid_top()
    game.apply(FlightMoveAction(unit_id=actor.id, target={"x": 5, "y": 10, "height_feet": 15}))
    owner = game._botanical_scene_owner
    baseline_hp = actor.hp
    baseline_rng = work.rng.getstate()

    def failing_proceed():
        actor.hp = 1
        game.rng.randint(1, 20)
        raise ValueError("flight boom")

    with pytest.raises(ValueError, match="flight boom"):
        BotanicalSupportFlightMixin._intercept_botanical_support_flight_action(
            game, settle, failing_proceed
        )
    assert actor.hp == baseline_hp
    assert work.rng.getstate() == baseline_rng
    assert game._botanical_scene_owner is owner
    assert game.rng is work.rng

    # _tactical_resume delegates without intercepting.
    game._tactical_resume = {"kind": "tactical_mind"}
    assert (
        BotanicalSupportFlightMixin._intercept_botanical_support_flight_action(
            game, settle, lambda: game.to_state()
        ).kind
        == "delegate"
    )


def test_botanical_support_action_and_scene_runtime_interceptors(monkeypatch) -> None:
    session = _bare_combat()
    action = SelectAction(unit_id="fighter-1")

    # Unbound delegates cleanly for both botanical interceptors.
    assert (
        BotanicalSupportActionMixin._intercept_botanical_support_action(
            session, action, lambda: session.to_state()
        ).kind
        == "delegate"
    )
    assert (
        BotanicalSceneRuntimeMixin._intercept_botanical_scene_runtime_action(
            session, action, lambda: session.to_state()
        ).kind
        == "delegate"
    )

    # Active read-only body observation blocks any mutation before delegating.
    obs_token = _OBSERVATION.set(object())
    try:
        with pytest.raises(ValueError, match="support_actions_body_observation_is_read_only"):
            session.apply(action)
    finally:
        _OBSERVATION.reset(obs_token)

    # Active support enters support_action_scope and returns handled.
    expected_state = session.to_state()
    session._botanical_scene_owner = object()
    monkeypatch.setattr("game_botanical_support_actions._has_support", lambda g: True)
    monkeypatch.setattr("game_botanical_support_actions._actual_owner", lambda g: session._botanical_scene_owner)
    monkeypatch.setattr("game_botanical_support_actions._require_geometry_readers", lambda: None)

    def scoped_proceed():
        scoped = SUPPORT_ACTION_CURRENT.get()
        assert scoped is not None and scoped.game is session
        return expected_state

    outcome = BotanicalSupportActionMixin._intercept_botanical_support_action(
        session, action, scoped_proceed
    )
    assert outcome.kind == "handled"
    assert outcome.state is expected_state
    assert SUPPORT_ACTION_CURRENT.get() is None

    # BotanicalSceneRuntimeMixin enforces _require_supported_action_consumer before delegating.
    called = 0

    def fail_consumer():
        nonlocal called
        called += 1
        raise ValueError("actual_supported_object_action_and_view_consumers_required")

    monkeypatch.setattr(session, "_require_supported_action_consumer", fail_consumer)
    with pytest.raises(ValueError, match="actual_supported_object_action_and_view_consumers_required"):
        BotanicalSceneRuntimeMixin._intercept_botanical_scene_runtime_action(
            session, action, lambda: session.to_state()
        )
    assert called == 1


def test_authored_object_interceptor_and_combat_dispatch_paths() -> None:
    from test_bm26b_contract import cabinet_package
    from test_bm29a_arena import active
    from test_candidate import catalog

    session = _bare_combat()
    action = SelectAction(unit_id="fighter-1")
    assert (
        AuthoredObjectAttackMixin._intercept_authored_object_action(
            session, action, lambda: session.to_state()
        ).kind
        == "delegate"
    )

    fake_state = SimpleNamespace(
        authored_objects={"object.cabinet": {"hp": 10}},
        containers={"cabinet": {"status": "locked"}},
    )
    owner = _ObjectOwner(
        program=SimpleNamespace(),
        state=fake_state,  # type: ignore[arg-type]
        placements={},
    )
    session._authored_object_owner = owner
    owner_rng = session.rng

    def failing_proceed():
        assert _object_work.get() == (session, owner)
        fake_state.authored_objects["object.cabinet"]["hp"] = 0
        fake_state.containers["cabinet"]["status"] = "open"
        session.rng = Random(999)
        session.rng.randint(1, 20)
        raise ValueError("object boom")

    with pytest.raises(ValueError, match="object boom"):
        AuthoredObjectAttackMixin._intercept_authored_object_action(
            session, action, failing_proceed
        )
    assert _object_work.get() is None
    assert session.rng is owner_rng
    assert session._authored_object_owner is owner
    assert fake_state.authored_objects == {"object.cabinet": {"hp": 10}}
    assert fake_state.containers == {"cabinet": {"status": "locked"}}

    # Speculative _tactical_resume also restores authored_objects/containers.
    def resume_proceed():
        fake_state.authored_objects["object.cabinet"]["hp"] = 2
        session._tactical_resume = {"kind": "tactical_mind"}
        return session.to_state()

    resumed = AuthoredObjectAttackMixin._intercept_authored_object_action(
        session, action, resume_proceed
    )
    assert resumed.kind == "handled"
    assert fake_state.authored_objects == {"object.cabinet": {"hp": 10}}
    assert fake_state.containers == {"cabinet": {"status": "locked"}}

    # Full GameSession.apply dispatch on a real AuthoredObjectUnit (valid + rejected).
    old, _ = active()
    raw = old.ir.model_dump(mode="json")
    cab = cabinet_package()
    raw["items"].append(cab["items"][-1])
    raw["item_sources"].append(cab["item_sources"][-1])
    raw["containers"] = cab["containers"]
    raw["authored_objects"] = cab["authored_objects"]
    host = DistrictSession(
        c6.Candidate.model_validate(raw),
        list(old.state.party.records.values()),
        catalog=catalog(),
    )
    state = host.state
    state.location = "room"
    state.visited_locations.add("room")
    state.known_locations.add("room")
    state.mode, state.active_encounter = "combat", "encounter.probe"
    game = botanical_arena.build_botanical_arena(
        host.program, state, host._work.rng, lambda key: host.texts[key].text
    )
    game.deployment_pending = False
    game._start_individual_turn(game.units["fighter"])
    game.selected_unit_id = "fighter"
    game.units["fighter"].position = Vec3(x=5, y=11, z=0)
    game.bind_authored_objects(
        host.program,
        state,
        {
            "object.cabinet": ObjectPlacement(
                position=Vec3(x=5, y=10, z=0), footprint_w=1, footprint_h=1
            )
        },
    )
    assert isinstance(game.units["object.cabinet"], AuthoredObjectUnit)

    # Rejected object attack (invalid attack_id) leaves HP, containers, and RNG unchanged.
    before_rng = game.rng.getstate()
    before_objects = deepcopy(state.authored_objects)
    before_containers = deepcopy(state.containers)
    with pytest.raises(ValueError, match="actual_selected_held_attack_required"):
        game.apply(AttackAction(unit_id="fighter", target_id="object.cabinet", attack_id="longbow"))
    assert game.rng.getstate() == before_rng
    assert state.authored_objects == before_objects
    assert state.containers == before_containers

    # Real authored-object strike through GameSession.apply settles playback cleanly.
    attack_state = game.apply(AttackAction(unit_id="fighter", target_id="object.cabinet"))
    assert attack_state.playback is not None
    assert game._pending is not None
    assert game._object_noise == {"encounter.probe"}
    assert state.authored_objects["object.cabinet"].hp == game.units["object.cabinet"].hp
    settled = game.apply(SettleCombatAction())
    assert settled.playback is None
    assert game._pending is None


def test_gamesession_mro_overrides_retired_to_zero() -> None:
    """Ensure GameSession.__mro__ retains zero multi-class method overrides."""
    from game_action_dispatch import (
        ABILITY_ENABLEMENT_ADJUSTERS,
        AREA_OCCUPANTS_HOOKS,
        AREA_SHAPE_HOOKS,
        FLIGHT_EVENTS_HOOKS,
        FLIGHT_QUEUE_VALIDATOR_HOOKS,
        FLIGHT_ROUTES_HOOKS,
        HURT_INTERCEPTOR_HOOKS,
        MEASURED_REMAINING_GUARD_HOOKS,
        STATE_PROJECTION_HOOKS,
        TARGETING_LIST_HOOKS,
        WALK_QUEUE_VALIDATOR_HOOKS,
    )
    from game_botanical_fireball_volume import BotanicalFireballVolumeMixin
    from game_botanical_navigation import BotanicalNavigationMixin
    from game_botanical_quiet_movement import QuietMovementGameMixin
    from game_c5_actions import C5ActionMixin
    from game_c5_aid import C5AidMixin, StandaloneAidResolverAdapter
    from game_c5_fireball import C5FireballMixin
    from game_c5_flight import C5FlightMixin
    from game_monsters import MonsterMixin
    from game_playback import PlaybackQueueMixin
    from game_status import StatusAbilityMixin
    from game_visibility import VisibilityMixin
    from game_wave_d2 import WaveD2Mixin
    from game_web import WebMixin

    method_owners: dict[str, list[type]] = {}
    for cls in GameSession.__mro__:
        if cls is object:
            continue
        for name, value in cls.__dict__.items():
            if name.startswith("__") and name.endswith("__"):
                continue
            if callable(value):
                method_owners.setdefault(name, []).append(cls)

    multi_class_methods = {
        name: [cls.__name__ for cls in owners]
        for name, owners in method_owners.items()
        if len(owners) > 1
    }
    assert multi_class_methods == {}, (
        f"Unexpected multi-class overrides on GameSession.__mro__: {multi_class_methods}"
    )
    assert "_resolve_ability" not in C5AidMixin.__dict__
    assert StandaloneAidResolverAdapter not in GameSession.__mro__

    expected_single_owners: dict[str, type] = {
        "apply": _GameSessionBase,
        "to_state": _GameSessionBase,
        "_resolve_ability": _GameSessionBase,
        "_advance_queue": _GameSessionBase,
        "_attack": _GameSessionBase,
        "_hurt": _GameSessionBase,
        "_remove_dead": _GameSessionBase,
        "_targeting_lists": _GameSessionBase,
        "_combat_actions": _GameSessionBase,
        "_move": _GameSessionBase,
        "_apply_walk": _GameSessionBase,
        "_walk_events_with_oa": _GameSessionBase,
        "_require_supported_action_consumer": BotanicalSceneRuntimeMixin,
        "_enqueue": PlaybackQueueMixin,
        "_validate_queued_walk": PlaybackQueueMixin,
        "_validate_queued_flight": C5FlightMixin,
        "_flight_routes": C5FlightMixin,
        "_flight_events": C5FlightMixin,
        "_flight_move_views": C5FlightMixin,
        "_flight_discovery_route": C5FlightMixin,
        "_cancel_flight": C5FlightMixin,
        "_settle_flight_move": C5FlightMixin,
        "_settle_lost_flight": C5FlightMixin,
        "_settle_fall_plan": C5FlightMixin,
        "_settle_object_support_loss": C5FlightMixin,
        "_project_measured_remaining": C5FlightMixin,
        "_measured_view_heights": C5FlightMixin,
        "_measured_view_supports": C5FlightMixin,
        "_measured_ground_playback_heights": C5FlightMixin,
        "_resolve_block_event": MonsterMixin,
        "_visibility": VisibilityMixin,
        "_discovery_path": VisibilityMixin,
        "_split_web_moves": WebMixin,
        "_ignite_webs": WebMixin,
        "_botanical_paths": BotanicalNavigationMixin,
        "_botanical_chase": BotanicalNavigationMixin,
        "_botanical_opportunity_hits": BotanicalNavigationMixin,
        "_ability_enablement": C5ActionMixin,
        "_walk_path_cost": C5ActionMixin,
        "_legal_walk_prefix": C5ActionMixin,
        "_feature_move_paths": C5ActionMixin,
        "_offer_feature_move": C5ActionMixin,
        "_use_feature_move": C5ActionMixin,
        "_cast_status_area": StatusAbilityMixin,
        "_area_aim_tiles": StatusAbilityMixin,
        "_area_shape": StatusAbilityMixin,
        "_area_occupants": StatusAbilityMixin,
        "_resolve_fireball": C5FireballMixin,
        "_fireball_grid_guard": C5FireballMixin,
        "_fireball_grid_aims": C5FireballMixin,
        "_fireball_volume": C5FireballMixin,
        "_resolve_aid": C5AidMixin,
    }
    for method_name, expected_owner in expected_single_owners.items():
        assert method_owners.get(method_name) == [expected_owner], (
            f"Expected single owner {expected_owner.__name__} for {method_name}, "
            f"got {[c.__name__ for c in method_owners.get(method_name, [])]}"
        )

    expected_hook_chains: tuple[tuple[tuple[str, ...], tuple[type, ...]], ...] = (
        (
            STATE_PROJECTION_HOOKS,
            (
                BotanicalSupportActionMixin,
                BotanicalSceneRuntimeMixin,
                BotanicalFireballVolumeMixin,
                AuthoredObjectAttackMixin,
            ),
        ),
        (
            WALK_QUEUE_VALIDATOR_HOOKS,
            (
                QuietMovementGameMixin,
                BotanicalSupportFlightMixin,
                BotanicalSupportActionMixin,
            ),
        ),
        (
            FLIGHT_QUEUE_VALIDATOR_HOOKS,
            (
                BotanicalSupportFlightMixin,
                BotanicalSupportActionMixin,
            ),
        ),
        (
            HURT_INTERCEPTOR_HOOKS,
            (
                AuthoredObjectAttackMixin,
                MonsterWebMixin,
            ),
        ),
        (
            TARGETING_LIST_HOOKS,
            (
                QuietMovementGameMixin,
                BotanicalSupportActionMixin,
            ),
        ),
        (
            MEASURED_REMAINING_GUARD_HOOKS,
            (
                QuietMovementGameMixin,
                BotanicalSupportFlightMixin,
            ),
        ),
        (
            FLIGHT_ROUTES_HOOKS,
            (
                BotanicalSupportFlightMixin,
                BotanicalSupportActionMixin,
            ),
        ),
        (
            FLIGHT_EVENTS_HOOKS,
            (
                BotanicalSupportFlightMixin,
                BotanicalSupportActionMixin,
            ),
        ),
        (
            ABILITY_ENABLEMENT_ADJUSTERS,
            (
                C5FlightMixin,
                C5FireballMixin,
                WaveD2Mixin,
            ),
        ),
        (
            AREA_SHAPE_HOOKS,
            (
                BotanicalFireballVolumeMixin,
                C5FireballMixin,
            ),
        ),
        (
            AREA_OCCUPANTS_HOOKS,
            (
                BotanicalFireballVolumeMixin,
                C5FireballMixin,
            ),
        ),
    )
    for hook_tuple, expected_mixins in expected_hook_chains:
        assert len(hook_tuple) == len(set(hook_tuple))
        for hook_name, expected_mixin in zip(hook_tuple, expected_mixins, strict=True):
            assert hook_name in expected_mixin.__dict__, (
                f"Expected hook {hook_name} on {expected_mixin.__name__}"
            )
            assert getattr(GameSession, hook_name) is getattr(expected_mixin, hook_name)
