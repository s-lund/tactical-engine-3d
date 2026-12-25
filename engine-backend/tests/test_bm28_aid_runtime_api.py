"""Actual exact-base shared Aid dispatch/clock/API/load; synthetic fixtures."""
from pathlib import Path
import sys
import os
import json
import random
import subprocess
from copy import deepcopy

BACKEND = Path.cwd()
sys.path[:0] = [str(BACKEND), str(BACKEND / 'tests')]

import pytest
from fastapi.testclient import TestClient
from game import GameSession
from game_c5_aid import C5AidMixin
from models import Unit, Vec3, EndTurnAction
from persist import JsonStore, set_store, get_store
from session_runtime import SessionMiddleware
from srd.c5_aid import read_aid
from srd.abilities import get_ability
from srd.hide import observer_can_see
from test_session_runtime import Tab
from test_bm28_aid_consumers import arena, seed_source, snapshot, confirm, settle
from test_campaign_api import client, party, start, current, accept, execute, combat_action, ready_turn, intent, travel
from test_campaign_manual_saves import save, load, arena as combat_projection
from campaign_manual_saves import ManualStore
from srd.character import unit_from_character
from srd.spell_access import recommended, validate


@pytest.fixture
def api(tmp_path):
    import main
    set_store(JsonStore(tmp_path))
    middleware = SessionMiddleware(main.app)
    with TestClient(middleware) as client:
        tab = Tab(client)
        game, caster, allies = arena()
        assert type(game) is GameSession and isinstance(game, C5AidMixin)
        middleware.sessions[tab.session_id].session = game
        tab.runtime = middleware.sessions[tab.session_id]
        tab.read()
        yield tab, game, caster, allies
    set_store(None)


def body(caster, allies):
    return {'action': {'type': 'cast', 'unit_id': caster.id, 'ability_id': 'aid',
                      'slot_level': 3, 'confirm': True, 'target_ids': [u.id for u in allies]}}


def test_actual_shared_registration_no_seen_requirement_but_retains_total_cover():
    ability = get_ability('aid')
    assert not ability.requires_los and not ability.requires_seen
    assert ability.range_feet == 30 and ability.max_targets == 3 and ability.duration_rounds == 4800


def test_http_paid_three_duplicate_request_and_every_playback_ack_preserve_exact_timer(api):
    tab, game, caster, allies = api
    headers = tab.headers()
    first = tab.client.post('/game/action', json=body(caster, allies), headers=headers)
    assert first.status_code == 200, first.text
    again = tab.client.post('/game/action', json=body(caster, allies), headers=headers)
    assert again.json() == first.json()
    assert caster.spell_slots_3 == 1 and all(read_aid(u).active_remaining_rounds == 4800 for u in allies)
    while (state := tab.read())['playback'] is not None:
        headers = tab.headers()
        settle_body = {'action': {'type': 'settle_combat'}, 'playback_id': state['playback']['id'],
                       'playback_epoch': state['playback_epoch']}
        one = tab.client.post('/game/action', json=settle_body, headers=headers)
        assert one.status_code == 200, one.text
        two = tab.client.post('/game/action', json=settle_body, headers=headers)
        assert two.json() == one.json()
    assert caster.spell_slots_3 == 1 and all(read_aid(u).active_remaining_rounds == 4800 for u in allies)


@pytest.mark.parametrize('bad', ['duplicate', 'four', 'dead', 'corrupt', 'covered', 'no_slot'])
def test_http_refusal_retains_authoritative_rng_sources_economy_and_revision(api, bad):
    tab, game, caster, allies = api
    data = body(caster, allies[:1])
    if bad == 'duplicate':
        data['action']['target_ids'] *= 2
    elif bad == 'four':
        data['action']['target_ids'] = [caster.id, *[u.id for u in allies]]
    elif bad == 'dead':
        allies[0].dead = True
    elif bad == 'no_slot':
        caster.spell_slots_3 = 0
    else:
        seed_source(game, allies[0], rank=3, rounds=4800)
        if bad == 'corrupt':
            allies[0].spell_modifiers['aid_sources']['sources'][0]['bonus'] = 6
    before = snapshot(game)
    revision = tab.read(), tab.revision
    response = tab.post('/game/action', data)
    assert response.status_code == 400, response.text
    assert tab.read() == revision[0] and tab.revision == revision[1]
    assert snapshot(tab.runtime.session) == before


@pytest.mark.parametrize('blocked', [False, True])
def test_actual_unseen_unobstructed_cast_and_unseen_total_cover_refusal(api, blocked):
    tab, game, caster, allies = api
    target = allies[0]
    target.position = Vec3(x=4, y=0)
    target.conditions.append('invisible')
    assert not observer_can_see(caster, target, game.units.values())
    if blocked:
        game.units['wall'] = Unit(id='wall', name='Wall', kind='huge_boulder', controller='scenery',
            position=Vec3(x=4, y=2), cover_degree='total', blocks_los=True)
    before = snapshot(game)
    response = tab.post('/game/action', body(caster, [target]))
    assert response.status_code == (400 if blocked else 200), response.text
    if blocked:
        assert snapshot(tab.runtime.session) == before
    else:
        assert (target.hp, target.hp_max) == (22, 40)
        assert game.rng.getstate() == before[1]


