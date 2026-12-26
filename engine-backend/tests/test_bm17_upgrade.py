"""BM17: undercastle@3 (study-side statue erratum) and the upgrade-district-v1 migration.

Legacy inputs are genuine payloads written by the BM15 engine through the public
API (tests/fixtures/bm15_saves.json; only the ossuary outcome was seeded, as
labelled there). The statue follows SRD 5.2 Gameplay Toolbox → Traps →
Fire-Casting Statue (rules/SRD_CC_v5.2.pdf) with the contract-v2 per-crossing
reset; nothing here changes its numbers. See NOTICE.
"""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest
import yaml

import campaign_packages
from adventure import candidate_v4 as c4
from adventure import district_devices as devices
from adventure.campaign import CampaignSession, UpgradeDeferred, pin, upgrade_districts
from adventure.campaign_state import CampaignRecord, upgrade_migration
from adventure.campaign_store import CampaignConflict, CampaignStore
from adventure.candidate_validation import CandidateError
from adventure.candidate_v4_validation import validate_candidate_v4
from adventure.composition_current import Package
from adventure.text_assets import TextCatalog
from adventure.text_supplements import load_supplemented
from srd.carried_light import PACK_LIGHTS
from adventure import district_services as services
from campaign_manual_saves import ManualStore
from campaign_packages import (district_upgrades, package, primary_package, readable_districts,
                               registered_districts, retired_undercastle_package, undercastle_package)
from persist import get_store
from storage_records import RecordUnavailable
from test_campaign_api import client, current, start  # noqa: F401 (fixture)
from test_session_runtime import Tab
from test_undercastle_api import do, go

ROOT = Path(__file__).resolve().parents[2]
BM15 = json.loads((Path(__file__).parent / 'fixtures/bm15_saves.json').read_text(encoding='utf-8'))
STATUE = 'trap.bmu.statue'
MARKER = 'upgrade-district-v1:blackmarsh_undercastle@2->3'
MIRRORS = {'action.bmu.search_passage_study', 'action.bmu.deface_study', 'action.bmu.wedge_study'}


def install(root, name):
    """Insert a genuine BM15 row exactly as that engine stored it."""
    payload = BM15['campaigns'][name]
    data = json.loads(payload)
    with sqlite3.connect(CampaignStore(root).path) as db:
        db.execute('INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)',
                   (data['id'], data['party_id'], data['revision'], payload))
    return data['id']


def install_manual(root, name):
    payload = BM15['manual_saves'][name]
    data = json.loads(payload)
    with sqlite3.connect(ManualStore(root).path) as db:
        db.execute('INSERT INTO saves VALUES (?, ?)', (data['summary']['id'], payload))
    return data['summary']['id']


def stored(root, record_id):
    with sqlite3.connect(CampaignStore(root).path) as db:
        return db.execute('SELECT payload FROM campaigns WHERE id=?', (record_id,)).fetchone()[0]


def upgrade(root, record_id, upgrades=None, store=None):
    return upgrade_districts(store or CampaignStore(root), record_id, primary_package(), registered_districts(),
                             district_upgrades() if upgrades is None else upgrades)


def resume(root, record_id, **kwargs):
    ir, catalog, bindings, _ = package()
    return CampaignSession.resume(CampaignStore(root), record_id, ir, catalog=catalog, bindings=bindings,
                                  districts=readable_districts(), **kwargs)


def act(session, action_id, **kwargs):
    return session.execute(action_id, expected_revision=session.state.revision, **kwargs)


def cross(session, destination, **kwargs):
    route = next(r.id for r in session.program.routes if {r.start, r.end} == {session.state.location, destination})
    return session.travel(route, expected_revision=session.state.revision, **kwargs)


def offered(session):
    return {a.id for a in session.view().actions}


def search_until(session, action, tier, limit=12):
    for _ in range(limit):
        if tier in session.state.traps[STATUE].found:
            return
        act(session, action)
    raise AssertionError(f'{tier} not found in {limit} searches')


