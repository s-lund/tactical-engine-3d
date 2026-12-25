"""Owned preparation checks; actual shared integration lives in ignored probes.

Burning/Breaking Objects p178 and Fireball p131, rules/SRD_CC_v5.2.pdf;
see NOTICE. The elapsed-round cadence is the user's explicit adaptation.
No generated imports, private expectations, fake Game class or HP owner.
"""
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from adventure.botanical_object_burning import (AuthoredObjectBurning,
    _source, bind_authored_object_burning, elapse_authored_object_burning,
    fireball_burning_candidates, ignite_fireball_objects,
    tick_authored_object_burning, validate_authored_object_burning)
from game import GameSession
from game_authored_object_attack import ObjectPlacement
from models import Vec3
from test_candidate_v8_runtime import enter, host


@pytest.mark.parametrize('field', ['ignited_round', 'last_tick_round'])
@pytest.mark.parametrize('value', [True, False, 50.0, '50', None, -1])
def test_marker_requires_actual_nonnegative_integer_rounds(field, value):
    values = dict(ignited_round=50, last_tick_round=50)
    values[field] = value
    with pytest.raises(ValidationError):
        AuthoredObjectBurning.model_validate(values)


@pytest.mark.parametrize('extra', ['hp', 'flammable', 'ready', 'caster_round', 'rounds'])
def test_marker_cannot_hold_hp_properties_capabilities_or_a_second_clock(extra):
    with pytest.raises(ValidationError):
        AuthoredObjectBurning.model_validate(dict(ignited_round=50, last_tick_round=50,
                                                  **{extra: 1}))


def test_marker_cursor_can_equal_ignition_and_cannot_precede_it():
    row = AuthoredObjectBurning(ignited_round=50, last_tick_round=50)
    assert row.model_dump() == dict(ignited_round=50, last_tick_round=50)
    with pytest.raises(ValidationError, match='cursor_precedes'):
        AuthoredObjectBurning(ignited_round=50, last_tick_round=49)


def test_frozen_marker_revalidates_a_mutated_instance_at_boundary():
    row = AuthoredObjectBurning(ignited_round=50, last_tick_round=51)
    with pytest.raises(ValidationError, match='frozen_instance'):
        row.last_tick_round = 52
    with pytest.raises(ValidationError, match='cursor_precedes'):
        AuthoredObjectBurning.model_validate(row.model_copy(update={'last_tick_round': 49}))
    with pytest.raises(ValidationError):
        AuthoredObjectBurning.model_validate(row.model_copy(update={'last_tick_round': True}))


def test_marker_json_roundtrip_keeps_cursor_without_serializing_other_authorities():
    row = AuthoredObjectBurning(ignited_round=50, last_tick_round=53)
    assert AuthoredObjectBurning.model_validate_json(row.model_dump_json()) == row
    assert set(row.model_dump()) == {'ignited_round', 'last_tick_round'}


@pytest.fixture
def actual():
    session = enter(host(cabinet=True))
    work = session._work
    game = GameSession()
    game.reset_arena(15, 15)
    game.rng = work.rng
    game.units = dict(work.state.party.units)
    work.game = game
    game.bind_authored_objects(session.program, work.state, {'object.cabinet':
        ObjectPlacement(position=Vec3(x=5, y=10, z=0), footprint_w=1, footprint_h=1)})
    return session, work, game


def snapshot(work, game):
    return (work.state.model_dump(mode='python'), work.rng.getstate(),
            {key: deepcopy(row.__dict__) for key, row in work.state.authored_objects.items()},
            {key: unit.model_dump(mode='python') for key, unit in game.units.items()})


def test_existing_nonburning_actual_owner_is_a_zero_time_zero_rng_noop(actual):
    session, work, game = actual
    before = snapshot(work, game)
    validate_authored_object_burning(session.program, work.state)
    tick_authored_object_burning(session.program, work)
    assert snapshot(work, game) == before


def test_undeclared_fixture_cannot_ignite_via_projection_flags(actual):
    session, work, game = actual
    target = game.units['object.cabinet']
    target.object_flammable = True
    before = snapshot(work, game)
    # Base has no declaration/durable burning integration. An integrated caller
    # still refuses this fixture's absent explicit placement/scene declarations.
    with pytest.raises(ValueError, match='object_burning_(source_geometry_not_installed|'
            'source_declarations_not_installed|durable_field_not_installed|'
            'invalid_source_geometry|source_body_owner_mismatch|actual_game_work_owner_required)'):
        ignite_fireball_objects(game, session.program, work, ('object.cabinet',))
    assert snapshot(work, game) == before


@pytest.mark.parametrize('ids', [['object.cabinet'], ('object.cabinet', 'object.cabinet'), (1,), ([],)])
def test_volume_identity_shape_refuses_before_any_owner_mutation(actual, ids):
    session, work, game = actual
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='actual_unique_volume_ids_required'):
        ignite_fireball_objects(game, session.program, work, ids)
    assert snapshot(work, game) == before


