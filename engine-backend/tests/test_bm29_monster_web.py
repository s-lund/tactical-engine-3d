"""Real native arenas/saves/HP consumers; synthetic diagnostics, not G3.

Giant Spider p351, Restrained/Breaking Objects, rules/SRD_CC_v5.2.pdf; NOTICE.
The test-scoped subclass installs the owned mixin on the unchanged real builder.
Shared kind/status/API/storage hooks are tested in the ignored review snapshot.
"""
from copy import deepcopy
from dataclasses import replace

import pytest

from adventure import botanical_arena
from adventure.botanical_state import MonsterWebState
from game import GameSession
from game_monster_web import MonsterWebMixin, MonsterWebObject, monster_web_bound
from models import Unit, Vec3
from srd.dice import Dice
from srd.monsters_v6 import GIANT_SPIDER
from srd.status import remove_status
from test_bm29a_arena import active


if issubclass(GameSession, MonsterWebMixin):
    PreparedGame = GameSession  # The reviewed shared seam is already installed.
else:
    class PreparedGame(MonsterWebMixin, GameSession):
        pass


@pytest.fixture
def arena(monkeypatch):
    monkeypatch.setattr(botanical_arena, 'GameSession', PreparedGame)
    host, state = active()
    game = botanical_arena.build_botanical_arena(host.program, state, host._work.rng,
        lambda key: host.texts[key].text)
    game.deployment_pending = False
    game._start_individual_turn(game.units['enemy'])
    game.bind_monster_web_state(host.program, state)
    game.rng.seed(1)  # Declared diagnostic save seed, not earned-player input.
    return host, state, game


def create(arena, target='fighter', *, actor='enemy'):
    _, state, game = arena
    game.active_unit_id = actor
    game.units[actor].action_available = True
    game.units[actor].feature_uses['block:monster_web'] = 1
    game.rng.seed(1)
    event = game.resolve_monster_web(actor, target)
    assert event is not None and event.save_success is False
    return next(key for key, row in reversed(state.monster_webs.items()) if row.target_hero == target)


def test_actual_save_creates_source_owned_object_and_no_attack_damage(arena):
    host, state, game = arena
    spider, target = game.units['enemy'], game.units['fighter']
    hp = target.hp
    event = game.resolve_monster_web(spider.id, target.id)
    assert event.resolved and event.attack_name == 'Web'
    assert (event.save_ability, event.save_dc, event.save_success) == ('DEX', 13, False)
    assert event.d20 is None and event.target_ac is None and event.damage == 0
    assert target.hp == hp and 'restrained' in target.conditions
    assert not spider.action_available and spider.feature_uses['block:monster_web'] == 0
    assert game._remaining_attack_strikes(spider) == 0 and not spider.concentrating_ability
    row = state.monster_webs['web.bmb.probe.1']
    assert (row.owner_actor, row.encounter, row.location, row.target_hero) == (
        'enemy', 'encounter.probe', 'room', 'fighter')
    assert row.hp == 5 and row.destroyed_round is None and row.created_round == state.elapsed_rounds
    assert [(c.x,c.y,c.height_feet) for c in row.contact_cells] == [
        (target.position.x,target.position.y,0)]
    obj = game.units['web.bmb.probe.1']
    assert isinstance(obj, MonsterWebObject) and isinstance(obj, Unit)
    assert obj.kind == 'monster_web' and obj.controller == 'scenery' and obj.creature_type == 'object'
    assert (obj.armor_class,obj.hp,obj.hp_max) == (10,5,5)
    assert obj.damage_vulnerabilities == ['fire'] and obj.damage_immunities == ['poison','psychic']
    assert not obj.object_burning and not obj.recoverable_gear
    assert host.program.encounters[0].combatants[0].creature.srd_ref == 'Giant Spider'


def test_success_spends_native_action_and_use_without_creating_object(arena):
    _, state, game = arena
    game.rng.seed(5)
    event = game.resolve_monster_web('enemy', 'fighter')
    assert event.save_success and state.monster_webs == {}
    assert game.units['enemy'].feature_uses['block:monster_web'] == 0
    assert not game.units['enemy'].action_available
    assert game.resolve_monster_web('enemy', 'fighter') is None


