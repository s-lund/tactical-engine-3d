"""Canonical measured object-round custody, not authored/player acceptance.

Attack p177, Breaking Objects p178, Fighter Extra Attack p48,
rules/SRD_CC_v5.2.pdf; see NOTICE. All initial diagnostic builds are explicit.
"""
from copy import deepcopy
import random

import pytest

from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore,CampaignConflict
from adventure.candidate_v6 import HeroOperationIntent,HeldWeapon
from adventure.district_progression import _sync_record
from game_botanical_quiet import current_quiet_geometry_owner
from models import AttackAction,SettleCombatAction,Vec3
from srd.carried_light import PACK_LIGHTS,unpack
from test_bm29_native_scene_elapsed import source_session
from test_candidate import action,catalog
from test_candidate_v8 import validate


def measured_session(tmp_path,*,gallery=False,damaged=False,ceiling_feet=None,web=False,approach=False):
    source=source_session(ceiling_feet=ceiling_feet)
    if web:
        from srd.spell_access import grant_selection, recommended, validate as validate_spells

        # Retained Web scenarios finish combat with a real Acid Splash cast.
        # Select the cantrip before copying the diagnostic sorcerer's record.
        sorcerer = source._work.state.party.units['sorcerer']
        level = sorcerer.class_level
        spells = recommended('sorcerer', level, previous=sorcerer.spell_selection)
        if 'acid_splash' not in spells.cantrips:
            spells.cantrips[-1] = 'acid_splash'
        sorcerer.spell_selection = validate_spells('sorcerer', level, spells, context='creation')
        sorcerer.spell_selection_level = level
        grant_selection(sorcerer)
    for unit in source._work.state.party.units.values():
        _sync_record(source._work.state,unit)
    raw=source.ir.model_dump(mode='json')
    row=action('strike.cabinet',[],where='room',confirmation=dict(text_id='message'))
    row['resolution']=dict(kind='hero_operation',operation=dict(op='damage_authored_object',
        object='object.cabinet',hero='selected_living_hero'),success={},failure={})
    raw['actions'].append(row)
    if web:
        row=action('free.native',[],where='room')
        row['resolution']=dict(kind='hero_operation',operation=dict(op='free_retained_web',
            encounter='encounter.probe',hero='selected_living_hero'),success={},failure={})
        raw['actions'].append(row)
    if approach:
        row=action('approach.native',[],where='room')
        row['resolution']=dict(kind='hero_operation',operation=dict(op='approach_retained_web',
            encounter='encounter.probe',hero='selected_living_hero'),success={},failure={})
        raw['actions'].append(row)
    if gallery:
        from test_bm26b_contract import geometry
        raw['encounters'][0]['geometry']=geometry(gallery=True)
        raw['object_placements'][0].update(position=dict(x=5,y=1),support_feet=10,foot_feet=10)
    store=CampaignStore(tmp_path/'measured')
    session=CampaignSession.create(store,validate(raw),list(source.state.party.records.values()),
        catalog=catalog(),rng=random.Random(27))
    session.execute('accept',expected_revision=session.state.revision)
    session.travel('door',expected_revision=session.state.revision)
    def setup(work):
        game=current_quiet_geometry_owner(work,session.program).game
        game.units['fighter'].position=Vec3(x=5,y=2 if gallery else 11)
        native=game.units['enemy']
        native.conditions.append('blinded')
        native.timed_conditions['blinded']=4
        if damaged:
            from srd.dice import Dice
            target=game.units['object.cabinet']
            game._hurt(target,target.hp-1,Dice(work.rng),damage_type='force')
        record=work.state.party.records['cleric']
        unpack(record,next(stack.id for stack in record.carried if stack.id in PACK_LIGHTS))
        from adventure.district_services import equip_gear
        equip_gear(work.state,session.program,'cleric','off_hand','lamp',
            record.equipped.active_set,work=work)
        record.light_state=dict(lit='lamp',fuel=dict(lamp=4))
        work.rng.seed(17 if damaged else 2)
    session._transaction(session.state.revision,setup)
    return session,store


