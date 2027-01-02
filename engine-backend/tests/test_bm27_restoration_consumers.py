"""Sorcerous Restoration p66/Short Rest p187, rules/SRD_CC_v5.2.pdf; NOTICE.

L5 and spent SP below are explicit diagnostic fixtures, never earned progression.
No game resolver, storage owner or rest window is mocked; all data are pytest-owned.
"""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import pytest

from adventure.campaign_store import CampaignConflict, CampaignStore
from adventure.world import WorldSession
import campaign_api_models as m
from campaign_packages import package, readable_districts
from campaign_player import PlayerCampaignSession
from models import CharacterDraft, SavedParty, WorldSnapshot
from persist import get_store
from srd.character import finalize_character, unit_from_character
from test_campaign_api import client, current, intent, start, travel
from test_session_runtime import Tab


def hero():
    record = finalize_character(CharacterDraft(name='Ember', species_id='human',
        background_id='sage', class_id='sorcerer'))
    # Explicit source-valid L5 build fixture; no XP is earned by these checks.
    record.class_level, record.xp = 5, 6500
    record.subclass = 'draconic_sorcery'
    record.draconic_hp_levels = 5
    unit = unit_from_character(record, (0, 0), 'N', unit_id=record.id)
    record.hp, record.hp_max = unit.hp, unit.hp_max
    unit.feature_uses['sorcery_points'] = 0
    unit.spell_slots_3 = 0
    return record, unit


def campaign(tab):
    record, unit = hero()
    saved = SavedParty(id='restoration-party', name='Restoration probe', members=[record],
        combatants={record.id: unit}, money_cp=100 * record.gold_gp, updated_at='2026-10-03')
    get_store().put_party(saved)
    start(tab, saved.model_dump(mode='json'))
    travel(tab, 'temple')
    return record.id


def restoration_options(view):
    return [s['intent'] for s in view['services'] if s['intent']['type'] == 'sorcerous_restoration']


def resumed(root, identity):
    ir, catalog, bindings, _ = package()
    return PlayerCampaignSession.resume(CampaignStore(root), identity, ir,
        catalog=catalog, bindings=bindings, districts=readable_districts())


def world():
    record, unit = hero()
    session = WorldSession(party=[record])
    actual = session._resource_units()[record.id]
    actual.feature_uses['sorcery_points'] = unit.feature_uses['sorcery_points']
    actual.spell_slots_3 = 0
    return session, actual


@pytest.mark.parametrize('amount', [1, 2])
def test_real_campaign_api_offers_after_completed_hour_and_spends_once(client, amount):
    tab = Tab(client)
    key = campaign(tab)
    before = current(tab)
    assert not restoration_options(before)
    assert {'label': 'Level 3 spell slots', 'value': '0 / 2'} in before['party'][0]['resources']
    assert set(before['rest']) == {'available', 'short_rest_heroes', 'long_rest_gp', 'last_rest_round', 'wait_rounds'}
    view = intent(tab, {'type': 'rest', 'kind': 'short'})
    assert view['view']['elapsed_rounds'] == before['view']['elapsed_rounds'] + 600
    assert restoration_options(view) == [
        {'type': 'sorcerous_restoration', 'hero': key, 'amount': 1},
        {'type': 'sorcerous_restoration', 'hero': key, 'amount': 2}]
    old_unit = next(p['unit'] for p in view['party'] if p['record']['id'] == key)
    selected = {'type': 'sorcerous_restoration', 'hero': key, 'amount': amount}
    view = intent(tab, selected)
    unit = next(p['unit'] for p in view['party'] if p['record']['id'] == key)
    assert unit['feature_uses']['sorcery_points'] == amount and unit['sorcerous_restoration_used']
    for name in ('hp', 'hp_max', 'spell_slots_1', 'spell_slots_2', 'spell_slots_3',
                 'action_available', 'bonus_available', 'reaction_available', 'conditions'):
        assert unit[name] == old_unit[name]
    assert key in view['rest']['short_rest_heroes'] and not restoration_options(view)
    before_repeat = deepcopy(view)
    intent(tab, selected, status=400)
    assert current(tab) == before_repeat
    intent(tab, {'type': 'finish_rest'})
    assert not restoration_options(intent(tab, {'type': 'rest', 'kind': 'short'}))


