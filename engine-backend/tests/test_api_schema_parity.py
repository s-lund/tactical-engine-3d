"""Parity, determinism, drift-check, and backend-isolation tests for generated API types."""
from __future__ import annotations

from copy import deepcopy
import importlib.util
from pathlib import Path
import re
import subprocess
import sys
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

import campaign_api_models as cam
import main
import models

ROOT = Path(__file__).resolve().parents[2]
GENERATOR_PATH = ROOT / "scripts" / "export_api_types.py"
GENERATED_TS_PATH = ROOT / "map-visualizer" / "lib" / "generated-api.ts"


def _load_generator():
    spec = importlib.util.spec_from_file_location("export_api_types_under_test", GENERATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _extract_interface_body(ts_source: str, name: str) -> str:
    match = re.search(rf"export interface {re.escape(name)} \{{(.*?)\n\}}", ts_source, re.S)
    assert match is not None, f"Missing interface {name} in generated-api.ts"
    return match.group(1)


def _extract_type_rhs(ts_source: str, name: str) -> str:
    match = re.search(rf"^export type {re.escape(name)} = ([^;]+);$", ts_source, re.M)
    assert match is not None, f"Missing type alias {name} in generated-api.ts"
    return match.group(1)


def test_generated_api_types_byte_stable_and_matches_checked_in_file():
    gen = _load_generator()
    first = gen.generate_typescript()
    second = gen.generate_typescript()
    assert first == second, "Repeated generation must be byte-identical"
    assert "\r" not in first, "Generated TypeScript must use LF line endings only"
    assert first.endswith("\n")

    raw_bytes = GENERATED_TS_PATH.read_bytes()
    assert b"\r\n" not in raw_bytes, "Checked-in generated-api.ts must use LF line endings"
    ok, message = gen.check_generated_file(GENERATED_TS_PATH, first)
    assert ok, message


def test_generated_api_types_no_explicit_any_or_empty_interface():
    ts = GENERATED_TS_PATH.read_text(encoding="utf-8")
    assert re.search(r"\bany\b", ts) is None, "Generated wire types must use unknown, never any"
    assert re.search(r"export interface \w+ \{\s*\}", ts) is None, "No empty TS interfaces allowed"


def test_generated_api_covers_all_required_wire_families():
    spec = main.app.openapi()
    ts = GENERATED_TS_PATH.read_text(encoding="utf-8")

    expected_declarations = (
        # Regional actions & views
        "RegionalArcIntent",
        "RegionalArcsView",
        "BordersArcView",
        "LegacyArcView",
        "RavenArcView",
        "VasanArcView",
        "SmokingBayArcView",
        "ArcOptionView",
        "ArcLaunchIntentSpec",
        "ArcLaunchIntent",
        "ArcEntryCommand",
        "ArcStartCombatParams",
        "ArcActionButton",
        "ArcCombatBanner",
        "ArcFactionRow",
        "ArcKnowledgeRow",
        "ArcWitnessReportRow",
        "ArcClockRow",
        "ArcSignalRow",
        "ArcLargeForceRow",
        "ArcCampStatus",
        "ArcShutterRow",
        "ArcScrollRow",
        "BordersStartRequest",
        "BordersActionRequest",
        "BordersStateResponse",
        "LegacyStartRequest",
        "LegacyActionRequest",
        "LegacyStateResponse",
        # Campaign envelopes & revisions
        "CampaignView",
        "CampaignSummary",
        "IntentRequest",
        "CombatRequest",
        "CreateRequest",
        "ResumeRequest",
        "SaveRequest",
        "Summary",
        "QuietMovementView",
        "PendingObjectRoundView",
        "PendingQuietCastView",
        "View",
        "MapView",
        "SceneView",
        "Service",
        "RestView",
        "Equipment",
        "PartyHero",
        # Errors
        "HTTPValidationError",
        "ValidationError",
        "ErrorResponse",
        "ArcAdapterErrorDetail",
        # Playback envelopes
        "MovePlayback",
        "CombatPlayback",
        "ProjectileSpec",
        "ImpactSpec",
        "CombatTargetResult",
        # Tactical wire models
        "GameState",
        "Unit",
        "ActionRequest",
        "CombatLogEntry",
        "AttackableUnit",
        "CombatActionView",
        "MoveInfoView",
        "WorldView",
        "SiteMapView",
        "PendingDecisionView",
        "DeathSaveCallout",
        "AcceptDefeatOffer",
        "ReachableRouteView",
        "FlightMoveTarget",
        "FlightMoveView",
        "AreaEffect",
    )
    for name in expected_declarations:
        pattern = rf"^export (?:interface|type) {re.escape(name)}\b"
        assert re.search(pattern, ts, re.M), f"Missing exported declaration: {name}"

    # Verify convenience aliases for disambiguated types.
    for alias in (
        "CampaignChoice",
        "CampaignManualSave",
        "DistrictChoice",
        "DistrictQuestView",
        "WorldQuestView",
    ):
        assert re.search(rf"^export type {re.escape(alias)} = ", ts, re.M), f"Missing alias: {alias}"

    # Verify every FastAPI route path is present in ApiRoutes.
    routes_body = _extract_interface_body(ts, "ApiRoutes")
    for route_path in sorted(spec["paths"].keys()):
        assert f'"{route_path}":' in routes_body, f"Route missing from ApiRoutes: {route_path}"


def test_discriminated_unions_match_backend_schemas():
    spec = main.app.openapi()
    schemas = spec["components"]["schemas"]
    ts = GENERATED_TS_PATH.read_text(encoding="utf-8")

    # GameAction discriminated on `type`
    action_schema = schemas["ActionRequest"]["properties"]["action"]
    assert action_schema["discriminator"]["propertyName"] == "type"
    expected_actions = sorted(
        ref["$ref"].rsplit("/", 1)[-1] for ref in action_schema["oneOf"]
    )
    game_action_rhs = _extract_type_rhs(ts, "GameAction")
    assert game_action_rhs.split(" | ") == expected_actions

    # Playback discriminated on `kind`
    playback_union = next(
        item for item in schemas["GameState"]["properties"]["playback"]["anyOf"] if "oneOf" in item
    )
    assert playback_union["discriminator"]["propertyName"] == "kind"
    assert _extract_type_rhs(ts, "Playback") == "CombatPlayback | MovePlayback"

    # CampaignIntent discriminated on `type`
    intent_schema = schemas["IntentRequest"]["properties"]["intent"]
    assert intent_schema["discriminator"]["propertyName"] == "type"
    expected_intents = sorted(
        dict.fromkeys(ref["$ref"].rsplit("/", 1)[-1] for ref in intent_schema["oneOf"])
    )
    campaign_intent_rhs = _extract_type_rhs(ts, "CampaignIntent")
    assert campaign_intent_rhs.split(" | ") == expected_intents

    # Quiet movement & object-round discriminated unions
    assert _extract_type_rhs(ts, "QuietMoveTarget") == "QuietFlightTarget | QuietGroundTarget"
    assert _extract_type_rhs(ts, "ObjectAttackIntent") == "HeldWeapon | ObjectSpell | UnarmedStrike"
    quiet_actions = sorted(
        ref["$ref"].rsplit("/", 1)[-1]
        for ref in schemas["QuietMoveContinue"]["properties"]["action"]["oneOf"]
    )
    assert _extract_type_rhs(ts, "QuietMoveAction").split(" | ") == quiet_actions

    # Every member of all 6 discriminated unions must emit its discriminator tag as REQUIRED
    # (never optional `type?:` / `kind?:`), matching Pydantic v2 runtime union validation.
    union_member_tags = [
        ("GameAction", expected_actions, "type"),
        ("Playback", ["CombatPlayback", "MovePlayback"], "kind"),
        ("CampaignIntent", expected_intents, "type"),
        ("QuietMoveTarget", ["QuietFlightTarget", "QuietGroundTarget"], "kind"),
        ("QuietMoveAction", quiet_actions, "type"),
        ("ObjectAttackIntent", ["HeldWeapon", "ObjectSpell", "UnarmedStrike"], "kind"),
    ]
    for union_name, members, tag in union_member_tags:
        for member in members:
            body = _extract_interface_body(ts, member)
            assert re.search(rf"^  {re.escape(tag)}: ", body, re.M), (
                f"{union_name} member {member} must emit required discriminator `{tag}:`"
            )
            assert re.search(rf"^  {re.escape(tag)}\?: ", body, re.M) is None, (
                f"{union_name} member {member} must not emit optional `{tag}?:`"
            )

    # Standalone launch-intent schemas must also require `type: "regional_arc"`.
    for launch_schema in ("ArcLaunchIntent", "ArcLaunchIntentSpec"):
        body = _extract_interface_body(ts, launch_schema)
        assert '  type: "regional_arc";' in body, f"{launch_schema}.type must be required"


def test_pydantic_rejects_missing_discriminator_tags_and_strict_tsc_narrows_unions(tmp_path: Path):
    import shutil
    from pydantic import ValidationError

    # Runtime Pydantic v2 rejects missing discriminator tags despite Literal defaults.
    for model_cls, payload in (
        (models.ActionRequest, {"action": {"unit_id": "u1"}}),
        (
            models.GameState,
            {
                "width": 5,
                "height": 5,
                "units": [],
                "playback": {"id": 1, "unit_id": "u1", "path": [], "facings": []},
            },
        ),
    ):
        with_error = False
        try:
            model_cls.model_validate(payload)
        except ValidationError as exc:
            with_error = any(err["type"] == "union_tag_not_found" for err in exc.errors())
        assert with_error, f"{model_cls.__name__} must reject missing union discriminator tag"

    # Strict TypeScript must narrow every discriminated union cleanly (including assignability
    # of ArcLaunchIntent / ArcLaunchIntentSpec to RegionalArcIntent and exhaustive switches).
    node = shutil.which("node")
    tsc_js = ROOT / "map-visualizer" / "node_modules" / "typescript" / "lib" / "tsc.js"
    assert node is not None and tsc_js.is_file(), "node + map-visualizer TypeScript required"

    probe_ts = tmp_path / "narrowing-probe.ts"
    probe_ts.write_text(
        f"""import type {{
  ArcLaunchIntent,
  ArcLaunchIntentSpec,
  CampaignIntent,
  GameAction,
  ObjectAttackIntent,
  Playback,
  QuietMoveAction,
  QuietMoveTarget,
  RegionalArcIntent,
}} from {str(GENERATED_TS_PATH.with_suffix('')).replace(chr(92), '/')!r};

function assertNever(x: never): never {{
  throw new Error(String(x));
}}

export function checkPlayback(pb: Playback): number {{
  if (pb.kind === "move") {{
    return pb.path.length;
  }}
  return pb.damage;
}}

export function checkPlaybackSwitch(pb: Playback): string {{
  switch (pb.kind) {{
    case "move":
      return pb.unit_id;
    case "combat":
      return pb.attacker_id;
    default:
      return assertNever(pb);
  }}
}}

export function checkQuietTarget(target: QuietMoveTarget): number {{
  if (target.kind === "flight") {{
    return target.height_feet;
  }}
  return target.support_feet;
}}

export function checkQuietAction(action: QuietMoveAction): string {{
  switch (action.type) {{
    case "cancel_move":
      return String(action.stop.x);
    case "decide":
      return action.option_id;
    case "flight_cancel":
      return String(action.stop.height_feet);
    case "settle_combat":
    case "settle_move":
      return action.type;
    default:
      return assertNever(action);
  }}
}}

export function checkGameAction(action: GameAction): string {{
  if (action.type === "move") return action.unit_id;
  if (action.type === "flight_move") return String(action.target.height_feet);
  if (action.type === "cast") return action.ability_id;
  return action.type;
}}

export function checkCampaignIntent(intent: CampaignIntent): string {{
  if (intent.type === "regional_arc") return intent.method;
  if (intent.type === "travel") return intent.route;
  return intent.type;
}}

export function checkObjectAttack(op: ObjectAttackIntent): string {{
  switch (op.kind) {{
    case "held_weapon":
      return op.attack_id ?? "held";
    case "spell":
      return op.ability_id;
    case "unarmed":
      return "unarmed";
    default:
      return assertNever(op);
  }}
}}

export function launchAssignable(a: ArcLaunchIntent, b: ArcLaunchIntentSpec): RegionalArcIntent[] {{
  return [a, b];
}}
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [
            node,
            str(tsc_js),
            "--noEmit",
            "--strict",
            "--skipLibCheck",
            "--moduleResolution",
            "node",
            "--target",
            "ES2020",
            "--module",
            "CommonJS",
            str(probe_ts),
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"Strict TS narrowing probe failed:\n{proc.stdout}\n{proc.stderr}"


def test_required_vs_nullable_and_revision_fields():
    ts = GENERATED_TS_PATH.read_text(encoding="utf-8")

    campaign_view = _extract_interface_body(ts, "CampaignView")
    assert "  revision: number;" in campaign_view
    assert "  state_revision: number;" in campaign_view
    assert "  session_instance: string | null;" in campaign_view
    assert "  combat: GameState | null;" in campaign_view
    assert "  notice?: string | null;" in campaign_view
    assert "  regional_arcs?: RegionalArcsView | null;" in campaign_view
    assert "  can_recover: boolean;" in campaign_view

    intent_req = _extract_interface_body(ts, "IntentRequest")
    assert "  revision: number;" in intent_req
    assert "  intent: " in intent_req

    combat_req = _extract_interface_body(ts, "CombatRequest")
    assert "  revision: number;" in combat_req
    assert "  playback_id?: number | null;" in combat_req
    assert "  playback_epoch?: string | null;" in combat_req

    create_req = _extract_interface_body(ts, "CreateRequest")
    assert "  party_id: string;" in create_req
    assert "  party_revision: number;" in create_req

    unit_body = _extract_interface_body(ts, "Unit")
    assert "  id: string;" in unit_body
    assert "  kind: " in unit_body
    assert "  controller: " in unit_body
    assert "  position: Vec3;" in unit_body
    assert "  hp?: number;" in unit_body
    assert "  cover_degree?: " in unit_body and "| null;" in unit_body

    error_body = _extract_interface_body(ts, "ArcAdapterErrorDetail")
    assert "  code: string;" in error_body
    assert "  message: string;" in error_body
    assert "  http_status: 400 | 404 | 409 | 422;" in error_body
    assert "  arc?: " in error_body and "| null;" in error_body

    # Round-revision & movement-revision envelopes
    assert "  round_revision: number;" in _extract_interface_body(ts, "ObjectRoundContinue")
    assert "  round_revision: number;" in _extract_interface_body(ts, "QuietCastContinue")
    assert "  movement_revision: number;" in _extract_interface_body(ts, "QuietMoveContinue")


def test_real_request_and_response_examples_validate_against_exported_keys():
    ts = GENERATED_TS_PATH.read_text(encoding="utf-8")

    intent_req = cam.IntentRequest.model_validate(
        {
            "revision": 7,
            "intent": {
                "type": "regional_arc",
                "arc": "borders",
                "method": "enter_borders",
                "params": {"slice": "slice1"},
            },
        }
    )
    assert set(intent_req.model_dump().keys()) <= {"revision", "intent"}
    assert "  revision: number;" in _extract_interface_body(ts, "IntentRequest")

    move_playback = models.MovePlayback(
        id=3,
        unit_id="u1",
        path=[models.Vec2(x=1, y=2), models.Vec2(x=2, y=2)],
        facings=["E", "E"],
    )
    move_body = _extract_interface_body(ts, "MovePlayback")
    for key in move_playback.model_dump().keys():
        assert re.search(rf"^\s+{re.escape(key)}\??:", move_body, re.M), f"Missing MovePlayback.{key}"

    combat_playback = models.CombatPlayback(
        id=4,
        attacker_id="u1",
        defender_id="g1",
        attacker_facing="E",
        defender_facing="W",
        outcome="hit",
        damage=6,
    )
    combat_body = _extract_interface_body(ts, "CombatPlayback")
    for key in combat_playback.model_dump().keys():
        assert re.search(rf"^\s+{re.escape(key)}\??:", combat_body, re.M), f"Missing CombatPlayback.{key}"

    error_detail = cam.ArcAdapterErrorDetail(
        code="stale_revision",
        message="Conflict",
        http_status=409,
        arc="borders",
        method="enter_borders",
    )
    err_body = _extract_interface_body(ts, "ArcAdapterErrorDetail")
    for key in error_detail.model_dump().keys():
        assert re.search(rf"^\s+{re.escape(key)}\??:", err_body, re.M), f"Missing ArcAdapterErrorDetail.{key}"


def test_intentional_schema_change_fails_drift_check(tmp_path: Path):
    gen = _load_generator()
    base_spec = gen.build_openapi_document()
    base_ts = gen.render_typescript(base_spec)

    # Baseline passes.
    target = tmp_path / "generated-api.ts"
    target.write_bytes(base_ts.encode("utf-8"))
    ok, _ = gen.check_generated_file(target, base_ts)
    assert ok

    # Intentional field addition fails drift check.
    mutated = deepcopy(base_spec)
    mutated["components"]["schemas"]["CampaignView"]["properties"]["synthetic_drift_field"] = {
        "type": "string"
    }
    mutated_ts = gen.render_typescript(mutated)
    ok_mut, msg_mut = gen.check_generated_file(target, mutated_ts)
    assert not ok_mut
    assert "synthetic_drift_field" in msg_mut

    # Changing a field from nullable to non-nullable fails drift check.
    mutated_null = deepcopy(base_spec)
    mutated_null["components"]["schemas"]["CampaignView"]["properties"]["notice"] = {"type": "string"}
    ok_null, msg_null = gen.check_generated_file(target, gen.render_typescript(mutated_null))
    assert not ok_null
    assert "notice" in msg_null

    # Intentional route change via a separate synthetic FastAPI app fails drift check.
    class SamplePayload(BaseModel):
        kind: Literal["alpha"] = "alpha"
        value: int

    app_a = FastAPI(title="Demo", version="1.0.0")

    @app_a.get("/items", response_model=SamplePayload)
    def get_items_a():
        return SamplePayload(value=1)

    app_b = FastAPI(title="Demo", version="1.0.0")

    @app_b.get("/items", response_model=SamplePayload)
    def get_items_b(include_deleted: bool = False):
        return SamplePayload(value=2 if include_deleted else 1)

    ts_a = gen.generate_typescript(app=app_a, extra_models=(), literal_aliases={})
    ts_b = gen.generate_typescript(app=app_b, extra_models=(), literal_aliases={})
    synth_file = tmp_path / "synth.ts"
    synth_file.write_bytes(ts_a.encode("utf-8"))
    ok_synth, msg_synth = gen.check_generated_file(synth_file, ts_b)
    assert not ok_synth
    assert "include_deleted" in msg_synth

    # CRLF drift fails even when semantic text matches.
    crlf_file = tmp_path / "crlf.ts"
    crlf_file.write_bytes(base_ts.replace("\n", "\r\n").encode("utf-8"))
    ok_crlf, msg_crlf = gen.check_generated_file(crlf_file, base_ts)
    assert not ok_crlf
    assert "CRLF" in msg_crlf

    # Missing file fails drift check.
    ok_missing, msg_missing = gen.check_generated_file(tmp_path / "missing.ts", base_ts)
    assert not ok_missing
    assert "Missing generated file" in msg_missing


def test_export_cli_check_passes_and_detects_drift(tmp_path: Path):
    ok_proc = subprocess.run(
        [sys.executable, str(GENERATOR_PATH), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert ok_proc.returncode == 0, ok_proc.stdout + ok_proc.stderr

    drifted = tmp_path / "drifted.ts"
    drifted.write_text("// stale\n", encoding="utf-8")
    fail_proc = subprocess.run(
        [sys.executable, str(GENERATOR_PATH), "--check", "--output", str(drifted)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert fail_proc.returncode == 1
    assert "drifted" in fail_proc.stdout.lower()


def test_backend_startup_requires_zero_frontend_imports_or_running_client():
    backend_dir = ROOT / "engine-backend"
    frontend_dir = (ROOT / "map-visualizer").resolve()
    script = (
        "import sys\n"
        f"sys.path.insert(0, {str(backend_dir)!r})\n"
        "import main\n"
        "spec = main.app.openapi()\n"
        "assert len(spec.get('paths', {})) > 0\n"
        "bad = []\n"
        f"fe = {str(frontend_dir)!r}.lower()\n"
        "for name, mod in list(sys.modules.items()):\n"
        "    path = getattr(mod, '__file__', None)\n"
        "    if path and str(path).lower().startswith(fe):\n"
        "        bad.append((name, path))\n"
        "assert not bad, f'Backend imported frontend modules: {bad}'\n"
        "print('OK', len(spec['paths']), len(spec['components']['schemas']))\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=backend_dir,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip().startswith("OK ")
