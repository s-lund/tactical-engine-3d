"""Actual measured C2 queries/casts with diagnostic placement, not earned play.

SRD_CC_v5.2.pdf Areas177/Cone-Cube179/Sphere188 and named spells; NOTICE.
Paid Fly and actual movement/turn/playback are used for airborne hero facts.
"""
from copy import deepcopy
from dataclasses import replace

import pytest

from adventure.botanical_sight import measured_can_see
from adventure.botanical_spell_volumes import actual_volume, effect_origin_cover
from models import AreaEffect, CastAction, FlightMoveAction, SelectAction, SettleMoveAction, Unit, Vec2, Vec3
from srd.abilities import get_ability
from srd.dice import Dice
from srd.saves import resolve_save
from test_bm29a_flight_consumers import ready, cast, settle


def airborne_party(height=10):
    game, caster, _ = ready()
    target = game.units['cleric']
    caster.metamagic_choices, caster.metamagic_readied = ['twinned'], 'twinned'
    caster.feature_uses['sorcery_points'] = 5
    cast(game, caster, caster.id, target.id)
    settle(game)
    game._start_individual_turn(target)
    game.apply(SelectAction(unit_id=target.id))
    game.apply(FlightMoveAction(unit_id=target.id, target={
        'x':target.position.x,'y':target.position.y,'height_feet':height}))
    game.apply(SettleMoveAction())
    return game, caster, target


def ids(game, caster, ability, aim):
    return [u.id for u in game._area_occupants(caster, get_ability(ability), aim)]


def test_floor_sphere_separates_paid_airborne_feet_and_queries_are_free():
    game, caster, target = airborne_party()
    aim = Vec2(x=target.position.x,y=target.position.y)
    before = deepcopy((game.units,game.consumable_stock.characters,game.rng.getstate()))
    assert target.id not in ids(game,caster,'acid_splash',aim)
    assert target.id not in ids(game,caster,'sleep',aim)
    assert ids(game,caster,'shatter',aim).count(target.id) == 1
    assert before == (game.units,game.consumable_stock.characters,game.rng.getstate())


def test_cube_bottom_and_top_use_real_support_and_include_each_footprint_once():
    game, caster, target = airborne_party(15)
    aim = Vec2(x=11,y=11)
    assert ids(game,caster,'faerie_fire',aim).count(target.id) == 1
    volume = actual_volume(game,caster,get_ability('faerie_fire'),aim)
    assert volume.includes((12,12),0) and volume.includes((12,12),15)
    assert not volume.includes((12,12),20)
    gallery = actual_volume(game,caster,get_ability('faerie_fire'),Vec2(x=3,y=1))
    assert gallery.origin[2] == gallery.bottom_feet == 10
    assert not gallery.includes((3,1),0) and gallery.includes((3,1),10)


def test_actual_horizontal_air_cone_has_candidates_without_floor_paint():
    game, caster, target = airborne_party(15)
    game._start_individual_turn(caster)
    game.apply(SelectAction(unit_id=caster.id))
    game.apply(FlightMoveAction(unit_id=caster.id,target={'x':11,'y':12,'height_feet':15}))
    game.apply(SettleMoveAction())
    aim = Vec2(x=14,y=12)
    assert aim in game._area_aim_tiles(caster,get_ability('burning_hands'))
    assert game._area_shape(caster,get_ability('burning_hands'),aim) == []
    assert ids(game,caster,'burning_hands',aim) == [target.id]
    hp, slots = target.hp, caster.spell_slots_1
    state = game.apply(CastAction(unit_id=caster.id,ability_id='burning_hands',target=aim,confirm=True))
    assert target.hp < hp and caster.spell_slots_1 == slots-1
    assert state.playback.target_ids == [target.id]
    assert caster.concentrating_ability == 'fly'


