"""W7 Playwright acceptance. Run with the backend venv Python.

Uses disposable qa.environment services. Only starting fixtures use POST setup;
all gameplay, equipment, save/load and departure mutations use visible controls.
Read-only state is supplemental evidence, never a substitute for DOM assertions.
"""
import argparse
from collections import Counter
import json
import math
import re
import time
from uuid import uuid4

from playwright.sync_api import sync_playwright, expect
from qa import environment, read_browser_state, OUTPUT
from qa_canvas import SETTLE_MS, settled_canvas


def inventory(state):
    return Counter({item: sum(i['qty'] for r in state['world']['equipment'] for i in r['carried'] if i['id'] == item)
                    for r in state['world']['equipment'] for item in [i['id'] for i in r['carried']]})


def assert_salvage(sources, source_id, expected):
    assert expected, 'Fixture must defeat an enemy with declared recoverable equipment'
    assert [source['id'] for source in sources] == [source_id], \
        f'Expected one grouped salvage source: {source_id}'
    actual = Counter()
    for item in sources[0]['items']:
        actual[item['id']] += item['qty']
    assert actual == expected, f'Salvage differs from defeated enemies: {actual} != {expected}'


class Journey:
    def __init__(self, browser, session, scenario, size, kind):
        self.browser, self.session = browser, session
        self.scenario, self.size, self.kind = scenario, size, kind
        self.label = f'{scenario}-{size}-{kind}'
        self.steps, self.errors = [], []
        self.context = browser.new_context(viewport={'width': 1440, 'height': 1000})
        token = str(uuid4())
        self.context.add_init_script(f"sessionStorage.setItem('tactical-session-v1', {json.dumps(token)})")
        initial = self.context.request.get(session['backend'] + '/game/state', headers={'X-Game-Session': token})
        response = self.context.request.post(session['backend'] + f'/_qa/w7/{scenario}/{size}/{kind}',
                                             headers={'X-Game-Session': token, 'X-Request-Id': str(uuid4()),
                                                      'X-Game-Incarnation': initial.headers['x-game-incarnation'],
                                                      'If-Match': initial.headers['x-state-revision']})
        assert response.ok, response.text()
        self.initial = response.json()
        self.enemy_gear = {u['id']: Counter(u['recoverable_gear']) for u in self.initial['units']
                           if u['controller'] == 'ai' and not u['bystander']}
        self.enemy_hp = {u['id']: u['hp'] for u in self.initial['units'] if u['id'] in self.enemy_gear}
        self.page = self.context.new_page()
        self.page.set_default_timeout(SETTLE_MS)
        expect.set_options(timeout=SETTLE_MS)
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.on('response', self.observe_combat)
        # visualQA keeps the camera on the map's center; otherwise it follows the active hero
        # and tile() would aim beside the map tile.
        self.page.goto(session['frontend'] + '/?visualQA=1&adventure=' + scenario, timeout=120000)
        self.button('Continue').click()
        expect(self.button('Save')).to_be_visible()

    def read(self):
        return read_browser_state(self.page, self.session)

    def button(self, name):
        return self.page.get_by_role('button', name=name, exact=True)

    def observe_combat(self, response):
        # Capture resolved HP before playback settlement clears the arena. The
        # reward oracle uses initial declared gear, never the generated loot list.
        if response.url.endswith('/game/action') and response.request.method == 'POST' and response.ok:
            state = response.json()
            if state['mode'] == 'combat':
                for unit in state['units']:
                    if unit['id'] in self.enemy_hp:
                        self.enemy_hp[unit['id']] = unit['hp']

    def cancel_decision(self):
        before = self.read()
        pending = before.get('pending_decision')
        if pending:
            skip = next((o for o in pending['options'] if o['id'] == 'skip'), None)
            assert skip is not None, 'Pending decision must offer Skip'
            dialog = self.page.get_by_role('dialog', name=pending['label'], exact=True)
            control = dialog.get_by_role('button', name=skip['label'], exact=True)
            expected_action = {'type': 'decide', 'decision_id': pending['id'],
                               'option_id': 'skip', 'allocations': {}}
        else:
            assert before['armed_action_id'], 'Expected an armed action to cancel'
            control = self.button('Cancel')
            expected_action = {'type': 'arm', 'unit_id': before['selected_unit_id'], 'action_id': None}
        # One normal click only: obscured/disabled/missing controls must fail UI acceptance.
        after = self.action(control.click, expected_action=expected_action)
        assert not after['armed_action_id'], 'Cancellation must clear targeting'
        if pending:
            assert not after['pending_decision'] or after['pending_decision']['id'] != pending['id'], \
                'Skip must resolve the specific pending decision'
            if not after['pending_decision']:
                expect(dialog).not_to_be_visible()
        else:
            expect(control).not_to_be_visible()

    def action(self, operation, path='/game/action', expected_action=None):
        with self.page.expect_response(lambda r: r.url.endswith(path) and r.request.method == 'POST'
                                       and (path != '/game/action' or r.request.post_data_json['action']['type'] not in ('settle_move', 'settle_combat'))
                                       and (expected_action is None or r.request.post_data_json['action'] == expected_action)) as pending:
            operation()
        response = pending.value
        assert response.ok, response.text()
        self.steps.append({'path': path, 'request': response.request.post_data_json})
        return response.json()

    def world(self, action_id):
        action = next(a for a in self.read()['world']['actions'] if a['id'] == action_id)
        assert action['enabled'], action
        self.action(lambda: self.button(action['label']).click())

    def equipment(self):
        summary = self.page.locator('summary').filter(has_text=re.compile(r'^Equipment & loot'))
        if summary.locator('..').get_attribute('open') is None:
            summary.click()
        return summary.locator('..')

    def member(self, row):
        summary = self.equipment().locator('summary').filter(has_text=re.compile('^' + re.escape(row['name']) + r' ·'))
        if summary.locator('..').get_attribute('open') is None:
            summary.click()
        return summary.locator('..')

    def assert_equipment(self, expected):
        assert len(expected) == self.size
        for member in self.read()['party']:
            expect(self.button(member['name'] + ' portrait')).to_have_attribute('title', f"{member['name']} · HP {member['hp']}/{member['hp_max']}")
        for row in expected:
            panel = self.member(row)
            expect(panel.get_by_text(f"AC {row['armor_class']} · {row['attack_name']}", exact=True)).to_be_visible()
            expect(self.page.get_by_role('combobox', name=row['name'] + ' armor', exact=True)).to_have_value(row['equipped']['armor'] or '-')
            for index, weapon_set in enumerate(row['equipped']['weapon_sets']):
                expect(self.page.get_by_role('combobox', name=f"{row['name']} set {index + 1} main hand", exact=True)).to_have_value(weapon_set['main_hand'] or '-')
            expect(panel.get_by_text(f"Weapon set {row['equipped']['active_set'] + 1} · Active", exact=True)).to_be_visible()
            carried = panel.locator('summary').filter(has_text=re.compile('^Carried items$'))
            if carried.locator('..').get_attribute('open') is None:
                carried.click()
            stacks = Counter((i['name'], i['qty']) for i in row['carried'])
            for (name, qty), count in stacks.items():
                matches = carried.locator('..').get_by_text(re.compile('^' + re.escape(name) + ' ×' + str(qty) + r' ·'))
                expect(matches).to_have_count(count)
                for index in range(count):
                    expect(matches.nth(index)).to_be_visible()

    def collect(self):
        before = self.read()
        sources = before['world']['loot_sources']
        assert sources, 'Expected visible optional reward'
        supplied = Counter()
        for source in sources:
            supplied.update({i['id']: i['qty'] for i in source['items']})
            section = self.equipment().locator('section').filter(has=self.page.get_by_role('heading', name=source['label'], exact=True))
            expect(section.get_by_text('Optional pickup. Items too heavy remain here.', exact=True)).to_be_visible()
            for item in source['items']:
                expect(section.get_by_text(re.compile('^' + re.escape(item['name']) + ' ×' + str(item['qty']) + r' ·'))).to_be_visible()
            self.action(lambda: section.get_by_role('button', name='Collect what we can carry', exact=True).click())
        after = self.read()
        remaining = Counter()
        for source in after['world']['loot_sources']:
            remaining.update({i['id']: i['qty'] for i in source['items']})
        assert inventory(after) + remaining == inventory(before) + supplied
        assert inventory(after) != inventory(before), 'Collection must actually acquire equipment'
        self.assert_equipment(after['world']['equipment'])
        return inventory(after) - inventory(before)

    def equip_reward(self, gained):
        rows = self.read()['world']['equipment']
        # A useful armor upgrade takes priority. Transfer through the carried UI
        # when the deterministic first carrier differs from its consumer.
        if gained['studded_leather']:
            recipient = next((r for r in rows if r['equipped']['armor'] == 'leather'), None)
            if recipient:
                owner = next(r for r in rows if any(i['id'] == 'studded_leather' for i in r['carried']))
                if owner['id'] != recipient['id']:
                    self.member(owner)
                    item_name = next(i['name'] for i in owner['carried'] if i['id'] == 'studded_leather')
                    # Starting armor and collected armor may be separate stacks
                    # of the same item ID. Both controls transfer one copy via
                    # the same backend action; choose the first visible stack.
                    self.action(lambda: self.member(owner).get_by_role('combobox', name=f"Transfer {item_name} from {owner['name']}", exact=True).first.select_option(recipient['id']))
                self.member(recipient)
                self.action(lambda: self.page.get_by_role('combobox', name=recipient['name'] + ' armor', exact=True).select_option('studded_leather'))
                updated = next(r for r in self.read()['world']['equipment'] if r['id'] == recipient['id'])
                assert updated['armor_class'] == recipient['armor_class'] + 1
                self.assert_equipment(self.read()['world']['equipment'])
                return
        for row in rows:
            option = next((o for o in row['options']['main_hand'] if gained[o['id']]), None)
            if option:
                panel = self.member(row)
                self.action(lambda: self.page.get_by_role('combobox', name=row['name'] + ' set 2 main hand', exact=True).select_option(option['id']))
                section = panel.locator('section').filter(has_text='Weapon set 2')
                self.action(lambda: section.get_by_role('button', name='Switch', exact=True).click())
                updated = next(r for r in self.read()['world']['equipment'] if r['id'] == row['id'])
                assert updated['attack_name'] == option['name']
                self.assert_equipment(self.read()['world']['equipment'])
                return
        raise AssertionError('No useful collected weapon/armor consumer')

    def checkpoint(self):
        before = self.read()
        save = self.action(lambda: self.button('Save').click(), '/saves')
        # A fresh browser context has no React state or sessionStorage resume.
        self.context.close()
        self.context = self.browser.new_context(viewport={'width': 1440, 'height': 1000})
        self.page = self.context.new_page()
        self.page.set_default_timeout(SETTLE_MS)
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        delay_hydration = self.scenario == 'drowned_mill' and self.size == 1 and self.kind == 'cache'
        held_scripts = []
        if delay_hydration:
            self.page.route('**/_next/**/*.js', lambda route: held_scripts.append(route))
        self.page.goto(self.session['frontend'], timeout=60000,
                       wait_until='commit' if delay_hydration else 'load')
        if delay_hydration:
            expect(self.button('Continue')).to_be_visible()
            expect(self.button('Continue')).to_be_disabled()
            assert held_scripts, 'Client scripts must still be pending'
            self.page.screenshot(path=str(OUTPUT / 'w7-credits-before-hydration.png'))
            for route in held_scripts:
                route.continue_()
            self.page.unroute('**/_next/**/*.js')
        self.button('Continue').click()
        self.button('Load game').click()
        row = self.page.get_by_role('button', name=re.compile('^' + re.escape(save['title']) + ' ')).filter(has_text=save['updated_at'])
        self.action(row.click, '/saves/' + save['id'] + '/load')
        expect(self.button('Save')).to_be_visible()
        after = self.read()
        for field in ('equipment', 'loot_sources', 'inventory', 'currency', 'flags', 'party_conditions'):
            assert before['world'][field] == after['world'][field], field
        assert before['party'] == after['party']
        self.assert_equipment(after['world']['equipment'])
        self.page.screenshot(path=str(OUTPUT / f'w7-{self.kind}-loaded.png'))

    def depart(self):
        before = self.read()
        # Keep the previously rendered party list visible while both menu reads
        # are pending. A fast player must not depart using its older revision.
        delay_refresh = self.scenario == 'hollowbeck' and self.size == 1 and self.kind == 'cache'
        held_refreshes = []
        if delay_refresh:
            self.page.route('**/parties', lambda route: held_refreshes.append(route))
        self.button('Menu').click()
        self.button('Saved parties').click()
        party_name = f'W7 {self.scenario} {self.size} {self.kind}'
        other = 'hollowbeck' if self.scenario == 'drowned_mill' else 'drowned_mill'
        self.page.get_by_role('combobox', name='Next adventure for ' + party_name, exact=True).select_option(other)
        if delay_refresh:
            departure = self.button('Start adventure with ' + party_name)
            expect(departure).to_be_disabled()
            assert held_refreshes, 'The party refresh must still be pending'
            self.page.screenshot(path=str(OUTPUT / 'w7-menu-refresh-pending.png'))
            for route in held_refreshes:
                route.continue_()
            self.page.unroute('**/parties')
            expect(departure).to_be_enabled()
        self.action(lambda: self.button('Start adventure with ' + party_name).click(), '/adventures')
        expect(self.button('Save')).to_be_visible()
        after = self.read()
        assert after['scenario_id'] == other
        assert [r['id'] for r in after['world']['equipment']] == [r['id'] for r in before['world']['equipment']]
        for old, new in zip(before['world']['equipment'], after['world']['equipment']):
            for field in ('carried', 'equipped', 'armor_class', 'attack_name'):
                assert old[field] == new[field], field
        assert [(r['hp'], r['hp_max']) for r in before['party']] == [(r['hp'], r['hp_max']) for r in after['party']]
        self.assert_equipment(after['world']['equipment'])

    def cache(self):
        cache_id = 'container.emergency_cache' if self.scenario == 'drowned_mill' else 'container.lead_box'
        action_id = f'open:{cache_id}:open'
        hp = sum(r['hp'] for r in self.read()['party'])
        self.world(action_id)
        if self.scenario == 'hollowbeck':
            assert sum(r['hp'] for r in self.read()['party']) == hp - 3
        self.equip_reward(self.collect())
        self.checkpoint()
        assert not any(a['id'] == action_id for a in self.read()['world']['actions'])
        expect(self.equipment().get_by_role('button', name='Collect what we can carry', exact=True)).to_have_count(0)
        # Leave and return via real travel controls: cache must stay exhausted.
        destination = 'loc.sluice_gate' if self.scenario == 'drowned_mill' else 'loc.grounds'
        origin = self.read()['world']['location_id']
        quantities = inventory(self.read())
        self.world('travel:' + destination)
        self.world('travel:' + origin)
        assert inventory(self.read()) == quantities
        assert not self.read()['world']['loot_sources']
        self.depart()

    def idle(self):
        # Every enemy turn in between is played out, each with its own animation.
        deadline = time.monotonic() + 3 * SETTLE_MS / 1000
        while time.monotonic() < deadline:
            s = self.read()
            if s['mode'] != 'combat':
                return s
            if not s['playback'] and any(u['id'] == s['active_unit_id'] and u['controller'] == 'player' for u in s['units']):
                if self.page.locator('canvas').get_attribute('data-playback') == 'idle':
                    return s
            self.page.wait_for_timeout(100)
        raise AssertionError('Combat failed to settle to a player turn')

    def tile(self, s, position):
        canvas = self.page.locator('canvas')
        # The 3D scene takes over a new state after the HUD does. A click before
        # that meets the old scene and does nothing.
        expect(canvas).to_have_attribute('data-state-revision', str(s['state_revision']))
        box, zoom = settled_canvas(self.page)
        yaw = float(canvas.get_attribute('data-yaw')) * math.pi / 2 + math.pi / 4
        x, z = (position['x'] - (s['width'] - 1) / 2) * 1.5, (position['y'] - (s['height'] - 1) / 2) * 1.5
        lift = s['support_heights_feet'].get(f"{position['x']},{position['y']}", 0) * 1.5 / 5
        self.page.mouse.click(box['x'] + box['width']/2 + zoom*(math.cos(yaw)*x-math.sin(yaw)*z),
                             box['y'] + box['height']/2 + zoom*18/math.hypot(22,18)*(math.sin(yaw)*x+math.cos(yaw)*z)
                             - zoom*22/math.hypot(22,18)*lift)

    def combat(self):
        expect(self.button('Save')).to_be_disabled()
        initial = inventory(self.read())
        self.action(lambda: self.button('Confirm formation').click())
        while self.read()['initiative_ties']:
            self.action(lambda: self.button('Confirm turn order').click())
        for turn in range(40):
            s = self.idle()
            if s['mode'] != 'combat':
                break
            hero = next(u for u in s['units'] if u['id'] == s['active_unit_id'])
            if s['selected_unit_id'] != hero['id']:
                self.action(lambda: self.button(hero['name'] + ' portrait').click())
            s = self.read()
            available = [a for a in s['combat_actions'] if a['enabled']]
            attack = next((a for id in ('magic_missile', 'fire_bolt') for a in available if a['id'] == id), None)
            attack = attack or next((a for a in available if a['group'] == 'attack'), None)
            if attack:
                def arm():
                    if attack['group'] != 'attack':
                        category = 'Spells' if attack['category'] == 'spell' else 'Abilities'
                        tab = self.page.get_by_role('button', name=re.compile('^' + category + r' \d+$'))
                        if tab.get_attribute('aria-expanded') != 'true':
                            tab.click()
                        if category == 'Spells':
                            self.page.get_by_role('combobox', name='Spell level filter', exact=True).select_option('all')
                    self.action(lambda: self.button(attack['label']).click())
                    close = self.button('Close panel')
                    if close.count():
                        close.click()
                        expect(close).not_to_be_visible()
                def targets(state):
                    ids = {t['unit_id'] for t in state['attackable_unit_ids']}
                    return [u for u in state['units'] if u['id'] in ids and u['controller'] == 'ai' and u['hp'] > 0 and not u['bystander']]
                arm()
                s = self.read()
                if not targets(s):
                    self.cancel_decision()
                    s = self.read()
                    enemies = [u for u in s['units'] if u['controller'] == 'ai' and u['hp'] > 0 and not u['bystander']]
                    distance = lambda a, b: max(abs(a['x']-b['x']), abs(a['y']-b['y']))
                    tiles = sorted(s['reachable_tiles'], key=lambda p: (min(distance(p, u['position']) for u in enemies), distance(p, hero['position'])))
                    if tiles:
                        self.action(lambda: self.tile(s, tiles[0]))
                        self.idle()
                    arm()
                    s = self.read()
                if targets(s):
                    self.action(lambda: self.tile(s, targets(s)[0]['position']))
                    self.idle()
            s = self.read()
            if s['mode'] == 'combat':
                while s['pending_decision'] or s['armed_action_id']:
                    self.cancel_decision()
                    s = self.idle()
                    if s['mode'] != 'combat':
                        break
                if s['mode'] == 'combat':
                    self.action(lambda: self.button('End Turn').click())
        else:
            raise AssertionError('Combat exceeded 40 UI turns')
        assert self.read()['mode'] == 'explore'
        expect(self.button('End Turn')).to_have_count(0)
        expect(self.button('Save')).to_be_enabled()
        assert inventory(self.read()) == initial, 'Salvage must not auto-fill bags'
        expected_salvage = sum((gear for unit_id, gear in self.enemy_gear.items()
                                if self.enemy_hp[unit_id] <= 0), Counter())
        encounter = 'encounter.bandits' if self.scenario == 'drowned_mill' else 'encounter.row_skeletons'
        assert_salvage(self.read()['world']['loot_sources'], 'encounter.' + encounter, expected_salvage)
        self.equipment()
        self.page.screenshot(path=str(OUTPUT / 'w7-combat-handoff.png'))
        self.equip_reward(self.collect())
        self.checkpoint()
        self.depart()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kind', choices=['cache', 'combat', 'all'], default='all')
    parser.add_argument('--size', type=int, choices=range(1, 5))
    parser.add_argument('--scenario', choices=['drowned_mill', 'hollowbeck'])
    args = parser.parse_args()
    report = []
    with environment(3047, 8047, case='w7') as session, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--use-angle=swiftshader'])
        for kind in (['cache', 'combat'] if args.kind == 'all' else [args.kind]):
            for scenario in ([args.scenario] if args.scenario else ['drowned_mill', 'hollowbeck']):
                for size in ([args.size] if args.size else range(1, 5)):
                    journey = None
                    try:
                        journey = Journey(browser, session, scenario, size, kind)
                        getattr(journey, kind)()
                        assert not journey.errors, journey.errors
                        report.append({'case': journey.label, 'status': 'passed', 'steps': journey.steps})
                        print('PASS ' + journey.label, flush=True)
                    except Exception as exc:
                        if journey:
                            journey.page.screenshot(path=str(OUTPUT / 'w7-failure.png'))
                            (OUTPUT / 'w7-failure-state.json').write_text(json.dumps(journey.read(), indent=2), encoding='utf-8')
                        report.append({'case': f'{scenario}-{size}-{kind}', 'status': 'failed', 'error': str(exc)})
                        raise
                    finally:
                        (OUTPUT / 'w7-journeys.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
                        if journey:
                            journey.context.close()
        browser.close()


if __name__ == '__main__':
    main()
