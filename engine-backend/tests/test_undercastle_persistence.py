"""BM12 persistence, schema-3 migration and v2 negative validation.

Genuine BM11-engine payloads (commit 6f2d575; tests/fixtures/bm11_saves.json) and
the development fixture (not a BM13 import). SRD 5.2 rules/SRD_CC_v5.2.pdf; NOTICE.
"""
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys

import pytest
import yaml

from adventure import candidate_v2 as c2
from adventure.campaign import CampaignSession
from adventure.campaign_state import RECORD_V2_TO_V3, RECORD_V3_TO_V4, RECORD_V4_TO_V5, RECORD_V5_TO_V6, CampaignRecord
from adventure.campaign_store import CampaignStore
from adventure.candidate_validation import CandidateError
from adventure.candidate_v2_validation import validate_candidate_v2
from adventure.text_assets import load_catalog
from campaign_packages import UNDERCASTLE_DEV, package
from storage_records import RecordUnavailable
from undercastle_support import ROOT, act, admitted, district, go, light, quartet, talk, win

BM11 = json.loads((Path(__file__).parent / 'fixtures/bm11_saves.json').read_text(encoding='utf-8'))


def campaign(root, seed=5):
    ir, catalog, bindings, _ = package()
    return CampaignSession.create(CampaignStore(root), ir, quartet(), catalog=catalog, bindings=bindings,
                                  districts=[district()], rng=random.Random(seed))


def resume(root, record_id):
    ir, catalog, bindings, _ = package()
    return CampaignSession.resume(CampaignStore(root), record_id, ir, catalog=catalog, bindings=bindings,
                                  districts=[district()])


def install(root, payload):
    data = json.loads(payload)
    with sqlite3.connect(CampaignStore(root).path) as db:
        db.execute('INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)',
                   (data['id'], data['party_id'], data['revision'], payload))
    return data['id']


def stored(root, record_id):
    with sqlite3.connect(CampaignStore(root).path) as db:
        return db.execute('SELECT payload FROM campaigns WHERE id=?', (record_id,)).fetchone()[0]


def test_device_state_survives_a_real_process_restart(tmp_path):
    s = campaign(tmp_path)
    admitted(s)
    go(s, 'loc.bmu.stair')
    go(s, 'loc.bmu.ossuary')
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')
    light(s)
    go(s, 'loc.bmu.gallery')
    act(s, 'action.bmu.search_gallery')
    go(s, 'loc.bmu.study', confirmed=True)
    act(s, 'action.bmu.force_box', confirmed=True)  # pens noise fight starts here
    record = s.saved_record()
    assert record.interrupted_combat and record.precombat.state.containers[
        'container.bmu.strongbox'].status == 'locked'
    script = """
import sys
from pathlib import Path
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from campaign_packages import package, undercastle_development_package
root, identity = sys.argv[1:]
ir, catalog, bindings, _ = package()
s = CampaignSession.resume(CampaignStore(Path(root)), identity, ir, catalog=catalog, bindings=bindings,
                           districts=[undercastle_development_package()], recover_interrupted=True)
print(s.state.model_dump_json())
"""
    result = subprocess.run([sys.executable, '-c', script, str(tmp_path), s.instance_id],
                            cwd=ROOT / 'engine-backend', capture_output=True, text=True, timeout=90)
    assert result.returncode == 0, result.stderr
    published_after_restart = stored(tmp_path, s.instance_id)
    restored = resume(tmp_path, s.instance_id)
    state = restored.state
    assert state.mode == 'explore' and state.location == 'loc.bmu.study'
    # Explicit recovery returns to the checkpoint before forcing: box locked, no
    # time spent, search progress and statue crossings kept.
    assert state.containers['container.bmu.strongbox'].status == 'locked'
    assert state.traps == record.precombat.state.traps
    assert state.traps['trap.bmu.statue'].searches == 1
    from adventure.campaign_state import CURRENT_SCHEMA
    from adventure.district_state import State
    assert json.loads(stored(tmp_path, s.instance_id))['schema_version'] == CURRENT_SCHEMA == 15
    assert State.model_validate(json.loads(result.stdout.strip().splitlines()[-1])) == state
    assert state.model_dump(exclude={'revision'}) == record.precombat.state.model_dump(exclude={'revision'})
    assert state.revision == record.revision + 1
    recovered = restored.saved_record()
    assert recovered.snapshot.rng == record.precombat.rng and recovered.packages == record.packages
    assert recovered.precombat is None and not recovered.interrupted_combat
    assert stored(tmp_path, s.instance_id) == published_after_restart


