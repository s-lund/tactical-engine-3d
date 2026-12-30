"""Repeatable campaign request benchmark and profiling harness (R6 Task H1).

Measures HTTP campaign request latency, program-check counts/digests, recursive
graph-walk cost, projection cost, and instrumentation overhead across three
disposable workloads without skipping or altering any backend validation:

1. ``harbor-temple`` — Eight alternating Harbor <-> Temple moves (4 round trips)
   comparing baseline ``helper_reads`` (two extra ``GET /campaigns/active`` calls
   per travel, matching ``19d20985`` ``test_campaign_api.py``) against
   ``direct_posts`` (zero extra ``GET``s, taking revision & exit ID from the last
   successful ``POST`` response), verifying equal final states including RNG.
2. ``regional`` — Disposable L5 campaign entering Borders Slice 1 and performing
   regional travel and local movement via the HTTP ``Tab`` session protocol.
3. ``measured`` — Disposable expedition positioned inside the authored Botanical
   Dwellings measured scene (``loc.bmb.herbarium``), executing a measured room-map
   read (``GET /campaigns/{id}/quiet-movement``) and a quiet-movement step
   (``quiet_move_begin`` + ``quiet_move_continue`` playback settlement).

4. ``combat-regional`` / ``combat-district`` (each also with ``-autosave``) - A
   scripted player fights a fixed number of requests in a regional arena (Smoking
   Bay maelstrom, level 8) or a district fight (Harbor landing, level 1). Reports
   the time of a single request, and hashes every reply (generated UUIDs replaced
   by their order of appearance) so two builds can be compared reply by reply.

All runs execute against disposable ``tempfile.TemporaryDirectory`` data roots
and never read or modify ``engine-backend/data/`` or captured test fixtures.

Usage from repository root:
    uv run --project engine-backend --locked python scripts/benchmark_campaign.py --self-check
    uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode all --repeats 3 --json-out tmp/h1-benchmark.json
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import inspect
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
from statistics import median
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "engine-backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

SCHEMA_VERSION = 1
REPORT_FORMAT = "tactical-engine.campaign-benchmark"
DEFAULT_SEED = 20261214
DEFAULT_REPEATS = 3
DEFAULT_UNINSTRUMENTED_REPEATS = 1

HARBOR_TEMPLE_SEQUENCE: tuple[str, ...] = (
    "temple",
    "harbor",
    "temple",
    "harbor",
    "temple",
    "harbor",
    "temple",
    "harbor",
)

REGIONAL_SEQUENCE: tuple[tuple[str, str, str, dict[str, Any]], ...] = (
    ("enter_borders_slice1", "hub", "enter_borders", {"slice": "slice1"}),
    ("travel_0913_to_0912", "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912"}),
    ("accept_signal_watch", "borders", "accept_signal_watch", {}),
    ("move_to_signal_tower", "borders", "move_local", {"destination": "loc.bmb1.signal_tower"}),
    ("move_to_fishing_dock", "borders", "move_local", {"destination": "loc.bmb1.fishing_dock"}),
    ("return_0912_to_0913", "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912", "reverse": True}),
)

L5_PARTY_SPECS: tuple[tuple[str, str, str, str, str], ...] = (
    ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
    ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
    ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
    ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
)


L8_PARTY_SPECS: tuple[tuple[str, str, str, str, str], ...] = (
    ("h1", "Ada", "fighter", "champion", "soldier"),
    ("h2", "Ember", "sorcerer", "draconic_sorcery", "sage"),
    ("h3", "Dawn", "cleric", "life_domain", "acolyte"),
    ("h4", "Shade", "rogue", "thief", "criminal"),
)

REGIONAL_COMBAT_LAUNCH: tuple[tuple[str, str, dict[str, Any]], ...] = (
    ("hub", "enter_smoking_bay", {"slice": "slice1"}),
    ("smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"}),
    ("smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True}),
    ("smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"}),
    ("smoking_bay", "start_tactical_combat", {"encounter_id": "encounter.bmsb.0909_maelstrom"}),
)

COMBAT_REQUESTS = 40
COMBAT_MODES: tuple[str, ...] = (
    "combat-regional", "combat-regional-autosave", "combat-district", "combat-district-autosave",
)
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def _round_sec(value: float) -> float:
    return round(float(value), 6)


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _sha256_json(obj: Any) -> str:
    return hashlib.sha256(_canonical_json(obj).encode("utf-8")).hexdigest()


def _git_metadata() -> dict[str, Any]:
    revision = "unknown"
    dirty = None
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            revision = proc.stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if status.returncode == 0:
            dirty = bool(status.stdout.strip())
    except OSError:
        pass
    return {"git_revision": revision, "git_dirty": dirty}


def _inspect_targets() -> dict[str, dict[str, Any]]:
    """Inspect all instrumentation monkeypatch targets without mutating runtime state."""
    import campaign_api
    import campaign_player
    import game_botanical_scene_elapsed
    import game_c5_revivify_inventory_delta

    targets: dict[str, tuple[Any, str]] = {
        "program_check": (game_botanical_scene_elapsed, "_program_pin"),
        "graph_traversal": (game_c5_revivify_inventory_delta, "_replay_fingerprint"),
        "projection": (campaign_player, "project"),
        "api_projection_binding": (campaign_api, "project"),
    }
    report: dict[str, dict[str, Any]] = {}
    for key, (module, attr) in targets.items():
        fn = getattr(module, attr, None)
        if fn is None or not callable(fn):
            raise RuntimeError(f"Missing or non-callable instrumentation target: {module.__name__}.{attr}")
        src_file = inspect.getsourcefile(fn)
        rel_file = (
            Path(src_file).resolve().relative_to(ROOT).as_posix()
            if src_file is not None
            else "unknown"
        )
        try:
            _, first_line = inspect.getsourcelines(fn)
        except OSError:
            first_line = -1
        report[key] = {
            "module": module.__name__,
            "symbol": attr,
            "file": rel_file,
            "line": first_line,
            "signature": str(inspect.signature(fn)),
            "function_id": id(fn),
        }
    report["api_projection_binding"]["matches_campaign_player_project"] = (
        campaign_api.project is campaign_player.project
    )
    return report


@dataclass
class _ActionCounters:
    step_index: int
    label: str
    action_seconds: float = 0.0
    http_gets: int = 0
    http_posts: int = 0
    program_check_count: int = 0
    program_check_seconds: float = 0.0
    graph_traversal_count: int = 0
    graph_traversal_seconds: float = 0.0
    projection_count: int = 0
    projection_seconds: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_index": self.step_index,
            "label": self.label,
            "action_seconds": _round_sec(self.action_seconds),
            "http_gets": self.http_gets,
            "http_posts": self.http_posts,
            "program_check_count": self.program_check_count,
            "program_check_seconds": _round_sec(self.program_check_seconds),
            "graph_traversal_count": self.graph_traversal_count,
            "graph_traversal_seconds": _round_sec(self.graph_traversal_seconds),
            "projection_count": self.projection_count,
            "projection_seconds": _round_sec(self.projection_seconds),
        }


@dataclass
class CampaignProfiler:
    """Monotonic pass-through profiler wrapping validation & projection targets.

    Every wrapped function ALWAYS calls the original implementation unmodified
    and returns its exact result (or propagates its exact exception).
    """

    enabled: bool = True
    program_check_count: int = 0
    program_check_seconds: float = 0.0
    program_identities: set[int] = field(default_factory=set)
    program_digests: set[str] = field(default_factory=set)
    program_check_by_arg_type: dict[str, int] = field(default_factory=dict)
    program_only_check_count: int = 0
    program_only_identities: set[int] = field(default_factory=set)
    program_only_digests: set[str] = field(default_factory=set)

    graph_traversal_count: int = 0
    graph_traversal_seconds: float = 0.0
    graph_traversal_via_program_check_count: int = 0
    graph_traversal_via_program_check_seconds: float = 0.0
    graph_traversal_direct_count: int = 0
    graph_traversal_direct_seconds: float = 0.0
    graph_traversal_by_arg_type: dict[str, int] = field(default_factory=dict)

    projection_count: int = 0
    projection_seconds: float = 0.0
    program_check_inside_projection_count: int = 0
    program_check_inside_projection_seconds: float = 0.0
    graph_traversal_inside_projection_count: int = 0
    graph_traversal_inside_projection_seconds: float = 0.0
    direct_graph_traversal_inside_projection_count: int = 0
    direct_graph_traversal_inside_projection_seconds: float = 0.0

    http_get_count: int = 0
    http_post_count: int = 0
    total_seconds: float = 0.0
    per_action: list[_ActionCounters] = field(default_factory=list)

    _pin_depth: int = 0
    _graph_depth: int = 0
    _proj_depth: int = 0
    _active_action: _ActionCounters | None = None

    def record_http(self, method: str) -> None:
        upper = method.upper()
        if upper == "GET":
            self.http_get_count += 1
            if self._active_action is not None:
                self._active_action.http_gets += 1
        elif upper == "POST":
            self.http_post_count += 1
            if self._active_action is not None:
                self._active_action.http_posts += 1

    @contextmanager
    def action_span(self, step_index: int, label: str):
        counters = _ActionCounters(step_index=step_index, label=label)
        prev = self._active_action
        self._active_action = counters
        start = time.perf_counter()
        try:
            yield counters
        finally:
            counters.action_seconds = time.perf_counter() - start
            self._active_action = prev
            self.per_action.append(counters)

    @contextmanager
    def install(self):
        if not self.enabled:
            start = time.perf_counter()
            try:
                yield self
            finally:
                self.total_seconds = time.perf_counter() - start
            return

        import campaign_api
        import campaign_player
        import game_botanical_scene_elapsed
        import game_c5_revivify_inventory_delta
        from adventure.composition_current import Program

        orig_program_pin = game_botanical_scene_elapsed._program_pin
        orig_replay_fp = game_c5_revivify_inventory_delta._replay_fingerprint
        orig_project = campaign_player.project
        orig_api_project = campaign_api.project
        patch_api_project = orig_api_project is orig_project

        def wrapped_program_pin(program):
            arg_type = f"{type(program).__module__}.{type(program).__qualname__}"
            is_program = isinstance(program, Program)
            in_proj = self._proj_depth > 0
            nested_pin = self._pin_depth > 0
            self._pin_depth += 1
            t0 = time.perf_counter()
            try:
                result = orig_program_pin(program)
            finally:
                elapsed = time.perf_counter() - t0
                self._pin_depth -= 1
            self.program_check_count += 1
            self.program_identities.add(id(program))
            self.program_digests.add(result)
            self.program_check_by_arg_type[arg_type] = self.program_check_by_arg_type.get(arg_type, 0) + 1
            if is_program:
                self.program_only_check_count += 1
                self.program_only_identities.add(id(program))
                self.program_only_digests.add(result)
            if not nested_pin:
                self.program_check_seconds += elapsed
                if in_proj:
                    self.program_check_inside_projection_count += 1
                    self.program_check_inside_projection_seconds += elapsed
                if self._active_action is not None:
                    self._active_action.program_check_count += 1
                    self._active_action.program_check_seconds += elapsed
            return result

        def wrapped_replay_fingerprint(snapshot):
            arg_type = f"{type(snapshot).__module__}.{type(snapshot).__qualname__}"
            via_pin = self._pin_depth > 0
            in_proj = self._proj_depth > 0
            nested_graph = self._graph_depth > 0
            self._graph_depth += 1
            t0 = time.perf_counter()
            try:
                result = orig_replay_fp(snapshot)
            finally:
                elapsed = time.perf_counter() - t0
                self._graph_depth -= 1
            self.graph_traversal_count += 1
            self.graph_traversal_by_arg_type[arg_type] = self.graph_traversal_by_arg_type.get(arg_type, 0) + 1
            if not nested_graph:
                self.graph_traversal_seconds += elapsed
                if via_pin:
                    self.graph_traversal_via_program_check_count += 1
                    self.graph_traversal_via_program_check_seconds += elapsed
                else:
                    self.graph_traversal_direct_count += 1
                    self.graph_traversal_direct_seconds += elapsed
                    if in_proj:
                        self.direct_graph_traversal_inside_projection_count += 1
                        self.direct_graph_traversal_inside_projection_seconds += elapsed
                if in_proj:
                    self.graph_traversal_inside_projection_count += 1
                    self.graph_traversal_inside_projection_seconds += elapsed
                if self._active_action is not None:
                    self._active_action.graph_traversal_count += 1
                    self._active_action.graph_traversal_seconds += elapsed
            return result

        def wrapped_project(session, *, notice=None, presentation=None):
            nested_proj = self._proj_depth > 0
            self._proj_depth += 1
            t0 = time.perf_counter()
            try:
                return orig_project(session, notice=notice, presentation=presentation)
            finally:
                elapsed = time.perf_counter() - t0
                self._proj_depth -= 1
                if not nested_proj:
                    self.projection_count += 1
                    self.projection_seconds += elapsed
                    if self._active_action is not None:
                        self._active_action.projection_count += 1
                        self._active_action.projection_seconds += elapsed

        game_botanical_scene_elapsed._program_pin = wrapped_program_pin
        game_c5_revivify_inventory_delta._replay_fingerprint = wrapped_replay_fingerprint
        campaign_player.project = wrapped_project
        if patch_api_project:
            campaign_api.project = wrapped_project

        start = time.perf_counter()
        try:
            yield self
        finally:
            self.total_seconds = time.perf_counter() - start
            game_botanical_scene_elapsed._program_pin = orig_program_pin
            game_c5_revivify_inventory_delta._replay_fingerprint = orig_replay_fp
            campaign_player.project = orig_project
            if patch_api_project:
                campaign_api.project = orig_api_project

    def to_metrics(self) -> dict[str, Any]:
        prog_outside_proj = max(0.0, self.program_check_seconds - self.program_check_inside_projection_seconds)
        direct_graph_outside_proj = max(
            0.0, self.graph_traversal_direct_seconds - self.direct_graph_traversal_inside_projection_seconds
        )
        other_work = max(
            0.0,
            self.total_seconds - prog_outside_proj - direct_graph_outside_proj - self.projection_seconds,
        )
        proj_excl = max(
            0.0,
            self.projection_seconds
            - self.program_check_inside_projection_seconds
            - self.direct_graph_traversal_inside_projection_seconds,
        )
        return {
            "instrumented": self.enabled,
            "total_seconds": _round_sec(self.total_seconds),
            "program_check_count": self.program_check_count,
            "unique_program_identities": len(self.program_identities),
            "unique_program_digests": len(self.program_digests),
            "program_check_seconds": _round_sec(self.program_check_seconds),
            "graph_traversal_seconds": _round_sec(self.graph_traversal_seconds),
            "projection_seconds": _round_sec(self.projection_seconds),
            "http_request_count": self.http_get_count + self.http_post_count,
            "http_get_count": self.http_get_count,
            "http_post_count": self.http_post_count,
            "breakdown": {
                "program_check_digests": sorted(self.program_digests),
                "program_check_by_arg_type": dict(sorted(self.program_check_by_arg_type.items())),
                "program_only_check_count": self.program_only_check_count,
                "program_only_unique_identities": len(self.program_only_identities),
                "program_only_unique_digests": len(self.program_only_digests),
                "graph_traversal_count": self.graph_traversal_count,
                "graph_traversal_via_program_check_count": self.graph_traversal_via_program_check_count,
                "graph_traversal_via_program_check_seconds": _round_sec(
                    self.graph_traversal_via_program_check_seconds
                ),
                "graph_traversal_direct_count": self.graph_traversal_direct_count,
                "graph_traversal_direct_seconds": _round_sec(self.graph_traversal_direct_seconds),
                "graph_traversal_by_arg_type": dict(sorted(self.graph_traversal_by_arg_type.items())),
                "projection_count": self.projection_count,
                "program_check_inside_projection_count": self.program_check_inside_projection_count,
                "program_check_inside_projection_seconds": _round_sec(
                    self.program_check_inside_projection_seconds
                ),
                "graph_traversal_inside_projection_count": self.graph_traversal_inside_projection_count,
                "graph_traversal_inside_projection_seconds": _round_sec(
                    self.graph_traversal_inside_projection_seconds
                ),
                "direct_graph_traversal_inside_projection_count": (
                    self.direct_graph_traversal_inside_projection_count
                ),
                "direct_graph_traversal_inside_projection_seconds": _round_sec(
                    self.direct_graph_traversal_inside_projection_seconds
                ),
                "projection_exclusive_seconds": _round_sec(proj_excl),
                "non_overlapping_seconds": {
                    "program_check_outside_projection": _round_sec(prog_outside_proj),
                    "direct_graph_traversal_outside_projection": _round_sec(direct_graph_outside_proj),
                    "projection_total": _round_sec(self.projection_seconds),
                    "other_request_work": _round_sec(other_work),
                },
            },
            "per_action": [item.to_dict() for item in self.per_action],
        }


class BenchTab:
    """HTTP tab client matching ``tests/test_session_runtime.py::Tab`` protocol."""

    def __init__(self, client: Any, *, session_id: str | None = None, profiler: CampaignProfiler | None = None):
        self.client = client
        self.session_id = session_id or str(uuid4())
        self.profiler = profiler
        self.revision = "0"
        self.incarnation = ""
        self.read_game_state(count_http=False)

    def read_game_state(self, *, count_http: bool = True) -> dict[str, Any]:
        response = self.client.get("/game/state", headers={"X-Game-Session": self.session_id})
        if count_http and self.profiler is not None:
            self.profiler.record_http("GET")
        assert response.status_code == 200, f"GET /game/state failed: {response.status_code} {response.text}"
        self.revision = response.headers["x-state-revision"]
        self.incarnation = response.headers["x-game-incarnation"]
        return response.json()

    def headers(self) -> dict[str, str]:
        return {
            "X-Game-Session": self.session_id,
            "X-Game-Incarnation": self.incarnation,
            "If-Match": self.revision,
            "X-Request-Id": str(uuid4()),
        }

    def get_active_campaign(self, *, count_http: bool = True) -> dict[str, Any]:
        response = self.client.get("/campaigns/active", headers={"X-Game-Session": self.session_id})
        if count_http and self.profiler is not None:
            self.profiler.record_http("GET")
        assert response.status_code == 200, f"GET /campaigns/active failed: {response.status_code} {response.text}"
        self.revision = response.headers["x-state-revision"]
        return response.json()

    def get_quiet_movement(
        self, campaign_id: str, *, hero: str | None = None, count_http: bool = True
    ) -> dict[str, Any]:
        params = {"hero": hero} if hero is not None else None
        response = self.client.get(
            f"/campaigns/{campaign_id}/quiet-movement",
            params=params,
            headers={"X-Game-Session": self.session_id},
        )
        if count_http and self.profiler is not None:
            self.profiler.record_http("GET")
        assert response.status_code == 200, (
            f"GET /campaigns/{campaign_id}/quiet-movement failed: {response.status_code} {response.text}"
        )
        return response.json()

    def post(self, path: str, body: Any = None, *, count_http: bool = True) -> Any:
        response = self.client.post(path, json=body, headers=self.headers())
        if count_http and self.profiler is not None:
            self.profiler.record_http("POST")
        if "x-state-revision" in response.headers:
            self.revision = response.headers["x-state-revision"]
        return response

    def post_json(self, path: str, body: Any = None, *, expected_status: int = 200, count_http: bool = True) -> dict[str, Any]:
        response = self.post(path, body, count_http=count_http)
        assert response.status_code == expected_status, (
            f"POST {path} returned {response.status_code} (expected {expected_status}): {response.text}"
        )
        return response.json()


@contextmanager
def _isolated_http_client(data_root: Path):
    """Mount FastAPI TestClient on a strictly disposable data root with a fresh SessionMiddleware."""
    import main
    from fastapi.testclient import TestClient
    from persist import JsonStore, get_store, set_store
    from session_runtime import SessionMiddleware

    production_data = (BACKEND / "data").resolve()
    resolved = data_root.resolve()
    if resolved == production_data or production_data in resolved.parents:
        raise RuntimeError(f"Refusing to run benchmark against production data directory: {resolved}")

    set_store(JsonStore(resolved))
    try:
        assert get_store().root.resolve() == resolved
        with TestClient(SessionMiddleware(main.app)) as client:
            yield client
    finally:
        set_store(None)


@contextmanager
def _seeded_campaign_creation(seed: int):
    """Inject a deterministic ``random.Random(seed)`` during setup-only campaign creation."""
    import campaign_player

    cls_obj = campaign_player.PlayerCampaignSession
    had_own = "create" in cls_obj.__dict__
    orig_descriptor = cls_obj.__dict__.get("create")
    orig_create = cls_obj.create

    @classmethod  # type: ignore[misc]
    def seeded_create(cls, store, ir, party, **kwargs):
        kwargs.setdefault("rng", random.Random(seed))
        return orig_create.__func__(cls, store, ir, party, **kwargs)

    cls_obj.create = seeded_create
    try:
        yield
    finally:
        if had_own:
            cls_obj.create = orig_descriptor
        else:
            delattr(cls_obj, "create")


def _copy_dir_contents(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        target = dst / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)


def _extract_final_state(
    data_root: Path,
    campaign_id: str,
    final_view: dict[str, Any],
) -> dict[str, Any]:
    """Capture canonical final state from both HTTP response and durable SQLite record."""
    from adventure.campaign_store import CampaignStore

    record = CampaignStore(data_root).get(campaign_id)
    state = record.snapshot.state
    rng_tuple = record.snapshot.rng.as_tuple()

    # Cross-check live HTTP view against durable SQLite record.
    assert final_view["revision"] == record.revision, (
        f"View revision {final_view['revision']} != durable revision {record.revision}"
    )
    assert final_view["view"]["location"] == state.location, (
        f"View location {final_view['view']['location']} != durable location {state.location}"
    )
    assert final_view["view"]["elapsed_rounds"] == state.elapsed_rounds, (
        f"View elapsed_rounds {final_view['view']['elapsed_rounds']} != durable {state.elapsed_rounds}"
    )

    party_resources: dict[str, Any] = {}
    view_party_by_id = {row["record"]["id"]: row for row in final_view["party"]}
    for hid in sorted(state.party.records):
        rec = state.party.records[hid]
        unit = state.party.units[hid]
        api_row = view_party_by_id[hid]
        party_resources[hid] = {
            "name": rec.name,
            "class_id": rec.class_id,
            "class_level": rec.class_level,
            "hp": unit.hp,
            "hp_max": unit.hp_max,
            "hp_max_reduction": unit.hp_max_reduction,
            "xp": rec.xp,
            "gold_gp": rec.gold_gp,
            "hit_dice_spent": unit.hit_dice_spent,
            "spell_slots": {
                str(rank): [getattr(unit, f"spell_slots_{rank}"), getattr(unit, f"spell_slots_{rank}_max")]
                for rank in (1, 2, 3, 4, 5, 6)
            },
            "feature_uses": dict(sorted(unit.feature_uses.items())),
            "conditions": sorted(unit.conditions),
            "light_state": rec.light_state,
            "carried": [item.model_dump(mode="json") for item in rec.carried],
            "api_resources": api_row["resources"],
        }

    regional_summary = None
    reg = final_view.get("regional_arcs")
    if reg is not None:
        borders = reg.get("borders")
        regional_summary = {
            "active_arc": reg.get("active_arc"),
            "borders": (
                {
                    "slice": borders.get("slice"),
                    "location_id": borders.get("location_id"),
                    "quests": borders.get("quests"),
                    "signals": borders.get("signals"),
                }
                if borders is not None
                else None
            ),
        }

    scene_positions = {
        loc: {
            "encounter_id": receipt.encounter_id,
            "heroes": [
                {
                    "hero_id": h.hero_id,
                    "x": h.x,
                    "y": h.y,
                    "absolute_feet": h.absolute_feet,
                }
                for h in receipt.heroes
            ],
        }
        for loc, receipt in sorted(state.scene_positions.items())
    }
    native_receipts = {
        loc: {
            "encounter_id": receipt.encounter_id,
            "elapsed_rounds": receipt.elapsed_rounds,
            "units": [
                {"id": u.id, "hp": u.hp, "hp_max": u.hp_max, "dead": u.dead, "x": u.position.x, "y": u.position.y}
                for u in receipt.units
            ],
            "dead_bodies": [u.id for u in receipt.dead_bodies],
        }
        for loc, receipt in sorted(state.native_scene_receipts.items())
    }

    summary = {
        "location": state.location,
        "revision": record.revision,
        "elapsed_rounds": state.elapsed_rounds,
        "currency_gp": state.party.currency_gp,
        "party": party_resources,
        "rng_state_sha256": _sha256_json(rng_tuple),
        "regional_arcs": regional_summary,
        "scene_positions": scene_positions,
        "native_scene_receipts": native_receipts,
        "room_map_available": final_view.get("room_map_available", False),
    }
    return {
        "summary": summary,
        "digest": _sha256_json(summary),
        "rng_tuple": rng_tuple,
    }


def _assert_equal_final_states(
    reference: dict[str, Any],
    candidate: dict[str, Any],
    *,
    context: str,
) -> None:
    if reference["rng_tuple"] != candidate["rng_tuple"]:
        raise AssertionError(f"Final RNG state mismatch ({context})")
    if reference["summary"] != candidate["summary"]:
        ref_s = reference["summary"]
        cand_s = candidate["summary"]
        diffs = [k for k in sorted(set(ref_s) | set(cand_s)) if ref_s.get(k) != cand_s.get(k)]
        raise AssertionError(
            f"Final state mismatch ({context}) on fields {diffs}: "
            f"ref_digest={reference['digest']} cand_digest={candidate['digest']}"
        )


# ---------------------------------------------------------------------------
# Template builders (excluded from timed action loops)
# ---------------------------------------------------------------------------


def _build_focused_party_http_template(template_dir: Path, *, seed: int) -> str:
    """Create the exact ``test_campaign_api.py`` saved party + expedition via HTTP."""
    contract = json.loads((ROOT / "docs/focused-party-builds.json").read_text(encoding="utf-8"))
    with _isolated_http_client(template_dir) as client:
        tab = BenchTab(client)
        ids = []
        for member in contract["members"]:
            created = tab.post_json("/characters", member["draft"], count_http=False)
            ids.append(created["id"])
        saved_party = tab.post_json(
            "/parties",
            {"name": "Lanis expedition", "character_ids": ids},
            count_http=False,
        )
        with _seeded_campaign_creation(seed):
            campaign = tab.post_json(
                "/campaigns",
                {"party_id": saved_party["id"], "party_revision": saved_party["revision"]},
                count_http=False,
            )
    assert campaign["view"]["location"] == "loc.bm.harbor"
    assert campaign["revision"] == 0
    return campaign["id"]


def _build_l5_regional_template(template_dir: Path, *, seed: int) -> str:
    """Create a disposable L5 Blackmarsh campaign in ``template_dir`` for Borders Slice 1."""
    return _build_regional_template(
        template_dir, seed=seed, specs=L5_PARTY_SPECS, level=5, fighter_hp=48, other_hp=38,
        xp=6500, gold=600, party_name="H1 L5 Blackmarsh Vanguard",
    )


def _build_regional_template(
    template_dir: Path,
    *,
    seed: int,
    specs: tuple[tuple[str, str, str, str, str], ...],
    level: int,
    fighter_hp: int,
    other_hp: int,
    xp: int,
    gold: int,
    party_name: str,
) -> str:
    """Create a disposable Blackmarsh campaign at the harbor with one built quartet."""
    import campaign_packages
    from adventure import district_state as d
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character
    from srd.magic_initiate import owned_spell_ids
    from srd.spell_access import recommended

    store = CampaignStore(template_dir)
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
        rec.hp = rec.hp_max = max(rec.hp_max, fighter_hp if cls_id == "fighter" else other_hp)
        rec.xp = xp
        rec.gold_gp = gold if idx == 0 else 0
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
    party = d.Party(records=records, units=units, currency_gp=gold, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name=party_name,
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    assert session.state.location == "loc.bm.harbor"
    return session.instance_id


def _create_focused_expedition(template_dir: Path, *, seed: int, party_name: str) -> tuple[Any, str]:
    """The focused quartet at the harbor with fixed hero ids, so every process plays the same game."""
    import campaign_packages
    from adventure import district_state as d
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    contract = json.loads((ROOT / "docs/focused-party-builds.json").read_text(encoding="utf-8"))
    store = CampaignStore(template_dir)
    ir, catalog, bindings, _ = campaign_packages.package()
    records = {}
    units = {}
    fighter_id = ""
    for member in contract["members"]:
        draft = CharacterDraft.model_validate(member["draft"])
        hid = f"hero-{draft.class_id}"
        if draft.class_id == "fighter":
            fighter_id = hid
        rec = finalize_character(draft, character_id=hid)
        records[hid] = rec
        units[hid] = unit_from_character(rec, (0, 0), "N", unit_id=hid)
    party = d.Party(
        records=records,
        units=units,
        currency_gp=sum(r.gold_gp for r in records.values()),
        xp_remainder=0,
    )
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name=party_name,
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    return session, fighter_id


def _build_botanical_measured_template(template_dir: Path, *, seed: int) -> dict[str, str]:
    """Create a disposable expedition positioned inside ``loc.bmb.herbarium`` (measured scene)."""
    session, fighter_id = _create_focused_expedition(
        template_dir, seed=seed, party_name="H1 Botanical Survey Party"
    )

    def _travel_to(dest: str) -> None:
        route = next(e.id for e in session.view().exits if e.destination == dest)
        session.travel(route, expected_revision=session.state.revision)

    _travel_to("loc.bmu.gate")
    session.talk("actor.bmu.ilvaren", expected_revision=session.state.revision)
    session.execute("action.bmb.survey.accept", expected_revision=session.state.revision)
    _travel_to("loc.bmb.apron")
    _travel_to("loc.bmb.fork")
    _travel_to("loc.bmb.herbarium")

    assert session.state.location == "loc.bmb.herbarium"
    assert session.quiet_room_map_available() is True
    assert "loc.bmb.herbarium" in session.state.scene_positions
    assert "loc.bmb.herbarium" in session.state.native_scene_receipts
    return {"campaign_id": session.instance_id, "fighter_id": fighter_id}


# ---------------------------------------------------------------------------
# HTTP workload runners
# ---------------------------------------------------------------------------


def _run_harbor_temple_trial(
    template_dir: Path,
    campaign_id: str,
    *,
    variant: str,
    instrumented: bool,
) -> tuple[dict[str, Any], dict[str, Any]]:
    assert variant in {"helper_reads", "direct_posts"}
    with tempfile.TemporaryDirectory(prefix=f"h1-ht-{variant}-") as tmp:
        trial_dir = Path(tmp)
        _copy_dir_contents(template_dir, trial_dir)
        profiler = CampaignProfiler(enabled=instrumented)
        with _isolated_http_client(trial_dir) as client:
            tab = BenchTab(client, profiler=profiler)
            # Setup resume is excluded from the measured action loop.
            view = tab.post_json(f"/campaigns/{campaign_id}/resume", {}, count_http=False)
            assert view["view"]["location"] == "loc.bm.harbor"

            with profiler.install():
                for idx, dest in enumerate(HARBOR_TEMPLE_SEQUENCE):
                    target_loc = f"loc.bm.{dest}"
                    with profiler.action_span(idx, f"travel:{target_loc}"):
                        if variant == "helper_reads":
                            # Exact 19d20985 test_campaign_api.py helper pattern:
                            # 1) travel() calls GET /campaigns/active to resolve route
                            # 2) intent() calls GET /campaigns/active to fetch revision & id
                            # 3) POST /campaigns/{id}/intent
                            state_for_route = tab.get_active_campaign(count_http=True)
                            route = next(
                                row["id"]
                                for row in state_for_route["view"]["exits"]
                                if row["destination"] == target_loc
                            )
                            state_for_intent = tab.get_active_campaign(count_http=True)
                            view = tab.post_json(
                                f"/campaigns/{state_for_intent['id']}/intent",
                                {
                                    "revision": state_for_intent["revision"],
                                    "intent": {"type": "travel", "route": route},
                                },
                                count_http=True,
                            )
                        else:
                            route = next(
                                row["id"]
                                for row in view["view"]["exits"]
                                if row["destination"] == target_loc
                            )
                            view = tab.post_json(
                                f"/campaigns/{view['id']}/intent",
                                {
                                    "revision": view["revision"],
                                    "intent": {"type": "travel", "route": route},
                                },
                                count_http=True,
                            )
                    assert view["view"]["location"] == target_loc

            final_state = _extract_final_state(trial_dir, campaign_id, view)
            assert final_state["summary"]["location"] == "loc.bm.harbor"
            assert final_state["summary"]["revision"] == len(HARBOR_TEMPLE_SEQUENCE)
            assert final_state["summary"]["elapsed_rounds"] == 80
            return profiler.to_metrics(), final_state


def _run_regional_trial(
    template_dir: Path,
    campaign_id: str,
    *,
    instrumented: bool,
) -> tuple[dict[str, Any], dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="h1-regional-") as tmp:
        trial_dir = Path(tmp)
        _copy_dir_contents(template_dir, trial_dir)
        profiler = CampaignProfiler(enabled=instrumented)
        with _isolated_http_client(trial_dir) as client:
            tab = BenchTab(client, profiler=profiler)
            view = tab.post_json(f"/campaigns/{campaign_id}/resume", {}, count_http=False)
            assert view["regional_arcs"]["active_arc"] == "none"

            with profiler.install():
                for idx, (label, arc, method, params) in enumerate(REGIONAL_SEQUENCE):
                    with profiler.action_span(idx, f"regional:{label}"):
                        view = tab.post_json(
                            f"/campaigns/{view['id']}/intent",
                            {
                                "revision": view["revision"],
                                "intent": {
                                    "type": "regional_arc",
                                    "arc": arc,
                                    "method": method,
                                    "params": params,
                                },
                            },
                            count_http=True,
                        )

            assert view["regional_arcs"]["active_arc"] == "borders"
            assert view["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"
            final_state = _extract_final_state(trial_dir, campaign_id, view)
            assert final_state["summary"]["revision"] == len(REGIONAL_SEQUENCE)
            return profiler.to_metrics(), final_state


def _pick_nearest_ground_destination(
    quiet_view: dict[str, Any], *, origin_x: int, origin_y: int, origin_support: int
) -> dict[str, Any]:
    candidates = [
        row["target"]
        for row in quiet_view["destinations"]
        if row["target"]["kind"] == "ground"
        and row["duration_rounds"] == 1
        and row["target"]["support_feet"] == origin_support
        and (row["target"]["x"], row["target"]["y"]) != (origin_x, origin_y)
    ]
    if not candidates:
        raise RuntimeError(
            f"No legal 1-round ground destination near ({origin_x}, {origin_y}, {origin_support}ft)"
        )
    candidates.sort(
        key=lambda t: (abs(t["x"] - origin_x) + abs(t["y"] - origin_y), t["y"], t["x"])
    )
    return candidates[0]


def _drain_quiet_movement_http(
    tab: BenchTab,
    view: dict[str, Any],
) -> dict[str, Any]:
    for _ in range(32):
        qm = view.get("quiet_movement")
        if qm is None or qm.get("pending") is None:
            return view
        pending = qm["pending"]
        game = qm["game"]
        if game.get("pending_decision") is not None:
            action = {
                "type": "decide",
                "decision_id": game["pending_decision"]["id"],
                "option_id": "skip",
            }
        else:
            playback = game.get("playback")
            if playback is None:
                raise RuntimeError("Pending quiet movement without playback or decision")
            action = {"type": "settle_move" if playback["kind"] == "move" else "settle_combat"}
        playback = game.get("playback")
        view = tab.post_json(
            f"/campaigns/{view['id']}/intent",
            {
                "revision": view["revision"],
                "intent": {
                    "type": "quiet_move_continue",
                    "transaction_id": pending["transaction_id"],
                    "movement_revision": pending["movement_revision"],
                    "action": action,
                    "playback_id": playback["id"] if playback else None,
                    "playback_epoch": game["playback_epoch"],
                },
            },
            count_http=True,
        )
    raise RuntimeError("Quiet movement did not settle within 32 continuation steps")


def _run_measured_scene_trial(
    template_dir: Path,
    campaign_id: str,
    fighter_id: str,
    *,
    instrumented: bool,
) -> tuple[dict[str, Any], dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="h1-measured-") as tmp:
        trial_dir = Path(tmp)
        _copy_dir_contents(template_dir, trial_dir)
        profiler = CampaignProfiler(enabled=instrumented)
        with _isolated_http_client(trial_dir) as client:
            tab = BenchTab(client, profiler=profiler)
            view = tab.post_json(f"/campaigns/{campaign_id}/resume", {}, count_http=False)
            assert view["view"]["location"] == "loc.bmb.herbarium"
            assert view["room_map_available"] is True
            # Read origin position from durable record (setup inspection, outside timed loop).
            from adventure.campaign_store import CampaignStore

            origin_receipt = next(
                h
                for h in CampaignStore(trial_dir).get(campaign_id).snapshot.state.scene_positions[
                    "loc.bmb.herbarium"
                ].heroes
                if h.hero_id == fighter_id
            )
            origin_target = {
                "kind": "ground",
                "x": origin_receipt.x,
                "y": origin_receipt.y,
                "z": 0,
                "support_feet": origin_receipt.absolute_feet,
            }
            start_rev = view["revision"]
            start_elapsed = view["view"]["elapsed_rounds"]

            with profiler.install():
                with profiler.action_span(0, "measured:quiet_map_read"):
                    qm_out = tab.get_quiet_movement(campaign_id, hero=fighter_id, count_http=True)
                dest_target = _pick_nearest_ground_destination(
                    qm_out,
                    origin_x=origin_target["x"],
                    origin_y=origin_target["y"],
                    origin_support=origin_target["support_feet"],
                )

                with profiler.action_span(1, "measured:quiet_move_step"):
                    view = tab.post_json(
                        f"/campaigns/{view['id']}/intent",
                        {
                            "revision": view["revision"],
                            "intent": {
                                "type": "quiet_move_begin",
                                "hero": fighter_id,
                                "target": dest_target,
                            },
                        },
                        count_http=True,
                    )
                    view = _drain_quiet_movement_http(tab, view)

            final_state = _extract_final_state(trial_dir, campaign_id, view)
            assert final_state["summary"]["location"] == "loc.bmb.herbarium"
            assert final_state["summary"]["revision"] == start_rev + 1
            assert final_state["summary"]["elapsed_rounds"] == start_elapsed + 1
            fighter_pos = next(
                h
                for h in final_state["summary"]["scene_positions"]["loc.bmb.herbarium"]["heroes"]
                if h["hero_id"] == fighter_id
            )
            assert (fighter_pos["x"], fighter_pos["y"], fighter_pos["absolute_feet"]) == (
                dest_target["x"],
                dest_target["y"],
                dest_target["support_feet"],
            )
            return profiler.to_metrics(), final_state


def _next_combat_action(combat: dict[str, Any]) -> dict[str, Any]:
    """One fixed, rule-free choice from what the server offers; equal states give equal choices."""
    if combat["deployment_pending"]:
        return {"type": "confirm_deployment"}
    if combat["playback"]:
        return {"type": "settle_move" if combat["playback"]["kind"] == "move" else "settle_combat"}
    if combat["pending_decision"]:
        return {"type": "decide", "decision_id": combat["pending_decision"]["id"], "option_id": "skip"}
    if combat["initiative_ties"]:
        return {"type": "initiative_order", "unit_ids": combat["initiative_ties"][0]}
    units = {row["id"]: row for row in combat["units"]}
    hero = units.get(combat["active_unit_id"])
    if hero is None or hero["controller"] != "player":
        return {"type": "end_turn"}
    if combat["selected_unit_id"] != hero["id"]:
        return {"type": "select", "unit_id": hero["id"]}
    targets = sorted(row["unit_id"] for row in combat["attackable_unit_ids"])
    if targets and hero["action_available"]:
        return {"type": "attack", "unit_id": hero["id"], "target_id": targets[0]}
    foes = [row["position"] for row in combat["units"] if row["controller"] != "player" and row["hp"] > 0]
    if foes and combat["reachable_tiles"] and hero["action_available"]:
        def distance(tile: dict[str, int]) -> int:
            return min(max(abs(tile["x"] - f["x"]), abs(tile["y"] - f["y"])) for f in foes)

        best = min(combat["reachable_tiles"], key=lambda t: (distance(t), t["y"], t["x"]))
        if distance(best) < distance(hero["position"]):
            return {"type": "move", "unit_id": hero["id"], "target": {"x": best["x"], "y": best["y"]}}
    return {"type": "end_turn"}


class _ReplyDigest:
    """Hash replies with every generated UUID replaced by its order of first appearance."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}
        self.steps: list[str] = []

    def add(self, view: dict[str, Any]) -> None:
        text = _UUID.sub(
            lambda match: self.names.setdefault(match.group(), f"uuid-{len(self.names)}"), _canonical_json(view)
        )
        self.steps.append(hashlib.sha256(text.encode("utf-8")).hexdigest())


