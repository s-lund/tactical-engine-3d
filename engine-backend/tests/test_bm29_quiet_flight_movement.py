"""Source definitions for actual quiet flight, with genuine paid Fly access.

Fly p133, Movement pp13–14, OA p15, Concentration p179 and Falling p182,
rules/SRD_CC_v5.2.pdf. See NOTICE. Initial L5 campaign builds are diagnostic.
"""
import pytest
from pydantic import ValidationError

from adventure.campaign import CampaignSession
from game_botanical_quiet_movement import QuietFlightCancel, QuietFlightTarget, QuietMoveBegin
from models import CastAction
from test_bm29_native_scene_elapsed import elapse
from test_bm29_quiet_fly_consumer import campaign, begin as cast_begin, step as cast_step, finish as cast_finish
from test_bm29_quiet_movement import ack, begin as walk, drain, receipt, target
from test_candidate import catalog


def paid_fly(tmp_path):
    session, store = campaign(tmp_path)
    cast_begin(session)
    cast_step(session, CastAction(unit_id='sorcerer', ability_id='fly', slot_level=3,
                                  target_ids=['fighter'], confirm=True))
    cast_finish(session)
    caster = session.state.party.units['sorcerer']
    assert caster.spell_slots_3 == 1 and caster.concentrating_ability == 'fly'
    assert caster.concentration_rounds_left == 99
    return session, store


def point(x, y, height):
    return QuietFlightTarget(x=x, y=y, height_feet=height)


def fly(session, x, y, height):
    return session.begin_quiet_movement(QuietMoveBegin(type='quiet_move_begin',
        hero='fighter', target=point(x, y, height)), expected_revision=session.state.revision)


def pose(session):
    row = receipt(session)
    return row.x, row.y, row.absolute_feet, row.mode


def test_paid_quiet_flight_preview_and_full_height_origin_cancel_are_free(tmp_path):
    session, _ = paid_fly(tmp_path)
    before, rng, work = session.state, session.rng_state(), session._work
    view = session.quiet_movement_view(hero='fighter')
    destination = next(row for row in view.destinations if row.target == point(6, 12, 10))
    assert destination.movement_mode == 'flight'
    assert destination.cost_squares == 2 and destination.duration_rounds == 1
    assert any(row.x == 6 and row.y == 12 and row.height_feet == 10
               for row in view.game.flight_moves)
    view = fly(session, 6, 12, 10)
    assert view.game.playback.height_cancel_required
    assert view.game.playback.altitudes_feet == [0, 5]
    with pytest.raises(ValueError, match='quiet_flight_choose_retained_physical_stop'):
        ack(session, view, QuietFlightCancel(type='flight_cancel', stop=point(6, 12, 10)))
    view = ack(session, view, QuietFlightCancel(type='flight_cancel', stop=point(6, 12, 0)))
    assert view.pending is None and session._work is work
    assert session.state == before and session.rng_state() == rng


def test_paid_quiet_flight_ascends_resumes_travels_lands_and_retains_cabinet_top(tmp_path):
    session, store = paid_fly(tmp_path)
    baseline = session.state
    fighter = baseline.party.units['fighter']
    economy = (fighter.action_available, fighter.bonus_available,
               fighter.reaction_available, fighter.movement_remaining)
    drain(session, fly(session, 6, 12, 10))
    assert pose(session) == (6, 12, 10, 'flight')
    airborne, rng = session.state, session.rng_state()
    session = CampaignSession.resume(store, session.instance_id, session.ir, catalog=catalog())
    assert session.state == airborne and session.rng_state() == rng
    assert pose(session) == (6, 12, 10, 'flight')
    drain(session, fly(session, 5, 10, 10))
    assert pose(session) == (5, 10, 10, 'flight')
    drain(session, fly(session, 5, 10, 5))
    assert pose(session) == (5, 10, 5, 'ground')
    assert receipt(session).object_support.object_id == 'object.cabinet'
    fighter, caster = (session.state.party.units[key] for key in ('fighter', 'sorcerer'))
    assert (fighter.action_available, fighter.bonus_available,
            fighter.reaction_available, fighter.movement_remaining) == economy
    assert session.state.elapsed_rounds == baseline.elapsed_rounds + 3
    assert caster.spell_slots_3 == 1 and caster.concentration_rounds_left == 96

    on_top, rng, work = session.state, session.rng_state(), session._work
    with pytest.raises(ValueError, match='measured_object_top_departure_requires_actual_local_descent'):
        session.travel('door', expected_revision=session.state.revision)
    assert session.state == on_top and session.rng_state() == rng and session._work is work
    session = CampaignSession.resume(store, session.instance_id, session.ir, catalog=catalog())
    assert session.state == on_top and session.rng_state() == rng
    assert pose(session) == (5, 10, 5, 'ground')
    assert receipt(session).object_support.object_id == 'object.cabinet'

    drain(session, walk(session, target(4, 10)))
    assert pose(session) == (4, 10, 0, 'ground') and receipt(session).object_support is None
    session.travel('door', expected_revision=session.state.revision)
    assert session.state.location == 'hub'
    session.travel('door', expected_revision=session.state.revision)
    assert session.state.location == 'room' and pose(session) == (4, 10, 0, 'ground')
    assert receipt(session).object_support is None


