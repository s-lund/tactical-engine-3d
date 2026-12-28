"""Every regional battle starts, ends in victory, and leaves a campaign that still loads.

One run per encounter covers the faults that used to sit in single regions: creature IDs that
did not exist, a settlement that rejected its own new slice, monsters with a Fighter's kit,
heroes left at 0 Hit Points, turns that crash, and saved values the campaign record refuses.

Rules: Playing the Game -> Damage and Healing -> Dropping to 0 Hit Points (pp. 17-18) and
Monsters (pp. 254-364), rules/SRD_CC_v5.2.pdf. See repo-root NOTICE.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from regional_fix_helpers import SPEC_ARCS, assert_saves_and_loads, encounter_specs, enter, launch, let_foes_act, win
from test_regional_downed_recovery import _assert_awake_and_standing, _down_unit

ENCOUNTERS = [(arc, eid) for arc in SPEC_ARCS for eid in encounter_specs(arc)]


@pytest.mark.parametrize(("arc", "encounter_id"), ENCOUNTERS, ids=[e for _, e in ENCOUNTERS])
def test_encounter_launches_wins_and_saves(tmp_path: Path, arc: str, encounter_id: str) -> None:
    session = enter(tmp_path, arc)
    game = launch(session, arc, encounter_id)

    foes = [u for u in game.units.values() if u.controller == "ai"]
    assert len(foes) == len(encounter_specs(arc)[encounter_id]["enemies"])
    for foe in foes:
        assert foe.origin_feat != "savage_attacker", foe.name
        assert "second_wind" not in foe.granted_abilities, foe.name
        assert not foe.class_kit, foe.name

    # Two rounds in which every foe takes its own turn: a crash inside a bite or a turn plan
    # shows only here.
    names = {foe.name for foe in foes}
    let_foes_act(game)
    assert any(e.actor in names and e.damage for e in game.combat_log), "No foe did any damage."

    _down_unit(game.units["hero-fighter"], failures=2)
    _down_unit(game.units["hero-rogue"], dead=True)
    win(session, game)

    _assert_awake_and_standing(session, ["hero-fighter"])
    assert session.state.party.units["hero-fighter"].hp == 1
    rogue = session.state.party.units["hero-rogue"]
    assert rogue.dead and rogue.hp == 0, "Victory is not resurrection."
    assert_saves_and_loads(session)
