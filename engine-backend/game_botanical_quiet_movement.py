"""Actual quiet movement with retained progress and final transaction replay.

Movement/Grid pp13-14, Reactions p10, Opportunity Attacks p15, Climbing p178,
Speed p188, rules/SRD_CC_v5.2.pdf; see NOTICE. Source-v5 owns the quiet clock.
The user approved a one-round interrupted attempt after an actual origin OA.
Shared MRO/API/Native reaction joins are separate Root-reviewed proposals.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, fields, is_dataclass, replace
from enum import Enum
from functools import cache
import hashlib
import json
import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.botanical_quiet_approach import GroundApproachPoint
from adventure.candidate_v6 import Cell, HeroOperationIntent
from game_botanical_quiet_flight_movement import QuietFlightExecution, _PendingQuietFlightMove
from game_playback import PendingCombat, PendingMove
from models import (CancelMoveAction, DecideAction, FlightCancelAction, FlightMoveTarget, GameState,
                    SettleCombatAction, SettleMoveAction, Unit, Vec2, Vec3)
from srd.dice import Dice

_DICE_KEYS = frozenset(('_rng',))


class _Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False,
                              frozen=True, revalidate_instances='always')


class QuietGroundTarget(GroundApproachPoint):
    model_config = _Strict.model_config
    kind: Literal['ground'] = 'ground'


class QuietFlightTarget(FlightMoveTarget):
    model_config = _Strict.model_config
    kind: Literal['flight'] = 'flight'


QuietMoveTarget = Annotated[QuietGroundTarget | QuietFlightTarget, Field(discriminator='kind')]


class QuietWebApproach(_Strict):
    action: str = Field(min_length=1)
    object_id: str = Field(min_length=1)
    path: Annotated[tuple[Cell, ...], Field(min_length=2, strict=False)]


class QuietMoveBegin(_Strict):
    type: Literal['quiet_move_begin']
    hero: str = Field(min_length=1)
    target: QuietMoveTarget
    web_approach: QuietWebApproach | None = None


class QuietSettleMove(SettleMoveAction):
    model_config = _Strict.model_config


class QuietSettleCombat(SettleCombatAction):
    model_config = _Strict.model_config


class _QuietXY(Vec2):
    model_config = _Strict.model_config


class QuietCancelMove(CancelMoveAction):
    model_config = _Strict.model_config
    stop: _QuietXY


class QuietFlightCancel(FlightCancelAction):
    model_config = _Strict.model_config
    stop: QuietFlightTarget


class QuietDecide(DecideAction):
    model_config = _Strict.model_config
    decision_id: Annotated[int, Field(strict=True, ge=1)]


QuietMoveAction = Annotated[QuietSettleMove | QuietSettleCombat | QuietCancelMove |
                            QuietFlightCancel | QuietDecide, Field(discriminator='type')]


class QuietMoveContinue(_Strict):
    type: Literal['quiet_move_continue']
    transaction_id: str = Field(min_length=1)
    movement_revision: Annotated[int, Field(strict=True, ge=0)]
    action: QuietMoveAction
    playback_id: Annotated[int, Field(strict=True, ge=1)] | None = None
    playback_epoch: str | None = None


class QuietDestination(_Strict):
    target: QuietMoveTarget
    movement_mode: Literal['ground', 'flight'] = 'ground'
    cost_squares: float = Field(ge=0)
    duration_rounds: Annotated[int, Field(strict=True, ge=1)]
    web_approaches: tuple[QuietWebApproach, ...] = ()


class QuietPendingView(_Strict):
    transaction_id: str
    movement_revision: Annotated[int, Field(strict=True, ge=0)]
    hero: str
    finished: bool
    completed_cost_squares: float = Field(ge=0)
    elapsed_rounds: Annotated[int, Field(strict=True, ge=0)]
    stop_reason: Literal['arrived', 'cancelled', 'interrupted', 'discovery',
                         'changed_path', 'changed_origin'] | None = None


class QuietObjectAttack(_Strict):
    action: str
    label: str
    target: str
    operation: HeroOperationIntent


class QuietMovementView(_Strict):
    location: str
    encounter_id: str
    hero: str
    heroes: tuple[str, ...]
    game: GameState
    destinations: tuple[QuietDestination, ...]
    object_attacks: tuple[QuietObjectAttack, ...] = ()
    pending: QuietPendingView | None = None


class _Meter(BaseModel):
    """Quiet interval accounting only; never a portable/combat resource grant."""
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False,
                              validate_assignment=True)
    distance: float = Field(default=0., ge=0)
    interval_distance: float = Field(default=0., ge=0)
    elapsed: int = Field(default=0, ge=0)
    executed: bool = False
    interval_executed: bool = False


@dataclass
class _PendingQuietMove(PendingMove):
    """Transport holds a chosen prefix; only the private current scope admits it."""
    first: int = 0
    last: int = 0


@dataclass(frozen=True)
class _TraceStep:
    action: BaseModel | None
    identities: tuple[str, ...]
    signature: str


@dataclass(frozen=True)
class _PendingQuiet:
    baseline: object
    state_pin: str
    rng_state: tuple
    program_pin: str
    request: QuietMoveBegin
    transaction_id: str
    epoch: str
    birth_ids: tuple[str, ...]
    steps: tuple[_TraceStep, ...]
    view: QuietMovementView | None
    execution: _Execution | None = None


@dataclass(frozen=True)
class _CompletedCost:
    """Internal journal entry written only after an actual physical prefix."""
    pending: _PendingQuietMove | _PendingQuietFlightMove
    first: int
    last: int
    before: GroundApproachPoint
    after: GroundApproachPoint
    cost: float
    speed: float


@dataclass(frozen=True)
class _ElapsedSettlement:
    """One live original _tick call; never a caller clock or capture permit."""
    execution: object
    native: object
    quiet: object
    work: object
    state: object
    rng: object
    game: object
    clock: int
    rng_before: tuple
    body_before: GroundApproachPoint
    fresh_speed: float
    costs: tuple[_CompletedCost, ...]
    meter: tuple
    budget: float
    index: int
    deferred: list


_CURRENT = ContextVar('actual_quiet_movement', default=None)
_SETTLEMENT = ContextVar('actual_quiet_completed_cost_settlement', default=None)
_EPS = 1e-9


def _closed(value):
    """Complete replay values; equality detects divergence, never grants identity."""
    if value is None:
        return None
    t = type(value)
    if t is str or t is int or t is bool:
        return value
    if t is dict:
        if not value:
            return []
        return [[_closed(key), _closed(value[key])] for key in sorted(value, key=repr)]
    if t is list or t is tuple:
        return [t.__name__, [_closed(row) for row in value]]
    if t is float:
        if not math.isfinite(value):
            raise ValueError('quiet_move_finite_replay_value_required')
        return value
    if t is set or t is frozenset:
        return sorted((_closed(row) for row in value), key=lambda row: json.dumps(row, sort_keys=True))
    if t is Dice:
        current = _CURRENT.get()
        if current is None or value.__dict__.keys() != _DICE_KEYS or value._rng is not current.rng:
            raise ValueError('quiet_move_actual_retained_dice_rng_required')
        # Shield/Uncanny Dodge retain this actual wrapper in their continuation.
        # Its original mechanical RNG is independently part of the replay pin.
        return ['actual_work_dice']
    if isinstance(value, BaseModel):
        if (value.__dict__.keys() != t.model_fields.keys()
                or value.__pydantic_extra__ or value.__pydantic_private__):
            raise ValueError('quiet_move_closed_model_storage_required')
        return ['model', t.__module__, t.__qualname__, _closed(value.__dict__)]
    if is_dataclass(value) and not isinstance(value, type):
        return ['dataclass', t.__module__, t.__qualname__,
                [[field.name, _closed(getattr(value, field.name))] for field in fields(value)]]
    if isinstance(value, Enum):
        return ['enum', t.__qualname__, _closed(value.value)]
    raise ValueError('quiet_move_closed_pending_value_required')


_PIN_STR_CACHE: dict[str, bytes] = {}
_PIN_INT_CACHE: dict[int, bytes] = {i: f'I{i};'.encode('ascii') for i in range(-128, 2048)}
_PIN_S_LEN: tuple[bytes, ...] = tuple(f'S{i}:'.encode('ascii') for i in range(256))
_PIN_D_LEN: tuple[bytes, ...] = tuple(f'D{i}:'.encode('ascii') for i in range(256))
_PIN_L_LEN: tuple[bytes, ...] = tuple(f'L{i}:'.encode('ascii') for i in range(256))
_PIN_T_LEN: tuple[bytes, ...] = tuple(f'T{i}:'.encode('ascii') for i in range(256))
_PIN_MODEL_META: dict[type, tuple[bytes, dict, tuple[tuple[str, bytes], ...]]] = {}
_PIN_DC_META: dict[type, tuple[bytes, tuple[tuple[str, bytes], ...]]] = {}


def _pin_str_token(text: str) -> bytes:
    cached = _PIN_STR_CACHE.get(text)
    if cached is not None:
        return cached
    raw = text.encode('utf-8', 'surrogatepass')
    n = len(raw)
    tok = (_PIN_S_LEN[n] if n < 256 else f'S{n}:'.encode('ascii')) + raw
    if n <= 128 and len(_PIN_STR_CACHE) < 32768:
        _PIN_STR_CACHE[text] = tok
    return tok


def _pin_encode(value, out: list[bytes]) -> None:
    _append = out.append
    _type = type
    _len = len
    _str_cache = _PIN_STR_CACHE
    _int_cache = _PIN_INT_CACHE
    _s_len = _PIN_S_LEN
    _d_len = _PIN_D_LEN
    _l_len = _PIN_L_LEN
    _t_len = _PIN_T_LEN
    _model_meta = _PIN_MODEL_META
    _dc_meta = _PIN_DC_META
    _isfinite = math.isfinite

    def walk(v):
        if v is None:
            _append(b'N;')
            return
        t = _type(v)
        if t is str:
            cached = _str_cache.get(v)
            if cached is not None:
                _append(cached)
            else:
                _append(_pin_str_token(v))
            return
        if t is int:
            tok = _int_cache.get(v)
            _append(tok if tok is not None else f'I{v};'.encode('ascii'))
            return
        if t is bool:
            _append(b'B1;' if v else b'B0;')
            return
        if t is dict:
            n = _len(v)
            if n == 0:
                _append(b'D0:;')
                return
            _append(_d_len[n] if n < 256 else f'D{n}:'.encode('ascii'))
            if n == 1:
                k, item = next(iter(v.items()))
                if _type(k) is str:
                    cached = _str_cache.get(k)
                    _append(cached if cached is not None else _pin_str_token(k))
                else:
                    walk(k)
                walk(item)
                _append(b';')
                return
            all_str = True
            for k in v:
                if _type(k) is not str:
                    all_str = False
                    break
            if all_str:
                for k in sorted(v):
                    cached = _str_cache.get(k)
                    _append(cached if cached is not None else _pin_str_token(k))
                    walk(v[k])
            else:
                for k in sorted(v, key=repr):
                    walk(k)
                    walk(v[k])
            _append(b';')
            return
        if t is list:
            n = _len(v)
            _append(_l_len[n] if n < 256 else f'L{n}:'.encode('ascii'))
            for row in v:
                walk(row)
            _append(b';')
            return
        if t is tuple:
            n = _len(v)
            _append(_t_len[n] if n < 256 else f'T{n}:'.encode('ascii'))
            for row in v:
                walk(row)
            _append(b';')
            return
        if t is float:
            if not _isfinite(v):
                raise ValueError('quiet_move_finite_replay_value_required')
            _append(f'F{v!r};'.encode('ascii'))
            return
        if t is set or t is frozenset:
            n = _len(v)
            if n == 0:
                _append(b'U0:;')
                return
            encoded_rows = []
            for row in v:
                sub: list[bytes] = []
                _pin_encode(row, sub)
                encoded_rows.append(b''.join(sub))
            encoded_rows.sort()
            _append(f'U{n}:'.encode('ascii'))
            for blob in encoded_rows:
                _append(f'{_len(blob)}:'.encode('ascii'))
                _append(blob)
            _append(b';')
            return
        if t is Dice:
            current = _CURRENT.get()
            if current is None or v.__dict__.keys() != _DICE_KEYS or v._rng is not current.rng:
                raise ValueError('quiet_move_actual_retained_dice_rng_required')
            _append(b'DICE;')
            return
        meta = _model_meta.get(t)
        if meta is not None:
            hdr, mf, key_pairs = meta
            vdict = v.__dict__
            if vdict.keys() != mf.keys() or v.__pydantic_extra__ or v.__pydantic_private__:
                raise ValueError('quiet_move_closed_model_storage_required')
            _append(hdr)
            for k, kb in key_pairs:
                _append(kb)
                walk(vdict[k])
            _append(b';')
            return
        if isinstance(v, BaseModel):
            mf = t.model_fields
            vdict = v.__dict__
            if vdict.keys() != mf.keys() or v.__pydantic_extra__ or v.__pydantic_private__:
                raise ValueError('quiet_move_closed_model_storage_required')
            label = f'{t.__module__}.{t.__qualname__}'.encode('utf-8')
            hdr = f'PM{_len(label)}:'.encode('ascii') + label + b':'
            key_pairs = tuple((k, _pin_str_token(k)) for k in sorted(mf))
            if 'model_fields' not in t.__dict__:
                _model_meta[t] = (hdr, mf, key_pairs)
            _append(hdr)
            for k, kb in key_pairs:
                _append(kb)
                walk(vdict[k])
            _append(b';')
            return
        dc_meta = _dc_meta.get(t)
        if dc_meta is not None:
            hdr, key_pairs = dc_meta
            _append(hdr)
            for k, kb in key_pairs:
                _append(kb)
                walk(getattr(v, k))
            _append(b';')
            return
        if is_dataclass(v) and not isinstance(v, type):
            label = f'{t.__module__}.{t.__qualname__}'.encode('utf-8')
            hdr = f'DC{_len(label)}:'.encode('ascii') + label + b':'
            key_pairs = tuple((f.name, _pin_str_token(f.name)) for f in fields(t))
            _dc_meta[t] = (hdr, key_pairs)
            _append(hdr)
            for k, kb in key_pairs:
                _append(kb)
                walk(getattr(v, k))
            _append(b';')
            return
        if isinstance(v, Enum):
            label = t.__qualname__.encode('utf-8')
            _append(f'EN{_len(label)}:'.encode('ascii') + label + b':')
            walk(v.value)
            _append(b';')
            return
        raise ValueError('quiet_move_closed_pending_value_required')

    walk(value)


def _pin(value):
    parts: list[bytes] = []
    _pin_encode(value, parts)
    return hashlib.sha256(b''.join(parts)).hexdigest()


def _context(game, *, native=False):
    current = _CURRENT.get()
    if current is None or current.game is not game:
        return None
    current.identity()
    if not native and current.native.processing:
        # Actual Native/Fear turns retain their existing source-owned consumers.
        return None
    return current


def _meter_values(meter):
    return (meter.distance, meter.interval_distance, meter.elapsed,
            meter.executed, meter.interval_executed)


def defer_completed_quiet_cost_terminal(native, simulation, endpoint, rounds):
    """Services may postpone defeat only for this live completed-cost debt.

    Called after actual Native phases, receipt, clock/fuel debit and HP sync.
    This grants no movement or capture permission, and never changes mode/HP.
    The final owed interval uses services' ordinary terminal selection, including
    a genuine Death Saving Throw natural20 recovery (SRD 5.2 pp17-18; NOTICE).
    """
    current, scope = _CURRENT.get(), _SETTLEMENT.get()
    if current is None or scope is None:
        return False
    current.identity()
    if native is not current.native:
        raise ValueError('quiet_move_actual_completed_cost_settlement_required')
    completed = native._completed_quiet_interval
    if (type(scope) is not _ElapsedSettlement or scope.execution is not current
            or current._settlement is not scope
            or scope.native is not native or current.native is not native
            or scope.quiet is not current.quiet or scope.work is not current.work
            or scope.state is not current.state or scope.rng is not current.rng
            or scope.game is not simulation or current.game is not simulation
            or native.work is not scope.work or native.state is not scope.state
            or native.rng is not scope.rng or native.current_game is not simulation
            or scope.work.game is not simulation or current.state.mode != 'explore'
            or current.state.active_encounter is not None
            or type(rounds) is not int or rounds != 1 or type(endpoint) is not int
            or endpoint != scope.clock + 1 or endpoint != native.clock
            or endpoint != current.state.elapsed_rounds
            or type(completed) is not tuple or len(completed) != 3 or completed[0] is not simulation
            or completed[1] != (scope.clock, endpoint) or completed[2] != 'explore'
            or native.processing or native.interval is not None or native.timer_frames
            or native.turn is not None or native.round_end is not None or native.combat is not None
            or simulation._pending is not None or simulation._playback_queue
            or simulation.pending_decision is not None or simulation._decision_queue
            or scope.meter != _meter_values(current.meter) or scope.index != current.index
            or current.meter.elapsed != scope.clock - current.start_clock
            or not current.meter.executed or not current.meter.interval_executed
            or current.meter.interval_distance > current.meter.distance + _EPS
            or len(scope.costs) != len(current.completed_costs)
            or any(a is not b for a, b in zip(scope.costs, current.completed_costs, strict=True))
            or not current.party or any(u.hp > 0 and not u.dead for u in current.party.values())
            or any(current.records[key].hp != u.hp for key, u in current.party.items())
            or scope.deferred):
        raise ValueError('quiet_move_actual_completed_cost_settlement_required')
    # No initial status, parsed capsule, caller clock or equal journal grants
    # elapsed debt. Each entry was appended after the original validated move.
    if (not scope.costs or scope.budget <= 0
            or abs(sum(row.cost for row in scope.costs) - current.meter.distance) > _EPS
            or any(not any(row.pending is p for p in current.pending_moves)
                   or row.cost <= 0 or row.speed <= 0 or row.last <= row.first
                   for row in scope.costs)):
        return False
    if current.meter.interval_distance <= scope.budget + _EPS:
        return False
    scope.deferred.append(completed)  # Once, on this exact original service call.
    return True


class _Execution(QuietFlightExecution):
    """One actual speculative Work; no outside body, plan or clock can bind it."""

    def __init__(self, session, work, request, transaction_id, epoch):
        from game_botanical_quiet import current_quiet_geometry_owner
        from game_botanical_scene_elapsed import current_native_elapsed
        from game_botanical_scene_runtime import _owner
        self.session, self.work, self.program = session, work, session.program
        self.quiet = current_quiet_geometry_owner(work, self.program)
        self.native = current_native_elapsed(work.state, work.rng)
        if (self.quiet is None or self.native is None or self.native.work is not work
                or self.quiet.session is not session or work is session._work
                or work.state.mode != 'explore' or work.revival_game is not None):
            raise ValueError('quiet_move_actual_native_and_quiet_transaction_required')
        self.game = self.quiet.game
        self.owner = _owner(self.game, self.program, work.state)
        self.actor = work.state.party.units.get(request.hero)
        if (type(request) is not QuietMoveBegin or type(self.actor) is not Unit
                or self.game.units.get(request.hero) is not self.actor):
            raise ValueError('quiet_move_actual_owned_hero_required')
        self.units, self.party, self.records = self.game.units, work.state.party.units, work.state.party.records
        self.state, self.rng = work.state, work.rng
        self.start_clock = self.state.elapsed_rounds
        self.heroes = tuple(self.party.items())
        self.record_rows = tuple(self.records.items())
        self.request, self.transaction_id = request, transaction_id
        self.game._playback_epoch = epoch  # Presentation epoch only; never a resource/geometry proof.
        self.game.selected_unit_id = request.hero
        self.meter = _Meter()
        self.index = 0
        self.plan = None
        self.flight_plan = None
        self.egress = None
        self.done = False
        self.reason = None
        self.oa_seen = set()
        self.pending_moves = []
        self.completed_costs = []
        self._settlement = None
        self.initial_seen = frozenset()

    def identity(self):
        self.quiet._identity()
        self.native._identity()
        from game_botanical_scene_runtime import _owner
        if (self.work.state is not self.state or self.work.rng is not self.rng
                or self.work.game is not self.game or self.quiet.game is not self.game
                or _owner(self.game) is not self.owner or self.native.current_game is not self.game
                or self.game.units is not self.units or self.state.party.units is not self.party
                or self.state.party.records is not self.records
                or any(self.party.get(key) is not unit or self.units.get(key) is not unit
                       for key, unit in self.heroes)
                or any(self.records.get(key) is not row
                       or self.game.consumable_stock.characters.get(key) is not row
                       for key, row in self.record_rows)):
            raise ValueError('quiet_move_original_work_resource_graph_required')

    def movable(self):
        from srd.feature_rules import incapacitated
        from srd.grapple import held_by
        from srd.mastery import effective_speed
        actor = self.actor
        return (self.state.mode == 'explore' and not actor.dead and actor.hp > 0
                and not incapacitated(actor) and not actor.dragging
                and not held_by(actor, self.game.units.values())
                and (actor.movement_mode == 'ground' and not actor.flight_altitude_feet
                     or actor.movement_mode == 'flight' and self.flight_speed('flight') > 0)
                and (self.flight_plan is None or self.index == len(self.flight_plan.edges)
                     or self.flight_speed('flight') > 0)
                and not set(actor.conditions) & {'restrained', 'grappled'}
                and (math.isfinite(effective_speed(actor)) and effective_speed(actor) > 0
                     or math.isfinite(self.flight_speed('flight'))
                     and self.flight_speed('flight') > 0))

    def speed(self):
        if self.flight_plan is not None:
            return self.flight_speed(self.actor.movement_mode)
        from srd.mastery import effective_speed
        return float(effective_speed(self.actor))

    def body(self):
        from game_botanical_support_actions import actual_action_body
        return actual_action_body(self.game, self.actor)

    def current_point(self):
        body = self.body()
        return GroundApproachPoint(x=body.x, y=body.y, z=0, support_feet=body.foot_feet)

    def begin(self):
        if not self.movable():
            raise ValueError('quiet_move_hero_cannot_move')
        if type(self.request.target) is QuietFlightTarget:
            if self.request.web_approach is not None:
                raise ValueError('web_approach_requires_ground_target')
            return self.flight_begin()
        if self.actor.movement_mode != 'ground' or self.actor.flight_altitude_feet:
            raise ValueError('quiet_move_airborne_requires_flight_target')
        from game_botanical_object_support import current_object_support
        target = GroundApproachPoint(**self.request.target.model_dump(exclude={'kind'}))
        origin = self.current_point()
        if target == origin:
            raise ValueError('quiet_move_choose_another_destination')
        if current_object_support(self.game, self.actor) is not None:
            from game_botanical_support_egress import plan_support_egress
            self.egress = plan_support_egress(self.game, self.actor, (target.x, target.y))
            if target.support_feet != self.egress.landing_feet or target.z:
                raise ValueError('quiet_move_actual_egress_landing_required')
        else:
            from game_botanical_scene_runtime import plan_scene_ground_approach
            self.plan = plan_scene_ground_approach(self.game, self.actor.id, target,
                                                  expected_origin=origin)
            self._preflight_atomic_links()
            self._preflight_transit_interrupts()
        if self.request.web_approach is not None:
            self._validate_web_approach(origin, target)
        self.initial_seen = frozenset(_seen(self.game)[1])
        self.schedule()

    def _validate_web_approach(self, origin, target):
        from adventure.candidate_v6_validation import validate_operation_intent
        from game_botanical_support_actions import _actual_frame
        from game_botanical_web_approach import adjacent_clear, approach_targets

        chosen = self.request.web_approach
        candidate = next(((action, unit, hero) for action, unit, hero in approach_targets(self)
                          if action.id == chosen.action and unit.id == chosen.object_id), None)
        if candidate is None:
            raise ValueError('web_approach_actual_live_target_required')
        action, unit, hero = candidate
        validate_operation_intent(action.resolution, HeroOperationIntent(
            hero_id=self.actor.id, object_id=unit.id, path=list(chosen.path)))
        context, bodies = _actual_frame(self.game)
        if not adjacent_clear(self, context, bodies, unit, hero, target):
            raise ValueError('web_approach_actual_adjacent_endpoint_required')
        path = (origin, target) if self.egress is not None else self.plan.path
        if [(point.x, point.y) for point in chosen.path] != [(point.x, point.y) for point in path]:
            raise ValueError('web_approach_actual_offered_path_required')

    def _preflight_atomic_links(self):
        """The whole authored link must fit fresh Speed; it never has a mid-wall stop."""
        speed = self.speed()
        for edge in self.plan.edges:
            if edge.kind == 'climb':
                if edge.cost_squares > speed + _EPS:
                    raise ValueError('quiet_move_atomic_link_exceeds_actual_speed')

    def _preflight_transit_interrupts(self):
        from adventure.botanical_volume_navigation import volume_ground_frame
        frame = volume_ground_frame(self.game, self.actor)
        if not _transit_interrupts_supported(self.game, self.actor, frame,
                [(point.x, point.y) for point in self.plan.path]):
            raise ValueError('quiet_move_insufficient_speed_or_unsupported_transit')

    def observe_oa(self):
        pending = self.game._pending
        if isinstance(pending, PendingCombat) and pending.opportunity and pending.resolved:
            if pending.id not in self.oa_seen:
                self.oa_seen.add(pending.id)
                self.meter.executed = self.meter.interval_executed = True

    def _tick(self):
        self.identity()
        if (self.game._pending is not None or self.game._playback_queue
                or self.game.pending_decision is not None or self.game._decision_queue):
            raise ValueError('quiet_move_elapsed_requires_empty_actual_queue')
        from adventure import district_services as services
        before = self.state.elapsed_rounds
        if _SETTLEMENT.get() is not None or not self.meter.interval_executed:
            raise ValueError('quiet_move_actual_unsettled_interval_required')
        # The budget comes from the original physical commit, before a Native
        # phase can incapacitate/reduce Speed. An OA-only attempt has no carry.
        budget = self.completed_costs[-1].speed if self.completed_costs else 0.
        settlement = _ElapsedSettlement(self, self.native, self.quiet, self.work,
            self.state, self.rng, self.game, before, self.rng.getstate(),
            self.current_point(), self.speed(), tuple(self.completed_costs),
            _meter_values(self.meter), budget, self.index, [])
        token = _SETTLEMENT.set(settlement)
        self._settlement = settlement
        try:
            services.elapse(self.state, 1, self.rng, program=self.program, work=self.work)
        finally:
            self._settlement = None
            _SETTLEMENT.reset(token)
        if self.state.elapsed_rounds != before + 1 or self.native.clock != before + 1:
            raise ValueError('quiet_move_exact_once_real_elapsed_debit_required')
        self.quiet.synchronize_elapsed()
        self.identity()
        self.meter.elapsed = self.state.elapsed_rounds - self.start_clock
        self.meter.interval_executed = False

    def finish(self, reason):
        self.reason, self.done = reason, True
        if self.meter.interval_executed:
            self._tick()

    def schedule(self):
        self.identity()
        self.observe_oa()
        if (self.done or self.game._pending is not None or self.game.pending_decision is not None
                or self.game._playback_queue or self.game._decision_queue):
            return
        if not self.movable():
            self.finish('interrupted')
            return
        if self.flight_plan is not None:
            return self.flight_schedule()
        if self.egress is not None:
            if self.index:
                self.finish('arrived')
                return
            from game_botanical_support_egress import revalidate_support_egress
            fresh = revalidate_support_egress(self.game, self.actor, self.egress)
            path, facings = [fresh.origin, fresh.endpoint], [fresh.facing]
            last = 1
        else:
            if self.index == len(self.plan.edges):
                self.finish('arrived')
                return
            if self.current_point() != self.plan.path[self.index]:
                self.finish('changed_origin')
                return
            from game_movement import plan_quiet_ground_prefix
            path, facings, last, frame = plan_quiet_ground_prefix(
                self.game, self.actor, self.plan, self.index, self.speed()
            )
            if last == self.index:
                self.finish('changed_path')
                return
        from game_c5_fear import fear_approach_prefix
        if fear_approach_prefix(self.game, self.actor, path) != len(path) - 1:
            self.finish('interrupted')
            return
        if self.egress is None and not _transit_interrupts_supported(
                self.game, self.actor, frame, path):
            # Native turns can move an observer or recover its Reaction after
            # begin's route preflight. Retain the completed standing origin and
            # its real elapsed consequences; never enqueue an overlap stop.
            self.finish('interrupted')
            return
        # Queue only this physical prefix. Future-round tails cannot be drained
        # by an actual Native Fear turn when the genuine interval elapses.
        events = self.game._walk_events_with_oa(self.actor, path, facings, cancellable=True)
        for event in events:
            if isinstance(event, PendingMove):
                if event.path != path:
                    raise ValueError('quiet_move_nonstanding_interrupt_prefix_unavailable')
                values = {field.name: getattr(event, field.name) for field in fields(PendingMove)}
                values['cancellable'] = True
                event = _PendingQuietMove(**values, first=self.index, last=last)
                self.pending_moves.append(event)
            self.game._enqueue(event)
        self.observe_oa()
        if self.game._pending is None and self.game.pending_decision is None:
            self.finish('interrupted')

    def validate_move(self, pending, *, endpoint=None):
        self.identity()
        if (type(pending) is not _PendingQuietMove
                or not any(pending is original for original in self.pending_moves)
                or self.game.units.get(pending.unit_id) is not self.actor
                or pending.free or pending.award is not None or pending.movement_kind != 'ordinary'
                or pending.first != self.index or not self.movable()
                or pending.path[0] != (self.actor.position.x, self.actor.position.y)):
            return False
        stop = pending.path[-1] if endpoint is None else endpoint
        if stop not in pending.path:
            return False
        if self.egress is not None:
            from game_botanical_support_egress import revalidate_support_egress
            try:
                plan = revalidate_support_egress(self.game, self.actor, self.egress)
            except ValueError:
                return False
            return stop == plan.endpoint and pending.path == [plan.origin, plan.endpoint]
        from game_movement import validate_quiet_ground_prefix
        return validate_quiet_ground_prefix(
            self.game,
            self.actor,
            self.plan,
            pending,
            self.speed(),
            endpoint=stop,
            transit_fn=_transit_interrupts_supported,
        )

    def move(self, pending, stop=None):
        stop = pending.path[-1] if stop is None else stop
        if not self.validate_move(pending, endpoint=stop):
            self.game._pending, self.game._playback_queue = None, []
            self.finish('interrupted')
            return
        stop_index = pending.path.index(stop)
        paid_speed = self.speed()
        first_index, before_point = self.index, self.current_point()
        if self.egress is not None:
            from game_botanical_support_egress import commit_support_egress
            previous = set(self.actor.occupied_cells())
            result, _ = commit_support_egress(self.game, self.actor, self.egress)
            self.game._web_enter(self.actor, previous, previous_height_feet=result.start_feet)
            if getattr(self.game, '_monster_web_context', None) is not None:
                self.game.refresh_monster_web_contacts()
            cost = result.cost_squares
            self.index = 1
        else:
            from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_edge
            cost = 0.
            for first, last in zip(pending.path[:stop_index], pending.path[1:stop_index + 1]):
                frame = volume_ground_frame(self.game, self.actor)
                edge = volume_ground_edge(frame, first, last)
                if edge is None:
                    raise ValueError('quiet_move_actual_commit_edge_changed')
                before = self.current_point()
                previous = set(self.actor.occupied_cells())
                # Exact original Unit write; no C5 combat ledger or Action reset.
                self.actor.position = Vec3(x=last[0], y=last[1], z=0)
                self.actor.facing, self.actor.moved_this_turn = edge.facing, True
                self.index += 1
                cost += edge.cost
                self.game._web_enter(self.actor, previous, previous_height_feet=before.support_feet)
                if getattr(self.game, '_monster_web_context', None) is not None:
                    self.game.refresh_monster_web_contacts()
        self.meter.distance += cost
        self.meter.interval_distance += cost
        if cost:
            self.completed_costs.append(_CompletedCost(pending, first_index,
                self.index, before_point, self.current_point(), cost, paid_speed))
            self.meter.executed = self.meter.interval_executed = True
        self.game._pending = None
        if self.game._playback_queue:
            self.game._pending = self.game._playback_queue.pop(0)
            self.game._activate_pending()
            self.observe_oa()
        # User-approved Source refinement: land the whole atomic edge, settle a
        # crossed boundary immediately, and carry its distance into the next
        # interval. Do not charge another interval merely because it was atomic.
        if self.game._pending is None and self.game.pending_decision is None:
            if paid_speed > 0 and self.meter.interval_distance + _EPS >= paid_speed:
                self._tick()
                self.meter.interval_distance = max(0., self.meter.interval_distance - paid_speed)
                self.meter.interval_executed = self.meter.interval_distance > _EPS
        if stop != pending.path[-1]:
            self.game._playback_queue = []
            self.finish('cancelled')
        else:
            from game_movement import has_newly_spotted_enemy
            if has_newly_spotted_enemy(self.game.units, self.initial_seen, _seen(self.game)[1]):
                self.finish('discovery')

    def apply(self, action):
        self.identity()
        game = self.game
        if isinstance(action, QuietFlightCancel):
            self.flight_cancel(action)
        elif isinstance(action, QuietCancelMove):
            pending = game._pending
            if type(pending) is not _PendingQuietMove or not pending.cancellable:
                raise ValueError('quiet_move_no_cancellable_path')
            stop = action.stop.x, action.stop.y
            if stop == pending.path[0]:
                game._pending, game._playback_queue = None, []
                self.finish('cancelled')
            else:
                if not self.validate_move(pending, endpoint=stop):
                    raise ValueError('quiet_move_choose_legal_retained_stop')
                self.move(pending, stop)
                if not self.done:
                    self.finish('cancelled')
        elif isinstance(action, QuietSettleMove):
            if type(game._pending) is _PendingQuietFlightMove:
                self.flight_move(game._pending)
            elif type(game._pending) is _PendingQuietMove:
                self.move(game._pending)
            else:
                raise ValueError('quiet_move_no_move_to_settle')
        elif isinstance(action, QuietSettleCombat):
            if not isinstance(game._pending, PendingCombat) or not game._pending.resolved:
                raise ValueError('quiet_move_no_resolved_attack_to_settle')
            self.observe_oa()
            game._settle_combat()
        elif isinstance(action, QuietDecide):
            # The original resolver retains its completed roll and legal options.
            # No arbitrary new combat/feature action is accepted by this API.
            if game.pending_decision is None or game._pending is not None:
                raise ValueError('quiet_move_no_offered_decision')
            if game._decision_data.get('kind') not in {'shield', 'c5_uncanny_dodge'}:
                if action.option_id != 'skip' or action.allocations:
                    raise ValueError('quiet_move_unjoined_optional_movement_requires_skip')
            game._decide(action)
            self.observe_oa()
        else:
            raise ValueError('quiet_move_only_actual_acknowledgement')
        self.schedule()


def _enters_web(game, actor, before, after):
    from game_movement import enters_web_at_step
    body_cells = lambda point: {(point.x + dx, point.y + dy)
        for dx in range(actor.footprint_w) for dy in range(actor.footprint_h)}
    return enters_web_at_step(
        game, actor, body_cells(before), before.support_feet, body_cells(after), after.support_feet
    )


def _transit_interrupts_supported(
    game, actor, frame, path, *, opportunity_hits=None, edge_fn=None, legal_standing_fn=None
):
    """Fresh Speed affordability and the bounded nonstanding stop policy.

    Playing on a Grid p13, rules/SRD_CC_v5.2.pdf and Source G1:435 require
    the full enter cost. An ordinary edge over fresh Speed is unaffordable;
    a longer ally-transit prefix also lacks a supported elapsed standing body.
    Neither case changes the retained quiet distance/round accounting.
    """
    from game_movement import transit_interrupts_supported
    return transit_interrupts_supported(
        game,
        actor,
        frame,
        path,
        opportunity_hits=opportunity_hits,
        enters_web=lambda before, after: _enters_web(game, actor, before, after),
        edge_fn=edge_fn,
        legal_standing_fn=legal_standing_fn,
    )


def _seen(game):
    """Actual light/solids/body sight; no fake Initiative or borrowed caster body."""
    from game_botanical_scene_elapsed import refuse_unjoined_foreign_fog_forecast
    from game_botanical_support_actions import actual_scene_visibility
    refuse_unjoined_foreign_fog_forecast(game)
    # Begin/discovery also call this outside to_state's usual projection pass.
    # Recompute actual carried-light/area sight, never a previous room's mask.
    game._refresh_area_projection()
    return actual_scene_visibility(game)


@contextmanager
def _execution_scope(execution):
    if _CURRENT.get() is not None:
        raise ValueError('quiet_move_nested_execution_refused')
    from game_botanical_support_actions import support_action_scope
    token = _CURRENT.set(execution)
    try:
        execution.identity()
        with support_action_scope(execution.game):
            yield execution
        execution.identity()
    finally:
        _CURRENT.reset(token)


def _progress_values(execution):
    game = execution.game
    return (execution.work.state, execution.work.rng.getstate(), tuple(game.units.values()),
        game._pending, game._playback_queue, game.pending_decision, game._decision_data,
        game._decision_queue, game._playback_seq, game._decision_seq, game.web_turn_serial,
        game.active_side, game.active_unit_id, game.round_number, game.combat_log,
        game._spell_slot_turn.paid_casts, execution.index, execution.meter, execution.completed_costs, execution.done,
        execution.reason)


def _signature(execution, view):
    return _pin((*_progress_values(execution), view))


def _retained_progress_pin(execution):
    return _pin((_progress_values(execution), execution.plan, execution.egress,
        getattr(execution, 'flight_plan', None), execution.pending_moves,
        execution.oa_seen, execution.initial_seen, execution.game.discovered_cells))


def _destinations(execution):
    from game_movement import plan_quiet_destinations
    return plan_quiet_destinations(
        execution,
        destination_cls=QuietDestination,
        ground_target_cls=QuietGroundTarget,
        flight_target_cls=QuietFlightTarget,
        web_approach_cls=QuietWebApproach,
        cell_cls=Cell,
        transit_fn=_transit_interrupts_supported,
    )


def _view(execution, revision, *, pending=True, projected=None):
    from game_botanical_object_choices import object_attack_choices

    game = execution.game.to_state() if projected is None else projected
    game.mode = 'explore'
    game.playback_epoch = execution.game._playback_epoch
    destinations = () if pending else _destinations(execution)
    game.reachable_tiles = [Vec2(x=row.target.x, y=row.target.y) for row in destinations
                            if type(row.target) is QuietGroundTarget]
    game.combat_actions, game.attackable_unit_ids, game.strike_tiles = [], [], []
    game.move_info = None  # Old combat-turn distance is not this quiet intent's clock.
    from models import FlightMoveView
    game.flight_moves = [FlightMoveView(x=row.target.x, y=row.target.y,
        height_feet=row.target.height_feet, movement_mode=row.movement_mode,
        cost=row.cost_squares) for row in destinations if type(row.target) is QuietFlightTarget]
    game.initiative_order, game.initiative_ties = [], []
    game.deployment_pending, game.show_deployment_zone, game.deployment_tiles = False, False, []
    return QuietMovementView(location=execution.state.location,
        encounter_id=execution.owner.encounter_id, hero=execution.actor.id,
        heroes=tuple(execution.party), game=game, destinations=destinations,
        object_attacks=() if pending else object_attack_choices(execution),
        pending=QuietPendingView(transaction_id=execution.transaction_id,
            movement_revision=revision, hero=execution.actor.id, finished=execution.done,
            completed_cost_squares=execution.meter.distance,
            elapsed_rounds=execution.meter.elapsed, stop_reason=execution.reason) if pending else None)


class QuietMovementGameMixin:
    """Private quiet dispatch only; unrelated combat and actual Native turns delegate."""

    def _validate_quiet_queued_walk(self, pending, actor):
        current = _context(self)
        if current is not None and type(pending) is _PendingQuietFlightMove:
            return actor is current.actor and current.flight_validate(pending)
        if current is not None and isinstance(pending, _PendingQuietMove):
            return actor is current.actor and current.validate_move(pending)
        return None

    def _quiet_visibility(self):
        if _context(self) is not None:
            return _seen(self)
        return None

    def _quiet_targeting_lists(self, selected, proceed):
        return ([], [], []) if _context(self) is not None else proceed()

    def _quiet_combat_actions(self, selected):
        return [] if _context(self) is not None else None

    def _quiet_flight_move_views(self, selected):
        return [] if _context(self) is not None else None

    def _quiet_project_measured_remaining(self, actor):
        current = _context(self, native=True)
        if current is not None and current.party.get(actor.id) is actor:
            from game_botanical_scene_elapsed import native_fear_turn_active
            if not native_fear_turn_active(self):
                return True  # Source loss never refills an old combat movement flag.
        return False

    def _advance_quiet_movement_queue(self):
        current = _context(self)
        if current is None:
            return None
        if self.pending_decision is not None:
            self._pending = None
        elif self._decision_queue:
            self._pending = None
            self.pending_decision, self._decision_data = self._decision_queue.pop(0)
        else:
            self._pending = self._playback_queue.pop(0) if self._playback_queue else None
            if self._pending is not None:
                self._activate_pending()
        current.observe_oa()
        return self.to_state()


class QuietMovementSessionMixin:
    """Object-round style pending fences; the ordinary transaction still publishes."""

    def require_no_quiet_movement(self):
        if getattr(self, '_pending_quiet_movement', None) is not None:
            raise ValueError('quiet_move_finish_current_movement_first')

    def require_no_object_round(self):
        # Existing save/load/switch/object-round entry points already use this
        # lifecycle guard. Retain their original checks and add this operation.
        self.require_no_quiet_movement()
        return super().require_no_object_round()

    def cancel(self, *, expected_revision):
        # District's optional-check cancel bypasses _transaction. It cannot
        # silently discard an already executed quiet OA or pending movement.
        self.require_no_quiet_movement()
        return super().cancel(expected_revision=expected_revision)

    def _transaction(self, revision, mutate, **kwargs):
        finishing = getattr(self, '_quiet_movement_finish_mutate', None)
        if getattr(self, '_pending_quiet_movement', None) is not None and mutate is not finishing:
            raise ValueError('quiet_move_finish_current_movement_first')
        return super()._transaction(revision, mutate, **kwargs)

    def _quiet_move_owner(self, revision, transaction_id=None, movement_revision=None):
        if type(revision) is not int or revision != self._work.state.revision:
            raise ValueError('stale_revision')
        self._before_intent()
        pending = getattr(self, '_pending_quiet_movement', None)
        if transaction_id is not None:
            if (type(pending) is not _PendingQuiet or pending.transaction_id != transaction_id
                    or type(movement_revision) is not int or movement_revision != len(pending.steps)-1):
                raise ValueError('quiet_move_stale_pending_revision')
            from game_botanical_scene_elapsed import _program_pin
            if (pending.baseline is not self._work or pending.state_pin != _pin(self._work.state)
                    or pending.rng_state != self._work.rng.getstate()
                    or pending.program_pin != _program_pin(self.program)):
                raise ValueError('quiet_move_original_committed_baseline_changed')
            if (type(pending.execution) is not _Execution
                    or pending.execution._accepted_steps is not pending.steps):
                raise ValueError('quiet_move_replay_prefix_changed')
        return pending

    def _quiet_move_reconstruct(self, capsule, *, action=None, final_work=None, read_only=False):
        from game_botanical_scene_elapsed import native_elapsed_transaction, _resume_quiet_movement_native
        from game_botanical_quiet import quiet_geometry_owner, quiet_cast_geometry_owner
        from runtime_ids import identities

        if final_work is not None:
            execution = _Execution(self, final_work, capsule.request, capsule.transaction_id, capsule.epoch)
            with _execution_scope(execution):
                projected = None
                for step in capsule.steps:
                    with identities(list(step.identities)):
                        execution.begin() if step.action is None else execution.apply(step.action)
                    projected = execution.game.to_state()
                    if _signature(execution, projected) != step.signature:
                        raise ValueError('quiet_move_replay_prefix_changed')
                return _view(execution, len(capsule.steps)-1, projected=projected), execution.meter.executed

        def stage(execution):
            with _execution_scope(execution):
                if read_only:
                    return _view(execution, 0, pending=False)
                if capsule.steps and _retained_progress_pin(execution) != execution._accepted_progress_pin:
                    raise ValueError('quiet_move_replay_prefix_changed')
                with identities() as generated:
                    execution.apply(action) if capsule.steps else execution.begin()
                projected = execution.game.to_state()
                step = _TraceStep(action=action.model_copy(deep=True) if action is not None else None,
                    identities=tuple(generated), signature=_signature(execution, projected))
                steps = (*capsule.steps, step)
                view = _view(execution, len(steps)-1, projected=projected)
                execution._accepted_steps = steps
                execution._accepted_progress_pin = _retained_progress_pin(execution)
                return replace(capsule, request=execution.request, steps=steps,
                    view=view, execution=execution)

        if capsule.steps:
            with _resume_quiet_movement_native(self, capsule) as execution:
                with quiet_cast_geometry_owner(execution.work, self.program,
                        owner=execution.quiet, session=self, retain=True) as quiet:
                    pending = stage(execution)
                    quiet._capture()
            return pending

        work = deepcopy(self._work)
        work.revived_this_intent = set()
        work.state.messages, work.notes, work.operation_target = [], [], None
        work.state.short_rest_heroes = []
        with identities() as generated_birth:
            with native_elapsed_transaction(self, work):
                scope = (quiet_geometry_owner(work, self.program, session=self) if read_only
                         else quiet_cast_geometry_owner(work, self.program, session=self, retain=True))
                with scope as quiet:
                    execution = _Execution(self, work, capsule.request, capsule.transaction_id, capsule.epoch)
                    pending = stage(execution)
                    if not read_only:
                        quiet._capture()
        return pending if read_only else replace(pending, birth_ids=tuple(generated_birth))

    def _quiet_move_accept(self, pending, *, include_idle):
        if not pending.view.pending.finished:
            self._pending_quiet_movement = pending
            return pending.view.model_copy(deep=True)
        # A pre-execution cancel changes no canonical State, revision, clock or RNG.
        if not pending.view.pending.completed_cost_squares and not pending.view.pending.elapsed_rounds:
            self._pending_quiet_movement = None
            return self.quiet_movement_view(hero=pending.request.hero, include_idle=include_idle)

        def finish(work):
            view, executed = self._quiet_move_reconstruct(pending, final_work=work)
            if not executed or not view.pending.finished or view != pending.view:
                raise ValueError('quiet_move_complete_original_replay_required')
        self._quiet_movement_finish_mutate = finish
        try:
            from runtime_ids import identities
            # The real transaction constructs its quiet Game before mutate;
            # replay its nonmechanical constructor identities as well as each
            # command. This does not import a staged Game or replace Work.
            with identities(list(pending.birth_ids)):
                self._transaction(self._work.state.revision, finish)
        finally:
            self._quiet_movement_finish_mutate = None
        self._pending_quiet_movement = None
        return self.quiet_movement_view(hero=pending.request.hero, include_idle=include_idle)

    def begin_quiet_movement(self, request, *, expected_revision, include_idle=True):
        from game_botanical_scene_elapsed import _program_pin
        from runtime_ids import new_id
        with self._lock:
            self._quiet_move_owner(expected_revision)
            self.require_no_quiet_movement()
            self.require_no_object_round()
            if (self._pending_check is not None or self._work.revival_game is not None
                    or self._work.game is not None or self._work.state.mode != 'explore'):
                raise ValueError('quiet_move_actual_unoccupied_quiet_boundary_required')
            if type(request) is not QuietMoveBegin:
                raise ValueError('quiet_move_strict_begin_required')
            pending = _PendingQuiet(self._work, _pin(self._work.state), self._work.rng.getstate(),
                _program_pin(self.program), request.model_copy(deep=True), new_id(), new_id(), (), (), None)
            return self._quiet_move_accept(self._quiet_move_reconstruct(pending), include_idle=include_idle)

    def continue_quiet_movement(self, request, *, expected_revision, include_idle=True):
        with self._lock:
            if type(request) is not QuietMoveContinue:
                raise ValueError('quiet_move_strict_continuation_required')
            pending = self._quiet_move_owner(expected_revision, request.transaction_id,
                                              request.movement_revision)
            if not isinstance(request.action, QuietDecide):
                playback = pending.view.game.playback
                if (playback is None or playback.id != request.playback_id
                        or pending.view.game.playback_epoch != request.playback_epoch):
                    raise ValueError('quiet_move_stale_playback')
            return self._quiet_move_accept(self._quiet_move_reconstruct(pending, action=request.action),
                                           include_idle=include_idle)

    def quiet_room_map_available(self):
        from adventure.botanical_runtime_bodies import measured_room_party_supported
        with self._lock:
            work = self._work
            return (work.state.mode == 'explore' and work.game is None and work.revival_game is None
                    and self._pending_check is None
                    and getattr(self, '_pending_object_round', None) is None
                    and getattr(self, '_pending_quiet_cast', None) is None
                    and any(row.location == work.state.location for row in self.program.measured_scenes)
                    and isinstance(work.state.scene_positions, dict)
                    and work.state.location in work.state.scene_positions
                    and measured_room_party_supported(work.state))

    def quiet_movement_view(self, *, hero=None, include_idle=True):
        with self._lock:
            pending = getattr(self, '_pending_quiet_movement', None)
            if pending is not None:
                self._quiet_move_owner(self._work.state.revision, pending.transaction_id, len(pending.steps)-1)
                return pending.view.model_copy(deep=True)
            if not include_idle or not self.quiet_room_map_available():
                return None
            heroes = self._work.state.party.units
            hero = hero if hero is not None else next(iter(heroes), None)
            if hero not in heroes:
                raise ValueError('quiet_move_choose_actual_party_hero')
            from game_botanical_scene_elapsed import _program_pin
            # Read target is inert and never executes begin or creates geometry.
            request = QuietMoveBegin(type='quiet_move_begin', hero=hero,
                target=QuietGroundTarget(x=0, y=0, z=0, support_feet=0))
            capsule = _PendingQuiet(self._work, _pin(self._work.state), self._work.rng.getstate(),
                _program_pin(self.program), request, 'read-only', 'read-only', (), (), None)
            return self._quiet_move_reconstruct(capsule, read_only=True)
