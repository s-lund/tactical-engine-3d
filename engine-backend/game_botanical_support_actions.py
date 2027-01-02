"""Actual object-top geometry and bounded ordinary combat consumers.

Movement/Other Creatures/Cover/Opportunity Attacks pp14–16, Range/Targets
pp105–106, Falling p182, rules/SRD_CC_v5.2.pdf; NOTICE. Body and sight heights
are the user's authored geometry. Forecasts never become spatial receipts.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, fields, is_dataclass, replace
from math import isfinite
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict

from game_action_dispatch import DispatchResult

if TYPE_CHECKING:
    from adventure.botanical_flight import FlightBody
    from game import GameSession
    from models import Unit
    from game_botanical_support_egress import SupportEgressPlan


class AttackPreviewProfile(BaseModel):
    """Read-only attack numbers; no identity, position, support or resources."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True,
                              revalidate_instances='always', allow_inf_nan=False)
    attack_bonus: int
    attack_kind: Literal['melee', 'ranged_spell', 'ranged_weapon'] | None = None
    attack_name: str | None = None
    equipped_weapon_id: str | None = None
    damage_dice: int | None = None
    damage_die: int | None = None
    damage_modifier: int | None = None
    damage_type: str | None = None
    range_feet: int | None = None
    weapon_properties: tuple[str, ...] | None = None


def checked_attack_preview(profile):
    """Validate numeric input only; it carries no spatial/resource authority."""
    if profile is None:
        return None
    if type(profile) is not AttackPreviewProfile:
        raise ValueError('support_actions_typed_attack_preview_required')
    return AttackPreviewProfile.model_validate(profile.model_dump())


def attack_preview_value(actor, profile, field):
    """Read separate immutable attack numbers beside the unchanged actual Unit."""
    profile = checked_attack_preview(profile)
    if field not in AttackPreviewProfile.model_fields:
        raise ValueError('support_actions_attack_number_field_required')
    value = None if profile is None else getattr(profile, field)
    return getattr(actor, field) if value is None else value


@dataclass(frozen=True)
class _SupportScope:
    game: object
    owner: object


_CURRENT = ContextVar('actual_support_action_geometry', default=None)
_OBSERVATION = ContextVar('actual_support_body_observation', default=None)
_OBSERVATION_NODE_LIMIT = 20000
# A frame holds the whole composed Program (23,509 nodes in December 2026). Below
# its size every observation silently took the uncompiled path, 18 times a step.
_FRAME_NODE_LIMIT = 100_000
_SCALAR_TYPES = (type(None), bool, int, float, str, bytes)
_MISSING_STORAGE = object()


def _storage_atom(value):
    """Concrete scalar values or exact structured references, without callbacks."""
    if type(value) is float:
        return id(float), value.hex()
    return (id(type(value)), value if type(value) in _SCALAR_TYPES else id(value))


def _storage_facts(value, kind, attributes=()):
    if kind == 'mapping':
        return frozenset((_storage_atom(key), _storage_atom(item))
                         for key, item in value.items())
    if kind == 'sequence':
        return tuple(_storage_atom(item) for item in value)
    if kind == 'set':
        return frozenset(_storage_atom(item) for item in value)
    return tuple(_storage_atom(object.__getattribute__(value, name)) for name in attributes)


@dataclass(frozen=True, slots=True)
class _StorageGuard:
    value: object
    value_type: type
    kind: str
    facts: object

    def unchanged(self):
        value = self.value
        if type(value) is not self.value_type:
            return False
        if self.kind == 'string_set':
            return (len(value) == len(self.facts) and all(type(item) is str for item in value)
                    and value == self.facts)
        if self.kind == 'string_mapping':
            if len(value) != len(self.facts) or any(type(key) is not str for key in value):
                return False
            for key, expected_type, scalar, expected in self.facts:
                actual = value.get(key, _MISSING_STORAGE)
                if type(actual) is not expected_type or (actual != expected if scalar else actual is not expected):
                    return False
                if expected_type is float and actual.hex() != expected.hex():
                    return False
            return True
        if self.kind == 'sequence':
            if len(value) != len(self.facts):
                return False
            for actual, (expected_type, scalar, expected) in zip(value, self.facts):
                if type(actual) is not expected_type or (actual != expected if scalar else actual is not expected):
                    return False
                if expected_type is float and actual.hex() != expected.hex():
                    return False
            return True
        if self.kind == 'attributes':
            for name, expected_type, scalar, expected in self.facts:
                actual = object.__getattribute__(value, name)
                if type(actual) is not expected_type or (actual != expected if scalar else actual is not expected):
                    return False
                if expected_type is float and actual.hex() != expected.hex():
                    return False
            return True
        return _storage_facts(value, self.kind) == self.facts


def _make_storage_guard(value, kind, attributes=()):
    if kind == 'set' and all(type(item) is str for item in value):
        kind, facts = 'string_set', frozenset(value)
    elif kind == 'mapping' and all(type(key) is str for key in value):
        kind = 'string_mapping'
        facts = tuple((key, type(item), type(item) in _SCALAR_TYPES, item)
                      for key, item in value.items())
    elif kind == 'sequence':
        facts = tuple((type(item), type(item) in _SCALAR_TYPES, item) for item in value)
    elif kind == 'attributes':
        facts = tuple((name, type(item), type(item) in _SCALAR_TYPES, item)
                      for name in attributes for item in (object.__getattribute__(value, name),))
    else:
        facts = _storage_facts(value, kind)
    return _StorageGuard(value, type(value), kind, facts)


def _capture_storage_guards(roots, *, node_limit=_OBSERVATION_NODE_LIMIT):
    """Compile validated storage once; unfamiliar or callable storage stays checked.

    Raw model storage includes excluded resource fields and Pydantic bookkeeping.
    Structured children keep their original identities. Scalar types distinguish
    values such as True and 1 (and signed zero via exact object identity). The
    finite node bound falls back to full proofs.
    """
    from adventure.program_identity import compile_graph_storage_guard
    guard = compile_graph_storage_guard(
        roots,
        node_limit=node_limit,
        max_node_limit=100_000,
        reuse_program_guard=True,
        strict_models=False,
        allow_enums_and_paths=False,
    )
    return None if guard is None else (guard,)


