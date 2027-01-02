"""BM11: one campaign owns an ordered, pinned package set (K2 slice).

Legacy inputs are genuine payloads written by the BM10 engine (commit 3c55c11;
tests/fixtures/bm10_legacy_saves.json). The undercastle package here is the
clearly labelled hand-authored development fixture, not a BM13 import. Reused
rules follow SRD 5.2 (rules/SRD_CC_v5.2.pdf); see NOTICE.
"""
from copy import deepcopy
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys

import pytest
import yaml

from adventure import candidate_v2 as c2
from adventure.campaign import CampaignSession, JoinDeferred, join_districts, pin
from adventure.campaign_state import (RECORD_V1_TO_V2, RECORD_V2_TO_V3, RECORD_V3_TO_V4, RECORD_V4_TO_V5, RECORD_V5_TO_V6, CampaignRecord,
                                       join_migration)
from adventure.campaign_store import CampaignConflict, CampaignStore
from adventure.candidate_validation import CandidateError
from adventure.candidate_v2_validation import validate_candidate_v2
from adventure.composition import CompositionError, Package, compose, speaker_profile_issues
from adventure.district import DistrictSession, IntentError
from adventure.text_assets import load_catalog
import campaign_packages
from campaign_packages import UNDERCASTLE_DEV, package, primary_package, undercastle_development_package
from storage_records import RecordUnavailable

ROOT = Path(__file__).resolve().parents[2]
UPGRADES = [RECORD_V1_TO_V2, RECORD_V2_TO_V3, RECORD_V3_TO_V4, RECORD_V4_TO_V5, RECORD_V5_TO_V6]
LEGACY = json.loads((Path(__file__).parent / 'fixtures/bm10_legacy_saves.json').read_text(encoding='utf-8'))


def district():
    return undercastle_development_package()


def install(root, name):
    """Insert a genuine BM10 row exactly as the old engine stored it."""
    payload = LEGACY['campaigns'][name]
    data = json.loads(payload)
    store = CampaignStore(root)
    with sqlite3.connect(store.path) as db:
        db.execute('INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)',
                   (data['id'], data['party_id'], data['revision'], payload))
    return data['id']


def stored(root, record_id):
    with sqlite3.connect(CampaignStore(root).path) as db:
        return db.execute('SELECT payload FROM campaigns WHERE id=?', (record_id,)).fetchone()[0]


def resume(root, record_id, districts=None, **kwargs):
    ir, catalog, bindings, _ = package()
    return CampaignSession.resume(CampaignStore(root), record_id, ir, catalog=catalog, bindings=bindings,
                                  districts=[district()] if districts is None else districts, **kwargs)


def join(root, record_id, districts=None):
    return join_districts(CampaignStore(root), record_id, primary_package(),
                          [district()] if districts is None else districts)


def act(session, action_id, **kwargs):
    return session.execute(action_id, expected_revision=session.state.revision, **kwargs)


def go(session, destination):
    route = next(r.id for r in session.program.routes
                 if {r.start, r.end} == {session.state.location, destination} and
                 (r.start == session.state.location or r.end == session.state.location))
    return session.travel(route, expected_revision=session.state.revision)


def talk(session, actor):
    return session.talk(actor, expected_revision=session.state.revision)


_DEV_FIXTURE_RAW = None


def fixture_data():
    global _DEV_FIXTURE_RAW
    if _DEV_FIXTURE_RAW is None:
        from adventure.loader import read_yaml_fast
        _DEV_FIXTURE_RAW = read_yaml_fast(UNDERCASTLE_DEV)
    return deepcopy(_DEV_FIXTURE_RAW)


def variant(mutate):
    data = fixture_data()
    mutate(data)
    return c2.Candidate.model_validate(data)


# ----------------------------------------------------------------- migration

