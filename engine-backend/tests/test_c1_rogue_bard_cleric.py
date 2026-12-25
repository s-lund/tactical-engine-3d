"""Classes → Rogue / Thief, Bard / Lore, Cleric / Life, SRD_CC_v5.2.pdf; NOTICE."""
import pytest
from models import CastAction, DecideAction, CharacterDraft, SelectAction
from srd.character import finalize_character, unit_from_character
from srd.abilities import enablement, get_ability, granted_ability_ids_for
from adventure.resources import advance_level, recover_short_rest
from adventure.level_choices import choices_for, apply_level_choices
from srd.authored_interactions import TacticalInteraction
from test_status_spells import battle


def decide(game, option='use', allocations=None):
    return game.apply(DecideAction(decision_id=game.to_state().pending_decision.id,
        option_id=option, allocations=allocations or {}))


def life():
    game, caster, target = battle()
    caster.class_kit, caster.class_level, caster.subclass = 'cleric', 3, 'life_domain'
    caster.feature_uses['channel_divinity'] = 2
    caster.granted_abilities.append('turn_undead')
    caster.hp, caster.hp_max = 1, 21
    target.hp, target.hp_max = 2, 21
    return game, caster, target


def test_preserve_life_includes_hostile_and_self_caps_odd_hp_and_spends_once():
    game, caster, target = life()
    state = game.apply(CastAction(unit_id=caster.id, ability_id='preserve_life'))
    assert {a.unit_id:a.maximum for a in state.pending_decision.allocations} == {caster.id:9, target.id:8}
    assert caster.action_available and caster.feature_uses['channel_divinity'] == 2
    pending = state.pending_decision.id
    decide(game, allocations={caster.id:9, target.id:6})
    assert (caster.hp, target.hp) == (10,8)
    assert not caster.action_available and caster.feature_uses['channel_divinity'] == 1
    with pytest.raises(ValueError):
        game.apply(DecideAction(decision_id=pending, option_id='use', allocations={caster.id:1}))


@pytest.mark.parametrize('amounts', [{}, {'mage':10}, {'mage':9,'enemy':8}, {'unknown':1}, {'mage':-1}])
def test_preserve_life_invalid_allocations_are_atomic(amounts):
    game,caster,target=life()
    game.apply(CastAction(unit_id=caster.id, ability_id='preserve_life'))
    before=game.to_state().model_dump()
    with pytest.raises(ValueError):
        decide(game, allocations=amounts)
    assert game.to_state().model_dump() == before


def test_preserve_life_skip_and_blocked_healing_spend_nothing():
    game,caster,target=life()
    game.apply(CastAction(unit_id=caster.id, ability_id='preserve_life'))
    decide(game, 'skip')
    assert caster.action_available and caster.feature_uses['channel_divinity']==2
    caster.conditions.append('healing_blocked'); target.dead=True
    assert not enablement(caster,get_ability('preserve_life'),game.units.values())[0]


def test_steady_aim_separates_consumption_from_speed_lock_and_preserves_sneak():
    from combat import resolve_unit_attack
    from srd.dice import Dice, ScriptedRng
    from srd.mastery import effective_speed
    game,caster,target=battle()
    caster.class_kit,caster.class_level,caster.subclass='rogue',3,'thief'
    game.apply(CastAction(unit_id=caster.id,ability_id='steady_aim'))
    assert caster.steady_aim and not caster.bonus_available and effective_speed(caster)==0
    result=resolve_unit_attack(caster,target,Dice(ScriptedRng([12,18,1,1])),game.units.values(),attack_kind='melee')
    assert result.advantage and not caster.steady_aim and effective_speed(caster)==0
    game._end_individual_turn(caster)
    assert not caster.aim_speed_locked
    caster.moved_this_turn=True;caster.bonus_available=True
    assert not enablement(caster,get_ability('steady_aim'),game.units.values())[0]


def test_thief_climb_and_jump_benefits_do_not_change_other_classes():
    from grid import Grid
    from dataclasses import replace
    from srd.c1_support import jump_distance
    game,caster,_=battle()
    caster.class_kit,caster.class_level,caster.subclass='rogue',3,'thief'
    caster.strength,caster.dexterity=8,18
    assert jump_distance(caster)==18 and jump_distance(caster,running=False)==9
    grid=Grid(3,3,heights=((1,1,5),))
    assert grid.climb_cost((1,0),(1,1))==2
    assert replace(grid,climb_speed=True).climb_cost((1,0),(1,1))==1
    caster.subclass=''
    assert jump_distance(caster)==8


