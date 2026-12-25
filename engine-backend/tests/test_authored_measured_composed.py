"""Ignored actual public composition; no quiet origin or earned admission.

Root-approved cabinet geometry is separate from synthetic gallery placements.
Shatter161, Breaking Objects177-178, Fly133, SRD_CC_v5.2.pdf; NOTICE.
"""
from copy import deepcopy
from dataclasses import replace

import pytest

from adventure import candidate_v6 as c
from adventure import candidate_v8 as c8
from adventure.botanical_arena import build_botanical_arena
from adventure.botanical_runtime_bodies import runtime_body_facts
from adventure.botanical_effect_volumes import runtime_flight_frame
from adventure.botanical_sight import measured_cover, sight_points
from adventure.district import DistrictSession
from adventure.progression import apply_class_level
from game import GameSession
from game_authored_object_attack import AuthoredObjectAttackMixin
from game_botanical_scene_runtime import BotanicalSceneRuntimeMixin, bind_scene_runtime
from game_authored_object_measured import (MeasuredObjectPlacement, _projection_type,
    validate_measured_object_records, measured_object_body)
from game_monster_web_measured import validate_measured_native_records
from models import (AttackAction, CastAction, FlightMoveAction, SettleCombatAction,
    SettleMoveAction, Vec2, Vec3)
from srd.dice import Dice
from srd.spell_access import grant_selection
from test_bm26b_contract import cabinet_package
from test_bm29a_arena import active
from test_candidate import catalog


def ready(*, gallery=False, object_position=(5,10), object_height=0, body_feet=5, local_room='room', source_scene=False):
    old,_=active(gallery=gallery)
    raw=old.ir.model_dump(mode='json')
    cab=cabinet_package()
    raw['items'].append(cab['items'][-1]);raw['item_sources'].append(cab['item_sources'][-1])
    raw['containers'],raw['authored_objects']=cab['containers'],cab['authored_objects']
    if local_room!='room':
        assert local_room=='noise'
        source=next(row for row in raw['locations'] if row['id']=='room')
        raw['locations'].append(dict(source,id=local_room))
        raw['routes'].append(dict(raw['routes'][0],id='door.noise',start='room',end=local_room))
        raw['encounters'][0]['noise_locations']=[local_room]
        raw['containers'][0]['location']=raw['authored_objects'][0]['location']=local_room
        raw['item_sources'][-1]['location']=local_room
    if source_scene:
        # Author the complete actual source before composition; legacy
        # metadata injection cannot establish a Source-owned support.
        raw.update(schema_version=8,profile='authored-district-v8')
        raw['measured_scenes']=[dict(location=local_room,encounter='encounter.probe',
            initial_deployment=dict(kind='existing_southern_formation',
                origin=dict(x=6,y=12),support_feet=0))]
        raw['object_placements']=[dict(object='object.cabinet',location=local_room,
            encounter='encounter.probe',position=dict(x=object_position[0],y=object_position[1]),
            footprint_w=1,footprint_h=1,support_feet=object_height,foot_feet=object_height,
            body_feet=body_feet,solid=True,cover_degree='total',target_sample_offset_feet=5)]
    candidate=c8.Candidate if source_scene else c.Candidate
    host=DistrictSession(candidate.model_validate(raw),list(old.state.party.records.values()),catalog=catalog())
    state=host._work.state if source_scene else host.state
    state.location=local_room;state.visited_locations.add(local_room);state.known_locations.add(local_room)
    state.mode,state.active_encounter='combat','encounter.probe'
    for key,unit in state.party.units.items():
        apply_class_level(unit,3);apply_class_level(unit,5)
        record=state.party.records[key]
        record.class_level,record.subclass=unit.class_level,unit.subclass
        record.hp,record.hp_max=unit.hp,unit.hp_max
        if key=='sorcerer':
            unit.spell_selection.prepared.extend(['fly','shatter'])
            record.spell_selection=unit.spell_selection.model_copy(deep=True)
            grant_selection(unit)
    game=build_botanical_arena(host.program,state,host._work.rng,lambda key:host.texts[key].text)
    positions=dict(fighter=(5,11),sorcerer=(6,11),cleric=(12,12),rogue=(13,12),
        enemy=(5,7),**{'enemy.other':(10,7)})
    if object_height:positions.update(fighter=(5,3),sorcerer=(6,3))
    for key,(x,y) in positions.items():game.units[key].position=Vec3(x=x,y=y)
    game.deployment_pending=False
    game.rng.seed(2);game._roll_initiative();assert game._pending is None
    while game.initiative_ties:game.choose_initiative(game.initiative_ties[0])
    game.round_number=1
    game.bind_monster_web_state(host.program,state)
    value=MeasuredObjectPlacement(object_id='object.cabinet',location_id=local_room,
        encounter_id='encounter.probe',position=object_position,footprint_w=1,footprint_h=1,
        support_feet=object_height,foot_feet=object_height,body_feet=body_feet,solid=True,
        cover_degree='total',target_sample_offset_feet=5)
    game.bind_authored_objects(host.program,state,{'object.cabinet':value})
    if source_scene:
        # Bind the genuine session Work and its actual arena/RNG. No owner
        # token or replacement resource dictionary is manufactured here.
        host._work.game=game
        bind_scene_runtime(game,host.program,host._work)
        assert host._work.game is game and game._botanical_scene_owner.work is host._work
    turn(game,'fighter')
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
    assert game.rng is host._work.rng and game._object_owner().state is state
    assert game._object_owner().program is host.program
    return host,state,game


