from __future__ import annotations

from adventure.world import WorldSession
from game import GameSession
from srd.dice import ScriptedRng


def test_sandbox_party_roster_matches_formation() -> None:
    state = GameSession().reset()
    assert [member.id for member in state.party] == [
        "fighter-1",
        "mage-1",
        "cleric-1",
        "rogue-1",
    ]
    assert [member.kind for member in state.party] == [
        "fighter",
        "mage",
        "cleric",
        "elf_rogue",
    ]
    assert all(member.hp == member.hp_max for member in state.party)
    assert all(member.downed is False for member in state.party)


def test_explore_party_survives_empty_arena() -> None:
    world = WorldSession(rng=ScriptedRng([20] * 20))
    state = world.to_state()
    assert state.mode == "explore"
    assert state.units == []
    assert [member.id for member in state.party] == [
        "fighter-1",
        "mage-1",
        "cleric-1",
        "rogue-1",
    ]
    assert all(member.hp == member.hp_max > 0 for member in state.party)
