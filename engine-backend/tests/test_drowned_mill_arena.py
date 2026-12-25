from __future__ import annotations

from adventure.arena import load_encounter
from adventure.loader import load_drowned_mill
from game import GameSession
from models import EscapeAction, SelectAction
from srd.dice import ScriptedRng


def _party_hp() -> dict[str, tuple[int, int]]:
    return {
        "fighter-1": (12, 12),
        "mage-1": (8, 8),
        "cleric-1": (10, 10),
        "rogue-1": (10, 10),
    }


def test_dogs_and_bandits_are_different_arenas() -> None:
    ir = load_drowned_mill()
    dogs = GameSession(rng=ScriptedRng([20] * 32))
    bandits = GameSession(rng=ScriptedRng([20] * 32))
    load_encounter(
        dogs, ir.encounter("encounter.dogs"), party_hp=_party_hp(), water_depth="ankle"
    )
    load_encounter(
        bandits,
        ir.encounter("encounter.bandits"),
        party_hp=_party_hp(),
        water_depth="waist",
    )
    assert (dogs.grid.width, dogs.grid.height) == (8, 8)
    assert (bandits.grid.width, bandits.grid.height) == (12, 10)
    assert dogs.ai_policy == "chase"
    assert bandits.ai_policy == "hold_and_shoot"
    assert bandits.surrender_trigger == "one_combatant_down"
    assert len(dogs.elevation_tiles) == 4
    assert len(bandits.elevation_tiles) == 24
    assert len(bandits.cover_tiles) == 4
    sack_kinds = {
        unit.kind for unit in bandits.units.values() if unit.id.startswith("sacks-")
    }
    assert sack_kinds == {"grain_sacks"}
    assert not dogs.cover_tiles
    dog_kinds = {unit.kind for unit in dogs.units.values() if unit.controller == "ai"}
    bandit_kinds = {
        unit.kind for unit in bandits.units.values() if unit.controller == "ai"
    }
    assert dog_kinds == {
        "scavenger_dog",
        "scavenger_dog_lean",
        "scavenger_dog_brindle",
    }
    assert bandit_kinds == {"river_bandit"}
    dog = next(unit for unit in dogs.units.values() if unit.kind == "scavenger_dog")
    bandit = next(
        unit for unit in bandits.units.values() if unit.kind == "river_bandit"
    )
    assert dog.attack_kind == "melee"
    assert bandit.attack_kind == "ranged_weapon"
    assert dogs.water_tiles
    assert bandits.water_tiles


def test_undertow_is_in_arena_vocabulary() -> None:
    ir = load_drowned_mill()
    session = GameSession(rng=ScriptedRng([20, 1] + [10] * 16))
    load_encounter(
        session,
        ir.encounter("encounter.kessel"),
        party_hp=_party_hp(),
        water_depth="chest",
    )
    kessel = session.units["kessel-1"]
    fighter = session.units["fighter-1"]
    fighter.position = fighter.position.model_copy(
        update={"x": 4, "y": 6}
    )
    assert (fighter.position.x, fighter.position.y) in session.water_tiles
    pending = session._try_queue_undertow(kessel, [fighter])
    assert pending is not None
    assert pending.attack_name == "Undertow"
    assert pending.defender_origin is not None
    assert (pending.defender_origin.x,pending.defender_origin.y)==(4,6)
    session._pending=pending
    assert session.to_state().playback.defender_origin==pending.defender_origin
    assert next(u for u in session.to_state().units if u.id==fighter.id).submerged
    session._pending=None
    assert session.undertow_remaining == 0
    assert "restrained" in fighter.conditions
    assert "drowning" in fighter.conditions
    selected = session.apply(SelectAction(unit_id="fighter-1"))
    assert any(a.id == 'escape' and a.enabled for a in selected.combat_actions)
    state = session.apply(EscapeAction(unit_id="fighter-1"))
    fighter = state.units[next(i for i, u in enumerate(state.units) if u.id == "fighter-1")]
    # Nat 20 vs a d20; ScriptedRng still has 20s so the fighter wins.
    assert "restrained" not in fighter.conditions
    assert not any(a.id == 'escape' for a in state.combat_actions)
