"""Live GameSession tests for Ostrobard SRD 5.2 monster traits & ?check= demos.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``):
- Centaur Trooper Trampling Charge (p. 269)
- Hippogriff Flyby (p. 295)
- Griffon Rend Claw Grapple (p. 292)
- Roc Talons Grapple/Restrained DC 19 & Swoop Drop + Feather Fall mitigation (pp. 129, 317)
"""
from __future__ import annotations

import random

from game import GameSession
from models import Unit, Vec3
from srd.creatures_ostrobard import (
    CENTAUR_TROOPER,
    GRIFFON,
    HIPPOGRIFF,
    ROC,
    apply_ostrobard_block,
)
from srd.dice import Dice
from srd.opportunity import opportunity_observers


def test_hippogriff_flyby_provokes_no_opportunity_attacks() -> None:
    game = GameSession(random.Random(11))
    fighter = game.units["fighter-1"]
    fighter.position = Vec3(x=5, y=5, z=0)
    fighter.reaction_available = True

    hip = apply_ostrobard_block(
        Unit(id="hip-1", name="Hippogriff", kind="hippogriff", controller="ai", position=Vec3(x=6, y=5, z=0)),
        HIPPOGRIFF,
    )
    game.units[hip.id] = hip
    # Moving from adjacent (6, 5) out of melee reach to (8, 5) provokes ZERO OAs due to Flyby!
    observers = opportunity_observers(hip, (6, 5), (8, 5), game.units.values())
    assert observers == []


def test_griffon_rend_applies_grappled_on_hit() -> None:
    game = GameSession(random.Random(13))
    hero = game.units["fighter-1"]
    hero.hp = hero.hp_max = 60
    griff = apply_ostrobard_block(
        Unit(id="griff-1", name="Highland Griffon", kind="griffon", controller="ai", position=Vec3(x=5, y=4, z=0)),
        GRIFFON,
    )
    game.units[griff.id] = griff
    game._use_block_attack(griff, "rend")
    game._block_on_hit(griff, hero, Dice(random.Random(13)))
    assert "grappled" in hero.conditions
    assert "restrained" not in hero.conditions
    assert hero.spell_modifiers["ostrobard_grapple"]["escape_dc"] == 14


def test_centaur_trampling_charge_live_bonus_action() -> None:
    # Pick a seed where the hero fails the DC 14 STR save cleanly
    triggered = False
    for seed in range(40):
        game = GameSession(random.Random(seed))
        hero = game.units["mage-1"]
        hero.strength = 8
        hero.hp = hero.hp_max = 45
        hero.position = Vec3(x=6, y=6, z=0)
        centaur = apply_ostrobard_block(
            Unit(id="cent-1", name="Centaur Trooper", kind="centaur_trooper", controller="ai", position=Vec3(x=6, y=4, z=0)),
            CENTAUR_TROOPER,
        )
        game.units[centaur.id] = centaur
        game._block_turn_plan(centaur, [hero], hero)
        if "prone" in hero.conditions and hero.hp < 45:
            triggered = True
            assert centaur.bonus_available is False
            assert centaur.spell_modifiers["ostrobard_traits"]["trampling_charge_ready"] is False
            break
    assert triggered is True


