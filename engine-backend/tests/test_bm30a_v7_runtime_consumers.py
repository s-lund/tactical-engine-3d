"""Synthetic v7 packages through integrated public session/transaction consumers.

The reviewed preparation's behavior assertions now exercise native Package.of,
DistrictSession and CampaignSession without test-scoped dispatch replacements.
Ability Checks/Fighter Tactical Mind and Giant Spider,
rules/SRD_CC_v5.2.pdf; existing real resolvers, see NOTICE. No import/player gate.
"""
import random

import pytest

from adventure import candidate as c
from adventure import candidate_v7 as c7
from adventure import district as district
from adventure import district_services as services
from adventure.campaign import CampaignSession
from adventure.campaign_state import CampaignRecord, Snapshot, validate_snapshot
from adventure.campaign_store import CampaignStore
from adventure.candidate_validation import CandidateError
from adventure.candidate_v7_validation import validate_candidate_v7
from adventure.composition_current import Package
from adventure.district import DistrictSession, IntentError
from adventure.district_state import Bindings
from adventure.district_v7_operations import DistrictV7OperationsMixin
from test_bm29b_operations import records
from test_bm26b_contract import cabinet_package
from test_bm30a_v7_contract import encounter_check_package
from test_candidate import action, catalog, entity, text, transition


PreparedDistrict = DistrictSession
PreparedCampaign = CampaignSession


@pytest.fixture
def prepared_dispatch():
    """Confirm the production dispatch; retain the original assertion suite."""
    assert district.Package is Package
    assert DistrictV7OperationsMixin in DistrictSession.__mro__
    assert DistrictV7OperationsMixin in CampaignSession.__mro__
    assert DistrictSession.execute is DistrictV7OperationsMixin.execute


def fixture(*, dark=False, milestone=False):
    raw = encounter_check_package()
    raw['actions'].extend([
        action('battle.start', [dict(op='start_encounter', encounter='encounter.probe')],
            where='room', confirmation=text('message'),
            requires=dict(op='encounter_status', encounter='encounter.probe', state='unresolved')),
        action('battle.finish', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
            where='room', trigger='combat_resolved', encounter='encounter.probe'),
    ])
    raw['scenes'] = [entity('room.scene', location='room', requires=dict(op='always'), paragraphs=[],
        actions=['risk.check', 'battle.start'])]
    if dark:
        raw['locations'][1]['lighting'] = 'dark'
        raw['actions'][6]['requires']['conditions'].append(dict(op='carried_light', active=True, minimum_rounds=20))
    if milestone:
        terminal_statuses = ['failed', 'completed', 'abandoned']
        raw['quests'][0]['states'].extend(terminal_statuses)
        raw['quests'][0]['terminal'].extend(terminal_statuses)
        for status in terminal_statuses:
            key = f'survey.{status}'
            raw['actions'].append(action(key, [transition('survey', 'active', status)], where='room'))
            raw['scenes'][0]['actions'].append(key)
        raw['rewards'].append(entity('milestone', quest='survey', variants=[
            dict(id='repair', quest_status=None, gp=3, party_xp=401),
            dict(id='detour', quest_status=None, gp=3, party_xp=401)]))
        for variant in ('repair', 'detour'):
            raw['actions'].append(action('access.' + variant,
                [dict(op='claim_reward', event='milestone', variant=variant)], where='room'))
    ir = c7.Candidate.model_validate(raw)
    validate_candidate_v7(ir, catalog())
    return ir


def host(*, seed=5, tmp_path=None, dark=False, milestone=False):
    ir = fixture(dark=dark, milestone=milestone)
    rows = records(off='torch' if dark else None)
    if tmp_path is None:
        result = PreparedDistrict(ir, rows, catalog=catalog(), rng=random.Random(seed))
    else:
        result = PreparedCampaign.create(CampaignStore(tmp_path), ir, rows,
            catalog=catalog(), rng=random.Random(seed))
    result.execute('accept', expected_revision=0)
    result.travel('door', expected_revision=result.state.revision)
    return result


def perform(session, key='risk.check', **kwargs):
    return session.execute(key, expected_revision=session.state.revision, hero='hero',
        confirmed=True, **kwargs)


def unchanged(session, state, rng):
    assert session.state == state
    assert session.rng_state() == rng


def test_actual_typed_check_and_native_arena_fields_survive_construction(prepared_dispatch):
    session = host()
    assert isinstance(session.ir, c7.Candidate)
    assert isinstance(session.actions['risk.check'].resolution, c7.EncounterCheck)
    assert session.encounters['encounter.probe'].alerted_flag == 'alerted'
    assert session.encounters['encounter.probe'].combatants[0].creature.srd_ref == 'Giant Spider'
    assert session.program.owner['attempt.risk'] == session.ir.id
    assert session.actions['risk.check'].resolution.failure.effects == []


