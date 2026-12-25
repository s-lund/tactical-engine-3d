"""Read actual retained Fog without projecting its absent caster into a room.

Fog Cloud p133, Vision/Heavily Obscured and Areas of Effect,
rules/SRD_CC_v5.2.pdf; NOTICE. Source preparation only: Root must install and
verify the declared reader joins. No body, cast, clock or resource authority is
created here. A battle visibility loop may share a guarded synchronous read;
all other calls read the existing actual source registry afresh.
"""
from __future__ import annotations

from contextlib import contextmanager, ExitStack
from contextvars import ContextVar
from dataclasses import fields


_VISIBILITY = ContextVar('actual_battle_visibility_fog', default=None)
_UNREAD = object()


def _local_combat_frame(native, game):
    # Historical authored combat can use measured rays without owning a room
    # Source. The active combat frame is its existing resource authority.
    return (native is not None and native._has_retained_scenes
            and native.combat is not None and native.combat.game is game
            and native.combat.source_sha256 is None and native.state.mode == 'combat'
            and not any(scene.location == native.state.location
                        for scene in native.program.measured_scenes))


class _VisibilityFog:
    """One battle visibility read; no Source/body or query authority escapes."""

    def __init__(self, game, roster, stack):
        self.game, self.context, self.roster = game, game.botanical_context, tuple(roster)
        self.stack, self.active = stack, True
        self.queries, self.native, self.body = _UNREAD, None, None
        self.local_frame = None
        self.guards, self.fallback = None, False

    def _same_inputs(self, context, supplied, observer, target):
        if not self.active or _VISIBILITY.get() is not self:
            raise ValueError('foreign_fog_retired_visibility_observation')
        if context is not self.context or self.game.botanical_context is not context:
            raise ValueError('foreign_fog_exact_actual_context_required')
        rows = _roster(self.game, supplied)
        if (len(self.game.units) != len(self.roster)
                or any(self.game.units.get(unit.id) is not unit for unit in self.roster)):
            raise ValueError('foreign_fog_complete_actual_roster_required')
        if any(unit is not None and self.game.units.get(unit.id) is not unit
               for unit in (observer, target)):
            raise ValueError('foreign_fog_actual_sight_participant_required')
        return rows

    def _start(self):
        from game_botanical_scene_elapsed import _ACTIVE
        from game_botanical_support_actions import (
            _actual_frame_observation, _OBSERVATION, _capture_storage_guards,
            _make_storage_guard,
        )
        native = _ACTIVE.get()
        scene_owner = getattr(self.game, '_botanical_scene_owner', None)
        if (native is None or native.combat is None or native.combat.game is not self.game
                or native.state.mode != 'combat'):
            self.fallback = True
            return
        if scene_owner is None and (not _local_combat_frame(native, self.game)
                                    or _OBSERVATION.get() is not None):
            self.fallback = True
            return
        native._identity()
        guards = _capture_storage_guards((native.program, native.state, self.game.units,
            self.context, self.game.grid), node_limit=100_000)
        if guards is None:
            self.fallback = True
            return
        # Native's original custody validator still checks every inner read.
        # Pin its control storage too, without traversing Session/Work locks.
        guards += (_make_storage_guard(native.__dict__, 'mapping'),
            _make_storage_guard(native.combat, 'attributes',
                tuple(field.name for field in fields(native.combat))))
        if scene_owner is None:
            self.local_frame = (self.game.grid, self.game.round_number, self.game.rng.getstate())
        else:
            self.stack.enter_context(_actual_frame_observation(self.game,
                'foreign_fog_visibility_observation_changed'))
            self.body = _OBSERVATION.get()
        self.native, self.guards = native, guards

    def _check(self, *, final=False):
        from game_botanical_scene_elapsed import _ACTIVE
        if _ACTIVE.get() is not self.native:
            raise ValueError('foreign_fog_visibility_native_owner_changed')
        if self.local_frame is None:
            self.body.read(self.game)
        else:
            from game_botanical_support_actions import _OBSERVATION
            grid, round_number, rng_state = self.local_frame
            if (getattr(self.game, '_botanical_scene_owner', None) is not None
                    or _OBSERVATION.get() is not None or self.game.grid is not grid
                    or self.game.round_number != round_number or self.game.rng.getstate() != rng_state):
                raise ValueError('foreign_fog_visibility_observation_changed')
        try:
            unchanged = all(guard.unchanged() for guard in self.guards)
        except (AttributeError, RuntimeError, TypeError):
            unchanged = False
        if not unchanged:
            raise ValueError('foreign_fog_visibility_observation_changed')
        # The complete Program proof is fresh at both boundaries. Its compiled
        # raw graph is checked above between them; all other Native checks stay
        # fresh on each call, including Source/Game/Work/roster registration.
        self.native._identity() if final else self.native._identity(source=False)

    def read(self, context, supplied, *, observer=None, target=None):
        roster = self._same_inputs(context, supplied, observer, target)
        if self.guards is None and not self.fallback:
            self._start()
        if self.fallback:
            return _fresh_context_fog_ray_tests(context, roster, observer=observer, target=target)
        self._check()
        if self.queries is _UNREAD:
            self.queries = _fresh_context_fog_ray_tests(context, roster, observer=observer, target=target)
            self._check()
        return self.queries


