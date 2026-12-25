"""Deprecated: combat SFX are Mixkit recordings, not generated tones.

Run fetch_combat_sfx.py to refresh map-visualizer/public/sfx/.
"""

from __future__ import annotations

import runpy
from pathlib import Path


def main() -> None:
    script = Path(__file__).with_name("fetch_combat_sfx.py")
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
