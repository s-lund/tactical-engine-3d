"""Regression tests for Stage 3 static, asset decode, freeze, and batched QA harness."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def _load_script(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha256_lf(text: str) -> str:
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def test_in_process_freeze_checker_validates_files_releases_and_rejects_drift(tmp_path):
    verify = _load_script("stage3_verify", "scripts/verify.py")

    (tmp_path / "a.txt").write_text("alpha\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("beta\n", encoding="utf-8")
    (tmp_path / "oracle.txt").write_text("secret\n", encoding="utf-8")

    freeze = tmp_path / "freeze.json"
    freeze.write_text(
        json.dumps(
            {
                "files": [
                    {"path": "a.txt", "sha256_lf": _sha256_lf("alpha\n")},
                    {"path": "b.txt", "sha256_lf": _sha256_lf("beta\n")},
                ],
                "withheld_oracle": {"path": "oracle.txt", "sha256_lf": _sha256_lf("secret\n")},
            }
        ),
        encoding="utf-8",
    )

    cache: dict[Path, str] = {}
    rows = verify.verify_freeze_file(freeze, root=tmp_path, digest_cache=cache)
    assert len(rows) == 2
    assert len(cache) == 3

    # Drift in a frozen file is rejected (with a fresh cache).
    (tmp_path / "a.txt").write_text("changed\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Frozen input changed: a.txt"):
        verify.verify_freeze_file(freeze, root=tmp_path)

    # A recorded release covering a.txt allows a.txt to change while still checking b.txt.
    release1 = tmp_path / "r1-release.json"
    release1.write_text(
        json.dumps(
            {
                "freeze": "freeze.json",
                "released": [{"path": "a.txt", "sha256_lf": _sha256_lf("alpha\n")}],
            }
        ),
        encoding="utf-8",
    )
    assert verify.verify_freeze_release(release1, root=tmp_path) == ["a.txt"]

    # A superseding release that drops an earlier released path is rejected.
    bad_r2 = tmp_path / "r2-release.json"
    bad_r2.write_text(
        json.dumps(
            {
                "freeze": "freeze.json",
                "supersedes": "r1-release.json",
                "released": [{"path": "b.txt", "sha256_lf": _sha256_lf("beta\n")}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="supersedes"):
        verify.verify_freeze_release(bad_r2, root=tmp_path)

    # Drift in an unreleased file still fails release verification.
    (tmp_path / "b.txt").write_text("drifted\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Frozen input changed: b.txt"):
        verify.verify_freeze_release(release1, root=tmp_path)


def test_eslint_cache_location_keys_on_config_and_lockfile(tmp_path):
    verify = _load_script("stage3_verify_eslint", "scripts/verify.py")

    fe = tmp_path / "map-visualizer"
    modules = fe / "node_modules"
    (modules / "eslint").mkdir(parents=True)
    cfg = fe / "eslint.config.mjs"
    lock = fe / "package-lock.json"
    pkg = modules / "eslint/package.json"
    cfg.write_text("export default [];\n", encoding="utf-8")
    lock.write_text('{"lockfileVersion": 3}\n', encoding="utf-8")
    pkg.write_text('{"version": "9.39.5"}\n', encoding="utf-8")

    p1 = verify.eslint_cache_location(fe, modules)
    p2 = verify.eslint_cache_location(fe, modules)
    assert p1 == p2
    assert p1.parent == modules / ".cache"

    cfg.write_text("export default [{ rules: {} }];\n", encoding="utf-8")
    p3 = verify.eslint_cache_location(fe, modules)
    assert p3 != p1


def test_qa_parse_cases_validates_smoke_named_duplicates_and_unknowns():
    qa = _load_script("stage3_qa", "scripts/qa.py")
    valid = {"move-and-settle", "initiative-ties", "c1-sorcerer"}

    assert qa.parse_cases(["smoke,move-and-settle", "c1-sorcerer"], valid) == [
        "smoke",
        "move-and-settle",
        "c1-sorcerer",
    ]
    with pytest.raises(ValueError, match="Unknown QA case"):
        qa.parse_cases(["smoke,not-a-case"], valid)
    with pytest.raises(ValueError, match="Duplicate QA case"):
        qa.parse_cases(["move-and-settle,move-and-settle"], valid)
    with pytest.raises(ValueError, match="at least one"):
        qa.parse_cases([", "], valid)


def test_qa_backend_batch_prepare_enforces_token_and_isolates_storage_and_sessions(tmp_path, monkeypatch):
    monkeypatch.setenv("ENGINE_DATA_DIR", str(tmp_path / "root-data"))
    monkeypatch.setenv("TACTICAL_QA_TOKEN", "expected-token-123")
    monkeypatch.setenv("TACTICAL_QA_ORIGIN", "http://127.0.0.1:3099")
    monkeypatch.setenv("TACTICAL_QA_CASE", "")

    import main as engine_main

    # Isolate global FastAPI middleware/routes so this test is shard-order-independent
    # even when an earlier TestClient(main.app) built middleware_stack in the same worker.
    monkeypatch.setattr(engine_main.app, "middleware_stack", None)
    monkeypatch.setattr(engine_main.app, "user_middleware", list(engine_main.app.user_middleware))
    monkeypatch.setattr(engine_main.app.router, "routes", list(engine_main.app.router.routes))

    qa_backend = _load_script("stage3_qa_backend", "scripts/qa_backend.py")
    from fastapi import HTTPException
    from persist import get_store
    from session_runtime import Runtime

    # Wrong token is refused.
    with pytest.raises(HTTPException) as exc:
        qa_backend.batch_prepare(
            qa_backend._BatchPrepareRequest(case="move-and-settle", data_subdir="case-01-move"),
            x_qa_token="wrong",
        )
    assert exc.value.status_code == 403

    # Unknown case is refused.
    with pytest.raises(HTTPException) as exc:
        qa_backend.batch_prepare(
            qa_backend._BatchPrepareRequest(case="does-not-exist", data_subdir="case-01-bad"),
            x_qa_token="expected-token-123",
        )
    assert exc.value.status_code == 404

    # Path traversal in data_subdir is refused.
    with pytest.raises(HTTPException) as exc:
        qa_backend.batch_prepare(
            qa_backend._BatchPrepareRequest(case="", data_subdir="../escape"),
            x_qa_token="expected-token-123",
        )
    assert exc.value.status_code == 400

    # Valid prepare isolates ENGINE_DATA_DIR, resets store, clears sessions, and sets case.
    qa_backend._session_middleware.sessions["stale-tab"] = Runtime()
    first = qa_backend.batch_prepare(
        qa_backend._BatchPrepareRequest(case="move-and-settle", data_subdir="case-01-move-and-settle"),
        x_qa_token="expected-token-123",
    )
    assert first["ok"] is True
    assert os.environ["TACTICAL_QA_CASE"] == "move-and-settle"
    assert Path(first["data_dir"]).is_dir()
    assert get_store().root == Path(first["data_dir"])
    assert qa_backend._session_middleware.sessions == {}

    second = qa_backend.batch_prepare(
        qa_backend._BatchPrepareRequest(case="", data_subdir="case-02-smoke"),
        x_qa_token="expected-token-123",
    )
    assert second["ok"] is True
    assert os.environ["TACTICAL_QA_CASE"] == ""
    assert Path(second["data_dir"]) != Path(first["data_dir"])
    assert get_store().root == Path(second["data_dir"])


def test_decode_assets_concurrent_explicit_paths_handles_valid_and_broken_images(tmp_path):
    source = next((ROOT / "assets").rglob("*.png"))
    good = tmp_path / "good.png"
    good.write_bytes(source.read_bytes())
    bad = tmp_path / "bad.png"
    bad.write_bytes(source.read_bytes()[:32])

    ok = subprocess.run(
        ["node", str(ROOT / "scripts/decode_assets.cjs"), str(good)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert ok.returncode == 0
    assert "1/1 passed" in ok.stdout

    fail = subprocess.run(
        ["node", str(ROOT / "scripts/decode_assets.cjs"), str(good), str(bad)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert fail.returncode == 1
    assert "1/2 passed" in fail.stdout
    assert "bad.png" in fail.stderr


def test_verify_workflow_yaml_splits_static_and_browser_and_aggregates_all_three():
    workflow = yaml.safe_load((ROOT / ".github/workflows/verify.yml").read_text(encoding="utf-8"))
    jobs = workflow["jobs"]
    assert {"backend", "static", "browser", "verify"}.issubset(jobs.keys())
    assert set(jobs["verify"]["needs"]) == {"backend", "static", "browser"}
    # Backend shard jobs share the checked-in versioned weights file and upload per-shard timings.
    backend_steps = jobs["backend"]["steps"]
    backend_runs = "\n".join(step.get("run", "") for step in backend_steps)
    assert "--backend-shard" in backend_runs
    assert "--timings-weights scripts/backend_test_timings.json" in backend_runs
    assert "--timings-out" in backend_runs
    upload_steps = [s for s in backend_steps if str(s.get("uses", "")).startswith("actions/upload-artifact@")]
    assert upload_steps, "backend shard job must upload per-shard timing JSON artifacts"
    assert any(s.get("if") == "always()" for s in upload_steps)
    # Static job must not download Chromium.
    static_runs = "\n".join(step.get("run", "") for step in jobs["static"]["steps"])
    assert "playwright install" not in static_runs
    assert "--scope text,contracts,freezes,assets,catalogs,frontend" in static_runs
    # Browser job uses batched C1 and verify --scope browser.
    browser_runs = "\n".join(step.get("run", "") for step in jobs["browser"]["steps"])
    assert "scripts/verify.py --scope browser" in browser_runs
    assert "--cases c1-sorcerer,c1-paladin,c1-ranger" in browser_runs
    # Aggregate gate strictly propagates failure from all three jobs.
    assert jobs["verify"].get("if") in ("always()", "${{ always() }}")
    verify_runs = "\n".join(step.get("run", "") for step in jobs["verify"]["steps"])
    assert 'test "$BACKEND_RESULT" = success' in verify_runs
    assert 'test "$STATIC_RESULT" = success' in verify_runs
    assert 'test "$BROWSER_RESULT" = success' in verify_runs


def _write_synthetic_backend(base: Path, test_files: dict[str, str]) -> Path:
    backend = base / "backend"
    tests_dir = backend / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)
    (backend / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n", encoding="utf-8")
    for rel, content in test_files.items():
        target = backend / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return backend


def test_verify_timing_cli_is_opt_in_and_preserves_defaults(tmp_path):
    verify = _load_script("t1_verify_cli", "scripts/verify.py")
    timings = _load_script("t1_timings_cli", "scripts/test_timings.py")
    parser = verify.build_parser()

    default_plan = verify.resolve_plan(parser.parse_args([]))
    assert default_plan["timings"] is None

    opt_in = verify.resolve_plan(
        parser.parse_args(["--scope", "backend", "--timings", "--timings-dir", str(tmp_path / "runs")])
    )
    assert opt_in["timings"] is not None
    assert opt_in["timings"]["timings_dir"] == str((tmp_path / "runs").resolve())
    assert opt_in["timings"]["output_path"] is None

    out_path = tmp_path / "custom" / "merged.json"
    with_out = verify.resolve_plan(
        parser.parse_args(
            [
                "--scope",
                "backend",
                "--timings-out",
                str(out_path),
                "--timings-run-id",
                "run-alpha",
            ]
        )
    )
    assert with_out["timings"]["output_path"] == str(out_path.resolve())
    assert with_out["timings"]["run_id"] == "run-alpha"

    with pytest.raises(ValueError, match="--without-backend"):
        verify.resolve_plan(parser.parse_args(["--without-backend", "--timings"]))
    with pytest.raises(ValueError, match="--without-backend"):
        verify.resolve_plan(parser.parse_args(["--without-backend", "--timings-out", str(out_path)]))

    # Default run layouts under the same base dir never collide across parallel invocations.
    layout_a = timings.create_run_layout(tmp_path / "runs")
    layout_b = timings.create_run_layout(tmp_path / "runs")
    assert layout_a.run_id != layout_b.run_id
    assert layout_a.run_dir != layout_b.run_dir
    assert layout_a.workers_dir != layout_b.workers_dir


def test_timing_recorder_captures_phases_all_statuses_and_collection_overhead(tmp_path):
    timings = _load_script("t1_timings_statuses", "scripts/test_timings.py")
    backend = _write_synthetic_backend(
        tmp_path,
        {
            "tests/test_statuses.py": (
                "import time\n"
                "import pytest\n\n"
                "@pytest.fixture\n"
                "def timed_fixture():\n"
                "    time.sleep(0.015)\n"
                "    yield\n"
                "    time.sleep(0.015)\n\n"
                "def test_pass(timed_fixture):\n"
                "    time.sleep(0.015)\n"
                "    assert True\n\n"
                "def test_fail():\n"
                "    assert False\n\n"
                "@pytest.mark.skip(reason='intentional skip')\n"
                "def test_skip():\n"
                "    pass\n\n"
                "@pytest.mark.xfail(reason='expected fail')\n"
                "def test_xfail():\n"
                "    assert False\n\n"
                "@pytest.mark.xfail(reason='non-strict xpass', strict=False)\n"
                "def test_xpass_nonstrict():\n"
                "    assert True\n\n"
                "@pytest.mark.xfail(reason='strict xpass', strict=True)\n"
                "def test_xpass_strict():\n"
                "    assert True\n\n"
                "@pytest.fixture\n"
                "def bad_setup():\n"
                "    raise RuntimeError('setup boom')\n\n"
                "def test_setup_err(bad_setup):\n"
                "    pass\n\n"
                "@pytest.fixture\n"
                "def bad_teardown():\n"
                "    yield\n"
                "    raise RuntimeError('teardown boom')\n\n"
                "def test_teardown_err(bad_teardown):\n"
                "    pass\n\n"
                "@pytest.mark.parametrize('label', ['a::b'])\n"
                "def test_param(label):\n"
                "    assert label == 'a::b'\n"
            )
        },
    )

    worker_out = tmp_path / "out" / "worker-01.json"
    journal_out = tmp_path / "out" / "worker-01.events.jsonl"
    config_path = tmp_path / "out" / "worker-01.config.json"
    timings.write_json_atomic(
        config_path,
        {
            "worker_id": "worker-1",
            "worker_index": 1,
            "worker_total": 1,
            "assigned_files": ["tests/test_statuses.py"],
            "output_path": str(worker_out),
            "journal_path": str(journal_out),
            "pytest_args": [
                "-q",
                "-o",
                f"cache_dir={tmp_path / 'pytest_cache'}",
                f"--basetemp={tmp_path / 'basetemp'}",
                "tests/test_statuses.py",
            ],
        },
    )

    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/test_timings.py"),
            "run-worker",
            "--config",
            str(config_path),
        ],
        cwd=backend,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 1
    assert worker_out.is_file()
    assert not journal_out.exists()  # cleaned up after complete write

    payload = json.loads(worker_out.read_text(encoding="utf-8"))
    assert payload["schema_version"] == timings.TIMING_SCHEMA_VERSION
    assert payload["format"] == timings.TIMING_FORMAT
    assert payload["complete"] is True
    assert payload["exit_code"] == 1
    assert payload["collection_seconds"] > 0.0
    assert payload["wall_seconds"] > 0.0
    assert payload["pytest_seconds"] > 0.0

    by_name = {row["nodeid"].split("::", 1)[1]: row for row in payload["tests"]}
    assert by_name["test_pass"]["status"] == "passed"
    assert by_name["test_pass"]["setup"] >= 0.01
    assert by_name["test_pass"]["call"] >= 0.01
    assert by_name["test_pass"]["teardown"] >= 0.01
    assert by_name["test_pass"]["total"] == pytest.approx(
        by_name["test_pass"]["setup"] + by_name["test_pass"]["call"] + by_name["test_pass"]["teardown"],
        abs=1e-5,
    )
    assert by_name["test_fail"]["status"] == "failed"
    assert by_name["test_skip"]["status"] == "skipped"
    assert by_name["test_xfail"]["status"] == "xfailed"
    assert by_name["test_xpass_nonstrict"]["status"] == "xpassed"
    assert by_name["test_xpass_strict"]["status"] == "failed"
    assert by_name["test_setup_err"]["status"] == "error"
    assert by_name["test_teardown_err"]["status"] == "error"
    assert by_name["test_param[a::b]"]["status"] == "passed"
    assert by_name["test_param[a::b]"]["file"] == "tests/test_statuses.py"


def test_parallel_backend_pytest_timing_single_vs_multi_worker_parity_and_failed_worker_detail(tmp_path):
    verify = _load_script("t1_verify_parity", "scripts/verify.py")
    timings = _load_script("t1_timings_parity", "scripts/test_timings.py")
    backend = _write_synthetic_backend(
        tmp_path,
        {
            "tests/test_alpha.py": (
                "import time\n"
                "def test_alpha_fast():\n"
                "    assert 1 + 1 == 2\n"
                "def test_alpha_slow():\n"
                "    time.sleep(0.02)\n"
                "    assert True\n"
            ),
            "tests/test_beta.py": (
                "import pytest\n"
                "def test_beta_ok():\n"
                "    assert 'b'.upper() == 'B'\n"
                "@pytest.mark.skip(reason='skip beta')\n"
                "def test_beta_skip():\n"
                "    pass\n"
            ),
            "tests/test_gamma.py": (
                "import pytest\n"
                "@pytest.mark.parametrize('n', [1, 2, 3])\n"
                "def test_gamma_param(n):\n"
                "    assert n > 0\n"
            ),
            "tests/test_delta.py": (
                "import os\n"
                "import time\n"
                "def test_delta_slow_before_fail():\n"
                "    time.sleep(0.025)\n"
                "    assert True\n"
                "def test_delta_optional_fail():\n"
                "    if os.environ.get('T1_FORCE_FAIL') == '1':\n"
                "        assert False, 'forced failure'\n"
            ),
        },
    )
    target_files = (
        "tests/test_alpha.py",
        "tests/test_beta.py",
        "tests/test_gamma.py",
        "tests/test_delta.py",
    )
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    base_env = {**os.environ, **verify.verification_environment(scratch)}
    base_env.pop("T1_FORCE_FAIL", None)

    # Untimed baseline parity
    assert verify.run_parallel_backend_pytest(target_files, workers=1, scratch=scratch, base_env=base_env, backend_dir=backend) is True
    assert verify.run_parallel_backend_pytest(target_files, workers=3, scratch=scratch, base_env=base_env, backend_dir=backend) is True

    # Timed 1-worker vs 3-worker parity
    layout_1 = timings.create_run_layout(tmp_path / "timings", run_id="parity-w1")
    layout_3 = timings.create_run_layout(tmp_path / "timings", run_id="parity-w3")
    assert verify.run_parallel_backend_pytest(
        target_files,
        workers=1,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        timing_layout=layout_1,
        root=ROOT,
    ) is True
    assert verify.run_parallel_backend_pytest(
        target_files,
        workers=3,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        timing_layout=layout_3,
        root=ROOT,
    ) is True

    rep_1 = timings.load_timing_report(layout_1.output_path)
    rep_3 = timings.load_timing_report(layout_3.output_path)
    assert timings.extract_selected_nodeids(rep_1) == timings.extract_selected_nodeids(rep_3)
    assert len(timings.extract_selected_nodeids(rep_1)) == 9
    assert sorted(rep_1["files"].keys()) == sorted(rep_3["files"].keys())
    assert rep_1["summary"]["status_counts"] == rep_3["summary"]["status_counts"]
    assert rep_1["summary"]["status_counts"]["passed"] == 8
    assert rep_1["summary"]["status_counts"]["skipped"] == 1
    assert rep_1["completeness"]["complete"] is True
    assert rep_3["completeness"]["complete"] is True
    assert len(rep_3["workers"]) == 3

    # Failing worker still preserves slow-test detail across both passing and failing workers.
    fail_env = {**base_env, "T1_FORCE_FAIL": "1"}
    layout_fail_1 = timings.create_run_layout(tmp_path / "timings", run_id="fail-w1")
    layout_fail_3 = timings.create_run_layout(tmp_path / "timings", run_id="fail-w3")
    assert verify.run_parallel_backend_pytest(
        target_files,
        workers=1,
        scratch=scratch,
        base_env=fail_env,
        backend_dir=backend,
        timing_layout=layout_fail_1,
        root=ROOT,
    ) is False
    assert verify.run_parallel_backend_pytest(
        target_files,
        workers=3,
        scratch=scratch,
        base_env=fail_env,
        backend_dir=backend,
        timing_layout=layout_fail_3,
        root=ROOT,
    ) is False

    rep_f1 = timings.load_timing_report(layout_fail_1.output_path)
    rep_f3 = timings.load_timing_report(layout_fail_3.output_path)
    assert timings.extract_selected_nodeids(rep_f1) == timings.extract_selected_nodeids(rep_f3)
    assert rep_f3["summary"]["status_counts"]["failed"] == 1
    assert rep_f3["summary"]["status_counts"]["passed"] == 7
    assert len(rep_f3["completeness"]["failed_workers"]) == 1
    assert rep_f3["completeness"]["complete"] is True
    slow_ids = [row["nodeid"] for row in rep_f3["slowest_tests"]]
    assert "tests/test_delta.py::test_delta_slow_before_fail" in slow_ids


@pytest.mark.parametrize("timed", [False, True])
def test_parallel_workers_never_share_a_pytest_cache(tmp_path, timed):
    """A shared cache's temporary folder can vanish under another worker's collection."""
    verify = _load_script("t1_verify_cache", "scripts/verify.py")
    timings = _load_script("t1_timings_cache", "scripts/test_timings.py")
    names = ("tests/test_a.py", "tests/test_b.py")
    backend = _write_synthetic_backend(tmp_path, {name: "def test_ok():\n    assert True\n" for name in names})
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    ok = verify.run_parallel_backend_pytest(
        names, workers=2, scratch=scratch,
        base_env={**os.environ, **verify.verification_environment(scratch)},
        backend_dir=backend, root=ROOT,
        timing_layout=timings.create_run_layout(tmp_path / "timings", run_id="cache-run") if timed else None,
    )
    assert ok is True
    assert {path.name for path in (scratch / "pytest-cache").iterdir()} == {"worker-01", "worker-02"}
    assert not (backend / ".pytest_cache").exists()


def test_timing_merge_recovers_crashed_worker_journal_and_flags_missing_and_malformed(tmp_path):
    verify = _load_script("t1_verify_crash", "scripts/verify.py")
    timings = _load_script("t1_timings_crash", "scripts/test_timings.py")
    backend = _write_synthetic_backend(
        tmp_path,
        {
            "tests/test_crasher.py": (
                "import os\n"
                "import time\n"
                "def test_01_slow_before_crash():\n"
                "    time.sleep(0.03)\n"
                "    assert True\n"
                "def test_02_hard_crash():\n"
                "    os._exit(99)\n"
                "def test_03_never_runs():\n"
                "    assert True\n"
            ),
            "tests/test_survivor.py": (
                "def test_survivor_ok():\n"
                "    assert True\n"
            ),
        },
    )
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    base_env = {**os.environ, **verify.verification_environment(scratch)}
    layout = timings.create_run_layout(tmp_path / "timings", run_id="crash-run")

    ok = verify.run_parallel_backend_pytest(
        ("tests/test_crasher.py", "tests/test_survivor.py"),
        workers=2,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        timing_layout=layout,
        root=ROOT,
    )
    assert ok is False
    merged = timings.load_timing_report(layout.output_path)
    assert merged["completeness"]["complete"] is False
    assert len(merged["completeness"]["partial_workers"]) == 1
    assert len(merged["completeness"]["failed_workers"]) == 1
    assert merged["completeness"]["warnings"]

    crashed_worker = next(w for w in merged["workers"] if w["report_status"] == "partial")
    assert crashed_worker["report_source"] == "journal_recovery"
    assert crashed_worker["in_progress_nodeid"] == "tests/test_crasher.py::test_02_hard_crash"
    assert "tests/test_crasher.py::test_02_hard_crash" in crashed_worker["missing_nodeids"]
    assert "tests/test_crasher.py::test_03_never_runs" in crashed_worker["missing_nodeids"]

    # Slow completed test before the hard crash is preserved in merged tests & slowest_tests.
    recorded_ids = {t["nodeid"] for t in merged["tests"]}
    assert "tests/test_crasher.py::test_01_slow_before_crash" in recorded_ids
    assert "tests/test_survivor.py::test_survivor_ok" in recorded_ids
    assert merged["files"]["tests/test_crasher.py"]["complete"] is False
    assert merged["files"]["tests/test_survivor.py"]["complete"] is True

    summary_text = timings.format_timing_summary(merged, output_path=layout.output_path)
    assert "WARNING: INCOMPLETE TIMING REPORT" in summary_text
    assert "test_01_slow_before_crash" in summary_text
    assert "[PARTIAL]" in summary_text

    # Direct merge visibility for missing and malformed worker JSONs without journals.
    corrupt_json = tmp_path / "corrupt.json"
    corrupt_json.write_text("{truncated", encoding="utf-8")
    merged_missing = timings.merge_worker_reports(
        [
            {
                "worker_id": "worker-1",
                "worker_index": 1,
                "worker_total": 2,
                "report_path": tmp_path / "does-not-exist.json",
                "assigned_files": ["tests/test_a.py"],
                "parent_wall_seconds": 0.5,
                "parent_exit_code": 1,
            },
            {
                "worker_id": "worker-2",
                "worker_index": 2,
                "worker_total": 2,
                "report_path": corrupt_json,
                "assigned_files": ["tests/test_b.py"],
                "parent_wall_seconds": 0.4,
                "parent_exit_code": 1,
            },
        ],
        run_id="missing-malformed",
        include_git=False,
    )
    assert merged_missing["completeness"]["complete"] is False
    assert merged_missing["completeness"]["missing_workers"] == ["worker-1", "worker-2"]
    assert len(merged_missing["completeness"]["malformed_reports"]) == 1
    assert any("Missing timing report for worker-1" in w for w in merged_missing["completeness"]["warnings"])
    assert any("Malformed timing report for worker-2" in w for w in merged_missing["completeness"]["warnings"])


def test_backend_shard_timings_and_ci_shard_merge_detects_missing_and_malformed(tmp_path, monkeypatch):
    verify = _load_script("t1_verify_shard", "scripts/verify.py")
    timings = _load_script("t1_timings_shard", "scripts/test_timings.py")
    backend = _write_synthetic_backend(
        tmp_path,
        {
            "tests/test_s1.py": "def test_s1_a(): assert True\ndef test_s1_b(): assert True\n",
            "tests/test_s2.py": "def test_s2_a(): assert True\n",
            "tests/test_s3.py": "def test_s3_a(): assert True\ndef test_s3_b(): assert True\n",
            "tests/test_s4.py": "def test_s4_a(): assert True\n",
        },
    )
    monkeypatch.setattr(verify, "BACKEND", backend)

    shard1_out = tmp_path / "ci" / "shard-1.json"
    shard2_out = tmp_path / "ci" / "shard-2.json"
    layout1 = timings.create_run_layout(tmp_path / "ci-runs", run_id="ci-s1", output_path=shard1_out, mode="shard", shard=(1, 2))
    layout2 = timings.create_run_layout(tmp_path / "ci-runs", run_id="ci-s2", output_path=shard2_out, mode="shard", shard=(2, 2))

    assert verify.run_backend_shard(1, 2, timing_layout=layout1) == 0
    assert verify.run_backend_shard(2, 2, timing_layout=layout2) == 0

    rep1 = timings.load_timing_report(shard1_out)
    rep2 = timings.load_timing_report(shard2_out)
    assert rep1["kind"] == "shard" and rep2["kind"] == "shard"
    assert all(row["shard"] == 1 for row in rep1["tests"])
    assert all(row["shard"] == 2 for row in rep2["tests"])
    assert set(rep1["files"].keys()).isdisjoint(set(rep2["files"].keys()))

    merged = timings.merge_report_files([shard1_out, shard2_out], expected_workers=2, mode="shard", include_git=False)
    assert merged["completeness"]["complete"] is True
    assert merged["summary"]["recorded_test_count"] == 6
    assert set(merged["files"].keys()) == {
        "tests/test_s1.py",
        "tests/test_s2.py",
        "tests/test_s3.py",
        "tests/test_s4.py",
    }

    # Missing shard 2 is flagged visibly.
    missing_merged = timings.merge_report_files([shard1_out], expected_workers=2, mode="shard", include_git=False)
    assert missing_merged["completeness"]["complete"] is False
    assert missing_merged["completeness"]["missing_workers"] == ["shard-2-of-2"]

    # Corrupt shard file is recorded in malformed_reports while preserving valid shard 1 data.
    bad_shard = tmp_path / "ci" / "shard-bad.json"
    bad_shard.write_text('{"schema_version": 999}', encoding="utf-8")
    corrupt_merged = timings.merge_report_files([shard1_out, bad_shard], expected_workers=2, mode="shard", include_git=False)
    assert corrupt_merged["completeness"]["complete"] is False
    assert len(corrupt_merged["completeness"]["malformed_reports"]) == 1
    assert corrupt_merged["completeness"]["missing_workers"] == ["shard-2-of-2"]
    assert corrupt_merged["summary"]["recorded_test_count"] == rep1["summary"]["recorded_test_count"]


def test_timing_fallback_weights_handle_observed_partial_unmeasured_stale_and_malformed(tmp_path):
    timings = _load_script("t1_timings_weights", "scripts/test_timings.py")
    sample_report = {
        "schema_version": 1,
        "format": timings.TIMING_FORMAT,
        "kind": "merged",
        "files": {
            "tests/test_fast.py": {"complete": True, "total_seconds": 0.4, "test_count": 4},
            "tests/test_mid.py": {"complete": True, "total_seconds": 2.0, "test_count": 4},
            "tests/test_slow.py": {"complete": True, "total_seconds": 10.0, "test_count": 10},
            "tests/test_partial.py": {"complete": False, "total_seconds": 0.2, "test_count": 1},
            "tests/test_stale_deleted.py": {"complete": True, "total_seconds": 99.0, "test_count": 1},
        },
        "tests": [],
    }
    requested = [
        "tests/test_slow.py",
        "tests/test_fast.py",
        "tests/test_partial.py",
        "tests/test_brand_new.py",
    ]
    weights_fwd, details = timings.resolve_file_weights(requested, sample_report)
    weights_rev, _ = timings.resolve_file_weights(list(reversed(requested)), sample_report)
    assert weights_fwd == weights_rev
    assert set(weights_fwd.keys()) == set(requested)
    assert "tests/test_stale_deleted.py" not in weights_fwd
    assert weights_fwd["tests/test_fast.py"] == 400 and details["tests/test_fast.py"]["source"] == "observed"
    assert weights_fwd["tests/test_slow.py"] == 10000 and details["tests/test_slow.py"]["source"] == "observed"
    # Partial file with 0.2s observed is floored at the report median (2.0s -> 2000ms).
    assert details["tests/test_partial.py"]["source"] == "observed_partial_floored"
    assert weights_fwd["tests/test_partial.py"] >= 2000
    # Unmeasured file without item counts gets the deterministic report median.
    assert details["tests/test_brand_new.py"]["source"] == "fallback_report_median"
    assert weights_fwd["tests/test_brand_new.py"] >= 2000

    # With item & subprocess counts (CI shard mode), unmeasured files scale deterministically.
    weights_ci, details_ci = timings.resolve_file_weights(
        ["tests/test_brand_new.py"],
        None,
        item_counts={"tests/test_brand_new.py": 4},
        subprocess_counts={"tests/test_brand_new.py": 2},
    )
    assert details_ci["tests/test_brand_new.py"]["source"] == "fallback_item_rate"
    assert weights_ci["tests/test_brand_new.py"] == int(round((4 * 0.25 + 2 * 1.5) * 1000))

    # No report and no item counts -> deterministic DEFAULT_UNMEASURED_FILE_SECONDS.
    weights_empty, details_empty = timings.resolve_file_weights(["tests/test_brand_new.py"], None)
    assert details_empty["tests/test_brand_new.py"]["source"] == "fallback_default"
    assert weights_empty["tests/test_brand_new.py"] == int(round(timings.DEFAULT_UNMEASURED_FILE_SECONDS * 1000))

    # Safe loader degrades cleanly on missing or invalid JSON / unsupported schema_version.
    rep_none, warn_none = timings.load_timing_report_safe(None)
    assert rep_none is None and warn_none is None

    rep_miss, warn_miss = timings.load_timing_report_safe(tmp_path / "missing.json")
    assert rep_miss is None and warn_miss is not None

    bad_ver = tmp_path / "bad_ver.json"
    bad_ver.write_text(json.dumps({"schema_version": 2, "format": timings.TIMING_FORMAT}), encoding="utf-8")
    rep_bad, warn_bad = timings.load_timing_report_safe(bad_ver)
    assert rep_bad is None and "schema_version" in (warn_bad or "")


def test_timing_handles_zero_collected_worker_collection_errors_and_cli_merge_summary(tmp_path):
    verify = _load_script("t1_verify_edge", "scripts/verify.py")
    timings = _load_script("t1_timings_edge", "scripts/test_timings.py")
    backend = _write_synthetic_backend(
        tmp_path,
        {
            "tests/test_match.py": "def test_keep_me():\n    assert True\n",
            "tests/test_other.py": "def test_filtered_out():\n    assert True\n",
            "tests/test_broken_syntax.py": "def test_broken(:\n    pass\n",
        },
    )
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    base_env = {**os.environ, **verify.verification_environment(scratch)}

    # One worker matches 0 tests under -k (exit code 5) while the other passes -> complete & PASS.
    layout_k = timings.create_run_layout(tmp_path / "timings", run_id="k-filter")
    ok_k = verify.run_parallel_backend_pytest(
        ("tests/test_match.py", "tests/test_other.py"),
        keyword_expr="keep_me",
        workers=2,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        timing_layout=layout_k,
        root=ROOT,
    )
    assert ok_k is True
    rep_k = timings.load_timing_report(layout_k.output_path)
    assert rep_k["completeness"]["complete"] is True
    assert rep_k["completeness"]["failed_workers"] == []
    assert rep_k["summary"]["recorded_test_count"] == 1
    assert sorted(w["exit_code"] for w in rep_k["workers"]) == [0, 5]

    # Collection error in one worker fails the run, flags partial completeness, and preserves passing worker data.
    layout_err = timings.create_run_layout(tmp_path / "timings", run_id="collect-err")
    ok_err = verify.run_parallel_backend_pytest(
        ("tests/test_match.py", "tests/test_broken_syntax.py"),
        workers=2,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        timing_layout=layout_err,
        root=ROOT,
    )
    assert ok_err is False
    rep_err = timings.load_timing_report(layout_err.output_path)
    assert rep_err["completeness"]["complete"] is False
    assert rep_err["summary"]["collection_error_count"] >= 1
    assert rep_err["summary"]["recorded_test_count"] == 1
    assert len(rep_err["completeness"]["partial_workers"]) == 1

    # CLI merge (--strict-complete) and summary subcommands work end-to-end.
    merged_out = tmp_path / "cli-merged.json"
    merge_ok = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/test_timings.py"),
            "merge",
            str(layout_k.output_path),
            "--expected-workers",
            "2",
            "--mode",
            "local",
            "--output",
            str(merged_out),
            "--strict-complete",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert merge_ok.returncode == 0
    assert merged_out.is_file()

    merge_strict_fail = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/test_timings.py"),
            "merge",
            str(layout_k.output_path),
            "--expected-workers",
            "3",
            "--mode",
            "local",
            "--output",
            str(tmp_path / "cli-merged-incomplete.json"),
            "--strict-complete",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert merge_strict_fail.returncode == 1
    assert "WARNING: INCOMPLETE TIMING REPORT" in merge_strict_fail.stdout

    summary_proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/test_timings.py"), "summary", str(merged_out)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert summary_proc.returncode == 0
    assert "Backend test timing summary" in summary_proc.stdout
    assert "tests/test_match.py::test_keep_me" in summary_proc.stdout


def test_export_weights_cli_merges_medians_supports_base_prunes_missing_and_sorts_keys(tmp_path):
    timings = _load_script("t5_timings_export", "scripts/test_timings.py")

    fake_backend = tmp_path / "backend"
    (fake_backend / "tests").mkdir(parents=True)
    for name in ("test_a.py", "test_b.py", "test_c.py"):
        (fake_backend / "tests" / name).write_text("def test_ok(): assert True\n", encoding="utf-8")

    rep1 = tmp_path / "rep1.json"
    rep2 = tmp_path / "rep2.json"
    rep3 = tmp_path / "rep3.json"
    base_weights = tmp_path / "base.json"

    def _mk_report(files_dict, run_id):
        return {
            "schema_version": 1,
            "format": timings.TIMING_FORMAT,
            "kind": "merged",
            "run_id": run_id,
            "completeness": {"complete": True},
            "files": files_dict,
            "tests": [],
        }

    timings.write_json_atomic(
        base_weights,
        {
            "schema_version": 1,
            "format": timings.TIMING_FORMAT,
            "kind": "weights",
            "files": {
                "tests/test_c.py": {"complete": True, "test_count": 4, "total_seconds": 3.5, "source": "baseline_doc"},
                "tests/test_deleted.py": {"complete": True, "test_count": 2, "total_seconds": 9.0, "source": "measured_report"},
            },
        },
        sort_keys=True,
    )
    timings.write_json_atomic(
        rep1,
        _mk_report(
            {
                "tests/test_b.py": {"complete": True, "test_count": 5, "total_seconds": 10.0},
                "tests/test_a.py": {"complete": True, "test_count": 2, "total_seconds": 1.0},
            },
            "r1",
        ),
    )
    timings.write_json_atomic(
        rep2,
        _mk_report(
            {
                "tests/test_b.py": {"complete": True, "test_count": 5, "total_seconds": 12.0},
                "tests/test_a.py": {"complete": False, "test_count": 1, "total_seconds": 0.2},
            },
            "r2",
        ),
    )
    timings.write_json_atomic(
        rep3,
        _mk_report(
            {
                "tests/test_b.py": {"complete": True, "test_count": 6, "total_seconds": 20.0},
            },
            "r3",
        ),
    )

    out_path = tmp_path / "exported_weights.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/test_timings.py"),
            "export-weights",
            str(rep1),
            str(rep2),
            str(rep3),
            "--base",
            str(base_weights),
            "--prune-missing-under",
            str(fake_backend),
            "--generated-at",
            "2026-12-14T00:00:00+00:00",
            "--notes",
            "unit test export",
            "--output",
            str(out_path),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    raw_text = out_path.read_text(encoding="utf-8")
    loaded = timings.load_timing_report(out_path)
    assert loaded["kind"] == "weights"
    assert loaded["schema_version"] == 1
    assert raw_text == json.dumps(loaded, indent=2, sort_keys=True) + "\n"
    assert sorted(loaded["files"].keys()) == ["tests/test_a.py", "tests/test_b.py", "tests/test_c.py"]
    assert "tests/test_deleted.py" not in loaded["files"]
    # Median of [10.0, 12.0, 20.0] == 12.0 with latest test_count == 6
    assert loaded["files"]["tests/test_b.py"]["total_seconds"] == pytest.approx(12.0)
    assert loaded["files"]["tests/test_b.py"]["test_count"] == 6
    assert loaded["files"]["tests/test_b.py"]["samples"] == 3
    # Complete observation in rep1 wins over partial in rep2
    assert loaded["files"]["tests/test_a.py"]["complete"] is True
    assert loaded["files"]["tests/test_a.py"]["total_seconds"] == pytest.approx(1.0)
    # Unmeasured file from --base is preserved
    assert loaded["files"]["tests/test_c.py"]["total_seconds"] == pytest.approx(3.5)

    # `summary` CLI supports kind='weights' cleanly.
    sum_proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/test_timings.py"), "summary", str(out_path)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert sum_proc.returncode == 0
    assert "Backend test timing weights summary" in sum_proc.stdout
    assert "tests/test_b.py" in sum_proc.stdout


def test_backend_file_filter_exact_nodeid_parity_skips_unassigned_imports_and_reports_idle_summary(tmp_path, capsys):
    verify = _load_script("t5_verify_filter", "scripts/verify.py")
    timings = _load_script("t5_timings_filter", "scripts/test_timings.py")

    # Create 11 runnable test files (> FILE_FILTER_THRESHOLD=8) plus 1 unassigned poison file
    # that raises at import time so any accidental import by pytest fails immediately.
    synthetic_files = {
        "tests/test_never_imported.py": "raise RuntimeError('unassigned test file must not be imported')\n",
    }
    selected_11 = []
    for idx in range(11):
        rel = f"tests/test_mod_{idx:02d}.py"
        selected_11.append(rel)
        if idx % 3 == 0:
            synthetic_files[rel] = (
                "import pytest\n"
                f"@pytest.mark.parametrize('val', [1, 2])\n"
                f"def test_param_{idx:02d}(val):\n"
                "    assert val in (1, 2)\n"
            )
        else:
            synthetic_files[rel] = f"def test_unit_{idx:02d}():\n    assert {idx} >= 0\n"

    backend = _write_synthetic_backend(tmp_path, synthetic_files)

    # 1. Exact 1:1 node-ID parity between explicit CLI file args and BackendFileFilter (bare scan).
    cache_exp = tmp_path / "cache_exp"
    cache_flt = tmp_path / "cache_flt"
    basetemp_exp = tmp_path / "bt_exp"
    basetemp_flt = tmp_path / "bt_flt"
    for d in (cache_exp, cache_flt, basetemp_exp, basetemp_flt):
        d.mkdir()

    exp_proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--collect-only",
            "-q",
            "-o",
            f"cache_dir={cache_exp}",
            f"--basetemp={basetemp_exp}",
            *selected_11,
        ],
        cwd=backend,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert exp_proc.returncode == 0, exp_proc.stdout + exp_proc.stderr
    explicit_ids = sorted(line.strip() for line in exp_proc.stdout.splitlines() if "::" in line)
    assert len(explicit_ids) == 15  # 4 parametrized (2 each) + 7 plain = 15

    filter_cfg = tmp_path / "filter_collect.json"
    timings.write_json_atomic(
        filter_cfg,
        {
            "assigned_files": selected_11,
            "use_file_filter": True,
            "record_timings": False,
            "pytest_args": [
                "--collect-only",
                "-q",
                "-o",
                f"cache_dir={cache_flt}",
                f"--basetemp={basetemp_flt}",
            ],
        },
    )
    flt_proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/test_timings.py"), "run-worker", "--config", str(filter_cfg)],
        cwd=backend,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert flt_proc.returncode == 0, flt_proc.stdout + flt_proc.stderr
    filtered_ids = sorted(line.strip() for line in flt_proc.stdout.splitlines() if "::" in line)
    assert filtered_ids == explicit_ids

    # 2. Both untimed and timed runs via run_parallel_backend_pytest exercise BackendFileFilter
    # cleanly on >8 files in 1 worker AND across 2 workers without importing test_never_imported.py.
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    base_env = {**os.environ, **verify.verification_environment(scratch)}
    assert verify._can_use_file_filter(backend, selected_11) is True

    assert verify.run_parallel_backend_pytest(
        selected_11,
        workers=1,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        weights_path=None,
    ) is True

    layout_1 = timings.create_run_layout(tmp_path / "timings", run_id="flt-w1")
    assert verify.run_parallel_backend_pytest(
        selected_11,
        workers=1,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        timing_layout=layout_1,
        weights_path=None,
        root=ROOT,
    ) is True
    rep_1 = timings.load_timing_report(layout_1.output_path)
    assert timings.extract_selected_nodeids(rep_1) == explicit_ids

    # Multi-worker untimed run prints concise Worker balance + idle + slowest files summary.
    capsys.readouterr()
    assert verify.run_parallel_backend_pytest(
        selected_11,
        workers=2,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        weights_path=None,
    ) is True
    out = capsys.readouterr().out
    assert "Worker balance: 2 workers" in out
    assert "idle=" in out
    assert "Slowest files" in out

    # 3. Single-worker covering ALL backend files uses bare scan without explicit CLI paths.
    (backend / "tests/test_never_imported.py").unlink()
    assert verify._covers_all_backend_test_files(backend, selected_11) is True
    layout_bare = timings.create_run_layout(tmp_path / "timings", run_id="bare-all")
    assert verify.run_parallel_backend_pytest(
        selected_11,
        workers=1,
        scratch=scratch,
        base_env=base_env,
        backend_dir=backend,
        timing_layout=layout_bare,
        weights_path=None,
        root=ROOT,
    ) is True
    bare_cfg = json.loads((layout_bare.workers_dir / "worker-01.config.json").read_text(encoding="utf-8"))
    assert bare_cfg["use_file_filter"] is False
    assert all(not arg.startswith("tests/") for arg in bare_cfg["pytest_args"])
    assert timings.extract_selected_nodeids(timings.load_timing_report(layout_bare.output_path)) == explicit_ids

    # 4. --timings-weights CLI resolution (default, custom, 'none', and --backend-shard --dry-run).
    parser = verify.build_parser()
    default_plan = verify.resolve_plan(parser.parse_args(["--scope", "backend"]))
    assert default_plan["timings_weights"] == str(verify.DEFAULT_TIMINGS_WEIGHTS.resolve())

    none_plan = verify.resolve_plan(parser.parse_args(["--scope", "backend", "--timings-weights", "none"]))
    assert none_plan["timings_weights"] is None

    custom_w = tmp_path / "custom_weights.json"
    custom_plan = verify.resolve_plan(parser.parse_args(["--scope", "backend", "--timings-weights", str(custom_w)]))
    assert custom_plan["timings_weights"] == str(custom_w.resolve())

    capsys.readouterr()
    assert verify.main(["--backend-shard", "1", "8", "--dry-run"]) == 0
    shard_dry = json.loads(capsys.readouterr().out)
    assert shard_dry["timings_weights"] == str(verify.DEFAULT_TIMINGS_WEIGHTS.resolve())


def test_recheck5_backend_workflow_fetches_pinned_19d20985_baseline_commit():
    """Recheck Finding 5: backend CI shards must guarantee pinned 19d20985 commit is present when HEAD != base."""
    from test_campaign_arc_migration import BASELINE_19D20985_COMMIT

    workflow = yaml.safe_load((ROOT / ".github/workflows/verify.yml").read_text(encoding="utf-8"))
    backend_steps = workflow["jobs"]["backend"]["steps"]
    checkout_step = next(
        s for s in backend_steps if str(s.get("uses", "")).startswith("actions/checkout@")
    )
    checkout_depth = (checkout_step.get("with") or {}).get("fetch-depth")
    backend_runs = "\n".join(str(step.get("run", "")) for step in backend_steps)
    has_full_history = checkout_depth == 0
    has_targeted_fetch = (
        f"git fetch --no-tags --depth=1 origin {BASELINE_19D20985_COMMIT}" in backend_runs
        and f"git cat-file -e {BASELINE_19D20985_COMMIT}" in backend_runs
    )
    assert has_full_history or has_targeted_fetch, (
        "Backend CI job must fetch full history or explicitly fetch pinned baseline commit "
        f"{BASELINE_19D20985_COMMIT} before running rollback compatibility tests."
    )
