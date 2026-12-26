"""Actual integrated API/Work/RNG/save/CAS; declared diagnostic scene frame.

Attack p177, Unarmed Strike p190, Breaking Objects p178, Giant Spider p351,
rules/SRD_CC_v5.2.pdf; NOTICE. No generated/earned/visual acceptance.
"""
from copy import deepcopy
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from adventure import candidate_v7 as c7
from adventure.campaign_store import CampaignStore,CampaignConflict
from adventure.composition_current import Package
from adventure.district_object_round import ObjectRoundFrame
from game_authored_object_attack import AuthoredObjectAttackMixin,ObjectPlacement
from game_monster_web import MonsterWebMixin
from game import GameSession
from models import SavedParty,Vec3
from persist import JsonStore,set_store,get_store
from srd.carried_light import PACK_LIGHTS,unpack
from test_bm26a_advancement import attained_four,level_five_action
from test_bm26b_contract import cabinet_package
from test_candidate import action,entity,catalog
from test_session_runtime import Tab
from test_bm29_native_web_integrated_api import packages as native_packages,current,intent,session_for


def packages():
    dependencies=native_packages()[:3]
    raw=native_packages()[-1].ir.model_dump(mode='json')
    cabinet=cabinet_package()
    raw['items'].append(cabinet['items'][-1])
    raw['item_sources'].append(cabinet['item_sources'][-1])
    raw['containers']=cabinet['containers']
    raw['authored_objects']=cabinet['authored_objects']
    raw['flags'].extend([entity('cabinet.success',initial=False),entity('flag.probe.alerted',initial=False)])
    raw['encounters'][0]['alerted_flag']='flag.probe.alerted'
    for key,op in [('strike.cabinet',dict(op='damage_authored_object',object='object.cabinet',hero='selected_living_hero')),
                   ('free.native',dict(op='free_retained_web',encounter='encounter.probe',hero='selected_living_hero'))]:
        row=action(key,[],where='room',confirmation=dict(text_id='message'))
        row['resolution']=dict(kind='hero_operation',operation=op,
            success=dict(effects=[dict(op='set_flag',flag='cabinet.success',value=True)]) if key=='strike.cabinet' else {},
            failure={})
        raw['actions'].append(row)
    raw.update(schema_version=7,profile='authored-district-v7')
    return [*dependencies,Package.of(c7.Candidate.model_validate(raw),catalog())]


_L5_PARTY_TEMPLATE = None


def _get_l5_party_template():
    global _L5_PARTY_TEMPLATE
    if _L5_PARTY_TEMPLATE is None:
        import tempfile
        with tempfile.TemporaryDirectory(prefix='obj_round_confirmed_') as td:
            confirmed=attained_four(Path(td)/'confirmed')
            for hero in ('fighter','sorcerer','cleric','rogue'):
                confirmed.level_up(level_five_action(confirmed,hero),expected_revision=confirmed.state.revision)
            _L5_PARTY_TEMPLATE = confirmed.state.party.model_copy(deep=True)
    return _L5_PARTY_TEMPLATE.model_copy(deep=True)


