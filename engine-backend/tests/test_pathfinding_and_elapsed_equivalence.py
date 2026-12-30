"""Differential equivalence tests for Stage 2 hot-loop optimizations.

Verifies that:
1. Lazy PathResult materialization and hoisted grid edge costs in pathfinding.py
   produce bit-for-bit identical reachable sets, costs, paths, facings, and
   GameSession/AI/Fear outcomes as eager route computation.
2. Quiescent round fast-forwarding in game_botanical_scene_elapsed.py produces
   exact identical State, RNG, reaction-start sets, and game clock counters as
   the unoptimized round-by-round loop (and never bypasses active timers or
   monkeypatched _status_tick observers).
"""
from __future__ import annotations

from copy import copy, deepcopy
from dataclasses import asdict, fields, is_dataclass, replace
import pickle
import random

import pytest

import ai
import game_botanical_scene_elapsed as elapsed_mod
from adventure import district_services as services
from adventure.district import DistrictSession
from adventure.candidate import Candidate
from game import GameSession, _hero
from game_status import StatusAbilityMixin
from grid import Grid
from models import CharacterDraft, SelectAction, Unit, Vec3
from pathfinding import PathResult, _best_costs, _preferred_route, dijkstra_reachable
from srd.character import finalize_character
from test_candidate import catalog, package


@pytest.mark.parametrize(
    "grid,start,budget,blocked,no_stand,difficult",
    [
        (Grid(15, 15), (7, 7), 6.0, set(), set(), set()),
        (
            Grid(12, 12),
            (2, 2),
            7.0,
            {(4, 2), (4, 3), (4, 4), (3, 5)},
            {(3, 2), (2, 3)},
            {(5, 2), (5, 3), (6, 3), (3, 4)},
        ),
        (
            Grid(
                10,
                10,
                movement_surcharge=1,
                swimming_tiles=frozenset({(3, 3), (4, 3), (4, 4)}),
                swim_speed=False,
            ),
            (2, 3),
            6.0,
            {(5, 3)},
            {(3, 2)},
            {(4, 4)},
        ),
        (
            Grid(
                10,
                10,
                heights=tuple((x, y, 10 if x >= 4 else 0) for x in range(10) for y in range(10)),
                climb_speed=False,
            ),
            (2, 4),
            8.0,
            {(3, 3)},
            set(),
            {(4, 4)},
        ),
        (
            Grid(
                10,
                10,
                heights=tuple((x, y, 10 if x >= 4 else 0) for x in range(10) for y in range(10)),
                climb_speed=True,
                swimming_tiles=frozenset({(3, 4), (4, 4)}),
                swim_speed=True,
            ),
            (2, 4),
            8.0,
            set(),
            {(3, 4)},
            {(4, 4)},
        ),
    ],
)
def test_lazy_dijkstra_reachable_matches_eager_preferred_route_every_tile(
    grid, start, budget, blocked, no_stand, difficult
):
    reached = dijkstra_reachable(grid, start, budget, blocked, no_stand=no_stand, difficult=difficult)
    blocked_clean = set(blocked) - {start}
    hard_clean = set(difficult)
    best_cost = _best_costs(grid, start, blocked_clean, hard_clean, max_cost=budget, stop_at_goal=None)

    expected_tiles = {tile for tile in best_cost if tile == start or tile not in no_stand}
    assert set(reached.keys()) == expected_tiles

    # Non-start entries stay lazy until .path or .facings is accessed, even across deepcopy.
    non_start = [tile for tile in expected_tiles if tile != start]
    assert non_start
    assert all(reached[tile]._lazy is not None for tile in non_start)

    copied = deepcopy(reached)
    assert all(copied[tile]._lazy is not None for tile in non_start)
    assert all(reached[tile]._lazy is not None for tile in non_start)

    for tile in sorted(expected_tiles):
        eager_path, eager_facings = _preferred_route(
            grid, start, tile, best_cost, blocked_clean, hard_clean
        )
        eager = PathResult(cost=best_cost[tile], path=eager_path, facings=eager_facings)
        assert reached[tile].cost == eager.cost
        assert reached[tile].path == eager.path
        assert reached[tile].facings == eager.facings
        assert reached[tile] == eager
        assert reached[tile]._lazy is None
        assert copied[tile] == eager
        assert copied[tile].path is not reached[tile].path


def test_remembered_previews_are_the_eager_routes_and_belong_to_the_caller():
    grid = Grid(12, 12, heights=((4, 4, 5), (4, 5, 10)))
    blocked, difficult = {(3, 3), (6, 5)}, {(5, 5), (2, 6)}
    reached = dijkstra_reachable(grid, (4, 6), 6.0, blocked, difficult=difficult)
    best_cost = _best_costs(grid, (4, 6), blocked, difficult, max_cost=6.0, stop_at_goal=None)
    for source in (reached, deepcopy(reached)):
        for tile, result in source.items():
            expected, _ = _preferred_route(grid, (4, 6), tile, best_cost, blocked, difficult)
            if tile != (4, 6):
                result.preview_path().append((99, 99))
                assert result._lazy is not None
            assert result.preview_path() == expected


