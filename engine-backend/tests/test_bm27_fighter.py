"""Fighter → Extra Attack / Tactical Shift, rules/SRD_CC_v5.2.pdf p48/p177.

Real Unit/classifier/condition/Speed tests for the isolated G0-F helpers. These
do not certify pending shared action budgets, trigger or route consumers. NOTICE.
"""
from __future__ import annotations

from math import inf, nan

import pytest

from models import Unit, Vec3
from srd.c5_fighter import attack_limit, tactical_shift_distance
from srd.mastery import effective_speed


def fighter(**overrides: object) -> Unit:
    fields = dict(
        id="ada", name="Ada", kind="fighter", controller="player",
        position=Vec3(x=2, y=2, z=0), class_kit="fighter", subclass="champion",
        class_level=5, hp=36, hp_max=36, movement_max=6, movement_remaining=6,
        feature_uses={"second_wind": 3, "action_surge": 1},
    )
    fields.update(overrides)
    return Unit(**fields)


@pytest.mark.parametrize("level,limit,distance", [
    (1, 1, 0), (3, 1, 0), (4, 1, 0), (5, 2, 3), (6, 2, 3),
])
def test_fighter_feature_minimum_level(level: int, limit: int, distance: float):
    # The accepted advancement ceiling stays five; six probes minimum-level
    # predicate stability, not higher-level feature/advancement certification.
    unit = fighter(class_level=level)
    assert attack_limit(unit) == limit
    assert tactical_shift_distance(unit, effective_speed(unit)) == distance


@pytest.mark.parametrize("overrides", [
    {"class_kit": "paladin"},
    {"class_kit": "ranger"},
    {"class_kit": "rogue", "subclass": "thief"},
    {"class_kit": "sorcerer", "subclass": "draconic_sorcery"},
    {"class_kit": "cleric", "subclass": "life_domain"},
    {"subclass": ""},
    {"subclass": "unsupported_fighter_subclass"},
])
def test_appearance_does_not_grant_an_unsupported_build(overrides: dict):
    unit = fighter(**overrides)
    assert unit.kind == "fighter"
    assert attack_limit(unit) == 1
    assert tactical_shift_distance(unit, 6) == 0


def test_explicit_fighter_kit_and_legacy_canonical_classifier_agree():
    for unit in (fighter(kind="elf_rogue"), fighter(class_kit="")):
        assert attack_limit(unit) == 2
        assert tactical_shift_distance(unit, 6) == 3


@pytest.mark.parametrize("overrides", [
    {"dead": True}, {"hp": 0}, {"hp": -1},
    {"conditions": ["incapacitated"]},
    {"conditions": ["unconscious"]},
    {"conditions": ["paralyzed"]},
    {"conditions": ["stunned"]},
    {"conditions": ["petrified"]},
])
def test_shift_rechecks_real_living_actor_eligibility(overrides: dict):
    unit = fighter(**overrides)
    assert tactical_shift_distance(unit, 6) == 0
    # Capacity remains separate from action admission; shared resolver still
    # refuses attacks by this actor, rather than erasing its build predicate.
    assert attack_limit(unit) == 2


@pytest.mark.parametrize("speed,expected", [(0, 0), (1, .5), (5, 2.5), (6, 3), (12, 6)])
def test_shift_uses_half_current_speed_without_rounding(speed: float, expected: float):
    unit = fighter(movement_max=speed, speed_feet=int(speed * 5))
    assert tactical_shift_distance(unit, effective_speed(unit)) == expected


@pytest.mark.parametrize("condition", ["grappled", "restrained"])
def test_real_zero_speed_conditions_remove_the_offered_budget(condition: str):
    unit = fighter()
    assert tactical_shift_distance(unit, effective_speed(unit)) == 3
    unit.conditions.append(condition)
    assert tactical_shift_distance(unit, effective_speed(unit)) == 0


def test_current_speed_changes_are_observed_after_an_offer():
    unit = fighter(movement_max=8)
    assert tactical_shift_distance(unit, effective_speed(unit)) == 4
    unit.mastery_marks = [{"kind": "slow", "source": "enemy"}]
    assert tactical_shift_distance(unit, effective_speed(unit)) == 3
    unit.conditions.append("frost_slow")
    assert tactical_shift_distance(unit, effective_speed(unit)) == 2
    unit.aim_speed_locked = True
    assert tactical_shift_distance(unit, effective_speed(unit)) == 0


@pytest.mark.parametrize("movement_remaining", [0, 1, 6])
@pytest.mark.parametrize("conditions", [[], ["healing_blocked"]])
def test_full_hp_or_blocked_healing_retains_the_independent_shift_benefit(
    movement_remaining: float, conditions: list[str],
):
    unit = fighter(movement_remaining=movement_remaining, conditions=conditions,
                   bonus_available=False, feature_uses={"second_wind": 0})
    before = unit.model_dump()
    assert tactical_shift_distance(unit, effective_speed(unit)) == 3
    assert attack_limit(unit) == 2
    assert unit.model_dump() == before


def test_helpers_do_not_mutate_spent_resources_or_gameplay_state():
    unit = fighter(hp=7, hp_max_reduction=5, hit_dice_spent=3,
                   movement_remaining=0, action_available=False,
                   extra_action=False, bonus_available=False,
                   reaction_available=False,
                   feature_uses={"second_wind": 0, "action_surge": 0},
                   conditions=["prone", "poisoned", "healing_blocked"],
                   light_extra_ready=True, attacked_this_turn=["first-target"])
    before = unit.model_dump()
    for _ in range(3):
        assert attack_limit(unit) == 2
        assert tactical_shift_distance(unit, effective_speed(unit)) == 3
    assert unit.model_dump() == before


@pytest.mark.parametrize("speed", [-1, inf, -inf, nan])
def test_invalid_speed_refuses_without_mutation(speed: float):
    unit = fighter()
    before = unit.model_dump()
    with pytest.raises(ValueError, match="finite and nonnegative"):
        tactical_shift_distance(unit, speed)
    assert unit.model_dump() == before