@pytest.fixture
def client(tmp_path,monkeypatch):
    import main,campaign_packages
    from campaign_player import PlayerCampaignSession
    from game import _GameSessionBase
    from game_action_dispatch import INTERCEPTOR_HOOKS
    from game_botanical_scene_runtime import BotanicalSceneRuntimeMixin
    from game_botanical_support_actions import BotanicalSupportActionMixin
    from game_botanical_support_flight import BotanicalSupportFlightMixin
    assert GameSession.apply is _GameSessionBase.apply
    assert all("apply" not in cls.__dict__ for cls in (
        BotanicalSupportFlightMixin, BotanicalSupportActionMixin,
        BotanicalSceneRuntimeMixin, AuthoredObjectAttackMixin))
    assert INTERCEPTOR_HOOKS[:4] == (
        "_intercept_botanical_support_flight_action",
        "_intercept_botanical_support_action",
        "_intercept_botanical_scene_runtime_action",
        "_intercept_authored_object_action",
    )
    assert GameSession._intercept_botanical_support_flight_action is BotanicalSupportFlightMixin._intercept_botanical_support_flight_action
    assert GameSession._intercept_botanical_support_action is BotanicalSupportActionMixin._intercept_botanical_support_action
    assert GameSession._intercept_botanical_scene_runtime_action is BotanicalSceneRuntimeMixin._intercept_botanical_scene_runtime_action
    assert GameSession._intercept_authored_object_action is AuthoredObjectAttackMixin._intercept_authored_object_action
    rows=packages()
    pins=[p.fingerprint() for p in rows[:3]]
    monkeypatch.setattr(campaign_packages,'registered_districts',lambda:rows[1:])
    monkeypatch.setattr(campaign_packages,'readable_districts',lambda:rows[1:])
    party=_get_l5_party_template()
    set_store(JsonStore(tmp_path/'api'))
    saved=get_store().put_party(SavedParty(id=str(uuid4()),updated_at='2026-10-04T00:00:00+00:00',
        name='Object action diagnostic',members=list(party.records.values()),combatants=party.units,
        money_cp=party.currency_gp*100))
    # Explicit test-scoped live ordinary-grid scene. Production Root must adapt
    # its measured scene; no coordinate is inferred from a location ID.
    def frame(session,action_id):
        origins=(session.state.web_aftermath_positions or
            {key:Vec3(x=x,y=y,z=0) for key,x,y in
                [('fighter',5,11),('sorcerer',7,13),('cleric',8,13),('rogue',9,13)]})
        return ObjectRoundFrame(location=session.state.location,width=15,height=15,
            party_positions={key:Vec3(x=p.x,y=p.y,z=getattr(p,'height_feet',p.z if isinstance(p,Vec3) else 0))
                for key,p in origins.items()},
            objects={'object.cabinet':ObjectPlacement(position=Vec3(x=5,y=10),footprint_w=1,footprint_h=1)},
            scenery=[],blocked_cells=[])
    monkeypatch.setattr(PlayerCampaignSession,'object_round_frame',frame)
    with TestClient(main.app) as actual:
        yield actual,saved,rows,tmp_path/'api'
    set_store(None)
    assert pins==[p.fingerprint() for p in rows[:3]]


def enter(client,*,inspiration=False):
    actual,saved,_,_=client
    tab=Tab(actual)
    response=tab.post('/campaigns',dict(party_id=saved.id,party_revision=saved.revision))
    assert response.status_code==200,response.text
    intent(tab,dict(type='travel',route='join.probe'))
    intent(tab,dict(type='execute',action='accept'))
    intent(tab,dict(type='travel',route='door'))
    session=session_for(tab)
    def setup(work):
        record=work.state.party.records['cleric']
        unpack(record,next(stack.id for stack in record.carried if stack.id in PACK_LIGHTS))
        record.equipped.weapon_sets[record.equipped.active_set].off_hand='lamp'
        record.light_state=dict(lit='lamp',fuel=dict(lamp=4))
        if inspiration:work.state.party.units['fighter'].conditions.append('bardic_inspiration')
        work.rng.seed(2)
    session._transaction(session.state.revision,setup)
    current(tab)
    return tab,session


def request(tab,body,*,status=200,headers=None):
    view=current(tab)
    payload=dict(revision=view['revision'],intent=body)
    response=tab.client.post(f"/campaigns/{view['id']}/intent",json=payload,headers=headers or tab.headers())
    assert response.status_code==status,response.text
    tab.revision=response.headers['x-state-revision']
    return response


def begin(tab,action_id='strike.cabinet',attack=None,object_id=None):
    return request(tab,dict(type='object_round_begin',action=action_id,confirmed=True,
        operation=dict(hero_id='fighter',attack=attack or dict(kind='held_weapon',attack_id=None),object_id=object_id))).json()


def continuation(tab,action,**kwargs):
    pending=current(tab)['object_round']
    body=dict(type='object_round_continue',transaction_id=pending['transaction_id'],
        round_revision=pending['round_revision'],action=action)
    if action['type']=='settle_combat':
        body.update(playback_id=pending['game']['playback']['id'],playback_epoch=pending['game']['playback_epoch'])
    body.update(kwargs)
    return request(tab,body)


def finish(tab,*,status=200):
    pending=current(tab)['object_round']
    return request(tab,dict(type='object_round_finish',transaction_id=pending['transaction_id'],
        round_revision=pending['round_revision']),status=status)


