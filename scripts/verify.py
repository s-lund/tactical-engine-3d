"""Root verification; supports targeted scopes, changed-file routing, and parallel pytest."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import chdir
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
from threading import Lock
import time

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent
FRONTEND = ROOT / "map-visualizer"
BACKEND = ROOT / "engine-backend"
TESTS_DIR = BACKEND / "tests"
DEFAULT_TIMINGS_WEIGHTS = SCRIPTS_DIR / "backend_test_timings.json"
FILE_FILTER_THRESHOLD = 8
_UNSET = object()

if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from suite_registry import (  # noqa: E402
    ALL_SCOPES,
    ALL_SCOPES_WITH_BROWSER,
    ALL_SCOPES_WITH_OPTIONAL,
    BROWSER_QA_COMMAND,
    DOMAIN_SUITES,
    GODOT_QA_COMMAND,
    GODOT_TIERS,
    LAYER_MARKERS,
    SUITE_ALIASES,
    TIER_SPECS,
    VERIFICATION_TIERS,
    assign_balanced_shards,
    classify_test_file,
    extract_domain_suites,
    extract_layer_suites,
    partition_backend_files,
    plan_changed_targets,
    resolve_suite_expression,
    select_domain_files,
    select_integration_files,
    select_quick_files,
)


def _load_test_timings():
    """Lazily load scripts/test_timings.py without mutating sys.path."""
    module_name = "tactical_test_timings"
    cached = sys.modules.get(module_name)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(module_name, SCRIPTS_DIR / "test_timings.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load timing helper from {SCRIPTS_DIR / 'test_timings.py'}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def verification_environment(scratch):
    return {"ENGINE_DATA_DIR": str(scratch / "engine-data"), "NEXT_TELEMETRY_DISABLED": "1"}


def _trylast(func):
    try:
        import pytest
        return pytest.hookimpl(trylast=True)(func)
    except ImportError:
        return func


def resolve_weights_path_arg(raw_arg, *, root=ROOT):
    """Resolve --timings-weights CLI argument to a Path or None (explicit fallback)."""
    if raw_arg is None:
        candidate = Path(root) / "scripts" / "backend_test_timings.json"
        return candidate.resolve() if (Path(root).resolve() == ROOT.resolve() or candidate.is_file()) else None
    text = str(raw_arg).strip()
    if text.lower() in {"", "none", "off", "false"}:
        return None
    candidate = Path(text)
    if candidate.is_absolute():
        return candidate.resolve()
    return (Path(root) / candidate).resolve()


class BackendFileShard:
    """Assign every collected test file to one deterministic balanced shard."""

    def __init__(self, number, total, *, timing_report=None, weights_path=_UNSET):
        self.number = number
        self.total = total
        self.weights_path = None
        self.weights_warning = None
        self.last_weights = {}
        self.last_weight_details = {}
        self.last_assignment = {}
        if timing_report is not None:
            self.timing_report = timing_report
        elif weights_path is None:
            self.timing_report = None
        else:
            resolved = DEFAULT_TIMINGS_WEIGHTS if weights_path is _UNSET else Path(weights_path)
            self.weights_path = resolved
            timings = _load_test_timings()
            self.timing_report, self.weights_warning = timings.load_timing_report_safe(resolved)

    @staticmethod
    def shard_weights(config, items, *, timing_report=None):
        item_counts = {}
        subprocess_counts = {}
        for item in items:
            path = item.path.relative_to(config.rootpath).as_posix()
            item_counts[path] = item_counts.get(path, 0) + 1
            if item.get_closest_marker("subprocess") is not None:
                subprocess_counts[path] = subprocess_counts.get(path, 0) + 1
        timings = _load_test_timings()
        weights, _details = timings.resolve_file_weights(
            sorted(item_counts),
            timing_report,
            item_counts=item_counts,
            subprocess_counts=subprocess_counts,
        )
        return weights

    @_trylast
    def pytest_collection_modifyitems(self, config, items):
        weights = self.shard_weights(config, items, timing_report=self.timing_report)
        assignment = assign_balanced_shards(weights, self.total)
        self.last_weights = weights
        self.last_assignment = assignment
        selected, deselected = [], []
        for item in items:
            path = item.path.relative_to(config.rootpath).as_posix()
            (selected if assignment[path] == self.number else deselected).append(item)
        if deselected:
            config.hook.pytest_deselected(items=deselected)
        items[:] = selected


def run_backend_shard(
    number,
    total,
    *,
    marker_expr=None,
    keyword_expr=None,
    timing_layout=None,
    weights_path=_UNSET,
    timing_report=None,
):
    import pytest

    # Each job has the same default collection and its own disposable saves.
    with tempfile.TemporaryDirectory(prefix="tactical-backend-verify-") as scratch, chdir(BACKEND):
        os.environ.update(verification_environment(Path(scratch)))
        pytest_args = ["-q", "--durations=15"]
        if marker_expr:
            pytest_args.extend(["-m", marker_expr])
        if keyword_expr:
            pytest_args.extend(["-k", keyword_expr])
        shard_plugin = BackendFileShard(
            number,
            total,
            timing_report=timing_report,
            weights_path=weights_path,
        )
        if shard_plugin.weights_warning:
            print(
                f"WARNING: timing weights fallback for shard {number}/{total}: {shard_plugin.weights_warning}",
                flush=True,
            )
        if timing_layout is None:
            return pytest.main(pytest_args, plugins=[shard_plugin])

        timings = _load_test_timings()
        timing_layout.workers_dir.mkdir(parents=True, exist_ok=True)
        worker_id = f"shard-{number}-of-{total}"
        worker_json = timing_layout.workers_dir / f"shard-{number:02d}-of-{total:02d}.json"
        journal_path = timing_layout.workers_dir / f"shard-{number:02d}-of-{total:02d}.events.jsonl"
        recorder = timings.TimingRecorderPlugin(
            worker_id=worker_id,
            worker_index=number,
            worker_total=total,
            shard=number,
            shard_total=total,
            journal_path=journal_path,
        )
        started = time.monotonic()
        exit_code = 1
        caught_error = None
        try:
            exit_code = int(pytest.main(pytest_args, plugins=[shard_plugin, recorder]))
        except SystemExit as exc:
            code = exc.code
            exit_code = int(code) if isinstance(code, int) else 1
        except BaseException as exc:
            caught_error = f"{type(exc).__name__}: {exc}"
            exit_code = 2 if isinstance(exc, KeyboardInterrupt) else 3
            raise
        finally:
            wall = time.monotonic() - started
            worker_report = recorder.build_worker_report(
                wall_seconds=wall,
                exit_code=exit_code,
                error=caught_error,
            )
            timings.write_json_atomic(worker_json, worker_report)
            shard_report = timings.build_shard_report(
                worker_report,
                run_id=timing_layout.run_id,
                marker_expr=marker_expr or "",
                keyword_expr=keyword_expr or "",
                root=ROOT,
            )
            timings.write_json_atomic(timing_layout.output_path, shard_report)
            if worker_report["complete"]:
                try:
                    journal_path.unlink(missing_ok=True)
                except OSError:
                    pass
            print(
                "\n" + timings.format_timing_summary(shard_report, output_path=timing_layout.output_path),
                flush=True,
            )
        return exit_code


def _split_csv(values):
    items = []
    for raw in values or ():
        for part in raw.split(","):
            token = part.strip()
            if token:
                items.append(token)
    return items


def resolve_backend_workers(workers_arg, *, file_count=None):
    """Return parallel backend pytest worker count (1 = sequential)."""
    raw = "auto" if workers_arg is None else str(workers_arg).strip().lower()
    if raw in {"0", "1", "off", "none", "false"}:
        return 1
    if raw == "auto":
        if file_count is not None and file_count <= 2:
            return 1
        cap = min(os.cpu_count() or 1, 24)
        if file_count is not None:
            cap = min(cap, file_count)
        return max(1, cap)
    try:
        requested = int(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid --workers value {workers_arg!r}; use a non-negative integer or 'auto'") from exc
    if requested <= 1:
        return 1
    if file_count is not None:
        return max(1, min(requested, file_count))
    return requested


def resolve_static_workers(workers_arg):
    """Return parallel worker count for independent static/frontend checks."""
    raw = "auto" if workers_arg is None else str(workers_arg).strip().lower()
    if raw in {"0", "1", "off", "none", "false"}:
        return 1
    if raw == "auto":
        return max(1, min(os.cpu_count() or 1, 8))
    try:
        requested = int(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid --workers value {workers_arg!r}; use a non-negative integer or 'auto'") from exc
    return max(1, min(requested, 8))


def _sha256_lf(path: Path, cache: dict[Path, str] | None = None) -> str:
    if cache is not None and path in cache:
        return cache[path]
    digest = hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
    if cache is not None:
        cache[path] = digest
    return digest


def verify_freeze_file(freeze_path: Path, *, root: Path = ROOT, digest_cache: dict[Path, str] | None = None) -> list[dict]:
    """In-process equivalent of scripts/adventure_candidates.py check-freeze."""
    root_resolved = root.resolve()
    manifest = json.loads(freeze_path.read_text(encoding="utf-8"))
    rows = manifest["generation_inputs"] if "generation_inputs" in manifest else manifest["files"]
    check_rows = list(rows)
    if "withheld_oracle" in manifest:
        check_rows.append(manifest["withheld_oracle"])
    if not rows or len({row["path"] for row in check_rows}) != len(check_rows):
        raise ValueError("Freeze must declare nonempty, unique file paths")
    for row in check_rows:
        target = (root_resolved / row["path"]).resolve()
        if not target.is_relative_to(root_resolved) or not target.is_file():
            raise ValueError(f"Freeze path missing or outside repository: {row['path']}")
        if _sha256_lf(target, digest_cache) != row["sha256_lf"]:
            raise ValueError(f"Frozen input changed: {row['path']}; review/version, do not refresh blindly")
    return rows


def verify_freeze_release(release_path: Path, *, root: Path = ROOT, digest_cache: dict[Path, str] | None = None) -> list[str]:
    """In-process equivalent of scripts/check_freeze_release.py."""
    root_resolved = root.resolve()
    release = json.loads(release_path.read_text(encoding="utf-8"))
    freeze_path = root_resolved / release["freeze"]
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    frozen = {row["path"]: row["sha256_lf"] for row in freeze["files"]}
    released = {row["path"]: row["sha256_lf"] for row in release["released"]}
    if not released or len(released) != len(release["released"]):
        raise ValueError("Release must name nonempty, unique paths")
    if "supersedes" in release:
        earlier = json.loads((root_resolved / release["supersedes"]).read_text(encoding="utf-8"))
        if earlier["freeze"] != release["freeze"] or any(
            released.get(row["path"]) != row["sha256_lf"] for row in earlier["released"]
        ):
            raise ValueError("Release must include the release it supersedes")
    for path, digest in released.items():
        if frozen.get(path) != digest:
            raise ValueError(f"Release does not match the frozen record: {path}")
    for path, digest in frozen.items():
        if path in released:
            continue
        target = (root_resolved / path).resolve()
        if not target.is_relative_to(root_resolved) or not target.is_file():
            raise ValueError(f"Freeze path missing or outside repository: {path}")
        if _sha256_lf(target, digest_cache) != digest:
            raise ValueError(f"Frozen input changed: {path}; review/version, do not refresh blindly")
    return sorted(released)


def eslint_cache_location(frontend_dir: Path = FRONTEND, modules_dir: Path | None = None) -> Path:
    """Return a config- and dependency-keyed ESLint cache path under node_modules/.cache."""
    modules = modules_dir if modules_dir is not None else frontend_dir / "node_modules"
    hasher = hashlib.sha256()
    for candidate in (
        *sorted(frontend_dir.glob("eslint.config.*")),
        frontend_dir / "package-lock.json",
        modules / "eslint/package.json",
    ):
        if candidate.is_file():
            hasher.update(candidate.name.encode("utf-8"))
            hasher.update(b"\0")
            hasher.update(candidate.read_bytes())
            hasher.update(b"\0")
    return modules / ".cache" / f"eslintcache-{hasher.hexdigest()[:12]}.json"


BROWSER_VERIFY_CASES: tuple[str, ...] = (
    "f4-lighting",
    "smoke",
    "move-and-settle",
    "initiative-ties",
    "keyboard-parity",
    "reliability-supplies",
    "f2-rewards",
    "f3-spells",
    "reliability-capacity",
)


def detect_changed_files(base_ref=None, *, root=ROOT):
    """Return repo-relative paths changed in the working tree (and since base_ref if given)."""
    paths = set()

    def _git_lines(args):
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]

    if base_ref and base_ref != "WORKTREE":
        paths.update(_git_lines(["diff", "--name-only", f"{base_ref}...HEAD"]))
    paths.update(_git_lines(["diff", "--name-only", "HEAD"]))
    paths.update(_git_lines(["ls-files", "--others", "--exclude-standard"]))
    return sorted(paths)


def build_backend_pytest_args(
    *,
    marker_expr="",
    keyword_expr="",
    backend_paths=(),
    durations=0,
):
    args = ["-q"]
    if durations > 0:
        args.append(f"--durations={durations}")
    if marker_expr:
        args.extend(["-m", marker_expr])
    if keyword_expr:
        args.extend(["-k", keyword_expr])
    args.extend(backend_paths)
    return args


def build_backend_pytest_command(
    *,
    python_exe=sys.executable,
    marker_expr="",
    keyword_expr="",
    backend_paths=(),
    durations=0,
):
    return [
        python_exe,
        "-m",
        "pytest",
        *build_backend_pytest_args(
            marker_expr=marker_expr,
            keyword_expr=keyword_expr,
            backend_paths=backend_paths,
            durations=durations,
        ),
    ]


def _combine_marker_expr(suite_expr, custom_expr):
    if suite_expr and custom_expr:
        return f"({suite_expr}) and ({custom_expr})"
    return suite_expr or custom_expr or ""


def resolve_plan(args, *, root=ROOT):
    """Resolve CLI arguments into a concrete execution plan dict."""
    valid_scopes = set(ALL_SCOPES_WITH_OPTIONAL) | {"all"}
    raw_scopes = _split_csv(args.scope)
    unknown_scopes = [s for s in raw_scopes if s not in valid_scopes]
    if unknown_scopes:
        raise ValueError(
            f"Unknown --scope value(s): {', '.join(unknown_scopes)}; "
            f"valid scopes: {', '.join((*ALL_SCOPES_WITH_OPTIONAL, 'all'))}"
        )

    tier = getattr(args, "tier", None)
    if tier is not None and tier not in TIER_SPECS:
        raise ValueError(
            f"Unknown --tier value {tier!r}; valid tiers: {', '.join(VERIFICATION_TIERS)}"
        )
    tier_spec = TIER_SPECS[tier] if tier is not None else None

    suites = _split_csv(args.backend_suite)
    user_suite_expr = resolve_suite_expression(suites) if suites else ""
    user_domains = extract_domain_suites(suites) if suites else ()
    user_layers = extract_layer_suites(suites) if suites else ()
    explicit_cli_paths = list(args.backend_paths or ())
    has_backend_filter = bool(user_suite_expr or args.backend_expr or args.backend_k or explicit_cli_paths)

    timing_enabled = bool(getattr(args, "timings", False) or getattr(args, "timings_out", None))

    if tier is not None and tier != "affected" and args.changed is not None:
        raise ValueError("--changed can only be combined with --tier affected (or used without --tier)")
    if args.without_backend and tier in {"quick", "integration", "full"}:
        raise ValueError(f"--without-backend cannot be combined with --tier {tier}")
    if args.without_backend and has_backend_filter:
        raise ValueError("--without-backend cannot be combined with --backend-suite/--backend-expr/--backend-k/--backend-paths")
    if args.without_backend and "backend" in raw_scopes:
        raise ValueError("--without-backend cannot be combined with --scope backend")
    if args.without_backend and timing_enabled:
        raise ValueError("--without-backend cannot be combined with --timings/--timings-out")

    def _expand_scopes(scope_tokens):
        if "all" in scope_tokens:
            expanded = list(ALL_SCOPES)
            for opt in ("browser", "godot"):
                if opt in scope_tokens:
                    expanded.append(opt)
            return expanded
        return [s for s in ALL_SCOPES_WITH_OPTIONAL if s in scope_tokens]

    backend_dir = root / "engine-backend"
    tests_dir = backend_dir / "tests"
    use_changed = (tier == "affected") or (args.changed is not None)

    changed_info = None
    selected_domains = user_domains
    changed_explicit_paths = ()
    tier_marker = ""

    if use_changed:
        base_ref = args.changed if args.changed is not None else "WORKTREE"
        changed_files = detect_changed_files(base_ref, root=root)
        changed_info = plan_changed_targets(changed_files, backend_dir=backend_dir)
        scopes = list(changed_info.scopes)
        if not user_domains and changed_info.backend_suites:
            selected_domains = changed_info.backend_suites
        if not explicit_cli_paths and changed_info.backend_paths:
            changed_explicit_paths = tuple(changed_info.backend_paths)
        if raw_scopes:
            expanded = _expand_scopes(raw_scopes)
            scopes = [s for s in ALL_SCOPES_WITH_OPTIONAL if s in set(scopes) | set(expanded)]
    elif tier == "quick":
        scopes = ["backend"]
        if raw_scopes:
            expanded = _expand_scopes(raw_scopes)
            scopes = [s for s in ALL_SCOPES_WITH_OPTIONAL if s in set(scopes) | set(expanded)]
    elif tier == "integration":
        scopes = ["backend"]
        tier_marker = "integration"
        if raw_scopes:
            expanded = _expand_scopes(raw_scopes)
            scopes = [s for s in ALL_SCOPES_WITH_OPTIONAL if s in set(scopes) | set(expanded)]
    elif tier == "full":
        scopes = list(ALL_SCOPES)
        if raw_scopes:
            expanded = _expand_scopes(raw_scopes)
            scopes = [s for s in ALL_SCOPES_WITH_OPTIONAL if s in set(scopes) | set(expanded)]
    elif raw_scopes:
        scopes = _expand_scopes(raw_scopes)
    elif has_backend_filter:
        scopes = ["backend"]
    else:
        scopes = list(ALL_SCOPES)

    if args.without_backend:
        scopes = [s for s in scopes if s != "backend"]
    if args.browser and "browser" not in scopes:
        scopes.append("browser")

    # Pre-select files before pytest collection so targeted and tiered runs avoid
    # importing/collecting unrelated test files across the full 327+ file directory.
    target_files = ()
    backend_paths = tuple(explicit_cli_paths)
    suite_expr = user_suite_expr

    if "backend" in scopes:
        if explicit_cli_paths:
            target_files = tuple(explicit_cli_paths)
            backend_paths = tuple(explicit_cli_paths)
        elif tier == "quick":
            target_files = tuple(select_quick_files(tests_dir, selected_domains))
            backend_paths = ()
        elif tier == "integration":
            target_files = tuple(select_integration_files(tests_dir, selected_domains))
            backend_paths = ()
        elif use_changed:
            if selected_domains and changed_explicit_paths:
                domain_files = select_domain_files(tests_dir, selected_domains)
                domain_file_set = set(domain_files)
                target_files = tuple(sorted(domain_file_set | set(changed_explicit_paths)))
                backend_paths = changed_explicit_paths
                if not user_domains:
                    if set(changed_explicit_paths).issubset(domain_file_set):
                        suite_expr = resolve_suite_expression((*selected_domains, *user_layers))
                    else:
                        # Cross-domain mixed diff: omit domain -m clause so explicit changed test
                        # files outside selected_domains are never deselected by pytest.
                        suite_expr = resolve_suite_expression(user_layers) if user_layers else ""
            elif changed_explicit_paths:
                target_files = changed_explicit_paths
                backend_paths = changed_explicit_paths
            elif selected_domains:
                target_files = tuple(select_domain_files(tests_dir, selected_domains))
                backend_paths = ()
                if not user_domains:
                    suite_expr = resolve_suite_expression((*selected_domains, *user_layers))
            else:
                target_files = tuple(select_domain_files(tests_dir))
                backend_paths = ()
        elif selected_domains:
            target_files = tuple(select_domain_files(tests_dir, selected_domains))
            backend_paths = ()
        else:
            target_files = tuple(select_domain_files(tests_dir))
            backend_paths = ()
    elif changed_explicit_paths:
        backend_paths = changed_explicit_paths

    base_expr = _combine_marker_expr(tier_marker, suite_expr)
    marker_expr = _combine_marker_expr(base_expr, args.backend_expr or "")

    workers = resolve_backend_workers(
        args.workers,
        file_count=len(target_files) if target_files else None,
    ) if "backend" in scopes else 1
    static_workers = resolve_static_workers(args.workers)

    timings_plan = None
    if timing_enabled and "backend" in scopes:
        timings_dir_raw = getattr(args, "timings_dir", None)
        timings_out_raw = getattr(args, "timings_out", None)
        timings_plan = {
            "timings_dir": str(Path(timings_dir_raw).resolve()) if timings_dir_raw else str((root / "tmp" / "timings").resolve()),
            "output_path": str(Path(timings_out_raw).resolve()) if timings_out_raw else None,
            "run_id": getattr(args, "timings_run_id", None),
        }

    tier_info = None
    if tier_spec is not None:
        tier_info = {
            "name": tier_spec.name,
            "summary": tier_spec.summary,
            "budget_label": tier_spec.budget_label,
            "budget_min_seconds": tier_spec.budget_min_seconds,
            "budget_max_seconds": tier_spec.budget_max_seconds,
            "browser_included": "browser" in scopes,
            "browser_command": BROWSER_QA_COMMAND,
        }

    timings_weights = resolve_weights_path_arg(getattr(args, "timings_weights", None), root=root)

    godot_tier = getattr(args, "godot_tier", None) or "headless"
    if godot_tier not in GODOT_TIERS:
        raise ValueError(
            f"Unknown --godot-tier value {godot_tier!r}; valid tiers: {', '.join(GODOT_TIERS)}"
        )
    godot_only = tuple(_split_csv(getattr(args, "godot_only", None)))

    return {
        "scopes": tuple(scopes),
        "selected_domains": tuple(selected_domains),
        "marker_expr": marker_expr,
        "keyword_expr": args.backend_k or "",
        "backend_paths": tuple(backend_paths),
        "target_files": target_files,
        "workers": workers,
        "static_workers": static_workers,
        "changed": changed_info,
        "timings": timings_plan,
        "timings_weights": str(timings_weights) if timings_weights is not None else None,
        "tier": tier,
        "tier_info": tier_info,
        "browser_separate": "browser" not in scopes,
        "godot_tier": godot_tier,
        "godot_only": godot_only,
    }


def _discover_backend_test_files(backend_dir):
    """Return backend-relative POSIX paths for all pytest-discoverable test files under tests/."""
    base = Path(backend_dir)
    tests_dir = base / "tests"
    if not tests_dir.is_dir():
        return set()
    found = set()
    for candidate in tests_dir.rglob("*.py"):
        if "__pycache__" in candidate.parts:
            continue
        name = candidate.name
        if name.startswith("test_") or name.endswith("_test.py"):
            found.add(candidate.relative_to(base).as_posix())
    return found


def _covers_all_backend_test_files(backend_dir, files):
    """True when `files` equals the complete set of test files under backend_dir/tests."""
    if not files:
        return False
    normalized = []
    for raw in files:
        text = str(raw).replace("\\", "/")
        if "::" in text:
            return False
        normalized.append(text)
    discovered = _discover_backend_test_files(backend_dir)
    return bool(discovered) and set(normalized) == discovered


def _can_use_file_filter(backend_dir, files, *, threshold=FILE_FILTER_THRESHOLD):
    """True when a worker bucket should use bare scan + BackendFileFilter instead of CLI file args."""
    if len(files) <= threshold:
        return False
    base = Path(backend_dir).resolve()
    tests_root = (base / "tests").resolve()
    if not tests_root.is_dir():
        return False
    for raw in files:
        text = str(raw).replace("\\", "/")
        if "::" in text or not text.endswith(".py"):
            return False
        resolved = (base / text).resolve()
        if not resolved.is_file() or not resolved.is_relative_to(tests_root):
            return False
    return True


def format_parallel_worker_summary(worker_results, weight_details, *, timing_enabled=False, top_files=5):
    """Format a concise worker idle-time and slowest-files summary for parallel backend runs."""
    if not worker_results:
        return ""
    ordered = sorted(worker_results, key=lambda r: r["worker_index"])
    worker_count = len(ordered)
    walls = [float(r["wall_seconds"]) for r in ordered]
    wall_sum = sum(walls)
    max_wall = max(walls)
    min_wall = min(walls)
    ideal_cap = worker_count * max_wall
    idle_seconds = max(0.0, ideal_cap - wall_sum) if worker_count > 1 else 0.0
    idle_ratio = (idle_seconds / ideal_cap) if (worker_count > 1 and ideal_cap > 0.0) else 0.0
    slowest_worker = max(ordered, key=lambda r: (float(r["wall_seconds"]), -int(r["worker_index"])))

    lines = [
        (
            f"  Worker balance: {worker_count} workers | max/min wall={max_wall:.1f}s/{min_wall:.1f}s | "
            f"sum={wall_sum:.1f}s | idle={idle_seconds:.1f}s ({idle_ratio:.1%}) | "
            f"slowest=worker-{slowest_worker['worker_index']} "
            f"({len(slowest_worker['files'])} file(s), {float(slowest_worker['wall_seconds']):.1f}s)"
        )
    ]

    if not timing_enabled:
        solo_wall_by_file = {}
        worker_by_file = {}
        for rec in ordered:
            wid = f"worker-{rec['worker_index']}"
            for rel in rec["files"]:
                norm = str(rel).replace("\\", "/")
                worker_by_file[norm] = wid
            if len(rec["files"]) == 1:
                solo_wall_by_file[str(rec["files"][0]).replace("\\", "/")] = float(rec["wall_seconds"])

        ranked = []
        for rel, wid in worker_by_file.items():
            detail = (weight_details or {}).get(rel) or {}
            sched_s = float(detail.get("seconds", 0.0))
            source = str(detail.get("source", "fallback"))
            solo_wall = solo_wall_by_file.get(rel)
            sort_s = solo_wall if solo_wall is not None else sched_s
            ranked.append((sort_s, rel, wid, solo_wall, sched_s, source))
        ranked.sort(key=lambda row: (-row[0], row[1]))
        if ranked:
            lines.append("  Slowest files (worker wall / scheduled weights; pass --timings for exact per-test times):")
            for _sort_s, rel, wid, solo_wall, sched_s, source in ranked[:top_files]:
                if solo_wall is not None:
                    detail_note = f"{wid} solo wall={solo_wall:.1f}s; sched={sched_s:.1f}s {source}"
                else:
                    detail_note = f"{wid}; sched={sched_s:.1f}s {source}"
                lines.append(f"    {_sort_s:6.1f}s  {rel} ({detail_note})")

    return "\n".join(lines)


def run_parallel_backend_pytest(
    target_files,
    *,
    marker_expr="",
    keyword_expr="",
    workers=1,
    scratch,
    base_env,
    timeout=2700,
    backend_dir=BACKEND,
    timing_layout=None,
    root=ROOT,
    weights_path=_UNSET,
    timing_report=None,
    on_worker_finished=None,
    print_lock=None,
):
    """Run backend pytest across 1 or more isolated parallel worker processes."""
    timings = _load_test_timings()
    loaded_report = timing_report
    weights_warning = None
    if loaded_report is None:
        if weights_path is _UNSET:
            candidate = Path(backend_dir).resolve().parent / "scripts" / "backend_test_timings.json"
            resolved_weights = candidate if candidate.is_file() else None
        else:
            resolved_weights = Path(weights_path) if weights_path is not None else None
        loaded_report, weights_warning = timings.load_timing_report_safe(resolved_weights)
    if weights_warning:
        print(f"WARNING: timing weights fallback: {weights_warning}", flush=True)

    file_weights, weight_details = timings.resolve_file_weights(target_files, loaded_report)
    buckets = partition_backend_files(
        backend_dir,
        target_files,
        workers,
        file_weights=file_weights,
    )
    if not buckets:
        print("No backend test files matched.", flush=True)
        return False

    total_workers = len(buckets)
    run_started = time.monotonic()

    def _prepare_worker_cmd(index, files):
        use_bare_all = total_workers == 1 and _covers_all_backend_test_files(backend_dir, files)
        use_filter = (not use_bare_all) and _can_use_file_filter(backend_dir, files)
        cli_paths = () if (use_bare_all or use_filter) else files
        # Workers share one folder. With a shared cache, one worker's short-lived
        # `pytest-cache-files-*` folder can vanish while another is collecting.
        cache_args = [] if total_workers == 1 else [
            "-o", f"cache_dir={Path(scratch).resolve() / 'pytest-cache' / f'worker-{index:02d}'}"
        ]

        if timing_layout is None:
            if not use_filter:
                return [*build_backend_pytest_command(
                    python_exe=sys.executable,
                    marker_expr=marker_expr,
                    keyword_expr=keyword_expr,
                    backend_paths=cli_paths,
                ), *cache_args], None
            filter_dir = Path(scratch) / "worker-filters"
            filter_dir.mkdir(parents=True, exist_ok=True)
            config_path = filter_dir / f"worker-{index:02d}.filter.json"
            pytest_args = build_backend_pytest_args(
                marker_expr=marker_expr,
                keyword_expr=keyword_expr,
                backend_paths=(),
            )
            timings.write_json_atomic(
                config_path,
                {
                    "worker_id": f"worker-{index}",
                    "worker_index": index,
                    "worker_total": total_workers,
                    "assigned_files": list(files),
                    "use_file_filter": True,
                    "record_timings": False,
                    "pytest_args": [*pytest_args, *cache_args],
                },
            )
            cmd = [
                sys.executable,
                str(SCRIPTS_DIR / "test_timings.py"),
                "run-worker",
                "--config",
                str(config_path),
            ]
            return cmd, None

        timing_layout.workers_dir.mkdir(parents=True, exist_ok=True)
        worker_id = f"worker-{index}"
        config_path = timing_layout.workers_dir / f"worker-{index:02d}.config.json"
        report_path = timing_layout.workers_dir / f"worker-{index:02d}.json"
        journal_path = timing_layout.workers_dir / f"worker-{index:02d}.events.jsonl"
        pytest_args = build_backend_pytest_args(
            marker_expr=marker_expr,
            keyword_expr=keyword_expr,
            backend_paths=cli_paths,
        )
        timings.write_json_atomic(
            config_path,
            {
                "worker_id": worker_id,
                "worker_index": index,
                "worker_total": total_workers,
                "shard": None,
                "shard_total": None,
                "assigned_files": list(files),
                "use_file_filter": use_filter,
                "record_timings": True,
                "output_path": str(report_path),
                "journal_path": str(journal_path),
                "pytest_args": [*pytest_args, *cache_args],
            },
        )
        cmd = [
            sys.executable,
            str(SCRIPTS_DIR / "test_timings.py"),
            "run-worker",
            "--config",
            str(config_path),
        ]
        spec = {
            "worker_id": worker_id,
            "worker_index": index,
            "worker_total": total_workers,
            "shard": None,
            "shard_total": None,
            "assigned_files": list(files),
            "report_path": report_path,
            "journal_path": journal_path,
        }
        return cmd, spec

    def _finalize_timings(worker_specs):
        if timing_layout is None:
            return
        merged = timings.merge_worker_reports(
            worker_specs,
            run_id=timing_layout.run_id,
            mode="local",
            overall_wall_seconds=time.monotonic() - run_started,
            marker_expr=marker_expr,
            keyword_expr=keyword_expr,
            target_files=target_files,
            root=root,
        )
        timings.write_json_atomic(timing_layout.output_path, merged)
        print(
            "\n" + timings.format_timing_summary(merged, output_path=timing_layout.output_path),
            flush=True,
        )

    if len(buckets) == 1:
        cmd, spec = _prepare_worker_cmd(1, buckets[0])
        if timing_layout is None:
            result = subprocess.run([str(arg) for arg in cmd], cwd=backend_dir, env=base_env, timeout=timeout)
            return result.returncode == 0
        started = time.monotonic()
        rc = 1
        err_msg = None
        try:
            result = subprocess.run([str(arg) for arg in cmd], cwd=backend_dir, env=base_env, timeout=timeout)
            rc = result.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            err_msg = str(exc)
            print(f"Worker 1 failed: {err_msg}", flush=True)
        elapsed = time.monotonic() - started
        spec["parent_wall_seconds"] = elapsed
        spec["parent_exit_code"] = rc
        spec["parent_error"] = err_msg
        _finalize_timings([spec])
        return rc == 0

    worker_specs_by_idx = {}
    worker_cmds = {}
    for idx, bucket in enumerate(buckets, start=1):
        cmd, spec = _prepare_worker_cmd(idx, bucket)
        worker_cmds[idx] = cmd
        if spec is not None:
            worker_specs_by_idx[idx] = spec

    def _run_bucket(index, files):
        worker_env = {**base_env, "ENGINE_DATA_DIR": str(Path(scratch) / f"engine-data-w{index}")}
        cmd = worker_cmds[index]
        started = time.monotonic()
        try:
            proc = subprocess.run(
                [str(arg) for arg in cmd],
                cwd=backend_dir,
                env=worker_env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return index, len(files), proc.returncode, time.monotonic() - started, proc.stdout, proc.stderr, None
        except (OSError, subprocess.TimeoutExpired) as exc:
            return index, len(files), 1, time.monotonic() - started, "", str(exc), str(exc)

    def _emit(msg):
        if print_lock is not None:
            with print_lock:
                print(msg, flush=True)
        else:
            print(msg, flush=True)

    failed_outputs = []
    worker_results = []
    any_ran = False
    completed_workers = 0
    with ThreadPoolExecutor(max_workers=total_workers) as pool:
        futures = [pool.submit(_run_bucket, idx, bucket) for idx, bucket in enumerate(buckets, start=1)]
        for future in as_completed(futures):
            idx, file_count, rc, elapsed, out, err, run_err = future.result()
            completed_workers += 1
            worker_results.append(
                {
                    "worker_index": idx,
                    "files": list(buckets[idx - 1]),
                    "wall_seconds": elapsed,
                    "exit_code": rc,
                }
            )
            if idx in worker_specs_by_idx:
                worker_specs_by_idx[idx]["parent_wall_seconds"] = elapsed
                worker_specs_by_idx[idx]["parent_exit_code"] = rc
                worker_specs_by_idx[idx]["parent_error"] = run_err
            lines = [line.strip() for line in out.splitlines() if line.strip()]
            summary = lines[-1] if lines else f"exit {rc}"
            if rc == 5:
                _emit(f"  [worker {idx}/{total_workers}] SKIP ({file_count} files, {elapsed:.1f}s): {summary}")
            else:
                any_ran = True
                status = "PASS" if rc == 0 else "FAIL"
                _emit(f"  [worker {idx}/{total_workers}] {status} ({file_count} files, {elapsed:.1f}s): {summary}")
                if rc != 0:
                    failed_outputs.append((idx, out, err))
            if on_worker_finished is not None:
                on_worker_finished(completed_workers, total_workers)

    balance_summary = format_parallel_worker_summary(
        worker_results,
        weight_details,
        timing_enabled=timing_layout is not None,
    )
    if balance_summary:
        _emit(balance_summary)

    for idx, out, err in sorted(failed_outputs):
        parts = [f"\n=== Worker {idx} failure output ==="]
        if out:
            parts.append(out.rstrip())
        if err:
            parts.append(err.rstrip())
        _emit("\n".join(parts))

    if timing_layout is not None:
        _finalize_timings([worker_specs_by_idx[i] for i in sorted(worker_specs_by_idx)])

    if not any_ran and not failed_outputs:
        _emit("FAIL: 0 backend tests collected across all workers")
        return False
    return not failed_outputs


def build_parser():
    suite_help = ", ".join((*DOMAIN_SUITES, *LAYER_MARKERS, *sorted(SUITE_ALIASES)))
    scope_help = ", ".join((*ALL_SCOPES_WITH_OPTIONAL, "all"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tier",
        choices=VERIFICATION_TIERS,
        default=None,
        help=(
            "Time-based verification tier: "
            "quick (5-15s curated core manifest across all 7 domains), "
            "affected (30-90s changed-file planner; optionally combine with --changed [BASE_REF]), "
            "integration (2-5m real storage/HTTP/replay/journey checks; browser QA separate), "
            "full (all backend tests + non-browser scopes; browser QA separate)"
        ),
    )
    parser.add_argument(
        "--browser",
        action="store_true",
        help="Also run the isolated Chromium smoke journeys (requires the qa group)",
    )
    parser.add_argument(
        "--scope",
        action="append",
        metavar="SCOPE[,SCOPE...]",
        help=f"Run only selected verification scope(s): {scope_help}",
    )
    parser.add_argument(
        "--godot-tier",
        choices=GODOT_TIERS,
        default="headless",
        help="Godot suite tier when --scope godot is selected (default: headless).",
    )
    parser.add_argument(
        "--godot-only",
        action="append",
        metavar="CHECK[,CHECK...]",
        help="Pass --only CHECK[,CHECK...] to game-godot/tests/run_all.py when --scope godot is selected.",
    )
    parser.add_argument(
        "--backend-suite",
        action="append",
        metavar="SUITE[,SUITE...]",
        help=f"Filter backend pytest by domain/layer suite(s): {suite_help}",
    )
    parser.add_argument(
        "--backend-expr",
        metavar="EXPR",
        help="Additional pytest -m marker expression for backend tests",
    )
    parser.add_argument(
        "--backend-k",
        metavar="EXPR",
        help="Pytest -k keyword expression for backend tests",
    )
    parser.add_argument(
        "--backend-paths",
        nargs="+",
        metavar="PATH",
        help="Explicit backend test path(s) relative to engine-backend/",
    )
    parser.add_argument(
        "--changed",
        nargs="?",
        const="WORKTREE",
        default=None,
        metavar="BASE_REF",
        help="Auto-select scopes and backend tests from git diff (working tree, or BASE_REF...HEAD + working tree)",
    )
    parser.add_argument(
        "-j",
        "--workers",
        default=None,
        metavar="N|auto|0",
        help="Parallel backend pytest worker processes (default: auto up to 8; 0/1 = serial)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the planned scopes, backend filter, and commands without running them",
    )
    parser.add_argument(
        "--timings",
        action="store_true",
        help="Opt-in backend test duration reporting under tmp/timings/<run-id>/",
    )
    parser.add_argument(
        "--timings-out",
        metavar="PATH",
        help="Write merged backend timing JSON (schema v1) to PATH (implies --timings)",
    )
    parser.add_argument(
        "--timings-dir",
        metavar="DIR",
        help="Base directory for per-run worker timing files (default: tmp/timings)",
    )
    parser.add_argument(
        "--timings-run-id",
        metavar="ID",
        help="Explicit run ID for per-run timing output directory (default: unique timestamp+pid+hex)",
    )
    parser.add_argument(
        "--timings-weights",
        metavar="PATH",
        help=(
            "Schema v1 timing/weights JSON used for duration-based worker and CI shard scheduling "
            "(default: scripts/backend_test_timings.json; pass 'none' for deterministic fallback)"
        ),
    )
    backend = parser.add_mutually_exclusive_group()
    backend.add_argument(
        "--backend-shard",
        nargs=2,
        type=int,
        metavar=("NUMBER", "TOTAL"),
        help="Run one 1-based balanced shard of the default backend pytest collection",
    )
    backend.add_argument(
        "--without-backend",
        action="store_true",
        help="Run the remaining checks when backend pytest is handled by separate CI jobs",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.backend_shard is not None:
        number, total = args.backend_shard
        if args.browser or args.scope or args.changed is not None or args.tier is not None or args.backend_paths or not 1 <= number <= total:
            parser.error("--backend-shard requires 1 <= NUMBER <= TOTAL and cannot combine with --browser/--scope/--changed/--tier/--backend-paths")
        suites = _split_csv(args.backend_suite)
        suite_expr = resolve_suite_expression(suites) if suites else ""
        marker_expr = _combine_marker_expr(suite_expr, args.backend_expr or "")
        shard_timing_layout = None
        if args.timings or args.timings_out:
            timings = _load_test_timings()
            shard_timing_layout = timings.create_run_layout(
                timings_dir=Path(args.timings_dir).resolve() if args.timings_dir else (ROOT / "tmp" / "timings").resolve(),
                run_id=args.timings_run_id,
                output_path=Path(args.timings_out).resolve() if args.timings_out else None,
                mode="shard",
                shard=(number, total),
            )
        shard_weights_path = resolve_weights_path_arg(args.timings_weights, root=ROOT)
        if args.dry_run:
            payload = {
                "backend_shard": [number, total],
                "marker_expr": marker_expr,
                "keyword_expr": args.backend_k or "",
                "timings_weights": str(shard_weights_path) if shard_weights_path is not None else None,
            }
            if shard_timing_layout is not None:
                payload["timings_out"] = str(shard_timing_layout.output_path)
                payload["timings_run_dir"] = str(shard_timing_layout.run_dir)
            print(json.dumps(payload, indent=2))
            return 0
        return run_backend_shard(
            number,
            total,
            marker_expr=marker_expr,
            keyword_expr=args.backend_k or None,
            timing_layout=shard_timing_layout,
            weights_path=shard_weights_path,
        )

    try:
        plan = resolve_plan(args)
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))

    scopes = set(plan["scopes"])
    tier_info = plan.get("tier_info")
    if tier_info is not None:
        print(
            f"--- Verification tier: {tier_info['name']} (target local budget: {tier_info['budget_label']}) ---",
            flush=True,
        )
        print(f"  Policy: {tier_info['summary']}", flush=True)
        print(f"  Scopes: {', '.join(plan['scopes']) or '(none)'}", flush=True)
        if plan["tier"] == "quick" and plan["target_files"]:
            covered = sorted(
                {classify_test_file(rel, backend_dir=BACKEND) for rel in plan["target_files"]},
                key=lambda dom: DOMAIN_SUITES.index(dom) if dom in DOMAIN_SUITES else 999,
            )
            print(
                f"  Domains covered ({len(covered)}/{len(DOMAIN_SUITES)}): {', '.join(covered)}",
                flush=True,
            )
            print(f"  Quick manifest ({len(plan['target_files'])} file(s)): {', '.join(plan['target_files'])}", flush=True)
        elif plan["changed"] is None:
            if plan["marker_expr"]:
                print(f"  Backend -m: {plan['marker_expr']}", flush=True)
            if plan["backend_paths"]:
                print(f"  Backend paths: {', '.join(plan['backend_paths'])}", flush=True)
            if plan["target_files"]:
                print(f"  Backend files: {len(plan['target_files'])} pre-selected file(s)", flush=True)
        if tier_info["browser_included"]:
            print("  Browser QA: included via --browser/--scope browser", flush=True)
        else:
            print(
                f"  Browser QA: separate release check (not included; run: {tier_info['browser_command']})",
                flush=True,
            )

    if plan["changed"] is not None:
        print("--- Changed-file targeting plan ---", flush=True)
        for reason in plan["changed"].reasons:
            print(f"  * {reason}", flush=True)
        if plan["changed"].full_fallback:
            print("  Fallback: full non-browser verification triggered by unmapped path(s)", flush=True)
        print(f"  Scopes: {', '.join(plan['scopes']) or '(none)'}", flush=True)
        if plan["selected_domains"]:
            print(f"  Backend domains: {', '.join(plan['selected_domains'])}", flush=True)
        if plan["marker_expr"]:
            print(f"  Backend -m: {plan['marker_expr']}", flush=True)
        if plan["backend_paths"]:
            print(f"  Backend paths: {', '.join(plan['backend_paths'])}", flush=True)
        if plan["target_files"]:
            print(f"  Backend files: {len(plan['target_files'])} pre-selected file(s)", flush=True)

    if not scopes:
        if args.dry_run:
            print("\nDry run complete: 0 step(s) planned (no matching checks for changed files).", flush=True)
        else:
            print("\nVerification PASSED (no matching checks for changed files)", flush=True)
        return 0

    needs_node = bool(scopes & {"assets", "frontend"})
    needs_frontend_deps = "frontend" in scopes
    node = shutil.which("node")
    modules = FRONTEND / "node_modules"
    if not args.dry_run:
        if needs_node and not node:
            print("Install Node.js 24 first.", flush=True)
            return 1
        if needs_frontend_deps and not (modules / "typescript/lib/tsc.js").exists():
            print("Install Node.js 24 and run npm ci in map-visualizer first.", flush=True)
            return 1

    failures = []
    planned_steps = []
    print_lock = Lock()
    failure_lock = Lock()

    def record_failure(label):
        with failure_lock:
            failures.append(label)

    def run(label, command, cwd=ROOT, env=None, *, timeout=1200, capture=False):
        cmd_strs = [str(arg) for arg in command]
        if args.dry_run:
            planned_steps.append({"label": label, "cwd": str(cwd), "command": cmd_strs})
            print(f"[dry-run] {label}: {' '.join(cmd_strs)}", flush=True)
            return True
        if not capture:
            print(f"\n--- {label} ---", flush=True)
        started = time.monotonic()
        output = ""
        try:
            if capture:
                result = subprocess.run(
                    cmd_strs,
                    cwd=cwd,
                    env=env,
                    timeout=timeout,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                )
                output = result.stdout or ""
            else:
                result = subprocess.run(cmd_strs, cwd=cwd, env=env, timeout=timeout)
            success = result.returncode == 0
        except (OSError, subprocess.TimeoutExpired) as exc:
            output = f"{label}: {exc}\n"
            success = False
        elapsed = time.monotonic() - started
        if capture:
            with print_lock:
                print(f"\n--- {label} ---", flush=True)
                if output:
                    print(output.rstrip(), flush=True)
                print(f"{'PASS' if success else 'FAIL'}: {label} ({elapsed:.1f}s)", flush=True)
        else:
            if output:
                print(output.rstrip(), flush=True)
            print(f"{'PASS' if success else 'FAIL'}: {label} ({elapsed:.1f}s)", flush=True)
        if not success:
            record_failure(label)
        return success

    # Under node_modules so copied TS files resolve the installed dependencies
    # without junctions, reinstalling, or touching the live .next directory.
    if needs_frontend_deps and not args.dry_run:
        cache = modules / ".cache"
        cache.mkdir(exist_ok=True)
        scratch_ctx = tempfile.TemporaryDirectory(prefix="tactical-verify-", dir=cache)
    else:
        scratch_ctx = tempfile.TemporaryDirectory(prefix="tactical-verify-")

    overall_started = time.monotonic()
    with scratch_ctx as scratch_raw:
        scratch = Path(scratch_raw)
        env = {**os.environ, **verification_environment(scratch)}
        if "backend" in scopes:
            timing_layout = None
            if plan.get("timings") is not None:
                timings = _load_test_timings()
                timing_layout = timings.create_run_layout(
                    timings_dir=plan["timings"]["timings_dir"],
                    run_id=plan["timings"]["run_id"],
                    output_path=plan["timings"]["output_path"],
                    mode="local",
                )
            label_parts = ["Backend pytest"]
            if plan.get("tier"):
                label_parts.append(f"[tier:{plan['tier']}]")
            if plan["marker_expr"]:
                label_parts.append(f"[-m {plan['marker_expr']}]")
            label_parts.append(f"[{len(plan['target_files'])} file(s)]")
            if plan["workers"] > 1:
                label_parts.append(f"({plan['workers']} workers)")
            if timing_layout is not None:
                label_parts.append("[timings]")
            label = " ".join(label_parts)
            if args.dry_run:
                exact_paths_only = bool(
                    plan["backend_paths"] and len(plan["target_files"]) == len(plan["backend_paths"])
                )
                sample = build_backend_pytest_command(
                    python_exe=sys.executable,
                    marker_expr=plan["marker_expr"],
                    keyword_expr=plan["keyword_expr"],
                    backend_paths=plan["backend_paths"] if exact_paths_only else (f"<{len(plan['target_files'])} file(s)>",),
                )
                planned_steps.append({"label": label, "cwd": str(BACKEND), "command": [str(a) for a in sample]})
                print(f"[dry-run] {label}: {' '.join(str(a) for a in sample)}", flush=True)
                if plan.get("timings_weights"):
                    print(f"[dry-run] Backend scheduling weights: {plan['timings_weights']}", flush=True)
                if timing_layout is not None:
                    print(
                        f"[dry-run] Backend timings output: {timing_layout.output_path} "
                        f"(staging: {timing_layout.run_dir})",
                        flush=True,
                    )
            else:
                backend_run_args = (label, timing_layout)
        else:
            backend_run_args = None

        static_tasks = []
        task_counter = [0]

        def add_cmd_task(label, command, cwd=ROOT, *, timeout=1200, weight=2):
            idx = task_counter[0]
            task_counter[0] += 1
            if args.dry_run:
                run(label, command, cwd, env, timeout=timeout)
                return

            def _exec(capture):
                task_env = {**env, "ENGINE_DATA_DIR": str(scratch / f"static-data-{idx}")}
                run(label, command, cwd, task_env, timeout=timeout, capture=capture)

            static_tasks.append((weight, _exec))

        if "text" in scopes:
            add_cmd_task("Reviewed text assets", [sys.executable, ROOT / "scripts/text_assets.py"], weight=6)

        if "contracts" in scopes:
            add_cmd_task("Strict standalone AdventureIR contract", [sys.executable, ROOT / "scripts/ir_contract.py"])
            add_cmd_task("Strict adventure candidate schema", [sys.executable, ROOT / "scripts/adventure_candidates.py", "schema", "--check"])
            add_cmd_task(
                "Combat rules replay fixtures",
                [sys.executable, ROOT / "scripts/check_combat_rules_replay.py"],
                weight=12,
            )

        if "contracts" in scopes or "frontend" in scopes:
            add_cmd_task(
                "Generated API TypeScript schema",
                [sys.executable, ROOT / "scripts/export_api_types.py", "--check"],
                weight=4,
            )

        if "assets" in scopes:
            add_cmd_task("Asset manifests", [sys.executable, ROOT / "scripts/validate_assets.py"], weight=3)
            add_cmd_task("Directional presentation coverage", [node or "node", ROOT / "scripts/audit_presentation.cjs"], weight=6)
            add_cmd_task("Generated asset copies and mappings", [sys.executable, ROOT / "scripts/sync_assets.py"], weight=3)
            add_cmd_task("Full image decoding", [node or "node", ROOT / "scripts/decode_assets.cjs"], weight=3)

        if "catalogs" in scopes:
            add_cmd_task("Deterministic fixture catalog", [sys.executable, ROOT / "scripts/qa_fixtures.py"], weight=15)
            add_cmd_task("Importer rules inventory", [sys.executable, ROOT / "scripts/import_capabilities.py"])

        if "contracts" in scopes:
            for coverage in sorted((ROOT / "docs/adventures").glob("*/coverage.json")):
                # Reviewed source roots are declared in a tiny authoring config, never
                # inferred from a campaign display name or an executable source file.
                config = coverage.parent / "source.json"
                try:
                    source_path = json.loads(config.read_text(encoding="utf-8"))["source_directory"]
                    source = (ROOT / source_path).resolve()
                    if not source.is_relative_to(ROOT / "story"):
                        raise ValueError("source_directory must remain inside story/")
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    print(f"FAIL: source config {config}: {exc}", flush=True)
                    record_failure(f"Source config: {coverage.parent.name}")
                    continue
                add_cmd_task(f"Source traceability: {coverage.parent.name}", [sys.executable,
                    ROOT / "scripts/intake_source.py", source, "--output", coverage.parent / "intake",
                    "--check", "--review", coverage])
                add_cmd_task(f"Source coverage table: {coverage.parent.name}", [sys.executable,
                    ROOT / "scripts/render_source_review.py", coverage.parent, "--check"])
            add_cmd_task("Adventure candidate v2 schema", [sys.executable, ROOT / "scripts/adventure_candidates_v2.py",
                "schema", "--check"])
            add_cmd_task("Adventure candidate v3 schema", [sys.executable, ROOT / "scripts/adventure_candidates_v3.py",
                "schema", "--check"])
            add_cmd_task("Adventure candidate v4 schema", [sys.executable, ROOT / "scripts/adventure_candidates_v4.py",
                "schema", "--check"])
            add_cmd_task("Adventure candidate v5 schema", [sys.executable, ROOT / "scripts/adventure_candidates_v5.py",
                "schema", "--check"])
            add_cmd_task("Adventure candidate v6 and transaction schemas", [sys.executable,
                ROOT / "scripts/adventure_candidates_v6.py", "schema", "--check"])
            add_cmd_task("Adventure candidate v7 authoring schema", [sys.executable,
                ROOT / "scripts/adventure_candidates_v7.py", "schema", "--check"])
            add_cmd_task("Adventure candidate v8 authoring schema", [sys.executable,
                ROOT / "scripts/adventure_candidates_v8.py", "schema", "--check"])
            add_cmd_task("Level-two development fixture (v5)", [sys.executable, ROOT / "scripts/adventure_candidates_v5.py",
                "validate", ROOT / "engine-backend/adventure/fixtures/development/blackmarsh_undercastle_l2.yaml"])
            add_cmd_task("Level-two accepted import (BM21 revision 2)", [sys.executable, ROOT / "scripts/adventure_candidates_v5.py",
                "validate", ROOT / "docs/adventures/blackmarsh/imports/undercastle-l2-v2/run-01/candidate.yaml",
                "--input-freeze", ROOT / "docs/adventures/blackmarsh/undercastle-l2-freeze.json",
                "--contract-freeze", ROOT / "docs/adventures/blackmarsh/candidate-contract-v5-freeze.json"])
            add_cmd_task("Undercastle revision 3 erratum", [sys.executable, ROOT / "scripts/check_undercastle_erratum.py"])
            add_cmd_task("Opening extension surface", [sys.executable, ROOT / "scripts/adventure_candidates_v2.py",
                "surface", "--check"])
            add_cmd_task("Undercastle extension surface", [sys.executable, ROOT / "scripts/undercastle_extension_surface.py",
                "--check"])

        if "freezes" in scopes:
            freeze_entries = []
            for name in ("opening-freeze.json", "undercastle-freeze.json", "candidate-contract-freeze.json",
                         "candidate-contract-v2-freeze.json", "candidate-contract-v3-freeze.json",
                         "undercastle-v2-freeze.json", "candidate-contract-v4-freeze.json",
                         "undercastle-r3-freeze.json", "undercastle-l2-freeze.json",
                         "candidate-contract-v5-freeze.json"):
                for freeze in sorted((ROOT / "docs/adventures").glob(f"*/{name}")):
                    # A recorded, user-approved release keeps the freeze file as
                    # history and still checks every unreleased path byte-for-byte.
                    # The latest release naming this exact freeze applies (BM15, BM17, BM20).
                    target = freeze.relative_to(ROOT).as_posix()
                    releases = [path for path in sorted(freeze.parent.glob("*-release.json"))
                                if json.loads(path.read_text(encoding="utf-8")).get("freeze") == target]
                    release = releases[-1] if releases else None
                    if release is not None:
                        freeze_entries.append(("release", f"Authoring freeze with recorded release: {freeze.parent.name}/{name}", release))
                    else:
                        freeze_entries.append(("freeze", f"Authoring freeze: {freeze.parent.name}/{name}", freeze))
            for freeze in sorted((ROOT / "docs/adventures").glob("*/imports/*/procedure-freeze.json")):
                # Procedure packets also retain exact historical freezes. Apply
                # only an explicit release naming this exact procedure, checking
                # every other frozen path through the same release validator.
                target = freeze.relative_to(ROOT).as_posix()
                releases = [path for path in sorted(freeze.parent.glob("*-release.json"))
                            if json.loads(path.read_text(encoding="utf-8")).get("freeze") == target]
                if releases:
                    freeze_entries.append(("release", f"Import procedure freeze with recorded release: {target}", releases[-1]))
                else:
                    freeze_entries.append(("freeze", f"Import procedure freeze: {freeze.relative_to(ROOT)}", freeze))

            if args.dry_run:
                for kind, label, path in freeze_entries:
                    cmd = ([sys.executable, ROOT / "scripts/check_freeze_release.py", path]
                           if kind == "release"
                           else [sys.executable, ROOT / "scripts/adventure_candidates.py", "check-freeze", path])
                    run(label, cmd)
            else:
                def _run_all_freezes(capture):
                    # Memoize file SHA-256 hashes across all 17 overlapping freezes in-process.
                    digest_cache: dict[Path, str] = {}
                    lines = []
                    started = time.monotonic()
                    local_failures = []
                    for kind, label, path in freeze_entries:
                        item_start = time.monotonic()
                        try:
                            if kind == "release":
                                released = verify_freeze_release(path, root=ROOT, digest_cache=digest_cache)
                                msg = f"PASS: frozen file hashes match except {len(released)} recorded release(s): {', '.join(released)}"
                            else:
                                verify_freeze_file(path, root=ROOT, digest_cache=digest_cache)
                                msg = "PASS: frozen file hashes match (UTF-8, LF normalized)"
                            ok = True
                        except (OSError, ValueError, KeyError, TypeError) as exc:
                            msg = f"FAIL: {exc}"
                            ok = False
                            local_failures.append(label)
                        item_elapsed = time.monotonic() - item_start
                        lines.append(f"\n--- {label} ---\n{msg}\n{'PASS' if ok else 'FAIL'}: {label} ({item_elapsed:.2f}s)")
                    summary = f"All {len(freeze_entries)} freeze checks ({len(digest_cache)} unique files hashed, {time.monotonic() - started:.2f}s)"
                    with print_lock:
                        print("\n".join(lines), flush=True)
                        print(f"\n{'PASS' if not local_failures else 'FAIL'}: {summary}", flush=True)
                    for label in local_failures:
                        record_failure(label)

                static_tasks.append((1, _run_all_freezes))

        if "catalogs" in scopes:
            add_cmd_task("Capability inventory", [sys.executable, ROOT / "scripts/capabilities.py"])
            add_cmd_task("C2 spell inventory", [sys.executable, ROOT / "scripts/c2_inventory.py"])
            add_cmd_task("Agent configuration adapters", [sys.executable, ROOT / "scripts/sync_agent_config.py"])
            add_cmd_task("Project and legal invariants", [sys.executable, ROOT / "scripts/check_invariants.py"])

        if "frontend" in scopes:
            tsc = [node or "node", modules / "typescript/lib/tsc.js"]
            eslint_cache = eslint_cache_location(FRONTEND, modules)
            eslint_cmd = [
                node or "node",
                modules / "eslint/bin/eslint.js",
                ".",
                "--max-warnings",
                "0",
                "--cache",
                "--cache-strategy",
                "content",
                "--cache-location",
                eslint_cache,
            ]
            if args.dry_run:
                run("Fresh Next route types", [node or "node", modules / "next/dist/bin/next", "typegen"], FRONTEND, env)
                run("Frontend TypeScript", [*tsc, "--noEmit", "--incremental", "false"], FRONTEND, env)
                run("Frontend production build", [node or "node", modules / "next/dist/bin/next", "build"], FRONTEND, env)
                run("Frontend lint (zero warnings)", eslint_cmd, FRONTEND, env)
                run("Compile frontend assertions", [*tsc, "--project", "<scratch>/assertions.json"], FRONTEND, env)
                for test in sorted((FRONTEND / "lib").glob("*.test.ts")):
                    run(f"Frontend assertions: {test.stem}", [node or "node", f"<scratch>/assertions/{test.stem}.js"], FRONTEND, env)
            else:
                copied = scratch / "frontend"
                shutil.copytree(FRONTEND, copied, ignore=shutil.ignore_patterns(
                    "node_modules", ".next", ".next-verify-*", "public", ".git", "*.tsbuildinfo", "next-env.d.ts", ".env*"))
                tests = sorted((copied / "lib").glob("*.test.ts"))
                output = scratch / "assertions"
                assertion_config = scratch / "assertions.json"
                assertion_config.write_text(json.dumps({
                    "compilerOptions": {
                        "outDir": str(output), "module": "commonjs", "moduleResolution": "node",
                        "target": "ES2017", "esModuleInterop": True, "skipLibCheck": True,
                        "strict": True, "baseUrl": str(copied), "paths": {"@/*": ["./*"]},
                    },
                    "files": [str(path) for path in sorted((copied / "lib").glob("*.ts"))],
                }), encoding="utf-8")

                def _frontend_types(capture):
                    if run("Fresh Next route types", [node, modules / "next/dist/bin/next", "typegen"], copied, env, capture=capture):
                        run("Frontend TypeScript", [*tsc, "--noEmit", "--incremental", "false"], copied, env, capture=capture)

                def _frontend_build(capture):
                    tag = f"{os.getpid()}-{threading.get_ident()}"
                    dist_name = f".next-verify-{tag}"
                    tsconfig_name = f".tsconfig-verify-{tag}.json"
                    dist_path = FRONTEND / dist_name
                    tsconfig_copy = FRONTEND / tsconfig_name
                    shutil.copy2(FRONTEND / "tsconfig.json", tsconfig_copy)
                    build_env = {
                        **env,
                        "NEXT_DIST_DIR": dist_name,
                        "NEXT_TSCONFIG_PATH": tsconfig_name,
                    }
                    try:
                        run("Frontend production build", [node, modules / "next/dist/bin/next", "build"], FRONTEND, build_env, capture=capture)
                    finally:
                        shutil.rmtree(dist_path, ignore_errors=True)
                        tsconfig_copy.unlink(missing_ok=True)

                def _frontend_lint(capture):
                    run("Frontend lint (zero warnings)", eslint_cmd, FRONTEND, env, capture=capture)

                def _frontend_assertions(capture):
                    if not tests:
                        with print_lock:
                            print("FAIL: no frontend assertion suites found", flush=True)
                        record_failure("Frontend assertion discovery")
                        return
                    if run("Compile frontend assertions", [*tsc, "--project", assertion_config], copied, env, capture=capture):
                        for test in tests:
                            run(f"Frontend assertions: {test.stem}", [node, output / f"{test.stem}.js"], copied, env, capture=capture)

                static_tasks.extend(((28, _frontend_build), (16, _frontend_types), (20, _frontend_lint), (5, _frontend_assertions)))

        def _run_static_tasks(worker_cap):
            if not static_tasks:
                return
            static_workers = min(worker_cap, len(static_tasks))
            if static_workers <= 1:
                for _weight, task in static_tasks:
                    task(False)
            else:
                # Longest-Processing-Time order so heavy checks (ESLint, tsc, fixture catalog)
                # start immediately instead of trailing behind 1s schema checks.
                ordered = sorted(enumerate(static_tasks), key=lambda item: (-item[1][0], item[0]))
                with ThreadPoolExecutor(max_workers=static_workers) as pool:
                    futures = [pool.submit(task, True) for _idx, (_weight, task) in ordered]
                    for future in as_completed(futures):
                        future.result()

        if not args.dry_run:
            static_thread = None
            static_exc = []
            static_started = False

            def _launch_static_in_background(worker_cap):
                nonlocal static_thread, static_started
                if static_started or not static_tasks:
                    return
                static_started = True

                def _runner():
                    try:
                        _run_static_tasks(worker_cap)
                    except BaseException as exc:  # pragma: no cover - re-raised on join
                        static_exc.append(exc)

                static_thread = threading.Thread(target=_runner, daemon=True)
                static_thread.start()

            if backend_run_args is not None:
                label, timing_layout = backend_run_args
                overlap_static = bool(static_tasks and plan["workers"] >= 4 and plan["static_workers"] > 1)

                def _on_worker_finished(done_count, total_count):
                    if overlap_static and not static_started and done_count >= 1:
                        # Start independent read-only static/frontend checks once backend tail
                        # workers begin freeing cores, avoiding peak-body CPU contention.
                        _launch_static_in_background(min(plan["static_workers"], 4))

                with print_lock:
                    print(f"\n--- {label} ---", flush=True)
                started = time.monotonic()
                success = run_parallel_backend_pytest(
                    plan["target_files"],
                    marker_expr=plan["marker_expr"],
                    keyword_expr=plan["keyword_expr"],
                    workers=plan["workers"],
                    scratch=scratch,
                    base_env=env,
                    timeout=2700,
                    timing_layout=timing_layout,
                    weights_path=plan.get("timings_weights"),
                    on_worker_finished=_on_worker_finished if overlap_static else None,
                    print_lock=print_lock,
                )
                with print_lock:
                    print(f"{'PASS' if success else 'FAIL'}: {label} ({time.monotonic() - started:.1f}s)", flush=True)
                if not success:
                    record_failure(label)

            if static_thread is not None:
                static_thread.join()
                if static_exc:
                    raise static_exc[0]
            elif static_tasks and not static_started:
                _run_static_tasks(plan["static_workers"])

    if "browser" in scopes:
        run(
            "Isolated browser smoke and regression suite",
            [sys.executable, ROOT / "scripts/qa.py", "--cases", ",".join(BROWSER_VERIFY_CASES)],
        )
        run(
            "Isolated browser Blackmarsh district, regional & B6 saves suite",
            [sys.executable, ROOT / "scripts/qa_blackmarsh_b6_live.py"],
        )

    if "godot" in scopes:
        godot_cmd = [sys.executable, ROOT / "game-godot/tests/run_all.py", "--tier", plan["godot_tier"]]
        if plan["godot_only"]:
            godot_cmd.extend(["--only", ",".join(plan["godot_only"])])
        if args.dry_run:
            godot_cmd.append("--dry-run")
        run(f"Godot test suite [{plan['godot_tier']}]", godot_cmd, ROOT, timeout=3600)

    if args.dry_run:
        print(f"\nDry run complete: {len(planned_steps)} step(s) planned across scopes [{', '.join(plan['scopes'])}].", flush=True)
        return 0
    if tier_info is not None:
        overall_elapsed = time.monotonic() - overall_started
        if overall_elapsed <= tier_info["budget_max_seconds"]:
            print(
                f"\nTier '{tier_info['name']}' wall time: {overall_elapsed:.1f}s "
                f"(within target local budget: {tier_info['budget_label']})",
                flush=True,
            )
        else:
            print(
                f"\nTier '{tier_info['name']}' wall time: {overall_elapsed:.1f}s "
                f"(OVER target local budget: {tier_info['budget_label']}; "
                "investigate with --timings — never suppress tests)",
                flush=True,
            )
        if not tier_info["browser_included"]:
            print(
                f"Browser QA note: kept separate from '--tier {tier_info['name']}' "
                f"(run separately: {tier_info['browser_command']})",
                flush=True,
            )
    print("\nVerification " + ("FAILED: " + ", ".join(failures) if failures else "PASSED"), flush=True)
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
