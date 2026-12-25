"""Shield / Spell Descriptions, rules/SRD_CC_v5.2.pdf; see NOTICE."""
import pytest
from tests.test_c2_spells import battle
from models import DecideAction, EndTurnAction, SettleCombatAction
from srd.abilities import get_ability
from srd.dice import ScriptedRng
from combat import effective_ac


def encounter(rolls):
    game, mage, enemy = battle(rolls)
    mage.granted_abilities.append('shield')
    mage.hp = mage.hp_max = 100
    mage.armor_class = 13
    game.active_side = 'enemy'
    return game, mage, enemy


def decide(game, option):
    return game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=option))


@pytest.mark.parametrize('option,damage', [('skip',True),('use_1',False),('use_2',False)])
def test_weapon_shield_preserves_roll_and_only_use_spends(option, damage):
    game, mage, enemy = encounter([10]+[2]*80)
    old_ac=effective_ac(mage)
    game._queue_combat_intent(enemy.id,mage.id)
    assert game.pending_decision.label=='Shield' and mage.hp==100
    pending=game.pending_decision.id
    remaining=list(game.rng._rolls)
    with pytest.raises(ValueError):
        game.apply(EndTurnAction())
    decide(game,option)
    assert (mage.hp<100)==damage
    assert mage.reaction_available==(option=='skip')
    assert mage.spell_slots_1==10-(option=='use_1')
    assert mage.spell_slots_2==10-(option=='use_2')
    assert game.rng._rolls==remaining  # No reroll or damage roll on resumption.
    assert game._pending.d20==10
    assert effective_ac(mage)==old_ac+(0 if option=='skip' else 5)
    with pytest.raises(ValueError):
        game.apply(DecideAction(decision_id=pending,option_id=option))
    game._status_tick('ai',unit_id=enemy.id)
    assert effective_ac(mage)==old_ac+(0 if option=='skip' else 5)
    game._status_tick('player',unit_id=mage.id)
    assert effective_ac(mage)==old_ac


def test_critical_still_hits_after_shield():
    game,mage,enemy=encounter([20]+[2]*80)
    game._queue_combat_intent(enemy.id,mage.id)
    assert 'critical' in game.pending_decision.detail
    decide(game,'use_1')
    assert mage.hp<100 and game._pending.critical and game._pending.outcome=='hit'


@pytest.mark.parametrize('spell', ['ray_of_frost','sorcerous_burst','acid_arrow','spiritual_weapon','scorching_ray'])
def test_spell_attack_consumers_resume_after_reaction(spell):
    game,mage,enemy=encounter([10]+[2]*200)
    enemy.class_kit='wizard'
    enemy.spellcasting_ability='intelligence'
    enemy.position.y=3
    enemy.intelligence=enemy.wisdom=enemy.charisma=16
    enemy.spell_slots_1=enemy.spell_slots_2=10
    # First attack is 10+5 vs13. Shield raises AC to18. Acid Arrow's miss
    # still deals its specified half damage; other consumers miss cleanly.
    game._resolve_ability(enemy,get_ability(spell),[mage])
    assert game.pending_decision and mage.hp==100
    decide(game,'use_1')
    assert mage.hp<100 if spell=='acid_arrow' else mage.hp==100
    assert game.pending_decision is None
    assert mage.spell_slots_1==9


def test_magic_missile_offers_each_recipient_and_blocks_every_dart():
    game,mage,enemy=encounter([2]*100)
    second=mage.model_copy(deep=True,update={'id':'second','name':'Second'})
    game.units[second.id]=second
    enemy.magic_missile_split=True
    enemy.spell_slots_1=10
    game._resolve_magic_missile(enemy,get_ability('magic_missile'),[mage,second])
    assert mage.hp==second.hp==100
    decide(game,'use_1')
    assert game.pending_decision.unit_id==second.id and mage.hp==100
    decide(game,'skip')
    assert mage.hp==100 and second.hp<100
    assert enemy.spell_slots_1==9 and mage.spell_slots_1==9


def test_shield_not_offered_without_reaction_or_slots():
    for mode in ('reaction','slots','own_turn_spell'):
        game,mage,enemy=encounter([10]+[2]*50)
        if mode=='reaction': mage.reaction_available=False
        elif mode=='slots': mage.spell_slots_1=mage.spell_slots_2=0
        else:
            game.active_side='player'
            mage.leveled_spell_this_turn=True
        game._resolve_spell_attack(enemy,get_ability('fire_bolt'),mage,
            damage_dice=1,damage_die=10,damage_type='fire',damage_modifier=0,spend=False)
        assert game.pending_decision is None


def test_pending_shield_context_survives_transactional_world_copy():
    from copy import deepcopy
    game,mage,enemy=encounter([10]+[2]*50)
    game._queue_combat_intent(enemy.id,mage.id)
    restored=deepcopy(game)
    decide(restored,'use_1')
    assert restored.units[mage.id].spell_slots_1==9
    assert restored.units[mage.id].hp==100
    assert game.units[mage.id].spell_slots_1==10
    assert game.pending_decision is not None
    decide(game,'skip')
    assert mage.hp<100 and restored.units[mage.id].hp==100


def test_individual_enemy_turn_waits_for_shield_then_resumes():
    game,mage,enemy=encounter([10]+[2]*50)
    game.initiative_order=[mage.id,enemy.id]
    game.initiative_counts={mage.id:20,enemy.id:10}
    game.initiative_rolls={mage.id:[20],enemy.id:[10]}
    game.initiative_index=0
    game.active_unit_id=mage.id
    game.active_side='player'
    game.round_number=1
    game.apply(EndTurnAction())
    assert game.pending_decision and game.active_unit_id==enemy.id
    assert mage.hp==100 and game.round_number==1
    decide(game,'use_1')
    assert game._pending and game._pending.outcome=='miss'
    game.apply(SettleCombatAction())
    assert game.active_unit_id==mage.id and game.round_number==2
    assert mage.hp==100 and 'shield' not in mage.conditions
