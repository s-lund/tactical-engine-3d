"""Source-owned native elapsed time, separate from current tactical admission.

Concentration p179, Death Saving Throws pp17-18, Rage p29, Fear p130,
Blindness/Deafness p113, Flying/Falling p182, rules/SRD_CC_v5.2.pdf; NOTICE.
The foreign-room Fear anchor is the user's 6 October authored-map adaptation.
This module never changes State.location or creates a replacement caster body.
Root installs the narrowly named transaction/status/quiet-owner joins separately.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, fields, is_dataclass, replace
import random
import sys
from typing import TYPE_CHECKING

from adventure.botanical_scene_positions import (
    NativeSceneReceipt, ScenePositionReceipt, _source, _native_timed,
    native_source_fingerprint, source_fingerprints, validate_native_scene_table,
    validate_native_scene_receipt, validate_stored_scene_receipt,
)
from adventure.botanical_geometry import BotanicalArenaContext
from models import Unit

if TYPE_CHECKING:
    from adventure.district import DistrictSession, Work
    from adventure.composition_current import Program
    from adventure.district_state import State
    from game import GameSession


_ACTIVE: ContextVar[NativeElapsedOwner | None] = ContextVar('source_native_elapsed', default=None)
_FACTORY_SCOPE: ContextVar[_SourceFactoryScope | None] = ContextVar('source_native_birth_factory', default=None)
_QUIESCENT_FAST_FORWARD_ENABLED = True
_TICKED_CONDITIONS = frozenset({
    'rage', 'reckless_attack', 'heroism', 'searing_smite',
    'paralyzed', 'enfeebled', 'frightened',
})


def _unit_is_quiescent(unit: Unit) -> bool:
    """True only when additional idle rounds are a provable no-op on `unit`."""
    if unit.hp <= 0 and not unit.dead:
        return False
    if unit.recovery_rounds > 0:
        return False
    if _native_timed(unit):
        return False
    if (unit.concentrating_ability or unit.concentration_rounds_left
            or unit.concentration_target_ids or unit.area_effects
            or unit.timed_conditions or unit.timed_condition_sources
            or unit.status_sources or unit.managed_conditions
            or unit.timed_spell_modifiers or unit.sacred_weapon
            or unit.frightened_of or unit.wild_shape_backup
            or unit.summon_kind
            or unit.movement_mode != 'ground' or unit.flight_altitude_feet):
        return False
    if unit.spell_modifiers.get('aid_sources'):
        return False
    if unit.conditions and _TICKED_CONDITIONS.intersection(unit.conditions):
        return False
    return True


@dataclass(frozen=True, slots=True)
class NativeTimerAuthority:
    """An internal exact prior-room timer owner; not a quiet tactical frame."""
    work: Work
    program: Program
    state: State
    rng: random.Random
    location: str
    encounter_id: str
    source_sha256: str
    receipt: NativeSceneReceipt
    game: GameSession
    interval_start: int
    interval_end: int


@dataclass(frozen=True, slots=True)
class NativeCombatAuthority:
    """Exact arena resource custody; it grants no quiet or detached geometry."""
    work: Work
    program: Program
    state: State
    rng: random.Random
    game: GameSession
    location: str
    encounter_id: str
    units_container: dict[str, Unit]
    roster: dict[str, Unit]
    stock: object
    record_container: dict
    records: dict
    portable: dict[str, Unit]
    source_sha256: str | None


@dataclass(frozen=True, slots=True)
class NativeCombatStart:
    """Only genuine quiet retirement may authorize same-room arena copies."""
    work: Work
    program: Program
    state: State
    rng: random.Random
    encounter_id: str
    receipt: NativeSceneReceipt
    copies: tuple[Unit, ...]


@dataclass(frozen=True, slots=True)
class FearRetreatAnchor:
    """Historical scalar geometry. It grants no sight, occupancy or target."""
    caster_id: str
    location: str
    encounter_id: str
    source_sha256: str
    receipt: ScenePositionReceipt
    x: int
    y: int
    absolute_feet: int
    width: int
    height: int
    body_feet: int


def _program_pin(program):
    # Route immutable Program definitions through guarded identity checks while
    # keeping mutable runtime/factory graphs on fresh _replay_fingerprint().
    from adventure.program_identity import program_or_work_pin
    return program_or_work_pin(program)


@dataclass(frozen=True, slots=True)
class _ActualFactoryGraph:
    root: object
    value_pin: str
    nodes: tuple[object, ...]


def _actual_factory_nodes(value):
    """Retain actual nested objects too: an equal child clone is not a return."""
    nodes, seen = [], set()
    def walk(actual):
        if actual is None or type(actual) in (str, int, bool, float, bytes):
            return
        if id(actual) in seen:
            return
        seen.add(id(actual))
        nodes.append(actual)
        if isinstance(actual, dict):
            for key in sorted(actual, key=lambda row: (type(row).__name__, repr(row))):
                walk(key)
                walk(actual[key])
        elif isinstance(actual, (list, tuple)):
            for row in actual:
                walk(row)
        elif isinstance(actual, (set, frozenset)):
            for row in sorted(actual, key=lambda row: (type(row).__name__, repr(row))):
                walk(row)
        elif hasattr(actual, '__dict__'):
            walk(actual.__dict__)
            if hasattr(actual, '__pydantic_fields_set__'):
                walk(actual.__pydantic_fields_set__)
                walk(actual.__pydantic_private__)
                walk(actual.__pydantic_extra__)
        elif is_dataclass(actual):
            for field in fields(actual):
                walk(getattr(actual, field.name))
    walk(value)
    return tuple(nodes)


def _freeze_factory_graph(value):
    return _ActualFactoryGraph(value, _program_pin(value), _actual_factory_nodes(value))


def _factory_graph_unchanged(graph, actual):
    if actual is not graph.root or _program_pin(actual) != graph.value_pin:
        return False
    nodes = _actual_factory_nodes(actual)
    return len(nodes) == len(graph.nodes) and all(a is b for a, b in zip(nodes, graph.nodes))


@dataclass(frozen=True, slots=True)
class _SourceBirthReturn:
    work: Work
    program: Program
    state: State
    rng: random.Random
    simulation: GameSession | None
    native_table: dict
    spatial_table: dict
    location: str
    encounter_id: str
    clock: int
    rng_state: tuple
    visited: frozenset[str]
    source_sha256: str
    graph: _ActualFactoryGraph
    old_native: tuple[tuple[str, _ActualFactoryGraph], ...]
    old_spatial: tuple[tuple[str, _ActualFactoryGraph], ...]
    state_values: tuple[tuple[str, _ActualFactoryGraph], ...]


class _SourceFactoryScope:
    """A lexical pure-factory call, never a caller supplied admission flag."""
    def __init__(self, program, state, factory):
        self.program, self.state, self.factory = program, state, factory
        self.owner = _ACTIVE.get()
        self.captured = False

    def capture(self, result):
        caller = sys._getframe(1)
        if (_FACTORY_SCOPE.get() is not self or self.captured
                or caller.f_code is not self.factory.__code__
                or caller.f_globals is not self.factory.__globals__
                or caller.f_locals.get('program') is not self.program
                or caller.f_locals.get('state') is not self.state):
            raise ValueError('native_elapsed_lexical_source_factory_required')
        self.captured = True
        if self.owner is not None:
            self.owner._record_source_birth(self, result)
        return result


@contextmanager
def _source_birth_factory(program, state):
    """Entered only by the two original public factory-return wrappers."""
    from adventure import botanical_scene_positions as schema
    caller = sys._getframe(2)  # contextlib.__enter__ calls this generator.
    factory = next((row for row in (schema.first_scene_receipt, schema.first_native_scene_receipt)
                    if caller.f_code is row.__code__ and caller.f_globals is row.__globals__), None)
    if (factory is None or caller.f_locals.get('program') is not program
            or caller.f_locals.get('state') is not state or _FACTORY_SCOPE.get() is not None):
        raise ValueError('native_elapsed_lexical_source_factory_required')
    scope = _SourceFactoryScope(program, state, factory)
    if scope.owner is not None:
        scope.owner._identity()
        if scope.owner.program is not program or scope.owner.state is not state:
            raise ValueError('native_elapsed_actual_source_factory_owner_required')
    token = _FACTORY_SCOPE.set(scope)
    try:
        yield scope
    finally:
        _FACTORY_SCOPE.reset(token)


class _ReactionStartedSet:
    """Compact interval-backed set of ``(round_number, unit_id)`` reservations.

    Preserves exact ``set[tuple[int, str]]`` semantics for iteration, membership,
    equality, ``frozenset(...)``, ``clear()``, and ``_replay_fingerprint()``, while
    keeping multi-day regional travel intervals O(units) instead of O(rounds * units).
    """

    def __init__(self) -> None:
        self._ranges: dict[str, list[tuple[int, int]]] = {}

    def reserve_interval(self, start: int, end: int, unit_ids: tuple[str, ...]) -> bool:
        if start > end or not unit_ids:
            return True
        for uid in unit_ids:
            for lo, hi in self._ranges.get(uid, ()):
                if not (end < lo or start > hi):
                    return False
        for uid in unit_ids:
            bucket = self._ranges.get(uid)
            if bucket is None:
                self._ranges[uid] = [(start, end)]
            elif bucket[-1][1] + 1 == start:
                bucket[-1] = (bucket[-1][0], end)
            else:
                bucket.append((start, end))
        return True

    def clear(self) -> None:
        self._ranges.clear()

    def __bool__(self) -> bool:
        return bool(self._ranges)

    def __len__(self) -> int:
        return sum(hi - lo + 1 for rows in self._ranges.values() for lo, hi in rows)

    def __contains__(self, item: object) -> bool:
        if not (isinstance(item, tuple) and len(item) == 2):
            return False
        rnd, uid = item
        if type(rnd) is not int or type(uid) is not str:
            return False
        return any(lo <= rnd <= hi for lo, hi in self._ranges.get(uid, ()))

    def __iter__(self):
        for uid, rows in self._ranges.items():
            for lo, hi in rows:
                for rnd in range(lo, hi + 1):
                    yield (rnd, uid)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, _ReactionStartedSet):
            return self._ranges == other._ranges
        if isinstance(other, (set, frozenset)):
            if not other and not self._ranges:
                return True
            if len(self) != len(other):
                return False
            return all(item in other for item in self)
        return NotImplemented


_PROJECTION_TOKEN = object()


class NativeElapsedOwner:
    """One real speculative Work owns every retained native and one clock.

    Construction is confined to native_elapsed_transaction. Receipt Units are
    borrowed by reference; detached maps never contain absent party members.
    The ordinary services consumer retains sole fuel/clock/record ownership.
    """

    def __init__(
        self,
        session,
        work,
        *,
        object_round_finish=None,
        _baseline=None,
        _projection=None,
    ):
        from adventure.district import DistrictSession, Work
        if _projection is _PROJECTION_TOKEN:
            baseline = _baseline
            if (not isinstance(session, DistrictSession)
                    or not isinstance(baseline, Work)
                    or baseline is not session._work
                    and baseline is not getattr(session, '_publishing_work', None)):
                raise ValueError('native_elapsed_actual_speculative_district_owner_required')
        else:
            if _baseline is not None or _projection is not None:
                raise ValueError('native_elapsed_actual_speculative_district_owner_required')
            baseline = session._work if isinstance(session, DistrictSession) else None
        if (not isinstance(session, DistrictSession) or not isinstance(work, Work)
                or baseline is None or work is baseline or work is session._work
                or not isinstance(work.rng, random.Random)
                or work.state.package_id != session.program.id
                or work.state.instance_id != baseline.state.instance_id
                or work.state.revision != baseline.state.revision
                or work.rng.getstate() != baseline.rng.getstate()
                or work.state.native_scene_receipts != baseline.state.native_scene_receipts
                or work.state.scene_positions != baseline.state.scene_positions
                or work.state.actor_outcomes != baseline.state.actor_outcomes):
            raise ValueError('native_elapsed_actual_speculative_district_owner_required')
        if object_round_finish is not None:
            # Baseline admission above stays intact. The accepted paid round
            # must become the actual graph before any owner aliases are bound.
            from adventure.district_object_round import prepare_object_round_finish
            prepare_object_round_finish(session,work,*object_round_finish)
        validate_native_scene_table(session.program, work.state)
        self.session, self.work, self.program = session, work, session.program
        self._original_work = work
        self.state, self.rng = work.state, work.rng
        self.program_pin = _program_pin(self.program)
        self._has_retained_scenes = bool(self.program.measured_scenes)
        self._measured_locations = frozenset(row.location for row in self.program.measured_scenes)
        self.table = work.state.native_scene_receipts
        self.receipts = dict(self.table)
        self.spatial_table = work.state.scene_positions
        self.spatial_receipts = dict(self.spatial_table)
        self._source_births: list[_SourceBirthReturn] = []
        self.party = work.state.party.units
        self.records = work.state.party.records
        # Original speculative resource references, not equality admission.
        # Only the existing canonical graph-transition seams below replace them.
        self._round_party = dict(self.party)
        self._round_records = dict(self.records)
        self._round_natives = {key: (*row.units, *row.dead_bodies) for key, row in self.receipts.items()}
        self._reaction_started = _ReactionStartedSet()
        self.clock = work.state.elapsed_rounds
        self.start_clock = self.clock
        self.timer_frames: dict[str, NativeTimerAuthority] = {}
        self.current_game = None
        self.party_simulation = None
        self.processing = False
        self.interval = None
        self.round_end = None
        self.turn = None
        self.consumed_phases: set[tuple[int, str]] = set()
        self.combat: NativeCombatAuthority | None = None
        self.combat_start: NativeCombatStart | None = None
        self.combat_action = None
        self.combat_rounds: list[int] = []
        self.combat_observed = 0
        self.combat_debited = 0
        self.combat_complete = False
        self._completed_quiet_interval = None
        self._quiet_defeat = None
        self._quiet_interval_mode = None
        self.checkpoint = work.checkpoint
        self._preflight_sources()

    def _needs_mid_txn_source_pin(self) -> bool:
        return self._has_retained_scenes and (
            bool(self.table)
            or bool(self.spatial_table)
            or bool(self._source_births)
            or self.current_game is not None
            or self.combat is not None
            or self.state.location in self._measured_locations
        )

    def _identity(self, *, source=None):
        check_source = self._needs_mid_txn_source_pin() if source is None else source
        if (_ACTIVE.get() is not self or self.work is not self._original_work
                or self.work.state is not self.state
                or self.work.rng is not self.rng or self.session.program is not self.program
                or not self._has_retained_scenes and self.program.measured_scenes
                or check_source and _program_pin(self.program) != self.program_pin
                or self.state.native_scene_receipts is not self.table
                or self.state.party.units is not self.party
                or self.state.party.records is not self.records
                or set(self.table) != set(self.receipts)
                or any(self.table[key] is not value for key, value in self.receipts.items())):
            raise ValueError('native_elapsed_current_source_work_graph_required')
        if (self.state.scene_positions is not self.spatial_table
                or set(self.spatial_table) != set(self.spatial_receipts)
                or any(self.spatial_table[key] is not value for key, value in self.spatial_receipts.items())):
            raise ValueError('native_elapsed_current_spatial_work_graph_required')
        if type(self.state.elapsed_rounds) is not int or self.state.elapsed_rounds != self.clock:
            raise ValueError('native_elapsed_exact_completed_clock_required')
        if self.combat is not None:
            frame = self.combat
            game = frame.game
            from game_district_summons import is_arena_summon, validate_arena_summon
            durable_players = {unit.id for unit in game.units.values()
                               if unit.controller == 'player' and not is_arena_summon(unit)}
            for unit in game.units.values():
                if is_arena_summon(unit):
                    validate_arena_summon(unit, self.party)
            if (frame.work is not self.work or frame.program is not self.program
                    or frame.state is not self.state or frame.rng is not self.rng
                    or self.state.mode != 'combat' or self.state.active_encounter != frame.encounter_id
                    or self.state.location != frame.location or self.work.game is not game
                    or game.rng is not self.rng or game.units is not frame.units_container
                    or any(game.units.get(key) is not unit for key, unit in frame.roster.items())
                    or game.consumable_stock is not frame.stock
                    or game.consumable_stock.characters is not frame.record_container
                    or any(game.consumable_stock.characters.get(key) is not record
                           for key, record in frame.records.items())
                    or any(self.party.get(key) is not unit for key, unit in frame.portable.items())
                    or durable_players != set(self.party)):
                raise ValueError('native_elapsed_exact_combat_resource_custody_required')
            if frame.source_sha256 is not None:
                from game_botanical_scene_runtime import _owner
                binding = _owner(game, self.program, self.state, check_source=check_source)
                if (binding.work is not self.work or binding.source_sha256 != frame.source_sha256
                        or any(game.units.get(unit.id) is not unit
                               for unit in (*self.receipts[frame.location].units,
                                            *self.receipts[frame.location].dead_bodies))):
                    raise ValueError('native_elapsed_exact_combat_source_custody_required')
        if self.current_game is not None:
            game = self.current_game
            prior = self.receipts.get(game.botanical_context.location)
            if (game is not self.work.game or game.rng is not self.rng or prior is None
                    or game.botanical_context.location != self.state.location
                    or any(game.units.get(key) is not unit for key, unit in self.party.items())
                    or any(game.units.get(unit.id) is not unit
                           for unit in (*prior.units, *prior.dead_bodies))
                    or any(game.consumable_stock.characters.get(key) is not record
                           for key, record in self.records.items())):
                raise ValueError('native_elapsed_exact_current_resource_custody_required')
            if source:
                from game_botanical_scene_runtime import _owner
                _owner(game, self.program, self.state)
        if self.party_simulation is not None and self.party_simulation is not self.current_game:
            if self.party_simulation.units is not self.party or self.party_simulation.rng is not self.rng:
                raise ValueError('native_elapsed_exact_portable_resource_custody_required')
        for frame in self.timer_frames.values():
            if (frame.work is not self.work or frame.state is not self.state
                    or frame.program is not self.program or frame.rng is not self.rng
                    or frame.game.rng is not self.rng
                    or self.interval != (frame.interval_start, frame.interval_end)
                    or frame.receipt is not self.receipts[frame.location]
                    or frame.game is self.work.game
                    or any(frame.game.units.get(unit.id) is not unit
                           for unit in (*frame.receipt.units, *frame.receipt.dead_bodies))
                    or {unit.id for unit in frame.game.units.values() if unit.controller != 'scenery'}
                       != {unit.id for unit in (*frame.receipt.units,*frame.receipt.dead_bodies)}
                    or any(unit.controller == 'player' for unit in frame.game.units.values())):
                raise ValueError('native_elapsed_detached_source_identity_required')
            if source:
                digest = native_source_fingerprint(self.program, self.state,
                    location=frame.location, encounter_id=frame.encounter_id,
                    geometry=frame.game.botanical_context.geometry, current=False)
                if digest != frame.source_sha256:
                    raise ValueError('native_elapsed_changed_detached_source')

    def _record_source_birth(self, scope, result):
        caller = sys._getframe(1)
        if (_FACTORY_SCOPE.get() is not scope or scope.owner is not self
                or caller.f_code is not _SourceFactoryScope.capture.__code__
                or sys._getframe(2).f_code is not scope.factory.__code__):
            raise ValueError('native_elapsed_lexical_source_factory_required')
        self._identity()
        if result is None or self.state.location in self.receipts:
            return  # A pure unused/read-only result grants no durable admission.
        expected = (ScenePositionReceipt if scope.factory.__name__ == 'first_scene_receipt'
                    else NativeSceneReceipt)
        if (type(result) is not expected or scope.state is not self.state
                or scope.program is not self.program or result.location != self.state.location
                or self.state.location in self.state.visited_locations
                or self.state.location in self.spatial_receipts):
            raise ValueError('native_elapsed_actual_first_source_return_required')
        encounter = next(row for row in self.program.encounters if row.id == result.encounter_id)
        digest = native_source_fingerprint(self.program, self.state, location=result.location,
            encounter_id=result.encounter_id, geometry=encounter.geometry)
        # Dialogue dismissal belongs to travel; all other original State values
        # must survive the paired factories and bounded admission unchanged.
        omitted = {'scene_positions', 'native_scene_receipts', 'visited_locations',
                   'dialogue_actor', 'open_document'}
        evidence = _SourceBirthReturn(self.work, self.program, self.state, self.rng, self.party_simulation,
            self.table, self.spatial_table, result.location, result.encounter_id, self.clock,
            self.rng.getstate(), frozenset(self.state.visited_locations), digest,
            _freeze_factory_graph(result),
            tuple((key, _freeze_factory_graph(row)) for key, row in sorted(self.receipts.items())),
            tuple((key, _freeze_factory_graph(row)) for key, row in sorted(self.spatial_receipts.items())),
            tuple((key, _freeze_factory_graph(value)) for key, value in sorted(self.state.__dict__.items())
                  if key not in omitted))
        self._source_births.append(evidence)

    def _adopt_source_births(self):
        added = set(self.table) - set(self.receipts)
        spatial_added = set(self.spatial_table) - set(self.spatial_receipts)
        if not added and not spatial_added:
            return
        if (_ACTIVE.get() is not self or self.work is not self._original_work
                or self.work.state is not self.state or self.work.rng is not self.rng
                or self.session.program is not self.program or _program_pin(self.program) != self.program_pin
                or self.state.native_scene_receipts is not self.table
                or self.state.scene_positions is not self.spatial_table
                or self.state.party.units is not self.party or self.state.party.records is not self.records
                or added != {self.state.location} or spatial_added != added
                or set(self.table) != set(self.receipts) | added
                or set(self.spatial_table) != set(self.spatial_receipts) | added
                or any(self.table[key] is not row for key, row in self.receipts.items())
                or any(self.spatial_table[key] is not row for key, row in self.spatial_receipts.items())
                or self.current_game is not None
                or self.work.game is not None or self.combat is not None or self.combat_start is not None
                or self.processing or self.interval is not None or self.timer_frames
                or self.party_simulation is not None and (
                    self.party_simulation.units is not self.party or self.party_simulation.rng is not self.rng
                    or self.party_simulation.botanical_context is not None)):
            raise ValueError('native_elapsed_actual_paired_source_birth_required')
        location = self.state.location
        native, spatial = self.table[location], self.spatial_table[location]
        pair = tuple(next((proof for proof in self._source_births if proof.graph.root is result), None)
                     for result in (native, spatial))
        if any(proof is None for proof in pair):
            raise ValueError('native_elapsed_actual_paired_source_birth_required')
        for proof, result in zip(pair, (native, spatial)):
            if (proof.work is not self.work or proof.program is not self.program
                    or proof.state is not self.state or proof.rng is not self.rng
                    or proof.simulation is not self.party_simulation
                    or proof.native_table is not self.table or proof.spatial_table is not self.spatial_table
                    or proof.location != location or proof.encounter_id != native.encounter_id
                    or proof.clock != self.clock or self.state.elapsed_rounds != self.clock
                    or type(self.state.elapsed_rounds) is not int or self.rng.getstate() != proof.rng_state
                    or self.state.visited_locations != proof.visited | {location}
                    or not _factory_graph_unchanged(proof.graph, result)
                    or any(not _factory_graph_unchanged(graph, self.table.get(key))
                           for key, graph in proof.old_native)
                    or any(not _factory_graph_unchanged(graph, self.spatial_table.get(key))
                           for key, graph in proof.old_spatial)
                    or any(not _factory_graph_unchanged(graph, self.state.__dict__.get(key))
                           for key, graph in proof.state_values)):
                raise ValueError('native_elapsed_unchanged_actual_source_birth_required')
            encounter = next(row for row in self.program.encounters if row.id == proof.encounter_id)
            if native_source_fingerprint(self.program, self.state, location=location,
                    encounter_id=proof.encounter_id, geometry=encounter.geometry) != proof.source_sha256:
                raise ValueError('native_elapsed_changed_actual_birth_source')
        from adventure.botanical_scene_positions import validate_scene_position_table
        validate_native_scene_table(self.program, self.state)
        validate_scene_position_table(self.program, self.state)
        self.receipts[location] = native
        self._round_natives[location] = (*native.units, *native.dead_bodies)
        self.spatial_receipts[location] = spatial
        self._identity()

    def units(self):
        """Resource identities only. Never a tactical roster or body list."""
        rows = (dict(self.party) if self.combat is None else
                {unit.id: unit for unit in self.combat.game.units.values()
                 if unit.controller != 'scenery'})
        for location, receipt in self.receipts.items():
            if self.combat is not None and location == self.combat.location:
                continue
            for unit in (*receipt.units, *receipt.dead_bodies):
                if unit.id in rows:
                    raise ValueError('native_elapsed_duplicate_resource_owner')
                rows[unit.id] = unit
        return rows

    def _preflight_sources(self):
        rows = self.units()
        for receipt in self.receipts.values():
            for unit in (*receipt.units, *receipt.dead_bodies):
                if _native_timed(unit) and receipt.elapsed_rounds != self.clock:
                    raise ValueError('native_scene_actual_elapsed_condition_consumer_required')
                for effect in unit.status_sources:
                    if effect.get('concentration') and effect.get('source') not in rows:
                        raise ValueError('native_elapsed_actual_concentration_source_required')

    def owns_game(self, game):
        return (game is self.current_game or game is self.party_simulation
                or self.combat is not None and game is self.combat.game
                or any(frame.game is game for frame in self.timer_frames.values()))

    def bind_current(self, game, prior):
        self._identity()
        from game_botanical_scene_runtime import _owner
        owner = _owner(game, self.program, self.state)
        if (owner.work is not self.work or game is not self.work.game
                or prior is not self.receipts.get(owner.location)
                or any(game.units.get(unit.id) is not unit
                       for unit in (*prior.units, *prior.dead_bodies))):
            raise ValueError('native_elapsed_actual_current_game_required')
        self.current_game = game

    def prepare_combat_start(self, encounter_id):
        self._identity()
        if self.combat is not None or self.combat_start is not None or self.state.mode != 'explore':
            raise ValueError('native_elapsed_actual_unstarted_encounter_required')
        encounter = next(row for row in self.program.encounters if row.id == encounter_id)
        current = self.receipts.get(self.state.location)
        retained = {unit.id for row in self.receipts.values()
                    for unit in (*row.units, *row.dead_bodies)}
        if current is None:
            if retained.intersection(row.actor for row in encounter.combatants):
                raise ValueError('native_elapsed_noise_cannot_transfer_foreign_native_body')
            return
        if current.encounter_id != encounter_id or encounter.location != self.state.location:
            raise ValueError('native_elapsed_noise_cannot_transfer_foreign_native_body')
        from game_botanical_quiet import current_quiet_geometry_owner
        quiet = current_quiet_geometry_owner(self.work, self.program)
        if quiet.game is not self.current_game or quiet._native is not current:
            raise ValueError('native_elapsed_actual_quiet_retirement_required')
        # Close/capture while mode is still explore and Game is still owned.
        quiet.close(success=True)
        self._identity()
        current = self.receipts[self.state.location]
        if self.work.game is not None or self.current_game is not None:
            raise ValueError('native_elapsed_actual_retired_combat_start_required')
        self.combat_start = NativeCombatStart(self.work, self.program, self.state, self.rng,
            encounter_id, current, tuple(unit.model_copy(deep=True)
                for unit in (*current.units, *current.dead_bodies)))

    def bind_combat(self, game, *, starting=False):
        self._identity()
        if (self.combat is not None or self.current_game is not None
                or self.work.game is not game or self.state.mode != 'combat'
                or game.rng is not self.rng or game.arena_encounter_id != self.state.active_encounter):
            raise ValueError('native_elapsed_actual_combat_binding_required')
        native = self.receipts.get(self.state.location)
        source = None
        if any(scene.location == self.state.location for scene in self.program.measured_scenes):
            from game_botanical_scene_runtime import _owner
            binding = _owner(game, self.program, self.state)
            if binding.work is not self.work or native is None or native.encounter_id != game.arena_encounter_id:
                raise ValueError('native_elapsed_actual_same_room_combat_source_required')
            source = binding.source_sha256
            if starting:
                transfer = self.combat_start
                if (type(transfer) is not NativeCombatStart or transfer.receipt is not native
                        or any(game.units.get(unit.id) is not unit for unit in transfer.copies)):
                    raise ValueError('native_elapsed_actual_transferred_combat_resources_required')
                actual = transfer.copies
            else:
                actual = (*native.units, *native.dead_bodies)
                if any(game.units.get(unit.id) is not unit for unit in actual):
                    raise ValueError('native_elapsed_actual_existing_combat_resources_required')
            if starting:
                captured = native.model_copy(update={
                    'units': tuple(unit for unit in actual if not unit.dead),
                    'dead_bodies': tuple(unit for unit in actual if unit.dead)})
                self.table[native.location] = self.receipts[native.location] = captured
                self._round_natives[native.location] = (*actual,)
        from game_district_summons import is_arena_summon, validate_arena_summon
        roster = {unit.id: unit for unit in game.units.values()
                  if unit.controller != 'scenery' and not is_arena_summon(unit)}
        if set(self.party) != {key for key, unit in roster.items() if unit.controller == 'player'}:
            raise ValueError('native_elapsed_complete_actual_combat_party_required')
        for unit in game.units.values():
            if is_arena_summon(unit):
                validate_arena_summon(unit, self.party)
        self.combat = NativeCombatAuthority(self.work, self.program, self.state, self.rng,
            game, self.state.location, game.arena_encounter_id, game.units, roster,
            game.consumable_stock, game.consumable_stock.characters,
            dict(game.consumable_stock.characters), dict(self.party), source)
        self.combat_start = None
        self._preflight_sources()
        self._identity()

    def begin_combat_action(self, game):
        self._identity()
        if (self.combat is None or self.combat.game is not game or self.combat_action is not None
                or self.processing or self.interval is not None):
            raise ValueError('native_elapsed_genuine_combat_action_observation_required')
        self.combat_action = (game.round_number, game.combat_over)
        self.combat_rounds = []
        self.combat_observed = self.combat_debited = 0
        self.combat_complete = False

    def combat_wrap(self, game):
        self._identity()
        if (self.combat_action is None or self.combat.game is not game or self.combat_complete
                or type(game.round_number) is not int):
            raise ValueError('native_elapsed_actual_initiative_wrap_required')
        baseline = max(1, self.combat_action[0])
        if game.round_number == 1 and self.combat_action[0] == 0 and not self.combat_rounds:
            return  # Initiative installation 0 -> 1 supplies no elapsed round.
        if game.round_number != baseline + len(self.combat_rounds) + 1:
            raise ValueError('native_elapsed_exact_once_initiative_wrap_required')
        self.combat_rounds.append(game.round_number)
        self._run_foreign_combat_round()

    def complete_combat_action(self, game, rounds):
        self._identity()
        if self.combat_action is None or self.combat.game is not game or self.combat_complete:
            raise ValueError('native_elapsed_actual_completed_combat_action_required')
        before, was_over = self.combat_action
        full = max(0, game.round_number - max(1, before))
        partial = bool(game.combat_over and not was_over and game.round_number)
        if type(rounds) is not int or rounds != full + partial or len(self.combat_rounds) != full:
            raise ValueError('native_elapsed_combat_service_debit_must_match_observed_ledger')
        if partial:
            self._run_foreign_combat_round()
        self.combat_complete = True
        if self.combat_observed != rounds:
            raise ValueError('native_elapsed_combat_service_debit_must_match_observed_ledger')
        if not rounds:
            self.finish_interval(self.clock)

    def _run_foreign_combat_round(self):
        self._identity()
        origin = self.clock + self.combat_observed
        self.interval = (self.clock, origin + 1)
        self.timer_frames = {key: replace(frame, interval_start=self.interval[0],
            interval_end=self.interval[1]) for key, frame in self.timer_frames.items()}
        frames = [self.timer_frames[location].game if location in self.timer_frames
                  else self._detached(location) for location in sorted(self.receipts)
                  if location != self.combat.location]
        self._validate_round_frames(frames)
        self._run_round_frames(frames, origin, 1)
        self.combat_observed += 1

    def combat_debit(self, rounds):
        self._identity()
        if (not self.combat_complete or type(rounds) is not int or rounds <= 0
                or self.combat_debited + rounds > self.combat_observed):
            raise ValueError('native_elapsed_combat_service_debit_must_match_observed_ledger')
        self.combat_debited += rounds
        return self.clock + rounds

    def _detached(self, location):
        receipt = self.receipts[location]
        encounter = next(row for row in self.program.encounters if row.id == receipt.encounter_id)
        _source(self.program, self.state, location, encounter.id, encounter.geometry, current=False)
        from game import GameSession
        from consumables import ConsumableStock
        game = GameSession(random.Random(0))
        game.reset_arena(encounter.width, encounter.height)
        game.grid = replace(game.grid, heights=tuple(sorted(
            (row.x, row.y, row.height_feet) for row in encounter.geometry.surfaces)))
        game.botanical_context = BotanicalArenaContext(location=location,
            encounter_id=encounter.id, geometry=encounter.geometry)
        game.arena_encounter_id = encounter.id
        game.rng = self.rng
        game.units = {unit.id: unit for unit in (*receipt.units, *receipt.dead_bodies)}
        game.consumable_stock = ConsumableStock({}, [])
        # No party stamp/material alias enters a prior room. Native death still
        # uses the genuine campaign-relative native death transition consumer.
        game._bind_revival_authority({}, elapsed_rounds=self.clock, corpse_stamps={}, quiet=True)
        if self.interval is None:
            raise ValueError('native_elapsed_exact_detached_interval_required')
        frame = NativeTimerAuthority(self.work, self.program, self.state, self.rng,
            location, encounter.id, receipt.source_sha256, receipt, game, *self.interval)
        self.timer_frames[location] = frame
        _bind_detached_geometry(game, frame)
        return game

    def _frames(self, simulation):
        if self.current_game is not None:
            if simulation is not self.current_game or simulation is not self.work.game:
                raise ValueError('native_elapsed_actual_quiet_simulation_required')
            current = simulation.botanical_context.location
        else:
            if (simulation.units is not self.party or simulation.rng is not self.rng
                    or simulation.botanical_context is not None):
                raise ValueError('native_elapsed_actual_portable_simulation_required')
            current = None
        self.party_simulation = simulation
        frames = [simulation]
        for location in sorted(self.receipts):
            if location != current:
                frames.append(self.timer_frames[location].game if location in self.timer_frames
                              else self._detached(location))
        return frames

    def _sync_outcomes(self):
        for receipt in self.receipts.values():
            for unit in (*receipt.units, *receipt.dead_bodies):
                self.state.actor_outcomes[unit.id] = ('dead' if unit.dead else 'unconscious'
                    if unit.hp <= 0 or 'unconscious' in unit.conditions else 'alive')

    def run_rounds(self, simulation, rounds):
        """Called at services' actual tick seam, before its one fuel/clock debit."""
        self._identity()
        from adventure import district_services as services
        caller = sys._getframe(1)
        if (caller.f_code is not services.elapse_party_and_fuel.__code__
                or caller.f_globals is not services.elapse_party_and_fuel.__globals__
                or caller.f_locals.get('native') is not self
                or caller.f_locals.get('state') is not self.state
                or caller.f_locals.get('rng') is not self.rng
                or caller.f_locals.get('combat') is not False
                or caller.f_locals.get('rounds') != rounds):
            raise ValueError('native_elapsed_actual_service_round_start_required')
        if self.processing or type(rounds) is not int or rounds <= 0:
            raise ValueError('native_elapsed_real_positive_interval_required')
        self._completed_quiet_interval = self._quiet_defeat = None
        self._quiet_interval_mode = self.state.mode
        self.interval = (self.clock, self.clock + rounds)
        frames = self._frames(simulation)
        self._validate_round_frames(frames)
        self._run_round_frames(frames, self.clock, rounds)
        return self.clock + rounds

    def _actual_round_partition(self, frames):
        """Read-only actual body partition, never a callable readiness grant.

        Constructed frames are matched to the existing Source owners, original
        resource objects and complete current/portable/foreign partition before
        any roll or write. Equal caller Games, alias IDs and omitted Units fail.
        """
        self._identity(source=False)
        from game import GameSession
        if (type(frames) not in (tuple, list) or self.interval is None
                or type(self.interval[0]) is not int or type(self.interval[1]) is not int
                or self.interval[0] != self.clock or self.interval[1] <= self.clock
                or set(self.party) != set(self._round_party)
                or set(self.records) != set(self._round_records)
                or any(self.party.get(key) is not unit for key, unit in self._round_party.items())
                or any(self.records.get(key) is not record for key, record in self._round_records.items())
                or set(self.receipts) != set(self._round_natives)):
            raise ValueError('native_elapsed_original_round_resources_required')
        for key, receipt in self.receipts.items():
            actual, original = (*receipt.units, *receipt.dead_bodies), self._round_natives[key]
            if (len(actual) != len(original)
                    or {unit.id: id(unit) for unit in actual} != {unit.id: id(unit) for unit in original}):
                raise ValueError('native_elapsed_original_round_resources_required')
        locations = sorted(self.receipts)
        expected = []
        if self.combat is not None:
            if self.current_game is not None:
                raise ValueError('native_elapsed_actual_round_partition_required')
            locations = [key for key in locations if key != self.combat.location]
        else:
            primary = self.current_game if self.current_game is not None else self.party_simulation
            if primary is None or self.party_simulation is not primary:
                raise ValueError('native_elapsed_actual_round_partition_required')
            if self.current_game is not None:
                location = primary.botanical_context.location
                if location != self.state.location or location not in self.receipts:
                    raise ValueError('native_elapsed_actual_round_partition_required')
                units = (*self._round_party.values(), *self._round_natives[location])
                locations.remove(location)
            else:
                if (primary.units is not self.party or primary.rng is not self.rng
                        or primary.botanical_context is not None
                        or getattr(primary, '_revival_records', None) is not self.records
                        or getattr(primary, '_native_corpse_stamps', None) is not self.state.native_corpse_stamps):
                    raise ValueError('native_elapsed_actual_portable_round_partition_required')
                units = tuple(self._round_party.values())
            expected.append((primary, units))
        if set(self.timer_frames) != set(locations):
            raise ValueError('native_elapsed_actual_round_partition_required')
        for location in locations:
            authority = self.timer_frames[location]
            if (type(authority) is not NativeTimerAuthority
                    or authority.receipt is not self.receipts[location]
                    or authority.location != location):
                raise ValueError('native_elapsed_actual_round_partition_required')
            expected.append((authority.game, self._round_natives[location]))
        if (len(frames) != len(expected)
                or any(actual is not game for actual, (game, _) in zip(frames, expected))):
            raise ValueError('native_elapsed_actual_round_partition_required')
        games, objects, identities = set(), set(), set()
        partition = []
        for game, units in expected:
            if not isinstance(game, GameSession) or id(game) in games or not self.owns_game(game):
                raise ValueError('native_elapsed_unique_actual_round_frames_required')
            games.add(id(game))
            roster = {key: unit for key, unit in game.units.items() if unit.controller != 'scenery'}
            if (len(roster) != len(units) or set(roster) != {unit.id for unit in units}
                    or any(type(unit) is not Unit or roster.get(unit.id) is not unit for unit in units)):
                raise ValueError('native_elapsed_complete_actual_round_units_required')
            for unit in units:
                if id(unit) in objects or unit.id in identities:
                    raise ValueError('native_elapsed_unique_actual_round_units_required')
                objects.add(id(unit))
                identities.add(unit.id)
            # Retain the original Game roster iteration/RNG order after proving
            # every member against the private original-reference pins.
            partition.append((game, tuple(roster.values())))
        return tuple(partition)

    def _validate_round_frames(self, frames):
        # Source ownership and all required adapters validate before any roll.
        self._actual_round_partition(frames)
        for game in frames:
            for unit in game.units.values():
                if unit.controller == 'scenery':
                    continue
                from game_c5_fear import active_fear_sources
                for effect in active_fear_sources(game, unit):
                    source = source_unit(game, effect.source)
                    if game.botanical_context is None:
                        raise ValueError('native_elapsed_actual_fear_geometry_required')
                    if (source_location(game, source) == game.botanical_context.location
                            and game.units.get(source.id) is not source):
                        raise ValueError('native_elapsed_actual_local_fear_caster_body_required')
                    if source_location(game, source) != game.botanical_context.location:
                        fear_retreat_anchor(game, source)
            local_source_areas(game)

    def _run_round_frames(self, frames, origin, rounds):
        """Only these actual local bodies consume turns/saves/damage/fall."""
        if self.processing:
            raise ValueError('native_elapsed_nested_body_interval_refused')
        self._identity()
        expected_origin = self.clock + (self.combat_observed if self.combat is not None else 0)
        if (type(origin) is not int or type(rounds) is not int or rounds <= 0
                or origin != expected_origin or self.interval != (self.clock, origin + rounds)
                or self.round_end is not None or self.turn is not None or self.consumed_phases
                or self.combat is not None and (rounds != 1 or self.combat_action is None
                                                or self.combat_complete)):
            raise ValueError('native_elapsed_genuine_round_start_required')
        self._validate_round_frames(frames)
        partition = self._actual_round_partition(frames)
        living_ids = tuple(unit.id for _, units in partition for unit in units if not unit.dead)
        # Private consumed-phase proof, never a caller permission or durable
        # resource counter. Reserve the whole genuine interval before any roll.
        if not self._reaction_started.reserve_interval(origin + 1, origin + rounds, living_ids):
            raise ValueError('native_elapsed_reaction_start_already_consumed')
        self.processing = True
        try:
            from srd.barbarian import start_turn, end_turn
            from srd.dice import Dice
            for offset in range(rounds):
                self._identity(source=False)
                # Re-prove identities before every round, retaining actual death
                # and recovery objects; no recapture can manufacture a new turn.
                partition = self._actual_round_partition(frames)
                self.round_end = origin + offset + 1
                for game, units in partition:
                    game._revival_clock_origin = origin + offset
                    for unit in units:
                        if _native_timed(unit):
                            start_turn(unit)
                            end_turn(unit)
                        game._native_death_save(unit, Dice(self.rng))
                        # Reactions p10, rules/SRD_CC_v5.2.pdf; accepted18Oct
                        # genuine quiet own-start. No other economy is reset.
                        # A corpse has no next own-turn start. Keep its complete
                        # retained fields; readiness is independently ineligible.
                        if not unit.dead:
                            unit.reaction_available = unit.hp > 0
                self._sync_outcomes()
                # Every actual caster expires before any dependent source row.
                for game in frames:
                    game._tick_concentration('player')
                    game._tick_concentration('ai')
                for game in frames:
                    game._tick_timed_conditions('player')
                    game._tick_timed_conditions('ai')
                for game in frames:
                    game._status_tick('player')
                    game._status_tick('ai')
                self._sync_outcomes()
                for game in frames:
                    self._fear_turns(game)
                for game in frames:
                    game._status_tick('player', end=True)
                    game._status_tick('ai', end=True)
                    game._aid_finish_elapsed_round(self.round_end)
                    game._revival_clock_origin = self.round_end
                self._sync_outcomes()
                for game in frames:
                    if any(unit.movement_mode == 'flight' for unit in game.units.values()):
                        game._settle_lost_flight()
                self._sync_outcomes()
                if offset < rounds - 1 and self._can_fast_forward_quiescent_rounds(frames):
                    remaining = rounds - 1 - offset
                    self._identity(source=False)
                    self._actual_round_partition(frames)
                    self.round_end = origin + rounds
                    for game in frames:
                        game.web_turn_serial += 2 * remaining
                        game.campaign_round_origin = self.round_end - max(0, game.round_number - 1)
                        game._revival_clock_origin = self.round_end
                    self._sync_outcomes()
                    break
        finally:
            self.processing = False
            self.round_end = None
            self.turn = None
            self.consumed_phases.clear()

    def _can_fast_forward_quiescent_rounds(self, frames) -> bool:
        """Fail-closed check: only fast-forward when remaining rounds have zero side effects."""
        if not _QUIESCENT_FAST_FORWARD_ENABLED or self.combat is not None:
            return False
        if any(getattr(row, 'burning', None) is not None for row in self.state.authored_objects.values()):
            return False
        for game in frames:
            if (getattr(game._status_tick, '__module__', None) != 'game_status'
                    or getattr(game._status_tick, '__qualname__', None) != 'StatusAbilityMixin._status_tick'
                    or getattr(game._aid_finish_elapsed_round, '__module__', None) != 'game_c5_aid'
                    or getattr(game._tick_concentration, '__module__', None) != 'game'
                    or getattr(game._tick_timed_conditions, '__module__', None) != 'game'
                    or getattr(game._native_death_save, '__module__', None) != 'game_c5_revivify'):
                return False
            for unit in game.units.values():
                if unit.controller == 'scenery':
                    continue
                if not _unit_is_quiescent(unit):
                    return False
        for unit in self.party.values():
            if not _unit_is_quiescent(unit):
                return False
        for receipt in self.receipts.values():
            for unit in (*receipt.units, *receipt.dead_bodies):
                if not _unit_is_quiescent(unit):
                    return False
        return True

    def _fear_turns(self, game):
        from game_c5_fear import active_fear_sources
        for unit in tuple(game.units.values()):
            if unit.controller == 'scenery' or not active_fear_sources(game, unit):
                continue
            self.turn = (game, unit)
            self.consumed_phases = {(id(game), name) for name in
                ('concentration', 'timed_conditions', 'status_start', 'status_end', 'death_save', 'barbarian', 'reaction_start')}
            try:
                game.round_number = self.round_end
                game._start_individual_turn(unit)
                self._drain_fear(game)
                game._end_individual_turn(unit)
            finally:
                self.turn = None
                self.consumed_phases.clear()

    def _drain_fear(self, game):
        from game_playback import PendingMove, PendingCombat
        # Finite real paid movement supplies the bound; no fabricated completion.
        for _ in range(4096):
            if game.pending_decision is not None or game._decision_queue:
                raise ValueError('native_elapsed_actual_optional_decision_consumer_required')
            pending = game._pending
            if pending is None:
                result = game._resume_fear_turn()
                if result != 'queued':
                    return
            elif isinstance(pending, PendingMove):
                game._settle_move()
            elif isinstance(pending, PendingCombat) and pending.resolved:
                game._settle_combat()
            else:
                raise ValueError('native_elapsed_genuine_settled_fear_beat_required')
        raise ValueError('native_elapsed_fear_drain_did_not_complete')

    def finish_interval(self, expected_clock):
        """After services' exact clock debit, capture actual complete natives."""
        if (self.processing or type(expected_clock) is not int
                or self.state.elapsed_rounds != expected_clock or expected_clock < self.clock):
            raise ValueError('native_elapsed_actual_completed_interval_required')
        self.clock = expected_clock
        self._identity()
        if self.combat is not None:
            if (not self.combat_complete or self.interval is not None
                    and expected_clock > self.interval[1]):
                raise ValueError('native_elapsed_actual_completed_combat_debit_required')
            # Burning's genuine service adapter debits one interval at a time.
            # Do not relabel already observed final resources at an intermediate
            # debit; the transaction cannot exit until the whole ledger is paid.
            if self.combat_debited < self.combat_observed:
                return
            self._sync_outcomes()
        fresh = {}
        quiet = None
        if self.current_game is not None:
            from game_botanical_quiet import current_quiet_geometry_owner
            quiet = current_quiet_geometry_owner(self.work, self.program)
        for location, prior in self.receipts.items():
            units = (*prior.units, *prior.dead_bodies)
            alive = tuple(sorted((unit for unit in units if not unit.dead), key=lambda unit: unit.id))
            dead = tuple(sorted((unit for unit in units if unit.dead), key=lambda unit: unit.id))
            inputs = dict(version=prior.version, location=location,
                encounter_id=prior.encounter_id, source_sha256=prior.source_sha256,
                elapsed_rounds=expected_clock, origin=prior.origin,
                units=alive, dead_bodies=dead)
            original = _freeze_factory_graph(inputs)
            rng_state = self.rng.getstate()
            from adventure.botanical_scene_positions import _complete_native_unit
            expected = {**inputs,
                'units': tuple(_complete_native_unit(unit, mode='python') for unit in alive),
                'dead_bodies': tuple(_complete_native_unit(unit, mode='python') for unit in dead)}
            receipt = NativeSceneReceipt(**inputs)
            self._identity()
            # Parsing copies shared projection caches. Compare candidate values
            # here; original identities/aliases are checked independently above
            # and below, and never recovered from this candidate's equality.
            if (not _factory_graph_unchanged(original, inputs) or self.rng.getstate() != rng_state
                    or receipt.model_dump(mode='python') != expected):
                raise ValueError('native_elapsed_unchanged_actual_capture_required')
            encounter = next(row for row in self.program.encounters if row.id == prior.encounter_id)
            validate_native_scene_receipt(receipt, self.program, self.state, location=location,
                encounter_id=prior.encounter_id, geometry=encounter.geometry)
            # Strict parsing above checks the complete snapshot but constructs
            # new Units. Only this actual interval's original owned tuples may
            # retain live custody, as at the genuine arena-start transfer.
            receipt = receipt.model_copy(update={'units': alive, 'dead_bodies': dead})
            validate_native_scene_receipt(receipt, self.program, self.state, location=location,
                encounter_id=prior.encounter_id, geometry=encounter.geometry)
            fresh[location] = receipt
        # Validate every row before changing any durable table reference.
        for location, receipt in fresh.items():
            prior = self.receipts[location]
            self.table[location] = self.receipts[location] = receipt
            if location in self.timer_frames:
                self.timer_frames[location] = replace(self.timer_frames[location], receipt=receipt)
            if self.current_game is not None and self.current_game.botanical_context.location == location:
                quiet.adopt_native_elapsed_capture(prior, receipt)
        self._identity()
        self.timer_frames.clear()
        if self.current_game is not None and self.combat is None:
            # This marker follows the actual Native body phases, receipt
            # capture and exact services clock debit. It is not transport.
            self._completed_quiet_interval = (self.party_simulation, self.interval,
                                               self._quiet_interval_mode)
        self.interval = None
        if self.combat is not None:
            self.combat_action = None
            self.combat_complete = False
            self.combat_observed = self.combat_debited = 0
            self.combat_rounds.clear()


    def _complete_quiet_defeat(self, simulation, endpoint, rounds):
        """Called only after services completes its actual HP/defeat phase.

        This does not select defeat, change HP, consume time or create a Game.
        Its current-owner marker permits retirement of that completed result.
        """
        self._identity()
        from game_botanical_quiet import current_quiet_geometry_owner
        quiet = current_quiet_geometry_owner(self.work, self.program)
        completed = self._completed_quiet_interval
        if (completed is None or completed[0] is not simulation
                or completed[2] != 'explore' or type(completed[1]) is not tuple
                or type(rounds) is not int or rounds <= 0
                or type(endpoint) is not int or completed[1] != (endpoint - rounds, endpoint)
                or endpoint != self.clock
                or self.clock <= self.start_clock or self.processing
                or self.interval is not None or self.timer_frames or self.turn is not None
                or self.round_end is not None or self.combat is not None
                or quiet is None or quiet.game is not simulation
                or simulation is not self.current_game or simulation is not self.work.game
                or self.state.mode != 'defeated' or self.state.active_encounter is not None
                or not self.party or any(u.hp > 0 and not u.dead for u in self.party.values())
                or any(self.records[key].hp != unit.hp for key, unit in self.party.items())
                or simulation._pending is not None or simulation._playback_queue
                or simulation.pending_decision is not None or simulation._decision_queue):
            raise ValueError('native_elapsed_actual_completed_quiet_defeat_required')
        # Original references plus the exact completed phase marker, never a
        # copied Work/body, a parsed receipt or an equivalent outside Game.
        self._quiet_defeat = (quiet, simulation, completed, self.clock,
            tuple(self.party.items()), tuple(self.records.items()), quiet._native,
            tuple((key, unit.hp, unit.dead, self.records[key].hp)
                  for key, unit in self.party.items()))


