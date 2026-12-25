"""Owned admission-helper checks on actual public owner objects.

Giant Spider pp350–351 / Cover p179, rules/SRD_CC_v5.2.pdf; NOTICE.
These baseline tests do not install absent measured public dispatch or claim
paid Fly/native composition. The ignored production snapshot tests that seam.
"""
from copy import deepcopy

import pytest

from adventure.progression import apply_class_level
from game import GameSession
from game_monster_web import MonsterWebObject
from game_monster_web_measured import (measured_native_cells,
    measured_native_distance, measured_native_geometry, measured_native_projection,
    measured_native_sight_points, measured_native_target_legal,
    validate_measured_native_projection, validate_measured_native_records)
from models import Unit, Vec3
from srd.dice import Dice
from test_bm29a_arena import active, build


def actual_owner(*, tree=False):
    host, state = active(tree=tree)
    # Explicit synthetic L3 diagnostic. Real records/GameSession/State thereafter.
    for key, unit in state.party.units.items():
        apply_class_level(unit, 3)
        record = state.party.records[key]
        record.class_level, record.subclass = unit.class_level, unit.subclass
        record.hp, record.hp_max = unit.hp, unit.hp_max
    game = build(host, state)
    positions = {'fighter': (3, 4), 'sorcerer': (11, 12), 'cleric': (12, 12),
                 'rogue': (13, 12), 'enemy': (5, 7), 'enemy.other': (10, 7)}
    for key, (x, y) in positions.items():
        game.units[key].position = Vec3(x=x, y=y)
    game.bind_monster_web_state(host.program, state)
    assert type(game) is GameSession
    assert game._native_web_context().state is state
    assert game._native_web_context().program is host.program
    assert game.rng is host._work.rng
    return game, state


def actual_web(game):
    source = game.units['enemy']
    game.active_unit_id = source.id
    source.action_available = True
    source.feature_uses['block:monster_web'] = 1
    game.rng.seed(1)
    event = game.resolve_monster_web(source.id, 'fighter')
    assert event is not None and not event.save_success
    return [key for key, row in game._native_web_rows() if row.hp][-1]


def unchanged(game, state, call):
    before = deepcopy((game.units, game.consumable_stock.characters, state))
    rng = game.rng.getstate()
    identities = game.units, game.consumable_stock.characters, game.rng, game._native_web_context()
    try:
        return call()
    finally:
        assert before == (game.units, game.consumable_stock.characters, state)
        assert rng == game.rng.getstate()
        assert identities == (game.units, game.consumable_stock.characters,
                              game.rng, game._native_web_context())
        assert all(left is right for left, right in zip(identities,
            (game.units, game.consumable_stock.characters, game.rng, game._native_web_context())))


def test_actual_owner_geometry_retains_native_full_body_and_five_foot_eyes():
    game, state = actual_owner()
    context, bodies = unchanged(game, state, lambda: measured_native_geometry(game))
    assert context.encounter_id == state.active_encounter
    assert {body.id for body in bodies} == set(game.units)
    assert {body.body_feet for body in bodies if body.side == 'player'} == {5}
    assert {(body.width, body.height, body.body_feet) for body in bodies if body.side == 'ai'} == {(2, 2, 10)}
    spider = game.units['enemy']
    cells = measured_native_cells(game, spider)
    assert {(c.x, c.y, c.height_feet) for c in cells} == {(5, 7, 0), (6, 7, 0), (5, 8, 0), (6, 8, 0)}
    assert {point[2] for point in measured_native_sight_points(game, spider)} == {5}


def test_declared_tree_body_is_fifteen_but_its_sight_points_stay_five():
    game, state = actual_owner(tree=True)
    _, bodies = unchanged(game, state, lambda: measured_native_geometry(game))
    assert {(b.width,b.height,b.body_feet) for b in bodies if b.side=='ai'} == {(3,3,15)}
    assert {p[2] for p in measured_native_sight_points(game, game.units['enemy'])} == {5}


@pytest.mark.parametrize('height,expected', [(5, 15), (60, 60), (65, 65)])
def test_absolute_xyz_distance_helpers_do_not_grant_flight(height, expected):
    game, state = actual_owner()
    target = game.units['fighter']
    # Declared physical-position diagnostic only; not a paid Fly action.
    target.movement_mode, target.flight_altitude_feet = 'flight', height
    assert unchanged(game, state, lambda: measured_native_distance(game, game.units['enemy'], target)) == expected
    assert {c.height_feet for c in measured_native_cells(game, target)} == {height}
    assert {p[2] for p in measured_native_sight_points(game, target)} == {height+5}
    if height > 60:
        assert unchanged(game, state, lambda: measured_native_target_legal(game, game.units['enemy'], target)) is False


