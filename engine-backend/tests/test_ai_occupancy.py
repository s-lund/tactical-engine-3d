"""AI chase must not end a move stacked on another creature."""

from __future__ import annotations

from ai import chase_to_shot, chase_unit
from combat import apply_kind_stats
from game import GameSession, PendingMove, _hero
from grid import Grid
from models import (
    EndTurnAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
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


def _ai(unit_id: str, kind: str, x: int, y: int, *, name: str) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=name,
            kind=kind,  # type: ignore[arg-type]
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def _drain_enemy_turn(session: GameSession) -> None:
    while session._pending is not None:
        if isinstance(session._pending, PendingMove):
            session.apply(SettleMoveAction())
            continue
        session.apply(SettleCombatAction())


def test_chase_does_not_end_on_ally_when_budget_lands_there() -> None:
    """Speed-6 prefix of the straight chase lands on the ally at (7, 8)."""
    grid = Grid(15, 15)
    hunter = _ai("skeleton-1", "skeleton", 7, 2, name="Skeleton")
    prey = _hero("fighter-1", "Fighter", "fighter", (7, 14), "N")
    ally_tile = (7, 8)
    walked = chase_unit(
        grid,
        hunter,
        prey,
        blocked=set(),
        no_stand={ally_tile},
    )
    assert walked is not None
    assert walked.path[-1] == (7, 7)


def test_chase_may_pass_through_ally_and_keep_going() -> None:
    grid = Grid(15, 15)
    hunter = _ai("skeleton-1", "skeleton", 7, 2, name="Skeleton")
    hunter.movement_remaining = 8.0
    prey = _hero("fighter-1", "Fighter", "fighter", (7, 14), "N")
    ally_tile = (7, 8)
    walked = chase_unit(
        grid,
        hunter,
        prey,
        blocked=set(),
        no_stand={ally_tile},
    )
    assert walked is not None
    assert ally_tile in walked.path
    assert walked.path[-1] == (7, 10)


def test_chase_to_shot_does_not_end_on_ally() -> None:
    grid = Grid(15, 15)
    hunter = _ai("shaman-1", "goblin_shaman", 7, 0, name="Goblin shaman")
    prey = _hero("fighter-1", "Fighter", "fighter", (7, 14), "N")
    ally = _ai("spear-1", "goblin_spear", 7, 8, name="Goblin spear")
    walked = chase_to_shot(
        grid,
        hunter,
        prey,
        blocked=set(),
        units=[hunter, prey, ally],
        no_stand={(7, 8)},
    )
    assert walked is not None
    assert walked.path[-1] != (7, 8)


def test_two_melee_ai_do_not_finish_stacked() -> None:
    """Skeleton behind a goblin: Speed 6 would land on the goblin's tile."""
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 14), "N")
    goblin = _ai("spear-1", "goblin_spear", 7, 8, name="Goblin spear")
    skeleton = _ai("skeleton-1", "skeleton", 7, 2, name="Skeleton")
    session.units = {
        fighter.id: fighter,
        goblin.id: goblin,
        skeleton.id: skeleton,
    }

    session.apply(EndTurnAction())
    _drain_enemy_turn(session)

    occupied: dict[tuple[int, int], str] = {}
    for unit in session.units.values():
        if unit.controller == "scenery":
            continue
        for cell in unit.occupied_cells():
            previous = occupied.get(cell)
            assert previous is None, f"{unit.id} stacked on {previous} at {cell}"
            occupied[cell] = unit.id
    assert (skeleton.position.x, skeleton.position.y) == (7, 7)
    assert (goblin.position.x, goblin.position.y) != (7, 7)