@dataclass(frozen=True)
class _FrameObservation:
    game: object
    owner: object
    context: object
    bodies: tuple
    aliases: tuple
    mappings: tuple
    rng_state: tuple
    clock: tuple
    value_pin: object
    change_error: str
    storage_guards: tuple | None = None
    identity_types: tuple = ()

    def read(self, game):
        owner = self.owner
        compiled = self.storage_guards is not None
        if (type(self) is not _FrameObservation or _OBSERVATION.get() is not self
                or any(type(value) is not original for value, original in self.identity_types)
                or game is not self.game
                or (getattr(game, '_botanical_scene_owner', None) is not owner
                    if compiled else _fresh_actual_owner(game) is not owner)
                or any(getattr(target, field, None) is not original
                       for target, field, original in self.aliases)
                or any(len(mapping) != len(rows)
                       or any(mapping.get(key) is not value for key, value in rows)
                       for mapping, rows in self.mappings)
                or game.rng.getstate() != self.rng_state
                or (game.round_number, owner.work.state.elapsed_rounds,
                    owner.elapsed_rounds, owner.arena_round) != self.clock):
            raise ValueError(self.change_error)
        if compiled:
            try:
                unchanged = all(guard.unchanged() for guard in self.storage_guards)
            except (AttributeError, RuntimeError, TypeError):
                unchanged = False
        else:
            from game_c5_revivify_inventory_delta import _replay_fingerprint
            unchanged = _replay_fingerprint((owner.work.state, tuple(game.units.values()),
                getattr(game, '_botanical_object_supports', None))) == self.value_pin
        if not unchanged:
            raise ValueError(self.change_error)
        return self.context, dict(self.bodies)


def _require_geometry_readers():
    from adventure import botanical_flight_reach as reach, botanical_sight as sight
    if (getattr(reach, '_support_feet_reader', None) is not scoped_physical_feet
            or getattr(sight, '_support_sight_reader', None) is not scoped_sight_points
            or getattr(sight, '_support_obstacles_reader', None) is not scoped_obstacles):
        raise ValueError('support_actions_actual_geometry_consumer_join_required')


def _actual_owner(game):
    observation = _OBSERVATION.get()
    if observation is not None:
        if type(observation) is not _FrameObservation:
            raise ValueError('support_actions_actual_body_observation_required')
        observation.read(game)
        return observation.owner
    return _fresh_actual_owner(game)


def _fresh_actual_owner(game):
    from game_botanical_scene_runtime import _owner
    return _owner(game)


def _actual_unit(game, unit):
    from models import Unit
    if not isinstance(unit, Unit) or game.units.get(unit.id) is not unit:
        raise ValueError('support_actions_exact_current_unit_required')
    return unit


def _has_support(game):
    from game_botanical_object_support import current_object_support
    from game_district_summons import is_arena_summon
    return any(current_object_support(game, unit) is not None
               for unit in game.units.values()
               if unit.controller == 'player' and not is_arena_summon(unit)
               and unit.movement_mode == 'ground')


def _native_ground_frame(game, actor, *, movement_kind='ordinary'):
    """Actual Native ground facts, retaining the strict current-origin guard."""
    _actual_owner(game)
    _actual_unit(game, actor)
    from adventure.botanical_volume_navigation import volume_ground_frame, _legal
    frame = volume_ground_frame(game, actor, movement_kind=movement_kind)
    if not _legal(frame, (frame.actor.x, frame.actor.y), standing=False):
        raise ValueError('support_actions_actual_native_ground_start_required')
    return frame


@contextmanager
def support_action_scope(game):
    """Private synchronous read binding from the real Work/Game/Program/RNG.

    An outside caller cannot supply a body, owner, receipt or permission flag.
    Nested reads preserve the exact same owner. No global function is patched.
    """
    owner = _actual_owner(game)
    _require_geometry_readers()
    previous = _CURRENT.get()
    if previous is not None:
        if previous.game is not game or previous.owner is not owner:
            raise ValueError('support_actions_nested_foreign_owner_refused')
        yield
        return
    token = _CURRENT.set(_SupportScope(game, owner))
    try:
        yield
    finally:
        _CURRENT.reset(token)


def _scoped_game(geometry):
    scoped = _CURRENT.get()
    if scoped is None:
        return None
    game = scoped.game
    if (_actual_owner(game) is not scoped.owner
            or game.botanical_context.geometry is not geometry):
        raise ValueError('support_actions_exact_current_geometry_owner_required')
    return game


def _actual_frame(game):
    observation = _OBSERVATION.get()
    if observation is not None:
        if type(observation) is not _FrameObservation:
            raise ValueError('support_actions_actual_body_observation_required')
        return observation.read(game)
    return _fresh_actual_frame(game)


def _fresh_actual_frame(game):
    from adventure.botanical_runtime_bodies import runtime_body_facts
    owner = _fresh_actual_owner(game)
    actor = next((game.units[key] for key in owner.work.state.party.units
                  if key in game.units), None)
    if actor is None:
        raise ValueError('support_actions_complete_actual_party_required')
    context, body, others = runtime_body_facts(game, actor, require_hero=True)
    return context, {row.id: row for row in (body, *others)}


