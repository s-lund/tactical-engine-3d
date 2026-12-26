"""Hand-authored candidate7 contracts and frozen-version differential negatives.

These are evaluator development probes, never initial imports or gameplay/G2
evidence. Rules: rules/SRD_CC_v5.2.pdf; exact existing registries; see NOTICE.
"""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from adventure import candidate as v1
from adventure import candidate_v5 as v5
from adventure import candidate_v6 as v6
from adventure import candidate_v7 as v7
from adventure.candidate_validation import CandidateError
from adventure.candidate_v6_validation import validate_candidate_v6
from adventure.candidate_v5_validation import validate_candidate_v5
from adventure.candidate_v7_validation import validate_candidate_v7
from adventure.loader import load_supplemented_fast as load_supplemented, read_yaml_fast
from test_bm20_contract import MUTATIONS as V5_NEGATIVES, data as v5_data
from test_bm26b_contract import cabinet_package, geometry, own_state_package, raw_package
from test_candidate import action, catalog, entity, text, transition

ROOT = Path(__file__).resolve().parents[2]


def as_v7(raw):
    data = deepcopy(raw)
    data.update(schema_version=7, profile='authored-district-v7')
    # Explicit test-only flat geometry for old hand-authored medium creatures.
    # Preserve every actual creature, item, outcome, predicate and reward.
    for encounter in data.get('encounters', []):
        encounter.setdefault('geometry', geometry(encounter['width'], encounter['height']))
    return data


def validate(raw, cat=None):
    ir = v7.Candidate.model_validate(raw)
    before = ir.model_dump(mode='json')
    validate_candidate_v7(ir, cat or catalog())
    assert ir.model_dump(mode='json') == before
    return ir


def milestone_package():
    raw = as_v7(raw_package())
    raw['rewards'].append(entity('milestone', quest='survey', variants=[
        dict(id='earned', quest_status=None, gp=0, party_xp=400)]))
    raw['actions'].append(action('earn.milestone', [dict(op='claim_reward',
        event='milestone', variant='earned')], where='room'))
    return raw


def encounter_check_package():
    raw = as_v7(raw_package(battle=True))
    raw['flags'].append(entity('alerted', initial=False))
    raw['encounters'][0]['alerted_flag'] = 'alerted'
    raw['actions'].append(entity('risk.check', location='room', label=text(),
        confirmation=text('message'), duration_rounds=20,
        requires=dict(op='all', conditions=[dict(op='encounter_status',
            encounter='encounter.probe', state='unresolved'), dict(op='flag',
            flag='alerted', value=False)]),
        resolution=dict(kind='encounter_check', failure_encounter='encounter.probe',
            ability='dexterity', skill='stealth', dc=14, attempt='attempt.risk',
            policy='selected_living_hero_once_per_party',
            success=dict(effects=[dict(op='resolve_encounter', encounter='encounter.probe',
                method='peaceful')]), failure={})))
    return raw


def check(raw):
    return raw['actions'][-1]


def test_actual_v7_shape_preserves_input_and_inherited_attempt_ownership():
    raw = encounter_check_package()
    before = deepcopy(raw)
    ir = validate(raw)
    resolution = ir.actions[-1].resolution
    assert isinstance(resolution, v7.EncounterCheck)
    assert isinstance(resolution, v1.SkillCheck)
    assert ir.encounters[0].alerted_flag == 'alerted'
    assert v7.Candidate.model_validate_json(ir.model_dump_json()) == ir
    assert raw == before
    # This is a type roundtrip only; the shared runtime is a separate consumer.
    assert resolution.failure.effects == []


def test_status_preserving_milestone_and_terminal_settlements_coexist():
    ir = validate(milestone_package())
    event = ir.rewards[-1]
    assert event.quest == 'survey' and event.variants[0].quest_status is None
    assert ir.rewards[0].variants[0].quest_status == 'done'
    with pytest.raises(CandidateError, match='terminal status'):
        old = raw_package()
        old['rewards'].append(event.model_dump())
        validate_candidate_v6(v6.Candidate.model_validate(old), catalog())


@pytest.mark.parametrize('mutation,expected', [
    (lambda r: r['rewards'][-1].update(quest=None), 'needs one quest or encounter owner'),
    (lambda r: r['rewards'][-1].update(quest='absent'), 'own quest owner'),
    (lambda r: r['rewards'][-1].update(consumes_source='bundle_source'), 'cannot declare delivery'),
    (lambda r: r['rewards'][-1]['variants'].append(dict(id='done', quest_status='done', gp=0, party_xp=0)), 'cannot mix'),
    (lambda r: check(r)['resolution']['result']['effects'].append(transition('survey', 'active', 'done')), 'preserve its owner'),
    (lambda r: check(r)['resolution']['result']['effects'].append(dict(op='claim_reward', event='milestone', variant='earned')), 'duplicate writes'),
    (lambda r: r['rewards'][-1]['variants'].append(dict(r['rewards'][-1]['variants'][0])), 'duplicate entries'),
    (lambda r: check(r)['resolution']['result']['effects'][0].update(variant='missing'), 'unknown reward variant'),
])
def test_milestone_policy_refuses_unowned_delivery_transition_and_double_claim(mutation, expected):
    raw = milestone_package()
    mutation(raw)
    with pytest.raises(CandidateError, match=expected):
        validate(raw)


def test_milestone_cannot_use_an_imported_quest_or_encounter_owner():
    raw = milestone_package()
    raw['extends'] = [dict(package='prior', package_version=1, quests=[dict(id='prior.quest',
        states=['active', 'done'])])]
    raw['rewards'][-1]['quest'] = 'prior.quest'
    with pytest.raises(CandidateError, match='own quest owner'):
        validate(raw)
    raw = as_v7(raw_package(battle=True))
    raw['rewards'][-1]['quest'] = 'survey'
    with pytest.raises(CandidateError, match='encounter resolution cannot own'):
        validate(raw)


