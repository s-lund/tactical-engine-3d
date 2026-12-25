"""Restart the game server in the middle of a fight, through the ordinary interface (TKT-130).

Starts the disposable QA pair from scripts/qa.py (never :3000/:8000, never live
saves). For a district and a regional fight it switches autosaving on in Load game,
starts the fight, kills the backend process, starts another one on the same data,
resumes the saved fight, plays on, restarts again and rewinds to before the fight.
Every step is a click on a visible control; backend reads are read-only.

  uv run --project engine-backend --locked --group qa python scripts/qa_live_restart.py --only district
  ... --only regional --port 3140

The two may run side by side.
PNGs and one report per fight go to tmp/visual-checks/live-restart/ and must be read by the
operator; this script never certifies them as inspected.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "engine-backend"
sys.path[:0] = [str(ROOT / "scripts"), str(BACKEND), str(BACKEND / "tests")]
OUT = ROOT / "tmp/visual-checks/live-restart"
NAMES = {"district": "Restart party", "regional": "P4 Smoking Bay Quartet"}


def prepare(folder, kind):
    """A party at the threshold of its fight, autosaving still off. An existing seed is reused."""
    data, result = folder / "data", folder / "seed.result.json"
    if not result.exists():
        folder.mkdir(parents=True, exist_ok=True)
        script = folder / "seed.json"
        script.write_text(json.dumps([["seed", {"kind": kind, "launch": False}]]), encoding="utf-8")
        partial = folder / "seed.partial.json"
        subprocess.run([sys.executable, str(BACKEND / "tests/combat_restart_worker.py"), str(data), str(script),
                        str(partial)], cwd=BACKEND, check=True, timeout=300,
                       env={**os.environ, "ENGINE_DATA_DIR": str(data), "PYTHONHASHSEED": "714"})
        partial.replace(result)
    return data


class Server:
    """The QA backend, which this script can kill like a power cut and start again."""

    def __init__(self, session, token):
        self.session, self.token, self.process = session, token, None

    def restart(self):
        import qa
        pid = self.process.pid if self.process else self.session["backend_pid"]
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"] if os.name == "nt" else ["kill", "-9", str(pid)],
                       check=True, capture_output=True)
        port = self.session["backend_port"]
        env = {**os.environ, "ENGINE_DATA_DIR": self.session["data_dir"], "TACTICAL_QA_TOKEN": self.token,
               "TACTICAL_QA_ORIGIN": self.session["frontend"], "TACTICAL_QA_CASE": "",
               "BLACKMARSH_PREVIEW_ROOT": str(ROOT / "tmp")}
        flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
        with (OUT / f"backend-{port}.log").open("a", encoding="utf-8") as log:
            self.process = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "qa_backend:app", "--app-dir", str(ROOT / "scripts"),
                 "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=log,
                stderr=subprocess.STDOUT, **flags)
        qa.wait_owned(self.process, self.session["backend"] + "/_qa/health", self.token)

    def stop(self):
        import qa
        if self.process:
            qa.stop_owned(self.process)


class Player:
    def __init__(self, page, session, kind):
        self.page, self.session, self.kind, self.errors, self.shots = page, session, kind, [], []
        page.set_default_timeout(40_000)
        page.on("pageerror", lambda exc: self.errors.append(str(exc)))
        page.on("response", lambda r: self.errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

    def shot(self, name):
        self.page.wait_for_timeout(500)
        self.page.screenshot(path=str(OUT / f"{self.kind}_{name}.png"))
        self.shots.append(f"{self.kind}_{name}.png")
        print(self.kind, name, flush=True)

    def button(self, name, within=None, exact=True):
        return (within or self.page).get_by_role("button", name=name, exact=exact).filter(visible=True).first

    def load_game(self):
        """Open the page afresh, as after a restart, and go to this party's expedition."""
        self.page.goto(self.session["frontend"], timeout=120_000)
        start = self.button("Continue")
        menu = self.button(re.compile("^Load game"), exact=False)
        start.or_(menu).first.wait_for()
        if start.count():
            start.click()
        menu.click()
        return self.card()

    def card(self):
        card = self.page.locator("article", has_text=NAMES[self.kind])
        card.wait_for()
        # The list keeps its old rows, all disabled, until the backend's answer arrives.
        card.locator("input[type=checkbox]:enabled").wait_for()
        self.page.wait_for_timeout(300)
        card.scroll_into_view_if_needed()
        return card

    def read(self):
        """The campaign this tab is playing (read-only)."""
        return self.page.evaluate("""async back => (await fetch(back + '/campaigns/active', {headers: {
            'X-Game-Session': sessionStorage.getItem('tactical-session-v1')}})).json()""", self.session["backend"])

    def settled(self):
        """Wait until animations are over and return the fight, or the exploration view."""
        quiet, deadline, view = 0, time.monotonic() + 90, None
        while time.monotonic() < deadline:
            view = self.read()
            combat = view and view["combat"]
            quiet = quiet + 1 if view and not (combat and combat["playback"]) else 0
            if quiet > 2:
                return view
            self.page.wait_for_timeout(150)
        combat = (view or {}).get("combat") or {}
        raise AssertionError(f"the fight did not settle: playback {combat.get('playback')}")

    def start_fight(self):
        if self.kind == "district":
            self.button("Talk to Tavin").click()
            self.page.wait_for_timeout(800)
            offered = self.settled()["view"]["actions"]
            action = next(a for a in offered if a["id"] == "action.bm.attack_scavengers")
            self.button(action["label"]["text"], exact=False).click()
            self.page.get_by_role("dialog", name="Confirm action").get_by_role("button", name="Confirm").click()
        else:
            self.page.locator('[data-arc-action="sb:0909:fight"]').first.click()
        self.button("Confirm formation").wait_for(timeout=60_000)

    def answer(self, view):
        """Handle one prompt or end one turn through the visible controls."""
        combat = view["combat"]
        print(self.kind, "round", combat["round_number"], "prompt", bool(combat["pending_decision"]), flush=True)
        if combat["deployment_pending"]:
            self.button("Confirm formation").click()
        elif combat["pending_decision"]:
            option = combat["pending_decision"]["options"][-1]
            self.page.locator("dialog[open]").get_by_role("button", name=option["label"], exact=True).first.click()
        elif combat["initiative_ties"]:
            self.button(re.compile("order", re.I), exact=False).click()
        else:
            self.button(re.compile("^End Turn"), exact=False).click()
        self.page.wait_for_timeout(700)
        return self.settled()