@contextmanager
def _actual_frame_observation(game, change_error):
    """Keep the checked actual frame only for one synchronous read."""
    if _OBSERVATION.get() is not None:
        expected = _actual_frame(game)
        if _fresh_actual_frame(game) != expected:
            raise ValueError(change_error)
        yield expected
        if _fresh_actual_frame(game) != _actual_frame(game):
            raise ValueError(change_error)
        return
    owner = _fresh_actual_owner(game)
    work, state, program = owner.work, owner.work.state, owner.program
    rng, units, arena = game.rng, game.units, game.botanical_context
    roster, clock, rng_state = tuple(units.items()), state.elapsed_rounds, rng.getstate()
    from game_c5_revivify_inventory_delta import _replay_fingerprint
    value_pin = _replay_fingerprint((state, tuple(units.values())))
    context, bodies = _fresh_actual_frame(game)
    geometry, stock = arena.geometry, game.consumable_stock
    object_owner = getattr(game, '_authored_object_owner', None)
    registry = getattr(game, '_botanical_object_supports', None)
    aliases = [(game, '_botanical_scene_owner', owner), (owner, 'game', game),
        (owner, '__dict__', owner.__dict__), (owner, 'work', work), (owner, 'program', program),
        (work, 'state', state), (work, 'game', game), (work, 'rng', rng),
        (game, 'rng', rng), (game, 'units', units), (game, 'botanical_context', arena),
        (game, 'grid', game.grid), (arena, 'geometry', geometry),
        (game, 'consumable_stock', stock), (stock, 'characters', stock.characters),
        (state, 'party', state.party), (state.party, 'units', state.party.units),
        (state.party, 'records', state.party.records),
        (state, 'authored_objects', state.authored_objects),
        (game, '_authored_object_owner', object_owner),
        (game, '_botanical_object_supports', registry)]
    aliases.extend((target, field, getattr(target, field)) for target, fields in (
        (program, ('owner', 'object_placements', 'measured_scenes', 'authored_objects')),
        (geometry, ('surfaces', 'blocked_cells')), (game.grid, ('heights',))) for field in fields)
    mappings = [units, state.party.units, state.party.records, state.authored_objects,
                stock.characters]
    if registry is not None:
        mappings.append(registry)
        aliases.extend((record, field, getattr(record, field))
                       for record in registry.values() for field in ('unit', 'support'))
    if object_owner is not None:
        aliases.extend(((object_owner, 'program', program), (object_owner, 'state', state),
                        (object_owner, 'placements', object_owner.placements)))
        mappings.append(object_owner.placements)
    roots = (state, units, registry, program, arena, game.grid, context, bodies)
    if object_owner is not None:
        roots += (object_owner.placements,)
    storage_guards = _capture_storage_guards(roots, node_limit=_FRAME_NODE_LIMIT)
    if storage_guards is not None:
        storage_guards += (_make_storage_guard(owner.__dict__, 'mapping'),)
    identity_types = tuple((value, type(value)) for value in
        (game, owner, work, program, state, arena, geometry, game.grid, stock, object_owner))
    observation = _FrameObservation(game, owner, context, tuple(bodies.items()),
        tuple(aliases), tuple((mapping, tuple(mapping.items())) for mapping in mappings),
        rng_state, (game.round_number, clock, owner.elapsed_rounds, owner.arena_round),
        None if storage_guards is not None else _replay_fingerprint((state, tuple(units.values()), registry)),
        change_error, storage_guards, identity_types)
    token = _OBSERVATION.set(observation)
    try:
        observation.read(game)
        yield context, bodies
        observation.read(game)
    finally:
        _OBSERVATION.reset(token)
    # The same Source/Work/roster/RNG must still own the current geometry when
    # the result returns. This is not a whole-world cache or restore receipt.
    final_context, final_bodies = _fresh_actual_frame(game)
    if (_actual_owner(game) is not owner or owner.work is not work
            or owner.program is not program or work.state is not state
            or game.rng is not rng or work.rng is not rng
            or game.units is not units or game.botanical_context is not arena
            or len(units) != len(roster)
            or any(units.get(key) is not unit for key, unit in roster)
            or state.elapsed_rounds != clock or rng.getstate() != rng_state
            or final_context != context or final_bodies != bodies
            or _replay_fingerprint((state, tuple(units.values()))) != value_pin):
        raise ValueError(change_error)


def actual_action_body(game: GameSession, unit: Unit) -> FlightBody:
    _actual_unit(game, unit)
    _, bodies = _actual_frame(game)
    body = bodies.get(unit.id)
    if body is None:
        raise ValueError('support_actions_actual_solid_or_creature_body_required')
    return body


def actual_action_feet(game: GameSession, unit: Unit) -> int:
    """Read live bodies; native Web transport follows its real bound recipient."""
    _actual_unit(game, unit)
    _, bodies = _actual_frame(game)
    body = bodies.get(unit.id)
    if body is not None:
        return body.foot_feet
    from game_monster_web import MonsterWebObject
    from game_authored_object_measured import _projection_type, checked_projection_body
    if isinstance(unit, MonsterWebObject):
        row = game._native_web_row(unit.id)
        recipient = bodies.get(row.target_hero)
        if recipient is None:
            raise ValueError('support_actions_actual_native_web_recipient_required')
        return recipient.foot_feet
    if type(unit) is _projection_type() and unit.hp == 0:
        # A validated pending tombstone can still be transported; it is never
        # an obstacle, support or legal living action recipient.
        return checked_projection_body(game.botanical_context, unit).foot_feet
    raise ValueError('support_actions_unknown_actual_body_refused')


def scoped_physical_feet(geometry, unit):
    """Central flight-reach seam; None means no actual support action scope."""
    game = _scoped_game(geometry)
    return None if game is None else actual_action_feet(game, unit)


def _cells(body):
    return tuple((x, y) for x in range(body.x, body.x + body.width)
                 for y in range(body.y, body.y + body.height))


def _distance(a, b):
    return min(max(5 * abs(ax - bx), 5 * abs(ay - by), abs(a.foot_feet - b.foot_feet))
               for ax, ay in _cells(a) for bx, by in _cells(b))


def actual_action_distance(game: GameSession, a: Unit, b: Unit) -> int:
    return _distance(actual_action_body(game, a), actual_action_body(game, b))


def _points(game, unit, body):
    from los import tile_samples
    offset = 5
    if unit.kind == 'authored_object':
        offset = unit.measured_placement.target_sample_offset_feet
    return tuple((x * 5, y * 5, body.foot_feet + offset)
                 for cell in _cells(body) for x, y in tile_samples(cell))


