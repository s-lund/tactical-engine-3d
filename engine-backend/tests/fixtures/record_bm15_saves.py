"""Record genuine BM15-engine undercastle@2 saves for the BM17 upgrade tests.

Run ONLY from a checkout whose engine equals BM15 (`4bcc54f`; BM16 `5be6bd2`
changed no engine, visualizer or content file):

    uv run --project engine-backend --locked python engine-backend/tests/fixtures/record_bm15_saves.py

It drives the public REST API through FastAPI's TestClient with a fresh
temporary store and copies the rows exactly as that engine stored them into
bm15_saves.json. Never edit the output by hand.

Everything is a real intent except one labelled SYNTHETIC step: the ossuary
fight's outcome is seeded (as in the BM14 preview), because the fight is not
the subject of these saves. The statue, light, shop and pens are real.
SRD 5.2 consumers are reused; see NOTICE.
"""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / 'engine-backend'), str(HERE.parent)]

from fastapi.testclient import TestClient  # noqa: E402

from persist import JsonStore, set_store  # noqa: E402
from session_runtime import SessionMiddleware  # noqa: E402
from test_session_runtime import Tab  # noqa: E402

STATUE = 'trap.bmu.statue'


def current(tab):
    response = tab.client.get('/campaigns/active', headers={'X-Game-Session': tab.session_id})
    assert response.status_code == 200, response.text
    tab.revision = response.headers['x-state-revision']
    return response.json()


def send(tab, intent):
    view = current(tab)
    response = tab.post(f"/campaigns/{view['id']}/intent", {'revision': view['revision'], 'intent': intent})
    assert response.status_code == 200, response.text
    return response.json()


def go(tab, destination, **extra):
    route = next(e['id'] for e in current(tab)['view']['exits'] if e['destination'] == destination)
    return send(tab, {'type': 'travel', 'route': route, **extra})


def do(tab, action, **extra):
    return send(tab, {'type': 'execute', 'action': action, **extra})


def talk(tab, actor):
    return send(tab, {'type': 'talk', 'actor': actor})


def start(tab):
    contract = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    ids = []
    for member in contract['members']:
        response = tab.post('/characters', member['draft'])
        assert response.status_code == 200, response.text
        ids.append(response.json()['id'])
    response = tab.post('/parties', {'name': 'BM15 statue party', 'character_ids': ids})
    assert response.status_code == 200, response.text
    saved = response.json()
    response = tab.post('/campaigns', {'party_id': saved['id'], 'party_revision': saved['revision']})
    assert response.status_code == 200, response.text
    return response.json()


def hero(view, class_id):
    return next(p['record']['id'] for p in view['party'] if p['record']['class_id'] == class_id)


def admit_and_equip(tab):
    """Partial survey, recommendation, Dax spikes, admission."""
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
    view = go(tab, 'loc.bmu.dax')
    talk(tab, 'actor.bmu.wenna')
    offer = next(o['id'] for o in current(tab)['view']['shop']['offers'] if o['id'].startswith('iron_spikes'))
    send(tab, {'type': 'buy', 'shop': 'shop.bmu.dax', 'offer': offer, 'hero': hero(view, 'fighter')})
    go(tab, 'loc.bm.harbor')
    go(tab, 'loc.bmu.gate')
    talk(tab, 'actor.bmu.ilvaren')
    do(tab, 'action.bmu.accept_commission')


def light(tab):
    view = current(tab)
    carrier = next(p for p in view['party'] if p['record']['class_id'] == 'sorcerer')
    key = carrier['record']['id']
    pack = next(i['id'] for i in carrier['record']['carried'] if i['id'].endswith('_pack'))
    send(tab, {'type': 'light', 'operation': 'unpack', 'hero': key, 'item': pack})
    send(tab, {'type': 'equip', 'hero': key, 'slot': 'main_hand', 'item': 'torch'})
    send(tab, {'type': 'light', 'operation': 'ignite', 'hero': key, 'item': 'torch'})


def to_gallery(tab):
    start(tab)
    admit_and_equip(tab)
    go(tab, 'loc.bmu.stair')
    light(tab)
    go(tab, 'loc.bmu.ossuary')
    # SYNTHETIC: seed the ossuary outcome only; the next intent commits it.
    import gc
    middleware = next(o for o in gc.get_objects() if isinstance(o, SessionMiddleware))
    session = middleware.sessions[tab.session_id].campaign_session
    session._work.state.encounters['encounter.bmu.ossuary'] = 'combat'
    return go(tab, 'loc.bmu.gallery')