def test_legacy_bm10_autosave_resumes_unchanged_until_played(tmp_path):
    record_id = install(tmp_path, 'full_survey')
    legacy = json.loads(LEGACY['campaigns']['full_survey'])
    session = resume(tmp_path, record_id, districts=[])
    record = session.saved_record()
    from copy import deepcopy
    from adventure import campaign_state as cs
    legacy = json.loads(LEGACY['campaigns']['full_survey'])
    assert legacy['schema_version'] == 1
    historical_six = deepcopy(legacy)
    for step in (cs._v1_to_v2, cs._v2_to_v3, cs._v3_to_v4, cs._v4_to_v5, cs._v5_to_v6,):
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
    assert expected_eight["schema_version"] == 8
    expected_current = cs._v14_to_v15(cs._v13_to_v14(cs._v12_to_v13(cs._v11_to_v12(cs._v10_to_v11(cs._v9_to_v10(cs._v8_to_v9(deepcopy(expected_eight))))))))
    assert record == CampaignRecord.model_validate(expected_current)
    assert legacy == json.loads(LEGACY['campaigns']['full_survey'])
    assert historical_six['migrations'] == UPGRADES
    assert record.migrations == [*UPGRADES, cs.RECORD_V6_TO_V7, cs.RECORD_V7_TO_V8, cs.RECORD_V8_TO_V9, cs.RECORD_V9_TO_V10, cs.RECORD_V10_TO_V11, cs.RECORD_V11_TO_V12, cs.RECORD_V12_TO_V13, cs.RECORD_V13_TO_V14, cs.RECORD_V14_TO_V15]
    assert record.schema_version == cs.CURRENT_SCHEMA == 15
    assert record.packages[0].model_dump() == dict(id=legacy['package_id'], version=legacy['package_version'],
                                                  fingerprint=legacy['package_fingerprint'])
    assert session.state.quests == legacy['snapshot']['state']['quests']
    assert session.state.campaign_facts == set()
    # Reading/resuming never rewrites the stored source.
    assert stored(tmp_path, record_id) == LEGACY['campaigns']['full_survey']
    go(session, 'loc.bm.harbor')
    written = json.loads(stored(tmp_path, record_id))
    assert written['schema_version'] == cs.CURRENT_SCHEMA == 15
    assert written['packages'] == [record.packages[0].model_dump()]
    assert CampaignRecord.model_validate(written).snapshot.state == session.state
    assert CampaignRecord.model_validate(written).snapshot.rng.as_tuple() == session.rng_state()
    assert 'package_id' not in written


def test_district_join_appends_pin_and_state_without_touching_the_opening(tmp_path):
    record_id = install(tmp_path, 'full_survey')
    before = CampaignStore(tmp_path).get(record_id)
    joined = join(tmp_path, record_id)
    assert joined.revision == before.revision + 1
    assert joined.packages[0] == before.packages[0]  # the opening pin is never rewritten
    assert joined.packages[1] == pin(district())
    from adventure.campaign_state import CURRENT_SCHEMA, RECORD_V6_TO_V7, RECORD_V7_TO_V8, RECORD_V8_TO_V9, RECORD_V9_TO_V10, RECORD_V10_TO_V11, RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15
    assert joined.schema_version == CURRENT_SCHEMA == 15
    assert joined.migrations == [*UPGRADES, RECORD_V6_TO_V7, RECORD_V7_TO_V8, RECORD_V8_TO_V9, RECORD_V9_TO_V10, RECORD_V10_TO_V11, RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15, join_migration('blackmarsh_undercastle', 1)]
    assert joined.snapshot.rng == before.snapshot.rng and joined.precombat == before.precombat
    assert joined.snapshot.state.native_corpse_stamps == before.snapshot.state.native_corpse_stamps == {}
    assert joined.snapshot.state.scene_positions == before.snapshot.state.scene_positions == {}
    assert joined.snapshot.state.native_scene_receipts == before.snapshot.state.native_scene_receipts == {}
    old, new = before.snapshot.state, joined.snapshot.state
    for key in ('quests', 'flags', 'sources', 'caches', 'encounters', 'actor_outcomes'):
        assert {k: v for k, v in getattr(new, key).items() if k in getattr(old, key)} == getattr(old, key)
    assert new.party == old.party and new.elapsed_rounds == old.elapsed_rounds
    assert new.quests['quest.bmu.chart'] == 'unavailable' and new.quests['quest.bmu.papers'] == 'unavailable'
    assert {'loc.bmu.gate', 'loc.bmu.dax'} <= new.known_locations
    assert new.encounters['encounter.bmu.ossuary'] == 'unresolved'
    assert CampaignStore(tmp_path).get(record_id) == joined
    published_payload = stored(tmp_path, record_id)
    assert CampaignRecord.model_validate_json(published_payload) == joined
    assert join(tmp_path, record_id) == joined  # idempotent: nothing new to pin
    assert stored(tmp_path, record_id) == published_payload