def _build_combat_template(template_dir: Path, *, seed: int, district: bool) -> str:
    if not district:
        return _build_regional_template(
            template_dir, seed=seed, specs=L8_PARTY_SPECS, level=8, fighter_hp=76, other_hp=62,
            xp=34000, gold=1500, party_name="Benchmark L8 quartet",
        )
    session, _ = _create_focused_expedition(template_dir, seed=seed, party_name="Benchmark focused quartet")
    return session.instance_id


def _launch_combat(tab: BenchTab, view: dict[str, Any], *, district: bool) -> dict[str, Any]:
    def intent(current: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
        return tab.post_json(
            f"/campaigns/{current['id']}/intent", {"revision": current["revision"], "intent": body}, count_http=False
        )

    if not district:
        for arc, method, params in REGIONAL_COMBAT_LAUNCH:
            view = intent(view, {"type": "regional_arc", "arc": arc, "method": method, "params": params})
        return view
    from campaign_packages import package

    def travel(current: dict[str, Any], place: str) -> dict[str, Any]:
        route = next(row["id"] for row in current["view"]["exits"] if row["destination"] == f"loc.bm.{place}")
        return intent(current, {"type": "travel", "route": route})

    def choose(current: dict[str, Any], label: str, **extra: Any) -> dict[str, Any]:
        action = next(
            row.id for row in package()[0].actions
            if row.location == current["view"]["location"] and row.label.text_id == f"bm.choice.{label}"
        )
        return intent(current, {"type": "execute", "action": action, **extra})

    view = choose(travel(view, "temple"), "accept")
    view = travel(travel(view, "harbor"), "landing")
    return choose(view, "attack", confirmed=True)


def _run_combat_trial(
    template_dir: Path, campaign_id: str, *, district: bool, autosave: bool, instrumented: bool
) -> tuple[dict[str, Any], dict[str, Any]]:
    from adventure.campaign_store import CampaignStore

    with tempfile.TemporaryDirectory(prefix="h1-combat-") as tmp:
        trial_dir = Path(tmp)
        _copy_dir_contents(template_dir, trial_dir)
        CampaignStore(trial_dir).set_live_combat_autosave(campaign_id, enabled=autosave)
        profiler = CampaignProfiler(enabled=instrumented)
        with _isolated_http_client(trial_dir) as client:
            tab = BenchTab(client, profiler=profiler)
            view = tab.post_json(f"/campaigns/{campaign_id}/resume", {}, count_http=False)
            view = _launch_combat(tab, view, district=district)
            assert view["combat"]["deployment_pending"] is True
            replies = _ReplyDigest()
            replies.add(view)
            seconds: list[tuple[str, float]] = []
            with profiler.install():
                for index in range(COMBAT_REQUESTS):
                    combat = view["combat"]
                    if combat is None:
                        break
                    action = _next_combat_action(combat)
                    body: dict[str, Any] = {"revision": view["revision"], "action": action}
                    if combat["playback"]:
                        body.update(playback_id=combat["playback"]["id"], playback_epoch=combat["playback_epoch"])
                    with profiler.action_span(index, f"combat:{action['type']}"):
                        started = time.perf_counter()
                        view = tab.post_json(f"/campaigns/{view['id']}/combat", body, count_http=True)
                        seconds.append((action["type"], time.perf_counter() - started))
                    replies.add(view)
            session = _live_campaign_session(client)
            arc = getattr(session, "_arc_combat", None)
            game = arc.game if arc is not None else session._work.game
            rng_tuple = game.rng.getstate() if game is not None else session.rng_state()
    summary = {
        "requests": [kind for kind, _ in seconds],
        "reply_digests": replies.steps,
        "round_number": (view["combat"] or {}).get("round_number"),
        "rng_state_sha256": _sha256_json(rng_tuple),
    }
    times = sorted(value for _, value in seconds)
    metrics = profiler.to_metrics()
    metrics["request_seconds"] = {
        "median": _round_sec(median(times)),
        "p90": _round_sec(times[min(len(times) - 1, int(len(times) * 0.9))]),
        "max": _round_sec(times[-1]),
        "each": [[kind, _round_sec(value)] for kind, value in seconds],
    }
    return metrics, {"summary": summary, "digest": _sha256_json(summary), "rng_tuple": rng_tuple}


def _live_campaign_session(client: Any) -> Any:
    runtimes = [row for row in client.app.sessions.values() if row.campaign_session is not None]
    assert len(runtimes) == 1
    return runtimes[0].campaign_session


# ---------------------------------------------------------------------------
# Aggregation helpers
# ---------------------------------------------------------------------------


def _aggregate_series(
    *,
    cold_sample: dict[str, Any],
    warm_samples: list[dict[str, Any]],
    uninstrumented_samples: list[dict[str, Any]],
    final_state_digest: str,
    equal_final_state: bool,
) -> dict[str, Any]:
    def _med(field: str) -> float:
        return _round_sec(median([s[field] for s in warm_samples]))

    def _med_int(field: str) -> int:
        vals = [int(s[field]) for s in warm_samples]
        return int(median(vals))

    warm_inst_median = _med("total_seconds")
    warm_uninst_median = _round_sec(median([s["total_seconds"] for s in uninstrumented_samples]))
    overhead_sec = _round_sec(warm_inst_median - warm_uninst_median)
    overhead_pct = round((overhead_sec / warm_uninst_median) * 100.0, 3) if warm_uninst_median > 0 else 0.0

    return {
        "equal_final_state": equal_final_state,
        "final_state_digest": final_state_digest,
        "cold_sample": cold_sample,
        "warm_repeat_count": len(warm_samples),
        "warm_median": {
            "total_seconds": warm_inst_median,
            "program_check_count": _med_int("program_check_count"),
            "unique_program_identities": _med_int("unique_program_identities"),
            "unique_program_digests": _med_int("unique_program_digests"),
            "program_check_seconds": _med("program_check_seconds"),
            "graph_traversal_seconds": _med("graph_traversal_seconds"),
            "projection_seconds": _med("projection_seconds"),
            "graph_traversal_count": int(median([s["breakdown"]["graph_traversal_count"] for s in warm_samples])),
            "graph_traversal_direct_count": int(
                median([s["breakdown"]["graph_traversal_direct_count"] for s in warm_samples])
            ),
            "graph_traversal_direct_seconds": _round_sec(
                median([s["breakdown"]["graph_traversal_direct_seconds"] for s in warm_samples])
            ),
            "projection_count": int(median([s["breakdown"]["projection_count"] for s in warm_samples])),
            "projection_exclusive_seconds": _round_sec(
                median([s["breakdown"]["projection_exclusive_seconds"] for s in warm_samples])
            ),
            "http_request_count": _med_int("http_request_count"),
            "http_get_count": _med_int("http_get_count"),
            "http_post_count": _med_int("http_post_count"),
        },
        "uninstrumented_repeat_count": len(uninstrumented_samples),
        "uninstrumented_warm_median_seconds": warm_uninst_median,
        "instrumentation_overhead_seconds": overhead_sec,
        "instrumentation_overhead_pct": overhead_pct,
        "warm_samples": warm_samples,
        "uninstrumented_samples": uninstrumented_samples,
    }


def run_harbor_temple_workload(*, seed: int, repeats: int, uninstrumented_repeats: int) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="h1-template-ht-") as tmpl_str:
        tmpl_dir = Path(tmpl_str)
        campaign_id = _build_focused_party_http_template(tmpl_dir, seed=seed)

        # Cold pair (run 1): helper_reads then direct_posts.
        cold_helper, ref_state = _run_harbor_temple_trial(
            tmpl_dir, campaign_id, variant="helper_reads", instrumented=True
        )
        cold_direct, state_direct_cold = _run_harbor_temple_trial(
            tmpl_dir, campaign_id, variant="direct_posts", instrumented=True
        )
        _assert_equal_final_states(ref_state, state_direct_cold, context="harbor-temple cold helper vs direct")

        warm_helper: list[dict[str, Any]] = []
        warm_direct: list[dict[str, Any]] = []
        for idx in range(repeats):
            order = ("helper_reads", "direct_posts") if idx % 2 == 0 else ("direct_posts", "helper_reads")
            for variant in order:
                metrics, state = _run_harbor_temple_trial(
                    tmpl_dir, campaign_id, variant=variant, instrumented=True
                )
                _assert_equal_final_states(ref_state, state, context=f"harbor-temple warm[{idx}] {variant}")
                if variant == "helper_reads":
                    warm_helper.append(metrics)
                else:
                    warm_direct.append(metrics)

        uninst_helper: list[dict[str, Any]] = []
        uninst_direct: list[dict[str, Any]] = []
        for idx in range(uninstrumented_repeats):
            order = ("helper_reads", "direct_posts") if idx % 2 == 0 else ("direct_posts", "helper_reads")
            for variant in order:
                metrics, state = _run_harbor_temple_trial(
                    tmpl_dir, campaign_id, variant=variant, instrumented=False
                )
                _assert_equal_final_states(
                    ref_state, state, context=f"harbor-temple uninstrumented[{idx}] {variant}"
                )
                if variant == "helper_reads":
                    uninst_helper.append(metrics)
                else:
                    uninst_direct.append(metrics)

    helper_agg = _aggregate_series(
        cold_sample=cold_helper,
        warm_samples=warm_helper,
        uninstrumented_samples=uninst_helper,
        final_state_digest=ref_state["digest"],
        equal_final_state=True,
    )
    direct_agg = _aggregate_series(
        cold_sample=cold_direct,
        warm_samples=warm_direct,
        uninstrumented_samples=uninst_direct,
        final_state_digest=ref_state["digest"],
        equal_final_state=True,
    )
    delta_sec = _round_sec(
        helper_agg["warm_median"]["total_seconds"] - direct_agg["warm_median"]["total_seconds"]
    )
    speedup = (
        round(helper_agg["warm_median"]["total_seconds"] / direct_agg["warm_median"]["total_seconds"], 3)
        if direct_agg["warm_median"]["total_seconds"] > 0
        else 0.0
    )
    return {
        "workload": "harbor-temple",
        "description": "8 alternating loc.bm.harbor <-> loc.bm.temple HTTP travel moves (4 round trips)",
        "action_count": len(HARBOR_TEMPLE_SEQUENCE),
        "equal_final_state": True,
        "final_state_digest": ref_state["digest"],
        "final_state_summary": {
            "location": ref_state["summary"]["location"],
            "revision": ref_state["summary"]["revision"],
            "elapsed_rounds": ref_state["summary"]["elapsed_rounds"],
            "rng_state_sha256": ref_state["summary"]["rng_state_sha256"],
        },
        "modes": {
            "helper_reads": helper_agg,
            "direct_posts": direct_agg,
        },
        "comparison": {
            "warm_median_saved_seconds": delta_sec,
            "direct_posts_speedup_x": speedup,
            "extra_http_gets_eliminated": (
                helper_agg["warm_median"]["http_get_count"] - direct_agg["warm_median"]["http_get_count"]
            ),
            "extra_projections_eliminated": (
                helper_agg["warm_median"]["projection_count"] - direct_agg["warm_median"]["projection_count"]
            ),
        },
    }


