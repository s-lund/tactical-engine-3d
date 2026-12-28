"""Live isolated Playwright visual playtest for Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10).

Starts disposable QA services via scripts/qa.py (ports 3093/8093; never :3000/:8000,
never live saves), seeds an L6 four-hero Blackmarsh campaign into the disposable
ENGINE_DATA_DIR, then verifies:
  1. All 5 bespoke 4-pose `?check=<kind>` 3D sprite & HUD portrait demos
     (honorable_assassin Medium 1x1, flesh_golem Medium 1x1, vault_mimic Medium 1x1,
     vampire_spawn Medium 1x1, clay_golem Large 2x2) across default yaw0, 90-deg yaw90,
     and attack/defend/hit poses.
  2. Full normal-UI Slice 1 & Slice 2 campaign journey:
     - Castle Blackmarsh hub hook -> Merry Legs Banquet Hall (Brenna portrait, sunset floor
       show briefing & alcove whisperers)
     - Temple of Thoth (High Archivist Kestrel portrait, paid library charter, deciphering
       deep-vault tallies, buying Antitoxin Tonic & Solar-Prism Lantern)
     - Emporium of the Strange & Arcane (Thil the Cowled portrait, Bright Empire shutdown
       sigil, buying Alchemical Fire-Flasks & Vault-Anchor Charm, entering Viz Club)
     - Abrams Wharves & Adventurers' Caravan Yard (John Abrams & Matthew Thanes portraits,
       caravan ledger audit & Grey Sea coaster charter)
     - Company of Honorable Men Cellar (Varek Vance & Assassin portraits, `faction.bm.honorable_men`,
       arming Antitoxin Tonic -> live 3D Assassin + Tough Boss + Spies combat -> withdraw ->
       broker civic truce)
     - Outer Grey Sea Isles: Driftwood Isle (recover gold Royal Seal Necklace), Thornbrush
       Island (skirt thorny boar trails), Sandstone Island (infiltrate Sheltered Bay chasms,
       +2 Shared Viz & wax deep-vault key unlocking Slice 2)
     - Return to Temple of Thoth (authenticate Royal Seal -> 80,000 party XP)
     - Deeper Undercastle Slice 2: Construct Gallery (Warden Ilvaren + Flesh Golem + Mimic
       portraits, unseal stair, live 3D Flesh Golem + Mimics + Specters combat -> withdraw ->
       passphrase bind), Sunken Blood-Scriptorium (survey, arm Solar-Prism Lantern -> live 3D
       Vampire Spawn + Shadows combat -> withdraw -> mirror daylight banishment, +2 Viz),
       Sealed Viz Crucible (inspect empty velvet plinth keeping mind-control helmet unconfirmed,
       arm Vault-Anchor Charm + Alchemical Fire-Flasks -> live 3D Large 2x2 Clay Golem + Wraith
       + Vampire Spawn combat + yaw90 -> withdraw -> stabilize shutdown +3 Viz = 7 total)
     - Dossier tabs: Clocks & Map (hand-painted Castle Blackmarsh/Grey Sea/Undercastle map) and
       Factions & Lore (verifying Company of Honorable Men + verified knowledge)
     - Full browser page.reload() SQLite persistence + 1280x720 desktop layout check
     - Seal Governor Tyrilas's Civic Accord (`200,000 XP`, `7 Shared Viz`).

Every PNG is saved to tmp/visual-checks/castle_intrigue/ and inspected via read_file.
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

OUT = ROOT / "tmp" / "visual-checks" / "castle_intrigue"

BESPOKE_FIVE_KINDS = (
    "honorable_assassin",
    "flesh_golem",
    "vault_mimic",
    "vampire_spawn",
    "clay_golem",
)


def seed_campaign(seed_dir: Path) -> None:
    from tests.test_castle_intrigue_campaign_integration import _make_l6_campaign

    _make_l6_campaign(seed_dir)


def check_layout_and_images(page, label: str, report: dict) -> None:
    stats = page.evaluate(
        """() => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const broken = imgs
                .filter(img => img.complete && img.naturalWidth === 0)
                .map(img => img.getAttribute('src') || img.alt || 'unknown');
            const overflowX = document.documentElement.scrollWidth > window.innerWidth + 2;
            const clippedLedger = Array.from(document.querySelectorAll('[data-ci-site-ledger] span'))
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
        page.wait_for_timeout(4500)
    tie = page.get_by_role("button", name="Confirm turn order")
    if tie.count() and tie.first.is_visible():
        tie.first.click()
        page.wait_for_timeout(3500)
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
    """Verify live 3D sprite & portrait rendering for all 5 bespoke Castle Intrigue kinds."""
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


