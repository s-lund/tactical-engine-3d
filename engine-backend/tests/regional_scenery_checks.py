"""Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Shared regional battle checks."""

from ai_tactical import hazard_aware_reachable
from campaign_api_models import CombatRequest
from campaign_combat import execute_regional_combat_action, restore_regional_live_checkpoint
from game_movement import movement_grid_for_unit
from los import cover_between
from models import ConfirmDeploymentAction, DeployAction, EndTurnAction, SelectAction, Vec2
from regional_fix_helpers import assert_saves_and_loads, win
from srd.hide import would_have_los
from test_raven_integrated_api_and_combat import _confirm_and_clear_pending


def _layout(units):
    return {u.id: (u.facing, set(u.occupied_cells()), u.cover_degree)
            for u in units if u.controller == "scenery"}


def check_scenery_battle(session, view, expected, flanks, cover, *, redeploy=None,
                         formation=None, underwater=False):
    cid, store = session.instance_id, session._store
    state = view.combat
    game = session._arc_combat.game
    assert state.deployment_pending and not state.water_tiles and state.underwater == underwater
    assert not game.tactical_interactions and not game.interaction_loot
    zone = {(p.x, p.y) for p in state.deployment_tiles}
    assert len(zone) == 9 and zone.isdisjoint(expected)
    if formation:
        width, height, foes = formation
        assert (state.width, state.height) == (width, height)
        assert [(u.position.x, u.position.y) for u in state.units if u.controller == "ai"] == foes
        left = (width - 3) // 2
        assert zone == {(x, y) for x in range(left, left+3) for y in range(height-3, height)}
        assert len(state.visible_tiles) == width * height
        redeploy = (left+2, height-1)
    objects = [u for u in state.units if u.controller == "scenery"]
    assert all(u.kind == "authored_object" and u.cover_degree == "half"
               and not u.object_damageable for u in objects)
    cells = [c for obj in objects for c in obj.occupied_cells()]
    assert set(cells) == expected and len(cells) == len(expected)
    heroes, enemies = game._living("player"), game._living("ai")
    if isinstance(flanks, set):
        flanks = {u.footprint_w: flanks for u in heroes + enemies}
    assert flanks.keys() <= {u.footprint_w for u in heroes + enemies}
    taken = set(expected)
    assert all(game.grid.in_bounds(*cell) for cell in taken)
    for u in heroes + enemies:
        footprint = set(u.occupied_cells())
        assert taken.isdisjoint(footprint) and all(game.grid.in_bounds(*cell) for cell in footprint)
        assert footprint <= zone if u.controller == "player" else footprint.isdisjoint(zone)
        taken.update(footprint)
        blocked, bodies, hard = game._move_layers(u)
        assert expected <= blocked
        paths = hazard_aware_reachable(movement_grid_for_unit(game, u), (u.position.x, u.position.y),
                                      100, blocked, no_stand=bodies, difficult=hard,
                                      footprint=(u.footprint_w, u.footprint_h))
        assert flanks.get(u.footprint_w, set()) <= paths.keys(), u.id
        if u.controller == "player":
            assert not expected.intersection(paths)
            for enemy in enemies:
                assert any((x+dx, y+dy) in paths for x, y in enemy.occupied_cells()
                           for dx in (-1, 0, 1) for dy in (-1, 0, 1)), (u.id, enemy.id)
        far = 0 if u.controller == "player" else game.grid.height - u.footprint_h
        assert any(y == far for x, y in paths), u.id
    for (attackers, targets), count in zip(((enemies, heroes), (heroes, enemies)), cover, strict=True):
        changes = 0
        for a in attackers:
            for b in targets:
                assert would_have_los(a, b, game.units.values())
                old = cover_between(a, b, heroes + enemies)
                new = cover_between(a, b, game.units.values())
                if old != new:
                    assert (old, new) == ("none", "half")
                    changes += 1
        assert changes == count

    if redeploy:
        hero_id = heroes[0].id
        execute_regional_combat_action(session, CombatRequest(revision=view.revision, action=SelectAction(unit_id=hero_id)))
        deploy = DeployAction(unit_id=hero_id, target=Vec2(x=redeploy[0], y=redeploy[1]))
        execute_regional_combat_action(session, CombatRequest(revision=view.revision, action=deploy))
    execute_regional_combat_action(session, CombatRequest(revision=view.revision, action=ConfirmDeploymentAction()))
    checkpoint = store.get_live_checkpoint(cid).index
    restored = restore_regional_live_checkpoint(
        store, cid, revision=view.revision, checkpoint_id=checkpoint.checkpoint_id
    )
    resumed = restored._arc_combat.game
    assert not resumed.deployment_pending
    assert (resumed.grid.width, resumed.grid.height) == (state.width, state.height)
    assert resumed.deployment_zone == game.deployment_zone
    if redeploy:
        hero = resumed.units[hero_id]
        assert (hero.position.x, hero.position.y) == redeploy
    assert _layout(resumed.units.values()) == _layout(objects)
    _confirm_and_clear_pending(resumed)
    first_round = resumed.round_number
    for _ in range(12):
        if resumed.round_number > first_round or resumed.combat_over:
            break
        resumed.apply(EndTurnAction())
        _confirm_and_clear_pending(resumed)
        for u in resumed.units.values():
            if u.controller != "scenery":
                assert expected.isdisjoint(u.occupied_cells()), u.id
    assert resumed.round_number > first_round
    assert _layout(resumed.units.values()) == _layout(objects)
    win(restored, resumed)
    assert not store.get_live_checkpoint(cid).row_present
    assert_saves_and_loads(restored)
