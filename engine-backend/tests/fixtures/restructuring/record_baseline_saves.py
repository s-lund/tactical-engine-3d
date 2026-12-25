"""Capture clean baseline synthetic save fixtures for R6 restructuring (Task S1).

Run ONLY on the clean pre-restructuring baseline (`19d20985bc20fab1172a63313df64621e35ce6df`)
before any production runtime edits:

    uv run --project engine-backend --locked python engine-backend/tests/fixtures/restructuring/record_baseline_saves.py

All fixtures are captured in an isolated temporary `ENGINE_DATA_DIR` (never touching
`engine-backend/data/`), using strictly synthetic parties and deterministic RNG seeds.
Each bundle stores compact VACUUMed SQLite artifacts plus SHA-256 digests, package pins,
engine source fingerprint, and expected state assertions in `manifest.json`.

SRD 5.2 consumers are exercised unchanged; see repository NOTICE.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BACKEND = ROOT / "engine-backend"
TESTS_DIR = BACKEND / "tests"

# Guarantee isolation before importing persist / main.
_BOOTSTRAP_DIR = Path(tempfile.mkdtemp(prefix="r6-s1-capture-bootstrap-"))
os.environ["ENGINE_DATA_DIR"] = str(_BOOTSTRAP_DIR)

sys.path[:0] = [str(BACKEND), str(TESTS_DIR)]

from fastapi.testclient import TestClient  # noqa: E402

import campaign_api  # noqa: E402
import campaign_api_models as m  # noqa: E402
import campaign_manual_saves as manual  # noqa: E402
import campaign_packages  # noqa: E402
import campaign_player  # noqa: E402
from adventure import district_state as d  # noqa: E402
from adventure.campaign import pin  # noqa: E402
from adventure.campaign_state import (  # noqa: E402
    CURRENT_SCHEMA,
    SCHEMA13_STATE_DEFAULTS,
    CampaignRecord,
)
from adventure.campaign_store import CampaignStore  # noqa: E402
from campaign_arcs import ArcStore, project_regional_arcs  # noqa: E402
from models import CharacterDraft  # noqa: E402
from persist import JsonStore, get_store, set_store  # noqa: E402
from srd.character import finalize_character, unit_from_character  # noqa: E402
from srd.magic_initiate import owned_spell_ids  # noqa: E402
from srd.spell_access import recommended  # noqa: E402
from test_session_runtime import Tab  # noqa: E402

EXPECTED_BASELINE_COMMIT = "19d20985bc20fab1172a63313df64621e35ce6df"
SYNTHETIC_SCHEMA12_FINGERPRINT = hashlib.sha256(
    b"r6-synthetic-schema12-exploration-engine"
).hexdigest()
SYNTHETIC_MISMATCHED_COMBAT_FINGERPRINT = hashlib.sha256(
    b"r6-synthetic-mismatched-combat-engine-pre-r6"
).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vacuum_sqlite(path: Path) -> None:
    con = sqlite3.connect(path)
    try:
        con.execute("VACUUM")
    finally:
        con.close()


def copy_sqlite_files(src_root: Path, dst_dir: Path, names: tuple[str, ...]) -> dict[str, dict[str, object]]:
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    recorded: dict[str, dict[str, object]] = {}
    for name in names:
        src = src_root / name
        assert src.is_file(), f"Missing expected SQLite artifact: {src}"
        dst = dst_dir / name
        shutil.copy2(src, dst)
        vacuum_sqlite(dst)
        rel = dst.relative_to(HERE).as_posix()
        recorded[rel] = {
            "sha256": sha256_file(dst),
            "bytes": dst.stat().st_size,
        }
    return recorded


def _current(tab: Tab) -> dict:
    response = tab.client.get("/campaigns/active", headers={"X-Game-Session": tab.session_id})
    assert response.status_code == 200, response.text
    tab.revision = response.headers["x-state-revision"]
    return response.json()


def _intent(tab: Tab, body: dict) -> dict:
    state = _current(tab)
    response = tab.post(
        f"/campaigns/{state['id']}/intent",
        {"revision": state["revision"], "intent": body},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _travel(tab: Tab, destination_suffix: str) -> dict:
    state = _current(tab)
    route = next(
        row["id"]
        for row in state["view"]["exits"]
        if row["destination"] == "loc.bm." + destination_suffix
    )
    return _intent(tab, {"type": "travel", "route": route})


def _execute(tab: Tab, label_suffix: str, **kwargs) -> dict:
    state = _current(tab)
    action = next(
        a.id
        for a in campaign_packages.package()[0].actions
        if a.location == state["view"]["location"]
        and a.label.text_id == "bm.choice." + label_suffix
    )
    return _intent(tab, {"type": "execute", "action": action, **kwargs})


def _combat_action(tab: Tab, action: dict) -> dict:
    view = _current(tab)
    body = {"revision": view["revision"], "action": action}
    if action["type"] in {"settle_move", "settle_combat", "cancel_move"}:
        body.update(
            playback_id=view["combat"]["playback"]["id"],
            playback_epoch=view["combat"]["playback_epoch"],
        )
    response = tab.post(f"/campaigns/{view['id']}/combat", body)
    assert response.status_code == 200, response.text
    return response.json()


def _save_manual(tab: Tab, name: str) -> dict:
    view = _current(tab)
    response = tab.post(
        f"/campaigns/{view['id']}/saves",
        {"name": name, "revision": view["revision"]},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _create_focused_party(tab: Tab, *, name: str) -> dict:
    contract = json.loads((ROOT / "docs/focused-party-builds.json").read_text(encoding="utf-8"))
    ids = []
    for member in contract["members"]:
        response = tab.post("/characters", member["draft"])
        assert response.status_code == 200, response.text
        ids.append(response.json()["id"])
    response = tab.post("/parties", {"name": name, "character_ids": ids})
    assert response.status_code == 200, response.text
    return response.json()


def _start_campaign(tab: Tab, *, party: dict, seed: int) -> dict:
    orig_create = campaign_player.PlayerCampaignSession.create.__func__

    def _seeded_create(cls, *args, **kwargs):
        kwargs.setdefault("rng", random.Random(seed))
        return orig_create(cls, *args, **kwargs)

    campaign_player.PlayerCampaignSession.create = classmethod(_seeded_create)  # type: ignore[method-assign]
    try:
        response = tab.post(
            "/campaigns",
            {"party_id": party["id"], "party_revision": party["revision"]},
        )
        assert response.status_code == 200, response.text
        return response.json()
    finally:
        campaign_player.PlayerCampaignSession.create = classmethod(orig_create)  # type: ignore[method-assign]


def _accept_opening_survey(tab: Tab) -> None:
    _travel(tab, "temple")
    _execute(tab, "accept")
    _execute(tab, "supplies_accept")
    _travel(tab, "harbor")
    _travel(tab, "landing")


def _arena_snapshot(combat: dict | None) -> dict | None:
    if combat is None:
        return None
    result = deepcopy(combat)
    for key in ("playback_epoch", "state_revision", "session_instance", "saved_party_id"):
        result.pop(key, None)
    return result


def _make_leveled_campaign(
    root: Path,
    *,
    level: int,
    xp: int,
    gp: int,
    party_name: str,
    seed: int,
    specs: list[tuple[str, str, str, str, str]],
    hp_by_class: dict[str, int],
):
    store = CampaignStore(root)
    ir, catalog, bindings, _ = campaign_packages.package()
    records = {}
    units = {}
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = level
        rec.subclass = subclass
        rec.hp = rec.hp_max = hp_by_class[cls_id]
        rec.xp = xp
        rec.gold_gp = gp if idx == 0 else 0
        if cls_id in {"cleric", "wizard", "sorcerer"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            rec.spell_selection = recommended(
                cls_id,
                level=level,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = level
        records[hid] = rec
        unit = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        unit.hp = unit.hp_max = rec.hp_max
        units[hid] = unit
    party = d.Party(records=records, units=units, currency_gp=gp, xp_remainder=0)
    session = campaign_player.PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name=party_name,
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    return session, store


def _send_regional(tab: Tab, arc: str, method: str, params: dict | None = None) -> dict:
    return _intent(
        tab,
        {
            "type": "regional_arc",
            "arc": arc,
            "method": method,
            "params": params or {},
        },
    )


def _with_client(fn):
    import main

    with tempfile.TemporaryDirectory(prefix="r6-s1-case-", ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        set_store(JsonStore(root))
        try:
            with TestClient(main.app) as client:
                return fn(client, root)
        finally:
            set_store(None)


def capture_exploration() -> dict:
    def _run(client: TestClient, root: Path):
        tab = Tab(client)
        party = _create_focused_party(tab, name="R6 Exploration Party")
        _start_campaign(tab, party=party, seed=101)
        _travel(tab, "temple")
        _execute(tab, "accept")
        _execute(tab, "supplies_accept")
        at_harbor = _travel(tab, "harbor")
        saved = _save_manual(tab, "R6 Baseline Exploration")
        at_landing = _travel(tab, "landing")

        manual_row = manual.ManualStore(root).get(saved["id"])
        autosave_row = CampaignStore(root).get(at_landing["id"])
        files = copy_sqlite_files(
            root,
            HERE / "exploration",
            ("campaigns.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        return {
            "description": "Schema-13 exploration autosave (at loc.bm.landing) plus named manual save (at loc.bm.harbor, zero replay events).",
            "category": "exploration",
            "schema_version": autosave_row.schema_version,
            "manual_save_version": manual_row.version,
            "files": files,
            "ids": {
                "campaign_id": autosave_row.id,
                "party_id": autosave_row.party_id,
                "manual_save_id": saved["id"],
            },
            "expected": {
                "autosave": {
                    "location": autosave_row.snapshot.state.location,
                    "mode": autosave_row.snapshot.state.mode,
                    "revision": autosave_row.revision,
                    "elapsed_rounds": autosave_row.snapshot.state.elapsed_rounds,
                    "currency_gp": autosave_row.snapshot.state.party.currency_gp,
                    "quest_survey": autosave_row.snapshot.state.quests["quest.bm.survey"],
                    "interrupted_combat": autosave_row.interrupted_combat,
                    "packages": [p.id for p in autosave_row.packages],
                },
                "manual_save": {
                    "name": manual_row.summary.name,
                    "digest": manual_row.digest,
                    "engine_fingerprint": manual_row.engine_fingerprint,
                    "events_count": len(manual_row.events),
                    "location": at_harbor["view"]["location"],
                    "mode": at_harbor["view"]["mode"],
                    "revision": at_harbor["revision"],
                    "elapsed_rounds": at_harbor["view"]["elapsed_rounds"],
                    "currency_gp": at_harbor["view"]["currency_gp"],
                },
            },
        }

    return _with_client(_run)


def capture_combat_deployment() -> dict:
    def _run(client: TestClient, root: Path):
        tab = Tab(client)
        party = _create_focused_party(tab, name="R6 Deployment Party")
        _start_campaign(tab, party=party, seed=102)
        _accept_opening_survey(tab)
        in_deploy = _execute(tab, "attack", confirmed=True)
        assert in_deploy["view"]["mode"] == "combat"
        assert in_deploy["combat"]["deployment_pending"] is True
        saved = _save_manual(tab, "R6 Baseline Deployment")

        manual_row = manual.ManualStore(root).get(saved["id"])
        autosave_row = CampaignStore(root).get(in_deploy["id"])
        assert autosave_row.interrupted_combat is True
        assert autosave_row.precombat is not None
        files = copy_sqlite_files(
            root,
            HERE / "combat_deployment",
            ("campaigns.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        return {
            "description": "Schema-13 deployment-phase combat manual save plus interrupted-combat autosave with precombat checkpoint.",
            "category": "combat_deployment",
            "schema_version": autosave_row.schema_version,
            "manual_save_version": manual_row.version,
            "files": files,
            "ids": {
                "campaign_id": autosave_row.id,
                "party_id": autosave_row.party_id,
                "manual_save_id": saved["id"],
            },
            "expected": {
                "autosave": {
                    "interrupted_combat": True,
                    "precombat_location": autosave_row.precombat.state.location,
                    "revision": autosave_row.revision,
                    "elapsed_rounds": autosave_row.precombat.state.elapsed_rounds,
                },
                "manual_save": {
                    "name": manual_row.summary.name,
                    "digest": manual_row.digest,
                    "engine_fingerprint": manual_row.engine_fingerprint,
                    "events_count": len(manual_row.events),
                    "event_kinds": [ev.kind for ev in manual_row.events],
                    "mode": in_deploy["view"]["mode"],
                    "deployment_pending": in_deploy["combat"]["deployment_pending"],
                    "unit_ids": sorted(u["id"] for u in in_deploy["combat"]["units"]),
                    "combat": _arena_snapshot(in_deploy["combat"]),
                },
            },
        }

    return _with_client(_run)


def capture_pending_exploration_check() -> dict:
    def _run(client: TestClient, root: Path):
        tab = Tab(client)
        party_json = _create_focused_party(tab, name="R6 Pending Check Party")
        saved_party = get_store().get_party(party_json["id"])
        fighter = next(r for r in saved_party.members if r.class_id == "fighter")
        fighter.class_level, fighter.xp = 2, 300
        saved_party.combatants = {
            r.id: unit_from_character(r, (0, 0), "N", unit_id=r.id) for r in saved_party.members
        }
        get_store().put_party(saved_party)
        _start_campaign(tab, party=saved_party.model_dump(mode="json"), seed=1)
        _accept_opening_survey(tab)
        _execute(tab, "agree")
        _travel(tab, "tower")
        _travel(tab, "lower")
        before = _execute(tab, "investigate", hero=fighter.id)
        assert before["view"]["pending_check"] is not None
        saved = _save_manual(tab, "R6 Baseline Pending Check")

        manual_row = manual.ManualStore(root).get(saved["id"])
        autosave_row = CampaignStore(root).get(before["id"])
        files = copy_sqlite_files(
            root,
            HERE / "pending_exploration_check",
            ("campaigns.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        return {
            "description": "Schema-13 pending exploration check manual save (decision closure replayed via events) plus baseline autosave.",
            "category": "pending_exploration_check",
            "schema_version": autosave_row.schema_version,
            "manual_save_version": manual_row.version,
            "files": files,
            "ids": {
                "campaign_id": autosave_row.id,
                "party_id": autosave_row.party_id,
                "manual_save_id": saved["id"],
                "fighter_id": fighter.id,
            },
            "expected": {
                "autosave": {
                    "location": autosave_row.snapshot.state.location,
                    "mode": autosave_row.snapshot.state.mode,
                    "revision": autosave_row.revision,
                },
                "manual_save": {
                    "name": manual_row.summary.name,
                    "digest": manual_row.digest,
                    "engine_fingerprint": manual_row.engine_fingerprint,
                    "events_count": len(manual_row.events),
                    "event_kinds": [ev.kind for ev in manual_row.events],
                    "location": before["view"]["location"],
                    "pending_check_kind": before["view"]["pending_check"]["kind"],
                    "pending_check_options": list(before["view"]["pending_check"]["options"]),
                },
            },
        }

    return _with_client(_run)


def capture_pending_combat_decision() -> dict:
    def _run(client: TestClient, root: Path):
        tab = Tab(client)
        party = _create_focused_party(tab, name="R6 Combat Decision Party")
        _start_campaign(tab, party=party, seed=102)
        _accept_opening_survey(tab)
        _execute(tab, "attack", confirmed=True)
        decision = _combat_action(tab, {"type": "confirm_deployment"})
        for _ in range(10):
            if decision["combat"]["pending_decision"] is not None:
                break
            if decision["combat"]["initiative_ties"]:
                decision = _combat_action(
                    tab,
                    {"type": "initiative_order", "unit_ids": decision["combat"]["initiative_ties"][0]},
                )
            elif decision["combat"]["playback"]:
                act = "settle_move" if decision["combat"]["playback"]["kind"] == "move" else "settle_combat"
                decision = _combat_action(tab, {"type": act})
        assert decision["combat"]["pending_decision"] is not None
        saved = _save_manual(tab, "R6 Baseline Combat Decision")

        manual_row = manual.ManualStore(root).get(saved["id"])
        autosave_row = CampaignStore(root).get(decision["id"])
        files = copy_sqlite_files(
            root,
            HERE / "pending_combat_decision",
            ("campaigns.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        return {
            "description": "Schema-13 combat pending-decision manual save (Alert initiative choice active) plus interrupted-combat autosave.",
            "category": "pending_combat_decision",
            "schema_version": autosave_row.schema_version,
            "manual_save_version": manual_row.version,
            "files": files,
            "ids": {
                "campaign_id": autosave_row.id,
                "party_id": autosave_row.party_id,
                "manual_save_id": saved["id"],
            },
            "expected": {
                "manual_save": {
                    "name": manual_row.summary.name,
                    "digest": manual_row.digest,
                    "engine_fingerprint": manual_row.engine_fingerprint,
                    "events_count": len(manual_row.events),
                    "event_kinds": [ev.kind for ev in manual_row.events],
                    "pending_decision_label": decision["combat"]["pending_decision"]["label"],
                    "pending_decision_options": [
                        opt["id"] for opt in decision["combat"]["pending_decision"]["options"]
                    ],
                    "deployment_pending": decision["combat"]["deployment_pending"],
                    "combat": _arena_snapshot(decision["combat"]),
                },
            },
        }

    return _with_client(_run)


def capture_combat_movement() -> dict:
    def _run(client: TestClient, root: Path):
        tab = Tab(client)
        party = _create_focused_party(tab, name="R6 Combat Movement Party")
        _start_campaign(tab, party=party, seed=102)
        _accept_opening_survey(tab)
        _execute(tab, "attack", confirmed=True)
        for _ in range(60):
            combat = _current(tab)["combat"]
            if combat["deployment_pending"]:
                _combat_action(tab, {"type": "confirm_deployment"})
            elif combat["playback"]:
                kind = "settle_move" if combat["playback"]["kind"] == "move" else "settle_combat"
                _combat_action(tab, {"type": kind})
            elif combat["pending_decision"]:
                _combat_action(
                    tab,
                    {
                        "type": "decide",
                        "decision_id": combat["pending_decision"]["id"],
                        "option_id": "skip",
                    },
                )
            elif combat["initiative_ties"]:
                _combat_action(
                    tab,
                    {"type": "initiative_order", "unit_ids": combat["initiative_ties"][0]},
                )
            else:
                break
        combat = _current(tab)["combat"]
        hero = next(u for u in combat["units"] if u["id"] == combat["active_unit_id"])
        selected = _combat_action(tab, {"type": "select", "unit_id": hero["id"]})
        target = selected["combat"]["reachable_tiles"][0]
        moved = _combat_action(tab, {"type": "move", "unit_id": hero["id"], "target": target})
        assert moved["combat"]["playback"] is not None
        assert moved["combat"]["playback"]["kind"] == "move"
        saved = _save_manual(tab, "R6 Baseline Combat Movement")

        manual_row = manual.ManualStore(root).get(saved["id"])
        autosave_row = CampaignStore(root).get(moved["id"])
        files = copy_sqlite_files(
            root,
            HERE / "combat_movement",
            ("campaigns.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        # Also record deterministic post-settle state for verification after replay.
        settled = _combat_action(tab, {"type": "settle_move"})
        settled_hero = next(u for u in settled["combat"]["units"] if u["id"] == hero["id"])
        return {
            "description": "Schema-13 combat movement replay event-log manual save with active move playback and deterministic post-settle target.",
            "category": "combat_movement",
            "schema_version": autosave_row.schema_version,
            "manual_save_version": manual_row.version,
            "files": files,
            "ids": {
                "campaign_id": autosave_row.id,
                "party_id": autosave_row.party_id,
                "manual_save_id": saved["id"],
                "active_unit_id": hero["id"],
            },
            "expected": {
                "manual_save": {
                    "name": manual_row.summary.name,
                    "digest": manual_row.digest,
                    "engine_fingerprint": manual_row.engine_fingerprint,
                    "events_count": len(manual_row.events),
                    "event_kinds": [ev.kind for ev in manual_row.events],
                    "active_unit_id": hero["id"],
                    "move_target": target,
                    "playback_kind": moved["combat"]["playback"]["kind"],
                    "playback_id": moved["combat"]["playback"]["id"],
                    "settled_position": settled_hero["position"],
                    "combat": _arena_snapshot(moved["combat"]),
                },
            },
        }

    return _with_client(_run)


def capture_regional_borders() -> dict:
    def _run(client: TestClient, root: Path):
        specs = [
            ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
            ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
            ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
            ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
        ]
        session, _ = _make_leveled_campaign(
            root,
            level=5,
            xp=6500,
            gp=600,
            party_name="R6 Borders Sidecar Vanguard",
            seed=201,
            specs=specs,
            hp_by_class={"fighter": 48, "cleric": 38, "wizard": 38, "rogue": 38},
        )
        tab = Tab(client)
        resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
        assert resumed.status_code == 200, resumed.text
        _send_regional(tab, "hub", "enter_borders", {"slice": "slice1"})
        _send_regional(tab, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912"})
        _send_regional(tab, "borders", "accept_signal_watch")
        _send_regional(tab, "borders", "move_local", {"destination": "loc.bmb1.signal_tower"})
        v_sig = _send_regional(tab, "borders", "light_south_signal_tower", {"wait_for_relay": True})
        saved = _save_manual(tab, "R6 Baseline Borders Sidecar")

        autosave_row = CampaignStore(root).get(session.instance_id)
        manual_row = manual.ManualStore(root).get(saved["id"])
        arc_row = ArcStore(root).get(session.instance_id)
        files = copy_sqlite_files(
            root,
            HERE / "regional_borders",
            ("campaigns.sqlite3", "campaign_arcs.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        return {
            "description": "Schema-13 Borders Slice 1 campaign with populated K1/K3 ledgers, ArcStore sidecar (campaign + manual save rows), and manual save.",
            "category": "regional_sidecar",
            "arc": "borders",
            "schema_version": autosave_row.schema_version,
            "manual_save_version": manual_row.version,
            "files": files,
            "ids": {
                "campaign_id": autosave_row.id,
                "party_id": autosave_row.party_id,
                "manual_save_id": saved["id"],
            },
            "expected": {
                "revision": autosave_row.revision,
                "elapsed_rounds": autosave_row.snapshot.state.elapsed_rounds,
                "active_arc": arc_row.active_arc,
                "borders_slice": arc_row.borders_slice,
                "borders_location": v_sig["regional_arcs"]["borders"]["location_id"],
                "signal_relayed": any(
                    s["status"] == "relayed" for s in v_sig["regional_arcs"]["borders"]["signals"]
                ),
                "manual_digest": manual_row.digest,
                "events_count": len(manual_row.events),
            },
        }

    return _with_client(_run)


def capture_regional_smoking_bay() -> dict:
    def _run(client: TestClient, root: Path):
        specs = [
            ("h1", "Ada", "fighter", "champion", "soldier"),
            ("h2", "Ember", "sorcerer", "draconic_sorcery", "sage"),
            ("h3", "Dawn", "cleric", "life_domain", "acolyte"),
            ("h4", "Shade", "rogue", "thief", "criminal"),
        ]
        session, _ = _make_leveled_campaign(
            root,
            level=8,
            xp=34000,
            gp=1500,
            party_name="R6 Smoking Bay Sidecar Quartet",
            seed=202,
            specs=specs,
            hp_by_class={"fighter": 76, "sorcerer": 62, "cleric": 62, "rogue": 62},
        )
        tab = Tab(client)
        resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
        assert resumed.status_code == 200, resumed.text
        _send_regional(tab, "hub", "enter_smoking_bay", {"slice": "slice1"})
        _send_regional(tab, "smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"})
        _send_regional(tab, "smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True})
        v_mael = _send_regional(tab, "smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"})
        saved = _save_manual(tab, "R6 Baseline Smoking Bay Sidecar")

        autosave_row = CampaignStore(root).get(session.instance_id)
        manual_row = manual.ManualStore(root).get(saved["id"])
        arc_row = ArcStore(root).get(session.instance_id)
        files = copy_sqlite_files(
            root,
            HERE / "regional_smoking_bay",
            ("campaigns.sqlite3", "campaign_arcs.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        return {
            "description": "Schema-13 Smoking Bay Slice 1 campaign with Neptar funeral pledge (3 Viz, water breathing), ArcStore sidecar, and manual save.",
            "category": "regional_sidecar",
            "arc": "smoking_bay",
            "schema_version": autosave_row.schema_version,
            "manual_save_version": manual_row.version,
            "files": files,
            "ids": {
                "campaign_id": autosave_row.id,
                "party_id": autosave_row.party_id,
                "manual_save_id": saved["id"],
            },
            "expected": {
                "revision": autosave_row.revision,
                "elapsed_rounds": autosave_row.snapshot.state.elapsed_rounds,
                "active_arc": arc_row.active_arc,
                "smoking_bay_slice": arc_row.smoking_bay_slice,
                "location_id": v_mael["regional_arcs"]["smoking_bay"]["location_id"],
                "viz_total": v_mael["regional_arcs"]["smoking_bay"]["viz_total"],
                "water_breathing_active": v_mael["regional_arcs"]["smoking_bay"]["water_breathing_active"],
                "manual_digest": manual_row.digest,
                "events_count": len(manual_row.events),
            },
        }

    return _with_client(_run)


def capture_regional_vasan() -> dict:
    def _run(client: TestClient, root: Path):
        specs = [
            ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
            ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
            ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
            ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
        ]
        session, _ = _make_leveled_campaign(
            root,
            level=6,
            xp=14000,
            gp=650,
            party_name="R6 Vasan Sidecar Relief",
            seed=203,
            specs=specs,
            hp_by_class={"fighter": 60, "cleric": 48, "wizard": 48, "rogue": 48},
        )
        tab = Tab(client)
        resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
        assert resumed.status_code == 200, resumed.text
        _send_regional(tab, "hub", "enter_vasan", {"slice": "slice1"})
        _send_regional(tab, "vasan", "talk_bjarni")
        v_crab = _send_regional(tab, "vasan", "travel", {"leg_id": "leg.bmv.2411_to_2706"})
        saved = _save_manual(tab, "R6 Baseline Vasan Sidecar")

        autosave_row = CampaignStore(root).get(session.instance_id)
        manual_row = manual.ManualStore(root).get(saved["id"])
        arc_row = ArcStore(root).get(session.instance_id)
        files = copy_sqlite_files(
            root,
            HERE / "regional_vasan",
            ("campaigns.sqlite3", "campaign_arcs.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        return {
            "description": "Schema-13 Vasan Slice 1 campaign (Ysby charter, Bjarni rumor.bm.08, Crab Shoals), ArcStore sidecar, and manual save.",
            "category": "regional_sidecar",
            "arc": "vasan",
            "schema_version": autosave_row.schema_version,
            "manual_save_version": manual_row.version,
            "files": files,
            "ids": {
                "campaign_id": autosave_row.id,
                "party_id": autosave_row.party_id,
                "manual_save_id": saved["id"],
            },
            "expected": {
                "revision": autosave_row.revision,
                "elapsed_rounds": autosave_row.snapshot.state.elapsed_rounds,
                "active_arc": arc_row.active_arc,
                "vasan_slice": arc_row.vasan_slice,
                "location_id": v_crab["regional_arcs"]["vasan"]["location_id"],
                "rumor_08_status": autosave_row.snapshot.state.k1_factions.knowledge["rumor.bm.08"].status,
                "manual_digest": manual_row.digest,
                "events_count": len(manual_row.events),
            },
        }

    return _with_client(_run)


def capture_legacy_schema12_exploration() -> dict:
    def _run(client: TestClient, root: Path):
        tab = Tab(client)
        party = _create_focused_party(tab, name="R6 Schema-12 Legacy Party")
        _start_campaign(tab, party=party, seed=301)
        _travel(tab, "temple")
        _execute(tab, "accept")
        at_harbor = _travel(tab, "harbor")
        saved = _save_manual(tab, "R6 Legacy Schema 12 Exploration")

        # Re-serialize both the autosave and manual save as exact Schema-12 payloads:
        # pop default empty Schema-13 tables (k1_factions, k3_travel), set schema_version=12,
        # compute the Schema-12 digest via manual.digest(session, version=12), and record a
        # historical non-current engine fingerprint to prove older exploration saves still branch.
        store = CampaignStore(root)
        record = store.get(at_harbor["id"])
        ir, catalog, bindings, _ = campaign_packages.package()
        reloaded = campaign_player.PlayerCampaignSession.resume(
            store,
            record.id,
            ir,
            catalog=catalog,
            bindings=bindings,
            districts=campaign_packages.readable_districts(),
        )
        v12_digest = manual.digest(reloaded, version=12)

        raw_record = record.model_dump(mode="json")
        raw_record["schema_version"] = 12
        for field_name, default_val in SCHEMA13_STATE_DEFAULTS.items():
            assert raw_record["snapshot"]["state"].pop(field_name) == default_val
        assert raw_record["precombat"] is None
        # Verify v12 payload migrates cleanly on read.
        migrated_probe = CampaignRecord.model_validate(deepcopy(raw_record))
        assert migrated_probe.schema_version == CURRENT_SCHEMA == 13

        con = sqlite3.connect(store.path)
        try:
            with con:
                con.execute(
                    "UPDATE campaigns SET payload=? WHERE id=?",
                    (json.dumps(raw_record, separators=(",", ":")), record.id),
                )
        finally:
            con.close()

        manual_store = manual.ManualStore(root)
        raw_manual = manual_store.get(saved["id"]).model_dump(mode="json")
        raw_manual["version"] = 12
        raw_manual["origin"] = raw_record
        raw_manual["events"] = []
        raw_manual["digest"] = v12_digest
        raw_manual["engine_fingerprint"] = SYNTHETIC_SCHEMA12_FINGERPRINT
        con = sqlite3.connect(manual_store.path)
        try:
            with con:
                con.execute(
                    "UPDATE saves SET payload=? WHERE id=?",
                    (json.dumps(raw_manual, separators=(",", ":")), saved["id"]),
                )
        finally:
            con.close()

        files = copy_sqlite_files(
            root,
            HERE / "legacy_schema12_exploration",
            ("campaigns.sqlite3", "campaign_manual_saves.sqlite3"),
        )
        return {
            "description": "Supported older-schema (v12) exploration autosave and named manual save with historical engine fingerprint.",
            "category": "legacy_schema12_exploration",
            "schema_version": 12,
            "manual_save_version": 12,
            "files": files,
            "ids": {
                "campaign_id": record.id,
                "party_id": record.party_id,
                "manual_save_id": saved["id"],
            },
            "expected": {
                "location": at_harbor["view"]["location"],
                "mode": at_harbor["view"]["mode"],
                "revision": record.revision,
                "elapsed_rounds": record.snapshot.state.elapsed_rounds,
                "quest_survey": record.snapshot.state.quests["quest.bm.survey"],
                "manual_digest": v12_digest,
                "manual_engine_fingerprint": SYNTHETIC_SCHEMA12_FINGERPRINT,
                "events_count": 0,
            },
        }

    return _with_client(_run)


def capture_mismatched_engine_combat() -> dict:
    def _run(client: TestClient, root: Path):
        tab = Tab(client)
        party = _create_focused_party(tab, name="R6 Mismatched Engine Party")
        _start_campaign(tab, party=party, seed=401)
        _accept_opening_survey(tab)
        _execute(tab, "attack", confirmed=True)
        saved = _save_manual(tab, "R6 Mismatched Engine Combat Save")

        manual_store = manual.ManualStore(root)
        raw_manual = manual_store.get(saved["id"]).model_dump(mode="json")
        assert len(raw_manual["events"]) >= 1
        raw_manual["engine_fingerprint"] = SYNTHETIC_MISMATCHED_COMBAT_FINGERPRINT
        con = sqlite3.connect(manual_store.path)
        try:
            with con:
                con.execute(
                    "UPDATE saves SET payload=? WHERE id=?",
                    (json.dumps(raw_manual, separators=(",", ":")), saved["id"]),
                )
        finally:
            con.close()

        files = copy_sqlite_files(
            root,
            HERE / "mismatched_engine_combat",
            ("campaign_manual_saves.sqlite3",),
        )
        return {
            "description": "Schema-13 combat event-log manual save stamped with a mismatched engine fingerprint (must be refused and preserved byte-identical).",
            "category": "mismatched_engine_combat",
            "schema_version": CURRENT_SCHEMA,
            "manual_save_version": CURRENT_SCHEMA,
            "files": files,
            "ids": {
                "manual_save_id": saved["id"],
            },
            "expected": {
                "events_count": len(raw_manual["events"]),
                "engine_fingerprint": SYNTHETIC_MISMATCHED_COMBAT_FINGERPRINT,
                "expected_http_status": 400,
                "expected_error_substring": "needs the engine version that created it",
            },
        }

    return _with_client(_run)


def main() -> int:
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    if commit != EXPECTED_BASELINE_COMMIT:
        print(
            f"WARNING: HEAD is {commit}, expected baseline {EXPECTED_BASELINE_COMMIT}",
            file=sys.stderr,
        )

    fp = manual.engine_fingerprint()
    primary = pin(campaign_packages.primary_package()).model_dump(mode="json")
    registered = [pin(p).model_dump(mode="json") for p in campaign_packages.registered_districts()]
    retired = [pin(old).model_dump(mode="json") for old, _ in campaign_packages.district_upgrades()]

    fixtures = {
        "exploration": capture_exploration(),
        "combat_deployment": capture_combat_deployment(),
        "pending_exploration_check": capture_pending_exploration_check(),
        "pending_combat_decision": capture_pending_combat_decision(),
        "combat_movement": capture_combat_movement(),
        "regional_borders": capture_regional_borders(),
        "regional_smoking_bay": capture_regional_smoking_bay(),
        "regional_vasan": capture_regional_vasan(),
        "legacy_schema12_exploration": capture_legacy_schema12_exploration(),
        "mismatched_engine_combat": capture_mismatched_engine_combat(),
    }

    manifest = {
        "baseline_commit": commit,
        "captured_at_schema": CURRENT_SCHEMA,
        "engine_fingerprint": fp,
        "python_version": sys.version.split()[0],
        "package_pins": {
            "primary": primary,
            "registered_districts": registered,
            "retired_districts": retired,
        },
        "note": (
            "Synthetic pre-restructuring baseline saves captured at 19d20985 before runtime edits "
            "via record_baseline_saves.py in an isolated ENGINE_DATA_DIR. Do not edit captured SQLite "
            "artifacts by hand or regenerate them after runtime edits."
        ),
        "fixtures": fixtures,
    }

    manifest_path = HERE / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {manifest_path} ({len(fixtures)} fixture bundles, engine_fingerprint={fp})")
    shutil.rmtree(_BOOTSTRAP_DIR, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
