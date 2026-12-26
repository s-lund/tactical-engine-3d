"""BM20: candidate contract v5 — negative validation and chained composition.

The fixture is the hand-authored level-two development package, not a BM21
import. Rules: Gameplay Toolbox → Traps → Poisoned Darts; Monsters → Specter,
Wight; rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from copy import deepcopy
import pytest
import yaml

from adventure import candidate_v4 as c4
from adventure import candidate_v5 as c5
from adventure.candidate_validation import CandidateError
from adventure.candidate_v4_validation import validate_candidate_v4
from adventure.candidate_v5_validation import V5_TRAPS, v4_projection, validate_candidate_v5
from adventure.composition_current import CompositionError, Package, compose
from adventure.loader import load_supplemented_fast as load_supplemented, read_yaml_fast
from campaign_packages import (UNDERCASTLE_L2_DEV, primary_package, retired_undercastle_package,
                               undercastle_l2_development_package, undercastle_package)


_L2_DEV_RAW = None


def data():
    global _L2_DEV_RAW
    if _L2_DEV_RAW is None:
        _L2_DEV_RAW = read_yaml_fast(UNDERCASTLE_L2_DEV)
    return deepcopy(_L2_DEV_RAW)


def validate(raw):
    ir = c5.Candidate.model_validate(raw)
    validate_candidate_v5(ir, load_supplemented(ir.text_catalog, ir.text_supplements))
    return ir


def row(raw, table, key):
    return next(r for r in raw[table] if r['id'] == key)


def test_fixture_is_v5_and_its_projection_passes_the_frozen_v4_validator():
    ir = undercastle_l2_development_package().ir
    assert (ir.schema_version, ir.profile, ir.package_version) == (5, 'authored-district-v5', 1)
    projected = v4_projection(ir)
    assert isinstance(projected, c4.Candidate) and not any(t.id == 'trap.bmu2.darts' for t in projected.traps)
    validate_candidate_v4(projected, load_supplemented(ir.text_catalog, ir.text_supplements))
    # Specter and Wight slots become gearless Zombies only inside the projection.
    refs = {u.creature.srd_ref for e in projected.encounters for u in e.combatants}
    assert 'Specter' not in refs and 'Wight' not in refs
    assert {u.creature.srd_ref for e in ir.encounters for u in e.combatants} >= {'Specter', 'Wight'}


def test_poisoned_darts_registry_entry_matches_the_srd():
    darts = V5_TRAPS['Poisoned Darts']
    assert darts['save'] == ('dexterity', 13) and darts['damage'] == (1, 6, 'poison')
    assert darts['count'] == (1, 3) and darts['on_success'] == 'no_damage'
    assert darts['reset'] == 'rearm_until' and darts['max_triggers'] == 3 and darts['tiers'] == [15, 15]


def _darts(raw):
    return row(raw, 'traps', 'trap.bmu2.darts')


def _action(raw, key):
    return row(raw, 'actions', key)


MUTATIONS = {
    'darts save DC': (lambda r: _darts(r)['save'].update(dc=12), 'save must be'),
    'darts damage per dart': (lambda r: _darts(r)['damage'].update(die=8), 'damage per dart'),
    'darts count': (lambda r: _darts(r)['damage'].pop('count'), 'rolls'),
    'half damage on a success': (lambda r: _darts(r).update(on_success='half_damage'), 'no damage on a success'),
    'unlimited rearm': (lambda r: _darts(r).update(reset='rearm', max_triggers=None), 'fired'),
    'four firings': (lambda r: _darts(r).update(max_triggers=4), 'fired'),
    'search threshold': (lambda r: _darts(r)['discovery']['tiers'][0].update(minimum_total=10), 'thresholds'),
    'tool disarm': (lambda r: _darts(r)['disarm'].append(dict(
        id='tool', method='tool_check', requires_tier='plate', tool='thieves_tools', ability='dexterity',
        skill='sleight_of_hand', dc=15, failure='trigger_on_hero')), 'no reviewed tool_check'),
    'condition': (lambda r: _darts(r).update(condition=dict(condition='poisoned', duration_rounds=10)),
                  'imposes no condition'),
    'no adaptation': (lambda r: _darts(r).update(adaptation=None), 'adaptation'),
    'container trigger': (lambda r: _darts(r).update(trigger=dict(kind='lock', container='container.bmu2.coffer')),
                          'pressure plate on a route'),
    'v5 option on another trap': (lambda r: _darts(r).update(srd_trap='Fire-Casting Statue'),
                                  'reviewed v5 trap registry'),
    'exhausted message text': (lambda r: _darts(r).update(exhausted_message=dict(text_id='bmu2.name.darts')),
                               'exhausted_message'),
    'dart search away from the passage': (lambda r: [row(r, table, key).update(location='loc.bmu2.descent')
        for table, key in (('actions', 'action.bmu2.search_darts_archive'),
                           ('scenes', 'scene.bmu2.darts_search_archive'))], 'searched and disarmed'),
    'dart mirror': (lambda r: _action(r, 'action.bmu2.search_darts_archive').update(
        mirror_of='action.bmu2.search_darts_hall'), 'mirror|unknown actions ID'),
    'learn an imported fact': (lambda r: _action(r, 'action.bmu2.chart_descent')['resolution']['result'][
        'effects'].append(dict(op='learn', fact='observation.bmu.chapel')), 'cross-package write|unknown facts ID'),
    'unknown fact': (lambda r: _action(r, 'action.bmu2.ask_seal')['requires']['conditions'][1].update(
        facts=['observation.bmu.nowhere']), 'unknown facts'),
    'fact imported twice': (lambda r: r['extends'][0]['facts'].append('observation.bmu.chapel'), 'more than once'),
    'imported fact also own': (lambda r: r['extends'][0]['facts'].append('observation.bmu2.hall'),
                               'also declared'),
    'description on own location': (lambda r: r['imported_descriptions'][0].update(location='loc.bmu2.hall'),
                                    'imported location'),
    'description reads owner state': (lambda r: r['imported_descriptions'][0]['variants'][0].update(
        when=dict(op='quest_status', quest='quest.bmu.chart', states=['full'])), "own declared state"),
    'description reads light': (lambda r: r['imported_descriptions'][0]['variants'][0].update(
        when=dict(op='carried_light', minimum_rounds=0, active=True)), "own declared state"),
    'description text kind': (lambda r: r['imported_descriptions'][0]['variants'][0].update(
        text=dict(text_id='bmu2.name.descent')), 'narration'),
    'rest reads light': (lambda r: row(r, 'locations', 'loc.bmu2.hall')['rest'].update(
        requires=dict(op='carried_light', minimum_rounds=0, active=True)), "own declared state"),
    'unknown quest giver': (lambda r: row(r, 'quests', 'quest.bmu2.chart').update(giver='actor.bmu.mara'),
                            'unknown own or imported actor'),
    'specter with gear': (lambda r: row(r, 'encounters', 'encounter.bmu2.ring')['combatants'][0].update(
        recoverable_gear=['shortsword']), 'gear not listed'),
    'wight with a bow': (lambda r: row(r, 'encounters', 'encounter.bmu2.castellan')['combatants'][0].update(
        recoverable_gear=['studded_leather', 'longbow']), 'gear not listed'),
}


@pytest.mark.parametrize('name', list(MUTATIONS))
def test_v5_rejects(name):
    mutate, message = MUTATIONS[name]
    raw = data()
    mutate(raw)
    with pytest.raises((CandidateError, ValueError), match=message):
        validate(raw)


def test_unknown_srd_creature_is_still_refused():
    raw = data()
    row(raw, 'encounters', 'encounter.bmu2.ring')['combatants'][0]['creature']['srd_ref'] = 'Wraith'
    with pytest.raises(CandidateError, match='Wraith'):
        validate(raw)


def test_imported_quest_giver_is_accepted():
    ir = validate(data())
    assert {q.giver for q in ir.quests} == {'actor.bmu.ilvaren'}  # imported from @3


# ------------------------------------------------------------ composition

def l2(raw=None):
    return Package.of(c5.Candidate.model_validate(raw)) if raw else undercastle_l2_development_package()


def test_composes_after_the_opening_and_undercastle_at_three():
    program = compose([primary_package(), undercastle_package(), l2()])
    assert program.owner['loc.bmu2.hall'] == 'blackmarsh_undercastle_l2'
    assert program.owner['loc.bmu.chapel'] == 'blackmarsh_undercastle'


@pytest.mark.parametrize('order,message', [
    ('without_level_one', 'not an earlier pinned package'),
    ('before_level_one', 'not an earlier pinned package'),
    ('on_retired_two', 'expects version 3, pinned 2'),
])
def test_chained_composition_order_and_version_are_proved(order, message):
    packages = {'without_level_one': [primary_package(), l2()],
                'before_level_one': [primary_package(), l2(), undercastle_package()],
                'on_retired_two': [primary_package(), retired_undercastle_package(), l2()]}[order]
    with pytest.raises(CompositionError, match=message):
        compose(packages)


def test_composition_rejects_an_unknown_imported_fact():
    raw = data()
    raw['extends'][0]['facts'] = ['observation.bmu.nowhere']
    for action in raw['actions']:
        if action['id'] == 'action.bmu2.ask_seal':
            action['requires']['conditions'][1]['facts'] = ['observation.bmu.nowhere']
    with pytest.raises(CompositionError, match='observation.bmu.nowhere'):
        compose([primary_package(), undercastle_package(), l2(raw)])


def test_composition_proves_a_transitively_imported_site():
    raw = data()
    raw['extends'][0]['locations'][0]['site'] = 'site.bm.nowhere'
    with pytest.raises((CompositionError, CandidateError)):
        compose([primary_package(), undercastle_package(), l2(raw)])


def test_only_one_campaign_scope_concession():
    raw = data()
    raw['accept_defeat'] = dict(label=dict(text_id='bmu2.choice.withdraw'),
                                confirmation=dict(text_id='bmu2.warning.abandon'), scope='campaign')
    with pytest.raises(CompositionError, match='only one package'):
        compose([primary_package(), undercastle_package(), l2(raw)])


def test_imported_description_identity_must_be_unique():
    raw = data()
    raw['imported_descriptions'][0]['id'] = 'loc.bmu.gate'
    with pytest.raises(CompositionError, match='not a unique identity'):
        compose([primary_package(), undercastle_package(), l2(raw)])


def test_level_one_texts_and_packages_stay_unchanged():
    level_one = undercastle_package()
    assert level_one.ir.package_version == 3 and level_one.ir.schema_version == 4
    chapel = next(loc for loc in level_one.ir.locations if loc.id == 'loc.bmu.chapel')
    assert {v.text.text_id for v in chapel.description.variants} == {'bmu.chapel.after_departed',
                                                                      'bmu.chapel.after_combat'}
