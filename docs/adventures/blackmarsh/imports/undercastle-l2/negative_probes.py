"""BM21 frozen evaluator mutations of one raw level-two import; never repair the baseline.

Each probe changes one thing that candidate v5 validation or composition (after
the pinned opening and blackmarsh_undercastle@3) must refuse. Anchors are
contract-fixed IDs or shapes. A probe whose anchor the raw candidate does not
contain is retained as `not_applicable` with its reason; the missing anchor is
then a mapping/review finding, never a silent pass. A rejection counts as
isolated only when the unmutated baseline is valid.
Rules: Gameplay Toolbox → Traps → Poisoned Darts; Monsters → Specter, Wight;
rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from copy import deepcopy
import hashlib
import json
import sys

import harness  # noqa: F401  (backend import path)
from harness import BASE
from adventure import candidate_v5 as c5
from adventure.candidate_v5_validation import validate_candidate_v5
from adventure.composition_current import Package, compose
from adventure.text_assets import read_yaml
from adventure.text_supplements import load_supplemented
from campaign_packages import primary_package, undercastle_package


class NotApplicable(Exception):
    pass


def check(payload):
    model = c5.Candidate.model_validate(payload)
    validate_candidate_v5(model, load_supplemented(model.text_catalog, model.text_supplements))
    compose([primary_package(), undercastle_package(), Package.of(model)])


def row(data, table, key):
    found = [r for r in data.get(table) or [] if r.get('id') == key]
    if len(found) != 1:
        raise NotApplicable(f'{table} has no single {key}')
    return found[0]


def fixed_action(data):
    for action in data.get('actions') or []:
        if action.get('resolution', {}).get('kind') == 'fixed' and action.get('trigger', 'player') == 'player':
            return action
    raise NotApplicable('no fixed player action')


def combatant(data, encounter, ref):
    for unit in row(data, 'encounters', encounter).get('combatants') or []:
        if unit.get('creature', {}).get('srd_ref') == ref:
            return unit
    raise NotApplicable(f'{encounter} has no {ref}')


def effect(op, **fields):
    return lambda d: fixed_action(d)['resolution']['result'].setdefault('effects', []).append(dict(op=op, **fields))


def darts(update):
    return lambda d: update(row(d, 'traps', 'trap.bmu2.darts'))


def first_description(d):
    rows = d.get('imported_descriptions') or []
    if not rows or not rows[0].get('variants'):
        raise NotApplicable('no imported description variant')
    return rows[0]['variants'][0]


def navigation(d):
    action = next((a for a in d.get('actions') or [] if a.get('navigation')), None)
    if action is None:
        raise NotApplicable('no navigation action')
    action['duration_rounds'] = 1


def greeting(d):
    scene = next((s for s in d.get('scenes') or [] if s.get('greeting')), None)
    if scene is None:
        raise NotApplicable('no greeting scene')
    scene['greeting']['seen_flag'] = 'flag.bmu2.missing'


def hall_rest(d):
    rest = row(d, 'locations', 'loc.bmu2.hall').get('rest')
    if not rest:
        raise NotApplicable('hall has no rest')
    rest['requires'] = dict(op='carried_light', minimum_rounds=0, active=True)


def extension(d):
    rows = [e for e in d.get('extends') or [] if e.get('package') == 'blackmarsh_undercastle']
    if len(rows) != 1:
        raise NotApplicable('no single undercastle extension')
    return rows[0]


def adaptation(mode):
    def apply(trap):
        if mode == 'missing':
            trap.pop('adaptation', None)
        else:
            trap['adaptation'] = None if mode == 'null' else ''
    return apply


PROBES = [
    ('unknown_operation', effect('grant_currncy', gp=50), 'Unknown effect discriminator'),
    ('imported_quest_write', effect('transition_quest', quest='quest.bmu.chart', from_states=['full'],
                                    to_state='partial'), 'Level one\'s quest is read-only'),
    ('imported_fact_write', effect('learn', fact='observation.bmu.chapel'), 'Level one\'s observation is read-only'),
    ('unknown_extension_site', lambda d: extension(d).setdefault('sites', []).append('site.bmu.nowhere'),
     'Composition proves every imported site'),
    ('unknown_imported_fact', lambda d: extension(d).setdefault('facts', []).append('observation.bmu.nowhere'),
     'Composition proves every imported fact'),
    ('darts_save_dc', darts(lambda t: t['save'].update(dc=12)), 'Poisoned Darts: DC 13 Dexterity'),
    ('darts_half_damage', darts(lambda t: t.update(on_success='half_damage')), 'No damage on a success'),
    ('darts_four_firings', darts(lambda t: t.update(max_triggers=4)), 'Fires at most three times'),
    ('darts_search_threshold', darts(lambda t: t['discovery']['tiers'][0].update(minimum_total=10)),
     'Both searches are DC 15'),
    ('darts_adaptation_missing', darts(adaptation('missing')), 'A nonempty adaptation is required'),
    ('darts_adaptation_null', darts(adaptation('null')), 'A nonempty adaptation is required'),
    ('darts_adaptation_empty', darts(adaptation('empty')), 'A nonempty adaptation is required'),
    ('unknown_creature', lambda d: combatant(d, 'encounter.bmu2.ring', 'Specter')['creature'].update(
        srd_ref='Wraith'), 'Only implemented exact stat blocks'),
    ('specter_gear', lambda d: combatant(d, 'encounter.bmu2.ring', 'Specter').update(
        recoverable_gear=['shortsword']), 'The Specter carries nothing'),
    ('wight_extra_gear', lambda d: combatant(d, 'encounter.bmu2.castellan', 'Wight').update(
        recoverable_gear=['studded_leather', 'longbow']), 'Wight gear is studded leather only'),
    ('description_reads_owner_state', lambda d: first_description(d).update(
        when=dict(op='quest_status', quest='quest.bmu.chart', states=['full'])),
     'Imported descriptions read only own state'),
    ('rest_reads_light', hall_rest, 'Rest conditions read only own state'),
    ('nonfree_navigation', navigation, 'Navigation takes no time'),
    ('unknown_greeting_flag', greeting, 'A greeting owns a declared, initially false flag'),
    ('second_campaign_concession', lambda d: d.update(accept_defeat=dict(
        label={'text_id': 'bmu2.choice.withdraw'}, confirmation={'text_id': 'bmu2.warning.abandon'},
        scope='campaign')), 'Only one package in a campaign has a campaign-scope concession'),
]


def run(number):
    folder = BASE / f'run-{number:02d}'
    path = harness.candidate_path(number)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    original = read_yaml(path)
    try:
        check(deepcopy(original))
    except (ValueError, TypeError) as exc:
        baseline = str(exc)
    else:
        baseline = None
    output = {'candidate_sha256_bytes': digest, 'baseline_error': baseline, 'probes': []}
    for name, mutate, expected in PROBES:
        changed = deepcopy(original)
        try:
            mutate(changed)
        except NotApplicable as exc:
            output['probes'].append({'mutation': name, 'expected': expected, 'not_applicable': str(exc)})
            continue
        try:
            check(changed)
        except (ValueError, TypeError) as exc:
            output['probes'].append({'mutation': name, 'expected': expected, 'rejected': True,
                                     'error': str(exc)[:600], 'isolated_rejection': baseline is None})
        else:
            output['probes'].append({'mutation': name, 'expected': expected, 'rejected': False,
                                     'isolated_rejection': False})
    applicable = [p for p in output['probes'] if 'not_applicable' not in p]
    output['status'] = ('baseline_invalid_not_isolated' if baseline else
                        'pass' if all(p['rejected'] for p in applicable) and len(applicable) == len(PROBES)
                        else 'fail')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    return folder, output


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        number = int(arg)
        folder, output = run(number)
        if number == 0:  # preflight: print only, never retained as import evidence
            print(json.dumps(output, indent=2, ensure_ascii=False))
        else:
            target = folder / 'negative-validation.json'
            assert not target.exists(), 'Retain previous evidence instead of overwriting'
            target.write_text(json.dumps(output, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
        print(number, output['status'],
              sum(p.get('isolated_rejection', False) for p in output['probes']), 'isolated of', len(PROBES))
