"""Tests for Passwall (TKT-90).

Grounded in:
  - Spell Descriptions -> Passwall, rules/SRD_CC_v5.2.pdf, p. 151
  - Adaptation contract A1 in docs/c5-l4-l6-spell-adaptations.md
"""
from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.passwall import PASSWALL_STATE_KEY, tick_effects
from game import GameSession
from game_movement import compute_move_layers
from game_spells_l4_l6.passwall import (
    RESOLVERS,
    close_passwall_passage,
    on_turn_end,
    resolve_passwall,
    valid_area_origins,
)
from models import CastAction, Unit, Vec2, Vec3, WorldDoAction
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.passwall import (
    CLASS_LIST_ENTRIES,
    PASSWALL_DURATION_ROUNDS,
    PASSWALL_ID,
    PasswallSurface,
    SPELL_SPEC,
    validate_passwall_surface,
)


def _setup_session(*, slots: dict[int, int] | None = None):
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    players = [u for u in session.units.values() if u.controller == "player"]
    enemies = [u for u in session.units.values() if u.controller == "ai"]
    caster = players[0]
    ally = players[1]
    enemy = enemies[0]
    caster.class_kit = "wizard"
    caster.class_level = 9
    caster.hp = caster.hp_max = 50
    caster.position = Vec3(x=3, y=3, z=0)
    caster.action_available = True
    caster.conditions = []
    caster.area_effects = []
    slot_map = dict(slots if slots is not None else {5: 2, 6: 1})
    for lvl in (1, 2, 3, 4, 5, 6):
        set_spell_slots(caster, lvl, slot_map.get(lvl, 0))
    caster.granted_abilities = list({*caster.granted_abilities, PASSWALL_ID})

    ally.position = Vec3(x=2, y=3, z=0)
    ally.hp = ally.hp_max = 40
    enemy.position = Vec3(x=6, y=3, z=0)
    enemy.hp = enemy.hp_max = 40
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id
    return session, caster, ally, enemy


def test_metadata_auto_discovery_and_matrix_structure():
    """Auto-discovery registers Passwall (Wizard L5, p. 151) and matrix row passes."""
    assert SPELL_SPEC.id == PASSWALL_ID
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "transmutation"
    assert SPELL_SPEC.srd_page == 151
    assert SPELL_SPEC.concentration is False
    assert SPELL_SPEC.duration_rounds == PASSWALL_DURATION_ROUNDS
    assert CLASS_LIST_ENTRIES[PASSWALL_ID]["classes"] == ["wizard"]
    assert PASSWALL_ID in ABILITIES
    assert len(RESOLVERS) == 1

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{PASSWALL_ID}:")]
    assert problems == []
    assert rows[PASSWALL_ID]["status"] == "implemented"


def test_surface_and_dimension_validation_and_live_traversable_opening():
    """AC1: wood/plaster/stone + <=5x8x20ft allowed; metal/force/creatures/oversized rejected; opening traversable."""
    # Supported surfaces pass.
    for mat in ("wood", "plaster", "stone"):
        assert validate_passwall_surface(PasswallSurface("s", material=mat, width_feet=5, height_feet=8, depth_feet=20)) == (5, 8, 20)

    # Unsupported surfaces & oversized dimensions reject.
    with pytest.raises(ValueError, match="wood, plaster, or stone"):
        validate_passwall_surface(PasswallSurface("iron_wall", material="metal"))
    with pytest.raises(ValueError, match="wall of force"):
        validate_passwall_surface(PasswallSurface("force_wall", material="stone", is_force=True))
    with pytest.raises(ValueError, match="cannot target a creature"):
        validate_passwall_surface(PasswallSurface("orc", material="stone", is_creature=True))
    with pytest.raises(ValueError, match="width"):
        validate_passwall_surface(PasswallSurface("wide", material="stone", width_feet=10))
    with pytest.raises(ValueError, match="height"):
        validate_passwall_surface(PasswallSurface("tall", material="stone", height_feet=12))
    with pytest.raises(ValueError, match="depth"):
        validate_passwall_surface(PasswallSurface("deep", material="stone", depth_feet=25))

    # Live combat CastAction opens a stone wall scenery tile so movement passes through it!
    session, caster, _ally, _enemy = _setup_session(slots={5: 2})
    wall = Unit(id="stone_wall_5_3", name="Stone Wall", kind="cracked_menhir", controller="scenery", position=Vec3(x=5, y=3, z=0))
    metal = Unit(id="metal_lantern_4_4", name="Iron Lantern", kind="hanging_lantern", controller="scenery", position=Vec3(x=4, y=4, z=0))
    session.units[wall.id] = wall
    session.units[metal.id] = metal

    origins = valid_area_origins(session, caster, ABILITIES[PASSWALL_ID])
    assert (5, 3) in origins
    assert (4, 4) not in origins  # metal excluded!

    blocked_before, _, _ = compute_move_layers(session, caster)
    assert (5, 3) in blocked_before

    session.apply(
        CastAction(
            unit_id=caster.id,
            ability_id=PASSWALL_ID,
            target=Vec2(x=5, y=3),
            confirm=True,
        )
    )
    assert get_spell_slots(caster, 5) == 1
    blocked_after, _, _ = compute_move_layers(session, caster)
    assert (5, 3) not in blocked_after  # traversable opening!
    assert session.passwall_passages[0].creates_instability is False


