"""Strict per-location spatial receipts; resources remain actual Unit-owned.

Successor to a57467fa's version-one preparation, which remains immutable.
Moving around Other Creatures pp14-16, Fly133, Flying/Falling182, Hover183,
rules/SRD_CC_v5.2.pdf; NOTICE. Five-foot hero bodies and supports are authored.
"""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import json
import math
import random
from typing import TYPE_CHECKING, Literal

from pydantic import (BaseModel, ConfigDict, Field, ValidationInfo, field_serializer,
                      field_validator, model_validator)

from adventure import candidate_v6 as c
from adventure.botanical_geometry import BotanicalArenaContext, footprint_cells
from adventure.botanical_scene_declarations import _extra_model_storage, scene_declaration_issues
from consumables import ConsumableStock
from deployment import party_spawn_slots, deployment_tiles
from game_botanical_object_support import ObjectSupportRef
from models import CharacterRecord, Facing, Unit, Vec3

if TYPE_CHECKING:
    from adventure.composition_current import Program
    from adventure.district import Work
    from adventure.district_state import State
    from game import GameSession


class PositionModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True,
                              revalidate_instances='always', allow_inf_nan=False)


class HeroScenePosition(PositionModel):
    hero_id: str = Field(min_length=1)
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    z: Literal[0]
    facing: Facing
    mode: Literal['ground', 'flight']
    support_feet: int = Field(ge=0)
    absolute_feet: int = Field(ge=0)
    object_support: ObjectSupportRef | None

    @field_validator('z', mode='before')
    @classmethod
    def actual_zero(cls, value):
        if type(value) is not int:
            raise ValueError('scene_position_z_requires_integer')
        return value

    @model_validator(mode='after')
    def measured_height(self):
        if self.mode == 'ground' and self.absolute_feet != self.support_feet:
            raise ValueError('scene_position_ground_support_mismatch')
        if self.mode == 'flight' and (self.absolute_feet <= self.support_feet
                                      or self.absolute_feet % 5 or self.object_support is not None):
            raise ValueError('scene_position_invalid_airborne_height')
        if self.object_support is not None and self.object_support.top_feet != self.support_feet:
            raise ValueError('scene_position_object_support_height_mismatch')
        return self


class SceneBody(PositionModel):
    id: str = Field(min_length=1)
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(ge=1, le=8)
    height: int = Field(ge=1, le=8)
    foot_feet: int = Field(ge=0)
    body_feet: int = Field(ge=1)
    side: str = Field(min_length=1)
    size: Literal['tiny', 'small', 'medium', 'large', 'huge', 'gargantuan']
    incapacitated: bool


class ForcedFallEvent(PositionModel):
    """Durable facts captured only by a real settled callback, never permission."""
    location: c.v1.Id
    encounter_id: c.v1.Id
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    before_frame_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    after_frame_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    elapsed_rounds: int = Field(ge=0)
    actor_before: SceneBody
    actor_after: SceneBody
    before_bodies: tuple[SceneBody, ...]
    after_bodies: tuple[SceneBody, ...]
    intersecting_after: tuple[SceneBody, ...]
    drop_feet: int = Field(ge=0)
    rolled_damage: int = Field(ge=0)
    taken_damage: int = Field(ge=0)

    @field_validator('before_bodies', 'after_bodies', 'intersecting_after', mode='before')
    @classmethod
    def json_tuple(cls, value, info: ValidationInfo):
        return tuple(value) if info.mode == 'json' and isinstance(value, list) else value

    @model_validator(mode='after')
    def genuine_shape(self):
        before, after = self.actor_before, self.actor_after
        for rows,digest,actor in ((self.before_bodies,self.before_frame_sha256,before),
                                  (self.after_bodies,self.after_frame_sha256,after)):
            identities=[row.id for row in rows]
            if (identities!=sorted(set(identities)) or actor not in rows
                    or _hash([row.model_dump(mode='json') for row in rows])!=digest):
                raise ValueError('scene_position_corrupt_fall_frame')
        if (before.id != after.id or before.x != after.x or before.y != after.y
                or before.width != after.width or before.height != after.height
                or before.body_feet != after.body_feet
                or before.foot_feet - after.foot_feet != self.drop_feet):
            raise ValueError('scene_position_corrupt_fall_transition')
        ids = [row.id for row in self.intersecting_after]
        if len(set(ids)) != len(ids) or after.id in ids or ids != sorted(ids):
            raise ValueError('scene_position_corrupt_fall_pairs')
        if any(row.side == 'scenery' or not bodies_intersect(after, row)
               for row in self.intersecting_after):
            raise ValueError('scene_position_no_solid_overlap_exception')
        if self.intersecting_after!=tuple(row for row in self.after_bodies
                if row.id!=after.id and bodies_intersect(after,row)):
            raise ValueError('scene_position_corrupt_fall_intersections')
        if self.drop_feet < 10 and (self.rolled_damage or self.taken_damage):
            raise ValueError('scene_position_short_fall_cannot_roll_damage')
        if (self.rolled_damage>6*min(20,self.drop_feet//10)
                or not self.rolled_damage and self.taken_damage):
            raise ValueError('scene_position_corrupt_fall_damage')
        return self


class ScenePositionReceipt(PositionModel):
    version: Literal[2]
    location: c.v1.Id
    encounter_id: c.v1.Id
    geometry_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    heroes: tuple[HeroScenePosition, ...] = Field(min_length=1, max_length=4)
    forced_falls: tuple[ForcedFallEvent, ...]

    @field_validator('version', mode='before')
    @classmethod
    def actual_version(cls, value):
        if type(value) is not int:
            raise ValueError('scene_position_version_requires_integer')
        return value

    @field_validator('heroes', 'forced_falls', mode='before')
    @classmethod
    def json_tuples(cls, value, info: ValidationInfo):
        return tuple(value) if info.mode == 'json' and isinstance(value, list) else value

    @model_validator(mode='after')
    def unique_heroes(self):
        ids = [row.hero_id for row in self.heroes]
        if len(set(ids)) != len(ids):
            raise ValueError('scene_position_duplicate_hero')
        if any(event.location != self.location or event.encounter_id != self.encounter_id
               or event.source_sha256 != self.source_sha256 for event in self.forced_falls):
            raise ValueError('scene_position_fall_source_mismatch')
        return self


_NATIVE_UNIT_EXCLUDED_FIELDS=frozenset({'unlit_cells','obscured_cells','lightly_obscured_cells',
                                      'terrain_cover','stat_block','species_id'})
_NATIVE_UNIT_CONDITIONAL_FIELDS=frozenset({'wild_shape_forms','portrait'})


def _complete_native_unit(unit,*,mode):
    """Explicit actual Unit snapshot, including its arena identity/cache and conditional fields.

    Ordinary durable hero Unit serialization intentionally excludes these fields.
    Native resource/body snapshots need exact Source stat_block identity and real
    geometry caches; current consumers must still reproject visibility from the
    actual frame. A future excluded or conditionally excluded field cannot
    silently acquire a default.
    """
    if (type(unit) is not Unit or _extra_model_storage(unit)
            or {key for key,field in Unit.model_fields.items() if field.exclude}
               !=_NATIVE_UNIT_EXCLUDED_FIELDS
            or {key for key,field in Unit.model_fields.items() if field.exclude_if is not None}
               !=_NATIVE_UNIT_CONDITIONAL_FIELDS):
        raise ValueError('native_scene_actual_complete_unit_required')
    raw=unit.model_dump(mode=mode)
    for key in _NATIVE_UNIT_EXCLUDED_FIELDS:
        value=getattr(unit,key)
        if mode=='json' and key.endswith('_cells'):
            value=[list(cell) for cell in sorted(value)]
        raw[key]=value
    for key in _NATIVE_UNIT_CONDITIONAL_FIELDS:
        if key not in raw:
            raw[key]=getattr(unit,key)
    return raw


class NativeSceneReceipt(PositionModel):
    """One retained native resource authority, separate from party coordinates.

    Complete actual Unit snapshots preserve resources. Their mutable Units are
    deliberate resource owners; the frozen container grants no turn rights.
    """
    version: Literal[1]
    location: c.v1.Id
    encounter_id: c.v1.Id
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    elapsed_rounds: int = Field(ge=0)
    origin: Literal['source_first_entry', 'settled_arena']
    units: tuple[Unit, ...]
    dead_bodies: tuple[Unit, ...]

    @field_validator('version',mode='before')
    @classmethod
    def actual_version(cls,value):
        if type(value) is not int:
            raise ValueError('native_scene_version_requires_integer')
        return value

    @field_validator('units','dead_bodies',mode='before')
    @classmethod
    def complete_units(cls,value,info: ValidationInfo):
        if info.mode=='json' and isinstance(value,list):
            value=tuple(value)
        if type(value) is not tuple:
            return value  # Strict tuple validation rejects arbitrary Python lists.
        def finite(item):
            if isinstance(item,float) and not math.isfinite(item):
                raise ValueError('native_scene_nonfinite_unit_field')
            if isinstance(item,Mapping):
                for nested in item.values():
                    finite(nested)
            elif isinstance(item,(list,tuple,set)):
                for nested in item:
                    finite(nested)
        checked=[]
        for unit in value:
            if type(unit) is Unit and not _extra_model_storage(unit):
                raw=_complete_native_unit(unit,mode='python')
            elif type(unit) is dict:
                # Historical/migrated v11-v13 AI receipts predate optional player
                # portrait metadata on Unit; fill only portrait=None while keeping
                # strict completeness checks on every other field.
                raw=unit if 'portrait' in unit else {**unit, 'portrait': None}
            else:
                raise ValueError('native_scene_actual_complete_unit_required')
            if set(raw)!=set(Unit.model_fields):
                raise ValueError('native_scene_incomplete_unit_snapshot')
            finite(raw)
            parsed=(Unit.model_validate_json(json.dumps(raw,allow_nan=False),strict=True)
                    if info.mode=='json' else Unit.model_validate(raw,strict=True))
            def complete(original,normalized):
                if type(normalized) is dict:
                    if type(original) is not dict or original.keys()!=normalized.keys():
                        raise ValueError('native_scene_incomplete_nested_unit_snapshot')
                    for key in normalized:
                        complete(original[key],normalized[key])
                elif type(normalized) in (list,tuple):
                    if type(original) is not type(normalized) or len(original)!=len(normalized):
                        raise ValueError('native_scene_incomplete_nested_unit_snapshot')
                    for a,b in zip(original,normalized,strict=True):
                        complete(a,b)
                elif type(normalized) is set:
                    if type(original) is not set or len(original)!=len(normalized):
                        raise ValueError('native_scene_incomplete_nested_unit_snapshot')
            # Unit's existing defaults must not fill a missing nested position,
            # effect/resource model field. Preserve canonical mode; JSON sets
            # serialize as arrays while genuine Python owners use real sets.
            complete(raw,_complete_native_unit(parsed,mode=info.mode))
            checked.append(parsed)
        return tuple(checked)

    @field_serializer('units','dead_bodies')
    def full_unit_rows(self,value,info):
        return tuple(_complete_native_unit(unit,mode=info.mode) for unit in value)

    @model_validator(mode='after')
    def unique_native_resources(self):
        identities=[unit.id for unit in self.units]
        if identities!=sorted(set(identities)):
            raise ValueError('native_scene_duplicate_or_unordered_actor')
        if any(type(unit) is not Unit or unit.controller!='ai' or unit.dead for unit in self.units):
            raise ValueError('native_scene_surviving_native_only')
        corpses=[unit.id for unit in self.dead_bodies]
        if (corpses!=sorted(set(corpses)) or set(corpses)&set(identities)
                or any(type(unit) is not Unit or unit.controller!='ai'
                       or not unit.dead or unit.hp!=0 for unit in self.dead_bodies)):
            raise ValueError('native_scene_actual_disjoint_dead_body_required')
        return self


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False).encode('utf-8')).hexdigest()


