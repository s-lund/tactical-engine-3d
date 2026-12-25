"""Fireball131/Font66/Damage16-17/RoundDown5, SRD_CC_v5.2.pdf; NOTICE.

Exact source table/counts, meaningful common actual Dice and typed-defense
expectations, strict bad context/no mutation. No cast or Font control proven.
"""
import pytest

from models import Unit, Vec3
from srd.c5_selected_spells import font_cost, fireball_dice
from srd.dice import Dice, ScriptedRng
from srd.status import damage_after_traits


def sorcerer(**overrides):
    fields=dict(id="ember", name="Ember", kind="mage", controller="player",
                position=Vec3(x=1,y=1), class_kit="sorcerer",
                subclass="draconic_sorcery", class_level=5, hp=31,hp_max=31,
                spell_slots_3=2, spell_slots_3_max=2,
                feature_uses={"sorcery_points":5}, granted_abilities=[])
    fields.update(overrides)
    return Unit(**fields)


@pytest.mark.parametrize("rank,cost", [(1,2),(2,3),(3,5),(4,6),(5,7)])
def test_exact_supported_font_table_not_rank_plus_one(rank,cost):
    assert font_cost(rank)==cost


@pytest.mark.parametrize("rank", [True, False, 0, -1, 6, 9, 1.0, 3.0, "3", None])
def test_unknown_or_unrepresented_font_rank_refuses(rank):
    with pytest.raises(ValueError,match="checked"):
        font_cost(rank)


@pytest.mark.parametrize("rank,count", [(3,8),(4,9),(5,10),(9,14)])
def test_exact_original_fireball_die_count_without_critical_doubling(rank,count):
    assert fireball_dice(rank)==count


@pytest.mark.parametrize("rank", [True, False, 0, 1, 2, -1, 3.0, "3", None])
def test_invalid_effective_rank_refuses_before_actual_dice_roll(rank):
    rng=ScriptedRng([6])
    with pytest.raises(ValueError,match="checked"):
        fireball_dice(rank)
    assert Dice(rng).roll(1,6)==6


def test_one_common_actual_odd_casting_roll_then_save_then_real_typed_defenses():
    rng=ScriptedRng([1,2,3,4,5,6,1,3,6])
    dice=Dice(rng)
    original=dice.roll_faces(fireball_dice(3),6)
    assert original==[1,2,3,4,5,6,1,3] and sum(original)==25
    saved=sum(original)//2
    assert saved==12
    vulnerable=sorcerer(damage_vulnerabilities=["fire"])
    resistant=sorcerer(damage_resistances=["fire"])
    immune=sorcerer(damage_immunities=["fire"])
    assert damage_after_traits(vulnerable,saved,"fire")==24
    assert damage_after_traits(resistant,saved,"fire")==6
    assert damage_after_traits(immune,saved,"fire")==0
    # A ninth original die must not be rolled for an eighth-die rank3 cast.
    assert dice.roll(1,6)==6
    # Actual per-target save/HP/Metamagic application remains the shared resolver.


def test_effective_metadata_does_not_unlock_spells_slots_points_or_progression():
    unit=sorcerer(spell_slots_3=0, action_available=False, bonus_available=False)
    before=unit.model_dump()
    assert font_cost(3)==5 and fireball_dice(4)==9
    assert unit.model_dump()==before
    assert unit.granted_abilities==[] and unit.spell_slots_3_max==2
    assert unit.class_level==5
    # Counting after paying a last actual slot must not recheck its availability.


@pytest.mark.parametrize("points,slots", [(0,0),(4,2),(5,3)])
def test_cost_query_never_changes_real_spending_or_created_excess(points,slots):
    unit=sorcerer(feature_uses={"sorcery_points":points},spell_slots_3=slots)
    before=unit.model_dump()
    assert font_cost(3)==5
    assert unit.model_dump()==before
    # Caller, not this cost table, admits Bonus/classminimum/excess/atomic spending.
