"""BM05b backend routes, not registered scenarios or player-journey evidence.

Frozen generated inputs remain unchanged. Synthetic probes are labelled below;
reused rules follow SRD 5.2 Ability Checks/Equipment, rules/SRD_CC_v5.2.pdf; NOTICE.
"""
from copy import deepcopy
from pathlib import Path
import random

import pytest

from adventure import candidate as c
from adventure import district_state as d
from adventure.district import DistrictSession, IntentError, condition
from adventure.loader import load_candidate
from models import CharacterDraft, ItemStack
from srd.character import finalize_character
from test_candidate import package, catalog, text

ROOT = Path(__file__).resolve().parents[2]


def heroes(count=4):
    # Backend resource fixture; not proof of creator/picker/earned quartet routes.
    return [finalize_character(CharacterDraft(name=f'Hero {i}', species_id='human',
        background_id='soldier', class_id='fighter'), character_id=f'hero-{i}') for i in range(count)]


def opening(run=1, *, seed=10):
    ir = load_candidate(ROOT / f'docs/adventures/blackmarsh/imports/v2/run-{run:02}/candidate.yaml')
    return DistrictSession(ir, heroes(), rng=random.Random(seed))


def execute(session, label, **kwargs):
    action_id = next(a.id for a in session.ir.actions
                     if a.label.text_id == 'bm.choice.' + label and a.location == session.state.location)
    return session.execute(action_id, expected_revision=session.state.revision, **kwargs)


def travel(session, location):
    route = next(r.id for r in session.ir.routes
                 if {r.start, r.end} == {session.state.location, 'loc.bm.' + location})
    return session.travel(route, expected_revision=session.state.revision)


def accept(session, supplies=True):
    travel(session, 'temple')
    execute(session, 'accept')
    if supplies:
        execute(session, 'supplies_accept')
    travel(session, 'harbor')
    travel(session, 'landing')


@pytest.mark.parametrize('run', range(1, 6))
def test_all_five_imports_execute_full_peaceful_route_and_exact_reward(run):
    session = opening(run)
    initial = session.state
    assert not initial.claimed_rewards and initial.elapsed_rounds == 0
    assert initial.party.currency_gp == sum(h.gold_gp for h in heroes())
    accept(session, supplies=False)
    assert session.state.mode == 'explore'  # Arrival never starts combat.
    execute(session, 'exterior')
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'beacon')
    execute(session, 'beacon')
    travel(session, 'tower')
    travel(session, 'lower')
    execute(session, 'lower')
    travel(session, 'tower')
    travel(session, 'landing')
    travel(session, 'harbor')
    travel(session, 'temple')
    session.talk('actor.bm.mara', expected_revision=session.state.revision)
    labels = {a.label.id for a in session.view().actions}
    assert 'bm.choice.full' in labels and 'bm.choice.partial' not in labels
    result = execute(session, 'full')
    assert session.state.quests == {'quest.bm.survey': 'full', 'quest.bm.supplies': 'offered'}
    assert session.state.party.currency_gp == initial.party.currency_gp + 40
    assert [r.xp for r in session.state.party.records.values()] == [325] * 4
    assert {m.id for m in result.messages} >= {'bm.ending.full'}
    assert len(session.state.claimed_rewards) == 2
    assert len(session.state.facts) == 3
    assert session.state.elapsed_rounds == 2 * 7200 + 9 * 10 + 3 * 10
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError):
        execute(session, 'full')
    assert session.state == before and session.rng_state() == rng
    # Charter survives settlement; no store/check/combat/light is needed.
    travel(session, 'harbor')
    travel(session, 'landing')


@pytest.mark.parametrize('run', range(1, 6))
def test_partial_confirm_cancel_and_independent_supplies(run):
    session = opening(run)
    accept(session)
    execute(session, 'exterior')
    travel(session, 'harbor')
    travel(session, 'temple')
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='confirmation_required'):
        execute(session, 'partial')
    session.cancel(expected_revision=before.revision)
    assert session.state == before and session.rng_state() == rng
    execute(session, 'partial', confirmed=True)
    assert session.state.quests['quest.bm.survey'] == 'partial'
    assert session.state.quests['quest.bm.supplies'] == 'active'
    assert [r.xp for r in session.state.party.records.values()] == [100] * 4
    assert session.state.party.currency_gp == before.party.currency_gp + 15
    with pytest.raises(IntentError):
        execute(session, 'deliver')  # Discovery or acceptance is not possession.


