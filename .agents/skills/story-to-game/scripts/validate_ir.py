"""Load an adventure YAML and run structural IR checks."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
BACKEND = REPO / "engine-backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from adventure.loader import load_ir  # noqa: E402
from adventure.validate import validate_structure  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    ir = load_ir(args.path)
    errors = validate_structure(ir)
    if errors:
        print("\n".join(errors))
        return 1
    print("OK", ir.adventure.id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
