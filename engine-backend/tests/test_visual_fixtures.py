"""Tests for deterministic F1–F9 visual redesign QA fixtures."""
from __future__ import annotations

import random

from game import GameSession


def _build_fixture(name: str):
    session = GameSession(random.Random(0))
    getattr(session, f"place_{name}_demo")()
    return session.to_state()


def test_visual_fixtures_f1_to_f9_invariants():
    f1 = _build_fixture("visual_f1")
    assert f1.deployment_pending is True
    assert len(f1.deployment_tiles) == 9
    assert f1.selected_unit_id == "fighter-1"

    f2 = _build_fixture("visual_f2")
    area_ids = {area.ability_id for area in f2.areas}
    assert {"spirit_guardians", "sleet_storm"} <= area_ids
    assert f2.selected_unit_id == "mage-1"
    assert any(a.category == "spell" for a in f2.combat_actions)

    f4 = _build_fixture("visual_f4")
    assert any(area.ability_id == "fog_cloud" for area in f4.areas)

    f5 = _build_fixture("visual_f5")
    assert f5.visible_tiles is not None
    assert len(f5.void_tiles) == 4
    visible_set = {(t.x, t.y) for t in f5.visible_tiles}
    discovered_set = {(t.x, t.y) for t in f5.discovered_tiles}
    assert discovered_set - visible_set, "F5 must include discovered-but-unseen terrain memory"
    assert len(visible_set) < f5.width * f5.height, "F5 must cast boulder LOS shadows"

    f6 = _build_fixture("visual_f6")
    assert f6.support_heights_feet, "F6 must expose raised 3D measured surfaces"
    kinds = {u.kind for u in f6.units}
    assert {"giant_spider_natural", "authored_object", "monster_web"} <= kinds
    spiders = [u for u in f6.units if u.kind == "giant_spider_natural"]
    assert len(spiders) == 2
    assert all(s.footprint_w == 2 and s.footprint_h == 2 for s in spiders)

    f7 = _build_fixture("visual_f7")
    assert f7.pending_decision is not None
    assert f7.pending_decision.label == "Shield"
    assert f7.pending_decision.trigger_unit_id == "spear-1"
    assert any(opt.id.startswith("use_") for opt in f7.pending_decision.options)

    f8 = _build_fixture("visual_f8")
    assert f8.selected_unit_id == "fighter-1"
    reachable = {(t.x, t.y) for t in f8.reachable_tiles}
    assert (7, 8) in reachable, "F8 must guarantee reachable tile 4+ tiles away at (7, 8)"

    f9 = _build_fixture("visual_f9")
    downed = [u for u in f9.units if u.hp <= 0]
    assert len(downed) >= 2
    assert any(u.creature_type == "undead" and u.hp <= 0 for u in f9.units)
    assert len(f9.combat_log) >= 4


def test_visual_fixtures_are_deterministic():
    for idx in (1, 2, 4, 5, 6, 7, 8, 9):
        name = f"visual_f{idx}"
        a = _build_fixture(name).model_dump(mode="json")
        b = _build_fixture(name).model_dump(mode="json")
        # Ignore per-session random epoch tokens.
        for payload in (a, b):
            payload.pop("playback_epoch", None)
            payload.pop("session_instance", None)
        assert a == b, f"{name} produced non-deterministic state across runs"


def test_presentation_passthrough_routes_and_terrain():
    from models import MoveAction, SelectAction, Vec2

    session = GameSession(random.Random(1008))
    session.place_visual_f8_demo()
    session.difficult_terrain.add((7, 10))
    # Re-select so _reachable reflects difficult_terrain cleanly.
    state = session.apply(SelectAction(unit_id="fighter-1"))
    assert Vec2(x=7, y=10) in state.difficult_tiles
    assert state.arena_biome == "marsh"
    assert set(state.reachable_routes.keys()) == {f"{t.x},{t.y}" for t in state.reachable_tiles}

    route = state.reachable_routes["7,8"]
    assert route.path[0] == Vec2(x=7, y=12)
    assert route.path[-1] == Vec2(x=7, y=8)
    assert route.cost >= 4.0

    # Verify preview route matches the exact MovePlayback.path produced by MoveAction.
    moved = session.apply(MoveAction(unit_id="fighter-1", target=Vec2(x=7, y=8)))
    assert moved.move_playback is not None
    assert moved.move_playback.path == route.path

    # Deployment pending suppresses reachable_routes just like reachable_tiles.
    f1 = _build_fixture("visual_f1")
    assert f1.reachable_tiles == []
    assert f1.reachable_routes == {}

    # Measured interior room reports interior biome.
    f6 = _build_fixture("visual_f6")
    assert f6.arena_biome == "interior"


