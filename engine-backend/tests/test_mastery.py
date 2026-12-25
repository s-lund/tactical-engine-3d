"""Weapon Mastery / Champion, rules/SRD_CC_v5.2.pdf; NOTICE.

Exercise actual attack -> playback -> decision -> continuation, plus source expiry.
"""
from types import SimpleNamespace
import pytest
from models import AttackAction, DecideAction, SettleCombatAction, SettleMoveAction, Vec3
from srd.equipment import WEAPONS, properties_for_attack_name
from srd.mastery import turn_start, turn_end, attack_marks, consume_attack_marks, choose
from srd.dice import ScriptedRng
from test_status_spells import battle


def weapon_battle(key, rolls=None):
    game, hero, enemy = battle(rolls or [15,3]*60)
    weapon=WEAPONS[key]
    hero.class_kit='fighter'
    hero.strength=hero.dexterity=16
    hero.attack_name=weapon.name
    hero.attack_kind=weapon.attack_kind
    hero.attack_bonus=5
    hero.damage_dice,hero.damage_die=weapon.damage_dice,weapon.damage_die
    hero.damage_modifier=3
    hero.damage_type=weapon.damage_type
    hero.range_feet=weapon.range_feet
    hero.weapon_properties=properties_for_attack_name(weapon.name,finesse=weapon.finesse)
    hero.mastery_weapons=[key]
    hero.fighting_style=''
    hero.dropped_weapon=False
    enemy.armor_class=10
    return game,hero,enemy


def strike(game, hero, enemy):
    game.apply(AttackAction(unit_id=hero.id,target_id=enemy.id))
    return game.apply(SettleCombatAction())


@pytest.mark.parametrize('key,prop',[('club','slow'),('quarterstaff','topple'),('greatsword','graze')])
def test_optional_property_waits_then_uses_without_second_action(key,prop):
    game,hero,enemy=weapon_battle(key,[1]*100 if prop=='graze' else [15,3,1]*40)
    before=enemy.hp
    state=strike(game,hero,enemy)
    assert state.pending_decision and not hero.action_available
    choice=state.pending_decision
    if prop=='graze':
        assert enemy.hp==before
        enemy.damage_vulnerabilities=['slashing']
    game.apply(DecideAction(decision_id=choice.id,option_id='use'))
    if prop=='slow':
        assert enemy.movement_remaining==enemy.movement_max-2
        turn_start(game.units.values(),hero)
        assert not enemy.mastery_marks
    elif prop=='topple':
        assert 'prone' in enemy.conditions
    else:
        assert enemy.hp==before-3  # Graze cannot be increased by Vulnerability.
    assert not hero.action_available


def test_sap_vex_ownership_consumption_and_expiry():
    game,hero,enemy=weapon_battle('longsword')
    strike(game,hero,enemy)
    assert attack_marks(enemy,hero)==(False,True)
    consume_attack_marks(enemy,hero)
    assert not enemy.mastery_marks
    hero.action_available=True
    hero.attack_name='Shortsword'; hero.mastery_weapons=['shortsword']
    strike(game,hero,enemy)
    assert attack_marks(hero,enemy)[0]
    turn_end(game.units.values(),hero)
    assert attack_marks(hero,enemy)[0]
    turn_start(game.units.values(),hero)
    turn_end(game.units.values(),hero)
    assert not attack_marks(hero,enemy)[0]


def test_nick_light_attack_leaves_bonus_and_cannot_repeat():
    game,hero,enemy=weapon_battle('dagger')
    strike(game,hero,enemy)
    assert hero.light_extra_ready
    strike(game,hero,enemy)
    assert hero.bonus_available and not hero.light_extra_ready and 'nick' in hero.mastery_used
    with pytest.raises(ValueError):
        game.apply(AttackAction(unit_id=hero.id,target_id=enemy.id))


def test_cleave_once_per_turn_omits_positive_modifier():
    game,hero,enemy=weapon_battle('greataxe')
    other=enemy.model_copy(deep=True,update={'id':'second','position':Vec3(x=8,y=7,z=0)})
    game.units[other.id]=other
    state=strike(game,hero,enemy)
    game.apply(DecideAction(decision_id=state.pending_decision.id,option_id=other.id))
    assert other.hp==97 and 'cleave' in hero.mastery_used
    state=game.apply(SettleCombatAction())
    assert state.pending_decision is None and not hero.action_available
    damage_rows = [row for row in game.combat_log if row.kind == 'damage']
    assert '1d12+3' not in damage_rows[-1].text


def test_push_forced_movement_leaves_budgets_and_reactions():
    game,hero,enemy=weapon_battle('quarterstaff')
    hero.attack_name='Greatclub'; hero.mastery_weapons=['greatclub']
    state=strike(game,hero,enemy)
    before=enemy.movement_remaining
    game.apply(DecideAction(decision_id=state.pending_decision.id,option_id='2'))
    game.apply(SettleMoveAction())
    assert (enemy.position.x,enemy.position.y)==(7,4)
    assert enemy.movement_remaining==before and hero.reaction_available


def test_champion_critical_move_is_optional_free_and_resumes():
    game,hero,enemy=weapon_battle('longsword',[20,3,3]*60)
    hero.class_level=3; hero.subclass='champion'
    state=strike(game,hero,enemy)
    assert state.pending_decision.label=='Remarkable Athlete'
    before=hero.movement_remaining
    option=next(o for o in state.pending_decision.options if o.id!='skip')
    game.apply(DecideAction(decision_id=state.pending_decision.id,option_id=option.id))
    game.apply(SettleMoveAction())
    assert hero.movement_remaining==before and enemy.reaction_available


def test_choices_validate_class_eligibility():
    assert len(choose('fighter',None))==3
    with pytest.raises(ValueError):
        choose('wizard',['longsword'])
    with pytest.raises(ValueError):
        choose('barbarian',['longbow','club'])
