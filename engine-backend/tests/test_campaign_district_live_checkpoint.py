"""TKT-126: Capture and restore live district combat after restart.

Verifies `docs/live-combat-checkpoints.md` Sections 3, 4.1, 4.3, and 5 for
district combat (`owner='district'`):
- AC1: Restart during deployment, after an action, at a pending decision, and
  at pending playback; verify restored turn, positions, resources, RNG, prompts,
  and next-action parity against uninterrupted play; playback acks cannot settle twice.
- AC2: Reject stale requests and tampered/incompatible replay data before activation;
  precombat recovery remains available and invalidates old intents.
- AC3: Setting off preserves existing interrupted-combat behavior; settlement,
  concession, and defeat retire the live checkpoint so it cannot reopen combat,
  while defeat preserves explicit precombat recovery.
"""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import uuid4

import pytest

from adventure.campaign import CampaignSession
from adventure.campaign_live_storage import LIVE_CHECKPOINT_TABLE, payload_sha256
from adventure.campaign_state import RandomState
from adventure.campaign_store import CampaignConflict, CampaignStore
from adventure.district import IntentError
from campaign_api import activate, dispatch, store as api_store
import campaign_api_models as m
from campaign_arcs import ArcPlaybackConflict
from campaign_combat import execute_campaign_combat
from campaign_live_checkpoint import (
    assess_live_checkpoint,
    decode_checkpoint,
    restore_district_live_checkpoint,
)
import campaign_manual_saves as manual
from campaign_player import project
from persist import get_store
from session_runtime import current_runtime
from storage_records import RecordUnavailable
from test_campaign_api import (
    accept,
    client,
    combat_action,
    current,
    execute,
    intent,
    ready_turn,
    start,
)
from test_session_runtime import Tab


def _arena(view: dict) -> dict | None:
    result = deepcopy(view["combat"])
    if result:
        for key in ("playback_epoch", "state_revision", "session_instance", "saved_party_id"):
            result.pop(key, None)
    return result


def _enable_autosave(campaign_id: str, enabled: bool = True) -> None:
    CampaignStore(get_store().root).set_live_combat_autosave(campaign_id, enabled=enabled)


def _tab_runtime(client, tab: Tab):
    """Locate the SessionMiddleware Runtime backing `tab`."""
    layer = client.app.middleware_stack
    while layer is not None:
        if hasattr(layer, "sessions"):
            return layer.sessions[tab.session_id]
        layer = getattr(layer, "app", None)
    raise AssertionError("SessionMiddleware not found")


def _restore_in_subprocess(root: Path, campaign_id: str, revision: int, checkpoint_id: str) -> dict:
    """Reconstruct the live district combat session in a fresh Python process."""
    code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
from campaign_api import dispatch
from campaign_live_checkpoint import restore_district_live_checkpoint
from campaign_player import project

