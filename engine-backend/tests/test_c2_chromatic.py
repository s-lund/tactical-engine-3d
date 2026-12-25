"""Chromatic Orb, Spell Descriptions, rules/SRD_CC_v5.2.pdf; NOTICE."""
from tests.test_c2_spells import battle,cast
from models import DecideAction, SettleCombatAction, Vec3
from srd.dice import ScriptedRng


def choose(game,option):
    return game.apply(DecideAction(decision_id=game.pending_decision.id,option_id=option))


def test_type_choice_cancel_is_free_and_hit_can_leap_once():
    game,caster,target=battle()
    target.position=Vec3(x=7,y=3)
    second=target.model_copy(deep=True,update={'id':'second','position':Vec3(x=9,y=3)})
    game.units[second.id]=second
    cast(game,caster,'chromatic_orb',target)
    assert caster.action_available and caster.spell_slots_1==10
    choose(game,'skip')
    assert caster.action_available and caster.spell_slots_1==10
    game.rng=ScriptedRng([15,2,2,3,15,4,4,4])
    cast(game,caster,'chromatic_orb',target)
    choose(game,'cold')
    assert target.hp==93 and caster.spell_slots_1==9
    game.apply(SettleCombatAction())
    assert game.pending_decision.label=='Chromatic Orb leap'
    assert [o.id for o in game.pending_decision.options]==['second','skip']
    choose(game,'second')
    assert second.hp==88 and caster.spell_slots_1==9
    assert game.pending_decision is None
    assert game._pending.projectile.origin.x==7 and game._pending.projectile.origin.y==3


def test_different_damage_faces_do_not_leap_and_immunity_is_not_offered():
    game,caster,target=battle()
    target.position=Vec3(x=7,y=3)
    target.damage_immunities=['fire']
    game.units['second']=target.model_copy(deep=True,update={'id':'second','position':Vec3(x=9,y=3)})
    game.rng=ScriptedRng([15,1,2,3])
    cast(game,caster,'chromatic_orb',target)
    assert 'fire' not in [o.id for o in game.pending_decision.options]
    choose(game,'acid')
    assert target.hp==94 and game.pending_decision is None
