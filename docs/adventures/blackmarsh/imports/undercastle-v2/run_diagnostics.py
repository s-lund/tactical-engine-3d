"""Retain post-freeze diagnostics separately, including invalid run05 attempts."""
import hashlib
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from evaluate_raw import BASE, ROOT, write

for number in range(1, 6):
    folder = BASE / f'run-{number:02d}'
    target = folder / 'followup-diagnostics.json'
    assert not target.exists()
    digest = hashlib.sha256((folder / 'candidate.yaml').read_bytes()).hexdigest()
    xml = ROOT / f'tmp/bm13-v2/diagnostic-{number:02d}.xml'
    command = [sys.executable, '-m', 'pytest', str(BASE / 'followup_diagnostics.py'), '-q', '--tb=short', f'--junitxml={xml}']
    run = subprocess.run(command, cwd=ROOT, env=dict(os.environ, BM13_RUN=str(number)), text=True, capture_output=True, timeout=180)
    cases = []
    for c in ET.parse(xml).iter('testcase'):
        errors = [e for e in c if e.tag in {'failure', 'error', 'skipped'}]
        cases.append(dict(name=c.attrib['name'], status=errors[0].tag if errors else 'pass', detail='\n'.join(e.text or '' for e in errors)))
    write(target, dict(candidate_sha256_bytes=digest, command=command, exit_code=run.returncode,
                       stdout=run.stdout, stderr=run.stderr, cases=cases,
                       scope='Post-freeze diagnostics only; original failures remain. No candidate edits.'))
    assert digest == hashlib.sha256((folder / 'candidate.yaml').read_bytes()).hexdigest()
    print(number, run.returncode, [c['status'] for c in cases], flush=True)