def scoped_sight_points(context, unit):
    game = _scoped_game(context.geometry)
    if game is None:
        return None
    _actual_unit(game, unit)
    _, bodies = _actual_frame(game)
    body = bodies.get(unit.id)
    if body is not None:
        return _points(game, unit, body)
    # Non-solid bound Web/tombstone targeting still has real physical points;
    # it is deliberately excluded from the blocking/body frame above.
    from los import tile_samples
    height = actual_action_feet(game, unit) + 5
    return tuple((x * 5, y * 5, height)
                 for cell in unit.occupied_cells() for x, y in tile_samples(cell))


def _obstacles(game, observer, target, bodies):
    from adventure.botanical_sight import _boxes
    from los import BUSH_KINDS
    geometry = game.botanical_context.geometry
    ceiling = geometry.ceiling_feet or 20
    # Observer-free Source-area energy never borrows an absent caster body or
    # its old-room cover cache. Existing observer queries remain unchanged.
    observer_id = None if observer is None else observer.id
    cover = getattr(game, 'mechanical_cover', {}) if observer is None else observer.terrain_cover
    rows = [('total', _boxes(((p.x, p.y) for p in geometry.blocked_cells), 0, ceiling))]
    rows.append(('total', tuple(box for p in geometry.surfaces if p.height_feet
                for box in _boxes(((p.x, p.y),), 0, p.height_feet))))
    rows.extend((degree, _boxes((tuple(map(int, key.split(','))),), 0, ceiling))
                for key, degree in cover.items() if degree != 'none')
    for key, body in bodies.items():
        if key == observer_id or target is not None and key == target.id:
            continue
        unit = game.units[key]
        degree = unit.cover_degree
        if degree is None:
            degree = ('none' if unit.summon_kind == 'unseen_servant'
                      else 'half' if unit.controller != 'scenery' or unit.kind == 'grain_sacks'
                      else 'none' if unit.kind in BUSH_KINDS else 'total')
        if degree != 'none':
            rows.append((degree, _boxes(_cells(body), body.foot_feet,
                                       body.foot_feet + body.body_feet)))
    return tuple(rows)


def scoped_obstacles(context, observer, target, roster):
    game = _scoped_game(context.geometry)
    if game is None:
        return None
    _actual_unit(game, observer)
    if target is not None:
        _actual_unit(game, target)
    supplied = tuple(roster)
    if len(supplied) != len(game.units) or {u.id for u in supplied} != set(game.units):
        raise ValueError('support_actions_complete_actual_sight_roster_required')
    for unit in supplied:
        _actual_unit(game, unit)
    return _obstacles(game, observer, target, _actual_frame(game)[1])


def _cover(game, observer, target, bodies):
    from adventure.botanical_sight import _cover as cover
    return cover(_points(game, observer, bodies[observer.id]),
                 _points(game, target, bodies[target.id]),
                 _obstacles(game, observer, target, bodies))


def _clear(game, observer, target, bodies):
    from adventure.botanical_sight import _hits
    total = tuple(box for degree, boxes in _obstacles(game, observer, target, bodies)
                  if degree == 'total' for box in boxes)
    return any(not any(_hits(a, b, box) for box in total)
               for a in _points(game, observer, bodies[observer.id])
               for b in _points(game, target, bodies[target.id]))


def _visible(game, observer, target, bodies):
    """Existing measured visibility policy with explicit immutable geometry."""
    return _visible_observed(game, observer, target, bodies)


def actual_ground_forecast_body(game: GameSession, actor: Unit,
                                cell: tuple[int, int]) -> FlightBody:
    """Immutable read forecast, never a current Unit/body or receipt authority.

    Top egress forecasts only its paid horizontal edge at five feet. Its next
    descent is involuntary and is not a voluntary Fear/OA movement segment.
    Other endpoints read uniform declared terrain, without a movement grant.
    """
    body = actual_action_body(game, actor)
    _require_ground_forecast(actor, cell)
    if cell == (body.x, body.y):
        return body
    from game_botanical_object_support import current_object_support
    from game_district_summons import is_arena_summon
    if actor.controller == 'player' and not is_arena_summon(actor) and current_object_support(game, actor) is not None:
        from game_botanical_support_egress import plan_support_egress
        plan = plan_support_egress(game, actor, cell)
        return replace(body, x=cell[0], y=cell[1], foot_feet=plan.start_feet)
    return _terrain_forecast(_actual_frame(game)[0], body, cell)


def _require_ground_forecast(actor, cell):
    if (type(cell) is not tuple or len(cell) != 2
            or any(type(v) is not int or v < 0 for v in cell)
            or actor.movement_mode != 'ground' or actor.flight_altitude_feet):
        raise ValueError('support_actions_strict_ground_forecast_required')


def _terrain_forecast(context, body, cell):
    from adventure.botanical_flight import _support
    feet = _support(context, body, *cell)
    if context.ceiling_feet is not None and feet + body.body_feet > context.ceiling_feet:
        raise ValueError('support_actions_ground_forecast_full_body_clearance_required')
    return replace(body, x=cell[0], y=cell[1], foot_feet=feet)


def actual_ground_forecast_distance(game: GameSession, actor: Unit,
                                    cell: tuple[int, int], source: Unit) -> int:
    return _distance(actual_ground_forecast_body(game, actor, cell),
                     actual_action_body(game, source))


def _ground_opportunity_observers(game, mover, before, after, bodies, roster):
    from game_movement import leaving_reach_opportunity_observers
    _actual_unit(game, mover)
    for observer in roster:
        _actual_unit(game, observer)
    # Opportunity Attacks, SRD p15. Sight is needed only for an edge
    # that leaves the observer's actual measured reach.
    return leaving_reach_opportunity_observers(
        game,
        mover,
        before,
        after,
        bodies,
        roster,
        distance_fn=_distance,
        visible_fn=_visible,
        allow_flyby=True,
    )


