"""R6 Tasks S1 & P3: pre-restructuring save compatibility, subprocess replay, and safety regressions.

Exercises immutable synthetic saves captured at baseline revision `19d20985bc20fab1172a63313df64621e35ce6df`
under `tests/fixtures/restructuring/` plus full passing regressions for the three
documented campaign safety defects (P2, P4, P5) from `learnings/2026-12-14-restructuring-review.md`.

All tests run on disposable `tmp_path` directories and never read or modify `engine-backend/data/`.
Existing SRD 5.2 combat/resource consumers are exercised unchanged; see repository NOTICE.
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

from fastapi.testclient import TestClient
import pytest

import campaign_manual_saves as manual
import campaign_packages
import campaign_player
from adventure import district_state as d
from adventure.campaign import pin
from adventure.campaign_state import CURRENT_SCHEMA, RECORD_V12_TO_V13
from adventure.campaign_store import CampaignStore
from models import CharacterDraft
from persist import JsonStore, set_store
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from test_campaign_api import combat_action, current, execute, ready_turn
from test_session_runtime import Tab

BACKEND = Path(__file__).resolve().parents[1]
FIXTURES_ROOT = Path(__file__).resolve().parent / "fixtures" / "restructuring"
MANIFEST = json.loads((FIXTURES_ROOT / "manifest.json").read_text(encoding="utf-8"))
BASELINE_FINGERPRINT = MANIFEST["engine_fingerprint"]

_BASELINE_REPLAY_BUNDLES = (
    "exploration",
    "combat_deployment",
    "pending_exploration_check",
    "pending_combat_decision",
    "combat_movement",
    "regional_borders",
    "regional_smoking_bay",
    "regional_vasan",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _copy_fixture_bundle(fixture_name: str, dst: Path) -> dict[str, str]:
    """Copy a recorded fixture bundle into `dst` and verify original SHA-256 digests."""
    dst.mkdir(parents=True, exist_ok=True)
    entry = MANIFEST["fixtures"][fixture_name]
    digests: dict[str, str] = {}
    for rel, meta in entry["files"].items():
        src = FIXTURES_ROOT / rel
        assert src.is_file(), f"Missing fixture file: {src}"
        assert _sha256(src) == meta["sha256"], f"Fixture file altered on disk: {rel}"
        target = dst / Path(rel).name
        shutil.copy2(src, target)
        actual = _sha256(target)
        assert actual == meta["sha256"]
        digests[target.name] = actual
    return digests


def _arena_snapshot(combat: dict | None) -> dict | None:
    if combat is None:
        return None
    result = deepcopy(combat)
    for key in ("playback_epoch", "state_revision", "session_instance", "saved_party_id"):
        result.pop(key, None)
    return result


def _run_subprocess(code: str, root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "ENGINE_DATA_DIR": str(root),
        "PYTHONHASHSEED": "714",
    }
    return subprocess.run(
        [sys.executable, "-c", code, str(root), *args],
        cwd=BACKEND,
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )


def _sqlite_row_payload(path: Path, table: str, id_col: str, row_id: str) -> str:
    con = sqlite3.connect(path)
    try:
        row = con.execute(f"SELECT payload FROM {table} WHERE {id_col}=?", (row_id,)).fetchone()
        assert row is not None, f"Missing row {row_id} in {path.name}:{table}"
        return row[0]
    finally:
        con.close()


@pytest.fixture
def isolated_client(tmp_path):
    import main

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(main.app) as client:
            yield client, tmp_path
    finally:
        set_store(None)


@pytest.fixture(scope="module")
def baseline_subprocess_results(tmp_path_factory):
    """Replay all captured baseline fixture bundles inside one fresh Python subprocess.

    Each bundle runs against its own disjoint temporary directory under `work_root/<name>`,
    proving true cross-process replay from disk without paying 8x cold package-load cost.
    """
    work_root = tmp_path_factory.mktemp("baseline_replay_subproc")
    spec: dict[str, dict[str, object]] = {}
    pre_state: dict[str, dict[str, object]] = {}

    for name in _BASELINE_REPLAY_BUNDLES:
        bundle_dir = work_root / name
        digests = _copy_fixture_bundle(name, bundle_dir)
        entry = MANIFEST["fixtures"][name]
        campaign_id = entry["ids"]["campaign_id"]
        save_id = entry["ids"]["manual_save_id"]
        pre: dict[str, object] = {
            "dir": bundle_dir,
            "digests": digests,
            "autosave_payload": _sqlite_row_payload(
                bundle_dir / "campaigns.sqlite3", "campaigns", "id", campaign_id
            ),
        }
        if (bundle_dir / "campaign_arcs.sqlite3").is_file():
            pre["arc_campaign_payload"] = _sqlite_row_payload(
                bundle_dir / "campaign_arcs.sqlite3", "arc_states", "owner_id", campaign_id
            )
            pre["arc_save_payload"] = _sqlite_row_payload(
                bundle_dir / "campaign_arcs.sqlite3", "arc_states", "owner_id", save_id
            )
        pre_state[name] = pre
        spec[name] = {
            "dir": str(bundle_dir),
            "category": entry["category"],
            "campaign_id": campaign_id,
            "save_id": save_id,
        }

    spec_path = work_root / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")

    code = """