def require_completed_quiet_defeat(program, work, game, prior):
    """Narrow terminal capture permission on this original live Native owner."""
    owner = _ACTIVE.get()
    if owner is None:
        raise ValueError('native_elapsed_actual_completed_quiet_defeat_required')
    owner._identity()
    from game_botanical_quiet import current_quiet_geometry_owner
    quiet = current_quiet_geometry_owner(work, program)
    proof = owner._quiet_defeat
    if (proof is None or owner.work is not work or owner.program is not program
            or work.state.mode != 'defeated' or work.state.active_encounter is not None
            or proof[0] is not quiet or proof[1] is not game
            or owner.current_game is not game or work.game is not game
            or proof[2] is not owner._completed_quiet_interval
            or proof[3] != owner.clock or owner.clock <= owner.start_clock
            or owner.processing or owner.interval is not None or owner.timer_frames
            or owner.turn is not None or owner.round_end is not None or owner.combat is not None
            or quiet._native is not prior or proof[6] is not prior
            or owner.receipts.get(work.state.location) is not prior
            or prior.elapsed_rounds != owner.clock
            or len(proof[4]) != len(owner.party) or len(proof[5]) != len(owner.records)
            or any(owner.party.get(key) is not unit or game.units.get(key) is not unit
                   for key, unit in proof[4])
            or any(owner.records.get(key) is not record
                   or game.consumable_stock.characters.get(key) is not record
                   for key, record in proof[5])
            or proof[7] != tuple((key, unit.hp, unit.dead, owner.records[key].hp)
                                 for key, unit in owner.party.items())
            or not owner.party or any(u.hp > 0 and not u.dead for u in owner.party.values())
            or game._pending is not None or game._playback_queue
            or game.pending_decision is not None or game._decision_queue):
        raise ValueError('native_elapsed_actual_completed_quiet_defeat_required')
    quiet._identity()