def _forecast_floor_visible(game, observer, cell, bodies):
    """Measured eyes/clear path/light/Fog for a real declared floor cell."""
    from adventure.botanical_sight import floor_point, _hits
    if (set(observer.conditions) & {'blinded', 'unconscious'}
            or cell in observer.unlit_cells):
        return False
    point = floor_point(game.botanical_context, cell)
    total = tuple(box for degree, boxes in _obstacles(game, observer, None, bodies)
                  if degree == 'total' for box in boxes)
    starts = _points(game, observer, bodies[observer.id])
    fog = []
    if 'blindsight' not in observer.senses:
        from game_botanical_foreign_fog import fog_ray_tests
        with support_action_scope(game):
            fog = fog_ray_tests(game)
    return any(not any(_hits(start, point, box) for box in total)
               and not any(test(start, point) for test in fog) for start in starts)


_UNSET_FOG = object()


def _visible_observed(game, observer, target, bodies, fog=_UNSET_FOG):
    """Existing measured visibility policy with explicit immutable geometry."""
    if observer.id == target.id:
        return True
    if set(observer.conditions) & {'blinded', 'unconscious'}:
        return False
    if set(_cells(bodies[target.id])).issubset(observer.unlit_cells):
        return False
    if not _clear(game, observer, target, bodies):
        return False
    if 'blindsight' not in observer.senses:
        if fog is _UNSET_FOG:
            from game_botanical_foreign_fog import fog_ray_tests
            with support_action_scope(game):
                fog = fog_ray_tests(game)
        if fog and not any(not any(test(a, b) for test in fog)
                           for a in _points(game, observer, bodies[observer.id])
                           for b in _points(game, target, bodies[target.id])):
            return False
    if 'faerie_fire' in target.conditions:
        return True
    from srd.epic_boons import has_truesight_to
    if 'invisible' in target.conditions and (has_truesight_to(observer, target)
                                             or 'see_invisibility' in observer.conditions):
        return True
    if any(e['spell'] == 'invisibility' for e in target.status_sources):
        return False
    if not set(target.conditions) & {'invisible', 'hidden'}:
        return True
    return (observer.id in target.revealed_to or observer.controller == 'player'
            and any(u.controller == 'player' and u.id in target.revealed_to
                    for u in game.units.values()))


def _actual_scene_visibility(game: GameSession, *, include_units=False):
    """One current-room observation, never caller-supplied forecast geometry.

    Reuse actual eyes/solids/Fog only within this synchronous read. No body,
    query closure or ready receipt escapes or survives another observation.
    The caller's existing real projection pass supplies current light masks.
    """
    from adventure.botanical_navigation import _supports
    from adventure.botanical_sight import _hits
    from game_botanical_foreign_fog import fog_ray_tests
    from game_botanical_scene_elapsed import refuse_unjoined_foreign_fog_forecast
    refuse_unjoined_foreign_fog_forecast(game)
    with _actual_frame_observation(game, 'support_actions_current_floor_observation_changed') as (context, bodies):
        units = game.units
        heroes = [unit for unit in units.values() if unit.controller == 'player'
                  and unit.hp > 0 and not unit.dead
                  and not set(unit.conditions) & {'blinded', 'unconscious'}]
        floors = tuple((x, y) for x, y, _ in game.grid.heights)
        observers = []
        floor_points = {}
        supports = None
        walls = context.walls
        for hero in heroes:
            unlit = hero.unlit_cells
            lit = tuple(cell for cell in floors if cell not in unlit)
            if not lit:
                continue
            if supports is None:
                supports = _supports(context.surfaces)
            for cell in lit:
                if cell not in floor_points:
                    x, y = cell
                    if type(x) is not int or type(y) is not int:
                        raise ValueError('A measured spell point requires integer tile coordinates.')
                    if cell in walls:
                        raise ValueError('A measured spell point requires declared support.')
                    height = supports.get(cell)
                    if height is None:
                        raise ValueError('A measured spell point requires declared support.')
                    floor_points[cell] = ((x + .5) * 5, (y + .5) * 5, height)
            total = tuple(box for degree, boxes in _obstacles(game, hero, None, bodies)
                          if degree == 'total' for box in boxes)
            observers.append((hero, _points(game, hero, bodies[hero.id]), total, lit))
        fog = ()
        if any('blindsight' not in hero.senses for hero in heroes):
            with support_action_scope(game):
                fog = fog_ray_tests(game)
        visible = set()
        for hero, starts, total, lit in observers:
            clouds = () if 'blindsight' in hero.senses else fog
            if not starts:
                continue
            if total and lit:
                # Prune boxes strictly outside the global AABB of all observer starts and lit targets
                # (for example perimeter wall cells surrounding an interior floor).
                min_x = min(s[0] for s in starts)
                max_x = max(s[0] for s in starts)
                min_y = min(s[1] for s in starts)
                max_y = max(s[1] for s in starts)
                min_z = min(s[2] for s in starts)
                max_z = max(s[2] for s in starts)
                for cell in lit:
                    px, py, pz = floor_points[cell]
                    if px < min_x: min_x = px
                    elif px > max_x: max_x = px
                    if py < min_y: min_y = py
                    elif py > max_y: max_y = py
                    if pz < min_z: min_z = pz
                    elif pz > max_z: max_z = pz
                total = tuple(
                    box for box in total
                    if box[3] > min_x and box[0] < max_x
                    and box[4] > min_y and box[1] < max_y
                    and box[5] > min_z and box[2] < max_z
                )
            if not total and not clouds:
                visible.update(lit)
                continue
            for cell in lit:
                if cell in visible:
                    continue
                point = floor_points[cell]
                for start in starts:
                    if total:
                        blocked = False
                        for box in total:
                            if _hits(start, point, box):
                                blocked = True
                                break
                        if blocked:
                            continue
                    if clouds:
                        obscured = False
                        for query in clouds:
                            if query(start, point):
                                obscured = True
                                break
                        if obscured:
                            continue
                    visible.add(cell)
                    break
        seen = {unit.id for unit in units.values() if unit.controller == 'player'}
        if include_units:
            for hero in heroes:
                for unit in units.values():
                    uid = unit.id
                    if uid not in seen and uid in bodies and _visible_observed(game, hero, unit, bodies, fog):
                        seen.add(uid)
    return visible, seen


def actual_visible_floor_cells(game: GameSession) -> set[tuple[int, int]]:
    return _actual_scene_visibility(game)[0]


