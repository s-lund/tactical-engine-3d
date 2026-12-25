"""Real Game/Work cabinet support and callback diagnostics, no player claim.

Grid/Movement pp13–14, Climbing/Crawling pp178–179 and Falling p182,
rules/SRD_CC_v5.2.pdf; NOTICE. Source-authored cabinet5→ground0 is bounded.
"""
from copy import deepcopy

import pytest
from pydantic import ValidationError

from game_botanical_object_support import current_object_support,actual_current_feet
from game_botanical_scene_runtime import bind_scene_runtime
from game_botanical_support_egress import (SupportEgressPlan,plan_support_egress,
    revalidate_support_egress,commit_support_egress,committed_step_origin)
from models import Vec3
from test_bm29_solid_object_support import actual_top
from test_bm29_measured_scene_runtime import capture


def actual_selected_top():
    session,work,game,target=actual_top()
    # Genuine diagnostic turn consumer; ordinary supported-view/intent joins
    # remain Root's separate integration, so no SelectAction/UI proof is claimed.
    game._start_individual_turn(target)
    game.selected_unit_id=target.id
    return session,work,game,target


def actual_quiet_top():
    session,work,game,target=actual_top()
    # Explicit diagnostic quiet frame with the required exact resource refs.
    # This does not substitute for actual combat retirement/canonical hydration.
    work.state.party.units={uid:game.units[uid] for uid in work.state.party.units}
    work.state.party.records=dict(game.consumable_stock.characters)
    work.state.mode,work.state.active_encounter='explore',None
    game._bind_revival_authority(work.state.party.records,
        elapsed_rounds=work.state.elapsed_rounds,corpse_stamps=work.state.native_corpse_stamps,quiet=True)
    bind_scene_runtime(game,session.program,work)
    target.movement_remaining=0
    target.action_available=target.bonus_available=target.reaction_available=False
    return session,work,game,target


@pytest.mark.parametrize('endpoint',[(4,10),(6,10),(5,9),(4,9),(6,9),(4,11),(6,11),(5,11)])
def test_actual_top_egress_plan_is_pure_one_ordinary_step(endpoint):
    _,work,game,target=actual_selected_top()
    before,rng=deepcopy((work.state,game.units,game._measured_movement)),work.rng.getstate()
    plan=plan_support_egress(game,target,endpoint)
    assert plan.origin==(5,10) and plan.endpoint==endpoint
    assert (plan.start_feet,plan.landing_feet,plan.cost_squares,plan.duration_rounds)==(5,0,1.,0)
    assert SupportEgressPlan.model_validate_json(plan.model_dump_json())==plan
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


def test_actual_ordinary_cost_then_real_five_foot_callback_keeps_hp_rng_and_receipt():
    session,work,game,target=actual_selected_top()
    plan=plan_support_egress(game,target,(4,10))
    hp,rng,budget=target.hp,work.rng.getstate(),target.movement_remaining
    slots=(target.spell_slots_1,target.spell_slots_2,target.spell_slots_3)
    actions=(target.action_available,target.bonus_available,target.reaction_available)
    fresh,result=commit_support_egress(game,target,plan)
    assert fresh==plan and result.drop_feet==5
    assert result.rolled_damage==result.taken_damage==0 and result.overlapping_ids==()
    assert target.position==Vec3(x=4,y=10,z=0) and target.facing=='W'
    assert target.movement_remaining==budget-1 and game._measured_movement[target.id].spent==1
    assert target.hp==hp and 'prone' not in target.conditions and work.rng.getstate()==rng
    assert (target.spell_slots_1,target.spell_slots_2,target.spell_slots_3)==slots
    assert (target.action_available,target.bonus_available,target.reaction_available)==actions
    assert current_object_support(game,target) is None and actual_current_feet(game,target)==0
    row=next(row for row in capture(session,work,game).heroes if row.hero_id==target.id)
    assert row.object_support is None and row.absolute_feet==row.support_feet==0
    before=deepcopy((game.units,work.state,game._measured_movement))
    with pytest.raises(ValueError,match='bound_five_foot_top'):
        commit_support_egress(game,target,plan)
    assert (game.units,work.state,game._measured_movement)==before and work.rng.getstate()==rng


@pytest.mark.parametrize('hard,prone,cost',[(True,False,2.),(False,True,2.),(True,True,3.)])
def test_actual_entered_cell_difficult_and_crawling_cost_once(hard,prone,cost):
    _,work,game,target=actual_selected_top()
    if hard:game.difficult_terrain.add((4,10))
    if prone:target.conditions.append('prone')
    plan=plan_support_egress(game,target,(4,10))
    budget,rng=target.movement_remaining,work.rng.getstate()
    assert plan.cost_squares==cost
    _,result=commit_support_egress(game,target,plan)
    assert target.movement_remaining==budget-cost and result.taken_damage==0
    assert ('prone' in target.conditions)==prone and work.rng.getstate()==rng