def test_lore_choices_are_durable_nonblocking_and_do_not_replace_expertise():
    record=finalize_character(CharacterDraft(name='Lore',class_id='bard',species_id='human',background_id='sage'))
    unit=unit_from_character(record,(0,0),'N'); advance_level(unit,3)
    unit.feature_uses['bardic']=0; old=list(unit.expertise_skills)
    choice=next(c for c in choices_for(unit,3) if c.id=='lore_skills')
    assert choice.optional
    apply_level_choices(unit,3,{'lore_skills':choice.recommended})
    assert unit.expertise_skills==old and set(choice.recommended)<=set(unit.skills)
    assert unit.feature_uses['bardic']==0 and not any(c.id=='lore_skills' for c in choices_for(unit,3))
    record.lore_skills=list(unit.lore_skills); record.skills=list(unit.skills); record.class_level=3
    assert unit_from_character(record,(0,0),'N').lore_skills==unit.lore_skills


def test_rogue_gets_cant_and_additional_rare_language_choice():
    record=finalize_character(CharacterDraft(name='Thief',class_id='rogue',species_id='human',background_id='sage'))
    unit=unit_from_character(record,(0,0),'N')
    assert 'thieves_cant' in unit.languages
    assert 'thieves_tools' in record.tools and 'thieves_tools' in unit.tools
    legacy=record.model_copy(deep=True,update={'tools':[]})
    assert 'thieves_tools' in unit_from_character(legacy,(0,0),'N').tools
    choice=next(c for c in choices_for(unit,1) if c.id=='rogue_language')
    assert 'abyssal' in choice.options
    apply_level_choices(unit,1,{'rogue_language':['abyssal']})
    assert unit.rogue_language=='abyssal' and 'abyssal' in unit.languages


@pytest.mark.parametrize('cost',['action','bonus'])
def test_fast_hands_pocket_is_explicit_and_does_not_remove_equipment(cost):
    game,caster,target=battle([20])
    caster.class_kit,caster.class_level,caster.subclass='rogue',3,'thief'
    target.recoverable_gear=['leather','shortsword']
    game.tactical_interactions=[TacticalInteraction(id='pouch',label='Lift pouch',kind='pocket',
        x=7,y=6,target_unit_id=target.id,dc=12,items=['rations'],success_text='Pouch recovered.')]
    game.apply(CastAction(unit_id=caster.id,ability_id='authored_interaction'))
    decide(game,'pouch:'+cost)
    assert game.interaction_loot=={'pouch':['rations']}
    assert target.recoverable_gear==['leather','shortsword']
    assert caster.action_available == (cost=='bonus')
    assert caster.bonus_available == (cost=='action')
    assert not game._interaction_options(caster)


def test_fast_hands_item_access_is_thief_only_and_leaves_original_action_choice():
    game,caster,_=battle()
    caster.class_kit,caster.class_level,caster.subclass='rogue',3,'thief'
    caster.granted_abilities=['wand_magic_missiles'];caster.feature_uses['wand_charges']=3
    keys=granted_ability_ids_for(caster)
    assert 'wand_magic_missiles' in keys and 'fast_hands_wand_magic_missiles' in keys
    assert get_ability('fast_hands_wand_magic_missiles').cost=='bonus'
    caster.class_level=2
    assert 'fast_hands_wand_magic_missiles' not in granted_ability_ids_for(caster)


def test_bardic_inspiration_attack_use_is_optional_and_skip_keeps_die():
    game,caster,target=battle([5,6,4])
    caster.conditions=['bardic_inspiration'];caster.timed_conditions={'bardic_inspiration':600}
    target.armor_class=12
    state=game.apply(CastAction(unit_id=caster.id,ability_id='fire_bolt',target_id=target.id))
    assert state.pending_decision.label=='Bardic Inspiration'
    assert game.units[target.id].hp==100
    decide(game,'skip')
    assert 'bardic_inspiration' in game.units[caster.id].conditions
    assert game.units[target.id].hp==100


def test_bardic_failed_save_pauses_and_spends_recipient_die_only():
    game,caster,target=battle([1,6,1])
    target.controller='player';target.conditions=['bardic_inspiration']
    caster.class_kit='wizard';caster.granted_abilities=['blindness_deafness']
    state=game.apply(CastAction(unit_id=caster.id,ability_id='blindness_deafness',target_id=target.id,condition='blinded'))
    assert state.pending_decision.label=='Bardic Inspiration'
    decide(game)
    assert 'bardic_inspiration' not in game.units[target.id].conditions


