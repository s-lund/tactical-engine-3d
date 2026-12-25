"""Ignored actual production joins; public classes, real paid Fly/native action.

Synthetic starting level/turn/positions only; no earned/registered acceptance.
Giant Spider351, Fly133, Web174, rules/SRD_CC_v5.2.pdf; NOTICE.
"""
from copy import deepcopy
import random

import pytest

from adventure.botanical_runtime_bodies import runtime_body_facts
from adventure.botanical_effect_volumes import runtime_flight_frame
from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_reachable
from adventure.progression import apply_class_level
from adventure.district import DistrictSession
from game import GameSession
from game_authored_object_attack import AuthoredObjectAttackMixin
from game_botanical_scene_runtime import BotanicalSceneRuntimeMixin
from game_c5_flight import C5FlightMixin
from game_monster_web import MonsterWebMixin, MonsterWebObject
from game_monster_web_measured import (measured_native_distance, measured_native_sight_points,
    validate_measured_native_records)
from models import (AreaEffect, CastAction, EndTurnAction, FlightMoveAction,
                    CharacterDraft, SettleCombatAction, SettleMoveAction, Vec2, Vec3)
from srd.character import finalize_character
from srd.dice import Dice
from srd.dice import ability_modifier
from srd.spell_access import grant_selection
from test_bm29a_arena import active, build
from test_candidate import catalog


def ready(*, gallery=True, barrier=None, mixed_native=False,dual_fly_casters=False):
    host,state=active(gallery=gallery)
    if dual_fly_casters:
        # Real saved-character choices; IDs are diagnostic, not class policy.
        records=[finalize_character(CharacterDraft(name=key,species_id='human',
            background_id='soldier',class_id='sorcerer' if key=='cleric' else key),character_id=key)
            for key in ('fighter','sorcerer','cleric','rogue')]
        host=DistrictSession(host.ir,records,catalog=catalog(),rng=random.Random(17))
        state=host.state
        state.location='room'
        state.visited_locations.add('room')
        state.known_locations.add('room')
        state.mode,state.active_encounter='combat','encounter.probe'
    if mixed_native:
        tree=active(tree=True)[0].program.encounters[0].combatants[0]
        host.program.encounters[0].combatants[1]=tree.model_copy(
            update=dict(actor='enemy.other',x=10,y=7),deep=True)
    if barrier is not None:
        # Explicit synthetic source declaration; frozen pure frames unchanged.
        geometry=host.program.encounters[0].geometry
        raw=geometry.model_dump()
        if barrier=='support':
            for row in raw['surfaces']:
                if row['x']==7 and row['y']<10:row['height_feet']=10
        else:
            assert barrier=='wall'
            raw['surfaces']=[row for row in raw['surfaces'] if row['x']!=7 or row['y']>=10]
            raw['blocked_cells'].extend(dict(x=7,y=y) for y in range(10))
        host.program.encounters[0].geometry=type(geometry).model_validate(raw)
    for key,unit in state.party.units.items():
        apply_class_level(unit,3)
        apply_class_level(unit,5)
        record=state.party.records[key]
        record.class_level,record.subclass=unit.class_level,unit.subclass
        record.hp,record.hp_max=unit.hp,unit.hp_max
        if key=='sorcerer' or dual_fly_casters and key=='cleric':
            unit.spell_selection.prepared.append('fly')
            if 'fire_bolt' not in unit.spell_selection.cantrips:
                unit.spell_selection.cantrips.append('fire_bolt')
            record.spell_selection=unit.spell_selection.model_copy(deep=True)
            grant_selection(unit)
    game=build(host,state)
    positions={'fighter':(3,3),'sorcerer':(3,4),'cleric':(12,12),'rogue':(13,12),
               'enemy':(5,7),'enemy.other':(10,7)}
    if barrier is not None:
        positions.update(fighter=(9,4),sorcerer=(10,5),enemy=(4,4),**{'enemy.other':(12,8)})
    for key,(x,y) in positions.items():game.units[key].position=Vec3(x=x,y=y)
    game.deployment_pending=False
    game.rng.seed(2)  # Genuine first player turn; no AI playback is discarded.
    game._roll_initiative()
    assert game._pending is None
    game.initiative_ties=[]
    game.initiative_order=['fighter','enemy','sorcerer','cleric','rogue','enemy.other']
    game.initiative_index=2
    game.round_number=1
    caster=game.units['sorcerer']
    game._start_individual_turn(caster)
    game.selected_unit_id=caster.id
    game.bind_monster_web_state(host.program,state)
    assert type(game) is GameSession
    from game import _GameSessionBase
    from game_action_dispatch import INTERCEPTOR_HOOKS
    from game_botanical_support_actions import BotanicalSupportActionMixin
    from game_botanical_support_flight import BotanicalSupportFlightMixin
    assert GameSession.apply is _GameSessionBase.apply
    assert all("apply" not in cls.__dict__ for cls in (
        BotanicalSupportFlightMixin, BotanicalSupportActionMixin,
        BotanicalSceneRuntimeMixin, AuthoredObjectAttackMixin))
    assert INTERCEPTOR_HOOKS[:4] == (
        "_intercept_botanical_support_flight_action",
        "_intercept_botanical_support_action",
        "_intercept_botanical_scene_runtime_action",
        "_intercept_authored_object_action",
    )
    assert GameSession._intercept_botanical_support_flight_action is BotanicalSupportFlightMixin._intercept_botanical_support_flight_action
    assert GameSession._intercept_botanical_support_action is BotanicalSupportActionMixin._intercept_botanical_support_action
    assert GameSession._intercept_botanical_scene_runtime_action is BotanicalSceneRuntimeMixin._intercept_botanical_scene_runtime_action
    assert GameSession._intercept_authored_object_action is AuthoredObjectAttackMixin._intercept_authored_object_action
    assert GameSession.__mro__.index(AuthoredObjectAttackMixin) < GameSession.__mro__.index(MonsterWebMixin)
    assert isinstance(game,C5FlightMixin)
    assert game.rng is host._work.rng and game._native_web_context().state is state
    return game,state,caster,game.units['fighter']


