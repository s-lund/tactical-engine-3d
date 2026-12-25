"""One actual cabinet-top ordinary step followed by its involuntary short fall.

Playing on a Grid/Movement pp13–14, Climbing/Crawling pp178–179 and Falling
p182, rules/SRD_CC_v5.2.pdf; NOTICE. Top5, full hero body5 and tile supports
are the accepted authored geometry. Root owns ordinary queue and view joins.
"""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, replace
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from adventure.botanical_flight import BotanicalFallPlan, FlightWaypoint, _cells, _overlap, _support
from game_botanical_object_support import ObjectSupportRef, current_object_support
from grid import NEIGHBOR_STEPS
from models import Facing, Unit, Vec3


class SupportEgressPlan(BaseModel):
    """A strict forecast, not a movement award or durable body authority."""
    model_config=ConfigDict(extra='forbid',strict=True,frozen=True,
        revalidate_instances='always',allow_inf_nan=False)
    actor_id: str = Field(min_length=1)
    location: str = Field(min_length=1)
    encounter_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    frame_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    origin: tuple[int,int]
    endpoint: tuple[int,int]
    support: ObjectSupportRef
    start_feet: Literal[5]
    landing_feet: Literal[0]
    facing: Facing
    cost_squares: float = Field(gt=0)
    mode: Literal['combat','quiet']
    elapsed_rounds: int = Field(ge=0)
    effective_speed_feet: float = Field(gt=0)
    duration_rounds: int = Field(ge=0)

    @field_validator('origin','endpoint',mode='before')
    @classmethod
    def json_tuples(cls,value,info: ValidationInfo):
        return tuple(value) if info.mode=='json' and type(value) is list else value

    @field_validator('start_feet','landing_feet',mode='before')
    @classmethod
    def actual_integer_height(cls,value):
        if type(value) is not int:
            raise ValueError('support_egress_actual_integer_height_required')
        return value

    @model_validator(mode='after')
    def one_adjacent_step(self):
        dx,dy=self.endpoint[0]-self.origin[0],self.endpoint[1]-self.origin[1]
        if (min(*self.origin,*self.endpoint)<0 or (dx,dy) not in {(x,y) for x,y,_,_ in NEIGHBOR_STEPS}
                or self.support.top_feet!=5 or self.cost_squares not in (1.,2.,3.)
                or self.duration_rounds!=(0 if self.mode=='combat' else
                    max(1,math.ceil(self.cost_squares*5/self.effective_speed_feet)))):
            raise ValueError('support_egress_invalid_one_step_plan')
        return self


def _distance(a,b):
    return min(max(5*abs(ax-bx),5*abs(ay-by),abs(a.foot_feet-b.foot_feet))
        for ax,ay in _cells(a,a.x,a.y) for bx,by in _cells(b,b.x,b.y))


def _available(game,actor):
    """Read the real combat allowance without resetting/projecting a ledger."""
    from srd.mastery import effective_speed
    remaining=actor.movement_remaining
    if type(remaining) not in (int,float) or not math.isfinite(remaining) or remaining<0:
        raise ValueError('support_egress_actual_finite_remaining_required')
    ledgers=getattr(game,'_measured_movement',{})
    if type(ledgers) is not dict:
        raise ValueError('support_egress_actual_measured_ledger_registry_required')
    ledger=ledgers.get(actor.id)
    if ledger is None:
        return min(float(remaining),float(effective_speed(actor)))
    from game_c5_flight import MeasuredMovement
    if type(ledger) is not MeasuredMovement:
        raise ValueError('support_egress_actual_measured_ledger_required')
    MeasuredMovement.model_validate(ledger.model_dump())
    ceiling=max(0.,effective_speed(actor)+ledger.dash_increase-ledger.spent)
    if ledger.projected_remaining is not None:
        ceiling=min(ceiling,ledger.projected_remaining)
    return min(float(remaining),ceiling)


def _facts(game,actor):
    from adventure.botanical_runtime_bodies import runtime_body_facts
    from game_botanical_scene_runtime import _owner,_actual_elapsed
    from srd.feature_rules import incapacitated
    from srd.grapple import held_by
    from srd.mastery import effective_speed
    owner=_owner(game)
    if (type(actor) is not Unit or game.units.get(actor.id) is not actor
            or actor.id not in owner.work.state.party.units or actor.controller!='player'
            or actor.dead or actor.hp<=0 or incapacitated(actor) or actor.dragging
            or held_by(actor,game.units.values()) or actor.movement_mode!='ground'
            or actor.flight_altitude_feet or actor.position.z!=0):
        raise ValueError('support_egress_actual_movable_ground_hero_required')
    speed=float(effective_speed(actor)*5)
    if not math.isfinite(speed) or speed<=0:
        raise ValueError('support_egress_actual_positive_speed_required')
    support=current_object_support(game,actor)
    if support is None or support.top_feet!=5:
        raise ValueError('support_egress_actual_bound_five_foot_top_required')
    context,body,others=runtime_body_facts(game,actor,require_hero=True)
    if (body.foot_feet,body.body_feet,body.width,body.height)!=(5,5,1,1):
        raise ValueError('support_egress_current_authored_hero_body_required')
    mode={'combat':'combat','explore':'quiet'}.get(owner.work.state.mode)
    if mode is None:
        raise ValueError('support_egress_actual_work_mode_required')
    return owner,context,body,others,support,speed,mode,_actual_elapsed(owner)


