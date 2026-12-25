"""Real native sessions against separately staged hooks; no dispatch substitutes.

Synthetic authored packages and retained outcome diagnostics are preparation,
not generation, BM24 earned-party acceptance or supported missing Web handlers.
"""
import random
from pathlib import Path

import pytest
from adventure import candidate_v8 as c8
from adventure import district_services as services
from adventure import district_devices as devices
from adventure.botanical_state import MonsterWebState, WebContactCell
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.candidate_validation import CandidateError
from adventure.composition_current import CompositionError, Package, Program
from adventure.district import DistrictSession, IntentError, condition
from adventure.district_v8_operations import DistrictV8OperationsMixin
from models import ConfirmDeploymentAction, SettleCombatAction
from test_bm29b_operations import records
from test_candidate import action, catalog, entity, text
from test_candidate_v8 import as_v8, cache_package, successor_package, validate

pytestmark = pytest.mark.skipif(DistrictV8OperationsMixin not in DistrictSession.__mro__,
    reason='Candidate8 preparation requires the separately staged reviewed native shared hooks.')


def fixture(*, cabinet=False, talk=False):
    raw = cache_package() if cabinet else successor_package()
    if cabinet:
        raw['actions'].append(action('battle.finish', [dict(op='resolve_encounter',
            encounter='encounter.probe', method='combat')], where='room',
            trigger='combat_resolved', encounter='encounter.probe'))
    else:
        raw['actions'][-4]['duration_rounds'] = 10
        raw['scenes'] = [entity('room.scene', location='room', requires=dict(op='always'),
            paragraphs=[], actions=['inspection', 'agreement', 'risk.check'])]
    if talk:
        raw['locations'].append(entity('annex', site='site', name=text(),
            description=dict(fallback=text('description')), lighting='bright', map_layer='exterior', initially_known=False))
        raw['scenes'].append(entity('offer.scene', location='hub', speaker='giver',
            requires=dict(op='always'), paragraphs=[text('description')], actions=[],
            on_talk=[dict(op='reveal_location', location='annex')]))
    return validate(raw)


def host(*, seed=5, cabinet=False, store=None, talk=False):
    ir = fixture(cabinet=cabinet, talk=talk)
    heroes = records(off='torch' if cabinet else None)
    if cabinet:
        # Explicit already-owned diagnostic equipment, not an authored reward.
        devices.add_stack(heroes[0], 'tinderbox', 1)
    if store is None:
        session = DistrictSession(ir, heroes, catalog=catalog(), rng=random.Random(seed))
    else:
        session = CampaignSession.create(store, ir, heroes, catalog=catalog(), rng=random.Random(seed))
    session.execute('accept', expected_revision=0)
    return session


def enter(session):
    session.travel('door', expected_revision=session.state.revision)
    return session


def execute(session, key, **kwargs):
    return session.execute(key, expected_revision=session.state.revision, **kwargs)


def test_real_composed_program_and_native_durable_state_use_actual_types():
    session = enter(host())
    assert isinstance(session.ir, c8.Candidate)
    assert isinstance(session.program, Program)
    assert session.program.owner['inspection'] == session.ir.id
    assert isinstance(session.actions['inspection'], c8.Action)
    assert 'accept' in session.state.used_actions
    assert session.state.monster_webs == {}


def test_repeatable_completion_prerequisite_is_committed_and_remains_repeatable(tmp_path):
    store = CampaignStore(tmp_path)
    session = enter(host(store=store))
    with pytest.raises(IntentError, match='action_unavailable'):
        execute(session, 'agreement')
    before = session.state.elapsed_rounds
    execute(session, 'inspection')
    assert session.state.elapsed_rounds == before + 10
    assert 'inspection' in session.state.used_actions
    assert 'inspection' in {row.id for row in session.view().actions}
    loaded = CampaignSession.resume(store, session.instance_id, session.ir, catalog=catalog())
    assert 'inspection' in loaded.state.used_actions
    assert 'agreement' in {row.id for row in loaded.view().actions}
    execute(loaded, 'inspection')
    assert loaded.state.elapsed_rounds == before + 20


