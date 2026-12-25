"""Integrated public API/Work/replay/CAS; declared gameplay diagnostics.

SRD_CC_v5.2.pdf Giant Spider p351, Fire Bolt p132, Bardic Inspiration;
NOTICE. No retained candidates, generators, oracle or earned acceptance.
"""
from copy import deepcopy
from pathlib import Path
import random
import subprocess
import sys
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from adventure import candidate_v6 as c6
from adventure.campaign import CampaignSession
from adventure.campaign_state import validate_snapshot
from adventure.campaign_store import CampaignConflict, CampaignStore
from adventure.composition_current import Package
from campaign_packages import primary_package, undercastle_package
from campaign_presentation_l2 import level_two_package
from game import GameSession
from game_monster_web import MonsterWebMixin, MonsterWebObject
from game_authored_object_attack import AuthoredObjectAttackMixin
from game_botanical_scene_runtime import BotanicalSceneRuntimeMixin
from models import AreaEffect, CharacterDraft, SavedParty, Vec2, Vec3
from persist import JsonStore, get_store, set_store
from srd.abilities import get_ability, legal_targets
from srd.character import finalize_character
from srd.dice import Dice
from srd.effects import collect_unit_effects
from srd.status import active_sources
from test_bm29a_arena import active
from test_candidate import catalog, entity, text
from test_session_runtime import Tab

PACKET = Path(__file__).resolve().parent
ROOT = PACKET.parents[1]


@pytest.mark.parametrize('order', [
    'from game_monster_web import MonsterWebMixin; from game import GameSession',
    'from game import GameSession; from game_monster_web import MonsterWebMixin',
])
def test_real_shared_import_orders_and_actual_class_method_precedence(order):
    code = ('import sys; from pathlib import Path; p=Path(sys.argv[1]); r=p.parents[1]; '
        'sys.path.insert(0,str(r/"engine-backend")); ' + order + '; '
        'from game import _GameSessionBase; '
        'from game_action_dispatch import HURT_INTERCEPTOR_HOOKS, INTERCEPTOR_HOOKS; '
        'from game_authored_object_attack import AuthoredObjectAttackMixin; '
        'from game_botanical_scene_runtime import BotanicalSceneRuntimeMixin; '
        'from game_botanical_support_actions import BotanicalSupportActionMixin; '
        'from game_botanical_support_flight import BotanicalSupportFlightMixin; '
        'assert GameSession.apply is _GameSessionBase.apply; '
        'assert all("apply" not in c.__dict__ for c in (BotanicalSupportFlightMixin, BotanicalSupportActionMixin, BotanicalSceneRuntimeMixin, AuthoredObjectAttackMixin)); '
        'assert INTERCEPTOR_HOOKS == ("_intercept_botanical_support_flight_action", "_intercept_botanical_support_action", "_intercept_botanical_scene_runtime_action", "_intercept_authored_object_action", "_intercept_monster_web_action"); '
        'assert GameSession._intercept_botanical_support_flight_action is BotanicalSupportFlightMixin._intercept_botanical_support_flight_action; '
        'assert GameSession._intercept_botanical_support_action is BotanicalSupportActionMixin._intercept_botanical_support_action; '
        'assert GameSession._intercept_botanical_scene_runtime_action is BotanicalSceneRuntimeMixin._intercept_botanical_scene_runtime_action; '
        'assert GameSession._intercept_authored_object_action is AuthoredObjectAttackMixin._intercept_authored_object_action; '
        'assert GameSession._hurt is _GameSessionBase._hurt; '
        'assert HURT_INTERCEPTOR_HOOKS == ("_intercept_authored_object_hurt", "_intercept_monster_web_hurt"); '
        'assert GameSession._intercept_authored_object_hurt is AuthoredObjectAttackMixin._intercept_authored_object_hurt; '
        'assert GameSession._intercept_monster_web_hurt is MonsterWebMixin._intercept_monster_web_hurt; '
        'assert GameSession.__mro__.index(AuthoredObjectAttackMixin) < GameSession.__mro__.index(MonsterWebMixin)')
    result = subprocess.run([sys.executable,'-c',code,str(PACKET)],cwd=ROOT,
        capture_output=True,text=True,timeout=30)
    assert result.returncode == 0, result.stderr