def drain(game):
    for _ in range(20):
        if game._pending is None:return
        game.apply(SettleMoveAction() if getattr(game._pending,'kind',None)=='move' else SettleCombatAction())
    raise AssertionError('Actual playback did not settle')


def paid_airborne(*, gallery=True, height=10, destination=None, barrier=None,mixed_native=False):
    game,state,caster,target=ready(gallery=gallery,barrier=barrier,mixed_native=mixed_native)
    before=caster.spell_slots_3
    game.apply(CastAction(unit_id=caster.id,ability_id='fly',target_ids=[target.id],confirm=True))
    assert caster.spell_slots_3==before-1 and caster.concentrating_ability=='fly'
    drain(game)
    target=game.units[target.id]
    game.initiative_index=0
    game._start_individual_turn(target)
    game.selected_unit_id=target.id
    x,y=destination or (target.position.x,target.position.y)
    for _ in range(4):
        # Preserve genuine discovery stops; a second real intent may continue
        # only with the actual remaining Fly allowance.
        game.apply(FlightMoveAction(unit_id=target.id,target=dict(x=x,y=y,height_feet=height)))
        drain(game)
        if (target.position.x,target.position.y,target.flight_altitude_feet)==(x,y,height):
            break
    assert target.movement_mode=='flight' and target.flight_altitude_feet==height
    return game,state,caster,target


def genuine_ai_web(game,target,*,seed=1):
    # Declared diagnostic recipient; actual production planner/event consumer.
    # This proves admission/action, not closest-target AI journey acceptance.
    source=game.units['enemy']
    game.initiative_index=1
    game._start_individual_turn(source)
    planned=game.plan_monster_web_action(source,[target])
    assert planned is not None
    game.rng.seed(seed)
    game._enqueue(planned)
    assert game._pending is not None and game._pending.ability_id=='monster_web'
    assert game._pending.defender_id==target.id and game._pending.save_dc==13
    rows=[(key,row) for key,row in game._native_web_rows() if row.hp]
    assert rows
    return rows[-1][0]


@pytest.mark.parametrize('height,destination', [(5,None),(10,None),(15,(3,1))])
def test_paid_fly_real_native_save_contacts_sight_and_full_creature_geometry(height,destination):
    game,state,caster,target=paid_airborne(height=height,destination=destination)
    key=genuine_ai_web(game,target)
    obj=game.units[key]
    assert type(obj) is MonsterWebObject
    assert obj.hp==state.monster_webs[key].hp==5
    assert {(c.x,c.y,c.height_feet) for c in state.monster_webs[key].contact_cells}=={(target.position.x,target.position.y,height)}
    assert obj.movement_mode=='flight' and obj.flight_altitude_feet==height
    assert {p[2] for p in measured_native_sight_points(game,target)}=={height+5}
    assert game._settle_lost_flight()==()  # Native projection is not a falling creature.
    _,body,others=runtime_body_facts(game,target,require_hero=True)
    assert body.body_feet==5 and body.foot_feet==height
    assert key not in {b.id for b in others}
    assert {(b.width,b.height,b.body_feet) for b in others if b.side=='ai'}=={(2,2,10)}
    validate_measured_native_records(game)
    assert game._native_web_context().state is state


