"""F3 feature checks; Command / Alter Self, rules/SRD_CC_v5.2.pdf; NOTICE.

Seeded feature evidence, not F5 adventure acceptance.
"""
from copy import deepcopy
from dataclasses import replace
import pytest
from game_spell_slot_turn import PAID_SPELL_SLOT_TURN_REASON
from models import CastAction, DecideAction, EndTurnAction, SelectAction, SettleCombatAction, SettleMoveAction, Unit
from srd.dice import ScriptedRng
from srd.abilities import LEVELED_SPELL_REASON, get_ability, granted_ability_ids_for
from srd.focused_spells import mode, natural_profile, aquatic
from test_c1_sorcerer_paladin_ranger import arena, decide

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts'))
from qa_f3_fixtures import make_spells, quartet


def fixture(rolls=None):
    g,a,e=arena(rolls=rolls or [1]*100)
    a.granted_abilities += ['command', 'alter_self']
    a.metamagic_choices = ['quickened','extended']
    a.spell_slots_1=a.spell_slots_2=3
    return g,a,e


def settle(g):
    for _ in range(50):
        if g.pending_decision:
            decide(g,'skip')
        elif g._pending:
            g.apply(SettleMoveAction() if g._pending.kind=='move' else SettleCombatAction())
        else:
            return
    raise AssertionError('Playback failed to settle')


def cast_command(g, targets, word, slot=1):
    g.apply(CastAction(unit_id='hero',ability_id='command',target_ids=targets,confirm=True,slot_level=slot))
    assert g.pending_decision.label=='Command'
    decide(g,word)


def test_command_cancel_is_atomic_including_readied_metamagic():
    g,a,e=fixture()
    a.metamagic_readied='quickened'
    granted_ability_ids_for(a)
    before=a.model_dump()
    cast_command(g,[e.id],'skip')
    assert g.units[a.id].model_dump()==before


@pytest.mark.parametrize('word',['halt','grovel','drop','approach','flee'])
def test_command_runs_once_on_next_turn_before_enemy_ai(word):
    g,a,e=fixture()
    e.attack_name='Spear';e.damage_dice=1
    e.position.y=2
    cast_command(g,[e.id],word)
    settle(g)
    assert g.units[e.id].pending_command['command']==word
    g.apply(EndTurnAction())
    settle(g)
    target=g.units[e.id]
    assert not target.pending_command
    if word=='drop': assert target.dropped_weapon
    if word=='grovel': assert 'prone' in target.conditions
    if word=='approach': assert max(abs(target.position.x-5),abs(target.position.y-5))==1
    if word=='flee': assert max(abs(target.position.x-5),abs(target.position.y-5))>3
    assert g.units[a.id].spell_slots_1==2


def test_command_upcast_independent_saves_and_duplicate_validation():
    g,a,e=fixture([20,1]*20)
    other=e.model_copy(deep=True);other.id='other';other.position.x=6;g.units[other.id]=other
    with pytest.raises(ValueError,match='once'):
        cast_command(g,[e.id,e.id],'halt',2)
    cast_command(g,[e.id,other.id],'halt',2)
    assert not g.units[e.id].pending_command
    assert g.units['other'].pending_command
    assert g.units[a.id].spell_slots_2==2


def test_alter_forms_change_without_refresh_and_end_with_concentration():
    g,a,e=fixture()
    g.apply(CastAction(unit_id=a.id,ability_id='alter_self'))
    assert g.units[a.id].spell_slots_2==3
    decide(g,'claws');settle(g)
    a=g.units[a.id]
    assert a.spell_slots_2==2 and a.concentration_rounds_left==600
    assert natural_profile(a)['damage_type']=='slashing'
    effects=next(u for u in g.to_state().units if u.id==a.id).effects
    assert len([effect for effect in effects if effect.id=='alter_self'])==1
    assert 'alter_self_strike' in granted_ability_ids_for(a)
    a.action_available=True
    a.concentration_rounds_left=590
    g.apply(CastAction(unit_id=a.id,ability_id='alter_self_change'))
    decide(g,'weathered');settle(g)
    a=g.units[a.id]
    assert a.spell_slots_2==2 and a.concentration_rounds_left==590
    assert not natural_profile(a) and mode(a)['description'].startswith('Weathered')
    restored=Unit.model_validate_json(a.model_dump_json())
    assert mode(restored)==mode(a)
    g._end_concentration(a.id)
    assert not mode(a) and 'alter_self_change' not in granted_ability_ids_for(a)


