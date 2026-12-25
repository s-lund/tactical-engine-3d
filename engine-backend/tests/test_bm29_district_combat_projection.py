"""Unexecuted public read regression; diagnostic Source/build, not earned play.

Fireball/Fog Cloud/Transmuted Spell, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from campaign_player import project
from models import CastAction, Vec2
from session_runtime import Runtime, _current
from test_bm28_real_combat_fireball import _request
from projection_fixture import ready_session, read_snapshot, assert_readonly


def test_real_source_combat_public_projection_is_readonly_bound_and_stable_at_offer(tmp_path, monkeypatch):
    session, presentation = ready_session(tmp_path, foreign_fog=True)
    assert session.state.location == 'hub'
    actual_area = session._work.game.units['sorcerer'].area_effects[0]
    assert actual_area.ability_id == 'fog_cloud'
    assert actual_area.measured_source_origin.location == 'room'
    runtime = Runtime(session=session._work.game, campaign_session=session,
                      revision=session.state.revision, incarnation=session.instance_id)
    token = _current.set(runtime)
    try:
        def verify_reads():
            import game_botanical_foreign_fog as reader
            from game_botanical_scene_elapsed import _game_owner
            from game_botanical_scene_runtime import _owner
            original, observations = reader.fog_ray_tests, []
            def observe(actual):
                native, scene = _game_owner(actual), _owner(actual)
                assert native is not None and native.session is session
                assert native.work is scene.work and scene.work.game is actual
                assert native.program is session.program and scene.program is session.program
                assert native.work is not session._work  # canonical read speculation
                queries = original(actual)
                observations.append(len(queries))
                return queries
            baseline = read_snapshot(session)
            with monkeypatch.context() as scoped:
                scoped.setattr(reader, 'fog_ray_tests', observe)
                direct = session.combat_state()
                public = project(session, presentation=presentation)
                again = project(session, presentation=presentation)
            assert observations and set(observations) == {0}  # old-room Fog cannot leak
            assert actual_area.id not in {area.id for area in direct.areas}
            assert actual_area.id not in {area.id for area in public.combat.areas}
            assert actual_area.id not in {area.id for area in again.combat.areas}
            assert public.model_dump(mode='json') == again.model_dump(mode='json')
            # Only the metadata assigned explicitly by production project()
            # differs from the raw public combat projection.
            metadata = {'mode', 'scenario_id', 'saved_party_id', 'saved_party_name',
                        'state_revision', 'session_instance', 'playback_epoch'}
            left, right = direct.model_dump(mode='json'), public.combat.model_dump(mode='json')
            assert {k: v for k, v in left.items() if k not in metadata} == {
                k: v for k, v in right.items() if k not in metadata}
            assert public.revision == session.state.revision
            assert public.combat.state_revision == runtime.revision
            assert_readonly(session, baseline)
            return direct
        verify_reads()
        _request(session, CastAction(unit_id='sorcerer', ability_id='metamagic_transmuted'))
        _request(session, CastAction(unit_id='sorcerer', ability_id='fireball',
                                    target=Vec2(x=11, y=5), confirm=True))
        runtime.revision = session.state.revision
        decision = verify_reads().pending_decision
        assert decision is not None and decision.label == 'Transmuted Spell'
        assert 'cold' in {option.id for option in decision.options}
    finally:
        _current.reset(token)
