"""TKT-127: Regional staged combat live checkpoint capture, atomic publication, settlement retirement, and verified replay.

Verifies `docs/live-combat-checkpoints.md` Sections 3 & 4.2-4.3:
- AC1: Restart an active regional fight (`smoking_bay` `encounter.bmsb.0909_maelstrom`)
  and compare authoritative arena, party, active arc, revision, pending playback,
  `playback_epoch` rotation, and next seeded combat result with uninterrupted play,
  including multi-restart replay across rotated epochs and mid-fight toggle on/off,
  with zero synthetic events injected into district `_manual_events`.
- AC2: Failed publication, stale regional owner, rejected playback acknowledgment,
  mismatched `engine_fingerprint`, active-battle exploration boundary, and default
  resume + supersede cannot advance or resurrect a regional arena, while existing
  recovery (`default` resume / `clear_live_checkpoint`) remains usable.
- AC3: Withdrawal (`retreat_active_combat`) and victory settlement each apply once
  and retire any obsolete live checkpoint atomically in the same transaction.
"""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import sqlite3
from typing import Any
from uuid import uuid4

import pytest

from adventure.campaign_state import RandomState
from adventure.campaign_store import CampaignConflict, CampaignStore
from adventure.district import IntentError
import campaign_api_models as m
import campaign_arcs
from campaign_arcs import ArcPlaybackConflict, execute_regional_arc_intent
import campaign_combat
from campaign_combat import (
    execute_regional_combat_action,
    restore_regional_live_checkpoint,
)
from campaign_live_checkpoint import assess_live_checkpoint, regional_combat_digest
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project
from models import (
    ConfirmDeploymentAction,
    EndTurnAction,
    MoveAction,
    SettleCombatAction,
    SettleMoveAction,
)
from storage_records import RecordUnavailable
from test_campaign_regional_combat_api import (
    _make_l8_smoking_bay_campaign,
    _snapshot_regional_arena,
)


def _launch_smoking_bay_maelstrom(
    root: Path,
    *,
    seed: int = 504,
    autosave: bool = True,
) -> tuple[PlayerCampaignSession, CampaignStore, str]:
    session, store = _make_l8_smoking_bay_campaign(root, seed=seed)
    cid = session.instance_id
    if autosave:
        store.set_live_combat_autosave(cid, enabled=True)
    steps = [
        ("hub", "enter_smoking_bay", {"slice": "slice1"}),
        ("smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"}),
        ("smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True}),
        ("smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"}),
        ("smoking_bay", "start_tactical_combat", {"encounter_id": "encounter.bmsb.0909_maelstrom"}),
    ]
    for rev, (arc, method, params) in enumerate(steps):
        execute_regional_arc_intent(
            session,
            arc=arc,
            method=method,
            params=params,
            expected_revision=rev,
        )
    assert session._arc_combat is not None
    assert session.state.revision == 5
    return session, store, cid


def _next_legal_combat_request(session: PlayerCampaignSession) -> m.CombatRequest:
    """Build the next legal CombatRequest (deployment / playback / pending_decision / EndTurn)."""
    rev = session.state.revision
    view = project(session)
    combat = view.combat
    assert combat is not None
    if combat.deployment_pending:
        return m.CombatRequest(revision=rev, action=ConfirmDeploymentAction())
    if combat.playback is not None:
        ack_action = (
            SettleMoveAction()
            if combat.playback.kind == "move"
            else SettleCombatAction()
        )
        return m.CombatRequest(
            revision=rev,
            action=ack_action,
            playback_id=combat.playback.id,
            playback_epoch=combat.playback_epoch,
        )
    if combat.pending_decision is not None:
        opts = combat.pending_decision.options
        opt_id = "skip" if any(o.id == "skip" for o in opts) else opts[0].id
        return m.CombatRequest(
            revision=rev,
            action={
                "type": "decide",
                "decision_id": combat.pending_decision.id,
                "option_id": opt_id,
            },
        )
    if combat.initiative_ties:
        return m.CombatRequest(
            revision=rev,
            action={"type": "initiative_order", "unit_ids": list(combat.initiative_ties[0])},
        )
    return m.CombatRequest(revision=rev, action=EndTurnAction())


