"""BM21 raw retention, unchanged v5 CLI validation and indexing. No candidate writes or model calls.

Hashes are persisted before the validator runs. The CLI composes the candidate
after the pinned opening and the registered blackmarsh_undercastle@3.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'engine-backend'))
from adventure.text_assets import read_yaml  # noqa: E402

CONTENT_FREEZE = ROOT / 'docs/adventures/blackmarsh/undercastle-l2-freeze.json'
CONTRACT_FREEZE = ROOT / 'docs/adventures/blackmarsh/candidate-contract-v5-freeze.json'
CATALOG = ROOT / 'content/text/blackmarsh_undercastle_l2.yaml'


def sha(path):
    return hashlib.sha256(path.read_text(encoding='utf-8').encode('utf-8')).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')


def walk(value, path='$'):
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, f'{path}.{key}')
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk(child, f'{path}[{i}]')


def retain(number):
    folder = BASE / f'run-{number:02d}'
    candidate = folder / 'candidate.yaml'
    report = folder / 'generation-report.md'
    record = read(folder / 'record.json')
    assert candidate.is_file() and report.is_file()
    assert record['candidate_sha256_lf'] is None, 'Raw output already retained'
    record.update(candidate_sha256_lf=sha(candidate),
                  candidate_sha256_bytes=hashlib.sha256(candidate.read_bytes()).hexdigest(),
                  generation_report_sha256_lf=sha(report),
                  output_retained_at=datetime.now(timezone.utc).isoformat(),
                  status='raw_output_hashed_before_evaluation')
    write(folder / 'record.json', record)  # persist hashes BEFORE invoking the validator
    command = [sys.executable, str(ROOT / 'scripts/adventure_candidates_v5.py'), 'validate', str(candidate),
               '--input-freeze', str(CONTENT_FREEZE), '--contract-freeze', str(CONTRACT_FREEZE)]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=300)
    write(folder / 'validation.json', {'command': [str(c) for c in command], 'exit_code': result.returncode,
                                       'stdout': result.stdout, 'stderr': result.stderr})
    record.update(validator_exit_code=result.returncode, status='retained_pending_semantic_review')
    write(folder / 'record.json', record)
    try:
        data = read_yaml(candidate)
        index = {'declared_ids': {}, 'text_references': {}, 'tables': {}}
        for path, value in walk(data):
            if isinstance(value, dict) and 'id' in value and isinstance(value['id'], str):
                index['declared_ids'].setdefault(value['id'], []).append(path)
            if isinstance(value, dict) and 'text_id' in value:
                index['text_references'].setdefault(value['text_id'], []).append(path)
        for field, values in data.items():
            if isinstance(values, list):
                index['tables'][field] = [{'path': f'$.{field}[{i}]', 'id': row.get('id') if isinstance(row, dict) else None}
                                          for i, row in enumerate(values)]
        catalog = read_yaml(CATALOG)
        index['unused_reviewed_text'] = sorted({a['id'] for a in catalog['assets']} - set(index['text_references']))
        write(folder / 'inspection.json', index)
        print(f"Run {number:02d}: CLI {result.returncode}; {len(data.get('actions', []))} actions / "
              f"{len(data.get('scenes', []))} scenes")
    except (ValueError, TypeError, AttributeError) as exc:
        write(folder / 'inspection.json', {'error': str(exc)})
    assert hashlib.sha256(candidate.read_bytes()).hexdigest() == record['candidate_sha256_bytes']


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        retain(int(arg))