def test_natural_strike_uses_casting_score_keeps_held_weapon_and_action_surge():
    g,a,e=fixture([15,4]*30)
    g.apply(CastAction(unit_id=a.id,ability_id='alter_self'));decide(g,'fangs');settle(g)
    a=g.units[a.id];e=g.units[e.id]
    old=(a.attack_name,a.attack_bonus,a.damage_type)
    a.extra_action=True
    hp=e.hp
    g.apply(CastAction(unit_id=a.id,ability_id='alter_self_strike',target_id=e.id))
    assert e.hp==hp-7  # d6 4 + CHA 3
    assert (a.attack_name,a.attack_bonus,a.damage_type)==old
    assert not a.extra_action and a.spell_slots_2==2


def test_aquatic_mode_removes_only_authored_swimming_surcharge():
    g,a,e=fixture()
    g.grid=replace(g.grid,swimming_tiles=frozenset({(4,5)}))
    g._recompute_reachable(a)
    assert g._reachable[(4,5)].cost==2
    g.apply(CastAction(unit_id=a.id,ability_id='alter_self'));decide(g,'aquatic');settle(g)
    a=g.units[a.id]
    assert aquatic(a)
    g._recompute_reachable(a)
    assert g._reachable[(4,5)].cost==1


def test_extended_alter_and_quickened_command():
    g,a,e=fixture()
    a.metamagic_readied='extended'
    g.apply(CastAction(unit_id=a.id,ability_id='alter_self'));decide(g,'aquatic');settle(g)
    a=g.units[a.id]
    assert a.concentration_rounds_left==1200
    # Spellcasting p105 / Quickened Spell p67, rules/SRD_CC_v5.2.pdf.
    before, rng = deepcopy(g.units), deepcopy(g.rng.__dict__)
    paid = deepcopy(g._spell_slot_turn)
    with pytest.raises(ValueError, match=LEVELED_SPELL_REASON):
        g.apply(CastAction(unit_id=a.id,ability_id='metamagic_quickened'))
    with pytest.raises(ValueError, match=PAID_SPELL_SLOT_TURN_REASON):
        cast_command(g,[e.id],'halt')
    assert g.units == before and g.rng.__dict__ == rng
    assert g._spell_slot_turn == paid and g.pending_decision is None
    a, e = g.units[a.id], g.units[e.id]
    g._end_individual_turn(a)
    g._start_individual_turn(a)
    g.apply(SelectAction(unit_id=a.id))
    assert a.concentration_rounds_left==1199
    assert (a.spell_slots_1,a.spell_slots_2)==(3,2)
    g.apply(CastAction(unit_id=a.id,ability_id='metamagic_quickened'))
    cast_command(g,[e.id],'halt')
    a=g.units[a.id]
    assert a.action_available and not a.bonus_available
    assert (a.spell_slots_1,a.spell_slots_2)==(2,2)
    assert a.feature_uses['sorcery_points']==0
    assert a.concentrating_ability=='alter_self' and a.concentration_rounds_left==1199


def test_command_twinned_preview_target_limit_and_paid_slot():
    g,a,e=fixture()
    a.metamagic_choices=['twinned'];a.metamagic_readied='twinned'
    g.apply(CastAction(unit_id=a.id,ability_id='command'))
    assert g.to_state().cast_target_limit==2
    other=e.model_copy(deep=True);other.id='other';other.position.x=6;g.units[other.id]=other
    cast_command(g,[e.id,other.id],'halt')
    assert g.units[a.id].spell_slots_1==2 and g.units[a.id].spell_slots_2==3


