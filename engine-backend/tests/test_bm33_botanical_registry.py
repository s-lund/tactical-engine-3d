"""Production registry checks using the reviewed Botanical Dwellings package.

The predecessor registry is held only to create the old campaign record.
Public HTTP actions exercise the new joins, recovery and disclosures.
"""
import json

import pytest

import campaign_packages
from adventure.campaign import pin
from adventure.campaign_store import CampaignStore
from campaign_presentation_botanical import botanical_package
from campaign_presentation_l2 import level_two_package
from persist import get_store
from test_bm17_upgrade import MARKER as UPGRADE, install as install_bm15
from test_campaign_api import client, current, intent, party, start  # noqa: F401 (fixture)
from test_campaign_store import payload, replace_payload
from test_session_runtime import Tab
from test_undercastle_api import do, go, talk

MAP = 'map.bmb.dwellings'
APRON = 'loc.bmb.apron'
APRON_ROUTE = 'route.bmb.town_apron'
SURVEY = 'quest.bmb.survey'
ANNEX = 'quest.bmb.annex'
JOIN = 'join-district-v1:blackmarsh_botanical@1'
JOIN_LOWER = 'join-district-v1:blackmarsh_undercastle_l2@1'


def current_pins():
    return [pin(package) for package in (
        campaign_packages.primary_package(), campaign_packages.undercastle_package(),
        level_two_package(), botanical_package())]


def create_at_gate(tab, seats):
    saved = party(tab)
    if seats == 1:
        solo = tab.post('/parties', {'name': 'Solo registration probe',
                                    'character_ids': [saved['members'][0]['id']]})
        assert solo.status_code == 200, solo.text
        saved = solo.json()
    start(tab, saved)
    return go(tab, 'loc.bmu.gate')


def published_map(view):
    return next((spec for spec in view['maps'] if spec['id'] == MAP), None)


def assert_annex_hidden(view):
    assert ANNEX not in {row['id'] for row in view['view']['quests']}
    assert 'loc.bmb.annex' not in {node['id'] for spec in view['maps'] for node in spec['nodes']}
    assert not any(row['id'].startswith('action.bmb.annex') for row in view['view']['actions'])


@pytest.mark.parametrize('seats', [1, 4])
def test_quiet_join_keeps_owned_party_and_discloses_exterior_only_after_offer(client, monkeypatch, seats):
    with monkeypatch.context() as prior:
        prior.setattr(campaign_packages, 'registered_districts',
                      lambda: [campaign_packages.undercastle_package(), level_two_package()])
        earlier = create_at_gate(Tab(client), seats)
    store = CampaignStore(get_store().root)
    before = store.get(earlier['id'])
    assert len(before.snapshot.state.party.units) == seats
    assert len(before.packages) == 3

    tab = Tab(client)
    response = tab.post(f"/campaigns/{earlier['id']}/resume", {})
    assert response.status_code == 200, response.text
    view = response.json()
    joined = store.get(earlier['id'])
    assert joined.packages == current_pins() == [*before.packages, pin(botanical_package())]
    assert joined.migrations == [*before.migrations, JOIN]
    assert joined.revision == before.revision + 1
    assert joined.snapshot.state.party == before.snapshot.state.party
    assert joined.snapshot.state.elapsed_rounds == before.snapshot.state.elapsed_rounds
    assert joined.snapshot.state.visited_locations == before.snapshot.state.visited_locations
    assert joined.snapshot.rng == before.snapshot.rng
    assert published_map(view) is None
    assert SURVEY not in {row['id'] for row in view['view']['quests']}
    assert_annex_hidden(view)

    assert tab.post(f"/campaigns/{earlier['id']}/resume", {}).status_code == 200
    assert store.get(earlier['id']) == joined
    offered = talk(tab, 'actor.bmu.ilvaren')
    assert SURVEY in {row['id'] for row in offered['view']['quests']}
    exterior = published_map(offered)
    assert exterior is not None
    assert [node['id'] for node in exterior['nodes']] == [APRON]
    assert APRON not in {row['destination'] for row in offered['view']['exits']}
    assert_annex_hidden(offered)
    intent(tab, {'type': 'travel', 'route': APRON_ROUTE}, status=400)
    assert current(tab)['revision'] == offered['revision']

    admitted = do(tab, 'action.bmb.survey.accept')
    assert APRON in {row['destination'] for row in admitted['view']['exits']}
    assert [node['id'] for node in published_map(admitted)['nodes']] == [APRON]
    assert_annex_hidden(admitted)


def test_mismatched_authored_pin_refuses_before_publishing_a_campaign(client):
    good_tab = Tab(client)
    view = start(good_tab)
    store = CampaignStore(get_store().root)
    original = store.get(view['id'])
    assert original.packages == current_pins()
    assert published_map(view) is None
    assert_annex_hidden(view)

    wrong_pin = json.loads(payload(store, original.id))
    wrong_pin['packages'][-1]['fingerprint'] = '0' * 64
    altered = json.dumps(wrong_pin)
    replace_payload(store, original.id, altered)
    other_tab = Tab(client)
    refused = other_tab.post(f'/campaigns/{original.id}/resume', {})
    assert refused.status_code == 400, refused.text
    assert 'campaign_package_mismatch: blackmarsh_botanical' in refused.json()['detail']
    assert current(other_tab) is None
    assert current(good_tab)['revision'] == original.revision
    assert payload(store, original.id) == altered


def test_genuine_interrupted_bm15_recovers_before_upgrading_and_joining(client):
    root = get_store().root
    store = CampaignStore(root)
    campaign_id = install_bm15(root, 'pens_interrupted_combat')
    original = payload(store, campaign_id)
    before = store.get(campaign_id)
    assert before.interrupted_combat
    assert [entry.version for entry in before.packages] == [1, 2]

    tab = Tab(client)
    endpoint = f'/campaigns/{campaign_id}/resume'
    refused = tab.post(endpoint, {})
    assert refused.status_code == 409, refused.text
    assert payload(store, campaign_id) == original
    assert current(tab) is None

    resumed = tab.post(endpoint, {'recover_interrupted': True})
    assert resumed.status_code == 200, resumed.text
    quiet = store.get(campaign_id)
    assert not quiet.interrupted_combat
    assert quiet.packages == before.packages
    assert quiet.snapshot.state.mode == 'explore'

    joined = tab.post(endpoint, {})
    assert joined.status_code == 200, joined.text
    record = store.get(campaign_id)
    assert record.packages == current_pins()
    assert record.migrations == [*quiet.migrations, UPGRADE, JOIN_LOWER, JOIN]
    assert record.snapshot.state.party == quiet.snapshot.state.party
    assert record.snapshot.state.elapsed_rounds == quiet.snapshot.state.elapsed_rounds
    assert record.snapshot.rng == quiet.snapshot.rng
    assert published_map(joined.json()) is None
    assert_annex_hidden(joined.json())
