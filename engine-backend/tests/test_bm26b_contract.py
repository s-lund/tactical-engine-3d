"""Hand-authored v6 negative contracts, not generator/oracle/player evidence.

SRD_CC_v5.2.pdf: Size/Space p16, Tree p257, Spider pp350–351,
Rope p99, Spikes p100, Long Jump pp184–185 and Objects pp177–178. See NOTICE.
"""
from copy import deepcopy

import pytest
from pydantic import ValidationError

from adventure import candidate_v6 as c
from adventure.candidate_validation import CandidateError
from adventure.candidate_v6_validation import (admit_candidate_v6, geometry_issues,
    resolve_creature_v6, validate_candidate_v6, validate_operation_bindings,
    validate_operation_intent, v5_projection)
from test_candidate import action, catalog, entity, package, text


def geometry(width=15, height=15, *, gallery=False):
    blocked = [{'x': x, 'y': y} for x in (0, 13, 14) for y in range(3)] if gallery else []
    blocked_keys = {(row['x'], row['y']) for row in blocked}
    links = []
    if gallery:
        links = [dict(id=f'link.one.{x}', footprint=1, start={'x': x, 'y': 3},
            end={'x': x, 'y': 2}, swept_columns=[x], vertical_feet=10, horizontal_feet=5,
            normal_cost_feet=25, climb_cost_feet=15, bidirectional=True) for x in (3, 4, 9, 10)]
        links += [dict(id=f'link.two.{x}', footprint=2, start={'x': x, 'y': 3},
            end={'x': x, 'y': 1}, swept_columns=[x, x + 1], vertical_feet=10, horizontal_feet=10,
            normal_cost_feet=30, climb_cost_feet=20, bidirectional=True) for x in (3, 9)]
    return dict(profile='uniform-stand-surfaces-v1', surfaces=[dict(x=x, y=y,
        height_feet=10 if gallery and y <= 2 else 0) for x in range(width) for y in range(height)
        if (x, y) not in blocked_keys], blocked_cells=blocked,
        ceiling_feet=20 if gallery else None, climb_links=links)


def encounter(*, tree=False, gallery=False):
    width = 21 if tree else 15
    return entity('encounter.probe', location='room', width=width, height=width,
        deployment='attacking', approach='S', geometry=geometry(width, width, gallery=gallery),
        combatants=[dict(actor='enemy', creature={'kind': 'srd', 'srd_ref': 'Awakened Tree' if tree else 'Giant Spider'},
            x=3, y=3, facing='S', recoverable_gear=[], second_language='elvish' if tree else None)],
        trigger='explicit_confirmed_action', salvage='dead_actors_declared_gear_only',
        reward_event='encounter_reward', reward_variant='won',
        recovery='explicit_precombat_campaign_and_party_checkpoint')


def raw_package(*, battle=False):
    raw = package()
    raw.update(schema_version=6, profile='authored-district-v6')
    for source in raw['item_sources']:
        source['visible_when'] = {'op': 'always'}
    if battle:
        raw['actors'].append(entity('enemy', location='room', name=None))
        raw['rewards'].append(entity('encounter_reward', variants=[{'id': 'won', 'gp': 0, 'party_xp': 200}]))
        raw['encounters'] = [encounter()]
    return raw


def validate(raw):
    ir = c.Candidate.model_validate(raw)
    validate_candidate_v6(ir, catalog())
    return ir


def operation(**operation):
    return c.HeroOperation.model_validate(dict(kind='hero_operation', operation=operation,
        success={}, failure={}))


