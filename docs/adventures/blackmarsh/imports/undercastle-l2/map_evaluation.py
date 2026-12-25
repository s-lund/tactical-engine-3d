"""Map the withheld oracle to one raw candidate's indexed paths (evaluator only).

Writes run-NN/mapping.json once: every inventory ID, the seven edges, the
machine-comparable fixed values and the 33 cases with their linked check
results. `match` compares raw declared values only; it is not runtime proof.
Every case keeps `runtime_proven: false`; linked passing checks certify only
their own assertions. Manual review notes go into evaluation.json.
"""
import re
import sys

from evaluate_raw import BASE, ROOT, read, read_yaml, sha, walk, write

ORACLE = ROOT / 'docs/adventures/blackmarsh/undercastle-l2-expectations.json'


def paths_of(data, key):
    return [path for path, value in walk(data) if isinstance(value, dict) and value.get('id') == key]


def mentions(data, key):
    return sorted({path for path, value in walk(data) if value == key})


def rows(data, table):
    return [(f'$.{table}[{i}]', row) for i, row in enumerate(data.get(table) or []) if isinstance(row, dict)]


def find(data, table, key):
    return next(((p, r) for p, r in rows(data, table) if r.get('id') == key), (None, None))


def entry(expected, actual, path):
    return {'expected': expected, 'actual': actual, 'path': path, 'match': expected == actual}


def variants(data, event):
    path, row = find(data, 'rewards', event)
    if row is None:
        return path, {}
    return path, {v.get('id'): {'gp': v.get('gp'), 'party_xp': v.get('party_xp')} for v in row.get('variants') or []}


def inventory(data, oracle):
    result = {}
    ext = next((e for e in data.get('extends') or [] if e.get('package') == 'blackmarsh_undercastle'), {})
    for group, ids in oracle['inventory'].items():
        if isinstance(ids, str):
            continue
        result[group] = {}
        for key in ids:
            declared = paths_of(data, key)
            if not declared:
                declared = mentions(data, key)[:6]
            result[group][key] = {'paths': declared, 'present': bool(declared)}
    result['extends'] = {'expected': oracle['inventory']['extends'],
                         'actual': f"{ext.get('package')}@{ext.get('package_version')}" if ext else None}
    result['campaign'] = {'expected': oracle['inventory']['campaign'], 'actual': data.get('campaign')}
    result['package'] = {'expected': oracle['inventory']['package'], 'actual': data.get('id')}
    return result


def edges(data, oracle):
    result = []
    for edge in oracle['edges']:
        found = [(p, r) for p, r in rows(data, 'routes') if {r.get('start'), r.get('end')} == set(edge['pair'])]
        traps = [p for p, t in rows(data, 'traps') if (t.get('trigger') or {}).get('route') in {r.get('id') for _, r in found}]
        result.append({'pair': edge['pair'], 'oracle_gate': edge['gate'], 'routes': [
            {'path': p, 'id': r.get('id'), 'duration_rounds': r.get('duration_rounds'), 'requires': r.get('requires'),
             'match_minutes': r.get('duration_rounds') == 10 * edge['minutes']} for p, r in found],
            'route_traps': traps, 'single_route': len(found) == 1})
    return result