def begin(session,frame=None):
    return session.begin_object_round('strike.cabinet',HeroOperationIntent(hero_id='fighter',
        attack=HeldWeapon(kind='held_weapon',attack_id=None)),
        frame or session.object_round_frame('strike.cabinet'),
        expected_revision=session.state.revision,confirmed=True)


def settle(session):
    view=session.object_round_view()
    return session.object_round_action(SettleCombatAction(),expected_revision=session.state.revision,
        transaction_id=view.transaction_id,round_revision=view.round_revision,
        playback_id=view.game.playback.id,playback_epoch=view.game.playback_epoch)


def finish(session):
    view=session.object_round_view()
    return session.finish_object_round(expected_revision=session.state.revision,
        transaction_id=view.transaction_id,round_revision=view.round_revision)


@pytest.mark.parametrize('gallery',[False,True])
def test_source_frame_paid_finish_keeps_native_interval_and_real_elevation(tmp_path,gallery):
    session,store=measured_session(tmp_path,gallery=gallery)
    baseline=deepcopy(session.saved_record())
    state=session.state
    frame=session.object_round_frame('strike.cabinet')
    assert frame.party_positions['fighter'].z==0
    assert frame.objects['object.cabinet'].foot_feet==(10 if gallery else 0)
    begin(session)
    pending=session._pending_object_round
    assert pending.native.current_game is pending.quiet.game is pending.work.game
    assert pending.work.game.units['fighter'] is pending.work.state.party.units['fighter']
    assert pending.work.game.units['enemy'] is pending.work.state.native_scene_receipts['room'].units[0]
    assert pending.work.game.rng is pending.work.rng
    assert pending.work.game.grid.heights==tuple(sorted((row.x,row.y,row.height_feet)
        for row in session.program.encounters[0].geometry.surfaces))
    assert session.saved_record()==baseline
    view=settle(session)
    assert view.can_finish and view.remaining_strikes==1
    accepted=session._pending_object_round
    pin,paid=accepted.progress_pin,accepted.work.rng.getstate()
    assert accepted.work.state.native_scene_receipts['room'].units[0].timed_conditions['blinded']==4
    finish(session)
    checkpoint=session.saved_record().precombat.state
    assert session.object_round_view() is None and session.state.mode=='combat'
    assert checkpoint.elapsed_rounds==state.elapsed_rounds+1
    assert checkpoint.party.records['cleric'].light_state['fuel']['lamp']==3
    native=checkpoint.native_scene_receipts['room']
    assert native.elapsed_rounds==checkpoint.elapsed_rounds
    assert native.units[0].timed_conditions['blinded']==3
    assert checkpoint.scene_positions['room'].heroes==state.scene_positions['room'].heroes
    assert checkpoint.party.units['fighter'].position==Vec3(x=0,y=0)
    assert session.rng_state()==paid
    assert accepted.progress()==pin and accepted.work.rng.getstate()==paid
    saved=store.get(session.instance_id)
    assert saved==session.saved_record()
    assert saved.interrupted_combat and saved.snapshot==saved.precombat
    assert saved.revision==session.state.revision


@pytest.mark.parametrize('what',['width','hero_position','object_body','blocked'])
def test_measured_begin_refuses_foreign_frame_without_spend_or_pending(tmp_path,what):
    session,_=measured_session(tmp_path)
    frame=session.object_round_frame('strike.cabinet')
    if what=='width':frame=frame.model_copy(update=dict(width=16))
    elif what=='hero_position':
        frame=frame.model_copy(update=dict(party_positions={**frame.party_positions,
            'fighter':Vec3(x=6,y=11)}))
    elif what=='object_body':
        placement=frame.objects['object.cabinet'].model_copy(update=dict(body_feet=10))
        frame=frame.model_copy(update=dict(objects={'object.cabinet':placement}))
    else:
        from models import Vec2
        frame=frame.model_copy(update=dict(blocked_cells=[Vec2(x=0,y=0)]))
    before=deepcopy(session.saved_record())
    with pytest.raises(ValueError,match='actual_source_derived_measured_object_round_required'):
        begin(session,frame)
    assert session.saved_record()==before and session.object_round_view() is None


