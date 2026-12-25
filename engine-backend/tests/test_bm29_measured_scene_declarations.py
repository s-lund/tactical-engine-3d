"""Synthetic static declarations; no botanical import or runtime acceptance.

Source-v5 cabinet/arrival and G1 gallery; Creature Size/Space and source block
identities, rules/SRD_CC_v5.2.pdf; NOTICE. Body heights are authored conventions.
"""
from copy import deepcopy
import json

import pytest
from pydantic import ValidationError

from adventure.botanical_scene_declarations import (
    DeclarationCell, MeasuredObjectDeclaration, MeasuredSceneDeclaration,
    SouthernDeploymentDeclaration, scene_declaration_issues,
)
from adventure.candidate_v6 import AuthoredObject, Encounter, Location
from deployment import deployment_origin, party_spawn_slots


_EVIDENCE = [dict(source='source.synthetic', anchor='diagnostic only', derivation='authored')]


def _location(key='loc.bmb.herbarium'):
    return Location.model_validate(dict(id=key, evidence=_EVIDENCE, site='site.synthetic',
        name=dict(text_id='synthetic.name'), description=dict(fallback=dict(text_id='synthetic.description')),
        lighting='dark', map_layer='interior'))


def _encounter():
    links = [dict(id=f'link.synthetic.{x}', footprint=1, start=dict(x=x,y=3),
        end=dict(x=x,y=2), swept_columns=[x], vertical_feet=10, horizontal_feet=5,
        normal_cost_feet=25, climb_cost_feet=15, bidirectional=True) for x in (3,4,9,10)]
    links += [dict(id=f'link.synthetic.large{x}', footprint=2, start=dict(x=x,y=3),
        end=dict(x=x,y=1), swept_columns=[x,x+1], vertical_feet=10, horizontal_feet=10,
        normal_cost_feet=30, climb_cost_feet=20, bidirectional=True) for x in (3,9)]
    return Encounter.model_validate(dict(id='encounter.bmb.herbarium', evidence=_EVIDENCE,
        location='loc.bmb.herbarium', width=15, height=15, deployment='attacking', approach='S',
        trigger='explicit_confirmed_action', salvage='dead_actors_declared_gear_only',
        reward_event='reward.synthetic', reward_variant='variant.synthetic',
        recovery='explicit_precombat_campaign_and_party_checkpoint',
        combatants=[dict(actor=f'actor.synthetic.spider{x}', creature=dict(kind='srd', srd_ref='Giant Spider'),
            x=x, y=3, facing='S', recoverable_gear=[]) for x in (3,9)],
        geometry=dict(profile='uniform-stand-surfaces-v1', ceiling_feet=20, climb_links=links,
            surfaces=[dict(x=x,y=y,height_feet=10 if y<3 else 0)
                for x in range(15) for y in range(15) if y>=3 or 1<=x<=12],
            blocked_cells=[dict(x=x,y=y) for x in (0,13,14) for y in range(3)])))


def _object(key='object.bmb.herbarium_cabinet', location='loc.bmb.herbarium'):
    return AuthoredObject.model_validate(dict(id=key, evidence=_EVIDENCE, location=location,
        container='container.bmb.herbarium_cabinet', key_item='item.synthetic.key',
        key_source='source.synthetic.key', noise_encounter='encounter.bmb.herbarium',
        material='wood', armor_class=15, hp_max=10, immunities=['poison','psychic'], unlock_rounds=10))


def _placement_data():
    # User-approved Source geometry, separately from engine target sampling.
    return dict(object='object.bmb.herbarium_cabinet', location='loc.bmb.herbarium',
        encounter='encounter.bmb.herbarium', position=dict(x=5,y=10), footprint_w=1,
        footprint_h=1, support_feet=0, foot_feet=0, body_feet=5, solid=True,
        cover_degree='half', target_sample_offset_feet=5)


def _scene_data():
    return dict(location='loc.bmb.herbarium', encounter='encounter.bmb.herbarium',
        initial_deployment=dict(kind='existing_southern_formation', origin=dict(x=6,y=12), support_feet=0))


