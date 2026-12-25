"""Real GameSession construction; synthetic diagnostic IR and fresh records.

Awakened Tree p257, Giant Spider pp350–351, Creature Size/Space p16,
rules/SRD_CC_v5.2.pdf; see NOTICE. No generated/earned/visual admission claim.
"""
from copy import deepcopy
import random

import pytest

from adventure import candidate_v6 as c
from adventure.botanical_arena import build_botanical_arena
from adventure.botanical_geometry import stand_height
from adventure.district import DistrictSession
from game import GameSession
from models import CharacterDraft
from srd.character import finalize_character
from srd.checks import check_bonus, passive_perception
from srd.dice import Dice
from srd.monsters_v6 import AWAKENED_TREE, GIANT_SPIDER, block_for
from test_bm26b_contract import encounter, raw_package
from test_candidate import action, catalog, entity


def active(*, tree=False, gallery=False):
    raw = raw_package(battle=True)
    raw['actors'].append(entity('enemy.other', location='room', name=None))
    battle = encounter(tree=tree, gallery=gallery)
    battle['combatants'].append(dict(battle['combatants'][0], actor='enemy.other', x=14 if tree else 9))
    raw['encounters'] = [battle]
    raw['actions'].extend([
        action('combat.begin', [dict(op='start_encounter', encounter='encounter.probe')],
            where='room', confirmation={'text_id': 'message'}),
        action('combat.finish', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
            where='room', trigger='combat_resolved', encounter='encounter.probe'),
    ])
    party = [finalize_character(CharacterDraft(name=key, species_id='human',
        background_id='soldier', class_id=key), character_id=key)
        for key in ('fighter', 'sorcerer', 'cleric', 'rogue')]
    host = DistrictSession(c.Candidate.model_validate(raw), party, catalog=catalog(), rng=random.Random(17))
    state = host.state
    state.location = 'room'
    state.visited_locations.add('room')
    state.known_locations.add('room')
    state.mode, state.active_encounter = 'combat', 'encounter.probe'
    return host, state


def build(host, state):
    return build_botanical_arena(host.program, state, host._work.rng,
        lambda key: host.texts[key].text)


@pytest.mark.parametrize('tree,gallery', [(False, False), (False, True), (True, False)])
def test_real_game_exact_blocks_full_footprints_and_reserved_deployment(tree, gallery):
    host, state = active(tree=tree, gallery=gallery)
    before, rng = deepcopy(state), host.rng_state()
    game = build(host, state)
    assert type(game) is GameSession
    assert state == before and host.rng_state() == rng
    assert game.rng is host._work.rng
    assert game.deployment_pending and game.initiative_order == []
    assert set(game.units) == set(state.party.units) | {'enemy', 'enemy.other'}
    assert game.void_tiles == set()
    assert game.botanical_context.encounter_id == state.active_encounter
    assert game.botanical_context.location == 'room'
    assert game.botanical_context.geometry == host.program.encounters[0].geometry
    expected = AWAKENED_TREE if tree else GIANT_SPIDER
    occupied = set()
    for key in ('enemy', 'enemy.other'):
        unit = game.units[key]
        assert block_for(unit) is expected
        assert unit.kind == ('awakened_tree_natural' if tree else 'giant_spider_natural')
        assert (unit.armor_class, unit.hp_max, unit.hp, unit.speed_feet) == (
            expected.armor_class, expected.hp, expected.hp, expected.speed_feet)
        assert unit.footprint_w == unit.footprint_h == expected.footprint_squares
        assert len(unit.occupied_cells()) == expected.footprint_squares ** 2
        assert not set(unit.occupied_cells()) & (occupied | game.deployment_zone)
        occupied |= set(unit.occupied_cells())
        assert unit.granted_abilities == [] and unit.recoverable_gear == []
        assert unit.spell_slots_1 == unit.spell_slots_2 == unit.spell_slots_3 == 0
        assert unit.feature_uses == {}
    if tree:
        assert game.grid.width == game.grid.height == 21
        assert game.units['enemy'].languages == ['common', 'elvish']
        assert game.units['enemy'].range_feet == 10
        assert game.units['enemy'].damage_resistances == ['bludgeoning', 'piercing']
        assert game.units['enemy'].damage_vulnerabilities == ['fire']
    else:
        spider = game.units['enemy']
        assert spider.languages == [] and spider.darkvision_feet == 60
        assert spider.skills == ['perception', 'stealth']
        assert spider.expertise_skills == ['perception', 'stealth']
        assert check_bonus(spider, 'perception') == 4
        assert check_bonus(spider, 'stealth') == 7 and passive_perception(spider) == 14
        assert spider.attack_name == 'Bite' and spider.range_feet == 5
    if gallery:
        assert dict(((x, y), feet) for x, y, feet in game.grid.heights)[(3, 1)] == 10
        assert stand_height(game.botanical_context.geometry, game.units['enemy']) == 0


