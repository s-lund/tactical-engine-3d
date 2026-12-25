"""Source-only quiet scene / Revivify consent bridge preparation.

Revivify p159, Touch p105, A Clear Path p106, Dead p180,
rules/SRD_CC_v5.2.pdf; see NOTICE. Root owns the separately proposed shared
joins. A pending caster copy owns deferred spell spending, never geometry.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, fields, is_dataclass, replace
from enum import Enum
import hashlib
import json
import math
import random
from types import BuiltinFunctionType, FunctionType
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class QuietSceneRevivalFrame(BaseModel):
    """Inert server Game receipt; never a durable consent or spatial grant."""

    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)
    version: Literal[1] = 1
    location: str
    encounter_id: str
    geometry_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    scene_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    native_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    state_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    caster_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    hero: str
    target: str
    death_event_id: str
    attempt_id: str
    decision_id: int = Field(strict=True)
    elapsed_rounds: int = Field(strict=True, ge=0)

    @field_validator('version', mode='before')
    @classmethod
    def exact_version(cls, value):
        if type(value) is not int:
            raise ValueError('quiet_revival_integer_receipt_version_required')
        return value


@dataclass(frozen=True)
class _Birth:
    work: object
    program: object
    game: object
    state: object
    rng: random.Random
    source_state: object
    caster: object
    target: object
    records: dict
    stamps: dict
    geometry_sha256: str
    source_sha256: str
    scene_sha256: str
    native_sha256: str
    initial_caster_sha256: str
    hero: str
    target_id: str


@dataclass(frozen=True)
class _Scope:
    work: object
    program: object
    owner: object
    game: object
    operation: str


_SCOPE = ContextVar('actual_quiet_scene_revival', default=None)
_RESTORE = ContextVar('admitted_quiet_scene_revival_restore', default=None)


@dataclass(frozen=True)
class QuietSceneReplaySource:
    """Server capture admitted by the existing canonical replay receipt only.

    The complete source projection and original portable poses are copied
    together. This is neither serialized consent nor a caller restore API.
    """

    spatial: dict
    portable: dict
    value_pin: str


def _source_replay_pin(spatial, portable):
    from game_c5_revivify_inventory_delta import _replay_fingerprint
    return _replay_fingerprint((spatial, portable))


def capture_quiet_scene_replay_source(game):
    """Called at the actual tactical capture while the genuine scope is live."""
    scope = _SCOPE.get()
    if scope is None:
        if getattr(game, '_quiet_revival_frame', None) is not None or getattr(game, '_quiet_revival_birth', None) is not None:
            raise ValueError('quiet_revival_actual_source_capture_scope_required')
        return None
    if scope.game is not game:
        return None  # Actual spatial elapsed consumers are not pending consent.
    _admit(scope)
    spatial_game, portable = deepcopy((scope.owner.game, scope.owner._portable))
    spatial = spatial_game.__dict__
    return QuietSceneReplaySource(spatial, portable, _source_replay_pin(spatial, portable))


def preflight_quiet_scene_replay_source(game, source, state):
    """Read-only preflight, before the canonical seam replaces State or Game."""
    if source is None:
        return
    from game_botanical_scene_runtime import _SceneOwner
    from game_c5_revivify_inventory_delta import _replay_fingerprint
    scope = _SCOPE.get()
    if (scope is None or scope.game is not game or type(source) is not QuietSceneReplaySource
            or source.value_pin != _source_replay_pin(source.spatial, source.portable)):
        raise ValueError('quiet_revival_genuine_canonical_source_capture_required')
    scope.owner._identity()
    captured = source.spatial.get('_botanical_scene_owner')
    if (type(captured) is not _SceneOwner or captured.game.__dict__ is not source.spatial
            or captured.work.game is not captured.game
            or captured.work.state.package_id != scope.program.id
            or _restore_state_pin(captured.work.state) != _restore_state_pin(state)
            or _replay_fingerprint(captured.program) != _replay_fingerprint(scope.program)
            or set(source.portable) != set(state.party.units)
            or any(row[0] is not captured.work.state.party.units.get(key)
                   for key, row in source.portable.items())
            or captured.location != scope.owner.game.botanical_context.location
            or captured.encounter_id != scope.owner.encounter.id
            or captured.source_sha256 != scope.owner.game._botanical_scene_owner.source_sha256):
        raise ValueError('quiet_revival_exact_source_and_portable_baseline_required')


def _reattach_nodes(captured, current, memo):
    """Pair an already value-admitted tree with its actual restored owners.

    Preserve aliases as well as values. No arbitrary differently shaped graph
    or copied resource owner may become an actual current reference.
    """
    if captured is None or type(captured) in (str, bool, int, float):
        return
    old = memo.get(id(captured))
    if old is not None:
        if old is not current:
            raise ValueError('quiet_revival_restore_alias_mismatch')
        return
    if type(captured) is not type(current):
        raise ValueError('quiet_revival_restore_owner_type_mismatch')
    memo[id(captured)] = current
    if isinstance(captured, (Enum, FunctionType, BuiltinFunctionType, type)):
        if captured is not current:
            raise ValueError('quiet_revival_actual_source_callable_required')
    elif isinstance(captured, BaseModel):
        if set(captured.__dict__) != set(current.__dict__):
            raise ValueError('quiet_revival_restore_model_shape_mismatch')
        for key in type(captured).model_fields:
            _reattach_nodes(getattr(captured, key), getattr(current, key), memo)
    elif type(captured) is dict:
        if set(captured) != set(current):
            raise ValueError('quiet_revival_restore_table_shape_mismatch')
        for key in captured:
            _reattach_nodes(captured[key], current[key], memo)
    elif type(captured) in (list, tuple):
        if len(captured) != len(current):
            raise ValueError('quiet_revival_restore_sequence_shape_mismatch')
        for old_row, actual in zip(captured, current, strict=True):
            _reattach_nodes(old_row, actual, memo)
    elif is_dataclass(captured):
        for field in fields(captured):
            _reattach_nodes(getattr(captured, field.name), getattr(current, field.name), memo)
    elif type(captured) in (set, frozenset):
        if captured != current:
            raise ValueError('quiet_revival_restore_set_value_mismatch')
    elif hasattr(captured, '__dict__'):
        _reattach_nodes(captured.__dict__, current.__dict__, memo)


def rebind_quiet_scene_after_canonical_restore(game, receipt):
    """Inside the sole admitted restore, after its State/ack/RNG restoration.

    This changes only the actual spatial projection and pending birth pointers;
    canonical replay retains sole ownership of resource/RNG restoration.
    """
    source = receipt.quiet_scene_source
    if source is None:
        return
    from game_botanical_quiet import rebind_quiet_geometry_after_revival_restore
    from game_c5_revivify_inventory_delta import _replay_fingerprint
    scope = _SCOPE.get()
    if (scope is None or scope.game is not game
            or getattr(scope.work, '_revival_restore_receipt', None) is not receipt
            or type(source) is not QuietSceneReplaySource
            or source.value_pin != _source_replay_pin(source.spatial, source.portable)):
        raise ValueError('quiet_revival_actual_admitted_restore_required')
    captured = source.spatial['_botanical_scene_owner']
    work = scope.work
    if (_restore_state_pin(captured.work.state) != _restore_state_pin(work.state)
            or _replay_fingerprint(captured.program) != _replay_fingerprint(scope.program)
            or work.rng.getstate() != receipt.rng_state or game.rng is not work.rng
            or work.game is not scope.owner.game or work.revival_game is not game):
        raise ValueError('quiet_revival_canonical_values_and_current_owners_required')
    memo = {id(captured.work): work, id(captured.game): scope.owner.game,
            id(captured.work.rng): work.rng,
            id(captured.work.revival_game): game}
    _reattach_nodes(captured.work.state, work.state, memo)
    _reattach_nodes(captured.program, scope.program, memo)
    spatial, portable = deepcopy((source.spatial, source.portable), memo)
    birth = getattr(game, '_quiet_revival_birth', None)
    if birth is not None:
        if type(birth) is not _Birth or scope.operation != 'offer':
            raise ValueError('quiet_revival_exact_offer_restore_required')
        birth = replace(birth, work=work, program=scope.program, game=game,
            state=work.state, rng=work.rng, caster=game.units[birth.hero],
            target=work.state.party.units[birth.target_id],
            records=work.state.party.records, stamps=work.state.native_corpse_stamps)
    token = _RESTORE.set((scope, receipt, spatial, portable))
    try:
        rebind_quiet_geometry_after_revival_restore(scope.owner, game, receipt, spatial, portable)
    finally:
        _RESTORE.reset(token)
    if birth is not None:
        game._quiet_revival_birth = birth
    _admit(scope)


def validate_quiet_replay_attachment(owner, game, receipt, spatial, portable):
    """Reject a direct/arbitrary projection API outside the admitted callback."""
    admitted = _RESTORE.get()
    if (admitted is None or admitted[0] is not _SCOPE.get()
            or admitted[0].owner is not owner or admitted[0].game is not game
            or admitted[1] is not receipt or admitted[2] is not spatial
            or admitted[3] is not portable
            or getattr(owner.work, '_revival_restore_receipt', None) is not receipt):
        raise ValueError('quiet_revival_actual_canonical_reattachment_required')


def _values(value):
    """All closed model fields, including excluded fields; no storage extras.

    Pydantic field-set bookkeeping is not a saved gameplay value. Actual
    resource/geometry references are checked separately, rather than hashed.
    """
    if value is None or type(value) in (str, bool, int):
        return value
    if isinstance(value, Enum):
        return ['enum', type(value).__qualname__, _values(value.value)]
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError('quiet_revival_finite_value_required')
        return ['float', value]
    if isinstance(value, BaseModel):
        if (set(value.__dict__) != set(type(value).model_fields)
                or value.__pydantic_extra__ or value.__pydantic_private__):
            raise ValueError('quiet_revival_closed_model_storage_required')
        return ['model', type(value).__module__, type(value).__qualname__,
                _values(value.__dict__)]
    if type(value) is dict:
        return ['dict', [[_values(key), _values(value[key])] for key in
                         sorted(value, key=lambda key: (type(key).__name__, repr(key)))]]
    if type(value) in (list, tuple):
        return [type(value).__name__, [_values(row) for row in value]]
    if type(value) in (set, frozenset):
        rows = [_values(row) for row in value]
        return [type(value).__name__, sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))]
    raise ValueError('quiet_revival_closed_value_required')


def _pin(value):
    return hashlib.sha256(json.dumps(_values(value), sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def _state_pin(state):
    portable = state.model_copy(deep=True)
    # The genuine current CAS/fork owns these; replay never adopts an old one.
    portable.instance_id, portable.revision, portable.messages = 'current-owner', 0, []
    return _pin(portable)


def _restore_state_pin(state):
    restored = state.model_copy(deep=True)
    # Match the existing canonical restore's exact caller CAS/fork boundary.
    # Unlike a new-intent receipt, replay retains the actual message values.
    restored.instance_id, restored.revision = 'current-owner', 0
    return _pin(restored)


def _copy_caster(source):
    caster = source.model_copy(deep=True)
    caster.action_available = True
    caster.extra_action = caster.leveled_spell_this_turn = False
    return caster


def _frame_pins(owner):
    from adventure.botanical_scene_positions import source_fingerprints
    owner._identity()
    context = owner.game.botanical_context
    geometry, source = source_fingerprints(owner.program, owner.work.state,
        location=context.location, encounter_id=context.encounter_id,
        geometry=context.geometry)
    return geometry, source, _pin(owner.receipt), _pin(owner._native)


def _native_preflight(state):
    from game_c5_revivify import NativeCorpseStamp, matches_stamp
    _values(state)
    for key, stamp in state.native_corpse_stamps.items():
        unit, record = state.party.units.get(key), state.party.records.get(key)
        if (type(stamp) is not NativeCorpseStamp or unit is None or record is None
                or key != stamp.unit_id or not matches_stamp(stamp, unit, record)):
            raise ValueError('quiet_revival_actual_native_stamp_required')


def _check_game(scope):
    from game import GameSession
    from consumables import ConsumableStock
    owner, work, game = scope.owner, scope.work, scope.game
    owner._identity()
    if (owner.work is not work or owner.program is not scope.program
            or work.game is not owner.game or work.revival_game is not game
            or type(game) is not GameSession or game is owner.game
            or game.botanical_context is not None or game.rng is not work.rng
            or game._revival_records is not work.state.party.records
            or game._native_corpse_stamps is not work.state.native_corpse_stamps
            or not isinstance(game.consumable_stock, ConsumableStock)
            or set(game.units) != set(work.state.party.units)
            or set(game.consumable_stock.characters) != set(work.state.party.records)
            or any(game.consumable_stock.characters[key] is not record
                   for key, record in work.state.party.records.items())):
        raise ValueError('quiet_revival_actual_pending_and_spatial_owners_required')
    return owner.portable_state()


def _admit(scope, *, completed_refusal=False):
    if completed_refusal and scope.operation != 'refuse':
        raise ValueError('quiet_revival_completed_refusal_projection_required')
    from game_c5_revivify import RevivalAttempt
    portable = _check_game(scope)
    game = scope.game
    birth = getattr(game, '_quiet_revival_birth', None)
    frame = getattr(game, '_quiet_revival_frame', None)
    if type(birth) is _Birth:
        if (scope.operation != 'offer' or frame is not None or birth.work is not scope.work
                or birth.program is not scope.program or birth.game is not game
                or birth.state is not scope.work.state or birth.rng is not scope.work.rng
                or birth.records is not scope.work.state.party.records
                or birth.stamps is not scope.work.state.native_corpse_stamps
                or _state_pin(portable) != _state_pin(birth.source_state)
                or _pin(birth.caster) != birth.initial_caster_sha256):
            raise ValueError('quiet_revival_genuine_offer_birth_required')
        hero, target = birth.hero, birth.target_id
        expected = (birth.geometry_sha256, birth.source_sha256,
                    birth.scene_sha256, birth.native_sha256)
    elif type(frame) is QuietSceneRevivalFrame and birth is None:
        _values(frame)
        QuietSceneRevivalFrame.model_validate(frame.model_dump())
        if (scope.operation not in {'accept', 'refuse'} or
                _state_pin(portable) != frame.state_sha256 or
                portable.elapsed_rounds != frame.elapsed_rounds):
            raise ValueError('quiet_revival_current_sealed_state_required')
        hero, target = frame.hero, frame.target
        expected = (frame.geometry_sha256, frame.source_sha256,
                    frame.scene_sha256, frame.native_sha256)
        attempt = game._decision_data.get('attempt')
        if completed_refusal:
            if (game.pending_decision is not None or type(game._decision_data) is not dict
                    or game._decision_data):
                raise ValueError('quiet_revival_completed_refusal_projection_required')
        elif (type(attempt) is not RevivalAttempt or game.pending_decision is None
                or (attempt.caster_id, attempt.target_id, attempt.death_event_id,
                    attempt.attempt_id, game.pending_decision.id) !=
                    (hero, target, frame.death_event_id, frame.attempt_id, frame.decision_id)):
            raise ValueError('quiet_revival_exact_pending_attempt_and_caster_required')
        if (_pin(game.units.get(hero)) != frame.caster_sha256
                or _pin(_copy_caster(portable.party.units[hero])) != frame.caster_sha256):
            raise ValueError('quiet_revival_exact_pending_attempt_and_caster_required')
    else:
        raise ValueError('quiet_revival_typed_server_offer_required')
    if (expected != _frame_pins(scope.owner) or hero == target
            or game.units.get(hero) is scope.work.state.party.units.get(hero)
            or any(game.units.get(key) is not unit for key, unit in
                   scope.work.state.party.units.items() if key != hero)):
        raise ValueError('quiet_revival_actual_resource_and_scene_references_required')
    return hero, target


def validate_quiet_pending_transition(owner, expected, replacement):
    """Called only by the actual active owner's explicit transition method."""
    scope = _SCOPE.get()
    if (scope is None or scope.owner is not owner or scope.work is not owner.work
            or scope.program is not owner.program or owner.work.revival_game is not expected):
        raise ValueError('quiet_revival_actual_transition_scope_required')
    if replacement is scope.game and expected is None and scope.operation == 'offer':
        birth = getattr(replacement, '_quiet_revival_birth', None)
        if type(birth) is not _Birth or birth.work is not owner.work or birth.game is not replacement:
            raise ValueError('quiet_revival_genuine_offer_birth_required')
    elif replacement is None and expected is scope.game and scope.operation in {'accept', 'refuse'}:
        if expected.pending_decision is not None:
            raise ValueError('quiet_revival_decision_must_finish_before_retirement')
    else:
        raise ValueError('quiet_revival_pending_transition_refused')