def ensure_light(session):
    """A downed torch-bearer leaves the party dark (BM15 fixture: the sorcerer).
    Another conscious hero unpacks and lights their own pack light, as a player would."""
    if services.has_light(session.state, 10):
        return
    for key, record in session.state.party.records.items():
        pack = next((c.id for c in record.carried if c.id in PACK_LIGHTS), None)
        if pack is None or not services.eligible(session.state, key):
            continue
        light = next(iter(k for k in PACK_LIGHTS[pack] if k not in {'oil', 'tinderbox'}))
        session.light('unpack', key, pack, expected_revision=session.state.revision)
        session.equip(key, 'main_hand', light, expected_revision=session.state.revision)
        session.light('ignite', key, light, expected_revision=session.state.revision)
        return
    raise AssertionError('no conscious hero can light a pack light')


def hp(session):
    return {key: unit.hp for key, unit in session.state.party.units.items()}


# ------------------------------------------------------------- the package

def test_revision_three_is_run01_plus_the_recorded_erratum():
    sys.path.insert(0, str(ROOT / 'scripts'))
    from check_undercastle_erratum import check
    assert check() == []
    retired, current_ = retired_undercastle_package(), undercastle_package()
    assert (retired.ir.schema_version, retired.ir.package_version) == (3, 2)
    assert (current_.ir.schema_version, current_.ir.package_version) == (4, 3)
    # Only the three mirrors and their scenes are new; nothing is removed.
    for table in ('actions', 'scenes', 'traps', 'encounters', 'rewards', 'containers', 'caches', 'routes'):
        old, new = ({r.id for r in getattr(p.ir, table)} for p in (retired, current_))
        assert old <= new
    assert {a.id for a in current_.ir.actions} - {a.id for a in retired.ir.actions} == MIRRORS
    old_trap = retired.ir.traps[0].model_dump(exclude={'adaptation'})
    new_trap = current_.ir.traps[0].model_dump(exclude={'adaptation', 'access'})
    assert old_trap == new_trap and current_.ir.traps[0].access == 'route_ends'


def test_bm15_pins_still_name_the_retired_package_exactly():
    retired = pin(retired_undercastle_package())
    for payload in BM15['campaigns'].values():
        assert CampaignRecord.model_validate_json(payload).packages[1] == retired


def test_route_end_access_is_opt_in():
    for package_, study_ok in ((retired_undercastle_package(), False), (undercastle_package(), True)):
        program = CampaignSession(primary_package().ir, _party(), catalog=primary_package().catalog,
                                  bindings=primary_package().bindings, districts=[package_]).program
        statue, needle = (next(t for t in program.traps if t.id == key) for key in (STATUE, 'trap.bmu.needle'))
        assert devices.trap_accessible(program, statue, 'loc.bmu.gallery')
        assert devices.trap_accessible(program, statue, 'loc.bmu.study') is study_ok
        assert not devices.trap_accessible(program, statue, 'loc.bmu.ossuary')
        assert not devices.trap_accessible(program, needle, 'loc.bmu.gallery')


def _party():
    return CampaignRecord.model_validate_json(BM15['campaigns']['gallery_glyph_found']).snapshot.state.party


# ------------------------------------------------------------- contract v4

_R3_RAW = None


def r3_data():
    global _R3_RAW
    if _R3_RAW is None:
        from adventure.loader import read_yaml_fast
        _R3_RAW = read_yaml_fast(campaign_packages.UNDERCASTLE)
    return deepcopy(_R3_RAW)


def validate(data):
    from adventure.loader import load_supplemented_fast
    ir = c4.Candidate.model_validate(data)
    validate_candidate_v4(ir, load_supplemented_fast(ir.text_catalog, ir.text_supplements))


def _row(data, table, key):
    return next(r for r in data[table] if r['id'] == key)


