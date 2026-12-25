"""Unit tests for K1 (factions/knowledge/witnesses) and K3 (travel/supplies/clocks/camp).

Covers Schema-13 JSON serialization strictness, Blackmarsh epistemic boundaries
(SOURCE_REVIEW.md: Rumor 10 & Rumor 13 strictly false; factions distinct),
trigger-on-hook away-time clocks, 0912 signal relay, 0107 3-stage large-force
abstraction, and strict SRD 5.2 camp spell rules (Alarm p. 107, Create Food
and Water p. 120, Goodberry p. 137, Rope Trick p. 159, Tiny Hut p. 169,
rules/SRD_CC_v5.2.pdf; attribution in NOTICE).
"""
from __future__ import annotations

import json
import random
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from adventure.k1_factions import (
    BLACKMARSH_BORDERS_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    FactionLedgerState,
    WitnessReportSpec,
    adjusted_service_cost_gp,
    apply_standing_delta,
    file_witness_report,
    has_standing_at_least,
    hear_rumor,
    initialize_faction_ledger,
    is_factual_gate_satisfied,
    is_rumor_refuted,
    refute_rumor,
    standing_tier,
    tier_for_reputation,
    validate_faction_ledger,
    verify_knowledge,
)
from adventure.k3_travel import (
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_BORDERS_SLICE1_LEGS,
    ROUNDS_PER_DAY,
    ROUNDS_PER_LONG_REST,
    ROUNDS_PER_SHORT_REST,
    SIGRUN_THREE_STAGE_FORCE,
    TravelLedgerState,
    activate_clock,
    advance_clocks_and_signals,
    consume_daily_provisions,
    execute_travel_leg,
    initialize_travel_ledger,
    light_signal_beacon,
    record_large_force_stage,
    register_create_food_and_water,
    resolve_clock,
    resolve_wilderness_camp,
    restock_supplies,
    validate_travel_ledger,
)


def _hero(hid: str, *, mods: dict | None = None, hp: int = 40, dead: bool = False):
    return SimpleNamespace(id=hid, hp=hp, dead=dead, spell_modifiers=mods if mods is not None else {})


# ---------------------------------------------------------------------------
# K1 Factions, Standing, Epistemic Boundaries & Witness Reports
# ---------------------------------------------------------------------------


def test_k1_distinct_blackmarsh_factions_and_standing_tiers():
    ledger = initialize_faction_ledger(
        BLACKMARSH_FACTIONS,
        BLACKMARSH_BORDERS_KNOWLEDGE,
        initially_known_factions={"faction.bm.rangers", "faction.bm.greywood_court"},
    )
    # SOURCE_REVIEW.md: Causari, Jorvik, Rangers, and Greywood Court stay distinct.
    assert "faction.bm.greywood_court" in BLACKMARSH_FACTIONS["faction.bm.rangers"].distinct_from
    assert "faction.bm.jorvik" in BLACKMARSH_FACTIONS["faction.bm.inuacus"].distinct_from
    assert "faction.bm.inuacus" in BLACKMARSH_FACTIONS["faction.bm.jorvik"].distinct_from

    assert tier_for_reputation(-60) == "hostile"
    assert tier_for_reputation(-20) == "wary"
    assert tier_for_reputation(0) == "neutral"
    assert tier_for_reputation(20) == "cordial"
    assert tier_for_reputation(55) == "allied"

    apply_standing_delta(
        ledger,
        faction_id="faction.bm.rangers",
        delta=20,
        event_id="evt.rangers.caravan_scout",
        current_round=120,
        reason="Delivered Muncaester smoke report",
        factions=BLACKMARSH_FACTIONS,
    )
    assert standing_tier(ledger, "faction.bm.rangers") == "cordial"
    assert has_standing_at_least(ledger, "faction.bm.rangers", "cordial")
    assert adjusted_service_cost_gp(ledger, "faction.bm.rangers", 100) == 90
    # Unrelated factions remain unaffected.
    assert standing_tier(ledger, "faction.bm.greywood_court") == "neutral"
    assert standing_tier(ledger, "faction.bm.inuacus") == "neutral"

    # Once-only guard prevents double-claiming the same reputation event.
    with pytest.raises(ValueError, match="k1_event_already_applied"):
        apply_standing_delta(
            ledger,
            faction_id="faction.bm.rangers",
            delta=20,
            event_id="evt.rangers.caravan_scout",
            current_round=130,
            reason="Duplicate attempt",
            factions=BLACKMARSH_FACTIONS,
        )