def scoped_quiet_scene_touch_reason(game, caster, target):
    """Return (handled, reason); only the actual spatial Game supplies touch.

    This executes after unchanged native/deadline/material/consent guards.
    An inert pending marker outside its actual scope cannot grant geometry.
    """
    marked = (getattr(game, '_quiet_revival_birth', None) is not None or
              getattr(game, '_quiet_revival_frame', None) is not None)
    scope = _SCOPE.get()
    if scope is None or scope.game is not game:
        if marked:
            raise ValueError('quiet_revival_actual_source_touch_scope_required')
        return False, None
    completed_refusal = scope.operation == 'refuse' and game.pending_decision is None
    hero, target_id = _admit(scope, completed_refusal=completed_refusal)
    if completed_refusal:
        # The genuine consumer cleared this decision before its read view.
        # This terminal projection can only disable; it grants no touch.
        return True, 'This revival attempt has finished.'
    if caster is not game.units[hero] or target is not game.units.get(target_id):
        return True, 'Respond only to this revival attempt.'
    spatial = scope.owner.game
    return True, _scene_touch_reason(spatial, spatial.units[hero], spatial.units[target_id])


def _scene_touch_reason(spatial, caster, target):
    from game_c5_revivify_measured import measured_revivify_touch_reason
    # The admitted quiet scope maps its pending caster to the exact spatial
    # Game Unit before this call. Support's current Source/body checks own
    # geometry; the pending payment copy never owns physical support.
    return measured_revivify_touch_reason(spatial, caster, target)


