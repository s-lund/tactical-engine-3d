"""Deterministic export ordering & legacy-save compatibility tests for all 7 Blackmarsh regions.

Verifies that every region's Schema-13 / snapshot export serializes Python `set[str]` fields
in fixed sorted order (independent of `PYTHONHASHSEED`) while remaining 100% compatible with
older saves whose JSON arrays were stored in arbitrary unsorted order.
"""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import random
import subprocess
import sys

from adventure.borders_operations import BordersSlice1Session, BordersSlice2Session
from adventure.campaign_regions import (
    LegacyArcSnapshot,
    RavenArcSnapshot,
    VasanArcSnapshot,
)
from adventure.dragon_mountain_operations import DragonMountainSession
from adventure.k1_factions import BLACKMARSH_FACTIONS, FactionLedgerState, initialize_faction_ledger
from adventure.k3_travel import TravelLedgerState
from adventure.legacy_operations import (
    LegacySlice1Session,
    export_legacy_save_payload,
    import_legacy_save_payload,
)
from adventure.ostrobard_operations import OstrobardSession
from adventure.raven_operations import (
    RavenCampaignSession,
    RavenSlice2State,
    export_raven_save_payload,
    import_raven_save_payload,
)
from adventure.smoking_bay_operations import SmokingBaySession
from adventure.vasan_operations import VasanSlice1Session, VasanSlice2Session
from campaign_arc_contract import ArcSharedResources
from campaign_arcs_raven import _sync_raven_to_ledgers

BACKEND = Path(__file__).resolve().parents[1]


def _populated_vasan_slice1() -> VasanSlice1Session:
    s1 = VasanSlice1Session.create_new(party_gp=400, initial_rations=8)
    s1.talk_bjarni_ysby()
    s1.travel_to("leg.bmv.2411_to_1515")
    s1.tavis_shrine_service("briefing")
    return s1


def _populated_legacy_session() -> LegacySlice1Session:
    sess = LegacySlice1Session(party_level=6, party_gp=1200)
    sess.offer_commission()
    sess.accept_commission()
    sess.travel("loc.bml.coven_landing")
    sess.travel("loc.bml.coven_shrine")
    sess.coven_parley_pact()
    sess.travel("loc.bml.coven_landing")
    sess.travel("loc.bm.temple")
    sess.travel("loc.bmu.gate")
    sess.travel("loc.bml.bluff_overlook")
    sess.observe_location()
    sess.travel("loc.bml.gatehouse")
    sess.resolve_encounter("encounter.bml.gatehouse")
    sess.state.observations.update({"observation.bml.bluff_overlook", "observation.bml.gatehouse"})
    sess.state.resolved_encounters.update({"encounter.bml.gatehouse", "encounter.bml.scriptorium"})
    sess.state.open_shutters.update({"shutter.bml.gatehouse", "shutter.bml.scriptorium"})
    sess.state.shutter_cooldowns.update({"shutter.bml.gatehouse:ada", "shutter.bml.scriptorium:ember"})
    sess.state.claimed_rewards.update({"reward.bml.z", "reward.bml.a", "reward.bml.m"})
    sess.state.collected_items.update({"item.bml.darkheart_orders", "item.bml.conclave_ledger"})
    sess.state.collected_caches.update({"cache.bml.z", "cache.bml.a"})
    return sess


def _populated_raven_slice2() -> RavenCampaignSession:
    sess = RavenCampaignSession(slice_id="slice2", party_level=8, party_gp=900)
    sess.state.observations.update({"obs.z", "obs.a", "obs.m"})
    sess.state.documents_collected.update({"item.bmr.scytheback_cipher", "item.bmr.rinisar_dispatch"})
    sess.state.documents_delivered.update({"item.bmr.scytheback_cipher", "item.bmr.rinisar_dispatch"})
    sess.state.caches_collected.update({"cache.bmr.z", "cache.bmr.a"})
    sess.state.salvage_claimed.update({"salvage.bmr.z", "salvage.bmr.a"})
    sess.state.failed_cooldowns.update({"sabotage_1905:garret", "steal_ledger:cora"})
    sess.state.witness_reports_filed.update({"report.bmr.raven_hq_broken", "report.bmr.hydra_plot_bedewald"})
    sess.state.completed_revolt_steps.update({"smuggle_iron", "cut_overseer_chains", "rig_watch_bell"})
    return sess


