"""Genuine diagnostic Game/Program/Work; no generated Botanical or test doubles.

Other Creatures pp14-16, Fly133, Flying/Falling182, rules/SRD_CC_v5.2.pdf;
NOTICE. Source dimensions are authored, not inferred from creature Size.
"""
from copy import deepcopy
import json
import random

import pytest
from pydantic import ValidationError

from adventure import candidate_v8 as c8
from adventure.botanical_arena import build_botanical_arena
from adventure.botanical_scene_positions import (ScenePositionReceipt,HeroScenePosition,
    capture_scene_positions,initialize_scene_positions,validate_scene_positions,
    validate_stored_scene_receipt,NativeSceneReceipt,native_source_fingerprint,
    first_native_scene_receipt,capture_native_scene_receipt,validate_native_scene_receipt,
    native_combat_resources)
from adventure.district import DistrictSession,Work
from adventure.progression import apply_class_level
from game import GameSession
from game_authored_object_measured import MeasuredObjectPlacement
from game_botanical_scene_runtime import (BotanicalSceneRuntimeMixin,bind_scene_runtime,
    actual_fall_events,hydrate_campaign_fall_events)
from game_botanical_quiet import QuietGeometryOwner,refuse_airborne_departure
from models import CharacterDraft,CastAction,SettleCombatAction,Vec3
from srd.character import finalize_character
from test_candidate import action,catalog
from test_candidate_v8 import cache_package,validate
from test_bm26b_contract import geometry


def diagnostic(*,gallery=True):
    raw=cache_package()
    raw['actions'].append(action('battle.finish',
        [dict(op='resolve_encounter',encounter='encounter.probe',method='combat')],
        where='room',trigger='combat_resolved',encounter='encounter.probe'))
    raw['encounters'][0]['geometry']=geometry(gallery=gallery)
    raw['measured_scenes']=[dict(location='room',encounter='encounter.probe',
        initial_deployment=dict(kind='existing_southern_formation',origin=dict(x=6,y=12),support_feet=0))]
    raw['object_placements']=[dict(object='object.cabinet',location='room',encounter='encounter.probe',
        position=dict(x=5,y=10),footprint_w=1,footprint_h=1,support_feet=0,foot_feet=0,
        body_feet=5,solid=True,cover_degree='half',target_sample_offset_feet=5)]
    ir=validate(raw)
    records=[finalize_character(CharacterDraft(name=key,species_id='human',background_id='soldier',
        class_id=key),character_id=key) for key in ('fighter','sorcerer','cleric','rogue')]
    session=DistrictSession(ir,records,catalog=catalog(),rng=random.Random(27))
    state=session._work.state
    # Explicit precombat diagnostic State, not a played quest or earned L5.
    state.location='room'
    state.known_locations.add('room')
    state.visited_locations.discard('room')
    for key,unit in state.party.units.items():
        apply_class_level(unit,3)
        apply_class_level(unit,5)
        record=state.party.records[key]
        record.class_level,record.subclass=unit.class_level,unit.subclass
        record.hp,record.hp_max=unit.hp,unit.hp_max
    encounter=session.program.encounters[0]
    first=initialize_scene_positions(session.program,state,{},location='room',
        encounter_id=encounter.id,geometry=encounter.geometry,deployment='attacking',approach='S')
    state.visited_locations.add('room')
    state.mode,state.active_encounter='combat',encounter.id
    game=build_botanical_arena(session.program,state,session._work.rng,lambda key:session.texts[key].text)
    assert type(game) is GameSession
    declaration=ir.object_placements[0]
    placement=MeasuredObjectPlacement(object_id=declaration.object,location_id=declaration.location,
        encounter_id=declaration.encounter,position=(declaration.position.x,declaration.position.y),
        **{key:getattr(declaration,key) for key in ('footprint_w','footprint_h','support_feet','foot_feet',
            'body_feet','solid','cover_degree','target_sample_offset_feet')})
    game.bind_authored_objects(session.program,state,{placement.object_id:placement})
    game.bind_monster_web_state(session.program,state)
    session._work.game=game
    bind_scene_runtime(game,session.program,session._work)
    return session,session._work,game,first


def capture(session,work,game):
    context=game.botanical_context
    return capture_scene_positions(session.program,work,game,location=context.location,
        encounter_id=context.encounter_id,geometry=context.geometry)