def test_expiry_safely_ejects_occupants_restores_obstruction_and_preserves_save_while_occupied():
    """AC2: expiry ejects occupants safely (0 dmg), restores original obstruction; save while occupied survives reload."""
    session, caster, ally, _enemy = _setup_session(slots={5: 1})
    wall = Unit(id="stone_wall_5_3", name="Stone Wall", kind="cracked_menhir", controller="scenery", position=Vec3(x=5, y=3, z=0))
    session.units[wall.id] = wall

    session.apply(
        CastAction(
            unit_id=caster.id,
            ability_id=PASSWALL_ID,
            target=Vec2(x=5, y=3),
            confirm=True,
        )
    )
    # Move ally INTO the open passage at (5, 3)!
    ally.position = Vec3(x=5, y=3, z=0)
    hp_before = ally.hp

    # Expire the passage at end of caster's turn (rounds_left 1 -> 0).
    session.passwall_passages[0].rounds_left = 1
    on_turn_end(session, caster)

    # Ally was safely ejected to an unoccupied space with 0 damage, and original wall is restored!
    assert (ally.position.x, ally.position.y) != (5, 3)
    assert ally.hp == hp_before
    assert "stone_wall_5_3" in session.units
    blocked_restored, _, _ = compute_move_layers(session, caster)
    assert (5, 3) in blocked_restored

    # Exploration WorldSession: save while occupied -> reload preserves occupant_ids -> expiry ejects cleanly!
    world = WorldSession(ir=load_adventure("drowned_mill"))
    w_caster = next(iter(world._resource_units().values()))
    w_caster.class_kit = "wizard"
    w_caster.class_level = 9
    set_spell_slots(w_caster, 5, 1)
    w_caster.granted_abilities = list({*w_caster.granted_abilities, PASSWALL_ID})

    actions = [a for a in world._w5_l4_l6_utility_actions() if a.id.startswith("spell-w5:passwall:")]
    assert len(actions) == 1 and actions[0].verb == "utility_spell"
    world.apply(WorldDoAction(action_id=actions[0].id))
    assert get_spell_slots(world._resource_units()[w_caster.id], 5) == 0

    # Mark passage occupied, snapshot & reload!
    world.equipment_state[PASSWALL_STATE_KEY][0]["occupant_ids"] = [w_caster.id]
    snap = world.snapshot()
    restored = WorldSession(ir=load_adventure("drowned_mill"), snapshot=snap)
    assert restored.equipment_state[PASSWALL_STATE_KEY][0]["occupant_ids"] == [w_caster.id]
    assert restored.equipment_state[PASSWALL_STATE_KEY][0]["rounds_left"] == PASSWALL_DURATION_ROUNDS

    # Advance 600 rounds -> expires, logs safe ejection, removes passage.
    tick_effects(restored, 600)
    assert PASSWALL_STATE_KEY not in restored.equipment_state
    assert any("safely ejected" in line for line in restored.log)