def test_campaign_skip_departure_and_long_rest_marker(client):
    tab = Tab(client)
    key = campaign(tab)
    intent(tab, {'type': 'rest', 'kind': 'short'})
    intent(tab, {'type': 'finish_rest'})
    closed = current(tab)
    unit = closed['party'][0]['unit']
    assert not unit['sorcerous_restoration_used'] and unit['feature_uses']['sorcery_points'] == 0
    assert restoration_options(intent(tab, {'type': 'rest', 'kind': 'short'}))
    travel(tab, 'harbor')
    assert not current(tab)['rest']['short_rest_heroes']
    intent(tab, {'type': 'sorcerous_restoration', 'hero': key, 'amount': 2}, status=400)
    travel(tab, 'temple')
    intent(tab, {'type': 'rest', 'kind': 'short'})
    intent(tab, {'type': 'sorcerous_restoration', 'hero': key, 'amount': 1})
    view = intent(tab, {'type': 'rest', 'kind': 'long'})
    assert view['party'][0]['unit']['feature_uses']['sorcery_points'] == 5
    assert not view['party'][0]['unit']['sorcerous_restoration_used']
    assert {'label': 'Level 3 spell slots', 'value': '2 / 2'} in view['party'][0]['resources']


@pytest.mark.parametrize('amount', [0, -1, 11, True, False, 1.0, '1', None])
def test_strict_positive_restoration_intent_refuses_before_owner_mutation(client, amount):
    tab = Tab(client)
    key = campaign(tab)
    intent(tab, {'type': 'rest', 'kind': 'short'})
    before = current(tab)
    intent(tab, {'type': 'sorcerous_restoration', 'hero': key, 'amount': amount}, status=422)
    assert current(tab) == before


def test_level_five_restoration_refuses_above_half_level_cap_before_mutation(client):
    tab = Tab(client)
    key = campaign(tab)
    intent(tab, {'type': 'rest', 'kind': 'short'})
    before = current(tab)
    # Schema allows up to 6 (L12 Sorcerer cap); L5 Sorcerer cap (5 // 2 = 2) rejects 3 with 400.
    intent(tab, {'type': 'sorcerous_restoration', 'hero': key, 'amount': 3}, status=400)
    assert current(tab) == before


def test_actual_stale_api_and_two_owner_cas_refuse_without_resource_leak(client):
    tab = Tab(client)
    key = campaign(tab)
    opened = intent(tab, {'type': 'rest', 'kind': 'short'})
    root = get_store().root
    first, second = resumed(root, opened['id']), resumed(root, opened['id'])
    before_second = second.saved_record()
    first.sorcerous_restoration(key, 1, expected_revision=first.state.revision)
    with pytest.raises(CampaignConflict):
        second.sorcerous_restoration(key, 2, expected_revision=second.state.revision)
    assert second.saved_record() == before_second
    stored = CampaignStore(root).get(opened['id'])
    assert stored.snapshot.state.party.units[key].feature_uses['sorcery_points'] == 1
    response = tab.post(f"/campaigns/{opened['id']}/intent", {'revision': opened['revision'],
        'intent': {'type': 'sorcerous_restoration', 'hero': key, 'amount': 2}})
    assert response.status_code == 409
    assert CampaignStore(root).get(opened['id']) == stored


