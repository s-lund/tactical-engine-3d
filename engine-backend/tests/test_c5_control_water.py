"""Tests for Control Water (TKT-68).

Grounded in:
  - Spell Descriptions -> Control Water, rules/SRD_CC_v5.2.pdf, pp. 119-120
  - Adaptation contract A1 in docs/c5-l4-l6-spell-adaptations.md
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import GameSession
from game_spells_l4_l6.control_water import (
    CONCENTRATION_END_HOOKS,
    MOVEMENT_HOOKS,
    RESOLVERS,
    TURN_END_HOOKS,
    TURN_START_HOOKS,
    on_concentration_ended,
    on_turn_end,
    on_turn_start,
    on_unit_moved,
    resolve_control_water,
    resolve_control_water_repeat,
    resolve_whirlpool_escape,
)
from grid import step_cost
from models import Vec2, Vec3
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.control_water import (
    ABILITY_DEFS,
    CLASS_LIST_ENTRIES,
    CONTROL_WATER_DURATION_ROUNDS,
    CONTROL_WATER_ID,
    CONTROL_WATER_MODES,
    SPELL_SPEC,
    WaterGeometry,
    active_control_water_area,
    control_water_movement_modifiers,
)
from tactical_checks import AwaitCheck, _checks


class _ScriptedDice:
    """Deterministic roller returning queued values in order."""

    def __init__(self, values: list[int]) -> None:
        self._values = list(values)
        self.calls: list[tuple[int, int]] = []

    def roll(self, count: int, sides: int) -> int:
        self.calls.append((count, sides))
        if not self._values:
            return count * ((sides + 1) // 2)
        return self._values.pop(0)

    def d20(self) -> int:
        return self.roll(1, 20)


def _water_cells(x0: int = 4, y0: int = 4, w: int = 6, h: int = 6) -> set[tuple[int, int]]:
    return {(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h)}


def _setup_session(
    *,
    class_kit: str = "druid",
    geometry: WaterGeometry | None = None,
    slots: dict[int, int] | None = None,
):
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    session.water_geometry = geometry if geometry is not None else WaterGeometry(
        cells=_water_cells(), depth_feet=30, width_feet=60, flowing=True, large_body=True
    )
    players = [u for u in session.units.values() if u.controller == "player"]
    enemies = [u for u in session.units.values() if u.controller == "ai"]
    caster = players[0]
    enemy = enemies[0]
    caster.class_kit = class_kit
    caster.class_level = 9
    caster.position = Vec3(x=1, y=1, z=0)
    caster.hp = caster.hp_max = 50
    caster.action_available = True
    caster.bonus_available = True
    caster.conditions = []
    caster.area_effects = []
    caster.concentrating_ability = None
    caster.concentration_target_ids = []
    slot_map = dict(slots if slots is not None else {4: 2, 5: 1})
    for lvl in (1, 2, 3, 4, 5, 6):
        set_spell_slots(caster, lvl, slot_map.get(lvl, 0))
    caster.granted_abilities = list({*caster.granted_abilities, CONTROL_WATER_ID})

    enemy.position = Vec3(x=7, y=7, z=0)
    enemy.hp = enemy.hp_max = 80
    enemy.action_available = True
    enemy.conditions = []
    enemy.strength = 10
    enemy.skills = ["athletics"]
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id
    return session, caster, enemy


def _cw_ability(*, paid_slot_level: int | None = None):
    ability = ABILITY_DEFS[0]
    return replace(ability, paid_slot_level=paid_slot_level) if paid_slot_level is not None else ability


def test_metadata_exports_and_matrix_structure():
    """SRD 5.2 p. 119 metadata (Cleric/Druid/Wizard), exports, and matrix row structure."""
    assert SPELL_SPEC.id == CONTROL_WATER_ID
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.school == "transmutation"
    assert SPELL_SPEC.srd_page == 119
    assert SPELL_SPEC.concentration is True
    assert SPELL_SPEC.duration_rounds == CONTROL_WATER_DURATION_ROUNDS
    assert CLASS_LIST_ENTRIES[CONTROL_WATER_ID]["classes"] == ["cleric", "druid", "wizard"]
    assert len(ABILITY_DEFS) == 3
    assert len(RESOLVERS) == 3
    assert TURN_START_HOOKS == (on_turn_start,)
    assert TURN_END_HOOKS == (on_turn_end,)
    assert MOVEMENT_HOOKS == (on_unit_moved,)
    assert CONCENTRATION_END_HOOKS == (on_concentration_ended,)

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{CONTROL_WATER_ID}:")]
    assert problems == []
    assert rows[CONTROL_WATER_ID]["status"] == "implemented"


def test_flood_standing_and_large_body_wave_with_capsize():
    """AC1: Flood raises standing water 20 ft (Difficult Terrain) and creates repeating wave on large bodies."""
    # Standing water (not large_body): raises 20 ft, becomes Difficult Terrain, no wave.
    standing = WaterGeometry(cells=_water_cells(), depth_feet=5, width_feet=30, large_body=False)
    session, caster, _enemy = _setup_session(class_kit="cleric", geometry=standing)
    resolve_control_water(session, caster, _cw_ability(), mode="flood")
    area = active_control_water_area(caster)
    assert area is not None
    assert area.meta["mode"] == "flood"
    assert area.meta["water_level_delta_feet"] == 20
    assert area.meta["wave_active"] is False
    diff, dry = control_water_movement_modifiers(caster.area_effects)
    assert (5, 5) in diff
    assert dry == set()
    assert step_cost((4, 5), (5, 5), difficult=diff) == 2.0

    # Large body of water: 20-ft wave carries Huge-or-smaller vehicles and applies 25% capsize chance.
    large = WaterGeometry(
        cells=_water_cells(4, 4, 6, 6),
        depth_feet=30,
        width_feet=60,
        large_body=True,
        vehicles=[
            {"id": "skiff", "x": 5, "y": 5, "size": "large", "capsized": False},
            {"id": "barge", "x": 6, "y": 6, "size": "gargantuan", "capsized": False},
        ],
    )
    session2, caster2, _ = _setup_session(class_kit="wizard", geometry=large)
    # Roll 20 (<= 25%) -> skiff carried to x=9 and capsized; gargantuan barge untouched.
    resolve_control_water(session2, caster2, _cw_ability(), mode="flood", dice=_ScriptedDice([20]))
    assert large.vehicles[0]["x"] == 9
    assert large.vehicles[0]["capsized"] is True
    assert large.vehicles[1]["x"] == 6
    assert large.vehicles[1]["capsized"] is False

    # Wave repeats at start of caster's next turn (roll 80 > 25% -> carried, not newly capsized).
    large.vehicles[0]["x"] = 5
    large.vehicles[0]["capsized"] = False
    on_turn_start(session2, caster2, dice=_ScriptedDice([80]))
    assert large.vehicles[0]["x"] == 9
    assert large.vehicles[0]["capsized"] is False


def test_part_water_and_redirect_flow_geometry_and_clearing():
    """AC1: Part Water creates dry trench (refills over 1 round on switch); Redirect Flow requires flowing water."""
    # Part Water creates passable dry trench.
    geom = WaterGeometry(cells=_water_cells(), depth_feet=15, width_feet=40, flowing=False)
    session, caster, _ = _setup_session(geometry=geom)
    resolve_control_water(session, caster, _cw_ability(), mode="part_water")
    area = active_control_water_area(caster)
    assert area is not None and area.meta["trench_dry"] is True
    diff, dry = control_water_movement_modifiers(caster.area_effects)
    assert diff == set()
    assert (5, 5) in dry
    assert step_cost((4, 5), (5, 5), difficult=diff) == 1.0

    # Redirect Flow rejects standing (non-flowing) water before spending slot/action.
    session_still, caster_still, _ = _setup_session(geometry=geom, slots={4: 1})
    with pytest.raises(ValueError, match="flowing water"):
        resolve_control_water(session_still, caster_still, _cw_ability(), mode="redirect_flow", direction="N")
    assert get_spell_slots(caster_still, 4) == 1
    assert caster_still.action_available is True

    # Redirect Flow succeeds on flowing water and stores chosen direction vector.
    river = WaterGeometry(cells=_water_cells(), depth_feet=10, width_feet=40, flowing=True, flow_direction="E")
    session_river, caster_river, _ = _setup_session(geometry=river)
    resolve_control_water(session_river, caster_river, _cw_ability(), mode="redirect_flow", direction="N")
    area_river = active_control_water_area(caster_river)
    assert area_river is not None
    assert area_river.meta["flow_direction"] == "N"
    assert area_river.meta["flow_vector"] == [0, -1]


def test_whirlpool_pull_str_save_damage_and_athletics_escape():
    """AC1: Whirlpool enforces 50ft/25ft geometry, pulls 10ft within 25ft, STR save 2d8 (half on save), Athletics escape."""
    # Shallow water (< 25 ft deep) rejects Whirlpool atomically.
    shallow = WaterGeometry(cells=_water_cells(), depth_feet=10, width_feet=60)
    s_bad, c_bad, _ = _setup_session(geometry=shallow, slots={4: 1})
    with pytest.raises(ValueError, match="50 feet square and 25 feet deep"):
        resolve_control_water(s_bad, c_bad, _cw_ability(), mode="whirlpool")
    assert get_spell_slots(c_bad, 4) == 1
    assert c_bad.action_available is True

    # Deep 60x60 water: enemy at (9, 6) is 3 squares (15 ft <= 25 ft) from center (6, 6) -> pulled 2 squares to (7, 6).
    deep = WaterGeometry(cells=_water_cells(4, 4, 6, 6), depth_feet=30, width_feet=60)
    session, caster, enemy = _setup_session(geometry=deep)
    enemy.position = Vec3(x=9, y=6, z=0)
    hp_start = enemy.hp
    # Scripted dice: STR save roll=2 (fail vs DC), damage 2d8=12.
    resolve_control_water(
        session,
        caster,
        _cw_ability(),
        aim=Vec2(x=6, y=6),
        mode="whirlpool",
        dice=_ScriptedDice([2, 12]),
    )
    assert (enemy.position.x, enemy.position.y) == (7, 6)  # pulled 10 ft (2 sq) toward (6, 6)
    assert enemy.hp == hp_start - 12
    assert "whirlpool_trapped" in enemy.conditions

    # Same turn re-entry/end does NOT double-trigger (hit_this_turn guard).
    hp_after_first = enemy.hp
    on_unit_moved(session, enemy, dice=_ScriptedDice([1, 10]))
    assert enemy.hp == hp_after_first

    # Next turn end: save succeeds (roll 20) -> takes half of 10 = 5 Bludgeoning!
    on_turn_start(session, caster)  # resets hit_this_turn
    on_turn_end(session, enemy, dice=_ScriptedDice([20, 10]))
    assert enemy.hp == hp_after_first - 5

    # Swimming away requires Action + STR (Athletics) check vs spell save DC.
    enemy.action_available = True
    assert resolve_whirlpool_escape(session, enemy, dice=_ScriptedDice([2])) is False
    assert enemy.action_available is False
    assert "whirlpool_trapped" in enemy.conditions

    # Next turn: succeeds Athletics check (roll 20) -> escapes whirlpool!
    enemy.action_available = True
    assert resolve_whirlpool_escape(session, enemy, dice=_ScriptedDice([20])) is True
    assert "whirlpool_trapped" not in enemy.conditions


def test_repeat_and_switch_magic_action_without_second_slot_and_concentration_end():
    """AC2: Later Magic action repeats/switches with NO second slot; Concentration end clears all transient changes."""
    deep_river = WaterGeometry(
        cells=_water_cells(4, 4, 6, 6), depth_feet=30, width_feet=60, flowing=True, large_body=True
    )
    session, caster, enemy = _setup_session(geometry=deep_river, slots={4: 2})
    resolve_control_water(session, caster, _cw_ability(), mode="part_water")
    assert get_spell_slots(caster, 4) == 1
    assert caster.action_available is False

    # Next turn: use Magic action to switch from Part Water -> Redirect Flow (NO second slot spent!).
    caster.action_available = True
    resolve_control_water_repeat(session, caster, ABILITY_DEFS[1], mode="redirect_flow", direction="S")
    assert get_spell_slots(caster, 4) == 1  # still 1 — zero extra slots spent!
    assert caster.action_available is False
    area = active_control_water_area(caster)
    assert area is not None
    assert area.meta["mode"] == "redirect_flow"
    assert area.meta["flow_direction"] == "S"
    assert area.meta["trench_refill_rounds"] == 1  # Part Water schedules 1-round refill

    # Next turn: switch to Whirlpool (still no second slot).
    caster.action_available = True
    resolve_control_water_repeat(session, caster, ABILITY_DEFS[1], mode="whirlpool", dice=_ScriptedDice([2, 8]))
    assert get_spell_slots(caster, 4) == 1
    assert "whirlpool_trapped" in enemy.conditions

    # End Concentration -> ALL transient water changes and trapped conditions clear immediately!
    caster.concentrating_ability = None
    on_concentration_ended(session, caster, CONTROL_WATER_ID)
    assert CONTROL_WATER_ID not in caster.conditions
    assert active_control_water_area(caster) is None
    assert "whirlpool_trapped" not in enemy.conditions
    assert control_water_movement_modifiers(caster.area_effects) == (set(), set())


def test_cancelling_the_mode_prompt_spends_nothing():
    """AC3: skipping the mode prompt is atomic (exploration: test_spell_closeout_l4.py)."""
    geom = WaterGeometry(cells=_water_cells(), depth_feet=30, width_feet=60, flowing=True)
    session, caster, _ = _setup_session(class_kit="druid", geometry=geom, slots={4: 1, 5: 1})

    # Interactive mode choice cancellation ("skip") spends NO slot and NO action.
    token = _checks.set({"answers": [], "index": 0})
    try:
        with pytest.raises(AwaitCheck) as exc_info:
            resolve_control_water(session, caster, _cw_ability())
        assert tuple(opt.id for opt in exc_info.value.options) == CONTROL_WATER_MODES
        _checks.set({"answers": [(exc_info.value.result, ("skip", {}))], "index": 0})
        resolve_control_water(session, caster, _cw_ability())
        assert get_spell_slots(caster, 4) == 1
        assert caster.action_available is True
        assert caster.concentrating_ability is None
    finally:
        _checks.reset(token)


def test_control_water_cast_action_and_decide_flow():
    """Live CastAction + DecideAction path routes through area dispatch and resolves."""
    from models import CastAction, DecideAction

    geom = WaterGeometry(cells=_water_cells(), depth_feet=30, width_feet=60, flowing=True)
    session, caster, _ = _setup_session(class_kit="cleric", geometry=geom, slots={4: 1})
    state = session.apply(
        CastAction(
            unit_id=caster.id,
            ability_id=CONTROL_WATER_ID,
            target=Vec2(x=6, y=5),
            confirm=True,
        )
    )
    assert state.pending_decision is not None
    opt_ids = {o.id for o in state.pending_decision.options}
    assert {"flood", "part_water", "redirect_flow", "whirlpool"} <= opt_ids
    session.apply(DecideAction(decision_id=state.pending_decision.id, option_id="flood"))
    caster = session.units[caster.id]
    assert get_spell_slots(caster, 4) == 0
    assert caster.concentrating_ability == CONTROL_WATER_ID
    area = active_control_water_area(caster)
    assert area is not None and area.meta["mode"] == "flood"


def test_whirlpool_uses_resolve_save_modifiers_and_unit_spell_save_dc():
    """Whirlpool STR save routes through srd.saves.resolve_save and unit_spell_save_dc (SRD 5.2 p. 120)."""
    deep = WaterGeometry(cells=_water_cells(4, 4, 6, 6), depth_feet=30, width_feet=60)
    session, caster, enemy = _setup_session(class_kit="druid", geometry=deep)
    enemy.position = Vec3(x=6, y=6, z=0)
    enemy.strength = 10
    enemy.save_advantages = ["STR"]
    hp_start = enemy.hp
    # With Advantage via resolve_save, d20 rolls 2 and 19 -> keeps 19 (succeeds), taking half of 10 = 5.
    dice = _ScriptedDice([2, 19, 10])
    resolve_control_water(
        session,
        caster,
        _cw_ability(),
        aim=Vec2(x=6, y=6),
        mode="whirlpool",
        dice=dice,
    )
    assert enemy.hp == hp_start - 5
    # Verify two d20 rolls were consumed (Advantage in resolve_save) followed by 2d8 damage.
    assert dice.calls[:3] == [(1, 20), (1, 20), (2, 8)]


def test_whirlpool_per_creature_turn_reset_allows_enemy_end_of_turn_save():
    """Creature pulled into Whirlpool on caster's turn still makes its end-of-turn STR save on its own turn."""
    deep = WaterGeometry(cells=_water_cells(4, 4, 6, 6), depth_feet=30, width_feet=60)
    session, caster, enemy = _setup_session(class_kit="druid", geometry=deep)
    enemy.position = Vec3(x=9, y=6, z=0)
    hp_start = enemy.hp

    # Caster's turn: enemy pulled into Whirlpool and fails STR save -> 10 damage.
    resolve_control_water(
        session,
        caster,
        _cw_ability(),
        aim=Vec2(x=6, y=6),
        mode="whirlpool",
        dice=_ScriptedDice([2, 10]),
    )
    assert enemy.hp == hp_start - 10

    # Same turn (caster's turn): moving again does not double-trigger.
    on_unit_moved(session, enemy, dice=_ScriptedDice([2, 10]))
    assert enemy.hp == hp_start - 10

    # Enemy's own turn starts (NOT caster's turn): hit_this_turn resets!
    on_turn_start(session, enemy)
    # Enemy ends its turn in the Whirlpool -> makes STR save (fails for 8 damage).
    on_turn_end(session, enemy, dice=_ScriptedDice([2, 8]))
    assert enemy.hp == hp_start - 18

    # Still capped at once per turn on enemy's own turn.
    on_turn_end(session, enemy, dice=_ScriptedDice([2, 8]))
    assert enemy.hp == hp_start - 18
