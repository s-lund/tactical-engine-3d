"""BM08 API ownership, filtering and replay evidence; real UI journeys separate.

Reuses repository SRD 5.2 character/combat consumers; see NOTICE.
"""
from copy import deepcopy
import json
import random
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from adventure.campaign_store import CampaignStore
from campaign_packages import package
from persist import JsonStore, get_store, set_store
from session_runtime import SessionMiddleware
from test_session_runtime import Tab

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def client(tmp_path):
    import main
    set_store(JsonStore(tmp_path))
    with TestClient(main.app) as result:
        yield result
    set_store(None)


def party(tab):
    contract = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    ids = []
    for member in contract['members']:
        response = tab.post('/characters', member['draft'])
        assert response.status_code == 200, response.text
        ids.append(response.json()['id'])
    response = tab.post('/parties', {'name': 'Lanis expedition', 'character_ids': ids})
    assert response.status_code == 200, response.text
    return response.json()


def start(tab, saved=None):
    saved = saved or party(tab)
    response = tab.post('/campaigns', {'party_id': saved['id'], 'party_revision': saved['revision']})
    assert response.status_code == 200, response.text
    return response.json()


def current(tab):
    response = tab.client.get('/campaigns/active', headers={'X-Game-Session': tab.session_id})
    assert response.status_code == 200, response.text
    tab.revision = response.headers['x-state-revision']
    return response.json()


def intent(tab, body, *, status=200, view=None):
    state = current(tab) if view is None else view
    response = tab.post(f"/campaigns/{state['id']}/intent", {'revision': state['revision'], 'intent': body})
    assert response.status_code == status, response.text
    return response.json()


def travel(tab, destination, *, view=None):
    state = current(tab) if view is None else view
    route = next(row['id'] for row in state['view']['exits'] if row['destination'] == 'loc.bm.' + destination)
    return intent(tab, {'type': 'travel', 'route': route}, view=state)


def execute(tab, label, *, view=None, **kwargs):
    state = current(tab) if view is None else view
    # Resolve reviewed action labels through IR for route driving, not mutation.
    action = next(a.id for a in package()[0].actions if a.location == state['view']['location']
                  and a.label.text_id == 'bm.choice.' + label)
    return intent(tab, {'type': 'execute', 'action': action, **kwargs}, view=state)


def accept(tab, *, view=None):
    state = current(tab) if view is None else view
    state = travel(tab, 'temple', view=state)
    state = execute(tab, 'accept', view=state)
    state = execute(tab, 'supplies_accept', view=state)
    state = travel(tab, 'harbor', view=state)
    return travel(tab, 'landing', view=state)


def combat_action(tab, action, *, view=None):
    state = current(tab) if view is None else view
    body = {'revision': state['revision'], 'action': action}
    if action['type'] in {'settle_move', 'settle_combat', 'cancel_move'}:
        body.update(playback_id=state['combat']['playback']['id'], playback_epoch=state['combat']['playback_epoch'])
    response = tab.post(f"/campaigns/{state['id']}/combat", body)
    assert response.status_code == 200, response.text
    return response.json()


def ready_turn(tab, *, view=None):
    state = current(tab) if view is None else view
    for _ in range(60):
        combat = state['combat']
        if combat['deployment_pending']:
            action = {'type': 'confirm_deployment'}
        elif combat['playback']:
            action = {'type': 'settle_move' if combat['playback']['kind'] == 'move' else 'settle_combat'}
        elif combat['pending_decision']:
            action = {'type': 'decide', 'decision_id': combat['pending_decision']['id'], 'option_id': 'skip'}
        elif combat['initiative_ties']:
            action = {'type': 'initiative_order', 'unit_ids': combat['initiative_ties'][0]}
        else:
            return combat
        state = combat_action(tab, action, view=state)
    pytest.fail('Deployment/initial playback did not finish')


