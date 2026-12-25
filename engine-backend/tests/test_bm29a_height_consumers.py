"""Real measured dispatch and common source predicates, SRD5.2; see NOTICE.

Dash180/Speed188, Prone/Paralyzed186, Opportunity Attacks15, Cover16,
Targets106 and Web175, rules/SRD_CC_v5.2.pdf. Geometry is authored.
"""
from copy import deepcopy

import pytest

from adventure.botanical_sight import clear_path, measured_cover
from combat import resolve_unit_attack
from game_c5_flight import PendingFlightMove
from models import (CancelMoveAction, DisengageAction, FlightCancelAction,
                    FlightMoveAction, SettleCombatAction, SettleMoveAction, Vec3)
from srd.dice import Dice, ScriptedRng
from srd.saves import resolve_save
from srd.status import attack_flags
from test_bm29a_flight_consumers import ready, cast, settle


def moving():
    game, caster, actor = ready()
    cast(game, caster, actor.id)
    settle(game)
    game._start_individual_turn(actor)
    game.selected_unit_id = actor.id
    return game, caster, actor


def test_each_actual_dash_retains_its_chosen_speed_across_switches():
    game, _, actor = moving()
    game._spend_dash(actor)  # Ground Speed30: +6 squares, not +12 on takeoff.
    assert game._measured_allowances(actor) == (12, 18)
    actor.movement_mode, actor.flight_altitude_feet = 'flight', 5
    game._project_measured_remaining(actor)
    actor.action_available = True
    game._spend_dash(actor)  # Fly Speed60: another +12 shared squares.
    assert game._measured_allowances(actor) == (24, 30)
    game._record_measured_distance(actor, 8)
    actor.movement_mode, actor.flight_altitude_feet = 'ground', 0
    game._project_measured_remaining(actor)
    assert actor.movement_remaining == 16


def test_actual_state_projects_mode_speed_without_rewriting_ground_authority():
    game, _, actor = moving()
    actor.movement_mode, actor.flight_altitude_feet = 'flight', 5
    game._record_measured_distance(actor, 1)
    state = game.to_state()
    projected = next(unit for unit in state.units if unit.id == actor.id)
    assert actor.movement_max == 6 and actor.speed_feet == 30
    assert projected.movement_max == state.move_info.maximum == 12
    assert projected.movement_remaining == state.move_info.remaining == 11
    assert 'destination height' in state.move_info.label
    actor.movement_mode, actor.flight_altitude_feet = 'ground', 0
    game._project_measured_remaining(actor)
    state = game.to_state()
    assert state.move_info.maximum == 6 and state.move_info.remaining == 5


def test_actual_vertical_cancel_uses_height_and_spends_only_retained_prefix():
    game, _, actor = moving()
    x,y = actor.position.x, actor.position.y
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':x,'y':y,'height_feet':15}))
    pending = deepcopy(game._pending)
    assert isinstance(pending, PendingFlightMove) and pending.cancellable
    with pytest.raises(ValueError,match='measured height'):
        game.apply(CancelMoveAction(stop={'x':x,'y':y}))
    assert game._pending == pending and game._measured_ledger(actor).spent == 0
    with pytest.raises(ValueError,match='waypoint'):
        game.apply(FlightCancelAction(stop={'x':x,'y':y,'height_feet':20}))
    assert game._pending == pending
    game.apply(FlightCancelAction(stop={'x':x,'y':y,'height_feet':5}))
    assert actor.flight_altitude_feet == 5 and actor.movement_mode == 'flight'
    assert game._measured_ledger(actor).spent == 1
    assert game._pending is None and not game._playback_queue


def test_grounded_prone_fly_recipient_keeps_real_feature_crawling_options():
    game, _, actor = moving()
    actor.conditions.append('prone')
    before = deepcopy((game.units,game.rng.getstate()))
    paths = game._feature_move_paths(actor,'tactical_shift')
    assert paths and all(not hasattr(route,'edges') for route in paths.values())
    assert before == (game.units,game.rng.getstate())


def test_actual_common_dex_save_uses_measured_cover_above_low_body():
    game, source, target = ready()
    source.position, target.position = Vec3(x=4,y=10,z=0),Vec3(x=8,y=10,z=0)
    source.movement_mode,source.flight_altitude_feet = 'flight',15
    blocker=game.units['rogue']; blocker.position=Vec3(x=6,y=10,z=0)
    assert measured_cover(game.botanical_context,source,target,game.units.values()) == 'none'
    result=resolve_save(Dice(ScriptedRng([10])),score=target.dexterity,dc=30,
        ability='DEX',source=source,target=target,units=game.units.values(),
        botanical_context=game.botanical_context)
    assert result.extra == 0
    game.rng=ScriptedRng([10])
    game._status_save(target,'DEX',30,source=source)
    assert game.combat_log[-1].text.endswith(f'DEX save {result.total} vs 30 — failure.')


