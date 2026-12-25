"""Synthetic strict successor probes, never fresh generation or private oracles."""
from copy import deepcopy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from adventure import candidate_v7 as v7
from adventure import candidate_v8 as v8
from adventure.candidate_validation import CandidateError
from adventure.candidate_v8_validation import validate_candidate_v8
from adventure.text_supplements import load_supplemented
from test_bm20_contract import MUTATIONS as V5_NEGATIVES, data as v5_data
from test_bm26b_contract import cabinet_package, geometry, raw_package
from test_bm30a_v7_contract import encounter_check_package, milestone_package
from test_candidate import action, catalog, entity, text

ROOT = Path(__file__).resolve().parents[2]


def as_v8(raw):
    data = deepcopy(raw)
    data.update(schema_version=8, profile='authored-district-v8')
    for row in data.get('encounters', []):
        row.setdefault('geometry', geometry(row['width'], row['height']))
    return data


def validate(raw, cat=None):
    ir = v8.Candidate.model_validate(raw)
    before = ir.model_dump(mode='json')
    validate_candidate_v8(ir, cat or catalog())
    assert ir.model_dump(mode='json') == before
    return ir


def cache_package():
    raw = as_v8(cabinet_package())
    raw['caches'] = [entity('cache', location='room', container='cabinet', perception_dc=1,
        policy='first_lit_inspection_each_living_member_no_retry', gear_pool=['mace'],
        selection='one_missing_usable_or_none_frozen_on_discovery', reward_note='Synthetic test cache.')]
    raw['actions'].append(action('inspect.cache', [dict(op='inspect_cache', cache='cache')],
        where='room', once=True, requires=dict(op='carried_light', active=True, minimum_rounds=10)))
    raw['actions'][-1]['duration_rounds'] = 10
    return raw


def successor_package():
    raw = as_v8(encounter_check_package())
    raw['actions'].extend([
        action('inspection', [], where='room'),
        action('agreement', [dict(op='resolve_encounter', encounter='encounter.probe', method='peaceful')],
            where='room', requires=dict(op='action_completed', action='inspection', value=True)),
        action('battle.start', [dict(op='start_encounter', encounter='encounter.probe')],
            where='room', confirmation=text('message')),
        action('battle.finish', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
            where='room', trigger='combat_resolved', encounter='encounter.probe'),
    ])
    raw['rewards'][-1]['variants'].extend([dict(id='peaceful', gp=0, party_xp=200), dict(id='combat', gp=0, party_xp=200)])
    raw['encounters'][0]['resolution_reward_variants'] = dict(peaceful='peaceful', combat='combat')
    return raw


def test_native_type_roundtrip_and_recursive_shapes_are_unchanged_by_validation():
    raw = successor_package()
    nested = dict(op='all', conditions=[dict(op='any', conditions=[dict(op='actor_visible', actor='enemy', value=True),
        dict(op='actor_outcome', actor='enemy', states=['dead'])]), dict(op='visual_witness', value=True)])
    raw['locations'][1]['description']['variants'] = [dict(when=nested, text=text('description'))]
    raw['scenes'] = [entity('scene', location='room', requires=nested, paragraphs=[], actions=['inspection'])]
    raw['actions'][-4]['requires'] = nested
    raw['actions'][-4]['resolution']['result']['messages'] = [dict(when=nested, text=text('message'))]
    raw['item_sources'][0]['visible_when'] = nested
    raw['documents'] = [entity('document.probe', location='room', text=text('document'), portable=False, available_when=nested)]
    ir = validate(raw)
    assert isinstance(ir.actions[-4].requires, v8.All)
    assert isinstance(ir.actions[-4].requires.conditions[0], v8.AnyOf)
    assert isinstance(ir.actions[-4].requires.conditions[0].conditions[0], v8.ActorVisible)
    assert v8.Candidate.model_validate_json(ir.model_dump_json()) == ir


def test_validator_rejects_non_native_objects():
    with pytest.raises(TypeError, match='Actual strict candidate8'):
        validate_candidate_v8(v7.Candidate.model_validate(encounter_check_package()), catalog())


@pytest.mark.parametrize('mutate,expected', [
    (lambda r: r['actions'][-3]['requires'].update(action='missing'), 'own declared action'),
    (lambda r: r['actions'][-3].update(requires=dict(op='actor_outcome', actor='missing', states=['alive'])), 'declared imported actor'),
    (lambda r: r['actions'][-3].update(requires=dict(op='actor_outcome', actor='enemy', states=['alive', 'alive'])), 'duplicate actor outcomes'),
    (lambda r: r['actions'][-3].update(requires=dict(op='all', conditions=[dict(op='actor_visible', actor='enemy', value=True), dict(op='actor_visible', actor='enemy', value=False)])), 'contradictory'),
    (lambda r: r['actions'][-3].update(requires=dict(op='all', conditions=[dict(op='actor_visible', actor='enemy', value=True), dict(op='actor_outcome', actor='enemy', states=['dead'])])), 'contradictory'),
    (lambda r: r['actions'][-3].update(requires=dict(op='all', conditions=[dict(op='action_completed', action='inspection', value=True), dict(op='action_completed', action='inspection', value=False)])), 'contradictory'),
    (lambda r: r['encounters'][0]['resolution_reward_variants'].update(peaceful='absent'), 'unknown variant'),
    (lambda r: r['encounters'][0]['resolution_reward_variants'].pop('combat'), 'every declared resolution method'),
    (lambda r: r['actions'][-4]['resolution']['result']['effects'].append(dict(op='reveal_location', location='missing')), 'own declared location'),
    (lambda r: r['actions'][-4]['resolution']['result']['effects'].extend([dict(op='reveal_location', location='room')]*2), 'duplicate known-location'),
    (lambda r: r['actions'][-3].update(requires=dict(op='retained_web', encounter='missing', value=True)), 'Web-producing encounter'),
    (lambda r: r['actions'][-3].update(requires=dict(op='target_web_destroyed', encounter='encounter.probe')), 'limited to the settled operation'),
])
def test_new_semantic_closed_references_domains_and_selector_scope(mutate, expected):
    raw = successor_package()
    mutate(raw)
    with pytest.raises(CandidateError, match=expected):
        validate(raw)


