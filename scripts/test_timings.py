"""Versioned backend test duration recording, merging, and fallback weighting.

Schema version: 1 (``TIMING_SCHEMA_VERSION = 1``, ``TIMING_FORMAT = "tactical-engine.test-timings"``).

Overview
--------
This module provides opt-in duration measurement for both local parallel runs
(``scripts/verify.py`` -> ``run_parallel_backend_pytest``) and CI shard runs
(``scripts/verify.py --backend-shard N TOTAL``) without changing test selection,
pytest exit codes, or default untimed verification behavior.

Per-run layout (under ignored ``tmp/`` by default, e.g. ``tmp/timings/<run-id>/``):
- ``workers/worker-01.config.json``: worker metadata + pytest arguments (avoids Windows
  command-line length limits when many files are passed).
- ``workers/worker-01.events.jsonl``: incremental line-flushed event journal recorded during
  execution so slow-test data and ``in_progress_nodeid`` survive hard crashes/timeouts.
  Removed automatically once ``worker-01.json`` is written completely.
- ``workers/worker-01.json``: per-worker report written atomically at session finish.
- ``timings.json`` (or ``--timings-out PATH``): single merged versioned JSON report.

Versioned JSON schema (``schema_version: 1``)
---------------------------------------------
Top-level keys:
- ``schema_version`` (int): ``1``.
- ``format`` (str): ``"tactical-engine.test-timings"``.
- ``kind`` (str): ``"merged"``, ``"shard"``, or ``"weights"`` (compact checked-in
  file-level weights snapshot at ``scripts/backend_test_timings.json``, produced by
  ``scripts/test_timings.py export-weights`` with deterministic sorted keys).
- ``run_id`` (str): unique run identifier (timestamp + pid + random hex).
- ``generated_at`` (str): ISO-8601 UTC timestamp.
- ``mode`` (str): ``"local"`` or ``"shard"``.
- ``environment`` (dict): ``git_revision``, ``platform``, ``python_version``,
  ``pytest_version``, ``cpu_count``, ``cwd``.
- ``selection`` (dict): ``marker_expr``, ``keyword_expr``, ``target_files``,
  ``expected_workers``, ``shard_total``.
- ``completeness`` (dict): ``complete`` (bool), ``expected_workers``, ``reported_workers``,
  ``complete_workers``, ``partial_workers`` (list[str]), ``missing_workers`` (list[str]),
  ``failed_workers`` (list[str]), ``malformed_reports`` (list[dict]), ``warnings`` (list[str]).
- ``summary`` (dict): ``wall_seconds``, ``worker_wall_sum_seconds``,
  ``max_worker_wall_seconds``, ``min_worker_wall_seconds``, ``idle_worker_seconds``,
  ``idle_ratio``, ``collection_seconds_sum``, ``collection_seconds_max``,
  ``test_setup_seconds_sum``, ``test_call_seconds_sum``, ``test_teardown_seconds_sum``,
  ``test_total_seconds_sum``, ``collected_count``, ``deselected_count``,
  ``recorded_test_count``, ``file_count``, ``status_counts``, ``collection_error_count``.
- ``fallback_policy`` (dict): recorded deterministic fallback constants and medians.
- ``workers`` (list[dict]): one entry per expected worker/shard (including missing/partial),
  recording ``worker_id``, ``worker_index``, ``worker_total``, ``shard``, ``report_status``,
  ``complete``, ``exit_code``, ``wall_seconds``, ``pytest_seconds``, ``collection_seconds``,
  ``assigned_files``, ``selected_nodeids_count``, ``deselected_count``,
  ``recorded_test_count``, ``status_counts``, ``collection_errors``,
  ``in_progress_nodeid``, ``missing_nodeids``, ``error``, ``report_source``.
- ``files`` (dict[str, dict]): keyed by backend-relative POSIX file path
  (e.g. ``"tests/test_cover.py"``), aggregating ``worker``, ``shard``, ``complete``,
  ``test_count``, ``setup_seconds``, ``call_seconds``, ``teardown_seconds``,
  ``total_seconds``, ``status_counts``.
- ``tests`` (list[dict]): sorted deterministically by ``(nodeid, worker)``; each record has
  ``nodeid``, ``file``, ``worker``, ``shard``, ``setup``, ``call``, ``teardown``, ``total``,
  ``status`` (``passed|failed|skipped|xfailed|xpassed|error``), and ``phase_outcomes``.
- ``slowest_files`` (list[dict]): top slowest files by ``total_seconds``.
- ``slowest_tests`` (list[dict]): top slowest tests by ``total``.

Deterministic fallback policy for unmeasured files (consumed by T3 and T5)
--------------------------------------------------------------------------
``resolve_file_weights(...)`` converts a timing report (optional) + file list into
strictly positive integer millisecond weights for LPT bin-packing (``assign_balanced_shards``),
independent of OS line endings, worker-local caches, or collection order:

1. **Observed complete file**: ``max(MIN_WEIGHT_SECONDS, files[path]["total_seconds"])``.
2. **Observed partial file** (worker crashed mid-file): ``max(observed_seconds, fallback_seconds)``
   so partially measured slow files are never under-weighted.
3. **Unmeasured file with known collected item counts** (e.g. ``BackendFileShard`` in CI):
   ``item_count * per_item_rate + subprocess_count * DEFAULT_SUBPROCESS_EXTRA_SECONDS``,
   where ``per_item_rate`` is the median observed per-item duration from complete measured
   files in the timing report (clamped to ``>= MIN_WEIGHT_SECONDS``), or
   ``DEFAULT_ITEM_FALLBACK_SECONDS`` (``0.25s``) when no complete timing data exists.
4. **Unmeasured file without item counts** (e.g. pre-collection local partitioning):
   median ``total_seconds`` across complete measured files in the timing report, or
   ``DEFAULT_UNMEASURED_FILE_SECONDS`` (``1.0s``) when no complete timing data exists.

Seconds are converted to integer milliseconds via ``max(MIN_WEIGHT_MS, int(round(sec * 1000)))``.
Missing, stale (extra unknown files), or malformed timing inputs degrade cleanly to the
deterministic fallback without dropping any file or failing assignment.
"""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import secrets
from statistics import median
import subprocess
import sys
import time
from typing import Any, Mapping, NamedTuple, Sequence

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "engine-backend"
SCRIPTS_DIR = Path(__file__).resolve().parent
DEFAULT_TIMINGS_DIR = ROOT / "tmp" / "timings"
DEFAULT_WEIGHTS_PATH = SCRIPTS_DIR / "backend_test_timings.json"

TIMING_SCHEMA_VERSION = 1
TIMING_FORMAT = "tactical-engine.test-timings"
WEIGHTS_KIND = "weights"

VALID_TEST_STATUSES: tuple[str, ...] = (
    "passed",
    "failed",
    "skipped",
    "xfailed",
    "xpassed",
    "error",
)

# Deterministic fallback constants for unmeasured files (seconds / milliseconds).
DEFAULT_UNMEASURED_FILE_SECONDS = 1.0
DEFAULT_ITEM_FALLBACK_SECONDS = 0.25
DEFAULT_SUBPROCESS_EXTRA_SECONDS = 1.5
MIN_WEIGHT_SECONDS = 0.01
MIN_WEIGHT_MS = 10

SLOWEST_FILES_LIMIT = 15
SLOWEST_TESTS_LIMIT = 20


class TimingFormatError(ValueError):
    """Raised when a timing JSON file does not match schema_version 1."""


class TimingRunLayout(NamedTuple):
    """Resolved non-colliding paths for one timed verification run."""

    run_id: str
    run_dir: Path
    workers_dir: Path
    output_path: Path
    mode: str
    shard: tuple[int, int] | None = None


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _round_sec(value: float | int | None) -> float:
    if value is None:
        return 0.0
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(numeric) or numeric < 0.0:
        return 0.0
    return round(numeric, 6)


def _normalize_rel_path(path_value: str) -> str:
    normalized = str(path_value).replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def _empty_status_counts() -> dict[str, int]:
    return {status: 0 for status in VALID_TEST_STATUSES}


