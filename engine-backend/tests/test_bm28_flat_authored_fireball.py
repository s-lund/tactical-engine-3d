"""Actual flat authored Fireball, not measured or earned-player certification.

Fireball p131, Targets p106, Cover p15, Areas of Effect p176 and Sphere p188,
rules/SRD_CC_v5.2.pdf; see NOTICE. Existing C5_L5_CONTRACTS.md governs mechanics.
"""
from copy import deepcopy
from dataclasses import replace
import random

import pytest

from adventure.district import DistrictSession
from game_c5_fireball import FireballPoint,_ordinary_authored_fireball_context
from models import ArmAction,CastAction,SettleCombatAction,Vec2
from srd.abilities import get_ability
from test_bm28_real_combat_fireball import _selected_initial_session
from test_bm29_native_scene_elapsed import combat_step
from test_candidate import catalog
from test_candidate_v8 import validate


def ordinary_session(*,wall=False):
    # Reuse actual initial L5 spell selection, then construct a separate Source.
    # No measured owner, receipt or Source is converted after arena construction.
    selected=_selected_initial_session()
    raw=selected.ir.model_dump(mode='json')
    raw['measured_scenes']=[]
    raw['object_placements']=[]
    if wall:
        geometry=raw['encounters'][0]['geometry']
        geometry['blocked_cells']=[dict(x=x,y=6) for x in range(15)]
        geometry['surfaces']=[row for row in geometry['surfaces'] if row['y']!=6]
    session=DistrictSession(validate(raw),list(selected.state.party.records.values()),
        catalog=catalog(),rng=random.Random(27))
    session.execute('accept',expected_revision=session.state.revision)
    session.travel('door',expected_revision=session.state.revision)
    session.execute('start.encounter.probe',expected_revision=session.state.revision,confirmed=True)
    for _ in range(64):
        game=session._work.game
        if (not game.deployment_pending and not game.initiative_ties and game._pending is None
                and game.pending_decision is None and game.active_unit_id=='sorcerer'):
            return session
        combat_step(session)
    raise AssertionError('Actual Initiative did not reach the ordinary source caster')


def pin(session):
    game=session._work.game
    caster=game.units['sorcerer']
    return (session.rng_state(),caster.action_available,caster.bonus_available,caster.spell_slots_3,
        deepcopy(caster.feature_uses),{key:(row.hp,row.dead) for key,row in game.units.items()},
        deepcopy(session.state.authored_objects))


def request(session,action):
    return session.combat(action,expected_revision=session.state.revision)


def test_actual_flat_authored_prepare_preview_cancel_and_paid_fireball_once():
    session=ordinary_session()
    game=session._work.game
    caster=game.units['sorcerer']
    assert game.botanical_context is not None and game.grid.heights
    assert getattr(game,'_botanical_scene_owner',None) is None
    assert _ordinary_authored_fireball_context(game) is game.botanical_context
    assert not session.program.measured_scenes and not session.state.scene_positions
    assert 'fireball' in caster.spell_selection.prepared and caster.spell_slots_3==2
    before=pin(session)
    row=next(row for row in game.to_state().combat_actions if row.id=='fireball')
    assert row.enabled and row.group=='spell'
    aim=Vec2(x=7,y=5)
    volume=game._fireball_volume(caster,game._effective_ability(caster,get_ability('fireball')),
        FireballPoint(x=aim.x,y=aim.y))
    assert volume.geometry=='ordinary_grid' and [row.unit_id for row in volume.creatures]==['enemy']
    request(session,CastAction(unit_id=caster.id,ability_id='fireball',target=aim))
    assert pin(session)==before
    assert session._work.game.to_state().ability_tiles
    request(session,ArmAction(unit_id=caster.id,action_id=None))
    assert pin(session)==before
    request(session,CastAction(unit_id=caster.id,ability_id='fireball',target=aim))
    request(session,CastAction(unit_id=caster.id,ability_id='fireball',confirm=True))
    game=session._work.game
    assert game.units[caster.id].spell_slots_3==1 and not game.units[caster.id].action_available
    assert game.units['enemy'].hp<before[5]['enemy'][0]
    playback=game.to_state().playback
    assert playback.ability_id=='fireball' and playback.projectile.target==aim
    paid=session.rng_state()
    for _ in range(16):
        if session._work.game is None or session._work.game._pending is None:break
        combat_step(session)
    else:raise AssertionError('Actual Fireball playback did not finish')
    caster=(session._work.game.units[caster.id] if session._work.game is not None
            else session.state.party.units[caster.id])
    assert caster.spell_slots_3==1 and session.rng_state()==paid


def test_flat_source_wall_blocks_aim_and_blast_from_actual_origin_without_spend():
    session=ordinary_session(wall=True)
    game=session._work.game
    caster=game.units['sorcerer']
    before=pin(session)
    ability=game._effective_ability(caster,get_ability('fireball'))
    assert Vec2(x=7,y=5) not in game._fireball_grid_aims(caster,ability)
    volume=game._fireball_volume(caster,ability,FireballPoint(x=7,y=7))
    assert volume.geometry=='ordinary_grid'
    assert not any(row.y<6 for row in volume.cells)
    with pytest.raises(ValueError,match='clear path'):
        request(session,CastAction(unit_id=caster.id,ability_id='fireball',target=Vec2(x=7,y=5)))
    assert pin(session)==before


@pytest.mark.parametrize('corruption',['height','flight','context','grid','source_scene'])
def test_flat_admission_refuses_nonflat_or_fabricated_source_without_spend(corruption):
    session=ordinary_session()
    game=session._work.game
    if corruption=='height':game.units['enemy'].position.z=5
    elif corruption=='flight':game.units['enemy'].flight_altitude_feet=10
    elif corruption=='context':game.botanical_context=object()
    elif corruption=='grid':game.grid=replace(game.grid,heights=())
    else:
        source=next(row.ir for row in session.program.packages if row.ir.id==session.program.id)
        from adventure.botanical_scene_declarations import MeasuredSceneDeclaration
        source.measured_scenes.append(MeasuredSceneDeclaration.model_validate(dict(
            location='room',encounter='encounter.probe',initial_deployment=dict(
                kind='existing_southern_formation',origin=dict(x=6,y=12),support_feet=0))))
    before=pin(session)
    with pytest.raises(ValueError,match='scene_runtime_actual_current_owner_required'):
        game._fireball_volume(game.units['sorcerer'],get_ability('fireball'),FireballPoint(x=7,y=5))
    assert pin(session)==before


def test_stripped_measured_owner_never_falls_back_to_flat_adapter():
    from test_bm28_measured_fireball import diagnostic,snapshot
    _,work,game,caster=diagnostic(gallery=False)
    del game._botanical_scene_owner
    before=snapshot(work,game)
    with pytest.raises(ValueError,match='scene_runtime_actual_current_owner_required'):
        game._fireball_volume(caster,get_ability('fireball'),FireballPoint(x=7,y=5))
    assert snapshot(work,game)==before
