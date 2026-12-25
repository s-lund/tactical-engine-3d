"""Actual pending-frame typing; quiet measured construction remains held."""
from copy import deepcopy
import pytest
from adventure.district_object_round import ObjectActionRound,ObjectRoundFrame
from game import GameSession
from game_authored_object_measured import MeasuredObjectPlacement
from test_bm29_object_attack_round import core,staged

def test_actual_round_frame_preserves_explicit_type_and_immutable_declaration(core):
    program,work,pending=staged(core)
    value=MeasuredObjectPlacement(object_id='object.cabinet',location_id='room',encounter_id='encounter.probe',position=(5,10),footprint_w=1,footprint_h=1,support_feet=0,foot_feet=0,body_feet=5,solid=True,cover_degree='total',target_sample_offset_feet=5)
    frame=ObjectRoundFrame.model_validate(dict(pending.frame.model_dump(exclude={'objects'}),objects={'object.cabinet':value}))
    assert frame.objects['object.cabinet'] is deepcopy(frame).objects['object.cabinet'] is value
    assert type(value) is MeasuredObjectPlacement
    before,rng=deepcopy(work.state),work.rng.getstate()
    # Existing ordinary pending frame lacks actual initialized measured Source
    # geometry/quiet scene. No approval flag or empty context may admit it.
    with pytest.raises(ValueError,match='botanical_flight_actual_context_required'):
        ObjectActionRound.prepare(program,work,pending.action_id,pending.definition,pending.intent,frame,GameSession)
    assert work.state==before and work.rng.getstate()==rng and work.game is None