@pytest.mark.parametrize('mutation,expected', [
    (lambda r: check(r).update(confirmation=None), 'confirmed timed local'),
    (lambda r: check(r).update(duration_rounds=0), 'confirmed timed local'),
    (lambda r: check(r).update(trigger='combat_resolved', encounter='encounter.probe'), 'confirmed timed local'),
    (lambda r: check(r).update(location='hub'), 'own local encounter'),
    (lambda r: check(r).update(mirror_of='observe'), 'without navigation/mirror'),
    (lambda r: check(r).update(navigation=dict(kind='document', document='absent')), 'without navigation/mirror'),
    (lambda r: check(r)['resolution'].update(failure_encounter='absent'), 'own local encounter'),
    (lambda r: check(r)['requires']['conditions'][0].update(state='combat'), 'unresolved failure encounter'),
    (lambda r: check(r)['requires']['conditions'][1].update(value=True), 'alert latch false'),
    (lambda r: check(r).update(requires=dict(op='any', conditions=[check(r)['requires'], dict(op='always')])), 'every alternative'),
    (lambda r: check(r)['resolution']['success']['effects'][0].update(method='departed'), 'solely resolve'),
    (lambda r: check(r)['resolution']['success']['effects'][0].update(encounter='absent'), 'solely resolve'),
    (lambda r: check(r)['resolution']['success']['effects'].append(dict(op='set_flag', flag='open', value=True)), 'solely resolve'),
    (lambda r: check(r)['resolution'].update(failure=dict(effects=[dict(op='start_encounter', encounter='encounter.probe')])), 'failure effects must be empty'),
    (lambda r: check(r)['resolution'].update(failure=dict(effects=[dict(op='claim_reward', event='encounter_reward', variant='won')])), 'failure effects must be empty'),
    (lambda r: check(r)['resolution'].update(skill='investigation'), 'unsupported ability/skill'),
    (lambda r: check(r)['resolution'].update(attempt='open'), 'attempt ID must have one'),
    (lambda r: r['actions'].append(dict(check(r), id='risk.second')), 'attempt ID must have one'),
])
def test_encounter_check_is_a_bounded_typed_consequence(mutation, expected):
    raw = encounter_check_package()
    mutation(raw)
    with pytest.raises(CandidateError, match=expected):
        validate(raw)


def test_dark_encounter_check_requires_whole_duration_light_and_every_branch_guards():
    raw = encounter_check_package()
    raw['locations'][1]['lighting'] = 'dark'
    with pytest.raises(CandidateError, match='whole duration'):
        validate(raw)
    light = dict(op='carried_light', active=True, minimum_rounds=20)
    check(raw)['requires']['conditions'].append(light)
    validate(raw)
    light['minimum_rounds'] = 19
    with pytest.raises(CandidateError, match='whole duration'):
        validate(raw)


@pytest.mark.parametrize('mutation,expected', [
    (lambda r: r['encounters'][0].update(alerted_flag='absent'), 'own initially-false'),
    (lambda r: r['flags'][-1].update(initial=True), 'own initially-false'),
    (lambda r: r['encounters'].append(dict(r['encounters'][0], id='other.encounter')), 'one encounter only'),
    (lambda r: r.setdefault('scenes', []).append(entity('greeting', location='room', speaker='giver', requires=dict(op='always'),
        greeting=dict(seen_flag='alerted', text=text()), paragraphs=[text('description')])), 'cannot be a greeting'),
    (lambda r: r['actions'][0]['resolution']['result']['effects'].append(dict(op='set_flag', flag='alerted', value=True)), 'cannot be written'),
    (lambda r: check(r)['resolution']['failure'].update(effects=[dict(op='set_flag', flag='alerted', value=False)]), 'cannot be written'),
])
def test_alert_latch_is_engine_owned_and_exclusive(mutation, expected):
    raw = encounter_check_package()
    mutation(raw)
    with pytest.raises(CandidateError, match=expected):
        validate(raw)


@pytest.mark.parametrize('mode', ['skill', 'unconfirmed', 'multi_effect', 'remote'])
def test_ordinary_combat_entry_keeps_the_fixed_confirmed_local_sole_effect_rule(mode):
    raw = as_v7(raw_package(battle=True))
    start = action('attack', [dict(op='start_encounter', encounter='encounter.probe')],
        where='room', confirmation=text('message'))
    if mode == 'skill':
        start['resolution'] = dict(kind='skill_check', attempt='attempt.attack',
            ability='dexterity', skill='stealth', dc=14, policy='selected_living_hero_once_per_party',
            success={}, failure=start['resolution']['result'])
    elif mode == 'unconfirmed':
        start.pop('confirmation')
    elif mode == 'multi_effect':
        start['resolution']['result']['effects'].append(dict(op='set_flag', flag='open', value=True))
    else:
        start['location'] = 'hub'
    raw['actions'].append(start)
    with pytest.raises(CandidateError, match='confirmed fixed|sole effect|must be local|unknown campaign fact'):
        validate(raw)


