"""Ignored staged public middleware/Work/API/CAS, genuine accepted dependencies.

Synthetic gallery/L5 starting diagnostics, not earned or quiet acceptance.
Giant Spider351, Bardic Inspiration91, rules/SRD_CC_v5.2.pdf; NOTICE.
"""
from copy import deepcopy

import pytest

from adventure import candidate_v6 as c6
from adventure.composition_current import Package
from adventure.progression import apply_class_level
from game_monster_web_measured import validate_measured_native_records
from models import Vec3
from test_bm29a_arena import active
from test_candidate import catalog, entity, text
import test_bm29_native_web_integrated_api as api


def measured_packages():
    deps=[api.primary_package(),api.undercastle_package(),api.level_two_package()]
    raw=active(gallery=True)[0].ir.model_dump(mode='json')
    raw['campaign']=deps[0].ir.campaign
    start=next(loc for loc in deps[0].ir.locations if loc.id==deps[0].ir.entry)
    raw['extends']=[dict(package=deps[0].id,package_version=deps[0].ir.package_version,
        sites=[start.site],locations=[dict(id=start.id,site=start.site,name=start.name.model_dump())])]
    raw['routes'].append(entity('join.probe',start=start.id,end='hub',kind='passage',
        outbound_label=text(),return_label=text(),duration_rounds=1,requires=dict(op='always')))
    return [*deps,Package.of(c6.Candidate.model_validate(raw),catalog())]


@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(api,'packages',measured_packages)
    generator=api.client.__wrapped__(tmp_path,monkeypatch)
    yield next(generator)
    with pytest.raises(StopIteration):next(generator)


def enter(client):
    actual,saved,_=client
    tab=api.Tab(actual)
    response=tab.post('/campaigns',dict(party_id=saved.id,party_revision=saved.revision))
    assert response.status_code==200,response.text
    api.intent(tab,dict(type='travel',route='join.probe'))
    api.intent(tab,dict(type='execute',action='accept'))
    api.intent(tab,dict(type='travel',route='door'))
    session=api.session_for(tab)
    def level_diagnostic(work):
        for key,unit in work.state.party.units.items():
            apply_class_level(unit,3)
            apply_class_level(unit,5)
            record=work.state.party.records[key]
            record.class_level,record.subclass=unit.class_level,unit.subclass
            record.hp,record.hp_max=unit.hp,unit.hp_max
    session._transaction(session.state.revision,level_diagnostic)
    api.current(tab)
    api.intent(tab,dict(type='execute',action='combat.begin',confirmed=True))
    def arrange(work):
        game=work.game
        game.deployment_pending=False
        positions={'fighter':(3,3),'sorcerer':(11,12),'cleric':(12,12),'rogue':(13,12),
                   'enemy':(5,7),'enemy.other':(10,7)}
        for key,(x,y) in positions.items():game.units[key].position=Vec3(x=x,y=y)
        game.rng.seed(2)
        game._roll_initiative()
        assert game._pending is None
        game.initiative_ties=[]
        game.initiative_order=['fighter','enemy','sorcerer','cleric','rogue','enemy.other']
        game.initiative_index=0
        game.round_number=1
        game._start_individual_turn(game.units['fighter'])
        game.selected_unit_id='fighter'
        game.units['fighter'].conditions.append('bardic_inspiration')
        game.rng.seed(2)
        game.bind_monster_web_state(session.program,work.state)
    session._transaction(session.state.revision,arrange)
    api.current(tab)
    return tab,session


@pytest.mark.parametrize('choice',['use','skip'])
def test_real_measured_optional_replay_request_dedup_and_stale_cas_keep_actual_work_owner(client,choice):
    tab,session=enter(client)
    game=session._work.game
    assert game._native_web_uses_measured_geometry()
    assert game._native_web_context().state is session._work.state
    assert game.rng is session._work.rng
    before=deepcopy(session._work); rng=session.rng_state()
    view=api.current(tab)
    body=dict(revision=view['revision'],action=dict(type='end_turn',unit_id='fighter'))
    headers=tab.headers()
    response=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=headers)
    assert response.status_code==200,response.text
    tab.revision=response.headers['x-state-revision']
    pending=response.json()['combat']['pending_decision']
    assert pending and pending['label']=='Bardic Inspiration'
    assert session.state.monster_webs=={} and session.rng_state()==rng
    repeated=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=headers)
    assert repeated.content==response.content
    api.combat(tab,dict(type='decide',decision_id=pending['id'],option_id=choice))
    game=session._work.game
    key='web.bmb.probe.1'
    validate_measured_native_records(game)
    assert game._native_web_context().state is session._work.state
    assert game.rng is session._work.rng
    assert game.units[key].hp==session.state.monster_webs[key].hp==5
    assert {(c.x,c.y,c.height_feet) for c in session.state.monster_webs[key].contact_cells}=={(3,3,0)}
    assert session.state.elapsed_rounds==before.state.elapsed_rounds and session.rng_state()!=rng
    committed=deepcopy(session._work); committed_rng=session.rng_state()
    stale=tab.client.post(f"/campaigns/{view['id']}/combat",json=body,headers=tab.headers())
    assert stale.status_code==409
    assert committed.state==session.state and committed_rng==session.rng_state()
    assert len(session.state.monster_webs)==1


def test_real_measured_bad_owner_error_restores_exact_campaign_state_rng_and_revision(client):
    tab,session=enter(client)
    api.failed_web(tab,session)
    while api.current(tab)['combat']['playback'] is not None:
        api.combat(tab,dict(type='settle_combat'))
    before=deepcopy(session._work); rng=session.rng_state()
    def corrupt_then_resolve(work):
        game=work.game
        game.bind_monster_web_state(session.program,work.state)
        row=work.state.monster_webs['web.bmb.probe.1']
        row.owner_actor='fighter'
        source=game.units['enemy']
        source.action_available,source.feature_uses['block:monster_web']=True,1
        game.active_unit_id=source.id
        game.resolve_monster_web(source.id,'cleric')
    with pytest.raises(ValueError,match='actual_record_owner'):
        session._transaction(session.state.revision,corrupt_then_resolve)
    assert session.state==before.state and session.rng_state()==rng
    assert session._work.game._native_web_context().state is session._work.state
    assert session._work.game.rng is session._work.rng
