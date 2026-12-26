"""Split companion suite for ``test_bm28_support_flight.py`` (parallel verify balance; 0 dropped tests)."""
from copy import deepcopy
from dataclasses import replace
import random

import pytest

from adventure.botanical_arena import build_botanical_arena
from adventure.botanical_flight import (FlightRoute, FlightWaypoint as W, _clear, _edge,
    _point, _valid_point, flight_reachable, flight_legal_prefix, landing_reason)
from adventure.botanical_scene_positions import initialize_scene_positions
from adventure.district import DistrictSession
from game import GameSession
from game_botanical_flight_sources import checked_fly_source
from game_botanical_object_support import (actual_current_feet,
    current_object_support, register_actual_support, support_at)
from game_botanical_scene_runtime import bind_scene_runtime
from game_botanical_support_flight import (BotanicalSupportFlightMixin,
    _checked_adapter, _frame_scope)
from game_c5_flight import PendingFlightMove
from models import (ArmAction, CastAction, DecideAction, FlightCancelAction, FlightMoveAction,
    DashAction, LevelUpAction, MoveAction, SelectAction, SettleCombatAction, SettleMoveAction,
    Vec2, Vec3)
from srd.character import finalize_character
from srd.dice import Dice
from srd.spell_access import always_prepared
from test_bm26b_contract import geometry
from test_bm29_measured_scene_runtime import capture
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate
from test_district_progression import BUILD, action_for

from test_bm28_support_flight import (
    actual_factory,
    drain,
    move,
    paid_cast,
    paid_top,
    snapshot,
    turn,
)


def test_raw_receipt_and_detached_pending_cannot_mint_actual_landing():
    _,work,game,_,actor=paid_top()
    ref=support_at(game,actor,5,10,5,object_id='object.cabinet')
    before,rng=snapshot(work,game)
    with pytest.raises(ValueError,match='landing_callback'):register_actual_support(game,actor,ref)
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':5,'y':10,'height_feet':10}))
    with pytest.raises(ValueError,match='exact_active_pending'):
        game._settle_flight_move(replace(game._pending),actor)
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


def test_ordinary_move_after_paid_fly_still_egresses_one_step_and_falls_immediately():
    _,work,game,_,actor=paid_top()
    before=game._measured_movement[actor.id].spent
    hp,rng=actor.hp,work.rng.getstate()
    game.apply(MoveAction(unit_id=actor.id,target=Vec2(x=4,y=10)))
    game.apply(SettleMoveAction())
    assert actor.position==Vec3(x=4,y=10,z=0) and actual_current_feet(game,actor)==0
    assert current_object_support(game,actor) is None
    assert game._measured_movement[actor.id].spent==before+1
    assert actor.hp==hp and work.rng.getstate()==rng


@pytest.mark.parametrize('airborne',[False,True])
def test_actual_quiet_borrowed_owner_expiry_preserves_resources_and_real_top_receipt(airborne):
    from adventure.district_combat import collect_aftermath
    from adventure import district_services as services
    from game_botanical_quiet import quiet_geometry_owner
    from game_botanical_scene_elapsed import native_elapsed_transaction
    session,work,game,caster,actor=paid_top()
    if airborne:move(game,actor,5,10,10)
    # Actual damage/terminal/aftermath consumers; diagnostic accelerated combat,
    # never a fake combat_over flag or substituted quiet resource map.
    enemy=game.units['enemy']
    game._hurt(enemy,enemy.hp+enemy.hp_max,Dice(work.rng))
    game._check_combat_over()
    collect_aftermath(session.program,work.state,game,work=work)
    work.state.active_encounter=None
    work.game=None
    assert work.state.mode=='explore'
    baseline=deepcopy(work.state)
    speculative=deepcopy(work)  # Same genuine speculative-copy boundary as District.
    hp=speculative.state.party.units[actor.id].hp
    rounds=speculative.state.party.units[caster.id].concentration_rounds_left
    with native_elapsed_transaction(session,speculative), \
            quiet_geometry_owner(speculative,session.program,session=session) as owner:
        borrowed=owner.bind()
        unit=speculative.state.party.units[actor.id]
        assert borrowed.units[unit.id] is unit and borrowed.rng is speculative.rng
        if airborne:
            assert unit.movement_mode=='flight' and actual_current_feet(borrowed,unit)==10
            assert current_object_support(borrowed,unit) is None
        else:assert current_object_support(borrowed,unit).top_feet==5
        resources=(unit.movement_remaining,unit.action_available,unit.bonus_available,
                   unit.reaction_available,unit.spell_slots_3)
        services.elapse(speculative.state,rounds,speculative.rng)
        owner.synchronize_elapsed()
        assert current_object_support(borrowed,unit).top_feet==5 and unit.hp==hp
        assert (unit.movement_remaining,unit.action_available,unit.bonus_available,
                unit.reaction_available,unit.spell_slots_3)==resources
    assert speculative.game is None and work.state==baseline
    row=next(row for row in speculative.state.scene_positions['room'].heroes if row.hero_id==actor.id)
    assert row.absolute_feet==row.support_feet==5 and row.object_support