def actual_scene_visibility(game: GameSession):
    """One actual floor-and-unit observation, with no cross-call query cache."""
    return _actual_scene_visibility(game, include_units=True)


def actual_ground_forecast_risks(game: GameSession, actor: Unit,
                                 start: tuple[int, int], end: tuple[int, int]) -> frozenset[str]:
    """Actual known OA/Web risks; immutable geometry, no movement permission.

    This current-location read grants no NativeTimerAuthority to detached maps.
    A top has exactly one admitted ordinary egress, never a forecast tail.
    """
    _actual_unit(game, actor)
    _require_geometry_readers()
    before, after = (actual_ground_forecast_body(game, actor, cell) for cell in (start, end))
    from game_botanical_object_support import current_object_support
    from game_district_summons import is_arena_summon
    top = actor.controller == 'player' and not is_arena_summon(actor) and current_object_support(game, actor) is not None
    if top:
        if start != (actor.position.x, actor.position.y):
            raise ValueError('support_actions_top_risk_origin_required')
        if not 0 < max(abs(start[0]-end[0]), abs(start[1]-end[1])) <= 1:
            raise ValueError('support_actions_one_adjacent_risk_forecast_required')
    else:
        from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_edge, _legal
        frame = volume_ground_frame(game, actor)
        if not _legal(frame, start, standing=False) or volume_ground_edge(frame, start, end) is None:
            raise ValueError('support_actions_actual_native_risk_edge_required')
    _, bodies = _actual_frame(game)
    frame = dict(bodies, **{actor.id: before})
    from srd.grapple import held_by
    carried = {u.id for u in held_by(actor, game.units.values())} if actor.dragging else set()
    roster = [u for u in game.units.values() if u.id not in carried]
    observers = _ground_opportunity_observers(game, actor, before, after, bodies, roster)
    risks = {f'oa:{other.id}' for other in observers if _visible(game, actor, other, frame)
             and _clear(game, actor, other, frame)}
    if 'restrained' not in actor.condition_immunities:
        if top:
            from game_botanical_support_egress import plan_support_egress
            after = replace(after, foot_feet=plan_support_egress(game, actor, end).landing_feet)
        for _, area in game._web_areas():
            entered = set(_cells(after)).intersection((t.x, t.y) for t in area.tiles)
            if (entered and not game._web_contact(actor, area, _cells(before), height_feet=before.foot_feet)
                    and game._web_contact(actor, area, _cells(after), height_feet=after.foot_feet)
                    and area.triggered.get(actor.id) != game.web_turn_serial
                    and any(_forecast_floor_visible(game, actor, cell, frame) for cell in entered)):
                risks.add(f'web:{area.id}')
    return frozenset(risks)


def actual_ground_forecast_attack(game: GameSession, actor: Unit,
                                  cell: tuple[int, int], target: Unit, *, landing=False,
                                  preview: AttackPreviewProfile | None = None) -> bool:
    """Read-only strike/chase forecast from actual bodies and attack profile.

    A top strike rim uses the real eventual ground landing. This predicate is
    never an action/movement permission; actual resolution repeats all guards.
    """
    _actual_unit(game, actor)
    _actual_unit(game, target)
    _, bodies = _actual_frame(game)
    forecast = actual_ground_forecast_body(game, actor, cell)
    from game_botanical_object_support import current_object_support
    from game_district_summons import is_arena_summon
    if landing and actor.controller == 'player' and not is_arena_summon(actor) and current_object_support(game, actor) is not None:
        from game_botanical_support_egress import plan_support_egress
        forecast = replace(forecast, foot_feet=plan_support_egress(game, actor, cell).landing_feet)
    return _ground_attack_from_frame(game, actor, target, bodies, forecast, preview)


def _ground_attack_from_frame(game, actor, target, bodies, forecast, preview):
    from combat import has_attack_damage
    from srd.grapple import held_by
    from srd.status import charmed_by
    frame = dict(bodies, **{actor.id: forecast})
    return (not charmed_by(actor, target) and not actor.dropped_weapon and not target.dead
            and has_attack_damage(actor, preview=preview)
            and _distance(frame[actor.id], frame[target.id]) <= attack_preview_value(actor, preview, 'range_feet')
            and not ('two_handed' in attack_preview_value(actor, preview, 'weapon_properties')
                     and held_by(actor, game.units.values()))
            and _cover(game, actor, target, frame) != 'total'
            and _clear(game, actor, target, frame))


def actual_ground_strike_origins(game: GameSession, actor: Unit, targets, *,
                                 preview: AttackPreviewProfile | None = None) -> list[tuple[int, int]]:
    """Project current reachable strike rims with one checked measured frame."""
    _actual_unit(game, actor)
    origin = actor.position.x, actor.position.y
    reachable = game._reachable
    origins = tuple(reachable)
    cells = tuple(cell for cell in origins if cell != origin)
    if not targets or not cells:
        return []
    from game_botanical_object_support import current_object_support
    from game_district_summons import is_arena_summon
    if actor.controller == 'player' and not is_arena_summon(actor) and current_object_support(game, actor) is not None:
        # Cabinet-top strike rims use each actual egress plan's landing.
        return [cell for cell in cells if any(actual_ground_forecast_attack(
            game, actor, cell, target, landing=True, preview=preview) for target in targets)]
    for target in targets:
        _actual_unit(game, target)
    error = 'support_actions_current_strike_observation_changed'
    with _actual_frame_observation(game, error) as (context, bodies):
        body = bodies[actor.id]
        results = []
        for cell in cells:
            _require_ground_forecast(actor, cell)
            forecast = _terrain_forecast(context, body, cell)
            if any(_ground_attack_from_frame(game, actor, target, bodies, forecast, preview)
                   for target in targets):
                results.append(cell)
        if game._reachable is not reachable or tuple(reachable) != origins:
            raise ValueError(error)
    return results


