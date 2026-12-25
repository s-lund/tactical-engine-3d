"""Normal HUD actions from the F1 quartet's seeded F3 fixture."""
import math
import re
from pathlib import Path


def exercise(page, session, report):
    from playwright.sync_api import expect
    from qa import read_browser_state
    from qa_report import record_evidence
    canvas=page.locator('canvas')
    expect(canvas).to_have_attribute('data-scene-ready','true',timeout=15000)
    click=lambda name: page.get_by_role('button',name=name,exact=True).click()
    def panel(name):
        button=page.get_by_role('button',name=re.compile('^'+name+r' \d+$'))
        if button.get_attribute('aria-expanded')!='true':button.click()
    def hero():
        return next(u for u in read_browser_state(page,session)['units'] if u['id']=='f3-1')
    def shot(name):
        page.screenshot(path=str(Path(report['screenshot_target']).with_name(name)))
    panel('Spells')
    click('Alter Self')
    expect(page.get_by_role('button',name='Claws: natural weapons, 1d6 Slashing',exact=True)).to_be_visible()
    shot('f3-alter-choice.png')
    click('Skip')
    assert hero()['spell_slots_2']==3 and hero()['action_available']
    panel('Spells');click('Command')
    expect(page.get_by_role('button',name=re.compile(r'^Confirm \('))).to_be_disabled()
    page.get_by_role('combobox',name='Spell slot').select_option('2')
    expect(page.get_by_text('Choose up to 2 eligible creatures, then Confirm.',exact=True)).to_be_visible()
    click('Cancel')
    assert hero()['spell_slots_1']==4 and hero()['spell_slots_2']==3
    panel('Spells');click('Command');click('Close panel')
    # ResizeObserver and the camera update on subsequent frames after closing
    # the panel. Wait for stable canvas geometry before projecting the target.
    previous = None
    stable = 0
    for _ in range(50):
        bounds = canvas.bounding_box()
        stable = stable + 1 if bounds == previous else 0
        if stable >= 3:
            break
        previous = bounds
        page.wait_for_timeout(100)
    else:
        raise AssertionError('Canvas layout did not settle after closing spells')
    state=read_browser_state(page,session)
    target=next(u for u in state['units'] if u['id']=='f3-enemy')
    box=canvas.bounding_box()
    yaw=math.pi/4
    # Same documented viewport scaling used by the normal canvas.
    scale=box['height']/max(1,box['height']+max(0,1000-box['height']-200))
    zoom=24*scale
    wx=(target['position']['x']-(state['width']-1)/2)*1.5
    wz=(target['position']['y']-(state['height']-1)/2)*1.5
    page.mouse.click(box['x']+box['width']/2+zoom*(math.cos(yaw)*wx-math.sin(yaw)*wz),
        box['y']+box['height']/2+zoom*18/math.hypot(22,18)*(math.sin(yaw)*wx+math.cos(yaw)*wz))
    page.get_by_role('button',name=re.compile(r'^Confirm \(')).click()
    expect(page.get_by_role('button',name='Grovel',exact=True)).to_be_visible()
    shot('f3-command-choice.png')
    click('Grovel')
    expect(canvas).to_have_attribute('data-playback','idle',timeout=15000)
    expect(page.get_by_role('button',name='End Turn',exact=True)).to_be_enabled(timeout=15000)
    assert hero()['spell_slots_1']==3 and not hero()['action_available']
    click('End Turn')
    expect(canvas).to_have_attribute('data-playback','idle',timeout=15000)
    click('Ember portrait')
    expect(page.get_by_text('Action: ready',exact=True)).to_be_visible()
    panel('Spells');click('Alter Self');click('Claws: natural weapons, 1d6 Slashing')
    expect(canvas).to_have_attribute('data-playback','idle',timeout=15000)
    assert hero()['spell_slots_2']==2
    assert any(e['id']=='alter_self' and 'claws' in e['detail'].lower() for e in hero()['effects'])
    shot('f3-alter-active.png')
    report['actual']={'command_slot':3,'alter_slot':2,'form':'claws','cancel_spent':False}
    report['steps'].extend(['Cancel Alter Self without spend','Upcast Command preview, then cancel',
        'Select target and confirm Command: Grovel','Enemy obeys next turn','Cast Alter Self: Claws'])
    record_evidence(report,'hud_interaction','pass','F1 saved quartet uses both new spells through ordinary HUD controls.',driver='playwright_python')