def test_genuine_bm11_schema_two_autosave_migrates_to_schema_three(tmp_path):
    record_id = install(tmp_path, BM11['campaigns']['full_survey'])
    ir, catalog, bindings, _ = package()
    session = CampaignSession.resume(CampaignStore(tmp_path), record_id, ir, catalog=catalog, bindings=bindings)
    record = session.saved_record()
    from copy import deepcopy
    from adventure import campaign_state as cs
    legacy = json.loads(BM11['campaigns']['full_survey'])
    assert legacy['schema_version'] == 2
    historical_six = deepcopy(legacy)
    for step in (cs._v2_to_v3, cs._v3_to_v4, cs._v4_to_v5, cs._v5_to_v6,):
        historical_six = step(historical_six)
    assert historical_six['schema_version'] == 6
    expected_seven = deepcopy(historical_six)
    expected_seven['schema_version'] = 7
    expected_seven['migrations'] = [*historical_six['migrations'], cs.RECORD_V6_TO_V7]
    for key in ('snapshot', 'precombat'):
        if expected_seven.get(key) is not None:
            assert 'native_corpse_stamps' not in historical_six[key]['state']
            expected_seven[key]['state']['native_corpse_stamps'] = {}
    expected_eight = deepcopy(expected_seven)
    expected_eight['schema_version'] = 8
    expected_eight['migrations'] = [*expected_seven['migrations'], cs.RECORD_V7_TO_V8]
    for key in ('snapshot', 'precombat'):
        if expected_eight.get(key) is not None:
            assert {'scene_positions', 'native_scene_receipts'}.isdisjoint(expected_seven[key]['state'])
            expected_eight[key]['state']['scene_positions'] = {}
            expected_eight[key]['state']['native_scene_receipts'] = {}
    assert cs._v7_to_v8(deepcopy(expected_seven)) == expected_eight
    assert record == CampaignRecord.model_validate(cs._v8_to_v9(deepcopy(expected_eight)))
    assert legacy == json.loads(BM11['campaigns']['full_survey'])
    # Historical schema2-to6 steps remain literal.
    assert historical_six['migrations'][-4:] == [RECORD_V2_TO_V3, RECORD_V3_TO_V4, RECORD_V4_TO_V5, RECORD_V5_TO_V6]
    assert record.migrations[-13:] == [RECORD_V2_TO_V3, RECORD_V3_TO_V4, RECORD_V4_TO_V5, RECORD_V5_TO_V6,
                                     cs.RECORD_V6_TO_V7, cs.RECORD_V7_TO_V8, cs.RECORD_V8_TO_V9, cs.RECORD_V9_TO_V10, cs.RECORD_V10_TO_V11, cs.RECORD_V11_TO_V12, cs.RECORD_V12_TO_V13, cs.RECORD_V13_TO_V14, cs.RECORD_V14_TO_V15]
    assert record.schema_version == cs.CURRENT_SCHEMA == 15
    assert session.state.traps == {} and session.state.containers == {}
    assert all(stack.quality is None for r in session.state.party.records.values() for stack in r.carried)
    assert stored(tmp_path, record_id) == BM11['campaigns']['full_survey']


def test_bm11_record_pinned_to_the_older_fixture_is_refused_unchanged(tmp_path):
    record_id = install(tmp_path, BM11['campaigns']['joined_bm11_fixture'])
    with pytest.raises(RecordUnavailable, match='campaign_package_mismatch'):
        resume(tmp_path, record_id)
    assert stored(tmp_path, record_id) == BM11['campaigns']['joined_bm11_fixture']


