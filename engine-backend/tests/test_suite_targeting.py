"""Regression tests for logical test suite splitting, balanced sharding, and verify.py targeting."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from suite_registry import (
    ALL_SCOPES,
    BROWSER_QA_COMMAND,
    DOMAIN_SUITES,
    INTEGRATION_CURATED_FILES,
    QUICK_TIER_FILES,
    SUITE_ALIASES,
    TIER_SPECS,
    VERIFICATION_TIERS,
    assign_balanced_shards,
    classify_test_file,
    extract_domain_suites,
    extract_layer_suites,
    file_has_integration_tests,
    find_test_helper_consumers,
    item_layers,
    item_tiers,
    partition_backend_files,
    plan_changed_targets,
    resolve_suite_expression,
    select_domain_files,
    select_integration_files,
    select_quick_files,
)

TESTS_DIR = Path(__file__).resolve().parent
ROOT = TESTS_DIR.parents[1]


def _load_verify():
    spec = importlib.util.spec_from_file_location("root_verify_module", ROOT / "scripts/verify.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_backend_test_file_classifies_to_a_valid_domain_suite():
    files = sorted(TESTS_DIR.glob("test_*.py"))
    assert len(files) >= 200
    counts = {suite: 0 for suite in DOMAIN_SUITES}
    for path in files:
        domain = classify_test_file(path)
        assert domain in counts, f"{path.name} classified to unknown domain {domain!r}"
        counts[domain] += 1
    for suite, count in counts.items():
        assert count > 0, f"Domain suite {suite!r} has zero test files"


@pytest.mark.parametrize(
    "source,expected",
    [
        ("import game_botanical_quiet\n", "blackmarsh_measured"),
        ("from adventure.campaign import CampaignSession\n", "blackmarsh_campaign"),
        ("from adventure.candidate_v8 import Candidate\n", "contracts"),
        ("from adventure.world import WorldSession\n", "adventures"),
        ("from srd.dice import Dice\n", "rules"),
        ("from pathfinding import dijkstra_reachable\n", "combat"),
        ("import json\n", "infra"),
    ],
)
def test_unseen_future_test_files_infer_domain_from_imports(tmp_path, source, expected):
    probe = tmp_path / "test_brand_new_feature.py"
    probe.write_text(source, encoding="utf-8")
    assert classify_test_file(probe) == expected


def test_layer_detection_distinguishes_unit_api_and_subprocess_items(tmp_path):
    assert item_layers(TESTS_DIR / "test_cover.py", "test_half_cover_adds_two_to_ac", ()) == ("unit",)
    assert item_layers(
        TESTS_DIR / "test_bm17_upgrade.py",
        "test_true_subprocess_restart_preserves_an_upgraded_campaign",
        ("tmp_path",),
    ) == ("subprocess",)
    assert item_layers(
        TESTS_DIR / "test_bm17_upgrade.py",
        "test_resume_upgrades_a_bm15_autosave_and_announces_it_once",
        ("client",),
    ) == ("api",)
    assert item_layers(
        TESTS_DIR / "test_reliability_batch.py",
        "test_full_decode_rejects_truncated_image_with_valid_header",
        ("tmp_path",),
    ) == ("subprocess",)
    assert item_layers(
        TESTS_DIR / "test_reliability_batch.py",
        "test_scripted_dice_survive_placement_unchanged",
        (),
    ) == ("unit",)

    synthetic = tmp_path / "test_synthetic_layers.py"
    synthetic.write_text(
        "import subprocess\n"
        "from fastapi.testclient import TestClient\n"
        "def _run_child():\n"
        "    return subprocess.run(['echo', 'ok'])\n"
        "def test_via_helper():\n"
        "    _run_child()\n"
        "class TestEndpoints:\n"
        "    def test_http(self):\n"
        "        return TestClient(None)\n"
        "def test_plain():\n"
        "    assert 1 == 1\n",
        encoding="utf-8",
    )
    assert item_layers(synthetic, "test_via_helper", ()) == ("subprocess",)
    assert item_layers(synthetic, "TestEndpoints.test_http", ()) == ("api",)
    assert item_layers(synthetic, "test_plain", ()) == ("unit",)


def test_resolve_suite_expression_handles_domains_layers_aliases_and_errors():
    assert resolve_suite_expression(["combat"]) == "combat"
    assert resolve_suite_expression(["combat", "rules"]) == "combat or rules"
    assert resolve_suite_expression(["fast"]) == "unit"
    assert resolve_suite_expression(["combat", "fast"]) == "combat and unit"
    assert resolve_suite_expression(["combat", "rules", "unit"]) == "(combat or rules) and unit"
    assert resolve_suite_expression(["combat", "api", "subprocess"]) == "combat and (api or subprocess)"
    with pytest.raises(ValueError, match="Unknown backend suite"):
        resolve_suite_expression(["nonexistent_suite"])


@pytest.mark.parametrize("total", [1, 2, 4, 8])
def test_balanced_sharding_is_deterministic_complete_and_low_skew(total):
    weights = {f"tests/test_big_{i}.py": 120 - i * 15 for i in range(6)}
    weights.update({f"tests/test_med_{i}.py": 25 + (i % 7) * 4 for i in range(40)})
    weights.update({f"tests/test_small_{i}.py": 3 + (i % 5) for i in range(80)})

    forward = assign_balanced_shards(weights, total)
    reversed_order = assign_balanced_shards(dict(reversed(list(weights.items()))), total)
    assert forward == reversed_order
    assert set(forward.keys()) == set(weights.keys())
    assert set(forward.values()).issubset(set(range(1, total + 1)))

    loads = [0] * total
    for path, shard in forward.items():
        loads[shard - 1] += weights[path]
    if total > 1:
        assert min(loads) > 0
        assert max(loads) / min(loads) <= 1.15


def test_backend_file_shard_plugin_partitions_every_item_atomically():
    verify = _load_verify()
    rootpath = Path("/repo/engine-backend")

    class FakeItem:
        def __init__(self, rel, sub=False):
            self.path = rootpath / rel
            self._sub = sub

        def get_closest_marker(self, name):
            return object() if (name == "subprocess" and self._sub) else None

    original = [
        *[FakeItem("tests/test_heavy.py") for _ in range(40)],
        *[FakeItem("tests/test_sub.py", sub=True) for _ in range(4)],
        *[FakeItem(f"tests/test_f{i}.py") for i in range(20) for _ in range(3)],
    ]
    config = SimpleNamespace(
        rootpath=rootpath,
        hook=SimpleNamespace(pytest_deselected=lambda items: None),
    )

    seen_ids = []
    file_to_shards = {}
    for shard_no in range(1, 5):
        items = list(original)
        verify.BackendFileShard(shard_no, 4).pytest_collection_modifyitems(config, items)
        for item in items:
            seen_ids.append(id(item))
            file_to_shards.setdefault(item.path, set()).add(shard_no)

    assert len(seen_ids) == len(original)
    assert set(seen_ids) == {id(i) for i in original}
    assert all(len(shards) == 1 for shards in file_to_shards.values())


def test_plan_changed_targets_routes_each_area_precisely():
    empty = plan_changed_targets([])
    assert empty.scopes == () and not empty.full_fallback

    fe = plan_changed_targets(["map-visualizer/components/BattleHUD.tsx"])
    assert fe.scopes == ("frontend",) and fe.backend_suites == () and not fe.full_fallback

    assets = plan_changed_targets(["assets_index.json", "map-visualizer/public/assets/sprites/x.png"])
    assert assets.scopes == ("assets",) and not assets.full_fallback

    srd = plan_changed_targets(["engine-backend/srd/abilities.py"])
    assert srd.scopes == ("backend", "catalogs")
    assert srd.backend_suites == ("combat", "rules")

    combat = plan_changed_targets(["engine-backend/pathfinding.py"])
    assert combat.scopes == ("backend",)
    assert combat.backend_suites == ("combat", "rules")

    measured = plan_changed_targets(["engine-backend/game_botanical_scene_elapsed.py"])
    assert measured.scopes == ("backend",)
    assert measured.backend_suites == ("blackmarsh_campaign", "blackmarsh_measured")

    single_test = plan_changed_targets(["engine-backend/tests/test_cover.py"])
    assert single_test.scopes == ("backend",)
    assert single_test.backend_paths == ("tests/test_cover.py",)
    assert single_test.backend_suites == ()

    mixed = plan_changed_targets(["engine-backend/pathfinding.py", "engine-backend/tests/test_dying.py"])
    assert mixed.scopes == ("backend",)
    assert mixed.backend_paths == ("tests/test_dying.py",)
    assert "combat" in mixed.backend_suites

    docs = plan_changed_targets(["docs/test-targeting.md", "learnings/notes.md", "PLAN.md"])
    assert docs.scopes == () and not docs.full_fallback

    agent_cfg = plan_changed_targets([
        "AGENTS.md",
        "map-visualizer/AGENTS.md",
        "engine-backend/AGENTS.md",
        ".agents/rules/grill.md",
        ".cursor/rules/project.mdc",
        ".mcp.json",
    ])
    assert agent_cfg.scopes == ("catalogs",) and not agent_cfg.full_fallback

    inv_script = plan_changed_targets(["scripts/check_invariants.py"])
    assert inv_script.scopes == ("backend", "catalogs") and inv_script.backend_suites == ("infra",)

    unknown = plan_changed_targets([".github/workflows/verify.yml"])
    assert unknown.full_fallback and unknown.scopes == ALL_SCOPES


def test_verify_cli_resolve_plan_preserves_backward_compat_and_targeting():
    verify = _load_verify()
    parser = verify.build_parser()

    default_plan = verify.resolve_plan(parser.parse_args([]))
    assert default_plan["scopes"] == ALL_SCOPES
    assert default_plan["marker_expr"] == ""

    no_be = verify.resolve_plan(parser.parse_args(["--without-backend", "--browser"]))
    assert "backend" not in no_be["scopes"]
    assert "browser" in no_be["scopes"]

    suite_only = verify.resolve_plan(parser.parse_args(["--backend-suite", "combat", "-j", "0"]))
    assert suite_only["scopes"] == ("backend",)
    assert suite_only["marker_expr"] == "combat"
    assert suite_only["selected_domains"] == ("combat",)
    assert suite_only["workers"] == 1
    assert 15 <= len(suite_only["target_files"]) <= 40
    assert all(f.startswith("tests/test_") for f in suite_only["target_files"])

    combo = verify.resolve_plan(
        parser.parse_args(["--scope", "backend,catalogs", "--backend-suite", "combat,rules", "--backend-expr", "not subprocess"])
    )
    assert combo["scopes"] == ("backend", "catalogs")
    assert combo["marker_expr"] == "(combat or rules) and (not subprocess)"
    assert combo["selected_domains"] == ("combat", "rules")

    single_path = verify.resolve_plan(parser.parse_args(["--backend-paths", "tests/test_cover.py"]))
    assert single_path["scopes"] == ("backend",)
    assert single_path["workers"] == 1  # auto skips multiprocessing overhead for <=2 files

    with pytest.raises(ValueError, match="--without-backend"):
        verify.resolve_plan(parser.parse_args(["--without-backend", "--backend-suite", "combat"]))

    cmd = verify.build_backend_pytest_command(
        python_exe="python",
        marker_expr="combat and unit",
        keyword_expr="cover",
        backend_paths=("tests/test_cover.py",),
    )
    assert cmd == ["python", "-m", "pytest", "-q", "-m", "combat and unit", "-k", "cover", "tests/test_cover.py"]


def test_domain_file_preselection_and_worker_partitioning():
    combat_files = select_domain_files(TESTS_DIR, ("combat",))
    all_files = select_domain_files(TESTS_DIR)
    assert combat_files and len(combat_files) < len(all_files)
    assert all(classify_test_file(ROOT / "engine-backend" / rel) == "combat" for rel in combat_files)
    assert extract_domain_suites(["combat", "fast"]) == ("combat",)

    buckets = partition_backend_files(ROOT / "engine-backend", combat_files, 4)
    assert len(buckets) == 4
    flattened = [item for bucket in buckets for item in bucket]
    assert sorted(flattened) == sorted(combat_files)
    assert len(flattened) == len(set(flattened))


@pytest.mark.parametrize("cwd_kind", ["root", "backend", "external"])
def test_classify_test_file_is_cwd_independent_and_normalizes_windows_separators(
    monkeypatch, tmp_path, cwd_kind
):
    target_cwd = ROOT if cwd_kind == "root" else (ROOT / "engine-backend" if cwd_kind == "backend" else tmp_path)
    monkeypatch.chdir(target_cwd)

    probes = {
        "tests/test_smoking_bay_campaign_integration.py": "blackmarsh_campaign",
        "tests/test_vasan_campaign_integration.py": "blackmarsh_campaign",
        "tests/test_underwater_rules.py": "rules",
        "tests/test_borders_live_combat_traits.py": "rules",
        "tests/test_botanical_polish.py": "blackmarsh_measured",
        "tests/test_cover.py": "combat",
    }
    for rel, expected in probes.items():
        assert classify_test_file(rel) == expected
        assert classify_test_file(rel.replace("/", "\\")) == expected
        assert classify_test_file(f"engine-backend/{rel}") == expected
        assert classify_test_file(f"engine-backend\\{rel.replace('/', '\\')}") == expected
        assert classify_test_file(ROOT / "engine-backend" / rel) == expected


@pytest.mark.parametrize("cwd_kind", ["root", "backend"])
@pytest.mark.parametrize("sep", ["/", "\\"])
def test_mixed_diffs_include_changed_integration_tests_for_smoking_bay_vasan_and_cross_domain(
    monkeypatch, cwd_kind, sep
):
    monkeypatch.chdir(ROOT if cwd_kind == "root" else ROOT / "engine-backend")
    verify = _load_verify()
    parser = verify.build_parser()

    def fmt(path: str) -> str:
        return path.replace("/", sep)

    # 1. Smoking Bay mixed diff: must resolve test path against backend root & include edited test
    sb_paths = [
        fmt("engine-backend/adventure/smoking_bay_operations.py"),
        fmt("engine-backend/tests/test_smoking_bay_campaign_integration.py"),
    ]
    sb_plan = plan_changed_targets(sb_paths)
    assert not sb_plan.full_fallback
    assert sb_plan.scopes == ("backend",)
    assert sb_plan.backend_suites == ("blackmarsh_campaign",)
    assert sb_plan.backend_paths == ("tests/test_smoking_bay_campaign_integration.py",)
    monkeypatch.setattr(verify, "detect_changed_files", lambda _ref, root=ROOT: sb_paths)
    for cli_args in (["--changed"], ["--tier", "affected"]):
        sb_resolved = verify.resolve_plan(parser.parse_args(cli_args))
        assert "tests/test_smoking_bay_campaign_integration.py" in sb_resolved["target_files"]
        assert sb_resolved["marker_expr"] == "blackmarsh_campaign"

    # 2. Vasan mixed diff: must include both integration test and operations/route consumers
    vasan_paths = [
        fmt("engine-backend/adventure/vasan_operations.py"),
        fmt("engine-backend/tests/test_vasan_campaign_integration.py"),
    ]
    vasan_plan = plan_changed_targets(vasan_paths)
    assert not vasan_plan.full_fallback
    assert vasan_plan.scopes == ("backend",)
    assert vasan_plan.backend_suites == ("blackmarsh_campaign", "infra")
    assert vasan_plan.backend_paths == ("tests/test_vasan_campaign_integration.py",)
    monkeypatch.setattr(verify, "detect_changed_files", lambda _ref, root=ROOT: vasan_paths)
    for cli_args in (["--changed"], ["--tier", "affected"]):
        vasan_resolved = verify.resolve_plan(parser.parse_args(cli_args))
        for expected_test in (
            "tests/test_vasan_campaign_integration.py",
            "tests/test_vasan_integration_contracts.py",
            "tests/test_vasan_operations.py",
            "tests/test_vasan_routes.py",
        ):
            assert expected_test in vasan_resolved["target_files"]

    # 3. Cross-domain mixed diff: union runtime domain files + explicit changed test without
    # pulling in unrelated files from the test's domain or deselecting the explicit test via -m.
    cross_paths = [
        fmt("engine-backend/pathfinding.py"),
        fmt("engine-backend/tests/test_smoking_bay_campaign_integration.py"),
    ]
    cross_plan = plan_changed_targets(cross_paths)
    assert not cross_plan.full_fallback
    assert cross_plan.backend_suites == ("combat", "rules")
    assert cross_plan.backend_paths == ("tests/test_smoking_bay_campaign_integration.py",)
    monkeypatch.setattr(verify, "detect_changed_files", lambda _ref, root=ROOT: cross_paths)
    for cli_args in (["--changed"], ["--tier", "affected"]):
        cross_resolved = verify.resolve_plan(parser.parse_args(cli_args))
        assert "tests/test_smoking_bay_campaign_integration.py" in cross_resolved["target_files"]
        assert "tests/test_pathfinding_range.py" in cross_resolved["target_files"]
        # Unrelated blackmarsh_campaign files are not dragged in just because one campaign test changed.
        assert "tests/test_campaign_store.py" not in cross_resolved["target_files"]
        # Domain -m is omitted so pytest never deselects the explicit cross-domain test file.
        assert cross_resolved["marker_expr"] == ""

    # Layer filter still applies cleanly on cross-domain mixed diffs without domain deselection.
    cross_fast = verify.resolve_plan(parser.parse_args(["--tier", "affected", "--backend-suite", "fast"]))
    assert "tests/test_smoking_bay_campaign_integration.py" in cross_fast["target_files"]
    assert cross_fast["marker_expr"] == "unit"


def test_regional_operations_balance_game_smoking_bay_srd_and_arcs_route_to_consumers():
    cases = [
        (
            "engine-backend/game_smoking_bay.py",
            ("backend",),
            ("combat", "rules", "blackmarsh_campaign"),
            ("tests/test_underwater_rules.py", "tests/test_creatures_smoking_bay.py", "tests/test_smoking_bay_campaign_integration.py"),
        ),
        (
            "engine-backend/borders_api.py",
            ("backend",),
            ("blackmarsh_campaign", "infra"),
            ("tests/test_schema13_persistence.py", "tests/test_borders_slice1.py"),
        ),
        (
            "engine-backend/legacy_api.py",
            ("backend",),
            ("rules", "blackmarsh_campaign", "infra"),
            ("tests/test_legacy_integrated_api_and_combat.py", "tests/test_legacy_operations.py"),
        ),
        (
            "engine-backend/runtime_ids.py",
            ("backend",),
            ("combat", "rules", "blackmarsh_campaign", "blackmarsh_measured"),
            ("tests/test_bm28_revivify_production_hooks.py", "tests/test_campaign_manual_saves.py"),
        ),
        (
            "engine-backend/adventure/borders_operations.py",
            ("backend",),
            ("blackmarsh_campaign", "infra"),
            ("tests/test_borders_slice1.py", "tests/test_borders_slice2.py", "tests/test_campaign_regional_arcs.py"),
        ),
        (
            "engine-backend/adventure/legacy_operations.py",
            ("backend",),
            ("rules", "blackmarsh_campaign", "infra"),
            ("tests/test_legacy_operations.py", "tests/test_legacy_slice1_routes.py", "tests/test_legacy_integration_contracts.py", "tests/test_legacy_integrated_api_and_combat.py"),
        ),
        (
            "engine-backend/adventure/raven_operations.py",
            ("backend",),
            ("blackmarsh_campaign", "infra"),
            ("tests/test_raven_operations.py", "tests/test_raven_routes.py", "tests/test_raven_integrated_api_and_combat.py"),
        ),
        (
            "engine-backend/adventure/viz_economy.py",
            ("backend",),
            ("blackmarsh_campaign", "infra"),
            ("tests/test_viz_and_lunar.py", "tests/test_smoking_bay_campaign_integration.py"),
        ),
        (
            "engine-backend/adventure/lunar_calendar.py",
            ("backend",),
            ("blackmarsh_campaign", "infra"),
            ("tests/test_viz_and_lunar.py", "tests/test_smoking_bay_campaign_integration.py"),
        ),
        (
            "engine-backend/adventure/k1_factions.py",
            ("backend",),
            ("rules", "blackmarsh_campaign", "infra"),
            ("tests/test_k1_k3_primitives.py", "tests/test_schema13_persistence.py", "tests/test_legacy_integrated_api_and_combat.py"),
        ),
        (
            "engine-backend/adventure/k3_travel.py",
            ("backend",),
            ("rules", "blackmarsh_campaign", "infra"),
            ("tests/test_k1_k3_primitives.py", "tests/test_vasan_routes.py", "tests/test_schema13_persistence.py"),
        ),
        (
            "engine-backend/adventure/borders_balance.py",
            ("backend",),
            ("infra",),
            ("tests/test_borders_x2_balance.py",),
        ),
        (
            "engine-backend/adventure/vasan_balance.py",
            ("backend",),
            ("infra",),
            ("tests/test_vasan_x2_balance.py",),
        ),
        (
            "engine-backend/adventure/smoking_bay_balance.py",
            ("backend",),
            ("infra",),
            ("tests/test_smoking_bay_x2_balance.py",),
        ),
        (
            "engine-backend/adventure/raven_balance.py",
            ("backend",),
            ("blackmarsh_campaign", "infra"),
            ("tests/test_raven_x2_balance.py", "tests/test_raven_integration_contracts.py"),
        ),
        (
            "engine-backend/adventure/legacy_balance.py",
            ("backend",),
            ("rules", "blackmarsh_campaign", "infra"),
            ("tests/test_legacy_x2_balance.py", "tests/test_legacy_combat_rehearsal.py", "tests/test_legacy_integration_contracts.py"),
        ),
        (
            "engine-backend/srd/underwater.py",
            ("backend", "catalogs"),
            ("combat", "rules", "blackmarsh_campaign", "infra"),
            ("tests/test_underwater_rules.py", "tests/test_smoking_bay_campaign_integration.py", "tests/test_smoking_bay_x2_balance.py"),
        ),
        (
            "engine-backend/srd/creatures_smoking_bay.py",
            ("backend", "catalogs"),
            ("combat", "rules", "blackmarsh_campaign", "infra"),
            ("tests/test_creatures_smoking_bay.py", "tests/test_underwater_rules.py", "tests/test_smoking_bay_campaign_integration.py"),
        ),
        (
            "engine-backend/srd/creatures_vasan.py",
            ("backend", "catalogs"),
            ("combat", "rules", "blackmarsh_campaign", "infra"),
            ("tests/test_creatures_vasan.py", "tests/test_vasan_live_combat_traits.py", "tests/test_vasan_x2_balance.py"),
        ),
        (
            "engine-backend/campaign_arcs.py",
            ("backend",),
            ("blackmarsh_campaign",),
            ("tests/test_campaign_regional_arcs.py", "tests/test_smoking_bay_campaign_integration.py", "tests/test_vasan_campaign_integration.py"),
        ),
        (
            "engine-backend/campaign_arcs_smoking_bay.py",
            ("backend",),
            ("blackmarsh_campaign",),
            ("tests/test_smoking_bay_campaign_integration.py",),
        ),
        (
            "engine-backend/campaign_arcs_vasan.py",
            ("backend",),
            ("blackmarsh_campaign",),
            ("tests/test_vasan_campaign_integration.py", "tests/test_vasan_live_combat_traits.py"),
        ),
        (
            "engine-backend/campaign_presentation_botanical.py",
            ("backend",),
            ("blackmarsh_campaign", "blackmarsh_measured"),
            ("tests/test_bm33_botanical_registry.py",),
        ),
    ]
    for path, expected_scopes, expected_suites, expected_tests in cases:
        plan = plan_changed_targets([path])
        assert not plan.full_fallback, f"{path} unexpectedly triggered full fallback"
        assert plan.scopes == expected_scopes, f"{path}: {plan.scopes} != {expected_scopes}"
        assert plan.backend_suites == expected_suites, f"{path}: {plan.backend_suites} != {expected_suites}"
        selected = set(select_domain_files(TESTS_DIR, plan.backend_suites))
        for test_rel in expected_tests:
            assert test_rel in selected, f"{path} selection missed consumer {test_rel}"

    # Genuinely unknown runtime paths must still trigger full non-browser fallback.
    unknown_runtime = plan_changed_targets(["engine-backend/unknown_new_runtime_module.py"])
    assert unknown_runtime.full_fallback
    assert unknown_runtime.scopes == ALL_SCOPES
    assert unknown_runtime.backend_suites == ()
    assert unknown_runtime.backend_paths == ()


@pytest.mark.parametrize("cwd_kind", ["root", "backend"])
def test_shared_test_helpers_and_fixtures_route_to_actual_consumers(monkeypatch, cwd_kind):
    monkeypatch.chdir(ROOT if cwd_kind == "root" else ROOT / "engine-backend")

    proj = plan_changed_targets(["engine-backend\\tests\\projection_fixture.py"])
    assert not proj.full_fallback
    assert proj.scopes == ("backend",)
    assert proj.backend_suites == ()
    assert proj.backend_paths == ("tests/test_bm29_district_combat_projection.py",)

    turn = plan_changed_targets(["engine-backend/tests/turn_helpers.py"])
    assert not turn.full_fallback
    assert turn.scopes == ("backend",)
    assert turn.backend_suites == ()
    assert turn.backend_paths == (
        "tests/test_adventure_resources.py",
        "tests/test_f2_rewards.py",
        "tests/test_f4_lighting.py",
        "tests/test_party_persistence.py",
        "tests/test_session_runtime.py",
        "tests/test_shared_consumables.py",
    )

    uc = plan_changed_targets(["engine-backend/tests/undercastle_support.py"])
    assert not uc.full_fallback
    assert uc.backend_suites == ()
    assert "tests/test_exploration_prone.py" in uc.backend_paths
    assert "tests/test_undercastle_v3.py" in uc.backend_paths  # transitive via undercastle_v3_support.py
    assert "tests/test_undercastle_combat.py" in uc.backend_paths

    bm15 = plan_changed_targets(["engine-backend/tests/fixtures/bm15_saves.json"])
    assert not bm15.full_fallback
    assert bm15.backend_suites == ()
    assert {"tests/test_bm17_upgrade.py", "tests/test_bm20_persistence.py"}.issubset(bm15.backend_paths)

    # Helper + runtime mixed diff keeps runtime domains tight and pins exact helper consumer(s)
    mixed_helper = plan_changed_targets(["engine-backend/pathfinding.py", "engine-backend/tests/projection_fixture.py"])
    assert not mixed_helper.full_fallback
    assert mixed_helper.backend_suites == ("combat", "rules")
    assert mixed_helper.backend_paths == ("tests/test_bm29_district_combat_projection.py",)
    verify = _load_verify()
    parser = verify.build_parser()
    monkeypatch.setattr(
        verify,
        "detect_changed_files",
        lambda _ref, root=ROOT: ["engine-backend/pathfinding.py", "engine-backend/tests/projection_fixture.py"],
    )
    mixed_resolved = verify.resolve_plan(parser.parse_args(["--tier", "affected"]))
    assert "tests/test_bm29_district_combat_projection.py" in mixed_resolved["target_files"]
    assert "tests/test_pathfinding_range.py" in mixed_resolved["target_files"]
    assert "tests/test_bm29a_geometry.py" not in mixed_resolved["target_files"]
    assert mixed_resolved["marker_expr"] == ""


def test_added_deleted_and_synthetic_helper_paths_are_handled_gracefully(tmp_path):
    fake_backend = tmp_path / "engine-backend"
    fake_tests = fake_backend / "tests"
    fake_tests.mkdir(parents=True)

    # Added test whose domain comes from import inference (no prefix rule match)
    (fake_tests / "test_new_regional_probe.py").write_text(
        "from campaign_arcs import project_regional_arcs\n", encoding="utf-8"
    )
    # Transitive helper chain: helper_a -> helper_b -> test_uses_helper_chain
    (fake_tests / "helper_a.py").write_text("VALUE = 1\n", encoding="utf-8")
    (fake_tests / "helper_b.py").write_text("from helper_a import VALUE\n", encoding="utf-8")
    (fake_tests / "test_uses_helper_chain.py").write_text(
        "from adventure.world import WorldSession\nfrom helper_b import VALUE\n", encoding="utf-8"
    )
    # Test that still imports a deleted test module
    (fake_tests / "test_depends_on_deleted.py").write_text(
        "from tests.test_removed_shared import helper_fn\nfrom srd.dice import Dice\n", encoding="utf-8"
    )
    # Brand-new unimported helper
    (fake_tests / "campaign_unused_helper.py").write_text("X = 1\n", encoding="utf-8")
    # Synthetic fixture files (direct & nested subdirectory)
    (fake_tests / "fixtures").mkdir()
    (fake_tests / "fixtures" / "sample_saves.json").write_text("{}", encoding="utf-8")
    (fake_tests / "fixtures" / "restructuring").mkdir()
    (fake_tests / "fixtures" / "restructuring" / "explore.json").write_text("{}", encoding="utf-8")
    (fake_tests / "test_fixture_direct.py").write_text(
        "DATA = 'fixtures/sample_saves.json'\n", encoding="utf-8"
    )
    (fake_tests / "test_fixture_nested.py").write_text(
        "from pathlib import Path\nFIX = Path(__file__).parent / 'fixtures' / 'restructuring'\n",
        encoding="utf-8",
    )

    # 1. Newly added test file: test-only & mixed diff with another runtime domain
    added_only = plan_changed_targets(["engine-backend/tests/test_new_regional_probe.py"], backend_dir=fake_backend)
    assert added_only.scopes == ("backend",)
    assert added_only.backend_paths == ("tests/test_new_regional_probe.py",)
    assert added_only.backend_suites == ()

    added_mixed = plan_changed_targets(
        ["engine-backend/pathfinding.py", "engine-backend/tests/test_new_regional_probe.py"],
        backend_dir=fake_backend,
    )
    assert added_mixed.backend_suites == ("combat", "rules")
    assert added_mixed.backend_paths == ("tests/test_new_regional_probe.py",)

    # 2. Deleted orphan test file: no crash, no nonexistent path, no spurious infra pull
    deleted_only = plan_changed_targets(["engine-backend/tests/test_deleted_orphan.py"], backend_dir=fake_backend)
    assert deleted_only.scopes == ()
    assert deleted_only.backend_paths == ()
    assert deleted_only.backend_suites == ()
    assert not deleted_only.full_fallback

    deleted_and_existing = plan_changed_targets(
        ["engine-backend/tests/test_deleted_orphan.py", "engine-backend/tests/test_new_regional_probe.py"],
        backend_dir=fake_backend,
    )
    assert deleted_and_existing.backend_paths == ("tests/test_new_regional_probe.py",)

    deleted_mixed = plan_changed_targets(
        ["engine-backend/adventure/smoking_bay_operations.py", "engine-backend/tests/test_deleted_orphan.py"],
        backend_dir=fake_backend,
    )
    assert deleted_mixed.backend_suites == ("blackmarsh_campaign",)
    assert deleted_mixed.backend_paths == ()
    assert "infra" not in deleted_mixed.backend_suites

    # 3. Deleted test file that is STILL imported by another test catches broken imports
    deleted_imported = plan_changed_targets(["engine-backend/tests/test_removed_shared.py"], backend_dir=fake_backend)
    assert deleted_imported.scopes == ("backend",)
    assert deleted_imported.backend_paths == ("tests/test_depends_on_deleted.py",)

    deleted_imported_mixed = plan_changed_targets(
        ["engine-backend/adventure/smoking_bay_operations.py", "engine-backend/tests/test_removed_shared.py"],
        backend_dir=fake_backend,
    )
    assert deleted_imported_mixed.backend_suites == ("blackmarsh_campaign",)
    assert deleted_imported_mixed.backend_paths == ("tests/test_depends_on_deleted.py",)

    # 4. Transitive synthetic helper & unimported new helper & deleted orphan helper
    assert find_test_helper_consumers(fake_tests, "engine-backend/tests/helper_a.py") == (
        "tests/test_uses_helper_chain.py",
    )
    chain_plan = plan_changed_targets(["engine-backend/tests/helper_a.py"], backend_dir=fake_backend)
    assert chain_plan.backend_paths == ("tests/test_uses_helper_chain.py",)

    unused_helper = plan_changed_targets(["engine-backend/tests/campaign_unused_helper.py"], backend_dir=fake_backend)
    assert unused_helper.backend_suites == ("blackmarsh_campaign", "infra")

    deleted_helper = plan_changed_targets(["engine-backend/tests/deleted_orphan_helper.py"], backend_dir=fake_backend)
    assert deleted_helper.scopes == ()
    assert not deleted_helper.full_fallback

    # 5. Direct and nested fixture files route to exact consumer tests
    fix_direct = plan_changed_targets(["engine-backend/tests/fixtures/sample_saves.json"], backend_dir=fake_backend)
    assert fix_direct.backend_paths == ("tests/test_fixture_direct.py",)
    fix_nested = plan_changed_targets(
        ["engine-backend/tests/fixtures/restructuring/explore.json"], backend_dir=fake_backend
    )
    assert fix_nested.backend_paths == ("tests/test_fixture_nested.py",)


def test_quick_tier_manifest_covers_all_seven_domains_and_excludes_slow_or_http_suites():
    assert len(QUICK_TIER_FILES) == len(set(QUICK_TIER_FILES))
    selected = select_quick_files(TESTS_DIR)
    assert tuple(selected) == QUICK_TIER_FILES

    covered_domains = set()
    for rel in selected:
        full_path = ROOT / "engine-backend" / rel
        assert full_path.is_file(), f"Quick manifest entry missing on disk: {rel}"
        covered_domains.add(classify_test_file(full_path))
        # Every quick manifest file must stay pure unit (no TestClient/subprocess/balance/journey bloat).
        if rel != "tests/test_storage_resilience.py":
            assert not file_has_integration_tests(full_path), f"Unexpected integration/HTTP/subprocess file in quick: {rel}"
        info = item_tiers(full_path, ("unit",))
        assert "quick" in info
        assert "quick" not in item_tiers(full_path, ("api",))
        assert "quick" not in item_tiers(full_path, ("subprocess",))

    assert covered_domains == set(DOMAIN_SUITES)

    excluded = {
        "tests/test_c2_class_journeys.py",
        "tests/test_c5_non_quartet_journeys.py",
        "tests/test_campaign_api.py",
        "tests/test_campaign_regional_arcs.py",
        "tests/test_smoking_bay_campaign_integration.py",
        "tests/test_vasan_campaign_integration.py",
        "tests/test_borders_x2_balance.py",
        "tests/test_legacy_x2_balance.py",
        "tests/test_raven_x2_balance.py",
        "tests/test_vasan_x2_balance.py",
        "tests/test_smoking_bay_x2_balance.py",
        "tests/test_qa_and_verify_harness.py",
    }
    assert excluded.isdisjoint(selected)

    # Domain narrowing inside quick tier keeps only matching quick files.
    combat_quick = select_quick_files(TESTS_DIR, ("combat",))
    assert combat_quick and all(classify_test_file(rel) == "combat" for rel in combat_quick)
    assert len(combat_quick) < len(selected)


def test_integration_tier_selects_storage_api_replay_and_journeys_and_reports_browser_separately(tmp_path):
    selected = select_integration_files(TESTS_DIR)
    assert selected and len(selected) < len(select_domain_files(TESTS_DIR))
    selected_set = set(selected)

    # Must include real SQLite/JSON storage, HTTP sessions, subprocess replay/upgrades, and regional journeys.
    required_integration = {
        "tests/test_campaign_atomic_store.py",
        "tests/test_campaign_store.py",
        "tests/test_storage_resilience.py",
        "tests/test_session_runtime.py",
        "tests/test_campaign_api.py",
        "tests/test_campaign_manual_saves.py",
        "tests/test_bm17_upgrade.py",
        "tests/test_bm20_persistence.py",
        "tests/test_campaign_regional_arcs.py",
        "tests/test_smoking_bay_campaign_integration.py",
        "tests/test_vasan_campaign_integration.py",
        "tests/test_raven_integrated_api_and_combat.py",
        "tests/test_legacy_integrated_api_and_combat.py",
        "tests/test_world_all_down_recovery.py",
    }
    assert required_integration.issubset(selected_set)
    assert set(INTEGRATION_CURATED_FILES).issubset(selected_set)

    # Pure unit files and balance Monte Carlo files stay outside integration preselection.
    for pure_unit in (
        "tests/test_cover.py",
        "tests/test_guidance.py",
        "tests/test_bm29a_geometry.py",
        "tests/test_borders_x2_balance.py",
        "tests/test_vasan_x2_balance.py",
        "tests/test_smoking_bay_x2_balance.py",
    ):
        assert pure_unit not in selected_set

    # Synthetic fixture chain, usefixtures("client"), and subprocess detection.
    probe_dir = tmp_path / "engine-backend" / "tests"
    probe_dir.mkdir(parents=True)
    chained = probe_dir / "test_chained_api.py"
    chained.write_text(
        "import pytest\n"
        "@pytest.fixture\n"
        "def session_tab(client):\n"
        "    return client\n"
        "def test_uses_chained(session_tab):\n"
        "    assert session_tab is not None\n",
        encoding="utf-8",
    )
    usefix = probe_dir / "test_usefix_api.py"
    usefix.write_text(
        "import pytest\n"
        "@pytest.mark.usefixtures('api')\n"
        "def test_marked():\n"
        "    assert True\n",
        encoding="utf-8",
    )
    plain = probe_dir / "test_plain_unit.py"
    plain.write_text("def test_math():\n    assert 2 + 2 == 4\n", encoding="utf-8")
    assert file_has_integration_tests(chained) is True
    assert file_has_integration_tests(usefix) is True
    assert file_has_integration_tests(plain) is False

    verify = _load_verify()
    parser = verify.build_parser()
    plan = verify.resolve_plan(parser.parse_args(["--tier", "integration"]))
    assert plan["tier"] == "integration"
    assert plan["scopes"] == ("backend",)
    assert plan["marker_expr"] == "integration"
    assert plan["target_files"] == tuple(selected)
    assert plan["browser_separate"] is True
    assert plan["tier_info"]["browser_included"] is False
    assert plan["tier_info"]["browser_command"] == BROWSER_QA_COMMAND

    # Domain narrowing composes with --tier integration.
    camp_int = verify.resolve_plan(parser.parse_args(["--tier", "integration", "--backend-suite", "blackmarsh_campaign"]))
    assert camp_int["marker_expr"] == "(integration) and (blackmarsh_campaign)"
    assert all(classify_test_file(rel) == "blackmarsh_campaign" for rel in camp_int["target_files"])
    assert "tests/test_campaign_store.py" in camp_int["target_files"]
    assert "tests/test_session_runtime.py" not in camp_int["target_files"]

    # Explicit --browser adds browser scope cleanly.
    with_browser = verify.resolve_plan(parser.parse_args(["--tier", "integration", "--browser"]))
    assert "browser" in with_browser["scopes"]
    assert with_browser["browser_separate"] is False
    assert with_browser["tier_info"]["browser_included"] is True


def test_verify_tiers_cli_full_parity_legacy_fast_alias_and_timings_script_routing(monkeypatch, tmp_path, capsys):
    verify = _load_verify()
    parser = verify.build_parser()

    assert VERIFICATION_TIERS == ("quick", "affected", "integration", "full")
    assert set(TIER_SPECS) == set(VERIFICATION_TIERS)

    # 1. Legacy `fast` alias MUST retain its `unit` meaning as documented in PLAN.md.
    assert SUITE_ALIASES["fast"] == "unit"
    assert resolve_suite_expression(["fast"]) == "unit"
    assert extract_layer_suites(["combat", "fast"]) == ("unit",)
    fast_plan = verify.resolve_plan(parser.parse_args(["--backend-suite", "fast"]))
    assert fast_plan["tier"] is None
    assert fast_plan["scopes"] == ("backend",)
    assert fast_plan["marker_expr"] == "unit"
    assert fast_plan["target_files"] == tuple(select_domain_files(TESTS_DIR))

    # 2. `--tier full` matches default full verification 1:1 and reports browser QA separately.
    default_plan = verify.resolve_plan(parser.parse_args([]))
    full_plan = verify.resolve_plan(parser.parse_args(["--tier", "full"]))
    assert full_plan["scopes"] == default_plan["scopes"] == ALL_SCOPES
    assert full_plan["marker_expr"] == default_plan["marker_expr"] == ""
    assert full_plan["target_files"] == default_plan["target_files"]
    assert full_plan["browser_separate"] is True
    assert full_plan["tier_info"]["browser_included"] is False
    assert full_plan["tier_info"]["browser_command"] == BROWSER_QA_COMMAND

    # 3. `--tier quick` preselects curated manifest before collection.
    quick_plan = verify.resolve_plan(parser.parse_args(["--tier", "quick"]))
    assert quick_plan["scopes"] == ("backend",)
    assert quick_plan["marker_expr"] == ""
    assert quick_plan["target_files"] == QUICK_TIER_FILES
    assert quick_plan["browser_separate"] is True

    # 4. `scripts/test_timings.py` and `scripts/backend_test_timings.json` route to `infra` + `catalogs`.
    for timing_asset in ("scripts/test_timings.py", "scripts/backend_test_timings.json"):
        timings_plan = plan_changed_targets([timing_asset])
        assert not timings_plan.full_fallback
        assert timings_plan.scopes == ("backend", "catalogs")
        assert timings_plan.backend_suites == ("infra",)
        infra_files = set(select_domain_files(TESTS_DIR, timings_plan.backend_suites))
        assert "tests/test_qa_and_verify_harness.py" in infra_files
        assert "tests/test_suite_targeting.py" in infra_files

    # 5. `--tier affected` passes base_ref when `--changed [BASE_REF]` is given, AND passes
    # `backend_dir=root / "engine-backend"` to `plan_changed_targets` for relocated roots.
    seen_refs: list[str] = []
    synthetic_root = tmp_path / "repo"
    synthetic_tests = synthetic_root / "engine-backend" / "tests"
    synthetic_tests.mkdir(parents=True)
    (synthetic_tests / "test_added_probe.py").write_text(
        "from campaign_arcs import project_regional_arcs\n", encoding="utf-8"
    )
    (synthetic_tests / "test_cover.py").write_text("from combat import resolve_unit_attack\n", encoding="utf-8")

    def _fake_detect(base_ref, *, root=ROOT):
        seen_refs.append(str(base_ref))
        return ["engine-backend/pathfinding.py", "engine-backend/tests/test_added_probe.py"]

    monkeypatch.setattr(verify, "detect_changed_files", _fake_detect)
    affected_ref = verify.resolve_plan(
        parser.parse_args(["--tier", "affected", "--changed", "origin/master"]),
        root=synthetic_root,
    )
    assert seen_refs == ["origin/master"]
    assert affected_ref["tier"] == "affected"
    assert affected_ref["scopes"] == ("backend",)
    assert affected_ref["target_files"] == ("tests/test_added_probe.py", "tests/test_cover.py")
    assert affected_ref["marker_expr"] == ""

    # 6. Conflicting flag combinations fail fast with clear errors.
    with pytest.raises(ValueError, match="--changed"):
        verify.resolve_plan(parser.parse_args(["--tier", "quick", "--changed"]))
    with pytest.raises(ValueError, match="--without-backend"):
        verify.resolve_plan(parser.parse_args(["--tier", "quick", "--without-backend"]))
    with pytest.raises(ValueError, match="--without-backend"):
        verify.resolve_plan(parser.parse_args(["--tier", "integration", "--without-backend"]))
    with pytest.raises(ValueError, match="--without-backend"):
        verify.resolve_plan(parser.parse_args(["--tier", "full", "--without-backend"]))

    # `--tier affected --without-backend` matches `--changed --without-backend`.
    monkeypatch.setattr(verify, "detect_changed_files", lambda _ref, root=ROOT: ["scripts/test_timings.py"])
    affected_no_be = verify.resolve_plan(parser.parse_args(["--tier", "affected", "--without-backend"]))
    assert affected_no_be["scopes"] == ("catalogs",)

    # 7. Dry-run CLI output for all four tiers exits 0 and prints clear headers & separate browser QA notes.
    monkeypatch.setattr(
        verify,
        "detect_changed_files",
        lambda _ref, root=ROOT: [
            "engine-backend/adventure/smoking_bay_operations.py",
            "engine-backend/tests/test_smoking_bay_campaign_integration.py",
        ],
    )
    for tier_name in VERIFICATION_TIERS:
        assert verify.main(["--tier", tier_name, "--dry-run"]) == 0
        out = capsys.readouterr().out
        assert f"Verification tier: {tier_name}" in out
        assert "Browser QA: separate release check" in out
        assert "--scope browser" in out
        assert "Dry run complete:" in out
        if tier_name == "affected":
            assert "Changed-file targeting plan" in out
            assert "test_smoking_bay_campaign_integration.py" in out
        if tier_name == "quick":
            assert "Domains covered (7/7)" in out
        if tier_name == "integration":
            assert "Backend -m: integration" in out

    # `--tier affected --dry-run` on unknown path clearly explains full non-browser fallback.
    monkeypatch.setattr(verify, "detect_changed_files", lambda _ref, root=ROOT: [".github/workflows/verify.yml"])
    assert verify.main(["--tier", "affected", "--dry-run"]) == 0
    fallback_out = capsys.readouterr().out
    assert "Fallback: full non-browser verification triggered" in fallback_out
    assert "full non-browser fallback" in fallback_out


def test_duration_based_partitioning_improves_eight_file_benchmark_and_handles_edge_cases(tmp_path):
    import itertools
    import json
    import random

    verify = _load_verify()
    timings = verify._load_test_timings()
    backend_dir = ROOT / "engine-backend"

    # Checked-in weights file must be valid schema v1 with deterministically sorted keys.
    weights_path = ROOT / "scripts/backend_test_timings.json"
    raw_text = weights_path.read_text(encoding="utf-8")
    report = timings.load_timing_report(weights_path)
    assert report["schema_version"] == timings.TIMING_SCHEMA_VERSION
    assert report["format"] == timings.TIMING_FORMAT
    assert report["kind"] == timings.WEIGHTS_KIND
    assert raw_text == json.dumps(report, indent=2, sort_keys=True) + "\n"
    for rel in report["files"]:
        assert (backend_dir / rel).is_file(), f"Stale missing file in checked-in weights: {rel}"

    benchmark_8 = [
        "tests/test_campaign_store.py",
        "tests/test_campaign_api.py",
        "tests/test_campaign_manual_saves.py",
        "tests/test_campaign_regional_arcs.py",
        "tests/test_session_runtime.py",
        "tests/test_vasan_campaign_integration.py",
        "tests/test_smoking_bay_campaign_integration.py",
        "tests/test_player_deployment.py",
    ]
    observed_durations = {rel: float(report["files"][rel]["total_seconds"]) for rel in benchmark_8}

    # Old byte-size partition (for comparison against baseline.md behavior)
    byte_weights = {rel: max(1, (backend_dir / rel).stat().st_size) for rel in benchmark_8}
    old_assign = assign_balanced_shards(byte_weights, 4)
    old_bucket_loads = [0.0] * 4
    for rel, b_idx in old_assign.items():
        old_bucket_loads[b_idx - 1] += observed_durations[rel]
    old_makespan = max(old_bucket_loads)

    # New duration-based partition using checked-in scripts/backend_test_timings.json
    buckets = partition_backend_files(backend_dir, benchmark_8, 4)
    assert len(buckets) == 4
    flattened = [item for bucket in buckets for item in bucket]
    assert sorted(flattened) == sorted(benchmark_8)
    assert len(flattened) == len(set(flattened))

    # The 3 heaviest benchmark files must NEVER share a bucket across 4 workers.
    heavy_three = (
        "tests/test_campaign_api.py",
        "tests/test_campaign_manual_saves.py",
        "tests/test_campaign_regional_arcs.py",
    )
    bucket_of = {rel: idx for idx, bucket in enumerate(buckets) for rel in bucket}
    assert len({bucket_of[rel] for rel in heavy_three}) == 3

    new_bucket_loads = [sum(observed_durations[rel] for rel in bucket) for bucket in buckets]
    new_makespan = max(new_bucket_loads)
    vals = [observed_durations[rel] for rel in benchmark_8]
    # Exact optimal 4-way makespan for these 8 real durations (symmetry-broken: vals[0] in bucket 0).
    exact_optimal = min(
        max(
            vals[0] + sum(vals[i] for i in range(1, 8) if assign[i - 1] == 0),
            *(sum(vals[i] for i in range(1, 8) if assign[i - 1] == b) for b in (1, 2, 3)),
        )
        for assign in itertools.product(range(4), repeat=7)
    )
    assert new_makespan <= exact_optimal * 1.05
    assert new_makespan <= old_makespan

    # Compare against baseline 4-worker durations where api=193.25s < manual_saves+session+vasan (~209.5s).
    baseline_durations = {
        "tests/test_campaign_api.py": 193.25,
        "tests/test_campaign_manual_saves.py": 171.31,
        "tests/test_campaign_regional_arcs.py": 131.04,
        "tests/test_vasan_campaign_integration.py": 29.79,
        "tests/test_smoking_bay_campaign_integration.py": 19.76,
        "tests/test_player_deployment.py": 9.06,
        "tests/test_session_runtime.py": 8.41,
        "tests/test_campaign_store.py": 1.97,
    }
    old_baseline_loads = [0.0] * 4
    for rel, b_idx in old_assign.items():
        old_baseline_loads[b_idx - 1] += baseline_durations[rel]
    baseline_buckets = partition_backend_files(backend_dir, benchmark_8, 4, file_weights=baseline_durations)
    new_baseline_loads = [sum(baseline_durations[rel] for rel in bucket) for bucket in baseline_buckets]
    assert max(new_baseline_loads) < max(old_baseline_loads)

    # Shuffled input orders produce identical deterministic buckets.
    rng = random.Random(42)
    for _ in range(5):
        shuffled = list(benchmark_8)
        rng.shuffle(shuffled)
        assert partition_backend_files(backend_dir, shuffled, 4) == buckets

    # Missing, stale (extra deleted files), malformed JSON, and new unmeasured files all remain
    # strictly disjoint and complete without crashing or dropping files.
    extended = [*benchmark_8, "tests/test_brand_new_unmeasured.py"]

    missing_buckets = partition_backend_files(backend_dir, extended, 4, weights_path=tmp_path / "missing.json")
    assert sorted(f for b in missing_buckets for f in b) == sorted(extended)

    malformed_path = tmp_path / "malformed.json"
    malformed_path.write_text("{not valid json", encoding="utf-8")
    malformed_buckets = partition_backend_files(backend_dir, extended, 4, weights_path=malformed_path)
    assert sorted(f for b in malformed_buckets for f in b) == sorted(extended)

    stale_report = {
        "schema_version": 1,
        "format": timings.TIMING_FORMAT,
        "kind": timings.WEIGHTS_KIND,
        "files": {
            **report["files"],
            "tests/test_deleted_old_file.py": {"complete": True, "test_count": 50, "total_seconds": 999.0},
            "tests/test_bool_corrupt.py": {"complete": True, "test_count": True, "total_seconds": True},
        },
    }
    stale_path = tmp_path / "stale_weights.json"
    stale_path.write_text(json.dumps(stale_report), encoding="utf-8")
    stale_buckets = partition_backend_files(backend_dir, extended, 4, weights_path=stale_path)
    flattened_stale = [f for b in stale_buckets for f in b]
    assert sorted(flattened_stale) == sorted(extended)
    assert "tests/test_deleted_old_file.py" not in flattened_stale
    assert len({next(i for i, b in enumerate(stale_buckets) if rel in b) for rel in heavy_three}) == 3


def test_backend_file_shard_uses_shared_weights_with_disjoint_complete_fallback_across_edge_cases(tmp_path):
    import json
    import random

    verify = _load_verify()
    timings = verify._load_test_timings()
    rootpath = Path("/repo/engine-backend")

    class FakeItem:
        def __init__(self, rel, name, sub=False):
            self.path = rootpath / rel
            self.nodeid = f"{rel}::{name}"
            self._sub = sub

        def get_closest_marker(self, name):
            return object() if (name == "subprocess" and self._sub) else None

    # Include heavy measured benchmark files, parametrized tests sharing one file,
    # subprocess tests, and brand-new unmeasured files.
    items_template = [
        *[FakeItem("tests/test_campaign_api.py", f"test_api[{i}]") for i in range(6)],
        *[FakeItem("tests/test_campaign_manual_saves.py", f"test_save[{i}]", sub=(i == 0)) for i in range(4)],
        *[FakeItem("tests/test_campaign_regional_arcs.py", f"test_arc[{i}]") for i in range(4)],
        *[FakeItem("tests/test_vasan_campaign_integration.py", f"test_vasan[{i}]") for i in range(3)],
        *[FakeItem("tests/test_smoking_bay_campaign_integration.py", f"test_sb[{i}]") for i in range(3)],
        *[FakeItem("tests/test_session_runtime.py", f"test_sess[{i}]") for i in range(3)],
        *[FakeItem("tests/test_campaign_store.py", f"test_store[{i}]") for i in range(4)],
        *[FakeItem("tests/test_player_deployment.py", f"test_dep[{i}]") for i in range(4)],
        *[FakeItem("tests/test_brand_new_param.py", f"test_p[{x}-{y}]") for x in ("a", "b") for y in (1, 2, 3)],
        *[FakeItem("tests/test_brand_new_sub.py", f"test_sub_{i}", sub=True) for i in range(2)],
    ]
    config = SimpleNamespace(
        rootpath=rootpath,
        hook=SimpleNamespace(pytest_deselected=lambda items: None),
    )

    def _run_all_shards(items_in, *, weights_path=verify.DEFAULT_TIMINGS_WEIGHTS, total=4):
        seen_nodeids = []
        file_to_shards = {}
        for shard_no in range(1, total + 1):
            items_copy = list(items_in)
            plugin = verify.BackendFileShard(shard_no, total, weights_path=weights_path)
            plugin.pytest_collection_modifyitems(config, items_copy)
            for item in items_copy:
                seen_nodeids.append(item.nodeid)
                rel = item.path.relative_to(rootpath).as_posix()
                file_to_shards.setdefault(rel, set()).add(shard_no)
        assert len(seen_nodeids) == len(items_in)
        assert sorted(seen_nodeids) == sorted(i.nodeid for i in items_in)
        assert all(len(shards) == 1 for shards in file_to_shards.values())
        return {rel: next(iter(shards)) for rel, shards in file_to_shards.items()}

    # 1. Checked-in weights separate the 3 heaviest files onto distinct shards.
    base_map = _run_all_shards(items_template)
    assert len({
        base_map["tests/test_campaign_api.py"],
        base_map["tests/test_campaign_manual_saves.py"],
        base_map["tests/test_campaign_regional_arcs.py"],
    }) == 3

    # 2. Shuffled collection order produces the exact same shard assignment.
    rng = random.Random(123)
    for _ in range(5):
        shuffled = list(items_template)
        rng.shuffle(shuffled)
        assert _run_all_shards(shuffled) == base_map

    # 3. Missing, malformed, and stale (extra deleted entries) weights degrade cleanly & deterministically.
    missing_map = _run_all_shards(items_template, weights_path=tmp_path / "does_not_exist.json")
    assert len(missing_map) == 10

    bad_json = tmp_path / "bad.json"
    bad_json.write_text('{"schema_version": 999, "format": "wrong"}', encoding="utf-8")
    malformed_map = _run_all_shards(items_template, weights_path=bad_json)
    assert malformed_map == missing_map  # both fall back to identical deterministic item/subprocess weights

    checked_in = timings.load_timing_report(verify.DEFAULT_TIMINGS_WEIGHTS)
    stale_payload = {
        **checked_in,
        "files": {
            **checked_in["files"],
            "tests/test_removed_stale.py": {"complete": True, "test_count": 10, "total_seconds": 500.0},
        },
    }
    stale_path = tmp_path / "stale.json"
    stale_path.write_text(json.dumps(stale_payload), encoding="utf-8")
    stale_map = _run_all_shards(items_template, weights_path=stale_path)
    assert "tests/test_removed_stale.py" not in stale_map
    assert len({
        stale_map["tests/test_campaign_api.py"],
        stale_map["tests/test_campaign_manual_saves.py"],
        stale_map["tests/test_campaign_regional_arcs.py"],
    }) == 3


def test_isolated_session_runtime_and_program_identity_routing(monkeypatch):
    """Isolated session_runtime.py and planned adventure/program_identity.py edits reach P4 and measured integrity suites."""
    verify = _load_verify()
    parser = verify.build_parser()

    sr_plan = plan_changed_targets(["engine-backend/session_runtime.py"])
    assert not sr_plan.full_fallback
    assert sr_plan.scopes == ("backend", "catalogs")
    assert set(sr_plan.backend_suites) == {"adventures", "blackmarsh_campaign", "infra"}
    sr_files = set(select_domain_files(TESTS_DIR, sr_plan.backend_suites))
    assert "tests/test_session_runtime.py" in sr_files
    assert "tests/test_campaign_regional_combat_api.py" in sr_files
    assert "tests/test_campaign_api.py" in sr_files

    monkeypatch.setattr(verify, "detect_changed_files", lambda _ref, root=ROOT: ["engine-backend/session_runtime.py"])
    sr_cli = verify.resolve_plan(parser.parse_args(["--tier", "affected"]))
    assert "tests/test_campaign_regional_combat_api.py" in sr_cli["target_files"]
    assert "tests/test_session_runtime.py" in sr_cli["target_files"]

    pi_plan = plan_changed_targets(["engine-backend/adventure/program_identity.py"])
    assert not pi_plan.full_fallback
    assert pi_plan.scopes == ("backend",)
    assert set(pi_plan.backend_suites) == {"rules", "blackmarsh_campaign", "blackmarsh_measured"}
    pi_files = set(select_domain_files(TESTS_DIR, pi_plan.backend_suites))
    for required in (
        "tests/test_bm29_native_scene_elapsed.py",
        "tests/test_bm29_quiet_movement.py",
        "tests/test_bm29_foreign_fog_readers.py",
        "tests/test_botanical_polish.py",
        "tests/test_bm28_revivify_quiet_scene.py",
        "tests/test_bm28_revivify_production_hooks.py",
    ):
        assert required in pi_files

    monkeypatch.setattr(
        verify, "detect_changed_files", lambda _ref, root=ROOT: ["engine-backend/adventure/program_identity.py"]
    )
    pi_cli = verify.resolve_plan(parser.parse_args(["--tier", "affected"]))
    assert "tests/test_bm29_native_scene_elapsed.py" in pi_cli["target_files"]
    assert "tests/test_bm28_revivify_quiet_scene.py" in pi_cli["target_files"]


def test_resolve_backend_workers_auto_scales_up_to_24_and_caps_by_files(monkeypatch):
    verify = _load_verify()
    monkeypatch.setattr(verify.os, "cpu_count", lambda: 32)
    assert verify.resolve_backend_workers("auto", file_count=348) == 24
    assert verify.resolve_backend_workers("auto", file_count=6) == 6
    assert verify.resolve_backend_workers("auto", file_count=2) == 1
    monkeypatch.setattr(verify.os, "cpu_count", lambda: 16)
    assert verify.resolve_backend_workers("auto", file_count=348) == 16
    monkeypatch.setattr(verify.os, "cpu_count", lambda: 8)
    assert verify.resolve_backend_workers("auto", file_count=348) == 8


def test_verify_godot_scope_and_frontend_production_build_planning(capsys):
    """--scope godot stays opt-in (excluded from default/--tier full) and --scope frontend plans next build."""
    verify = _load_verify()
    parser = verify.build_parser()

    default_plan = verify.resolve_plan(parser.parse_args([]))
    assert "godot" not in default_plan["scopes"]

    godot_default = verify.resolve_plan(parser.parse_args(["--scope", "godot"]))
    assert godot_default["scopes"] == ("godot",)
    assert godot_default["godot_tier"] == "headless"
    assert godot_default["godot_only"] == ()

    godot_custom = verify.resolve_plan(
        parser.parse_args(["--scope", "godot", "--godot-tier", "parity", "--godot-only", "connection,metric"])
    )
    assert godot_custom["scopes"] == ("godot",)
    assert godot_custom["godot_tier"] == "parity"
    assert godot_custom["godot_only"] == ("connection", "metric")

    assert verify.main(["--scope", "frontend", "--dry-run"]) == 0
    fe_out = capsys.readouterr().out
    assert "Frontend production build" in fe_out

    assert verify.main(["--scope", "godot", "--dry-run"]) == 0
    gd_out = capsys.readouterr().out
    assert "Godot test suite [headless]" in gd_out
    assert "run_all.py" in gd_out
