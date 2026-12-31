"""F2 normal HUD actions from a seeded earned-reward fixture."""
import math
from pathlib import Path

from qa_canvas import SETTLE_MS


def exercise(page, session, report):
    from playwright.sync_api import expect
    from qa import read_browser_state
    from qa_report import record_evidence
    click = lambda name: page.get_by_role('button', name=name, exact=True).click()
    click('Give wand to Ada')
    expect(page.get_by_role('button', name='Give wand to Ada', exact=True)).to_be_disabled()
    click('Give wand to Shade')
    expect(page.get_by_role('button', name='Give wand to Shade', exact=True)).to_be_disabled()
    before = read_browser_state(page, session)
    assert before['world']['wand']['charges'] == 4
    assert before['world']['wand']['bearer_id'] == 'f2-hero-3'
    page.get_by_role('region', name='Wand bearer').scroll_into_view_if_needed()
    page.screenshot(path=str(Path(report['screenshot_target']).with_name('f2-bearer.png')), timeout=SETTLE_MS)
    click(next(a['label'] for a in before['world']['actions'] if a['id'] == 'travel:loc.grain_store'))
    with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
        click('Confirm formation')
    decisions = page.locator('dialog[aria-labelledby="combat-decision-title"]')
    for _ in range(4):
        state = read_browser_state(page, session)
        if not state['pending_decision']:
            break
        # The backend moves on before the HUD does: the previous decision's panel
        # can stay mounted and busy (Skip disabled). Click only the panel showing
        # this exact decision, once it is enabled (hosted Verify 36668236918).
        skip = decisions.filter(has_text=state['pending_decision']['detail']).get_by_role(
            'button', name='Skip', exact=True)
        expect(skip).to_be_enabled(timeout=30000)
        with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
            skip.click()
    expect(decisions).to_have_count(0, timeout=30000)
    state = read_browser_state(page, session)
    assert state['active_unit_id'] == 'f2-hero-3' and not state['world']['wand']['actions']
    if state['selected_unit_id'] != 'f2-hero-3':
        click('Shade portrait')
    click('Abilities 9')
    ability = 'Wand of Magic Missiles (2 charges) (Bonus Action)'
    button = page.get_by_role('button', name=ability, exact=True)
    expect(button).to_contain_text('Bonus Action · Spend 2')
    button.scroll_into_view_if_needed()
    page.screenshot(path=str(Path(report['screenshot_target']).with_name('f2-wand-actions.png')), timeout=SETTLE_MS)
    click(ability)
    click('Cancel')
    assert read_browser_state(page, session)['world']['wand']['charges'] == 4
    click(ability)
    click('Close panel')
    expect(page.get_by_role('button', name='Close panel', exact=True)).not_to_be_visible()
    canvas = page.locator('canvas')
    expect(canvas).to_have_attribute('data-scene-ready', 'true')
    # Closing the panel changes controlsInset through ResizeObserver, then R3F
    # updates the camera on a later frame. Asset readiness alone does not mean
    # this layout has settled (F6 hosted wand check). Keep the independent QA
    # projection, but wait for both stable bounds and the rendered camera zoom.
    from qa_canvas import settled_canvas
    box, zoom = settled_canvas(page)
    rendered_zoom = float(canvas.get_attribute('data-zoom'))
    report['target_projection'] = {'bounds': box, 'zoom': zoom, 'rendered_zoom': rendered_zoom}
    state = read_browser_state(page, session)
    target = next(u for u in state['units'] if u['id'] == state['attackable_unit_ids'][0]['unit_id'])
    yaw = math.pi / 4
    wx = (target['position']['x'] - (state['width'] - 1) / 2) * 1.5
    wz = (target['position']['y'] - (state['height'] - 1) / 2) * 1.5
    with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method == 'POST'):
        page.mouse.click(box['x'] + box['width'] / 2 + zoom * (math.cos(yaw)*wx - math.sin(yaw)*wz),
                         box['y'] + box['height'] / 2 + zoom * 18 / math.hypot(22, 18) * (math.sin(yaw)*wx + math.cos(yaw)*wz))
    expect(page.get_by_text('Wand of Magic Missiles · 2/7 charges', exact=True)).to_be_visible()
    expect(canvas).to_have_attribute('data-playback', 'idle')
    after = read_browser_state(page, session)
    hero = next(u for u in after['units'] if u['id'] == 'f2-hero-3')
    assert hero['action_available'] and not hero['bonus_available']
    assert hero['feature_uses']['wand_charges'] == after['world']['wand']['charges'] == 2
    assert after['world']['wand']['bearer_id'] == 'f2-hero-3'
    report['actual'] = {'charges': 2, 'bearer': 'Shade', 'action': True, 'bonus': False}
    report['steps'].extend(['Assign Ada then Shade without refilling', 'Enter dogs encounter and confirm formation',
                            'Skip Alert swaps', 'Cancel wand targeting without spend', 'Fast Hands spends two charges and Bonus Action only'])
    record_evidence(report, 'hud_interaction', 'pass', 'Exploration transfers and Fast Hands activation used normal HUD controls.', driver='playwright_python')