def test_actual_individual_round_clock_ticks_all_recipients_once_not_each_actor():
    game, caster, allies = arena()
    confirm(game, caster, allies)
    settle(game)
    order = [caster.id, *[u.id for u in allies]]
    game.initiative_order = order
    game.initiative_counts = {uid: 20 - index for index, uid in enumerate(order)}
    game.initiative_rolls = {uid: [20 - index] for index, uid in enumerate(order)}
    for _ in range(3):
        game.apply(EndTurnAction())
        assert all(read_aid(u).active_remaining_rounds == 4800 for u in allies)
    game.apply(EndTurnAction())
    assert game.round_number == 2
    assert all(read_aid(u).active_remaining_rounds == 4799 for u in allies)
    game.to_state(); game.to_state()
    assert all(read_aid(u).active_remaining_rounds == 4799 for u in allies)
    # The generic turn timer is deliberately disconnected from Aid's ledger.
    game._tick_timed_conditions('player', unit_id=allies[0].id)
    assert all(read_aid(u).active_remaining_rounds == 4799 for u in allies)


def test_actual_quiet_old_world_short_rest_expires_downed_independent_sources():
    from adventure.world import WorldSession
    from srd.character import finalize_character
    from models import CharacterDraft
    record = finalize_character(CharacterDraft(name='Walker', species_id='human',
        background_id='soldier', class_id='fighter'))
    world = WorldSession(party=[record])
    target = world._resource_units()[record.id]
    simulation = GameSession(random.Random(0))
    simulation.units = {target.id: target}
    seed_source(simulation, target, rank=2, rounds=601)
    world.party_hp[target.id] = (target.hp, target.hp_max)
    world.do('short-rest:start')
    assert read_aid(target).active_remaining_rounds == 1
    assert world.elapsed_rounds == 600
    world._elapse(1)
    assert not read_aid(target).sources and target.hp_max == record.hp_max


def fresh(saved, expected):
    code = '''
import json,sys
from pathlib import Path
from campaign_api import dispatch
from campaign_manual_saves import load
from adventure.campaign_store import CampaignStore
from campaign_player import project
root=Path(sys.argv[1])
session=load(sys.argv[2],root,CampaignStore(root),dispatch)
units=session._work.game.units if session._work.game else session.state.party.units
print(json.dumps({'project':project(session).model_dump(mode='json'),
                 'aid':{key:unit.spell_modifiers.get('aid_sources') for key,unit in units.items()}}))
'''
    original = ManualStore(get_store().root).get(saved['id'])
    result = subprocess.run([sys.executable, '-c', code, str(get_store().root), saved['id']],
        cwd=BACKEND, capture_output=True, text=True, timeout=60,
        env={**os.environ, 'PYTHONHASHSEED': '714'})
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    assert combat_projection(output['project']) == combat_projection(expected)
    assert output['project']['party'] == expected['party']
    observed_view, expected_view = deepcopy(output['project']['view']), deepcopy(expected['view'])
    # Native player.note messages are transient revision notifications, not
    # persisted authored/state messages. Their absence after load is retained
    # as a presentation limitation, not a durable source/clock exception.
    for view in (observed_view, expected_view):
        view['messages'] = [message for message in view['messages'] if not message['id'].startswith('player.note.')]
    assert observed_view == expected_view
    assert ManualStore(get_store().root).get(saved['id']) == original
    return output['aid']


def install_life_party(tab, *, aid_rank=None):
    stored = get_store().get_party(party(tab)['id'])
    dawn = next(row for row in stored.members if row.class_id == 'cleric')
    dawn.class_level, dawn.xp, dawn.subclass = 5, 6500, 'life_domain'
    chosen = recommended('cleric', 5, previous=dawn.spell_selection)
    validate('cleric', 5, chosen)
    dawn.spell_selection, dawn.spell_selection_level = chosen, 5
    stored.combatants = {row.id: unit_from_character(row, (0, 0), 'N', row.id) for row in stored.members}
    if aid_rank is not None:
        # Real owned spell resolution precedes an explicit portable checkpoint.
        # This is synthetic setup, not exploration's ordinary Aid cast UI.
        game = GameSession(random.Random(714))
        game.clear_arena()
        game.units = stored.combatants
        game.selected_unit_id = dawn.id
        confirm(game, game.units[dawn.id], [game.units[dawn.id]], aid_rank)
        settle(game)
    for row in stored.members:
        row.hp, row.hp_max = stored.combatants[row.id].hp, stored.combatants[row.id].hp_max
    get_store().put_party(stored)
    start(tab, stored.model_dump(mode='json'))
    return dawn


