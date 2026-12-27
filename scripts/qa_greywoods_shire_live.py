"""Live isolated Playwright visual playtest for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9).

Starts disposable QA services via scripts/qa.py (ports 3095/8095; never :3000/:8000,
never live saves), seeds an L7 four-hero Blackmarsh campaign into the disposable
ENGINE_DATA_DIR, then verifies:
  1. All 3 bespoke 4-pose `?check=<kind>` 3D sprite & HUD portrait demos
     (fire_elemental Large 2x2, giant_constrictor_snake Huge 3x3, salamander Large 2x2)
     across default yaw0, 90-deg yaw90, and attack/defend/hit poses.
  2. Full normal-UI Slice 1 & Slice 2 campaign journey:
     - Castle Blackmarsh hub hook -> 0610 Greenton & Sack Market (Ealdorman Paddock, Sheriff Barris, Outfitter)
     - 0409 Strangeholms (Mayor Holbein Redleaf studio, painting commission, live 3D Ooze battle w/ Quicklime Kit, seepage seal)
     - 0608 Ashdown (Councilor Neera Dane, live 3D Huge Constrictor + Venomous Snakes creek ambush, Ranger watch muster)
     - 0610 Mediate Sack Market -> Seal Greywoods & Stardell Passage Warrant (unlocks Slice 2)
     - 0804 Stardell Falls (Twin grey-stone towers & 40-ft Viz waterfall -> King Nilal & Lady Aerindel audience refuting
       Rumor 04 -> live scene swap behind the falls to Rock-Carved Temple of Silvanus -> Zenith Mist-Flask & Holbein
       sketching -> Seal Stardell Viz Pact +3 Shared Viz)
     - 0605 Planar Fire Breach (arm Mist-Flask -> scout -> live 3D 2x Fire Elementals + Salamander combat + yaw90 ->
       seal rift closing Rumor 03 TRUE +2 Shared Viz = 5 total)
     - 0302 Rednut River Snake Dens (survey -> live 3D 2x Huge Constrictor Snakes + Swarms + Griffon -> guide convoy)
     - 0409 Deliver Holbein's Stardell Zenith Sketches (`holbein_painting_status == "delivered"`)
     - K3 Clocks & Map tab (hand-painted Greywoods & Shire parchment map) + K1 Factions & Lore tab (Rumor 03 TRUE, Rumor 04 FALSE)
     - Full browser page.reload() SQLite persistence + 1280x720 desktop layout check
     - 0804 Sealed Greywoods & Halfling Shire Chronicle ending (`166,000 XP`, `5 Shared Viz`).

Every PNG is saved to tmp/visual-checks/greywoods_shire/ and inspected via read_file.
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

OUT = ROOT / "tmp" / "visual-checks" / "greywoods_shire"

BESPOKE_THREE_KINDS = (
    "fire_elemental",
    "giant_constrictor_snake",
    "salamander",
)


def seed_campaign(seed_dir: Path) -> None:
    from tests.test_greywoods_shire_campaign_integration import _make_l7_campaign

    _make_l7_campaign(seed_dir)


def check_layout_and_images(page, label: str, report: dict) -> None:
    stats = page.evaluate(
        """() => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const broken = imgs
                .filter(img => img.complete && img.naturalWidth === 0)
                .map(img => img.getAttribute('src') || img.alt || 'unknown');
            const overflowX = document.documentElement.scrollWidth > window.innerWidth + 2;
            const clippedLedger = Array.from(document.querySelectorAll('[data-gw-site-ledger] span'))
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
    """Verify live 3D sprite & portrait rendering for all 3 bespoke Greywoods & Shire kinds."""
    for kind in BESPOKE_THREE_KINDS:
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