def packages():
    deps=[primary_package(),undercastle_package(),level_two_package()]
    raw=active()[0].ir.model_dump(mode='json')
    raw['campaign']=deps[0].ir.campaign
    start=next(loc for loc in deps[0].ir.locations if loc.id==deps[0].ir.entry)
    raw['extends']=[dict(package=deps[0].id,package_version=deps[0].ir.package_version,
        sites=[start.site],locations=[dict(id=start.id,site=start.site,name=start.name.model_dump())])]
    raw['routes'].append(entity('join.probe',start=start.id,end='hub',kind='passage',
        outbound_label=text(),return_label=text(),duration_rounds=1,requires=dict(op='always')))
    return [*deps,Package.of(c6.Candidate.model_validate(raw),catalog())]


@pytest.fixture
def client(tmp_path,monkeypatch):
    from game import _GameSessionBase
    from game_action_dispatch import HURT_INTERCEPTOR_HOOKS, INTERCEPTOR_HOOKS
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
    assert GameSession._hurt is _GameSessionBase._hurt
    assert HURT_INTERCEPTOR_HOOKS == ("_intercept_authored_object_hurt", "_intercept_monster_web_hurt")
    assert GameSession._intercept_authored_object_hurt is AuthoredObjectAttackMixin._intercept_authored_object_hurt
    assert GameSession._intercept_monster_web_hurt is MonsterWebMixin._intercept_monster_web_hurt
    import main
    import campaign_packages
    rows=packages()
    before=[p.fingerprint() for p in rows[:3]]
    monkeypatch.setattr(campaign_packages,'registered_districts',lambda: rows[1:])
    monkeypatch.setattr(campaign_packages,'readable_districts',lambda: rows[1:])
    records=[finalize_character(CharacterDraft(name=key,species_id='human',
        background_id='soldier',class_id=key,**(dict(cantrips=['fire_bolt','shocking_grasp','sorcerous_burst','acid_splash'],
            prepared=['burning_hands','charm_person']) if key=='sorcerer' else {})),character_id=key)
        for key in ('fighter','sorcerer','cleric','rogue')]
    set_store(JsonStore(tmp_path))
    saved=get_store().put_party(SavedParty(id=str(uuid4()),updated_at='2026-10-04T00:00:00+00:00',
        name='Native Web diagnostic',members=records,money_cp=sum(r.gold_gp for r in records)*100))
    with TestClient(main.app) as actual:
        yield actual,saved,rows
    set_store(None)
    assert before==[p.fingerprint() for p in rows[:3]]


def current(tab):
    response=tab.client.get('/campaigns/active',headers={'X-Game-Session':tab.session_id})
    assert response.status_code==200,response.text
    tab.revision=response.headers['x-state-revision']
    return response.json()


def intent(tab,body):
    view=current(tab)
    response=tab.post(f"/campaigns/{view['id']}/intent",dict(revision=view['revision'],intent=body))
    assert response.status_code==200,response.text
    return response.json()


def session_for(tab):
    from session_runtime import SessionMiddleware
    item=tab.client.app.middleware_stack
    while not isinstance(item,SessionMiddleware):item=item.app
    return item.sessions[tab.session_id].campaign_session


def enter(client):
    actual,saved,_=client
    tab=Tab(actual)
    response=tab.post('/campaigns',dict(party_id=saved.id,party_revision=saved.revision))
    assert response.status_code==200,response.text
    intent(tab,dict(type='travel',route='join.probe'))
    intent(tab,dict(type='execute',action='accept'))
    intent(tab,dict(type='travel',route='door'))
    intent(tab,dict(type='execute',action='combat.begin',confirmed=True))
    session=session_for(tab)
    # Synthetic starting turn/condition/positions, genuine engine thereafter.
    def arrange(work):
        game=work.game
        game.deployment_pending=False
        game.rng.seed(17)  # Actual rolls select a player first, no discarded AI turn.
        game._roll_initiative()  # Genuine counts/rolls; only diagnostic order below.
        game.initiative_ties=[]
        game.initiative_order=['fighter','enemy','sorcerer','cleric','rogue','enemy.other']
        game.initiative_index=0
        game.round_number=1
        game._start_individual_turn(game.units['fighter'])
        game.selected_unit_id='fighter'
        game.units['fighter'].position=Vec3(x=6,y=10)
        game.units['fighter'].conditions.append('bardic_inspiration')
        for key,x in [('sorcerer',7),('cleric',8),('rogue',9)]:game.units[key].position=Vec3(x=x,y=14)
        game.rng.seed(2)  # Actual start-turn d6, then failed DEX save.
    session._transaction(session.state.revision,arrange)
    current(tab)
    return tab,session