def _slow_mirror(data):
    _row(data, 'actions', 'action.bmu.wedge_study')['duration_rounds'] = 20


def _mirror_in_gallery(data):
    _row(data, 'actions', 'action.bmu.search_passage_study')['location'] = 'loc.bmu.gallery'


def _mirror_of_chart(data):
    _row(data, 'actions', 'action.bmu.deface_study')['mirror_of'] = 'action.bmu.chart_study'


def _local_statue(data):
    _row(data, 'traps', STATUE)['access'] = 'own_location'


def _remote_needle(data):
    _row(data, 'traps', 'trap.bmu.needle')['access'] = 'route_ends'


def _unshown_mirror(data):
    _row(data, 'scenes', 'scene.bmu.study_wedge')['actions'] = []


def _mirror_in_own_scene(data):
    _row(data, 'scenes', 'scene.bmu.study_search')['actions'].append('action.bmu.wedge_study')


def _unmarked_remote_action(data):
    del _row(data, 'actions', 'action.bmu.search_passage_study')['mirror_of']


def _unknown_label(data):
    _row(data, 'actions', 'action.bmu.wedge_study')['label'] = {'text_id': 'bmu.choice.nowhere'}


@pytest.mark.parametrize('mutate,message', [
    (_slow_mirror, 'must repeat action.bmu.wedge exactly'),
    (_mirror_in_gallery, 'other end of route.bmu.gallery_study'),
    (_mirror_of_chart, 'only a search/disarm action'),
    (_local_statue, 'not a route_ends trap'),
    (_remote_needle, 'route_ends needs a route trigger'),
    (_unshown_mirror, 'exactly one mirror scene'),
    (_mirror_in_own_scene, "unknown actions ID 'action.bmu.wedge_study'"),
    # The frozen v3 rule still governs anything that is not a declared mirror.
    (_unmarked_remote_action, 'trap search/disarm must be local'),
    (_unknown_label, 'approved label text'),
])
def test_v4_rejects_mirrors_that_differ_from_their_original(mutate, message):
    data = r3_data()
    validate(deepcopy(data))
    mutate(data)
    with pytest.raises((CandidateError, ValueError), match=message):
        validate(data)


def test_supplements_only_add_reviewed_text(tmp_path):
    base = (ROOT / 'content/text/blackmarsh_undercastle.yaml').read_text(encoding='utf-8')
    (tmp_path / 'supplements').mkdir()
    (tmp_path / 'blackmarsh_undercastle.yaml').write_text(base, encoding='utf-8')
    layer = yaml.safe_load((ROOT / 'content/text/supplements/blackmarsh_undercastle-r3.yaml').read_text(encoding='utf-8'))
    assert len(load_supplemented('blackmarsh_undercastle', [], tmp_path).assets) == 120
    replacing = deepcopy(layer)
    replacing['assets'][0]['id'] = 'bmu.choice.search_gallery'
    approved = TextCatalog.model_validate(replacing)  # a properly reviewed replacement is still refused
    replacing['assets'][0]['review']['digest'] = approved.digest(approved.assets[0])
    (tmp_path / 'supplements/replace.yaml').write_text(yaml.safe_dump(replacing), encoding='utf-8')
    with pytest.raises(ValueError, match='cannot replace'):
        load_supplemented('blackmarsh_undercastle', ['replace'], tmp_path)
    edited = deepcopy(layer)
    edited['assets'][0]['text'] = 'Search somewhere else (1 minute)'
    (tmp_path / 'supplements/stale.yaml').write_text(yaml.safe_dump(edited), encoding='utf-8')
    with pytest.raises(ValueError, match='stale text review'):
        load_supplemented('blackmarsh_undercastle', ['stale'], tmp_path)
    with pytest.raises(OSError):
        load_supplemented('blackmarsh_undercastle', ['missing'], tmp_path)


# ------------------------------------------------------------- both-side statue routes