def test_actual_api_partial_champion_round_is_quiet_and_miss_noise_starts_after_finish(client):
    tab,session=enter(client)
    original=deepcopy(session.saved_record())
    view=begin(tab)
    assert view['object_round']['remaining_strikes']==1
    assert view['object_round']['game']['playback']['outcome']=='miss'
    assert session.saved_record()==original and session.state.authored_objects['object.cabinet'].hp==10
    for blocked in (dict(type='travel',route='door'),dict(type='rest',kind='short'),dict(type='cancel')):
        request(tab,blocked,status=400)
    bad=tab.post(f'/campaigns/{session.instance_id}/saves',dict(name='No partial',revision=session.state.revision))
    assert bad.status_code==400 and 'object_round_requires_finish' in bad.text
    continuation(tab,dict(type='settle_combat'))
    assert current(tab)['object_round']['remaining_strikes']==1
    continuation(tab,dict(type='attack',unit_id='fighter',target_id='object.cabinet'))
    continuation(tab,dict(type='settle_combat'))
    assert current(tab)['object_round']['remaining_strikes']==0
    view=finish(tab).json()
    assert view['object_round'] is None and view['combat']['deployment_pending']
    assert session.state.flags['flag.probe.alerted']
    record=session.saved_record()
    assert record.interrupted_combat and record.precombat
    assert record.precombat.state.elapsed_rounds==original.snapshot.state.elapsed_rounds+1
    assert record.precombat.state.party.records['cleric'].light_state['fuel']['lamp']==3
    assert record.precombat.state.authored_objects['object.cabinet'].hp==10
    assert not record.precombat.state.flags['cabinet.success']
    assert not record.precombat.state.containers['cabinet'].taken


@pytest.mark.parametrize('choice',['use','skip'])
def test_actual_bard_optional_replay_preserves_pending_work_owner_and_committed_cas(client,choice):
    tab,session=enter(client,inspiration=True)
    baseline=deepcopy(session.saved_record())
    view=begin(tab)
    pending=view['object_round']
    assert pending['game']['pending_decision']
    assert session.saved_record()==baseline
    before=session._pending_object_round.work
    assert before.game.rng is before.rng
    assert before.game._authored_object_owner.state is before.state
    decision=pending['game']['pending_decision']
    continuation(tab,dict(type='decide',decision_id=decision['id'],option_id=choice))
    after=session._pending_object_round.work
    assert after.game.rng is after.rng and after.game._authored_object_owner.state is after.state
    assert session.saved_record()==baseline
    assert ('bardic_inspiration' in after.game.units['fighter'].conditions)==(choice=='skip')
    continuation(tab,dict(type='settle_combat'))
    finish(tab)
    assert session.saved_record().precombat.state.elapsed_rounds==baseline.snapshot.state.elapsed_rounds+1


@pytest.mark.parametrize('choice',['use','skip'])
def test_finish_optional_death_save_replays_paid_round_without_replacing_check_host(client,choice):
    """Death Saving Throws pp17-18, SRD_CC_v5.2.pdf; see NOTICE."""
    import random
    from srd.dying import mark_zero_hp
    tab,session=enter(client)
    def injury(work):
        rogue=work.state.party.units['rogue']
        rogue.hp=0
        mark_zero_hp(rogue)
        rogue.conditions.append('bardic_inspiration')
        work.state.party.records['rogue'].hp=0
    session._transaction(session.state.revision,injury)
    baseline=deepcopy(session.saved_record())
    begin(tab)
    continuation(tab,dict(type='settle_combat'))
    pending=session._pending_object_round
    paid=pending.work.rng.getstate()
    pin=pending.progress_pin
    expected=random.Random()
    expected.setstate(paid)
    assert expected.randint(1,20)<10
    if choice=='use':expected.randint(1,6)
    view=finish(tab).json()
    decision=view['view']['pending_check']
    assert decision['hero']=='rogue' and decision['kind']=='bardic_inspiration'
    assert session.saved_record()==baseline and session._pending_object_round is pending
    assert pending.progress()==pin and pending.work.rng.getstate()==paid
    request(tab,dict(type='decide_check',decision=decision['id'],option=choice))
    checkpoint=session.saved_record().precombat.state
    assert checkpoint.elapsed_rounds==baseline.snapshot.state.elapsed_rounds+1
    assert checkpoint.party.records['cleric'].light_state['fuel']['lamp']==3
    assert ('bardic_inspiration' in checkpoint.party.units['rogue'].conditions)==(choice=='skip')
    assert session.rng_state()==expected.getstate() and session.object_round_view() is None
    assert pending.progress()==pin and pending.work.rng.getstate()==paid