def cast_actual_fly(game,*,target='fighter'):
    caster=game.units['sorcerer']
    game.deployment_pending,game.show_deployment_zone=False,False
    game._start_individual_turn(caster)
    game.selected_unit_id=caster.id
    slots=caster.spell_slots_3
    game.apply(CastAction(unit_id=caster.id,ability_id='fly',target_ids=[target],confirm=True))
    while game._pending is not None:
        game.apply(SettleCombatAction())
    assert caster.spell_slots_3==slots-1
    return caster,game.units[target]


def test_genuine_mro_and_combat_resource_owners_are_preserved():
    session,work,game,first=diagnostic()
    assert BotanicalSceneRuntimeMixin in GameSession.__mro__
    assert game.units is not work.state.party.units
    assert all(game.units[key] is not unit for key,unit in work.state.party.units.items())
    assert all(game.consumable_stock.characters[key] is not record
               for key,record in work.state.party.records.items())
    before,rng=deepcopy((work.state,game.units,game.consumable_stock.characters)),work.rng.getstate()
    receipt=capture(session,work,game)
    assert receipt.heroes==first.heroes
    assert work.rng.getstate()==rng
    assert (work.state,game.units,game.consumable_stock.characters)==before


def test_full_party_includes_living_hp0_and_dead_hero_positions():
    session,work,game,_=diagnostic()
    game.units['fighter'].hp=0
    game.units['rogue'].hp=0
    game.units['rogue'].dead=True
    receipt=capture(session,work,game)
    assert {row.hero_id for row in receipt.heroes}==set(work.state.party.units)
    assert len(receipt.heroes)==4


def test_strict_json_roundtrip_is_recursive_and_python_lists_refuse():
    session,work,game,_=diagnostic()
    receipt=capture(session,work,game)
    assert ScenePositionReceipt.model_validate_json(receipt.model_dump_json())==receipt
    raw=receipt.model_dump()
    raw['heroes']=list(raw['heroes'])
    with pytest.raises(ValidationError):
        ScenePositionReceipt.model_validate(raw)
    with pytest.raises(ValidationError):
        receipt.heroes[0].x=2


@pytest.mark.parametrize('value',[True,2.0,'2',None,1,3])
def test_receipt_version_is_an_actual_integer_successor(value):
    session,work,game,_=diagnostic()
    raw=capture(session,work,game).model_dump()
    raw['version']=value
    with pytest.raises(ValidationError):
        ScenePositionReceipt.model_validate(raw)


@pytest.mark.parametrize('field,value',[
    ('x',True),('x',6.0),('x','6'),('x',-1),('y',float('nan')),('y',float('inf')),
    ('z',0.0),('z',False),('z',1),('support_feet',False),('absolute_feet',0.0),
    ('mode','hover'),('facing','up'),('object_support',{}),
])
def test_spatial_scalars_and_required_support_are_strict(field,value):
    session,work,game,_=diagnostic()
    raw=capture(session,work,game).heroes[0].model_dump()
    raw[field]=value
    with pytest.raises(ValidationError):
        HeroScenePosition.model_validate(raw)


@pytest.mark.parametrize('change',[
    dict(geometry_sha256='0'*64),dict(source_sha256='0'*64),dict(location='hub'),
    dict(encounter_id='missing'),dict(heroes=()),
])
def test_bypassed_or_stale_receipt_refuses_before_spending(change):
    session,work,game,_=diagnostic()
    receipt=capture(session,work,game).model_copy(update=change)
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    with pytest.raises(ValueError):
        validate_scene_positions(receipt,session.program,work.state,location='room',
            encounter_id='encounter.probe',geometry=game.botanical_context.geometry,game=game)
    assert (work.state,game.units)==before and work.rng.getstate()==rng


def test_missing_duplicate_out_ofbounds_and_voluntary_overlap_are_refused():
    session,work,game,_=diagnostic()
    receipt=capture(session,work,game)
    for rows in (receipt.heroes[:-1],(receipt.heroes[0],)*4,
                 (receipt.heroes[0].model_copy(update={'x':15}),*receipt.heroes[1:])):
        bad=receipt.model_copy(update={'heroes':rows})
        with pytest.raises(ValueError):
            validate_scene_positions(bad,session.program,work.state,location='room',
                encounter_id='encounter.probe',geometry=game.botanical_context.geometry)
    game.units['fighter'].position=game.units['cleric'].position.model_copy()
    with pytest.raises(ValueError,match='unproven_voluntary_overlap'):
        capture(session,work,game)