LEGACY_NEGATIVES = [
    ('identity', lambda r: r['locations'].append(deepcopy(r['locations'][0]))),
    ('entry', lambda r: r.update(entry='absent')),
    ('actor location', lambda r: r['actors'][0].update(location='absent')),
    ('route endpoint', lambda r: r['routes'][0].update(end='absent')),
    ('self route', lambda r: r['routes'][0].update(end='hub')),
    ('route kind', lambda r: r['routes'][0].update(kind='passage')),
    ('quest giver', lambda r: r['quests'][0].update(giver='absent')),
    ('quest initial', lambda r: r['quests'][0].update(initial='done')),
    ('quest success', lambda r: r['quests'][0].update(required_success=['active'])),
    ('quest state duplicate', lambda r: r['quests'][0]['states'].append('active')),
    ('quest terminal source', lambda r: r['actions'][0]['resolution']['result']['effects'][0].update(from_states=['done'])),
    ('duplicate result write', lambda r: r['actions'][0]['resolution']['result']['effects'].append(transition('survey', 'offered', 'partial'))),
    ('terminal reward status', lambda r: r['rewards'][0]['variants'][0].update(quest_status='active')),
    ('reward variant', lambda r: r['actions'][3]['resolution']['result']['effects'][1].update(variant='absent')),
    ('reward transition', lambda r: r['actions'][3]['resolution']['result']['effects'].pop(0)),
    ('reward consume', lambda r: r['actions'][5]['resolution']['result']['effects'].pop(0)),
    ('item source', lambda r: r['item_sources'][0].update(item='absent')),
    ('source locality', lambda r: r['actions'][2].update(location='hub')),
    ('text ID', lambda r: r.update(title=text('absent'))),
    ('text kind', lambda r: r['facts'][0].update(text=text())),
    ('interior discovery', lambda r: r['locations'][1].update(map_layer='interior', initially_known=True)),
    ('source path', lambda r: r['sources'][0].update(path='../outside')),
    ('evidence source', lambda r: r['locations'][0]['evidence'][0].update(source='absent')),
    ('circular gate', lambda r: r['actions'][0].update(location='room')),
    ('missing producer', lambda r: r.update(actions=[a for a in r['actions'] if a['id'] != 'take'])),
    ('contradictory guard', lambda r: r['actions'][1].update(requires=dict(op='all', conditions=[dict(op='flag', flag='open', value=True), dict(op='flag', flag='open', value=False)]))),
    ('unknown attempt', lambda r: r['actions'][1].update(requires=dict(op='attempted', attempt='absent', value=True))),
    ('navigation effect', lambda r: r['actions'][1].update(navigation=dict(kind='document', document='absent'))),
    ('object key', lambda r: r['authored_objects'][0].update(key_source='bundle_source')),
    ('object noise', lambda r: r['containers'][0]['force']['noise'].update(encounter='absent')),
    ('force HP bypass', lambda r: r['actions'].append(action('force', [dict(op='force_container', container='cabinet')], where='room'))),
    ('object defenses', lambda r: r['authored_objects'][0].update(immunities=['poison', 'poison'])),
    ('object contents', lambda r: r['containers'][0].update(contents_policy='granted_on_open')),
    ('object definition duplicate', lambda r: r['authored_objects'].append(dict(r['authored_objects'][0], id='object.second'))),
    ('noise own repetition', lambda r: r['encounters'][0].update(noise_locations=['room'])),
    ('full footprint', lambda r: r['encounters'][0]['combatants'][0].update(x=14)),
    ('real gear', lambda r: r['encounters'][0]['combatants'][0].update(recoverable_gear=['longsword'])),
    ('real language', lambda r: r['encounters'][0]['combatants'][0].update(second_language='elvish')),
    ('surface duplicate', lambda r: r['encounters'][0]['geometry']['surfaces'].append(dict(r['encounters'][0]['geometry']['surfaces'][0]))),
    ('surface partition', lambda r: r['encounters'][0]['geometry']['blocked_cells'].append(dict(x=7, y=12))),
    ('operation owns time', lambda r: r['actions'][-1].update(duration_rounds=10)),
    ('operation owns endpoint', lambda r: r['actions'][-1].update(location='hub')),
    ('operation key', lambda r: r['actions'][-1]['resolution']['operation'].update(key_source='bundle_source')),
]


@pytest.mark.parametrize('name,mutate', LEGACY_NEGATIVES, ids=[row[0] for row in LEGACY_NEGATIVES])
def test_frozen_v6_rejection_is_preserved_on_actual_v7_input(name, mutate):
    raw = cabinet_package()
    mutate(raw)
    with pytest.raises(CandidateError):
        validate_candidate_v6(v6.Candidate.model_validate(raw), catalog())
    before = deepcopy(raw)
    with pytest.raises(CandidateError):
        validate(as_v7(raw))
    assert raw == before


@pytest.mark.parametrize('name', list(V5_NEGATIVES))
def test_frozen_v5_negative_registry_import_and_text_contracts_are_direct(name):
    raw = v5_data()  # Published hand-authored development fixture; never raw imports.
    mutate, message = V5_NEGATIVES[name]
    mutate(raw)
    cat = load_supplemented(raw['text_catalog'], raw['text_supplements'])
    with pytest.raises(CandidateError, match=message):
        validate_candidate_v5(v5.Candidate.model_validate(raw), cat)
    # The shape adapter has already passed below; these must be semantic errors.
    with pytest.raises(CandidateError):
        validate(as_v7(raw), cat)


def test_actual_v5_traps_imported_facts_and_transitive_sites_pass_without_stand_ins():
    raw = v5_data()
    before = deepcopy(raw)
    ir = validate(as_v7(raw), load_supplemented(raw['text_catalog'], raw['text_supplements']))
    assert any(trap.srd_trap == 'Poisoned Darts' for trap in ir.traps)
    assert {'Specter', 'Wight'} <= {u.creature.srd_ref for e in ir.encounters for u in e.combatants}
    assert raw == before


@pytest.mark.parametrize('context', ['rest', 'description'])
def test_v6_own_state_boundaries_keep_new_span_phase_and_refuse_external_reads(context):
    validate(as_v7(own_state_package(context, dict(op='span_phase', span='span.probe', phase='prepared'))))
    raw = as_v7(own_state_package(context, dict(op='carried_light', active=True, minimum_rounds=1)))
    with pytest.raises(CandidateError, match='own declared state'):
        validate(raw)


@pytest.mark.parametrize('change', [
    lambda r: r.update(schema_version=True),
    lambda r: r.update(party_size='4'),
    lambda r: r.update(runtime_admission=True),
    lambda r: check(r)['resolution'].update(dc=True),
    lambda r: check(r)['resolution'].update(failure_encounter=4),
    lambda r: r['encounters'][0].update(alerted_flag=True),
    lambda r: r['rewards'][-1]['variants'][0].update(party_xp='400'),
])
def test_new_shapes_keep_strict_scalars_and_refuse_support_flags(change):
    raw = encounter_check_package()
    change(raw)
    with pytest.raises(ValidationError):
        v7.Candidate.model_validate(raw)


def test_checker_never_calls_a_legacy_full_validator_or_projection():
    path = ROOT / 'engine-backend/adventure/candidate_v7_validation.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            assert 'projection' not in name
            assert name not in {f'validate_candidate_v{i}' for i in range(1, 7)} | {'validate_candidate'}
    # Purity/differential probes above also assert no actual candidate mutation.


_LEGACY_MIRROR_RAW = None


def legacy_mirror_package():
    global _LEGACY_MIRROR_RAW
    if _LEGACY_MIRROR_RAW is None:
        from campaign_packages import UNDERCASTLE
        _LEGACY_MIRROR_RAW = read_yaml_fast(UNDERCASTLE)
    return deepcopy(_LEGACY_MIRROR_RAW)


def row(raw, table, key):
    return next(r for r in raw[table] if r['id'] == key)


def test_actual_legacy_mirror_package_passes_directly_with_full_geometry():
    raw = legacy_mirror_package()
    ir = validate(as_v7(raw), load_supplemented(raw['text_catalog'], raw['text_supplements']))
    assert any(action.mirror_of for action in ir.actions)