from collections import OrderedDict as _OrderedDict
from dataclasses import dataclass as _dataclass
from operator import is_ as _is_identical
from threading import RLock as _RLock

_SOURCE_CACHE_LOCK = _RLock()
_SOURCE_CACHE: _OrderedDict[tuple[int, str, str], '_CachedSourceEntry'] = _OrderedDict()
_SOURCE_CACHE_MAX = 64


@_dataclass(frozen=True, slots=True)
class _ShallowModelRowGuard:
    obj: object
    obj_type: type
    raw_dict: dict
    attr_name: str
    attr_val: object


@_dataclass(frozen=True, slots=True)
class _SourceScopeGuard:
    """Fail-closed storage verifier for the exact Program subset read by ``_source``."""
    program: object
    program_type: type
    program_dict: dict
    program_dict_len: int
    program_dict_keys: tuple
    program_dict_vals: tuple
    owner_dict: dict
    owner_dict_len: int
    owner_dict_keys: tuple
    owner_dict_vals: tuple
    packages_seq: object
    packages_type: type
    packages_items: tuple
    non_owner_packages: tuple  # (pkg, pkg_type, pkg_dict, pkg_dict_keys, pkg_dict_vals, ir, ir_type, ir_dict, ir_keys, mf, mf_keys)
    program_lists: tuple  # (seq, seq_type, seq_items)
    shallow_rows: tuple[_ShallowModelRowGuard, ...]
    ir_guard: object

    def unchanged(self) -> bool:
        _type = type
        _len = len
        _all = all
        _map = map
        _is = _is_identical
        _get = object.__getattribute__
        if _type(self.program) is not self.program_type:
            return False
        if self.program_type.__getattribute__ is not object.__getattribute__:
            return False
        pdict = _get(self.program, '__dict__')
        if (pdict is not self.program_dict or _type(pdict) is not dict
                or _len(pdict) != self.program_dict_len
                or not (_all(_map(_is, pdict, self.program_dict_keys))
                        and _all(_map(_is, pdict.values(), self.program_dict_vals)))):
            return False
        odict = self.owner_dict
        if (_type(odict) is not dict or _len(odict) != self.owner_dict_len
                or not (_all(_map(_is, odict, self.owner_dict_keys))
                        and _all(_map(_is, odict.values(), self.owner_dict_vals)))):
            return False
        if _type(self.packages_seq) is not self.packages_type:
            return False
        if self.packages_type is list and (
                _len(self.packages_seq) != _len(self.packages_items)
                or not _all(_map(_is, self.packages_seq, self.packages_items))):
            return False
        for (pkg, pkg_type, pkg_dict, pk_keys, pk_vals,
             ir, ir_type, ir_dict, ir_keys, mf, mf_keys) in self.non_owner_packages:
            if (_type(pkg) is not pkg_type
                    or pkg_type.__getattribute__ is not object.__getattribute__
                    or _get(pkg, '__dict__') is not pkg_dict
                    or _type(pkg_dict) is not dict
                    or _len(pkg_dict) != _len(pk_keys)
                    or not (_all(_map(_is, pkg_dict, pk_keys))
                            and _all(_map(_is, pkg_dict.values(), pk_vals)))):
                return False
            if (_type(ir) is not ir_type
                    or ir_type.__getattribute__ is not object.__getattribute__
                    or _get(ir, '__dict__') is not ir_dict
                    or _type(ir_dict) is not dict
                    or _len(ir_dict) != _len(ir_keys)
                    or not _all(_map(_is, ir_dict, ir_keys))):
                return False
            if 'model_fields' not in ir_type.__dict__ and hasattr(ir_type, '__pydantic_fields__'):
                cur_mf = ir_type.__pydantic_fields__
            else:
                cur_mf = ir_type.model_fields
            if (cur_mf is not mf or _type(cur_mf) is not dict
                    or _len(cur_mf) != _len(mf_keys)
                    or not _all(_map(_is, cur_mf, mf_keys))):
                return False
        for seq, seq_type, seq_items in self.program_lists:
            if _type(seq) is not seq_type:
                return False
            if seq_type is list and (
                    _len(seq) != _len(seq_items)
                    or not _all(_map(_is, seq, seq_items))):
                return False
        for row in self.shallow_rows:
            if (_type(row.obj) is not row.obj_type
                    or row.obj_type.__getattribute__ is not object.__getattribute__):
                return False
            rdict = _get(row.obj, '__dict__')
            if rdict is not row.raw_dict or _type(rdict) is not dict:
                return False
            if rdict.get(row.attr_name) is not row.attr_val:
                return False
        return self.ir_guard.unchanged()


