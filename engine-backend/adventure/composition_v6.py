"""Concrete v6 merged tables around unchanged historical composition.

This composes authoring packages; DistrictSession separately admits installed
operation and arena consumers. G1 State6; see NOTICE for SRD-derived records.
"""
from dataclasses import dataclass, field, fields

from adventure import candidate_v6 as c
from adventure import composition as legacy


@dataclass
class Program(legacy.Program):
    personal_supplies: list[c.PersonalSupply] = field(default_factory=list)
    authored_spans: list[c.AuthoredSpan] = field(default_factory=list)
    authored_objects: list[c.AuthoredObject] = field(default_factory=list)


def extend_program(previous: legacy.Program) -> Program:
    program = Program(**{row.name: getattr(previous, row.name) for row in fields(legacy.Program)})
    program.owner = dict(previous.owner)
    for table in ('personal_supplies', 'authored_spans', 'authored_objects'):
        rows = []
        for package in program.packages:
            for row in getattr(package.ir, table, []):
                if row.id in program.owner:
                    raise legacy.CompositionError([f'{package.id}.{table}: {row.id} already owned by {program.owner[row.id]}'])
                program.owner[row.id] = package.id
                rows.append(row)
        setattr(program, table, rows)
    return program


def initial_entries(ir):
    from adventure.botanical_state import AuthoredSpanState, AuthoredObjectState
    entries = legacy.initial_entries(ir)
    entries.update(
        authored_spans={row.id: AuthoredSpanState(phase=row.initial_phase,
            preparation_revision=0, attempts=[]) for row in getattr(ir, 'authored_spans', [])},
        authored_objects={row.id: AuthoredObjectState(hp=row.hp_max)
            for row in getattr(ir, 'authored_objects', [])},
        monster_webs={}, web_aftermath_positions={},
    )
    return entries
