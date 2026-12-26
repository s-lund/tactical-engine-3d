"""Source-owned quiet spells using the existing action-round protocol.

Fly p133, Mass Healing Word p148, Spellcasting p105 and Concentration p179,
rules/SRD_CC_v5.2.pdf; see NOTICE. Game owns targeting, payment and effects.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from typing import Annotated, Literal, TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from models import ArmAction, CastAction, DecideAction, GameAction, GameState, SettleCombatAction

if TYPE_CHECKING:
    from adventure.district import Work
    from game_botanical_quiet import QuietGeometryOwner
    from game_botanical_scene_elapsed import NativeElapsedOwner


QuietCastSpell = Literal['fly', 'mass_healing_word']


class _Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class QuietCastBegin(_Strict):
    type: Literal['quiet_cast_begin']
    hero: str = Field(min_length=1)
    ability_id: QuietCastSpell = 'fly'


class _RoundIntent(_Strict):
    transaction_id: str = Field(min_length=1)
    round_revision: Annotated[int, Field(strict=True, ge=0)]


class QuietCastContinue(_RoundIntent):
    type: Literal['quiet_cast_continue']
    action: GameAction
    playback_id: Annotated[int, Field(strict=True, ge=1)] | None = None
    playback_epoch: str | None = None


class QuietCastFinish(_RoundIntent):
    type: Literal['quiet_cast_finish']


class QuietCastCancel(_RoundIntent):
    type: Literal['quiet_cast_cancel']


class PendingQuietCastView(_Strict):
    transaction_id: str
    round_revision: int
    hero_id: str
    ability_id: QuietCastSpell = 'fly'
    game: GameState
    can_finish: bool
    can_cancel: bool


@dataclass
class QuietCastRound:
    transaction_id: str
    hero_id: str
    ability_id: QuietCastSpell
    baseline: Work
    baseline_pin: str
    work: Work
    owner: QuietGeometryOwner
    native: NativeElapsedOwner
    revision: int = 0
    progress_pin: str = ''

    @property
    def base_revision(self):
        return self.baseline.state.revision

    def require_baseline(self, session):
        if (session._work is not self.baseline
                or self._pin((self.baseline.state, self.baseline.rng)) != self.baseline_pin):
            raise ValueError('quiet_cast_original_committed_baseline_changed')

    @staticmethod
    def _pin(value):
        from adventure.program_identity import mutable_graph_digest
        return mutable_graph_digest(value)

    def progress(self):
        game = self.work.game
        return self._pin((self.transaction_id, self.revision, self.hero_id, self.ability_id,
            self.work.state, self.work.rng, game.units, game._spell_slot_turn.paid_casts,
            game.armed_action_id, game.selected_target_ids, getattr(game, 'cast_slot_level', None),
            game._pending, game._playback_queue, game.pending_decision, game._decision_data,
            game._decision_queue, game._playback_epoch, game._playback_seq, game._decision_seq))

    def clone(self, session):
        # The authorities stay shared. The speculative Work and both owners
        # copy together, preserving their aliases and actual advanced RNG.
        return deepcopy(self, {id(session.program): session.program, id(session): session,
                               id(self.baseline): self.baseline})

    @contextmanager
    def scope(self, session, staged, *, retain=True):
        from game_botanical_quiet import quiet_cast_geometry_owner
        from game_botanical_scene_elapsed import _resume_quiet_cast_native
        with _resume_quiet_cast_native(session, self, staged):
            with quiet_cast_geometry_owner(staged.work, session.program,
                    owner=staged.owner, session=session, retain=retain):
                yield staged.work.game

    def paid(self):
        return self.hero_id in self.work.game._spell_slot_turn.paid_casts

    def view(self, session):
        probe = self.clone(session)
        with self.scope(session, probe):
            return probe._view()

    def _view(self):
        from srd.metamagic import known
        game = self.work.game
        caster = game.units[self.hero_id]
        state = game.to_state()
        state.reachable_tiles = []
        state.flight_moves = []
        state.move_info = None
        state.combat_actions = [row for row in state.combat_actions
            if row.id == self.ability_id or row.id.startswith('metamagic_')
            and known(caster, row.id.removeprefix('metamagic_'))]
        state.playback_epoch = game._playback_epoch
        return PendingQuietCastView(transaction_id=self.transaction_id,
            round_revision=self.revision, hero_id=self.hero_id, ability_id=self.ability_id,
            game=state, can_finish=self.can_finish(), can_cancel=not self.paid())

    def can_finish(self):
        game = self.work.game
        return (self.paid() and game._pending is None and game.pending_decision is None
                and not game._playback_queue and not game._decision_queue)

    @classmethod
    def prepare(cls, session, hero, ability_id, *, preview=True):
        from adventure import district_services as services
        from game_botanical_quiet import quiet_cast_geometry_owner
        from game_botanical_scene_elapsed import native_elapsed_transaction
        from runtime_ids import new_id
        baseline = session._work
        if (baseline.state.mode != 'explore' or baseline.game is not None
                or baseline.revival_game is not None or not services.eligible(baseline.state, hero)):
            raise ValueError('actual_quiet_cast_hero_required')
        if not any(scene.location == baseline.state.location for scene in session.program.measured_scenes):
            raise ValueError('measured_quiet_current_source_frame_required')
        work = deepcopy(baseline)
        with native_elapsed_transaction(session, work) as native:
            with quiet_cast_geometry_owner(work, session.program,
                    session=session, retain=True) as owner:
                game, caster = owner.game, owner.game.units[hero]
                if ability_id not in game._available_ability_ids(caster):
                    raise ValueError('actual_owned_fly_required' if ability_id == 'fly'
                                     else 'actual_owned_mass_healing_word_required')
                from srd.abilities import get_ability
                from srd.c5_slots import available_ranks
                spell = get_ability(ability_id)
                if not available_ranks(caster, spell.slot_level, ability_id=spell.id):
                    raise ValueError('That spell slot is unavailable.')
                if game._spell_slot_turn.paid_casts:
                    raise ValueError('fresh_quiet_action_ledger_required')
                # Genuine new action-round budget, as in the joint ObjectRound.
                # No death saves, source expiry, movement, Reaction or personal
                # capacity is reset here; the one services interval owns time.
                caster.action_available = caster.bonus_available = True
                caster.extra_action = caster.leveled_spell_this_turn = False
                caster.conditions = [c for c in caster.conditions if c != 'quickened_used']
                game.active_unit_id = game.selected_unit_id = hero
                game.active_side = 'player'
                ability = game._effective_ability(caster, spell)
                enabled, reason, _ = game._ability_enablement(caster, ability, game.units.values())
                if not enabled and ability_id == 'mass_healing_word':
                    raise ValueError(reason)
                if not preview:
                    return None
                if enabled:
                    game.apply(CastAction(unit_id=hero, ability_id=ability_id))
                # An incompatible existing readiness may be cleared through the
                # ordinary modifier control; do not trap it behind begin.
                pending = cls(new_id(), hero, ability_id, baseline,
                              cls._pin((baseline.state, baseline.rng)), work, owner, native)
                view = pending._view()
                pending.progress_pin = pending.progress()
                return pending, view

    def step(self, session, action, *, playback_id=None, playback_epoch=None):
        if not isinstance(action, (ArmAction, CastAction, DecideAction, SettleCombatAction)):
            raise ValueError('quiet_cast_action_required')
        if hasattr(action, 'unit_id') and action.unit_id != self.hero_id:
            raise ValueError('quiet_cast_selected_hero_is_fixed')
        if isinstance(action, ArmAction) and action.action_id not in (None, self.ability_id):
            raise ValueError('quiet_cast_ability_is_fixed')
        if isinstance(action, CastAction):
            if self.paid() or (action.ability_id != self.ability_id
                              and not action.ability_id.startswith('metamagic_')):
                raise ValueError('quiet_cast_ability_is_fixed')
            if action.ability_id.startswith('metamagic_'):
                from srd.metamagic import known
                if not known(self.work.game.units[self.hero_id],
                             action.ability_id.removeprefix('metamagic_')):
                    raise ValueError('Choose this Metamagic option at advancement first.')
        game = self.work.game
        if isinstance(action, SettleCombatAction) and (game._pending is None
                or playback_id != game._pending.id or playback_epoch != game._playback_epoch):
            raise ValueError('stale_quiet_cast_playback')
        nxt = self.clone(session)
        with self.scope(session, nxt) as actual:
            actual.apply(action)
            if actual.rng is not nxt.work.rng:
                raise ValueError('quiet_cast_actual_rng_required')
            nxt.revision += 1
            view = nxt._view()
            nxt.progress_pin = nxt.progress()
        return nxt, view


class DistrictQuietCastMixin:
    """Measured exploration entry into the pending action-round/CAS flow."""

    def require_no_quiet_cast(self):
        if getattr(self, '_pending_quiet_cast', None) is not None:
            from adventure.district import IntentError
            raise IntentError('quiet_cast_requires_finish')

    def require_no_object_round(self):
        self.require_no_quiet_cast()
        return super().require_no_object_round()

    def _transaction(self, revision, mutate, **kwargs):
        from adventure.district import IntentError
        finishing = getattr(self, '_quiet_cast_finish_mutate', None)
        if getattr(self, '_pending_quiet_cast', None) is not None and mutate is not finishing:
            raise IntentError('quiet_cast_requires_finish')
        result = super()._transaction(revision, mutate, **kwargs)
        if mutate is finishing and self._work.state.revision == revision + 1:
            self._pending_quiet_cast = None
            self._quiet_cast_finish_mutate = None
        return result

    def cancel(self, **kwargs):
        self.require_no_quiet_cast()
        return super().cancel(**kwargs)

    def _quiet_cast_pending(self, revision, transaction_id=None, round_revision=None):
        from adventure.district import IntentError
        if type(revision) is not int or revision != self._work.state.revision:
            raise IntentError('stale_revision')
        self._before_intent()
        pending = getattr(self, '_pending_quiet_cast', None)
        if transaction_id is not None and (pending is None or pending.transaction_id != transaction_id
                or type(round_revision) is not int or pending.revision != round_revision):
            raise IntentError('stale_quiet_cast')
        return pending

    def quiet_cast_view(self):
        with self._lock:
            pending = getattr(self, '_pending_quiet_cast', None)
            return pending.view(self) if pending is not None else None

    def quiet_cast_reason(self, hero, ability_id='fly'):
        """Prospective actual new round on an unpublished copy; never payment."""
        with self._lock:
            try:
                QuietCastRound.prepare(self, hero, ability_id, preview=False)
            except ValueError as error:
                return str(error)
            return None

    def begin_quiet_cast(self, intent, *, expected_revision):
        from adventure.district import IntentError
        with self._lock:
            self._quiet_cast_pending(expected_revision)
            self.require_no_object_round()
            if self._pending_check is not None:
                raise IntentError('pending_check_requires_decision')
            if getattr(self, '_pending_quiet_movement', None) is not None:
                raise IntentError('quiet_movement_requires_finish')
            pending, view = QuietCastRound.prepare(self, intent.hero, intent.ability_id)
            self._pending_quiet_cast = pending
            return view

    def continue_quiet_cast(self, intent, *, expected_revision):
        with self._lock:
            pending = self._quiet_cast_pending(expected_revision, intent.transaction_id, intent.round_revision)
            nxt, view = pending.step(self, intent.action, playback_id=intent.playback_id,
                                     playback_epoch=intent.playback_epoch)
            self._pending_quiet_cast = nxt
            return view

    def cancel_quiet_cast(self, intent, *, expected_revision):
        from adventure.district import IntentError
        with self._lock:
            pending = self._quiet_cast_pending(expected_revision, intent.transaction_id, intent.round_revision)
            if pending.paid():
                raise IntentError('paid_quiet_cast_requires_finish')
            pending.require_baseline(self)
            self._pending_quiet_cast = None
            return self.view()

    def finish_quiet_cast(self, intent, *, expected_revision):
        from adventure import district_services as services
        from adventure.district import IntentError
        with self._lock:
            pending = self._quiet_cast_pending(expected_revision, intent.transaction_id, intent.round_revision)
            if not pending.can_finish():
                raise IntentError('settle_playback_and_optional_decisions_first')
            def finish(work):
                services.elapse(work.state, 1, work.rng, program=self.program, work=work)
            self._quiet_cast_finish_mutate = finish
            return self._transaction(expected_revision, finish, staged_round=pending)