@_dataclass(frozen=True, slots=True)
class _CachedSourceEntry:
    program: object
    guard: _SourceScopeGuard
    encounter: object
    scene: object
    objects: tuple
    geometry_digest: str
    source_digest: str


def _compile_source_scope_guard(program, owner_id, owner_pkg, ir, location, encounter_id):
    from adventure.program_identity import compile_graph_storage_guard
    _get = object.__getattribute__
    p_type = type(program)
    if p_type.__getattribute__ is not object.__getattribute__ or not hasattr(program, '__dict__'):
        return None
    pdict = _get(program, '__dict__')
    if type(pdict) is not dict or type(program.owner) is not dict:
        return None
    if type(program.packages) not in (list, tuple):
        return None
    non_owner = []
    for pkg in program.packages:
        if pkg is owner_pkg:
            continue
        pt = type(pkg)
        if pt.__getattribute__ is not object.__getattribute__ or not hasattr(pkg, '__dict__'):
            return None
        pd = _get(pkg, '__dict__')
        if type(pd) is not dict:
            return None
        pir = pkg.ir
        it = type(pir)
        if it.__getattribute__ is not object.__getattribute__ or not hasattr(pir, '__dict__'):
            return None
        ird = _get(pir, '__dict__')
        mf = getattr(it, 'model_fields', None)
        if type(ird) is not dict or type(mf) is not dict:
            return None
        non_owner.append((
            pkg, pt, pd, tuple(pd.keys()), tuple(pd.values()),
            pir, it, ird, tuple(ird.keys()), mf, tuple(mf.keys()),
        ))
    program_lists = []
    shallow_rows = []
    matching_extra = []
    for seq, attr, target in (
        (program.encounters, 'id', encounter_id),
        (program.locations, 'id', location),
        (program.measured_scenes, 'location', location),
        (program.object_placements, 'location', location),
    ):
        st = type(seq)
        if st not in (list, tuple):
            return None
        program_lists.append((seq, st, tuple(seq)))
        for item in seq:
            it = type(item)
            if it.__getattribute__ is not object.__getattribute__ or not hasattr(item, '__dict__'):
                return None
            rdict = _get(item, '__dict__')
            if type(rdict) is not dict or attr not in rdict:
                return None
            val = rdict[attr]
            if val == target:
                matching_extra.append(item)
            else:
                shallow_rows.append(_ShallowModelRowGuard(item, it, rdict, attr, val))
    ir_guard = compile_graph_storage_guard(
        (owner_pkg, ir, *matching_extra),
        node_limit=100_000,
        max_node_limit=100_000,
        reuse_program_guard=False,
        strict_models=True,
        allow_enums_and_paths=True,
    )
    if ir_guard is None:
        return None
    odict = program.owner
    return _SourceScopeGuard(
        program=program,
        program_type=p_type,
        program_dict=pdict,
        program_dict_len=len(pdict),
        program_dict_keys=tuple(pdict.keys()),
        program_dict_vals=tuple(pdict.values()),
        owner_dict=odict,
        owner_dict_len=len(odict),
        owner_dict_keys=tuple(odict.keys()),
        owner_dict_vals=tuple(odict.values()),
        packages_seq=program.packages,
        packages_type=type(program.packages),
        packages_items=tuple(program.packages),
        non_owner_packages=tuple(non_owner),
        program_lists=tuple(program_lists),
        shallow_rows=tuple(shallow_rows),
        ir_guard=ir_guard,
    )


def _source_uncached(program, state, location, encounter_id, geometry, *, current=True):
    from adventure.candidate_v8 import Candidate
    from adventure.composition_current import Program
    from adventure.district_state import State
    if not isinstance(program, Program) or not isinstance(state, State):
        raise ValueError('scene_position_actual_program_state_required')
    if state.package_id != program.id or current and state.location != location:
        raise ValueError('scene_position_current_location_mismatch')
    # The corrected composition predecessor owns this refusal too. Retain the
    # runtime boundary while original frozen95 is preserved as historical input.
    for package in program.packages:
        if not isinstance(package.ir, Candidate) and any(
                key in package.ir.__dict__ or key in type(package.ir).model_fields
                for key in ('measured_scenes', 'object_placements')):
            raise ValueError('scene_position_legacy_metadata_injection')
    owner = program.owner.get(location)
    packages = [p for p in program.packages if p.id == owner]
    encounters = [e for e in program.encounters if e.id == encounter_id]
    if (len(packages) != 1 or type(packages[0].ir) is not Candidate
            or len(encounters) != 1 or program.owner.get(encounter_id) != owner):
        raise ValueError('scene_position_own_candidate8_metadata_required')
    ir, encounter = packages[0].ir, encounters[0]
    if _extra_model_storage(ir):
        raise ValueError('scene_position_mutated_source_storage')
    scenes = [r for r in ir.measured_scenes if r.location == location]
    if (len(scenes) != 1 or scenes[0].encounter != encounter_id
            or location not in {encounter.location, *encounter.noise_locations}
            or [e for e in ir.encounters if e.id == encounter_id] != [encounter]
            or [l for l in program.locations if l.id == location] != [l for l in ir.locations if l.id == location]
            or [r for r in program.measured_scenes if r.location == location] != scenes
            or [r for r in program.object_placements if r.location == location]
               != [r for r in ir.object_placements if r.location == location]):
        raise ValueError('scene_position_source_ownership_mismatch')
    issues = scene_declaration_issues(scenes=ir.measured_scenes, placements=ir.object_placements,
        locations=ir.locations, encounters=ir.encounters, authored_objects=ir.authored_objects)
    if (issues or type(geometry) is not c.ArenaGeometry or geometry != encounter.geometry
            or type(geometry.ceiling_feet) not in (int, type(None))):
        raise ValueError('scene_position_invalid_source_geometry')
    return encounter, scenes[0], tuple(r for r in ir.object_placements if r.location == location), owner, packages[0], ir


def _source_checked(program, state, location, encounter_id, geometry, *, current=True):
    from adventure.composition_current import Program
    from adventure.district_state import State
    if not isinstance(program, Program) or not isinstance(state, State):
        raise ValueError('scene_position_actual_program_state_required')
    if state.package_id != program.id or current and state.location != location:
        raise ValueError('scene_position_current_location_mismatch')
    key = (id(program), location, encounter_id)
    with _SOURCE_CACHE_LOCK:
        entry = _SOURCE_CACHE.get(key)
        if entry is not None and entry.program is program:
            try:
                ok = entry.guard.unchanged()
            except (AttributeError, RuntimeError, TypeError):
                ok = False
            if ok:
                _SOURCE_CACHE.move_to_end(key)
                if geometry is entry.encounter.geometry:
                    return entry.encounter, entry.scene, entry.objects, entry.geometry_digest, entry.source_digest
                from adventure.botanical_navigation import _arena_geometry_equal
                if (type(geometry) is c.ArenaGeometry
                        and type(geometry.ceiling_feet) in (int, type(None))
                        and _arena_geometry_equal(geometry, entry.encounter.geometry, _b_verified=True)):
                    return entry.encounter, entry.scene, entry.objects, entry.geometry_digest, entry.source_digest
                raise ValueError('scene_position_invalid_source_geometry')
            _SOURCE_CACHE.pop(key, None)
    encounter, scene, objects, owner_id, owner_pkg, ir = _source_uncached(
        program, state, location, encounter_id, geometry, current=current
    )
    geometry_digest = _hash(dict(location=location, encounter_id=encounter_id,
        width=encounter.width, height=encounter.height, geometry=encounter.geometry.model_dump(mode='json')))
    source_digest = _hash(dict(owner=owner_id, geometry_sha256=geometry_digest,
        scene=scene.model_dump(mode='json'), objects=[r.model_dump(mode='json') for r in objects]))
    guard = _compile_source_scope_guard(program, owner_id, owner_pkg, ir, location, encounter_id)
    if guard is not None:
        try:
            clean = guard.unchanged()
        except (AttributeError, RuntimeError, TypeError):
            clean = False
        if clean:
            entry = _CachedSourceEntry(
                program=program,
                guard=guard,
                encounter=encounter,
                scene=scene,
                objects=objects,
                geometry_digest=geometry_digest,
                source_digest=source_digest,
            )
            with _SOURCE_CACHE_LOCK:
                _SOURCE_CACHE[key] = entry
                _SOURCE_CACHE.move_to_end(key)
                while len(_SOURCE_CACHE) > _SOURCE_CACHE_MAX:
                    _SOURCE_CACHE.popitem(last=False)
    return encounter, scene, objects, geometry_digest, source_digest


