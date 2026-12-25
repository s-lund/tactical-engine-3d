"""Build BM07 authoring-preview evidence through real DistrictSession intents.

This is not a picker registration, REST endpoint or player-journey certification.
Run with the backend uv environment; output is ignored tmp JSON for the local
Next authoring preview. No gameplay snapshots or frozen candidate files change.
Reused character/light mechanics follow repository NOTICE (SRD 5.2).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine-backend'))

from adventure.district import DistrictSession
from adventure.district_state import Bindings
from adventure.district_presentation import build_maps, build_scene, load_presentation
from adventure.loader import load_candidate
from models import CharacterDraft
from srd.carried_light import PACK_LIGHTS
from srd.character import finalize_character


def generate(manifest: Path) -> dict:
    ir = load_candidate(ROOT / 'docs/adventures/blackmarsh/imports/v2/run-01/candidate.yaml')
    # Explicit backend resource fixture; the intended quartet's playable journey
    # belongs to BM08, not this illustrative preview.
    party = [finalize_character(CharacterDraft(name=f'Preview hero {i + 1}', species_id='human',
                background_id='soldier', class_id='fighter'), character_id=f'hero-{i}') for i in range(4)]
    bindings = Bindings.model_validate_json((ROOT /
        'engine-backend/adventure/fixtures/blackmarsh_opening.bindings.json').read_text(encoding='utf-8'))
    session = DistrictSession(ir, party, bindings=bindings, rng=random.Random(10))
    presentation = load_presentation(manifest, session.ir, session.catalog, require_complete=True)
    scenes, intents = [], []

    def capture(key):
        scenes.append({'id': key, 'view': session.view().model_dump(mode='json'),
                       'maps': [row.model_dump(mode='json') for row in build_maps(session, presentation)],
                       'scene': build_scene(session, presentation).model_dump(mode='json'),
                       'intents': list(intents)})

    def travel(destination):
        route = next(row for row in session.ir.routes
                     if {row.start, row.end} == {session.state.location, f'loc.bm.{destination}'})
        session.travel(route.id, expected_revision=session.state.revision)
        intents.append({'kind': 'travel', 'id': route.id})

    def action(label):
        row = next(row for row in session.ir.actions if row.location == session.state.location
                   and row.label.text_id == f'bm.choice.{label}')
        session.execute(row.id, expected_revision=session.state.revision)
        intents.append({'kind': 'action', 'id': row.id})

    def talk(actor):
        session.talk(f'actor.bm.{actor}', expected_revision=session.state.revision)
        intents.append({'kind': 'talk', 'id': f'actor.bm.{actor}'})

    capture('fresh')
    travel('temple')
    talk('mara')
    capture('temple')
    action('accept')
    action('supplies_accept')
    travel('harbor')
    travel('inn')
    talk('oren')
    capture('inn')
    travel('harbor')
    capture('charter')
    travel('landing')
    talk('tavin')
    capture('landing')
    action('exterior')
    action('agree')
    travel('tower')
    capture('tower')
    travel('beacon')
    capture('beacon')
    action('beacon')
    travel('tower')
    travel('lower')
    capture('partiallower')
    action('lower')
    action('clear')
    travel('store')
    capture('darkstore')
    hero = 'hero-0'
    pack = next(row.id for row in session.state.party.records[hero].carried if row.id in PACK_LIGHTS)
    session.light('unpack', hero, pack, expected_revision=session.state.revision)
    intents.append({'kind': 'light', 'operation': 'unpack', 'hero': hero, 'item': pack})
    session.equip(hero, 'main_hand', 'torch', expected_revision=session.state.revision)
    intents.append({'kind': 'equip', 'hero': hero, 'slot': 'main_hand', 'item': 'torch'})
    session.light('ignite', hero, 'torch', expected_revision=session.state.revision)
    intents.append({'kind': 'light', 'operation': 'ignite', 'hero': hero, 'item': 'torch'})
    capture('litstore')
    return {'scenes': scenes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path,
        default=ROOT / 'engine-backend/adventure/fixtures/blackmarsh_opening.presentation.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'tmp/blackmarsh-preview.json')
    args = parser.parse_args()
    evidence = generate(args.manifest)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(evidence["scenes"])} real-intent authoring previews to {args.output}')


if __name__ == '__main__':
    main()
