"""Bounded action-browser interaction regression on the named stress fixture."""
import re
from playwright.sync_api import expect
from qa import read_browser_state
from qa_report import record_evidence


def exercise(page, session, report):
    page.set_viewport_size({'width': 1280, 'height': 720})
    initial_zoom = page.locator('canvas').get_attribute('data-zoom') or page.locator('canvas').get_attribute('data-default-zoom') or '24'
    wizard = page.get_by_role('button', name='Wizard portrait', exact=True)
    wizard.click()
    expect(wizard).to_have_attribute('aria-pressed', 'true')
    spells = page.get_by_role('button', name=re.compile(r'^Spells \d+$'))
    spells.click()
    panel = page.get_by_role('region', name='Spells panel', exact=True)
    assert panel.locator('button[aria-pressed]').count() >= 30
    level = page.get_by_role('combobox', name='Spell level filter', exact=True)
    level.select_option('1')
    fighter = page.get_by_role('button', name='Fighter portrait', exact=True)
    fighter.click()
    expect(fighter).to_have_attribute('aria-pressed', 'true')
    page.get_by_role('button', name=re.compile(r'^Actions \d+$')).click()
    wizard.click()
    expect(wizard).to_have_attribute('aria-pressed', 'true')
    expect(level).to_have_value('1')
    page.get_by_role('button', name='Bless', exact=True).click()
    expect(page.get_by_role('button', name='Cancel', exact=True)).to_be_visible()
    level.select_option('2')
    assert read_browser_state(page, session)['armed_action_id'] == 'bless'
    cancel = page.get_by_role('button', name='Cancel', exact=True)
    box = cancel.bounding_box()
    assert box['y'] >= 0 and box['y'] + box['height'] <= 720
    cancel.click()
    expect(cancel).not_to_be_visible()
    level.select_option('0')
    fire = page.get_by_role('button', name='Fire Bolt', exact=True)
    expect(fire).to_be_enabled()
    fire.focus()
    page.keyboard.press('Enter')
    expect(cancel).to_be_visible()
    expect(cancel).to_be_enabled()
    page.keyboard.press('Escape')
    expect(cancel).not_to_be_visible()
    details = page.get_by_role('button', name='Details: Mage Hand', exact=True)
    details.focus()
    page.keyboard.press('Enter')
    expect(details).to_have_attribute('aria-expanded', 'true')
    page.get_by_role('button', name='Close panel', exact=True).click()
    expect(page.locator('canvas')).to_have_attribute('data-zoom', initial_zoom)
    spells.click()
    report['steps'].append('Large spell list: per-hero filter memory, retained Bless targeting, visible Cancel, keyboard arm/Escape, unavailable action details and restored zoom.')
    record_evidence(report, 'hud_interaction', 'pass', report['steps'][-1], driver='playwright_python')
