"""Real dispatcher/turn/weapon seams, diagnostic authored IR, not earned play.

Awakened Tree p257; Giant Spider pp350-351; Recharge p254;
Creature Size/Space p16, rules/SRD_CC_v5.2.pdf; NOTICE.
"""
from copy import deepcopy

import pytest

from adventure.district_combat import build_arena
from combat import can_attack_target
from game_botanical_creatures import MONSTER_WEB_USE
from models import Vec3
from srd.dice import ScriptedRng
from srd.monsters_v6 import AWAKENED_TREE, GIANT_SPIDER
from test_bm29a_arena import active
from test_bm29a_creature_consumers import actual


@pytest.mark.parametrize('tree,gallery', [(False, False), (False, True), (True, False)])
def test_normal_district_encounter_dispatch_constructs_actual_native_arena(tree, gallery):
    host, _ = active(tree=tree, gallery=gallery)
    host.execute('accept', expected_revision=host.state.revision)
    host.travel('door', expected_revision=host.state.revision)
    before = deepcopy(host.state.party)
    rng = host.rng_state()
    host.execute('combat.begin', expected_revision=host.state.revision, confirmed=True)
    game = host._work.game
    assert game is not None and game.botanical_context.encounter_id == 'encounter.probe'
    assert game.deployment_pending and not game.initiative_order
    assert host.rng_state() == rng
    assert host.state.party == before
    assert game.units['enemy'].stat_block == (AWAKENED_TREE.id if tree else GIANT_SPIDER.id)
    assert (game.grid.width, game.grid.height) == ((21, 21) if tree else (15, 15))


def game_with_target(*, tree=False, gallery=False):
    host, state = active(tree=tree, gallery=gallery)
    game = build_arena(host.program, state, host._work.rng, lambda key: host.texts[key].text)
    # Declared diagnostic positions/resources; never an earned/player save.
    foe, target = game.units['enemy'], game.units['fighter']
    foe.position = Vec3(x=3, y=3, z=0)
    target.position = Vec3(x=7 if tree else 5, y=3, z=0)
    target.hp = target.hp_max = 200
    game.deployment_pending = False
    return game, foe, target


@pytest.mark.parametrize('tree', [False, True])
def test_native_attack_range_uses_complete_footprints_and_printed_reach(tree):
    game, foe, target = game_with_target(tree=tree)
    args = (game.grid, foe, target, game._occupied(except_unit_id=foe.id), game.units.values())
    assert can_attack_target(*args, botanical_context=game.botanical_context)
    # Flat can_attack_target now also honors full footprints and printed reach.
    assert can_attack_target(*args)
    target.position.x += 1
    args = (game.grid, foe, target, game._occupied(except_unit_id=foe.id), game.units.values())
    assert not can_attack_target(*args, botanical_context=game.botanical_context)
    assert not can_attack_target(*args)


def test_gallery_height_prevents_ground_bite_without_flattening_actual_range():
    game, foe, target = game_with_target(gallery=True)
    foe.position = Vec3(x=3, y=1, z=0)
    target.position = Vec3(x=3, y=3, z=0)
    game.rng = ScriptedRng([6])
    before = target.model_copy(deep=True)
    assert game._try_resolve_combat(foe.id, target.id) is None
    assert target == before and foe.action_available
    assert game.rng.randint(1, 6) == 6


@pytest.mark.parametrize('critical,faces,damage', [
    (False, [15, 4, 2, 4], 10),  # 7 Piercing plus 6 Poison resisted to3.
    (True, [20, 3, 4, 1, 2, 3, 4], 15),  # 10 Piercing plus10 Poison resisted to5.
])
def test_actual_spider_bite_has_one_typed_rider_and_doubles_both_dice_on_critical(critical, faces, damage):
    game, spider, target = game_with_target()
    target.damage_resistances = ['poison']
    game.rng = ScriptedRng([*faces, 6])
    pending = game._try_resolve_combat(spider.id, target.id)
    assert pending is not None and pending.outcome == 'hit' and pending.critical == critical
    assert target.hp == 200 - damage
    assert not spider.action_available
    assert game.rng.randint(1, 6) == 6  # No duplicate poison roll/save/HP event.


def test_actual_tree_slam_uses_native_block_profile_at_its_ten_foot_reach():
    game, tree, target = game_with_target(tree=True)
    game.rng = ScriptedRng([15, 1, 2, 3, 6])
    pending = game._try_resolve_combat(tree.id, target.id)
    assert pending is not None and pending.outcome == 'hit'
    assert target.hp == 190 and not tree.action_available
    assert game.rng.randint(1, 6) == 6


@pytest.mark.parametrize('current,face,expected', [(0, 4, 0), (0, 5, 1), (1, 1, 1)])
def test_real_individual_turn_seam_recharges_once_even_while_ready(current, face, expected):
    game, spider = actual()
    spider.feature_uses[MONSTER_WEB_USE] = current
    game.rng = ScriptedRng([face, 3])
    game._start_individual_turn(spider)
    assert game.active_unit_id == spider.id
    assert spider.feature_uses[MONSTER_WEB_USE] == expected
    game.to_state()
    game._block_turn_plan(spider, [], spider)
    assert game.rng.randint(1, 6) == 3  # Neither projection nor AI planning recharges.


def test_retained_geometry_blocks_walls_and_reset_clears_all_botanical_context():
    game, _, target = game_with_target(gallery=True)
    walls = {(row.x, row.y) for row in game.botanical_context.geometry.blocked_cells}
    assert walls and walls <= game._occupied()
    assert walls <= game._move_layers(target)[0]
    game.reset_arena(15, 15)
    assert game.botanical_context is None and not game._occupied()
    game.clear_arena()
    assert game.botanical_context is None and game.grid.width == game.grid.height == 0