@contextmanager
def visibility_fog_observation(game, roster):
    """Observe one authored battle visibility call, preserving lazy reads."""
    if game.botanical_context is None:
        yield
        return
    if getattr(game, '_botanical_scene_owner', None) is None:
        from game_botanical_scene_elapsed import _ACTIVE
        if not _local_combat_frame(_ACTIVE.get(), game):
            yield
            return
    with ExitStack() as stack:
        observation = _VisibilityFog(game, roster, stack)
        token = _VISIBILITY.set(observation)
        try:
            yield
            if observation.guards is not None:
                observation._same_inputs(observation.context, observation.roster, None, None)
                observation._check(final=True)
        finally:
            _VISIBILITY.reset(token)
            observation.active = False


def _roster(game, supplied):
    rows = tuple(supplied)
    if (len(rows) != len(game.units) or len({row.id for row in rows}) != len(rows)
            or any(game.units.get(row.id) is not row for row in rows)):
        raise ValueError('foreign_fog_complete_actual_roster_required')
    return rows


def _source_rows(game):
    from game_botanical_scene_elapsed import (
        _ACTIVE, _game_owner, actual_current_source_areas, local_source_areas,
        require_native_timer,
    )
    owner = _game_owner(game)
    if owner is None:
        if _ACTIVE.get() is not None:
            raise ValueError('foreign_fog_actual_registered_game_required')
        # Ordinary local/sandbox behavior remains local. This fallback cannot
        # enumerate a foreign source or grant a measured campaign owner.
        return None, tuple((source, area) for source in game.units.values()
                           for area in source.area_effects if area.ability_id == 'fog_cloud')
    owner._identity()
    if (owner.combat is not None and game is owner.combat.game
            and owner.combat.source_sha256 is None):
        rows = local_source_areas(game)
    elif game is owner.current_game or owner.combat is not None and game is owner.combat.game:
        rows = actual_current_source_areas(game)
    else:
        timer = require_native_timer(game)
        if timer is None or timer.game is not game:
            raise ValueError('foreign_fog_actual_room_timer_required')
        rows = local_source_areas(game)
    return owner, tuple((source, area) for source, area in rows if area.ability_id == 'fog_cloud')


def _room_energy_blocks(game):
    """Actual room solids only; the absent caster is never an obstacle observer.

    Full Support's observer-free area query reads the real mechanical-cover
    map and actual runtime bodies. It creates neither a synthetic Unit nor a
    geometry DTO admitted as a body. The existing kernel owns ray intersection.
    """
    from adventure.botanical_runtime_bodies import runtime_body_facts
    actor = next((unit for unit in game.units.values() if unit.controller != 'scenery'), None)
    if actor is not None:
        _, body, others = runtime_body_facts(game, actor)
        bodies = {row.id: row for row in (body, *others)}
    else:
        from game_authored_object_measured import _projection_type, measured_object_body, validate_measured_object_records
        if game.units:
            validate_measured_object_records(game)
        bodies = {}
        for unit in game.units.values():
            if type(unit) is not _projection_type():
                raise ValueError('foreign_fog_actual_empty_room_solids_required')
            body = measured_object_body(game, unit)
            if body is not None:
                bodies[body.id] = body
    from game_botanical_support_actions import _obstacles
    return tuple(box for degree, boxes in _obstacles(game, None, None, bodies)
                 if degree == 'total' for box in boxes)