def test_path_result_preserves_immutability_and_repr():
    res = PathResult(2.0, [(0, 0), (1, 0)], ["E"])
    assert res == PathResult(cost=2.0, path=[(0, 0), (1, 0)], facings=["E"])
    assert "PathResult(cost=2.0" in repr(res)
    with pytest.raises(AttributeError):
        res.cost = 5.0
    with pytest.raises(AttributeError):
        del res.cost


def test_lazy_path_result_matches_dataclass_introspection_pickle_and_replay_fingerprint():
    from game_c5_revivify_inventory_delta import _replay_fingerprint

    reached = dijkstra_reachable(Grid(8, 8), (2, 2), 4.0)
    lazy = reached[(5, 3)]
    assert lazy._lazy is not None
    assert is_dataclass(lazy)
    assert [field.name for field in fields(lazy)] == ["cost", "path", "facings"]
    assert not hasattr(lazy, "__dict__")

    # Shallow copy keeps laziness.
    shallow = copy(lazy)
    assert shallow._lazy is not None and lazy._lazy is not None

    # Build eager equivalent without resolving `lazy` first (via shallow copy).
    eager = PathResult(cost=shallow.cost, path=list(shallow.path), facings=list(shallow.facings))
    assert lazy._lazy is not None

    # Replay fingerprint hashes identical dataclass fields for lazy vs eager PathResult.
    assert _replay_fingerprint({"r": lazy}) == _replay_fingerprint({"r": eager})
    assert lazy._lazy is None

    # Fresh lazy instance survives asdict, replace, and pickle round-trip.
    lazy2 = dijkstra_reachable(Grid(8, 8), (2, 2), 4.0)[(5, 3)]
    assert asdict(lazy2) == asdict(eager)
    lazy3 = dijkstra_reachable(Grid(8, 8), (2, 2), 4.0)[(5, 3)]
    assert replace(lazy3, cost=9.5) == PathResult(9.5, eager.path, eager.facings)
    lazy4 = dijkstra_reachable(Grid(8, 8), (2, 2), 4.0)[(5, 3)]
    assert pickle.loads(pickle.dumps(lazy4)) == eager


def test_recompute_reachable_stays_lazy_when_not_frightened_and_enforces_fear_when_frightened():
    game = GameSession(random.Random(11))
    hero = _hero("fighter-1", "Fighter", "fighter", (7, 7), "N")
    foe = Unit(
        id="foe-1",
        name="Foe",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=7, y=4, z=0),
        facing="S",
        hp=20,
        hp_max=20,
    )
    game.units = {hero.id: hero, foe.id: foe}
    game.apply(SelectAction(unit_id=hero.id))
    non_start = [r for cell, r in game._reachable.items() if cell != (7, 7)]
    assert non_start
    assert all(r._lazy is not None for r in non_start)

    # Frightened unit cannot move closer to its fear source.
    hero.conditions.append("frightened")
    hero.frightened_of = foe.id
    game._recompute_reachable(hero)
    assert (7, 6) not in game._reachable
    assert (7, 8) in game._reachable


def test_ai_walk_toward_resolves_only_winning_goal_lazily():
    grid = Grid(15, 15)
    hunter = Unit(
        id="h", name="Hunter", kind="goblin_spear", controller="ai",
        position=Vec3(x=2, y=2, z=0), movement_max=6.0, movement_remaining=6.0,
    )
    prey = Unit(
        id="p", name="Prey", kind="fighter", controller="player",
        position=Vec3(x=6, y=2, z=0),
    )
    walked = ai.chase_unit(grid, hunter, prey, blocked={(6, 2)}, no_stand={(6, 2)})
    assert walked is not None
    assert walked.path[0] == (2, 2)
    assert walked.path[-1] in {(5, 1), (5, 2), (5, 3)}
    assert walked.cost == 3.0


def _synthetic_district_session(seed: int = 19) -> DistrictSession:
    records = [
        finalize_character(
            CharacterDraft(name=f"Hero {i}", species_id="human", background_id="soldier", class_id="fighter"),
            character_id=f"hero-{i}",
        )
        for i in range(4)
    ]
    return DistrictSession(
        Candidate.model_validate(package()),
        records,
        catalog=catalog(),
        rng=random.Random(seed),
    )