def run_regional_workload(*, seed: int, repeats: int, uninstrumented_repeats: int) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="h1-template-regional-") as tmpl_str:
        tmpl_dir = Path(tmpl_str)
        campaign_id = _build_l5_regional_template(tmpl_dir, seed=seed)

        cold, ref_state = _run_regional_trial(tmpl_dir, campaign_id, instrumented=True)
        warm: list[dict[str, Any]] = []
        for idx in range(repeats):
            metrics, state = _run_regional_trial(tmpl_dir, campaign_id, instrumented=True)
            _assert_equal_final_states(ref_state, state, context=f"regional warm[{idx}]")
            warm.append(metrics)

        uninst: list[dict[str, Any]] = []
        for idx in range(uninstrumented_repeats):
            metrics, state = _run_regional_trial(tmpl_dir, campaign_id, instrumented=False)
            _assert_equal_final_states(ref_state, state, context=f"regional uninstrumented[{idx}]")
            uninst.append(metrics)

    agg = _aggregate_series(
        cold_sample=cold,
        warm_samples=warm,
        uninstrumented_samples=uninst,
        final_state_digest=ref_state["digest"],
        equal_final_state=True,
    )
    return {
        "workload": "regional",
        "description": "Disposable L5 Borders Slice 1 entry, regional travel (0913<->0912), and local moves",
        "action_count": len(REGIONAL_SEQUENCE),
        "final_state_summary": {
            "location": ref_state["summary"]["location"],
            "borders_location": ref_state["summary"]["regional_arcs"]["borders"]["location_id"],
            "revision": ref_state["summary"]["revision"],
            "elapsed_rounds": ref_state["summary"]["elapsed_rounds"],
            "rng_state_sha256": ref_state["summary"]["rng_state_sha256"],
        },
        **agg,
    }