def _normalized_offer_state(birth):
    """Exact existing non-rest District publication normalization, not a refill.

    The scoped seam checks the complete result. No differing field is ignored.
    This projection must track that actual shared commit point deliberately.
    """
    from adventure.resources import stand_outside_combat
    state = birth.source_state.model_copy(deep=True)
    for key, record in state.party.records.items():
        unit = state.party.units[key]
        record.hp_max_reduction = unit.hp_max_reduction
        spells, hunter, mastery, revision = (unit.spell_rest_pending, unit.hunter_rest_pending,
                                            unit.mastery_rest_pending, unit.spell_choice_revision)
        stand_outside_combat(unit)
        if spells and unit.spell_choice_revision == revision:
            unit.spell_rest_pending = False
            unit.spell_choice_revision += 1
        if hunter:
            unit.hunter_rest_pending = False
        if mastery and unit.mastery_rest_pending and revision == (
                birth.source_state.party.units[key].spell_choice_revision):
            unit.mastery_rest_pending = False
            unit.spell_choice_revision += 1
    return state


def seal_quiet_scene_revival(work, program):
    """Root's actual post-normalization, pre-view/prepublication seam only.

    A genuine initial birth pins the old copy, complete State and all owners.
    Replace only the unpublished caster copy from the actual normalized source;
    no resources or geometry are written back from a stale Game.
    """
    from game_c5_revivify import RevivalAttempt
    game = work.revival_game
    birth = getattr(game, '_quiet_revival_birth', None) if game is not None else None
    if birth is None:
        return  # Legacy quiet and already sealed offers retain their behavior.
    if (type(birth) is not _Birth or birth.work is not work or birth.program is not program
            or birth.game is not game or birth.state is not work.state
            or birth.rng is not work.rng or game.rng is not work.rng
            or birth.records is not work.state.party.records
            or birth.stamps is not work.state.native_corpse_stamps
            or game.units.get(birth.hero) is not birth.caster
            or game.units.get(birth.target_id) is not birth.target
            or birth.target is not work.state.party.units[birth.target_id]
            or _pin(birth.caster) != birth.initial_caster_sha256
            or _state_pin(work.state) != _state_pin(_normalized_offer_state(birth))):
        raise ValueError('quiet_revival_actual_normalized_publication_required')
    attempt = game._decision_data.get('attempt')
    stamp = work.state.native_corpse_stamps.get(birth.target_id)
    if (type(attempt) is not RevivalAttempt or game.pending_decision is None
            or attempt.caster_id != birth.hero or attempt.target_id != birth.target_id
            or stamp is None or attempt.death_event_id != stamp.death_event_id):
        raise ValueError('quiet_revival_actual_native_pending_attempt_required')
    caster = _copy_caster(work.state.party.units[birth.hero])
    frame = QuietSceneRevivalFrame(location=work.state.location,
        encounter_id=game.arena_encounter_id, geometry_sha256=birth.geometry_sha256,
        source_sha256=birth.source_sha256, scene_sha256=birth.scene_sha256,
        native_sha256=birth.native_sha256, state_sha256=_state_pin(work.state),
        caster_sha256=_pin(caster), hero=birth.hero, target=birth.target_id,
        death_event_id=attempt.death_event_id, attempt_id=attempt.attempt_id,
        decision_id=game.pending_decision.id, elapsed_rounds=work.state.elapsed_rounds)
    game.units[birth.hero] = caster
    game._quiet_revival_frame = frame
    del game._quiet_revival_birth