def test_k1_epistemic_guards_reject_verifying_false_rumors_10_and_13():
    ledger = initialize_faction_ledger(BLACKMARSH_FACTIONS, BLACKMARSH_BORDERS_KNOWLEDGE)

    # Hearing Rumor 10 or Rumor 13 NEVER satisfies a factual gate.
    hear_rumor(
        ledger,
        knowledge_id="rumor.bm.10",
        declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
        heard_from="actor.bm.harbor_gossip",
        current_round=50,
    )
    hear_rumor(
        ledger,
        knowledge_id="rumor.bm.13",
        declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
        heard_from="actor.bm.jorvik_sailor",
        current_round=60,
    )
    assert ledger.knowledge["rumor.bm.10"].status == "rumor_heard"
    assert not is_factual_gate_satisfied(ledger, "rumor.bm.10")
    assert not is_factual_gate_satisfied(ledger, "rumor.bm.13")

    # Hard epistemic invariant: false rumors cannot be promoted to verified_true or witnessed.
    with pytest.raises(ValueError, match="cannot_verify_false_rumor"):
        verify_knowledge(
            ledger,
            knowledge_id="rumor.bm.10",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="Attempted false promotion",
            current_round=70,
        )
    with pytest.raises(ValueError, match="cannot_verify_false_rumor"):
        verify_knowledge(
            ledger,
            knowledge_id="rumor.bm.13",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="Attempted Atacyl survival claim",
            current_round=75,
            witnessed=True,
        )

    # Refuting a false rumor succeeds cleanly and stays distinct from factual truth.
    refute_rumor(
        ledger,
        knowledge_id="rumor.bm.10",
        declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
        evidence_note="Inspected Inuacus garrison muster & Sir Causari's dispatches",
        current_round=300,
        witnesses=["actor.bmb1.causari"],
    )
    assert is_rumor_refuted(ledger, "rumor.bm.10")
    assert not is_factual_gate_satisfied(ledger, "rumor.bm.10")

    # True facts cannot be refuted, and hearing a rumor never downgrades verified truth.
    verify_knowledge(
        ledger,
        knowledge_id="fact.bm.1113.causari_lawful_advocacy",
        declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
        evidence_note="Direct audience with Sir Causari",
        current_round=310,
        witnessed=True,
    )
    assert is_factual_gate_satisfied(ledger, "fact.bm.1113.causari_lawful_advocacy")
    with pytest.raises(ValueError, match="cannot_refute_true_fact"):
        refute_rumor(
            ledger,
            knowledge_id="fact.bm.1113.causari_lawful_advocacy",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="Invalid refutation",
            current_round=320,
        )
    hear_rumor(
        ledger,
        knowledge_id="fact.bm.1113.causari_lawful_advocacy",
        declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
        heard_from="actor.late_rumor",
        current_round=330,
    )
    assert ledger.knowledge["fact.bm.1113.causari_lawful_advocacy"].status == "witnessed"


def test_k1_witness_report_atomic_and_schema13_roundtrip():
    ledger = initialize_faction_ledger(BLACKMARSH_FACTIONS, BLACKMARSH_BORDERS_KNOWLEDGE)
    spec = WitnessReportSpec(
        report_id="report.bmb1.causari_rumor10_refuted",
        subject_id="rumor.bm.10",
        recipient_faction="faction.bm.greywood_court",
        stance="truthful",
        standing_deltas={"faction.bm.greywood_court": 15, "faction.bm.inuacus": 20},
        requires_refuted=True,
        witness_actors=("actor.bmb1.causari",),
    )
    # Fails atomically before rumor is refuted (no standing mutated).
    with pytest.raises(ValueError, match="report_requires_refuted_rumor"):
        file_witness_report(
            ledger,
            spec,
            factions=BLACKMARSH_FACTIONS,
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            current_round=400,
        )
    assert ledger.standings["faction.bm.inuacus"].reputation == 0

    refute_rumor(
        ledger,
        knowledge_id="rumor.bm.10",
        declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
        evidence_note="Verified muster rolls at Inuacus Keep",
        current_round=410,
    )
    report = file_witness_report(
        ledger,
        spec,
        factions=BLACKMARSH_FACTIONS,
        declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
        current_round=420,
    )
    assert report.applied_deltas == {"faction.bm.greywood_court": 15, "faction.bm.inuacus": 20}
    assert standing_tier(ledger, "faction.bm.greywood_court") == "cordial"
    assert standing_tier(ledger, "faction.bm.inuacus") == "cordial"

    # Duplicate filing refused.
    with pytest.raises(ValueError, match="witness_report_already_filed"):
        file_witness_report(
            ledger,
            spec,
            factions=BLACKMARSH_FACTIONS,
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            current_round=430,
        )

    # Strict Schema-13 JSON round-trip and validation.
    raw = json.dumps(ledger.model_dump(mode="json"))
    restored = FactionLedgerState.model_validate_json(raw)
    validate_faction_ledger(
        restored,
        factions=BLACKMARSH_FACTIONS,
        declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
    )
    assert restored == ledger

    # Extra unknown key rejected (extra="forbid").
    bad = ledger.model_dump(mode="json")
    bad["unexpected_field"] = 1
    with pytest.raises(ValidationError):
        FactionLedgerState.model_validate(bad)