def test_catalog_registration_and_filtered_new_expedition(client):
    tab = Tab(client)
    assert current(tab) is None
    scenarios = client.get('/meta/scenarios').json()
    assert {'blackmarsh_opening', 'drowned_mill', 'hollowbeck', 'sandbox'} <= {r['id'] for r in scenarios}
    saved = party(tab)
    before = deepcopy(saved)
    view = start(tab, saved)
    assert view['party_id'] != saved['id']
    assert view['party_name'] == saved['name']
    assert view['view']['currency_gp'] == saved['money_cp'] // 100
    assert view['party'] and all(row['resources'] for row in view['party'])
    assert all(resource['label'] != 'Level 3 spell slots'
               for hero in view['party'] for resource in hero['resources'])
    assert client.get(f"/parties/{saved['id']}").json() == before
    assert not view['sources'] and not view['caches'] and not view['salvage']
    assert not view['combat'] and not view['can_recover']
    assert 'loc.bm.store' not in json.dumps(view)
    assert 'actor_outcomes' not in view and 'snapshot' not in view
    assert client.get('/campaigns').json()[0]['id'] == view['id']


def test_peaceful_full_route_once_only_rewards_and_resume(client):
    tab = Tab(client)
    view = start(tab)
    original_gp = view['view']['currency_gp']
    original_xp = [p['record']['xp'] for p in view['party']]
    view = accept(tab, view=view)
    view = execute(tab, 'exterior', view=view)
    view = execute(tab, 'agree', view=view)
    view = travel(tab, 'tower', view=view)
    view = travel(tab, 'beacon', view=view)
    view = execute(tab, 'beacon', view=view)
    view = travel(tab, 'tower', view=view)
    view = travel(tab, 'lower', view=view)
    view = execute(tab, 'lower', view=view)
    for place in ('tower', 'landing', 'harbor', 'temple'):
        view = travel(tab, place, view=view)
    view = execute(tab, 'full', view=view)
    assert view['view']['currency_gp'] == original_gp + 40
    assert [p['record']['xp'] for p in view['party']] == [xp + 325 for xp in original_xp]
    assert all(row['target_level'] == 2 for row in view['advancement'])
    saved_id, checkpoint = view['id'], CampaignStore(get_store().root).get(view['id'])
    action = next(a.id for a in package()[0].actions if a.label.text_id == 'bm.choice.full')
    intent(tab, {'type': 'execute', 'action': action}, status=400, view=view)
    assert CampaignStore(get_store().root).get(saved_id) == checkpoint
    resumed = tab.post(f'/campaigns/{saved_id}/resume', {}).json()
    assert resumed['view'] == view['view'] and resumed['party'] == view['party']
    builds = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    frame = resumed
    for member in builds['members']:
        hero = next(p for p in frame['party'] if p['record']['class_id'] == member['draft']['class_id'])
        review = next(r for r in frame['advancement'] if r['unit_id'] == hero['record']['id'])
        choices = member['advancement']['2']
        action = {'type': 'level_up', 'unit_id': hero['record']['id'], 'target_level': 2,
                  'revision': review['revision'], 'choices': choices['choices']}
        if 'spells' in choices:
            action['selection'] = choices['spells']
        frame = intent(tab, {'type': 'level_up', 'action': action}, view=frame)
        assert next(p for p in frame['party'] if p['record']['id'] == hero['record']['id'])['record']['class_level'] == 2
    after = current(tab)
    resumed = tab.post(f"/campaigns/{after['id']}/resume", {}).json()
    assert resumed['party'] == after['party']


def test_rejected_hidden_controls_and_stale_revision_do_not_mutate(client):
    tab = Tab(client)
    before = start(tab)
    for body in ({'type': 'collect_cache', 'cache': 'cache.bm.workbench'},
                 {'type': 'transfer_source', 'source': 'source.bm.supplies', 'hero': before['party'][0]['record']['id']},
                 {'type': 'travel', 'route': 'route.bm.charter'}):
        intent(tab, body, status=400, view=before)
    assert current(tab)['view'] == before['view']
    travel(tab, 'temple', view=before)
    response = tab.post(f"/campaigns/{before['id']}/intent", {'revision': before['revision'],
        'intent': {'type': 'travel', 'route': 'route.bm.harbor_temple'}})
    assert response.status_code == 409