def run_measured_workload(*, seed: int, repeats: int, uninstrumented_repeats: int) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="h1-template-measured-") as tmpl_str:
        tmpl_dir = Path(tmpl_str)
        info = _build_botanical_measured_template(tmpl_dir, seed=seed)
        campaign_id, fighter_id = info["campaign_id"], info["fighter_id"]

        cold, ref_state = _run_measured_scene_trial(tmpl_dir, campaign_id, fighter_id, instrumented=True)
        warm: list[dict[str, Any]] = []
        for idx in range(repeats):
            metrics, state = _run_measured_scene_trial(tmpl_dir, campaign_id, fighter_id, instrumented=True)
            _assert_equal_final_states(ref_state, state, context=f"measured warm[{idx}]")
            warm.append(metrics)

        uninst: list[dict[str, Any]] = []
        for idx in range(uninstrumented_repeats):
            metrics, state = _run_measured_scene_trial(tmpl_dir, campaign_id, fighter_id, instrumented=False)
            _assert_equal_final_states(ref_state, state, context=f"measured uninstrumented[{idx}]")
            uninst.append(metrics)

    agg = _aggregate_series(
        cold_sample=cold,
        warm_samples=warm,
        uninstrumented_samples=uninst,
        final_state_digest=ref_state["digest"],
        equal_final_state=True,
    )
    return {
        "workload": "measured",
        "description": "Botanical Dwellings loc.bmb.herbarium measured quiet room-map read + quiet movement settlement",
        "action_count": 2,
        "final_state_summary": {
            "location": ref_state["summary"]["location"],
            "revision": ref_state["summary"]["revision"],
            "elapsed_rounds": ref_state["summary"]["elapsed_rounds"],
            "rng_state_sha256": ref_state["summary"]["rng_state_sha256"],
            "room_map_available": ref_state["summary"]["room_map_available"],
        },
        **agg,
    }