def test_thunderwave_uses_actual_self_face_and_requires_entire_object():
    game, caster, _ = ready()
    inside = Unit(id='inside',name='Probe sacks',kind='grain_sacks',controller='scenery',
        position=Vec3(x=13,y=13,z=0),object_unsecured=True,cover_degree='none')
    partial = inside.model_copy(deep=True,update={'id':'partial','position':Vec3(x=11,y=13,z=0),'footprint_w':2})
    game.units[inside.id],game.units[partial.id] = inside,partial
    aim = Vec2(x=12,y=11)
    volume = actual_volume(game,caster,get_ability('thunderwave'),aim)
    assert volume.origin == (60.,62.5,0)
    assert 'inside' in ids(game,caster,'thunderwave',aim)
    assert 'partial' not in ids(game,caster,'thunderwave',aim)
    caster.movement_mode,caster.flight_altitude_feet = 'flight',15
    upper = actual_volume(game,caster,get_ability('thunderwave'),aim)
    assert upper.origin[2] == upper.bottom_feet == 15
    assert 'inside' not in ids(game,caster,'thunderwave',aim)


def test_ground_energy_never_tunnels_under_a_wall_or_gallery():
    game,caster,_ = ready()
    aim=Vec2(x=3,y=3)
    target=game.units['fighter']
    target.position=Vec3(x=3,y=2,z=0)
    assert target.id not in ids(game,caster,'shatter',aim)
    # Real10-foot gallery support obstructs the straight rising energy line.
    assert target.id in ids(game,caster,'shatter',Vec2(x=3,y=2))
    blocked = game.botanical_context.geometry.blocked_cells[0]
    with pytest.raises(ValueError,match='declared support'):
        actual_volume(game,caster,get_ability('acid_splash'),Vec2(x=blocked.x,y=blocked.y))


def fog(game,caster,aim,rank=1):
    caster.area_effects = [AreaEffect(id='diagnostic-cloud',ability_id='fog_cloud',
        source_id=caster.id,origin=aim,tiles=game._area_shape(caster,replace(get_ability('fog_cloud'),slot_level=rank),aim),slot_level=rank)]


def test_fog_retains_fixed_origin_and_eye_rays_can_pass_above_it():
    game,caster,target = airborne_party(15)
    observer=game.units['rogue']
    observer.position=Vec3(x=13,y=12,z=0)
    fog(game,caster,Vec2(x=12,y=12))
    assert not measured_can_see(game.botanical_context,observer,target,list(game.units.values()))
    # Explicit geometry query fixtures: five-foot hero eyes at20 touch rather
    # than enter the cloud's top. The same grounded XY ray is obscured.
    observer.movement_mode,observer.flight_altitude_feet='flight',15
    assert measured_can_see(game.botanical_context,observer,target,list(game.units.values()))
    caster.position=Vec3(x=8,y=12,z=0)
    assert measured_can_see(game.botanical_context,observer,target,list(game.units.values()))
    restored=AreaEffect.model_validate_json(caster.area_effects[0].model_dump_json())
    caster.area_effects=[restored]
    assert restored.origin == Vec2(x=12,y=12)
    assert measured_can_see(game.botanical_context,observer,target,list(game.units.values()))


def test_effect_point_cover_is_independent_of_caster_and_used_by_real_save():
    game,caster,target=ready()
    caster.position=Vec3(x=7,y=11,z=0)
    target.position=Vec3(x=12,y=11,z=0)
    obstacle=Unit(id='cover',name='Diagnostic barrier',kind='grain_sacks',controller='scenery',
        position=Vec3(x=10,y=11,z=0),cover_degree='half')
    game.units[obstacle.id]=obstacle
    volume=actual_volume(game,caster,get_ability('acid_splash'),Vec2(x=12,y=11))
    actual=effect_origin_cover(game,caster,volume,target)
    assert actual == 'none'
    result=resolve_save(Dice(game.rng),score=target.dexterity,dc=30,ability='DEX',
        source=caster,target=target,units=game.units.values(),
        botanical_context=game.botanical_context,effect_cover=actual)
    assert result.extra == 0


