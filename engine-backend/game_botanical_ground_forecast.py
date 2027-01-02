"""One checked synchronous search over immutable measured ground facts.

Movement/Other Creatures/Cover/Opportunity Attacks pp14–16, Fear p130,
Web p174 and Vision/Light, rules/SRD_CC_v5.2.pdf; see NOTICE. These mathematical
forecasts grant no body, movement, timer, cast or owner authority.
"""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from types import MappingProxyType

from adventure.botanical_sight import _hits
from game_botanical_support_actions import (
    _actual_frame_observation, _actual_unit, _cells, _distance,
    _capture_storage_guards, _storage_atom,
    _obstacles, _OBSERVATION, _require_geometry_readers,
    _require_ground_forecast, _terrain_forecast,
    actual_ground_forecast_body, actual_ground_forecast_risks,
)


_ACTIVE = ContextVar('actual_ground_forecast_search', default=None)
_UNREAD = object()
_MISSING = object()


@dataclass(frozen=True, slots=True)
class _Boundary:
    rows: tuple
    guards: tuple | None
    value_pin: object

    @classmethod
    def capture(cls, game):
        from game_c5_revivify_inventory_delta import _replay_fingerprint
        rows = tuple((key, getattr(game, key, _MISSING)) for key in
                     ('_measured_movement', 'difficult_terrain', 'web_turn_serial'))
        values = tuple(value for _, value in rows if value is not _MISSING)
        return cls(rows, _capture_storage_guards(values), _replay_fingerprint(values))

    def check(self, game):
        from game_c5_revivify_inventory_delta import _replay_fingerprint
        if any(_storage_atom(getattr(game, key, _MISSING)) != _storage_atom(value)
               for key, value in self.rows):
            raise ValueError('ground_forecast_search_game_inputs_changed')
        try:
            unchanged = (all(guard.unchanged() for guard in self.guards)
                         if self.guards is not None else
                         _replay_fingerprint(tuple(value for _, value in self.rows
                             if value is not _MISSING)) == self.value_pin)
        except (AttributeError, RuntimeError, TypeError):
            unchanged = False
        if not unchanged:
            raise ValueError('ground_forecast_search_game_inputs_changed')


@dataclass(frozen=True, slots=True)
class _Sight:
    id: str
    controller: str
    conditions: frozenset[str]
    senses: frozenset[str]
    unlit: frozenset[tuple[int, int]]
    revealed_to: frozenset[str]
    invisible_source: bool
    offset: int


def _web_contact(cells, feet, tiles, height):
    """Existing five-foot layer, excluding its top; scalar geometry only."""
    return bool(set(cells).intersection(tiles)) and height <= feet < height + 5