@contextmanager
def native_elapsed_transaction(session, work, *, object_round_finish=None):
    """Root's actual speculative transaction seam; no request sets authority."""
    if _ACTIVE.get() is not None:
        raise ValueError('native_elapsed_nested_owner_refused')
    owner = NativeElapsedOwner(session, work,object_round_finish=object_round_finish)
    token = _ACTIVE.set(owner)
    try:
        # __init__ just pinned self.program; check non-pin invariants on entry
        # and verify the full Program pin on transaction exit.
        owner._identity(source=False)
        yield owner
        if (owner.combat_action is not None or owner.combat_start is not None
                or owner.combat_observed != owner.combat_debited):
            raise ValueError('native_elapsed_unfinished_actual_combat_ledger')
        owner._adopt_source_births()
        owner._identity(source=True)
    finally:
        _ACTIVE.reset(token)


@contextmanager
def native_elapsed_projection(session, source_work, cloned):
    """Read-only projection seam for a committed or publishing Work deep-copy.

    Used by live combat checkpoint digests during `_before_publish(work)` and
    by read-only `combat_state()` projections. Never mutates `source_work` or
    `session._work` and refuses any elapsed-round debit or unfinished combat
    ledger on exit.
    """
    if _ACTIVE.get() is not None:
        raise ValueError('native_elapsed_nested_owner_refused')
    owner = NativeElapsedOwner(
        session,
        cloned,
        _baseline=source_work,
        _projection=_PROJECTION_TOKEN,
    )
    token = _ACTIVE.set(owner)
    try:
        owner._identity(source=False)
        yield owner
        if (owner.combat_action is not None or owner.combat_start is not None
                or owner.combat_observed != 0 or owner.combat_debited != 0
                or owner.clock != source_work.state.elapsed_rounds
                or cloned.state.elapsed_rounds != source_work.state.elapsed_rounds):
            raise ValueError('native_elapsed_unfinished_actual_combat_ledger')
        owner._identity(source=True)
    finally:
        _ACTIVE.reset(token)