@contextmanager
def _dispatch_scope(scope):
    if _SCOPE.get() is not None:
        raise ValueError('quiet_revival_nested_scope_refused')
    token = _SCOPE.set(scope)
    try:
        yield
    finally:
        _SCOPE.reset(token)


def quiet_scene_revivify(work, intent, program):
    """Handled measured service, or False for unchanged ordinary quiet behavior."""
    from game_botanical_quiet import current_quiet_geometry_owner
    owner = current_quiet_geometry_owner(work, program)
    if owner is None:
        if any(row.location == work.state.location for row in program.measured_scenes):
            raise ValueError('quiet_revival_actual_current_scene_owner_required')
        return False
    from game import GameSession
    from consumables import ConsumableStock
    from models import CastAction, DecideAction
    from game_c5_revivify_inventory_delta import revival_dispatch
    if work.state.mode != 'explore':
        raise ValueError('Revivify here requires exploration.')
    _native_preflight(work.state)
    if intent.operation == 'offer':
        if work.revival_game is not None or intent.attempt_id is not None:
            raise ValueError('Finish the current spirit decision first.')
        # Freeze after the genuine stock-derived projection used by _cast.
        # This is the actual spatial Game and exact Record stock, not a copy.
        owner.game._refresh_consumables()
        portable = owner.portable_state()
        if intent.hero not in portable.party.units or intent.target not in portable.party.units:
            raise ValueError('Choose heroes in this expedition.')
        game = GameSession(random.Random(0))
        game.clear_arena()
        game.rng = work.rng
        game.units = dict(work.state.party.units)
        caster = _copy_caster(portable.party.units[intent.hero])
        game.units[caster.id] = caster
        game.consumable_stock = ConsumableStock({}, list(work.state.party.records.values()))
        game._bind_revival_authority(work.state.party.records,
            elapsed_rounds=work.state.elapsed_rounds,
            corpse_stamps=work.state.native_corpse_stamps, quiet=True)
        game.selected_unit_id, game.active_side = caster.id, 'player'
        # An inert source identity helps the sealed receipt; context stays None.
        game.arena_encounter_id = owner.encounter.id
        geometry, source, scene, native = _frame_pins(owner)
        game._quiet_revival_birth = _Birth(work, program, game, work.state, work.rng,
            portable, caster, work.state.party.units[intent.target],
            work.state.party.records, work.state.native_corpse_stamps,
            geometry, source, scene, native, _pin(caster), intent.hero, intent.target)
        scope = _Scope(work, program, owner, game, 'offer')
        with _dispatch_scope(scope):
            owner.set_pending_revival(None, game)
            _admit(scope)
            with revival_dispatch(work, program, game, quiet=True):
                game.apply(CastAction(unit_id=caster.id, ability_id='revivify', target_id=intent.target))
        return True
    game = work.revival_game
    scope = _Scope(work, program, owner, game, intent.operation)
    with _dispatch_scope(scope):
        hero, target = _admit(scope)
        frame = game._quiet_revival_frame
        if (intent.hero != hero or intent.target != target or intent.attempt_id != frame.attempt_id):
            raise ValueError('Respond only to this revival attempt.')
        reason = _scene_touch_reason(owner.game, owner.game.units[hero], owner.game.units[target])
        if reason:
            raise ValueError(reason)
        game._revival_clock_origin = work.state.elapsed_rounds
        with revival_dispatch(work, program, game, quiet=True):
            game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=intent.operation))
        if intent.operation == 'accept':
            from adventure import district_services as services
            for _r in (3, 4, 5, 6):
                setattr(work.state.party.units[hero], f'spell_slots_{_r}', getattr(game.units[hero], f'spell_slots_{_r}'))
            work.revived_this_intent.add(target)
            for key in (hero, target):
                unit, record = work.state.party.units[key], work.state.party.records[key]
                record.hp, record.hp_max = unit.hp, unit.hp_max
            work.notes.append(f'{work.state.party.units[target].name} returns to life with 1 Hit Point.')
            services.elapse(work.state, 1, work.rng)
            owner.synchronize_elapsed()
        owner.set_pending_revival(game, None)
    return True