def run_greywoods_shire_journey(page, front: str, report: dict, *, skip_demos: bool = False) -> None:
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

    # 1. Castle Blackmarsh Hub showing Greywoods & Shire hook
    gw_hook = page.locator('[data-arc-action="hub:greywoods_shire:enter"]').first
    gw_hook.wait_for(state="visible", timeout=25000)
    gw_hook.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    shot(page, "gw01_castle_hub", report)

    # 2. Enter Greywoods & Shire -> 0610 Greenton & Sack Market -> brief -> buy & arm Quicklime
    arc_click(page, "hub:greywoods_shire:enter", wait_ms=2200)
    arc_click(page, "gw:0610:brief", wait_ms=1200)
    arc_click(page, "gw:buy:holbein_alkali_lime", wait_ms=900)
    arc_click(page, "gw:buy:grey_ash_ward", wait_ms=900)
    arc_click(page, "gw:prep:holbein_alkali_lime", wait_ms=900)
    scroll_top(page)
    shot(page, "gw02_0610_greenton_sack", report)

    # 3. 0409 Strangeholms -> consult Mayor Holbein -> live 3D Ooze battle -> withdraw -> seal seepage
    arc_click(page, "gw:travel:loc.bmgw.strangeholms_0409", wait_ms=1500)
    arc_click(page, "gw:0409:consult", wait_ms=1200)
    scroll_top(page)
    shot(page, "gw03_0409_strangeholms", report)
    arc_click(page, "gw:0409:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "gw03b_0409_oozes_3d_combat", report)
    withdraw(page)
    arc_click(page, "gw:0409:seal_seepage", wait_ms=1200)

    # 4. 0608 Ashdown -> brief Councilor Neera Dane -> live 3D Huge Constrictor creek ambush -> withdraw -> muster watch
    arc_click(page, "gw:travel:loc.bmgw.ashdown_0608", wait_ms=1500)
    arc_click(page, "gw:0608:brief", wait_ms=1200)
    scroll_top(page)
    shot(page, "gw04_0608_ashdown", report)
    arc_click(page, "gw:0608:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "gw04b_0608_creek_snakes_3d_combat", report)
    withdraw(page)
    arc_click(page, "gw:0608:muster", wait_ms=1200)

    # 5. Return to 0610 Greenton -> mediate Sack Market -> seal Passage Warrant (unlocks Slice 2!)
    arc_click(page, "gw:travel:loc.bmgw.greenton_sack_0610", wait_ms=1400)
    arc_click(page, "gw:0610:mediate", wait_ms=1200)
    arc_click(page, "gw:0610:seal_warrant", wait_ms=1400)

    # 6. Slice 2: 0804 Stardell Falls -> Twin Towers & 40-ft Waterfall -> Audience (refutes Rumor 04)
    arc_click(page, "gw:travel:loc.bmgw.stardell_falls_0804", wait_ms=1600)
    arc_click(page, "gw:0804:audience", wait_ms=1200)
    towers_scene_src = page.locator('[data-arc-scene-art="greywoods_shire"]').first.get_attribute("src") or ""
    scroll_top(page)
    shot(page, "gw05_0804_stardell_falls_towers", report)

    # Descend behind the falls -> Rock-Carved Temple of Silvanus scene swap + Zenith Mist-Flask + Viz Pact!
    arc_click(page, "gw:0804:enter_temple", wait_ms=1400)
    arc_click(page, "gw:0804:zenith_blessing", wait_ms=1200)
    temple_view = page.locator("[data-gw-stardell-view]").first.get_attribute("data-gw-stardell-view")
    temple_scene_src = page.locator('[data-arc-scene-art="greywoods_shire"]').first.get_attribute("src") or ""
    report["notes"].append(f"stardell_temple_view={temple_view}")
    report["notes"].append(f"stardell_scene_swapped={bool(temple_scene_src and temple_scene_src != towers_scene_src)}")
    scroll_top(page)
    shot(page, "gw06_0804_silvanus_temple_behind_falls", report)
    arc_click(page, "gw:0804:viz_pact", wait_ms=1200)
    arc_click(page, "gw:prep:stardell_viz_flask", wait_ms=900)

    # 7. Slice 2: 0605 Planar Fire Breach -> scout -> live 3D 2x Fire Elementals + Salamander w/ Mist-Flask + yaw90 -> seal rift (Rumor 03 TRUE!)
    arc_click(page, "gw:travel:loc.bmgw.planar_fire_breach_0605", wait_ms=1600)
    arc_click(page, "gw:0605:scout", wait_ms=1200)
    scroll_top(page)
    shot(page, "gw07_0605_planar_fire_breach", report)
    arc_click(page, "gw:0605:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "gw07b_0605_fire_breach_3d_combat", report)
    page.keyboard.press("e")
    page.wait_for_timeout(900)
    shot(page, "gw07c_0605_fire_breach_yaw90", report)
    withdraw(page)
    arc_click(page, "gw:0605:sluice", wait_ms=1300)

    # 8. Slice 2: 0302 Rednut River Snake Dens -> survey -> live 3D Huge Constrictor + Swarm + Griffon -> guide convoy
    arc_click(page, "gw:travel:loc.bmgw.rednut_snake_dens_0302", wait_ms=1600)
    arc_click(page, "gw:0302:survey", wait_ms=1200)
    scroll_top(page)
    shot(page, "gw08_0302_rednut_snake_dens", report)
    arc_click(page, "gw:0302:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "gw08b_0302_rednut_snakes_3d_combat", report)
    withdraw(page)
    arc_click(page, "gw:0302:convoy", wait_ms=1300)

    # 9. Deliver Holbein's Stardell Zenith Sketches at 0409 Strangeholms (via Ashdown)
    arc_click(page, "gw:travel:loc.bmgw.ashdown_0608", wait_ms=1300)
    arc_click(page, "gw:travel:loc.bmgw.strangeholms_0409", wait_ms=1300)
    arc_click(page, "gw:0409:deliver_sketches", wait_ms=1200)
    painting_status = page.locator("[data-gw-holbein-painting]").first.get_attribute("data-gw-holbein-painting")
    report["notes"].append(f"holbein_painting_status={painting_status}")

    # 10. K3 Clocks & Map tab + K1 Factions & Lore tab + Reload persistence at 1280x720
    click_text(page, "K3 Clocks & Map")
    page.wait_for_timeout(800)
    page.evaluate(
        """() => {
            const img = document.querySelector('img[alt*="Greywoods, Stardell Falls and Halfling Shire regional map"]');
            if (img) img.scrollIntoView({ block: 'center' });
        }"""
    )
    page.wait_for_timeout(400)
    shot(page, "gw09_k3_clocks_map", report)

    click_text(page, "K1 Factions & Lore")
    page.wait_for_timeout(800)
    scroll_top(page)
    shot(page, "gw10_k1_factions_lore", report)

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
    report["notes"].append(f"reloaded_at_strangeholms={'Strangeholms' in body_text or 'Holbein' in body_text}")
    page.set_viewport_size({"width": 1280, "height": 720})
    page.wait_for_timeout(600)
    scroll_top(page)
    shot(page, "gw11_reload_1280x720", report)

    # 11. Return to 0804 Stardell Falls & seal Greywoods & Halfling Shire Chronicle!
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(500)
    arc_click(page, "gw:travel:loc.bmgw.ashdown_0608", wait_ms=1300)
    arc_click(page, "gw:travel:loc.bmgw.stardell_falls_0804", wait_ms=1400)
    arc_click(page, "gw:0804:debrief", wait_ms=1400)
    ending_el = page.locator("[data-gw-ending]")
    report["notes"].append(f"ending_banner_visible={ending_el.count() > 0}")
    scroll_top(page)
    shot(page, "gw12_arc_ending_sealed", report)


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

    with tempfile.TemporaryDirectory(prefix="greywoods-shire-seed-", dir=ROOT / "tmp") as seed:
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
                    run_greywoods_shire_journey(page, front, report, skip_demos=args.skip_demos)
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
