"""Pinned botanical references; no claim of arena/Web/AI/player acceptance.

Awakened Tree p257 / Giant Spider pp350–351 / Creature Size and Space p16,
rules/SRD_CC_v5.2.pdf. Independent printed values below; see NOTICE.
"""
import pytest

from models import Unit, Vec3
from srd.checks import check_bonus, passive_perception
from srd.dice import ability_modifier
from srd.monsters_v5 import WIGHT, apply_v5_block
from srd.monsters_v6 import AWAKENED_TREE, GIANT_SPIDER, V6_KINDS, apply_v6_block, block_for, resolve
from srd.status import damage_after_traits


def fresh_unit():
    # A validated generic Unit exercises stat overlay independently of the new
    # kinds/arena binding. It is never spawned or used as an art substitute.
    return Unit(id='probe', name='Source probe', kind='fighter', controller='ai',
                position=Vec3(x=3, y=3, z=0))


def test_tree_printed_stats_and_full_space():
    unit = apply_v6_block(fresh_unit(), resolve('Awakened Tree'), second_language='elvish')
    assert (unit.hp, unit.armor_class, unit.size, unit.creature_type) == (59, 13, 'huge', 'plant')
    assert (unit.movement_max, unit.footprint_w, unit.footprint_h) == (4, 3, 3)
    assert set(unit.occupied_cells()) == {(x, y) for x in range(3, 6) for y in range(3, 6)}
    assert (unit.attack_bonus, unit.range_feet, unit.damage_dice, unit.damage_die,
            unit.damage_modifier, unit.damage_type) == (6, 10, 3, 6, 4, 'bludgeoning')
    assert unit.languages == ['common', 'elvish']
    assert unit.condition_immunities == [] and unit.recoverable_gear == []
    assert (AWAKENED_TREE.cr, AWAKENED_TREE.xp, AWAKENED_TREE.initiative) == ('2', 450, -2)


@pytest.mark.parametrize('damage_type,expected', [('fire', 18), ('bludgeoning', 4),
    ('piercing', 4), ('slashing', 9), ('poison', 9)])
def test_tree_defenses_flow_through_real_typed_damage(damage_type, expected):
    unit = apply_v6_block(fresh_unit(), AWAKENED_TREE, second_language='elvish')
    assert damage_after_traits(unit, 9, damage_type) == expected


def test_spider_printed_stats_bite_and_web_action():
    unit = apply_v6_block(fresh_unit(), GIANT_SPIDER)
    assert (unit.hp, unit.armor_class, unit.size, unit.creature_type) == (26, 14, 'large', 'beast')
    assert (unit.movement_max, unit.footprint_w, unit.footprint_h, unit.darkvision_feet) == (6, 2, 2, 60)
    assert unit.languages == [] and unit.condition_immunities == []
    bite, = GIANT_SPIDER.attacks
    assert (bite.bonus, bite.dice, bite.die, bite.modifier, bite.reach_feet) == (5, 1, 8, 3, 5)
    assert (bite.rider.dice, bite.rider.die, bite.rider.damage_type) == (2, 6, 'poison')
    web = GIANT_SPIDER.web
    assert (web.range_feet, web.save_ability, web.save_dc, web.recharge_faces) == (60, 'DEX', 13, (5, 6))
    assert (web.armor_class, web.hit_points, web.vulnerabilities, web.immunities) == (10, 5, ('fire',), ('poison', 'psychic'))
    assert (web.target_count, web.requires_seen, web.condition, web.until) == (1, True, 'restrained', 'web_destroyed')
    assert (GIANT_SPIDER.climb_feet, GIANT_SPIDER.skills, GIANT_SPIDER.passive_perception) == (30, {'perception': 4, 'stealth': 7}, 14)
    assert GIANT_SPIDER.multiattack == () and (GIANT_SPIDER.cr, GIANT_SPIDER.xp) == ('1', 200)
    assert check_bonus(unit, 'perception') == 4 and passive_perception(unit) == 14
    assert check_bonus(unit, 'stealth') == 7


def test_printed_saves_and_initiative_and_no_synthetic_traits():
    for block in (AWAKENED_TREE, GIANT_SPIDER):
        assert tuple(block.saves.values()) == tuple(ability_modifier(score) for score in block.scores)
        assert block.initiative == ability_modifier(block.scores[1])
        assert block.gear == () and block.spellcasting is None
    assert AWAKENED_TREE.traits == ()
    assert GIANT_SPIDER.traits == ('spider_climb', 'web_walker')
    assert V6_KINDS == {'Awakened Tree': 'awakened_tree_natural', 'Giant Spider': 'giant_spider_natural'}


@pytest.mark.parametrize('name', ['awakened tree', 'Awakened Shrub', 'Spider', 'Giant spider', ''])
def test_wrong_reference_fails_loudly(name):
    with pytest.raises(ValueError, match='Unknown botanical SRD reference'):
        resolve(name)


def test_legacy_exact_block_resolution_is_preserved():
    unit = apply_v5_block(fresh_unit(), WIGHT)
    assert block_for(unit) is WIGHT
    unit.stat_block = 'unknown'
    assert block_for(unit) is None


@pytest.mark.parametrize('language', [None, '', 'common'])
def test_tree_requires_a_real_second_language(language):
    unit = fresh_unit()
    before = unit.model_dump()
    with pytest.raises(ValueError, match='distinct language'):
        apply_v6_block(unit, AWAKENED_TREE, second_language=language)
    assert unit.model_dump() == before