@pytest.mark.parametrize('arguments,error', [
    ({'confirmed': False, 'hero': 'hero'}, 'confirmation_required'),
    ({'confirmed': True, 'hero': None}, 'eligible_selected_hero_required'),
    ({'confirmed': True, 'hero': 'missing'}, 'eligible_selected_hero_required'),
    ({'confirmed': True, 'hero': 'hero', 'operation_intent': object()}, 'no_operation_arguments'),
])
def test_invalid_confirmation_selection_and_transport_are_atomic(prepared_dispatch, arguments, error):
    session = host()
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match=error):
        session.execute('risk.check', expected_revision=before.revision, **arguments)
    unchanged(session, before, rng)


def test_success_consumes_one_actual_roll_attempt_duration_and_reward(prepared_dispatch, tmp_path):
    session = host(tmp_path=tmp_path)
    before = session.state
    outgoing = perform(session)
    state = session.state
    assert outgoing.pending_check is None and state.mode == 'explore'
    assert state.elapsed_rounds == before.elapsed_rounds + 20
    assert state.attempts['attempt.risk'].d20 == 20
    assert state.encounters['encounter.probe'] == 'peaceful' and not state.flags['alerted']
    assert state.actor_outcomes['enemy'] == before.actor_outcomes['enemy']
    assert state.claimed_rewards['encounter_reward'] == 'won'
    assert sum(r.xp - before.party.records[k].xp for k, r in state.party.records.items()) == 200
    assert session._work.game is None
    restored = PreparedCampaign.resume(CampaignStore(tmp_path), session.instance_id,
        session.ir, catalog=session.catalog)
    assert restored.state == state and restored.rng_state() == session.rng_state()
    frozen, rng = session.state, session.rng_state()
    with pytest.raises(IntentError):
        perform(session)
    unchanged(session, frozen, rng)


@pytest.mark.parametrize('outcome', ['dead', 'unconscious', 'departed', 'alive'])
def test_peaceful_resolution_preserves_actual_actor_outcomes(prepared_dispatch, outcome):
    session = host()
    session._work.state.actor_outcomes['enemy'] = outcome  # Diagnostic prior state.
    perform(session)
    assert session.state.actor_outcomes['enemy'] == outcome
    assert session.state.salvage == {}


def test_skip_starts_native_fight_only_after_full_time_without_resource_refill(prepared_dispatch, tmp_path):
    session = host(seed=1, tmp_path=tmp_path)
    before, rng = session.state, session.rng_state()
    pending = perform(session).pending_check
    assert pending and pending.kind == 'tactical_mind'
    unchanged(session, before, rng)
    outgoing = session.decide_check(pending.id, 'skip', expected_revision=before.revision)
    state, game = session.state, session._work.game
    assert outgoing.mode == 'combat' and state.elapsed_rounds == before.elapsed_rounds + 20
    assert not state.attempts['attempt.risk'].success
    assert state.attempts['attempt.risk'].d20 == pending.d20
    assert state.flags['alerted'] and state.encounters['encounter.probe'] == 'unresolved'
    assert not state.claimed_rewards and game.deployment_pending
    assert len(game.to_state().deployment_tiles) == 9 and game.arena_encounter_id == 'encounter.probe'
    assert game.units['enemy'].kind == 'giant_spider_natural' and game.units['enemy'].footprint_w == 2
    assert state.party == before.party
    assert game.units['hero'].hp == before.party.units['hero'].hp
    assert all(game.units['hero'].feature_uses[k] == count
               for k, count in before.party.units['hero'].feature_uses.items())
    assert session._work.checkpoint == (before, rng)
    # Real existing interruption policy saves the pre-trigger quiet checkpoint.
    saved = CampaignStore(tmp_path).get(session.instance_id)
    assert saved.interrupted_combat and saved.snapshot == saved.precombat
    assert saved.snapshot.state == before
    restored = PreparedCampaign.resume(CampaignStore(tmp_path), session.instance_id,
        session.ir, catalog=session.catalog, recover_interrupted=True)
    assert restored.state.location == before.location and restored.state.elapsed_rounds == before.elapsed_rounds
    assert not restored.state.flags['alerted'] and not restored.state.attempts
    assert restored.rng_state() == rng


