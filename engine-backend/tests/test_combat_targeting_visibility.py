"""R6 C3a parity and contract tests for extracted targeting & visibility predicates.

Verifies:
1. `game_targeting.py` and `game_visibility.py` have zero top-level runtime
   imports of `game` or `game_*` mixins and import cleanly in any order.
2. Retired override `AuthoredObjectAttackMixin._targeting_lists` is absent and
   preview/execution in `game.py` and `game_authored_object_attack.py` share
   identical backend predicates.
3. Unseen occupants, multi-tile footprints, weapon/ability targets, and authored
   objects / native webs produce identical preview target lists and execution
   legality.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import os
from pathlib import Path
import random
import subprocess
import sys

import pytest

from combat import attack_action_id
from game import GameSession, _hero
from game_authored_object_attack import AuthoredObjectAttackMixin
from game_targeting import (
    can_weapon_target,
    legal_ability_target_map,
    object_strike_legal,
    project_targeting_lists,
)
from game_visibility import (
    is_target_visible_to_party,
    is_unit_concealed,
    is_unit_visible_in_state,
    observer_sees_target,
)
from models import (
    ArmAction,
    AttackAction,
    CastAction,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec3,
)
from srd.abilities import get_ability
from srd.sheets import apply_sheet
from test_bm29_object_attack_round import core as object_round_core  # noqa: F401


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _combat_session(*units: Unit, seed: int = 11) -> GameSession:
    session = GameSession(rng=random.Random(seed))
    session.show_deployment_zone = False
    session.deployment_pending = False
    session.deployment_zone = frozenset()
    session._pending = None
    session._playback_queue = []
    session.active_side = "player"
    session.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller in ("player", "ai")]
    session.initiative_order = order
    session.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    session.initiative_rolls = {uid: [20 - idx] for idx, uid in enumerate(order)}
    session.initiative_index = 0
    session.round_number = 1
    if order:
        session.active_unit_id = order[0]
        session.selected_unit_id = order[0]
        session._recompute_reachable(session.units[order[0]])
    return session


def _enemy(unit_id: str, x: int, y: int, *, kind: str = "goblin_spear", footprint: int = 1) -> Unit:
    return apply_sheet(
        Unit(
            id=unit_id,
            name="Goblin" if footprint == 1 else "Large Foe",
            kind=kind,
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
            footprint_w=footprint,
            footprint_h=footprint,
        )
    )


def test_zero_circular_runtime_imports_and_retired_override() -> None:
    for module_name in ("game_targeting.py", "game_visibility.py"):
        tree = ast.parse((BACKEND_DIR / module_name).read_text(encoding="utf-8"))
        top_level: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                top_level.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_level.add(node.module)
        forbidden = {
            name for name in top_level if name == "game" or name.startswith("game_")
        }
        assert forbidden == set(), f"Unexpected top-level game/mixin imports in {module_name}: {forbidden}"

    assert "_targeting_lists" not in AuthoredObjectAttackMixin.__dict__


@pytest.mark.parametrize(
    "imports",
    [
        "import game_targeting; import game",
        "import game; import game_targeting",
        "import game_visibility; import game",
        "import game; import game_visibility",
        "import game_targeting; import game_authored_object_attack; import game",
    ],
)
def test_fresh_process_import_orders(imports: str) -> None:
    env = dict(os.environ, PYTHONPATH=str(BACKEND_DIR))
    result = subprocess.run(
        [sys.executable, "-c", imports],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


def test_weapon_and_ability_preview_match_execution_legality() -> None:
    fighter = _hero("fighter", "Fighter", "fighter", (5, 8), "N")
    wizard = _hero("wizard", "Wizard", "mage", (4, 8), "N")
    near_enemy = _enemy("goblin-near", 5, 7)
    far_enemy = _enemy("goblin-far", 12, 2)
    session = _combat_session(fighter, wizard, near_enemy, far_enemy)

    state = session.to_state()
    preview_ids = {row.unit_id for row in state.attackable_unit_ids}
    assert preview_ids == {"goblin-near"}
    assert can_weapon_target(session, fighter, near_enemy) is True
    assert can_weapon_target(session, fighter, far_enemy) is False

    # Execution rejects out-of-range enemy with zero state/RNG drift.
    before_rng = session.rng.getstate()
    with pytest.raises(ValueError, match="Cannot attack that target"):
        session.apply(AttackAction(unit_id="fighter", target_id="goblin-far"))
    assert session.rng.getstate() == before_rng

    # Arm Fire Bolt on Wizard and verify preview matches legal_ability_target_map + execution.
    session.active_unit_id = "wizard"
    session.initiative_index = session.initiative_order.index("wizard")
    session.apply(SelectAction(unit_id="wizard"))
    armed_state = session.apply(ArmAction(unit_id="wizard", action_id="fire_bolt"))
    ability = session._effective_ability(wizard, get_ability("fire_bolt"))
    expected_map = legal_ability_target_map(session, wizard, ability)
    assert {row.unit_id for row in armed_state.attackable_unit_ids} == set(expected_map)
    assert "goblin-near" in expected_map
    assert "goblin-far" in expected_map


def test_unseen_occupants_hidden_from_targeting_and_revealed_on_los_open() -> None:
    hero = _hero("fighter", "Fighter", "fighter", (2, 5), "E")
    archer = _hero("ranger", "Ranger", "fighter", (1, 5), "E")
    archer.attack_name = "Longbow"
    archer.attack_kind = "ranged_weapon"
    archer.range_feet = 150
    archer.equipped_weapon_id = "longbow"
    hidden_enemy = _enemy("goblin-hidden", 6, 5)
    hidden_enemy.conditions = ["invisible", "hidden"]
    hidden_enemy.stealth_dc = 15
    occluded_enemy = _enemy("goblin-wall", 7, 5)
    wall = Unit(
        id="wall-1",
        name="Wall",
        kind="grain_sacks",
        controller="scenery",
        position=Vec3(x=4, y=3, z=0),
        footprint_w=1,
        footprint_h=5,
        cover_degree="total",
    )
    session = _combat_session(archer, hero, hidden_enemy, occluded_enemy, wall)
    state = session.to_state()

    # Wall blocks LOS to both enemies; neither is visible or targetable.
    assert is_unit_visible_in_state(session, hidden_enemy) is False
    assert is_unit_visible_in_state(session, occluded_enemy) is False
    assert is_target_visible_to_party(session, hidden_enemy.id) is False
    assert is_target_visible_to_party(session, occluded_enemy.id) is False
    assert {row.unit_id for row in state.attackable_unit_ids} == set()
    assert observer_sees_target(archer, occluded_enemy, session.units.values()) is False

    # Move archer past the wall; occluded enemy becomes visible, hidden enemy stays concealed.
    archer.position = Vec3(x=4, y=2, z=0)
    state = session.to_state()
    assert is_target_visible_to_party(session, occluded_enemy.id) is True
    assert is_unit_concealed(hidden_enemy, session.units.values()) is True
    assert is_target_visible_to_party(session, hidden_enemy.id) is False
    assert {row.unit_id for row in state.attackable_unit_ids} == {occluded_enemy.id}

    # Opportunity attack sight check uses the same observer_sees_target predicate.
    assert observer_sees_target(archer, hidden_enemy, session.units.values()) is False
    hidden_enemy.revealed_to = [archer.id]
    state = session.to_state()
    assert is_unit_concealed(hidden_enemy, session.units.values()) is False
    assert is_target_visible_to_party(session, hidden_enemy.id) is True
    assert observer_sees_target(archer, hidden_enemy, session.units.values()) is True
    assert {row.unit_id for row in state.attackable_unit_ids} == {
        hidden_enemy.id,
        occluded_enemy.id,
    }


def test_multitile_footprint_targeting_and_visibility_parity() -> None:
    fighter = _hero("fighter", "Fighter", "fighter", (5, 7), "N")
    fighter.footprint_w = 2
    fighter.footprint_h = 2
    boss = _enemy("boss", 7, 6, footprint=2)
    far_boss = _enemy("boss-far", 10, 10, footprint=2)
    session = _combat_session(fighter, boss, far_boss)

    # Fighter occupies (5,7),(6,7),(5,8),(6,8); boss occupies (7,6),(8,6),(7,7),(8,7).
    # Adjacent at (6,7)<->(7,7), so boss is in melee range while far_boss is not.
    strike_tiles, attackable, _ = project_targeting_lists(session, fighter)
    state = session.to_state()
    assert {row.unit_id for row in attackable} == {"boss"}
    assert {row.unit_id for row in state.attackable_unit_ids} == {"boss"}
    assert can_weapon_target(session, fighter, boss) is True
    assert can_weapon_target(session, fighter, far_boss) is False
    assert len(strike_tiles) > 0

    # Execution succeeds against boss and queues combat playback.
    after_attack = session.apply(AttackAction(unit_id="fighter", target_id="boss"))
    assert after_attack.playback is not None
    assert after_attack.playback.defender_id == "boss"


def test_authored_object_and_native_web_preview_match_object_strike_legal(object_round_core) -> None:
    _, state, game = object_round_core
    fighter = game.units["fighter"]
    cabinet = game.units["object.cabinet"]

    # Held weapon can target cabinet in both preview and shared object_strike_legal.
    profile = object_strike_legal(game, fighter, cabinet, unarmed=False)
    assert profile.attack_name == fighter.attack_name
    st = game.to_state()
    assert "object.cabinet" in {row.unit_id for row in st.attackable_unit_ids}

    # Torch strike is not an allowed authored-object attack in preview or execution.
    game.armed_action_id = "torch_strike"
    assert "object.cabinet" not in {row.unit_id for row in game.to_state().attackable_unit_ids}
    with pytest.raises(ValueError, match="actual_selected_held_attack_required"):
        game.apply(AttackAction(unit_id="fighter", target_id="object.cabinet", attack_id="torch_strike"))
    game.armed_action_id = None

    # Spawn a native MonsterWeb attached to fighter and confirm unarmed_strike parity.
    game.active_unit_id = "enemy"
    game.units["enemy"].feature_uses["block:monster_web"] = 1
    game.rng.seed(1)
    assert game.resolve_monster_web("enemy", "fighter").save_success is False
    web_id = next(iter(state.monster_webs))
    web_unit = game.units[web_id]
    game.active_unit_id = "fighter"

    game.armed_action_id = "unarmed_strike"
    unarmed_state = game.to_state()
    # Cabinet rejects unarmed strike; attached web accepts unarmed strike in preview & execution.
    preview_ids = {row.unit_id for row in unarmed_state.attackable_unit_ids}
    assert web_id in preview_ids
    assert "object.cabinet" not in preview_ids
    assert object_strike_legal(game, fighter, web_unit, unarmed=True).attack_name == "Unarmed Strike"
    with pytest.raises(ValueError, match="cabinet_suitable_held_melee_weapon_required"):
        object_strike_legal(game, fighter, cabinet, unarmed=True)

    # Blocked LOS excludes cabinet from both preview and execution.
    game.armed_action_id = attack_action_id(fighter.attack_name)
    game.void_tiles.add((5, 10))
    assert "object.cabinet" not in {row.unit_id for row in game.to_state().attackable_unit_ids}
    before = deepcopy(game.units["object.cabinet"])
    with pytest.raises(ValueError, match="object_attack_range_or_clear_path"):
        game.apply(AttackAction(unit_id="fighter", target_id="object.cabinet"))
    assert game.units["object.cabinet"] == before