def test_combat_playback_damage_type_and_target_results():
    from models import AttackAction, CastAction, DecideAction
    from srd.dice import ScriptedRng

    # 1. Shield reaction decision exposes trigger_unit_id and resolves with damage_type + target_results.
    session = GameSession(ScriptedRng([14] + [4] * 200))
    session.place_visual_f7_demo()
    st = session.to_state()
    assert st.pending_decision is not None
    assert st.pending_decision.unit_id == "mage-1"
    assert st.pending_decision.trigger_unit_id == "spear-1"
    assert st.pending_decision.icon == "shield_of_faith"

    after_skip = session.apply(
        DecideAction(decision_id=st.pending_decision.id, option_id="skip")
    )
    assert after_skip.playback is not None
    assert after_skip.playback.kind == "combat"
    assert after_skip.playback.damage_type != ""
    assert len(after_skip.playback.target_results) == 1
    assert after_skip.playback.target_results[0].unit_id == "mage-1"
    assert after_skip.playback.target_results[0].damage == after_skip.playback.damage

    # 2. Spell attack (Fire Bolt) populates damage_type='fire' and target_results.
    spell_session = GameSession(ScriptedRng([18, 7] + [4] * 100))
    spell_session.place_visual_f8_demo()
    mage = spell_session.units["mage-1"]
    enemy = next(u for u in spell_session.units.values() if u.controller == "ai")
    enemy.position.x = mage.position.x
    enemy.position.y = mage.position.y - 3
    spell_session.active_unit_id = "mage-1"
    spell_session.selected_unit_id = "mage-1"
    cast_state = spell_session.apply(
        CastAction(unit_id="mage-1", ability_id="fire_bolt", target_id=enemy.id)
    )
    assert cast_state.playback is not None
    assert cast_state.playback.kind == "combat"
    assert cast_state.playback.damage_type == "fire"
    assert len(cast_state.playback.target_results) == 1
    assert cast_state.playback.target_results[0].unit_id == enemy.id
    assert cast_state.playback.target_results[0].damage_type == "fire"

    # 3. Melee weapon attack populates damage_type and target_results.
    melee_session = GameSession(ScriptedRng([18, 6] + [4] * 100))
    melee_session.place_visual_f8_demo()
    fighter = melee_session.units["fighter-1"]
    foe = next(u for u in melee_session.units.values() if u.controller == "ai")
    foe.position.x = fighter.position.x
    foe.position.y = fighter.position.y - 1
    atk_state = melee_session.apply(
        AttackAction(unit_id="fighter-1", target_id=foe.id)
    )
    assert atk_state.playback is not None
    assert atk_state.playback.kind == "combat"
    assert atk_state.playback.damage_type != ""
    assert len(atk_state.playback.target_results) == 1
    assert atk_state.playback.target_results[0].unit_id == foe.id
    assert atk_state.playback.target_results[0].damage == atk_state.playback.damage


def test_visual_f6_end_turn_and_full_round_ai_resolution():
    """Regression: ?check=visual_f6 End Turn must not fail with botanical_flight_encounter_mismatch.

    SRD 5.2 Giant Spider pp350-351, Breaking Objects pp177-178, Size/Space p16,
    rules/SRD_CC_v5.2.pdf; see NOTICE.
    """
    from models import (
        DecideAction,
        EndTurnAction,
        MoveAction,
        SettleCombatAction,
        SettleMoveAction,
    )

    session = GameSession(random.Random(0))
    session.place_visual_f6_demo()
    assert session.botanical_context is not None
    assert session.arena_encounter_id == session.botanical_context.encounter_id

    st = session.to_state()
    assert st.reachable_tiles
    session.apply(MoveAction(unit_id="fighter-1", target=st.reachable_tiles[0]))
    while session.to_state().move_playback is not None:
        session.apply(SettleMoveAction())

    # Play through at least 2 full rounds (all 4 heroes + both AI Giant Spiders).
    turns_ended = 0
    for _ in range(10):
        for _ in range(32):
            cur = session.to_state()
            if cur.pending_decision is not None:
                session.apply(
                    DecideAction(
                        decision_id=cur.pending_decision.id,
                        option_id=cur.pending_decision.options[-1].id,
                    )
                )
            elif cur.move_playback is not None:
                session.apply(SettleMoveAction())
            elif cur.playback is not None:
                session.apply(SettleCombatAction())
            else:
                break
        if session.combat_over:
            break
        session.apply(EndTurnAction())
        turns_ended += 1
        if session.round_number >= 3:
            break

    assert turns_ended >= 4
    assert session.round_number >= 2 or session.combat_over


