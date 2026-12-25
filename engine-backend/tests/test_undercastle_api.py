"""BM12 player API: new intents through REST, projections at undercastle rooms.

The development fixture is registered only inside these tests (not for players).
No player-facing UI is claimed; BM14/BM15 own it. SRD 5.2; see NOTICE.
"""
import pytest

import campaign_packages
from test_campaign_api import client, current, start  # noqa: F401 (fixture)
from test_session_runtime import Tab


@pytest.fixture
def registered(monkeypatch):
    district = campaign_packages.undercastle_development_package()
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: [district])
    return district


def send(tab, intent, status=200):
    view = current(tab)
    response = tab.post(f"/campaigns/{view['id']}/intent", {'revision': view['revision'], 'intent': intent})
    assert response.status_code == status, response.text
    return response.json()


def go(tab, destination, **extra):
    route = next(e['id'] for e in current(tab)['view']['exits'] if e['destination'] == destination)
    return send(tab, {'type': 'travel', 'route': route, **extra})


def do(tab, action, **extra):
    return send(tab, {'type': 'execute', 'action': action, **extra})


def talk(tab, actor):
    return send(tab, {'type': 'talk', 'actor': actor})


def admit(tab):
    go(tab, 'loc.bm.temple')
    talk(tab, 'actor.bm.mara')
    do(tab, 'action.bm.accept_survey')
    go(tab, 'loc.bm.harbor')
    go(tab, 'loc.bm.landing')
    do(tab, 'action.bm.record_exterior')
    go(tab, 'loc.bm.harbor')
    go(tab, 'loc.bm.temple')
    talk(tab, 'actor.bm.mara')
    do(tab, 'action.bm.partial_report', confirmed=True)
    talk(tab, 'actor.bm.mara')
    do(tab, 'action.bmu.request_recommendation')
    go(tab, 'loc.bm.harbor')
    go(tab, 'loc.bmu.gate')
    talk(tab, 'actor.bmu.ilvaren')
    return do(tab, 'action.bmu.accept_commission')


def test_new_expedition_pins_the_registered_district_and_admits(client, registered):
    tab = Tab(client)
    view = start(tab)
    assert view['view']['location'] == 'loc.bm.harbor'
    assert {'loc.bmu.gate', 'loc.bmu.dax'} <= {e['destination'] for e in view['view']['exits']}
    view = admit(tab)
    assert [m['id'] for m in view['view']['messages']] == ['bmu.ilvaren.warning_novice', 'bmu.ilvaren.accepted']
    assert view['scene']['location'] == 'loc.bmu.gate' and view['scene']['background_url'] is None


def test_shop_intents_through_rest(client, registered):
    tab = Tab(client)
    start(tab)
    admit(tab)
    go(tab, 'loc.bm.harbor')
    view = go(tab, 'loc.bmu.dax')
    shop = view['view']['shop']
    assert {o['id']: o['price_gp'] for o in shop['offers']}['longsword'] == 18
    hero = view['party'][0]['record']['id']
    gold = view['view']['currency_gp']
    view = send(tab, {'type': 'buy', 'shop': 'shop.bmu.dax', 'offer': 'dagger', 'hero': hero})
    assert view['view']['currency_gp'] == gold - 3
    carried = next(e for e in view['equipment'] if e['id'] == hero)['carried']
    assert any(c['id'] == 'dagger' and c['quality'] == 'dax' for c in carried)
    view = send(tab, {'type': 'sell', 'shop': 'shop.bmu.dax', 'hero': hero, 'item': 'dagger', 'quality': 'dax'})
    assert view['view']['currency_gp'] == gold - 3 + 1
    send(tab, {'type': 'buy', 'shop': 'shop.bmu.dax', 'offer': 'plate', 'hero': hero}, status=400)
    send(tab, {'type': 'sell', 'shop': 'shop.bmu.dax', 'hero': hero, 'item': 'spear'}, status=400)


def test_accept_defeat_is_refused_outside_a_lost_fight(client, registered):
    tab = Tab(client)
    start(tab)
    send(tab, {'type': 'accept_defeat', 'confirmed': True}, status=400)


def test_stair_projection_offers_no_long_rest(client, registered):
    tab = Tab(client)
    start(tab)
    admit(tab)
    view = go(tab, 'loc.bmu.stair')
    ids = {row['id'] for row in view['services']}
    assert 'rest:short' in ids and 'rest:long' not in ids
    assert view['rest']['long_rest_gp'] is None