@pytest.mark.parametrize('change',['restrained','downed','dead','spent','stale_frame','occupied_endpoint','blocked_corner'])
def test_actual_interrupt_or_stale_frame_refuses_before_step_mutation(change):
    _,work,game,target=actual_selected_top()
    plan=plan_support_egress(game,target,(4,9) if change=='blocked_corner' else (4,10))
    enemy=game.units['enemy']
    if change=='restrained':target.conditions.append('restrained')
    elif change=='downed':target.hp=0
    elif change=='dead':target.dead=True;target.hp=0
    elif change=='spent':target.movement_remaining=0
    elif change=='stale_frame':enemy.position=Vec3(x=2,y=3,z=0)
    elif change=='occupied_endpoint':enemy.position=Vec3(x=3,y=10,z=0)
    else:enemy.position=Vec3(x=4,y=10,z=0)
    before,rng=deepcopy((work.state,game.units,game._measured_movement)),work.rng.getstate()
    with pytest.raises(ValueError):commit_support_egress(game,target,plan)
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    assert target.position==Vec3(x=5,y=10,z=0)


def test_actual_frightened_horizontal_edge_uses_retained_supported_feet():
    _,work,game,target=actual_selected_top()
    source=game.units['enemy']
    source.position=Vec3(x=2,y=8,z=0)
    target.conditions.append('frightened')
    target.frightened_of=source.id
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    with pytest.raises(ValueError,match='frightened_closer_edge'):
        plan_support_egress(game,target,(4,10))
    assert plan_support_egress(game,target,(6,10)).endpoint==(6,10)
    assert (work.state,game.units)==before and work.rng.getstate()==rng


def test_quiet_egress_uses_actual_speed_time_and_preserves_spent_turn_budget():
    session,work,game,target=actual_quiet_top()
    plan=plan_support_egress(game,target,(4,10))
    assert plan.mode=='quiet' and plan.duration_rounds==1 and plan.effective_speed_feet==30
    before_clock=work.state.elapsed_rounds
    hp,rng=target.hp,work.rng.getstate()
    turn=(target.movement_remaining,target.action_available,target.bonus_available,target.reaction_available)
    _,result=commit_support_egress(game,target,plan)
    assert result.drop_feet==5 and result.taken_damage==0 and target.hp==hp
    assert (target.movement_remaining,target.action_available,target.bonus_available,target.reaction_available)==turn
    assert work.state.elapsed_rounds==before_clock and work.rng.getstate()==rng
    assert capture(session,work,game).heroes[0].absolute_feet==0
    # Root must charge the one actual elapsed interval in the enclosing genuine
    # transaction. This helper never adds a fall round or advances a clock.


def test_raw_ground_fall_cannot_mint_private_committed_departure_origin():
    _,work,game,target=actual_selected_top()
    from adventure.botanical_flight import BotanicalFallPlan,FlightWaypoint,_context
    fall=BotanicalFallPlan(target.id,_context(game),FlightWaypoint(5,10,5,'ground'),
        FlightWaypoint(5,10,0,'ground'),5,(),())
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    assert committed_step_origin(game,target,fall) is False
    with pytest.raises(ValueError):game._settle_fall_plan(target,fall)
    assert (work.state,game.units)==before and work.rng.getstate()==rng


def test_quiet_egress_requires_entry_to_fit_actual_reduced_speed():
    from srd.mastery import effective_speed

    _, work, game, target = actual_quiet_top()
    target.conditions.extend(['prone', 'frost_slow'])
    game.difficult_terrain.add((4, 10))
    assert target.movement_remaining == 0

    before = deepcopy((work.state, game.units, game._measured_movement))
    rng = work.rng.getstate()
    plan = plan_support_egress(game, target, (4, 10))
    assert (plan.effective_speed_feet, plan.cost_squares, plan.duration_rounds) == (20., 3., 1)
    assert (work.state, game.units, game._measured_movement) == before
    assert work.rng.getstate() == rng

    # Quiet rounding cannot make a 15-foot entry fit an actual 10-foot Speed.
    target.mastery_marks.append({'kind': 'slow', 'source': 'enemy', 'target': target.id})
    assert effective_speed(target) * 5 == 10
    before = deepcopy((work.state, game.units, game._measured_movement))
    with pytest.raises(ValueError, match='support_egress_actual_fresh_speed_required'):
        plan_support_egress(game, target, (4, 10))
    assert (work.state, game.units, game._measured_movement) == before
    assert work.rng.getstate() == rng


def test_actual_speed_interrupt_revalidates_remaining_budget_without_refill():
    _,work,game,target=actual_selected_top()
    plan=plan_support_egress(game,target,(4,10))
    target.conditions.append('frost_slow')
    before,rng=deepcopy((work.state,game.units,game._measured_movement)),work.rng.getstate()
    fresh=revalidate_support_egress(game,target,plan)
    assert fresh.effective_speed_feet==20 and fresh.cost_squares==1
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    _,result=commit_support_egress(game,target,plan)
    assert result.taken_damage==0 and target.movement_remaining==3
    assert game._measured_movement[target.id].spent==1 and work.rng.getstate()==rng


@pytest.mark.parametrize('field,value',[('start_feet',5.0),('landing_feet',False),
    ('origin',[5,10]),('endpoint',(7,10)),('cost_squares',0.),('duration_rounds',1)])
def test_egress_plan_refuses_incomplete_or_invented_permissions(field,value):
    _,_,game,target=actual_selected_top()
    raw=plan_support_egress(game,target,(4,10)).model_dump()
    raw[field]=value
    with pytest.raises(ValidationError):SupportEgressPlan.model_validate(raw)