def run_combat_workload(mode: str, *, seed: int, repeats: int, uninstrumented_repeats: int) -> dict[str, Any]:
    options = {"district": "district" in mode, "autosave": mode.endswith("-autosave")}
    with tempfile.TemporaryDirectory(prefix="h1-template-combat-") as tmpl_str:
        tmpl_dir = Path(tmpl_str)
        campaign_id = _build_combat_template(tmpl_dir, seed=seed, district=options["district"])

        def trial(context: str, *, instrumented: bool) -> dict[str, Any]:
            metrics, state = _run_combat_trial(tmpl_dir, campaign_id, instrumented=instrumented, **options)
            _assert_equal_final_states(ref_state, state, context=f"{mode} {context}")
            return metrics

        cold, ref_state = _run_combat_trial(tmpl_dir, campaign_id, instrumented=True, **options)
        warm = [trial(f"warm[{idx}]", instrumented=True) for idx in range(repeats)]
        uninst = [trial(f"uninstrumented[{idx}]", instrumented=False) for idx in range(uninstrumented_repeats)]
    return {
        "workload": mode,
        "description": "Scripted campaign fight; request_seconds holds the time of single requests",
        "action_count": len(ref_state["summary"]["requests"]),
        "final_state_summary": ref_state["summary"],
        "request_seconds": {
            key: _round_sec(median([row["request_seconds"][key] for row in uninst])) for key in ("median", "p90", "max")
        },
        **_aggregate_series(
            cold_sample=cold, warm_samples=warm, uninstrumented_samples=uninst,
            final_state_digest=ref_state["digest"], equal_final_state=True,
        ),
    }


