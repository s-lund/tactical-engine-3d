"""Adversarial mutation & H1-pattern tests for immutable Program identity (R6 / H2a).

Covers all three H1 measured-scene call patterns:
1. Repeated immutable ``Program`` definition checks (86 calls in measured scene),
2. Mutable dictionary factory inputs to ``_program_pin`` (4 calls from
   ``_freeze_factory_graph`` / ``_factory_graph_unchanged``),
3. Direct ``_replay_fingerprint`` calls on mutable runtime work/state graphs
   (194 calls in measured scene).

Proves fail-closed rejection for:
- deliberate in-place nested mutations,
- mutable dictionary factory mutations,
- replaced children (including equal deep clones),
- alias changes,
- callback mutations (functions, bound methods, callable instances),
- changed definitions and TOCTOU concurrent mutations,
- stale receipts, and
- invalid replay owners.

SRD 5.2 rules baseline: see rules/SRD_CC_v5.2.pdf and NOTICE.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePosixPath
import random

import pytest

from adventure.botanical_scene_positions import (
    NativeSceneReceipt,
    first_native_scene_receipt,
    initialize_scene_positions,
    validate_native_scene_receipt,
    validate_native_scene_table,
)
from adventure.composition_current import compose
from adventure.district import DistrictSession
from adventure.program_identity import (
    ProgramIdentityCache,
    clear_program_identity_cache,
    compile_program_storage_guard,
    is_program_definition,
    mutable_graph_digest,
    program_definition_digest,
    program_identity_stats,
    program_or_work_pin,
    reset_program_identity_stats,
)
from game_botanical_scene_elapsed import (
    NativeElapsedOwner,
    _factory_graph_unchanged,
    _freeze_factory_graph,
    native_elapsed_transaction,
)
from game_c5_revivify_inventory_delta import _replay_fingerprint
from models import CharacterDraft
from srd.character import finalize_character
from test_bm26b_contract import geometry
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate


def _build_measured_session(seed: int = 27) -> DistrictSession:
    """Fast synthetic measured-scene DistrictSession with real native receipts."""
    raw = cache_package()
    raw["encounters"][0]["geometry"] = geometry(gallery=False)
    native = raw["encounters"][0]["combatants"][0]
    native.update(x=7, y=8, facing="S")
    raw["routes"][0]["duration_rounds"] = 1
    raw["measured_scenes"] = [
        dict(
            location="room",
            encounter="encounter.probe",
            initial_deployment=dict(
                kind="existing_southern_formation",
                origin=dict(x=6, y=12),
                support_feet=0,
            ),
        )
    ]
    raw["object_placements"] = [
        dict(
            object="object.cabinet",
            location="room",
            encounter="encounter.probe",
            position=dict(x=5, y=10),
            footprint_w=1,
            footprint_h=1,
            support_feet=0,
            foot_feet=0,
            body_feet=5,
            solid=True,
            cover_degree="half",
            target_sample_offset_feet=5,
        )
    ]
    for encounter in raw["encounters"]:
        encounter["resolution_reward_variants"] = dict(combat="won")
        raw["actions"].append(
            action(
                f"finish.{encounter['id']}",
                [dict(op="resolve_encounter", encounter=encounter["id"], method="combat")],
                where=encounter["location"],
                trigger="combat_resolved",
                encounter=encounter["id"],
            )
        )
    ir = validate(raw)
    records = [
        finalize_character(
            CharacterDraft(name=key, species_id="human", background_id="soldier", class_id=key),
            character_id=key,
        )
        for key in ("fighter", "sorcerer", "cleric", "rogue")
    ]
    session = DistrictSession(ir, records, catalog=catalog(), rng=random.Random(seed))
    session.execute("accept", expected_revision=session.state.revision)
    state = session._work.state
    state.mode, state.active_encounter = "explore", None
    state.location = "room"
    state.known_locations.add("room")
    state.visited_locations.discard("room")
    encounter = next(row for row in session.program.encounters if row.id == "encounter.probe")
    state.scene_positions["room"] = initialize_scene_positions(
        session.program,
        state,
        {},
        location="room",
        encounter_id="encounter.probe",
        geometry=encounter.geometry,
        deployment="attacking",
        approach="S",
    )
    state.native_scene_receipts["room"] = first_native_scene_receipt(session.program, state)
    state.visited_locations.add("room")
    validate_native_scene_table(session.program, state)
    session._transaction(state.revision, lambda work: None)
    return session


@pytest.fixture(autouse=True)
def _clean_default_program_identity_cache():
    clear_program_identity_cache()
    reset_program_identity_stats()
    yield
    clear_program_identity_cache()
    reset_program_identity_stats()


# ---------------------------------------------------------------------------
# H1 Call Pattern 1: Immutable Program definition checks (86 calls in measured)
# ---------------------------------------------------------------------------


def test_h1_pattern_program_inputs_match_replay_fingerprint_and_reuse_verified_guard():
    session = _build_measured_session()
    program = session.program
    assert is_program_definition(program) is True

    expected = _replay_fingerprint(program)
    cache = ProgramIdentityCache()
    compute_calls = 0

    def counting_digest(value):
        nonlocal compute_calls
        compute_calls += 1
        return _replay_fingerprint(value)

    # Simulate the 86 repeated Program checks recorded in H1 measured scene.
    digests = [cache.pin(program, digest_fn=counting_digest) for _ in range(86)]
    assert all(digest == expected for digest in digests)
    assert compute_calls == 1

    stats = cache.stats()
    assert stats.program_misses == 1
    assert stats.program_hits == 85
    assert stats.program_invalidations == 0
    assert stats.program_uncacheable == 0
    assert stats.mutable_bypasses == 0
    assert stats.cache_entries == 1


def test_full_composed_blackmarsh_program_compiles_guard_and_matches_replay_fingerprint():
    from campaign_packages import primary_package, registered_districts

    program = compose([primary_package(), *registered_districts()])
    expected = _replay_fingerprint(program)

    guard = compile_program_storage_guard(program)
    assert guard is not None
    assert guard.node_count > 10_000
    assert guard.unchanged() is True

    first = program_definition_digest(program)
    second = program_definition_digest(program)
    assert first == expected
    assert second == expected

    stats = program_identity_stats()
    assert stats.program_misses == 1
    assert stats.program_hits == 1
    assert stats.program_uncacheable == 0


# ---------------------------------------------------------------------------
# H1 Call Pattern 2: Mutable dictionary factory inputs to _program_pin (4 calls)
# ---------------------------------------------------------------------------


def test_a_frame_holding_the_whole_program_is_guarded_and_a_small_caller_does_not_evict_it():
    import game_botanical_support_actions as bodies
    from adventure import program_identity as identity
    from campaign_packages import primary_package, registered_districts

    program = compose([primary_package(), *registered_districts()])
    guard = identity.get_or_compile_program_storage_guard(program, node_limit=bodies._FRAME_NODE_LIMIT)
    assert guard is not None
    # The reason for the larger allowance, and the room left before it is needed again.
    assert bodies._OBSERVATION_NODE_LIMIT < guard.node_count < bodies._FRAME_NODE_LIMIT // 2
    assert bodies._capture_storage_guards((program, {"unit": [1]}), node_limit=bodies._FRAME_NODE_LIMIT) is not None
    assert identity.get_or_compile_program_storage_guard(program, node_limit=20_000) is None
    assert identity.get_or_compile_program_storage_guard(program, node_limit=bodies._FRAME_NODE_LIMIT) is guard


def test_h1_pattern_mutable_dict_factory_inputs_bypass_cache_and_reject_mutations():
    session = _build_measured_session()
    prior = session._work.state.native_scene_receipts["room"]
    alive = tuple(sorted((u for u in prior.units if not u.dead), key=lambda u: u.id))
    dead = tuple(sorted((u for u in prior.dead_bodies if u.dead), key=lambda u: u.id))
    inputs = dict(
        version=prior.version,
        location="room",
        encounter_id=prior.encounter_id,
        source_sha256=prior.source_sha256,
        elapsed_rounds=session._work.state.elapsed_rounds,
        origin=prior.origin,
        units=alive,
        dead_bodies=dead,
    )

    assert is_program_definition(inputs) is False
    assert compile_program_storage_guard(inputs) is None  # type: ignore[arg-type]

    cache = ProgramIdentityCache()
    # 4 calls mirroring _freeze_factory_graph + _factory_graph_unchanged pairs.
    pins = [cache.pin(inputs) for _ in range(4)]
    expected = _replay_fingerprint(inputs)
    assert all(pin == expected for pin in pins)
    assert cache.stats().mutable_bypasses == 4
    assert cache.stats().cache_entries == 0
    assert cache.stats().program_hits == 0

    # Freeze via real factory graph helper, then mutate a live Unit inside inputs.
    frozen = _freeze_factory_graph(inputs)
    assert _factory_graph_unchanged(frozen, inputs) is True

    alive[0].hp -= 1
    mutated_pin = cache.pin(inputs)
    assert mutated_pin != expected
    assert mutated_pin == _replay_fingerprint(inputs)
    assert _factory_graph_unchanged(frozen, inputs) is False

    # Also test top-level mutable dictionary mutation.
    alive[0].hp += 1
    assert cache.pin(inputs) == expected
    inputs["elapsed_rounds"] += 1
    assert cache.pin(inputs) != expected
    assert cache.stats().cache_entries == 0


# ---------------------------------------------------------------------------
# H1 Call Pattern 3: Direct _replay_fingerprint calls on mutable Work/State (194 calls)
# ---------------------------------------------------------------------------


def test_h1_pattern_direct_replay_fingerprint_calls_remain_uncached_for_mutable_work():
    session = _build_measured_session()
    work = deepcopy(session._work)

    # Non-Program mutable graphs: Work, State, (State, RNG), (State, units)
    samples = [
        work,
        work.state,
        (work.state, work.rng),
        (work.state, tuple(work.state.party.units.values())),
    ]
    for sample in samples:
        assert is_program_definition(sample) is False

    cache = ProgramIdentityCache()
    # Simulate repeated direct mutable fingerprint calls without any caching.
    baseline_pins = [cache.mutable_digest(sample) for sample in samples]
    assert baseline_pins == [_replay_fingerprint(sample) for sample in samples]
    assert cache.stats().mutable_bypasses == len(samples)
    assert cache.stats().cache_entries == 0

    # Verify Work replay-proof bookkeeping exclusions remain identical to _replay_fingerprint.
    work.revival_replay_proofs.add("proof-1")
    assert cache.mutable_digest(work) == baseline_pins[0]
    assert cache.mutable_digest(work) == _replay_fingerprint(work)

    # Mutate real Work / State / RNG / Unit fields -> every pin changes immediately.
    work.state.elapsed_rounds += 1
    assert cache.mutable_digest(work.state) != baseline_pins[1]
    assert cache.mutable_digest((work.state, work.rng)) != baseline_pins[2]

    work.rng.randint(1, 20)
    assert cache.mutable_digest((work.state, work.rng)) == _replay_fingerprint((work.state, work.rng))

    hero = next(iter(work.state.party.units.values()))
    hero.hp -= 2
    assert cache.mutable_digest((work.state, tuple(work.state.party.units.values()))) != baseline_pins[3]
    assert cache.stats().cache_entries == 0


# ---------------------------------------------------------------------------
# Never cache solely by id() or revision counter
# ---------------------------------------------------------------------------


def test_never_caches_solely_by_object_identity_or_revision():
    session = _build_measured_session()
    program = session.program
    original_id = id(program)
    original_version = program.package_version
    original_state_revision = session._work.state.revision

    cache = ProgramIdentityCache()
    pin_before = cache.program_digest(program)
    assert cache.program_digest(program) == pin_before
    assert cache.stats().program_hits == 1

    # Same id(program), same package_version, same state.revision — mutate nested data.
    program.owner["shadow.entry"] = program.id
    assert id(program) == original_id
    assert program.package_version == original_version
    assert session._work.state.revision == original_state_revision

    pin_after = cache.program_digest(program)
    assert pin_after != pin_before
    assert pin_after == _replay_fingerprint(program)
    assert cache.stats().program_invalidations == 1


# ---------------------------------------------------------------------------
# Adversarial Fail-Closed Tests: In-place nested mutations
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "mutation_kind",
    [
        "owner_dict",
        "locations_list_append",
        "nested_model_scalar",
        "nested_model_fields_set",
        "nested_model_private",
        "frozen_package_object_setattr",
        "scalar_bool_vs_int_confusion",
        "float_negative_zero",
        "program_class_swap",
        "enum_and_path_mutation",
    ],
)
def test_deliberate_in_place_nested_mutations_are_rejected(mutation_kind: str):
    class _Color(Enum):
        RED = "red"
        BLUE = "blue"

    session = _build_measured_session()
    program = session.program
    if mutation_kind == "float_negative_zero":
        program.__dict__["float_probe"] = 0.0
    elif mutation_kind == "enum_and_path_mutation":
        program.__dict__["enum_probe"] = _Color.RED
        program.__dict__["path_probe"] = PurePosixPath("a/b")

    cache = ProgramIdentityCache()
    pin_before = cache.program_digest(program)
    assert cache.program_digest(program) == pin_before
    assert cache.stats().program_hits == 1

    if mutation_kind == "owner_dict":
        program.owner["injected.key"] = program.id
    elif mutation_kind == "locations_list_append":
        program.locations.append(program.locations[0].model_copy(deep=True))
    elif mutation_kind == "nested_model_scalar":
        loc = program.packages[0].ir.locations[0]
        loc.evidence[0].anchor = loc.evidence[0].anchor + ".tampered"
    elif mutation_kind == "nested_model_fields_set":
        program.packages[0].ir.__pydantic_fields_set__.clear()
    elif mutation_kind == "nested_model_private":
        object.__setattr__(program.packages[0].ir, "__pydantic_private__", {"tamper": 1})
    elif mutation_kind == "frozen_package_object_setattr":
        pkg = program.packages[0]
        new_bindings = pkg.bindings.model_copy(deep=True)
        new_bindings.navigation["tamper"] = "room"
        object.__setattr__(pkg, "bindings", new_bindings)
    elif mutation_kind == "scalar_bool_vs_int_confusion":
        # package_version is 1 (int); replacing with True (bool) has 1 == True in Python!
        assert program.package_version == 1
        program.package_version = True  # type: ignore[assignment]
    elif mutation_kind == "float_negative_zero":
        # -0.0 == 0.0 in Python, but repr/hex and _replay_fingerprint differ.
        program.__dict__["float_probe"] = -0.0
    elif mutation_kind == "program_class_swap":
        class _ProgramSubclass(type(program)):
            pass

        program.__class__ = _ProgramSubclass
    elif mutation_kind == "enum_and_path_mutation":
        program.__dict__["path_probe"] = PurePosixPath("a/c")

    pin_after = cache.program_digest(program)
    assert cache.stats().program_invalidations == 1
    assert pin_after != pin_before
    assert pin_after == _replay_fingerprint(program)


def test_pydantic_extra_and_nonfinite_float_mutations_raise_fail_closed():
    session = _build_measured_session()
    program = session.program
    cache = ProgramIdentityCache()
    pin_before = cache.program_digest(program)
    assert cache.program_digest(program) == pin_before

    # Injecting __pydantic_extra__ must invalidate guard and fail closed with ValueError.
    object.__setattr__(program.packages[0].ir, "__pydantic_extra__", {"sneaky": 1})
    with pytest.raises(ValueError, match="checked_revival_replay_model_storage_required"):
        cache.program_digest(program)
    assert cache.stats().program_invalidations == 1

    # Non-finite float mutation must invalidate guard and fail closed with ValueError.
    session2 = _build_measured_session()
    program2 = session2.program
    program2.__dict__["probe"] = 1.5
    pin2 = cache.program_digest(program2)
    assert cache.program_digest(program2) == pin2
    program2.__dict__["probe"] = float("nan")
    with pytest.raises(ValueError, match="finite_revival_replay_value_required"):
        cache.program_digest(program2)
    assert cache.stats().program_invalidations == 2


def test_class_getattribute_monkeypatch_invalidates_cached_guard(monkeypatch):
    session = _build_measured_session()
    program = session.program
    cache = ProgramIdentityCache()
    pin_before = cache.program_digest(program)
    assert cache.program_digest(program) == pin_before
    assert cache.stats().program_hits == 1

    loc_cls = type(program.locations[0])
    original_getattribute = loc_cls.__getattribute__

    def spy_getattribute(self, name):
        return original_getattribute(self, name)

    monkeypatch.setattr(loc_cls, "__getattribute__", spy_getattribute)
    pin_after = cache.program_digest(program)
    assert pin_after == pin_before
    assert cache.stats().program_invalidations == 1


# ---------------------------------------------------------------------------
# Adversarial Fail-Closed Tests: Replaced children & alias changes
# ---------------------------------------------------------------------------


def test_replaced_child_equal_clone_and_alias_break_are_rejected():
    session = _build_measured_session()
    program = session.program
    # Confirm real alias exists between program.locations[0] and packages[0].ir.locations[0].
    assert program.locations[0] is program.packages[0].ir.locations[0]

    cache = ProgramIdentityCache()
    pin_before = cache.program_digest(program)
    assert cache.program_digest(program) == pin_before
    assert cache.stats().program_hits == 1

    # Replace child with an EQUAL deep copy -> breaks object alias!
    clone = program.locations[0].model_copy(deep=True)
    assert clone == program.locations[0]
    assert clone is not program.locations[0]
    program.locations[0] = clone

    pin_after = cache.program_digest(program)
    assert cache.stats().program_invalidations == 1
    assert pin_after != pin_before
    assert pin_after == _replay_fingerprint(program)


def test_explicit_alias_change_between_shared_containers_is_rejected():
    session = _build_measured_session()
    program = session.program
    shared = ["marker"]
    program.__dict__["alias_a"] = shared
    program.__dict__["alias_b"] = shared

    cache = ProgramIdentityCache()
    pin_before = cache.program_digest(program)
    assert cache.program_digest(program) == pin_before

    # Replace alias_b with an equal independent list -> alias topology changed!
    program.__dict__["alias_b"] = ["marker"]
    pin_after = cache.program_digest(program)
    assert cache.stats().program_invalidations == 1
    assert pin_after != pin_before
    assert pin_after == _replay_fingerprint(program)


# ---------------------------------------------------------------------------
# Adversarial Fail-Closed Tests: Callback mutations
# ---------------------------------------------------------------------------


def test_callback_mutations_never_cache_and_always_change_digest():
    def cb_one():
        return 1

    def cb_two():
        return 2

    class _MethodOwner:
        def __init__(self, tag: str):
            self.tag = tag

        def run(self):
            return self.tag

    @dataclass
    class _CallableBox:
        value: int

        def __call__(self):
            return self.value

    # 1. Function callback attached to Program -> uncacheable, mutation immediately changes digest.
    session = _build_measured_session()
    program = session.program
    program.__dict__["hook"] = cb_one
    cache = ProgramIdentityCache()

    pin1 = cache.program_digest(program)
    assert pin1 == _replay_fingerprint(program)
    assert cache.stats().program_uncacheable == 1
    assert cache.stats().cache_entries == 0

    program.__dict__["hook"] = cb_two
    pin2 = cache.program_digest(program)
    assert pin2 != pin1
    assert pin2 == _replay_fingerprint(program)
    assert cache.stats().cache_entries == 0

    # 2. Bound method callback whose __self__ mutates in place -> uncacheable, digest changes.
    owner = _MethodOwner("initial")
    program.__dict__["hook"] = owner.run
    pin3 = cache.program_digest(program)
    owner.tag = "mutated"
    pin4 = cache.program_digest(program)
    assert pin4 != pin3
    assert pin4 == _replay_fingerprint(program)

    # 3. Callable dataclass instance -> uncacheable, digest changes on mutation.
    box = _CallableBox(10)
    program.__dict__["hook"] = box
    pin5 = cache.program_digest(program)
    box.value = 20
    pin6 = cache.program_digest(program)
    assert pin6 != pin5
    assert pin6 == _replay_fingerprint(program)
    assert cache.stats().cache_entries == 0


def test_attaching_callback_to_already_cached_program_invalidates_and_refuses_recache():
    session = _build_measured_session()
    program = session.program
    cache = ProgramIdentityCache()

    pin_clean = cache.program_digest(program)
    assert cache.program_digest(program) == pin_clean
    assert cache.stats().cache_entries == 1

    program.__dict__["injected_callback"] = lambda: "tamper"
    pin_mutated = cache.program_digest(program)
    assert pin_mutated != pin_clean
    assert cache.stats().program_invalidations == 1
    assert cache.stats().cache_entries == 0

    # Subsequent call still refuses to cache the callback-bearing Program.
    assert cache.program_digest(program) == pin_mutated
    assert cache.stats().program_uncacheable == 1
    assert cache.stats().cache_entries == 0


# ---------------------------------------------------------------------------
# Adversarial Fail-Closed Tests: Changed definitions & TOCTOU concurrent mutation
# ---------------------------------------------------------------------------


def test_changed_definition_and_toctou_mutation_during_hashing_fail_closed():
    session = _build_measured_session()
    program = session.program
    cache = ProgramIdentityCache()

    pin_before = cache.program_digest(program)
    program.entry = "room"
    pin_after = cache.program_digest(program)
    assert pin_after != pin_before
    assert cache.stats().program_invalidations == 1

    # Simulate a TOCTOU mutation occurring during compute(program):
    # the cache must detect guard.unchanged() == False after compute(),
    # refuse to store a poisoned entry, and return the fresh post-mutation digest.
    session2 = _build_measured_session()
    program2 = session2.program
    cache2 = ProgramIdentityCache()
    calls = 0

    def mutating_digest(value):
        nonlocal calls
        calls += 1
        digest = _replay_fingerprint(value)
        if calls == 1:
            value.owner["toctou.race"] = value.id
        return digest

    returned = cache2.program_digest(program2, digest_fn=mutating_digest)
    assert calls == 2
    assert returned == _replay_fingerprint(program2)
    assert cache2.stats().program_invalidations == 1
    assert cache2.stats().cache_entries == 0


# ---------------------------------------------------------------------------
# Adversarial Fail-Closed Tests: Stale receipts & invalid replay owners
# ---------------------------------------------------------------------------


def test_stale_receipts_and_invalid_replay_owners_are_rejected():
    session = _build_measured_session()
    program = session.program
    state = session._work.state
    receipt = state.native_scene_receipts["room"]
    encounter = next(row for row in program.encounters if row.id == receipt.encounter_id)

    # Baseline receipt is valid and Program digest is cached.
    validate_native_scene_receipt(
        receipt,
        program,
        state,
        location="room",
        encounter_id=receipt.encounter_id,
        geometry=encounter.geometry,
    )
    pinned_program = program_definition_digest(program)
    assert program_definition_digest(program) == pinned_program

    # 1. Stale receipt: tamper with receipt's source_sha256 -> rejected.
    stale_receipt = receipt.model_copy(update={"source_sha256": "0" * 64})
    with pytest.raises(ValueError):
        validate_native_scene_receipt(
            stale_receipt,
            program,
            state,
            location="room",
            encounter_id=receipt.encounter_id,
            geometry=encounter.geometry,
        )

    # 2. Mutating encounter definition in Program invalidates both Program digest and receipt.
    original_x = encounter.combatants[0].x
    encounter.combatants[0].x = original_x + 1
    assert program_definition_digest(program) != pinned_program
    assert program_identity_stats().program_invalidations == 1
    with pytest.raises(ValueError):
        validate_native_scene_receipt(
            receipt,
            program,
            state,
            location="room",
            encounter_id=receipt.encounter_id,
            geometry=encounter.geometry,
        )
    encounter.combatants[0].x = original_x

    # 3. Invalid replay owner: non-speculative work (work is session._work) rejected.
    with pytest.raises(ValueError, match="native_elapsed_actual_speculative_district_owner_required"):
        NativeElapsedOwner(session, session._work)

    # 4. Invalid replay owner: mismatched instance_id / revision / rng rejected.
    bad_work = deepcopy(session._work)
    bad_work.state.instance_id = "forged-owner-instance"
    with pytest.raises(ValueError, match="native_elapsed_actual_speculative_district_owner_required"):
        NativeElapsedOwner(session, bad_work)

    # 5. Live NativeElapsedOwner rejects in-place Program mutation mid-transaction
    # (both on explicit _identity() check and on native_elapsed_transaction exit).
    speculative = deepcopy(session._work)
    with pytest.raises(ValueError, match="native_elapsed_current_source_work_graph_required"):
        with native_elapsed_transaction(session, speculative) as owner:
            assert owner.program_pin == program_or_work_pin(session.program)
            session.program.owner["mid_tx_tamper"] = session.program.id
            assert program_or_work_pin(session.program) != owner.program_pin
            with pytest.raises(ValueError, match="native_elapsed_current_source_work_graph_required"):
                owner._identity()

    # 6. Program embedding a mutable Work or random.Random is never cached.
    session_work_embed = _build_measured_session()
    session_work_embed.program.__dict__["leaked_work"] = session_work_embed._work
    assert compile_program_storage_guard(session_work_embed.program) is None

    session_rng_embed = _build_measured_session()
    session_rng_embed.program.__dict__["leaked_rng"] = random.Random(99)
    assert compile_program_storage_guard(session_rng_embed.program) is None


# ---------------------------------------------------------------------------
# H2b Runtime Wiring: scene_elapsed, district_quiet_cast, revivify_delta
# ---------------------------------------------------------------------------


def test_runtime_wiring_program_pin_caches_program_and_bypasses_mutable_factory_dicts():
    from game_botanical_scene_elapsed import _program_pin

    session = _build_measured_session()
    clear_program_identity_cache()
    reset_program_identity_stats()
    program = session.program
    expected_program_pin = _replay_fingerprint(program)

    assert _program_pin(program) == expected_program_pin
    assert _program_pin(program) == expected_program_pin
    stats = program_identity_stats()
    assert stats.program_misses == 1
    assert stats.program_hits == 1
    assert stats.cache_entries == 1

    # Mutable dict factory inputs through _program_pin must still bypass cache.
    prior = session._work.state.native_scene_receipts["room"]
    inputs = dict(
        version=prior.version,
        location="room",
        encounter_id=prior.encounter_id,
        source_sha256=prior.source_sha256,
        elapsed_rounds=session._work.state.elapsed_rounds,
        origin=prior.origin,
        units=prior.units,
        dead_bodies=prior.dead_bodies,
    )
    frozen = _freeze_factory_graph(inputs)
    assert frozen.value_pin == _replay_fingerprint(inputs)
    assert _factory_graph_unchanged(frozen, inputs) is True
    assert program_identity_stats().mutable_bypasses == 2
    assert program_identity_stats().cache_entries == 1

    # Mutating a nested Program definition invalidates the cached guard inside _program_pin.
    program.owner["h2b.wired.tamper"] = program.id
    assert _program_pin(program) != expected_program_pin
    assert _program_pin(program) == _replay_fingerprint(program)
    assert program_identity_stats().program_invalidations == 1


def test_runtime_wiring_quiet_cast_and_revival_delta_use_uncached_mutable_digest():
    from adventure.district_quiet_cast import QuietCastRound
    from game_c5_revivify_inventory_delta import _baseline_value_pin, _mutable_replay_pin

    session = _build_measured_session()
    clear_program_identity_cache()
    reset_program_identity_stats()
    work = deepcopy(session._work)
    pair = (work.state, work.rng)

    expected_pair = _replay_fingerprint(pair)
    assert QuietCastRound._pin(pair) == expected_pair
    assert QuietCastRound._pin(pair) == expected_pair
    stats_after_qc = program_identity_stats()
    assert stats_after_qc.mutable_bypasses == 2
    assert stats_after_qc.cache_entries == 0

    work.state.elapsed_rounds += 1
    assert QuietCastRound._pin(pair) != expected_pair
    assert QuietCastRound._pin(pair) == _replay_fingerprint(pair)

    ack = {}
    rng_state = work.rng.getstate()
    baseline_pin = _baseline_value_pin(work.state, ack, rng_state)
    normalized = work.state.model_copy(deep=True)
    normalized.instance_id, normalized.revision = "actual_replay_owner_metadata", 0
    assert baseline_pin == _replay_fingerprint((normalized, ack, rng_state))
    assert _mutable_replay_pin(work.state) == _replay_fingerprint(work.state)
    assert program_identity_stats().mutable_bypasses == 6
    assert program_identity_stats().cache_entries == 0


def test_runtime_wiring_native_elapsed_transaction_reuses_guard_and_preserves_rng_and_digest():
    from adventure import district_services as services
    from game_botanical_quiet import quiet_geometry_owner

    session = _build_measured_session(seed=41)
    work_a = deepcopy(session._work)
    work_b = deepcopy(session._work)

    clear_program_identity_cache()
    reset_program_identity_stats()

    with native_elapsed_transaction(session, work_a) as owner:
        with quiet_geometry_owner(work_a, session.program, session=session):
            owner._identity()
            owner._identity()
            services.elapse(work_a.state, 1, work_a.rng, program=session.program, work=work_a)
            owner._identity()

    stats_a = program_identity_stats()
    assert stats_a.program_misses == 1
    assert stats_a.program_hits >= 4
    assert stats_a.program_invalidations == 0

    # Run identical transaction with a cleared cache (independent miss) and verify exact parity.
    clear_program_identity_cache()
    reset_program_identity_stats()
    with native_elapsed_transaction(session, work_b) as owner_b:
        with quiet_geometry_owner(work_b, session.program, session=session):
            owner_b._identity()
            owner_b._identity()
            services.elapse(work_b.state, 1, work_b.rng, program=session.program, work=work_b)
            owner_b._identity()

    assert _replay_fingerprint(work_a.state) == _replay_fingerprint(work_b.state)
    assert work_a.rng.getstate() == work_b.rng.getstate()


# ---------------------------------------------------------------------------
# Fail-Closed Regression Tests: Vectorized Graph Guard & Measured Caches
# ---------------------------------------------------------------------------


def test_graph_storage_guard_and_vectorized_program_guard_fail_closed_on_mutations():
    from adventure.program_identity import compile_graph_storage_guard
    from models import Vec3

    session = _build_measured_session(seed=73)
    program = session.program
    state = session._work.state
    unit = next(iter(state.party.units.values()))
    registry = {"k": [1, 2], "flag": True}
    root = (state, tuple(state.party.units.values()), registry, program)

    guard = compile_graph_storage_guard(root, max_node_limit=100_000, reuse_program_guard=True)
    assert guard is not None
    assert guard.unchanged() is True

    # 1. Nested Unit field mutation fails closed.
    old_hp = unit.hp
    unit.hp = max(0, old_hp - 1) if old_hp > 0 else 1
    assert guard.unchanged() is False
    unit.hp = old_hp
    assert guard.unchanged() is True

    # 2. Replaced child model with equal value fails closed (identity-sensitive).
    old_pos = unit.position
    unit.position = Vec3(x=old_pos.x, y=old_pos.y, z=old_pos.z)
    assert guard.unchanged() is False
    unit.position = old_pos
    assert guard.unchanged() is True

    # 3. Mutable dict/list mutation fails closed.
    registry["k"].append(3)
    assert guard.unchanged() is False
    registry["k"].pop()
    assert guard.unchanged() is True

    # 4. Nested Program encounter mutation fails closed through reused ProgramStorageGuard.
    enc = next(row for row in program.encounters if row.combatants)
    old_x = enc.combatants[0].x
    enc.combatants[0].x = old_x + 1
    assert guard.unchanged() is False
    enc.combatants[0].x = old_x
    assert guard.unchanged() is True

    # 5. Signed-zero float swap (+0.0 -> -0.0) fails closed.
    float_box = [0.0]
    fguard = compile_graph_storage_guard((float_box,), node_limit=100, max_node_limit=100)
    assert fguard is not None and fguard.unchanged() is True
    float_box[0] = -0.0
    assert fguard.unchanged() is False

    # 6. Callable/callback and tight node limit both refuse to compile (return None).
    assert compile_graph_storage_guard(({"cb": lambda: 1},), node_limit=1000, max_node_limit=1000) is None
    assert compile_graph_storage_guard(root, node_limit=5, max_node_limit=5) is None


def test_botanical_source_geometry_and_placement_caches_fail_closed_on_mutations():
    from adventure.botanical_navigation import _arena_geometry_equal, _validated_arena_geometry
    from adventure.botanical_scene_positions import _source, source_fingerprints
    from game_botanical_object_support import placement_fingerprint
    from game_authored_object_measured import MeasuredObjectPlacement

    session = _build_measured_session(seed=79)
    program = session.program
    receipt = session._work.state.native_scene_receipts["room"]
    encounter = next(row for row in program.encounters if row.id == receipt.encounter_id)
    geom_copy = encounter.geometry.model_copy(deep=True)

    # 1. _arena_geometry_equal & _validated_arena_geometry handle separate equal copies and detect mutations.
    assert geom_copy is not encounter.geometry
    assert _arena_geometry_equal(encounter.geometry, geom_copy) is True
    v1 = _validated_arena_geometry(geom_copy)
    v2 = _validated_arena_geometry(geom_copy)
    assert v1 == v2

    s0 = geom_copy.surfaces[0]
    old_h = s0.height_feet
    invalid_h = 5
    s0.height_feet = invalid_h
    assert _arena_geometry_equal(encounter.geometry, geom_copy) is False
    with pytest.raises(Exception):
        _validated_arena_geometry(geom_copy)
    valid_alt_h = 10 if old_h == 0 else 0
    s0.height_feet = valid_alt_h
    assert _arena_geometry_equal(encounter.geometry, geom_copy) is False
    validated_surfaces = _validated_arena_geometry(geom_copy)[0]
    assert (s0.x, s0.y, valid_alt_h) in validated_surfaces
    s0.height_feet = old_h
    assert _arena_geometry_equal(encounter.geometry, geom_copy) is True

    # 2. _source / source_fingerprints cache hits cleanly and invalidates on nested mutation or extra storage.
    state = session._work.state
    fp1 = source_fingerprints(
        program, state, location="room", encounter_id=receipt.encounter_id, geometry=geom_copy
    )
    fp2 = source_fingerprints(
        program, state, location="room", encounter_id=receipt.encounter_id, geometry=geom_copy
    )
    assert fp1 == fp2
    assert _source(program, state, "room", receipt.encounter_id, geom_copy)[0] is encounter

    old_ceil = encounter.geometry.ceiling_feet
    encounter.geometry.ceiling_feet = (old_ceil or 20) + 10
    with pytest.raises(ValueError):
        source_fingerprints(
            program, state, location="room", encounter_id=receipt.encounter_id, geometry=geom_copy
        )
    encounter.geometry.ceiling_feet = old_ceil
    assert source_fingerprints(
        program, state, location="room", encounter_id=receipt.encounter_id, geometry=geom_copy
    ) == fp1

    pkg = next(row for row in program.packages if row.id == program.owner[receipt.encounter_id])
    object.__setattr__(pkg.ir, "__pydantic_extra__", {"tamper": 1})
    try:
        with pytest.raises(ValueError):
            source_fingerprints(
                program, state, location="room", encounter_id=receipt.encounter_id, geometry=geom_copy
            )
    finally:
        object.__setattr__(pkg.ir, "__pydantic_extra__", None)
    assert source_fingerprints(
        program, state, location="room", encounter_id=receipt.encounter_id, geometry=geom_copy
    ) == fp1

    # 3. placement_fingerprint cache detects in-place mutation immediately.
    placement = MeasuredObjectPlacement(
        object_id="object.cabinet",
        location_id="room",
        encounter_id=receipt.encounter_id,
        position=(5, 10),
        footprint_w=1,
        footprint_h=1,
        support_feet=0,
        foot_feet=0,
        body_feet=5,
        solid=True,
        cover_degree="half",
        target_sample_offset_feet=5,
    )
    d1 = placement_fingerprint(placement)
    assert placement_fingerprint(placement) == d1
    object.__setattr__(placement, "body_feet", 10)
    d2 = placement_fingerprint(placement)
    assert d2 != d1
    object.__setattr__(placement, "body_feet", 5)
    assert placement_fingerprint(placement) == d1
