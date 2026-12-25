"""Sear p37 / Restoration p65–66 / Short Rest p187, SRD_CC_v5.2.pdf; NOTICE.

Actual Unit, checked resource/copy/rest/durable marker tests on reviewed BM26a
foundation. Pure helpers do not prove actual Turn/rest decision consumers.
"""
from pathlib import Path

import pytest

from models import SavedParty, Unit, Vec3
from persist import JsonStore
from adventure.resources import arena_copy, durable_copy, recover, recover_short_rest
from srd.c5_cleric import sear_dice
from srd.c5_sorcerer import restoration_max, use_restoration


def hero(kit="sorcerer", **overrides):
    fields = dict(id="hero", name="Hero", kind="mage" if kit == "sorcerer" else "cleric",
                  controller="player", position=Vec3(x=0, y=0), class_kit=kit,
                  subclass="draconic_sorcery" if kit == "sorcerer" else "life_domain",
                  class_level=5, hp=31, hp_max=31, wisdom=18,
                  feature_uses={"sorcery_points": 1} if kit == "sorcerer" else {"channel_divinity": 0},
                  sorcerous_restoration_used=False)
    fields.update(overrides)
    return Unit(**fields)


@pytest.mark.parametrize("wisdom,count", [(6, 1), (10, 1), (12, 1), (16, 3), (20, 5)])
def test_sear_uses_wisdom_modifier_with_minimum_one(wisdom, count):
    caster = hero("cleric", wisdom=wisdom, action_available=False)
    before = caster.model_dump()
    assert sear_dice(caster) == count
    assert caster.model_dump() == before
    # Last Channel use/action already spent must not remove an awarded roll.


@pytest.mark.parametrize("overrides", [
    {"class_level": 4}, {"class_kit": "paladin"}, {"subclass": ""},
    {"subclass": "unsupported"}, {"dead": True}, {"hp": 0},
    {"conditions": ["incapacitated"]}, {"conditions": ["unconscious"]},
    {"conditions": ["paralyzed"]}, {"conditions": ["stunned"]}, {"conditions": ["petrified"]},
])
def test_sear_requires_actual_eligible_living_caster(overrides):
    assert sear_dice(hero("cleric", **overrides)) == 0


def test_sear_explicit_kit_overrides_appearance_and_legacy_classification():
    assert sear_dice(hero("cleric", kind="fighter")) == 4
    assert sear_dice(hero("cleric", class_kit="")) == 4
    assert sear_dice(hero("cleric", class_kit="fighter", subclass="champion")) == 0


@pytest.mark.parametrize("points,maximum", [(0, 2), (1, 2), (2, 2), (3, 2), (4, 1), (5, 0), (6, 0)])
def test_restoration_caps_actual_missing_points(points, maximum):
    unit = hero(feature_uses={"sorcery_points": points})
    before = unit.model_dump()
    assert restoration_max(unit) == maximum
    assert unit.model_dump() == before


@pytest.mark.parametrize("overrides", [
    {"class_level": 4}, {"class_kit": "wizard"}, {"subclass": ""},
    {"subclass": "unsupported"}, {"dead": True}, {"hp": 0},
    {"sorcerous_restoration_used": True}, {"feature_uses": {}},
    {"feature_uses": {"sorcery_points": -1}},
])
def test_unavailable_restoration_refuses_without_mutation(overrides):
    unit = hero(**overrides)
    before = unit.model_dump()
    assert restoration_max(unit) == 0
    with pytest.raises(ValueError):
        use_restoration(unit, 1)
    assert unit.model_dump() == before


@pytest.mark.parametrize("conditions", [["incapacitated"], ["unconscious"], ["stunned"], ["poisoned"]])
def test_completed_rest_recovery_does_not_invent_an_action_condition_gate(conditions):
    unit = hero(hp=1, conditions=conditions, action_available=False,
                bonus_available=False, reaction_available=False)
    assert restoration_max(unit) == 2
    use_restoration(unit, 1)
    assert unit.feature_uses["sorcery_points"] == 2 and unit.sorcerous_restoration_used


@pytest.mark.parametrize("amount", [0, -1, 3, True, 1.5, None])
def test_invalid_amount_preserves_every_resource_and_marker(amount):
    unit = hero()
    before = unit.model_dump()
    with pytest.raises(ValueError):
        use_restoration(unit, amount)
    assert unit.model_dump() == before


def test_optional_partial_use_commits_only_points_and_once_marker():
    unit = hero(hp=7, temp_hp=8, hit_dice_spent=3, spell_slots_1=1, spell_slots_2=0,
                spell_slots_3=0, concentrating_ability="guidance",
                feature_uses={"sorcery_points": 1, "innate_sorcery": 0})
    before = unit.model_dump()
    use_restoration(unit, 1)
    expected = {**before, "feature_uses": {"sorcery_points": 2, "innate_sorcery": 0},
                "sorcerous_restoration_used": True}
    assert unit.model_dump() == expected
    assert restoration_max(unit) == 0
    with pytest.raises(ValueError):
        use_restoration(unit, 1)
    assert unit.model_dump() == expected


def test_preview_skip_copies_and_repeated_short_rest_keep_once_marker():
    unit = hero()
    before = unit.model_dump()
    assert restoration_max(unit) == 2
    assert restoration_max(unit) == 2 and unit.model_dump() == before  # Skip/preview.
    use_restoration(unit, 2)
    saved = durable_copy(unit)
    placed = arena_copy(saved, hero())
    for _ in range(2):
        recover_short_rest(placed)
        assert placed.feature_uses["sorcery_points"] == 3
        assert placed.sorcerous_restoration_used and restoration_max(placed) == 0
    fresh = hero(feature_uses={"sorcery_points": 5})
    recover(placed, fresh)
    assert placed.feature_uses["sorcery_points"] == 5 and not placed.sorcerous_restoration_used
    placed.feature_uses["sorcery_points"] = 3
    assert restoration_max(placed) == 2


def test_real_json_store_reconstruction_retains_spending_and_marker(tmp_path: Path):
    unit = hero()
    use_restoration(unit, 2)
    party = SavedParty(id="party", name="Party", members=[], combatants={unit.id: unit}, updated_at="now")
    store = JsonStore(tmp_path)
    store.put_party(party)
    rebuilt = JsonStore(tmp_path).get_party("party").combatants[unit.id]
    assert rebuilt.feature_uses["sorcery_points"] == 3 and rebuilt.sorcerous_restoration_used
    assert restoration_max(rebuilt) == 0
