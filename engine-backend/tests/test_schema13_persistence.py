"""Schema-13 migration, integrated K1/K3 district hooks, Troll demo & live Borders API tests."""
from __future__ import annotations

from copy import deepcopy
import json

import pytest
from fastapi.testclient import TestClient

from adventure.campaign_state import (
    CURRENT_SCHEMA,
    RECORD_V12_TO_V13,
    RECORD_V13_TO_V14,
    RECORD_V14_TO_V15,
    SCHEMA13_STATE_DEFAULTS,
    CampaignRecord,
)
from adventure.campaign_store import CampaignStore
from adventure.k1_factions import (
    BLACKMARSH_FACTIONS,
    FactionLedgerState,
    initialize_faction_ledger,
)
from adventure.k3_travel import (
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_SIGNALS,
    ROUNDS_PER_DAY,
    TravelApproachContext,
    TravelLedgerState,
    activate_clock,
    initialize_travel_ledger,
    light_signal_beacon,
)
from campaign_manual_saves import _legacy_shape
from game import GameSession
from main import app
from storage_records import RecordUnavailable
from test_bm26a_persistence import complete_record
from test_campaign_store import replace_payload


def test_schema_12_to_13_migration_strict_validation_and_manual_digest_shape(tmp_path):
    from models import SCHEMA14_UNIT_DEFAULTS, SCHEMA15_ITEM_STACK_DEFAULTS
    current = complete_record()
    assert current.schema_version == CURRENT_SCHEMA == 15
    assert current.snapshot.state.k1_factions == FactionLedgerState()
    assert current.snapshot.state.k3_travel == TravelLedgerState()

    # Build a faithful Schema-12 payload by popping Schema-13..15 additions from both snapshots.
    v12 = current.model_dump(mode="json")
    v12["schema_version"] = 12
    for ckpt in ("snapshot", "precombat"):
        for field in SCHEMA13_STATE_DEFAULTS:
            assert v12[ckpt]["state"].pop(field) == SCHEMA13_STATE_DEFAULTS[field]
        v12[ckpt]["state"].pop("merchants", None)
        v12[ckpt]["state"].pop("next_acquired_seq", None)
        for unit_row in v12[ckpt]["state"]["party"]["units"].values():
            for field in SCHEMA14_UNIT_DEFAULTS:
                unit_row.pop(field, None)
        for rec in v12[ckpt]["state"]["party"]["records"].values():
            for stack in rec.get("carried", ()):
                for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                    stack.pop(field, None)

    migrated = CampaignRecord.model_validate(v12)
    assert migrated.schema_version == 15
    assert migrated.migrations[-3:] == [RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15]
    assert migrated.snapshot.state.k1_factions == FactionLedgerState()
    assert migrated.snapshot.state.k3_travel == TravelLedgerState()
    assert migrated.precombat is not None
    assert migrated.precombat.state.k1_factions == FactionLedgerState()

    # Premature Schema-13 field inside a v12 header is rejected as damage.
    corrupt_v12 = deepcopy(v12)
    corrupt_v12["snapshot"]["state"]["k1_factions"] = SCHEMA13_STATE_DEFAULTS["k1_factions"]
    with pytest.raises(ValueError, match="invalid_v12_campaign_state"):
        CampaignRecord.model_validate(corrupt_v12)

    # Missing Schema-13 field in a stored v13 record fails closed without repair.
    store = CampaignStore(tmp_path)
    store.create(current)
    truncated = current.model_dump(mode="json")
    del truncated["snapshot"]["state"]["k3_travel"]
    replace_payload(store, current.id, json.dumps(truncated))
    with pytest.raises(RecordUnavailable):
        store.get(current.id)

    # Legacy Schema-12 digest shape strips default empty K1/K3 ledgers, keeps populated ones.
    py_state = current.snapshot.state.model_dump(mode="python")
    stripped = _legacy_shape(deepcopy(py_state), 12)
    assert "k1_factions" not in stripped and "k3_travel" not in stripped
    populated = deepcopy(py_state)
    populated["k1_factions"] = initialize_faction_ledger(BLACKMARSH_FACTIONS).model_dump(mode="python")
    kept = _legacy_shape(populated, 12)
    assert "k1_factions" in kept


def test_district_services_elapse_ticks_active_k3_clocks_and_preserves_dormant_clocks(tmp_path):
    from adventure import district_services as services
    from test_district import opening

    session = opening()
    state = session._work.state
    state.k3_travel = initialize_travel_ledger(
        clocks=BLACKMARSH_BORDERS_CLOCKS,
        signals=BLACKMARSH_BORDERS_SIGNALS,
    )
    # Dormant clocks must NOT advance on world elapse (Grill Q2).
    services.elapse(state, 100, session._work.rng, program=session.program, work=session._work)
    assert state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "dormant"
    assert state.k3_travel.clocks["clock.bm.0107.sigrun_march"].elapsed_rounds == 0

    # Activate clock + light signal beacon -> world elapse advances both atomically!
    activate_clock(state.k3_travel, "clock.bm.0107.sigrun_march", current_round=state.elapsed_rounds)
    light_signal_beacon(state.k3_travel, "signal.bm.0912.south_tower", current_round=state.elapsed_rounds)
    services.elapse(state, 30, session._work.rng, program=session.program, work=session._work)
    assert state.k3_travel.clocks["clock.bm.0107.sigrun_march"].elapsed_rounds == 30
    assert state.k3_travel.signals["signal.bm.0912.south_tower"].status == "relayed"