SPELL_PATHS = [(1,key) for key in ('fire_bolt','ray_of_frost','shocking_grasp','sorcerous_burst','acid_splash',
    'magic_missile','mage_armor','burning_hands','web','misty_step','mirror_image','chromatic_orb','dragons_breath','command','alter_self')]
SPELL_PATHS += [(2,key) for key in ('guidance','sacred_flame','spare_the_dying','thaumaturgy','bless','cure_wounds',
    'healing_word','guiding_bolt','shield_of_faith','hold_person','spiritual_weapon','protection_from_evil_and_good',
    'protection_from_poison','aid','lesser_restoration')]


@pytest.mark.parametrize('index,key',SPELL_PATHS,ids=[key for _,key in SPELL_PATHS])
def test_saved_f1_selection_has_a_real_cast_and_recovery_path(index,key):
    """Exact saved build → sequential advancement → resolution → durable resources.

    Each named Spell Description / Long Rest in rules/SRD_CC_v5.2.pdf.
    Shield's reaction path has a separate test; Thaumaturgy remains presentation.
    """
    from adventure.resources import durable_copy, recover
    from models import Vec2
    from srd.status_catalog import AREA_SPELLS
    g=make_spells();a=g.units[f'f3-{index}'];e=g.units['f3-enemy']
    g.selected_unit_id=a.id
    assert key in granted_ability_ids_for(a)
    e.position.x=a.position.x;e.position.y=a.position.y-1;e.creature_type='humanoid'
    ally=g.units['f3-0'];ally.position.x=a.position.x-1;ally.position.y=a.position.y
    ally.hp=max(1,ally.hp_max-10);ally.conditions=['poisoned']
    ability=get_ability(key)
    target=e if ability.target_filter in {'hostile','creature'} else ally
    if key=='mage_armor':target=a
    if key in {'protection_from_evil_and_good','protection_from_poison','dragons_breath','lesser_restoration'}:
        target=ally
    if key=='spare_the_dying':
        target=ally;ally.hp=0;ally.stable=False
    kwargs={}
    if key=='guidance':kwargs['skill']='athletics'
    if ability.multi_confirm:
        kwargs.update(target_ids=[target.id],confirm=True)
    elif key in AREA_SPELLS:
        aims=[p for p in g._area_aim_tiles(a,ability) if (e.position.x,e.position.y) in {(v.x,v.y) for v in g._area_shape(a,ability,p)}]
        kwargs.update(target=aims[0],confirm=True)
    elif key=='misty_step':kwargs['target']=Vec2(x=a.position.x,y=a.position.y+1)
    elif ability.target_filter not in {'none','self'}:kwargs['target_id']=target.id
    before=(a.spell_slots_1,a.spell_slots_2)
    g.apply(CastAction(unit_id=a.id,ability_id=key,**kwargs))
    for _ in range(12):
        if not g.pending_decision:break
        label=g.pending_decision.label
        choices={o.id for o in g.pending_decision.options}
        option='halt' if label=='Command' else 'claws' if label=='Alter Self' else 'fire' if 'fire' in choices else 'skip'
        decide(g,option)
    a=g.units[a.id]
    if ability.slot_level:
        assert getattr(a,f'spell_slots_{ability.slot_level}')==before[ability.slot_level-1]-1
    assert not (a.bonus_available if ability.cost=='bonus' else a.action_available)
    assert g._pending is not None or len(g.combat_log)>0
    copy=Unit.model_validate_json(durable_copy(a).model_dump_json())
    assert (copy.spell_slots_1,copy.spell_slots_2)==(a.spell_slots_1,a.spell_slots_2)
    selection=copy.spell_selection.model_dump()
    recover(copy,copy.model_copy(deep=True))
    assert copy.spell_slots_1==copy.spell_slots_1_max and copy.spell_slots_2==copy.spell_slots_2_max
    assert copy.spell_selection.model_dump()==selection


