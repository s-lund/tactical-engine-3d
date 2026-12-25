"""Ignored public middleware/Work/CAS tests, synthetic measured binding only.

No quiet object-round placement/entry or source registration is installed here.
Attack177, Shatter161, Bardic Inspiration91, SRD_CC_v5.2.pdf; NOTICE.
"""
from copy import deepcopy
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from game import GameSession
from game_authored_object_attack import AuthoredObjectAttackMixin
from game_botanical_scene_runtime import BotanicalSceneRuntimeMixin
from game_authored_object_measured import MeasuredObjectPlacement, validate_measured_object_records
from models import DecideAction, SavedParty, Vec3
from persist import JsonStore,get_store,set_store
from srd.spell_access import grant_selection
from test_bm26a_advancement import attained_four,level_five_action
from test_bm29_object_round_integrated_api import packages
import test_bm29_native_web_integrated_api as api


@pytest.fixture
def client(tmp_path,monkeypatch):
    import main,campaign_packages
    from game import _GameSessionBase
    from game_action_dispatch import INTERCEPTOR_HOOKS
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
    rows=packages();pins=[row.fingerprint() for row in rows[:3]]
    monkeypatch.setattr(campaign_packages,'registered_districts',lambda:rows[1:])
    monkeypatch.setattr(campaign_packages,'readable_districts',lambda:rows[1:])
    confirmed=attained_four(tmp_path/'confirmed')
    for key in ('fighter','sorcerer','cleric','rogue'):
        confirmed.level_up(level_five_action(confirmed,key),expected_revision=confirmed.state.revision)
    party=confirmed.state.party
    set_store(JsonStore(tmp_path/'api'))
    saved=get_store().put_party(SavedParty(id=str(uuid4()),updated_at='2026-10-04T00:00:00+00:00',
        name='Measured object diagnostic',members=list(party.records.values()),
        combatants=party.units,money_cp=party.currency_gp*100))
    with TestClient(main.app) as actual:yield actual,saved,rows
    set_store(None)
    assert pins==[row.fingerprint() for row in rows[:3]]


def enter(client,*,inspiration=False,caster=False):
    actual,saved,_=client;tab=api.Tab(actual)
    response=tab.post('/campaigns',dict(party_id=saved.id,party_revision=saved.revision))
    assert response.status_code==200,response.text
    api.intent(tab,dict(type='travel',route='join.probe'))
    api.intent(tab,dict(type='execute',action='accept'))
    api.intent(tab,dict(type='travel',route='door'))
    session=api.session_for(tab)
    def selection(work):
        unit=work.state.party.units['sorcerer'];record=work.state.party.records[unit.id]
        unit.spell_selection.prepared.append('shatter')
        record.spell_selection=unit.spell_selection.model_copy(deep=True)
        grant_selection(unit)
    session._transaction(session.state.revision,selection);api.current(tab)
    api.intent(tab,dict(type='execute',action='combat.begin',confirmed=True))
    def bind(work):
        game=work.game;game.deployment_pending=False
        for key,(x,y) in dict(fighter=(5,11),sorcerer=(6,11),cleric=(12,12),
            rogue=(13,12),enemy=(5,7),**{'enemy.other':(10,7)}).items():
            game.units[key].position=Vec3(x=x,y=y)
        game.rng.seed(2);game._roll_initiative()
        while game.pending_decision is not None:
            assert game._decision_data['kind']=='alert_swap'
            game.apply(DecideAction(decision_id=game.pending_decision.id,option_id='skip'))
        while game.initiative_ties:game.choose_initiative(game.initiative_ties[0])
        assert game._pending is None
        game.round_number=1
        game.bind_monster_web_state(session.program,work.state)
        value=MeasuredObjectPlacement(object_id='object.cabinet',location_id='room',
            encounter_id='encounter.probe',position=(5,10),footprint_w=1,footprint_h=1,
            support_feet=0,foot_feet=0,body_feet=5,solid=True,cover_degree='total',target_sample_offset_feet=5)
        game.bind_authored_objects(session.program,work.state,{'object.cabinet':value})
        key='sorcerer' if caster else 'fighter'
        game.initiative_index=game.initiative_order.index(key)
        game._start_individual_turn(game.units[key]);game.selected_unit_id=key
        if inspiration:game.units[key].conditions.append('bardic_inspiration')
        game.rng.seed(1)
    session._transaction(session.state.revision,bind);api.current(tab)
    return tab,session


