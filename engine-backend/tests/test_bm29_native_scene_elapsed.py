"""Actual Source birth, Work owners and elapsed causes; no journey acceptance.

Concentration p179, Death Saving Throws pp17-18, Rage p29, Fear p130,
Blindness/Deafness p113, Flying/Falling p182, rules/SRD_CC_v5.2.pdf; NOTICE.
Aid p107 / Combining Spell Effects p106 remain the reviewed Main dependency.
Foreign Fear anchors use the separately recorded 6 October human adaptation.
Synthetic authored fixtures exercise real factories/consumers/transactions.
"""
from copy import deepcopy
import json
import random

import pytest

from adventure import district_services as services
from adventure.botanical_scene_positions import (
    NativeSceneReceipt, first_native_scene_receipt, initialize_scene_positions,
    validate_native_scene_table, native_combat_resources,
)
from adventure.district import DistrictSession, Work
from adventure.progression import apply_class_level
from game_botanical_quiet import QuietGeometryOwner, current_quiet_geometry_owner
from game_botanical_creatures import MONSTER_WEB_USE,monster_web_available
from game_botanical_scene_elapsed import (
    native_elapsed_transaction, current_native_elapsed, source_unit,
    fear_retreat_anchor, foreign_source_visible, require_native_timer,
    local_source_areas, refuse_native_combat_interval,
    propose_legacy_area_origin_migration, historical_schema8_additive_shape,
    detached_native_fear_known_risks,
    validate_snapshot_area_origins,
)
from models import CharacterDraft, CastAction, MoveAction, SelectAction, SettleCombatAction, SettleMoveAction, Vec2
from srd.character import finalize_character
from srd.dice import Dice
from test_candidate import catalog
from test_candidate_v8 import cache_package, validate
from test_bm26b_contract import geometry


def source_session(*, two_rooms=False, seed=27, store=None, area_spell=None,
                   combat_routes=False, two_natives=False, first_entry=False, rest_hub=False,
                   ceiling_feet=None):
    raw = cache_package()
    raw['encounters'][0]['geometry'] = geometry(gallery=False)
    raw['encounters'][0]['geometry']['ceiling_feet'] = ceiling_feet
    native = raw['encounters'][0]['combatants'][0]
    native.update(x=7, y=8, facing='S')
    raw['routes'][0]['duration_rounds']=1
    raw['measured_scenes'] = [dict(location='room', encounter='encounter.probe',
        initial_deployment=dict(kind='existing_southern_formation',
            origin=dict(x=6, y=12), support_feet=0))]
    raw['object_placements'] = [dict(object='object.cabinet', location='room', encounter='encounter.probe',
        position=dict(x=5,y=10), footprint_w=1, footprint_h=1, support_feet=0,
        foot_feet=0, body_feet=5, solid=True, cover_degree='half', target_sample_offset_feet=5)]
    if two_natives:
        actor = deepcopy(next(row for row in raw['actors'] if row['id'] == native['actor']))
        actor.update(id='enemy.second')
        raw['actors'].append(actor)
        spec = deepcopy(native)
        spec.update(actor='enemy.second', x=2, y=8)
        raw['encounters'][0]['combatants'].append(spec)
    if two_rooms:
        actor = deepcopy(next(row for row in raw['actors'] if row['id'] == native['actor']))
        actor.update(id='enemy.hub', location='hub')
        raw['actors'].append(actor)
        encounter = deepcopy(raw['encounters'][0])
        encounter.update(id='encounter.hub', location='hub')
        reward = deepcopy(next(row for row in raw['rewards'] if row['id']==encounter['reward_event']))
        reward['id'] = 'encounter.hub_reward'
        raw['rewards'].append(reward)
        encounter['reward_event'] = reward['id']
        encounter['combatants'][0].update(actor='enemy.hub', x=11,y=5)
        encounter['combatants'] = encounter['combatants'][:1]
        # Each diagnostic encounter retains its own reward owner and fixed
        # callback; their existence is not a played resolution/reward claim.
        raw['encounters'].append(encounter)
        raw['measured_scenes'].append(dict(location='hub', encounter='encounter.hub',
            initial_deployment=dict(kind='existing_southern_formation',
                origin=dict(x=6,y=12), support_feet=0)))
    from test_candidate import action
    for encounter in raw['encounters']:
        encounter['resolution_reward_variants'] = dict(combat='won')
        raw['actions'].append(
            action(f"finish.{encounter['id']}", [dict(op='resolve_encounter', encounter=encounter['id'], method='combat')],
                where=encounter['location'], trigger='combat_resolved', encounter=encounter['id']))
        if combat_routes:
            raw['actions'].append(
                action(f"start.{encounter['id']}", [dict(op='start_encounter', encounter=encounter['id'])],
                    where=encounter['location'], confirmation=dict(text_id='message')))
    if combat_routes and two_rooms:
        raw['encounters'][0]['noise_locations'] = ['hub']
    if rest_hub:
        next(row for row in raw['locations'] if row['id']=='hub')['rest'] = dict(
            profile='existing_srd52_hub_rest', short_rest=True, long_rest_gp=None)
    ir = validate(raw)
    records = [finalize_character(CharacterDraft(name=key, species_id='human',
        background_id='soldier', class_id=key), character_id=key)
        for key in ('fighter','sorcerer','cleric','rogue')]
    if store is None:
        session = DistrictSession(ir, records, catalog=catalog(), rng=random.Random(seed))
    else:
        from adventure.campaign import CampaignSession
        session = CampaignSession.create(store,ir,records,catalog=catalog(),rng=random.Random(seed))
    state = session._work.state
    # Explicit synthetic initial Source setup, never earned play or migration.
    # Every native below is born by the real never-visited Source factory.
    for key, unit in state.party.units.items():
        apply_class_level(unit,3)
        apply_class_level(unit,5)
        record = state.party.records[key]
        record.class_level, record.subclass = unit.class_level, unit.subclass
        record.hp, record.hp_max = unit.hp, unit.hp_max
        if key=='sorcerer' and area_spell is not None:
            from srd.spell_access import recommended,validate as validate_spells,grant_selection,always_prepared
            choice=recommended('sorcerer',5,previous=unit.spell_selection)
            if area_spell not in choice.prepared and area_spell not in always_prepared('sorcerer',5):
                choice.prepared[0]=area_spell
            # Explicit valid initial build fixture, never earned advancement.
            choice=validate_spells('sorcerer',5,choice,context='creation')
            unit.spell_selection,unit.spell_selection_level=choice,5
            grant_selection(unit)
            record.spell_selection,record.spell_selection_level=choice.model_copy(deep=True),5
            record.granted_abilities=list(unit.granted_abilities)
    # The inherited door really requires the authored acceptance flag. Use its
    # actual action at the initial hub instead of bypassing route conditions.
    session.execute('accept', expected_revision=session.state.revision)
    state = session._work.state
    state.mode, state.active_encounter = 'explore', None
    for scene in session.program.measured_scenes:
        if first_entry and scene.location != session.ir.entry:
            continue  # Leave the destination truthful for the real travel birth.
        state.location = scene.location
        state.known_locations.add(scene.location)
        state.visited_locations.discard(scene.location)
        encounter = next(row for row in session.program.encounters if row.id == scene.encounter)
        state.scene_positions[scene.location] = initialize_scene_positions(session.program,state,{},
            location=scene.location,encounter_id=scene.encounter,geometry=encounter.geometry,
            deployment='attacking',approach='S')
        state.native_scene_receipts[scene.location] = first_native_scene_receipt(session.program,state)
        state.visited_locations.add(scene.location)
    state.location = session.ir.entry if first_entry else 'room'
    validate_native_scene_table(session.program,state)
    session._transaction(state.revision,lambda work: None)
    return session


def native(session, location='room'):
    receipt = session._work.state.native_scene_receipts[location]
    return next(iter((*receipt.units,*receipt.dead_bodies)))


def elapse(session, rounds=1):
    return session._transaction(session.state.revision,
        lambda work: services.elapse(work.state,rounds,work.rng), optional=True)