def test_failed_action_and_unconfirmed_check_cannot_publish_completion_or_rng():
    session = enter(host())
    before, rng = session.state, session.rng_state()
    for key, kwargs in [('agreement', {}), ('risk.check', dict(hero='hero', confirmed=False))]:
        with pytest.raises(IntentError):
            execute(session, key, **kwargs)
        assert session.state == before and session.rng_state() == rng
        assert key not in session.state.used_actions


def test_on_talk_reveal_is_known_only_idempotent_and_durable(tmp_path):
    store = CampaignStore(tmp_path)
    session = host(store=store, talk=True)
    assert 'annex' not in session.state.known_locations
    session.talk('giver', expected_revision=session.state.revision)
    assert 'annex' in session.state.known_locations
    assert 'annex' not in session.state.visited_locations and session.state.location == 'hub'
    assert session.state.elapsed_rounds == 0
    session.talk('giver', expected_revision=session.state.revision)
    loaded = CampaignSession.resume(store, session.instance_id, session.ir, catalog=catalog())
    assert 'annex' in loaded.state.known_locations and 'annex' not in loaded.state.visited_locations


@pytest.mark.parametrize('outcome', ['dead', 'unconscious', 'departed'])
def test_real_fixed_peaceful_resolution_preserves_retained_actor_outcomes(outcome):
    session = enter(host())
    # Synthetic retained State6 diagnostic; no claim that a fixture fought this.
    session._work.state.actor_outcomes['enemy'] = outcome
    execute(session, 'inspection')
    execute(session, 'agreement')
    assert session.state.actor_outcomes['enemy'] == outcome
    assert session.state.claimed_rewards['encounter_reward'] == 'peaceful'
    assert session.state.encounters['encounter.probe'] == 'peaceful'


def test_inherited_typed_shutter_override_uses_successor_variant_and_completion(tmp_path):
    store = CampaignStore(tmp_path)
    session = enter(host(store=store))
    result = execute(session, 'risk.check', hero='hero', confirmed=True)
    assert result.pending_check is None
    assert session.state.attempts['attempt.risk'].success
    assert session.state.claimed_rewards['encounter_reward'] == 'peaceful'
    assert 'risk.check' in session.state.used_actions
    loaded = CampaignSession.resume(store, session.instance_id, session.ir, catalog=catalog())
    assert 'risk.check' in loaded.state.used_actions
    assert loaded.state.claimed_rewards['encounter_reward'] == 'peaceful'


def test_actual_optional_skip_replay_commits_only_after_answer():
    session = enter(host(seed=1))
    before, rng = session.state, session.rng_state()
    view = execute(session, 'risk.check', hero='hero', confirmed=True)
    assert view.pending_check is not None
    assert session.state == before and session.rng_state() == rng
    assert 'risk.check' not in session.state.used_actions
    session.decide_check(view.pending_check.id, 'skip', expected_revision=before.revision)
    assert 'risk.check' in session.state.used_actions
    assert session.state.encounters['encounter.probe'] == 'unresolved'
    assert session.state.flags['alerted']
    assert session.state.mode == 'combat'


def test_actual_optional_use_replay_records_completion_and_single_resource_spend():
    session = enter(host(seed=1))
    before, rng = session.state, session.rng_state()
    pending = execute(session, 'risk.check', hero='hero', confirmed=True).pending_check
    assert session.state == before and session.rng_state() == rng
    result = session.decide_check(pending.id, 'use', expected_revision=before.revision)
    assert result.pending_check is None and 'risk.check' in session.state.used_actions
    assert session.state.claimed_rewards['encounter_reward'] == 'peaceful'
    assert session.state.party.units['hero'].feature_uses['second_wind'] == before.party.units['hero'].feature_uses['second_wind'] - 1
    committed, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='stale_check_decision'):
        session.decide_check(pending.id, 'use', expected_revision=committed.revision)
    assert session.state == committed and session.rng_state() == rng


