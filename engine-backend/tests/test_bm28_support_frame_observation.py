"""Guard synchronous body reuse with the actual paid Fly/support consumers.

Fly p133, Movement pp13–14 and Flying/Falling p182,
rules/SRD_CC_v5.2.pdf; see NOTICE. The shared L5 fixture is diagnostic.
"""
from dataclasses import replace

import pytest

import game_botanical_support_actions as consumer
from models import SelectAction, Vec3
from test_bm28_support_flight import paid_top, snapshot


@pytest.fixture(scope='module')
def paid_support_frame():
    return paid_top()


@pytest.fixture
def actual(paid_support_frame):
    _, work, game, _, actor = paid_support_frame
    before, rng = snapshot(work, game)
    state, units, movement = work.state, game.units, game._measured_movement
    roster = tuple(units.items())
    registry = game._botanical_object_supports
    registration = registry[actor.id]
    yield paid_support_frame
    assert consumer._OBSERVATION.get() is None
    assert (work.state, game.units, game._measured_movement) == before
    assert work.rng.getstate() == rng and game.rng is work.rng
    assert work.state is state and game.units is units and game._measured_movement is movement
    assert all(game.units.get(key) is unit for key, unit in roster)
    assert game._botanical_object_supports is registry
    assert registry[actor.id] is registration and registration.unit is actor


def test_nested_observations_rebuild_boundaries_and_retire_reuse(actual, monkeypatch):
    import adventure.botanical_runtime_bodies as bodies
    _, _, game, _, _ = actual
    original = bodies.runtime_body_facts
    calls = []

    def counted(*args, **kwargs):
        calls.append(args[0])
        return original(*args, **kwargs)

    monkeypatch.setattr(bodies, 'runtime_body_facts', counted)
    with consumer._actual_frame_observation(game, 'diagnostic_changed') as expected:
        for _ in range(3):
            assert consumer._actual_frame(game) == expected
        assert calls == [game]
        with consumer._actual_frame_observation(game, 'diagnostic_changed') as nested:
            assert nested == expected and calls == [game, game]
            assert consumer._actual_frame(game) == expected
        assert calls == [game, game, game]
    assert calls == [game, game, game, game]
    assert consumer._OBSERVATION.get() is None
    consumer._actual_frame(game)
    assert calls == [game, game, game, game, game]


def test_observation_refuses_actions_before_mutation_and_unwinds_on_exception(actual):
    _, work, game, _, actor = actual
    before, rng = snapshot(work, game)
    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        with pytest.raises(ValueError, match='observation_is_read_only'):
            game.apply(SelectAction(unit_id=actor.id))
        assert (work.state, game.units, game._measured_movement) == before
        assert work.rng.getstate() == rng
    with pytest.raises(RuntimeError, match='diagnostic'):
        with consumer._actual_frame_observation(game, 'diagnostic_changed'):
            raise RuntimeError('diagnostic')
    assert consumer._OBSERVATION.get() is None


def test_inner_read_refuses_actual_rng_draw(actual):
    _, work, game, _, _ = actual
    rng = work.rng.getstate()
    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        work.rng.random()
        try:
            with pytest.raises(ValueError, match='diagnostic_changed'):
                consumer._actual_frame(game)
        finally:
            work.rng.setstate(rng)


def test_synchronized_metamagic_grant_reads_preserve_actual_storage(actual):
    from srd.abilities import granted_ability_ids_for
    _, work, game, caster, _ = actual
    grants = caster.granted_abilities
    assert caster.metamagic_choices
    assert [key for key in grants if key.startswith('metamagic_')] == [
        'metamagic_' + key for key in caster.metamagic_choices]
    before, rng = snapshot(work, game)
    with consumer._actual_frame_observation(game, 'diagnostic_changed') as expected:
        first = granted_ability_ids_for(caster)
        assert granted_ability_ids_for(caster) == first
        assert caster.granted_abilities is grants
        assert consumer._actual_frame(game) == expected
    assert (work.state, game.units, game._measured_movement) == before
    assert work.rng.getstate() == rng


def test_equal_copied_metamagic_grants_still_refuse_observation(actual):
    _, _, game, caster, _ = actual
    grants = caster.granted_abilities
    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        object.__setattr__(caster, 'granted_abilities', list(grants))
        try:
            assert caster.granted_abilities == grants and caster.granted_abilities is not grants
            with pytest.raises(ValueError, match='diagnostic_changed'):
                consumer._actual_frame(game)
        finally:
            object.__setattr__(caster, 'granted_abilities', grants)


@pytest.mark.parametrize('target_name,field,replacement', [
    ('game', 'units', dict),
    ('party', 'records', dict),
    ('work', 'state', lambda value: value.model_copy(deep=True)),
    ('actor', 'position', lambda value: Vec3(x=4, y=10, z=value.z)),
    ('state', 'elapsed_rounds', lambda value: value + 1),
    ('geometry', 'surfaces', list),
    ('game', '_botanical_object_supports', dict),
    ('registration', 'unit', lambda value: value.model_copy(deep=True)),
    ('object_owner', 'placements', dict),
], ids=['roster', 'records', 'state', 'body-position', 'clock', 'source-surfaces',
        'support-registry', 'registered-body', 'placement-table'])