def fog_ray_tests(game):
    """Fresh read-only cloud queries for the exact actual local Game.

    Foreign references supply source identity/Concentration and fixed area
    origin only. Their position, feet, eyes and cover caches are never read.
    Returned mathematical queries are synchronous read results, not owners or
    permission to reuse a retired Work, move a body or advance an effect clock.
    """
    if game.botanical_context is None:
        raise ValueError('foreign_fog_measured_context_required')
    roster = _roster(game, game.units.values())
    owner, rows = _source_rows(game)
    from adventure.botanical_spell_volumes import fog_ray_test, _fog_volume, _fog_ray_query
    queries = []
    blocks = None
    for source, area in rows:
        if game.units.get(source.id) is source:
            # Keep the exact old local source/obstacle policy. Existing Support
            # scope supplies real support-top feet where that scope is active.
            queries.append(fog_ray_test(game.botanical_context, source, area, roster))
            continue
        if (owner is None or owner.units().get(source.id) is not source
                or game.units.get(source.id) is not None
                or not any(actual is area for actual in source.area_effects)
                or source.dead or source.hp <= 0
                or source.concentrating_ability != 'fog_cloud'
                or source.concentration_rounds_left <= 0):
            raise ValueError('foreign_fog_actual_live_retained_source_required')
        # The registry already proves exact original room/encounter/SHA origin.
        # Build no current body for this source, even if it owns real resources.
        if blocks is None:
            blocks = _room_energy_blocks(game)
        queries.append(_fog_ray_query(_fog_volume(game.botanical_context, source.id, area), blocks))
    return tuple(queries)


def context_fog_ray_tests(context, supplied, *, observer=None, target=None):
    """Bridge measured sight to exact owners or the current guarded observation.

    Context equality and copied rosters cannot select an owner. Only an exact
    registered current/combat/detached context or existing Support scope can.
    Without any such campaign owner, preserve the original local-only reader.
    """
    observation = _VISIBILITY.get()
    if observation is not None and context is observation.context:
        return observation.read(context, supplied, observer=observer, target=target)
    return _fresh_context_fog_ray_tests(context, supplied, observer=observer, target=target)


def _fresh_context_fog_ray_tests(context, supplied, *, observer=None, target=None):
    roster = tuple(supplied)
    from game_botanical_scene_elapsed import _ACTIVE
    owner = _ACTIVE.get()
    game = None
    if owner is not None:
        owner._identity()
        candidates = (owner.current_game, owner.party_simulation,
                      owner.combat.game if owner.combat is not None else None,
                      *(row.game for row in owner.timer_frames.values()))
        matches = [actual for actual in candidates if actual is not None
                   and actual.botanical_context is context]
        matches = list({id(actual): actual for actual in matches}.values())
        if len(matches) == 1:
            game = matches[0]
        elif (not matches and owner.work.game is not None
              and owner.work.game.botanical_context is context
              and not any(scene.location == context.location for scene in owner.program.measured_scenes)):
            # Historical arena setup reads its actual local roster before the
            # transaction binds combat custody. It has no retained room source.
            _roster(owner.work.game, roster)
        else:
            raise ValueError('foreign_fog_exact_actual_context_required')
    else:
        from game_botanical_support_actions import _scoped_game
        game = _scoped_game(context.geometry)
        if game is not None and game.botanical_context is not context:
            raise ValueError('foreign_fog_exact_actual_context_required')
    if game is None:
        from adventure.botanical_spell_volumes import fog_ray_test
        return tuple(fog_ray_test(context, source, area, roster)
                     for source in roster for area in source.area_effects
                     if area.ability_id == 'fog_cloud')
    _roster(game, roster)
    if any(unit is not None and game.units.get(unit.id) is not unit for unit in (observer, target)):
        raise ValueError('foreign_fog_actual_sight_participant_required')
    return fog_ray_tests(game)


def measured_floor_visible(game, observer, cell):
    """Actual-room floor sight; a detached Native gets no Support forecast body.

    Fog Cloud p133 / Vision and Light, rules/SRD_CC_v5.2.pdf. This is an
    observation of the actual observer at its current feet, never a forecast
    endpoint, navigation permission or a replacement for clear-path targeting.
    Support forecasts retain their original separately supplied body samples.
    """
    roster = _roster(game, game.units.values())
    if game.units.get(observer.id) is not observer:
        raise ValueError('foreign_fog_actual_sight_participant_required')
    if (type(cell) is not tuple or len(cell) != 2
            or any(type(value) is not int for value in cell)):
        raise ValueError('foreign_fog_actual_floor_cell_required')
    # Establish exact registered room custody even when a condition/light
    # check will return early. The reader cannot mint a detached frame.
    fog = fog_ray_tests(game)
    from adventure.botanical_sight import floor_point, sight_points, obstacles, _hits
    point = floor_point(game.botanical_context, cell)
    if (set(observer.conditions) & {'blinded', 'unconscious'}
            or cell in observer.unlit_cells):
        return False
    blocks = tuple(box for degree, boxes in obstacles(
        game.botanical_context, observer, None, roster)
        if degree == 'total' for box in boxes)
    return any(not any(_hits(start, point, box) for box in blocks)
               and ('blindsight' in observer.senses
                    or not any(test(start, point) for test in fog))
               for start in sight_points(game.botanical_context, observer))
