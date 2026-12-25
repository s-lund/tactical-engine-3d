"""Actual native source-bound study preparation, never generator/oracle evidence.

The independently reviewed shared schema/dispatch hooks must be present in the
real engine. Synthetic source/equipment inputs are explicit diagnostic fixtures.
"""
from copy import deepcopy
from pathlib import Path
import random

import pytest
from pydantic import ValidationError
from adventure import candidate_v8 as c8
from adventure import district_devices as devices
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.candidate_validation import CandidateError
from adventure.composition_current import Package
from adventure.district import DistrictSession, IntentError
from adventure.district_document_study import DistrictDocumentStudyMixin
from campaign_packages import primary_package
from campaign_player import PlayerCampaignSession, project
from test_bm26b_contract import raw_package
from test_bm29b_operations import records
from test_candidate import entity, text, catalog
from test_candidate_v8 import as_v8, validate

pytestmark = pytest.mark.skipif(DistrictDocumentStudyMixin not in DistrictSession.__mro__,
    reason='Document-study preparation requires the separately reviewed native shared hooks.')


def payload():
    raw = as_v8(raw_package())
    raw['items'][0]['document'] = 'study.ledger'
    raw['documents'] = [entity('study.ledger', location='room', text=text('document'), portable=True,
        available_when=dict(op='always'), source='bundle_source', study=dict(fact='observation',
            duration_rounds=10, policy='quiet_selected_carrier_full_owned_light',
            messages=[dict(text=text('message'), when=dict(op='all', conditions=[
                dict(op='facts', facts=['observation'], minimum=1, maximum=1)]))]))]
    return raw


def heroes():
    rows = records(off='torch')
    devices.add_stack(rows[0], 'tinderbox', 1)
    return rows


def host(tmp_path=None):
    ir = validate(payload())
    session = (DistrictSession(ir, heroes(), catalog=catalog(), rng=random.Random(5)) if tmp_path is None else
        CampaignSession.create(CampaignStore(tmp_path), ir, heroes(), catalog=catalog(), rng=random.Random(5)))
    session.execute('accept', expected_revision=0)
    session.travel('door', expected_revision=session.state.revision)
    return session


def take(session):
    session.execute('take', hero='hero', expected_revision=session.state.revision)
    session.travel('door', expected_revision=session.state.revision)
    session.light('ignite', 'hero', 'torch', expected_revision=session.state.revision)
    return session


def study(session, hero='hero'):
    return session.study_document('study.ledger', hero, expected_revision=session.state.revision)


def test_native_study_is_actual_district_mro_and_closed_explicit_typed_schema():
    assert DistrictDocumentStudyMixin in DistrictSession.__mro__
    ir = validate(payload())
    assert isinstance(ir.documents[0].study, c8.DocumentStudy)
    for value in (None, 0, 9, True, '10', 10.0):
        raw = payload()
        raw['documents'][0]['study']['duration_rounds'] = value
        with pytest.raises(ValidationError):
            validate(raw)


@pytest.mark.parametrize('mutate', [
    lambda r: r['documents'][0].update(source='missing'),
    lambda r: r['documents'][0].update(source=None),
    lambda r: r['documents'][0].update(location='hub'),
    lambda r: r['documents'][0].update(portable=False),
    lambda r: r['documents'][0]['study'].update(fact='missing'),
    lambda r: r['items'][0].update(document=None),
    lambda r: r['items'][0].update(document='missing'),
])
def test_study_source_fact_location_and_portable_ownership_are_strict(mutate):
    raw = payload()
    mutate(raw)
    with pytest.raises(CandidateError):
        validate(raw)


def test_native_solver_counts_only_actual_carried_source_study_as_fact_producer():
    raw = payload()
    raw['actions'] = [row for row in raw['actions'] if row['id'] != 'observe']
    validate(raw)
    raw['actions'] = [row for row in raw['actions'] if row['id'] != 'take']
    with pytest.raises(CandidateError, match='unreachable'):
        validate(raw)


@pytest.mark.parametrize('condition', [
    dict(op='flag', flag='never.available', value=True),
    dict(op='all', conditions=[dict(op='flag', flag='open', value=True),
        dict(op='flag', flag='open', value=False)]),
])
def test_declared_but_impossible_document_study_is_not_a_fact_producer(condition):
    raw = payload()
    raw['flags'].append(entity('never.available', initial=False))
    raw['actions'] = [row for row in raw['actions'] if row['id'] != 'observe']
    # No actual producer can set the False-initialized availability flag.
    raw['documents'][0]['available_when'] = condition
    with pytest.raises(CandidateError):
        validate(raw)


def test_arbitrary_key_source_cannot_masquerade_as_the_ledger_item():
    raw = payload()
    raw['items'].append(entity('key', name=text(), weight_lb=0.1, kind='quest_bundle'))
    raw['item_sources'][0]['item'] = 'key'
    with pytest.raises(CandidateError, match='must carry this document identity'):
        validate(raw)


def test_unrecovered_original_is_local_and_opening_never_teaches_or_costs_time():
    session = host()
    before = session.state
    session.read_document('study.ledger', expected_revision=before.revision)
    assert session.state.elapsed_rounds == before.elapsed_rounds
    assert session.state.facts == before.facts == set()
    with pytest.raises(IntentError, match='must_carry'):
        study(session)
    session.travel('door', expected_revision=session.state.revision)
    assert not session.document_available('study.ledger', session.state)
    with pytest.raises(IntentError, match='document_unavailable'):
        session.read_document('study.ledger', expected_revision=session.state.revision)


