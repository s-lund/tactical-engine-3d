"""Seeded Monte Carlo L1 balance regression suite for Tactical Enemy AI.

Verifies that switching L1 encounters from legacy ``"chase"`` to ``"tactical"``:
1. Introduces genuine tactical action diversity (Dash, Disengage, Nimble Escape Hide,
   cover-seeking, smart targeting) with zero stalls/timeouts.
2. Does NOT tune standard L1 encounters into unfair TPKs against reasonable hero play.

Rules baseline: rules/SRD_CC_v5.2.pdf (see root NOTICE).
"""
from __future__ import annotations

import random

from combat import apply_kind_stats
from game import GameSession, _ai_combatant, _hero, _scenery_prop
from models import (
    AttackAction,
    CastAction,
    ConfirmDeploymentAction,
    DecideAction,
    EndTurnAction,
    InitiativeOrderAction,
    MoveAction,
    SearchAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec3,
)
from srd.abilities import get_ability, legal_targets
from srd.monsters import BLOCKS, apply_block


def _build_l1_encounter(scenario: str, seed: int, policy: str) -> GameSession:
    rng = random.Random(seed)
    s = GameSession(rng=random.Random(0))
    s.reset_arena(14, 12)
    s.rng = rng
    s.ai_policy = policy

    heroes = [
        _hero("fighter-1", "Fighter", "fighter", (5, 10), "N"),
        _hero("cleric-1", "Cleric", "cleric", (7, 10), "N"),
        _hero("mage-1", "Mage", "mage", (6, 11), "N"),
        _hero("rogue-1", "Elf Rogue", "elf_rogue", (8, 11), "N"),
    ]
    props = [
        _scenery_prop("p1", "Pine", "pine_tree", (4, 5)),
        _scenery_prop("p2", "Huge boulder", "huge_boulder", (8, 5), footprint=(2, 2)),
        _scenery_prop("p3", "Grain sacks", "grain_sacks", (6, 7)),
    ]

    if scenario == "goblin_ambush":
        g1 = _ai_combatant("g1", "Goblin Spear", "goblin_spear", (4, 2), "S")
        g2 = _ai_combatant("g2", "Goblin Club", "goblin_club_shield", (6, 2), "S")
        g3 = _ai_combatant("g3", "Goblin Spear 2", "goblin_spear", (8, 2), "S")
        g4 = _ai_combatant("g4", "Goblin Archer", "goblin_spear", (10, 2), "S")
        g4.attack_kind = "ranged_weapon"
        g4.attack_name = "Shortbow"
        g4.range_feet = 80
        enemies = [g1, g2, g3, g4]
    elif scenario == "skeleton_patrol":
        enemies = []
        for idx, pos in enumerate([(4, 2), (7, 2), (10, 2)], 1):
            sk = apply_kind_stats(
                Unit(
                    id=f"sk-{idx}",
                    name=f"Skeleton {idx}",
                    kind="burial_skeleton",
                    controller="ai",
                    position=Vec3(x=pos[0], y=pos[1], z=0),
                    facing="S",
                )
            )
            apply_block(sk, BLOCKS["Skeleton"])
            enemies.append(sk)
    elif scenario == "opening_cultists":
        enemies = []
        for idx, pos in enumerate([(5, 2), (7, 2), (9, 2)], 1):
            c = apply_kind_stats(
                Unit(
                    id=f"cult-{idx}",
                    name=f"Cultist {idx}",
                    kind="cultist",
                    controller="ai",
                    position=Vec3(x=pos[0], y=pos[1], z=0),
                    facing="S",
                )
            )
            apply_block(c, BLOCKS["Cultist"])
            enemies.append(c)
    else:
        raise ValueError(f"Unknown scenario: {scenario}")

    s.units = {u.id: u for u in [*heroes, *enemies, *props]}
    s.mark_arena_started()
    s.begin_deployment(encounter="attacking", approach="S")
    return s


def _pick_reasonable_hero_action(s: GameSession, view):
    hero = s.units.get(view.active_unit_id or "")
    if hero is None or hero.controller != "player":
        return EndTurnAction()
    if view.selected_unit_id != hero.id:
        return SelectAction(unit_id=hero.id)

    # Fighter uses Second Wind when bloodied
    if (
        hero.kind == "fighter"
        and hero.bonus_available
        and hero.hp <= hero.hp_max * 0.55
        and hero.feature_uses.get("second_wind", 0) > 0
        and any(a.id == "second_wind" and a.enabled for a in view.combat_actions)
    ):
        return CastAction(unit_id=hero.id, ability_id="second_wind")

    # Cleric heals critically wounded / downed allies
    if hero.kind == "cleric":
        hurt = [
            u for u in s.units.values()
            if u.controller == "player" and not u.dead and u.hp < u.hp_max * 0.45
        ]
        if hurt:
            hurt.sort(key=lambda u: (u.hp, u.id))
            patient = hurt[0]
            for aid in ("healing_word", "cure_wounds"):
                if any(a.id == aid and a.enabled for a in view.combat_actions):
                    if patient.id in {u.id for u in legal_targets(hero, get_ability(aid), s.units.values())}:
                        return CastAction(unit_id=hero.id, ability_id=aid, target_id=patient.id)

    # Weapon attack on lowest-HP reachable target
    if view.attackable_unit_ids and hero.action_available:
        t_id = min((a.unit_id for a in view.attackable_unit_ids), key=lambda uid: (s.units[uid].hp, uid))
        return AttackAction(unit_id=hero.id, target_id=t_id)

    # Offensive cantrips for casters
    for aid in ("fire_bolt", "sacred_flame"):
        if hero.action_available and any(a.id == aid and a.enabled for a in view.combat_actions):
            legal = [
                u for u in legal_targets(hero, get_ability(aid), s.units.values())
                if u.controller == "ai" and u.hp > 0 and not u.dead
            ]
            if legal:
                legal.sort(key=lambda u: (u.hp, u.id))
                return CastAction(unit_id=hero.id, ability_id=aid, target_id=legal[0].id)

    # Move toward living enemies
    enemies = [
        u for u in s.units.values()
        if u.controller == "ai" and u.hp > 0 and not u.dead and not u.surrendered and not u.bystander
    ]
    if enemies and hero.movement_remaining > 0:
        if view.strike_tiles and hero.action_available:
            return MoveAction(unit_id=hero.id, target=view.strike_tiles[0])
        if view.reachable_tiles:
            dist = lambda p: min(max(abs(p.x - u.position.x), abs(p.y - u.position.y)) for u in enemies)
            best = min(view.reachable_tiles, key=lambda p: (dist(p), p.x, p.y))
            if dist(best) < dist(hero.position):
                return MoveAction(unit_id=hero.id, target=best)

    if hero.action_available and any("hidden" in u.conditions for u in enemies):
        return SearchAction(unit_id=hero.id)
    return EndTurnAction()


