"""Rogue → Cunning Strike / Uncanny Dodge, rules/SRD_CC_v5.2.pdf p63.

Real Unit/classifier/size/Sneak-trigger/Reaction tests for isolated G0-R helpers.
Shared retained damage, condition, inventory and movement hooks remain pending.
See NOTICE. Existing accepted positional Sneak trigger remains unchanged.
"""
from __future__ import annotations

import pytest

from models import Unit, Vec3
from srd.c5_rogue import can_dodge, strike_dc, strike_dice, strike_options
from srd.sneak import evaluate_sneak


def rogue(**overrides: object) -> Unit:
    fields = dict(id="rowan", name="Rowan", kind="elf_rogue", controller="player",
                  position=Vec3(x=2, y=2, z=0), class_kit="rogue", subclass="thief",
                  class_level=5, hp=31, hp_max=31, dexterity=18, proficiency_bonus=3,
                  attack_kind="melee", weapon_properties=["finesse"])
    fields.update(overrides)
    return Unit(**fields)


def target(**overrides: object) -> Unit:
    fields = dict(id="target", name="Target", kind="fighter", controller="ai",
                  position=Vec3(x=2, y=3, z=0), hp=20, hp_max=20, facing="S")
    fields.update(overrides)
    return Unit(**fields)


def ids(attacker: Unit, defender: Unit, *, dice: int = 3, kit: bool = True) -> list[str]:
    return [option.id for option in strike_options(attacker, defender, sneak_dice=dice,
                                                  has_personal_kit=kit)]


ALL = ["skip", "cunning_strike_poison", "cunning_strike_trip", "cunning_strike_withdraw"]


@pytest.mark.parametrize("level,accepted", [(1, False), (3, False), (4, False), (5, True), (6, True)])
def test_minimum_feature_level_and_single_choice_shape(level: int, accepted: bool):
    # Level six tests predicate stability, not expansion of the accepted cap five.
    unit, other = rogue(class_level=level), target()
    assert ids(unit, other) == (ALL if accepted else [])
    assert can_dodge(unit, other, hit=True, visible=True, attack_roll=True) is accepted


@pytest.mark.parametrize("overrides", [
    {"class_kit": "fighter", "subclass": "champion"},
    {"class_kit": "ranger"}, {"class_kit": "paladin"},
    {"class_kit": "sorcerer", "subclass": "draconic_sorcery"},
    {"class_kit": "cleric", "subclass": "life_domain"},
    {"subclass": ""}, {"subclass": "unsupported_rogue_subclass"},
])
def test_explicit_build_overrides_rogue_appearance(overrides: dict):
    unit, other = rogue(**overrides), target()
    assert unit.kind == "elf_rogue"
    assert ids(unit, other) == []
    assert not can_dodge(unit, other, hit=True, visible=True, attack_roll=True)


def test_canonical_explicit_and_legacy_kit_classification():
    for unit in (rogue(kind="fighter"), rogue(class_kit="")):
        assert ids(unit, target()) == ALL
        assert can_dodge(unit, target(), hit=True, visible=True, attack_roll=True)


@pytest.mark.parametrize("overrides", [
    {"dead": True}, {"hp": 0}, {"hp": -1},
    {"conditions": ["incapacitated"]}, {"conditions": ["unconscious"]},
    {"conditions": ["paralyzed"]}, {"conditions": ["stunned"]},
    {"conditions": ["petrified"]},
])
def test_living_conscious_rogue_required(overrides: dict):
    unit, other = rogue(**overrides), target()
    assert ids(unit, other) == []
    assert not can_dodge(unit, other, hit=True, visible=True, attack_roll=True)


@pytest.mark.parametrize("size", ["tiny", "small", "medium", "large"])
def test_trip_uses_actual_size_not_sprite_or_footprint(size: str):
    assert "cunning_strike_trip" in ids(rogue(), target(size=size, footprint_w=3, footprint_h=3))


@pytest.mark.parametrize("size", ["huge", "gargantuan"])
def test_trip_excludes_huge_even_on_a_one_cell_footprint(size: str):
    assert ids(rogue(), target(size=size)) == ["skip", "cunning_strike_poison", "cunning_strike_withdraw"]


def test_kit_boolean_is_actual_ownership_not_tool_proficiency():
    unit = rogue(tools=["poisoners_kit"], interaction_tools=True)
    assert ids(unit, target(), kit=False) == ["skip", "cunning_strike_trip", "cunning_strike_withdraw"]
    unit.tools.clear()
    assert ids(unit, target(), kit=True) == ALL


@pytest.mark.parametrize("unchecked", [None, 1, "yes"])
def test_unchecked_personal_kit_input_refuses(unchecked):
    unit = rogue()
    before = unit.model_dump()
    with pytest.raises(ValueError, match="ownership must be checked"):
        strike_options(unit, target(), sneak_dice=3, has_personal_kit=unchecked)
    assert unit.model_dump() == before


def test_condition_immunity_does_not_refund_or_hide_the_die_cost():
    unit, other = rogue(), target(condition_immunities=["poisoned", "prone"])
    before = (unit.model_dump(), other.model_dump())
    assert ids(unit, other) == ALL
    assert strike_dice(3, "cunning_strike_poison") == strike_dice(3, "cunning_strike_trip") == 2
    assert (unit.model_dump(), other.model_dump()) == before


