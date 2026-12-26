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


@pytest.mark.parametrize('change',['source','restrained','dead','exhausted','clone','stale_ref','body','occupied','rng','owner'])
def test_refusals_before_queued_takeoff_preserve_actual_resources_and_rng(change):
    _,work,game,caster,actor=paid_top()
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':5,'y':10,'height_feet':15}))
    pending=game._pending
    if change=='source':game._end_concentration(caster.id)
    elif change=='restrained':actor.conditions.append('restrained')
    elif change=='dead':actor.dead=True;actor.hp=0
    elif change=='exhausted':
        # Diagnostic interruption installs exhausted shared distance, rather
        # than confusing exhausted walking Speed with all 60 feet of Fly.
        game._measured_movement[actor.id].spent=12
        game._measured_movement[actor.id].projected_remaining=0
        actor.movement_remaining=0
    elif change=='clone':game.units[actor.id]=actor.model_copy(deep=True);actor=game.units[actor.id]
    elif change=='stale_ref':
        old=game._botanical_object_supports[actor.id]
        game._botanical_object_supports[actor.id]=replace(old,support=old.support.model_copy(update={'placement_sha256':'0'*64}))
    elif change=='body':actor.footprint_w=2
    elif change=='occupied':
        game.units['enemy'].position=Vec3(x=5,y=10,z=0)  # Real full-body occupancy obstruction.
    elif change=='rng':game.rng=random.Random(28)
    else:work.game=None
    before,rng=snapshot(work,game)
    try:
        assert not game._validate_queued_flight(pending,actor)
    except ValueError:
        pass  # Strict corrupt-owner/body guards refuse instead of looking empty.
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


@pytest.mark.parametrize('entry', ['valid','clear','point','edge','reachable','prefix','landing'])
def test_fake_copy_and_out_of_scope_adapters_cannot_grant_a_top(entry):
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    with _frame_scope(game,actor) as (frame,adapter):
        route=FlightRoute(actor.id,frame.context,frame.movement_kind,0.,(frame.start,),())
        def call(candidate):
            if entry=='valid':return _valid_point(frame,frame.start,support_adapter=candidate)
            if entry=='clear':return _clear(frame,frame.start,support_adapter=candidate)
            if entry=='point':return _point(frame,5,10,5,support_adapter=candidate)
            if entry=='edge':return _edge(frame,frame.start,W(5,10,10,'flight'),support_adapter=candidate)
            if entry=='reachable':return flight_reachable(frame,1.,support_adapter=candidate)
            if entry=='prefix':return flight_legal_prefix(frame,route,1.,support_adapter=candidate)
            return landing_reason(frame,frame.start,support_adapter=candidate)
        for candidate in (object(),replace(adapter)):
            with pytest.raises(ValueError,match='private_frame_adapter'):call(candidate)
        with pytest.raises(ValueError,match='private_frame_adapter'):
            _checked_adapter(replace(frame),adapter)
    with pytest.raises(ValueError,match='private_frame_adapter'):call(adapter)
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


@pytest.mark.parametrize('change',['paired_rng','rng_draw','roster_table','object_table',
                                 'placement_table','record_table','support_table','clock'])
def test_each_kernel_entry_refuses_changed_actual_query_identity_or_clock(change):
    _,work,game,_,actor=paid_top()
    # Keep the mutation inside the query only long enough to test the guard;
    # restore the exact original before scope-exit validation. No invalid
    # frame may return a top or authorize a committed movement edge.
    with _frame_scope(game,actor) as (frame,adapter):
        if change=='paired_rng':
            old=game.rng
            game.rng=work.rng=random.Random(27)
            restore=lambda: (setattr(game,'rng',old),setattr(work,'rng',old))
        elif change=='rng_draw':
            old=work.rng.getstate()
            work.rng.random()
            restore=lambda:work.rng.setstate(old)
        elif change=='roster_table':
            old=game.units
            game.units=dict(old)
            restore=lambda:setattr(game,'units',old)
        elif change=='object_table':
            old=work.state.authored_objects
            work.state.authored_objects=dict(old)
            restore=lambda:setattr(work.state,'authored_objects',old)
        elif change=='placement_table':
            old=game._authored_object_owner.placements
            # The owner is frozen, but its mutable exact table must remain
            # the one captured by the actual frame. Equivalent values do not
            # make a replacement table authoritative.
            object.__setattr__(game._authored_object_owner,'placements',dict(old))
            restore=lambda:object.__setattr__(game._authored_object_owner,'placements',old)
        elif change=='record_table':
            old=game.consumable_stock.characters
            game.consumable_stock.characters=dict(old)
            restore=lambda:setattr(game.consumable_stock,'characters',old)
        elif change=='support_table':
            old=game._botanical_object_supports
            game._botanical_object_supports=dict(old)
            restore=lambda:setattr(game,'_botanical_object_supports',old)
        else:
            old=work.state.elapsed_rounds
            work.state.elapsed_rounds+=1
            restore=lambda:setattr(work.state,'elapsed_rounds',old)
        try:
            with pytest.raises(ValueError,match='stale_actual_frame_owner'):
                _valid_point(frame,frame.start,support_adapter=adapter)
        finally:
            restore()
