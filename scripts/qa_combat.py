"""Seeded combat presentation smoke using normal HUD intents and read-only state."""
import json
import math
import re
import time
from pathlib import Path
from urllib.parse import urlparse

from qa_fixtures import CAMERA, CASES
from qa_report import record_evidence


def smoke(session, report, case, *, browser=None):
    from contextlib import nullcontext
    from playwright.sync_api import sync_playwright, expect, TimeoutError as PlaywrightTimeoutError
    from qa import read_browser_state
    def open_panel(page, name):
        button = page.get_by_role('button', name=re.compile('^' + name + r' \d+$'))
        if button.get_attribute('aria-expanded') != 'true':
            button.click()
    def resume_initiative(page):
        page.get_by_role('button', name='Continue', exact=True).click()
        current = page.get_by_role('button', name='Continue current adventure', exact=True)
        order = page.get_by_role('region', name='Initiative order')
        # Initial state recovery may finish before or after Credits is dismissed.
        expect(current.or_(order).first).to_be_visible(timeout=15000)
        if current.is_visible():
            try:
                current.click(timeout=2000)
            except PlaywrightTimeoutError:
                # Live-session restoration can replace the menu between the
                # visibility check and click. Only accept the actual combat UI.
                expect(order).to_be_visible(timeout=15000)
        expect(order).to_be_visible(timeout=15000)
    report.update({"case": case, "fixture": case, "seed": CASES[case]["seed"],
                   "seed_note": "Injected RNG owns spawn and dice; named case is test-only.",
                   "viewport": CAMERA["viewport"], "camera": {"yaw": CAMERA["yaw"], "zoom": CAMERA["zoom"]},
                   "session": session, "expected": CASES[case]["expected"], "milestones": []})
    pw_ctx = nullcontext(None) if browser is not None else sync_playwright()
    with pw_ctx as playwright:
        owned_browser = browser is None
        active_browser = browser if browser is not None else playwright.chromium.launch(
            headless=True, args=["--use-angle=swiftshader"]
        )
        context = active_browser.new_context(viewport=CAMERA["viewport"], device_scale_factor=1)
        page = context.new_page()
        allowed = {urlparse(session[k]).port for k in ("frontend", "backend")}
        def guard(route):
            url = urlparse(route.request.url)
            if url.hostname in {"localhost", "127.0.0.1", "::1"} and url.port not in allowed:
                report["console_errors"].append("Blocked non-QA request: " + route.request.url)
                route.abort()
            else:
                route.continue_()
        page.route("**/*", guard)
        page.on("pageerror", lambda exc: report["console_errors"].append(str(exc)))
        page.on("console", lambda msg: report["console_errors"].append(msg.text) if msg.type == "error" else None)
        page.on("request", lambda req: report["requests"].append({"method": req.method, "url": req.url, "body": req.post_data}) if "/game/" in req.url else None)
        def response(res):
            if "/game/" in res.url:
                try:
                    body = res.json()
                except Exception as exc:
                    body = {"unavailable": str(exc)}
                report["responses"].append({"url": res.url, "status": res.status, "body": body})
        page.on("response", response)
        try:
            report["stage"] = "browser"
            page.goto(session["frontend"] + "/?check=fixture&yaw=0&zoom=24", timeout=60000)
            page.get_by_role("button", name="Continue", exact=True).click()
            if case == 'keyboard-parity':
                # One keyboard-only run; qa_keyboard_journey.py owns the mouse and yaw matrix.
                from qa_keyboard_journey import Player, fight
                label = f"qa-{session['frontend_port']}-keyboard-parity"
                player = Player(page, session, 'keyboard', label)
                fight(player, 0)
                report['steps'] += player.checks
                report['milestones'] += [{'yaw': 0, 'screenshot': path} for path in player.shots]
                assert not report['console_errors'], report['console_errors']
                record_evidence(report, 'hud_interaction', 'pass',
                                'Deployment, movement, attacks, a decision and a ground cast used only keyboard input.',
                                driver='playwright_python')
                return
            if case == 'f4-lighting':
                from qa_f4_case import exercise
                exercise(page, session, report)
                assert not report['console_errors'], report['console_errors']
                return
            if case == 'f3-spells':
                from qa_f3_case import exercise
                exercise(page, session, report)
                assert not report['console_errors'], report['console_errors']
                return
            if case == 'f2-rewards':
                from qa_f2_case import exercise
                exercise(page, session, report)
                assert not report['console_errors'], report['console_errors']
                return
            if case == 'c2-access':
                from qa_c2_cases import access
                access(page, session, report)
                assert not report['console_errors'], report['console_errors']
                return
            if case in {'reliability-supplies', 'reliability-capacity'}:
                from qa_r3_cases import exercise
                exercise(page, session, report, case)
                assert not report['console_errors'], report['console_errors']
                return
            if case in {'short-rest', 'level-four-advancement', 'reliability-settlement'}:
                from qa_exploration_cases import exercise
                ready_label = {'short-rest': 'Short rest (1 hour)', 'level-four-advancement': 'Level up Barbarian',
                               'reliability-settlement': 'Settle up with Bettan'}[case]
                expect(page.get_by_role('button', name=ready_label, exact=True)).to_be_visible(timeout=15000)
                exercise(page, session, report, case)
                assert not report['console_errors'], report['console_errors']
                return
            canvas = page.locator("canvas")
            expect(canvas).to_have_attribute('data-scene-ready', 'true', timeout=15000)
            initial = read_browser_state(page, session)
            if case in {'c1-sorcerer', 'c1-paladin', 'c1-ranger'}:
                from qa_c1_spr_cases import exercise
                exercise(page, session, report, case)
                assert not report['console_errors'], report['console_errors']
                return
            expected_sprites = sum(not unit.get("concealed", False) for unit in initial["units"])
            # Formation deliberately hides combat controls, including rotation.
            yaws = (0,) if case == 'initiative-ties' else (0, 3, 2, 1)
            for step, yaw in enumerate(yaws):
                if step:
                    page.get_by_role("button", name="Rotate CW (E)", exact=True).click()
                expect(canvas).to_have_attribute("data-yaw", str(yaw), timeout=15000)
                expect(canvas).to_have_attribute("data-scene-ready", "true", timeout=15000)
                expect(canvas).to_have_attribute("data-playback", "idle")
                expect(canvas).to_have_attribute("data-zoom", "24")
                expect(canvas).to_have_attribute("data-asset-errors", "[]")
                expect(canvas).to_have_attribute("data-assets-pending", "0")
                assert int(canvas.get_attribute("data-sprites-mounted")) >= expected_sprites
                path = str(Path(report["screenshot_target"]).with_name(f"qa-{session['frontend_port']}-{case}-yaw{yaw}.png"))
                page.screenshot(path=path, timeout=30000)
                report["milestones"].append({"yaw": yaw, "screenshot": path, "readiness": canvas.evaluate("el => ({...el.dataset})")})
            hero_name = next(u['name'] for u in initial['units'] if u['id'] == 'fighter-1')
            if initial["selected_unit_id"] != "fighter-1":
                page.get_by_role("button", name=hero_name + " portrait", exact=True).click()
            expect(page.get_by_role("button", name=hero_name + " portrait", exact=True)).to_have_attribute("aria-pressed", "true")
            if case == 'reliability-healing':
                open_panel(page, 'Abilities')
                with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
                    page.get_by_role('button', name='Second Wind', exact=True).click()
                expect(canvas).to_have_attribute('data-playback', 'idle', timeout=15000)
                after = read_browser_state(page, session)
                hero = next(u for u in after['units'] if u['id'] == 'fighter-1')
                assert hero['hp'] == 10 and not hero['bonus_available']
                text = 'Second Wind 1d10+1 = 10+1 = 11 rolled; 9 HP restored'
                assert any(row['text'] == text for row in after['combat_log'])
                expect(page.get_by_text(text, exact=True)).to_be_visible()
                report['steps'].append('Use Second Wind through Abilities; verify d10 roll, capped restoration and spent Bonus Action.')
            elif case == "initiative-ties":
                with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
                    page.get_by_role('button', name='Confirm formation', exact=True).click()
                tied = read_browser_state(page, session)
                assert tied['initiative_ties'] == [['cleric-1', 'mage-1']]
                mage_name = next(u['name'] for u in tied['units'] if u['id'] == 'mage-1')
                page.get_by_role('button', name=f'Move {mage_name} earlier', exact=True).click()
                with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
                    page.get_by_role('button', name='Confirm turn order', exact=True).click()
                page.wait_for_function("""() => {
                    const canvas = document.querySelector('canvas');
                    return canvas?.dataset.playback === 'idle' &&
                        [...document.querySelectorAll('button')].some(b => b.textContent === 'End Turn' && !b.disabled);
                }""")
                started = read_browser_state(page, session)
                order = [u['unit_id'] for u in started['initiative_order']]
                assert order.index('mage-1') < order.index('cleric-1')
                assert not started['deployment_pending'] and not started['initiative_ties']
                # Leave the diagnostic query without mutating gameplay, then
                # use the normal Credits/Menu flow to retain the live session.
                page.evaluate("history.replaceState(null, '', '/')")
                resume_initiative(page)
                page.wait_for_function("sessionStorage.getItem('tactical-active-game') === '1'")
                page.reload()
                resume_initiative(page)
                resumed = read_browser_state(page, session)
                assert resumed['initiative_order'] == started['initiative_order']
                assert resumed['active_unit_id'] == started['active_unit_id']
                with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
                    page.get_by_role('button', name='End Turn', exact=True).click()
                deadline = time.monotonic() + 45
                while time.monotonic() < deadline:
                    advanced = read_browser_state(page, session)
                    player_turn = any(u['id'] == advanced['active_unit_id'] and u['controller'] == 'player'
                                      for u in advanced['units'])
                    if player_turn and not advanced['playback'] and canvas.get_attribute('data-playback') == 'idle' and int(canvas.get_attribute('data-state-revision')) >= advanced['state_revision']:
                        break
                    page.wait_for_timeout(100)
                else:
                    raise AssertionError('Enemy turns did not settle to the next player within 45 seconds')
                assert advanced['active_unit_id'] != resumed['active_unit_id'] or advanced['round_number'] > resumed['round_number']
                report['steps'].append('Confirm formation; reorder tied heroes; confirm; refresh preserves Initiative; end the active turn and settle enemy playback to the next player.')
            elif case == "move-and-settle":
                before = read_browser_state(page, session)
                hero = next(u for u in before["units"] if u["id"] == "fighter-1")
                target = {"x": hero["position"]["x"], "y": hero["position"]["y"] - 1}
                assert target in before["reachable_tiles"]
                box = canvas.bounding_box()
                # Independent projection of the requested ground tile for the
                # fixed QA camera. This chooses no path or legal destination.
                wx = (target["x"] - (before["width"] - 1) / 2) * 1.5
                wz = (target["y"] - (before["height"] - 1) / 2) * 1.5
                yaw = math.pi / 2 + math.pi / 4
                sx = box["x"] + box["width"] / 2 + 24 * (math.cos(yaw) * wx - math.sin(yaw) * wz)
                sy = box["y"] + box["height"] / 2 + 24 * 18 / math.hypot(22, 18) * (math.sin(yaw) * wx + math.cos(yaw) * wz)
                with page.expect_response(lambda res: "/game/action" in res.url and '"settle_move"' in (res.request.post_data or ""), timeout=15000):
                    page.mouse.click(sx, sy)
                expect(canvas).to_have_attribute("data-playback", "idle", timeout=15000)
                expect(canvas).to_have_attribute("data-scene-ready", "true")
                after = read_browser_state(page, session)
                changed = next(u for u in after["units"] if u["id"] == "fighter-1")
                assert {"x": changed["position"]["x"], "y": changed["position"]["y"]} == target
                assert changed["movement_remaining"] == hero["movement_remaining"] - 1
                assert after["playback"] is None and not after["show_deployment_zone"]
                report["steps"].append("Ground tile click → normal move response → automatic settle_move; position, movement and deployment agree.")
                record_evidence(report, "pointer_hit_testing", "pass", "Ground-plane click produced the requested backend tile and settled movement at yaw 1.", driver="playwright_python")
            elif case in {"deployment-south", "dash-resource"}:
                before = read_browser_state(page, session)
                hero = next(u for u in before["units"] if u["id"] == "fighter-1")
                open_panel(page, 'Actions')
                page.get_by_role("button", name="Dash", exact=True).click()
                expect(page.get_by_role("button", name="Dash", exact=True)).to_be_disabled()
                after = read_browser_state(page, session)
                changed = next(u for u in after["units"] if u["id"] == "fighter-1")
                assert not changed["action_available"]
                assert changed["movement_remaining"] == hero["movement_remaining"] + hero["speed_feet"] // 5
                report["steps"].append("Fighter portrait → Dash; backend confirms spent Action and added Speed movement.")
            elif case == "status-spells":
                page.get_by_role("button", name="Wizard portrait", exact=True).click()
                expect(page.get_by_role("button", name="Wizard portrait", exact=True)).to_have_attribute('aria-pressed', 'true')
                open_panel(page, 'Spells')
                page.get_by_role("button", name="Sleep", exact=True).click()
                box = canvas.bounding_box()
                with page.expect_response(lambda res: "/game/action" in res.url):
                    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                expect(page.get_by_role("button", name="Confirm (3)", exact=True)).to_be_enabled()
                page.get_by_role("button", name="Confirm (3)", exact=True).click()
                expect(canvas).to_have_attribute("data-playback", "idle", timeout=15000)
                after = read_browser_state(page, session)
                assert all("incapacitated" in u["conditions"] for u in after["units"] if u["controller"] == "ai")
                assert next(u for u in after["units"] if u["id"] == "mage-1")["spell_slots_1"] == 9
                report["steps"].append("Wizard → Sleep → center tile preview → Confirm; three targets Incapacitated, one slot spent.")
                record_evidence(report, "pointer_hit_testing", "pass", "Center tile click produced Sleep preview and normal cast confirmation.", driver="playwright_python")
            elif case in {'c2-orb','c2-breath','c2-protection'}:
                from qa_c2_cases import selected_spell
                selected_spell(page, session, report)
            elif case.startswith(('c2-spells-','c2-web-')):
                from qa_c2_cases import exercise
                exercise(page, session, report)
            elif case == 'c2-shield':
                from qa_c2_cases import shield
                shield(page, session, report)
            elif case == 'barbarian-level-four':
                open_panel(page, 'Abilities')
                before = read_browser_state(page, session)
                old = next(u for u in before['units'] if u['id'] == 'fighter-1')
                with page.expect_response(lambda res: res.url.endswith('/game/action') and res.request.method == 'POST'):
                    page.get_by_role('button', name='Rage', exact=True).click()
                after = read_browser_state(page, session)
                changed = next(u for u in after['units'] if u['id'] == 'fighter-1')
                assert changed['feature_uses']['rage'] == old['feature_uses']['rage'] - 1
                assert not changed['bonus_available']
                report['steps'].append('Barbarian Rage spends one use and the Bonus Action.')
            elif case == 'combat-controls':
                from qa_controls_case import exercise
                exercise(page, session, report)
            elif case == 'action-surge-demo':
                open_panel(page, 'Abilities')
                page.get_by_role("button", name="Action Surge", exact=True).click()
                expect(page.get_by_role("button", name="Action Surge", exact=True)).to_be_disabled()
                after = read_browser_state(page, session)
                hero = next(u for u in after["units"] if u["id"] == "fighter-1")
                assert hero['extra_action'] and not hero['action_available']
                assert hero['feature_uses']['action_surge'] == 0
            else:
                raise ValueError(f'No automated HUD journey for {case}; use its dedicated presentation driver')
            record_evidence(report, "hud_interaction", "pass", "Credits, four camera yaws and Fighter selection used normal HUD buttons; case action verified against backend.", driver="playwright_python")
            report["actual"] = read_browser_state(page, session)
            assert not report["console_errors"], report["console_errors"]
        finally:
            try:
                page.screenshot(path=report["screenshot_target"], timeout=30000)
                report["screenshot"] = report["screenshot_target"]
            except Exception as exc:
                report["artifact_errors"].append(f"Screenshot: {exc}")
            finally:
                context.close()
                if owned_browser:
                    active_browser.close()