def test_district_w4_create_food_and_water_registers_k3_supplies(tmp_path):
    from test_district_w4_utility import _make_session

    session, store = _make_session(tmp_path)
    state = session._work.state
    cleric_id = next(uid for uid, u in state.party.units.items() if u.class_kit == "cleric")
    cleric = state.party.units[cleric_id]
    record = state.party.records[cleric_id]
    cleric.class_level = 5
    record.class_level = 5
    cleric.spell_slots_3 = cleric.spell_slots_3_max = 2
    if "create_food_and_water" not in cleric.granted_abilities:
        cleric.granted_abilities.append("create_food_and_water")
    if record.spell_selection and "create_food_and_water" not in record.spell_selection.prepared:
        record.spell_selection = record.spell_selection.model_copy(
            update={"prepared": [*record.spell_selection.prepared, "create_food_and_water"]}
        )

    session.cast_utility(
        cleric_id,
        "create_food_and_water",
        mode="slot",
        expected_revision=session.state.revision,
    )
    assert session.state.party.units[cleric_id].spell_slots_3 == 1
    assert session.state.k3_travel.supplies.conjured_food_until_round == session.state.elapsed_rounds + ROUNDS_PER_DAY
    assert session.state.k3_travel.supplies.conjured_water_until_round == session.state.elapsed_rounds + ROUNDS_PER_DAY
    # Persisted to SQLite CampaignStore under Schema 13!
    reloaded = store.get(session.instance_id)
    assert reloaded.schema_version == 15
    assert reloaded.snapshot.state.k3_travel.supplies.conjured_food_until_round == session.state.elapsed_rounds + ROUNDS_PER_DAY


def test_district_combat_applies_k3_pending_approach_and_alarm_prevents_surprise():
    from adventure.district_combat import build_arena
    from test_district import opening

    session = opening()
    state = session._work.state
    enc = session.program.encounters[0]
    state.location = enc.location
    state.mode = "combat"
    state.active_encounter = enc.id
    state.k3_travel.pending_approach = TravelApproachContext(
        route_id="camp:test",
        encounter_id=enc.id,
        approach_direction="N",
        party_surprised=True,
        enemy_surprised=False,
        scouting_outcome="ambushed",
        distance_note="Night ambush on camp.",
        prep_window_available=False,
    )
    # Place active Alarm at this location -> must clear party_surprised!
    first_hero = next(iter(state.party.units.values()))
    first_hero.spell_modifiers["district_alarm"] = {
        "location": enc.location,
        "mode": "mental",
        "expires_round": state.elapsed_rounds + 4800,
    }

    game = build_arena(session.program, state, session._work.rng, lambda tid: session.texts[tid].text, work=session._work)
    assert state.k3_travel.pending_approach is None
    assert not (game.surprised_unit_ids & set(state.party.units))


def test_place_troll_demo_spawns_large_2x2_srd52_troll_and_live_borders_http_roundtrip():
    game = GameSession()
    game.place_troll_demo()
    troll = game.units.get("troll-1")
    assert troll is not None
    assert troll.kind == "troll"
    assert troll.size == "large"
    assert troll.hp == 94 and troll.armor_class == 15

    # Live FastAPI TestClient across POST /game/init?troll_demo=true + /borders/slice1 -> /borders/slice2 handoff.
    with TestClient(app) as client:
        r_check = client.post("/game/init?troll_demo=true")
        assert r_check.status_code == 200, r_check.text
        units = r_check.json()["units"]
        assert any(u["kind"] == "troll" and u["size"] == "large" for u in units)

        r1 = client.post("/borders/slice1/start", json={"party_gp": 100, "seed": 7})
        assert r1.status_code == 200, r1.text
        assert r1.json()["location"] == "loc.bm.harbor"

        r_travel = client.post(
            "/borders/slice1/action",
            json={"method": "travel_regional", "params": {"leg_id": "leg.bm.0913_to_0912"}},
        )
        assert r_travel.status_code == 200, r_travel.text
        assert r_travel.json()["session"]["location"] == "loc.bmb1.fishing_dock"
        snap1 = r_travel.json()["session"]["snapshot_json"]

        r2 = client.post("/borders/slice2/start", json={"from_slice1_snapshot": snap1, "seed": 107})
        assert r2.status_code == 200, r2.text
        assert r2.json()["location"] == "loc.bmb1.blackoak_gate"

        r_keep = client.post(
            "/borders/slice2/action",
            json={"method": "travel_regional", "params": {"leg_id": "leg.bm.0407_to_0309"}},
        )
        assert r_keep.status_code == 200, r_keep.text
        assert r_keep.json()["session"]["location"] == "loc.bmb2.keep_portico"
