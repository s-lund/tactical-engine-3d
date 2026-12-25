"""Actual measured authored-object admission; no placement or quiet defaults.

Attack p177, Breaking Objects pp177-178, Shatter p161, SRD_CC_v5.2.pdf;
see NOTICE. Root supplies the reviewed physical frame and shared dispatch. The
actual _ObjectOwner/State retains HP/container authority and the same Game RNG.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from adventure.botanical_flight import FlightBody, _context, _support
from adventure.botanical_runtime_bodies import _runtime_body as _body
from adventure.botanical_state import AuthoredObjectState
from models import Unit, Vec3
from srd.monsters_v6 import block_for


_COMPLETED_PROJECTION = ContextVar('actual_completed_quiet_object_projection', default=None)


def _require_completed_projection(game, owner):
    """A finished real interval permits this scoped projection, never an action."""
    from game_botanical_quiet import current_quiet_geometry_owner
    from game_botanical_scene_elapsed import current_native_elapsed, require_completed_quiet_defeat
    scope = _COMPLETED_PROJECTION.get()
    native = current_native_elapsed(owner.state, game.rng)
    if (scope is None or scope[0] is not game or scope[1] is not owner
            or native is None or scope[2] is not native
            or native.work.state is not owner.state or native.program is not owner.program):
        raise ValueError('measured_object_actual_completed_projection_required')
    quiet = current_quiet_geometry_owner(native.work, owner.program)
    if quiet is None or quiet is not scope[3] or quiet.game is not game:
        raise ValueError('measured_object_actual_completed_projection_required')
    require_completed_quiet_defeat(owner.program, native.work, game, quiet._native)


@contextmanager
def measured_object_view_scope(game):
    """Retain all object checks while projecting an original completed defeat."""
    if not uses_measured_objects(game):
        yield
        return
    owner = _owner(game)
    if owner.state.mode != 'defeated':
        yield
        return
    from game_botanical_quiet import current_quiet_geometry_owner
    from game_botanical_scene_elapsed import current_native_elapsed
    native = current_native_elapsed(owner.state, game.rng)
    quiet = (None if native is None else
             current_quiet_geometry_owner(native.work, owner.program))
    if _COMPLETED_PROJECTION.get() is not None:
        raise ValueError('measured_object_nested_completed_projection_refused')
    token = _COMPLETED_PROJECTION.set((game, owner, native, quiet))
    try:
        _require_completed_projection(game, owner)
        yield
    finally:
        _COMPLETED_PROJECTION.reset(token)


class MeasuredObjectPlacement(BaseModel):
    """Explicit immutable declaration; no inferred geometry or authority flag."""
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)
    object_id: str = Field(min_length=1)
    location_id: str = Field(min_length=1)
    encounter_id: str = Field(min_length=1)
    position: tuple[int, int]
    footprint_w: int = Field(ge=1, le=8)
    footprint_h: int = Field(ge=1, le=8)
    support_feet: int = Field(ge=0)
    foot_feet: int = Field(ge=0)
    body_feet: int = Field(ge=5)
    solid: bool
    cover_degree: Literal['none', 'half', 'three_quarters', 'total']
    target_sample_offset_feet: Literal[5]

    @field_validator('target_sample_offset_feet', mode='before')
    @classmethod
    def actual_integer_sample(cls, value):
        # Pydantic Literal equality alone admits 5.0, even in a strict model.
        if type(value) is not int:
            raise ValueError('measured_object_integer_target_sample_required')
        return value

    @model_validator(mode='after')
    def supported_voxel_body(self):
        if min(self.position) < 0 or self.foot_feet != self.support_feet:
            raise ValueError('measured_object_explicit_supported_fixed_body_required')
        if any(value % 5 for value in (self.support_feet, self.foot_feet, self.body_feet)):
            raise ValueError('measured_object_five_foot_voxels_required')
        return self

    def __deepcopy__(self, memo=None):
        # All fields are immutable scalars/tuples. Real Work replay copies State,
        # not this source declaration, so projection/source identity can survive.
        return self


@lru_cache(maxsize=1)
def _projection_type():
    """Lazy actual subtype: the shared owner is absent on preparation's base."""
    try:
        from game_authored_object_attack import AuthoredObjectUnit
    except ImportError as error:
        raise ValueError('measured_object_owner_consumer_not_installed') from error

    class MeasuredAuthoredObjectUnit(AuthoredObjectUnit):
        measured_placement: MeasuredObjectPlacement

    return MeasuredAuthoredObjectUnit