MIRROR_NEGATIVES = [
    ('different duration', lambda r: row(r, 'actions', 'action.bmu.wedge_study').update(duration_rounds=20)),
    ('different end', lambda r: row(r, 'actions', 'action.bmu.search_passage_study').update(location='loc.bmu.gallery')),
    ('nontrap original', lambda r: row(r, 'actions', 'action.bmu.deface_study').update(mirror_of='action.bmu.chart_study')),
    ('nonmirror original', lambda r: row(r, 'actions', 'action.bmu.deface_study').update(mirror_of='action.bmu.wedge_study')),
    ('absent original', lambda r: row(r, 'actions', 'action.bmu.deface_study').update(mirror_of='absent')),
    ('duplicate mirror', lambda r: r['actions'].append(dict(row(r, 'actions', 'action.bmu.wedge_study'), id='other.mirror'))),
    ('local trap', lambda r: row(r, 'traps', 'trap.bmu.statue').update(access='own_location')),
    ('remote lock trap', lambda r: row(r, 'traps', 'trap.bmu.needle').update(access='route_ends')),
    ('unshown mirror', lambda r: row(r, 'scenes', 'scene.bmu.study_wedge').update(actions=[])),
    ('wrong scene original', lambda r: row(r, 'scenes', 'scene.bmu.study_wedge').update(mirror_of='absent')),
    ('mirror scene original', lambda r: row(r, 'scenes', 'scene.bmu.study_wedge').update(mirror_of='scene.bmu.study_deface')),
    ('scene body mismatch', lambda r: row(r, 'scenes', 'scene.bmu.study_wedge').update(paragraphs=[dict(text_id='bmu.statue.fires')])),
    ('own scene mirror', lambda r: row(r, 'scenes', 'scene.bmu.study_search')['actions'].append('action.bmu.wedge_study')),
    ('unmarked remote', lambda r: row(r, 'actions', 'action.bmu.search_passage_study').pop('mirror_of')),
    ('absent mirror label', lambda r: row(r, 'actions', 'action.bmu.wedge_study').update(label=dict(text_id='absent'))),
    ('unknown mirror evidence', lambda r: row(r, 'actions', 'action.bmu.wedge_study')['evidence'][0].update(source='absent')),
    ('supplement duplicate', lambda r: r['text_supplements'].append(r['text_supplements'][0])),
]


@pytest.mark.parametrize('name,mutate', MIRROR_NEGATIVES, ids=[r[0] for r in MIRROR_NEGATIVES])
def test_mirror_legacy_negatives(name, mutate):
    raw = legacy_mirror_package()
    cat = load_supplemented(raw['text_catalog'], raw['text_supplements'])
    mutate(raw)
    with pytest.raises(CandidateError):
        validate(as_v7(raw), cat)


PRESENTATION_NEGATIVES = [
    ('navigation duration', lambda r: row(r, 'actions', 'action.bmu.read_recommendation_temple').update(duration_rounds=1)),
    ('document absent', lambda r: row(r, 'actions', 'action.bmu.read_recommendation_temple')['navigation'].update(document='absent')),
    ('greeting flag absent', lambda r: row(r, 'scenes', 'scene.bmu.temple_potions')['greeting'].update(seen_flag='absent')),
    ('greeting initial true', lambda r: row(r, 'flags', 'flag.bmu.potions_greeting').update(initial=True)),
    ('greeting text kind', lambda r: row(r, 'scenes', 'scene.bmu.temple_potions')['greeting'].update(text=dict(text_id='bmu.name.stair'))),
    ('greeting without speaker', lambda r: row(r, 'scenes', 'scene.bmu.temple_potions').update(speaker=None)),
    ('greeting duplicate', lambda r: r['scenes'].append(dict(row(r, 'scenes', 'scene.bmu.temple_potions'), id='other.greeting'))),
    ('greeting authored read', lambda r: row(r, 'actions', 'action.bmu.chart_stair').update(requires=dict(op='flag', flag='flag.bmu.potions_greeting', value=True))),
    ('greeting authored write', lambda r: row(r, 'actions', 'action.bmu.chart_stair')['resolution']['result']['effects'].append(dict(op='set_flag', flag='flag.bmu.potions_greeting', value=True))),
    ('message trap absent', lambda r: row(r, 'actions', 'action.bmu.disarm_needle')['resolution']['result']['messages'][0].update(when=dict(op='trap_status', trap='absent', state='disarmed'))),
]


@pytest.mark.parametrize('name,mutate', PRESENTATION_NEGATIVES, ids=[r[0] for r in PRESENTATION_NEGATIVES])
def test_presentation_legacy_negatives(name, mutate):
    raw = legacy_mirror_package()
    mutate(raw)
    with pytest.raises(CandidateError):
        validate(as_v7(raw), load_supplemented(raw['text_catalog'], raw['text_supplements']))


DEVICE_NEGATIVES = [
    ('statue save', lambda r: row(r, 'traps', 'trap.bmu.statue')['save'].update(dc=14)),
    ('statue damage', lambda r: row(r, 'traps', 'trap.bmu.statue')['damage'].update(die=8)),
    ('needle condition', lambda r: row(r, 'traps', 'trap.bmu.needle')['condition'].update(duration_rounds=1)),
    ('statue thresholds', lambda r: row(r, 'traps', 'trap.bmu.statue')['discovery']['tiers'][0].update(minimum_total=11)),
    ('statue adaptation', lambda r: row(r, 'traps', 'trap.bmu.statue').update(adaptation=None)),
    ('needle disarm DC', lambda r: row(r, 'traps', 'trap.bmu.needle')['disarm'][0].update(dc=14)),
    ('needle disarm tier', lambda r: row(r, 'traps', 'trap.bmu.needle')['disarm'][0].update(requires_tier='absent')),
    ('warning tier', lambda r: row(r, 'traps', 'trap.bmu.statue')['warning'].update(tier='absent')),
    ('route trap ownership', lambda r: row(r, 'traps', 'trap.bmu.statue')['trigger'].update(route='route.bmu.gate_stair')),
    ('route trap targets', lambda r: row(r, 'traps', 'trap.bmu.statue').update(targets='triggering_hero')),
    ('lock trap targets', lambda r: row(r, 'traps', 'trap.bmu.needle').update(targets='all_living_heroes')),
    ('lock trap box', lambda r: row(r, 'traps', 'trap.bmu.needle')['trigger'].update(container='absent')),
    ('lock DC', lambda r: r['containers'][0]['lock'].update(dc=14)),
    ('noise wrong location', lambda r: row(r, 'encounters', r['containers'][0]['force']['noise']['encounter']).update(noise_locations=[])),
    ('shop keeper location', lambda r: r['shops'][0].update(keeper='actor.bmu.ilvaren')),
    ('shop duplicate stock', lambda r: r['shops'][0]['stock'].append(dict(r['shops'][0]['stock'][0]))),
    ('unoffered service', lambda r: r.update(actions=[a for a in r['actions'] if not any(e['op'] == 'use_service' for e in a['resolution'].get('result', {}).get('effects', []))], scenes=[])),
]


