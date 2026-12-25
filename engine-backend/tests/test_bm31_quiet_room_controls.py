"""Measured Room Map control read and actual action submission checks."""
from copy import deepcopy

from adventure.candidate_v6 import HeldWeapon
from campaign_api_models import IntentRequest
from models import Vec2
from test_bm29_measured_object_round import measured_session


def test_room_map_read_offers_only_actual_cabinet_attacks_without_committing(tmp_path):
    session, store = measured_session(tmp_path, ceiling_feet=20)
    before = deepcopy(session.saved_record())
    assert session.quiet_room_map_available()
    assert session.quiet_movement_view(include_idle=False) is None

    fighter_view = session.quiet_movement_view(hero='fighter')
    assert fighter_view.pending is None
    assert fighter_view.destinations
    [attack] = fighter_view.object_attacks
    assert attack.action == 'strike.cabinet'
    assert attack.target == 'object.cabinet'
    assert attack.operation.hero_id == 'fighter'
    assert attack.operation.attack == HeldWeapon(kind='held_weapon', attack_id=None)
    assert attack.label == session.state.party.units['fighter'].attack_name
    assert session.quiet_movement_view(hero='cleric').object_attacks == ()
    assert session.saved_record() == store.get(session.instance_id) == before
    assert session._work.game is None

    request = IntentRequest.model_validate({
        'revision': session.state.revision,
        'intent': {
            'type': 'object_round_begin', 'action': attack.action,
            'operation': attack.operation.model_dump(), 'confirmed': True,
        },
    })
    opened = session.begin_object_round(request.intent.action, request.intent.operation,
        session.object_round_frame(request.intent.action), expected_revision=request.revision,
        confirmed=request.intent.confirmed)
    assert opened.game.playback is not None
    assert not session.quiet_room_map_available()
    assert session.saved_record() == before


def test_replay_offered_ground_destination_keeps_actual_path_and_clock(tmp_path):
    from game_botanical_quiet_movement import QuietMoveBegin, QuietMoveContinue

    session, _ = measured_session(tmp_path, ceiling_feet=20)
    before = session.state
    view = session.quiet_movement_view(hero='fighter')
    destination = next(row for row in view.destinations if (row.target.x, row.target.y) == (6, 11))
    pending = session.begin_quiet_movement(
        QuietMoveBegin(type='quiet_move_begin', hero='fighter', target=destination.target),
        expected_revision=before.revision, include_idle=False)
    assert pending.game.playback.path[-1] == Vec2(x=6, y=11)
    request = QuietMoveContinue(type='quiet_move_continue',
        transaction_id=pending.pending.transaction_id, movement_revision=pending.pending.movement_revision,
        action={'type': 'settle_move'}, playback_id=pending.game.playback.id,
        playback_epoch=pending.game.playback_epoch)
    assert session.continue_quiet_movement(request, expected_revision=before.revision, include_idle=False) is None
    state = session.state
    assert state.revision == before.revision + 1
    assert state.elapsed_rounds == before.elapsed_rounds + destination.duration_rounds
    hero = next(row for row in state.scene_positions['room'].heroes if row.hero_id == 'fighter')
    assert (hero.x, hero.y, hero.absolute_feet) == (6, 11, 0)


def test_unmeasured_rest_area_explains_disabled_quiet_fly_on_revisits(tmp_path):
    from adventure.campaign_store import CampaignStore
    from adventure.district_presentation import Presentation
    from campaign_player import project
    from test_bm29_native_scene_elapsed import source_session

    session = source_session(store=CampaignStore(tmp_path), area_spell='fly', rest_hub=True)
    presentation = Presentation(package_id=session.ir.id,
        assets=[dict(request='map', url='/assets/test/quiet-scene.png')],
        maps=[dict(id='site', site='site', title_text_id='label', background='map',
            nodes=[dict(location='hub', x=20, y=20), dict(location='room', x=70, y=70)],
            edges=[dict(route='door')])])

    for _ in range(2):
        measured = project(session, presentation=presentation)
        fly = next(row for row in measured.services if row.id == 'quiet-cast:fly:sorcerer')
        assert fly.enabled and fly.reason is None

        session.travel('door', expected_revision=session.state.revision)
        assert session.state.location == 'hub'
        before = session.saved_record()
        unmeasured = project(session, presentation=presentation)
        fly = next(row for row in unmeasured.services if row.id == 'quiet-cast:fly:sorcerer')
        assert any(row.id == 'rest:short' and row.enabled for row in unmeasured.services)
        assert not fly.enabled
        assert fly.reason == 'Casting this spell outside combat requires a tactical map with elevations.'
        assert session.quiet_cast_reason('sorcerer') == 'measured_quiet_current_source_frame_required'
        assert session.saved_record() == before
        session.travel('door', expected_revision=session.state.revision)