def test_actual_declared_noise_room_retains_local_geometry_object_and_native_owner():
    host,state,game=ready(gallery=True,local_room='noise')
    assert state.location==game.botanical_context.location=='noise'
    assert host.program.encounters[0].location=='room'
    actor=paid_fly(game,height=5)
    turn(game,'enemy');game.units['enemy'].feature_uses['block:monster_web']=1
    game.rng.seed(1);assert not game.resolve_monster_web('enemy',actor.id).save_success
    validate_measured_native_records(game);validate_measured_object_records(game)
    key=next(iter(state.monster_webs))
    assert state.monster_webs[key].contact_cells[0].height_feet==5
    assert game._object_owner().state is game._native_web_context().state is state
    assert state.location=='noise' and game.rng is host._work.rng


@pytest.mark.parametrize('defect',['context_primary','undeclared_room'])
def test_wrong_noise_room_context_refuses_before_spend_or_native_geometry(defect):
    _,state,game=ready(gallery=True,local_room='noise')
    if defect=='context_primary':
        game.botanical_context=game.botanical_context.model_copy(update={'location':'room'})
    else:
        state.location='hub'
        game.botanical_context=game.botanical_context.model_copy(update={'location':'hub'})
    before,rng=deepcopy((state,game.units)),game.rng.getstate()
    with pytest.raises(ValueError,match='local_geometry'):
        game.apply(AttackAction(unit_id='fighter',target_id='object.cabinet'))
    assert (state,game.units)==before and game.rng.getstate()==rng
    from game_monster_web_measured import measured_native_geometry
    with pytest.raises(ValueError,match='local_geometry'):measured_native_geometry(game)
    assert (state,game.units)==before and game.rng.getstate()==rng


def turn(game,key):
    # Synthetic turn boundary via actual Initiative primitive, no new counter.
    game.initiative_index=game.initiative_order.index(key)
    game._start_individual_turn(game.units[key]);game.selected_unit_id=key


def drain(game):
    for _ in range(20):
        if game._pending is None:return
        game.apply(SettleMoveAction() if getattr(game._pending,'kind',None)=='move' else SettleCombatAction())
    raise AssertionError('real playback did not settle')


def paid_fly(game,hero='fighter',*,height=5,destination=None):
    turn(game,'sorcerer');caster=game.units['sorcerer'];before=caster.spell_slots_3
    game.apply(CastAction(unit_id=caster.id,ability_id='fly',target_ids=[hero],confirm=True))
    assert caster.spell_slots_3==before-1;drain(game)
    turn(game,hero);target=game.units[hero]
    x,y=destination or (target.position.x,target.position.y)
    for _ in range(4):
        game.apply(FlightMoveAction(unit_id=hero,target=dict(x=x,y=y,height_feet=height)))
        drain(game)
        target=game.units[hero]
        if (target.position.x,target.position.y,target.flight_altitude_feet)==(x,y,height):break
    assert target.movement_mode=='flight' and target.flight_altitude_feet==height
    return target


def test_actual_source_body_and_same_owner_do_not_infer_cover_from_kind():
    host,state,game=ready()
    obj=game.units['object.cabinet'];assert type(obj) is _projection_type()
    body=measured_object_body(game,obj)
    assert (body.x,body.y,body.width,body.height,body.foot_feet,body.body_feet)==(5,10,1,1,0,5)
    _,_,others=runtime_body_facts(game,game.units['fighter'],require_hero=True)
    assert body in others
    # Uniform+5 target sampling is independent of the excluded body top.
    assert {z for _,_,z in sight_points(game.botanical_context,obj)}=={5}
    observer,target=game.units['fighter'],game.units['sorcerer']
    assert measured_cover(game.botanical_context,observer,target,game.units.values())=='none'
    observer.position=Vec3(x=5,y=11);target.position=Vec3(x=5,y=9)
    # Horizontal eye ray touches the body top, not its open solid interior.
    assert measured_cover(game.botanical_context,observer,target,game.units.values())=='none'
    assert game.rng is host._work.rng and state.authored_objects[obj.id].hp==10


