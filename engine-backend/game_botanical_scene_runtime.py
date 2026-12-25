"""Actual Work/Game binding and genuine settled fall provenance preparation.

Flying/Falling p182, Other Creatures pp14-16, rules/SRD_CC_v5.2.pdf; NOTICE.
No fabricated source, resource owner, creature support, clock or fall RNG.
Shared Game MRO, canonical hydration, State8 and transaction hooks are separate.
"""
from __future__ import annotations

from dataclasses import dataclass
import random

from adventure.botanical_scene_positions import (ForcedFallEvent, SceneBody,
    body_row, bodies_intersect, source_fingerprints, _actual_game, _source, _hash)
from game_action_dispatch import DispatchResult


@dataclass(frozen=True)
class _SceneOwner:
    program: object
    work: object
    game: object
    location: str
    encounter_id: str
    source_sha256: str
    elapsed_rounds: int
    arena_round: int


@dataclass(frozen=True)
class _FallLedger:
    owner: _SceneOwner
    events: tuple[ForcedFallEvent,...]


def bind_scene_runtime(game,program,work):
    """Actual transaction/replay rebind, preserving current spatial facts."""
    from adventure.district import Work
    from game import GameSession
    if (not isinstance(work,Work) or not isinstance(game,GameSession) or work.game is not game
            or not isinstance(work.rng,random.Random) or game.rng is not work.rng):
        raise ValueError('scene_runtime_actual_work_game_rng_required')
    context=getattr(game,'botanical_context',None)
    if context is None:
        raise ValueError('scene_runtime_explicit_source_context_required')
    _actual_game(program,work.state,game,location=context.location,
        encounter_id=context.encounter_id,geometry=context.geometry)
    _,sd=source_fingerprints(program,work.state,location=context.location,
        encounter_id=context.encounter_id,geometry=context.geometry)
    previous=getattr(game,'_botanical_scene_owner',None)
    ledger=getattr(game,'_botanical_fall_ledger',None)
    if ledger is not None and (type(ledger) is not _FallLedger or ledger.owner is not previous
            or previous.location!=context.location or previous.encounter_id!=context.encounter_id
            or previous.source_sha256!=sd):
        raise ValueError('scene_runtime_stale_replay_owner')
    if type(game.round_number) is not int or game.round_number<0:
        raise ValueError('scene_runtime_actual_round_clock_required')
    owner=_SceneOwner(program,work,game,context.location,context.encounter_id,sd,
                      work.state.elapsed_rounds,max(1,game.round_number))
    game._botanical_scene_owner=owner
    game._botanical_fall_ledger=_FallLedger(owner,() if ledger is None else ledger.events)
    return owner


def _owner(game,program=None,state=None,*,check_source=True):
    owner=getattr(game,'_botanical_scene_owner',None)
    if (type(owner) is not _SceneOwner or owner.game is not game
            or owner.work.game is not game or owner.work.rng is not game.rng
            or program is not None and owner.program is not program
            or state is not None and owner.work.state is not state):
        raise ValueError('scene_runtime_actual_current_owner_required')
    context=game.botanical_context
    if context.location!=owner.location or context.encounter_id!=owner.encounter_id:
        raise ValueError('scene_runtime_changed_source_context')
    if check_source:
        _,sd=source_fingerprints(owner.program,owner.work.state,location=owner.location,
            encounter_id=owner.encounter_id,geometry=context.geometry)
        if sd!=owner.source_sha256:
            raise ValueError('scene_runtime_changed_source_geometry')
    return owner


def _actual_elapsed(owner):
    if owner.work.state.mode=='combat':
        return owner.elapsed_rounds+max(0,owner.game.round_number-owner.arena_round)
    now=getattr(owner.game,'_revival_now',None)
    if not callable(now):
        raise ValueError('scene_runtime_actual_quiet_interval_clock_required')
    value=now()
    if type(value) is not int or value<owner.elapsed_rounds:
        raise ValueError('scene_runtime_corrupt_actual_quiet_clock')
    return value


def _bodies(game):
    from adventure.botanical_runtime_bodies import runtime_body_facts
    owner=_owner(game)
    ids=owner.work.state.party.units
    actor=next((game.units[key] for key in ids if key in game.units),None)
    if actor is None:
        raise ValueError('scene_runtime_complete_actual_party_required')
    _,body,others=runtime_body_facts(game,actor,require_hero=True)
    from game_district_summons import is_arena_summon, validate_arena_summon
    rows=tuple(sorted((body_row(row) for row in (body,*others)),key=lambda row:row.id))
    for row in rows:
        if row.side == 'player' and row.id not in ids:
            unit = game.units.get(row.id)
            if unit is None or not is_arena_summon(unit):
                raise ValueError('scene_runtime_unowned_party_projection')
            validate_arena_summon(unit, ids)
    return rows