def test_measured_views_and_finish_cas_retry_preserve_full_accepted_owner(tmp_path,monkeypatch):
    session,_=measured_session(tmp_path)
    baseline=deepcopy(session.saved_record())
    begin(session)
    settle(session)
    accepted=session._pending_object_round
    pin=accepted.progress_pin
    first=session.object_round_view()
    assert session.object_round_view()==first and accepted.progress()==pin
    put=session._store.put
    def refuse(*args,**kwargs):
        raise CampaignConflict('Diagnostic measured finish CAS refusal')
    monkeypatch.setattr(session._store,'put',refuse)
    with pytest.raises(CampaignConflict):finish(session)
    assert session._pending_object_round is accepted and accepted.progress()==pin
    assert session.saved_record()==baseline
    monkeypatch.setattr(session._store,'put',put)
    finish(session)
    assert session.state.mode=='combat' and session.object_round_view() is None
    assert accepted.progress()==pin


def test_measured_destruction_ack_and_finish_keep_the_canonical_binding(tmp_path):
    session,store=measured_session(tmp_path,damaged=True)
    baseline=deepcopy(session.saved_record())
    assert session.state.authored_objects['object.cabinet'].hp==1
    view=begin(session)
    assert view.game.playback.outcome=='hit'
    accepted=session._pending_object_round
    assert accepted.work.state.authored_objects['object.cabinet'].hp==0
    assert accepted.work.state.containers['cabinet'].opened_by=='damage'
    assert session.saved_record()==baseline
    assert settle(session).can_finish
    finish(session)
    checkpoint=session.saved_record().precombat.state
    assert checkpoint.authored_objects['object.cabinet'].hp==0
    assert checkpoint.containers['cabinet'].opened_by=='damage'
    assert not checkpoint.containers['cabinet'].taken
    assert checkpoint.elapsed_rounds==baseline.snapshot.state.elapsed_rounds+1
    assert checkpoint.party.records['cleric'].light_state['fuel']['lamp']==3
    assert store.get(session.instance_id)==session.saved_record()


@pytest.mark.parametrize('forgery',[
    'unheld_copy','foreign_baseline','rng','frame','interval','portable','round_party'])
def test_measured_reentry_refuses_forged_or_nonquiescent_clone(tmp_path,forgery):
    session,_=measured_session(tmp_path)
    begin(session)
    accepted=session._pending_object_round
    pin=accepted.progress_pin
    probe=accepted.clone(session)
    baseline=deepcopy(session.saved_record())
    if forgery=='unheld_copy':
        consumer=accepted.clone(session)
    else:
        consumer=accepted
        if forgery=='foreign_baseline':probe.baseline=deepcopy(session._work)
        elif forgery=='rng':probe.work.rng.random()
        elif forgery=='frame':probe.frame=probe.frame.model_copy(update=dict(width=16))
        elif forgery=='portable':
            unit,_,species,facing=probe.quiet._portable['fighter']
            probe.quiet._portable['fighter']=(unit,Vec3(x=14,y=14),species,facing)
        elif forgery=='round_party':
            probe.native._round_party['fighter']=deepcopy(probe.native._round_party['fighter'])
        else:probe.native.interval=(probe.native.clock,probe.native.clock+1)
    with pytest.raises(ValueError,match='native_elapsed_actual_.*object_round_required'):
        with consumer.scope(session,probe):
            raise AssertionError('Forged clone must not enter a source scope')
    assert session._pending_object_round is accepted and accepted.progress()==pin
    assert session.saved_record()==baseline


def test_failed_actual_second_strike_preserves_pending_and_two_paid_strikes_finish_once(tmp_path):
    session,_=measured_session(tmp_path)
    baseline=deepcopy(session.saved_record())
    begin(session)
    settle(session)
    accepted=session._pending_object_round
    pin=accepted.progress_pin
    view=session.object_round_view()
    assert view.remaining_strikes==1
    with pytest.raises(ValueError):
        session.object_round_action(AttackAction(unit_id='fighter',target_id='object.cabinet',
            attack_id='torch_strike'),expected_revision=session.state.revision,
            transaction_id=view.transaction_id,round_revision=view.round_revision)
    assert session._pending_object_round is accepted and accepted.progress()==pin
    assert session.saved_record()==baseline
    session.object_round_action(AttackAction(unit_id='fighter',target_id='object.cabinet'),
        expected_revision=session.state.revision,transaction_id=view.transaction_id,
        round_revision=view.round_revision)
    view=settle(session)
    assert view.remaining_strikes==0 and view.can_finish
    finish(session)
    assert session.saved_record().precombat.state.elapsed_rounds==baseline.snapshot.state.elapsed_rounds+1


