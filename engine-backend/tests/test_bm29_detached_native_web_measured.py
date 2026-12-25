"""Real detached measured Web binding; diagnostic Source, not earned play.

Giant Spider/Web, rules/SRD_CC_v5.2.pdf; see NOTICE. No absent hero is
projected into a retired room. Existing live-absent-contact refusal remains.
"""
from copy import copy
import pytest

from game_botanical_scene_elapsed import require_native_timer
from test_bm29_foreign_fog_readers import fog_session, depart
from test_bm29_native_scene_elapsed import elapse


@pytest.mark.parametrize('fault', [None, 'clone', 'foreign_party'])
def test_real_gallery_native_timer_uses_own_geometry_without_absent_party(monkeypatch, fault):
    session = fog_session(gallery=True)
    depart(session)
    assert session.state.location == 'hub'
    before, rng, work = session.state, session.rng_state(), session._work
    import game_monster_web_measured as measured
    original, seen = measured.measured_native_geometry, []
    def observe(game):
        frame = require_native_timer(game)
        if frame is None or frame.location != 'room':
            return original(game)
        assert frame.state.location == 'hub' and frame.program is session.program
        assert game is frame.game and not any(u.controller == 'player' for u in game.units.values())
        assert all(game.units.get(u.id) is u for u in (*frame.receipt.units, *frame.receipt.dead_bodies))
        seen.append(frame)
        if fault == 'clone':
            return original(copy(game))
        if fault == 'foreign_party':
            hero = next(iter(frame.state.party.units.values()))
            game.units[hero.id] = hero
            return original(game)
        return original(game)
    monkeypatch.setattr(measured, 'measured_native_geometry', observe)
    if fault is None:
        elapse(session)
        assert seen and session.state.elapsed_rounds == before.elapsed_rounds + 1
        assert session.state.location == 'hub'
        assert session.state.party == before.party and session.rng_state() == rng
        assert session.state.native_scene_receipts['room'].elapsed_rounds == session.state.elapsed_rounds
    else:
        code = ('native_web_measured_actual_local_geometry_required' if fault == 'clone'
                else 'native_elapsed_(?:detached_source_identity|actual_detached_timer_authority)_required')
        with pytest.raises(ValueError, match='^' + code + '$'):
            elapse(session)
        assert seen and session._work is work
        assert session.state == before and session.rng_state() == rng