def combat(tab,action,status=200,headers=None):
    view=current(tab)
    body=dict(revision=view['revision'],action=action)
    if action['type'] in {'settle_combat','settle_move'}:
        body.update(playback_id=view['combat']['playback']['id'],playback_epoch=view['combat']['playback_epoch'])
    response=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=headers or tab.headers())
    assert response.status_code==status,response.text
    tab.revision=response.headers['x-state-revision']
    return response


@pytest.mark.parametrize('choice', ['skip','use'])
def test_actual_api_optional_save_replay_keeps_work_owner_rng_and_request_identity(client,choice):
    tab,session=enter(client)
    before,rng=deepcopy(session._work),session.rng_state()
    view=current(tab)
    body=dict(revision=view['revision'],action=dict(type='end_turn',unit_id='fighter'))
    headers=tab.headers()
    response=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=headers)
    assert response.status_code==200,response.text
    tab.revision=response.headers['x-state-revision']
    pending=response.json()['combat']['pending_decision']
    assert pending is not None, (response.json()['combat']['playback'],session._work.game.combat_log,
        session._work.game.active_unit_id,session._work.game.units['fighter'].conditions,
        session._work.game.units['enemy'].feature_uses)
    assert pending['label']=='Bardic Inspiration'
    assert session.state.monster_webs=={} and session.rng_state()==rng
    assert session._work.game._monster_web_context.state is session._work.state
    assert session._work.game.rng is session._work.rng
    repeated=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=headers)
    assert repeated.content==response.content
    decision=dict(type='decide',decision_id=pending['id'],option_id=choice)
    result=combat(tab,decision).json()
    game=session._work.game
    assert game._monster_web_context.state is session._work.state and game.rng is session._work.rng
    assert len(session.state.monster_webs)==1
    key='web.bmb.probe.1'
    assert game.units[key].hp==session.state.monster_webs[key].hp==5
    assert 'bardic_inspiration' in game.units['fighter'].conditions if choice=='skip' else 'bardic_inspiration' not in game.units['fighter'].conditions
    assert result['combat']['playback']['save_dc']==13
    assert session.state.elapsed_rounds==before.state.elapsed_rounds
    assert session.rng_state()!=rng
    assert game.units['enemy'].feature_uses['block:monster_web']==0
    assert not game.units['enemy'].action_available
    stale=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=tab.headers())
    assert stale.status_code==409
    assert len(session.state.monster_webs)==1


def failed_web(tab,session):
    response=combat(tab,dict(type='end_turn',unit_id='fighter')).json()
    pending=response['combat']['pending_decision']
    combat(tab,dict(type='decide',decision_id=pending['id'],option_id='skip'))
    return 'web.bmb.probe.1'


def test_actual_source_pairs_tick_and_effect_projection_never_merge_or_expire(client):
    tab,session=enter(client)
    first=failed_web(tab,session)
    game=session._work.game
    game.active_unit_id='enemy.other'
    game._start_individual_turn(game.units['enemy.other'])
    game.rng.seed(1)
    game.resolve_monster_web('enemy.other','fighter')
    target=game.units['fighter']
    second='web.bmb.probe.2'
    assert {e['source'] for e in active_sources(target) if e['spell']=='monster_web'}=={first,second}
    for key in game.units:
        game._status_tick(game.units[key].controller,unit_id=key)
    effects=collect_unit_effects(target,game.units.values())
    assert {e.id for e in effects if e.id.startswith('monster_web:')}=={'monster_web:'+first,'monster_web:'+second}
    assert all(e.remaining_rounds is None for e in effects if e.id.startswith('monster_web:'))
    game._hurt(game.units[first],5,Dice(game.rng),damage_type='slashing')
    assert 'restrained' in target.conditions and [e['source'] for e in active_sources(target) if e['spell']=='monster_web']==[second]
    assert game.to_state().units


