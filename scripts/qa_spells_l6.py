"""Cast every level 6 spell through the ordinary interface (TKT-116).

Starts the disposable QA pair from scripts/qa.py (never :3000/:8000, never live
saves). Each case seeds a caster who learned the spell in a real level-up; every
later step is a click on a visible control or map tile. Backend reads are
read-only.

  uv run --project engine-backend --locked --group qa python scripts/qa_spells_l6.py
  ... --only combat:heal exploration:heal

PNGs and report.json go to tmp/visual-checks/l6-spells/ and must be read by the
operator; this script never certifies them as inspected.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import json
import math
from pathlib import Path
import re
import sys
from threading import Lock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "engine-backend"), str(ROOT / "engine-backend/tests")]
OUT = ROOT / "tmp/visual-checks/l6-spells"


def seed(surface, spell):
    """Runs in the QA backend: the same stages as tests/test_spell_closeout_l6.py."""
    import test_spell_closeout_l6 as closeout
    if surface == "combat" and spell in closeout.COMBAT:
        return closeout.ready(spell)[0]
    if surface == "exploration" and spell in closeout.EXPLORATION:
        return closeout.explorer(spell)[0]
    raise KeyError(spell)


class Table:
    def __init__(self, page, session):
        self.page, self.session, self.errors = page, session, []
        page.set_default_timeout(15_000)
        page.on("pageerror", lambda exc: self.errors.append(str(exc)))
        page.on("console", lambda msg: self.errors.append(msg.text) if msg.type == "error" else None)
        page.on("response", lambda r: self.errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

    def read(self):
        import qa
        for attempt in range(8):  # A busy machine can outlast the harness's 5 s read limit.
            try:
                return qa.read_browser_state(self.page, self.session)
            except OSError:
                if attempt == 7:
                    raise

    def idle(self):
        """The backend's latest settled revision is drawn."""
        for _ in range(500):
            state = self.read()
            shown = self.page.evaluate("() => ({...document.querySelector('canvas')?.dataset})")
            quiet = not state["playback"] and not self.page.locator("button:disabled", has_text="End Turn").count()
            if state["pending_decision"] and self.page.locator("dialog[open]").count():
                return state
            if state["mode"] != "combat" and quiet:
                self.page.wait_for_timeout(150)
                return state
            if (quiet and shown.get("playback") == "idle" and shown.get("sceneReady") == "true"
                    and int(shown.get("stateRevision", -1)) >= state["state_revision"]):
                return state
            self.page.wait_for_timeout(60)
        raise AssertionError("the scene did not settle")

    def shot(self, name):
        self.page.wait_for_timeout(350)
        self.page.screenshot(path=str(OUT / f"{name}.png"))

    def button(self, name):
        self.page.get_by_role("button", name=name, exact=True).filter(visible=True).first.click()

    def tile(self, state, x, y):
        box = self.page.locator("canvas").bounding_box()
        shown = self.page.evaluate("() => ({...document.querySelector('canvas').dataset})")
        zoom, yaw = float(shown["zoom"]), int(shown["yaw"]) * math.pi / 2 + math.pi / 4
        wx, wz = (x - (state["width"] - 1) / 2) * 1.5, (y - (state["height"] - 1) / 2) * 1.5
        self.page.mouse.click(
            box["x"] + box["width"] / 2 + zoom * (math.cos(yaw) * wx - math.sin(yaw) * wz),
            box["y"] + box["height"] / 2 + zoom * 18 / math.hypot(22, 18) * (math.sin(yaw) * wx + math.cos(yaw) * wz))

    def open_case(self, surface, spell):
        front = self.session["frontend"]
        self.page.goto(f"{front}/?adventure=drowned_mill&zoom=24", timeout=120_000)
        start = self.page.get_by_role("button", name="Continue", exact=True)
        start.or_(self.page.locator("h1", has_text=re.compile("."))).first.wait_for()
        if start.count():
            start.click()
        self.page.wait_for_function("() => sessionStorage.getItem('tactical-debug-query')", timeout=45_000)
        self.page.evaluate("""async ([back, path]) => {
            const id = {'X-Game-Session': sessionStorage.getItem('tactical-session-v1')};
            const now = await fetch(back + '/game/state', {headers: id});
            const r = await fetch(back + path, {method: 'POST', headers: {...id, 'X-Request-Id': crypto.randomUUID(),
                'X-Game-Incarnation': now.headers.get('X-Game-Incarnation'), 'If-Match': now.headers.get('X-State-Revision')}});
            if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
        }""", [self.session["backend"], f"/_qa/spells-l6/{surface}/{spell}"])
        self.page.reload()
        try:
            start.first.click(timeout=6000)
        except Exception:
            pass
        return self.idle()


