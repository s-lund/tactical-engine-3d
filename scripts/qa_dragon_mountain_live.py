"""Live isolated Playwright visual playtest for Blackmarsh — Dragon Alliances & the Mountain (L10–12).

Starts disposable QA services via scripts/qa.py (ports 3095/8095; never :3000/:8000,
never live saves), seeds an L10 four-hero Blackmarsh campaign into the disposable
ENGINE_DATA_DIR, then verifies:
  1. All 9 Dragon Mountain `?check=<kind>` sprite demos at four camera
     angles and in each combat pose.
  2. Full normal-UI Slice 1 & Slice 2 campaign journey:
     - Castle Blackmarsh hub hook -> 1506 Ethanfeld Trailhead (outfitter, Fire-Resistance prep, briefing)
     - 1902 Scytheback's Ruined Settlement (survey, silver adits)
     - 2105 Scytheback's Caverns (scout, K3 Clocks & Map tab, live 3D Young Red Dragon combat, pact disruption)
     - 1506 Slice 1 debrief (unlocking Slice 2) -> 1307 Naomi's Island (parley, 1309 Tide-Chart)
     - 1309 Mountain That Fell Slopes (cliff ascent, live 3D Chimera & Flyby Gargoyles combat, Viz harvest)
     - 1309 Wizard's Southwest Isle (Rumor 6 refuted FALSE, K1 Factions & Lore tab, live 3D Wizard &
       Cee-Three combat, full page.reload() SQLite persistence + 1280x720 check, Cee-Three escort accord)
     - 1506 sealed full arc chronicle ending.

Every PNG is saved to tmp/visual-checks/dragon_mountain/ and inspected via read_file.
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

OUT = ROOT / "tmp" / "visual-checks" / "dragon_mountain"

BESPOKE_FOUR_POSE_KINDS = (
    "red_dragon", "gargoyle", "wizard_of_the_isle", "cee_three",
    "wyvern", "chimera", "manticore", "naomi", "dryad",
)


def seed_campaign(seed_dir: Path) -> None:
    from tests.test_dragon_mountain_campaign_integration import _make_l10_campaign

    _make_l10_campaign(seed_dir)


def check_layout_and_images(page, label: str, report: dict) -> None:
    stats = page.evaluate(
        """() => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const broken = imgs
                .filter(img => img.complete && img.naturalWidth === 0)
                .map(img => img.getAttribute('src') || img.alt || 'unknown');
            const overflowX = document.documentElement.scrollWidth > window.innerWidth + 2;
            const clippedLedger = Array.from(document.querySelectorAll('[data-dm-site-ledger] span'))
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
    # Wait for enemy opening Multiattack/Flyby playback (and drain any reactions) before clicking.
    for _ in range(90):
        drain_decisions(page)
        if btn.is_visible() and btn.is_enabled():
            break
        page.wait_for_timeout(1000)
    btn.click(timeout=30000)
    page.wait_for_timeout(3200)


def run_demo_checks(page, front: str, report: dict) -> None:
    """Wait for the requested sheet to load and every visible sprite to mount."""
    def show_pose(kind: str, pose: str) -> None:
        suffix = "" if pose == "idle" else f"&pose={pose}"
        page.goto(f"{front}/?check={kind}&visualQA=1{suffix}", wait_until="load", timeout=180000)
        page.get_by_role("button", name="Continue", exact=True).click()
        page.locator('canvas[data-scene-ready="true"]').wait_for(timeout=60000)
        stem = kind if pose == "idle" else f"{kind}_{pose}"
        sheet = f"/sprites/enemies/{kind}/{stem}_spritesheet_2048x256.png"
        if not page.evaluate(
            "path => performance.getEntriesByType('resource').some(r => r.name.includes(path))",
            sheet,
        ):
            raise AssertionError(f"Missing sprite sheet in {kind} demo: {sheet}")

    for kind in BESPOKE_FOUR_POSE_KINDS:
        show_pose(kind, "idle")
        shot(page, f"demo_{kind}_idle_yaw0", report)
        for yaw, step in ((90, 3), (180, 2), (270, 1)):
            page.keyboard.press("e")
            page.locator(f'canvas[data-yaw="{step}"][data-scene-ready="true"]').wait_for()
            shot(page, f"demo_{kind}_idle_yaw{yaw}", report)

        for pose in ("attack", "defend", "hit"):
            show_pose(kind, pose)
            shot(page, f"demo_{kind}_pose_{pose}", report)