def test_actual_fire_bolt_cast_damages_only_object_not_bound_hero_or_spell_timer(client):
    tab,session=enter(client)
    key=failed_web(tab,session)
    game=session._work.game
    # Drain actual pending native playback, then diagnostic active caster turn.
    while current(tab)['combat']['playback'] is not None:
        combat(tab,dict(type='settle_combat'))
    def arrange(work):
        game=work.game
        game.active_unit_id='sorcerer'
        game._start_individual_turn(game.units['sorcerer'])
        game.selected_unit_id='sorcerer'
        game.rng.seed(5)
    session._transaction(session.state.revision,arrange)
    game=session._work.game
    obj=game.units[key]
    caster=game.units['sorcerer']
    assert obj in legal_targets(caster,get_ability('fire_bolt'),game.units.values())
    for spell in ('magic_missile','sacred_flame','ray_of_frost','poison_spray'):
        assert obj not in legal_targets(caster,get_ability(spell),game.units.values())
    hero_hp=game.units['fighter'].hp
    result=combat(tab,dict(type='cast',unit_id='sorcerer',ability_id='fire_bolt',target_id=key)).json()
    row=session.state.monster_webs[key]
    assert row.hp==session._work.game.units[key].hp==0 and row.destroyed_round is not None
    assert session._work.game.units['fighter'].hp==hero_hp
    assert not session._work.game.units[key].object_burning
    assert not session._work.game.units['sorcerer'].action_available
    assert result['combat']['playback']['ability_id']=='fire_bolt'


def test_actual_campaign_cas_failure_rolls_back_native_hp_rng_and_view(client,monkeypatch):
    tab,session=enter(client)
    key=failed_web(tab,session)
    before,rng,record=deepcopy(session._work),session.rng_state(),session.saved_record()
    def refused(*args,**kwargs):raise CampaignConflict('Diagnostic stale CAS')
    monkeypatch.setattr(session._store,'put',refused)
    def mutate(work):
        work.game.bind_monster_web_state(session.program,work.state)
        work.game._hurt(work.game.units[key],3,Dice(work.rng),damage_type='fire')
    with pytest.raises(CampaignConflict,match='stale CAS'):
        session._transaction(session.state.revision,mutate)
    assert session._work.state==before.state and session._work.game.units==before.game.units
    assert session.rng_state()==rng and session.saved_record()==record
    assert session._work.game._monster_web_context.state is session._work.state


def test_actual_shatter_cast_updates_native_owner_tombstone_and_releases_restraint(client):
    from adventure.progression import apply_class_level
    from srd.spell_access import grant_selection
    tab,session=enter(client)
    key=failed_web(tab,session)
    while current(tab)['combat']['playback'] is not None:
        combat(tab,dict(type='settle_combat'))
    def arrange(work):
        # Explicit diagnostic L3/selection; real cast/Work ownership follows.
        game=work.game
        caster=game.units['sorcerer']
        apply_class_level(caster,3)
        record=work.state.party.records[caster.id]
        record.class_level,record.subclass=caster.class_level,caster.subclass
        record.hp,record.hp_max=caster.hp,caster.hp_max
        caster.spell_selection.prepared.append('shatter')
        record.spell_selection=caster.spell_selection.model_copy(deep=True)
        grant_selection(caster)
        game._start_individual_turn(caster)
        game.selected_unit_id=caster.id
        game.rng.seed(5)
    session._transaction(session.state.revision,arrange)
    target=session._work.game.units['fighter']
    aim=dict(x=target.position.x,y=target.position.y)
    before=session._work.game.units['sorcerer'].spell_slots_2
    result=combat(tab,dict(type='cast',unit_id='sorcerer',ability_id='shatter',
                          target=aim,confirm=True)).json()
    row=session.state.monster_webs[key]
    assert row.hp==session._work.game.units[key].hp==0
    assert row.destroyed_round is not None
    assert not any(e['spell']=='monster_web' and e['source']==key
                   for e in active_sources(session._work.game.units['fighter']))
    assert session._work.game.units['sorcerer'].spell_slots_2==before-1
    assert result['combat']['playback']['ability_id']=='shatter'