def test_airborne_ranged_attack_does_not_get_planar_prone_advantage_or_auto_crit():
    game, source, target = ready()
    source.position,target.position=Vec3(x=9,y=11,z=0),Vec3(x=10,y=11,z=0)
    source.movement_mode,source.flight_altitude_feet='flight',15
    target.conditions=['prone']
    assert attack_flags(source,target,game.units.values(),botanical_context=game.botanical_context) == (False,True)
    target.conditions=['paralyzed']
    result=resolve_unit_attack(source,target,Dice(ScriptedRng([15,16,2])),
        game.units.values(),attack_kind='ranged_spell',attack_bonus=20,
        damage_dice=1,damage_die=6,damage_modifier=0,botanical_context=game.botanical_context)
    assert result.outcome == 'hit' and not result.critical and result.damage_faces == (2,)


def test_retained_opportunity_rechecks_actual_sight_before_reaction_or_rng():
    game, _, actor=moving()
    spider=game.units['enemy']
    spider.position=Vec3(x=10,y=10,z=0)
    actor.position=Vec3(x=11,y=10,z=0)
    actor.movement_mode,actor.flight_altitude_feet='flight',5
    spider.conditions.append('blinded')
    rng=game.rng.getstate()
    assert game._try_resolve_combat(spider.id,actor.id,opportunity=True) is None
    assert spider.reaction_available and game.rng.getstate()==rng


def airborne_self():
    game, actor, _ = ready()
    actor.position = Vec3(x=11, y=10, z=0)
    cast(game, actor, actor.id)
    settle(game)
    game.apply(FlightMoveAction(unit_id=actor.id,
        target={'x':11,'y':10,'height_feet':5}))
    game.apply(SettleMoveAction())
    spider = game.units['enemy']
    spider.position = Vec3(x=9,y=10,z=0)
    return game, actor, spider


def test_actual_vertical_departure_resolves_visible_opportunity_before_ascent():
    from game_playback import PendingCombat
    game, actor, spider = airborne_self()
    game.rng = ScriptedRng([1])
    state = game.apply(FlightMoveAction(unit_id=actor.id,
        target={'x':11,'y':10,'height_feet':15}))
    assert isinstance(game._pending, PendingCombat) and game._pending.opportunity
    assert state.playback.attacker_id == spider.id and state.playback.outcome == 'miss'
    assert not spider.reaction_available and actor.flight_altitude_feet == 5
    assert game._measured_ledger(actor).spent == 1
    game.apply(SettleCombatAction())
    assert isinstance(game._pending, PendingFlightMove)
    game.apply(SettleMoveAction())
    assert actor.flight_altitude_feet == 15 and game._measured_ledger(actor).spent == 3


def test_actual_disengage_suppresses_vertical_departure_without_reaction_roll():
    game, actor, spider = airborne_self()
    game._start_individual_turn(actor)
    game.apply(DisengageAction(unit_id=actor.id))
    rng = game.rng.getstate()
    game.apply(FlightMoveAction(unit_id=actor.id,
        target={'x':11,'y':10,'height_feet':15}))
    assert isinstance(game._pending, PendingFlightMove)
    assert spider.reaction_available and game.rng.getstate() == rng
    game.apply(SettleMoveAction())
    assert actor.flight_altitude_feet == 15


def test_actual_opportunity_concentration_loss_lands_once_and_discards_ascent():
    from game_playback import PendingCombat
    game, actor, spider = airborne_self()
    before = actor.hp
    game.rng = ScriptedRng([20] + [1] * 30)
    game.apply(FlightMoveAction(unit_id=actor.id,
        target={'x':11,'y':10,'height_feet':15}))
    assert isinstance(game._pending, PendingCombat) and game._pending.opportunity
    assert actor.hp < before and not actor.concentrating_ability
    assert actor.movement_mode == 'ground' and actor.flight_altitude_feet == 0
    assert game._measured_ledger(actor).spent == 1
    game.apply(SettleCombatAction())
    assert game._pending is None and not game._playback_queue
    assert actor.movement_remaining == 5 and not spider.reaction_available
    assert sum('falls 5 feet' in entry.text for entry in game.combat_log) == 1
