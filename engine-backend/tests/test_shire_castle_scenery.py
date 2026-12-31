"""Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Live regional battles."""

import pytest

from ai_tactical import hazard_aware_reachable
from campaign_api_models import CombatRequest
from campaign_arc_scenery import regional_obstacles
from campaign_combat import execute_regional_combat_action, restore_regional_live_checkpoint
from los import cover_between
from models import ConfirmDeploymentAction, EndTurnAction
from regional_fix_helpers import assert_saves_and_loads, encounter_specs, enter, warp, win
from srd.hide import would_have_los
from test_raven_integrated_api_and_combat import _confirm_and_clear_pending
from test_regional_downed_recovery import _send_arc


REDNUT = {(6, 6), (7, 6), (8, 6), (0, 8), (1, 8), (0, 9), (1, 9)}
THORNS = {(6, 6), (7, 6), (3, 5), (3, 6), (1, 6), (2, 6),
          (10, 5), (11, 5), (10, 6), (10, 7), (4, 1), (4, 2)}
TABLE = {(5, 6), (6, 6), (7, 6)}


def _obstacles(units):
    return {u.id: (u.facing, set(u.occupied_cells())) for u in units if u.controller == "scenery"}


@pytest.mark.parametrize("arc,eid,part,level,expected,flanks,cover", [
    ("greywoods_shire", "encounter.bmgw.0302_rednut_snakes", 2, 7, REDNUT, {(3, 6), (9, 6)}, (3, 5)),
    ("castle_intrigue", "encounter.bmci.thornbrush_boars", 1, 6, THORNS, {(4, 5), (8, 5)}, (5, 7)),
    ("castle_intrigue", "encounter.bmci.deep_vault_scriptorium", 2, 9, TABLE, {(4, 6), (8, 6)}, (7, 7)),
])
def test_live_scenery_through_checkpoint_and_victory(tmp_path, arc, eid, part, level, expected, flanks, cover):
    session = enter(tmp_path, arc, level=level)
    cid, store = session.instance_id, session._store
    store.set_live_combat_autosave(cid, enabled=True)
    warp(session, arc, part=f"slice{part}", location_id=encounter_specs(arc)[eid]["location"],
         **({"slice2_unlocked": True, "slice_id": "slice2"} if part == 2 else {}))
    if expected == TABLE:
        _send_arc(session, arc, "survey_blood_scriptorium")
    view = _send_arc(session, arc, "start_tactical_combat", {"encounter_id": eid})
    state = view.combat
    game = session._arc_combat.game
    assert state.deployment_pending and not state.underwater and not state.water_tiles
    assert not game.tactical_interactions and not game.interaction_loot
    if expected == TABLE:
        assert not view.regional_arcs.active_combat.sunlight_active
        assert not state.bright_light_tiles and not state.dim_light_tiles
        assert not any({"in_sunlight", "ci_thoth_sun_lens"} & set(u.conditions) for u in state.units)
    zone = {(p.x, p.y) for p in state.deployment_tiles}
    assert len(zone) == 9 and zone.isdisjoint(expected)
    objects = [u for u in state.units if u.controller == "scenery"]
    assert all(u.kind == "authored_object" and u.cover_degree == "half"
               and not u.object_damageable for u in objects)
    cells = [c for obj in objects for c in obj.occupied_cells()]
    assert set(cells) == expected and len(cells) == len(expected)
    heroes, enemies = game._living("player"), game._living("ai")
    for u in heroes + enemies:
        assert expected.isdisjoint(u.occupied_cells())
        blocked, bodies, hard = game._move_layers(u)
        assert expected <= blocked
        paths = hazard_aware_reachable(game.grid, (u.position.x, u.position.y), 100, blocked,
                                      no_stand=bodies, difficult=hard, footprint=(u.footprint_w, u.footprint_h))
        far = 0 if u.controller == "player" else game.grid.height - u.footprint_h
        assert any(y == far for x, y in paths), u.id
        if expected == TABLE or u.kind in {"giant_constrictor_snake", "giant_boar"}:
            assert flanks <= paths.keys(), u.id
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

    execute_regional_combat_action(session, CombatRequest(revision=view.revision, action=ConfirmDeploymentAction()))
    checkpoint = store.get_live_checkpoint(cid).index
    restored = restore_regional_live_checkpoint(
        store, cid, revision=view.revision, checkpoint_id=checkpoint.checkpoint_id
    )
    resumed = restored._arc_combat.game
    assert not resumed.deployment_pending
    assert _obstacles(resumed.units.values()) == _obstacles(objects)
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
    assert _obstacles(resumed.units.values()) == _obstacles(objects)
    win(restored, resumed)
    assert not store.get_live_checkpoint(cid).row_present
    assert_saves_and_loads(restored)


def test_other_shire_and_castle_arenas_keep_their_open_floors():
    for arc in ("greywoods_shire", "castle_intrigue"):
        for eid in encounter_specs(arc):
            if eid not in {"encounter.bmgw.0302_rednut_snakes", "encounter.bmci.thornbrush_boars",
                           "encounter.bmci.deep_vault_scriptorium"}:
                assert not regional_obstacles(eid)