def test_paid_quiet_flight_long_route_matches_preview_and_real_clock(tmp_path):
    session, _ = paid_fly(tmp_path)
    # Start this separate intent already airborne. A mixed initial approach
    # cannot substitute walking speed for this actual long flight route.
    drain(session, fly(session, 6, 12, 15))
    drain(session, fly(session, 6, 13, 15))
    baseline = session.state
    view = session.quiet_movement_view(hero='fighter')
    row = next(row for row in view.destinations if row.target == point(1, 0, 15))
    assert row.cost_squares == 13 and row.duration_rounds == 2
    drain(session, fly(session, 1, 0, 15))
    assert pose(session) == (1, 0, 15, 'flight')
    assert session.state.elapsed_rounds == baseline.elapsed_rounds + 2
    assert session.state.party.units['sorcerer'].concentration_rounds_left == (
        baseline.party.units['sorcerer'].concentration_rounds_left - 2)


@pytest.mark.parametrize('destination', [(6, 12, 20), (5, 10, 0)])
def test_paid_quiet_flight_refuses_ceiling_and_solid_interior_before_work_changes(tmp_path, destination):
    session, _ = paid_fly(tmp_path)
    before, rng, work = session.state, session.rng_state(), session._work
    with pytest.raises(ValueError, match='quiet_flight_choose_actual_reachable_destination'):
        fly(session, *destination)
    assert session.state == before and session.rng_state() == rng and session._work is work
    with pytest.raises(ValidationError):
        point(6, 12, True)


def test_paid_quiet_flight_origin_oa_then_cancel_charges_one_round_at_same_position(tmp_path):
    session, _ = paid_fly(tmp_path)
    drain(session, walk(session, target(6, 10)))
    drain(session, fly(session, 6, 10, 5))
    assert pose(session) == (6, 10, 5, 'flight')
    before = session.state
    view = fly(session, 6, 10, 15)
    assert view.game.playback.kind == 'combat'
    assert view.game.playback.attacker_id == 'enemy'
    assert view.game.playback.defender_id == 'fighter'
    view = ack(session, view)
    if view.pending is not None:
        assert view.game.playback.altitudes_feet[0] == 5
        ack(session, view, QuietFlightCancel(type='flight_cancel', stop=point(6, 10, 5)))
    assert pose(session)[:2] == (6, 10)
    assert session.state.elapsed_rounds == before.elapsed_rounds + 1


def test_paid_quiet_flight_expiry_uses_actual_elapsed_fall_and_no_tail_commit(tmp_path):
    session, _ = paid_fly(tmp_path)
    remaining = session.state.party.units['sorcerer'].concentration_rounds_left
    elapse(session, remaining - 1)
    before = session.state
    assert before.party.units['sorcerer'].concentration_rounds_left == 1
    drain(session, fly(session, 6, 12, 15))
    assert session.state.elapsed_rounds == before.elapsed_rounds + 1
    assert pose(session) == (6, 12, 0, 'ground')
    assert session.state.party.units['sorcerer'].concentrating_ability != 'fly'
    fighter = session.state.party.units['fighter']
    assert fighter.hp < before.party.units['fighter'].hp