def test_joined_legacy_expedition_reaches_the_undercastle(tmp_path):
    record_id = install(tmp_path, 'full_survey')
    join(tmp_path, record_id)
    session = resume(tmp_path, record_id)
    assert session.state.location == 'loc.bm.temple'
    talk(session, 'actor.bm.mara')
    labels = [a.label.id for a in session.view().actions]
    assert 'bmu.choice.request_recommendation' in labels
    assert labels.index('bmu.choice.request_recommendation') > labels.index('bm.choice.history')
    view = act(session, 'action.bmu.request_recommendation')
    assert [m.id for m in view.messages] == ['bmu.mara.recommendation']
    assert session.state.campaign_facts == {'fact.bm.temple_recommendation'}
    assert 'bmu.choice.request_recommendation' not in [a.label.id for a in session.view().actions]
    go(session, 'loc.bm.harbor')
    assert {'loc.bmu.gate', 'loc.bmu.dax'} <= {e.destination for e in session.view().exits}
    go(session, 'loc.bmu.gate')
    assert 'loc.bmu.stair' not in {e.destination for e in session.view().exits}
    talk(session, 'actor.bmu.ilvaren')
    assert session.state.quests['quest.bmu.chart'] == 'offered'
    act(session, 'action.bmu.accept_commission')
    assert session.state.campaign_facts == {'fact.bm.temple_recommendation', 'fact.bmu.admitted'}
    assert session.state.quests['quest.bmu.papers'] == 'active'
    go(session, 'loc.bmu.stair')
    act(session, 'action.bmu.chart_stair')
    restarted = resume(tmp_path, record_id)
    assert restarted.state == session.state and restarted.rng_state() == session.rng_state()


def test_refused_survey_gets_dialogue_only(tmp_path):
    record_id = install(tmp_path, 'refused_survey')
    join(tmp_path, record_id)
    session = resume(tmp_path, record_id)
    talk(session, 'actor.bm.mara')
    before = session.state
    labels = [a.label.id for a in session.view().actions]
    assert 'bmu.choice.request_recommendation' not in labels
    view = act(session, 'action.bmu.ask_further_work')
    assert [m.id for m in view.messages] == ['bmu.mara.no_recommendation']
    after = session.state
    assert (after.quests, after.campaign_facts, after.party, after.elapsed_rounds) == (
        before.quests, before.campaign_facts, before.party, before.elapsed_rounds)
    with pytest.raises(IntentError):
        act(session, 'action.bmu.request_recommendation')


def test_true_subprocess_restart_preserves_a_joined_campaign(tmp_path):
    record_id = install(tmp_path, 'full_survey')
    join(tmp_path, record_id)
    session = resume(tmp_path, record_id)
    talk(session, 'actor.bm.mara')
    act(session, 'action.bmu.request_recommendation')
    before = session.saved_record()
    script = """
import sys
from pathlib import Path
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from campaign_packages import package, undercastle_development_package
root, identity = sys.argv[1:]
ir, catalog, bindings, _ = package()
s = CampaignSession.resume(CampaignStore(Path(root)), identity, ir, catalog=catalog, bindings=bindings,
                           districts=[undercastle_development_package()])
print(s.saved_record().model_dump_json())
route = next(r.id for r in s.program.routes if {r.start, r.end} == {'loc.bm.temple', 'loc.bm.harbor'})
s.travel(route, expected_revision=s.state.revision)
route = next(r.id for r in s.program.routes if {r.start, r.end} == {'loc.bm.harbor', 'loc.bmu.gate'})
s.travel(route, expected_revision=s.state.revision)
"""
    result = subprocess.run([sys.executable, '-c', script, str(tmp_path), record_id],
                            cwd=ROOT / 'engine-backend', capture_output=True, text=True, timeout=90)
    assert result.returncode == 0, result.stderr
    assert CampaignRecord.model_validate_json(result.stdout) == before
    restored = resume(tmp_path, record_id)
    assert restored.state.location == 'loc.bmu.gate'
    assert restored.state.campaign_facts == {'fact.bm.temple_recommendation'}
    assert restored.saved_record().packages == before.packages
    with pytest.raises(CampaignConflict):
        go(session, 'loc.bm.harbor')  # the pre-restart owner is stale


def test_join_is_deferred_during_interrupted_combat_then_joins_after_recovery(tmp_path):
    record_id = install(tmp_path, 'interrupted_combat')
    with pytest.raises(JoinDeferred):
        join(tmp_path, record_id)
    assert stored(tmp_path, record_id) == LEGACY['campaigns']['interrupted_combat']
    with pytest.raises(IntentError, match='interrupted_combat_requires_explicit_recovery'):
        resume(tmp_path, record_id, districts=[])
    recovered = resume(tmp_path, record_id, districts=[], recover_interrupted=True)
    assert recovered.state.mode == 'explore'
    joined = join(tmp_path, record_id)
    assert [p.id for p in joined.packages] == ['blackmarsh_opening', 'blackmarsh_undercastle']


