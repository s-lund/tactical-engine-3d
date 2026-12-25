"""Pure measured-scene authoring declarations; never runtime admission.

Source-v5 BOTANICAL_AUTHORING_V5.md and G1 BOTANICAL_CONTRACTS.md declare
the cabinet, support surfaces and southern arrival. Creature Size/Space and
source identities: rules/SRD_CC_v5.2.pdf; NOTICE. The accepted 5/10/15-foot
body heights are authored engine geometry, not heights inferred from SRD Size.
No Game, State, HP, resources, clock, RNG or placement mutation lives here.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from adventure.candidate import Id, Strict
from adventure.candidate_v6 import ArenaGeometry, AuthoredObject, Cell, Encounter, Location
from adventure.candidate_v6_validation import geometry_issues, resolve_creature_v6
from deployment import deployment_origin, deployment_tiles


class _Declaration(Strict):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True,
                              revalidate_instances='always', allow_inf_nan=False)


class DeclarationCell(_Declaration, Cell):
    """Strict, frozen authoring XY; not a runtime Unit position."""


class MeasuredObjectDeclaration(_Declaration):
    object: Id
    location: Id
    encounter: Id
    position: DeclarationCell
    footprint_w: Annotated[int, Field(ge=1, le=8)]
    footprint_h: Annotated[int, Field(ge=1, le=8)]
    support_feet: Annotated[int, Field(ge=0)]
    foot_feet: Annotated[int, Field(ge=0)]
    body_feet: Annotated[int, Field(ge=5)]
    solid: bool
    cover_degree: Literal['none', 'half', 'three_quarters', 'total']
    target_sample_offset_feet: Literal[5]

    @model_validator(mode='after')
    def supported_fixed_body(self):
        if self.foot_feet != self.support_feet:
            raise ValueError('fixed object feet must equal declared support')
        if any(value % 5 for value in
               (self.support_feet, self.foot_feet, self.body_feet)):
            raise ValueError('fixed object heights require strict five-foot voxels')
        return self


class SouthernDeploymentDeclaration(_Declaration):
    kind: Literal['existing_southern_formation']
    origin: DeclarationCell
    support_feet: Annotated[int, Field(ge=0)]

    @model_validator(mode='after')
    def support_voxel(self):
        if self.support_feet % 5:
            raise ValueError('deployment support requires five-foot voxels')
        return self


class MeasuredSceneDeclaration(_Declaration):
    """Physical arrival declaration, distinct from existing dialogue Scene."""
    location: Id
    encounter: Id
    initial_deployment: SouthernDeploymentDeclaration


def _extra_model_storage(value) -> bool:
    """Catch model_copy/model_construct bypasses before dumping nested models."""
    if isinstance(value, BaseModel):
        if value.__pydantic_extra__ or not (type(value).model_fields.keys() >= value.__dict__.keys()):
            return True
        for item in value.__dict__.values():
            if _extra_model_storage(item):
                return True
        return False
    if isinstance(value, dict):
        for item in value.values():
            if _extra_model_storage(item):
                return True
        return False
    if isinstance(value, (list, tuple)):
        for item in value:
            if _extra_model_storage(item):
                return True
        return False
    return False


def _checked(row, expected, path, issues):
    if (not isinstance(row, expected) or _extra_model_storage(row)
            or (issubclass(expected, _Declaration) and type(row) is not expected)):
        issues.append(f'{path}: requires checked {expected.__name__} authoring input')
        return None
    if isinstance(row, Encounter):
        raw_geometry = getattr(row, 'geometry', None)
        if (type(raw_geometry) is not ArenaGeometry
                or (getattr(raw_geometry, 'ceiling_feet', None) is not None
                    and type(raw_geometry.ceiling_feet) is not int)):
            issues.append(f'{path}.geometry: requires exact ArenaGeometry and integer ceiling or null')
            return None
    try:
        # Validate serialized field values, not a trusted existing model instance.
        # This makes mutable legacy geometry lists and frozen nested bypasses loud.
        return type(row).model_validate(row.model_dump(mode='python', warnings=False))
    except (ValidationError, ValueError, TypeError) as exc:
        issues.append(f'{path}: invalid strict authoring contents: {exc}')
        return None


def _indexed(rows, expected, key, path, issues):
    result = {}
    for index, row in enumerate(rows):
        where = f'{path}[{index}]'
        checked = _checked(row, expected, where, issues)
        if checked is None:
            continue
        identity = getattr(checked, key)
        if identity in result:
            issues.append(f'{where}.{key}: duplicate own declaration reference')
        else:
            result[identity] = (checked, where)
    return result


def _cells(x, y, width, height):
    return {(x + dx, y + dy) for dx in range(width) for dy in range(height)}


def _overlap(a, b):
    cells_a, feet_a, body_a = a
    cells_b, feet_b, body_b = b
    return bool(cells_a & cells_b) and max(feet_a, feet_b) < min(
        feet_a + body_a, feet_b + body_b)


def _scene_frame(encounter, path, issues):
    geometry = encounter.geometry
    if type(geometry) is not ArenaGeometry:
        issues.append(f'{path}.geometry: requires existing exact ArenaGeometry')
        return None
    # Legacy union Literal[20] | None needs an explicit actual-type guard.
    if geometry.ceiling_feet is not None and type(geometry.ceiling_feet) is not int:
        issues.append(f'{path}.geometry.ceiling_feet: requires actual integer or null')
        return None
    found = geometry_issues(encounter, path)
    issues.extend(found)
    if found:
        return None
    supports = {(row.x, row.y): row.height_feet for row in geometry.surfaces}
    bodies = []
    for index, row in enumerate(encounter.combatants):
        where = f'{path}.combatants[{index}]'
        block = resolve_creature_v6(row.creature)
        # Existing accepted authored body mapping. Unknown bodies refuse rather
        # than being guessed from SRD Size, a sprite or a painted footprint.
        height = {'Giant Spider': 10, 'Awakened Tree': 15}.get(
            getattr(block, 'srd_ref', None))
        if height is None:
            issues.append(f'{where}.creature: unsupported measured scene body')
            continue
        cells = _cells(row.x, row.y, block.footprint_squares, block.footprint_squares)
        feet = supports[next(iter(cells))]
        if geometry.ceiling_feet is not None and feet + height > geometry.ceiling_feet:
            issues.append(f'{where}: full supported creature body exceeds ceiling')
        bodies.append((cells, feet, height))
    return supports, bodies, geometry.ceiling_feet


def scene_declaration_issues(*, scenes: Sequence[MeasuredSceneDeclaration],
        placements: Sequence[MeasuredObjectDeclaration], locations: Sequence[Location],
        encounters: Sequence[Encounter], authored_objects: Sequence[AuthoredObject]) -> list[str]:
    """Check only actual package-own rows, without composition or runtime state.

    Root must pass each Candidate's own tables, never flattened imported tables.
    The encounter reference is the sole geometry binding. Every object in a
    declared scene requires exactly one matching declaration. No field defaults
    or location-to-geometry inference are supplied. Actual party legality and
    translation into runtime MeasuredObjectPlacement remain separate consumers.
    """
    issues: list[str] = []
    own_locations = _indexed(locations, Location, 'id', '$.locations', issues)
    own_encounters = _indexed(encounters, Encounter, 'id', '$.encounters', issues)
    objects = _indexed(authored_objects, AuthoredObject, 'id', '$.authored_objects', issues)
    declared_scenes = _indexed(scenes, MeasuredSceneDeclaration, 'location', '$.measured_scenes', issues)
    declared_objects = _indexed(placements, MeasuredObjectDeclaration, 'object', '$.object_placements', issues)
    frames = {}
    for location, (scene, path) in declared_scenes.items():
        if location not in own_locations:
            issues.append(f'{path}.location: requires an own location in this package')
        entry = own_encounters.get(scene.encounter)
        if entry is None:
            issues.append(f'{path}.encounter: requires an own encounter in this package')
            continue
        encounter, encounter_path = entry
        if location not in {encounter.location, *encounter.noise_locations}:
            issues.append(f'{path}.location: not a declared primary/noise room of the encounter')
        if encounter.deployment != 'attacking' or encounter.approach != 'S':
            issues.append(f'{path}.initial_deployment: requires actual attacking/S encounter')
            continue
        arrival = scene.initial_deployment
        origin = deployment_origin(encounter.width, encounter.height, 'attacking', 'S')
        if (arrival.origin.x, arrival.origin.y) != origin:
            issues.append(f'{path}.initial_deployment.origin: differs from actual southern zone origin')
        frame = _scene_frame(encounter, encounter_path, issues)
        if frame is None:
            continue
        supports, bodies, ceiling = frame
        zone = deployment_tiles(origin)
        if any(supports[cell] != arrival.support_feet for cell in zone):
            issues.append(f'{path}.initial_deployment.support_feet: differs from whole actual zone support')
        if ceiling is not None and arrival.support_feet + 5 > ceiling:
            issues.append(f'{path}.initial_deployment: existing five-foot hero body exceeds ceiling')
        frames[location] = (scene.encounter, frame, zone)
    object_bodies = {}
    for key, (placement, path) in declared_objects.items():
        entry = objects.get(key)
        if entry is None:
            issues.append(f'{path}.object: requires an own authored object in this package')
            continue
        source_object, _ = entry
        if (source_object.location != placement.location
                or source_object.noise_encounter != placement.encounter):
            issues.append(f'{path}: object location/noise encounter differ from exact source owner')
        scene_entry = declared_scenes.get(placement.location)
        if scene_entry is None or scene_entry[0].encounter != placement.encounter:
            issues.append(f'{path}: requires a matching own measured scene/encounter')
            continue
        frame_entry = frames.get(placement.location)
        if frame_entry is None:
            continue
        _, (supports, creatures, ceiling), zone = frame_entry
        cells = _cells(placement.position.x, placement.position.y,
                       placement.footprint_w, placement.footprint_h)
        if not cells <= supports.keys():
            issues.append(f'{path}: full object footprint is blocked or outside supported bounds')
            continue
        if {supports[cell] for cell in cells} != {placement.support_feet}:
            issues.append(f'{path}.support_feet: full footprint differs from declared uniform support')
        if ceiling is not None and placement.foot_feet + placement.body_feet > ceiling:
            issues.append(f'{path}.body_feet: full object body exceeds ceiling')
        if ceiling is not None and placement.foot_feet + placement.target_sample_offset_feet > ceiling:
            issues.append(f'{path}.target_sample_offset_feet: target sample exceeds ceiling')
        body = (cells, placement.foot_feet, placement.body_feet)
        if cells & zone:
            issues.append(f'{path}: full object footprint intersects reserved initial deployment')
        if any(_overlap(body, creature) for creature in creatures):
            issues.append(f'{path}: full object body intersects initial creature body')
        for previous in object_bodies.setdefault(placement.location, []):
            if _overlap(body, previous):
                issues.append(f'{path}: full object bodies overlap')
        object_bodies[placement.location].append(body)
    for key, (source_object, path) in objects.items():
        if source_object.location in declared_scenes and key not in declared_objects:
            issues.append(f'{path}: object in measured scene requires an explicit placement declaration')
    return issues
