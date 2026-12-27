"""Live isolated Playwright visual playtest for Blackmarsh — Southern Frontier & Swamp Monolith (L6–10).

Starts disposable QA services via scripts/qa.py (ports 3096/8096; never :3000/:8000,
never live saves), seeds an L8 four-hero Blackmarsh campaign into the disposable
ENGINE_DATA_DIR, then verifies:
  1. All 4 bespoke 4-pose `?check=<kind>` 3D sprite & HUD portrait demos
     (hill_giant Huge 3x3, weretiger Large 2x2, chimera upgraded Large 2x2 replacing
      Dragon Mountain's old griffon stand-in, and shelleater_chief Small 1x1) across
     default yaw0, 90-deg yaw90, and attack/defend/hit poses.
  2. Full normal-UI Slice 1 & Slice 2 campaign journey:
     - Castle Blackmarsh hub hook -> 1518 Norbury Castle (Sir Dennis Langre, Maracan audit, Quartermaster)
     - 1217 Westwall Hill Giant Steading (scene, portrait, live 3D Huge 3x3 Hill Giant combat w/ Giant-Bane Kit, stampede)
     - 1306 Smuggler Fishing Isles (scene, Captain Halvar Reed portrait, Free-Channel Truce -> Tide Chart)
     - 1518 Seal Deep-Marsh Survey Charter (unlocks Slice 2) + arm Fire-Ward Oil
     - 1014 Chimera Nesting Island (scene, portrait, live 3D bespoke Chimera pair w/ Fire-Ward Oil + yaw90, smoke salvage)
     - 1609 Shelleater Kobold Clans (scene, Chief Skrak Oysterfang portrait, live 3D ambush, 6-clan arbitration)
     - 1709 Full-Moon Weretiger Monolith (daylight monolith -> inspect 1309 stone link -> wait_for_full_moon_1709
       28-day Lunar Calendar -> Full-Moon scene swap -> live 3D Large 2x2 Hybrid Weretiger combat -> watch all-race rites
       -> peaceful Monolith Lore Accord + 3 Shared Viz)
     - K3 Clocks & Map tab (hand-painted Southern Frontier parchment map) + K1 Factions & Lore tab
     - Full browser page.reload() SQLite persistence + 1280x720 desktop layout check
     - 1518 Sealed Southern Frontier & Swamp Monolith Chronicle ending.

Every PNG is saved to tmp/visual-checks/southern_frontier/ and inspected via read_file.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "engine-backend"))
sys.path.insert(0, str(ROOT / "engine-backend" / "tests"))

import qa  # noqa: E402

OUT = ROOT / "tmp" / "visual-checks" / "southern_frontier"

BESPOKE_FOUR_KINDS = (
    "hill_giant",
    "weretiger",
    "chimera",
    "shelleater_chief",
)


def seed_campaign(seed_dir: Path) -> None:
    from tests.test_southern_frontier_campaign_integration import _make_l8_campaign

    _make_l8_campaign(seed_dir)


def check_layout_and_images(page, label: str, report: dict) -> None:
    stats = page.evaluate(
        """() => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const broken = imgs
                .filter(img => img.complete && img.naturalWidth === 0)
                .map(img => img.getAttribute('src') || img.alt || 'unknown');
            const overflowX = document.documentElement.scrollWidth > window.innerWidth + 2;
            const clippedLedger = Array.from(document.querySelectorAll('[data-sf-site-ledger] span'))
                .filter(el => el.scrollWidth > el.clientWidth + 1)
                .map(el => el.textContent || '');
            return {
                img_count: imgs.length,
                broken,
                overflowX,
                clippedLedger,
                scrollWidth: document.documentElement.scrollWidth,
                innerWidth: window.innerWidth,
            };
        }"""
    )
    if stats["broken"]:
        report["broken_images"].append({label: stats["broken"]})
    if stats["overflowX"]:
        report["overflow_issues"].append(
            f"{label}: scrollWidth={stats['scrollWidth']} > innerWidth={stats['innerWidth']}"
        )
    if stats["clippedLedger"]:
        report["overflow_issues"].append(
            f"{label}: clipped site ledger entries={stats['clippedLedger']}"
        )


def scroll_top(page) -> None:
    page.evaluate(
        """() => {
            window.scrollTo(0, 0);
            document.querySelectorAll('.crpg-scroll, main, section, aside').forEach(el => {
                if (el.scrollTop > 0) el.scrollTop = 0;
            });
        }"""
    )
    page.wait_for_timeout(350)


def shot(page, name: str, report: dict) -> None:
    check_layout_and_images(page, name, report)
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path))
    report["shots"].append(str(path))
    print("shot", path, flush=True)


def dismiss_continue(page) -> None:
    cont = page.get_by_role("button", name="Continue")
    if cont.count() and cont.first.is_visible():
        cont.first.click()
        page.wait_for_timeout(1200)


def click_text(page, text: str, *, exact: bool = False, timeout: int = 25000) -> None:
    page.get_by_role("button", name=text, exact=exact).first.click(timeout=timeout)


def arc_click(page, action_id: str, *, wait_ms: int = 1200) -> None:
    loc = page.locator(f'[data-arc-action="{action_id}"]').first
    loc.wait_for(state="visible", timeout=25000)
    loc.scroll_into_view_if_needed()
    with page.expect_response(
        lambda r: "/campaigns/" in r.url and r.url.endswith("/intent") and r.request.method == "POST",
        timeout=30000,
    ):
        loc.click()
    page.wait_for_timeout(wait_ms)


def drain_decisions(page) -> None:
    for _ in range(6):
        dlg = page.locator('dialog[open][aria-labelledby="combat-decision-title"]')
        if not dlg.count():
            return
        skip = dlg.get_by_role("button", name="Skip")
        if skip.count() and skip.first.is_enabled():
            skip.first.click()
        page.wait_for_timeout(1200)


def confirm_combat_start(page) -> None:
    confirm = page.get_by_role("button", name="Confirm formation")
    if confirm.count() and confirm.first.is_visible():
        confirm.first.click()
        page.wait_for_timeout(5000)
    drain_decisions(page)
    page.wait_for_timeout(2000)


def withdraw(page) -> None:
    btn = page.locator('[data-arc-retreat="withdraw"]').first
    btn.wait_for(state="visible", timeout=30000)
    for _ in range(90):
        drain_decisions(page)
        if btn.is_visible() and btn.is_enabled():
            break
        page.wait_for_timeout(1000)
    btn.click(timeout=30000)
    page.wait_for_timeout(3200)


def run_demo_checks(page, front: str, report: dict) -> None:
    """Verify live 3D sprite & portrait rendering for all 4 bespoke Southern Frontier kinds."""
    for kind in BESPOKE_FOUR_KINDS:
        page.goto(f"{front}/?check={kind}", wait_until="load", timeout=180000)
        page.wait_for_timeout(1500)
        dismiss_continue(page)
        page.wait_for_timeout(3500)
        shot(page, f"demo_{kind}_idle_yaw0", report)
        page.keyboard.press("e")
        page.wait_for_timeout(900)
        shot(page, f"demo_{kind}_idle_yaw90", report)

        for pose in ("attack", "defend", "hit"):
            page.goto(f"{front}/?check={kind}&pose={pose}", wait_until="load", timeout=180000)
            page.wait_for_timeout(1400)
            dismiss_continue(page)
            page.wait_for_timeout(2800)
            shot(page, f"demo_{kind}_pose_{pose}", report)


def run_southern_frontier_journey(page, front: str, report: dict, *, skip_demos: bool = False) -> None:
    page.goto(front, wait_until="domcontentloaded", timeout=240000)
    page.wait_for_timeout(3000)

    if not skip_demos:
        run_demo_checks(page, front, report)

    page.goto(front, wait_until="load", timeout=180000)
    page.wait_for_timeout(2000)
    dismiss_continue(page)

    click_text(page, "Load game")
    page.wait_for_timeout(1500)
    click_text(page, "Resume expedition")
    page.wait_for_timeout(4500)

    # 1. Castle Blackmarsh Hub showing Southern Frontier hook
    sf_hook = page.locator('[data-arc-action="hub:southern_frontier:enter"]').first
    sf_hook.wait_for(state="visible", timeout=25000)
    sf_hook.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    shot(page, "sf01_castle_hub", report)

    # 2. Enter Southern Frontier -> 1518 Norbury Castle -> brief -> audit Maracan -> buy & arm supplies
    arc_click(page, "hub:southern_frontier:enter", wait_ms=2200)
    arc_click(page, "sf:1518:brief", wait_ms=1200)
    arc_click(page, "sf:1518:audit_maracan", wait_ms=1200)
    arc_click(page, "sf:buy:fire_ward_oil", wait_ms=900)
    arc_click(page, "sf:buy:giant_bane_caltrops", wait_ms=900)
    arc_click(page, "sf:prep:giant_bane_caltrops", wait_ms=900)
    scroll_top(page)
    shot(page, "sf02_1518_norbury_castle", report)

    # 3. 1217 Westwall Hill Giant Steading -> scout -> live 3D Huge 3x3 Hill Giant battle -> withdraw -> stampede
    arc_click(page, "sf:travel:loc.bmsf.hill_giant_steading_1217", wait_ms=1500)
    arc_click(page, "sf:1217:scout", wait_ms=1100)
    scroll_top(page)
    shot(page, "sf03_1217_hill_giant_steading", report)
    arc_click(page, "sf:1217:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "sf03b_1217_hill_giant_3d_combat", report)
    withdraw(page)
    arc_click(page, "sf:1217:stampede", wait_ms=1200)

    # 4. 1306 Smuggler Fishing Isles -> survey -> Free-Channel Truce (+Tide Chart, +Silvered Moon-Oil)
    arc_click(page, "sf:travel:loc.bmsf.norbury_castle_1518", wait_ms=1300)
    arc_click(page, "sf:travel:loc.bmsf.smuggler_isles_1306", wait_ms=1500)
    arc_click(page, "sf:1306:survey", wait_ms=1100)
    scroll_top(page)
    shot(page, "sf04_1306_smuggler_isles", report)
    arc_click(page, "sf:1306:truce", wait_ms=1200)

    # 5. Return to 1518 Norbury Castle -> Seal Deep-Marsh Survey Charter (unlocks Slice 2) -> Arm Fire-Ward Oil
    arc_click(page, "sf:travel:loc.bmsf.norbury_castle_1518", wait_ms=1300)
    arc_click(page, "sf:1518:seal_charter", wait_ms=1400)
    arc_click(page, "sf:prep:fire_ward_oil", wait_ms=1000)

    # 6. Slice 2: 1014 Chimera Nesting Island -> observe -> live 3D bespoke Chimera pair w/ Fire-Ward Oil + yaw90 -> smoke salvage
    arc_click(page, "sf:travel:loc.bmsf.chimera_island_1014", wait_ms=1600)
    arc_click(page, "sf:1014:observe", wait_ms=1100)
    scroll_top(page)
    shot(page, "sf05_1014_chimera_island", report)
    arc_click(page, "sf:1014:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "sf05b_1014_chimera_3d_combat", report)
    page.keyboard.press("e")
    page.wait_for_timeout(900)
    shot(page, "sf05c_1014_chimera_yaw90", report)
    withdraw(page)
    arc_click(page, "sf:1014:smoke", wait_ms=1200)

    # 7. Slice 2: 1609 Shelleater Kobold Clans -> scout -> live 3D ambush (shelleater_chief + kobold_warrior) -> arbitrate
    arc_click(page, "sf:travel:loc.bmsf.shelleater_clans_1609", wait_ms=1600)
    arc_click(page, "sf:1609:scout", wait_ms=1100)
    scroll_top(page)
    shot(page, "sf06_1609_shelleater_clans", report)
    arc_click(page, "sf:1609:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "sf06b_1609_shelleater_3d_combat", report)
    withdraw(page)
    arc_click(page, "sf:1609:arbitrate", wait_ms=1200)

    # 8. Slice 2: 1709 Weretiger Monolith -> daylight stone study (1309 link) -> wait for Full Moon -> Full-Moon scene swap!
    arc_click(page, "sf:travel:loc.bmsf.weretiger_monolith_1709", wait_ms=1600)
    arc_click(page, "sf:1709:study_stone", wait_ms=1200)
    scroll_top(page)
    shot(page, "sf07_1709_monolith_daylight", report)

    wait_moon_btn = page.locator('[data-arc-action="sf:1709:wait_moon"]')
    if wait_moon_btn.count() and wait_moon_btn.first.is_visible():
        arc_click(page, "sf:1709:wait_moon", wait_ms=1800)

    # Confirm Full-Moon scene swapped + lunar pill active
    lunar_state = page.locator("[data-sf-lunar]").first.get_attribute("data-sf-lunar")
    scene_src = page.locator('[data-arc-scene-art="southern_frontier"]').first.get_attribute("src") or ""
    report["notes"].append(f"monolith_full_moon_state={lunar_state}")
    report["notes"].append(f"monolith_full_moon_scene={'fullmoon' in scene_src}")
    scroll_top(page)
    shot(page, "sf08_1709_monolith_fullmoon", report)

    # Arm Silvered Moon-Oil (earned at Smuggler Isles) & launch live 3D Full-Moon Weretiger combat!
    silver_btn = page.locator('[data-arc-action="sf:prep:silvered_moon_oil"]')
    if silver_btn.count() and silver_btn.first.is_visible():
        arc_click(page, "sf:prep:silvered_moon_oil", wait_ms=900)
    arc_click(page, "sf:1709:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "sf08b_1709_weretiger_3d_combat", report)
    withdraw(page)

    # Watch all-race Full-Moon rites & broker peaceful Monolith Lore Accord (+3 Shared Viz!)
    arc_click(page, "sf:1709:watch_rites", wait_ms=1200)
    arc_click(page, "sf:1709:accord", wait_ms=1300)

    # 9. K3 Clocks & Map tab (hand-painted parchment Southern Frontier map)
    click_text(page, "K3 Clocks & Map")
    page.wait_for_timeout(800)
    page.evaluate(
        """() => {
            const img = document.querySelector('img[alt*="Southern Frontier and Tave Marshes regional map"]');
            if (img) img.scrollIntoView({ block: 'center' });
        }"""
    )
    page.wait_for_timeout(400)
    shot(page, "sf09_1709_k3_clocks_map", report)

    # 10. K1 Factions & Lore tab + Full browser reload SQLite persistence + 1280x720 desktop check!
    click_text(page, "K1 Factions & Lore")
    page.wait_for_timeout(800)
    scroll_top(page)
    shot(page, "sf10_1709_k1_factions_lore", report)

    page.reload(wait_until="load", timeout=180000)
    page.wait_for_timeout(3500)
    dismiss_continue(page)
    load_btn = page.get_by_role("button", name="Load game")
    if load_btn.count() and load_btn.first.is_visible():
        load_btn.first.click()
        page.wait_for_timeout(1500)
        click_text(page, "Resume expedition")
        page.wait_for_timeout(4000)

    body_text = page.locator("body").inner_text()
    report["notes"].append(f"reloaded_at_monolith={'Weretiger Monolith' in body_text or '1709' in body_text}")
    page.set_viewport_size({"width": 1280, "height": 720})
    page.wait_for_timeout(600)
    scroll_top(page)
    shot(page, "sf11_1709_reload_1280x720", report)

    # 11. Return to 1518 Norbury Castle & seal final Southern Frontier & Swamp Monolith Chronicle!
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(500)
    arc_click(page, "sf:travel:loc.bmsf.norbury_castle_1518", wait_ms=1400)
    arc_click(page, "sf:1518:debrief", wait_ms=1400)
    ending_el = page.locator("[data-sf-ending]")
    report["notes"].append(f"ending_banner_visible={ending_el.count() > 0}")
    scroll_top(page)
    shot(page, "sf12_arc_ending_sealed", report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-port", type=int, default=3096)
    parser.add_argument("--backend-port", type=int, default=8096)
    parser.add_argument("--skip-demos", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "shots": [],
        "console_errors": [],
        "http_errors": [],
        "broken_images": [],
        "overflow_issues": [],
        "notes": [],
    }
    from playwright.sync_api import sync_playwright

    with tempfile.TemporaryDirectory(prefix="southern-frontier-seed-", dir=ROOT / "tmp") as seed:
        seed_dir = Path(seed) / "data"
        seed_campaign(seed_dir)
        with qa.environment(args.frontend_port, args.backend_port, seed_data=seed_dir) as session:
            front = session["frontend"]
            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=True, args=["--use-angle=swiftshader"])
                context = browser.new_context(viewport={"width": 1440, "height": 900})
                page = context.new_page()
                page.set_default_timeout(30000)
                page.on("pageerror", lambda e: report["console_errors"].append(str(e)))
                page.on("console", lambda m: report["console_errors"].append(m.text) if m.type == "error" else None)
                page.on("response", lambda r: report["http_errors"].append(f"{r.status} {r.url}") if r.status >= 400 else None)
                try:
                    run_southern_frontier_journey(page, front, report, skip_demos=args.skip_demos)
                except Exception as exc:
                    report["notes"].append(f"FAILED: {exc!r}")
                    try:
                        shot(page, "zz_failure", report)
                    except Exception:
                        pass
                finally:
                    browser.close()
    (OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if (
        any(n.startswith("FAILED:") for n in report["notes"])
        or report["console_errors"]
        or report["http_errors"]
        or report["broken_images"]
        or report["overflow_issues"]
    ):
        sys.exit(1)


if __name__ == "__main__":
    raise SystemExit(main())