def test_real_native_measured_join_retains_spider_ten_and_tree_fifteen_body_solids():
    game,state,caster,target=paid_airborne(mixed_native=True)
    key=genuine_ai_web(game,target)
    _,body,others=runtime_body_facts(game,target,require_hero=True)
    assert body.body_feet==5 and body.foot_feet==10
    assert {(b.width,b.height,b.body_feet) for b in others if b.side=='ai'}=={(2,2,10),(3,3,15)}
    assert key not in {b.id for b in others}
    assert {p[2] for p in measured_native_sight_points(game,game.units['enemy.other'])}=={5}
    validate_measured_native_records(game)


def test_true_sixty_foot_xyz_boundary_is_used_by_actual_native_admission():
    game,state,caster,target=paid_airborne(gallery=False,height=60)
    assert measured_native_distance(game,game.units['enemy'],target)==60
    assert game._native_web_target_legal(game.units['enemy'],target)
    # Diagnostic beyond paid turn allowance is only a negative admission witness.
    target.flight_altitude_feet=65
    before=deepcopy((game.units,state)); rng=game.rng.getstate()
    assert not game._native_web_target_legal(game.units['enemy'],target)
    assert before==(game.units,state) and rng==game.rng.getstate()


@pytest.mark.parametrize('barrier,height,legal',[
    ('support',5,False),('support',15,True),('wall',15,False)])
def test_actual_native_sight_and_clear_path_use_declared_solid_height(barrier,height,legal):
    game,state,caster,target=paid_airborne(height=height,barrier=barrier)
    source=game.units['enemy']
    game.initiative_index=1
    game._start_individual_turn(source)
    before=deepcopy((game.units,state)); rng=game.rng.getstate()
    assert game._native_web_target_legal(source,target) is legal
    assert before==(game.units,state) and rng==game.rng.getstate()
    if legal:
        key=genuine_ai_web(game,target)
        assert state.monster_webs[key].contact_cells[0].height_feet==height
    else:
        assert game.resolve_monster_web(source.id,target.id) is None
        assert before==(game.units,state) and rng==game.rng.getstate()


@pytest.mark.parametrize('cover',[False,True])
def test_real_native_dex_save_receives_actual_creature_half_cover_bonus(cover):
    from adventure.botanical_sight import measured_cover
    game,state,caster,target=ready()
    source=game.units['enemy']
    source.position=Vec3(x=2,y=4)
    target.position=Vec3(x=8,y=5)
    game.units['enemy.other'].position=Vec3(x=5,y=4) if cover else Vec3(x=11,y=7)
    game.initiative_index=1
    game._start_individual_turn(source)
    assert measured_cover(game.botanical_context,source,target,game.units.values())==('half' if cover else 'none')
    assert game._native_web_target_legal(source,target)
    face=13-ability_modifier(target.dexterity)-2
    seed=next(value for value in range(1000) if random.Random(value).randint(1,20)==face)
    game.rng.seed(seed)
    event=game.resolve_monster_web(source.id,target.id)
    assert event is not None and event.save_success is cover
    assert not source.action_available and source.feature_uses['block:monster_web']==0
    assert len(state.monster_webs)==(0 if cover else 1)


def test_destroyed_pending_projection_is_non_solid_and_allows_later_real_flight():
    game,state,caster,target=paid_airborne()
    key=genuine_ai_web(game,target)
    game._hurt(game.units[key],5,Dice(game.rng),damage_type='slashing')
    assert key in game.units and state.monster_webs[key].hp==0
    frame=runtime_flight_frame(game,target)
    assert key not in {b.id for b in frame.bodies} and not frame.unavailable
    volume_ground_frame(game,game.units['cleric'])
    drain(game)
    game.initiative_index=0
    game._start_individual_turn(target)
    game.selected_unit_id=target.id
    game.apply(FlightMoveAction(unit_id=target.id,target=dict(x=3,y=3,height_feet=15)))
    drain(game)
    assert target.flight_altitude_feet==15 and state.monster_webs[key].hp==0