def slots(state):
    return next((u["spell_slots_6"] for u in state["units"] if u["name"] == "Caster"), None)


def icon_of(table, label):
    """The drawn icon's file name and decoded width."""
    return table.page.evaluate("""async label => {
        const button = [...document.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === label);
        const node = [button, ...button.querySelectorAll('*')].find(n => getComputedStyle(n).backgroundImage.includes('url('));
        const src = button.querySelector('img')?.src ?? /url\\("?([^")]+)/.exec(node ? getComputedStyle(node).backgroundImage : '')?.[1];
        if (!src) return null;
        const image = new Image(); image.src = src; await image.decode();
        return {file: src.split('/').pop(), width: image.naturalWidth};
    }""", label)


def combat(table, spell):
    state = table.open_case("combat", spell)
    row = next(a for a in state["combat_actions"] if a["id"] == spell)
    before, logged, prompts = slots(state), len(state["combat_log"]), []
    if not table.page.get_by_role("button", name="Close panel", exact=True).count():
        table.page.get_by_role("button", name=re.compile(r"^Spells \d+$")).click()
    table.page.get_by_label("Spell level filter").select_option("6")
    icon = icon_of(table, row["label"])
    table.button(row["label"])
    state = table.idle()
    foes = [(u["position"]["x"], u["position"]["y"]) for u in state["units"] if u["controller"] == "ai" and not u["dead"]]
    shown = False
    for _ in range(12):
        if state["pending_decision"]:
            prompts.append(state["pending_decision"]["label"])
            table.shot(f"{spell}_prompt")
            shown = True
            option = next(o for o in state["pending_decision"]["options"] if o["id"] != "skip")
            table.page.locator("dialog[open]").get_by_role("button", name=option["label"], exact=True).first.click()
        elif state["armed_action_id"] != spell:
            break
        elif state["area_aim_tiles"] and not state["ability_tiles"]:
            aim = min(state["area_aim_tiles"], key=lambda p: min(abs(p["x"] - x) + abs(p["y"] - y) for x, y in foes))
            table.tile(state, aim["x"], aim["y"])
        else:
            if not shown:
                table.shot(f"{spell}_prompt")
                shown = True
            confirm = table.page.get_by_role("button", name=re.compile(r"^Confirm( area| \()"))
            if confirm.count() and confirm.first.is_enabled():
                confirm.first.click()
            elif state["attackable_unit_ids"]:
                wanted = state["attackable_unit_ids"][0]["unit_id"]
                spot = next(u["position"] for u in state["units"] if u["id"] == wanted)
                table.tile(state, spot["x"], spot["y"])
            else:
                aim = state["ability_tiles"][0]
                table.tile(state, aim["x"], aim["y"])
        table.page.wait_for_timeout(250)
        state = table.idle()
    table.shot(spell)
    caster = next(u for u in state["units"] if u["name"] == "Caster")
    return {"spell": spell, "surface": "combat", "prompts": prompts, "icon": icon, "before": before,
            "after": slots(state), "conc": caster["concentrating_ability"],
            "outcome": [e["text"] for e in state["combat_log"][logged:]]}


