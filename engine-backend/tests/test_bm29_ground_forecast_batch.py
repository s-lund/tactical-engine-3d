"""Exact real-source parity for the private synchronous ground forecast batch.

Fear p130, Opportunity Attacks p15, Web p174, rules/SRD_CC_v5.2.pdf; NOTICE.
Initial L5/seed fixtures are diagnostics; casts, movement and Source ownership
are actual. No earned-player, visual or whole-release acceptance is claimed.
"""
from copy import deepcopy

import pytest

import game_botanical_ground_forecast as batch
import game_botanical_support_actions as original
import game_c5_fear as fear
from game_botanical_quiet import current_quiet_geometry_owner
from test_bm29_native_scene_elapsed import actual_cast, native, source_session
from test_bm29_quiet_movement import begin, drain, target


@pytest.fixture(scope='module')
def paid_fear():
    session = source_session(seed=2, area_spell='fear')
    drain(session, begin(session, target(6, 9)))
    actual_cast(session, 'fear')
    assert session.state.party.units['sorcerer'].spell_slots_3 == 1
    assert all(any(row.get('spell') == 'fear' for row in unit.status_sources)
               for unit in (session.state.party.units['fighter'], native(session)))
    return session


def probe(session, check):
    def owned(work):
        game = current_quiet_geometry_owner(work, session.program).game
        before = deepcopy((work.state, game.units, getattr(game, '_measured_movement', None)))
        state, units, roster = work.state, game.units, tuple(game.units.items())
        rng, rng_state = work.rng, work.rng.getstate()
        registry = getattr(game, '_botanical_object_supports', None)
        check(work, game)
        assert (work.state, game.units, getattr(game, '_measured_movement', None)) == before
        assert work.state is state and game.units is units
        assert all(game.units.get(key) is unit for key, unit in roster)
        assert work.rng is rng and game.rng is rng and rng.getstate() == rng_state
        assert getattr(game, '_botanical_object_supports', None) is registry
        assert original._OBSERVATION.get() is None and batch._ACTIVE.get() is None
    session._transaction(session.state.revision, owned)


def test_actual_paid_routes_and_all_34_risk_edges_match_original_readers(paid_fear, monkeypatch):
    def check(work, game):
        caster = game.units['sorcerer']
        expected_risks, actual_risks = {}, {}
        original_risk, batch_risk = fear._known_risks, batch._GroundForecast.risks

        def observed_original(game, actor, a, b):
            result = original_risk(game, actor, a, b)
            expected_risks[actor.id, tuple(a), tuple(b)] = result
            return result

        def observed_batch(reader, a, b):
            result = batch_risk(reader, a, b)
            actual_risks[reader.actor.id, tuple(a), tuple(b)] = result
            return result

        monkeypatch.setattr(fear, '_known_risks', observed_original)
        with original._actual_frame_observation(game, 'diagnostic_changed'):
            expected = {key: fear._safest_fear_route(game, game.units[key], caster, 2)
                        for key in ('fighter', 'enemy')}
        monkeypatch.setattr(batch._GroundForecast, 'risks', observed_batch)
        actual = {key: fear.safest_fear_route(game, game.units[key], caster, 2)
                  for key in ('fighter', 'enemy')}
        assert actual == expected
        # Under Euclidean grid movement (DIAGONAL_COST = sqrt(2)), a 2-square budget
        # traverses 17 distinct ground-risk edges across fighter + enemy (vs 34 Chebyshev).
        assert actual_risks == expected_risks and len(actual_risks) == 17
    probe(paid_fear, check)


def test_batch_acquires_actual_volume_fog_and_web_once(paid_fear, monkeypatch):
    import adventure.botanical_volume_navigation as volume
    import game_botanical_foreign_fog as fog
    from game import GameSession
    counts = dict(volume=0, fog=0, web=0)

    def count(key, function):
        def observed(*args, **kwargs):
            counts[key] += 1
            return function(*args, **kwargs)
        return observed

    monkeypatch.setattr(volume, 'volume_ground_frame', count('volume', volume.volume_ground_frame))
    monkeypatch.setattr(fog, 'fog_ray_tests', count('fog', fog.fog_ray_tests))
    monkeypatch.setattr(GameSession, '_web_areas', count('web', GameSession._web_areas))

    def check(work, game):
        counts.update(volume=0, fog=0, web=0)
        def search(reader):
            return (reader.risks((6, 9), (5, 9)), reader.risks((6, 9), (6, 10)))
        result = batch.run_ground_forecast_search(game, game.units['fighter'], search)
        assert len(result) == 2 and result[0] == frozenset({'oa:enemy'})
        assert counts == dict(volume=1, fog=1, web=1)
    probe(paid_fear, check)


