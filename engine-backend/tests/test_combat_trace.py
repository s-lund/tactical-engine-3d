"""R6 C1 deterministic combat characterization trace verification tests.

Proves:
1. `docs/restructuring/combat-boundaries.md` documents the complete `GameSession`
   MRO and key override inventory.
2. Recorded golden traces under `tests/fixtures/combat_traces/` cover sandbox,
   district, regional, and measured play across deployment, interruption/resumption,
   reactions, death, concentration, flight, discovery, area targets, and limited
   resources.
3. Repeat runs reproduce identical actions, states, RNG digests, costs, and
   event order (normalizing only explained transient IDs with preserved
   relationships).
4. Deliberate event reordering, double-spending, RNG/cost drift, or broken
   transient ID relationships fail comparison immediately.
"""
from __future__ import annotations

from copy import deepcopy
import pathlib
import pytest

from combat_trace import (
    FIXTURES_DIR,
    SCENARIOS,
    compare_traces,
    fixture_path,
    load_fixture,
    record_scenario,
    verify_normalized_relationships,
)
from game import GameSession

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
BOUNDARIES_DOC = REPO_ROOT / "docs" / "restructuring" / "combat-boundaries.md"

REQUIRED_MODES = {"sandbox", "district", "regional", "measured"}
REQUIRED_MECHANICS = {
    "deployment",
    "interruption_and_resumption",
    "reactions",
    "death",
    "concentration",
    "flight",
    "discovery",
    "area_targets",
    "limited_resources",
}


def test_combat_boundaries_doc_covers_full_gamesession_mro_and_overrides() -> None:
    assert BOUNDARIES_DOC.is_file(), f"Missing {BOUNDARIES_DOC}"
    doc = BOUNDARIES_DOC.read_text(encoding="utf-8")
    for cls in GameSession.__mro__:
        if cls is object:
            continue
        assert cls.__name__ in doc, f"GameSession MRO class {cls.__name__} missing from combat-boundaries.md"
    for method_name in (
        "apply",
        "to_state",
        "_targeting_lists",
        "_enqueue",
        "_advance_queue",
        "_validate_queued_walk",
        "_validate_queued_flight",
        "_hurt",
        "_remove_dead",
        "_resolve_ability",
        "_ability_enablement",
        "_cast_status_area",
    ):
        assert f"`{method_name}`" in doc, f"Override `{method_name}` missing from combat-boundaries.md"
    assert "tests/test_combat_trace.py" in doc
    assert "engine-backend/tests/combat_trace.py --compare" in doc


def test_trace_matrix_covers_all_required_play_modes_and_mechanics() -> None:
    modes = {s.mode for s in SCENARIOS}
    mechanics = {m for s in SCENARIOS for m in s.mechanics}
    assert REQUIRED_MODES <= modes, f"Missing play modes: {REQUIRED_MODES - modes}"
    assert REQUIRED_MECHANICS <= mechanics, f"Missing mechanics: {REQUIRED_MECHANICS - mechanics}"

    for spec in SCENARIOS:
        path = fixture_path(spec.id)
        assert path.is_file(), f"Missing recorded golden fixture: {path}"
        data = load_fixture(spec.id)
        assert data["scenario_id"] == spec.id
        assert data["mode"] == spec.mode
        assert data["seed"] == spec.seed
        assert len(data["steps"]) > 0
        verify_normalized_relationships(data)


@pytest.mark.parametrize("spec", SCENARIOS, ids=[s.id for s in SCENARIOS])
def test_golden_trace_matches_recorded_fixture(spec) -> None:
    expected = load_fixture(spec.id)
    actual = record_scenario(spec.id)
    diffs = compare_traces(expected, actual)
    assert diffs == [], f"Trace drift in {spec.id}:\n" + "\n".join(diffs[:20])


@pytest.mark.parametrize(
    "scenario_id",
    [
        "sandbox_deployment_and_combat",
        "sandbox_interruption_reactions_concentration",
        "district_combat_encounter",
        "regional_borders_combat",
    ],
)
def test_repeat_runs_reproduce_identical_traces_in_process(scenario_id: str) -> None:
    run1 = record_scenario(scenario_id)
    run2 = record_scenario(scenario_id)
    diffs = compare_traces(run1, run2)
    assert diffs == [], f"Repeat run divergence in {scenario_id}:\n" + "\n".join(diffs[:20])


