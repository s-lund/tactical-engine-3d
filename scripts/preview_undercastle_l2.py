"""BM22 development snapshots from the accepted BM21 import and shared HUD.

QA helpers drive real intents; entry XP and later encounter wins are explicitly
synthetic art fixtures. Disposable campaign storage only. No player registration
or persisted player save is changed. SRD 5.2 rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

import json
from pathlib import Path
import random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine-backend'))
sys.path.insert(0, str(ROOT / 'engine-backend/tests'))

from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.district import DistrictSession
from adventure.district_presentation import build_maps, build_scene
from campaign_packages import package, undercastle_package
from campaign_presentation_l2 import level_two_package, level_two_presentation
import undercastle_l2_support as driver

ROOMS = driver.ROOMS


def session(store=None):
    ir, catalog, bindings, _ = package()
    kwargs = dict(catalog=catalog, bindings=bindings,
                  districts=[undercastle_package(), level_two_package()], rng=random.Random(7))
    if store is not None:
        return CampaignSession.create(store, ir, driver.quartet(), party_name='BM22 art review', **kwargs)
    return DistrictSession(ir, driver.quartet(), **kwargs)


def presentation(s):
    return level_two_presentation(s)


def pick(s, text_id, **kwargs):
    rows = [a for a in s.view().actions if a.label.id == text_id]
    assert len(rows) == 1, (text_id, [a.id for a in rows])
    return driver.act(s, rows[0].id, **kwargs)


def admit(s):
    driver.level_one(s)  # Includes a labelled synthetic ossuary win.
    driver.promote(s)  # Labelled synthetic entry XP, real reviewed level-up intents.
    driver.talk(s, 'actor.bmu.ilvaren')
    pick(s, 'bmu2.choice.ask_seal')
    return pick(s, 'bmu2.choice.accept_commission')


def projection(s):
    from campaign_player import project
    # Explicit development-only companion selection, never a registry mutation.
    return project(s, presentation=presentation(s)).model_dump(mode='json')


def generate():
    scenes = []
    scratch = ROOT / 'tmp'
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='bm22-preview-', dir=scratch) as directory:
        s = session(CampaignStore(Path(directory)))
        setup = 'Real intents; entry XP and encounter wins are labelled synthetic art fixtures.'

        def capture(key):
            data = projection(s)
            scenes.append(dict(id=key, setup=setup, campaign=data,
                               view=data['view'], maps=data['maps'], scene=data['scene'], combat=data['combat']))

        capture('fresh')
        driver.level_one(s)
        driver.promote(s)
        driver.talk(s, 'actor.bmu.ilvaren')
        pick(s, 'bmu2.choice.ask_seal')
        capture('offer')
        pick(s, 'bmu2.choice.accept_commission')
        capture('admitted')
        for place in ('loc.bmu.stair', 'loc.bmu.ossuary', 'loc.bmu.chapel'):
            driver.go(s, place)
        driver.light(s)
        capture('chapel-unsealed')
        driver.go(s, 'loc.bmu2.descent')
        capture('descent')
        pick(s, 'bmu2.choice.chart')
        driver.go(s, 'loc.bmu2.hall')
        s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
        capture('dark-hall')
        driver.light(s)
        capture('hall')
        pick(s, 'bmu2.choice.attack_hall', confirmed=True)
        capture('combat-hall')
        driver.win(s, 'encounter.bmu2.hall')
        capture('hall-cleared')
        # Seeded disarmed trap for scene/layout review; BM21 owns trap route proof.
        s._work.state.traps[driver.DARTS].status = 'disarmed'
        driver.go(s, 'loc.bmu2.archive')
        capture('archive')
        pick(s, 'bmu2.choice.take_ledger')
        capture('ledger')
        driver.go(s, 'loc.bmu2.hall')
        driver.go(s, 'loc.bmu2.ring')
        s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
        capture('dark-ring')
        driver.light(s)
        capture('ring')
        pick(s, 'bmu2.choice.attack_ring', confirmed=True)
        capture('combat-ring')
        driver.win(s, 'encounter.bmu2.ring')
        capture('ring-cleared')
        driver.go(s, 'loc.bmu2.hall')
        driver.go(s, 'loc.bmu2.cistern')
        capture('cistern')
        pick(s, 'bmu2.choice.attack_cistern', confirmed=True)
        capture('combat-cistern')
        driver.win(s, 'encounter.bmu2.cistern')
        driver.go(s, 'loc.bmu2.castellan')
        capture('castellan-arrival')
        driver.talk(s, 'actor.bmu2.thale')
        capture('challenge')
        pick(s, 'bmu2.choice.attack_castellan', confirmed=True)
        capture('combat-castellan')
        driver.win(s, 'encounter.bmu2.castellan')
        capture('castellan-cleared')
        driver.go(s, 'loc.bmu2.workroom')
        capture('workroom')
        # UI marker fixture only: the real drain resolver/persistence are BM20/BM21 evidence.
        from srd.drain import reduce_hp_max
        reduce_hp_max(s._work.state.party.units['ember'], 7)
        capture('drained')
    return dict(scenes=scenes)


if __name__ == '__main__':
    output = ROOT / 'tmp/undercastle-l2-preview.json'
    output.parent.mkdir(exist_ok=True)
    data = generate()
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f'Wrote {len(data["scenes"])} BM22 development snapshots: {output}')
