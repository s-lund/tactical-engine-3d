"""One disposable game process for the TKT-130 restart comparisons.

`test_campaign_combat_restart.py` starts this file as a separate Python process. It
serves the real app on a disposable `ENGINE_DATA_DIR`, plays a fixed policy that
reads nothing but the public view, prints a JSON trace, and leaves through
`os._exit` so nothing is flushed, closed or settled on the way out.

Usage: `python combat_restart_worker.py <root> <commands.json> <result.json>`. Each
command names a `Worker` method; its return value is one entry of the result list.
"""
from __future__ import annotations

from contextlib import closing
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sqlite3
import sys
from uuid import UUID

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

SEED = 130
VOLATILE = ('playback_epoch', 'state_revision', 'session_instance', 'saved_party_id')


def is_uuid(value):
    try:
        return isinstance(value, str) and len(value) == 36 and bool(UUID(value))
    except ValueError:
        return False


def normal(value, names):
    """Replace runtime UUIDs by order of appearance: two processes never mint the same ones."""
    if isinstance(value, dict):
        return {normal(k, names): normal(v, names) for k, v in value.items()}
    if isinstance(value, list):
        return [normal(v, names) for v in value]
    if is_uuid(value):
        return names.setdefault(value, f'id-{len(names)}')
    return value


def comparable(view):
    """Everything a player can observe, minus identity that must differ between processes."""
    combat = deepcopy(view['combat'])
    for key in VOLATILE:
        (combat or {}).pop(key, None)
    return normal({'combat': combat, 'party': view['party'], 'view': view['view'],
                   'revision': view['revision'], 'arcs': view.get('regional_arcs')}, {})


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def facts(view):
    """The numbers a duplicated recovery would change."""
    combat = view['combat']
    return {
        'revision': view['revision'],
        'hp': {u['name']: u['hp'] for u in combat['units']} if combat else None,
        'slots': {u['name']: [u[f'spell_slots_{n}'] for n in range(1, 5)] for u in combat['units']
                  if u['spell_slots_1_max']} if combat else None,
        'xp': [row['record']['xp'] for row in view['party']],
        'gold': view['view']['currency_gp'],
        'round': combat['round_number'] if combat else None,
        'playback': (combat['playback'] or {}).get('kind') if combat else None,
        'decision': bool(combat and combat['pending_decision']),
    }


def distance(a, b):
    return max(abs(a['x'] - b['x']), abs(a['y'] - b['y']))


def policy(view):
    """The next legal action, chosen only from the public view so every process agrees."""
    combat = view['combat']
    if combat['deployment_pending']:
        return {'type': 'confirm_deployment'}
    if combat['playback']:
        return {'type': 'settle_move' if combat['playback']['kind'] == 'move' else 'settle_combat'}
    if combat['pending_decision']:
        decision = combat['pending_decision']
        return {'type': 'decide', 'decision_id': decision['id'], 'option_id': decision['options'][0]['id']}
    if combat['initiative_ties']:
        return {'type': 'initiative_order', 'unit_ids': combat['initiative_ties'][0]}
    hero = next((u for u in combat['units'] if u['id'] == combat['active_unit_id']), None)
    if not hero or hero['controller'] != 'player' or hero['hp'] <= 0:
        return {'type': 'end_turn'}
    if combat['selected_unit_id'] != hero['id']:
        return {'type': 'select', 'unit_id': hero['id']}
    foes = [u for u in combat['units'] if u['controller'] == 'ai' and u['hp'] > 0]
    if hero['action_available'] and foes:
        nearest = min(foes, key=lambda u: (distance(u['position'], hero['position']), u['id']))
        offered = {a['id'] for a in combat['combat_actions'] if a['enabled']}
        spell = next((name for name in ('magic_missile', 'guiding_bolt') if name in offered), None)
        if spell and hero['spell_slots_1'] and distance(nearest['position'], hero['position']) <= 20:
            return {'type': 'cast', 'unit_id': hero['id'], 'ability_id': spell, 'target_id': nearest['id']}
        if combat['attackable_unit_ids']:
            target = combat['attackable_unit_ids'][0]
            return {'type': 'attack', 'unit_id': hero['id'],
                    'target_id': target['unit_id']}
        steps = [t for t in combat['reachable_tiles'] if distance(t, nearest['position'])
                 < distance(hero['position'], nearest['position'])]
        if steps:
            step = min(steps, key=lambda t: (distance(t, nearest['position']), t['x'], t['y']))
            return {'type': 'move', 'unit_id': hero['id'], 'target': step}
    return {'type': 'end_turn'}


