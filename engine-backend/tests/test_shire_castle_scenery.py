"""Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Live regional battles."""

import pytest

from campaign_arc_scenery import regional_obstacles
from regional_fix_helpers import encounter_specs, enter, start_scenery_battle
from regional_scenery_checks import check_scenery_battle


REDNUT = {(10, 12), (11, 12), (12, 12), (1, 15), (2, 15), (1, 16), (2, 16)}
THORNS = {(8, 9), (9, 9), (5, 8), (5, 9), (3, 9), (4, 9),
          (12, 8), (13, 8), (12, 9), (12, 10), (6, 5), (6, 6)}
TABLE = {(5, 6), (6, 6), (7, 6)}


@pytest.mark.parametrize("arc,eid,level,expected,flanks,cover,formation", [
    ("greywoods_shire", "encounter.bmgw.0302_rednut_snakes", 7, REDNUT, {(6, 12), (14, 12)}, (3, 3),
     (24, 24, [(3, 5), (10, 7), (1, 10), (6, 3), (18, 5)])),
    ("castle_intrigue", "encounter.bmci.thornbrush_boars", 6, THORNS, {(6, 9), (10, 9)}, (6, 7),
     (18, 18, [(6, 3), (11, 4), (3, 3), (14, 6)])),
    ("castle_intrigue", "encounter.bmci.deep_vault_scriptorium", 9, TABLE, {1: {(4, 6), (8, 6)}}, (7, 7), None),
])
def test_live_scenery_through_checkpoint_and_victory(tmp_path, arc, eid, level, expected, flanks, cover, formation):
    session = enter(tmp_path, arc, level=level)
    cid, store = session.instance_id, session._store
    store.set_live_combat_autosave(cid, enabled=True)
    view = start_scenery_battle(session, arc, eid)
    state = view.combat
    if expected == TABLE:
        assert (state.width, state.height) == (14, 12)
        assert not view.regional_arcs.active_combat.sunlight_active
        assert not state.bright_light_tiles and not state.dim_light_tiles
        assert not any({"in_sunlight", "ci_thoth_sun_lens"} & set(u.conditions) for u in state.units)
    check_scenery_battle(session, view, expected, flanks, cover, formation=formation)


def test_other_shire_and_castle_arenas_keep_their_open_floors():
    for arc in ("greywoods_shire", "castle_intrigue"):
        for eid in encounter_specs(arc):
            if eid not in {"encounter.bmgw.0409_strangeholms_oozes", "encounter.bmgw.0608_ashdown_creek",
                           "encounter.bmgw.0302_rednut_snakes", "encounter.bmci.thornbrush_boars",
                           "encounter.bmci.deep_vault_scriptorium"}:
                assert not regional_obstacles(eid)
