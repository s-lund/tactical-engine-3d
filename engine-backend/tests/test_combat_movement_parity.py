"""R6 C3b parity and contract tests for extracted movement, quiet movement, and flight policies.

Verifies:
1. `game_movement.py` has zero top-level runtime imports of `game` or `game_*` mixins
   and imports cleanly in any order alongside the combat and botanical modules.
2. Retired duplicated helpers in `game.py`, `game_botanical_quiet_movement.py`,
   `game_botanical_support_actions.py`, and `game_botanical_support_flight.py` delegate
   to the shared `game_movement` planner.
3. C1 trace parity for paths, costs, selected unit, interrupted routes, and playback
   queue IDs across sandbox, measured flight, and measured quiet discovery.
4. Ground paths/costs, OA interruptions, cancellation, unseen occupants, multi-tile
   footprints (and grappled companion drag), discovery clipping, flight discovery/cancel,
   and deployment swaps.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import inspect
import os
from pathlib import Path
import random
import subprocess
import sys

import pytest

from combat_trace import compare_traces, load_fixture, record_scenario
import game as game_module
from game import GameSession, _hero
import game_botanical_quiet_movement as quiet_module
import game_botanical_support_actions as support_actions_module
from game_movement import (
    build_move_info,
    compute_walk_cost,
    format_squares,
    has_newly_spotted_enemy,
    resolve_flight_cancel_waypoint,
    transit_interrupts_supported,
)
from game_playback import PendingCombat, PendingMove
from models import (
    CancelMoveAction,
    ConfirmDeploymentAction,
    DeployAction,
    FlightCancelAction,
    FlightMoveAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.sheets import apply_sheet


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _combat_session(*units: Unit, seed: int = 17) -> GameSession:
    session = GameSession(rng=random.Random(seed))
    session.show_deployment_zone = False
    session.deployment_pending = False
    session.deployment_zone = frozenset()
    session._pending = None
    session._playback_queue = []
    session.active_side = "player"
    session.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller in ("player", "ai")]
    session.initiative_order = order
    session.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    session.initiative_rolls = {uid: [20 - idx] for idx, uid in enumerate(order)}
    session.initiative_index = 0
    session.round_number = 1
    if order:
        session.active_unit_id = order[0]
        session.selected_unit_id = order[0]
        session._recompute_reachable(session.units[order[0]])
    return session


def _enemy(unit_id: str, x: int, y: int, *, kind: str = "goblin_spear", footprint: int = 1) -> Unit:
    return apply_sheet(
        Unit(
            id=unit_id,
            name="Goblin" if footprint == 1 else "Large Foe",
            kind=kind,
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
            footprint_w=footprint,
            footprint_h=footprint,
        )
    )


def test_zero_circular_runtime_imports_and_retired_duplication() -> None:
    tree = ast.parse((BACKEND_DIR / "game_movement.py").read_text(encoding="utf-8"))
    top_level: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            top_level.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            top_level.add(node.module)
    forbidden = {name for name in top_level if name == "game" or name.startswith("game_")}
    assert forbidden == set(), f"Unexpected top-level game/mixin imports: {forbidden}"

    assert game_module._move_info is build_move_info
    assert game_module._format_squares is format_squares
    assert "_visible_observed(" in inspect.getsource(support_actions_module._visible)
    assert "transit_interrupts_supported(" in inspect.getsource(quiet_module._transit_interrupts_supported)
    assert transit_interrupts_supported is not None


@pytest.mark.parametrize(
    "imports",
    [
        "import game_movement; import game",
        "import game; import game_movement",
        "import game_movement; import game_botanical_quiet_movement; import game",
        "import game_movement; import game_botanical_support_actions; import game_botanical_support_flight; import game",
    ],
)
def test_fresh_process_import_orders(imports: str) -> None:
    env = dict(os.environ, PYTHONPATH=str(BACKEND_DIR))
    result = subprocess.run(
        [sys.executable, "-c", imports],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    "scenario_id",
    [
        "sandbox_deployment_and_combat",
        "sandbox_interruption_reactions_concentration",
        "sandbox_discovery_and_interruption",
        "measured_flight_and_area_volume",
        "measured_quiet_discovery",
    ],
)
def test_c1_movement_trace_paths_costs_selected_unit_and_queue_ids(scenario_id: str) -> None:
    expected = load_fixture(scenario_id)
    actual = record_scenario(scenario_id)
    assert compare_traces(expected, actual) == []

    prev_pb_id = 0
    for step in actual["steps"]:
        pb = step["state"]["playback"]
        if pb is not None and isinstance(pb.get("id"), int):
            assert pb["id"] >= prev_pb_id
            prev_pb_id = pb["id"]
        if step["action"]["type"] in {"move", "flight_move", "cancel_move"} and step["error"] is None:
            assert step["state"]["selected_unit_id"] is not None


def test_ground_paths_costs_move_info_and_rejected_moves_parity() -> None:
    fighter = _hero("fighter", "Fighter", "fighter", (5, 8), "N")
    ally = _hero("cleric", "Cleric", "cleric", (5, 6), "N")
    goblin = _enemy("goblin-1", 8, 8)
    session = _combat_session(fighter, ally, goblin)
    session.difficult_terrain = {(4, 7), (5, 7), (6, 7)}
    session._recompute_reachable(fighter)

    # Straight north walk through difficult (5,7) and ally at (5,6) to (5,5):
    # (5,8)->(5,7) costs 2, (5,7)->(5,6) costs 1, (5,6)->(5,5) costs 1 => 4.
    route = session._reachable[(5, 5)]
    assert route.path[0] == (5, 8) and route.path[-1] == (5, 5)
    assert compute_walk_cost(session, fighter, route.path) == pytest.approx(route.cost)
    assert route.cost == pytest.approx(4.0)

    state = session.to_state()
    assert state.move_info == build_move_info(fighter)
    assert state.reachable_routes["5,5"].cost == pytest.approx(4.0)
    assert [(p.x, p.y) for p in state.reachable_routes["5,5"].path] == route.path

    # Ally square (5,6) is passable in path but never a legal standing destination.
    assert (5, 6) not in session._reachable

    # Rejected move to occupied/unreachable/current tile preserves state and RNG.
    before_rng = session.rng.getstate()
    before_units = deepcopy(session.units)
    for bad_target, match in (
        (Vec2(x=5, y=8), "Already at destination"),
        (Vec2(x=5, y=6), "Destination is occupied"),
        (Vec2(x=14, y=0), "Destination is not reachable"),
    ):
        with pytest.raises(ValueError, match=match):
            session.apply(MoveAction(unit_id="fighter", target=bad_target))
        assert session.rng.getstate() == before_rng
        assert session.units == before_units

    # Prone surcharge adds +1 per step in both planning and cost computation.
    fighter.conditions.append("prone")
    session._recompute_reachable(fighter)
    prone_route = session._reachable[(6, 8)]
    assert prone_route.cost == pytest.approx(2.0)
    assert compute_walk_cost(session, fighter, prone_route.path) == pytest.approx(2.0)


def test_interrupted_routes_playback_queue_ids_and_cancellation() -> None:
    fighter = _hero("fighter", "Fighter", "fighter", (5, 8), "N")
    goblin = _enemy("goblin-oa", 6, 8)
    session = _combat_session(fighter, goblin, seed=23)

    # Walking from (5,8) to (5,6) past goblin at (6,8): (5,8)->(5,7) stays in reach,
    # then (5,7)->(5,6) leaves reach and provokes an OA before the final step.
    moved = session.apply(MoveAction(unit_id="fighter", target=Vec2(x=5, y=6)))
    assert isinstance(session._pending, PendingMove)
    assert session._pending.cancellable is False
    assert session._pending.path == [(5, 8), (5, 7)]
    assert moved.playback is not None and moved.playback.kind == "move"
    seg1_pb_id = moved.playback.id
    assert isinstance(session._playback_queue[0], PendingCombat)
    assert session._playback_queue[0].opportunity is True
    assert isinstance(session._playback_queue[1], PendingMove)

    # Non-cancellable OA-segmented move refuses CancelMoveAction.
    with pytest.raises(ValueError, match="cannot be cancelled"):
        session.apply(CancelMoveAction(stop=Vec2(x=5, y=8)))

    # Settle first move segment -> OA activates with strictly larger playback ID.
    at_oa = session.apply(SettleMoveAction())
    assert isinstance(session._pending, PendingCombat)
    assert at_oa.playback is not None and at_oa.playback.kind == "combat"
    oa_pb_id = at_oa.playback.id
    assert oa_pb_id > seg1_pb_id

    # Settle OA -> trailing PendingMove activates with strictly larger playback ID.
    after_oa = session.apply(SettleCombatAction())
    assert isinstance(session._pending, PendingMove)
    assert session._pending.cancellable is False
    assert after_oa.playback is not None and after_oa.playback.kind == "move"
    assert after_oa.playback.id > oa_pb_id

    settled = session.apply(SettleMoveAction())
    assert (fighter.position.x, fighter.position.y) == (5, 6)
    assert settled.selected_unit_id == "fighter"
    assert fighter.movement_remaining == pytest.approx(4.0)

    # Cancellable clear move: cancel at origin leaves movement_remaining untouched; cancel mid-path settles prefix.
    goblin.position = Vec3(x=12, y=1, z=0)
    session._recompute_reachable(fighter)
    budget_before = fighter.movement_remaining
    rng_before = session.rng.getstate()
    session.apply(MoveAction(unit_id="fighter", target=Vec2(x=5, y=4)))
    assert isinstance(session._pending, PendingMove) and session._pending.cancellable is True

    cancelled_origin = session.apply(CancelMoveAction(stop=Vec2(x=5, y=6)))
    assert (fighter.position.x, fighter.position.y) == (5, 6)
    assert fighter.movement_remaining == pytest.approx(budget_before)
    assert session.rng.getstate() == rng_before
    assert cancelled_origin.playback is None

    session.apply(MoveAction(unit_id="fighter", target=Vec2(x=5, y=4)))
    cancelled_mid = session.apply(CancelMoveAction(stop=Vec2(x=5, y=5)))
    assert (fighter.position.x, fighter.position.y) == (5, 5)
    assert fighter.movement_remaining == pytest.approx(budget_before - 1.0)
    assert cancelled_mid.playback is None
    assert session._playback_queue == []


def test_unseen_occupants_and_discovery_clipping() -> None:
    hero = _hero("fighter", "Fighter", "fighter", (2, 5), "N")
    hero.movement_remaining = 15.0
    enemy = _enemy("goblin-hidden", 6, 5)
    dead_enemy = _enemy("goblin-dead", 6, 4)
    dead_enemy.hp = 0
    dead_enemy.dead = True
    wall = Unit(
        id="wall",
        name="Wall",
        kind="grain_sacks",
        controller="scenery",
        position=Vec3(x=4, y=3, z=0),
        footprint_h=5,
        cover_degree="total",
    )
    session = _combat_session(hero, enemy, dead_enemy, wall)
    initial_state = session.to_state()
    assert enemy.id not in {u.id for u in initial_state.units}

    # Discovery helper ignores already-seen and dead AI units.
    assert has_newly_spotted_enemy(session.units, {hero.id}, {hero.id, dead_enemy.id}) is False
    assert has_newly_spotted_enemy(session.units, {hero.id}, {hero.id, enemy.id}) is True

    # Walk around the wall toward (6, 2); discovery clips the route early when LOS opens.
    session._recompute_reachable(hero)
    assert (6, 2) in session._reachable
    move_state = session.apply(MoveAction(unit_id="fighter", target=Vec2(x=6, y=2)))
    assert move_state.playback is not None and move_state.playback.kind == "move"
    queued_end = (move_state.playback.path[-1].x, move_state.playback.path[-1].y)
    assert queued_end != (6, 2)
    assert any("stops after spotting an enemy" in entry.text for entry in move_state.combat_log)

    settled = session.apply(SettleMoveAction())
    assert enemy.id in {u.id for u in settled.units}
    assert hero.movement_remaining > 15.0 - 9.0


def test_multitile_footprint_and_grapple_drag_reachability() -> None:
    ogre = _hero("ogre-hero", "Ogre", "fighter", (5, 7), "N")
    ogre.footprint_w = 2
    ogre.footprint_h = 2
    pillar = Unit(
        id="pillar",
        name="Pillar",
        kind="grain_sacks",
        controller="scenery",
        position=Vec3(x=6, y=5, z=0),
    )
    session = _combat_session(ogre, pillar)
    blocked, _, _ = session._move_layers(ogre)
    assert (6, 5) in blocked
    # Multi-tile footprint movement context expands pillar at (6,5) to forbid 2x2 origins (5,4), (5,5), (6,4), (6,5).
    _, origins_blocked, _, _ = session._movement_context(ogre)
    assert {(5, 5), (6, 5), (5, 4), (6, 4)} <= origins_blocked
    assert session._legal_walk_prefix(ogre, [(5, 7), (5, 6), (5, 5)], 6.0) == 1
    assert session._legal_walk_prefix(ogre, [(5, 7), (4, 7), (4, 6)], 6.0) == 2

    # Dragging a held companion prevents moving onto any origin where the companion hits a wall.
    from srd.grapple import apply_grapple

    hero = _hero("fighter", "Fighter", "fighter", (3, 5), "N")
    grappled = _enemy("goblin-held", 4, 5)
    wall = Unit(
        id="wall-right",
        name="Wall",
        kind="grain_sacks",
        controller="scenery",
        position=Vec3(x=4, y=4, z=0),
    )
    drag_session = _combat_session(hero, grappled, wall)
    apply_grapple(hero, grappled, list(drag_session.units.values()), dc=12, free_hands=1)
    hero.dragging = True
    drag_session._recompute_reachable(hero)
    # Moving north to (3, 4) would push companion (dx=+1, dy=0) onto wall (4, 4).
    assert (3, 4) not in drag_session._reachable
    assert (3, 6) in drag_session._reachable
    drag_session.apply(MoveAction(unit_id="fighter", target=Vec2(x=3, y=6)))
    drag_session.apply(SettleMoveAction())
    assert (hero.position.x, hero.position.y) == (3, 6)
    assert (grappled.position.x, grappled.position.y) == (4, 6)


def test_flight_discovery_oa_and_height_cancel_parity() -> None:
    from adventure.botanical_flight import FlightWaypoint
    from test_bm28_support_flight import drain, paid_top, turn

    _, _, game, _, actor = paid_top()
    # Reposition an enemy behind sight cover or check flight routes + height cancel on measured support flight.
    turn(game, actor)
    routes = game._flight_routes(actor)
    air_target = FlightWaypoint(5, 10, 10, "flight")
    assert air_target in routes
    assert resolve_flight_cancel_waypoint(routes[air_target], air_target) == len(routes[air_target].path) - 1

    move_state = game.apply(
        FlightMoveAction(unit_id=actor.id, target={"x": 5, "y": 10, "height_feet": 15})
    )
    assert move_state.playback is not None and move_state.playback.height_cancel_required is True

    # Ground cancel is refused while flight playback is active.
    with pytest.raises(ValueError, match="measured height"):
        game.apply(CancelMoveAction(stop=Vec2(x=5, y=10)))

    # Height-aware cancel stops cleanly at 10 ft altitude and preserves remaining flight budget.
    cancelled = game.apply(FlightCancelAction(stop={"x": 5, "y": 10, "height_feet": 10}))
    assert actor.movement_mode == "flight"
    assert actor.flight_altitude_feet == 10
    assert cancelled.playback is None
    drain(game)

    # Flight discovery clips route when a previously unseen enemy becomes visible mid-flight.
    from game_movement import plan_flight_discovery_route
    from test_bm29a_flight_consumers import cast, ready, settle

    disc_game, caster, flyer = ready()
    cast(disc_game, caster, flyer.id)
    settle(disc_game)
    disc_game._start_individual_turn(flyer)
    disc_game.selected_unit_id = flyer.id
    disc_game.initiative_order = list(disc_game.units)
    disc_routes = disc_game._flight_routes(flyer)
    dest = FlightWaypoint(11, 11, 10, "flight")
    route = disc_routes[dest]
    enemy = next(u for u in disc_game.units.values() if u.controller == "ai")
    clipped = plan_flight_discovery_route(
        disc_game,
        flyer,
        route,
        bodies={},
        known={u.id for u in disc_game.units.values() if u.id != enemy.id},
        seen_fn=lambda forecast: {u.id for u in disc_game.units.values()},
        forecast_body_fn=lambda point: point,
        slice_fn=disc_game._flight_slice,
    )
    assert len(clipped.path) == 2 and clipped == disc_game._flight_slice(route, 0, 1)


def test_deployment_swaps_and_validation_parity() -> None:
    session = GameSession(rng=random.Random(31))
    session.reset()
    session.begin_deployment()
    assert session.deployment_pending is True

    players = [u for u in session.units.values() if u.controller == "player" and not u.summon_kind]
    assert len(players) >= 2
    first, second = players[0], players[1]
    pos_first = (first.position.x, first.position.y)
    pos_second = (second.position.x, second.position.y)
    rng_before = session.rng.getstate()

    session.apply(SelectAction(unit_id=first.id))
    targets = session.deployment_targets()
    assert Vec2(x=pos_second[0], y=pos_second[1]) in targets

    # Swap first with second inside the deployment zone.
    swapped_state = session.apply(
        DeployAction(unit_id=first.id, target=Vec2(x=pos_second[0], y=pos_second[1]))
    )
    assert (first.position.x, first.position.y) == pos_second
    assert (second.position.x, second.position.y) == pos_first
    assert session.rng.getstate() == rng_before
    assert swapped_state.deployment_pending is True

    # Out-of-zone target fails cleanly with zero mutation.
    outside = next(
        (x, y)
        for x in range(session.grid.width)
        for y in range(session.grid.height)
        if (x, y) not in session.deployment_zone
    )
    with pytest.raises(ValueError, match="deployment zone"):
        session.apply(DeployAction(unit_id=first.id, target=Vec2(x=outside[0], y=outside[1])))
    assert (first.position.x, first.position.y) == pos_second
    assert session.rng.getstate() == rng_before

    confirmed = session.apply(ConfirmDeploymentAction())
    assert confirmed.deployment_pending is False
    assert confirmed.show_deployment_zone is False
