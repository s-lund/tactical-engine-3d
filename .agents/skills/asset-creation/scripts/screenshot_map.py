"""Screenshot the battle map at each 90° camera yaw."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

_SCRATCH = Path(__file__).resolve().parent.parent.parent / "visualizer-playwright" / "scripts"
if str(_SCRATCH) not in sys.path:
    sys.path.insert(0, str(_SCRATCH))
from visual_scratch import resolve_out_dir  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:3000")
    parser.add_argument(
        "--pose",
        choices=("idle", "attack", "defend", "hit"),
        default="idle",
        help="Visualizer debug pose via ?pose=. Combatant map-check uses attack/defend/hit.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory for asset_check_yaw{0-3}.png (default: <repo>/tmp/visual-checks)",
    )
    parser.add_argument("--wait-ms", type=int, default=4000)
    parser.add_argument(
        "--zoom",
        type=float,
        default=None,
        help="Orthographic camera.zoom via ?zoom=. Trees swap to trunks above the default (24).",
    )
    args = parser.parse_args()
    out_dir = resolve_out_dir(args.out_dir)
    url = args.url
    if args.pose != "idle":
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}pose={args.pose}"
    if args.zoom is not None:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}zoom={args.zoom}"

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.goto(url, wait_until="load", timeout=30000)
        page.wait_for_timeout(min(1500, args.wait_ms))
        credits = page.get_by_role("button", name="Continue")
        if credits.count() > 0:
            credits.click()
            page.wait_for_timeout(args.wait_ms)
        else:
            page.wait_for_timeout(args.wait_ms)
        for yaw in range(4):
            suffix = "" if args.pose == "idle" else f"_{args.pose}"
            if args.zoom is not None:
                suffix = f"{suffix}_zoom{int(args.zoom)}"
            path = out_dir / f"asset_check{suffix}_yaw{yaw}.png"
            page.screenshot(path=str(path))
            print(f"wrote {path}")
            if yaw < 3:
                page.keyboard.press("e")
                page.wait_for_timeout(700)
        browser.close()


if __name__ == "__main__":
    main()