@pytest.mark.parametrize('label,expected', [('refuse', 'refused'), ('abandon', 'abandoned')])
def test_refusal_and_abandon_have_no_payments(label, expected):
    session = opening()
    travel(session, 'temple')
    if label == 'abandon':
        execute(session, 'accept')
    before = session.state.party
    execute(session, label, confirmed=True)
    assert session.state.quests['quest.bm.survey'] == expected
    assert session.state.party == before and not session.state.claimed_rewards
    assert session.state.quests['quest.bm.supplies'] == ('unavailable' if label == 'refuse' else 'offered')


def probe(data=None, count=4):
    return DistrictSession(c.Candidate.model_validate(data or package()), heroes(count),
                           catalog=catalog(), rng=random.Random(6))


@pytest.mark.parametrize('supplies_first', [True, False])
def test_synthetic_two_quests_settle_in_either_order_and_consume_exact_source(supplies_first):
    session = probe()
    def act(key):
        return session.execute(key, expected_revision=session.state.revision, confirmed=True)
    act('accept')
    session.travel('door', expected_revision=session.state.revision)
    act('take')
    session.transfer_source('bundle_source', 'hero-2', expected_revision=session.state.revision)
    session.travel('door', expected_revision=session.state.revision)
    for key in (['deliver', 'partial'] if supplies_first else ['partial', 'deliver']):
        act(key)
    assert session.state.quests == {'survey': 'partial', 'supplies': 'done'}
    assert session.state.sources['bundle_source'] == d.Source(status='consumed')
    assert session.state.party.currency_gp == sum(r.gold_gp for r in heroes()) + 23
    assert [r.xp for r in session.state.party.records.values()] == [125] * 4
    before = session.state
    with pytest.raises(IntentError):
        act('deliver')
    assert session.state == before


def test_synthetic_failure_after_random_draw_rolls_back_entire_transaction(monkeypatch):
    session = probe()
    before, rng = session.state, session.rng_state()
    def fail(work, result, hero):
        work.rng.randint(1, 20)
        work.state.flags['open'] = True
        work.state.party.records['hero-0'].xp += 500
        raise ValueError('last_effect_failed')
    monkeypatch.setattr(session, '_effects', fail)
    with pytest.raises(ValueError, match='last_effect_failed'):
        session.execute('accept', expected_revision=0)
    assert session.state == before and session.rng_state() == rng
    with pytest.raises(IntentError, match='stale_revision'):
        session.execute('accept', expected_revision=99)
    assert session.state == before and session.rng_state() == rng


def test_synthetic_zero_xp_reward_still_claims_event_and_preserves_xp_remainder():
    data = package()
    data['rewards'][0]['variants'][1]['party_xp'] = 0
    session = probe(data)
    session.execute('accept', expected_revision=0)
    session.execute('partial', expected_revision=1, confirmed=True)
    assert session.state.claimed_rewards == {'survey_reward': 'partial'}
    assert all(r.xp == 0 for r in session.state.party.records.values())
    assert session.state.party.currency_gp == sum(r.gold_gp for r in heroes()) + 15


def test_explicit_navigation_documents_and_stable_scene_dedup():
    session = opening()
    session.bindings = d.Bindings(navigation={
        'action.bm.history': d.ReturnRoot(kind='return_root'),
        'action.bm.leave_temple': d.Dismiss(kind='dismiss'),
        'action.bm.read_note': d.OpenDocument(kind='document', document='document.bm.survey_note')})
    session._validate_bindings()
    travel(session, 'temple')
    session.talk('actor.bm.mara', expected_revision=session.state.revision)
    before = session.state
    view = execute(session, 'history')
    assert 'bm.mara.history' in {m.id for m in view.messages}
    assert view.dialogue_actor == 'actor.bm.mara'
    assert session.state.quests == before.quests and session.state.party == before.party
    assert len({x.id for x in view.paragraphs}) == len(view.paragraphs)
    assert len({x.id for x in view.actions}) == len(view.actions)
    assert view.description.id not in {x.id for x in view.paragraphs}
    assert execute(session, 'leave').dialogue_actor is None
    travel(session, 'harbor')
    travel(session, 'inn')
    view = execute(session, 'read')
    assert view.document.id == 'bm.document.survey_note'
    assert session.close_document(expected_revision=session.state.revision).document is None