@pytest.mark.parametrize('change', ['invisible','far','wall','dead','immune','spent','wrong_turn','owner_outcome'])
def test_illegal_activation_spends_no_action_use_rng_or_state(arena, change):
    _, state, game = arena
    target, actor = game.units['fighter'], game.units['enemy']
    if change == 'invisible': target.conditions.append('invisible')
    if change == 'far': game.grid = replace(game.grid, width=40); target.position=Vec3(x=30,y=12)
    if change == 'wall':
        game.units['wall'] = Unit(id='wall',name='Wall',kind='huge_boulder',controller='scenery',
            position=Vec3(x=0,y=8),footprint_w=8,cover_degree='total')
        game.units['wall.other'] = Unit(id='wall.other',name='Wall',kind='huge_boulder',controller='scenery',
            position=Vec3(x=8,y=8),footprint_w=7,cover_degree='total')
    if change == 'dead': target.dead=True
    if change == 'immune': target.condition_immunities.append('restrained')
    if change == 'spent': actor.feature_uses['block:monster_web']=0
    if change == 'wrong_turn': game.active_unit_id='enemy.other'
    if change == 'owner_outcome': state.actor_outcomes[actor.id]='dead'
    before, units, rng = deepcopy(state), deepcopy(game.units), game.rng.getstate()
    assert game.resolve_monster_web('enemy','fighter') is None
    assert state == before and game.units == units and game.rng.getstate() == rng


def test_invalid_retained_sequence_is_refused_before_action_use_or_save(arena):
    _, state, game = arena
    key=create(arena)
    game._hurt(game.units[key],5,Dice(game.rng),damage_type='slashing')
    state.monster_webs['web.bmb.probe.01']=state.monster_webs.pop(key)
    game.units['enemy'].action_available=True
    game.units['enemy'].feature_uses['block:monster_web']=1
    before, units, rng = deepcopy(state),deepcopy(game.units),game.rng.getstate()
    with pytest.raises(ValueError,match='retained_sequence_invalid'):
        game.resolve_monster_web('enemy','fighter')
    assert state==before and game.units==units and game.rng.getstate()==rng


def test_planning_does_not_spend_and_queued_activation_revalidates_sight(arena):
    _, state, game = arena
    target = game.units['fighter']
    before, rng = deepcopy(state), game.rng.getstate()
    pending = game.plan_monster_web_action(game.units['enemy'], [target])
    assert pending.block_attack == 'monster_web' and not pending.resolved
    assert state == before and game.rng.getstate() == rng
    target.conditions.append('invisible')
    game._enqueue(pending)  # Real queue invokes the source resolver now.
    assert game._pending is None and state.monster_webs == {}
    assert game.units['enemy'].action_available and game.units['enemy'].feature_uses == {'block:monster_web':1}


def test_actual_full_footprint_contact_and_forced_refresh(arena):
    host, state, game = arena
    target = game.units['fighter']
    target.footprint_w=target.footprint_h=2
    target.position=Vec3(x=6,y=10)
    key=create(arena)
    assert len(state.monster_webs[key].contact_cells) == 4
    target.position=Vec3(x=7,y=10)  # Diagnostic genuine forced-movement endpoint.
    game.refresh_monster_web_contacts()
    assert [(c.x,c.y) for c in state.monster_webs[key].contact_cells] == [(7,10),(7,11),(8,10),(8,11)]
    assert game.units[key].position == target.position
    assert game.units[key].footprint_w == game.units[key].footprint_h == 2
    with pytest.raises(ValueError,match='actual_contact'):
        target.position=Vec3(x=8,y=10)
        game.bind_monster_web_state(host.program,state)


@pytest.mark.parametrize('mode', ['height','flight','gallery'])
def test_runtime_consumer_refuses_corrupt_geometry_or_ground_height(arena, mode):
    host, state, game = arena
    if mode == 'height': game.grid=replace(game.grid,heights=((6,12,10),))
    if mode == 'flight': game.units['fighter'].flight_altitude_feet=10
    if mode == 'gallery':
        _, gallery_state=active(gallery=True)
        game.grid=replace(game.grid,heights=tuple((c.x,c.y,c.height_feet)
            for c in host.program.encounters[0].geometry.surfaces)+((3,1,10),))
        assert gallery_state.location == 'room'
    before, rng = deepcopy(state),game.rng.getstate()
    expected = ('ground_sentinel' if mode == 'flight' else 'grid_geometry_mismatch')
    with pytest.raises(ValueError,match=expected):
        game.resolve_monster_web('enemy','fighter')
    assert state == before and game.rng.getstate() == rng


