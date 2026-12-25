"""Screenshot the mage bolt in flight on the battle map."""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

_SCRATCH = Path(__file__).resolve().parent.parent.parent / "visualizer-playwright" / "scripts"
if str(_SCRATCH) not in sys.path:
    sys.path.insert(0, str(_SCRATCH))
from visual_scratch import resolve_out_dir  # noqa: E402

URL = "http://localhost:3000/?check=projectile"


def main() -> None:
    out_dir = resolve_out_dir(None)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.goto(URL, wait_until="load", timeout=30000)
        page.wait_for_timeout(500)
        for i in range(8):
            path = out_dir / f"mage_bolt_map_check_{i}.png"
            page.screenshot(path=str(path))
            print(f"wrote {path}")
            page.wait_for_timeout(70)
        browser.close()


if __name__ == "__main__":
    main()