def test_first_entry_is_pure_and_visited_absence_never_resets_formation():
    session,work,game,first=diagnostic()
    before,rng=deepcopy(work.state),work.rng.getstate()
    assert [(r.x,r.y,r.facing) for r in first.heroes]==[
        (6,12,'N'),(7,12,'N'),(8,12,'N'),(7,13,'N')]
    with pytest.raises(ValueError,match='explicit_migration'):
        initialize_scene_positions(session.program,work.state,{},location='room',
            encounter_id='encounter.probe',geometry=game.botanical_context.geometry,
            deployment='attacking',approach='S')
    assert work.state==before and work.rng.getstate()==rng


def test_actual_capture_refuses_wrong_work_game_rng_or_context():
    session,work,game,_=diagnostic()
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    wrong=Work(work.state,random.Random(27),game)
    with pytest.raises(ValueError,match='actual_current_work_game_rng'):
        capture(session,wrong,game)
    work.game=None
    with pytest.raises(ValueError,match='actual_current_work_game_rng'):
        capture(session,work,game)
    work.game=game
    assert (work.state,game.units)==before and work.rng.getstate()==rng


def test_genuine_cast_source_is_needed_for_airborne_capture():
    session,work,game,_=diagnostic()
    caster,target=cast_actual_fly(game)
    target.movement_mode,target.flight_altitude_feet='flight',5
    receipt=capture(session,work,game)
    assert next(row for row in receipt.heroes if row.hero_id==target.id).absolute_feet==5
    with pytest.raises(ValueError,match='actual_movement_mode_mismatch|airborne_actual_frame'):
        validate_scene_positions(receipt,session.program,work.state,location='room',
            encounter_id='encounter.probe',geometry=game.botanical_context.geometry)
    caster.concentration_rounds_left=0
    with pytest.raises(ValueError,match='actual_owned_flight'):
        capture(session,work,game)


def test_genuine_short_fall_overlap_is_recorded_and_separation_clears_it():
    session,work,game,_=diagnostic()
    caster,target=cast_actual_fly(game)
    target.position=game.units['cleric'].position.model_copy()
    target.movement_mode,target.flight_altitude_feet='flight',5
    caster.concentration_rounds_left=0
    rng,hp=work.rng.getstate(),target.hp
    result=game._settle_lost_flight()[0]
    assert result.drop_feet==5 and result.overlapping_ids==('cleric',)
    assert target.hp==hp and work.rng.getstate()==rng
    receipt=capture(session,work,game)
    assert len(receipt.forced_falls)==1
    validate_stored_scene_receipt(receipt,session.program,work.state,location='room',
        encounter_id='encounter.probe',geometry=game.botanical_context.geometry)
    with pytest.raises(ValueError,match='actual_restore'):
        validate_scene_positions(receipt,session.program,work.state,location='room',
            encounter_id='encounter.probe',geometry=game.botanical_context.geometry)
    # A genuine later diagnostic position is separate; no helper teleports.
    target.position=Vec3(x=6,y=11,z=0)
    assert capture(session,work,game).forced_falls==()
    assert actual_fall_events(game,session.program,work.state)==()


def test_raw_receipt_cannot_mint_campaign_fall_provenance():
    session,work,game,_=diagnostic()
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    with pytest.raises(ValueError,match='actual_campaign_record'):
        hydrate_campaign_fall_events(game,session,work,{'snapshot':{}})
    assert (work.state,game.units)==before and work.rng.getstate()==rng


def test_old_native_missing_consumer_and_airborne_departure_stay_refused():
    session,work,game,_=diagnostic()
    state=deepcopy(work.state)
    state.mode,state.active_encounter='explore',None
    quiet=Work(state,random.Random(27))
    if not hasattr(state,'scene_positions'):
        with pytest.raises(ValueError,match='state8_receipts_consumer'):
            QuietGeometryOwner(quiet,session.program)
    state.party.units['fighter'].movement_mode='flight'
    state.party.units['fighter'].flight_altitude_feet=5
    before,rng=deepcopy(state),quiet.rng.getstate()
    with pytest.raises(ValueError,match='actual_landing'):
        refuse_airborne_departure(state)
    assert state==before and quiet.rng.getstate()==rng