@contextmanager
def _resume_object_round_native(session,accepted,staged):
    """Reenter only the exact server-held measured object's retained owners."""
    from adventure.district_object_round import ObjectActionRound
    from game_botanical_quiet import QuietGeometryOwner
    caller=sys._getframe(2)
    consumer=ObjectActionRound.scope.__wrapped__
    if (_ACTIVE.get() is not None or caller.f_code is not consumer.__code__
            or caller.f_globals is not consumer.__globals__
            or caller.f_locals.get('self') is not accepted
            or caller.f_locals.get('session') is not session
            or caller.f_locals.get('staged') is not staged
            or type(accepted) is not ObjectActionRound or type(staged) is not ObjectActionRound
            or accepted is not getattr(session,'_pending_object_round',None)
            or staged is accepted or staged.baseline is not accepted.baseline):
        raise ValueError('native_elapsed_actual_pending_object_round_required')
    accepted.require_baseline(session)
    for round_ in (accepted,staged):
        owner,work,quiet=round_.native,round_.work,round_.quiet
        if (type(owner) is not NativeElapsedOwner or owner.session is not session
                or owner.program is not session.program or owner.work is not work
                or owner.current_game is not work.game or work.game is None
                or type(quiet) is not QuietGeometryOwner or quiet.work is not work
                or quiet.program is not session.program or quiet.session is not session
                or quiet.game is not work.game or quiet._retired
                or owner.clock != accepted.baseline.state.elapsed_rounds
                or work.state.revision != accepted.baseline.state.revision
                or work.state.instance_id != accepted.baseline.state.instance_id
                or work.state.mode != 'explore'
                or owner.processing or owner.interval is not None or owner.timer_frames
                or owner.turn is not None or owner.round_end is not None
                or owner.combat is not None or owner.combat_start is not None
                or owner.combat_action is not None or owner.combat_observed != owner.combat_debited
                or owner._source_births or round_.progress() != accepted.progress_pin):
            raise ValueError('native_elapsed_actual_retained_object_round_required')
    if (staged.work is accepted.work or staged.native is accepted.native
            or staged.quiet is accepted.quiet):
        raise ValueError('native_elapsed_isolated_object_round_required')
    owner=staged.native
    token=_ACTIVE.set(owner)
    try:
        owner._identity()
        yield
        owner._identity()
    finally:
        _ACTIVE.reset(token)