def test_stranded_bm15_party_upgrades_then_makes_the_return_safe_from_the_study(tmp_path):
    record_id = install(tmp_path, 'study_stranded')
    before = CampaignRecord.model_validate_json(BM15['campaigns']['study_stranded'])
    migrated, steps = upgrade(tmp_path, record_id)
    assert [(old.ir.package_version, new.ir.package_version) for old, new in steps] == [(2, 3)]
    assert migrated.migrations == [*before.migrations, MARKER]
    assert migrated.revision == before.revision + 1
    assert migrated.packages[0] == before.packages[0] and migrated.packages[1] == pin(undercastle_package())
    assert migrated.snapshot.state.traps == before.snapshot.state.traps  # carried by stable ID
    expected = before.snapshot.state.model_copy(update={'revision': migrated.revision})
    assert migrated.snapshot.state == expected
    session = resume(tmp_path, record_id)
    assert session.state.location == 'loc.bmu.study' and session.state.traps[STATUE].triggers == 1
    assert offered(session) == set()  # the study is dark: the torch-bearer is down
    ensure_light(session)
    assert 'action.bmu.search_passage_study' in offered(session)
    assert not {'action.bmu.deface_study', 'action.bmu.wedge_study'} & offered(session)
    search_until(session, 'action.bmu.search_passage_study', 'plate')
    assert {'action.bmu.deface_study', 'action.bmu.wedge_study'} <= offered(session)
    act(session, 'action.bmu.wedge_study')
    assert session.state.traps[STATUE].status == 'disarmed'
    assert not {'action.bmu.deface_study', 'action.bmu.wedge_study'} & offered(session)
    health = hp(session)
    cross(session, 'loc.bmu.gallery')
    assert session.state.traps[STATUE].triggers == 1 and hp(session) == health


def test_both_sides_share_one_trap_record(tmp_path):
    record_id = install(tmp_path, 'gallery_glyph_found')
    upgrade(tmp_path, record_id)
    session = resume(tmp_path, record_id)
    assert session.state.traps[STATUE].found == ['glyph']
    assert 'action.bmu.deface' in offered(session) and not MIRRORS & offered(session)
    act(session, 'action.bmu.deface')
    health = hp(session)
    cross(session, 'loc.bmu.study')
    assert session.state.traps[STATUE].triggers == 0 and hp(session) == health
    ensure_light(session)
    assert 'action.bmu.search_passage_study' in offered(session)
    assert not {'action.bmu.deface_study', 'action.bmu.wedge_study'} & offered(session)


def test_glyph_found_from_the_study_is_defaced_from_the_study(tmp_path):
    record_id = install(tmp_path, 'study_stranded')
    upgrade(tmp_path, record_id)
    session = resume(tmp_path, record_id)
    ensure_light(session)
    search_until(session, 'action.bmu.search_passage_study', 'glyph')
    assert 'action.bmu.deface_study' in offered(session)
    act(session, 'action.bmu.deface_study')
    assert session.state.traps[STATUE].status == 'disarmed'
    assert [m.text_id for m in session.state.messages] == ['bmu.statue.defaced']
    health = hp(session)
    cross(session, 'loc.bmu.gallery')
    assert session.state.traps[STATUE].triggers == 1 and hp(session) == health
    assert not {'action.bmu.deface', 'action.bmu.wedge'} & offered(session)


def test_a_statue_already_wedged_stays_disarmed(tmp_path):
    record_id = install(tmp_path, 'statue_wedged')
    upgrade(tmp_path, record_id)
    session = resume(tmp_path, record_id)
    ensure_light(session)
    trap = session.state.traps[STATUE]
    assert (trap.status, trap.found, trap.triggers) == ('disarmed', ['glyph', 'plate'], 0)
    assert 'action.bmu.search_passage_study' in offered(session)
    assert not {'action.bmu.deface_study', 'action.bmu.wedge_study'} & offered(session)
    health = hp(session)
    cross(session, 'loc.bmu.gallery')
    assert session.state.traps[STATUE].triggers == 0 and hp(session) == health