def native_snapshot(session,work,game):
    context=game.botanical_context
    units=tuple(unit.model_copy(deep=True) for _,unit in sorted(game.units.items())
                if unit.controller=='ai' and not unit.dead)
    dead_bodies=tuple(unit.model_copy(deep=True) for _,unit in sorted(game.units.items())
                      if unit.controller=='ai' and unit.dead)
    return NativeSceneReceipt(version=1,location=context.location,encounter_id=context.encounter_id,
        source_sha256=native_source_fingerprint(session.program,work.state,location=context.location,
            encounter_id=context.encounter_id,geometry=context.geometry),
        elapsed_rounds=work.state.elapsed_rounds,origin='settled_arena',units=units,dead_bodies=dead_bodies)


def test_complete_native_snapshots_are_json_strict_and_preserve_real_spent_hp():
    from srd.dice import Dice
    session,work,game,_=diagnostic()
    native=next(unit for unit in game.units.values() if unit.controller=='ai')
    hp=native.hp
    game._hurt(native,3,Dice(work.rng))
    assert native.hp==hp-3
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    receipt=native_snapshot(session,work,game)
    restored=NativeSceneReceipt.model_validate_json(receipt.model_dump_json())
    assert restored==receipt and restored.units[0] is not native
    assert all(set(row)==set(type(native).model_fields)
               for row in json.loads(receipt.model_dump_json())['units'])
    assert next(unit for unit in restored.units if unit.id==native.id).stat_block==native.stat_block
    assert all(getattr(next(unit for unit in restored.units if unit.id==native.id),key)==getattr(native,key)
               for key in ('unlit_cells','obscured_cells','lightly_obscured_cells','terrain_cover',
                           'stat_block','species_id'))
    assert next(unit for unit in restored.units if unit.id==native.id).hp==hp-3
    assert (work.state,game.units)==before and work.rng.getstate()==rng
    raw=json.loads(receipt.model_dump_json())
    del raw['units'][0]['spell_slots_3']
    with pytest.raises(ValidationError,match='incomplete_unit_snapshot'):
        NativeSceneReceipt.model_validate_json(json.dumps(raw))
    raw=json.loads(receipt.model_dump_json())
    del raw['units'][0]['stat_block']
    with pytest.raises(ValidationError,match='incomplete_unit_snapshot'):
        NativeSceneReceipt.model_validate_json(json.dumps(raw))
    raw=receipt.model_dump()
    raw['units']=list(raw['units'])
    with pytest.raises(ValidationError):
        NativeSceneReceipt.model_validate(raw)


@pytest.mark.parametrize('field',['unlit_cells','obscured_cells','lightly_obscured_cells',
                                 'terrain_cover','stat_block','species_id'])
def test_native_json_requires_each_explicitly_retained_unit_field(field):
    session,work,game,_=diagnostic()
    raw=json.loads(native_snapshot(session,work,game).model_dump_json())
    del raw['units'][0][field]
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    with pytest.raises(ValidationError,match='incomplete_unit_snapshot'):
        NativeSceneReceipt.model_validate_json(json.dumps(raw))
    assert (work.state,game.units)==before and work.rng.getstate()==rng


@pytest.mark.parametrize('change',['missing_x','missing_y','missing_z','extra_geometry'])
def test_native_json_requires_complete_closed_nested_actual_position(change):
    session,work,game,_=diagnostic()
    raw=json.loads(native_snapshot(session,work,game).model_dump_json())
    position=raw['units'][0]['position']
    if change.startswith('missing_'):
        del position[change.removeprefix('missing_')]
    else:
        position['invented_support']=5
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    with pytest.raises(ValidationError):
        NativeSceneReceipt.model_validate_json(json.dumps(raw))
    assert (work.state,game.units)==before and work.rng.getstate()==rng


