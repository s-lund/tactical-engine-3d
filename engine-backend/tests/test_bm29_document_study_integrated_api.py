"""Actual study API, carrier controls, replay, named save and store CAS.

Synthetic source/equipment fixtures are diagnostics, not botanical admission
or earned-player acceptance. Existing light/clock services; see NOTICE.
"""
from copy import deepcopy
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from adventure.composition_current import Package
from campaign_packages import primary_package
from models import SavedParty
from persist import JsonStore, get_store, set_store
from test_bm29_document_study import payload, heroes
from test_candidate import action, catalog, entity, text
from test_candidate_v8 import cache_package, validate
from test_campaign_api import current, intent
from test_session_runtime import Tab
from test_bm29_native_web_integrated_api import session_for


def study_packages():
    return diagnostic_packages(payload())


def cache_packages():
    raw = cache_package()
    raw['caches'][0]['gear_pool'] = ['dagger']
    raw['actions'].append(action('battle.finish', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
        where='room', trigger='combat_resolved', encounter='encounter.probe'))
    return diagnostic_packages(raw)


def diagnostic_packages(raw):
    primary = primary_package()
    raw['campaign'] = primary.ir.campaign
    entry = next(row for row in primary.ir.locations if row.id == primary.ir.entry)
    raw['extends'] = [dict(package=primary.id, package_version=1, sites=[entry.site],
        locations=[dict(id=entry.id, site=entry.site, name=entry.name.model_dump())])]
    raw['routes'].append(entity('join.study', start=entry.id, end='hub', kind='charter',
        duration_rounds=10, requires=dict(op='always'), outbound_label=text(), return_label=entry.name.model_dump()))
    return primary, Package.of(validate(raw), catalog())


@pytest.fixture
def client(tmp_path, monkeypatch):
    import main, campaign_packages
    _, extension = study_packages()
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: [extension])
    monkeypatch.setattr(campaign_packages, 'readable_districts', lambda: [extension])
    set_store(JsonStore(tmp_path))
    saved = get_store().put_party(SavedParty(id=str(uuid4()), updated_at='2026-10-04T00:00:00+00:00',
        name='Document study diagnostic', members=heroes(), money_cp=0))
    with TestClient(main.app) as actual:
        yield actual, saved
    set_store(None)


def ready(client):
    tab = Tab(client[0])
    response = tab.post('/campaigns', dict(party_id=client[1].id, party_revision=client[1].revision))
    assert response.status_code == 200, response.text
    for body in [dict(type='travel', route='join.study'), dict(type='execute', action='accept'),
                 dict(type='travel', route='door'), dict(type='execute', action='take', hero='hero'),
                 dict(type='travel', route='door'), dict(type='light', operation='ignite', hero='hero', item='torch')]:
        intent(tab, body)
    return tab, session_for(tab)


def controls(view):
    return [row for row in view['services'] if row['intent']['type'] == 'study_document']


def test_actual_study_control_read_replay_ten_rounds_and_named_save(client):
    tab, session = ready(client)
    row = controls(current(tab))[0]
    assert row['enabled'] and row['intent'] == dict(type='study_document', document='study.ledger', hero='hero')
    before = session.state
    intent(tab, dict(type='read_document', document='study.ledger'))
    assert session.state.elapsed_rounds == before.elapsed_rounds and session.state.facts == before.facts
    view = current(tab)
    request = dict(revision=view['revision'], intent=row['intent'])
    headers = tab.headers()
    url = f'/campaigns/{session.instance_id}/intent'
    first = tab.client.post(url, json=request, headers=headers)
    assert first.status_code == 200, first.text
    saved = deepcopy(session.saved_record())
    replay = tab.client.post(url, json=request, headers=headers)
    assert replay.status_code == 200 and replay.content == first.content
    assert session.saved_record() == saved
    assert session.state.elapsed_rounds == before.elapsed_rounds + 10
    assert session.state.party.records['hero'].light_state['fuel']['torch'] == before.party.records['hero'].light_state['fuel']['torch'] - 10
    assert controls(current(tab))[0]['reason'] == 'Already learned.'
    assert not controls(current(tab))[0]['enabled']
    manual = tab.post(f'/campaigns/{session.instance_id}/saves', dict(name='Studied ledger', revision=session.state.revision))
    assert manual.status_code == 200, manual.text
    fresh = Tab(tab.client)
    restored = fresh.post(f'/campaign-saves/{manual.json()["id"]}/load', {})
    assert restored.status_code == 200, restored.text
    assert session_for(fresh).state.facts == session.state.facts
    assert session_for(fresh).state.elapsed_rounds == session.state.elapsed_rounds
    assert session_for(fresh).state.sources == session.state.sources
    assert session.saved_record() == saved


