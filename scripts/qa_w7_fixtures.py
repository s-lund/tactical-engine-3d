"""Disposable W7 starting points, never imported by production main:app.

Seed only pre-journey state. No cache is open, no reward is collected and no
enemy is dead. SRD Equipment context: rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from uuid import uuid4
import random

from models import CharacterDraft
from parties import begin_adventure, new_party, save_world
from persist import get_store
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng

ROSTERS = [('wizard',), ('rogue', 'ranger'), ('fighter', 'barbarian', 'paladin'),
           ('fighter', 'wizard', 'cleric', 'rogue')]


def seed(runtime, scenario, size, kind):
    assert scenario in ('drowned_mill', 'hollowbeck') and size in range(1, 5)
    assert kind in ('cache', 'combat')
    records = [finalize_character(CharacterDraft(name=f'W7 {cls}', species_id='human',
               background_id='soldier', class_id=cls)) for cls in ROSTERS[size - 1]]
    store = get_store()
    for record in records:
        store.put_character(record)
    party = new_party(f'W7 {scenario} {size} {kind}', records)
    store.put_party(party)
    world = begin_adventure(party, scenario)
    cache = next(c for c in world.ir.containers if c.gear_pool)
    world.location_id = cache.location
    # A successful entry search is the seeded prerequisite; opening is a UI step.
    world.revealed_containers.add(cache.id)
    world.dice = Dice(ScriptedRng([20] * 1000))
    if scenario == 'hollowbeck':
        world._grant_item('item.crypt_key')
        world.cleared_encounters.add('encounter.ghoul')
    runtime.world_session = world
    runtime.session = world.game
    runtime.active_scenario_id = scenario
    runtime.active_save_id = str(uuid4())
    save_world(store, world, runtime.active_save_id, scenario)
    if kind == 'combat':
        encounter = world.ir.encounter('encounter.bandits' if scenario == 'drowned_mill' else 'encounter.row_skeletons')
        world.location_id = encounter.location
        world._start_combat(encounter)
        # Bounded handoff fixture: living authored opponents at 1 HP, actual
        # formation/Initiative/attacks/playback/victory remain browser actions.
        for unit in world.game.units.values():
            if unit.controller == 'ai' and not unit.bystander:
                unit.hp = 1
        world.game.rng = random.Random(7)
        world.game.ai_policy = 'hold_and_shoot'
    return world