@pytest.mark.parametrize('name,mutate', DEVICE_NEGATIVES, ids=[r[0] for r in DEVICE_NEGATIVES])
def test_legacy_device_negatives(name, mutate):
    raw = legacy_mirror_package()
    mutate(raw)
    with pytest.raises(CandidateError):
        validate(as_v7(raw), load_supplemented(raw['text_catalog'], raw['text_supplements']))


V6_NEGATIVES = [
    ('object missing container', lambda r: r['authored_objects'][0].update(container='absent')),
    ('object missing noise', lambda r: r['authored_objects'][0].update(noise_encounter='absent')),
    ('object evidence', lambda r: r['authored_objects'][0]['evidence'][0].update(source='absent')),
    ('unknown span predicate', lambda r: r['actions'][0].update(requires=dict(op='span_phase', span='absent', phase='repaired'))),
    ('actual unknown creature', lambda r: r['encounters'][0]['combatants'][0]['creature'].update(srd_ref='Unknown Creature')),
    ('actual footprint overlap', lambda r: [r['actors'].append(entity('enemy.other', location='room', name=None)), r['encounters'][0]['combatants'].append(dict(r['encounters'][0]['combatants'][0], actor='enemy.other', x=4))]),
    ('geometry footprint support', lambda r: next(s for s in r['encounters'][0]['geometry']['surfaces'] if s['x'] == 3 and s['y'] == 3).update(height_feet=10)),
    ('geometry zone support', lambda r: next(s for s in r['encounters'][0]['geometry']['surfaces'] if s['x'] == 6 and s['y'] == 12).update(height_feet=10)),
    ('operation wrong object', lambda r: r['actions'][-1].update(once=False, resolution=dict(kind='hero_operation', operation=dict(op='damage_authored_object', object='absent', hero='selected_living_hero'), success={}, failure={}))),
    ('operation once damage', lambda r: r['actions'][-1].update(resolution=dict(kind='hero_operation', operation=dict(op='damage_authored_object', object='object.cabinet', hero='selected_living_hero'), success={}, failure={}))),
    ('operation invalid Web', lambda r: r['actions'][-1].update(once=False, resolution=dict(kind='hero_operation', operation=dict(op='free_retained_web', encounter='absent', hero='selected_living_hero'), success={}, failure={}))),
    ('supply missing location', lambda r: r.update(personal_supplies=[entity('supply.rope', location='absent', item='rope', price_gp=1, quantity=1, weight_lb=5)])),
]


@pytest.mark.parametrize('name,mutate', V6_NEGATIVES, ids=[r[0] for r in V6_NEGATIVES])
def test_v6_definition_and_geometry_negatives(name, mutate):
    raw = as_v7(cabinet_package())
    mutate(raw)
    with pytest.raises(CandidateError):
        validate(raw)


def test_actual_intrinsic_domains_preserve_declared_effects():
    raw = as_v7(own_state_package('rest', dict(op='always')))
    raw['actions'][0]['requires'] = dict(op='span_phase', span='span.probe', phase='repaired')
    # Without an actual repair producer, offered survey cannot become active.
    with pytest.raises(CandidateError, match='required_success'):
        validate(raw)
    raw['actions'].append(entity('repair', location='hub', label=text(), requires=dict(op='always'),
        duration_rounds=0, resolution=dict(kind='hero_operation', operation=dict(op='attempt_repair',
            span='span.probe', hero='selected_living_hero'), success={}, failure={})))
    validate(raw)
    # Declared branches remain visible to terminal payout and duplicate-write checks.
    raw['actions'][-1]['resolution']['success']['effects'] = [dict(op='claim_reward', event='survey_reward', variant='full')]
    with pytest.raises(CandidateError, match='atomically transition'):
        validate(raw)


def imported_probe():
    raw = as_v7(cabinet_package())
    raw['extends'] = [dict(package='prior', package_version=1, sites=['prior.site'],
        locations=[dict(id='prior.room', site='prior.site', name=text())],
        actors=[dict(id='prior.actor', location='prior.room')],
        quests=[dict(id='prior.quest', states=['offered', 'done'])],
        campaign_facts=['prior.campaign_fact'], facts=['prior.fact'])]
    return raw


def cache_probe(raw, gear='leather'):
    raw['caches'] = [entity('cache', location='room', perception_dc=12,
        policy='first_lit_inspection_each_living_member_no_retry', gear_pool=[gear],
        selection='one_missing_usable_or_none_frozen_on_discovery', reward_note='Test-only probe.')]
    return raw


