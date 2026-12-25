from __future__ import annotations

from combat import (
    apply_kind_stats,
    has_ranged_disadvantage,
    hit_chance,
    overshoot_tile,
)
from game import GameSession, _hero, _scenery_prop
from los import has_los, occluder_cells
from models import AttackAction, EndTurnAction, SelectAction, SettleCombatAction, Unit, Vec3
from models import ArmAction, CastAction
from srd.attack import estimated_hit_chance
from srd.dice import ScriptedRng


def _bare_session(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [12, 6, 6, 1, 1]))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    return session


def _goblin(
    unit_id: str, kind: str, x: int, y: int, *, facing: str = "S"
) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=unit_id,
            kind=kind,  # type: ignore[arg-type]
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing=facing,  # type: ignore[arg-type]
            movement_max=5.0,
            movement_remaining=5.0,
        )
    )


def test_overshoot_is_one_chebyshev_tile_along_vector() -> None:
    assert overshoot_tile((7, 12), (7, 6)) == (7, 5)
    assert overshoot_tile((5, 5), (8, 8)) == (9, 9)
    assert overshoot_tile((0, 0), (6, 2)) == (7, 2)
    assert overshoot_tile((2, 2), (0, 2)) == (-1, 2)


def test_empty_occluders_have_los() -> None:
    assert has_los((0, 0), (5, 0), set())


def test_cardinal_creature_does_not_supply_total_cover() -> None:
    blocker = _goblin("block-1", "goblin_spear", 2, 0)
    cells = occluder_cells([blocker], "mage-1", "spear-1")
    assert (2, 0) not in cells
    assert has_los((0, 0), (4, 0), cells)


def test_edge_peek_around_a_body_allows_los() -> None:
    blocker = _goblin("block-1", "goblin_spear", 1, 0)
    cells = occluder_cells([blocker], "mage-1", "spear-1")
    assert has_los((0, 0), (2, 1), cells)


def test_bushes_are_not_occluders() -> None:
    bush = _scenery_prop("round-shrub-1", "Round shrub", "round_shrub", (2, 0))
    cells = occluder_cells([bush], "mage-1", "spear-1")
    assert cells == set()
    assert has_los((0, 0), (4, 0), cells)


def test_two_by_two_tree_blocks_a_shot_through_its_footprint() -> None:
    tree = _scenery_prop(
        "oak-tree-1", "Oak", "oak_tree", (2, 0), footprint=(2, 2)
    )
    cells = occluder_cells([tree], "mage-1", "spear-1")
    assert cells == {(2, 0), (3, 0), (2, 1), (3, 1)}
    assert not has_los((0, 0), (5, 0), cells)