import json, sys
from pathlib import Path
import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
import campaign_packages
from adventure.campaign_store import CampaignStore
from campaign_player import PlayerCampaignSession, project

root = Path(sys.argv[1])
spec = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
ir, catalog, bindings, _ = campaign_packages.package()
readable = campaign_packages.readable_districts()
results = {'engine_fingerprint': manual.engine_fingerprint(), 'bundles': {}}

for name, cfg in spec.items():
    bdir = Path(cfg['dir'])
    store = CampaignStore(bdir)
    campaign_id = cfg['campaign_id']
    save_id = cfg['save_id']
    cat = cfg['category']

    if cat == 'exploration':
        resumed = PlayerCampaignSession.resume(
            store, campaign_id, ir, catalog=catalog, bindings=bindings, districts=readable,
        )
        resumed_view = project(resumed).model_dump(mode='json')
        branched, branch_view = manual.load_branch(
            save_id, bdir, store, campaign_api.dispatch, join_registered=campaign_api.join_registered,
        )
        results['bundles'][name] = {
            'ok': True,
            'autosave': {
                'id': resumed.instance_id,
                'location': resumed_view['view']['location'],
                'mode': resumed_view['view']['mode'],
                'revision': resumed_view['revision'],
                'elapsed_rounds': resumed_view['view']['elapsed_rounds'],
                'currency_gp': resumed_view['view']['currency_gp'],
                'packages': [p.id for p in resumed.saved_record().packages],
            },
            'branch': {
                'id': branched.instance_id,
                'party_id': branched.party_id,
                'location': branch_view.view.location,
                'mode': branch_view.view.mode,
                'revision': branch_view.revision,
                'elapsed_rounds': branch_view.view.elapsed_rounds,
                'currency_gp': branch_view.view.currency_gp,
            },
        }
    elif cat == 'regional_sidecar':
        resumed = PlayerCampaignSession.resume(
            store, campaign_id, ir, catalog=catalog, bindings=bindings, districts=readable,
        )
        v_resumed = project(resumed).model_dump(mode='json')
        branched, v_branch = manual.load_branch(save_id, bdir, store, campaign_api.dispatch)
        branch_region = store.get_region(branched.instance_id)
        results['bundles'][name] = {
            'ok': True,
            'resumed': {
                'revision': v_resumed['revision'],
                'elapsed_rounds': v_resumed['view']['elapsed_rounds'],
                'regional_arcs': v_resumed['regional_arcs'],
            },
            'branched': {
                'id': branched.instance_id,
                'party_id': branched.party_id,
                'revision': v_branch.revision,
                'regional_arcs': v_branch.regional_arcs.model_dump(mode='json'),
                'stored_region_active_arc': branch_region.active_arc if branch_region else None,
                'stored_region_provenance': (
                    branch_region.provenance.model_dump(mode='json')
                    if branch_region and branch_region.provenance
                    else None
                ),
            },
        }
    else:
        try:
            session, view = manual.load_branch(save_id, bdir, store, campaign_api.dispatch)
        except ValueError as exc:
            results['bundles'][name] = {
                'ok': False,
                'error': str(exc),
                'campaign_count': len(store.list_records()),
            }
            continue
        out = {
            'ok': True,
            'id': session.instance_id,
            'party_id': session.party_id,
            'view': view.model_dump(mode='json'),
        }
        if name == 'combat_movement':
            pb = view.combat.playback
            campaign_api.dispatch(session, m.CombatRequest(
                revision=view.revision,
                action={'type': 'settle_move'},
                playback_id=pb.id,
                playback_epoch=view.combat.playback_epoch,
            ))
            out['settled_combat'] = project(session).model_dump(mode='json')['combat']
        elif name == 'pending_exploration_check':
            chk = view.view.pending_check
            campaign_api.dispatch(session, m.IntentRequest(
                revision=view.revision,
                intent=m.Check(type='decide_check', decision=chk.id, option='skip'),
            ))
            out['resolved_pending_check'] = project(session).view.pending_check is None
        results['bundles'][name] = out