# ---------------------------------------------------------------------------
# Non-HTTP self-check & optional non-HTTP smoke verification
# ---------------------------------------------------------------------------


def run_self_check() -> dict[str, Any]:
    """Verify target symbols, monkeypatch lifecycle, and isolation without HTTP loopback."""
    import campaign_api
    import campaign_manual_saves
    import campaign_player
    import game_botanical_scene_elapsed
    import game_c5_revivify_inventory_delta
    from persist import JsonStore, get_store, set_store

    targets = _inspect_targets()
    if not targets["api_projection_binding"]["matches_campaign_player_project"]:
        raise RuntimeError("campaign_api.project does not reference campaign_player.project")

    focused_path = ROOT / "docs/focused-party-builds.json"
    if not focused_path.is_file():
        raise RuntimeError(f"Missing party fixture contract: {focused_path}")
    contract = json.loads(focused_path.read_text(encoding="utf-8"))
    if len(contract.get("members", [])) != 4:
        raise RuntimeError("Expected 4 members in docs/focused-party-builds.json")

    orig_pin = game_botanical_scene_elapsed._program_pin
    orig_fp = game_c5_revivify_inventory_delta._replay_fingerprint
    orig_proj = campaign_player.project
    orig_api_proj = campaign_api.project

    # Exercise pass-through behavior and nesting accounting on a synthetic value.
    probe_payload = {"kind": "h1_self_check", "values": [1, 2, 3]}
    expected_digest = orig_pin(probe_payload)
    if expected_digest != orig_fp(probe_payload):
        raise RuntimeError("Unexpected divergence between _program_pin and _replay_fingerprint")

    profiler = CampaignProfiler(enabled=True)
    with profiler.install():
        assert game_botanical_scene_elapsed._program_pin is not orig_pin
        assert game_c5_revivify_inventory_delta._replay_fingerprint is not orig_fp
        assert campaign_player.project is not orig_proj
        assert campaign_api.project is campaign_player.project
        got_pin = game_botanical_scene_elapsed._program_pin(probe_payload)
        got_direct = game_c5_revivify_inventory_delta._replay_fingerprint(probe_payload)
        assert got_pin == expected_digest
        assert got_direct == expected_digest

    # Confirm exact restoration after context exit.
    assert game_botanical_scene_elapsed._program_pin is orig_pin
    assert game_c5_revivify_inventory_delta._replay_fingerprint is orig_fp
    assert campaign_player.project is orig_proj
    assert campaign_api.project is orig_api_proj

    # Confirm restoration on exception.
    err_profiler = CampaignProfiler(enabled=True)
    try:
        with err_profiler.install():
            raise RuntimeError("intentional_restore_probe")
    except RuntimeError as exc:
        assert str(exc) == "intentional_restore_probe"
    assert game_botanical_scene_elapsed._program_pin is orig_pin
    assert game_c5_revivify_inventory_delta._replay_fingerprint is orig_fp
    assert campaign_player.project is orig_proj
    assert campaign_api.project is orig_api_proj

    metrics = profiler.to_metrics()
    assert metrics["program_check_count"] == 1
    assert metrics["unique_program_identities"] == 1
    assert metrics["unique_program_digests"] == 1
    assert metrics["breakdown"]["graph_traversal_count"] == 2
    assert metrics["breakdown"]["graph_traversal_via_program_check_count"] == 1
    assert metrics["breakdown"]["graph_traversal_direct_count"] == 1

    # Confirm _seeded_campaign_creation restores PlayerCampaignSession.create cleanly.
    had_create_before = "create" in campaign_player.PlayerCampaignSession.__dict__
    orig_create_ref = campaign_player.PlayerCampaignSession.create
    with _seeded_campaign_creation(DEFAULT_SEED):
        assert campaign_player.PlayerCampaignSession.create is not orig_create_ref
    assert ("create" in campaign_player.PlayerCampaignSession.__dict__) == had_create_before
    assert campaign_player.PlayerCampaignSession.create == orig_create_ref

    from session_runtime import SessionMiddleware
    assert callable(SessionMiddleware)

    # Confirm disposable store isolation never points at engine-backend/data.
    with tempfile.TemporaryDirectory(prefix="h1-selfcheck-") as tmp:
        tmp_path = Path(tmp).resolve()
        set_store(JsonStore(tmp_path))
        try:
            assert get_store().root.resolve() == tmp_path
            assert (BACKEND / "data").resolve() not in tmp_path.parents
        finally:
            set_store(None)

    return {
        "schema_version": SCHEMA_VERSION,
        "format": REPORT_FORMAT,
        "mode": "self-check",
        "status": "PASS",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "environment": {
            **_git_metadata(),
            "engine_fingerprint": campaign_manual_saves.engine_fingerprint(),
            "platform": platform.platform(),
            "python_version": sys.version,
            "cpu_count": os.cpu_count(),
        },
        "instrumentation_targets": targets,
        "self_check_assertions": {
            "targets_callable": True,
            "api_project_alias_synced": True,
            "passthrough_digest_exact": True,
            "nested_accounting_verified": True,
            "restore_on_exit_and_exception": True,
            "seeded_create_wrapper_restored": True,
            "session_middleware_available": True,
            "disposable_store_isolated": True,
            "focused_party_contract_members": len(contract["members"]),
        },
    }