# ---------------------------------------------------------------------------
# K3 Travel Legs, Hook-Triggered Clocks, Signal Relays & 3-Stage Forces
# ---------------------------------------------------------------------------


def test_k3_hook_triggered_clocks_stay_dormant_until_activated_and_signal_relays():
    ledger = initialize_travel_ledger(
        clocks=BLACKMARSH_BORDERS_CLOCKS,
        signals=BLACKMARSH_BORDERS_SIGNALS,
        large_forces={"force.bm.0107.sigrun": (115, "clock.bm.0107.sigrun_march")},
        initial_rations_days=6,
        initial_water_days=6,
    )
    assert ledger.clocks["clock.bm.0107.sigrun_march"].status == "dormant"
    assert ledger.clocks["clock.bm.0912.raider_watch"].status == "dormant"

    # Advancing time while clocks are dormant ticks NOTHING (Grill Q2).
    t1, s1 = advance_clocks_and_signals(
        ledger,
        delta_rounds=ROUNDS_PER_DAY * 2,
        new_current_round=ROUNDS_PER_DAY * 2,
        clock_specs=BLACKMARSH_BORDERS_CLOCKS,
        signal_specs=BLACKMARSH_BORDERS_SIGNALS,
    )
    assert t1 == []
    assert s1 == []
    assert ledger.clocks["clock.bm.0107.sigrun_march"].elapsed_rounds == 0

    # Activate 0912 coastal watch clock and ignite the 20' south-headland signal fire.
    now = ROUNDS_PER_DAY * 2
    activate_clock(ledger, "clock.bm.0912.raider_watch", current_round=now)
    light_signal_beacon(ledger, "signal.bm.0912.south_tower", current_round=now)
    assert ledger.signals["signal.bm.0912.south_tower"].status == "lit"

    # After 30 rounds (3 minutes), the signal relays to Castle Blackmarsh (0913) & Inuacus (1113).
    t2, s2 = advance_clocks_and_signals(
        ledger,
        delta_rounds=30,
        new_current_round=now + 30,
        clock_specs=BLACKMARSH_BORDERS_CLOCKS,
        signal_specs=BLACKMARSH_BORDERS_SIGNALS,
    )
    assert s2 == ["signal.bm.0912.south_tower"]
    beacon = ledger.signals["signal.bm.0912.south_tower"]
    assert beacon.status == "relayed"
    assert beacon.arrived_destinations == ["0913", "1113"]
    assert t2 == []

    # After 8 hours, stage 1 of raider watch fires once.
    t3, _ = advance_clocks_and_signals(
        ledger,
        delta_rounds=ROUNDS_PER_LONG_REST,
        new_current_round=now + 30 + ROUNDS_PER_LONG_REST,
        clock_specs=BLACKMARSH_BORDERS_CLOCKS,
        signal_specs=BLACKMARSH_BORDERS_SIGNALS,
    )
    assert t3 == ["clock.bm.0912.raider_watch:longship_sails_spotted"]
    assert ledger.clocks["clock.bm.0912.raider_watch"].stage == 1