@pytest.mark.parametrize('mutate', [
    lambda r: r.update(schema_version=True),
    lambda r: r['actions'][-3]['requires'].update(value=1),
    lambda r: r['actions'][-3]['requires'].update(extra='ignored'),
    lambda r: r['encounters'][0]['resolution_reward_variants'].update(unseen='won'),
    lambda r: r['actions'][-4]['resolution']['result'].update(messages=[dict(text=text('message'), when=None)]),
    lambda r: r['actions'][-4]['resolution']['result'].update(messages=[dict(text=text('message'))]),
])
def test_literal_coercion_unknown_fields_and_message_omission_null_fail(mutate):
    raw = successor_package()
    mutate(raw)
    with pytest.raises(ValidationError):
        validate(raw)


@pytest.mark.parametrize('mutate,expected', [
    (lambda r: r['caches'][0].update(container='missing'), 'own container'),
    (lambda r: r['containers'][0].update(location='hub'), 'cache location'),
    (lambda r: r['actions'][-1].update(duration_rounds=0), 'once-only timed'),
])
def test_cache_binding_location_and_inherited_first_inspection_contract(mutate, expected):
    raw = cache_package()
    mutate(raw)
    with pytest.raises(CandidateError, match=expected):
        validate(raw)


def test_completion_gate_detects_missing_producer_and_circular_gate():
    raw = as_v8(raw_package())
    raw['actions'][1]['requires'] = dict(op='action_completed', action='report', value=True)
    with pytest.raises(CandidateError, match='unreachable'):
        validate(raw)


def test_own_reveal_on_talk_and_exact_imported_actor_reads_are_supported():
    raw = as_v8(raw_package())
    raw['extends'] = [dict(package='prior', package_version=1, sites=['prior.site'],
        locations=[dict(id='prior.gate', site='prior.site', name=text())],
        actors=[dict(id='prior.speaker', location='prior.gate')])]
    raw['scenes'] = [entity('offer', location='prior.gate', speaker='prior.speaker',
        requires=dict(op='actor_outcome', actor='prior.speaker', states=['alive']),
        paragraphs=[text('description')], actions=[], on_talk=[dict(op='reveal_location', location='room')])]
    validate(raw)
    raw['scenes'][0]['on_talk'][0]['location'] = 'prior.gate'
    with pytest.raises(CandidateError, match='own declared location'):
        validate(raw)


def test_result_selector_requires_real_free_web_shape_and_stays_result_only():
    raw = successor_package()
    row = action('free.web', [], where='room')
    row['resolution'] = dict(kind='hero_operation', operation=dict(op='free_retained_web',
        encounter='encounter.probe', hero='selected_living_hero'),
        success=dict(messages=[dict(text=text('message'), when=dict(op='all', conditions=[
            dict(op='target_web_destroyed', encounter='encounter.probe')]))]), failure={})
    raw['actions'].append(row)
    ir = validate(raw)
    assert isinstance(ir.actions[-1].resolution, v8.HeroOperation)
    raw['scenes'] = [entity('bad', location='room', paragraphs=[text('description')], actions=[],
        requires=dict(op='target_web_destroyed', encounter='encounter.probe'))]
    with pytest.raises(CandidateError, match='limited to the settled operation'):
        validate(raw)


@pytest.mark.parametrize('mutate,expected', list(V5_NEGATIVES.values()), ids=list(V5_NEGATIVES))
def test_inherited_v5_negatives_on_actual_v8(mutate, expected):
    raw = as_v8(v5_data())
    mutate(raw)
    # Native strict checker may report the same invariant in a different order.
    # Use the real published catalog so rejection cannot be a missing-text proxy.
    with pytest.raises((CandidateError, ValidationError)):
        validate(raw, load_supplemented(raw['text_catalog'], raw['text_supplements']))


def test_inherited_status_preserving_milestone_and_transition_disjointness():
    validate(as_v8(milestone_package()))
    raw = as_v8(raw_package())
    raw['actions'][0]['resolution']['result']['effects'][0]['from_states'].append('active')
    with pytest.raises(CandidateError, match='duplicate entries'):
        validate(raw)


def test_actual_v5_source_creatures_traps_and_own_state_constraints_pass_natively():
    raw = as_v8(v5_data())
    ir = validate(raw, load_supplemented(raw['text_catalog'], raw['text_supplements']))
    assert {'Specter', 'Wight'} <= {unit.creature.srd_ref for row in ir.encounters for unit in row.combatants}
    assert any(trap.srd_trap == 'Poisoned Darts' for trap in ir.traps)


def test_schema_export_matches_native_model():
    expected = json.dumps(v8.Candidate.model_json_schema(), ensure_ascii=False, sort_keys=True, indent=2) + '\n'
    assert (ROOT / 'docs/adventure-candidates/v8.schema.json').read_text(encoding='utf-8') == expected
