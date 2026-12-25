"""Disposable BM22 shared-HUD fixtures; never imported by production main.

Entry XP, earlier wins and trap bypass are synthetic art setup. After arrival,
the UI and real interpreter own talk, dismissal, withdrawal and repeat visits.
"""
import runpy
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = runpy.run_path(str(ROOT / 'scripts/preview_undercastle_l2.py'))


def seed(stage):
    import campaign_player
    from campaign_api import store, activate
    from campaign_packages import package, undercastle_package
    from campaign_presentation_l2 import level_two_package, level_two_presentation
    from campaign_player import PlayerCampaignSession, project
    # This isolated process only. The normal registration and pins stay intact.
    campaign_player.presentation_for = level_two_presentation
    ir, catalog, bindings, _ = package()
    driver = PREVIEW['driver']
    s = PlayerCampaignSession.create(store(), ir, driver.quartet(), catalog=catalog,
        bindings=bindings, districts=[undercastle_package(), level_two_package()],
        party_name='BM22 disposable review', rng=random.Random(7))
    if stage == 'gate':
        driver.level_one(s)
        driver.promote(s)
        driver.talk(s, 'actor.bmu.ilvaren')
        PREVIEW['pick'](s, 'bmu2.choice.ask_seal')
    else:
        PREVIEW['admit'](s)
    if stage in {'arrival', 'drained-combat'}:
        driver.descend(s)
        driver.light(s)
        PREVIEW['pick'](s, 'bmu2.choice.attack_hall', confirmed=True)
        driver.win(s, 'encounter.bmu2.hall')
        driver.go(s, 'loc.bmu2.cistern')
        PREVIEW['pick'](s, 'bmu2.choice.attack_cistern', confirmed=True)
        driver.win(s, 'encounter.bmu2.cistern')
        driver.go(s, 'loc.bmu2.castellan')
        driver.light(s)
        if stage == 'drained-combat':
            # Art fixture: the existing SRD resolver owns reduction arithmetic.
            # BM20/BM21 prove real attacks and persistence; this shows the HUD.
            from srd.drain import reduce_hp_max
            unit = s._work.state.party.units['ember']
            reduce_hp_max(unit, 7)
            record = s._work.state.party.records['ember']
            record.hp, record.hp_max, record.hp_max_reduction = unit.hp, unit.hp_max, unit.hp_max_reduction
            driver.talk(s, 'actor.bmu2.thale')
            PREVIEW['pick'](s, 'bmu2.choice.attack_castellan', confirmed=True)
    elif stage == 'dark-ring':
        driver.descend(s)
        driver.light(s)
        PREVIEW['pick'](s, 'bmu2.choice.attack_hall', confirmed=True)
        driver.win(s, 'encounter.bmu2.hall')
        driver.go(s, 'loc.bmu2.ring')
        s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    elif stage != 'gate':
        raise ValueError('unknown_bm22_stage')
    activate(s)
    return project(s)