def test_duplicate_http_intent_replays_without_second_travel_cost(client):
    tab = Tab(client)
    before = start(tab)
    path = f"/campaigns/{before['id']}/intent"
    body = {'revision': before['revision'], 'intent': {'type': 'travel', 'route': 'route.bm.harbor_temple'}}
    headers = tab.headers()
    first = client.post(path, json=body, headers=headers)
    second = client.post(path, json=body, headers=headers)
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert current(tab)['view']['elapsed_rounds'] == 10


def test_cross_tab_stale_owner_and_interrupted_combat_require_explicit_recovery(client):
    tab = Tab(client)
    first = start(tab)
    other = Tab(client)
    assert other.post(f"/campaigns/{first['id']}/resume", {}).status_code == 200
    view = travel(tab, 'temple', view=first)
    response = other.post(f"/campaigns/{first['id']}/intent", {'revision': first['revision'],
        'intent': {'type': 'travel', 'route': 'route.bm.harbor_inn'}})
    assert response.status_code == 409
    view = execute(tab, 'accept', view=view)
    view = travel(tab, 'harbor', view=view)
    view = travel(tab, 'landing', view=view)
    before = current(tab)
    combat = execute(tab, 'attack', confirmed=True, view=before)
    assert combat['combat']['deployment_pending']
    assert combat['combat']['mode'] == 'combat'
    assert tab.post('/game/init').status_code == 409
    assert tab.post('/game/action', {'action': {'type': 'end_turn'}}).status_code == 409
    assert other.post(f"/campaigns/{first['id']}/resume", {}).status_code == 409
    recovered = other.post(f"/campaigns/{first['id']}/resume", {'recover_interrupted': True})
    assert recovered.status_code == 200, recovered.text
    assert recovered.json()['view']['location'] == before['view']['location']
    assert recovered.json()['view']['elapsed_rounds'] == before['view']['elapsed_rounds']
    assert recovered.json()['party'] == before['party']


def test_stale_combat_owner_can_rejoin_but_never_silently_recover_new_combat(client):
    tab = Tab(client)
    view = start(tab)
    view = accept(tab, view=view)
    live = execute(tab, 'attack', confirmed=True, view=view)
    path = f"/campaigns/{view['id']}/resume"
    # Neither resume flavor may throw away this tab's unchanged live arena.
    for explicit in (False, True):
        response = tab.post(path, {'recover_interrupted': explicit})
        assert response.status_code == 409
        assert current(tab)['combat'] == live['combat']

    other = Tab(client)
    recovered = other.post(path, {'recover_interrupted': True})
    assert recovered.status_code == 200, recovered.text
    stale = tab.post(f"/campaigns/{view['id']}/combat", {
        'revision': live['revision'], 'action': {'type': 'confirm_deployment'}})
    assert stale.status_code == 409
    # Only rejoining the same owner is allowed; unrelated switching stays blocked.
    assert tab.post(f'/campaigns/{uuid4()}/resume', {}).status_code == 409
    resumed = tab.post(path, {})
    assert resumed.status_code == 200, resumed.text
    resumed_view = resumed.json()
    assert resumed_view['combat'] is None
    assert resumed_view['view'] == recovered.json()['view']
    assert resumed_view['party'] == recovered.json()['party']

    # The other tab recovers and starts a newer encounter while our arena remains
    # live. A stale arena grants rejoin access, never implicit combat recovery.
    live = execute(tab, 'attack', confirmed=True, view=resumed_view)
    other_recovered = other.post(path, {'recover_interrupted': True})
    assert other_recovered.status_code == 200
    newer = execute(other, 'attack', confirmed=True, view=other_recovered.json())
    response = tab.post(path, {})
    assert response.status_code == 409 and 'Explicitly restore' in response.text
    assert current(tab)['combat'] == live['combat']
    resumed = tab.post(path, {'recover_interrupted': True})
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()['revision'] > newer['revision']
    assert resumed.json()['combat'] is None
    assert resumed.json()['view']['mode'] == 'explore'