def test_any_quiet_location_study_uses_actual_carrier_ten_rounds_and_exact_owned_light(tmp_path):
    session = take(host(tmp_path))
    assert session.state.location == 'hub' and session.state.sources['bundle_source'].carrier == 'hero'
    session._work.state.party.records['hero'].light_state['fuel']['torch'] = 10
    before = session.state
    study(session)
    assert session.state.elapsed_rounds == before.elapsed_rounds + 10
    assert 'observation' in session.state.facts
    assert 'lit' not in session.state.party.records['hero'].light_state
    assert session.state.sources == before.sources
    assert session.state.messages[0].text_id == 'message'
    assert session.state.attempts == {} and session.state.flags == before.flags
    assert session.state.used_actions == before.used_actions
    loaded = CampaignSession.resume(CampaignStore(tmp_path), session.instance_id, session.ir, catalog=catalog())
    assert loaded.state.facts == session.state.facts
    assert loaded.state.messages == session.state.messages
    before, rng = loaded.state, loaded.rng_state()
    with pytest.raises(IntentError, match='already_learned'):
        study(loaded)
    assert loaded.state == before and loaded.rng_state() == rng


@pytest.mark.parametrize('hero,change,error', [
    ('other', lambda s: None, 'must_carry'),
    ('missing', lambda s: None, 'living_visual'),
    ('hero', lambda s: s._work.state.party.units['hero'].conditions.append('blinded'), 'living_visual'),
    ('hero', lambda s: s._work.state.party.records['hero'].light_state['fuel'].update(torch=9), 'insufficient_carried_light'),
])
def test_reader_carrier_and_full_light_refusals_are_atomic(hero, change, error):
    session = take(host())
    change(session)
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match=error):
        study(session, hero)
    assert session.state == before and session.rng_state() == rng


def test_delivery_closes_original_but_keeps_learned_method_durably(tmp_path):
    session = take(host(tmp_path))
    study(session)
    session.read_document('study.ledger', expected_revision=session.state.revision)
    session.execute('deliver', expected_revision=session.state.revision)
    assert session.state.sources['bundle_source'].status == 'consumed'
    assert session.state.open_document is None and session.view().document is None
    assert 'observation' in session.state.facts
    loaded = CampaignSession.resume(CampaignStore(tmp_path), session.instance_id, session.ir, catalog=catalog())
    assert not loaded.document_available('study.ledger', loaded.state)
    assert 'observation' in loaded.state.facts
    before, rng = loaded.state, loaded.rng_state()
    with pytest.raises(IntentError):
        loaded.read_document('study.ledger', expected_revision=before.revision)
    with pytest.raises(IntentError, match='must_carry'):
        study(loaded)
    assert loaded.state == before and loaded.rng_state() == rng


def test_unread_delivery_does_not_create_a_free_method_fact():
    session = take(host())
    session.execute('deliver', expected_revision=session.state.revision)
    before, rng = session.state, session.rng_state()
    assert 'observation' not in before.facts
    with pytest.raises(IntentError, match='must_carry'):
        study(session)
    assert session.state == before and session.rng_state() == rng


def test_actual_player_and_typed_dispatch_study_the_carried_source(tmp_path):
    from campaign_api import dispatch
    from campaign_api_models import IntentRequest
    primary = primary_package()
    raw = payload()
    raw['campaign'] = primary.ir.campaign
    entry = next(row for row in primary.ir.locations if row.id == primary.ir.entry)
    raw['extends'] = [dict(package=primary.id, package_version=1, sites=[entry.site],
        locations=[dict(id=entry.id, site=entry.site, name=entry.name.model_dump())])]
    raw['routes'].append(entity('join.study', start=entry.id, end='hub', kind='charter', duration_rounds=10,
        requires=dict(op='always'), outbound_label=text(), return_label=entry.name.model_dump()))
    session = PlayerCampaignSession.create(CampaignStore(tmp_path), primary.ir, heroes(), catalog=primary.catalog,
        bindings=primary.bindings, districts=[Package.of(validate(raw), catalog())], rng=random.Random(5))
    session.travel('join.study', expected_revision=0)
    session.execute('accept', expected_revision=session.state.revision)
    session.travel('door', expected_revision=session.state.revision)
    take(session)
    before = session.state.elapsed_rounds
    request = IntentRequest.model_validate(dict(revision=session.state.revision,
        intent=dict(type='study_document', document='study.ledger', hero='hero')))
    dispatch(session, request)
    assert session.state.elapsed_rounds == before + 10 and 'observation' in session.state.facts
    assert project(session).revision == session.state.revision


@pytest.mark.parametrize('speaker_alive', [True, False])
def test_actual_recursive_successor_document_and_message_conditions_receive_program(speaker_alive):
    raw = payload()
    nested = dict(op='all', conditions=[dict(op='action_completed', action='take', value=True),
        dict(op='any', conditions=[dict(op='actor_visible', actor='giver', value=True),
            dict(op='actor_outcome', actor='giver', states=['departed'])])])
    raw['documents'][0]['available_when'] = nested
    raw['documents'][0]['study']['messages'][0]['when'] = dict(op='all', conditions=[
        nested, dict(op='visual_witness', value=True),
        dict(op='facts', facts=['observation'], minimum=1, maximum=1)])
    session = DistrictSession(validate(raw), heroes(), catalog=catalog(), rng=random.Random(5))
    session.execute('accept', expected_revision=0)
    session.travel('door', expected_revision=session.state.revision)
    take(session)
    if not speaker_alive:
        # Explicit retained-outcome diagnostic; no forged handler or condition.
        session._work.state.actor_outcomes['giver'] = 'dead'
    before, rng = session.state, session.rng_state()
    if speaker_alive:
        study(session)
        assert 'observation' in session.state.facts
        assert session.state.messages[0].text_id == 'message'
    else:
        with pytest.raises(IntentError, match='document_unavailable'):
            study(session)
        assert session.state == before and session.rng_state() == rng
