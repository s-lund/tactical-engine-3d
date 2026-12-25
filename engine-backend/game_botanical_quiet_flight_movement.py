"""Actual quiet flight prefixes over the unchanged SourceA/Support kernel.

Fly p133, Movement pp13-14, Opportunity Attacks p15, Flying/Falling p182,
rules/SRD_CC_v5.2.pdf; NOTICE. No combat turn, ledger reset or raw Fly source.
"""
from dataclasses import dataclass
import math

from adventure.botanical_flight import (
    FlightRoute, FlightWaypoint, _clear, _edge, flight_legal_prefix, flight_reachable,
)
from game_botanical_flight_sources import checked_fly_source
from game_botanical_support_flight import (
    _FRAME, _checked_adapter, _frame_scope, _forecast_body, _source_signature, _top_ref,
)
from game_playback import PendingCombat, PendingMove

_EPS = 1e-9


@dataclass
class _PendingQuietFlightMove(PendingMove):
    flight_route: FlightRoute | None = None
    first: int = 0
    last: int = 0


class QuietFlightExecution:
    """Only _Execution's original Work/pending chain can commit these routes."""

    def flight_speed(self, mode):
        from srd.mastery import effective_speed
        if mode == 'ground':
            return float(effective_speed(self.actor))
        source = checked_fly_source(self.game, self.actor)
        return float(source.effective_fly_speed_feet / 5) if source else 0.

    def flight_point(self):
        body = self.body()
        return FlightWaypoint(body.x, body.y, body.foot_feet, self.actor.movement_mode)

    def _flight_facings(self, route):
        facing = self.actor.facing
        facings = []
        for edge in route.edges:
            facing = edge.facing or facing
            facings.append(facing)
        return facings

    def flight_routes(self):
        if checked_fly_source(self.game, self.actor) is None:
            return {}
        with _frame_scope(self.game, self.actor) as (frame, adapter):
            # Positive shortest paths are simple. This bounds the actual finite
            # voxel graph, not an actor allowance or a movement resource grant.
            ceiling = frame.context.ceiling_feet
            if ceiling is None:
                raise ValueError('quiet_flight_declared_ceiling_required')
            count = frame.context.width * frame.context.height * (1 + ceiling // 5)
            return flight_reachable(frame, float(2 * count),
                ground_allowance_squares=float(2 * count), support_adapter=adapter)

    def flight_destination_rows(self):
        """Query-local scalar batching, never a cache or commit permission."""
        if checked_fly_source(self.game, self.actor) is None:
            return ()
        from game_botanical_support_actions import _cells, _distance
        from game_c5_fear import frightened_sources
        from game_botanical_scene_elapsed import fear_retreat_anchor
        with _frame_scope(self.game, self.actor) as (frame, adapter):
            ceiling = frame.context.ceiling_feet
            if ceiling is None:
                return ()
            bound = float(2 * frame.context.width * frame.context.height * (1 + ceiling // 5))
            routes = flight_reachable(frame, bound,
                ground_allowance_squares=bound, support_adapter=adapter)
            # The original bounded kernel has enumerated every legal standing
            # endpoint on this finite graph. Membership is used only to filter
            # these derived view rows; settlement repeats original kernel guards.
            standing = set(routes) | {frame.start}
            speeds = {mode: self.flight_speed(mode) for mode in ('ground', 'flight')}
            bodies = {body.id: body for body in (frame.actor, *frame.bodies)}
            fears = []
            for source in frightened_sources(self.game, self.actor):
                actual = bodies.get(source.id)
                anchor = None if actual is not None else fear_retreat_anchor(self.game, source)
                if actual is None and anchor is None:
                    return ()
                fears.append((actual, anchor))
            webs = tuple(self.game._web_areas())
            def distance(body, actual, anchor):
                if actual is not None:
                    return _distance(body, actual)
                return min(max(5 * abs(x-sx), 5 * abs(y-sy),
                    abs(body.foot_feet-anchor.absolute_feet))
                    for x, y in _cells(body)
                    for sx in range(anchor.x, anchor.x+anchor.width)
                    for sy in range(anchor.y, anchor.y+anchor.height))
            rows = []
            for point, route in routes.items():
                if not route.edges:
                    continue
                prefix, interval, rounds = 0., 0., 0
                legal, interval_fits = True, True
                for edge in route.edges:
                    before, after = (_forecast_body(frame, p) for p in (edge.start, edge.end))
                    if any(distance(after, actual, anchor) < distance(before, actual, anchor)
                           for actual, anchor in fears):
                        legal = False
                        break
                    if edge.start not in standing and self._flight_observers(frame, edge):
                        legal = False
                        break
                    if edge.end not in standing and any(
                            not self.game._web_contact(self.actor, area, _cells(before),
                                height_feet=before.foot_feet)
                            and self.game._web_contact(self.actor, area, _cells(after),
                                height_feet=after.foot_feet) for _, area in webs):
                        legal = False
                        break
                    prefix += edge.cost
                    speed = speeds[edge.speed_mode]
                    if not math.isfinite(speed) or prefix > speed + _EPS:
                        legal = False
                        break
                    interval_fits = interval_fits and interval + prefix <= speed + _EPS
                    if edge.end in standing:
                        if not interval_fits:
                            rounds += 1
                            interval = 0.
                        interval += prefix
                        if interval + _EPS >= speed:
                            rounds += 1
                            interval = 0.
                        prefix = 0.
                        interval_fits = True
                if legal and not prefix:
                    duration = max(1, rounds + int(interval > _EPS))
                    rows.append((point, route, duration))
        return tuple(rows)

    def flight_begin(self):
        target = self.request.target
        route = next((route for point, route in self.flight_routes().items()
            if (point.x, point.y, point.height_feet) == (target.x, target.y, target.height_feet)), None)
        if route is None or not route.edges:
            raise ValueError('quiet_flight_choose_actual_reachable_destination')
        self.flight_plan = route
        with _frame_scope(self.game, self.actor) as (frame, adapter):
            self._flight_transit(frame, adapter, route)
        from game_botanical_quiet_movement import _seen
        self.initial_seen = frozenset(_seen(self.game)[1])
        self.schedule()

    def _flight_observers(self, frame, edge):
        from game_botanical_support_actions import _distance, _visible
        from srd.opportunity import can_make_opportunity
        from srd.status import charmed_by
        if 'disengage' in self.actor.conditions:
            return ()
        bodies = {body.id: body for body in (frame.actor, *frame.bodies)}
        before, after = (_forecast_body(frame, point) for point in (edge.start, edge.end))
        forecast = dict(bodies, **{self.actor.id: before})
        return tuple(sorted((unit for unit in self.game.units.values()
            if unit.id in bodies and unit.controller != self.actor.controller
            and unit.id != self.actor.id and can_make_opportunity(unit)
            and not charmed_by(unit, self.actor) and _visible(self.game, unit, self.actor, forecast)
            and _distance(bodies[unit.id], before) <= unit.range_feet
                < _distance(bodies[unit.id], after)), key=lambda unit: unit.id))

    def _flight_transit(self, frame, adapter, route):
        from game_botanical_support_actions import _cells
        from game_c5_fear import frightened_sources
        from game_botanical_scene_elapsed import fear_retreat_anchor
        from game_botanical_support_actions import _distance
        bodies = {body.id: body for body in (frame.actor, *frame.bodies)}
        speeds = {mode: self.flight_speed(mode) for mode in ('ground', 'flight')}
        distance = 0.
        for edge in route.edges:
            before, after = (_forecast_body(frame, point) for point in (edge.start, edge.end))
            for source in frightened_sources(self.game, self.actor):
                actual = bodies.get(source.id)
                if actual is not None:
                    closer = _distance(after, actual) < _distance(before, actual)
                else:
                    anchor = fear_retreat_anchor(self.game, source)
                    if anchor is None:
                        raise ValueError('quiet_flight_actual_fear_source_geometry_required')
                    def historical(body):
                        return min(max(5 * abs(x-sx), 5 * abs(y-sy),
                            abs(body.foot_feet-anchor.absolute_feet))
                            for x, y in _cells(body)
                            for sx in range(anchor.x, anchor.x+anchor.width)
                            for sy in range(anchor.y, anchor.y+anchor.height))
                    closer = historical(after) < historical(before)
                if closer:
                    raise ValueError('quiet_flight_frightened_closer_edge')
            before_clear = _clear(frame, edge.start, standing=True, support_adapter=adapter)
            after_clear = _clear(frame, edge.end, standing=True, support_adapter=adapter)
            if (not before_clear and self._flight_observers(frame, edge)):
                raise ValueError('quiet_flight_nonstanding_interrupt_unavailable')
            if not after_clear and any(
                    not self.game._web_contact(self.actor, area,
                        _cells(before), height_feet=before.foot_feet)
                    and self.game._web_contact(self.actor, area,
                        _cells(after), height_feet=after.foot_feet)
                    for _, area in self.game._web_areas()):
                raise ValueError('quiet_flight_nonstanding_web_contact_unavailable')
            distance += edge.cost
            speed = speeds[edge.speed_mode]
            if not math.isfinite(speed) or distance > speed + _EPS:
                raise ValueError('quiet_flight_standing_prefix_exceeds_actual_speed')
            if after_clear:
                distance = 0.
        if distance:
            raise ValueError('quiet_flight_standing_destination_required')

    def flight_schedule(self):
        route = self.flight_plan
        if self.flight_point() != route.path[self.index]:
            self.finish('changed_origin')
            return
        if self.index == len(route.edges):
            self.finish('arrived')
            if self.state.mode != 'explore' or self.flight_point() != route.path[-1]:
                self.reason = 'interrupted'
            return
        with _frame_scope(self.game, self.actor) as (frame, adapter):
            last = next((index for index in range(self.index + 1, len(route.path))
                if _clear(frame, route.path[index], standing=True, support_adapter=adapter)), None)
            held = last is None
            if not held:
                part = self.game._flight_slice(route, self.index, last)
                ground, air = (max(0., self.flight_speed(mode) - self.meter.interval_distance)
                               for mode in ('ground', 'flight'))
                checked = flight_legal_prefix(frame, part, air,
                    ground_allowance_squares=ground, support_adapter=adapter).route
                try:
                    self._flight_transit(frame, adapter, part)
                except ValueError:
                    held = True
                fits = checked is not None and checked == part
                if not fits and not held:
                    fresh = flight_legal_prefix(frame, part, self.flight_speed('flight'),
                        ground_allowance_squares=self.flight_speed('ground'), support_adapter=adapter).route
                    held = fresh != part
                observers = self._flight_observers(frame, part.edges[0]) if fits and not held else ()
        if held:
            self.finish('changed_path')
            return
        if not fits:
            if self.meter.interval_executed:
                self._tick()
                self.meter.interval_distance = 0.
                self.schedule()
            else:
                self.finish('changed_path')
            return
        pending = _PendingQuietFlightMove(unit_id=self.actor.id,
            path=[(point.x, point.y) for point in part.path],
            facings=self._flight_facings(part),
            flight_route=part, first=self.index, last=last, cancellable=True)
        self.pending_moves.append(pending)
        for observer in observers:
            self.game._enqueue(PendingCombat(attacker_id=observer.id,
                defender_id=self.actor.id, opportunity=True))
        self.game._enqueue(pending)
        self.observe_oa()

    def flight_validate(self, pending, *, endpoint=None):
        self.identity()
        if (type(pending) is not _PendingQuietFlightMove
                or not any(pending is original for original in self.pending_moves)
                or self.game.units.get(pending.unit_id) is not self.actor
                or pending.free or pending.award is not None or pending.movement_kind != 'ordinary'
                or pending.first != self.index or not self.movable()
                or not self.index < pending.last <= len(self.flight_plan.edges)):
            return False
        expected = self.game._flight_slice(self.flight_plan, pending.first, pending.last)
        if (pending.flight_route != expected
                or pending.path != [(point.x, point.y) for point in expected.path]
                or len(pending.facings) != len(expected.edges)
                or expected.path[0] != self.flight_point()):
            return False
        stop = expected.path[-1] if endpoint is None else endpoint
        if stop not in expected.path:
            return False
        index = expected.path.index(stop)
        if not index:
            return True
        part = self.game._flight_slice(expected, 0, index)
        with _frame_scope(self.game, self.actor) as (frame, adapter):
            ground, air = (max(0., self.flight_speed(mode) - self.meter.interval_distance)
                           for mode in ('ground', 'flight'))
            checked = flight_legal_prefix(frame, part, air,
                ground_allowance_squares=ground, support_adapter=adapter).route
            try:
                self._flight_transit(frame, adapter, part)
            except ValueError:
                return False
        if checked != part:
            return False
        # An actual OA may turn the defender before its vertical playback.
        pending.facings = self._flight_facings(expected)
        return True

    def flight_move(self, pending, stop=None):
        from game_botanical_quiet_movement import _CompletedCost, _CURRENT, _seen
        if _CURRENT.get() is not self or self.native.processing:
            raise ValueError('quiet_flight_actual_execution_scope_required')
        stop = pending.flight_route.path[-1] if stop is None else stop
        if not self.flight_validate(pending, endpoint=stop):
            self.game._pending, self.game._playback_queue = None, []
            self.finish('interrupted')
            return
        end = pending.flight_route.path.index(stop)
        for edge in pending.flight_route.edges[:end]:
            first, before = self.index, self.current_point()
            speed = self.flight_speed(edge.speed_mode)
            with _frame_scope(self.game, self.actor) as (frame, adapter):
                if _edge(frame, edge.start, edge.end, support_adapter=adapter) != edge:
                    raise ValueError('quiet_flight_actual_commit_edge_changed')
                chosen = frame, adapter
            token = _FRAME.set(adapter)
            try:
                self.identity()
                _checked_adapter(*chosen)
                if (self.game._pending is not pending or pending.first > self.index
                        or self.flight_point() != edge.start
                        or _source_signature(self.game, self.owner) != adapter.source_signature):
                    raise ValueError('quiet_flight_actual_pending_edge_required')
                from game_botanical_object_support import detach_actual_support, _install_support
                ref = _top_ref(frame, adapter, edge.end) if edge.end.mode == 'ground' else None
                previous = set(self.actor.occupied_cells())
                detach_actual_support(self.game, self.actor)
                self.actor.position.x, self.actor.position.y = edge.end.x, edge.end.y
                self.actor.movement_mode = edge.end.mode
                self.actor.flight_altitude_feet = edge.end.height_feet if edge.end.mode == 'flight' else 0
                if ref is not None:
                    _install_support(self.game, self.actor, ref)
                if edge.facing:
                    self.actor.facing = edge.facing
                self.actor.moved_this_turn = True
            finally:
                _FRAME.reset(token)
            self.index += 1
            self.meter.distance += edge.cost
            self.meter.interval_distance += edge.cost
            self.completed_costs.append(_CompletedCost(pending, first, self.index,
                before, self.current_point(), edge.cost, speed))
            self.meter.executed = self.meter.interval_executed = True
            if getattr(self.game, '_monster_web_context', None) is not None:
                self.game.refresh_monster_web_contacts()
            self.game._web_enter(self.actor, previous, previous_height_feet=edge.start.height_feet)
        self.game._pending = None
        if self.game._playback_queue:
            raise ValueError('quiet_flight_unexpected_retained_tail')
        if self.game.pending_decision is None and self.meter.interval_distance + _EPS >= speed:
            self._tick()
            self.meter.interval_distance = max(0., self.meter.interval_distance - speed)
            self.meter.interval_executed = self.meter.interval_distance > _EPS
        if stop != pending.flight_route.path[-1]:
            self.finish('cancelled')
        elif any(key not in self.initial_seen and self.game.units[key].controller == 'ai'
                 and not self.game.units[key].dead for key in _seen(self.game)[1]):
            self.finish('discovery')

    def flight_cancel(self, action):
        pending = self.game._pending
        if type(pending) is not _PendingQuietFlightMove or not pending.cancellable:
            raise ValueError('quiet_flight_no_cancellable_path')
        stop = next((point for point in pending.flight_route.path
            if (point.x, point.y, point.height_feet) ==
               (action.stop.x, action.stop.y, action.stop.height_feet)), None)
        if stop is None:
            raise ValueError('quiet_flight_choose_retained_physical_stop')
        if stop == pending.flight_route.path[0]:
            self.game._pending, self.game._playback_queue = None, []
            self.finish('cancelled')
            return
        if not self.flight_validate(pending, endpoint=stop):
            raise ValueError('quiet_flight_choose_legal_retained_stop')
        self.flight_move(pending, stop)
        if not self.done:
            self.finish('cancelled')
