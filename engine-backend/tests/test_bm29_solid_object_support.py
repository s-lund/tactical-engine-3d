"""Actual owned cabinet/fall lifecycle, no ordinary landing/egress acceptance.

Flying/Falling182, Prone186, rules/SRD_CC_v5.2.pdf; NOTICE. Solid-object
support is the accepted Source supplement, not a generic creature support rule.
"""
from copy import deepcopy

import pytest
from pydantic import ValidationError

from adventure.botanical_runtime_bodies import runtime_body_facts
from game_botanical_object_support import (ObjectSupportRef,current_object_support,
    highest_landing_support,object_aware_fall_plan,register_actual_support,support_at,
    actual_current_body,actual_current_feet,actual_support_distance_feet,actual_support_clear_path)
from models import SelectAction,Vec3
from srd.dice import Dice
from test_bm29_measured_scene_runtime import diagnostic,capture,cast_actual_fly


def actual_top():
    session,work,game,_=diagnostic()
    caster,target=cast_actual_fly(game)
    # Explicit actual diagnostic location, not claimed player path acceptance.
    target.position=Vec3(x=5,y=10,z=0)
    target.movement_mode,target.flight_altitude_feet='flight',10
    caster.concentration_rounds_left=0
    hp,rng=target.hp,work.rng.getstate()
    result=game._settle_lost_flight()[0]
    assert result.drop_feet==5 and result.rolled_damage==result.taken_damage==0
    assert result.overlapping_ids==()
    assert target.hp==hp and work.rng.getstate()==rng
    return session,work,game,target


def test_actual_lost_fly_stops_on_live_solid_top_and_retains_identity():
    session,work,game,target=actual_top()
    support=current_object_support(game,target)
    assert support.object_id=='object.cabinet' and support.top_feet==5
    assert target.position.z==0 and target.movement_mode=='ground' and target.flight_altitude_feet==0
    _,body,_=runtime_body_facts(game,target,require_hero=True)
    assert (body.foot_feet,body.body_feet)==(5,5)
    receipt=capture(session,work,game)
    row=next(row for row in receipt.heroes if row.hero_id==target.id)
    assert row.object_support==support and row.absolute_feet==row.support_feet==5
    assert 'prone' not in target.conditions


def test_actual_lost_fly_at_real_top_rebinds_with_zero_descent():
    _,work,game,_=diagnostic()
    caster,target=cast_actual_fly(game)
    target.position=Vec3(x=5,y=10,z=0)
    target.movement_mode,target.flight_altitude_feet='flight',5
    caster.concentration_rounds_left=0
    hp,rng=target.hp,work.rng.getstate()
    result=game._settle_lost_flight()[0]
    assert result.drop_feet==result.rolled_damage==result.taken_damage==0
    assert current_object_support(game,target).top_feet==5
    assert target.hp==hp and 'prone' not in target.conditions and work.rng.getstate()==rng


def test_real_object_damage_settles_another_five_foot_fall_exactly_once():
    session,work,game,target=actual_top()
    hp,rng=target.hp,work.rng.getstate()
    obj=game.units['object.cabinet']
    assert game._hurt(obj,10,Dice(work.rng),damage_type='bludgeoning')==10
    assert work.state.authored_objects[obj.id].hp==0
    assert work.state.containers['cabinet'].opened_by=='damage'
    assert current_object_support(game,target) is None
    assert target.position==Vec3(x=5,y=10,z=0)
    assert target.hp==hp and 'prone' not in target.conditions and work.rng.getstate()==rng
    _,body,_=runtime_body_facts(game,target,require_hero=True)
    assert body.foot_feet==0
    assert capture(session,work,game).heroes[0].object_support is None
    after=deepcopy((game.units,work.state))
    assert game._settle_lost_flight()==()
    assert (game.units,work.state)==after and work.rng.getstate()==rng


def test_raw_ref_cannot_grant_elevation_without_actual_landing_or_restore():
    session,work,game,_=diagnostic()
    target=game.units['fighter']
    ref=support_at(game,target,5,10,5,object_id='object.cabinet')
    before,rng=deepcopy((game.units,work.state)),work.rng.getstate()
    with pytest.raises(ValueError,match='actual_landing_callback'):
        register_actual_support(game,target,ref)
    assert (game.units,work.state)==before and work.rng.getstate()==rng


def test_stale_second_support_ref_refuses_before_first_occupant_settles():
    _,work,game,target=actual_top()
    registry=game._botanical_object_supports
    valid=registry[target.id]
    # Corrupt a second live registration: serialized data cannot rebind it.
    registry['cleric']=type(valid)(game.units['cleric'].model_copy(deep=True),valid.support)
    before,rng=deepcopy(target),work.rng.getstate()
    with pytest.raises(ValueError,match='actual_current_hero|stale_hero_binding'):
        game._hurt(game.units['object.cabinet'],10,Dice(work.rng),damage_type='bludgeoning')
    assert target==before and registry[target.id] is valid and work.rng.getstate()==rng
    assert work.state.authored_objects['object.cabinet'].hp==10