def actual_cast(session, ability, *, target=None, caster='sorcerer', aim=None):
    def mutate(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        actor = frame.units[caster]
        frame._start_individual_turn(actor)
        frame.selected_unit_id = actor.id
        kwargs = dict(unit_id=actor.id,ability_id=ability,confirm=True)
        if target is not None:
            kwargs['target_ids'] = [target]
        if ability == 'fear':
            kwargs['target']=Vec2(x=actor.position.x,y=actor.position.y-1)
        if aim is not None:
            kwargs['target']=Vec2(x=aim[0],y=aim[1])
        if ability == 'blindness_deafness':
            kwargs.pop('target_ids',None)
            kwargs['target_id'] = target
            kwargs['condition'] = 'blinded'
            before_slots = actor.spell_slots_2
        frame.apply(CastAction(**kwargs))
        for _ in range(128):
            if frame.pending_decision is not None:
                raise AssertionError('Fixture actual cast unexpectedly needs a decision')
            if frame._pending is None:
                break
            frame.apply(SettleMoveAction() if frame._pending.kind == 'move' else SettleCombatAction())
        else:
            raise AssertionError('Actual cast beats did not drain')
        if ability == 'blindness_deafness':
            assert frame.units[caster].spell_slots_2 == before_slots-1
            assert not frame.units[caster].action_available
        current_native_elapsed(work.state,work.rng)._sync_outcomes()
        # This synthetic helper calls the real arena resolver directly. Mirror
        # portable HP with the existing service consumer before Campaign save.
        services._sync_hp(work.state)
    return session._transaction(session.state.revision,mutate)


def complete(unit):
    # Native's serializer includes the six ordinarily excluded resource fields.
    from adventure.botanical_scene_positions import _complete_native_unit
    return _complete_native_unit(unit,mode='python')


def test_no_time_preserves_complete_actual_birth_resources_and_source_geometry():
    session = source_session(two_rooms=True)
    before = {key:complete(native(session,key)) for key in ('room','hub')}
    rng = session._work.rng.getstate()
    session._transaction(session.state.revision,lambda work: None)
    assert {key:complete(native(session,key)) for key in before} == before
    assert session._work.rng.getstate() == rng
    assert all(native(session,key).facing == 'S' for key in before)


def test_quiet_time_never_refills_real_native_web_or_action_resources():
    session = source_session(two_rooms=True)
    def spend(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        target = next(unit for unit in frame.units.values() if unit.controller=='ai')
        frame._hurt(target,3,Dice(work.rng))
        # Explicit spent-use fixture on the real printed resource key; it does
        # not claim a prior paid native Web action or manufacture a new use.
        target.feature_uses[MONSTER_WEB_USE] = 0
        target.action_available = target.bonus_available = target.reaction_available = False
        target.movement_remaining = 1
    session._transaction(session.state.revision,spend)
    before = complete(native(session))
    assert before['reaction_available'] is False
    assert not monster_web_available(native(session))
    rng = session._work.rng.getstate()
    elapse(session,12)
    after = complete(native(session))
    assert {key:after[key] for key in ('hp','feature_uses','action_available','bonus_available',
        'reaction_available','movement_remaining','position','facing','stat_block','species_id')} == {
        key:(True if key == 'reaction_available' else before[key]) for key in ('hp','feature_uses','action_available','bonus_available',
        'reaction_available','movement_remaining','position','facing','stat_block','species_id')}
    assert after['reaction_available'] is True
    assert session._work.rng.getstate() == rng
    assert not monster_web_available(native(session))
    assert all(row.elapsed_rounds == session.state.elapsed_rounds
               for row in session.state.native_scene_receipts.values())


def test_real_native_death_clock_body_and_no_party_material_or_spirit_grant():
    session = source_session()
    def kill(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        target = next(unit for unit in frame.units.values() if unit.controller=='ai')
        frame._hurt(target,target.hp+target.hp_max,Dice(work.rng))
        current_native_elapsed(work.state,work.rng)._sync_outcomes()
    session._transaction(session.state.revision,kill)
    corpse = complete(native(session))
    stamps, records = deepcopy((session.state.native_corpse_stamps,session.state.party.records))
    assert corpse['dead'] and corpse['hp']==0 and corpse['death_round']==session.state.elapsed_rounds
    elapse(session,100)
    assert complete(native(session)) == corpse
    assert session.state.native_corpse_stamps == stamps
    assert session.state.party.records == records
    assert native(session).id not in stamps
    assert session.state.actor_outcomes[native(session).id] == 'dead'


def test_source_concentration_expiry_removes_real_native_dependent_once():
    session = source_session()
    def attach(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        caster, target = frame.units['sorcerer'], next(u for u in frame.units.values() if u.controller=='ai')
        # Existing consumers on the genuine owners: this is a timer fixture,
        # not a claimed paid cast or new native factory.
        from game_c5_fear import FEAR_ABILITY
        frame._begin_concentration(caster,FEAR_ABILITY,[target])
        frame._add_status(caster,target,'fear',['frightened'],concentration=True,slot=3)
        caster.concentration_rounds_left = 1
    session._transaction(session.state.revision,attach)
    rng = session._work.rng.getstate()
    elapse(session)
    assert not native(session).status_sources and 'frightened' not in native(session).conditions
    assert not session.state.party.units['sorcerer'].concentrating_ability
    assert session._work.rng.getstate() == rng


@pytest.mark.parametrize('cause',['dead','incapacitated'])
def test_real_caster_loss_cleans_native_sources_without_foreign_body(cause):
    session = source_session(two_rooms=True)
    def attach(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        caster, target = frame.units['sorcerer'], next(u for u in frame.units.values() if u.controller=='ai')
        from game_c5_fear import FEAR_ABILITY
        frame._begin_concentration(caster,FEAR_ABILITY,[target])
        frame._add_status(caster,target,'fear',['frightened'],concentration=True,slot=3)
        if cause=='dead':
            frame._hurt(caster,caster.hp+caster.hp_max,Dice(work.rng))
        else:
            from srd.abilities import get_ability
            holder=frame.units['cleric']
            frame._begin_concentration(holder,get_ability('hold_person'),[caster])
            frame._add_status(holder,caster,'hold_person',['paralyzed','incapacitated'],concentration=True)
    session._transaction(session.state.revision,attach)
    elapse(session)
    assert 'frightened' not in native(session).conditions
    assert not session.state.party.units['sorcerer'].concentrating_ability


def test_retained_unconscious_is_valid_but_never_born_factory_does_not_recreate():
    session = source_session()
    def asleep(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        source = frame.units['sorcerer']
        target = next(u for u in frame.units.values() if u.controller=='ai')
        from srd.abilities import get_ability
        frame._begin_concentration(source,get_ability('sleep'),[target])
        source.concentration_rounds_left=2
        frame._add_status(source,target,'sleep',['unconscious','incapacitated'],concentration=True,stage='asleep')
        current_native_elapsed(work.state,work.rng)._sync_outcomes()
    session._transaction(session.state.revision,asleep)
    assert session.state.actor_outcomes[native(session).id]=='unconscious'
    validate_native_scene_table(session.program,session._work.state)
    elapse(session,2)
    assert session.state.actor_outcomes[native(session).id]=='alive'
    assert 'unconscious' not in native(session).conditions
    state = deepcopy(session._work.state)
    state.native_scene_receipts.clear()
    state.visited_locations.discard('room')
    state.actor_outcomes[native(session).id]='unconscious'
    with pytest.raises(ValueError,match='cannot_recreate_spent'):
        first_native_scene_receipt(session.program,state)


def test_native_status_save_uses_work_rng_and_source_side_expiry_exactly_once():
    session = source_session(two_rooms=True)
    def afflict(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        target = next(u for u in frame.units.values() if u.controller=='ai')
        frame._add_status(frame.units['sorcerer'],target,'blindness_deafness',['blinded'],rounds=3)
        target.status_sources[-1]['dc']=100  # Explicit save fixture, not an earned cast DC.
    session._transaction(session.state.revision,afflict)
    expected = random.Random()
    expected.setstate(session._work.rng.getstate())
    expected.randint(1,20)
    elapse(session)
    assert session._work.rng.getstate()==expected.getstate()
    effect = next(e for e in native(session).status_sources if e['spell']=='blindness_deafness')
    assert effect['rounds']==2
    assert 'blinded' in native(session).conditions


@pytest.mark.parametrize('change',['rng_alias','state_alias','source_hash','caster_copy'])
def test_preflight_identity_failure_discards_entire_work_rng_and_native_resources(change):
    session = source_session(two_rooms=True)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    def break_owner(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        if change=='rng_alias':
            frame.rng = deepcopy(work.rng)
        elif change=='state_alias':
            work.state = deepcopy(work.state)
        elif change=='source_hash':
            receipt = work.state.native_scene_receipts['hub']
            work.state.native_scene_receipts['hub'] = receipt.model_copy(update={'source_sha256':'0'*64})
        else:
            frame.units['sorcerer'] = frame.units['sorcerer'].model_copy(deep=True)
        services.elapse(work.state,1,work.rng)
    with pytest.raises(ValueError):
        session._transaction(session.state.revision,break_owner)
    assert session._work.state==before.state and session._work.rng.getstate()==rng
    assert session._work.game is None


def test_no_caller_constructed_quiet_owner_grants_native_timed_permission():
    session = source_session()
    native(session).timed_conditions['diagnostic.pending']=2
    work = deepcopy(session._work)
    before, rng = deepcopy(work.state), work.rng.getstate()
    with pytest.raises(ValueError,match='actual_elapsed_condition_consumer'):
        QuietGeometryOwner(work,session.program,session=session).bind()
    assert work.state==before and work.rng.getstate()==rng and work.game is None


def test_stale_native_clock_is_refused_before_rolls_and_never_blanket_recaptured():
    session = source_session()
    target = native(session)
    target.timed_conditions['diagnostic.pending']=2
    session._work.state.elapsed_rounds += 1
    before, rng = deepcopy(session._work.state), session._work.rng.getstate()
    with pytest.raises(ValueError,match='actual_elapsed_condition_consumer'):
        elapse(session)
    assert session._work.state==before and session._work.rng.getstate()==rng


def test_native_timed_combat_binding_retains_refusal_without_real_combat_custody():
    session = source_session(two_rooms=True)
    target = native(session,'hub')
    target.timed_conditions['diagnostic.pending']=2
    work = deepcopy(session._work)
    before, rng = deepcopy(work.state), work.rng.getstate()
    with pytest.raises(ValueError,match='combat_custody_clock_consumer'):
        refuse_native_combat_interval(work.state,work.rng,1)
    assert work.state==before and work.rng.getstate()==rng


def test_strict_restart_snapshot_retains_complete_birth_and_actual_death_owners():
    session = source_session(two_rooms=True)
    def kill(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        target = next(u for u in frame.units.values() if u.controller=='ai')
        frame._hurt(target,target.hp+target.hp_max,Dice(work.rng))
        current_native_elapsed(work.state,work.rng)._sync_outcomes()
    session._transaction(session.state.revision,kill)
    elapse(session,3)
    rows = {key:NativeSceneReceipt.model_validate_json(receipt.model_dump_json())
        for key,receipt in session.state.native_scene_receipts.items()}
    state = deepcopy(session._work.state)
    state.native_scene_receipts = rows
    validate_native_scene_table(session.program,state)
    assert {key:json.loads(row.model_dump_json()) for key,row in rows.items()} == {
        key:json.loads(row.model_dump_json()) for key,row in session.state.native_scene_receipts.items()}
    assert rows['room'].dead_bodies and not rows['room'].units
    assert rows['hub'].units and not rows['hub'].dead_bodies


def test_actual_paid_fear_cast_slots_remain_spent_during_owned_elapsed():
    session=source_session()
    slots=session.state.party.units['sorcerer'].spell_slots_3
    actual_cast(session,'fear')
    assert session.state.party.units['sorcerer'].spell_slots_3==slots-1
    elapse(session,2)
    assert session.state.party.units['sorcerer'].spell_slots_3==slots-1


def test_actual_travel_uses_last_committed_source_presence_for_foreign_fear():
    session=source_session(two_rooms=True)
    def attach_and_move(work):
        frame=current_quiet_geometry_owner(work,session.program).game
        caster=frame.units['sorcerer']
        target=next(u for u in frame.units.values() if u.controller=='ai')
        from game_c5_fear import FEAR_ABILITY
        frame._begin_concentration(caster,FEAR_ABILITY,[target])
        frame._add_status(caster,target,'fear',['frightened'],concentration=True,slot=3)
        target.status_sources[-1]['dc']=100  # Timer/route fixture; not a paid spell DC.
        frame._start_individual_turn(caster)
        frame.apply(SelectAction(unit_id=caster.id))
        frame.apply(MoveAction(unit_id=caster.id,target=Vec2(x=7,y=11)))
        while frame._pending is not None:
            frame.apply(SettleMoveAction())
    session._transaction(session.state.revision,attach_and_move)
    prior=session.state.scene_positions['room']
    row=next(row for row in prior.heroes if row.hero_id=='sorcerer')
    assert (row.x,row.y)==(7,11)
    route=next(route.id for route in session.program.routes if {route.start,route.end}=={'hub','room'})
    session.travel(route,expected_revision=session.state.revision)
    assert session.state.location=='hub'
    expected=random.Random()
    expected.setstate(session._work.rng.getstate())
    # The actual compelled Spider turn rolls Recharge before its Fear retry.
    expected.randint(1,6)
    expected.randint(1,20)
    witnessed=[]
    def inspect_and_elapse(work):
        services.elapse(work.state,1,work.rng)
        # The completed interval discarded disposable timers. Recreate no body;
        # anchor provenance is verified by the actual next detached consumer.
        witnessed.append(work.state.scene_positions['room'])
    session._transaction(session.state.revision,inspect_and_elapse)
    assert session._work.rng.getstate()==expected.getstate()
    assert witnessed[0].heroes==session.state.scene_positions['room'].heroes
    assert next(e for e in native(session).status_sources if e['spell']=='fear')['source']=='sorcerer'
    assert session.state.party.units['sorcerer'].concentration_rounds_left==7


def test_detached_fear_uses_real_source_without_local_caster_or_target_authority(monkeypatch):
    session=source_session(two_rooms=True)
    seen=[]
    from game_status import StatusAbilityMixin
    original=StatusAbilityMixin._status_tick
    def observe(frame,*args,**kwargs):
        timer=require_native_timer(frame)
        if timer is not None:
            source=source_unit(frame,'sorcerer')
            target=next(u for u in frame.units.values() if u.controller=='ai')
            anchor=fear_retreat_anchor(frame,source)
            assert source is timer.state.party.units['sorcerer']
            assert source.id not in frame.units
            assert foreign_source_visible(frame,target,source) is False
            assert anchor.receipt is timer.state.scene_positions['hub']
            assert timer.game is frame and (timer.interval_start,timer.interval_end)==(0,1)
            assert all(unit.controller!='player' for unit in frame.units.values())
            seen.append((anchor.x,anchor.y))
        return original(frame,*args,**kwargs)
    monkeypatch.setattr(StatusAbilityMixin,'_status_tick',observe)
    elapse(session)
    assert seen and set(seen)=={(7,12)}


def test_missing_historical_fear_anchor_refuses_without_source_or_rng_mutation():
    session=source_session(two_rooms=True)
    route=next(route.id for route in session.program.routes if {route.start,route.end}=={'hub','room'})
    session.travel(route,expected_revision=session.state.revision)
    def attach(work):
        frame=current_quiet_geometry_owner(work,session.program).game
        source=frame.units['sorcerer']
        target=next(u for u in frame.units.values() if u.controller=='ai')
        from game_c5_fear import FEAR_ABILITY
        frame._begin_concentration(source,FEAR_ABILITY,[target])
        frame._add_status(source,target,'fear',['frightened'],concentration=True,slot=3)
        target.status_sources[-1]['dc']=100
    session._transaction(session.state.revision,attach)
    session.travel(route,expected_revision=session.state.revision)
    before,rng=deepcopy(session._work.state),session._work.rng.getstate()
    def no_anchor(work):
        del work.state.scene_positions['hub']
        services.elapse(work.state,1,work.rng)
    # Removing an original spatial row is refused by the exact owner graph
    # before the later historical-anchor reader can run.
    with pytest.raises(ValueError,match='^native_elapsed_current_spatial_work_graph_required$'):
        session._transaction(session.state.revision,no_anchor)
    assert session._work.state==before and session._work.rng.getstate()==rng


def test_genuine_pack_torch_fuel_party_clock_and_native_timers_are_once():
    from srd.carried_light import PACK_LIGHTS
    session=source_session(two_rooms=True)
    record=session.state.party.records['fighter']
    pack=next(item.id for item in record.carried if 'torch' in PACK_LIGHTS.get(item.id,{}))
    session.light('unpack','fighter',pack,expected_revision=session.state.revision)
    session.equip('fighter','main_hand','torch',expected_revision=session.state.revision)
    session.light('ignite','fighter','torch',expected_revision=session.state.revision)
    before=deepcopy(session.state.party)
    now=session.state.elapsed_rounds
    elapse(session,3)
    assert session.state.elapsed_rounds==now+3
    assert session.state.party.records['fighter'].light_state['fuel']['torch']==(
        before.records['fighter'].light_state['fuel']['torch']-3)
    assert session.state.party.records['fighter'].carried==before.records['fighter'].carried
    assert session.state.party.units['sorcerer'].spell_slots_3==before.units['sorcerer'].spell_slots_3


def test_short_rest_recovers_only_actual_party_and_never_native_spent_resources():
    session=source_session(two_rooms=True,rest_hub=True)
    route=next(route.id for route in session.program.routes if {route.start,route.end}=={'hub','room'})
    def spend(work):
        frame=current_quiet_geometry_owner(work,session.program).game
        target=next(u for u in frame.units.values() if u.controller=='ai')
        frame._hurt(target,3,Dice(work.rng))
        target.feature_uses[MONSTER_WEB_USE]=0
    session._transaction(session.state.revision,spend)
    before=complete(native(session))
    session.travel(route,expected_revision=session.state.revision)
    session.rest('short',expected_revision=session.state.revision)
    assert native(session).hp==before['hp']
    assert native(session).feature_uses==before['feature_uses']
    assert native(session).position.model_dump()==before['position']
    assert session.state.native_scene_receipts['room'].elapsed_rounds==session.state.elapsed_rounds
    session.finish_rest(expected_revision=session.state.revision)
    session.travel(route,expected_revision=session.state.revision)
    assert native(session).hp==before['hp'] and native(session).feature_uses==before['feature_uses']


def test_actual_campaign_restart_preserves_two_room_native_rng_and_resources(tmp_path):
    from adventure.campaign import CampaignSession
    from adventure.campaign_store import CampaignStore
    session=source_session(two_rooms=True,store=CampaignStore(tmp_path))
    elapse(session,3)
    restarted=CampaignSession.resume(CampaignStore(tmp_path),session.instance_id,session.ir,catalog=catalog())
    assert restarted.state==session.state
    assert restarted._work.rng.getstate()==session._work.rng.getstate()
    elapse(restarted,2)
    after=CampaignSession.resume(CampaignStore(tmp_path),session.instance_id,session.ir,catalog=catalog())
    assert after.state==restarted.state
    assert after._work.rng.getstate()==restarted._work.rng.getstate()


@pytest.mark.parametrize('failure',['cas','sqlite'])
def test_failed_real_campaign_publish_preserves_sqlite_rows_work_rng_and_receipts(tmp_path,monkeypatch,failure):
    from adventure.campaign_store import CampaignStore,CampaignConflict
    from storage_records import RecordUnavailable
    import sqlite3
    store=CampaignStore(tmp_path)
    session=source_session(two_rooms=True,store=store)
    def afflict(work):
        frame=current_quiet_geometry_owner(work,session.program).game
        target=next(u for u in frame.units.values() if u.controller=='ai')
        frame._add_status(frame.units['sorcerer'],target,'blindness_deafness',['blinded'],rounds=3)
        target.status_sources[-1]['dc']=100
    session._transaction(session.state.revision,afflict)
    before,rng=deepcopy(session._work.state),session._work.rng.getstate()
    with sqlite3.connect(store.path) as db:
        row=db.execute('SELECT * FROM campaigns WHERE id=?',(session.instance_id,)).fetchone()
    def fail(*args,**kwargs):
        raise CampaignConflict('actual injected CAS failure') if failure=='cas' else sqlite3.OperationalError('actual injected write failure')
    monkeypatch.setattr(store,'put' if failure=='cas' else '_write',fail)
    with pytest.raises(CampaignConflict if failure=='cas' else RecordUnavailable) as refused:
        elapse(session)
    if failure == 'sqlite':
        assert type(refused.value.__cause__) is sqlite3.OperationalError
        assert str(refused.value.__cause__) == 'actual injected write failure'
    assert session._work.state==before and session._work.rng.getstate()==rng
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT * FROM campaigns WHERE id=?',(session.instance_id,)).fetchone()==row


def test_actual_cunning_poison_timer_retries_and_expires_on_its_real_source_side():
    session=source_session(seed=2)
    def poison(work):
        frame=current_quiet_geometry_owner(work,session.program).game
        target=next(u for u in frame.units.values() if u.controller=='ai')
        # Actual rider consumer installs the registered timer on genuine Units.
        # This fixture certifies the elapsed carrier, not an offered paid strike.
        frame._apply_c5_strike_rider(frame.units['rogue'],target,'cunning_strike_poison')
    session._transaction(session.state.revision,poison)
    assert next(e for e in native(session).status_sources if e['spell']=='cunning_strike_poison')['rounds']==10
    expected=random.Random()
    expected.setstate(session._work.rng.getstate())
    expected.randint(1,20)
    records=deepcopy(session.state.party.records)
    elapse(session)
    assert session._work.rng.getstate()==expected.getstate()
    assert next(e for e in native(session).status_sources if e['spell']=='cunning_strike_poison')['rounds']==9
    assert session.state.party.records==records


def test_actual_fly_expiry_uses_real_fall_consumer_rng_body_and_hp_once(monkeypatch):
    from game_botanical_quiet_movement import QuietFlightTarget,QuietMoveBegin
    from test_bm29_quiet_movement import drain
    from game_c5_flight import C5FlightMixin, SettledFall
    session=source_session(ceiling_feet=20)
    actual_cast(session,'fly',target='fighter')
    actor=session.state.party.units['fighter']
    pending=session.begin_quiet_movement(QuietMoveBegin(type='quiet_move_begin',hero=actor.id,
        target=QuietFlightTarget(x=actor.position.x,y=actor.position.y,height_feet=10)),
        expected_revision=session.state.revision)
    drain(session,pending)
    def ascend(work):
        frame=current_quiet_geometry_owner(work,session.program).game
        # A shortened surviving source clock is an explicit expiry fixture.
        frame.units['sorcerer'].concentration_rounds_left=1
    session._transaction(session.state.revision,ascend)
    prior=session.state.scene_positions['room']
    assert next(row for row in prior.heroes if row.hero_id=='fighter').absolute_feet==10
    hp=session.state.party.units['fighter'].hp
    native_before=complete(native(session))
    outcomes_before=deepcopy(session.state.actor_outcomes)
    expected=random.Random()
    expected.setstate(session._work.rng.getstate())
    damage=expected.randint(1,6)
    actual_fall = C5FlightMixin._settle_fall_plan
    settled = []
    def observe(game, actor, plan):
        result = actual_fall(game, actor, plan)
        if actor.id == 'fighter':
            assert type(result) is SettledFall and result.actor_id == actor.id
            settled.append(result)
        return result
    monkeypatch.setattr(C5FlightMixin, '_settle_fall_plan', observe)
    elapse(session)
    target=session.state.party.units['fighter']
    assert target.movement_mode=='ground' and target.flight_altitude_feet==0
    assert target.hp==hp-damage and session.state.party.records['fighter'].hp==target.hp
    assert session._work.rng.getstate()==expected.getstate()
    assert len(settled) == 1
    assert (settled[0].drop_feet, settled[0].rolled_damage, settled[0].taken_damage) == (10, damage, damage)
    assert settled[0].overlapping_ids == ()
    # This durable ledger grants overlap exceptions, not a log of all falls.
    assert session.state.scene_positions['room'].forced_falls == prior.forced_falls
    assert complete(native(session))==native_before
    assert session.state.actor_outcomes==outcomes_before
    after=deepcopy(session.state.scene_positions['room'].forced_falls)
    elapse(session)
    assert len(settled) == 1
    assert target.hp==session.state.party.units['fighter'].hp
    assert session.state.scene_positions['room'].forced_falls==after
    assert complete(native(session))==native_before
    assert session.state.actor_outcomes==outcomes_before


def test_genuine_stale_campaign_owner_fails_before_any_native_roll_or_sqlite_write(tmp_path):
    from adventure.campaign import CampaignSession
    from adventure.campaign_store import CampaignStore,CampaignConflict
    import sqlite3
    store=CampaignStore(tmp_path)
    winner=source_session(two_rooms=True,store=store)
    stale=CampaignSession.resume(CampaignStore(tmp_path),winner.instance_id,winner.ir,catalog=catalog())
    before,rng=deepcopy(stale._work.state),stale._work.rng.getstate()
    elapse(winner)
    with sqlite3.connect(store.path) as db:
        row=db.execute('SELECT * FROM campaigns WHERE id=?',(winner.instance_id,)).fetchone()
    with pytest.raises(CampaignConflict,match='revision changed'):
        elapse(stale)
    assert stale._work.state==before and stale._work.rng.getstate()==rng
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT * FROM campaigns WHERE id=?',(winner.instance_id,)).fetchone()==row


def historical_complete_area_payload():
    """Synthetic serialization areas on complete genuinely Source-born rows.

    These raw archival fields test shape migration only. They are never installed
    as spell effects or admitted as live Source/cast/timer permission.
    """
    from adventure.campaign_state import Snapshot,RandomState
    from models import AreaEffect
    session=source_session(two_rooms=True)
    def die(work):
        frame=current_quiet_geometry_owner(work,session.program).game
        target=next(unit for unit in frame.units.values() if unit.controller=='ai')
        frame._hurt(target,target.hp+target.hp_max,Dice(work.rng))
        current_native_elapsed(work.state,work.rng)._sync_outcomes()
    session._transaction(session.state.revision,die)
    snapshot=Snapshot(state=session.state,rng=RandomState.capture(session._work.rng.getstate())).model_dump(mode='json')
    state=snapshot['state']
    party=state['party']['units']['sorcerer']
    living=state['native_scene_receipts']['hub']['units'][0]
    dead=state['native_scene_receipts']['room']['dead_bodies'][0]
    for unit in (party,living,dead):
        area=AreaEffect(id='archive.'+unit['id'],ability_id='web',source_id=unit['id'],
            origin=Vec2(x=unit['position']['x'],y=unit['position']['y']),tiles=[],slot_level=2).model_dump(mode='json')
        area.pop('measured_source_origin')
        unit['area_effects']=[area]
    # A represented historical backup is raw serialization, not a second Unit.
    party['wild_shape_backup']['area_effects']=deepcopy(party['area_effects'])
    for record in state['authored_objects'].values():
        assert record.pop('burning') is None
    from adventure.campaign_state import SCHEMA13_STATE_DEFAULTS
    from models import SCHEMA12_RECORD_DEFAULTS, SCHEMA12_UNIT_DEFAULTS
    for field in SCHEMA13_STATE_DEFAULTS:
        state.pop(field, None)
    for unit_row in (*state['party']['units'].values(),
                     *(u for r in state['native_scene_receipts'].values() for u in (*r['units'], *r['dead_bodies']))):
        for field in SCHEMA12_UNIT_DEFAULTS:
            unit_row.pop(field, None)
        unit_row.pop('wild_shape_forms', None)
    for rec in state['party']['records'].values():
        for field in SCHEMA12_RECORD_DEFAULTS:
            rec.pop(field, None)
        rec.pop('wild_shape_forms', None)
    return session,dict(schema_version=8,format='district-campaign',migrations=[],
        snapshot=snapshot,precombat=deepcopy(snapshot))


def archival_areas(state):
    return (state['party']['units']['sorcerer']['area_effects'][0],
        state['party']['units']['sorcerer']['wild_shape_backup']['area_effects'][0],
        state['native_scene_receipts']['hub']['units'][0]['area_effects'][0],
        state['native_scene_receipts']['room']['dead_bodies'][0]['area_effects'][0])


def test_explicit_schema8_area_migration_closes_all_complete_unit_owners_without_new_authority():
    session,old=historical_complete_area_payload()
    before=deepcopy(old)
    rng=session._work.rng.getstate()
    successor=propose_legacy_area_origin_migration(old)
    expected=deepcopy(old)
    for key in ('snapshot','precombat'):
        for area in archival_areas(expected[key]['state']):
            area['measured_source_origin']=None
    assert successor==expected and old==before
    assert successor['schema_version']==8 and successor['migrations']==[]
    assert successor['snapshot']['rng']==old['snapshot']['rng']
    assert session._work.rng.getstate()==rng
    assert propose_legacy_area_origin_migration(successor)==successor


def test_root_combined_successor_adds_only_area_none_and_burning_none_in_both_snapshots():
    from adventure import campaign_state as cs
    from adventure.campaign_state import Snapshot
    _,old=historical_complete_area_payload()
    before=deepcopy(old)
    successor=cs._v8_to_v9(old)
    expected=propose_legacy_area_origin_migration(old)
    expected['schema_version']=9
    expected['migrations']=[cs.RECORD_V8_TO_V9]
    for key in ('snapshot','precombat'):
        for record in expected[key]['state']['authored_objects'].values():
            record['burning']=None
    assert cs.CURRENT_SCHEMA==13 and successor==expected and old==before
    for key in ('snapshot','precombat'):
        Snapshot.model_validate_json(json.dumps(cs._v12_to_v13(cs._v11_to_v12(cs._v10_to_v11(cs._v9_to_v10(successor))))[key]))


@pytest.mark.parametrize('checkpoint',['snapshot','precombat'])
@pytest.mark.parametrize('owner',[0,1,2,3])
def test_new_snapshot_missing_origin_including_represented_backup_is_damage(checkpoint,owner):
    from adventure import campaign_state as cs
    from adventure.campaign_state import Snapshot
    _,old=historical_complete_area_payload()
    current=cs._v12_to_v13(cs._v11_to_v12(cs._v10_to_v11(cs._v9_to_v10(cs._v8_to_v9(old)))))
    del archival_areas(current[checkpoint]['state'])[owner]['measured_source_origin']
    before=deepcopy(current)
    with pytest.raises(ValueError,match='incomplete_campaign_snapshot|native_scene_incomplete_nested_unit_snapshot'):
        Snapshot.model_validate_json(json.dumps(current[checkpoint]))
    assert current==before


def test_area_migration_preserves_existing_non_null_origin_and_burning_cursor_exactly():
    from adventure import campaign_state as cs
    from adventure.campaign_state import Snapshot
    session,old=historical_complete_area_payload()
    receipt=session.state.scene_positions['room']
    origin=dict(location=receipt.location,encounter_id=receipt.encounter_id,source_sha256=receipt.source_sha256)
    for key in ('snapshot','precombat'):
        for area in archival_areas(old[key]['state']):
            area['measured_source_origin']=deepcopy(origin)
        records=old[key]['state']['authored_objects']
        assert records
        next(iter(records.values()))['burning']=dict(ignited_round=0,last_tick_round=0)
    before=deepcopy(old)
    result=cs._v8_to_v9(old)
    for key in ('snapshot','precombat'):
        assert archival_areas(result[key]['state'])==archival_areas(before[key]['state'])
        assert result[key]['state']['authored_objects']==before[key]['state']['authored_objects']
        Snapshot.model_validate_json(json.dumps(cs._v12_to_v13(cs._v11_to_v12(cs._v10_to_v11(cs._v9_to_v10(result))))[key]))
    assert old==before


@pytest.mark.parametrize('damage',['wrong_owner','missing_resource','corrupt_origin','corrupt_burning','destroyed_burning'])
def test_schema_successor_never_repairs_other_nested_damage(damage):
    from adventure import campaign_state as cs
    from adventure.campaign_state import Snapshot
    _,old=historical_complete_area_payload()
    area=archival_areas(old['snapshot']['state'])[1]
    if damage=='wrong_owner':
        area['source_id']='absent.source'
    elif damage=='missing_resource':
        del old['snapshot']['state']['party']['units']['sorcerer']['spell_slots_3']
    elif damage=='corrupt_origin':
        area['measured_source_origin']=dict(location='room',encounter_id='encounter.probe',source_sha256='bad')
    else:
        record=next(iter(old['snapshot']['state']['authored_objects'].values()))
        record['burning']=dict(ignited_round=True,last_tick_round=0)
        if damage=='destroyed_burning':
            record.update(hp=0,burning=dict(ignited_round=0,last_tick_round=0))
    before=deepcopy(old)
    with pytest.raises(ValueError):
        successor=cs._v8_to_v9(old)
        Snapshot.model_validate_json(json.dumps(cs._v12_to_v13(cs._v11_to_v12(cs._v10_to_v11(cs._v9_to_v10(successor))))['snapshot']))
    assert old==before


def test_schema8_manual_digest_strips_only_migrated_none_and_keeps_real_provenance():
    from adventure import campaign_state as cs
    from campaign_manual_saves import _legacy_shape,ManualSave
    session,old=historical_complete_area_payload()
    successor=cs._v8_to_v9(old)
    state=successor['snapshot']['state']
    before=deepcopy(state)
    assert historical_schema8_additive_shape(state)==old['snapshot']['state']
    assert _legacy_shape(deepcopy(state),8)==old['snapshot']['state']
    assert _legacy_shape(deepcopy(state),9)==state
    assert ManualSave.model_fields['version'].default==13 and state==before
    receipt=session.state.scene_positions['room']
    origin=dict(location=receipt.location,encounter_id=receipt.encounter_id,source_sha256=receipt.source_sha256)
    archival_areas(state)[1]['measured_source_origin']=origin
    next(iter(state['authored_objects'].values()))['burning']=dict(ignited_round=0,last_tick_round=0)
    shape=_legacy_shape(deepcopy(state),8)
    assert archival_areas(shape)[1]['measured_source_origin']==origin
    assert next(iter(shape['authored_objects'].values()))['burning']==dict(ignited_round=0,last_tick_round=0)
    assert shape!=old['snapshot']['state']
    malformed=deepcopy(state)
    malformed['native_scene_receipts']['phantom']={'diagnostic':'must_remain_hashed'}
    assert historical_schema8_additive_shape(malformed)==malformed


@pytest.mark.parametrize(('published_version', 'shape'), [(8, 'full'), (8, 'wave_a'), (8, 'feature_latch'), (9, 'before_c2'), (10, 'full')])
def test_combined_area_shape_preserves_published_save_lineages(published_version, shape):
    from adventure.campaign_state import Snapshot, migrate_record_payload
    from campaign_manual_saves import _legacy_shape
    from game_botanical_scene_elapsed import _serialized_unit_rows

    _, released = historical_complete_area_payload()
    if published_version >= 9:
        from adventure.campaign_state import _v8_to_v9, _v9_to_v10

        released = _v8_to_v9(released)
        if published_version == 10:
            released = _v9_to_v10(released)
    for key in ('snapshot', 'precombat'):
        for area in archival_areas(released[key]['state']):
            if shape in {'full', 'feature_latch'}:
                area['meta'] = {'non_concentration': True, 'rounds_left': 2}
            else:
                del area['meta']
        for unit in _serialized_unit_rows(released[key]['state']):
            if shape in {'full', 'wave_a'}:
                unit['last_weapon_hit_critical'] = True
            elif shape == 'feature_latch':
                unit['feature_uses']['last_weapon_hit_critical'] = 1
    original = deepcopy(released)
    combined = migrate_record_payload(released)
    assert released == original
    assert combined['schema_version'] == 13
    for key in ('snapshot', 'precombat'):
        Snapshot.model_validate_json(json.dumps(combined[key]))
        state = combined[key]['state']
        retained = _legacy_shape(deepcopy(state), published_version, c2_shape=shape)
        assert retained == original[key]['state']
        if shape in {'full', 'feature_latch'}:
            optional = _legacy_shape(deepcopy(state), published_version, c2_shape='before_c2')
            assert archival_areas(optional)[0]['meta'] == archival_areas(retained)[0]['meta']
        else:
            area = archival_areas(state)[0]
            assert area.pop('meta') == {}
            with pytest.raises(ValueError, match='incomplete_campaign_snapshot'):
                Snapshot.model_validate_json(json.dumps(combined[key]))


def test_schema_11_refuses_conflicting_critical_hit_custody_without_changing_input():
    from adventure.campaign_state import _v8_to_v9, _v9_to_v10, migrate_record_payload

    _, legacy = historical_complete_area_payload()
    released = _v9_to_v10(_v8_to_v9(legacy))
    unit = released['precombat']['state']['party']['units']['sorcerer']
    assert unit['last_weapon_hit_critical'] is False
    unit['feature_uses']['last_weapon_hit_critical'] = 1
    original = deepcopy(released)
    with pytest.raises(ValueError, match='conflicting_legacy_weapon_hit_custody'):
        migrate_record_payload(released)
    assert released == original


def test_actual_paid_web_keeps_exact_origin_and_projects_only_its_own_source_room(monkeypatch):
    from game_status import StatusAbilityMixin
    session=source_session(two_rooms=True,area_spell='web')
    slots=session.state.party.units['sorcerer'].spell_slots_2
    actual_cast(session,'web',aim=(7,7))
    area=session.state.party.units['sorcerer'].area_effects[0]
    origin=deepcopy(area.measured_source_origin)
    assert origin.location=='room' and origin.encounter_id=='encounter.probe'
    assert session.state.party.units['sorcerer'].spell_slots_2==slots-1
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    observed=[]
    original=StatusAbilityMixin._status_tick
    def inspect(game,side,*args,**kwargs):
        rows=local_source_areas(game)
        context=game.botanical_context
        if context is not None:
            observed.append((context.location,tuple(zone.id for _,zone in rows)))
        if require_native_timer(game) is not None:
            assert 'sorcerer' not in game.units
            assert source_unit(game,'sorcerer') is session_state_party(game)['sorcerer']
        return original(game,side,*args,**kwargs)
    def session_state_party(game):
        return require_native_timer(game).state.party.units
    monkeypatch.setattr(StatusAbilityMixin,'_status_tick',inspect)
    elapse(session)
    assert ('room',(area.id,)) in observed and ('hub',()) in observed
    assert session.state.party.units['sorcerer'].area_effects[0].measured_source_origin==origin
    assert session.state.party.units['sorcerer'].spell_slots_2==slots-1


def test_actual_paid_web_without_retained_origin_refuses_detached_geometry_atomically():
    session=source_session(two_rooms=True,area_spell='web')
    actual_cast(session,'web',aim=(7,7))
    before,rng=deepcopy(session.state),session._work.rng.getstate()
    def lose_origin(work):
        work.state.party.units['sorcerer'].area_effects[0].measured_source_origin=None
        services.elapse(work.state,1,work.rng)
    with pytest.raises(ValueError,match='native_elapsed_persisted_measured_area_origin_required'):
        session._transaction(session.state.revision,lose_origin)
    assert session.state==before and session._work.rng.getstate()==rng


def test_actual_paid_fog_retains_origin_and_real_projection_after_source_departure(monkeypatch):
    """Fog Cloud, rules/SRD_CC_v5.2.pdf; support sight joins remain separate."""
    from game_status import StatusAbilityMixin
    session=source_session(two_rooms=True,area_spell='fog_cloud')
    slots=session.state.party.units['sorcerer'].spell_slots_1
    actual_cast(session,'fog_cloud',aim=(7,7))
    caster=session.state.party.units['sorcerer']
    area=next(zone for zone in caster.area_effects if zone.ability_id=='fog_cloud')
    origin=deepcopy(area.measured_source_origin)
    cells={(tile.x,tile.y) for tile in area.tiles}
    assert origin.location=='room' and origin.encounter_id=='encounter.probe'
    assert cells and caster.spell_slots_1==slots-1
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    observed=[]
    original=StatusAbilityMixin._status_tick
    def inspect(game,side,*args,**kwargs):
        game._refresh_area_projection()
        timer=require_native_timer(game)
        if timer is not None:
            source=source_unit(game,'sorcerer')
            assert source is timer.state.party.units['sorcerer']
            assert 'sorcerer' not in game.units
            assert tuple((owner.id,zone.id) for owner,zone in local_source_areas(game))==(('sorcerer',area.id),)
            assert all(unit.obscured_cells==cells for unit in game.units.values())
            observed.append(('room',area.id))
        elif game.botanical_context is not None:
            assert game.botanical_context.location=='hub'
            assert not local_source_areas(game)
            assert all(not unit.obscured_cells for unit in game.units.values())
            observed.append(('hub',None))
        return original(game,side,*args,**kwargs)
    monkeypatch.setattr(StatusAbilityMixin,'_status_tick',inspect)
    elapse(session)
    assert ('room',area.id) in observed and ('hub',None) in observed
    source=session.state.party.units['sorcerer']
    assert source.spell_slots_1==slots-1
    assert source.area_effects[0].measured_source_origin==origin
    # Complete strict JSON ownership must retain the actual cast receipt.
    from adventure.campaign_state import Snapshot,RandomState
    restored=Snapshot.model_validate_json(Snapshot(state=session.state,
        rng=RandomState.capture(session._work.rng.getstate())).model_dump_json())
    assert restored.state.party.units['sorcerer'].area_effects[0].measured_source_origin==origin
    validate_native_scene_table(session.program,restored.state)


@pytest.mark.parametrize('negative',[None,'actor_copy','illegal_endpoint'])
def test_detached_zero_known_risk_proof_uses_actual_body_endpoints_and_no_foreign_roster(monkeypatch,negative):
    from game_status import StatusAbilityMixin
    session=source_session(two_rooms=True)
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    before,rng=deepcopy(session.state),session._work.rng.getstate()
    original=StatusAbilityMixin._status_tick
    observed=[]
    def inspect(game,side,*args,**kwargs):
        timer=require_native_timer(game)
        if timer is not None and not observed:
            actor=timer.receipt.units[0]
            position=deepcopy(actor.position)
            assert source_unit(game,actor.id) is actor
            assert all(unit.controller=='ai' for unit in (*timer.receipt.units,*timer.receipt.dead_bodies))
            probe=actor.model_copy(deep=True) if negative=='actor_copy' else actor
            endpoint=(game.grid.width,game.grid.height) if negative=='illegal_endpoint' else (actor.position.x,actor.position.y-1)
            result=detached_native_fear_known_risks(game,probe,(actor.position.x,actor.position.y),endpoint)
            assert result==frozenset() and actor.position==position
            observed.append(timer.location)
        return original(game,side,*args,**kwargs)
    monkeypatch.setattr(StatusAbilityMixin,'_status_tick',inspect)
    if negative is None:
        elapse(session)
        assert observed==['room']
    else:
        with pytest.raises(ValueError,match='native_elapsed_actual_detached_ground_actor_required|native_elapsed_actual_legal_fear_endpoint_required'):
            elapse(session)
        assert session.state==before and session._work.rng.getstate()==rng


def test_detached_local_actual_spell_web_keeps_explicit_risk_consumer_refusal(monkeypatch):
    from game_status import StatusAbilityMixin
    session=source_session(two_rooms=True,area_spell='web')
    actual_cast(session,'web',aim=(7,7))
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    before,rng=deepcopy(session.state),session._work.rng.getstate()
    original=StatusAbilityMixin._status_tick
    def inspect(game,side,*args,**kwargs):
        timer=require_native_timer(game)
        if timer is not None:
            actor=timer.receipt.units[0]
            origin=(actor.position.x,actor.position.y)
            detached_native_fear_known_risks(game,actor,origin,origin)
        return original(game,side,*args,**kwargs)
    monkeypatch.setattr(StatusAbilityMixin,'_status_tick',inspect)
    with pytest.raises(ValueError,match='native_elapsed_actual_detached_fear_risk_consumer_required'):
        elapse(session)
    assert session.state==before and session._work.rng.getstate()==rng


def test_actual_paid_aid_uses_main_hp_slots_clock_and_source_ledger_once_across_registry():
    from srd.c5_aid import read_aid
    session=source_session(two_rooms=True)
    target=session.state.party.units['fighter']
    hp,hp_max=target.hp,target.hp_max
    slots=session.state.party.units['cleric'].spell_slots_2
    records=deepcopy(session.state.party.records)
    rng=session._work.rng.getstate()
    actual_cast(session,'aid',target='fighter',caster='cleric')
    target=session.state.party.units['fighter']
    ledger=read_aid(target)
    assert len(ledger.sources)==1 and ledger.sources[0].provenance=='cast'
    assert ledger.sources[0].caster_id=='cleric' and ledger.sources[0].effective_rank==2
    rounds=ledger.sources[0].remaining_rounds
    assert (target.hp,target.hp_max)==(hp+5,hp_max+5)
    assert session.state.party.units['cleric'].spell_slots_2==slots-1
    assert not session.state.party.units['cleric'].action_available
    assert session.state.elapsed_rounds==0 and session._work.rng.getstate()==rng
    before_native={location:complete(native(session,location)) for location in ('room','hub')}
    elapse(session,3)
    target=session.state.party.units['fighter']
    after=read_aid(target)
    assert len(after.sources)==1 and after.sources[0].remaining_rounds==rounds-3
    assert after.next_serial==ledger.next_serial and after.active_bonus==5
    assert target.timed_conditions['aid']==rounds-3 and target.feature_uses['aid_bonus']==5
    assert (target.hp,target.hp_max)==(hp+5,hp_max+5)
    assert (session.state.party.records['fighter'].hp,session.state.party.records['fighter'].hp_max)==(hp+5,hp_max+5)
    assert session.state.party.units['cleric'].spell_slots_2==slots-1
    assert not session.state.party.units['cleric'].action_available
    assert session.state.elapsed_rounds==3 and session._work.rng.getstate()==rng
    assert {location:complete(native(session,location)) for location in before_native}==before_native
    assert all(receipt.elapsed_rounds==3 for receipt in session.state.native_scene_receipts.values())
    assert all(record.carried==records[key].carried for key,record in session.state.party.records.items())


def damage_origin(origin,field):
    if field=='source_sha256':
        origin[field]='0'*64
    elif field=='encounter_id':
        origin[field]='encounter.hub' if origin[field]=='encounter.probe' else 'encounter.probe'
    else:
        origin[field]='hub' if origin[field]=='room' else 'room'


@pytest.mark.parametrize('checkpoint',['snapshot','precombat'])
@pytest.mark.parametrize('field',['source_sha256','encounter_id','location'])
def test_actual_paid_fog_origin_damage_refuses_restart_and_preserves_sqlite_rng(checkpoint,field,tmp_path):
    """Corrupt only a real paid cast receipt on actual committed snapshots."""
    import sqlite3
    from adventure.campaign import CampaignSession
    from adventure.campaign_store import CampaignStore
    from adventure.campaign_state import CampaignRecord
    from storage_records import RecordUnavailable
    store=CampaignStore(tmp_path)
    session=source_session(two_rooms=True,area_spell='fog_cloud',store=store)
    actual_cast(session,'fog_cloud',aim=(7,7))
    committed=store.get(session.instance_id).snapshot.model_dump(mode='json')
    session._transaction(session.state.revision,lambda work: None)
    before,rng=deepcopy(session.state),session._work.rng.getstate()
    with sqlite3.connect(store.path) as db:
        raw=json.loads(db.execute('SELECT payload FROM campaigns WHERE id=?',(session.instance_id,)).fetchone()[0])
        if checkpoint=='precombat':
            # The earlier snapshot is genuinely committed paid play. This raw
            # damaged-record fixture supplies no combat/elapsed authority.
            raw['precombat']=committed
        origin=raw[checkpoint]['state']['party']['units']['sorcerer']['area_effects'][0]['measured_source_origin']
        damage_origin(origin,field)
        payload=json.dumps(raw,separators=(',',':'))
        CampaignRecord.model_validate_json(payload)  # Shape alone is insufficient.
        db.execute('UPDATE campaigns SET payload=? WHERE id=?',(payload,session.instance_id))
    with pytest.raises(RecordUnavailable,match='campaign_state_incompatible.*area_origin|campaign_state_incompatible.*scene_position_source_ownership_mismatch'):
        CampaignSession.resume(CampaignStore(tmp_path),session.instance_id,session.ir,catalog=catalog())
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT payload FROM campaigns WHERE id=?',(session.instance_id,)).fetchone()[0]==payload
    assert session.state==before and session._work.rng.getstate()==rng


@pytest.mark.parametrize('owner',['native_alive','native_dead','represented_backup'])
@pytest.mark.parametrize('field',['source_sha256','encounter_id','location'])
def test_origin_validation_closes_serialized_native_dead_and_backup_paths_without_cast_permission(owner,field):
    """Archival negative fields only; no native/backup Fog cast is claimed."""
    from adventure.campaign_state import Snapshot,RandomState
    from models import AreaEffect
    session=source_session(two_rooms=True,area_spell='fog_cloud')
    def die(work):
        frame=current_quiet_geometry_owner(work,session.program).game
        target=next(unit for unit in frame.units.values() if unit.controller=='ai')
        frame._hurt(target,target.hp+target.hp_max,Dice(work.rng))
        current_native_elapsed(work.state,work.rng)._sync_outcomes()
    session._transaction(session.state.revision,die)
    actual_cast(session,'fog_cloud',aim=(7,7))
    room_origin=session.state.party.units['sorcerer'].area_effects[0].measured_source_origin.model_dump(mode='json')
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    actual_cast(session,'fog_cloud',aim=(7,7))
    before,rng=deepcopy(session.state),session._work.rng.getstate()
    payload=Snapshot(state=session.state,rng=RandomState.capture(rng)).model_dump(mode='json')
    sorcerer=payload['state']['party']['units']['sorcerer']
    if owner=='represented_backup':
        carrier=sorcerer['wild_shape_backup']
        carrier['area_effects']=deepcopy(sorcerer['area_effects'])
    else:
        room='hub' if owner=='native_alive' else 'room'
        key='units' if owner=='native_alive' else 'dead_bodies'
        carrier=payload['state']['native_scene_receipts'][room][key][0]
        origin=sorcerer['area_effects'][0]['measured_source_origin'] if room=='hub' else room_origin
        carrier['area_effects']=[AreaEffect(id='archive.'+carrier['id'],ability_id='fog_cloud',
            source_id=carrier['id'],origin=Vec2(**carrier['position']),tiles=[],slot_level=1,
            measured_source_origin=origin).model_dump(mode='json')]
    damage_origin(carrier['area_effects'][0]['measured_source_origin'],field)
    damaged=deepcopy(payload)
    snapshot=Snapshot.model_validate_json(json.dumps(payload))
    with pytest.raises(ValueError,match='area_origin|scene_position_source_ownership_mismatch'):
        validate_snapshot_area_origins(session.program,snapshot.state)
    assert payload==damaged and session.state==before and session._work.rng.getstate()==rng


def test_paid_fog_origin_validation_is_read_only_and_legacy_none_grants_no_provenance():
    from adventure.campaign_state import Snapshot,RandomState,validate_snapshot
    session=source_session(two_rooms=True,area_spell='fog_cloud')
    actual_cast(session,'fog_cloud',aim=(7,7))
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    before,rng=deepcopy(session.state),session._work.rng.getstate()
    snapshot=Snapshot(state=session.state,rng=RandomState.capture(rng))
    validate_snapshot(snapshot,session)
    assert snapshot.state==before and session.state==before and session._work.rng.getstate()==rng
    raw=snapshot.model_dump(mode='json')
    raw['state']['party']['units']['sorcerer']['area_effects'][0]['measured_source_origin']=None
    legacy=Snapshot.model_validate_json(json.dumps(raw))
    validate_snapshot(legacy,session)
    assert legacy.state.party.units['sorcerer'].area_effects[0].measured_source_origin is None
    assert current_native_elapsed(session._work.state,session._work.rng) is None
    assert session.state==before and session._work.rng.getstate()==rng


# 13 October source-only successor definitions. These use the actual public
# encounter/combat/clock/store consumers; they are not passing evidence yet.
def start_combat(session, encounter='encounter.probe'):
    return session.execute('start.'+encounter, expected_revision=session.state.revision, confirmed=True)


def combat_step(session, action=None):
    from models import ConfirmDeploymentAction, EndTurnAction, InitiativeOrderAction
    from game_playback import PendingMove, PendingCombat
    game = session._work.game
    assert game is not None and session.state.mode == 'combat'
    if action is None:
        if game.deployment_pending:
            action = ConfirmDeploymentAction()
        elif game.initiative_ties:
            action = InitiativeOrderAction(unit_ids=game.initiative_ties[0])
        elif isinstance(game._pending, PendingMove):
            action = SettleMoveAction()
        elif isinstance(game._pending, PendingCombat):
            action = SettleCombatAction()
        else:
            assert game.pending_decision is None and game.active_unit_id in game.units
            assert game.units[game.active_unit_id].controller == 'player'
            action = EndTurnAction()
    return session.combat(action, expected_revision=session.state.revision)


def combat_until(session, predicate):
    for _ in range(512):
        if predicate(session):
            return
        combat_step(session)
    raise AssertionError('Genuine combat did not reach the declared bounded seam')


def test_real_quiet_retirement_transfers_damaged_spent_web_dead_and_timed_native_custody():
    session = source_session(two_rooms=True, two_natives=True, combat_routes=True)
    def spend(work):
        game = current_quiet_geometry_owner(work, session.program).game
        alive, dead = game.units['enemy'], game.units['enemy.second']
        game._hurt(alive, 3, Dice(work.rng))
        alive.feature_uses[MONSTER_WEB_USE] = 0
        alive.action_available = alive.bonus_available = alive.reaction_available = False
        alive.timed_conditions['diagnostic.pending'] = 2  # Explicit duration fixture, no ability grant.
        game._hurt(dead, dead.hp + dead.hp_max, Dice(work.rng))
        current_native_elapsed(work.state,work.rng)._sync_outcomes()
    session._transaction(session.state.revision, spend)
    retained = session._work.state.native_scene_receipts['room']
    before = {unit.id: complete(unit) for unit in (*retained.units,*retained.dead_bodies)}
    rng, clock = session._work.rng.getstate(), session.state.elapsed_rounds
    start_combat(session)
    game = session._work.game
    assert game is not None and game.deployment_pending
    assert session.state.mode == 'combat' and session.state.elapsed_rounds == clock
    assert session._work.rng.getstate() == rng
    for key, old in before.items():
        unit = game.units[key]
        for field in ('hp','feature_uses','timed_conditions','position','facing','dead','death_round',
                      'action_available','bonus_available','reaction_available'):
            assert complete(unit)[field] == old[field]
        assert all(unit is not prior for prior in (*retained.units,*retained.dead_bodies))
    receipt = session._work.state.native_scene_receipts['room']
    assert all(game.units[unit.id] is unit for unit in (*receipt.units,*receipt.dead_bodies))
    assert not monster_web_available(game.units['enemy'])
    assert session._work.checkpoint is not None and session._work.checkpoint[0].mode == 'explore'


def test_initiative_zero_to_one_never_supplies_a_foreign_interval_or_light_debit():
    session = source_session(two_rooms=True, combat_routes=True)
    def timed(work):
        target = work.state.native_scene_receipts['hub'].units[0]
        target.timed_conditions['diagnostic.pending'] = 2
    session._transaction(session.state.revision, timed)
    start_combat(session)
    clock = session.state.elapsed_rounds
    foreign = complete(native(session,'hub'))
    records = deepcopy(session.state.party.records)
    combat_step(session)
    assert session._work.game.round_number == 1
    assert session.state.elapsed_rounds == clock
    assert complete(native(session,'hub')) == foreign
    assert session.state.party.records == records


def test_genuine_wrap_ticks_foreign_timed_resources_once_and_never_restarts_current_turns():
    session = source_session(two_rooms=True, combat_routes=True)
    def timed(work):
        work.state.native_scene_receipts['hub'].units[0].timed_conditions['diagnostic.pending'] = 2
    session._transaction(session.state.revision, timed)
    start_combat(session)
    clock = session.state.elapsed_rounds
    combat_until(session,lambda s: s.state.elapsed_rounds > clock)
    elapsed = session.state.elapsed_rounds - clock
    assert elapsed == 1
    assert native(session,'hub').timed_conditions['diagnostic.pending'] == 1
    assert session._work.game.round_number == 2
    assert all(row.elapsed_rounds == session.state.elapsed_rounds
               for row in session.state.native_scene_receipts.values())
    clock = session.state.elapsed_rounds
    combat_until(session,lambda s: s.state.elapsed_rounds > clock)
    assert 'diagnostic.pending' not in native(session,'hub').timed_conditions


def test_actual_current_caster_turn_advances_retained_foreign_recipient_duration_once():
    session = source_session(two_rooms=True, combat_routes=True, area_spell='blindness_deafness', seed=2)
    actual_cast(session,'blindness_deafness',target='enemy')
    assert any(e['spell']=='blindness_deafness' for e in native(session).status_sources)
    def remaining(work):
        target = current_quiet_geometry_owner(work,session.program).game.units['enemy']
        effect = next(e for e in target.status_sources if e['spell']=='blindness_deafness')
        effect['rounds'], effect['dc'] = 8, 100  # Surviving paid cast, precise expiry fixture.
    session._transaction(session.state.revision,remaining)
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    before = next(e['rounds'] for e in native(session,'room').status_sources
                  if e['spell']=='blindness_deafness')
    start_combat(session,'encounter.hub')
    combat_until(session,lambda s: s._work.game.active_unit_id=='sorcerer')
    current = next(e['rounds'] for e in native(session,'room').status_sources
                   if e['spell']=='blindness_deafness')
    assert current == before - 1
    # A local end-turn save is not run on the foreign native at this current
    # caster's start. Its own real detached interval supplies its target saves.
    assert native(session,'room').conditions.count('blinded') == 1


@pytest.mark.parametrize('dead_source',[False,True])
def test_foreign_source_poison_carrier_uses_detached_source_clock_not_current_orphan_fallback(dead_source):
    from game_c5_rogue import CunningPoisonSource
    from srd.status import sync_status
    session = source_session(two_rooms=True, combat_routes=True)
    if dead_source:
        session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
        def kill(work):
            frame = current_quiet_geometry_owner(work,session.program).game
            target = frame.units['enemy.hub']
            frame._hurt(target,target.hp+target.hp_max,Dice(work.rng))
            current_native_elapsed(work.state,work.rng)._sync_outcomes()
        session._transaction(session.state.revision,kill)
        session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    def carrier(work):
        receipt = work.state.native_scene_receipts['hub']
        source = next(iter((*receipt.units,*receipt.dead_bodies)))
        target = current_quiet_geometry_owner(work,session.program).game.units['fighter']
        # Typed source-duration carrier diagnostic only. The released native
        # cannot cast/use this feature; this test certifies no native ability.
        target.status_sources.append(CunningPoisonSource(source=source.id,side='ai',
            conditions=['poisoned'],rounds=2,dc=100).model_dump())
        sync_status(target)
    session._transaction(session.state.revision,carrier)
    start_combat(session)
    clock = session.state.elapsed_rounds
    combat_until(session,lambda s: s.state.elapsed_rounds>clock)
    effects = session._work.game.units['fighter'].status_sources
    assert next(e['rounds'] for e in effects if e['spell']=='cunning_strike_poison') == 1


def test_actual_terminal_partial_round_is_debited_once_and_adopts_real_aftermath_graph():
    session = source_session(two_rooms=True, combat_routes=True, area_spell='magic_missile')
    def one_hp(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        target = frame.units['enemy']
        frame._hurt(target,target.hp-1,Dice(work.rng))
    session._transaction(session.state.revision,one_hp)
    start_combat(session)
    combat_until(session,lambda s: s._work.game.active_unit_id=='sorcerer' and s._work.game._pending is None)
    before = session.state.elapsed_rounds
    combat_step(session,CastAction(unit_id='sorcerer',ability_id='magic_missile',target_ids=['enemy'],confirm=True))
    combat_until(session,lambda s: s.state.mode!='combat')
    assert session.state.mode == 'explore' and session._work.game is None
    assert session.state.elapsed_rounds == before + 1
    assert session.state.actor_outcomes['enemy'] == 'dead'
    assert session.state.native_scene_receipts['room'].origin == 'settled_arena'
    assert session.state.native_scene_receipts['room'].dead_bodies
    clock, rng = session.state.elapsed_rounds, session._work.rng.getstate()
    session._transaction(session.state.revision,lambda work: None)
    assert session.state.elapsed_rounds == clock and session._work.rng.getstate() == rng


@pytest.mark.parametrize('failure',['cas','write'])
def test_actual_live_combat_failure_discards_clock_arena_native_rng_and_sqlite(failure,tmp_path,monkeypatch):
    import sqlite3
    from adventure.campaign_store import CampaignStore,CampaignConflict
    from storage_records import RecordUnavailable
    store = CampaignStore(tmp_path)
    session = source_session(two_rooms=True,combat_routes=True,store=store)
    start_combat(session)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    with sqlite3.connect(store.path) as db:
        row = db.execute('SELECT * FROM campaigns WHERE id=?',(session.instance_id,)).fetchone()
    def fail(*args,**kwargs):
        raise CampaignConflict('actual injected combat CAS failure') if failure=='cas' else sqlite3.OperationalError('actual injected combat write failure')
    monkeypatch.setattr(store,'put' if failure=='cas' else '_write',fail)
    with pytest.raises(CampaignConflict if failure=='cas' else RecordUnavailable) as refused:
        combat_step(session)
    if failure == 'write':
        assert type(refused.value.__cause__) is sqlite3.OperationalError
        assert str(refused.value.__cause__) == 'actual injected combat write failure'
    assert session._work.state == before.state and session._work.rng.getstate() == rng
    assert session._work.game.round_number == before.game.round_number
    # Whole model equality includes the cabinet projection and excluded resources.
    assert session._work.game.units == before.game.units
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT * FROM campaigns WHERE id=?',(session.instance_id,)).fetchone() == row


def test_genuine_campaign_restart_recovers_precombat_checkpoint_without_serializing_active_arena(tmp_path):
    from adventure.campaign import CampaignSession
    from adventure.campaign_store import CampaignStore
    from adventure.district import IntentError
    store = CampaignStore(tmp_path)
    session = source_session(two_rooms=True,combat_routes=True,store=store)
    actual_cast(session,'aid',target='fighter',caster='cleric')
    before = deepcopy(session.state)
    portable = {key:(unit.position.model_copy(deep=True),unit.species_id,unit.facing)
                for key,unit in before.party.units.items()}
    rng = session._work.rng.getstate()
    start_combat(session)
    checkpoint, checkpoint_rng = session._work.checkpoint
    assert checkpoint_rng == rng
    assert {key:(unit.position,unit.species_id,unit.facing)
            for key,unit in checkpoint.party.units.items()} == portable
    assert checkpoint.party == before.party
    assert checkpoint.scene_positions == before.scene_positions
    assert checkpoint.native_scene_receipts == before.native_scene_receipts
    combat_step(session)
    saved = session.saved_record()
    assert saved.interrupted_combat and saved.precombat is not None
    assert saved.snapshot == saved.precombat and saved.snapshot.state.mode == 'explore'
    assert saved.snapshot.state.elapsed_rounds == before.elapsed_rounds
    assert {key:(unit.position,unit.species_id,unit.facing)
            for key,unit in saved.precombat.state.party.units.items()} == portable
    assert not hasattr(saved.snapshot,'game')
    with pytest.raises(IntentError,match='interrupted_combat'):
        CampaignSession.resume(CampaignStore(tmp_path),session.instance_id,session.ir,catalog=catalog())
    restored = CampaignSession.resume(CampaignStore(tmp_path),session.instance_id,session.ir,
        catalog=catalog(),recover_interrupted=True)
    assert restored._work.game is None and restored.state.mode == 'explore'
    assert restored._work.rng.getstate() == rng
    assert restored.state.native_scene_receipts == before.native_scene_receipts
    assert restored.state.party == before.party
    assert {key:(unit.position,unit.species_id,unit.facing)
            for key,unit in restored.state.party.units.items()} == portable
    assert restored.state.scene_positions == before.scene_positions
    assert restored.state.revision > before.revision


def test_declared_noise_membership_cannot_copy_foreign_native_resources_or_map_coordinates():
    session = source_session(two_rooms=True,combat_routes=True)
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    # Genuine transaction/start seam used by declared noise membership. The
    # Source validator correctly forbids nonlocal authored StartEncounter;
    # this negative does not claim an emitted cabinet-noise journey was played.
    with pytest.raises(ValueError,match='noise_cannot_transfer_foreign_native_body'):
        session._transaction(session.state.revision,
            lambda work: session._start_encounter(work,'encounter.probe'))
    assert session.state == before.state and session._work.rng.getstate() == rng
    assert session._work.game is None


@pytest.mark.parametrize('bad',['extra_debit','forged_replay'])
def test_real_combat_owner_refuses_unobserved_service_time_and_caller_replay_receipts(bad, monkeypatch):
    import game_botanical_scene_elapsed as elapsed
    from models import ConfirmDeploymentAction
    session = source_session(two_rooms=True,combat_routes=True)
    start_combat(session)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    if bad == 'extra_debit':
        complete_action = elapsed.complete_native_combat_action

        def supply_extra_round(game, rounds):
            assert game.round_number == 1 and rounds == 0
            complete_action(game, rounds + 1)

        monkeypatch.setattr(elapsed, 'complete_native_combat_action', supply_extra_round)
        error = 'service_debit_must_match_observed_ledger'
    else:
        observe_action = elapsed.observe_native_combat_action

        def supply_forged_replay(game):
            observe_action(game)
            elapsed.rebind_native_combat_after_revival_restore(game, None)

        monkeypatch.setattr(elapsed, 'observe_native_combat_action', supply_forged_replay)
        error = 'same_interval_combat_replay'
    with pytest.raises(ValueError, match=error):
        combat_step(session, ConfirmDeploymentAction())
    assert session.state == before.state and session._work.rng.getstate() == rng
    assert session._work.game.round_number == before.game.round_number


def test_actual_precombat_capture_reads_live_quiet_portable_state_without_mutating_borrowed_frame(monkeypatch):
    session = source_session(two_rooms=True,combat_routes=True)
    actual_cast(session,'aid',target='fighter',caster='cleric')
    def move(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        actor = frame.units['fighter']
        frame._start_individual_turn(actor)
        frame.apply(SelectAction(unit_id=actor.id))
        frame.apply(MoveAction(unit_id=actor.id,target=Vec2(x=5,y=12)))
        while frame._pending is not None:
            frame.apply(SettleMoveAction())
    session._transaction(session.state.revision,move)
    before = deepcopy(session._work.state)
    rng = session._work.rng.getstate()
    portable = {key:(unit.position.model_copy(deep=True),unit.species_id,unit.facing)
                for key,unit in before.party.units.items()}
    observed = []
    actual_portable_state = QuietGeometryOwner.portable_state
    def observe(owner):
        assert owner.work.state.mode == 'explore' and owner.work.game is owner.game
        assert owner.session is session and owner.program is session.program
        actors = dict(owner.work.state.party.units)
        borrowed = {key:(unit.position.model_copy(deep=True),unit.species_id,unit.facing)
                    for key,unit in actors.items()}
        prior_rng = owner.work.rng.getstate()
        # This wraps the actual checked API; it neither fabricates a snapshot
        # nor changes the consumer. The test would fail if v6 kept copying the
        # borrowed State without invoking the real portable-state boundary.
        snapshot = actual_portable_state(owner)
        assert {key:(unit.position,unit.species_id,unit.facing)
                for key,unit in snapshot.party.units.items()} == portable
        assert snapshot.party.records == owner.work.state.party.records
        assert snapshot.native_scene_receipts == owner.work.state.native_scene_receipts
        assert snapshot.scene_positions == owner.work.state.scene_positions
        assert snapshot.elapsed_rounds == owner.work.state.elapsed_rounds
        assert owner.work.rng.getstate() == prior_rng
        assert all(owner.work.state.party.units[key] is unit for key,unit in actors.items())
        assert {key:(unit.position,unit.species_id,unit.facing)
                for key,unit in actors.items()} == borrowed
        observed.append((borrowed,snapshot))
        return snapshot
    monkeypatch.setattr(QuietGeometryOwner,'portable_state',observe)
    start_combat(session)
    assert len(observed) == 1
    borrowed, captured = observed[0]
    # Genuine Source placement and a real settled move differ from all three
    # portable scalars; no test-created spatial receipt grants that difference.
    assert all(any(borrowed[key][field] != portable[key][field] for key in portable)
               for field in range(3))
    checkpoint, checkpoint_rng = session._work.checkpoint
    assert checkpoint is captured and checkpoint_rng == rng
    assert checkpoint.party == before.party
    assert checkpoint.native_scene_receipts == before.native_scene_receipts
    assert checkpoint.scene_positions == before.scene_positions
    assert session._work.rng.getstate() == rng and session.state.elapsed_rounds == before.elapsed_rounds
    assert session._work.game is not None and session._work.game.deployment_pending


def test_actual_unmeasured_precombat_capture_preserves_existing_deepcopy_fallback(monkeypatch):
    from test_district_combat_session import session_for,approach,choose
    session = session_for()
    approach(session)
    assert not session.program.measured_scenes and not session.state.scene_positions
    before = session._work.state
    party = deepcopy(before.party)
    rng = session._work.rng.getstate()
    def refuse_fake_quiet(owner):
        raise AssertionError('An unmeasured encounter cannot borrow a quiet owner')
    monkeypatch.setattr(QuietGeometryOwner,'portable_state',refuse_fake_quiet)
    choose(session,'attack',confirmed=True)
    checkpoint, checkpoint_rng = session._work.checkpoint
    assert checkpoint is not session._work.state and checkpoint is not before
    assert checkpoint.party == party and checkpoint.party.units is not before.party.units
    assert all(checkpoint.party.units[key] is not unit for key,unit in before.party.units.items())
    assert checkpoint.mode == 'explore' and checkpoint.elapsed_rounds == before.elapsed_rounds
    assert checkpoint.scene_positions == before.scene_positions == {}
    assert checkpoint.native_scene_receipts == before.native_scene_receipts == {}
    assert checkpoint_rng == rng == session._work.rng.getstate()


def test_unmeasured_transaction_still_rejects_changed_program_before_publication():
    from test_district_combat_session import session_for

    session = session_for()
    assert not session.program.measured_scenes
    before, rng, work = session.state, session.rng_state(), session._work
    route = session.program.routes[0]
    duration = route.duration_rounds

    def tamper(_):
        route.duration_rounds = duration + 1

    try:
        with pytest.raises(ValueError, match='native_elapsed_current_source_work_graph_required'):
            session._transaction(before.revision, tamper)
    finally:
        route.duration_rounds = duration

    assert session._work is work and session.state == before and session.rng_state() == rng


def test_genuine_paid_fog_expiry_after_combat_wrap_refreshes_actual_combat_game_synchronously(monkeypatch):
    from game import GameSession
    from game_botanical_scene_elapsed import _game_owner
    from models import DeployAction,InitiativeOrderAction,DecideAction
    session = source_session(two_rooms=True,combat_routes=True,area_spell='fog_cloud')
    slot = session._work.state.party.units['sorcerer'].spell_slots_1
    actual_cast(session,'fog_cloud',aim=(7,7))
    caster = session._work.state.party.units['sorcerer']
    assert caster.spell_slots_1 == slot-1 and not caster.action_available
    assert caster.concentrating_ability == 'fog_cloud' and caster.area_effects
    paid_origin = caster.area_effects[0].measured_source_origin.model_copy(deep=True)
    fog = {(tile.x,tile.y) for tile in caster.area_effects[0].tiles}
    assert fog and paid_origin.location == 'room'
    def remaining(work):
        actual = current_quiet_geometry_owner(work,session.program).game.units['sorcerer']
        # A shortened surviving duration on a genuinely paid supported cast;
        # no native body, feature or spell access is changed for this fixture.
        actual.concentration_rounds_left = 2
    session._transaction(session.state.revision,remaining)
    start_combat(session)
    combat_step(session,SelectAction(unit_id='sorcerer'))
    combat_step(session,DeployAction(unit_id='sorcerer',target=Vec2(x=7,y=14)))
    initial_clock = session.state.elapsed_rounds
    ended = []
    actual_end = GameSession._end_concentration
    def observe(game,caster_id):
        source = game.units.get(caster_id)
        expiry = (source is not None and source.id=='sorcerer'
            and source.concentrating_ability=='fog_cloud' and source.concentration_rounds_left==0)
        if not expiry:
            return actual_end(game,caster_id)
        owner = _game_owner(game)
        assert owner is not None and owner.session is session and owner.combat.game is game
        assert owner.work.game is game and owner.state.mode=='combat' and game.round_number>=2
        assert owner.combat_observed>=1 or owner.state.elapsed_rounds>initial_clock
        assert source.area_effects[0].measured_source_origin == paid_origin
        assert all(unit.obscured_cells == fog for unit in game.units.values())
        result = actual_end(game,caster_id)
        # Inspect before later unchanged _web_turn_start/to_state refreshes can
        # repair the view. This proves the synchronous source-cleanup helper;
        # it is not evidence of persistently stale returned UI or a native cast.
        assert not source.area_effects and not source.concentrating_ability
        assert all(not unit.obscured_cells for unit in game.units.values())
        ended.append(game.round_number)
        return result
    monkeypatch.setattr(GameSession,'_end_concentration',observe)
    for _ in range(512):
        if ended:
            break
        game = session._work.game
        assert game is not None and session.state.mode=='combat'
        if game.initiative_ties:
            combat_step(session,InitiativeOrderAction(unit_ids=game.initiative_ties[0]))
        elif game.pending_decision is not None:
            assert any(option.id=='skip' for option in game.pending_decision.options)
            combat_step(session,DecideAction(decision_id=game.pending_decision.id,option_id='skip'))
        else:
            combat_step(session)
    assert len(ended)==1 and ended[0]>=2
    assert session.state.elapsed_rounds>initial_clock
    assert not session._work.game.units['sorcerer'].area_effects


def first_arrival_pair(session, work):
    """Use the genuine pure return seams in a real speculative Work."""
    from adventure.botanical_scene_positions import first_scene_receipt
    owner = current_native_elapsed(work.state, work.rng)
    quiet = current_quiet_geometry_owner(work, session.program)
    if quiet is not None:
        quiet.close(success=True)
    work.state.location = 'room'
    work.state.known_locations.add('room')
    assert 'room' not in work.state.visited_locations
    spatial = first_scene_receipt(session.program, work.state)
    resource = first_native_scene_receipt(session.program, work.state)
    return owner, spatial, resource


def install_first_arrival(work, spatial, resource):
    work.state.scene_positions['room'] = spatial
    work.state.native_scene_receipts['room'] = resource
    work.state.visited_locations.add('room')


def test_real_normal_travel_birth_adopts_exact_paired_returns_and_revisit_keeps_resources(monkeypatch):
    from game_botanical_scene_elapsed import NativeElapsedOwner
    session = source_session(first_entry=True)
    assert session.state.location == 'hub' and 'room' not in session.state.visited_locations
    assert not session.state.scene_positions and not session.state.native_scene_receipts
    admissions = []
    actual_adopt = NativeElapsedOwner._adopt_source_births
    def observe(owner):
        old_native, old_spatial = dict(owner.receipts), dict(owner.spatial_receipts)
        birth = 'room' not in old_native and 'room' in owner.table
        if birth:
            resource, spatial = owner.table['room'], owner.spatial_table['room']
            assert any(proof.graph.root is resource for proof in owner._source_births)
            assert any(proof.graph.root is spatial for proof in owner._source_births)
        result = actual_adopt(owner)
        assert owner.state.native_scene_receipts is owner.table
        assert owner.state.scene_positions is owner.spatial_table
        assert all(owner.table[key] is row for key, row in old_native.items())
        assert all(owner.spatial_table[key] is row for key, row in old_spatial.items())
        if birth:
            assert owner.receipts['room'] is resource and owner.spatial_receipts['room'] is spatial
            admissions.append((resource, spatial))
        return result
    monkeypatch.setattr(NativeElapsedOwner, '_adopt_source_births', observe)
    route = session.program.routes[0]
    clock, rng = session.state.elapsed_rounds, session._work.rng.getstate()
    session.travel(route.id, expected_revision=session.state.revision)
    assert len(admissions) == 1 and 'room' in session.state.visited_locations
    assert session.state.elapsed_rounds == clock+route.duration_rounds
    assert session._work.rng.getstate() == rng
    def spend(work):
        game = current_quiet_geometry_owner(work, session.program).game
        target = next(unit for unit in game.units.values() if unit.controller == 'ai')
        game._hurt(target, 3, Dice(work.rng))
        target.feature_uses[MONSTER_WEB_USE] = 0  # Explicit spent resource diagnostic.
    session._transaction(session.state.revision, spend)
    hp, uses = native(session).hp, deepcopy(native(session).feature_uses)
    session.travel(route.id, expected_revision=session.state.revision)
    session.travel(route.id, expected_revision=session.state.revision)
    assert len(admissions) == 1
    assert native(session).hp == hp and native(session).feature_uses == uses
    assert not monster_web_available(native(session))


@pytest.mark.parametrize('damage', [
    'native_clone', 'spatial_clone', 'native_child_clone', 'spatial_child_clone',
    'native_value', 'spatial_value', 'unrecorded_native', 'old_native_value',
    'old_spatial_clone', 'native_table', 'spatial_table', 'source', 'clock', 'rng', 'work',
])
def test_first_birth_refuses_copied_changed_unrecorded_or_replaced_actual_graph(damage):
    session = source_session(first_entry=True, two_rooms=True)
    before, rng = deepcopy(session._work.state), session._work.rng.getstate()
    source_geometry = session.program.encounters[0].geometry
    ceiling = source_geometry.ceiling_feet
    def mutate(work):
        owner, spatial, resource = first_arrival_pair(session, work)
        if damage == 'native_clone':
            resource = resource.model_copy(deep=True)
        elif damage == 'spatial_clone':
            spatial = spatial.model_copy(deep=True)
        elif damage == 'native_child_clone':
            resource.__dict__['units'] = tuple(unit.model_copy(deep=True) for unit in resource.units)
        elif damage == 'spatial_child_clone':
            spatial.__dict__['heroes'] = tuple(row.model_copy(deep=True) for row in spatial.heroes)
        elif damage == 'native_value':
            resource.units[0].hp -= 1
        elif damage == 'spatial_value':
            initial_facing = spatial.heroes[0].facing
            spatial.heroes[0].__dict__['facing'] = 'S' if initial_facing != 'S' else 'N'
            assert spatial.heroes[0].facing != initial_facing
        elif damage == 'unrecorded_native':
            from adventure.botanical_scene_positions import _first_native_scene_receipt
            resource = _first_native_scene_receipt(session.program, work.state)
        elif damage == 'old_native_value':
            owner.receipts['hub'].units[0].hp -= 1
        elif damage == 'old_spatial_clone':
            work.state.scene_positions['hub'] = work.state.scene_positions['hub'].model_copy(deep=True)
        install_first_arrival(work, spatial, resource)
        if damage == 'native_table':
            work.state.native_scene_receipts = dict(work.state.native_scene_receipts)
        elif damage == 'spatial_table':
            work.state.scene_positions = dict(work.state.scene_positions)
        elif damage == 'source':
            source_geometry.__dict__['ceiling_feet'] = 40
        elif damage == 'clock':
            work.state.elapsed_rounds += 1
        elif damage == 'rng':
            work.rng.randint(1, 20)
        elif damage == 'work':
            owner.work = deepcopy(work)
    try:
        with pytest.raises(ValueError, match='native_elapsed_(actual_paired_source_birth|unchanged_actual_source_birth)_required'):
            session._transaction(session.state.revision, mutate)
    finally:
        source_geometry.__dict__['ceiling_feet'] = ceiling
    assert session._work.state == before and session._work.rng.getstate() == rng
    assert {unit.id:complete(unit) for row in session.state.native_scene_receipts.values()
            for unit in (*row.units, *row.dead_bodies)} == {
        unit.id:complete(unit) for row in before.native_scene_receipts.values()
        for unit in (*row.units, *row.dead_bodies)}


def test_pure_unused_first_factory_returns_neither_write_tables_nor_grant_admission():
    session = source_session(first_entry=True)
    rng, clock = session._work.rng.getstate(), session.state.elapsed_rounds
    results = []
    def mutate(work):
        _, spatial, resource = first_arrival_pair(session, work)
        results.extend((spatial, resource))
        work.state.location = 'hub'  # No arrival is published; both results remain unused.
    session._transaction(session.state.revision, mutate)
    assert len(results) == 2 and all(row is not None for row in results)
    assert not session.state.native_scene_receipts and not session.state.scene_positions
    assert 'room' not in session.state.visited_locations
    assert session.state.elapsed_rounds == clock and session._work.rng.getstate() == rng
    def insert_unused(work):
        work.state.location = 'room'
        install_first_arrival(work, results[0], results[1])
    before = deepcopy(session.state)
    with pytest.raises(ValueError, match='native_elapsed_actual_paired_source_birth_required'):
        session._transaction(session.state.revision, insert_unused)
    assert session.state == before and session._work.rng.getstate() == rng


def test_caller_cannot_enter_factory_scope_or_record_a_made_up_return():
    from game_botanical_scene_elapsed import _source_birth_factory, _SourceFactoryScope
    from adventure.botanical_scene_positions import first_scene_receipt
    session = source_session(first_entry=True)
    before, rng = deepcopy(session.state), session._work.rng.getstate()
    def mutate(work):
        owner = current_native_elapsed(work.state, work.rng)
        with pytest.raises(ValueError, match='native_elapsed_lexical_source_factory_required'):
            with _source_birth_factory(session.program, work.state):
                pytest.fail('A caller entered the private lexical factory scope.')
        invented = _SourceFactoryScope(session.program, work.state, first_scene_receipt)
        with pytest.raises(ValueError, match='native_elapsed_lexical_source_factory_required'):
            invented.capture(None)
        with pytest.raises(ValueError, match='native_elapsed_lexical_source_factory_required'):
            owner._record_source_birth(invented, None)
        assert not owner._source_births
    session._transaction(session.state.revision, mutate)
    assert session.state.elapsed_rounds == before.elapsed_rounds
    assert not session.state.native_scene_receipts and not session.state.scene_positions
    assert session._work.rng.getstate() == rng


def test_pure_factory_pair_outside_speculative_owner_cannot_authorize_later_insertion():
    from adventure.botanical_scene_positions import first_scene_receipt
    session = source_session(first_entry=True)
    detached = deepcopy(session.state)
    detached.location = 'room'
    detached.known_locations.add('room')
    spatial = first_scene_receipt(session.program, detached)
    resource = first_native_scene_receipt(session.program, detached)
    assert spatial is not None and resource is not None
    assert not detached.scene_positions and not detached.native_scene_receipts
    before, rng = deepcopy(session.state), session._work.rng.getstate()
    def insert(work):
        work.state.location = 'room'
        work.state.known_locations.add('room')
        install_first_arrival(work, spatial, resource)
    with pytest.raises(ValueError, match='native_elapsed_actual_paired_source_birth_required'):
        session._transaction(session.state.revision, insert)
    assert session.state == before and session._work.rng.getstate() == rng


@pytest.mark.parametrize('failure', ['mutation', 'cas', 'sqlite'])
def test_actual_first_travel_birth_failure_leaves_original_work_rng_and_sqlite(failure, tmp_path, monkeypatch):
    import sqlite3
    from adventure.campaign_store import CampaignStore, CampaignConflict
    from storage_records import RecordUnavailable
    store = CampaignStore(tmp_path)
    session = source_session(first_entry=True, store=store)
    before, rng = deepcopy(session.state), session._work.rng.getstate()
    with sqlite3.connect(store.path) as db:
        row = db.execute('SELECT * FROM campaigns WHERE id=?', (session.instance_id,)).fetchone()
    if failure == 'mutation':
        def mutate(work):
            _, spatial, resource = first_arrival_pair(session, work)
            install_first_arrival(work, spatial, resource)
            raise ValueError('actual first-birth mutation failure')
        with pytest.raises(ValueError, match='actual first-birth mutation failure'):
            session._transaction(session.state.revision, mutate)
    else:
        def fail(*args, **kwargs):
            raise (CampaignConflict('actual first-birth CAS failure') if failure == 'cas'
                   else sqlite3.OperationalError('actual first-birth SQLite failure'))
        monkeypatch.setattr(store, 'put' if failure == 'cas' else '_write', fail)
        with pytest.raises(CampaignConflict if failure=='cas' else RecordUnavailable) as refused:
            session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
        if failure == 'sqlite':
            assert type(refused.value.__cause__) is sqlite3.OperationalError
            assert str(refused.value.__cause__) == 'actual first-birth SQLite failure'
    assert session.state == before and session._work.rng.getstate() == rng
    assert not session.state.native_scene_receipts and not session.state.scene_positions
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT * FROM campaigns WHERE id=?', (session.instance_id,)).fetchone() == row


def test_actual_measured_entry_campaign_create_uses_pure_pair_before_visit_and_resumes(tmp_path, monkeypatch):
    from adventure import botanical_scene_positions as schema
    from adventure.campaign import CampaignSession
    from adventure.campaign_store import CampaignStore
    # Existing synthetic Source has a genuinely measured hub as its entry.
    source = source_session(two_rooms=True, first_entry=True)
    entry = source.ir.entry
    observed = []
    for name in ('_first_scene_receipt', '_first_native_scene_receipt'):
        original = getattr(schema, name)
        def observe(program, state, *, original=original, name=name):
            result = original(program, state)
            assert state.location == entry and entry not in state.visited_locations
            assert not state.scene_positions and not state.native_scene_receipts
            observed.append((name, state, result))
            return result
        monkeypatch.setattr(schema, name, observe)
    store = CampaignStore(tmp_path)
    session = CampaignSession.create(store, source.ir, source.state.party,
        catalog=catalog(), rng=random.Random(27))
    assert len(observed) == 2 and observed[0][1] is observed[1][1] is session._work.state
    assert observed[0][0] == '_first_scene_receipt' and observed[1][0] == '_first_native_scene_receipt'
    assert session._work.state.scene_positions[entry] is observed[0][2]
    assert session._work.state.native_scene_receipts[entry] is observed[1][2]
    assert session.state.visited_locations == {entry}
    before, rng = deepcopy(session.state), session._work.rng.getstate()
    saved = store.get(session.instance_id)
    restored = CampaignSession.resume(CampaignStore(tmp_path), session.instance_id, source.ir, catalog=catalog())
    assert restored.state == before and restored._work.rng.getstate() == rng
    assert store.get(session.instance_id) == saved
    assert len(observed) == 2  # Resume adopts the saved graph.
    validate_native_scene_table(restored.program, restored.state)


@pytest.mark.parametrize('mode', ['quiet', 'combat'])
def test_actual_completed_interval_keeps_original_live_native_unit_custody(mode, monkeypatch):
    from game_botanical_scene_elapsed import NativeElapsedOwner
    session = source_session(two_rooms=True, combat_routes=True)
    if mode == 'combat':
        start_combat(session)
    captured = []
    actual_finish = NativeElapsedOwner.finish_interval
    def observe(owner, endpoint):
        originals = {unit.id: unit for row in owner.receipts.values()
                     for unit in (*row.units, *row.dead_bodies)}
        actual_finish(owner, endpoint)
        assert all(unit is originals[unit.id] for row in owner.receipts.values()
                   for unit in (*row.units, *row.dead_bodies))
        owner._identity()
        if owner.combat is not None:
            assert all(owner.combat.game.units[key] is unit for key, unit in originals.items()
                       if key in owner.combat.game.units)
        elif owner.current_game is not None:
            assert all(owner.current_game.units[key] is unit for key, unit in originals.items()
                       if key in owner.current_game.units)
        captured.append(endpoint)
    monkeypatch.setattr(NativeElapsedOwner, 'finish_interval', observe)
    before = session.state.elapsed_rounds
    if mode == 'quiet':
        elapse(session)
    else:
        combat_step(session)  # Real Initiative installation still has no debit.
        assert captured == [before]
        combat_until(session, lambda current: current.state.elapsed_rounds > before)
    assert captured and captured[-1] == session.state.elapsed_rounds == before+1


@pytest.mark.parametrize('mode', ['quiet', 'combat'])
def test_actual_interval_refuses_equal_native_clone_in_actual_game_roster(mode):
    session = source_session(two_rooms=True, combat_routes=True)
    if mode == 'combat':
        start_combat(session)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    def replace(work):
        if mode == 'quiet':
            game = current_quiet_geometry_owner(work, session.program).game
        else:
            from game_botanical_scene_runtime import bind_scene_runtime
            from game_botanical_scene_elapsed import bind_native_combat_resources
            game = work.game
            bind_scene_runtime(game, session.program, work)
            bind_native_combat_resources(session.program, work, game)
        target = next(unit for unit in game.units.values() if unit.controller == 'ai')
        game.units[target.id] = target.model_copy(deep=True)
        services.elapse(work.state, 1, work.rng)
    with pytest.raises(ValueError):
        session._transaction(session.state.revision, replace)
    assert session.state == before.state and session._work.rng.getstate() == rng
    assert (session._work.game is None) == (before.game is None)


@pytest.mark.parametrize('damage', ['candidate', 'original', 'rng', 'table'])
def test_completed_capture_refuses_changed_typed_constructor_inputs_and_actual_owner(damage, monkeypatch):
    import game_botanical_scene_elapsed as elapsed
    session = source_session(two_rooms=True)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    actual_constructor = elapsed.NativeSceneReceipt
    def changed(**kwargs):
        result = actual_constructor(**kwargs)
        if damage == 'candidate':
            result.units[0].hp -= 1
        elif damage == 'original':
            kwargs['units'][0].hp -= 1
        elif damage == 'rng':
            elapsed._ACTIVE.get().rng.randint(1, 20)
        else:
            owner = elapsed._ACTIVE.get()
            owner.state.native_scene_receipts = dict(owner.table)
        return result
    monkeypatch.setattr(elapsed, 'NativeSceneReceipt', changed)
    with pytest.raises(ValueError):
        elapse(session)
    assert session.state == before.state and session._work.rng.getstate() == rng
    assert session._work.game is None