def _unknown_target(data):
    data['extends'][0]['locations'].append({'id': 'loc.bm.nowhere', 'site': 'site.bm.castle',
                                            'name': {'text_id': 'bm.name.harbor'}})


def _duplicate_identity(data):
    data.setdefault('flags', []).append({'id': 'flag.bm.rack_cleared', 'evidence': data['sites'][0]['evidence']})


def _wrong_version(data):
    data['extends'][0]['package_version'] = 2


@pytest.mark.parametrize('mutate', [_unknown_target, _duplicate_identity, _wrong_version])
def test_refused_join_leaves_the_source_record_untouched(tmp_path, mutate):
    record_id = install(tmp_path, 'full_survey')
    broken = Package.of(variant(mutate), load_catalog('blackmarsh_undercastle'), district().bindings)
    with pytest.raises(RecordUnavailable, match='district_join_refused'):
        join(tmp_path, record_id, [broken])
    assert stored(tmp_path, record_id) == LEGACY['campaigns']['full_survey']


def test_other_campaign_packages_never_join(tmp_path):
    record_id = install(tmp_path, 'full_survey')
    data = fixture_data()
    data['campaign'] = 'another_campaign'
    other = Package.of(c2.Candidate.model_validate(data), load_catalog('blackmarsh_undercastle'))
    assert join(tmp_path, record_id, [other]).packages == CampaignStore(tmp_path).get(record_id).packages
    assert stored(tmp_path, record_id) == LEGACY['campaigns']['full_survey']


def test_stale_writer_during_join_is_rejected_and_keeps_the_winner(tmp_path):
    record_id = install(tmp_path, 'full_survey')

    class Racing(CampaignStore):
        def migrate(self, record, *, expected_revision):
            winner = resume(tmp_path, record_id, districts=[])
            go(winner, 'loc.bm.harbor')  # an independent writer commits first
            return super().migrate(record, expected_revision=expected_revision)

    with pytest.raises(CampaignConflict):
        join_districts(Racing(tmp_path), record_id, primary_package(), [district()])
    after = CampaignStore(tmp_path).get(record_id)
    assert len(after.packages) == 1 and after.snapshot.state.location == 'loc.bm.harbor'


def test_storage_fault_during_join_rolls_back(tmp_path, monkeypatch):
    record_id = install(tmp_path, 'full_survey')

    def fail(self, connection, record, expected_revision):
        connection.execute('UPDATE campaigns SET payload=? WHERE id=?', ('{broken', record.id))
        raise sqlite3.OperationalError('disk I/O error')

    monkeypatch.setattr(CampaignStore, '_write', fail)
    with pytest.raises(RecordUnavailable, match='preserved'):
        join(tmp_path, record_id)
    monkeypatch.undo()
    assert stored(tmp_path, record_id) == LEGACY['campaigns']['full_survey']


def test_damaged_legacy_payload_cannot_migrate(tmp_path):
    record_id = install(tmp_path, 'full_survey')
    data = json.loads(LEGACY['campaigns']['full_survey'])
    del data['package_fingerprint']
    damaged = json.dumps(data)
    with sqlite3.connect(CampaignStore(tmp_path).path) as db:
        db.execute('UPDATE campaigns SET payload=? WHERE id=?', (damaged, record_id))
    with pytest.raises(RecordUnavailable, match='preserved'):
        join(tmp_path, record_id)
    with pytest.raises(RecordUnavailable, match='preserved'):
        resume(tmp_path, record_id, districts=[])
    assert stored(tmp_path, record_id) == damaged


@pytest.mark.parametrize('field', ['campaign_facts', 'packages'])
def test_v1_payload_with_later_fields_is_damage_not_a_migration(tmp_path, field):
    data = json.loads(LEGACY['campaigns']['full_survey'])
    if field == 'campaign_facts':
        data['snapshot']['state']['campaign_facts'] = ['fact.bmu.admitted']
    else:
        data['packages'] = []
    with pytest.raises(ValueError):
        CampaignRecord.model_validate(data)


