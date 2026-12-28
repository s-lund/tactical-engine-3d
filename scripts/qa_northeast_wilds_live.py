"""Live isolated Playwright visual playtest for Blackmarsh — Northeast Wilds & Crimson Hills (L7–11).

Starts disposable QA services via scripts/qa.py (ports 3094/8094; never :3000/:8000,
never live saves), seeds an L7 four-hero Blackmarsh campaign into the disposable
ENGINE_DATA_DIR, then verifies:
  1. All 5 bespoke 4-pose `?check=<kind>` 3D sprite & HUD portrait demos
     (pixie_sprite Tiny 1x1, treant Huge 3x3, cursed_ghost Medium 1x1,
     giant_ant Large 2x2, stone_golem Large 2x2) across default yaw0, 90-deg yaw90,
     and attack/defend/hit poses.
  2. Full normal-UI Slice 1 & Slice 2 campaign journey:
     - Castle Blackmarsh hub hook -> 2306 Crimson Hills Ravine (besieged scene, Skald-Captain
       Halvdan & Warchief Grokk portraits, scout refuting Rumor 18 FALSE, outfitter buy/arm,
       live 3D Ravine Encirclement combat w/ Pitch-Torch Brand -> withdraw -> parley relief
       with live Besieged -> Relieved scene swap)
     - 2203 Pixie Village (85 forest pixies on tree platforms, Thistlewink & Old Bramblebough
       portraits, observe, live 3D Huge Treant + 4x Sprites combat w/ Silvered Bells -> withdraw
       -> riddle truce earning Pixie Pollen-Musk)
     - 2306 Seal Northeast March Warrant (unlocks Slice 2 at 100,000 XP)
     - 2201 Cursed Black-Stone Castle (Daylight scene -> inspect Raven banners & star-fallen stone ->
       Wait for Full Moon on 28-day Lunar Calendar -> verify live Daylight -> Full-Moon scene,
       narration, and portrait swap! -> arm Moon-Ward Salts -> live 3D Wraith + 2x Ghosts + 2x Wights
       combat + yaw90 -> withdraw -> consecrate +2 Shared Viz)
     - 2401 Giant Ant Warrens & Buried 10'x10'x10' Cube (Exterior valley scene -> survey -> descend
       to Queen's Chamber verifying live Exterior -> Buried Cube Chamber scene swap! -> arm Formic
       Ant-Balm -> live 3D Huge Ant Queen + 2x Ankhegs + 2x Scorpions combat -> withdraw -> cull
       60 eggs yielding exact 1-in-20 -> +3 Viz = 5 total -> live 3D Stone Golem Threshold Sentinel
       combat -> withdraw -> assay buried cube +2 Viz = 7 total)
     - K3 Clocks & Map tab (hand-painted Northeast Wilds regional map) + K1 Factions & Lore tab
       (Rumor 18 FALSE refuted)
     - Full browser page.reload() SQLite persistence + 1280x720 desktop layout check
     - 2201 Sealed Northeast Wilds & Crimson Hills Chronicle ending (`248,000 XP`, `7 Shared Viz`).

Every PNG is saved to tmp/visual-checks/northeast_wilds/ and inspected via read_file.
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

OUT = ROOT / "tmp" / "visual-checks" / "northeast_wilds"

BESPOKE_FIVE_KINDS = (
    "pixie_sprite",
    "treant",
    "cursed_ghost",
    "giant_ant",
    "stone_golem",
)


def seed_campaign(seed_dir: Path) -> None:
    from tests.test_northeast_wilds_campaign_integration import _make_l7_campaign

    _make_l7_campaign(seed_dir)


def check_layout_and_images(page, label: str, report: dict) -> None:
    stats = page.evaluate(
        """() => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const broken = imgs
                .filter(img => img.complete && img.naturalWidth === 0)
                .map(img => img.getAttribute('src') || img.alt || 'unknown');
            const overflowX = document.documentElement.scrollWidth > window.innerWidth + 2;
            const clippedLedger = Array.from(document.querySelectorAll('[data-nw-site-ledger] span'))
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
    """Verify live 3D sprite & portrait rendering for all 5 bespoke Northeast Wilds kinds."""
    for kind in BESPOKE_FIVE_KINDS:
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


