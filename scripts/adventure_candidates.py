"""Export/check candidate schema, validate authoring YAML, or verify frozen inputs.

No gameplay loading, registration, text approval, model calls or source import.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine-backend"))

from adventure.candidate import Candidate
from adventure.candidate_validation import CandidateError
from adventure.loader import load_candidate

SCHEMA = ROOT / "docs/adventure-candidates/v1.schema.json"


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def check_freeze(path: Path, *, generation_only: bool = False) -> list[dict]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    rows = manifest["generation_inputs"] if "generation_inputs" in manifest else manifest["files"]
    check_rows = list(rows)
    if not generation_only and "withheld_oracle" in manifest:
        check_rows.append(manifest["withheld_oracle"])
    if not rows or len({row["path"] for row in check_rows}) != len(check_rows):
        raise ValueError("Freeze must declare nonempty, unique file paths")
    for row in check_rows:
        target = (ROOT / row["path"]).resolve()
        if not target.is_relative_to(ROOT) or not target.is_file():
            raise ValueError(f"Freeze path missing or outside repository: {row['path']}")
        if sha256_lf(target) != row["sha256_lf"]:
            raise ValueError(f"Frozen input changed: {row['path']}; review/version, do not refresh blindly")
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    schema = sub.add_parser("schema")
    schema.add_argument("--write", action="store_true")
    schema.add_argument("--check", action="store_true")
    validate = sub.add_parser("validate")
    validate.add_argument("path", type=Path)
    validate.add_argument("--input-freeze", type=Path)
    validate.add_argument("--contract-freeze", type=Path)
    freeze = sub.add_parser("check-freeze")
    freeze.add_argument("path", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "schema":
            if args.write and args.check:
                parser.error("choose --write or --check")
            rendered = json.dumps(Candidate.model_json_schema(), ensure_ascii=False, sort_keys=True, indent=2) + "\n"
            if args.write:
                SCHEMA.parent.mkdir(parents=True, exist_ok=True)
                SCHEMA.write_text(rendered, encoding="utf-8", newline="\n")
                print(f"Wrote {SCHEMA.relative_to(ROOT)}")
            elif args.check:
                if SCHEMA.read_text(encoding="utf-8") != rendered:
                    raise ValueError("Candidate schema export is stale")
                print("PASS: candidate schema export matches typed models")
            else:
                print(rendered, end="")
        elif args.command == "check-freeze":
            check_freeze(args.path)
            print("PASS: frozen file hashes match (UTF-8, LF normalized)")
        else:
            if args.contract_freeze:
                check_freeze(args.contract_freeze)
            rows = check_freeze(args.input_freeze, generation_only=True) if args.input_freeze else None
            ir = load_candidate(args.path)
            if rows is not None:
                expected = {(row["path"], row["sha256_lf"]) for row in rows}
                actual = {(source.path, source.sha256_lf) for source in ir.sources}
                if len(ir.sources) != len(expected) or actual != expected:
                    raise CandidateError(["$.sources: must match exactly the frozen generation inputs, not the withheld oracle"])
            print(json.dumps({"status": "valid_authoring_candidate", "id": ir.id,
                              "schema_version": ir.schema_version, "runtime_enabled": False,
                              "solvability": "relaxed_prerequisites_only; full route acceptance still required"}))
    except (ValidationError, CandidateError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "rejected", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
