"""Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Live regional battles."""

import pytest

from campaign_arc_scenery import regional_obstacles
from regional_fix_helpers import encounter_specs, enter, start_scenery_battle
from regional_scenery_checks import check_scenery_battle


REDNUT = {(6, 6), (7, 6), (8, 6), (0, 8), (1, 8), (0, 9), (1, 9)}
THORNS = {(6, 6), (7, 6), (3, 5), (3, 6), (1, 6), (2, 6),
          (10, 5), (11, 5), (10, 6), (10, 7), (4, 1), (4, 2)}
TABLE = {(5, 6), (6, 6), (7, 6)}


@pytest.mark.parametrize("arc,eid,level,expected,flanks,cover", [
    ("greywoods_shire", "encounter.bmgw.0302_rednut_snakes", 7, REDNUT, {3: {(3, 6), (9, 6)}}, (3, 5)),
    ("castle_intrigue", "encounter.bmci.thornbrush_boars", 6, THORNS, {2: {(4, 5), (8, 5)}}, (5, 7)),
    ("castle_intrigue", "encounter.bmci.deep_vault_scriptorium", 9, TABLE, {1: {(4, 6), (8, 6)}}, (7, 7)),
])
def test_live_scenery_through_checkpoint_and_victory(tmp_path, arc, eid, level, expected, flanks, cover):
    session = enter(tmp_path, arc, level=level)
    cid, store = session.instance_id, session._store
    store.set_live_combat_autosave(cid, enabled=True)
    view = start_scenery_battle(session, arc, eid)
    state = view.combat
    if expected == TABLE:
        assert not view.regional_arcs.active_combat.sunlight_active
        assert not state.bright_light_tiles and not state.dim_light_tiles
        assert not any({"in_sunlight", "ci_thoth_sun_lens"} & set(u.conditions) for u in state.units)
    check_scenery_battle(session, view, expected, flanks, cover)


def test_other_shire_and_castle_arenas_keep_their_open_floors():
    for arc in ("greywoods_shire", "castle_intrigue"):
        for eid in encounter_specs(arc):
            if eid not in {"encounter.bmgw.0302_rednut_snakes", "encounter.bmci.thornbrush_boars",
                           "encounter.bmci.deep_vault_scriptorium"}:
                assert not regional_obstacles(eid)