def test_vasan_export_is_sorted_and_loads_unsorted_old_saves() -> None:
    s1 = _populated_vasan_slice1()
    raw1 = s1.export_schema13_payload()
    assert raw1["vasan_state"]["facts"] == sorted(s1.state.facts)
    assert VasanSlice1Session.from_schema13_payload(raw1).export_schema13_payload() == raw1

    # Unsorted legacy save payload still loads cleanly and re-exports canonically sorted.
    old_unsorted = deepcopy(raw1)
    old_unsorted["vasan_state"]["facts"] = list(reversed(raw1["vasan_state"]["facts"]))
    assert old_unsorted["vasan_state"]["facts"] != raw1["vasan_state"]["facts"]
    reloaded_old = VasanSlice1Session.from_schema13_payload(old_unsorted)
    assert reloaded_old.state.facts == s1.state.facts
    assert reloaded_old.export_schema13_payload() == raw1
    snap = VasanArcSnapshot.model_validate({"slice": "slice1", "payload": old_unsorted})
    assert snap.payload.vasan_state.facts == s1.state.facts

    # Slice 2 handoff + multiple facts also export deterministically sorted.
    s2 = VasanSlice2Session.from_slice1_snapshot(old_unsorted)
    s2.state.facts.update({"fact.bmv.signet_recovered", "fact.bmv.daretop_settled"})
    raw2 = s2.export_schema13_payload()
    assert raw2["vasan_state"]["facts"] == sorted(s2.state.facts)
    old_unsorted_s2 = deepcopy(raw2)
    old_unsorted_s2["vasan_state"]["facts"] = list(reversed(raw2["vasan_state"]["facts"]))
    reloaded_s2 = VasanSlice2Session.from_schema13_payload(old_unsorted_s2)
    assert reloaded_s2.export_schema13_payload() == raw2


def test_legacy_export_is_sorted_and_loads_unsorted_old_saves() -> None:
    sess = _populated_legacy_session()
    payload = export_legacy_save_payload(sess.state)
    state_dict = payload["legacy_state"]
    set_fields = (
        "observations",
        "resolved_encounters",
        "open_shutters",
        "shutter_cooldowns",
        "claimed_rewards",
        "collected_items",
        "collected_caches",
    )
    for field_name in set_fields:
        expected = sorted(getattr(sess.state, field_name))
        assert len(expected) >= 2
        assert state_dict[field_name] == expected

    # Roundtrip equality of payload and session snapshot JSON.
    restored_state = import_legacy_save_payload(json.loads(json.dumps(payload)))
    assert export_legacy_save_payload(restored_state) == payload
    snap_json = sess.dump_snapshot_json()
    reloaded_sess = LegacySlice1Session.from_snapshot_json(snap_json)
    assert reloaded_sess.dump_snapshot_json() == snap_json

    # Unsorted old save payload still loads cleanly and re-exports sorted.
    old_unsorted = deepcopy(payload)
    for field_name in set_fields:
        old_unsorted["legacy_state"][field_name] = list(reversed(state_dict[field_name]))
    restored_old = import_legacy_save_payload(old_unsorted)
    assert restored_old == sess.state
    assert export_legacy_save_payload(restored_old) == payload

    old_snap = json.loads(snap_json)
    for field_name in set_fields:
        old_snap["legacy_state"][field_name] = list(reversed(old_snap["legacy_state"][field_name]))
    parsed_arc = LegacyArcSnapshot.model_validate({"payload": old_snap})
    assert parsed_arc.payload.legacy_state == sess.state
    assert LegacySlice1Session.from_snapshot_json(json.dumps(old_snap)).dump_snapshot_json() == snap_json