PARTY = [('h1', 'Ada', 'fighter', 'champion', 'soldier'), ('h2', 'Ember', 'wizard', 'evoker', 'sage'),
         ('h3', 'Dawn', 'cleric', 'life_domain', 'acolyte'), ('h4', 'Shade', 'rogue', 'thief', 'criminal')]
REGIONAL_ROUTE = [
    ('hub', 'enter_smoking_bay', {'slice': 'slice1'}),
    ('smoking_bay', 'travel_to', {'destination': 'loc.bmsb.neptar_grotto'}),
    ('smoking_bay', 'attend_neptar_funeral', {'pledge_vengeance': True}),
    ('smoking_bay', 'travel_to', {'destination': 'loc.bmsb.maelstrom_0909'}),
]
MAELSTROM = 'encounter.bmsb.0909_maelstrom'


class Worker:
    def __init__(self, root):
        # The full Maelstrom outlasts a test. Every process meets the same smaller guard, so
        # launch, replay and settlement still run the shipped code to a genuine victory.
        import campaign_arcs_smoking_bay as bay
        bay.ENCOUNTER_SPECS[MAELSTROM]['enemies'] = [('shark_1', 'Hunter Shark', 'hunter_shark')]
        self.http = None
        self.open(root)

    def open(self, root):
        """Serve one data folder. A new folder gets new sessions, like a new installation."""
        from fastapi.testclient import TestClient
        import main
        from persist import JsonStore, set_store
        from session_runtime import SessionMiddleware
        from test_session_runtime import Tab
        self.root = Path(root)
        set_store(JsonStore(self.root))
        self.http = TestClient(SessionMiddleware(main.app))
        self.Tab, self.tab, self.last = Tab, Tab(self.http), None

    def _view(self, response, status=200):
        assert response.status_code == status, (response.status_code, response.text[:2000])
        self.last = response.json()
        return self.last

    def _send(self, action, **ack):
        body = {'revision': self.last['revision'], 'action': action, **ack}
        if action['type'].startswith('settle'):
            combat = self.last['combat']
            body = {'playback_id': combat['playback']['id'], 'playback_epoch': combat['playback_epoch'], **body}
        return body, self.tab.post(f"/campaigns/{self.last['id']}/combat", body)

    def _row(self, cid):
        return next(row for row in self.http.get('/campaigns').json() if row['id'] == cid)

    def seed(self, kind, launch=True):
        """Reach the fight with a fixed seed over HTTP, keeping one manual save outside combat.

        `launch=False` stops at the threshold with autosaving still off, for the browser check.
        """
        from test_campaign_api import accept, execute
        from test_campaign_replay_compat import _make_leveled_campaign, _send_regional_http
        from test_campaign_regional_combat_api import _make_l8_smoking_bay_campaign
        if kind == 'district':
            session, _ = _make_leveled_campaign(
                self.root, level=3, xp=900, gp=100, party_name='Restart party', seed=SEED, specs=PARTY,
                hp_by_class={'fighter': 28, 'wizard': 17, 'cleric': 21, 'rogue': 21})
        else:
            session, _ = _make_l8_smoking_bay_campaign(self.root, seed=SEED)
        cid = session.instance_id
        self._view(self.tab.post(f'/campaigns/{cid}/resume', {}))
        if kind == 'district':
            self.last = accept(self.tab, view=self.last)
        else:
            for arc, method, params in REGIONAL_ROUTE:
                self.last = _send_regional_http(self.tab, arc, method, params).json()
        before = self.last
        if not launch:
            return {'cid': cid}
        self.toggle(True)
        saved = self.save('Before the fight')
        if kind == 'district':
            self.last = execute(self.tab, 'attack', confirmed=True, view=self.last)
        else:
            self.last = _send_regional_http(
                self.tab, 'smoking_bay', 'start_tactical_combat', {'encounter_id': MAELSTROM}).json()
        return {'cid': cid, 'save': saved, 'before': comparable(before), 'state': self.state()}

    def copy(self, to):
        shutil.copytree(self.root, to)

    def save(self, name):
        response = self.tab.post(f"/campaigns/{self.last['id']}/saves", {'name': name, 'revision': self.last['revision']})
        assert response.status_code == 200, response.text
        return response.json()['id']

    def toggle(self, enabled, cid=None):
        response = self.http.put(f"/campaigns/{cid or self.last['id']}/live-combat-autosave",
                                 json={'enabled': enabled}, headers=self.tab.headers())
        self.tab.revision = response.headers['x-state-revision']
        assert response.status_code == 200, response.text
        return response.json()['live_combat_autosave']

    def state(self):
        combat = self.last['combat'] or {}
        return {'digest': digest(comparable(self.last)), 'facts': facts(self.last), 'full': comparable(self.last),
                'epoch': combat.get('playback_epoch'), 'playback_id': (combat.get('playback') or {}).get('id')}

    def play(self, steps=400, until=None):
        """Play the policy; every entry is the state after one accepted action."""
        def reached():
            units = self.last['combat']['units']
            if until == 'spent':
                return sum(map(sum, facts(self.last)['slots'].values())) < slots
            return until == 'won' and not any(u['controller'] == 'ai' and u['hp'] > 0 for u in units)
        slots, trace = sum(map(sum, facts(self.last)['slots'].values())), []
        while self.last['combat'] and len(trace) < steps and not reached():
            action = policy(self.last)
            _, response = self._send(action)
            self._view(response)
            trace.append({'action': action['type'], **self.state()})
        return trace

    def rows(self, cid):
        row = self._row(cid)
        return {'autosave': row['live_combat_autosave'], 'options': {o['kind']: o for o in row['recovery_options']}}

    def resume(self, cid, how='live_checkpoint', option=None, status=200):
        """Continue `cid` in a new browser tab, as a player does after a restart."""
        body = {}
        if how != 'default':
            option = option or self.rows(cid)['options'][how]
            body = {'recovery': how, 'revision': option['revision']}
            if how == 'live_checkpoint':
                body['checkpoint_id'] = option['checkpoint_id']
        self.tab = self.Tab(self.http)
        response = self.tab.post(f'/campaigns/{cid}/resume', body)
        if status != 200:
            assert response.status_code == status, (response.status_code, response.text)
            return {'detail': response.json()['detail']}
        self._view(response)
        return self.state()

    def stale_ack(self, epoch, playback_id):
        """An animation acknowledgment sent by the page that was open before the restart."""
        _, response = self._send(policy(self.last), playback_id=playback_id, playback_epoch=epoch)
        return response.status_code

    def repeat_ack(self):
        """Acknowledge one animation, then send the identical body again."""
        body, response = self._send(policy(self.last))
        self._view(response)
        again = self.tab.post(f"/campaigns/{self.last['id']}/combat", body)
        self.last = self.http.get('/campaigns/active', headers={'X-Game-Session': self.tab.session_id}).json()
        return {'status': again.status_code, **self.state()}

    def fail_write(self):
        """The disk refuses the next commit; the request must fail without moving the fight."""
        from adventure.campaign_store import CampaignStore
        real, before = CampaignStore._commit, self.state()

        def refuse(store, connection):
            raise OSError('disk full')
        CampaignStore._commit = refuse
        try:
            # The server re-raises unexpected faults to the test client, or answers with an error.
            try:
                status = self._send(policy(self.last))[1].status_code
            except OSError:
                status = 500
        finally:
            CampaignStore._commit = real
        self.tab.read()
        self.last = self.http.get('/campaigns/active', headers={'X-Game-Session': self.tab.session_id}).json()
        return {'status': status, 'unchanged': self.state()['digest'] == before['digest']}

    def die(self, when):
        """Lose power inside the next durable commit: just before it, or before anyone hears of it."""
        from adventure.campaign_store import CampaignStore

        def lost(store, connection):
            if when == 'after':
                connection.commit()
            os._exit(DIED)
        CampaignStore._commit = lost
        self._send(policy(self.last))
        raise AssertionError('The action committed nothing')

    def source(self, cid):
        """Digests of the manual-save file and of every durable row owned by one campaign."""
        with closing(sqlite3.connect(self.root / 'campaigns.sqlite3')) as connection:
            rows = [line for line in connection.iterdump() if cid in line]
        manual = self.root / 'campaign_manual_saves.sqlite3'
        return {'rows': digest(rows), 'manual_saves': hashlib.sha256(manual.read_bytes()).hexdigest()}

    def other_build(self):
        import campaign_manual_saves as manual
        manual.engine_fingerprint = lambda: 'f' * 64

    def load(self, save_id, status=200):
        self.tab = self.Tab(self.http)
        response = self.tab.post(f'/campaign-saves/{save_id}/load')
        if status != 200:
            assert response.status_code == status, (response.status_code, response.text)
            return {'detail': response.json()['detail']}
        self._view(response)
        return {'id': self.last['id'], **self.state()}


DIED = 23


def main(root, commands, result):
    worker, done = Worker(root), []
    target = Path(result)
    for name, kwargs in json.loads(Path(commands).read_text(encoding='utf-8')):
        # Written first: a process that dies mid-commit leaves everything it had observed.
        target.write_text(json.dumps(done), encoding='utf-8')
        done.append(getattr(worker, name)(**kwargs))
    target.write_text(json.dumps(done), encoding='utf-8')
    os._exit(0)


if __name__ == '__main__':
    main(*sys.argv[1:])