@pytest.mark.parametrize('amount', [1, 2])
def test_actual_legacy_window_recovery_skip_reopen_and_long_rest(amount):
    session, unit = world()
    assert not any('restoration:' in a.id for a in session._short_rest_actions())
    before = session.elapsed_rounds
    session.do('short-rest:start')
    assert session.elapsed_rounds == before + 600
    assert {a.id for a in session._short_rest_actions() if 'restoration:' in a.id} == {
        f'short-rest:restoration:{unit.id}:1', f'short-rest:restoration:{unit.id}:2'}
    snapshot = session.snapshot().model_dump(mode='json')
    session.do(f'short-rest:restoration:{unit.id}:{amount}')
    assert unit.feature_uses['sorcery_points'] == amount and unit.sorcerous_restoration_used
    assert session.elapsed_rounds == snapshot['elapsed_rounds']
    with pytest.raises(ValueError, match='not available'):
        session.do(f'short-rest:restoration:{unit.id}:1')
    session.do('short-rest:finish')
    session.do('short-rest:start')
    assert not any('restoration:' in a.id for a in session._short_rest_actions())
    session.do('rest:long')
    assert unit.feature_uses['sorcery_points'] == 5 and not unit.sorcerous_restoration_used


def test_legacy_skip_and_last_spent_point_have_exact_controls():
    session, unit = world()
    session.do('short-rest:start')
    session.do('short-rest:finish')
    assert not unit.sorcerous_restoration_used and unit.feature_uses['sorcery_points'] == 0
    unit.feature_uses['sorcery_points'] = 4
    session.do('short-rest:start')
    assert [a.id for a in session._short_rest_actions() if 'restoration:' in a.id] == [f'short-rest:restoration:{unit.id}:1']
    before = session.snapshot().model_dump(mode='json')
    with pytest.raises(ValueError, match='not available'):
        session.do(f'short-rest:restoration:{unit.id}:2')
    assert session.snapshot().model_dump(mode='json') == before


@pytest.mark.parametrize('change', [
    {'class_level': 4}, {'class_kit': 'paladin'}, {'subclass': 'unsupported'},
    {'dead': True}, {'hp': 0}, {'sorcerous_restoration_used': True},
    {'feature_uses': {'sorcery_points': 5}}, {'feature_uses': {'sorcery_points': True}},
])
def test_actual_legacy_refused_build_resource_and_life_guards_are_atomic(change):
    session, unit = world()
    session.do('short-rest:start')
    for name, value in change.items():
        setattr(unit, name, value)
    if 'hp' in change:
        session.party_hp[unit.id] = (unit.hp, unit.hp_max)
    # Normalize real legacy mirrors/passive projection before atomic comparison.
    session._resource_units()
    before = unit.model_dump(mode='json')
    assert not any('restoration:' in a.id for a in session._short_rest_actions())
    with pytest.raises(ValueError, match='not available'):
        session.do(f'short-rest:restoration:{unit.id}:1')
    assert unit.model_dump(mode='json') == before


def test_actual_legacy_restoration_adds_no_action_or_incapacity_gate():
    session, unit = world()
    session.do('short-rest:start')
    unit.action_available = unit.bonus_available = unit.reaction_available = False
    unit.conditions.append('incapacitated')
    session.do(f'short-rest:restoration:{unit.id}:2')
    assert unit.feature_uses['sorcery_points'] == 2 and unit.sorcerous_restoration_used
    assert not unit.action_available and not unit.bonus_available and not unit.reaction_available


def test_campaign_actual_owner_and_closed_window_refuse_without_marker(client):
    tab = Tab(client)
    key = campaign(tab)
    before = current(tab)
    intent(tab, {'type': 'sorcerous_restoration', 'hero': key, 'amount': 1}, status=400)
    assert current(tab) == before
    opened = intent(tab, {'type': 'rest', 'kind': 'short'})
    intent(tab, {'type': 'sorcerous_restoration', 'hero': 'unowned', 'amount': 1}, status=400)
    assert current(tab) == opened


