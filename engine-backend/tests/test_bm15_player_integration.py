"""BM15 player registration of the unchanged BM13 revision-3 run-01 undercastle.

Covers the public registration, composed BM14 presentation for the exact pin,
genuine BM10-engine saves joining the registered package, and the user-approved
one-room precombat withdrawal (28 September 2026). Normal-UI journeys are the
separate BM15 browser evidence. SRD 5.2 consumers are reused; see NOTICE.
"""
import json

import pytest

import campaign_packages
from adventure.campaign_store import CampaignStore
from persist import get_store
from test_campaign_api import client, current, start  # noqa: F401 (fixture)
from test_campaign_districts import install
from test_session_runtime import Tab
from test_undercastle_api import admit, do, go, send, talk


@pytest.fixture
def bm23_registry(monkeypatch):
    """Hold the exact player registry from the lower-works release."""
    from campaign_presentation_l2 import level_two_package

    districts = [campaign_packages.undercastle_package(), level_two_package()]
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: districts)


def test_players_register_the_unchanged_run01_import():
    # BM17 retired run-01 (@2) in favour of its recorded erratum (@3); the run-01
    # file itself stays the unchanged import and remains readable for upgrades.
    [(retired, district)] = campaign_packages.district_upgrades()
    assert retired.id == 'blackmarsh_undercastle' and retired.ir.schema_version == 3
    assert retired.ir.package_version == 2
    raw = campaign_packages.UNDERCASTLE_R2.read_text(encoding='utf-8')
    assert 'run-01' in str(campaign_packages.UNDERCASTLE_R2) and 'undercastle-v3' in str(campaign_packages.UNDERCASTLE_R2)
    assert retired.fingerprint() == campaign_packages.retired_undercastle_package().fingerprint()
    assert raw == campaign_packages.UNDERCASTLE_R2.read_text(encoding='utf-8')
    assert campaign_packages.registered_districts()[0] == district
    assert (district.id, district.ir.package_version) == ('blackmarsh_undercastle', 3)


def test_new_expedition_pins_both_packages_and_paints_town_markers(client, bm23_registry):
    tab = Tab(client)
    view = start(tab)
    record = CampaignStore(get_store().root).get(view['id'])
    assert [p.id for p in record.packages] == ['blackmarsh_opening', 'blackmarsh_undercastle', 'blackmarsh_undercastle_l2']
    castle = next(m for m in view['maps'] if m['id'] == 'castle')
    assert {'loc.bmu.gate', 'loc.bmu.dax'} <= {n['id'] for n in castle['nodes']}
    text = json.dumps(view)
    for secret in ('loc.bmu.stair', 'loc.bmu.ossuary', 'undercastle.png', 'ilvaren.png'):
        assert secret not in text


def test_gate_and_shop_art_after_visits(client):
    tab = Tab(client)
    start(tab)
    view = go(tab, 'loc.bmu.dax')
    assert view['scene']['background_url'] == '/assets/blackmarsh/undercastle/dax.png'
    view = talk(tab, 'actor.bmu.wenna')
    assert view['scene']['portraits'] == {'actor.bmu.wenna': '/assets/blackmarsh/undercastle/wenna.png'}
    assert view['view']['shop']['id'] == 'shop.bmu.dax'
    go(tab, 'loc.bm.harbor')
    view = go(tab, 'loc.bmu.gate')
    assert view['scene']['background_url'] == '/assets/blackmarsh/undercastle/gate.png'
    view = go(tab, 'loc.bm.harbor')
    view = admit(tab)
    view = go(tab, 'loc.bmu.stair')
    maps = {m['id']: m for m in view['maps']}
    assert maps['undercastle']['art_url'] == '/assets/blackmarsh/undercastle/undercastle.png'
    assert [n['id'] for n in maps['undercastle']['nodes']] == ['loc.bmu.stair']