def test_owned_light_and_hidden_sources_projection(client):
    tab = Tab(client)
    view = start(tab)
    view = accept(tab, view=view)
    view = execute(tab, 'agree', view=view)
    view = travel(tab, 'tower', view=view)
    view = travel(tab, 'lower', view=view)
    view = execute(tab, 'clear', view=view)
    view = travel(tab, 'store', view=view)
    assert view['scene']['background_url'] is None and not view['sources'] and not view['caches']
    unpack = next(s['intent'] for s in view['services'] if s['intent']['type'] == 'light'
                  and s['intent']['operation'] == 'unpack' and s['enabled'])
    view = intent(tab, unpack, view=view)
    hero = unpack['hero']
    view = intent(tab, {'type': 'equip', 'hero': hero, 'slot': 'main_hand', 'item': 'torch'}, view=view)
    view = intent(tab, {'type': 'light', 'operation': 'ignite', 'hero': hero, 'item': 'torch'}, view=view)
    assert view['scene']['background_url'] and not view['sources']
    assert any('fuel' in r['value'] for p in view['party'] for r in p['resources'])
    view = execute(tab, 'inspect_store', view=view)
    assert view['sources'][0]['id'] == 'source.bm.supplies'
    assert all('rolls' not in row for row in view['caches'])


def test_restart_keeps_campaign_owner_and_does_not_autorecover(client):
    import main
    tab = Tab(client)
    view = start(tab)
    view = travel(tab, 'temple', view=view)
    with TestClient(SessionMiddleware(main.app)) as restarted:
        fresh = Tab(restarted, tab.session_id)
        assert current(fresh) is None
        resumed = fresh.post(f"/campaigns/{view['id']}/resume", {})
        assert resumed.status_code == 200, resumed.text
        result = resumed.json()
        assert result['party_id'] == view['party_id'] and result['party_name'] == view['party_name']
        assert result['party'] == view['party'] and result['view'] == view['view']


def test_spent_resources_pooled_gold_and_clock_copy_without_changing_source(client):
    from adventure.resources import durable_copy
    from srd.character import unit_from_character
    tab = Tab(client)
    saved = get_store().get_party(party(tab)['id'])
    saved.money_cp = 3700
    saved.elapsed_rounds, saved.last_rest_round = 900, 600
    saved.combatants = {r.id: durable_copy(unit_from_character(r, (0, 0), 'N', unit_id=r.id)) for r in saved.members}
    for record in saved.members:
        unit = saved.combatants[record.id]
        record.hp = unit.hp = max(1, unit.hp - 2)
        unit.spell_slots_1 = max(0, unit.spell_slots_1 - 1)
        unit.hit_dice_spent = 1
    get_store().put_party(saved)
    view = start(tab, saved.model_dump(mode='json'))
    assert view['view']['currency_gp'] == 37 and view['view']['elapsed_rounds'] == 900
    assert view['rest']['last_rest_round'] == 600
    for hero in view['party']:
        expected = saved.combatants[hero['unit']['id']]
        assert hero['unit']['hp'] == expected.hp
        assert hero['unit']['spell_slots_1'] == expected.spell_slots_1
        assert hero['unit']['hit_dice_spent'] == 1
    assert get_store().get_party(saved.id) == saved


