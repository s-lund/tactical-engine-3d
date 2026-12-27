"""Exercise the actual review UI and save comparison rows for visual review."""

import argparse
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
out = root / "tmp/visual-checks"
out.mkdir(parents=True, exist_ok=True)
ap = argparse.ArgumentParser()
ap.add_argument("indices", nargs="*", type=int)
ap.add_argument("--stage", type=int, default=2)
ap.add_argument("--width", type=int, default=1280)
ap.add_argument("--height", type=int, default=720)
ap.add_argument("--full", action="store_true")
ap.add_argument("--extra", action="store_true")
ap.add_argument("--portraits", action="store_true")
ap.add_argument("--animals", action="store_true")
ap.add_argument("--bite", action="store_true")
ap.add_argument("--port", type=int, default=8166)
args = ap.parse_args()
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(Path.home() / "AppData/Local/ms-playwright"))
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": args.width, "height": args.height})
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    url = f"http://127.0.0.1:{args.port}/"
    rows = page.request.get(url + "catalog.json").json()
    group = [i for i, r in enumerate(rows) if r["animal"] or not args.animals]
    indices = args.indices or group
    query = "group=animals&" if args.animals else ""
    page.goto(url + f"?{query}pass={args.stage}#" + rows[indices[0]]["kind"])

    def wait(kind):
        try:
            page.locator('#stage[data-ready="' + kind + '"]').wait_for(timeout=25000)
            page.evaluate(
                "()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))"
            )
        except Exception:
            print(errors, page.locator("#status").inner_text())
            raise

    def capture(suffix):
        file = out / f"study-{i:02}{suffix}.png"
        if args.full:
            page.screenshot(path=file)
        else:
            page.locator("#stage").screenshot(path=file)

    for i in indices:
        r = rows[i]
        if i != indices[0]:
            page.get_by_role("button", name=r["title"], exact=True).click()
        wait(r["kind"])
        assert page.locator("h1").inner_text() == r["title"]
        if args.stage == 3 and r["animal"]:
            assert page.locator("#export").get_attribute("href").endswith("pass3.glb")
            assert page.locator("#source").get_attribute("href").endswith("pass2.glb")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        capture("")
        if args.bite:
            page.locator("#move").select_option("attack")
            for tag in ("S", "SW", "W"):
                page.get_by_role("button", name=tag, exact=True).click()
                page.wait_for_timeout(160)
                wait(r["kind"])
                capture("-attack-" + tag)
            page.locator("#move").select_option("idle")
            page.locator("#reset").click()
        if args.portraits:
            rect = page.locator("#stage").bounding_box()
            x, y = {9: (0.18, 0.39), 12: (0.25, 0.62), 13: (0.26, 0.50), 14: (0.27, 0.63)}[i]
            page.mouse.move(rect["x"] + rect["width"] * (1 + x) / 3, rect["y"] + rect["height"] * y)
            page.mouse.wheel(0, -920)
            page.wait_for_timeout(240)
            capture("-face")
            page.locator("#reset").click()
            for tag in ("S", "W", "NW"):
                page.get_by_role("button", name=tag, exact=True).click()
                page.wait_for_timeout(160)
                wait(r["kind"])
                capture("-" + tag)
            page.locator("#reset").click()
        if args.extra:
            page.keyboard.press("q")
            wait(r["kind"])
            capture("-front")
            page.locator("#move").select_option("attack")
            page.wait_for_timeout(160)
            wait(r["kind"])
            capture("-attack")
            page.locator("#move").select_option("walk")
            page.get_by_role("button", name="W", exact=True).click()
            page.wait_for_timeout(160)
            wait(r["kind"])
            capture("-walk")
            page.locator("#move").select_option("down")
            page.wait_for_timeout(160)
            wait(r["kind"])
            capture("-down")
            page.locator("#move").select_option("idle")
            page.locator("#reset").click()
            page.wait_for_timeout(160)
            wait(r["kind"])
            rect = page.locator("#stage").bounding_box()
            x, y = [
                (0.46, 0.29),
                (0.34, 0.49),
                (0.24, 0.62),
                (0.41, 0.44),
                (0.38, 0.47),
                (0.38, 0.33),
                (0.39, 0.60),
                (0.43, 0.34),
                (0.42, 0.27),
                (0.29, 0.34),
                (0.47, 0.64),
                (0.33, 0.31),
                (0.32, 0.54),
                (0.29, 0.52),
                (0.36, 0.6),
                (0.27, 0.65),
            ][i]
            page.mouse.move(rect["x"] + rect["width"] * (1 + x) / 3, rect["y"] + rect["height"] * y)
            page.mouse.wheel(0, -1180)
            page.wait_for_timeout(240)
            capture("-detail")
            page.locator("#reset").click()
            page.locator("#play").click()
            page.wait_for_timeout(500)
            assert float(page.locator("#time").input_value()) > 0
            page.locator("#play").click()
            page.locator("#pass1").click()
            page.locator("#pass1[aria-pressed=true]").wait_for()
            wait(r["kind"])
            page.locator("#pass2").click()
            page.locator("#pass2[aria-pressed=true]").wait_for()
            wait(r["kind"])
            if args.stage == 3 and r["animal"]:
                page.keyboard.press("3")
                page.locator("#pass3[aria-pressed=true]").wait_for()
                wait(r["kind"])
                for version in ("before", "pass2"):
                    page.locator("#swap").click()
                    page.locator(f'#source[href$="{version}.glb"]').wait_for()
                    wait(r["kind"])
        print(i, r["kind"], flush=True)
    # Check wraparound and the shared presentation controls after loading a batch.
    page.locator("#reset").focus()
    page.keyboard.press("ArrowRight")
    wait(rows[group[(group.index(indices[-1]) + 1) % len(group)]]["kind"])
    page.keyboard.press("ArrowLeft")
    wait(rows[indices[-1]]["kind"])
    for control in ["clay", "light"]:
        page.locator("#" + control).click()
        assert page.locator("#" + control).get_attribute("aria-pressed") == "true"
    page.locator("#move").select_option("defend")
    page.locator("#time").fill("0.5")
    page.wait_for_timeout(250)
    assert float(page.locator("#time").input_value()) == 0.5
    browser.close()
assert not errors, errors