def test_refused_survey_gets_no_recommendation_and_the_gate_refuses(client):
    tab = Tab(client)
    start(tab)
    go(tab, 'loc.bm.temple')
    talk(tab, 'actor.bm.mara')
    do(tab, 'action.bm.refuse_survey')
    go(tab, 'loc.bm.harbor')
    view = go(tab, 'loc.bmu.gate')
    view = talk(tab, 'actor.bmu.ilvaren')
    assert 'loc.bmu.stair' not in {e['destination'] for e in view['view']['exits']}
    assert not any('commission' in a['id'] for a in view['view']['actions'])


def descend_to_ossuary(tab):
    admit(tab)
    go(tab, 'loc.bmu.stair')
    return go(tab, 'loc.bmu.ossuary')


def test_withdraw_steps_back_one_room_in_one_commit(client):
    tab = Tab(client)
    start(tab)
    view = descend_to_ossuary(tab)
    [withdraw] = [a for a in view['view']['actions'] if a['label']['text'] == 'Withdraw']
    before = current(tab)
    after = do(tab, withdraw['id'])
    assert after['view']['location'] == 'loc.bmu.stair'
    assert after['revision'] == before['revision'] + 1
    assert after['view']['elapsed_rounds'] == before['view']['elapsed_rounds'] + 10  # one minute
    record = CampaignStore(get_store().root).get(after['id'])
    assert record.snapshot.state.encounters['encounter.bmu.ossuary'] == 'unresolved'
    assert record.snapshot.state.location == 'loc.bmu.stair'
    # The room stays guarded and remembered; returning offers the same choice.
    view = go(tab, 'loc.bmu.ossuary')
    assert withdraw['id'] in {a['id'] for a in view['view']['actions']}


def test_stale_withdraw_changes_nothing(client):
    tab = Tab(client)
    start(tab)
    view = descend_to_ossuary(tab)
    withdraw = next(a['id'] for a in view['view']['actions'] if a['label']['text'] == 'Withdraw')
    response = tab.post(f"/campaigns/{view['id']}/intent",
                        {'revision': view['revision'] - 1, 'intent': {'type': 'execute', 'action': withdraw}})
    assert response.status_code in (400, 409)
    assert current(tab)['view']['location'] == 'loc.bmu.ossuary'
    assert current(tab)['revision'] == view['revision']


def session_at(location):
    """SYNTHETIC setup for inner rooms only: the ossuary outcome is seeded, as in
    the BM14 preview; travel and the withdrawal itself are real intents."""
    runpy = __import__('runpy')
    from pathlib import Path
    preview = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'scripts/preview_undercastle.py'))
    s = preview['session']()
    preview['admit'](s)
    preview['go'](s, 'loc.bmu.stair')
    preview['go'](s, 'loc.bmu.ossuary')
    s._work.state.encounters['encounter.bmu.ossuary'] = 'combat'
    preview['go'](s, location)
    return s


@pytest.mark.parametrize('room,action', [('loc.bmu.pens', 'action.bmu.withdraw_pens'),
                                         ('loc.bmu.chapel', 'action.bmu.withdraw_loyalists')])
def test_inner_rooms_withdraw_to_the_ossuary(room, action):
    from campaign_player import PlayerCampaignSession
    s = session_at(room)
    s.__class__ = PlayerCampaignSession  # Player policy only; no store is involved.
    assert s.withdrawal_route(action) is not None
    route = s.routes[s.withdrawal_route(action)]
    assert {route.start, route.end} == {room, 'loc.bmu.ossuary'}


def test_other_dismissals_and_resolved_rooms_are_not_withdrawals():
    from campaign_player import PlayerCampaignSession
    s = session_at('loc.bmu.chapel')
    s.__class__ = PlayerCampaignSession
    s._work.state.encounters['encounter.bmu.loyalists'] = 'departed'
    assert s.withdrawal_route('action.bmu.withdraw_loyalists') is None
    dismissals = [a.id for a in s.program.actions
                  if type(s.runtime_bindings.navigation.get(a.id)).__name__ == 'Dismiss'
                  and 'withdraw' not in a.id]
    assert dismissals and all(s.withdrawal_route(a) is None for a in dismissals)


