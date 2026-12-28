"""Standalone deterministic runtime & Schema-13 K1/K3 operations for Vasan (L6–10).

Covers both approved Phase 1 slices (`GRILL_DECISIONS.md` Q1–Q4):
- **Slice 1 (Coastal Raider Crisis & Omens, L6→L8):**
  ``2411`` Ysby (Chief Bjarni), ``1515`` Tavis's Shrine to Mannann (Clr8), ``2707`` Kostbera's
  Seeress Hut, ``2706`` Giant-Crab Hunting Island, ``2015`` Vasan Supply Guards, and
  ``1406`` Egil Longhair's Raiding Fleet (3-stage bounded ``LargeForceState`` + ``hook_triggered``
  sunrise raid clock with fail-forward resolution).
- **Slice 2 (Vasan Succession Crisis, L8→L10):**
  ``2505`` Castle Taldane (King Ragnar the Ringless, alias Castle Taldene), ``2509`` Gamla
  (Chief Yngvar, canonical ``blackmarsh.hex.2509``, PDF alias ``2508``), ``2704`` Daretop
  (Chief Kalfvald & Hamdir, ``hook_triggered`` succession clock), additive ``0913`` Castle
  Blackmarsh signet-ring hub-hook descriptor, Honor Holmgang yield, and Thingstead settlement
  supporting all four persistent outcomes without a forced winner.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``).
Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
K1/K3 declarations are registered in the shared ``k1_factions.py`` / ``k3_travel.py``
registries (``BLACKMARSH_VASAN_KNOWLEDGE``, ``BLACKMARSH_VASAN_LEGS``, ``BLACKMARSH_VASAN_CLOCKS``)
and campaign-integrated through ``campaign_arcs.py``.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import random
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer
import yaml

from adventure.k1_factions import (
    BLACKMARSH_FACTIONS,
    BLACKMARSH_VASAN_KNOWLEDGE,
    VASAN_WITNESS_REPORTS as SHARED_VASAN_WITNESS_REPORTS,
    FactionDefinition,
    FactionLedgerState,
    KnowledgeDeclaration,
    WitnessReportSpec,
    apply_standing_delta,
    file_witness_report,
    hear_rumor,
    initialize_faction_ledger,
    validate_faction_ledger,
    verify_knowledge,
)
from adventure.k3_travel import (
    BLACKMARSH_VASAN_CLOCKS,
    BLACKMARSH_VASAN_LEGS,
    ROUNDS_PER_DAY,
    ROUNDS_PER_HOUR,
    ROUNDS_PER_LONG_REST,
    ROUNDS_PER_SHORT_REST,
    AwayClockSpec,
    CampRestOutcome,
    LargeForceStageSpec,
    TravelLedgerState,
    TravelLegReceipt,
    TravelLegSpec,
    activate_clock,
    advance_clocks_and_signals,
    execute_travel_leg,
    initialize_travel_ledger,
    record_large_force_stage,
    resolve_clock,
    resolve_wilderness_camp,
    restock_supplies,
    validate_travel_ledger,
)
from adventure.progression import level_for_xp, xp_each
from adventure.loader import load_catalog_fast as load_catalog, read_yaml_fast as read_yaml
from adventure.text_assets import TEXT_ROOT, TextCatalog
from srd.creatures_vasan import (
    CHIEF_YNGVAR,
    EGIL_LONGHAIR,
    HAMDIR,
    KING_RAGNAR,
    check_holmgang_yield,
    compute_egil_raid_modifiers,
    resolve_vasan_creature,
)
from srd.spell_access import SPELLS

SLICE1_FIXTURE_PATH = (
    Path(__file__).resolve().parent / "fixtures" / "development" / "blackmarsh_vasan_slice1.yaml"
)
SLICE2_FIXTURE_PATH = (
    Path(__file__).resolve().parent / "fixtures" / "development" / "blackmarsh_vasan_slice2.yaml"
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# K1 Factions, Knowledge & Witness Declarations (Schema-13 Compatible)
# ---------------------------------------------------------------------------

# Shared registries live in adventure.k1_factions (sequential integration, 12 December 2026).
VASAN_FACTIONS: dict[str, FactionDefinition] = BLACKMARSH_FACTIONS
VASAN_KNOWLEDGE: dict[str, KnowledgeDeclaration] = BLACKMARSH_VASAN_KNOWLEDGE
VASAN_WITNESS_REPORTS: dict[str, WitnessReportSpec] = SHARED_VASAN_WITNESS_REPORTS


# ---------------------------------------------------------------------------
# K3 Coastal Legs, Trigger-on-Hook Clocks & Bounded Force Specs
# ---------------------------------------------------------------------------

# Shared registries live in adventure.k3_travel (sequential integration, 12 December 2026).
VASAN_K3_LEGS: dict[str, TravelLegSpec] = BLACKMARSH_VASAN_LEGS
VASAN_K3_CLOCKS: dict[str, AwayClockSpec] = BLACKMARSH_VASAN_CLOCKS

EGIL_THREE_STAGE_FORCE: tuple[LargeForceStageSpec, ...] = (
    LargeForceStageSpec(
        stage_id="stage.bmv.egil_supply_sabotage",
        kind="supply_or_signal_sabotage",
        encounter_id="encounter.bmv.supply_guards",
        morale_impact=2,
        max_tactical_enemies=5,
    ),
    LargeForceStageSpec(
        stage_id="stage.bmv.egil_vanguard",
        kind="vanguard_outriders",
        encounter_id="encounter.bmv.egil_vanguard",
        morale_impact=2,
        max_tactical_enemies=6,
    ),
    LargeForceStageSpec(
        stage_id="stage.bmv.egil_command",
        kind="command_tent_strike",
        encounter_id="encounter.bmv.egil_command",
        morale_impact=3,
        max_tactical_enemies=4,
    ),
)


class AdditiveHubHookDescriptor(_Strict):
    """Typed descriptor for Castle Blackmarsh (0913) jeweler signet-ring integration."""

    hook_id: str
    target_hex: str
    target_location: str
    item_id: str
    base_price_gp: int
    persuasion_dc: int
    persuasion_price_gp: int
    non_blocking: bool = True
    source_anchor: str


CASTLE_BLACKMARSH_SIGNET_HOOK = AdditiveHubHookDescriptor(
    hook_id="hook.bmv.0913_jeweler_signet",
    target_hex="blackmarsh.hex.0913",
    target_location="loc.bm.harbor",
    item_id="item.bmv.ragnar_signet_ring",
    base_price_gp=250,
    persuasion_dc=15,
    persuasion_price_gp=125,
    non_blocking=True,
    source_anchor="2505 Castle Taldane (RTF L398); GRILL_DECISIONS.md Q2",
)


# ---------------------------------------------------------------------------
# Constants: XP Rewards, Services & Regional Caches
# ---------------------------------------------------------------------------

SLICE1_REWARD_XP: dict[str, int] = {
    "reward.bmv.ysby_briefing": 6_000,
    "reward.bmv.tavis_rescue_intel": 8_000,
    "reward.bmv.kostbera_omens": 8_000,
    "reward.bmv.crab_shoals": 14_000,
    "reward.bmv.supply_cove": 16_000,
    "reward.bmv.egil_fleet_stage2": 12_000,
    "reward.bmv.egil_command": 16_000,
}

SLICE2_REWARD_XP: dict[str, int] = {
    "reward.bmv.signet_inquiry": 14_000,
    "reward.bmv.taldane_audience": 16_000,
    "reward.bmv.daretop_grain_crisis": 26_000,
    "reward.bmv.gamla_reckoning": 32_000,
    "reward.bmv.succession_settlement": 32_000,
}

TAVIS_SCROLL_STOCK: dict[str, tuple[int, int]] = {
    "lesser_restoration": (100, 2),
    "daylight": (150, 2),
    "revivify": (300, 1),
}

TAVIS_RESTORE_GP = 40
KOSTBERA_SUPPLY_RATIONS = 2
KOSTBERA_SUPPLY_GP = 20

CRAB_WRECK_POOL: tuple[str, ...] = ("chain_mail", "longsword", "longbow", "shield")
TALDANE_ARMORY_POOL: tuple[str, ...] = ("greatsword", "chain_mail", "healers_kit", "javelin")


def _scroll_legal_for_class(class_kit: str, spell_id: str) -> bool:
    info = SPELLS.get(spell_id)
    if info is None:
        return False
    return class_kit in info.get("classes", ())


# ---------------------------------------------------------------------------
# Durable Vasan Political, NPC & World State (Schema-13 Compatible)
# ---------------------------------------------------------------------------

GrainPledge = Literal["undecided", "taldane", "gamla", "neutral", "accord"]
SuccessionOutcome = Literal[
    "unresolved",
    "ragnar_retained",
    "yngvar_ascendant",
    "daretop_accord",
    "contested_standoff",
]


class CacheAttemptState(_Strict):
    attempted: bool = False
    revealed: bool = False
    collected: bool = False
    rolls: list[int] = Field(default_factory=list)
    selected_item: str | None = None


class VasanWorldState(_Strict):
    """Complete deterministic state for Vasan Slice 1 + Slice 2."""

    slice_id: Literal["blackmarsh_vasan_slice1", "blackmarsh_vasan_slice2"]
    location: str
    elapsed_rounds: int = Field(default=0, ge=0)
    party_xp: int = Field(default=56_000, ge=0)  # Default L6 floor (14,000 * 4)
    party_size: int = Field(default=4, ge=1, le=4)
    party_gp: int = Field(default=500, ge=0)
    hero_ids: list[str] = Field(default_factory=lambda: ["hero_1", "hero_2", "hero_3", "hero_4"])

    # Persistent NPC & Political Outcomes (No forced winner)
    ragnar_alive: bool = True
    ragnar_sober: bool = False
    ragnar_yielded: bool = False
    signet_ring_located: bool = False
    signet_ring_recovered: bool = False
    signet_ring_delivered: bool = False
    yngvar_alive: bool = True
    yngvar_yielded: bool = False
    kalfvald_alive: bool = True
    kalfvald_stabilized: bool = False
    hamdir_alive: bool = True
    hamdir_yielded: bool = False
    hamdir_loyal_to_ragnar: bool = False
    egil_alive: bool = True
    egil_yielded: bool = False
    egil_truced: bool = False
    bjarni_alive: bool = True

    supply_guards_broken: bool = False
    provisions_burned: bool = False
    signal_warned: bool = False
    sunrise_stall_rounds: int = Field(default=0, ge=0)
    grain_pledge: GrainPledge = "undecided"
    succession_outcome: SuccessionOutcome = "unresolved"

    # Quests, Facts, Omen Logs, Inventory & Once-Only Rewards
    quests: dict[str, str] = Field(default_factory=dict)
    facts: set[str] = Field(default_factory=set)
    items: list[str] = Field(default_factory=list)
    omens_read: list[str] = Field(default_factory=list)
    scroll_stock: dict[str, int] = Field(default_factory=lambda: {k: v[1] for k, v in TAVIS_SCROLL_STOCK.items()})
    claimed_rewards: dict[str, int] = Field(default_factory=dict)
    caches: dict[str, CacheAttemptState] = Field(default_factory=dict)

    # Embedded Schema-13 Ledgers
    k1_factions: FactionLedgerState = Field(default_factory=FactionLedgerState)
    k3_travel: TravelLedgerState = Field(default_factory=TravelLedgerState)

    @field_serializer("facts", when_used="json")
    def _serialize_facts(self, value: set[str]) -> list[str]:
        return sorted(value)

    def current_party_level(self) -> int:
        return level_for_xp(self.party_xp, self.party_size)


class VasanSchema13Envelope(_Strict):
    """Exact Schema-13 round-trip payload for Vasan sequential integration."""

    schema_version: Literal[13] = 13
    vasan_state: VasanWorldState
    k1_factions: FactionLedgerState
    k3_travel: TravelLedgerState


# ---------------------------------------------------------------------------
# Base Session Helper & Shared Travel/Rest/Clock Mechanics
# ---------------------------------------------------------------------------


def succession_ending_id(state: VasanWorldState) -> str:
    """Text ID of the settled ending. A contested moot must not name a dead claimant as ruling."""
    ending_id = f"bmv2.ending.{state.succession_outcome}"
    if state.succession_outcome != "contested_standoff" or (state.ragnar_alive and state.yngvar_alive):
        return ending_id
    if state.yngvar_alive:
        return f"{ending_id}.ragnar_slain"
    return f"{ending_id}.yngvar_slain" if state.ragnar_alive else f"{ending_id}.both_slain"


class _UnitStub:
    def __init__(self) -> None:
        self.dead = False
        self.hp = 50
        self.spell_modifiers: dict[str, Any] = {}


class _BaseVasanSession:
    def __init__(self, state: VasanWorldState, *, catalog: TextCatalog, fixture: dict[str, Any]) -> None:
        self.state = state
        self.catalog = catalog
        self._text_map: dict[str, str] = {a.id: a.text for a in catalog.assets}
        self.fixture = fixture
        self.units: dict[str, _UnitStub] = {hid: _UnitStub() for hid in state.hero_ids}

    def text(self, text_id: str) -> str:
        return self._text_map[text_id]

    def _claim_reward_once(self, reward_id: str, xp_amount: int, gp_amount: int = 0) -> bool:
        if reward_id in self.state.claimed_rewards:
            return False
        self.state.claimed_rewards[reward_id] = xp_amount
        self.state.party_xp += xp_amount
        self.state.party_gp += gp_amount
        return True

    def _sync_clocks_on_advance(self) -> list[str]:
        events: list[str] = []
        sunrise = self.state.k3_travel.clocks.get("clock.bm.1406.sunrise_raid")
        if sunrise is not None and sunrise.status == "expired":
            if self.state.quests.get("quest.bmv.coastal_raiders") not in {"broken", "raid_weathered"}:
                self.state.quests["quest.bmv.coastal_raiders"] = "raid_weathered"
                self.state.facts.add("fact.bmv.egil_raid_weathered")
                self._claim_reward_once("reward.bmv.egil_command", 10_000, 200)
                events.append("clock.bm.1406.sunrise_raid:fail_forward_raid_weathered")

        daretop = self.state.k3_travel.clocks.get("clock.bm.2704.daretop_succession")
        if daretop is not None and daretop.status == "expired":
            if self.state.kalfvald_alive and not self.state.kalfvald_stabilized:
                self.state.kalfvald_alive = False
                self.state.hamdir_loyal_to_ragnar = False
                if self.state.grain_pledge == "undecided":
                    self.state.grain_pledge = "neutral"
                self.state.facts.add("fact.bmv.kalfvald_passed")
                events.append("clock.bm.2704.daretop_succession:kalfvald_died_natural")
        return events

    def _apply_sunrise_stall_consumption(self, delta_rounds: int) -> None:
        sunrise = self.state.k3_travel.clocks.get("clock.bm.1406.sunrise_raid")
        if sunrise is None or sunrise.status != "paused" or self.state.sunrise_stall_rounds <= 0:
            return
        if delta_rounds < self.state.sunrise_stall_rounds:
            self.state.sunrise_stall_rounds -= delta_rounds
            return
        overflow = delta_rounds - self.state.sunrise_stall_rounds
        self.state.sunrise_stall_rounds = 0
        activate_clock(self.state.k3_travel, "clock.bm.1406.sunrise_raid", current_round=self.state.elapsed_rounds)
        if overflow > 0:
            sunrise.elapsed_rounds += overflow
            spec = VASAN_K3_CLOCKS["clock.bm.1406.sunrise_raid"]
            for idx, (threshold, sid) in enumerate(zip(spec.stage_thresholds_rounds, spec.stage_ids), start=1):
                if sunrise.elapsed_rounds >= threshold and sid not in sunrise.stages_fired:
                    sunrise.stages_fired.append(sid)
                    sunrise.stage = max(sunrise.stage, idx)
            if sunrise.elapsed_rounds >= sunrise.deadline_rounds:
                sunrise.status = "expired"
                sunrise.resolution_outcome = "deadline_expired"

    def travel_to(
        self,
        leg_id: str,
        *,
        scouting_succeeded: bool = False,
        seed: int = 0,
    ) -> TravelLegReceipt:
        if leg_id not in VASAN_K3_LEGS:
            raise ValueError(f"unknown_vasan_leg:{leg_id}")
        spec = VASAN_K3_LEGS[leg_id]
        if self.state.location != spec.origin and spec.origin != "loc.bm.harbor":
            raise ValueError(f"invalid_travel_origin:at={self.state.location},expected={spec.origin}")

        receipt, new_round = execute_travel_leg(
            self.state.k3_travel,
            spec,
            current_round=self.state.elapsed_rounds,
            units=self.units,
            party_size=self.state.party_size,
            party_gp=self.state.party_gp,
            clock_specs=VASAN_K3_CLOCKS,
            rng=random.Random(seed),
            hero_ids=self.state.hero_ids,
            scouting_check_succeeded=scouting_succeeded,
        )
        self.state.party_gp -= receipt.charter_gp_spent
        self.state.elapsed_rounds = new_round
        self._apply_sunrise_stall_consumption(spec.duration_rounds)
        self.state.location = spec.destination
        self._sync_clocks_on_advance()
        return receipt

    def camp_rest(
        self,
        rest_kind: Literal["short", "long"],
        *,
        watch_perception_succeeded: bool = False,
        seed: int = 0,
    ) -> CampRestOutcome:
        fortified = self.state.location in {
            "loc.bmv.ysby_harbor",
            "loc.bmv.tavis_shrine",
            "loc.bmv.taldane_hall",
            "loc.bmv.gamla_thingstead",
            "loc.bmv.daretop_hall",
        }
        outcome, new_round = resolve_wilderness_camp(
            self.state.k3_travel,
            location_id=self.state.location,
            rest_kind=rest_kind,
            fortified=fortified,
            current_round=self.state.elapsed_rounds,
            units=self.units,
            party_size=self.state.party_size,
            clock_specs=VASAN_K3_CLOCKS,
            interrupt_chance_pct=0 if fortified else 15,
            interrupt_encounter_id=None if fortified else "encounter.bmv.crab_shoals",
            watch_perception_succeeded=watch_perception_succeeded,
            watch_order=self.state.hero_ids,
            hero_ids=self.state.hero_ids,
            rng=random.Random(seed),
        )
        self.state.elapsed_rounds = new_round
        self._apply_sunrise_stall_consumption(outcome.rounds_elapsed)
        self._sync_clocks_on_advance()
        return outcome

    def elapse_committed_rounds(self, rounds: int) -> list[str]:
        if rounds < 0:
            raise ValueError("negative_rounds")
        self.state.elapsed_rounds += rounds
        transitions, _ = advance_clocks_and_signals(
            self.state.k3_travel,
            delta_rounds=rounds,
            new_current_round=self.state.elapsed_rounds,
            clock_specs=VASAN_K3_CLOCKS,
        )
        self._apply_sunrise_stall_consumption(rounds)
        transitions.extend(self._sync_clocks_on_advance())
        return transitions

    def search_cache(
        self,
        cache_id: str,
        *,
        perception_rolls: list[int],
        party_needs: list[str] = (),
    ) -> CacheAttemptState:
        """Persisted single-attempt-per-party Perception cache search (`docs/equipment-rewards.md`)."""
        cache_decls = {c["id"]: c for c in self.fixture.get("caches", [])}
        if cache_id not in cache_decls:
            raise ValueError(f"unknown_cache:{cache_id}")
        decl = cache_decls[cache_id]
        if self.state.location != decl["location"]:
            raise ValueError(f"wrong_location_for_cache:{self.state.location}")
        entry = self.state.caches.setdefault(cache_id, CacheAttemptState())
        if entry.attempted:
            return entry  # No unlimited retry spam
        entry.attempted = True
        entry.rolls = list(perception_rolls)
        dc = int(decl["perception_dc"])
        if any(r >= dc for r in perception_rolls):
            entry.revealed = True
            pool = list(decl["gear_pool"])
            chosen = next((item for item in pool if item in party_needs), pool[0] if pool else None)
            entry.selected_item = chosen
            if not entry.collected:
                entry.collected = True
                self.state.party_gp += int(decl.get("gold_gp", 0))
                if chosen and chosen not in self.state.items:
                    self.state.items.append(chosen)
        return entry

    def export_schema13_payload(self) -> dict[str, Any]:
        validate_faction_ledger(
            self.state.k1_factions,
            factions=VASAN_FACTIONS,
            declarations=VASAN_KNOWLEDGE,
        )
        validate_travel_ledger(
            self.state.k3_travel,
            clock_specs=VASAN_K3_CLOCKS,
        )
        env = VasanSchema13Envelope(
            vasan_state=self.state,
            k1_factions=self.state.k1_factions,
            k3_travel=self.state.k3_travel,
        )
        return env.model_dump(mode="json")


# ---------------------------------------------------------------------------
# Slice 1 Session (2411, 1515, 2707, 2706, 2015, 1406)
# ---------------------------------------------------------------------------


class VasanSlice1Session(_BaseVasanSession):
    """Deterministic standalone world session for Vasan Slice 1 (L6→L8)."""

    @classmethod
    def create_new(
        cls,
        *,
        party_xp: int = 56_000,
        party_gp: int = 400,
        initial_rations: int = 6,
    ) -> VasanSlice1Session:
        catalog = load_catalog("blackmarsh_vasan_slice1", TEXT_ROOT, approved=True)
        fixture = read_yaml(SLICE1_FIXTURE_PATH)
        k1 = initialize_faction_ledger(
            VASAN_FACTIONS,
            VASAN_KNOWLEDGE,
            initially_known_factions={"faction.bm.vasans"},
        )
        k3 = initialize_travel_ledger(
            clocks=VASAN_K3_CLOCKS,
            large_forces={"force.bm.1406.egil_fleet": (150, "clock.bm.1406.sunrise_raid")},
            initial_rations_days=initial_rations,
            initial_water_days=initial_rations,
        )
        state = VasanWorldState(
            slice_id="blackmarsh_vasan_slice1",
            location="loc.bmv.ysby_harbor",
            party_xp=party_xp,
            party_gp=party_gp,
            quests={
                "quest.bmv.coastal_raiders": "offered",
                "quest.bmv.crab_hunt": "active",
            },
            k1_factions=k1,
            k3_travel=k3,
        )
        return cls(state, catalog=catalog, fixture=fixture)

    @classmethod
    def from_schema13_payload(cls, payload: dict[str, Any]) -> VasanSlice1Session:
        env = VasanSchema13Envelope.model_validate(payload)
        validate_faction_ledger(env.k1_factions, factions=VASAN_FACTIONS, declarations=VASAN_KNOWLEDGE)
        validate_travel_ledger(env.k3_travel, clock_specs=VASAN_K3_CLOCKS)
        env.vasan_state.k1_factions = env.k1_factions
        env.vasan_state.k3_travel = env.k3_travel
        catalog = load_catalog("blackmarsh_vasan_slice1", TEXT_ROOT, approved=True)
        fixture = read_yaml(SLICE1_FIXTURE_PATH)
        return cls(env.vasan_state, catalog=catalog, fixture=fixture)

    def talk_bjarni_ysby(self) -> dict[str, Any]:
        if self.state.location != "loc.bmv.ysby_harbor":
            raise ValueError("must_be_at_ysby_harbor")
        hear_rumor(
            self.state.k1_factions,
            knowledge_id="rumor.bm.08",
            declarations=VASAN_KNOWLEDGE,
            heard_from="actor.bmv.bjarni",
            current_round=self.state.elapsed_rounds,
        )
        self.state.facts.add("fact.bmv.ysby_briefed")
        if self.state.quests.get("quest.bmv.coastal_raiders") == "offered":
            self.state.quests["quest.bmv.coastal_raiders"] = "active"
        paid = self._claim_reward_once(
            "reward.bmv.ysby_briefing", SLICE1_REWARD_XP["reward.bmv.ysby_briefing"]
        )
        return {
            "dialogue": self.text("bmv1.bjarni.intro"),
            "rumor_08_status": self.state.k1_factions.knowledge["rumor.bm.08"].status,
            "xp_awarded": SLICE1_REWARD_XP["reward.bmv.ysby_briefing"] if paid else 0,
        }

    def tavis_shrine_service(
        self,
        action: Literal["briefing", "restore", "buy_scroll"],
        *,
        spell_id: str | None = None,
        buyer_class: str | None = None,
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.tavis_shrine":
            raise ValueError("must_be_at_tavis_shrine")

        if action == "briefing":
            if self.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "dormant":
                activate_clock(
                    self.state.k3_travel,
                    "clock.bm.1406.sunrise_raid",
                    current_round=self.state.elapsed_rounds,
                )
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.1406.egil_dawn_raid",
                declarations=VASAN_KNOWLEDGE,
                evidence_note="Rescued reef fishermen briefed by Tavis at 1515.",
                current_round=self.state.elapsed_rounds,
                witnessed=False,
                witnesses=("actor.bmv.tavis",),
            )
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.2015.supply_cove",
                declarations=VASAN_KNOWLEDGE,
                evidence_note="Tavis identified Egil's unfortified return-voyage supply cove at 2015.",
                current_round=self.state.elapsed_rounds,
                witnessed=False,
                witnesses=("actor.bmv.tavis",),
            )
            self.state.facts.add("fact.bmv.egil_fleet_sighted")
            self.state.signal_warned = True
            self.state.quests["quest.bmv.coastal_raiders"] = "active"
            paid = self._claim_reward_once(
                "reward.bmv.tavis_rescue_intel",
                SLICE1_REWARD_XP["reward.bmv.tavis_rescue_intel"],
                150,
            )
            return {
                "dialogue": self.text("bmv1.tavis.briefing"),
                "clock_status": self.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status,
                "xp_awarded": SLICE1_REWARD_XP["reward.bmv.tavis_rescue_intel"] if paid else 0,
            }

        if action == "restore":
            if self.state.party_gp < TAVIS_RESTORE_GP:
                raise ValueError(f"insufficient_gp:need={TAVIS_RESTORE_GP},have={self.state.party_gp}")
            self.state.party_gp -= TAVIS_RESTORE_GP
            return {"restored": True, "gp_spent": TAVIS_RESTORE_GP}

        if action == "buy_scroll":
            if not spell_id or spell_id not in TAVIS_SCROLL_STOCK:
                raise ValueError(f"unknown_tavis_scroll:{spell_id}")
            if not buyer_class or not _scroll_legal_for_class(buyer_class, spell_id):
                raise ValueError(f"scroll_class_ineligible:{buyer_class}:{spell_id}")
            qty = self.state.scroll_stock.get(spell_id, 0)
            if qty <= 0:
                raise ValueError(f"scroll_out_of_stock:{spell_id}")
            price = TAVIS_SCROLL_STOCK[spell_id][0]
            if self.state.party_gp < price:
                raise ValueError(f"insufficient_gp:need={price},have={self.state.party_gp}")
            self.state.party_gp -= price
            self.state.scroll_stock[spell_id] = qty - 1
            self.state.items.append(f"spell_scroll:{spell_id}")
            return {"scroll": f"spell_scroll:{spell_id}", "gp_spent": price}

        raise ValueError(f"unknown_tavis_action:{action}")

    def consult_kostbera_omen(
        self,
        omen_kind: Literal["red_tide_1406", "failing_heart_2704", "severed_seal_2505"],
        *,
        pay_with: Literal["rations", "gp"] = "rations",
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.kostbera_hut":
            raise ValueError("must_be_at_kostbera_hut")
        if pay_with == "rations":
            if self.state.k3_travel.supplies.rations_days < KOSTBERA_SUPPLY_RATIONS:
                raise ValueError("insufficient_rations_for_kostbera")
            self.state.k3_travel.supplies.rations_days -= KOSTBERA_SUPPLY_RATIONS
        elif pay_with == "gp":
            if self.state.party_gp < KOSTBERA_SUPPLY_GP:
                raise ValueError("insufficient_gp_for_kostbera")
            self.state.party_gp -= KOSTBERA_SUPPLY_GP
        else:
            raise ValueError(f"invalid_payment_kind:{pay_with}")

        if omen_kind == "red_tide_1406":
            if self.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "dormant":
                activate_clock(
                    self.state.k3_travel,
                    "clock.bm.1406.sunrise_raid",
                    current_round=self.state.elapsed_rounds,
                )
            self.state.facts.add("fact.bmv.egil_fleet_sighted")
            text_id = "bmv1.kostbera.omen_red_tide"
        elif omen_kind == "failing_heart_2704":
            if self.state.k3_travel.clocks["clock.bm.2704.daretop_succession"].status == "dormant":
                activate_clock(
                    self.state.k3_travel,
                    "clock.bm.2704.daretop_succession",
                    current_round=self.state.elapsed_rounds,
                )
            self.state.facts.add("fact.bmv.omen_kalfvald")
            text_id = "bmv1.kostbera.omen_failing_heart"
        else:
            self.state.signet_ring_located = True
            self.state.facts.add("fact.bmv.omen_signet")
            text_id = "bmv1.kostbera.omen_severed_seal"

        if omen_kind not in self.state.omens_read:
            self.state.omens_read.append(omen_kind)
        paid = self._claim_reward_once(
            "reward.bmv.kostbera_omens", SLICE1_REWARD_XP["reward.bmv.kostbera_omens"]
        )
        return {
            "omen_kind": omen_kind,
            "dialogue": self.text(text_id),
            "xp_awarded": SLICE1_REWARD_XP["reward.bmv.kostbera_omens"] if paid else 0,
        }

    def resolve_crab_island_trial(
        self,
        *,
        method: Literal["combat", "drive_off_sport"] = "combat",
        check_total: int | None = None,
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.crab_shoals":
            raise ValueError("must_be_at_crab_shoals")
        if self.state.quests.get("quest.bmv.crab_hunt") == "completed":
            raise ValueError("crab_trial_already_resolved")
        if method == "drive_off_sport":
            if check_total is None or check_total < 14:
                self.elapse_committed_rounds(10)
                return {"resolved": False, "reason": "athletics_dc14_missed"}
        elif method != "combat":
            raise ValueError(f"invalid_crab_method:{method}")

        self.state.quests["quest.bmv.crab_hunt"] = "completed"
        self.state.facts.add("fact.bmv.crab_shoals_cleared")
        self._claim_reward_once("reward.bmv.crab_shoals", SLICE1_REWARD_XP["reward.bmv.crab_shoals"], 300)
        apply_standing_delta(
            self.state.k1_factions,
            faction_id="faction.bm.vasans",
            delta=15,
            event_id="event.bmv.crab_sport_renown",
            current_round=self.state.elapsed_rounds,
            reason="2706 Giant Crab island trial renown among Vasan crews",
            factions=VASAN_FACTIONS,
        )
        return {"resolved": True, "method": method, "xp_awarded": SLICE1_REWARD_XP["reward.bmv.crab_shoals"]}

    def sabotage_or_clear_supply_cove(
        self,
        *,
        method: Literal["combat", "stealth_sabotage", "bluff_deter"] = "stealth_sabotage",
        check_total: int | None = None,
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.supply_cove":
            raise ValueError("must_be_at_supply_cove")
        if self.state.facts & {"fact.bmv.supply_cove_resolved"}:
            raise ValueError("supply_cove_already_resolved")

        if method in {"stealth_sabotage", "bluff_deter"}:
            if check_total is None or check_total < 14:
                self.elapse_committed_rounds(10)
                return {"resolved": False, "reason": f"{method}_dc14_failed"}
        elif method != "combat":
            raise ValueError(f"invalid_supply_cove_method:{method}")

        # Ensure sunrise clock activates upon engaging 2015 if not yet triggered
        sunrise = self.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"]
        if sunrise.status == "dormant":
            activate_clock(self.state.k3_travel, "clock.bm.1406.sunrise_raid", current_round=self.state.elapsed_rounds)

        self.state.supply_guards_broken = True
        self.state.provisions_burned = True
        self.state.facts.add("fact.bmv.supply_cove_resolved")
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bm.2015.supply_cove",
            declarations=VASAN_KNOWLEDGE,
            evidence_note=f"2015 supply cove disrupted via {method}.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        record_large_force_stage(
            self.state.k3_travel,
            force_id="force.bm.1406.egil_fleet",
            stage=EGIL_THREE_STAGE_FORCE[0],
            signal_warned=self.state.signal_warned,
        )
        # Sabotaging return-voyage stores delays Egil's sunrise launch window while preserving Schema-13 clock deadline.
        sunrise.elapsed_rounds = max(0, sunrise.elapsed_rounds - 1_800)
        self.state.sunrise_stall_rounds += 3_600
        if sunrise.status == "active":
            sunrise.status = "paused"
        self._claim_reward_once("reward.bmv.supply_cove", SLICE1_REWARD_XP["reward.bmv.supply_cove"], 250)
        return {
            "resolved": True,
            "method": method,
            "sunrise_stall_rounds": self.state.sunrise_stall_rounds,
            "sunrise_deadline_rounds": sunrise.deadline_rounds,
            "xp_awarded": SLICE1_REWARD_XP["reward.bmv.supply_cove"],
        }

    def resolve_egil_fleet_stage(
        self,
        stage: Literal["vanguard", "command"],
        *,
        method: Literal["combat", "holmgang_yield", "truce_withdrawal", "stealth_evade"] = "combat",
        duel_betrayed: bool = False,
        check_total: int | None = None,
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.egil_anchorage":
            raise ValueError("must_be_at_egil_anchorage")
        sunrise = self.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"]
        if sunrise.status == "dormant":
            activate_clock(self.state.k3_travel, "clock.bm.1406.sunrise_raid", current_round=self.state.elapsed_rounds)
        if sunrise.status == "expired":
            raise ValueError("egil_raid_already_executed_at_sunrise")

        force = self.state.k3_travel.large_forces["force.bm.1406.egil_fleet"]

        if stage == "vanguard":
            if EGIL_THREE_STAGE_FORCE[1].stage_id in force.completed_stages:
                raise ValueError("egil_vanguard_already_resolved")
            if method == "stealth_evade" and (check_total is None or check_total < 15):
                self.elapse_committed_rounds(10)
                return {"resolved": False, "reason": "stealth_dc15_failed"}
            record_large_force_stage(
                self.state.k3_travel,
                force_id="force.bm.1406.egil_fleet",
                stage=EGIL_THREE_STAGE_FORCE[1],
                signal_warned=self.state.signal_warned,
            )
            self._claim_reward_once(
                "reward.bmv.egil_fleet_stage2", SLICE1_REWARD_XP["reward.bmv.egil_fleet_stage2"]
            )
            profile = compute_egil_raid_modifiers(
                supply_guards_broken=self.state.supply_guards_broken,
                provisions_burned=self.state.provisions_burned,
                signal_warned=self.state.signal_warned,
            )
            return {
                "resolved": True,
                "stage": "vanguard",
                "raid_profile": profile.model_dump(),
                "xp_awarded": SLICE1_REWARD_XP["reward.bmv.egil_fleet_stage2"],
            }

        # Stage 3: Command confrontation with Egil Longhair (Ftr8)
        if EGIL_THREE_STAGE_FORCE[2].stage_id in force.completed_stages:
            raise ValueError("egil_command_already_resolved")
        if method == "truce_withdrawal":
            if not (self.state.supply_guards_broken and self.state.signal_warned):
                raise ValueError("truce_requires_sabotaged_2015_and_coastal_warning")
            self.state.egil_truced = True
            self.state.egil_alive = True
        elif method == "holmgang_yield":
            yld = check_holmgang_yield(
                EGIL_LONGHAIR,
                hp=int(EGIL_LONGHAIR.hp * 0.20),
                hp_max=EGIL_LONGHAIR.hp,
                mode="holmgang",
                betrayed=duel_betrayed,
            )
            if yld.yielded:
                self.state.egil_yielded = True
                self.state.egil_alive = True
            else:
                self.state.egil_alive = False
        elif method == "combat":
            self.state.egil_alive = False
        else:
            raise ValueError(f"invalid_egil_command_method:{method}")

        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bm.1406.egil_dawn_raid",
            declarations=VASAN_KNOWLEDGE,
            evidence_note=f"1406 Egil Longhair resolved via {method}.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        record_large_force_stage(
            self.state.k3_travel,
            force_id="force.bm.1406.egil_fleet",
            stage=EGIL_THREE_STAGE_FORCE[2],
            signal_warned=self.state.signal_warned,
        )
        self.state.sunrise_stall_rounds = 0
        if sunrise.status != "resolved":
            resolve_clock(self.state.k3_travel, "clock.bm.1406.sunrise_raid", outcome=method)
        self.state.quests["quest.bmv.coastal_raiders"] = "broken"
        self.state.facts.add("fact.bmv.egil_fleet_broken")
        self._claim_reward_once(
            "reward.bmv.egil_command", SLICE1_REWARD_XP["reward.bmv.egil_command"], 500
        )
        file_witness_report(
            self.state.k1_factions,
            VASAN_WITNESS_REPORTS["report.bmv.egil_raid_thwarted"],
            factions=VASAN_FACTIONS,
            declarations=VASAN_KNOWLEDGE,
            current_round=self.state.elapsed_rounds,
        )
        return {
            "resolved": True,
            "stage": "command",
            "method": method,
            "egil_alive": self.state.egil_alive,
            "ending_text": self.text("bmv1.ending.fleet_broken"),
            "xp_awarded": SLICE1_REWARD_XP["reward.bmv.egil_command"],
        }


# ---------------------------------------------------------------------------
# Slice 2 Session (2505 Castle Taldane, 2509 Gamla, 2704 Daretop, 0913 Hook)
# ---------------------------------------------------------------------------


class VasanSlice2Session(_BaseVasanSession):
    """Deterministic standalone world session for Vasan Slice 2 (L8→L10)."""

    @classmethod
    def create_standalone(
        cls,
        *,
        party_xp: int = 136_000,  # L8 floor (34,000 * 4)
        party_gp: int = 1_500,
    ) -> VasanSlice2Session:
        catalog = load_catalog("blackmarsh_vasan_slice2", TEXT_ROOT, approved=True)
        fixture = read_yaml(SLICE2_FIXTURE_PATH)
        k1 = initialize_faction_ledger(
            VASAN_FACTIONS,
            VASAN_KNOWLEDGE,
            initially_known_factions={"faction.bm.vasans"},
        )
        k3 = initialize_travel_ledger(
            clocks=VASAN_K3_CLOCKS,
            initial_rations_days=8,
            initial_water_days=8,
        )
        state = VasanWorldState(
            slice_id="blackmarsh_vasan_slice2",
            location="loc.bmv.taldane_hall",
            party_xp=party_xp,
            party_gp=party_gp,
            quests={
                "quest.bmv.signet_ring": "rumored",
                "quest.bmv.vasan_succession": "active",
            },
            k1_factions=k1,
            k3_travel=k3,
        )
        return cls(state, catalog=catalog, fixture=fixture)

    @classmethod
    def from_slice1_snapshot(cls, slice1_payload: dict[str, Any]) -> VasanSlice2Session:
        """Carry exact party XP, gp, K1 standings, K3 logs/supplies, and Slice 1 outcomes into Slice 2."""
        env = VasanSchema13Envelope.model_validate(slice1_payload)
        state = deepcopy(env.vasan_state)
        state.slice_id = "blackmarsh_vasan_slice2"
        state.location = "loc.bmv.gamla_thingstead" if state.location == "loc.bmv.ysby_harbor" else "loc.bmv.taldane_hall"
        state.quests.setdefault("quest.bmv.signet_ring", "rumored")
        state.quests.setdefault("quest.bmv.vasan_succession", "active")
        state.k1_factions = env.k1_factions
        state.k3_travel = env.k3_travel
        catalog = load_catalog("blackmarsh_vasan_slice2", TEXT_ROOT, approved=True)
        fixture = read_yaml(SLICE2_FIXTURE_PATH)
        return cls(state, catalog=catalog, fixture=fixture)

    @classmethod
    def from_schema13_payload(cls, payload: dict[str, Any]) -> VasanSlice2Session:
        env = VasanSchema13Envelope.model_validate(payload)
        validate_faction_ledger(env.k1_factions, factions=VASAN_FACTIONS, declarations=VASAN_KNOWLEDGE)
        validate_travel_ledger(env.k3_travel, clock_specs=VASAN_K3_CLOCKS)
        env.vasan_state.k1_factions = env.k1_factions
        env.vasan_state.k3_travel = env.k3_travel
        catalog = load_catalog("blackmarsh_vasan_slice2", TEXT_ROOT, approved=True)
        fixture = read_yaml(SLICE2_FIXTURE_PATH)
        return cls(env.vasan_state, catalog=catalog, fixture=fixture)

    def resolve_signet_ring_hook(
        self,
        action: Literal["inquire", "redeem", "skip_archive_inquiry"],
        *,
        persuasion_total: int | None = None,
    ) -> dict[str, Any]:
        """Resolve Grill Q2 optional 0913 jeweler signet-ring lead (or skip via Taldane archive)."""
        if action == "inquire":
            self.state.signet_ring_located = True
            self.state.quests["quest.bmv.signet_ring"] = "located_0913"
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.2505.signet_at_jeweler",
                declarations=VASAN_KNOWLEDGE,
                evidence_note="Confirmed Ragnar's severed royal seal rests in Castle Blackmarsh (0913).",
                current_round=self.state.elapsed_rounds,
                witnessed=False,
            )
            return {"hook": CASTLE_BLACKMARSH_SIGNET_HOOK.model_dump(), "located": True}

        if action == "redeem":
            if self.state.signet_ring_recovered:
                raise ValueError("signet_ring_already_recovered")
            price = (
                CASTLE_BLACKMARSH_SIGNET_HOOK.persuasion_price_gp
                if (persuasion_total is not None and persuasion_total >= CASTLE_BLACKMARSH_SIGNET_HOOK.persuasion_dc)
                else CASTLE_BLACKMARSH_SIGNET_HOOK.base_price_gp
            )
            if self.state.party_gp < price:
                raise ValueError(f"insufficient_gp:need={price},have={self.state.party_gp}")
            self.state.party_gp -= price
            self.state.signet_ring_located = True
            self.state.signet_ring_recovered = True
            self.state.facts.add("fact.bmv.signet_recovered")
            if "item.bmv.ragnar_signet_ring" not in self.state.items:
                self.state.items.append("item.bmv.ragnar_signet_ring")
            self.state.quests["quest.bmv.signet_ring"] = "recovered"
            paid = self._claim_reward_once(
                "reward.bmv.signet_inquiry", SLICE2_REWARD_XP["reward.bmv.signet_inquiry"]
            )
            return {
                "recovered": True,
                "gp_spent": price,
                "xp_awarded": SLICE2_REWARD_XP["reward.bmv.signet_inquiry"] if paid else 0,
            }

        if action == "skip_archive_inquiry":
            if self.state.location != "loc.bmv.taldane_hall":
                raise ValueError("must_be_at_taldane_for_archive_inquiry")
            self.state.quests["quest.bmv.signet_ring"] = "skipped"
            paid = self._claim_reward_once(
                "reward.bmv.signet_inquiry", SLICE2_REWARD_XP["reward.bmv.signet_inquiry"]
            )
            return {
                "recovered": False,
                "skipped": True,
                "xp_awarded": SLICE2_REWARD_XP["reward.bmv.signet_inquiry"] if paid else 0,
            }

        raise ValueError(f"unknown_signet_action:{action}")

    def taldane_ragnar_audience(
        self,
        *,
        action: Literal["deliver_signet", "parley", "holmgang_yield", "combat"],
        betrayed: bool = False,
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.taldane_hall":
            raise ValueError("must_be_at_taldane_hall")
        if not self.state.ragnar_alive:
            raise ValueError("ragnar_already_dead")

        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="rumor.bm.08",
            declarations=VASAN_KNOWLEDGE,
            evidence_note="Direct audience at Castle Taldane (2505).",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
            witnesses=("actor.bmv.ragnar",),
        )

        if action == "deliver_signet":
            if "item.bmv.ragnar_signet_ring" not in self.state.items or self.state.signet_ring_delivered:
                raise ValueError("missing_or_already_delivered_signet_ring")
            self.state.items.remove("item.bmv.ragnar_signet_ring")
            self.state.signet_ring_delivered = True
            self.state.ragnar_sober = True
            self.state.quests["quest.bmv.signet_ring"] = "delivered"
            self.state.facts.add("fact.bmv.ragnar_sobered")
            apply_standing_delta(
                self.state.k1_factions,
                faction_id="faction.bm.vasans",
                delta=15,
                event_id="event.bmv.ragnar_signet_restored",
                current_round=self.state.elapsed_rounds,
                reason="King Ragnar rallied by return of royal signet ring",
                factions=VASAN_FACTIONS,
            )
            dialogue = self.text("bmv2.ragnar.rallied")
        elif action == "parley":
            dialogue = self.text("bmv2.ragnar.rallied" if self.state.ragnar_sober else "bmv2.ragnar.drunk")
        elif action == "holmgang_yield":
            yld = check_holmgang_yield(
                KING_RAGNAR,
                hp=int(KING_RAGNAR.hp * 0.20),
                hp_max=KING_RAGNAR.hp,
                mode="holmgang",
                betrayed=betrayed,
            )
            if yld.yielded:
                self.state.ragnar_yielded = True
                self.state.ragnar_alive = True
            else:
                self.state.ragnar_alive = False
            if self.state.ragnar_alive:
                dialogue = self.text("bmv2.ragnar.rallied" if self.state.ragnar_sober else "bmv2.ragnar.drunk")
            else:
                dialogue = self.text("bmv2.ragnar.slain")
        elif action == "combat":
            self.state.ragnar_alive = False
            dialogue = self.text("bmv2.ragnar.slain")
        else:
            raise ValueError(f"unknown_taldane_action:{action}")

        paid = self._claim_reward_once(
            "reward.bmv.taldane_audience", SLICE2_REWARD_XP["reward.bmv.taldane_audience"], 300
        )
        return {
            "action": action,
            "ragnar_alive": self.state.ragnar_alive,
            "ragnar_sober": self.state.ragnar_sober,
            "ragnar_yielded": self.state.ragnar_yielded,
            "dialogue": dialogue,
            "xp_awarded": SLICE2_REWARD_XP["reward.bmv.taldane_audience"] if paid else 0,
        }

    def resolve_daretop_crisis(
        self,
        *,
        action: Literal[
            "stabilize_kalfvald",
            "back_hamdir",
            "duel_hamdir_yield",
            "duel_hamdir_lethal",
            "broker_daretop_compact",
        ],
        check_total: int | None = None,
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.daretop_hall":
            raise ValueError("must_be_at_daretop_hall")
        clock = self.state.k3_travel.clocks["clock.bm.2704.daretop_succession"]
        if clock.status == "dormant":
            activate_clock(self.state.k3_travel, "clock.bm.2704.daretop_succession", current_round=self.state.elapsed_rounds)
        if "fact.bmv.daretop_settled" in self.state.facts:
            raise ValueError("daretop_crisis_already_settled")

        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bm.2704.kalfvald_crisis",
            declarations=VASAN_KNOWLEDGE,
            evidence_note="Visited Daretop hall and witnessed Kalfvald/Hamdir succession dispute.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )

        if action == "stabilize_kalfvald":
            if not self.state.kalfvald_alive:
                raise ValueError("kalfvald_already_deceased_from_expired_clock")
            if check_total is not None and check_total < 14:
                self.elapse_committed_rounds(10)
                return {"resolved": False, "reason": "medicine_or_persuasion_dc14_missed"}
            self.state.kalfvald_stabilized = True
            self.state.grain_pledge = "taldane"
        elif action == "back_hamdir":
            self.state.hamdir_loyal_to_ragnar = False
            self.state.grain_pledge = "gamla"
        elif action == "duel_hamdir_yield":
            yld = check_holmgang_yield(HAMDIR, hp=20, hp_max=HAMDIR.hp, mode="holmgang")
            assert yld.yielded
            self.state.hamdir_yielded = True
            self.state.hamdir_alive = True
            self.state.grain_pledge = "taldane" if self.state.kalfvald_alive else "neutral"
        elif action == "duel_hamdir_lethal":
            self.state.hamdir_alive = False
            self.state.grain_pledge = "taldane" if self.state.kalfvald_alive else "neutral"
        elif action == "broker_daretop_compact":
            if check_total is not None and check_total < 14:
                self.elapse_committed_rounds(10)
                return {"resolved": False, "reason": "persuasion_dc14_missed"}
            if self.state.kalfvald_alive:
                self.state.kalfvald_stabilized = True
            self.state.grain_pledge = "accord"
        else:
            raise ValueError(f"unknown_daretop_action:{action}")

        if clock.status == "active":
            resolve_clock(self.state.k3_travel, "clock.bm.2704.daretop_succession", outcome=action)
        self.state.facts.add("fact.bmv.daretop_settled")
        self._claim_reward_once(
            "reward.bmv.daretop_grain_crisis", SLICE2_REWARD_XP["reward.bmv.daretop_grain_crisis"], 450
        )
        return {
            "resolved": True,
            "action": action,
            "kalfvald_alive": self.state.kalfvald_alive,
            "hamdir_alive": self.state.hamdir_alive,
            "grain_pledge": self.state.grain_pledge,
            "xp_awarded": SLICE2_REWARD_XP["reward.bmv.daretop_grain_crisis"],
        }

    def resolve_gamla_reckoning(
        self,
        *,
        action: Literal["holmgang_yield", "combat", "thingstead_parley"],
        check_total: int | None = None,
        betrayed: bool = False,
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.gamla_thingstead":
            raise ValueError("must_be_at_gamla_thingstead")
        if not self.state.yngvar_alive:
            raise ValueError("yngvar_already_dead")
        if "fact.bmv.gamla_reckoned" in self.state.facts:
            raise ValueError("gamla_already_reckoned")

        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="rumor.bm.08",
            declarations=VASAN_KNOWLEDGE,
            evidence_note="Confronted Chief Yngvar at Gamla Thingstead (2509).",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
            witnesses=("actor.bmv.yngvar",),
        )

        if action == "thingstead_parley":
            has_leverage = (
                self.state.grain_pledge in {"taldane", "accord", "gamla"}
                or "fact.bmv.egil_fleet_broken" in self.state.facts
                or self.state.ragnar_sober
            )
            if not has_leverage:
                raise ValueError("parley_requires_daretop_egil_or_signet_leverage")
            if check_total is not None and check_total < 15:
                self.elapse_committed_rounds(10)
                return {"resolved": False, "reason": "persuasion_dc15_missed"}
        elif action == "holmgang_yield":
            yld = check_holmgang_yield(
                CHIEF_YNGVAR,
                hp=40,
                hp_max=CHIEF_YNGVAR.hp,
                mode="holmgang",
                betrayed=betrayed,
            )
            if yld.yielded:
                self.state.yngvar_yielded = True
                self.state.yngvar_alive = True
            else:
                self.state.yngvar_alive = False
        elif action == "combat":
            self.state.yngvar_alive = False
        else:
            raise ValueError(f"unknown_gamla_action:{action}")

        self.state.facts.add("fact.bmv.gamla_reckoned")
        self._claim_reward_once(
            "reward.bmv.gamla_reckoning", SLICE2_REWARD_XP["reward.bmv.gamla_reckoning"], 600
        )
        return {
            "resolved": True,
            "action": action,
            "yngvar_alive": self.state.yngvar_alive,
            "yngvar_yielded": self.state.yngvar_yielded,
            "xp_awarded": SLICE2_REWARD_XP["reward.bmv.gamla_reckoning"],
        }

    def settle_vasan_succession(
        self,
        outcome: Literal["ragnar_retained", "yngvar_ascendant", "daretop_accord", "contested_standoff"],
        *,
        report_to_rangers: bool = False,
    ) -> dict[str, Any]:
        if self.state.location != "loc.bmv.thingstead_council":
            raise ValueError("must_be_at_thingstead_council")
        if self.state.succession_outcome != "unresolved":
            raise ValueError("vasan_succession_already_settled")

        # Validate political outcome matches durable NPC state
        if outcome == "ragnar_retained" and not self.state.ragnar_alive:
            raise ValueError("cannot_retain_deceased_ragnar")
        if outcome == "yngvar_ascendant" and not self.state.yngvar_alive:
            raise ValueError("cannot_crown_deceased_yngvar")
        if outcome == "daretop_accord":
            if not (self.state.ragnar_alive and self.state.yngvar_alive):
                raise ValueError("daretop_accord_requires_both_claimants_alive")
            if self.state.grain_pledge not in {"accord", "taldane", "neutral"}:
                raise ValueError("daretop_accord_requires_non_rebellion_grain_stance")

        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="rumor.bm.08",
            declarations=VASAN_KNOWLEDGE,
            evidence_note=f"Vasan succession resolved as {outcome}.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )

        self.state.succession_outcome = outcome
        self.state.quests["quest.bmv.vasan_succession"] = outcome
        self.state.facts.add(f"fact.bmv.outcome.{outcome}")

        xp = 18_000 if outcome == "contested_standoff" else SLICE2_REWARD_XP["reward.bmv.succession_settlement"]
        gp = 350 if outcome == "contested_standoff" else 850
        self._claim_reward_once("reward.bmv.succession_settlement", xp, gp)

        file_witness_report(
            self.state.k1_factions,
            VASAN_WITNESS_REPORTS["report.bmv.vasan_succession_taldane"],
            factions=VASAN_FACTIONS,
            declarations=VASAN_KNOWLEDGE,
            current_round=self.state.elapsed_rounds,
        )
        if report_to_rangers:
            file_witness_report(
                self.state.k1_factions,
                VASAN_WITNESS_REPORTS["report.bmv.vasan_succession_rangers"],
                factions=VASAN_FACTIONS,
                declarations=VASAN_KNOWLEDGE,
                current_round=self.state.elapsed_rounds,
            )

        ending_id = succession_ending_id(self.state)
        return {
            "outcome": outcome,
            "ending_text": self.text(ending_id),
            "party_xp": self.state.party_xp,
            "party_level": self.state.current_party_level(),
            "xp_awarded": xp,
            "gp_awarded": gp,
        }