def test_inner_read_refuses_changed_actual_alias_or_body(actual, target_name, field, replacement):
    _, work, game, _, actor = actual
    targets = dict(game=game, party=work.state.party, work=work, actor=actor,
        state=work.state, geometry=game.botanical_context.geometry,
        registration=game._botanical_object_supports[actor.id],
        object_owner=game._authored_object_owner)
    target = targets[target_name]
    original = getattr(target, field)
    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        object.__setattr__(target, field, replacement(original))
        try:
            with pytest.raises(ValueError):
                consumer._actual_frame(game)
        finally:
            object.__setattr__(target, field, original)


@pytest.mark.parametrize('entry', ['actor', 'registration'])
def test_equal_copied_body_or_registration_cannot_replace_actual_entry(actual, entry):
    _, _, game, _, actor = actual
    mapping = game.units if entry == 'actor' else game._botanical_object_supports
    original = mapping[actor.id]
    copied = actor.model_copy(deep=True) if entry == 'actor' else replace(original)
    assert copied == original and copied is not original
    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        mapping[actor.id] = copied
        try:
            with pytest.raises(ValueError, match='diagnostic_changed'):
                consumer._actual_frame(game)
        finally:
            mapping[actor.id] = original


def test_actual_source_surface_value_change_is_refused_before_reuse(actual):
    _, _, game, _, _ = actual
    surface = next(row for row in game.botanical_context.geometry.surfaces
                   if (row.x, row.y) == (5, 10))
    height = surface.height_feet
    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        surface.height_feet += 5
        try:
            with pytest.raises(ValueError):
                consumer._actual_frame(game)
        finally:
            surface.height_feet = height


def test_compiled_reads_keep_full_source_and_replay_proofs_at_boundaries(actual, monkeypatch):
    import game_botanical_scene_runtime as scene
    import game_c5_revivify_inventory_delta as replay
    _, _, game, _, _ = actual
    sources, fingerprints = [], []
    original_source, original_fingerprint = scene.source_fingerprints, replay._replay_fingerprint

    def checked_source(*args, **kwargs):
        sources.append(True)
        return original_source(*args, **kwargs)

    def checked_fingerprint(*args, **kwargs):
        fingerprints.append(True)
        return original_fingerprint(*args, **kwargs)

    monkeypatch.setattr(scene, 'source_fingerprints', checked_source)
    monkeypatch.setattr(replay, '_replay_fingerprint', checked_fingerprint)
    with consumer._actual_frame_observation(game, 'diagnostic_changed') as expected:
        assert consumer._OBSERVATION.get().storage_guards is not None
        entry_counts = len(sources), len(fingerprints)
        assert all(entry_counts)
        for _ in range(3):
            assert consumer._actual_frame(game) == expected
            assert consumer._actual_owner(game) is game._botanical_scene_owner
        assert (len(sources), len(fingerprints)) == entry_counts
    assert len(sources) > entry_counts[0] and len(fingerprints) > entry_counts[1]


@pytest.mark.parametrize('change', ['excluded-cover', 'nested-item', 'extra-storage',
    'private-storage', 'fields-set', 'raw-model-key', 'raw-source-key',
    'equal-scalar-type', 'raw-model-alias'])
def test_compiled_read_refuses_nested_excluded_and_raw_storage_changes(actual, change):
    _, work, game, _, actor = actual
    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        assert consumer._OBSERVATION.get().storage_guards is not None
        if change == 'excluded-cover':
            assert 'terrain_cover' not in actor.model_dump()
            key = 'diagnostic'
            assert key not in actor.terrain_cover
            actor.terrain_cover[key] = 'half'
            restore = lambda: actor.terrain_cover.pop(key)
        elif change == 'fields-set':
            actor.__pydantic_fields_set__.add('diagnostic')
            restore = lambda: actor.__pydantic_fields_set__.remove('diagnostic')
        elif change in ('raw-model-key', 'raw-source-key'):
            model = actor if change == 'raw-model-key' else game._botanical_scene_owner.program.packages[0].ir
            assert 'diagnostic' not in model.__dict__
            model.__dict__['diagnostic'] = True
            restore = lambda: model.__dict__.pop('diagnostic')
        else:
            item = work.state.party.records[actor.id].carried[0]
            target, field, value = {
                'nested-item': (item, 'qty', item.qty + 1),
                'extra-storage': (actor, '__pydantic_extra__', {'diagnostic': True}),
                'private-storage': (actor, '__pydantic_private__', {'diagnostic': []}),
                'equal-scalar-type': (actor, 'reaction_available', int(actor.reaction_available)),
                'raw-model-alias': (actor, '__dict__', dict(actor.__dict__)),
            }[change]
            original = getattr(target, field)
            object.__setattr__(target, field, value)
            restore = lambda: object.__setattr__(target, field, original)
        try:
            with pytest.raises(ValueError, match='diagnostic_changed'):
                consumer._actual_frame(game)
        finally:
            restore()