@contextmanager
def _resume_quiet_cast_native(session, accepted, staged):
    """Reenter the real pending cast's owner, retaining its paid dice and HP."""
    from adventure.district_quiet_cast import QuietCastRound

    caller = sys._getframe(2)
    consumer = QuietCastRound.scope.__wrapped__
    if (_ACTIVE.get() is not None or caller.f_code is not consumer.__code__
            or caller.f_globals is not consumer.__globals__
            or caller.f_locals.get('self') is not accepted
            or caller.f_locals.get('session') is not session
            or caller.f_locals.get('staged') is not staged
            or type(accepted) is not QuietCastRound or type(staged) is not QuietCastRound
            or accepted is not getattr(session, '_pending_quiet_cast', None)
            or staged is accepted or staged.baseline is not accepted.baseline):
        raise ValueError('native_elapsed_actual_pending_quiet_cast_required')
    accepted.require_baseline(session)
    for round_ in (accepted, staged):
        owner, work = round_.native, round_.work
        if (type(owner) is not NativeElapsedOwner or owner.session is not session
                or owner.program is not session.program or owner.work is not work
                or owner.current_game is not work.game or work.game is None
                or owner.clock != accepted.baseline.state.elapsed_rounds
                or work.state.revision != accepted.base_revision
                or work.state.instance_id != accepted.baseline.state.instance_id
                or work.state.mode != 'explore'
                or owner.processing or owner.interval is not None or owner.timer_frames
                or owner.turn is not None or owner.round_end is not None
                or owner.combat is not None or owner.combat_start is not None
                or owner.combat_action is not None or owner.combat_observed != owner.combat_debited
                or owner._source_births or round_.progress() != accepted.progress_pin):
            raise ValueError('native_elapsed_actual_retained_quiet_cast_required')
    if staged.work is accepted.work or staged.native is accepted.native:
        raise ValueError('native_elapsed_isolated_quiet_cast_required')
    owner = staged.native
    token = _ACTIVE.set(owner)
    try:
        owner._identity()
        yield
        owner._identity()
    finally:
        _ACTIVE.reset(token)


def require_object_round_retirement(session,accepted,staged,quiet,game):
    """Only the real completed object interval and native combat transfer may retire."""
    from adventure.district_object_round import ObjectActionRound
    from game_botanical_quiet import object_round_finish_geometry_owner,_OWNER
    from adventure.botanical_scene_positions import validate_stored_scene_receipt
    caller=sys._getframe(1)
    consumer=object_round_finish_geometry_owner.__wrapped__
    owner=_ACTIVE.get()
    work=staged.work
    completed=owner._completed_quiet_interval if owner is not None else None
    state=work.state
    base=accepted.baseline.state.elapsed_rounds
    if (caller.f_code is not consumer.__code__ or caller.f_globals is not consumer.__globals__
            or caller.f_locals.get('owner') is not quiet or caller.f_locals.get('game') is not game
            or caller.f_locals.get('accepted') is not accepted or caller.f_locals.get('staged') is not staged
            or type(accepted) is not ObjectActionRound or type(staged) is not ObjectActionRound
            or accepted is not getattr(session,'_pending_object_round',None)
            or owner is not staged.native or owner.session is not session or owner.work is not work
            or _OWNER.get() is not quiet or staged.quiet is not quiet
            or quiet.work is not work or quiet.program is not session.program or quiet.session is not session
            or not quiet._retired or quiet.game is not None or quiet._portable
            or owner.current_game is not None or owner.party_simulation is not None
            or owner.processing or owner.interval is not None or owner.timer_frames
            or owner.clock != base+1 or state.elapsed_rounds != base+1
            or completed is None or completed[0] is not game or completed[1:] != ((base,base+1),'explore')
            or state.mode != 'combat' or type(owner.combat) is not NativeCombatAuthority
            or owner.combat.work is not work or owner.combat.game is not work.game
            or work.game is game or owner.combat_start is not None
            or owner.combat_action is not None or owner.combat_observed != owner.combat_debited):
        raise ValueError('native_elapsed_actual_completed_object_round_retirement_required')
    owner._identity(source=True)
    native=state.native_scene_receipts[state.location]
    spatial=state.scene_positions[state.location]
    if (native is not owner.receipts.get(state.location)
            or spatial is not owner.spatial_receipts.get(state.location)
            or native.elapsed_rounds != owner.clock
            or native.encounter_id != state.active_encounter
            or native.source_sha256 != quiet._native.source_sha256
            or spatial.source_sha256 != owner.combat.source_sha256
            or spatial.geometry_sha256 != quiet.receipt.geometry_sha256):
        raise ValueError('native_elapsed_actual_object_round_retirement_receipts_required')
    encounter=next(row for row in session.program.encounters if row.id==native.encounter_id)
    validate_stored_scene_receipt(spatial,session.program,state,location=state.location,
        encounter_id=encounter.id,geometry=encounter.geometry)


@contextmanager
def _resume_quiet_movement_native(session, capsule):
    """Resume the exact accepted private execution with its already spent RNG."""
    from copy import deepcopy
    from game_botanical_quiet_movement import _Execution, _PendingQuiet, QuietMovementSessionMixin

    caller = sys._getframe(2)  # The context manager's __enter__ is in between.
    consumer = QuietMovementSessionMixin._quiet_move_reconstruct
    if (_ACTIVE.get() is not None or caller.f_code is not consumer.__code__
            or caller.f_globals is not consumer.__globals__
            or caller.f_locals.get('self') is not session
            or caller.f_locals.get('capsule') is not capsule
            or type(capsule) is not _PendingQuiet
            or capsule is not getattr(session, '_pending_quiet_movement', None)
            or capsule.baseline is not session._work):
        raise ValueError('native_elapsed_actual_pending_quiet_movement_required')
    accepted = capsule.execution
    if (type(accepted) is not _Execution or accepted.session is not session
            or accepted.program is not session.program or accepted.work is session._work
            or accepted.state.revision != session._work.state.revision
            or accepted.state.instance_id != session._work.state.instance_id
            or accepted.state.mode != 'explore' or accepted.done or accepted._settlement is not None
            or accepted.request is not capsule.request
            or accepted.transaction_id != capsule.transaction_id
            or accepted.game._playback_epoch != capsule.epoch
            or accepted._accepted_steps is not capsule.steps):
        raise ValueError('native_elapsed_actual_retained_quiet_execution_required')
    def require_quiescent(execution):
        owner = execution.native
        if (type(owner) is not NativeElapsedOwner or owner.session is not session
                or owner.work is not execution.work or owner.current_game is not execution.game
                or owner.processing or owner.interval is not None or owner.timer_frames
                or owner.turn is not None or owner.round_end is not None
                or owner.combat is not None or owner.combat_start is not None
                or owner.combat_action is not None or owner.combat_observed != owner.combat_debited
                or owner._source_births):
            raise ValueError('native_elapsed_actual_quiescent_movement_owner_required')

    require_quiescent(accepted)
    execution = deepcopy(accepted, {id(session): session, id(session.program): session.program,
                                   id(capsule.steps): capsule.steps})
    owner = execution.native
    token = _ACTIVE.set(owner)
    try:
        owner._identity()
        yield execution
        require_quiescent(execution)
        owner._identity()
    finally:
        _ACTIVE.reset(token)


