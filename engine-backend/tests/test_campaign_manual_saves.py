"""Named saves preserve encounter state, RNG, immutable originals and ownership.

Exercises existing SRD 5.2 combat/resource consumers; see repository NOTICE.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys

from test_campaign_api import (client, start, current, intent, travel, accept, execute,
                               combat_action, ready_turn)
from test_session_runtime import Tab
from persist import get_store
from campaign_manual_saves import ManualStore
from adventure.campaign_store import CampaignStore


def save(tab, name='Before the fight'):
    view = current(tab)
    response = tab.post(f"/campaigns/{view['id']}/saves", {'name': name, 'revision': view['revision']})
    assert response.status_code == 200, response.text
    return response.json()


def load(tab, saved):
    response = tab.post(f"/campaign-saves/{saved['id']}/load", {})
    assert response.status_code == 200, response.text
    return response.json()


def arena(view):
    result = deepcopy(view['combat'])
    if result:
        for key in ('playback_epoch', 'state_revision', 'session_instance', 'saved_party_id'):
            result.pop(key, None)
    return result


def test_named_exploration_save_survives_autosaves_and_branches(client):
    tab = Tab(client)
    before = start(tab)
    saved = save(tab, 'Harbor & supplies')
    original = ManualStore(get_store().root).get(saved['id'])
    travel(tab, 'temple')
    later = CampaignStore(get_store().root).get(before['id'])
    loaded = load(tab, saved)
    assert loaded['id'] != before['id']
    assert loaded['party_id'] != before['party_id']
    assert loaded['view'] == before['view']
    assert loaded['party'] == before['party']
    assert CampaignStore(get_store().root).get(before['id']) == later
    assert ManualStore(get_store().root).get(saved['id']) == original
    assert client.get('/campaign-saves').json()[0]['name'] == 'Harbor & supplies'
    assert load(tab, saved)['id'] != loaded['id']


def test_combat_save_reconstructs_rng_playback_and_continuation(client):
    tab = Tab(client)
    start(tab)
    accept(tab)
    execute(tab, 'attack', confirmed=True)
    ready_turn(tab)
    before = current(tab)
    saved = save(tab)
    original = ManualStore(get_store().root).get(saved['id'])
    # Replay after a fresh Python process starts: no arena/closures survive.
    code = """
