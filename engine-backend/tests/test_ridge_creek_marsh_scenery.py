"""Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Live encounters 7–9."""

import pytest

from campaign_arc_scenery import regional_formation
from campaign_arcs_borders import BORDERS_ENCOUNTER_TITLES
from campaign_arcs_vasan import ENCOUNTER_TITLES
from regional_fix_helpers import encounter_specs, enter, start_scenery_battle
from regional_scenery_checks import check_scenery_battle


RIDGE = "encounter.bmgw.0409_strangeholms_oozes"
CREEK = "encounter.bmgw.0608_ashdown_creek"
MARSH = "encounter.bmsf.1709_weretiger_monolith"


@pytest.mark.parametrize("arc,eid,level,formation,expected,flanks,cover", [
    ("greywoods_shire", RIDGE, 6, (24, 24, [(7, 3), (14, 6), (4, 8)]),
     {(x, 12) for x in [5, 6, 7, 8, 12, 13, 14, 15, 16, 17]} | {(16, 11), (17, 11)},
     {(3, 12), (9, 12), (18, 12)}, (6, 6)),
    ("greywoods_shire", CREEK, 6, (24, 24, [(16, 7), (20, 12), (10, 8)]),
     {(14, y) for y in range(14, 18)} | {(7, 11), (8, 11), (9, 11)},
     {(7, 13), (10, 12), (15, 13)}, (2, 4)),
    ("southern_frontier", MARSH, 9, (18, 18, [(8, 2), (14, 6), (2, 5)]),
     set(), {(3, 9), (13, 9)}, (0, 0)),
])
def test_opening_through_victory(tmp_path, arc, eid, level, formation, expected, flanks, cover):
    session = enter(tmp_path, arc, level=level)
    session._store.set_live_combat_autosave(session.instance_id, enabled=True)
    view = start_scenery_battle(session, arc, eid)
    check_scenery_battle(session, view, expected, flanks, cover, formation=formation)


def test_resize_scope():
    arcs = ("greywoods_shire", "southern_frontier", "castle_intrigue", "smoking_bay",
            "northeast_wilds")
    ids = {eid for arc in arcs for eid in encounter_specs(arc)}
    ids.update(BORDERS_ENCOUNTER_TITLES)
    ids.update(ENCOUNTER_TITLES)
    assert {eid for eid in ids if regional_formation(eid)[:2] != (14, 12)} == {
        RIDGE, CREEK, MARSH, "encounter.bmgw.0302_rednut_snakes", "encounter.bmci.thornbrush_boars",
        "encounter.bmsb.1112_wreck", "encounter.bmsb.2416_azure_trial", "encounter.bmsb.2714_skeleton",
        "encounter.bmb1.troll_wagon_pack", "encounter.bmv.supply_guards", "encounter.bmnw.2401_ant_queen_chamber",
    }
    assert regional_formation("unknown")[:2] == (14, 12)