def _clear(context,body,others,cell,feet,*,standing):
    from adventure.botanical_flight import _can_pass
    floor=_support(context,body,*cell)
    if floor>feet or context.ceiling_feet is not None and feet+body.body_feet>context.ceiling_feet:
        raise ValueError('support_egress_full_body_clearance_required')
    contacts=tuple(other for other in others if _cells(body,*cell)&_cells(other,other.x,other.y)
        and _overlap(feet,feet+body.body_feet,other))
    if any(other.side=='scenery' for other in contacts) or (
            bool(contacts) if standing else any(not _can_pass(body,other) for other in contacts)):
        raise ValueError('support_egress_actual_body_obstruction')
    return contacts


def plan_support_egress(game,actor,endpoint):
    """Derive a pure plan from the actual source/frame and chosen adjacent XY."""
    from adventure.botanical_effect_volumes import actual_floor_layers
    from adventure.botanical_scene_positions import _hash,body_row
    from game_c5_fear import frightened_sources
    if type(endpoint) is not tuple or len(endpoint)!=2 or any(type(v) is not int or v<0 for v in endpoint):
        raise ValueError('support_egress_strict_chosen_endpoint_required')
    owner,context,body,others,support,speed,mode,elapsed=_facts(game,actor)
    origin=body.x,body.y
    dx,dy=endpoint[0]-origin[0],endpoint[1]-origin[1]
    facing=next((f for x,y,_,f in NEIGHBOR_STEPS if (x,y)==(dx,dy)),None)
    if facing is None:
        raise ValueError('support_egress_one_chosen_adjacent_endpoint_required')
    contacts=_clear(context,body,others,endpoint,5,standing=False)
    if dx and dy:
        _clear(context,body,others,(body.x+dx,body.y),5,standing=False)
        _clear(context,body,others,(body.x,body.y+dy),5,standing=False)
    # The bounded released cabinet geometry has ground0 below top5. All genuine
    # solids remain in the complete mixed frame, so none can be landed through.
    if _support(context,body,*endpoint)!=0:
        raise ValueError('support_egress_actual_lower_ground_support_required')
    _clear(context,body,others,endpoint,0,standing=True)
    floor=frozenset(game.difficult_terrain).union(*(cells for _,_,cells,feet in
        actual_floor_layers(game) if feet==0))
    hard=bool(_cells(body,*endpoint)&floor) or any(
        other.side!=body.side and other.size!='tiny' for other in contacts)
    cost=float(1+int(hard)+int('prone' in actor.conditions))
    after=replace(body,x=endpoint[0],y=endpoint[1])
    bodies={row.id:row for row in (body,*others)}
    for source in frightened_sources(game,actor):
        actual=bodies.get(source.id)
        if actual is None or _distance(after,actual)<_distance(body,actual):
            raise ValueError('support_egress_frightened_closer_edge')
    if mode=='combat' and _available(game,actor)+1e-9<cost:
        raise ValueError('support_egress_actual_remaining_movement_required')
    # Playing on a Grid p13, rules/SRD_CC_v5.2.pdf and Source G1:435:
    # the full ordinary entry must fit actual fresh Speed in quiet mode too.
    if mode=='quiet' and speed/5+1e-9<cost:
        raise ValueError('support_egress_actual_fresh_speed_required')
    return SupportEgressPlan(actor_id=actor.id,location=owner.location,encounter_id=owner.encounter_id,
        source_sha256=owner.source_sha256,
        frame_sha256=_hash([body_row(row).model_dump(mode='json') for row in sorted(
            (body,*others),key=lambda row:row.id)]),origin=origin,endpoint=endpoint,support=support,
        start_feet=5,landing_feet=0,facing=facing,cost_squares=cost,mode=mode,
        elapsed_rounds=elapsed,effective_speed_feet=speed,
        duration_rounds=0 if mode=='combat' else max(1,math.ceil(cost*5/speed)))


def revalidate_support_egress(game,actor,plan):
    if type(plan) is not SupportEgressPlan:
        raise ValueError('support_egress_exact_typed_plan_required')
    SupportEgressPlan.model_validate(plan.model_dump())
    fresh=plan_support_egress(game,actor,plan.endpoint)
    # Real interrupts may reduce Speed without moving a body. Current allowance
    # and quiet time are re-derived; source/body/one chosen edge cannot change.
    for name in SupportEgressPlan.model_fields.keys()-{'effective_speed_feet','duration_rounds'}:
        if getattr(fresh,name)!=getattr(plan,name):
            raise ValueError('support_egress_stale_actual_frame_or_edge')
    return fresh