def test_native_ground_action_and_measured_non_solid_validation_share_real_hp_owner():
    game, state = actual_owner()
    key = actual_web(game)
    unit = game.units[key]
    assert isinstance(unit, MonsterWebObject)
    unchanged(game, state, lambda: validate_measured_native_records(game))
    assert measured_native_projection(game, key, state.monster_webs[key]) == unit
    before = game.units['fighter'].hp
    game._hurt(unit, 3, Dice(game.rng), damage_type='fire')
    assert unit.hp == state.monster_webs[key].hp == 0
    assert state.monster_webs[key].destroyed_round is not None
    assert game.units['fighter'].hp == before
    assert unit.id in game.units  # Genuine destroyed projection pending cleanup.
    unchanged(game, state, lambda: validate_measured_native_projection(game, unit))
    unchanged(game, state, lambda: validate_measured_native_records(game))
    assert 'restrained' not in game.units['fighter'].conditions
    game.units['fighter'].position.x += 1
    unchanged(game, state, lambda: validate_measured_native_records(game))
    assert state.monster_webs[key].contact_cells[0].x == 3  # Tombstone stays put.


def test_dead_source_and_dead_recipient_retain_exact_live_contact_and_independent_status():
    game, state = actual_owner()
    first = actual_web(game)
    second = actual_web(game)
    game.units['enemy'].hp, game.units['enemy'].dead = 0, True
    target = game.units['fighter']
    target.hp, target.dead = 0, True
    unchanged(game, state, lambda: validate_measured_native_records(game))
    game._hurt(game.units[first], 5, Dice(game.rng), damage_type='slashing')
    assert state.monster_webs[first].hp == 0 and state.monster_webs[second].hp == 5
    assert 'restrained' in target.conditions
    assert [e['source'] for e in target.status_sources if e['spell'] == 'monster_web'] == [second]
    unchanged(game, state, lambda: validate_measured_native_records(game))


@pytest.mark.parametrize('defect,reason', [
    ('roster_alias', 'roster_identity'), ('missing_owner', 'actual_transaction_binding'),
    ('missing_geometry', 'actual_context'),
    ('source_decl', 'actual_creature_owner'), ('record_class', 'checked_quartet'),
    ('grid', 'grid_geometry_mismatch'), ('unknown_scenery', 'scenery_geometry_not_released'),
    ('position_z', 'position_sentinel'),
    ('projection_hp', 'stale_projection'), ('projection_type', 'scenery_geometry_not_released'),
    ('contact_height', 'actual_live_contact'), ('contact_duplicate', 'contact cells are unique'),
    ('row_owner', 'actual_record_owner'), ('missing_status', 'actual_status_projection'),
])
def test_corruption_refuses_before_native_cost_or_rng(defect, reason):
    game, state = actual_owner()
    key = actual_web(game)
    if defect == 'roster_alias':
        game.units['alias'] = game.units['fighter']
    elif defect == 'missing_owner':
        del game._monster_web_context
    elif defect == 'missing_geometry':
        game.botanical_context = None
    elif defect == 'source_decl':
        game._native_web_context().program.encounters[0].combatants[0].creature.srd_ref = 'Awakened Tree'
    elif defect == 'record_class':
        game.consumable_stock.characters['fighter'].class_level = 4
    elif defect == 'grid':
        from dataclasses import replace
        game.grid = replace(game.grid, heights=game.grid.heights[:-1])
    elif defect == 'unknown_scenery':
        game.units['unknown'] = Unit(id='unknown', name='Unknown', kind='grain_sacks', controller='scenery', position=Vec3(x=2,y=2))
    elif defect == 'position_z':
        game.units['fighter'].position.z = 1
    elif defect == 'projection_hp':
        game.units[key].hp -= 1
    elif defect == 'projection_type':
        game.units[key] = Unit.model_validate(game.units[key].model_dump())
    elif defect == 'contact_height':
        state.monster_webs[key].contact_cells[0].height_feet = 5
    elif defect == 'contact_duplicate':
        state.monster_webs[key].contact_cells.append(state.monster_webs[key].contact_cells[0].model_copy())
    elif defect == 'row_owner':
        state.monster_webs[key].owner_actor = 'fighter'
    elif defect == 'missing_status':
        game.units['fighter'].status_sources = []
    source = game.units['enemy']
    source.action_available, source.feature_uses['block:monster_web'] = True, 1
    before = deepcopy((game.units, game.consumable_stock.characters, state))
    rng = game.rng.getstate()
    with pytest.raises(ValueError, match=reason):
        measured_native_target_legal(game, source, game.units['cleric'])
    assert before == (game.units, game.consumable_stock.characters, state)
    assert rng == game.rng.getstate()
    assert source.action_available and source.feature_uses['block:monster_web'] == 1


def test_copied_actor_and_recipient_are_refused_without_replacing_roster():
    game, state = actual_owner()
    assert unchanged(game, state, lambda: measured_native_target_legal(game,
        game.units['enemy'].model_copy(deep=True), game.units['fighter'])) is False
    assert unchanged(game, state, lambda: measured_native_target_legal(game,
        game.units['enemy'], game.units['fighter'].model_copy(deep=True))) is False
    with pytest.raises(ValueError, match='actual_contact_body'):
        measured_native_cells(game, game.units['fighter'].model_copy(deep=True))