def cabinet_package():
    raw = raw_package(battle=True)
    raw['items'].append(entity('cabinet.key', name=text(), weight_lb=0.1, kind='quest_bundle'))
    raw['item_sources'].append(entity('cabinet.key_source', location='room', item='cabinet.key',
        initially_revealed=True, visible_when={'op': 'always'}))
    raw['containers'] = [entity('cabinet', location='room', name=text(),
        lock=dict(tool='thieves_tools', ability='dexterity', skill='sleight_of_hand', dc=15),
        requires_light=True, force=dict(method='no_roll',
            noise=dict(encounter='encounter.probe', warning=text('message')),
            adaptation='Legacy metadata; v6 HP-owned object uses actual held melee attacks.'),
        contents=dict(gp=0, items=['potion_of_healing', 'potion_of_healing']),
        contents_policy='take_action')]
    raw['authored_objects'] = [entity('object.cabinet', location='room', container='cabinet',
        key_item='cabinet.key', key_source='cabinet.key_source', noise_encounter='encounter.probe',
        material='wood', armor_class=15, hp_max=10, immunities=['poison', 'psychic'], unlock_rounds=10)]
    raw['actions'].append(action('take.key', [{'op': 'take_source', 'source': 'cabinet.key_source'}], where='room'))
    unlock = action('unlock.cabinet', [], where='room', once=True)
    unlock['resolution'] = dict(kind='hero_operation', operation=dict(op='unlock_container',
        container='cabinet', key_source='cabinet.key_source', hero='selected_living_hero'),
        success={}, failure={})
    raw['actions'].append(unlock)
    return raw


def own_state_package(context, condition):
    raw = raw_package()
    raw['authored_spans'] = [entity('span.probe', endpoints=['hub', 'room'],
        detour_locations=['hub', 'room'], gap_feet=5, runup_feet=10, drop_feet=2,
        scout_rounds=20, repair_rounds=100, preparation_rounds=100, detour_rounds=100,
        repair_dc=10, repair_ability='dexterity', repair_skill='sleight_of_hand',
        rope_item='rope', spikes_item='iron_spikes', spikes_consumed=2, initial_phase='prepared')]
    if context == 'rest':
        raw['locations'][0]['rest'] = dict(profile='existing_srd52_hub_rest', short_rest=True,
            long_rest_gp=None, requires=condition)
    else:
        raw['extends'] = [dict(package='prior', package_version=1, sites=['prior_site'],
            locations=[dict(id='prior_gate', site='prior_site', name=text())])]
        raw['imported_descriptions'] = [entity('gate.variant', location='prior_gate',
            variants=[dict(when=condition, text=text('description'))])]
    return raw


def test_static_validation_keeps_legacy_contract_checks_and_requires_real_admission():
    ir = validate(raw_package(battle=True))
    projection = v5_projection(ir)
    assert projection.schema_version == 5
    assert projection.encounters[0].combatants[0].creature.srd_ref == 'Zombie'
    assert ir.encounters[0].combatants[0].creature.srd_ref == 'Giant Spider'
    with pytest.raises(CandidateError, match='concrete v6 runtime admission'):
        admit_candidate_v6(ir)


def test_actual_source_blocks_resolve_without_similar_name_fallback():
    spider = resolve_creature_v6(c.v1.ExactCreature(kind='srd', srd_ref='Giant Spider'))
    tree = resolve_creature_v6(c.v1.ExactCreature(kind='srd', srd_ref='Awakened Tree'))
    assert spider.footprint_squares == 2 and spider.web.hit_points == 5
    assert tree.footprint_squares == 3 and tree.attacks[0].reach_feet == 10
    with pytest.raises(ValueError, match='Unresolved exact'):
        resolve_creature_v6(c.v1.ExactCreature(kind='srd', srd_ref='Giant spider'))


def test_cabinet_proves_actual_key_and_same_location_noise_before_legacy_projection():
    ir = validate(cabinet_package())
    assert ir.authored_objects[0].key_item == ir.item_sources[1].item
    assert ir.containers[0].force.noise.encounter == ir.encounters[0].id
    assert ir.containers[0].location == ir.encounters[0].location
    assert v5_projection(ir).containers[0].force.noise is None
    assert ir.containers[0].force.noise is not None


def test_existing_wrong_item_source_cannot_unlock_an_authored_object():
    raw = cabinet_package()
    raw['authored_objects'][0]['key_source'] = 'bundle_source'
    raw['actions'][-1]['resolution']['operation']['key_source'] = 'bundle_source'
    with pytest.raises(CandidateError, match='actual required declared key item'):
        validate(raw)


def test_authored_object_noise_must_match_actual_preview_and_force_cannot_bypass_hp():
    raw = cabinet_package()
    raw['containers'][0]['force']['noise']['encounter'] = 'encounter.absent'
    with pytest.raises(CandidateError, match='previewed container noise'):
        validate(raw)
    raw = cabinet_package()
    raw['actions'].append(action('force.cabinet', [{'op': 'force_container', 'container': 'cabinet'}], where='room'))
    with pytest.raises(CandidateError, match='legacy no-roll force'):
        validate(raw)