BASE_STAGE_NEGATIVES = [
    ('self extension', lambda r: r['extends'][0].update(package='probe')),
    ('imported states repeat', lambda r: r['extends'][0]['quests'][0]['states'].append('offered')),
    ('imported actor location', lambda r: r['extends'][0]['actors'][0].update(location='room')),
    ('extension repeat', lambda r: r['extends'].append(deepcopy(r['extends'][0]))),
    ('import cross-kind repeat', lambda r: r['extends'][0]['sites'].append('prior.campaign_fact')),
    ('quest imported write', lambda r: r['actions'][0]['resolution']['result']['effects'].append(transition('prior.quest', 'offered', 'done'))),
    ('quest imported status', lambda r: r['actions'][1].update(requires=dict(op='quest_status', quest='prior.quest', states=['absent']))),
    ('quest own status', lambda r: r['actions'][1].update(requires=dict(op='quest_status', quest='survey', states=['absent']))),
    ('catalog identity', lambda r: r.update(text_catalog='absent')),
    ('speaker own location', lambda r: r['actions'][1].update(speaker='giver')),
    ('speaker imported location', lambda r: r['actions'][1].update(speaker='prior.actor')),
    ('speaker absent', lambda r: r['actions'][1].update(speaker='absent')),
    ('campaign fact absent read', lambda r: r['actions'][1].update(requires=dict(op='campaign_fact', fact='absent', value=True))),
    ('campaign fact imported write', lambda r: r['actions'][1]['resolution']['result']['effects'].append(dict(op='set_campaign_fact', fact='prior.campaign_fact'))),
    ('campaign fact absent write', lambda r: r['actions'][1]['resolution']['result']['effects'].append(dict(op='set_campaign_fact', fact='absent'))),
    ('actor unnamed giver', lambda r: r['actors'][0].update(name=None)),
    ('site art role', lambda r: r['assets'][0].update(role='portrait')),
    ('route all imported', lambda r: r['routes'][0].update(start='prior.room', end='prior.other')),
    ('cache unsupported gear', lambda r: cache_probe(r, 'unknown_gear')),
    ('unowned delivery', lambda r: r['rewards'][-1].update(consumes_source='bundle_source')),
    ('encounter reward variant', lambda r: r['encounters'][0].update(reward_variant='absent')),
    ('encounter shared event', lambda r: r['encounters'].append(dict(r['encounters'][0], id='second.encounter'))),
    ('combatant wrong location', lambda r: r['actors'][-1].update(location='hub')),
    ('combatant overlap', lambda r: r['encounters'][0]['combatants'].append(deepcopy(r['encounters'][0]['combatants'][0]))),
    ('combatant deployment', lambda r: r['encounters'][0]['combatants'][0].update(x=6, y=12)),
    ('combatant unsupported gear', lambda r: r['encounters'][0]['combatants'][0].update(recoverable_gear=['unknown_gear'])),
    ('actual unresolved ref', lambda r: r['encounters'][0]['combatants'][0]['creature'].update(srd_ref='Unknown Creature')),
    ('actual source gear', lambda r: r['encounters'][0]['combatants'][0].update(recoverable_gear=['longsword'])),
    ('variant source gear', lambda r: r['encounters'][0]['combatants'][0].update(creature=dict(kind='variant', variant='bandit_shortsword_v1'))),
    ('callback missing identity', lambda r: r['actions'][1].update(trigger='combat_resolved')),
    ('callback wrong location', lambda r: r['actions'][0].update(trigger='combat_resolved', encounter='encounter.probe')),
    ('encounter reward double award', lambda r: r['actions'][1]['resolution']['result']['effects'].append(dict(op='claim_reward', event='encounter_reward', variant='won'))),
    ('container remote', lambda r: r['actions'].append(action('pick', [dict(op='pick_lock', container='cabinet')]))),
    ('container noise confirmation', lambda r: r['actions'].append(action('force', [dict(op='force_container', container='cabinet')], where='room', confirmation=text('message')))),
    ('container content policy', lambda r: [r['containers'][0].update(contents_policy='granted_on_open'), r['actions'].append(action('take.box', [dict(op='take_container', container='cabinet')], where='room'))]),
    ('container multi effect', lambda r: r['actions'].append(action('pick', [dict(op='pick_lock', container='cabinet'), dict(op='set_flag', flag='open', value=True)], where='room'))),
    ('resolve remote', lambda r: r['actions'].append(action('resolve', [dict(op='resolve_encounter', encounter='encounter.probe', method='peaceful')]))),
    ('combat without callback', lambda r: r['actions'].append(action('resolve', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')], where='room'))),
    ('peaceful callback', lambda r: r['actions'].append(action('resolve', [dict(op='resolve_encounter', encounter='encounter.probe', method='peaceful')], where='room', trigger='combat_resolved', encounter='encounter.probe'))),
    ('callback unresolved', lambda r: r['actions'].append(action('resolve', [], where='room', trigger='combat_resolved', encounter='encounter.probe'))),
    ('dark source discovery', lambda r: [r['locations'][1].update(lighting='dark'), r['actions'].append(action('reveal', [dict(op='reveal_source', source='bundle_source')], where='room'))]),
    ('cache remote', lambda r: [cache_probe(r), r['actions'].append(action('inspect', [dict(op='inspect_cache', cache='cache')]))]),
    ('cache needs duration light', lambda r: [cache_probe(r), r['actions'].append(action('inspect', [dict(op='inspect_cache', cache='cache')], where='room'))]),
    ('on talk needs speaker', lambda r: r.update(scenes=[entity('scene', location='hub', requires=dict(op='always'), paragraphs=[text('description')], on_talk=[transition('survey', 'offered', 'active')])])),
    ('on talk terminal', lambda r: r.update(scenes=[entity('scene', location='hub', speaker='giver', requires=dict(op='always'), paragraphs=[text('description')], on_talk=[transition('survey', 'done', 'active')])])),
    ('obstacle remote', lambda r: r.update(obstacles=[entity('obstacle', location='hub', cleared_flag='open', actions=['observe'])])),
    ('asset subject absent', lambda r: r['assets'][0].update(subjects=['absent'])),
]


@pytest.mark.parametrize('name,mutate', BASE_STAGE_NEGATIVES, ids=[r[0] for r in BASE_STAGE_NEGATIVES])
def test_direct_base_stage_preserves_every_legacy_family(name, mutate):
    # Isolated stages deliberately exercise checks shadowed by earlier stricter
    # stages. They are negative evaluator probes, never an admission path.
    from adventure.candidate_v7_validation import _base_checks
    raw = imported_probe()
    mutate(raw)
    ir = v7.Candidate.model_validate(raw)
    with pytest.raises(CandidateError):
        _base_checks(ir, catalog())


@pytest.mark.parametrize('name', list(V5_NEGATIVES))
def test_direct_v5_stage_preserves_shadowed_specific_errors(name):
    from adventure.candidate_v7_validation import _v5_checks
    raw = v5_data()
    mutate, _ = V5_NEGATIVES[name]
    mutate(raw)
    with pytest.raises(CandidateError):
        _v5_checks(v7.Candidate.model_validate(as_v7(raw)),
            load_supplemented(raw['text_catalog'], raw['text_supplements']))


V5_STAGE_EXTRA = [
    ('tier duplicate', lambda r: row(r, 'traps', 'trap.bmu2.darts')['discovery']['tiers'][1].update(id=row(r, 'traps', 'trap.bmu2.darts')['discovery']['tiers'][0]['id'])),
    ('disarm duplicate', lambda r: row(r, 'traps', 'trap.bmu2.darts')['disarm'].append(deepcopy(row(r, 'traps', 'trap.bmu2.darts')['disarm'][0]))),
    ('disarm absent tier', lambda r: row(r, 'traps', 'trap.bmu2.darts')['disarm'][0].update(requires_tier='absent')),
    ('warning absent tier', lambda r: row(r, 'traps', 'trap.bmu2.darts')['warning'].update(tier='absent')),
    ('trap absent route', lambda r: row(r, 'traps', 'trap.bmu2.darts')['trigger'].update(route='absent')),
    ('trap wrong target', lambda r: row(r, 'traps', 'trap.bmu2.darts').update(targets='triggering_hero')),
    ('trap absent location', lambda r: row(r, 'traps', 'trap.bmu2.darts').update(location='absent')),
    ('trap absent evidence', lambda r: row(r, 'traps', 'trap.bmu2.darts')['evidence'][0].update(source='absent')),
    ('quota missing', lambda r: row(r, 'traps', 'trap.bmu2.darts').update(max_triggers=None)),
    ('quota wrong reset', lambda r: row(r, 'traps', 'trap.bmu2.darts').update(reset='rearm')),
    ('description collision', lambda r: r['imported_descriptions'][0].update(id=r['locations'][0]['id'])),
    ('import fact-other collision', lambda r: r['extends'][0]['facts'].append(r['extends'][0]['locations'][0]['id'])),
    ('description location duplicate', lambda r: r['imported_descriptions'].append(dict(r['imported_descriptions'][0], id='other.description'))),
    ('description absent evidence', lambda r: r['imported_descriptions'][0]['evidence'][0].update(source='absent')),
    ('trap predicate absent tier', lambda r: r['actions'][0].update(requires=dict(op='trap_found', trap='trap.bmu2.darts', tier='absent', value=True))),
    ('trap result duplicate', lambda r: row(r, 'actions', 'action.bmu2.search_darts_archive')['resolution']['result']['effects'].append(deepcopy(row(r, 'actions', 'action.bmu2.search_darts_archive')['resolution']['result']['effects'][0]))),
    ('trap wrong trigger', lambda r: row(r, 'actions', 'action.bmu2.search_darts_archive').update(trigger='combat_resolved')),
    ('trap absent method', lambda r: row(r, 'actions', 'action.bmu2.search_darts_archive')['resolution']['result'].update(effects=[dict(op='disarm_trap', trap='trap.bmu2.darts', method='absent')])),
]


@pytest.mark.parametrize('name,mutate', V5_STAGE_EXTRA, ids=[r[0] for r in V5_STAGE_EXTRA])
def test_direct_v5_stage_additional_invariants(name, mutate):
    from adventure.candidate_v7_validation import _v5_checks
    raw = v5_data()
    mutate(raw)
    with pytest.raises(CandidateError):
        _v5_checks(v7.Candidate.model_validate(as_v7(raw)),
            load_supplemented(raw['text_catalog'], raw['text_supplements']))


def test_definition_stage_keeps_span_supply_and_declaration_checks():
    from adventure.candidate_v7_validation import _definition_checks
    changes = [
        lambda r: r['authored_spans'][0].update(id='open'),
        lambda r: r['authored_spans'][0].update(endpoints=['hub', 'hub']),
        lambda r: r.update(routes=[]),
        lambda r: r['authored_spans'][0].update(detour_locations=['hub', 'absent']),
        lambda r: r['actions'].append(entity('scout', location='absent', label=text(), requires=dict(op='always'), duration_rounds=0,
            resolution=dict(kind='hero_operation', operation=dict(op='scout_span', span='span.probe', hero='selected_living_hero', jump_mode='running'), success={}, failure={}))),
    ]
    for mutate in changes:
        raw = as_v7(own_state_package('rest', dict(op='always')))
        mutate(raw)
        with pytest.raises(CandidateError):
            _definition_checks(v7.Candidate.model_validate(raw), catalog())
    raw = as_v7(raw_package())
    raw['actions'][0].update(once=False, resolution=dict(kind='hero_operation', operation=dict(
        op='purchase_personal_supply', supply='absent', hero='selected_living_hero'), success={}, failure={}))
    with pytest.raises(CandidateError):
        _definition_checks(v7.Candidate.model_validate(raw), catalog())


def test_immutable_geometry_literals_dominate_clearance_and_full_endpoints_remain_checked():
    from adventure.candidate_v6_validation import geometry_issues
    from test_bm26b_contract import encounter
    raw = encounter(gallery=True)
    raw['geometry']['surfaces'][0]['height_feet'] = 20
    with pytest.raises(ValidationError):
        v7.Encounter.model_validate(raw)
    raw = encounter(gallery=True)
    raw['geometry']['climb_links'][0]['end']['x'] = 14
    assert any('both full endpoint' in s for s in geometry_issues(v7.Encounter.model_validate(raw)))
    raw = encounter(gallery=True)
    # The endpoint remains supported, but the actual swept handhold is blocked.
    raw['geometry']['surfaces'] = [s for s in raw['geometry']['surfaces'] if not (s['x'] == 3 and s['y'] == 2)]
    raw['geometry']['blocked_cells'].append(dict(x=3, y=2))
    raw['geometry']['climb_links'][0]['end']['y'] = 1
    assert any('swept full-footprint' in s for s in geometry_issues(v7.Encounter.model_validate(raw)))


@pytest.mark.parametrize('name,mutate', [r for r in MIRROR_NEGATIVES if r[0] not in {'own scene mirror', 'unmarked remote'}],
    ids=[r[0] for r in MIRROR_NEGATIVES if r[0] not in {'own scene mirror', 'unmarked remote'}])
def test_direct_mirror_stage_preserves_shadowed_predicates(name, mutate):
    from adventure.candidate_v7_validation import _mirror_checks
    raw = legacy_mirror_package()
    mutate(raw)
    with pytest.raises(CandidateError):
        _mirror_checks(v7.Candidate.model_validate(as_v7(raw)),
            load_supplemented(raw['text_catalog'], list(dict.fromkeys(raw['text_supplements']))))


def test_direct_mirror_declaration_and_speaker_checks():
    from adventure.candidate_v7_validation import _mirror_checks
    for mutate in [
        lambda r: r['actions'].append(deepcopy(r['actions'][0])),
        lambda r: row(r, 'scenes', 'scene.bmu.gallery_search').update(speaker='actor.bmu.dax'),
        lambda r: row(r, 'scenes', 'scene.bmu.study_wedge').update(location='loc.bmu.gallery'),
    ]:
        raw = legacy_mirror_package()
        mutate(raw)
        with pytest.raises(CandidateError):
            _mirror_checks(v7.Candidate.model_validate(as_v7(raw)),
                load_supplemented(raw['text_catalog'], raw['text_supplements']))


RICH_BASE_STAGE_NEGATIVES = [
    ('trap found unknown tier', lambda r: r['actions'][0].update(requires=dict(op='trap_found', trap='trap.bmu.statue', tier='absent', value=True))),
    ('trap disarm unknown method', lambda r: r['actions'].append(action('probe', [dict(op='disarm_trap', trap='trap.bmu.needle', method='absent')], where='loc.bmu.study'))),
    ('trap search not player', lambda r: row(r, 'actions', 'action.bmu.search_gallery').update(trigger='combat_resolved')),
    ('service remote', lambda r: r['actions'].append(action('probe', [dict(op='use_service', service='service.bmu.potions')], where='loc.bmu.study'))),
    ('dialogue speaker mismatch', lambda r: row(r, 'actions', 'action.bmu.chart_study')['resolution']['result'].update(messages=[dict(text=dict(text_id='bmu.mara.potions'), when=dict(op='always'))])),
    ('lock trap mismatched box', lambda r: r['containers'][0].update(trap=None)),
    ('bundle unnamed', lambda r: r['shops'][0]['stock'].append(dict(item='iron_spikes_10'))),
    ('equipment price absent', lambda r: r['shops'][0]['stock'].append(dict(item='unknown_equipment'))),
    ('equipment authored name', lambda r: r['shops'][0]['stock'].append(dict(item='longsword', name=dict(text_id='bmu.name.stair')))),
]


@pytest.mark.parametrize('name,mutate', RICH_BASE_STAGE_NEGATIVES, ids=[r[0] for r in RICH_BASE_STAGE_NEGATIVES])
def test_direct_base_stage_specific_text_devices_and_services(name, mutate):
    from adventure.candidate_v7_validation import _base_checks
    raw = legacy_mirror_package()
    mutate(raw)
    with pytest.raises(CandidateError):
        _base_checks(v7.Candidate.model_validate(as_v7(raw)),
            load_supplemented(raw['text_catalog'], raw['text_supplements']))


def test_direct_base_requires_actual_catalog_review():
    from adventure.candidate_v7_validation import _base_checks
    cat = catalog()
    cat.assets[0].review.status = 'draft'
    with pytest.raises(CandidateError, match='not approved'):
        _base_checks(v7.Candidate.model_validate(as_v7(raw_package())), cat)


def test_inventory_pins_actual_frozen_sources_and_resolves_each_direct_trace():
    original = (ROOT / 'docs/adventure-candidates/v7-invariants.json').read_text(encoding='utf-8')
    data = json.loads(original)
    release = json.loads((ROOT / 'docs/adventure-candidates/v7-invariants-runtime-traces-v1.json').read_text(encoding='utf-8'))
    assert release['format'] == 'candidate7-reviewed-trace-coordinate-release'
    assert release['version'] == 1 and release['reviewer'] == '/root'
    assert release['original_inventory_sha256_lf'] == hashlib.sha256(original.encode()).hexdigest()
    assert len(release['changes']) == 1 and release['changes'][0]['row_index'] == 5
    seen = set()
    for change in release['changes']:
        index, before, after = change['row_index'], change['before'], change['after']
        assert type(index) is int and index not in seen
        seen.add(index)
        assert data['rows'][index]['target'] == before
        assert before['path'] == after['path'] == 'engine-backend/adventure/composition_current.py'
        assert before['expression'] == after['expression']
        assert {key: value for key, value in before.items() if key != 'line'} == {
            key: value for key, value in after.items() if key != 'line'}
        assert after['line'] == before['line'] + 7
        data['rows'][index]['target'] = after
    successor = json.loads((ROOT / 'docs/adventure-candidates/v7-invariants-runtime-traces-v2.json').read_text(encoding='utf-8'))
    assert successor['format'] == 'candidate7-reviewed-trace-coordinate-release'
    assert successor['version'] == 2 and successor['reviewer'] == '/root'
    assert successor['original_inventory_sha256_lf'] == hashlib.sha256(original.encode()).hexdigest()
    first_release = (ROOT / 'docs/adventure-candidates/v7-invariants-runtime-traces-v1.json').read_text(encoding='utf-8')
    assert successor['supersedes_sha256_lf'] == hashlib.sha256(first_release.encode()).hexdigest()
    assert successor['supersedes'] == 'docs/adventure-candidates/v7-invariants-runtime-traces-v1.json'
    assert len(successor['changes']) == 1 and successor['changes'][0]['row_index'] == 5
    for change in successor['changes']:
        index, before, after = change['row_index'], change['before'], change['after']
        assert data['rows'][index]['target'] == before
        assert before['path'] == after['path'] == 'engine-backend/adventure/composition_current.py'
        assert {key: value for key, value in before.items() if key != 'line'} == {
            key: value for key, value in after.items() if key != 'line'}
        assert after['line'] == before['line'] + 7
        data['rows'][index]['target'] = after
    final = json.loads((ROOT / 'docs/adventure-candidates/v7-invariants-runtime-traces-v3.json').read_text(encoding='utf-8'))
    assert final['format'] == 'candidate7-reviewed-trace-coordinate-release'
    assert final['version'] == 3 and final['reviewer'] == '/root'
    assert final['original_inventory_sha256_lf'] == hashlib.sha256(original.encode()).hexdigest()
    previous = (ROOT / 'docs/adventure-candidates/v7-invariants-runtime-traces-v2.json').read_text(encoding='utf-8')
    assert final['supersedes_sha256_lf'] == hashlib.sha256(previous.encode()).hexdigest()
    assert final['supersedes'] == 'docs/adventure-candidates/v7-invariants-runtime-traces-v2.json'
    assert len(final['changes']) == 1 and final['changes'][0]['row_index'] == 5
    change = final['changes'][0]
    before, after = change['before'], change['after']
    assert data['rows'][change['row_index']]['target'] == before
    assert {key: value for key, value in before.items() if key != 'line'} == {
        key: value for key, value in after.items() if key != 'line'}
    assert after['line'] == before['line'] + 2
    data['rows'][change['row_index']]['target'] = after
    assert data['schema_version'] == 1 and len(data['rows']) == 223
    assert data['execution_summary']['executed'] == 221
    for row in data['rows']:
        source = (ROOT / row['source']).read_text(encoding='utf-8')
        assert hashlib.sha256(source.encode()).hexdigest() == row['sha256_lf']
        target = (ROOT / row['target']['path']).read_text(encoding='utf-8')
        line = row['target']['line']
        assert line >= 1 and line <= len(target.splitlines())
        assert row['disposition'] in {'direct_predicate', 'read_only_helper', 'explicit_policy', 'runtime_boundary'}
        assert row['review'] and row['test_evidence']
        assert row['target']['expression'] == target.splitlines()[line - 1].strip()
        assert row['execution']['test_cases'] or row['execution']['reason']
