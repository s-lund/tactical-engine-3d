"""Own measured declarations composed after unchanged historical contracts.

Physical metadata remains separate from actual scene, position and HP owners.
Static declaration validity never grants runtime movement or scene admission.
"""
from dataclasses import dataclass, field, fields

from adventure import composition as legacy
from adventure import composition_v6 as v6
from adventure.botanical_scene_declarations import MeasuredObjectDeclaration, MeasuredSceneDeclaration
from adventure.candidate_v8_validation import check_measured_declarations_v8


@dataclass
class Program(v6.Program):
    object_placements: list[MeasuredObjectDeclaration] = field(default_factory=list)
    measured_scenes: list[MeasuredSceneDeclaration] = field(default_factory=list)


def extend_program(previous: v6.Program) -> Program:
    # Validate each package's actual own tables before flattening. Imported
    # tables cannot supply a missing object/location/encounter declaration.
    for package in previous.packages:
        if getattr(package.ir, 'schema_version', 1) == 8:
            check_measured_declarations_v8(package.ir)
        elif any(hasattr(package.ir, name) for name in ('object_placements', 'measured_scenes')):
            raise legacy.CompositionError(['measured declarations require native candidate8 packages'])
    program = Program(**{f.name: getattr(previous, f.name) for f in fields(v6.Program)})
    for package in program.packages:
        if getattr(package.ir, 'schema_version', 1) != 8:
            continue
        for row in getattr(package.ir, 'object_placements', []):
            if any(program.owner.get(key) != package.id for key in
                   (row.object, row.location, row.encounter)):
                raise legacy.CompositionError(['measured object declarations require their actual own package'])
            program.object_placements.append(row)
        for row in getattr(package.ir, 'measured_scenes', []):
            if any(program.owner.get(key) != package.id for key in (row.location, row.encounter)):
                raise legacy.CompositionError(['measured scene declarations require their actual own package'])
            program.measured_scenes.append(row)
    return program
