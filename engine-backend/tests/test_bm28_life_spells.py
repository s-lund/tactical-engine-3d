"""MHW148/Revivify159/Dead180/Disciple39, SRD_CC_v5.2.pdf; see NOTICE.

Real Unit/slots/provenance/current maximum/Dice/zero-HP-source tests. Personal
material, body/consent facts and clock are checked caller inputs, not inventory
or general corpse simulation. Actual atomic cast/runtime consumers are pending.
"""
import pytest

from models import DroppedHeldItem, Unit, Vec2, Vec3
from srd.c5_life_spells import mass_word_healing, revive, revivify_reason
from srd.dice import Dice, ScriptedRng
from srd.dying import mark_zero_hp
from srd.status import sync_status


def cleric(**overrides):
    fields = dict(id="dawn", name="Dawn", kind="cleric", controller="player",
                  position=Vec3(x=2, y=3), hp=31, hp_max=31,
                  class_kit="cleric", subclass="life_domain", class_level=5,
                  wisdom=18, spellcasting_ability="wisdom", spell_slots_3=2,
                  spell_slots_3_max=2, granted_abilities=["mass_healing_word", "revivify"])
    fields.update(overrides)
    return Unit(**fields)


def corpse(**overrides):
    fields = dict(id="ada", name="Ada", kind="fighter", controller="player",
                  position=Vec3(x=2, y=4), hp=0, hp_max=20, hp_max_reduction=16,
                  class_kit="fighter", subclass="champion", class_level=5,
                  dead=True, death_cause="combat", death_round=100)
    fields.update(overrides)
    return Unit(**fields)


def reason(caster=None, target=None, **overrides):
    facts = dict(now_round=105, personal_diamond=True, willing=True, body_eligible=True)
    facts.update(overrides)
    caster, target = caster or cleric(), target or corpse()
    # Some fault cases deliberately assign an invalid typed stamp after model
    # construction. Compare its unchanged representation without serializer
    # warnings from those intentional invalid values.
    before = caster.model_dump(warnings=False), target.model_dump(warnings=False)
    result = revivify_reason(caster, target, **facts)
    assert (caster.model_dump(warnings=False), target.model_dump(warnings=False)) == before
    return result


@pytest.mark.parametrize("rank,faces,total", [(3, [1, 2], 12), (4, [1, 2, 3], 16),
                                             (5, [1, 2, 3, 4], 21)])
def test_mass_word_one_actual_cast_roll_effective_rank_and_disciple(rank, faces, total):
    caster = cleric(spell_slots_3=0)  # Count still works after paying the last slot.
    before = caster.model_dump()
    rng = ScriptedRng([*faces, 4])
    assert mass_word_healing(caster, effective_rank=rank, dice=Dice(rng)) == total
    assert rng.randint(1, 4) == 4  # Exactly original count rolled, once.
    assert caster.model_dump() == before
    # No targets or maximums here: shared consumer caps this one common result
    # per recipient's current drained maximum without per-recipient reroll.


@pytest.mark.parametrize("fields,total", [
    ({"kind": "fighter"}, 12),  # Explicit canonical kit wins over appearance.
    ({"class_kit": "", "kind": "cleric"}, 12),  # Existing legacy classifier.
    ({"class_kit": "bard", "subclass": "college_of_lore"}, 7),
    ({"subclass": "unsupported"}, 7),
    ({"class_level": 2}, 7),
    ({"spellcasting_ability": "charisma", "charisma": 12}, 9),
])
def test_mass_word_real_casting_modifier_and_only_qualifying_disciple(fields, total):
    caster = cleric(**fields)
    assert mass_word_healing(caster, effective_rank=3, dice=Dice(ScriptedRng([1, 2]))) == total


@pytest.mark.parametrize("rank", [0, 1, 2, -1, True, 3.5, "3", None])
def test_invalid_mass_word_rank_refuses_before_any_roll_or_state_mutation(rank):
    caster, rng = cleric(), ScriptedRng([1, 2])
    before = caster.model_dump()
    with pytest.raises(ValueError):
        mass_word_healing(caster, effective_rank=rank, dice=Dice(rng))
    assert rng.randint(1, 4) == 1 and caster.model_dump() == before


def test_nonlife_negative_roll_is_not_negative_healing_or_disciple_grant():
    caster = cleric(class_kit="bard", subclass="college_of_lore", wisdom=1)
    assert mass_word_healing(caster, effective_rank=3, dice=Dice(ScriptedRng([1, 1]))) == 0
    assert caster.hp == 31


@pytest.mark.parametrize("age", [0, 1, 9, 10])
@pytest.mark.parametrize("cause", ["combat", "hp_max_zero"])
def test_known_supported_death_is_eligible_through_ten_round_boundary(age, cause):
    assert reason(target=corpse(death_cause=cause), now_round=100 + age) is None