def test_found_plate_from_the_study_warns_on_the_crossing(tmp_path):
    record_id = install(tmp_path, 'study_stranded')
    upgrade(tmp_path, record_id)
    session = resume(tmp_path, record_id)
    ensure_light(session)
    search_until(session, 'action.bmu.search_passage_study', 'plate')
    revision = session.state.revision
    with pytest.raises(Exception, match='confirm'):
        cross(session, 'loc.bmu.gallery')
    assert session.state.revision == revision and session.state.location == 'loc.bmu.study'


# ------------------------------------------------------------- deferral, refusal, faults

def test_upgrade_is_deferred_during_interrupted_combat_then_upgrades_after_recovery(tmp_path):
    record_id = install(tmp_path, 'pens_interrupted_combat')
    with pytest.raises(UpgradeDeferred):
        upgrade(tmp_path, record_id)
    assert stored(tmp_path, record_id) == BM15['campaigns']['pens_interrupted_combat']
    from adventure.district import IntentError
    with pytest.raises(IntentError, match='interrupted_combat_requires_explicit_recovery'):
        resume(tmp_path, record_id)
    recovered = resume(tmp_path, record_id, recover_interrupted=True)  # still the retired @2
    assert recovered.state.mode == 'explore'
    assert recovered.saved_record().packages[1] == pin(retired_undercastle_package())
    migrated, _ = upgrade(tmp_path, record_id)
    assert migrated.packages[1] == pin(undercastle_package()) and migrated.migrations[-1] == MARKER


def test_registered_records_and_other_packages_are_left_alone(tmp_path):
    record_id = install(tmp_path, 'study_stranded')
    upgrade(tmp_path, record_id)
    once = stored(tmp_path, record_id)
    record, steps = upgrade(tmp_path, record_id)
    assert steps == [] and stored(tmp_path, record_id) == once
    other = install(tmp_path, 'statue_wedged')
    record, steps = upgrade(tmp_path, other, upgrades=[])
    assert steps == [] and stored(tmp_path, other) == BM15['campaigns']['statue_wedged']


def _without_containers():
    new = undercastle_package()
    return Package(new.ir.model_copy(update={'containers': []}), new.catalog, new.bindings)


def _same_version():
    old = retired_undercastle_package()
    return Package(old.ir, old.catalog, old.bindings)


@pytest.mark.parametrize('successor,message', [
    (_without_containers, r"containers \['container.bmu.strongbox'\] missing"),
    (_same_version, 'no later version'),
])
def test_refused_upgrade_leaves_the_source_record_untouched(tmp_path, successor, message):
    record_id = install(tmp_path, 'study_stranded')
    with pytest.raises(RecordUnavailable, match=message):
        upgrade(tmp_path, record_id, upgrades=[(retired_undercastle_package(), successor())])
    assert stored(tmp_path, record_id) == BM15['campaigns']['study_stranded']


def test_stale_writer_during_upgrade_is_rejected_and_keeps_the_winner(tmp_path):
    record_id = install(tmp_path, 'gallery_glyph_found')

    class Racing(CampaignStore):
        def migrate(self, record, *, expected_revision):
            winner = resume(tmp_path, record_id)
            cross(winner, 'loc.bmu.ossuary')  # an independent writer commits first
            return super().migrate(record, expected_revision=expected_revision)

    with pytest.raises(CampaignConflict):
        upgrade(tmp_path, record_id, store=Racing(tmp_path))
    after = CampaignStore(tmp_path).get(record_id)
    assert after.packages[1] == pin(retired_undercastle_package())
    assert after.snapshot.state.location == 'loc.bmu.ossuary' and MARKER not in after.migrations