def test_actor_condition_rechecked_on_view_direct_execute_confirmation_and_use():
    raw = successor_package()
    raw['actions'][6]['requires']['conditions'].append(dict(op='actor_visible', actor='enemy', value=True))
    raw['scenes'] = [entity('check.scene', location='room', requires=dict(op='always'), paragraphs=[], actions=['risk.check'])]
    session = DistrictSession(validate(raw), records(), catalog=catalog(), rng=random.Random(1))
    session.execute('accept', expected_revision=0)
    enter(session)
    assert 'risk.check' in {row.id for row in session.view().actions}
    pending = execute(session, 'risk.check', hero='hero', confirmed=True).pending_check
    session._work.state.actor_outcomes['enemy'] = 'dead'
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='action_unavailable'):
        session.decide_check(pending.id, 'use', expected_revision=before.revision)
    assert session.state == before and session.rng_state() == rng
    assert 'risk.check' not in session.state.used_actions
    session.cancel(expected_revision=before.revision)
    assert 'risk.check' not in {row.id for row in session.view().actions}
    for confirmed in (False, True):
        with pytest.raises(IntentError, match='action_unavailable'):
            execute(session, 'risk.check', hero='hero', confirmed=confirmed)
    assert session.state == before and session.rng_state() == rng


def test_synthetic_terminal_arena_runs_actual_callback_method_variant_and_reload(tmp_path):
    store = CampaignStore(tmp_path)
    session = enter(host(store=store))
    execute(session, 'battle.start', confirmed=True)
    session.combat(ConfirmDeploymentAction(), expected_revision=session.state.revision)
    # Declared synthetic terminal diagnostic, not a played fight or balance gate.
    game = session._work.game
    game.units['enemy'].hp = 0
    game.units['enemy'].dead = True
    game._pending, game._playback_queue, game.initiative_ties = None, [], []
    game._check_combat_over()
    session.combat(SettleCombatAction(), expected_revision=session.state.revision)
    assert session.state.mode == 'explore'
    assert session.state.encounters['encounter.probe'] == 'combat'
    assert session.state.actor_outcomes['enemy'] == 'dead'
    assert session.state.claimed_rewards['encounter_reward'] == 'combat'
    assert 'battle.finish' in session.state.used_actions
    loaded = CampaignSession.resume(store, session.instance_id, session.ir, catalog=catalog())
    assert loaded.state.claimed_rewards['encounter_reward'] == 'combat'
    assert loaded.state.actor_outcomes['enemy'] == 'dead'


def test_actor_visibility_uses_source_room_light_alive_outcome_and_visual_eligibility():
    session = enter(host())
    pred = c8.ActorVisible(op='actor_visible', actor='enemy', value=True)
    witness = c8.VisualWitness(op='visual_witness', value=True)
    assert condition(c8.All(op='all', conditions=[pred, witness]), session.state, session.program)
    session._work.state.actor_outcomes['enemy'] = 'unconscious'
    assert not condition(pred, session.state, session.program)
    session._work.state.actor_outcomes['enemy'] = 'alive'
    for unit in session._work.state.party.units.values():
        unit.conditions.append('blinded')
    assert not condition(pred, session.state, session.program)
    assert not condition(witness, session.state, session.program)


def test_dead_speaker_hidden_from_scene_and_direct_action_guard():
    raw = successor_package()
    raw['actors'][1]['name'] = text()
    raw['actions'][-3]['speaker'] = 'enemy'
    raw['scenes'] = [entity('talk', location='room', speaker='enemy', requires=dict(op='always'),
        paragraphs=[text('description')], actions=['agreement'])]
    session = DistrictSession(validate(raw), records(), catalog=catalog())
    session.execute('accept', expected_revision=0)
    enter(session)
    execute(session, 'inspection')
    session._work.state.actor_outcomes['enemy'] = 'dead'
    assert session.view().speakers == [] and session.view().paragraphs == []
    with pytest.raises(IntentError, match='speaker_unavailable'):
        execute(session, 'agreement')


def test_bound_cache_guards_both_generic_inspection_and_collection(tmp_path):
    session = enter(host(cabinet=True, store=CampaignStore(tmp_path)))
    session.light('ignite', 'hero', 'torch', expected_revision=session.state.revision)
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='cache_container_closed'):
        execute(session, 'inspect.cache')
    assert session.state == before and session.rng_state() == rng
    with pytest.raises(ValueError, match='cache_container_closed'):
        session.collect_cache('cache', expected_revision=session.state.revision)
    execute(session, 'take.key', hero='hero')
    execute(session, 'unlock.cabinet', hero='hero')
    execute(session, 'inspect.cache')
    assert session.state.caches['cache'].attempted
    assert 'inspect.cache' in session.state.used_actions
    assert session.state.containers['cabinet'].status == 'open'


