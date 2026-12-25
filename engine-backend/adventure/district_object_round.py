"""Actual Work/action staging preparation; shared production dispatch is separate.

Attack p177, Fighter Extra Attack p48, Breaking Objects p178,
rules/SRD_CC_v5.2.pdf; see NOTICE. Root-reviewed G1: finish once, output only
on destruction, then queued noise. Root owns API/pending view/quiet guards.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import random
from typing import TYPE_CHECKING

import gear
from pydantic import BaseModel, ConfigDict, Field
from adventure import candidate_v6 as c
from adventure.candidate_v6_validation import validate_operation_intent
from adventure.resources import arena_copy, durable_copy
from consumables import ConsumableStock
from game_authored_object_attack import AuthoredObjectAttackMixin, AuthoredObjectUnit, ObjectPlacement
from game_authored_object_measured import MeasuredObjectPlacement
from game_monster_web import MonsterWebMixin, MonsterWebObject, monster_web_bound
from models import ArmAction, AttackAction, CastAction, DecideAction, GameState, SettleCombatAction, Unit, Vec2, Vec3
from srd.carried_light import projection

if TYPE_CHECKING:
    from adventure.composition_current import Program
    from adventure.district import Work
    from game import GameSession
    from game_botanical_quiet import QuietGeometryOwner
    from game_botanical_scene_elapsed import NativeElapsedOwner


class ObjectRoundFrame(BaseModel):
    """Caller supplies its actual live scene; no location-derived geometry."""
    model_config = ConfigDict(extra='forbid', frozen=True)
    location: str = Field(min_length=1)
    width: int = Field(strict=True,ge=1,le=100)
    height: int = Field(strict=True,ge=1,le=100)
    party_positions: dict[str,Vec3]
    objects: dict[str,MeasuredObjectPlacement | ObjectPlacement]
    scenery: list[Unit]
    blocked_cells: list[Vec2]


def measured_object_round_frame(program,state):
    """Source geometry and retained positions; z=0 is the grid sentinel only."""
    from adventure.botanical_scene_positions import (_source,current_native_scene_authority,
        validate_stored_scene_receipt)
    scenes=[row for row in program.measured_scenes if row.location==state.location]
    if len(scenes)!=1:
        raise ValueError('actual_live_object_round_frame_required')
    scene=scenes[0]
    encounter=next(row for row in program.encounters if row.id==scene.encounter)
    _,_,declarations=_source(program,state,state.location,encounter.id,encounter.geometry)
    receipt=state.scene_positions.get(state.location)
    validate_stored_scene_receipt(receipt,program,state,location=state.location,
        encounter_id=encounter.id,geometry=encounter.geometry)
    current_native_scene_authority(program,state)
    placements={row.object:MeasuredObjectPlacement(object_id=row.object,location_id=row.location,
        encounter_id=row.encounter,position=(row.position.x,row.position.y),
        **{key:getattr(row,key) for key in ('footprint_w','footprint_h','support_feet','foot_feet',
            'body_feet','solid','cover_degree','target_sample_offset_feet')}) for row in declarations}
    return ObjectRoundFrame(location=state.location,width=encounter.width,height=encounter.height,
        party_positions={row.hero_id:Vec3(x=row.x,y=row.y,z=0) for row in receipt.heroes},
        objects=placements,scenery=[],blocked_cells=[Vec2(x=row.x,y=row.y)
            for row in encounter.geometry.blocked_cells])


class PendingObjectRoundView(BaseModel):
    """Derived from the actual Game; it owns no strike counter or HP table."""
    model_config = ConfigDict(extra='forbid')
    transaction_id: str = Field(min_length=1)
    action_id: str = Field(min_length=1)
    hero_id: str = Field(min_length=1)
    round_revision: int = Field(strict=True,ge=0)
    game: GameState
    remaining_strikes: int = Field(strict=True,ge=0,le=2)
    can_finish: bool


@dataclass
class ObjectActionRound:
    """One transient staged actual Work; publish only through real outer CAS."""
    action_id: str
    definition: c.HeroOperation
    intent: c.HeroOperationIntent
    frame: ObjectRoundFrame
    work: Work
    revision: int = 0  # Request epoch only; Game C5 owns every strike count.
    baseline_pin: str = ''
    progress_pin: str = ''
    baseline: Work | None = None
    quiet: QuietGeometryOwner | None = None
    native: NativeElapsedOwner | None = None

    def require_baseline(self,session):
        if (self.baseline is None or session._work is not self.baseline
                or self.baseline_pin != self._pin((self.baseline.state,self.baseline.rng))):
            raise ValueError('object_round_original_committed_baseline_changed')

    def clone(self,session):
        memo={id(session):session,id(session.program):session.program,
              id(self.baseline):self.baseline,id(self.definition):self.definition}
        if self.quiet is not None:
            memo.update({id(self.quiet.scene):self.quiet.scene,
                         id(self.quiet.encounter):self.quiet.encounter})
        return deepcopy(self,memo)

    @contextmanager
    def scope(self,session,staged,*,retain=True):
        from game_botanical_scene_elapsed import _resume_object_round_native
        from game_botanical_quiet import quiet_cast_geometry_owner,object_round_finish_geometry_owner
        with _resume_object_round_native(session,self,staged):
            scope=(quiet_cast_geometry_owner(staged.work,session.program,owner=staged.quiet,
                       session=session,retain=True) if retain else
                   object_round_finish_geometry_owner(staged.work,session.program,
                       owner=staged.quiet,session=session))
            with scope:
                yield staged.work.game

    @staticmethod
    def _pin(value):
        from game_c5_revivify_inventory_delta import _replay_fingerprint
        return _replay_fingerprint(value)

    def progress(self):
        values=(self.action_id,self.definition,self.intent,self.frame,self.revision,self.work)
        if self.native is not None:
            quiet,native=self.quiet,self.native
            # Bounded retained-owner facts only: never serialize the session.
            # Work/Game already pin resource values and their alias topology.
            spatial=(quiet.scene,quiet.encounter,quiet.receipt,quiet._native,
                quiet._portable,quiet._expected_revival,quiet._retired)
            phases=(native.program_pin,native._has_retained_scenes,native.state,native.rng,
                native.table,native.receipts,native.spatial_table,native.spatial_receipts,
                native._round_party,native._round_records,native._round_natives,
                native.clock,native.start_clock,native._reaction_started,native._source_births,
                native.timer_frames,native.current_game,native.party_simulation,native.processing,
                native.interval,native.round_end,native.turn,native.consumed_phases,
                native.combat,native.combat_start,native.combat_action,native.combat_rounds,
                native.combat_observed,native.combat_debited,native.combat_complete,
                native._completed_quiet_interval,native._quiet_defeat,native._quiet_interval_mode,
                native.checkpoint)
            values=(*values,spatial,phases)
        return self._pin(values)

    @classmethod
    def prepare(cls, program: Program, work: Work, action_id: str, definition: c.HeroOperation,
                intent: c.HeroOperationIntent, frame: ObjectRoundFrame, game_type, *, session=None):
        from adventure.district import Work
        from adventure.composition_current import Program
        from adventure import district_services as services
        from game import GameSession
        if (not isinstance(program,Program) or not isinstance(work,Work)
                or not isinstance(definition,c.HeroOperation)
                or not isinstance(definition.operation,(c.DamageAuthoredObject,c.FreeRetainedWeb))
                or not isinstance(intent,c.HeroOperationIntent)
                or not isinstance(frame,ObjectRoundFrame)
                or not issubclass(game_type,GameSession)
                or not issubclass(game_type,AuthoredObjectAttackMixin)
                or not issubclass(game_type,MonsterWebMixin)):
            raise ValueError('actual_object_round_consumers_required')
        validate_operation_intent(definition,intent)
        if (not work.operation_transaction_id or intent.transaction_id not in (None,work.operation_transaction_id)
                or work.state.mode != 'explore' or work.game is not None
                or frame.location != work.state.location
                or frame.party_positions.keys() != work.state.party.units.keys()
                or not services.eligible(work.state,intent.hero_id)
                or any(pos.z for pos in frame.party_positions.values())):
            raise ValueError('actual_quiet_object_round_required')
        action = next((a for a in program.actions if a.id==action_id),None)
        if action is None or action.resolution != definition or action.location != frame.location:
            raise ValueError('actual_source_operation_at_location_required')
        if isinstance(definition.operation,c.DamageAuthoredObject):
            obj = next((o for o in program.authored_objects if o.id==definition.operation.object),None)
            if (obj is None or obj.location != frame.location
                    or obj.id not in work.state.authored_objects
                    or not work.state.authored_objects[obj.id].hp
                    or not services.has_light(work.state,1)):
                raise ValueError('actual_lighted_cabinet_required')
        elif not work.state.monster_webs.get(intent.object_id) or not work.state.monster_webs[intent.object_id].hp:
            raise ValueError('actual_retained_web_required')
        # Only this actual staged Work owns HP/resources/RNG. Caller retains its
        # committed baseline until actual outgoing validation/store CAS succeeds.
        staged = deepcopy(work)
        staged.state.messages = []
        staged.notes = []
        if any(row.location==work.state.location for row in program.measured_scenes):
            from game_botanical_scene_elapsed import native_elapsed_transaction
            from game_botanical_quiet import quiet_cast_geometry_owner
            if (session is None or session.program is not program or game_type is not GameSession
                    or frame != measured_object_round_frame(program,work.state)):
                raise ValueError('actual_source_derived_measured_object_round_required')
            with native_elapsed_transaction(session,staged) as native:
                with quiet_cast_geometry_owner(staged,program,session=session,retain=True) as quiet:
                    game=quiet.game
                    actor=game.units[intent.hero_id]
                    actor.action_available=actor.bonus_available=True
                    actor.extra_action=actor.light_extra_ready=actor.leveled_spell_this_turn=False
                    game.active_unit_id=game.selected_unit_id=intent.hero_id
                    game.active_side='player'
                    game.round_number=1
                    pending=cls(action_id,definition,intent,frame,staged,
                        baseline=session._work,quiet=quiet,native=native,
                        baseline_pin=cls._pin((session._work.state,session._work.rng)))
                    pending.progress_pin=pending.progress()
                    return pending
        game = game_type(random.Random(0))  # Constructor's diagnostic RNG is private.
        game.reset_arena(frame.width,frame.height)
        blocked = {(v.x,v.y) for v in frame.blocked_cells}
        if len(blocked)!=len(frame.blocked_cells) or any(not game.grid.in_bounds(*p) for p in blocked):
            raise ValueError('actual_unique_in_bounds_blocked_frame_required')
        game.void_tiles = blocked
        game.rng = staged.rng
        game.consumable_stock = ConsumableStock({},list(staged.state.party.records.values()))
        for key,saved in staged.state.party.units.items():
            placement = saved.model_copy(update={'position':frame.party_positions[key].model_copy()})
            unit = arena_copy(saved,placement)
            if any(not game.grid.in_bounds(x,y) for x,y in unit.occupied_cells()):
                raise ValueError('actual_party_full_footprint_frame_required')
            record = staged.state.party.records[key]
            gear.apply_stats(record,unit,record)
            unit.carried_light = projection(record)
            game.units[key] = unit
        for source in frame.scenery:
            if source.controller != 'scenery' or source.id in game.units or source.position.z:
                raise ValueError('actual_unique_ground_scenery_frame_required')
            game.units[source.id] = source.model_copy(deep=True)
        game.bind_authored_objects(program,staged.state,frame.objects)
        staged.game = game  # The actual private Work owns this constructed arena.
        from adventure.botanical_object_burning import bind_authored_object_burning
        bind_authored_object_burning(game,program,staged)
        occupied = set()
        for unit in game.units.values():
            cells = set(unit.occupied_cells())
            if (any(not game.grid.in_bounds(*p) for p in cells)
                    or cells & (occupied | blocked)):
                raise ValueError('actual_nonoverlapping_full_footprint_frame_required')
            occupied |= cells
        # Exploration's bounded action has no rolled battle Initiative. The
        # pending round binds one selected actor; existing side-turn accounting
        # supplies the actual C5 strike consumer without invented counts/rolls.
        game.active_unit_id = game.selected_unit_id = intent.hero_id
        game.active_side = 'player'
        game.round_number = 1
        if isinstance(definition.operation,c.FreeRetainedWeb):
            game.arena_encounter_id = definition.operation.encounter
            game.bind_monster_web_state(program,staged.state)
        elif staged.state.monster_webs:
            actual = {r.encounter for r in staged.state.monster_webs.values() if r.hp}
            if actual:
                if len(actual)!=1:
                    raise ValueError('multiple_retained_encounter_frame_requires_root_hook')
                game.arena_encounter_id = actual.pop()
                game.bind_monster_web_state(program,staged.state)
        game._refresh_consumables()
        staged.game = game
        return cls(action_id,definition,intent,frame,staged)

    def view(self):
        if self.native is not None:
            session=self.native.session
            probe=self.clone(session)
            with self.scope(session,probe):
                return probe._view(probe.work.game)
        game = deepcopy(self.work.game)  # Refresh/discovery reads never mutate pending Work.
        return self._view(game)

    def _view(self,game):
        state = game.to_state()
        state.playback_epoch = game._playback_epoch
        # This bounded action exposes only its actual legal object strikes;
        # quiet travel, Bonus Actions and a second spell remain separate intents.
        state.reachable_tiles = []
        state.flight_moves = []
        state.move_info = None
        state.combat_actions = [row for row in state.combat_actions if row.group == 'attack']
        state.attackable_unit_ids = [row for row in state.attackable_unit_ids
            if isinstance(game.units.get(row.unit_id), (AuthoredObjectUnit, MonsterWebObject))]
        return PendingObjectRoundView(transaction_id=self.work.operation_transaction_id,
            action_id=self.action_id,hero_id=self.intent.hero_id,game=state,
            round_revision=self.revision,
            remaining_strikes=game._remaining_attack_strikes(game.units[self.intent.hero_id]),
            can_finish=game._pending is None and game.pending_decision is None
                and not game._playback_queue and not game._decision_queue
                and not game.units[self.intent.hero_id].action_available)

    def step(self, program, action):
        """Return a new accepted pending copy; errors preserve this prior Work."""
        if self.native is not None:
            session=self.native.session
            if program is not session.program:
                raise ValueError('object_round_actual_program_required')
            nxt=self.clone(session)
            with self.scope(session,nxt):
                nxt._apply(program,action)
                nxt.native._sync_outcomes()
                nxt.progress_pin=nxt.progress()
            return nxt
        nxt=deepcopy(self)
        nxt._apply(program,action)
        return nxt

    def _apply(self,program,action):
        if not isinstance(action,(ArmAction,AttackAction,CastAction,DecideAction,SettleCombatAction)):
            raise ValueError('only_source_strike_or_normal_pending_acknowledgement')
        if hasattr(action,'unit_id') and action.unit_id != self.intent.hero_id:
            raise ValueError('object_round_selected_hero_is_fixed')
        nxt = self
        game = nxt.work.game
        if self.native is None:
            game.bind_authored_objects(program,nxt.work.state,nxt.frame.objects)
            from adventure.botanical_object_burning import bind_authored_object_burning
            bind_authored_object_burning(game,program,nxt.work)
            if getattr(game,'_monster_web_context',None) is not None:
                game.bind_monster_web_state(program,nxt.work.state)
        else:
            self.quiet._identity()
            binding=game._object_owner()
            if (binding.program is not program or binding.state is not self.work.state
                    or binding.burning_work is not self.work):
                raise ValueError('object_round_actual_retained_object_binding_required')
            if getattr(game,'_monster_web_context',None) is not None:
                web=game._native_web_context()
                if web.program is not program or web.state is not self.work.state:
                    raise ValueError('object_round_actual_retained_web_binding_required')
        if isinstance(action,AttackAction):
            if not isinstance(game.units.get(action.target_id), (AuthoredObjectUnit, MonsterWebObject)):
                raise ValueError('actual_round_target_required')
            operation = nxt.definition.operation
            original = operation.object if isinstance(operation,c.DamageAuthoredObject) else nxt.intent.object_id
            if game.units[nxt.intent.hero_id].action_available and action.target_id != original:
                raise ValueError('first_strike_requires_original_operation_target')
            if game.units[nxt.intent.hero_id].action_available:
                choice = nxt.intent.attack
                if (isinstance(choice,c.ObjectSpell)
                        or isinstance(choice,c.UnarmedStrike) and action.attack_id!='unarmed_strike'
                        or isinstance(choice,c.HeldWeapon) and action.attack_id!=choice.attack_id):
                    raise ValueError('first_strike_requires_confirmed_source_profile')
        if isinstance(action,CastAction):
            # Actual source action classification belongs in the final joint
            # hook. Grapple/Shove are never admitted against an object here.
            if action.ability_id != 'fire_bolt' or not isinstance(self.intent.attack,c.ObjectSpell):
                raise ValueError('actual_supported_object_magic_action_required')
            if (action.ability_id!=self.intent.attack.ability_id
                    or self.intent.attack.slot_level!=0 or action.slot_level is not None
                    or action.target_id!=self.intent.object_id or action.target_ids):
                raise ValueError('actual_confirmed_object_magic_target_required')
        game.apply(action)
        if game.rng is not nxt.work.rng:
            raise ValueError('object_round_requires_same_actual_work_rng')
        nxt.revision += 1

    def prepare_finish_work(self, program, *, work=None):
        """Copy accepted resources before transaction owners borrow their graph."""
        if not self.view().can_finish:
            raise ValueError('settle_playback_and_optional_decisions_first')
        if self.native is not None:
            session=self.native.session
            retained=self.clone(session)
            with self.scope(session,retained,retain=False) as game:
                if getattr(game,'_monster_web_context',None) is not None:
                    game.capture_monster_web_aftermath()
                retained.native._sync_outcomes()
            staged=retained.work
            if work is None:
                return staged
            work.state=staged.state
            work.rng.setstate(staged.rng.getstate())
            work.operation_transaction_id=staged.operation_transaction_id
            work.game=None
            return work
        staged = deepcopy(self.work)
        if work is not None:
            # The optional-check host is this real outer Work. Keep its RNG
            # identity while copying the accepted pending state into that Work.
            work.state = staged.state
            work.rng.setstate(staged.rng.getstate())
            work.game = staged.game
            work.game.rng = work.rng
            work.operation_transaction_id = staged.operation_transaction_id
            staged = work
        game = staged.game
        # Accepted pending Work was copied/reassigned; no copied owner remains authority.
        game.bind_authored_objects(program,staged.state,self.frame.objects)
        from adventure.botanical_object_burning import bind_authored_object_burning
        bind_authored_object_burning(game,program,staged)
        if game.units[self.intent.hero_id].action_available:
            raise ValueError('an_actual_source_action_must_precede_round_finish')
        # Extra Attack lives in the actual Game. Finish forfeits it by retiring
        # that arena, rather than resetting/refilling an in-progress budget.
        if getattr(game,'_monster_web_context',None) is not None:
            game.bind_monster_web_state(program,staged.state)
            game.capture_monster_web_aftermath()
        for key in staged.state.party.units:
            unit = durable_copy(game.units[key])
            staged.state.party.units[key] = unit
            record = staged.state.party.records[key]
            record.hp,record.hp_max = unit.hp,unit.hp_max
        staged.game = None
        return staged

    def elapse_finish_work(self, program, work):
        """Advance the prepared graph inside its ordinary Native/Quiet owners."""
        from adventure import district_services as services
        services.elapse(work.state,1,work.rng,program=program,work=work)
        operation = self.definition.operation
        target = (operation.object if isinstance(operation,c.DamageAuthoredObject)
                  else self.intent.object_id)
        hp = (work.state.authored_objects[target].hp if isinstance(operation,c.DamageAuthoredObject)
              else work.state.monster_webs[target].hp)
        settled = c.OperationSettlement(transaction_id=work.operation_transaction_id,
            completed=True,succeeded=hp==0)
        return settled,set(self.work.game._object_noise)

    def settled_work(self, program, *, work=None):
        """Legacy direct settlement; production prepares before owner binding."""
        staged = self.prepare_finish_work(program,work=work)
        settled,noise = self.elapse_finish_work(program,staged)
        return staged,settled,noise


def prepare_object_round_finish(session,work,pending,mutate):
    """Only the exact accepted server round may replace the prebinding graph."""
    from adventure.district import IntentError
    if (type(pending) is not ObjectActionRound
            or pending is not getattr(session,'_pending_object_round',None)
            or mutate is not getattr(session,'_object_round_finish_mutate',None)
            or mutate is None or work is session._work
            or pending.work.state.instance_id != session._work.state.instance_id
            or pending.work.state.revision != session._work.state.revision
            or pending.baseline_pin != pending._pin((session._work.state,session._work.rng))
            or pending.progress_pin != pending.progress()
            or pending.work.game is None or pending.work.game.rng is not pending.work.rng):
        raise IntentError('actual_pending_object_round_finish_required')
    session._guard(session.actions[pending.action_id],work.state)
    pending.prepare_finish_work(session.program,work=work)


class DistrictObjectRoundMixin:
    """Real pending Work consumer; Root installs shared dispatch/view/quiet hooks.

    This transient transaction is never a durable State table or attack counter.
    Every final commit goes through the unchanged outer transaction/view/store CAS.
    """

    def object_round_frame(self, action_id):
        from adventure.district import IntentError
        with self._lock:
            if not any(row.location==self._work.state.location for row in self.program.measured_scenes):
                raise IntentError('actual_live_object_round_frame_required')
            action=self.actions.get(action_id)
            if (action is None or action.location!=self._work.state.location
                    or not isinstance(action.resolution,c.HeroOperation)
                    or not isinstance(action.resolution.operation,(c.DamageAuthoredObject,c.FreeRetainedWeb))):
                raise IntentError('actual_source_operation_at_location_required')
            return measured_object_round_frame(self.program,self._work.state)

    def object_round_view(self):
        with self._lock:
            pending = getattr(self,'_pending_object_round',None)
            return pending.view() if pending is not None else None

    def require_no_object_round(self):
        from adventure.district import IntentError
        if getattr(self,'_pending_object_round',None) is not None:
            raise IntentError('object_round_requires_finish')

    def _transaction(self, revision, mutate, **kwargs):
        from adventure.district import IntentError
        finishing = getattr(self,'_object_round_finish_mutate',None)
        if getattr(self,'_pending_object_round',None) is not None and mutate is not finishing:
            raise IntentError('object_round_requires_finish')
        if finishing is not None and mutate is finishing:
            pending=self._pending_object_round
            if pending.native is not None:
                kwargs['staged_round']=pending
            else:
                kwargs['object_round_finish']=(pending,finishing)
        result = super()._transaction(revision,mutate,**kwargs)
        if mutate is finishing and self._work.state.revision==revision+1:
            self._pending_object_round = None
            self._object_round_finish_mutate = None
        return result

    def cancel(self, **kwargs):
        self.require_no_object_round()
        return super().cancel(**kwargs)

    def _object_round_owner(self, revision, transaction_id=None, round_revision=None):
        from adventure.district import IntentError
        if type(revision) is not int or revision!=self._work.state.revision:
            raise IntentError('stale_revision')
        self._before_intent()  # Genuine pinned-owner/store-CAS preflight.
        pending = getattr(self,'_pending_object_round',None)
        if transaction_id is not None and (pending is None
                or transaction_id!=pending.work.operation_transaction_id
                or type(round_revision) is not int or round_revision!=pending.revision):
            raise IntentError('stale_object_round')
        return pending

    def begin_object_round(self, action_id, intent, frame, *, expected_revision,
                           confirmed=False, game_type=None):
        from adventure.district import IntentError
        from game import GameSession
        from runtime_ids import new_id
        with self._lock:
            self._object_round_owner(expected_revision)
            self.require_no_object_round()
            if self._pending_check is not None:
                raise IntentError('pending_check_requires_decision')
            action = self.actions.get(action_id)
            if action is None or not isinstance(action.resolution,c.HeroOperation):
                raise IntentError('actual_object_operation_required')
            self._guard(action,self._work.state)
            if action.confirmation is not None and confirmed is not True:
                raise IntentError('confirmation_required')
            if isinstance(action.resolution.operation,c.DamageAuthoredObject):
                obj = self.authored_objects[action.resolution.operation.object]
                if (self._work.state.encounters[obj.noise_encounter]=='unresolved'
                        and confirmed is not True):
                    raise IntentError('confirmation_required')
            if not isinstance(intent,c.HeroOperationIntent):
                raise IntentError('actual_object_operation_intent_required')
            if intent.transaction_id is not None or action.duration_rounds:
                raise IntentError('server_object_action_round_begin_required')
            staged = deepcopy(self._work)
            staged.operation_transaction_id = new_id()
            pending = ObjectActionRound.prepare(self.program,staged,action_id,
                action.resolution,intent,frame,game_type or GameSession,session=self)
            op,choice = action.resolution.operation,intent.attack
            target = op.object if isinstance(op,c.DamageAuthoredObject) else intent.object_id
            first = (CastAction(unit_id=intent.hero_id,ability_id=choice.ability_id,target_id=target)
                if isinstance(choice,c.ObjectSpell) else AttackAction(unit_id=intent.hero_id,
                    target_id=target,attack_id='unarmed_strike' if isinstance(choice,c.UnarmedStrike)
                        else choice.attack_id))
            self._pending_object_round = pending
            try:
                pending=pending.step(self.program,first)
                self._pending_object_round=pending
                view=pending.view()  # Validate before publishing the pending arena.
                pending.baseline_pin=pending._pin((self._work.state,self._work.rng))
                pending.progress_pin=pending.progress()
            except BaseException:
                self._pending_object_round=None
                raise
            return view

    def object_round_action(self, action, *, expected_revision, transaction_id,
                            round_revision, playback_id=None, playback_epoch=None):
        from adventure.district import IntentError
        with self._lock:
            pending = self._object_round_owner(expected_revision,transaction_id,round_revision)
            if pending is None or self._pending_check is not None:
                raise IntentError('actual_pending_object_round_required')
            if isinstance(action,SettleCombatAction):
                game = pending.work.game
                if (game._pending is None or playback_id!=game._pending.id
                        or playback_epoch!=game._playback_epoch):
                    raise IntentError('stale_object_playback')
            nxt = pending.step(self.program,action)
            self._pending_object_round = nxt
            try:
                view=nxt.view()
                nxt.progress_pin=nxt.progress()
            except BaseException:
                self._pending_object_round=pending
                raise
            return view

    def finish_object_round(self, *, expected_revision, transaction_id, round_revision):
        from adventure.district import IntentError
        with self._lock:
            pending = self._object_round_owner(expected_revision,transaction_id,round_revision)
            if pending is None or not pending.view().can_finish:
                raise IntentError('settle_playback_and_optional_decisions_first')
            if self._pending_check is not None:
                raise IntentError('pending_check_requires_decision')
            def finish(work):
                action = self.actions[pending.action_id]
                if pending.native is not None:
                    if getattr(work.game,'_monster_web_context',None) is not None:
                        work.game.capture_monster_web_aftermath()
                    from game_botanical_scene_elapsed import current_native_elapsed
                    current_native_elapsed(work.state,work.rng)._sync_outcomes()
                target = None
                operation = pending.definition.operation
                if isinstance(operation, c.FreeRetainedWeb):
                    web = self._work.state.monster_webs.get(pending.intent.object_id)
                    if (web is not None and web.hp > 0 and web.location == self._work.state.location
                            and web.encounter == operation.encounter):
                        target = (web.encounter, pending.intent.object_id)
                settled,noise = pending.elapse_finish_work(self.program,work)
                work.operation_target = target  # Genuine completed round's original live target.
                state = work.state
                result = pending.definition.success if settled.succeeded else pending.definition.failure
                self._preflight(result,state)
                from adventure import district_services as services
                if self._needs_hero(result) and not services.eligible(state,pending.intent.hero_id):
                    raise IntentError('eligible_selected_hero_required')
                self._effects(work,result,pending.intent.hero_id)
                self._complete_action(action,state)
                state.messages = [*state.messages,
                    *(row.text for row in result.messages if self._condition(row.when,state,work=work))]
                if state.mode=='explore':
                    eligible = [key for key in sorted(noise)
                        if state.encounters[key]=='unresolved'
                        and state.location in self._encounter_locations(key)]
                    if len(eligible)>1:
                        raise IntentError('multiple_noise_encounters_require_released_hook')
                    if eligible:
                        # Root-reviewed checkpoint: actual completed round, then
                        # the real shared start/deployment/alert-latch seam.
                        from game_botanical_quiet import current_quiet_geometry_owner
                        quiet = current_quiet_geometry_owner(work,self.program)
                        checkpoint_state = (quiet.portable_state() if quiet is not None
                                            else state.model_copy(deep=True))
                        if pending.native is not None:
                            # The paid round can destroy a support. Its live
                            # settled map, not the retained entry receipt, owns
                            # the precombat checkpoint's final body positions.
                            spatial,native=quiet._capture()
                            checkpoint_state.scene_positions[spatial.location]=spatial
                            checkpoint_state.native_scene_receipts[native.location]=native
                        work.checkpoint = (checkpoint_state,work.rng.getstate())
                        self._start_encounter(work,eligible[0])
                        game = work.game
                        if (game.grid.width,game.grid.height)!=(pending.frame.width,pending.frame.height):
                            raise IntentError('actual_object_scene_arena_frame_mismatch')
                        game.bind_authored_objects(self.program,state,pending.frame.objects)
                        from adventure.botanical_object_burning import bind_authored_object_burning
                        bind_authored_object_burning(game,self.program,work)
                        if state.monster_webs:
                            game.bind_monster_web_state(self.program,state)
            self._object_round_finish_mutate = finish
            return self._transaction(expected_revision,finish,optional=True)
