"""Retain native action/route mappings and actual agent provenance, never raw edits."""
import sys
from evaluate_raw import BASE, ROOT, read, read_yaml, sha, write

old = read_yaml(ROOT / 'engine-backend/adventure/fixtures/development/blackmarsh_undercastle.yaml')
for arg in sys.argv[1:]:
    n = int(arg)
    folder = BASE / f'run-{n:02d}'
    data = read_yaml(folder / 'candidate.yaml')
    mappings = []
    for row in old['actions']:
        if row.get('trigger', 'player') != 'player':
            continue
        found = [(i, a) for i, a in enumerate(data['actions']) if a.get('trigger', 'player') == 'player'
                 and a['location'] == row['location'] and a['label'] == row['label']]
        if len(found) == 1:
            i, a = found[0]
            mappings.append(dict(driver_id=row['id'], candidate_id=a['id'], candidate_path=f'$.actions[{i}]',
                                 location=a['location'], reviewed_label=a['label']['text_id']))
    target = folder / 'action-map.json'
    assert not target.exists()
    write(target, dict(candidate_sha256_lf=sha(folder / 'candidate.yaml'),
          scope='Driver IDs only; untouched raw IR executes. No navigation or missing behavior injected.',
          actions=mappings,
          routes=[dict(candidate_path=f'$.routes[{i}]', id=r['id'], start=r['start'], end=r['end']) for i,r in enumerate(data['routes'])],
          encounter_variants=[dict(candidate_path=f'$.encounters[{i}]', id=e['id'], reward_event=e['reward_event'], reward_variant=e['reward_variant']) for i,e in enumerate(data['encounters'])]))
    record = read(folder / 'record.json')
    record['agent_task'] = f'/root/bm13_v3_run{n:02d}'
    record['isolation'] = 'Fresh context, ten-file scope, shared filesystem; not OS isolation.'
    write(folder / 'record.json', record)