def test_actual_finish_cas_failure_retains_full_prior_pending_and_can_retry(client,monkeypatch):
    tab,session=enter(client)
    begin(tab)
    continuation(tab,dict(type='settle_combat'))
    pending=session._pending_object_round
    baseline=deepcopy(session.saved_record())
    rng=pending.work.rng.getstate()
    old_put=session._store.put
    def refuse(*args,**kwargs):raise CampaignConflict('diagnostic actual store CAS refusal')
    monkeypatch.setattr(session._store,'put',refuse)
    finish(tab,status=409)
    assert session.saved_record()==baseline and session._pending_object_round is pending
    assert pending.work.rng.getstate()==rng and pending.work.game.rng is pending.work.rng
    monkeypatch.setattr(session._store,'put',old_put)
    finish(tab)
    assert session.state.mode=='combat' and session.state.flags['flag.probe.alerted']


def test_actual_pending_response_failure_rolls_back_owner_rng_and_can_retry(client,monkeypatch):
    import campaign_api
    tab,session=enter(client)
    baseline=deepcopy(session.saved_record())
    origin=deepcopy((session._manual_origin,session._manual_events))
    old_view=campaign_api.project
    def failed_view(active,**kwargs):
        if active.object_round_view() is not None:
            raise ValueError('diagnostic outgoing projection refused')
        return old_view(active,**kwargs)
    monkeypatch.setattr(campaign_api,'project',failed_view)
    request(tab,dict(type='object_round_begin',action='strike.cabinet',confirmed=True,
        operation=dict(hero_id='fighter',attack=dict(kind='held_weapon',attack_id=None))),status=400)
    assert session.saved_record()==baseline and session.object_round_view() is None
    assert (session._manual_origin,session._manual_events)==origin
    monkeypatch.setattr(campaign_api,'project',old_view)
    accepted=begin(tab)
    assert accepted['object_round']['game']['playback']['outcome']=='miss'
    assert session._pending_object_round.work.game.rng is session._pending_object_round.work.rng


def test_actual_destruction_effect_waits_for_completed_round_before_noise_checkpoint(client):
    from adventure.botanical_state import AuthoredObjectState
    tab,session=enter(client)
    # Legitimate durable partial HP state from a prior diagnostic round.
    def damaged(work):
        work.state.authored_objects['object.cabinet']=AuthoredObjectState(hp=1)
        work.rng.seed(17)
    session._transaction(session.state.revision,damaged)
    xp={key:r.xp for key,r in session.state.party.records.items()}
    begin(tab)
    pending=session._pending_object_round
    assert pending.work.state.authored_objects['object.cabinet'].hp==0
    assert pending.work.state.containers['cabinet'].status=='open'
    assert session.state.authored_objects['object.cabinet'].hp==1
    assert not session.state.flags['cabinet.success'] and not pending.work.state.flags['cabinet.success']
    continuation(tab,dict(type='settle_combat'))
    assert not session.state.flags['cabinet.success']
    finish(tab)
    assert session.state.flags['cabinet.success']
    assert session.saved_record().precombat.state.authored_objects['object.cabinet'].hp==0
    assert session.saved_record().precombat.state.flags['cabinet.success']
    assert not session.state.containers['cabinet'].taken
    assert {key:r.xp for key,r in session.state.party.records.items()}==xp


def test_actual_immediate_noise_fight_named_save_replays_complete_round_and_fresh_load(client):
    tab,session=enter(client)
    xp={key:r.xp for key,r in session.state.party.records.items()}
    begin(tab)
    continuation(tab,dict(type='settle_combat'))
    finish(tab)  # Genuine Skip forfeits remaining second strike.
    assert {key:r.xp for key,r in session.state.party.records.items()}==xp
    response=tab.post(f'/campaigns/{session.instance_id}/saves',dict(name='After whole object round',revision=session.state.revision))
    assert response.status_code==200,response.text
    save_id=response.json()['id']
    import campaign_manual_saves as manual
    stored=manual.ManualStore(client[3]).get(save_id)
    assert [row.request.intent.type for row in stored.events]==[
        'object_round_begin','object_round_continue','object_round_finish']
    assert all(row.kind=='intent' for row in stored.events)
    from adventure.campaign_state import CURRENT_SCHEMA
    import sqlite3
    store=manual.ManualStore(client[3])
    def payload():
        with sqlite3.connect(store.path) as db:
            return db.execute('SELECT payload FROM saves WHERE id=?',(save_id,)).fetchone()[0]
    original_payload=payload()
    assert stored.version==CURRENT_SCHEMA==13
    assert stored.engine_fingerprint==manual.engine_fingerprint()
    assert stored.digest==manual.digest(session,stored.version)
    before=deepcopy(session.saved_record())
    assert stored.origin.packages==before.packages
    fresh=Tab(tab.client)
    loaded=fresh.post(f'/campaign-saves/{save_id}/load',{})
    assert loaded.status_code==200,loaded.text
    restored=session_for(fresh)
    assert restored.instance_id!=session.instance_id
    assert restored.state.flags['flag.probe.alerted'] and restored.state.mode=='combat'
    assert restored.state.authored_objects==session.state.authored_objects
    assert restored.state.elapsed_rounds==session.state.elapsed_rounds
    assert restored.state.party==session.state.party and restored.rng_state()==session.rng_state()
    assert session.saved_record()==before and restored.object_round_view() is None
    assert restored.saved_record().packages==before.packages
    assert payload()==original_payload and store.get(save_id)==stored