def test_k3_large_force_three_stage_abstraction_resolves_sigrun_clock():
    ledger = initialize_travel_ledger(
        clocks=BLACKMARSH_BORDERS_CLOCKS,
        signals=BLACKMARSH_BORDERS_SIGNALS,
        large_forces={"force.bm.0107.sigrun": (115, "clock.bm.0107.sigrun_march")},
    )
    activate_clock(ledger, "clock.bm.0107.sigrun_march", current_round=100)
    # Each bounded tactical skirmish caps enemy counts (never 115 units in one arena).
    assert all(stage.max_tactical_enemies <= 8 for stage in SIGRUN_THREE_STAGE_FORCE)

    f1 = record_large_force_stage(ledger, force_id="force.bm.0107.sigrun", stage=SIGRUN_THREE_STAGE_FORCE[0])
    assert f1.morale_disruption == 1
    assert not f1.resolved

    f2 = record_large_force_stage(
        ledger,
        force_id="force.bm.0107.sigrun",
        stage=SIGRUN_THREE_STAGE_FORCE[1],
        signal_warned=True,
    )
    assert f2.morale_disruption == 2
    assert f2.signal_warned is True

    # Command-tent strike resolves the 115-brigand column and closes its march clock.
    f3 = record_large_force_stage(ledger, force_id="force.bm.0107.sigrun", stage=SIGRUN_THREE_STAGE_FORCE[2])
    assert f3.resolved is True
    assert f3.morale_disruption == 4
    assert ledger.clocks["clock.bm.0107.sigrun_march"].status == "resolved"
    assert ledger.clocks["clock.bm.0107.sigrun_march"].resolution_outcome == "command_broken"


def test_k3_travel_leg_charter_fee_and_0702_distant_smoke_approach():
    ledger = initialize_travel_ledger(
        clocks=BLACKMARSH_BORDERS_CLOCKS,
        signals=BLACKMARSH_BORDERS_SIGNALS,
        initial_rations_days=5,
        initial_water_days=5,
    )
    heroes = {"h1": _hero("h1"), "h2": _hero("h2"), "h3": _hero("h3"), "h4": _hero("h4")}

    # Charter crossing refuses atomically if party lacks gp.
    charter_leg = BLACKMARSH_BORDERS_SLICE1_LEGS["leg.bm.0913_to_0912"]
    with pytest.raises(ValueError, match="insufficient_charter_gp"):
        execute_travel_leg(
            ledger,
            charter_leg,
            current_round=0,
            units=heroes,
            party_size=4,
            party_gp=2,
            clock_specs=BLACKMARSH_BORDERS_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
        )
    assert ledger.travel_log == []

    # 0407 -> 0702 produces distant 2-mile smoke scouting approach (never blind ambush).
    troll_leg = BLACKMARSH_BORDERS_SLICE1_LEGS["leg.bm.0407_to_0702"]
    receipt, new_round = execute_travel_leg(
        ledger,
        troll_leg,
        current_round=100,
        units=heroes,
        party_size=4,
        party_gp=50,
        clock_specs=BLACKMARSH_BORDERS_CLOCKS,
        signal_specs=BLACKMARSH_BORDERS_SIGNALS,
        scouting_check_succeeded=True,
    )
    assert new_round == 100 + ROUNDS_PER_DAY * 2
    assert receipt.rations_spent == 2
    assert receipt.provision_source == "rations"
    assert ledger.pending_approach is not None
    assert ledger.pending_approach.scouting_outcome == "spotted_distant"
    assert ledger.pending_approach.party_surprised is False
    assert ledger.pending_approach.enemy_surprised is True
    assert ledger.pending_approach.prep_window_available is True
    assert "two miles" in ledger.pending_approach.distance_note


# ---------------------------------------------------------------------------
# K3 Strict SRD 5.2 Camp Spell Interactions (Grill Q3)
# ---------------------------------------------------------------------------