def test_escaped_reader_methods_retire_after_whole_search(paid_fear):
    def check(work, game):
        actor, caster = game.units['fighter'], game.units['sorcerer']
        escaped = batch.run_ground_forecast_search(game, actor,
            lambda reader: (reader.body, reader.distance, reader.risks))
        calls = ((escaped[0], ((6, 9),)), (escaped[1], ((6, 9), caster)),
                 (escaped[2], ((6, 9), (5, 9))))
        for function, args in calls:
            with pytest.raises(ValueError, match='retired_query'):
                function(*args)
        def next_search(reader):
            with pytest.raises(ValueError, match='retired_query'):
                escaped[0]((6, 9))
            return reader.distance((6, 9), caster)
        assert batch.run_ground_forecast_search(game, actor, next_search) > 0
    probe(paid_fear, check)


@pytest.mark.parametrize('copied', ['actor', 'source'])
def test_batch_cannot_admit_equal_copied_actual_participants(paid_fear, copied):
    def check(work, game):
        actor, source = game.units['fighter'], game.units['sorcerer']
        if copied == 'actor':
            actor = actor.model_copy(deep=True)
        else:
            source = source.model_copy(deep=True)
        with pytest.raises(ValueError):
            batch.run_ground_forecast_search(game, actor,
                lambda reader: reader.distance((6, 9), source))
    probe(paid_fear, check)


def test_callback_bearing_storage_keeps_original_checked_risk_reader(paid_fear, monkeypatch):
    def check(work, game):
        actor = game.units['fighter']
        key = 'diagnostic_callback'
        assert key not in actor.offhand_profile
        actor.offhand_profile[key] = lambda: None
        source_risk, calls = batch.actual_ground_forecast_risks, []
        def observed(*args, **kwargs):
            calls.append(args[1])
            return source_risk(*args, **kwargs)
        monkeypatch.setattr(batch, 'actual_ground_forecast_risks', observed)
        try:
            expected = source_risk(game, actor, (6, 9), (5, 9))
            def search(reader):
                assert original._OBSERVATION.get().storage_guards is None and reader.fallback
                return reader.risks((6, 9), (5, 9))
            actual = batch.run_ground_forecast_search(game, actor, search)
            assert actual == expected and calls == [actor]
        finally:
            actor.offhand_profile.pop(key)
    probe(paid_fear, check)


@pytest.mark.parametrize('change', ['body', 'source', 'roster', 'rng', 'ledger', 'web-clock'])
def test_complete_boundary_refuses_mutated_source_body_alias_rng_and_game_inputs(paid_fear, change):
    def check(work, game):
        actor = game.units['fighter']
        if change == 'rng':
            saved = work.rng.getstate()
            mutate = lambda: work.rng.random()
            restore = lambda: work.rng.setstate(saved)
        elif change == 'source':
            point = game.botanical_context.geometry.surfaces[0]
            saved = point.height_feet
            mutate = lambda: object.__setattr__(point, 'height_feet', saved + 5)
            restore = lambda: object.__setattr__(point, 'height_feet', saved)
        elif change == 'ledger':
            missing = object()
            saved = getattr(game, '_measured_movement', missing)
            value = dict(saved) if saved is not missing else {}
            mutate = lambda: object.__setattr__(game, '_measured_movement', value)
            restore = (lambda: object.__delattr__(game, '_measured_movement')) if saved is missing else (
                lambda: object.__setattr__(game, '_measured_movement', saved))
        else:
            subject, field, value = {
                'body': (actor, 'position', actor.position.model_copy(update={'x': 4})),
                'roster': (game, 'units', dict(game.units)),
                'web-clock': (game, 'web_turn_serial', game.web_turn_serial + 1),
            }[change]
            saved = getattr(subject, field)
            mutate = lambda: object.__setattr__(subject, field, value)
            restore = lambda: object.__setattr__(subject, field, saved)
        def altered(reader):
            reader.body((6, 9))
            mutate()
            return None
        try:
            with pytest.raises(ValueError):
                batch.run_ground_forecast_search(game, actor, altered)
        finally:
            restore()
    probe(paid_fear, check)


