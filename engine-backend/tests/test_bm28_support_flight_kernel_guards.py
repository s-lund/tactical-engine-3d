"""Flight kernel boundary guards using actual paid Source factories.

These exact causal definitions originated in the optional performance packet.
Body-query optimization is deferred; only the scalar kernel is under test.
"""
import pytest
from test_bm28_support_flight import paid_top, snapshot

def invoke(kernel, name, frame, adapter):
    above=kernel.FlightWaypoint(frame.start.x,frame.start.y,frame.start.height_feet+5,'flight')
    route=kernel.FlightRoute(frame.actor.id,frame.context,frame.movement_kind,0.,(frame.start,),())
    if name=='_valid_point':return kernel._valid_point(frame,frame.start,support_adapter=adapter)
    if name=='_clear':return kernel._clear(frame,frame.start,support_adapter=adapter)
    if name=='_point':return kernel._point(frame,frame.start.x,frame.start.y,frame.start.height_feet,support_adapter=adapter)
    if name=='_edge':return kernel._edge(frame,frame.start,above,support_adapter=adapter)
    if name=='landing_reason':return kernel.landing_reason(frame,frame.start,support_adapter=adapter)
    if name=='flight_reachable':return kernel.flight_reachable(frame,1.,ground_allowance_squares=1.,support_adapter=adapter)
    return kernel.flight_legal_prefix(frame,route,1.,ground_allowance_squares=1.,support_adapter=adapter)


@pytest.mark.parametrize('name',['_valid_point','_clear','_point','_edge','landing_reason',
    'flight_reachable','flight_legal_prefix'])
def test_each_synchronous_public_query_rechecks_actual_rng_before_return(name,monkeypatch):
    import adventure.botanical_flight as kernel
    from game_botanical_support_flight import _frame_scope
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    private='_pure_'+name.lstrip('_')
    original=getattr(kernel,private)
    entered=[]

    def diagnostic_draw(*args,**kwargs):
        entered.append(True)
        work.rng.random()  # Actual RNG corruption; never a substituted RNG.
        return original(*args,**kwargs)

    monkeypatch.setattr(kernel,private,diagnostic_draw)
    with _frame_scope(game,actor) as (frame,adapter):
        try:
            with pytest.raises(ValueError,match='stale_actual_frame_owner'):
                invoke(kernel,name,frame,adapter)
        finally:
            work.rng.setstate(rng)
    assert entered
    assert (work.state,game.units,game._measured_movement)==before
    assert work.rng.getstate()==rng and game.units[actor.id] is actor


def test_public_neighbors_refuses_actual_rng_change_on_external_resume():
    import adventure.botanical_flight as kernel
    from game_botanical_support_flight import _frame_scope
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    with _frame_scope(game,actor) as (frame,adapter):
        edges=kernel._neighbors(frame,frame.start,support_adapter=adapter)
        first=next(edges)
        assert type(first) is kernel.FlightEdge
        work.rng.random()
        try:
            with pytest.raises(ValueError,match='stale_actual_frame_owner'):
                next(edges)
        finally:
            work.rng.setstate(rng)
            edges.close()
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


def test_subclass_waypoint_uses_original_checked_fallback(monkeypatch):
    import adventure.botanical_flight as kernel
    from game_botanical_support_flight import _frame_scope
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    class DiagnosticWaypoint(kernel.FlightWaypoint):
        pass
    original=kernel._legacy_valid_point
    calls=[]
    def counted(*args,**kwargs):
        calls.append(True)
        return original(*args,**kwargs)
    monkeypatch.setattr(kernel,'_legacy_valid_point',counted)
    with _frame_scope(game,actor) as (frame,adapter):
        point=DiagnosticWaypoint(frame.start.x,frame.start.y,frame.start.height_feet,frame.start.mode)
        expected=original(frame,point,support_adapter=adapter)
        assert kernel._valid_point(frame,point,support_adapter=adapter)==expected
    assert calls and (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


def test_callback_scalar_keeps_original_checked_fallback_and_refuses_rng_change(monkeypatch):
    import adventure.botanical_flight as kernel
    from game_botanical_support_flight import _frame_scope
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    class DiagnosticHeight(int):
        def __eq__(self,other):
            work.rng.random()
            return int.__eq__(self,other)
    original=kernel._legacy_point
    calls=[]
    def counted(*args,**kwargs):
        calls.append(True)
        return original(*args,**kwargs)
    monkeypatch.setattr(kernel,'_legacy_point',counted)
    with _frame_scope(game,actor) as (frame,adapter):
        try:
            with pytest.raises(ValueError,match='stale_actual_frame_owner'):
                kernel._point(frame,5,10,DiagnosticHeight(5),support_adapter=adapter)
        finally:
            work.rng.setstate(rng)
    assert calls and (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


def test_subclass_route_keeps_original_checked_prefix_fallback(monkeypatch):
    import adventure.botanical_flight as kernel
    from game_botanical_support_flight import _frame_scope
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    class DiagnosticRoute(kernel.FlightRoute):
        pass
    original=kernel._legacy_flight_legal_prefix
    calls=[]
    def counted(*args,**kwargs):
        calls.append(True)
        return original(*args,**kwargs)
    monkeypatch.setattr(kernel,'_legacy_flight_legal_prefix',counted)
    with _frame_scope(game,actor) as (frame,adapter):
        route=DiagnosticRoute(actor.id,frame.context,frame.movement_kind,0.,(frame.start,),())
        expected=original(frame,route,1.,ground_allowance_squares=1.,support_adapter=adapter)
        assert kernel.flight_legal_prefix(frame,route,1.,ground_allowance_squares=1.,support_adapter=adapter)==expected
    assert calls and (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