def test_dead_target_refuses_new_strike_choice_but_downed_living_target_does_not():
    assert ids(rogue(), target(dead=True, hp=0)) == []
    assert ids(rogue(), target(hp=0, conditions=["unconscious"])) == ALL
    # Shared post-damage rider must recheck death; this is the pre-damage offer.


def test_original_eligible_dice_required_and_none_keeps_all_dice():
    assert ids(rogue(), target(), dice=0) == []
    assert strike_dice(0, "skip") == 0
    assert strike_dice(3, "skip") == 3
    assert strike_dice(1, "cunning_strike_withdraw") == 0


@pytest.mark.parametrize("option", ALL[1:])
def test_cost_is_taken_before_critical_doubling(option: str):
    retained = strike_dice(3, option)
    assert retained == 2 and retained * 2 == 4
    assert strike_dice(3, "skip") * 2 == 6


@pytest.mark.parametrize("invalid", [-1, 1.5, True, None])
def test_invalid_dice_refuse_without_mutation(invalid):
    unit = rogue()
    before = unit.model_dump()
    with pytest.raises(ValueError, match="nonnegative integer"):
        strike_options(unit, target(), sneak_dice=invalid, has_personal_kit=True)
    with pytest.raises(ValueError, match="nonnegative integer"):
        strike_dice(invalid, "skip")
    assert unit.model_dump() == before


@pytest.mark.parametrize("invalid", ["", "poison", "cunning_strike_poison+cunning_strike_trip", "uncanny_dodge"])
def test_only_one_known_strike_effect_id_is_accepted(invalid: str):
    with pytest.raises(ValueError, match="one Cunning Strike effect"):
        strike_dice(3, invalid)


@pytest.mark.parametrize("option", ALL[1:])
def test_no_rider_can_spend_an_absent_sneak_die(option: str):
    with pytest.raises(ValueError, match="eligible Sneak Attack die"):
        strike_dice(0, option)


@pytest.mark.parametrize("dexterity,pb,expected", [(18, 3, 15), (10, 3, 11), (7, 3, 9), (20, 4, 17)])
def test_save_dc_uses_real_dexterity_and_proficiency(dexterity: int, pb: int, expected: int):
    unit = rogue(dexterity=dexterity, proficiency_bonus=pb)
    before = unit.model_dump()
    assert strike_dc(unit) == expected
    assert unit.model_dump() == before


def test_existing_sneak_trigger_and_once_turn_are_inputs_not_reimplemented():
    unit, other = rogue(), target()
    legal = evaluate_sneak(unit, other, defender_facing="S", already_used=False)
    assert legal.applied and legal.reason == "behind" and legal.dice_count == 3
    assert ids(unit, other, dice=legal.dice_count if legal.applied else 0) == ALL
    spent = evaluate_sneak(unit, other, defender_facing="S", already_used=True)
    assert not spent.applied and ids(unit, other, dice=spent.dice_count if spent.applied else 0) == []
    front = evaluate_sneak(unit, other, defender_facing="N", already_used=False)
    assert not front.applied and ids(unit, other, dice=front.dice_count if front.applied else 0) == []
    unit.weapon_properties.clear()
    unsupported = evaluate_sneak(unit, other, defender_facing="S", already_used=False)
    assert not unsupported.applied
    assert ids(unit, other, dice=unsupported.dice_count if unsupported.applied else 0) == []


@pytest.mark.parametrize("hit,visible,attack_roll", [
    (False, True, True), (True, False, True), (True, True, False),
])
def test_dodge_requires_seen_actual_attack_roll_hit(hit: bool, visible: bool, attack_roll: bool):
    assert not can_dodge(rogue(), target(revealed_to=["player"]), hit=hit,
                         visible=visible, attack_roll=attack_roll)


def test_dodge_competes_for_reaction_and_rechecks_current_defender_state():
    unit, other = rogue(), target()
    assert can_dodge(unit, other, hit=True, visible=True, attack_roll=True)
    unit.reaction_available = False
    assert not can_dodge(unit, other, hit=True, visible=True, attack_roll=True)
    unit.reaction_available = True
    unit.conditions.append("stunned")
    assert not can_dodge(unit, other, hit=True, visible=True, attack_roll=True)


def test_retained_attack_does_not_require_attacker_still_alive_or_revealed():
    unit, other = rogue(), target(dead=True, hp=0, concealed=True)
    assert can_dodge(unit, other, hit=True, visible=True, attack_roll=True)
    assert not can_dodge(unit, other, hit=True, visible=False, attack_roll=True)


def test_helpers_do_not_spend_reaction_action_dice_kit_or_resources():
    unit = rogue(hp=1, temp_hp=5, hit_dice_spent=4, action_available=False,
                 bonus_available=False, movement_remaining=0, feature_uses={"other": 0},
                 conditions=["prone", "poisoned", "grappled"], concentrating_ability="guidance")
    other = target()
    before = (unit.model_dump(), other.model_dump())
    for _ in range(3):
        assert ids(unit, other) == ALL
        assert strike_dc(unit) == 15
        assert strike_dice(3, "cunning_strike_withdraw") == 2
        assert can_dodge(unit, other, hit=True, visible=True, attack_roll=True)
    assert (unit.model_dump(), other.model_dump()) == before
