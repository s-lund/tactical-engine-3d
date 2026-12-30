"""Live regional battles. Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf."""
import pytest

from campaign_api_models import CombatRequest
from campaign_arcs_smoking_bay import smoking_bay_obstacles
from campaign_combat import execute_regional_combat_action, restore_regional_live_checkpoint
from los import cover_between
from models import ConfirmDeploymentAction, EndTurnAction
from pathfinding import dijkstra_reachable
from regional_fix_helpers import assert_saves_and_loads, encounter_specs, enter, warp, win
from test_raven_integrated_api_and_combat import _confirm_and_clear_pending
from test_regional_downed_recovery import _send_arc


def _rectangle(x, y, w, h):
    return {(x + i, y + j) for i in range(w) for j in range(h)}


WRECK = _rectangle(4, 6, 3, 1) | {(3, 7), (7, 6)}
REEF = _rectangle(3, 6, 2, 2) | _rectangle(8, 5, 2, 2)
BONES = _rectangle(2, 5, 3, 3) | {(5, 6), (6, 6), (8, 5), (9, 5)}


@pytest.mark.parametrize("site,expected,changed,stage", [
    ("1112_wreck", WRECK, 6, None),
    ("2416_azure_trial", REEF, 1, None),
    ("2714_skeleton", BONES, 1, "partial"),
    ("2714_skeleton", BONES, 1, "complete"),
])
def test_scenery_survives_deployment_replay_and_settlement(tmp_path, site, expected, changed, stage):
    arc = "smoking_bay"
    eid = f"encounter.bmsb.{site}"
    session = enter(tmp_path, arc)
    cid, store = session.instance_id, session._store
    store.set_live_combat_autosave(cid, enabled=True)
    fields = {} if site == "1112_wreck" else {"slice_unlocked": 2}
    if stage:
        fields["crystalline_stage"] = stage
    warp(session, arc, part="slice2" if fields else "slice1",
         location_id=encounter_specs(arc)[eid]["location"], **fields)
    view = _send_arc(session, arc, "start_tactical_combat", {"encounter_id": eid})
    state = view.combat
    assert state.underwater and state.deployment_pending
    zone = {(p.x, p.y) for p in state.deployment_tiles}
    assert len(zone) == 9 and zone.isdisjoint(expected)
    game = session._arc_combat.game
    obstacles = {u.id: u for u in state.units if u.controller == "scenery"}
    assert obstacles and all(u.kind == "authored_object" and u.cover_degree == "half"
                             and not u.object_damageable for u in obstacles.values())
    cells = [c for obj in obstacles.values() for c in obj.occupied_cells()]
    assert set(cells) == expected and len(cells) == len(expected)
    heroes = [u for u in game.units.values() if u.controller == "player"]
    monsters = [u for u in game.units.values() if u.controller == "ai"]
    if stage:
        assert ("Colossus" in game.units["crystalline_boss"].name) == (stage == "complete")
    for u in heroes + monsters:
        assert expected.isdisjoint(u.occupied_cells())
        assert expected <= game._move_layers(u)[0]
    changes = 0
    for hero in heroes:
        blocked, bodies, hard = game._move_layers(hero)
        paths = dijkstra_reachable(game.grid, (hero.position.x, hero.position.y), 100,
                                   blocked, no_stand=bodies, difficult=hard)
        assert not expected.intersection(paths)
        for foe in monsters:
            assert any(max(abs(x - fx), abs(y - fy)) == 1
                       for x, y in paths for fx, fy in foe.occupied_cells())
            before = cover_between(foe, hero, heroes + monsters)
            after = cover_between(foe, hero, game.units.values())
            if before != after:
                assert (before, after) == ("none", "half")
                changes += 1
    assert changes == changed

    execute_regional_combat_action(
        session, CombatRequest(revision=view.revision, action=ConfirmDeploymentAction())
    )
    checkpoint = store.get_live_checkpoint(cid).index
    restored = restore_regional_live_checkpoint(
        store, cid, revision=view.revision, checkpoint_id=checkpoint.checkpoint_id
    )
    resumed = restored._arc_combat.game
    assert not resumed.deployment_pending
    assert {u.id: set(u.occupied_cells()) for u in resumed.units.values() if u.controller == "scenery"} == {
        key: set(obj.occupied_cells()) for key, obj in obstacles.items()
    }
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
    win(restored, resumed)
    assert not store.get_live_checkpoint(cid).row_present
    assert_saves_and_loads(restored)


def test_other_dives_keep_the_open_arena():
    assert not smoking_bay_obstacles("encounter.bmsb.0909_maelstrom")