def exploration(table, spell):
    import test_spell_closeout_l6 as closeout
    state = table.open_case("exploration", spell)
    import l4_closeout_support as support
    prompts = []
    name = f"{spell}_exploration" if spell in closeout.COMBAT else spell
    for step in closeout.EXPLORATION[spell][0]:
        ending = support.CASTER_ID + step.format(ally=support.ALLY_ID)
        action = next(a for a in state["world"]["actions"] if a["id"] == f"spell-w5:{spell}:{ending}")
        assert action["enabled"], action
        prompts.append(action["label"])
        target = table.page.get_by_role("button", name=action["label"]).filter(visible=True).first
        section = table.page.locator("details:not([open]) > summary", has_text="Utility spells")
        if not target.count() and section.count():
            section.click()
        target.scroll_into_view_if_needed()
        table.shot(f"{name}_prompt")
        with table.page.expect_response(lambda r: r.request.method == "POST" and "/game/" in r.url):
            target.click()
        state = table.idle()
    fresh = state["world"]["log_new"]
    spoken = table.page.get_by_text((fresh or [state["world"]["title"]])[0][:60], exact=False).filter(visible=True)
    if spoken.count():
        spoken.last.scroll_into_view_if_needed()
    table.shot(name)
    resources = table.page.evaluate("""async url => (await fetch(url, {headers: {
        'X-Game-Session': sessionStorage.getItem('tactical-session-v1')}})).json()""",
        table.session["backend"] + "/_qa/resources")
    caster = next(u for u in resources.values() if u["name"] == "Caster")
    return {"spell": spell, "surface": "exploration", "prompts": prompts, "before": 1,
            "after": caster["spell_slots_6"], "outcome": fresh}


def main():
    import qa
    import test_spell_closeout_l6 as closeout
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="*", help="surface:spell cases")
    parser.add_argument("--port", type=int, default=3116)
    parser.add_argument("--attach", action="store_true", help="use a running `qa.py --serve` on --port / --port + 5000")
    parser.add_argument("--workers", type=int, default=2, help="browsers at once; each one draws a full 3D scene")
    parser.add_argument("--angle", default="swiftshader", help="`d3d11` draws on the GPU and is much faster on Windows")
    parser.add_argument("--unfinished", action="store_true", help="skip cases the report already marks ok")
    args = parser.parse_args()
    cases = args.only or [f"combat:{s}" for s in closeout.COMBAT] + [f"exploration:{s}" for s in closeout.EXPLORATION]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "report.json"
    report = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if args.unfinished:
        cases = [case for case in cases if not report.get(case, {}).get("ok")]
    lock = Lock()

    def play(batch):
        with sync_playwright() as driver:
            for case in batch:
                browser = driver.chromium.launch(args=[f"--use-angle={args.angle}"])
                surface, spell = case.split(":")
                page = browser.new_context(viewport={"width": 1280, "height": 720}).new_page()
                table = Table(page, session)
                try:
                    row = (combat if surface == "combat" else exploration)(table, spell)
                    row["ok"] = row["before"] == 1 and row["after"] == 0 and bool(row["outcome"]) and not table.errors
                except Exception as exc:
                    row = {"spell": spell, "surface": surface, "ok": False, "failure": str(exc)[:600]}
                    try:
                        table.shot(f"{spell}_failure")
                    except Exception:
                        pass  # The browser page itself crashed; the row already records it.
                with lock:
                    report[case] = row | {"errors": table.errors}
                    print(case, "ok" if row["ok"] else json.dumps(report[case])[:900], flush=True)
                    path.write_text(json.dumps(dict(sorted(report.items())), indent=1, ensure_ascii=False) + "\n",
                                    encoding="utf-8")
                browser.close()

    server = (nullcontext({"frontend": f"http://127.0.0.1:{args.port}", "backend": f"http://127.0.0.1:{args.port + 5000}"})
              if args.attach else qa.environment(args.port, args.port + 5000))
    with server as session, ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(play, [cases[n::args.workers] for n in range(args.workers)]))
    return 0 if all(report.get(case, {}).get("ok") for case in cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