def test_recorded_traces_exercise_concrete_combat_state_transitions() -> None:
    # 1. Deployment + rejected pre-confirm action (zero RNG/state drift) + limited resource + death
    dep = load_fixture("sandbox_deployment_and_combat")
    assert dep["initial_state"]["deployment_pending"] is True
    assert dep["steps"][0]["error"] is not None
    assert dep["steps"][0]["rng_sha256"] == dep["initial_rng_sha256"]
    assert dep["steps"][-1]["state"]["deployment_pending"] is False
    assert any(
        u["feature_uses"].get("second_wind", 99) < dep["initial_state"]["units"][1]["feature_uses"].get("second_wind", 99)
        for st in dep["steps"]
        for u in st["state"]["units"]
        if u["id"] == "hero_fighter"
    )

    # 2. Concentration + reactions + interruption/resumption
    oa = load_fixture("sandbox_interruption_reactions_concentration")
    assert any(
        u["concentrating_ability"] == "bless"
        for st in oa["steps"]
        for u in st["state"]["units"]
        if u["id"] == "hero_cleric"
    )
    assert any(
        not u["reaction_available"]
        for st in oa["steps"]
        for u in st["state"]["units"]
        if u["id"] == "orc_1"
    )

    # 3. Area targets + limited resources + rejected double slot cast + death
    area = load_fixture("sandbox_area_and_limited_resources")
    wiz_init = next(u for u in area["initial_state"]["units"] if u["id"] == "hero_wizard")
    cast_step = next(st for st in area["steps"] if st["action"]["type"] == "cast" and st["error"] is None)
    wiz_after = next(u for u in cast_step["state"]["units"] if u["id"] == "hero_wizard")
    assert wiz_after["spell_slots"]["3"] == wiz_init["spell_slots"]["3"] - 1
    rejected_cast = next(st for st in area["steps"] if st["action"]["type"] == "cast" and st["error"] is not None)
    assert "spell slot" in rejected_cast["error"].lower()
    assert any(
        u["dead"] or u["hp"] == 0
        for st in area["steps"]
        for u in st["state"]["units"]
        if u["controller"] == "ai"
    )

    # 4. Discovery & visibility expansion
    disc = load_fixture("sandbox_discovery_and_interruption")
    init_vis = disc["initial_state"]["visible_tile_count"]
    assert any(
        (st["state"]["visible_tile_count"] or 0) > (init_vis or 0)
        for st in disc["steps"]
    )

    # 5. Measured flight altitude + concentration + area volume cast
    meas = load_fixture("measured_flight_and_area_volume")
    assert any(
        u["movement_mode"] == "flight" and u["flight_altitude_feet"] == 15
        for st in meas["steps"]
        for u in st["state"]["units"]
    )
    assert any(
        st["action"].get("ability_id") == "burning_hands" and st["error"] is None
        for st in meas["steps"]
    )

    # 6. Measured quiet movement: non-null view.game/playback/playback_epoch, cancel interruption, resumed completion
    quiet = load_fixture("measured_quiet_discovery")
    assert quiet["steps"][0]["action"]["type"] == "quiet_move_begin"
    assert quiet["steps"][0]["state"]["game"] is not None
    assert quiet["steps"][0]["state"]["playback"] is not None
    assert quiet["steps"][0]["state"]["playback"]["kind"] == "move"
    assert len(quiet["steps"][0]["state"]["playback"]["path"]) >= 2
    assert quiet["steps"][0]["state"]["playback_epoch"] is not None
    # Step 1 cancels mid-walk without mutating durable scene_positions or elapsed_rounds
    assert quiet["steps"][1]["action"]["type"] == "quiet_move_continue"
    assert quiet["steps"][1]["action"]["action"]["type"] == "cancel_move"
    assert quiet["steps"][1]["state"]["quiet_pending"] is None
    assert quiet["steps"][1]["state"]["scene_positions"] == quiet["initial_state"]["scene_positions"]
    assert quiet["steps"][1]["state"]["elapsed_rounds"] == quiet["initial_state"]["elapsed_rounds"]
    # Resumed walk settles to destination and advances durable scene_positions & revision
    assert quiet["steps"][-1]["state"]["quiet_pending"] is None
    assert quiet["steps"][-1]["state"]["district_revision"] > quiet["initial_state"]["district_revision"]
    assert quiet["steps"][-1]["state"]["scene_positions"] != quiet["initial_state"]["scene_positions"]


