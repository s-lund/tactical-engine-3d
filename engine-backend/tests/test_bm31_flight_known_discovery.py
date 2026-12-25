"""Flight discovery with diagnostic Initiative and genuine paid Fly routes.

Vision/Light and Fly, rules/SRD_CC_v5.2.pdf; see NOTICE. Diagnostic initial
Initiative isolates discovery; this module makes no earned-player claim.
"""
from copy import deepcopy

import pytest

from adventure.botanical_flight import FlightWaypoint
from game_c5_flight import C5FlightMixin
from test_bm29a_flight_consumers import ready, cast, settle


@pytest.fixture(scope='module')
def paid_route():
    game, caster, actor = ready()
    cast(game, caster, actor.id)
    settle(game)
    game._start_individual_turn(actor)
    game.selected_unit_id = actor.id
    # Diagnostic Initiative only; the paid source and legal route are actual.
    game.initiative_order = list(game.units)
    route = game._flight_routes(actor)[FlightWaypoint(11, 11, 10, 'flight')]
    assert len(route.edges) == 2
    return game, actor.id, route


def copied(paid_route):
    source, key, route = paid_route
    game = deepcopy(source)
    return game, game.units[key], route


def test_actual_initial_sight_all_known_preserves_route_units_resources_and_rng(paid_route, monkeypatch):
    game, actor, route = copied(paid_route)
    original = game._visibility
    calls = []
    def visibility():
        calls.append(actor.flight_altitude_feet)
        return original()
    monkeypatch.setattr(game, '_visibility', visibility)
    _, known = original()
    assert {unit.id for unit in game.units.values() if unit.controller == 'ai' and not unit.dead} <= known
    before, rng = deepcopy(game.units), game.rng.getstate()
    ledger = deepcopy(game._measured_movement)
    assert C5FlightMixin._flight_discovery_route(game, actor, route) is route
    assert calls == [0]
    assert game.units == before and game._measured_movement == ledger
    assert game.rng.getstate() == rng


@pytest.mark.parametrize('enemy_state', ['alive', 'zero_hp_not_dead', 'dead'])
@pytest.mark.parametrize('discovered', [False, True])
def test_unseen_living_identity_keeps_waypoint_detection_and_restoration(paid_route, monkeypatch,
                                                                       enemy_state, discovered):
    game, actor, route = copied(paid_route)
    enemy = next(unit for unit in game.units.values() if unit.controller == 'ai')
    enemy.dead = enemy_state == 'dead'
    if enemy_state == 'zero_hp_not_dead':
        enemy.hp = 0
    known = set(game.units) - {enemy.id}
    calls, logs = [], len(game.combat_log)
    def visibility():
        calls.append((actor.position.model_copy(), actor.movement_mode, actor.flight_altitude_feet))
        seen = known | {enemy.id} if discovered and len(calls) == 2 else known
        return set(), seen
    monkeypatch.setattr(game, '_visibility', visibility)
    before, rng = deepcopy(game.units), game.rng.getstate()
    result = C5FlightMixin._flight_discovery_route(game, actor, route)
    if enemy_state == 'dead':
        assert result is route and len(calls) == 1 and len(game.combat_log) == logs
    elif discovered:
        assert result == game._flight_slice(route, 0, 1)
        assert len(calls) == 2 and len(game.combat_log) == logs + 1
        assert calls[-1][2] == 5
    else:
        assert result is route and len(calls) == len(route.path)
        assert [row[2] for row in calls] == [0, 5, 10]
        assert len(game.combat_log) == logs
    assert game.units == before and game.rng.getstate() == rng


@pytest.mark.parametrize('failed_call', [1, 2])
def test_initial_and_unseen_waypoint_errors_propagate_without_actor_mutation(paid_route, monkeypatch,
                                                                           failed_call):
    game, actor, route = copied(paid_route)
    enemy = next(unit for unit in game.units.values() if unit.controller == 'ai')
    known, calls = set(game.units) - {enemy.id}, []
    def visibility():
        calls.append(1)
        if len(calls) == failed_call:
            raise ValueError('diagnostic_visibility_failure')
        return set(), known
    monkeypatch.setattr(game, '_visibility', visibility)
    before, rng = deepcopy(game.units), game.rng.getstate()
    with pytest.raises(ValueError, match='diagnostic_visibility_failure'):
        C5FlightMixin._flight_discovery_route(game, actor, route)
    assert game.units == before and game.rng.getstate() == rng
