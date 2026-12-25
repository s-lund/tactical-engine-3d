"""UNEXECUTED actual settlement rollback regression; no earned play claim.

Movement/Flying-Falling, rules/SRD_CC_v5.2.pdf; see NOTICE. Reuse the original
paid-Fly/top fixture. Source corruption below is diagnostic rejection input.
"""
import pytest

from models import FlightMoveAction, SettleMoveAction
from test_bm28_support_flight import paid_top, snapshot


def test_rejected_second_actual_flight_edge_restores_original_resources_and_aliases(monkeypatch):
    import game_botanical_support_flight as consumer
    _,work,game,_,actor=paid_top()
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':5,'y':10,'height_feet':15}))
    before,rng=snapshot(work,game)
    owner=game._botanical_scene_owner
    state,units,pending=work.state,game.units,game._pending
    party_actor=state.party.units[actor.id]
    registry=game._botanical_object_supports
    registration=registry[actor.id]
    objects,containers=state.authored_objects,state.containers
    object_row=objects['object.cabinet']
    native,aftermath=state.monster_webs,state.web_aftermath_positions
    movement=game._measured_movement
    ledger=movement[actor.id]
    field_set,private,extra=actor.__pydantic_fields_set__,actor.__pydantic_private__,actor.__pydantic_extra__
    original_commit=consumer._commit_edge
    completed=[]

    def reject_second_commit(actual_game,actual_actor,actual_pending,edge,frame,adapter):
        assert actual_game is game and actual_actor is actor and actual_pending is pending
        if not completed:
            result=original_commit(actual_game,actual_actor,actual_pending,edge,frame,adapter)
            completed.append(edge)
            assert actor.movement_mode=='flight' and actor.flight_altitude_feet==10
            assert actor.id not in registry
            return result
        # The first real edge has also paid distance before this second call.
        assert len(completed)==1 and ledger.spent>before[2][actor.id].spent
        row=next(row for row in adapter.program.authored_objects if row.id=='object.cabinet')
        armor=row.armor_class
        row.armor_class=armor+1
        try:
            return original_commit(actual_game,actual_actor,actual_pending,edge,frame,adapter)
        finally:
            row.armor_class=armor

    monkeypatch.setattr(consumer,'_commit_edge',reject_second_commit)
    with pytest.raises(ValueError,match='changed_source_before_actual_commit'):
        game.apply(SettleMoveAction())
    assert len(completed)==1 and consumer._FRAME.get() is None and consumer._COMMIT.get() is None
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    assert game._botanical_scene_owner is owner and owner.work is work and owner.game is game
    assert work.state is state and work.game is game and game.rng is work.rng
    assert game.units is units and units[actor.id] is actor and state.party.units[actor.id] is party_actor
    assert game._pending is pending
    assert game._botanical_object_supports is registry and registry[actor.id] is registration
    assert registration.unit is actor
    assert state.authored_objects is objects and objects['object.cabinet'] is object_row
    assert state.containers is containers and state.monster_webs is native
    assert state.web_aftermath_positions is aftermath
    assert game._measured_movement is movement and movement[actor.id] is ledger
    assert actor.__pydantic_fields_set__ is field_set
    assert actor.__pydantic_private__ is private and actor.__pydantic_extra__ is extra
    # An actual read-only Source scope must still admit these same original refs.
    with consumer._frame_scope(game,actor) as (frame,adapter):
        assert adapter.work is work and adapter.state is state and adapter.actor is actor


def test_actual_settlement_refuses_mutable_hash_positions_before_any_commit(monkeypatch):
    import game_botanical_support_flight as consumer
    _,work,game,_,actor=paid_top()
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':5,'y':10,'height_feet':10}))
    before,rng=snapshot(work,game)
    pending=game._pending
    registration=game._botanical_object_supports[actor.id]
    entered=[]
    equality=[]
    original_commit=consumer._commit_edge

    class DiagnosticMutableKey:
        def __init__(self):
            self.payload=[]
        def __hash__(self):
            return 37
        def __eq__(self,other):
            equality.append(True)
            return type(other) is type(self) and self.payload==other.payload

    def counted_commit(*args,**kwargs):
        entered.append(True)
        return original_commit(*args,**kwargs)

    monkeypatch.setattr(consumer,'_commit_edge',counted_commit)
    key=DiagnosticMutableKey()
    # Diagnostic storage, not an authored resource or player-earned authority.
    # One actual fixture exercises direct and recursively nested hash positions.
    containers=[{key:'diagnostic'}, {key}, frozenset({key}),
                {('diagnostic',key):True}, {frozenset({key})}]
    for container in containers:
        game._diagnostic_rollback_hash_position=container
        try:
            with pytest.raises(ValueError,match='support_flight_actual_rollback_storage_required'):
                game.apply(SettleMoveAction())
            assert game._diagnostic_rollback_hash_position is container
            assert not entered and not equality and key.payload==[]
            assert game._pending is pending and game.units[actor.id] is actor
            assert game._botanical_object_supports[actor.id] is registration
            assert (work.state,game.units,game._measured_movement)==before
            assert work.rng.getstate()==rng and game.rng is work.rng
            assert consumer._FRAME.get() is None and consumer._COMMIT.get() is None
        finally:
            del game._diagnostic_rollback_hash_position
