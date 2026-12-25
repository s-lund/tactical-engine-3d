"""Dragon's Breath, Spell Descriptions, rules/SRD_CC_v5.2.pdf; NOTICE."""
import pytest
from tests.test_c2_spells import battle,cast
from models import DecideAction,SettleCombatAction,Vec2,Vec3
from srd.abilities import granted_ability_ids_for,is_magic_action,get_ability


def test_dragon_breath_bonus_grant_magic_action_damage_and_cleanup():
    game,caster,target=battle()
    cast(game,caster,'dragons_breath',caster)
    assert caster.bonus_available and caster.spell_slots_2==10
    game.apply(DecideAction(decision_id=game.pending_decision.id,option_id='cold'))
    assert not caster.bonus_available and caster.action_available and caster.spell_slots_2==9
    assert 'exhale_dragon_breath' in granted_ability_ids_for(caster)
    game.apply(SettleCombatAction())
    assert is_magic_action(get_ability('exhale_dragon_breath'))
    cast(game,caster,'exhale_dragon_breath',target=Vec2(x=7,y=5),confirm=True)
    assert target.hp==97 and not caster.action_available
    assert caster.spell_slots_2==9 and caster.concentrating_ability=='dragons_breath'
    game._end_concentration(caster.id)
    assert 'exhale_dragon_breath' not in granted_ability_ids_for(caster)


def test_breath_uses_original_caster_dc_and_survives_recipient_own_concentration():
    game,caster,target=battle()
    recipient=caster.model_copy(deep=True,update={'id':'recipient','position':Vec3(x=8,y=7),'intelligence':1})
    game.units[recipient.id]=recipient
    cast(game,caster,'dragons_breath',recipient)
    game.apply(DecideAction(decision_id=game.pending_decision.id,option_id='acid'))
    effect=recipient.status_sources[0]
    assert effect['dc']==13 and caster.concentrating_ability=='dragons_breath'
    assert not recipient.concentrating_ability