@pytest.mark.parametrize('choice',['use','skip'])
def test_actual_optional_attack_replay_keeps_owner_declaration_rng_and_cas(client,choice):
    tab,session=enter(client,inspiration=True);game=session._work.game
    declaration=game._object_owner().placements['object.cabinet']
    before,rng=deepcopy(session._work),session.rng_state()
    view=api.current(tab);body=dict(revision=view['revision'],action=dict(type='attack',unit_id='fighter',target_id='object.cabinet'))
    headers=tab.headers()
    response=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=headers)
    assert response.status_code==200,response.text
    tab.revision=response.headers['x-state-revision']
    pending=response.json()['combat']['pending_decision']
    assert pending and pending['label']=='Bardic Inspiration'
    assert session.state.authored_objects['object.cabinet'].hp==10 and session.rng_state()==rng
    duplicate=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=headers)
    assert duplicate.content==response.content
    api.combat(tab,dict(type='decide',decision_id=pending['id'],option_id=choice))
    game=session._work.game;validate_measured_object_records(game)
    assert game._object_owner().state is session._work.state
    assert game._object_owner().program is session.program and game.rng is session._work.rng
    assert game.units['object.cabinet'].measured_placement is game._object_owner().placements['object.cabinet'] is declaration
    assert not game.units['fighter'].action_available and game._remaining_attack_strikes(game.units['fighter'])==1
    assert session.state.elapsed_rounds==before.state.elapsed_rounds and session.rng_state()!=rng
    accepted=deepcopy(session._work);accepted_rng=session.rng_state()
    stale=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=tab.headers())
    assert stale.status_code==409 and session.state==accepted.state and session.rng_state()==accepted_rng


def test_actual_api_paid_shatter_updates_only_same_object_hp_owner_without_collection(client):
    tab,session=enter(client,caster=True)
    slot=session._work.game.units['sorcerer'].spell_slots_2
    api.combat(tab,dict(type='cast',unit_id='sorcerer',ability_id='shatter',target=dict(x=5,y=11),confirm=True))
    # Confirmed party carries actual optional check resources. Complete the
    # spell's genuine save decisions, rather than assume its roll is terminal.
    decisions=[]
    for _ in range(12):
        pending=api.current(tab)['combat']['pending_decision']
        if pending is None:break
        assert any(option['id']=='skip' for option in pending['options'])
        decisions.append(pending['label'])
        api.combat(tab,dict(type='decide',decision_id=pending['id'],option_id='skip'))
    else:raise AssertionError('actual optional spell checks did not finish')
    assert decisions
    game=session._work.game;validate_measured_object_records(game)
    assert game.units['sorcerer'].spell_slots_2==slot-1
    assert session.state.authored_objects['object.cabinet'].hp==game.units['object.cabinet'].hp==0
    assert session.state.containers['cabinet'].status=='open' and not session.state.containers['cabinet'].taken
    assert game._object_owner().state is session._work.state and game.rng is session._work.rng


def test_actual_work_corrupt_object_rollback_preserves_revision_rng_and_owner(client):
    tab,session=enter(client)
    before,rng=deepcopy(session._work),session.rng_state()
    def corrupt(work):
        game=work.game
        game.units['object.cabinet'].action_available=True
        game.apply(__import__('models').AttackAction(unit_id='fighter',target_id='object.cabinet'))
    with pytest.raises(ValueError,match='stale_projection'):
        session._transaction(session.state.revision,corrupt)
    assert session.state==before.state and session.rng_state()==rng
    assert session._work.game.rng is session._work.rng and session._work.game._object_owner().state is session._work.state
    validate_measured_object_records(session._work.game)
