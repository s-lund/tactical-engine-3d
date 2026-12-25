"""Tests for Compulsion (Level 4 Enchantment, Bard) — TKT-65.

Canonical source: Spell Descriptions -> Compulsion (p. 117),
Classes -> Bard Spell List (p. 34), rules/SRD_CC_v5.2.pdf (SRD 5.2);
attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from game import GameSession
from grid import Grid
from models import (
    AreaEffect,
    CastAction,
    DecideAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd import spell_access
from srd.abilities import ABILITIES, granted_ability_ids_for
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.dice import ScriptedRng


def _bard(uid: str = "b1", x: int = 2, y: int = 5, *, s4: int = 2) -> Unit:
    u = Unit(
        id=uid,
        name="Lyra",
        kind="cleric",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_kit="bard",
        subclass="college_of_lore",
        class_level=7,
        proficiency_bonus=3,
        hp=52,
        hp_max=52,
        armor_class=14,
        strength=10,
        dexterity=14,
        constitution=14,
        intelligence=12,
        wisdom=12,
        charisma=18,
        movement_max=6.0,
        movement_remaining=6.0,
        spellcasting_ability="charisma",
        granted_abilities=["compulsion"],
    )
    set_spell_slots(u, 4, s4)
    return u


def _foe(uid: str, name: str, x: int, y: int, *, wisdom: int = 10, hp: int = 40) -> Unit:
    return Unit(
        id=uid,
        name=name,
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        class_kit="goblin",
        class_level=5,
        hp=hp,
        hp_max=hp,
        armor_class=13,
        strength=12,
        dexterity=12,
        constitution=12,
        intelligence=10,
        wisdom=wisdom,
        charisma=10,
        movement_max=6.0,
        movement_remaining=6.0,
        attack_name="Spear",
        attack_bonus=4,
        damage_dice=1,
        damage_die=6,
        damage_modifier=2,
        damage_type="piercing",
    )


def _session(units: list[Unit], *, rolls: list[int] | None = None, walls: set[tuple[int, int]] | None = None) -> GameSession:
    g = GameSession(rng=ScriptedRng(rolls or [10] * 40))
    g.grid = Grid(width=16, height=12)
    g.void_tiles = set(walls or ())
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


def _drain_playback(g: GameSession) -> None:
    for _ in range(10):
        state = g.to_state()
        if state.move_playback is not None:
            g.apply(SettleMoveAction(playback_id=state.move_playback.id))
        elif state.playback is not None:
            g.apply(SettleCombatAction(playback_id=state.playback.id))
        else:
            break


def _direct(g: GameSession, caster_id: str, option_id: str):
    state = g.apply(CastAction(unit_id=caster_id, ability_id="compulsion_direct"))
    assert state.pending_decision is not None
    return g.apply(DecideAction(decision_id=state.pending_decision.id, option_id=option_id))


def test_compulsion_mixed_wisdom_saves_and_bonus_action_direction_change():
    """AC1: Mixed WIS saves affect only failed targets; Bonus Action changes horizontal direction."""
    bard = _bard(x=2, y=5, s4=2)
    foe_fail = _foe("f1", "Raider A", 5, 5, wisdom=10)
    foe_pass = _foe("f2", "Raider B", 5, 6, wisdom=10)
    # WIS DC = 8 + 3 + 4 = 15. Roll 3 fails, roll 19 succeeds.
    g = _session([bard, foe_fail, foe_pass], rolls=[3, 19])

    g.apply(CastAction(
        unit_id=bard.id,
        ability_id="compulsion",
        target_ids=[foe_fail.id, foe_pass.id],
        confirm=True,
    ))
    _drain_playback(g)
    bard, foe_fail, foe_pass = g.units["b1"], g.units["f1"], g.units["f2"]

    assert get_spell_slots(bard, 4) == 1
    assert not bard.action_available
    assert bard.concentrating_ability == "compulsion"
    assert bard.concentration_target_ids == [foe_fail.id]
    assert "compulsion" in foe_fail.conditions and "charmed" in foe_fail.conditions
    assert "compulsion" not in foe_pass.conditions and "charmed" not in foe_pass.conditions
    assert "compulsion_direct" in granted_ability_ids_for(bard)

    # Bonus Action designates initial direction ("east") via backend decision without spending a slot.
    state = g.apply(CastAction(unit_id=bard.id, ability_id="compulsion_direct"))
    assert state.pending_decision is not None
    # 8 horizontal compass directions + Skip.
    assert len(state.pending_decision.options) == 9
    g.apply(DecideAction(decision_id=state.pending_decision.id, option_id="east"))
    bard = g.units["b1"]
    assert not bard.bonus_available
    assert get_spell_slots(bard, 4) == 1
    assert bard.spell_modifiers["compulsion"]["direction"] == "east"

    # On a subsequent turn, Bonus Action changes the requested horizontal direction to "south".
    bard.bonus_available = True
    _direct(g, bard.id, "south")
    bard = g.units["b1"]
    assert not bard.bonus_available
    assert bard.spell_modifiers["compulsion"]["direction"] == "south"


def test_compulsion_safest_route_around_obstacle_and_hazard():
    """AC2: Compelled target routes around an obstacle and damaging hazard (safest legal route)."""
    bard = _bard(x=2, y=5)
    foe = _foe("f1", "Scout", 5, 5, wisdom=10)
    # Wall blocks direct east at (6, 5), (6, 6), (6, 7); Wall of Fire hazard sits at (6, 4).
    # Safe corridor goes around north through (5, 3) -> (6, 3) -> (7, 3).
    walls = {(6, 5), (6, 6), (6, 7)}
    # Roll 2 = fails initial WIS save; roll 3 = fails repeat WIS save after moving.
    g = _session([bard, foe], rolls=[2, 3], walls=walls)
    bard.area_effects.append(AreaEffect(
        id="hazard-fire",
        ability_id="wall_of_fire",
        source_id=bard.id,
        slot_level=4,
        label="Wall of Fire",
        origin=Vec2(x=6, y=4),
        tiles=[Vec2(x=6, y=4)],
        color="#ff5500",
        meta={"caster_id": bard.id},
    ))

    g.apply(CastAction(unit_id=bard.id, ability_id="compulsion", target_ids=[foe.id], confirm=True))
    _drain_playback(g)
    _direct(g, bard.id, "east")
    foe = g.units["f1"]

    hp_before = foe.hp
    foe.movement_remaining = 6.0
    g._c5_l4_l6_turn_start(foe)
    _drain_playback(g)
    foe = g.units["f1"]

    # Foe advanced east while routing safely around both the wall and the fire hazard.
    assert foe.position.x > 5
    assert (foe.position.x, foe.position.y) not in walls
    assert (foe.position.x, foe.position.y) != (6, 4)
    assert foe.hp == hp_before


def test_compulsion_blocked_route_and_repeat_save_after_movement():
    """AC2: Blocked route stays put cleanly; after moving, repeat WIS save ends Compulsion on success."""
    bard = _bard(x=2, y=5)
    foe = _foe("f1", "Guard", 5, 5, wisdom=10)
    # Completely wall off all neighbors of (5, 5).
    walls = {(6, 4), (6, 5), (6, 6), (5, 4), (5, 6), (4, 4), (4, 5), (4, 6)}
    # Roll 2 = fails cast; roll 4 = fails repeat save #1; roll 20 = passes repeat save #2.
    g = _session([bard, foe], rolls=[2, 4, 20], walls=walls)

    g.apply(CastAction(unit_id=bard.id, ability_id="compulsion", target_ids=[foe.id], confirm=True))
    _drain_playback(g)
    _direct(g, bard.id, "east")
    foe = g.units["f1"]

    # Turn 1 (completely blocked): foe stays at (5, 5) and remains Charmed.
    foe.movement_remaining = 6.0
    g._c5_l4_l6_turn_start(foe)
    _drain_playback(g)
    foe = g.units["f1"]
    assert (foe.position.x, foe.position.y) == (5, 5)
    assert "compulsion" in foe.conditions

    # Open the path eastward: Turn 2 moves east, then FAILS repeat WIS save (roll 4) -> stays Charmed.
    g.void_tiles.clear()
    foe.movement_remaining = 6.0
    g._c5_l4_l6_turn_start(foe)
    _drain_playback(g)
    foe = g.units["f1"]
    assert foe.position.x > 5
    assert "compulsion" in foe.conditions and "charmed" in foe.conditions

    # Turn 3 moves east again, then PASSES repeat WIS save (roll 20) -> Compulsion ends!
    prev_x = foe.position.x
    foe.movement_remaining = 6.0
    g._c5_l4_l6_turn_start(foe)
    _drain_playback(g)
    bard, foe = g.units["b1"], g.units["f1"]
    assert foe.position.x > prev_x
    assert "compulsion" not in foe.conditions
    assert "charmed" not in foe.conditions
    assert not bard.concentrating_ability


def test_compulsion_cleanup_on_lost_concentration():
    """AC2: Dropping Concentration removes Compulsion/Charmed from all targets and clears follow-up."""
    bard = _bard(x=2, y=5)
    f1 = _foe("f1", "Raider 1", 5, 5)
    f2 = _foe("f2", "Raider 2", 5, 6)
    g = _session([bard, f1, f2], rolls=[2, 3])

    g.apply(CastAction(unit_id=bard.id, ability_id="compulsion", target_ids=[f1.id, f2.id], confirm=True))
    _drain_playback(g)
    _direct(g, bard.id, "east")
    bard, f1, f2 = g.units["b1"], g.units["f1"], g.units["f2"]

    assert "compulsion" in f1.conditions and "compulsion" in f2.conditions
    assert "compulsion_direct" in granted_ability_ids_for(bard)

    g._end_concentration(bard.id)
    bard, f1, f2 = g.units["b1"], g.units["f1"], g.units["f2"]

    assert not bard.concentrating_ability
    assert "compulsion" not in bard.spell_modifiers
    assert "compulsion_direct" not in granted_ability_ids_for(bard)
    for foe in (f1, f2):
        assert "compulsion" not in foe.conditions
        assert "charmed" not in foe.conditions
        assert "compulsion" not in foe.spell_modifiers


def test_compulsion_eligible_bard_access_cost_rejection_and_cancel():
    """AC3: Normal L7+ Bard access; ineligible classes blocked; rejection & cancel spend nothing."""
    assert "compulsion" in ABILITIES
    assert "compulsion" in spell_access.eligible("bard", 7)
    assert "compulsion" not in spell_access.eligible("bard", 6)
    for other in ("cleric", "druid", "sorcerer", "warlock", "wizard", "paladin", "ranger"):
        assert "compulsion" not in spell_access.eligible(other, 12)

    bard = _bard(x=2, y=5, s4=2)
    far_foe = _foe("f_far", "Far Archer", 12, 5)  # 10 squares = 50 ft > 30 ft range
    near_foe = _foe("f_near", "Near Guard", 5, 5)
    g = _session([bard, far_foe, near_foe], rolls=[2])

    # Out-of-range target is rejected BEFORE spending Action or L4 slot.
    with pytest.raises(ValueError, match="Cannot target|30-foot|range"):
        g.apply(CastAction(unit_id=bard.id, ability_id="compulsion", target_ids=[far_foe.id], confirm=True))
    bard = g.units["b1"]
    assert bard.action_available
    assert get_spell_slots(bard, 4) == 2

    # Compulsion: Direct rejected when not concentrating, without spending Bonus Action.
    with pytest.raises(ValueError, match="not available|concentrating"):
        g.apply(CastAction(unit_id=bard.id, ability_id="compulsion_direct"))
    bard = g.units["b1"]
    assert bard.bonus_available

    # Valid cast spends Action + 1 L4 slot; skipping direction decision cancels cleanly without spending Bonus Action.
    g.apply(CastAction(unit_id=bard.id, ability_id="compulsion", target_ids=[near_foe.id], confirm=True))
    _drain_playback(g)
    bard = g.units["b1"]
    assert not bard.action_available
    assert get_spell_slots(bard, 4) == 1

    _direct(g, bard.id, "skip")
    bard = g.units["b1"]
    assert bard.bonus_available
    assert bard.spell_modifiers["compulsion"]["direction"] is None
