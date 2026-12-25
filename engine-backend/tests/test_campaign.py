"""BM06 disk/backend evidence, not normal-HUD or intended-party balance acceptance.

Rules are reused from SRD 5.2 (rules/SRD_CC_v5.2.pdf); see repository NOTICE.
Synthetic resource/defeat/fault probes are marked separately from normal intents.
"""
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys

import pytest

from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore, CampaignConflict
from adventure.district import IntentError
from adventure import candidate as c
from models import ConfirmDeploymentAction, SettleCombatAction
from storage_records import RecordUnavailable
from test_candidate import package, catalog
from test_district import opening, accept, execute, travel, heroes, ROOT
from test_district_combat_session import session_for, drive, combat_action


def campaign(tmp_path, run=1, seed=10):
    base = opening(run, seed=seed)
    return CampaignSession.create(CampaignStore(tmp_path), base.ir, base.state.party,
                                  rng=random.Random(seed))


def resume(session, root, **kwargs):
    return CampaignSession.resume(CampaignStore(root), session.instance_id, session.ir,
                                  catalog=session.catalog, bindings=session.bindings, **kwargs)


def equivalent(left, right):
    assert left.state == right.state
    assert left.rng_state() == right.rng_state()
    assert left.view() == right.view()
    assert left.party_id == right.party_id
    assert left.site_histories() == right.site_histories()


@pytest.mark.parametrize('run', range(1, 6))
def test_all_five_imports_return_restart_settlement_and_site_owner(tmp_path, run):
    session = campaign(tmp_path, run)
    party = session.state.party
    accept(session, supplies=False)
    assert session.state.party == party  # No entry/travel refill or purse.
    execute(session, 'exterior')
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'beacon')
    execute(session, 'beacon')
    travel(session, 'tower')
    travel(session, 'lower')
    execute(session, 'lower')
    restarted = resume(session, tmp_path)
    equivalent(session, restarted)
    histories = restarted.site_histories()
    assert len(histories) == 2
    assert {row.party_id for row in histories} == {session.party_id}
    assert {row.campaign_instance_id for row in histories} == {session.instance_id}
    assert sum(row.active for row in histories) == 1
    assert all('party' not in row.model_dump() for row in histories)
    for location in ['tower', 'landing', 'harbor', 'temple']:
        travel(restarted, location)
    execute(restarted, 'full')
    settled = resume(restarted, tmp_path)
    equivalent(settled, restarted)
    assert settled.state.party.currency_gp == party.currency_gp + 40
    assert [r.xp for r in settled.state.party.records.values()] == [325] * 4
    before = settled.saved_record()
    with pytest.raises(IntentError):
        execute(settled, 'full')
    assert settled.saved_record() == before
    travel(settled, 'harbor')
    travel(settled, 'landing')
    assert settled.state.encounters == restarted.state.encounters
    assert settled.state.actor_outcomes == restarted.state.actor_outcomes
    assert settled.state.claimed_rewards == restarted.state.claimed_rewards
    assert settled.state.party == restarted.state.party
    assert settled.state.elapsed_rounds == restarted.state.elapsed_rounds + 7210
    equivalent(settled, resume(settled, tmp_path))


@pytest.mark.parametrize('run', range(1, 6))
def test_all_five_owned_light_cache_source_transfer_and_delivery_survive_restart(tmp_path, run):
    from srd.carried_light import PACK_LIGHTS
    session = campaign(tmp_path, run)
    initial_gp = session.state.party.currency_gp
    accept(session)
    execute(session, 'exterior')
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'lower')
    execute(session, 'clear')
    travel(session, 'store')
    hero = 'hero-0'
    pack = next(i.id for i in session.state.party.records[hero].carried if i.id in PACK_LIGHTS)
    session.light('unpack', hero, pack, expected_revision=session.state.revision)
    session.equip(hero, 'main_hand', 'torch', expected_revision=session.state.revision)
    session.light('ignite', hero, 'torch', expected_revision=session.state.revision)
    execute(session, 'inspect_store')
    cache = session.state.caches['cache.bm.workbench']
    assert cache.attempted and len(cache.rolls) == 4
    execute(session, 'pickup')
    session.transfer_source('source.bm.supplies', 'hero-1', expected_revision=session.state.revision)
    restarted = resume(session, tmp_path)
    equivalent(session, restarted)
    assert restarted.state.sources['source.bm.supplies'].carrier == 'hero-1'
    if cache.revealed and cache.item:
        restarted.collect_cache('cache.bm.workbench', expected_revision=restarted.state.revision)
    for location in ['lower', 'tower', 'landing', 'harbor', 'temple']:
        travel(restarted, location)
    execute(restarted, 'partial', confirmed=True)
    restarted = resume(restarted, tmp_path)
    assert restarted.state.quests['quest.bm.supplies'] == 'active'
    execute(restarted, 'deliver')
    final = resume(restarted, tmp_path)
    equivalent(final, restarted)
    assert final.state.party.currency_gp == initial_gp + 23
    assert [r.xp for r in final.state.party.records.values()] == [150] * 4
    assert final.state.sources['source.bm.supplies'].status == 'consumed'
    before = final.saved_record()
    with pytest.raises(IntentError):
        execute(final, 'deliver')
    assert final.saved_record() == before