def test_cost_range_atomic_rejection_and_world_session_utility_actions():
    """AC3: out-of-range (>30 ft), missing slot, and metal/empty tile reject atomically."""
    session, caster, _ally, _enemy = _setup_session(slots={5: 1})
    far_wall = Unit(id="far_wall", name="Far Wall", kind="cracked_menhir", controller="scenery", position=Vec3(x=11, y=3, z=0))
    session.units[far_wall.id] = far_wall

    # > 30 ft (8 squares = 40 ft) rejects before spending slot or Action.
    with pytest.raises(ValueError, match="within 30 feet"):
        resolve_passwall(session, caster, ABILITIES[PASSWALL_ID], aim=Vec2(x=11, y=3))
    assert get_spell_slots(caster, 5) == 1
    assert caster.action_available is True

    # Empty ground rejects atomically.
    with pytest.raises(ValueError, match="wood, plaster, or stone"):
        resolve_passwall(session, caster, ABILITIES[PASSWALL_ID], aim=Vec2(x=4, y=3))
    assert get_spell_slots(caster, 5) == 1

    # Missing L5+ slot rejects atomically.
    near_wall = Unit(id="near_wall", name="Near Wall", kind="cracked_menhir", controller="scenery", position=Vec3(x=4, y=3, z=0))
    session.units[near_wall.id] = near_wall
    set_spell_slots(caster, 5, 0)
    set_spell_slots(caster, 6, 0)
    with pytest.raises(ValueError, match="slot"):
        session.apply(CastAction(unit_id=caster.id, ability_id=PASSWALL_ID, target=Vec2(x=4, y=3), confirm=True))
    assert caster.action_available is True
    assert "near_wall" in session.units
    assert close_passwall_passage is not None


def test_expiry_ejects_to_nearest_unoccupied_space_to_cast_surface_not_caster_origin():
    """SRD 5.2 p. 151 regression: caster at (3,3) opens passage at (8,3); on close, ally inside
    lands at nearest unoccupied space to (8,3) (e.g. (7,3)/(9,3)), NOT caster's cast-time (3,3)."""
    session, caster, ally, enemy = _setup_session(slots={5: 2})
    # Clear any random scenery around (7..9, 2..4) and move enemy away from test tiles.
    for uid in [
        uid for uid, u in list(session.units.items())
        if u.controller == "scenery" and (u.position.x, u.position.y) in {
            (x, y) for x in range(6, 11) for y in range(2, 5)
        }
    ]:
        session.units.pop(uid, None)
    enemy.position = Vec3(x=11, y=7, z=0)

    caster.position = Vec3(x=3, y=3, z=0)
    wall = Unit(
        id="stone_wall_8_3",
        name="Stone Wall",
        kind="cracked_menhir",
        controller="scenery",
        position=Vec3(x=8, y=3, z=0),
    )
    session.units[wall.id] = wall

    session.apply(
        CastAction(
            unit_id=caster.id,
            ability_id=PASSWALL_ID,
            target=Vec2(x=8, y=3),
            confirm=True,
        )
    )
    ally.position = Vec3(x=8, y=3, z=0)
    hp_before = ally.hp

    session.passwall_passages[0].rounds_left = 1
    on_turn_end(session, caster)

    ejected_pos = (ally.position.x, ally.position.y)
    # Must be adjacent (distance 1) to the cast surface (8, 3), NEVER jumped back to caster's (3, 3)!
    assert ejected_pos != (3, 3)
    assert ejected_pos in {(7, 3), (9, 3), (8, 2), (8, 4)}
    assert ally.hp == hp_before
    assert "stone_wall_8_3" in session.units

    # Multi-tile depth > 5 ft opens contiguous stone tiles along cast direction and restores all on close.
    ally.position = Vec3(x=2, y=3, z=0)
    wall_a = Unit(id="thick_wall_a", name="Wall A", kind="cracked_menhir", controller="scenery", position=Vec3(x=6, y=3, z=0))
    wall_b = Unit(id="thick_wall_b", name="Wall B", kind="cracked_menhir", controller="scenery", position=Vec3(x=7, y=3, z=0))
    session.units[wall_a.id] = wall_a
    session.units[wall_b.id] = wall_b
    caster.action_available = True
    caster.leveled_spell_this_turn = False
    session._spell_slot_turn.paid_casts.clear()
    resolve_passwall(session, caster, ABILITIES[PASSWALL_ID], aim=Vec2(x=6, y=3), depth_feet=10)
    assert "thick_wall_a" not in session.units and "thick_wall_b" not in session.units
    assert session.passwall_passages[0].cells == [(6, 3), (7, 3)]
    close_passwall_passage(session, session.passwall_passages[0])
    assert "thick_wall_a" in session.units and "thick_wall_b" in session.units
