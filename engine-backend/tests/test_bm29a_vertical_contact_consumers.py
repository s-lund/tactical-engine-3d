"""Actual cast/contact/fall consumers; Web/Fly, SRD_CC_v5.2.pdf; NOTICE."""
from copy import deepcopy

import pytest

from game_c5_flight import PendingFlightMove
from models import CastAction, FlightMoveAction, SettleMoveAction, Vec3
from srd.dice import ScriptedRng
from test_bm29a_flight_consumers import ready, cast, settle


def web_arena():
    game, caster, actor = ready()
    cast(game, caster, actor.id)
    settle(game)
    actor.movement_mode, actor.flight_altitude_feet = 'flight', 5
    source = caster.model_copy(deep=True)
    source.id, source.name = 'web-sorcerer', 'Web caster'
    source.position = Vec3(x=14, y=12, z=0)
    source.status_sources, source.area_effects = [], []
    source.concentrating_ability, source.concentration_target_ids = '', []
    source.concentration_rounds_left = 0
    source.granted_abilities.append('web')
    game.units[source.id] = source
    record = game.consumable_stock.characters[caster.id].model_copy(deep=True)
    record.id, record.name = source.id, source.name
    game.consumable_stock.characters[source.id] = record
    game._start_individual_turn(source)
    game.selected_unit_id = source.id
    game.apply(CastAction(unit_id=source.id, ability_id='web',
        target={'x':actor.position.x, 'y':actor.position.y}, confirm=True))
    settle(game)
    game._start_individual_turn(actor)
    game.selected_unit_id = actor.id
    return game, caster, actor, source


def test_actual_web_cast_excludes_top_then_vertical_landing_checks_once():
    game, _, actor, source = web_arena()
    assert source.concentrating_ability == 'web'
    assert actor.flight_altitude_feet == 5 and 'restrained' not in actor.conditions
    assert not game._web_contact(actor, source.area_effects[0])
    game.rng = ScriptedRng([1, 6])
    game.apply(FlightMoveAction(unit_id=actor.id,
        target={'x':actor.position.x, 'y':actor.position.y, 'height_feet':0}))
    assert isinstance(game._pending, PendingFlightMove)
    game.apply(SettleMoveAction())
    assert actor.movement_mode == 'ground' and 'restrained' in actor.conditions
    assert game.rng._rolls == [6]
    game._web_enter(actor)
    assert game.rng._rolls == [6]


def test_actual_source_loss_falls_into_independent_web_and_never_repeats():
    game, caster, actor, source = web_arena()
    actor.flight_altitude_feet = 15
    game._project_measured_remaining(actor)
    before = actor.hp
    game.rng = ScriptedRng([3, 1, 6])
    game._end_concentration(caster.id)
    assert actor.movement_mode == 'ground' and actor.flight_altitude_feet == 0
    assert actor.hp == before - 3 and {'prone','restrained'} <= set(actor.conditions)
    assert source.concentrating_ability == 'web' and source.area_effects
    assert game.rng._rolls == [6]
    game._settle_lost_flight()
    assert actor.hp == before - 3 and game.rng._rolls == [6]


def test_mixed_gallery_floor_web_preview_refuses_without_slot_or_rng():
    game, caster, _ = ready()
    caster.position = Vec3(x=3, y=1, z=0)  # Actual gallery support10, eyes15.
    caster.granted_abilities.append('web')
    before, rng = deepcopy(game.units), game.rng.getstate()
    with pytest.raises(ValueError, match='one floor height'):
        game.apply(CastAction(unit_id=caster.id, ability_id='web',
            target={'x':3,'y':2}, confirm=True))
    assert game.units == before and game.rng.getstate() == rng