def actual_support_touch_clear(game: GameSession, caster: Unit, target: Unit) -> bool:
    """Range/Touch and clear path only; original Revivify guards own eligibility."""
    _actual_unit(game, caster)
    _actual_unit(game, target)
    from adventure.botanical_runtime_bodies import runtime_body_facts
    runtime_body_facts(game, caster, require_hero=True)
    runtime_body_facts(game, target, require_hero=True)
    _, bodies = _actual_frame(game)
    return _distance(bodies[caster.id], bodies[target.id]) <= 5 and _clear(game, caster, target, bodies)


class BotanicalSupportActionMixin:
    """Join before BotanicalSceneRuntimeMixin; unjoined central readers refuse."""

    def _check_botanical_support_action_consumer(self):
        if not _has_support(self):
            return False
        _require_geometry_readers()
        _actual_frame(self)
        return True

    def _intercept_botanical_support_action(self, action, proceed):
        """Reject mutations during read-only observations and scope active support."""
        if _OBSERVATION.get() is not None:
            raise ValueError('support_actions_body_observation_is_read_only')
        if getattr(self, '_botanical_scene_owner', None) is None or not _has_support(self):
            return DispatchResult.delegate()
        with support_action_scope(self):
            return DispatchResult.handled(proceed())

    def _project_botanical_support_state(self, proceed):
        if getattr(self, '_botanical_scene_owner', None) is None or not _has_support(self):
            return proceed()
        with support_action_scope(self):
            return proceed()

    def _support_targeting_lists(self, selected, proceed):
        if getattr(self, '_botanical_scene_owner', None) is None or selected is None:
            return proceed()
        with _actual_frame_observation(self, 'support_actions_current_target_observation_changed'):
            return proceed()

    def _wrap_support_settle_object_support_loss(self, object_id, proceed):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return proceed()
        owner = _actual_owner(self)
        selected = self.units.get(self.selected_unit_id)
        settled = proceed()
        from game_c5_flight import SettledFall
        if (type(settled) is not tuple or any(type(row) is not SettledFall for row in settled)
                or _actual_owner(self) is not owner):
            raise ValueError('support_actions_actual_completed_support_loss_required')
        # Direct actual object damage can finish the fall before the normal
        # enclosing action finisher refreshes its cached selection. Only this
        # completed recipient can refresh reach, with its retained allowance.
        if (selected is not None and self.selected_unit_id == selected.id
                and self.units.get(selected.id) is selected
                and selected.id in {row.actor_id for row in settled}
                and selected.controller == 'player' and selected.movement_mode == 'ground'
                and selected.flight_altitude_feet == 0
                and self._pending is None and not self._playback_queue):
            _actual_unit(self, selected)
            with support_action_scope(self):
                _actual_frame(self)
                self._recompute_reachable(selected)
        return settled

    def _support_measured_view_heights(self, viewed):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return None
        with _actual_frame_observation(self, 'support_actions_current_height_observation_changed'):
            return {u.id: actual_action_feet(self, u) for u in viewed}

    def _augment_support_measured_view_supports(self, values):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return values
        from game_botanical_object_support import _facts
        for placement, _ in _facts(self)[2].values():
            for x in range(placement.position[0], placement.position[0] + placement.footprint_w):
                for y in range(placement.position[1], placement.position[1] + placement.footprint_h):
                    if self.visible_cells is None or (x, y) in self.discovered_cells:
                        key = f'{x},{y}'
                        values[key] = max(values.get(key, 0), placement.foot_feet + placement.body_feet)
        return values

    def _top(self, actor):
        from game_district_summons import is_arena_summon
        if getattr(self, '_botanical_scene_owner', None) is None or actor.controller != 'player' or is_arena_summon(actor):
            return None
        from game_botanical_object_support import current_object_support
        return current_object_support(self, actor) if actor.movement_mode == 'ground' else None

    def _support_action_flight_routes(self, actor, *, movement_kind='ordinary', allowance=None):
        if getattr(self, '_botanical_scene_owner', None) is not None and _has_support(self):
            return {}  # Terrain-only takeoff and copied flight probes are unjoined.
        return None

    def _support_action_flight_events(self, actor, route, *, award=None):
        if getattr(self, '_botanical_scene_owner', None) is not None and _has_support(self):
            raise ValueError('support_actions_actual_support_flight_consumer_required')
        return None

    def _validate_support_action_queued_flight(self, pending, actor):
        if getattr(self, '_botanical_scene_owner', None) is not None and _has_support(self):
            return False
        return None

    def _support_botanical_paths(self, actor, budget, *, movement_kind='ordinary', proceed):
        if self._top(actor) is None:
            if getattr(self, '_botanical_scene_owner', None) is None:
                return proceed()
            # Current Native body facts outlive a support recipient. In
            # particular a destroyed object's retained transport is not solid.
            from adventure.botanical_navigation import as_path_result
            from adventure.botanical_volume_navigation import volume_ground_reachable
            frame = _native_ground_frame(self, actor, movement_kind=movement_kind)
            return {cell: as_path_result(route) for cell, route in volume_ground_reachable(frame, budget).items()}
        from game_movement import support_top_paths
        return support_top_paths(self, actor, budget, movement_kind=movement_kind)

    def _support_walk_path_cost(self, actor, path):
        if self._top(actor) is not None:
            from game_movement import support_top_walk_cost
            return support_top_walk_cost(self, actor, path)
        if getattr(self, '_botanical_scene_owner', None) is not None:
            from adventure.botanical_volume_navigation import volume_ground_path_cost
            return volume_ground_path_cost(_native_ground_frame(self, actor), path)
        return None

    def _support_legal_walk_prefix(self, actor, path, budget, *, forced=False, movement_kind='ordinary'):
        if self._top(actor) is not None:
            from game_movement import support_top_legal_prefix
            return support_top_legal_prefix(
                self, actor, path, budget, forced=forced, movement_kind=movement_kind
            )
        if getattr(self, '_botanical_scene_owner', None) is not None:
            from game_movement import native_ground_legal_prefix
            frame = _native_ground_frame(self, actor, movement_kind='forced' if forced else movement_kind)
            return native_ground_legal_prefix(self, actor, frame, path, budget, forced=forced)
        return None

    def _support_top_move(self, unit_id, target):
        actor = self.units.get(unit_id)
        if actor is None or self._top(actor) is None:
            return None
        from game_movement import plan_support_top_move
        return plan_support_top_move(self, unit_id, target)

    def _wrap_support_walk_events_with_oa(self, actor, path, facings, *, cancellable, proceed):
        if self._top(actor) is None:
            return proceed()
        from game_botanical_support_egress import plan_support_egress
        from game_playback import PendingMove
        plan = plan_support_egress(self, actor, path[-1])
        if path != [plan.origin, plan.endpoint] or facings != [plan.facing]:
            raise ValueError('support_actions_exact_advertised_egress_required')
        events = proceed()
        return [PendingSupportMove(**vars(event), support_plan=plan)
                if type(event) is PendingMove else event for event in events]

    def _validate_support_action_queued_walk(self, pending, actor):
        if not isinstance(pending, PendingSupportMove):
            if self._top(actor) is not None:
                return False
            return None
        if (self._top(actor) is None or pending.unit_id != actor.id or pending.free
                or pending.award is not None or pending.movement_kind != 'ordinary'
                or not self._fear_walk_live(pending, actor)):
            return False
        from game_botanical_support_egress import revalidate_support_egress
        try:
            fresh = revalidate_support_egress(self, actor, pending.support_plan)
        except ValueError:
            return False
        return (fresh.mode == 'combat' and self._is_own_turn(actor)
                and pending.path == [fresh.origin, fresh.endpoint]
                and pending.facings == [fresh.facing])

    def _support_discovery_path(self, actor, path, facings):
        if self._top(actor) is not None:
            # There is no retained tail beyond this one legal endpoint. Actual
            # settlement publishes discovery without temporarily moving a top.
            return path, facings
        return None

    def _wrap_support_measured_ground_playback_heights(self, pending, actor, proceed):
        if actor is not None and self._top(actor) is not None:
            if len(pending.path) != 2 or pending.path[0] != (actor.position.x, actor.position.y):
                raise ValueError('support_actions_one_executable_playback_required')
            from game_botanical_support_egress import plan_support_egress
            plan = plan_support_egress(self, actor, pending.path[1])
            return [plan.start_feet, plan.landing_feet]
        return proceed()

    def _support_top_apply_walk(self, actor, path, facings, stop_index, *, forced=False, planning=False, ordinary=True):
        if self._top(actor) is None:
            return False
        if stop_index == 0 and path and path[0] == (actor.position.x, actor.position.y):
            return True  # Actual cancellation before departure; no resource mutation.
        if forced or planning or not ordinary or len(path) != 2 or stop_index != 1:
            raise ValueError('support_actions_only_actual_ordinary_egress_released')
        from game_botanical_support_egress import revalidate_support_egress, commit_support_egress
        previous = set(actor.occupied_cells())
        pending = self._pending
        if not isinstance(pending, PendingSupportMove) or not self._validate_queued_walk(pending, actor):
            raise ValueError('support_actions_exact_revalidated_queue_required')
        plan = revalidate_support_egress(self, actor, pending.support_plan)
        if plan.mode != 'combat':
            raise ValueError('support_actions_quiet_enclosing_elapsed_consumer_required')
        commit_support_egress(self, actor, plan)
        self._web_enter(actor, previous, previous_height_feet=plan.start_feet)
        if getattr(self, '_monster_web_context', None) is not None:
            self.refresh_monster_web_contacts()
        self._notice_hidden_units()
        return True

    def _support_botanical_opportunity_hits(self, mover, path, roster, proceed):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return proceed()
        _actual_unit(self, mover)
        with _actual_frame_observation(self, 'support_actions_opportunity_observation_changed') as (_, bodies):
            found = []
            for index, (start, end) in enumerate(zip(path, path[1:])):
                before = actual_ground_forecast_body(self, mover, start)
                after = actual_ground_forecast_body(self, mover, end)
                observers = _ground_opportunity_observers(self, mover, before, after, bodies, roster)
                if observers:
                    found.append((index, observers))
            return found

    def _support_botanical_chase(self, actor, target, proceed):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return proceed()
        _actual_unit(self, actor)
        _actual_unit(self, target)
        with _actual_frame_observation(self, 'support_actions_chase_observation_changed') as (_, bodies):
            choices = []
            for cell, route in self._botanical_paths(actor, actor.movement_remaining).items():
                if len(route.path) < 2:
                    continue
                frame = dict(bodies, **{actor.id: actual_ground_forecast_body(self, actor, cell)})
                distance = _distance(frame[actor.id], frame[target.id])
                attack = actual_ground_forecast_attack(self, actor, cell, target)
                key = (0, route.cost, distance, cell) if attack else (1, distance, route.cost, cell)
                choices.append((key, route))
            return min(choices, key=lambda item: item[0])[1] if choices else None

    def _support_split_web_moves(self, events, unit):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return None
        from game_movement import enters_web_at_step, split_events_on_web_entry
        from game_playback import PendingMove
        with _actual_frame_observation(self, 'support_actions_web_split_observation_changed'):
            zones = [(None, area) for _, area in self._web_areas()]
            top_unit = self._top(unit) is not None

            def step_enters_web(event, index):
                before = actual_ground_forecast_body(self, unit, event.path[index-1])
                after = actual_ground_forecast_body(self, unit, event.path[index])
                # The immediate involuntary landing also enters floor Web.
                feet = 0 if top_unit else after.foot_feet
                return enters_web_at_step(
                    self, unit, _cells(before), before.foot_feet, _cells(after), feet, web_areas=zones
                )

            return split_events_on_web_entry(
                events,
                is_move_event=lambda event: isinstance(event, PendingMove),
                edge_count=lambda event: len(event.path) - 1,
                step_enters_web=step_enters_web,
                slice_move_event=lambda event, start, end: replace(
                    event, path=event.path[start:end+1], facings=event.facings[start:end]
                ),
            )


# Ordinary transport subtype stores the original source/frame-bound plan across
# real Opportunity Attack/Web interrupts; a new path cannot mint a fresh grant.
from game_playback import PendingMove


@dataclass
class PendingSupportMove(PendingMove):
    support_plan: SupportEgressPlan | None = None