def _pairs(rows):
    return {(a.id,b.id) for index,a in enumerate(rows) for b in rows[index+1:]
            if bodies_intersect(a,b)}


def _same_space(a,b):
    # Incapacitation is actual resource/status state, not spatial provenance.
    return all(getattr(a,key)==getattr(b,key) for key in SceneBody.model_fields if key!='incapacitated')


def _closed_event_frame(event,owner):
    encounter,_,objects=_source(owner.program,owner.work.state,owner.location,
        owner.encounter_id,owner.game.botanical_context.geometry)
    from adventure.candidate_v6_validation import resolve_creature_v6
    native={row.actor:resolve_creature_v6(row.creature) for row in encounter.combatants}
    placements={row.object:row for row in objects}
    party=owner.work.state.party.units
    for frame in (event.before_bodies,event.after_bodies):
        if not set(party)<={row.id for row in frame}:
            raise ValueError('scene_runtime_fall_frame_complete_party_required')
        for row in frame:
            if row.id in party:
                unit=party[row.id]
                valid=(row.side=='player' and row.width==unit.footprint_w
                       and row.height==unit.footprint_h and row.body_feet==5 and row.size==unit.size)
            elif row.id in native:
                block=native[row.id]
                valid=(row.side=='ai' and row.width==row.height==block.footprint_squares
                       and row.body_feet=={'Giant Spider':10,'Awakened Tree':15}.get(block.srd_ref)
                       and row.size==block.size)
            elif row.id in placements:
                declared=placements[row.id]
                valid=(row.side=='scenery' and (row.x,row.y)==(declared.position.x,declared.position.y)
                       and row.width==declared.footprint_w and row.height==declared.footprint_h
                       and row.foot_feet==declared.foot_feet and row.body_feet==declared.body_feet)
            else:
                from game_district_summons import validate_summon_scene_body
                valid=validate_summon_scene_body(row,party)
            if (not valid or row.x+row.width>encounter.width or row.y+row.height>encounter.height
                    or encounter.geometry.ceiling_feet is not None
                    and row.foot_feet+row.body_feet>encounter.geometry.ceiling_feet):
                raise ValueError('scene_runtime_closed_source_fall_body_required')


def actual_fall_events(game,program,state):
    """Prune proof after actual separation; stale changed pairs refuse."""
    owner=_owner(game,program,state)
    ledger=getattr(game,'_botanical_fall_ledger',None)
    if type(ledger) is not _FallLedger or ledger.owner is not owner:
        raise ValueError('scene_runtime_actual_fall_ledger_required')
    rows={row.id:row for row in _bodies(game)}
    retained=[]
    for event in ledger.events:
        _closed_event_frame(event,owner)
        if (event.location!=owner.location or event.encounter_id!=owner.encounter_id
                or event.source_sha256!=owner.source_sha256
                or event.elapsed_rounds>state.elapsed_rounds):
            raise ValueError('scene_runtime_stale_fall_event')
        after=rows.get(event.actor_after.id)
        if after is None:
            raise ValueError('scene_runtime_missing_fall_actor')
        still=tuple(row for row in rows.values() if row.id!=after.id and bodies_intersect(after,row))
        if not still:
            continue
        if (not _same_space(after,event.actor_after) or len(still)!=len(event.intersecting_after)
                or any(not _same_space(a,b) for a,b in zip(still,event.intersecting_after,strict=True))):
            raise ValueError('scene_runtime_mutated_fall_overlap')
        retained.append(event)
    value=tuple(retained)
    game._botanical_fall_ledger=_FallLedger(owner,value)
    return value


def validate_actual_fall_provenance(game,program,state,events):
    recorded=actual_fall_events(game,program,state)
    if type(events) is not tuple or events!=recorded:
        raise ValueError('scene_runtime_unrecorded_or_mutated_fall_provenance')
    rows=_bodies(game)
    actual=_pairs(rows)
    if any(a.side=='scenery' or b.side=='scenery' for index,a in enumerate(rows)
           for b in rows[index+1:] if (a.id,b.id) in actual):
        raise ValueError('scene_runtime_no_solid_overlap_exception')
    proven={tuple(sorted((event.actor_after.id,other.id)))
            for event in recorded for other in event.intersecting_after}
    # Only intersecting pairs involving the actual party need spatial receipts.
    party=state.party.units
    required={pair for pair in actual if pair[0] in party or pair[1] in party}
    if required!=proven:
        raise ValueError('scene_runtime_unproven_voluntary_overlap')


