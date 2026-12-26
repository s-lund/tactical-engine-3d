"""Verify frozen combat-rules mid-fight replay fixtures match COMBAT_RULES_VERSION (B6).

Guardrail wired into `scripts/verify.py`:
1. Verifies SHA-256 byte integrity of every `combat_rules_v*` fixture directory.
2. Requires a frozen fixture bundle matching `COMBAT_RULES_VERSION` and replays
   every case (district manual saves, district live checkpoints, pending
   exploration check, regional live checkpoint) against isolated temp copies.
   If a combat/replay rule changed without bumping `COMBAT_RULES_VERSION`, the
   mechanical digest fails closed here.
3. Verifies every older `combat_rules_v<K>` bundle (K < COMBAT_RULES_VERSION)
   refuses replay cleanly on default load while preserving SQLite bytes.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "engine-backend"
FIXTURES_PARENT = BACKEND / "tests" / "fixtures"

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _copy_case_files(bundle_dir: Path, case_name: str, manifest: dict, dst: Path) -> dict[str, str]:
    dst.mkdir(parents=True, exist_ok=True)
    prefix = f"{case_name}/"
    digests: dict[str, str] = {}
    for rel, meta in manifest["files"].items():
        if not rel.startswith(prefix):
            continue
        src = bundle_dir / rel
        if not src.is_file():
            raise ValueError(f"Missing fixture file: {src}")
        actual = _sha256(src)
        if src.stat().st_size != meta["bytes"] or actual != meta["sha256"]:
            raise ValueError(f"Fixture file tampered or altered: {rel}")
        out = dst / Path(rel).name
        shutil.copy2(src, out)
        digests[out.name] = actual
    return digests


def check_combat_rules_fixtures(fixtures_parent: Path = FIXTURES_PARENT) -> tuple[bool, list[str]]:
    from adventure.campaign_store import CampaignStore
    import campaign_api
    import campaign_api_models as m
    import campaign_live_checkpoint as live_cp
    import campaign_manual_saves as manual
    from campaign_player import project
    from combat_rules_version import COMBAT_RULES_VERSION, combat_rules_fingerprint
    from storage_records import RecordUnavailable

    messages: list[str] = []
    bundle_dirs = sorted(fixtures_parent.glob("combat_rules_v*"))
    current_dir = fixtures_parent / f"combat_rules_v{COMBAT_RULES_VERSION}"
    if not current_dir.is_dir() or not (current_dir / "manifest.json").is_file():
        return False, [
            f"Missing frozen replay fixture bundle for COMBAT_RULES_VERSION={COMBAT_RULES_VERSION}: "
            f"{current_dir}. Record one with "
            "uv run --project engine-backend --locked python "
            "engine-backend/tests/fixtures/record_combat_rules_fixtures.py"
        ]

    expected_fp = combat_rules_fingerprint(COMBAT_RULES_VERSION)
    with tempfile.TemporaryDirectory(prefix="check-combat-rules-") as scratch_raw:
        scratch = Path(scratch_raw)
        for bundle_dir in bundle_dirs:
            manifest_path = bundle_dir / "manifest.json"
            if not manifest_path.is_file():
                continue
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            bundle_ver = manifest["rules_version"]
            bundle_fp = manifest["engine_fingerprint"]
            if bundle_fp != combat_rules_fingerprint(bundle_ver):
                return False, [f"{bundle_dir.name}: manifest engine_fingerprint disagrees with rules_version={bundle_ver}"]

            is_current = bundle_ver == COMBAT_RULES_VERSION and bundle_fp == expected_fp
            for case_name, case in manifest["cases"].items():
                work_dir = scratch / f"{bundle_dir.name}_{case_name}"
                digests = _copy_case_files(bundle_dir, case_name, manifest, work_dir)
                store = CampaignStore(work_dir)
                exp = case["expected"]

                if is_current:
                    if "manual_save_id" in case:
                        session, view = manual.load_branch(
                            case["manual_save_id"],
                            work_dir,
                            store,
                            campaign_api.dispatch,
                        )
                        if case["kind"] == "district_combat_movement":
                            pb = view.combat.playback
                            if pb is None or pb.kind != exp["playback_kind"] or pb.id != exp["playback_id"]:
                                return False, [f"{bundle_dir.name}/{case_name}: playback mismatch after manual load"]
                            campaign_api.dispatch(
                                session,
                                m.CombatRequest(
                                    revision=view.revision,
                                    action={"type": "settle_move"},
                                    playback_id=pb.id,
                                    playback_epoch=view.combat.playback_epoch,
                                ),
                            )
                            settled = project(session)
                            hero = next(u for u in settled.combat.units if u.id == exp["active_unit_id"])
                            if hero.position.model_dump() != exp["settled_position"]:
                                return False, [f"{bundle_dir.name}/{case_name}: settled hero position drifted"]
                        elif case["kind"] == "pending_exploration_check":
                            chk = view.view.pending_check
                            if chk is None or chk.kind != exp["pending_check_kind"]:
                                return False, [f"{bundle_dir.name}/{case_name}: pending check mismatch"]
                            campaign_api.dispatch(
                                session,
                                m.IntentRequest(
                                    revision=view.revision,
                                    intent=m.Check(type="decide_check", decision=chk.id, option="skip"),
                                ),
                            )
                            if project(session).view.pending_check is not None:
                                return False, [f"{bundle_dir.name}/{case_name}: pending check failed to resolve"]
                        else:
                            if view.view.mode != exp["mode"]:
                                return False, [f"{bundle_dir.name}/{case_name}: mode mismatch"]
                            if view.combat is None or view.combat.deployment_pending != exp["deployment_pending"]:
                                return False, [f"{bundle_dir.name}/{case_name}: deployment state mismatch"]
                        if _sha256(work_dir / "campaign_manual_saves.sqlite3") != digests["campaign_manual_saves.sqlite3"]:
                            return False, [f"{bundle_dir.name}/{case_name}: manual save DB mutated on load"]

                    if "live_checkpoint_id" in case:
                        live_dir = scratch / f"{bundle_dir.name}_{case_name}_live"
                        live_digests = _copy_case_files(bundle_dir, case_name, manifest, live_dir)
                        live_store = CampaignStore(live_dir)
                        restored = live_cp.restore_live_checkpoint(
                            live_store,
                            case["campaign_id"],
                            revision=case["live_revision"],
                            checkpoint_id=case["live_checkpoint_id"],
                            dispatch=campaign_api.dispatch,
                        )
                        restored_view = project(restored)
                        if restored_view.combat is None:
                            return False, [f"{bundle_dir.name}/{case_name}: live checkpoint produced no combat arena"]
                        if "deployment_pending" in exp and restored_view.combat.deployment_pending != exp["deployment_pending"]:
                            return False, [f"{bundle_dir.name}/{case_name}: live checkpoint deployment mismatch"]
                        if _sha256(live_dir / "campaigns.sqlite3") != live_digests["campaigns.sqlite3"]:
                            return False, [f"{bundle_dir.name}/{case_name}: campaigns.sqlite3 mutated on live restore"]
                else:
                    # Older rules version bundles MUST fail closed on default load while preserving bytes.
                    if "manual_save_id" in case:
                        try:
                            manual.load_branch(
                                case["manual_save_id"],
                                work_dir,
                                store,
                                campaign_api.dispatch,
                            )
                        except ValueError as exc:
                            if "engine version" not in str(exc):
                                return False, [f"{bundle_dir.name}/{case_name}: unexpected refusal error: {exc}"]
                        else:
                            return False, [f"{bundle_dir.name}/{case_name}: older-version manual save unexpectedly loaded"]
                        if _sha256(work_dir / "campaign_manual_saves.sqlite3") != digests["campaign_manual_saves.sqlite3"]:
                            return False, [f"{bundle_dir.name}/{case_name}: manual save DB mutated on refusal"]
                    if "live_checkpoint_id" in case:
                        try:
                            live_cp.restore_live_checkpoint(
                                store,
                                case["campaign_id"],
                                revision=case["live_revision"],
                                checkpoint_id=case["live_checkpoint_id"],
                                dispatch=campaign_api.dispatch,
                            )
                        except RecordUnavailable:
                            pass
                        else:
                            return False, [f"{bundle_dir.name}/{case_name}: older-version live checkpoint unexpectedly loaded"]
                        if _sha256(work_dir / "campaigns.sqlite3") != digests["campaigns.sqlite3"]:
                            return False, [f"{bundle_dir.name}/{case_name}: campaigns.sqlite3 mutated on refusal"]

            messages.append(
                f"PASS: {bundle_dir.name} ({len(manifest['cases'])} cases; "
                + ("verified replay" if is_current else "verified older-version refusal")
                + ")"
            )
    return True, messages


def main() -> int:
    ok, lines = check_combat_rules_fixtures()
    for line in lines:
        print(line, flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
