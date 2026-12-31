"""Keyboard-only arena journey and mouse parity at every camera yaw (TKT-123).

Starts the disposable QA pair from scripts/qa.py (never :3000/:8000, never live
saves) and plays the seeded `keyboard-parity` fight eight times: keyboard and
mouse at yaw 0-3. All eight runs must emit the same player intents and leave the
same backend units, turn, costs and combat log. A normal Blackmarsh campaign is
then resumed, entered, deployed and fought with the keyboard alone.

Keyboard runs use Playwright `page.keyboard` (one documented exception:
`Player.key_when_drawn`): controls are reached with real
Tab presses, never `locator.focus()` or a click. Backend reads are read-only.

  uv run --project engine-backend --locked --group qa python scripts/qa_keyboard_journey.py
  ... --stage parity|campaign|all --yaws 0 1 2 3

PNGs and report.json go to tmp/visual-checks/keyboard/ and must be read by the
operator; this script never certifies them as inspected.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import sys
import tempfile
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "engine-backend")]

import qa  # noqa: E402
from qa_canvas import SETTLE_MS  # noqa: E402

OUT = ROOT / "tmp/visual-checks/keyboard"
AUTOMATIC = {"settle_move", "settle_combat"}  # playback acknowledgements, not player input
MAP = '[data-testid="battle-map"]'
CUE = '[data-testid="arena-focus-announcement"]'


class Player:
    """One browser tab driven by exactly one input device."""

    def __init__(self, page, session, device, label, *, campaign=False):
        self.page, self.session, self.device, self.label = page, session, device, label
        self.campaign = campaign
        self.intents, self.errors, self.shots, self.checks = [], [], [], []
        page.set_default_timeout(30000)
        page.on("request", self._record)
        page.on("pageerror", lambda exc: self.errors.append(str(exc)))
        page.on("console", lambda msg: self.errors.append(msg.text) if msg.type == "error" else None)
        page.on("response", lambda r: self.errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

    def _record(self, request):
        if request.method == "POST" and request.url.endswith(("/game/action", "/combat")):
            action = json.loads(request.post_data)["action"]
            if action["type"] not in AUTOMATIC:
                self.intents.append(action)

    # --- read-only state ---------------------------------------------------
    def read(self):
        """The first read of a cold session can outlast qa.read_url's 5 s limit."""
        for attempt in range(6):
            try:
                return self._read()
            except TimeoutError:
                if attempt == 5:
                    raise

    def _read(self):
        if not self.campaign:
            return qa.read_browser_state(self.page, self.session)
        tab = self.page.evaluate("sessionStorage.getItem('tactical-session-v1')")
        view = json.loads(qa.read_url(self.session["backend"] + "/campaigns/active", {"X-Game-Session": tab}))
        return view["combat"]

    def unit(self, uid):
        return next(u for u in self.read()["units"] if u["id"] == uid)

    def dataset(self):
        return self.page.evaluate("() => ({...document.querySelector('canvas')?.dataset})")

    def cue(self):
        node = self.page.locator(CUE)
        return node.inner_text().strip() if node.count() else ""

    def idle(self, *, seconds=30):
        """Wait until the browser has drawn the backend's latest settled revision."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            state, shown = self.read(), self.dataset()
            if (state and not state["playback"] and shown.get("playback") == "idle"
                    and shown.get("sceneReady") == "true"
                    and int(shown.get("stateRevision", -1)) >= state["state_revision"]):
                return state
            self.page.wait_for_timeout(60)
        keys = ("state_revision", "playback", "active_unit_id", "mode")
        raise AssertionError(f"{self.label}: arena did not settle: { {k: (self.read() or {}).get(k) for k in keys} } vs {self.dataset()}")

    def check(self, condition, text):
        assert condition, f"{self.label}: {text}"
        self.checks.append(text)

    # --- input ---------------------------------------------------------------
    def tab_to(self, selector_js, what, *, key="Tab"):
        """Real Tab traversal until `selector_js(document.activeElement)` holds."""
        for _ in range(400):
            if self.page.evaluate(f"() => {{ const el = document.activeElement; return !!el && ({selector_js})(el); }}"):
                return
            self.page.keyboard.press(key)
        raise AssertionError(f"{self.label}: Tab never reached {what}")

    def button(self, name):
        if self.device == "mouse":
            self.page.get_by_role("button", name=name, exact=True).click()
            return
        ready = ("el => el.tagName === 'BUTTON' && !el.disabled && "
                 f"(el.getAttribute('aria-label') || el.textContent.trim()) === {json.dumps(name)}")
        # A disabled button is not a Tab stop, so wait as a mouse click would: "Load game"
        # only becomes available once the saves list has arrived.
        try:
            self.page.wait_for_function(f"() => [...document.querySelectorAll('button')].some({ready})")
        except Exception as exc:
            raise AssertionError(f"{self.label}: button {name!r} never became available") from exc
        self.tab_to(ready, f"button {name!r}")
        self.page.keyboard.press("Enter")

    def focus_map(self):
        self.tab_to("el => el.dataset.testid === 'battle-map'", "the battle map")

    def point(self, x, y):
        """Independent projection of a world tile for the fixed QA camera."""
        state, shown = self.read(), self.dataset()
        box = self.page.locator("canvas").bounding_box()
        zoom = float(shown["zoom"])
        yaw = int(shown["yaw"]) * math.pi / 2 + math.pi / 4
        wx = (x - (state["width"] - 1) / 2) * 1.5
        wz = (y - (state["height"] - 1) / 2) * 1.5
        return (box["x"] + box["width"] / 2 + zoom * (math.cos(yaw) * wx - math.sin(yaw) * wz),
                box["y"] + box["height"] / 2
                + zoom * 18 / math.hypot(22, 18) * (math.sin(yaw) * wx + math.cos(yaw) * wz))

    def cycle_to(self, wanted, *, key="ArrowRight"):
        """Cycle legal stops until the announcement names the wanted choice."""
        for _ in range(240):
            if self.cue() == wanted:
                return
            self.page.keyboard.press(key)
        raise AssertionError(f"{self.label}: {wanted!r} is not among the legal stops (last {self.cue()!r})")

    def choose(self, cue, tile, *, key="ArrowRight", shot=None):
        """Activate one map choice: a focused stop, or a click on `tile`."""
        if self.device == "mouse":
            self.page.mouse.click(*self.point(*tile))
            return
        self.focus_map()
        self.cycle_to(cue, key=key)
        if shot:
            self.shot(shot)
        self.page.keyboard.press("Enter")

    def expect(self, action_type, operation, *, settle=True):
        """Run one player input and require exactly one intent of the given type."""
        before = len(self.intents)
        with self.page.expect_response(
                lambda r: r.request.method == "POST" and r.url.endswith(("/game/action", "/combat"))
                and json.loads(r.request.post_data)["action"]["type"] == action_type):
            operation()
        state = self.idle() if settle else None
        sent = self.intents[before:]
        self.check([a["type"] for a in sent] == [action_type], f"one {action_type} intent, sent {sent}")
        return state

    def key_when_drawn(self, key):
        """Press a map key in the very instant the next result is drawn.

        Real key presses land there only by luck, so this one is dispatched in
        the page. Every other key in the journey is a real key press.
        """
        self.page.evaluate("""key => {
            const canvas = document.querySelector('canvas'), before = canvas.dataset.stateRevision;
            const observer = new MutationObserver(() => {
                if (canvas.dataset.stateRevision === before) return;
                observer.disconnect();
                document.querySelector('[data-testid="battle-map"]').dispatchEvent(
                    new KeyboardEvent('keydown', {key, bubbles: true, cancelable: true}));
            });
            observer.observe(canvas, {attributes: true, attributeFilter: ['data-state-revision']});
        }""", key)

    def silent(self, *keys, why):
        """These keys must reach the app and dispatch nothing."""
        before, revision = len(self.intents), self.read()["state_revision"]
        for key in keys:
            self.page.keyboard.press(key)
        self.page.wait_for_timeout(200)
        self.check(len(self.intents) == before, why)
        return revision

    def shot(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        path = OUT / f"{self.label}-{name}.png"
        self.page.screenshot(path=str(path), timeout=SETTLE_MS)
        self.shots.append(str(path))


def cost(unit):
    return {k: unit[k] for k in ("action_available", "bonus_available", "movement_remaining", "spell_slots_1", "spell_slots_3")}


def outcome(state):
    """Everything a rule could have changed; no revision, session or timing data."""
    return {"units": state["units"], "active": state["active_unit_id"], "round": state["round_number"],
            "order": [row["unit_id"] for row in state["initiative_order"]],
            "log": [row["text"] for row in state["combat_log"]]}


def ignored_during_playback(p):
    """Enter/arrows pressed while an animation plays never queue a second intent."""
    p.page.wait_for_function("() => ['move', 'combat'].includes(document.querySelector('canvas')?.dataset.playback)")
    before = len(p.intents)
    for key in ("ArrowRight", "Enter", "]", "Enter", " "):
        p.page.keyboard.press(key)
    p.check(p.dataset()["playback"] != "idle", "keys were pressed while playback was still running")
    p.check(len(p.intents) == before, "map keys during playback dispatch nothing")


def open_spells(p):
    if not p.page.get_by_role("button", name="Close panel", exact=True).count():
        p.button(p.page.evaluate(
            "() => [...document.querySelectorAll('button')].map(b => (b.getAttribute('aria-label') || b.textContent.trim()))"
            ".find(t => /^Spells \\d+$/.test(t))"))


def fight(p, yaw):
    """The whole fight. The same tiles and targets are chosen by either device."""
    keyboard = p.device == "keyboard"
    p.page.goto(p.session["frontend"] + f"/?check=fixture&zoom=24&yaw={0 if keyboard else yaw}", timeout=120000)
    p.button("Continue")
    p.page.wait_for_selector("canvas[data-scene-ready='true']")
    if keyboard:
        for key in {0: (), 1: "q", 2: "qq", 3: "e"}[yaw]:
            p.page.keyboard.press(key)
    p.page.wait_for_function(f"() => document.querySelector('canvas').dataset.yaw === '{yaw}'")
    state = p.idle()
    p.check(state["deployment_pending"] and state["selected_unit_id"] is None, "the fight opens unplaced")

    # Pick a hero, place on an empty tile, then swap with an ally.
    p.expect("select", lambda: p.button("Bram portrait"))
    state = p.expect("deploy", lambda: p.choose("Deploy focus: Tile (7, 13)", (7, 13)))
    p.check((p.unit("fighter-1")["position"]["x"], p.unit("fighter-1")["position"]["y"]) == (7, 13), "placed at (7, 13)")
    if keyboard:
        # The occupied tile is no longer a legal stop: stale focus is gone, not reused.
        p.check(p.cue() == "", "focus clears when its deployment tile stops being legal")
        p.silent("Enter", why="Enter without a legal focus dispatches nothing")
    state = p.expect("deploy", lambda: p.choose("Deploy focus: Tile (8, 12)", (8, 12), key="ArrowLeft", shot="1-deploy"))
    spots = {u["id"]: (u["position"]["x"], u["position"]["y"]) for u in state["units"]}
    p.check(spots["fighter-1"] == (8, 12) and spots["mage-1"] == (7, 13), "swapped with the wizard")
    p.check(cost(p.unit("fighter-1")) == {"action_available": True, "bonus_available": True, "movement_remaining": 6.0,
                                          "spell_slots_1": 0, "spell_slots_3": 0}, "formation is free")
    state = p.expect("confirm_deployment", lambda: p.button("Confirm formation"))
    p.check(not state["deployment_pending"] and state["active_unit_id"] == "fighter-1", "formation confirmed; fighter acts first")

    # An armed weapon with nobody in reach has an empty legal list. Escape disarms.
    state = p.expect("arm", lambda: p.button("Greatsword"))
    p.check(state["armed_action_id"] == "greatsword" and not state["attackable_unit_ids"] and not state["ability_tiles"],
            "armed weapon has no legal target")
    if keyboard:
        p.focus_map()
        p.silent("ArrowRight", "ArrowLeft", "Enter", " ", why="an empty legal list neither focuses nor dispatches")
        p.check(p.cue() == "", "an empty legal list announces nothing")
        state = p.expect("arm", lambda: p.page.keyboard.press("Escape"))
    else:
        state = p.expect("arm", lambda: p.button("Cancel"))
    p.check(state["armed_action_id"] is None and p.unit("fighter-1")["action_available"], "cancel spends nothing")

    # Move. Forward then back is the same stop, and cycling never dispatches.
    if keyboard:
        p.focus_map()
        p.cycle_to("Move focus: Tile (6, 10)")
        p.silent("ArrowRight", why="cycling forward dispatches nothing")
        ahead = p.cue()
        p.silent("ArrowLeft", why="cycling back dispatches nothing")
        p.check(ahead not in ("", "Move focus: Tile (6, 10)") and p.cue() == "Move focus: Tile (6, 10)",
                "forward then back returns to the same stop")
    def move():
        p.choose("Move focus: Tile (6, 10)", (6, 10), shot="2-move")
        if keyboard:
            ignored_during_playback(p)
    state = p.expect("move", move)
    hero = p.unit("fighter-1")
    p.check((hero["position"]["x"], hero["position"]["y"]) == (6, 10) and hero["movement_remaining"] < 6
            and hero["action_available"], "moved to (6, 10) for movement only")

    # Attack the goblin directly. It drops, so its focus stop disappears.
    def strike():
        p.choose("Target focus: Goblin", (5, 10), key="ArrowLeft")
        if keyboard:
            ignored_during_playback(p)
    state = p.expect("attack", strike)
    p.check(p.unit("cleaver")["hp"] == 0 and [a["unit_id"] for a in state["attackable_unit_ids"]] == ["troll"],
            "the goblin is down and no longer a target")
    if keyboard:
        p.check(p.cue() == "", "focus clears with the disappearing target")
        p.silent("Enter", why="Enter on a vanished target dispatches nothing")

    # A 2x2 troll is one stop; the mouse clicks a cell that is not its anchor.
    if keyboard:
        p.key_when_drawn("ArrowRight")
    p.expect("arm", lambda: p.button("Greatsword"))
    if keyboard:
        p.check(p.cue() == "Target focus: Troll", "a key pressed as the result appears is not ignored")
        p.focus_map()
        p.silent("ArrowRight", why="cycling an armed attack dispatches nothing")
        p.check(p.cue() == "Target focus: Troll", "the multi-cell troll is announced once")
        p.silent("ArrowRight", why="cycling an armed attack dispatches nothing")
        p.check(p.cue() == "Target focus: Troll", "the multi-cell troll is a single stop")
    hp = p.unit("troll")["hp"]
    state = p.expect("attack", lambda: p.choose("Target focus: Troll", (7, 9), shot="3-target"))
    p.check(p.unit("troll")["hp"] < hp and not p.unit("fighter-1")["action_available"], "Extra Attack hit; Action spent")
    state = p.expect("end_turn", lambda: p.button("End Turn"))
    p.check(state["active_unit_id"] == state["selected_unit_id"] == "rogue-1", "the rogue acts next")

    # A post-hit decision opens a modal over the map, then hands focus back.
    p.expect("move", lambda: p.choose("Move focus: Tile (8, 8)", (8, 8)))
    state = p.expect("attack", lambda: p.choose("Target focus: Troll", (7, 9), key="ArrowLeft"))
    p.check(state["pending_decision"]["label"] == "Cunning Strike", "Cunning Strike interrupts the hit")
    p.page.locator("dialog[open]").wait_for()
    if keyboard:
        p.check(p.page.evaluate("() => document.activeElement.matches('dialog[open]')"),
                "the dialog owns focus with no option preselected")
        p.silent("Enter", why="Enter left over from the attack cannot answer the dialog")
        p.silent("ArrowRight", "]", why="map keys do nothing behind the dialog")
        p.shot("4-dialog")
    state = p.expect("decide", lambda: p.button("Skip"))
    p.page.locator("dialog[open]").wait_for(state="detached")
    if keyboard:
        p.check(p.page.evaluate("() => document.activeElement.dataset.testid") == "battle-map",
                "closing the dialog returns focus to the map")
        p.silent("ArrowRight", why="the map cycles straight away after the dialog")
        p.check(p.cue().startswith("Move focus:"), "the map answers keys without another Tab")
    p.check(not p.unit("rogue-1")["action_available"], "the rogue's Action is spent")
    state = p.expect("end_turn", lambda: p.button("End Turn"))
    p.check(state["active_unit_id"] == "mage-1", "the wizard acts next")

    # Aim Fireball, cancel it, aim again and confirm the ground cast.
    full = cost(p.unit("mage-1"))
    def arm_fireball():
        open_spells(p)
        p.button("Fireball")
    aim = lambda shot=None: p.choose("Area aim: Tile (6, 4)", (6, 4), shot=shot)  # noqa: E731
    p.expect("arm", arm_fireball)
    state = p.expect("cast", aim)
    p.check((state["area_target"]["x"], state["area_target"]["y"]) == (6, 4), "Fireball previews at (6, 4)")
    if keyboard:
        state = p.expect("arm", lambda: p.page.keyboard.press("Escape"))
        p.check(p.cue() == "", "Escape clears the map focus")
    else:
        state = p.expect("arm", lambda: p.button("Cancel"))
    p.check(state["armed_action_id"] is None and cost(p.unit("mage-1")) == full, "a cancelled Fireball costs nothing")
    p.expect("arm", arm_fireball)
    state = p.expect("cast", lambda: aim("5-area"))
    p.check([a["unit_id"] for a in state["attackable_unit_ids"]] == ["troll"] and cost(p.unit("mage-1")) == full,
            "the area holds only the troll and nothing is spent before Confirm")
    hp = p.unit("troll")["hp"]
    state = p.expect("cast", lambda: p.button("Confirm (1)"))
    after = cost(p.unit("mage-1"))
    p.check(p.unit("troll")["hp"] < hp and after == {**full, "action_available": False, "spell_slots_3": full["spell_slots_3"] - 1},
            "Fireball hit for one level 3 slot and the Action")
    p.check(state["active_unit_id"] == "mage-1" and state["round_number"] == 1, "still the wizard's turn in round 1")
    if keyboard:
        # The pointer takes over the moment it moves, without a click.
        p.focus_map()
        p.silent("ArrowRight", why="cycling after the cast dispatches nothing")
        p.check(p.cue() != "", "keyboard focus is visible before the handoff")
        p.shot("6-end")
        p.page.mouse.move(*p.point(7, 6))
        p.page.wait_for_timeout(150)
        p.check(p.cue() == "", "moving the mouse hands the map back to the pointer")
    return {"intents": p.intents, "outcome": outcome(state)}


def choose_first(p, prefix, *, key="ArrowRight"):
    """Focus the first legal stop of a kind and return its announced name."""
    p.focus_map()
    for _ in range(240):
        p.page.keyboard.press(key)
        if p.cue().startswith(prefix):
            return p.cue()[len(prefix):].strip()
    raise AssertionError(f"{p.label}: no legal stop announced as {prefix!r}")


def turn_camera(p, yaw):
    """Q/E keep working while the map holds focus, and never change the choice."""
    before, cue = len(p.intents), p.cue()
    while int(p.dataset()["yaw"]) != yaw:
        old = p.dataset()["yaw"]
        p.page.keyboard.press("q")
        p.page.wait_for_function(f"() => document.querySelector('canvas').dataset.yaw !== '{old}'")
    p.check(len(p.intents) == before and p.cue() == cue, f"rotating to yaw {yaw} keeps the choice and dispatches nothing")


def campaign(p):
    """Resume a saved Blackmarsh expedition and fight its crab shoals by keyboard."""
    page = p.page
    page.goto(p.session["frontend"], timeout=120000)
    p.button("Continue")
    p.button("Load game")
    page.get_by_role("button", name="Resume expedition").first.wait_for()
    p.button("Resume expedition")
    for action in ("hub:vasan:enter", "vs_travel:leg.bmv.2411_to_2706", "vs:combat:encounter.bmv.crab_shoals"):
        page.locator(f'[data-arc-action="{action}"]:not([disabled])').first.wait_for()
        p.tab_to(f"el => el.dataset.arcAction === {json.dumps(action)}", action)
        page.keyboard.press("Enter")
    page.wait_for_selector("canvas[data-scene-ready='true']")
    state = p.idle()
    p.check(state["deployment_pending"], "the campaign fight opens in formation")
    p.expect("select", lambda: p.button("Bram portrait"))
    choose_first(p, "Deploy focus: Tile")
    for yaw in (1, 2, 3, 0):
        turn_camera(p, yaw)
        p.shot(f"1-deploy-yaw{yaw}")
    spot = p.cue().split("Tile ")[1]
    p.expect("deploy", lambda: page.keyboard.press("Enter"))
    at = p.unit("hero-fighter")["position"]
    p.check(f"({at['x']}, {at['y']})" == spot, f"placed on the announced tile {spot}")
    p.expect("confirm_deployment", lambda: p.button("Confirm formation"))

    done = set()
    for _ in range(14):
        state = p.idle(seconds=60)
        if state["pending_decision"]:
            p.expect("decide", lambda: p.button("Skip"))
            continue
        hero = next((u for u in state["units"] if u["id"] == state["active_unit_id"] and u["controller"] == "player"), None)
        if hero is None:
            page.wait_for_timeout(200)
            continue
        if hero["id"] == "hero-wizard":
            p.page.wait_for_function("() => [...document.querySelectorAll('button')].some(b => /^Spells \\d+$/.test(b.textContent.trim()))")
            full = cost(hero)
            spells = [a for a in state["combat_actions"] if a["category"] == "spell" and a["enabled"]]
            single = next(a for a in spells if a["target_filter"] == "hostile" and a["spell_level"] == 0)
            area = next(a for a in spells if a["target_filter"] == "area" and a["spell_level"] == 1)
            # Aim a cantrip at a named enemy, then back out for free.
            open_spells(p)
            p.expect("arm", lambda: p.button(single["label"]))
            target = choose_first(p, "Target focus:")
            turn_camera(p, 2)
            p.check(target in [u["name"] for u in p.read()["units"] if u["controller"] == "ai"], f"{target} is an announced enemy")
            p.shot("3-target-yaw2")
            p.expect("arm", lambda: page.keyboard.press("Escape"))
            p.check(cost(p.unit("hero-wizard")) == full, f"the cancelled {single['label']} costs nothing")
            # Then place, review and confirm a ground area.
            open_spells(p)
            p.expect("arm", lambda: p.button(area["label"]))
            choose_first(p, "Area aim: Tile")
            turn_camera(p, 3)
            for _ in range(24):  # Re-aim, as a player would, until the preview catches somebody.
                aim = p.cue().split("Tile ")[1]
                state = p.expect("cast", lambda: page.keyboard.press("Enter"))
                p.check(f"({state['area_target']['x']}, {state['area_target']['y']})" == aim and cost(p.unit("hero-wizard")) == full,
                        f"{area['label']} previews on the announced tile {aim} for free")
                if state["selected_target_ids"]:
                    break
                choose_first(p, "Area aim: Tile")
            p.shot("4-area-yaw3")
            hits = len(state["selected_target_ids"])
            p.expect("cast", lambda: p.button(f"Confirm ({hits})"))
            after = cost(p.unit("hero-wizard"))
            p.check(not after["action_available"] and after["spell_slots_1"] == full["spell_slots_1"] - 1,
                    f"{area['label']} spends one level 1 slot and the Action")
            done.add("cast")
        elif "move" not in done:
            tile = choose_first(p, "Move focus: Tile")
            turn_camera(p, 1)
            p.shot("2-move-yaw1")
            uid, budget = hero["id"], hero["movement_remaining"]
            p.expect("move", lambda: page.keyboard.press("Enter"))
            now = p.unit(uid)
            p.check(f"({now['position']['x']}, {now['position']['y']})" == tile and now["movement_remaining"] < budget
                    and now["action_available"], f"moved to the announced tile {tile}")
            done.add("move")
            state = p.read()
            if any(a["unit_id"] != uid for a in state["attackable_unit_ids"]):
                target = choose_first(p, "Target focus:")
                p.expect("attack", lambda: page.keyboard.press("Enter"))
                named = next(u["name"] for u in p.read()["units"] if u["id"] == p.intents[-1]["target_id"])
                p.check(named == target and not p.unit(uid)["action_available"], f"attacked the announced {target}")
                while p.read()["pending_decision"]:
                    page.locator("dialog[open]").wait_for()
                    p.expect("decide", lambda: p.button("Skip"))
                    p.check(page.evaluate("() => document.activeElement.dataset.testid") == "battle-map",
                            "the campaign prompt returns focus to the map")
        if {"move", "cast"} <= done:
            return {"intents": p.intents}
        p.expect("end_turn", lambda: p.button("End Turn"), settle=False)
        page.wait_for_timeout(300)
    raise AssertionError(f"{p.label}: the campaign fight never offered both turns (did {sorted(done)})")


def result(p, extra=None):
    return {"label": p.label, "device": p.device, "checks": p.checks, "shots": p.shots, "console_errors": p.errors,
            **(extra or {})}


def run_tab(session, device, label, journey, *, campaign=False, angle="swiftshader"):
    """One owned browser per run, so runs can proceed side by side."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, args=[f"--use-angle={angle}"])
        page = browser.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1).new_page()
        p = Player(page, session, device, label, campaign=campaign)
        try:
            row = result(p, journey(p))
            row["status"] = "fail" if p.errors else "pass"
        except Exception as exc:
            p.shot("failure")
            row = result(p, {"status": "fail", "error": f"{type(exc).__name__}: {exc}", "intents": p.intents})
        finally:
            browser.close()
    print(f"  {row['status'].upper()}: {label} ({len(row['checks'])} checks)"
          + (f" - {row.get('error') or row['console_errors']}" if row["status"] == "fail" else ""), flush=True)
    return row


