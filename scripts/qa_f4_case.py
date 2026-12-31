"""Normal UI light controls from an explicitly seeded dark-location fixture."""
import re
import time
from pathlib import Path

from qa_canvas import SETTLE_MS


def exercise(page, session, report):
    from playwright.sync_api import expect
    from qa import read_browser_state
    from qa_report import record_evidence
    click = lambda text: page.get_by_role('button', name=text, exact=True).click()
    read = lambda: read_browser_state(page, session)
    # Wait for ?check=fixture POST /game/init to render the exploration HUD
    # before reading world state or capturing f4-dark.png (hosted CI run 47484999479).
    expect(page.get_by_text('Light and supplies', exact=True)).to_be_visible()
    assert read()['world']['dark_without_light']
    page.screenshot(path=str(Path(report['screenshot_target']).with_name('f4-dark.png')), timeout=SETTLE_MS)
    page.get_by_text('Light and supplies', exact=True).click()
    click("Unpack light supplies: Dungeoneer's Pack (Ada)")
    expect(page.get_by_role('button', name='Light Torch (Ada) — Bonus Action')).to_be_disabled()
    page.get_by_text('Equipment & loot', exact=True).click()
    page.locator('summary').filter(has_text=re.compile(r'^Ada ·')).click()
    page.get_by_label('Ada set 1 main hand', exact=True).select_option('flail')
    page.get_by_label('Ada set 1 off hand', exact=True).select_option('torch')
    page.get_by_text('Equipment & loot', exact=True).click()
    click('Light Torch (Ada) — Bonus Action')
    before = read()
    assert not before['world']['dark_without_light']
    assert 'Light bearers: Ada' in before['world']['description']
    page.screenshot(path=str(Path(report['screenshot_target']).with_name('f4-supplies.png')), timeout=SETTLE_MS)
    click(next(a['label'] for a in before['world']['actions'] if a['id'] == 'travel:loc.m4'))
    expect(page.locator('canvas')).to_have_attribute('data-scene-ready', 'true')
    assert read()['bright_light_tiles']
    for yaw in range(2):
        page.screenshot(path=str(Path(report['screenshot_target']).with_name(f'f4-map-yaw{yaw}.png')), timeout=SETTLE_MS)
        if yaw == 0:
            page.keyboard.press('e')
    click('Confirm formation')

    def settle(ready, timeout=20):
        # The click only sends the intent; wait for the backend to apply it
        # (hosted CI exposed this read-before-response race after BM12).
        deadline = time.monotonic() + timeout
        while True:
            state = read()
            if ready(state) or time.monotonic() > deadline:
                return state
            page.wait_for_timeout(100)

    state = settle(lambda s: not s['deployment_pending'])
    for _ in range(5):
        state = settle(lambda s: s['pending_decision'] or s['active_unit_id'])
        if not state['pending_decision']:
            break
        decision = state['pending_decision']['id']
        click('Skip')
        settle(lambda s, decision=decision: (s['pending_decision'] or {}).get('id') != decision)
    assert settle(lambda s: s['active_unit_id'] == 'f4-0')['active_unit_id'] == 'f4-0'
    click('Torch (held)')
    click('Cancel')
    assert next(u for u in read()['units'] if u['id'] == 'f4-0')['action_available']
    page.get_by_role('button', name=re.compile(r'^Extinguish Torch')).click()
    # The same read-before-response race as formation (hosted CI, BM21 commit 003fc2c).
    state = settle(lambda s: s['world']['dark_without_light'])
    assert not state['bright_light_tiles'] and state['world']['dark_without_light']
    ada = next(u for u in state['units'] if u['id'] == 'f4-0')
    assert not ada['action_available'] and ada['bonus_available']
    assert not any(u['controller'] == 'ai' for u in state['units'])
    page.screenshot(path=str(Path(report['screenshot_target']).with_name('f4-extinguished.png')), timeout=SETTLE_MS)
    click('Light Torch (Ada) — Bonus Action')
    state = settle(lambda s: not s['world']['dark_without_light'])
    assert state['bright_light_tiles'] and not state['world']['dark_without_light']
    ada = next(u for u in state['units'] if u['id'] == 'f4-0')
    assert not ada['action_available'] and not ada['bonus_available']
    assert any(u['controller'] == 'ai' for u in state['units'])
    page.screenshot(path=report['screenshot_target'], timeout=SETTLE_MS)
    report['actual'] = {'location': state['world']['location_name'], 'lit': True, 'action': False, 'bonus': False}
    report['steps'].extend(['Unpack actual starting pack', 'Equip flail and off-hand torch',
        'Light torch in darkness', 'Enter authored Winch Head and rotate camera',
        'Confirm formation and skip Alert swaps', 'Cancel torch targeting without spend',
        'Extinguish: Action spent and distant enemy hidden', 'Relight: Bonus Action spent and enemy visible'])
    record_evidence(report, 'hud_interaction', 'pass', 'All light controls used through ordinary UI.', driver='playwright_python')
    record_evidence(report, 'canvas_visual', 'blocked', 'Screenshots require manual inspection.', driver='Playwright Chromium')
    record_evidence(report, 'pointer_hit_testing', 'blocked', 'Torch target clicks are covered by backend tests, not this UI case.', driver='Playwright Chromium')