def test_support_loss_batch_preflights_corrupt_second_before_first_settlement():
    _,work,game,target=actual_top()
    registry=game._botanical_object_supports
    valid=registry[target.id]
    registry['cleric']=type(valid)(game.units['cleric'].model_copy(deep=True),valid.support)
    # Explicit post-damage diagnostic boundary: the real batch must first read
    # every affected registration, even after ordinary damage admitted HP zero.
    work.state.authored_objects['object.cabinet'].hp=0
    before,rng=deepcopy(target),work.rng.getstate()
    with pytest.raises(ValueError,match='actual_current_hero|stale_hero_binding'):
        game._settle_object_support_loss('object.cabinet')
    assert target==before and registry[target.id] is valid and work.rng.getstate()==rng


def test_joined_actual_action_and_view_consumers_preserve_supported_height():
    _,work,game,target=actual_top()
    game._start_individual_turn(target)
    before,rng=deepcopy((game.units,work.state,game._measured_movement)),work.rng.getstate()
    state=game.apply(SelectAction(unit_id=target.id))
    assert state.selected_unit_id==target.id and state.foot_heights_feet[target.id]==5
    assert state.support_heights_feet['5,10']==5
    assert current_object_support(game,target).top_feet==5
    assert (game.units,work.state,game._measured_movement)==before and work.rng.getstate()==rng
    assert game.to_state().foot_heights_feet[target.id]==5
    # Original missing-consumer refusal bytes/evidence stay frozen in the
    # independently reviewed native producer and v2 before/after packet.
    # New dedicated tests retain missing-hook/copy/owner/movement refusals.


@pytest.mark.parametrize('field,value',[
    ('top_feet',True),('top_feet',5.0),('top_feet','5'),('top_feet',0),('top_feet',6),
    ('object_id',''),('placement_sha256','bad'),
])
def test_support_ref_is_strict_and_voxel_bound(field,value):
    raw=dict(object_id='object.cabinet',placement_sha256='0'*64,top_feet=5)
    raw[field]=value
    with pytest.raises(ValidationError):
        ObjectSupportRef.model_validate(raw)


@pytest.mark.parametrize('endpoint',[(4,10,5),(5,10,0),(5,10,10),(15,10,5)])
def test_no_inferred_adjacent_or_fictional_top(endpoint):
    session,work,game,_=diagnostic()
    before,rng=deepcopy((game.units,work.state)),work.rng.getstate()
    with pytest.raises(ValueError):
        support_at(game,game.units['fighter'],*endpoint)
    assert (game.units,work.state)==before and work.rng.getstate()==rng


def test_highest_support_is_pure_and_creatures_are_never_support():
    session,work,game,_=diagnostic()
    target=game.units['fighter']
    target.position=Vec3(x=3,y=3,z=0)  # Same columns as actual Giant Spider.
    target.movement_mode,target.flight_altitude_feet='flight',15
    before,rng=deepcopy((game.units,work.state)),work.rng.getstate()
    height,ref=highest_landing_support(game,target,start_feet=15)
    assert height==0 and ref is None
    plan=object_aware_fall_plan(game,target)
    assert plan.landing.height_feet==0 and plan.landing_overlap_ids==('enemy',)
    assert (game.units,work.state)==before and work.rng.getstate()==rng


def test_stale_unit_reference_and_mutated_placement_refuse():
    session,work,game,target=actual_top()
    original=target
    game.units[target.id]=target.model_copy(deep=True)
    with pytest.raises(ValueError,match='stale_hero_binding'):
        current_object_support(game,game.units[target.id])
    game.units[target.id]=original
    placement=game._authored_object_owner.placements['object.cabinet']
    game._authored_object_owner.placements['object.cabinet']=placement.model_copy(update={'body_feet':10})
    with pytest.raises(ValueError,match='exact_owned_source_declaration'):
        current_object_support(game,target)


def test_actual_current_feet_range_and_clear_path_share_true_support():
    _,work,game,target=actual_top()
    other=game.units['cleric']
    other.position=Vec3(x=5,y=11,z=0)
    before,rng=deepcopy((game.units,work.state)),work.rng.getstate()
    assert actual_current_body(game,target).foot_feet==actual_current_feet(game,target)==5
    assert actual_current_feet(game,other)==0
    assert actual_support_distance_feet(game,target,other)==5
    assert actual_support_clear_path(game,target,other)
    assert (game.units,work.state)==before and work.rng.getstate()==rng
