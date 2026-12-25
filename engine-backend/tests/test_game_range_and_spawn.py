from __future__ import annotations

from combat import apply_kind_stats
from game import GRID_SIZE, GameSession, _hero, _scenery_prop
from models import AttackAction, SelectAction, Unit, Vec3
from srd.sheets import SHEETS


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


def test_select_reachable_stops_at_full_scenery_wall() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    wall = [
        _scenery_prop(f"wall-{x}", "Bush", "round_shrub", (x, 8))
        for x in range(GRID_SIZE)
    ]
    goblin = apply_kind_stats(
        Unit(
            id="spear-1",
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=7, y=4, z=0),
            facing="S",
            movement_max=5.0,
            movement_remaining=5.0,
        )
    )
    session.units = {
        fighter.id: fighter,
        goblin.id: goblin,
        **{bush.id: bush for bush in wall},
    }
    state = session.apply(SelectAction(unit_id="fighter-1"))
    assert all(tile.y > 8 for tile in state.reachable_tiles)
    assert all(tile.y > 8 for tile in state.strike_tiles)
    assert state.attackable_unit_ids == []


def test_cannot_attack_through_scenery_corner() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    bush = _scenery_prop("round-shrub-1", "Round shrub", "round_shrub", (6, 5))
    goblin = apply_kind_stats(
        Unit(
            id="spear-1",
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=6, y=4, z=0),
            facing="S",
            movement_max=5.0,
            movement_remaining=5.0,
        )
    )
    session.units = {
        fighter.id: fighter,
        bush.id: bush,
        goblin.id: goblin,
    }
    state = session.apply(SelectAction(unit_id="fighter-1"))
    assert state.attackable_unit_ids == []
    try:
        session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
        raise AssertionError("diagonal attack through a bush corner should fail")
    except ValueError as exc:
        assert "Cannot attack" in str(exc)


def test_orthogonal_melee_with_nearby_bush_is_allowed() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    bush = _scenery_prop("round-shrub-1", "Round shrub", "round_shrub", (6, 5))
    goblin = apply_kind_stats(
        Unit(
            id="spear-1",
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=5, y=4, z=0),
            facing="S",
            movement_max=5.0,
            movement_remaining=5.0,
        )
    )
    session.units = {
        fighter.id: fighter,
        bush.id: bush,
        goblin.id: goblin,
    }
    state = session.apply(SelectAction(unit_id="fighter-1"))
    assert [item.unit_id for item in state.attackable_unit_ids] == ["spear-1"]


def test_default_init_goblins_scatter_on_north_half() -> None:
    session = GameSession()
    state = session.reset()
    zone = {(tile.x, tile.y) for tile in state.deployment_tiles}
    assert zone == {(x, y) for x in range(6, 9) for y in range(12, 15)}
    goblins = [
        unit
        for unit in state.units
        if unit.controller == "ai" and unit.kind.startswith("goblin_")
    ]
    assert len(goblins) == 6
    positions = [(unit.position.x, unit.position.y) for unit in goblins]
    assert len(set(positions)) == 6
    assert all(y <= 6 for _x, y in positions)
    assert zone.isdisjoint(positions)
    scenery = [unit for unit in state.units if unit.controller == "scenery"]
    assert all((u.position.x, u.position.y) not in zone for u in scenery)
    assert all(
        cell not in zone for u in scenery for cell in u.occupied_cells()
    )
    assert all(unit.facing == "S" for unit in goblins)
    heroes = [unit for unit in state.units if unit.controller == "player"]
    assert {unit.id for unit in heroes} == {
        "fighter-1",
        "mage-1",
        "cleric-1",
        "rogue-1",
    }
    rogue = next(unit for unit in heroes if unit.id == "rogue-1")
    assert rogue.kind == "elf_rogue"
    assert (rogue.position.x, rogue.position.y) == (7, 13)
    xs = [p[0] for p in positions]
    assert max(xs) - min(xs) >= 4