def test_resume_requires_the_exact_pinned_district(tmp_path):
    record_id = install(tmp_path, 'full_survey')
    join(tmp_path, record_id)
    before = stored(tmp_path, record_id)
    with pytest.raises(RecordUnavailable, match='campaign_package_missing'):
        resume(tmp_path, record_id, districts=[])
    changed = Package.of(district().ir, district().catalog,
                         district().bindings.model_copy(update={'navigation': {}}))
    with pytest.raises(RecordUnavailable, match='campaign_package_mismatch'):
        resume(tmp_path, record_id, districts=[changed])
    assert stored(tmp_path, record_id) == before


def test_store_rejects_rewritten_pins_and_marker_free_migrations(tmp_path):
    record_id = install(tmp_path, 'full_survey')
    store = CampaignStore(tmp_path)
    record = store.get(record_id)
    data = record.model_dump(mode='json')
    data['revision'] += 1
    data['snapshot']['state']['revision'] += 1
    rewritten = deepcopy(data)
    rewritten['packages'][0]['fingerprint'] = 'b' * 64
    appended = deepcopy(data)
    appended['packages'].append(pin(district()).model_dump())
    with pytest.raises(CampaignConflict, match='immutable'):
        store.put(CampaignRecord.model_validate(appended), expected_revision=record.revision)
    with pytest.raises(CampaignConflict, match='append'):
        store.migrate(CampaignRecord.model_validate(rewritten), expected_revision=record.revision)
    with pytest.raises(CampaignConflict, match='append'):
        store.migrate(CampaignRecord.model_validate(appended), expected_revision=record.revision)
    assert stored(tmp_path, record_id) == LEGACY['campaigns']['full_survey']


def test_new_campaigns_pin_registered_districts_from_the_start(tmp_path):
    from test_district import heroes
    ir, catalog, bindings, _ = package()
    session = CampaignSession.create(CampaignStore(tmp_path), ir, heroes(), catalog=catalog,
                                     bindings=bindings, districts=[district()], rng=random.Random(4))
    record = session.saved_record()
    assert [p.id for p in record.packages] == ['blackmarsh_opening', 'blackmarsh_undercastle']
    assert record.migrations == []
    assert session.state.quests['quest.bmu.chart'] == 'unavailable'
    assert join(tmp_path, session.instance_id) == record


# ------------------------------------------------------ negative validation

def _write_survey(data):
    action = next(a for a in data['actions'] if a['id'] == 'action.bmu.request_recommendation')
    action['resolution']['result']['effects'].append(
        {'op': 'transition_quest', 'quest': 'quest.bm.survey', 'from_states': ['full'], 'to_state': 'partial'})


def _write_imported_fact(data):
    data['extends'][0]['campaign_facts'] = ['fact.bm.elsewhere']
    action = next(a for a in data['actions'] if a['id'] == 'action.bmu.request_recommendation')
    action['resolution']['result']['effects'].append({'op': 'set_campaign_fact', 'fact': 'fact.bm.elsewhere'})


def _write_opening_flag(data):
    action = next(a for a in data['actions'] if a['id'] == 'action.bmu.request_recommendation')
    action['resolution']['result']['effects'].append({'op': 'set_flag', 'flag': 'flag.bm.rack_cleared', 'value': True})


def _learn_opening_fact(data):
    action = next(a for a in data['actions'] if a['id'] == 'action.bmu.request_recommendation')
    action['resolution']['result']['effects'].append({'op': 'learn', 'fact': 'observation.bm.lower'})


def _read_undeclared_status(data):
    scene = next(s for s in data['scenes'] if s['id'] == 'scene.bmu.temple_unfiled')
    scene['requires'] = {'op': 'quest_status', 'quest': 'quest.bm.survey', 'states': ['active']}


def _imported_route(data):
    data['routes'].append({**data['routes'][0], 'id': 'route.bmu.bad', 'end': 'loc.bm.temple',
                           'outbound_label': {'text_id': 'bmu.name.gate'}})


def _encounter_at_import(data):
    data['encounters'][1]['location'] = 'loc.bm.temple'


def _speaker_elsewhere(data):
    data['extends'][0]['actors'][0]['location'] = 'loc.bm.harbor'


def _greeting_on_import(data):
    scene = next(s for s in data['scenes'] if s['id'] == 'scene.bmu.temple_request')
    scene['on_talk'] = [{'op': 'transition_quest', 'quest': 'quest.bm.survey',
                         'from_states': ['full'], 'to_state': 'partial'}]