def test_k3_camp_tiny_hut_blocks_ambush_and_goodberry_or_create_food_feeds_party():
    # 1. Tiny Hut blocks a guaranteed (100%) random night ambush; Create Food & Water feeds party.
    ledger = initialize_travel_ledger(
        clocks=BLACKMARSH_BORDERS_CLOCKS,
        initial_rations_days=0,
        initial_water_days=0,
    )
    register_create_food_and_water(ledger, current_round=1000)
    heroes = {
        "h1": _hero(
            "h1",
            mods={
                "district_shelter": {
                    "kind": "tiny_hut",
                    "location": "loc.bmb1.caravan_ridge",
                    "expires_round": 1000 + ROUNDS_PER_LONG_REST,
                }
            },
        ),
        "h2": _hero("h2"),
        "h3": _hero("h3"),
        "h4": _hero("h4"),
    }
    outcome, new_round = resolve_wilderness_camp(
        ledger,
        location_id="loc.bmb1.caravan_ridge",
        rest_kind="long",
        fortified=False,
        current_round=1000,
        units=heroes,
        party_size=4,
        clock_specs=BLACKMARSH_BORDERS_CLOCKS,
        interrupt_chance_pct=100,
        interrupt_encounter_id="encounter.bmb1.night_troll_prowler",
        rng=random.Random(1),
    )
    assert outcome.shelter_kind == "tiny_hut"
    assert outcome.completed_undisturbed is True
    assert outcome.interrupt_triggered is False
    assert outcome.interrupt_blocked_by == "tiny_hut"
    assert outcome.provision_source == "create_food_and_water"
    assert outcome.rations_spent == 0
    assert new_round == 1000 + ROUNDS_PER_LONG_REST

    # 2. Alarm does NOT stop the ambush, but guarantees party_surprised=False (SRD 5.2 p. 107).
    alarm_heroes = {
        "h1": _hero(
            "h1",
            mods={
                "district_alarm": {
                    "location": "loc.bmb1.caravan_ridge",
                    "mode": "mental",
                    "expires_round": 10_000 + ROUNDS_PER_LONG_REST,
                }
            },
        ),
        "h2": _hero("h2"),
    }
    alarm_out, _ = resolve_wilderness_camp(
        ledger,
        location_id="loc.bmb1.caravan_ridge",
        rest_kind="long",
        fortified=False,
        current_round=10_000,
        units=alarm_heroes,
        party_size=2,
        clock_specs=BLACKMARSH_BORDERS_CLOCKS,
        interrupt_chance_pct=100,
        interrupt_encounter_id="encounter.bmb1.night_prowler",
        watch_perception_succeeded=False,
        rng=random.Random(2),
    )
    assert alarm_out.shelter_kind == "alarm_only"
    assert alarm_out.interrupt_triggered is True
    assert alarm_out.surprise_prevented_by == "alarm:mental"
    assert alarm_out.approach is not None
    assert alarm_out.approach.party_surprised is False

    # 3. Open camp without Alarm and failed watch suffers Surprise.
    open_out, _ = resolve_wilderness_camp(
        ledger,
        location_id="loc.bmb1.caravan_ridge",
        rest_kind="long",
        fortified=False,
        current_round=20_000,
        units={"h1": _hero("h1")},
        party_size=1,
        clock_specs=BLACKMARSH_BORDERS_CLOCKS,
        interrupt_chance_pct=100,
        interrupt_encounter_id="encounter.bmb1.night_prowler",
        watch_perception_succeeded=False,
        rng=random.Random(3),
    )
    assert open_out.interrupt_triggered is True
    assert open_out.approach is not None
    assert open_out.approach.party_surprised is True

    # 4. Goodberry satisfies daily rations (1 berry per hero) without spending mundane rations.
    gb_ledger = initialize_travel_ledger(initial_rations_days=0, initial_water_days=2)
    gb_heroes = {
        "h1": _hero("h1", mods={"goodberries": {"count": 10, "expires_round": 50_000}}),
        "h2": _hero("h2"),
        "h3": _hero("h3"),
        "h4": _hero("h4"),
    }
    spent, src = consume_daily_provisions(
        gb_ledger,
        units=gb_heroes,
        party_size=4,
        days=1,
        current_round=1000,
        hero_ids=["h1", "h2", "h3", "h4"],
    )
    assert spent == 0
    assert src == "goodberry"
    assert gb_heroes["h1"].spell_modifiers["goodberries"]["count"] == 6

    # 5. Rope Trick blocks Short Rest interrupts (SRD 5.2 p. 159).
    rt_heroes = {
        "h1": _hero(
            "h1",
            mods={
                "district_shelter": {
                    "kind": "rope_trick",
                    "location": "loc.bmb1.caravan_ridge",
                    "expires_round": 2000,
                }
            },
        )
    }
    rt_out, rt_round = resolve_wilderness_camp(
        gb_ledger,
        location_id="loc.bmb1.caravan_ridge",
        rest_kind="short",
        fortified=False,
        current_round=1000,
        units=rt_heroes,
        party_size=1,
        clock_specs={},
        interrupt_chance_pct=100,
        interrupt_encounter_id="encounter.bmb1.prowler",
        rng=random.Random(4),
    )
    assert rt_out.shelter_kind == "rope_trick"
    assert rt_out.completed_undisturbed is True
    assert rt_out.interrupt_blocked_by == "rope_trick"
    assert rt_round == 1000 + ROUNDS_PER_SHORT_REST

    # Schema-13 JSON round-trip & validation on TravelLedgerState.
    restock_supplies(ledger, rations_days=3, water_days=3)
    raw = json.dumps(ledger.model_dump(mode="json"))
    restored = TravelLedgerState.model_validate_json(raw)
    validate_travel_ledger(
        restored,
        clock_specs=BLACKMARSH_BORDERS_CLOCKS,
        signal_specs=BLACKMARSH_BORDERS_SIGNALS,
    )
    assert restored == ledger