@pytest.mark.parametrize('kind,amount,remaining', [('piercing',2,3),('poison',10,5),('psychic',10,5),('fire',2,1)])
def test_real_damage_hook_uses_one_authoritative_hp_and_printed_defenses(arena,kind,amount,remaining):
    _, state, game = arena
    key=create(arena)
    obj=game.units[key]
    dealt=game._hurt(obj,amount,Dice(game.rng),damage_type=kind,source=game.units['fighter'])
    assert dealt == 5-remaining
    assert state.monster_webs[key].hp == obj.hp == remaining
    assert 'restrained' in game.units['fighter'].conditions and not obj.object_burning
    obj.hp -= 1
    with pytest.raises(ValueError,match='stale_damage_projection'):
        game._hurt(obj,1,Dice(game.rng),damage_type='fire')


def test_destroy_only_one_source_retains_other_native_and_spell_restraints(arena):
    _, state, game = arena
    first=create(arena)
    second=create(arena,actor='enemy.other')
    target=game.units['fighter']
    target.status_sources.append(dict(spell='entangle',source='other.caster',side='ai',
        conditions=['restrained'],rounds=10,dc=13,concentration=True))
    game._hurt(game.units[first],3,Dice(game.rng),damage_type='fire')
    assert state.monster_webs[first].hp == 0 and state.monster_webs[first].destroyed_round is not None
    assert state.monster_webs[second].hp == 5
    assert {e['source'] for e in target.status_sources} == {second,'other.caster'}
    assert 'restrained' in target.conditions
    game._hurt(game.units[second],5,Dice(game.rng),damage_type='slashing')
    assert 'restrained' in target.conditions
    remove_status(target,spell='entangle',source='other.caster')
    assert 'restrained' not in target.conditions
    third=create(arena)
    assert third.endswith('.3') and set(state.monster_webs) == {first,second,third}


def test_owner_death_does_not_destroy_object_and_aftermath_keeps_exact_origins(arena):
    _, state, game = arena
    key=create(arena)
    game.units['enemy'].dead=True
    game.units['enemy'].hp=0
    game.capture_monster_web_aftermath()
    assert state.monster_webs[key].hp == 5 and monster_web_bound(state)
    assert set(state.web_aftermath_positions) == set(state.party.units)
    assert state.web_aftermath_positions['fighter'].x == game.units['fighter'].position.x
    assert state.web_aftermath_positions['fighter'].y == game.units['fighter'].position.y
    game.units['fighter'].position=Vec3(x=6,y=11)
    game.refresh_monster_web_contacts()
    assert state.web_aftermath_positions['fighter'].y==11
    assert [(c.x,c.y) for c in state.monster_webs[key].contact_cells]==[(6,11)]
    state.party.units['fighter'].dead=True
    assert monster_web_bound(state) and not monster_web_bound(state,living_only=True)


def test_same_id_contact_awareness_never_grants_native_web_sight(arena):
    _, state, game = arena
    key=create(arena)
    spider=game.units['enemy']
    assert game.monster_web_awareness(spider) == set()  # Owning/firing is not contact.
    spider.position=game.units['fighter'].position.model_copy()
    assert game.monster_web_awareness(spider) == {'fighter'}
    game.units['fighter'].conditions.append('invisible')
    spider.action_available=True
    spider.feature_uses['block:monster_web']=1
    assert game.resolve_monster_web('enemy','fighter') is None
    assert len(game.registered_monster_webs()) == 1 and game.registered_monster_webs()[0].id == key


def test_typed_record_json_roundtrip_retains_damage_tombstone_and_sources(arena):
    _, state, game = arena
    key=create(arena)
    game._hurt(game.units[key],1,Dice(game.rng),damage_type='piercing')
    row=MonsterWebState.model_validate_json(state.monster_webs[key].model_dump_json())
    assert row == state.monster_webs[key] and row.hp == 4
    game._hurt(game.units[key],2,Dice(game.rng),damage_type='fire')
    row=MonsterWebState.model_validate_json(state.monster_webs[key].model_dump_json())
    assert row.hp == 0 and row.destroyed_round is not None