def test_storage_fault_during_upgrade_rolls_back(tmp_path, monkeypatch):
    record_id = install(tmp_path, 'study_stranded')

    def fail(self, connection, record, expected_revision):
        connection.execute('UPDATE campaigns SET payload=? WHERE id=?', ('{broken', record.id))
        raise sqlite3.OperationalError('disk I/O error')

    monkeypatch.setattr(CampaignStore, '_write', fail)
    with pytest.raises(RecordUnavailable, match='preserved'):
        upgrade(tmp_path, record_id)
    monkeypatch.undo()
    assert stored(tmp_path, record_id) == BM15['campaigns']['study_stranded']


def test_corrupt_record_cannot_upgrade(tmp_path):
    record_id = install(tmp_path, 'study_stranded')
    data = json.loads(BM15['campaigns']['study_stranded'])
    del data['snapshot']['state']['traps'][STATUE]['found']
    damaged = json.dumps(data)
    with sqlite3.connect(CampaignStore(tmp_path).path) as db:
        db.execute('UPDATE campaigns SET payload=? WHERE id=?', (damaged, record_id))
    with pytest.raises(RecordUnavailable, match='preserved'):
        upgrade(tmp_path, record_id)
    assert stored(tmp_path, record_id) == damaged


def test_store_accepts_a_pin_change_only_with_its_own_marker(tmp_path):
    record_id = install(tmp_path, 'study_stranded')
    store = CampaignStore(tmp_path)
    record = store.get(record_id)
    data = record.model_dump(mode='json')
    data['revision'] += 1
    data['snapshot']['state']['revision'] += 1
    data['packages'][1] = pin(undercastle_package()).model_dump()
    for markers, message in ((['join-district-v1:blackmarsh_undercastle@3'], 'own upgrade migration'),
                             ([upgrade_migration('blackmarsh_undercastle', 2, 4)], 'own upgrade migration'),
                             ([], 'append')):
        candidate = deepcopy(data)
        candidate['migrations'] = [*candidate['migrations'], *markers]
        with pytest.raises(CampaignConflict, match=message):
            store.migrate(CampaignRecord.model_validate(candidate), expected_revision=record.revision)
    primary = deepcopy(data)
    primary['packages'][1] = record.packages[1].model_dump()
    primary['packages'][0]['fingerprint'] = 'b' * 64
    # Appended after the record's own markers (BM20 adds record-v3-to-v4 on read).
    primary['migrations'] = [*primary['migrations'], upgrade_migration('blackmarsh_opening', 1, 2)]
    with pytest.raises(CampaignConflict, match='own upgrade migration'):
        store.migrate(CampaignRecord.model_validate(primary), expected_revision=record.revision)
    assert stored(tmp_path, record_id) == BM15['campaigns']['study_stranded']


