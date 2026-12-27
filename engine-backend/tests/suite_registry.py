"""Logical backend test suite taxonomy, balanced sharding, and diff targeting.

Pure-stdlib single source of truth shared by engine-backend/tests/conftest.py
and scripts/verify.py. Keeps all existing and hash-frozen test files in place
without relocating or editing them.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from functools import lru_cache
import importlib.util
from pathlib import Path, PurePosixPath
import sys
from typing import Any, Mapping

_TESTS_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _TESTS_DIR.parent

DOMAIN_SUITES: tuple[str, ...] = (
    "combat",
    "rules",
    "adventures",
    "contracts",
    "blackmarsh_campaign",
    "blackmarsh_measured",
    "infra",
)

LAYER_MARKERS: tuple[str, ...] = ("unit", "api", "subprocess")

MARKER_SPECS: tuple[str, ...] = (
    "combat: Core tactical grid, pathfinding, visibility, cover, initiative, and combat actions",
    "rules: SRD 5.2 classes, spells, cantrips, feats, and character progression",
    "adventures: Standalone adventures (Drowned Mill, Hollowbeck), exploration, equipment, and world runtime",
    "contracts: AdventureIR and candidate v1-v8 schemas, text assets, and source intake/review",
    "blackmarsh_campaign: Blackmarsh campaign persistence, upgrades, districts, and undercastle routes",
    "blackmarsh_measured: Blackmarsh measured geometry, flight, authored objects, and elapsed scenes",
    "infra: QA isolation/reporting, asset validation, session runtime, and reliability catalog",
    "unit: Pure in-memory tests (no FastAPI TestClient or subprocess)",
    "api: Tests exercising FastAPI HTTP endpoints via TestClient",
    "subprocess: Tests spawning external Python or Node subprocesses",
    "quick: Curated fast pure-unit manifest covering all 7 domain suites for 5-15s local checks",
    "integration: Real file storage, HTTP sessions, replay, subprocess restarts, and multi-step journeys",
)

SUITE_ALIASES: dict[str, str] = {
    "fast": "unit",
}

ALL_SCOPES: tuple[str, ...] = (
    "backend",
    "text",
    "contracts",
    "freezes",
    "assets",
    "catalogs",
    "frontend",
)

ALL_SCOPES_WITH_BROWSER: tuple[str, ...] = (*ALL_SCOPES, "browser")
ALL_SCOPES_WITH_OPTIONAL: tuple[str, ...] = (*ALL_SCOPES_WITH_BROWSER, "godot")

VERIFICATION_TIERS: tuple[str, ...] = ("quick", "affected", "integration", "full")
GODOT_TIERS: tuple[str, ...] = ("headless", "parity", "core", "visual", "packed", "all")
TIER_MARKERS: tuple[str, ...] = ("quick", "integration")
BROWSER_QA_COMMAND: str = (
    "uv run --project engine-backend --locked --group qa python scripts/verify.py --scope browser"
)
GODOT_QA_COMMAND: str = (
    "uv run --project engine-backend --locked python scripts/verify.py --scope godot"
)


@dataclass(frozen=True)
class TierSpec:
    name: str
    summary: str
    budget_label: str
    budget_min_seconds: int
    budget_max_seconds: int
    default_scopes: tuple[str, ...]
    includes_browser: bool = False


TIER_SPECS: dict[str, TierSpec] = {
    "quick": TierSpec(
        name="quick",
        summary=(
            "Preselect a small, deterministic manifest of fast pure-unit core tests "
            "covering all 7 domain suites before pytest collection"
        ),
        budget_label="5-15 s",
        budget_min_seconds=5,
        budget_max_seconds=15,
        default_scopes=("backend",),
    ),
    "affected": TierSpec(
        name="affected",
        summary=(
            "Always include changed tests plus dependent domain, contract, and integration "
            "checks from git diff, printing reasons and unknown-path fallbacks"
        ),
        budget_label="30-90 s (typical scoped edit)",
        budget_min_seconds=30,
        budget_max_seconds=90,
        default_scopes=(),
    ),
    "integration": TierSpec(
        name="integration",
        summary=(
            "Real file storage, HTTP sessions, replay, subprocess restarts, representative "
            "multi-step journeys, and injected failures (browser QA reported separately)"
        ),
        budget_label="2-5 min",
        budget_min_seconds=120,
        budget_max_seconds=300,
        default_scopes=("backend",),
    ),
    "full": TierSpec(
        name="full",
        summary=(
            "All backend tests across all test files and all current non-browser verification "
            "scopes (browser QA reported separately as a distinct release check)"
        ),
        budget_label="10-15 min (non-browser run)",
        budget_min_seconds=600,
        budget_max_seconds=900,
        default_scopes=ALL_SCOPES,
    ),
}

# Curated deterministic pure-unit manifest for `--tier quick` (preselected BEFORE
# pytest collection so collection + execution stays within the 5-15s local goal).
# Covers every one of the 7 domain suites with focused routing/state-invariant checks
# and deliberately excludes HTTP TestClient suites, subprocess suites, long journeys,
# and Monte Carlo balance simulations.
QUICK_TIER_FILES: tuple[str, ...] = (
    # combat (2): directional cover/LOS + terrain/path routing
    "tests/test_cover.py",
    "tests/test_terrain_routing.py",
    # rules (2): SRD 5.2 Alert feat/initiative + Guidance cantrip/skill checks
    "tests/test_c1_alert.py",
    "tests/test_guidance.py",
    # adventures (2): party roster + WorldSession travel/snapshot invariants
    "tests/test_party_roster.py",
    "tests/test_site_map_travel.py",
    # contracts (2): Pydantic structural API/unit boundaries + source review contract
    "tests/test_bm26a_types.py",
    "tests/test_source_review.py",
    # blackmarsh_campaign (1): district exploration replay & RNG invariants
    "tests/test_district_checks.py",
    # blackmarsh_measured (1): 3D footprint distance, gallery support & airborne refusal
    "tests/test_bm29a_geometry.py",
    # infra (2): storage fault/schema-version preservation + targeting/routing invariants
    "tests/test_storage_resilience.py",
    "tests/test_suite_targeting.py",
)

# Curated non-HTTP/non-subprocess integration suites exercising real SQLite/JSON file
# storage, failure preservation, manual save/branching, and multi-step regional journeys.
# Combined with all `api` and `subprocess` test files for `--tier integration`.
INTEGRATION_CURATED_FILES: tuple[str, ...] = (
    "tests/test_campaign_atomic_store.py",
    "tests/test_campaign_regional_arcs.py",
    "tests/test_campaign_store.py",
    "tests/test_raven_integrated_api_and_combat.py",
    "tests/test_smoking_bay_campaign_integration.py",
    "tests/test_storage_resilience.py",
    "tests/test_vasan_campaign_integration.py",
)

_QUICK_TIER_FILE_SET = frozenset(QUICK_TIER_FILES)
_INTEGRATION_CURATED_FILE_SET = frozenset(INTEGRATION_CURATED_FILES)

# Ordered prefix/name rules (first match wins). Covers every test_*.py file in
# engine-backend/tests/ deterministically; unseen future files fall back to
# AST import inspection so nothing is silently uncategorized.
_DOMAIN_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "blackmarsh_measured",
        (
            "test_bm29",
            "test_bm31",
            "test_bm32",
            "test_bm33",
            "test_authored_measured",
            "test_native_measured",
            "test_owned_light_portable_bulk",
        ),
    ),
    (
        "contracts",
        (
            "test_bm20_contract",
            "test_bm26a_types",
            "test_bm26b_cli",
            "test_bm26b_contract",
            "test_bm30",
            "test_candidate",
            "test_w1_",
            "test_w2_",
            "test_source_",
            "test_story_",
            "test_text_assets",
            "test_semantic_",
        ),
    ),
    (
        "blackmarsh_campaign",
        (
            "test_b6_",
            "test_bm15_",
            "test_bm17_",
            "test_bm18_",
            "test_bm20_",
            "test_bm22_",
            "test_bm23_",
            "test_bm26",
            "test_campaign",
            "test_district",
            "test_undercastle",
        ),
    ),
    (
        "rules",
        (
            "test_bm27_",
            "test_bm28_",
            "test_c1_",
            "test_c2_",
            "test_c3_",
            "test_c4_",
            "test_c5_",
            "test_w4_",
            "test_f3_",
            "test_barbarian",
            "test_champion",
            "test_cleric_",
            "test_l1_",
            "test_l2_",
            "test_level_four",
            "test_advancement",
            "test_spell_",
            "test_status_spells",
            "test_guidance",
            "test_savage_attacker",
            "test_tactical_mind",
            "test_sneak_attack",
            "test_class_loadouts",
            "test_character_creation",
            "test_focused_party",
        ),
    ),
    (
        "adventures",
        (
            "test_drowned_mill",
            "test_hollowbeck",
            "test_w3_",
            "test_w5_",
            "test_w7_",
            "test_f2_",
            "test_f4_",
            "test_f5_",
            "test_adventure_",
            "test_equipment_",
            "test_exploration_",
            "test_shared_consumables",
            "test_short_rest",
            "test_site_map",
            "test_skill_checks",
            "test_world_",
            "test_party_",
        ),
    ),
    (
        "infra",
        (
            "test_qa_",
            "test_asset_",
            "test_elf_mage_art",
            "test_visual_fixtures",
            "test_tooling_",
            "test_reliability_",
            "test_hud_presentation",
            "test_demo_setup",
            "test_storage_resilience",
            "test_session_runtime",
            "test_suite_targeting",
        ),
    ),
    (
        "combat",
        (
            "test_ai_",
            "test_combat_",
            "test_cover",
            "test_dash",
            "test_decisions",
            "test_deployment_",
            "test_dodge",
            "test_dying",
            "test_game_",
            "test_grapple",
            "test_grid_",
            "test_hide",
            "test_initiative",
            "test_map_discovery",
            "test_mastery",
            "test_p9_",
            "test_path_",
            "test_pathfinding_",
            "test_persistent_areas",
            "test_player_deployment",
            "test_ranged_combat",
            "test_srd_combat",
            "test_terrain_routing",
            "test_visibility",
        ),
    ),
)

_SUBPROCESS_ATTRS = frozenset({"run", "Popen", "call", "check_call", "check_output"})
_API_FIXTURE_NAMES = frozenset({"client", "api"})


@lru_cache(maxsize=512)
def _infer_domain_from_source(source: str) -> str:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return "infra"
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    if any(
        m.startswith(("game_botanical", "game_authored_", "game_monster_web", "adventure.botanical"))
        for m in modules
    ):
        return "blackmarsh_measured"
    if any(
        m.startswith(("adventure.campaign", "adventure.district", "campaign_"))
        for m in modules
    ):
        return "blackmarsh_campaign"
    if any(
        m.startswith(("adventure.candidate", "adventure.ir", "adventure.text_assets", "adventure.validate"))
        for m in modules
    ):
        return "contracts"
    if any(
        m.startswith(("adventure.world", "adventure.catalog", "adventure.equipment", "adventure.traps"))
        for m in modules
    ):
        return "adventures"
    if any(
        m.startswith(("srd", "game_c", "game_w4", "game_wave_", "game_l2", "game_status"))
        for m in modules
    ):
        return "rules"
    if any(
        m in {"game", "grid", "pathfinding", "combat", "los", "deployment", "ai"}
        or m.startswith(("game_deployment", "game_initiative", "game_playback", "game_reactions", "game_visibility"))
        for m in modules
    ):
        return "combat"
    return "infra"


def _infer_domain_from_imports(path: Path) -> str:
    try:
        source = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return "infra"
    return _infer_domain_from_source(source)


def _normalize_separators(raw: Path | str) -> str:
    return str(raw).replace("\\", "/")


def _resolve_backend_test_path(path: Path | str, backend_dir: Path | None = None) -> Path:
    """Resolve a test file path against the backend root regardless of CWD."""
    if isinstance(path, Path) and path.is_absolute():
        return path
    base_backend = (backend_dir if backend_dir is not None else _BACKEND_DIR).resolve()
    raw = _normalize_separators(path)
    candidate = Path(raw)
    if candidate.is_absolute():
        return candidate
    cleaned = raw
    while "//" in cleaned:
        cleaned = cleaned.replace("//", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    cleaned = cleaned.lstrip("/")
    if cleaned.startswith("engine-backend/"):
        return base_backend / cleaned.removeprefix("engine-backend/")
    if cleaned.startswith("tests/"):
        return base_backend / cleaned
    if "/" not in cleaned:
        in_tests = base_backend / "tests" / cleaned
        if in_tests.is_file():
            return in_tests
    resolved = base_backend / cleaned
    if resolved.is_file():
        return resolved
    if backend_dir is None and candidate.is_file():
        return candidate
    return resolved


def classify_test_file(path: Path | str, *, backend_dir: Path | None = None) -> str:
    """Return the single primary domain suite for a backend test file."""
    raw = _normalize_separators(path)
    stem = PurePosixPath(raw).stem
    for domain, prefixes in _DOMAIN_RULES:
        if stem.startswith(prefixes):
            return domain
    resolved = _resolve_backend_test_path(path, backend_dir=backend_dir)
    if resolved.is_file():
        return _infer_domain_from_imports(resolved)
    return "infra"


@dataclass(frozen=True)
class FileLayerInfo:
    subprocess_funcs: frozenset[str]
    api_funcs: frozenset[str]


def _collect_func_calls(node: ast.AST, subprocess_aliases: set[str], subprocess_direct: set[str]) -> tuple[bool, bool, set[str]]:
    uses_subprocess = False
    uses_api = False
    called: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            func = child.func
            if isinstance(func, ast.Name):
                called.add(func.id)
                if func.id == "TestClient":
                    uses_api = True
                elif func.id in subprocess_direct:
                    uses_subprocess = True
            elif isinstance(func, ast.Attribute):
                called.add(func.attr)
                if isinstance(func.value, ast.Name) and func.value.id in subprocess_aliases and func.attr in _SUBPROCESS_ATTRS:
                    uses_subprocess = True
                elif func.attr == "TestClient":
                    uses_api = True
        elif isinstance(child, ast.Name):
            if child.id == "TestClient":
                uses_api = True
    return uses_subprocess, uses_api, called


@lru_cache(maxsize=None)
def inspect_test_layers(path: Path) -> FileLayerInfo:
    """Detect which functions/fixtures in a test file invoke subprocess or TestClient."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return FileLayerInfo(frozenset(), frozenset())
    if "subprocess" not in text and "TestClient" not in text:
        return FileLayerInfo(frozenset(), frozenset())
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return FileLayerInfo(frozenset(), frozenset())

    subprocess_aliases: set[str] = {"subprocess"}
    subprocess_direct: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "subprocess":
                    subprocess_aliases.add(alias.asname or "subprocess")
        elif isinstance(node, ast.ImportFrom) and node.module == "subprocess":
            for alias in node.names:
                if alias.name in _SUBPROCESS_ATTRS:
                    subprocess_direct.add(alias.asname or alias.name)

    direct_sub: set[str] = set()
    direct_api: set[str] = set()
    call_graph: dict[str, set[str]] = {}

    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            sub, api, called = _collect_func_calls(stmt, subprocess_aliases, subprocess_direct)
            call_graph[stmt.name] = called
            if sub:
                direct_sub.add(stmt.name)
            if api:
                direct_api.add(stmt.name)
        elif isinstance(stmt, ast.ClassDef):
            for item in stmt.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    sub, api, called = _collect_func_calls(item, subprocess_aliases, subprocess_direct)
                    qual = f"{stmt.name}.{item.name}"
                    call_graph[qual] = called
                    if sub:
                        direct_sub.add(qual)
                    if api:
                        direct_api.add(qual)

    def _propagate(seed: set[str]) -> frozenset[str]:
        flagged = set(seed)
        changed = True
        while changed:
            changed = False
            for fn_name, targets in call_graph.items():
                if fn_name not in flagged and (targets & flagged):
                    flagged.add(fn_name)
                    changed = True
        return frozenset(flagged)

    return FileLayerInfo(_propagate(direct_sub), _propagate(direct_api))


