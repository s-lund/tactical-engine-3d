"""Real lower-level ground bodies remain compatible with measured consumers.

Five-foot bodies are authored geometry. Frozen flight preparation still
requires its reviewed L3–5 quartet; no lower-level flight is granted here.
"""
from copy import deepcopy

import pytest

from adventure.botanical_effect_volumes import runtime_flight_frame
from adventure.botanical_flight import flight_frame
from adventure.botanical_runtime_bodies import runtime_body_facts
from adventure.botanical_volume_navigation import volume_ground_frame
from adventure.progression import apply_class_level
from test_bm29a_arena import active, build


def ground_game(level, gallery=False):
    host, state = active(gallery=gallery)
    game = build(host, state)
    if level == 2:
        for unit in game.units.values():
            if unit.controller == 'player':
                apply_class_level(unit, 2)
                record = game.consumable_stock.characters[unit.id]
                record.class_level = 2
                record.hp, record.hp_max = unit.hp, unit.hp_max
    return game


@pytest.mark.parametrize('level', [1, 2])
@pytest.mark.parametrize('gallery', [False, True])
def test_actual_owned_ground_roster_admits_full_bodies_without_granting_flight(level, gallery):
    game = ground_game(level, gallery)
    hero = game.units['fighter']
    before = deepcopy((game.units, game.consumable_stock.characters, game.rng.getstate()))
    context, body, others = runtime_body_facts(game, hero, require_hero=True)
    assert body.id == hero.id and body.body_feet == 5 and body.foot_feet == 0
    assert {b.id for b in others} == set(game.units) - {hero.id}
    assert len([b for b in others if b.side == 'ai' and b.body_feet == 10]) == 2
    assert volume_ground_frame(game, hero).actor == body
    flight = runtime_flight_frame(game, hero)
    assert flight.source is None and flight.unavailable
    with pytest.raises(ValueError, match='checked_quartet_required'):
        flight_frame(game, hero)  # The preparation contract remains unchanged.
    assert before == (game.units, game.consumable_stock.characters, game.rng.getstate())


@pytest.mark.parametrize('level', [1, 2])
@pytest.mark.parametrize('defect', [
    'record_id', 'class', 'level', 'subclass', 'kind', 'size', 'species',
    'footprint', 'native_block', 'airborne', 'ground_altitude',
])
def test_lower_level_runtime_body_refuses_corrupt_identity_or_airborne_state(level, defect):
    game = ground_game(level)
    hero = game.units['fighter']
    record = game.consumable_stock.characters[hero.id]
    if defect == 'record_id': record.id = 'foreign'
    if defect == 'class': hero.class_kit = 'rogue'
    if defect == 'level': hero.class_level = 3
    if defect == 'subclass': hero.subclass = 'champion'
    if defect == 'kind': hero.kind = 'elf_rogue'
    if defect == 'size': hero.size = 'large'
    if defect == 'species': hero.species_id = 'elf'
    if defect == 'footprint': hero.footprint_w = 2
    if defect == 'native_block': hero.stat_block = 'giant_spider'
    if defect == 'airborne':
        hero.movement_mode, hero.flight_altitude_feet = 'flight', 10
    if defect == 'ground_altitude': hero.flight_altitude_feet = 10
    before = deepcopy((game.units, game.consumable_stock.characters, game.rng.getstate()))
    with pytest.raises(ValueError, match='ground_hero_required|ground_only|ground_sentinel'):
        runtime_body_facts(game, hero, require_hero=True)
    assert before == (game.units, game.consumable_stock.characters, game.rng.getstate())