def _source(program, state, location, encounter_id, geometry, *, current=True):
    encounter, scene, objects, _, _ = _source_checked(
        program, state, location, encounter_id, geometry, current=current
    )
    return encounter, scene, objects


def source_fingerprints(program, state, *, location, encounter_id, geometry, current=True):
    _, _, _, geometry_digest, source_digest = _source_checked(
        program, state, location, encounter_id, geometry, current=current
    )
    return geometry_digest, source_digest


def geometry_fingerprint(program, state, **kwargs):
    return source_fingerprints(program, state, **kwargs)[0]


def native_source_fingerprint(program,state,*,location,encounter_id,geometry,current=True):
    encounter,_,_=_source(program,state,location,encounter_id,geometry,current=current)
    _,spatial=source_fingerprints(program,state,location=location,
        encounter_id=encounter_id,geometry=geometry,current=current)
    actors={row.id:row for row in program.actors}
    owner=program.owner[encounter_id]
    package=next(row for row in program.packages if row.id==owner)
    return _hash(dict(spatial_source=spatial,package_version=package.ir.package_version,
        encounter=encounter.model_dump(mode='json'),
        actors=[actors[spec.actor].model_dump(mode='json') for spec in encounter.combatants]))


def _native_timed(unit):
    """Existing real elapsed-effect fields; snapshots do not pause these."""
    return bool(unit.concentrating_ability or unit.timed_conditions or unit.status_sources
                or {'rage','reckless_attack'}.intersection(unit.conditions)
                or unit.hp<=0 and not unit.dead)


def _native_keys(encounter,program,state,location,origin):
    specs={row.actor:row for row in encounter.combatants}
    table=getattr(state,'native_scene_receipts',None)
    if (type(table) is not dict or any(type(row) is not NativeSceneReceipt
                                     or _extra_model_storage(row) for row in table.values())):
        raise ValueError('native_scene_state8_table_required')
    retained_elsewhere={unit.id for key,row in table.items() if key!=location
                       for unit in (*row.units,*row.dead_bodies)}
    if origin=='settled_arena':
        # The trusted lifecycle must transfer an existing authority before an
        # arena captures it here. A different room's row is never a second HP
        # owner or permission to refill the same Source actor.
        return {key for key in specs if state.actor_outcomes[key] in {'alive','unconscious'}
                and key not in retained_elsewhere}
    actors={row.id:row for row in program.actors}
    initial={key for key in specs if actors[key].location==location and key not in retained_elsewhere}
    return {key for key in initial if state.actor_outcomes[key] in {'alive','unconscious'}}


def _check_native_unit(unit,spec,program,state,location,geometry,*,first=False,dead_body=False):
    from srd.monsters_v6 import V6_KINDS,block_for,resolve
    if type(unit) is not Unit or _extra_model_storage(unit):
        raise ValueError('native_scene_actual_source_unit_required')
    Unit.model_validate(_complete_native_unit(unit,mode='python'),strict=True)
    block=resolve(spec.creature.srd_ref)
    if (unit.id!=spec.actor or unit.controller!='ai' or unit.dead!=dead_body
            or dead_body and unit.hp!=0
            or unit.kind!=V6_KINDS[block.srd_ref] or block_for(unit) is not block
            or unit.size!=block.size or unit.footprint_w!=block.footprint_squares
            or unit.footprint_h!=block.footprint_squares or unit.wild_shape_backup
            or program.owner.get(unit.id)!=program.owner[location]
            or unit.movement_mode!='ground' or unit.flight_altitude_feet
            or type(unit.position.z) is not int or unit.position.z!=0):
        raise ValueError('native_scene_closed_source_identity_required')
    if any(type(value) is not int or value<0 for value in (unit.position.x,unit.position.y)):
        raise ValueError('native_scene_strict_position_required')
    outcome=('dead' if dead_body else 'unconscious'
             if unit.hp<=0 or 'unconscious' in unit.conditions else 'alive')
    if outcome!=state.actor_outcomes[unit.id]:
        raise ValueError('native_scene_actual_outcome_mismatch')
    support=_terrain_support(geometry,unit,unit.position)
    body={'Giant Spider':10,'Awakened Tree':15}.get(block.srd_ref)
    if body is None or geometry.ceiling_feet is not None and support+body>geometry.ceiling_feet:
        raise ValueError('native_scene_full_supported_body_required')
    if first and (unit.position.x,unit.position.y,unit.facing)!=(spec.x,spec.y,spec.facing):
        raise ValueError('native_scene_first_source_placement_required')


def validate_native_scene_receipt(receipt,program,state,*,location,encounter_id,geometry):
    """Source/current-resource guard; no unit creation, clock spend or turn reset."""
    if type(receipt) is not NativeSceneReceipt or _extra_model_storage(receipt):
        raise ValueError('native_scene_typed_receipt_required')
    NativeSceneReceipt.model_validate(receipt.model_dump(mode='python'))
    encounter,_,_=_source(program,state,location,encounter_id,geometry,current=False)
    source=native_source_fingerprint(program,state,location=location,
        encounter_id=encounter_id,geometry=geometry,current=False)
    if ((receipt.location,receipt.encounter_id,receipt.source_sha256)!=(location,encounter_id,source)
            or receipt.elapsed_rounds>state.elapsed_rounds):
        raise ValueError('native_scene_stale_source_or_clock')
    expected=_native_keys(encounter,program,state,location,receipt.origin)
    if {unit.id for unit in receipt.units}!=expected:
        raise ValueError('native_scene_exact_surviving_actor_keys_required')
    specs={row.actor:row for row in encounter.combatants}
    for unit in receipt.units:
        # origin records truthful creation, not an instruction to restore its
        # original coordinates after a genuine later movement. Only the first
        # factory below checks Source starts; retained rows keep actual positions.
        _check_native_unit(unit,specs[unit.id],program,state,location,geometry)
        if receipt.elapsed_rounds!=state.elapsed_rounds and _native_timed(unit):
            raise ValueError('native_scene_actual_elapsed_condition_consumer_required')
    retained_elsewhere={unit.id for key,row in state.native_scene_receipts.items() if key!=location
                       for unit in (*row.units,*row.dead_bodies)}
    dead_expected={key for key in specs if state.actor_outcomes[key]=='dead'
                   and key not in retained_elsewhere
                   and (receipt.origin=='settled_arena'
                        or next(row for row in program.actors if row.id==key).location==location)}
    if {unit.id for unit in receipt.dead_bodies}!=dead_expected:
        raise ValueError('native_scene_exact_actual_dead_bodies_required')
    for unit in receipt.dead_bodies:
        _check_native_unit(unit,specs[unit.id],program,state,location,geometry,dead_body=True)
    if any(unit.death_round is not None and unit.death_round>receipt.elapsed_rounds
           for unit in (*receipt.units,*receipt.dead_bodies)):
        raise ValueError('native_scene_actual_capture_death_clock_required')
    return receipt