def test_default_init_spawns_three_skeletons_with_goblins() -> None:
    session = GameSession()
    state = session.reset()
    zone = {(tile.x, tile.y) for tile in state.deployment_tiles}
    sheet = SHEETS["skeleton"]
    assert sheet.attack is not None
    skeletons = [unit for unit in state.units if unit.kind == "skeleton"]
    goblins = [
        unit
        for unit in state.units
        if unit.controller == "ai" and unit.kind.startswith("goblin_")
    ]
    assert len(skeletons) == 3
    assert {unit.id for unit in skeletons} == {
        "skeleton-1",
        "skeleton-2",
        "skeleton-3",
    }
    assert len(goblins) == 6
    positions = [(unit.position.x, unit.position.y) for unit in skeletons]
    goblin_positions = {(unit.position.x, unit.position.y) for unit in goblins}
    assert len(set(positions)) == 3
    assert goblin_positions.isdisjoint(positions)
    assert zone.isdisjoint(positions)
    assert all(y <= 6 for _x, y in positions)
    for unit in skeletons:
        assert unit.controller == "ai"
        assert unit.hp_max == sheet.hp_max
        assert unit.hp == sheet.hp_max
        assert unit.armor_class == sheet.armor_class
        assert unit.attack_name == sheet.attack.name
        assert unit.attack_bonus == sheet.attack.attack_bonus
        assert unit.damage_dice == sheet.attack.damage_dice
        assert unit.damage_die == sheet.attack.damage_die
        assert unit.damage_modifier == sheet.attack.damage_modifier
        assert unit.damage_type == sheet.attack.damage_type
        assert unit.facing == "S"


def test_two_by_two_boulder_blocks_all_four_tiles() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 8), "N")
    boulder = _scenery_prop(
        "huge-boulder-1",
        "Huge boulder",
        "huge_boulder",
        (6, 8),
        footprint=(2, 2),
    )
    session.units = {fighter.id: fighter, boulder.id: boulder}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    blocked = {(6, 8), (7, 8), (6, 9), (7, 9)}
    reached = {(tile.x, tile.y) for tile in state.reachable_tiles}
    assert boulder.occupied_cells() == [
        (6, 8),
        (7, 8),
        (6, 9),
        (7, 9),
    ]
    assert blocked.isdisjoint(reached)


def test_default_init_spawns_stones() -> None:
    session = GameSession()
    state = session.reset()
    scenery = {unit.kind: unit for unit in state.units if unit.controller == "scenery"}
    assert scenery["mossy_cobble"].footprint_w == 1
    assert scenery["cracked_menhir"].footprint_w == 1
    boulder = scenery["huge_boulder"]
    assert (boulder.footprint_w, boulder.footprint_h) == (2, 2)
    assert len(boulder.occupied_cells()) == 4
    zone = {(tile.x, tile.y) for tile in state.deployment_tiles}
    assert zone.isdisjoint(set(boulder.occupied_cells()))


def test_default_init_spawns_trees() -> None:
    session = GameSession()
    state = session.reset()
    scenery = {unit.kind: unit for unit in state.units if unit.controller == "scenery"}
    zone = {(tile.x, tile.y) for tile in state.deployment_tiles}
    oak = scenery["oak_tree"]
    assert (oak.footprint_w, oak.footprint_h) == (2, 2)
    assert len(oak.occupied_cells()) == 4
    birch = scenery["birch_tree"]
    pine = scenery["pine_tree"]
    assert (birch.footprint_w, birch.footprint_h) == (1, 1)
    assert (pine.footprint_w, pine.footprint_h) == (1, 1)
    assert zone.isdisjoint(set(oak.occupied_cells()))
    assert (birch.position.x, birch.position.y) not in zone
    assert (pine.position.x, pine.position.y) not in zone


def test_select_paths_through_ally_but_cannot_end_stacked() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    mage = _hero("mage-1", "Mage", "mage", (5, 4), "N")
    session.units = {fighter.id: fighter, mage.id: mage}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    reached = {(tile.x, tile.y) for tile in state.reachable_tiles}
    assert (5, 4) not in reached
    assert (5, 3) in reached
