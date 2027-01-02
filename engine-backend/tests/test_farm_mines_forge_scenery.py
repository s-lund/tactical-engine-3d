"""Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Live encounters 19–21."""

import pytest

from campaign_arc_scenery import regional_formation, regional_obstacles
from regional_fix_helpers import encounter_specs, enter, start_scenery_battle
from regional_scenery_checks import check_scenery_battle


FARM = "encounter.bmo.1503_hippogriffs"
MINES = "encounter.bmdm.1902_silver_mines"
FORGE = "encounter.bmww.0105_daur_anthar_guardian"


@pytest.mark.parametrize("arc,eid,level,foes,rows,flanks,cover", [
    ("ostrobard", FARM, 6, [(9, 2), (13, 2), (4, 6), (18, 6)],
     {10: [3, 4, 5], 11: [5, 10, 11, 12], 12: [10, 11, 12], 13: [19], 14: [17, 18, 19]},
     {2: {(8, 11), (13, 11)}, 1: {(9, 11), (13, 11)}}, (3, 5)),
    ("dragon_mountain", MINES, 8, [(9, 3), (16, 3)],
     {8: [10], 9: [10, 12], 10: [10, 12], 11: [10, 11, 12], 12: [17], 13: [17],
      14: [17, 18, 19, 20], 15: [5, 6]},
     {2: {(8, 11), (13, 11)}, 1: {(9, 11), (13, 11)}}, (2, 3)),
    ("western_wilds", FORGE, 10, [(9, 3), (13, 3)],
     {9: [5, 6, 17, 18], 11: [11, 12], 12: [11, 12], 14: [5, 6, 17, 18]},
     {2: {(9, 11), (13, 11)}, 1: {(10, 11), (13, 11)}}, (1, 3)),
])
def test_wide_battle_and_checkpoint(tmp_path, arc, eid, level, foes, rows, flanks, cover):
    session = enter(tmp_path, arc, level=level)
    session._store.set_live_combat_autosave(session.instance_id, enabled=True)
    view = start_scenery_battle(session, arc, eid)
    state = view.combat
    assert (state.width, state.height) == (24, 24)
    assert {(t.x, t.y) for t in state.deployment_tiles} == {
        (x, y) for x in range(10, 13) for y in range(21, 24)}
    enemies = [u for u in state.units if u.controller == "ai"]
    assert [(u.position.x, u.position.y) for u in enemies] == foes
    assert all((u.footprint_w, u.footprint_h) == (2, 2) for u in enemies)
    assert sum(u.controller == "scenery" for u in state.units) == (6 if eid == MINES else 5)
    expected = {(x, y) for y, xs in rows.items() for x in xs}
    check_scenery_battle(session, view, expected, flanks, cover, redeploy=(12, 23))


def test_only_the_three_reviewed_sites_use_the_larger_floor():
    ids = {eid for arc in ("ostrobard", "dragon_mountain", "western_wilds") for eid in encounter_specs(arc)}
    assert {eid for eid in ids if regional_obstacles(eid)} == {FARM, MINES, FORGE}
    assert {eid for eid in ids if regional_formation(eid)[:2] != (14, 12)} == {FARM, MINES, FORGE}