def test_explicit_synthetic_tall_body_intersection_gates_real_cover():
    # Generic helper diagnostic, not the user-chosen five-foot cabinet frame.
    _,_,game=ready(body_feet=10)
    observer,target=game.units['fighter'],game.units['sorcerer']
    observer.position=Vec3(x=5,y=11);target.position=Vec3(x=5,y=9)
    assert measured_cover(game.botanical_context,observer,target,game.units.values())=='total'
    observer.position.x=target.position.x=7
    assert measured_cover(game.botanical_context,observer,target,game.units.values())=='none'


def test_actual_paid_flight_cannot_enter_live_source_solid_body():
    _,state,game=ready(body_feet=10)
    actor=paid_fly(game,height=5)
    before,rng=deepcopy((state,game.units)),game.rng.getstate()
    with pytest.raises(ValueError):
        game.apply(FlightMoveAction(unit_id=actor.id,target=dict(x=5,y=10,height_feet=5)))
    assert before==(state,game.units) and rng==game.rng.getstate()


def test_real_held_melee_two_strikes_keep_budget_hp_and_no_collection():
    host,state,game=ready();actor=game.units['fighter'];rng=game.rng
    held=state.party.records[actor.id].equipped.model_copy(deep=True)
    game.rng.seed(1)  # Genuine initial miss, then an actual second strike.
    game.apply(AttackAction(unit_id=actor.id,target_id='object.cabinet'))
    assert not actor.action_available and game._remaining_attack_strikes(actor)==1
    assert game._pending.outcome=='miss' and state.authored_objects['object.cabinet'].hp==10
    assert game._object_noise=={'encounter.probe'} and not state.containers['cabinet'].taken
    drain(game);actor=game.units['fighter']
    game.apply(AttackAction(unit_id=actor.id,target_id='object.cabinet'))
    assert game._remaining_attack_strikes(actor)==0
    assert game._pending.outcome=='hit' and state.authored_objects['object.cabinet'].hp<10
    assert not state.containers['cabinet'].taken and state.elapsed_rounds==0
    drain(game)
    assert game.rng is rng is host._work.rng
    assert state.party.records[actor.id].equipped==held


@pytest.mark.parametrize('height,legal',[(5,True),(10,False)])
def test_paid_airborne_held_weapon_uses_true_vertical_reach(height,legal):
    _,state,game=ready();actor=paid_fly(game,height=height)
    before,rng=deepcopy((state,game.units)),game.rng.getstate()
    if legal:
        game.apply(AttackAction(unit_id=actor.id,target_id='object.cabinet'))
        assert not game.units[actor.id].action_available and game._pending.resolved
    else:
        with pytest.raises(ValueError,match='range_or_clear_path'):
            game.apply(AttackAction(unit_id=actor.id,target_id='object.cabinet'))
        assert before==(state,game.units) and rng==game.rng.getstate()


def test_gallery_body_and_paid_airborne_weapon_use_declared_support():
    _,state,game=ready(gallery=True,object_position=(5,1),object_height=10)
    actor=paid_fly(game,height=15,destination=(5,2))
    body=measured_object_body(game,game.units['object.cabinet'])
    assert body.foot_feet==10 and body.body_feet==5
    game.apply(AttackAction(unit_id=actor.id,target_id='object.cabinet'))
    assert not actor.action_available and game._pending.resolved
    assert state.authored_objects['object.cabinet'].hp<10


@pytest.mark.parametrize('height',[0,5,10])
def test_actual_paid_shatter_updates_source_hp_at_ground_or_air_caster_layer(height):
    host,state,game=ready(source_scene=True)
    if height:paid_fly(game,'sorcerer',height=height)
    turn(game,'sorcerer');caster=game.units['sorcerer'];slot=caster.spell_slots_2
    game.rng.seed(5)
    # Aim at a clear adjacent floor point; the solid cabinet contains no legal
    # interior floor aim. Its actual body is in the resulting radius10 Sphere.
    game.apply(CastAction(unit_id=caster.id,ability_id='shatter',target=Vec2(x=5,y=11),confirm=True))
    assert caster.spell_slots_2==slot-1 and not caster.action_available
    assert state.authored_objects['object.cabinet'].hp==game.units['object.cabinet'].hp==0
    assert state.containers['cabinet'].status=='open' and not state.containers['cabinet'].taken
    assert game.rng is host._work.rng and game._pending.ability_id=='shatter'
    if height:
        # The seeded real self-damage fails Concentration and invokes the
        # genuine Source-owned lost-Fly fall callback, including its die.
        assert not caster.concentrating_ability
        assert caster.movement_mode=='ground' and caster.flight_altitude_feet==0