def seed_campaign(seed_dir):
    """Setup only: the repository's level 6 Blackmarsh party, saved at the castle."""
    from tests.test_raven_integrated_api_and_combat import _make_l6_campaign
    _make_l6_campaign(seed_dir)


def differences(rows):
    """Every parity run must match the first in player intents and backend outcome."""
    done = [row for row in rows if "outcome" in row]
    return [f"{row['label']} differs from {done[0]['label']} in {key}"
            for row in done[1:] for key in ("intents", "outcome") if row[key] != done[0][key]]


def play(session, stage, yaws, *, workers, angle):
    """Slowest runs first; each run owns its browser, tab session and arena."""
    jobs = [("campaign", None)] if stage != "parity" else []
    if stage != "campaign":
        jobs += [(device, yaw) for device in ("keyboard", "mouse") for yaw in yaws]

    def job(item):
        device, yaw = item
        if device == "campaign":
            return run_tab(session, "keyboard", "campaign", campaign, campaign=True, angle=angle)
        return run_tab(session, device, f"{device}-yaw{yaw}", lambda p: fight(p, yaw), angle=angle)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(job, jobs))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", choices=("all", "parity", "campaign"), default="all")
    parser.add_argument("--yaws", type=int, nargs="+", default=[0, 1, 2, 3], choices=range(4))
    parser.add_argument("--frontend-port", type=int, default=3123)
    parser.add_argument("--backend-port", type=int, default=8123)
    parser.add_argument("--workers", type=int, default=5, help="Browsers to run side by side")
    parser.add_argument("--angle", default="swiftshader", help="Chromium ANGLE backend; d3d11/metal/gl use the GPU")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    (ROOT / "tmp").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="keyboard-seed-", dir=ROOT / "tmp") as scratch:
        seed = Path(scratch) / "data"
        seed_campaign(seed)
        with qa.environment(args.frontend_port, args.backend_port, case="keyboard-parity", seed_data=seed) as session:
            # One cold compile up front instead of one per waiting browser.
            urlopen(session["frontend"], timeout=120).read()
            rows = play(session, args.stage, args.yaws, workers=args.workers, angle=args.angle)
    mismatches = differences(rows)
    report = {"runs": rows, "mismatches": mismatches,
              "status": "pass" if rows and not mismatches and all(r["status"] == "pass" for r in rows) else "fail"}
    (OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for text in mismatches:
        print("  MISMATCH:", text)
    print(f"Keyboard journey {report['status'].upper()}: {sum(len(r['checks']) for r in rows)} checks over {len(rows)} runs. "
          f"Read the PNGs in {OUT}.")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