def _native_nested_snapshot(*, dead=False):
    """Populate typed snapshot fields on the actual native owner; no cast claim."""
    from models import AreaEffect, SpellSelection, UnitEffectView, Vec2
    from srd.dice import Dice
    session,work,game,_=diagnostic()
    native=next(unit for unit in game.units.values() if unit.controller=='ai')
    native.effects=[UnitEffectView(id='snapshot.effect',label='Snapshot effect',
        detail='Retained diagnostic metadata',remaining_rounds=2,icon=None,color=None)]
    native.spell_selection=SpellSelection(cantrips=['fire_bolt'],prepared=['shield'])
    native.area_effects=[AreaEffect(id='snapshot.area',ability_id='snapshot.effect',
        source_id=native.id,origin=Vec2(x=1,y=2),tiles=[Vec2(x=1,y=2)],slot_level=1,
        triggered={'actor.with.dynamic.key':3},burning_tiles={})]
    native.feature_uses={'native.dynamic.feature':2,'exhausted.dynamic.feature':0}
    native.spell_modifiers={'dynamic.spell':{'source':'retained','uses':1}}
    if dead:
        game._hurt(native,native.hp+native.hp_max,Dice(work.rng))
        assert native.dead and native.hp==0
    return session,work,game,native,native_snapshot(session,work,game)


@pytest.mark.parametrize('mode',['json','python'])
@pytest.mark.parametrize('dead',[False,True])
@pytest.mark.parametrize('path,change',[
    (('effects',0,'detail'),'missing'),
    (('effects',0,'remaining_rounds'),'missing'),
    (('effects',0,'invented_duration'),'extra'),
    (('spell_selection','prepared'),'missing'),
    (('spell_selection','spellbook'),'missing'),
    (('spell_selection','invented_pool'),'extra'),
    (('area_effects',0,'triggered'),'missing'),
    (('area_effects',0,'burning_tiles'),'missing'),
    (('area_effects',0,'invented_owner'),'extra'),
])
def test_native_requires_closed_complete_nested_effect_and_resource_models(mode,dead,path,change):
    session,work,game,native,receipt=_native_nested_snapshot(dead=dead)
    raw=(json.loads(receipt.model_dump_json()) if mode=='json' else receipt.model_dump())
    row=next(unit for unit in raw['dead_bodies' if dead else 'units'] if unit['id']==native.id)
    parent=row
    for key in path[:-1]:
        parent=parent[key]
    if change=='missing':
        del parent[path[-1]]
    else:
        parent[path[-1]]=1
    before,rng=deepcopy((work.state,game.units,receipt)),work.rng.getstate()
    with pytest.raises(ValidationError,match='incomplete_nested_unit_snapshot'):
        if mode=='json':
            NativeSceneReceipt.model_validate_json(json.dumps(raw))
        else:
            NativeSceneReceipt.model_validate(raw)
    assert (work.state,game.units,receipt)==before and work.rng.getstate()==rng


@pytest.mark.parametrize('mode',['json','python'])
@pytest.mark.parametrize('dead',[False,True])
def test_native_complete_nested_models_keep_valid_dynamic_mapping_keys(mode,dead):
    session,work,game,native,receipt=_native_nested_snapshot(dead=dead)
    before,rng=deepcopy((work.state,game.units,receipt)),work.rng.getstate()
    restored=(NativeSceneReceipt.model_validate_json(receipt.model_dump_json()) if mode=='json'
              else NativeSceneReceipt.model_validate(receipt.model_dump()))
    assert restored==receipt
    retained=next(unit for unit in restored.dead_bodies if unit.id==native.id) if dead else next(
        unit for unit in restored.units if unit.id==native.id)
    assert retained is not native
    assert retained.feature_uses==native.feature_uses
    assert retained.spell_modifiers==native.spell_modifiers
    assert retained.area_effects[0].triggered=={'actor.with.dynamic.key':3}
    assert (work.state,game.units,receipt)==before and work.rng.getstate()==rng


def test_genuine_native_death_snapshot_preserves_complete_dead_geometry_only():
    from srd.dice import Dice
    session,work,game,_=diagnostic()
    native=next(unit for unit in game.units.values() if unit.controller=='ai')
    game._hurt(native,native.hp+native.hp_max,Dice(work.rng))
    assert native.dead and native.hp==0
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    receipt=native_snapshot(session,work,game)
    restored=NativeSceneReceipt.model_validate_json(receipt.model_dump_json())
    retained=next(unit for unit in restored.dead_bodies if unit.id==native.id)
    assert retained is not native and retained==native
    assert retained.occupied_cells()==native.occupied_cells()
    assert retained.stat_block==native.stat_block and retained.dead and retained.hp==0
    assert native.id not in {unit.id for unit in restored.units}
    assert all(set(row)==set(type(native).model_fields)
               for row in json.loads(receipt.model_dump_json())['dead_bodies'])
    assert (work.state,game.units)==before and work.rng.getstate()==rng
    # This is genuine death + strict snapshot proof. Source-owned capture,
    # canonical quiet hydration and complete frame comparisons remain separate.