def current_native_elapsed(state, rng):
    owner = _ACTIVE.get()
    if owner is None:
        if any(_native_timed(unit) for receipt in state.native_scene_receipts.values()
               for unit in (*receipt.units, *receipt.dead_bodies)):
            raise ValueError('native_scene_actual_elapsed_condition_consumer_required')
        return None
    owner._identity(source=False)
    if owner.state is not state or owner.rng is not rng:
        raise ValueError('native_elapsed_actual_state_rng_required')
    return owner


def require_native_quiet_binding(work, program, receipt):
    owner = current_native_elapsed(work.state, work.rng)
    if (owner is None or owner.work is not work or owner.program is not program
            or owner.receipts.get(receipt.location) is not receipt):
        raise ValueError('native_scene_actual_elapsed_condition_consumer_required')
    return owner


def _game_owner(game):
    owner = _ACTIVE.get()
    if owner is None or not owner.owns_game(game):
        return None
    owner._identity(source=False)
    if game.rng is not owner.rng:
        raise ValueError('native_elapsed_game_rng_identity_required')
    return owner


def source_unit(game, key):
    local = game.units.get(key)
    owner = _game_owner(game)
    actual = owner.units().get(key) if owner is not None else None
    if local is not None and actual is not None and local is not actual:
        raise ValueError('native_elapsed_copied_source_unit_refused')
    return actual if actual is not None else local


def source_units(game):
    owner = _game_owner(game)
    return tuple(owner.units().values()) if owner is not None else tuple(game.units.values())


def source_location(game, source):
    owner = _game_owner(game)
    if owner is None:
        return game.botanical_context.location if game.botanical_context is not None else None
    if source is None or owner.units().get(source.id) is not source:
        raise ValueError('native_elapsed_actual_source_identity_required')
    if source.id in owner.party:
        return owner.state.location
    return next(location for location, receipt in owner.receipts.items()
                if any(source is unit for unit in (*receipt.units, *receipt.dead_bodies)))


def foreign_source_visible(game, observer, source):
    """None means use ordinary sight; False proves genuine different rooms."""
    owner = _game_owner(game)
    if owner is None or game.botanical_context is None:
        return None
    if game.units.get(observer.id) is not observer:
        raise ValueError('native_elapsed_actual_sight_observer_required')
    if source_location(game, source) == game.botanical_context.location:
        return None
    if game.units.get(source.id) is not None:
        raise ValueError('native_elapsed_foreign_source_cannot_be_local_body')
    return False


def fear_retreat_anchor(game, source):
    owner = _game_owner(game)
    if owner is None or game.botanical_context is None:
        return None
    if source_location(game, source) == game.botanical_context.location:
        return None
    location = game.botanical_context.location
    receipt = owner.state.scene_positions.get(location)
    if type(receipt) is not ScenePositionReceipt or source.id not in owner.party:
        raise ValueError('native_elapsed_genuine_last_in_room_fear_anchor_required')
    validate_stored_scene_receipt(receipt, owner.program, owner.state, location=location,
        encounter_id=game.arena_encounter_id, geometry=game.botanical_context.geometry)
    row = next((row for row in receipt.heroes if row.hero_id == source.id), None)
    if row is None:
        raise ValueError('native_elapsed_genuine_last_in_room_fear_anchor_required')
    _, source_pin = source_fingerprints(owner.program, owner.state, location=location,
        encounter_id=game.arena_encounter_id, geometry=game.botanical_context.geometry, current=False)
    return FearRetreatAnchor(source.id, location, game.arena_encounter_id, source_pin, receipt,
        row.x, row.y, row.absolute_feet, source.footprint_w, source.footprint_h, 5)


def native_phase_consumed(game, phase, unit_id=None):
    owner = _game_owner(game)
    return bool(owner is not None and owner.turn is not None and owner.turn[0] is game
                and (unit_id is None or unit_id == owner.turn[1].id)
                and (id(game), phase) in owner.consumed_phases)


def native_elapsed_queue(game):
    """Return handled; genuine beats retire without starting another combat turn."""
    owner = _game_owner(game)
    if owner is None or owner.turn is None or owner.turn[0] is not game:
        return False
    if game.pending_decision is not None or game._decision_queue:
        raise ValueError('native_elapsed_actual_optional_decision_consumer_required')
    if game._playback_queue:
        game._pending = game._playback_queue.pop(0)
        game._activate_pending()
    else:
        game._pending = None
    return True


def native_fear_turn_active(game):
    owner = _game_owner(game)
    return bool(owner is not None and owner.turn is not None and owner.turn[0] is game)


def prepare_native_combat_start(session, work, encounter_id):
    owner = current_native_elapsed(work.state, work.rng)
    if owner is None or owner.session is not session or owner.work is not work:
        raise ValueError('native_elapsed_actual_encounter_start_transaction_required')
    owner.prepare_combat_start(encounter_id)


def actual_native_combat_transfer(program, work, receipt):
    """A pure read of an already proven transfer; no caller manufactures it."""
    owner = _ACTIVE.get()
    if owner is None or owner.combat_start is None:
        return None
    owner._identity()
    transfer = owner.combat_start
    if (transfer.work is not work or transfer.program is not program
            or transfer.state is not work.state or transfer.rng is not work.rng
            or transfer.receipt is not receipt or work.game is not None
            or work.state.mode != 'combat' or work.state.active_encounter != transfer.encounter_id
            or owner.receipts.get(receipt.location) is not receipt):
        raise ValueError('native_elapsed_actual_same_room_combat_transfer_required')
    return transfer.copies


def bind_native_combat_resources(program, work, game, *, starting=False):
    owner = current_native_elapsed(work.state, work.rng)
    if owner is None or owner.program is not program or owner.work is not work:
        raise ValueError('native_elapsed_actual_combat_transaction_required')
    owner.bind_combat(game, starting=starting)


def observe_native_combat_action(game):
    owner = _game_owner(game)
    if owner is None:
        raise ValueError('native_elapsed_actual_combat_resource_custody_required')
    owner.begin_combat_action(game)


def native_combat_round_wrap(game):
    owner = _game_owner(game)
    if owner is None or owner.combat is None:
        return False
    owner.combat_wrap(game)
    return True


def complete_native_combat_action(game, rounds):
    owner = _game_owner(game)
    if owner is None:
        raise ValueError('native_elapsed_actual_combat_resource_custody_required')
    owner.complete_combat_action(game, rounds)


def consume_native_combat_interval(state, rng, rounds):
    owner = current_native_elapsed(state, rng)
    if owner is None or owner.combat is None:
        refuse_native_combat_interval(state, rng, rounds)
        return None
    return owner.combat_debit(rounds)


def adopt_native_checkpoint_restore(session, work, checkpoint):
    """Only the real recovery consumer may replace the whole speculative graph."""
    owner = _ACTIVE.get()
    if owner is None:
        return
    if (owner.session is not session or owner.work is not work
            or checkpoint is not owner.checkpoint or checkpoint is None
            or work.game is not None or work.checkpoint is not None
            or work.state.mode != 'explore' or work.state.instance_id != owner.state.instance_id
            or work.rng is not owner.rng or work.rng.getstate() != checkpoint[1]
            or work.state.model_dump(mode='python') != checkpoint[0].model_dump(mode='python')
            or owner.combat_action is not None or owner.processing):
        raise ValueError('native_elapsed_actual_checkpoint_graph_transition_required')
    validate_native_scene_table(owner.program, work.state)
    owner.state, owner.table = work.state, work.state.native_scene_receipts
    owner.receipts = dict(owner.table)
    owner.spatial_table, owner.spatial_receipts = work.state.scene_positions, dict(work.state.scene_positions)
    owner.party, owner.records = work.state.party.units, work.state.party.records
    owner._round_party = dict(owner.party)
    owner._round_records = dict(owner.records)
    owner._round_natives = {key: (*row.units, *row.dead_bodies) for key, row in owner.receipts.items()}
    owner.clock = work.state.elapsed_rounds
    owner._reaction_started.clear()  # Existing canonical checkpoint rewind only.
    owner.combat = owner.combat_start = None
    owner.current_game = owner.party_simulation = None
    owner.timer_frames.clear()
    owner.interval = None
    owner._preflight_sources()
    owner._identity()


def rebind_native_combat_after_revival_restore(game, receipt):
    """Adopt only the existing admitted same-clock combat replay, once."""
    owner = _ACTIVE.get()
    if owner is None or owner.combat is None or owner.combat.game is not game:
        return
    from game_c5_revivify_inventory_delta import _active, RevivalReplayBaseline, _baseline_value_pin
    binding = _active.get()
    if (binding is None or binding.quiet or binding.game is not game
            or binding.work is not owner.work or binding.program is not owner.program
            or binding.state is not owner.state or binding.rng is not owner.rng
            or getattr(binding.work, '_revival_restore_receipt', None) is not receipt
            or type(receipt) is not RevivalReplayBaseline or receipt.quiet_scene_source is not None
            or receipt.value_pin != _baseline_value_pin(receipt.state,
                receipt.acknowledgements, receipt.rng_state, receipt.quiet_scene_source)
            or binding.rng.getstate() != receipt.rng_state or game.rng is not binding.rng
            or receipt.state.elapsed_rounds != owner.clock or owner.state.elapsed_rounds != owner.clock
            or owner.processing or owner.turn is not None or owner.round_end is not None
            or owner.combat_complete or owner.combat_debited
            or owner.combat_action is None or game.round_number != owner.combat_action[0]):
        raise ValueError('native_elapsed_actual_same_interval_combat_replay_required')
    if (type(owner.combat_observed) is not int or owner.combat_observed < 0
            or (owner.combat_observed == 0
                and (owner.interval is not None or owner.combat_rounds or owner.timer_frames))):
        raise ValueError('native_elapsed_actual_same_interval_combat_replay_required')
    if owner.combat_observed:
        base_round = max(1, owner.combat_action[0])
        expected_rounds = [base_round + step + 1 for step in range(owner.combat_observed)]
        if (owner.combat_rounds != expected_rounds
                or owner.interval != (owner.clock, owner.clock + owner.combat_observed)):
            raise ValueError('native_elapsed_actual_same_interval_combat_replay_required')
        # A speculative @optional_checks rollback (e.g. AwaitCheck or exception
        # after an initiative round wrap) already restored State and RNG to the
        # pre-wrap baseline; unwind only this action's uncommitted wrap ledger.
        owner.combat_observed = 0
        owner.combat_rounds.clear()
        owner.interval = None
        owner.timer_frames.clear()
        owner._reaction_started = {
            row for row in owner._reaction_started if row[0] <= owner.clock
        }
    owner.table, owner.receipts = owner.state.native_scene_receipts, dict(owner.state.native_scene_receipts)
    owner.spatial_table, owner.spatial_receipts = owner.state.scene_positions, dict(owner.state.scene_positions)
    owner.party, owner.records = owner.state.party.units, owner.state.party.records
    owner._round_party = dict(owner.party)
    owner._round_records = dict(owner.records)
    owner._round_natives = {key: (*row.units, *row.dead_bodies) for key, row in owner.receipts.items()}
    native = owner.receipts.get(owner.state.location)
    if native is not None:
        actual = tuple(game.units[unit.id] for unit in (*native.units,*native.dead_bodies))
        owner.table[native.location] = owner.receipts[native.location] = native.model_copy(update={
            'units': tuple(unit for unit in actual if not unit.dead),
            'dead_bodies': tuple(unit for unit in actual if unit.dead)})
    owner._round_natives = {key: (*row.units, *row.dead_bodies) for key, row in owner.receipts.items()}
    owner.combat = None
    if native is not None:
        from game_botanical_scene_runtime import bind_scene_runtime
        bind_scene_runtime(game, owner.program, owner.work)
    owner.bind_combat(game)


def native_source_clock_membership(game, key):
    """Resource membership only, including dead foreign sources; never LOS."""
    owner = _game_owner(game)
    source = source_unit(game, key)
    if source is None:
        return 'unknown'
    if owner is None or game.units.get(key) is source:
        return 'local'
    return 'foreign'


