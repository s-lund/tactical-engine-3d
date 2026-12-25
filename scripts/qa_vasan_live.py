"""Live isolated Playwright QA for Blackmarsh Vasan (giant_crab Check B/C + campaign UI journey).

Starts disposable QA services via scripts/qa.py (never :3000/:8000, never live saves),
seeds an L6 four-hero Blackmarsh campaign into the disposable ENGINE_DATA_DIR, then
drives the normal campaign UI by clicking buttons. Every screenshot is written to
tmp/visual-checks/vasan/ and must be read by the operator.

Usage: uv run --project engine-backend --locked python scripts/qa_vasan_live.py [--stage all|check|journey]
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

OUT = ROOT / "tmp" / "visual-checks" / "vasan"


def seed_campaign(seed_dir: Path) -> None:
    from tests.test_raven_integrated_api_and_combat import _make_l6_campaign

    _make_l6_campaign(seed_dir)


def shot(page, name: str, report: dict) -> None:
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path))
    report["shots"].append(str(path))
    print("shot", path, flush=True)


def click_text(page, text: str, *, exact: bool = False, timeout: int = 20000) -> None:
    page.get_by_role("button", name=text, exact=exact).first.click(timeout=timeout)


def arc_click(page, action_id: str, *, wait_ms: int = 800) -> None:
    loc = page.locator(f'[data-arc-action="{action_id}"]').first
    loc.wait_for(state="visible", timeout=20000)
    with page.expect_response(
        lambda r: "/campaigns/" in r.url and r.url.endswith("/intent") and r.request.method == "POST",
        timeout=30000,
    ):
        loc.click()
    page.wait_for_timeout(wait_ms)


def warm(page, front: str) -> None:
    """Next dev compiles on first request; allow a long first navigation."""
    page.goto(front, wait_until="domcontentloaded", timeout=240000)
    page.wait_for_timeout(3000)


def drain_decisions(page) -> None:
    """Skip reaction/initiative prompts (e.g. Alert: Initiative Swap) so arena controls are clickable."""
    for _ in range(6):
        dlg = page.locator('dialog[open][aria-labelledby="combat-decision-title"]')
        if not dlg.count():
            return
        skip = dlg.get_by_role("button", name="Skip")
        if skip.count() and skip.first.is_enabled():
            skip.first.click()
        page.wait_for_timeout(2500)


def withdraw(page) -> None:
    drain_decisions(page)
    btn = page.locator('[data-arc-retreat="withdraw"]').first
    btn.wait_for(state="visible", timeout=30000)
    btn.click()
    page.wait_for_timeout(4000)


def show_just_now(page) -> None:
    note = page.locator('section[aria-label="Just now"]').first
    if note.count():
        note.scroll_into_view_if_needed()
        page.wait_for_timeout(400)


def stage_check(page, front: str, report: dict, kinds: list[str]) -> None:
    warm(page, front)
    for kind in kinds:
        for pose in ("idle", "attack", "defend", "hit"):
            url = f"{front}/?check={kind}" + ("" if pose == "idle" else f"&pose={pose}")
            page.goto(url, wait_until="load", timeout=180000)
            page.wait_for_timeout(1500)
            cont = page.get_by_role("button", name="Continue")
            if cont.count():
                cont.first.click()
            page.wait_for_timeout(4500)
            for yaw in range(4):
                shot(page, f"checkB_{kind}_{pose}_yaw{yaw}", report)
                if yaw < 3:
                    page.keyboard.press("e")
                    page.wait_for_timeout(800)


def stage_journey(page, front: str, report: dict) -> None:
    warm(page, front)
    page.goto(front, wait_until="load", timeout=180000)
    page.wait_for_timeout(2000)
    cont = page.get_by_role("button", name="Continue")
    if cont.count():
        cont.first.click()
        page.wait_for_timeout(2000)
    shot(page, "j00_menu", report)
    click_text(page, "Load game")
    page.wait_for_timeout(1500)
    click_text(page, "Resume expedition")
    page.wait_for_timeout(5000)
    shot(page, "j01_castle_hub", report)
    hook = page.locator('[data-arc-action="hub:vasan:enter"]').first
    if not hook.count():
        # Hub hooks may live behind the regional arcs launcher on some layouts.
        report["notes"].append("hub:vasan:enter not visible on first screen")
    arc_click(page, "hub:vasan:enter", wait_ms=3000)
    shot(page, "j02_ysby_arrival", report)
    arc_click(page, "vs:bjarni", wait_ms=2500)
    shot(page, "j03_bjarni_rumor8", report)
    arc_click(page, "vs_travel:leg.bmv.2411_to_2706", wait_ms=2500)
    shot(page, "j04_crab_shoals", report)
    arc_click(page, "vs:combat:encounter.bmv.crab_shoals", wait_ms=6000)
    shot(page, "j05_crab_battle_deploy", report)
    confirm = page.get_by_role("button", name="Confirm formation")
    if confirm.count():
        confirm.first.click()
        page.wait_for_timeout(7000)
    shot(page, "j06_crab_battle", report)
    drain_decisions(page)
    page.wait_for_timeout(6000)
    shot(page, "j06_crab_battle_initiative", report)
    crab_portrait = page.locator('img[src*="giant_crab_portrait"]')
    report["notes"].append(f"giant_crab portraits in arena DOM: {crab_portrait.count()}")
    for yaw in range(3):
        page.keyboard.press("e")
        page.wait_for_timeout(900)
        shot(page, f"j06_crab_battle_yaw{yaw + 1}", report)
    withdraw(page)
    shot(page, "j07_after_withdraw", report)
    arc_click(page, "vs:crab_sport", wait_ms=2500)
    shot(page, "j08_crab_sport", report)
    arc_click(page, "vs_travel:leg.bmv.2706_to_2411", wait_ms=2500)
    arc_click(page, "vs_travel:leg.bmv.2411_to_2707", wait_ms=2500)
    shot(page, "j09_kostbera_hut", report)
    arc_click(page, "vs:omen:red_tide_1406", wait_ms=2500)
    shot(page, "j10_kostbera_omen", report)
    page.get_by_role("button", name="K3 Clocks & Chart").first.click()
    page.wait_for_timeout(800)
    shot(page, "j11_clocks_tab", report)
    arc_click(page, "vs_travel:leg.bmv.2707_to_2411", wait_ms=2500)
    arc_click(page, "vs_travel:leg.bmv.2411_to_1515", wait_ms=800)
    arc_click(page, "vs:tavis", wait_ms=800)
    shot(page, "j12_tavis", report)
    arc_click(page, "vs:tavis_restore", wait_ms=800)
    arc_click(page, "vs:tavis_scroll:lesser_restoration", wait_ms=800)
    shot(page, "j12b_tavis_services", report)
    arc_click(page, "vs_travel:leg.bmv.1515_to_2015", wait_ms=800)
    shot(page, "j13_supply_cove", report)
    arc_click(page, "vs:combat:encounter.bmv.supply_guards", wait_ms=5000)
    confirm = page.get_by_role("button", name="Confirm formation")
    if confirm.count():
        confirm.first.click()
        page.wait_for_timeout(6000)
    drain_decisions(page)
    shot(page, "j14_cove_battle", report)
    report["notes"].append(
        f"cove portraits DOM: berserker={page.locator('img[src*=\"vasan_berserker_portrait\"]').count()} "
        f"huscarl={page.locator('img[src*=\"vasan_huscarl_portrait\"]').count()}"
    )
    withdraw(page)
    shot(page, "j15_cove_after_withdraw", report)
    arc_click(page, "vs_travel:leg.bmv.2015_to_1406", wait_ms=800)
    shot(page, "j16_egil_anchorage", report)
    page.set_viewport_size({"width": 1280, "height": 720})
    page.wait_for_timeout(600)
    shot(page, "j17_egil_1280x720", report)
    page.set_viewport_size({"width": 1440, "height": 900})


def seed_slice2(seed_dir: Path) -> None:
    """Setup only (not a UI claim): a Vasan Slice 2 party back at Castle Blackmarsh Harbor."""
    from tests.test_raven_integrated_api_and_combat import _make_l6_campaign
    from tests.test_vasan_campaign_integration import _send

    session, _store = _make_l6_campaign(seed_dir)
    _send(session, "hub", "enter_vasan", {"slice": "slice2"})
    _send(session, "hub", "return_to_castle")


def stage_slice2(page, front: str, report: dict) -> None:
    warm(page, front)
    page.goto(front, wait_until="load", timeout=180000)
    page.wait_for_timeout(2000)
    cont = page.get_by_role("button", name="Continue")
    if cont.count():
        cont.first.click()
        page.wait_for_timeout(2000)
    click_text(page, "Load game")
    page.wait_for_timeout(1500)
    click_text(page, "Resume expedition")
    page.wait_for_timeout(6000)
    shot(page, "s00_harbor_hooks", report)
    arc_click(page, "hub:vasan:signet_inquire", wait_ms=2500)
    show_just_now(page)
    shot(page, "s01_signet_inquire", report)
    arc_click(page, "hub:vasan:signet_haggle", wait_ms=2500)
    show_just_now(page)
    shot(page, "s02_signet_haggle", report)
    redeem = page.locator('[data-arc-action="hub:vasan:signet_redeem"]')
    if redeem.count():
        redeem.first.click()
        page.wait_for_timeout(2500)
        shot(page, "s03_signet_redeem", report)
    arc_click(page, "hub:vasan:enter", wait_ms=3000)
    shot(page, "s04_taldane", report)
    deliver = page.locator('[data-arc-action="vs:deliver_signet"]')
    if deliver.count():
        deliver.first.click()
        page.wait_for_timeout(2500)
        shot(page, "s05_ragnar_sober", report)
    arc_click(page, "vs_travel:leg.bmv.2505_to_2704", wait_ms=2500)
    shot(page, "s06_daretop", report)
    arc_click(page, "vs:holmgang:encounter.bmv.daretop_hamdir", wait_ms=6000)
    confirm = page.get_by_role("button", name="Confirm formation")
    if confirm.count():
        confirm.first.click()
        page.wait_for_timeout(7000)
    shot(page, "s07_hamdir_holmgang", report)
    drain_decisions(page)
    page.wait_for_timeout(5000)
    shot(page, "s07b_hamdir_holmgang_turn", report)
    withdraw(page)
    for attempt in range(6):
        broker = page.locator('[data-arc-action="vs:broker"]')
        if not broker.count():
            break
        broker.first.click()
        page.wait_for_timeout(2500)
    shot(page, "s08_daretop_broker", report)
    arc_click(page, "vs_travel:leg.bmv.2704_to_2509", wait_ms=800)
    shot(page, "s08b_gamla_thingstead", report)
    arc_click(page, "vs_travel:leg.bmv.2509_to_moot", wait_ms=800)
    shot(page, "s09_thingstead", report)
    accord = page.locator('[data-arc-action="vs:settle:daretop_accord"]')
    target = accord if accord.count() and accord.first.is_enabled() else page.locator(
        '[data-arc-action="vs:settle:contested_standoff"]')
    target.first.click()
    page.wait_for_timeout(3000)
    shot(page, "s10_succession_ending", report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("all", "check", "journey", "slice2"), default="all")
    parser.add_argument("--check-kinds", nargs="+", default=["giant_crab"])
    parser.add_argument("--frontend-port", type=int, default=3093)
    parser.add_argument("--backend-port", type=int, default=8093)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    report: dict = {"shots": [], "console_errors": [], "http_errors": [], "notes": []}
    from playwright.sync_api import sync_playwright

    with tempfile.TemporaryDirectory(prefix="vasan-seed-", dir=ROOT / "tmp") as seed:
        seed_dir = Path(seed) / "data"
        (seed_slice2 if args.stage == "slice2" else seed_campaign)(seed_dir)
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
                    if args.stage in ("all", "check"):
                        stage_check(page, front, report, args.check_kinds)
                    if args.stage in ("all", "journey"):
                        stage_journey(page, front, report)
                    if args.stage == "slice2":
                        stage_slice2(page, front, report)
                except Exception as exc:  # keep the evidence of where it stopped
                    report["notes"].append(f"FAILED: {exc!r}")
                    try:
                        shot(page, "zz_failure", report)
                    except Exception:
                        pass
                finally:
                    browser.close()
    (OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: (v if k != "shots" else len(v)) for k, v in report.items()}, indent=2))


if __name__ == "__main__":
    main()