def test_raven_export_is_sorted_and_loads_unsorted_old_saves() -> None:
    sess2 = _populated_raven_slice2()
    payload2 = export_raven_save_payload(sess2.state)
    state_dict = payload2["raven_state"]
    set_fields = (
        "observations",
        "documents_collected",
        "documents_delivered",
        "caches_collected",
        "salvage_claimed",
        "failed_cooldowns",
        "witness_reports_filed",
        "completed_revolt_steps",
    )
    for field_name in set_fields:
        expected = sorted(getattr(sess2.state, field_name))
        assert len(expected) >= 2
        assert state_dict[field_name] == expected

    # Roundtrip equality for Slice 2 payload and session snapshot JSON.
    restored2 = import_raven_save_payload(json.loads(json.dumps(payload2)))
    assert isinstance(restored2, RavenSlice2State)
    assert export_raven_save_payload(restored2) == payload2
    snap2 = sess2.dump_snapshot_json()
    assert RavenCampaignSession.from_snapshot_json(snap2).dump_snapshot_json() == snap2

    # Unsorted old save payload loads cleanly into import_raven_save_payload, session, and RavenArcSnapshot.
    old_unsorted2 = deepcopy(payload2)
    for field_name in set_fields:
        old_unsorted2["raven_state"][field_name] = list(reversed(state_dict[field_name]))
    restored_old2 = import_raven_save_payload(old_unsorted2)
    assert restored_old2 == sess2.state
    assert export_raven_save_payload(restored_old2) == payload2
    parsed_arc = RavenArcSnapshot.model_validate({"slice": "slice2", "payload": old_unsorted2})
    assert parsed_arc.payload.raven_state == sess2.state
    assert RavenCampaignSession.from_snapshot_json(json.dumps(old_unsorted2)).dump_snapshot_json() == snap2

    # Slice 1 state also exports all 7 set fields sorted and reloads unsorted old saves.
    sess1 = RavenCampaignSession(slice_id="slice1", party_level=6, party_gp=600)
    for field_name in set_fields[:-1]:
        getattr(sess1.state, field_name).update(getattr(sess2.state, field_name))
    snap1 = sess1.dump_snapshot_json()
    raw1 = json.loads(snap1)
    for field_name in set_fields[:-1]:
        assert raw1["raven_state"][field_name] == sorted(getattr(sess1.state, field_name))
        raw1["raven_state"][field_name] = list(reversed(raw1["raven_state"][field_name]))
    assert RavenCampaignSession.from_snapshot_json(json.dumps(raw1)).dump_snapshot_json() == snap1

    # Syncing Raven witness reports into K1 ledger uses deterministic sorted key order.
    k1 = initialize_faction_ledger(BLACKMARSH_FACTIONS)
    resources = ArcSharedResources(
        campaign_id="00000000-0000-0000-0000-000000000001",
        revision=0,
        location="loc.bm.harbor",
        mode="explore",
        elapsed_rounds=0,
        party_gp=500,
        party_xp_remainder=0,
        party_records={},
        party_units={},
        k1_factions=k1,
        k3_travel=TravelLedgerState(),
        rng=random.Random(0),
    )
    synced_k1, _ = _sync_raven_to_ledgers(resources, sess2.state)
    assert list(synced_k1.witness_reports.keys()) == [
        "report.bmr.hydra_plot_bedewald",
        "report.bmr.raven_hq_broken",
    ]