def test_fire_bolt_on_airborne_native_object_does_not_ignite_ground_spell_web():
    game,state,caster,target=paid_airborne()
    key=genuine_ai_web(game,target)
    drain(game)
    area=AreaEffect(id='diagnostic.ground.spell.web',ability_id='web',source_id=caster.id,
        origin=Vec2(x=3,y=3),tiles=[Vec2(x=3,y=3)],slot_level=2)
    caster.area_effects.append(area)
    game.initiative_index=2
    game._start_individual_turn(caster)
    game.selected_unit_id=caster.id
    game.rng.seed(5)
    game.apply(CastAction(unit_id=caster.id,ability_id='fire_bolt',target_id=key))
    assert state.monster_webs[key].hp==0 and not area.burning_tiles
    assert not game.units[key].object_burning


def test_real_dead_source_tick_retains_native_object_and_only_its_fire_destruction_releases():
    game,state,caster,target=paid_airborne()
    key=genuine_ai_web(game,target)
    drain(game)
    source=game.units['enemy']
    game._hurt(source,source.hp,Dice(game.rng),damage_type='slashing')
    assert source.dead and source.hp==0
    game._status_tick('ai',unit_id=source.id)
    game.refresh_monster_web_contacts()
    validate_measured_native_records(game)
    assert state.monster_webs[key].hp==5 and 'restrained' in target.conditions
    before=target.hp
    assert game._hurt(game.units[key],5,Dice(game.rng),damage_type='poison')==0
    assert state.monster_webs[key].hp==5
    assert game._hurt(game.units[key],3,Dice(game.rng),damage_type='fire')==6
    assert state.monster_webs[key].hp==0 and target.hp==before
    assert 'restrained' not in target.conditions
    validate_measured_native_records(game)


@pytest.mark.parametrize('dead',[False,True])
def test_lost_real_fly_updates_live_contacts_for_living_and_dead_recipients(dead):
    game,state,caster,target=paid_airborne()
    key=genuine_ai_web(game,target)
    drain(game)
    if dead:target.hp,target.dead=0,True
    game._end_concentration(caster.id)
    assert target.movement_mode=='ground' and target.flight_altitude_feet==0
    assert {(c.x,c.y,c.height_feet) for c in state.monster_webs[key].contact_cells}=={(3,3,0)}
    assert game.units[key].movement_mode=='ground' and game.units[key].flight_altitude_feet==0
    validate_measured_native_records(game)


def test_real_fall_damage_ends_other_concentration_and_retains_native_contact():
    game,state,caster,_=ready()
    target=game.units['cleric']
    target.position=Vec3(x=3,y=3)
    game.units['fighter'].position=Vec3(x=12,y=12)
    game.initiative_index=3
    game._start_individual_turn(target)
    game.selected_unit_id=target.id
    game.apply(CastAction(unit_id=target.id,ability_id='bless',target_ids=[target.id],confirm=True))
    drain(game)
    assert target.concentrating_ability=='bless'
    game.initiative_index=2
    game._start_individual_turn(caster)
    game.selected_unit_id=caster.id
    game.apply(CastAction(unit_id=caster.id,ability_id='fly',target_ids=[target.id],confirm=True))
    drain(game)
    game.initiative_index=3
    game._start_individual_turn(target)
    game.selected_unit_id=target.id
    game.apply(FlightMoveAction(unit_id=target.id,target=dict(x=3,y=3,height_feet=10)))
    drain(game)
    key=genuine_ai_web(game,target,seed=2)
    drain(game)
    assert target.concentrating_ability=='bless'
    game.rng.seed(2)  # Actual fall die, CON save and Bless die fail DC10.
    game._end_concentration(caster.id)
    assert not target.concentrating_ability
    assert target.movement_mode=='ground'
    assert {(c.x,c.y,c.height_feet) for c in state.monster_webs[key].contact_cells}=={(3,3,0)}
    validate_measured_native_records(game)


