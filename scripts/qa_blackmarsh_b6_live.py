"""Compact live isolated Playwright E2E for Blackmarsh districts, Legacy regional UI, and B6 saves.

Starts disposable QA services via scripts/qa.py (default ports 3099/8099; never :3000/:8000,
never live saves), seeds an L5 four-hero Blackmarsh expedition plus three B6 manual saves
(quiet save, current-version mid-fight save, and legacy earlier-rules mid-fight save), then
verifies end-to-end in real Chromium:
  1. Load game -> Blackmarsh manual saves (`CampaignManualSaves.tsx`):
     - Normal quiet & mid-fight saves show enabled Load buttons.
     - Earlier-rules mid-fight save surfaces `unavailable_reason` upfront, omits normal Load,
       and offers enabled `Load before this fight`.
  2. Clicking `Load before this fight` recovers cleanly into pre-fight district exploration
     while preserving the original save record bytes untouched.
  3. Opening Menu -> Save game (`CampaignSaveGame`) creates a fresh manual save through the UI.
  4. Entering Atacyl's Legacy (`LegacyArcWorkspace.tsx`) at 1366x768 verifies:
     - No Rumor 13 premature spoiler before refutation.
     - Accurate SRD 5.2 Spell Scroll class-list rule copy on the scrolls tab.
     - Zero horizontal overflow and zero broken images.
  5. Returning to Load game shows the newly saved entry and loading the current mid-fight save
     resumes live 3D combat with a rendered canvas.

Every PNG and report.json are written to tmp/visual-checks/blackmarsh-b6/ and must be inspected.

Usage:
    uv run --project engine-backend --locked --group qa python scripts/qa_blackmarsh_b6_live.py
"""
from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
import json
import sqlite3
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "engine-backend"
sys.path[:0] = [str(ROOT / "scripts"), str(BACKEND), str(BACKEND / "tests")]

import qa  # noqa: E402