def test_deliberate_event_reorder_fails_comparison() -> None:
    expected = load_fixture("sandbox_area_and_limited_resources")
    reordered = deepcopy(expected)
    # Find a step with >= 2 log_delta entries and swap their order
    target_step = next(
        st for st in reordered["steps"] if len(st["log_delta"]) >= 2
    )
    target_step["log_delta"][0], target_step["log_delta"][1] = (
        target_step["log_delta"][1],
        target_step["log_delta"][0],
    )
    diffs = compare_traces(expected, reordered)
    assert diffs, "Deliberate event reorder in log_delta MUST fail comparison"
    assert any("log_delta" in d for d in diffs)


def test_deliberate_double_spend_fails_comparison() -> None:
    expected = load_fixture("sandbox_area_and_limited_resources")
    double_spent = deepcopy(expected)
    cast_step = next(
        st for st in double_spent["steps"]
        if st["action"]["type"] == "cast" and st["error"] is None
    )
    wiz = next(u for u in cast_step["state"]["units"] if u["id"] == "hero_wizard")
    wiz["spell_slots"]["3"] -= 1
    diffs = compare_traces(expected, double_spent)
    assert diffs, "Deliberate spell-slot double spend MUST fail comparison"
    assert any("spell_slots.3" in d for d in diffs)


def test_deliberate_rng_and_action_cost_drift_fails_comparison() -> None:
    expected = load_fixture("sandbox_deployment_and_combat")
    drifted = deepcopy(expected)
    drifted["steps"][1]["rng_sha256"] = "0" * 64
    diffs = compare_traces(expected, drifted)
    assert diffs and any("rng_sha256" in d for d in diffs)

    cost_drifted = deepcopy(expected)
    cost_drifted["steps"][-1]["state"]["units"][0]["action_available"] = not cost_drifted["steps"][-1]["state"]["units"][0]["action_available"]
    diffs_cost = compare_traces(expected, cost_drifted)
    assert diffs_cost and any("action_available" in d for d in diffs_cost)


def test_broken_transient_id_relationship_fails_verification() -> None:
    quiet = load_fixture("measured_quiet_discovery")

    # 1. Broken transaction_id
    broken_tx = deepcopy(quiet)
    cont = next(st for st in broken_tx["steps"] if st["action"]["type"] == "quiet_move_continue")
    cont["action"]["transaction_id"] = "<transaction_id:999>"
    with pytest.raises(AssertionError, match="transaction_id mismatch"):
        verify_normalized_relationships(broken_tx)

    # 2. Broken playback_id
    broken_pb = deepcopy(quiet)
    cont_pb = next(
        st for st in broken_pb["steps"]
        if st["action"]["type"] == "quiet_move_continue" and st["action"].get("playback_id") is not None
    )
    cont_pb["action"]["playback_id"] = 99999
    with pytest.raises(AssertionError, match="playback_id mismatch"):
        verify_normalized_relationships(broken_pb)

    # 3. Broken playback_epoch
    broken_epoch = deepcopy(quiet)
    cont_ep = next(
        st for st in broken_epoch["steps"]
        if st["action"]["type"] == "quiet_move_continue" and st["action"].get("playback_epoch") is not None
    )
    cont_ep["action"]["playback_epoch"] = "<playback_epoch:999>"
    with pytest.raises(AssertionError, match="playback_epoch mismatch"):
        verify_normalized_relationships(broken_epoch)

    # 4. Fail-closed when prior state has no playback but continuation supplies playback_id
    missing_prev_pb = deepcopy(quiet)
    missing_prev_pb["steps"][0]["state"]["playback"] = None
    with pytest.raises(AssertionError, match="prior state had no playback"):
        verify_normalized_relationships(missing_prev_pb)
