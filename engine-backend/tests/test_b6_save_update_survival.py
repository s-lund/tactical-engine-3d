"""B6 regression suite: saves surviving non-rules updates, mechanical digest,
rules-version bump precombat fallback, bytecode-only builds, and frozen v1 replay.
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import py_compile
import re
import shutil
import sqlite3
import subprocess
import sys

from fastapi.testclient import TestClient
import pytest

from adventure.campaign_store import CampaignStore
import campaign_live_checkpoint as live_cp
import campaign_manual_saves as manual
import combat_rules_version as crv
from game import GameSession
from models import Unit, Vec3
from persist import JsonStore, set_store
from session_runtime import SessionMiddleware
from test_campaign_api import accept, combat_action, current, execute, ready_turn, travel
from test_campaign_regional_combat_api import _make_l8_smoking_bay_campaign
from test_campaign_replay_compat import (
    MANIFEST as RESTRUCTURING_MANIFEST,
    _copy_fixture_bundle,
    _make_leveled_campaign,
    _send_regional_http,
)
from test_session_runtime import Tab

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _enable_autosave(tab: Tab, cid: str) -> None:
    resp = tab.client.put(
        f"/campaigns/{cid}/live-combat-autosave",
        json={"enabled": True},
        headers=tab.headers(),
    )
    tab.revision = resp.headers["x-state-revision"]
    assert resp.status_code == 200, resp.text


@pytest.fixture
def isolated_client(tmp_path):
    import main

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(SessionMiddleware(main.app)) as client:
            yield client, tmp_path
    finally:
        set_store(None)


def test_rules_version_fingerprint_works_in_bytecode_only_environment(tmp_path):
    """Packed builds with zero `.py` files on disk must still produce the exact version token."""
    assert manual.engine_fingerprint() == crv.combat_rules_fingerprint(crv.COMBAT_RULES_VERSION)
    assert crv.combat_rules_fingerprint(1) != crv.combat_rules_fingerprint(2)
    for bad in (0, -1, True, "1"):
        with pytest.raises(ValueError, match="invalid_combat_rules_version"):
            crv.combat_rules_fingerprint(bad)  # type: ignore[arg-type]

    pkg_dir = tmp_path / "pyc_only"
    pkg_dir.mkdir()
    src_copy = pkg_dir / "combat_rules_version.py"
    shutil.copy2(BACKEND / "combat_rules_version.py", src_copy)
    pyc_target = pkg_dir / "combat_rules_version.pyc"
    py_compile.compile(str(src_copy), cfile=str(pyc_target), doraise=True)
    src_copy.unlink()
    assert not list(pkg_dir.rglob("*.py")), "Test requires zero .py files on disk"

    code = (
        "import inspect, json, sys; "
        "sys.path = [sys.argv[1], *[p for p in sys.path if 'engine-backend' not in p]]; "
        "import combat_rules_version as m; "
        "print(json.dumps({"
        "'file': inspect.getfile(m), "
        "'version': m.COMBAT_RULES_VERSION, "
        "'fp1': m.combat_rules_fingerprint(), "
        "'fp2': m.combat_rules_fingerprint(m.COMBAT_RULES_VERSION + 1)"
        "}))"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code, str(pkg_dir)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["file"].endswith(".pyc")
    assert out["version"] == crv.COMBAT_RULES_VERSION
    assert out["fp1"] == crv.combat_rules_fingerprint(crv.COMBAT_RULES_VERSION)
    assert out["fp2"] == crv.combat_rules_fingerprint(crv.COMBAT_RULES_VERSION + 1)
    assert out["fp1"] != out["fp2"]


def test_mechanical_digest_detects_hidden_enemy_and_internal_queue_drift_but_ignores_prose():
    """Mechanical digest covers unseen units and queues while ignoring purely cosmetic copy/icons."""
    game = GameSession()
    game.reset_arena(12, 12)
    hero = Unit(
        id="hero-1",
        name="Alden",
        kind="fighter",
        controller="player",
        position=Vec3(x=2, y=6, z=0),
        hp=20,
        hp_max=20,
    )
    hidden = Unit(
        id="goblin-hidden",
        name="Hidden Goblin",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=9, y=6, z=0),
        hp=7,
        hp_max=7,
    )
    pillars = [
        Unit(
            id=f"pillar-{wy}",
            name="Pillar",
            kind="cracked_menhir",
            controller="scenery",
            position=Vec3(x=5, y=wy, z=0),
            cover_degree="total",
        )
        for wy in range(12)
    ]
    game.units = {hero.id: hero, hidden.id: hidden, **{p.id: p for p in pillars}}
    game.initiative_order = [hero.id, hidden.id]
    game.initiative_counts = {hero.id: 15, hidden.id: 10}
    game.initiative_rolls = {hero.id: [15], hidden.id: [10]}
    game.active_unit_id = hero.id
    game.round_number = 1
    state_view = game.to_state()
    assert hidden.id not in {u.id for u in state_view.units}, "Fixture requires enemy to be hidden from GameState view"

    baseline_digest = crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game))

    # 1. Purely cosmetic changes (combat_log text, Unit.effects tooltips, projectile_asset) MUST NOT change digest.
    game._push_log("attack", actor="Alden", text="Completely reworded prose line!")
    hero.projectile_asset = "cosmetic_arrow_v2"
    assert crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game)) == baseline_digest

    # 2. Mutating an UNSEEN enemy's HP or position MUST change the mechanical digest.
    hidden.hp = 3
    hidden_hp_digest = crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game))
    assert hidden_hp_digest != baseline_digest
    hidden.hp = 7
    hidden.position = Vec3(x=10, y=6, z=0)
    assert crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game)) != baseline_digest
    hidden.position = Vec3(x=9, y=6, z=0)
    assert crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game)) == baseline_digest

    # 3. Mutating queued playback behind `_pending` MUST change the mechanical digest.
    from game_playback import PendingMove
    game._playback_queue.append(PendingMove(id=99, unit_id=hero.id, path=[(2, 6), (3, 6)], facings=["E"]))
    assert crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game)) != baseline_digest
    game._playback_queue.clear()

    # 4. Pending decision: prose label/detail/icon MUST NOT change digest, while option/data MUST.
    from models import DecisionOption
    game._offer_decision(
        hero,
        "Original Title",
        "Original description text.",
        kind="mastery",
        options=[DecisionOption(id="use", label="Original Button")],
        data={"property": "graze", "target_id": hidden.id},
    )
    dec_base = crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game))
    game.pending_decision.label = "Updated Polished Title"
    game.pending_decision.detail = "Updated Polished Description"
    game.pending_decision.icon = "new_custom_icon"
    game.pending_decision.options[0].label = "Updated Button Copy"
    assert crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game)) == dec_base
    game._decision_data["target_id"] = "other-target"
    assert crv.canonical_sha256_data(crv.mechanical_combat_snapshot(game)) != dec_base


def test_cosmetic_updates_preserve_district_manual_save_and_live_checkpoints_in_fresh_process(
    isolated_client,
):
    """Simulates a non-rules update (reworded log/action/decision/title copy) in a fresh subprocess."""
    client, root = isolated_client
    specs = [
        ("hero-fighter", "Alden", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    dist_sess, _ = _make_leveled_campaign(
        root,
        level=2,
        xp=300,
        gp=50,
        party_name="Cosmetic Survival District",
        seed=701,
        specs=specs,
        hp_by_class={"fighter": 20, "cleric": 16, "wizard": 14, "rogue": 16},
    )
    tab = Tab(client)
    view = tab.post(f"/campaigns/{dist_sess.instance_id}/resume", {}).json()
    _enable_autosave(tab, view["id"])
    view = accept(tab, view=view)
    view = execute(tab, "attack", confirmed=True, view=view)
    view = combat_action(tab, {"type": "confirm_deployment"})
    if view["combat"].get("initiative_ties"):
        view = combat_action(tab, {"type": "initiative_order", "unit_ids": view["combat"]["initiative_ties"][0]})
    if not view["combat"].get("pending_decision"):
        active_id = view["combat"].get("active_unit_id")
        active_unit = next((u for u in view["combat"]["units"] if u["id"] == active_id), None)
        if active_unit and active_unit.get("controller") == "player":
            view = combat_action(tab, {"type": "dodge", "unit_id": active_id})
    save_resp = tab.post(f"/campaigns/{view['id']}/saves", {"name": "Mid-fight cosmetic test", "revision": view["revision"]})
    assert save_resp.status_code == 200, save_resp.text
    save_id = save_resp.json()["id"]
    dist_row = next(r for r in client.get("/campaigns").json() if r["id"] == view["id"])
    dist_live = next(o for o in dist_row["recovery_options"] if o["kind"] == "live_checkpoint")

    # Regional fight with live checkpoint in a separate campaign row.
    reg_sess, _ = _make_l8_smoking_bay_campaign(root, seed=702)
    tab2 = Tab(client)
    rview = tab2.post(f"/campaigns/{reg_sess.instance_id}/resume", {}).json()
    _enable_autosave(tab2, rview["id"])
    for arc, method, params in (
        ("hub", "enter_smoking_bay", {"slice": "slice1"}),
        ("smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"}),
        ("smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True}),
        ("smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"}),
        ("smoking_bay", "start_tactical_combat", {"encounter_id": "encounter.bmsb.0909_maelstrom"}),
    ):
        rview = _send_regional_http(tab2, arc, method, params).json()
    rview = combat_action(tab2, {"type": "confirm_deployment"})
    reg_row = next(r for r in client.get("/campaigns").json() if r["id"] == rview["id"])
    reg_live = next(o for o in reg_row["recovery_options"] if o["kind"] == "live_checkpoint")

    # Fresh subprocess with altered UI prose, decision labels, action icons, and regional title.
    code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
import campaign_api
import campaign_arcs
import campaign_live_checkpoint as live_cp
import campaign_manual_saves as manual
from campaign_player import project
from game import GameSession

# Simulate cosmetic-only game update (new prose, action labels/icons, decision copy, encounter title).
orig_push = GameSession._push_log
def patched_push(self, kind, *, actor, text, **fields):
    return orig_push(self, kind, actor=actor, text="[Updated Copy] " + text, **fields)
GameSession._push_log = patched_push

orig_actions = GameSession._combat_actions
def patched_actions(self, unit):
    rows = orig_actions(self, unit)
    for row in rows:
        row.label = "Polished: " + row.label
        row.description = "Updated description text"
        row.icon = "new_icon_override"
    return rows
GameSession._combat_actions = patched_actions

orig_offer = GameSession._offer_decision
def patched_offer(self, unit, label, detail, **kwargs):
    return orig_offer(self, unit, "Updated: " + label, "Updated detail text", **kwargs)
GameSession._offer_decision = patched_offer

orig_ctx_init = campaign_arcs.ArcCombatContext.__init__
def patched_ctx_init(self, *args, **kwargs):
    orig_ctx_init(self, *args, **kwargs)
    self.title = "Updated Regional Battle Title"
campaign_arcs.ArcCombatContext.__init__ = patched_ctx_init

root = Path(sys.argv[1])
save_id, dist_cid, dist_rev, dist_cp, reg_cid, reg_rev, reg_cp = sys.argv[2:9]
store = CampaignStore(root)

m_sess, m_view = manual.load_branch(save_id, root, store, campaign_api.dispatch)
d_sess = live_cp.restore_live_checkpoint(store, dist_cid, revision=int(dist_rev), checkpoint_id=dist_cp, dispatch=campaign_api.dispatch)
r_sess = live_cp.restore_live_checkpoint(store, reg_cid, revision=int(reg_rev), checkpoint_id=reg_cp, dispatch=campaign_api.dispatch)

print(json.dumps({
    'manual_mode': m_view.view.mode,
    'manual_has_combat': m_view.combat is not None,
    'manual_log_updated': any(e.text.startswith('[Updated Copy]') for e in m_view.combat.combat_log),
    'manual_actions_updated': any(a.label.startswith('Polished: ') for a in m_view.combat.combat_actions),
    'manual_decision_updated': bool(
        m_view.combat.pending_decision and m_view.combat.pending_decision.label.startswith('Updated: ')
    ),
    'dist_live_ok': project(d_sess).combat is not None,
    'reg_live_ok': project(r_sess).combat is not None,
    'reg_title': r_sess._arc_combat.title,
}))
"""
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(root),
            save_id,
            view["id"],
            str(dist_live["revision"]),
            dist_live["checkpoint_id"],
            rview["id"],
            str(reg_live["revision"]),
            reg_live["checkpoint_id"],
        ],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        env={**os.environ, "ENGINE_DATA_DIR": str(root), "PYTHONHASHSEED": "714"},
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    assert result["manual_mode"] == "combat"
    assert result["manual_has_combat"] is True
    assert (
        result["manual_log_updated"]
        or result["manual_actions_updated"]
        or result["manual_decision_updated"]
    )
    assert result["dist_live_ok"] is True
    assert result["reg_live_ok"] is True
    assert result["reg_title"] == "Updated Regional Battle Title"