def tick_actual_status_source_clock(game, side, *, end=False, unit_id=None):
    """Global recipients, exact local source participants; no remote body turn.

    Concentration p179, Cunning Strike: Poison and spell durations,
    rules/SRD_CC_v5.2.pdf. Local saves, Web, target clocks and damage remain
    exclusively in the original status tick body.
    """
    if native_phase_consumed(game, 'status_end' if end else 'status_start', unit_id):
        return
    from srd.status import remove_status, sync_status
    expired_light = False
    participants = {unit.id for unit in game.units.values()
                    if unit.controller == side and (unit_id is None or unit.id == unit_id)}
    for target in source_units(game):
        for effect in list(target.status_sources):
            spell = effect['spell']
            key = effect['source']
            # Unknown legacy sources keep the ordinary local side fallback.
            matches = key in participants or (unit_id is None and effect['side'] == side
                and source_unit(game, key) is None and game.units.get(target.id) is target)
            if (not matches or spell in {'zero_hp', 'grapple', 'monster_web', 'continual_flame',
                                         'gentle_repose', 'arcanists_magic_aura'}
                    or effect.get('permanent')):
                continue
            if spell == 'cunning_strike_poison':
                if not end:
                    game._tick_c5_poison_source(target, effect, side, end=False, unit_id=key)
                continue
            if 'target_turn_starts' in effect or 'target_turn_ends' in effect:
                continue
            if spell in {'color_spray', 'chill_touch', 'ray_of_sickness', 'starry_wisp'}:
                if end:
                    effect['ends_left'] -= 1
                    if effect['ends_left'] <= 0:
                        remove_status(target, spell=spell, source=key)
                        expired_light |= spell == 'starry_wisp'
            elif (not end and not effect.get('concentration') and not (
                    spell == 'animal_friendship' and (source_unit(game, key) is None
                        or source_unit(game, key).dead))):
                effect['rounds'] -= 1
                if effect['rounds'] <= 0:
                    remove_status(target, spell=spell, source=key)
                    if spell == 'charm_person':
                        from srd.abilities import get_ability
                        game._push_log('spell', actor=target.name,
                            text=f'Charm Person ends; {target.name} knows it was Charmed.')
        sync_status(target)
    if expired_light:
        refresh_source_projections(game)


def adopt_native_combat_aftermath(program, work, game, spatial, native):
    """Adopt only the canonical settled capture before combat mode retirement."""
    owner = _ACTIVE.get()
    if owner is None:
        return
    frame = owner.combat
    from adventure.district_combat import resolved
    from adventure.resources import durable_copy
    if frame is not None and frame.source_sha256 is not None:
        from game_botanical_scene_runtime import _owner
        binding = _owner(game, program, work.state)
        if binding.work is not work:
            raise ValueError('native_elapsed_actual_settled_combat_graph_transition_required')
    if (frame is None or frame.game is not game or frame.work is not work
            or frame.program is not program or frame.state is not work.state
            or frame.rng is not work.rng or work.game is not game or work.state.mode != 'combat'
            or not resolved(game) or owner.combat_action is not None
            or owner.combat_observed != owner.combat_debited
            or owner.table is not work.state.native_scene_receipts
            or set(work.state.party.units) != set(frame.portable)
            or any(work.state.party.units[key] is game.units[key]
                   or work.state.party.units[key].model_dump(mode='python') !=
                      durable_copy(game.units[key]).model_dump(mode='python') for key in frame.portable)):
        raise ValueError('native_elapsed_actual_settled_combat_graph_transition_required')
    if frame.source_sha256 is not None:
        if (type(native) is not NativeSceneReceipt or type(spatial) is not ScenePositionReceipt
                or owner.table.get(native.location) is not native
                or work.state.scene_positions.get(spatial.location) is not spatial
                or native.location != frame.location or native.encounter_id != frame.encounter_id
                or native.elapsed_rounds != owner.clock):
            raise ValueError('native_elapsed_actual_settled_combat_capture_required')
        encounter = next(row for row in program.encounters if row.id == native.encounter_id)
        validate_native_scene_receipt(native, program, work.state, location=native.location,
            encounter_id=native.encounter_id, geometry=encounter.geometry)
        owner.receipts[native.location] = native
        if work.state.scene_positions is not owner.spatial_table:
            raise ValueError('native_elapsed_actual_settled_combat_capture_required')
        owner.spatial_receipts[spatial.location] = spatial
    elif spatial is not None or native is not None:
        raise ValueError('native_elapsed_foreign_capture_cannot_grant_combat_geometry')
    owner.combat = None
    owner.party, owner.records = work.state.party.units, work.state.party.records
    owner._round_party = dict(owner.party)
    owner._round_records = dict(owner.records)
    owner._round_natives = {key: (*row.units, *row.dead_bodies) for key, row in owner.receipts.items()}
    owner.party_simulation = owner.current_game = None
    owner._identity()


def refuse_native_combat_interval(state, rng, rounds):
    """No quiet transaction can certify the active arena's separate custody."""
    if type(rounds) is not int or rounds < 0:
        raise ValueError('native_elapsed_actual_combat_interval_required')
    if rounds and any(_native_timed(unit) for location, receipt in state.native_scene_receipts.items()
                      if location != state.location
                      for unit in (*receipt.units, *receipt.dead_bodies)):
        raise ValueError('native_elapsed_actual_combat_custody_clock_consumer_required')


def rebind_native_after_quiet_replay(quiet, pending, receipt, spatial, portable):
    """Canonical replay admission proves this exact new graph before reattachment."""
    owner = _ACTIVE.get()
    if owner is None:
        return
    from game_c5_revivify_quiet_scene import validate_quiet_replay_attachment
    validate_quiet_replay_attachment(quiet, pending, receipt, spatial, portable)
    if (owner.processing or owner.turn is not None or owner.current_game is not quiet.game
            or owner.work is not quiet.work or owner.program is not quiet.program
            or spatial.get('rng') is not owner.work.rng
            or any(spatial['units'].get(key) is not unit
                   for key, unit in owner.work.state.party.units.items())):
        raise ValueError('native_elapsed_canonical_quiet_replay_graph_required')
    owner.state, owner.rng = owner.work.state, owner.work.rng
    owner.table = owner.state.native_scene_receipts
    owner.receipts = dict(owner.table)
    owner.spatial_table, owner.spatial_receipts = owner.state.scene_positions, dict(owner.state.scene_positions)
    owner.party, owner.records = owner.state.party.units, owner.state.party.records
    owner._round_party = dict(owner.party)
    owner._round_records = dict(owner.records)
    owner._round_natives = {key: (*row.units, *row.dead_bodies) for key, row in owner.receipts.items()}
    owner.clock = owner.state.elapsed_rounds
    owner.party_simulation = owner.current_game
    owner.timer_frames.clear()
    owner.interval = None
    validate_native_scene_table(owner.program, owner.state)
    owner._preflight_sources()
    owner._identity()


def require_native_timer(game, object_owner=None):
    """Prove the independently typed detached authority, never a caller flag."""
    owner = _game_owner(game)
    if owner is None:
        return None
    frame = next((row for row in owner.timer_frames.values() if row.game is game), None)
    if frame is None:
        return None
    if (type(frame) is not NativeTimerAuthority or owner.interval is None
            or owner.interval != (frame.interval_start, frame.interval_end)
            or game.botanical_context.location != frame.location
            or game.botanical_context.encounter_id != frame.encounter_id
            or frame.receipt is not owner.state.native_scene_receipts.get(frame.location)
            or any(unit.controller == 'player' for unit in game.units.values())
            or object_owner is not None and (object_owner.program is not owner.program
                                            or object_owner.state is not owner.state)):
        raise ValueError('native_elapsed_actual_detached_timer_authority_required')
    return frame


def native_timer_location(game, state):
    frame = require_native_timer(game)
    if frame is not None:
        if frame.state is not state:
            raise ValueError('native_elapsed_actual_detached_state_required')
        return frame.location
    return state.location


def _bind_detached_geometry(game, frame):
    from game_authored_object_attack import _ObjectOwner
    from game_authored_object_measured import MeasuredObjectPlacement, bind_measured_authored_objects
    _, _, declarations = _source(frame.program, frame.state, frame.location,
        frame.encounter_id, game.botanical_context.geometry, current=False)
    placements = {row.object: MeasuredObjectPlacement(object_id=row.object,
        location_id=row.location, encounter_id=row.encounter,
        position=(row.position.x, row.position.y), **{key: getattr(row, key) for key in
            ('footprint_w', 'footprint_h', 'support_feet', 'foot_feet', 'body_feet',
             'solid', 'cover_degree', 'target_sample_offset_feet')}) for row in declarations}
    game._authored_object_owner = _ObjectOwner(frame.program, frame.state, placements)
    bind_measured_authored_objects(game, frame.program, frame.state, placements)
    # Source-born monster webs are attached to actual party bodies. Departure
    # from a live web still requires the existing actual escape/settlement. A
    # detached frame cannot supply the absent body required by this consumer.
    if any(row.hp and row.encounter == frame.encounter_id
           for row in frame.state.monster_webs.values()):
        raise ValueError('native_elapsed_absent_native_web_contact_consumer_required')
    game.bind_monster_web_state(frame.program, frame.state)
    game._refresh_area_projection()


def validate_native_elapsed_capture(quiet, prior, receipt):
    owner = _ACTIVE.get()
    if (owner is None or quiet.work is not owner.work or quiet.program is not owner.program
            or quiet.game is not owner.current_game or quiet._native is not prior
            or owner.receipts.get(receipt.location) is not receipt
            or owner.table.get(receipt.location) is not receipt
            or receipt.elapsed_rounds != owner.clock
            or {unit.id for unit in (*prior.units, *prior.dead_bodies)} !=
               {unit.id for unit in (*receipt.units, *receipt.dead_bodies)}
            or any(quiet.game.units.get(unit.id) is not unit
                   for unit in (*receipt.units, *receipt.dead_bodies))):
        raise ValueError('native_elapsed_exact_quiet_capture_transition_required')
    owner._identity()


def release_native_current(quiet, spatial, receipt):
    """Retire the real current frame after its strict complete-source captures."""
    owner = _ACTIVE.get()
    if owner is None:
        return
    owner._identity()
    if (quiet.work is not owner.work or quiet.program is not owner.program
            or quiet.game is not owner.current_game
            or owner.receipts.get(receipt.location) is not quiet._native
            or spatial.location != receipt.location
            or spatial.encounter_id != receipt.encounter_id
            or receipt.elapsed_rounds != owner.clock):
        raise ValueError('native_elapsed_exact_current_retirement_required')
    from adventure.botanical_scene_positions import _complete_native_unit
    actual = {unit.id: unit for unit in quiet.game.units.values() if unit.controller == 'ai'}
    if (set(actual) != {unit.id for unit in (*receipt.units, *receipt.dead_bodies)}
            or any(_complete_native_unit(actual[unit.id], mode='python') !=
                   _complete_native_unit(unit, mode='python')
                   for unit in (*receipt.units, *receipt.dead_bodies))):
        raise ValueError('native_elapsed_actual_complete_retirement_required')
    owner.table[receipt.location] = owner.receipts[receipt.location] = receipt
    owner._round_natives[receipt.location] = (*receipt.units, *receipt.dead_bodies)
    owner.spatial_table[spatial.location] = owner.spatial_receipts[spatial.location] = spatial
    owner.current_game = owner.party_simulation = None
    owner.timer_frames.clear()
    owner.interval = None
    owner._identity()


def refresh_source_projections(game):
    """Reproject each actual room after one global source cleanup."""
    owner = _game_owner(game)
    games = ([game] if owner is None else [row for row in
        (owner.current_game, owner.party_simulation,
         owner.combat.game if owner.combat is not None else None,
         *(frame.game for frame in owner.timer_frames.values())) if row is not None])
    seen = set()
    for actual in games:
        if id(actual) not in seen:
            seen.add(id(actual))
            actual._refresh_area_projection()


def register_source_area(game, area):
    """Root's real measured cast seam supplies immutable area origin evidence."""
    if game.botanical_context is None:
        return
    owner = _game_owner(game)
    if (getattr(game, '_botanical_scene_owner', None) is None
            and (owner is None or not any(scene.location == game.botanical_context.location
                                        for scene in owner.program.measured_scenes))):
        return  # Historical arenas use their own local area geometry.
    from game_botanical_scene_runtime import _owner
    from models import MeasuredAreaOrigin
    binding = _owner(game)
    if game.units.get(area.source_id) is None or area not in game.units[area.source_id].area_effects:
        raise ValueError('native_elapsed_actual_cast_area_required')
    _, digest = source_fingerprints(binding.program, binding.work.state,
        location=binding.location, encounter_id=binding.encounter_id,
        geometry=game.botanical_context.geometry)
    area.measured_source_origin = MeasuredAreaOrigin(location=binding.location,
        encounter_id=binding.encounter_id, source_sha256=digest)


