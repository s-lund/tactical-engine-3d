"""Source-owned object Burning preparation, with no second HP or clock owner.

Fireball p131, Area of Effect p177, Breaking Objects/Burning p178,
rules/SRD_CC_v5.2.pdf; see NOTICE. The user approved one 1d4 Fire tick per
elapsed game round, including quiet time, instead of an object's own turn.
Root owns the actual State/save, shared clock, spell and damage integrations.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field, model_validator

if TYPE_CHECKING:
    from adventure.candidate_v6 import AuthoredObject, Encounter
    from adventure.botanical_scene_declarations import MeasuredObjectDeclaration
    from adventure.composition_current import Program
    from adventure.district import Work
    from adventure.district_state import State


class AuthoredObjectBurning(BaseModel):
    """Only ignition/cursor metadata; nesting under the actual HP row is required."""
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True,
                              revalidate_instances='always', allow_inf_nan=False)
    ignited_round: int = Field(ge=0)
    last_tick_round: int = Field(ge=0)

    @model_validator(mode='after')
    def ordered_clock(self):
        if self.last_tick_round < self.ignited_round:
            raise ValueError('object_burning_cursor_precedes_ignition')
        return self


@dataclass(frozen=True)
class _Source:
    definition: AuthoredObject
    placement: MeasuredObjectDeclaration
    encounter: Encounter


def _actual_state(program, state):
    from adventure.composition_current import Program
    from adventure.district_state import State
    if (type(program) is not Program or type(state) is not State
            or state.package_id != program.id
            or type(state.authored_objects) is not dict
            or type(state.mode) is not str or state.mode not in {'explore', 'combat', 'defeated'}
            or type(state.elapsed_rounds) is not int or state.elapsed_rounds < 0):
        raise ValueError('object_burning_actual_program_state_required')
    rows = {row.id: row for row in program.authored_objects}
    if len(rows) != len(program.authored_objects) or set(rows) != set(state.authored_objects):
        raise ValueError('object_burning_complete_source_table_required')
    return rows


def _actual_work(program, work):
    from adventure.district import Work
    from random import Random
    if type(work) is not Work or type(work.rng) is not Random:
        raise ValueError('object_burning_actual_work_rng_required')
    return _actual_state(program, work.state)


def _record(state, key, *, installed=False):
    from adventure.botanical_state import AuthoredObjectState
    row = state.authored_objects.get(key)
    if type(row) is not AuthoredObjectState:
        raise ValueError('object_burning_actual_hp_owner_required')
    fields = AuthoredObjectState.model_fields
    if set(row.__dict__) != set(fields) or row.__pydantic_extra__:
        raise ValueError('object_burning_corrupt_hp_record')
    if installed and 'burning' not in fields:
        raise ValueError('object_burning_durable_field_not_installed')
    AuthoredObjectState.model_validate(row.model_dump(mode='python'))
    marker = getattr(row, 'burning', None)
    if marker is not None:
        if type(marker) is not AuthoredObjectBurning:
            raise ValueError('object_burning_actual_marker_required')
        AuthoredObjectBurning.model_validate(marker)
        if (set(marker.__dict__) != set(AuthoredObjectBurning.model_fields)
                or marker.__pydantic_extra__ or row.hp == 0
                or marker.last_tick_round > state.elapsed_rounds):
            raise ValueError('object_burning_invalid_retained_clock_or_hp')
    return row, marker


def _source(program, state, key):
    """Read actual package declarations, including when the party is elsewhere.

    Static body/deployment checks read the reviewed protocol, not current party
    coordinates. Fixed source geometry survives departure without relocating
    State or inventing a roster. Missing authoring declarations refuse.
    """
    from adventure import candidate_v6 as c6, candidate_v8 as c8
    rows = _actual_state(program, state)
    definition = rows.get(key)
    own = program.owner.get(key)
    package = next((p for p in program.packages if p.id == own), None)
    if (type(definition) is not c6.AuthoredObject or package is None
            or type(package.ir) is not c8.Candidate
            or not any(row is definition for row in package.ir.authored_objects)):
        raise ValueError('object_burning_actual_own_source_required')
    c6.AuthoredObject.model_validate(definition.model_dump(mode='python'))
    if type(definition.material) is not str or definition.material != 'wood':
        raise ValueError('object_burning_reviewed_wood_source_required')
    try:
        from adventure.botanical_scene_declarations import scene_declaration_issues
    except ImportError as error:
        raise ValueError('object_burning_source_geometry_not_installed') from error
    fields = c8.Candidate.model_fields
    if 'object_placements' not in fields or 'measured_scenes' not in fields:
        raise ValueError('object_burning_source_declarations_not_installed')
    ir = package.ir
    issues = scene_declaration_issues(scenes=ir.measured_scenes,
        placements=ir.object_placements, locations=ir.locations,
        encounters=ir.encounters, authored_objects=ir.authored_objects)
    if issues:
        raise ValueError('object_burning_invalid_source_geometry:' + issues[0])
    placement = next((p for p in ir.object_placements if p.object == key), None)
    encounter = next((e for e in program.encounters if e.id == definition.noise_encounter), None)
    container = next((c for c in program.containers if c.id == definition.container), None)
    if (placement is None or encounter is None or container is None
            or not any(e is encounter for e in ir.encounters)
            or not any(c is container for c in ir.containers)
            or placement.encounter != encounter.id
            or placement.location != definition.location
            or container.location != definition.location
            or definition.location not in {encounter.location, *encounter.noise_locations}
            or any(program.owner.get(k) != own for k in
                   (definition.location, definition.container, definition.noise_encounter))
            or definition.container not in state.containers
            or encounter.id not in state.encounters):
        raise ValueError('object_burning_source_body_owner_mismatch')
    row, _ = _record(state, key, installed=True)
    box = state.containers[definition.container]
    if (row.hp > definition.hp_max or (row.hp == 0) != (box.opened_by == 'damage')
            or box.opened_by in {'key', 'damage'} and box.status != 'open'):
        raise ValueError('object_burning_actual_hp_container_required')
    return _Source(definition, placement, encounter)


def validate_authored_object_burning(program: Program, state: State) -> None:
    """Load/admission boundary; invalid records are never normalized or repaired."""
    _actual_state(program, state)
    for key in sorted(state.authored_objects):
        _, marker = _record(state, key)
        if marker is not None:
            _source(program, state, key)


def _game_target(game, program, work, key):
    from game import GameSession
    from game_authored_object_attack import AuthoredObjectUnit, _ObjectOwner
    _actual_work(program, work)
    if not isinstance(game, GameSession):
        raise ValueError('object_burning_actual_game_required')
    owner = game._object_owner() if hasattr(game, '_authored_object_owner') else None
    target = game.units.get(key)
    if (type(owner) is not _ObjectOwner or owner.program is not program
            or owner.state is not work.state or work.game is not game
            or getattr(owner, 'burning_work', None) is not work
            or not isinstance(target, AuthoredObjectUnit)):
        raise ValueError('object_burning_actual_game_work_owner_required')
    source = _source(program, work.state, key)
    game._check_object_projection(target)
    expected = game._object_projection(key)
    fields = ('kind', 'controller', 'creature_type', 'position', 'footprint_w',
        'footprint_h', 'hp', 'hp_max', 'armor_class', 'damage_immunities',
        'damage_resistances', 'damage_vulnerabilities', 'object_damageable',
        'object_magical', 'object_unsecured', 'object_flammable', 'object_burning',
        'movement_mode', 'flight_altitude_feet', 'dead', 'speed_feet',
        'movement_max', 'movement_remaining', 'action_available', 'bonus_available',
        'reaction_available', 'recoverable_gear', 'granted_abilities',
        'feature_uses', 'spell_selection', 'spell_slots_1', 'spell_slots_1_max',
        'spell_slots_2', 'spell_slots_2_max', 'spell_slots_3', 'spell_slots_3_max',
        'conditions', 'status_sources', 'wild_shape_backup')
    if type(target) is not type(expected) or any(
            getattr(target, field) != getattr(expected, field) for field in fields):
        raise ValueError('object_burning_corrupt_projection_or_resources')
    placement = owner.placements.get(key)
    declared = source.placement
    if (placement is None or (target.position.x, target.position.y) !=
            (declared.position.x, declared.position.y)
            or (target.footprint_w, target.footprint_h) !=
               (declared.footprint_w, declared.footprint_h)):
        raise ValueError('object_burning_projection_source_body_mismatch')
    # A measured projection must retain the complete immutable body declaration.
    if getattr(game, 'botanical_context', None) is not None:
        from game_authored_object_measured import validate_measured_object_projection
        validate_measured_object_projection(game, target)
        live = target.measured_placement
        if (live.support_feet != declared.support_feet
                or live.foot_feet != declared.foot_feet
                or live.body_feet != declared.body_feet
                or live.solid != declared.solid
                or live.cover_degree != declared.cover_degree
                or live.target_sample_offset_feet != declared.target_sample_offset_feet):
            raise ValueError('object_burning_projection_source_body_mismatch')
    elif (declared.support_feet or declared.foot_feet or declared.body_feet != 5
            or target.position.z or target.flight_altitude_feet
            or target.movement_mode != 'ground'
            or (game.grid.width, game.grid.height) !=
               (source.encounter.width, source.encounter.height)
            or game.grid.heights or source.encounter.geometry.blocked_cells
            or any(surface.height_feet for surface in source.encounter.geometry.surfaces)):
        raise ValueError('object_burning_grid_cannot_flatten_measured_body')
    return target


def bind_authored_object_burning(game, program: Program, work: Work) -> None:
    """Bind the existing source owner to its actual current transaction Work.

    Root installs the optional Work reference on the existing _ObjectOwner and
    calls this after actual combat/action-round owner binding. No copied Work,
    second State or resource/clock table can substitute for these identities.
    """
    from dataclasses import replace
    from game import GameSession
    from game_authored_object_attack import _ObjectOwner
    _actual_work(program, work)
    if not isinstance(game, GameSession) or game.rng is not work.rng:
        raise ValueError('object_burning_actual_game_rng_required')
    owner = game._object_owner() if hasattr(game, '_authored_object_owner') else None
    if (type(owner) is not _ObjectOwner or owner.program is not program
            or owner.state is not work.state or work.game is not game):
        raise ValueError('object_burning_actual_game_work_owner_required')
    if 'burning_work' not in _ObjectOwner.__dataclass_fields__:
        raise ValueError('object_burning_actual_work_binding_not_installed')
    game._authored_object_owner = replace(owner, burning_work=work)


def _action_rng(game, work):
    if getattr(game, 'rng', None) is not work.rng:
        raise ValueError('object_burning_actual_game_rng_required')


def fireball_burning_candidates(game, program: Program, work: Work) -> tuple[str, ...]:
    """Source candidates only; actual Fireball energy membership is a later test.

    Existing own Source wood/fixed ground-object ownership is the Root-approved
    flammability adaptation. A kind, ordinary scenery flag or native Web cannot
    grant this property. The spell's actual volume still preflights every member.
    """
    _actual_work(program, work)
    validate_authored_object_burning(program, work.state)
    keys = []
    for key, definition in sorted(_actual_state(program, work.state).items()):
        row, marker = _record(work.state, key)
        if definition.location == work.state.location and row.hp and marker is None:
            _game_target(game, program, work, key)
            keys.append(key)
    return tuple(keys)


def ignite_fireball_objects(game, program: Program, work: Work, object_ids) -> None:
    """Actual spell-confirm hook, after its complete energy-volume preflight.

    Root must call this with the current actual volume's object IDs, never a
    public arbitrary-object ignition intent. This adapter grants no spell, spend,
    light, noise, area damage, reward or additional elapsed round.
    """
    _actual_work(program, work)
    _action_rng(game, work)
    if (type(object_ids) is not tuple or any(type(key) is not str for key in object_ids)
            or len(object_ids) != len(set(object_ids))):
        raise ValueError('object_burning_actual_unique_volume_ids_required')
    for key in object_ids:
        if _record(work.state, key)[0].hp == 0:
            raise ValueError('object_burning_destroyed_volume_target')
        _game_target(game, program, work, key)
    now = work.state.elapsed_rounds
    for key in object_ids:
        row, marker = _record(work.state, key, installed=True)
        if marker is None:
            _replace_marker(work.state, key,
                AuthoredObjectBurning(ignited_round=now, last_tick_round=now))
        # Only the actual source factory derives this disposable presentation
        # field. HP stays exclusively in the retained State row.
        game.units[key].object_burning = game._object_projection(key).object_burning


def _replace_marker(state, key, marker):
    row, _ = _record(state, key, installed=True)
    values = row.model_dump(mode='python')
    values['burning'] = marker
    state.authored_objects[key] = type(row).model_validate(values)


def tick_authored_object_burning(program: Program, work: Work, *, game=None) -> None:
    """Resolve each elapsed interval once, in stable round/object-ID order.

    Caller advances the actual clock, then invokes this inside that same Work
    before interval completion/light eligibility. No caller round/RNG/capability
    or replacement HP is accepted. Batched catch-up remains deterministic, but
    the shared party/light clock must use its real per-interval ordering.
    """
    _actual_work(program, work)
    validate_authored_object_burning(program, work.state)
    active = {key: marker for key in sorted(work.state.authored_objects)
              if (marker := _record(work.state, key)[1]) is not None}
    if not active:
        return
    # A current combat or authored action-round Game may project a local owner.
    # Revalidate all its live targets before the first die; remote fixed objects
    # use the same extracted State damage primitive without a made-up Game.
    game = work.game if game is None else game
    local = set()
    if game is not None:
        from game import GameSession
        if not isinstance(game, GameSession) or game is not work.game:
            raise ValueError('object_burning_actual_current_game_required')
        _action_rng(game, work)
        for key in active:
            definition = next(row for row in program.authored_objects if row.id == key)
            if definition.location == work.state.location:
                _game_target(game, program, work, key)
                local.add(key)
    try:
        from game_authored_object_attack import settle_authored_object_damage
    except ImportError as error:
        raise ValueError('object_burning_actual_damage_settlement_not_installed') from error
    from srd.dice import Dice
    now, dice = work.state.elapsed_rounds, Dice(work.rng)
    for interval in range(min(m.last_tick_round for m in active.values()) + 1, now + 1):
        for key in active:
            row, marker = _record(work.state, key, installed=True)
            if marker is None or marker.last_tick_round >= interval:
                continue
            amount = dice.roll(1, 4)
            if key in local:
                target = _game_target(game, program, work, key)
                game._hurt(target, amount, dice, damage_type='fire')
            else:
                settle_authored_object_damage(program, work.state, key, amount,
                                              damage_type='fire')
            current, marker = _record(work.state, key, installed=True)
            if current.hp:
                if marker is None:
                    raise ValueError('object_burning_damage_lost_live_marker')
                _replace_marker(work.state, key, AuthoredObjectBurning(
                    ignited_round=marker.ignited_round, last_tick_round=interval))
            elif marker is not None:
                raise ValueError('object_burning_damage_retained_destroyed_marker')
            elif key in local:
                game._remove_dead(key)  # Existing HP0/tombstone projection cleanup.


def elapse_authored_object_burning(program: Program, work: Work, rounds: int) -> None:
    """Actual Work clock adapter; Root joins ordinary callers to this seam.

    The existing service advances time/fuel/party effects. Object ticks run in
    that same interval before an owned-light caller's final eligibility check.
    They cannot depend on the party's timed-effect optimization. Combat mode is
    derived from the actual State, not a caller permission or second clock.
    """
    from adventure import district_services as services
    _actual_work(program, work)
    if type(rounds) is not int or rounds < 0:
        raise ValueError('object_burning_actual_nonnegative_duration_required')
    validate_authored_object_burning(program, work.state)
    if not rounds:
        return
    active = any(_record(work.state, key)[1] is not None
                 for key in work.state.authored_objects)
    if active:
        try:
            from adventure.district_services import elapse_party_and_fuel
        except ImportError as error:
            raise ValueError('object_burning_actual_interval_clock_not_installed') from error
        # Resolve missing adapters/current projections before consuming the
        # first interval. At a normally committed boundary cursors are current.
        tick_authored_object_burning(program, work)
    if not active:
        services.elapse(work.state, rounds, work.rng,
                        combat=work.state.mode == 'combat')
        return
    for _ in range(rounds):
        elapse_party_and_fuel(work.state, 1, work.rng,
                             combat=work.state.mode == 'combat')
        tick_authored_object_burning(program, work)
