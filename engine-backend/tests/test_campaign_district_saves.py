"""BM11 player API: legacy autosaves/manual saves resume, then the district joins.

Genuine BM10-engine payloads (tests/fixtures/bm10_legacy_saves.json). The
undercastle is the hand-authored development fixture, registered only inside
these tests. SRD 5.2 consumers are reused unchanged; see NOTICE.
"""
import json
import sqlite3

import pytest

import campaign_packages
from adventure.campaign_store import CampaignStore
from adventure.campaign_state import CURRENT_SCHEMA
from campaign_manual_saves import ManualStore
from persist import get_store
from test_campaign_api import client, current, intent  # noqa: F401 (fixture)
from test_campaign_districts import LEGACY, install
from test_session_runtime import Tab


@pytest.fixture
def registered(monkeypatch):
    district = campaign_packages.undercastle_development_package()
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: [district])
    return district


def install_manual(root, name):
    payload = LEGACY['manual_saves'][name]
    data = json.loads(payload)
    store = ManualStore(root)
    with sqlite3.connect(store.path) as db:
        db.execute('INSERT INTO saves VALUES (?, ?)', (data['summary']['id'], payload))
    return data['summary']['id']


def manual_payload(root, save_id):
    with sqlite3.connect(ManualStore(root).path) as db:
        return db.execute('SELECT payload FROM saves WHERE id=?', (save_id,)).fetchone()[0]


def resume(tab, record_id, status=200, **body):
    response = tab.post(f'/campaigns/{record_id}/resume', body)
    assert response.status_code == status, response.text
    return response.json()


def test_legacy_autosave_resumes_and_joins_through_the_api(client, registered):
    root = get_store().root
    record_id = install(root, 'full_survey')
    tab = Tab(client)
    view = resume(tab, record_id)
    record = CampaignStore(root).get(record_id)
    assert [p.id for p in record.packages] == ['blackmarsh_opening', 'blackmarsh_undercastle']
    assert view['view']['location'] == 'loc.bm.temple'
    route = next(e['id'] for e in view['view']['exits'] if e['destination'] == 'loc.bm.harbor')
    view = intent(tab, {'type': 'travel', 'route': route})
    exits = {e['destination']: e['label']['text'] for e in view['view']['exits']}
    assert exits['loc.bmu.gate'] == 'Castle gate' and exits['loc.bmu.dax'] == 'Dax Brothers Outfitters'
    assert json.loads(json.dumps(view))['maps']  # opening presentation still projects


def test_without_registration_legacy_saves_stay_opening_only(client, monkeypatch):
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: [])
    root = get_store().root
    record_id = install(root, 'full_survey')
    resume(Tab(client), record_id)
    assert [p.id for p in CampaignStore(root).get(record_id).packages] == ['blackmarsh_opening']


def test_interrupted_legacy_combat_recovers_before_joining(client, registered):
    root = get_store().root
    record_id = install(root, 'interrupted_combat')
    tab = Tab(client)
    resume(tab, record_id, status=409)
    assert CampaignStore(root).get(record_id).packages[1:] == []
    view = resume(tab, record_id, recover_interrupted=True)
    assert view['view']['mode'] == 'explore'
    # The recovery commit happened after the deferred join; the next resume joins.
    resume(tab, record_id)
    assert len(CampaignStore(root).get(record_id).packages) == 2


def test_legacy_exploration_manual_save_loads_as_a_joined_branch(client, registered):
    root = get_store().root
    save_id = install_manual(root, 'exploration')
    original = manual_payload(root, save_id)
    tab = Tab(client)
    response = tab.post(f'/campaign-saves/{save_id}/load', {})
    assert response.status_code == 200, response.text
    view = response.json()
    legacy = json.loads(original)['origin']
    assert view['id'] != legacy['id']
    record = CampaignStore(root).get(view['id'])
    assert [p.id for p in record.packages] == ['blackmarsh_opening', 'blackmarsh_undercastle']
    assert record.packages[0].fingerprint == legacy['package_fingerprint']
    assert record.snapshot.state.quests['quest.bm.survey'] == 'full'
    assert manual_payload(root, save_id) == original
    assert current(tab)['id'] == view['id']


def test_legacy_combat_manual_save_is_refused_with_a_clear_message(client, registered):
    root = get_store().root
    save_id = install_manual(root, 'combat')
    original = manual_payload(root, save_id)
    response = Tab(client).post(f'/campaign-saves/{save_id}/load', {})
    assert response.status_code == 400
    assert 'needs the engine version that created it' in response.json()['detail']
    assert manual_payload(root, save_id) == original
    assert CampaignStore(root).list_records() == []


def test_failed_manual_save_join_does_not_publish_a_partial_branch(client, registered, monkeypatch):
    import campaign_api
    from storage_records import RecordUnavailable

    root = get_store().root
    save_id = install_manual(root, 'exploration')
    original = manual_payload(root, save_id)
    tab = Tab(client)
    join = campaign_api.join_districts

    def refuse(*args, **kwargs):
        # Fail a real upgrade/join boundary after the save itself was replayed.
        raise RecordUnavailable('district_join_refused: fixture runtime consumer unavailable')

    monkeypatch.setattr(campaign_api, 'join_districts', refuse)
    response = tab.post(f'/campaign-saves/{save_id}/load', {})
    assert response.status_code == 400
    assert 'district_join_refused' in response.json()['detail']
    assert CampaignStore(root).list_records() == []
    assert manual_payload(root, save_id) == original

    monkeypatch.setattr(campaign_api, 'join_districts', join)
    response = tab.post(f'/campaign-saves/{save_id}/load', {})
    assert response.status_code == 200, response.text
    records = CampaignStore(root).list_records()
    assert len(records) == 1 and records[0].id == response.json()['id']
    assert records[0].packages[-1].id == registered.id


def test_manual_save_of_a_joined_expedition_round_trips_both_pins(client, registered):
    root = get_store().root
    record_id = install(root, 'full_survey')
    tab = Tab(client)
    view = resume(tab, record_id)
    response = tab.post(f"/campaigns/{view['id']}/saves", {'name': 'Joined', 'revision': view['revision']})
    assert response.status_code == 200, response.text
    save = ManualStore(root).get(response.json()['id'])
    assert save.version == CURRENT_SCHEMA == 13 and [p.id for p in save.origin.packages] == [
        'blackmarsh_opening', 'blackmarsh_undercastle']
    original = manual_payload(root,save.summary.id)
    source = CampaignStore(root).get(record_id)
    loaded = tab.post(f"/campaign-saves/{save.summary.id}/load", {})
    assert loaded.status_code == 200, loaded.text
    branch = CampaignStore(root).get(loaded.json()['id'])
    assert branch.packages == CampaignStore(root).get(record_id).packages
    assert branch.snapshot.state.quests == CampaignStore(root).get(record_id).snapshot.state.quests

    # The real loader verifies its stored digest before publishing the fork.
    assert manual_payload(root,save.summary.id) == original
    assert CampaignStore(root).get(record_id) == source
    physical = branch.snapshot.state.model_copy(deep=True)
    physical.instance_id = source.snapshot.state.instance_id
    assert physical == source.snapshot.state
    assert branch.snapshot.rng == source.snapshot.rng
    assert branch.precombat == source.precombat
