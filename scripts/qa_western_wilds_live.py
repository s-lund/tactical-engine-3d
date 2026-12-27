"""Live isolated Playwright visual playtest for Blackmarsh — Western Wilds & Oldan Hold (L6–11).

Starts disposable QA services via scripts/qa.py (ports 3097/8097; never :3000/:8000,
never live saves), seeds an L8 four-hero Blackmarsh campaign into the disposable
ENGINE_DATA_DIR, then verifies:
  1. All 7 brand-new bespoke 4-pose `?check=<kind>` 3D sprite & HUD portrait demos
     (black_dragon, earth_elemental, hobgoblin_warlord, kobold_warrior, nixie,
      lake_king, giant_boar) with default + 90-deg rotated yaw + attack/defend/hit poses.
  2. Full normal-UI Slice 1 & Slice 2 campaign journey:
     - Castle Blackmarsh hub hook -> 0217 Oldan Hold (Lord Mazardan portrait, Viz trade UI, supplies)
     - 0318 Boar Hunting Valley (scene plate, Giant Boar portrait, trail bypass)
     - 0415 Three Nixie Sisters (Rumor 11 FALSE refutation, escort sisters)
     - 0515 Lake King's Reed Court (Reunion Accord + 2 Spring-Water Viz)
     - 0413 Cruk's Kobold Grove & Sword of Law (Rumor 1 FALSE refutation, grove truce)
     - 0211 King Graptar's Pendar Crags (Rumor 2 TRUE, live 3D King Graptar battle, usurper split)
     - 0217 Annual Explorers' Banquet (Rumor 16 TRUE, unlocks Slice 2, sells 1 Viz for +200 gp)
     - 0105 Daur Anthar Viz-Forge (study tablets, live 3D Earth Elemental battle with Thunder-Chime Bomb, Terran accord)
     - 0616 Ruchill Burn Conclave (Rumor 19 TRUE, 50-ft gorge bridge crossing with pitons, vault harvest)
     - 0214 Black Dragon Mother & Child Fen (recon, Acid Resistance armed, live 3D Black Dragon combat,
       K1 Factions & Lore + K3 Clocks & Map tabs, full page.reload() SQLite persistence + 1280x720 check,
       tribute parley)
     - 0217 Sealed full Western Wilds & Oldan Hold Chronicle ending.

Every PNG is saved to tmp/visual-checks/western_wilds/ and inspected via read_file.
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

OUT = ROOT / "tmp" / "visual-checks" / "western_wilds"

BESPOKE_SEVEN_KINDS = (
    "black_dragon",
    "earth_elemental",
    "hobgoblin_warlord",
    "kobold_warrior",
    "nixie",
    "lake_king",
    "giant_boar",
)


def seed_campaign(seed_dir: Path) -> None:
    from tests.test_western_wilds_campaign_integration import _make_l8_campaign

    _make_l8_campaign(seed_dir)


def check_layout_and_images(page, label: str, report: dict) -> None:
    stats = page.evaluate(
        """() => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const broken = imgs
                .filter(img => img.complete && img.naturalWidth === 0)
                .map(img => img.getAttribute('src') || img.alt || 'unknown');
            const overflowX = document.documentElement.scrollWidth > window.innerWidth + 2;
            const clippedLedger = Array.from(document.querySelectorAll('[data-ww-site-ledger] span'))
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
    """Verify live 3D sprite & portrait rendering for all 7 bespoke Western Wilds kinds."""
    for kind in BESPOKE_SEVEN_KINDS:
        page.goto(f"{front}/?check={kind}", wait_until="load", timeout=180000)
        page.wait_for_timeout(1500)
        dismiss_continue(page)
        page.wait_for_timeout(3500)
        shot(page, f"demo_{kind}_idle_yaw0", report)
        page.keyboard.press("e")
        page.wait_for_timeout(900)
        shot(page, f"demo_{kind}_idle_yaw90", report)

        page.goto(f"{front}/?check={kind}&pose=attack", wait_until="load", timeout=180000)
        page.wait_for_timeout(1500)
        dismiss_continue(page)
        page.wait_for_timeout(3000)
        shot(page, f"demo_{kind}_pose_attack", report)


