"""Integrated native version dispatch/API/save consumers, adapted by Root.

All diagnostic gameplay is synthetic. Existing opening@1, undercastle@3 and
lowerworks@1 objects/catalogs/bindings remain unchanged; no oracle is read.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from adventure import candidate_v7 as c7
from adventure.candidate_v7_validation import validate_candidate_v7
from adventure.composition_current import Package, compose, CompositionError
from adventure.campaign import CampaignSession
from adventure.campaign_state import CampaignRecord, validate_snapshot
from adventure.campaign_store import CampaignStore
from campaign_packages import primary_package, undercastle_package
from campaign_presentation_l2 import level_two_package
from models import SavedParty
from persist import JsonStore, get_store, set_store
from test_bm29b_operations import records
from test_bm30a_v7_contract import encounter_check_package
from test_candidate import action, catalog, entity, text
from test_session_runtime import Tab

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize('order', [
    'from adventure.district_v7_operations import DistrictV7OperationsMixin; from adventure.district import DistrictSession',
    'from adventure.district import DistrictSession; from adventure.district_v7_operations import DistrictV7OperationsMixin',
])
def test_both_actual_shared_import_orders_in_fresh_process(order):
    code = ('import sys; from pathlib import Path; root=Path(sys.argv[1]); '
        'sys.path[:0]=[str(root/"engine-backend")]; ' + order + '; '
        'assert issubclass(DistrictSession, DistrictV7OperationsMixin); '
        'assert DistrictSession.execute is DistrictV7OperationsMixin.execute')
    result = subprocess.run([sys.executable, '-c', code, str(ROOT)], cwd=ROOT,
        capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def package_set():
    deps = [primary_package(), undercastle_package(), level_two_package()]
    raw = encounter_check_package()
    raw['campaign'] = deps[0].ir.campaign
    start = next(row for row in deps[0].ir.locations if row.id == deps[0].ir.entry)
    raw['extends'] = [dict(package=deps[0].id, package_version=deps[0].ir.package_version,
        sites=[start.site], locations=[dict(id=start.id, site=start.site, name=start.name.model_dump())]),
        dict(package=deps[1].id, package_version=deps[1].ir.package_version),
        dict(package=deps[2].id, package_version=deps[2].ir.package_version,
            facts=[deps[2].ir.facts[0].id])]
    raw['routes'].append(entity('join.probe', start=start.id, end='hub', kind='passage',
        outbound_label=text(), return_label=text(), duration_rounds=1, requires=dict(op='always')))
    raw['rewards'].append(entity('milestone', quest='survey', variants=[
        dict(id='earned', quest_status=None, gp=3, party_xp=401)]))
    raw['actions'].extend([
        action('access', [dict(op='claim_reward', event='milestone', variant='earned')], where='room'),
        action('battle.start', [dict(op='start_encounter', encounter='encounter.probe')],
            where='room', confirmation=text('message'),
            requires=dict(op='encounter_status', encounter='encounter.probe', state='unresolved')),
        action('battle.finish', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
            where='room', trigger='combat_resolved', encounter='encounter.probe'),
    ])
    raw['scenes'] = [entity('room.scene', location='room', requires=dict(op='always'),
        paragraphs=[], actions=['risk.check', 'battle.start', 'access'])]
    ir = c7.Candidate.model_validate(raw)
    return [*deps, Package.of(ir, catalog())]


def test_native_dispatch_preserves_typed_ir_and_all_genuine_dependencies(tmp_path):
    packages = package_set()
    before = [p.ir.model_dump(mode='json') for p in packages]
    program = compose(packages)
    assert [p.ir.model_dump(mode='json') for p in packages] == before
    assert isinstance(program.actions[-4].resolution, c7.EncounterCheck)
    assert isinstance(program.encounters[-1], c7.Encounter)
    assert program.encounters[-1].combatants[0].creature.srd_ref == 'Giant Spider'
    assert [p.ir.package_version for p in packages[:3]] == [1, 3, 1]
    session = CampaignSession.create(CampaignStore(tmp_path),
        packages[0].ir, records(), catalog=packages[0].catalog, bindings=packages[0].bindings,
        districts=packages[1:], rng=random.Random(1))
    assert isinstance(session.actions['risk.check'].resolution, c7.EncounterCheck)
    validate_snapshot(session.saved_record().snapshot, session)


def test_actual_transitive_imported_site_is_allowed_and_unproven_site_rejected():
    packages = package_set()
    under = packages[1]
    # This is the actual source-backed seam: an own dependency location situated
    # at a site that dependency imports, rather than owns.
    transitive = {key for extension in under.ir.extends for key in extension.sites}
    target = next(row for row in under.ir.locations if row.site in transitive)
    raw = packages[-1].ir.model_dump(mode='json')
    raw['extends'][1]['locations'] = [dict(id=target.id, site=target.site, name=target.name.model_dump())]
    proven = Package.of(c7.Candidate.model_validate(raw), packages[-1].catalog)
    compose([*packages[:3], proven])
    # The actual legacy extension proof compares target site first; the additive
    # v7 transitive proof separately rejects a real own dependency site omitted
    # from the importing declaration and from that dependency's own imports.
    target = next(row for row in under.ir.locations if row.site not in transitive)
    raw['extends'][1]['locations'] = [dict(id=target.id, site=target.site, name=target.name.model_dump())]
    unproven = Package.of(c7.Candidate.model_validate(raw), packages[-1].catalog)
    with pytest.raises(CompositionError, match='neither imported here nor by the dependency'):
        compose([*packages[:3], unproven])


@pytest.fixture
def actual_client(tmp_path, monkeypatch):
    import main
    import campaign_packages
    packages = package_set()
    original_deps = packages[1:3]
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: packages[1:])
    monkeypatch.setattr(campaign_packages, 'readable_districts', lambda: packages[1:])
    # Genuine existing presentation policy remains unchanged and chooses its
    # opening fallback for this explicitly unregistered diagnostic package set.
    set_store(JsonStore(tmp_path))
    rows = records()
    saved = get_store().put_party(SavedParty(id=str(uuid4()), updated_at='2026-10-03T00:00:00+00:00', name='Diagnostic v7 party', members=rows,
        money_cp=sum(row.gold_gp for row in rows) * 100))
    with TestClient(main.app) as client:
        yield client, saved, packages
    set_store(None)
    assert packages[1:3] == original_deps


def current(tab):
    result = tab.client.get('/campaigns/active', headers={'X-Game-Session': tab.session_id})
    assert result.status_code == 200, result.text
    tab.revision = result.headers['x-state-revision']
    return result.json()


def intent(tab, body, status=200):
    view = current(tab)
    response = tab.post(f"/campaigns/{view['id']}/intent", dict(revision=view['revision'], intent=body))
    assert response.status_code == status, response.text
    return response.json()


def enter(tab, saved):
    response = tab.post('/campaigns', dict(party_id=saved.id, party_revision=saved.revision))
    assert response.status_code == 200, response.text
    intent(tab, dict(type='travel', route='join.probe'))
    intent(tab, dict(type='execute', action='accept'))
    return intent(tab, dict(type='travel', route='door'))


def test_ordinary_api_optional_decision_middleware_duplicate_stale_and_milestone(actual_client):
    client, saved, packages = actual_client
    tab = Tab(client)
    view = enter(tab, saved)
    # Diagnostic deterministic RNG at a real persisted quiet checkpoint; no
    # accepted player journey, progression or fresh import is implied.
    import session_runtime
    runtime = next(m for m in _middleware(client.app) if isinstance(m, session_runtime.SessionMiddleware))
    session = runtime.sessions[tab.session_id].campaign_session
    session._work.rng = random.Random(1)
    session._transaction(session.state.revision, lambda work: None)
    before = current(tab)
    body = dict(revision=before['revision'], intent=dict(type='execute', action='risk.check', hero='hero', confirmed=True))
    headers = tab.headers()
    response = client.post(f"/campaigns/{before['id']}/intent", json=body, headers=headers)
    assert response.status_code == 200, response.text
    pending = response.json()['view']['pending_check']
    assert pending['kind'] == 'tactical_mind'
    tab.revision = response.headers['x-state-revision']
    assert session.state.elapsed_rounds == before['view']['elapsed_rounds']
    repeated = client.post(f"/campaigns/{before['id']}/intent", json=body, headers=headers)
    assert repeated.content == response.content
    intent(tab, dict(type='execute', action='risk.check', hero='hero', confirmed=True), status=400)
    completed = intent(tab, dict(type='decide_check', decision=pending['id'], option='use'))
    assert completed['view']['mode'] == 'explore'
    assert completed['view']['elapsed_rounds'] == before['view']['elapsed_rounds'] + 20
    assert session.state.encounters['encounter.probe'] == 'peaceful'
    assert session.state.actor_outcomes['enemy'] == 'alive'
    bad = tab.post(f"/campaigns/{before['id']}/intent", dict(revision=before['revision'], intent=dict(type='execute', action='access')))
    assert bad.status_code == 409
    result = intent(tab, dict(type='execute', action='access'))
    assert session.state.quests['survey'] == 'active'
    assert session.state.claimed_rewards['milestone'] == 'earned'
    assert result['view']['currency_gp'] == completed['view']['currency_gp'] + 3
    assert isinstance(session.ir, packages[0].ir.__class__)
    assert isinstance(session.actions['risk.check'].resolution, c7.EncounterCheck)


def _middleware(app):
    value = app.middleware_stack
    while value is not None:
        yield value
        value = getattr(value, 'app', None)


def test_actual_named_pending_save_and_fresh_process_replay(actual_client):
    client, saved, packages = actual_client
    tab = Tab(client)
    enter(tab, saved)
    import session_runtime
    from campaign_manual_saves import ManualStore
    middleware = next(m for m in _middleware(client.app) if isinstance(m, session_runtime.SessionMiddleware))
    session = middleware.sessions[tab.session_id].campaign_session
    session._work.rng = random.Random(1)
    session._transaction(session.state.revision, lambda work: None)
    pending = intent(tab, dict(type='execute', action='risk.check', hero='hero', confirmed=True))
    response = tab.post(f"/campaigns/{pending['id']}/saves", dict(name='Diagnostic pending check', revision=pending['revision']))
    assert response.status_code == 200, response.text
    saved_id = response.json()['id']
    original = ManualStore(get_store().root).get(saved_id)
    response = tab.post(f'/campaign-saves/{saved_id}/load', {})
    assert response.status_code == 200, response.text
    loaded = response.json()
    assert loaded['id'] != pending['id'] and loaded['view']['pending_check']['d20'] == pending['view']['pending_check']['d20']
    assert loaded['view']['elapsed_rounds'] == pending['view']['elapsed_rounds']
    intent(tab, dict(type='decide_check', decision=loaded['view']['pending_check']['id'], option='skip'))
    state = current(tab)
    actual = middleware.sessions[tab.session_id].campaign_session
    assert state['view']['mode'] == 'combat' and state['combat']['deployment_pending'], (
        state['view'].get('pending_check'), actual.state.attempts, actual.state.encounters['encounter.probe'])
    assert ManualStore(get_store().root).get(saved_id) == original
    code = '''
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
sys.path[:0] = [str(root/'engine-backend'), str(root/'engine-backend/tests')]
from test_bm30a_v7_integrated_api import package_set
import campaign_packages
packages = package_set()
campaign_packages.readable_districts = lambda: packages[1:]
campaign_packages.registered_districts = lambda: packages[1:]
from campaign_api import dispatch
from campaign_manual_saves import load
from adventure.campaign_store import CampaignStore
from campaign_player import project
from persist import JsonStore, set_store
set_store(JsonStore(Path(sys.argv[2])))
session = load(sys.argv[3], Path(sys.argv[2]), CampaignStore(Path(sys.argv[2])), dispatch)
print(json.dumps(project(session).model_dump(mode='json'), ensure_ascii=True))
'''
    result = subprocess.run([sys.executable, '-c', code, str(ROOT), str(get_store().root), saved_id],
        cwd=ROOT, capture_output=True, text=True, env={**os.environ, 'PYTHONHASHSEED': '714'}, timeout=60)
    assert result.returncode == 0, result.stderr
    restarted = json.loads(result.stdout)
    assert restarted['view']['pending_check']['d20'] == pending['view']['pending_check']['d20']
    assert restarted['view']['elapsed_rounds'] == pending['view']['elapsed_rounds']
    assert restarted['party'] == pending['party']
    assert ManualStore(get_store().root).get(saved_id) == original