print(json.dumps(results))
"""
    proc = _run_subprocess(code, work_root, str(spec_path))
    assert proc.returncode == 0, proc.stderr
    parsed = json.loads(proc.stdout)
    return {"parsed": parsed, "pre": pre_state}


def _send_regional_http(
    tab: Tab,
    arc: str,
    method: str,
    params: dict | None = None,
    *,
    expected_status: int | None = 200,
):
    state = current(tab)
    response = tab.post(
        f"/campaigns/{state['id']}/intent",
        {
            "revision": state["revision"],
            "intent": {
                "type": "regional_arc",
                "arc": arc,
                "method": method,
                "params": params or {},
            },
        },
    )
    if expected_status is not None:
        assert response.status_code == expected_status, response.text
    return response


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
    party_obj = d.Party(records=records, units=units, currency_gp=gp, xp_remainder=0)
    session = campaign_player.PlayerCampaignSession.create(
        store,
        ir,
        party_obj,
        catalog=catalog,
        bindings=bindings,
        party_name=party_name,
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    return session, store


# ---------------------------------------------------------------------------
# 1. Baseline fixture integrity & package pin verification
# ---------------------------------------------------------------------------


def test_baseline_manifest_digests_and_package_pins_match():
    assert MANIFEST["baseline_commit"] == "19d20985bc20fab1172a63313df64621e35ce6df"
    assert MANIFEST["captured_at_schema"] == 13
    assert CURRENT_SCHEMA == 15
    assert len(MANIFEST["fixtures"]) == 10

    assert MANIFEST["package_pins"]["primary"] == pin(campaign_packages.primary_package()).model_dump(mode="json")
    assert MANIFEST["package_pins"]["registered_districts"] == [
        pin(p).model_dump(mode="json") for p in campaign_packages.registered_districts()
    ]
    assert MANIFEST["package_pins"]["retired_districts"] == [
        pin(old).model_dump(mode="json") for old, _ in campaign_packages.district_upgrades()
    ]

    for name, entry in MANIFEST["fixtures"].items():
        assert entry["files"], f"Fixture {name} must record files"
        for rel, meta in entry["files"].items():
            path = FIXTURES_ROOT / rel
            assert path.is_file(), f"Missing baseline fixture file: {rel}"
            assert path.stat().st_size == meta["bytes"], f"Size drift in {rel}"
            assert _sha256(path) == meta["sha256"], f"SHA-256 drift in {rel}"


# ---------------------------------------------------------------------------
# 2. Exploration autosave + manual save branching in a fresh subprocess
# ---------------------------------------------------------------------------


def test_exploration_autosave_and_manual_save_branch_preserve_originals_in_fresh_process(
    baseline_subprocess_results,
):
    entry = MANIFEST["fixtures"]["exploration"]
    out = baseline_subprocess_results["parsed"]["bundles"]["exploration"]
    pre = baseline_subprocess_results["pre"]["exploration"]
    bundle_dir: Path = pre["dir"]
    digests: dict[str, str] = pre["digests"]
    campaign_id = entry["ids"]["campaign_id"]

    exp_auto = entry["expected"]["autosave"]
    assert out["autosave"]["id"] == campaign_id
    assert out["autosave"]["location"] == exp_auto["location"]
    assert out["autosave"]["mode"] == exp_auto["mode"]
    assert out["autosave"]["revision"] == exp_auto["revision"]
    assert out["autosave"]["elapsed_rounds"] == exp_auto["elapsed_rounds"]
    assert out["autosave"]["currency_gp"] == exp_auto["currency_gp"]
    assert out["autosave"]["packages"] == exp_auto["packages"]

    exp_man = entry["expected"]["manual_save"]
    assert out["branch"]["id"] != campaign_id
    assert out["branch"]["party_id"] != entry["ids"]["party_id"]
    assert out["branch"]["location"] == exp_man["location"]
    assert out["branch"]["mode"] == exp_man["mode"]
    assert out["branch"]["elapsed_rounds"] == exp_man["elapsed_rounds"]
    assert out["branch"]["currency_gp"] == exp_man["currency_gp"]

    # Manual save SQLite file must stay byte-identical; original autosave row untouched.
    assert _sha256(bundle_dir / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]
    assert (
        _sqlite_row_payload(bundle_dir / "campaigns.sqlite3", "campaigns", "id", campaign_id)
        == pre["autosave_payload"]
    )


# ---------------------------------------------------------------------------
# 3. Same-version event replay in fresh subprocesses (captured + current build)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "fixture_name",
    [
        "combat_deployment",
        "pending_exploration_check",
        "pending_combat_decision",
        "combat_movement",
    ],
)
def test_baseline_event_fixtures_replay_or_refuse_by_fingerprint_in_fresh_process(
    baseline_subprocess_results, fixture_name
):
    entry = MANIFEST["fixtures"][fixture_name]
    result = baseline_subprocess_results["parsed"]["bundles"][fixture_name]
    pre = baseline_subprocess_results["pre"][fixture_name]
    bundle_dir: Path = pre["dir"]
    digests: dict[str, str] = pre["digests"]
    same_engine = baseline_subprocess_results["parsed"]["engine_fingerprint"] == BASELINE_FINGERPRINT

    # Original manual save file must ALWAYS stay SHA-256 byte-identical.
    assert _sha256(bundle_dir / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]

    exp = entry["expected"]["manual_save"]
    if same_engine:
        assert result["ok"] is True, result
        assert result["id"] != entry["ids"]["campaign_id"]
        assert result["party_id"] != entry["ids"]["party_id"]
        view = result["view"]
        if fixture_name == "combat_deployment":
            assert view["view"]["mode"] == "combat"
            assert view["combat"]["deployment_pending"] is True
            assert _arena_snapshot(view["combat"]) == exp["combat"]
        elif fixture_name == "pending_exploration_check":
            assert view["view"]["location"] == exp["location"]
            assert view["view"]["pending_check"]["kind"] == exp["pending_check_kind"]
            assert view["view"]["pending_check"]["options"] == exp["pending_check_options"]
            assert result["resolved_pending_check"] is True
        elif fixture_name == "pending_combat_decision":
            assert view["combat"]["deployment_pending"] is False
            assert view["combat"]["pending_decision"]["label"] == exp["pending_decision_label"]
            assert [o["id"] for o in view["combat"]["pending_decision"]["options"]] == exp["pending_decision_options"]
            assert _arena_snapshot(view["combat"]) == exp["combat"]
        elif fixture_name == "combat_movement":
            assert view["combat"]["playback"]["kind"] == exp["playback_kind"]
            assert view["combat"]["playback"]["id"] == exp["playback_id"]
            assert _arena_snapshot(view["combat"]) == exp["combat"]
            hero_after = next(
                u for u in result["settled_combat"]["units"] if u["id"] == exp["active_unit_id"]
            )
            assert hero_after["position"] == exp["settled_position"]
    else:
        # After runtime edits change engine_fingerprint(), captured pre-change event saves
        # must fail closed and leave both SQLite stores byte-identical.
        assert result["ok"] is False
        assert "needs the engine version that created it" in result["error"]
        assert "The original save was preserved." in result["error"]
        assert _sha256(bundle_dir / "campaigns.sqlite3") == digests["campaigns.sqlite3"]


def test_same_version_combat_movement_replays_identically_in_fresh_subprocess(isolated_client):
    """Unconditional same-build replay proof (remains active after future engine edits)."""
    client, root = isolated_client
    _copy_fixture_bundle("exploration", root)
    campaign_id = MANIFEST["fixtures"]["exploration"]["ids"]["campaign_id"]

    tab = Tab(client)
    resumed = tab.post(f"/campaigns/{campaign_id}/resume", {})
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["view"]["location"] == "loc.bm.landing"

    execute(tab, "attack", confirmed=True)
    ready_turn(tab)
    view = current(tab)["combat"]
    hero = next(u for u in view["units"] if u["id"] == view["active_unit_id"])
    selected = combat_action(tab, {"type": "select", "unit_id": hero["id"]})
    target = selected["combat"]["reachable_tiles"][0]
    moved = combat_action(tab, {"type": "move", "unit_id": hero["id"], "target": target})
    save_resp = tab.post(
        f"/campaigns/{moved['id']}/saves",
        {"name": "Same-Build Replay Check", "revision": moved["revision"]},
    )
    assert save_resp.status_code == 200, save_resp.text
    save_id = save_resp.json()["id"]
    manual_before = _sha256(root / "campaign_manual_saves.sqlite3")

    # Advance live session with settle_move + end_turn so we also verify RNG parity post-replay.
    settled_live = combat_action(tab, {"type": "settle_move"})
    ended_live = combat_action(tab, {"type": "end_turn"})

    code = """
