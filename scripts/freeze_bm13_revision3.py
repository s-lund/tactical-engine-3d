"""Seal revision3 guidance and evaluation around the unchanged v3 contract."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'docs/adventures/blackmarsh'
BASE = DOC / 'imports/undercastle-v3'
def sha(p):
    return hashlib.sha256(p.read_text(encoding='utf-8').encode('utf-8')).hexdigest()
def row(p):
    return dict(path=p.relative_to(ROOT).as_posix(), sha256_lf=sha(p))
def write(p, data):
    assert not p.exists(), p
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

def main():
    log = ROOT / 'tmp/bm13-v3/preflight.log'
    assert '72 passed' in log.read_text(encoding='utf-8'), 'Complete development preflight first'
    assert (BASE / 'development-preflight/negative.json').exists()
    target = BASE / 'development-preflight/routes.log'
    assert not target.exists()
    target.write_bytes(log.read_bytes())
    timestamp = datetime.now(timezone.utc).isoformat()
    content, contract = DOC / 'undercastle-v2-freeze.json', DOC / 'candidate-contract-v3-freeze.json'
    content_rows = json.loads(content.read_text(encoding='utf-8'))['generation_inputs']
    inputs = [ROOT / r['path'] for r in content_rows]
    packet = [*inputs, ROOT / 'docs/adventure-candidates/v3.schema.json', ROOT / 'docs/adventure-candidates-v3.md',
              *(ROOT / f'docs/adventure-candidates/authoring-guide-v{v}.md' for v in (2,3,4,5)),
              DOC / 'opening-extension-surface.json', DOC / 'IMPORT_PROCEDURE_UNDERCASTLE_V3.md']
    evaluator = sorted(BASE.glob('*.py')) + [ROOT / 'engine-backend/tests/test_undercastle_v3.py',
        ROOT / 'engine-backend/tests/undercastle_v3_support.py']
    write(BASE / 'procedure-freeze.json', dict(schema_version=1, id='blackmarsh-undercastle-procedure-v3', frozen_at=timestamp,
        generation_packet=[p.relative_to(ROOT).as_posix() for p in packet],
        content_freeze=content.relative_to(ROOT).as_posix(), contract_freeze=contract.relative_to(ROOT).as_posix(),
        files=[row(p) for p in [*packet, content, contract, *evaluator]],
        change_policy='Retain every output. Substantive changes require a separate versioned five-run set.'))
    commit = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
    for p in packet:
        dest = BASE / 'packet' / p.relative_to(ROOT)
        assert not dest.exists()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(p.read_bytes())
    write(BASE / 'packet/manifest.json', dict(id='blackmarsh-bm13-revision3-generator-packet', base_commit=commit,
        frozen_at=timestamp, content_inputs=[row(p) for p in inputs], files=[row(p) for p in packet],
        isolation='Eleven-file packet, fresh contexts on a shared filesystem; not OS isolation.'))
    instruction = packet[-1].read_text(encoding='utf-8').split('Generator instruction: ',1)[1].split('\n\nNo generator',1)[0] + '\n'
    for n in range(1,6):
        directory = BASE / f'run-{n:02d}'
        directory.mkdir()
        (directory / 'prompt.md').write_text(instruction, encoding='utf-8', newline='\n')
        rel = BASE.relative_to(ROOT).as_posix()
        message = (f'Perform fresh BM13 revision-3 generator run {n:02d}. Repository C:/Users/big10/projects/tactical-engine. '
            f'Read {rel}/run-{n:02d}/prompt.md and {rel}/packet/manifest.json, then exactly the eleven files from that packet directory. '
            'Read all eleven fully, splitting large reads to avoid truncation. Use manifest original paths and LF digests for source metadata. '
            'Only this packet is generation input; links are provenance, not permission to follow them. '
            'Do not read implementation, tests, development fixture, oracle, campaign plan, prior/current candidates or evaluations, or parent history. '
            f'Write only {rel}/run-{n:02d}/candidate.yaml and generation-report.md; a serialization helper in that directory is allowed. '
            'Use UTF-8 with LF newlines. For optional pure serialization, bundled Python is C:/Users/big10/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe; use -I and no repository imports. This path is runtime metadata only. '
            'Report exposed model/settings or unavailable, files read, assumptions and unrepresentable requirements. '
            'No repository validation, evaluator feedback, further agents, model overrides, commit or push. '
            'This user-authorized blind trial overrides general repository reconnaissance. Shared filesystem is not OS isolation. Stop once both raw outputs are written.')
        write(directory / 'launch.json', dict(task_name=f'bm13_v3_run{n:02d}', fork_turns='none', message=message))
        write(directory / 'record.json', dict(run=n, status='prepared', base_commit=commit,
            prompt_sha256_lf=sha(directory / 'prompt.md'), packet_manifest_sha256_lf=sha(BASE / 'packet/manifest.json'),
            procedure_freeze_sha256_lf=sha(BASE / 'procedure-freeze.json'),
            model='Codex based on GPT-6; inherited parent, exact serving model ID unavailable',
            settings='No model/reasoning overrides; exact effective settings unavailable', candidate_sha256_lf=None))
    print('Sealed revision3: unchanged content/contract, eleven-file packet, corrected drivers and five blind launches.')

if __name__ == '__main__':
    main()
