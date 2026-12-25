"""Fear130 / Dash180 / Incapacitated184, rules/SRD_CC_v5.2.pdf; NOTICE.

Real Unit resource/condition and checked-consumer fact tests. No route/drop/
source/save/turn implementation or live Fear cast is certified by this suite.
"""
import pytest

from models import Unit, Vec3
from srd.c5_draconic_spells import fear_requires_dash, fear_retry_due


def creature(**overrides):
    fields = dict(id="target", name="Target", kind="fighter", controller="player",
                  position=Vec3(x=3, y=4), hp=31, hp_max=31, class_level=5,
                  class_kit="fighter", subclass="champion", conditions=["frightened"],
                  frightened_of="caster", spell_slots_3=1,
                  feature_uses={"second_wind": 2})
    fields.update(overrides)
    return Unit(**fields)


@pytest.mark.parametrize("affected,route,expected", [
    (True, True, True), (True, False, False),
    (False, True, False), (False, False, False),
])
def test_dash_requires_actual_checked_effect_and_safest_route(affected, route, expected):
    unit=creature(movement_remaining=0)
    before=unit.model_dump()
    assert fear_requires_dash(unit, affected=affected, has_safest_route=route) is expected
    assert unit.model_dump() == before
    # No normal remaining movement does not independently bar a Dash grant.


@pytest.mark.parametrize("action,extra,bonus,expected", [
    (True, False, False, True), (True, True, False, True),
    (False, True, False, True), (False, False, True, False),
    (False, False, False, False),
])
def test_dash_uses_actual_action_or_existing_additional_action(action, extra, bonus, expected):
    unit=creature(action_available=action, extra_action=extra, bonus_available=bonus)
    before=unit.model_dump()
    assert fear_requires_dash(unit, affected=True, has_safest_route=True) is expected
    assert unit.model_dump() == before


@pytest.mark.parametrize("overrides", [
    {"dead": True}, {"hp": 0},
    {"conditions": ["incapacitated"]}, {"conditions": ["unconscious"]},
    {"conditions": ["paralyzed"]}, {"conditions": ["stunned"]},
    {"conditions": ["petrified"]},
])
def test_dash_refuses_ineligible_creature_without_spending(overrides):
    unit=creature(extra_action=True, **overrides)
    before=unit.model_dump()
    assert not fear_requires_dash(unit, affected=True, has_safest_route=True)
    assert unit.model_dump() == before


@pytest.mark.parametrize("conditions", [["frightened"], ["poisoned"], ["prone"], ["blinded"]])
def test_nonincapacitated_conditions_do_not_invent_dash_prohibition(conditions):
    assert fear_requires_dash(creature(conditions=conditions), affected=True, has_safest_route=True)
    # Source-aware route/sight/cost constraints remain the shared query's facts.


@pytest.mark.parametrize("affected,visible,expected", [
    (True, False, True), (True, True, False),
    (False, False, False), (False, True, False),
])
def test_retry_requires_checked_exact_source_effect_and_absent_los(affected, visible, expected):
    unit=creature()
    before=unit.model_dump()
    assert fear_retry_due(unit, affected=affected, source_visible=visible) is expected
    assert unit.model_dump() == before


@pytest.mark.parametrize("condition", ["incapacitated", "unconscious", "paralyzed", "stunned", "petrified"])
@pytest.mark.parametrize("hp", [0, 1])
def test_retry_is_not_an_action_and_living_zero_hp_may_save(condition, hp):
    unit=creature(hp=hp, conditions=[condition], action_available=False,
                  bonus_available=False, reaction_available=False, extra_action=False)
    before=unit.model_dump()
    assert fear_retry_due(unit, affected=True, source_visible=False)
    assert unit.model_dump() == before


@pytest.mark.parametrize("hp", [0, 31])
def test_dead_creature_never_retries_even_with_malformed_positive_hp(hp):
    assert not fear_retry_due(creature(dead=True, hp=hp), affected=True, source_visible=False)


def test_source_fact_never_guessed_from_status_text_or_sprite():
    ordinary=creature(conditions=["frightened"], frightened_of="turn-undead-caster")
    assert not fear_requires_dash(ordinary, affected=False, has_safest_route=True)
    assert not fear_retry_due(ordinary, affected=False, source_visible=False)
    # A source owner's checked active effect, not this helper, validates ownership.
    other=creature(kind="mage", conditions=[], frightened_of="")
    assert fear_requires_dash(other, affected=True, has_safest_route=True)
    assert fear_retry_due(other, affected=True, source_visible=False)


@pytest.mark.parametrize("value", [0, 1, "false", "true", None, [], {}])
@pytest.mark.parametrize("fact", ["dash_affected", "route", "retry_affected", "visible"])
def test_malformed_consumer_facts_refuse_before_any_mutation(value, fact):
    unit=creature()
    before=unit.model_dump()
    with pytest.raises(ValueError, match="checked"):
        if fact=="dash_affected":
            fear_requires_dash(unit, affected=value, has_safest_route=True)
        elif fact=="route":
            fear_requires_dash(unit, affected=True, has_safest_route=value)
        elif fact=="retry_affected":
            fear_retry_due(unit, affected=value, source_visible=False)
        else:
            fear_retry_due(unit, affected=True, source_visible=value)
    assert unit.model_dump() == before
