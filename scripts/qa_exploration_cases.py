"""Normal UI acceptance for the existing exploration-only named fixtures."""
import json
from qa_report import record_evidence


def exercise(page, session, report, case):
    from playwright.sync_api import expect
    from qa import read_browser_state, read_url

    def resources():
        tab_id = page.evaluate("sessionStorage.getItem('tactical-session-v1')")
        return json.loads(read_url(session['backend'] + '/_qa/resources', headers={'X-Game-Session': tab_id}))

    def action(action_id):
        state = read_browser_state(page, session)
        choice = next(a for a in state['world']['actions'] if a['id'] == action_id)
        assert choice['enabled'], choice
        with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
            page.get_by_role('button', name=choice['label'], exact=True).click()
        report['steps'].append(choice['label'])

    if case == 'short-rest':
        for _ in range(4):
            pending = read_browser_state(page, session).get('spell_choices', [])
            if not pending:
                break
            dialog = page.get_by_role('dialog', name='Spell choices for ' + pending[0]['name'])
            expect(dialog).to_be_visible()
            expect(dialog.get_by_role('heading', name=f"{pending[0]['name']} — Character level {pending[0]['level']}: spell choices",
                                      exact=True)).to_be_visible()
            with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
                dialog.get_by_role('button', name='Confirm choices', exact=True).click()
            report['steps'].append('Confirm pending Wizard spell choices through the UI.')
    before = resources()
    if case == 'reliability-settlement':
        state = read_browser_state(page, session)
        money = state['world']['currency']
        action('settle')
        expect(page.get_by_role('button', name='Settle up with Bettan', exact=True)).not_to_be_visible()
        assert read_browser_state(page, session)['world']['currency'] == money + 125
        page.get_by_role('button', name='Level up Mage', exact=True).click()
        dialog = page.get_by_role('dialog', name='Level up Mage')
        expect(dialog).to_be_visible()
        expect(dialog.get_by_text('Mirror Image', exact=True)).not_to_be_visible()
        expect(dialog.get_by_text('Level 1 spell slots 2 → 3', exact=True)).to_be_visible()
        report['steps'].append('Level-two review shows the actual slot increase without future second-rank spells.')
    elif case == 'level-four-advancement':
        hero = next(iter(before.values()))
        page.get_by_role('button', name='Level up ' + hero['name'], exact=True).click()
        dialog = page.get_by_role('dialog', name='Level up ' + hero['name'])
        expect(dialog).to_be_visible()
        page.get_by_role('button', name='Continue to choices', exact=True).click()
        with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
            page.get_by_role('button', name='Confirm level 4', exact=True).click()
        expect(dialog).not_to_be_visible()
        changed = resources()[hero['id']]
        assert changed['class_level'] == 4 and changed['level_four_feat']
        assert changed['feature_uses']['rage'] == hero['feature_uses']['rage'] == 1
        assert changed['hp_max'] > hero['hp_max']
        report['steps'].append('Review level four, accept recommended ASI, confirm; spent Rage remains spent.')
    elif case == 'short-rest':
        action('short-rest:start')
        for unit_id in before:
            action('short-rest:die:' + unit_id)
        wizard = next(u for u in before.values() if u['class_kit'] == 'wizard')
        state = read_browser_state(page, session)
        recovery = next(a for a in state['world']['actions'] if a['id'].startswith('short-rest:arcane:'))
        action(recovery['id'])
        after = resources()
        for key, old in before.items():
            assert after[key]['hp'] > old['hp']
            assert after[key]['hit_dice_spent'] == old['hit_dice_spent'] + 1
        assert after[wizard['id']]['spell_slots_1'] + after[wizard['id']]['spell_slots_2'] > 0
        assert not any(a['id'].startswith('short-rest:arcane:')
                       for a in read_browser_state(page, session)['world']['actions'])
        action('short-rest:finish')
        expect(page.get_by_role('button', name='Finish resting', exact=True)).not_to_be_visible()
    else:
        raise ValueError(case)
    report['actual'] = read_browser_state(page, session)
    record_evidence(report, 'hud_interaction', 'pass',
                    'Normal exploration controls exercised; durable HP, uses and progression checked through read-only QA endpoint.',
                    driver='playwright_python')