@pytest.mark.parametrize('tree,gallery', [(False, False), (False, True), (True, False)])
def test_real_supported_geometry_passes(tree, gallery):
    assert geometry_issues(c.Encounter.model_validate(encounter(tree=tree, gallery=gallery))) == []


@pytest.mark.parametrize('change,expected', [
    (lambda r: r['combatants'][0].update(x=14), 'full 2×2 footprint'),
    (lambda r: r['combatants'][0].update(x=5, y=11), 'reserved deployment'),
    (lambda r: r['combatants'].append(dict(r['combatants'][0], actor='enemy.other', x=4)), 'footprints overlap'),
    (lambda r: r['geometry']['surfaces'].append(dict(r['geometry']['surfaces'][0])), 'duplicate surface'),
    (lambda r: r['geometry']['blocked_cells'].append({'x': 7, 'y': 12}), 'partition'),
    (lambda r: r['combatants'][0].update(recoverable_gear=['longsword']), 'gear absent'),
    (lambda r: r['combatants'][0].update(second_language='elvish'), 'no authored extra language'),
])
def test_full_footprint_and_source_failures_are_not_hidden_by_zombie_projection(change, expected):
    raw = encounter()
    change(raw)
    assert any(expected in issue for issue in geometry_issues(c.Encounter.model_validate(raw)))


def test_huge_deployment_exclusion_checks_the_far_corner_and_tree_language():
    raw = encounter(tree=True)
    raw['combatants'][0].update(x=7, y=16)
    assert any('reserved deployment' in issue for issue in geometry_issues(c.Encounter.model_validate(raw)))
    raw['combatants'][0].update(x=3, y=3, second_language='common')
    assert any('distinct language' in issue for issue in geometry_issues(c.Encounter.model_validate(raw)))


@pytest.mark.parametrize('change,expected', [
    (lambda r: r['combatants'][0].update(y=2), 'straddle support heights'),
    (lambda r: r['geometry']['climb_links'][0].update(normal_cost_feet=30), 'costs disagree'),
    (lambda r: r['geometry']['climb_links'][4].update(swept_columns=[3]), 'handhold columns'),
    (lambda r: r['geometry']['climb_links'][4]['end'].update(y=2), 'straddles heights'),
    (lambda r: r['geometry']['climb_links'].append(deepcopy(r['geometry']['climb_links'][0])), 'duplicate link'),
])
def test_gallery_layer_and_size_specific_links_reject_unsupported_routes(change, expected):
    raw = encounter(gallery=True)
    change(raw)
    assert any(expected in issue for issue in geometry_issues(c.Encounter.model_validate(raw)))


@pytest.mark.parametrize('field,value', [('footprint', 3), ('vertical_feet', True), ('horizontal_feet', 15)])
def test_no_huge_climb_link_or_literal_bool_coercion(field, value):
    raw = encounter(gallery=True)
    raw['geometry']['climb_links'][0][field] = value
    with pytest.raises(ValidationError):
        c.Encounter.model_validate(raw)


def test_unknown_operation_or_arbitrary_parameter_bag_refuses_structurally():
    with pytest.raises(ValidationError):
        operation(op='repair_anything', hero='selected_living_hero', data={'success': True})
    with pytest.raises(ValidationError):
        operation(op='scout_span', span='span.probe', hero='selected_living_hero')
    with pytest.raises(ValidationError):
        operation(op='scout_span', span='span.probe', hero='selected_living_hero', jump_mode='flying')


def test_malformed_transport_refuses_before_any_runtime_handler():
    repair = operation(op='attempt_repair', span='span.probe', hero='selected_living_hero')
    with pytest.raises(ValueError, match='actual party hero'):
        validate_operation_intent(repair, c.HeroOperationIntent())
    validate_operation_intent(repair, c.HeroOperationIntent(hero_id='4a678933-12d7-4c1b-a1bc-821022254fe5'))
    with pytest.raises(ValueError, match='attack is not an argument'):
        validate_operation_intent(repair, c.HeroOperationIntent(hero_id='hero', attack=c.UnarmedStrike(kind='unarmed')))
    cabinet = operation(op='damage_authored_object', object='object.probe', hero='selected_living_hero')
    with pytest.raises(ValueError, match='held melee'):
        validate_operation_intent(cabinet, c.HeroOperationIntent(hero_id='hero', attack=c.UnarmedStrike(kind='unarmed')))


