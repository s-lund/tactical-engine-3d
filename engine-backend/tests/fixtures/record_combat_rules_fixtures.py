"""Record immutable mid-fight and pending-decision fixtures for COMBAT_RULES_VERSION (B6).

Usage:
    uv run --project engine-backend --locked python engine-backend/tests/fixtures/record_combat_rules_fixtures.py

Refuses to overwrite an existing `combat_rules_v<N>/` directory so recorded
baselines remain immutable. Replayed by `scripts/check_combat_rules_replay.py`
and `tests/test_b6_save_update_survival.py`.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sqlite3
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TESTS_DIR = HERE.parent
BACKEND_DIR = TESTS_DIR.parent
for p in (str(BACKEND_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _vacuum(path: Path) -> None:
    if not path.is_file():
        return
    con = sqlite3.connect(path)
    try:
        con.execute("VACUUM")
    finally:
        con.close()


def _copy_dbs(src: Path, dst: Path) -> dict[str, dict[str, object]]:
    dst.mkdir(parents=True, exist_ok=True)
    recorded: dict[str, dict[str, object]] = {}
    for name in ("campaigns.sqlite3", "campaign_manual_saves.sqlite3"):
        source = src / name
        if not source.is_file():
            continue
        target = dst / name
        shutil.copy2(source, target)
        _vacuum(target)
        recorded[name] = {
            "bytes": target.stat().st_size,
            "sha256": _sha256(target),
        }
    return recorded


def _new_client(root: Path):
    from fastapi.testclient import TestClient
    import main
    from persist import JsonStore, set_store
    from session_runtime import SessionMiddleware

    set_store(JsonStore(root))
    return TestClient(SessionMiddleware(main.app))


def _enable_autosave(tab, cid: str) -> None:
    resp = tab.client.put(
        f"/campaigns/{cid}/live-combat-autosave",
        json={"enabled": True},
        headers=tab.headers(),
    )
    tab.revision = resp.headers["x-state-revision"]
    assert resp.status_code == 200, resp.text


def _save_manual(tab, view: dict, name: str) -> str:
    resp = tab.post(
        f"/campaigns/{view['id']}/saves",
        {"name": name, "revision": view["revision"]},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["id"]


def _live_option(client, cid: str) -> dict:
    rows = client.get("/campaigns").json()
    row = next(r for r in rows if r["id"] == cid)
    return next(o for o in row["recovery_options"] if o["kind"] == "live_checkpoint")


def _seed_district_campaign(root: Path, *, seed: int):
    from test_campaign_replay_compat import _make_leveled_campaign

    specs = [
        ("hero-fighter", "Alden", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    return _make_leveled_campaign(
        root,
        level=2,
        xp=300,
        gp=50,
        party_name="Rules V1 Vanguard",
        seed=seed,
        specs=specs,
        hp_by_class={"fighter": 20, "cleric": 16, "wizard": 14, "rogue": 16},
    )


def record_all(target_root: Path | None = None) -> Path:
    from combat_rules_version import COMBAT_RULES_VERSION, combat_rules_fingerprint
    from persist import set_store
    from test_campaign_api import accept, combat_action, current, execute, ready_turn, travel
    from test_campaign_regional_combat_api import _make_l8_smoking_bay_campaign
    from test_campaign_replay_compat import _send_regional_http
    from test_session_runtime import Tab

    target = target_root if target_root is not None else (HERE / f"combat_rules_v{COMBAT_RULES_VERSION}")
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing fixture directory: {target}")

    cases: dict[str, dict[str, object]] = {}
    all_files: dict[str, dict[str, object]] = {}

    with tempfile.TemporaryDirectory(prefix="record-combat-rules-") as scratch_raw:
        scratch = Path(scratch_raw)
        try:
            # 1. District deployment (manual save + live checkpoint)
            d1 = scratch / "district_deployment"
            d1.mkdir()
            sess1, _ = _seed_district_campaign(d1, seed=601)
            with _new_client(d1) as client:
                tab = Tab(client)
                view = tab.post(f"/campaigns/{sess1.instance_id}/resume", {}).json()
                _enable_autosave(tab, view["id"])
                view = accept(tab, view=view)
                view = execute(tab, "attack", confirmed=True, view=view)
                assert view["combat"]["deployment_pending"] is True
                save_id = _save_manual(tab, view, "B6 V1 Deployment")
                live_opt = _live_option(client, view["id"])
                assert live_opt["available"] is True
                files = _copy_dbs(d1, target / "district_deployment")
                for fname, meta in files.items():
                    all_files[f"district_deployment/{fname}"] = meta
                cases["district_deployment"] = {
                    "kind": "district_combat",
                    "campaign_id": view["id"],
                    "manual_save_id": save_id,
                    "live_revision": live_opt["revision"],
                    "live_checkpoint_id": live_opt["checkpoint_id"],
                    "expected": {
                        "location": view["view"]["location"],
                        "mode": "combat",
                        "deployment_pending": True,
                        "unit_count": len(view["combat"]["units"]),
                    },
                }

            # 2. District pending combat decision (Alert: Initiative Swap)
            d2 = scratch / "district_combat_decision"
            d2.mkdir()
            sess2, _ = _seed_district_campaign(d2, seed=602)
            with _new_client(d2) as client:
                tab = Tab(client)
                view = tab.post(f"/campaigns/{sess2.instance_id}/resume", {}).json()
                _enable_autosave(tab, view["id"])
                view = accept(tab, view=view)
                view = execute(tab, "attack", confirmed=True, view=view)
                view = combat_action(tab, {"type": "confirm_deployment"})
                if view["combat"].get("initiative_ties"):
                    view = combat_action(
                        tab,
                        {"type": "initiative_order", "unit_ids": view["combat"]["initiative_ties"][0]},
                    )
                assert view["combat"]["pending_decision"] is not None
                dec = view["combat"]["pending_decision"]
                save_id = _save_manual(tab, view, "B6 V1 Combat Decision")
                live_opt = _live_option(client, view["id"])
                files = _copy_dbs(d2, target / "district_combat_decision")
                for fname, meta in files.items():
                    all_files[f"district_combat_decision/{fname}"] = meta
                cases["district_combat_decision"] = {
                    "kind": "district_combat",
                    "campaign_id": view["id"],
                    "manual_save_id": save_id,
                    "live_revision": live_opt["revision"],
                    "live_checkpoint_id": live_opt["checkpoint_id"],
                    "expected": {
                        "mode": "combat",
                        "deployment_pending": False,
                        "pending_decision_unit_id": dec["unit_id"],
                        "pending_decision_option_ids": [o["id"] for o in dec["options"]],
                    },
                }

            # 3. District active movement playback + settle_move parity
            d3 = scratch / "district_combat_movement"
            d3.mkdir()
            sess3, _ = _seed_district_campaign(d3, seed=603)
            with _new_client(d3) as client:
                tab = Tab(client)
                view = tab.post(f"/campaigns/{sess3.instance_id}/resume", {}).json()
                _enable_autosave(tab, view["id"])
                view = accept(tab, view=view)
                view = execute(tab, "attack", confirmed=True, view=view)
                ready_turn(tab)
                view = current(tab)
                hero_id = view["combat"]["active_unit_id"]
                selected = combat_action(tab, {"type": "select", "unit_id": hero_id})
                step = selected["combat"]["reachable_tiles"][0]
                moved = combat_action(tab, {"type": "move", "unit_id": hero_id, "target": step})
                assert moved["combat"]["playback"]["kind"] == "move"
                save_id = _save_manual(tab, moved, "B6 V1 Combat Movement")
                live_opt = _live_option(client, moved["id"])
                files = _copy_dbs(d3, target / "district_combat_movement")
                for fname, meta in files.items():
                    all_files[f"district_combat_movement/{fname}"] = meta
                # Settle live to record exact expected settled position
                settled = combat_action(tab, {"type": "settle_move"})
                hero_after = next(u for u in settled["combat"]["units"] if u["id"] == hero_id)
                cases["district_combat_movement"] = {
                    "kind": "district_combat_movement",
                    "campaign_id": moved["id"],
                    "manual_save_id": save_id,
                    "live_revision": live_opt["revision"],
                    "live_checkpoint_id": live_opt["checkpoint_id"],
                    "expected": {
                        "mode": "combat",
                        "active_unit_id": hero_id,
                        "playback_kind": "move",
                        "playback_id": moved["combat"]["playback"]["id"],
                        "settled_position": hero_after["position"],
                    },
                }

            # 4. Pending exploration check (Tactical Mind)
            d4 = scratch / "pending_exploration_check"
            d4.mkdir()
            sess4, _ = _seed_district_campaign(d4, seed=1)
            with _new_client(d4) as client:
                tab = Tab(client)
                view = tab.post(f"/campaigns/{sess4.instance_id}/resume", {}).json()
                view = accept(tab, view=view)
                view = execute(tab, "agree", view=view)
                view = travel(tab, "tower", view=view)
                view = travel(tab, "lower", view=view)
                view = execute(tab, "investigate", hero="hero-fighter", view=view)
                assert view["view"]["pending_check"] is not None
                chk = view["view"]["pending_check"]
                save_id = _save_manual(tab, view, "B6 V1 Pending Check")
                files = _copy_dbs(d4, target / "pending_exploration_check")
                for fname, meta in files.items():
                    all_files[f"pending_exploration_check/{fname}"] = meta
                cases["pending_exploration_check"] = {
                    "kind": "pending_exploration_check",
                    "campaign_id": view["id"],
                    "manual_save_id": save_id,
                    "expected": {
                        "location": view["view"]["location"],
                        "pending_check_kind": chk["kind"],
                        "pending_check_options": list(chk["options"]),
                    },
                }

            # 5. Regional live combat checkpoint (Smoking Bay Maelstrom)
            d5 = scratch / "regional_combat"
            d5.mkdir()
            sess5, _ = _make_l8_smoking_bay_campaign(d5, seed=605)
            with _new_client(d5) as client:
                tab = Tab(client)
                view = tab.post(f"/campaigns/{sess5.instance_id}/resume", {}).json()
                _enable_autosave(tab, view["id"])
                for arc, method, params in (
                    ("hub", "enter_smoking_bay", {"slice": "slice1"}),
                    ("smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"}),
                    ("smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True}),
                    ("smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"}),
                    ("smoking_bay", "start_tactical_combat", {"encounter_id": "encounter.bmsb.0909_maelstrom"}),
                ):
                    view = _send_regional_http(tab, arc, method, params).json()
                view = combat_action(tab, {"type": "confirm_deployment"})
                live_opt = _live_option(client, view["id"])
                assert live_opt["available"] is True and live_opt["owner"] == "regional"
                files = _copy_dbs(d5, target / "regional_combat")
                for fname, meta in files.items():
                    all_files[f"regional_combat/{fname}"] = meta
                cases["regional_combat"] = {
                    "kind": "regional_combat",
                    "campaign_id": view["id"],
                    "live_revision": live_opt["revision"],
                    "live_checkpoint_id": live_opt["checkpoint_id"],
                    "expected": {
                        "encounter_id": "encounter.bmsb.0909_maelstrom",
                        "deployment_pending": False,
                        "round_number": view["combat"]["round_number"],
                        "unit_count": len(view["combat"]["units"]),
                    },
                }
        finally:
            set_store(None)

    manifest = {
        "format": "combat-rules-fixtures-v1",
        "rules_version": COMBAT_RULES_VERSION,
        "engine_fingerprint": combat_rules_fingerprint(COMBAT_RULES_VERSION),
        "files": all_files,
        "cases": cases,
    }
    target.mkdir(parents=True, exist_ok=True)
    (target / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Recorded {len(cases)} frozen v{COMBAT_RULES_VERSION} replay fixtures into {target}")
    return target


if __name__ == "__main__":
    record_all()