def statue(root, record_id):
    with sqlite3.connect(Path(root) / 'campaigns.sqlite3') as db:
        payload = json.loads(db.execute('SELECT payload FROM campaigns WHERE id=?', (record_id,)).fetchone()[0])
    return payload['snapshot']['state']['traps'][STATUE]


def row(root, record_id):
    with sqlite3.connect(Path(root) / 'campaigns.sqlite3') as db:
        return db.execute('SELECT payload FROM campaigns WHERE id=?', (record_id,)).fetchone()[0]


def manual(root, save_id):
    with sqlite3.connect(Path(root) / 'campaign_manual_saves.sqlite3') as db:
        return db.execute('SELECT payload FROM saves WHERE id=?', (save_id,)).fetchone()[0]


def save(tab, name):
    view = current(tab)
    response = tab.post(f"/campaigns/{view['id']}/saves", {'name': name, 'revision': view['revision']})
    assert response.status_code == 200, response.text
    return response.json()['id']


def record():
    import main
    campaigns, saves = {}, {}
    notes = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:  # Windows keeps SQLite handles
        set_store(JsonStore(Path(tmp)))
        with TestClient(main.app) as client:
            # A: glyph found, plate not found, statue armed, party in the gallery.
            for attempt in range(12):
                tab = Tab(client)
                view = to_gallery(tab)
                do(tab, 'action.bmu.search_gallery')
                trap = statue(tmp, view['id'])
                if trap['found'] == ['glyph']:
                    campaigns['gallery_glyph_found'] = row(tmp, view['id'])
                    notes['gallery_glyph_found'] = f'party {attempt + 1}: one gallery search found the glyph only'
                    break
            else:
                raise SystemExit('No glyph-only search in 12 parties')
            # B: the BM15 dead end: an unsearched crossing strands the party in the study.
            for attempt in range(12):
                tab = Tab(client)
                view = to_gallery(tab)
                go(tab, 'loc.bmu.study')
                assert statue(tmp, view['id'])['triggers'] == 1
                view = current(tab)
                if view['view']['mode'] == 'explore':  # a survivor; a total defeat is retried
                    notes['study_stranded'] = f'party {attempt + 1}: first crossing left a survivor'
                    break
            else:
                raise SystemExit('Every crossing defeated the party')
            campaigns['study_stranded'] = row(tmp, view['id'])
            saves['study_stranded'] = manual(tmp, save(tab, 'BM15 stranded in the study'))
            # D: a separate party begins the pens fight from the ossuary: interrupted combat on disk,
            # plus a manual save taken during that combat (engine-bound replay).
            tab = Tab(client)
            to_gallery(tab)
            go(tab, 'loc.bmu.ossuary')
            view = go(tab, 'loc.bmu.pens')
            attack = next(a['id'] for a in view['view']['actions'] if a['id'] == 'action.bmu.attack_pens')
            view = do(tab, attack, confirmed=True)
            assert view['view']['mode'] == 'combat'
            campaigns['pens_interrupted_combat'] = row(tmp, view['id'])
            saves['pens_combat'] = manual(tmp, save(tab, 'BM15 pens fight'))
            # C: glyph and plate found, the plate wedged; party safe in the study.
            for attempt in range(12):
                tab = Tab(client)
                view = to_gallery(tab)
                for _ in range(6):
                    if 'plate' in statue(tmp, view['id'])['found']:
                        break
                    do(tab, 'action.bmu.search_gallery')
                if 'plate' in statue(tmp, view['id'])['found']:
                    notes['statue_wedged'] = f'party {attempt + 1}: plate found, then wedged'
                    break
            else:
                raise SystemExit('No plate found')
            do(tab, 'action.bmu.wedge')
            view = go(tab, 'loc.bmu.study')
            trap = statue(tmp, view['id'])
            assert trap['status'] == 'disarmed' and trap['triggers'] == 0
            campaigns['statue_wedged'] = row(tmp, view['id'])
            saves['statue_wedged'] = manual(tmp, save(tab, 'BM15 statue wedged'))
        set_store(None)
    commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True,
                            text=True, check=True).stdout.strip()
    return {'engine_commit': commit,
            'note': ('Genuine stored payloads written by the BM15 engine (engine files identical to 4bcc54f) '
                     'through the public REST API; never edit by hand. SYNTHETIC setup: the ossuary outcome '
                     'is seeded; statue, light, shop and pens are real intents. Recorder: record_bm15_saves.py.'),
            'setup': notes, 'campaigns': campaigns, 'manual_saves': saves}


if __name__ == '__main__':
    out = HERE / 'bm15_saves.json'
    out.write_text(json.dumps(record(), indent=1) + '\n', encoding='utf-8')
    print(f'wrote {out}')