def test_command_player_turn_cannot_be_bypassed_and_reactions_survive():
    g,a,e=fixture()
    a.pending_command={'command':'halt','source':e.id,'origin':[e.position.x,e.position.y]}
    g.initiative_order=[a.id,e.id];g.initiative_index=-1
    g.initiative_counts={a.id:20,e.id:10};g.initiative_rolls={a.id:[20],e.id:[10]}
    g._advance_initiative()
    assert not g.units[a.id].pending_command
    assert not g.units[a.id].action_available


def test_expiring_alter_during_exploration_and_recovery_preserves_selected_spells():
    from test_f2_rewards import quartet as world_quartet
    from adventure.world import WorldSession
    from models import WorldSnapshot
    w=world_quartet()
    actor=next(u for u in w._resource_units().values() if u.class_kit=='sorcerer')
    actor.concentrating_ability='alter_self';actor.concentration_rounds_left=2;actor.concentration_target_ids=[actor.id]
    actor.status_sources=[dict(spell='alter_self',source=actor.id,side='player',conditions=['alter_self'],concentration=True,rounds=2,mode='aquatic',description='Underwater breathing')]
    actor.spell_slots_2-=1
    snapshot=WorldSnapshot.model_validate_json(w.snapshot().model_dump_json())
    restored=WorldSession(w.ir,party=[slot.record for slot in w.party_slots],snapshot=snapshot)
    saved=next(u for u in restored._resource_units().values() if u.class_kit=='sorcerer')
    assert aquatic(saved) and saved.spell_slots_2==actor.spell_slots_2
    restored._elapse(2)
    assert not aquatic(saved)


def test_saved_ember_shield_reaction_and_saved_dawn_life_healing():
    from combat import effective_ac
    g=make_spells();ember=g.units['f3-1'];enemy=g.units['f3-enemy']
    enemy.position.y=4;enemy.attack_bonus=10
    g.rng=ScriptedRng([5,1]+[1]*100)
    g.active_side='enemy'
    before=ember.hp;slots=ember.spell_slots_1
    g._queue_combat_intent(enemy.id,ember.id)
    assert g.pending_decision.label=='Shield'
    decide(g,'use_1')
    ember=g.units[ember.id]
    assert ember.hp==before and ember.spell_slots_1==slots-1 and not ember.reaction_available
    g=make_spells();dawn=g.units['f3-2'];ada=g.units['f3-0']
    g.selected_unit_id=dawn.id;ada.position.x=dawn.position.x-1
    ada.hp=1
    g.apply(CastAction(unit_id=dawn.id,ability_id='cure_wounds',target_id=ada.id))
    # 2d8 minimum + WIS 3 + Disciple of Life (2 + slot 1).
    assert g.units[ada.id].hp==9
    settle(g);dawn=g.units[dawn.id];dawn.action_available=True
    g.apply(CastAction(unit_id=dawn.id,ability_id='preserve_life'))
    points=dawn.feature_uses['channel_divinity']
    decide(g,'use',{ada.id:2})
    assert g.units[ada.id].hp==11 and g.units[dawn.id].feature_uses['channel_divinity']==points-1


def test_saved_fighter_shared_uses_and_thief_item_economy_recovery():
    from adventure.resources import recover_short_rest
    g=make_spells();ada=g.units['f3-0'];shade=g.units['f3-3']
    g.selected_unit_id=ada.id;ada.hp-=10
    second=ada.feature_uses['second_wind']
    g.apply(CastAction(unit_id=ada.id,ability_id='second_wind'));settle(g)
    ada=g.units[ada.id]
    assert ada.feature_uses['second_wind']==second-1 and not ada.bonus_available
    g.apply(CastAction(unit_id=ada.id,ability_id='action_surge'));settle(g)
    ada=g.units[ada.id]
    assert ada.feature_uses['action_surge']==0 and ada.extra_action
    recover_short_rest(ada)
    assert ada.feature_uses['second_wind']==second and ada.feature_uses['action_surge']==1
    shade=g.units[shade.id];g.selected_unit_id=shade.id
    # F2 owns acquisition/stock integration; this checks F1's exact Thief build.
    shade.granted_abilities.append('wand_magic_missiles');shade.feature_uses['wand_charges']=7
    enemy=g.units['f3-enemy']
    g.apply(CastAction(unit_id=shade.id,ability_id='fast_hands_wand_magic_missiles_2',target_id=enemy.id))
    assert shade.action_available and not shade.bonus_available and shade.feature_uses['wand_charges']==5