def test_actual_same_request_response_is_identical_and_stale_pending_epoch_cannot_reroll(client):
    tab,session=enter(client)
    view=current(tab)
    body=dict(revision=view['revision'],intent=dict(type='object_round_begin',action='strike.cabinet',
        confirmed=True,operation=dict(hero_id='fighter',attack=dict(kind='held_weapon',attack_id=None))))
    headers=tab.headers()
    url=f'/campaigns/{view["id"]}/intent'
    first=tab.client.post(url,json=body,headers=headers)
    assert first.status_code==200,first.text
    pending=session._pending_object_round
    rng=pending.work.rng.getstate()
    replay=tab.client.post(url,json=body,headers=headers)
    assert replay.status_code==200 and replay.content==first.content
    assert session._pending_object_round is pending and pending.work.rng.getstate()==rng
    current(tab)
    old=first.json()['object_round']
    continuation(tab,dict(type='settle_combat'))
    before=session._pending_object_round
    request(tab,dict(type='object_round_continue',transaction_id=old['transaction_id'],
        round_revision=old['round_revision'],action=dict(type='attack',unit_id='fighter',target_id='object.cabinet')),status=400)
    assert session._pending_object_round is before and before.work.game.rng is before.work.rng


@pytest.mark.parametrize('forgery',['round_copy','mutator','progress','baseline'])
def test_finish_prebinding_refuses_foreign_or_changed_accepted_graph(client,forgery):
    from game_botanical_scene_elapsed import native_elapsed_transaction
    tab,session=enter(client)
    begin(tab)
    continuation(tab,dict(type='settle_combat'))
    pending=session._pending_object_round
    baseline=deepcopy(session.saved_record())
    accepted=pending.progress_pin
    def finish_mutate(work):
        raise AssertionError('Forged preparation must not reach mutation')
    session._object_round_finish_mutate=finish_mutate
    round_,mutate=pending,finish_mutate
    if forgery=='round_copy':round_=deepcopy(pending)
    elif forgery=='mutator':mutate=lambda work:None
    elif forgery=='progress':pending.progress_pin='changed'
    else:pending.baseline_pin='changed'
    work=deepcopy(session._work)
    prior=deepcopy(work.state),work.rng.getstate()
    with pytest.raises(ValueError,match='actual_pending_object_round_finish_required'):
        with native_elapsed_transaction(session,work,object_round_finish=(round_,mutate)):
            raise AssertionError('Forged preparation must not bind an owner')
    assert (work.state,work.rng.getstate())==prior
    assert session.saved_record()==baseline and session._pending_object_round is pending
    if forgery!='progress':assert pending.progress_pin==accepted