@pytest.mark.parametrize('blind', ['neither', 'actor', 'observer'])
def test_actual_opportunity_edge_keeps_bilateral_sight(paid_fear, blind):
    def check(work, game):
        actor, observer = game.units['fighter'], game.units['enemy']
        subject = actor if blind == 'actor' else observer
        saved = subject.conditions
        if blind != 'neither':
            object.__setattr__(subject, 'conditions', [*saved, 'blinded'])
        try:
            with original._actual_frame_observation(game, 'diagnostic_changed'):
                expected = original.actual_ground_forecast_risks(game, actor, (6, 9), (5, 9))
            actual = batch.run_ground_forecast_search(game, actor,
                lambda reader: reader.risks((6, 9), (5, 9)))
            assert actual == expected
            assert actual == (frozenset({'oa:enemy'}) if blind == 'neither' else frozenset())
        finally:
            object.__setattr__(subject, 'conditions', saved)
    probe(paid_fear, check)


def test_no_query_and_invalid_edge_preserve_lazy_source_reads(paid_fear, monkeypatch):
    import game_botanical_foreign_fog as fog
    from game import GameSession
    def unexpected(*args, **kwargs):
        raise AssertionError('Unused Fog/Web input must remain unread')
    def check(work, game):
        actor = game.units['fighter']
        with monkeypatch.context() as observing:
            observing.setattr(fog, 'fog_ray_tests', unexpected)
            observing.setattr(GameSession, '_web_areas', unexpected)
            assert batch.run_ground_forecast_search(game, actor, lambda reader: None) is None
            assert fear.safest_fear_route(game, actor, game.units['sorcerer'], 0) is None
            with pytest.raises(ValueError, match='actual_native_risk_edge_required'):
                batch.run_ground_forecast_search(game, actor,
                    lambda reader: reader.risks((6, 9), (1, 1)))
    probe(paid_fear, check)


def test_real_cabinet_top_keeps_original_egress_reader(monkeypatch):
    from test_bm28_support_flight import paid_top, snapshot
    _, work, game, _, actor = paid_top()
    before, rng = snapshot(work, game)
    calls = []
    baseline = batch.actual_ground_forecast_risks
    def observed(*args, **kwargs):
        calls.append(args[1])
        return baseline(*args, **kwargs)
    monkeypatch.setattr(batch, 'actual_ground_forecast_risks', observed)
    expected = baseline(game, actor, (5, 10), (6, 10))
    actual = batch.run_ground_forecast_search(game, actor,
        lambda reader: reader.risks((5, 10), (6, 10)))
    assert actual == expected and calls == [actor]
    assert (work.state, game.units, game._measured_movement) == before
    assert work.rng.getstate() == rng


@pytest.fixture(scope='module')
def paid_web():
    session = source_session(area_spell='web')
    before = session.state.party.units['sorcerer'].spell_slots_2
    actual_cast(session, 'web', aim=(2, 6))
    caster = session.state.party.units['sorcerer']
    assert caster.spell_slots_2 == before - 1 and caster.concentrating_ability == 'web'
    return session


def web_entry(game, actor):
    from adventure.botanical_volume_navigation import volume_ground_frame, _neighbors, _legal
    frame = volume_ground_frame(game, actor)
    area = next(area for _, area in game._web_areas())
    tiles = frozenset((p.x, p.y) for p in area.tiles)
    start, end = next((cell, edge.end)
        for x, y, _ in frame.context.surfaces for cell in ((x, y),)
        if _legal(frame, cell, standing=False) and cell not in tiles
        for edge in _neighbors(frame, cell) if edge.end in tiles)
    return area, tiles, start, end


@pytest.mark.parametrize('variant', ['visible', 'unseen', 'triggered', 'immune'])
def test_real_paid_web_entry_keeps_visibility_immunity_and_trigger_clock(paid_web, variant):
    def check(work, game):
        actor = game.units['fighter']
        area, _, start, end = web_entry(game, actor)
        if variant == 'triggered':
            assert actor.id not in area.triggered
            area.triggered[actor.id] = game.web_turn_serial
            restore = lambda: area.triggered.pop(actor.id)
        elif variant in ('unseen', 'immune'):
            field = 'conditions' if variant == 'unseen' else 'condition_immunities'
            saved = getattr(actor, field)
            object.__setattr__(actor, field, [*saved, 'blinded' if variant == 'unseen' else 'restrained'])
            restore = lambda: object.__setattr__(actor, field, saved)
        else:
            restore = lambda: None
        try:
            expected = original.actual_ground_forecast_risks(game, actor, start, end)
            actual = batch.run_ground_forecast_search(game, actor,
                lambda reader: reader.risks(start, end))
            assert actual == expected
            assert actual == (frozenset({f'web:{area.id}'}) if variant == 'visible' else frozenset())
        finally:
            restore()
    probe(paid_web, check)


