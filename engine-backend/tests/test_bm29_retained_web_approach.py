"""Synthetic declaration, actual native Web aftermath and quiet approach.

Movement pp13-15 and Giant Spider pp350-351, rules/SRD_CC_v5.2.pdf; NOTICE.
This is a ground-path regression, not vertical-contact or player acceptance.
"""
from copy import deepcopy

import pytest

from game_botanical_quiet_movement import QuietMoveBegin,QuietWebApproach
from test_bm29_measured_object_round import retained_web_session
from test_bm29_quiet_movement import ack,receipt


def test_actual_retained_web_approach_binds_offered_path_and_commits_one_round(tmp_path):
    session,store,key=retained_web_session(tmp_path,approach=True)
    web=deepcopy(session.state.monster_webs[key])
    bound=web.target_hero
    hero=next(hero for hero in ('fighter','rogue','sorcerer','cleric') if hero!=bound)
    assert web.hp==5 and 'restrained' in session.state.party.units[bound].conditions
    assert session.state.web_aftermath_positions
    corpse=deepcopy(session.state.native_scene_receipts['room'].dead_bodies)
    assert corpse and corpse[0].dead
    before,baseline,work,rng=session.state,deepcopy(session.saved_record()),session._work,session.rng_state()
    view=session.quiet_movement_view(hero=hero)
    choices=[(row,binding) for row in view.destinations if row.duration_rounds==1
        for binding in row.web_approaches if binding.object_id==key]
    assert choices
    destination,binding=min(choices,key=lambda pair:(len(pair[1].path),pair[0].target.x,pair[0].target.y))
    assert binding.action=='approach.native'
    assert session.actions[binding.action].resolution.operation.encounter==web.encounter
    origin=receipt(session,hero)
    expected=[(cell.x,cell.y) for cell in binding.path]
    assert expected[0]==(origin.x,origin.y)
    assert expected[-1]==(destination.target.x,destination.target.y)
    assert session.quiet_movement_view(hero=hero)==view
    own=session.quiet_movement_view(hero=bound)
    assert not any(row.object_id==key for target in own.destinations for row in target.web_approaches)

    stale=list(binding.path)
    stale[0]=stale[0].model_copy(update=dict(x=(stale[0].x+1)%view.game.width))
    stale=QuietWebApproach(action=binding.action,object_id=key,path=stale)
    for actor,chosen,error in ((hero,stale,'web_approach_actual_offered_path_required'),
            (bound,binding,'quiet_move_hero_cannot_move')):
        with pytest.raises(ValueError,match=error):
            session.begin_quiet_movement(QuietMoveBegin(type='quiet_move_begin',hero=actor,
                target=destination.target,web_approach=chosen),expected_revision=before.revision)
        assert session.saved_record()==baseline and session._work is work
        assert session.rng_state()==rng and session.state.elapsed_rounds==before.elapsed_rounds
        assert getattr(session,'_pending_quiet_movement',None) is None

    view=session.begin_quiet_movement(QuietMoveBegin(type='quiet_move_begin',hero=hero,
        target=destination.target,web_approach=binding),expected_revision=before.revision)
    assert session.saved_record()==baseline and session._work is work
    walked=[]
    for _ in range(16):
        if view.pending is None:break
        playback=view.game.playback
        assert playback is not None and playback.kind=='move'
        segment=[(cell.x,cell.y) for cell in playback.path]
        if walked:
            assert walked[-1]==segment[0]
            walked.extend(segment[1:])
        else:walked.extend(segment)
        view=ack(session,view)
    else:raise AssertionError('Actual offered approach did not reach its acknowledged endpoint')
    assert walked==expected
    endpoint=receipt(session,hero)
    assert (endpoint.x,endpoint.y,endpoint.absolute_feet)==(
        destination.target.x,destination.target.y,destination.target.support_feet)
    assert endpoint.object_support is None
    assert session.state.revision==before.revision+1
    assert session.state.elapsed_rounds==before.elapsed_rounds+1
    assert session.state.native_scene_receipts['room'].elapsed_rounds==session.state.elapsed_rounds
    assert session.state.native_scene_receipts['room'].dead_bodies==corpse
    assert session.state.monster_webs[key]==web
    assert 'restrained' in session.state.party.units[bound].conditions
    assert session.state.party.units[hero].hp==before.party.units[hero].hp
    assert session.rng_state()==rng
    assert session._pending_quiet_movement is None and session._work.game is None
    assert store.get(session.instance_id)==session.saved_record()
