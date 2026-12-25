"""BM14 presentation fixtures, not BM15 player journeys. SRD material: NOTICE.

Loads unchanged BM13 revision-3 run-01. Admission uses real intents; later
room snapshots deliberately seed encounter/trap outcomes for art review.
Never writes gameplay saves, candidates or the player package registry.
"""
from __future__ import annotations

import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine-backend'))

from adventure.district import DistrictSession
from adventure.district_presentation import build_maps, build_scene, load_presentation
from campaign_packages import package, undercastle_package
from models import CharacterDraft
from srd.character import finalize_character

MANIFEST = ROOT / 'engine-backend/adventure/fixtures/blackmarsh_undercastle.presentation.json'


def session():
    ir, catalog, bindings, _ = package()
    contract = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    party = [finalize_character(CharacterDraft(**m['draft']), character_id=m['draft']['name'].lower())
             for m in contract['members']]
    return DistrictSession(ir, party, catalog=catalog, bindings=bindings,
        districts=[undercastle_package()], rng=random.Random(7))


def presentation(s):
    catalog = s.catalog.model_copy(update={'assets': list(s.texts.values())})
    return load_presentation(MANIFEST, s.program, catalog, require_complete=True)


def go(s, destination):
    route = next(r for r in s.program.routes if {r.start, r.end} == {s.state.location, destination})
    return s.travel(route.id, expected_revision=s.state.revision)


def act(s, action, **kwargs):
    return s.execute(action, expected_revision=s.state.revision, **kwargs)


def talk(s, actor):
    return s.talk(actor, expected_revision=s.state.revision)


def light(s, operation='ignite'):
    if operation == 'ignite':
        from srd.carried_light import PACK_LIGHTS
        pack = next(i.id for i in s.state.party.records['ember'].carried if i.id in PACK_LIGHTS)
        s.light('unpack', 'ember', pack, expected_revision=s.state.revision)
        s.equip('ember', 'main_hand', 'torch', expected_revision=s.state.revision)
    s.light(operation, 'ember', 'torch', expected_revision=s.state.revision)


def admit(s):
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    act(s, 'action.bm.accept_survey')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.landing')
    act(s, 'action.bm.record_exterior')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    act(s, 'action.bm.partial_report', confirmed=True)
    talk(s, 'actor.bm.mara')
    act(s, 'action.bmu.request_recommendation')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.gate')
    talk(s, 'actor.bmu.ilvaren')
    act(s, 'action.bmu.accept_commission')


def generate():
    s = session()
    p = presentation(s)
    scenes = []
    setup = 'Real backend intents; level-one resource fixture, no player-journey claim.'

    def capture(key):
        scenes.append(dict(id=key, setup=setup, view=s.view().model_dump(mode='json'),
            maps=[m.model_dump(mode='json') for m in build_maps(s, p)],
            scene=build_scene(s, p).model_dump(mode='json')))

    capture('fresh')
    go(s, 'loc.bmu.dax')
    talk(s, 'actor.bmu.wenna')
    capture('dax')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.gate')
    talk(s, 'actor.bmu.ilvaren')
    capture('refused')
    go(s, 'loc.bm.harbor')
    admit(s)
    capture('admitted')
    go(s, 'loc.bmu.stair')
    capture('stair')
    go(s, 'loc.bmu.ossuary')
    capture('darkossuary')
    light(s)
    capture('ossuary')
    # Explicit synthetic setup only for downstream art; no claimed battle win.
    setup = 'Synthetic resolved ossuary and disarmed statue; real travel/light/talk projections.'
    s._work.state.encounters['encounter.bmu.ossuary'] = 'combat'
    s._work.state.traps['trap.bmu.statue'].status = 'disarmed'
    go(s, 'loc.bmu.gallery')
    capture('gallery')
    go(s, 'loc.bmu.study')
    capture('study')
    light(s, 'snuff')
    capture('darkstudy')
    go(s, 'loc.bmu.gallery')
    go(s, 'loc.bmu.ossuary')
    go(s, 'loc.bmu.pens')
    s.light('ignite', 'ember', 'torch', expected_revision=s.state.revision)
    capture('pens')
    go(s, 'loc.bmu.ossuary')
    go(s, 'loc.bmu.chapel')
    talk(s, 'actor.bmu.sefton')
    capture('chapel')
    act(s, 'action.bmu.let_leave')
    capture('departed')
    for place, action in [('ossuary', 'attack_ossuary'), ('pens', 'attack_pens'), ('chapel', 'attack_loyalists')]:
        fight = session()
        admit(fight)
        # Synthetic room positioning for visual review, followed by the actual
        # candidate's encounter intent and normal arena construction.
        fight._work.state.location = 'loc.bmu.' + place
        fight._work.state.visited_locations.add(fight.state.location)
        if place == 'chapel':
            talk(fight, 'actor.bmu.sefton')
        act(fight, 'action.bmu.' + action, confirmed=True)
        scenes.append(dict(id='combat-' + place,
            setup='Synthetic room positioning; actual candidate encounter and deployment.',
            view=fight.view().model_dump(mode='json'), maps=[],
            scene=dict(location=fight.state.location, background_url=None, portraits={}, portrait_names={}),
            combat=fight._work.game.to_state().model_dump(mode='json')))
    return dict(scenes=scenes)


if __name__ == '__main__':
    output = ROOT / 'tmp/undercastle-preview.json'
    output.parent.mkdir(exist_ok=True)
    evidence = generate()
    output.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(evidence["scenes"])} BM14 presentation snapshots: {output}')