def test_current_party_resources_not_library_defaults_and_explicit_new_branch(tmp_path):
    base = session_for()
    party = base.state.party
    party.units['combat-hero-0'].hit_dice_spent = 1
    session = CampaignSession.create(CampaignStore(tmp_path), base.ir, party)
    restored = resume(session, tmp_path)
    equivalent(session, restored)
    assert restored.state.party == party
    # Explicit create branches current resources, but starts distinct world history.
    accept(session)
    execute(session, 'agree')
    branch = CampaignSession.create(CampaignStore(tmp_path), base.ir, session.state.party)
    assert branch.instance_id != session.instance_id and branch.party_id != session.party_id
    assert branch.state.party == session.state.party
    assert not branch.state.claimed_rewards and not branch.state.facts
    assert all(s == 'unresolved' for s in branch.state.encounters.values())
    assert len(CampaignStore(tmp_path).list_records()) == 2


def test_stale_travel_and_post_sql_failure_leave_disk_live_and_rng_unchanged(tmp_path, monkeypatch):
    session = campaign(tmp_path)
    old = resume(session, tmp_path)
    before, rng = old.state, old.rng_state()
    travel(session, 'temple')
    with pytest.raises(CampaignConflict):
        travel(old, 'temple')
    assert old.state == before and old.rng_state() == rng
    record = session.saved_record()
    write = session._store._write
    def fail(connection, record, revision):
        write(connection, record, revision)
        raise OSError('disk_failure_after_sql_before_commit')
    monkeypatch.setattr(session._store, '_write', fail)
    before, rng = session.state, session.rng_state()
    with pytest.raises(OSError):
        execute(session, 'accept')
    assert session.state == before and session.rng_state() == rng
    assert session.saved_record() == record == CampaignStore(tmp_path).get(session.instance_id)
    monkeypatch.setattr(session._store, '_write', write)
    execute(session, 'accept')
    equivalent(session, resume(session, tmp_path))


def test_failed_check_and_rest_window_continue_deterministically_after_restart(tmp_path):
    session = campaign(tmp_path, seed=2)
    accept(session)
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'lower')
    execute(session, 'investigate', hero='hero-0')
    assert not session.state.attempts['attempt.bm.rack'].success
    after = resume(session, tmp_path)
    equivalent(session, after)
    with pytest.raises(IntentError):
        execute(after, 'investigate', hero='hero-1')
    for location in ['tower', 'landing', 'harbor', 'temple']:
        travel(after, location)
    after.rest('short', expected_revision=after.state.revision)
    rested = resume(after, tmp_path)
    equivalent(after, rested)
    assert rested.state.short_rest_heroes
    travel(rested, 'harbor')
    assert not rested.state.short_rest_heroes


def optional_campaign(tmp_path):
    data = package()
    observe = next(a for a in data['actions'] if a['id'] == 'observe')
    observe['resolution'] = {'kind': 'skill_check', 'attempt': 'observe_attempt',
        'ability': 'intelligence', 'skill': 'investigation', 'dc': 10,
        'policy': 'selected_living_hero_once_per_party',
        'success': {'effects': [{'op': 'learn', 'fact': 'observation'}]}, 'failure': {'effects': []}}
    observe['duration_rounds'] = 10
    # Synthetic L2 fixture; paired identity fields, not an earned-level journey.
    records = heroes()
    records[0].class_level = 2
    session = CampaignSession.create(CampaignStore(tmp_path), c.Candidate.model_validate(data),
                                    records, catalog=catalog(), rng=random.Random(4))
    session.execute('accept', expected_revision=0)
    session.travel('door', expected_revision=1)
    return session


