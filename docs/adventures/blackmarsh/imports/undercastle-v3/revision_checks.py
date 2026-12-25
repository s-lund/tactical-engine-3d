"""Predeclared revision-specific tests of raw candidates. No output repair.

Synthetic settlement/capacity/discovery states are explicitly labelled in the
reused development tests. SRD 5.2 rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import inspect
import json
import os
import subprocess
import sys
import pytest
from route_harness import candidate, loaded, ROOT, BASE, support, routes, devices, api, client
import test_undercastle_v3 as revision
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from campaign_packages import package
from test_session_runtime import Tab
from test_campaign_api import start

TESTS = [v for name, v in vars(revision).items() if name.startswith('test_')
         and name not in {'test_v3_rejects_invalid_new_constructs',
                          'test_known_disarm_requires_light_and_failure_is_not_success_copy'}]


@pytest.mark.parametrize('function', TESTS, ids=lambda f: f.__name__)
def test_revision_behavior(candidate, function, monkeypatch, tmp_path):
    monkeypatch.setattr(revision, 'session', support.session)
    monkeypatch.setattr(revision, 'act', support.act)
    monkeypatch.setattr(revision, 'district', lambda: candidate[0])
    args = {key: value for key, value in dict(monkeypatch=monkeypatch, tmp_path=tmp_path).items()
            if key in inspect.signature(function).parameters}
    function(**args)


def test_documents_and_first_intro_through_player_api(candidate, client):
    tab = Tab(client)
    start(tab)
    doc = candidate[0].ir.documents[0].id
    api.send(tab, dict(type='read_document', document=doc), status=400)
    api.admit(tab)
    api.go(tab, 'loc.bm.harbor')
    view = api.send(tab, dict(type='read_document', document=doc))
    assert view['view']['document']['id'] == 'bmu.document.recommendation'
    api.send(tab, dict(type='close_document'))
    api.go(tab, 'loc.bm.temple')
    first = api.talk(tab, 'actor.bm.mara')
    assert 'bmu.mara.potions' in [m['id'] for m in first['view']['messages']]
    second = api.talk(tab, 'actor.bm.mara')
    assert 'bmu.mara.potions' not in [m['id'] for m in second['view']['messages']]


@pytest.mark.parametrize('settlement', ['partial', 'abandoned'])
def test_first_pens_cache_after_terminal_chart(candidate, settlement):
    s = support.session(seed=11)
    support.admitted(s)
    if settlement == 'partial':
        support.go(s, routes.STAIR)
        support.act(s, 'action.bmu.chart_stair')
        support.go(s, routes.GATE)
        support.talk(s, 'actor.bmu.ilvaren')
        support.act(s, 'action.bmu.report_partial', confirmed=True)
    else:
        support.act(s, 'action.bmu.abandon', confirmed=True)
    support.go(s, routes.STAIR)
    support.go(s, routes.OSSUARY)
    support.act(s, 'action.bmu.attack_ossuary', confirmed=True)
    support.win(s, 'encounter.bmu.ossuary')  # SYNTHETIC fight settlement.
    support.light(s)
    support.go(s, 'loc.bmu.pens')
    support.act(s, 'action.bmu.attack_pens', confirmed=True)
    support.win(s, 'encounter.bmu.pens')
    support.act(s, 'action.bmu.chart_pens')
    assert s.state.caches['cache.bmu.pens'].attempted
    assert s.state.quests['quest.bmu.chart'] == settlement
    routes.rejected(s, lambda: support.act(s, 'action.bmu.chart_pens'))


def test_collect_capacity_rejection_is_atomic(candidate, monkeypatch):
    s = devices.to_study()
    support.act(s, 'action.bmu.force_box', confirmed=True)
    support.win(s, 'encounter.bmu.pens')
    from adventure import district_devices
    def full(*args):
        raise ValueError('personal_stash_full')
    monkeypatch.setattr(district_devices, '_give_potion', full)  # SYNTHETIC full receiver.
    routes.rejected(s, lambda: s.collect_container('container.bmu.strongbox', 'ada',
                    expected_revision=s.state.revision), 'personal_stash_full')
    assert not s.state.containers['container.bmu.strongbox'].taken


def test_real_process_restart_preserves_letter_and_greeting(candidate, tmp_path):
    ir, catalog, bindings, _ = package()
    s = CampaignSession.create(CampaignStore(tmp_path), ir, support.quartet(), catalog=catalog,
                               bindings=bindings, districts=[candidate[0]])
    support.admitted(s)
    support.go(s, 'loc.bm.harbor')
    support.go(s, 'loc.bm.temple')
    support.talk(s, 'actor.bm.mara')
    doc = candidate[0].ir.documents[0].id
    s.read_document(doc, expected_revision=s.state.revision)
    script = '''
import sys,json
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from route_harness import loaded
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from campaign_packages import package
ir,catalog,bindings,_=package()
s=CampaignSession.resume(CampaignStore(Path(sys.argv[2])),sys.argv[3],ir,catalog=catalog,bindings=bindings,districts=[loaded(int(sys.argv[4]))[0]])
print(s.state.model_dump_json())
'''
    run = subprocess.run([sys.executable, '-c', script, str(BASE), str(tmp_path), s.instance_id,
                          os.environ['BM13_RUN']], cwd=ROOT / 'engine-backend', text=True,
                         capture_output=True, timeout=90)
    assert run.returncode == 0, run.stderr
    from adventure.district_state import State
    assert State.model_validate_json(run.stdout) == s.state


from models import ItemStack
from adventure.candidate_v3 import TrapStatus
from adventure.district import condition

@pytest.mark.parametrize('method', ['deface', 'wedge', 'disarm_needle'])
def test_dark_disarm_is_atomic_without_error_word_assumption(candidate, method):
    s = devices.to_study() if method == 'disarm_needle' else devices.to_gallery()
    trap = 'trap.bmu.needle' if method == 'disarm_needle' else 'trap.bmu.statue'
    s._work.state.traps[trap].found = ['needle'] if method == 'disarm_needle' else ['glyph', 'plate']
    s._work.state.party.records['ada'].carried.append(ItemStack(id='iron_spikes', name='Iron Spikes', qty=10))
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    before, rng = s.state.model_copy(deep=True), s.rng_state()
    with pytest.raises(ValueError):
        support.act(s, 'action.bmu.' + method, **({'hero': 'shade'} if method == 'disarm_needle' else {}))
    assert s.state == before and s.rng_state() == rng
    pred = TrapStatus(op='trap_status', trap=trap, state='disarmed')
    for status in ['armed', 'inert', 'disarmed']:
        s._work.state.traps[trap].status = status
        assert condition(pred, s.state) == (status == 'disarmed')

