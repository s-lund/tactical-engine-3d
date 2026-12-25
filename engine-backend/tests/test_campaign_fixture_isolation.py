"""R6 Task T4: fixture isolation, zero state leakage, and helper compatibility proofs.

Verifies that worker-scoped immutable storage seeds in ``campaign_test_data``
never leak mutations across sequential, reversed, or concurrent test cases,
never collapse all five imported candidate runs into one cache, and preserve
every exported helper signature in ``test_campaign_store`` and
``test_campaign_api`` while eliminating redundant ``GET /campaigns/active`` reads.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
import hashlib
import inspect
import random
from threading import Barrier
from uuid import UUID, uuid4

import pytest

from adventure.campaign_store import CampaignConflict, CampaignStore
from campaign_packages import package as opening_package
from campaign_test_data import (
    OpeningStorageSeed,
    fresh_random_state,
    fresh_rng,
    opening_campaign_record,
    opening_snapshot,
    opening_state,
    opening_storage_seed,
)
from storage_records import RecordUnavailable
import test_campaign_api as api_helpers
import test_campaign_store as store_helpers
from test_district import opening


def _normalize_record_for_equality(rec):
    """Strip per-case random identity fields so structural payloads can be compared."""
    data = rec.model_dump(mode="json")
    data["id"] = "<id>"
    data["party_id"] = "<party_id>"
    data["snapshot"]["state"]["instance_id"] = "<id>"
    return data


def test_opening_storage_seed_is_immutable_and_cached_once_per_worker():
    opening_storage_seed.cache_clear()
    first = opening_storage_seed()
    second = opening_storage_seed(run=1)
    third = opening_storage_seed(run=1, seed=10)
    info = opening_storage_seed.cache_info()

    assert isinstance(first, OpeningStorageSeed)
    assert first is second is third
    assert info.maxsize == 1
    assert info.currsize == 1
    assert info.misses == 1
    assert info.hits == 2

    # Seed holds only immutable primitives and refuses attribute mutation.
    assert isinstance(first.state_json, str)
    assert isinstance(first.rng_words, tuple)
    assert first.state_sha256 == hashlib.sha256(first.state_json.encode("utf-8")).hexdigest()
    with pytest.raises(FrozenInstanceError):
        first.revision = 99  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        first.state_json = "{}"  # type: ignore[misc]

    # Materialized state and deterministic RNG match a fresh direct opening() call.
    direct = opening(run=1, seed=10)
    materialized = opening_state(instance_id=direct.state.instance_id)
    assert materialized == direct.state
    deterministic_rec = opening_campaign_record(rng_seed=10)
    assert deterministic_rec.snapshot.rng.as_tuple() == direct.rng_state()


def test_heavy_mutations_never_leak_across_factory_calls():
    baseline = opening_campaign_record(rng_seed=10)
    seed_sha_before = opening_storage_seed().state_sha256

    mutated = opening_campaign_record(rng_seed=10)
    mutated.id = str(uuid4())
    mutated.party_id = str(uuid4())
    mutated.campaign_id = "tampered-campaign"
    mutated.revision = 999
    mutated.packages.clear()
    mutated.migrations.append("tampered-migration")

    st = mutated.snapshot.state
    st.instance_id = "tampered-instance"
    st.location = "loc.tampered"
    st.revision = 777
    st.elapsed_rounds = 123456
    st.party.currency_gp = 999999
    st.party.xp_remainder = 3

    first_hero_id = next(iter(st.party.records))
    first_record = st.party.records[first_hero_id]
    first_record.name = "Corrupted Hero"
    first_record.hp = 0
    first_record.xp = 999999
    first_record.gold_gp = 999999
    first_record.carried.clear()

    first_unit = st.party.units[first_hero_id]
    first_unit.hp = 0
    first_unit.dead = True
    first_unit.spell_slots_1 = 0
    first_unit.feature_uses["tampered_feature"] = 42

    st.party.records.clear()
    st.party.units.clear()
    for flag_key in list(st.flags):
        st.flags[flag_key] = not st.flags[flag_key]
    st.flags["tampered.flag"] = True
    st.quests.clear()
    st.facts.add("tampered.fact")
    st.campaign_facts.add("tampered.campaign_fact")
    st.used_actions.add("tampered.action")
    st.known_locations.clear()
    st.visited_locations.clear()
    st.sources.clear()
    st.caches.clear()
    st.encounters.clear()
    st.actor_outcomes.clear()
    st.claimed_rewards["tampered.reward"] = "v1"
    st.salvage["tampered.encounter"] = {"torch": 5}
    st.short_rest_heroes.append(first_hero_id)
    st.messages.clear()
    st.k1_factions.standings["tampered.faction"] = 99
    st.k3_travel.signals["tampered.signal"] = "lit"

    mutated.snapshot.rng.words[0] ^= 0xFFFFFFFF
    mutated.snapshot.rng.words[1] = 0
    mutated.snapshot.rng.gaussian = 3.14159

    # Also mutate an independent opening_state() and opening_snapshot() copy.
    extra_state = opening_state()
    extra_state.flags["extra.flag"] = True
    extra_snap = opening_snapshot(rng_seed=10)
    extra_snap.rng.words[2] ^= 0xAAAAAAAA

    fresh = opening_campaign_record(rng_seed=10)
    assert opening_storage_seed().state_sha256 == seed_sha_before
    assert fresh.id != baseline.id
    assert fresh.party_id != baseline.party_id
    assert fresh.snapshot.state.instance_id == fresh.id
    assert _normalize_record_for_equality(fresh) == _normalize_record_for_equality(baseline)

    # Confirm zero mutable object aliasing across calls.
    assert fresh is not baseline
    assert fresh.packages is not baseline.packages
    assert fresh.snapshot is not baseline.snapshot
    assert fresh.snapshot.state is not baseline.snapshot.state
    assert fresh.snapshot.state.party is not baseline.snapshot.state.party
    assert fresh.snapshot.state.party.records is not baseline.snapshot.state.party.records
    assert fresh.snapshot.state.party.units is not baseline.snapshot.state.party.units
    assert fresh.snapshot.state.flags is not baseline.snapshot.state.flags
    assert fresh.snapshot.rng is not baseline.snapshot.rng
    assert fresh.snapshot.rng.words is not baseline.snapshot.rng.words
    for uid in baseline.snapshot.state.party.records:
        assert fresh.snapshot.state.party.records[uid] is not baseline.snapshot.state.party.records[uid]
        assert fresh.snapshot.state.party.units[uid] is not baseline.snapshot.state.party.units[uid]


def test_fresh_identities_and_independent_rng_per_call():
    records = [opening_campaign_record() for _ in range(12)] + [store_helpers.record() for _ in range(12)]
    ids = [rec.id for rec in records]
    party_ids = [rec.party_id for rec in records]
    rng_words = [tuple(rec.snapshot.rng.words) for rec in records]

    assert len(set(ids)) == 24
    assert len(set(party_ids)) == 24
    assert set(ids).isdisjoint(party_ids)
    assert len(set(rng_words)) == 24

    for rec in records:
        assert str(UUID(rec.id)) == rec.id
        assert str(UUID(rec.party_id)) == rec.party_id
        assert rec.snapshot.state.instance_id == rec.id

    # Advancing one restored RNG never affects another record or RNG instance.
    rng_a = random.Random()
    rng_b = random.Random()
    rng_a.setstate(records[0].snapshot.rng.as_tuple())
    rng_b.setstate(records[1].snapshot.rng.as_tuple())
    before_words = list(records[0].snapshot.rng.words)
    draws_a = [rng_a.randint(1, 20) for _ in range(10)]
    draws_b = [rng_b.randint(1, 20) for _ in range(10)]
    assert records[0].snapshot.rng.words == before_words
    assert draws_a != draws_b

    r1, r2 = fresh_rng(42), fresh_rng(42)
    assert r1 is not r2
    assert [r1.random() for _ in range(5)] == [r2.random() for _ in range(5)]
    s1, s2 = fresh_random_state(42), fresh_random_state(42)
    assert s1 == s2 and s1.words is not s2.words


def test_concurrent_threads_receive_disjoint_identities_and_independent_copies():
    baseline = _normalize_record_for_equality(opening_campaign_record(rng_seed=10))
    workers = 8
    per_worker = 5
    barrier = Barrier(workers)

    def produce(_index: int):
        barrier.wait(timeout=5)
        produced = []
        for _ in range(per_worker):
            rec = opening_campaign_record()
            snap_id = rec.id
            snap_party_id = rec.party_id
            snap_instance_id = rec.snapshot.state.instance_id
            snap_rng = tuple(rec.snapshot.rng.words)
            snap_heroes = set(rec.snapshot.state.party.records)
            # Mutate aggressively immediately to surface any hidden sharing.
            rec.snapshot.state.party.records.clear()
            rec.snapshot.state.flags["thread.mutated"] = True
            rec.snapshot.rng.words[0] = 0
            produced.append((snap_id, snap_party_id, snap_instance_id, snap_rng, snap_heroes))
        return produced

    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = [item for batch in pool.map(produce, range(workers)) for item in batch]

    total = workers * per_worker
    ids = [row[0] for row in rows]
    party_ids = [row[1] for row in rows]
    rngs = [row[3] for row in rows]
    assert len(set(ids)) == total
    assert len(set(party_ids)) == total
    assert set(ids).isdisjoint(party_ids)
    assert len(set(rngs)) == total
    for snap_id, _, snap_instance_id, _, snap_heroes in rows:
        assert snap_id == snap_instance_id
        assert len(snap_heroes) == 4

    after = _normalize_record_for_equality(opening_campaign_record(rng_seed=10))
    assert after == baseline


def test_distinct_opening_runs_are_never_collapsed_into_one_cache():
    try:
        opening_storage_seed.cache_clear()
        seed_run1 = opening_storage_seed(run=1, seed=10)
        assert seed_run1.run == 1
        assert opening_storage_seed.cache_info().currsize == 1

        seed_run2 = opening_storage_seed(run=2, seed=10)
        assert seed_run2.run == 2
        assert seed_run2 is not seed_run1
        # maxsize=1 ensures runs 1..5 are never held together as one bundled cache.
        info = opening_storage_seed.cache_info()
        assert info.maxsize == 1
        assert info.currsize == 1
    finally:
        # Leave worker cache warm on default run=1.
        opening_storage_seed(run=1, seed=10)


def test_store_operations_identical_in_forward_and_reversed_order(tmp_path):
    def run_sequence(root, *, reverse: bool):
        outcomes = {}

        def case_round_trip():
            store = CampaignStore(root / "round_trip")
            val = store_helpers.record()
            store.create(val)
            got = store.get(val.id)
            got.snapshot.state.party.records.clear()
            return store.get(val.id) == val

        def case_cas_conflict():
            first = CampaignStore(root / "cas")
            second = CampaignStore(root / "cas")
            val = store_helpers.record()
            first.create(val)
            stale = second.get(val.id)
            updated = store_helpers.advanced(first.get(val.id))
            first.put(updated, expected_revision=val.revision)
            try:
                second.put(store_helpers.advanced(stale), expected_revision=stale.revision)
            except CampaignConflict:
                return second.get(val.id).revision == val.revision + 1
            return False

        def case_write_rollback():
            store = CampaignStore(root / "rollback")
            val = store_helpers.record()
            store.create(val)
            original = store._write

            def fail(connection, changed, expected_revision):
                original(connection, changed, expected_revision)
                raise OSError("injected failure")

            store._write = fail
            try:
                store.put(store_helpers.advanced(val), expected_revision=val.revision)
            except OSError:
                pass
            return CampaignStore(root / "rollback").get(val.id) == val

        def case_damaged_preserved():
            store = CampaignStore(root / "damaged")
            good, bad = store_helpers.record(), store_helpers.record()
            store.create(good)
            store.create(bad)
            store_helpers.replace_payload(store, bad.id, "{broken")
            entries = {entry.id: entry for entry in store.list_entries()}
            try:
                store.get(bad.id)
                bad_refused = False
            except RecordUnavailable:
                bad_refused = True
            return (
                bad_refused
                and entries[good.id].record == good
                and entries[bad.id].record is None
                and store_helpers.payload(store, bad.id) == "{broken"
            )

        cases = [
            ("round_trip", case_round_trip),
            ("cas_conflict", case_cas_conflict),
            ("write_rollback", case_write_rollback),
            ("damaged_preserved", case_damaged_preserved),
        ]
        if reverse:
            cases = list(reversed(cases))
        for name, fn in cases:
            outcomes[name] = fn()
        return outcomes

    forward = run_sequence(tmp_path / "forward", reverse=False)
    reversed_run = run_sequence(tmp_path / "reversed", reverse=True)
    assert forward == reversed_run == {
        "round_trip": True,
        "cas_conflict": True,
        "write_rollback": True,
        "damaged_preserved": True,
    }


def test_exported_helper_signatures_preserved():
    # Signatures imported by other test modules (test_bm26a_persistence,
    # test_campaign_manual_saves, test_campaign_replay_compat, test_bm28_*, etc.).
    assert list(inspect.signature(store_helpers.record).parameters) == []
    assert list(inspect.signature(store_helpers.advanced).parameters) == ["value"]
    assert list(inspect.signature(store_helpers.payload).parameters) == ["store", "record_id"]
    assert list(inspect.signature(store_helpers.replace_payload).parameters) == ["store", "record_id", "contents"]

    assert list(inspect.signature(api_helpers.party).parameters) == ["tab"]
    assert list(inspect.signature(api_helpers.start).parameters) == ["tab", "saved"]
    assert inspect.signature(api_helpers.start).parameters["saved"].default is None
    assert list(inspect.signature(api_helpers.current).parameters) == ["tab"]

    intent_sig = inspect.signature(api_helpers.intent).parameters
    assert list(intent_sig) == ["tab", "body", "status", "view"]
    assert intent_sig["status"].default == 200
    assert intent_sig["view"].default is None

    travel_sig = inspect.signature(api_helpers.travel).parameters
    assert list(travel_sig) == ["tab", "destination", "view"]
    assert travel_sig["view"].default is None

    execute_sig = inspect.signature(api_helpers.execute).parameters
    assert list(execute_sig) == ["tab", "label", "view", "kwargs"]
    assert execute_sig["view"].default is None
    assert execute_sig["kwargs"].kind == inspect.Parameter.VAR_KEYWORD

    accept_sig = inspect.signature(api_helpers.accept).parameters
    assert list(accept_sig) == ["tab", "view"]
    assert accept_sig["view"].default is None

    combat_sig = inspect.signature(api_helpers.combat_action).parameters
    assert list(combat_sig) == ["tab", "action", "view"]
    assert combat_sig["view"].default is None

    ready_sig = inspect.signature(api_helpers.ready_turn).parameters
    assert list(ready_sig) == ["tab", "view"]
    assert ready_sig["view"].default is None


def test_campaign_api_helpers_skip_redundant_gets_when_view_threaded():
    ir = opening_package()[0]
    routes_by_id = {r.id: r for r in ir.routes}

    class _FakeResponse:
        def __init__(self, payload, *, status_code=200, state_rev="1"):
            self._payload = payload
            self.status_code = status_code
            self.headers = {"x-state-revision": state_rev}
            self.text = str(payload)

        def json(self):
            return self._payload

    class _FakeTab:
        def __init__(self, initial_view, combat_steps=None, *, intent_status=200):
            self.session_id = str(uuid4())
            self.revision = "1"
            self.state = initial_view
            self.combat_steps = list(combat_steps or [])
            self.intent_status = intent_status
            self.get_calls = 0
            self.post_calls: list[tuple[str, dict]] = []
            outer = self

            class _FakeClient:
                def get(self, path, headers=None):
                    assert path == "/campaigns/active"
                    assert headers == {"X-Game-Session": outer.session_id}
                    outer.get_calls += 1
                    return _FakeResponse(outer.state, state_rev=outer.revision)

            self.client = _FakeClient()

        def post(self, path, body=None):
            self.post_calls.append((path, body))
            self.revision = str(int(self.revision) + 1)
            if path.endswith("/intent"):
                if self.intent_status != 200:
                    return _FakeResponse({"detail": "rejected"}, status_code=self.intent_status, state_rev=self.revision)
                assert body["revision"] == self.state["revision"]
                intent_body = body["intent"]
                location = self.state["view"]["location"]
                if intent_body["type"] == "travel":
                    route = routes_by_id[intent_body["route"]]
                    location = route.end if route.start == location else route.start
                self.state = _make_explore_view(self.state["id"], self.state["revision"] + 1, location)
                return _FakeResponse(self.state, state_rev=self.revision)
            if path.endswith("/combat"):
                assert body["revision"] == self.state["revision"]
                next_combat = self.combat_steps.pop(0)
                self.state = {**self.state, "revision": self.state["revision"] + 1, "combat": next_combat}
                return _FakeResponse(self.state, state_rev=self.revision)
            raise AssertionError(f"Unexpected POST path: {path}")

    def _make_explore_view(cid, rev, location):
        exits = []
        for r in ir.routes:
            if r.start == location:
                exits.append({"id": r.id, "destination": r.end})
            elif r.end == location:
                exits.append({"id": r.id, "destination": r.start})
        return {"id": cid, "revision": rev, "view": {"location": location, "exits": exits}, "combat": None}

    # 1. travel & execute without view= do 1 GET (not 2); with view= do 0 GETs.
    cid = str(uuid4())
    tab_default = _FakeTab(_make_explore_view(cid, 0, "loc.bm.harbor"))
    after_travel = api_helpers.travel(tab_default, "temple")
    assert tab_default.get_calls == 1 and len(tab_default.post_calls) == 1
    assert after_travel["view"]["location"] == "loc.bm.temple"
    after_exec = api_helpers.execute(tab_default, "accept", confirmed=True, hero="hero-0")
    assert tab_default.get_calls == 2 and len(tab_default.post_calls) == 2
    assert tab_default.post_calls[1][1]["intent"]["confirmed"] is True
    assert tab_default.post_calls[1][1]["intent"]["hero"] == "hero-0"

    tab_threaded = _FakeTab(_make_explore_view(cid, 0, "loc.bm.harbor"))
    view = tab_threaded.state
    view = api_helpers.travel(tab_threaded, "temple", view=view)
    view = api_helpers.execute(tab_threaded, "accept", view=view)
    assert tab_threaded.get_calls == 0 and len(tab_threaded.post_calls) == 2

    # 2. accept(tab) does 1 GET (down from 10); accept(tab, view=view) does 0 GETs.
    tab_accept_default = _FakeTab(_make_explore_view(cid, 0, "loc.bm.harbor"))
    landed = api_helpers.accept(tab_accept_default)
    assert tab_accept_default.get_calls == 1 and len(tab_accept_default.post_calls) == 5
    assert landed["view"]["location"] == "loc.bm.landing"

    tab_accept_threaded = _FakeTab(_make_explore_view(cid, 0, "loc.bm.harbor"))
    landed_threaded = api_helpers.accept(tab_accept_threaded, view=tab_accept_threaded.state)
    assert tab_accept_threaded.get_calls == 0 and len(tab_accept_threaded.post_calls) == 5
    assert landed_threaded["view"]["location"] == "loc.bm.landing"

    # 3. intent(..., status=400, view=view) checks status with 0 GETs.
    tab_reject = _FakeTab(_make_explore_view(cid, 0, "loc.bm.harbor"), intent_status=400)
    rejected = api_helpers.intent(tab_reject, {"type": "travel", "route": "route.bm.charter"}, status=400, view=tab_reject.state)
    assert rejected == {"detail": "rejected"}
    assert tab_reject.get_calls == 0 and len(tab_reject.post_calls) == 1

    # 4. ready_turn across 4 steps uses 1 GET without view (down from 9) and 0 GETs with view.
    combat_initial = {
        "deployment_pending": True, "playback": None, "playback_epoch": "ep-1",
        "pending_decision": None, "initiative_ties": [],
    }
    combat_sequence = [
        {"deployment_pending": False, "playback": None, "playback_epoch": "ep-1",
         "pending_decision": None, "initiative_ties": [["hero-0", "goblin-0"]]},
        {"deployment_pending": False, "playback": None, "playback_epoch": "ep-1",
         "pending_decision": {"id": "dec-1"}, "initiative_ties": []},
        {"deployment_pending": False, "playback": {"id": 7, "kind": "move"}, "playback_epoch": "ep-2",
         "pending_decision": None, "initiative_ties": []},
        {"deployment_pending": False, "playback": None, "playback_epoch": "ep-2",
         "pending_decision": None, "initiative_ties": [], "active_unit_id": "hero-0"},
    ]
    combat_view = {"id": cid, "revision": 5, "view": {"location": "loc.bm.landing", "exits": []}, "combat": combat_initial}

    tab_ready_default = _FakeTab(combat_view, combat_steps=combat_sequence)
    final_combat = api_helpers.ready_turn(tab_ready_default)
    assert final_combat["active_unit_id"] == "hero-0"
    assert tab_ready_default.get_calls == 1 and len(tab_ready_default.post_calls) == 4
    assert [body["action"]["type"] for _, body in tab_ready_default.post_calls] == [
        "confirm_deployment", "initiative_order", "decide", "settle_move",
    ]
    settle_body = tab_ready_default.post_calls[3][1]
    assert settle_body["playback_id"] == 7 and settle_body["playback_epoch"] == "ep-2"
    assert "playback_id" not in tab_ready_default.post_calls[0][1]

    tab_ready_threaded = _FakeTab(combat_view, combat_steps=combat_sequence)
    final_combat_threaded = api_helpers.ready_turn(tab_ready_threaded, view=tab_ready_threaded.state)
    assert final_combat_threaded["active_unit_id"] == "hero-0"
    assert tab_ready_threaded.get_calls == 0 and len(tab_ready_threaded.post_calls) == 4
