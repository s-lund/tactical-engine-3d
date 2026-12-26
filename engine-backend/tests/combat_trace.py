"""Deterministic combat characterization trace harness for R6 C1–C5.

Records and compares seeded public-action sequences across sandbox, district,
regional, and measured play modes. Captures every action, resulting state,
RNG digest, turn/resource costs, targeting lists, playback queue, pending
decisions, and exact combat-log event order.

Run directly from repo root:
    uv run --project engine-backend --locked python engine-backend/tests/combat_trace.py --compare
    uv run --project engine-backend --locked python engine-backend/tests/combat_trace.py --record
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import re
import sys
from dataclasses import dataclass
from typing import Any, Callable

TESTS_DIR = pathlib.Path(__file__).resolve().parent
BACKEND_DIR = TESTS_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from adventure.progression import apply_class_level
from game import GameSession
from models import (
    ArmAction,
    AttackAction,
    CancelMoveAction,
    CastAction,
    CharacterDraft,
    ConfirmDeploymentAction,
    DecideAction,
    DeployAction,
    EndTurnAction,
    FlightCancelAction,
    FlightMoveAction,
    GameAction,
    GameState,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.character import finalize_character, unit_from_character
from srd.creatures_borders import GLADIATOR, TROLL, apply_borders_block
from srd.sheets import apply_sheet

SCHEMA_VERSION = 1
FIXTURES_DIR = TESTS_DIR / "fixtures" / "combat_traces"

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_HEX_TOKEN_RE = re.compile(r"^[0-9a-fA-F]{12,64}$")


@dataclass(frozen=True)
class ScenarioSpec:
    id: str
    mode: str  # sandbox | district | regional | measured
    seed: int
    mechanics: tuple[str, ...]
    runner: Callable[[int], dict[str, Any]]


class TraceNormalizer:
    """Relationship-preserving normalizer for explicitly transient IDs.

    Only normalizes volatile runtime identities (UUID/hex playback epochs,
    quiet-movement transaction IDs, or UUID-formatted decision/playback IDs)
    using a deterministic first-seen bijection (`<kind>_1`, `<kind>_2`, ...).
    Never normalizes unit IDs, ability IDs, coordinates, roll totals, RNG
    digests, resource counts, or event order.
    """

    def __init__(self) -> None:
        self._maps: dict[str, dict[str, str]] = {}

    def map_id(self, kind: str, value: Any) -> Any:
        if value is None:
            return None
        raw = str(value)
        bucket = self._maps.setdefault(kind, {})
        if raw not in bucket:
            bucket[raw] = f"<{kind}:{len(bucket) + 1}>"
        return bucket[raw]

    def maybe_map_transient(self, kind: str, value: Any) -> Any:
        if value is None:
            return None
        raw = str(value)
        if _UUID_RE.match(raw) or _HEX_TOKEN_RE.match(raw):
            return self.map_id(kind, raw)
        return value


def _rng_digest(rng: random.Random) -> str:
    payload = repr(rng.getstate()).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _serialize_action(action: Any, norm: TraceNormalizer) -> dict[str, Any]:
    if hasattr(action, "model_dump"):
        data = action.model_dump(mode="json")
    elif isinstance(action, dict):
        data = dict(action)
    else:
        data = {"raw": repr(action)}
    if "decision_id" in data and data["decision_id"] is not None:
        data["decision_id"] = norm.maybe_map_transient("decision_id", data["decision_id"])
    if "transaction_id" in data and data["transaction_id"] is not None:
        data["transaction_id"] = norm.map_id("transaction_id", data["transaction_id"])
    if "playback_epoch" in data and data["playback_epoch"] is not None:
        data["playback_epoch"] = norm.map_id("playback_epoch", data["playback_epoch"])
    if "playback_id" in data and data["playback_id"] is not None:
        data["playback_id"] = norm.maybe_map_transient("playback_id", data["playback_id"])
    if isinstance(data.get("action"), dict):
        sub = dict(data["action"])
        if "decision_id" in sub and sub["decision_id"] is not None:
            sub["decision_id"] = norm.maybe_map_transient("decision_id", sub["decision_id"])
        data["action"] = sub
    return data


def _summarize_unit(u: Unit) -> dict[str, Any]:
    slots = {
        str(lvl): int(getattr(u, f"spell_slots_{lvl}", 0))
        for lvl in range(1, 7)
        if int(getattr(u, f"spell_slots_{lvl}", 0)) > 0
        or int(getattr(u, f"spell_slots_{lvl}_max", 0)) > 0
    }
    return {
        "id": u.id,
        "controller": u.controller,
        "hp": u.hp,
        "hp_max": u.hp_max,
        "temp_hp": u.temp_hp,
        "dead": u.dead,
        "position": [u.position.x, u.position.y, u.position.z],
        "facing": u.facing,
        "movement_mode": u.movement_mode,
        "flight_altitude_feet": u.flight_altitude_feet,
        "movement_remaining": round(float(u.movement_remaining), 4),
        "movement_max": round(float(u.movement_max), 4),
        "action_available": bool(u.action_available),
        "bonus_available": bool(u.bonus_available),
        "reaction_available": bool(u.reaction_available),
        "extra_action": bool(u.extra_action),
        "concentrating_ability": u.concentrating_ability,
        "concentration_target_ids": list(u.concentration_target_ids),
        "concentration_rounds_left": u.concentration_rounds_left,
        "conditions": sorted(u.conditions),
        "spell_slots": slots,
        "pact_slots": int(getattr(u, "pact_slots", 0)),
        "feature_uses": {k: int(v) for k, v in sorted(u.feature_uses.items())},
        "status_sources": [
            (
                {
                    "ability_id": s.get("ability_id") or s.get("ability"),
                    "source_id": s.get("source_id") or s.get("caster_id"),
                    "rounds_left": s.get("rounds_left"),
                }
                if isinstance(s, dict)
                else {
                    "ability_id": getattr(s, "ability_id", None),
                    "source_id": getattr(s, "source_id", None),
                    "rounds_left": getattr(s, "rounds_left", None),
                }
            )
            for s in u.status_sources
        ],
    }


def _summarize_playback(state: GameState, norm: TraceNormalizer) -> dict[str, Any] | None:
    pb = state.playback
    if pb is None:
        return None
    base: dict[str, Any] = {
        "kind": pb.kind,
        "id": norm.maybe_map_transient("playback_id", pb.id),
    }
    if pb.kind == "move":
        base.update(
            {
                "unit_id": pb.unit_id,
                "path": [[p.x, p.y] for p in pb.path],
                "altitudes_feet": [round(float(h), 4) for h in (pb.altitudes_feet or [])],
                "cancellable": bool(pb.cancellable),
            }
        )
    else:
        base.update(
            {
                "attacker_id": pb.attacker_id,
                "defender_id": pb.defender_id,
                "target_ids": list(pb.target_ids),
                "outcome": pb.outcome,
                "damage": pb.damage,
                "damage_type": pb.damage_type,
                "attack_name": pb.attack_name,
                "ability_id": pb.ability_id,
                "defender_origin_height_feet": pb.defender_origin_height_feet,
            }
        )
    return base


def _summarize_state(
    session: GameSession | None,
    state: GameState,
    norm: TraceNormalizer,
) -> dict[str, Any]:
    pending_dec = None
    if state.pending_decision is not None:
        pending_dec = {
            "id": norm.maybe_map_transient("decision_id", state.pending_decision.id),
            "label": state.pending_decision.label,
            "icon": state.pending_decision.icon,
            "unit_id": state.pending_decision.unit_id,
            "trigger_unit_id": state.pending_decision.trigger_unit_id,
            "option_ids": [o.id for o in state.pending_decision.options],
        }
    unit_map = (
        session.units
        if session is not None
        else {u.id: u for u in state.units}
    )
    return {
        "round_number": state.round_number,
        "active_unit_id": state.active_unit_id,
        "active_side": state.active_side,
        "selected_unit_id": state.selected_unit_id,
        "deployment_pending": bool(state.deployment_pending),
        "combat_over": bool(getattr(session, "combat_over", False)) if session is not None else False,
        "initiative_order": [
            (e.unit_id if hasattr(e, "unit_id") else str(e)) for e in state.initiative_order
        ],
        "initiative_ties": [
            [
                (item.unit_id if hasattr(item, "unit_id") else str(item))
                for item in (t.unit_ids if hasattr(t, "unit_ids") else t)
            ]
            for t in state.initiative_ties
        ],
        "playback_epoch": norm.map_id("playback_epoch", state.playback_epoch),
        "queue_length": len(session._playback_queue) if session is not None else None,
        "visible_tile_count": (
            len(state.visible_tiles) if state.visible_tiles is not None else None
        ),
        "discovered_tile_count": (
            len(state.discovered_tiles) if state.discovered_tiles is not None else None
        ),
        "units": [_summarize_unit(unit_map[uid]) for uid in sorted(unit_map)],
        "targeting": {
            "reachable_tiles": sorted([t.x, t.y] for t in state.reachable_tiles),
            "attackable_units": sorted(
                (
                    {
                        "unit_id": a.unit_id,
                        "hit_chance": a.hit_chance,
                        "target_ac": a.target_ac,
                    }
                    for a in state.attackable_unit_ids
                ),
                key=lambda row: row["unit_id"],
            ),
            "area_aim_count": len(state.area_aim_tiles),
            "combat_actions": [
                {
                    "id": a.id,
                    "enabled": bool(a.enabled),
                    "reason": a.reason,
                }
                for a in state.combat_actions
            ],
        },
        "playback": _summarize_playback(state, norm),
        "pending_decision": pending_dec,
    }


def _summarize_log_entries(entries: list[Any], start_index: int) -> list[dict[str, Any]]:
    out = []
    for row in entries[start_index:]:
        out.append(
            {
                "kind": row.kind,
                "actor": row.actor,
                "target": row.target,
                "attack_name": row.attack_name,
                "damage": row.damage,
                "text": row.text,
            }
        )
    return out


def _summarize_log_delta(session: GameSession, start_index: int) -> list[dict[str, Any]]:
    return _summarize_log_entries(session.combat_log, start_index)


class TraceRecorder:
    """Executes public actions on a GameSession and records every step."""

    def __init__(
        self,
        *,
        scenario_id: str,
        mode: str,
        seed: int,
        mechanics: tuple[str, ...],
        session: GameSession,
    ) -> None:
        self.scenario_id = scenario_id
        self.mode = mode
        self.seed = seed
        self.mechanics = mechanics
        self.session = session
        self.norm = TraceNormalizer()
        self.steps: list[dict[str, Any]] = []
        self._last_log_len = len(session.combat_log)
        self.initial_state = _summarize_state(session, session.to_state(), self.norm)
        self.initial_rng_sha256 = _rng_digest(session.rng)

    def step(self, action: GameAction, *, expect_error: str | None = None) -> GameState | None:
        idx = len(self.steps)
        serialized = _serialize_action(action, self.norm)
        prev_log = self._last_log_len
        if expect_error is not None:
            try:
                self.session.apply(action)
            except ValueError as exc:
                if expect_error not in str(exc):
                    raise AssertionError(
                        f"Step {idx}: expected ValueError containing {expect_error!r}, got {exc!r}"
                    ) from exc
                state = self.session.to_state()
                self.steps.append(
                    {
                        "index": idx,
                        "action": serialized,
                        "error": str(exc),
                        "rng_sha256": _rng_digest(self.session.rng),
                        "state": _summarize_state(self.session, state, self.norm),
                        "log_delta": _summarize_log_delta(self.session, prev_log),
                    }
                )
                self._last_log_len = len(self.session.combat_log)
                return None
            raise AssertionError(
                f"Step {idx}: expected ValueError containing {expect_error!r}, but action succeeded"
            )

        state = self.session.apply(action)
        self.steps.append(
            {
                "index": idx,
                "action": serialized,
                "error": None,
                "rng_sha256": _rng_digest(self.session.rng),
                "state": _summarize_state(self.session, state, self.norm),
                "log_delta": _summarize_log_delta(self.session, prev_log),
            }
        )
        self._last_log_len = len(self.session.combat_log)
        return state

    def drain_playback(self, *, max_steps: int = 32, skip_decisions: bool = True) -> GameState:
        state = self.session.to_state()
        for _ in range(max_steps):
            if state.pending_decision is not None and skip_decisions:
                opt = (
                    "skip"
                    if any(o.id == "skip" for o in state.pending_decision.options)
                    else state.pending_decision.options[0].id
                )
                state = self.step(
                    DecideAction(decision_id=state.pending_decision.id, option_id=opt)
                )
                assert state is not None
                continue
            if state.playback is None:
                return state
            if state.playback.kind == "move":
                state = self.step(SettleMoveAction())
            else:
                state = self.step(SettleCombatAction())
            assert state is not None
        raise AssertionError("Playback queue did not settle within max_steps")

    def finalize(self) -> dict[str, Any]:
        trace = {
            "schema_version": SCHEMA_VERSION,
            "scenario_id": self.scenario_id,
            "mode": self.mode,
            "seed": self.seed,
            "mechanics": list(self.mechanics),
            "initial_rng_sha256": self.initial_rng_sha256,
            "initial_state": self.initial_state,
            "steps": self.steps,
        }
        verify_normalized_relationships(trace)
        return trace


def verify_normalized_relationships(trace: dict[str, Any]) -> None:
    """Verify that normalized transient IDs preserve referential integrity (fail-closed)."""
    steps = trace.get("steps", [])
    prev_state = trace.get("initial_state", {})
    for step in steps:
        action = step.get("action", {})
        if action.get("type") == "decide" and step.get("error") is None:
            offered = prev_state.get("pending_decision")
            assert offered is not None, (
                f"Step {step['index']}: decide action without preceding pending_decision"
            )
            assert action.get("decision_id") == offered.get("id"), (
                f"Step {step['index']}: decide.decision_id {action.get('decision_id')!r} "
                f"!= offered pending_decision.id {offered.get('id')!r}"
            )
        if action.get("type") == "quiet_move_continue" and step.get("error") is None:
            prev_pending = prev_state.get("quiet_pending")
            assert prev_pending is not None, (
                f"Step {step['index']}: quiet_move_continue without preceding quiet_pending"
            )
            assert action.get("transaction_id") == prev_pending.get("transaction_id"), (
                f"Step {step['index']}: quiet transaction_id mismatch "
                f"{action.get('transaction_id')!r} != {prev_pending.get('transaction_id')!r}"
            )
            if action.get("playback_id") is not None:
                prev_pb = prev_state.get("playback")
                assert prev_pb is not None, (
                    f"Step {step['index']}: quiet_move_continue supplied playback_id "
                    f"{action.get('playback_id')!r} but prior state had no playback"
                )
                assert action.get("playback_id") == prev_pb.get("id"), (
                    f"Step {step['index']}: quiet playback_id mismatch "
                    f"{action.get('playback_id')!r} != {prev_pb.get('id')!r}"
                )
            if action.get("playback_epoch") is not None:
                prev_epoch = prev_state.get("playback_epoch")
                assert prev_epoch is not None, (
                    f"Step {step['index']}: quiet_move_continue supplied playback_epoch "
                    f"{action.get('playback_epoch')!r} but prior state had no playback_epoch"
                )
                assert action.get("playback_epoch") == prev_epoch, (
                    f"Step {step['index']}: quiet playback_epoch mismatch "
                    f"{action.get('playback_epoch')!r} != {prev_epoch!r}"
                )
        prev_state = step.get("state", prev_state)


# ---------------------------------------------------------------------------
# Helpers for deterministic scenario construction
# ---------------------------------------------------------------------------

def _make_unit(
    unit_id: str,
    name: str,
    kind: str,
    controller: str,
    x: int,
    y: int,
    *,
    facing: str = "E",
    level: int = 1,
    hp: int | None = None,
) -> Unit:
    if controller == "player":
        rec = finalize_character(
            CharacterDraft(
                name=name,
                species_id="human",
                background_id="soldier",
                class_id=kind,  # type: ignore[arg-type]
            ),
            character_id=unit_id,
        )
        u = unit_from_character(rec, (x, y), facing, unit_id=unit_id)  # type: ignore[arg-type]
        if level > 1:
            _default_sub = {
                "fighter": "champion",
                "cleric": "life_domain",
                "wizard": "evoker",
                "sorcerer": "draconic_sorcery",
                "rogue": "thief",
            }
            if level >= 3 and not u.subclass and kind in _default_sub:
                u.subclass = _default_sub[kind]
            apply_class_level(u, level)
    else:
        u = apply_sheet(
            Unit(
                id=unit_id,
                name=name,
                kind=kind,  # type: ignore[arg-type]
                controller=controller,  # type: ignore[arg-type]
                position=Vec3(x=x, y=y, z=0),
                facing=facing,  # type: ignore[arg-type]
            )
        )
    if hp is not None:
        u.hp = hp
        u.hp_max = max(u.hp_max, hp)
    return u


def _init_sandbox_combat(
    seed: int,
    units: list[Unit],
    order: list[str],
    *,
    width: int = 14,
    height: int = 14,
    deployment_pending: bool = False,
    encounter_id: str = "trace.sandbox",
) -> GameSession:
    game = GameSession(rng=random.Random(seed))
    game.reset_arena(width, height)
    game.arena_encounter_id = encounter_id
    game.units = {u.id: u for u in units}
    game.deployment_pending = deployment_pending
    game.show_deployment_zone = deployment_pending
    if deployment_pending:
        game.deployment_zone = {(x, y) for x in range(1, 4) for y in range(5, 8)}
        game.initiative_order = []
        game.initiative_counts = {}
        game.initiative_rolls = {}
        game.initiative_index = 0
        game.round_number = 0
        game.active_unit_id = None
        game.active_side = "player"
        game.selected_unit_id = order[0]
    else:
        game.initiative_order = list(order)
        game.initiative_counts = {uid: 20 - i * 2 for i, uid in enumerate(order)}
        game.initiative_rolls = {uid: [20 - i * 2] for i, uid in enumerate(order)}
        game.initiative_index = 0
        game.round_number = 1
        game.active_unit_id = order[0]
        game.active_side = game.units[order[0]].controller  # type: ignore[assignment]
        game._start_individual_turn(game.units[order[0]])
        game.selected_unit_id = order[0]
    game.clear_combat_log()
    return game


# ---------------------------------------------------------------------------
# 8 Seeded Characterization Scenarios
# ---------------------------------------------------------------------------

def _run_sandbox_deployment_and_combat(seed: int) -> dict[str, Any]:
    hero1 = _make_unit("hero_fighter", "Alden", "fighter", "player", 2, 6, facing="E", level=2)
    hero1.hp = 12
    hero2 = _make_unit("hero_cleric", "Sera", "cleric", "player", 2, 7, facing="E", level=2)
    goblin = _make_unit("goblin_1", "Goblin Scout", "goblin_spear", "ai", 5, 6, facing="W", hp=4)
    game = _init_sandbox_combat(
        seed,
        [hero1, hero2, goblin],
        [hero1.id, hero2.id, goblin.id],
        deployment_pending=True,
        encounter_id="trace.sandbox.deploy",
    )
    rec = TraceRecorder(
        scenario_id="sandbox_deployment_and_combat",
        mode="sandbox",
        seed=seed,
        mechanics=("deployment", "limited_resources", "death"),
        session=game,
    )
    # Rejected combat action before confirming formation (proves zero mutation)
    rec.step(
        MoveAction(unit_id=hero1.id, target=Vec2(x=4, y=6)),
        expect_error="Confirm formation",
    )
    # Legal deployment swap/reposition inside deployment_tiles + confirmation
    init_state = game.to_state()
    legal_dep = list(init_state.deployment_targets)
    assert legal_dep, "Expected legal deployment targets"
    rec.step(DeployAction(unit_id=hero1.id, target=legal_dep[0]))
    conf_state = rec.step(ConfirmDeploymentAction())
    assert conf_state is not None
    if conf_state.initiative_ties:
        from models import InitiativeOrderAction
        rec.step(InitiativeOrderAction(unit_ids=list(conf_state.initiative_ties[0])))
    rec.drain_playback()
    # Drive turns until hero1 is active (if goblin or hero2 went first)
    for _ in range(4):
        if game.combat_over or game.active_unit_id == hero1.id:
            break
        if game.active_unit_id is not None and game.units[game.active_unit_id].controller == "player":
            rec.step(EndTurnAction())
            rec.drain_playback()
        else:
            rec.drain_playback()
    if not game.combat_over and game.active_unit_id == hero1.id:
        rec.step(SelectAction(unit_id=hero1.id))
        # Use limited resource (Second Wind bonus action)
        rec.step(CastAction(unit_id=hero1.id, ability_id="second_wind", confirm=True))
        rec.drain_playback()
        # Move toward goblin and attack
        post_sw = game.to_state()
        if post_sw.reachable_tiles:
            closest = min(
                post_sw.reachable_tiles,
                key=lambda t: (abs(t.x - goblin.position.x) + abs(t.y - goblin.position.y), t.x, t.y),
            )
            rec.step(MoveAction(unit_id=hero1.id, target=closest))
            rec.drain_playback()
        post_move = game.to_state()
        if any(a.unit_id == goblin.id for a in post_move.attackable_unit_ids):
            rec.step(AttackAction(unit_id=hero1.id, target_id=goblin.id))
            rec.drain_playback()
        if not game.combat_over and game.active_unit_id == hero1.id:
            rec.step(EndTurnAction())
            rec.drain_playback()
    return rec.finalize()


def _run_sandbox_interruption_reactions_concentration(seed: int) -> dict[str, Any]:
    cleric = _make_unit("hero_cleric", "Sera", "cleric", "player", 4, 6, facing="E", level=3, hp=30)
    fighter = _make_unit("hero_fighter", "Alden", "fighter", "player", 3, 6, facing="E", level=3, hp=34)
    orc = _make_unit("orc_1", "Raider", "goblin_club_shield", "ai", 5, 6, facing="W", hp=22)
    orc.armor_class = 13
    game = _init_sandbox_combat(
        seed,
        [cleric, fighter, orc],
        [cleric.id, orc.id, fighter.id],
        encounter_id="trace.sandbox.oa_conc",
    )
    rec = TraceRecorder(
        scenario_id="sandbox_interruption_reactions_concentration",
        mode="sandbox",
        seed=seed,
        mechanics=("interruption_and_resumption", "reactions", "concentration"),
        session=game,
    )
    # Cast Bless (concentration + 1st-level slot)
    rec.step(
        CastAction(
            unit_id=cleric.id,
            ability_id="bless",
            target_ids=[cleric.id, fighter.id],
            confirm=True,
        )
    )
    rec.drain_playback()
    # Move away from adjacent enemy -> provokes Opportunity Attack reaction and interrupts walk
    state = rec.step(MoveAction(unit_id=cleric.id, target=Vec2(x=1, y=6)))
    assert state is not None
    # Cancel move at first opportunity / settle queued OA + resumed/settled move
    if state.playback is not None and state.playback.kind == "move" and getattr(state.playback, "cancellable", False):
        rec.step(CancelMoveAction(stop=Vec2(x=3, y=7)))
    rec.drain_playback()
    # End cleric turn -> orc acts (attacks if in range or chases)
    rec.step(EndTurnAction())
    rec.drain_playback()
    return rec.finalize()


def _run_sandbox_area_and_limited_resources(seed: int) -> dict[str, Any]:
    wizard = _make_unit("hero_wizard", "Tamsin", "wizard", "player", 2, 6, facing="E", level=5, hp=34)
    if "fireball" not in wizard.granted_abilities:
        wizard.granted_abilities.append("fireball")
    g1 = _make_unit("goblin_a", "Goblin A", "goblin_spear", "ai", 8, 6, facing="W", hp=8)
    g2 = _make_unit("goblin_b", "Goblin B", "goblin_spear", "ai", 9, 6, facing="W", hp=8)
    g3 = _make_unit("goblin_c", "Goblin C", "goblin_club_shield", "ai", 8, 7, facing="W", hp=40)
    game = _init_sandbox_combat(
        seed,
        [wizard, g1, g2, g3],
        [wizard.id, g1.id, g2.id, g3.id],
        encounter_id="trace.sandbox.area",
    )
    rec = TraceRecorder(
        scenario_id="sandbox_area_and_limited_resources",
        mode="sandbox",
        seed=seed,
        mechanics=("area_targets", "limited_resources", "death"),
        session=game,
    )
    # Arm Fireball, preview area, then confirm cast (spends 3rd-level slot + action)
    rec.step(ArmAction(unit_id=wizard.id, action_id="fireball"))
    rec.step(
        CastAction(
            unit_id=wizard.id,
            ability_id="fireball",
            target=Vec2(x=8, y=6),
            confirm=True,
        )
    )
    rec.drain_playback()
    # Attempting to cast Fireball a second time in the same turn must fail cleanly with zero spend
    rec.step(
        CastAction(
            unit_id=wizard.id,
            ability_id="fireball",
            target=Vec2(x=8, y=6),
            confirm=True,
        ),
        expect_error="spell slot",
    )
    rec.step(EndTurnAction())
    rec.drain_playback()
    return rec.finalize()


def _run_sandbox_discovery_and_interruption(seed: int) -> dict[str, Any]:
    scout = _make_unit("hero_fighter", "Veyra", "fighter", "player", 3, 6, facing="E", level=3, hp=34)
    lurker = _make_unit("goblin_hidden", "Hidden Goblin", "goblin_spear", "ai", 9, 6, facing="W", hp=12)
    # Place 1x1 opaque scenery pillars between (3,6) and (9,6) so lurker starts unseen
    boulders = [
        Unit(
            id=f"wall_{wy}",
            name="Stone Pillar",
            kind="cracked_menhir",
            controller="scenery",
            position=Vec3(x=5, y=wy, z=0),
            footprint_w=1,
            footprint_h=1,
            cover_degree="total",
        )
        for wy in (4, 5, 6, 7, 8)
    ]
    game = _init_sandbox_combat(
        seed,
        [scout, lurker, *boulders],
        [scout.id, lurker.id],
        encounter_id="trace.sandbox.discovery",
    )
    game._refresh_visibility()
    rec = TraceRecorder(
        scenario_id="sandbox_discovery_and_interruption",
        mode="sandbox",
        seed=seed,
        mechanics=("discovery", "interruption_and_resumption"),
        session=game,
    )
    # Select scout, then walk north-east around the pillar wall to discover the unseen goblin
    rec.step(SelectAction(unit_id=scout.id))
    first_reach = game.to_state().reachable_tiles
    corner = min(first_reach, key=lambda t: (abs(t.x - 6) + abs(t.y - 3), t.x, t.y))
    state = rec.step(MoveAction(unit_id=scout.id, target=corner))
    assert state is not None
    rec.drain_playback()
    # Resume movement after discovery stop
    post_disc = game.to_state()
    if post_disc.reachable_tiles:
        dest = min(
            post_disc.reachable_tiles,
            key=lambda t: (abs(t.x - lurker.position.x) + abs(t.y - lurker.position.y), t.x, t.y),
        )
        rec.step(MoveAction(unit_id=scout.id, target=dest))
        rec.drain_playback()
    rec.step(EndTurnAction())
    rec.drain_playback()
    return rec.finalize()


def _run_district_combat_encounter(seed: int) -> dict[str, Any]:
    from adventure.district import DistrictSession
    from test_candidate import add_encounter, catalog, package, validate
    from test_district import heroes

    data = package()
    add_encounter(data)
    ir = validate(data)
    district = DistrictSession(ir, heroes(2), catalog=catalog(), rng=random.Random(seed))
    district.execute("accept", expected_revision=district.state.revision)
    district.travel("door", expected_revision=district.state.revision)
    district.execute("fight", expected_revision=district.state.revision, confirmed=True)
    game = district._work.game
    assert game is not None, "DistrictSession did not start live combat GameSession"
    # Pin legacy chase policy for the C1 golden regression trace baseline.
    game.ai_policy = "chase"
    rec = TraceRecorder(
        scenario_id="district_combat_encounter",
        mode="district",
        seed=seed,
        mechanics=("deployment",),
        session=game,
    )
    if game.deployment_pending:
        rec.step(ConfirmDeploymentAction())
    if game.initiative_ties:
        from models import InitiativeOrderAction
        rec.step(InitiativeOrderAction(unit_ids=list(game.initiative_ties[0])))
    rec.drain_playback()
    # Execute active player turn (select + move or dash + end turn)
    active = game.units.get(game.active_unit_id or "")
    if active is not None and active.controller == "player":
        rec.step(SelectAction(unit_id=active.id))
        state = game.to_state()
        if state.attackable_unit_ids:
            rec.step(AttackAction(unit_id=active.id, target_id=state.attackable_unit_ids[0].unit_id))
            rec.drain_playback()
        elif state.reachable_tiles:
            dest = sorted(state.reachable_tiles, key=lambda t: (t.y, t.x))[0]
            rec.step(MoveAction(unit_id=active.id, target=dest))
            rec.drain_playback()
        if not game.combat_over and game.active_unit_id == active.id:
            rec.step(EndTurnAction())
            rec.drain_playback()
    return rec.finalize()


def _run_regional_borders_combat(seed: int) -> dict[str, Any]:
    hero = _make_unit("hero_fighter", "Bram", "fighter", "player", 4, 6, facing="E", level=5, hp=52)
    wizard = _make_unit("hero_wizard", "Tamsin", "wizard", "player", 2, 6, facing="E", level=5, hp=34)
    glad = Unit(
        id="borders_gladiator",
        name="Road Gladiator",
        kind="fighter",
        controller="ai",
        position=Vec3(x=5, y=6, z=0),
        facing="W",
    )
    apply_borders_block(glad, GLADIATOR)
    troll = Unit(
        id="borders_troll",
        name="Caravan Troll",
        kind="troll",
        controller="ai",
        position=Vec3(x=6, y=6, z=0),
        facing="W",
    )
    apply_borders_block(troll, TROLL)
    troll.hp = 6
    game = _init_sandbox_combat(
        seed,
        [hero, wizard, glad, troll],
        [hero.id, wizard.id, troll.id, glad.id],
        encounter_id="encounter.bmb1.troll_wagon_pack",
    )
    rec = TraceRecorder(
        scenario_id="regional_borders_combat",
        mode="regional",
        seed=seed,
        mechanics=("reactions", "limited_resources", "death"),
        session=game,
    )
    # Fighter attacks Gladiator (may trigger Borders Parry +3 AC reaction)
    rec.step(SelectAction(unit_id=hero.id))
    rec.step(AttackAction(unit_id=hero.id, target_id=glad.id))
    rec.drain_playback()
    rec.step(EndTurnAction())
    rec.drain_playback()
    # Wizard casts Fire Bolt on low-HP Troll (suppresses Regeneration & downs/kills on Troll turn)
    rec.step(SelectAction(unit_id=wizard.id))
    rec.step(
        CastAction(
            unit_id=wizard.id,
            ability_id="fire_bolt",
            target_id=troll.id,
            confirm=True,
        )
    )
    rec.drain_playback()
    rec.step(EndTurnAction())
    rec.drain_playback()
    return rec.finalize()


def _run_measured_flight_and_area_volume(seed: int) -> dict[str, Any]:
    from test_bm29a_flight_consumers import ready

    game, caster, target = ready()
    game.rng = random.Random(seed)
    cleric = game.units["cleric"]
    caster.metamagic_choices, caster.metamagic_readied = ["twinned"], "twinned"
    caster.feature_uses["sorcery_points"] = 5
    rec = TraceRecorder(
        scenario_id="measured_flight_and_area_volume",
        mode="measured",
        seed=seed,
        mechanics=("flight", "concentration", "area_targets", "limited_resources"),
        session=game,
    )
    # Cast Fly on caster + cleric (concentration + 3rd-level slot + sorcery points)
    rec.step(
        CastAction(
            unit_id=caster.id,
            ability_id="fly",
            target_ids=[caster.id, cleric.id],
            confirm=True,
        )
    )
    rec.drain_playback()
    # Ascend to 15 ft in measured botanical geometry
    rec.step(
        FlightMoveAction(
            unit_id=caster.id,
            target={"x": 11, "y": 12, "height_feet": 15},
        )
    )
    rec.drain_playback()
    # Advance to cleric turn, ascend cleric to 15 ft as well
    game._start_individual_turn(cleric)
    rec.step(SelectAction(unit_id=cleric.id))
    rec.step(
        FlightMoveAction(
            unit_id=cleric.id,
            target={"x": cleric.position.x, "y": cleric.position.y, "height_feet": 15},
        )
    )
    rec.drain_playback()
    # Return to caster and cast measured 3D air-cone Burning Hands
    game._start_individual_turn(caster)
    rec.step(SelectAction(unit_id=caster.id))
    rec.step(
        CastAction(
            unit_id=caster.id,
            ability_id="burning_hands",
            target=Vec2(x=14, y=12),
            confirm=True,
        )
    )
    rec.drain_playback()
    return rec.finalize()


def _run_measured_quiet_discovery(seed: int) -> dict[str, Any]:
    from game_botanical_quiet_movement import (
        QuietCancelMove,
        QuietDecide,
        QuietMoveBegin,
        QuietMoveContinue,
        QuietSettleCombat,
        QuietSettleMove,
        _QuietXY,
    )
    from test_bm29_quiet_movement import make_session, target

    district = make_session(seed=seed)
    norm = TraceNormalizer()
    steps: list[dict[str, Any]] = []

    def _scene_positions() -> dict[str, list[dict[str, Any]]]:
        out: dict[str, list[dict[str, Any]]] = {}
        for loc_id in sorted(district.state.scene_positions):
            rec = district.state.scene_positions[loc_id]
            out[loc_id] = [
                {
                    "hero_id": h.hero_id,
                    "x": h.x,
                    "y": h.y,
                    "absolute_feet": round(float(h.absolute_feet), 4),
                }
                for h in sorted(rec.heroes, key=lambda row: row.hero_id)
            ]
        return out

    def _snap_quiet(view) -> dict[str, Any]:
        pending = None
        if view.pending is not None:
            pending = {
                "transaction_id": norm.map_id("transaction_id", view.pending.transaction_id),
                "movement_revision": view.pending.movement_revision,
                "finished": bool(view.pending.finished),
            }
        game = district._work.game
        game_summary = (
            _summarize_state(game, view.game, norm)
            if view.game is not None
            else None
        )
        return {
            "district_mode": district.state.mode,
            "district_revision": district.state.revision,
            "elapsed_rounds": district.state.elapsed_rounds,
            "scene_positions": _scene_positions(),
            "quiet_pending": pending,
            "playback_epoch": game_summary["playback_epoch"] if game_summary else None,
            "playback": game_summary["playback"] if game_summary else None,
            "pending_decision": game_summary["pending_decision"] if game_summary else None,
            "game": game_summary,
        }

    def _log_entries(view) -> list[Any]:
        if district._work.game is not None:
            return district._work.game.combat_log
        if view.game is not None:
            return view.game.combat_log
        return []

    initial_state = {
        "district_mode": district.state.mode,
        "district_revision": district.state.revision,
        "elapsed_rounds": district.state.elapsed_rounds,
        "scene_positions": _scene_positions(),
        "quiet_pending": None,
        "playback_epoch": None,
        "playback": None,
        "pending_decision": None,
        "game": None,
    }
    initial_rng = _rng_digest(district._work.rng)
    prev_log = 0

    def _record_quiet_step(req, view) -> None:
        nonlocal prev_log
        entries = _log_entries(view)
        if len(entries) < prev_log:
            prev_log = 0
        steps.append(
            {
                "index": len(steps),
                "action": _serialize_action(req, norm),
                "error": None,
                "rng_sha256": _rng_digest(district._work.rng),
                "state": _snap_quiet(view),
                "log_delta": _summarize_log_entries(entries, prev_log),
            }
        )
        prev_log = len(entries)

    # Phase 1: Begin quiet walk and interrupt via QuietCancelMove (proves interruption & zero state leak)
    req_begin_1 = QuietMoveBegin(type="quiet_move_begin", hero="fighter", target=target(10, 9))
    view = district.begin_quiet_movement(req_begin_1, expected_revision=district.state.revision)
    _record_quiet_step(req_begin_1, view)
    assert view.pending is not None and view.game is not None and view.game.playback is not None
    stop_pt = view.game.playback.path[0]
    req_cancel = QuietMoveContinue(
        type="quiet_move_continue",
        transaction_id=view.pending.transaction_id,
        movement_revision=view.pending.movement_revision,
        action=QuietCancelMove(type="cancel_move", stop=_QuietXY(x=stop_pt.x, y=stop_pt.y)),
        playback_id=view.game.playback.id,
        playback_epoch=view.game.playback_epoch,
    )
    view = district.continue_quiet_movement(req_cancel, expected_revision=district.state.revision)
    _record_quiet_step(req_cancel, view)
    assert view.pending is None

    # Phase 2: Resume quiet walk to (10, 9) and settle every queued step to completion
    req_begin_2 = QuietMoveBegin(type="quiet_move_begin", hero="fighter", target=target(10, 9))
    view = district.begin_quiet_movement(req_begin_2, expected_revision=district.state.revision)
    _record_quiet_step(req_begin_2, view)

    for _ in range(32):
        if view.pending is None or view.pending.finished:
            break
        gview = view.game
        assert gview is not None
        if gview.pending_decision is not None:
            inner = QuietDecide(
                type="decide",
                decision_id=gview.pending_decision.id,
                option_id="skip",
            )
        else:
            assert gview.playback is not None
            inner = (
                QuietSettleMove(type="settle_move")
                if gview.playback.kind == "move"
                else QuietSettleCombat(type="settle_combat")
            )
        req = QuietMoveContinue(
            type="quiet_move_continue",
            transaction_id=view.pending.transaction_id,
            movement_revision=view.pending.movement_revision,
            action=inner,
            playback_id=gview.playback.id if gview.playback else None,
            playback_epoch=gview.playback_epoch,
        )
        view = district.continue_quiet_movement(req, expected_revision=district.state.revision)
        _record_quiet_step(req, view)

    trace = {
        "schema_version": SCHEMA_VERSION,
        "scenario_id": "measured_quiet_discovery",
        "mode": "measured",
        "seed": seed,
        "mechanics": ["interruption_and_resumption"],
        "initial_rng_sha256": initial_rng,
        "initial_state": initial_state,
        "steps": steps,
    }
    verify_normalized_relationships(trace)
    return trace


SCENARIOS: tuple[ScenarioSpec, ...] = (
    ScenarioSpec(
        id="sandbox_deployment_and_combat",
        mode="sandbox",
        seed=101,
        mechanics=("deployment", "limited_resources", "death"),
        runner=_run_sandbox_deployment_and_combat,
    ),
    ScenarioSpec(
        id="sandbox_interruption_reactions_concentration",
        mode="sandbox",
        seed=202,
        mechanics=("interruption_and_resumption", "reactions", "concentration"),
        runner=_run_sandbox_interruption_reactions_concentration,
    ),
    ScenarioSpec(
        id="sandbox_area_and_limited_resources",
        mode="sandbox",
        seed=303,
        mechanics=("area_targets", "limited_resources", "death"),
        runner=_run_sandbox_area_and_limited_resources,
    ),
    ScenarioSpec(
        id="sandbox_discovery_and_interruption",
        mode="sandbox",
        seed=404,
        mechanics=("discovery", "interruption_and_resumption"),
        runner=_run_sandbox_discovery_and_interruption,
    ),
    ScenarioSpec(
        id="district_combat_encounter",
        mode="district",
        seed=505,
        mechanics=("deployment",),
        runner=_run_district_combat_encounter,
    ),
    ScenarioSpec(
        id="regional_borders_combat",
        mode="regional",
        seed=606,
        mechanics=("reactions", "limited_resources", "death"),
        runner=_run_regional_borders_combat,
    ),
    ScenarioSpec(
        id="measured_flight_and_area_volume",
        mode="measured",
        seed=707,
        mechanics=("flight", "concentration", "area_targets", "limited_resources"),
        runner=_run_measured_flight_and_area_volume,
    ),
    ScenarioSpec(
        id="measured_quiet_discovery",
        mode="measured",
        seed=808,
        mechanics=("interruption_and_resumption",),
        runner=_run_measured_quiet_discovery,
    ),
)

SCENARIO_BY_ID: dict[str, ScenarioSpec] = {s.id: s for s in SCENARIOS}


def record_scenario(scenario_id: str) -> dict[str, Any]:
    spec = SCENARIO_BY_ID[scenario_id]
    return spec.runner(spec.seed)


def fixture_path(scenario_id: str) -> pathlib.Path:
    return FIXTURES_DIR / f"{scenario_id}.json"


def save_fixture(scenario_id: str, trace: dict[str, Any]) -> pathlib.Path:
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    path = fixture_path(scenario_id)
    path.write_text(json.dumps(trace, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def load_fixture(scenario_id: str) -> dict[str, Any]:
    path = fixture_path(scenario_id)
    return json.loads(path.read_text(encoding="utf-8"))


def compare_traces(expected: Any, actual: Any, *, path: str = "$") -> list[str]:
    """Strict structural diff; fails on any reorder, double spend, RNG, or state drift."""
    diffs: list[str] = []
    if type(expected) is not type(actual):
        diffs.append(
            f"{path}: type mismatch expected={type(expected).__name__} actual={type(actual).__name__}"
        )
        return diffs
    if isinstance(expected, dict):
        exp_keys = set(expected.keys())
        act_keys = set(actual.keys())
        for k in sorted(exp_keys - act_keys):
            diffs.append(f"{path}.{k}: missing key (expected={expected[k]!r})")
        for k in sorted(act_keys - exp_keys):
            diffs.append(f"{path}.{k}: unexpected key (actual={actual[k]!r})")
        for k in sorted(exp_keys & act_keys):
            diffs.extend(compare_traces(expected[k], actual[k], path=f"{path}.{k}"))
        return diffs
    if isinstance(expected, list):
        if len(expected) != len(actual):
            diffs.append(f"{path}: list length mismatch expected={len(expected)} actual={len(actual)}")
        for i, (e_item, a_item) in enumerate(zip(expected, actual)):
            diffs.extend(compare_traces(e_item, a_item, path=f"{path}[{i}]"))
        return diffs
    if expected != actual:
        diffs.append(f"{path}: expected={expected!r} actual={actual!r}")
    return diffs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="R6 C1 deterministic combat trace harness")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--record", action="store_true", help="Record golden trace fixtures")
    group.add_argument("--compare", action="store_true", help="Compare live runs against golden fixtures")
    parser.add_argument("--scenario", help="Run only one scenario ID")
    args = parser.parse_args(argv)

    targets = [SCENARIO_BY_ID[args.scenario]] if args.scenario else list(SCENARIOS)
    if args.record:
        for spec in targets:
            trace = spec.runner(spec.seed)
            out = save_fixture(spec.id, trace)
            print(f"[recorded] {spec.id} ({len(trace['steps'])} steps) -> {out.name}")
        return 0

    failures = 0
    for spec in targets:
        expected = load_fixture(spec.id)
        actual = spec.runner(spec.seed)
        diffs = compare_traces(expected, actual)
        if diffs:
            failures += 1
            print(f"[FAIL] {spec.id}: {len(diffs)} diff(s)")
            for line in diffs[:20]:
                print(f"  - {line}")
        else:
            print(f"[PASS] {spec.id} ({len(actual['steps'])} steps)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
