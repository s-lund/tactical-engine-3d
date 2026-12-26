"""Split companion suite for ``test_bm29_quiet_movement.py`` (parallel verify balance; 0 dropped tests)."""
from copy import deepcopy
from dataclasses import replace

import pytest

from test_bm29_quiet_movement import (
    begin,
    carry_fixture,
    drain,
    install_carry_damage_probe,
    snapshot,
    target,
)


@pytest.mark.parametrize('fault', ['scope_copy', 'foreign_work', 'extra_interval', 'remaining_route'])
def test_elapsed_carry_scope_refuses_copies_foreign_work_and_unowed_interval(monkeypatch, fault):
    import game_botanical_quiet_movement as quiet
    install_carry_damage_probe(monkeypatch)
    session = carry_fixture(4)
    baseline = snapshot(session)
    original = quiet.defer_completed_quiet_cost_terminal
    attempts = []

    def corrupt(native, simulation, endpoint, rounds):
        scope = quiet._SETTLEMENT.get()
        assert scope is not None and quiet._CURRENT.get()._settlement is scope
        assert not quiet._CURRENT.get().movable()  # Actual all-down body, even while mode remains explore.
        if fault == 'extra_interval':
            if attempts:
                return original(native, simulation, endpoint, rounds)
            from adventure.district_services import elapse_party_and_fuel
            attempts.append(scope)
            # Execute an actual unowed interval on the unpublished original
            # graph. Its genuine new marker/clock must fail the live scope.
            return elapse_party_and_fuel(scope.state, 1, scope.rng)
        if fault == 'remaining_route':
            attempts.append(scope)
            current = quiet._CURRENT.get()
            assert (current.actor.position.x, current.actor.position.y) == (3, 1)
            # Actual HP blocks physical scheduling; reentrant elapsed is refused.
            return current.schedule()
        replacement = replace(scope, **({'work': deepcopy(scope.work)} if fault == 'foreign_work' else {}))
        token = quiet._SETTLEMENT.set(replacement)
        attempts.append(replacement)
        try:
            return original(native, simulation, endpoint, rounds)
        finally:
            quiet._SETTLEMENT.reset(token)

    monkeypatch.setattr(quiet, 'defer_completed_quiet_cost_terminal', corrupt)
    view = begin(session, target(3, 0))
    with pytest.raises(ValueError, match='actual_completed_cost_settlement_required|actual_unsettled_interval_required|actual_completed_quiet_defeat_required'):
        drain(session, view)
    assert snapshot(session) == baseline
    assert session._pending_quiet_movement is not None
    assert quiet._CURRENT.get() is None and quiet._SETTLEMENT.get() is None
    assert original(None, None, 100000, 1) is False  # Detached/equal data cannot authorize any phase.
    assert attempts