def test_actual_api_native_creation_cas_failure_keeps_pending_and_all_authorities(client,monkeypatch):
    tab,session=enter(client)
    response=combat(tab,dict(type='end_turn',unit_id='fighter')).json()
    pending=response['combat']['pending_decision']
    before,rng,record=deepcopy(session._work),session.rng_state(),session.saved_record()
    def refused(*args,**kwargs):raise CampaignConflict('Diagnostic stale CAS')
    monkeypatch.setattr(session._store,'put',refused)
    combat(tab,dict(type='decide',decision_id=pending['id'],option_id='skip'),status=409)
    assert session.state.monster_webs=={} and session._work.state==before.state
    assert session._work.game.units==before.game.units and session.rng_state()==rng
    assert session._work.game.pending_decision.id==pending['id'] and session.saved_record()==record
    assert session._work.game._monster_web_context.state is session._work.state
    assert session._work.game.rng is session._work.rng


def test_actual_forced_walk_refreshes_native_contact_and_fire_uses_separate_spell_area(client):
    tab,session=enter(client)
    key=failed_web(tab,session)
    game=session._work.game
    target=game.units['fighter']
    game._apply_walk(target,[(6,10),(7,10)],['E'],1,forced=True)
    assert [(c.x,c.y) for c in session.state.monster_webs[key].contact_cells]==[(7,10)]
    assert game.units[key].position==Vec3(x=7,y=10)
    caster=game.units['sorcerer']
    spell=AreaEffect(id='diagnostic.spell.web',ability_id='web',source_id=caster.id,
        origin=Vec2(x=7,y=10),tiles=[Vec2(x=7,y=10)],slot_level=2)
    caster.area_effects.append(spell)
    game._hurt(game.units[key],3,Dice(game.rng),damage_type='fire',source=caster)
    assert session.state.monster_webs[key].hp==0 and not game.units[key].object_burning
    assert spell.burning_tiles=={'7,10':{'source':caster.id,'side':'player'}}
    assert game.units[key].area_effects==[]
    game._web_turn_start('player',unit_id=caster.id)
    assert spell.tiles==[] and session.state.monster_webs[key].hp==0


@pytest.mark.parametrize('body', [False,True])
def test_actual_aftermath_schema6_store_resume_and_corrupt_pair_refusal(client,body):
    tab,session=enter(client)
    key=failed_web(tab,session)
    # Diagnostic lethal outcomes, actual combat settlement/aftermath/callback/CAS.
    def finish(work):
        game=work.game
        if body:
            victim=game.units['fighter']
            game._hurt(victim,victim.hp+victim.hp_max,Dice(game.rng),damage_type='piercing',source=game.units['enemy'])
            assert victim.dead
        for name in ('enemy','enemy.other'):game.units[name].hp=0;game.units[name].dead=True
        game._pending=None
        game._playback_queue=[]
        game.pending_decision=None
        game.active_unit_id='cleric'
        game.active_side='player'
        game.initiative_index=3
    session._transaction(session.state.revision,finish)
    combat(tab,dict(type='end_turn',unit_id='cleric'))
    assert session.state.mode=='explore' and session._work.game is None
    snapshot=session.saved_record().snapshot
    validate_snapshot(snapshot,session)
    assert snapshot.state.monster_webs[key].hp==5
    assert set(snapshot.state.web_aftermath_positions)==set(snapshot.state.party.units)
    assert snapshot.state.web_aftermath_positions['fighter'].y==10
    assert snapshot.state.party.units['fighter'].dead is body
    loaded=CampaignSession.resume(CampaignStore(get_store().root),session.instance_id,
        session.ir,catalog=session.catalog,bindings=session.bindings,districts=session.packages[1:])
    assert loaded.state.monster_webs==session.state.monster_webs
    assert loaded.state.web_aftermath_positions==session.state.web_aftermath_positions
    assert loaded.rng_state()==session.rng_state()
    corrupt=deepcopy(snapshot)
    corrupt.state.party.units['fighter'].status_sources=[]
    with pytest.raises(ValueError,match='campaign_web_status'):validate_snapshot(corrupt,session)