import json, sys
from pathlib import Path
from campaign_api import dispatch
from campaign_manual_saves import load
from adventure.campaign_store import CampaignStore
from campaign_player import project
root = Path(sys.argv[1])
session = load(sys.argv[2], root, CampaignStore(root), dispatch)
print(json.dumps(project(session).model_dump(mode='json')))
"""
    result = subprocess.run([sys.executable, '-c', code, str(get_store().root), saved['id']],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        env={**os.environ, 'PYTHONHASHSEED': '714'}, timeout=60)
    assert result.returncode == 0, result.stderr
    restarted = json.loads(result.stdout)
    assert arena(restarted) == arena(before)
    assert restarted['party'] == before['party']
    assert restarted['view'] == before['view']
    # Same next action from the original and loaded saves produces the same rolls.
    original_next = combat_action(tab, {'type': 'end_turn'})
    loaded = load(tab, saved)
    assert arena(loaded) == arena(before)
    assert loaded['combat']['playback_epoch'] != before['combat']['playback_epoch']
    assert arena(combat_action(tab, {'type': 'end_turn'})) == arena(original_next)
    second = save(tab, 'Next turn')
    at_second = current(tab)
    assert arena(load(tab, second)) == arena(at_second)
    assert ManualStore(get_store().root).get(saved['id']) == original


def test_save_during_deployment_and_pending_move(client):
    tab = Tab(client)
    start(tab); accept(tab)
    before = execute(tab, 'attack', confirmed=True)
    saved = save(tab, 'Formation')
    assert arena(load(tab, saved)) == arena(before)
    decision = combat_action(tab, {'type': 'confirm_deployment'})
    assert decision['combat']['pending_decision']
    decision_save = save(tab, 'Alert decision')
    assert arena(load(tab, decision_save)) == arena(decision)
    ready_turn(tab)
    view = current(tab)['combat']
    hero = next(u for u in view['units'] if u['id'] == view['active_unit_id'])
    selected = combat_action(tab, {'type': 'select', 'unit_id': hero['id']})
    target = selected['combat']['reachable_tiles'][0]
    moved = combat_action(tab, {'type': 'move', 'unit_id': hero['id'], 'target': target})
    saved = save(tab, 'Walking')
    restored = load(tab, saved)
    assert arena(restored) == arena(moved)
    settled = combat_action(tab, {'type': 'settle_move'})
    assert settled['combat']['playback'] != restored['combat']['playback']


def test_invalid_names_stale_saves_and_damaged_replay_preserve_current(client):
    tab = Tab(client); before = start(tab)
    path = f"/campaigns/{before['id']}/saves"
    for name in (' ', 'x' * 81, 'bad\nname'):
        assert tab.post(path, {'name': name, 'revision': before['revision']}).status_code == 422
    assert tab.post(path, {'name': 'Stale', 'revision': before['revision'] + 1}).status_code == 409
    saved = save(tab)
    import sqlite3
    store = ManualStore(get_store().root)
    data = store.get(saved['id']).model_dump(mode='json')
    data['digest'] = '0' * 64
    with sqlite3.connect(store.path) as db:
        db.execute('UPDATE saves SET payload=? WHERE id=?', (json.dumps(data), saved['id']))
    count = len(client.get('/campaigns').json())
    response = tab.post(f"/campaign-saves/{saved['id']}/load", {})
    assert response.status_code == 400
    assert current(tab)['id'] == before['id']
    assert len(client.get('/campaigns').json()) == count


def test_repeated_name_creates_distinct_saves(client):
    tab = Tab(client); start(tab)
    first = save(tab, 'Checkpoint')
    second = save(tab, 'Checkpoint')
    assert first['id'] != second['id']
    assert len(client.get('/campaign-saves').json()) == 2


def test_pending_exploration_choice_survives_save_and_can_resolve(client, monkeypatch):
    import random
    import campaign_player
    from srd.character import unit_from_character
    from test_campaign_api import party
    tab = Tab(client)
    saved = get_store().get_party(party(tab)['id'])
    fighter = next(r for r in saved.members if r.class_id == 'fighter')
    fighter.class_level, fighter.xp = 2, 300  # Boundary fixture, not earned progression.
    saved.combatants = {r.id: unit_from_character(r, (0, 0), 'N', unit_id=r.id) for r in saved.members}
    get_store().put_party(saved)
    create = campaign_player.PlayerCampaignSession.create.__func__
    monkeypatch.setattr(campaign_player.PlayerCampaignSession, 'create', classmethod(
        lambda cls, *args, **kwargs: create(cls, *args, rng=random.Random(1), **kwargs)))
    start(tab, saved.model_dump(mode='json')); accept(tab)
    execute(tab, 'agree'); travel(tab, 'tower'); travel(tab, 'lower')
    before = execute(tab, 'investigate', hero=fighter.id)
    assert before['view']['pending_check']
    manual = save(tab, 'A difficult check')
    restored = load(tab, manual)
    assert restored['view'] == before['view']
    result = intent(tab, {'type': 'decide_check', 'decision': restored['view']['pending_check']['id'], 'option': 'skip'})
    assert result['view']['pending_check'] is None


def test_engine_change_preserves_incompatible_combat_save(client, monkeypatch):
    tab = Tab(client); start(tab); accept(tab); execute(tab, 'attack', confirmed=True)
    saved = save(tab)
    before = current(tab)
    monkeypatch.setattr('campaign_manual_saves.engine_fingerprint', lambda: '0' * 64)
    response = tab.post(f"/campaign-saves/{saved['id']}/load", {})
    assert response.status_code == 400
    assert 'engine version' in response.json()['detail']
    assert current(tab)['id'] == before['id']
    assert arena(current(tab)) == arena(before)
