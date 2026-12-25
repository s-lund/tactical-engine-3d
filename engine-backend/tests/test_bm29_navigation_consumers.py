"""Actual intent/planning/settlement hooks, SRD_CC_v5.2.pdf; NOTICE.

Hand-authored diagnostic IR; not source import, visual or earned acceptance.
"""
from copy import deepcopy

import pytest

from adventure.progression import apply_class_level
from game_playback import PendingMove
from models import CancelMoveAction, MoveAction, SelectAction, SettleMoveAction, Vec2, Vec3
from test_bm29a_navigation import arena


def selected(actor='fighter', *, tree=False):
    game, unit = arena(actor=actor, tree=tree)
    game.deployment_pending = False
    game.active_side = 'player'
    if unit.controller == 'player':
        game.apply(SelectAction(unit_id=unit.id))
    return game, unit


@pytest.mark.parametrize('actor,cost', [('fighter', 5), ('rogue', 3)])
def test_real_select_move_and_settle_charge_declared_gallery_route(actor, cost):
    game, unit = selected(actor)
    if actor == 'rogue':
        apply_class_level(unit, 3)
        game.apply(SelectAction(unit_id=unit.id))
    before = (unit.movement_remaining, unit.action_available, unit.bonus_available)
    rng = game.rng.getstate()
    state = game.apply(MoveAction(unit_id=unit.id, target=Vec2(x=3, y=2)))
    assert [(p.x, p.y) for p in state.playback.path] == [(3, 3), (3, 2)]
    assert unit.position.y == 3 and unit.movement_remaining == before[0]
    game.apply(SettleMoveAction())
    assert (unit.position.x, unit.position.y) == (3, 2)
    assert unit.movement_remaining == before[0] - cost
    assert (unit.action_available, unit.bonus_available) == before[1:]
    assert game.rng.getstate() == rng


def test_real_preview_refuses_unlisted_gallery_shortcut_without_spending():
    game, unit = selected()
    assert (5, 2) not in game._reachable
    before = deepcopy(unit)
    with pytest.raises(ValueError, match='not reachable'):
        game.apply(MoveAction(unit_id=unit.id, target=Vec2(x=5, y=2)))
    assert unit == before and game._pending is None


@pytest.mark.parametrize('change', ['difficult', 'restrained', 'budget'])
def test_actual_confirmation_rechecks_current_cost_and_zero_speed(change):
    game, unit = selected()
    game.apply(MoveAction(unit_id=unit.id, target=Vec2(x=3, y=2)))
    if change == 'difficult':
        game.difficult_terrain.add((3, 2))
    elif change == 'restrained':
        unit.conditions.append('restrained')
    else:
        unit.movement_remaining = 4
    remaining = unit.movement_remaining
    game.apply(SettleMoveAction())
    assert (unit.position.x, unit.position.y) == (3, 3)
    assert unit.movement_remaining == remaining and game._pending is None


def test_interrupted_retained_path_stops_at_last_legal_origin_without_reroute():
    game, unit = selected()
    unit.position = Vec3(x=3, y=4, z=0)
    game._enqueue(PendingMove(unit_id=unit.id, path=[(3, 4), (3, 3), (3, 2)],
                             facings=['N', 'N'], cancellable=True))
    unit.movement_remaining = 4
    game.apply(SettleMoveAction())
    assert (unit.position.x, unit.position.y) == (3, 3)
    assert unit.movement_remaining == 3


def test_cancel_cannot_commit_a_stale_now_unaffordable_gallery_leg():
    game, unit = selected()
    game.apply(MoveAction(unit_id=unit.id, target=Vec2(x=3, y=2)))
    unit.movement_remaining = 4
    with pytest.raises(ValueError, match='not on the path'):
        game.apply(CancelMoveAction(stop=Vec2(x=3, y=2)))
    assert unit.position.y == 3 and unit.movement_remaining == 4


def test_actual_feature_paths_use_current_climb_source_and_spend_free_award_only():
    game, unit = selected('rogue')
    apply_class_level(unit, 3)
    apply_class_level(unit, 5)
    unit.movement_remaining = 0
    paths = game._feature_move_paths(unit, 'cunning_strike_withdraw')
    assert paths[(3, 2)].cost == 3
    game._offer_feature_move(unit, 'cunning_strike_withdraw', paths=paths)
    from models import DecideAction
    decision = game.pending_decision
    game.apply(DecideAction(decision_id=decision.id, option_id='3,2'))
    award = game._pending.award
    game.apply(SettleMoveAction())
    assert unit.position.y == 2 and unit.movement_remaining == 0 and award.spent == 3


def test_native_large_enemy_plan_and_spend_use_full_supported_footprint():
    game, spider = selected('enemy')
    hero = game.units['fighter']
    hero.position = Vec3(x=3, y=0, z=0)
    spider.movement_remaining = 4
    before = deepcopy(spider)
    route = game._botanical_chase(spider, hero)
    assert spider == before and route.path == [(3, 3), (3, 1)] and route.cost == 4
    game._apply_walk(spider, route.path, route.facings, len(route.path)-1, planning=True)
    assert spider.position.y == 1 and spider.movement_remaining == 0
    assert {(3, 1), (3, 2), (4, 1), (4, 2)} == set(spider.occupied_cells())


def test_huge_tree_opportunity_boundary_uses_printed_ten_foot_reach():
    game, hero = selected(tree=True)
    tree = game.units['enemy']
    tree.position = Vec3(x=6, y=4, z=0)
    hero.position = Vec3(x=4, y=5, z=0)
    hits = game._botanical_opportunity_hits(hero, [(4, 5), (3, 5)], [tree, hero])
    assert hits == [(0, [tree])]
    hero.conditions.append('disengage')
    assert game._botanical_opportunity_hits(hero, [(4, 5), (3, 5)], [tree, hero]) == []


def test_forced_move_has_no_vertical_link_or_movement_spend():
    game, hero = selected()
    hero.movement_remaining = 0
    hero.conditions.append('restrained')
    assert game._legal_walk_prefix(hero, [(3, 3), (3, 2)], 99, forced=True) == 0
    game._enqueue(PendingMove(unit_id=hero.id, path=[(3, 3), (3, 4)], facings=['S'],
                             movement_kind='forced', free=True))
    game.apply(SettleMoveAction())
    assert hero.position.y == 4 and hero.movement_remaining == 0