def run_dragon_mountain_journey(page, front: str, report: dict, *, skip_demos: bool = False) -> None:
    # Warm Next dev server on first load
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

    # 1. Castle Blackmarsh Hub showing Dragon Alliances & the Mountain hook
    dm_hook = page.locator('[data-arc-action="hub:dragon_mountain:enter"]').first
    dm_hook.wait_for(state="visible", timeout=25000)
    dm_hook.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    shot(page, "dm01_castle_hub", report)

    # 2. Enter Dragon Mountain -> 1506 Ethanfeld Trailhead -> buy supplies -> arm Fire Resistance -> brief
    arc_click(page, "hub:dragon_mountain:enter", wait_ms=2200)
    arc_click(page, "bmdm:1506:brief", wait_ms=1200)
    arc_click(page, "bmdm:buy:fire_resistance_draught", wait_ms=1000)
    arc_click(page, "bmdm:buy:cliff_piton_kit", wait_ms=1000)
    arc_click(page, "bmdm:prep:fire_res", wait_ms=1000)
    scroll_top(page)
    shot(page, "dm02_1506_ethanfeld", report)

    # 3. Travel to 1902 Scytheback's Ruined Settlement -> survey -> stealth silver mines
    arc_click(page, "bmdm:travel:loc.bmdm.ruined_settlement_1902", wait_ms=1600)
    arc_click(page, "bmdm:1902:survey", wait_ms=1200)
    scroll_top(page)
    shot(page, "dm03_1902_ruins", report)
    arc_click(page, "bmdm:1902:stealth_mines", wait_ms=1200)

    # 4. Travel to 2105 Scytheback's Caverns -> scout -> K3 Clocks & Map tab -> bespoke map & portrait!
    arc_click(page, "bmdm:travel:loc.bmdm.scytheback_caverns_2105", wait_ms=1600)
    arc_click(page, "bmdm:2105:scout", wait_ms=1200)
    click_text(page, "K3 Clocks & Map")
    page.wait_for_timeout(900)
    scroll_top(page)
    shot(page, "dm04_2105_caverns_map", report)

    # 5. Live 3D Tactical Combat: Unmodified SRD 5.2 Young Red Dragon (CR 10) with Fire-Resistance Ward!
    arc_click(page, "bmdm:2105:combat_young", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "dm05_2105_young_red_dragon_3d_combat", report)
    page.keyboard.press("e")
    page.wait_for_timeout(900)
    shot(page, "dm05b_2105_young_red_dragon_yaw90", report)
    withdraw(page)

    # Disrupt Raven pact at 2105 -> return to 1506 -> debrief Slice 1 (unlocks Slice 2!)
    arc_click(page, "bmdm:2105:disrupt_pact", wait_ms=1200)
    arc_click(page, "bmdm:travel:loc.bmdm.ethanfeld_1506", wait_ms=1400)
    arc_click(page, "bmdm:1506:debrief_slice1", wait_ms=1400)

    # 6. Slice 2: 1307 Naomi's Island -> bespoke plate + Naomi & Dryad portraits -> diplomatic parley!
    arc_click(page, "bmdm:travel:loc.bmdm.naomis_island_1307", wait_ms=1600)
    scroll_top(page)
    shot(page, "dm06_1307_naomi", report)
    arc_click(page, "bmdm:1307:parley", wait_ms=1200)

    # 7. 1309 Mountain That Fell Slopes -> Ascend basalt cliff perimeter -> live 3D Chimera & Gargoyles!
    arc_click(page, "bmdm:travel:loc.bmdm.mountain_slopes_1309", wait_ms=1600)
    arc_click(page, "bmdm:1309:ascend", wait_ms=1200)
    scroll_top(page)
    shot(page, "dm07_1309_slopes", report)

    arc_click(page, "bmdm:1309:combat_flyers", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "dm08_1309_flyers_3d_combat", report)
    withdraw(page)
    arc_click(page, "bmdm:1309:stealth_viz", wait_ms=1200)

    # 8. 1309 Wizard's Southwest Isle -> Refute Rumor 6 FALSE -> K1 Factions & Lore tab -> Live 3D Wizard & Cee-Three!
    arc_click(page, "bmdm:travel:loc.bmdm.wizards_isle_1309", wait_ms=1600)
    arc_click(page, "bmdm:1309:test_riddle", wait_ms=1200)
    click_text(page, "K1 Factions & Lore")
    page.wait_for_timeout(800)
    scroll_top(page)
    shot(page, "dm09_1309_wizards_isle_1440", report)

    arc_click(page, "bmdm:1309:combat_defiance", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "dm09b_1309_wizard_cee_three_3d_combat", report)
    withdraw(page)

    # 9. Full browser reload SQLite persistence check + 1280x720 responsive viewport!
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
    report["notes"].append(f"reloaded_at_wizards_isle={'Wizard' in body_text or '1309' in body_text}")
    report["notes"].append(f"rumor6_refuted_persisted={'Refuted FALSE' in body_text}")
    page.set_viewport_size({"width": 1280, "height": 720})
    page.wait_for_timeout(600)
    scroll_top(page)
    shot(page, "dm10_1309_reload_1280x720", report)

    # 10. Accept Cee-Three's peaceful escort accord -> Ethanfeld -> Seal full arc chronicle!
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(500)
    arc_click(page, "bmdm:1309:escort_accord", wait_ms=1600)
    arc_click(page, "bmdm:1506:debrief_arc", wait_ms=1400)
    ending_el = page.locator("[data-dm-ending]")
    report["notes"].append(f"ending_banner_visible={ending_el.count() > 0}")
    scroll_top(page)
    shot(page, "dm11_arc_ending_sealed", report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-port", type=int, default=3095)
    parser.add_argument("--backend-port", type=int, default=8095)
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

    with tempfile.TemporaryDirectory(prefix="dragon-mountain-seed-", dir=ROOT / "tmp") as seed:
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
                    run_dragon_mountain_journey(page, front, report, skip_demos=args.skip_demos)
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
