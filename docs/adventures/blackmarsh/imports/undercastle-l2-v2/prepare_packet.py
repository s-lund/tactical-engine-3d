"""One-time BM21 revision-2 freeze and packet/launch preparation. Never refresh a freeze.

`freeze` writes procedure-freeze.json (packet, both freezes, the surface,
every evaluator driver and the BM20 support it reuses). `packet` checks every
hash, copies the sixteen packet files, writes the manifest and the single
generator launch. Both refuse to overwrite.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
PROCEDURE = 'docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_L2_V2.md'
PACKET = [
    'docs/adventures/blackmarsh/UNDERCASTLE_L2.md',
    'docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md',
    'content/text/blackmarsh_undercastle_l2.yaml',
    'docs/adventure-candidates/v5.schema.json',
    'docs/adventure-candidates-v2.md',
    'docs/adventure-candidates-v3.md',
    'docs/adventure-candidates-v4.md',
    'docs/adventure-candidates-v5.md',
    'docs/adventure-candidates/authoring-guide-v2.md',
    'docs/adventure-candidates/authoring-guide-v3.md',
    'docs/adventure-candidates/authoring-guide-v4.md',
    'docs/adventure-candidates/authoring-guide-v5.md',
    'docs/adventure-candidates/authoring-guide-v6.md',
    'docs/adventures/blackmarsh/opening-extension-surface.json',
    'docs/adventures/blackmarsh/undercastle-extension-surface.json',
    PROCEDURE,
]
DRIVERS = ['harness.py', 'routes.py', 'fights.py', 'negative_probes.py', 'evaluate_raw.py', 'run_checks.py',
           'map_evaluation.py', 'prepare_packet.py', 'seal_review.py']
REUSED = ['engine-backend/tests/undercastle_l2_support.py', 'engine-backend/tests/test_district_combat_session.py',
          'scripts/undercastle_extension_surface.py']
CONTENT_FREEZE = 'docs/adventures/blackmarsh/undercastle-l2-freeze.json'
CONTRACT_FREEZE = 'docs/adventures/blackmarsh/candidate-contract-v5-freeze.json'
MODEL = 'Claude Opus 5.5 (claude-opus-5-5), inherited from the primary session; no model override'


def sha(path):
    return hashlib.sha256(path.read_text(encoding='utf-8').encode('utf-8')).hexdigest()


def write(path, data):
    assert not path.exists(), f'Already retained: {path}'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')


def freeze():
    rel = BASE.relative_to(ROOT).as_posix()
    files = PACKET + [CONTENT_FREEZE, CONTRACT_FREEZE] + [f'{rel}/{name}' for name in DRIVERS] + REUSED
    write(BASE / 'procedure-freeze.json', {
        'schema_version': 1, 'id': 'blackmarsh-undercastle-l2-procedure-v2',
        'frozen_at': datetime.now(timezone.utc).isoformat(),
        'generation_packet': PACKET, 'content_freeze': CONTENT_FREEZE, 'contract_freeze': CONTRACT_FREEZE,
        'files': [{'path': path, 'sha256_lf': sha(ROOT / path)} for path in files],
        'change_policy': 'Retain every output. A failure stops for the user; a revision needs a separately '
                         'versioned procedure.'})
    print('PASS: procedure frozen with', len(files), 'files')


def packet():
    procedure = json.loads((BASE / 'procedure-freeze.json').read_text(encoding='utf-8'))
    content = json.loads((ROOT / procedure['content_freeze']).read_text(encoding='utf-8'))
    contract = json.loads((ROOT / procedure['contract_freeze']).read_text(encoding='utf-8'))
    for row in content['generation_inputs'] + [content['withheld_oracle']] + contract['files'] + procedure['files']:
        assert sha(ROOT / row['path']) == row['sha256_lf'], row['path']
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    files = []
    for name in procedure['generation_packet']:
        dest = BASE / 'packet' / name
        assert not dest.exists()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / name).read_bytes())
        files.append({'path': name, 'sha256_lf': sha(ROOT / name)})
    write(BASE / 'packet/manifest.json', {
        'id': 'blackmarsh-bm21-revision2-generator-packet', 'base_commit': commit,
        'frozen_at': procedure['frozen_at'], 'content_inputs': content['generation_inputs'], 'files': files,
        'isolation': 'Sixteen frozen files only; no oracle, implementation, tests, development fixture, other '
                     'candidates, evaluations or parent history. Fresh context on a shared filesystem, not OS isolation.'})
    text = (ROOT / PROCEDURE).read_text(encoding='utf-8')
    instruction = text.split('Generator instruction: ', 1)[1].split('\n\nThe generator may not', 1)[0] + '\n'
    folder = BASE / 'run-01'
    folder.mkdir()
    (folder / 'prompt.md').write_text(instruction, encoding='utf-8', newline='\n')
    here = BASE.relative_to(ROOT).as_posix()
    message = (
        'Perform the BM21 revision-2 fresh-context generator run 01 for a user-authorized blind import trial. '
        'Repository root: C:/Users/big10/projects/tactical-engine. '
        f'Read {here}/run-01/prompt.md (the frozen generator instruction, verbatim), then {here}/packet/manifest.json, '
        f'then exactly the sixteen files listed there, read from beneath {here}/packet/ (not their original paths). '
        'Read all sixteen in full; split large reads (the schema and the catalog) so nothing is truncated. '
        'The manifest paths and LF SHA-256 digests are provenance metadata for `sources`. '
        'Use only that packet as generation input. Links inside it are provenance, not permission to follow them. '
        'Do not read the oracle (any *expectations*.json), engine or script source, tests, the development fixture '
        '(engine-backend/adventure/fixtures), prior imports or evaluations under docs/adventures/blackmarsh/imports (including undercastle-l2), '
        'campaign plans, git history or any other repository file. Do not search the repository. '
        f'Write only {here}/run-01/candidate.yaml and {here}/run-01/generation-report.md; a serialization helper '
        'inside run-01 is allowed if it imports nothing from the repository. Use UTF-8 with LF newlines. '
        'Do not run any repository validator, test or CLI, and do not launch further agents, commit or push. '
        'In the report, record your model identity and settings as far as you know them (do not invent), every file '
        'you read, your assumptions, and every requirement the format cannot express. '
        'A shared filesystem is not OS isolation; do not claim it. Stop once both raw outputs are written.')
    write(folder / 'launch.json', {'task_name': 'bm21_r2_run01', 'subagent_type': 'general-purpose',
                                   'model_override': None, 'message': message})
    write(folder / 'record.json', {
        'run': 1, 'status': 'prepared', 'base_commit': commit,
        'prompt_sha256_lf': sha(folder / 'prompt.md'),
        'packet_manifest_sha256_lf': sha(BASE / 'packet/manifest.json'),
        'procedure_freeze_sha256_lf': sha(BASE / 'procedure-freeze.json'),
        'model': MODEL, 'settings': 'No model or reasoning override; exact effective settings unavailable',
        'isolation': 'Agent tool, fresh context (no parent history), sixteen-file packet scope, own output '
                     'directory; shared filesystem, not OS isolation',
        'candidate_sha256_lf': None})
    print('PASS: hashes checked; sixteen-file packet and one launch request retained')


if __name__ == '__main__':
    {'freeze': freeze, 'packet': packet}[sys.argv[1]]()
