"""Spell Descriptions -> Planar Ally, rules/SRD_CC_v5.2.pdf pp. 152–153."""
import pytest
from l4_closeout_support import learned_world, restore, save
from srd.c5_l4_l6_spells import available_l4_l6_ranks


def setup_world():
    world, caster, _ = learned_world("cleric", "planar_ally", 11, 11)
    world.currency = 600
    return world, f"spell-w5:planar_ally:{caster}:"


def test_journey():
    world, key = setup_world()
    start = world.elapsed_rounds
    world.do(key + "call:loc.loft")
    assert world.elapsed_rounds == start + 100
    assert not available_l4_l6_ranks(world._resource_units()[key.split(":")[2]], 6)
    world = restore(*save(world))
    world.do(key + "accept")
    world = restore(*save(world))
    with pytest.raises(ValueError):
        world.do(key + "accept")
    assert world.currency == 100
    world.do("travel:loc.loft")
    assert world.elapsed_rounds == start + 105
    assert restore(*save(world)).equipment_state["planar_ally"]["phase"] == "departed"


@pytest.mark.parametrize("answer", ["decline", "counter", "timeout"])
def test_failed_bargain(answer):
    world, key = setup_world()
    with pytest.raises(ValueError):
        world.do(key + "call:nowhere")
    world.do(key + "call:loc.loft")
    world.currency = 0
    with pytest.raises(ValueError):
        world.do(key + "accept")
    if answer == "timeout":
        world._elapse(10)
    else:
        world.do(key + answer)
    before = world.elapsed_rounds
    world.do("travel:loc.loft")
    assert world.elapsed_rounds == before + 10 and world.currency == 0
