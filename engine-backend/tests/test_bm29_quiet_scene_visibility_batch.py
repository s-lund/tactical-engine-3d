"""Unexecuted actual current visibility batch checks, not player acceptance.

Vision and Light/Fog Cloud, rules/SRD_CC_v5.2.pdf; NOTICE. Synthetic
Source fixtures, actual paid spell consumers and unchanged independent sight.
"""
from copy import copy, deepcopy

import pytest

from game_botanical_quiet import current_quiet_geometry_owner
from game_botanical_support_actions import actual_scene_visibility, _actual_frame, _visible
from test_bm29_quiet_movement import make_session
from test_bm29_foreign_fog_readers import fog_session, cast_fog
from test_bm29_native_scene_elapsed import actual_cast


def observe_scene(session, monkeypatch=None):
    observed = []
    def read(work):
        owner = current_quiet_geometry_owner(work, session.program)
        game = owner.game
        assert owner.work is work and owner.program is session.program
        assert game is work.game and game.rng is work.rng
        game._refresh_area_projection()
        before, rng = deepcopy((work.state, game.units)), work.rng.getstate()
        units, roster = game.units, tuple(game.units.items())
        party, records = work.state.party.units, work.state.party.records
        if monkeypatch is None:
            cells, seen = actual_scene_visibility(game)
        else:
            import game_botanical_foreign_fog as reader
            original = reader.fog_ray_tests
            calls = []
            def count(actual):
                assert actual is game
                calls.append(actual)
                return original(actual)
            with monkeypatch.context() as scoped:
                scoped.setattr(reader, 'fog_ray_tests', count)
                cells, seen = actual_scene_visibility(game)
                assert actual_scene_visibility(game) == (cells, seen)
            assert calls == [game, game]  # one real query per fresh observation
        _, bodies = _actual_frame(game)
        heroes = [unit for unit in game.units.values() if unit.controller == 'player'
                  and unit.hp > 0 and not unit.dead
                  and not set(unit.conditions) & {'blinded', 'unconscious'}]
        independent = {unit.id for unit in game.units.values() if unit.controller == 'player'}
        for hero in heroes:
            independent.update(unit.id for unit in game.units.values()
                if unit.id in bodies and _visible(game, hero, unit, bodies))
        assert seen == independent
        assert cells <= {(x, y) for x, y, _ in game.grid.heights}
        with pytest.raises(ValueError, match='scene_runtime_actual_current_owner_required'):
            actual_scene_visibility(copy(game))
        assert (work.state, game.units) == before and work.rng.getstate() == rng
        assert owner.work is work and owner.game is game and work.game is game
        assert work.state.party.units is party and work.state.party.records is records
        assert game.units is units and all(units[key] is unit for key, unit in roster)
        observed.append((cells, seen))
    session._transaction(session.state.revision, read)
    assert len(observed) == 1
    return observed[0]


@pytest.mark.parametrize('gallery,lighting', [(False, 'bright'), (True, 'bright'), (True, 'dark')])
def test_current_scene_unit_batch_matches_independent_actual_policy_without_mutation(gallery, lighting):
    session = make_session(gallery=gallery, lighting=lighting)
    observe_scene(session)


def test_paid_fog_and_real_replacement_use_fresh_actual_queries_per_scene_batch(monkeypatch):
    session = fog_session(gallery=True)
    cast_fog(session)
    observe_scene(session, monkeypatch)
    # Genuine replacement changes the current source between observations;
    # neither query closures nor visibility results may survive that change.
    actual_cast(session, 'fly', target='fighter')
    assert not session.state.party.units['sorcerer'].area_effects
    observe_scene(session, monkeypatch)


@pytest.mark.parametrize('mutation', ['condition', 'rng'])
def test_current_scene_batch_refuses_actual_mid_observation_change_without_commit(monkeypatch, mutation):
    session = fog_session(gallery=True)
    cast_fog(session)
    before, rng, baseline = session.state, session.rng_state(), session._work
    changed = []
    def read(work):
        import game_botanical_foreign_fog as reader
        game = current_quiet_geometry_owner(work, session.program).game
        game._refresh_area_projection()
        original = reader.fog_ray_tests
        def observe_and_corrupt(actual):
            assert actual is game
            queries = original(actual)
            assert not changed
            changed.append(mutation)
            # Adversarial mutation of actual speculative objects, not a fake
            # query, body, sight answer or permission. The request must abort.
            if mutation == 'condition':
                assert 'hidden' not in game.units['fighter'].conditions
                game.units['fighter'].conditions.append('hidden')
            else:
                work.rng.random()
            return queries
        with monkeypatch.context() as scoped:
            scoped.setattr(reader, 'fog_ray_tests', observe_and_corrupt)
            actual_scene_visibility(game)
    with pytest.raises(ValueError, match='^support_actions_current_floor_observation_changed$'):
        session._transaction(session.state.revision, read)
    assert changed == [mutation]
    assert session._work is baseline
    assert session.state == before and session.rng_state() == rng