@pytest.mark.parametrize('field,value', [('money_cp', 1), ('inventory', {'item.test': 1}), ('wand_charges', 1)])
def test_unrepresentable_legacy_supplies_reject_without_creating_campaign(client, field, value):
    tab = Tab(client)
    saved = get_store().get_party(party(tab)['id'])
    setattr(saved, field, value)
    get_store().put_party(saved)
    response = tab.post('/campaigns', {'party_id': saved.id, 'party_revision': saved.revision})
    assert response.status_code == 400
    assert not CampaignStore(get_store().root).list_records()
    assert get_store().get_party(saved.id) == saved


@pytest.mark.parametrize('ending', ['refuse', 'partial'])
def test_alternative_settlements_preserve_independent_supplies(client, ending):
    tab = Tab(client)
    initial = start(tab)
    view = initial
    if ending == 'partial':
        view = accept(tab, view=view)
        view = execute(tab, 'exterior', view=view)
        view = travel(tab, 'harbor', view=view)
        view = travel(tab, 'temple', view=view)
    else:
        view = travel(tab, 'temple', view=view)
    final = execute(tab, ending, confirmed=True, view=view)
    states = {row['id']: row['status'] for row in final['view']['quests']}
    assert states['quest.bm.survey'] == ('partial' if ending == 'partial' else 'refused')
    if ending == 'partial':
        assert states['quest.bm.supplies'] == 'active'
        assert final['view']['currency_gp'] == initial['view']['currency_gp'] + 15
    else:
        assert final['view']['currency_gp'] == initial['view']['currency_gp']
        assert 'quest.bm.supplies' not in states


def test_combat_playback_identity_replay_and_real_weapon_switch(client):
    tab = Tab(client)
    view = start(tab)
    view = accept(tab, view=view)
    view = execute(tab, 'attack', confirmed=True, view=view)
    arena = ready_turn(tab, view=view)
    hero = next(row for row in arena['units'] if row['id'] == arena['active_unit_id'])
    assert hero['controller'] == 'player'
    selected = combat_action(tab, {'type': 'select', 'unit_id': hero['id']})
    arena = selected['combat']
    target = min(arena['reachable_tiles'], key=lambda p: abs(p['x'] - hero['position']['x']) + abs(p['y'] - hero['position']['y']))
    moved = combat_action(tab, {'type': 'move', 'unit_id': hero['id'], 'target': target}, view=selected)
    path = f"/campaigns/{view['id']}/combat"
    headers = tab.headers()
    body = {'revision': moved['revision'], 'action': {'type': 'settle_move'},
            'playback_id': moved['combat']['playback']['id'], 'playback_epoch': moved['combat']['playback_epoch']}
    invalid = {**body, 'playback_epoch': str(uuid4())}
    assert tab.post(path, invalid).status_code == 409
    response = client.post(path, json=body, headers=headers)
    assert response.status_code == 200, response.text
    after_settle = current(tab)
    arena = after_settle['combat']
    target = arena['reachable_tiles'][0]
    moved = combat_action(tab, {'type': 'move', 'unit_id': hero['id'], 'target': target}, view=after_settle)
    next_id = moved['combat']['playback']['id']
    headers['X-Request-Id'] = str(uuid4())
    assert client.post(path, json=body, headers=headers).status_code == 200
    assert current(tab)['combat']['playback']['id'] == next_id
    assert tab.post(path, body).status_code == 409
    ready_turn(tab)
    before = current(tab)
    row = next(r for r in before['equipment'] if r['id'] == hero['id'])
    assert row['can_switch']
    other = 1 - row['equipped']['active_set']
    switched = intent(tab, {'type': 'switch_weapons', 'hero': hero['id'], 'preset': other}, view=before)
    unit = next(u for u in switched['combat']['units'] if u['id'] == hero['id'])
    assert next(r for r in switched['equipment'] if r['id'] == hero['id'])['equipped']['active_set'] == other
    sets = row['equipped']['weapon_sets']
    cur, nxt = sets[row['equipped']['active_set']], sets[other]
    cur_shield = cur['main_hand'] == 'shield' or cur['off_hand'] == 'shield'
    nxt_shield = nxt['main_hand'] == 'shield' or nxt['off_hand'] == 'shield'
    changed = sum(int(cur[slot] != nxt[slot]) for slot in ('main_hand', 'off_hand'))
    if cur_shield == nxt_shield and changed == 1:
        # W7 SRD 5.2 p177: single-weapon draw/stow is free once per turn; a second switch spends the Action.
        assert unit['action_available']
        switched_again = intent(tab, {'type': 'switch_weapons', 'hero': hero['id'], 'preset': row['equipped']['active_set']}, view=switched)
        unit_again = next(u for u in switched_again['combat']['units'] if u['id'] == hero['id'])
        assert not unit_again['action_available']
    else:
        assert not unit['action_available']


