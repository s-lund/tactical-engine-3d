"""Compact read-only review aid; equality/difference is not a correctness verdict."""
import json
import sys
from evaluate_raw import BASE, read_yaml
from adventure.candidate_v3 import Candidate


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if k not in {'evidence', 'reward_note', 'adaptation'}}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def key(field, row):
    if field == 'actions':
        return row['location'], row['label']['text_id'], row.get('trigger'), row.get('encounter')
    return row.get('id')


number, mode = int(sys.argv[1]), sys.argv[2]
raw = read_yaml(BASE / f'run-{number:02d}/candidate.yaml')
data = clean(Candidate.model_validate(raw).model_dump(mode='json'))
if mode == 'diff':
    baseline = clean(Candidate.model_validate(read_yaml(BASE / 'run-03/candidate.yaml')).model_dump(mode='json'))
    for field, value in data.items():
        before = baseline[field]
        if isinstance(value, list) and value and isinstance(value[0], dict) and 'id' in value[0]:
            reference = {key(field, r): r for r in before}
            for i, row in enumerate(value):
                prior = reference.get(key(field, row), {})
                changes = {k: v for k, v in row.items() if v != prior.get(k)}
                if changes:
                    print(f'$.{field}[{i}]', json.dumps(changes, ensure_ascii=False))
            for missing in reference.keys() - {key(field, r) for r in value}:
                print('ABSENT relative to run03', field, missing)
        elif value != before:
            print(field, json.dumps(value, ensure_ascii=False))
else:
    fields = mode.split(',')
    for field in fields:
        value = data[field]
        if isinstance(value, list):
            for i, row in enumerate(value):
                print(f'$.{field}[{i}]', json.dumps(row, ensure_ascii=False))
        else:
            print(f'$.{field}', json.dumps(value, ensure_ascii=False))