def test_fire_exposure_is_source_and_height_specific():
    game,caster,target=ready()
    owner=game.units['cleric']
    owner.area_effects=[AreaEffect(id='floor-web',ability_id='web',source_id=owner.id,
        origin=Vec2(x=3,y=3),tiles=[Vec2(x=3,y=3)],slot_level=2)]
    caster.area_effects=[AreaEffect(id='gallery-web',ability_id='web',source_id=caster.id,
        origin=Vec2(x=3,y=2),tiles=[Vec2(x=3,y=2)],slot_level=2)]
    game._ignite_webs([(3,3)],caster,height_feet=10)
    assert not owner.area_effects[0].burning_tiles
    game._ignite_webs([(3,3)],caster,height_feet=0)
    assert owner.area_effects[0].burning_tiles
    assert not caster.area_effects[0].burning_tiles


def test_actual_air_cone_ignites_upper_web_depth_when_floor_is_outside():
    game,caster,target=airborne_party(10)
    owner=game.units['rogue']
    # Declared independent diagnostic spell layer; actual paid Fly/cast below.
    owner.area_effects=[AreaEffect(id='upper-contact-web',ability_id='web',source_id=owner.id,
        origin=Vec2(x=14,y=12),tiles=[Vec2(x=14,y=12)],slot_level=2)]
    game._start_individual_turn(caster)
    game.apply(SelectAction(unit_id=caster.id))
    game.apply(FlightMoveAction(unit_id=caster.id,target={'x':11,'y':12,'height_feet':10}))
    game.apply(SettleMoveAction())
    volume=actual_volume(game,caster,get_ability('burning_hands'),Vec2(x=14,y=12))
    assert not volume.includes((14,12),0) and volume.includes((14,12),4)
    game.apply(CastAction(unit_id=caster.id,ability_id='burning_hands',
                         target=Vec2(x=14,y=12),confirm=True))
    assert owner.area_effects[0].burning_tiles == {'14,12':{'source':caster.id,'side':caster.controller}}


def test_excluded_web_top_tangency_and_actual_total_cover_do_not_ignite():
    from adventure.botanical_spell_volumes import ActualSpellVolume,layer_exposed
    volume=ActualSpellVolume(ability_id='burning_hands',source_id='diagnostic',
        shape='cone',origin=(2.5,2.5,10),aim=(3,0),extent_feet=15,direction=(1.,0.))
    assert not layer_exposed(volume,(2,0),0,5,())  # Lowest cone point is excluded Web top5.
    assert layer_exposed(volume,(3,0),0,5,())
    assert not layer_exposed(volume,(3,0),0,5,((5.,0.,0.,10.,5.,20.),))


def test_fog_detects_reachable_interior_before_projected_solid_shadow(monkeypatch):
    from types import SimpleNamespace
    import adventure.botanical_spell_volumes as volumes
    box=(5.,0.,0.,10.,5.,5.)
    monkeypatch.setattr(volumes,'obstacles',lambda *args:(('total',(box,)),))
    monkeypatch.setattr(volumes,'floor_point',lambda *args:(2.5,2.5,0))
    query=volumes.fog_ray_test(None,SimpleNamespace(id='caster'),
        SimpleNamespace(source_id='caster',slot_level=1,origin=Vec2(x=0,y=0)),())
    a,b=(5.75,2.5,10.),(14.25,2.5,10.)
    assert not volumes._hits(a,b,box)
    assert query(a,b) and query(b,a)
    # This entire shorter segment is in the actual solid's energy shadow.
    assert not query((10.75,2.5,10.),(14.25,2.5,10.))
    # Touching the cloud's top has no positive interior Fog segment.
    assert not query((5.75,2.5,20.),(14.25,2.5,20.))