def test_pending_decision_restart_retains_baseline_and_same_roll_then_persists_choice(tmp_path):
    session = optional_campaign(tmp_path)
    before = session.saved_record()
    pending = session.execute('observe', expected_revision=2, hero='hero-0').pending_check
    assert pending
    assert CampaignStore(tmp_path).get(session.instance_id) == before
    after = resume(session, tmp_path)
    assert after.state == session.state and after.view().pending_check is None
    second = after.execute('observe', expected_revision=2, hero='hero-0').pending_check
    assert second and second.model_dump(exclude={'id'}) == pending.model_dump(exclude={'id'})
    after.decide_check(second.id, 'skip', expected_revision=2)
    equivalent(after, resume(after, tmp_path))
    with pytest.raises(CampaignConflict):
        session.decide_check(pending.id, 'use', expected_revision=2)


def test_stale_optional_intent_does_not_even_publish_a_pending_prompt(tmp_path):
    session = optional_campaign(tmp_path)
    old = resume(session, tmp_path)
    session.travel('door', expected_revision=2)
    with pytest.raises(CampaignConflict):
        old.execute('observe', expected_revision=2, hero='hero-0')
    assert old.view().pending_check is None


@pytest.mark.parametrize('deployment', [False, True])
def test_interrupted_combat_requires_explicit_whole_checkpoint_recovery(tmp_path, deployment):
    base = session_for()
    session = CampaignSession.create(CampaignStore(tmp_path), base.ir, base.state.party, rng=random.Random(7))
    accept(session)
    before, rng = session.state, session.rng_state()
    execute(session, 'attack', confirmed=True)
    assert session.saved_record().interrupted_combat
    if deployment:
        combat_action(session, ConfirmDeploymentAction())
    revision = session.state.revision
    with pytest.raises(IntentError, match='explicit_recovery'):
        resume(session, tmp_path)
    recovered = resume(session, tmp_path, recover_interrupted=True)
    expected = before.model_copy(update={'revision': revision + 1, 'messages': []})
    assert recovered.state == expected
    assert recovered.rng_state() == rng and recovered.combat_state() is None
    assert not recovered.saved_record().interrupted_combat
    with pytest.raises(CampaignConflict):
        combat_action(session, ConfirmDeploymentAction())


def test_real_seeded_combat_aftermath_is_durable_and_cannot_rewind_or_pay_twice(tmp_path, monkeypatch):
    base = session_for()
    session = CampaignSession.create(CampaignStore(tmp_path), base.ir, base.state.party, rng=random.Random(7))
    accept(session)
    execute(session, 'attack', confirmed=True)
    # Inject disk failure after the SQL that contains the real battle's callback.
    # Actual combat/actions still produce the result; no actors are removed.
    write = session._store._write
    def fail_callback(connection, record, revision):
        write(connection, record, revision)
        if record.snapshot.state.claimed_rewards:
            raise OSError('aftermath_commit_failed')
    monkeypatch.setattr(session._store, '_write', fail_callback)
    failed = {}
    def checked(action):
        previous, rng, disk = session.state, session.rng_state(), session.saved_record()
        arena = session.combat_state()
        try:
            combat_action(session, action)
        except OSError:
            assert session.state == previous and session.rng_state() == rng
            assert session.combat_state() == arena
            assert session.saved_record() == disk == CampaignStore(tmp_path).get(session.instance_id)
            failed['action'] = action
            raise
    with pytest.raises(OSError, match='aftermath_commit_failed'):
        drive(session, checked)
    monkeypatch.setattr(session._store, '_write', write)
    combat_action(session, failed['action'])
    assert session.state.mode == 'explore'
    restored = resume(session, tmp_path)
    equivalent(session, restored)
    assert len(restored.state.claimed_rewards) == 1
    assert restored.saved_record().precombat is None
    assert all(value == 'dead' for key, value in restored.state.actor_outcomes.items()
               if key in {'actor.bm.tavin', 'actor.bm.bera'})
    encounter = restored.ir.encounters[0].id
    restored.collect_salvage(encounter, 'shortsword', expected_revision=restored.state.revision)
    equivalent(restored, resume(restored, tmp_path))
    with pytest.raises(IntentError):
        restored.restore_precombat(expected_revision=restored.state.revision)
    with pytest.raises(IntentError):
        execute(restored, 'attack', confirmed=True)


def test_precombat_write_failure_never_publishes_deployment(tmp_path, monkeypatch):
    session = campaign(tmp_path)
    accept(session)
    before, rng, disk = session.state, session.rng_state(), session.saved_record()
    def fail(*args, **kwargs):
        raise OSError('checkpoint_unavailable')
    monkeypatch.setattr(session._store, 'put', fail)
    with pytest.raises(OSError):
        execute(session, 'attack', confirmed=True)
    assert session.state == before and session.rng_state() == rng
    assert session.combat_state() is None
    assert CampaignStore(tmp_path).get(session.instance_id) == disk