def test_engine_callback_cannot_be_invoked_by_player_and_start_restores_checkpoint():
    session = opening()
    accept(session)
    before, rng = session.state, session.rng_state()
    callback = next(a.id for a in session.ir.actions if a.trigger == 'combat_resolved')
    with pytest.raises(IntentError, match='engine_callback_only'):
        session.execute(callback, expected_revision=before.revision)
    with pytest.raises(IntentError, match='confirmation_required'):
        execute(session, 'attack')
    assert session.state == before and session.rng_state() == rng
    execute(session, 'attack', confirmed=True)
    assert session.state.mode == 'combat' and session.combat_state().deployment_pending
    assert not session.state.claimed_rewards
    with pytest.raises(IntentError, match='defeat_checkpoint_required'):
        session.restore_precombat(expected_revision=session.state.revision)
    # Synthetic defeat probe, not a player journey or real combat loss.
    session._work.state.mode = 'defeated'
    session.restore_precombat(expected_revision=session.state.revision)
    after = session.state
    assert after.model_dump(exclude={'revision', 'messages'}) == before.model_dump(exclude={'revision', 'messages'})
    assert session.rng_state() == rng


def test_binding_validation_rejects_missing_targets_and_mechanical_actions():
    ir = load_candidate(ROOT / 'docs/adventures/blackmarsh/imports/v2/run-01/candidate.yaml')
    for bindings in [d.Bindings(navigation={'missing': d.Dismiss(kind='dismiss')}),
        d.Bindings(navigation={'action.bm.accept_survey': d.Dismiss(kind='dismiss')}),
        d.Bindings(navigation={'action.bm.read_note': d.OpenDocument(kind='document', document='missing')})]:
        with pytest.raises(ValueError):
            DistrictSession(ir, heroes(), bindings=bindings)


@pytest.mark.parametrize('run', range(1, 6))
@pytest.mark.parametrize('supplies_first', [False, True])
def test_all_imports_lit_store_and_supplies_after_or_before_partial_report(run, supplies_first):
    from srd.carried_light import PACK_LIGHTS
    session = opening(run)
    initial_gp = session.state.party.currency_gp
    accept(session)
    execute(session, 'exterior')
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'lower')
    before = session.state.elapsed_rounds
    execute(session, 'clear')
    assert session.state.elapsed_rounds == before + 100
    travel(session, 'store')
    assert not session.state.caches['cache.bm.workbench'].attempted
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError):
        execute(session, 'inspect_store')
    assert session.state == before and session.rng_state() == rng
    hero = 'hero-0'
    pack = next(i.id for i in session.state.party.records[hero].carried if i.id in PACK_LIGHTS)
    session.light('unpack', hero, pack, expected_revision=session.state.revision)
    session.equip(hero, 'main_hand', 'torch', expected_revision=session.state.revision)
    session.light('ignite', hero, 'torch', expected_revision=session.state.revision)
    before = session.state.elapsed_rounds
    execute(session, 'inspect_store')
    assert session.state.elapsed_rounds == before + 10
    cache = session.state.caches['cache.bm.workbench']
    assert cache.attempted and len(cache.rolls) == 4
    assert session.state.sources['source.bm.supplies'].status == 'available'
    execute(session, 'pickup')
    assert session.state.sources['source.bm.supplies'].status == 'carried'
    assert 'bm.supplies.found' not in {p.id for p in session.view().paragraphs}
    with pytest.raises(IntentError):
        execute(session, 'inspect_store')
    assert session.state.caches['cache.bm.workbench'] == cache
    for location in ['lower', 'tower', 'landing', 'harbor', 'temple']:
        travel(session, location)
    for label in (['deliver', 'partial'] if supplies_first else ['partial', 'deliver']):
        execute(session, label, confirmed=True)
    assert session.state.quests == {'quest.bm.survey': 'partial', 'quest.bm.supplies': 'returned'}
    assert session.state.sources['source.bm.supplies'].status == 'consumed'
    assert session.state.party.currency_gp == initial_gp + 23
    assert [r.xp for r in session.state.party.records.values()] == [150] * 4