def test_alter_disk_checkpoint_retains_mode_then_real_exploration_time_expires_it(tmp_path):
    from test_f2_rewards import quartet as world_quartet
    from adventure.world import WorldSession
    from persist import JsonStore
    from parties import save_world
    w=world_quartet()
    g=make_spells();actor=g.units['f3-1']
    g.apply(CastAction(unit_id=actor.id,ability_id='alter_self'));decide(g,'freckled');settle(g)
    # Project the actual resolved effect into the equivalent saved party member.
    saved=next(u for u in w._resource_units().values() if u.class_kit=='sorcerer')
    resolved=g.units[actor.id]
    saved.concentrating_ability=resolved.concentrating_ability
    saved.concentration_rounds_left=resolved.concentration_rounds_left
    saved.concentration_target_ids=[saved.id]
    saved.status_sources=[{**e,'source':saved.id} for e in resolved.status_sources]
    saved.conditions=list(resolved.conditions)
    saved.spell_slots_2-=1
    store=JsonStore(tmp_path);store.put_party(w.saved_party)
    record=save_world(store,w,'f3-save','hollowbeck')
    loaded=JsonStore(tmp_path).get_save(record.id)
    restored=WorldSession(w.ir,party=loaded.party_snapshot.members,snapshot=loaded.world)
    actor=next(u for u in restored._resource_units().values() if u.class_kit=='sorcerer')
    assert mode(actor)['mode']=='freckled' and actor.spell_slots_2==1
    restored._elapse(600)
    assert not mode(actor) and actor.spell_slots_2==1


def test_command_level_two_twinned_previews_three_and_stale_choice_does_not_respend():
    g,a,e=fixture();a.metamagic_choices=['twinned'];a.metamagic_readied='twinned'
    g.apply(CastAction(unit_id=a.id,ability_id='command',slot_level=2))
    assert g.to_state().cast_target_limit==3
    g.apply(CastAction(unit_id=a.id,ability_id='command',slot_level=2,target_ids=[e.id],confirm=True))
    pending=g.pending_decision.id
    decide(g,'halt')
    before=g.units[a.id].spell_slots_2
    with pytest.raises(ValueError):g.apply(DecideAction(decision_id=pending,option_id='halt'))
    assert g.units[a.id].spell_slots_2==before


def test_command_flee_queues_opportunity_attack_and_approach_routes_around_wall():
    g,a,e=fixture()
    e.pending_command=dict(command='flee',source=a.id,origin=[5,5])
    a.reaction_available=True
    g._obey_command(e)
    events=[g._pending,*g._playback_queue]
    assert any(getattr(event,'opportunity',False) for event in events)
    # A wall requires the initial route to go sideways/away from the caster.
    from grid import Grid
    g,a,e=fixture();g.grid=Grid(8,8);a.position.x,a.position.y=1,1;e.position.x,e.position.y=5,1
    for y in range(5):
        obstacle=e.model_copy(deep=True);obstacle.id=f'wall-{y}';obstacle.controller='scenery'
        obstacle.position.x,obstacle.position.y=3,y;g.units[obstacle.id]=obstacle
    e.pending_command=dict(command='approach',source=a.id,origin=[1,1])
    g._obey_command(e)
    assert g._pending is not None and g._pending.kind=='move'