def test_synthetic_defeat_restart_and_explicit_recovery(tmp_path):
    session = campaign(tmp_path)
    accept(session)
    before, rng = session.state, session.rng_state()
    execute(session, 'attack', confirmed=True)
    combat_action(session, ConfirmDeploymentAction())
    # Synthetic terminal arena probe, not a played defeat journey.
    game = session._work.game
    for uid in before.party.units:
        game.units[uid].hp = 0
        game.units[uid].dead = True
    game._pending, game._playback_queue, game.initiative_ties = None, [], []
    game._check_combat_over()
    combat_action(session, SettleCombatAction())
    restored = resume(session, tmp_path)
    equivalent(session, restored)
    assert restored.state.mode == 'defeated'
    rev = restored.state.revision
    restored.restore_precombat(expected_revision=rev)
    assert restored.state == before.model_copy(update={'revision': rev + 1, 'messages': []})
    assert restored.rng_state() == rng
    equivalent(restored, resume(restored, tmp_path))


@pytest.mark.parametrize('change', ['package', 'bindings', 'index'])
def test_changed_package_or_bindings_or_runtime_index_rejected_without_rewrite(tmp_path, change):
    from adventure.district_state import Bindings, Dismiss
    session = campaign(tmp_path)
    before = CampaignStore(tmp_path).path.read_bytes()
    if change == 'package':
        ir = session.ir.model_copy(deep=True)
        ir.package_version += 1
        with pytest.raises(RecordUnavailable):
            CampaignSession.resume(CampaignStore(tmp_path), session.instance_id, ir)
    elif change == 'bindings':
        with pytest.raises(RecordUnavailable):
            CampaignSession.resume(CampaignStore(tmp_path), session.instance_id, session.ir,
                bindings=Bindings(navigation={'action.bm.leave_temple': Dismiss(kind='dismiss')}))
    else:
        route = next(iter(session.routes.values())).model_copy(deep=True)
        route.duration_rounds += 1
        session.routes[route.id] = route
        with pytest.raises(RecordUnavailable):
            travel(session, 'temple')
    assert CampaignStore(tmp_path).path.read_bytes() == before


@pytest.mark.parametrize('damage', ['carrier', 'quest', 'location', 'hero_build', 'missing_ledger',
                                   'missing_resource', 'malformed_party', 'invalid_rng',
                                   'missing_cache_collection', 'missing_stack_quantity', 'missing_rng_cache'])
def test_semantically_damaged_snapshot_is_preserved(tmp_path, damage):
    session = campaign(tmp_path)
    store = CampaignStore(tmp_path)
    data = session.saved_record().model_dump(mode='json')
    state = data['snapshot']['state']
    if damage == 'carrier':
        state['sources']['source.bm.supplies'] = {'status': 'carried', 'carrier': 'missing'}
    elif damage == 'quest':
        state['quests']['quest.bm.survey'] = 'unwritten'
    elif damage == 'location':
        state['location'] = 'absent'
    elif damage == 'hero_build':
        state['party']['units']['hero-0']['class_level'] = 4
    elif damage == 'missing_ledger':
        del state['claimed_rewards']
    elif damage == 'missing_resource':
        del state['party']['units']['hero-0']['feature_uses']
    elif damage == 'malformed_party':
        state['party']['units'] = []
    elif damage == 'invalid_rng':
        data['snapshot']['rng']['words'][-1] = 700
    elif damage == 'missing_cache_collection':
        state['caches']['cache.bm.workbench'].update(attempted=True, revealed=True,
                                                   item='longbow', collected=True)
        del state['caches']['cache.bm.workbench']['collected']
    elif damage == 'missing_stack_quantity':
        del state['party']['records']['hero-0']['carried'][0]['qty']
    else:
        del data['snapshot']['rng']['gaussian']
    with sqlite3.connect(store.path) as db:
        db.execute('UPDATE campaigns SET payload=? WHERE id=?', (json.dumps(data), session.instance_id))
    before = store.path.read_bytes()
    with pytest.raises(RecordUnavailable):
        resume(session, tmp_path)
    assert store.path.read_bytes() == before