def test_mage_can_attack_chebyshev_6_with_los() -> None:
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    goblin = _goblin("spear-1", "goblin_spear", 7, 6)
    session.units = {mage.id: mage, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(ArmAction(unit_id="mage-1", action_id="fire_bolt"))
    assert [item.unit_id for item in state.attackable_unit_ids] == ["spear-1"]
    attacked = session.apply(
        CastAction(unit_id="mage-1", ability_id="fire_bolt", target_id="spear-1")
    )
    playback = attacked.playback
    assert playback is not None
    assert playback.kind == "combat"
    assert playback.delivery == "projectile"
    assert playback.projectile is not None
    assert playback.projectile.style == "orb"
    assert playback.projectile.asset == "fire_bolt"
    assert (playback.projectile.origin.x, playback.projectile.origin.y) == (7, 12)
    assert (playback.projectile.target.x, playback.projectile.target.y) == (7, 6)
    assert (playback.projectile.miss_end.x, playback.projectile.miss_end.y) == (
        7,
        5,
    )


def test_mage_fire_bolt_reaches_chebyshev_7() -> None:
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    goblin = _goblin("spear-1", "goblin_spear", 7, 5)
    session.units = {mage.id: mage, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(ArmAction(unit_id="mage-1", action_id="fire_bolt"))
    assert [item.unit_id for item in state.attackable_unit_ids] == ["spear-1"]


def test_adjacent_enemy_gives_fire_bolt_disadvantage_and_keeps_lower_d20() -> None:
    """SRD 5.2 Playing the Game → Ranged Attacks in Close Combat."""
    session = _bare_session([18, 10, 6])
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    goblin = _goblin("spear-1", "goblin_spear", 7, 11)
    session.units = {mage.id: mage, goblin.id: goblin}

    session.apply(SelectAction(unit_id="mage-1"))
    attacked = session.apply(
        CastAction(unit_id="mage-1", ability_id="fire_bolt", target_id="spear-1")
    )

    playback = attacked.playback
    assert playback is not None and playback.kind == "combat"
    assert playback.d20 == 10
    assert playback.d20_total == 15
    assert playback.disadvantage is True
    assert playback.outcome == "hit"
    assert playback.damage == 6
    assert session.combat_log[0].disadvantage is True
    assert session.combat_log[0].d20_other == 18
    assert session.combat_log[0].text == (
        "Mage casts Fire Bolt at spear-1 — hit\n"
        "2d20 10/18 keep 10 +5 (INT +3, PB +2) = 15 vs AC 15"
        " · Disadvantage (enemy within 5 ft)"
    )


def test_fire_bolt_without_adjacent_enemy_uses_one_d20() -> None:
    """SRD 5.2 Playing the Game → Ranged Attacks in Close Combat."""
    session = _bare_session([18, 10])
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    goblin = _goblin("spear-1", "goblin_spear", 7, 10)
    session.units = {mage.id: mage, goblin.id: goblin}

    session.apply(SelectAction(unit_id="mage-1"))
    attacked = session.apply(
        CastAction(unit_id="mage-1", ability_id="fire_bolt", target_id="spear-1")
    )

    playback = attacked.playback
    assert playback is not None and playback.kind == "combat"
    assert playback.d20 == 18
    assert playback.disadvantage is False
    assert playback.outcome == "hit"
    assert playback.damage == 10


def test_adjacent_fighter_greatsword_stays_a_normal_single_roll() -> None:
    """SRD 5.2 Playing the Game → Ranged Attacks in Close Combat."""
    session = _bare_session([18, 6, 5, 1, 1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}

    session.apply(SelectAction(unit_id="fighter-1"))
    attacked = session.apply(
        AttackAction(unit_id="fighter-1", target_id="spear-1")
    )

    playback = attacked.playback
    assert playback is not None and playback.kind == "combat"
    assert playback.d20 == 18
    assert playback.disadvantage is False
    assert playback.outcome == "hit"
    assert playback.damage == 6 + 5 + 3


def test_hud_hit_chance_drops_when_adjacent_enemy_is_active() -> None:
    """SRD 5.2 Playing the Game → Ranged Attacks in Close Combat."""
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    goblin = _goblin("spear-1", "goblin_spear", 7, 11)
    session.units = {mage.id: mage, goblin.id: goblin}

    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(ArmAction(unit_id="mage-1", action_id="fire_bolt"))
    listed = next(
        item for item in state.attackable_unit_ids if item.unit_id == "spear-1"
    )
    normal = estimated_hit_chance(mage.attack_bonus, goblin.armor_class)
    disadvantaged = estimated_hit_chance(
        mage.attack_bonus,
        goblin.armor_class,
        disadvantage=True,
    )

    assert listed.hit_chance == hit_chance(mage, goblin, [mage, goblin])
    assert listed.hit_chance == disadvantaged
    assert listed.hit_chance < normal
    assert listed.disadvantage is True


def test_only_living_hostiles_trigger_ranged_disadvantage() -> None:
    """SRD 5.2 Playing the Game → Ranged Attacks in Close Combat."""
    mage = _hero("mage-1", "Mage", "mage", (5, 5), "N")
    ally = _hero("fighter-1", "Fighter", "fighter", (6, 5), "N")
    scenery = _scenery_prop(
        "round-shrub-1", "Round shrub", "round_shrub", (4, 5)
    )
    downed = _goblin("downed-1", "goblin_spear", 5, 6)
    downed.hp = 0
    downed.conditions.append("downed")
    surrendered = _goblin("surrendered-1", "goblin_spear", 4, 6)
    surrendered.surrendered = True

    nearby_non_hostiles = [mage, ally, scenery, downed, surrendered]
    assert not has_ranged_disadvantage(mage, nearby_non_hostiles)

    enemy = _goblin("active-1", "goblin_spear", 6, 6)
    assert has_ranged_disadvantage(mage, [*nearby_non_hostiles, enemy])


def test_shaman_starry_wisp_cannot_reach_chebyshev_13() -> None:
    from combat import can_attack_target
    from grid import Grid

    mage = _hero("mage-1", "Mage", "mage", (0, 14), "N")
    shaman = _goblin("shaman-1", "goblin_shaman", 0, 1)
    grid = Grid(15, 15)
    occupied = {(0, 14), (0, 1)}
    assert not can_attack_target(
        grid, shaman, mage, occupied, [mage, shaman]
    )
    shaman.position = Vec3(x=0, y=2, z=0)
    occupied = {(0, 14), (0, 2)}
    assert can_attack_target(grid, shaman, mage, occupied, [mage, shaman])


def test_mage_shot_receives_half_cover_from_intervening_body() -> None:
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (4, 8), "N")
    cover = _hero("cleric-1", "Cleric", "cleric", (4, 6), "N")
    goblin = _goblin("spear-1", "goblin_spear", 4, 4)
    session.units = {mage.id: mage, cover.id: cover, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(ArmAction(unit_id="mage-1", action_id="fire_bolt"))
    assert [item.unit_id for item in state.attackable_unit_ids] == [goblin.id]
    assert state.attackable_unit_ids[0].target_ac == goblin.armor_class + 2


def test_mage_shot_ignores_bushes() -> None:
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (4, 8), "N")
    bush = _scenery_prop("round-shrub-1", "Round shrub", "round_shrub", (4, 6))
    goblin = _goblin("spear-1", "goblin_spear", 4, 4)
    session.units = {mage.id: mage, bush.id: bush, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(ArmAction(unit_id="mage-1", action_id="fire_bolt"))
    assert [item.unit_id for item in state.attackable_unit_ids] == ["spear-1"]


def test_mage_shot_blocked_by_tree() -> None:
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (4, 8), "N")
    tree = _scenery_prop(
        "oak-tree-1", "Oak", "oak_tree", (4, 6), footprint=(2, 2)
    )
    goblin = _goblin("spear-1", "goblin_spear", 4, 4)
    session.units = {mage.id: mage, tree.id: tree, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(ArmAction(unit_id="mage-1", action_id="fire_bolt"))
    assert state.attackable_unit_ids == []


def test_fighter_melee_unchanged_not_ranged() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    goblin = _goblin("spear-1", "goblin_spear", 7, 6)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    assert state.attackable_unit_ids == []


def test_fighter_melee_playback_has_no_projectile() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    attacked = session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    playback = attacked.playback
    assert playback is not None
    assert playback.kind == "combat"
    assert playback.delivery == "melee"
    assert playback.projectile is None


def test_shaman_shoots_without_closing_to_melee() -> None:
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    shaman = _goblin("shaman-1", "goblin_shaman", 7, 8)
    session.units = {mage.id: mage, shaman.id: shaman}
    state = session.apply(EndTurnAction())
    playback = state.playback
    assert playback is not None
    assert playback.kind == "combat"
    assert playback.attacker_id == "shaman-1"
    assert playback.delivery == "projectile"
    assert shaman.position.x == 7 and shaman.position.y == 8


def test_shaman_walks_toward_a_shot_tile_when_out_of_range() -> None:
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (0, 14), "N")
    shaman = _goblin("shaman-1", "goblin_shaman", 14, 0)
    session.units = {mage.id: mage, shaman.id: shaman}
    state = session.apply(EndTurnAction())
    playback = state.playback
    assert playback is not None
    assert playback.kind == "move"
    assert playback.unit_id == "shaman-1"
    dest = playback.path[-1]
    dist = max(abs(dest.x - 0), abs(dest.y - 14))
    start_dist = max(abs(14 - 0), abs(0 - 14))
    assert dist < start_dist


def test_settle_combat_clears_projectile_playback() -> None:
    session = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    goblin = _goblin("spear-1", "goblin_spear", 7, 10)
    goblin.hp = 1
    goblin.hp_max = 1
    session.units = {mage.id: mage, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    session.apply(CastAction(unit_id="mage-1", ability_id="fire_bolt", target_id="spear-1"))
    settled = session.apply(SettleCombatAction())
    assert settled.playback is None
    spear = next(unit for unit in settled.units if unit.id == "spear-1")
    assert spear.hp == 0
    assert "downed" in spear.conditions


def test_downed_demo_zeros_fighter_and_spear() -> None:
    session = GameSession()
    session.reset()
    session.place_downed_demo()
    state = session.to_state()
    by_id = {unit.id: unit for unit in state.units}
    assert by_id["fighter-1"].hp == 0
    assert "downed" in by_id["fighter-1"].conditions
    assert by_id["spear-1"].hp == 0
    assert "downed" in by_id["spear-1"].conditions
    assert by_id["mage-1"].hp > 0
    assert state.show_deployment_zone is False
    assert (by_id["fighter-1"].position.x, by_id["fighter-1"].position.y) != (
        by_id["mage-1"].position.x,
        by_id["mage-1"].position.y,
    )


def test_projectile_demo_parks_a_spear_in_mage_los() -> None:
    session = GameSession()
    session.reset()
    session.place_projectile_demo()
    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(ArmAction(unit_id="mage-1", action_id="fire_bolt"))
    assert "spear-1" in {item.unit_id for item in state.attackable_unit_ids}


def test_bandit_demo_spawns_one_short_sword_bandit() -> None:
    session = GameSession()
    session.reset()
    goblin_ids = {unit.id for unit in session.units.values() if unit.controller == "ai"}
    session.place_bandit_demo()
    state = session.to_state()
    by_id = {unit.id: unit for unit in state.units}
    bandit = by_id["bandit-1"]
    assert bandit.kind == "bandit_short_sword"
    assert bandit.attack_name == "Shortsword"
    assert bandit.hp_max == 11
    assert bandit.armor_class == 12
    assert bandit.damage_type == "piercing"
    remaining_goblins = {
        unit.id
        for unit in state.units
        if unit.controller == "ai" and unit.id != "bandit-1"
    }
    assert remaining_goblins == goblin_ids
