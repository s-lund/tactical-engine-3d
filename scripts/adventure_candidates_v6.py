"""Export/check v6 schemas or perform static authoring validation only.

No runtime admission, composition, registration, State migration or G2 release.
Concrete operation/condition/geometry consumers remain integration prerequisites.
SRD_CC_v5.2.pdf: Tree p257, Spider pp350–351, Objects pp177–178. See NOTICE.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine-backend'))

from adventure.candidate_v6 import Candidate, HeroOperationIntent, OperationSettlement
from adventure.candidate_v6_validation import validate_candidate_v6
from adventure.text_assets import TEXT_ROOT, read_yaml
from adventure.text_supplements import load_supplemented
from adventure_candidates import check_freeze

SCHEMAS = {'v6.schema.json': Candidate,
           'v6-hero-operation-intent.schema.json': HeroOperationIntent,
           'v6-operation-settlement.schema.json': OperationSettlement}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    schema = sub.add_parser('schema')
    group = schema.add_mutually_exclusive_group()
    group.add_argument('--write', action='store_true')
    group.add_argument('--check', action='store_true')
    schema.add_argument('--directory', type=Path, default=ROOT / 'docs/adventure-candidates')
    validate = sub.add_parser('static-validate')
    validate.add_argument('path', type=Path)
    validate.add_argument('--text-root', type=Path, default=TEXT_ROOT)
    validate.add_argument('--input-freeze', type=Path)
    validate.add_argument('--contract-freeze', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'schema':
            exports = {name: json.dumps(model.model_json_schema(), ensure_ascii=False,
                sort_keys=True, indent=2) + '\n' for name, model in SCHEMAS.items()}
            if args.write:
                args.directory.mkdir(parents=True, exist_ok=True)
                for name, rendered in exports.items():
                    (args.directory / name).write_text(rendered, encoding='utf-8', newline='\n')
                print('PASS: wrote all three v6 typed schemas')
            elif args.check:
                for name, rendered in exports.items():
                    if (args.directory / name).read_text(encoding='utf-8') != rendered:
                        raise ValueError(f'Candidate v6 schema export is stale: {name}')
                print('PASS: all three v6 schema exports match typed models')
            else:
                print(json.dumps({name: json.loads(text) for name, text in exports.items()},
                    ensure_ascii=False, sort_keys=True, indent=2))
            return 0
        # Source-only authoring tools never read the withheld oracle, including
        # when a supplied manifest also names it for the independent evaluator.
        if args.contract_freeze:
            check_freeze(args.contract_freeze, generation_only=True)
        rows = check_freeze(args.input_freeze, generation_only=True) if args.input_freeze else None
        ir = Candidate.model_validate(read_yaml(args.path))
        catalog = load_supplemented(ir.text_catalog, ir.text_supplements, args.text_root)
        validate_candidate_v6(ir, catalog)
        if rows is not None:
            actual = {(source.path, source.sha256_lf) for source in ir.sources}
            expected = {(row['path'], row['sha256_lf']) for row in rows}
            if len(ir.sources) != len(rows) or actual != expected:
                raise ValueError('Candidate sources must match exactly the frozen generation inputs')
        print(json.dumps(dict(result='valid_static_authoring_candidate', schema_version=6,
            id=ir.id, runtime_enabled=False, runtime_admission='not_performed',
            limit='Not composition, operation support, solvability, G2 or runtime/player acceptance.'), indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps(dict(result='rejected', error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