def test_v2_payload_with_schema_three_fields_is_damage():
    data = json.loads(BM11['campaigns']['full_survey'])
    data['snapshot']['state']['traps'] = {}
    with pytest.raises(ValueError):
        CampaignRecord.model_validate(data)


def test_bm11_manual_save_still_verifies_and_loads(tmp_path, monkeypatch):
    import campaign_packages
    from campaign_api import dispatch
    from campaign_manual_saves import ManualStore, load
    payload = BM11['manual_saves']['exploration']
    data = json.loads(payload)
    store = ManualStore(tmp_path)
    with sqlite3.connect(store.path) as db:
        db.execute('INSERT INTO saves VALUES (?, ?)', (data['summary']['id'], payload))
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: [])
    session = load(data['summary']['id'], tmp_path, CampaignStore(tmp_path), dispatch)
    assert session.state.quests['quest.bm.survey'] == 'full'


# ------------------------------------------------------ negative validation

def data():
    return yaml.safe_load(UNDERCASTLE_DEV.read_text(encoding='utf-8'))


def trap(d, key):
    return next(t for t in d['traps'] if t['id'] == key)


@pytest.mark.parametrize('mutate,message', [
    (lambda d: trap(d, 'trap.bmu.statue').update(save={'ability': 'dexterity', 'dc': 13}), 'save must be'),
    (lambda d: trap(d, 'trap.bmu.statue').update(damage={'dice': 3, 'die': 10, 'damage_type': 'fire'}),
     'damage must be'),
    (lambda d: trap(d, 'trap.bmu.needle').update(condition=None), 'condition must be'),
    (lambda d: trap(d, 'trap.bmu.statue')['discovery']['tiers'][0].update(minimum_total=12), 'thresholds'),
    (lambda d: trap(d, 'trap.bmu.statue').update(adaptation=None), 'declare the exploration adaptation'),
    (lambda d: trap(d, 'trap.bmu.statue')['disarm'][0].update(requires_tier='rune'), 'unknown discovery tier'),
    (lambda d: trap(d, 'trap.bmu.needle')['disarm'][0].update(dc=12), 'disarm DC must be 15'),
    (lambda d: d['encounters'][1].update(noise_locations=[]), 'must list this location'),
    (lambda d: d['shops'][0]['stock'].append({'item': 'plate'}), "no SRD price for 'plate'"),
    (lambda d: d['shops'][0]['stock'].append({'item': 'holy_symbol'}), "no SRD price for 'holy_symbol'"),
    (lambda d: d['encounters'][0]['combatants'][0]['creature'].update(srd_ref='Specter'),
     'no exact SRD 5.2 stat block'),
    (lambda d: d['encounters'][2]['combatants'][1].update(recoverable_gear=['leather', 'shield']),
     'gear not listed in the exact stat block'),
    (lambda d: next(a for a in d['actions'] if a['id'] == 'action.bmu.force_box').update(
        confirmation={'text_id': 'bmu.warning.force_box'}), 'no static confirmation'),
    (lambda d: next(a for a in d['actors'] if a['id'] == 'actor.bmu.sefton').pop('name'),
     'may omit its name'),
    (lambda d: d['containers'][0]['lock'].update(dc=10), 'DC 15'),
    (lambda d: d['services'][0].update(location='loc.bm.harbor'), 'service is used at its own location'),
])
def test_v2_device_validation_rejects(mutate, message):
    d = data()
    mutate(d)
    with pytest.raises(CandidateError, match=message):
        validate_candidate_v2(c2.Candidate.model_validate(d), load_catalog('blackmarsh_undercastle'))


def test_unknown_device_operations_cannot_hide_as_metadata():
    d = data()
    d['traps'][0]['explodes'] = True
    with pytest.raises(ValueError):
        c2.Candidate.model_validate(d)
    d = data()
    next(a for a in d['actions'] if a['id'] == 'action.bmu.pick_lock')['resolution']['result'][
        'effects'].append({'op': 'teleport_party'})
    with pytest.raises(ValueError):
        c2.Candidate.model_validate(d)
