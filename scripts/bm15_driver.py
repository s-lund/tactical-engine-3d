"""BM15 journey driver: one persistent Chromium page on dedicated QA services.

The operator (the agent) chooses every action. Commands only perform ordinary
UI input (role/name clicks, select options, key presses, ground-tile clicks
through the fixed default camera) or read-only inspection (DOM text, the
active campaign projection, screenshots). No state injection, forced clicks,
enemy removal or grants. Refuses the live 3000/8000 services.

Usage: uv run --project engine-backend --group qa python scripts/bm15_driver.py \
           --frontend http://127.0.0.1:3038 --backend http://127.0.0.1:8038 --port 8098
Then POST JSON commands to http://127.0.0.1:8098/ (see `handle`).
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import math
from pathlib import Path
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "tmp/visual-checks"
LOG = ROOT / "tmp/bm15-driver-log.jsonl"


class Driver:
    def __init__(self, frontend, backend, width, height):
        from playwright.sync_api import sync_playwright
        for url in (frontend, backend):
            if url.rstrip('/').endswith((':3000', ':8000')):
                raise SystemExit("Refusing the live game services")
        self.frontend, self.backend = frontend, backend
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()
        self.context = self.browser.new_context(viewport={"width": width, "height": height})
        self.page = self.context.new_page()
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        self.page.goto(frontend)

    # ---- read-only inspection -------------------------------------------
    def session_id(self):
        return self.page.evaluate("sessionStorage.getItem('tactical-session-v1')")

    def campaign(self):
        request = Request(self.backend + "/campaigns/active", headers={"X-Game-Session": self.session_id() or ""})
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode())

    def ui(self):
        return self.page.evaluate("""() => ({
          h1: document.querySelector('h1')?.textContent ?? null,
          header: document.querySelector('.campaign-header')?.innerText ?? null,
          paragraphs: [...document.querySelectorAll('[aria-label="Scene description"] p')].map(p => p.textContent),
          just_now: [...document.querySelectorAll('[aria-label="Just now"] p')].map(p => p.textContent),
          controls: [...document.querySelectorAll('[aria-label="Scene controls"] button')].map(b => (b.disabled ? '[x] ' : '') + b.textContent),
          dialog: [...document.querySelectorAll('dialog[open]')].map(d => d.innerText.slice(0, 1500)),
          alert: document.querySelector('[role=alert]')?.textContent ?? null,
          buttons: document.querySelector('.campaign-shell') ? [] : [...document.querySelectorAll('button')].filter(b => b.offsetParent).map(b => (b.disabled ? '[x] ' : '') + (b.getAttribute('aria-label') || b.textContent)).slice(0, 80),
        })""")

    def combat(self):
        view = self.campaign()
        state = view.get("combat")
        if not state:
            return {"mode": view["view"]["mode"], "location": view["view"]["location"],
                    "accept_defeat": view["view"].get("accept_defeat")}
        units = [dict(id=u["id"], name=u.get("name"), side=u["controller"], hp=f"{u['hp']}/{u['hp_max']}",
                      at=(u["position"]["x"], u["position"]["y"]), cond=u.get("conditions"),
                      move=u.get("movement_remaining"), act=u.get("action_available"),
                      bonus=u.get("bonus_action_available"),
                      slots=(u.get("spell_slots_1"), u.get("spell_slots_2")))
                 for u in state["units"] if not u.get("dead") or u["controller"] == "player"]
        return dict(round=state.get("round_number"), active=state.get("active_unit_id"),
                    selected=state.get("selected_unit_id"), armed=state.get("armed_action_id"),
                    deployment=state.get("deployment_pending"), outcome=state.get("outcome"),
                    playback=bool(state.get("playback")), units=units,
                    reachable=len(state.get("reachable_tiles") or []),
                    attackable=[a["unit_id"] for a in state.get("attackable_unit_ids") or []],
                    log=[row.get("text", row) if isinstance(row, dict) else row for row in (state.get("combat_log") or [])[-8:]],
                    accept_defeat=view["view"].get("accept_defeat"), size=(state["width"], state["height"]))

    # ---- ordinary input ---------------------------------------------------
    def settle(self, timeout=20):
        deadline = time.monotonic() + timeout
        self.page.wait_for_timeout(250)
        while time.monotonic() < deadline:
            busy = self.page.evaluate("""() => {
              const c = document.querySelector('canvas');
              const pending = [...document.querySelectorAll('button')].some(b => b.getAttribute('aria-busy') === 'true');
              return (c && c.getAttribute('data-playback') && c.getAttribute('data-playback') !== 'idle') || pending;
            }""")
            if not busy:
                break
            self.page.wait_for_timeout(200)
        try:
            self.page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:
            pass
        self.page.wait_for_timeout(300)

    def click(self, name, role="button", exact=False, nth=0, within=None):
        scope = self.page.locator(within) if within else self.page
        target = scope.get_by_role(role, name=name, exact=exact).nth(nth)
        target.click(timeout=8000)
        self.settle()

    def select(self, label, value):
        self.page.get_by_label(label, exact=True).select_option(value, timeout=8000)
        self.settle()

    def fill(self, text, label=None, selector=None):
        target = self.page.get_by_label(label, exact=True) if label else self.page.locator(selector).first
        target.fill(text, timeout=8000)
        self.settle()

    def key(self, key):
        self.page.keyboard.press(key)
        self.settle()

    def tile(self, x, y, steps=0):
        state = self.campaign()["combat"]
        box = self.page.locator("canvas").first.bounding_box()
        # Independent projection of a ground tile through IsometricCamera:
        # azimuth steps*90+45 degrees, elevation atan(18/22), orthographic zoom
        # 24 * layoutScale. It chooses no path or legal target.
        inset = self.page.viewport_size["height"] - box["height"]
        zoom = 24 * box["height"] / max(1, box["height"] + max(0, inset - 200))
        wx = (x - (state["width"] - 1) / 2) * 1.5
        wz = (y - (state["height"] - 1) / 2) * 1.5
        yaw = steps * math.pi / 2 + math.pi / 4
        sx = box["x"] + box["width"] / 2 + zoom * (math.cos(yaw) * wx - math.sin(yaw) * wz)
        sy = box["y"] + box["height"] / 2 + zoom * 18 / math.hypot(22, 18) * (math.sin(yaw) * wx + math.cos(yaw) * wz)
        self.page.mouse.click(sx, sy)
        self.settle()
        return [round(sx), round(sy)]

    def shot(self, name, full_page=False):
        SHOTS.mkdir(parents=True, exist_ok=True)
        path = SHOTS / f"bm15-{name}.png"
        self.page.screenshot(path=str(path), full_page=full_page)
        return str(path)

    def viewport(self, width, height):
        self.page.set_viewport_size({"width": width, "height": height})
        self.page.wait_for_timeout(600)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend", required=True)
    parser.add_argument("--backend", required=True)
    parser.add_argument("--port", type=int, default=8098)
    parser.add_argument("--width", type=int, default=1366)
    parser.add_argument("--height", type=int, default=768)
    args = parser.parse_args()
    driver = Driver(args.frontend, args.backend, args.width, args.height)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            command = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
            op = command.pop("op")
            try:
                driver.errors.clear()
                if op in {"click", "select", "key", "tile", "viewport", "shot", "goto", "wait", "fill"}:
                    with LOG.open("a", encoding="utf-8") as log:
                        log.write(json.dumps({"t": time.time(), "op": op, **command}) + "\n")
                if op == "goto":
                    driver.page.goto(command["url"]); driver.settle(); result = None
                elif op == "wait":
                    driver.page.wait_for_timeout(int(command.get("ms", 1000))); driver.settle(); result = None
                elif op == "eval":
                    result = driver.page.evaluate(command["js"])
                else:
                    result = getattr(driver, op)(**command)
                body = {"ok": True, "result": result, "errors": list(driver.errors)}
                if op in {"click", "select", "key", "tile", "wait", "goto", "fill"}:
                    body["ui"] = driver.ui()
            except Exception as exc:  # Report, never retry or force.
                body = {"ok": False, "error": f"{type(exc).__name__}: {exc}"[:2000], "ui": driver.ui()}
            payload = json.dumps(body, default=str).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    server = HTTPServer(("127.0.0.1", args.port), Handler)
    print(f"BM15 driver ready on {args.port}", flush=True)
    try:
        server.serve_forever()
    finally:
        driver.browser.close()
        driver.pw.stop()


if __name__ == "__main__":
    main()