def test_actual_shatter_refuses_solid_interior_aim_without_action_slot_or_rng():
    _,state,game=ready();turn(game,'sorcerer')
    before,rng=deepcopy((state,game.units)),game.rng.getstate()
    with pytest.raises(ValueError,match='clear path'):
        game.apply(CastAction(unit_id='sorcerer',ability_id='shatter',target=Vec2(x=5,y=10),confirm=True))
    assert before==(state,game.units) and rng==game.rng.getstate()


def test_actual_paid_gallery_shatter_hits_declared_body_from_airborne_emitter():
    host,state,game=ready(gallery=True,object_position=(5,1),object_height=10)
    paid_fly(game,'sorcerer',height=15,destination=(5,2));turn(game,'sorcerer')
    caster=game.units['sorcerer'];slot=caster.spell_slots_2
    game.rng.seed(5)
    game.apply(CastAction(unit_id=caster.id,ability_id='shatter',target=Vec2(x=5,y=2),confirm=True))
    assert caster.spell_slots_2==slot-1 and state.authored_objects['object.cabinet'].hp==0
    assert state.containers['cabinet'].opened_by=='damage' and not state.containers['cabinet'].taken
    assert game.rng is host._work.rng


def test_actual_native_contact_coexists_and_hp0_object_cannot_block_real_flight():
    host,state,game=ready();actor=paid_fly(game,height=5)
    turn(game,'enemy');game.units['enemy'].feature_uses['block:monster_web']=1
    game.rng.seed(1);assert not game.resolve_monster_web('enemy','fighter').save_success
    key=next(iter(state.monster_webs))
    validate_measured_native_records(game);validate_measured_object_records(game)
    assert state.monster_webs[key].contact_cells[0].height_feet==5
    game._hurt(game.units[key],5,Dice(game.rng),damage_type='slashing')
    game._hurt(game.units['object.cabinet'],10,Dice(game.rng),damage_type='slashing')
    assert measured_object_body(game,game.units['object.cabinet']) is None
    _,_,others=runtime_body_facts(game,actor,require_hero=True)
    assert not any(body.id in {'object.cabinet',key} for body in others)
    turn(game,'fighter')
    game.apply(FlightMoveAction(unit_id=actor.id,target=dict(x=5,y=10,height_feet=5)))
    drain(game)
    assert game.units[actor.id].position==Vec3(x=5,y=10)
    assert state.authored_objects['object.cabinet'].hp==state.monster_webs[key].hp==0
    assert game.rng is host._work.rng


@pytest.mark.parametrize('defect', ['hp','resource','position','owner','copy_metadata',
    'missing','type','support','native_identity','alias','unknown','cover',
    'feature','slot','condition'])
def test_corruption_refuses_actual_weapon_and_frame_before_any_state_change(defect):
    host,state,game=ready();obj=game.units['object.cabinet']
    if defect=='hp':obj.hp-=1
    elif defect=='resource':obj.action_available=True
    elif defect=='position':obj.position.x+=1
    elif defect=='owner':game._object_owner().program.owner[obj.id]='wrong.site'
    elif defect=='copy_metadata':obj.measured_placement=MeasuredObjectPlacement.model_validate(obj.measured_placement.model_dump())
    elif defect=='missing':del game.units[obj.id]
    elif defect=='type':game.units[obj.id]=type(obj).__bases__[0].model_validate(obj.model_dump(exclude={'measured_placement'}))
    elif defect=='support':object.__setattr__(game._object_owner().placements[obj.id],'support_feet',5)
    elif defect=='native_identity':game._monster_web_context=replace(game._monster_web_context,state=state.model_copy(deep=True))
    elif defect=='alias':game.units['alias']=game.units['fighter']
    elif defect=='unknown':game.units['unknown']=game.units['fighter'].model_copy(update=dict(id='unknown',controller='scenery'))
    elif defect=='cover':obj.cover_degree='none'
    elif defect=='feature':obj.feature_uses['second_wind']=1
    elif defect=='slot':obj.spell_slots_3=1
    elif defect=='condition':obj.conditions.append('restrained')
    before,rng=deepcopy((state,game.units)),game.rng.getstate()
    with pytest.raises(ValueError):game.apply(AttackAction(unit_id='fighter',target_id=obj.id))
    assert before==(state,game.units) and rng==game.rng.getstate()
    with pytest.raises(ValueError):runtime_flight_frame(game,game.units['fighter'])
    assert before==(state,game.units) and rng==game.rng.getstate()
    assert not game._object_noise