def test_actual_two_owned_fly_sources_nested_fall_refreshes_contacts_before_callbacks():
    game,state,caster,target=ready(dual_fly_casters=True)
    second=game.units['cleric']
    second.position=Vec3(x=3,y=3)
    target.position=Vec3(x=4,y=3)
    game.apply(CastAction(unit_id=caster.id,ability_id='fly',target_ids=[second.id],confirm=True))
    drain(game)
    game.initiative_index=3
    game._start_individual_turn(second)
    game.selected_unit_id=second.id
    game.apply(CastAction(unit_id=second.id,ability_id='fly',target_ids=[target.id],confirm=True))
    drain(game)
    game.apply(FlightMoveAction(unit_id=second.id,target=dict(x=3,y=3,height_feet=10)))
    drain(game)
    game.initiative_index=0
    game._start_individual_turn(target)
    game.selected_unit_id=target.id
    game.apply(FlightMoveAction(unit_id=target.id,target=dict(x=4,y=3,height_feet=10)))
    drain(game)
    key=genuine_ai_web(game,second)
    drain(game)
    assert caster.concentrating_ability==second.concentrating_ability=='fly'
    assert game.consumable_stock.characters[second.id].class_id=='sorcerer'
    game.rng.seed(2)  # Fall die then real Sorcerer CON save fails DC10.
    game._end_concentration(caster.id)
    assert not second.concentrating_ability
    assert second.movement_mode==target.movement_mode=='ground'
    assert {(c.x,c.y,c.height_feet) for c in state.monster_webs[key].contact_cells}=={(3,3,0)}
    validate_measured_native_records(game)


@pytest.mark.parametrize('defect',['contact','owner','projection','projection_flag','projection_type','alias','record'])
def test_actual_resolution_corruption_refuses_before_action_recharge_or_save_rng(defect):
    game,state,caster,target=paid_airborne()
    key=genuine_ai_web(game,target)
    drain(game)
    source=game.units['enemy']
    source.action_available,source.feature_uses['block:monster_web']=True,1
    game.active_unit_id=source.id
    if defect=='contact':state.monster_webs[key].contact_cells[0].height_feet=5
    elif defect=='owner':state.monster_webs[key].owner_actor='fighter'
    elif defect=='projection':game.units[key].flight_altitude_feet=5
    elif defect=='projection_flag':game.units[key].action_available=True
    elif defect=='projection_type':
        from models import Unit
        game.units[key]=Unit.model_validate(game.units[key].model_dump())
    elif defect=='alias':game.units['alias']=game.units['cleric']
    elif defect=='record':game.consumable_stock.characters['fighter'].class_level=4
    before=deepcopy((game.units,state)); rng=game.rng.getstate()
    with pytest.raises(ValueError):game.resolve_monster_web(source.id,'cleric')
    assert before==(game.units,state) and rng==game.rng.getstate()
    assert source.action_available and source.feature_uses['block:monster_web']==1


@pytest.mark.parametrize('defect',['missing_status','missing_projection','object_flag','hp0_flag','hp0_contact','alias','owner'])
def test_actual_body_frames_and_movement_refuse_corrupt_native_rows_before_spending(defect):
    game,state,caster,target=paid_airborne()
    key=genuine_ai_web(game,target)
    drain(game)
    game.initiative_index=0
    game._start_individual_turn(target)
    game.selected_unit_id=target.id
    if defect.startswith('hp0'):
        game._hurt(game.units[key],5,Dice(game.rng),damage_type='slashing')
    if defect=='missing_status':target.status_sources=[]
    elif defect=='missing_projection':game.units.pop(key)
    elif defect=='object_flag':game.units[key].object_flammable=True
    elif defect=='hp0_flag':game.units[key].action_available=True
    elif defect=='hp0_contact':state.monster_webs[key].contact_cells[0].height_feet=65
    elif defect=='alias':game.units['alias']=game.units[key]
    elif defect=='owner':state.monster_webs[key].owner_actor='fighter'
    before=deepcopy((game.units,state)); rng=game.rng.getstate()
    with pytest.raises(ValueError):runtime_flight_frame(game,target)
    assert before==(game.units,state) and rng==game.rng.getstate()
    with pytest.raises(ValueError):volume_ground_frame(game,game.units['cleric'])
    assert before==(game.units,state) and rng==game.rng.getstate()
    with pytest.raises(ValueError):
        game.apply(FlightMoveAction(unit_id=target.id,target=dict(x=3,y=3,height_feet=15)))
    differences={key:{field:(value,game.units[key].model_dump().get(field) if key in game.units else None)
        for field,value in unit.model_dump().items()
        if key not in game.units or value!=game.units[key].model_dump().get(field)}
        for key,unit in before[0].items() if unit!=game.units.get(key)}
    assert before==(game.units,state) and rng==game.rng.getstate(),differences
    assert game._native_web_context().state is state
