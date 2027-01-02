"""Live regional battles. Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf."""
import pytest

from campaign_arc_scenery import regional_obstacles
from regional_fix_helpers import encounter_specs, enter, warp
from regional_scenery_checks import check_scenery_battle
from test_regional_downed_recovery import _send_arc


def _rectangle(x, y, w, h):
    return {(x + i, y + j) for i in range(w) for j in range(h)}


WRECK = _rectangle(8, 12, 3, 1) | {(7, 13), (12, 12)}
REEF = _rectangle(5, 8, 2, 2) | _rectangle(10, 7, 2, 2)
BONES = _rectangle(5, 11, 3, 3) | {(8, 12), (9, 12), (11, 11), (12, 11)}
TRENCH = (18, 24, [(5, 4), (12, 7)])


@pytest.mark.parametrize("site,expected,cover,stage,flanks,formation", [
    ("1112_wreck", WRECK, (1, 4), None, {(4, 12), (14, 12)}, (24, 24, [(8, 5), (17, 7), (3, 8)])),
    ("2416_azure_trial", REEF, (5, 6), None, {(3, 8), (12, 8)}, (18, 16, [(8, 2), (12, 3), (3, 3)])),
    ("2714_skeleton", BONES, (5, 6), "partial", {(2, 11), (13, 11)}, TRENCH),
    ("2714_skeleton", BONES, (5, 6), "complete", {(2, 11), (13, 11)}, TRENCH),
])
def test_scenery_survives_deployment_replay_and_settlement(tmp_path, site, expected, cover, stage, flanks, formation):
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
    if stage:
        boss = session._arc_combat.game.units["crystalline_boss"]
        assert ("Colossus" in boss.name) == (stage == "complete")
    check_scenery_battle(session, view, expected, flanks, cover, formation=formation, underwater=True)


def test_other_dives_keep_the_open_arena():
    assert not regional_obstacles("encounter.bmsb.0909_maelstrom")