@dataclass(frozen=True)
class _CommittedStep:
    game: object
    actor: Unit
    owner: object
    registration: object
    plan: SupportEgressPlan
    fall: BotanicalFallPlan


_COMMITTED=ContextVar('actual_committed_cabinet_egress',default=None)


def _registrations(game):
    registry=getattr(game,'_botanical_object_supports',{})
    if type(registry) is not dict:
        raise ValueError('support_egress_actual_support_registry_required')
    return registry


def _phase(game,actor):
    from game_botanical_scene_runtime import _owner
    step=_COMMITTED.get()
    if step is None or step.game is not game or step.actor is not actor:
        return None
    if (_owner(game) is not step.owner or game.units.get(actor.id) is not actor
            or (actor.position.x,actor.position.y)!=step.plan.endpoint or actor.position.z!=0
            or actor.movement_mode!='ground' or actor.flight_altitude_feet):
        raise ValueError('support_egress_corrupt_committed_step_origin')
    return step


def committed_step_origin(game,actor,fall):
    """Only the live actual callback can admit a ground-origin involuntary fall."""
    step=_phase(game,actor)
    if step is None:
        return False
    if fall is not step.fall or _registrations(game).get(actor.id) is not step.registration:
        raise ValueError('support_egress_actual_once_only_fall_required')
    return True


def committed_step_feet(game,actor):
    """Transient actual before-fall feet, never a saved or caller-owned height."""
    step=_phase(game,actor)
    if step is None or _registrations(game).get(actor.id) is not step.registration:
        return None
    return 5


def committed_step_bodies(game,actor,fall):
    if not committed_step_origin(game,actor,fall):
        return None
    from adventure.botanical_runtime_bodies import runtime_body_facts
    context,body,others=runtime_body_facts(game,actor,require_hero=True)
    if body.foot_feet!=5:
        raise ValueError('support_egress_actual_committed_body_adapter_required')
    return context,(body,*others)


def suppress_quiet_egress_turn_projection(game,actor):
    """An actual quiet step uses elapsed time, never a new combat turn budget."""
    step=_phase(game,actor)
    return step is not None and step.plan.mode=='quiet'


def commit_support_egress(game,actor,plan):
    """Private ordinary-walk seam after actual queue interrupts/revalidation.

    Root's ordinary walk dispatcher owns intent, selection, cancel, Fear/OA and
    discovery. This consumer cannot publish its transient frame. Quiet's real
    enclosing Work transaction must apply the returned plan's actual time once.
    """
    from game_botanical_scene_runtime import _owner
    from game_c5_flight import SettledFall
    fresh=revalidate_support_egress(game,actor,plan)
    if fresh.mode=='combat' and (game.selected_unit_id!=actor.id or not game._is_own_turn(actor)):
        raise ValueError('support_egress_actual_selected_player_turn_required')
    owner,context,body,others,_,_,_,_=_facts(game,actor)
    registration=_registrations(game).get(actor.id)
    if registration is None or registration.unit is not actor or registration.support!=fresh.support:
        raise ValueError('support_egress_actual_live_registration_required')
    cells=_cells(body,*fresh.endpoint)
    descent=tuple(sorted(row.id for row in others if cells&_cells(row,row.x,row.y)
        and _overlap(0,10,row)))
    fall=BotanicalFallPlan(actor.id,context,FlightWaypoint(*fresh.endpoint,5,'ground'),
        FlightWaypoint(*fresh.endpoint,0,'ground'),5,descent,())
    if _COMMITTED.get() is not None:
        raise ValueError('support_egress_nested_committed_step_refused')
    # Spend the ordinary distance while the old support is still valid. Quiet
    # preserves spent old turn flags/budget and pays through actual elapsed time.
    if fresh.mode=='combat':
        game._sync_measured_remaining(actor)
        if actor.movement_remaining+1e-9<fresh.cost_squares:
            raise ValueError('support_egress_actual_remaining_movement_required')
        game._record_measured_distance(actor,fresh.cost_squares)
    actor.position=Vec3(x=fresh.endpoint[0],y=fresh.endpoint[1],z=0)
    actor.facing=fresh.facing
    actor.moved_this_turn=True
    token=_COMMITTED.set(_CommittedStep(game,actor,_owner(game),registration,fresh,fall))
    try:
        result=game._settle_fall_plan(actor,fall)
        if (type(result) is not SettledFall or result.actor_id!=actor.id or result.drop_feet!=5
                or result.rolled_damage or result.taken_damage or result.overlapping_ids
                or current_object_support(game,actor) is not None):
            raise ValueError('support_egress_actual_complete_short_fall_required')
    finally:
        _COMMITTED.reset(token)
    return fresh,result