@pytest.mark.parametrize('mutate,message', [
    (_write_survey, 'cross-package write'), (_write_imported_fact, 'cross-package write'),
    (_write_opening_flag, 'unknown flags ID'), (_learn_opening_fact, 'unknown facts ID'),
    (_read_undeclared_status, 'undeclared imported status'), (_imported_route, 'one endpoint owned'),
    (_encounter_at_import, 'unknown locations ID'), (_speaker_elsewhere, 'speaker is not at'),
    (_greeting_on_import, 'cross-package write'),
])
def test_standalone_validation_rejects_cross_package_writes_and_bad_imports(mutate, message):
    with pytest.raises(CandidateError, match=message):
        validate_candidate_v2(variant(mutate), load_catalog('blackmarsh_undercastle'))


def _location_site(data):
    data['extends'][0]['locations'][1]['site'] = 'site.bm.lighthouse'
    data['extends'][0]['sites'].append('site.bm.lighthouse')


def _location_name(data):
    data['extends'][0]['locations'][1]['name'] = {'text_id': 'bm.name.harbor'}


def _actor_moved(data):
    data['extends'][0]['actors'][0]['location'] = 'loc.bm.harbor'
    for scene in data['scenes']:
        if scene.get('speaker') == 'actor.bm.mara':
            scene['location'] = 'loc.bm.harbor'
    for action in data['actions']:
        if action.get('speaker') == 'actor.bm.mara':
            action['location'] = 'loc.bm.harbor'
    for service in data.get('services', []):
        service['location'] = 'loc.bm.harbor'


def _unknown_status(data):
    data['extends'][0]['quests'][0]['states'].append('forgotten')
    scene = next(s for s in data['scenes'] if s['id'] == 'scene.bmu.temple_unfiled')
    scene['requires']['states'].append('forgotten')


def _unknown_package(data):
    data['extends'][0]['package'] = 'blackmarsh_elsewhere'


def _unknown_fact(data):
    data['extends'][0]['campaign_facts'] = ['fact.bm.never_declared']


@pytest.mark.parametrize('mutate,message', [
    (_unknown_target, 'unknown extension target loc.bm.nowhere'),
    (_location_site, 'is in site.bm.castle'), (_location_name, 'is named bm.name.temple'),
    (_actor_moved, 'is at loc.bm.temple'), (_unknown_status, "has no status \\['forgotten'\\]"),
    (_wrong_version, 'expects version 2'), (_unknown_package, 'not an earlier pinned package'),
    (_unknown_fact, 'unknown extension target fact.bm.never_declared'),
])
def test_composition_rejects_unknown_extension_targets(mutate, message):
    broken = Package.of(variant(mutate), load_catalog('blackmarsh_undercastle'))
    with pytest.raises(CompositionError, match=message):
        compose([primary_package(), broken])


def test_dependency_order_and_contract_version_are_required():
    with pytest.raises(CompositionError, match='not an earlier pinned package'):
        compose([district(), primary_package()])
    with pytest.raises(CompositionError, match='v2 extension contract'):
        compose([district(), primary_package()])


def test_copied_speaker_profiles_must_stay_identical():
    opening, undercastle = load_catalog('blackmarsh_opening'), load_catalog('blackmarsh_undercastle')
    assert speaker_profile_issues([opening, undercastle]) == []
    changed = undercastle.model_copy(deep=True)
    mara = next(p for p in changed.speakers if p.id == 'actor.bm.mara')
    mara.characterization += ' Revised.'
    assert speaker_profile_issues([opening, changed]) == [
        'catalog blackmarsh_undercastle: speaker profile actor.bm.mara differs from catalog blackmarsh_opening']


def test_district_session_never_lets_one_package_write_another(tmp_path):
    from test_district import heroes
    ir, catalog, bindings, _ = package()
    session = DistrictSession(ir, heroes(), catalog=catalog, bindings=bindings, districts=[district()])
    owner = session.program.owner
    assert owner['quest.bm.survey'] == 'blackmarsh_opening'
    assert owner['quest.bmu.chart'] == owner['fact.bm.temple_recommendation'] == 'blackmarsh_undercastle'
    for action in session.program.actions:
        if owner[action.id] != 'blackmarsh_undercastle':
            continue
        resolution = action.resolution
        results = [resolution.result] if hasattr(resolution, 'result') else [resolution.success, resolution.failure]
        for result in results:
            for effect in result.effects:
                target = next((getattr(effect, k) for k in ('quest', 'flag', 'fact', 'event', 'source',
                                                              'cache', 'encounter') if hasattr(effect, k)), None)
                assert target is None or owner[target] == 'blackmarsh_undercastle', (action.id, target)