import json, sys
from pathlib import Path
import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
from adventure.campaign_store import CampaignStore
from campaign_player import project

root = Path(sys.argv[1])
save_id = sys.argv[2]
store = CampaignStore(root)
session, before = manual.load_branch(save_id, root, store, campaign_api.dispatch)
pb = before.combat.playback
campaign_api.dispatch(session, m.CombatRequest(
    revision=before.revision,
    action={'type': 'settle_move'},
    playback_id=pb.id,
    playback_epoch=before.combat.playback_epoch,
))
settled = project(session)
campaign_api.dispatch(session, m.CombatRequest(
    revision=settled.revision,
    action={'type': 'end_turn'},
))
ended = project(session)
print(json.dumps({
    'before': before.model_dump(mode='json'),
    'settled': settled.model_dump(mode='json'),
    'ended': ended.model_dump(mode='json'),
}))
"""
    proc = _run_subprocess(code, root, save_id)
    assert proc.returncode == 0, proc.stderr
    replayed = json.loads(proc.stdout)

    assert _arena_snapshot(replayed["before"]["combat"]) == _arena_snapshot(moved["combat"])
    assert replayed["before"]["party"] == moved["party"]
    assert replayed["before"]["view"] == moved["view"]
    assert _arena_snapshot(replayed["settled"]["combat"]) == _arena_snapshot(settled_live["combat"])
    assert _arena_snapshot(replayed["ended"]["combat"]) == _arena_snapshot(ended_live["combat"])
    assert _sha256(root / "campaign_manual_saves.sqlite3") == manual_before


# ---------------------------------------------------------------------------
# 4. Existing regional sidecar fixtures (Borders / Smoking Bay / Vasan)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "fixture_name",
    ["regional_borders", "regional_smoking_bay", "regional_vasan"],
)
def test_regional_sidecar_fixtures_resume_and_branch_in_fresh_process(
    baseline_subprocess_results, fixture_name
):
    entry = MANIFEST["fixtures"][fixture_name]
    out = baseline_subprocess_results["parsed"]["bundles"][fixture_name]
    pre = baseline_subprocess_results["pre"][fixture_name]
    bundle_dir: Path = pre["dir"]
    digests: dict[str, str] = pre["digests"]
    campaign_id = entry["ids"]["campaign_id"]
    save_id = entry["ids"]["manual_save_id"]
    exp = entry["expected"]

    for view_key in ("resumed", "branched"):
        ra = out[view_key]["regional_arcs"]
        assert ra["active_arc"] == exp["active_arc"]
        if fixture_name == "regional_borders":
            assert ra["borders"]["slice"] == exp["borders_slice"]
            assert ra["borders"]["location_id"] == exp["borders_location"]
            assert any(s["status"] == "relayed" for s in ra["borders"]["signals"]) is exp["signal_relayed"]
        elif fixture_name == "regional_smoking_bay":
            assert ra["smoking_bay"]["slice"] == exp["smoking_bay_slice"]
            assert ra["smoking_bay"]["location_id"] == exp["location_id"]
            assert ra["smoking_bay"]["viz_total"] == exp["viz_total"]
            assert ra["smoking_bay"]["water_breathing_active"] is exp["water_breathing_active"]
        elif fixture_name == "regional_vasan":
            assert ra["vasan"]["slice"] == exp["vasan_slice"]
            assert ra["vasan"]["location_id"] == exp["location_id"]

    assert out["resumed"]["revision"] == exp["revision"]
    assert out["resumed"]["elapsed_rounds"] == exp["elapsed_rounds"]
    assert out["branched"]["id"] != campaign_id
    assert out["branched"]["party_id"] != entry["ids"]["party_id"]
    assert out["branched"]["stored_region_active_arc"] == exp["active_arc"]
    assert out["branched"]["stored_region_provenance"]["source"] == "manual_save_branch"
    assert out["branched"]["stored_region_provenance"]["source_owner_id"] == save_id
    assert out["branched"]["stored_region_provenance"]["source_sha256"] == digests["campaign_arcs.sqlite3"]

    # Originals stay intact: manual save DB and legacy sidecar DB both remain SHA-256 byte-identical.
    assert _sha256(bundle_dir / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]
    assert _sha256(bundle_dir / "campaign_arcs.sqlite3") == digests["campaign_arcs.sqlite3"]
    assert (
        _sqlite_row_payload(bundle_dir / "campaign_arcs.sqlite3", "arc_states", "owner_id", campaign_id)
        == pre["arc_campaign_payload"]
    )
    assert (
        _sqlite_row_payload(bundle_dir / "campaign_arcs.sqlite3", "arc_states", "owner_id", save_id)
        == pre["arc_save_payload"]
    )


# ---------------------------------------------------------------------------
# 5. Supported older-schema exploration save (Schema 12 -> 13) preserves bytes
# ---------------------------------------------------------------------------


def test_supported_older_schema12_exploration_save_branches_and_preserves_original_bytes(isolated_client):
    client, root = isolated_client
    digests = _copy_fixture_bundle("legacy_schema12_exploration", root)
    entry = MANIFEST["fixtures"]["legacy_schema12_exploration"]
    campaign_id = entry["ids"]["campaign_id"]
    save_id = entry["ids"]["manual_save_id"]

    # Confirm the fixture truly stores Schema-12 wire payloads on disk.
    raw_campaign = json.loads(_sqlite_row_payload(root / "campaigns.sqlite3", "campaigns", "id", campaign_id))
    assert raw_campaign["schema_version"] == 12
    assert "k1_factions" not in raw_campaign["snapshot"]["state"]
    assert "k3_travel" not in raw_campaign["snapshot"]["state"]

    raw_manual = json.loads(_sqlite_row_payload(root / "campaign_manual_saves.sqlite3", "saves", "id", save_id))
    assert raw_manual["version"] == 12
    assert raw_manual["origin"]["schema_version"] == 12
    assert raw_manual["events"] == []
    assert raw_manual["engine_fingerprint"] != manual.engine_fingerprint()

    # Read-only CampaignStore.get upgrades in memory without touching campaigns.sqlite3 bytes.
    migrated = CampaignStore(root).get(campaign_id)
    assert migrated.schema_version == CURRENT_SCHEMA == 15
    assert RECORD_V12_TO_V13 in migrated.migrations
    assert _sha256(root / "campaigns.sqlite3") == digests["campaigns.sqlite3"]

    # Loading the Schema-12 manual exploration save through HTTP creates a fresh Schema-13 branch
    # while leaving the manual save SQLite file 100% SHA-256 byte-identical.
    tab = Tab(client)
    resp = tab.post(f"/campaign-saves/{save_id}/load", {})
    assert resp.status_code == 200, resp.text
    branched = resp.json()
    assert branched["id"] != campaign_id
    assert branched["party_id"] != entry["ids"]["party_id"]
    assert branched["view"]["location"] == entry["expected"]["location"]
    assert branched["view"]["mode"] == entry["expected"]["mode"]
    assert branched["view"]["elapsed_rounds"] == entry["expected"]["elapsed_rounds"]

    branch_record = CampaignStore(root).get(branched["id"])
    assert branch_record.schema_version == CURRENT_SCHEMA == 15
    assert RECORD_V12_TO_V13 in branch_record.migrations
    assert branch_record.snapshot.state.quests["quest.bm.survey"] == entry["expected"]["quest_survey"]

    # Original manual save file is byte-identical; original Schema-12 autosave row is untouched.
    assert _sha256(root / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]
    assert (
        json.loads(_sqlite_row_payload(root / "campaigns.sqlite3", "campaigns", "id", campaign_id))[
            "schema_version"
        ]
        == 12
    )


# ---------------------------------------------------------------------------
# 6. Mismatched-fingerprint combat event save is refused & byte-identical
# ---------------------------------------------------------------------------


def test_mismatched_engine_fingerprint_combat_save_is_refused_and_preserved_byte_identical(isolated_client):
    client, root = isolated_client
    digests = _copy_fixture_bundle("mismatched_engine_combat", root)
    entry = MANIFEST["fixtures"]["mismatched_engine_combat"]
    save_id = entry["ids"]["manual_save_id"]

    # Confirm HTTP refusal + exact error contract + zero branches created.
    tab = Tab(client)
    resp = tab.post(f"/campaign-saves/{save_id}/load", {})
    assert resp.status_code == entry["expected"]["expected_http_status"]
    detail = resp.json()["detail"]
    assert entry["expected"]["expected_error_substring"] in detail
    assert "The original save was preserved." in detail
    assert CampaignStore(root).list_records() == []
    assert _sha256(root / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]

    # Also verify refusal and byte-identity in a fresh subprocess.
    code = """