def test_real_web_scalar_height_forecast_excludes_elevated_noncontact(paid_web):
    def check(work, game):
        actor = game.units['fighter']
        area, tiles, _, end = web_entry(game, actor)
        cells = {end}
        from adventure.botanical_effect_volumes import floor_layer_height
        height = floor_layer_height(game, tiles)
        assert height == 0
        # Actual paid Source + actual actor, explicit mathematical heights;
        # this admits no synthetic body, flying state or movement permission.
        for feet, contact in ((0, True), (4, True), (5, False), (10, False)):
            assert game._web_contact(actor, area, cells, height_feet=feet) is contact
            assert batch._web_contact(cells, feet, tiles, height) is contact
    probe(paid_web, check)


def test_real_paid_fog_keeps_original_risk_visibility():
    from test_bm29_foreign_fog_readers import fog_session, cast_fog
    session = fog_session()
    drain(session, begin(session, target(6, 9)))
    cast_fog(session)
    def check(work, game):
        actor = game.units['fighter']
        expected = original.actual_ground_forecast_risks(game, actor, (6, 9), (5, 9))
        actual = batch.run_ground_forecast_search(game, actor,
            lambda reader: reader.risks((6, 9), (5, 9)))
        assert actual == expected == frozenset()
    probe(session, check)


def test_retained_foreign_fog_cannot_mint_current_batch_owner(monkeypatch):
    from test_bm29_foreign_fog_readers import fog_session, cast_fog, depart, departed_read
    session = fog_session()
    identity = cast_fog(session)
    depart(session)
    def read(owner, game):
        assert owner.party['sorcerer'].area_effects[0].id == identity
        assert 'sorcerer' not in game.units
        actor = game.units['enemy']
        with pytest.raises(ValueError) as prior:
            with original._actual_frame_observation(game, 'diagnostic_changed'):
                original.actual_ground_forecast_body(game, actor, (actor.position.x, actor.position.y))
        with pytest.raises(ValueError) as actual:
            batch.run_ground_forecast_search(game, actor, lambda reader: None)
        assert str(actual.value) == str(prior.value)
        return True
    assert departed_read(session, monkeypatch, read) == [True]


@pytest.mark.parametrize('path', [
    [(6, 9), (6, 8), (6, 7)],
    [(6, 9), (6, 10), (6, 11)],
    [(6, 9), (6, 8), (6, 9), (6, 10)],
    [], [(6, 9)], [(6, 9), (6, 9)],
])
def test_actual_prefix_matches_original_first_closer_edge_and_empty_paths(paid_fear, path):
    def check(work, game):
        actor = game.units['fighter']
        sources = fear.frightened_sources(game, actor)
        assert sources
        with original._actual_frame_observation(game, 'diagnostic_changed'):
            expected = fear._fear_approach_prefix(game, actor, path, sources)
        assert fear.fear_approach_prefix(game, actor, path) == expected
    probe(paid_fear, check)


@pytest.mark.parametrize('path', [None, 'xx', [(6, 9), None], [(6, 9), (-1, 8)],
                                  [(6, 9), (6.0, 8)]])
def test_actual_prefix_preserves_original_invalid_path_errors(paid_fear, path):
    def check(work, game):
        actor = game.units['fighter']
        sources = fear.frightened_sources(game, actor)
        with pytest.raises((ValueError, TypeError)) as expected:
            with original._actual_frame_observation(game, 'diagnostic_changed'):
                fear._fear_approach_prefix(game, actor, path, sources)
        with pytest.raises(type(expected.value)) as actual:
            fear.fear_approach_prefix(game, actor, path)
        assert str(actual.value) == str(expected.value)
    probe(paid_fear, check)


@pytest.mark.parametrize('change', ['body', 'rng'])
def test_actual_prefix_keeps_complete_observation_at_return(paid_fear, monkeypatch, change):
    def check(work, game):
        actor = game.units['fighter']
        saved = actor.position if change == 'body' else work.rng.getstate()
        distance, called = batch._GroundForecast.distance, []
        def altered(reader, cell, source):
            result = distance(reader, cell, source)
            if not called:
                called.append(True)
                if change == 'body':
                    object.__setattr__(actor, 'position', actor.position.model_copy(update={'x': 4}))
                else:
                    work.rng.random()
            return result
        with monkeypatch.context() as observing:
            observing.setattr(batch._GroundForecast, 'distance', altered)
            try:
                with pytest.raises(ValueError, match='fear_actual_prefix_observation_changed'):
                    fear.fear_approach_prefix(game, actor, [(6, 9), (6, 8), (6, 7)])
                assert called
            finally:
                if change == 'body':
                    object.__setattr__(actor, 'position', saved)
                else:
                    work.rng.setstate(saved)
    probe(paid_fear, check)