def run_non_http_smoke(*, mode: str, seed: int) -> dict[str, Any]:
    """Non-HTTP in-process smoke exercising all selected workloads & profiler hooks.

    Not a substitute for serialized HTTP loopback benchmarking; intended to verify
    workload logic, equal-final-state extraction, and instrumentation inside
    environments where Windows AppContainer blocks ``socket.socketpair()``.
    """
    import campaign_api
    import campaign_api_models as m
    import campaign_manual_saves
    import campaign_player
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession
    from persist import JsonStore, set_store

    selected = (
        ["harbor-temple", "regional", "measured"] if mode == "all" else [mode]
    )
    results: dict[str, Any] = {}

    for name in selected:
        with tempfile.TemporaryDirectory(prefix=f"h1-smoke-{name}-") as tmp:
            root = Path(tmp).resolve()
            set_store(JsonStore(root))
            try:
                profiler = CampaignProfiler(enabled=True)
                if name == "harbor-temple":
                    import campaign_packages
                    from adventure import district_state as d
                    from models import CharacterDraft
                    from srd.character import finalize_character, unit_from_character

                    contract = json.loads((ROOT / "docs/focused-party-builds.json").read_text(encoding="utf-8"))
                    ir, catalog, bindings, _ = campaign_packages.package()
                    records = {}
                    units = {}
                    for member in contract["members"]:
                        draft = CharacterDraft.model_validate(member["draft"])
                        hid = f"smoke-{draft.class_id}"
                        rec = finalize_character(draft, character_id=hid)
                        records[hid] = rec
                        units[hid] = unit_from_character(rec, (0, 0), "N", unit_id=hid)
                    party = d.Party(
                        records=records,
                        units=units,
                        currency_gp=sum(r.gold_gp for r in records.values()),
                        xp_remainder=0,
                    )
                    session = PlayerCampaignSession.create(
                        CampaignStore(root),
                        ir,
                        party,
                        catalog=catalog,
                        bindings=bindings,
                        party_name="H1 Smoke",
                        districts=campaign_packages.registered_districts(),
                        rng=random.Random(seed),
                    )
                    view = campaign_player.project(session).model_dump(mode="json")
                    with profiler.install():
                        for idx, dest in enumerate(HARBOR_TEMPLE_SEQUENCE[:2]):
                            target_loc = f"loc.bm.{dest}"
                            with profiler.action_span(idx, f"smoke_travel:{target_loc}"):
                                route = next(
                                    r["id"] for r in view["view"]["exits"] if r["destination"] == target_loc
                                )
                                req = m.IntentRequest(
                                    revision=view["revision"],
                                    intent=m.Travel(type="travel", route=route),
                                )
                                campaign_manual_saves.record_event(session, req, campaign_api.dispatch)
                                view = campaign_api.project(session).model_dump(mode="json")
                    final_state = _extract_final_state(root, session.instance_id, view)
                    assert final_state["summary"]["location"] == "loc.bm.harbor"
                    assert final_state["summary"]["revision"] == 2
                    results[name] = {
                        "actions_executed": 2,
                        "final_state_digest": final_state["digest"],
                        "metrics": profiler.to_metrics(),
                    }

                elif name == "regional":
                    campaign_id = _build_l5_regional_template(root, seed=seed)
                    session = campaign_api.resume_joined(campaign_id)
                    view = campaign_api.project(session).model_dump(mode="json")
                    with profiler.install():
                        for idx, (label, arc, method, params) in enumerate(REGIONAL_SEQUENCE):
                            with profiler.action_span(idx, f"smoke_regional:{label}"):
                                req = m.IntentRequest(
                                    revision=view["revision"],
                                    intent=m.RegionalArcIntent(
                                        type="regional_arc", arc=arc, method=method, params=params
                                    ),
                                )
                                campaign_manual_saves.record_event(session, req, campaign_api.dispatch)
                                view = campaign_api.project(session).model_dump(mode="json")
                    final_state = _extract_final_state(root, campaign_id, view)
                    assert final_state["summary"]["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"
                    assert final_state["summary"]["revision"] == len(REGIONAL_SEQUENCE)
                    results[name] = {
                        "actions_executed": len(REGIONAL_SEQUENCE),
                        "final_state_digest": final_state["digest"],
                        "metrics": profiler.to_metrics(),
                    }

                elif name == "measured":
                    info = _build_botanical_measured_template(root, seed=seed)
                    campaign_id, fighter_id = info["campaign_id"], info["fighter_id"]
                    session = campaign_api.resume_joined(campaign_id)
                    view = campaign_api.project(session).model_dump(mode="json")
                    origin = next(
                        h
                        for h in session.state.scene_positions["loc.bmb.herbarium"].heroes
                        if h.hero_id == fighter_id
                    )
                    origin_target = {
                        "kind": "ground",
                        "x": origin.x,
                        "y": origin.y,
                        "z": 0,
                        "support_feet": origin.absolute_feet,
                    }
                    with profiler.install():
                        with profiler.action_span(0, "smoke_measured:quiet_map_read"):
                            qm = session.quiet_movement_view(hero=fighter_id).model_dump(mode="json")
                        dest_target = _pick_nearest_ground_destination(
                            qm,
                            origin_x=origin_target["x"],
                            origin_y=origin_target["y"],
                            origin_support=origin_target["support_feet"],
                        )
                        with profiler.action_span(1, "smoke_measured:quiet_move_step"):
                            req = m.IntentRequest.model_validate(
                                {
                                    "revision": view["revision"],
                                    "intent": {
                                        "type": "quiet_move_begin",
                                        "hero": fighter_id,
                                        "target": dest_target,
                                    },
                                }
                            )
                            campaign_manual_saves.record_event(session, req, campaign_api.dispatch)
                            view = campaign_api.project(session).model_dump(mode="json")
                            while view.get("quiet_movement") and view["quiet_movement"].get("pending"):
                                pending = view["quiet_movement"]["pending"]
                                game = view["quiet_movement"]["game"]
                                pb = game["playback"]
                                cont_req = m.IntentRequest.model_validate(
                                    {
                                        "revision": view["revision"],
                                        "intent": {
                                            "type": "quiet_move_continue",
                                            "transaction_id": pending["transaction_id"],
                                            "movement_revision": pending["movement_revision"],
                                            "action": {
                                                "type": "settle_move"
                                                if pb["kind"] == "move"
                                                else "settle_combat"
                                            },
                                            "playback_id": pb["id"],
                                            "playback_epoch": game["playback_epoch"],
                                        },
                                    }
                                )
                                campaign_manual_saves.record_event(session, cont_req, campaign_api.dispatch)
                                view = campaign_api.project(session).model_dump(mode="json")
                    final_state = _extract_final_state(root, campaign_id, view)
                    assert final_state["summary"]["location"] == "loc.bmb.herbarium"
                    fighter_pos = next(
                        h
                        for h in final_state["summary"]["scene_positions"]["loc.bmb.herbarium"]["heroes"]
                        if h["hero_id"] == fighter_id
                    )
                    assert (fighter_pos["x"], fighter_pos["y"], fighter_pos["absolute_feet"]) == (
                        dest_target["x"],
                        dest_target["y"],
                        dest_target["support_feet"],
                    )
                    results[name] = {
                        "actions_executed": 2,
                        "final_state_digest": final_state["digest"],
                        "metrics": profiler.to_metrics(),
                    }
            finally:
                set_store(None)

    return {
        "schema_version": SCHEMA_VERSION,
        "format": REPORT_FORMAT,
        "mode": f"non-http-smoke:{mode}",
        "non_http_smoke": True,
        "status": "PASS",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "environment": {
            **_git_metadata(),
            "engine_fingerprint": campaign_manual_saves.engine_fingerprint(),
            "platform": platform.platform(),
            "python_version": sys.version,
            "cpu_count": os.cpu_count(),
            "seed": seed,
        },
        "instrumentation_targets": _inspect_targets(),
        "workloads": results,
    }


def _print_summary(report: dict[str, Any]) -> None:
    if report.get("mode") == "self-check":
        print("H1 benchmark self-check: PASS")
        for key, info in report["instrumentation_targets"].items():
            print(f"  target[{key}]: {info['file']}:{info['line']} {info['module']}.{info['symbol']}{info['signature']}")
        return

    if report.get("non_http_smoke"):
        print(f"H1 non-HTTP smoke ({report['mode']}): PASS")
        for name, data in report["workloads"].items():
            m = data["metrics"]
            b = m["breakdown"]
            print(
                f"  {name}: actions={data['actions_executed']} total={m['total_seconds']:.3f}s "
                f"pin_calls={m['program_check_count']} uniq_id={m['unique_program_identities']} "
                f"uniq_digest={m['unique_program_digests']} "
                f"(Program-only={b['program_only_check_count']} uniq={b['program_only_unique_identities']}/{b['program_only_unique_digests']}) "
                f"pin={m['program_check_seconds']:.3f}s graph={m['graph_traversal_seconds']:.3f}s "
                f"(direct={b['graph_traversal_direct_count']}/{b['graph_traversal_direct_seconds']:.3f}s) "
                f"proj={m['projection_seconds']:.3f}s (calls={b['projection_count']}) "
                f"digest={data['final_state_digest'][:12]}"
            )
        return

    env = report["environment"]
    print(
        f"H1 Campaign Benchmark (rev={env['git_revision'][:12]}, seed={env['seed']}, "
        f"repeats=1 cold + {env['repeats']} warm, uninst={env['uninstrumented_repeats']})"
    )
    print(
        f"{'Workload / Mode':<28} {'HTTP':>6} {'Cold(s)':>8} {'WarmMed':>8} "
        f"{'Pin#':>5} {'Uniq':>5} {'Pin(s)':>8} {'Graph(s)':>9} {'Proj(s)':>8} {'Ovhd%':>7}"
    )
    print("-" * 105)

    def _row(label: str, series: dict[str, Any]) -> None:
        wm = series["warm_median"]
        cold_s = series["cold_sample"]["total_seconds"]
        uniq = f"{wm['unique_program_identities']}/{wm['unique_program_digests']}"
        print(
            f"{label:<28} {wm['http_request_count']:>6} {cold_s:>8.3f} {wm['total_seconds']:>8.3f} "
            f"{wm['program_check_count']:>5} {uniq:>5} {wm['program_check_seconds']:>8.3f} "
            f"{wm['graph_traversal_seconds']:>9.3f} {wm['projection_seconds']:>8.3f} "
            f"{series['instrumentation_overhead_pct']:>+6.2f}%"
        )

    workloads = report["workloads"]
    if "harbor-temple" in workloads:
        ht = workloads["harbor-temple"]
        _row("harbor-temple:helper_reads", ht["modes"]["helper_reads"])
        _row("harbor-temple:direct_posts", ht["modes"]["direct_posts"])
    if "regional" in workloads:
        _row("regional:borders_slice1", workloads["regional"])
    if "measured" in workloads:
        _row("measured:herbarium_quiet", workloads["measured"])
    for mode in COMBAT_MODES:
        if mode in workloads:
            row = workloads[mode]
            _row(mode, row)
            times = row["request_seconds"]
            print(
                f"    one request: median {times['median'] * 1000:.0f} ms, p90 {times['p90'] * 1000:.0f} ms, "
                f"max {times['max'] * 1000:.0f} ms; replies {row['final_state_digest'][:16]}"
            )


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp_path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    tmp_path.replace(path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Repeatable campaign request benchmark & profiling harness (R6 Task H1)."
    )
    parser.add_argument(
        "--mode",
        choices=("all", "harbor-temple", "regional", "measured", *COMBAT_MODES),
        default="all",
        help="Workload(s) to execute (default: all, the three travel and room-map workloads).",
    )
    parser.add_argument(
        "--repeats",
        type=int,
        default=DEFAULT_REPEATS,
        help="Number of warm instrumented repeats after the 1 cold sample (default: 3).",
    )
    parser.add_argument(
        "--uninstrumented-repeats",
        type=int,
        default=DEFAULT_UNINSTRUMENTED_REPEATS,
        help="Number of warm uninstrumented repeats for instrumentation overhead measurement (default: 1).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Deterministic RNG seed for disposable campaign setup (default: {DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional path to write the versioned JSON benchmark report.",
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Run non-HTTP target-symbol, monkeypatch-lifecycle, and isolation verification, then exit.",
    )
    parser.add_argument(
        "--non-http-smoke",
        action="store_true",
        help="Run non-HTTP in-process smoke of selected workloads (for restricted sandboxes without loopback).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.repeats < 1:
        raise SystemExit("--repeats must be >= 1")
    if args.uninstrumented_repeats < 1:
        raise SystemExit("--uninstrumented-repeats must be >= 1")

    if args.self_check:
        report = run_self_check()
        _print_summary(report)
        if args.json_out is not None:
            _write_json_atomic(args.json_out, report)
        return 0

    if args.non_http_smoke:
        if args.mode in COMBAT_MODES:
            raise SystemExit("--non-http-smoke does not cover fights")
        report = run_non_http_smoke(mode=args.mode, seed=args.seed)
        _print_summary(report)
        if args.json_out is not None:
            _write_json_atomic(args.json_out, report)
        return 0

    import campaign_manual_saves

    targets = _inspect_targets()
    selected = (
        ["harbor-temple", "regional", "measured"] if args.mode == "all" else [args.mode]
    )
    workloads: dict[str, Any] = {}
    for name in selected:
        if name == "harbor-temple":
            workloads["harbor-temple"] = run_harbor_temple_workload(
                seed=args.seed,
                repeats=args.repeats,
                uninstrumented_repeats=args.uninstrumented_repeats,
            )
        elif name == "regional":
            workloads["regional"] = run_regional_workload(
                seed=args.seed,
                repeats=args.repeats,
                uninstrumented_repeats=args.uninstrumented_repeats,
            )
        elif name == "measured":
            workloads["measured"] = run_measured_workload(
                seed=args.seed,
                repeats=args.repeats,
                uninstrumented_repeats=args.uninstrumented_repeats,
            )
        elif name in COMBAT_MODES:
            workloads[name] = run_combat_workload(
                name,
                seed=args.seed,
                repeats=args.repeats,
                uninstrumented_repeats=args.uninstrumented_repeats,
            )

    report = {
        "schema_version": SCHEMA_VERSION,
        "format": REPORT_FORMAT,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "environment": {
            **_git_metadata(),
            "engine_fingerprint": campaign_manual_saves.engine_fingerprint(),
            "platform": platform.platform(),
            "python_version": sys.version,
            "cpu_count": os.cpu_count(),
            "seed": args.seed,
            "repeats": args.repeats,
            "uninstrumented_repeats": args.uninstrumented_repeats,
            "mode": args.mode,
        },
        "instrumentation_targets": targets,
        "workloads": workloads,
    }
    _print_summary(report)
    if args.json_out is not None:
        _write_json_atomic(args.json_out, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
