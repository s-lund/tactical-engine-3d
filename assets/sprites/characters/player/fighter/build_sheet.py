"""Backward-compatible wrapper. Prefer the asset-creation skill script."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

ASSET_DIR = Path(__file__).resolve().parent
REPO = ASSET_DIR.parents[4]
SCRIPT = REPO / ".agents" / "skills" / "asset-creation" / "scripts" / "build_sheet.py"

if __name__ == "__main__":
    sys.argv = [
        str(SCRIPT),
        "--stem",
        "fighter",
        "--asset-dir",
        str(ASSET_DIR),
    ]
    runpy.run_path(str(SCRIPT), run_name="__main__")
