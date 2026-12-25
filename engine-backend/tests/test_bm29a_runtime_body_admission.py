"""Actual mixed-roster admission; native positive composition follows integration.

Frozen pure frames remain unchanged. Movement and falling use actual records,
source and units; no roster copy, permission flag or source replacement is used.
"""
from copy import deepcopy
import pytest

from adventure.botanical_effect_volumes import runtime_flight_frame
from adventure.botanical_runtime_bodies import runtime_body_facts,runtime_fall_plan
from adventure.botanical_volume_navigation import volume_ground_frame
from models import FlightMoveAction,SettleMoveAction,Unit,Vec3
from test_bm29a_flight_consumers import ready,cast,settle


@pytest.mark.parametrize('consumer',['flight','ground','fall','shared'])
@pytest.mark.parametrize('defect',['alias','scenery'])
def test_all_runtime_body_consumers_refuse_invalid_roster_without_mutation(consumer,defect):
    game,caster,target=ready()
    cast(game,caster,caster.id)
    settle(game)
    game._start_individual_turn(caster)
    game.selected_unit_id=caster.id
    game.apply(FlightMoveAction(unit_id=caster.id,target={
        'x':caster.position.x,'y':caster.position.y,'height_feet':10}))
    game.apply(SettleMoveAction())
    if defect=='alias':
        game.units['wrong-key']=game.units['rogue']
        expected='roster_identity'
    else:
        game.units['unknown']=Unit(id='unknown',name='Undeclared scenery',kind='grain_sacks',
            controller='scenery',position=Vec3(x=7,y=12),cover_degree='none')
        expected='scenery_geometry_not_released'
    before=deepcopy((game.units,game.consumable_stock.characters,game.rng.getstate()))
    call={'flight':lambda:runtime_flight_frame(game,caster),
          'ground':lambda:volume_ground_frame(game,target),
          'fall':lambda:runtime_fall_plan(game,caster),
          'shared':lambda:game._measured_shared_space_end(caster)}[consumer]
    with pytest.raises(ValueError,match=expected):
        call()
    assert before==(game.units,game.consumable_stock.characters,game.rng.getstate())


def test_runtime_facts_retain_actual_creatures_and_native_full_footprints():
    game,caster,_=ready()
    units=game.units
    context,body,others=runtime_body_facts(game,caster,require_hero=True)
    assert body.id==caster.id
    assert {other.id for other in others}==set(units)-{caster.id}
    spiders=[other for other in others if other.side=='ai']
    assert spiders and all((other.width,other.height,other.body_feet)==(2,2,10) for other in spiders)
    assert game.units is units and all(game.units[key] is unit for key,unit in units.items())
