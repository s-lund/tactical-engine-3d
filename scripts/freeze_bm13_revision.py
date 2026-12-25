"""Seal the reviewed revision once, then materialize five blind launch packets."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'docs/adventures/blackmarsh'
BASE = DOC / 'imports/undercastle-v2'


def sha(path):
    return hashlib.sha256(path.read_text(encoding='utf-8').encode('utf-8')).hexdigest()


def row(path):
    return dict(path=path.relative_to(ROOT).as_posix(), sha256_lf=sha(path))


def write(path, data):
    assert not path.exists(), f'already sealed: {path}'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def main():
    timestamp = datetime.now(timezone.utc).isoformat()
    inputs = [DOC / 'UNDERCASTLE.md', DOC / 'UNDERCASTLE_CONTRACTS_V2.md', ROOT / 'content/text/blackmarsh_undercastle.yaml']
    format_inputs = [ROOT / 'docs/adventure-candidates/v3.schema.json', ROOT / 'docs/adventure-candidates-v3.md',
                     *(ROOT / f'docs/adventure-candidates/authoring-guide-v{v}.md' for v in (2, 3, 4)),
                     DOC / 'opening-extension-surface.json']
    procedure = DOC / 'IMPORT_PROCEDURE_UNDERCASTLE_V2.md'
    packet = inputs + format_inputs + [procedure]
    content_path, contract_path = DOC / 'undercastle-v2-freeze.json', DOC / 'candidate-contract-v3-freeze.json'
    write(content_path, dict(format='reviewed-adaptation-freeze-v1', version=2, date='2026-09-27',
                            generation_inputs=[row(p) for p in inputs],
                            withheld_oracle=row(DOC / 'undercastle-expectations-v2.json'),
                            scope='Authorized BM13 correction cycle; original BM10 freeze preserved.',
                            hash_convention='SHA-256 of UTF-8 text with universal newlines normalized to LF.'))
    old = json.loads((DOC / 'candidate-contract-v2-freeze.json').read_text(encoding='utf-8'))
    code = [ROOT / r['path'] for r in old['files']]
    additions = ['engine-backend/adventure/candidate_v3.py', 'engine-backend/adventure/candidate_v3_validation.py',
                 'engine-backend/adventure/composition_current.py', 'engine-backend/adventure/district.py',
                 'engine-backend/adventure/district_devices.py', 'engine-backend/adventure/district_services.py',
                 'engine-backend/adventure/district_state.py', 'engine-backend/adventure/campaign.py',
                 'engine-backend/adventure/campaign_state.py', 'engine-backend/campaign_api.py',
                 'engine-backend/campaign_api_models.py', 'engine-backend/campaign_packages.py',
                 'engine-backend/campaign_player.py', 'scripts/adventure_candidates_v3.py']
    files = list(dict.fromkeys([*format_inputs, *code, *(ROOT / p for p in additions)]))
    write(contract_path, dict(schema_version=1, id='blackmarsh-candidate-contract-v3', frozen_at=timestamp,
                             scope='Versioned v3 schema, validation, composition and runtime; original v1/v2 files preserved.',
                             files=[row(p) for p in files], content_freeze=content_path.relative_to(ROOT).as_posix()))
    evaluator = sorted(BASE.glob('*.py')) + [ROOT / 'engine-backend/tests/test_undercastle_v3.py',
                                           ROOT / 'engine-backend/tests/undercastle_v3_support.py']
    write(BASE / 'procedure-freeze.json', dict(schema_version=1, id='blackmarsh-undercastle-procedure-v2', frozen_at=timestamp,
          generation_packet=[p.relative_to(ROOT).as_posix() for p in packet],
          content_freeze=content_path.relative_to(ROOT).as_posix(), contract_freeze=contract_path.relative_to(ROOT).as_posix(),
          files=[row(p) for p in [*packet, content_path, contract_path, *evaluator]],
          change_policy='Retain every output. Substantive changes require a versioned independent five-run set.'))
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    for p in packet:
        dest = BASE / 'packet' / p.relative_to(ROOT)
        assert not dest.exists()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(p.read_bytes())
    write(BASE / 'packet/manifest.json', dict(id='blackmarsh-bm13-revision2-generator-packet', base_commit=commit,
          frozen_at=timestamp, content_inputs=[row(p) for p in inputs], files=[row(p) for p in packet],
          isolation='Ten-file packet, fresh contexts on a shared filesystem; not OS isolation.'))
    instruction = procedure.read_text(encoding='utf-8').split('Generator instruction: ', 1)[1].split('\n\nNo generator', 1)[0] + '\n'
    for n in range(1, 6):
        directory = BASE / f'run-{n:02d}'
        directory.mkdir()
        (directory / 'prompt.md').write_text(instruction, encoding='utf-8', newline='\n')
        rel = BASE.relative_to(ROOT).as_posix()
        message = (f'Perform fresh BM13 revision-2 generator run {n:02d}. Repository C:/Users/big10/projects/tactical-engine. '
                   f'Read {rel}/run-{n:02d}/prompt.md and {rel}/packet/manifest.json, then exactly the ten files from that packet directory. '
                   'Read all ten fully, splitting large reads to avoid truncation. Use manifest original paths and LF digests for source metadata. '
                   'Only this packet is generation input; links are provenance, not authorization to follow them. '
                   'Do not read implementation, tests, development fixture, oracle, campaign plan, old/new candidates or evaluations, or parent history. '
                   f'Write only {rel}/run-{n:02d}/candidate.yaml and generation-report.md; a serialization helper in that directory is allowed. '
                   'Report exposed model/settings or unavailable, files read, assumptions and unrepresentable requirements. '
                   'No repository validation, evaluator feedback, further agents, model overrides, commit or push. '
                   'This user-authorized blind trial overrides general repository reconnaissance. Shared filesystem is not OS isolation. '
                   'Stop when both final raw outputs are written.')
        write(directory / 'launch.json', dict(task_name=f'bm13_v2_run{n:02d}', fork_turns='none', message=message))
        write(directory / 'record.json', dict(run=n, status='prepared', base_commit=commit,
              prompt_sha256_lf=sha(directory / 'prompt.md'), packet_manifest_sha256_lf=sha(BASE / 'packet/manifest.json'),
              procedure_freeze_sha256_lf=sha(BASE / 'procedure-freeze.json'),
              model='Codex based on GPT-6; inherited parent, exact serving model ID unavailable',
              settings='No model/reasoning overrides; exact effective settings unavailable', candidate_sha256_lf=None))
    print('Sealed separate content, contract and procedure; ten-file packet and five launches ready.')


if __name__ == '__main__':
    main()