def hydrate_campaign_fall_events(game,session,work,record):
    """Canonical full-record restore seam; parsing a raw row cannot mint proof.

    Persistence trusts validated complete snapshots for resources and provenance.
    No historical dice are rerolled. Root calls only from actual Campaign hydrate.
    """
    from adventure.campaign_state import CampaignRecord,validate_snapshot
    from adventure.district import DistrictSession
    from adventure.botanical_scene_positions import ScenePositionReceipt
    if type(record) is not CampaignRecord or not isinstance(session,DistrictSession):
        raise ValueError('scene_runtime_actual_campaign_record_required')
    validate_snapshot(record.snapshot,session)
    if (record.snapshot.state!=work.state or record.snapshot.rng.as_tuple()!=work.rng.getstate()):
        raise ValueError('scene_runtime_complete_campaign_restore_mismatch')
    program=session.program
    owner=_owner(game,program,work.state)
    receipts=getattr(work.state,'scene_positions',None)
    if type(receipts) is not dict or owner.location not in receipts:
        raise ValueError('scene_runtime_state8_receipts_consumer_required')
    receipt=receipts[owner.location]
    if type(receipt) is not ScenePositionReceipt:
        raise ValueError('scene_runtime_typed_campaign_receipt_required')
    events=receipt.forced_falls
    rows={row.id:row for row in _bodies(game)}
    for event in events:
        ForcedFallEvent.model_validate(event.model_dump())
        _closed_event_frame(event,owner)
        if (event.source_sha256!=owner.source_sha256 or event.location!=owner.location
                or event.encounter_id!=owner.encounter_id or event.elapsed_rounds>work.state.elapsed_rounds
                or event.actor_after.id not in rows
                or not _same_space(rows[event.actor_after.id],event.actor_after)
                or any(row.id not in rows or not _same_space(rows[row.id],row)
                       for row in event.intersecting_after)):
            raise ValueError('scene_runtime_stale_campaign_fall_event')
    game._botanical_fall_ledger=_FallLedger(owner,events)
    validate_actual_fall_provenance(game,program,work.state,events)


def require_live_district_restore(game,session,work):
    """Actual authoritative session read-set before a speculative quiet action."""
    from adventure.district import DistrictSession
    from adventure.botanical_scene_positions import ScenePositionReceipt,validate_stored_scene_receipt
    if not isinstance(session,DistrictSession) or session.program is not _owner(game).program:
        raise ValueError('scene_runtime_actual_district_restore_required')
    baseline=session._work
    if baseline is work or baseline.rng.getstate()!=work.rng.getstate():
        raise ValueError('scene_runtime_actual_speculative_rng_restore_required')
    table=getattr(baseline.state,'scene_positions',None)
    copied=getattr(work.state,'scene_positions',None)
    location=work.state.location
    if (type(table) is not dict or type(copied) is not dict or location!=baseline.state.location
            or table!=copied or type(table.get(location)) is not ScenePositionReceipt):
        raise ValueError('scene_runtime_authoritative_receipt_restore_required')
    if (baseline.state.model_dump(exclude={'party','messages'})
            !=work.state.model_dump(exclude={'party','messages'})):
        raise ValueError('scene_runtime_changed_speculative_state_before_restore')
    if baseline.state.party.records!=work.state.party.records:
        raise ValueError('scene_runtime_changed_records_before_restore')
    if set(baseline.state.party.units)!=set(work.state.party.units):
        raise ValueError('scene_runtime_complete_hero_restore_required')
    for key,unit in work.state.party.units.items():
        ignored={'position','species_id','facing'}
        if unit.model_dump(exclude=ignored)!=baseline.state.party.units[key].model_dump(exclude=ignored):
            raise ValueError('scene_runtime_changed_resources_before_restore')
    context=game.botanical_context
    validate_stored_scene_receipt(table[location],session.program,work.state,location=location,
        encounter_id=context.encounter_id,geometry=context.geometry)
    return copied[location]


def restore_district_fall_events(game,session,work):
    receipt=require_live_district_restore(game,session,work)
    owner=_owner(game,session.program,work.state)
    game._botanical_fall_ledger=_FallLedger(owner,receipt.forced_falls)
    validate_actual_fall_provenance(game,session.program,work.state,receipt.forced_falls)


def plan_scene_ground_approach(game,hero_id,endpoint,*,expected_origin):
    """Use exact a98cbe pure planner inside a genuine current Source/Work frame."""
    owner=_owner(game)
    unit=game.units.get(hero_id)
    if hero_id not in owner.work.state.party.units or unit is None:
        raise ValueError('scene_runtime_actual_owned_approach_hero_required')
    from game_botanical_object_support import current_object_support
    if unit.movement_mode=='ground' and current_object_support(game,unit) is not None:
        raise ValueError('scene_runtime_object_top_egress_consumer_required')
    from adventure.botanical_quiet_approach import plan_quiet_ground_approach
    return plan_quiet_ground_approach(game,unit,endpoint,expected_origin=expected_origin,
                                     expected_context=game.botanical_context)