def test_real_use_spends_tactical_mind_once_and_replay_cannot_repeat(prepared_dispatch, tmp_path):
    session = host(seed=1, tmp_path=tmp_path)
    before, rng = session.state, session.rng_state()
    pending = perform(session).pending_check
    for _ in range(3):
        assert session.view().pending_check == pending
        with pytest.raises(IntentError, match='pending_check'):
            perform(session)
        unchanged(session, before, rng)
    settled = session.decide_check(pending.id, 'use', expected_revision=before.revision)
    assert settled.pending_check is None
    assert session.state.attempts['attempt.risk'].d20 == pending.d20
    assert session.state.attempts['attempt.risk'].success
    assert session.state.elapsed_rounds == before.elapsed_rounds + 20
    assert session.state.party.units['hero'].feature_uses['second_wind'] == before.party.units['hero'].feature_uses['second_wind'] - 1
    committed, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='stale_check_decision'):
        session.decide_check(pending.id, 'use', expected_revision=committed.revision)
    unchanged(session, committed, rng)


def test_cancel_and_stale_revision_publish_no_check_cost(prepared_dispatch):
    session = host(seed=1)
    before, rng = session.state, session.rng_state()
    pending = perform(session).pending_check
    with pytest.raises(IntentError, match='stale_revision'):
        session.decide_check(pending.id, 'use', expected_revision=before.revision - 1)
    unchanged(session, before, rng)
    session.cancel(expected_revision=before.revision)
    assert session.view().pending_check is None
    unchanged(session, before, rng)
    assert perform(session).pending_check.d20 == pending.d20


@pytest.mark.parametrize('change,error', [
    (lambda s: setattr(s.party.units['hero'], 'hp', 0), 'eligible_selected_hero'),
    (lambda s: s.flags.update(alerted=True), 'encounter_already_alerted'),
    (lambda s: s.encounters.update({'encounter.probe': 'peaceful'}), 'encounter_already_resolved'),
    (lambda s: s.claimed_rewards.update(encounter_reward='won'), 'encounter_reward_already_claimed'),
    (lambda s: setattr(s, 'location', 'hub'), 'encounter_wrong_location'),
])
def test_after_time_context_invalidity_discards_elapsed_rng_and_attempt(prepared_dispatch, monkeypatch, change, error):
    session = host()
    before, rng = session.state, session.rng_state()
    actual_elapse = services.elapse
    def elapsed_then_change(state, rounds, rng, **kwargs):
        actual_elapse(state, rounds, rng, **kwargs)
        change(state)  # Isolated negative injection after the real elapsed interval.
    monkeypatch.setattr(services, 'elapse', elapsed_then_change)
    with pytest.raises(IntentError, match=error):
        perform(session)
    unchanged(session, before, rng)


def test_replay_rechecks_actual_selected_hero(prepared_dispatch):
    session = host(seed=1)
    pending = perform(session).pending_check
    session._work.state.party.units['hero'].conditions.append('incapacitated')
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='eligible_selected_hero'):
        session.decide_check(pending.id, 'use', expected_revision=before.revision)
    unchanged(session, before, rng)


def test_dark_check_requires_full_fuel_and_exact_fuel_can_expire_at_completion(prepared_dispatch):
    session = host(dark=True)
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError):
        perform(session)
    unchanged(session, before, rng)
    record = session._work.state.party.records['hero']
    record.light_state = {'lit': 'torch', 'fuel': {'torch': 20}}
    before = session.state
    perform(session)
    assert session.state.elapsed_rounds == before.elapsed_rounds + 20
    assert 'lit' not in session.state.party.records['hero'].light_state
    assert session.state.encounters['encounter.probe'] == 'peaceful'


def test_ordinary_confirmed_start_latches_without_check_attempt_or_time(prepared_dispatch):
    session = host()
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='confirmation_required'):
        session.execute('battle.start', expected_revision=before.revision)
    unchanged(session, before, rng)
    perform(session, 'battle.start')
    assert session.state.flags['alerted'] and not session.state.attempts
    assert session.state.elapsed_rounds == before.elapsed_rounds
    assert session._work.game.deployment_pending and session.rng_state() == rng