def test_real_hero_operation_view_has_no_fixed_result_attribute_assumption():
    raw = as_v8(cache_package())
    raw['actions'].append(action('battle.finish', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
        where='room', trigger='combat_resolved', encounter='encounter.probe'))
    raw['scenes'] = [entity('cabinet.scene', location='room', requires=dict(op='always'), paragraphs=[], actions=['unlock.cabinet'])]
    session = DistrictSession(validate(raw), records(), catalog=catalog())
    session.execute('accept', expected_revision=0)
    enter(session)
    assert next(row for row in session.view().actions if row.id == 'unlock.cabinet').hero_required


def test_targetless_selector_does_not_match_some_other_hp_zero_web():
    session = enter(host())
    session._work.state.monster_webs['web.old'] = MonsterWebState(owner_actor='enemy', encounter='encounter.probe',
        location='room', target_hero='hero', contact_cells=[WebContactCell(x=2, y=2, height_feet=0)],
        hp=0, created_round=0, destroyed_round=0)
    selector = c8.TargetWebDestroyed(op='target_web_destroyed', encounter='encounter.probe')
    assert not condition(selector, session.state, session.program)
    assert not condition(c8.All(op='all', conditions=[selector]), session.state, session.program)


def test_free_web_shape_cannot_supply_missing_actual_source_frame():
    raw = successor_package()
    row = action('free.web', [], where='room')
    row['resolution'] = dict(kind='hero_operation', operation=dict(op='free_retained_web',
        encounter='encounter.probe', hero='selected_living_hero'), success={}, failure={})
    raw['actions'].append(row)
    session = DistrictSession(validate(raw), records(), catalog=catalog())
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='actual_live_object_round_frame_required'):
        session.object_round_frame('free.web')
    assert session.state == before and session.rng_state() == rng
    assert session.object_round_view() is None


def test_exact_accepted_dependency_chain_proves_imported_actor_and_transitive_site_ownership():
    from campaign_packages import primary_package, undercastle_package
    from adventure.candidate_v5 import load_candidate_v5
    from test_bm26b_contract import raw_package

    root = Path(__file__).resolve().parents[2]
    opening, under = primary_package(), undercastle_package()
    lower = Package.of(load_candidate_v5(root / 'docs/adventures/blackmarsh/imports/undercastle-l2-v2/run-01/candidate.yaml'))
    assert [(p.id, p.ir.package_version) for p in (opening, under, lower)] == [
        ('blackmarsh_opening', 1), ('blackmarsh_undercastle', 3), ('blackmarsh_undercastle_l2', 1)]
    raw = as_v8(raw_package())
    raw['campaign'] = 'blackmarsh'
    gate = next(row for row in under.ir.locations if row.id == 'loc.bmu.gate')
    raw['extends'] = [dict(package=under.id, package_version=3, sites=[],
        locations=[dict(id=gate.id, site=gate.site, name=gate.name.model_dump())],
        actors=[dict(id='actor.bmu.ilvaren', location=gate.id)])]
    extension = Package.of(validate(raw), catalog())
    session = DistrictSession(opening.ir, records(), catalog=opening.catalog, bindings=opening.bindings,
        districts=[under, lower, extension])
    assert session.program.owner['site.bm.castle'] == opening.id
    assert session.program.owner[gate.id] == under.id
    assert session.program.owner['actor.bmu.ilvaren'] == under.id
    at_gate = session.state.model_copy(update={'location': gate.id})
    pred = c8.ActorVisible(op='actor_visible', actor='actor.bmu.ilvaren', value=True)
    assert condition(pred, at_gate, session.program)
    raw['extends'][0]['sites'] = [gate.site]
    with pytest.raises(CompositionError, match='unknown extension target site.bm.castle'):
        DistrictSession(opening.ir, records(), catalog=opening.catalog, bindings=opening.bindings,
            districts=[under, lower, Package.of(validate(raw), catalog())])