@pytest.mark.parametrize('owners',[('enemy',),('enemy','enemy.other')])
@pytest.mark.parametrize('dropped',[False,True])
def test_actual_quiet_native_source_death_clock_persist_and_unarmed_release(client,owners,dropped):
    from srd.dice import Dice
    from adventure import district_services as services
    from models import SettleCombatAction
    from srd.status import active_sources
    def native_sources(unit):
        return {row['source'] for row in active_sources(unit) if row['spell']=='monster_web'}
    tab,session=enter(client)
    begin(tab)
    continuation(tab,dict(type='settle_combat'))
    finish(tab)
    def aftermath(work):
        game=work.game
        game.deployment_pending=False
        game.bind_monster_web_state(session.program,work.state)
        for owner in owners:
            game.active_unit_id=owner
            game.units[owner].feature_uses['block:monster_web']=1
            game.rng.seed(1)
            assert game.resolve_monster_web(owner,'fighter').save_success is False
        if dropped:
            # Exact published Fear consumer, actual arena record and normal
            # authoritative reconciliation; no fabricated unarmed gear/profile.
            from game_c5_fear import drop_held_items,reconcile_held_records
            original=deepcopy(work.state.party.records['fighter'].carried)
            assert drop_held_items(game,game.units['fighter'])
            reconcile_held_records(game,work.state.party.records)
            assert work.state.party.records['fighter'].carried==original
            assert not work.state.party.records['fighter'].equipped.weapon
        # Diagnostic actual lethal damage/cleanup, never a source-death shortcut
        # to native-object destruction. HP/table/status remain authoritative.
        for key in ('enemy','enemy.other'):
            game._hurt(game.units[key],game.units[key].hp+1,Dice(work.rng),damage_type='force')
            game._remove_dead(key)
        game._check_combat_over()
    session._transaction(session.state.revision,aftermath)
    session.combat(SettleCombatAction(),expected_revision=session.state.revision)
    assert session.state.mode=='explore'
    key=next(iter(session.state.monster_webs))
    assert len(session.state.monster_webs)==len(owners)
    assert session.state.monster_webs[key].hp==5
    assert session.state.actor_outcomes['enemy']=='dead'
    assert key in native_sources(session.state.party.units['fighter'])
    clock=session.state.elapsed_rounds
    session._transaction(session.state.revision,lambda work:services.elapse(work.state,2,work.rng))
    assert session.state.elapsed_rounds==clock+2 and session.state.monster_webs[key].hp==5
    assert key in native_sources(session.state.party.units['fighter'])
    current(tab)
    saved=tab.post(f'/campaigns/{session.instance_id}/saves',dict(name='Retained native quiet',revision=session.state.revision))
    assert saved.status_code==200,saved.text
    fresh=Tab(tab.client)
    loaded=fresh.post(f'/campaign-saves/{saved.json()["id"]}/load',{})
    assert loaded.status_code==200,loaded.text
    restored=session_for(fresh)
    assert restored.state.monster_webs[key].hp==5 and restored.state.actor_outcomes['enemy']=='dead'
    assert key in native_sources(restored.state.party.units['fighter'])
    if dropped:
        hero=restored.state.party.units['fighter']
        assert hero.dropped_weapon and hero.dropped_held_items
        assert not restored.state.party.records['fighter'].equipped.weapon
        owned=deepcopy(restored.state.party.records['fighter'].carried)
        obligations=deepcopy(hero.dropped_held_items)
        before=deepcopy(restored.saved_record())
        for action_id,object_id in [('free.native',key),('strike.cabinet',None)]:
            refused=request(fresh,dict(type='object_round_begin',action=action_id,confirmed=True,
                operation=dict(hero_id='fighter',object_id=object_id,
                    attack=dict(kind='held_weapon',attack_id=None))),status=400)
            assert 'actual_held_weapon_required' in refused.text
            assert restored.saved_record()==before and restored.object_round_view() is None
    restored._transaction(restored.state.revision,lambda work:work.rng.seed(17))
    xp={hero:r.xp for hero,r in restored.state.party.records.items()}
    view=begin(fresh,'free.native',dict(kind='unarmed'),key)
    assert view['object_round']['game']['playback']['attack_name']=='Unarmed Strike'
    assert view['object_round']['game']['playback']['disadvantage']
    continuation(fresh,dict(type='settle_combat'))
    result=finish(fresh).json()
    assert result['object_round'] is None and result['combat'] is None
    assert restored.state.monster_webs[key].hp==0
    assert key not in native_sources(restored.state.party.units['fighter'])
    if len(owners)>1:
        other=next(k for k in restored.state.monster_webs if k!=key)
        assert restored.state.monster_webs[other].hp==5
        assert native_sources(restored.state.party.units['fighter'])=={other}
        assert restored.state.web_aftermath_positions and 'restrained' in restored.state.party.units['fighter'].conditions
        restored._transaction(restored.state.revision,lambda work:work.rng.seed(17))
        begin(fresh,'free.native',dict(kind='unarmed'),other)
        continuation(fresh,dict(type='settle_combat'))
        finish(fresh)
        assert restored.state.monster_webs[other].hp==0
    assert not restored.state.web_aftermath_positions
    if dropped:
        assert restored.state.party.records['fighter'].carried==owned
        assert restored.state.party.units['fighter'].dropped_weapon
        assert restored.state.party.units['fighter'].dropped_held_items==obligations
        assert not restored.state.party.records['fighter'].equipped.weapon
    assert {hero:r.xp for hero,r in restored.state.party.records.items()}==xp