def test_real_arena_preserves_spent_resources_conditions_inventory_and_clock():
    host, state = active(gallery=True)
    fighter = state.party.units['fighter']
    fighter.hp = state.party.records['fighter'].hp = 1
    fighter.feature_uses['second_wind'] = 0
    cleric = state.party.units['cleric']
    cleric.spell_slots_1 = 0
    cleric.hit_dice_spent = 1
    cleric.conditions.append('poisoned')
    state.elapsed_rounds, state.last_rest_round = 987, 123
    before, rng = deepcopy(state), host.rng_state()
    game = build(host, state)
    assert state == before and host.rng_state() == rng
    assert game.units['fighter'].hp == 1
    assert game.units['fighter'].feature_uses['second_wind'] == 0
    assert game.units['cleric'].spell_slots_1 == 0 and game.units['cleric'].hit_dice_spent == 1
    assert 'poisoned' in game.units['cleric'].conditions
    assert game.consumable_stock.characters['fighter'].carried == before.party.records['fighter'].carried
    game.consumable_stock.characters['fighter'].carried[0].qty += 1
    game.units['fighter'].hp = 0
    assert state == before


def test_actual_deployment_handles_full_party_footprints_and_refuses_overcapacity():
    host, state = active()
    # Synthetic footprint diagnostics, not a grant of a new player size/form.
    fighter = state.party.units['fighter']
    fighter.footprint_w = fighter.footprint_h = 2
    game = build(host, state)
    occupied = set()
    for unit in game.units.values():
        if unit.controller != 'player':continue
        cells = set(unit.occupied_cells())
        assert cells <= game.deployment_zone and not cells & occupied
        occupied |= cells
    sorcerer = state.party.units['sorcerer']
    sorcerer.footprint_w = sorcerer.footprint_h = 2
    before, rng = deepcopy(state), host.rng_state()
    with pytest.raises(ValueError, match='party_does_not_fit_deployment'):
        build(host, state)
    assert state == before and host.rng_state() == rng


@pytest.mark.parametrize('damage_type,amount,expected', [
    ('bludgeoning', 12, 6), ('piercing', 12, 6), ('slashing', 12, 12),
    ('fire', 10, 20), ('poison', 12, 12),
])
def test_actual_game_damage_authority_consumes_only_printed_tree_traits(damage_type, amount, expected):
    host, state = active(tree=True)
    game = build(host, state)
    tree = game.units['enemy']
    previous = tree.hp
    game._hurt(tree, amount, Dice(random.Random(1)), damage_type=damage_type)
    assert tree.hp == previous - expected
    assert state.actor_outcomes['enemy'] == 'alive'


@pytest.mark.parametrize('damage', [
    'unsupported_actor', 'actor_overlap', 'deployment_actor', 'edge_clipping',
    'mixed_actor_support', 'actor_not_alive', 'party_collision', 'airborne_party',
    'oversized_party', 'missing_record', 'natural_loot', 'bad_tree_language',
])
def test_invalid_construction_refuses_atomically_without_gameplay_rng(damage):
    host, state = active(tree=damage == 'bad_tree_language', gallery=damage == 'mixed_actor_support')
    encounter_row = host.program.encounters[0]
    if damage == 'unsupported_actor':encounter_row.combatants[0].creature.srd_ref = 'Giant spider'
    elif damage == 'actor_overlap':encounter_row.combatants[1].x = 4
    elif damage == 'deployment_actor':encounter_row.combatants[0].x, encounter_row.combatants[0].y = 7, 12
    elif damage == 'edge_clipping':encounter_row.combatants[0].x = 14
    elif damage == 'mixed_actor_support':encounter_row.combatants[0].y = 2
    elif damage == 'actor_not_alive':state.actor_outcomes['enemy'] = 'dead'
    elif damage == 'party_collision':
        unit = state.party.units.pop('fighter')
        record = state.party.records.pop('fighter')
        unit.id = record.id = 'enemy'
        state.party.units['enemy'], state.party.records['enemy'] = unit, record
    elif damage == 'airborne_party':state.party.units['fighter'].flight_altitude_feet = 5
    elif damage == 'oversized_party':state.party.units['fighter'].footprint_w = state.party.units['fighter'].footprint_h = 4
    elif damage == 'missing_record':del state.party.records['fighter']
    elif damage == 'natural_loot':encounter_row.combatants[0].recoverable_gear.append('longsword')
    elif damage == 'bad_tree_language':encounter_row.combatants[0].second_language = 'common'
    before, rng = deepcopy(state), host.rng_state()
    with pytest.raises(ValueError):build(host, state)
    assert state == before and host.rng_state() == rng


@pytest.mark.parametrize('change', ['mode', 'owner', 'resolved', 'location', 'dead_party'])
def test_only_actual_unresolved_owned_encounter_can_construct(change):
    host, state = active()
    if change == 'mode':state.mode = 'explore'
    elif change == 'owner':host.program.owner['encounter.probe'] = 'unknown'
    elif change == 'resolved':state.encounters['encounter.probe'] = 'combat'
    elif change == 'location':state.location = 'hub'
    elif change == 'dead_party':
        for unit in state.party.units.values():unit.dead = True
    before, rng = deepcopy(state), host.rng_state()
    with pytest.raises(ValueError):build(host, state)
    assert state == before and host.rng_state() == rng