import json, sys
from pathlib import Path
import campaign_api
import campaign_manual_saves as manual
from adventure.campaign_store import CampaignStore

root = Path(sys.argv[1])
save_id = sys.argv[2]
store = CampaignStore(root)
try:
    manual.load_branch(save_id, root, store, campaign_api.dispatch)
except ValueError as exc:
    print(json.dumps({'refused': True, 'error': str(exc), 'records': len(store.list_records())}))
else:
    print(json.dumps({'refused': False}))
"""
    proc = _run_subprocess(code, root, save_id)
    assert proc.returncode == 0, proc.stderr
    sub = json.loads(proc.stdout)
    assert sub["refused"] is True
    assert entry["expected"]["expected_error_substring"] in sub["error"]
    assert "The original save was preserved." in sub["error"]
    assert sub["records"] == 0
    assert _sha256(root / "campaign_manual_saves.sqlite3") == digests["campaign_manual_saves.sqlite3"]


# ---------------------------------------------------------------------------
# 7. Campaign safety regressions (P2, P4, P5) — promoted from pre-fix xfails
# ---------------------------------------------------------------------------


def test_p2_reproducer_arc_store_oserror_preserves_both_stores_and_live_view(isolated_client, monkeypatch):
    client, root = isolated_client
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
        party_name="P2 Repro Vanguard",
        seed=502,
        specs=specs,
        hp_by_class={"fighter": 48, "cleric": 38, "wizard": 38, "rogue": 38},
    )
    tab = Tab(client)
    resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
    assert resumed.status_code == 200, resumed.text
    entered = _send_regional_http(tab, "hub", "enter_borders", {"slice": "slice1"}).json()
    assert entered["revision"] == 1
    assert entered["view"]["elapsed_rounds"] == 0
    assert entered["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"
    assert not (root / "campaign_arcs.sqlite3").exists()

    def fail_write_region(self, connection, region, expected_revision):
        raise OSError("Injected CampaignStore._write_region failure during leg.bm.0913_to_0912")

    monkeypatch.setattr(CampaignStore, "_write_region", fail_write_region)
    failed = _send_regional_http(
        tab,
        "borders",
        "travel_regional",
        {"leg_id": "leg.bm.0913_to_0912"},
        expected_status=None,
    )
    assert failed.status_code == 503, failed.text
    monkeypatch.undo()

    # Reopen authoritative CampaignStore independently, inspect live view, and resume via a fresh owner.
    reopened_campaign, reopened_region = CampaignStore(root).get_with_region(session.instance_id)
    assert reopened_region is not None and reopened_region.borders is not None
    reopened_borders_location = reopened_region.borders.state.location
    live = current(tab)
    other_tab = Tab(client)
    independent_resume = other_tab.post(f"/campaigns/{session.instance_id}/resume", {})
    assert independent_resume.status_code == 200, independent_resume.text
    resumed_view = independent_resume.json()

    assert not (root / "campaign_arcs.sqlite3").exists()
    assert reopened_borders_location == "loc.bm.harbor"
    assert reopened_region.revision == 1
    assert reopened_campaign.revision == 1, (
        f"P2 split-store corruption: campaign committed revision {reopened_campaign.revision} "
        f"(elapsed={reopened_campaign.snapshot.state.elapsed_rounds}) while Borders stayed at "
        f"{reopened_borders_location}"
    )
    assert reopened_campaign.snapshot.state.elapsed_rounds == 0
    assert live["revision"] == 1
    assert live["view"]["elapsed_rounds"] == 0
    assert live["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"
    assert resumed_view["revision"] == 1
    assert resumed_view["view"]["elapsed_rounds"] == 0
    assert resumed_view["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"


def test_p4_reproducer_regional_combat_rejects_stale_campaign_revision(isolated_client):
    client, root = isolated_client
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
        party_name="P4 Repro Quartet",
        seed=504,
        specs=specs,
        hp_by_class={"fighter": 76, "sorcerer": 62, "cleric": 62, "rogue": 62},
    )
    tab = Tab(client)
    assert tab.post(f"/campaigns/{session.instance_id}/resume", {}).status_code == 200
    _send_regional_http(tab, "hub", "enter_smoking_bay", {"slice": "slice1"})
    _send_regional_http(tab, "smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"})
    _send_regional_http(tab, "smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True})
    _send_regional_http(tab, "smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"})
    started = _send_regional_http(
        tab,
        "smoking_bay",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmsb.0909_maelstrom"},
    ).json()

    assert started["revision"] == 5
    assert tab.revision == "6"
    assert started["combat"]["deployment_pending"] is True

    # Send stale campaign revision 4 (against current 5) with fresh, valid tab headers (If-Match: 6).
    stale_resp = tab.post(
        f"/campaigns/{session.instance_id}/combat",
        {"revision": 4, "action": {"type": "confirm_deployment"}},
    )
    after = current(tab)
    assert stale_resp.status_code == 409, (
        f"P4 stale regional combat mutation: expected HTTP 409 for stale campaign revision 4 "
        f"against 5 (tab rev 6), got HTTP {stale_resp.status_code} with "
        f"deployment_pending={after['combat']['deployment_pending']}"
    )
    assert after["combat"]["deployment_pending"] is True
    assert after["revision"] == 5
    assert tab.revision == "6"


def test_p5_reproducer_borders_slice_switch_preserves_sigrun_dispatch(isolated_client):
    client, root = isolated_client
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
        party_name="P5 Repro Vanguard",
        seed=505,
        specs=specs,
        hp_by_class={"fighter": 48, "cleric": 38, "wizard": 38, "rogue": 38},
    )
    tab = Tab(client)
    assert tab.post(f"/campaigns/{session.instance_id}/resume", {}).status_code == 200
    _send_regional_http(tab, "hub", "enter_borders", {"slice": "slice2"})
    _send_regional_http(tab, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    accepted_view = _send_regional_http(tab, "borders", "accept_sigrun_dispatch").json()

    region_before = CampaignStore(root).get_region(session.instance_id)
    assert region_before is not None and region_before.borders is not None
    assert region_before.borders.slice == "slice2"
    assert region_before.borders.state.sigrun_dispatch_accepted is True
    assert accepted_view["regional_arcs"]["borders"]["quests"]["quest.bmb2.sigrun_march"] == "active"

    # Request Slice 1 (may return 200 preserving Slice 2 or 400/409 rejecting downgrade after P5 fix),
    # then request Slice 2.
    s1_resp = _send_regional_http(tab, "hub", "enter_borders", {"slice": "slice1"}, expected_status=None)
    assert s1_resp.status_code in {200, 400, 409}, s1_resp.text
    s2_view = _send_regional_http(tab, "hub", "enter_borders", {"slice": "slice2"}).json()

    region_after = CampaignStore(root).get_region(session.instance_id)
    assert region_after is not None and region_after.borders is not None
    assert region_after.borders.slice == "slice2"
    assert region_after.borders.state.sigrun_dispatch_accepted is True, (
        f"P5 Borders progression loss: sigrun_dispatch_accepted flipped to "
        f"{region_after.borders.state.sigrun_dispatch_accepted!r} "
        f"(quest={s2_view['regional_arcs']['borders']['quests'].get('quest.bmb2.sigrun_march')!r})"
    )
    assert not (root / "campaign_arcs.sqlite3").exists()
    assert s2_view["regional_arcs"]["borders"]["quests"]["quest.bmb2.sigrun_march"] == "active"
    sigrun_clock = next(
        c for c in s2_view["regional_arcs"]["borders"]["clocks"] if c["clock_id"] == "clock.bm.0107.sigrun_march"
    )
    assert sigrun_clock["status"] == "active"


def test_cold_standalone_manual_record_event_replays_identically_in_fresh_subprocess(tmp_path: Path):
    """Cold standalone Python process (without importing `main` or projecting first) must record exact event identities and replay cleanly."""
    root = tmp_path / "cold_standalone"
    _copy_fixture_bundle("exploration", root)
    cid = MANIFEST["fixtures"]["exploration"]["ids"]["campaign_id"]

    # Subprocess 1: cold process resumes exploration WITHOUT importing `main` or calling `project()` first,
    # calls `manual.record_event` for the confirmed attack, and writes a named deployment save.
    record_code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession

assert 'main' not in sys.modules, 'cold standalone test must start without main imported'
root = Path(sys.argv[1])
cid = sys.argv[2]
store = CampaignStore(root)
ir, catalog, bindings, _ = campaign_packages.package()
session = PlayerCampaignSession.resume(
    store, cid, ir, catalog=catalog, bindings=bindings,
    districts=campaign_packages.readable_districts(),
)
action_id = next(
    a.id for a in ir.actions
    if a.location == session.state.location and a.label.text_id == 'bm.choice.attack'
)
assert 'main' not in sys.modules, 'cold standalone test must not have imported main'
req = m.IntentRequest(
    revision=session.state.revision,
    intent=m.Execute(type='execute', action=action_id, confirmed=True),
)
manual.record_event(session, req, campaign_api.dispatch)
saved = manual.write(
    session,
    manual.SaveRequest(name='Cold Standalone Deployment', revision=session.state.revision),
    root,
)
stored = manual.ManualStore(root).get(saved.id)
print(json.dumps({
    'save_id': saved.id,
    'identity_count': len(stored.events[0].identities),
    'event_count': len(stored.events),
}))
"""
    rec_proc = _run_subprocess(record_code, root, cid)
    assert rec_proc.returncode == 0, rec_proc.stderr
    rec_info = json.loads(rec_proc.stdout)
    assert rec_info["event_count"] == 1
    assert rec_info["identity_count"] == 1, f"Expected 1 strict identity, got {rec_info}"

    # Subprocess 2: fresh cold process loads the branch with exact strict identity verification!
    load_code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
import campaign_api
import campaign_manual_saves as manual

root = Path(sys.argv[1])
save_id = sys.argv[2]
store = CampaignStore(root)
session, view = manual.load_branch(save_id, root, store, campaign_api.dispatch)
print(json.dumps({
    'mode': view.view.mode,
    'deployment_pending': bool(view.combat and view.combat.deployment_pending),
    'revision': view.revision,
}))
"""
    load_proc = _run_subprocess(load_code, root, rec_info["save_id"])
    assert load_proc.returncode == 0, load_proc.stderr
    loaded = json.loads(load_proc.stdout)
    assert loaded["mode"] == "combat"
    assert loaded["deployment_pending"] is True