def _owner(game):
    try:
        from game_authored_object_attack import _ObjectOwner
    except ImportError as error:
        raise ValueError('measured_object_owner_consumer_not_installed') from error
    if not hasattr(game, '_authored_object_owner'):
        raise ValueError('measured_object_actual_owner_required')
    owner = game._object_owner()
    if type(owner) is not _ObjectOwner:
        raise ValueError('measured_object_actual_owner_required')
    return owner


def _facts(game, owner, *, allow_completed_projection=True):
    from adventure.composition_current import Program
    from adventure.district_state import State
    from game import GameSession
    from game_monster_web import MonsterWebObject

    if not isinstance(game, GameSession):
        raise ValueError('measured_object_actual_game_required')
    from game_botanical_scene_elapsed import require_native_timer
    detached = require_native_timer(game,owner)
    if (not isinstance(owner.program, Program) or not isinstance(owner.state, State)
            or owner.state.package_id != owner.program.id
            or detached is None and not set(owner.state.party.units) <= game.units.keys()):
        raise ValueError('measured_object_actual_program_state_required')
    context = _context(game)
    encounter = next((row for row in owner.program.encounters if row.id == context.encounter_id), None)
    from adventure.botanical_navigation import _arena_geometry_equal
    if (encounter is None or (detached is None and context.location != owner.state.location)
            or context.location not in {encounter.location, *encounter.noise_locations}
            or owner.program.owner.get(context.location) != owner.program.owner.get(encounter.id)
            or not _arena_geometry_equal(encounter.geometry, game.botanical_context.geometry)
            or (detached is None and owner.state.mode == 'combat' and owner.state.active_encounter != encounter.id)):
        raise ValueError('measured_object_actual_local_geometry_required')
    if owner.state.mode not in {'combat', 'explore'}:
        if not allow_completed_projection or owner.state.mode != 'defeated':
            raise ValueError('measured_object_actual_local_geometry_required')
        _require_completed_projection(game, owner)
    native = getattr(game, '_monster_web_context', None)
    if native is not None:
        actual = game._native_web_context()
        if actual.program is not owner.program or actual.state is not owner.state:
            raise ValueError('measured_object_actual_native_owner_identity_required')
    if any(not isinstance(unit, Unit) or key != unit.id for key, unit in game.units.items()):
        raise ValueError('measured_object_roster_identity')
    declarations = {row.actor: row for row in encounter.combatants}
    for unit in game.units.values():
        if unit.controller == 'scenery':
            if type(unit) is MonsterWebObject or type(unit) is _projection_type():
                continue
            # Ordinary typed objects can be upgraded only during preflight bind;
            # retained-record reads subsequently require the measured exact type.
            from game_authored_object_attack import AuthoredObjectUnit
            if type(unit) is AuthoredObjectUnit:
                continue
            raise ValueError('measured_object_unknown_scenery')
        if unit.position.z != 0:
            raise ValueError('measured_object_ground_position_sentinel_required')
        if unit.controller == 'player':
            if unit.id not in owner.state.party.units:
                from game_district_summons import is_arena_summon, validate_arena_summon
                if is_arena_summon(unit):
                    validate_arena_summon(unit, owner.state.party.units)
                else:
                    raise ValueError('measured_object_actual_party_required')
        else:
            declared, block = declarations.get(unit.id), block_for(unit)
            if (declared is None or block is None
                    or getattr(declared.creature, 'srd_ref', None) != block.srd_ref
                    or owner.program.owner.get(unit.id) != owner.program.owner.get(encounter.id)):
                raise ValueError('measured_object_actual_creature_owner_required')
        _body(game, context, unit)
    rows = {row.id: row for row in owner.program.authored_objects if row.location == context.location}
    if type(owner.placements) is not dict or set(owner.placements) != set(rows):
        raise ValueError('measured_object_complete_explicit_placements_required')
    for key, placement in owner.placements.items():
        if type(placement) is not MeasuredObjectPlacement:
            raise ValueError('measured_object_explicit_typed_placement_required')
        MeasuredObjectPlacement.model_validate(placement.model_dump())
        row = rows[key]
        container = next((r for r in owner.program.containers if r.id == row.container), None)
        own = owner.program.owner.get(key)
        if (placement.object_id != key or placement.location_id != context.location
                or placement.encounter_id != encounter.id or row.noise_encounter != encounter.id
                or container is None or container.location != context.location or own is None
                or any(owner.program.owner.get(k) != own for k in
                       (row.container, row.noise_encounter, row.location))
                or row.container not in owner.state.containers
                or row.noise_encounter not in owner.state.encounters):
            raise ValueError('measured_object_actual_local_source_required')
        retained = owner.state.authored_objects.get(key)
        if type(retained) is not AuthoredObjectState:
            raise ValueError('measured_object_actual_hp_required')
        AuthoredObjectState.model_validate(retained.model_dump())
        if retained.hp > row.hp_max:
            raise ValueError('measured_object_hp_exceeds_source')
        status = owner.state.containers[row.container]
        if not retained.hp and (status.status != 'open' or status.opened_by != 'damage'):
            raise ValueError('measured_object_destroyed_container_required')
        body = _declared_body(key, placement)
        if _support(context, body, body.x, body.y) != placement.support_feet:
            raise ValueError('measured_object_actual_support_required')
        if context.ceiling_feet is not None and body.foot_feet + body.body_feet > context.ceiling_feet:
            raise ValueError('measured_object_actual_ceiling_required')
    return context, rows