def test_failed_begin_and_continuation_views_restore_prior_server_pending(tmp_path,monkeypatch):
    from adventure.district_object_round import ObjectActionRound
    session,_=measured_session(tmp_path)
    baseline=deepcopy(session.saved_record())
    original=ObjectActionRound._view
    def refuse(*args,**kwargs):
        raise ValueError('Diagnostic measured outgoing view refusal')
    monkeypatch.setattr(ObjectActionRound,'_view',refuse)
    with pytest.raises(ValueError,match='outgoing view refusal'):begin(session)
    assert session._pending_object_round is None and session.saved_record()==baseline
    monkeypatch.setattr(ObjectActionRound,'_view',original)
    view=begin(session)
    accepted=session._pending_object_round
    pin=accepted.progress_pin
    monkeypatch.setattr(ObjectActionRound,'_view',refuse)
    with pytest.raises(ValueError,match='outgoing view refusal'):
        session.object_round_action(SettleCombatAction(),expected_revision=session.state.revision,
            transaction_id=view.transaction_id,round_revision=view.round_revision,
            playback_id=view.game.playback.id,playback_epoch=view.game.playback_epoch)
    assert session._pending_object_round is accepted and accepted.progress()==pin
    assert session.saved_record()==baseline
    monkeypatch.setattr(ObjectActionRound,'_view',original)
    assert settle(session).can_finish


def supported_session(tmp_path,*,damage=False):
    from game_botanical_object_support import current_object_support
    from models import MoveAction,SelectAction,SettleMoveAction,Vec2
    from srd.dice import Dice
    from test_bm28_revivify_quiet_scene import _quiet_fly,_quiet_flight_to
    session,_=measured_session(tmp_path,ceiling_feet=20)
    def approach(work):
        game=current_quiet_geometry_owner(work,session.program).game
        actor=game.units['fighter']
        game._start_individual_turn(actor)
        game.apply(SelectAction(unit_id=actor.id))
        game.apply(MoveAction(unit_id=actor.id,target=Vec2(x=6,y=12)))
        while game._pending is not None:
            game.apply(SettleMoveAction() if game._pending.kind=='move' else SettleCombatAction())
    session._transaction(session.state.revision,approach)
    slots=session.state.party.units['sorcerer'].spell_slots_3
    _quiet_fly(session,'fighter')
    assert session.state.party.units['sorcerer'].spell_slots_3==slots-1
    _quiet_flight_to(session,'fighter',5,10,10)
    def land(work):
        game=current_quiet_geometry_owner(work,session.program).game
        game._end_concentration('sorcerer')
        assert current_object_support(game,game.units['fighter']).top_feet==5
        if damage:
            target=game.units['object.cabinet']
            game._hurt(target,target.hp-1,Dice(work.rng),damage_type='force')
        work.rng.seed(17 if damage else 2)
    session._transaction(session.state.revision,land)
    return session,slots


def test_paid_fly_landing_then_cabinet_destruction_captures_one_real_support_loss(tmp_path):
    """Flying/Falling p182, SRD_CC_v5.2.pdf; actual Source ceiling/top, NOTICE."""
    session,slots=supported_session(tmp_path,damage=True)
    before=deepcopy(session.state)
    row=next(row for row in before.scene_positions['room'].heroes if row.hero_id=='fighter')
    assert row.absolute_feet==5 and row.object_support.object_id=='object.cabinet'
    view=begin(session)
    assert view.game.foot_heights_feet['fighter']==0
    settle(session)
    accepted=session._pending_object_round
    pin,paid=accepted.progress_pin,accepted.work.rng.getstate()
    finish(session)
    checkpoint=session.saved_record().precombat.state
    row=next(row for row in checkpoint.scene_positions['room'].heroes if row.hero_id=='fighter')
    assert row.absolute_feet==0 and row.object_support is None
    assert checkpoint.party.units['fighter'].hp==before.party.units['fighter'].hp
    assert checkpoint.elapsed_rounds==before.elapsed_rounds+1
    assert checkpoint.party.units['sorcerer'].spell_slots_3==slots-1
    assert session.rng_state()==paid and accepted.progress()==pin


