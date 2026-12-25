"""Spell Descriptions → Move Earth, rules/SRD_CC_v5.2.pdf p. 151."""
import random
from dataclasses import replace

import pytest

from game import GameSession
from models import CastAction, DecideAction, Vec2, Vec3
from srd.abilities import ABILITIES
from srd.spells_l4_l6.move_earth import FOLLOWUP_ID, MOVE_EARTH_ID, PRESETS


def _session():
    game = GameSession(rng=random.Random(107))
    game.reset()
    game.deployment_pending = game.show_deployment_zone = False
    caster = next(u for u in game.units.values() if u.controller == "player")
    caster.class_kit = "wizard"
    caster.class_level = 11
    caster.position = Vec3(x=1, y=1, z=0)
    caster.spell_slots_6 = 1
    caster.granted_abilities.append(MOVE_EARTH_ID)
    game.move_earth_surface = "dirt"
    game.active_unit_id = game.selected_unit_id = caster.id
    return game, caster.id


def _cast(game, uid, choice, *, spell=MOVE_EARTH_ID, x=3):
    game.apply(CastAction(unit_id=uid, ability_id=spell, target=Vec2(x=x, y=3), confirm=True))
    decision = game.pending_decision
    assert decision is not None
    game.apply(DecideAction(decision_id=decision.id, option_id=choice))
    return game.units[uid]


def _advance(game, uid, rounds):
    for _ in range(rounds):
        game._tick_concentration("player", unit_id=uid)


@pytest.mark.parametrize("preset", PRESETS)
def test_move_earth_commits_only_after_ten_minutes(preset):
    game, uid = _session()
    caster = _cast(game, uid, preset)
    assert caster.spell_slots_6 == 0 and not caster.action_available
    assert caster.concentration_rounds_left == 1200
    _advance(game, uid, 99)
    assert not game.move_earth_changes
    _advance(game, uid, 1)
    assert len(game.move_earth_changes) == 1
    assert game.move_earth_changes[0]["preset"] == preset
    assert MOVE_EARTH_ID not in caster.spell_modifiers
    assert caster.concentration_rounds_left == 1100
    game._end_concentration(uid)
    assert len(game.move_earth_changes) == 1
    game.reset()
    assert not game.move_earth_changes and not game.move_earth_heights


def test_move_earth_next_area_and_interruption():
    game, uid = _session()
    _cast(game, uid, "raise")
    _advance(game, uid, 99)
    with pytest.raises(ValueError):
        _cast(game, uid, "lower", spell=FOLLOWUP_ID, x=8)
    _advance(game, uid, 1)
    caster = _cast(game, uid, "lower", spell=FOLLOWUP_ID, x=8)
    assert caster.spell_slots_6 == 0 and caster.concentration_rounds_left == 1100
    _advance(game, uid, 99)
    game._end_concentration(uid)
    _advance(game, uid, 1)
    assert MOVE_EARTH_ID not in caster.spell_modifiers
    assert [change["preset"] for change in game.move_earth_changes] == ["raise"]


def test_move_earth_preview_cancel_and_stone_rejection():
    game, uid = _session()
    ability = ABILITIES[MOVE_EARTH_ID]
    cells, targets = game._c5_l4_l6_area_preview(game.units[uid], ability, Vec2(x=3, y=3))
    assert (3, 3) in cells and not targets
    caster = _cast(game, uid, "skip")
    assert caster.action_available and caster.spell_slots_6 == 1
    assert not caster.concentrating_ability
    game.move_earth_surface = "stone"
    assert game._c5_l4_l6_valid_area_origins(caster, ability) == []
    with pytest.raises(ValueError):
        _cast(game, uid, "raise")
    assert game.units[uid].action_available and game.units[uid].spell_slots_6 == 1


def test_last_interval_finishes_before_expiry():
    game, uid = _session()
    _cast(game, uid, "raise")
    _advance(game, uid, 1100)
    caster = _cast(game, uid, "lower", spell=FOLLOWUP_ID, x=8)
    _advance(game, uid, 100)
    assert not caster.concentrating_ability
    assert [change["preset"] for change in game.move_earth_changes] == ["raise", "lower"]
    assert game.move_earth_heights[8, 3] == -10
    game.clear_arena()
    assert not game.move_earth_changes and not game.move_earth_heights


def test_missing_slot_and_out_of_range_never_spend():
    game, uid = _session()
    game.units[uid].spell_slots_6 = 0
    with pytest.raises(ValueError):
        _cast(game, uid, "raise")
    assert game.units[uid].action_available
    game.units[uid].spell_slots_6 = 1
    game.grid = replace(game.grid, width=40)
    with pytest.raises(ValueError):
        _cast(game, uid, "raise", x=23)
    assert game.units[uid].action_available and game.units[uid].spell_slots_6 == 1