def test_roc_talons_grapple_restrained_and_swoop_drop_with_and_without_feather_fall() -> None:
    # 1. Without Feather Fall -> takes 4d6 Bludgeoning + Prone + releases grapple
    game = GameSession(random.Random(21))
    hero = game.units["fighter-1"]
    hero.hp = hero.hp_max = 90
    hero.position = Vec3(x=5, y=6, z=0)
    roc = apply_ostrobard_block(
        Unit(id="roc-1", name="Mountain That Fell Roc", kind="roc", controller="ai", position=Vec3(x=5, y=2, z=0)),
        ROC,
    )
    game.units[roc.id] = roc
    game._use_block_attack(roc, "talons")
    game._block_on_hit(roc, hero, Dice(random.Random(21)))
    assert "grappled" in hero.conditions and "restrained" in hero.conditions
    assert hero.spell_modifiers["ostrobard_grapple"]["escape_dc"] == 19

    # Roc's turn: fires Bonus Action Swoop, drops hero for falling damage + Prone, then plans Multiattack!
    attacks = game._block_turn_plan(roc, [hero], hero)
    assert hero.hp < 90
    assert "prone" in hero.conditions
    assert "grappled" not in hero.conditions and "restrained" not in hero.conditions
    assert attacks == ["beak", "talons"]  # Ready to grapple again after releasing!

    # 2. With Ethanfeld Feather-Fall Charm -> 0 falling damage, not Prone!
    game2 = GameSession(random.Random(21))
    hero2 = game2.units["fighter-1"]
    hero2.hp = hero2.hp_max = 90
    hero2.conditions.append("feather_fall_charm")
    roc2 = apply_ostrobard_block(
        Unit(id="roc-2", name="Mountain That Fell Roc", kind="roc", controller="ai", position=Vec3(x=5, y=2, z=0)),
        ROC,
    )
    game2.units[roc2.id] = roc2
    game2._use_block_attack(roc2, "talons")
    game2._block_on_hit(roc2, hero2, Dice(random.Random(21)))
    game2._block_turn_plan(roc2, [hero2], hero2)
    assert hero2.hp == 90
    assert "prone" not in hero2.conditions
    assert "grappled" not in hero2.conditions


def test_ostrobard_check_demos_place_all_four_species() -> None:
    expected = {
        "centaur_trooper": ("place_centaur_trooper_demo", 2, 45),
        "hippogriff": ("place_hippogriff_demo", 2, 26),
        "griffon": ("place_griffon_demo", 2, 59),
        "roc": ("place_roc_demo", 4, 248),
    }
    for kind, (method_name, footprint, hp) in expected.items():
        game = GameSession(random.Random(100))
        getattr(game, method_name)()
        spawned = [u for u in game.units.values() if u.kind == kind]
        assert len(spawned) == 1
        unit = spawned[0]
        assert unit.footprint_w == footprint and unit.footprint_h == footprint
        assert unit.hp_max == hp
        assert unit.facing == "S"


def test_griffon_normal_attack_hit_applies_grapple_once_without_vasan_error() -> None:
    """Normal GameSession attack hit runs _block_on_hit then _vasan_on_hit without crashing."""
    from srd.creatures_vasan import resolve_giant_crab_claw_grapple
    from srd.grapple import held_by

    # Direct Vasan helper must also fail safe on non-Vasan ClawGrappleSpec.
    safe = resolve_giant_crab_claw_grapple(
        GRIFFON, target_size="medium", currently_grappled_ids=[], target_id="fighter-1"
    )
    assert safe.grappled is False and safe.reason == "lacks_claw_grapple"

    hit_seen = False
    for seed in range(40):
        game = GameSession(random.Random(seed))
        game.place_griffon_demo()
        griff = next(u for u in game.units.values() if u.kind == "griffon")
        hero = game.units["fighter-1"]
        hero.hp = hero.hp_max = 80
        hero.armor_class = 10
        hero.position = Vec3(x=griff.position.x - 1, y=griff.position.y, z=0)
        griff.action_available = True
        game._use_block_attack(griff, "rend")
        pending = game._try_resolve_combat(griff.id, hero.id)
        if pending is not None and pending.outcome == "hit":
            hit_seen = True
            assert hero.hp < 80
            assert "grappled" in hero.conditions
            assert "restrained" not in hero.conditions
            assert hero.spell_modifiers["ostrobard_grapple"]["escape_dc"] == 14
            # _vasan_on_hit must not double-apply a Vasan grapple or log a crab claw.
            assert held_by(griff, game.units.values()) == []
            grapple_logs = [e for e in game.combat_log if "Grappled" in e.text]
            assert len(grapple_logs) == 1
            assert "Rend" in grapple_logs[0].text
            break
    assert hit_seen is True