def test_common_object_noise_entry_seam_uses_actual_definition_after_settled_round(prepared_dispatch):
    raw = fixture().model_dump(mode='json')
    cabinet = cabinet_package()
    raw['containers'], raw['authored_objects'] = cabinet['containers'], cabinet['authored_objects']
    raw['items'].append(cabinet['items'][-1])
    raw['item_sources'].append(cabinet['item_sources'][-1])
    ir = c7.Candidate.model_validate(raw)
    session = PreparedDistrict(ir, records(), catalog=catalog(), rng=random.Random(5))
    session.execute('accept', expected_revision=0)
    session.travel('door', expected_revision=session.state.revision)
    before, rng = session.state, session.rng_state()
    obj = session.authored_objects['object.cabinet']
    assert obj.noise_encounter == session.containers[obj.container].force.noise.encounter
    def settled_noise(work):
        # Start seam only: no cabinet strike/damage consumer is installed here.
        # Its future shared action-round owner must call this after completion.
        work.checkpoint = (work.state.model_copy(deep=True), work.rng.getstate())
        services.elapse(work.state, 1, work.rng)
        session._start_encounter(work, obj.noise_encounter)
    session._transaction(before.revision, settled_noise)
    assert session.state.flags['alerted'] and session.state.elapsed_rounds == before.elapsed_rounds + 1
    assert session._work.game.deployment_pending and session.rng_state() == rng
    assert session.state.authored_objects['object.cabinet'].hp == 10
    assert session.state.containers['cabinet'].status == 'locked'
    assert session.state.party == before.party and not session.state.claimed_rewards


def test_actual_arena_refusal_discards_check_failure_time_attempt_and_latch(prepared_dispatch):
    session = host(seed=1)
    session._work.state.actor_outcomes['enemy'] = 'dead'
    before, rng = session.state, session.rng_state()
    pending = perform(session).pending_check
    with pytest.raises(ValueError, match='botanical_alive_owned_actor_required'):
        session.decide_check(pending.id, 'skip', expected_revision=before.revision)
    unchanged(session, before, rng)
    assert not session.state.flags['alerted'] and session._work.game is None


@pytest.mark.parametrize('value', [True, False])
def test_runtime_preflight_refuses_authored_alert_writes(prepared_dispatch, value):
    session = host()
    before, rng = session.state, session.rng_state()
    result = c.Result(effects=[c.SetFlag(op='set_flag', flag='alerted', value=value)])
    with pytest.raises(IntentError, match='engine_owned_alert'):
        session._transaction(before.revision, lambda work: session._preflight(result, work.state))
    unchanged(session, before, rng)


@pytest.mark.parametrize('status', ['active', 'failed', 'completed', 'abandoned'])
def test_real_milestone_payout_preserves_owner_status_and_all_null_variant_single_claim(prepared_dispatch, tmp_path, status):
    durable = host(tmp_path=tmp_path, milestone=True)
    if status != 'active':
        durable.execute(f'survey.{status}', expected_revision=durable.state.revision)
    before = durable.state
    assert before.quests['survey'] == status
    durable.execute('access.repair', expected_revision=before.revision)
    assert durable.state.quests['survey'] == status
    assert durable.state.claimed_rewards['milestone'] == 'repair'
    assert durable.state.party.currency_gp == before.party.currency_gp + 3
    assert sum(r.xp - before.party.records[k].xp for k, r in durable.state.party.records.items()) == 400
    assert durable.state.party.xp_remainder == 1
    restored = PreparedCampaign.resume(CampaignStore(tmp_path), durable.instance_id,
        durable.ir, catalog=durable.catalog)
    assert restored.state == durable.state
    assert CampaignRecord.model_validate_json(durable.saved_record().model_dump_json()) == durable.saved_record()
    validate_snapshot(Snapshot.model_validate_json(durable.saved_record().snapshot.model_dump_json()), durable)
    before, rng = durable.state, durable.rng_state()
    with pytest.raises(IntentError, match='reward_already_claimed'):
        durable.execute('access.detour', expected_revision=before.revision)
    unchanged(durable, before, rng)


def test_terminal_delivery_still_requires_carried_source_and_real_transition(prepared_dispatch):
    session = host(milestone=True)
    session.travel('door', expected_revision=session.state.revision)
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='source_not_carried'):
        session.execute('deliver', expected_revision=before.revision)
    unchanged(session, before, rng)
    session.travel('door', expected_revision=session.state.revision)
    session.execute('take', expected_revision=session.state.revision, hero='hero')
    session.travel('door', expected_revision=session.state.revision)
    session.execute('deliver', expected_revision=session.state.revision)
    assert session.state.quests['supplies'] == 'done'
    assert session.state.sources['bundle_source'].status == 'consumed'
    assert session.state.claimed_rewards['supplies_reward'] == 'delivered'


def test_direct_validator_is_not_weakened_by_runtime_preparation():
    raw = encounter_check_package()
    raw['actions'][-1]['resolution']['failure']['effects'] = [dict(op='start_encounter', encounter='encounter.probe')]
    with pytest.raises(CandidateError, match='failure effects must be empty'):
        validate_candidate_v7(c7.Candidate.model_validate(raw), catalog())