def test_genuine_bm10_full_survey_joins_the_registered_import(client, bm23_registry):
    root = get_store().root
    record_id = install(root, 'full_survey')
    tab = Tab(client)
    response = tab.post(f'/campaigns/{record_id}/resume', {})
    assert response.status_code == 200, response.text
    record = CampaignStore(root).get(record_id)
    assert [p.id for p in record.packages] == ['blackmarsh_opening', 'blackmarsh_undercastle', 'blackmarsh_undercastle_l2']
    assert record.packages[1].fingerprint == campaign_packages.undercastle_package().fingerprint()
    view = talk(tab, 'actor.bm.mara')
    assert 'action.bmu.request_recommendation' in {a['id'] for a in view['view']['actions']}
    view = do(tab, 'action.bmu.request_recommendation')
    assert [m['id'] for m in view['view']['messages']] == ['bmu.mara.recommendation']
    assert view['view']['documents']  # The letter is rereadable from the journal.


def player_session(tmp_path):
    """A stored player campaign (normal create), with the quartet from the
    focused builds; later setup below is labelled where it is synthetic."""
    import random
    from adventure import district_state as d
    from adventure.campaign_store import CampaignStore
    from campaign_packages import package, registered_districts
    from campaign_player import PlayerCampaignSession
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character
    from pathlib import Path
    contract = json.loads((Path(__file__).resolve().parents[2] / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    records = [finalize_character(CharacterDraft(**m['draft']), character_id=m['draft']['name'].lower())
               for m in contract['members']]
    party = d.Party(records={r.id: r for r in records},
                    units={r.id: unit_from_character(r, (0, 0), 'N', unit_id=r.id) for r in records}, currency_gp=47)
    ir, catalog, bindings, _ = package()
    return PlayerCampaignSession.create(CampaignStore(tmp_path), ir, party, catalog=catalog, bindings=bindings,
                                        districts=registered_districts(), rng=random.Random(11))


def test_unsearched_statue_crossing_reports_hit_points_lost(tmp_path):
    import runpy
    from pathlib import Path
    from campaign_player import project
    preview = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'scripts/preview_undercastle.py'))
    s = player_session(tmp_path)
    preview['admit'](s)
    preview['go'](s, 'loc.bmu.stair')
    preview['light'](s)
    preview['go'](s, 'loc.bmu.ossuary')
    s._work.state.encounters['encounter.bmu.ossuary'] = 'combat'  # SYNTHETIC: fight not the subject.
    preview['go'](s, 'loc.bmu.gallery')
    before = {k: u.hp for k, u in s.state.party.units.items()}
    preview['go'](s, 'loc.bmu.study')
    view = project(s)
    notes = [m.text for m in view.view.messages if m.id.startswith('player.note')]
    assert any(t.startswith('Hit points lost: ') for t in notes)
    for key, unit in s.state.party.units.items():
        if unit.hp < before[key]:
            assert f"{s.state.party.records[key].name} {before[key] - unit.hp} ({unit.hp}/{unit.hp_max} left)" in notes[0]
    # The line belongs to that commit only.
    s.execute('action.bmu.chart_study' if 'action.bmu.chart_study' in s.actions else next(
        a.id for a in s.view().actions if 'chart' in a.id), expected_revision=s.state.revision)
    assert not [m for m in project(s).view.messages if m.id.startswith('player.note')]


def test_empty_useful_cache_is_explained():
    from campaign_player import player_notes
    from types import SimpleNamespace
    from adventure import district_state as d
    before_cache, after_cache = d.Cache(), d.Cache(attempted=True, revealed=True, item=None)
    party = SimpleNamespace(units={}, records={})
    before = SimpleNamespace(mode='explore', party=party, caches={'c': before_cache})
    after = SimpleNamespace(mode='explore', party=party, caches={'c': after_cache})
    assert player_notes(None, before, after) == [
        'Nothing in it is new to your party: you already carry everything useful it holds.']
    useful = SimpleNamespace(mode='explore', party=party, caches={'c': d.Cache(revealed=True, item='shield')})
    assert player_notes(None, before, useful) == []