def validate_native_scene_table(program,state):
    table=getattr(state,'native_scene_receipts',None)
    if type(table) is not dict:
        raise ValueError('native_scene_state8_table_required')
    scenes={row.location:row for row in program.measured_scenes}
    if set(table)!=set(scenes)&state.visited_locations:
        raise ValueError('native_scene_visited_receipt_requires_explicit_migration')
    encounters={row.id:row for row in program.encounters}
    owners=set()
    for location,receipt in table.items():
        scene=scenes[location]
        encounter=encounters[scene.encounter]
        validate_native_scene_receipt(receipt,program,state,location=location,
            encounter_id=scene.encounter,geometry=encounter.geometry)
        for unit in (*receipt.units,*receipt.dead_bodies):
            if unit.id in owners:
                raise ValueError('native_scene_duplicate_resource_owner')
            owners.add(unit.id)
    return table


def first_native_scene_receipt(program,state):
    """Pure genuine factory return; lexical evidence alone never writes State."""
    from game_botanical_scene_elapsed import _source_birth_factory
    with _source_birth_factory(program,state) as scope:
        return scope.capture(_first_native_scene_receipt(program,state))


def _first_native_scene_receipt(program,state):
    """Actual exact Source creation only on a truthful never-visited first entry."""
    table=getattr(state,'native_scene_receipts',None)
    if type(table) is not dict:
        raise ValueError('native_scene_state8_table_required')
    scenes=[row for row in program.measured_scenes if row.location==state.location]
    if not scenes:
        return None
    if len(scenes)!=1:
        raise ValueError('native_scene_duplicate_source_scene')
    scene=scenes[0]
    encounter=next(row for row in program.encounters if row.id==scene.encounter)
    if state.location in table:
        return validate_native_scene_receipt(table[state.location],program,state,
            location=state.location,encounter_id=scene.encounter,geometry=encounter.geometry)
    if state.location in state.visited_locations:
        raise ValueError('native_scene_visited_receipt_requires_explicit_migration')
    _source(program,state,state.location,encounter.id,encounter.geometry)
    if state.encounters[encounter.id]!='unresolved':
        # A first room visit is not permission to recreate natives from an
        # encounter already played elsewhere. The existing authority must move
        # through its genuine Source lifecycle, or this boundary stays refused.
        expected=_native_keys(encounter,program,state,state.location,'source_first_entry')
        if expected:
            raise ValueError('native_scene_first_entry_cannot_recreate_spent_resources')
    from srd.monsters_v6 import V6_KINDS,apply_v6_block,resolve
    actors={row.id:row for row in program.actors}
    texts={row.id:row.text for package in program.packages for row in package.catalog.assets}
    expected=_native_keys(encounter,program,state,state.location,'source_first_entry')
    if any(state.actor_outcomes[key]=='unconscious' for key in expected):
        raise ValueError('native_scene_first_entry_cannot_recreate_spent_resources')
    units=[]
    for spec in encounter.combatants:
        if spec.actor not in expected:
            continue
        block=resolve(spec.creature.srd_ref)
        named=actors[spec.actor].name
        unit=Unit(id=spec.actor,name=texts[named.text_id] if named else block.srd_ref,
            kind=V6_KINDS[block.srd_ref],controller='ai',
            position=Vec3(x=spec.x,y=spec.y,z=0),facing=spec.facing)
        apply_v6_block(unit,block,second_language=spec.second_language)
        _check_native_unit(unit,spec,program,state,state.location,encounter.geometry,first=True)
        units.append(unit)
    receipt=NativeSceneReceipt(version=1,location=state.location,encounter_id=encounter.id,
        source_sha256=native_source_fingerprint(program,state,location=state.location,
            encounter_id=encounter.id,geometry=encounter.geometry),elapsed_rounds=state.elapsed_rounds,
        origin='source_first_entry',units=tuple(sorted(units,key=lambda unit:unit.id)),dead_bodies=())
    return validate_native_scene_receipt(receipt,program,state,location=state.location,
        encounter_id=encounter.id,geometry=encounter.geometry)


def capture_native_scene_receipt(program,work,game):
    """Transfer complete genuine surviving natives before actual arena retirement."""
    from game_botanical_scene_runtime import _owner,_actual_elapsed
    owner=_owner(game,program,work.state)
    if owner.work is not work or work.state.mode!='combat' or work.game is not game:
        raise ValueError('native_scene_actual_combat_capture_owner_required')
    from adventure.district_combat import resolved
    if not resolved(game):
        raise ValueError('native_scene_actual_settled_arena_required')
    context=game.botanical_context
    _actual_game(program,work.state,game,location=context.location,
        encounter_id=context.encounter_id,geometry=context.geometry)
    encounter,_,_=_source(program,work.state,context.location,context.encounter_id,context.geometry)
    if _actual_elapsed(owner)>work.state.elapsed_rounds:
        raise ValueError('native_scene_actual_settled_clock_required')
    units,dead_bodies=[],[]
    for spec in encounter.combatants:
        unit=game.units.get(spec.actor)
        if type(unit) is not Unit:
            raise ValueError('native_scene_complete_actual_encounter_required')
        if unit.dead:
            _check_native_unit(unit,spec,program,work.state,context.location,context.geometry,dead_body=True)
            dead_bodies.append(unit.model_copy(deep=True))
            continue
        if work.state.actor_outcomes[unit.id] in {'dead','departed'}:
            if not unit.dead and work.state.actor_outcomes[unit.id]=='dead':
                raise ValueError('native_scene_actual_outcome_mismatch')
            continue
        _check_native_unit(unit,spec,program,work.state,context.location,context.geometry)
        units.append(unit.model_copy(deep=True))
    receipt=NativeSceneReceipt(version=1,location=context.location,encounter_id=context.encounter_id,
        source_sha256=native_source_fingerprint(program,work.state,location=context.location,
            encounter_id=context.encounter_id,geometry=context.geometry),elapsed_rounds=work.state.elapsed_rounds,
        origin='settled_arena',units=tuple(sorted(units,key=lambda unit:unit.id)),
        dead_bodies=tuple(sorted(dead_bodies,key=lambda unit:unit.id)))
    return validate_native_scene_receipt(receipt,program,work.state,location=context.location,
        encounter_id=context.encounter_id,geometry=context.geometry)


def current_native_scene_authority(program,state):
    """Read the current retained authority; never create or transfer resources."""
    table=getattr(state,'native_scene_receipts',None)
    if type(table) is not dict:
        raise ValueError('native_scene_state8_table_required')
    scenes=[row for row in program.measured_scenes if row.location==state.location]
    if len(scenes)!=1:
        raise ValueError('native_scene_actual_current_source_required')
    scene=scenes[0]
    encounter=next(row for row in program.encounters if row.id==scene.encounter)
    receipt=table.get(state.location)
    if type(receipt) is not NativeSceneReceipt:
        raise ValueError('native_scene_visited_receipt_requires_explicit_migration')
    return validate_native_scene_receipt(receipt,program,state,location=state.location,
        encounter_id=encounter.id,geometry=encounter.geometry)


def native_combat_resources(program,work):
    """Pure same-room borrowing plan for an actual own unresolved start.

    No coordinate mapping follows from noise/alert membership. Current Source-v6
    declares only the Herbarium primary frame. A different room's resource owner
    therefore requires an independently reviewed actual transfer consumer.
    """
    from adventure.district import Work
    if not isinstance(work,Work) or work.game is not None:
        raise ValueError('native_scene_actual_retired_combat_start_owner_required')
    state=work.state
    receipt=current_native_scene_authority(program,state)
    encounter=next(row for row in program.encounters if row.id==receipt.encounter_id)
    if (state.mode!='combat' or state.active_encounter!=encounter.id
            or state.encounters[encounter.id]!='unresolved'):
        raise ValueError('native_scene_actual_unresolved_combat_start_required')
    from game_botanical_scene_elapsed import actual_native_combat_transfer
    transferred = actual_native_combat_transfer(program, work, receipt)
    if transferred is not None:
        return transferred
    required={row.actor for row in encounter.combatants
              if state.actor_outcomes[row.actor] in {'alive','unconscious'}}
    if required!={unit.id for unit in receipt.units}:
        raise ValueError('native_scene_transfer_consumer_required')
    if any(_native_timed(unit) for unit in receipt.units):
        raise ValueError('native_scene_actual_elapsed_condition_consumer_required')
    # Disposable combat Units own actions while the arena runs. The table is
    # the precombat resource history; it is not hydrated over a current Game.
    return tuple(unit.model_copy(deep=True) for unit in receipt.units)


