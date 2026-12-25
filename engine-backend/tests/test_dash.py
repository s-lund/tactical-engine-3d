from __future__ import annotations

import pytest

from combat import apply_kind_stats
from game import GameSession, _hero
from models import (
    DashAction,
    EndTurnAction,
    MoveAction,
    SelectAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)


def _bare_session() -> GameSession:
    session = GameSession()
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    return session


def _goblin(unit_id: str, x: int, y: int) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def test_dash_adds_speed_after_walking_and_recomputes_reachable() -> None:
    """Playing the Game → Actions → Dash and Combat → Your Turn in rules/SRD_CC_v5.2.pdf."""
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 10), "N")
    session.units = {fighter.id: fighter}

    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(
        MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=8))
    )
    after_walk = session.apply(SettleMoveAction())
    walked_fighter = next(unit for unit in after_walk.units if unit.id == fighter.id)
    assert walked_fighter.movement_remaining == 4.0
    assert (5, 0) not in {
        (tile.x, tile.y) for tile in after_walk.reachable_tiles
    }

    after_dash = session.apply(DashAction(unit_id="fighter-1"))
    dashed_fighter = next(unit for unit in after_dash.units if unit.id == fighter.id)
    assert dashed_fighter.movement_remaining == 10.0
    assert dashed_fighter.movement_max == 6.0
    assert dashed_fighter.action_available is False
    assert after_dash.move_info is not None
    assert after_dash.move_info.maximum == 6.0
    assert len(after_dash.reachable_tiles) > len(after_walk.reachable_tiles)
    assert (5, 0) in {(tile.x, tile.y) for tile in after_dash.reachable_tiles}

    session.apply(
        MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=0))
    )
    after_long_walk = session.apply(SettleMoveAction())
    moved_fighter = next(unit for unit in after_long_walk.units if unit.id == fighter.id)
    assert (moved_fighter.position.x, moved_fighter.position.y) == (5, 0)
    assert moved_fighter.movement_remaining == 2.0
    assert moved_fighter.movement_max == 6.0


def test_dash_spends_action_and_disables_attack_with_english_reason() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))

    state = session.apply(DashAction(unit_id="fighter-1"))
    attack = next(item for item in state.combat_actions if item.group == "attack")
    dash = next(item for item in state.combat_actions if item.group == "dash")
    assert attack.enabled is False
    assert attack.reason == "You already used your Action this turn."
    assert dash.enabled is False
    assert dash.reason == "You already used your Action this turn."


def test_second_dash_fails_after_action_is_spent() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    session.units = {fighter.id: fighter}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(DashAction(unit_id="fighter-1"))

    with pytest.raises(
        ValueError,
        match=r"You already used your Action this turn\.",
    ):
        session.apply(DashAction(unit_id="fighter-1"))


def test_enemy_end_turn_does_not_require_dash() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (0, 14), "N")
    goblin = _goblin("spear-1", 14, 0)
    session.units = {fighter.id: fighter, goblin.id: goblin}

    state = session.apply(EndTurnAction())

    assert state.active_side == "enemy"
    assert state.playback is not None
    assert state.playback.kind == "move"
    assert state.playback.unit_id == "spear-1"