def test_projection_failure_is_rejected_before_live_or_disk_commit(client, monkeypatch):
    import campaign_player
    tab = Tab(client)
    start(tab)
    before = current(tab)
    record = CampaignStore(get_store().root).get(before['id'])
    def broken(*args, **kwargs):
        raise ValueError('Synthetic presentation failure')
    with monkeypatch.context() as patch:
        patch.setattr(campaign_player, 'build_maps', broken)
        response = tab.post(f"/campaigns/{before['id']}/intent", {'revision': before['revision'],
            'intent': {'type': 'travel', 'route': 'route.bm.harbor_temple'}})
        assert response.status_code == 400
    assert CampaignStore(get_store().root).get(before['id']) == record
    assert current(tab) == before


def test_storage_failure_rolls_back_api_and_keeps_original_checkpoint(client, monkeypatch):
    tab = Tab(client)
    start(tab)
    before = current(tab)
    record = CampaignStore(get_store().root).get(before['id'])
    original = CampaignStore._write
    def broken(self, connection, row, revision):
        original(self, connection, row, revision)
        raise OSError('Synthetic disk full after SQL before commit')
    with monkeypatch.context() as patch:
        patch.setattr(CampaignStore, '_write', broken)
        response = tab.post(f"/campaigns/{before['id']}/intent", {'revision': before['revision'],
            'intent': {'type': 'travel', 'route': 'route.bm.harbor_temple'}})
        assert response.status_code == 503
    assert CampaignStore(get_store().root).get(before['id']) == record
    assert current(tab) == before


def test_old_bm06_record_without_display_name_still_resumes(client):
    import sqlite3
    tab = Tab(client)
    initial = start(tab)
    store = CampaignStore(get_store().root)
    raw = store.get(initial['id']).model_dump(mode='json')
    raw.pop('party_name')
    with sqlite3.connect(store.path) as connection:
        connection.execute('UPDATE campaigns SET payload=? WHERE id=?', (json.dumps(raw), initial['id']))
    resumed = tab.post(f"/campaigns/{initial['id']}/resume", {})
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()['party_name'] and resumed.json()['party'] == initial['party']


def test_combat_light_host_uses_healed_live_bearer_hp():
    from campaign_player import GearHost
    from test_district_combat_session import session_for, approach, choose
    session = session_for()
    approach(session)
    choose(session, 'attack', confirmed=True)
    work = session._work
    uid = next(iter(work.state.party.units))
    # Synthetic boundary regression: durable checkpoint stays downed while the
    # actual arena hero has been healed. No claim of a full healing journey.
    work.state.party.units[uid].hp = 0
    work.game.units[uid].hp = 1
    host = GearHost(work.state, session.ir, work.game)
    assert host.party_hp[uid][0] == 1


def test_new_campaign_projection_failure_creates_no_orphan_and_keeps_old_owner(client, monkeypatch):
    import campaign_player
    tab = Tab(client)
    saved = party(tab)
    start(tab, saved)
    before = current(tab)
    def broken(*args, **kwargs):
        raise ValueError('Synthetic presentation failure')
    with monkeypatch.context() as patch:
        patch.setattr(campaign_player, 'build_maps', broken)
        response = tab.post('/campaigns', {'party_id': saved['id'], 'party_revision': saved['revision']})
        assert response.status_code == 400
    assert len(CampaignStore(get_store().root).list_records()) == 1
    assert current(tab) == before