def _step_to_pending_move_playback(session: PlayerCampaignSession) -> dict[str, Any]:
    """Confirm deployment and advance until a player hero triggers a real pending move playback."""
    rev = session.state.revision
    for _ in range(80):
        view = project(session)
        combat = view.combat
        assert combat is not None
        if (
            combat.deployment_pending
            or combat.playback is not None
            or combat.pending_decision is not None
            or combat.initiative_ties
        ):
            execute_regional_combat_action(session, _next_legal_combat_request(session))
            continue
        active = next(
            (u for u in combat.units if u.id == combat.active_unit_id),
            None,
        )
        if active is not None and active.controller == "player" and active.hp > 0:
            sel = execute_regional_combat_action(
                session,
                m.CombatRequest(revision=rev, action={"type": "select", "unit_id": active.id}),
            )
            reach = sel.view.combat.reachable_tiles if sel.view.combat is not None else []
            if reach:
                dest = min(
                    reach,
                    key=lambda t: abs(t.x - active.position.x) + abs(t.y - active.position.y),
                )
                out = execute_regional_combat_action(
                    session,
                    m.CombatRequest(
                        revision=rev,
                        action={"type": "move", "unit_id": active.id, "target": {"x": dest.x, "y": dest.y}},
                    ),
                )
                if out.view.combat is not None and out.view.combat.playback is not None:
                    return out.view.model_dump(mode="json")
                continue
        execute_regional_combat_action(
            session,
            m.CombatRequest(revision=rev, action=EndTurnAction()),
        )
    raise AssertionError("Failed to reach a pending move playback within 80 steps.")