def _input():
    return dict(scenes=[MeasuredSceneDeclaration.model_validate(_scene_data())],
        placements=[MeasuredObjectDeclaration.model_validate(_placement_data())],
        locations=[_location()], encounters=[_encounter()], authored_objects=[_object()])


def test_source_cabinet_and_existing_arrival_are_static_only():
    data = _input()
    before = deepcopy(data)
    assert scene_declaration_issues(**data) == []
    assert data == before
    origin = deployment_origin(15,15,'attacking','S')
    assert origin == (6,12)
    assert party_spawn_slots(origin,'attacking','S') == [
        ((6,12),'N'), ((7,12),'N'), ((8,12),'N'), ((7,13),'N')]
    declaration = data['placements'][0]
    assert declaration.foot_feet + declaration.target_sample_offset_feet == 5
    assert declaration.foot_feet + declaration.body_feet == 5  # Excluded body top.
    # 'half' is an explicit diagnostic engine category, not a Source bonus.
    # Actual ray/body intersection and actual party admission are Root consumers.


@pytest.mark.parametrize('field', list(_placement_data()))
def test_every_object_field_is_required(field):
    row = _placement_data()
    row.pop(field)
    with pytest.raises(ValidationError):
        MeasuredObjectDeclaration.model_validate(row)


@pytest.mark.parametrize('field,value', [
    ('footprint_w',True), ('footprint_w',1.0), ('footprint_w','1'), ('footprint_w',0), ('footprint_w',9),
    ('footprint_h',9), ('support_feet',False), ('support_feet',0.0), ('support_feet',-5),
    ('support_feet',1), ('foot_feet',5), ('body_feet',True), ('body_feet',5.0), ('body_feet',0),
    ('body_feet',6), ('solid',1), ('solid','true'), ('target_sample_offset_feet',5.0),
    ('target_sample_offset_feet',True), ('target_sample_offset_feet',0), ('cover_degree','invented'),
    ('position',dict(x=True,y=10)), ('position',dict(x=5.0,y=10)),
    ('position',dict(x=-1,y=10)), ('position',dict(x=5,y=10,z=0)), ('object','Object.invalid'),
])
def test_object_scalars_and_voxels_are_strict(field,value):
    row = _placement_data()
    row[field] = value
    with pytest.raises(ValidationError):
        MeasuredObjectDeclaration.model_validate(row)


@pytest.mark.parametrize('model,data', [
    (MeasuredObjectDeclaration,dict(_placement_data(),hp=10)),
    (MeasuredSceneDeclaration,dict(_scene_data(),clock=0)),
    (SouthernDeploymentDeclaration,dict(kind='existing_southern_formation',origin=dict(x=6,y=12),support_feet=0,roster=[])),
])
def test_no_runtime_authority_fields(model,data):
    with pytest.raises(ValidationError):
        model.model_validate(data)


@pytest.mark.parametrize('field', list(_scene_data()))
def test_every_scene_field_is_required(field):
    data = _scene_data()
    data.pop(field)
    with pytest.raises(ValidationError):
        MeasuredSceneDeclaration.model_validate(data)


@pytest.mark.parametrize('field', ['kind','origin','support_feet'])
def test_every_deployment_field_is_required(field):
    data=_scene_data()
    data['initial_deployment'].pop(field)
    with pytest.raises(ValidationError):
        MeasuredSceneDeclaration.model_validate(data)


@pytest.mark.parametrize('change', [dict(kind=True), dict(kind='new_formation'),
    dict(support_feet=False),dict(support_feet=0.0),dict(support_feet=1),
    dict(origin=dict(x=6,y=12.0)), dict(origin=dict(x=6,y=12,z=0))])
def test_arrival_is_strict_and_frozen(change):
    data=_scene_data()
    data['initial_deployment'].update(change)
    with pytest.raises(ValidationError):
        MeasuredSceneDeclaration.model_validate(data)


def test_json_schema_and_roundtrip_expose_required_fields_without_defaults():
    for model,data in ((MeasuredObjectDeclaration,_placement_data()),(MeasuredSceneDeclaration,_scene_data())):
        schema = model.model_json_schema()
        assert set(schema['required']) == set(model.model_fields)
        assert schema['additionalProperties'] is False
        assert all('default' not in row for row in schema['properties'].values())
        instance=model.model_validate(data)
        assert model.model_validate_json(json.dumps(instance.model_dump())) == instance
        with pytest.raises(ValidationError):
            instance.location='loc.mutated'
    with pytest.raises(ValidationError):
        DeclarationCell(x=5,y=10).x=9