def test_rack_failure_is_one_party_attempt_and_manual_path_remains():
    session = opening(seed=2)
    accept(session)
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'lower')
    before = session.state
    execute(session, 'investigate', hero='hero-0')
    assert not session.state.attempts['attempt.bm.rack'].success
    assert session.state.elapsed_rounds == before.elapsed_rounds + 10
    assert session.state.party == before.party
    after, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='action_unavailable|check_already_attempted'):
        execute(session, 'investigate', hero='hero-1')
    assert session.state == after and session.rng_state() == rng
    execute(session, 'clear')
    assert session.view().description.id == 'bm.lower.cleared'
    travel(session, 'store')


def test_bound_objective_progress_and_hidden_unoffered_supplies():
    import json
    session = opening()
    path = ROOT / 'engine-backend/adventure/fixtures/blackmarsh_opening.bindings.json'
    session.bindings = d.Bindings.model_validate(json.loads(path.read_text(encoding='utf-8')))
    session._validate_bindings()
    assert [q.id for q in session.view().quests] == ['quest.bm.survey']
    assert not any(o.done for o in session.view().quests[0].progress)
    accept(session)
    execute(session, 'exterior')
    progress = session.view().quests[0].progress
    assert [(o.id, o.done) for o in progress] == [('exterior', True), ('beacon', False), ('lower', False)]
    before, rng = session.state, session.rng_state()
    assert 'bm.observation.exterior' in {p.id for p in session.view().paragraphs}
    assert session.state == before and session.rng_state() == rng  # Free known-fact reread.


def test_short_rest_choices_close_after_travel():
    session = opening()
    travel(session, 'temple')
    session.rest('short', expected_revision=session.state.revision)
    assert session.state.short_rest_heroes
    travel(session, 'harbor')
    assert not session.state.short_rest_heroes
    before, rng = session.state, session.rng_state()
    with pytest.raises(ValueError):
        session.spend_rest_die('hero-0', expected_revision=session.state.revision)
    assert session.state == before and session.rng_state() == rng


def test_all_condition_kinds_and_exact_upper_bound_are_pure():
    from pydantic import TypeAdapter
    session = opening()
    state = session.state
    state.facts.add('observation.bm.exterior')
    facts = ['observation.bm.exterior', 'observation.bm.beacon', 'observation.bm.lower']
    cases = [
        ({'op': 'always'}, True),
        ({'op': 'flag', 'flag': 'flag.bm.charter_unlocked', 'value': False}, True),
        ({'op': 'quest_status', 'quest': 'quest.bm.survey', 'states': ['active']}, False),
        ({'op': 'facts', 'facts': facts, 'minimum': 0, 'maximum': 0}, False),
        ({'op': 'facts', 'facts': facts, 'minimum': 1, 'maximum': 2}, True),
        ({'op': 'source_state', 'source': 'source.bm.supplies', 'state': 'hidden'}, True),
        ({'op': 'encounter_status', 'encounter': 'encounter.bm.scavengers', 'state': 'unresolved'}, True),
        ({'op': 'carried_light', 'minimum_rounds': 10}, False),
        ({'op': 'attempted', 'attempt': 'attempt.bm.rack', 'value': False}, True),
        ({'op': 'cache_revealed', 'cache': 'cache.bm.workbench', 'value': False}, True),
    ]
    before = state.model_copy(deep=True)
    for payload, expected in cases:
        assert condition(TypeAdapter(c.Condition).validate_python(payload), state) == expected
    nested = {'op': 'all', 'conditions': [cases[1][0], {'op': 'any', 'conditions': [cases[2][0], cases[4][0]]}]}
    assert condition(TypeAdapter(c.Condition).validate_python(nested), state)
    assert state == before


@pytest.mark.parametrize('variant', ['missing', 'duplicate', 'check'])
def test_runtime_refuses_unsupported_callback_shapes_without_changing_authoring_validator(variant):
    from test_candidate import add_encounter, validate
    data = package()
    add_encounter(data)
    callback = data['actions'][-1]
    if variant == 'missing':
        data['actions'].pop()
    elif variant == 'duplicate':
        duplicate = deepcopy(callback)
        duplicate['id'] = 'victory_two'
        data['actions'].append(duplicate)
    else:
        result = callback['resolution']['result']
        callback['resolution'] = {'kind': 'skill_check', 'attempt': 'victory_attempt',
            'ability': 'intelligence', 'skill': 'investigation', 'dc': 10,
            'policy': 'selected_living_hero_once_per_party', 'success': result, 'failure': result}
    validate(data)  # Known authoring-contract limit; retained v1 is immutable.
    with pytest.raises(ValueError, match='runtime_requires_one_fixed_combat_callback'):
        probe(data)