class BotanicalSceneRuntimeMixin:
    """Install in genuine GameSession MRO, before the actual C5 flight consumer."""

    def _require_supported_action_consumer(self):
        support_check = getattr(self, '_check_botanical_support_action_consumer', None)
        if support_check is not None and support_check():
            return
        from game_botanical_object_support import current_object_support
        from game_district_summons import is_arena_summon
        for unit in self.units.values():
            if unit.controller=='player' and not is_arena_summon(unit) and unit.movement_mode=='ground':
                if current_object_support(self,unit) is not None:
                    raise ValueError('actual_supported_object_action_and_view_consumers_required')

    def _intercept_botanical_scene_runtime_action(self, action, proceed):
        """Enforce supported-action consumers before inner ground-only handlers."""
        # Until support-aware sight/reach/landing/egress and transport are joined,
        # the older ground-only consumers must not flatten an actual top.
        if getattr(self, '_botanical_scene_owner', None) is not None:
            self._require_supported_action_consumer()
        return DispatchResult.delegate()

    def _project_botanical_scene_runtime_state(self, proceed):
        if getattr(self,'_botanical_scene_owner',None) is not None:
            self._require_supported_action_consumer()
        return proceed()

    def _wrap_scene_runtime_settle_fall_plan(self, actor, plan, proceed):
        if getattr(self, '_botanical_scene_owner', None) is None:
            return proceed()
        owner = _owner(self)
        if plan.start.mode == 'ground':
            from game_botanical_support_egress import committed_step_bodies
            committed = committed_step_bodies(self, actor, plan)
            if committed is None:
                from game_botanical_object_support import support_loss_bodies
                _, physical = support_loss_bodies(self, actor)
            else:
                _, physical = committed
            before = {row.id: row for row in sorted(map(body_row, physical), key=lambda row: row.id)}
        else:
            before = {row.id: row for row in _bodies(self)}
        result = proceed()
        if result is None:
            return None  # Paused pre-landing for a measured Feather Fall Reaction continuation.
        from game_c5_flight import SettledFall
        if type(result) is not SettledFall:
            raise ValueError('scene_runtime_actual_settled_fall_result_required')
        # Other recipients of one destroyed top remain at their actual prior
        # feet until their own real callback. Read those transient spatial facts
        # only within this genuine settlement boundary.
        from game_botanical_object_support import destroyed_support_origin,support_loss_bodies
        from game_district_summons import is_arena_summon
        pending=[]
        for unit in self.units.values():
            if unit.controller!='player' or is_arena_summon(unit):
                continue
            try:
                destroyed_support_origin(self,unit)
                pending.append(unit)
            except ValueError:
                pass
        if pending:
            _,physical=support_loss_bodies(self,pending[0])
            after={row.id:row for row in sorted(map(body_row,physical),key=lambda row:row.id)}
        else:
            after={row.id:row for row in _bodies(self)}
        ledger=getattr(self,'_botanical_fall_ledger',None)
        if type(ledger) is not _FallLedger or ledger.owner is not owner:
            raise ValueError('scene_runtime_actual_fall_ledger_required')
        events=list(ledger.events)
        for result in (result,):
            if result.actor_id not in before or result.actor_id not in after:
                raise ValueError('scene_runtime_actual_fall_actor_required')
            a,b=before[result.actor_id],after[result.actor_id]
            intersections=tuple(row for row in after.values() if row.id!=b.id and bodies_intersect(b,row))
            actual_ids=tuple(row.id for row in intersections)
            if actual_ids!=result.overlapping_ids:
                raise ValueError('scene_runtime_actual_returned_fall_pairs_required')
            if any(row.side=='scenery' for row in intersections):
                raise ValueError('scene_runtime_no_solid_overlap_exception')
            if not intersections:
                continue
            event=ForcedFallEvent(location=owner.location,encounter_id=owner.encounter_id,
                source_sha256=owner.source_sha256,before_frame_sha256=_hash([r.model_dump(mode='json') for r in before.values()]),
                after_frame_sha256=_hash([r.model_dump(mode='json') for r in after.values()]),
                elapsed_rounds=_actual_elapsed(owner),actor_before=a,actor_after=b,
                before_bodies=tuple(before.values()),after_bodies=tuple(after.values()),
                intersecting_after=intersections,drop_feet=result.drop_feet,
                rolled_damage=result.rolled_damage,taken_damage=result.taken_damage)
            events=[old for old in events if old.actor_after.id!=b.id]
            events.append(event)
        self._botanical_fall_ledger=_FallLedger(owner,tuple(events))
        return result