def capture_quiet_native_scene_receipt(program,work,game,prior):
    """Capture the same current native owner after genuine quiet settlement."""
    from game_botanical_scene_runtime import _owner,_actual_elapsed
    owner=_owner(game,program,work.state)
    table=getattr(work.state,'native_scene_receipts',None)
    if work.state.mode!='explore':
        from game_botanical_scene_elapsed import require_completed_quiet_defeat
        require_completed_quiet_defeat(program,work,game,prior)
    if (owner.work is not work or work.game is not game
            or type(table) is not dict or table.get(work.state.location) is not prior
            or type(prior) is not NativeSceneReceipt
            or any(game.units.get(unit.id) is not unit for unit in (*prior.units,*prior.dead_bodies))):
        raise ValueError('native_scene_actual_quiet_resource_owner_required')
    context=game.botanical_context
    _actual_game(program,work.state,game,location=context.location,
        encounter_id=context.encounter_id,geometry=context.geometry)
    if _actual_elapsed(owner)!=work.state.elapsed_rounds:
        raise ValueError('native_scene_actual_settled_clock_required')
    units,dead_bodies=[],[]
    for unit in (*prior.units,*prior.dead_bodies):
        actual=('dead' if unit.dead else 'unconscious'
                if unit.hp<=0 or 'unconscious' in unit.conditions else 'alive')
        if work.state.actor_outcomes[unit.id]!=actual:
            raise ValueError('native_scene_actual_outcome_mismatch')
        (dead_bodies if unit.dead else units).append(unit.model_copy(deep=True))
    receipt=NativeSceneReceipt(version=1,location=prior.location,encounter_id=prior.encounter_id,
        source_sha256=prior.source_sha256,elapsed_rounds=work.state.elapsed_rounds,
        origin=prior.origin,units=tuple(sorted(units,key=lambda unit:unit.id)),
        dead_bodies=tuple(sorted(dead_bodies,key=lambda unit:unit.id)))
    return validate_native_scene_receipt(receipt,program,work.state,location=context.location,
        encounter_id=context.encounter_id,geometry=context.geometry)


def _party(state):
    units, records = state.party.units, state.party.records
    if not 1 <= len(units) <= 4 or set(units) != set(records):
        raise ValueError('scene_position_complete_party_required')
    for key, unit in units.items():
        record=records[key]
        if (not isinstance(unit, Unit) or key != unit.id or unit.controller != 'player'
                or not isinstance(record, CharacterRecord) or record.id != key):
            raise ValueError('scene_position_party_identity_mismatch')
        if (unit.kind!=record.kind or unit.class_kit!=record.class_id
                or unit.class_level!=record.class_level or unit.subclass!=record.subclass
                or unit.size!=record.size or unit.wild_shape_backup
                or unit.footprint_w!=1 or unit.footprint_h!=1):
            raise ValueError('scene_position_actual_owned_hero_body_required')
        if (any(type(v) is not int or v < 0 for v in
                (unit.position.x, unit.position.y, unit.flight_altitude_feet))
                or type(unit.position.z) is not int or unit.position.z != 0
                or any(type(v) is not int or not 1 <= v <= 8 for v in
                       (unit.footprint_w, unit.footprint_h))):
            raise ValueError('scene_position_invalid_actual_unit_fields')
    return units


def _actual_game(program, state, game, *, location, encounter_id, geometry):
    from game import GameSession
    from grid import Grid
    encounter, _, _ = _source(program, state, location, encounter_id, geometry)
    party, context = _party(state), getattr(game, 'botanical_context', None)
    if (not isinstance(game, GameSession) or not isinstance(context, BotanicalArenaContext)
            or context.location != location or context.encounter_id != encounter_id
            or context.geometry != geometry or game.arena_encounter_id != encounter_id
            or not isinstance(game.grid, Grid)
            or (game.grid.width, game.grid.height) != (encounter.width, encounter.height)
            or tuple(sorted(game.grid.heights)) != tuple(sorted(
                (r.x, r.y, r.height_feet) for r in geometry.surfaces))
            or game.void_tiles or game.water_tiles or game.grid.swimming_tiles):
        raise ValueError('scene_position_actual_game_geometry_mismatch')
    if (not isinstance(game.consumable_stock, ConsumableStock)
            or set(game.consumable_stock.characters) != set(party)
            or any(not isinstance(record,CharacterRecord) or key!=record.id
                   for key,record in game.consumable_stock.characters.items())
            or state.mode!='combat' and any(
                game.consumable_stock.characters[k] is not state.party.records[k] for k in party)):
        raise ValueError('scene_position_actual_game_records_mismatch')
    if any(not isinstance(u, Unit) or key != u.id for key, u in game.units.items()):
        raise ValueError('scene_position_actual_game_unit_identity')
    if not set(party) <= game.units.keys():
        raise ValueError('scene_position_actual_game_missing_party')
    if state.mode!='combat' and any(game.units[key] is not party[key] for key in party):
        raise ValueError('scene_position_actual_quiet_hero_reference_required')
    return {key: game.units[key] for key in party}


def bodies_intersect(a, b):
    ac = {(a.x+dx, a.y+dy) for dx in range(a.width) for dy in range(a.height)}
    bc = {(b.x+dx, b.y+dy) for dx in range(b.width) for dy in range(b.height)}
    return bool(ac & bc) and max(a.foot_feet, b.foot_feet) < min(
        a.foot_feet+a.body_feet, b.foot_feet+b.body_feet)


def same_spatial_body(a,b):
    return all(getattr(a,key)==getattr(b,key) for key in SceneBody.model_fields if key!='incapacitated')


def body_row(body):
    return SceneBody(**{key: getattr(body, key) for key in SceneBody.model_fields})


def _terrain_support(geometry, unit, row):
    cells = footprint_cells(unit, Vec3(x=row.x, y=row.y, z=0))
    surfaces = {(r.x,r.y): r.height_feet for r in geometry.surfaces}
    if cells & {(r.x,r.y) for r in geometry.blocked_cells} or not cells <= surfaces.keys():
        raise ValueError('scene_position_unsupported_full_footprint')
    heights = {surfaces[cell] for cell in cells}
    if len(heights) != 1:
        raise ValueError('scene_position_mixed_support')
    return heights.pop()


def _receipt_support(program, state, geometry, unit, row, declarations):
    terrain = _terrain_support(geometry, unit, row)
    if row.object_support is None:
        if row.support_feet != terrain:
            raise ValueError('scene_position_support_mismatch')
        return
    from game_authored_object_measured import MeasuredObjectPlacement
    from game_botanical_object_support import placement_fingerprint
    support = row.object_support
    own = [p for p in declarations if p.object == support.object_id]
    hp = state.authored_objects.get(support.object_id)
    if len(own) != 1 or hp is None or hp.hp <= 0 or not own[0].solid:
        raise ValueError('scene_position_destroyed_or_missing_object_support')
    declaration = own[0]
    placement = MeasuredObjectPlacement(object_id=declaration.object, location_id=declaration.location,
        encounter_id=declaration.encounter, position=(declaration.position.x,declaration.position.y),
        **{key: getattr(declaration,key) for key in ('footprint_w','footprint_h','support_feet',
             'foot_feet','body_feet','solid','cover_degree','target_sample_offset_feet')})
    coverage = {(declaration.position.x+dx,declaration.position.y+dy)
                for dx in range(declaration.footprint_w) for dy in range(declaration.footprint_h)}
    if (not footprint_cells(unit,Vec3(x=row.x,y=row.y,z=0)) <= coverage
            or support.top_feet != placement.foot_feet+placement.body_feet
            or support.placement_sha256 != placement_fingerprint(placement)):
        raise ValueError('scene_position_stale_object_support')