root = Path(sys.argv[1])
store = CampaignStore(root)
session = restore_district_live_checkpoint(
    store,
    sys.argv[2],
    revision=int(sys.argv[3]),
    checkpoint_id=sys.argv[4],
    dispatch=dispatch,
)
out = {
    "view": project(session).model_dump(mode="json"),
    "rng": session._work.rng.getstate()[1][:8],
    "live_checkpoint_id": session._live_checkpoint_id,
    "event_count": len(session._manual_events),
}
print(json.dumps(out))
"""
    proc = subprocess.run(
        [sys.executable, "-c", code, str(root), campaign_id, str(revision), checkpoint_id],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONHASHSEED": "714"},
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_restart_during_deployment_pending_decision_action_and_playback_parity(client):
    """AC1: Restart across deployment, pending decision, action, and pending playback."""
    root = get_store().root
    store = CampaignStore(root)
    tab = Tab(client)
    started = start(tab)
    cid = started["id"]
    _enable_autosave(cid, True)
    accept(tab)

    # 1. Enter district combat -> deployment_pending=True.
    at_deploy = execute(tab, "attack", confirmed=True)
    assert at_deploy["combat"]["deployment_pending"] is True
    rec1, _, prefs1, live1 = store.get_with_live_state(cid)
    assert prefs1.preferences.live_combat_autosave is True
    assert live1.row_present and live1.index is not None
    assert live1.index.owner == "district"
    assert live1.index.revision == at_deploy["revision"] == rec1.revision
    assert rec1.precombat is not None
    cp1_id = live1.index.checkpoint_id

    # Restart in fresh Python process during deployment; zero disk writes or new manual saves.
    restarted_deploy = _restore_in_subprocess(root, cid, at_deploy["revision"], cp1_id)
    assert _arena(restarted_deploy["view"]) == _arena(at_deploy)
    assert restarted_deploy["view"]["party"] == at_deploy["party"]
    assert restarted_deploy["view"]["view"] == at_deploy["view"]
    assert restarted_deploy["live_checkpoint_id"] == cp1_id
    assert store.get(cid).revision == rec1.revision
    assert not (root / "campaign_manual_saves.sqlite3").exists()

    # 2. Confirm deployment -> pending decision (Alert).
    at_decision = combat_action(tab, {"type": "confirm_deployment"})
    assert at_decision["combat"]["pending_decision"] is not None
    rec2, _, _, live2 = store.get_with_live_state(cid)
    assert live2.row_present and live2.index is not None
    assert live2.index.revision == at_decision["revision"] == rec2.revision
    cp2 = decode_checkpoint(live2.payload)
    assert cp2.parent_checkpoint_id == cp1_id
    assert cp2.event_count == 2

    restored_decision_session = restore_district_live_checkpoint(
        store, cid, revision=at_decision["revision"], checkpoint_id=cp2.checkpoint_id, dispatch=dispatch
    )
    restored_decision_view = project(restored_decision_session).model_dump(mode="json")
    assert _arena(restored_decision_view) == _arena(at_decision)
    assert restored_decision_view["combat"]["pending_decision"] == at_decision["combat"]["pending_decision"]
    assert store.get(cid).revision == rec2.revision

    # 3. Advance to active hero turn and start a move -> pending playback.
    ready_turn(tab)
    turn_view = current(tab)
    hero = next(u for u in turn_view["combat"]["units"] if u["id"] == turn_view["combat"]["active_unit_id"])
    selected = combat_action(tab, {"type": "select", "unit_id": hero["id"]})
    target = selected["combat"]["reachable_tiles"][0]
    at_move = combat_action(tab, {"type": "move", "unit_id": hero["id"], "target": target})
    assert at_move["combat"]["playback"] is not None
    old_playback_id = at_move["combat"]["playback"]["id"]
    old_epoch = at_move["combat"]["playback_epoch"]
    settle_action_type = (
        "settle_move" if at_move["combat"]["playback"]["kind"] == "move" else "settle_combat"
    )

    rec_move, _, _, live_move = store.get_with_live_state(cid)
    assert live_move.row_present and live_move.index is not None
    cp_move_id = live_move.index.checkpoint_id
    live_rng_at_move = RandomState.capture(_tab_runtime(client, tab).campaign_session._work.rng.getstate())

    # Restore at pending playback: verify rotated playback_epoch and exact state/RNG parity.
    restored_move_session = restore_district_live_checkpoint(
        store, cid, revision=at_move["revision"], checkpoint_id=cp_move_id, dispatch=dispatch
    )
    restored_move_view = project(restored_move_session).model_dump(mode="json")
    assert _arena(restored_move_view) == _arena(at_move)
    assert RandomState.capture(restored_move_session._work.rng.getstate()) == live_rng_at_move
    new_epoch = restored_move_view["combat"]["playback_epoch"]
    assert new_epoch != old_epoch

    # Pre-restart tab sending old playback_epoch is rejected (cannot settle with stale epoch).
    stale_ack = m.CombatRequest(
        revision=at_move["revision"],
        action={"type": settle_action_type},
        playback_id=old_playback_id,
        playback_epoch=old_epoch,
    )
    with pytest.raises(ArcPlaybackConflict):
        execute_campaign_combat(restored_move_session, stale_ack, dispatch=dispatch, project_view=project)
    assert restored_move_session.state.revision == at_move["revision"]

    # Settle playback once on the restored session using the fresh rotated epoch.
    _tab_runtime(client, tab).campaign_session = restored_move_session
    valid_ack = m.CombatRequest(
        revision=at_move["revision"],
        action={"type": settle_action_type},
        playback_id=old_playback_id,
        playback_epoch=new_epoch,
    )
    settled_view = execute_campaign_combat(
        restored_move_session, valid_ack, dispatch=dispatch, project_view=project
    ).model_dump(mode="json")
    assert settled_view["revision"] == at_move["revision"] + 1
    assert settled_view["combat"]["playback"] != restored_move_view["combat"]["playback"]

    # Playback acknowledgment cannot settle twice (even with the new epoch).
    duplicate_ack = m.CombatRequest(
        revision=settled_view["revision"],
        action={"type": settle_action_type},
        playback_id=old_playback_id,
        playback_epoch=new_epoch,
    )
    with pytest.raises(ArcPlaybackConflict):
        execute_campaign_combat(restored_move_session, duplicate_ack, dispatch=dispatch, project_view=project)

    # Drain any remaining queued playback or reaction decision (e.g. movement continuing after an
    # opportunity attack) so the session is ready for end_turn parity.
    if settled_view["combat"]["playback"] or settled_view["combat"]["pending_decision"]:
        ready_turn(tab, view=settled_view)
        settled_view = current(tab)

    # 4. Verify next-action parity (end_turn) against uninterrupted play after another restart.
    rec_settled, _, _, live_settled = store.get_with_live_state(cid)
    assert live_settled.row_present and live_settled.index is not None
    cp_settled_id = live_settled.index.checkpoint_id
    # Snapshot a second restored session BEFORE taking end_turn on the active session.
    shadow_db_dir = root / "shadow_parity"
    shadow_db_dir.mkdir()
    for fname in ("campaigns.sqlite3",):
        (shadow_db_dir / fname).write_bytes((root / fname).read_bytes())
    shadow_store = CampaignStore(shadow_db_dir)
    restarted_before_end_turn = restore_district_live_checkpoint(
        shadow_store, cid, revision=settled_view["revision"], checkpoint_id=cp_settled_id, dispatch=dispatch
    )
    # Run end_turn on the active session vs the independently restored session.
    uninterrupted_next = combat_action(tab, {"type": "end_turn"})
    restored_next = execute_campaign_combat(
        restarted_before_end_turn,
        m.CombatRequest(revision=settled_view["revision"], action={"type": "end_turn"}),
        dispatch=dispatch,
        project_view=project,
    ).model_dump(mode="json")
    assert _arena(restored_next) == _arena(uninterrupted_next)
    assert restored_next["party"] == uninterrupted_next["party"]
    assert RandomState.capture(restarted_before_end_turn._work.rng.getstate()) == RandomState.capture(
        _tab_runtime(client, tab).campaign_session._work.rng.getstate()
    )

    # 5. Manual save and branch from restored combat session preserve source campaign & independence.
    save_summary = manual.write(
        _tab_runtime(client, tab).campaign_session,
        manual.SaveRequest(name="Mid-fight after live restore", revision=uninterrupted_next["revision"]),
        root,
    )
    source_before_branch = store.get_with_live_state(cid)
    branched_session, _ = manual.load_branch(save_summary.id, root, store, dispatch)
    assert branched_session.instance_id != cid
    assert branched_session.party_id != started["party_id"]
    branch_rec, _, branch_prefs, branch_live = store.get_with_live_state(branched_session.instance_id)
    assert branch_prefs.preferences.live_combat_autosave is False
    assert branch_live.row_present is False
    assert store.get_with_live_state(cid)[0] == source_before_branch[0]
    assert store.get_with_live_state(cid)[3].index == source_before_branch[3].index


def test_rejects_stale_tampered_and_incompatible_replay_and_preserves_precombat_recovery(client):
    """AC2: Reject stale, tampered, or build-mismatched replay before activation; precombat still recovers."""
    root = get_store().root
    store = CampaignStore(root)
    tab = Tab(client)
    started = start(tab)
    cid = started["id"]
    _enable_autosave(cid, True)
    accept(tab)
    at_deploy = execute(tab, "attack", confirmed=True)
    rev = at_deploy["revision"]
    _, _, _, live = store.get_with_live_state(cid)
    assert live.row_present and live.index is not None
    cp_id = live.index.checkpoint_id
    original_payload = live.payload
    original_index = live.index

    # 1. Stale revision and wrong checkpoint_id rejected before replay.
    with pytest.raises(CampaignConflict):
        restore_district_live_checkpoint(store, cid, revision=rev - 1, checkpoint_id=cp_id, dispatch=dispatch)
    with pytest.raises(CampaignConflict):
        restore_district_live_checkpoint(store, cid, revision=rev + 1, checkpoint_id=cp_id, dispatch=dispatch)
    with pytest.raises(CampaignConflict):
        restore_district_live_checkpoint(store, cid, revision=rev, checkpoint_id=str(uuid4()), dispatch=dispatch)

    # 2. Tampered digest (re-signed payload_sha256 so it reaches replay verification!) fails closed.
    tampered_data = json.loads(original_payload)
    tampered_data["digest"] = "0" * 64
    tampered_json = json.dumps(tampered_data, separators=(",", ":"))
    with sqlite3.connect(store.path) as db:
        db.execute(
            f"UPDATE {LIVE_CHECKPOINT_TABLE} SET payload=?, payload_sha256=? WHERE campaign_id=?",
            (tampered_json, payload_sha256(tampered_json), cid),
        )
        db.commit()
    with pytest.raises(RecordUnavailable, match="did not match"):
        restore_district_live_checkpoint(store, cid, revision=rev, checkpoint_id=cp_id, dispatch=dispatch)

    # 3. Corrupted payload_sha256 (damaged row) fails closed before replay.
    with sqlite3.connect(store.path) as db:
        db.execute(
            f"UPDATE {LIVE_CHECKPOINT_TABLE} SET payload_sha256=? WHERE campaign_id=?",
            ("f" * 64, cid),
        )
        db.commit()
    with pytest.raises(RecordUnavailable, match="damaged"):
        restore_district_live_checkpoint(store, cid, revision=rev, checkpoint_id=cp_id, dispatch=dispatch)

    # 4. Incompatible engine_fingerprint fails closed before replay.
    with sqlite3.connect(store.path) as db:
        db.execute(
            f"UPDATE {LIVE_CHECKPOINT_TABLE} SET engine_fingerprint=?, payload=?, payload_sha256=? WHERE campaign_id=?",
            ("a" * 64, original_payload, original_index.payload_sha256, cid),
        )
        db.commit()
    with pytest.raises(RecordUnavailable, match="engine version"):
        restore_district_live_checkpoint(store, cid, revision=rev, checkpoint_id=cp_id, dispatch=dispatch)

    # 5. Precombat recovery remains possible despite damaged/incompatible live row and invalidates old intents!
    # Simulate restart with a fresh tab (no in-memory combat session).
    fresh_tab = Tab(client)
    recover_resp = fresh_tab.post(f"/campaigns/{cid}/resume", {"recover_interrupted": True})
    assert recover_resp.status_code == 200, recover_resp.text
    recovered = recover_resp.json()
    assert recovered["view"]["mode"] == "explore"
    assert recovered["revision"] == rev + 1

    # Live checkpoint row was retired atomically by precombat recovery.
    _, _, _, live_after = store.get_with_live_state(cid)
    assert live_after.row_present is False

    # Old combat intent at stale revision `rev` is rejected (HTTP 409) on both tabs.
    stale_combat = fresh_tab.post(
        f"/campaigns/{cid}/combat",
        {"revision": rev, "action": {"type": "confirm_deployment"}},
    )
    assert stale_combat.status_code == 409
    stale_old_tab = tab.post(
        f"/campaigns/{cid}/combat",
        {"revision": rev, "action": {"type": "confirm_deployment"}},
    )
    assert stale_old_tab.status_code == 409

    # Old live checkpoint restore request is rejected.
    with pytest.raises(CampaignConflict):
        restore_district_live_checkpoint(store, cid, revision=rev, checkpoint_id=cp_id, dispatch=dispatch)


def test_setting_off_unchanged_midfight_toggle_failed_write_and_retirement(client, monkeypatch):
    """AC3: Setting off unchanged; mid-fight toggle & failed-write rollback; concession/defeat retire live row."""
    root = get_store().root
    store = CampaignStore(root)
    tab = Tab(client)
    started = start(tab)
    cid = started["id"]
    accept(tab)

    # 1. With setting OFF (default), entering combat creates NO live checkpoint row.
    at_deploy = execute(tab, "attack", confirmed=True)
    rec_off, _, prefs_off, live_off = store.get_with_live_state(cid)
    assert prefs_off.preferences.live_combat_autosave is False
    assert live_off.row_present is False
    assert rec_off.interrupted_combat is True
    assert rec_off.precombat is not None

    # Default resume without recovery still refuses interrupted combat unchanged (409).
    fresh_tab = Tab(client)
    default_resume = fresh_tab.post(f"/campaigns/{cid}/resume", {})
    assert default_resume.status_code == 409

    # 2. Toggle ON mid-fight -> next combat action publishes a complete replayable checkpoint!
    _enable_autosave(cid, True)
    at_decision = combat_action(tab, {"type": "confirm_deployment"})
    rec_on, _, _, live_on = store.get_with_live_state(cid)
    assert live_on.row_present and live_on.index is not None
    cp_mid_id = live_on.index.checkpoint_id
    restored_mid = restore_district_live_checkpoint(
        store, cid, revision=at_decision["revision"], checkpoint_id=cp_mid_id, dispatch=dispatch
    )
    assert _arena(project(restored_mid).model_dump(mode="json")) == _arena(at_decision)

    # 3. Toggle OFF mid-fight -> live row retired immediately without changing revision.
    _enable_autosave(cid, False)
    assert store.get(cid).revision == at_decision["revision"]
    assert store.get_live_checkpoint(cid).row_present is False
    with pytest.raises(RecordUnavailable):
        restore_district_live_checkpoint(
            store, cid, revision=at_decision["revision"], checkpoint_id=cp_mid_id, dispatch=dispatch
        )

    # Toggle back ON and advance to active turn to establish a fresh live checkpoint.
    _enable_autosave(cid, True)
    ready_turn(tab)
    at_turn = current(tab)
    rec_turn, _, _, live_turn = store.get_with_live_state(cid)
    assert live_turn.row_present and live_turn.index is not None
    cp_turn_id = live_turn.index.checkpoint_id

    # 4. Failed SQLite checkpoint write rolls back BOTH campaigns and campaign_live_checkpoints
    #    and leaves live in-memory state unmutated!
    live_session = _tab_runtime(client, tab).campaign_session
    before_rev = live_session.state.revision
    before_cp_id = live_session._live_checkpoint_id
    before_events_len = len(live_session._manual_events)
    assert before_cp_id == cp_turn_id

    def boom(*_args, **_kwargs):
        raise sqlite3.OperationalError("simulated disk full during live checkpoint write")

    monkeypatch.setattr(CampaignStore, "_write_live_checkpoint", boom)
    failed_resp = tab.post(
        f"/campaigns/{cid}/combat",
        {"revision": before_rev, "action": {"type": "end_turn"}},
    )
    assert failed_resp.status_code == 409
    monkeypatch.undo()

    assert live_session.state.revision == before_rev
    assert live_session._live_checkpoint_id == before_cp_id
    assert len(live_session._manual_events) == before_events_len
    rec_after_fail, _, _, live_after_fail = store.get_with_live_state(cid)
    assert rec_after_fail.revision == before_rev
    assert live_after_fail.index.checkpoint_id == cp_turn_id

    # 5. Concession (accept_defeat) retires the live checkpoint so it cannot reopen the encounter!
    # Concession is offered once no party member has HP above 0.
    for key in live_session.state.party.units:
        if key in live_session._work.game.units:
            live_session._work.game.units[key].hp = 0
    conceded = intent(tab, {"type": "accept_defeat", "confirmed": True})
    assert conceded["view"]["mode"] == "explore"
    rec_conceded, _, _, live_conceded = store.get_with_live_state(cid)
    assert rec_conceded.interrupted_combat is False
    assert live_conceded.row_present is False
    with pytest.raises(CampaignConflict):
        restore_district_live_checkpoint(
            store, cid, revision=before_rev, checkpoint_id=cp_turn_id, dispatch=dispatch
        )
    with pytest.raises(RecordUnavailable):
        restore_district_live_checkpoint(
            store, cid, revision=conceded["revision"], checkpoint_id=cp_turn_id, dispatch=dispatch
        )


def test_district_defeat_retires_live_checkpoint_while_preserving_precombat_recovery(client):
    """AC3: District defeat (`mode='defeated'`) retires live checkpoint while preserving explicit `recover`."""
    root = get_store().root
    store = CampaignStore(root)
    tab = Tab(client)
    started = start(tab)
    cid = started["id"]
    _enable_autosave(cid, True)
    accept(tab)
    execute(tab, "attack", confirmed=True)
    ready_turn(tab)
    at_turn = current(tab)
    _, _, _, live_before = store.get_with_live_state(cid)
    assert live_before.row_present and live_before.index is not None
    cp_before_id = live_before.index.checkpoint_id

    # Force a clean party defeat on the next combat action by dropping all player units to 0 HP
    # (deterministic test fixture: ends encounter with `mode='defeated'`).
    session = _tab_runtime(client, tab).campaign_session
    for unit in session._work.game.units.values():
        if unit.controller == "player":
            unit.hp = 0
            unit.death_failures = 3
            unit.dead = True
    session._work.game.combat_over = True
    session._work.game.combat_wiped = True
    session._work.game.winner = "ai"
    defeated = combat_action(tab, {"type": "end_turn"})
    assert defeated["view"]["mode"] == "defeated"

    # Live checkpoint row is retired so defeat cannot reopen the arena, while precombat stays intact!
    rec_def, _, _, live_def = store.get_with_live_state(cid)
    assert rec_def.interrupted_combat is False
    assert rec_def.precombat is not None
    assert live_def.row_present is False
    with pytest.raises(CampaignConflict):
        restore_district_live_checkpoint(
            store, cid, revision=at_turn["revision"], checkpoint_id=cp_before_id, dispatch=dispatch
        )

    # Explicit defeat recovery (`recover` -> `restore_precombat`) still restores the party to exploration!
    recovered = intent(tab, {"type": "recover"})
    assert recovered["view"]["mode"] == "explore"
    assert store.get(cid).precombat is None


def test_herbarium_measured_spider_combat_with_live_autosave_and_restore(client):
    """Regression: starting and playing the measured Herbarium spider fight with live combat autosave ON."""
    import random
    import campaign_packages
    from adventure import district_state as d
    from campaign_player import PlayerCampaignSession
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    root = get_store().root
    store = CampaignStore(root)
    ir, catalog, bindings, _ = campaign_packages.package()
    districts = campaign_packages.registered_districts()

    heroes_spec = [
        ("fighter", "Bram", "champion", "soldier"),
        ("cleric", "Sera", "life_domain", "acolyte"),
        ("sorcerer", "Tamsin", "draconic_sorcery", "sage"),
        ("rogue", "Corin", "thief", "criminal"),
    ]
    records, units = {}, {}
    for cls_id, name, subclass, bg in heroes_spec:
        hid = f"hero-{cls_id}"
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = 5
        rec.xp = 6500
        rec.subclass = subclass
        rec.gold_gp = 500 if cls_id == "fighter" else 0
        unit = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        rec.hp = rec.hp_max = unit.hp = unit.hp_max = 50
        records[hid] = rec
        units[hid] = unit

    session = PlayerCampaignSession.create(
        store,
        ir,
        d.Party(records=records, units=units, currency_gp=500, xp_remainder=0),
        catalog=catalog,
        bindings=bindings,
        party_name="Herbarium Autosave Party",
        districts=districts,
        rng=random.Random(616),
    )
    cid = session.instance_id
    _enable_autosave(cid, True)

    tab = Tab(client)
    resumed = tab.post(f"/campaigns/{cid}/resume", {})
    assert resumed.status_code == 200, resumed.text
    view = resumed.json()

    def post_intent(payload: dict) -> dict:
        nonlocal view
        r = tab.post(f"/campaigns/{cid}/intent", {"revision": view["revision"], "intent": payload})
        assert r.status_code == 200, r.text
        view = r.json()
        return view

    def travel_to(dest: str) -> dict:
        ex = next(e for e in view["view"]["exits"] if e["destination"] == dest)
        return post_intent({"type": "travel", "route": ex["id"], "confirmed": True})

    # Travel to Castle Gate, accept botanical survey, and proceed to the Herbarium.
    travel_to("loc.bmu.gate")
    post_intent({"type": "talk", "actor": "actor.bmu.ilvaren"})
    post_intent({"type": "execute", "action": "action.bmb.survey.accept"})
    if any(a["id"] == "action.bmu.leave_gate" for a in view["view"]["actions"]):
        post_intent({"type": "execute", "action": "action.bmu.leave_gate"})
    travel_to("loc.bmb.apron")
    travel_to("loc.bmb.fork")
    travel_to("loc.bmb.herbarium")
    assert view["view"]["location"] == "loc.bmb.herbarium"

    # Start the Herbarium spider fight with live combat autosave enabled (previously raised
    # native_elapsed_actual_speculative_district_owner_required).
    started_combat = post_intent({"type": "execute", "action": "action.bmb.herbarium.attack", "confirmed": True})
    assert started_combat["view"]["mode"] == "combat"
    assert started_combat["combat"] is not None

    rec1, _, prefs1, live1 = store.get_with_live_state(cid)
    assert prefs1.preferences.live_combat_autosave is True
    assert live1.row_present and live1.index is not None
    assert live1.index.owner == "district"
    assert live1.index.revision == started_combat["revision"] == rec1.revision

    # Confirm deployment and advance into active combat; live checkpoint must update atomically.
    r_dep = tab.post(
        f"/campaigns/{cid}/combat",
        {"revision": view["revision"], "action": {"type": "confirm_deployment"}},
    )
    assert r_dep.status_code == 200, r_dep.text
    view = r_dep.json()
    _, _, _, live2 = store.get_with_live_state(cid)
    assert live2.row_present and live2.index is not None
    assert live2.index.revision == view["revision"]

    # Restoring the Herbarium live combat checkpoint must succeed and match live combat state.
    restored = restore_district_live_checkpoint(
        store,
        cid,
        revision=live2.index.revision,
        checkpoint_id=live2.index.checkpoint_id,
        dispatch=dispatch,
    )
    restored_view = project(restored).model_dump(mode="json")
    assert _arena(restored_view) == _arena(view)