@pytest.mark.parametrize("fields", [
    {"class_level": 4}, {"class_kit": "paladin"}, {"subclass": "unsupported"},
    {"granted_abilities": ["mass_healing_word"]}, {"dead": True}, {"hp": 0},
    {"conditions": ["unconscious"]}, {"conditions": ["stunned"]},
    {"action_available": False}, {"spell_slots_3": 0},
])
def test_caster_requires_actual_prepared_access_life_build_action_and_personal_slot(fields):
    assert reason(caster=cleric(**fields)) is not None


def test_caster_eligibility_uses_canonical_kit_even_when_sprite_is_another_class():
    assert reason(caster=cleric(kind="fighter")) is None
    assert reason(caster=cleric(class_kit="")) is None
    assert reason(caster=cleric(class_kit="fighter", subclass="champion")) is not None


@pytest.mark.parametrize("fields", [
    {"dead": False}, {"death_round": None}, {"death_cause": "unknown"},
    {"death_cause": "old_age"}, {"death_round": 106}, {"death_round": 94},
    {"hp_max": 0}, {"hp_max": -1},
])
def test_actual_dead_recent_known_supported_provenance_and_current_maximum_required(fields):
    assert reason(target=corpse(**fields)) is not None


@pytest.mark.parametrize("clock", [True, False, -1, 105.0, "105", None])
def test_clock_cannot_be_a_truthy_client_value(clock):
    assert reason(now_round=clock) is not None


@pytest.mark.parametrize("key", ["personal_diamond", "willing", "body_eligible"])
@pytest.mark.parametrize("value", [False, None, 1, 0, "true", []])
def test_personal_material_spirit_and_adequate_body_require_strict_checked_true(key, value):
    assert reason(**{key: value}) is not None


@pytest.mark.parametrize("stamp", [True, -1, "100", 100.0])
def test_mutated_invalid_death_stamp_does_not_bypass_closed_provenance(stamp):
    target = corpse()
    target.death_round = stamp  # Assignment is not Pydantic construction validation.
    assert reason(target=target) is not None


def test_unknown_cause_with_known_recent_stamp_remains_refused():
    assert "unknown" in reason(target=corpse(death_cause="unknown"))
    assert "old age" in reason(target=corpse(death_cause="old_age"))


def test_return_state_exactly_one_retains_prone_drops_drain_resources_and_ongoing_sources():
    target = corpse(dead=False, death_round=None, death_cause="unknown",
                    spell_slots_1=0, spell_slots_2=1, spell_slots_3=0,
                    feature_uses={"second_wind": 0, "action_surge": 0},
                    hit_dice_spent=4, temp_hp=3,
                    dropped_held_items=[DroppedHeldItem(item_id="torch", held_slot="light",
                                                       position=Vec2(x=2, y=4))])
    mark_zero_hp(target)
    target.dead, target.death_round, target.death_cause = True, 100, "combat"
    target.death_failures, target.death_successes = 3, 1
    target.stable, target.recovery_rounds = True, 1200
    sleep = dict(spell="sleep", source="enemy", conditions=["unconscious"], rounds=3, side="ai")
    chill = dict(spell="chill_touch", source="enemy", conditions=["healing_blocked"], rounds=2, side="ai")
    poison = dict(spell="cunning_strike_poison", source="other", conditions=["poisoned"], rounds=8, side="ai")
    target.status_sources.extend([sleep, chill, poison])
    sync_status(target)
    before = target.model_dump()
    assert reason(target=target) is None
    revive(target)
    assert target.hp == 1 and not target.dead and target.death_round is None
    assert target.death_cause == "unknown"
    assert not target.stable and target.death_successes == target.death_failures == target.recovery_rounds == 0
    assert "downed" not in target.conditions and "prone" in target.conditions
    assert {"unconscious", "incapacitated", "healing_blocked", "poisoned"} <= set(target.conditions)
    assert target.status_sources == [sleep, chill, poison]
    for field in ("position", "hp_max", "hp_max_reduction", "temp_hp", "hit_dice_spent",
                  "spell_slots_1", "spell_slots_2", "spell_slots_3", "feature_uses",
                  "dropped_weapon", "dropped_weapon_at", "dropped_held_items"):
        assert target.model_dump()[field] == before[field]
    again = target.model_dump()
    with pytest.raises(ValueError):
        revive(target)
    assert target.model_dump() == again  # Duplicate revival cannot repeat mutation.


def test_revive_zero_hp_source_cleanup_recovers_only_that_consciousness():
    target = corpse(dead=False)
    mark_zero_hp(target)
    target.dead = True
    revive(target)
    assert target.hp == 1 and target.conditions == ["prone"]
    assert not target.status_sources and not target.managed_conditions
    assert target.dropped_weapon and target.dropped_weapon_at == Vec2(x=2, y=4)


@pytest.mark.parametrize("fields", [{"dead": False}, {"hp_max": 0}, {"hp_max": -1}])
def test_invalid_return_state_is_noop(fields):
    target = corpse(**fields)
    before = target.model_dump()
    with pytest.raises(ValueError):
        revive(target)
    assert target.model_dump() == before
