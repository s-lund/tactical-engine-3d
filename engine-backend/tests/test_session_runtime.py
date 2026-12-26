"""Independent tabs, stale HTTP intents and replay-safe animation settlement."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from persist import JsonStore, set_store


@pytest.fixture
def client(tmp_path):
    import main
    set_store(JsonStore(tmp_path))
    with TestClient(main.app) as client:
        yield client
    set_store(None)


class Tab:
    def __init__(self, client, session_id=None):
        self.client = client
        self.session_id = session_id or str(uuid4())
        self.read()

    def read(self):
        response = self.client.get('/game/state', headers={'X-Game-Session': self.session_id})
        assert response.status_code == 200, response.text
        self.revision = response.headers['x-state-revision']
        self.incarnation = response.headers['x-game-incarnation']
        return response.json()

    def headers(self):
        return {'X-Game-Session': self.session_id, 'X-Game-Incarnation': self.incarnation,
                'If-Match': self.revision, 'X-Request-Id': str(uuid4())}

    def post(self, path, body=None):
        response = self.client.post(path, json=body, headers=self.headers())
        self.revision = response.headers['x-state-revision']
        return response

    def action(self, action, **extra):
        response = self.post('/game/action', {'action': action, **extra})
        assert response.status_code == 200, response.text
        return response.json()

    def until_turn(self, unit_id):
        from turn_helpers import until_turn
        def act(**action):
            state = self.read()
            extra = {}
            if action['type'] in {'settle_move', 'settle_combat'}:
                extra = dict(playback_id=state['playback']['id'], playback_epoch=state['playback_epoch'])
            self.action(action, **extra)
        until_turn(self.read, act, unit_id)


def test_storage_failure_is_actionable_and_preserves_live_state(client, monkeypatch):
    from persist import get_store
    tab = Tab(client)
    assert tab.post('/game/init?adventure=drowned_mill').status_code == 200
    before = tab.read()
    def unavailable(*args, **kwargs):
        raise OSError('Simulated full disk')
    monkeypatch.setattr(get_store(), '_replace_json', unavailable)
    response = tab.post('/characters', {'name': 'Storage check', 'species_id': 'human',
                                      'background_id': 'soldier', 'class_id': 'fighter'})
    assert response.status_code == 503
    assert 'retry' in response.json()['detail'].lower()
    assert tab.read() == before


def test_character_preview_does_not_invalidate_live_game_revision(client):
    tab = Tab(client)
    tab.post('/game/init')
    before = tab.read()
    response = tab.post('/characters/preview', {'name': 'Preview', 'species_id': 'human',
                        'background_id': 'soldier', 'class_id': 'fighter'})
    assert response.status_code == 200, response.text
    assert tab.read() == before


def test_tabs_and_refresh_do_not_replace_each_other(client):
    first, second = Tab(client), Tab(client)
    assert first.post('/game/init?adventure=drowned_mill').status_code == 200
    first.action({'type': 'world', 'action_id': 'travel:loc.loft'})
    assert second.post('/game/init?adventure=hollowbeck').status_code == 200
    assert first.read()['world']['location_id'] == 'loc.loft'
    assert second.read()['scenario_id'] == 'hollowbeck'
    refreshed = Tab(client, first.session_id)
    assert refreshed.read() == first.read()


def test_new_process_resumes_checkpoint_not_live_arena(client):
    import main
    from session_runtime import SessionMiddleware
    tab = Tab(client)
    hero = tab.post('/characters', {'name': 'Restart hero', 'species_id': 'human',
        'background_id': 'soldier', 'class_id': 'fighter'}).json()
    party = tab.post('/parties', {'name': 'Restart party', 'character_ids': [hero['id']]}).json()
    response = tab.post(f"/parties/{party['id']}/adventures", {
        'scenario_id': 'drowned_mill', 'revision': party['revision']})
    assert response.status_code == 200, response.text
    checkpoint = response.json()
    combat = tab.action({'type': 'world', 'action_id': 'travel:loc.grain_store'})
    assert combat['mode'] == 'combat'
    assert Tab(client, tab.session_id).read() == combat  # Reload keeps the live arena.
    old_headers = tab.headers()
    # A fresh registry models a new process; the durable store is retained.
    with TestClient(SessionMiddleware(main.app)) as restarted:
        fresh = Tab(restarted, tab.session_id)
        assert fresh.read()['scenario_id'] is None
        assert restarted.post('/game/action', json={'action': {'type': 'end_turn'}},
                              headers=old_headers).status_code == 409
        loaded = fresh.post(f"/saves/{checkpoint['save_id']}/load")
        assert loaded.status_code == 200, loaded.text
        assert loaded.json()['mode'] == 'explore'
        assert loaded.json()['world']['location_id'] == checkpoint['world']['location_id']


def test_stale_intent_and_changed_retry_body_cannot_mutate(client):
    tab = Tab(client)
    assert tab.post('/game/init').status_code == 200
    headers = tab.headers()
    body = {'action': {'type': 'select', 'unit_id': 'fighter-1'}}
    original = client.post('/game/action', json=body, headers=headers)
    assert original.status_code == 200
    retry = client.post('/game/action', json=body, headers=headers)
    assert retry.json() == original.json()
    before = tab.read()
    changed = {'action': {'type': 'end_turn'}}
    assert client.post('/game/action', json=changed, headers=headers).status_code == 409
    headers['X-Request-Id'] = str(uuid4())
    assert client.post('/game/action', json=changed, headers=headers).status_code == 409
    assert tab.read() == before


def test_duplicate_settlement_does_not_settle_next_walk(client, monkeypatch):
    import random
    from game import GameSession
    original_init = GameSession.__init__
    # Transport settlement needs a living walker; enemy initiative is irrelevant.
    monkeypatch.setattr(GameSession, '__init__',
        lambda self, rng=None: original_init(self, random.Random(7)))
    tab = Tab(client)
    tab.post('/game/init')
    tab.action({'type': 'confirm_deployment'})
    tab.until_turn('fighter-1')
    state = tab.action({'type': 'select', 'unit_id': 'fighter-1'})
    # Disengage so an enemy that Dashed into melee cannot interleave an OA before the walk.
    state = tab.action({'type': 'disengage', 'unit_id': 'fighter-1'})
    # Pick the shortest actual walked route (not Manhattan distance, which can detour around foes).
    best_route = min(
        state['reachable_routes'].values(),
        key=lambda route: (route['cost'], len(route['path']), route['path'][-1]['x'], route['path'][-1]['y']),
    )
    target = best_route['path'][-1]
    state = tab.action({'type': 'move', 'unit_id': 'fighter-1', 'target': target})
    assert Tab(client, tab.session_id).read() == state  # Reload during pending movement.
    headers = tab.headers()
    body = {'action': {'type': 'settle_move'}, 'playback_id': state['playback']['id'], 'playback_epoch': state['playback_epoch']}
    settled = client.post('/game/action', json=body, headers=headers)
    assert settled.status_code == 200, settled.text
    state = tab.read()
    state = tab.action({'type': 'move', 'unit_id': 'fighter-1', 'target': state['reachable_tiles'][0]})
    next_id = state['playback']['id']
    headers['X-Request-Id'] = str(uuid4())
    assert client.post('/game/action', json=body, headers=headers).status_code == 200
    assert tab.read()['playback']['id'] == next_id
    assert tab.post('/game/action', body).status_code == 409
    assert tab.read()['playback']['id'] == next_id


def test_incarnation_rejects_old_process_actions(client):
    tab = Tab(client)
    before = tab.read()
    headers = tab.headers()
    headers['X-Game-Incarnation'] = str(uuid4())
    response = client.post('/game/init', headers=headers)
    assert response.status_code == 409
    assert 'checkpoint' in response.json()['detail']
    assert tab.read() == before


def test_duplicate_end_turn_never_advances_twice_and_refresh_keeps_order(client):
    tab = Tab(client)
    tab.post('/game/init')
    tab.action({'type': 'confirm_deployment'})
    tab.until_turn('fighter-1')
    before = tab.read()
    headers = tab.headers()
    body = {'action': {'type': 'end_turn'}}
    first = client.post('/game/action', json=body, headers=headers)
    assert first.status_code == 200, first.text
    after = tab.read()
    repeated = client.post('/game/action', json=body, headers=headers)
    assert repeated.status_code == 200
    assert tab.read() == after
    assert after['initiative_order'] == before['initiative_order']
    assert Tab(client, tab.session_id).read() == after


def test_failed_initialization_restores_previous_arena(client, monkeypatch):
    tab = Tab(client)
    tab.post('/game/init?adventure=drowned_mill')
    before = tab.read()
    import main
    def broken(*args, **kwargs):
        main.current_runtime().world_session = None
        raise ValueError('broken setup')
    monkeypatch.setattr(main, 'load_adventure', broken)
    with pytest.raises(ValueError, match='broken setup'):
        tab.post('/game/init?adventure=hollowbeck')
    assert tab.read() == before
