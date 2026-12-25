"""Repeatable UI checks for shared supply ownership and recoverable overflow."""
import json
import math
import re
import time

from qa import read_browser_state
from qa_report import record_evidence


def exercise(page, session, report, case):
    from playwright.sync_api import expect

    def read():
        return read_browser_state(page, session)

    def click(name):
        with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST') as pending:
            page.get_by_role('button', name=name, exact=True).click()
        assert pending.value.ok, pending.value.text()

    def idle(actor=None):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            state = read()
            canvas = page.locator('canvas')
            if (not state['playback'] and canvas.get_attribute('data-playback') == 'idle'
                    and int(canvas.get_attribute('data-state-revision')) >= state['state_revision']
                    and (actor is None or state['active_unit_id'] == actor)):
                return state
            page.wait_for_timeout(100)
        raise AssertionError(f'Playback/turn did not settle for {actor}')

    def applied(label, predicate, timeout=30):
        # A response event proves only that the server answered. Wait until the
        # backend holds the expected state and the canvas has rendered that
        # revision, so the next pointer click sees the same armed/unarmed HUD.
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = read()
            canvas = page.locator('canvas')
            if (predicate(state) and not state['playback']
                    and int(canvas.get_attribute('data-state-revision')) >= state['state_revision']):
                return state
            page.wait_for_timeout(100)
        raise AssertionError(f'{label} was not applied and rendered within {timeout} seconds')

    def arm_potion():
        page.get_by_role('button', name='Potion of Healing', exact=True).click()
        return applied('Potion targeting', lambda s: s['armed_action_id'] == 'potion_healing')

    if case == 'reliability-capacity':
        page.get_by_text('Equipment & loot · 1 source(s)', exact=True).click()
        initial = read()
        click('Collect what we can carry')
        assert read()['world']['loot_sources'] == initial['world']['loot_sources']
        page.locator('summary').filter(has_text=re.compile(r'^Supplies 1 ·')).click()
        page.get_by_text('Carried items', exact=True).click()
        for _ in range(2):
            with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST') as pending:
                page.get_by_text(re.compile(r'^Chain Mail ×\d+ · \d+ lb$')).last.locator('..').get_by_role(
                    'button', name='Leave one here', exact=True).click()
            assert pending.value.ok
        source = page.locator('section').filter(has=page.get_by_role('heading', name='Acceptance cache', exact=True))
        with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST') as pending:
            source.get_by_role('button', name='Collect what we can carry', exact=True).click()
        assert pending.value.ok
        after = read()
        assert not any(s['id'] == 'acceptance-cache' for s in after['world']['loot_sources'])
        row = after['world']['equipment'][0]
        assert row['weight'] <= row['capacity']
        carried = sum(i['qty'] for i in row['carried'] if i['id'] == 'chain_mail')
        remaining = sum(i['qty'] for s in after['world']['loot_sources'] for i in s['items'] if i['id'] == 'chain_mail')
        initial_carried = sum(i['qty'] for i in initial['world']['equipment'][0]['carried']
                              if i['id'] == 'chain_mail')
        assert carried == initial_carried - 1 and remaining == 2
        assert carried + remaining == initial_carried + 1
        click('Collect what we can carry')
        assert read()['world']['equipment'] == after['world']['equipment']
        report['steps'].append('Overweight collect leaves loot; drop two items, collect original cache, retry remaining loot without duplication.')
    else:
        expect(page.get_by_role('button', name='Confirm formation', exact=True)).to_be_visible()
        click('Confirm formation')
        if applied('Formation confirmation', lambda s: not s['deployment_pending'])['initiative_ties']:
            click('Confirm turn order')
        initial = idle('supply-1')
        page.get_by_role('button', name=re.compile(r'^Abilities \d+$')).click()
        arm_potion()
        page.get_by_role('button', name='Cancel', exact=True).click()
        cancelled = applied('Potion cancel', lambda s: s['armed_action_id'] is None)
        assert cancelled['world']['inventory'] == initial['world']['inventory']
        state = arm_potion()
        page.get_by_role('button', name='Close panel', exact=True).click()
        expect(page.get_by_role('button', name='Close panel', exact=True)).to_be_hidden()
        # Confirm the full-bleed map canvas has settled to the viewport dimensions
        # after closing the abilities drawer before projecting the hero click.
        page.wait_for_function("""() => {
            const canvas = document.querySelector('canvas');
            const controls = document.querySelector('[data-testid="combat-controls"]');
            const frame = canvas?.parentElement?.getBoundingClientRect();
            const [width, height] = (canvas?.dataset.viewport ?? '').split('x').map(Number);
            return Boolean(frame && controls)
                && Math.abs(frame.height - innerHeight) < 1
                && Math.abs(width - frame.width) < 1 && Math.abs(height - frame.height) < 1;
        }""", timeout=15000)
        hero = next(u for u in state['units'] if u['id'] == 'supply-1')
        canvas = page.locator('canvas')
        box = canvas.bounding_box()
        yaw = float(canvas.get_attribute('data-yaw')) * math.pi / 2 + math.pi / 4
        zoom = float(canvas.get_attribute('data-zoom'))
        x = (hero['position']['x'] - (state['width'] - 1) / 2) * 1.5
        z = (hero['position']['y'] - (state['height'] - 1) / 2) * 1.5
        expected_cast = {'type': 'cast', 'unit_id': hero['id'],
                         'ability_id': 'potion_healing', 'target_id': hero['id']}
        page.mouse.click(box['x'] + box['width'] / 2 + zoom * (math.cos(yaw)*x - math.sin(yaw)*z),
            box['y'] + box['height'] / 2 + zoom * 18 / math.hypot(22, 18) * (math.sin(yaw)*x + math.cos(yaw)*z))
        # Idle alone can still describe the pre-click state. Wait for the vial's
        # consumption to be applied and rendered, then prove this exact
        # pointer intent (not some other request) caused it.
        applied('Potion cast', lambda s: not any(i['id'] == 'item.potion_healing'
                                                  for i in s['world']['inventory']))
        sent = [json.loads(q['body'])['action'] for q in report['requests']
                if q['method'] == 'POST' and q['url'].endswith('/game/action') and q['body']]
        assert sent.count(expected_cast) == 1, sent
        after = idle('supply-1')
        hero = next(u for u in after['units'] if u['id'] == 'supply-1')
        assert hero['hp'] == 5 and not hero['bonus_available']
        assert not any(i['id'] == 'item.potion_healing' for i in after['world']['inventory'])
        click('End Turn')
        after = idle('supply-2')
        potion = next(a for a in after['combat_actions'] if a['id'] == 'potion_healing')
        assert not potion['enabled'] and potion['reason'] == 'No uses remaining.'
        page.get_by_role('button', name=re.compile(r'^Abilities \d+$')).click()
        expect(page.get_by_role('button', name=re.compile(r'^Potion of Healing'))).to_be_disabled()
        report['steps'].append('Confirm Initiative, cancel potion targeting without cost, consume the sole shared vial, verify the next hero cannot consume it.')
        record_evidence(report, 'pointer_hit_testing', 'pass', 'Ground-plane click administers the potion to its caster.', driver='playwright_python')
    report['actual'] = read()
    record_evidence(report, 'hud_interaction', 'pass', report['steps'][-1], driver='playwright_python')
