"""Retain actual pytest outcomes of the frozen suites for one raw import, failures included.

`python run_checks.py N routes|fights` writes run-NN/<suite>.json once. N=0
(the development fixture) is preflight: printed, never retained as evidence.
"""
import hashlib
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

from evaluate_raw import BASE, ROOT, write

SCOPE = {
    'routes': 'Raw candidate with empty bindings; intents by reviewed label at the location; win() is a labelled '
              'synthetic settlement, as are the labelled state edits. Backend only; no UI proof.',
    'fights': 'Real seeded fights driven by backend GameAction intents (first seed with the property, from a '
              'predeclared list), store resume, a true subprocess restart and the API join migration. No UI proof.',
}


def run(number, suite):
    path = (BASE / f'run-{number:02d}/candidate.yaml') if number else None
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if path else None
    temp = ROOT / 'tmp/bm21'
    temp.mkdir(parents=True, exist_ok=True)
    xml_path = temp / f'{suite}-{number:02d}.xml'
    if xml_path.exists():
        xml_path.unlink()
    command = [sys.executable, '-m', 'pytest', str(BASE / f'{suite}.py'), '-q', '--tb=short',
               '-p', 'no:cacheprovider', f'--junitxml={xml_path}']
    env = dict(os.environ, BM21_RUN=str(number))
    result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8',
                            timeout=3600)
    cases = []
    if xml_path.exists():
        for case in ET.parse(xml_path).iter('testcase'):
            errors = [child for child in case if child.tag in {'failure', 'error', 'skipped'}]
            cases.append({'name': case.attrib['name'], 'status': errors[0].tag if errors else 'pass',
                          'detail': '\n'.join(e.text or e.attrib.get('message', '') for e in errors)})
    output = {'candidate_sha256_bytes': digest, 'suite': suite, 'command': [str(c) for c in command],
              'exit_code': result.returncode, 'stdout': result.stdout[-20000:], 'stderr': result.stderr[-20000:],
              'cases': cases, 'passed': sum(c['status'] == 'pass' for c in cases),
              'failed': sum(c['status'] in {'failure', 'error'} for c in cases),
              'skipped': sum(c['status'] == 'skipped' for c in cases), 'scope': SCOPE[suite]}
    if path:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        target = BASE / f'run-{number:02d}/{suite}.json'
        assert not target.exists(), 'Retain previous evidence instead of overwriting'
        write(target, output)
    else:  # preflight on the development fixture: scratch output only, never import evidence
        write(temp / f'preflight-{suite}.json', output)
        print(json.dumps({k: output[k] for k in ('passed', 'failed', 'skipped')}))
        for case in cases:
            if case['status'] != 'pass':
                print(case['name'], case['status'], case['detail'][:800])
    print(number, suite, output['passed'], 'passed;', output['failed'], 'failed;', output['skipped'], 'skipped')


if __name__ == '__main__':
    number, suites = int(sys.argv[1]), sys.argv[2:] or ['routes', 'fights']
    for suite in suites:
        assert suite in SCOPE
        run(number, suite)