def test_rest_options_hit_dice_and_spell_preparation_window(client):
    tab = Tab(client)
    saved = get_store().get_party(party(tab)['id'])
    from srd.character import unit_from_character
    saved.combatants = {r.id: unit_from_character(r, (0, 0), 'N', unit_id=r.id) for r in saved.members}
    for record in saved.members:
        record.hp = saved.combatants[record.id].hp = 1
    get_store().put_party(saved)
    view = start(tab, saved.model_dump(mode='json'))
    view = travel(tab, 'temple', view=view)
    short = next(s for s in view['services'] if s['intent'] == {'type': 'rest', 'kind': 'short'})
    assert short['enabled']
    view = intent(tab, short['intent'], view=view)
    die = next(s for s in view['services'] if s['intent']['type'] == 'hit_die')
    spent = intent(tab, die['intent'], view=view)
    assert next(p for p in spent['party'] if p['record']['id'] == die['intent']['hero'])['unit']['hit_dice_spent'] == 1
    view = intent(tab, {'type': 'finish_rest'}, view=spent)
    assert not view['rest']['short_rest_heroes']
    view = intent(tab, {'type': 'rest', 'kind': 'long'}, view=view)
    assert all(p['unit']['hp'] == p['unit']['hp_max'] for p in view['party'])
    cleric = next(p for p in view['party'] if p['record']['class_id'] == 'cleric')
    choice = next(c for c in view['spell_choices'] if c['unit_id'] == cleric['record']['id'])
    result = intent(tab, {'type': 'spell_choices', 'action': {'type': 'spell_choices',
        'unit_id': cleric['record']['id'], 'revision': choice['revision'], 'selection': cleric['unit']['spell_selection']}}, view=view)
    assert not any(c['unit_id'] == cleric['record']['id'] for c in result['spell_choices'])


def test_failed_optional_check_projection_restores_live_pending_state(client, monkeypatch):
    import campaign_player
    from srd.character import unit_from_character
    tab = Tab(client)
    saved = get_store().get_party(party(tab)['id'])
    fighter = next(r for r in saved.members if r.class_id == 'fighter')
    # Synthetic L2 input/seed makes the optional Tactical Mind boundary exact;
    # earned progression is covered separately above.
    fighter.class_level, fighter.xp = 2, 300
    saved.combatants = {r.id: unit_from_character(r, (0, 0), 'N', unit_id=r.id) for r in saved.members}
    get_store().put_party(saved)
    create = campaign_player.PlayerCampaignSession.create.__func__
    def seeded(cls, *args, **kwargs):
        return create(cls, *args, rng=random.Random(1), **kwargs)
    monkeypatch.setattr(campaign_player.PlayerCampaignSession, 'create', classmethod(seeded))
    view = start(tab, saved.model_dump(mode='json'))
    view = accept(tab, view=view)
    view = execute(tab, 'agree', view=view)
    view = travel(tab, 'tower', view=view)
    before = travel(tab, 'lower', view=view)
    record = CampaignStore(get_store().root).get(before['id'])
    action = next(a.id for a in package()[0].actions if a.label.text_id == 'bm.choice.investigate')
    body = {'revision': before['revision'], 'intent': {'type': 'execute', 'action': action, 'hero': fighter.id}}
    def broken(*args, **kwargs):
        raise ValueError('Synthetic pending-decision projection failure')
    with monkeypatch.context() as patch:
        patch.setattr(campaign_player, 'build_maps', broken)
        response = tab.post(f"/campaigns/{before['id']}/intent", body)
        assert response.status_code == 400
    assert current(tab) == before
    assert CampaignStore(get_store().root).get(before['id']) == record
    response = tab.post(f"/campaigns/{before['id']}/intent", body)
    assert response.status_code == 200, response.text
    assert response.json()['view']['pending_check'] is not None
