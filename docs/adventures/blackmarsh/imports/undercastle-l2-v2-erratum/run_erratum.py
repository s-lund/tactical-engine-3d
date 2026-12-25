"""Run the erratum route checks and retain their outcomes, failures included.

`python run_erratum.py 1` checks the unchanged revision-2 raw output and writes
run-01/routes.json here once; its candidate hash must equal the hash recorded
before revision-2 validation. `python run_erratum.py 0` is the preflight on the
BM20 development fixture (written to development-preflight/, never evidence).
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RAW = HERE.parent / 'undercastle-l2-v2'


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')


def run(number):
    digest = None
    if number:
        candidate = RAW / f'run-{number:02d}/candidate.yaml'
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        record = json.loads((RAW / f'run-{number:02d}/record.json').read_text(encoding='utf-8'))
        assert digest == record['candidate_sha256_bytes'], 'raw output changed since retention'
    temp = ROOT / 'tmp/bm21-erratum'
    temp.mkdir(parents=True, exist_ok=True)
    xml_path = temp / f'routes-{number:02d}.xml'
    if xml_path.exists():
        xml_path.unlink()
    command = [sys.executable, '-m', 'pytest', str(HERE / 'routes.py'), '-q', '--tb=short', '-p', 'no:cacheprovider',
               f'--junitxml={xml_path}']
    result = subprocess.run(command, cwd=ROOT, env=dict(os.environ, BM21_RUN=str(number)), capture_output=True,
                            text=True, encoding='utf-8', timeout=3600)
    cases = []
    if xml_path.exists():
        for case in ET.parse(xml_path).iter('testcase'):
            errors = [child for child in case if child.tag in {'failure', 'error', 'skipped'}]
            cases.append({'name': case.attrib['name'], 'status': errors[0].tag if errors else 'pass',
                          'detail': '\n'.join(e.text or e.attrib.get('message', '') for e in errors)})
    output = {'candidate_sha256_bytes': digest, 'suite': 'routes (evaluator erratum 1)',
              'command': [str(c) for c in command], 'exit_code': result.returncode,
              'stdout': result.stdout[-20000:], 'stderr': result.stderr[-20000:], 'cases': cases,
              'passed': sum(c['status'] == 'pass' for c in cases),
              'failed': sum(c['status'] in {'failure', 'error'} for c in cases),
              'skipped': sum(c['status'] == 'skipped' for c in cases),
              'scope': 'Frozen revision-2 route checks with the two recorded erratum corrections; raw candidate '
                       'with empty bindings; win() is a labelled synthetic settlement. Backend only; no UI proof.'}
    if number:
        assert hashlib.sha256(candidate.read_bytes()).hexdigest() == digest
        target = HERE / f'run-{number:02d}/routes.json'
        assert not target.exists(), 'Retain previous evidence instead of overwriting'
    else:
        target = HERE / 'development-preflight/routes.json'
    write(target, output)
    print(number, output['passed'], 'passed;', output['failed'], 'failed;', output['skipped'], 'skipped')


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        run(int(arg))
