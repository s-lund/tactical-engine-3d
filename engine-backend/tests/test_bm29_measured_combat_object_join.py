"""Real measured combat construction; synthetic Source, no earned-play claim."""
from copy import deepcopy
import pytest
from test_bm29_native_scene_elapsed import source_session, start_combat, combat_step


@pytest.mark.parametrize('location', ['room', 'hub'])
def test_actual_measured_combat_binds_complete_source_objects_and_original_work(location):
    from game_authored_object_measured import validate_measured_object_records, _projection_type
    session=source_session(two_rooms=location=='hub', combat_routes=True)
    if location=='hub':
        session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
    before=deepcopy(session.state.authored_objects)
    rng=session._work.rng.getstate()
    start_combat(session, 'encounter.probe' if location=='room' else 'encounter.hub')
    game,work=session._work.game,session._work
    owner=game._object_owner()
    assert owner.program is session.program and owner.state is work.state
    assert owner.burning_work is work and game.rng is work.rng
    assert session.state.authored_objects==before and work.rng.getstate()==rng
    expected={'object.cabinet'} if location=='room' else set()
    assert set(owner.placements)==expected
    assert {u.id for u in game.units.values() if type(u) is _projection_type()}==expected
    if expected:
        cabinet=game.units['object.cabinet']
        assert (cabinet.position.x,cabinet.position.y)==(5,10)
        assert cabinet.hp==work.state.authored_objects[cabinet.id].hp
        assert cabinet.measured_placement.body_feet==5 and cabinet.measured_placement.solid
    validate_measured_object_records(game)


def test_actual_no_fly_combat_keeps_original_empty_flight_projection_without_spend():
    from adventure.botanical_flight import checked_fly_source
    session=source_session(combat_routes=True)
    start_combat(session)
    combat_step(session)  # Actual formation confirmation and Initiative.
    game=session._work.game
    before,rng=deepcopy(session._work.state),game.rng.getstate()
    for unit in game.units.values():
        if unit.controller=='player':
            assert checked_fly_source(game,unit) is None
            assert game._flight_routes(unit)=={}
    assert session._work.state==before and game.rng.getstate()==rng


def test_actual_ignition_primitive_survives_quiet_reentry_and_combat_projection_without_new_tick():
    """Diagnostic actual ignition adapter, not a paid Fireball/energy-volume proof.

    The real source-owned Work/HP row, existing ignition hook and typed marker
    supply this regression. No raw marker, fake flammability or spell is added.
    """
    from adventure.botanical_object_burning import (bind_authored_object_burning,
        ignite_fireball_objects, validate_authored_object_burning)
    from game_botanical_quiet import current_quiet_geometry_owner
    from game_authored_object_measured import validate_measured_object_records
    session=source_session(combat_routes=True)
    before,rng=deepcopy(session.state),session._work.rng.getstate()

    def ignite(work):
        game=current_quiet_geometry_owner(work,session.program).game
        bind_authored_object_burning(game,session.program,work)
        ignite_fireball_objects(game,session.program,work,('object.cabinet',))
        validate_authored_object_burning(session.program,work.state)
        validate_measured_object_records(game)
        assert game.units['object.cabinet'].object_burning is True

    session._transaction(session.state.revision,ignite)
    marker=deepcopy(session.state.authored_objects['object.cabinet'].burning)
    assert marker is not None and marker.ignited_round==marker.last_tick_round==before.elapsed_rounds
    assert session.state.elapsed_rounds==before.elapsed_rounds and session._work.rng.getstate()==rng
    assert session.state.party==before.party

    def reenter(work):
        game=current_quiet_geometry_owner(work,session.program).game
        assert game.units['object.cabinet'].object_burning is True
        validate_measured_object_records(game)

    session._transaction(session.state.revision,reenter)
    start_combat(session)
    game=session._work.game
    assert game.units['object.cabinet'].object_burning is True
    assert game._object_owner().burning_work is session._work
    validate_measured_object_records(game)
    assert session.state.authored_objects['object.cabinet'].burning==marker
    assert session.state.authored_objects['object.cabinet'].hp==before.authored_objects['object.cabinet'].hp
    assert session.state.elapsed_rounds==before.elapsed_rounds and game.rng.getstate()==rng
