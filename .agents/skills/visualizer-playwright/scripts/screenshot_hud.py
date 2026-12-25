"""Screenshot the visualizer after optional HUD clicks and camera yaws.

Fallback when Playwright MCP is not in the session catalog.
Requires backend :8000 and frontend :3000.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

from visual_scratch import resolve_out_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:3000/?adventure=drowned_mill")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory for PNG files (default: <repo>/tmp/visual-checks)",
    )
    parser.add_argument("--name", default="hud_check", help="Filename stem (yaw suffix added)")
    parser.add_argument(
        "--click",
        action="append",
        default=[],
        help="Button accessible name to click, in order. Repeatable.",
    )
    parser.add_argument("--wait-ms", type=int, default=2500)
    parser.add_argument(
        "--hover",
        default=None,
        help="Button accessible name to hover before the screenshot.",
    )
    parser.add_argument(
        "--yaws",
        type=int,
        default=1,
        help="Screenshots at current yaw, then after each E. 1 = no rotate.",
    )
    args = parser.parse_args()
    out_dir = resolve_out_dir(args.out_dir)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.goto(args.url, wait_until="load", timeout=30000)
        page.wait_for_timeout(400)
        continue_btn = page.get_by_role("button", name="Continue")
        if continue_btn.count() > 0:
            continue_btn.click()
            page.wait_for_timeout(800)
        page.wait_for_timeout(args.wait_ms)
        for label in args.click:
            page.get_by_role("button", name=label, exact=True).click()
            page.wait_for_timeout(1500)
        if args.hover:
            page.get_by_role("button", name=args.hover).hover()
            page.wait_for_timeout(400)
        for yaw in range(max(1, args.yaws)):
            suffix = "" if args.yaws == 1 else f"_yaw{yaw}"
            path = out_dir / f"{args.name}{suffix}.png"
            page.screenshot(path=str(path))
            print(f"wrote {path}")
            if yaw + 1 < args.yaws:
                page.keyboard.press("e")
                page.wait_for_timeout(700)
        browser.close()


if __name__ == "__main__":
    main()
