"""Export/check candidate v4 or validate a district without registering it."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine-backend'))
from adventure.candidate_v4 import Candidate, load_candidate_v4
from adventure.composition_current import Package, compose
from adventure_candidates import check_freeze

SCHEMA = ROOT / 'docs/adventure-candidates/v4.schema.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    schema = sub.add_parser('schema')
    group = schema.add_mutually_exclusive_group()
    group.add_argument('--write', action='store_true')
    group.add_argument('--check', action='store_true')
    validate = sub.add_parser('validate')
    validate.add_argument('path', type=Path)
    validate.add_argument('--input-freeze', type=Path)
    validate.add_argument('--contract-freeze', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'schema':
            text = json.dumps(Candidate.model_json_schema(), ensure_ascii=False, sort_keys=True, indent=2) + '\n'
            if args.write:
                SCHEMA.write_text(text, encoding='utf-8', newline='\n')
            elif args.check:
                if SCHEMA.read_text(encoding='utf-8') != text:
                    raise ValueError('Candidate v4 schema export is stale')
                print('PASS: candidate v4 schema matches typed models')
            else:
                print(text, end='')
            return 0
        if args.contract_freeze:
            check_freeze(args.contract_freeze)
        rows = check_freeze(args.input_freeze, generation_only=True) if args.input_freeze else None
        ir = load_candidate_v4(args.path)
        if rows is not None and {(s.path, s.sha256_lf) for s in ir.sources} != {(r['path'], r['sha256_lf']) for r in rows}:
            raise ValueError('Candidate sources must name exactly the frozen generation inputs')
        from campaign_packages import primary_package
        compose([primary_package(), Package.of(ir)])
        print(json.dumps(dict(result='valid_authoring_candidate', schema_version=4, id=ir.id,
                             composed_with_opening=True, runtime_enabled=False,
                             limit='Not a solvability, balance, persistence or player-journey proof.'), indent=2))
        return 0
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