def test_rules_version_bump_lists_upfront_refuses_default_and_supports_precombat_fallback(
    isolated_client, monkeypatch
):
    """Bumping COMBAT_RULES_VERSION surfaces incompatibility upfront and offers safe origin fallback."""
    client, root = isolated_client
    specs = [
        ("hero-fighter", "Alden", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    sess, _ = _make_leveled_campaign(
        root,
        level=2,
        xp=300,
        gp=75,
        party_name="Fallback Party",
        seed=703,
        specs=specs,
        hp_by_class={"fighter": 20, "cleric": 16, "wizard": 14, "rogue": 16},
    )
    tab = Tab(client)
    view = tab.post(f"/campaigns/{sess.instance_id}/resume", {}).json()
    _enable_autosave(tab, view["id"])
    view = accept(tab, view=view)
    before_fight_location = view["view"]["location"]
    before_fight_gp = view["view"]["currency_gp"]

    quiet_save = tab.post(
        f"/campaigns/{view['id']}/saves",
        {"name": "Quiet Before Fight", "revision": view["revision"]},
    ).json()

    view = execute(tab, "attack", confirmed=True, view=view)
    view = combat_action(tab, {"type": "confirm_deployment"})
    fight_save = tab.post(
        f"/campaigns/{view['id']}/saves",
        {"name": "Mid-Fight Save", "revision": view["revision"]},
    ).json()
    assert fight_save["can_load"] is True
    assert fight_save["can_load_precombat"] is False
    assert fight_save["rules_version"] == crv.COMBAT_RULES_VERSION

    manual_db = root / "campaign_manual_saves.sqlite3"
    manual_sha_before = _sha256(manual_db)

    # Simulate an engine update that raises COMBAT_RULES_VERSION by 1.
    monkeypatch.setattr(crv, "COMBAT_RULES_VERSION", crv.COMBAT_RULES_VERSION + 1)

    # 1. Live combat checkpoint lists incompatible_build upfront while keeping precombat available.
    camp_row = next(r for r in client.get("/campaigns").json() if r["id"] == view["id"])
    opts = {o["kind"]: o for o in camp_row["recovery_options"]}
    assert opts["live_checkpoint"]["status"] == "incompatible_build"
    assert opts["live_checkpoint"]["available"] is False
    assert opts["precombat"]["available"] is True

    # 2. Manual saves list upfront compatibility + precombat fallback flag.
    listed = {r["id"]: r for r in client.get("/campaign-saves").json()}
    assert listed[quiet_save["id"]]["can_load"] is True
    assert listed[quiet_save["id"]]["can_load_precombat"] is False
    assert listed[quiet_save["id"]]["unavailable_reason"] is None

    old_fight = listed[fight_save["id"]]
    assert old_fight["name"] == "Mid-Fight Save"
    assert old_fight["party_name"] == "Fallback Party"
    assert old_fight["mode"] == "combat"
    assert old_fight["can_load"] is False
    assert old_fight["can_load_precombat"] is True
    assert "earlier rules version" in old_fight["unavailable_reason"]

    # 3. Default load refuses with HTTP 400 and preserves SQLite bytes identically.
    other = Tab(client)
    refused = other.post(f"/campaign-saves/{fight_save['id']}/load", {})
    assert refused.status_code == 400
    assert "needs the engine version that created it" in refused.json()["detail"]
    assert _sha256(manual_db) == manual_sha_before

    # 4. Quiet save still loads normally across rules version bumps.
    quiet_loaded = other.post(f"/campaign-saves/{quiet_save['id']}/load", {})
    assert quiet_loaded.status_code == 200, quiet_loaded.text
    assert quiet_loaded.json()["view"]["location"] == before_fight_location
    assert quiet_loaded.json()["combat"] is None

    # 5. Precombat recovery on a quiet save is rejected cleanly.
    bad_pre = other.post(f"/campaign-saves/{quiet_save['id']}/load", {"recovery": "precombat"})
    assert bad_pre.status_code == 400

    # 6. Precombat fallback on the older mid-fight save opens a quiet branch before the fight!
    fallback = other.post(f"/campaign-saves/{fight_save['id']}/load", {"recovery": "precombat"})
    assert fallback.status_code == 200, fallback.text
    fb_view = fallback.json()
    assert fb_view["id"] != view["id"]
    assert fb_view["view"]["mode"] == "explore"
    assert fb_view["combat"] is None
    assert fb_view["view"]["location"] == before_fight_location
    assert fb_view["view"]["currency_gp"] == before_fight_gp
    assert "before this fight" in (fb_view.get("notice") or "")
    assert _sha256(manual_db) == manual_sha_before


def test_legacy_pre_b6_mismatched_combat_fixture_offers_precombat_fallback_and_preserves_bytes(
    isolated_client,
):
    """Historical pre-B6 mid-fight saves stay refused on default load but can load before combat."""
    client, root = isolated_client
    digests = _copy_fixture_bundle("mismatched_engine_combat", root)
    save_id = RESTRUCTURING_MANIFEST["fixtures"]["mismatched_engine_combat"]["ids"]["manual_save_id"]

    rows = {r["id"]: r for r in client.get("/campaign-saves").json()}
    row = rows[save_id]
    assert row["can_load"] is False
    assert row["can_load_precombat"] is True
    assert row["unavailable_reason"]

    tab = Tab(client)
    assert tab.post(f"/campaign-saves/{save_id}/load", {}).status_code == 400
    assert _sha256(root / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]

    recovered = tab.post(f"/campaign-saves/{save_id}/load", {"recovery": "precombat"})
    assert recovered.status_code == 200, recovered.text
    rec_view = recovered.json()
    assert rec_view["view"]["mode"] == "explore"
    assert rec_view["combat"] is None
    assert _sha256(root / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]

    # The branched precombat expedition has a clean migrated origin and can be saved and reloaded immediately.
    resaved = tab.post(
        f"/campaigns/{rec_view['id']}/saves",
        {"name": "Saved after legacy precombat fallback", "revision": rec_view["revision"]},
    )
    assert resaved.status_code == 200, resaved.text
    reloaded = Tab(client).post(f"/campaign-saves/{resaved.json()['id']}/load", {})
    assert reloaded.status_code == 200, reloaded.text
    assert reloaded.json()["view"]["location"] == rec_view["view"]["location"]


def test_unbumped_mechanical_rule_drift_fails_closed_on_replay(isolated_client, monkeypatch):
    """If a rule changes without bumping COMBAT_RULES_VERSION, replay still fails closed on digest."""
    client, root = isolated_client
    specs = [
        ("hero-fighter", "Alden", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    sess, _ = _make_leveled_campaign(
        root,
        level=2,
        xp=300,
        gp=50,
        party_name="Drift Guard Party",
        seed=704,
        specs=specs,
        hp_by_class={"fighter": 20, "cleric": 16, "wizard": 14, "rogue": 16},
    )
    tab = Tab(client)
    view = tab.post(f"/campaigns/{sess.instance_id}/resume", {}).json()
    _enable_autosave(tab, view["id"])
    view = accept(tab, view=view)
    view = execute(tab, "attack", confirmed=True, view=view)
    view = combat_action(tab, {"type": "confirm_deployment"})
    save_id = tab.post(
        f"/campaigns/{view['id']}/saves",
        {"name": "Drift Guard Save", "revision": view["revision"]},
    ).json()["id"]
    camp_row = next(r for r in client.get("/campaigns").json() if r["id"] == view["id"])
    live_opt = next(o for o in camp_row["recovery_options"] if o["kind"] == "live_checkpoint")

    # Inject a silent mechanical divergence during replay without changing COMBAT_RULES_VERSION.
    orig_apply = GameSession.apply

    def drifted_apply(self, action):
        out = orig_apply(self, action)
        for u in self.units.values():
            if u.controller == "ai":
                u.hp = max(1, u.hp - 1)
                break
        return out

    monkeypatch.setattr(GameSession, "apply", drifted_apply)
    other = Tab(client)
    assert other.post(f"/campaign-saves/{save_id}/load", {}).status_code == 400
    live_fail = other.post(
        f"/campaigns/{view['id']}/resume",
        {
            "recovery": "live_checkpoint",
            "revision": live_opt["revision"],
            "checkpoint_id": live_opt["checkpoint_id"],
        },
    )
    assert live_fail.status_code == 409
    assert "did not match the saved checkpoint" in live_fail.json()["detail"]


def test_frozen_combat_rules_fixtures_verify_cleanly():
    """Guardrail script replays the current frozen bundle and cleanly refuses every older one."""
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/check_combat_rules_replay.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONHASHSEED": "714"},
        timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert re.search(rf"PASS: combat_rules_v{crv.COMBAT_RULES_VERSION} \(\d+ cases; verified replay\)", proc.stdout)
    for older in range(1, crv.COMBAT_RULES_VERSION):
        assert re.search(rf"PASS: combat_rules_v{older} \(\d+ cases; verified older-version refusal\)", proc.stdout)