def item_layers(path: Path, qualname: str, fixturenames: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """Return execution-layer markers ('unit', 'api', 'subprocess') for one pytest item."""
    info = inspect_test_layers(path.resolve())
    fixtures = set(fixturenames)
    is_subprocess = qualname in info.subprocess_funcs or bool(fixtures & info.subprocess_funcs)
    is_api = qualname in info.api_funcs or bool(fixtures & (_API_FIXTURE_NAMES | info.api_funcs))
    layers: list[str] = []
    if is_subprocess:
        layers.append("subprocess")
    if is_api:
        layers.append("api")
    if not layers:
        layers.append("unit")
    return tuple(layers)


def item_tiers(path: Path | str, layers: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """Return additive verification-tier markers ('quick', 'integration') for one pytest item."""
    raw = _normalize_separators(path)
    rel = f"tests/{PurePosixPath(raw).name}"
    layer_set = set(layers)
    tiers: list[str] = []
    if rel in _QUICK_TIER_FILE_SET and "api" not in layer_set and "subprocess" not in layer_set:
        tiers.append("quick")
    if "api" in layer_set or "subprocess" in layer_set or rel in _INTEGRATION_CURATED_FILE_SET:
        tiers.append("integration")
    return tuple(tiers)


def _decorator_usefixtures(node: ast.AST) -> set[str]:
    names: set[str] = set()
    for dec in getattr(node, "decorator_list", ()):
        if not isinstance(dec, ast.Call):
            continue
        func = dec.func
        attr = func.attr if isinstance(func, ast.Attribute) else (func.id if isinstance(func, ast.Name) else "")
        if attr == "usefixtures":
            for arg in dec.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    names.add(arg.value)
    return names


@lru_cache(maxsize=None)
def file_has_integration_tests(path: Path) -> bool:
    """Return True if a test file contains api/subprocess tests or is in INTEGRATION_CURATED_FILES."""
    resolved = path.resolve()
    rel = f"tests/{resolved.name}"
    if rel in _INTEGRATION_CURATED_FILE_SET:
        return True
    try:
        text = resolved.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    if not any(tok in text for tok in ("TestClient", "subprocess", "client", "api")):
        return False
    info = inspect_test_layers(resolved)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return bool(info.api_funcs or info.subprocess_funcs)

    flagged: set[str] = set(_API_FIXTURE_NAMES) | set(info.api_funcs) | set(info.subprocess_funcs)
    func_deps: dict[str, set[str]] = {}
    test_names: set[str] = set()

    def _record_fn(node: ast.FunctionDef | ast.AsyncFunctionDef, qual: str, *, is_method: bool) -> None:
        deps = {arg.arg for arg in (*node.args.args, *node.args.kwonlyargs)}
        if is_method and node.args.args:
            deps.discard(node.args.args[0].arg)
        deps |= _decorator_usefixtures(node)
        func_deps[qual] = deps
        if node.name.startswith("test_"):
            test_names.add(qual)

    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _record_fn(stmt, stmt.name, is_method=False)
        elif isinstance(stmt, ast.ClassDef):
            cls_deps = _decorator_usefixtures(stmt)
            for item in stmt.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    qual = f"{stmt.name}.{item.name}"
                    _record_fn(item, qual, is_method=True)
                    func_deps[qual] |= cls_deps

    changed = True
    while changed:
        changed = False
        for name, deps in func_deps.items():
            if name not in flagged and (deps & flagged):
                flagged.add(name)
                changed = True

    return any(name in flagged for name in test_names)


def select_quick_files(
    tests_dir: Path,
    domains: list[str] | tuple[str, ...] = (),
) -> list[str]:
    """Return the curated deterministic `--tier quick` test file manifest."""
    allowed = set(domains)
    backend_dir = tests_dir.parent
    selected: list[str] = []
    for rel in QUICK_TIER_FILES:
        candidate = tests_dir / PurePosixPath(rel).name
        if not candidate.is_file():
            continue
        if not allowed or classify_test_file(candidate, backend_dir=backend_dir) in allowed:
            selected.append(rel)
    return selected


def select_integration_files(
    tests_dir: Path,
    domains: list[str] | tuple[str, ...] = (),
) -> list[str]:
    """Preselect backend test files belonging to `--tier integration` before pytest collection."""
    allowed = set(domains)
    backend_dir = tests_dir.parent
    selected: list[str] = []
    for path in sorted(tests_dir.glob("test_*.py")):
        if not file_has_integration_tests(path):
            continue
        if not allowed or classify_test_file(path, backend_dir=backend_dir) in allowed:
            selected.append(f"tests/{path.name}")
    return selected


def assign_balanced_shards(file_weights: dict[str, int], total: int) -> dict[str, int]:
    """Deterministically bin-pack files into 1..total shards using LPT scheduling.

    Every file stays atomic in one shard. Ties break by fewer files in the shard,
    then lower 1-based shard index.
    """
    if total < 1:
        raise ValueError("total shards must be >= 1")
    loads = [0] * total
    counts = [0] * total
    assignment: dict[str, int] = {}
    for path, weight in sorted(file_weights.items(), key=lambda kv: (-kv[1], kv[0])):
        bucket = min(range(total), key=lambda idx: (loads[idx], counts[idx], idx))
        assignment[path] = bucket + 1
        loads[bucket] += max(1, weight)
        counts[bucket] += 1
    return assignment


def select_domain_files(tests_dir: Path, domains: list[str] | tuple[str, ...] = ()) -> list[str]:
    """Return tests/<file>.py relative paths belonging to the given domain suite(s)."""
    allowed = set(domains)
    selected: list[str] = []
    for path in sorted(tests_dir.glob("test_*.py")):
        if not allowed or classify_test_file(path) in allowed:
            selected.append(f"tests/{path.name}")
    return selected


_UNSET_WEIGHTS = object()


def _load_timings_module(backend_dir: Path | None = None):
    """Lazily load scripts/test_timings.py without mutating sys.path."""
    cached = sys.modules.get("tactical_test_timings")
    if cached is not None:
        return cached
    candidates: list[Path] = []
    if backend_dir is not None:
        candidates.append(Path(backend_dir).resolve().parent / "scripts" / "test_timings.py")
    candidates.append(_BACKEND_DIR.parent / "scripts" / "test_timings.py")
    for script_path in candidates:
        if script_path.is_file():
            spec = importlib.util.spec_from_file_location("tactical_test_timings", script_path)
            if spec is not None and spec.loader is not None:
                module = importlib.util.module_from_spec(spec)
                sys.modules["tactical_test_timings"] = module
                spec.loader.exec_module(module)
                return module
    return None


def _default_weights_file(backend_dir: Path) -> Path | None:
    candidate = Path(backend_dir).resolve().parent / "scripts" / "backend_test_timings.json"
    return candidate if candidate.is_file() else None


def partition_backend_files(
    backend_dir: Path,
    rel_paths: list[str] | tuple[str, ...],
    workers: int,
    *,
    file_weights: Mapping[str, int] | None = None,
    timing_report: Mapping[str, Any] | None = None,
    weights_path: Path | str | None | object = _UNSET_WEIGHTS,
) -> list[list[str]]:
    """Split backend test file paths into up to `workers` balanced deterministic buckets.

    Uses observed file runtimes from ``file_weights``, ``timing_report``, or the checked-in
    versioned ``scripts/backend_test_timings.json`` via ``scripts/test_timings.py``'s
    ``load_timing_report_safe`` + ``resolve_file_weights``, falling back deterministically
    when timing data is missing, stale, or malformed (independent of OS line endings or
    worker-local caches).
    """
    unique = sorted(dict.fromkeys(p.replace("\\", "/") for p in rel_paths if str(p).strip()))
    if not unique:
        return []
    bucket_count = max(1, min(workers, len(unique)))
    if bucket_count == 1:
        return [unique]

    weights: dict[str, int]
    if file_weights is not None:
        normalized_map = {str(k).replace("\\", "/"): v for k, v in file_weights.items()}
        weights = {}
        for rel in unique:
            raw = normalized_map.get(rel)
            if isinstance(raw, (int, float)) and not isinstance(raw, bool) and raw > 0:
                weights[rel] = max(1, int(round(raw)))
            else:
                weights[rel] = 1000
    else:
        timings = _load_timings_module(backend_dir)
        if timings is not None:
            report = timing_report
            if report is None:
                resolved_path = _default_weights_file(backend_dir) if weights_path is _UNSET_WEIGHTS else weights_path
                report, _warning = timings.load_timing_report_safe(resolved_path)
            weights, _details = timings.resolve_file_weights(unique, report)
        else:
            weights = {rel: 1000 for rel in unique}

    assignment = assign_balanced_shards(weights, bucket_count)
    buckets: list[list[str]] = [[] for _ in range(bucket_count)]
    for rel in unique:
        buckets[assignment[rel] - 1].append(rel)
    return [bucket for bucket in buckets if bucket]


def extract_domain_suites(suites: list[str] | tuple[str, ...]) -> tuple[str, ...]:
    """Return validated domain suite names present in a suite list."""
    valid = set(DOMAIN_SUITES) | set(LAYER_MARKERS) | set(SUITE_ALIASES)
    domains: list[str] = []
    for raw in suites:
        token = raw.strip()
        if not token:
            continue
        if token not in valid:
            raise ValueError(
                f"Unknown backend suite {token!r}; valid suites: {', '.join(sorted(valid))}"
            )
        mapped = SUITE_ALIASES.get(token, token)
        if mapped in DOMAIN_SUITES and mapped not in domains:
            domains.append(mapped)
    return tuple(domains)


def extract_layer_suites(suites: list[str] | tuple[str, ...]) -> tuple[str, ...]:
    """Return validated execution-layer names (resolving aliases like 'fast' -> 'unit')."""
    valid = set(DOMAIN_SUITES) | set(LAYER_MARKERS) | set(SUITE_ALIASES)
    layers: list[str] = []
    for raw in suites:
        token = raw.strip()
        if not token:
            continue
        if token not in valid:
            raise ValueError(
                f"Unknown backend suite {token!r}; valid suites: {', '.join(sorted(valid))}"
            )
        mapped = SUITE_ALIASES.get(token, token)
        if mapped in LAYER_MARKERS and mapped not in layers:
            layers.append(mapped)
    return tuple(layers)


def resolve_suite_expression(suites: list[str] | tuple[str, ...]) -> str:
    """Turn suite names/aliases into a pytest -m marker expression."""
    valid = set(DOMAIN_SUITES) | set(LAYER_MARKERS) | set(SUITE_ALIASES)
    resolved: list[str] = []
    for raw in suites:
        token = raw.strip()
        if not token:
            continue
        if token not in valid:
            raise ValueError(
                f"Unknown backend suite {token!r}; valid suites: {', '.join(sorted(valid))}"
            )
        mapped = SUITE_ALIASES.get(token, token)
        if mapped not in resolved:
            resolved.append(mapped)
    if not resolved:
        return ""
    domains = [name for name in resolved if name in DOMAIN_SUITES]
    layers = [name for name in resolved if name in LAYER_MARKERS]
    parts: list[str] = []
    if domains:
        parts.append(" or ".join(domains) if len(domains) > 1 else domains[0])
    if layers:
        layer_expr = " or ".join(layers) if len(layers) > 1 else layers[0]
        parts.append(f"({layer_expr})" if len(layers) > 1 and domains else layer_expr)
    if len(parts) == 2:
        left = f"({parts[0]})" if len(domains) > 1 else parts[0]
        return f"{left} and {parts[1]}"
    return parts[0]


@dataclass(frozen=True)
class ChangedPlan:
    scopes: tuple[str, ...]
    backend_suites: tuple[str, ...]
    backend_paths: tuple[str, ...]
    full_fallback: bool
    reasons: tuple[str, ...]


_COMBAT_MODULES = frozenset({
    "grid.py",
    "pathfinding.py",
    "los.py",
    "combat.py",
    "combat_log.py",
    "combat_preview.py",
    "deployment.py",
    "ai.py",
    "tactical_checks.py",
    "game_deployment.py",
    "game_initiative.py",
    "game_playback.py",
    "game_reactions.py",
    "game_visibility.py",
    "game_decisions.py",
    "game_monsters.py",
})

_RULES_PREFIXES = (
    "game_c",
    "game_l2",
    "game_w4",
    "game_wave_",
    "game_status",
    "game_focused_",
    "game_chromatic",
    "game_spell_",
    "game_web",
)

_RULES_MODULES = frozenset({
    "bard_checks.py",
    "feature_choices.py",
    "consumables.py",
    "gear.py",
    "character_art.py",
})

_MEASURED_PREFIXES = (
    "game_botanical_",
    "game_authored_",
    "game_monster_web",
    "game_measured_",
)

_REGIONAL_CAMPAIGN_ONLY_ADV = frozenset({
    "smoking_bay_operations.py",
})

_REGIONAL_CAMPAIGN_INFRA_ADV = frozenset({
    "borders_operations.py",
    "raven_operations.py",
    "vasan_operations.py",
    "raven_balance.py",
    "viz_economy.py",
    "lunar_calendar.py",
})

_REGIONAL_CAMPAIGN_RULES_INFRA_ADV = frozenset({
    "legacy_operations.py",
    "legacy_balance.py",
    "k1_factions.py",
    "k3_travel.py",
})

_STANDALONE_BALANCE_ADV = frozenset({
    "borders_balance.py",
    "vasan_balance.py",
    "smoking_bay_balance.py",
})

_CAMPAIGN_HELPER_TOKENS = (
    "undercastle",
    "bm",
    "campaign",
    "borders",
    "legacy",
    "raven",
    "vasan",
    "smoking_bay",
    "restructuring",
)

_DOCS_ONLY_EXACT = frozenset({"README.md", "PLAN.md", "NOTICE", "ASSETS.md"})

_TEST_IMPORT_CACHE: dict[tuple[Path, int, int], frozenset[str]] = {}


def _normalize_changed_path(raw: str) -> str:
    path = raw.replace("\\", "/")
    while "//" in path:
        path = path.replace("//", "/")
    while path.startswith("./"):
        path = path[2:]
    return path.lstrip("/")


def _extract_imported_test_stems(path: Path, text: str) -> frozenset[str]:
    """Return top-level and tests-local module stems imported by a Python file."""
    try:
        stat = path.stat()
        cache_key: tuple[Path, int, int] | None = (path.resolve(), stat.st_mtime_ns, stat.st_size)
    except OSError:
        cache_key = None
    if cache_key is not None and cache_key in _TEST_IMPORT_CACHE:
        return _TEST_IMPORT_CACHE[cache_key]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        stems: frozenset[str] = frozenset()
    else:
        found: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.name
                    found.add(name.split(".")[0])
                    if name.startswith("tests."):
                        parts = name.split(".")
                        if len(parts) >= 2:
                            found.add(parts[1])
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if node.level > 0:
                    if mod:
                        found.add(mod.split(".")[0])
                    else:
                        for alias in node.names:
                            found.add(alias.name)
                elif mod == "tests":
                    for alias in node.names:
                        found.add(alias.name)
                elif mod.startswith("tests."):
                    parts = mod.split(".")
                    if len(parts) >= 2:
                        found.add(parts[1])
                elif mod:
                    found.add(mod.split(".")[0])
        stems = frozenset(found)
    if cache_key is not None:
        _TEST_IMPORT_CACHE[cache_key] = stems
    return stems


def _load_test_sources(tests_dir: Path) -> dict[Path, str]:
    if not tests_dir.is_dir():
        return {}
    sources: dict[Path, str] = {}
    for py_file in sorted(tests_dir.glob("*.py")):
        try:
            sources[py_file] = py_file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
    return sources


def _find_test_consumers(
    tests_dir: Path,
    target_stems: set[str] | frozenset[str] = frozenset(),
    text_needles: tuple[str, ...] = (),
    fixture_subdir: str | None = None,
    *,
    sources: dict[Path, str] | None = None,
) -> tuple[tuple[str, ...], bool]:
    """Discover tests/test_*.py files consuming a shared test helper or fixture.

    Follows transitive helper -> helper -> test_*.py imports while stopping at
    test_*.py boundaries. Also reports whether conftest.py depends on the target.
    """
    loaded_sources = sources if sources is not None else _load_test_sources(tests_dir)
    if not loaded_sources:
        return (), False

    consumers: set[str] = set()
    touches_conftest = False
    frontier_stems: set[str] = set(target_stems)
    visited_stems: set[str] = set()

    if text_needles or fixture_subdir:
        for py_file, text in loaded_sources.items():
            matched = any(needle in text for needle in text_needles)
            if not matched and fixture_subdir and "fixtures" in text and fixture_subdir in text:
                matched = True
            if matched:
                if py_file.name == "conftest.py":
                    touches_conftest = True
                elif py_file.name.startswith("test_"):
                    consumers.add(f"tests/{py_file.name}")
                elif py_file.name != "suite_registry.py":
                    frontier_stems.add(py_file.stem)

    while frontier_stems:
        stem = frontier_stems.pop()
        if not stem or stem in visited_stems:
            continue
        visited_stems.add(stem)
        for py_file, text in loaded_sources.items():
            if py_file.stem == stem or stem not in text:
                continue
            if stem in _extract_imported_test_stems(py_file, text):
                if py_file.name == "conftest.py":
                    touches_conftest = True
                elif py_file.name.startswith("test_"):
                    consumers.add(f"tests/{py_file.name}")
                elif py_file.name != "suite_registry.py":
                    frontier_stems.add(py_file.stem)

    return tuple(sorted(consumers)), touches_conftest


def find_test_helper_consumers(tests_dir: Path, helper_rel: str) -> tuple[str, ...]:
    """Return sorted tests/test_*.py paths importing or referencing a test helper/fixture."""
    cleaned = _normalize_changed_path(helper_rel)
    if cleaned.startswith("engine-backend/"):
        cleaned = cleaned.removeprefix("engine-backend/")
    if cleaned.startswith("tests/"):
        cleaned = cleaned.removeprefix("tests/")
    p = PurePosixPath(cleaned)
    stems = {p.stem} if p.name.endswith(".py") else set()
    needles: list[str] = []
    fixture_subdir: str | None = None
    if "/" in cleaned or not p.name.endswith(".py"):
        needles.append(cleaned)
        if len(p.parts) <= 2:
            needles.append(p.name)
        if cleaned.startswith("fixtures/") and len(p.parts) >= 3:
            needles.append(f"fixtures/{p.parts[1]}")
            if len(p.parts[1]) >= 4:
                fixture_subdir = p.parts[1]
    consumers, _ = _find_test_consumers(
        tests_dir,
        stems,
        tuple(dict.fromkeys(needles)),
        fixture_subdir=fixture_subdir,
    )
    return consumers


def plan_changed_targets(
    changed_paths: list[str] | tuple[str, ...],
    *,
    backend_dir: Path | None = None,
) -> ChangedPlan:
    """Map repo-relative changed paths to the minimal safe verification plan."""
    base_backend = (backend_dir if backend_dir is not None else _BACKEND_DIR).resolve()
    tests_dir = base_backend / "tests"
    normalized = sorted({_normalize_changed_path(p) for p in changed_paths if p.strip()})
    if not normalized:
        return ChangedPlan((), (), (), False, ("No changed files detected",))

    scopes: set[str] = set()
    backend_suites: set[str] = set()
    direct_test_paths: set[str] = set()
    helper_consumer_test_paths: set[str] = set()
    backend_non_test_changed = False
    reasons: list[str] = []
    unmapped: list[str] = []
    cached_test_sources: dict[Path, str] | None = None

    def get_test_sources() -> dict[Path, str]:
        nonlocal cached_test_sources
        if cached_test_sources is None:
            cached_test_sources = _load_test_sources(tests_dir)
        return cached_test_sources

    def add(scope_set: tuple[str, ...], suites: tuple[str, ...] = (), *, reason: str) -> None:
        scopes.update(scope_set)
        backend_suites.update(suites)
        if reason not in reasons:
            reasons.append(reason)

    for rel in normalized:
        p = PurePosixPath(rel)
        parts = p.parts
        name = p.name

        # Agent instructions, adapters & MCP configuration (including scoped AGENTS.md)
        if (
            rel in {"AGENTS.md", "CLAUDE.md", "map-visualizer/AGENTS.md", "map-visualizer/CLAUDE.md", "engine-backend/AGENTS.md", ".mcp.json"}
            or rel.startswith((".agents/", ".cursor/", "config/"))
        ):
            add(("catalogs",), reason="agent config changed -> catalogs")
            continue

        # Frontend visualizer
        if parts[0] == "map-visualizer":
            if rel.startswith("map-visualizer/public/assets/"):
                add(("assets",), reason="public asset copy changed -> assets")
            else:
                add(("frontend",), reason="map-visualizer changed -> frontend")
            continue

        # Assets & manifests
        if parts[0] == "assets" or rel == "assets_index.json":
            add(("assets",), reason="assets or manifest changed -> assets")
            continue

        # Reviewed text catalogs
        if rel.startswith("content/text/"):
            add(("text", "contracts", "backend"), ("contracts",), reason="content/text changed -> text + contracts")
            backend_non_test_changed = True
            continue

        # Adventure source / freeze / import docs
        if rel.startswith(("docs/adventures/", "story/")):
            add(("contracts", "freezes", "text"), reason="adventure docs/story changed -> contracts + freezes + text")
            continue

        if rel in {"docs/qa-fixtures.md", "docs/import-capabilities.json", "CAPABILITIES.md"}:
            add(("catalogs",), reason="generated catalog doc changed -> catalogs")
            continue

        # Pure prose / engineering notes (no executable checks required)
        if rel in _DOCS_ONLY_EXACT or rel.startswith(("docs/", "learnings/", "prompts/")):
            if "docs-only change (no runtime impact)" not in reasons:
                reasons.append("docs-only change (no runtime impact)")
            continue

        # Scripts
        if parts[0] == "scripts":
            if name in {"validate_assets.py", "sync_assets.py", "decode_assets.cjs", "audit_presentation.cjs", "asset_mapping_types.json"}:
                add(("assets", "backend"), ("infra",), reason="asset script changed -> assets + infra tests")
                backend_non_test_changed = True
            elif name == "text_assets.py":
                add(("text", "backend"), ("contracts",), reason="text_assets script changed -> text + contracts tests")
                backend_non_test_changed = True
            elif name.startswith("adventure_candidates") or name in {
                "ir_contract.py", "intake_source.py", "render_source_review.py",
                "check_undercastle_erratum.py", "undercastle_extension_surface.py",
                "check_freeze_release.py",
            }:
                add(("contracts", "freezes", "backend"), ("contracts",), reason="contract/freeze script changed -> contracts + freezes")
                backend_non_test_changed = True
            elif name in {"capabilities.py", "c2_inventory.py", "import_capabilities.py", "sync_agent_config.py"}:
                add(("catalogs",), reason="catalog script changed -> catalogs")
            elif name == "check_combat_rules_replay.py":
                add(
                    ("contracts", "backend"),
                    ("blackmarsh_campaign", "combat"),
                    reason="combat rules replay checker changed -> contracts + blackmarsh_campaign + combat",
                )
                backend_non_test_changed = True
            elif name == "check_invariants.py":
                add(("catalogs", "backend"), ("infra",), reason="invariant script changed -> catalogs + infra tests")
                backend_non_test_changed = True
            elif name in {"verify.py", "test_timings.py", "backend_test_timings.json"} or name.startswith("qa"):
                add(("backend", "catalogs"), ("infra",), reason="verify/timing/qa script changed -> infra tests + catalogs")
                backend_non_test_changed = True
            else:
                unmapped.append(rel)
            continue

        # Backend
        if parts[0] == "engine-backend":
            if rel.startswith("engine-backend/tests/"):
                backend_rel = rel.removeprefix("engine-backend/")
                tests_sub = rel.removeprefix("engine-backend/tests/")
                full_test_path = base_backend / backend_rel

                if len(parts) == 3 and name.startswith("test_") and name.endswith(".py"):
                    if full_test_path.is_file():
                        scopes.add("backend")
                        direct_test_paths.add(backend_rel)
                        reasons.append(f"test file changed -> {name}")
                    else:
                        consumers, touches_conftest = _find_test_consumers(
                            tests_dir, {p.stem}, sources=get_test_sources()
                        )
                        if touches_conftest:
                            add(("backend",), ("infra",), reason=f"deleted test file {name} referenced by conftest -> infra")
                            backend_non_test_changed = True
                        if consumers:
                            scopes.add("backend")
                            helper_consumer_test_paths.update(consumers)
                            reasons.append(
                                f"deleted test file {name} still imported -> {len(consumers)} consumer test(s)"
                            )
                        elif not touches_conftest:
                            reasons.append(f"deleted test file skipped -> {name} (no remaining consumers)")
                elif len(parts) == 3 and name in {"conftest.py", "suite_registry.py"}:
                    add(("backend",), ("infra",), reason="test harness config changed -> infra tests")
                    backend_non_test_changed = True
                elif len(parts) == 3 and name.endswith(".py"):
                    consumers, touches_conftest = _find_test_consumers(
                        tests_dir, {p.stem}, sources=get_test_sources()
                    )
                    if touches_conftest:
                        add(("backend",), ("infra",), reason=f"test helper {name} imported by conftest -> infra tests")
                        backend_non_test_changed = True
                    if consumers:
                        scopes.add("backend")
                        helper_consumer_test_paths.update(consumers)
                        reasons.append(f"test helper {name} changed -> {len(consumers)} consumer test(s)")
                    elif not touches_conftest:
                        if full_test_path.is_file():
                            lower = name.lower()
                            suite = (
                                "blackmarsh_campaign"
                                if any(tok in lower for tok in _CAMPAIGN_HELPER_TOKENS)
                                else "combat"
                            )
                            add(
                                ("backend",),
                                (suite, "infra"),
                                reason=f"test helper {name} changed (no importers yet) -> {suite} + infra",
                            )
                            backend_non_test_changed = True
                        else:
                            reasons.append(f"deleted test helper skipped -> {name} (no remaining consumers)")
                else:
                    # Nested fixture or non-Python support file under engine-backend/tests/
                    sub_path = PurePosixPath(tests_sub)
                    needles = [tests_sub]
                    fixture_subdir: str | None = None
                    if len(sub_path.parts) <= 2:
                        needles.append(name)
                    if tests_sub.startswith("fixtures/") and len(sub_path.parts) >= 3:
                        needles.append(f"fixtures/{sub_path.parts[1]}")
                        if len(sub_path.parts[1]) >= 4:
                            fixture_subdir = sub_path.parts[1]
                    stems = {p.stem} if name.endswith(".py") else set()
                    consumers, touches_conftest = _find_test_consumers(
                        tests_dir,
                        stems,
                        tuple(dict.fromkeys(needles)),
                        fixture_subdir=fixture_subdir,
                        sources=get_test_sources(),
                    )
                    if touches_conftest:
                        add(("backend",), ("infra",), reason=f"test fixture {tests_sub} used by conftest -> infra tests")
                        backend_non_test_changed = True
                    if consumers:
                        scopes.add("backend")
                        helper_consumer_test_paths.update(consumers)
                        reasons.append(f"test fixture {tests_sub} changed -> {len(consumers)} consumer test(s)")
                    elif not touches_conftest:
                        if full_test_path.is_file():
                            lower = tests_sub.lower()
                            if any(tok in lower for tok in _CAMPAIGN_HELPER_TOKENS):
                                suites = ("blackmarsh_campaign", "infra")
                            elif "combat" in lower:
                                suites = ("combat", "infra")
                            else:
                                suites = ("infra",)
                            add(
                                ("backend",),
                                suites,
                                reason=f"test fixture {tests_sub} changed -> {' + '.join(suites)}",
                            )
                            backend_non_test_changed = True
                        else:
                            reasons.append(f"deleted test fixture skipped -> {tests_sub} (no remaining consumers)")
                continue

            if name in {"pyproject.toml", "uv.lock"}:
                add(("backend",), ("infra",), reason="backend dependency/pytest config changed -> infra tests")
                backend_non_test_changed = True
                continue

            backend_non_test_changed = True

            if rel.startswith("engine-backend/srd/"):
                srd_sub = rel.removeprefix("engine-backend/srd/")
                if srd_sub == "underwater.py":
                    add(
                        ("backend", "catalogs"),
                        ("combat", "rules", "blackmarsh_campaign", "infra"),
                        reason="srd/underwater.py changed -> combat + rules + blackmarsh_campaign + infra + catalogs",
                    )
                elif srd_sub.startswith("creatures_"):
                    add(
                        ("backend", "catalogs"),
                        ("combat", "rules", "blackmarsh_campaign", "infra"),
                        reason=f"regional creature module srd/{srd_sub} changed -> combat + rules + blackmarsh_campaign + infra + catalogs",
                    )
                else:
                    add(("backend", "catalogs"), ("rules", "combat"), reason="engine-backend/srd changed -> rules + combat + catalogs")
                continue

            if rel.startswith("engine-backend/adventure/"):
                adv_sub = rel.removeprefix("engine-backend/adventure/")
                if adv_sub.startswith("botanical_"):
                    add(("backend",), ("blackmarsh_measured", "blackmarsh_campaign"), reason="botanical adventure module changed -> blackmarsh_measured + blackmarsh_campaign")
                elif adv_sub == "program_identity.py":
                    add(
                        ("backend",),
                        ("rules", "blackmarsh_campaign", "blackmarsh_measured"),
                        reason="adventure/program_identity.py changed -> rules + blackmarsh_campaign + blackmarsh_measured",
                    )
                elif adv_sub in _REGIONAL_CAMPAIGN_ONLY_ADV:
                    add(("backend",), ("blackmarsh_campaign",), reason=f"regional module {adv_sub} changed -> blackmarsh_campaign")
                elif adv_sub in _REGIONAL_CAMPAIGN_INFRA_ADV:
                    add(("backend",), ("blackmarsh_campaign", "infra"), reason=f"regional module {adv_sub} changed -> blackmarsh_campaign + infra")
                elif adv_sub in _REGIONAL_CAMPAIGN_RULES_INFRA_ADV:
                    add(("backend",), ("rules", "blackmarsh_campaign", "infra"), reason=f"regional module {adv_sub} changed -> rules + blackmarsh_campaign + infra")
                elif adv_sub in _STANDALONE_BALANCE_ADV:
                    add(("backend",), ("infra",), reason=f"balance module {adv_sub} changed -> infra")
                elif adv_sub.endswith("_balance.py"):
                    add(("backend",), ("blackmarsh_campaign", "infra"), reason=f"balance module {adv_sub} changed -> blackmarsh_campaign + infra")
                elif adv_sub.endswith("_operations.py"):
                    add(("backend",), ("blackmarsh_campaign", "infra"), reason=f"regional operations module {adv_sub} changed -> blackmarsh_campaign + infra")
                elif adv_sub in {"source_intake.py", "source_review.py"}:
                    add(("backend", "contracts"), ("contracts",), reason=f"source module {adv_sub} changed -> contracts")
                elif adv_sub.startswith("fixtures/"):
                    fix_lower = adv_sub.lower()
                    if "blackmarsh_botanical" in fix_lower:
                        add(
                            ("backend", "contracts"),
                            ("blackmarsh_campaign", "blackmarsh_measured", "contracts"),
                            reason=f"botanical fixture {adv_sub} changed -> blackmarsh_campaign + blackmarsh_measured + contracts",
                        )
                    elif "blackmarsh_legacy" in fix_lower:
                        add(
                            ("backend", "contracts"),
                            ("rules", "blackmarsh_campaign", "infra"),
                            reason=f"regional fixture {adv_sub} changed -> rules + blackmarsh_campaign + infra + contracts",
                        )
                    elif any(
                        tok in fix_lower
                        for tok in ("blackmarsh_borders", "blackmarsh_raven", "blackmarsh_vasan", "blackmarsh_smoking_bay")
                    ):
                        add(
                            ("backend", "contracts"),
                            ("blackmarsh_campaign", "infra"),
                            reason=f"regional fixture {adv_sub} changed -> blackmarsh_campaign + infra + contracts",
                        )
                    elif "blackmarsh_" in fix_lower:
                        add(
                            ("backend", "contracts", "freezes"),
                            ("contracts", "blackmarsh_campaign"),
                            reason=f"blackmarsh fixture {adv_sub} changed -> contracts + freezes + blackmarsh_campaign",
                        )
                    else:
                        add(
                            ("backend", "contracts"),
                            ("adventures", "contracts"),
                            reason=f"adventure fixture {adv_sub} changed -> adventures + contracts",
                        )
                elif adv_sub.startswith(("candidate", "ir", "text_")) or adv_sub in {"validate.py", "loader.py", "srd_ref.py", "rewards.py"}:
                    add(("backend", "contracts", "freezes"), ("contracts", "adventures"), reason="IR/candidate module changed -> contracts + freezes + adventures")
                elif adv_sub.startswith(("campaign", "district", "composition")):
                    add(("backend", "contracts"), ("blackmarsh_campaign", "contracts"), reason="campaign/district module changed -> blackmarsh_campaign + contracts")
                else:
                    add(("backend", "contracts"), ("adventures", "rules"), reason="adventure runtime module changed -> adventures + rules + contracts")
                continue

            if name in _COMBAT_MODULES:
                add(("backend",), ("combat", "rules"), reason=f"{name} changed -> combat + rules")
                continue

            if name == "game_smoking_bay.py":
                add(
                    ("backend",),
                    ("combat", "rules", "blackmarsh_campaign"),
                    reason="game_smoking_bay.py changed -> combat + rules + blackmarsh_campaign",
                )
                continue

            if name == "borders_api.py":
                add(("backend",), ("blackmarsh_campaign", "infra"), reason="borders_api.py changed -> blackmarsh_campaign + infra")
                continue

            if name == "legacy_api.py":
                add(("backend",), ("rules", "blackmarsh_campaign", "infra"), reason="legacy_api.py changed -> rules + blackmarsh_campaign + infra")
                continue

            if name == "runtime_ids.py":
                add(
                    ("backend",),
                    ("combat", "rules", "blackmarsh_campaign", "blackmarsh_measured"),
                    reason="runtime_ids.py changed -> combat + rules + blackmarsh_campaign + blackmarsh_measured",
                )
                continue

            if name.startswith(_RULES_PREFIXES) or name in _RULES_MODULES:
                add(("backend", "catalogs"), ("rules", "combat"), reason=f"{name} changed -> rules + combat + catalogs")
                continue

            if name.startswith(_MEASURED_PREFIXES):
                add(("backend",), ("blackmarsh_measured", "blackmarsh_campaign"), reason=f"{name} changed -> blackmarsh_measured + blackmarsh_campaign")
                continue

            if name == "campaign_presentation_botanical.py":
                add(
                    ("backend",),
                    ("blackmarsh_campaign", "blackmarsh_measured"),
                    reason="campaign_presentation_botanical.py changed -> blackmarsh_campaign + blackmarsh_measured",
                )
                continue

            if name.startswith(("campaign_arcs", "campaign_arc_")):
                add(("backend",), ("blackmarsh_campaign",), reason=f"regional arc module {name} changed -> blackmarsh_campaign")
                continue

            if name == "combat_rules_version.py":
                add(
                    ("backend", "contracts"),
                    ("blackmarsh_campaign", "combat"),
                    reason="combat_rules_version.py changed -> blackmarsh_campaign + combat + contracts",
                )
                continue

            if name.startswith("campaign_") or name == "game_district_summons.py":
                add(("backend",), ("blackmarsh_campaign",), reason=f"{name} changed -> blackmarsh_campaign")
                continue

            if name == "session_runtime.py":
                add(
                    ("backend", "catalogs"),
                    ("adventures", "blackmarsh_campaign", "infra"),
                    reason="session_runtime.py changed -> adventures + blackmarsh_campaign + infra + catalogs",
                )
                continue

            if name in {"demo_catalog.py", "game_demos.py", "game_visual_fixtures.py", "persist.py", "storage_records.py", "parties.py", "party_api.py"}:
                add(("backend", "catalogs"), ("infra", "adventures"), reason=f"{name} changed -> infra + adventures + catalogs")
                continue

            if name in {"game.py", "models.py", "main.py", "game_setup.py"}:
                add(("backend", "catalogs"), ("combat", "rules", "adventures", "infra"), reason=f"core {name} changed -> combat + rules + adventures + infra + catalogs")
                continue

            unmapped.append(rel)
            continue

        # Workflow or root/unknown files
        unmapped.append(rel)

    if unmapped:
        return ChangedPlan(
            scopes=ALL_SCOPES,
            backend_suites=(),
            backend_paths=(),
            full_fallback=True,
            reasons=tuple(reasons + [f"unmapped path(s) {', '.join(unmapped[:3])} -> full non-browser fallback"]),
        )

    ordered_scopes = tuple(s for s in ALL_SCOPES if s in scopes)
    selected_test_paths = tuple(sorted(direct_test_paths | helper_consumer_test_paths))
    if not backend_non_test_changed and selected_test_paths:
        # Only test_*.py files and/or test helpers/fixtures with resolved consumers changed:
        # run those exact test files directly!
        return ChangedPlan(
            scopes=ordered_scopes,
            backend_suites=(),
            backend_paths=selected_test_paths,
            full_fallback=False,
            reasons=tuple(reasons),
        )

    # Mixed diff (runtime code + explicit test files/helper consumers):
    # Preserve the runtime-affected domain suites AND keep explicit changed test paths in
    # backend_paths so scripts/verify.py can union select_domain_files(selected_domains)
    # with explicit changed test files without pulling in unrelated cross-domain files or
    # deselecting explicit changed test files via `-m`.
    ordered_suites = tuple(s for s in DOMAIN_SUITES if s in backend_suites)
    return ChangedPlan(
        scopes=ordered_scopes,
        backend_suites=ordered_suites,
        backend_paths=selected_test_paths,
        full_fallback=False,
        reasons=tuple(reasons),
    )
