"""Real elapsed equivalence on synthetic sources, not an earned Cistern clone.

Owned light, Reactions and Death Saving Throws, rules/SRD_CC_v5.2.pdf; NOTICE.
No phase, clock, roll, item or authority is replaced by the bulk candidate.
"""
from copy import deepcopy
import json
import random
from time import perf_counter

import pytest

from adventure import district_services as services
from adventure import district_timed_light as light
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from game_botanical_scene_elapsed import NativeElapsedOwner, current_native_elapsed
from models import CharacterDraft
from srd.carried_light import PACK_LIGHTS, quantity
from srd.character import finalize_character
from test_bm26b_contract import geometry
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate


def host(root, *, rounds=4, fuel=139, peer_fuel=None):
    raw = cache_package()
    encounter = raw['encounters'][0]
    encounter['geometry'] = geometry()
    encounter['combatants'][0].update(x=11, y=7, facing='S')
    second = deepcopy(encounter['combatants'][0])
    second.update(actor='enemy.second', x=7, y=7)
    encounter['combatants'].append(second)
    actor = deepcopy(next(row for row in raw['actors'] if row['id'] == 'enemy'))
    actor['id'] = 'enemy.second'
    raw['actors'].append(actor)
    encounter['resolution_reward_variants'] = dict(combat='won')
    raw['actions'].append(action('battle.finish', [dict(op='resolve_encounter',
        encounter=encounter['id'], method='combat')], where='room',
        trigger='combat_resolved', encounter=encounter['id']))
    raw['routes'][0]['duration_rounds'] = 1
    raw['measured_scenes'] = [dict(location='room', encounter=encounter['id'],
        initial_deployment=dict(kind='existing_southern_formation',
            origin=dict(x=6, y=12), support_feet=0))]
    raw['object_placements'] = [dict(object='object.cabinet', location='room',
        encounter=encounter['id'], position=dict(x=5, y=10), footprint_w=1,
        footprint_h=1, support_feet=0, foot_feet=0, body_feet=5, solid=True,
        cover_degree='half', target_sample_offset_feet=5)]
    raw['actions'].extend([
        action('lit.work', [], where='hub', once=True, requires=dict(op='all', conditions=[
            dict(op='carried_light', active=True, minimum_rounds=rounds),
            dict(op='visual_witness', value=True)])),
        action('fuel.wait', [], where='hub'), action('peer.wait', [], where='hub')])
    raw['actions'][-3]['duration_rounds'] = rounds
    # Real ignition itself costs one round. A peer also pays the later ignition.
    raw['actions'][-2]['duration_rounds'] = 599 - fuel
    raw['actions'][-1]['duration_rounds'] = 0 if peer_fuel is None else 598 - peer_fuel
    records = [finalize_character(CharacterDraft(name=key, species_id='human',
        background_id='soldier', class_id=key), character_id=key)
        for key in ('fighter', 'sorcerer', 'cleric', 'rogue')]
    session = CampaignSession.create(CampaignStore(root), validate(raw), records,
        catalog=catalog(), rng=random.Random(5))
    session.execute('accept', expected_revision=session.state.revision)
    session.travel('door', expected_revision=session.state.revision)
    session.travel('door', expected_revision=session.state.revision)

    def ignite(hero):
        record = session.state.party.records[hero]
        pack = next(row.id for row in record.carried if 'torch' in PACK_LIGHTS.get(row.id, {}))
        session.light('unpack', hero, pack, expected_revision=session.state.revision)
        session.equip(hero, 'main_hand', 'torch', expected_revision=session.state.revision)
        session.light('ignite', hero, 'torch', expected_revision=session.state.revision)

    if peer_fuel is not None:
        ignite('sorcerer')
        session.execute('peer.wait', expected_revision=session.state.revision)
    ignite('fighter')
    session.execute('fuel.wait', expected_revision=session.state.revision)
    assert session.state.location == 'hub' and session._work.game is None
    assert len(session.state.native_scene_receipts['room'].units) == 2
    assert session.state.party.records['fighter'].light_state['fuel']['torch'] == fuel
    return session


def stable_state(session):
    # Independent genuine instances have different nonmechanical instance IDs.
    return session.state.model_dump(mode='python', exclude={'instance_id'})