def test_visual_f6_reset_does_not_poison_subsequent_demos_or_sandbox():
    """Regression: opening visual_f6 must not leave _botanical_scene_owner across reset()."""
    from fastapi.testclient import TestClient
    import demo_catalog
    from main import app
    from test_session_runtime import Tab

    with TestClient(app) as client:
        tab = Tab(client)
        r_f6 = tab.post("/game/init?visual_f6_demo=true")
        assert r_f6.status_code == 200, r_f6.text

        # Sandbox init in the exact same session must succeed (was 500 object_support_exact_current_hero_required).
        r_sandbox = tab.post("/game/init?encounter=attacking&approach=S")
        assert r_sandbox.status_code == 200, r_sandbox.text

        # Every demo after visual_f6 in SPECIAL_DEMOS must also open cleanly on the same session.
        demo_keys = list(demo_catalog.SPECIAL_DEMOS.keys())
        after_f6 = demo_keys[demo_keys.index("visual_f6") + 1 :]
        assert after_f6, "Expected demos listed after visual_f6"
        r_f6_again = tab.post("/game/init?visual_f6_demo=true")
        assert r_f6_again.status_code == 200, r_f6_again.text
        for name in after_f6:
            resp = tab.post(f"/game/init?{name}_demo=true")
            assert resp.status_code == 200, f"Demo {name} failed after visual_f6: {resp.text}"


def _comparable(state) -> dict:
    payload = state.model_dump(mode="json")
    payload.pop("playback_epoch", None)  # Random for every session.
    return payload


def _next_fights(session: GameSession, seed: int) -> dict[str, dict]:
    """The two calls main.game_init makes, each from the same point of the session's own dice."""
    fights = {}
    session.rng.seed(seed)
    session.reset()
    session.place_troll_demo()
    fights["troll"] = _comparable(session.to_state())
    session.rng.seed(seed)
    session.reset(encounter="attacking", approach="S")
    session.begin_deployment()
    fights["sandbox"] = _comparable(session.to_state())
    return fights


def test_fights_after_visual_f6_match_a_session_that_never_opened_it():
    """Regression: the measured room's owners, props and dice must all end with the next reset."""
    from models import EndTurnAction, SettleCombatAction, SettleMoveAction

    used = GameSession(random.Random(0))
    own_dice = used.rng
    used.place_visual_f6_demo()
    assert used.rng is not own_dice
    used.apply(EndTurnAction())
    while used.to_state().playback is not None:
        moving = used.to_state().move_playback is not None
        used.apply(SettleMoveAction() if moving else SettleCombatAction())

    used.reset()
    assert used.rng is own_dice
    clean = GameSession(random.Random(0))
    assert _next_fights(used, 5) == _next_fights(clean, 5)


def test_every_visual_fixture_returns_the_dice_of_the_session():
    """Regression: visual_f7 left a scripted die behind that rolls 3 until it runs out."""
    session = GameSession(random.Random(0))
    own_dice = session.rng
    for idx in range(1, 10):
        if idx == 3:  # F3 is F2 seen from another side.
            continue
        getattr(session, f"place_visual_f{idx}_demo")()
        assert session.rng is not own_dice, f"F{idx} must roll its own fixed dice"
        session.reset_arena(4, 4)
        assert session.rng is own_dice, f"F{idx} kept its dice after a reset"


def test_visual_f6_then_troll_demo_and_sandbox_over_the_api():
    """Regression: HTTP 500 object_support_exact_current_hero_required after visual_f6."""
    from fastapi.testclient import TestClient
    from main import app
    from test_session_runtime import Tab

    room_kinds = {"giant_spider_natural", "authored_object", "monster_web"}
    with TestClient(app, raise_server_exceptions=False) as client:
        tab = Tab(client)
        for query in ("troll_demo=true", "encounter=attacking&approach=S"):
            room = tab.post("/game/init?visual_f6_demo=true")
            assert room.status_code == 200, room.text
            assert room_kinds <= {u["kind"] for u in room.json()["units"]}
            tab.action({"type": "end_turn"})

            opened = tab.post(f"/game/init?{query}")
            assert opened.status_code == 200, f"{query}: {opened.text}"
            state = opened.json()
            assert state == tab.read()
            assert not room_kinds & {u["kind"] for u in state["units"]}
            assert not state["support_heights_feet"]
            assert state["arena_biome"] != "interior"
            assert any(u["controller"] == "player" for u in state["units"])
            assert any(u["controller"] == "ai" for u in state["units"])