def test_regional_checkpoint_capture_restart_parity_playback_and_next_seeded_result(tmp_path: Path) -> None:
    """AC1: Restart active regional fight (including pending playback & multi-restart) and match uninterrupted play."""
    control, _, _ = _launch_smoking_bay_maelstrom(tmp_path / "control", seed=504, autosave=False)
    live, store, cid = _launch_smoking_bay_maelstrom(tmp_path / "live", seed=504, autosave=True)

    # Launch published checkpoint at rev 5, event_count 1, with zero district manual events.
    launch_read = store.get_live_checkpoint(cid)
    assert launch_read.row_present and launch_read.index is not None
    assert launch_read.index.owner == "regional"
    assert launch_read.index.revision == 5
    assert launch_read.index.event_count == 1
    assert getattr(live, "_manual_events", []) == []

    # Advance both uninterrupted control and live to the exact same pending move playback.
    control_view = _step_to_pending_move_playback(control)
    live_view = _step_to_pending_move_playback(live)
    assert live_view["combat"]["playback"] is not None
    assert control_view["combat"]["playback"] is not None

    mid_read = store.get_live_checkpoint(cid)
    assert mid_read.row_present and mid_read.index is not None
    assert mid_read.index.owner == "regional"
    assert mid_read.index.revision == 5
    assert mid_read.index.event_count > 1
    assert getattr(live, "_manual_events", []) == []

    old_epoch = live._arc_combat.game._playback_epoch
    old_playback_id = live._arc_combat.game._pending.id
    control_snap = _snapshot_regional_arena(control)

    # Simulate process restart: restore strictly from durable SQLite store.
    restored = restore_regional_live_checkpoint(
        store,
        cid,
        revision=5,
        checkpoint_id=mid_read.index.checkpoint_id,
    )
    restored_snap = _snapshot_regional_arena(restored)

    # Authoritative arena, party, active arc, revision, pending playback, and RNG match uninterrupted play!
    assert restored._arc_combat is not None
    assert restored._arc_combat.arc == "smoking_bay"
    assert restored._arc_combat.encounter_id == "encounter.bmsb.0909_maelstrom"
    assert restored.state.revision == 5
    assert getattr(restored, "_manual_events", []) == []
    assert restored_snap["playback_epoch"] != old_epoch  # Rotated on live resume!
    for key in (
        "campaign_revision",
        "record_revision",
        "work_rng",
        "encounter_id",
        "deployment_pending",
        "round_number",
        "active_unit_id",
        "selected_unit_id",
        "initiative_order",
        "pending_decision",
        "pending_playback",
        "arena_rng",
        "units",
    ):
        assert restored_snap[key] == control_snap[key], f"Mismatch on {key}"

    # Pre-restart tab playback ack using old_epoch is rejected cleanly without mutating arena.
    with pytest.raises(ArcPlaybackConflict):
        execute_regional_combat_action(
            restored,
            m.CombatRequest(
                revision=5,
                action=SettleMoveAction(),
                playback_id=old_playback_id,
                playback_epoch=old_epoch,
            ),
        )
    assert restored._arc_combat.game._pending is not None

    # Settle pending move using the fresh rotated epoch on restored, and old epoch on control.
    new_epoch = restored._arc_combat.game._playback_epoch
    execute_regional_combat_action(
        restored,
        m.CombatRequest(
            revision=5,
            action=SettleMoveAction(),
            playback_id=old_playback_id,
            playback_epoch=new_epoch,
        ),
    )
    execute_regional_combat_action(
        control,
        m.CombatRequest(
            revision=5,
            action=SettleMoveAction(),
            playback_id=control._arc_combat.game._pending.id,
            playback_epoch=control._arc_combat.game._playback_epoch,
        ),
    )

    # Next seeded combat action produces the EXACT same arena & RNG as uninterrupted play.
    execute_regional_combat_action(restored, m.CombatRequest(revision=5, action=EndTurnAction()))
    execute_regional_combat_action(control, m.CombatRequest(revision=5, action=EndTurnAction()))
    post_restored = _snapshot_regional_arena(restored)
    post_control = _snapshot_regional_arena(control)
    assert post_restored["arena_rng"] == post_control["arena_rng"]
    assert post_restored["units"] == post_control["units"]
    assert post_restored["active_unit_id"] == post_control["active_unit_id"]
    assert post_restored["round_number"] == post_control["round_number"]

    # Second restart AFTER settling playback with rotated epoch still replays & verifies cleanly!
    second_read = store.get_live_checkpoint(cid)
    assert second_read.row_present and second_read.index is not None
    assert second_read.index.checkpoint_id != mid_read.index.checkpoint_id
    restored2 = restore_regional_live_checkpoint(
        store,
        cid,
        revision=5,
        checkpoint_id=second_read.index.checkpoint_id,
    )
    assert _snapshot_regional_arena(restored2)["arena_rng"] == post_control["arena_rng"]
    assert _snapshot_regional_arena(restored2)["units"] == post_control["units"]


def test_regional_checkpoint_toggle_off_and_midfight_reenable(tmp_path: Path) -> None:
    """Enabling autosave mid-fight publishes a complete replayable checkpoint from launch; disabling retires it."""
    session, store, cid = _launch_smoking_bay_maelstrom(tmp_path, seed=504, autosave=False)
    assert store.get_live_checkpoint(cid).row_present is False
    assert session._arc_combat_live is not None
    assert len(session._arc_combat_live.events) == 1

    # Confirm deployment while disabled -> zero checkpoint row written.
    execute_regional_combat_action(
        session, m.CombatRequest(revision=5, action=ConfirmDeploymentAction())
    )
    assert store.get_live_checkpoint(cid).row_present is False

    # Enable mid-fight -> next accepted action publishes full replayable stream (even on pending decision!).
    store.set_live_combat_autosave(cid, enabled=True)
    execute_regional_combat_action(session, _next_legal_combat_request(session))
    live_read = store.get_live_checkpoint(cid)
    assert live_read.row_present and live_read.index is not None
    assert live_read.index.event_count == 3

    restored = restore_regional_live_checkpoint(
        store, cid, revision=5, checkpoint_id=live_read.index.checkpoint_id
    )
    assert _snapshot_regional_arena(restored)["arena_rng"] == _snapshot_regional_arena(session)["arena_rng"]

    # Disable mid-fight -> immediately retires the live checkpoint row.
    store.set_live_combat_autosave(cid, enabled=False)
    assert store.get_live_checkpoint(cid).row_present is False


