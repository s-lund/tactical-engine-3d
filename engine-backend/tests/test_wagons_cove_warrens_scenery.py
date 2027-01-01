"""Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Live encounters 16–18."""

import pytest

from campaign_arc_scenery import regional_obstacles
from campaign_arcs_borders import BORDERS_ENCOUNTER_TITLES
from campaign_arcs_vasan import ENCOUNTER_TITLES
from regional_fix_helpers import encounter_specs, enter, start_scenery_battle
from regional_scenery_checks import check_scenery_battle


WAGONS = "encounter.bmb1.troll_wagon_pack"
COVE = "encounter.bmv.supply_guards"
BROOD = "encounter.bmnw.2401_ant_queen_chamber"


@pytest.mark.parametrize("arc,eid,level,rows,flanks,cover", [
    ("borders", WAGONS, 5,
     {3: [11, 12], 4: [11, 12], 5: [6, 7, 8, 11, 12], 6: [2, 3, 6, 7, 8], 7: [2, 3], 8: [2, 3]},
     {2: {(4, 5), (9, 6)}, 1: {(4, 6), (9, 6)}}, (4, 5)),
    ("vasan", COVE, 6,
     {4: [9], 5: [5, 6, 9, 10], 6: [5, 6, 7, 9, 10]},
     {1: {(4, 6), (8, 6)}}, (11, 11)),
    ("northeast_wilds", BROOD, 10,
     {5: [10], 6: [5, 6, 10], 8: [2, 3]},
     {3: {(2, 5), (7, 5)}, 2: {(3, 5), (7, 5)}, 1: {(4, 6), (7, 6)}}, (3, 4)),
])
def test_scenery_survives_live_battle(tmp_path, arc, eid, level, rows, flanks, cover):
    session = enter(tmp_path, arc, level=level)
    cid, store = session.instance_id, session._store
    store.set_live_combat_autosave(cid, enabled=True)
    view = start_scenery_battle(session, arc, eid)
    expected = {(x, y) for y, xs in rows.items() for x in xs}
    units = view.combat.units
    assert sum(u.controller == "scenery" for u in units) == (4 if eid == COVE else 3)
    assert sum(u.controller == "ai" for u in units) == (2 if eid == WAGONS else 5)
    check_scenery_battle(session, view, expected, flanks, cover)


def test_scenery_stays_local_to_three_encounters():
    ids = set(BORDERS_ENCOUNTER_TITLES) | set(ENCOUNTER_TITLES) | set(encounter_specs("northeast_wilds"))
    assert {eid for eid in ids if regional_obstacles(eid)} == {WAGONS, COVE, BROOD}
