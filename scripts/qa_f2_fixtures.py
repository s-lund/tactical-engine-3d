"""F2 seeded feature fixture; never an F5 adventure completion claim."""
import json
from pathlib import Path
import random


def make_rewards():
    from models import CharacterDraft, SpellSelection
    from srd.character import finalize_character
    from srd.spell_access import apply_choices
    from adventure.level_choices import apply_level_choices
    from adventure.resources import advance_level
    from parties import begin_adventure, new_party
    root = Path(__file__).resolve().parents[1]
    contract = json.loads((root / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    records = [finalize_character(CharacterDraft.model_validate(m['draft'])) for m in contract['members']]
    for index, record in enumerate(records):
        record.id = f'f2-hero-{index}'
    world = begin_adventure(new_party('F2 quartet', records), 'drowned_mill')
    # Private quiet-tick scenery no longer advances the real rules RNG.
    # This diagnostic seed retains Shade's first turn; UI assertions are unchanged.
    world.rng = world.game.rng = random.Random(1620)
    for unit, member in zip(world._resource_units().values(), contract['members']):
        for level in (2, 3):
            apply_level_choices(unit, level, member['advancement'][str(level)]['choices'])
            advance_level(unit, level)
            step = member['advancement'][str(level)]
            if 'spells' in step:
                apply_choices(unit, SpellSelection.model_validate(step['spells']), unit.spell_choice_revision)
        unit.hp = unit.hp_max
        world.party_hp[unit.id] = (unit.hp, unit.hp_max)
    # Seed an already-earned Hollowbeck wand in the next adventure. Normal
    # HUD actions choose the bearer, enter combat, activate and spend charges.
    world.inventory['item.wand'] = 1
    world.item_names['item.wand'] = 'Wand of Magic Missiles'
    world.item_types['item.wand'] = 'magic_item'
    world.wand_charges = 4
    return world