@pytest.mark.parametrize('table,key', [('locations','location'),('encounters','encounter'),('authored_objects','object')])
def test_imported_or_absent_rows_are_not_own_declarations(table,key):
    data=_input()
    data[table]=[]
    assert any('own' in issue for issue in scene_declaration_issues(**data))


@pytest.mark.parametrize('table', ['scenes','placements','locations','encounters','authored_objects'])
def test_duplicate_rows_refuse(table):
    data=_input()
    data[table].append(deepcopy(data[table][0]))
    assert any('duplicate' in issue for issue in scene_declaration_issues(**data))


@pytest.mark.parametrize('field,value,expected', [
    ('position',dict(x=15,y=10),'bounds'), ('position',dict(x=0,y=1),'bounds'),
    ('position',dict(x=5,y=2),'support'), ('footprint_h',6,'bounds'),
    ('footprint_w',8,'creature'), ('position',dict(x=6,y=12),'deployment'),
    ('position',dict(x=4,y=4),'creature'), ('body_feet',25,'ceiling'),
    ('location','loc.foreign','source owner'), ('encounter','encounter.foreign','source owner'),
])
def test_complete_placement_geometry_and_owner(field,value,expected):
    data=_input()
    row=_placement_data()
    row[field]=value
    if field=='footprint_w':
        row['position']=dict(x=0,y=4)  # Far edge, not merely origin, reaches spider.
    data['placements']=[MeasuredObjectDeclaration.model_validate(row)]
    assert any(expected in issue for issue in scene_declaration_issues(**data))


def test_supported_gallery_body_and_exact_ceiling_boundary():
    data=_input()
    row=_placement_data()
    row.update(position=dict(x=5,y=0),support_feet=10,foot_feet=10,body_feet=10)
    data['placements']=[MeasuredObjectDeclaration.model_validate(row)]
    assert scene_declaration_issues(**data)==[]
    row['body_feet']=15
    data['placements']=[MeasuredObjectDeclaration.model_validate(row)]
    assert any('body' in issue and 'ceiling' in issue for issue in scene_declaration_issues(**data))


def test_mixed_full_footprint_support_and_object_overlap_refuse():
    data=_input()
    row=_placement_data()
    row.update(position=dict(x=5,y=2),footprint_h=2)
    data['placements']=[MeasuredObjectDeclaration.model_validate(row)]
    assert any('uniform support' in issue for issue in scene_declaration_issues(**data))
    data=_input()
    row=_placement_data()
    row['object']='object.synthetic.second'
    data['placements'].append(MeasuredObjectDeclaration.model_validate(row))
    data['authored_objects'].append(_object(row['object']))
    assert any('object bodies overlap' in issue for issue in scene_declaration_issues(**data))


def test_origin_inside_bounds_does_not_admit_clipped_footprint():
    data=_input()
    row=_placement_data()
    row.update(position=dict(x=14,y=10),footprint_w=2)
    data['placements']=[MeasuredObjectDeclaration.model_validate(row)]
    assert any('full object footprint' in issue for issue in scene_declaration_issues(**data))


def test_nonsolid_flag_does_not_bypass_initial_body_overlap():
    data=_input()
    row=_placement_data()
    row.update(position=dict(x=4,y=4),solid=False)
    data['placements']=[MeasuredObjectDeclaration.model_validate(row)]
    assert any('initial creature body' in issue for issue in scene_declaration_issues(**data))


def test_declared_primary_and_noise_scene_bind_same_exact_encounter_geometry():
    data=_input()
    room='loc.synthetic.noise'
    data['locations'].append(_location(room))
    data['encounters'][0].noise_locations.append(room)
    scene=_scene_data()
    scene['location']=room
    data['scenes'].append(MeasuredSceneDeclaration.model_validate(scene))
    data['authored_objects']=[_object(location=room)]
    row=_placement_data()
    row['location']=room
    data['placements']=[MeasuredObjectDeclaration.model_validate(row)]
    assert scene_declaration_issues(**data)==[]
    data['encounters'][0].noise_locations=[]
    assert any('primary/noise' in issue for issue in scene_declaration_issues(**data))