class _GroundForecast:
    """Private scalar queries that retire before the whole search returns."""

    def __init__(self, game, actor, context, bodies, boundary):
        self.game, self.actor = game, actor
        self.context, self.bodies = context, MappingProxyType(dict(bodies))
        self.active = True
        self.fallback = _OBSERVATION.get().storage_guards is None or boundary.guards is None
        self.support = self.volume = self.fog = self.webs = _UNREAD
        self.observers = None
        self.sight, self.total = {}, {}
        self.registered = False
        self.sources = {}
        self.players = None

    def _live(self):
        if type(self) is not _GroundForecast or not self.active or _ACTIVE.get() is not self:
            raise ValueError('ground_forecast_retired_query_refused')
        _actual_unit(self.game, self.actor)

    def _admit(self):
        self._live()
        if not self.registered:
            from game_botanical_scene_elapsed import refuse_unjoined_foreign_fog_forecast
            refuse_unjoined_foreign_fog_forecast(self.game)
            self.registered = True
        if self.support is _UNREAD:
            from game_botanical_object_support import current_object_support
            self.support = (current_object_support(self.game, self.actor)
                            if self.actor.controller == 'player' else None)

    def body(self, cell):
        self._admit()
        _require_ground_forecast(self.actor, cell)
        if self.fallback or self.support is not None:
            return actual_ground_forecast_body(self.game, self.actor, cell)
        body = self.bodies.get(self.actor.id)
        if body is None:
            raise ValueError('support_actions_actual_solid_or_creature_body_required')
        return body if cell == (body.x, body.y) else _terrain_forecast(self.context, body, cell)

    def distance(self, cell, source):
        self._live()
        # A historical retreat anchor is not a current creature body. Keep its
        # separately checked original reader, including exact source identity.
        if id(source) not in self.sources:
            from game_botanical_scene_elapsed import fear_retreat_anchor
            self.sources[id(source)] = fear_retreat_anchor(self.game, source)
        if self.sources[id(source)] is not None or self.game.units.get(source.id) is not source:
            from game_c5_fear import _distance as original_distance
            return original_distance(self.game, self.actor, cell, source)
        _actual_unit(self.game, source)
        body = self.body(cell)
        if source.id not in self.bodies:
            raise ValueError('support_actions_actual_solid_or_creature_body_required')
        return _distance(body, self.bodies[source.id])

    def _risk_frame(self):
        if self.volume is not _UNREAD:
            return self.volume
        from adventure.botanical_volume_navigation import volume_ground_frame
        # Keep the actual volume validator distinct from the route's existing
        # navigation graph. In particular its carrying refusal stays intact.
        self.volume = volume_ground_frame(self.game, self.actor)
        return self.volume

    def _prepare_observers(self):
        if self.observers is not None:
            return
        from srd.grapple import held_by
        from srd.opportunity import can_make_opportunity
        from srd.status import charmed_by
        carried = ({u.id for u in held_by(self.actor, self.game.units.values())}
                   if self.actor.dragging else set())
        roster = tuple(u for u in self.game.units.values() if u.id not in carried)
        self.observers = (() if 'disengage' in self.actor.conditions else tuple(sorted((
            (u.id, u.range_feet) for u in roster
            if u.id != self.actor.id and u.controller != self.actor.controller
            and can_make_opportunity(u) and not charmed_by(u, self.actor)))))

    def _sight(self, uid):
        if uid not in self.sight:
            u = self.game.units[uid]
            self.sight[uid] = _Sight(u.id, u.controller, frozenset(u.conditions),
            frozenset(u.senses), frozenset(u.unlit_cells), frozenset(u.revealed_to),
            any(e['spell'] == 'invisibility' for e in u.status_sources),
            u.measured_placement.target_sample_offset_feet if u.kind == 'authored_object' else 5)
        return self.sight[uid]

    def _total(self, observer, target):
        pair = observer, target
        if pair not in self.total:
            self.total[pair] = tuple(box for degree, boxes in _obstacles(self.game,
                self.game.units[observer], self.game.units[target] if target is not None else None,
                self.bodies) if degree == 'total' for box in boxes)
        return self.total[pair]

    def _fog(self):
        if self.fog is _UNREAD:
            from game_botanical_foreign_fog import fog_ray_tests
            from game_botanical_support_actions import support_action_scope
            with support_action_scope(self.game):
                self.fog = fog_ray_tests(self.game)
        return self.fog

    def _samples(self, unit, body):
        from los import tile_samples
        return tuple((x * 5, y * 5, body.foot_feet + unit.offset)
                     for cell in _cells(body) for x, y in tile_samples(cell))

    def _clear(self, observer, target, bodies):
        boxes = self._total(observer.id, target.id)
        return any(not any(_hits(a, b, box) for box in boxes)
                   for a in self._samples(observer, bodies[observer.id])
                   for b in self._samples(target, bodies[target.id]))

    def _visible(self, observer, target, bodies):
        if observer.id == target.id:
            return True
        if observer.conditions & {'blinded', 'unconscious'}:
            return False
        if set(_cells(bodies[target.id])).issubset(observer.unlit):
            return False
        if not self._clear(observer, target, bodies):
            return False
        if 'blindsight' not in observer.senses:
            fog = self._fog()
            if fog and not any(not any(test(a, b) for test in fog)
                for a in self._samples(observer, bodies[observer.id])
                for b in self._samples(target, bodies[target.id])):
                return False
        if 'faerie_fire' in target.conditions:
            return True
        ts_ft = (
            120.0 if ('truesight' in observer.senses or 'truesight_120' in observer.senses)
            else 60.0 if 'truesight_60' in observer.senses
            else 30.0 if 'truesight_30' in observer.senses
            else 0.0
        )
        if 'invisible' in target.conditions and (
                (ts_ft > 0.0 and _distance(bodies[observer.id], bodies[target.id]) <= ts_ft)
                or 'see_invisibility' in observer.conditions):
            return True
        if target.invisible_source:
            return False
        if not target.conditions & {'invisible', 'hidden'}:
            return True
        if self.players is None:
            self.players = frozenset(u.id for u in self.game.units.values() if u.controller == 'player')
        return (observer.id in target.revealed_to or observer.controller == 'player'
                and bool(self.players.intersection(target.revealed_to)))

    def _webs(self):
        if self.webs is _UNREAD:
            from adventure.botanical_effect_volumes import floor_layer_height
            self.webs = tuple((area.id, frozenset((p.x, p.y) for p in area.tiles),
                floor_layer_height(self.game, ((p.x, p.y) for p in area.tiles)) if area.tiles else None,
                area.triggered.get(self.actor.id)) for _, area in self.game._web_areas())
            self.web_serial = self.game.web_turn_serial
        return self.webs

    def _floor_visible(self, actor, cell, body):
        if actor.conditions & {'blinded', 'unconscious'} or cell in actor.unlit:
            return False
        supports = dict(((x, y), height) for x, y, height in self.context.surfaces)
        if cell not in supports or cell in self.context.walls:
            raise ValueError('A measured spell point requires declared support.')
        point = ((cell[0] + .5) * 5, (cell[1] + .5) * 5, supports[cell])
        fog = () if 'blindsight' in actor.senses else self._fog()
        return any(not any(_hits(start, point, box) for box in self._total(actor.id, None))
                   and not any(test(start, point) for test in fog)
                   for start in self._samples(actor, body))

    def risks(self, start, end):
        self._admit()
        _require_geometry_readers()
        if self.fallback or self.support is not None:
            return actual_ground_forecast_risks(self.game, self.actor, start, end)
        before, after = self.body(start), self.body(end)
        from adventure.botanical_volume_navigation import _legal, volume_ground_edge
        volume = self._risk_frame()
        if not _legal(volume, start, standing=False) or volume_ground_edge(volume, start, end) is None:
            raise ValueError('support_actions_actual_native_risk_edge_required')
        self._prepare_observers()
        bodies = dict(self.bodies, **{self.actor.id: before})
        risks = set()
        for uid, reach in self.observers:
            if _distance(self.bodies[uid], before) <= reach < _distance(self.bodies[uid], after):
                actor, other = self._sight(self.actor.id), self._sight(uid)
                if (self._visible(other, actor, bodies) and self._visible(actor, other, bodies)
                        and self._clear(actor, other, bodies)):
                    risks.add(f'oa:{uid}')
        if 'restrained' not in self.actor.condition_immunities:
            previous, following = set(_cells(before)), set(_cells(after))
            for uid, tiles, height, serial in self._webs():
                entered = following.intersection(tiles)
                if (entered and not _web_contact(previous, before.foot_feet, tiles, height)
                        and _web_contact(following, after.foot_feet, tiles, height)
                        and serial != self.web_serial
                        and any(self._floor_visible(self._sight(self.actor.id), cell, before) for cell in entered)):
                    risks.add(f'web:{uid}')
        return frozenset(risks)


def run_ground_forecast_search(game, actor, search, *, change_error='ground_forecast_search_observation_changed'):
    """Run one synchronous query; only its result leaves the full original proof.

    The private reader is never a movement permission. Every public original
    body/owner guard remains intact; unsupported inputs keep those readers.
    Escaped methods are retired before the complete final proof runs.
    """
    with _actual_frame_observation(game, change_error) as (context, bodies):
        boundary = _Boundary.capture(game)
        reader = _GroundForecast(game, actor, context, bodies, boundary)
        token = _ACTIVE.set(reader)
        try:
            result = search(reader)
            boundary.check(game)
            return result
        finally:
            reader.active = False
            _ACTIVE.reset(token)