def local_source_areas(game):
    """Actual source/area pairs only; global identities never become bodies."""
    owner = _game_owner(game)
    if owner is None:
        return tuple((source, area) for source in game.units.values() for area in source.area_effects)
    from models import MeasuredAreaOrigin
    context = game.botanical_context
    rows = []
    for source in owner.units().values():
        for area in source.area_effects:
            if area.source_id != source.id:
                raise ValueError('native_elapsed_actual_area_source_required')
            origin = area.measured_source_origin
            if origin is None:
                # Local historical/flat maps retain their released behavior.
                # A detached consumer cannot guess where a foreign area belongs.
                if require_native_timer(game) is not None or game.units.get(source.id) is not source:
                    raise ValueError('native_elapsed_persisted_measured_area_origin_required')
                rows.append((source, area))
                continue
            from adventure.botanical_scene_declarations import _extra_model_storage
            if (type(origin) is not MeasuredAreaOrigin or _extra_model_storage(origin)
                    or set(origin.__dict__) != set(MeasuredAreaOrigin.model_fields)):
                raise ValueError('native_elapsed_typed_measured_area_origin_required')
            MeasuredAreaOrigin.model_validate(origin.model_dump())
            encounter = next((row for row in owner.program.encounters if row.id == origin.encounter_id), None)
            if encounter is None:
                raise ValueError('native_elapsed_actual_area_origin_encounter_required')
            _, digest = source_fingerprints(owner.program, owner.state,
                location=origin.location, encounter_id=origin.encounter_id,
                geometry=encounter.geometry, current=False)
            if digest != origin.source_sha256:
                raise ValueError('native_elapsed_changed_area_origin_source')
            if context is not None and (origin.location, origin.encounter_id) == (context.location, context.encounter_id):
                rows.append((source, area))
    return tuple(rows)


def actual_current_source_areas(game):
    """Qualified reader for current Source area identities, without source bodies."""
    owner = _game_owner(game)
    from game_botanical_scene_runtime import _owner
    binding = _owner(game)
    if (owner is None or binding.work is not owner.work or binding.program is not owner.program
            or game is not owner.work.game or game.botanical_context.location != owner.state.location
            or game is not owner.current_game and (owner.combat is None or game is not owner.combat.game)):
        raise ValueError('native_elapsed_actual_current_source_area_registry_required')
    return local_source_areas(game)


def refuse_unjoined_foreign_fog_forecast(game):
    """Temporary exact consumer refusal until Support adopts the registry API."""
    if _game_owner(game) is None:
        return
    for source, area in actual_current_source_areas(game):
        if area.ability_id == 'fog_cloud' and game.units.get(source.id) is not source:
            raise ValueError('native_elapsed_actual_foreign_fog_sight_registry_consumer_required')


def historical_fear_distance(game, actor, cell, source):
    """Scalar distance to genuine last committed presence, never a caster body."""
    anchor = fear_retreat_anchor(game, source)
    if anchor is None:
        return None
    timer = require_native_timer(game)
    if timer is not None:
        endpoint = _detached_ground_forecast(game, actor, cell, timer)
    else:
        try:
            from game_botanical_support_actions import actual_ground_forecast_body
        except ImportError as error:
            raise ValueError('native_elapsed_actual_supported_fear_forecast_consumer_required') from error
        endpoint = actual_ground_forecast_body(game, actor, cell)
        if endpoint is None:
            raise ValueError('native_elapsed_actual_supported_fear_forecast_consumer_required')
    horizontal = min(max(abs(x-sx), abs(y-sy)) * 5
        for x in range(endpoint.x, endpoint.x + endpoint.width)
        for y in range(endpoint.y, endpoint.y + endpoint.height)
        for sx in range(anchor.x, anchor.x + anchor.width)
        for sy in range(anchor.y, anchor.y + anchor.height))
    return max(horizontal, abs(endpoint.foot_feet-anchor.absolute_feet))


def _detached_ground_forecast(game, actor, cell, timer):
    """Validate a native endpoint under its separate actual Source timer owner."""
    from adventure.botanical_flight import FlightBody, _support
    from adventure.botanical_runtime_bodies import runtime_body_facts
    from adventure.botanical_navigation import navigation_frame, _legal_origin
    if (require_native_timer(game) is not timer or game.units.get(actor.id) is not actor
            or actor.controller != 'ai' or actor.movement_mode != 'ground'
            or type(cell) is not tuple or len(cell) != 2
            or any(type(value) is not int for value in cell)):
        raise ValueError('native_elapsed_actual_detached_ground_actor_required')
    context, body, _ = runtime_body_facts(game, actor)
    if type(body) is not FlightBody or body.foot_feet != _support(context,body,body.x,body.y):
        # Existing native receipts admit terrain-supported ground bodies only.
        # A future native object-top owner must supply its actual endpoint seam.
        raise ValueError('native_elapsed_actual_supported_fear_forecast_consumer_required')
    frame = navigation_frame(game,actor)
    if not _legal_origin(frame,cell,standing=False):
        raise ValueError('native_elapsed_actual_legal_fear_endpoint_required')
    if cell == (body.x,body.y):
        return body
    endpoint = replace(body,x=cell[0],y=cell[1],foot_feet=_support(context,body,*cell))
    if context.ceiling_feet is not None and endpoint.foot_feet+endpoint.body_feet>context.ceiling_feet:
        raise ValueError('native_elapsed_actual_full_fear_endpoint_body_required')
    return endpoint


def detached_native_fear_known_risks(game, actor, before, after):
    """Prove only absence of the existing OA/Web known-risk categories.

    This is not a zero-hazard claim or a sight forecast. Hostile observers and
    local spell-Web zones still require their genuine detached risk consumer.
    Current scenes continue through their independently owned risk adapter.
    """
    timer = require_native_timer(game)
    if timer is None:
        return None
    _detached_ground_forecast(game,actor,before,timer)
    _detached_ground_forecast(game,actor,after,timer)
    from srd.opportunity import can_make_opportunity
    for observer in game.units.values():
        if (observer is not actor and observer.controller != actor.controller
                and can_make_opportunity(observer)):
            raise ValueError('native_elapsed_actual_detached_fear_risk_consumer_required')
    expected = tuple((source,area) for source,area in local_source_areas(game)
                     if area.ability_id=='web')
    actual = tuple(game._web_areas())
    if (len(actual) != len(expected) or any(source is not actual_source or area is not actual_area
            for (source,area),(actual_source,actual_area) in zip(expected,actual,strict=True))):
        raise ValueError('native_elapsed_actual_local_web_registry_consumer_required')
    if any(area.tiles for _,area in actual):
        raise ValueError('native_elapsed_actual_detached_fear_risk_consumer_required')
    return frozenset()


def propose_legacy_area_origin_migration(payload):
    """Pure complete-record proposal for Root's explicit schema-eight successor.

    This changes no version, marker, digest or stored bytes and grants no timer
    authority. Root must call it from the actual reviewed 8-to-9 admission and
    separately from the named/manual digest owner. Arbitrary payload crawling
    and live Work migration are deliberately unsupported.
    """
    from copy import deepcopy
    if (type(payload) is not dict or type(payload.get('schema_version')) is not int
            or payload['schema_version'] != 8 or payload.get('format') != 'district-campaign'
            or type(payload.get('snapshot')) is not dict):
        raise ValueError('native_elapsed_explicit_complete_schema8_record_required')
    result = deepcopy(payload)
    old_fields = {'id','ability_id','source_id','origin','tiles','slot_level','triggered','burning_tiles'}

    for key in ('snapshot','precombat'):
        snapshot = result.get(key)
        if snapshot is None and key=='precombat':
            continue
        if type(snapshot) is not dict or type(snapshot.get('state')) is not dict:
            raise ValueError('native_elapsed_complete_historical_snapshot_required')
        for area in _serialized_area_rows(snapshot['state']):
            # C2 on the parallel branch already persisted area metadata under v8.
            if set(area) - {'meta'} not in (old_fields, old_fields | {'measured_source_origin'}):
                raise ValueError('native_elapsed_complete_historical_area_required')
            if 'measured_source_origin' not in area:
                area['measured_source_origin'] = None
    return result


def _serialized_unit_rows(state, *, json_mode=True):
    """Only the declared complete party and retained native Units."""
    if type(state) is not dict:
        raise ValueError('native_elapsed_complete_historical_snapshot_required')
    party, table = state.get('party'), state.get('native_scene_receipts')
    if (type(party) is not dict or type(party.get('units')) is not dict or type(table) is not dict):
        raise ValueError('native_elapsed_complete_historical_source_tables_required')

    for unit in party['units'].values():
        if type(unit) is not dict:
            raise ValueError('native_elapsed_complete_historical_unit_required')
        yield unit
    native_sequences = (list,) if json_mode else (list,tuple)
    for receipt in table.values():
        if type(receipt) is not dict or any(type(receipt.get(key)) not in native_sequences for key in ('units','dead_bodies')):
            raise ValueError('native_elapsed_complete_historical_native_rows_required')
        for unit in (*receipt['units'],*receipt['dead_bodies']):
            if type(unit) is not dict:
                raise ValueError('native_elapsed_complete_historical_unit_required')
            yield unit


def _serialized_area_rows(state, *, json_mode=True):
    """Only the declared complete Unit owners, including represented backups."""
    def rows(unit, source_id=None):
        if type(unit) is not dict or type(unit.get('area_effects')) is not list:
            raise ValueError('native_elapsed_complete_historical_unit_areas_required')
        actual_id = unit.get('id',source_id)
        if type(actual_id) is not str or not actual_id:
            raise ValueError('native_elapsed_complete_historical_unit_identity_required')
        for area in unit['area_effects']:
            if type(area) is not dict or area.get('source_id') != actual_id:
                raise ValueError('native_elapsed_complete_historical_area_required')
            yield area
        backup = unit.get('wild_shape_backup')
        if backup is not None:
            if type(backup) is not dict:
                raise ValueError('native_elapsed_complete_historical_form_backup_required')
            if 'area_effects' in backup:
                yield from rows(backup,actual_id)

    for unit in _serialized_unit_rows(state, json_mode=json_mode):
        yield from rows(unit)


def validate_complete_area_origin_shape(state, *, json_mode=True):
    """Root's current-snapshot hook also closes untyped represented backups."""
    import json
    from models import AreaEffect
    for area in _serialized_area_rows(state,json_mode=json_mode):
        parsed = (AreaEffect.model_validate_json(json.dumps(area,allow_nan=False),strict=True)
                  if json_mode else AreaEffect.model_validate(area,strict=True))
        if set(area) != set(parsed.model_dump(mode='json')):
            raise ValueError('incomplete_campaign_snapshot')


def validate_snapshot_area_origins(program, state):
    """Validation at Root's actual supplied Program/State load boundary only.

    Non-null receipts must match original measured Source declarations. Legacy
    None remains unknown. Serialization traversal grants no Unit, Work, timer,
    body, cast or resource permission; no scene or owner is bound here.
    """
    from models import MeasuredAreaOrigin
    native_rooms={unit.id:(receipt.location,receipt.encounter_id)
        for receipt in state.native_scene_receipts.values()
        for unit in (*receipt.units,*receipt.dead_bodies)}
    encounters={row.id:row for row in program.encounters}
    for area in _serialized_area_rows(state.model_dump(mode='python'),json_mode=False):
        raw=area.get('measured_source_origin')
        if raw is None:
            continue
        origin=MeasuredAreaOrigin.model_validate(raw,strict=True)
        encounter=encounters.get(origin.encounter_id)
        if encounter is None:
            raise ValueError('native_elapsed_persisted_area_origin_encounter_required')
        room=native_rooms.get(area['source_id'])
        if room is not None and room!=(origin.location,origin.encounter_id):
            raise ValueError('native_elapsed_persisted_native_area_origin_room_required')
        _,digest=source_fingerprints(program,state,location=origin.location,
            encounter_id=origin.encounter_id,geometry=encounter.geometry,current=False)
        if digest!=origin.source_sha256:
            raise ValueError('native_elapsed_persisted_area_origin_source_required')


def historical_c2_save_shape(state, *, unit_latch=False, omit_empty_area_meta=False):
    """Reproduce historical C2 serialization with all recorded values retained."""
    from copy import deepcopy

    result = deepcopy(state)
    if unit_latch:
        key = 'last_weapon_hit_critical'
        for unit in _serialized_unit_rows(result, json_mode=False):
            unit[key] = bool(unit['feature_uses'].pop(key, 0))
    if omit_empty_area_meta:
        for area in _serialized_area_rows(result, json_mode=False):
            if area.get('meta') == {}:
                del area['meta']
    return result


def historical_schema8_additive_shape(state):
    """Pure named-save digest hook: remove only exact migrated None values.

    Any actual non-null origin or burning cursor remains in the older digest,
    so it cannot pass an old save's hash. No source or resource field is erased.
    This hook is for the declared State shape, never arbitrary payload crawling.
    """
    from copy import deepcopy
    result = deepcopy(state)
    objects = result.get('authored_objects')
    if type(objects) is not dict or any(type(record) is not dict for record in objects.values()):
        return result  # Malformed digest inputs remain entirely hashed.
    try:
        areas = tuple(_serialized_area_rows(result,json_mode=False))
    except ValueError:
        return result  # This is no admission; complete save parsing still refuses.
    for area in areas:
        if area.get('measured_source_origin',object()) is None:
            del area['measured_source_origin']
    for record in objects.values():
        if record.get('burning',object()) is None:
            del record['burning']
    return result
