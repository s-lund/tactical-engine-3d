"""Actual solid-object support facts; no movement, damage or resource owner.

Flying/Falling p182 and Prone p186, rules/SRD_CC_v5.2.pdf; see NOTICE.
Solid cabinet tops are an explicit user-authored support adaptation. Shared
movement/fall/destruction joins must call these facts; this module grants none.
"""
from __future__ import annotations

from dataclasses import dataclass
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import json
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field, model_validator

if TYPE_CHECKING:
    from models import Unit


class ObjectSupportRef(BaseModel):
    """Serialized spatial identity, distinct from the live support registration."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True,
                              revalidate_instances='always', allow_inf_nan=False)
    object_id: str = Field(min_length=1)
    placement_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    top_feet: int = Field(ge=5)

    @model_validator(mode='after')
    def strict_voxel(self):
        if self.top_feet % 5:
            raise ValueError('object_support_five_foot_top_required')
        return self


@dataclass(frozen=True)
class _Registration:
    unit: Unit
    support: ObjectSupportRef


_LANDING=ContextVar('actual_object_support_landing',default=None)


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False).encode('utf-8')).hexdigest()


from collections import OrderedDict as _OrderedDict
from threading import RLock as _RLock

_PLACEMENT_FP_LOCK = _RLock()
_PLACEMENT_FP_CACHE: _OrderedDict[int, tuple] = _OrderedDict()
_PLACEMENT_FP_MAX = 128


def placement_fingerprint(placement):
    from game_authored_object_measured import MeasuredObjectPlacement
    if type(placement) is not MeasuredObjectPlacement:
        raise ValueError('object_support_actual_typed_placement_required')
    key = id(placement)
    with _PLACEMENT_FP_LOCK:
        cached = _PLACEMENT_FP_CACHE.get(key)
        if cached is not None and cached[0] is placement:
            pdict, expected_items, mf, mf_keys, digest = cached[1], cached[2], cached[3], cached[4], cached[5]
            _get = object.__getattribute__
            if (type(placement) is MeasuredObjectPlacement
                    and MeasuredObjectPlacement.__getattribute__ is object.__getattribute__
                    and _get(placement, '__dict__') is pdict
                    and _get(placement, '__pydantic_extra__') is None
                    and _get(placement, '__pydantic_private__') is None
                    and MeasuredObjectPlacement.model_fields is mf
                    and tuple(mf.keys()) == mf_keys
                    and len(pdict) == len(expected_items)
                    and all(pdict.get(k) is v for k, v in expected_items)):
                _PLACEMENT_FP_CACHE.move_to_end(key)
                return digest
            _PLACEMENT_FP_CACHE.pop(key, None)
    checked = MeasuredObjectPlacement.model_validate(placement.model_dump())
    digest = _hash(checked.model_dump(mode='json'))
    _get = object.__getattribute__
    if (MeasuredObjectPlacement.__getattribute__ is object.__getattribute__
            and _get(placement, '__pydantic_extra__') is None
            and _get(placement, '__pydantic_private__') is None):
        pdict = _get(placement, '__dict__')
        if type(pdict) is dict:
            pos = pdict.get('position')
            if type(pos) is tuple and len(pos) == 2 and all(type(v) is int for v in pos):
                mf = MeasuredObjectPlacement.model_fields
                with _PLACEMENT_FP_LOCK:
                    _PLACEMENT_FP_CACHE[key] = (
                        placement, pdict, tuple(pdict.items()), mf, tuple(mf.keys()), digest
                    )
                    _PLACEMENT_FP_CACHE.move_to_end(key)
                    while len(_PLACEMENT_FP_CACHE) > _PLACEMENT_FP_MAX:
                        _PLACEMENT_FP_CACHE.popitem(last=False)
    return digest


def _facts(game, *, require_live=True):
    """Bound source/HP facts without recursive runtime-body validation."""
    from adventure.botanical_flight import _context, _support
    from adventure.botanical_state import AuthoredObjectState
    from adventure.composition_current import Program
    from adventure.district_state import State
    from game import GameSession
    from game_authored_object_measured import (
        _owner, _declared_body, MeasuredObjectPlacement)
    from models import Unit
    if not isinstance(game, GameSession):
        raise ValueError('object_support_actual_game_required')
    if any(not isinstance(unit,Unit) or key!=unit.id for key,unit in game.units.items()):
        raise ValueError('object_support_actual_roster_identity_required')
    owner, context = _owner(game), _context(game)
    if (not isinstance(owner.program, Program) or not isinstance(owner.state, State)
            or owner.state.package_id != owner.program.id
            or owner.state.location != context.location):
        raise ValueError('object_support_actual_source_owner_required')
    encounter = next((r for r in owner.program.encounters if r.id == context.encounter_id), None)
    if encounter is None or context.location not in {encounter.location, *encounter.noise_locations}:
        raise ValueError('object_support_current_source_geometry_required')
    from adventure.botanical_scene_positions import _source
    try:
        _,_,declarations=_source(owner.program,owner.state,context.location,
                                context.encounter_id,game.botanical_context.geometry)
    except ValueError as exc:
        if str(exc) == 'scene_position_invalid_source_geometry':
            raise ValueError('object_support_current_source_geometry_required') from exc
        raise
    declared={row.object:row for row in declarations}
    rows = {r.id: r for r in owner.program.authored_objects if r.location == context.location}
    if type(owner.placements) is not dict or set(owner.placements) != set(rows):
        raise ValueError('object_support_complete_local_source_required')
    result = {}
    for key, placement in owner.placements.items():
        placement_fingerprint(placement)
        declaration=declared.get(key)
        if (declaration is None or placement.position!=(declaration.position.x,declaration.position.y)
                or any(getattr(placement,name)!=getattr(declaration,name) for name in
                       ('footprint_w','footprint_h','support_feet','foot_feet','body_feet',
                        'solid','cover_degree','target_sample_offset_feet'))):
            raise ValueError('object_support_exact_owned_source_declaration_required')
        definition, retained = rows[key], owner.state.authored_objects.get(key)
        if (type(retained) is not AuthoredObjectState or key != placement.object_id
                or placement.location_id != context.location
                or placement.encounter_id != context.encounter_id
                or definition.noise_encounter != context.encounter_id
                or any(owner.program.owner.get(r) != owner.program.owner.get(key)
                       for r in (definition.location, definition.container, definition.noise_encounter))):
            raise ValueError('object_support_owned_hp_placement_required')
        AuthoredObjectState.model_validate(retained.model_dump())
        if retained.hp > definition.hp_max:
            raise ValueError('object_support_hp_exceeds_source')
        body = _declared_body(key, placement)
        if _support(context, body, body.x, body.y) != placement.support_feet:
            raise ValueError('object_support_source_base_changed')
        if context.ceiling_feet is not None and body.foot_feet + body.body_feet > context.ceiling_feet:
            raise ValueError('object_support_source_body_exceeds_ceiling')
        if placement.solid and (retained.hp > 0 or not require_live):
            result[key] = (placement, retained)
    return owner, context, result


def _actual_hero(game, unit):
    from models import Unit
    from consumables import ConsumableStock
    if (not isinstance(unit, Unit) or game.units.get(unit.id) is not unit
            or unit.controller != 'player' or unit.position.z != 0
            or not isinstance(game.consumable_stock, ConsumableStock)
            or unit.id not in game.consumable_stock.characters):
        raise ValueError('object_support_exact_current_hero_required')
    if any(type(v) is not int or v < 0 for v in (unit.position.x, unit.position.y)):
        raise ValueError('object_support_strict_position_required')
    return frozenset(unit.occupied_cells())


def _support_at_with_facts(game, unit, x, y, top_feet, context, rows, *, object_id=None):
    _actual_hero(game, unit)
    if any(type(v) is not int or v < 0 for v in (x, y, top_feet)):
        raise ValueError('object_support_strict_endpoint_required')
    cells = {(x + dx, y + dy) for dx in range(unit.footprint_w)
             for dy in range(unit.footprint_h)}
    candidates = []
    for key, (placement, _) in rows.items():
        coverage = {(placement.position[0] + dx, placement.position[1] + dy)
                    for dx in range(placement.footprint_w) for dy in range(placement.footprint_h)}
        if (cells <= coverage and placement.foot_feet + placement.body_feet == top_feet
                and (object_id is None or key == object_id)):
            candidates.append(ObjectSupportRef(object_id=key,
                placement_sha256=placement_fingerprint(placement), top_feet=top_feet))
    if len(candidates) != 1:
        raise ValueError('object_support_unique_live_full_footprint_top_required')
    if context.ceiling_feet is not None and top_feet + 5 > context.ceiling_feet:
        raise ValueError('object_support_full_hero_body_exceeds_ceiling')
    # Source solids are never an overlap exception, including during a fall.
    for key, (placement, _) in rows.items():
        other = {(placement.position[0] + dx, placement.position[1] + dy)
                 for dx in range(placement.footprint_w) for dy in range(placement.footprint_h)}
        if cells & other and max(top_feet, placement.foot_feet) < min(
                top_feet + 5, placement.foot_feet + placement.body_feet):
            raise ValueError('object_support_solid_body_intersection')
    return candidates[0]


def support_at(game, unit, x, y, top_feet, *, object_id=None):
    """Exact legal top at an explicit endpoint; no position or registry mutation."""
    _actual_hero(game, unit)
    if any(type(v) is not int or v < 0 for v in (x, y, top_feet)):
        raise ValueError('object_support_strict_endpoint_required')
    _, context, rows = _facts(game)
    return _support_at_with_facts(game, unit, x, y, top_feet, context, rows, object_id=object_id)


def _install_support(game, unit, support):
    _actual_hero(game, unit)
    if type(support) is not ObjectSupportRef:
        raise ValueError('object_support_typed_ref_required')
    ObjectSupportRef.model_validate(support.model_dump())
    if unit.movement_mode != 'ground' or unit.flight_altitude_feet != 0:
        raise ValueError('object_support_actual_ground_landing_required')
    expected = support_at(game, unit, unit.position.x, unit.position.y,
                          support.top_feet, object_id=support.object_id)
    if support != expected:
        raise ValueError('object_support_stale_placement_ref')
    registry = getattr(game, '_botanical_object_supports', None)
    if registry is None:
        registry = {}
        game._botanical_object_supports = registry
    if type(registry) is not dict:
        raise ValueError('object_support_corrupt_registry')
    registry[unit.id] = _Registration(unit, support)


def register_actual_support(game,unit,support):
    """Raw receipt rows cannot manufacture a new live grounded elevation."""
    scoped=_LANDING.get()
    if (scoped is None or scoped[0] is not game or scoped[1] is not unit
            or scoped[2].landing.height_feet!=support.top_feet):
        raise ValueError('object_support_actual_landing_callback_required')
    _install_support(game,unit,support)


@contextmanager
def _actual_fall_support_scope(game,unit,plan):
    """Private real C5 callback seam, established before its mode mutation."""
    from adventure.botanical_flight import BotanicalFallPlan,_context
    from game_botanical_scene_runtime import _owner
    _owner(game)  # Actual Work/Game/Program/RNG, not a caller permission flag.
    if (type(plan) is not BotanicalFallPlan or plan.actor_id!=unit.id
            or game.units.get(unit.id) is not unit or plan.context!=_context(game)
            or (plan.start.x,plan.start.y)!=(unit.position.x,unit.position.y)):
        raise ValueError('object_support_actual_fall_frame_required')
    if plan.start.mode=='flight':
        if unit.movement_mode!='flight' or unit.flight_altitude_feet!=plan.start.height_feet:
            raise ValueError('object_support_actual_airborne_origin_required')
    else:
        from game_botanical_support_egress import committed_step_origin
        if (not committed_step_origin(game,unit,plan)
                and destroyed_support_origin(game,unit).top_feet!=plan.start.height_feet):
            raise ValueError('object_support_actual_destroyed_origin_required')
    token=_LANDING.set((game,unit,plan))
    try:
        yield
    finally:
        _LANDING.reset(token)


def restore_district_supports(game,session,work):
    """Trusted actual District clone/reload binding, never a raw support setter."""
    from adventure.district import DistrictSession
    from game_botanical_scene_runtime import require_live_district_restore
    if not isinstance(session,DistrictSession):
        raise ValueError('object_support_actual_district_restore_required')
    receipt=require_live_district_restore(game,session,work)
    for row in receipt.heroes:
        if row.object_support is not None:
            _install_support(game,game.units[row.hero_id],row.object_support)


def current_object_support(game, unit):
    """No coordinate inference: actual support requires an exact live binding."""
    _actual_hero(game, unit)
    registry = getattr(game, '_botanical_object_supports', {})
    if type(registry) is not dict:
        raise ValueError('object_support_corrupt_registry')
    record = registry.get(unit.id)
    if record is None:
        return None
    if type(record) is not _Registration or record.unit is not unit:
        raise ValueError('object_support_stale_hero_binding_requires_trusted_rebind')
    if unit.movement_mode != 'ground' or unit.flight_altitude_feet:
        raise ValueError('object_support_stale_movement_binding')
    expected = support_at(game, unit, unit.position.x, unit.position.y,
        record.support.top_feet, object_id=record.support.object_id)
    if expected != record.support:
        raise ValueError('object_support_stale_placement_ref')
    return record.support


def detach_actual_support(game, unit):
    _actual_hero(game, unit)
    registry = getattr(game, '_botanical_object_supports', {})
    record = registry.get(unit.id)
    if record is not None and (type(record) is not _Registration or record.unit is not unit):
        raise ValueError('object_support_stale_hero_binding_requires_trusted_rebind')
    registry.pop(unit.id, None)


def supported_foot_feet(game, unit, terrain_feet):
    """Shared body adapter seam; never creates a support from an XY alias."""
    support = current_object_support(game, unit)
    return terrain_feet if support is None else support.top_feet


def highest_landing_support(game, unit, *, start_feet):
    """Highest real uniform full-footprint support at/below feet, no creatures."""
    from adventure.botanical_flight import FlightBody, _support
    _actual_hero(game, unit)
    if type(start_feet) is not int or start_feet < 0:
        raise ValueError('object_support_strict_actual_start_required')
    _, context, rows = _facts(game)
    body = FlightBody(unit.id, unit.position.x, unit.position.y, unit.footprint_w,
                     unit.footprint_h, start_feet, 5, unit.controller, unit.size, False)
    terrain = _support(context, body, body.x, body.y)
    if terrain > start_feet:
        raise ValueError('object_support_start_below_terrain')
    options = [(terrain, None)]
    cells = set(unit.occupied_cells())
    for key, (placement, _) in rows.items():
        coverage = {(placement.position[0]+dx, placement.position[1]+dy)
                    for dx in range(placement.footprint_w) for dy in range(placement.footprint_h)}
        top = placement.foot_feet + placement.body_feet
        if cells & coverage and not cells <= coverage and top <= start_feet:
            raise ValueError('object_support_partial_footprint_fall_not_released')
        if cells <= coverage and top <= start_feet:
            options.append((top, support_at(game, unit, body.x, body.y, top, object_id=key)))
    return max(options, key=lambda option: option[0])


def destroyed_support_origin(game, unit):
    """Read a previously real bound top for the genuine destruction fall hook.

    Does not clear it or pretend that a destroyed top still supports a body.
    The shared lifecycle must settle exactly once before ordinary publication.
    """
    _actual_hero(game, unit)
    record = getattr(game, '_botanical_object_supports', {}).get(unit.id)
    if type(record) is not _Registration or record.unit is not unit:
        raise ValueError('object_support_actual_prior_registration_required')
    _, _, rows = _facts(game, require_live=False)
    source = rows.get(record.support.object_id)
    if source is None or source[1].hp != 0:
        raise ValueError('object_support_actual_destroyed_source_required')
    placement = source[0]
    if (placement_fingerprint(placement) != record.support.placement_sha256
            or placement.foot_feet+placement.body_feet != record.support.top_feet
            or unit.movement_mode != 'ground' or unit.flight_altitude_feet != 0):
        raise ValueError('object_support_corrupt_destruction_origin')
    coverage = {(placement.position[0]+dx, placement.position[1]+dy)
                for dx in range(placement.footprint_w) for dy in range(placement.footprint_h)}
    if not set(unit.occupied_cells()) <= coverage:
        raise ValueError('object_support_stale_destruction_position')
    return record.support


def object_aware_fall_plan(game,unit):
    """Real lost-Fly spatial plan that stops on the highest solid top."""
    from adventure.botanical_flight import BotanicalFallPlan,FlightWaypoint,_cells,_overlap
    from adventure.botanical_runtime_bodies import runtime_body_facts
    context,body,others=runtime_body_facts(game,unit,require_hero=True)
    if unit.movement_mode!='flight':
        raise ValueError('object_support_actual_airborne_fall_required')
    landing,_=highest_landing_support(game,unit,start_feet=body.foot_feet)
    cells=_cells(body,body.x,body.y)
    descent=tuple(sorted(other.id for other in others if cells&_cells(other,other.x,other.y)
        and _overlap(landing,body.foot_feet+body.body_feet,other)))
    overlaps=tuple(sorted(other.id for other in others if cells&_cells(other,other.x,other.y)
        and _overlap(landing,landing+body.body_feet,other)))
    return BotanicalFallPlan(unit.id,context,FlightWaypoint(body.x,body.y,body.foot_feet,'flight'),
        FlightWaypoint(body.x,body.y,landing,'ground'),body.foot_feet-landing,descent,overlaps)


def support_loss_bodies(game,unit):
    """Previously registered real height, after actual HP0, before fall mutation.

    Multiple unsupported recipients remain physically at their prior heights
    until each genuine callback settles. This is never an admission for an
    ordinary action against an invalid support; those reads continue to refuse.
    """
    from dataclasses import replace
    from adventure.botanical_runtime_bodies import _runtime_body
    from game_authored_object_measured import _declared_body,_projection_type
    from game_monster_web import MonsterWebObject
    destroyed_support_origin(game,unit)
    _,context,live=_facts(game)
    registry=getattr(game,'_botanical_object_supports',{})
    bodies=[]
    for actor in game.units.values():
        if isinstance(actor,MonsterWebObject):
            continue  # Native Web is never solid or a support surface.
        if actor.controller=='scenery':
            if type(actor) is not _projection_type():
                raise ValueError('object_support_unknown_scenery')
            row=live.get(actor.id)
            if row is not None:
                bodies.append(_declared_body(actor.id,row[0]))
            continue
        # Frozen body checker establishes actual identity/build/terrain. The
        # shared successor adapter must not route this pre-settlement read back
        # through stale ordinary-support admission.
        from adventure.botanical_runtime_bodies import _runtime_hero_body_height
        from adventure.botanical_flight import FlightBody,_support
        from game_district_summons import is_arena_summon
        if actor.controller=='player' and not is_arena_summon(actor):
            height=_runtime_hero_body_height(game,actor)
            physical=FlightBody(actor.id,actor.position.x,actor.position.y,
                actor.footprint_w,actor.footprint_h,0,height,actor.controller,actor.size,False)
            terrain=_support(context,physical,physical.x,physical.y)
            if actor.movement_mode=='flight':
                feet=actor.flight_altitude_feet
                if type(feet) is not int or feet<=terrain or feet%5:
                    raise ValueError('object_support_corrupt_actual_airborne_body')
            else:
                if actor.movement_mode!='ground' or actor.flight_altitude_feet:
                    raise ValueError('object_support_corrupt_actual_ground_body')
                record=registry.get(actor.id)
                if record is None:
                    feet=terrain
                else:
                    if type(record) is not _Registration or record.unit is not actor:
                        raise ValueError('object_support_stale_hero_binding_requires_trusted_rebind')
                    all_rows=_facts(game,require_live=False)[2]
                    source=all_rows.get(record.support.object_id)
                    if source is None or placement_fingerprint(source[0])!=record.support.placement_sha256:
                        raise ValueError('object_support_corrupt_actual_pending_loss')
                    feet=record.support.top_feet
            if context.ceiling_feet is not None and feet+height>context.ceiling_feet:
                raise ValueError('object_support_full_hero_body_exceeds_ceiling')
            from srd.feature_rules import incapacitated
            bodies.append(replace(physical,foot_feet=feet,incapacitated=incapacitated(actor)))
        else:
            bodies.append(_runtime_body(game,context,actor))
    return context,tuple(bodies)


def support_loss_plan(game,unit):
    from adventure.botanical_flight import BotanicalFallPlan,FlightWaypoint,_cells,_overlap
    previous=destroyed_support_origin(game,unit)
    context,bodies=support_loss_bodies(game,unit)
    landing,_=highest_landing_support(game,unit,start_feet=previous.top_feet)
    if landing>previous.top_feet:
        raise ValueError('object_support_actual_loss_cannot_raise_support')
    body=next(row for row in bodies if row.id==unit.id)
    cells=_cells(body,body.x,body.y)
    others=[row for row in bodies if row.id!=unit.id]
    descent=tuple(sorted(row.id for row in others if cells&_cells(row,row.x,row.y)
        and _overlap(landing,previous.top_feet+body.body_feet,row)))
    overlaps=tuple(sorted(row.id for row in others if cells&_cells(row,row.x,row.y)
        and _overlap(landing,landing+body.body_feet,row)))
    return BotanicalFallPlan(unit.id,context,FlightWaypoint(body.x,body.y,previous.top_feet,'ground'),
        FlightWaypoint(body.x,body.y,landing,'ground'),previous.top_feet-landing,descent,overlaps)


def commit_actual_landing_support(game,unit,plan):
    """Called only by the actual fall/movement consumer after committing mode/XY."""
    from adventure.botanical_flight import BotanicalFallPlan
    if (type(plan) is not BotanicalFallPlan or plan.actor_id!=unit.id
            or (unit.position.x,unit.position.y)!=(plan.landing.x,plan.landing.y)
            or unit.movement_mode!='ground' or unit.flight_altitude_feet):
        raise ValueError('object_support_actual_committed_landing_required')
    feet,ref=highest_landing_support(game,unit,start_feet=plan.start.height_feet)
    if feet!=plan.landing.height_feet:
        raise ValueError('object_support_stale_actual_landing_plan')
    detach_actual_support(game,unit)
    if ref is not None:
        register_actual_support(game,unit,ref)


def actual_current_body(game,unit):
    """Same real mixed roster and current support facts used by fall/capture."""
    from adventure.botanical_runtime_bodies import runtime_body_facts
    if getattr(game,'_botanical_scene_owner',None) is not None:
        from game_botanical_scene_runtime import _owner
        _owner(game)
    _,body,_=runtime_body_facts(game,unit)
    return body


def actual_current_feet(game,unit):
    return actual_current_body(game,unit).foot_feet


def actual_support_distance_feet(game,a,b):
    """Released minimum footprint-pair maximum metric, with actual feet."""
    ab,bb=actual_current_body(game,a),actual_current_body(game,b)
    return min(max(5*abs(ax-bx),5*abs(ay-by),abs(ab.foot_feet-bb.foot_feet))
        for ax,ay in a.occupied_cells() for bx,by in b.occupied_cells())


def actual_support_clear_path(game,observer,target):
    """Actual body/support version of the released geometric clear-path policy.

    Uses the same five-foot samples, open solid interiors and total-block
    selection as botanical_sight.clear_path. It does not decide visibility,
    darkness, invisibility, fear, target eligibility or spell resource costs.
    """
    from adventure.botanical_runtime_bodies import runtime_body_facts
    from adventure.botanical_sight import _boxes,_hits
    from los import tile_samples
    source=actual_current_body(game,observer)
    destination=actual_current_body(game,target)
    if observer.id==target.id:
        return True
    context,_,others=runtime_body_facts(game,observer)
    geometry=game.botanical_context.geometry
    ceiling=geometry.ceiling_feet or 20  # Existing released wall policy.
    blocks=list(_boxes(((p.x,p.y) for p in geometry.blocked_cells),0,ceiling))
    blocks.extend(box for row in geometry.surfaces if row.height_feet
        for box in _boxes(((row.x,row.y),),0,row.height_feet))
    for key,degree in observer.terrain_cover.items():
        if degree=='total':
            blocks.extend(_boxes((tuple(map(int,key.split(','))),),0,ceiling))
    for body in others:
        if body.id==target.id:
            continue
        unit=game.units[body.id]
        degree=unit.cover_degree
        if degree is None:
            degree='half' if unit.controller!='scenery' else 'total'
        if degree=='total':
            blocks.extend(_boxes(unit.occupied_cells(),body.foot_feet,body.foot_feet+body.body_feet))
    def samples(unit,body):
        return tuple((x*5,y*5,body.foot_feet+5)
            for cell in unit.occupied_cells() for x,y in tile_samples(cell))
    return any(not any(_hits(a,b,box) for box in blocks)
        for a in samples(observer,source) for b in samples(target,destination))
