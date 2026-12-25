"""F4 isolated feature fixture. Seeded location, never F5 journey evidence."""
import json
import random
from pathlib import Path


def make_lighting():
    from models import CharacterDraft
    from srd.character import finalize_character
    from parties import begin_adventure, new_party
    contract = json.loads((Path(__file__).resolve().parents[1] / 'docs/focused-party-builds.json').read_text())
    records = [finalize_character(CharacterDraft.model_validate(m['draft']), character_id=f'f4-{n}')
               for n, m in enumerate(contract['members'])]
    world = begin_adventure(new_party('F4 light check', records), 'hollowbeck')
    # Private quiet-tick scenery no longer advances the real rules RNG.
    # This diagnostic seed retains Ada's first turn; UI assertions are unchanged.
    world.rng = world.game.rng = random.Random(1644)
    world.location_id = 'loc.m3'
    world.visited_locations.add('loc.m3')
    return world
