"""Completed-defeat projection stays bound to the real quiet Native interval.

Reuses the actual OA/death-save diagnostic, not earned-player acceptance.
Death Saving Throws pp17-18, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from copy import deepcopy
from dataclasses import replace

import pytest

from game_authored_object_attack import AuthoredObjectAttackMixin
from game_authored_object_measured import (
    _facts, _owner, measured_object_view_scope, uses_measured_objects,
    validate_measured_object_records,
)
from game_botanical_quiet import current_quiet_geometry_owner
from models import SelectAction
from test_bm29_quiet_movement import (
    _pin, make_session, snapshot,
    test_actual_origin_oa_then_elapsed_terminal_defeat_commits_once_and_keeps_store_boundary
        as exercise_actual_terminal_boundary,
)


def test_completed_projection_validates_objects_but_never_authorizes_actions(tmp_path, monkeypatch):
    original = AuthoredObjectAttackMixin._project_authored_object_state
    checked = []

    def observe(game, proceed):
        if not uses_measured_objects(game) or _owner(game).state.mode != 'defeated':
            return original(game, proceed)
        owner = _owner(game)
        before, rng = _pin(owner.state), game.rng.getstate()
        view = original(game, proceed)
        assert _pin(owner.state) == before and game.rng.getstate() == rng
        if checked:
            return view
        # A true completed interval alone does not open unscoped object reads.
        with pytest.raises(ValueError, match='actual_completed_projection_required'):
            validate_measured_object_records(game)
        key = next(iter(owner.placements))
        unit = game.units[key]
        hp = unit.hp
        try:
            unit.hp = hp - 1
            with pytest.raises(ValueError, match='stale_projection'):
                original(game, proceed)
        finally:
            unit.hp = hp
        # A failed outgoing view must also retire its temporary read scope.
        with measured_object_view_scope(game):
            validate_measured_object_records(game)
            with pytest.raises(ValueError, match='actual_local_geometry_required'):
                validate_measured_object_records(game, allow_completed_projection=False)
            with pytest.raises(ValueError, match='actual_local_geometry_required'):
                game.apply(SelectAction(type='select', unit_id='fighter'))
            copied = replace(owner, state=deepcopy(owner.state))
            with pytest.raises(ValueError, match='actual_completed_projection_required|native_elapsed_actual_state_rng_required'):
                _facts(game, copied)
            try:
                unit.hp = hp - 1
                with pytest.raises(ValueError, match='stale_projection'):
                    validate_measured_object_records(game)
            finally:
                unit.hp = hp
            placement = owner.placements.pop(key)
            try:
                with pytest.raises(ValueError, match='complete_explicit_placements_required'):
                    validate_measured_object_records(game)
            finally:
                owner.placements[key] = placement
            definition = next(row for row in owner.program.authored_objects if row.id == key)
            retained = owner.state.authored_objects[key]
            try:
                owner.state.authored_objects[key] = retained.model_copy(update={'hp': 0})
                with pytest.raises(ValueError, match='destroyed_container_required'):
                    validate_measured_object_records(game)
            finally:
                owner.state.authored_objects[key] = retained
            validate_measured_object_records(game)
        assert _pin(owner.state) == before and game.rng.getstate() == rng
        checked.append(game)
        return view

    monkeypatch.setattr(AuthoredObjectAttackMixin, '_project_authored_object_state', observe)
    exercise_actual_terminal_boundary(tmp_path, monkeypatch, False)
    assert checked
    # Once the completed transaction retires, its old Game is detached.
    game = checked[0]
    owner = _owner(game)
    before, rng = _pin(owner.state), game.rng.getstate()
    with pytest.raises(ValueError, match='actual_completed_projection_required'):
        original(game, game._project_core_state)
    assert _pin(owner.state) == before and game.rng.getstate() == rng


def test_forged_defeat_mode_cannot_open_a_projection_or_publish():
    session = make_session()
    baseline = snapshot(session)

    def forged(work):
        game = current_quiet_geometry_owner(work, session.program).game
        work.state.mode = 'defeated'
        game.to_state()

    with pytest.raises(ValueError, match='actual_completed_quiet_defeat_required'):
        session._transaction(session.state.revision, forged)
    assert snapshot(session) == baseline