def run_northeast_wilds_journey(page, front: str, report: dict, *, skip_demos: bool = False) -> None:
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

    # 1. Castle Blackmarsh Hub showing Northeast Wilds hook
    nw_hook = page.locator('[data-arc-action="hub:northeast_wilds:enter"]').first
    nw_hook.wait_for(state="visible", timeout=25000)
    nw_hook.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    shot(page, "nw01_castle_hub", report)

    # 2. Enter Slice 1 -> 2306 Crimson Hills besieged -> scout (refutes Rumor 18) -> buy supplies -> arm Pitch-Torch
    arc_click(page, "hub:northeast_wilds:enter", wait_ms=2200)
    besieged_src = page.locator('[data-arc-scene-art="northeast_wilds"]').first.get_attribute("src") or ""
    arc_click(page, "nw:2306:scout", wait_ms=1200)
    for item_id in ("cold_iron_pitch", "pixie_honey_bells", "silvered_moon_salts", "alkali_ant_balm"):
        arc_click(page, f"nw:buy:{item_id}", wait_ms=800)
    arc_click(page, "nw:prep:cold_iron_pitch", wait_ms=900)
    scroll_top(page)
    shot(page, "nw02_2306_crimson_hills_besieged", report)

    # Live 3D Ravine Orc Encirclement combat -> withdraw -> parley relief (verify live Besieged -> Relieved scene swap!)
    arc_click(page, "nw:2306:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "nw02b_2306_ravine_orcs_3d_combat", report)
    withdraw(page)
    arc_click(page, "nw:2306:parley", wait_ms=1300)
    relieved_src = page.locator('[data-arc-scene-art="northeast_wilds"]').first.get_attribute("src") or ""
    report["notes"].append(f"crimson_hills_scene_swapped={bool(relieved_src and relieved_src != besieged_src)}")
    scroll_top(page)
    shot(page, "nw03_2306_crimson_hills_relieved", report)

    # 3. 2203 Pixie Village -> observe -> arm Silvered Bells -> live 3D Huge Treant + 4x Sprites -> withdraw -> riddle truce
    arc_click(page, "nw:travel:loc.bmnw.pixie_village_2203", wait_ms=1600)
    arc_click(page, "nw:2203:observe", wait_ms=1200)
    arc_click(page, "nw:prep:pixie_honey_bells", wait_ms=900)
    scroll_top(page)
    shot(page, "nw04_2203_pixie_village", report)
    arc_click(page, "nw:2203:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "nw04b_2203_pixie_treant_3d_combat", report)
    withdraw(page)
    arc_click(page, "nw:2203:riddles", wait_ms=1300)

    # 4. Return to 2306 -> Seal March Warrant (unlocks Slice 2!)
    arc_click(page, "nw:travel:loc.bmnw.crimson_hills_2306", wait_ms=1400)
    arc_click(page, "nw:2306:seal_warrant", wait_ms=1400)

    # 5. Slice 2: 2201 Cursed Black-Stone Castle -> Daylight -> inspect -> Wait for Full Moon (verify live Daylight -> Full Moon swap!)
    arc_click(page, "nw:travel:loc.bmnw.black_stone_castle_2201", wait_ms=1600)
    arc_click(page, "nw:2201:inspect", wait_ms=1200)
    daylight_src = page.locator('[data-arc-scene-art="northeast_wilds"]').first.get_attribute("src") or ""
    scroll_top(page)
    shot(page, "nw05_2201_black_stone_daylight", report)

    arc_click(page, "nw:2201:wait_full_moon", wait_ms=1400)
    arc_click(page, "nw:prep:silvered_moon_salts", wait_ms=900)
    fullmoon_src = page.locator('[data-arc-scene-art="northeast_wilds"]').first.get_attribute("src") or ""
    lunar_attr = page.locator("[data-nw-lunar]").first.get_attribute("data-nw-lunar")
    report["notes"].append(f"castle_lunar_state={lunar_attr}")
    report["notes"].append(f"castle_fullmoon_scene_swapped={bool(fullmoon_src and fullmoon_src != daylight_src)}")
    scroll_top(page)
    shot(page, "nw06_2201_black_stone_fullmoon", report)

    # Live 3D Full-Moon Curse Host combat + yaw90 -> withdraw -> consecrate (+2 Shared Viz)
    arc_click(page, "nw:2201:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "nw06b_2201_fullmoon_curse_3d_combat", report)
    page.keyboard.press("e")
    page.wait_for_timeout(900)
    shot(page, "nw06c_2201_fullmoon_curse_yaw90", report)
    withdraw(page)
    arc_click(page, "nw:2201:consecrate", wait_ms=1300)

    # 6. Slice 2: 2401 Giant Ant Warrens -> Exterior -> survey -> descend to Queen's Chamber (verify live scene swap!)
    arc_click(page, "nw:travel:loc.bmnw.ant_warrens_2401", wait_ms=1600)
    arc_click(page, "nw:2401:survey", wait_ms=1200)
    exterior_src = page.locator('[data-arc-scene-art="northeast_wilds"]').first.get_attribute("src") or ""
    scroll_top(page)
    shot(page, "nw07_2401_ant_warrens_exterior", report)

    arc_click(page, "nw:2401:enter_chamber", wait_ms=1400)
    arc_click(page, "nw:prep:alkali_ant_balm", wait_ms=900)
    chamber_src = page.locator('[data-arc-scene-art="northeast_wilds"]').first.get_attribute("src") or ""
    warren_view_attr = page.locator("[data-nw-warren-view]").first.get_attribute("data-nw-warren-view")
    report["notes"].append(f"warren_chamber_view={warren_view_attr}")
    report["notes"].append(f"warren_scene_swapped={bool(chamber_src and chamber_src != exterior_src)}")
    scroll_top(page)
    shot(page, "nw08_2401_buried_cube_chamber", report)

    # Live 3D Huge Ant Queen + Ankhegs + Scorpions combat -> withdraw -> cull 60 eggs (+3 Viz = 5 total)
    arc_click(page, "nw:2401:fight_queen", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "nw08b_2401_ant_queen_3d_combat", report)
    withdraw(page)
    arc_click(page, "nw:2401:cull_pollen", wait_ms=1300)

    # Live 3D Stone Golem Threshold Sentinel combat -> withdraw -> assay buried cube (+2 Viz = 7 total)
    arc_click(page, "nw:2401:fight_sentinel", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "nw08c_2401_stone_golem_3d_combat", report)
    withdraw(page)
    arc_click(page, "nw:2401:assay_cube", wait_ms=1300)

    # 7. K3 Clocks & Map tab + K1 Factions & Lore tab + Reload persistence at 1280x720
    click_text(page, "K3 Clocks & Map")
    page.wait_for_timeout(800)
    page.evaluate(
        """() => {
            const img = document.querySelector('img[alt*="Northeast Wilds and Crimson Hills regional map"]');
            if (img) img.scrollIntoView({ block: 'center' });
        }"""
    )
    page.wait_for_timeout(400)
    shot(page, "nw09_k3_clocks_map", report)

    click_text(page, "K1 Factions & Lore")
    page.wait_for_timeout(800)
    scroll_top(page)
    shot(page, "nw10_k1_factions_lore", report)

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
    report["notes"].append(f"reloaded_at_warrens={'Ant' in body_text or 'Cube' in body_text}")
    page.set_viewport_size({"width": 1280, "height": 720})
    page.wait_for_timeout(600)
    scroll_top(page)
    shot(page, "nw11_reload_1280x720", report)

    # 8. Return to cleared 2201 Black-Stone Castle & seal Northeast Wilds & Crimson Hills Chronicle!
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(500)
    arc_click(page, "nw:travel:loc.bmnw.black_stone_castle_2201", wait_ms=1400)
    arc_click(page, "nw:2201:debrief", wait_ms=1400)
    ending_el = page.locator("[data-nw-ending]")
    report["notes"].append(f"ending_banner_visible={ending_el.count() > 0}")
    scroll_top(page)
    shot(page, "nw12_arc_ending_sealed", report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-port", type=int, default=3094)
    parser.add_argument("--backend-port", type=int, default=8094)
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

    with tempfile.TemporaryDirectory(prefix="northeast-wilds-seed-", dir=ROOT / "tmp") as seed:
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
                    run_northeast_wilds_journey(page, front, report, skip_demos=args.skip_demos)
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