def test_true_subprocess_restart_preserves_an_upgraded_campaign(tmp_path):
    record_id = install(tmp_path, 'study_stranded')
    upgrade(tmp_path, record_id)
    session = resume(tmp_path, record_id)
    ensure_light(session)
    act(session, 'action.bmu.search_passage_study')
    before = session.saved_record()
    script = """
import sys
from pathlib import Path
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from campaign_packages import package, readable_districts
root, identity = sys.argv[1:]
ir, catalog, bindings, _ = package()
s = CampaignSession.resume(CampaignStore(Path(root)), identity, ir, catalog=catalog, bindings=bindings,
                           districts=readable_districts())
print(s.saved_record().model_dump_json())
s.execute('action.bmu.search_passage_study', expected_revision=s.state.revision)
"""
    result = subprocess.run([sys.executable, '-c', script, str(tmp_path), record_id],
                            cwd=ROOT / 'engine-backend', capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    assert CampaignRecord.model_validate_json(result.stdout.strip().splitlines()[-1]) == before
    restored = resume(tmp_path, record_id)
    assert restored.state.traps[STATUE].searches == before.snapshot.state.traps[STATUE].searches + 1
    assert restored.saved_record().packages == before.packages
    with pytest.raises(CampaignConflict):
        act(session, 'action.bmu.search_passage_study')  # the pre-restart owner is stale


# ------------------------------------------------------------- player API

def api_light(tab):
    """The same relighting as ensure_light, through ordinary REST intents."""
    view = current(tab)
    for member in view['party']:
        record = member['record']
        pack = next((c['id'] for c in record['carried'] if c['id'] in PACK_LIGHTS), None)
        if pack is None or member['unit']['hp'] <= 0:
            continue
        light = next(iter(k for k in PACK_LIGHTS[pack] if k not in {'oil', 'tinderbox'}))
        from test_undercastle_api import send
        send(tab, {'type': 'light', 'operation': 'unpack', 'hero': record['id'], 'item': pack})
        send(tab, {'type': 'equip', 'hero': record['id'], 'slot': 'main_hand', 'item': light})
        return send(tab, {'type': 'light', 'operation': 'ignite', 'hero': record['id'], 'item': light})
    raise AssertionError('no conscious hero can light a pack light')


def notes(view):
    return [m['text'] for m in view['view']['messages'] if m['id'].startswith('player.note')]


def test_resume_upgrades_a_bm15_autosave_and_announces_it_once(client):
    root = get_store().root
    record_id = install(root, 'study_stranded')
    tab = Tab(client)
    response = tab.post(f'/campaigns/{record_id}/resume', {})
    assert response.status_code == 200, response.text
    view = response.json()
    record = CampaignStore(root).get(record_id)
    assert record.packages[1] == pin(undercastle_package()) and MARKER in record.migrations
    assert notes(view) == ['This expedition now uses the corrected undercastle. Your progress is unchanged. '
                           'The statue passage can now also be searched and disarmed from the study.']
    assert view['view']['actions'] == []  # dark: the torch-bearer is down
    view = api_light(tab)
    assert notes(view) == []  # the notice belonged to the upgrade revision only
    labels = {a['id']: a['label']['text'] for a in view['view']['actions']}
    assert labels['action.bmu.search_passage_study'] == 'Search the passage to the gallery (1 minute)'
    assert view['scene']['background_url'] == '/assets/blackmarsh/undercastle/study.png'
    do(tab, 'action.bmu.search_passage_study')
    response = tab.post(f'/campaigns/{record_id}/resume', {})
    assert notes(response.json()) == [] and CampaignStore(root).get(record_id).migrations.count(MARKER) == 1


def test_notice_does_not_reveal_an_unknown_trap(client):
    root = get_store().root
    record_id = install(root, 'pens_interrupted_combat')
    tab = Tab(client)
    assert tab.post(f'/campaigns/{record_id}/resume', {}).status_code == 409
    view = tab.post(f'/campaigns/{record_id}/resume', {'recover_interrupted': True}).json()
    assert CampaignStore(root).get(record_id).packages[1] == pin(retired_undercastle_package())
    assert notes(view) == []
    view = tab.post(f'/campaigns/{record_id}/resume', {}).json()
    assert CampaignStore(root).get(record_id).packages[1] == pin(undercastle_package())
    assert notes(view) == ['This expedition now uses the corrected undercastle. Your progress is unchanged.']


def test_load_game_upgrades_a_bm15_manual_save_as_a_new_branch(client):
    root = get_store().root
    save_id = install_manual(root, 'study_stranded')
    payload = BM15['manual_saves']['study_stranded']
    tab = Tab(client)
    response = tab.post(f'/campaign-saves/{save_id}/load', {})
    assert response.status_code == 200, response.text
    view = response.json()
    origin = json.loads(payload)['origin']['id']
    assert view['id'] != origin
    record = CampaignStore(root).get(view['id'])
    assert record.packages[1] == pin(undercastle_package()) and MARKER in record.migrations
    assert len(notes(view)) == 1
    view = api_light(tab)
    assert 'action.bmu.search_passage_study' in {a['id'] for a in view['view']['actions']}
    with sqlite3.connect(ManualStore(root).path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?', (save_id,)).fetchone()[0] == payload
    # Loading again forks again; each branch upgrades independently.
    again = tab.post(f'/campaign-saves/{save_id}/load', {}).json()
    assert again['id'] != view['id']


def test_wedged_manual_save_upgrades_and_stays_disarmed(client):
    root = get_store().root
    save_id = install_manual(root, 'statue_wedged')
    view = Tab(client).post(f'/campaign-saves/{save_id}/load', {}).json()
    record = CampaignStore(root).get(view['id'])
    assert record.snapshot.state.traps[STATUE].status == 'disarmed'
    assert not {'action.bmu.deface_study', 'action.bmu.wedge_study'} & {a['id'] for a in view['view']['actions']}


def test_combat_manual_save_stays_engine_bound_and_preserved(client):
    root = get_store().root
    save_id = install_manual(root, 'pens_combat')
    payload = BM15['manual_saves']['pens_combat']
    response = Tab(client).post(f'/campaign-saves/{save_id}/load', {})
    assert response.status_code == 400 and 'engine version' in response.json()['detail']
    with sqlite3.connect(ManualStore(root).path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?', (save_id,)).fetchone()[0] == payload
    assert CampaignStore(root).list_records() == []


def test_new_expeditions_pin_revision_three_without_migrations(client):
    view = start(Tab(client))
    record = CampaignStore(get_store().root).get(view['id'])
    assert record.packages[1] == pin(undercastle_package()) and record.migrations == []


# ------------------------------------------------------------- freeze records

def test_bm17_release_supersedes_bm15_and_keeps_the_rest_of_v3_frozen(tmp_path):
    sys.path.insert(0, str(ROOT / 'scripts'))
    import check_freeze_release
    release = ROOT / 'docs/adventures/blackmarsh/candidate-contract-v3-bm17-release.json'
    # Check the current tree against the latest recorded release, as root Verify does.
    target = 'docs/adventures/blackmarsh/candidate-contract-v3-freeze.json'
    latest = [path for path in sorted(release.parent.glob('*-release.json'))
              if json.loads(path.read_text(encoding='utf-8')).get('freeze') == target][-1]
    released = check_freeze_release.check(latest)
    assert {row['path'] for row in json.loads(release.read_text(encoding='utf-8'))['released']} <= set(released)
    assert 'engine-backend/adventure/district_devices.py' in released
    assert {'engine-backend/campaign_packages.py', 'engine-backend/campaign_player.py'} <= set(released)
    data = json.loads(release.read_text(encoding='utf-8'))
    data['released'] = [row for row in data['released'] if row['path'] != 'engine-backend/campaign_player.py']
    data['supersedes'] = str((ROOT / data['supersedes']).relative_to(ROOT).as_posix())
    shrunk = tmp_path / 'shrunk-release.json'
    shrunk.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError, match='supersedes'):
        check_freeze_release.check(shrunk)
    # A shared filename prefix cannot select the v3 release for v1. Keep
    # the original Rope release, then check the latest cumulative v1 release.
    v1 = 'docs/adventures/blackmarsh/candidate-contract-freeze.json'
    releases = [p for p in (ROOT / 'docs/adventures/blackmarsh').glob('*-release.json')
                if json.loads(p.read_text(encoding='utf-8')).get('freeze') == v1]
    rope = ROOT / 'docs/adventures/blackmarsh/candidate-contract-bm29b-world-release.json'
    assert rope in releases
    assert [row['path'] for row in json.loads(rope.read_text(encoding='utf-8'))['released']] == ['engine-backend/gear.py']
    v1_latest = sorted(releases)[-1]
    assert v1_latest != latest
    assert 'engine-backend/gear.py' in check_freeze_release.check(v1_latest)