@pytest.mark.parametrize('field,value',[('version',True),('version',1.0),('version','1'),
                                      ('elapsed_rounds',True),('elapsed_rounds',1.0),
                                      ('elapsed_rounds',-1),('origin','source_reset')])
def test_native_receipt_header_has_no_coercion_or_reset_origin(field,value):
    session,work,game,_=diagnostic()
    raw=native_snapshot(session,work,game).model_dump()
    raw[field]=value
    with pytest.raises(ValidationError):
        NativeSceneReceipt.model_validate(raw)


def test_native_receipts_refuse_players_dead_extra_storage_and_nonfinite_fields():
    session,work,game,_=diagnostic()
    receipt=native_snapshot(session,work,game)
    player=game.units['fighter'].model_copy(deep=True)
    native=receipt.units[0].model_copy(deep=True)
    dead=native.model_copy(update={'dead':True,'hp':0})
    extra=native.model_copy(deep=True)
    extra.__dict__['invented_owner']=True
    invalid=native.model_copy(deep=True)
    invalid.__dict__['hp']=float('inf')
    for units in ((player,),(dead,),(extra,),(invalid,),(native,native)):
        raw=receipt.model_dump()
        raw['units']=units
        with pytest.raises((ValidationError,ValueError)):
            NativeSceneReceipt.model_validate(raw)


def test_actual_native_capture_is_separate_from_party_and_refuses_missing_state8():
    from srd.dice import Dice
    session,work,game,_=diagnostic()
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    with pytest.raises(ValueError,match='actual_settled_arena'):
        capture_native_scene_receipt(session.program,work,game)
    assert (work.state,game.units)==before and work.rng.getstate()==rng
    if 'native_scene_receipts' not in type(work.state).model_fields:
        with pytest.raises(ValueError,match='state8_table_required'):
            first_native_scene_receipt(session.program,work.state)
        assert (work.state,game.units)==before and work.rng.getstate()==rng
        return  # Historical focused stage proves refusal only, not State8 admission.
    native=next(unit for unit in game.units.values() if unit.controller=='ai')
    game._hurt(native,3,Dice(work.rng))
    # A genuine diagnostic defeat leaves surviving native HP spent. Actual
    # damage/death/terminal consumers supply the result, not a success flag.
    for unit in [game.units[key] for key in work.state.party.units]:
        game._hurt(unit,unit.hp+unit.hp_max,Dice(work.rng))
        game._remove_dead(unit.id)
    game.deployment_pending,game.show_deployment_zone=False,False
    game._check_combat_over()
    from adventure.district_combat import resolved
    assert game.combat_wiped and resolved(game)
    before,rng=deepcopy((work.state,game.units)),work.rng.getstate()
    receipt=capture_native_scene_receipt(session.program,work,game)
    assert {unit.id for unit in receipt.units}.isdisjoint(work.state.party.units)
    assert all(game.units[unit.id] is not unit for unit in receipt.units)
    assert (work.state,game.units)==before and work.rng.getstate()==rng
    work.state.native_scene_receipts[receipt.location]=receipt
    with pytest.raises(ValueError,match='actual_retired_combat_start_owner'):
        native_combat_resources(session.program,work)
    work.game=None  # The actual capture already completed; no active arena hydration.
    copies=native_combat_resources(session.program,work)
    assert copies==receipt.units and all(a is not b for a,b in zip(copies,receipt.units,strict=True))
    work.state.mode='explore'
    work.game=game
    with pytest.raises(ValueError,match='actual_combat_capture_owner'):
        capture_native_scene_receipt(session.program,work,game)


