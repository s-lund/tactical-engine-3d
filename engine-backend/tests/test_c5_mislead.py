"""Tests for Mislead (TKT-88).

Grounded in Spell Descriptions -> Mislead, rules/SRD_CC_v5.2.pdf, p. 150:
  - Level 5 Illusion (Bard, Warlock, Wizard), Action, Self, S, Concentration 1 hr.
  - Grants Invisible condition + intangible, invulnerable illusory double.
  - Magic action moves double up to 2x Speed; caster sees/hears through double.
  - Breaking invisibility (attack/damage/spell) leaves the double intact.
  - Ending Concentration removes the double and restores normal view.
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
from adventure.world_spells_l4_l6.mislead import (
    MISLEAD_STATE_KEY,
)
from game import GameSession
from game_movement import compute_move_layers
from game_spells_l4_l6.mislead import (
    RESOLVERS,
    resolve_mislead_move,
)
from models import AreaEffect, AttackAction, CastAction, Vec2, Vec3, WorldDoAction
from srd.abilities import ABILITIES, legal_targets
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.mislead import (
    CLASS_LIST_ENTRIES,
    MISLEAD_DURATION_ROUNDS,
    MISLEAD_ID,
    MISLEAD_MOVE_ID,
    SPELL_SPEC,
    active_mislead_double,
    granted_followups,
    mislead_senses_origin,
)


def _setup_session(*, class_kit: str = "wizard", slots: dict[int, int] | None = None):
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    players = [u for u in session.units.values() if u.controller == "player"]
    enemies = [u for u in session.units.values() if u.controller == "ai"]
    caster = players[0]
    enemy = enemies[0]
    caster.class_kit = class_kit
    caster.class_level = 9
    caster.speed_feet = 30
    caster.hp = caster.hp_max = 50
    caster.position = Vec3(x=3, y=3, z=0)
    caster.action_available = True
    caster.bonus_available = True
    caster.conditions = []
    caster.area_effects = []
    caster.concentrating_ability = None
    caster.concentration_target_ids = []
    slot_map = dict(slots if slots is not None else {5: 2, 6: 1})
    for lvl in (1, 2, 3, 4, 5, 6):
        set_spell_slots(caster, lvl, slot_map.get(lvl, 0))
    caster.granted_abilities = list({*caster.granted_abilities, MISLEAD_ID})

    enemy.position = Vec3(x=5, y=3, z=0)
    enemy.hp = enemy.hp_max = 40
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id
    return session, caster, enemy


def test_metadata_auto_discovery_and_matrix_structure():
    """Auto-discovery registers Mislead + Move Illusory Double and matrix row passes."""
    assert SPELL_SPEC.id == MISLEAD_ID
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "illusion"
    assert SPELL_SPEC.srd_page == 150
    assert SPELL_SPEC.concentration is True
    assert SPELL_SPEC.duration_rounds == MISLEAD_DURATION_ROUNDS
    assert CLASS_LIST_ENTRIES[MISLEAD_ID]["classes"] == ["bard", "warlock", "wizard"]
    assert MISLEAD_ID in ABILITIES
    assert MISLEAD_MOVE_ID in ABILITIES
    assert len(RESOLVERS) == 2

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{MISLEAD_ID}:")]
    assert problems == []
    assert rows[MISLEAD_ID]["status"] == "implemented"


def test_live_cast_creation_intangible_movement_and_remote_senses():
    """AC1: live CastAction creates intangible, non-colliding double; Magic action moves up to 2x Speed."""
    session, caster, enemy = _setup_session(class_kit="wizard", slots={5: 2})
    blocked_before, no_stand_before, diff_before = compute_move_layers(session, enemy)

    # Live CastAction through GameSession.apply!
    session.apply(CastAction(unit_id=caster.id, ability_id=MISLEAD_ID))
    caster = session.units[caster.id]
    assert get_spell_slots(caster, 5) == 1
    assert caster.concentrating_ability == MISLEAD_ID
    assert "invisible" in caster.conditions
    assert MISLEAD_MOVE_ID in granted_followups(caster)

    double = active_mislead_double(caster)
    assert double is not None
    assert double.meta["intangible"] is True and double.meta["invulnerable"] is True
    assert mislead_senses_origin(caster) == (3, 3)

    # Double is intangible & invulnerable: never adds a creature Unit or collides in compute_move_layers!
    blocked_after, no_stand_after, diff_after = compute_move_layers(session, enemy)
    assert blocked_after == blocked_before
    assert no_stand_after == no_stand_before
    assert diff_after == diff_before

    # Next turn: ack prior playback, then Magic action moves double up to 2x Speed (60 ft = 12 sq) with 0 slots!
    session._pending = None
    session._playback_queue.clear()
    caster.action_available = True
    caster.leveled_spell_this_turn = False
    session.apply(
        CastAction(
            unit_id=caster.id,
            ability_id=MISLEAD_MOVE_ID,
            target=Vec2(x=9, y=3),
            confirm=True,
        )
    )
    assert get_spell_slots(caster, 5) == 1  # no second slot spent
    assert mislead_senses_origin(caster) == (9, 3)
    assert "invisible" in caster.conditions  # Magic action move does NOT break invisibility!

    # Moving farther than 2x Speed (speed_feet=15 -> 2x speed = 30 ft = 6 squares) rejects atomically.
    caster.speed_feet = 15
    caster.action_available = True
    with pytest.raises(ValueError, match="twice your Speed"):
        resolve_mislead_move(session, caster, ABILITIES[MISLEAD_MOVE_ID], aim=Vec2(x=1, y=3))
    assert caster.action_available is True
    caster.speed_feet = 0
    with pytest.raises(ValueError, match="twice your Speed"):
        resolve_mislead_move(session, caster, ABILITIES[MISLEAD_MOVE_ID], aim=Vec2(x=8, y=3))


def test_remote_sight_and_hearing_are_lost_with_concentration():
    """Spell Descriptions → Mislead, rules/SRD_CC_v5.2.pdf p. 150."""
    session, caster, enemy = _setup_session()
    session.units = {caster.id: caster, enemy.id: enemy}
    session.initiative_order = list(session.units)
    session.initiative_counts = {caster.id: 20, enemy.id: 10}
    session.initiative_rolls = {caster.id: [20], enemy.id: [10]}
    wall = enemy.model_copy(update={"id": "wall", "controller": "scenery", "cover_degree": "total",
                                    "position": Vec3(x=4, y=3, z=0)})
    session.units[wall.id] = wall
    session.apply(CastAction(unit_id=caster.id, ability_id=MISLEAD_ID))
    assert enemy.id not in session.visible_unit_ids
    session._pending = None
    session._playback_queue.clear()
    caster.action_available = True
    caster.leveled_spell_this_turn = False
    session.apply(CastAction(unit_id=caster.id, ability_id=MISLEAD_MOVE_ID,
                             target=Vec2(x=6, y=3), confirm=True))
    assert enemy.id in session.visible_unit_ids
    assert caster.position.x == 3

    # A blinded ally in Silence can hear a bard via the double outside it.
    bard = enemy.model_copy(update={"controller": "player"})
    origin = Vec2(x=3, y=3)
    bard.area_effects = [AreaEffect(id="quiet", ability_id="silence", source_id=bard.id,
                                    origin=origin, tiles=[origin], slot_level=2)]
    caster.conditions.extend(["blinded", "deafened"])
    def recipients():
        return legal_targets(bard, ABILITIES["bardic_inspiration"], [bard, caster])
    assert caster in recipients()
    bard.area_effects[0].tiles.append(Vec2(x=6, y=3))
    assert caster not in recipients()
    bard.area_effects[0].tiles.pop()
    caster.conditions.remove("blinded")
    session._end_concentration(caster.id)
    session.to_state()
    assert enemy.id not in session.visible_unit_ids
    caster.conditions.extend(["blinded", "deafened"])
    assert caster not in recipients()


@pytest.mark.parametrize("event", ["attack", "damage", "spell"])
def test_breaking_invisibility_keeps_double_and_ending_concentration_removes_it(event):
    """AC2: breaking invisibility leaves independent double; ending Concentration removes double & restores view."""
    session, caster, enemy = _setup_session(class_kit="bard", slots={5: 1})
    enemy.position.x = 4
    session.apply(CastAction(unit_id=caster.id, ability_id=MISLEAD_ID))
    assert "invisible" in caster.conditions
    assert active_mislead_double(caster) is not None

    # Action that breaks invisibility (attack/damage/spell) ends Invisible ONLY; double stays!
    session._pending = None
    session._playback_queue.clear()
    caster.action_available = True
    caster.leveled_spell_this_turn = False
    if event == "attack":
        session.apply(AttackAction(unit_id=caster.id, target_id=enemy.id))
    elif event == "damage":
        session._status_damage(enemy, 1, source=caster)
    else:
        caster.granted_abilities.append("thaumaturgy")
        session.apply(CastAction(unit_id=caster.id, ability_id="thaumaturgy"))
    assert "invisible" not in caster.conditions
    assert caster.concentrating_ability == MISLEAD_ID
    assert active_mislead_double(caster) is not None
    assert mislead_senses_origin(caster) == (3, 3)

    # Ending Concentration removes the double and restores normal view (None remote origin).
    session._end_concentration(caster.id)
    assert active_mislead_double(caster) is None
    assert mislead_senses_origin(caster) is None
    assert MISLEAD_ID not in caster.conditions


def test_world_session_single_clock_reload_carry_and_atomic_rejection():
    """AC3: WorldSession cast/scout/reload/carry/expiry and atomic missing-slot rejection."""
    world = WorldSession(ir=load_adventure("drowned_mill"))
    units = world._resource_units()
    caster = next(iter(units.values()))
    caster.class_kit = "warlock"
    caster.class_level = 9
    set_spell_slots(caster, 5, 1)
    caster.granted_abilities = list({*caster.granted_abilities, MISLEAD_ID})

    actions = [a for a in world._w5_l4_l6_utility_actions() if a.id.startswith("spell-w5:mislead:")]
    assert len(actions) == 1
    assert actions[0].verb == "utility_spell"

    # Cast Mislead via live WorldDoAction -> spends 1 L5 slot, persists 600-round state.
    world.apply(WorldDoAction(action_id=actions[0].id))
    assert get_spell_slots(world._resource_units()[caster.id], 5) == 0
    assert world.equipment_state[MISLEAD_STATE_KEY]["rounds_left"] == MISLEAD_DURATION_ROUNDS

    # Advance single backend clock by 120 rounds (12 min) -> 480 rounds remain across snapshot reload!
    world._elapse(120)
    snap = world.snapshot()
    restored = WorldSession(ir=load_adventure("drowned_mill"), snapshot=snap)
    assert restored.equipment_state[MISLEAD_STATE_KEY]["rounds_left"] == 480

    # Carry active Mislead into combat with remaining 480 rounds.
    restored._start_combat(restored.ir.encounters[0])
    combat_caster = restored.game.units[caster.id]
    assert active_mislead_double(combat_caster) is not None
    assert combat_caster.concentration_rounds_left == 480
    assert "invisible" in combat_caster.conditions

    # Expiry at 600 rounds clears state.
    world._elapse(480)
    assert MISLEAD_STATE_KEY not in world.equipment_state

    # Missing L5+ slot in combat rejects atomically without spending Action.
    s_empty, c_empty, _ = _setup_session(class_kit="wizard", slots={4: 2, 5: 0, 6: 0})
    with pytest.raises(ValueError, match="slot"):
        s_empty.apply(CastAction(unit_id=c_empty.id, ability_id=MISLEAD_ID))
    assert c_empty.action_available is True
    assert c_empty.concentrating_ability is None