def _run_elapsed_pair(monkeypatch, *, rounds: int, setup_fn=None):
    fast = _synthetic_district_session(seed=19)
    slow = _synthetic_district_session(seed=19)
    if setup_fn is not None:
        setup_fn(fast)
        setup_fn(slow)

    traces = {id(fast): [], id(slow): []}
    original_finish = elapsed_mod.NativeElapsedOwner.finish_interval

    def observe_finish(owner, endpoint):
        if id(owner.session) in traces:
            traces[id(owner.session)].append(
                (
                    frozenset(owner._reaction_started),
                    owner.party_simulation.web_turn_serial,
                    owner.party_simulation._revival_clock_origin,
                    owner.party_simulation.campaign_round_origin,
                )
            )
        return original_finish(owner, endpoint)

    monkeypatch.setattr(elapsed_mod.NativeElapsedOwner, "finish_interval", observe_finish)

    def step(work):
        services.elapse(work.state, rounds, work.rng, program=fast.program, work=work)

    def step_slow(work):
        services.elapse(work.state, rounds, work.rng, program=slow.program, work=work)

    fast._transaction(fast.state.revision, step)
    with monkeypatch.context() as ctx:
        ctx.setattr(elapsed_mod, "_QUIESCENT_FAST_FORWARD_ENABLED", False)
        slow._transaction(slow.state.revision, step_slow)

    return fast, slow, traces[id(fast)], traces[id(slow)]


def test_quiescent_fast_forward_matches_round_by_round_exactly(monkeypatch):
    fast, slow, fast_trace, slow_trace = _run_elapsed_pair(monkeypatch, rounds=120)
    assert fast.state.model_dump(mode="python", exclude={"instance_id"}) == slow.state.model_dump(
        mode="python", exclude={"instance_id"}
    )
    assert fast.rng_state() == slow.rng_state()
    assert fast.state.elapsed_rounds == 120
    assert fast_trace == slow_trace
    assert len(fast_trace[-1][0]) == 120 * 4


def test_quiescent_fast_forward_ticks_active_timer_then_fast_forwards_tail(monkeypatch):
    def add_buff(session: DistrictSession) -> None:
        unit = session._work.state.party.units["hero-0"]
        unit.conditions.append("bless")
        unit.timed_conditions["bless"] = 8

    fast, slow, fast_trace, slow_trace = _run_elapsed_pair(monkeypatch, rounds=80, setup_fn=add_buff)
    assert "bless" not in fast.state.party.units["hero-0"].conditions
    assert "bless" not in fast.state.party.units["hero-0"].timed_conditions
    assert fast.state.model_dump(mode="python", exclude={"instance_id"}) == slow.state.model_dump(
        mode="python", exclude={"instance_id"}
    )
    assert fast.rng_state() == slow.rng_state()
    assert fast_trace == slow_trace


def test_monkeypatched_status_tick_disables_fast_forward(monkeypatch):
    session = _synthetic_district_session(seed=23)
    calls = []
    original = StatusAbilityMixin._status_tick

    def observe(frame, side, *args, **kwargs):
        calls.append((side, kwargs.get("end", False)))
        return original(frame, side, *args, **kwargs)

    monkeypatch.setattr(StatusAbilityMixin, "_status_tick", observe)

    def step(work):
        services.elapse(work.state, 5, work.rng, program=session.program, work=work)

    session._transaction(session.state.revision, step)
    assert session.state.elapsed_rounds == 5
    # 5 rounds * (player start, ai start, player end, ai end) = 20 calls
    assert len(calls) == 20


def test_unit_is_quiescent_rejects_every_active_timed_mechanic():
    base = _hero("u", "Hero", "fighter", (0, 0), "N")
    assert elapsed_mod._unit_is_quiescent(base)

    dead = base.model_copy(update={"hp": 0, "dead": True})
    assert elapsed_mod._unit_is_quiescent(dead)

    active_variants = [
        {"hp": 0, "dead": False},
        {"recovery_rounds": 600},
        {"concentrating_ability": "bless", "concentration_rounds_left": 10},
        {"timed_conditions": {"shield_of_faith": 5}},
        {"status_sources": [{"spell": "fear", "source": "s", "side": "ai", "rounds": 10}]},
        {"spell_modifiers": {"aid_sources": {"sources": [{"bonus": 5}]}}},
        {"conditions": ["rage"]},
        {"conditions": ["reckless_attack"]},
        {"conditions": ["frightened"]},
        {"frightened_of": "enemy-1"},
        {"wild_shape_backup": {"kind": "druid"}},
        {"movement_mode": "flight", "flight_altitude_feet": 10},
    ]
    for patch in active_variants:
        probe = base.model_copy(deep=True, update=patch)
        assert not elapsed_mod._unit_is_quiescent(probe), f"Expected non-quiescent for {patch}"
