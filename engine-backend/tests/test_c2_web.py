"""Web, Spell Descriptions, rules/SRD_CC_v5.2.pdf; root NOTICE."""
from copy import deepcopy

import pytest

from game_spell_slot_turn import PAID_SPELL_SLOT_TURN_REASON
from tests.test_c2_spells import battle, cast
from models import Vec2, Vec3, MoveAction, SelectAction, SettleMoveAction, SettleCombatAction
from srd.dice import ScriptedRng


def web():
    game,caster,target=battle()
    cast(game,caster,'web',target=Vec2(x=7,y=3),confirm=True)
    game.apply(SettleCombatAction())
    return game,caster,target


def test_web_no_initial_save_but_start_save_escape_and_source_exit():
    game,caster,target=web()
    assert 'restrained' not in target.conditions
    game._status_tick('ai',unit_id=target.id)
    assert 'restrained' in target.conditions
    target.controller='player'
    game.active_side='player'
    game.apply(SelectAction(unit_id=target.id))
    game.rng=ScriptedRng([20]*10)
    cast(game,target,'escape_web',target)
    assert 'restrained' not in target.conditions
    game._web_enter(target)
    assert 'restrained' not in target.conditions  # Only first entry this turn.
    game.rng=ScriptedRng([1]*10)
    game._status_tick('player',unit_id=target.id)
    assert 'restrained' in target.conditions
    target.position=Vec3(x=0,y=0)
    game._web_cleanup()
    assert 'restrained' not in target.conditions


def test_movement_playback_stops_at_web_entry_and_rejects_remaining_path():
    game,caster,target=web()
    target.position=Vec3(x=6,y=4)
    target.controller='player'
    caster.position=Vec3(x=0,y=0)
    game.apply(SelectAction(unit_id=target.id))
    game.apply(MoveAction(unit_id=target.id,target=Vec2(x=8,y=4)))
    assert game._pending.path[-1] == (7,4)
    assert game._playback_queue
    game.apply(SettleMoveAction())
    assert (target.position.x,target.position.y)==(7,4)
    assert 'restrained' in target.conditions and game._pending is None


def test_web_burns_for_one_round_and_damages_only_starting_creatures():
    game,caster,target=web()
    game._ignite_webs(target.occupied_cells(),caster)
    before=target.hp
    game._status_tick('ai',unit_id=target.id)
    assert target.hp==before-2
    area=caster.area_effects[0]
    assert '7,6' in area.burning_tiles
    game._status_tick('player',unit_id=caster.id)
    assert '7,6' not in area.burning_tiles
    assert Vec2(x=7,y=6) not in area.tiles
    assert 'restrained' not in target.conditions


def test_web_concentration_and_light_obscuration_cleanup():
    from srd.hide import sight_lightly_obscured
    game,caster,target=web()
    assert sight_lightly_obscured(caster,target)
    assert (7,4) in game._move_layers(target)[2]
    game._end_concentration(caster.id)
    assert not sight_lightly_obscured(caster,target)
    assert (7,4) not in game._move_layers(target)[2]


def test_thunderwave_crosses_web_and_cleans_restraint_on_exit():
    game,caster,target=web()
    area=caster.area_effects[0]
    area.tiles=[Vec2(x=7,y=5)]
    # Spellcasting p105, rules/SRD_CC_v5.2.pdf: Web paid on this turn.
    before, rng = deepcopy(game.units), deepcopy(game.rng.__dict__)
    paid = deepcopy(game._spell_slot_turn)
    with pytest.raises(ValueError, match=PAID_SPELL_SLOT_TURN_REASON):
        cast(game,caster,'thunderwave',target=Vec2(x=6,y=4),confirm=True)
    assert game.units == before and game.rng.__dict__ == rng
    assert game._spell_slot_turn == paid
    caster, target = game.units[caster.id], game.units[target.id]
    area = caster.area_effects[0]
    game._end_individual_turn(caster)
    game._start_individual_turn(caster)
    game.apply(SelectAction(unit_id=caster.id))
    assert caster.spell_slots_1 == before[caster.id].spell_slots_1
    assert caster.spell_slots_2 == before[caster.id].spell_slots_2
    assert caster.concentrating_ability == 'web'
    assert not game._spell_slot_turn.paid_casts
    cast(game,caster,'thunderwave',target=Vec2(x=6,y=4),confirm=True)
    assert (target.position.x,target.position.y)==(7,4)
    assert target.id in area.triggered
    assert 'restrained' not in target.conditions
    assert caster.spell_slots_1 == before[caster.id].spell_slots_1 - 1
    assert caster.spell_slots_2 == before[caster.id].spell_slots_2
    assert caster.concentrating_ability == 'web'
    assert not caster.action_available and caster.bonus_available