def test_callback_bearing_storage_keeps_complete_proof_fallback(actual, monkeypatch):
    import game_c5_revivify_inventory_delta as replay
    _, _, game, _, actor = actual
    key, callback = 'diagnostic_callback', lambda: None
    assert key not in actor.offhand_profile
    actor.offhand_profile[key] = callback
    original = replay._replay_fingerprint
    calls = []

    def checked(*args, **kwargs):
        calls.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(replay, '_replay_fingerprint', checked)
    try:
        with consumer._actual_frame_observation(game, 'diagnostic_changed'):
            assert consumer._OBSERVATION.get().storage_guards is None
            before = len(calls)
            consumer._actual_frame(game)
            assert len(calls) > before
            actor.offhand_profile[key] = lambda: None
            try:
                with pytest.raises(ValueError, match='diagnostic_changed'):
                    consumer._actual_frame(game)
            finally:
                actor.offhand_profile[key] = callback
    finally:
        actor.offhand_profile.pop(key)


@pytest.mark.parametrize('subject', ['owner', 'work', 'game'])
def test_compiled_owner_read_refuses_changed_concrete_type(actual, subject):
    _, work, game, _, _ = actual
    target = dict(owner=game._botanical_scene_owner, work=work, game=game)[subject]
    original = type(target)

    class DiagnosticType(original):
        pass

    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        object.__setattr__(target, '__class__', DiagnosticType)
        try:
            with pytest.raises(ValueError, match='diagnostic_changed'):
                consumer._actual_owner(game)
        finally:
            object.__setattr__(target, '__class__', original)


def test_compiled_scalar_read_preserves_complete_fingerprint_signed_zero_check(actual):
    from game_c5_revivify_inventory_delta import _replay_fingerprint
    _, work, game, _, actor = actual
    key = 'diagnostic_zero'
    assert key not in actor.offhand_profile
    actor.offhand_profile[key] = 0.0
    try:
        with consumer._actual_frame_observation(game, 'diagnostic_changed'):
            before = _replay_fingerprint((work.state, tuple(game.units.values())))
            actor.offhand_profile[key] = -0.0
            try:
                assert actor.offhand_profile[key] == 0.0
                assert _replay_fingerprint((work.state, tuple(game.units.values()))) != before
                with pytest.raises(ValueError, match='diagnostic_changed'):
                    consumer._actual_frame(game)
            finally:
                actor.offhand_profile[key] = 0.0
    finally:
        actor.offhand_profile.pop(key)


def test_opportunity_forecast_skips_sight_when_edge_cannot_leave_reach(actual, monkeypatch):
    _, _, game, _, actor = actual
    enemy = game.units['enemy']

    def unnecessary_sight(*args):
        raise AssertionError('An out-of-reach edge does not require a sight query')

    monkeypatch.setattr(consumer, '_visible', unnecessary_sight)
    with consumer._actual_frame_observation(game, 'diagnostic_changed'):
        _, bodies = consumer._actual_frame(game)
        before = bodies[actor.id]
        after = replace(before, x=before.x + 1)
        assert consumer._distance(bodies[enemy.id], before) > enemy.range_feet
        assert consumer._ground_opportunity_observers(
            game, actor, before, after, bodies, tuple(game.units.values())) == []


@pytest.mark.parametrize('blinded', [False, True])
def test_reach_crossing_still_uses_actual_sight_policy(actual, monkeypatch, blinded):
    _, _, game, _, actor = actual
    enemy = game.units['enemy']
    original_position = enemy.position
    assert 'blinded' not in enemy.conditions
    enemy.position = Vec3(x=3, y=9, z=0)
    if blinded:
        enemy.conditions.append('blinded')
    calls = []
    original_visible = consumer._visible

    def actual_sight(*args):
        calls.append(args[1])
        return original_visible(*args)

    monkeypatch.setattr(consumer, '_visible', actual_sight)
    try:
        with consumer._actual_frame_observation(game, 'diagnostic_changed'):
            _, bodies = consumer._actual_frame(game)
            before = bodies[actor.id]
            after = replace(before, x=before.x + 1)
            assert (consumer._distance(bodies[enemy.id], before) <= enemy.range_feet
                    < consumer._distance(bodies[enemy.id], after))
            observers = consumer._ground_opportunity_observers(
                game, actor, before, after, bodies, tuple(game.units.values()))
            assert observers == ([] if blinded else [enemy])
            assert calls == [enemy]
    finally:
        enemy.position = original_position
        if blinded:
            enemy.conditions.remove('blinded')
