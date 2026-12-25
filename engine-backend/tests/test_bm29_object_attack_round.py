"""Real preparation probes with synthetic placement; no production admission.

Attack p177, Breaking Objects pp177-178, Unarmed Strike p190,
rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from copy import deepcopy
from uuid import uuid4

import pytest

from adventure import botanical_arena, candidate_v6 as c
from adventure.district import DistrictSession
from adventure.composition_current import Package, compose
from adventure.district import Work
from adventure.district_object_round import ObjectActionRound, ObjectRoundFrame
from game import GameSession
from game_authored_object_attack import AuthoredObjectAttackMixin, ObjectPlacement
from game_monster_web import MonsterWebMixin
from models import AttackAction, SettleCombatAction, Vec3
from srd.dice import Dice
from srd.carried_light import PACK_LIGHTS, unpack
from test_bm26b_contract import cabinet_package
from test_bm29a_arena import active
from test_candidate import action, catalog


if issubclass(GameSession,AuthoredObjectAttackMixin):
    PreparedGame = GameSession
elif issubclass(GameSession,MonsterWebMixin):
    class PreparedGame(AuthoredObjectAttackMixin,GameSession):
        pass
else:
    class PreparedGame(AuthoredObjectAttackMixin,MonsterWebMixin,GameSession):
        pass


@pytest.fixture
def core(monkeypatch):
    old, _ = active()
    raw = old.ir.model_dump(mode='json')
    cab = cabinet_package()
    raw['items'].append(cab['items'][-1])
    raw['item_sources'].append(cab['item_sources'][-1])
    raw['containers'] = cab['containers']
    raw['authored_objects'] = cab['authored_objects']
    host = DistrictSession(c.Candidate.model_validate(raw), list(old.state.party.records.values()),
        catalog=catalog())
    state = host.state
    state.location = 'room'
    state.visited_locations.add('room')
    state.known_locations.add('room')
    state.mode, state.active_encounter = 'combat','encounter.probe'
    monkeypatch.setattr(botanical_arena,'GameSession',PreparedGame)
    game = botanical_arena.build_botanical_arena(host.program,state,host._work.rng,
        lambda key:host.texts[key].text)
    game.deployment_pending = False
    game._start_individual_turn(game.units['fighter'])
    game.selected_unit_id = 'fighter'
    game.units['fighter'].position = Vec3(x=5,y=11,z=0)
    game.bind_authored_objects(host.program,state,{'object.cabinet':ObjectPlacement(
        position=Vec3(x=5,y=10,z=0),footprint_w=1,footprint_h=1)})
    game.bind_monster_web_state(host.program,state)
    game.rng.seed(1)
    return host,state,game


def test_actual_object_strike_uses_real_action_budget_and_hp_without_loot(core):
    host,state,game = core
    before = state.party.model_copy(deep=True)
    game.apply(AttackAction(type='attack',unit_id='fighter',target_id='object.cabinet'))
    assert not game.units['fighter'].action_available
    assert game._remaining_attack_strikes(game.units['fighter']) == 0
    assert state.party == before
    assert state.authored_objects['object.cabinet'].hp == game.units['object.cabinet'].hp
    assert not state.containers['cabinet'].taken
    assert game._object_noise == {'encounter.probe'}
    assert state.elapsed_rounds == 0
    assert state.encounters['encounter.probe'] == 'unresolved'
    assert game._pending.resolved


@pytest.mark.parametrize('kind,amount,hp',[('poison',8,10),('psychic',8,10),
    ('fire',4,6),('slashing',11,0)])
def test_actual_cabinet_damage_traits_and_open_without_take(core,kind,amount,hp):
    _,state,game = core
    target = game.units['object.cabinet']
    before = deepcopy(state.party)
    game._hurt(target,amount,Dice(game.rng),damage_type=kind)
    assert target.hp == state.authored_objects[target.id].hp == hp
    assert state.party == before
    assert not state.containers['cabinet'].taken
    assert state.containers['cabinet'].status == ('open' if hp == 0 else 'locked')
    assert state.containers['cabinet'].opened_by == ('damage' if hp == 0 else None)


@pytest.mark.parametrize('change',['far','hp','weapon','drop','height','action','resistance','damageable','wall'])
def test_actual_stale_object_admission_spends_nothing(core,change):
    _,state,game = core
    actor,target = game.units['fighter'],game.units['object.cabinet']
    if change == 'far':actor.position = Vec3(x=1,y=11,z=0)
    elif change == 'hp':target.hp = 9
    elif change == 'weapon':actor.attack_bonus += 1
    elif change == 'drop':actor.dropped_weapon = True
    elif change == 'height':actor.position.z = 2
    elif change == 'action':actor.action_available = False
    elif change == 'resistance':target.damage_resistances=['slashing']
    elif change == 'damageable':target.object_damageable=False
    else:game.void_tiles.add((5,10))
    before,rng = deepcopy((state,game.units)),game.rng.getstate()
    with pytest.raises(ValueError):
        game.apply(AttackAction(type='attack',unit_id='fighter',target_id=target.id))
    assert (state,game.units) == before and game.rng.getstate() == rng
    assert not game._object_noise


def test_real_attached_native_web_can_be_hit_while_restrained_and_has_no_creature_death(core):
    _,state,game = core
    game.active_unit_id = 'enemy'
    game.units['enemy'].feature_uses['block:monster_web'] = 1
    game.rng.seed(1)
    event = game.resolve_monster_web('enemy','fighter')
    assert event.save_success is False
    key = next(iter(state.monster_webs))
    game.active_unit_id = 'fighter'
    actor = game.units['fighter']
    assert 'restrained' in actor.conditions
    game.rng.seed(17)
    game.apply(AttackAction(unit_id='fighter',target_id=key))
    assert game._pending.disadvantage and game._pending.outcome == 'hit'
    assert state.monster_webs[key].hp == 0
    assert 'restrained' not in actor.conditions and not game._object_noise
    game.apply(SettleCombatAction())
    assert key not in game.units and state.monster_webs[key].hp == 0
    assert 'downed' not in actor.conditions and not actor.dead
    assert (5,12) in game._reachable  # Actual post-settlement botanical refresh.


@pytest.mark.parametrize('result',['miss','destroy'])
def test_printed_native_unarmed_kick_preserves_held_gear_and_excludes_weapon_bonuses(core,result):
    from srd.dice import ability_modifier
    _,state,game = core
    game.active_unit_id = 'enemy'
    game.units['enemy'].feature_uses['block:monster_web'] = 1
    game.rng.seed(1)
    assert game.resolve_monster_web('enemy','fighter').save_success is False
    key = next(iter(state.monster_webs))
    game.active_unit_id = 'fighter'
    actor = game.units['fighter']
    held = deepcopy(state.party.records['fighter'].equipped)
    # Diagnostic weapon-only context. The basic body profile must not inherit
    # any Magic Weapon, Great Weapon Fighting or Savage Attacker contribution.
    actor.concentrating_ability = 'magic_weapon'
    actor.fighting_style = 'great_weapon_fighting'
    actor.origin_feat = 'savage_attacker'
    profile = {f:deepcopy(getattr(actor,f)) for f in ('attack_name','attack_kind',
        'attack_bonus','damage_dice','damage_die','damage_modifier','damage_type',
        'range_feet','weapon_properties','equipped_weapon_id','carried_weapon_ids')}
    if result=='destroy':
        game._hurt(game.units[key],1,Dice(game.rng),damage_type='bludgeoning')
        assert state.monster_webs[key].hp == 4
    game.rng.seed(2 if result=='miss' else 17)
    if result=='miss':
        # Owned primitive probe only: the unchanged shared effect collector has
        # no monster_web tag. Actual miss playback/API is tested in the composed
        # review snapshot with all native source/status hooks installed.
        admitted = game._object_strike_legal(actor,game.units[key],unarmed=True)
        event = game._resolve_object_strike(actor,game.units[key],admitted)
    else:
        game.apply(AttackAction(unit_id='fighter',target_id=key,attack_id='unarmed_strike'))
        event = game._pending
    assert event.attack_name == 'Unarmed Strike' and event.delivery == 'melee'
    assert not actor.action_available and game._remaining_attack_strikes(actor)==0
    assert {f:getattr(actor,f) for f in profile} == profile
    assert state.party.records['fighter'].equipped == held
    assert event.outcome == ('miss' if result=='miss' else 'hit')
    if result=='destroy':
        assert event.damage == max(0,1+ability_modifier(actor.strength))
        assert state.monster_webs[key].hp==0 and 'restrained' not in actor.conditions
    else:
        assert state.monster_webs[key].hp==5 and 'restrained' in actor.conditions
    if result=='destroy':
        game.apply(SettleCombatAction())
        assert key not in game.units
    assert state.party.records['fighter'].equipped == held and not game._object_noise


@pytest.mark.parametrize('attack_id',['unarmed_strike','torch_strike'])
def test_cabinet_refuses_unarmed_and_torch_without_action_rng_or_hp_change(core,attack_id):
    _,state,game=core
    before,rng=deepcopy((state,game.units)),game.rng.getstate()
    with pytest.raises(ValueError):
        game.apply(AttackAction(unit_id='fighter',target_id='object.cabinet',attack_id=attack_id))
    assert (state,game.units)==before and game.rng.getstate()==rng
    assert not game._object_noise


def test_basic_body_profile_consumes_existing_sap_without_held_mastery_rider(core):
    from game_authored_object_attack import BasicUnarmedProfile, resolve_basic_unarmed
    _,_,game=core
    actor=game.units['fighter']
    target=game.units['object.cabinet']
    actor.mastery_marks=[dict(kind='sap',source='enemy'),dict(kind='slow',source='enemy')]
    actor.mastery_weapons=['longsword']
    event=resolve_basic_unarmed(actor,target,Dice(game.rng),game.units.values(),BasicUnarmedProfile.of(actor))
    assert event.disadvantage
    assert actor.mastery_marks==[dict(kind='slow',source='enemy')]
    assert not actor.mastery_used and not target.mastery_marks


def test_actual_rogue_object_hit_has_no_creature_sneak_mastery_or_reaction_riders(core,monkeypatch):
    _,state,game=core
    game.active_unit_id='enemy'
    game.units['enemy'].feature_uses['block:monster_web']=1
    game.rng.seed(1)
    assert game.resolve_monster_web('enemy','fighter').save_success is False
    target=game.units[next(iter(state.monster_webs))]
    actor=game.units['rogue']
    game._start_individual_turn(actor)
    game.selected_unit_id='rogue'
    actor.position=Vec3(x=6,y=11)
    def creature_only(*args,**kwargs):
        raise AssertionError('creature-only finish pipeline entered for object')
    monkeypatch.setattr(game,'_after_weapon_mastery',creature_only)
    before=deepcopy(game._sneak_used_this_turn)
    reactions={key:unit.reaction_available for key,unit in game.units.items()}
    game.rng.seed(17)
    # Actual owner/profile/range/Action guards, then real strike primitive. The
    # composed snapshot separately covers full shared projection/API admission.
    profile=game._object_strike_legal(actor,target)
    event=game._resolve_object_strike(actor,target,profile)
    assert event.outcome=='hit' and event.damage<=actor.damage_die*actor.damage_dice+actor.damage_modifier
    assert game._sneak_used_this_turn==before
    assert game.pending_decision is None and not target.mastery_marks
    assert {key:unit.reaction_available for key,unit in game.units.items()}==reactions


@pytest.mark.parametrize('imports',[
    'import game_authored_object_attack; import game',
    'import game; import game_authored_object_attack',
    'import adventure.district_object_round; import adventure.district',
    'import adventure.district; import adventure.district_object_round'])
def test_fresh_process_owned_import_orders(imports):
    import os
    from pathlib import Path
    import subprocess
    import sys
    backend=Path(__file__).resolve().parents[1]
    env=dict(os.environ,PYTHONPATH=str(backend))
    result=subprocess.run([sys.executable,'-c',imports],cwd=backend,env=env,
        capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr

def staged(core,party=None):
    host,state,game = core
    raw = host.ir.model_dump(mode='json')
    row = action('strike.cabinet',[],where='room',confirmation={'text_id':'message'})
    row['resolution'] = dict(kind='hero_operation',operation=dict(op='damage_authored_object',
        object='object.cabinet',hero='selected_living_hero'),success={},failure={})
    raw['actions'].append(row)
    ir = c.Candidate.model_validate(raw)
    program = compose([Package.of(ir,catalog())])
    # Actual static typed Program; no District admission is claimed before the
    # Root-owned new pending-operation dispatch exists.
    state = deepcopy(state)
    if party is not None:state.party = deepcopy(party)
    state.mode,state.active_encounter = 'explore',None
    record = state.party.records['cleric']
    pack = next(stack.id for stack in record.carried if stack.id in PACK_LIGHTS)
    unpack(record,pack)
    record.equipped.weapon_sets[record.equipped.active_set].off_hand = 'lamp'
    record.light_state = dict(lit='lamp',fuel={'lamp':3})  # Declared owned diagnostic fuel.
    work = Work(state,deepcopy(game.rng),operation_transaction_id=str(uuid4()))
    frame = ObjectRoundFrame(location='room',width=15,height=15,
        party_positions={k:u.position.model_copy() for k,u in game.units.items() if k in state.party.units},
        objects={'object.cabinet':ObjectPlacement(position=Vec3(x=5,y=10,z=0),footprint_w=1,footprint_h=1)},
        scenery=[],blocked_cells=[])
    definition = next(a.resolution for a in program.actions if a.id=='strike.cabinet')
    intent = c.HeroOperationIntent(hero_id='fighter',attack=c.HeldWeapon(kind='held_weapon',attack_id=None))
    return program,work,ObjectActionRound.prepare(program,work,'strike.cabinet',definition,intent,frame,PreparedGame)


def test_staged_round_keeps_committed_work_and_finishes_one_real_fuel_time_tick(core):
    program,work,pending = staged(core)
    baseline = deepcopy(work)
    first = pending.step(program,AttackAction(unit_id='fighter',target_id='object.cabinet'))
    assert work.state == baseline.state and work.rng.getstate() == baseline.rng.getstate()
    assert not first.view().can_finish
    with pytest.raises(ValueError,match='settle_playback'):
        first.settled_work(program)
    final = first.step(program,SettleCombatAction())
    output,settlement,noise = final.settled_work(program)
    assert work.state == baseline.state and work.rng.getstate() == baseline.rng.getstate()
    assert output.state.elapsed_rounds == work.state.elapsed_rounds+1
    assert output.state.party.records['cleric'].light_state['fuel']['lamp'] == 2
    assert output.game is None and settlement.completed
    assert settlement.succeeded == (output.state.authored_objects['object.cabinet'].hp==0)
    assert noise == {'encounter.probe'}
    assert not output.state.containers['cabinet'].taken


@pytest.mark.parametrize('what',['second-before-ack','new-hero'])
def test_round_pending_and_fixed_hero_reject_without_changing_prior_state_or_rng(core,what):
    program,_,pending = staged(core)
    if what=='second-before-ack':
        pending = pending.step(program,AttackAction(unit_id='fighter',target_id='object.cabinet'))
        bad = AttackAction(unit_id='fighter',target_id='object.cabinet')
    else:bad = AttackAction(unit_id='cleric',target_id='object.cabinet')
    before,rng = deepcopy(pending.work.state),pending.work.rng.getstate()
    with pytest.raises(ValueError):pending.step(program,bad)
    assert pending.work.state == before and pending.work.rng.getstate() == rng


def test_real_confirmed_champion_keeps_second_strike_and_both_misses_settle_one_round(core,tmp_path):
    from adventure.district_level_gate import confirmed_party_level
    from test_bm26a_advancement import attained_four,level_five_action
    session = attained_four(tmp_path)
    for hero in ('fighter','sorcerer','cleric','rogue'):
        session.level_up(level_five_action(session,hero),expected_revision=session.state.revision)
    assert confirmed_party_level(session.state.party)
    program,work,pending = staged(core,session.state.party)
    pending.work.rng.seed(2)
    first = pending.step(program,AttackAction(unit_id='fighter',target_id='object.cabinet'))
    assert first.work.game._pending.outcome == 'miss'
    assert first.view().remaining_strikes == 1
    assert first.work.state.authored_objects['object.cabinet'].hp == 10
    first = first.step(program,SettleCombatAction())
    assert first.view().remaining_strikes == 1 and first.view().can_finish
    second = first.step(program,AttackAction(unit_id='fighter',target_id='object.cabinet'))
    assert second.work.game._pending.outcome == 'miss'
    second = second.step(program,SettleCombatAction())
    assert second.view().remaining_strikes == 0
    before,rng = deepcopy(second.work.state),second.work.rng.getstate()
    with pytest.raises(ValueError):second.step(program,AttackAction(unit_id='fighter',target_id='object.cabinet'))
    assert second.work.state == before and second.work.rng.getstate() == rng
    output,settled,noise = second.settled_work(program)
    assert output.state.elapsed_rounds == work.state.elapsed_rounds+1
    assert output.state.party.records['cleric'].light_state['fuel']['lamp'] == 2
    assert settled.succeeded is False and noise == {'encounter.probe'}
    assert not output.state.containers['cabinet'].taken