def test_copied_work_rng_cannot_be_bound_to_the_current_game(actual):
    session, work, game = actual
    copied = deepcopy(work)
    assert copied.state is not work.state and copied.rng is not work.rng
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='actual_game_rng_required'):
        ignite_fireball_objects(game, session.program, copied, ('object.cabinet',))
    assert snapshot(work, game) == before


def test_another_actual_state_cannot_replace_the_games_hp_owner(actual):
    session, work, game = actual
    wrong = replace(work, state=work.state.model_copy(deep=True))
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='actual_game_work_owner_required'):
        ignite_fireball_objects(game, session.program, wrong, ('object.cabinet',))
    assert snapshot(work, game) == before


@pytest.mark.parametrize('corrupt', ['missing', 'extra', 'hidden'])
def test_actual_hp_table_corruption_refuses_before_clock_or_rng(actual, corrupt):
    session, work, game = actual
    if corrupt == 'missing':
        del work.state.authored_objects['object.cabinet']
    elif corrupt == 'extra':
        work.state.authored_objects['invented'] = work.state.authored_objects['object.cabinet']
    else:
        work.state.authored_objects['object.cabinet'].__dict__['burning'] = {'last_tick_round': 0}
    before = snapshot(work, game)
    expected = r'burning\.ignited_round' if corrupt == 'hidden' else 'complete_source_table_required|corrupt_hp_record'
    with pytest.raises(ValueError, match=expected) as refused:
        tick_authored_object_burning(session.program, work)
    if corrupt == 'hidden':
        from pydantic import ValidationError
        assert isinstance(refused.value, ValidationError)
        assert any(row['loc'] == ('burning', 'ignited_round') and row['type'] == 'missing'
                   for row in refused.value.errors())
    assert snapshot(work, game) == before


def test_fake_program_or_work_cannot_mint_a_burning_owner(actual):
    session, work, game = actual
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='actual_program_state_required'):
        validate_authored_object_burning(SimpleNamespace(id=session.program.id), work.state)
    with pytest.raises(ValueError, match='actual_work_rng_required'):
        tick_authored_object_burning(session.program, SimpleNamespace(state=work.state, rng=work.rng))
    assert snapshot(work, game) == before


def test_native_web_id_is_not_an_authored_wood_object(actual):
    session, work, game = actual
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='actual_hp_owner_required'):
        ignite_fireball_objects(game, session.program, work, ('web.bmb.probe.1',))
    assert snapshot(work, game) == before


def test_actual_retained_hp0_object_cannot_receive_an_ignition_marker(actual):
    from srd.dice import Dice
    session, work, game = actual
    target = game.units['object.cabinet']
    game._hurt(target, target.hp, Dice(work.rng), damage_type='fire')
    assert work.state.authored_objects[target.id].hp == 0 and target.hp == 0
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='object_burning_destroyed_volume_target'):
        ignite_fireball_objects(game, session.program, work, (target.id,))
    assert snapshot(work, game) == before


def test_source_candidates_require_actual_declarations_instead_of_kind_aliases(actual):
    session, work, game = actual
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='object_burning_(source_geometry_not_installed|'
            'source_declarations_not_installed|durable_field_not_installed|'
            'invalid_source_geometry|source_body_owner_mismatch|actual_game_work_owner_required)'):
        fireball_burning_candidates(game, session.program, work)
    assert snapshot(work, game) == before


def test_actual_source_without_physical_declarations_cannot_supply_geometry(actual):
    session, work, game = actual
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='object_burning_(source_geometry_not_installed|'
            'source_declarations_not_installed|durable_field_not_installed|'
            'invalid_source_geometry|source_body_owner_mismatch)'):
        _source(session.program, work.state, 'object.cabinet')
    assert snapshot(work, game) == before


def test_new_work_binding_is_not_faked_when_the_shared_owner_field_is_absent(actual):
    session, work, game = actual
    before = snapshot(work, game)
    if 'burning_work' not in type(game._object_owner()).__dataclass_fields__:
        with pytest.raises(ValueError, match='actual_work_binding_not_installed'):
            bind_authored_object_burning(game, session.program, work)
        assert snapshot(work, game) == before
    else:
        bind_authored_object_burning(game, session.program, work)
        assert game._object_owner().burning_work is work


@pytest.mark.parametrize('duration', [True, 1.0, -1, '1'])
def test_clock_adapter_refuses_invalid_duration_without_time_fuel_rng(actual, duration):
    session, work, game = actual
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='actual_nonnegative_duration_required'):
        elapse_authored_object_burning(session.program, work, duration)
    assert snapshot(work, game) == before


def test_zero_elapsed_clock_adapter_does_not_tick_or_change_light(actual):
    session, work, game = actual
    before = snapshot(work, game)
    elapse_authored_object_burning(session.program, work, 0)
    assert snapshot(work, game) == before


@pytest.mark.parametrize('mode', [True, 'permitted', None])
def test_clock_reads_actual_closed_state_mode_and_cannot_accept_a_permission_flag(actual, mode):
    session, work, game = actual
    work.state.__dict__['mode'] = mode
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='actual_program_state_required'):
        elapse_authored_object_burning(session.program, work, 1)
    assert snapshot(work, game) == before