def generate_run_id() -> str:
    """Return a collision-resistant per-run identifier safe for Windows filenames."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-p{os.getpid()}-{secrets.token_hex(4)}"


def create_run_layout(
    timings_dir: Path | str | None = None,
    *,
    run_id: str | None = None,
    output_path: Path | str | None = None,
    mode: str = "local",
    shard: tuple[int, int] | None = None,
) -> TimingRunLayout:
    """Create a per-run directory layout under ignored tmp/ so parallel runs never collide."""
    base_dir = Path(timings_dir).resolve() if timings_dir is not None else DEFAULT_TIMINGS_DIR.resolve()
    resolved_run_id = (run_id or "").strip() or generate_run_id()
    run_dir = base_dir / resolved_run_id
    workers_dir = run_dir / "workers"
    if output_path is not None:
        resolved_out = Path(output_path).resolve()
    elif shard is not None:
        number, total = shard
        resolved_out = run_dir / f"shard-{number:02d}-of-{total:02d}.json"
    else:
        resolved_out = run_dir / "timings.json"
    return TimingRunLayout(
        run_id=resolved_run_id,
        run_dir=run_dir,
        workers_dir=workers_dir,
        output_path=resolved_out,
        mode=mode,
        shard=shard,
    )


def write_json_atomic(path: Path, payload: Mapping[str, Any], *, sort_keys: bool = False) -> None:
    """Write UTF-8 JSON atomically using a unique sibling temp file + os.replace."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.parent / f".{target.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"
    text = json.dumps(payload, indent=2, sort_keys=sort_keys) + "\n"
    try:
        with tmp_path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
        os.replace(tmp_path, target)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _classify_test_status(phase_outcomes: Mapping[str, str | None], xfail_phases: Mapping[str, bool]) -> str:
    """Map pytest setup/call/teardown outcomes and wasxfail flags to canonical status."""
    setup_out = phase_outcomes.get("setup")
    call_out = phase_outcomes.get("call")
    teardown_out = phase_outcomes.get("teardown")
    setup_xfail = bool(xfail_phases.get("setup"))
    call_xfail = bool(xfail_phases.get("call"))

    if setup_out == "failed":
        return "error"
    if call_out == "failed":
        return "failed"
    if teardown_out == "failed":
        return "error"
    if (call_out == "skipped" and call_xfail) or (setup_out == "skipped" and setup_xfail):
        return "xfailed"
    if call_out == "passed" and call_xfail:
        return "xpassed"
    if call_out == "skipped" or setup_out == "skipped":
        return "skipped"
    if call_out == "passed":
        return "passed"
    return "error"


def _finalize_test_entry(
    *,
    nodeid: str,
    file_rel: str,
    worker_id: str,
    shard: int | None,
    phase_durations: Mapping[str, float],
    phase_outcomes: Mapping[str, str | None],
    xfail_phases: Mapping[str, bool],
) -> dict[str, Any]:
    setup_s = _round_sec(phase_durations.get("setup", 0.0))
    call_s = _round_sec(phase_durations.get("call", 0.0))
    teardown_s = _round_sec(phase_durations.get("teardown", 0.0))
    total_s = _round_sec(setup_s + call_s + teardown_s)
    status = _classify_test_status(phase_outcomes, xfail_phases)
    return {
        "nodeid": nodeid,
        "file": _normalize_rel_path(file_rel),
        "worker": worker_id,
        "shard": shard,
        "setup": setup_s,
        "call": call_s,
        "teardown": teardown_s,
        "total": total_s,
        "status": status,
        "phase_outcomes": {
            "setup": phase_outcomes.get("setup"),
            "call": phase_outcomes.get("call"),
            "teardown": phase_outcomes.get("teardown"),
        },
    }


def _hookwrapper(func):
    try:
        import pytest
        return pytest.hookimpl(hookwrapper=True)(func)
    except ImportError:
        return func


class BackendFileFilter:
    """Collect only assigned test files via bare directory scan + pytest_ignore_collect.

    Avoids pytest 9.x Windows per-CLI-argument collection overhead when running
    buckets with many files, while preventing unassigned test modules from being
    imported or parsed.
    """

    def __init__(self, allowed_files: Sequence[str], *, root_dir: Path | None = None) -> None:
        self.allowed_files: tuple[str, ...] = tuple(
            sorted({_normalize_rel_path(f) for f in allowed_files if str(f).strip()})
        )
        self._root_dir: Path | None = Path(root_dir).resolve() if root_dir is not None else None
        self._allowed_paths: frozenset[str] | None = None
        self._allowed_dirs: frozenset[str] | None = None

    def _ensure_initialized(self, config) -> None:
        if self._allowed_paths is not None:
            return
        base = self._root_dir if self._root_dir is not None else Path(config.rootpath).resolve()
        allowed_paths: set[str] = set()
        allowed_dirs: set[str] = {os.path.normcase(str(base))}
        for rel in self.allowed_files:
            resolved = (base / rel).resolve()
            allowed_paths.add(os.path.normcase(str(resolved)))
            for parent in resolved.parents:
                allowed_dirs.add(os.path.normcase(str(parent)))
                if parent == base:
                    break
        self._allowed_paths = frozenset(allowed_paths)
        self._allowed_dirs = frozenset(allowed_dirs)

    def pytest_ignore_collect(self, collection_path: Path, config) -> bool | None:
        self._ensure_initialized(config)
        resolved = Path(collection_path).resolve()
        norm = os.path.normcase(str(resolved))
        if resolved.is_dir():
            return None if norm in self._allowed_dirs else True
        if resolved.name in ("conftest.py", "__init__.py"):
            return None
        return None if norm in self._allowed_paths else True


class TimingRecorderPlugin:
    """Pytest plugin recording per-test setup/call/teardown durations and collection overhead."""

    def __init__(
        self,
        *,
        worker_id: str,
        worker_index: int = 1,
        worker_total: int = 1,
        shard: int | None = None,
        shard_total: int | None = None,
        assigned_files: Sequence[str] = (),
        journal_path: Path | None = None,
    ) -> None:
        self.worker_id = str(worker_id)
        self.worker_index = int(worker_index)
        self.worker_total = int(worker_total)
        self.shard = int(shard) if shard is not None else None
        self.shard_total = int(shard_total) if shard_total is not None else None
        self.assigned_files = [_normalize_rel_path(f) for f in assigned_files]
        self.journal_path = Path(journal_path) if journal_path is not None else None

        self._journal_handle = None
        self._started_at: str | None = None
        self._finished_at: str | None = None
        self._session_start_mono: float | None = None
        self._collection_start_mono: float | None = None
        self.pytest_seconds: float = 0.0
        self.collection_seconds: float = 0.0
        self.deselected_count: int = 0
        self.exit_code: int | None = None
        self.session_finished: bool = False

        self.selected_nodeids: list[str] = []
        self._nodeid_to_file: dict[str, str] = {}
        self.collection_errors: list[dict[str, str]] = []
        self.in_progress_nodeid: str | None = None
        self._active_phases: dict[str, dict[str, Any]] = {}
        self.completed_tests: dict[str, dict[str, Any]] = {}
        self._rootpath: Path | None = None

    def _open_journal(self) -> None:
        if self.journal_path is None or self._journal_handle is not None:
            return
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        self._journal_handle = self.journal_path.open("w", encoding="utf-8", newline="\n")

    def _write_journal(self, event: Mapping[str, Any]) -> None:
        if self._journal_handle is None:
            return
        try:
            self._journal_handle.write(json.dumps(event, separators=(",", ":")) + "\n")
            self._journal_handle.flush()
        except OSError:
            pass

    def close_journal(self) -> None:
        if self._journal_handle is not None:
            try:
                self._journal_handle.flush()
                self._journal_handle.close()
            except OSError:
                pass
            self._journal_handle = None

    def _item_rel_file(self, item) -> str:
        path = getattr(item, "path", None)
        if self._rootpath is not None and path is not None:
            try:
                return path.relative_to(self._rootpath).as_posix()
            except (TypeError, ValueError):
                pass
        return _normalize_rel_path(str(item.nodeid).split("::", 1)[0])

    def _report_rel_file(self, report) -> str:
        cached = self._nodeid_to_file.get(report.nodeid)
        if cached is not None:
            return cached
        location = getattr(report, "location", None)
        if location and isinstance(location, (tuple, list)) and location[0]:
            return _normalize_rel_path(str(location[0]))
        return _normalize_rel_path(str(report.nodeid).split("::", 1)[0])

    def pytest_sessionstart(self, session) -> None:
        self._rootpath = getattr(session.config, "rootpath", None)
        self._started_at = _utc_now_iso()
        self._session_start_mono = time.perf_counter()
        self._open_journal()
        self._write_journal(
            {
                "e": "start",
                "worker_id": self.worker_id,
                "worker_index": self.worker_index,
                "worker_total": self.worker_total,
                "shard": self.shard,
                "shard_total": self.shard_total,
                "assigned_files": self.assigned_files,
                "started_at": self._started_at,
            }
        )

    @_hookwrapper
    def pytest_collection(self, session):
        self._collection_start_mono = time.perf_counter()
        try:
            yield
        finally:
            if self._collection_start_mono is not None:
                self.collection_seconds = _round_sec(time.perf_counter() - self._collection_start_mono)

    def pytest_deselected(self, items) -> None:
        self.deselected_count += len(items)

    def pytest_collectreport(self, report) -> None:
        if getattr(report, "failed", False):
            longrepr = str(getattr(report, "longreprtext", "") or getattr(report, "longrepr", ""))
            err = {
                "nodeid": str(getattr(report, "nodeid", "")),
                "message": longrepr[:500].strip(),
            }
            self.collection_errors.append(err)
            self._write_journal({"e": "collect_error", **err})

    def pytest_collection_finish(self, session) -> None:
        if self._collection_start_mono is not None:
            self.collection_seconds = _round_sec(time.perf_counter() - self._collection_start_mono)
        self.selected_nodeids = []
        items_pairs: list[list[str]] = []
        for item in session.items:
            nodeid = str(item.nodeid)
            rel_file = self._item_rel_file(item)
            self.selected_nodeids.append(nodeid)
            self._nodeid_to_file[nodeid] = rel_file
            items_pairs.append([nodeid, rel_file])
        self._write_journal(
            {
                "e": "collected",
                "collection_seconds": self.collection_seconds,
                "deselected_count": self.deselected_count,
                "items": items_pairs,
            }
        )

    def pytest_runtest_logstart(self, nodeid, location) -> None:
        self.in_progress_nodeid = str(nodeid)
        rel_file = self._nodeid_to_file.get(nodeid)
        if rel_file is None:
            rel_file = _normalize_rel_path(location[0]) if location and location[0] else _normalize_rel_path(nodeid.split("::", 1)[0])
            self._nodeid_to_file[nodeid] = rel_file
        self._active_phases[nodeid] = {
            "file": rel_file,
            "durations": {},
            "outcomes": {},
            "xfail": {},
        }
        self._write_journal({"e": "test_start", "nodeid": nodeid, "file": rel_file})

    def pytest_runtest_logreport(self, report) -> None:
        nodeid = str(report.nodeid)
        when = str(report.when)
        if when not in ("setup", "call", "teardown"):
            return
        rel_file = self._report_rel_file(report)
        entry = self._active_phases.setdefault(
            nodeid,
            {"file": rel_file, "durations": {}, "outcomes": {}, "xfail": {}},
        )
        dur = _round_sec(getattr(report, "duration", 0.0))
        outcome = str(getattr(report, "outcome", "failed"))
        wasxfail = bool(hasattr(report, "wasxfail"))
        entry["durations"][when] = dur
        entry["outcomes"][when] = outcome
        entry["xfail"][when] = wasxfail
        self._write_journal(
            {
                "e": "phase",
                "nodeid": nodeid,
                "file": rel_file,
                "when": when,
                "outcome": outcome,
                "duration": dur,
                "wasxfail": wasxfail,
            }
        )

    def pytest_runtest_logfinish(self, nodeid, location) -> None:
        nodeid_str = str(nodeid)
        entry = self._active_phases.pop(nodeid_str, None)
        if entry is not None:
            record = _finalize_test_entry(
                nodeid=nodeid_str,
                file_rel=entry["file"],
                worker_id=self.worker_id,
                shard=self.shard,
                phase_durations=entry["durations"],
                phase_outcomes=entry["outcomes"],
                xfail_phases=entry["xfail"],
            )
            self.completed_tests[nodeid_str] = record
        if self.in_progress_nodeid == nodeid_str:
            self.in_progress_nodeid = None
        self._write_journal({"e": "test_finish", "nodeid": nodeid_str})

    def pytest_sessionfinish(self, session, exitstatus) -> None:
        self._finished_at = _utc_now_iso()
        if self._session_start_mono is not None:
            self.pytest_seconds = _round_sec(time.perf_counter() - self._session_start_mono)
        self.exit_code = int(exitstatus)
        self.session_finished = True
        self._write_journal(
            {
                "e": "session_finish",
                "exit_code": self.exit_code,
                "pytest_seconds": self.pytest_seconds,
                "finished_at": self._finished_at,
            }
        )
        self.close_journal()

    def build_worker_report(
        self,
        *,
        wall_seconds: float,
        exit_code: int | None = None,
        error: str | None = None,
    ) -> dict[str, Any]:
        """Materialize this worker's schema_version=1 worker payload."""
        self.close_journal()
        resolved_rc = self.exit_code if exit_code is None else int(exit_code)
        # Flush any partially reported test that never reached logfinish (e.g. interruption).
        tests_map = dict(self.completed_tests)
        for nodeid, entry in self._active_phases.items():
            if nodeid not in tests_map and entry["outcomes"]:
                tests_map[nodeid] = _finalize_test_entry(
                    nodeid=nodeid,
                    file_rel=entry["file"],
                    worker_id=self.worker_id,
                    shard=self.shard,
                    phase_durations=entry["durations"],
                    phase_outcomes=entry["outcomes"],
                    xfail_phases=entry["xfail"],
                )

        ordered_tests = sorted(tests_map.values(), key=lambda row: (row["nodeid"], row["worker"]))
        status_counts = _empty_status_counts()
        for row in ordered_tests:
            status_counts[row["status"]] = status_counts.get(row["status"], 0) + 1

        missing_nodeids = [nid for nid in self.selected_nodeids if nid not in self.completed_tests]
        inferred_files = sorted(set(self.assigned_files) | set(self._nodeid_to_file.values()))
        is_complete = (
            self.session_finished
            and not missing_nodeids
            and not self.collection_errors
            and self.in_progress_nodeid is None
            and error is None
            and resolved_rc in (0, 1, 5)
        )
        report_status = "complete" if is_complete else "partial"
        return {
            "schema_version": TIMING_SCHEMA_VERSION,
            "format": TIMING_FORMAT,
            "kind": "worker",
            "worker_id": self.worker_id,
            "worker_index": self.worker_index,
            "worker_total": self.worker_total,
            "shard": self.shard,
            "shard_total": self.shard_total,
            "report_status": report_status,
            "complete": is_complete,
            "exit_code": resolved_rc,
            "started_at": self._started_at or _utc_now_iso(),
            "finished_at": self._finished_at or _utc_now_iso(),
            "wall_seconds": _round_sec(wall_seconds),
            "pytest_seconds": _round_sec(self.pytest_seconds),
            "collection_seconds": _round_sec(self.collection_seconds),
            "assigned_files": inferred_files,
            "selected_nodeids_count": len(self.selected_nodeids),
            "deselected_count": self.deselected_count,
            "recorded_test_count": len(ordered_tests),
            "status_counts": status_counts,
            "collection_errors": list(self.collection_errors),
            "in_progress_nodeid": self.in_progress_nodeid,
            "missing_nodeids": missing_nodeids,
            "error": error,
            "report_source": "worker_json",
            "pytest_version": getattr(sys.modules.get("pytest"), "__version__", None),
            "tests": ordered_tests,
        }


def recover_worker_from_journal(
    journal_path: Path,
    *,
    worker_id: str,
    worker_index: int,
    worker_total: int,
    shard: int | None = None,
    shard_total: int | None = None,
    assigned_files: Sequence[str] = (),
    wall_seconds: float = 0.0,
    exit_code: int | None = None,
    error: str | None = None,
) -> dict[str, Any] | None:
    """Reconstruct a partial worker report from an incremental .events.jsonl journal."""
    path = Path(journal_path)
    if not path.is_file():
        return None

    started_at: str | None = None
    finished_at: str | None = None
    collection_seconds = 0.0
    pytest_seconds = 0.0
    deselected_count = 0
    selected_nodeids: list[str] = []
    nodeid_to_file: dict[str, str] = {}
    collection_errors: list[dict[str, str]] = []
    in_progress_nodeid: str | None = None
    active_phases: dict[str, dict[str, Any]] = {}
    completed_tests: dict[str, dict[str, Any]] = {}
    journal_files: list[str] = [_normalize_rel_path(f) for f in assigned_files]
    journal_rc: int | None = None
    truncated_lines = 0
    parsed_events = 0

    try:
        raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None

    for raw in raw_lines:
        stripped = raw.strip()
        if not stripped:
            continue
        try:
            event = json.loads(stripped)
        except json.JSONDecodeError:
            truncated_lines += 1
            continue
        if not isinstance(event, dict) or "e" not in event:
            truncated_lines += 1
            continue
        parsed_events += 1
        kind = event.get("e")
        if kind == "start":
            started_at = event.get("started_at") or started_at
            if event.get("assigned_files"):
                journal_files = [_normalize_rel_path(f) for f in event["assigned_files"]]
            if event.get("shard") is not None and shard is None:
                shard = int(event["shard"])
            if event.get("shard_total") is not None and shard_total is None:
                shard_total = int(event["shard_total"])
        elif kind == "collect_error":
            collection_errors.append(
                {
                    "nodeid": str(event.get("nodeid", "")),
                    "message": str(event.get("message", "")),
                }
            )
        elif kind == "collected":
            collection_seconds = _round_sec(event.get("collection_seconds", 0.0))
            deselected_count = int(event.get("deselected_count", 0) or 0)
            for pair in event.get("items", ()):
                if isinstance(pair, list) and len(pair) == 2:
                    nid, rel = str(pair[0]), _normalize_rel_path(str(pair[1]))
                    selected_nodeids.append(nid)
                    nodeid_to_file[nid] = rel
        elif kind == "test_start":
            nid = str(event.get("nodeid", ""))
            rel = _normalize_rel_path(str(event.get("file", "") or nid.split("::", 1)[0]))
            in_progress_nodeid = nid
            nodeid_to_file[nid] = rel
            active_phases[nid] = {"file": rel, "durations": {}, "outcomes": {}, "xfail": {}}
        elif kind == "phase":
            nid = str(event.get("nodeid", ""))
            rel = _normalize_rel_path(str(event.get("file", "") or nodeid_to_file.get(nid, nid.split("::", 1)[0])))
            when = str(event.get("when", ""))
            if when in ("setup", "call", "teardown"):
                entry = active_phases.setdefault(nid, {"file": rel, "durations": {}, "outcomes": {}, "xfail": {}})
                entry["durations"][when] = _round_sec(event.get("duration", 0.0))
                entry["outcomes"][when] = str(event.get("outcome", "failed"))
                entry["xfail"][when] = bool(event.get("wasxfail", False))
        elif kind == "test_finish":
            nid = str(event.get("nodeid", ""))
            entry = active_phases.pop(nid, None)
            if entry is not None:
                completed_tests[nid] = _finalize_test_entry(
                    nodeid=nid,
                    file_rel=entry["file"],
                    worker_id=worker_id,
                    shard=shard,
                    phase_durations=entry["durations"],
                    phase_outcomes=entry["outcomes"],
                    xfail_phases=entry["xfail"],
                )
            if in_progress_nodeid == nid:
                in_progress_nodeid = None
        elif kind == "session_finish":
            finished_at = event.get("finished_at") or finished_at
            pytest_seconds = _round_sec(event.get("pytest_seconds", 0.0))
            if event.get("exit_code") is not None:
                journal_rc = int(event["exit_code"])

    if parsed_events == 0:
        return None

    # Preserve partial phase timings even for a test that crashed before test_finish.
    tests_map = dict(completed_tests)
    for nid, entry in active_phases.items():
        if nid not in tests_map and entry["outcomes"]:
            tests_map[nid] = _finalize_test_entry(
                nodeid=nid,
                file_rel=entry["file"],
                worker_id=worker_id,
                shard=shard,
                phase_durations=entry["durations"],
                phase_outcomes=entry["outcomes"],
                xfail_phases=entry["xfail"],
            )

    ordered_tests = sorted(tests_map.values(), key=lambda row: (row["nodeid"], row["worker"]))
    status_counts = _empty_status_counts()
    for row in ordered_tests:
        status_counts[row["status"]] = status_counts.get(row["status"], 0) + 1

    missing_nodeids = [nid for nid in selected_nodeids if nid not in completed_tests]
    inferred_files = sorted(set(journal_files) | set(nodeid_to_file.values()))
    resolved_rc = exit_code if exit_code is not None else journal_rc
    reasons: list[str] = []
    if error:
        reasons.append(error)
    else:
        reasons.append("Worker exited before writing final timing JSON; recovered partial data from event journal")
    if truncated_lines:
        reasons.append(f"ignored {truncated_lines} truncated journal line(s)")

    return {
        "schema_version": TIMING_SCHEMA_VERSION,
        "format": TIMING_FORMAT,
        "kind": "worker",
        "worker_id": worker_id,
        "worker_index": worker_index,
        "worker_total": worker_total,
        "shard": shard,
        "shard_total": shard_total,
        "report_status": "partial",
        "complete": False,
        "exit_code": resolved_rc,
        "started_at": started_at or _utc_now_iso(),
        "finished_at": finished_at or _utc_now_iso(),
        "wall_seconds": _round_sec(wall_seconds),
        "pytest_seconds": _round_sec(pytest_seconds),
        "collection_seconds": _round_sec(collection_seconds),
        "assigned_files": inferred_files,
        "selected_nodeids_count": len(selected_nodeids),
        "deselected_count": deselected_count,
        "recorded_test_count": len(ordered_tests),
        "status_counts": status_counts,
        "collection_errors": collection_errors,
        "in_progress_nodeid": in_progress_nodeid,
        "missing_nodeids": missing_nodeids,
        "error": "; ".join(reasons),
        "report_source": "journal_recovery",
        "tests": ordered_tests,
    }


def _missing_worker_entry(
    *,
    worker_id: str,
    worker_index: int,
    worker_total: int,
    shard: int | None = None,
    shard_total: int | None = None,
    assigned_files: Sequence[str] = (),
    wall_seconds: float = 0.0,
    exit_code: int | None = None,
    report_status: str = "missing",
    error: str = "Worker timing report missing",
) -> dict[str, Any]:
    return {
        "schema_version": TIMING_SCHEMA_VERSION,
        "format": TIMING_FORMAT,
        "kind": "worker",
        "worker_id": worker_id,
        "worker_index": worker_index,
        "worker_total": worker_total,
        "shard": shard,
        "shard_total": shard_total,
        "report_status": report_status,
        "complete": False,
        "exit_code": exit_code,
        "started_at": None,
        "finished_at": None,
        "wall_seconds": _round_sec(wall_seconds),
        "pytest_seconds": 0.0,
        "collection_seconds": 0.0,
        "assigned_files": sorted(_normalize_rel_path(f) for f in assigned_files),
        "selected_nodeids_count": 0,
        "deselected_count": 0,
        "recorded_test_count": 0,
        "status_counts": _empty_status_counts(),
        "collection_errors": [],
        "in_progress_nodeid": None,
        "missing_nodeids": [],
        "error": error,
        "report_source": report_status,
        "tests": [],
    }


def _read_git_head(root: Path) -> str | None:
    """Read HEAD commit hash directly from .git (including worktrees & packed-refs) without spawning git."""
    dot_git = Path(root) / ".git"
    git_dir: Path | None = None
    if dot_git.is_dir():
        git_dir = dot_git
    elif dot_git.is_file():
        try:
            text = dot_git.read_text(encoding="utf-8").strip()
        except OSError:
            return None
        if text.startswith("gitdir:"):
            raw = text[len("gitdir:") :].strip()
            candidate = Path(raw)
            git_dir = candidate if candidate.is_absolute() else (dot_git.parent / candidate).resolve()
    if git_dir is None or not git_dir.is_dir():
        return None

    common_dir = git_dir
    commondir_file = git_dir / "commondir"
    if commondir_file.is_file():
        try:
            rel_common = commondir_file.read_text(encoding="utf-8").strip()
            if rel_common:
                cand = Path(rel_common)
                common_dir = cand if cand.is_absolute() else (git_dir / cand).resolve()
        except OSError:
            pass

    head_file = git_dir / "HEAD"
    if not head_file.is_file():
        return None
    try:
        head = head_file.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not head.startswith("ref: "):
        return head or None

    ref_name = head[5:].strip()
    for base in (git_dir, common_dir):
        ref_file = base / ref_name
        if ref_file.is_file():
            try:
                return ref_file.read_text(encoding="utf-8").strip() or None
            except OSError:
                pass
    packed = common_dir / "packed-refs"
    if packed.is_file():
        try:
            for line in packed.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line or line.startswith(("#", "^")):
                    continue
                parts = line.split(" ", 1)
                if len(parts) == 2 and parts[1].strip() == ref_name:
                    return parts[0].strip() or None
        except OSError:
            pass
    return None


def _fast_platform_string() -> str:
    """Return a concise OS/arch label without slow Windows WMI queries."""
    if sys.platform == "win32" and hasattr(sys, "getwindowsversion"):
        ver = sys.getwindowsversion()
        arch = os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE") or ""
        base = f"Windows-{ver.major}.{ver.minor}.{ver.build}"
        return f"{base}-{arch}" if arch else base
    if hasattr(os, "uname"):
        u = os.uname()
        return f"{u.sysname}-{u.release}-{u.machine}"
    return sys.platform


def collect_environment_metadata(
    *,
    root: Path = ROOT,
    include_git: bool = True,
    pytest_version: str | None = None,
) -> dict[str, Any]:
    """Capture lightweight execution environment metadata once per merged report."""
    git_rev: str | None = None
    if include_git:
        git_rev = _read_git_head(root)
        if git_rev is None:
            try:
                proc = subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if proc.returncode == 0:
                    git_rev = proc.stdout.strip() or None
            except (OSError, subprocess.SubprocessError):
                git_rev = None
    resolved_pytest = pytest_version or getattr(sys.modules.get("pytest"), "__version__", None)
    py_ver = ".".join(str(part) for part in sys.version_info[:3])
    return {
        "git_revision": git_rev,
        "platform": _fast_platform_string(),
        "python_version": py_ver,
        "pytest_version": resolved_pytest,
        "cpu_count": os.cpu_count() or 1,
        "cwd": "engine-backend",
    }


def _is_valid_duration(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and float(value) >= 0.0


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def compute_fallback_policy(files_map: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Compute documented deterministic fallback parameters from observed file timings."""
    complete_file_totals: list[float] = []
    per_item_rates: list[float] = []
    for entry in files_map.values():
        if not isinstance(entry, Mapping):
            continue
        if entry.get("complete") is not True:
            continue
        total = entry.get("total_seconds")
        count = entry.get("test_count", 0)
        if _is_valid_duration(total):
            complete_file_totals.append(float(total))
            if _is_positive_int(count):
                per_item_rates.append(float(total) / count)
    obs_file_median = _round_sec(median(complete_file_totals)) if complete_file_totals else None
    obs_item_median = _round_sec(median(per_item_rates)) if per_item_rates else None
    return {
        "strategy": "observed_or_deterministic_fallback",
        "observed_median_file_seconds": obs_file_median,
        "observed_median_item_seconds": obs_item_median,
        "default_unmeasured_file_seconds": DEFAULT_UNMEASURED_FILE_SECONDS,
        "default_item_seconds": DEFAULT_ITEM_FALLBACK_SECONDS,
        "default_subprocess_extra_seconds": DEFAULT_SUBPROCESS_EXTRA_SECONDS,
        "min_weight_seconds": MIN_WEIGHT_SECONDS,
        "min_weight_ms": MIN_WEIGHT_MS,
    }


def _validate_worker_payload(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise TimingFormatError("Worker timing payload must be a JSON object")
    if data.get("schema_version") != TIMING_SCHEMA_VERSION:
        raise TimingFormatError(
            f"Unsupported worker schema_version {data.get('schema_version')!r}; expected {TIMING_SCHEMA_VERSION}"
        )
    if data.get("format") != TIMING_FORMAT:
        raise TimingFormatError(f"Unsupported timing format {data.get('format')!r}")
    if data.get("kind") != "worker" or not isinstance(data.get("tests"), list):
        raise TimingFormatError("Expected kind='worker' with a 'tests' list")
    return data


def _extract_workers_from_file(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Load one worker, shard, or merged timing JSON file for merging."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TimingFormatError(f"{path}: timing file must contain a JSON object")
    if raw.get("schema_version") != TIMING_SCHEMA_VERSION:
        raise TimingFormatError(
            f"{path}: unsupported schema_version {raw.get('schema_version')!r}; expected {TIMING_SCHEMA_VERSION}"
        )
    if raw.get("format") != TIMING_FORMAT:
        raise TimingFormatError(f"{path}: unsupported format {raw.get('format')!r}")

    kind = raw.get("kind")
    if kind == "worker":
        return [_validate_worker_payload(raw)], None

    if kind in ("shard", "merged"):
        workers_raw = raw.get("workers")
        tests_raw = raw.get("tests")
        if not isinstance(workers_raw, list) or not isinstance(tests_raw, list):
            raise TimingFormatError(f"{path}: '{kind}' report must include 'workers' and 'tests' lists")
        tests_by_worker: dict[str, list[dict[str, Any]]] = {}
        for test in tests_raw:
            if isinstance(test, dict) and "worker" in test:
                tests_by_worker.setdefault(str(test["worker"]), []).append(test)
        reconstructed: list[dict[str, Any]] = []
        for worker in workers_raw:
            if not isinstance(worker, dict) or "worker_id" not in worker:
                raise TimingFormatError(f"{path}: malformed worker entry")
            w_copy = dict(worker)
            w_copy["kind"] = "worker"
            w_copy["schema_version"] = TIMING_SCHEMA_VERSION
            w_copy["format"] = TIMING_FORMAT
            w_copy["tests"] = tests_by_worker.get(str(worker["worker_id"]), [])
            reconstructed.append(w_copy)
        return reconstructed, raw

    raise TimingFormatError(f"{path}: unknown timing report kind {kind!r}")


def _aggregate_merged_report(
    worker_payloads: Sequence[dict[str, Any]],
    *,
    run_id: str,
    mode: str,
    kind: str,
    overall_wall_seconds: float | None = None,
    marker_expr: str = "",
    keyword_expr: str = "",
    target_files: Sequence[str] = (),
    expected_workers: int | None = None,
    shard_total: int | None = None,
    malformed_reports: Sequence[dict[str, str]] = (),
    root: Path = ROOT,
    include_git: bool = True,
) -> dict[str, Any]:
    """Combine worker payloads into one versioned schema_version=1 report."""
    workers_sorted = sorted(
        worker_payloads,
        key=lambda w: (int(w.get("worker_index", 0) or 0), str(w.get("worker_id", ""))),
    )

    all_tests: list[dict[str, Any]] = []
    worker_summaries: list[dict[str, Any]] = []
    files_acc: dict[str, dict[str, Any]] = {}
    partial_workers: list[str] = []
    missing_workers: list[str] = []
    failed_workers: list[str] = []
    warnings: list[str] = []

    worker_walls: list[float] = []
    collection_sum = 0.0
    collection_max = 0.0
    collected_count = 0
    deselected_count = 0
    collection_error_count = 0

    for w in workers_sorted:
        wid = str(w.get("worker_id", "worker-unknown"))
        report_status = str(w.get("report_status", "partial"))
        is_complete = bool(w.get("complete", False))
        w_rc = w.get("exit_code")
        w_wall = _round_sec(w.get("wall_seconds", 0.0))
        w_coll = _round_sec(w.get("collection_seconds", 0.0))
        w_tests = list(w.get("tests") or ())
        w_missing = list(w.get("missing_nodeids") or ())
        w_coll_errs = list(w.get("collection_errors") or ())
        w_in_prog = w.get("in_progress_nodeid")

        worker_walls.append(w_wall)
        collection_sum += w_coll
        if w_coll > collection_max:
            collection_max = w_coll
        collected_count += int(w.get("selected_nodeids_count", len(w_tests)) or 0)
        deselected_count += int(w.get("deselected_count", 0) or 0)
        collection_error_count += len(w_coll_errs)

        if report_status == "missing":
            missing_workers.append(wid)
            warnings.append(f"Missing timing report for {wid}: {w.get('error') or 'no worker report found'}")
        elif report_status == "malformed":
            missing_workers.append(wid)
            warnings.append(f"Malformed timing report for {wid}: {w.get('error') or 'invalid JSON'}")
        elif not is_complete or report_status == "partial":
            partial_workers.append(wid)
            detail = []
            if w_in_prog:
                detail.append(f"in_progress={w_in_prog}")
            if w_missing:
                detail.append(f"missing_tests={len(w_missing)}")
            if w_coll_errs:
                detail.append(f"collection_errors={len(w_coll_errs)}")
            if w.get("error"):
                detail.append(str(w["error"]))
            warnings.append(f"Partial timing report for {wid} ({'; '.join(detail) or 'incomplete session'})")

        if w_rc not in (0, 5):
            failed_workers.append(wid)

        missing_files_for_worker = {
            _normalize_rel_path(nid.split("::", 1)[0]) for nid in w_missing
        }
        if w_in_prog:
            missing_files_for_worker.add(_normalize_rel_path(str(w_in_prog).split("::", 1)[0]))

        for test in w_tests:
            t_file = _normalize_rel_path(str(test["file"]))
            t_entry = {
                "nodeid": str(test["nodeid"]),
                "file": t_file,
                "worker": str(test.get("worker") or wid),
                "shard": test.get("shard", w.get("shard")),
                "setup": _round_sec(test.get("setup", 0.0)),
                "call": _round_sec(test.get("call", 0.0)),
                "teardown": _round_sec(test.get("teardown", 0.0)),
                "total": _round_sec(test.get("total", 0.0)),
                "status": str(test.get("status", "error")),
                "phase_outcomes": dict(test.get("phase_outcomes") or {}),
            }
            all_tests.append(t_entry)

            f_rec = files_acc.get(t_file)
            if f_rec is None:
                f_rec = {
                    "file": t_file,
                    "worker": t_entry["worker"],
                    "shard": t_entry["shard"],
                    "complete": is_complete and (t_file not in missing_files_for_worker),
                    "test_count": 0,
                    "setup_seconds": 0.0,
                    "call_seconds": 0.0,
                    "teardown_seconds": 0.0,
                    "total_seconds": 0.0,
                    "status_counts": _empty_status_counts(),
                }
                files_acc[t_file] = f_rec
            else:
                if not is_complete or (t_file in missing_files_for_worker):
                    f_rec["complete"] = False
            f_rec["test_count"] += 1
            f_rec["setup_seconds"] += t_entry["setup"]
            f_rec["call_seconds"] += t_entry["call"]
            f_rec["teardown_seconds"] += t_entry["teardown"]
            f_rec["total_seconds"] += t_entry["total"]
            f_rec["status_counts"][t_entry["status"]] = f_rec["status_counts"].get(t_entry["status"], 0) + 1

        worker_summary = {
            k: v
            for k, v in w.items()
            if k not in ("tests", "schema_version", "format", "kind", "pytest_version")
        }
        worker_summaries.append(worker_summary)

    for bad in malformed_reports:
        warnings.append(f"Malformed timing input {bad.get('path', '<unknown>')}: {bad.get('error', 'parse error')}")

    all_tests.sort(key=lambda row: (row["nodeid"], row["worker"]))

    files_sorted: dict[str, dict[str, Any]] = {}
    for file_key in sorted(files_acc):
        rec = files_acc[file_key]
        files_sorted[file_key] = {
            **rec,
            "setup_seconds": _round_sec(rec["setup_seconds"]),
            "call_seconds": _round_sec(rec["call_seconds"]),
            "teardown_seconds": _round_sec(rec["teardown_seconds"]),
            "total_seconds": _round_sec(rec["total_seconds"]),
        }

    status_counts = _empty_status_counts()
    setup_sum = 0.0
    call_sum = 0.0
    teardown_sum = 0.0
    total_sum = 0.0
    for row in all_tests:
        status_counts[row["status"]] = status_counts.get(row["status"], 0) + 1
        setup_sum += row["setup"]
        call_sum += row["call"]
        teardown_sum += row["teardown"]
        total_sum += row["total"]

    worker_wall_sum = _round_sec(sum(worker_walls))
    max_worker_wall = _round_sec(max(worker_walls)) if worker_walls else 0.0
    min_worker_wall = _round_sec(min(worker_walls)) if worker_walls else 0.0
    worker_count_for_idle = len(workers_sorted)
    ideal_capacity = worker_count_for_idle * max_worker_wall
    idle_worker_seconds = _round_sec(max(0.0, ideal_capacity - worker_wall_sum)) if worker_count_for_idle > 1 else 0.0
    idle_ratio = round(idle_worker_seconds / ideal_capacity, 4) if (worker_count_for_idle > 1 and ideal_capacity > 0.0) else 0.0

    resolved_expected = expected_workers if expected_workers is not None else len(workers_sorted)
    reported_workers = sum(1 for w in worker_summaries if w.get("report_status") not in ("missing", "malformed"))
    complete_workers = sum(1 for w in worker_summaries if w.get("complete") is True)
    overall_complete = (
        not missing_workers
        and not partial_workers
        and not malformed_reports
        and complete_workers == resolved_expected
    )

    slowest_files = [
        {
            "file": rec["file"],
            "total_seconds": rec["total_seconds"],
            "test_count": rec["test_count"],
            "worker": rec["worker"],
            "shard": rec["shard"],
            "complete": rec["complete"],
        }
        for rec in sorted(files_sorted.values(), key=lambda r: (-r["total_seconds"], r["file"]))[:SLOWEST_FILES_LIMIT]
    ]
    slowest_tests = [
        {
            "nodeid": row["nodeid"],
            "file": row["file"],
            "total": row["total"],
            "setup": row["setup"],
            "call": row["call"],
            "teardown": row["teardown"],
            "status": row["status"],
            "worker": row["worker"],
            "shard": row["shard"],
        }
        for row in sorted(all_tests, key=lambda r: (-r["total"], r["nodeid"]))[:SLOWEST_TESTS_LIMIT]
    ]

    worker_pytest_version = next(
        (str(w["pytest_version"]) for w in workers_sorted if w.get("pytest_version")),
        None,
    )
    fallback_policy = compute_fallback_policy(files_sorted)
    wall_total = _round_sec(overall_wall_seconds if overall_wall_seconds is not None else max_worker_wall)

    return {
        "schema_version": TIMING_SCHEMA_VERSION,
        "format": TIMING_FORMAT,
        "kind": kind,
        "run_id": run_id,
        "generated_at": _utc_now_iso(),
        "mode": mode,
        "environment": collect_environment_metadata(
            root=root,
            include_git=include_git,
            pytest_version=worker_pytest_version,
        ),
        "selection": {
            "marker_expr": marker_expr or "",
            "keyword_expr": keyword_expr or "",
            "target_files": sorted(_normalize_rel_path(f) for f in target_files),
            "expected_workers": resolved_expected,
            "shard_total": shard_total,
        },
        "completeness": {
            "complete": overall_complete,
            "expected_workers": resolved_expected,
            "reported_workers": reported_workers,
            "complete_workers": complete_workers,
            "partial_workers": sorted(partial_workers),
            "missing_workers": sorted(missing_workers),
            "failed_workers": sorted(failed_workers),
            "malformed_reports": list(malformed_reports),
            "warnings": warnings,
        },
        "summary": {
            "wall_seconds": wall_total,
            "worker_wall_sum_seconds": worker_wall_sum,
            "max_worker_wall_seconds": max_worker_wall,
            "min_worker_wall_seconds": min_worker_wall,
            "idle_worker_seconds": idle_worker_seconds,
            "idle_ratio": idle_ratio,
            "collection_seconds_sum": _round_sec(collection_sum),
            "collection_seconds_max": _round_sec(collection_max),
            "test_setup_seconds_sum": _round_sec(setup_sum),
            "test_call_seconds_sum": _round_sec(call_sum),
            "test_teardown_seconds_sum": _round_sec(teardown_sum),
            "test_total_seconds_sum": _round_sec(total_sum),
            "collected_count": collected_count,
            "deselected_count": deselected_count,
            "recorded_test_count": len(all_tests),
            "file_count": len(files_sorted),
            "status_counts": status_counts,
            "collection_error_count": collection_error_count,
        },
        "fallback_policy": fallback_policy,
        "workers": worker_summaries,
        "files": files_sorted,
        "tests": all_tests,
        "slowest_files": slowest_files,
        "slowest_tests": slowest_tests,
    }


def merge_worker_reports(
    expected_specs: Sequence[Mapping[str, Any]],
    *,
    run_id: str,
    mode: str = "local",
    overall_wall_seconds: float | None = None,
    marker_expr: str = "",
    keyword_expr: str = "",
    target_files: Sequence[str] = (),
    shard_total: int | None = None,
    root: Path = ROOT,
    include_git: bool = True,
) -> dict[str, Any]:
    """Merge per-worker reports once, recovering journals on crash and flagging missing/malformed reports.

    Each item in ``expected_specs`` is a dict with:
    - ``worker_id`` (str)
    - ``worker_index`` (int)
    - ``worker_total`` (int)
    - ``report_path`` (Path | str)
    - ``journal_path`` (Path | str | None, optional)
    - ``assigned_files`` (Sequence[str], optional)
    - ``shard`` (int | None, optional)
    - ``shard_total`` (int | None, optional)
    - ``parent_wall_seconds`` (float | None, optional)
    - ``parent_exit_code`` (int | None, optional)
    - ``parent_error`` (str | None, optional)
    """
    payloads: list[dict[str, Any]] = []
    malformed: list[dict[str, str]] = []

    for spec in expected_specs:
        wid = str(spec["worker_id"])
        widx = int(spec["worker_index"])
        wtotal = int(spec["worker_total"])
        shard = spec.get("shard")
        s_total = spec.get("shard_total", shard_total)
        assigned = list(spec.get("assigned_files") or ())
        report_path = Path(spec["report_path"])
        journal_path = Path(spec["journal_path"]) if spec.get("journal_path") else None
        parent_wall = spec.get("parent_wall_seconds")
        parent_rc = spec.get("parent_exit_code")
        parent_err = spec.get("parent_error")

        loaded: dict[str, Any] | None = None
        load_err: str | None = None

        if report_path.is_file():
            try:
                raw = json.loads(report_path.read_text(encoding="utf-8"))
                loaded = _validate_worker_payload(raw)
            except (OSError, json.JSONDecodeError, TimingFormatError) as exc:
                load_err = str(exc)
                malformed.append({"path": str(report_path), "worker_id": wid, "error": load_err})

        if loaded is not None:
            if parent_wall is not None and float(parent_wall) > 0:
                loaded["wall_seconds"] = _round_sec(parent_wall)
            if parent_rc is not None and loaded.get("exit_code") is None:
                loaded["exit_code"] = int(parent_rc)
            if parent_err and not loaded.get("error"):
                loaded["error"] = str(parent_err)
                loaded["complete"] = False
                loaded["report_status"] = "partial"
            payloads.append(loaded)
            continue

        recovered = None
        if journal_path is not None:
            recovered = recover_worker_from_journal(
                journal_path,
                worker_id=wid,
                worker_index=widx,
                worker_total=wtotal,
                shard=shard,
                shard_total=s_total,
                assigned_files=assigned,
                wall_seconds=float(parent_wall or 0.0),
                exit_code=parent_rc,
                error=parent_err or load_err,
            )

        if recovered is not None:
            payloads.append(recovered)
        else:
            status = "malformed" if load_err is not None else "missing"
            err_msg = parent_err or load_err or f"Report file not found: {report_path.name}"
            payloads.append(
                _missing_worker_entry(
                    worker_id=wid,
                    worker_index=widx,
                    worker_total=wtotal,
                    shard=shard,
                    shard_total=s_total,
                    assigned_files=assigned,
                    wall_seconds=float(parent_wall or 0.0),
                    exit_code=parent_rc,
                    report_status=status,
                    error=err_msg,
                )
            )

    return _aggregate_merged_report(
        payloads,
        run_id=run_id,
        mode=mode,
        kind="merged",
        overall_wall_seconds=overall_wall_seconds,
        marker_expr=marker_expr,
        keyword_expr=keyword_expr,
        target_files=target_files,
        expected_workers=len(expected_specs),
        shard_total=shard_total,
        malformed_reports=malformed,
        root=root,
        include_git=include_git,
    )


def build_shard_report(
    worker_report: dict[str, Any],
    *,
    run_id: str,
    marker_expr: str = "",
    keyword_expr: str = "",
    root: Path = ROOT,
    include_git: bool = True,
) -> dict[str, Any]:
    """Wrap one --backend-shard worker report into a self-contained schema_version=1 shard report."""
    shard_total = worker_report.get("shard_total") or worker_report.get("worker_total")
    return _aggregate_merged_report(
        [worker_report],
        run_id=run_id,
        mode="shard",
        kind="shard",
        overall_wall_seconds=worker_report.get("wall_seconds"),
        marker_expr=marker_expr,
        keyword_expr=keyword_expr,
        target_files=worker_report.get("assigned_files") or (),
        expected_workers=1,
        shard_total=shard_total,
        root=root,
        include_git=include_git,
    )


def merge_report_files(
    input_paths: Sequence[Path | str],
    *,
    expected_workers: int | None = None,
    mode: str = "shard",
    run_id: str | None = None,
    root: Path = ROOT,
    include_git: bool = True,
) -> dict[str, Any]:
    """Merge standalone worker/shard timing JSON files (e.g. from CI shard jobs) once."""
    collected_workers: list[dict[str, Any]] = []
    malformed: list[dict[str, str]] = []
    inferred_shard_total: int | None = None
    marker_expr = ""
    keyword_expr = ""
    target_files: set[str] = set()

    for raw_path in input_paths:
        path = Path(raw_path)
        if not path.is_file():
            malformed.append({"path": str(path), "error": "file not found"})
            continue
        try:
            workers, envelope = _extract_workers_from_file(path)
        except (OSError, json.JSONDecodeError, TimingFormatError) as exc:
            malformed.append({"path": str(path), "error": str(exc)})
            continue
        if envelope is not None:
            sel = envelope.get("selection") or {}
            if not marker_expr and sel.get("marker_expr"):
                marker_expr = str(sel["marker_expr"])
            if not keyword_expr and sel.get("keyword_expr"):
                keyword_expr = str(sel["keyword_expr"])
            for f in sel.get("target_files") or ():
                target_files.add(_normalize_rel_path(str(f)))
            if inferred_shard_total is None and sel.get("shard_total") is not None:
                inferred_shard_total = int(sel["shard_total"])
        for w in workers:
            if inferred_shard_total is None and w.get("shard_total") is not None:
                inferred_shard_total = int(w["shard_total"])
            for f in w.get("assigned_files") or ():
                target_files.add(_normalize_rel_path(str(f)))
            collected_workers.append(w)

    resolved_expected = expected_workers
    if resolved_expected is None:
        if inferred_shard_total is not None:
            resolved_expected = inferred_shard_total
        else:
            totals = [int(w["worker_total"]) for w in collected_workers if w.get("worker_total")]
            resolved_expected = max(totals) if totals else len(collected_workers)

    seen_indices = {int(w.get("worker_index", 0) or 0) for w in collected_workers}
    for idx in range(1, resolved_expected + 1):
        if idx not in seen_indices:
            wid = f"shard-{idx}-of-{resolved_expected}" if mode == "shard" else f"worker-{idx}"
            collected_workers.append(
                _missing_worker_entry(
                    worker_id=wid,
                    worker_index=idx,
                    worker_total=resolved_expected,
                    shard=idx if mode == "shard" else None,
                    shard_total=resolved_expected if mode == "shard" else None,
                    report_status="missing",
                    error=f"No timing input provided for {wid}",
                )
            )

    return _aggregate_merged_report(
        collected_workers,
        run_id=run_id or generate_run_id(),
        mode=mode,
        kind="merged",
        marker_expr=marker_expr,
        keyword_expr=keyword_expr,
        target_files=sorted(target_files),
        expected_workers=resolved_expected,
        shard_total=resolved_expected if mode == "shard" else inferred_shard_total,
        malformed_reports=malformed,
        root=root,
        include_git=include_git,
    )


def load_timing_report(path: Path | str) -> dict[str, Any]:
    """Load and validate a schema_version=1 merged, shard, or weights timing JSON file."""
    target = Path(path)
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TimingFormatError(f"Unable to parse timing report {target}: {exc}") from exc
    if not isinstance(data, dict):
        raise TimingFormatError(f"Timing report {target} must be a JSON object")
    if data.get("schema_version") != TIMING_SCHEMA_VERSION:
        raise TimingFormatError(
            f"Unsupported timing schema_version {data.get('schema_version')!r}; expected {TIMING_SCHEMA_VERSION}"
        )
    if data.get("format") != TIMING_FORMAT:
        raise TimingFormatError(f"Unsupported timing format {data.get('format')!r}")
    kind = data.get("kind")
    if kind not in ("merged", "shard", WEIGHTS_KIND):
        raise TimingFormatError(
            f"Expected merged, shard, or {WEIGHTS_KIND} timing report, got kind={kind!r}"
        )
    if not isinstance(data.get("files"), dict):
        raise TimingFormatError("Timing report must contain a 'files' dict")
    if kind in ("merged", "shard") and not isinstance(data.get("tests"), list):
        raise TimingFormatError("Timing report must contain 'files' dict and 'tests' list")
    return data


def load_timing_report_safe(path: Path | str | None) -> tuple[dict[str, Any] | None, str | None]:
    """Load a timing report, returning (None, warning) instead of raising on missing/malformed data."""
    if path is None:
        return None, None
    try:
        return load_timing_report(path), None
    except TimingFormatError as exc:
        return None, str(exc)


def extract_selected_nodeids(report: Mapping[str, Any]) -> list[str]:
    """Return sorted unique selected test node IDs (recorded + missing from interrupted workers)."""
    nodeids: set[str] = set()
    for test in report.get("tests") or ():
        if isinstance(test, Mapping) and test.get("nodeid"):
            nodeids.add(str(test["nodeid"]))
    for worker in report.get("workers") or ():
        if isinstance(worker, Mapping):
            for nid in worker.get("missing_nodeids") or ():
                nodeids.add(str(nid))
    return sorted(nodeids)


def resolve_file_weights(
    file_paths: Sequence[str],
    report: Mapping[str, Any] | None = None,
    *,
    item_counts: Mapping[str, int] | None = None,
    subprocess_counts: Mapping[str, int] | None = None,
) -> tuple[dict[str, int], dict[str, dict[str, Any]]]:
    """Compute deterministic positive integer millisecond weights for every file path.

    See module docstring for the documented fallback hierarchy. Safe against missing,
    stale, partial, or malformed file entries inside ``report``.
    """
    unique_files = sorted({_normalize_rel_path(p) for p in file_paths if str(p).strip()})
    raw_files = report.get("files") if isinstance(report, Mapping) and isinstance(report.get("files"), Mapping) else {}
    normalized_files: dict[str, Mapping[str, Any]] = {}
    for k, v in raw_files.items():
        if isinstance(v, Mapping):
            normalized_files[_normalize_rel_path(str(k))] = v

    policy = compute_fallback_policy(normalized_files)
    obs_file_median = policy["observed_median_file_seconds"]
    obs_item_median = policy["observed_median_item_seconds"]

    norm_item_counts: dict[str, int] = {}
    if item_counts is not None:
        for k, v in item_counts.items():
            if _is_positive_int(v):
                norm_item_counts[_normalize_rel_path(str(k))] = v

    norm_sub_counts: dict[str, int] = {}
    if subprocess_counts is not None:
        for k, v in subprocess_counts.items():
            if _is_positive_int(v):
                norm_sub_counts[_normalize_rel_path(str(k))] = v

    weights: dict[str, int] = {}
    details: dict[str, dict[str, Any]] = {}

    for rel in unique_files:
        item_n = norm_item_counts.get(rel)
        sub_n = norm_sub_counts.get(rel, 0)

        # Compute deterministic unmeasured fallback for this file.
        if item_n is not None:
            per_item = max(MIN_WEIGHT_SECONDS, obs_item_median) if obs_item_median is not None else DEFAULT_ITEM_FALLBACK_SECONDS
            fallback_s = item_n * per_item + sub_n * DEFAULT_SUBPROCESS_EXTRA_SECONDS
            fallback_source = "fallback_item_rate"
        elif obs_file_median is not None:
            fallback_s = max(MIN_WEIGHT_SECONDS, obs_file_median)
            fallback_source = "fallback_report_median"
        else:
            fallback_s = DEFAULT_UNMEASURED_FILE_SECONDS
            fallback_source = "fallback_default"

        entry = normalized_files.get(rel)
        observed_total = entry.get("total_seconds") if entry is not None else None
        has_valid_observed = entry is not None and _is_valid_duration(observed_total)

        if has_valid_observed and entry.get("complete", False) is True:
            chosen_s = max(MIN_WEIGHT_SECONDS, float(observed_total))
            source = "observed"
        elif has_valid_observed:
            chosen_s = max(MIN_WEIGHT_SECONDS, float(observed_total), fallback_s)
            source = "observed_partial_floored"
        else:
            chosen_s = max(MIN_WEIGHT_SECONDS, fallback_s)
            source = fallback_source

        weight_ms = max(MIN_WEIGHT_MS, int(round(chosen_s * 1000)))
        weights[rel] = weight_ms
        details[rel] = {
            "weight_ms": weight_ms,
            "seconds": _round_sec(chosen_s),
            "source": source,
        }

    return weights, details


def _extract_file_entries_from_report(path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Extract normalized per-file timing entries and provenance metadata from any v1 timing JSON."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TimingFormatError(f"{path}: timing file must contain a JSON object")
    if raw.get("schema_version") != TIMING_SCHEMA_VERSION:
        raise TimingFormatError(
            f"{path}: unsupported schema_version {raw.get('schema_version')!r}; expected {TIMING_SCHEMA_VERSION}"
        )
    if raw.get("format") != TIMING_FORMAT:
        raise TimingFormatError(f"{path}: unsupported format {raw.get('format')!r}")

    kind = raw.get("kind")
    entries: dict[str, dict[str, Any]] = {}
    if kind == "worker":
        worker = _validate_worker_payload(raw)
        is_complete = bool(worker.get("complete", False))
        missing_files = {
            _normalize_rel_path(str(nid).split("::", 1)[0])
            for nid in (worker.get("missing_nodeids") or ())
        }
        in_prog = worker.get("in_progress_nodeid")
        if in_prog:
            missing_files.add(_normalize_rel_path(str(in_prog).split("::", 1)[0]))
        for test in worker.get("tests") or ():
            if not isinstance(test, Mapping) or not test.get("file"):
                continue
            rel = _normalize_rel_path(str(test["file"]))
            rec = entries.setdefault(
                rel,
                {
                    "complete": is_complete and (rel not in missing_files),
                    "test_count": 0,
                    "total_seconds": 0.0,
                },
            )
            rec["test_count"] += 1
            total = test.get("total", 0.0)
            if _is_valid_duration(total):
                rec["total_seconds"] += float(total)
        for rec in entries.values():
            rec["total_seconds"] = _round_sec(rec["total_seconds"])
    elif kind in ("merged", "shard", WEIGHTS_KIND):
        raw_files = raw.get("files")
        if not isinstance(raw_files, dict):
            raise TimingFormatError(f"{path}: '{kind}' report must contain a 'files' dict")
        for file_key, rec in raw_files.items():
            if not isinstance(rec, Mapping):
                continue
            total = rec.get("total_seconds")
            if not _is_valid_duration(total):
                continue
            rel = _normalize_rel_path(str(file_key))
            count = rec.get("test_count", 0)
            entry: dict[str, Any] = {
                "complete": bool(rec.get("complete", False) is True),
                "test_count": int(count) if _is_positive_int(count) else 0,
                "total_seconds": _round_sec(float(total)),
            }
            if isinstance(rec.get("source"), str) and rec["source"].strip():
                entry["source"] = rec["source"].strip()
            entries[rel] = entry
    else:
        raise TimingFormatError(f"{path}: unknown timing report kind {kind!r}")

    meta: dict[str, Any] = {
        "file_count": len(entries),
        "kind": str(kind),
    }
    if raw.get("run_id"):
        meta["run_id"] = str(raw["run_id"])
    if isinstance(raw.get("completeness"), Mapping) and "complete" in raw["completeness"]:
        meta["complete"] = bool(raw["completeness"]["complete"])
    elif kind == "worker":
        meta["complete"] = bool(raw.get("complete", False))
    return entries, meta


def _display_source_path(path: Path, *, root: Path) -> str:
    resolved = path.resolve()
    root_resolved = root.resolve()
    try:
        return resolved.relative_to(root_resolved).as_posix()
    except ValueError:
        return resolved.name


def export_timing_weights(
    input_paths: Sequence[Path | str],
    *,
    base_path: Path | str | None = None,
    baseline_entries: Mapping[str, Mapping[str, Any]] | None = None,
    prune_missing_under: Path | None = None,
    notes: str | None = None,
    generated_at: str | None = None,
    root: Path = ROOT,
    include_git: bool = True,
) -> dict[str, Any]:
    """Export a deterministic schema_version=1 file-level weights JSON for local + CI scheduling.

    Combines one or more observed timing reports (merged, shard, worker, or weights) with
    optional ``base_path`` (preserving unmeasured prior files while replacing freshly measured
    ones) and optional ``baseline_entries`` (documented fallback seeds when no full timed run
    has covered a file yet). Multiple complete observations for the same file in ``input_paths``
    are aggregated via median duration.
    """
    files_out: dict[str, dict[str, Any]] = {}
    sources: list[dict[str, Any]] = []

    if base_path is not None:
        base_target = Path(base_path)
        base_entries, base_meta = _extract_file_entries_from_report(base_target)
        for rel, rec in base_entries.items():
            files_out[rel] = {
                "complete": bool(rec.get("complete", False)),
                "source": str(rec.get("source") or "base_weights"),
                "test_count": int(rec.get("test_count", 0)),
                "total_seconds": _round_sec(rec["total_seconds"]),
            }
        sources.append(
            {
                "kind": base_meta["kind"],
                "file_count": base_meta["file_count"],
                "role": "base",
                "source": _display_source_path(base_target, root=root),
            }
        )

    complete_obs: dict[str, list[tuple[float, int]]] = {}
    partial_obs: dict[str, list[tuple[float, int]]] = {}
    for raw_in in input_paths:
        in_path = Path(raw_in)
        entries, meta = _extract_file_entries_from_report(in_path)
        src_record: dict[str, Any] = {
            "file_count": meta["file_count"],
            "kind": meta["kind"],
            "source": _display_source_path(in_path, root=root),
        }
        if "run_id" in meta:
            src_record["run_id"] = meta["run_id"]
        if "complete" in meta:
            src_record["complete"] = meta["complete"]
        sources.append(src_record)

        for rel, rec in entries.items():
            bucket = complete_obs if rec["complete"] else partial_obs
            bucket.setdefault(rel, []).append((float(rec["total_seconds"]), int(rec["test_count"])))

    for rel in sorted(set(complete_obs) | set(partial_obs)):
        if rel in complete_obs:
            samples = complete_obs[rel]
            med_total = _round_sec(median(val for val, _cnt in samples))
            counts = [cnt for _val, cnt in samples if cnt > 0]
            files_out[rel] = {
                "complete": True,
                "samples": len(samples),
                "source": "measured_report",
                "test_count": counts[-1] if counts else 0,
                "total_seconds": med_total,
            }
        else:
            existing = files_out.get(rel)
            if existing is not None and existing.get("complete") is True:
                continue
            samples = partial_obs[rel]
            max_total = _round_sec(max(val for val, _cnt in samples))
            counts = [cnt for _val, cnt in samples if cnt > 0]
            files_out[rel] = {
                "complete": False,
                "samples": len(samples),
                "source": "measured_partial",
                "test_count": max(counts) if counts else 0,
                "total_seconds": max_total,
            }

    if baseline_entries:
        applied_baseline = 0
        for raw_rel, rec in sorted(baseline_entries.items()):
            rel = _normalize_rel_path(str(raw_rel))
            if rel in files_out:
                continue
            total = rec.get("total_seconds")
            if not _is_valid_duration(total):
                continue
            count = rec.get("test_count", 0)
            entry_out: dict[str, Any] = {
                "complete": bool(rec.get("complete", True)),
                "source": str(rec.get("source") or "baseline_doc"),
                "test_count": int(count) if _is_positive_int(count) else 0,
                "total_seconds": _round_sec(float(total)),
            }
            if isinstance(rec.get("note"), str) and rec["note"].strip():
                entry_out["note"] = rec["note"].strip()
            files_out[rel] = entry_out
            applied_baseline += 1
        if applied_baseline:
            sources.append(
                {
                    "file_count": applied_baseline,
                    "kind": "baseline_doc",
                    "source": "docs/restructuring/baseline.md",
                }
            )

    if prune_missing_under is not None:
        base_dir = Path(prune_missing_under)
        files_out = {rel: rec for rel, rec in files_out.items() if (base_dir / rel).is_file()}

    files_sorted = {rel: files_out[rel] for rel in sorted(files_out)}
    fallback_policy = compute_fallback_policy(files_sorted)
    git_rev = _read_git_head(root) if include_git else None
    complete_count = sum(1 for rec in files_sorted.values() if rec.get("complete") is True)

    provenance: dict[str, Any] = {
        "complete_file_count": complete_count,
        "file_count": len(files_sorted),
        "git_revision": git_rev,
        "sources": sources,
    }
    if notes:
        provenance["notes"] = notes

    return {
        "fallback_policy": fallback_policy,
        "files": files_sorted,
        "format": TIMING_FORMAT,
        "generated_at": generated_at or _utc_now_iso(),
        "kind": WEIGHTS_KIND,
        "provenance": provenance,
        "schema_version": TIMING_SCHEMA_VERSION,
    }


def format_timing_summary(
    report: Mapping[str, Any],
    *,
    output_path: Path | str | None = None,
    top_files: int = 8,
    top_tests: int = 8,
) -> str:
    """Format a compact, high-signal terminal summary (including missing/partial warnings)."""
    if report.get("kind") == WEIGHTS_KIND:
        files_map = report.get("files") or {}
        prov = report.get("provenance") or {}
        policy = report.get("fallback_policy") or {}
        lines = ["--- Backend test timing weights summary ---"]
        if output_path is not None:
            lines.append(f"  Weights: {output_path} (schema v{report.get('schema_version')}, files={len(files_map)})")
        else:
            lines.append(f"  Weights: schema v{report.get('schema_version')}, files={len(files_map)}")
        lines.append(
            "  Complete: {comp}/{total} | Observed median file: {fmed} | Observed median item: {imed}".format(
                comp=int(prov.get("complete_file_count", sum(1 for r in files_map.values() if isinstance(r, Mapping) and r.get("complete") is True))),
                total=len(files_map),
                fmed=f"{float(policy['observed_median_file_seconds']):.3f}s" if policy.get("observed_median_file_seconds") is not None else "n/a",
                imed=f"{float(policy['observed_median_item_seconds']):.3f}s" if policy.get("observed_median_item_seconds") is not None else "n/a",
            )
        )
        ranked = sorted(
            (
                (str(rel), rec)
                for rel, rec in files_map.items()
                if isinstance(rec, Mapping) and _is_valid_duration(rec.get("total_seconds"))
            ),
            key=lambda kv: (-float(kv[1]["total_seconds"]), kv[0]),
        )[:top_files]
        if ranked:
            lines.append("  Slowest files:")
            for rel, rec in ranked:
                tag = "" if rec.get("complete") is True else " [PARTIAL]"
                src = rec.get("source") or "observed"
                lines.append(
                    f"    {float(rec['total_seconds']):7.3f}s  ({int(rec.get('test_count', 0)):3d} tests, {src}){tag}  {rel}"
                )
        return "\n".join(lines)

    summary = report.get("summary") or {}
    comp = report.get("completeness") or {}
    counts = summary.get("status_counts") or {}
    lines: list[str] = ["--- Backend test timing summary ---"]
    if output_path is not None:
        lines.append(f"  Report: {output_path} (schema v{report.get('schema_version')}, run_id={report.get('run_id')})")
    else:
        lines.append(f"  Run: {report.get('run_id')} (schema v{report.get('schema_version')}, mode={report.get('mode')})")

    lines.append(
        "  Wall: {wall:.2f}s | Worker sum: {wsum:.2f}s | Idle: {idle:.2f}s ({ratio:.1%}) | "
        "Collection max/sum: {cmax:.2f}s/{csum:.2f}s".format(
            wall=float(summary.get("wall_seconds", 0.0)),
            wsum=float(summary.get("worker_wall_sum_seconds", 0.0)),
            idle=float(summary.get("idle_worker_seconds", 0.0)),
            ratio=float(summary.get("idle_ratio", 0.0)),
            cmax=float(summary.get("collection_seconds_max", 0.0)),
            csum=float(summary.get("collection_seconds_sum", 0.0)),
        )
    )
    lines.append(
        "  Tests: {rec}/{col} recorded across {files} file(s) "
        "(passed={p}, failed={f}, skipped={s}, xfailed={xf}, xpassed={xp}, error={e}) | "
        "Phases setup={su:.2f}s call={ca:.2f}s teardown={td:.2f}s".format(
            rec=int(summary.get("recorded_test_count", 0)),
            col=int(summary.get("collected_count", 0)),
            files=int(summary.get("file_count", 0)),
            p=int(counts.get("passed", 0)),
            f=int(counts.get("failed", 0)),
            s=int(counts.get("skipped", 0)),
            xf=int(counts.get("xfailed", 0)),
            xp=int(counts.get("xpassed", 0)),
            e=int(counts.get("error", 0)),
            su=float(summary.get("test_setup_seconds_sum", 0.0)),
            ca=float(summary.get("test_call_seconds_sum", 0.0)),
            td=float(summary.get("test_teardown_seconds_sum", 0.0)),
        )
    )

    if not comp.get("complete", False):
        lines.append(
            "  WARNING: INCOMPLETE TIMING REPORT "
            f"(complete={comp.get('complete_workers')}/{comp.get('expected_workers')}, "
            f"partial={comp.get('partial_workers') or []}, "
            f"missing={comp.get('missing_workers') or []})"
        )
    for warning in comp.get("warnings") or ():
        lines.append(f"  WARNING: {warning}")

    slow_files = list(report.get("slowest_files") or ())[:top_files]
    if slow_files:
        lines.append("  Slowest files:")
        for item in slow_files:
            tag = "" if item.get("complete", True) else " [PARTIAL]"
            lines.append(
                f"    {float(item['total_seconds']):7.3f}s  ({int(item['test_count']):3d} tests, {item['worker']}){tag}  {item['file']}"
            )

    slow_tests = list(report.get("slowest_tests") or ())[:top_tests]
    if slow_tests:
        lines.append("  Slowest tests:")
        for item in slow_tests:
            lines.append(
                f"    {float(item['total']):7.3f}s  "
                f"[s={float(item['setup']):.3f} c={float(item['call']):.3f} t={float(item['teardown']):.3f} {item['status']}]  "
                f"{item['nodeid']}"
            )
    return "\n".join(lines)


def run_worker_pytest(
    *,
    pytest_args: Sequence[str],
    output_path: Path | None = None,
    worker_id: str = "worker-1",
    worker_index: int = 1,
    worker_total: int = 1,
    shard: int | None = None,
    shard_total: int | None = None,
    assigned_files: Sequence[str] = (),
    journal_path: Path | None = None,
    use_file_filter: bool = False,
    record_timings: bool = True,
) -> int:
    """Execute pytest in-process with optional BackendFileFilter and TimingRecorderPlugin."""
    import pytest

    # Keep sys.path identical to `python -m pytest` run from engine-backend/: remove scripts/
    # so test imports never accidentally shadow backend modules with repo scripts.
    scripts_resolved = str(SCRIPTS_DIR.resolve())
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != scripts_resolved]

    plugins: list[Any] = []
    if use_file_filter:
        plugins.append(BackendFileFilter(assigned_files))

    if not record_timings:
        try:
            return int(pytest.main(list(pytest_args), plugins=plugins))
        except SystemExit as exc:
            code = exc.code
            return int(code) if isinstance(code, int) else 1

    if output_path is None:
        raise ValueError("output_path is required when record_timings=True")

    recorder = TimingRecorderPlugin(
        worker_id=worker_id,
        worker_index=worker_index,
        worker_total=worker_total,
        shard=shard,
        shard_total=shard_total,
        assigned_files=assigned_files,
        journal_path=journal_path,
    )
    plugins.append(recorder)
    started = time.monotonic()
    exit_code: int = 1
    caught_error: str | None = None
    try:
        exit_code = int(pytest.main(list(pytest_args), plugins=plugins))
    except SystemExit as exc:
        code = exc.code
        exit_code = int(code) if isinstance(code, int) else 1
    except BaseException as exc:
        caught_error = f"{type(exc).__name__}: {exc}"
        exit_code = 2 if isinstance(exc, KeyboardInterrupt) else 3
        raise
    finally:
        wall = time.monotonic() - started
        report = recorder.build_worker_report(
            wall_seconds=wall,
            exit_code=exit_code,
            error=caught_error,
        )
        write_json_atomic(output_path, report)
        # Clean up incremental journal only when the final report is complete.
        if report["complete"] and journal_path is not None:
            try:
                Path(journal_path).unlink(missing_ok=True)
            except OSError:
                pass
    return exit_code


def _cmd_run_worker(args: argparse.Namespace) -> int:
    config_data: dict[str, Any] = {}
    if args.config:
        config_data = json.loads(Path(args.config).read_text(encoding="utf-8"))

    record_timings = bool(config_data.get("record_timings", True)) and not bool(getattr(args, "no_timings", False))
    use_file_filter = bool(config_data.get("use_file_filter", False)) or bool(getattr(args, "use_file_filter", False))
    output_raw = args.output or config_data.get("output_path")
    output_path = Path(output_raw) if output_raw else None
    journal_raw = args.journal or config_data.get("journal_path")
    journal_path = Path(journal_raw) if journal_raw else None
    worker_id = str(args.worker_id or config_data.get("worker_id", "worker-1"))
    worker_index = int(args.worker_index if args.worker_index is not None else config_data.get("worker_index", 1))
    worker_total = int(args.worker_total if args.worker_total is not None else config_data.get("worker_total", 1))
    shard = args.shard if args.shard is not None else config_data.get("shard")
    shard_total = args.shard_total if args.shard_total is not None else config_data.get("shard_total")
    assigned_files = list(config_data.get("assigned_files") or ())
    if args.assigned_file:
        assigned_files.extend(args.assigned_file)

    pytest_args = list(config_data.get("pytest_args") or ())
    extra = list(args.pytest_args or ())
    if extra and extra[0] == "--":
        extra = extra[1:]
    pytest_args.extend(extra)

    return run_worker_pytest(
        pytest_args=pytest_args,
        output_path=output_path,
        worker_id=worker_id,
        worker_index=worker_index,
        worker_total=worker_total,
        shard=shard,
        shard_total=shard_total,
        assigned_files=assigned_files,
        journal_path=journal_path,
        use_file_filter=use_file_filter,
        record_timings=record_timings,
    )


def _cmd_merge(args: argparse.Namespace) -> int:
    merged = merge_report_files(
        args.inputs,
        expected_workers=args.expected_workers,
        mode=args.mode,
        run_id=args.run_id,
    )
    out = Path(args.output)
    write_json_atomic(out, merged)
    print(format_timing_summary(merged, output_path=out), flush=True)
    if args.strict_complete and not merged["completeness"]["complete"]:
        return 1
    return 0


def _cmd_export_weights(args: argparse.Namespace) -> int:
    prune_dir = Path(args.prune_missing_under).resolve() if args.prune_missing_under else (BACKEND if args.prune_missing else None)
    payload = export_timing_weights(
        args.inputs,
        base_path=args.base,
        prune_missing_under=prune_dir,
        notes=args.notes,
        generated_at=args.generated_at,
    )
    out = Path(args.output)
    write_json_atomic(out, payload, sort_keys=True)
    print(format_timing_summary(payload, output_path=out), flush=True)
    return 0


def _cmd_summary(args: argparse.Namespace) -> int:
    report = load_timing_report(args.input)
    print(
        format_timing_summary(
            report,
            output_path=args.input,
            top_files=args.top_files,
            top_tests=args.top_tests,
        ),
        flush=True,
    )
    return 0


def build_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Backend test timing recorder, merger, and weights exporter.")
    sub = parser.add_subparsers(dest="command", required=True)

    rw = sub.add_parser("run-worker", help="Run pytest in-process with optional file filter and timing recorder")
    rw.add_argument("--config", help="JSON config file containing worker metadata and pytest_args")
    rw.add_argument("--output", help="Output path for worker JSON report")
    rw.add_argument("--journal", help="Path for incremental crash-recovery JSONL journal")
    rw.add_argument("--worker-id", help="Worker label (e.g. worker-1)")
    rw.add_argument("--worker-index", type=int, help="1-based worker index")
    rw.add_argument("--worker-total", type=int, help="Total worker count")
    rw.add_argument("--shard", type=int, help="Optional 1-based shard number")
    rw.add_argument("--shard-total", type=int, help="Optional total shard count")
    rw.add_argument("--assigned-file", action="append", help="Assigned backend-relative test file")
    rw.add_argument("--use-file-filter", action="store_true", help="Collect via bare scan + BackendFileFilter instead of explicit CLI file paths")
    rw.add_argument("--no-timings", action="store_true", help="Run without TimingRecorderPlugin (file-filter-only mode)")
    rw.add_argument("pytest_args", nargs=argparse.REMAINDER, help="Pytest arguments (after --)")
    rw.set_defaults(func=_cmd_run_worker)

    mg = sub.add_parser("merge", help="Merge shard or worker timing reports into one versioned JSON")
    mg.add_argument("inputs", nargs="+", help="Worker or shard timing JSON files")
    mg.add_argument("--output", required=True, help="Output path for merged timing JSON")
    mg.add_argument("--expected-workers", type=int, help="Expected total worker/shard count")
    mg.add_argument("--mode", choices=("local", "shard"), default="shard", help="Run mode")
    mg.add_argument("--run-id", help="Explicit run ID for merged output")
    mg.add_argument("--strict-complete", action="store_true", help="Exit non-zero if any worker report is missing/partial/malformed")
    mg.set_defaults(func=_cmd_merge)

    ew = sub.add_parser("export-weights", help="Export deterministic schema v1 timing weights JSON for local + CI scheduling")
    ew.add_argument("inputs", nargs="+", help="Timing report JSON files (merged, shard, worker, or weights)")
    ew.add_argument("--output", default=str(DEFAULT_WEIGHTS_PATH), help="Output weights JSON path (default: scripts/backend_test_timings.json)")
    ew.add_argument("--base", help="Optional existing weights JSON to update incrementally")
    ew.add_argument("--prune-missing", action="store_true", help="Drop weight entries whose files no longer exist under engine-backend/")
    ew.add_argument("--prune-missing-under", help="Drop weight entries missing under a custom backend directory")
    ew.add_argument("--notes", help="Optional provenance note to record in the exported file")
    ew.add_argument("--generated-at", help="Optional fixed ISO-8601 timestamp for reproducible exports")
    ew.set_defaults(func=_cmd_export_weights)

    sm = sub.add_parser("summary", help="Print human-readable summary for a timing or weights JSON report")
    sm.add_argument("input", help="Path to a schema_version=1 timing or weights JSON report")
    sm.add_argument("--top-files", type=int, default=10, help="Number of slowest files to print")
    sm.add_argument("--top-tests", type=int, default=15, help="Number of slowest tests to print")
    sm.set_defaults(func=_cmd_summary)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_cli_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