def run_castle_intrigue_journey(page, front: str, report: dict, *, skip_demos: bool = False) -> None:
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

    # 1. Castle Blackmarsh Hub showing Castle Intrigue hook
    ci_hook = page.locator('[data-arc-action="hub:castle_intrigue:enter"]').first
    ci_hook.wait_for(state="visible", timeout=25000)
    ci_hook.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    shot(page, "ci01_castle_hub", report)

    # 2. Merry Legs Banquet Hall (Brenna portrait, sunset floor show & east booth)
    arc_click(page, "hub:castle_intrigue:enter", wait_ms=2200)
    arc_click(page, "ci:merry_legs:brief", wait_ms=1100)
    arc_click(page, "ci:merry_legs:eavesdrop", wait_ms=1100)
    scroll_top(page)
    shot(page, "ci02_merry_legs_hall", report)

    # 3. Temple of Thoth (Kestrel portrait, decipher tally, buy Antitoxin & Sun Lens)
    arc_click(page, "ci:travel:loc.bmci.temple_of_thoth", wait_ms=1300)
    arc_click(page, "ci:thoth:decipher", wait_ms=1100)
    arc_click(page, "ci:buy:antitoxin_tonic", wait_ms=800)
    arc_click(page, "ci:buy:thoth_sun_lens", wait_ms=800)
    scroll_top(page)
    shot(page, "ci03_temple_of_thoth", report)

    # 4. Emporium of the Strange & Arcane (Thil portrait, consult, buy Fire-Flasks & Vault-Anchor, join Viz Club)
    arc_click(page, "ci:travel:loc.bmci.emporium_arcane", wait_ms=1300)
    arc_click(page, "ci:emporium:thil", wait_ms=1100)
    arc_click(page, "ci:buy:alchemist_tinder", wait_ms=800)
    arc_click(page, "ci:buy:vault_anchor_ward", wait_ms=800)
    arc_click(page, "ci:emporium:viz_club", wait_ms=1100)
    scroll_top(page)
    shot(page, "ci04_emporium_arcane", report)

    # 5. Abrams Wharves & Adventurers' Caravan Yard (John Abrams & Matthew Thanes portraits, audit + charter)
    arc_click(page, "ci:travel:loc.bmci.abrams_caravan_quarter", wait_ms=1300)
    arc_click(page, "ci:abrams:audit", wait_ms=1100)
    arc_click(page, "ci:abrams:charter", wait_ms=1100)
    scroll_top(page)
    shot(page, "ci05_abrams_caravan_quarter", report)

    # 6. Company of Honorable Men Cellar (Varek Vance & Assassin portraits, Antitoxin armed, live 3D combat -> withdraw -> truce)
    arc_click(page, "ci:travel:loc.bmci.honorable_men_cellar", wait_ms=1300)
    arc_click(page, "ci:prep:antitoxin_tonic", wait_ms=900)
    scroll_top(page)
    shot(page, "ci06_honorable_men_cellar", report)
    arc_click(page, "ci:cellar:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "ci06b_honorable_men_3d_combat", report)
    withdraw(page)
    arc_click(page, "ci:cellar:parley", wait_ms=1200)

    # 7. Grey Sea Isles: Driftwood Isle -> Thornbrush Island -> Sandstone Island (+2 Viz & key -> Slice 2!)
    arc_click(page, "ci:travel:loc.bmci.abrams_caravan_quarter", wait_ms=1200)
    arc_click(page, "ci:travel:loc.bmci.driftwood_isle", wait_ms=1400)
    arc_click(page, "ci:driftwood:search", wait_ms=1100)
    scroll_top(page)
    shot(page, "ci07_driftwood_isle", report)

    arc_click(page, "ci:travel:loc.bmci.thornbrush_island", wait_ms=1400)
    arc_click(page, "ci:thornbrush:calm", wait_ms=1100)
    scroll_top(page)
    shot(page, "ci08_thornbrush_island", report)

    arc_click(page, "ci:travel:loc.bmci.sandstone_island", wait_ms=1400)
    arc_click(page, "ci:sandstone:infiltrate", wait_ms=1200)
    scroll_top(page)
    shot(page, "ci09_sandstone_island", report)

    # Return to Castle Blackmarsh -> Authenticate Royal Seal at Thoth (80,000 Slice 1 XP)
    arc_click(page, "ci:travel:loc.bmci.abrams_caravan_quarter", wait_ms=1200)
    arc_click(page, "ci:travel:loc.bmci.temple_of_thoth", wait_ms=1200)
    arc_click(page, "ci:thoth:seal", wait_ms=1200)

    # 8. Deeper Undercastle — Construct Gallery (Flesh Golem + Mimics + Specters)
    arc_click(page, "ci:travel:loc.bmci.deep_vault_gallery", wait_ms=1400)
    arc_click(page, "ci:vault:unseal", wait_ms=1200)
    scroll_top(page)
    shot(page, "ci10_deep_vault_gallery", report)
    arc_click(page, "ci:gallery:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "ci10b_construct_gallery_3d_combat", report)
    withdraw(page)
    arc_click(page, "ci:gallery:passphrase", wait_ms=1200)

    # 9. Sunken Blood-Scriptorium (Vampire Spawn + Shadows w/ Solar-Prism Lantern)
    arc_click(page, "ci:travel:loc.bmci.deep_vault_scriptorium", wait_ms=1400)
    arc_click(page, "ci:scriptorium:survey", wait_ms=1100)
    arc_click(page, "ci:prep:thoth_sun_lens", wait_ms=900)
    arc_click(page, "ci:scriptorium:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "ci11b_blood_scriptorium_3d_combat", report)
    withdraw(page)
    arc_click(page, "ci:scriptorium:mirrors", wait_ms=1200)

    # 10. Sealed Viz Crucible (Clay Golem 2x2 + Wraith + Vampire Spawn w/ Vault-Anchor & Fire-Flasks)
    arc_click(page, "ci:travel:loc.bmci.deep_vault_crucible", wait_ms=1400)
    arc_click(page, "ci:crucible:inspect", wait_ms=1100)
    arc_click(page, "ci:prep:vault_anchor_ward", wait_ms=900)
    arc_click(page, "ci:prep:alchemist_tinder", wait_ms=900)
    scroll_top(page)
    shot(page, "ci12_deep_vault_crucible", report)
    arc_click(page, "ci:crucible:fight", wait_ms=5000)
    confirm_combat_start(page)
    shot(page, "ci12b_clay_golem_crucible_3d_combat", report)
    page.keyboard.press("e")
    page.wait_for_timeout(900)
    shot(page, "ci12c_clay_golem_crucible_yaw90", report)
    withdraw(page)
    arc_click(page, "ci:crucible:stabilize", wait_ms=1200)

    # 11. Dossier tabs: Clocks & Map + Factions & Lore + Reload persistence at 1280x720
    click_text(page, "Clocks & Map")
    page.wait_for_timeout(800)
    page.evaluate(
        """() => {
            const img = document.querySelector('img[alt*="Castle Blackmarsh Quarters"]');
            if (img) img.scrollIntoView({ block: 'center' });
        }"""
    )
    page.wait_for_timeout(400)
    shot(page, "ci13_clocks_and_map", report)

    click_text(page, "Factions & Lore")
    page.wait_for_timeout(800)
    scroll_top(page)
    shot(page, "ci14_factions_and_lore", report)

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
    report["notes"].append(f"reloaded_at_crucible={'Crucible' in body_text}")
    page.set_viewport_size({"width": 1280, "height": 720})
    page.wait_for_timeout(600)
    scroll_top(page)
    shot(page, "ci15_reload_1280x720", report)

    # 12. Seal Governor Tyrilas's Civic Accord (`200,000 XP`, `7 Shared Viz`)
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(500)
    arc_click(page, "ci:accord:council_and_thoth", wait_ms=1400)
    ending_el = page.locator("[data-ci-ending]")
    report["notes"].append(f"ending_banner_visible={ending_el.count() > 0}")
    scroll_top(page)
    shot(page, "ci16_civic_accord_ending", report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-port", type=int, default=3093)
    parser.add_argument("--backend-port", type=int, default=8093)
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

    with tempfile.TemporaryDirectory(prefix="castle-intrigue-seed-", dir=ROOT / "tmp") as seed:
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
                    run_castle_intrigue_journey(page, front, report, skip_demos=args.skip_demos)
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