def test_remaining_regions_roundtrip_deterministically() -> None:
    # Borders Slice 1 & 2
    b1 = BordersSlice1Session(party_gp=150, seed=7)
    b1.travel_regional("leg.bm.0913_to_0912")
    b1_snap = b1.dump_snapshot_json()
    assert BordersSlice1Session.from_snapshot_json(b1_snap, seed=7).dump_snapshot_json() == b1_snap
    b2 = BordersSlice2Session.from_slice1_snapshot(b1_snap, seed=107)
    b2_snap = b2.dump_snapshot_json()
    assert BordersSlice2Session.from_snapshot_json(b2_snap, seed=107).dump_snapshot_json() == b2_snap

    # Ostrobard
    ost = OstrobardSession()
    ost.attend_duke_banquet(tale_style="muncaester_ledger", has_0702_ledger=True)
    ost_raw = ost.export_schema13_payload()
    assert OstrobardSession.from_payload(ost_raw).export_schema13_payload() == ost_raw

    # Smoking Bay
    sb = SmokingBaySession(slice_unlocked=2)
    sb_raw = sb.export_schema13_payload()
    assert SmokingBaySession.from_payload(sb_raw).export_schema13_payload() == sb_raw

    # Dragon Mountain
    dm = DragonMountainSession(slice_unlocked=2)
    dm.brief_with_ingwold()
    dm_raw = dm.export_schema13_payload()
    assert DragonMountainSession.from_payload(dm_raw).export_schema13_payload() == dm_raw


def test_all_seven_regions_export_identical_json_across_hash_seeds() -> None:
    """Exports stay byte-for-byte identical under PYTHONHASHSEED=14 and PYTHONHASHSEED=15."""
    probe = (
        "import json\n"
        "from test_campaign_region_export_order import (\n"
        "    _populated_vasan_slice1, _populated_legacy_session, _populated_raven_slice2,\n"
        ")\n"
        "from adventure.borders_operations import BordersSlice1Session, BordersSlice2Session\n"
        "from adventure.dragon_mountain_operations import DragonMountainSession\n"
        "from adventure.ostrobard_operations import OstrobardSession\n"
        "from adventure.smoking_bay_operations import SmokingBaySession\n"
        "from adventure.vasan_operations import VasanSlice2Session\n"
        "v1 = _populated_vasan_slice1()\n"
        "v2 = VasanSlice2Session.from_slice1_snapshot(v1.export_schema13_payload())\n"
        "v2.state.facts.update({'fact.bmv.signet_recovered', 'fact.bmv.daretop_settled'})\n"
        "leg = _populated_legacy_session()\n"
        "rav = _populated_raven_slice2()\n"
        "b1 = BordersSlice1Session(party_gp=150, seed=7)\n"
        "b2 = BordersSlice2Session.from_slice1_snapshot(b1.dump_snapshot_json(), seed=107)\n"
        "ost = OstrobardSession()\n"
        "sb = SmokingBaySession(slice_unlocked=2)\n"
        "dm = DragonMountainSession(slice_unlocked=2)\n"
        "print(json.dumps({\n"
        "    'vasan_s1': json.dumps(v1.export_schema13_payload(), sort_keys=True),\n"
        "    'vasan_s2': json.dumps(v2.export_schema13_payload(), sort_keys=True),\n"
        "    'legacy': leg.dump_snapshot_json(),\n"
        "    'raven': rav.dump_snapshot_json(),\n"
        "    'borders_s1': b1.dump_snapshot_json(),\n"
        "    'borders_s2': b2.dump_snapshot_json(),\n"
        "    'ostrobard': json.dumps(ost.export_schema13_payload(), sort_keys=True),\n"
        "    'smoking_bay': json.dumps(sb.export_schema13_payload(), sort_keys=True),\n"
        "    'dragon_mountain': json.dumps(dm.export_schema13_payload(), sort_keys=True),\n"
        "}, sort_keys=True))\n"
    )
    outputs = []
    for seed in ("14", "15"):
        env = {
            **os.environ,
            "PYTHONHASHSEED": seed,
            "PYTHONPATH": f"{BACKEND}{os.pathsep}{BACKEND / 'tests'}",
        }
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            cwd=BACKEND,
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
            check=True,
        )
        outputs.append(proc.stdout.strip())
    assert outputs[0] == outputs[1]