OUT = ROOT / "tmp" / "visual-checks" / "blackmarsh-b6"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seed_blackmarsh_b6_data(seed_dir: Path) -> dict[str, str]:
    """Seed an L5 Blackmarsh expedition plus 3 B6 manual saves into a disposable ENGINE_DATA_DIR."""
    from fastapi.testclient import TestClient
    import main
    from persist import JsonStore, set_store
    from session_runtime import SessionMiddleware
    from test_campaign_api import accept, combat_action, execute
    from test_campaign_replay_compat import _make_leveled_campaign
    from test_session_runtime import Tab

    specs = [
        ("hero-fighter", "Alden", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    sess, _ = _make_leveled_campaign(
        seed_dir,
        level=5,
        xp=6500,
        gp=250,
        party_name="B6 Proving Quartet",
        seed=709,
        specs=specs,
        hp_by_class={"fighter": 44, "cleric": 38, "wizard": 32, "rogue": 38},
    )

    set_store(JsonStore(seed_dir))
    try:
        with TestClient(SessionMiddleware(main.app)) as client:
            tab = Tab(client)
            view = tab.post(f"/campaigns/{sess.instance_id}/resume", {}).json()
            view = accept(tab, view=view)
            quiet_resp = tab.post(
                f"/campaigns/{view['id']}/saves",
                {"name": "B6 Quiet Harbor Save", "revision": view["revision"]},
            )
            assert quiet_resp.status_code == 200, quiet_resp.text
            quiet_id = quiet_resp.json()["id"]

            view = execute(tab, "attack", confirmed=True, view=view)
            view = combat_action(tab, {"type": "confirm_deployment"})
            if view["combat"].get("initiative_ties"):
                view = combat_action(
                    tab,
                    {"type": "initiative_order", "unit_ids": view["combat"]["initiative_ties"][0]},
                )
            mid_resp = tab.post(
                f"/campaigns/{view['id']}/saves",
                {"name": "B6 Current Mid-Fight", "revision": view["revision"]},
            )
            assert mid_resp.status_code == 200, mid_resp.text
            mid_id = mid_resp.json()["id"]
    finally:
        set_store(None)

    # Clone the current mid-fight save as a legacy pre-B6 earlier-rules save row.
    manual_db = seed_dir / "campaign_manual_saves.sqlite3"
    earlier_id = str(uuid4())
    with closing(sqlite3.connect(manual_db)) as db:
        raw_payload = db.execute("SELECT payload FROM saves WHERE id = ?", (mid_id,)).fetchone()[0]
        data = json.loads(raw_payload)
        legacy_summary = {
            k: data["summary"][k]
            for k in ("id", "name", "created_at", "party_name", "location", "mode", "unavailable_reason")
            if k in data["summary"]
        }
        legacy_summary["id"] = earlier_id
        legacy_summary["name"] = "B6 Earlier Rules Mid-Fight"
        legacy_payload = {
            "version": data["version"],
            "summary": legacy_summary,
            "origin": data["origin"],
            "events": data["events"],
            "engine_fingerprint": "0" * 64,
            "digest": data["digest"],
        }
        if data.get("regional_snapshot") is not None:
            legacy_payload["regional_snapshot"] = data["regional_snapshot"]
        db.execute(
            "INSERT INTO saves (id, payload) VALUES (?, ?)",
            (earlier_id, json.dumps(legacy_payload, sort_keys=True)),
        )
        db.commit()

    return {
        "campaign_id": sess.instance_id,
        "quiet_id": quiet_id,
        "mid_id": mid_id,
        "earlier_id": earlier_id,
    }


def check_layout(page, label: str, report: dict) -> None:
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
                scrollW: document.documentElement.scrollWidth,
                innerW: window.innerWidth,
            };
        }"""
    )
    if stats["broken"]:
        report["broken_images"].append({"label": label, "broken": stats["broken"]})
    if stats["overflowX"]:
        report["overflow_issues"].append(
            {"label": label, "scrollW": stats["scrollW"], "innerW": stats["innerW"]}
        )


def shot(page, name: str, report: dict) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path), full_page=False)
    check_layout(page, name, report)
    report["shots"].append(str(path))
    print(f"shot {path}", flush=True)
    return path


def dismiss_credits(page) -> None:
    btn = page.get_by_role("button", name="Continue")
    if btn.count() and btn.first.is_visible():
        btn.first.click()
        page.wait_for_timeout(1200)


def run_journey(page, front: str, data_dir: Path, seeded: dict[str, str], report: dict) -> None:
    manual_db = data_dir / "campaign_manual_saves.sqlite3"
    with closing(sqlite3.connect(manual_db)) as db:
        earlier_payload_before = db.execute(
            "SELECT payload FROM saves WHERE id = ?", (seeded["earlier_id"],)
        ).fetchone()[0]

    page.set_viewport_size({"width": 1440, "height": 1000})
    page.goto(front, wait_until="domcontentloaded", timeout=180000)
    page.wait_for_timeout(2500)
    dismiss_credits(page)

    # 1. Load game -> inspect all 3 B6 manual save cards
    page.get_by_role("button", name="Load game").click()
    saves_section = page.get_by_role("region", name="Blackmarsh manual saves")
    saves_section.wait_for(state="visible", timeout=30000)
    page.wait_for_timeout(800)

    quiet_card = saves_section.locator("article", has_text="B6 Quiet Harbor Save").first
    mid_card = saves_section.locator("article", has_text="B6 Current Mid-Fight").first
    earlier_card = saves_section.locator("article", has_text="B6 Earlier Rules Mid-Fight").first

    assert quiet_card.get_by_role("button", name="Load B6 Quiet Harbor Save").is_enabled()
    assert mid_card.get_by_role("button", name="Load B6 Current Mid-Fight").is_enabled()
    assert "earlier rules version" in earlier_card.get_by_role("alert").inner_text().lower()
    assert earlier_card.get_by_role("button", name="Load B6 Earlier Rules Mid-Fight").count() == 0
    precombat_btn = earlier_card.get_by_role("button", name="Load before this fight")
    assert precombat_btn.is_enabled()
    shot(page, "01_load_game_b6_saves", report)
    report["checks"]["b6_cards_listed_and_gated"] = True

    # 2. Recover pre-fight branch via B6 "Load before this fight"
    precombat_btn.click()
    page.get_by_role("button", name="Regional arcs").wait_for(state="visible", timeout=45000)
    page.wait_for_timeout(1200)
    shot(page, "02_precombat_recovered", report)

    with closing(sqlite3.connect(manual_db)) as db:
        earlier_payload_after = db.execute(
            "SELECT payload FROM saves WHERE id = ?", (seeded["earlier_id"],)
        ).fetchone()[0]
    assert earlier_payload_after == earlier_payload_before
    report["checks"]["b6_precombat_recovery_preserves_original"] = True

    # 3. Create a fresh manual save through Menu -> Save game
    page.get_by_role("button", name="Menu").click()
    page.get_by_role("button", name="Save game").wait_for(state="visible", timeout=20000)
    page.get_by_role("button", name="Save game").click()
    name_input = page.locator("#campaign-save-name")
    name_input.wait_for(state="visible", timeout=20000)
    name_input.fill("B6 Live Browser Save")
    page.get_by_role("button", name="Save", exact=True).click()
    page.get_by_role("status").wait_for(state="visible", timeout=30000)
    assert "B6 Live Browser Save" in page.get_by_role("status").inner_text()
    shot(page, "03_live_save_created", report)
    report["checks"]["live_manual_save_created"] = True

    page.get_by_role("button", name="Back").click()
    page.get_by_role("button", name="Continue current adventure").click()
    page.get_by_role("button", name="Regional arcs").wait_for(state="visible", timeout=30000)

    # 4. Enter Atacyl's Legacy at 1366x768 and verify regional workspace + f9b2c0b fixes
    page.set_viewport_size({"width": 1366, "height": 768})
    page.get_by_role("button", name="Regional arcs").click()
    legacy_enter = (
        page.locator("article", has_text="Atacyl's Legacy")
        .get_by_role("button", name="Enter optional arc")
        .first
    )
    legacy_enter.wait_for(state="visible", timeout=30000)
    legacy_enter.scroll_into_view_if_needed()
    legacy_enter.click()
    legacy_root = page.locator('[data-regional-arc="legacy"]').first
    legacy_root.wait_for(state="visible", timeout=45000)
    page.wait_for_timeout(1200)
    legacy_text = legacy_root.inner_text()
    assert "Autse Darkheart commands" not in legacy_text, "Rumor 13 spoiler leaked before refutation"
    shot(page, "04_legacy_regional_1366x768", report)

    page.get_by_role("button", name="Temple Scrolls").first.click()
    page.wait_for_timeout(600)
    scrolls_text = legacy_root.inner_text()
    assert "class" in scrolls_text.lower() and "dc 10" in scrolls_text.lower()
    shot(page, "04b_legacy_scrolls_tab", report)
    report["checks"]["legacy_workspace_and_rules_copy_verified"] = True

    # 5. Return to Load game -> confirm newly saved row + load current mid-fight save into 3D combat
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.get_by_role("button", name="Menu").click()
    page.get_by_role("button", name="Load game").wait_for(state="visible", timeout=20000)
    page.get_by_role("button", name="Load game").click()
    saves_section = page.get_by_role("region", name="Blackmarsh manual saves")
    saves_section.wait_for(state="visible", timeout=30000)
    assert saves_section.locator("article", has_text="B6 Live Browser Save").count() == 1
    saves_section.get_by_role("button", name="Load B6 Current Mid-Fight").click()
    page.locator("canvas").first.wait_for(state="visible", timeout=45000)
    page.wait_for_timeout(3000)
    canvas_box = page.locator("canvas").first.bounding_box()
    assert canvas_box and canvas_box["width"] > 400 and canvas_box["height"] > 300
    shot(page, "05_midfight_resumed_3d", report)
    report["checks"]["current_midfight_save_resumes_3d_combat"] = True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-port", type=int, default=3099)
    parser.add_argument("--backend-port", type=int, default=8099)
    args = parser.parse_args(argv)

    from playwright.sync_api import sync_playwright

    OUT.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "ok": False,
        "checks": {},
        "shots": [],
        "console_errors": [],
        "http_errors": [],
        "broken_images": [],
        "overflow_issues": [],
    }

    with tempfile.TemporaryDirectory(prefix="tactical-b6-seed-") as seed_raw:
        seed_dir = Path(seed_raw)
        seeded = seed_blackmarsh_b6_data(seed_dir)
        with qa.environment(args.frontend_port, args.backend_port, seed_data=seed_dir) as session:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
                )
                context = browser.new_context(viewport={"width": 1440, "height": 1000})
                page = context.new_page()
                page.on(
                    "console",
                    lambda msg: report["console_errors"].append(msg.text)
                    if msg.type == "error"
                    else None,
                )
                page.on("pageerror", lambda err: report["console_errors"].append(str(err)))
                page.on(
                    "response",
                    lambda resp: report["http_errors"].append(f"{resp.status} {resp.url}")
                    if resp.status >= 400
                    else None,
                )
                try:
                    run_journey(page, session["frontend"], Path(session["data_dir"]), seeded, report)
                except Exception as exc:
                    report["failure"] = repr(exc)
                    try:
                        shot(page, "zz_failure", report)
                    except Exception:
                        pass
                    raise
                finally:
                    context.close()
                    browser.close()

    report["ok"] = (
        not report["console_errors"]
        and not report["http_errors"]
        and not report["broken_images"]
        and not report["overflow_issues"]
        and all(report["checks"].values())
        and len(report["checks"]) == 5
    )
    (OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    if not report["ok"]:
        print("FAIL: Blackmarsh + B6 live browser QA reported errors", file=sys.stderr)
        return 1
    print("PASS: Blackmarsh district, Legacy regional & B6 saves live browser QA", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