def test_retained_web_requires_actual_object_source_attack_and_exact_approach():
    free = operation(op='free_retained_web', encounter='encounter.probe', hero='selected_living_hero')
    intent = c.HeroOperationIntent(hero_id='hero', attack=c.UnarmedStrike(kind='unarmed'))
    with pytest.raises(ValueError, match='actual retained'):
        validate_operation_intent(free, intent)
    intent.object_id = 'web.bmb.herbarium.1'
    validate_operation_intent(free, intent)
    approach = operation(op='approach_retained_web', encounter='encounter.probe', hero='selected_living_hero')
    intent.attack = None
    with pytest.raises(ValueError, match='exact offered'):
        validate_operation_intent(approach, intent)
    intent.path = [c.Cell(x=1, y=1), c.Cell(x=2, y=1)]
    validate_operation_intent(approach, intent)
    with pytest.raises(ValidationError):
        c.ObjectSpell(kind='spell', ability_id='fire_bolt', slot_level=True)


def test_pending_settlement_cannot_publish_an_outcome_and_binds_actual_transaction():
    pending = c.OperationSettlement(transaction_id='actual-runtime-transaction', completed=False, succeeded=None)
    assert pending.succeeded is None
    with pytest.raises(ValidationError):
        c.OperationSettlement(transaction_id='actual-runtime-transaction', completed=False, succeeded=True)
    with pytest.raises(ValidationError):
        c.OperationSettlement(completed=True, succeeded=True)


def test_operations_require_real_callable_consumer_binding_and_zero_outer_time():
    raw = raw_package()
    raw['personal_supplies'] = [entity('supply.rope', location='hub', item='rope', price_gp=1, quantity=1, weight_lb=5)]
    action = raw['actions'][0]
    action['once'] = False
    action['resolution'] = dict(kind='hero_operation', operation=dict(op='purchase_personal_supply',
        supply='supply.rope', hero='selected_living_hero'),
        success=action['resolution']['result'], failure={})
    ir = validate(raw)
    with pytest.raises(CandidateError, match='no actual callable'):
        validate_operation_bindings(ir, {'purchase_personal_supply': True})
    with pytest.raises(CandidateError, match='incompatible consumer'):
        validate_operation_bindings(ir, {'purchase_personal_supply': lambda: None})
    # No dummy successful runtime binding is claimed by these static tests.
    action['duration_rounds'] = 1
    with pytest.raises(CandidateError, match='owns settlement/time'):
        validate(raw)


def test_new_predicates_resolve_declared_span_and_do_not_bypass_strict_literals():
    with pytest.raises(ValidationError):
        c.ConfirmedPartyLevel(op='confirmed_party_level', level=True)
    raw = raw_package()
    raw['actions'][0]['requires'] = {'op': 'span_phase', 'span': 'span.missing', 'phase': 'repaired'}
    with pytest.raises(CandidateError, match='unknown declared span'):
        validate(raw)


@pytest.mark.parametrize('context', ['rest', 'imported_description'])
def test_confirmed_party_level_cannot_bypass_original_own_state_contexts(context):
    condition = dict(op='all', conditions=[dict(op='flag', flag='open', value=True),
        dict(op='any', conditions=[dict(op='confirmed_party_level', level=5)])])
    with pytest.raises(CandidateError, match='party level is not owned state'):
        validate(own_state_package(context, condition))


@pytest.mark.parametrize('context', ['rest', 'imported_description'])
def test_declared_own_span_can_drive_original_own_state_contexts(context):
    assert validate(own_state_package(context, dict(op='span_phase', span='span.probe', phase='repaired')))
    with pytest.raises(CandidateError, match='declared own span'):
        validate(own_state_package(context, dict(op='span_phase', span='span.absent', phase='repaired')))


@pytest.mark.parametrize('context', ['rest', 'imported_description'])
def test_legacy_party_level_and_light_restrictions_still_apply(context):
    for condition in [dict(op='party_level_below', level=5), dict(op='carried_light', minimum_rounds=10)]:
        with pytest.raises(CandidateError, match='only this package'):
            validate(own_state_package(context, condition))