def observe(monkeypatch, sessions):
    traces = {id(session): dict(calls=[], reactions=[]) for session in sessions}
    original_elapse, original_finish = services.elapse, NativeElapsedOwner.finish_interval

    def elapsed(state, rounds, rng, **kwargs):
        native = current_native_elapsed(state, rng)
        if native is not None and id(native.session) in traces:
            traces[id(native.session)]['calls'].append(rounds)
        return original_elapse(state, rounds, rng, **kwargs)

    def finish(native, endpoint):
        result = original_finish(native, endpoint)
        if id(native.session) in traces:
            traces[id(native.session)]['reactions'].append(frozenset(native._reaction_started))
        return result

    monkeypatch.setattr(services, 'elapse', elapsed)
    monkeypatch.setattr(NativeElapsedOwner, 'finish_interval', finish)
    return traces


def test_real_100_round_bulk_matches_original_loop_complete_state_and_native_reactions(tmp_path, monkeypatch):
    bulk = host(tmp_path / 'bulk', rounds=100)
    reference = host(tmp_path / 'reference', rounds=100)
    assert stable_state(bulk) == stable_state(reference)
    assert bulk.rng_state() == reference.rng_state()
    before = bulk.state
    traces = observe(monkeypatch, (bulk, reference))
    started = perf_counter()
    bulk.execute('lit.work', expected_revision=bulk.state.revision)
    bulk_seconds = perf_counter() - started
    with monkeypatch.context() as strict:
        # Force only the old stricter loop. Every real service/phase is unchanged.
        strict.setattr(light, '_portable_quiescent_interval', lambda *args, **kwargs: False)
        started = perf_counter()
        reference.execute('lit.work', expected_revision=reference.state.revision)
        loop_seconds = perf_counter() - started
    assert traces[id(bulk)]['calls'] == [100]
    assert traces[id(reference)]['calls'] == [1] * 100
    assert stable_state(bulk) == stable_state(reference)
    assert bulk.rng_state() == reference.rng_state()
    assert bulk.state.elapsed_rounds == before.elapsed_rounds + 100
    assert bulk.state.party.records['fighter'].light_state['fuel']['torch'] == 39
    identities = set(before.party.units) | {unit.id for unit in before.native_scene_receipts['room'].units}
    expected = frozenset((before.elapsed_rounds + offset, key)
                         for offset in range(1, 101) for key in identities)
    assert traces[id(bulk)]['reactions'][-1] == traces[id(reference)]['reactions'][-1] == expected
    assert len(expected) == 600
    for session in (bulk, reference):
        assert session._store.get(session.instance_id).snapshot.state == session.state
        assert session.state.native_scene_receipts['room'].elapsed_rounds == session.state.elapsed_rounds
    metrics = dict(bulk_seconds=bulk_seconds, original_loop_seconds=loop_seconds,
                   actual_rounds=100, native_units=2, initial_torch=139, final_torch=39)
    (tmp_path / 'timing.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
    print(json.dumps(metrics))


@pytest.mark.parametrize('case', ['callback', 'exact_expiry', 'other_light_expiry'])
def test_unsafe_interval_keeps_original_real_one_round_service(case, tmp_path, monkeypatch):
    session = host(tmp_path / case, fuel=4 if case == 'exact_expiry' else 599,
                   peer_fuel=2 if case == 'other_light_expiry' else None)
    before = session.state
    traces = observe(monkeypatch, (session,))
    callbacks = []
    if case == 'callback':
        def mutate(work):
            light.elapse_owned_light(work.state, 4, work.rng, program=session.program,
                work=work, visual=True, after_interval=lambda: callbacks.append(work.state.elapsed_rounds))
        session._transaction(before.revision, mutate)
        assert callbacks == list(range(before.elapsed_rounds + 1, before.elapsed_rounds + 5))
    else:
        session.execute('lit.work', expected_revision=before.revision)
    assert traces[id(session)]['calls'] == [1] * 4
    assert session.state.elapsed_rounds == before.elapsed_rounds + 4
    if case == 'exact_expiry':
        record = session.state.party.records['fighter']
        assert 'lit' not in record.light_state and record.light_state['fuel']['torch'] == 0
        assert quantity(record, 'torch') == quantity(before.party.records['fighter'], 'torch') - 1
    if case == 'other_light_expiry':
        assert 'lit' not in session.state.party.records['sorcerer'].light_state
        assert session.state.party.records['fighter'].light_state['fuel']['torch'] == 595
    assert session._store.get(session.instance_id).snapshot.state == session.state