def test_actual_named_cast_playback_fresh_process_and_real_precombat_recovery(client, monkeypatch):
    import campaign_player
    create = campaign_player.PlayerCampaignSession.create.__func__
    monkeypatch.setattr(campaign_player.PlayerCampaignSession, 'create', classmethod(
        lambda cls, *args, **kwargs: create(cls, *args, rng=random.Random(1), **kwargs)))
    tab = Tab(client)
    dawn = install_life_party(tab, aid_rank=2)
    accept(tab)
    execute(tab, 'attack', confirmed=True)
    for _ in range(12):
        combat = ready_turn(tab)
        if combat['active_unit_id'] == dawn.id:
            break
        combat_action(tab, {'type': 'end_turn'})
    else:
        raise AssertionError('No actual Cleric turn')
    before_hp = next(u for u in combat['units'] if u['id'] == dawn.id)['hp_max']
    pending = combat_action(tab, {'type': 'cast', 'unit_id': dawn.id, 'ability_id': 'aid',
        'slot_level': 3, 'confirm': True, 'target_ids': [dawn.id]})
    assert next(u for u in pending['combat']['units'] if u['id'] == dawn.id)['hp_max'] == before_hp + 10
    saved = save(tab, 'Actual Aid source and pending effect')
    source_rows = fresh(saved, current(tab))
    assert [source['bonus'] for source in source_rows[dawn.id]['sources']] == [10]
    assert source_rows[dawn.id]['next_serial'] == 3  # Prior source expired during real travel.
    assert combat_projection(load(tab, saved)) == combat_projection(pending)
    actual = current(tab)
    while actual['combat']['playback']:
        actual = combat_action(tab, {'type': 'settle_combat'})
    # True interrupted autosave recovery restores its precombat source, rather
    # than confusing the new current-combat source with durable baseline state.
    code = '''
import json,sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
from campaign_player import PlayerCampaignSession
from campaign_packages import package,readable_districts
from srd.c5_aid import read_aid
root=Path(sys.argv[1]);ir,catalog,bindings,_=package()
session=PlayerCampaignSession.resume(CampaignStore(root),sys.argv[2],ir,catalog=catalog,bindings=bindings,
    districts=readable_districts(),recover_interrupted=True)
u=session.state.party.units[sys.argv[3]]
print(json.dumps({'mode':session.state.mode,'sources':read_aid(u).model_dump(mode='json')}))
'''
    result = subprocess.run([sys.executable, '-c', code, str(get_store().root), actual['id'], dawn.id],
        cwd=BACKEND, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    recovered = json.loads(result.stdout)
    assert recovered['mode'] == 'explore'
    assert recovered['sources']['sources'] == []
    assert recovered['sources']['next_serial'] == 2


def test_actual_campaign_quiet_travel_short_long_rest_and_fresh_named_expiry(client):
    tab = Tab(client)
    dawn = install_life_party(tab, aid_rank=3)
    boosted = next(row['unit']['hp_max'] for row in current(tab)['party'] if row['unit']['id'] == dawn.id)
    durable = save(tab, 'Aid exploration durable timer')
    rows = fresh(durable, current(tab))
    assert rows[dawn.id]['sources']
    travel(tab, 'temple')
    short = intent(tab, {'type': 'rest', 'kind': 'short'})
    remaining = next(row['unit']['spell_modifiers']['aid_sources']['sources'][0]['remaining_rounds']
                     for row in short['party'] if row['unit']['id'] == dawn.id)
    assert 0 < remaining < 4200
    intent(tab, {'type': 'finish_rest'})
    rested = intent(tab, {'type': 'rest', 'kind': 'long'})
    assert rested['view']['elapsed_rounds'] >= 4800
    ended = save(tab, 'Aid elapsed during actual eight-hour rest')
    rows = fresh(ended, current(tab))
    assert not rows[dawn.id]['sources']
    assert next(row['unit']['hp_max'] for row in current(tab)['party'] if row['unit']['id'] == dawn.id) == boosted - 10


@pytest.mark.parametrize('bad', ['mirror', 'source', 'extra'])
def test_actual_json_party_closed_aid_refusal_preserves_original_bytes(client, bad):
    from storage_records import RecordUnavailable
    tab = Tab(client)
    dawn = install_life_party(tab, aid_rank=3)
    stored = get_store().list_parties()[0]
    path = get_store().parties_dir / f'{stored.id}.json'
    payload = json.loads(path.read_text(encoding='utf-8'))
    unit = payload['combatants'][dawn.id]
    if bad == 'mirror':
        unit['timed_conditions']['aid'] = 1
    elif bad == 'source':
        unit['spell_modifiers']['aid_sources']['sources'][0]['remaining_rounds'] = True
    else:
        unit['spell_modifiers']['aid_sources']['guessed'] = 'metadata'
    path.write_text(json.dumps(payload), encoding='utf-8')
    original = path.read_bytes()
    with pytest.raises(RecordUnavailable):
        get_store().get_party(stored.id)
    assert path.read_bytes() == original
    # A damaged current record cannot be silently overwritten by a valid old
    # in-memory party after a failed read; the real writable_record gate applies.
    with pytest.raises(RecordUnavailable):
        get_store().put_party(stored)
    assert path.read_bytes() == original