def test_campaign_open_window_true_process_restart_commits_then_refuses_reuse(client):
    tab = Tab(client)
    key = campaign(tab)
    opened = intent(tab, {'type': 'rest', 'kind': 'short'})
    code = """
import json, sys
from pathlib import Path
from campaign_packages import package, readable_districts
from campaign_player import PlayerCampaignSession
from adventure.campaign_store import CampaignStore
ir, catalog, bindings, _ = package()
session = PlayerCampaignSession.resume(CampaignStore(Path(sys.argv[1])), sys.argv[2], ir,
    catalog=catalog, bindings=bindings, districts=readable_districts())
u = session.state.party.units[sys.argv[3]]
before = [u.feature_uses['sorcery_points'], u.sorcerous_restoration_used]
try:
    session.sorcerous_restoration(u.id, 2, expected_revision=session.state.revision)
    outcome = 'used'
except ValueError:
    outcome = 'refused'
u = session.state.party.units[u.id]
print(json.dumps([before, outcome, u.feature_uses['sorcery_points'], u.sorcerous_restoration_used]))
"""
    outputs = []
    for _ in range(2):
        result = subprocess.run([sys.executable, '-c', code, str(get_store().root), opened['id'], key],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, result.stderr
        outputs.append(json.loads(result.stdout))
    assert outputs == [[[0, False], 'used', 2, True], [[2, True], 'refused', 2, True]]


def test_legacy_actual_window_and_marker_survive_json_restart(tmp_path):
    session, unit = world()
    session.do('short-rest:start')
    checkpoint = tmp_path / 'world.json'
    checkpoint.write_text(json.dumps({'record': session.party_slots[0].record.model_dump(mode='json'),
        'snapshot': session.snapshot().model_dump(mode='json')}), encoding='utf-8')
    code = """
import json,sys
from pathlib import Path
from adventure.world import WorldSession
from models import CharacterRecord,WorldSnapshot
data=json.loads(Path(sys.argv[1]).read_text())
world=WorldSession(party=[CharacterRecord.model_validate(data['record'])],
    snapshot=WorldSnapshot.model_validate(data['snapshot']))
key=world.short_rest_unit_ids[0]
try:
    world.do(f'short-rest:restoration:{key}:1')
    outcome='used'
except ValueError:
    outcome='refused'
u=world._resource_units()[key]
if outcome=='used':
    data['snapshot']=world.snapshot().model_dump(mode='json')
    Path(sys.argv[1]).write_text(json.dumps(data),encoding='utf-8')
print(json.dumps([outcome,u.feature_uses['sorcery_points'],u.sorcerous_restoration_used,
    any('restoration:' in a.id for a in world._short_rest_actions())]))
"""
    outputs = []
    for _ in range(2):
        result = subprocess.run([sys.executable, '-c', code, str(checkpoint)],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, result.stderr
        outputs.append(json.loads(result.stdout))
    assert outputs == [['used', 1, True, False], ['refused', 1, True, False]]


def test_real_named_load_in_fresh_process_preserves_source_and_forks_rest_choice(client):
    from campaign_manual_saves import ManualStore
    tab = Tab(client)
    key = campaign(tab)
    opened = intent(tab, {'type': 'rest', 'kind': 'short'})
    response = tab.post(f"/campaigns/{opened['id']}/saves",
        {'name': 'Before optional restoration', 'revision': opened['revision']})
    assert response.status_code == 200, response.text
    saved = response.json()
    store = ManualStore(get_store().root)
    immutable = store.get(saved['id'])
    intent(tab, {'type': 'sorcerous_restoration', 'hero': key, 'amount': 2})
    original_later = CampaignStore(get_store().root).get(opened['id'])
    code = """
import json,sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
from campaign_api import dispatch
from campaign_manual_saves import load
root=Path(sys.argv[1])
session=load(sys.argv[2],root,CampaignStore(root),dispatch)
u=session.state.party.units[sys.argv[3]]
before=[u.feature_uses['sorcery_points'],u.sorcerous_restoration_used]
session.sorcerous_restoration(u.id,1,expected_revision=session.state.revision)
u=session.state.party.units[u.id]
print(json.dumps([session.saved_record().id,before,u.feature_uses['sorcery_points'],u.sorcerous_restoration_used]))
"""
    result = subprocess.run([sys.executable, '-c', code, str(get_store().root), saved['id'], key],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    identity, before, points, used = json.loads(result.stdout)
    assert identity != opened['id'] and before == [0, False] and points == 1 and used
    assert store.get(saved['id']) == immutable
    assert CampaignStore(get_store().root).get(opened['id']) == original_later