@pytest.mark.parametrize('mutation,expected', [
    ('missing_placement','requires an explicit placement'), ('missing_scene','matching own'),
    ('origin','southern zone'), ('support','zone support'), ('approach','attacking/S'),
    ('duplicate_surface','duplicate surface'), ('partition','partition'),
    ('wall','duplicate surface'), ('climb_cost','costs disagree'), ('unknown_creature','unsupported measured'),
    ('tree_gallery','creature body exceeds ceiling'),
    ('clipped_enemy','full 2'), ('straddled_enemy','straddle'), ('overlap_enemy','footprints overlap'),
    ('deployment_enemy','reserved deployment'), ('duplicate_link','duplicate link'),
    ('swept_columns','actual vertical'),
])
def test_scene_boundaries_and_original_geometry_checks(mutation,expected):
    data=_input()
    encounter=data['encounters'][0]
    if mutation=='missing_placement': data['placements']=[]
    elif mutation=='missing_scene': data['scenes']=[]
    elif mutation in ('origin','support'):
        row=_scene_data()
        row['initial_deployment'][mutation if mutation=='origin' else 'support_feet']=(dict(x=7,y=12) if mutation=='origin' else 10)
        data['scenes']=[MeasuredSceneDeclaration.model_validate(row)]
    elif mutation=='approach': encounter.approach='N'
    elif mutation=='duplicate_surface': encounter.geometry.surfaces.append(deepcopy(encounter.geometry.surfaces[0]))
    elif mutation=='partition': encounter.geometry.surfaces.pop()
    elif mutation=='wall': encounter.geometry.blocked_cells.append(deepcopy(encounter.geometry.blocked_cells[0]))
    elif mutation=='climb_cost': encounter.geometry.climb_links[0].normal_cost_feet=30
    elif mutation=='unknown_creature': encounter.combatants[0].creature.srd_ref='Zombie'
    elif mutation=='tree_gallery':
        encounter.combatants[0].creature.srd_ref='Awakened Tree'
        encounter.combatants[0].x,encounter.combatants[0].y=5,0
        encounter.combatants[0].second_language='elvish'
    elif mutation=='clipped_enemy': encounter.combatants[0].x=14
    elif mutation=='straddled_enemy': encounter.combatants[0].y=2
    elif mutation=='overlap_enemy': encounter.combatants[0].x=9
    elif mutation=='deployment_enemy':
        encounter.combatants[0].x,encounter.combatants[0].y=6,12
    elif mutation=='duplicate_link': encounter.geometry.climb_links.append(deepcopy(encounter.geometry.climb_links[0]))
    elif mutation=='swept_columns': encounter.geometry.climb_links[0].swept_columns=[2]
    assert any(expected in issue for issue in scene_declaration_issues(**data))


@pytest.mark.parametrize('mutation', ['literal','cell','ceiling','surface','unknown_storage','raw_row','missing_geometry','missing_field'])
def test_mutated_model_or_list_contents_are_revalidated(mutation):
    data=_input()
    if mutation=='literal':
        data['placements'][0]=data['placements'][0].model_copy(update=dict(target_sample_offset_feet=5.0))
    elif mutation=='cell':
        object.__setattr__(data['placements'][0].position,'x',True)
    elif mutation=='ceiling': data['encounters'][0].geometry.ceiling_feet=20.0
    elif mutation=='surface': data['encounters'][0].geometry.surfaces[0].height_feet=10.0
    elif mutation=='unknown_storage':
        data['scenes'][0]=data['scenes'][0].model_copy(update=dict(hp=10))
    elif mutation=='raw_row': data['placements'][0]=_placement_data()
    elif mutation=='missing_geometry': del data['encounters'][0].__dict__['geometry']
    elif mutation=='missing_field': del data['placements'][0].__dict__['body_feet']
    assert scene_declaration_issues(**data)


def test_unmeasured_package_has_no_added_geometry_obligation():
    data=_input()
    data['scenes']=[]
    data['placements']=[]
    assert scene_declaration_issues(**data)==[]