def _declared_body(key, placement):
    return FlightBody(key, *placement.position, placement.footprint_w,
        placement.footprint_h, placement.foot_feet, placement.body_feet,
        'scenery', 'medium', False)


def _projection(game, owner, key, rows):
    definition, placement = rows[key], owner.placements[key]
    container = next(row for row in owner.program.containers if row.id == definition.container)
    package = next(row for row in owner.program.packages if row.id == owner.program.owner[container.id])
    name = next(asset.text for asset in package.catalog.assets if asset.id == container.name.text_id)
    return _projection_type()(id=key, name=name,
        position=Vec3(x=placement.position[0], y=placement.position[1], z=0),
        footprint_w=placement.footprint_w, footprint_h=placement.footprint_h,
        measured_placement=placement, hp=owner.state.authored_objects[key].hp,
        object_burning=owner.state.authored_objects[key].burning is not None,
        hp_max=definition.hp_max, armor_class=definition.armor_class,
        damage_immunities=list(definition.immunities), damage_vulnerabilities=[],
        object_damageable=True, cover_degree=placement.cover_degree, speed_feet=0,
        movement_max=0, movement_remaining=0, action_available=False,
        bonus_available=False, reaction_available=False, damage_dice=0,
        damage_modifier=0, recoverable_gear=[])


def bind_measured_authored_objects(game, program, state, placements):
    """Preflight complete binding, then install projections without spending."""
    from game import GameSession
    if not isinstance(game, GameSession):
        raise ValueError('measured_object_actual_game_required')
    try:
        from game_authored_object_attack import AuthoredObjectUnit, _ObjectOwner
    except ImportError as error:
        raise ValueError('measured_object_owner_consumer_not_installed') from error
    if type(placements) is not dict:
        raise ValueError('measured_object_complete_explicit_placements_required')
    owner = _ObjectOwner(program, state, dict(placements))
    context, rows = _facts(game, owner, allow_completed_projection=False)
    projected = {key: _projection(game, owner, key, rows) for key in rows}
    for key, unit in projected.items():
        current = game.units.get(key)
        if current is not None:
            if type(current) not in (AuthoredObjectUnit, _projection_type()):
                raise ValueError('measured_object_identity_collision')
            game._check_object_projection(current)
            if (current.position != unit.position or current.occupied_cells() != unit.occupied_cells()):
                raise ValueError('measured_object_rebinding_cannot_relocate')
        if unit.hp and placements[key].solid:
            body = _declared_body(key, placements[key])
            cells = set(unit.occupied_cells())
            for other in game.units.values():
                if other.id == key or other.controller == 'scenery':
                    continue
                physical = _body(game, context, other)
                if (cells.intersection(other.occupied_cells())
                        and max(body.foot_feet, physical.foot_feet) <
                            min(body.foot_feet+body.body_feet, physical.foot_feet+physical.body_feet)):
                    raise ValueError('measured_object_source_placement_overlaps_creature')
    game._authored_object_owner = owner
    if not hasattr(game, '_object_noise'):
        game._object_noise = set()
    for key, unit in projected.items():
        if unit.hp or key in game.units:
            game.units[key] = unit


def measured_object_projection(game, key, *, allow_completed_projection=True):
    owner = _owner(game)
    _, rows = _facts(game, owner, allow_completed_projection=allow_completed_projection)
    if key not in rows:
        raise ValueError('measured_object_actual_local_source_required')
    projected = _projection(game, owner, key, rows)
    projected.object_burning = owner.state.authored_objects[key].burning is not None
    return projected


_PROJECTION_CHECK_FIELDS = (
    'kind', 'controller', 'creature_type', 'position', 'footprint_w', 'footprint_h',
    'hp', 'hp_max', 'armor_class', 'damage_immunities', 'damage_resistances',
    'damage_vulnerabilities', 'cover_degree', 'object_damageable', 'object_magical',
    'object_unsecured', 'object_flammable', 'object_burning', 'movement_mode',
    'flight_altitude_feet', 'dead', 'speed_feet', 'movement_max', 'movement_remaining',
    'action_available', 'bonus_available', 'reaction_available', 'recoverable_gear',
    'granted_abilities', 'feature_uses', 'spell_selection', 'spell_slots_1',
    'spell_slots_1_max', 'spell_slots_2', 'spell_slots_2_max', 'spell_slots_3',
    'spell_slots_3_max', 'conditions', 'status_sources', 'wild_shape_backup',
)


