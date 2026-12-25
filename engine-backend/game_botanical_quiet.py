"""Actual quiet spatial owner with per-location retention and ephemeral maps.

Successor to e8861449; original carrier/patch/publication remain unchanged.
Fly133/Flying-Falling182/Hover183, rules/SRD_CC_v5.2.pdf; see NOTICE.
Shared State8, actual native death authority and transaction joins are required.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
import random
import sys

from adventure.botanical_geometry import BotanicalArenaContext
from adventure.botanical_scene_positions import (ScenePositionReceipt,
    capture_scene_positions, validate_scene_positions, current_native_scene_authority,
    capture_quiet_native_scene_receipt, _native_timed, _source)
from consumables import ConsumableStock
from models import Vec3

_OWNER=ContextVar('measured_quiet_owner',default=None)


def _scene(program,state):
    rows=[row for row in program.measured_scenes if row.location==state.location]
    if len(rows)>1:
        raise ValueError('measured_quiet_duplicate_current_scene')
    return rows[0] if rows else None


def refuse_airborne_departure(state):
    if any(unit.movement_mode=='flight' for unit in state.party.units.values()):
        raise ValueError('measured_airborne_departure_requires_actual_landing')
    table=getattr(state,'scene_positions',None)
    receipt=table.get(state.location) if type(table) is dict else None
    if receipt is not None and any(row.object_support is not None for row in receipt.heroes):
        raise ValueError('measured_object_top_departure_requires_actual_local_descent')


class QuietGeometryOwner:
    """Borrow hero resource references; spatial projections retire before publish."""

    def __init__(self,work,program,*,session=None):
        from adventure.composition_current import Program
        from adventure.district import Work
        if (not isinstance(work,Work) or not isinstance(program,Program)
                or work.game is not None or work.state.mode!='explore'
                or not isinstance(work.rng,random.Random)):
            raise ValueError('actual_quiet_work_and_program_required')
        self.work,self.program=work,program
        self.session=session
        self.scene=_scene(program,work.state)
        if self.scene is None:
            raise ValueError('measured_quiet_current_source_frame_required')
        table=getattr(work.state,'scene_positions',None)
        if type(table) is not dict:
            raise ValueError('measured_quiet_state8_receipts_consumer_required')
        self.receipt=table.get(work.state.location)
        if type(self.receipt) is not ScenePositionReceipt:
            raise ValueError('measured_quiet_visited_origin_requires_explicit_migration')
        self.encounter=next((row for row in program.encounters if row.id==self.scene.encounter),None)
        if self.encounter is None:
            raise ValueError('measured_quiet_owned_encounter_required')
        _source(program,work.state,work.state.location,self.encounter.id,self.encounter.geometry)
        self.game=None
        self._portable={}
        self._expected_revival=work.revival_game
        self._native=None
        self._retired=False

    def bind(self):
        if self._retired:
            raise ValueError('measured_quiet_retired_owner_cannot_rebind')
        if self.game is not None:
            self._identity()
            return self.game
        from game import GameSession
        from game_authored_object_attack import _ObjectOwner
        from game_authored_object_measured import MeasuredObjectPlacement
        from game_botanical_object_support import restore_district_supports
        from game_botanical_scene_runtime import bind_scene_runtime
        state=self.work.state
        game=GameSession(random.Random(0))
        if not callable(getattr(game,'_bind_revival_authority',None)):
            raise ValueError('actual_native_death_consumer_required')
        if not hasattr(self.work,'revival_game') or not hasattr(state,'native_corpse_stamps'):
            raise ValueError('actual_native_death_work_state7_consumer_required')
        native=current_native_scene_authority(self.program,state)
        if any(_native_timed(unit) for unit in native.units):
            from game_botanical_scene_elapsed import require_native_quiet_binding
            require_native_quiet_binding(self.work, self.program, native)
        if (any(u.movement_mode=='flight' for u in state.party.units.values())
                and not callable(getattr(game,'_settle_lost_flight',None))):
            raise ValueError('actual_measured_fly_consumer_required')
        game.reset_arena(self.encounter.width,self.encounter.height)
        # Retained V1 delta: actual Source lighting owns the quiet map.
        location=next((row for row in self.program.locations if row.id==state.location),None)
        if location is None:
            raise ValueError('measured_quiet_current_source_lighting_required')
        game.arena_dark=location.lighting=='dark'
        game.grid=replace(game.grid,heights=tuple(sorted(
            (r.x,r.y,r.height_feet) for r in self.encounter.geometry.surfaces)))
        game.botanical_context=BotanicalArenaContext(encounter_id=self.encounter.id,
            location=state.location,geometry=self.encounter.geometry)
        game.arena_encounter_id=self.encounter.id
        game.units=dict(state.party.units)  # Ephemeral map, exact resource-owned heroes.
        # Dead native snapshots retain the same genuine corpse geometry. They
        # are not surviving resource authorities, player records or revival stamps.
        game.units.update({unit.id:unit for unit in (*native.units,*native.dead_bodies)})
        self._native=native
        game.rng=self.work.rng
        game.consumable_stock=ConsumableStock({},list(state.party.records.values()))
        _,_,declarations=_source(self.program,state,state.location,self.encounter.id,self.encounter.geometry)
        placements={row.object:MeasuredObjectPlacement(object_id=row.object,location_id=row.location,
            encounter_id=row.encounter,position=(row.position.x,row.position.y),
            **{key:getattr(row,key) for key in ('footprint_w','footprint_h','support_feet','foot_feet',
                'body_feet','solid','cover_degree','target_sample_offset_feet')}) for row in declarations}
        try:
            for row in self.receipt.heroes:
                unit=state.party.units.get(row.hero_id)
                if unit is None:
                    raise ValueError('measured_quiet_complete_current_party_required')
                self._portable[row.hero_id]=(unit,unit.position,unit.species_id,unit.facing)
                if (unit.movement_mode!=row.mode or row.mode=='flight'
                        and unit.flight_altitude_feet!=row.absolute_feet):
                    raise ValueError('measured_quiet_receipt_cannot_grant_or_flatten_flight')
                unit.position=Vec3(x=row.x,y=row.y,z=0)
                unit.species_id=state.party.records[row.hero_id].species_id
                unit.facing=row.facing
            if set(self._portable)!=set(state.party.units):
                raise ValueError('measured_quiet_complete_current_party_required')
            # A genuine object owner is installed only in this unpublished Game.
            # Final real binding validates its complete source/HP/solid projections.
            game._authored_object_owner=_ObjectOwner(self.program,state,placements)
            self.work.game=game
            bind_scene_runtime(game,self.program,self.work)
            if native.dead_bodies:
                from game_botanical_scene_runtime import require_live_district_restore
                # Parsed body rows cannot mint a live corpse geometry owner.
                # The current canonical District baseline must own this table.
                require_live_district_restore(game,self.session,self.work)
            if any(row.object_support is not None for row in self.receipt.heroes):
                restore_district_supports(game,self.session,self.work)
            game.bind_authored_objects(self.program,state,placements)
            from adventure.botanical_object_burning import bind_authored_object_burning
            bind_authored_object_burning(game,self.program,self.work)
            game.bind_monster_web_state(self.program,state)
            game._bind_revival_authority(state.party.records,elapsed_rounds=state.elapsed_rounds,
                corpse_stamps=state.native_corpse_stamps,quiet=True)
            if self.receipt.forced_falls:
                from game_botanical_scene_runtime import restore_district_fall_events
                restore_district_fall_events(game,self.session,self.work)
            validate_scene_positions(self.receipt,self.program,state,location=state.location,
                encounter_id=self.encounter.id,geometry=self.encounter.geometry,game=game)
        except BaseException:
            if self.work.game is game:
                self.work.game=None
            self._restore()
            raise
        self.game=game
        self._identity()
        from game_botanical_scene_elapsed import current_native_elapsed
        elapsed=current_native_elapsed(state,self.work.rng)
        if elapsed is not None:
            elapsed.bind_current(game,native)
        # Current owned light and areas follow this room's actual positions.
        # Portable projection fields can retain the prior quiet frame's view.
        game._refresh_area_projection()
        return game

    def _identity(self):
        state=self.work.state
        game=self.game
        if (self.work.game is not game or game.rng is not self.work.rng
                or game.units is state.party.units or self.work.revival_game is not self._expected_revival
                or any(game.units.get(uid) is not unit for uid,unit in state.party.units.items())
                or self._native is None
                or state.native_scene_receipts.get(state.location) is not self._native
                or any(game.units.get(unit.id) is not unit
                       for unit in (*self._native.units,*self._native.dead_bodies))
                or any(game.consumable_stock.characters.get(uid) is not record
                       for uid,record in state.party.records.items())):
            raise ValueError('measured_quiet_resource_owner_changed')
        if state.location!=game.botanical_context.location:
            raise ValueError('measured_quiet_departure_must_capture_before_location_change')

    def portable_state(self):
        """Read-only exact portable values beneath this borrowed spatial frame."""
        self._identity()
        state=self.work.state.model_copy(deep=True)
        for uid,(unit,position,species,facing) in self._portable.items():
            if self.work.state.party.units.get(uid) is not unit:
                raise ValueError('measured_quiet_unit_owner_changed')
            state.party.units[uid].position=position.model_copy(deep=True)
            state.party.units[uid].species_id=species
            state.party.units[uid].facing=facing
        return state

    def set_pending_revival(self,expected,replacement):
        """Only the active Source-bound Revivify bridge changes pending owner."""
        if _OWNER.get() is not self or self._expected_revival is not expected:
            raise ValueError('measured_quiet_actual_pending_transition_required')
        self._identity()
        from game_c5_revivify_quiet_scene import validate_quiet_pending_transition
        validate_quiet_pending_transition(self,expected,replacement)
        self._expected_revival=replacement
        self.work.revival_game=replacement

    def adopt_native_elapsed_capture(self,prior,receipt):
        from game_botanical_scene_elapsed import validate_native_elapsed_capture
        validate_native_elapsed_capture(self,prior,receipt)
        self._native=receipt
        self._identity()

    def synchronize_elapsed(self):
        """Rebind the projection after the one genuine district elapsed interval."""
        self._identity()
        now=self.work.state.elapsed_rounds
        prior=self.game._revival_now()
        if type(now) is not int or type(prior) is not int or prior>now:
            raise ValueError('measured_quiet_actual_elapsed_projection_required')
        self.game._revival_clock_origin=now

    def settle(self):
        game=self.bind()
        return game._settle_lost_flight() if any(
            unit.movement_mode=='flight' for unit in self.work.state.party.units.values()) else ()

    def _restore(self):
        for uid,(unit,position,species,facing) in self._portable.items():
            if self.work.state.party.units.get(uid) is not unit:
                raise ValueError('measured_quiet_unit_owner_changed')
            unit.position,unit.species_id,unit.facing=position,species,facing
        self._portable.clear()

    def _capture(self):
        self._identity()
        if self.work.state.mode!='explore':
            from game_botanical_scene_elapsed import require_completed_quiet_defeat
            require_completed_quiet_defeat(self.program,self.work,self.game,self._native)
        from game_authored_object_measured import measured_object_view_scope
        with measured_object_view_scope(self.game):
            receipt=capture_scene_positions(self.program,self.work,self.game,
                location=self.game.botanical_context.location,encounter_id=self.encounter.id,
                geometry=self.encounter.geometry)
            native=capture_quiet_native_scene_receipt(self.program,self.work,self.game,self._native)
        return receipt,native

    def close(self,*,success):
        try:
            if self.game is not None and success:
                receipt,native=self._capture()
                from game_botanical_scene_elapsed import release_native_current
                release_native_current(self,receipt,native)
                # Both captures validate before either durable table is replaced.
                self.work.state.scene_positions[receipt.location]=receipt
                self.work.state.native_scene_receipts[native.location]=native
        finally:
            if self.game is not None:
                if self.work.game is not self.game:
                    raise ValueError('measured_quiet_current_work_game_changed')
                self.work.game=None
                self.game=None
            self._restore()
            self._retired=True


@contextmanager
def quiet_cast_geometry_owner(work,program,*,owner=None,session=None,retain=False):
    """Actual server-staged action round; never a caller-supplied frame/receipt.

    The cast-round owner and Work are copied together between accepted requests.
    The active Native owner checks custody on each synchronous read or action.
    The completed outer transaction closes and captures the spatial map.
    """
    from game_botanical_scene_elapsed import current_native_elapsed
    if _OWNER.get() is not None:
        raise ValueError('quiet_cast_nested_owner_refused')
    elapsed=current_native_elapsed(work.state,work.rng)
    if elapsed is None or elapsed.work is not work or elapsed.program is not program:
        raise ValueError('quiet_cast_actual_native_work_required')
    if owner is None:
        owner=QuietGeometryOwner(work,program,session=session)
        owner.bind()
    elif (type(owner) is not QuietGeometryOwner or owner._retired
            or owner.work is not work or owner.program is not program
            or owner.session is not session):
        raise ValueError('quiet_cast_actual_retained_owner_required')
    owner._identity()
    elapsed.bind_current(owner.game,owner._native)
    token=_OWNER.set(owner)
    success=False
    try:
        yield owner
        owner._identity()
        success=True
    finally:
        try:
            if not retain or not success:
                owner.close(success=success)
        finally:
            _OWNER.reset(token)


@contextmanager
def object_round_finish_geometry_owner(work,program,*,owner,session):
    """Exact retained object finish, including genuine quiet-to-combat retirement."""
    from adventure.district_object_round import ObjectActionRound
    from game_botanical_scene_elapsed import current_native_elapsed,require_object_round_retirement
    caller=sys._getframe(2)
    consumer=ObjectActionRound.scope.__wrapped__
    accepted=caller.f_locals.get('self')
    staged=caller.f_locals.get('staged')
    elapsed=current_native_elapsed(work.state,work.rng)
    if (caller.f_code is not consumer.__code__ or caller.f_globals is not consumer.__globals__
            or caller.f_locals.get('retain') is not False
            or caller.f_locals.get('session') is not session
            or type(accepted) is not ObjectActionRound or type(staged) is not ObjectActionRound
            or accepted is not getattr(session,'_pending_object_round',None)
            or staged.work is not work or staged.quiet is not owner or staged.native is not elapsed
            or type(owner) is not QuietGeometryOwner or owner._retired
            or owner.work is not work or owner.program is not program or owner.session is not session
            or elapsed is None or elapsed.work is not work or elapsed.program is not program
            or _OWNER.get() is not None):
        raise ValueError('actual_retained_object_finish_geometry_required')
    owner._identity()
    game=owner.game
    elapsed.bind_current(game,owner._native)
    token=_OWNER.set(owner)
    success=False
    try:
        yield owner
        if owner._retired:
            require_object_round_retirement(session,accepted,staged,owner,game)
        else:
            owner._identity()
        success=True
    finally:
        try:
            owner.close(success=success)
        finally:
            _OWNER.reset(token)


@contextmanager
def quiet_geometry_owner(work,program,*,session=None):
    owner=None
    if work.game is None:
        if _scene(program,work.state) is not None:
            owner=QuietGeometryOwner(work,program,session=session)
            # Validate before even a zero-time action can mutate another owner.
            owner.bind()
        elif any(unit.movement_mode=='flight' for unit in work.state.party.units.values()):
            raise ValueError('measured_quiet_airborne_current_frame_required')
    token=_OWNER.set(owner)
    success=False
    try:
        yield owner
        success=True
    finally:
        try:
            if owner is not None:
                owner.close(success=success)
        finally:
            _OWNER.reset(token)


def rebind_quiet_geometry_after_revival_restore(owner,pending,receipt,spatial,portable):
    """Only the canonical, preflighted actual quiet replay may reattach owners."""
    from game_c5_revivify_quiet_scene import validate_quiet_replay_attachment,_pin
    from game_botanical_scene_runtime import bind_scene_runtime,_SceneOwner
    validate_quiet_replay_attachment(owner,pending,receipt,spatial,portable)
    work,state=owner.work,owner.work.state
    captured=spatial.get('_botanical_scene_owner')
    native=current_native_scene_authority(owner.program,state)
    if (_OWNER.get() is not owner or work.game is not owner.game
            or work.revival_game is not pending or owner._expected_revival is not pending
            or type(captured) is not _SceneOwner or captured.work is not work
            or captured.program is not owner.program or captured.game is not owner.game
            or spatial.get('rng') is not work.rng
            or spatial.get('_revival_records') is not state.party.records
            or spatial.get('_native_corpse_stamps') is not state.native_corpse_stamps
            or set(portable)!=set(state.party.units)
            or any(spatial['units'].get(key) is not unit or portable[key][0] is not unit
                   for key,unit in state.party.units.items())
            or any(spatial['units'].get(unit.id) is not unit
                   for unit in (*native.units,*native.dead_bodies))
            or any(spatial['consumable_stock'].characters.get(key) is not record
                   for key,record in state.party.records.items())
            or set(portable)!=set(owner._portable)
            or any(_pin(portable[key][1:])!=_pin(owner._portable[key][1:]) for key in portable)
            or spatial['botanical_context'].location!=state.location
            or spatial['botanical_context'].encounter_id!=owner.encounter.id
            or spatial['botanical_context'].geometry!=owner.encounter.geometry):
        raise ValueError('measured_quiet_exact_canonical_projection_required')
    for name in ('_authored_object_owner','_monster_web_context'):
        binding=spatial.get(name)
        if binding is None or binding.program is not owner.program or binding.state is not state:
            raise ValueError('measured_quiet_exact_restored_source_bindings_required')
    # Every resource reference above was memo-paired with the restored State.
    # Supports/fall facts originate only in the admitted source capture. This
    # projection does not independently reset State, acknowledgements or RNG.
    owner.game.__dict__.clear()
    owner.game.__dict__.update(spatial)
    owner._portable=portable
    owner.receipt=state.scene_positions[state.location]
    owner._native=native
    from game_botanical_scene_elapsed import rebind_native_after_quiet_replay
    rebind_native_after_quiet_replay(owner,pending,receipt,spatial,portable)
    bind_scene_runtime(owner.game,owner.program,work)
    owner._identity()
    validate_scene_positions(owner.receipt,owner.program,state,location=state.location,
        encounter_id=owner.encounter.id,geometry=owner.encounter.geometry,game=owner.game)


def current_quiet_geometry_owner(work,program):
    owner=_OWNER.get()
    if owner is None:
        return None
    if owner.work is not work or owner.program is not program:
        raise ValueError('measured_quiet_actual_work_program_required')
    if owner._retired:
        return None
    owner.bind()
    owner._identity()
    return owner


def owned_quiet_simulation(state,rng):
    owner=_OWNER.get()
    if owner is not None:
        if owner.work.state is not state or owner.work.rng is not rng:
            raise ValueError('measured_quiet_actual_work_binding_required')
        if owner._retired:
            return None
        return owner.bind()
    if any(unit.movement_mode=='flight' for unit in state.party.units.values()):
        raise ValueError('measured_quiet_actual_current_frame_required')
    table=getattr(state,'scene_positions',None)
    if type(table) is dict and state.location in table:
        raise ValueError('measured_quiet_actual_work_binding_required')
    return None


def settle_quiet_flight(simulation):
    if not any(unit.movement_mode=='flight' for unit in simulation.units.values()):
        return ()
    settle=getattr(simulation,'_settle_lost_flight',None)
    if not callable(settle):
        raise ValueError('actual_measured_fly_consumer_required')
    return settle()