def test_source_first_native_creation_never_resets_visited_or_resolved_resources():
    session,work,game,_=diagnostic()
    if 'native_scene_receipts' not in type(work.state).model_fields:
        with pytest.raises(ValueError,match='state8_table_required'):
            first_native_scene_receipt(session.program,work.state)
        return  # The actual successor integration run must exercise the branch below.
    with pytest.raises(ValueError,match='explicit_migration'):
        first_native_scene_receipt(session.program,work.state)
    work.state.mode,work.state.active_encounter='explore',None
    work.state.visited_locations.remove('room')
    before,rng=deepcopy(work.state),work.rng.getstate()
    receipt=first_native_scene_receipt(session.program,work.state)
    assert receipt.origin=='source_first_entry'
    assert (work.state,work.rng.getstate())==(before,rng)
    work.state.native_scene_receipts['room']=receipt
    work.state.visited_locations.add('room')
    assert first_native_scene_receipt(session.program,work.state) is receipt
    work.state.native_scene_receipts.clear()
    work.state.visited_locations.remove('room')
    work.state.encounters['encounter.probe']='resolved'
    with pytest.raises(ValueError,match='cannot_recreate_spent'):
        first_native_scene_receipt(session.program,work.state)


def test_native_elapsed_snapshot_refuses_paused_conditions_before_any_mutation():
    session,work,game,_=diagnostic()
    if 'native_scene_receipts' not in type(work.state).model_fields:
        with pytest.raises(ValueError,match='state8_table_required'):
            validate_native_scene_receipt(native_snapshot(session,work,game),session.program,
                work.state,location='room',encounter_id='encounter.probe',geometry=game.botanical_context.geometry)
        return
    receipt=native_snapshot(session,work,game)
    receipt.units[0].timed_conditions['poisoned']=2
    work.state.elapsed_rounds+=1
    before,rng=deepcopy((work.state,receipt)),work.rng.getstate()
    with pytest.raises(ValueError,match='actual_elapsed_condition_consumer'):
        validate_native_scene_receipt(receipt,session.program,work.state,location='room',
            encounter_id='encounter.probe',geometry=game.botanical_context.geometry)
    assert (work.state,receipt)==before and work.rng.getstate()==rng



def _literal_seven_record():
    from models import SCHEMA12_RECORD_DEFAULTS, SCHEMA12_UNIT_DEFAULTS, SCHEMA14_UNIT_DEFAULTS, SCHEMA15_ITEM_STACK_DEFAULTS
    from test_bm26a_persistence import complete_record
    value=complete_record()
    for checkpoint in (value.snapshot,value.precombat):
        hero=next(iter(checkpoint.state.party.units.values()))
        hero.hp=1
        checkpoint.state.party.records[hero.id].hp=1
        hero.spell_slots_1=hero.spell_slots_2=hero.spell_slots_3=0
        hero.sorcerous_restoration_used=True
    from adventure.campaign_state import SCHEMA13_STATE_DEFAULTS, SCHEMA15_STATE_DEFAULTS
    raw=json.loads(value.model_dump_json())
    raw['schema_version']=7
    for key in ('snapshot','precombat'):
        assert raw[key]['state'].pop('scene_positions')=={}
        assert raw[key]['state'].pop('native_scene_receipts')=={}
        for field in SCHEMA13_STATE_DEFAULTS:
            raw[key]['state'].pop(field, None)
        for field in SCHEMA15_STATE_DEFAULTS:
            raw[key]['state'].pop(field, None)
        for hero_row in raw[key]['state']['party']['units'].values():
            for field in SCHEMA12_UNIT_DEFAULTS:
                hero_row.pop(field, None)
            for field in SCHEMA14_UNIT_DEFAULTS:
                hero_row.pop(field, None)
        for rec_row in raw[key]['state']['party']['records'].values():
            for field in SCHEMA12_RECORD_DEFAULTS:
                rec_row.pop(field, None)
            for stack in rec_row.get('carried', ()):
                for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                    stack.pop(field, None)
    return value,raw


def test_explicit_seven_to_eight_adds_only_scene_tables_preserving_complete_snapshots():
    from adventure import campaign_state as cs
    value,seven=_literal_seven_record()
    before=deepcopy(seven)
    expected=deepcopy(seven)
    expected['schema_version']=8
    expected['migrations']=[*seven['migrations'],cs.RECORD_V7_TO_V8]
    for key in ('snapshot','precombat'):
        expected[key]['state']['scene_positions']={}
        expected[key]['state']['native_scene_receipts']={}
    actual=cs._v7_to_v8(seven)
    assert actual==expected and seven==before
    assert actual['snapshot']['rng']==seven['snapshot']['rng']
    assert actual['precombat']['rng']==seven['precombat']['rng']
    assert cs.CampaignRecord.model_validate_json(json.dumps(seven))==cs.CampaignRecord.model_validate_json(json.dumps(expected))
    # Every resource and native provenance field is included in the complete
    # before/after comparison; the two empty tables confer no visited authority.


