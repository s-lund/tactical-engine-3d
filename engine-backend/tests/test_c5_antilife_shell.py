"""Tests for Antilife Shell (Level 5 Abjuration, Druid) — TKT-79.

Canonical source: Spell Descriptions -> Antilife Shell (p. 109),
Classes -> Druid Spell List (p. 44), rules/SRD_CC_v5.2.pdf (SRD 5.2);
attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from game import GameSession
from grid import Grid
from models import CastAction, SettleCombatAction, SettleMoveAction, Unit, Vec3
from srd import spell_access
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.dice import ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.antilife_shell import (
    CLASS_LIST_ENTRIES,
    active_antilife_shell_area,
    antilife_shell_blocked_cells_for,
    antilife_shell_blocks_attack,
)


def _druid(uid: str = "d1", x: int = 5, y: int = 5, *, s5: int = 2) -> Unit:
    u = Unit(
        id=uid,
        name="Sylva",
        kind="woodland_druid",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_kit="druid",
        subclass="circle_of_the_land",
        class_level=9,
        proficiency_bonus=4,
        hp=68,
        hp_max=68,
        armor_class=15,
        strength=10,
        dexterity=14,
        constitution=14,
        intelligence=12,
        wisdom=18,
        charisma=10,
        movement_max=6.0,
        movement_remaining=6.0,
        spellcasting_ability="wisdom",
        granted_abilities=["antilife_shell"],
    )
    set_spell_slots(u, 5, s5)
    return u


def _foe(uid: str, name: str, x: int, y: int, *, creature_type: str = "humanoid") -> Unit:
    return Unit(
        id=uid,
        name=name,
        kind="goblin_spear" if creature_type == "humanoid" else "skeleton",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        class_kit="goblin",
        class_level=5,
        hp=40,
        hp_max=40,
        armor_class=13,
        creature_type=creature_type,
        strength=12,
        dexterity=12,
        constitution=12,
        intelligence=10,
        wisdom=10,
        charisma=10,
        movement_max=6.0,
        movement_remaining=6.0,
    )


def _session(units: list[Unit]) -> GameSession:
    g = GameSession(rng=ScriptedRng([10] * 30))
    g.grid = Grid(width=16, height=12)
    g.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.show_deployment_zone = False
    g.deployment_pending = False
    return g


def _drain(g: GameSession) -> None:
    for _ in range(10):
        st = g.to_state()
        if st.move_playback is not None:
            g.apply(SettleMoveAction(playback_id=st.move_playback.id))
        elif st.playback is not None:
            g.apply(SettleCombatAction(playback_id=st.playback.id))
        else:
            break


def test_antilife_shell_barrier_crossing_and_attack_rules_by_creature_type():
    """AC1: Blocks affected creature crossing & non-Reach melee; exempts Construct/Undead & permits Ranged/Reach/Spells."""
    druid = _druid(x=5, y=5, s5=2)
    humanoid = _foe("h1", "Bandit", 8, 5, creature_type="humanoid")
    construct = _foe("c1", "Animated Armor", 8, 6, creature_type="construct")
    undead = _foe("u1", "Skeleton", 8, 4, creature_type="undead")
    g = _session([druid, humanoid, construct, undead])

    g.apply(CastAction(unit_id=druid.id, ability_id="antilife_shell"))
    _drain(g)
    assert get_spell_slots(druid, 5) == 1
    assert druid.concentrating_ability == "antilife_shell"
    area = active_antilife_shell_area(druid)
    assert area is not None
    area_cells = {(t.x, t.y) for t in area.tiles}
    assert (5, 5) in area_cells and (7, 5) in area_cells and (8, 5) not in area_cells

    roster = list(g.units.values())
    # Affected humanoid cannot cross into barrier cells.
    assert antilife_shell_blocked_cells_for(humanoid, roster) == area_cells
    # Construct and Undead are exempt from Antilife Shell.
    assert antilife_shell_blocked_cells_for(construct, roster) == set()
    assert antilife_shell_blocked_cells_for(undead, roster) == set()

    # Non-Reach melee attack by affected humanoid across barrier is blocked.
    assert antilife_shell_blocks_attack(humanoid, druid, roster) is not None
    # Permitted attacks through the barrier (SRD p. 109): Ranged, Reach, and Spells!
    assert antilife_shell_blocks_attack(humanoid, druid, roster, is_ranged=True) is None
    assert antilife_shell_blocks_attack(humanoid, druid, roster, has_reach=True) is None
    assert antilife_shell_blocks_attack(humanoid, druid, roster, is_spell=True) is None
    # Construct and Undead can also make ordinary melee attacks through the barrier.
    assert antilife_shell_blocks_attack(construct, druid, roster) is None
    assert antilife_shell_blocks_attack(undead, druid, roster) is None


def test_antilife_shell_moves_with_caster_and_ends_when_forcing_crossing():
    """AC2: Safe caster movement recenters aura; forcing an affected creature across ends spell & clears stale blocks."""
    druid = _druid(x=5, y=5)
    humanoid = _foe("h1", "Bandit", 9, 5, creature_type="humanoid")
    undead = _foe("u1", "Skeleton", 3, 5, creature_type="undead")
    g = _session([druid, humanoid, undead])

    g.apply(CastAction(unit_id=druid.id, ability_id="antilife_shell"))
    _drain(g)
    old_cells = {(t.x, t.y) for t in active_antilife_shell_area(druid).tiles}

    # Moving west to (4, 5) overlaps ONLY the exempt Undead at (3, 5) — spell stays active and recenters!
    druid.position = Vec3(x=4, y=5, z=0)
    g._c5_l4_l6_on_unit_moved(druid)
    assert druid.concentrating_ability == "antilife_shell"
    new_area = active_antilife_shell_area(druid)
    assert new_area is not None and (new_area.origin.x, new_area.origin.y) == (4, 5)
    assert {(t.x, t.y) for t in new_area.tiles} != old_cells

    # Moving east to (7, 5) forces the affected Humanoid at (9, 5) across the 10-ft barrier -> spell ENDS immediately!
    druid.position = Vec3(x=7, y=5, z=0)
    g._c5_l4_l6_on_unit_moved(druid)

    assert not druid.concentrating_ability
    assert active_antilife_shell_area(druid) is None
    assert "antilife_shell" not in druid.conditions
    assert "antilife_shell" not in druid.spell_modifiers
    # Stale movement and attack restrictions are completely removed.
    assert antilife_shell_blocked_cells_for(humanoid, g.units.values()) == set()
    assert antilife_shell_blocks_attack(humanoid, druid, g.units.values()) is None


def test_antilife_shell_druid_access_cost_and_atomic_rejection(monkeypatch):
    """AC3: Normal L9+ Druid access, non-Druid exclusion, and atomic rejection before spend."""
    assert "antilife_shell" in ABILITIES
    assert validate_structure(load_facts(), load_rows()) == []

    monkeypatch.setitem(spell_access.SPELLS, "antilife_shell", CLASS_LIST_ENTRIES["antilife_shell"])
    assert "antilife_shell" in spell_access.eligible("druid", 9)
    assert "antilife_shell" not in spell_access.eligible("druid", 8)
    assert "antilife_shell" not in spell_access.eligible("bard", 9)
    for other in ("cleric", "paladin", "ranger", "sorcerer", "warlock", "wizard"):
        assert "antilife_shell" not in spell_access.eligible(other, 12)

    # Reject casting with 0 L5+ slots without consuming Action or starting Concentration.
    druid = _druid(x=5, y=5, s5=0)
    foe = _foe("h1", "Bandit", 9, 5)
    g = _session([druid, foe])
    with pytest.raises(ValueError, match="slot|Level 5|available"):
        g.apply(CastAction(unit_id=druid.id, ability_id="antilife_shell"))
    assert druid.action_available
    assert not druid.concentrating_ability
    assert active_antilife_shell_area(druid) is None


def test_antilife_shell_blocks_inside_exit_and_ends_when_caster_forces_inside_creature_out():
    """SRD 5.2 p. 109 regressions: affected creature inside cannot exit through barrier,
    and moving the caster away to force an inside affected creature out ends the spell."""
    from game_spells_l4_l6 import collect_blocked_movement
    from models import MoveAction, Vec2

    druid = _druid(x=5, y=5, s5=2)
    inside_foe = _foe("h_in", "Trapped Bandit", 7, 5, creature_type="humanoid")
    inside_construct = _foe("c_in", "Golem", 6, 5, creature_type="construct")
    g = _session([druid, inside_foe, inside_construct])

    g.apply(CastAction(unit_id=druid.id, ability_id="antilife_shell"))
    _drain(g)
    area = active_antilife_shell_area(druid)
    assert area is not None
    area_cells = {(t.x, t.y) for t in area.tiles}
    assert (7, 5) in area_cells

    # Inside affected creature receives blocked perimeter cells (e.g. (8, 5) right outside the barrier)
    # while interior cells remain unblocked; Construct remains completely unrestricted.
    blocked_in = collect_blocked_movement(g, inside_foe)
    assert (8, 5) in blocked_in
    assert (6, 4) not in blocked_in
    assert collect_blocked_movement(g, inside_construct) == set()

    # Moving the caster west via live MoveAction forces inside_foe at (7, 5) out across the barrier -> spell ENDS!
    g.apply(MoveAction(unit_id=druid.id, target=Vec2(x=4, y=5)))
    _drain(g)
    assert not druid.concentrating_ability
    assert active_antilife_shell_area(druid) is None
    assert "antilife_shell" not in druid.conditions
    assert collect_blocked_movement(g, inside_foe) == set()