def test_regional_checkpoint_failure_isolation_stale_owner_bad_ack_and_fingerprint_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC2: Failed publication, stale owner, rejected ack, fingerprint mismatch, and active-battle boundary fail closed."""
    session, store, cid = _launch_smoking_bay_maelstrom(tmp_path, seed=504, autosave=True)
    snap_before = _snapshot_regional_arena(session)
    events_before = len(session._arc_combat_live.events)

    # 1. Failed publication: SQLite error during put_live_checkpoint leaves live arena 100% untouched.
    def _boom(*args, **kwargs):
        raise sqlite3.OperationalError("simulated disk write failure")

    monkeypatch.setattr(store, "put_live_checkpoint", _boom)
    with pytest.raises(sqlite3.OperationalError):
        execute_regional_combat_action(
            session, m.CombatRequest(revision=5, action=ConfirmDeploymentAction())
        )
    assert _snapshot_regional_arena(session) == snap_before
    assert len(session._arc_combat_live.events) == events_before
    monkeypatch.undo()

    # 2. Active regional battle boundary: non-combat exploration / hero-management intents are refused cleanly.
    with pytest.raises(IntentError):
        session.rest(expected_revision=5, kind="short")
    with pytest.raises(IntentError, match="finish_active_arc_combat_first"):
        session.light("extinguish", "h1", "torch", expected_revision=5)
    assert _snapshot_regional_arena(session) == snap_before

    # 3. Stale regional owner (wrong parent_checkpoint_id) cannot advance live arena or checkpoint.
    saved_parent = session._arc_combat_live.parent_checkpoint_id
    session._arc_combat_live.parent_checkpoint_id = str(uuid4())
    with pytest.raises(CampaignConflict):
        execute_regional_combat_action(
            session, m.CombatRequest(revision=5, action=ConfirmDeploymentAction())
        )
    assert _snapshot_regional_arena(session) == snap_before
    session._arc_combat_live.parent_checkpoint_id = saved_parent

    # Advance to pending move playback, then test rejected playback ack (wrong id & wrong epoch).
    _step_to_pending_move_playback(session)
    snap_playback = _snapshot_regional_arena(session)
    cp_before_bad_ack = store.get_live_checkpoint(cid).index.checkpoint_id
    pending_id = session._arc_combat.game._pending.id
    with pytest.raises(ArcPlaybackConflict):
        execute_regional_combat_action(
            session,
            m.CombatRequest(
                revision=5,
                action=SettleMoveAction(),
                playback_id=pending_id + 99,
                playback_epoch=session._arc_combat.game._playback_epoch,
            ),
        )
    with pytest.raises(ArcPlaybackConflict):
        execute_regional_combat_action(
            session,
            m.CombatRequest(
                revision=5,
                action=SettleMoveAction(),
                playback_id=pending_id,
                playback_epoch="stale-playback-epoch",
            ),
        )
    assert _snapshot_regional_arena(session) == snap_playback
    assert store.get_live_checkpoint(cid).index.checkpoint_id == cp_before_bad_ack

    # 4. Stale revision / wrong checkpoint_id on restore fails closed.
    with pytest.raises(CampaignConflict):
        restore_regional_live_checkpoint(store, cid, revision=4, checkpoint_id=cp_before_bad_ack)
    with pytest.raises(CampaignConflict):
        restore_regional_live_checkpoint(store, cid, revision=5, checkpoint_id=str(uuid4()))

    # 5. Mismatched engine_fingerprint fails closed while existing default/precombat recovery remains usable!
    with closing(sqlite3.connect(store.path)) as conn:
        conn.execute(
            "UPDATE campaign_live_checkpoints SET engine_fingerprint=? WHERE campaign_id=?",
            ("0" * 64, cid),
        )
        conn.commit()
    rec, region = store.get_with_region(cid)
    bad_read = store.get_live_checkpoint(cid)
    assessment = assess_live_checkpoint(
        rec,
        region,
        index=bad_read.index,
        row_present=bad_read.row_present,
        payload=bad_read.payload,
        current_engine_fingerprint=manual.engine_fingerprint(),
        setting_on=True,
    )
    assert assessment.status == "incompatible_build"
    with pytest.raises(RecordUnavailable):
        restore_regional_live_checkpoint(store, cid, revision=5, checkpoint_id=cp_before_bad_ack)

    # Existing recovery (default resume at launch revision + clear_live_checkpoint fallback) stays usable!
    ir, catalog, bindings, _ = campaign_packages.package()
    recovered = PlayerCampaignSession.resume(
        store,
        cid,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.registered_districts(),
    )
    assert recovered.state.revision == 5
    assert getattr(recovered, "_arc_combat", None) is None
    assert store.clear_live_checkpoint(cid, expected_revision=5) is True
    assert store.get_live_checkpoint(cid).row_present is False


def test_regional_withdrawal_and_victory_settle_once_and_retire_live_checkpoint(tmp_path: Path) -> None:
    """AC3: Withdrawal and victory each settle once and retire any obsolete live checkpoint atomically."""
    # --- Part A: Withdrawal (`retreat_active_combat`) ---
    w_session, w_store, w_cid = _launch_smoking_bay_maelstrom(tmp_path / "withdraw", seed=504, autosave=True)
    execute_regional_combat_action(
        w_session, m.CombatRequest(revision=5, action=ConfirmDeploymentAction())
    )
    w_cp = w_store.get_live_checkpoint(w_cid)
    assert w_cp.row_present and w_cp.index is not None

    execute_regional_arc_intent(
        w_session,
        arc="smoking_bay",
        method="retreat_active_combat",
        params={},
        expected_revision=5,
    )
    assert w_session.state.revision == 6
    assert w_session._arc_combat is None
    assert getattr(w_session, "_arc_combat_live", None) is None
    assert w_store.get_live_checkpoint(w_cid).row_present is False
    with pytest.raises(CampaignConflict):
        restore_regional_live_checkpoint(w_store, w_cid, revision=5, checkpoint_id=w_cp.index.checkpoint_id)

    # --- Part B: Victory settlement ---
    v_session, v_store, v_cid = _launch_smoking_bay_maelstrom(tmp_path / "victory", seed=504, autosave=True)
    execute_regional_combat_action(
        v_session, m.CombatRequest(revision=5, action=ConfirmDeploymentAction())
    )
    v_cp = v_store.get_live_checkpoint(v_cid)
    assert v_cp.row_present and v_cp.index is not None

    # Finish all enemies cleanly in the staged arena so the next combat turn settles victory atomically.
    for unit in v_session._arc_combat.game.units.values():
        if unit.controller == "ai":
            unit.hp = 0
            unit.dead = True
    outcome = None
    for _ in range(6):
        outcome = execute_regional_combat_action(v_session, _next_legal_combat_request(v_session))
        if outcome.settled:
            break
    assert outcome is not None and outcome.settled is True
    assert v_session.state.revision == 6
    assert v_session._arc_combat is None
    assert getattr(v_session, "_arc_combat_live", None) is None
    assert outcome.view.regional_arcs.smoking_bay.site_status["0909_maelstrom"] == "defeated"
    assert v_store.get_live_checkpoint(v_cid).row_present is False
    # Obsolete live checkpoint cannot be restored after victory settlement.
    with pytest.raises(CampaignConflict):
        restore_regional_live_checkpoint(v_store, v_cid, revision=5, checkpoint_id=v_cp.index.checkpoint_id)