def _validate_measured_object_projection_with_facts(game, owner, rows, unit):
    if type(unit) is not _projection_type() or game.units.get(unit.id) is not unit:
        raise ValueError('measured_object_actual_projection_required')
    if unit.id not in rows:
        raise ValueError('measured_object_actual_local_source_required')
    expected = _projection(game, owner, unit.id, rows)
    expected.object_burning = owner.state.authored_objects[unit.id].burning is not None
    if (unit.measured_placement is not expected.measured_placement
            or any(getattr(unit, name) != getattr(expected, name) for name in _PROJECTION_CHECK_FIELDS)):
        raise ValueError('measured_object_stale_projection')


def validate_measured_object_projection(game, unit, *, allow_completed_projection=True):
    if type(unit) is not _projection_type() or game.units.get(unit.id) is not unit:
        raise ValueError('measured_object_actual_projection_required')
    expected = measured_object_projection(game, unit.id,
        allow_completed_projection=allow_completed_projection)
    if (unit.measured_placement is not expected.measured_placement
            or any(getattr(unit, name) != getattr(expected, name) for name in _PROJECTION_CHECK_FIELDS)):
        raise ValueError('measured_object_stale_projection')


def validate_measured_object_records(game, *, allow_completed_projection=True):
    owner = _owner(game)
    _, rows = _facts(game, owner, allow_completed_projection=allow_completed_projection)
    for key in rows:
        unit = game.units.get(key)
        if owner.state.authored_objects[key].hp and unit is None:
            raise ValueError('measured_object_live_projection_required')
        if unit is not None:
            _validate_measured_object_projection_with_facts(game, owner, rows, unit)
    for unit in game.units.values():
        if type(unit) is _projection_type() and unit.id not in rows:
            raise ValueError('measured_object_dangling_projection')
    return rows


def measured_object_body(game, unit):
    """Actual current source-owned body; HP0 never becomes an obstacle."""
    validate_measured_object_projection(game, unit)
    return _declared_body(unit.id, unit.measured_placement) if unit.hp and unit.measured_placement.solid else None


def uses_measured_objects(game):
    """Derive dispatch from actual typed declarations/projections, never flags."""
    owner = getattr(game, '_authored_object_owner', None)
    return (owner is not None and any(type(value) is MeasuredObjectPlacement
            for value in owner.placements.values())
        or any(type(unit) is _projection_type() for unit in game.units.values()))


def measured_object_attack_geometry(game, actor, target, profile):
    """Actual XYZ/solid admission; common action/profile resolver stays owner."""
    from adventure.botanical_flight_reach import footprint_distance_feet
    from adventure.botanical_sight import clear_path, measured_cover
    from game_monster_web import MonsterWebObject
    from game_monster_web_measured import validate_measured_native_records

    if game.units.get(actor.id) is not actor or game.units.get(target.id) is not target:
        raise ValueError('measured_object_actual_strike_identity_required')
    if uses_measured_objects(game):
        validate_measured_object_records(game, allow_completed_projection=False)
    if getattr(game, '_monster_web_context', None) is not None:
        validate_measured_native_records(game)
    if type(target) is _projection_type():
        validate_measured_object_projection(game, target, allow_completed_projection=False)
    elif type(target) is not MonsterWebObject:
        raise ValueError('measured_object_actual_strike_target_required')
    _context(game)
    if (footprint_distance_feet(game.botanical_context.geometry, actor, target) > profile.range_feet
            or measured_cover(game.botanical_context, actor, target, game.units.values()) == 'total'
            or not clear_path(game.botanical_context, actor, target, game.units.values())):
        raise ValueError('object_attack_range_or_clear_path')
    return profile


def checked_projection_body(context, unit):
    """Pure callers read checked physical metadata after Game-aware admission.

    This is no admission substitute: the actual owner/roster/HP guard must run
    before action or frame construction. Unknown scenery remains rejected.
    """
    if type(unit) is not _projection_type():
        raise ValueError('measured_object_actual_projection_type_required')
    placement = unit.measured_placement
    MeasuredObjectPlacement.model_validate(placement.model_dump())
    if (unit.id != placement.object_id or context.encounter_id != placement.encounter_id
            or context.location != placement.location_id):
        raise ValueError('measured_object_actual_projection_geometry_required')
    return _declared_body(unit.id, placement)
