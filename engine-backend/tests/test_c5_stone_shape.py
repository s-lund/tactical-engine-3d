"""Tests for Stone Shape (TKT-78).

Grounded in:
  - Spell Descriptions -> Stone Shape, rules/SRD_CC_v5.2.pdf, p. 165
  - Adaptation contract A1 in docs/c5-l4-l6-spell-adaptations.md
"""
from __future__ import annotations

from pathlib import Path
import random
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.stone_shape import (
    STONE_SHAPE_STATE_KEY,
    cast_stone_shape_in_world,
    handle_action,
    restore_stone_shape_changes_to_session,
    restore_stone_shape_to_combat,
    utility_actions,
)
from game import GameSession
from game_movement import compute_move_layers
from game_spells_l4_l6.stone_shape import (
    RESOLVERS,
    area_preview,
    resolve_stone_shape,
    valid_area_origins,
)
from models import CastAction, DecideAction, Unit, Vec2, Vec3, WorldDoAction
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.stone_shape import (
    CLASS_LIST_ENTRIES,
    SPELL_SPEC,
    STONE_SHAPE_FORMS,
    STONE_SHAPE_ID,
    StoneShapeChange,
    StoneShapeTarget,
    validate_stone_shape_target,
)
from tactical_checks import AwaitCheck, _checks


