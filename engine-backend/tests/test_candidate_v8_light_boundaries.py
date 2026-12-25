"""Actual light eligibility across study and source-bound cache collection.

Owned diagnostic inputs, actual Acid Arrow expiry/damage and real transactions;
not botanical admission. Spell Descriptions, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import random

import pytest
from adventure import district_services as services
from adventure.district import DistrictSession, IntentError
from test_bm29_document_study import host, take, study, payload, heroes
from test_bm29b_operations import records
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate


@pytest.mark.parametrize('expiry', [1, 10])
def test_actual_other_light_bearer_downed_during_study_cannot_teach(expiry):
    session = take(host())
    def retained_damage_and_light(work):
        reader, bearer = work.state.party.records['hero'], work.state.party.records['other']
        reader.light_state.pop('lit', None)
        bearer.light_state = dict(lit='torch', fuel=dict(torch=10))
        unit = work.state.party.units['other']
        unit.hp = bearer.hp = 1
        simulation = services._simulation(work.state, work.rng)
        simulation._set_timed(unit, 'acid_arrow', expiry, source='hero')
    session._transaction(session.state.revision, retained_damage_and_light)
    assert services.has_light(session.state, 10)
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='insufficient_carried_light'):
        study(session)
    assert session.state == before and session.rng_state() == rng
    assert 'observation' not in session.state.facts


@pytest.mark.parametrize('expiry', [None, 1, 10])
def test_actual_original_room_learning_requires_full_declared_light(expiry):
    raw = payload()
    row = action('room.study', [dict(op='learn', fact='observation')], where='room',
        requires=dict(op='all', conditions=[dict(op='source_state', source='bundle_source', state='available'),
            dict(op='facts', facts=['observation'], minimum=0, maximum=0),
            dict(op='visual_witness', value=True), dict(op='carried_light', active=True, minimum_rounds=10)]))
    row['duration_rounds'] = 10
    raw['actions'].append(row)
    session = DistrictSession(validate(raw), heroes(), catalog=catalog(), rng=random.Random(5))
    session.execute('accept', expected_revision=0)
    session.travel('door', expected_revision=session.state.revision)
    def retained_light(work):
        bearer = work.state.party.records['other']
        bearer.light_state = dict(lit='torch', fuel=dict(torch=10))
        if expiry is not None:
            bearer.hp = work.state.party.units['other'].hp = 1
            services._simulation(work.state, work.rng)._set_timed(work.state.party.units['other'],
                'acid_arrow', expiry, source='hero')
    session._transaction(session.state.revision, retained_light)
    before, rng = session.state, session.rng_state()
    if expiry is None:
        session.execute('room.study', expected_revision=before.revision)
        assert 'observation' in session.state.facts
        assert session.state.elapsed_rounds == before.elapsed_rounds + 10
        assert 'lit' not in session.state.party.records['other'].light_state
        assert session.state.sources['bundle_source'].status == 'available'
    else:
        with pytest.raises(IntentError, match='insufficient_carried_light'):
            session.execute('room.study', expected_revision=before.revision)
        assert session.state == before and session.rng_state() == rng
        assert 'observation' not in session.state.facts and 'room.study' not in session.state.used_actions


@pytest.mark.parametrize('requires_light', [True, False])
def test_actual_bound_cache_light_guard_is_atomic_and_respects_declaration(requires_light):
    raw = cache_package()
    raw['containers'][0]['requires_light'] = requires_light
    raw['caches'][0]['gear_pool'] = ['dagger']
    raw['actions'].append(action('battle.finish', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
        where='room', trigger='combat_resolved', encounter='encounter.probe'))
    ir = validate(raw)
    session = DistrictSession(ir, records(off='torch'), catalog=catalog(), rng=random.Random(5))
    session.execute('accept', expected_revision=0)
    session.travel('door', expected_revision=session.state.revision)
    session.execute('take.key', hero='hero', expected_revision=session.state.revision)
    # Existing owned lit torch is a diagnostic input; real lock and inspection
    # consumers still spend their time, checks and actual source attempt.
    session._transaction(session.state.revision, lambda work: work.state.party.records['hero'].light_state.update(lit='torch', fuel=dict(torch=30)))
    session.execute('unlock.cabinet', hero='hero', expected_revision=session.state.revision)
    session.execute('inspect.cache', expected_revision=session.state.revision)
    assert session.state.caches['cache'].item == 'dagger'
    session.light('snuff', 'hero', 'torch', expected_revision=session.state.revision)
    before, rng = session.state, session.rng_state()
    if requires_light:
        with pytest.raises(ValueError, match='cache_requires_light'):
            session.collect_cache('cache', expected_revision=before.revision)
        assert session.state == before and session.rng_state() == rng
        assert not session.state.caches['cache'].collected
    else:
        session.collect_cache('cache', expected_revision=before.revision)
        assert session.state.caches['cache'].collected
        assert session.state.elapsed_rounds == before.elapsed_rounds
