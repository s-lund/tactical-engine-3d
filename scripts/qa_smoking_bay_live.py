"""Live isolated Playwright visual playtest for Blackmarsh — Smoking Bay Exploration & Viz (L8–12).

Starts disposable QA services via scripts/qa.py (ports 3097/8097; never :3000/:8000,
never live saves), seeds an L8 four-hero Blackmarsh campaign into the disposable
ENGINE_DATA_DIR, then drives the real browser UI across Slice 1 & Slice 2:
  - Castle Blackmarsh hub hook -> Smoking Bay 0913 Harbor & Viz Club
  - 1107 King Neptar's Funeral -> pledge vengeance (+3 Viz & 24-hr Water Breathing)
  - 0909 Maelstrom -> live 3D Underwater Tactical Combat (underwater badge + R3F canvas + withdraw)
  - 2114 Mermaid Isle -> Wait for Full Moon -> Full Moon 4d6 Viz harvest & pilgrimage
  - 2410 Six Submerged Viz Pillars infusion -> 2416 Azure King's Grottos treaty
  - 1914 Sleeping Dragon Turtle stealth Viz harvest -> reload persistence -> 1280x720 check

Every PNG is saved to tmp/visual-checks/smoking_bay/ and inspected via read_file.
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

import qa  # noqa: E402

OUT = ROOT / "tmp" / "visual-checks" / "smoking_bay"


def seed_campaign(seed_dir: Path) -> None:
    from tests.test_smoking_bay_campaign_integration import _create_l8_campaign

    _create_l8_campaign(seed_dir)


def check_layout_and_images(page, label: str, report: dict) -> None:
    stats = page.evaluate(
        """() => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const broken = imgs
                .filter(img => img.complete && img.naturalWidth === 0)
                .map(img => img.getAttribute('src') || img.alt || 'unknown');
            const overflowX = document.documentElement.scrollWidth > window.innerWidth + 2;
            return {
                img_count: imgs.length,
                broken,
                overflowX,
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
        page.wait_for_timeout(1500)


def withdraw(page) -> None:
    drain_decisions(page)
    btn = page.locator('[data-arc-retreat="withdraw"]').first
    btn.wait_for(state="visible", timeout=30000)
    btn.click()
    page.wait_for_timeout(3500)


def run_water_elemental_check_bc(page, front: str, report: dict) -> None:
    """Asset-creation Check B/C: live ?check=water_elemental across 4 yaws + attack/defend/hit + HUD portrait."""
    page.goto(f"{front}/?check=water_elemental", wait_until="load", timeout=180000)
    page.wait_for_timeout(1500)
    cont = page.get_by_role("button", name="Continue")
    if cont.count():
        cont.first.click()
    page.wait_for_timeout(4500)
    we_portraits = page.locator('img[src*="water_elemental_portrait"]').count()
    report["notes"].append(f"checkB_water_elemental_portrait_count={we_portraits}")
    for yaw in range(4):
        shot(page, f"we_checkB_idle_yaw{yaw}", report)
        if yaw < 3:
            page.keyboard.press("e")
            page.wait_for_timeout(900)
    for pose in ("attack", "defend", "hit"):
        page.goto(f"{front}/?check=water_elemental&pose={pose}", wait_until="load", timeout=180000)
        page.wait_for_timeout(1500)
        cont = page.get_by_role("button", name="Continue")
        if cont.count():
            cont.first.click()
        page.wait_for_timeout(4000)
        shot(page, f"we_checkB_pose_{pose}", report)


def run_dragon_turtle_check_bc(page, front: str, report: dict) -> None:
    """Asset-creation Check B/C: live ?check=dragon_turtle across 4 yaws + attack/defend/hit."""
    page.goto(f"{front}/?check=dragon_turtle", wait_until="load", timeout=180000)
    page.wait_for_timeout(1500)
    cont = page.get_by_role("button", name="Continue")
    if cont.count():
        cont.first.click()
    page.wait_for_timeout(4500)
    for yaw in range(4):
        shot(page, f"dt_checkB_idle_yaw{yaw}", report)
        if yaw < 3:
            page.keyboard.press("e")
            page.wait_for_timeout(900)
    for pose in ("attack", "defend", "hit"):
        page.goto(f"{front}/?check=dragon_turtle&pose={pose}", wait_until="load", timeout=180000)
        page.wait_for_timeout(1500)
        cont = page.get_by_role("button", name="Continue")
        if cont.count():
            cont.first.click()
        page.wait_for_timeout(4000)
        shot(page, f"dt_checkB_pose_{pose}", report)


def run_smoking_bay_journey(page, front: str, report: dict) -> None:
    # Next dev compiles on first request; warm cleanly.
    page.goto(front, wait_until="domcontentloaded", timeout=240000)
    page.wait_for_timeout(3000)
    run_dragon_turtle_check_bc(page, front, report)
    page.goto(front, wait_until="load", timeout=180000)
    page.wait_for_timeout(2000)

    cont = page.get_by_role("button", name="Continue")
    if cont.count():
        cont.first.click()
        page.wait_for_timeout(2000)

    click_text(page, "Load game")
    page.wait_for_timeout(1500)
    click_text(page, "Resume expedition")
    page.wait_for_timeout(5000)

    # 1. Castle Blackmarsh Hub showing Smoking Bay hook
    sb_hook = page.locator('[data-arc-action="hub:smoking_bay:enter"]').first
    sb_hook.wait_for(state="visible", timeout=25000)
    sb_hook.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    shot(page, "sb01_castle_hub", report)

    # 2. Enter Smoking Bay -> 0913 Harbor & Viz Club
    arc_click(page, "hub:smoking_bay:enter", wait_ms=2500)
    scroll_top(page)
    page.wait_for_timeout(400)
    shot(page, "sb02_harbor_0913", report)

    # 3. Sail to 1107 King Neptar's Funeral & pledge vengeance (+3 Viz, 24-hr Water Breathing)
    arc_click(page, "sb:travel:loc.bmsb.neptar_grotto", wait_ms=1800)
    arc_click(page, "sb:1107:pledge", wait_ms=1800)
    scroll_top(page)
    page.wait_for_timeout(400)
    shot(page, "sb03_1107_neptar_funeral", report)

    # 4. Sail to 0909 Maelstrom -> inspect bespoke 0909 plate + water_elemental portrait -> launch LIVE 3D UNDERWATER COMBAT
    arc_click(page, "sb:travel:loc.bmsb.maelstrom_0909", wait_ms=1800)
    scroll_top(page)
    page.wait_for_timeout(400)
    shot(page, "sb03b_0909_maelstrom_plate", report)
    arc_click(page, "sb:0909:fight", wait_ms=5500)
    confirm = page.get_by_role("button", name="Confirm formation")
    if confirm.count():
        confirm.first.click()
        page.wait_for_timeout(6000)
    drain_decisions(page)
    page.wait_for_timeout(2500)

    # Verify underwater HUD badge is visibly rendered in live 3D combat!
    uw_badge = page.locator("text=Underwater Combat (50 ft)")
    report["notes"].append(f"underwater_badge_visible={uw_badge.count() > 0}")
    shot(page, "sb04_0909_underwater_3d_combat", report)

    # Rotate camera 90° and withdraw cleanly back to Smoking Bay workspace
    page.keyboard.press("e")
    page.wait_for_timeout(900)
    withdraw(page)

    # 5. Sail 0909 -> 1112 Imperial Fleet (bespoke 1112 plate + stealth salvage!) -> 0913 Harbor (unlock Slice 2) -> 2114 Mermaid Isle -> Full Moon!
    arc_click(page, "sb:travel:loc.bmsb.imperial_fleet_1112", wait_ms=1500)
    scroll_top(page)
    page.wait_for_timeout(400)
    shot(page, "sb04b_1112_imperial_fleet_plate", report)
    arc_click(page, "sb:1112:stealth", wait_ms=1500)
    arc_click(page, "sb:travel:loc.bmsb.harbor_viz_club", wait_ms=1500)
    arc_click(page, "sb:unlock_slice2", wait_ms=1500)
    arc_click(page, "sb:travel:loc.bmsb.mermaid_isle_2114", wait_ms=1500)
    wait_moon = page.locator('[data-arc-action="sb:2114:wait_moon"]')
    if wait_moon.count() and wait_moon.first.is_visible():
        arc_click(page, "sb:2114:wait_moon", wait_ms=1500)
    arc_click(page, "sb:2114:escort", wait_ms=1800)
    scroll_top(page)
    page.wait_for_timeout(400)
    shot(page, "sb05_2114_full_moon_viz", report)

    # 6. Sail to 2410 Six Submerged Viz Pillars -> bespoke 2410 plate + Infuse -> Sail to 2416 Azure Grottos -> bespoke 2416 plate + Treaty!
    arc_click(page, "sb:travel:loc.bmsb.viz_pillars_2410", wait_ms=1500)
    scroll_top(page)
    page.wait_for_timeout(400)
    shot(page, "sb05b_2410_viz_pillars_plate", report)
    arc_click(page, "sb:2410:infuse2", wait_ms=1500)
    arc_click(page, "sb:travel:loc.bmsb.azure_grottos_2416", wait_ms=1500)
    arc_click(page, "sb:2416:treaty", wait_ms=1800)
    scroll_top(page)
    page.wait_for_timeout(400)
    shot(page, "sb06_2416_azure_court_treaty", report)

    # 6b. Sail 2416 -> 2714 Crystalline Skeleton (verify bespoke crystalline_skeleton portrait!) -> 2416 -> 1914 Dragon Turtle
    arc_click(page, "sb:travel:loc.bmsb.crystalline_2714", wait_ms=1500)
    scroll_top(page)
    shot(page, "sb06b_2714_crystalline_portrait", report)
    arc_click(page, "sb:travel:loc.bmsb.azure_grottos_2416", wait_ms=1500)

    # 7. Sail to 1914 Sleeping Dragon Turtle -> Launch live 3D CR 17 Dragon Turtle combat (verify bespoke sprite & portrait!) -> Withdraw -> Harvest Barnacle-Crystal Viz -> Reload!
    arc_click(page, "sb:travel:loc.bmsb.dragon_turtle_1914", wait_ms=1500)
    arc_click(page, "sb:1914:fight", wait_ms=5500)
    confirm_dt = page.get_by_role("button", name="Confirm formation")
    if confirm_dt.count():
        confirm_dt.first.click()
        page.wait_for_timeout(6000)
    drain_decisions(page)
    page.wait_for_timeout(2000)
    shot(page, "sb06c_1914_dragon_turtle_3d_combat", report)
    withdraw(page)
    arc_click(page, "sb:1914:stealth", wait_ms=1800)

    # Reload the browser page completely to verify durable persistence!
    page.reload(wait_until="load", timeout=180000)
    page.wait_for_timeout(4000)
    # After reload, check if we are directly in Smoking Bay or on title menu
    cont2 = page.get_by_role("button", name="Continue")
    if cont2.count():
        cont2.first.click()
        page.wait_for_timeout(1500)
    load_btn = page.get_by_role("button", name="Load game")
    if load_btn.count():
        load_btn.first.click()
        page.wait_for_timeout(1500)
        click_text(page, "Resume expedition")
        page.wait_for_timeout(4500)

    body_text = page.locator("body").inner_text()
    report["notes"].append(f"reloaded_at_1914={'1914' in body_text or 'Dragon Turtle' in body_text}")
    page.set_viewport_size({"width": 1280, "height": 720})
    page.wait_for_timeout(600)
    scroll_top(page)
    page.wait_for_timeout(400)
    shot(page, "sb07_1914_dragon_turtle_1280x720", report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-port", type=int, default=3097)
    parser.add_argument("--backend-port", type=int, default=8097)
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

    with tempfile.TemporaryDirectory(prefix="smoking-bay-seed-", dir=ROOT / "tmp") as seed:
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
                    run_smoking_bay_journey(page, front, report)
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
    if any(n.startswith("FAILED:") for n in report["notes"]) or report["console_errors"] or report["http_errors"] or report["broken_images"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
