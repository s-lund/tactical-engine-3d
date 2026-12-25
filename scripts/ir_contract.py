"""Audit standalone AdventureIR packages against the W1 contract and W2 validation gates.

With no positional paths, audits every registered standalone package via
`adventure.catalog.inspect_registered_adventures()` (version, ruleset pin,
SHA-256 fingerprint, full W2 reference/lock/consumed-key/solvability checks,
reward review, and W1 capability classification). With explicit paths, validates
each YAML file through the same full W1 + W2 gate.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine-backend"))

from adventure.catalog import (
    AdventurePackageSpec,
    inspect_package,
    inspect_registered_adventures,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="Adventure YAML path(s) to audit (defaults to registered standalone packages).",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    args = parser.parse_args()

    if args.paths:
        diagnostics = [
            inspect_package(AdventurePackageSpec(scenario_id=p.stem, path=p))
            for p in args.paths
        ]
    else:
        diagnostics = inspect_registered_adventures()

    failed = any(not d.playable for d in diagnostics)
    if args.json:
        print(json.dumps([d.model_dump() for d in diagnostics], indent=2), flush=True)
        return 1 if failed else 0

    for d in diagnostics:
        status = "PASS" if d.playable else "FAIL"
        sha = (d.sha256 or "missing")[:12]
        print(
            f"{status}: {d.scenario_id} ({d.adventure_id or 'unparsed'}) "
            f"v{d.ir_version} ruleset={d.ruleset} sha256={sha} "
            f"(supported={d.supported_ops}, stored_only={d.stored_only_ops}, unsupported={d.unsupported_ops})",
            flush=True,
        )
        for err in d.errors:
            print(f"  [error] {err}", flush=True)
        for row in d.stored_only:
            print(f"  [stored_only] {row['path']} ({row['operation']}): {row['reason']}", flush=True)
        for row in d.unsupported:
            print(f"  [unsupported] {row['path']} ({row['operation']}): {row['reason']}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