@pytest.mark.parametrize('checkpoint',['snapshot','precombat'])
@pytest.mark.parametrize('field',['scene_positions','native_scene_receipts'])
def test_current_nine_missing_scene_table_refuses_store_without_repair(tmp_path,checkpoint,field):
    from adventure.campaign_store import CampaignStore
    from storage_records import RecordUnavailable
    from test_campaign_store import payload,replace_payload
    value,_=_literal_seven_record()
    store=CampaignStore(tmp_path)
    store.create(value)
    data=json.loads(value.model_dump_json())
    del data[checkpoint]['state'][field]
    raw=json.dumps(data)
    replace_payload(store,value.id,raw)
    with pytest.raises(RecordUnavailable):
        store.get(value.id)
    assert payload(store,value.id)==raw
    updated=value.model_copy(deep=True)
    updated.revision+=1
    updated.snapshot.state.revision+=1
    with pytest.raises(RecordUnavailable):
        store.put(updated,expected_revision=value.revision)
    assert payload(store,value.id)==raw


@pytest.mark.parametrize('checkpoint',['snapshot','precombat'])
@pytest.mark.parametrize('field',['scene_positions','native_scene_receipts'])
def test_seven_future_scene_field_refuses_before_any_repair(checkpoint,field):
    from adventure.campaign_state import CampaignRecord
    _,raw=_literal_seven_record()
    raw[checkpoint]['state'][field]={}
    before=deepcopy(raw)
    with pytest.raises(ValueError,match='invalid_v7_campaign_state'):
        CampaignRecord.model_validate_json(json.dumps(raw))
    assert raw==before



def test_manual_digest_eight_keeps_literal_seven_shape_only_when_new_tables_are_empty():
    from adventure.campaign_state import SCHEMA13_STATE_DEFAULTS, SCHEMA15_STATE_DEFAULTS
    from campaign_manual_saves import ManualSave,_legacy_shape
    from models import SCHEMA12_RECORD_DEFAULTS, SCHEMA12_UNIT_DEFAULTS, SCHEMA14_UNIT_DEFAULTS, SCHEMA15_ITEM_STACK_DEFAULTS
    from test_bm26a_persistence import complete_record
    value=complete_record()
    # Simulate a genuine migrated v7/v8 record where Schema-12 fields hold their
    # migration defaults (non-empty Schema-12 level_choices must remain hashed).
    for unit in value.snapshot.state.party.units.values():
        unit.level_choices = {}
    current=value.snapshot.state.model_dump(mode='python')
    literal_eight=deepcopy(current)
    for field in SCHEMA13_STATE_DEFAULTS:
        literal_eight.pop(field, None)
    for field in SCHEMA15_STATE_DEFAULTS:
        literal_eight.pop(field, None)
    for hero_row in literal_eight['party']['units'].values():
        for field in SCHEMA12_UNIT_DEFAULTS:
            hero_row.pop(field, None)
        for field in SCHEMA14_UNIT_DEFAULTS:
            hero_row.pop(field, None)
    for rec_row in literal_eight['party']['records'].values():
        for field in SCHEMA12_RECORD_DEFAULTS:
            rec_row.pop(field, None)
        for stack in rec_row.get('carried', ()):
            for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                stack.pop(field, None)
    literal_seven=deepcopy(literal_eight)
    assert literal_seven.pop('scene_positions')=={}
    assert literal_seven.pop('native_scene_receipts')=={}
    assert _legacy_shape(deepcopy(current),7)==literal_seven
    assert _legacy_shape(deepcopy(current),8)==literal_eight
    assert _legacy_shape(deepcopy(current),15)==current
    assert ManualSave.model_fields['version'].default==15
    for field in ('scene_positions','native_scene_receipts'):
        # Pure digest fault input, never admitted scene authority. Nonempty new
        # data remains hashed, so it cannot be hidden under any earlier version.
        changed=deepcopy(current)
        changed[field]['phantom']={'diagnostic':'must_remain_hashed'}
        assert _legacy_shape(changed,7)[field]==changed[field]
    assert current==value.snapshot.state.model_dump(mode='python')