def validate_stored_fall_frames(events,program,state,*,location,encounter_id,geometry):
    """Structural Source validation only; never creates actual Game provenance."""
    from adventure.candidate_v6_validation import resolve_creature_v6
    encounter,_,objects=_source(program,state,location,encounter_id,geometry,current=False)
    native={row.actor:resolve_creature_v6(row.creature) for row in encounter.combatants}
    placements={row.object:row for row in objects}
    party=_party(state)
    _,source=source_fingerprints(program,state,location=location,encounter_id=encounter_id,
                               geometry=geometry,current=False)
    for event in events:
        if type(event) is not ForcedFallEvent or _extra_model_storage(event):
            raise ValueError('scene_position_typed_fall_event_required')
        ForcedFallEvent.model_validate(event.model_dump())
        if (event.location!=location or event.encounter_id!=encounter_id
                or event.source_sha256!=source or event.elapsed_rounds>state.elapsed_rounds):
            raise ValueError('scene_position_stale_stored_fall_event')
        for frame in (event.before_bodies,event.after_bodies):
            if not set(party)<={row.id for row in frame}:
                raise ValueError('scene_position_fall_frame_complete_party_required')
            for row in frame:
                if row.id in party:
                    unit=party[row.id]
                    valid=(row.side=='player' and row.width==unit.footprint_w
                           and row.height==unit.footprint_h and row.body_feet==5 and row.size==unit.size)
                elif row.id in native:
                    block=native[row.id]
                    valid=(row.side=='ai' and row.width==row.height==block.footprint_squares
                           and row.body_feet=={'Giant Spider':10,'Awakened Tree':15}.get(block.srd_ref)
                           and row.size==block.size)
                elif row.id in placements:
                    p=placements[row.id]
                    valid=(row.side=='scenery' and (row.x,row.y)==(p.position.x,p.position.y)
                           and row.width==p.footprint_w and row.height==p.footprint_h
                           and row.foot_feet==p.foot_feet and row.body_feet==p.body_feet)
                else:
                    from game_district_summons import validate_summon_scene_body
                    valid=validate_summon_scene_body(row,party)
                if (not valid or row.x+row.width>encounter.width or row.y+row.height>encounter.height
                        or geometry.ceiling_feet is not None and row.foot_feet+row.body_feet>geometry.ceiling_feet):
                    raise ValueError('scene_position_closed_source_fall_body_required')


def validate_stored_scene_receipt(receipt,program,state,*,location,encounter_id,geometry):
    """Canonical save read-set check; a stored row is not a runtime permission."""
    if type(receipt) is not ScenePositionReceipt or _extra_model_storage(receipt):
        raise ValueError('scene_position_typed_receipt_required')
    ScenePositionReceipt.model_validate(receipt.model_dump())
    gd,sd=source_fingerprints(program,state,location=location,encounter_id=encounter_id,
                             geometry=geometry,current=False)
    if (receipt.location,receipt.encounter_id,receipt.geometry_sha256,receipt.source_sha256)!=(
            location,encounter_id,gd,sd):
        raise ValueError('scene_position_stale_source_receipt')
    units=_party(state)
    if {row.hero_id for row in receipt.heroes}!=set(units):
        raise ValueError('scene_position_incomplete_party_receipt')
    _,_,objects=_source(program,state,location,encounter_id,geometry,current=False)
    rows={}
    for row in receipt.heroes:
        unit=units[row.hero_id]
        _receipt_support(program,state,geometry,unit,row,objects)
        if geometry.ceiling_feet is not None and row.absolute_feet+5>geometry.ceiling_feet:
            raise ValueError('scene_position_full_hero_body_exceeds_ceiling')
        rows[unit.id]=SceneBody(id=unit.id,x=row.x,y=row.y,width=unit.footprint_w,
            height=unit.footprint_h,foot_feet=row.absolute_feet,body_feet=5,side='player',
            size=unit.size,incapacitated=False)
    validate_stored_fall_frames(receipt.forced_falls,program,state,location=location,
                                encounter_id=encounter_id,geometry=geometry)
    proven=set()
    for event in receipt.forced_falls:
        current=rows.get(event.actor_after.id)
        if current is None or not same_spatial_body(current,event.actor_after):
            raise ValueError('scene_position_stale_stored_overlap')
        for other in event.intersecting_after:
            if other.id in rows and not same_spatial_body(rows[other.id],other):
                raise ValueError('scene_position_stale_stored_overlap')
            proven.add(tuple(sorted((event.actor_after.id,other.id))))
    required={(a.id,b.id) for key,a in rows.items() for other,b in rows.items()
              if key<other and bodies_intersect(a,b)}
    if not required<=proven:
        raise ValueError('scene_position_unproven_stored_overlap')
    for object_row in objects:
        hp=state.authored_objects.get(object_row.object)
        if hp is None or not hp.hp or not object_row.solid:
            continue
        solid=SceneBody(id=object_row.object,x=object_row.position.x,y=object_row.position.y,
            width=object_row.footprint_w,height=object_row.footprint_h,foot_feet=object_row.foot_feet,
            body_feet=object_row.body_feet,side='scenery',size='medium',incapacitated=False)
        if any(bodies_intersect(row,solid) for row in rows.values()):
            raise ValueError('scene_position_solid_object_body_intersection')
    return receipt


def validate_scene_position_table(program,state):
    """Canonical State8 read-set: every visited measured room owns a receipt.

    Past rows retain spatial history and cannot own present Fly/resources. A
    missing previously visited row requires migration; this check never seeds it.
    """
    from adventure.composition_current import Program
    from adventure.district_state import State
    if not isinstance(program,Program) or not isinstance(state,State) or _extra_model_storage(state):
        raise ValueError('scene_position_actual_program_state_required')
    table=getattr(state,'scene_positions',None)
    if type(table) is not dict:
        raise ValueError('scene_position_state8_table_required')
    scenes={row.location:row for row in program.measured_scenes}
    if len(scenes)!=len(program.measured_scenes):
        raise ValueError('scene_position_duplicate_source_scene')
    if set(table)!=set(scenes)&state.visited_locations:
        raise ValueError('scene_position_visited_receipt_requires_explicit_migration')
    encounters={row.id:row for row in program.encounters}
    for location,receipt in table.items():
        scene=scenes[location]
        encounter=encounters.get(scene.encounter)
        if encounter is None:
            raise ValueError('scene_position_owned_scene_encounter_required')
        validate_stored_scene_receipt(receipt,program,state,location=location,
            encounter_id=scene.encounter,geometry=encounter.geometry)
    current=table.get(state.location)
    if state.mode=='explore' and current is not None:
        for row in current.heroes:
            unit=state.party.units[row.hero_id]
            if (row.mode!=unit.movement_mode or row.mode=='ground' and unit.flight_altitude_feet
                    or row.mode=='flight' and unit.flight_altitude_feet!=row.absolute_feet):
                raise ValueError('scene_position_current_receipt_cannot_grant_flight')
    elif state.mode=='explore' and any(unit.movement_mode=='flight' for unit in state.party.units.values()):
        raise ValueError('scene_position_airborne_current_source_frame_required')
    return table


def first_scene_receipt(program,state):
    """Pure genuine factory return; lexical evidence alone never writes State."""
    from game_botanical_scene_elapsed import _source_birth_factory
    with _source_birth_factory(program,state) as scope:
        return scope.capture(_first_scene_receipt(program,state))


def _first_scene_receipt(program,state):
    """Pure current Source initialization; caller marks actual first visit later."""
    from adventure.composition_current import Program
    from adventure.district_state import State
    if not isinstance(program,Program) or not isinstance(state,State):
        raise ValueError('scene_position_actual_program_state_required')
    if type(getattr(state,'scene_positions',None)) is not dict:
        raise ValueError('scene_position_state8_table_required')
    scenes=[row for row in program.measured_scenes if row.location==state.location]
    if not scenes:
        return None
    if len(scenes)!=1:
        raise ValueError('scene_position_duplicate_source_scene')
    scene=scenes[0]
    encounter=next((row for row in program.encounters if row.id==scene.encounter),None)
    if encounter is None:
        raise ValueError('scene_position_owned_scene_encounter_required')
    return initialize_scene_positions(program,state,state.scene_positions,location=state.location,
        encounter_id=scene.encounter,geometry=encounter.geometry,
        deployment=encounter.deployment,approach=encounter.approach)