def test_cutting_words_attack_then_damage_offers_use_skip_without_double_spend():
    game,caster,target=battle([15,15,6,3])
    caster.class_kit,caster.class_level,caster.subclass='bard',3,'college_of_lore'
    caster.feature_uses['bardic']=2
    state=game.apply(CastAction(unit_id=caster.id,ability_id='fire_bolt',target_id=target.id))
    assert state.pending_decision.label=='Cutting Words'
    decide(game,'skip')
    assert game.to_state().pending_decision.label=='Cutting Words'
    decide(game)
    bard=game.units[caster.id]
    assert bard.feature_uses['bardic']==1 and not bard.reaction_available
    recover_short_rest(bard)
    assert bard.feature_uses['bardic']==1


def test_cutting_words_reduces_one_shared_area_roll_before_save_halving():
    from models import Vec2, Vec3
    game,caster,target=battle([6,6,6,3,20,1])
    caster.class_kit,caster.class_level,caster.subclass='bard',3,'college_of_lore'
    caster.feature_uses['bardic']=2
    other=target.model_copy(deep=True,update={'id':'other','position':Vec3(x=8,y=5)})
    game.units[other.id]=other
    state=game.apply(CastAction(unit_id=caster.id,ability_id='burning_hands',target=Vec2(x=7,y=5),confirm=True))
    assert state.pending_decision.label=='Cutting Words'
    assert all(game.units[key].hp==100 for key in ('enemy','other'))
    decide(game)
    # One 18-point roll minus 3; one save succeeds, the other fails.
    assert (game.units['enemy'].hp,game.units['other'].hp)==(93,85)
    assert game.units[caster.id].feature_uses['bardic']==1


def test_inspiration_can_convert_attack_and_never_turns_natural_one_into_hit():
    for face,expected_damage in ((8,4),(1,0)):
        game,caster,target=battle([face,6,4])
        caster.conditions=['bardic_inspiration'];target.armor_class=15
        target.position.y=4
        state=game.apply(CastAction(unit_id=caster.id,ability_id='fire_bolt',target_id=target.id))
        assert state.pending_decision.label=='Bardic Inspiration'
        decide(game)
        assert game.units[target.id].hp==100-expected_damage
        assert 'bardic_inspiration' not in game.units[caster.id].conditions


def test_tool_and_skill_proficiency_grants_advantage_without_double_pb():
    game,caster,_=battle([1,15])
    caster.class_kit,caster.class_level,caster.subclass='rogue',3,'thief'
    caster.interaction_tools=True;caster.tools=['thieves_tools'];caster.skills=['sleight_of_hand']
    caster.dexterity=10;caster.expertise_skills=[]
    game.tactical_interactions=[TacticalInteraction(id='lock',label='Lock',kind='lock',
        x=7,y=7,dc=18,items=['rope'],success_text='Open')]
    game.apply(CastAction(unit_id=caster.id,ability_id='authored_interaction'))
    decide(game,'lock:bonus')
    assert game.tactical_interactions[0].completed and not caster.bonus_available
    assert not game.interaction_loot  # max(1,15)+2=17, not +2 twice


@pytest.mark.parametrize('ending', ['duration','damage','source'])
def test_turn_undead_fear_immunity_does_not_block_incapacitation_and_ends(ending):
    from srd.dice import Dice
    game,caster,target=life()
    target.creature_type='undead';target.condition_immunities=['frightened']
    game.apply(CastAction(unit_id=caster.id,ability_id='turn_undead',target_ids=[target.id],confirm=True))
    assert 'frightened' not in target.conditions and 'incapacitated' in target.conditions
    assert target.frightened_of==caster.id
    if ending=='duration':
        for _ in range(10):
            game._tick_timed_conditions('ai',unit_id=target.id)
    elif ending=='damage':
        game._hurt(target,1,Dice(game.rng))
    else:
        caster.conditions.append('incapacitated');game.to_state()
    assert not target.frightened_of and 'incapacitated' not in target.conditions


def test_turn_undead_duplicate_selection_is_atomic():
    game,caster,target=life();target.creature_type='undead'
    with pytest.raises(ValueError,match='only once'):
        game.apply(CastAction(unit_id=caster.id,ability_id='turn_undead',target_ids=[target.id,target.id],confirm=True))
    assert caster.action_available and caster.feature_uses['channel_divinity']==2


def test_fast_hands_wand_spends_bonus_and_charge_not_action_or_slot():
    game,caster,target=battle([1]*20)
    caster.class_kit,caster.class_level,caster.subclass='rogue',3,'thief'
    caster.granted_abilities=['wand_magic_missiles'];caster.feature_uses['wand_charges']=3
    slots=caster.spell_slots_1
    game.apply(CastAction(unit_id=caster.id,ability_id='fast_hands_wand_magic_missiles',target_id=target.id))
    assert caster.action_available and not caster.bonus_available
    assert caster.feature_uses['wand_charges']==2 and caster.spell_slots_1==slots
    assert target.hp==94


