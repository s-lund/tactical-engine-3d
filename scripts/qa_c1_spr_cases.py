"""HUD consumers for Sorcerer, Devotion and Hunter; SRD 5.2, root NOTICE."""
import re
from pathlib import Path

from qa_canvas import SETTLE_MS


def exercise(page, session, report, case):
    from playwright.sync_api import expect
    from qa import read_browser_state
    from qa_report import record_evidence
    canvas = page.locator('canvas')

    def panel(name):
        button = page.get_by_role('button', name=re.compile('^' + name + r' \d+$'))
        if button.get_attribute('aria-expanded') != 'true':
            button.click()

    def target_center():
        expect(page.get_by_role('button', name='Cancel', exact=True)).to_be_visible()
        close = page.get_by_role('button', name='Close panel', exact=True)
        if close.is_visible():
            close.click()
        # HUD expansion resizes R3F asynchronously. Its camera must agree with
        # the new drawing area before converting a ground tile to a pointer.
        page.wait_for_function('''() => {
            const canvas = document.querySelector('canvas');
            const height = canvas.getBoundingClientRect().height;
            const expected = 24 * height / Math.max(1, height + Math.max(0, innerHeight-height-200));
            return Math.abs(Number(canvas.dataset.zoom)-expected) < 0.01;
        }''')
        box = canvas.bounding_box()
        zoom = float(canvas.get_attribute('data-zoom'))
        # Inside the target's far quarter, clear of the nearer heroes' billboards.
        page.mouse.click(box['x'] + box['width']/2, box['y'] + box['height']/2 - zoom * 0.34)

    if case == 'c1-sorcerer':
        panel('Spells')
        page.get_by_role('button', name='Fire Bolt', exact=True).click()
        target_center()
        expect(page.get_by_role('spinbutton')).to_be_visible()
        page.screenshot(path=str(Path(report['screenshot_target']).with_name('c1-empowered-dice.png')), timeout=SETTLE_MS)
        page.get_by_role('spinbutton').fill('1')
        page.get_by_role('button', name='Reroll selected dice', exact=True).click()
        expect(page.get_by_role('spinbutton')).not_to_be_visible()
    elif case == 'c1-paladin':
        page.get_by_role('button', name='Longsword', exact=True).click()
        target_center()
        page.get_by_role('button', name='Imbue Longsword', exact=True).click()
        page.get_by_role('button', name='Radiant', exact=True).click()
        expect(page.get_by_role('button', name='Radiant', exact=True)).not_to_be_visible()
    else:
        page.get_by_role('button', name='Longbow', exact=True).click()
        target_center()
        page.get_by_role('button', name='Use Slow', exact=True).click()
        expect(page.get_by_role('button', name='Second skeleton', exact=True)).to_be_visible()
        page.screenshot(path=str(Path(report['screenshot_target']).with_name('c1-horde-choice.png')), timeout=SETTLE_MS)
        page.get_by_role('button', name='Second skeleton', exact=True).click()
        expect(page.get_by_role('button', name='Second skeleton', exact=True)).not_to_be_visible()
        page.get_by_role('button', name='Use Slow', exact=True).click()
    expect(page.get_by_role('button', name='End Turn', exact=True)).to_be_enabled()
    expect(canvas).to_have_attribute('data-playback', 'idle')
    if case == 'c1-paladin':
        panel('Abilities')
        page.get_by_role('button', name='Divine Sense', exact=True).click()
        expect(page.get_by_role('button', name='Divine Sense', exact=True)).to_be_disabled()
        expect(page.get_by_role('button', name='End Turn', exact=True)).to_be_enabled()
        expect(canvas).to_have_attribute('data-playback', 'idle')
    close = page.get_by_role('button', name='Close panel', exact=True)
    if close.is_visible():
        close.click()
    after = read_browser_state(page, session)
    actor = next(u for u in after['units'] if u['id'] == case.removeprefix('c1-'))
    if case == 'c1-sorcerer':
        assert actor['feature_uses']['sorcery_points'] == 2
        assert next(u for u in after['units'] if u['id'] == 'enemy')['hp'] == 96
    elif case == 'c1-paladin':
        assert actor['feature_uses']['channel_divinity'] == 0
        assert after['bright_light_tiles'] and after['dim_light_tiles']
        assert any('radiant' in line['text'].lower() for line in after['combat_log'])
    else:
        assert actor['bonus_available'] and not actor['action_available']
        assert all(u['hp'] < 100 for u in after['units'] if u['id'] in {'enemy','other'})
    for yaw in (0, 3, 2, 1):
        if yaw != 0:
            page.get_by_role('button', name='Rotate CW (E)', exact=True).click()
        expect(canvas).to_have_attribute('data-yaw', str(yaw))
        expect(canvas).to_have_attribute('data-scene-ready', 'true')
        expect(canvas).to_have_attribute('data-asset-errors', '[]')
        path = str(Path(report['screenshot_target']).with_name(f'{case}-yaw{yaw}.png'))
        page.screenshot(path=path, timeout=SETTLE_MS)
        report['milestones'].append({'yaw': yaw, 'screenshot': path})
    report['actual'] = after
    record_evidence(report, 'hud_interaction', 'pass',
        'Normal HUD feature controls and exact choices, with backend resource readback.', driver='playwright_python')
    record_evidence(report, 'pointer_hit_testing', 'pass',
        'Spell or weapon target selected by ground-tile pointer click.', driver='playwright_python')