def test_roc_normal_attack_hit_applies_talons_grapple_once_without_vasan_error() -> None:
    """Roc Talons through the normal GameSession attack path must grapple+restrain once without crashing."""
    from srd.creatures_vasan import resolve_giant_crab_claw_grapple
    from srd.grapple import held_by

    safe = resolve_giant_crab_claw_grapple(
        ROC, target_size="medium", currently_grappled_ids=[], target_id="fighter-1"
    )
    assert safe.grappled is False and safe.reason == "lacks_claw_grapple"

    hit_seen = False
    for seed in range(40):
        game = GameSession(random.Random(seed))
        game.place_roc_demo()
        roc = next(u for u in game.units.values() if u.kind == "roc")
        hero = game.units["fighter-1"]
        hero.hp = hero.hp_max = 120
        hero.armor_class = 10
        hero.position = Vec3(x=roc.position.x - 1, y=roc.position.y, z=0)
        roc.action_available = True
        game._use_block_attack(roc, "talons")
        pending = game._try_resolve_combat(roc.id, hero.id)
        if pending is not None and pending.outcome == "hit":
            hit_seen = True
            assert hero.hp < 120
            assert "grappled" in hero.conditions
            assert "restrained" in hero.conditions
            assert hero.spell_modifiers["ostrobard_grapple"]["escape_dc"] == 19
            assert held_by(roc, game.units.values()) == []
            grapple_logs = [e for e in game.combat_log if "Grappled" in e.text]
            assert len(grapple_logs) == 1
            assert "Talons" in grapple_logs[0].text
            break
    assert hit_seen is True


def test_giant_crab_normal_attack_still_applies_vasan_claw_grapple() -> None:
    """Guarding _vasan_on_hit by VasanClawGrappleSpec must preserve Giant Crab claw grapple."""
    from srd.creatures_vasan import GIANT_CRAB, apply_vasan_block
    from srd.grapple import held_by

    hit_seen = False
    for seed in range(40):
        game = GameSession(random.Random(seed))
        hero = game.units["fighter-1"]
        hero.hp = hero.hp_max = 60
        hero.armor_class = 10
        hero.position = Vec3(x=5, y=5, z=0)
        crab = apply_vasan_block(
            Unit(id="crab-1", name="Giant Crab", kind="giant_crab", controller="ai", position=Vec3(x=5, y=4, z=0)),
            GIANT_CRAB,
        )
        crab.action_available = True
        game.units[crab.id] = crab
        pending = game._try_resolve_combat(crab.id, hero.id)
        if pending is not None and pending.outcome == "hit":
            hit_seen = True
            assert "grappled" in hero.conditions
            assert [u.id for u in held_by(crab, game.units.values())] == [hero.id]
            assert any(e["spell"] == "grapple" and e["dc"] == 11 for e in hero.status_sources)
            break
    assert hit_seen is True


def test_griffon_and_roc_demos_survive_live_http_ai_turns_without_server_error(tmp_path) -> None:
    """End-to-end HTTP demo check: Griffon & Roc AI turns attack and settle with HTTP 200 (never 500)."""
    from fastapi.testclient import TestClient
    import main as backend_main
    from persist import JsonStore, set_store
    from test_session_runtime import Tab

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(backend_main.app) as client:
            for demo_param, creature_kind in (("griffon_demo", "griffon"), ("roc_demo", "roc")):
                tab = Tab(client)
                resp = tab.post(f"/game/init?{demo_param}=true")
                assert resp.status_code == 200, resp.text
                state = resp.json()
                assert any(u["kind"] == creature_kind for u in state["units"])
                # Advance turns and settle all animations/decisions through the real HTTP action endpoint.
                for _ in range(40):
                    if state.get("winner") is not None:
                        break
                    pb = state.get("playback")
                    dec = state.get("pending_decision")
                    if pb is not None:
                        act_type = "settle_move" if pb["kind"] == "move" else "settle_combat"
                        state = tab.action(
                            {"type": act_type},
                            playback_epoch=state["playback_epoch"],
                            playback_id=pb["id"],
                        )
                    elif dec is not None:
                        opt = next((o["id"] for o in dec["options"] if o["id"] == "skip"), dec["options"][0]["id"])
                        state = tab.action({"type": "decide", "decision_id": dec["id"], "option": opt})
                    else:
                        state = tab.action({"type": "end_turn"})
                    if any("Grappled" in entry["text"] for entry in state.get("combat_log", [])):
                        break
    finally:
        set_store(None)