def _setup_session(
    *,
    class_kit: str = "cleric",
    slots: dict[int, int] | None = None,
    seed: int = 17,
):
    session = GameSession(rng=random.Random(seed))
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    players = [u for u in session.units.values() if u.controller == "player"]
    caster = players[0]
    caster.class_kit = class_kit
    caster.class_level = 9
    caster.hp = caster.hp_max = 50
    caster.position = Vec3(x=3, y=3, z=0)
    # Clear pre-spawned random scenery inside the (1..6, 1..6) test neighborhood and park
    # non-caster creatures outside it so random warband/prop spawns never collide across seeds.
    session.units = {
        uid: u
        for uid, u in session.units.items()
        if not (u.controller == "scenery" and 1 <= u.position.x <= 6 and 1 <= u.position.y <= 6)
    }
    park_idx = 0
    for unit in session.units.values():
        if unit.id == caster.id or unit.controller == "scenery":
            continue
        unit.position = Vec3(x=9 + (park_idx % 3), y=9 + (park_idx // 3), z=0)
        park_idx += 1
    caster.action_available = True
    caster.bonus_available = True
    slot_map = dict(slots if slots is not None else {4: 2, 5: 1})
    for lvl in (1, 2, 3, 4, 5, 6):
        set_spell_slots(caster, lvl, slot_map.get(lvl, 0))
    caster.granted_abilities = list({*caster.granted_abilities, STONE_SHAPE_ID})
    session.selected_unit_id = caster.id
    session.active_unit_id = caster.id
    return session, caster


def _place_stone_prop(session: GameSession, x: int, y: int, *, uid: str = "stone_menhir", kind: str = "cracked_menhir") -> Unit:
    prop = Unit(
        id=uid,
        name="Stone Section",
        kind=kind,
        controller="scenery",
        position=Vec3(x=x, y=y, z=0),
    )
    session.units[uid] = prop
    return prop


def test_metadata_auto_discovery_and_matrix_structure():
    """Auto-discovery registers Stone Shape (Cleric/Druid/Wizard, p. 165) and matrix passes."""
    assert SPELL_SPEC.id == STONE_SHAPE_ID
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.school == "transmutation"
    assert SPELL_SPEC.srd_page == 165
    assert SPELL_SPEC.range_feet == 5
    assert SPELL_SPEC.concentration is False
    assert SPELL_SPEC.duration_rounds == 0
    assert CLASS_LIST_ENTRIES[STONE_SHAPE_ID]["classes"] == ["cleric", "druid", "wizard"]
    assert STONE_SHAPE_ID in ABILITIES
    assert len(RESOLVERS) == 1

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{STONE_SHAPE_ID}:")]
    assert problems == []
    assert rows[STONE_SHAPE_ID]["status"] == "implemented"


def test_validation_accepts_stone_within_limits_and_rejects_invalid_material_size_and_mechanisms():
    """AC1: accepts 5-ft stone / Medium object (<=2 hinges, <=1 latch); rejects invalid targets."""
    valid_coffer = StoneShapeTarget(
        target_id="boulder_1", material="stone", kind="object", size="medium", hinges=2, latches=1
    )
    assert validate_stone_shape_target(valid_coffer, "shape_coffer") == "shape_coffer"

    with pytest.raises(ValueError, match="only affects stone"):
        validate_stone_shape_target(
            StoneShapeTarget(target_id="oak_door", material="wood", kind="door"), "seal_door"
        )
    with pytest.raises(ValueError, match="Medium size or smaller"):
        validate_stone_shape_target(
            StoneShapeTarget(target_id="monolith", material="stone", kind="object", size="large"),
            "shape_statue",
        )
    with pytest.raises(ValueError, match="up to 5 feet"):
        validate_stone_shape_target(
            StoneShapeTarget(target_id="keep_wall", material="stone", kind="wall_section", max_dimension_feet=10),
            "open_passage",
        )
    with pytest.raises(ValueError, match="finer mechanical detail"):
        validate_stone_shape_target(valid_coffer, "shape_coffer", hinges=3)
    with pytest.raises(ValueError, match="finer mechanical detail"):
        validate_stone_shape_target(valid_coffer, "shape_coffer", latches=2)
    with pytest.raises(ValueError, match="finer mechanical detail"):
        validate_stone_shape_target(valid_coffer, "shape_coffer", fine_mechanism=True)
    with pytest.raises(ValueError, match="cannot target a creature"):
        validate_stone_shape_target(
            StoneShapeTarget(target_id="golem", material="stone", is_creature=True), "shape_statue"
        )
    with pytest.raises(ValueError, match="magical object"):
        validate_stone_shape_target(
            StoneShapeTarget(target_id="rune_stone", material="stone", is_magical=True), "shape_weapon"
        )


def test_combat_targeting_only_accepts_genuine_stone_and_rejects_grass_wood_huge_boulder_creatures():
    """AC1 (rework): live combat targeting rejects grass, wooden props, huge_boulder, and creatures."""
    session, caster = _setup_session(class_kit="cleric", slots={4: 2})
    # Place: (4,3) eligible Medium stone, (3,4) oak_tree, (2,3) huge_boulder, (3,2) living enemy; (4,4) empty grass.
    _place_stone_prop(session, 4, 3, uid="eligible_menhir", kind="cracked_menhir")
    _place_stone_prop(session, 3, 4, uid="wood_tree", kind="oak_tree")
    _place_stone_prop(session, 2, 3, uid="oversized_boulder", kind="huge_boulder")
    enemy = next(u for u in session.units.values() if u.controller == "ai")
    enemy.position = Vec3(x=3, y=2, z=0)

    origins = valid_area_origins(session, caster, ABILITIES[STONE_SHAPE_ID])
    assert origins == [(4, 3)]
    assert area_preview(session, caster, ABILITIES[STONE_SHAPE_ID], Vec2(x=4, y=3)) == ([(4, 3)], [])
    assert area_preview(session, caster, ABILITIES[STONE_SHAPE_ID], Vec2(x=4, y=4)) == ([], [])

    # Direct CastAction on empty grass, wood, huge_boulder, or living creature MUST reject atomically.
    for bad_x, bad_y in ((4, 4), (3, 4), (2, 3), (3, 2)):
        with pytest.raises(ValueError):
            session.apply(
                CastAction(
                    unit_id=caster.id,
                    ability_id=STONE_SHAPE_ID,
                    target=Vec2(x=bad_x, y=bad_y),
                    confirm=True,
                )
            )
    assert get_spell_slots(caster, 4) == 2
    assert caster.action_available is True


def test_open_passage_seal_door_and_object_reshape_persist_across_reload_with_pathfinding():
    """AC2: open_passage/seal_door mutate real pathfinding, shape_weapon grants usable item, reload preserves."""
    session, caster = _setup_session(class_kit="druid")
    wall_tile = (4, 3)  # Adjacent to caster at (3, 3)
    _place_stone_prop(session, 4, 3, uid="stone_wall_4_3", kind="cracked_menhir")
    blocked_before, _, _ = compute_move_layers(session, caster)
    assert wall_tile in blocked_before

    # Open a 5-ft passage through the stone wall in combat.
    resolve_stone_shape(
        session,
        caster,
        ABILITIES[STONE_SHAPE_ID],
        aim=Vec2(x=4, y=3),
        form="open_passage",
        location_id="crypt_corridor",
    )
    blocked_after, _, _ = compute_move_layers(session, caster)
    assert wall_tile not in blocked_after
    assert get_spell_slots(caster, 4) == 1

    # Reshape a Medium stone object in combat -> grants usable `stone_club` to caster!
    caster.action_available = True
    caster.leveled_spell_this_turn = False
    _place_stone_prop(session, 2, 3, uid="cobble_2_3", kind="mossy_cobble")
    resolve_stone_shape(
        session,
        caster,
        ABILITIES[STONE_SHAPE_ID],
        aim=Vec2(x=2, y=3),
        form="shape_weapon",
        location_id="crypt_corridor",
    )
    assert "stone_club" in caster.recoverable_gear
    assert any(
        item["id"] == "stone_club"
        for item in caster.spell_modifiers.get("stone_shape_items", {}).get("items", [])
    )
    assert Unit.model_validate_json(caster.model_dump_json()).recoverable_gear == caster.recoverable_gear
    assert "cobble_2_3" not in session.units

    # Seal a stone door shut in exploration and simulate revisit/reload into combat.
    persisted: list[dict] = [c.to_dict() for c in session.stone_shape_changes]
    door_target = StoneShapeTarget(
        target_id="crypt_door", material="stone", kind="door", max_dimension_feet=5, x=5, y=3
    )
    cast_stone_shape_in_world(
        caster,
        location_id="crypt_corridor",
        target=door_target,
        form="seal_door",
        persisted_changes=persisted,
    )

    for seed in (1, 7, 19, 42, 99):
        reloaded_session, reloaded_caster = _setup_session(class_kit="druid", seed=seed)
        _place_stone_prop(reloaded_session, 4, 3, uid="stone_wall_4_3", kind="cracked_menhir")
        opened, sealed = restore_stone_shape_changes_to_session(
            reloaded_session, persisted, location_id="crypt_corridor"
        )
        reloaded_blocked, _, _ = compute_move_layers(reloaded_session, reloaded_caster)
        assert wall_tile in opened and wall_tile not in reloaded_blocked
        assert (5, 3) in sealed and (5, 3) in reloaded_blocked
    assert StoneShapeChange.from_dict(persisted[0]) == session.stone_shape_changes[0]


def test_world_session_utility_actions_snapshot_reload_and_combat_restore():
    """AC2 & AC3 (rework): live WorldSession _w5_l4_l6_utility_actions + WorldDoAction + WorldSnapshot reload."""
    world = WorldSession(ir=load_adventure("drowned_mill"))
    units = world._resource_units()
    caster = next(iter(units.values()))
    caster.class_kit = "druid"
    caster.class_level = 9
    set_spell_slots(caster, 4, 2)
    caster.granted_abilities = list({*caster.granted_abilities, STONE_SHAPE_ID})

    actions = [a for a in world._w5_l4_l6_utility_actions() if a.id.startswith("spell-w5:stone_shape:")]
    assert len(actions) >= 2
    assert all(a.verb == "utility_spell" for a in actions)

    passage_action = next(a for a in actions if a.id.endswith(":open_passage"))
    weapon_action = next(a for a in actions if a.id.endswith(":shape_weapon"))

    # Cast open_passage through real WorldSession.apply(WorldDoAction) -> persisted in equipment_state.
    world.apply(WorldDoAction(action_id=passage_action.id))
    assert get_spell_slots(world._resource_units()[caster.id], 4) == 1
    assert len(world.equipment_state[STONE_SHAPE_STATE_KEY]) == 1

    # Cast shape_weapon through real WorldSession.apply(WorldDoAction) -> grants usable item & persists.
    world.apply(WorldDoAction(action_id=weapon_action.id))
    assert get_spell_slots(world._resource_units()[caster.id], 4) == 0
    assert len(world.equipment_state[STONE_SHAPE_STATE_KEY]) == 2

    # Reload via WorldSnapshot JSON round-trip: persisted changes survive cleanly and restore into combat on revisit!
    from adventure.world import WorldSnapshot

    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(ir=load_adventure("drowned_mill"), rng=random.Random(11), snapshot=snap)
    assert len(restored.equipment_state[STONE_SHAPE_STATE_KEY]) == 2

    # 1. Verify automatic `WorldSession._start_combat` revisit wiring (no manual helper call):
    #    record a `seal_door` change at an authored encounter location, reload, enter `_start_combat`,
    #    and verify the sealed stone barrier is automatically restored into `restored.game`!
    encounter = restored.ir.encounters[0]
    restored.location_id = encounter.location
    restored_caster = restored._resource_units()[caster.id]
    set_spell_slots(restored_caster, 4, 1)
    cast_stone_shape_in_world(
        restored_caster,
        location_id=encounter.location,
        target=StoneShapeTarget(
            target_id="enc_doorway", material="stone", kind="door", max_dimension_feet=5, x=5, y=3
        ),
        form="seal_door",
        persisted_changes=restored.equipment_state[STONE_SHAPE_STATE_KEY],
    )
    revisit_snap = WorldSnapshot.model_validate_json(restored.snapshot().model_dump_json())
    revisit_world = WorldSession(
        ir=load_adventure("drowned_mill"), rng=random.Random(29), snapshot=revisit_snap
    )
    revisit_world._start_combat(encounter)
    assert any(u.id == "stone_shape_seal:5,3" for u in revisit_world.game.units.values())
    arena_caster = revisit_world.game.units[caster.id]
    enc_blocked, _, _ = compute_move_layers(revisit_world.game, arena_caster)
    assert (5, 3) in enc_blocked

    # 2. Verify canonical `ir.obstacles` + `session.open_obstacles` unblocking across reload!
    from adventure.ir import Exit, Obstacle

    ir_with_stone_obs = load_adventure("drowned_mill").model_copy(deep=True)
    entry_loc = ir_with_stone_obs.location(ir_with_stone_obs.adventure.entry_location)
    stone_obs = Obstacle(
        id="obstacle.collapsed_stone_arch",
        location=entry_loc.id,
        blocks_exit="loc.loft",
        label="Collapsed Stone Archway",
        closed_text="Fallen masonry blocks the arch.",
        solutions=[],
    )
    ir_with_stone_obs.obstacles.append(stone_obs)
    entry_loc.exits.append(Exit(to="loc.loft", via="Archway", blocked_by=stone_obs.id))
    obs_world = WorldSession(ir=ir_with_stone_obs, rng=random.Random(37))
    obs_caster = next(iter(obs_world._resource_units().values()))
    obs_caster.class_kit = "druid"
    obs_caster.class_level = 9
    set_spell_slots(obs_caster, 4, 1)
    obs_caster.granted_abilities = list({*obs_caster.granted_abilities, STONE_SHAPE_ID})
    assert obs_world._blocked(stone_obs.id) is True
    obs_action = next(
        a for a in obs_world._w5_l4_l6_utility_actions()
        if a.id == f"spell-w5:{STONE_SHAPE_ID}:{obs_caster.id}:{stone_obs.id}:open_passage"
    )
    obs_world.apply(WorldDoAction(action_id=obs_action.id))
    assert stone_obs.id in obs_world.open_obstacles and obs_world._blocked(stone_obs.id) is False
    reloaded_obs_world = WorldSession(ir=ir_with_stone_obs, rng=random.Random(41), snapshot=obs_world.snapshot())
    assert stone_obs.id in reloaded_obs_world.open_obstacles and reloaded_obs_world._blocked(stone_obs.id) is False


def test_cost_touch_range_atomic_rejection_and_interactive_cancellation():
    """AC3: out-of-range, missing slot/action, and Skip cancel spend nothing."""
    session, caster = _setup_session(class_kit="wizard", slots={4: 1})
    _place_stone_prop(session, 4, 3, uid="adj_stone", kind="cracked_menhir")
    _place_stone_prop(session, 8, 8, uid="far_stone", kind="cracked_menhir")

    # Out of Touch range (> 5 ft) rejects BEFORE spending slot or Action.
    with pytest.raises(ValueError, match="range of Touch"):
        resolve_stone_shape(
            session, caster, ABILITIES[STONE_SHAPE_ID], aim=Vec2(x=8, y=8), form="open_passage"
        )
    assert get_spell_slots(caster, 4) == 1
    assert caster.action_available is True

    # Interactive form Skip cancels cleanly without spending slot or Action.
    token = _checks.set({"answers": [], "index": 0})
    try:
        with pytest.raises(AwaitCheck) as exc_info:
            resolve_stone_shape(session, caster, ABILITIES[STONE_SHAPE_ID], aim=Vec2(x=4, y=3))
        assert tuple(opt.id for opt in exc_info.value.options) == STONE_SHAPE_FORMS
        _checks.set({"answers": [(exc_info.value.result, ("skip", {}))], "index": 0})
        resolve_stone_shape(session, caster, ABILITIES[STONE_SHAPE_ID], aim=Vec2(x=4, y=3))
        assert get_spell_slots(caster, 4) == 1
        assert caster.action_available is True
    finally:
        _checks.reset(token)

    # Missing L4+ slot rejects atomically without consuming Action.
    set_spell_slots(caster, 4, 0)
    set_spell_slots(caster, 5, 0)
    with pytest.raises(ValueError, match="No level 4\\+ spell slot"):
        resolve_stone_shape(
            session, caster, ABILITIES[STONE_SHAPE_ID], aim=Vec2(x=4, y=3), form="open_passage"
        )
    assert caster.action_available is True


def test_stone_shape_cast_action_and_decide_flow():
    """Live CastAction + DecideAction path routes through area dispatch on genuine stone and resolves."""
    session, caster = _setup_session(class_kit="cleric", slots={4: 1})
    _place_stone_prop(session, caster.position.x + 1, caster.position.y, uid="adj_menhir", kind="cracked_menhir")
    state = session.apply(
        CastAction(
            unit_id=caster.id,
            ability_id=STONE_SHAPE_ID,
            target=Vec2(x=caster.position.x + 1, y=caster.position.y),
            confirm=True,
        )
    )
    assert state.pending_decision is not None
    opt_ids = {o.id for o in state.pending_decision.options}
    assert set(STONE_SHAPE_FORMS) <= opt_ids
    session.apply(DecideAction(decision_id=state.pending_decision.id, option_id="open_passage"))
    caster = session.units[caster.id]
    assert get_spell_slots(caster, 4) == 0
    assert "adj_menhir" not in session.units
    assert any("Stone Shape" in e.text for e in session.combat_log)