def test_actual_study_full_light_control_and_atomic_refusal(client):
    tab, session = ready(client)
    session._transaction(session.state.revision, lambda work: work.state.party.records['hero'].light_state['fuel'].update(torch=9))
    view = current(tab)
    assert not controls(view)[0]['enabled']
    assert controls(view)[0]['reason'] == 'Light enough for the full minute is required.'
    before, rng = session.saved_record(), session.rng_state()
    intent(tab, dict(type='study_document', document='study.ledger', hero='hero'), status=400)
    assert session.saved_record() == before and session.rng_state() == rng


def test_actual_study_stale_tab_cannot_spend_a_second_minute(client):
    tab, session = ready(client)
    other = Tab(tab.client)
    response = other.post(f'/campaigns/{session.instance_id}/resume', {})
    assert response.status_code == 200, response.text
    old = current(other)
    intent(tab, dict(type='study_document', document='study.ledger', hero='hero'))
    owner = session_for(other)
    before, rng = owner.saved_record(), owner.rng_state()
    response = other.post(f'/campaigns/{session.instance_id}/intent',
        dict(revision=old['revision'], intent=dict(type='study_document', document='study.ledger', hero='hero')))
    assert response.status_code == 409, response.text
    assert owner.saved_record() == before and owner.rng_state() == rng


def test_actual_bound_cache_control_light_refusal_and_zero_time_collection(client, monkeypatch):
    import campaign_packages
    _, extension = cache_packages()
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: [extension])
    monkeypatch.setattr(campaign_packages, 'readable_districts', lambda: [extension])
    tab = Tab(client[0])
    response = tab.post('/campaigns', dict(party_id=client[1].id, party_revision=client[1].revision))
    assert response.status_code == 200, response.text
    for body in [dict(type='travel', route='join.study'), dict(type='execute', action='accept'),
                 dict(type='travel', route='door'), dict(type='light', operation='ignite', hero='hero', item='torch'),
                 dict(type='execute', action='take.key', hero='hero'), dict(type='execute', action='unlock.cabinet', hero='hero'),
                 dict(type='execute', action='inspect.cache'), dict(type='light', operation='snuff', hero='hero', item='torch')]:
        intent(tab, body)
    session = session_for(tab)
    cache = current(tab)['caches'][0]
    assert cache['item'] == 'dagger' and not cache['can_collect']
    assert cache['reason'] == 'Light is required to collect this cache.'
    before, rng = session.saved_record(), session.rng_state()
    intent(tab, dict(type='collect_cache', cache='cache'), status=400)
    assert session.saved_record() == before and session.rng_state() == rng
    intent(tab, dict(type='light', operation='ignite', hero='hero', item='torch'))
    assert current(tab)['caches'][0]['can_collect']
    before = session.state
    intent(tab, dict(type='collect_cache', cache='cache'))
    assert session.state.caches['cache'].collected
    assert session.state.elapsed_rounds == before.elapsed_rounds
    assert session.state.caches['cache'].rolls == before.caches['cache'].rolls