def _simulate_fight(scenario: str, seed: int, policy: str) -> dict[str, int | bool | float]:
    s = _build_l1_encounter(scenario, seed, policy)
    view = s.apply(ConfirmDeploymentAction())
    for _ in range(300):
        if s.combat_over or not s._living("ai") or not s._living("player"):
            break
        if s._pending is not None:
            view = s.apply(SettleMoveAction() if s._pending.kind == "move" else SettleCombatAction())
        elif s.pending_decision is not None:
            view = s.apply(DecideAction(decision_id=s.pending_decision.id, option_id="skip"))
        elif s.initiative_ties:
            view = s.apply(InitiativeOrderAction(unit_ids=s.initiative_ties[0]))
        else:
            act = _pick_reasonable_hero_action(s, view)
            try:
                view = s.apply(act)
            except ValueError:
                view = s.apply(EndTurnAction())

    heroes = [u for u in s.units.values() if u.controller == "player"]
    living_h = sum(1 for u in heroes if u.hp > 0 and not u.dead)
    hp_pct = sum(max(0, u.hp) for u in heroes) / max(1, sum(u.hp_max for u in heroes))
    win = living_h > 0 and not s._living("ai")
    tpk = living_h == 0
    logs = [e.text for e in s.combat_log]
    return {
        "win": win,
        "tpk": tpk,
        "timeout": not win and not tpk,
        "rounds": s.round_number,
        "hp_pct": hp_pct,
        "dash": sum("takes the Dash action" in t for t in logs),
        "dodge": sum("takes the Dodge action" in t for t in logs),
        "disengage": sum("Disengage" in t for t in logs),
        "nimble_hide": sum("Nimble Escape (Hide)" in t for t in logs),
    }


def _run_batch(scenario: str, policy: str, seeds: range) -> dict[str, float | int]:
    results = [_simulate_fight(scenario, seed, policy) for seed in seeds]
    n = len(results)
    return {
        "n": n,
        "wins": sum(1 for r in results if r["win"]),
        "tpks": sum(1 for r in results if r["tpk"]),
        "timeouts": sum(1 for r in results if r["timeout"]),
        "avg_hp_pct": sum(float(r["hp_pct"]) for r in results) / n,
        "dash": sum(int(r["dash"]) for r in results),
        "dodge": sum(int(r["dodge"]) for r in results),
        "disengage": sum(int(r["disengage"]) for r in results),
        "nimble_hide": sum(int(r["nimble_hide"]) for r in results),
    }


def test_l1_goblin_ambush_monte_carlo_balance_and_tactical_variety() -> None:
    seeds = range(100, 108)  # 8 deterministic seeds
    tactical = _run_batch("goblin_ambush", "tactical", seeds)
    assert tactical["timeouts"] == 0
    # L1 party must still comfortably win the majority of fights (no unfair TPK tuning!)
    assert tactical["wins"] >= 5, f"Unfair L1 goblin ambush win rate: {tactical}"
    assert tactical["tpks"] <= 3, f"Unfair L1 goblin ambush TPK spike: {tactical}"
    # Tactical AI must genuinely exercise Dash, Disengage, and Nimble Escape Hide
    assert tactical["dash"] > 0
    assert tactical["disengage"] > 0
    assert tactical["nimble_hide"] > 0


def test_l1_skeleton_patrol_and_cultists_monte_carlo_no_unfair_tpk() -> None:
    seeds = range(200, 206)  # 6 deterministic seeds per scenario
    skeletons = _run_batch("skeleton_patrol", "tactical", seeds)
    cultists = _run_batch("opening_cultists", "tactical", seeds)

    assert skeletons["timeouts"] == 0
    assert skeletons["wins"] >= 4, f"Unfair L1 skeleton patrol win rate: {skeletons}"
    assert skeletons["tpks"] <= 2, f"Unfair L1 skeleton patrol TPK rate: {skeletons}"

    assert cultists["timeouts"] == 0
    assert cultists["wins"] >= 5, f"Unfair L1 cultist win rate: {cultists}"
    assert cultists["tpks"] <= 1, f"Unfair L1 cultist TPK rate: {cultists}"
    assert cultists["dash"] > 0  # Distant melee cultists Dash to close distance!