def test_stale_light_condition_and_final_intrinsic_failure_preserve_rng_and_all_state():
    from adventure.district_services import has_light
    session = opening()
    accept(session)
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'lower')
    execute(session, 'clear')
    travel(session, 'store')
    # Synthetic fuel-boundary fixture. The regular all-import route above uses
    # only owned pack/equip/ignite intents to establish working illumination.
    record = session._work.state.party.records['hero-0']
    record.carried.append(ItemStack(id='torch', name='Torch'))
    record.equipped.weapon_sets[0].main_hand = 'torch'
    record.light_state = {'lit': 'torch', 'fuel': {'torch': 9}}
    assert has_light(session.state, 0) and not has_light(session.state, 10)
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError):
        execute(session, 'inspect_store')
    assert session.state == before and session.rng_state() == rng
    record.light_state['fuel']['torch'] = 10
    execute(session, 'inspect_store')
    assert session.state.sources['source.bm.supplies'].status == 'available'
    assert not has_light(session.state, 0)
    assert session.view().description.id == 'bm.store.dark'


def test_display_order_and_post_commit_messages_are_runtime_data():
    data = package()
    data['locations'][0]['description']['variants'] = [
        {'when': {'op': 'flag', 'flag': 'open', 'value': True}, 'text': text('changed_description')},
        {'when': {'op': 'always'}, 'text': text('description')}]
    data['actions'][0]['resolution']['result']['messages'] = [
        {'when': {'op': 'quest_status', 'quest': 'survey', 'states': ['active']}, 'text': text('message')}]
    cat = catalog()
    changed = next(a for a in cat.assets if a.id == 'description').model_copy(deep=True)
    changed.id = 'changed_description'
    changed.review.digest = cat.digest(changed)
    cat.assets.append(changed)
    session = DistrictSession(c.Candidate.model_validate(data), heroes(), catalog=cat)
    assert session.view().description.id == 'description'
    result = session.execute('accept', expected_revision=0)
    assert result.description.id == 'changed_description'
    assert [m.id for m in result.messages] == ['message']


@pytest.mark.parametrize('answer', ['use', 'skip'])
def test_optional_check_suspends_whole_intent_and_replays_original_roll(answer):
    data = package()
    observe = next(a for a in data['actions'] if a['id'] == 'observe')
    observe['resolution'] = {'kind': 'skill_check', 'attempt': 'observe_attempt',
        'ability': 'intelligence', 'skill': 'investigation', 'dc': 10,
        'policy': 'selected_living_hero_once_per_party',
        'success': {'effects': [{'op': 'learn', 'fact': 'observation'}]}, 'failure': {'effects': []}}
    observe['duration_rounds'] = 10
    session = probe(data)
    # Synthetic L2 resource fixture; no advancement/UI certification.
    session._work.rng = random.Random(4)
    unit = session._work.state.party.units['hero-0']
    unit.class_level = 2
    session.execute('accept', expected_revision=0)
    session.travel('door', expected_revision=1)
    before, rng = session.state, session.rng_state()
    pending = session.execute('observe', expected_revision=2, hero='hero-0').pending_check
    assert pending and pending.kind == 'tactical_mind'
    assert session.state == before and session.rng_state() == rng
    with pytest.raises(IntentError, match='pending_check_requires_decision'):
        session.travel('door', expected_revision=2)
    with pytest.raises(IntentError, match='stale_check_decision'):
        session.decide_check('wrong', 'use', expected_revision=2)
    result = session.decide_check(pending.id, answer, expected_revision=2)
    assert result.pending_check is None
    assert session.state.attempts['observe_attempt'].d20 == pending.d20
    assert session.state.elapsed_rounds == before.elapsed_rounds + 10
    assert ('observation' in session.state.facts) == (answer == 'use')
    assert session.state.party.units['hero-0'].feature_uses['second_wind'] == (
        before.party.units['hero-0'].feature_uses['second_wind'] - (answer == 'use'))


@pytest.mark.parametrize('callback', [False, True])
def test_runtime_rejects_unconsumed_encounter_transition_time(callback):
    from test_candidate import add_encounter, validate
    data = package()
    add_encounter(data)
    next(a for a in data['actions'] if a['id'] == ('victory' if callback else 'fight'))['duration_rounds'] = 1
    validate(data)
    with pytest.raises(ValueError, match='runtime_requires_immediate'):
        probe(data)