def fixed(data, oracle):
    values = oracle['fixed_values']
    out = {}
    path, chart = variants(data, 'reward.bmu2.chart')
    out['chart_rewards'] = entry(
        sorted([(values['chart_full']['gp'], values['chart_full']['party_xp']),
                (values['chart_partial']['gp'], values['chart_partial']['party_xp'])]),
        sorted((v['gp'], v['party_xp']) for v in chart.values() if v['party_xp']), path)
    out['chart_abandoned_pays_nothing'] = {'variants': chart, 'path': path,
                                           'note': 'No event or a zero-valued terminal event both satisfy "nothing paid".'}
    for event, key in (('reward.bmu2.ledger', 'ledger_delivered'), ('reward.bmu2.notes', 'notes_delivered')):
        path, found = variants(data, event)
        out[key] = entry([(values[key]['gp'], values[key]['party_xp'])],
                         [(v['gp'], v['party_xp']) for v in found.values()], path)
    for encounter, xp in values['encounter_xp'].items():
        path, row = find(data, 'encounters', encounter)
        event = (row or {}).get('reward_event')
        _, found = variants(data, event) if event else (None, {})
        out[f'xp:{encounter}'] = entry([xp], [v['party_xp'] for v in found.values()], path) | {'reward_event': event}
    for encounter in values['encounter_xp']:
        path, row = find(data, 'encounters', encounter)
        expected = {ref: sorted(map(tuple, spots)) for ref, spots in values['encounters'][encounter].items()}
        actual = {}
        for unit in (row or {}).get('combatants') or []:
            actual.setdefault((unit.get('creature') or {}).get('srd_ref'), []).append((unit.get('x'), unit.get('y')))
        actual = {k: sorted(v) for k, v in actual.items()}
        grid = {k: (row or {}).get(k) for k in ('width', 'height', 'deployment', 'approach')}
        facing = sorted({u.get('facing') for u in (row or {}).get('combatants') or []})
        gear = {(u.get('creature') or {}).get('srd_ref'): sorted(u.get('recoverable_gear') or [])
                for u in (row or {}).get('combatants') or []}
        out[f'positions:{encounter}'] = entry(expected, actual, path) | {
            'grid': grid, 'grid_match': grid == {'width': 15, 'height': 15, 'deployment': 'attacking', 'approach': 'S'},
            'facing': facing, 'gear': gear,
            'gear_match': all(gear.get(ref) == sorted(values['recoverable_gear'][ref]) for ref in gear)}
    path, darts = find(data, 'traps', 'trap.bmu2.darts')
    darts = darts or {}
    out['darts'] = {'path': path, 'srd_trap': darts.get('srd_trap'), 'save': darts.get('save'),
                    'damage': darts.get('damage'), 'on_success': darts.get('on_success'), 'reset': darts.get('reset'),
                    'max_triggers': darts.get('max_triggers'), 'access': darts.get('access'),
                    'trigger': darts.get('trigger'), 'discovery': darts.get('discovery'), 'disarm': darts.get('disarm'),
                    'adaptation': darts.get('adaptation'),
                    'match': (darts.get('srd_trap') == 'Poisoned Darts' and darts.get('max_triggers') == 3
                              and darts.get('access') == 'route_ends' and darts.get('on_success') == 'no_damage')}
    for key in ('coffer', 'chest'):
        path, box = find(data, 'containers', f'container.bmu2.{key}')
        box = box or {}
        contents = box.get('contents') or {}
        expected = values[key]
        out[key] = {'path': path, 'location': entry(expected['location'], box.get('location'), path),
                    'lock_dc': entry(expected['lock']['dc'], (box.get('lock') or {}).get('dc'), path),
                    'contents': entry({'gp': expected['contents']['gp'],
                                       'potion_of_healing': expected['contents']['potion_of_healing']},
                                      {'gp': contents.get('gp'),
                                       'potion_of_healing': (contents.get('items') or []).count('potion_of_healing')}, path),
                    'noise': ((box.get('force') or {}).get('noise') or {}).get('encounter'),
                    'noise_match': ((box.get('force') or {}).get('noise') or {}).get('encounter')
                    == ('encounter.bmu2.cistern' if key == 'coffer' else None),
                    'trap': box.get('trap'), 'requires_light': box.get('requires_light'),
                    'contents_policy': box.get('contents_policy')}
    for item, weight in (('item.bmu2.ledger', 2), ('item.bmu2.notes', 1)):
        path, row = find(data, 'items', item)
        out[f'weight:{item}'] = entry(weight, (row or {}).get('weight_lb'), path)
    lights = {r.get('id'): r.get('lighting') for _, r in rows(data, 'locations')}
    out['lighting'] = entry({k: ('dim' if k == 'loc.bmu2.descent' else 'dark') for k in oracle['inventory']['locations']},
                            {k: lights.get(k) for k in oracle['inventory']['locations']}, '$.locations')
    rests = {r.get('id'): r.get('rest') for _, r in rows(data, 'locations') if r.get('rest')}
    out['rest'] = {'actual': rests, 'match': set(rests) == {'loc.bmu2.hall'}
                   and rests['loc.bmu2.hall'].get('short_rest') is True
                   and rests['loc.bmu2.hall'].get('long_rest_gp') is None
                   and rests['loc.bmu2.hall'].get('requires') is not None}
    out['entry_level'] = {'actual': data.get('entry_level'), 'warning_below_level': values['warning_below_level']}
    out['accept_defeat'] = {'declared_here': data.get('accept_defeat'),
                            'note': 'Contract v5: the package relies on @3 campaign scope unless it declares its own.'}
    return out


def cases(oracle, number):
    results = {}
    for suite in ('routes', 'fights'):
        path = (BASE / f'run-{number:02d}/{suite}.json' if number
                else ROOT / f'tmp/bm21/preflight-{suite}.json')
        if path.exists():
            for case in read(path)['cases']:
                results[case['name']] = (suite, case['status'])
    out = []
    for case in oracle['cases']:
        tag = case['id'].replace('BM-', '').replace('-', '_')
        linked = [{'check': name, 'suite': suite, 'status': status}
                  for name, (suite, status) in sorted(results.items())
                  if re.search(rf'(^|_){tag}(_|$)', name.replace('test_', ''))]
        out.append({'id': case['id'], 'given': case['given'], 'when': case['when'], 'then': case['then'],
                    'checks': linked, 'all_linked_pass': bool(linked) and all(c['status'] == 'pass' for c in linked),
                    'runtime_proven': False})
    return out


def run(number):
    folder = BASE / f'run-{number:02d}'
    source = folder / 'candidate.yaml' if number else ROOT / 'engine-backend/adventure/fixtures/development/blackmarsh_undercastle_l2.yaml'
    data = read_yaml(source)
    oracle = read(ORACLE)
    mapping = {'candidate_sha256_lf': sha(source), 'oracle_sha256_lf': sha(ORACLE),
               'scope': 'Raw declared values mapped to oracle facts; linked checks certify only their assertions.',
               'inventory': inventory(data, oracle), 'edges': edges(data, oracle), 'fixed_values': fixed(data, oracle),
               'cases': cases(oracle, number)}
    target = folder / 'mapping.json' if number else ROOT / 'tmp/bm21/preflight-mapping.json'
    assert number == 0 or not target.exists(), 'Retain previous evidence instead of overwriting'
    write(target, mapping)
    missing = [k for group in mapping['inventory'].values() if isinstance(group, dict)
               for k, v in group.items() if isinstance(v, dict) and v.get('present') is False]
    mismatched = [k for k, v in mapping['fixed_values'].items() if isinstance(v, dict) and v.get('match') is False]
    unlinked = [c['id'] for c in mapping['cases'] if not c['checks']]
    print(f'Run {number:02d}: missing inventory {missing}; fixed-value mismatches {mismatched}; unlinked cases {unlinked}')


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        run(int(arg))
