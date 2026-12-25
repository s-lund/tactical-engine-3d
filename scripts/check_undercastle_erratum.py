"""Check that undercastle@3 is exactly run-01 plus its recorded erratum (BM17).

The BM13 run-01 import stays byte-identical. `run-01-to-r3.patch` is the complete
unified difference to the revision-3 candidate, and every source the candidate
names must match its recorded hash. Use --write only after reviewing a changed
erratum; it never edits either candidate.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
RUN01 = 'docs/adventures/blackmarsh/imports/undercastle-v3/run-01/candidate.yaml'
R3 = 'docs/adventures/blackmarsh/undercastle-r3/candidate.yaml'
PATCH = ROOT / 'docs/adventures/blackmarsh/undercastle-r3/run-01-to-r3.patch'


def lf(path: str) -> str:
    return (ROOT / path).read_text(encoding='utf-8')


def difference() -> str:
    return ''.join(difflib.unified_diff(lf(RUN01).splitlines(keepends=True), lf(R3).splitlines(keepends=True),
                                        fromfile=f'a/{RUN01}', tofile=f'b/{R3}', n=3))


def check() -> list[str]:
    errors = []
    if PATCH.read_text(encoding='utf-8') != difference():
        errors.append(f'{R3} is not exactly {RUN01} plus {PATCH.relative_to(ROOT).as_posix()}')
    for source in yaml.safe_load(lf(R3))['sources']:
        digest = hashlib.sha256(lf(source['path']).encode('utf-8')).hexdigest()
        if digest != source['sha256_lf']:
            errors.append(f"{source['id']}: {source['path']} differs from its recorded hash")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Record the reviewed difference as the patch')
    args = parser.parse_args(argv)
    if args.write:
        PATCH.write_text(difference(), encoding='utf-8', newline='\n')
    errors = check()
    print('\n'.join(f'FAIL: {e}' for e in errors) if errors else
          'PASS: undercastle@3 is run-01 plus the recorded erratum; sources match')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