def test_bard_inspiration_capacity_and_rest_recovery():
    from adventure.resources import recover
    game,caster,target=battle()
    caster.class_kit,caster.class_level,caster.subclass='bard',3,'college_of_lore'
    caster.charisma=16;caster.feature_uses={'bardic':1}
    recover_short_rest(caster)
    assert caster.feature_uses['bardic']==1
    recover(caster,caster)
    assert caster.feature_uses['bardic']==3


def test_combat_pocket_loot_survives_world_save_without_duplicating_salvage():
    from adventure.world import WorldSession
    from srd.dice import ScriptedRng
    from models import Vec3
    record=finalize_character(CharacterDraft(name='Thief',class_id='rogue',species_id='human',background_id='soldier'))
    world=WorldSession(party=[record])
    world.location_id='loc.undercroft'
    encounter=next(e for e in world.ir.encounters if e.id=='encounter.bandits')
    world._start_combat(encounter)
    game=world.game;game.deployment_pending=False;game.rng=ScriptedRng([20]*20)
    rogue=game.units[record.id];advance_level(rogue,3)
    rogue.position=Vec3(x=6,y=1);game.apply(SelectAction(unit_id=rogue.id))
    world.apply(CastAction(unit_id=rogue.id,ability_id='authored_interaction'))
    decide(world,'bandit_pouch:bonus')
    key='interaction.encounter.bandits.bandit_pouch'
    assert world.equipment_state['sources'][key]['items']=={'rations':1}
    bandit=game.units['bandit-1'];bandit.hp=0
    world._salvage([bandit],encounter.id)
    assert world.equipment_state['sources']['encounter.encounter.bandits']['items']=={'light_crossbow':1,'leather':1}
    world._source(key,'Again',['rations'])
    world.mode='explore'
    restored=WorldSession(ir=world.ir,party=[record],snapshot=world.snapshot())
    assert restored.equipment_state['sources'][key]['items']=={'rations':1}


def test_inspiration_interrupts_fast_hands_dialog_and_resumes_same_attempt():
    game,caster,target=battle([8,6])
    caster.class_kit,caster.class_level,caster.subclass='rogue',3,'thief'
    caster.dexterity=10;caster.skills=[];caster.conditions=['bardic_inspiration']
    game.tactical_interactions=[TacticalInteraction(id='pouch',label='Pouch',kind='pocket',
        x=7,y=6,target_unit_id=target.id,dc=12,items=['rations'],success_text='Recovered')]
    game.apply(CastAction(unit_id=caster.id,ability_id='authored_interaction'))
    decide(game,'pouch:bonus')
    assert game.pending_decision.label=='Bardic Inspiration'
    assert game.units[caster.id].bonus_available and not game.interaction_loot
    decide(game)
    assert game.pending_decision is None and not game.units[caster.id].bonus_available
    assert game.interaction_loot=={'pouch':['rations']}


def test_authored_standing_hop_uses_dexterity_and_committed_movement():
    from models import SettleMoveAction
    game,caster,target=battle();target.position.y=1
    caster.class_kit,caster.class_level,caster.subclass='rogue',3,'thief'
    caster.strength,caster.dexterity=8,16
    game.tactical_interactions=[TacticalInteraction(id='hop',label='Hop',kind='jump',
        x=7,y=7,jump_feet=5,destination=(8,7),success_text='Across')]
    caster.subclass=''
    assert not game._interaction_options(caster)
    caster.subclass='thief';before=caster.movement_remaining
    game.apply(CastAction(unit_id=caster.id,ability_id='authored_interaction'))
    decide(game,'hop:move')
    playback=game.to_state().playback
    game.apply(SettleMoveAction(playback_id=playback.id))
    assert (caster.position.x,caster.position.y)==(8,7)
    assert caster.movement_remaining==before-1 and caster.moved_this_turn
    assert caster.action_available and caster.bonus_available


def test_cutting_words_does_not_offer_fixed_unarmed_damage():
    from models import AttackAction
    game,caster,target=battle([15])
    caster.class_kit,caster.class_level,caster.subclass='bard',3,'college_of_lore'
    caster.feature_uses['bardic']=2
    caster.attack_name,caster.attack_kind='Unarmed Strike','melee'
    caster.damage_dice,caster.damage_die,caster.damage_modifier=0,1,3
    game.apply(AttackAction(unit_id=caster.id,target_id=target.id))
    assert game.pending_decision.label=='Cutting Words'
    decide(game,'skip')
    assert game.pending_decision is None
    assert game.units[caster.id].feature_uses['bardic']==2
