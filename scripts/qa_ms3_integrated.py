"""One keyboard-only Blackmarsh expedition through every MS-3 interface change (TKT-132).

Starts the disposable QA pair from scripts/qa.py (never :3000/:8000, never live saves).
A level 3 party with one wounded hero switches combat autosaving on, heals with a
level 2 slot, starts a fight and casts with a level 2 slot at a target chosen from the
keyboard. The backend process is then killed twice: the first restart resumes the
fight, the second rewinds to just before it. Hit Points, slots, the clock, focus and
the whole public state are compared at every step. Backend reads are read-only.

  uv run --project engine-backend --locked --group qa python scripts/qa_ms3_integrated.py

PNGs and report.json go to tmp/visual-checks/ms3-integrated/ and must be read by the
operator; this script never certifies them as inspected.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "engine-backend"
sys.path[:0] = [str(ROOT / "scripts"), str(BACKEND), str(BACKEND / "tests")]

import qa  # noqa: E402
import qa_keyboard_journey as keyboard  # noqa: E402
import qa_live_restart as restart  # noqa: E402

OUT = ROOT / "tmp/visual-checks/ms3-integrated"
WOUNDED = 5


def seed(root):
    """Setup only (separate process): the restart party at the lighthouse, Ada wounded."""
    import campaign_player
    from combat_restart_worker import Worker
    create = campaign_player.PlayerCampaignSession.create

    def wounded(store, ir, party, **kwargs):
        party.units["h1"].hp = party.records["h1"].hp = WOUNDED
        return create(store, ir, party, **kwargs)
    campaign_player.PlayerCampaignSession.create = wounded
    Worker(root).seed("district", launch=False)


class Player(keyboard.Player):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # A new backend loads every adventure package on its first resume; a busy machine needs minutes.
        self.page.set_default_timeout(180_000)

    def view(self):
        """The whole campaign this tab is playing (read-only)."""
        tab = self.page.evaluate("sessionStorage.getItem('tactical-session-v1')")
        return json.loads(qa.read_url(self.session["backend"] + "/campaigns/active", {"X-Game-Session": tab}))

    def member(self, name):
        return next(row["unit"] for row in self.view()["party"] if row["record"]["name"] == name)

    def press(self, selector_js, what, key="Enter"):
        ready = f"el => !el.disabled && ({selector_js})(el)"
        self.page.wait_for_function(f"() => [...document.querySelectorAll('button, input')].some({ready})")
        self.tab_to(ready, what)
        self.page.keyboard.press(key)

    def load_game(self):
        self.page.goto(self.session["frontend"], timeout=120_000)
        self.page.wait_for_function("() => [...document.querySelectorAll('button')].some(b => /^(Continue|Load game)/.test(b.textContent.trim()))")
        if self.page.get_by_role("button", name="Continue", exact=True).count():
            self.button("Continue")
        self.button("Load game")
        self.page.locator("article input[type=checkbox]:enabled").wait_for()

    def exploring(self):
        """Wait until the page shows an exploration view and no fight."""
        self.page.locator("main.campaign-shell").wait_for()
        self.page.wait_for_function("() => ![...document.querySelectorAll('nav button')].some(b => b.disabled)")
        return self.view()

    def to_turn(self, name):
        """Answer prompts and end other turns until `name` acts."""
        for _ in range(24):
            state = self.idle(seconds=60)
            active = next((u for u in state["units"] if u["id"] == state["active_unit_id"]), None)
            if state["pending_decision"]:
                label = state["pending_decision"]["options"][-1]["label"]
                self.expect("decide", lambda: self.button(label))
            elif state["initiative_ties"]:
                self.press("el => /order/i.test(el.textContent)", "the turn order button")
            elif active and active["name"] == name:
                return state
            elif active and active["controller"] == "player":
                self.expect("end_turn", lambda: self.button("End Turn"), settle=False)
            self.page.wait_for_timeout(300)
        raise AssertionError(f"{self.label}: {name} never acted")


def slots(unit):
    return [unit["spell_slots_1"], unit["spell_slots_2"]]


def journey(p, server):
    page = p.page
    p.load_game()
    # Opt in with the keyboard.
    with page.expect_response(lambda r: r.url.endswith("/live-combat-autosave") and r.ok):
        p.press("el => el.type === 'checkbox'", "the autosave checkbox", key="Space")
    page.wait_for_function("() => { const box = document.querySelector('article input[type=checkbox]'); return box.checked && !box.disabled; }")
    p.check(True, "combat autosaving is switched on from the keyboard")
    p.button("Resume expedition")
    before = p.exploring()
    ada, dawn = p.member("Ada"), p.member("Dawn")
    p.check(ada["hp"] == WOUNDED, f"Ada starts at {WOUNDED} Hit Points")

    # Cure Wounds from a level 2 slot: 4d8 + Wisdom + Disciple of Life (2 + 2).
    p.button("Supplies & rest")
    page.get_by_role("region", name="Healing").wait_for()
    option = page.locator("[data-testid$=':slot2']", has_text="Cure Wounds").filter(has_text="Ada")
    option.scroll_into_view_if_needed()
    p.check("Level 2 slot" in option.inner_text(), "the heal names its level 2 slot")
    p.shot("1-heal-options")
    with page.expect_response(lambda r: r.request.method == "POST" and "/campaigns/" in r.url and r.ok):
        p.press("el => el.closest('[data-testid$=\":slot2\"]') && /Cure Wounds.*heals Ada/.test(el.textContent)",
                "the level 2 Cure Wounds")
    page.wait_for_timeout(600)
    healed = p.view()
    after, spent = p.member("Ada"), p.member("Dawn")
    p.check(after["hp"] >= min(ada["hp_max"], WOUNDED + 4 + 4), f"Ada is healed to {after['hp']}/{after['hp_max']}")
    p.check(slots(spent) == [slots(dawn)[0], slots(dawn)[1] - 1], f"one level 2 slot is spent: {slots(dawn)} to {slots(spent)}")
    p.check(healed["view"]["elapsed_rounds"] == before["view"]["elapsed_rounds"] + 1, "the clock advances one round")
    p.shot("2-healed")
    p.button("Close")
    p.check(f"{after['hp']}/{after['hp_max']} HP" in page.locator(".campaign-party").inner_text(), "the party list shows the healed Hit Points")

    # Start the fight and place nobody by hand.
    p.button("Talk to Tavin")
    p.press("el => el.textContent.trim().startsWith('Attack the scavengers')", "the attack")
    page.get_by_role("dialog", name="Confirm action").wait_for()
    threshold = p.view()
    p.button("Confirm")
    page.wait_for_selector("canvas[data-scene-ready='true']")
    p.idle(seconds=60)
    p.expect("confirm_deployment", lambda: p.button("Confirm formation"), settle=False)
    p.to_turn("Ember")

    # Aim Magic Missile with a level 2 slot, back out for free, aim again and cast.
    ember = next(u for u in p.read()["units"] if u["name"] == "Ember")

    def arm(shot=None):
        keyboard.open_spells(p)
        p.expect("arm", lambda: p.button("Magic Missile"))
        p.tab_to("el => el.getAttribute('aria-label') === 'Spell slot'", "the slot picker")
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/combat") and r.ok):
            page.keyboard.press("ArrowDown")
        p.check(p.idle()["cast_slot_level"] == 2, "the keyboard picks a level 2 slot")
        target = keyboard.choose_first(p, "Target focus:")
        if shot:
            p.shot(shot)
        return target
    arm()
    p.expect("arm", lambda: page.keyboard.press("Escape"))
    p.check(slots(p.unit(ember["id"])) == slots(ember), "Escape cancels for free")
    target = arm("3-target-level-2")
    foes = {u["name"]: u["hp"] for u in p.read()["units"] if u["controller"] == "ai"}
    p.check(target in foes, f"{target} is an announced enemy")
    for _ in range(6):  # One key press per dart; the last one casts or enables Confirm.
        page.keyboard.press("Enter")
        page.wait_for_timeout(400)
        if not p.unit(ember["id"])["action_available"]:
            break
        confirm = page.get_by_role("button", name="Confirm", exact=False).filter(visible=True)
        if confirm.count() and confirm.first.is_enabled():
            label = confirm.first.inner_text().strip()
            p.button(label)
            page.wait_for_timeout(400)
            break
        p.focus_map()
        p.cycle_to(f"Target focus: {target}")
    state = p.idle(seconds=60)
    cast = p.unit(ember["id"])
    p.check(slots(cast) == [slots(ember)[0], slots(ember)[1] - 1] and not cast["action_available"],
            f"the cast spends one level 2 slot and the Action: {slots(ember)} to {slots(cast)}")
    hurt = {u["name"]: u["hp"] for u in state["units"] if u["controller"] == "ai"}
    p.check(hurt[target] < foes[target], f"{target} drops from {foes[target]} to {hurt[target]} Hit Points")
    p.check(page.evaluate("() => document.activeElement !== document.body"), "keyboard focus survives the cast")
    p.shot("4-cast")
    fought = p.view()

    # Kill the server, start another, and resume the same moment.
    page.goto("about:blank")
    server.restart()
    p.load_game()
    p.shot("5-choices")
    p.button("Resume saved fight")
    page.wait_for_selector("canvas[data-scene-ready='true']")
    p.idle(seconds=60)
    resumed = p.view()
    p.check(restart.arena(resumed) == restart.arena(fought), "the resumed fight equals the fight before the restart")
    p.check(resumed["view"]["elapsed_rounds"] == fought["view"]["elapsed_rounds"], "the clock is unchanged")
    keyboard.choose_first(p, "Move focus:")
    p.check(p.cue().startswith("Move focus:"), "the resumed map answers the keyboard")
    p.shot("6-resumed")
    p.expect("end_turn", lambda: p.button("End Turn"), settle=False)
    p.check(p.to_turn("Dawn")["active_unit_id"] == "h3", "play continues to Dawn's turn")
    p.shot("7-next-turn")

    # Kill it again and rewind: the heal stays, everything the fight did is gone.
    page.goto("about:blank")
    server.restart()
    p.load_game()
    p.button("Restore precombat checkpoint")
    rewound = p.exploring()
    p.check(rewound["combat"] is None and rewound["party"] == threshold["party"],
            "the rewound party equals the party before the fight")
    p.check(p.member("Ada")["hp"] == after["hp"] and slots(p.member("Dawn")) == slots(spent)
            and slots(p.member("Ember")) == slots(ember), "the heal and its slot remain; the wizard's slot is back")
    p.check(rewound["view"]["elapsed_rounds"] == threshold["view"]["elapsed_rounds"], "the clock is back at the fight's start")
    p.shot("8-rewound")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=3127)
    parser.add_argument("--angle", default="swiftshader", help="`d3d11` draws on the GPU")
    parser.add_argument("--seed-dir", type=Path, help="keep the seeded party here and reuse it on the next run")
    parser.add_argument("--seed", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.seed:
        seed(args.seed)
        return 0
    from playwright.sync_api import sync_playwright
    while not restart.free(args.port):  # Another program's port is never taken over.
        args.port += 1
    OUT.mkdir(parents=True, exist_ok=True)
    keyboard.OUT = restart.OUT = OUT
    with tempfile.TemporaryDirectory() as scratch:
        data = (args.seed_dir or Path(scratch)) / "ms3"
        if not data.exists():
            subprocess.run([sys.executable, __file__, "--seed", str(data)], cwd=BACKEND, check=True, timeout=300,
                           env={**restart.os.environ, "ENGINE_DATA_DIR": str(data)})
        with qa._environment_with_token(args.port, args.port + 5000, seed_data=data) as (session, token):
            server = restart.Server(session, token)
            try:
                urlopen(session["frontend"], timeout=400).read()
                with sync_playwright() as driver:
                    browser = driver.chromium.launch(args=[f"--use-angle={args.angle}"])
                    page = browser.new_context(viewport={"width": 1366, "height": 768}).new_page()
                    p = Player(page, session, "keyboard", "ms3", campaign=True)
                    try:
                        journey(p, server)
                        row = keyboard.result(p, {"status": "fail" if p.errors else "pass"})
                    except Exception as exc:
                        p.shot("failure")
                        row = keyboard.result(p, {"status": "fail", "error": f"{type(exc).__name__}: {exc}"[:900]})
                    browser.close()
            finally:
                server.stop()
    row["shots"] = [Path(path).name for path in row["shots"]]
    (OUT / "report.json").write_text(json.dumps(row, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(row, indent=1)[-3500:])
    return 0 if row["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