def test_retained_top_miss_finishes_inside_actual_owner_and_noise_capture(tmp_path):
    session,slots=supported_session(tmp_path)
    before=deepcopy(session.saved_record())
    poses=deepcopy(session.state.scene_positions['room'].heroes)
    view=begin(session)
    assert view.game.playback.outcome=='miss' and view.game.foot_heights_feet['fighter']==5
    settle(session)
    accepted=session._pending_object_round
    pin,paid=accepted.progress_pin,accepted.work.rng.getstate()
    # The actual strike turns the actor; geometry/support remain the paid pose.
    poses=tuple(row.model_copy(update=dict(facing=accepted.work.game.units[row.hero_id].facing))
        for row in poses)
    finish(session)
    saved=session.saved_record()
    assert saved.interrupted_combat and session.state.mode=='combat'
    assert saved.precombat.state.scene_positions['room'].heroes==poses
    assert saved.precombat.state.elapsed_rounds==before.snapshot.state.elapsed_rounds+1
    assert saved.precombat.state.party.units['sorcerer'].spell_slots_3==slots-1
    assert session.rng_state()==paid and accepted.progress()==pin


@pytest.mark.parametrize('choice',['use','skip'])
def test_measured_finish_optional_death_save_replays_exact_retained_round(tmp_path,choice):
    """Death Saving Throws pp17-18, rules/SRD_CC_v5.2.pdf; see NOTICE."""
    from srd.dying import mark_zero_hp
    session,store=measured_session(tmp_path)
    def injury(work):
        rogue=work.state.party.units['rogue']
        rogue.hp=0
        mark_zero_hp(rogue)
        rogue.conditions.append('bardic_inspiration')
        work.state.party.records['rogue'].hp=0
    session._transaction(session.state.revision,injury)
    before=deepcopy(session.saved_record())
    begin(session)
    settle(session)
    accepted=session._pending_object_round
    pin,paid=accepted.progress_pin,accepted.work.rng.getstate()
    expected=random.Random()
    expected.setstate(paid)
    assert expected.randint(1,20)<10
    if choice=='use':expected.randint(1,6)
    decision=finish(session).pending_check
    assert decision.hero=='rogue' and decision.kind=='bardic_inspiration'
    assert session.saved_record()==before and session._pending_object_round is accepted
    assert accepted.progress()==pin and accepted.work.rng.getstate()==paid
    session.decide_check(decision.id,choice,expected_revision=session.state.revision)
    checkpoint=session.saved_record().precombat.state
    assert checkpoint.elapsed_rounds==before.snapshot.state.elapsed_rounds+1
    assert checkpoint.party.records['cleric'].light_state['fuel']['lamp']==3
    assert ('bardic_inspiration' in checkpoint.party.units['rogue'].conditions)==(choice=='skip')
    assert session.rng_state()==expected.getstate() and session.object_round_view() is None
    assert accepted.progress()==pin and accepted.work.rng.getstate()==paid
    assert store.get(session.instance_id)==session.saved_record()