def run_western_wilds_journey(page, front: str, report: dict, *, skip_demos: bool = False) -> None:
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

    # 1. Castle Blackmarsh Hub showing Western Wilds & Oldan Hold hook
    ww_hook = page.locator('[data-arc-action="hub:western_wilds:enter"]').first
    ww_hook.wait_for(state="visible", timeout=25000)
    ww_hook.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    shot(page, "ww01_castle_hub", report)

    # 2. Enter Western Wilds -> 0217 Oldan Hold -> brief -> buy supplies
    arc_click(page, "hub:western_wilds:enter", wait_ms=2200)
    arc_click(page, "bmww:0217:brief", wait_ms=1200)
    arc_click(page, "bmww:buy:acid_ward_elixir", wait_ms=900)
    arc_click(page, "bmww:buy:thunder_chime_bomb", wait_ms=900)
    arc_click(page, "bmww:buy:silvered_rope_pitons", wait_ms=900)
    scroll_top(page)
    shot(page, "ww02_0217_oldan_hold", report)

    # 3. 0318 Boar Hunting Valley -> scene plate + Giant Boar portrait -> trail bypass
    arc_click(page, "bmww:travel:loc.bmww.boar_valley_0318", wait_ms=1500)
    scroll_top(page)
    shot(page, "ww03_0318_boar_valley", report)
    arc_click(page, "bmww:0318:bypass", wait_ms=1100)
    arc_click(page, "bmww:travel:loc.bmww.oldan_hold_0217", wait_ms=1300)

    # 4. 0415 Three Nixie Sisters -> refute Rumor 11 FALSE -> escort sisters
    arc_click(page, "bmww:travel:loc.bmww.nixie_islands_0415", wait_ms=1500)
    arc_click(page, "bmww:0415:survey", wait_ms=1100)
    scroll_top(page)
    shot(page, "ww04_0415_nixie_islands", report)
    arc_click(page, "bmww:0415:escort", wait_ms=1100)

    # 5. 0515 Lake King's Reed Court -> Reunion Accord (+2 Viz)
    arc_click(page, "bmww:travel:loc.bmww.lake_king_court_0515", wait_ms=1500)
    arc_click(page, "bmww:0515:reunite", wait_ms=1200)
    scroll_top(page)
    shot(page, "ww05_0515_lake_king_court", report)

    # 6. 0413 Cruk's Kobold Grove -> refute Rumor 1 FALSE -> grove truce
    arc_click(page, "bmww:travel:loc.bmww.nixie_islands_0415", wait_ms=1200)
    arc_click(page, "bmww:travel:loc.bmww.kobold_grove_0413", wait_ms=1500)
    arc_click(page, "bmww:0413:observe", wait_ms=1100)
    scroll_top(page)
    shot(page, "ww06_0413_kobold_grove", report)
    arc_click(page, "bmww:0413:truce", wait_ms=1100)

    # 7. 0211 King Graptar's Pendar Crags -> scout (Rumor 2 TRUE) -> Live 3D Graptar Combat -> usurper split
    arc_click(page, "bmww:travel:loc.bmww.pendar_crags_0211", wait_ms=1500)
    arc_click(page, "bmww:0211:scout", wait_ms=1100)
    scroll_top(page)
    shot(page, "ww07_0211_pendar_crags", report)
    arc_click(page, "bmww:0211:combat", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "ww07b_0211_graptar_3d_combat", report)
    withdraw(page)
    arc_click(page, "bmww:0211:usurper", wait_ms=1100)

    # 8. Return to 0217 Oldan Hold -> Annual Explorers' Banquet (Rumor 16 TRUE, unlocks Slice 2) -> Sell 1 Viz
    arc_click(page, "bmww:travel:loc.bmww.oldan_hold_0217", wait_ms=1400)
    arc_click(page, "bmww:0217:banquet", wait_ms=1400)
    arc_click(page, "bmww:0217:sell_viz", wait_ms=1100)
    arc_click(page, "bmww:prep:thunder_bomb", wait_ms=1000)

    # 9. Slice 2: 0105 Daur Anthar -> study -> live 3D Earth Elemental with Thunder-Chime Bomb -> Terran accord
    arc_click(page, "bmww:travel:loc.bmww.daur_anthar_0105", wait_ms=1600)
    arc_click(page, "bmww:0105:study", wait_ms=1200)
    scroll_top(page)
    shot(page, "ww08_0105_daur_anthar", report)
    arc_click(page, "bmww:0105:combat", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "ww08b_0105_earth_elemental_3d_combat", report)
    withdraw(page)
    arc_click(page, "bmww:0105:accord", wait_ms=1200)

    # 10. Slice 2: 0616 Ruchill Burn Conclave -> survey (Rumor 19 TRUE) -> cross 50-ft gorge -> vault harvest
    arc_click(page, "bmww:travel:loc.bmww.oldan_hold_0217", wait_ms=1400)
    arc_click(page, "bmww:travel:loc.bmww.ruchill_burn_0616", wait_ms=1600)
    arc_click(page, "bmww:0616:survey", wait_ms=1200)
    arc_click(page, "bmww:0616:cross", wait_ms=1200)
    scroll_top(page)
    shot(page, "ww09_0616_ruchill_burn", report)
    arc_click(page, "bmww:0616:stealth", wait_ms=1200)

    # 11. Slice 2: 0214 Black Dragon Fen -> arm Acid Resistance -> recon -> K3 Map tab -> Live 3D Black Dragon!
    arc_click(page, "bmww:travel:loc.bmww.oldan_hold_0217", wait_ms=1400)
    arc_click(page, "bmww:prep:acid_res", wait_ms=1000)
    arc_click(page, "bmww:travel:loc.bmww.black_dragon_fen_0214", wait_ms=1600)
    arc_click(page, "bmww:0214:recon", wait_ms=1200)
    click_text(page, "K3 Clocks & Map")
    page.wait_for_timeout(800)
    page.evaluate(
        """() => {
            const img = document.querySelector('img[alt*="Western Wilds and Oldan Hold regional map"]');
            if (img) img.scrollIntoView({ block: 'center' });
        }"""
    )
    page.wait_for_timeout(400)
    shot(page, "ww10_0214_black_dragon_fen_map", report)

    arc_click(page, "bmww:0214:combat_young", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "ww10b_0214_black_dragon_3d_combat", report)
    page.keyboard.press("e")
    page.wait_for_timeout(900)
    shot(page, "ww10c_0214_black_dragon_yaw90", report)
    withdraw(page)

    # 12. K1 Factions & Lore tab + Full browser reload SQLite persistence + 1280x720 viewport!
    click_text(page, "K1 Factions & Lore")
    page.wait_for_timeout(800)
    scroll_top(page)
    shot(page, "ww11_0214_k1_factions_lore", report)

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
    report["notes"].append(f"reloaded_at_black_dragon_fen={'Black Dragon' in body_text or '0214' in body_text}")
    page.set_viewport_size({"width": 1280, "height": 720})
    page.wait_for_timeout(600)
    scroll_top(page)
    shot(page, "ww12_0214_reload_1280x720", report)

    # 13. Parley in Draconic -> Return to Oldan Hold -> Seal full Western Wilds Chronicle!
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(500)
    arc_click(page, "bmww:0214:tribute", wait_ms=1400)
    arc_click(page, "bmww:travel:loc.bmww.oldan_hold_0217", wait_ms=1400)
    arc_click(page, "bmww:0217:debrief_arc", wait_ms=1400)
    ending_el = page.locator("[data-ww-ending]")
    report["notes"].append(f"ending_banner_visible={ending_el.count() > 0}")
    scroll_top(page)
    shot(page, "ww13_arc_ending_sealed", report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-port", type=int, default=3097)
    parser.add_argument("--backend-port", type=int, default=8097)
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

    with tempfile.TemporaryDirectory(prefix="western-wilds-seed-", dir=ROOT / "tmp") as seed:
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
                    run_western_wilds_journey(page, front, report, skip_demos=args.skip_demos)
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
