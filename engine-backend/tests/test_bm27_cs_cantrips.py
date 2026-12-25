"""Named upgrades in rules/SRD_CC_v5.2.pdf pp107/115/132/153/157/159/162/163.

Pure count/effective real AbilityDef/ownership immutability checks; NOTICE.
Actual attack/save/critical/explosion/rider/target consumers remain shared.
"""
from dataclasses import asdict

import pytest

from models import Unit, Vec3
from srd.abilities import get_ability
from srd.c5_cantrips import damage_count, effective_definition


DAMAGE = ["acid_splash", "chill_touch", "fire_bolt", "poison_spray",
          "ray_of_frost", "sacred_flame", "shocking_grasp", "sorcerous_burst"]


@pytest.mark.parametrize("ability", DAMAGE)
def test_named_level_five_base_counts_upgrade_before_crit(ability):
    assert get_ability(ability).kind == "cantrip"
    assert damage_count(ability, 4, 1) == 1
    assert damage_count(ability, 5, 1) == 2
    assert damage_count(ability, 5, 1) * 2 == 4


@pytest.mark.parametrize("ability,base", [
    ("guidance", 1), ("light", 0), ("spare_the_dying", 0),
    ("divine_spark_necrotic", 1), ("turn_undead", 0),
    ("cure_wounds", 2), ("fireball", 8), ("inflict_wounds", 2),
    ("unimplemented_cantrip", 1),
])
def test_utility_class_leveled_and_unowned_names_do_not_blanket_scale(ability, base):
    assert damage_count(ability, 5, base) == base


@pytest.mark.parametrize("level,count,reach", [(1, 1, 15), (4, 1, 15), (5, 2, 30),
                                             (10, 2, 30), (11, 3, 60), (17, 4, 120)])
def test_printed_metadata_thresholds_do_not_grant_progression(level, count, reach):
    unit = Unit(id="dawn", name="Dawn", kind="cleric", controller="player",
                position=Vec3(x=0, y=0), class_level=level)
    assert damage_count("fire_bolt", level, 1) == count
    ability = get_ability("spare_the_dying")
    result = effective_definition(unit, ability)
    assert result.range_feet == reach and not result.touch
    assert result.description == f"{reach} ft. Stabilize a creature at 0 HP that is not dead."
    assert effective_definition(unit, result) == result
    assert ability.range_feet == 15 and not unit.granted_abilities
    # Actual advancement cap/accepted runtime remains five; metadata is source arithmetic.


def test_effective_definition_retains_cost_id_art_target_and_catalog():
    unit = Unit(id="dawn", name="Dawn", kind="cleric", controller="player",
                position=Vec3(x=0, y=0), class_level=5)
    original = get_ability("spare_the_dying")
    before, unit_before = asdict(original), unit.model_dump()
    effective = effective_definition(unit, original)
    for key in before.keys() - {"range_feet", "description", "touch"}:
        assert asdict(effective)[key] == before[key]
    assert asdict(original) == before and unit.model_dump() == unit_before
    bolt = get_ability("fire_bolt")
    assert effective_definition(unit, bolt) is bolt


@pytest.mark.parametrize("level", [0, -1, True, 4.5, None])
def test_invalid_character_level_refuses(level):
    with pytest.raises(ValueError):
        damage_count("fire_bolt", level, 1)


@pytest.mark.parametrize("count", [-1, True, 1.5, None])
def test_invalid_base_count_refuses(count):
    with pytest.raises(ValueError):
        damage_count("fire_bolt", 5, count)