def retained_web_session(tmp_path,*,approach=False):
    """Actual native AI Web and spell victory; no retained object is fabricated."""
    from models import CastAction,Vec2
    from srd.dice import Dice
    from test_bm29_native_scene_elapsed import combat_step
    session,store=measured_session(tmp_path,web=True,approach=approach)
    def clear_diagnostic_blindness(work):
        game=current_quiet_geometry_owner(work,session.program).game
        native=game.units['enemy']
        native.conditions=[row for row in native.conditions if row!='blinded']
        native.timed_conditions.pop('blinded',None)
    session._transaction(session.state.revision,clear_diagnostic_blindness)
    begin(session)
    settle(session)
    finish(session)  # Real noisy object round starts the actual measured encounter.
    for _ in range(32):
        if any(row.hp for row in session.state.monster_webs.values()):break
        game=session._work.game
        if not game.deployment_pending and not game.initiative_ties and game._pending is None:
            # Real start-turn recharge d6, then a failed Web DEX save (seed2: 1,3).
            session._transaction(session.state.revision,lambda work:work.rng.seed(2))
        combat_step(session)
    else:raise AssertionError('Actual native AI did not create its bounded Web')
    for _ in range(32):
        game=session._work.game
        if game._pending is None and game.active_unit_id=='sorcerer':break
        combat_step(session)
    else:raise AssertionError('Actual Initiative did not reach the source Sorcerer')
    def wounded(work):
        native=work.game.units['enemy']
        work.game._hurt(native,native.hp-1,Dice(work.rng),damage_type='force')
        work.rng.seed(1)
    session._transaction(session.state.revision,wounded)
    native=session._work.game.units['enemy']
    session.combat(CastAction(unit_id='sorcerer',ability_id='acid_splash',
        target=Vec2(x=native.position.x,y=native.position.y)),expected_revision=session.state.revision)
    session.combat(CastAction(unit_id='sorcerer',ability_id='acid_splash',confirm=True),
        expected_revision=session.state.revision)
    for _ in range(16):
        if session.state.mode=='explore':break
        combat_step(session)
    else:raise AssertionError('Actual native death did not capture its quiet aftermath')
    key=next(key for key,row in session.state.monster_webs.items() if row.hp)
    return session,store,key


def test_dead_native_free_web_keeps_settled_object_and_clock_through_finish(tmp_path):
    session,store,key=retained_web_session(tmp_path)
    hero=session.state.monster_webs[key].target_hero
    session._transaction(session.state.revision,lambda work:work.rng.seed(17))
    before=deepcopy(session.saved_record())
    corpse=deepcopy(session.state.native_scene_receipts['room'].dead_bodies)
    assert corpse and corpse[0].dead
    assert session.state.monster_webs[key].hp==5
    view=session.begin_object_round('free.native',HeroOperationIntent(hero_id=hero,
        object_id=key,attack=HeldWeapon(kind='held_weapon',attack_id=None)),
        session.object_round_frame('free.native'),expected_revision=session.state.revision)
    assert view.game.playback.outcome=='hit'
    assert session._pending_object_round.work.state.monster_webs[key].hp==0
    settle(session)
    accepted=session._pending_object_round
    pin,paid=accepted.progress_pin,accepted.work.rng.getstate()
    finish(session)
    assert session.state.mode=='explore' and session.object_round_view() is None
    assert session.state.monster_webs[key].hp==0 and not session.state.web_aftermath_positions
    assert 'restrained' not in session.state.party.units[hero].conditions
    assert session.state.elapsed_rounds==before.snapshot.state.elapsed_rounds+1
    assert session.state.native_scene_receipts['room'].dead_bodies==corpse
    assert session.rng_state()==paid and accepted.progress()==pin
    assert store.get(session.instance_id)==session.saved_record()


@pytest.mark.parametrize('forgery',['no_interval','no_combat','completed_marker'])
def test_finish_scope_refuses_retirement_without_exact_native_transition(tmp_path,forgery):
    from adventure import district_services as services
    session,_=measured_session(tmp_path)
    baseline=deepcopy(session.saved_record())
    begin(session)
    settle(session)
    accepted=session._pending_object_round
    pin=accepted.progress_pin
    probe=accepted.clone(session)
    with pytest.raises(ValueError,match='actual_completed_object_round_retirement_required'):
        with accepted.scope(session,probe,retain=False):
            if forgery=='no_interval':
                probe.quiet.close(success=True)
            else:
                services.elapse(probe.work.state,1,probe.work.rng,program=session.program,work=probe.work)
                if forgery=='no_combat':probe.quiet.close(success=True)
                else:
                    session._start_encounter(probe.work,'encounter.probe')
                    probe.native._completed_quiet_interval=None
    assert session.saved_record()==baseline and session._pending_object_round is accepted
    assert accepted.progress()==pin