def validate_scene_positions(receipt, program, state, *, location, encounter_id, geometry,
                             game=None, current=True):
    if type(receipt) is not ScenePositionReceipt or _extra_model_storage(receipt):
        raise ValueError('scene_position_typed_receipt_required')
    receipt = ScenePositionReceipt.model_validate(receipt.model_dump())
    gd, sd = source_fingerprints(program,state,location=location,encounter_id=encounter_id,
                                geometry=geometry,current=current)
    if (receipt.location,receipt.encounter_id,receipt.geometry_sha256,receipt.source_sha256) != (
            location,encounter_id,gd,sd):
        raise ValueError('scene_position_stale_source_receipt')
    _, _, declarations = _source(program,state,location,encounter_id,geometry,current=current)
    units = _party(state) if game is None else _actual_game(program,state,game,
        location=location,encounter_id=encounter_id,geometry=geometry)
    if {r.hero_id for r in receipt.heroes} != set(units):
        raise ValueError('scene_position_incomplete_party_receipt')
    spatial = {}
    for row in receipt.heroes:
        unit = units[row.hero_id]
        _receipt_support(program,state,geometry,unit,row,declarations)
        if geometry.ceiling_feet is not None and row.absolute_feet+5 > geometry.ceiling_feet:
            raise ValueError('scene_position_full_hero_body_exceeds_ceiling')
        if row.mode != unit.movement_mode or row.mode == 'ground' and unit.flight_altitude_feet:
            raise ValueError('scene_position_actual_movement_mode_mismatch')
        if game is not None and (unit.position.x,unit.position.y,unit.position.z,unit.facing) != (
                row.x,row.y,row.z,row.facing):
            raise ValueError('scene_position_actual_frame_position_mismatch')
        if row.mode == 'flight':
            if game is None:
                raise ValueError('scene_position_airborne_actual_frame_required')
            from adventure.botanical_effect_volumes import runtime_flight_frame
            frame = runtime_flight_frame(game,unit)
            if (frame.source is None or frame.start.mode != 'flight'
                    or frame.start.height_feet != row.absolute_feet):
                raise ValueError('scene_position_actual_owned_flight_required')
        if game is not None:
            from adventure.botanical_runtime_bodies import runtime_body_facts
            _, body, others = runtime_body_facts(game,unit,require_hero=True)
            if body.foot_feet != row.absolute_feet or body.body_feet != 5:
                raise ValueError('scene_position_actual_supported_body_mismatch')
            from game_botanical_object_support import current_object_support
            actual_support = current_object_support(game,unit) if row.mode=='ground' else None
            if actual_support != row.object_support:
                raise ValueError('scene_position_actual_support_registration_required')
            spatial[row.hero_id] = body_row(body)
        else:
            spatial[row.hero_id] = SceneBody(id=unit.id,x=row.x,y=row.y,width=unit.footprint_w,
                height=unit.footprint_h,foot_feet=row.absolute_feet,body_feet=5,
                side='player',size=unit.size,incapacitated=unit.hp<=0 or unit.dead)
    if game is None:
        if receipt.forced_falls:
            raise ValueError('scene_position_fall_provenance_actual_restore_required')
        for declaration in declarations:
            hp=state.authored_objects.get(declaration.object)
            if hp is None or not hp.hp or not declaration.solid:
                continue
            object_body=SceneBody(id=declaration.object,x=declaration.position.x,
                y=declaration.position.y,width=declaration.footprint_w,height=declaration.footprint_h,
                foot_feet=declaration.foot_feet,body_feet=declaration.body_feet,
                side='scenery',size='medium',incapacitated=False)
            if any(bodies_intersect(hero,object_body) for hero in spatial.values()):
                raise ValueError('scene_position_solid_object_body_intersection')
        if any(bodies_intersect(a,b) for key,a in spatial.items() for other,b in spatial.items() if key<other):
            raise ValueError('scene_position_party_body_overlap')
    else:
        from game_botanical_scene_runtime import validate_actual_fall_provenance
        validate_actual_fall_provenance(game,program,state,receipt.forced_falls)
    return receipt


def initialize_scene_positions(program,state,receipts: Mapping,*,location,encounter_id,geometry,
                               deployment: Literal['attacking'],approach: Literal['S'],game=None):
    encounter,scene,_ = _source(program,state,location,encounter_id,geometry)
    if deployment!='attacking' or approach!='S' or (encounter.deployment,encounter.approach)!=(deployment,approach):
        raise ValueError('scene_position_explicit_southern_attacking_required')
    if location in receipts:
        return validate_scene_positions(receipts[location],program,state,location=location,
            encounter_id=encounter_id,geometry=geometry,game=game)
    if location in state.visited_locations:
        raise ValueError('scene_position_visited_location_requires_explicit_migration')
    units = _party(state)
    arrival = scene.initial_deployment
    origin = arrival.origin.x,arrival.origin.y
    zone, slots = deployment_tiles(origin),party_spawn_slots(origin,deployment,approach)
    rows,occupied = [],set()
    for unit,(preferred,facing) in zip(units.values(),slots,strict=False):
        if unit.movement_mode!='ground' or unit.flight_altitude_feet:
            raise ValueError('scene_position_first_entry_airborne_not_supported')
        placement = None
        for x,y in [preferred,*sorted(zone-{preferred})]:
            cells = footprint_cells(unit,Vec3(x=x,y=y,z=0))
            if not cells<=zone or cells&occupied:
                continue
            row=HeroScenePosition(hero_id=unit.id,x=x,y=y,z=0,facing=facing,mode='ground',
                support_feet=arrival.support_feet,absolute_feet=arrival.support_feet,object_support=None)
            _terrain_support(geometry,unit,row)
            placement=row
            occupied|=cells
            break
        if placement is None:
            raise ValueError('scene_position_party_does_not_fit_entrance')
        rows.append(placement)
    gd,sd=source_fingerprints(program,state,location=location,encounter_id=encounter_id,geometry=geometry)
    receipt=ScenePositionReceipt(version=2,location=location,encounter_id=encounter_id,
        geometry_sha256=gd,source_sha256=sd,heroes=tuple(rows),forced_falls=())
    return validate_scene_positions(receipt,program,state,location=location,encounter_id=encounter_id,geometry=geometry)


def capture_scene_positions(program,work,game,*,location,encounter_id,geometry):
    from adventure.district import Work
    from game import GameSession
    if (not isinstance(work,Work) or not isinstance(game,GameSession) or work.game is not game
            or not isinstance(work.rng,random.Random) or game.rng is not work.rng):
        raise ValueError('scene_position_actual_current_work_game_rng_required')
    if work.state.mode=='combat' and work.state.active_encounter!=encounter_id:
        raise ValueError('scene_position_actual_work_encounter_mismatch')
    units=_actual_game(program,work.state,game,location=location,encounter_id=encounter_id,geometry=geometry)
    from adventure.botanical_runtime_bodies import runtime_body_facts
    from game_botanical_object_support import current_object_support
    from game_botanical_scene_runtime import actual_fall_events
    rows=[]
    for unit in units.values():
        _,body,_=runtime_body_facts(game,unit,require_hero=True)
        support=current_object_support(game,unit) if unit.movement_mode=='ground' else None
        terrain={(s.x,s.y):s.height_feet for s in geometry.surfaces}
        heights={terrain[cell] for cell in unit.occupied_cells()}
        if len(heights)!=1:
            raise ValueError('scene_position_mixed_support')
        rows.append(HeroScenePosition(hero_id=unit.id,x=unit.position.x,y=unit.position.y,z=0,
            facing=unit.facing,mode=unit.movement_mode,support_feet=support.top_feet if support else heights.pop(),
            absolute_feet=body.foot_feet,object_support=support))
    gd,sd=source_fingerprints(program,work.state,location=location,encounter_id=encounter_id,geometry=geometry)
    receipt=ScenePositionReceipt(version=2,location=location,encounter_id=encounter_id,
        geometry_sha256=gd,source_sha256=sd,heroes=tuple(rows),forced_falls=actual_fall_events(game,program,work.state))
    return validate_scene_positions(receipt,program,work.state,location=location,encounter_id=encounter_id,
                                    geometry=geometry,game=game)
