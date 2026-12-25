"""Actual solid-support adapter for the original measured Fly kernel.

Fly p133; Movement pp13–14; Concentration p179; Flying/Falling p182;
Hover p183; Speed p188, rules/SRD_CC_v5.2.pdf; see NOTICE. Object tops and
body heights are the accepted authored geometry, never another terrain map.
Shared kernel signatures and genuine Game MRO joins require Root review.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from math import isfinite

from adventure.botanical_flight import (
    BotanicalFlightFrame, FlightBody, FlightEdge, FlightRoute, FlightWaypoint,
    _cells, _support, flight_legal_prefix, flight_reachable,
)
from game_action_dispatch import DispatchResult
from game_botanical_flight_sources import checked_fly_source
from game_botanical_object_support import (
    ObjectSupportRef, _facts, _install_support, current_object_support,
    detach_actual_support, support_at,
)
from game_c5_flight import MeasuredMovement, PendingFlightMove
from models import Unit


@dataclass(frozen=True, slots=True)
class _ActualSupportFlightAdapter:
    game: object
    actor: Unit
    owner: object
    work: object
    program: object
    state: object
    rng: object
    rng_state: tuple
    arena: object
    geometry: object
    grid: object
    units: object
    object_owner: object
    placements: object
    authored_objects: object
    stock: object
    characters: object
    support_registry: object
    clock_signature: tuple
    frame: BotanicalFlightFrame
    roster: tuple[tuple[str, Unit], ...]
    spatial_rows: tuple[tuple[str, tuple], ...]
    object_rows: tuple[tuple[str, object, object, int], ...]
    source_containers: tuple[object, ...]
    source_signature: tuple
    records: tuple[tuple[str, object, tuple], ...]
    tops: tuple[tuple[int, int, ObjectSupportRef], ...]
    origin_support: ObjectSupportRef | None
    origin_registration: object


_FRAME = ContextVar('actual_support_flight_frame', default=None)
_COMMIT = ContextVar('actual_support_flight_committed_edge', default=None)


def _spatial(unit):
    return (unit.position.x, unit.position.y, unit.position.z, unit.footprint_w,
        unit.footprint_h, unit.movement_mode, unit.flight_altitude_feet,
        unit.controller, unit.size, unit.kind, unit.dead, unit.hp,
        unit.class_kit, unit.class_level, unit.subclass, unit.species_id, unit.stat_block,
        tuple(unit.conditions), unit.concentrating_ability,
        unit.concentration_rounds_left, tuple(unit.concentration_target_ids))


def _source_signature(game, owner):
    geometry = game.botanical_context.geometry
    return (tuple(sorted(owner.program.owner.items())),
        tuple(row.model_dump_json() for row in owner.program.object_placements),
        tuple(row.model_dump_json() for row in owner.program.measured_scenes),
        tuple(row.model_dump_json() for row in owner.program.authored_objects
              if row.location == owner.location),
        tuple(sorted((row.x, row.y, row.height_feet) for row in geometry.surfaces)),
        tuple(sorted((row.x, row.y) for row in geometry.blocked_cells)),
        geometry.ceiling_feet, tuple(sorted(game.grid.heights)))


def _source_containers(game, owner):
    """Exact original aliases inside a synchronous full-proof query boundary."""
    program, geometry = owner.program, game.botanical_context.geometry
    return (program.owner, program.object_placements, program.measured_scenes,
            program.authored_objects, geometry.surfaces, geometry.blocked_cells,
            game.grid.heights)


def _record_body(record):
    return (record.id, record.class_id, record.class_level, record.kind,
            record.subclass, record.species_id, record.size)


def _checked_adapter(frame, adapter):
    """Every optional kernel entry rejects caller callbacks and detached frames.

    Only _frame_scope constructs and installs this exact private instance.
    The source/body snapshot is fully reread at entry and exit of each query;
    these inner guards retain its exact actual ownership/reference chain.
    """
    if (type(adapter) is not _ActualSupportFlightAdapter or _FRAME.get() is not adapter
            or adapter.frame is not frame or type(frame) is not BotanicalFlightFrame):
        raise ValueError('support_flight_actual_private_frame_adapter_required')
    game, actor, owner = adapter.game, adapter.actor, adapter.owner
    if (getattr(game, '_botanical_scene_owner', None) is not owner
            or owner.game is not game or owner.work.game is not game
            or owner.work is not adapter.work or owner.program is not adapter.program
            or owner.work.state is not adapter.state or owner.work.rng is not game.rng
            or game.rng is not adapter.rng or game.rng.getstate() != adapter.rng_state
            or game.botanical_context is not adapter.arena
            or adapter.arena.geometry is not adapter.geometry or game.grid is not adapter.grid
            or game.units is not adapter.units
            or adapter.arena.encounter_id != owner.encounter_id
            or adapter.arena.location != owner.location
            or game.arena_encounter_id != owner.encounter_id
            or game.units.get(actor.id) is not actor
            or len(game.units) != len(adapter.roster)
            or any(game.units.get(key) is not unit for key, unit in adapter.roster)
            or any(_spatial(game.units[key]) != facts for key, facts in adapter.spatial_rows)
            or getattr(game, '_authored_object_owner', None) is not adapter.object_owner
            or adapter.object_owner.program is not owner.program
            or adapter.object_owner.state is not adapter.state
            or adapter.object_owner.placements is not adapter.placements
            or adapter.state.authored_objects is not adapter.authored_objects
            or game.consumable_stock is not adapter.stock
            or adapter.stock.characters is not adapter.characters
            or getattr(game, '_botanical_object_supports', None) is not adapter.support_registry
            or (game.round_number, adapter.state.elapsed_rounds,
                owner.elapsed_rounds, owner.arena_round, owner.source_sha256) != adapter.clock_signature
            or any(adapter.stock.characters.get(key) is not record
                   or _record_body(record) != facts for key, record, facts in adapter.records)
            or any(adapter.object_owner.placements.get(key) is not placement
                or adapter.state.authored_objects.get(key) is not retained
                or retained.hp != hp for key, placement, retained, hp in adapter.object_rows)
            or getattr(game, '_botanical_object_supports', {}).get(actor.id) is not adapter.origin_registration
            or any(actual is not original for actual, original in zip(
                _source_containers(game, owner), adapter.source_containers, strict=True))
            or checked_fly_source(game, actor) != frame.source
            or (actor.position.x, actor.position.y, actor.movement_mode,
                actor.flight_altitude_feet) != (frame.start.x, frame.start.y,
                frame.start.mode, frame.start.height_feet if frame.start.mode == 'flight' else 0)):
        raise ValueError('support_flight_stale_actual_frame_owner')
    return adapter


def _top_ref(frame, adapter, point):
    checked = _checked_adapter(frame, adapter)
    return next((ref for x, y, ref in checked.tops
                 if (x, y, ref.top_feet) == (point.x, point.y, point.height_feet)), None)


def _ground_point(frame, adapter, point, terrain):
    """Additional ground contact only; original terrain and body guards remain."""
    _checked_adapter(frame, adapter)
    return point.height_feet == terrain or _top_ref(frame, adapter, point) is not None


def _snapshot(game, actor, movement_kind):
    from adventure.botanical_effect_volumes import runtime_flight_frame
    from game_botanical_scene_runtime import _owner
    owner = _owner(game)
    if (type(actor) is not Unit or game.units.get(actor.id) is not actor
            or actor.id not in owner.work.state.party.units):
        raise ValueError('support_flight_exact_current_owned_hero_required')
    frame = runtime_flight_frame(game, actor, movement_kind=movement_kind)
    object_owner, context, objects = _facts(game)
    if (object_owner.program is not owner.program or object_owner.state is not owner.work.state
            or context != frame.context):
        raise ValueError('support_flight_exact_source_frame_required')
    from game_botanical_object_support import _support_at_with_facts
    tops = []
    for key, (placement, _) in sorted(objects.items()):
        for x in range(placement.position[0], placement.position[0] + placement.footprint_w):
            for y in range(placement.position[1], placement.position[1] + placement.footprint_h):
                try:
                    ref = _support_at_with_facts(game, actor, x, y,
                        placement.foot_feet + placement.body_feet, context, objects, object_id=key)
                except ValueError:
                    continue  # An insufficient/full-body-obstructed top is no endpoint.
                tops.append((x, y, ref))
    origin = current_object_support(game, actor) if actor.movement_mode == 'ground' else None
    registry = getattr(game, '_botanical_object_supports', {})
    if type(registry) is not dict or actor.movement_mode == 'flight' and actor.id in registry:
        raise ValueError('support_flight_stale_actual_movement_binding')
    return _ActualSupportFlightAdapter(game, actor, owner, owner.work, owner.program,
        owner.work.state, game.rng, game.rng.getstate(), game.botanical_context,
        game.botanical_context.geometry, game.grid, game.units, object_owner,
        object_owner.placements, owner.work.state.authored_objects, game.consumable_stock,
        game.consumable_stock.characters, getattr(game, '_botanical_object_supports', None),
        (game.round_number, owner.work.state.elapsed_rounds, owner.elapsed_rounds,
            owner.arena_round, owner.source_sha256), frame, tuple(sorted(game.units.items())),
        tuple((key, _spatial(unit)) for key, unit in sorted(game.units.items())),
        tuple((key, placement, owner.work.state.authored_objects[key],
               owner.work.state.authored_objects[key].hp)
            for key, placement in sorted(object_owner.placements.items())),
        _source_containers(game, owner), _source_signature(game, owner),
        tuple((key, record, _record_body(record))
            for key, record in sorted(game.consumable_stock.characters.items())),
        tuple(tops), origin, registry.get(actor.id))


@contextmanager
def _frame_scope(game, actor, *, movement_kind='ordinary'):
    """Private synchronous actual Source/Game/Work/RNG scope; no raw receipt API."""
    if _FRAME.get() is not None:
        raise ValueError('support_flight_nested_frame_refused')
    adapter = _snapshot(game, actor, movement_kind)
    token = _FRAME.set(adapter)
    try:
        _checked_adapter(adapter.frame, adapter)
        yield adapter.frame, adapter
        _checked_adapter(adapter.frame, adapter)
        fresh = _snapshot(game, actor, movement_kind)
        if (fresh.owner is not adapter.owner or fresh.frame != adapter.frame
                or fresh.source_signature != adapter.source_signature
                or fresh.tops != adapter.tops or fresh.origin_support != adapter.origin_support):
            raise ValueError('support_flight_changed_source_or_bodies_during_query')
    finally:
        _FRAME.reset(token)


def _allowances(game, actor):
    """Read actual shared distance; previews never create/project/reset a ledger."""
    from srd.mastery import effective_speed
    if type(actor) is not Unit or game.units.get(actor.id) is not actor:
        raise ValueError('support_flight_exact_current_owned_hero_required')
    remaining = actor.movement_remaining
    if type(remaining) not in (int, float) or not isfinite(remaining) or remaining < 0:
        raise ValueError('support_flight_actual_finite_remaining_required')
    ledgers = getattr(game, '_measured_movement', {})
    if type(ledgers) is not dict:
        raise ValueError('support_flight_actual_distance_registry_required')
    ledger = ledgers.get(actor.id)
    if ledger is not None:
        if type(ledger) is not MeasuredMovement:
            raise ValueError('support_flight_actual_distance_ledger_required')
        MeasuredMovement.model_validate(ledger.model_dump())
    spent, dash = (ledger.spent, ledger.dash_increase) if ledger else (0., 0.)
    source = checked_fly_source(game, actor)
    ground = max(0., effective_speed(actor) + dash - spent)
    air = max(0., (source.effective_fly_speed_feet / 5 if source else 0.) + dash - spent)
    expected = air if actor.movement_mode == 'flight' else ground
    ceiling = min(expected, ledger.projected_remaining) if ledger and ledger.projected_remaining is not None else expected
    reduction = max(0., ceiling - remaining)
    return max(0., ground - reduction), max(0., air - reduction)


def _forecast_body(frame, point):
    """Read-only sight/OA forecast, never an actual body/admission replacement."""
    return replace(frame.actor, x=point.x, y=point.y, foot_feet=point.height_feet)


def _seen(game, bodies):
    from game_botanical_support_actions import _visible
    return {unit.id for unit in game.units.values() if unit.controller == 'player'
        or unit.controller == 'ai' and unit.id in bodies
        and any(_visible(game, hero, unit, bodies) for hero in game.units.values()
            if hero.controller == 'player' and hero.hp > 0
            and not set(hero.conditions) & {'blinded', 'unconscious'})}


def _commit_edge(game, actor, pending, edge, frame, adapter):
    """Install only this real active, freshly guarded physical movement leg."""
    from adventure.botanical_flight import _edge
    from game_movement import flight_pending_allowances
    _checked_adapter(frame, adapter)
    if (_COMMIT.get() is not None or game._pending is not pending
            or type(pending) is not PendingFlightMove or pending.unit_id != actor.id
            or edge.start != frame.start
            or pending.award is None and (not game._is_own_turn(actor)
                or game.selected_unit_id != actor.id)
            or adapter.owner.work.state.mode != 'combat'
            or _edge(frame, edge.start, edge.end, support_adapter=adapter) != edge):
        raise ValueError('support_flight_actual_active_guarded_edge_required')
    allowances = flight_pending_allowances(game, actor, pending, _allowances(game, actor))
    if allowances is None:
        raise ValueError('support_flight_actual_paid_guarded_prefix_required')
    ground, air = allowances
    checked = flight_legal_prefix(frame, pending.flight_route, air,
        ground_allowance_squares=ground, support_adapter=adapter).route
    if checked is None or not checked.edges or checked.edges[0] != edge:
        raise ValueError('support_flight_actual_paid_guarded_prefix_required')
    ref = _top_ref(frame, adapter, edge.end) if edge.end.mode == 'ground' else None
    # Full Source values are checked at both pure-query boundaries and again
    # here, before the real consumer mutates any support or actual Unit. Inner
    # solver entries retain exact aliases rather than reserializing every row.
    if _source_signature(game, adapter.owner) != adapter.source_signature:
        raise ValueError('support_flight_changed_source_before_actual_commit')
    token = _COMMIT.set((game, actor, pending, edge, adapter))
    try:
        # No fall/mode receipt or Unit clone grants this transition. The original
        # kernel has paid the actual horizontal/vertical leg with its real sweep.
        if _COMMIT.get() != (game, actor, pending, edge, adapter):
            raise ValueError('support_flight_actual_commit_scope_required')
        detach_actual_support(game, actor)
        actor.position.x, actor.position.y = edge.end.x, edge.end.y
        actor.movement_mode = edge.end.mode
        actor.flight_altitude_feet = edge.end.height_feet if edge.end.mode == 'flight' else 0
        if ref is not None:
            _install_support(game, actor, ref)
        if edge.facing:
            actor.facing = edge.facing
        actor.moved_this_turn = True
    finally:
        _COMMIT.reset(token)


class BotanicalSupportFlightMixin:
    """Join before support-action blockers and the actual C5 flight consumer."""

    def _intercept_botanical_support_flight_action(self, action, proceed):
        """An escaped settlement failure restores the actual pre-action owners.

        Keep optional-choice/revival replay on its existing admitted path. This
        local undo runs after the inner object/web/check handlers have unwound;
        it neither replays an action nor grants a new source/geometry binding.
        """
        from game_botanical_scene_runtime import _SceneOwner
        owner = getattr(self, '_botanical_scene_owner', None)
        if (action.type != 'settle_move' or type(self._pending) is not PendingFlightMove
                or getattr(self, '_tactical_resume', None) is not None
                or type(owner) is not _SceneOwner or owner.game is not self
                or owner.work.game is not self):
            return DispatchResult.delegate()
        from copy import deepcopy
        from dataclasses import fields, is_dataclass
        from random import Random
        from enum import Enum
        from pathlib import PurePath
        from types import MethodType
        from uuid import UUID
        from pydantic import BaseModel
        from game_c5_revivify_quiet_scene import _reattach_nodes

        # Pair the fresh server capture with originals BEFORE any action or
        # generic rollback can replace a Unit, support registration or Work.
        copied = {}
        # Memoize the Game before traversing its Work.game self-cycle.
        captured = deepcopy(self, copied)
        baseline = captured.__dict__
        # Hash positions are not traversed by the existing field pairer.
        # Admit immutable values only; no copied mutable key/member may escape.
        def immutable_hash_position(value):
            if value is None or type(value) in (str, bytes, bool, int, float, complex):
                return True
            return (type(value) in (tuple, frozenset)
                    and all(immutable_hash_position(item) for item in value))

        class ActualRollbackNodes(dict):
            def __setitem__(self, identity, node):
                # This sees the ORIGINAL node before key/set equality checks.
                if (type(node) in (dict, set, frozenset)
                        and not all(immutable_hash_position(item) for item in node)):
                    raise ValueError('support_flight_actual_rollback_storage_required')
                dict.__setitem__(self, identity, node)

        actual = ActualRollbackNodes()
        _reattach_nodes(baseline, self.__dict__, actual)
        # Revival's field pairing excludes raw model/dataclass storage. Undo
        # must also preserve those original dictionaries/sets and aliases.
        storage = {id(v): v for v in copied.values()
                   if isinstance(v, BaseModel) or is_dataclass(v)}
        while storage:
            ready = [key for key in storage if key in actual]
            if not ready:
                raise ValueError('support_flight_actual_rollback_storage_required')
            for key in ready:
                saved, original = storage.pop(key), actual[key]
                slots = ('__dict__',) if hasattr(saved, '__dict__') else ()
                if isinstance(saved, BaseModel):
                    slots += ('__pydantic_extra__', '__pydantic_private__', '__pydantic_fields_set__')
                for slot in slots:
                    _reattach_nodes(getattr(saved,slot), getattr(original,slot), actual)
        pairs = tuple((saved, actual[id(saved)]) for saved in copied.values()
                      if id(saved) in actual)
        # Plan before dispatch, including raw/private storage. Unsupported
        # mutable storage must fail here, never become a copied owner on error.
        plans = []
        for saved, original in pairs:
            if type(saved) is dict:
                plans.append(('dict', original,
                    [(deepcopy(k, actual), deepcopy(v, actual)) for k,v in saved.items()]))
            elif type(saved) is list:
                plans.append(('list', original, [deepcopy(v, actual) for v in saved]))
            elif type(saved) is set:
                plans.append(('set', original, {deepcopy(v, actual) for v in saved}))
            elif isinstance(saved, BaseModel):
                plans.append(('model', original,
                    [(k, deepcopy(v, actual)) for k,v in saved.__dict__.items()]))
                for slot in ('__pydantic_extra__', '__pydantic_private__', '__pydantic_fields_set__'):
                    plans.append(('slot', original, (slot, deepcopy(getattr(saved,slot), actual))))
            elif isinstance(saved, Random):
                plans.append(('rng', original, Random.getstate(saved)))
            elif is_dataclass(saved):
                for field in fields(saved):
                    plans.append(('slot', original,
                        (field.name, deepcopy(getattr(saved,field.name), actual))))
                if hasattr(saved, '__dict__'):
                    plans.append(('model', original,
                        [(k, deepcopy(v, actual)) for k,v in saved.__dict__.items()]))
            elif type(saved) in (tuple, frozenset, object) or isinstance(saved, (Enum, PurePath, UUID, MethodType)):
                pass  # Immutable storage and original callable references.
            elif (hasattr(saved, '__dict__') and type(saved).__new__ is object.__new__
                    and not any(getattr(cls, '__slots__', ()) for cls in type(saved).__mro__)):
                plans.append(('model', original,
                    [(k, deepcopy(v, actual)) for k,v in saved.__dict__.items()]))
            else:
                raise ValueError('support_flight_actual_rollback_storage_required')
        try:
            return DispatchResult.handled(proceed())
        except Exception:
            # Reused references are actual pre-action nodes. This runs after
            # inner check/object/web handlers, and preserves their exception.
            for kind, original, values in plans:
                if kind == 'dict':
                    original.clear(); original.update(values)
                elif kind == 'list':
                    original[:] = values
                elif kind == 'set':
                    original.clear(); original.update(values)
                elif kind == 'model':
                    original.__dict__.clear(); original.__dict__.update(values)
                elif kind == 'slot':
                    object.__setattr__(original, *values)
                elif kind == 'rng':
                    Random.setstate(original, values)
            raise

    def _support_flight_project_measured_remaining(self, actor):
        if getattr(self, '_botanical_scene_owner', None) is not None:
            from game_botanical_scene_runtime import _owner
            owner = _owner(self)
            if owner.work.state.mode == 'explore':
                from game_botanical_scene_elapsed import native_phase_consumed
                if (self.units.get(actor.id) is not actor
                        or owner.work.state.party.units.get(actor.id) is not actor
                        and not native_phase_consumed(self, 'reaction_start', actor.id)):
                    raise ValueError('support_flight_actual_borrowed_quiet_hero_required')
                if owner.work.state.party.units.get(actor.id) is actor:
                    return True  # Elapsed source loss never refills the portable hero.
        return False

    def _support_flight_routes(self, actor, *, movement_kind='ordinary', allowance=None):
        if (getattr(self, '_botanical_scene_owner', None) is None
                or checked_fly_source(self, actor) is None):
            return None
        with _frame_scope(self, actor, movement_kind=movement_kind) as (frame, adapter):
            ground, air = _allowances(self, actor)
            if allowance is not None:
                ground = air = allowance
            return flight_reachable(frame, air, ground_allowance_squares=ground,
                                    support_adapter=adapter)

    def _validate_support_flight_queued_walk(self, pending, actor):
        if (getattr(self, '_botanical_scene_owner', None) is not None
                and type(pending) is PendingFlightMove):
            # Preserve PlaybackQueueMixin's original flight dispatch/Fear gate
            # before the predecessor support-action ordinary-walk refusal.
            return self._fear_walk_live(pending, actor) and self._validate_queued_flight(pending, actor)
        return None

    def _validate_support_flight_queued(self, pending, actor):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return None
        if (type(pending) is not PendingFlightMove or pending.unit_id != actor.id
                or pending.flight_route is None or pending.free != (pending.award is not None)
                or (pending.movement_kind == 'feature') != (pending.award is not None)):
            return False
        from game_movement import flight_pending_allowances, validate_flight_prefix
        with _frame_scope(self, actor, movement_kind=pending.movement_kind) as (frame, adapter):
            allowances = flight_pending_allowances(self, actor, pending, _allowances(self, actor))
            if allowances is None:
                return False
            ground, air = allowances
            return validate_flight_prefix(
                frame,
                pending,
                ground,
                air,
                actor_facing=actor.facing,
                support_adapter=adapter,
            )

    def _support_flight_discovery_route(self, actor, route):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return None
        if actor.controller != 'player' or not self.initiative_order:
            return route
        from game_movement import plan_flight_discovery_route
        with _frame_scope(self, actor, movement_kind=route.movement_kind) as (frame, _):
            bodies = {body.id: body for body in (frame.actor, *frame.bodies)}
            known = _seen(self, bodies)
            return plan_flight_discovery_route(
                self,
                actor,
                route,
                bodies=bodies,
                known=known,
                seen_fn=lambda forecast: _seen(self, forecast),
                forecast_body_fn=lambda point: _forecast_body(frame, point),
                slice_fn=self._flight_slice,
            )

    def _support_flight_events(self, actor, route, *, award=None):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return None
        from game_botanical_support_actions import _distance, _visible
        from game_movement import plan_flight_events
        from game_playback import PendingCombat
        pending = PendingFlightMove(unit_id=actor.id, flight_route=route,
            movement_kind=route.movement_kind, free=award is not None, award=award)
        if not self._validate_queued_flight(pending, actor):
            raise ValueError('support_flight_actual_guarded_route_required')
        route = self._flight_discovery_route(actor, pending.flight_route)
        with _frame_scope(self, actor, movement_kind=route.movement_kind) as (frame, _):
            bodies = {body.id: body for body in (frame.actor, *frame.bodies)}
            return plan_flight_events(
                self,
                actor,
                route,
                award=award,
                bodies=bodies,
                slice_fn=self._flight_slice,
                pending_factory=PendingFlightMove,
                combat_factory=PendingCombat,
                forecast_body_fn=lambda point: _forecast_body(frame, point),
                distance_fn=_distance,
                visible_fn=_visible,
                cells_fn=_cells,
            )

    def _support_settle_flight_move(self, pending, actor):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return None
        if self._pending is not pending or type(pending) is not PendingFlightMove:
            raise ValueError('support_flight_exact_active_pending_required')
        if not self._validate_queued_flight(pending, actor):
            return self._advance_queue()
        edges = pending.flight_route.edges
        for index in range(len(edges)):
            # Original prefix and edge checks repeat after every real contact.
            if index:
                pending.flight_route = self._flight_slice(pending.flight_route, 1,
                    len(pending.flight_route.edges))
            if not self._validate_queued_flight(pending, actor):
                break
            edge = pending.flight_route.edges[0]
            previous = set(actor.occupied_cells())
            self._sync_measured_remaining(actor)
            with _frame_scope(self, actor, movement_kind=pending.movement_kind) as (frame, adapter):
                # Exit validation is completed before the actual consumer writes.
                chosen = edge, frame, adapter
            token = _FRAME.set(chosen[2])
            try:
                _commit_edge(self, actor, pending, *chosen)
            finally:
                _FRAME.reset(token)
            if pending.award is None:
                self._record_measured_distance(actor, edge.cost)
            else:
                pending.award.spent += edge.cost
            if getattr(self, '_monster_web_context', None) is not None:
                self.refresh_monster_web_contacts()
            self._web_enter(actor, previous, previous_height_feet=edge.start.height_feet)
        self._project_measured_remaining(actor)
        return self._advance_queue()

    def _support_cancel_flight(self, stop):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return None
        pending = self._pending
        if type(pending) is not PendingFlightMove or not pending.cancellable:
            raise ValueError('No cancellable measured move is playing.')
        actor = self.units.get(pending.unit_id)
        checked = replace(pending, path=list(pending.path), facings=list(pending.facings))
        if actor is None or not self._validate_queued_flight(checked, actor):
            raise ValueError('That measured move is no longer available.')
        from game_movement import resolve_flight_cancel_waypoint
        index = resolve_flight_cancel_waypoint(checked.flight_route, stop)
        if index is None:
            raise ValueError('Choose a physical waypoint on the retained path.')
        if not index:
            self._pending, self._playback_queue = None, []
            return self._finish_player_after_action(actor)
        checked.flight_route = self._flight_slice(checked.flight_route, 0, index)
        if (not self._validate_queued_flight(checked, actor)
                or checked.flight_route.path[-1] != pending.flight_route.path[index]):
            raise ValueError('That physical waypoint is not a legal stop.')
        self._pending, self._playback_queue = checked, []
        return self._settle_flight_move(checked, actor)