def test_real_python_process_restart_resumes_identical_state_rng_then_spends_travel_once(tmp_path):
    session = campaign(tmp_path)
    accept(session)
    execute(session, 'exterior')
    before = session.saved_record()
    script = """
import sys
from pathlib import Path
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.loader import load_candidate
root, identity, package = sys.argv[1:]
s = CampaignSession.resume(CampaignStore(Path(root)), identity, load_candidate(Path(package)))
print(s.saved_record().model_dump_json())
r = next(r for r in s.ir.routes if r.id == 'route.bm.charter')
s.travel(r.id, expected_revision=s.state.revision)
"""
    result = subprocess.run([sys.executable, '-c', script, str(tmp_path), session.instance_id,
        str(ROOT / 'docs/adventures/blackmarsh/imports/v2/run-01/candidate.yaml')],
        cwd=ROOT / 'engine-backend', capture_output=True, text=True, timeout=45)
    assert result.returncode == 0, result.stderr
    assert type(before).model_validate_json(result.stdout) == before
    restored = resume(session, tmp_path)
    assert restored.state.elapsed_rounds == session.state.elapsed_rounds + 7200
    assert restored.state.party == session.state.party
    assert restored.state.revision == session.state.revision + 1
    assert restored.state.location == 'loc.bm.harbor'
    with pytest.raises(CampaignConflict):
        travel(session, 'harbor')


@pytest.mark.parametrize('scenario', ['drowned_mill', 'hollowbeck'])
def test_campaign_creation_and_progress_leave_unversioned_legacy_saves_unchanged(tmp_path, scenario):
    from persist import JsonStore
    from models import SaveRecord
    legacy = JsonStore(tmp_path)
    record = SaveRecord(id='legacy', title='Existing', scenario_id=scenario,
                        party_ids=[], updated_at='2026-09-26T00:00:00Z')
    payload = record.model_dump()
    del payload['schema_version']
    path = legacy.saves_dir / 'legacy.json'
    path.write_text(json.dumps(payload), encoding='utf-8')
    before = path.read_bytes()
    session = campaign(tmp_path)
    accept(session)
    execute(session, 'agree')
    equivalent(session, resume(session, tmp_path))
    assert JsonStore(tmp_path).get_save('legacy') == record
    assert path.read_bytes() == before


def test_spent_caster_resources_conditions_and_rest_die_persist(tmp_path):
    from models import CharacterDraft
    from srd.character import finalize_character
    from adventure.district import DistrictSession
    ir = opening().ir
    records = [finalize_character(CharacterDraft(name=kit, species_id='human',
                background_id='soldier', class_id=kit), character_id=kit)
               for kit in ['fighter', 'sorcerer', 'cleric', 'rogue']]
    # Synthetic resource fixture; not creator/earned-quartet acceptance.
    party = DistrictSession(ir, records).state.party
    for key in ['sorcerer', 'cleric']:
        party.units[key].spell_slots_1 = 0
    party.units['fighter'].hp = party.records['fighter'].hp = 1
    party.units['rogue'].conditions.append('poisoned')
    session = CampaignSession.create(CampaignStore(tmp_path), ir, party, rng=random.Random(19))
    equivalent(session, resume(session, tmp_path))
    travel(session, 'temple')
    assert session.state.party.units['sorcerer'].spell_slots_1 == 0
    assert 'poisoned' in session.state.party.units['rogue'].conditions
    session.rest('short', expected_revision=session.state.revision)
    restored = resume(session, tmp_path)
    equivalent(session, restored)
    restored.spend_rest_die('fighter', expected_revision=restored.state.revision)
    equivalent(restored, resume(restored, tmp_path))
    assert restored.state.party.units['fighter'].hit_dice_spent == 1
    assert restored.state.party.units['fighter'].hp > 1
    assert restored.state.party.units['sorcerer'].spell_slots_1 == 0


def test_noncombat_defeat_is_saved_without_inventing_a_combat_rewind(tmp_path, monkeypatch):
    from adventure import district_services
    session = campaign(tmp_path)
    elapse = district_services.elapse
    # Synthetic exploration terminal-state probe, separate from combat defeat.
    def terminal(state, rounds, rng, **kwargs):
        elapse(state, rounds, rng, **kwargs)
        for key, unit in state.party.units.items():
            unit.hp = state.party.records[key].hp = 0
            unit.dead = True
        state.mode = 'defeated'
    monkeypatch.setattr(district_services, 'elapse', terminal)
    travel(session, 'temple')
    restored = resume(session, tmp_path)
    equivalent(session, restored)
    assert restored.state.mode == 'defeated' and restored.saved_record().precombat is None
    with pytest.raises(IntentError, match='defeat_checkpoint_required'):
        restored.restore_precombat(expected_revision=restored.state.revision)
