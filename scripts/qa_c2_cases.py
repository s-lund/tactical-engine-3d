"""C2 browser acceptance through normal HUD intents in disposable fixtures."""
import math
import re
from pathlib import Path

from qa_canvas import SETTLE_MS


def selected_spell(page, session, report):
    from playwright.sync_api import expect
    from qa import read_browser_state
    from qa_report import record_evidence
    canvas=page.locator('canvas')
    page.get_by_role('button',name='C2 spell check portrait',exact=True).click()
    panel=page.get_by_role('button',name=re.compile(r'^Spells \d+$'))
    if panel.get_attribute('aria-expanded')!='true':
        panel.click()
    key=report['case'].removeprefix('c2-')
    labels={'orb':'Chromatic Orb','breath':"Dragon's Breath",'protection':'Protection from Evil and Good'}
    page.get_by_role('button',name=labels[key],exact=True).click()
    state=read_browser_state(page,session)
    target=next(u for u in state['units'] if u['id']==('enemy' if key=='orb' else 'mage-1'))
    box=canvas.bounding_box()
    yaw=math.pi/4+int(canvas.get_attribute('data-yaw'))*math.pi/2
    wx=(target['position']['x']-(state['width']-1)/2)*1.5
    wz=(target['position']['y']-(state['height']-1)/2)*1.5
    if key=='orb':
        page.mouse.click(box['x']+box['width']/2+24*(math.cos(yaw)*wx-math.sin(yaw)*wz),
            box['y']+box['height']/2+24*18/math.hypot(22,18)*(math.sin(yaw)*wx+math.cos(yaw)*wz))
    else:
        page.get_by_role('button',name='C2 spell check portrait',exact=True).click()
    if key in {'orb','breath'}:
        expect(page.get_by_role('button',name='Cold',exact=True)).to_be_visible()
        page.screenshot(path=str(Path(report['screenshot_target']).with_name(f'c2-{key}-choice.png')), timeout=SETTLE_MS)
        page.get_by_role('button',name='Cold',exact=True).click()
    if key=='orb':
        expect(page.get_by_role('button',name='Beast target',exact=True)).to_be_visible(timeout=15000)
        page.get_by_role('button',name='Beast target',exact=True).click()
    expect(page.get_by_role('button',name='End Turn',exact=True)).to_be_enabled(timeout=15000)
    expect(canvas).to_have_attribute('data-playback','idle',timeout=15000)
    after=read_browser_state(page,session)
    caster=next(u for u in after['units'] if u['id']=='mage-1')
    assert caster['spell_slots_2' if key=='breath' else 'spell_slots_1']==9
    if key=='breath':
        assert 'dragons_breath' in caster['conditions'] and caster['action_available']
        page.get_by_role('button',name=re.compile(r'^Abilities \d+$')).click()
        page.get_by_role('button',name='Exhale Dragon Breath',exact=True).click()
        expect(page.get_by_text('Click a tile to preview the area.',exact=True)).to_be_visible()
        box=canvas.bounding_box()
        wx=(state['width']//2-(state['width']-1)/2)*1.5
        wz=(state['height']//2-(state['height']-1)/2)*1.5
        page.mouse.click(box['x']+box['width']/2+24*(math.cos(yaw)*wx-math.sin(yaw)*wz),
            box['y']+box['height']/2+24*18/math.hypot(22,18)*(math.sin(yaw)*wx+math.cos(yaw)*wz))
        page.get_by_role('button',name=re.compile(r'^Confirm \(')).click()
        expect(page.get_by_role('button',name='End Turn',exact=True)).to_be_enabled(timeout=15000)
        after=read_browser_state(page,session)
        caster=next(u for u in after['units'] if u['id']=='mage-1')
        assert not caster['action_available'] and caster['spell_slots_2']==9
        assert next(u for u in after['units'] if u['id']=='enemy')['hp']<100
    elif key=='protection':
        assert 'protection_from_evil_and_good' in caster['conditions']
    else:
        assert next(u for u in after['units'] if u['id']=='enemy')['hp']<100
    page.screenshot(path=report['screenshot_target'], timeout=SETTLE_MS)
    record_evidence(report,'hud_interaction','pass','Normal targeting and backend spell decisions; verified spending and resulting effect.',driver='playwright_python')


def exercise(page, session, report):
    from playwright.sync_api import expect
    from qa import read_browser_state
    from qa_report import record_evidence
    canvas = page.locator('canvas')
    page.get_by_role('button', name='C2 spell check portrait', exact=True).click()
    button = page.get_by_role('button', name=re.compile(r'^Spells \d+$'))
    if button.get_attribute('aria-expanded') != 'true':
        button.click()
    web=report['case'].startswith('c2-web-')
    page.get_by_role('button', name='Web' if web else 'Faerie Fire', exact=True).click()
    state = read_browser_state(page, session)
    center = state['width']//2
    # The initial four-yaw check leaves yaw=1. Project a backend aim tile.
    box = canvas.bounding_box()
    yaw = math.pi/4 + int(canvas.get_attribute('data-yaw'))*math.pi/2
    wx = (center-1-(state['width']-1)/2)*1.5
    wz = (center-1-(state['height']-1)/2)*1.5
    sx = box['x']+box['width']/2+24*(math.cos(yaw)*wx-math.sin(yaw)*wz)
    sy = box['y']+box['height']/2+24*18/math.hypot(22,18)*(math.sin(yaw)*wx+math.cos(yaw)*wz)
    page.mouse.click(sx, sy)
    confirm = page.get_by_role('button', name='Confirm area' if web else 'Cast blue outline', exact=True)
    expect(confirm).to_be_enabled()
    preview = read_browser_state(page, session)
    assert preview['ability_tiles']
    assert next(u for u in preview['units'] if u['id']=='mage-1')['spell_slots_1']==10
    confirm.click()
    expect(page.get_by_role('button', name='End Turn', exact=True)).to_be_enabled(timeout=15000)
    expect(canvas).to_have_attribute('data-playback', 'idle', timeout=15000)
    after = read_browser_state(page, session)
    assert next(u for u in after['units'] if u['id']=='mage-1')['spell_slots_2' if web else 'spell_slots_1']==9
    assert any(a['ability_id']=='web' for a in after['areas']) if web else any('faerie_fire' in u['conditions'] for u in after['units'])
    page.get_by_role('button', name='Close panel', exact=True).click()
    box = canvas.bounding_box()
    page.mouse.move(box['x']+box['width']/2, box['y']+box['height']/2)
    page.mouse.wheel(0, -430)
    for step in range(4):
        expect(canvas).to_have_attribute('data-scene-ready','true')
        path = Path(report['screenshot_target']).with_name(f"c2-{session['frontend_port']}-{'web' if web else 'outline'}-yaw{canvas.get_attribute('data-yaw')}.png")
        page.screenshot(path=str(path), timeout=SETTLE_MS)
        report['milestones'].append({'screenshot':str(path), 'effect':'Web' if web else 'blue faerie outline'})
        page.get_by_role('button',name='Rotate CW (E)',exact=True).click()
        expected_yaw = (1-step-1) % 4
        expect(canvas).to_have_attribute('data-yaw', str(expected_yaw))
    report['steps'].append(('Web' if web else 'Faerie Fire')+': preview without spending, confirm and inspect four yaws.')
    record_evidence(report,'pointer_hit_testing','pass','Ground click preview and cast confirmation used the normal HUD.',driver='playwright_python')


def access(page, session, report):
    from playwright.sync_api import expect
    from qa import read_browser_state, read_url
    from qa_report import record_evidence
    import json
    for name, tab in [('Wizard',r'^Evocation Savant'), ('Druid',None), ('Paladin',r'^Fighting Style cantrips')]:
        dialog = page.get_by_role('dialog', name='Spell choices for '+name)
        expect(dialog).to_be_visible(timeout=15000)
        if tab:
            dialog.get_by_role('button', name=re.compile(tab)).click()
        else:
            dialog.get_by_role('combobox', name='Circle of the Land').select_option('polar')
            expect(dialog.get_by_text('Ray Of Frost', exact=True).or_(dialog.get_by_text('Ray of Frost', exact=True)).first).to_be_visible()
            dialog.get_by_role('button', name=re.compile(r'^Prepared spells')).click()
            while not dialog.get_by_role('button', name='Confirm choices', exact=True).is_enabled():
                dialog.locator('input[type=checkbox]:enabled:not(:checked)').first.check()
        path = Path(report['screenshot_target']).with_name(f'c2-access-{name.lower()}.png')
        page.screenshot(path=str(path), timeout=SETTLE_MS)
        report['milestones'].append({'screenshot':str(path),'choice':name})
        with page.expect_response(lambda r: r.url.endswith('/game/action') and r.request.method=='POST'):
            dialog.get_by_role('button', name='Confirm choices', exact=True).click()
        expect(dialog).not_to_be_visible()
    assert not read_browser_state(page,session)['spell_choices']
    tab_id = page.evaluate("sessionStorage.getItem('tactical-session-v1')")
    units = json.loads(read_url(session['backend']+'/_qa/resources',headers={'X-Game-Session':tab_id}))
    for unit in units.values():
        assert unit['spell_slots_1']==unit['spell_slots_2']==0
        choice=unit['spell_selection']
        if unit['class_kit']=='wizard':
            assert len(choice['savant'])==2
        elif unit['class_kit']=='druid':
            assert choice['land']==['polar']
        else:
            assert len(choice['warrior_cantrips'])==2
    report['steps'].append('Submit Savant, Polar land, and Blessed Warrior choices; backend confirms selections and no slot refunds.')
    record_evidence(report,'hud_interaction','pass','Saved-character spell choices submitted through normal dialogs.',driver='playwright_python')


def shield(page, session, report):
    from playwright.sync_api import expect
    from qa import read_browser_state
    from qa_report import record_evidence
    old=read_browser_state(page,session)
    hero=next(u for u in old['units'] if u['id']=='fighter-1')
    page.get_by_role('button',name='End Turn',exact=True).click()
    use=page.get_by_role('button',name='Use level-1 slot',exact=True)
    expect(use).to_be_enabled(timeout=15000)
    pending=read_browser_state(page,session)['pending_decision']
    # Leave the explicit debug-init URL before testing ordinary session recovery.
    page.evaluate("history.replaceState(null, '', '/')")
    page.reload()
    page.get_by_role('button',name='Continue',exact=True).click()
    current=page.get_by_role('button',name='Continue current adventure',exact=True)
    expect(current.or_(use).first).to_be_visible(timeout=15000)
    if current.is_visible():
        current.click()
    expect(use).to_be_enabled(timeout=15000)
    assert read_browser_state(page,session)['pending_decision']['id']==pending['id']
    canvas=page.locator('canvas')
    expect(canvas).to_have_attribute('data-scene-ready','true',timeout=15000)
    expect(canvas).to_have_attribute('data-assets-pending','0',timeout=15000)
    path=Path(report['screenshot_target']).with_name('c2-shield-decision.png')
    page.screenshot(path=str(path), timeout=SETTLE_MS)
    report['milestones'].append({'screenshot':str(path),'decision':pending['id']})
    use.click()
    expect(page.get_by_role('button',name='End Turn',exact=True)).to_be_enabled(timeout=15000)
    after=read_browser_state(page,session)
    changed=next(u for u in after['units'] if u['id']==hero['id'])
    assert changed['hp']==hero['hp'] and changed['spell_slots_1']==hero['spell_slots_1']-1
    assert not after['pending_decision']
    report['steps'].append('End Turn → Shield → refresh retains decision → Use L1 → same attack misses; HP preserved, one slot spent.')
    record_evidence(report,'hud_interaction','pass','Shield decision and refresh exercised through normal HUD; backend resources checked.',driver='playwright_python')
