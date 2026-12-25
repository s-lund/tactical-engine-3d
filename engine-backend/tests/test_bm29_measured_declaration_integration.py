"""Native Candidate8 own metadata; synthetic static checks, no player proof.

Body conventions are authored geometry. Creature Size/Space and identity:
rules/SRD_CC_v5.2.pdf; NOTICE. Actual scene and position consumers are separate.
"""
from copy import deepcopy

import pytest
from pydantic import ValidationError

from adventure import candidate_v8 as c8
from adventure.botanical_scene_declarations import MeasuredObjectDeclaration
from adventure.candidate_validation import CandidateError
from adventure.candidate_v8_validation import check_measured_declarations_v8, validate_candidate_v8
from adventure.composition_current import CompositionError, Package, Program, compose
from test_bm26b_contract import cabinet_package
from test_candidate import catalog
from test_candidate_v8 import as_v8


def declared_package():
    raw = as_v8(cabinet_package())
    raw['measured_scenes'] = [dict(location='room', encounter='encounter.probe',
        initial_deployment=dict(kind='existing_southern_formation',
            origin=dict(x=6, y=12), support_feet=0))]
    raw['object_placements'] = [dict(object='object.cabinet', location='room',
        encounter='encounter.probe', position=dict(x=5, y=10),
        footprint_w=1, footprint_h=1, support_feet=0, foot_feet=0,
        body_feet=5, solid=True, cover_degree='half', target_sample_offset_feet=5)]
    return raw


def checked(raw):
    ir = c8.Candidate.model_validate(raw)
    validate_candidate_v8(ir, catalog())
    return ir


def test_native_validation_and_composition_retain_only_typed_own_metadata():
    ir = checked(declared_package())
    before = ir.model_dump(mode='json')
    package = Package.of(ir, catalog())
    program = compose([package])
    assert isinstance(program, Program)
    assert ir.model_dump(mode='json') == before
    assert program.object_placements == ir.object_placements
    assert program.measured_scenes == ir.measured_scenes
    assert type(program.object_placements[0]) is MeasuredObjectDeclaration
    assert all(program.owner[key] == package.id for key in
               ('room', 'encounter.probe', 'object.cabinet'))
    assert not hasattr(program.object_placements[0], 'hp')
    assert not hasattr(program.measured_scenes[0], 'hero_positions')
    assert c8.Candidate.model_validate_json(ir.model_dump_json()) == ir


@pytest.mark.parametrize('mutate,reason', [
    (lambda r: r.update(object_placements=[]), 'explicit placement declaration'),
    (lambda r: r.update(measured_scenes=[]), 'matching own measured scene'),
    (lambda r: r['object_placements'][0].update(object='imported.object'), 'own authored object'),
    (lambda r: r['measured_scenes'][0].update(location='imported.room'), 'own location'),
    (lambda r: r['measured_scenes'][0].update(encounter='imported.encounter'), 'own encounter'),
    (lambda r: r['object_placements'][0].update(location='hub'), 'location/noise encounter'),
    (lambda r: r['object_placements'][0].update(position=dict(x=6, y=12)), 'reserved initial deployment'),
])
def test_actual_validator_refuses_missing_or_foreign_physical_owners(mutate, reason):
    raw = declared_package()
    mutate(raw)
    with pytest.raises(CandidateError, match=reason):
        checked(raw)


@pytest.mark.parametrize('table', ['measured_scenes', 'object_placements'])
def test_duplicate_declarations_refuse_before_composition(table):
    raw = declared_package()
    raw[table].append(deepcopy(raw[table][0]))
    with pytest.raises(CandidateError, match='duplicate own declaration'):
        checked(raw)


@pytest.mark.parametrize('gate', [check_measured_declarations_v8,
    lambda ir: validate_candidate_v8(ir, catalog()), lambda ir: Package.of(ir, catalog())])
def test_nested_model_copy_extra_storage_cannot_be_discarded_by_dump(gate):
    ir = checked(declared_package())
    bad = ir.object_placements[0].model_copy(update={'invented_hp': 99})
    ir.object_placements = [bad]
    before = deepcopy(ir)
    with pytest.raises(CandidateError, match='checked MeasuredObjectDeclaration'):
        gate(ir)
    assert ir == before and ir.object_placements[0].invented_hp == 99


def test_mutated_actual_package_is_rechecked_before_flattening():
    package = Package.of(checked(declared_package()), catalog())
    package.ir.object_placements.clear()
    with pytest.raises(CandidateError, match='explicit placement declaration'):
        compose([package])


@pytest.mark.parametrize('table', ['object_placements', 'measured_scenes'])
@pytest.mark.parametrize('injected', ['declared', 'empty', 'null'])
def test_mutated_legacy_package_cannot_publish_unchecked_physical_metadata(table, injected):
    from adventure.candidate_v6 import Candidate

    package = Package.of(Candidate.model_validate(cabinet_package()), catalog())
    declared = checked(declared_package())
    value = getattr(declared, table) if injected == 'declared' else [] if injected == 'empty' else None
    object.__setattr__(package.ir, table, value)
    before = deepcopy(package.ir.__dict__)
    with pytest.raises(CompositionError, match='native candidate8 packages'):
        compose([package])
    assert package.ir.__dict__ == before


@pytest.mark.parametrize('bad', [None, (), {}, False])
def test_empty_invalid_list_bypass_is_not_legacy_empty_metadata(bad):
    ir = checked(as_v8(cabinet_package()))
    ir = ir.model_copy(update={'measured_scenes': bad})
    with pytest.raises(CandidateError, match='actual declaration lists'):
        check_measured_declarations_v8(ir)


@pytest.mark.parametrize('field,value', [('body_feet', True), ('solid', 1),
    ('target_sample_offset_feet', 5.0), ('position', dict(x=5, y=10, altitude=0))])
def test_native_schema_retains_strict_nested_fields(field, value):
    raw = declared_package()
    raw['object_placements'][0][field] = value
    with pytest.raises(ValidationError):
        c8.Candidate.model_validate(raw)


def test_measured_metadata_survives_actual_transitive_dependency_composition():
    from campaign_packages import primary_package, undercastle_package
    from campaign_presentation_l2 import level_two_package

    opening, under, lower = primary_package(), undercastle_package(), level_two_package()
    raw = declared_package()
    raw['campaign'] = opening.ir.campaign
    gate = next(row for row in under.ir.locations if row.id == 'loc.bmu.gate')
    raw['extends'] = [dict(package=under.id, package_version=under.ir.package_version,
        sites=[], locations=[dict(id=gate.id, site=gate.site, name=gate.name.model_dump())])]
    package = Package.of(checked(raw), catalog())
    program = compose([opening, under, lower, package])
    assert program.owner[gate.site] == opening.id
    assert program.owner[gate.id] == under.id
    assert program.object_placements == package.ir.object_placements
    assert program.measured_scenes == package.ir.measured_scenes
    before = [p.ir.model_dump(mode='json') for p in program.packages]
    package.ir.measured_scenes[0] = package.ir.measured_scenes[0].model_copy(
        update={'location': gate.id})
    with pytest.raises(CandidateError, match='own location'):
        compose([opening, under, lower, package])
    assert [p.ir.model_dump(mode='json') for p in program.packages[:-1]] == before[:-1]