def arena(view):
    from combat_restart_worker import comparable
    return comparable(view)


def play(player, server):
    checks = {}
    card = player.load_game()
    box = card.get_by_role("checkbox")
    assert not box.is_checked()
    player.shot("1_autosave_off")
    with player.page.expect_response(lambda r: r.url.endswith("/live-combat-autosave") and r.ok):
        box.click()
    player.page.wait_for_timeout(600)
    assert box.is_checked()
    player.shot("2_autosave_on")
    player.button("Resume expedition", card).click()
    before = player.settled()
    player.start_fight()
    view = player.settled()
    for _ in range(12):
        combat = view["combat"]
        if combat["round_number"] and not combat["pending_decision"] and not combat["initiative_ties"]:
            break
        view = player.answer(view)
    view = player.answer(view)  # One full turn, so the save holds more than the opening.
    while view["combat"]["pending_decision"]:
        view = player.answer(view)
    player.shot("3_before_restart")

    server.restart()
    card = player.load_game()
    player.shot("4_choices_after_restart")
    player.button("Resume saved fight", card).click()
    resumed = player.settled()
    player.page.locator("canvas").wait_for()
    player.page.wait_for_timeout(2500)
    player.shot("5_resumed")
    checks["resumed_equals_before"] = arena(resumed) == arena(view)
    ahead = player.answer(resumed)
    player.shot("6_next_turn")
    checks["play_continues"] = arena(ahead) != arena(resumed)

    server.restart()
    card = player.load_game()
    player.button("Restore precombat checkpoint", card).click()
    rewound = player.settled()
    player.page.wait_for_timeout(1000)
    player.shot("7_rewound")
    checks["rewound_party"] = rewound["combat"] is None and rewound["party"] == before["party"]
    checks["rewound_place"] = rewound["view"]["location"] == before["view"]["location"]
    player.button("Menu").click()
    player.button(re.compile("^Load game"), exact=False).click()
    card = player.card()
    checks["saved_fight_retired"] = not card.get_by_role("button", name="Resume saved fight").count()
    checks["autosave_still_on"] = card.get_by_role("checkbox").is_checked()
    player.shot("8_after_rewind")
    return checks


def free(port):
    import qa
    try:
        return not any(qa.require_free_port(p) for p in (port, port + 5000))
    except OSError:
        return False


def main():
    import qa
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=3127)
    parser.add_argument("--angle", default="swiftshader", help="`d3d11` draws on the GPU")
    parser.add_argument("--only", choices=list(NAMES), required=True, dest="kind", help="which fight to restart")
    parser.add_argument("--seed-dir", type=Path, help="keep the seeded party here and reuse it on the next run")
    args = parser.parse_args()
    while not free(args.port):  # Another program's port is never taken over.
        args.port += 1
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        # The harness serves a copy, so a kept seed never changes.
        data = prepare((args.seed_dir or Path(scratch)) / args.kind, args.kind)
        with qa._environment_with_token(args.port, args.port + 5000, seed_data=data) as (session, token):
            server = Server(session, token)
            try:
                with sync_playwright() as driver:
                    browser = driver.chromium.launch(args=[f"--use-angle={args.angle}"])
                    page = browser.new_context(viewport={"width": 1366, "height": 768}).new_page()
                    player = Player(page, session, args.kind)
                    try:
                        row = {"checks": play(player, server)}
                    except Exception as exc:
                        player.shot("failure")
                        row = {"failure": f"{type(exc).__name__}: {exc}"[:900]}
                    browser.close()
            finally:
                server.stop()
    row |= {"errors": player.errors, "shots": player.shots}
    row["ok"] = "failure" not in row and all(row["checks"].values()) and not player.errors
    print(args.kind, json.dumps(row)[:1500], flush=True)
    (OUT / f"{args.kind}_report.json").write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")
    return 0 if row["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