def test_full_source_signature_is_bounded_to_pure_scope_entry_and_exit(monkeypatch):
    import game_botanical_support_flight as consumer
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    registration=game._botanical_object_supports[actor.id]
    original=consumer._source_signature
    calls=[]

    def counted(actual_game,actual_owner):
        calls.append((actual_game,actual_owner))
        return original(actual_game,actual_owner)

    monkeypatch.setattr(consumer,'_source_signature',counted)
    with _frame_scope(game,actor) as (frame,adapter):
        assert len(calls)==1
        for _ in range(3):
            assert _valid_point(frame,frame.start,support_adapter=adapter)
            assert _clear(frame,frame.start,support_adapter=adapter)
            assert _point(frame,5,10,5,support_adapter=adapter)==frame.start
            assert _edge(frame,frame.start,W(5,10,10,'flight'),support_adapter=adapter)
        routes=flight_reachable(frame,1.,ground_allowance_squares=1.,support_adapter=adapter)
        route=routes[W(5,10,10,'flight')]
        assert flight_legal_prefix(frame,route,1.,ground_allowance_squares=1.,
                                   support_adapter=adapter).route==route
        assert landing_reason(frame,frame.start,support_adapter=adapter) is None
        assert len(calls)==1  # No full serialization at nested solver entries.
    assert len(calls)==2 and calls[0][0] is game and calls[1][0] is game
    assert calls[0][1] is calls[1][1] is game._botanical_scene_owner
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    assert game.units[actor.id] is actor and game._botanical_object_supports[actor.id] is registration


@pytest.mark.parametrize('change',['owners','placements','scenes','objects','surfaces','blocked','heights'])
def test_exact_source_container_replacement_refuses_at_the_next_kernel_entry(change):
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    with _frame_scope(game,actor) as (frame,adapter):
        if change=='owners':target,field=adapter.program,'owner'
        elif change=='placements':target,field=adapter.program,'object_placements'
        elif change=='scenes':target,field=adapter.program,'measured_scenes'
        elif change=='objects':target,field=adapter.program,'authored_objects'
        elif change=='surfaces':target,field=adapter.geometry,'surfaces'
        elif change=='blocked':target,field=adapter.geometry,'blocked_cells'
        else:target,field=adapter.grid,'heights'
        original=getattr(target,field)
        copied=dict(original) if isinstance(original,dict) else (
            tuple(list(original)) if isinstance(original,tuple) else list(original))
        assert copied==original and copied is not original
        object.__setattr__(target,field,copied)
        try:
            with pytest.raises(ValueError,match='stale_actual_frame_owner'):
                _valid_point(frame,frame.start,support_adapter=adapter)
        finally:
            object.__setattr__(target,field,original)
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


@pytest.mark.parametrize('change',['owner_value','object_value','surface_value'])
def test_in_place_source_value_corruption_cannot_escape_the_full_exit_proof(change):
    import game_botanical_support_flight as consumer
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    restore=None
    try:
        with pytest.raises(ValueError):
            with _frame_scope(game,actor) as (frame,adapter):
                assert _valid_point(frame,frame.start,support_adapter=adapter)
                if change=='owner_value':
                    key='object.cabinet'
                    original=adapter.program.owner[key]
                    restore=lambda:adapter.program.owner.__setitem__(key,original)
                    adapter.program.owner[key]='source-corruption-diagnostic'
                elif change=='object_value':
                    row=next(row for row in adapter.program.authored_objects if row.id=='object.cabinet')
                    original=row.armor_class
                    restore=lambda:setattr(row,'armor_class',original)
                    row.armor_class=original+1
                else:
                    row=next(row for row in adapter.geometry.surfaces if (row.x,row.y)==(5,10))
                    original=row.height_feet
                    restore=lambda:setattr(row,'height_feet',original)
                    row.height_feet=original+5
                # In-place values remain owned by the same aliases. A complete
                # fresh Source/canonical snapshot must refuse before returning.
    finally:
        if restore is not None:restore()
    assert consumer._FRAME.get() is None
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


def test_actual_commit_rechecks_full_source_before_mutating_the_original_actor(monkeypatch):
    import game_botanical_support_flight as consumer
    _,work,game,_,actor=paid_top()
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':5,'y':10,'height_feet':10}))
    before,rng=snapshot(work,game)
    registration=game._botanical_object_supports[actor.id]
    original_commit=consumer._commit_edge
    entered=[]

    def corrupt_before_actual_commit(actual_game,actual_actor,pending,edge,frame,adapter):
        assert actual_game is game and actual_actor is actor
        row=next(row for row in adapter.program.authored_objects if row.id=='object.cabinet')
        original=row.armor_class
        row.armor_class=original+1
        entered.append(row)
        try:
            return original_commit(actual_game,actual_actor,pending,edge,frame,adapter)
        finally:
            row.armor_class=original

    monkeypatch.setattr(consumer,'_commit_edge',corrupt_before_actual_commit)
    with pytest.raises(ValueError,match='changed_source_before_actual_commit'):
        game.apply(SettleMoveAction())
    assert len(entered)==1 and consumer._FRAME.get() is None and consumer._COMMIT.get() is None
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    assert game.units[actor.id] is actor and game._botanical_object_supports[actor.id] is registration
