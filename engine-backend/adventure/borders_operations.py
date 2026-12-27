"""Standalone deterministic backend operations & session runtime for Blackmarsh Borders Slice 1.

Integrates `adventure/k1_factions.py`, `adventure/k3_travel.py`,
`srd/creatures_borders.py`, and reviewed `content/text/blackmarsh_borders.yaml`
against `engine-backend/adventure/fixtures/development/blackmarsh_borders_slice1.yaml`
without modifying any shared campaign/district/visualizer files.

Source: Blackmarsh by Robert S. Conley (2011, CC BY 4.0) — 0407, 0702, 0912, 1113.
Rules: `rules/SRD_CC_v5.2.pdf` (Troll p. 330, Warrior Veteran p. 334, Scout p. 319,
Bandit p. 258, Camp Spells pp. 107/120/137/159/169); see `NOTICE`.
"""
from __future__ import annotations

from functools import lru_cache
import json
import random
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.k1_factions import (
    BLACKMARSH_ALL_FACTIONS,
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_BORDERS_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    FactionLedgerState,
    ReportStance,
    WitnessReportSpec,
    adjusted_service_cost_gp,
    apply_standing_delta,
    file_witness_report,
    has_standing_at_least,
    hear_rumor,
    initialize_faction_ledger,
    is_rumor_refuted,
    refute_rumor,
    validate_faction_ledger,
    verify_knowledge,
)
from adventure.k3_travel import (
    BLACKMARSH_ALL_CLOCKS,
    BLACKMARSH_BORDERS_ALL_LEGS,
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_BORDERS_SLICE1_LEGS,
    BLACKMARSH_BORDERS_SLICE2_LEGS,
    SIGRUN_THREE_STAGE_FORCE,
    CampRestOutcome,
    LargeForceState,
    TravelLedgerState,
    TravelLegReceipt,
    activate_clock,
    advance_clocks_and_signals,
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
from adventure.loader import load_catalog_fast as load_catalog, read_yaml_fast as read_yaml
from adventure.text_assets import TEXT_ROOT, TextCatalog
from srd.creatures_borders import (
    BLACK_PUDDING,
    OCHRE_JELLY,
    TROLL,
    BordersBlock,
    CorrodedArmorState,
    CorrodedWeaponState,
    TrollCombatTracker,
    mend_corroded_armor,
    mend_corroded_weapon,
    record_troll_damage,
    resolve as resolve_border_creature,
    resolve_corrosive_form_melee_hit,
    resolve_dissolving_pseudopod_armor,
    resolve_ooze_split,
    resolve_troll_loathsome_limbs,
    resolve_troll_start_of_turn,
)

SLICE1_FIXTURE_PATH = (
    Path(__file__).resolve().parent
    / "fixtures"
    / "development"
    / "blackmarsh_borders_slice1.yaml"
)
SLICE2_FIXTURE_PATH = (
    Path(__file__).resolve().parent
    / "fixtures"
    / "development"
    / "blackmarsh_borders_slice2.yaml"
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TextRef(_Strict):
    text_id: str = Field(min_length=1)


class SiteDecl(_Strict):
    id: str
    source_key: str
    hex: str
    fortified_rest: bool


class LocationDecl(_Strict):
    id: str
    site: str
    name: TextRef
    description: TextRef
    relayed_description: TextRef | None = None
    cleared_description: TextRef | None = None
    fortified: bool = False
    local_exits: list[str] = Field(default_factory=list)


class CombatantDecl(_Strict):
    actor: str
    srd_ref: str
    recoverable_gear: list[str] = Field(default_factory=list)


class EncounterDecl(_Strict):
    id: str
    location: str
    reward_event: str
    xp_combat: int = Field(ge=0)
    xp_driven_off: int | None = None
    xp_deterred: int | None = None
    combatants: list[CombatantDecl] = Field(min_length=1)


class CacheDecl(_Strict):
    id: str
    location: str
    perception_dc: int = Field(ge=1)
    found_message: TextRef
    gear_pool: list[str] = Field(min_length=1)


class DocumentDecl(_Strict):
    id: str
    location: str
    text: TextRef


class StoreOfferDecl(_Strict):
    id: str
    item: str
    rations_days: int = Field(default=0, ge=0)
    water_days: int = Field(default=0, ge=0)
    base_gp: int = Field(ge=1)


class DoranStoreDecl(_Strict):
    faction_id: str
    location: str
    offers: list[StoreOfferDecl] = Field(min_length=1)


class Slice1Fixture(_Strict):
    schema_version: Literal[1]
    profile: Literal["borders-slice1-dev-v1"]
    id: Literal["blackmarsh_borders_slice1"]
    campaign: Literal["blackmarsh"]
    package_version: int = Field(ge=1)
    optional_entry: bool = True
    entry_level_band: list[int] = Field(min_length=2, max_length=2)
    text_catalog: str
    title: TextRef
    sites: list[SiteDecl]
    locations: list[LocationDecl]
    travel_legs: list[str]
    encounters: list[EncounterDecl]
    caches: list[CacheDecl]
    documents: list[DocumentDecl]
    doran_store: DoranStoreDecl
    rewards: dict[str, dict[str, dict[str, int]]]
    reward_review: dict[str, Any]


@lru_cache(maxsize=4)
def load_slice1_fixture(
    path: Path = SLICE1_FIXTURE_PATH,
    *,
    text_root: Path = TEXT_ROOT,
) -> tuple[Slice1Fixture, TextCatalog]:
    """Load and strictly validate Slice 1 YAML, approved text IDs, and SRD 5.2 refs."""
    fixture = Slice1Fixture.model_validate(read_yaml(path))
    catalog = load_catalog(fixture.text_catalog, text_root, approved=True)
    text_ids = {asset.id for asset in catalog.assets}

    def require_text(ref: TextRef | None) -> None:
        if ref is not None and ref.text_id not in text_ids:
            raise ValueError(f"missing_slice1_text_id:{ref.text_id}")

    require_text(fixture.title)
    loc_ids = {loc.id for loc in fixture.locations}
    for loc in fixture.locations:
        require_text(loc.name)
        require_text(loc.description)
        require_text(loc.relayed_description)
        require_text(loc.cleared_description)
        for ex in loc.local_exits:
            if ex not in loc_ids:
                raise ValueError(f"unknown_local_exit:{loc.id}->{ex}")
    for leg_id in fixture.travel_legs:
        if leg_id not in BLACKMARSH_BORDERS_SLICE1_LEGS:
            raise ValueError(f"unknown_travel_leg:{leg_id}")
    for enc in fixture.encounters:
        if enc.location not in loc_ids:
            raise ValueError(f"unknown_encounter_location:{enc.id}")
        for combatant in enc.combatants:
            # Strict SRD 5.2 resolution: fails loudly on any unpinned creature name.
            resolve_border_creature(combatant.srd_ref)
    for cache in fixture.caches:
        require_text(cache.found_message)
    for doc in fixture.documents:
        require_text(doc.text)
    return fixture, catalog


# ---------------------------------------------------------------------------
# Durable Slice 1 Development Session State (Schema-13 compatible)
# ---------------------------------------------------------------------------


class BordersSlice1State(_Strict):
    location: str = "loc.bm.harbor"
    elapsed_rounds: int = Field(default=0, ge=0)
    party_gp: int = Field(default=100, ge=0)
    party_xp: int = Field(default=0, ge=0)
    party_size: int = Field(default=4, ge=1, le=4)
    quests: dict[str, str] = Field(
        default_factory=lambda: {
            "quest.bmb1.caravan_smoke": "offered",
            "quest.bmb1.signal_watch": "offered",
            "quest.bmb1.causari_inquiry": "unheard",
        }
    )
    encounters: dict[str, Literal["unresolved", "combat", "driven_off", "deterred"]] = Field(
        default_factory=lambda: {
            "encounter.bmb1.troll_wagon_pack": "unresolved",
            "encounter.bmb1.troll_prowlers": "unresolved",
            "encounter.bmb1.troll_carrion_pair": "unresolved",
            "encounter.bmb1.shore_scouts": "unresolved",
        }
    )
    claimed_rewards: dict[str, str] = Field(default_factory=dict)
    inventory: list[str] = Field(default_factory=list)
    salvage_pool: dict[str, list[str]] = Field(default_factory=dict)
    flags: dict[str, bool] = Field(default_factory=dict)
    cache_attempted: dict[str, bool] = Field(default_factory=dict)
    cache_revealed: dict[str, bool] = Field(default_factory=dict)
    cache_collected: dict[str, bool] = Field(default_factory=dict)
    k1_factions: FactionLedgerState = Field(default_factory=FactionLedgerState)
    k3_travel: TravelLedgerState = Field(default_factory=TravelLedgerState)


class BordersSlice1Session:
    """Deterministic Slice 1 backend session exercising K1, K3, SRD 5.2 Trolls & text catalog."""

    def __init__(
        self,
        *,
        fixture: Slice1Fixture | None = None,
        catalog: TextCatalog | None = None,
        state: BordersSlice1State | None = None,
        units: dict[str, Any] | None = None,
        party_gp: int = 100,
        party_size: int = 4,
        seed: int = 42,
    ) -> None:
        if fixture is None or catalog is None:
            fixture, catalog = load_slice1_fixture()
        self.fixture = fixture
        self.catalog = catalog
        self.texts = {asset.id: asset.text for asset in catalog.assets}
        self.locations = {loc.id: loc for loc in fixture.locations}
        self.encounters_by_id = {enc.id: enc for enc in fixture.encounters}
        self.caches_by_id = {c.id: c for c in fixture.caches}
        self.docs_by_id = {d.id: d for d in fixture.documents}
        self.rng = random.Random(seed)
        self.units: dict[str, Any] = units if units is not None else {}

        if state is not None:
            self.state = state
        else:
            self.state = BordersSlice1State(
                party_gp=party_gp,
                party_size=party_size,
                k1_factions=initialize_faction_ledger(
                    BLACKMARSH_FACTIONS,
                    BLACKMARSH_BORDERS_KNOWLEDGE,
                    initially_known_factions={
                        "faction.bm.rangers",
                        "faction.bm.greywood_court",
                        "faction.bm.temple_thor",
                    },
                ),
                k3_travel=initialize_travel_ledger(
                    clocks=BLACKMARSH_BORDERS_CLOCKS,
                    signals=BLACKMARSH_BORDERS_SIGNALS,
                    large_forces={"force.bm.0107.sigrun": (115, "clock.bm.0107.sigrun_march")},
                    initial_rations_days=6,
                    initial_water_days=6,
                ),
            )

    # ------------------------------------------------------------------
    # Serialization & Schema-13 validation
    # ------------------------------------------------------------------

    def dump_snapshot_json(self) -> str:
        return json.dumps(self.state.model_dump(mode="json"), sort_keys=True)

    @classmethod
    def from_snapshot_json(cls, raw: str, *, units: dict[str, Any] | None = None, seed: int = 42) -> BordersSlice1Session:
        state = BordersSlice1State.model_validate_json(raw)
        validate_faction_ledger(
            state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
        )
        validate_travel_ledger(
            state.k3_travel,
            clock_specs=BLACKMARSH_ALL_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
        )
        return cls(state=state, units=units, seed=seed)

    # ------------------------------------------------------------------
    # Presentation & movement
    # ------------------------------------------------------------------

    def current_description(self) -> str:
        loc = self.locations[self.state.location]
        if (
            loc.id == "loc.bmb1.signal_tower"
            and loc.relayed_description is not None
            and self.state.k3_travel.signals["signal.bm.0912.south_tower"].status == "relayed"
        ):
            return self.texts[loc.relayed_description.text_id]
        if (
            loc.id == "loc.bmb1.caravan_wagons"
            and loc.cleared_description is not None
            and self.state.encounters["encounter.bmb1.troll_wagon_pack"] != "unresolved"
        ):
            return self.texts[loc.cleared_description.text_id]
        if (
            loc.id == "loc.bmb1.caravan_hollow"
            and loc.cleared_description is not None
            and self.state.encounters["encounter.bmb1.troll_prowlers"] != "unresolved"
            and self.state.encounters["encounter.bmb1.troll_carrion_pair"] != "unresolved"
        ):
            return self.texts[loc.cleared_description.text_id]
        return self.texts[loc.description.text_id]

    def move_local(self, destination: str) -> None:
        loc = self.locations[self.state.location]
        if destination not in loc.local_exits:
            raise ValueError(f"no_local_exit:{self.state.location}->{destination}")
        if destination == "loc.bmb1.caravan_hollow" and self.state.encounters["encounter.bmb1.troll_wagon_pack"] == "unresolved":
            raise ValueError("wagons_must_be_cleared_before_hollow")
        self.state.location = destination
        self.state.elapsed_rounds += 10
        advance_clocks_and_signals(
            self.state.k3_travel,
            delta_rounds=10,
            new_current_round=self.state.elapsed_rounds,
            clock_specs=BLACKMARSH_ALL_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
        )

    def travel_regional(self, leg_id: str, *, reverse: bool = False, scouting_succeeded: bool = False) -> TravelLegReceipt:
        base = BLACKMARSH_BORDERS_SLICE1_LEGS[leg_id]
        spec = base.model_copy(
            update={"origin": base.destination, "destination": base.origin}
        ) if reverse else base
        if self.state.location != spec.origin:
            raise ValueError(f"not_at_leg_origin:at={self.state.location},need={spec.origin}")
        # Cordial+ Ranger standing grants automatic scouting advantage toward 0702!
        auto_scout = scouting_succeeded or (
            leg_id == "leg.bm.0407_to_0702"
            and not reverse
            and self.state.flags.get("ranger_scout_markers", False)
        )
        receipt, new_round = execute_travel_leg(
            self.state.k3_travel,
            spec,
            current_round=self.state.elapsed_rounds,
            units=self.units,
            party_size=self.state.party_size,
            party_gp=self.state.party_gp,
            clock_specs=BLACKMARSH_ALL_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
            rng=self.rng,
            hero_ids=list(self.units.keys()),
            scouting_check_succeeded=auto_scout,
        )
        self.state.party_gp -= receipt.charter_gp_spent
        self.state.elapsed_rounds = new_round
        self.state.location = spec.destination
        if spec.destination == "loc.bmb1.caravan_ridge":
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.0702.troll_smoke",
                declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                evidence_note="Sighted two-mile troll cooking smoke from Smoke-Watched Ridge.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
        return receipt

    # ------------------------------------------------------------------
    # K3 Wilderness Camping & Doran's Quartermaster Store
    # ------------------------------------------------------------------

    def camp_rest(
        self,
        rest_kind: Literal["short", "long"],
        *,
        interrupt_chance_pct: int = 25,
        watch_perception_succeeded: bool = False,
    ) -> CampRestOutcome:
        loc = self.locations[self.state.location]
        outcome, new_round = resolve_wilderness_camp(
            self.state.k3_travel,
            location_id=loc.id,
            rest_kind=rest_kind,
            fortified=loc.fortified,
            current_round=self.state.elapsed_rounds,
            units=self.units,
            party_size=self.state.party_size,
            clock_specs=BLACKMARSH_ALL_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
            interrupt_chance_pct=0 if loc.fortified else interrupt_chance_pct,
            interrupt_encounter_id=None if loc.fortified else "encounter.bmb1.night_prowler",
            watch_perception_succeeded=watch_perception_succeeded,
            hero_ids=list(self.units.keys()),
            rng=self.rng,
        )
        self.state.elapsed_rounds = new_round
        return outcome

    def cast_create_food_and_water(self) -> None:
        register_create_food_and_water(self.state.k3_travel, current_round=self.state.elapsed_rounds)

    def buy_from_doran(self, offer_id: str) -> int:
        store = self.fixture.doran_store
        if self.state.location != store.location:
            raise ValueError("not_at_doran_store")
        offer = next((o for o in store.offers if o.id == offer_id), None)
        if offer is None:
            raise ValueError(f"unknown_store_offer:{offer_id}")
        price = adjusted_service_cost_gp(self.state.k1_factions, store.faction_id, offer.base_gp)
        if self.state.party_gp < price:
            raise ValueError(f"insufficient_gp:need={price},have={self.state.party_gp}")
        self.state.party_gp -= price
        if offer.rations_days or offer.water_days:
            restock_supplies(
                self.state.k3_travel,
                rations_days=offer.rations_days,
                water_days=offer.water_days,
            )
        self.state.inventory.append(offer.item)
        return price

    # ------------------------------------------------------------------
    # Quest 1: 0912 Fishing Island Signal Watch
    # ------------------------------------------------------------------

    def accept_signal_watch(self) -> str:
        if self.state.location != "loc.bmb1.fishing_dock":
            raise ValueError("must_be_at_fishing_dock")
        if self.state.quests["quest.bmb1.signal_watch"] != "offered":
            raise ValueError("signal_watch_not_offered")
        clk = self.state.k3_travel.clocks.get("clock.bm.0912.raider_watch")
        if clk is not None and clk.status == "expired":
            raise ValueError("clock_already_expired:clock.bm.0912.raider_watch")
        self.state.quests["quest.bmb1.signal_watch"] = "active"
        if clk is None or clk.status == "dormant":
            activate_clock(
                self.state.k3_travel,
                "clock.bm.0912.raider_watch",
                current_round=self.state.elapsed_rounds,
            )
        return self.texts["bmb1.halvor.offer"]

    def light_south_signal_tower(self, *, wait_for_relay: bool = True) -> list[str]:
        if self.state.location != "loc.bmb1.signal_tower":
            raise ValueError("must_be_at_signal_tower")
        light_signal_beacon(
            self.state.k3_travel,
            "signal.bm.0912.south_tower",
            current_round=self.state.elapsed_rounds,
        )
        relayed: list[str] = []
        if wait_for_relay:
            self.state.elapsed_rounds += 30
            _, relayed = advance_clocks_and_signals(
                self.state.k3_travel,
                delta_rounds=30,
                new_current_round=self.state.elapsed_rounds,
                clock_specs=BLACKMARSH_ALL_CLOCKS,
                signal_specs=BLACKMARSH_BORDERS_SIGNALS,
            )
            if "signal.bm.0912.south_tower" in relayed:
                verify_knowledge(
                    self.state.k1_factions,
                    knowledge_id="fact.bm.0912.signal_chain_verified",
                    declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                    evidence_note="Mainland signal towers answered Fishing Island's fire within three minutes.",
                    current_round=self.state.elapsed_rounds,
                    witnessed=True,
                )
        return relayed

    def resolve_shore_scouts(self, *, method: Literal["combat", "deterred"]) -> int:
        if self.state.location != "loc.bmb1.signal_tower":
            raise ValueError("must_be_at_signal_tower")
        enc = self.encounters_by_id["encounter.bmb1.shore_scouts"]
        if self.state.encounters[enc.id] != "unresolved":
            raise ValueError("encounter_already_resolved")
        self.state.encounters[enc.id] = method
        xp = enc.xp_combat if method == "combat" else (enc.xp_deterred or 0)
        self._claim_reward_once(enc.reward_event, method, xp=xp, gp=0)
        if method == "combat":
            gear_list = [item for c in enc.combatants for item in c.recoverable_gear]
            self.state.salvage_pool[enc.id] = gear_list
        return xp

    def settle_signal_watch(self) -> dict[str, int]:
        if self.state.location != "loc.bmb1.fishing_dock":
            raise ValueError("must_be_at_fishing_dock")
        if self.state.quests["quest.bmb1.signal_watch"] != "active":
            raise ValueError("signal_watch_not_active")
        beacon = self.state.k3_travel.signals["signal.bm.0912.south_tower"]
        if beacon.status != "relayed":
            raise ValueError("signal_not_yet_relayed")
        scouts_done = self.state.encounters["encounter.bmb1.shore_scouts"] != "unresolved"
        variant = "secured" if scouts_done else "relayed_only"
        row = self.fixture.rewards["reward.bmb1.signal_settlement"][variant]
        self._claim_reward_once("reward.bmb1.signal_settlement", variant, xp=row["xp"], gp=row["gp"])
        self.state.quests["quest.bmb1.signal_watch"] = "relayed_and_secured" if scouts_done else "relayed_only"
        resolve_clock(self.state.k3_travel, "clock.bm.0912.raider_watch", outcome=variant)
        apply_standing_delta(
            self.state.k1_factions,
            faction_id="faction.bm.greywood_court",
            delta=row["greywood_delta"],
            event_id=f"evt.signal_watch.greywood.{variant}",
            current_round=self.state.elapsed_rounds,
            reason="Verified Fishing Island signal tower watch.",
            factions=BLACKMARSH_ALL_FACTIONS,
        )
        apply_standing_delta(
            self.state.k1_factions,
            faction_id="faction.bm.inuacus",
            delta=row["inuacus_delta"],
            event_id=f"evt.signal_watch.inuacus.{variant}",
            current_round=self.state.elapsed_rounds,
            reason="Coastal warning relayed cleanly to Inuacus Keep.",
            factions=BLACKMARSH_ALL_FACTIONS,
        )
        return dict(row)

    # ------------------------------------------------------------------
    # Quest 2: 1113 Inuacus Keep & Rumor 10 Investigation
    # ------------------------------------------------------------------

    def hear_causari_rumor10(self) -> None:
        hear_rumor(
            self.state.k1_factions,
            knowledge_id="rumor.bm.10",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            heard_from="actor.bm.harbor_gossip",
            current_round=self.state.elapsed_rounds,
        )
        if self.state.quests["quest.bmb1.causari_inquiry"] == "unheard":
            self.state.quests["quest.bmb1.causari_inquiry"] = "rumor_heard"

    def inspect_inuacus_muster(self) -> str:
        if self.state.location != "loc.bmb1.inuacus_gate":
            raise ValueError("must_be_at_inuacus_gate")
        self.state.flags["read_inuacus_muster"] = True
        return self.texts[self.docs_by_id["doc.bmb1.inuacus_muster"].text.text_id]

    def question_sir_causari(self) -> str:
        if self.state.location != "loc.bmb1.inuacus_hall":
            raise ValueError("must_be_at_inuacus_hall")
        self.state.flags["questioned_causari"] = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bm.1113.causari_lawful_advocacy",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="Direct audience with Sir Causari distinguishing lawful charter politics from revolt.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
            witnesses=["actor.bmb1.causari"],
        )
        if self.state.flags.get("read_inuacus_muster"):
            refute_rumor(
                self.state.k1_factions,
                knowledge_id="rumor.bm.10",
                declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                evidence_note="Garrison muster tallies and Sir Causari's testimony refute any armed coup plot.",
                current_round=self.state.elapsed_rounds,
                witnesses=["actor.bmb1.causari"],
            )
            self.state.quests["quest.bmb1.causari_inquiry"] = "investigated"
        return self.texts["bmb1.causari.rumor10"]

    def file_causari_witness_report(self, *, stance: ReportStance) -> dict[str, int]:
        if self.state.location not in {"loc.bm.harbor", "loc.bmb1.blackoak_hall"}:
            raise ValueError("must_file_report_at_harbor_or_blackoak")
        if not is_rumor_refuted(self.state.k1_factions, "rumor.bm.10"):
            raise ValueError("must_refute_rumor10_before_filing_report")
        row = self.fixture.rewards["reward.bmb1.causari_inquiry"][stance]
        deltas = {
            k: v
            for k, v in (
                ("faction.bm.inuacus", row["inuacus_delta"]),
                ("faction.bm.greywood_court", row["greywood_delta"]),
                ("faction.bm.rangers", row["rangers_delta"]),
            )
            if v != 0
        }
        spec = WitnessReportSpec(
            report_id="report.bmb1.causari_rumor10",
            subject_id="rumor.bm.10",
            recipient_faction="faction.bm.greywood_court",
            stance=stance,
            standing_deltas=deltas,
            requires_refuted=True,
            witness_actors=("actor.bmb1.causari",),
        )
        file_witness_report(
            self.state.k1_factions,
            spec,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            current_round=self.state.elapsed_rounds,
        )
        self._claim_reward_once("reward.bmb1.causari_inquiry", stance, xp=row["xp"], gp=row["gp"])
        self.state.quests["quest.bmb1.causari_inquiry"] = (
            "reported_truthful" if stance == "truthful" else f"reported_{stance}"
        )
        return dict(row)

    # ------------------------------------------------------------------
    # Quest 3: 0407 Blackoak Castle & 0702 Muncaester Troll Caravan
    # ------------------------------------------------------------------

    def accept_caravan_commission(self) -> str:
        if self.state.location != "loc.bmb1.blackoak_hall":
            raise ValueError("must_be_at_blackoak_hall")
        if self.state.quests["quest.bmb1.caravan_smoke"] != "offered":
            raise ValueError("caravan_commission_not_offered")
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="rumor.bm.09",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="High Captain Sinerian confirmed Blackmarsh Rangers are recruiting.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        self.state.quests["quest.bmb1.caravan_smoke"] = "active"
        if has_standing_at_least(self.state.k1_factions, "faction.bm.rangers", "cordial"):
            self.state.flags["ranger_scout_markers"] = True
        return self.texts["bmb1.sinerian.offer"]

    def claim_ranger_scout_intel(self) -> str:
        if self.state.location != "loc.bmb1.blackoak_hall":
            raise ValueError("must_be_at_blackoak_hall")
        if not has_standing_at_least(self.state.k1_factions, "faction.bm.rangers", "cordial"):
            raise ValueError("requires_cordial_ranger_standing")
        self.state.flags["ranger_scout_markers"] = True
        return self.texts["bmb1.sinerian.ranger_intel"]

    def resolve_troll_pack_with_srd_check(
        self,
        encounter_id: Literal[
            "encounter.bmb1.troll_wagon_pack",
            "encounter.bmb1.troll_prowlers",
            "encounter.bmb1.troll_carrion_pair",
        ],
        *,
        used_fire_or_acid: bool,
        method: Literal["combat", "driven_off"] = "combat",
    ) -> dict[str, Any]:
        """Resolve one bounded 2-Troll encounter using exact SRD 5.2 Regeneration rules (p. 330)."""
        enc = self.encounters_by_id[encounter_id]
        if self.state.location != enc.location:
            raise ValueError(f"not_at_encounter_location:{enc.location}")
        if self.state.encounters[encounter_id] != "unresolved":
            raise ValueError("encounter_already_resolved")
        if method == "driven_off":
            if encounter_id != "encounter.bmb1.troll_carrion_pair":
                raise ValueError("only_carrion_pair_can_be_driven_off")
            if self.state.encounters["encounter.bmb1.troll_wagon_pack"] == "unresolved":
                raise ValueError("must_clear_wagon_pack_first")
            if not used_fire_or_acid:
                raise ValueError("fire_or_acid_required_to_drive_off_trolls")
            self.state.encounters[encounter_id] = "driven_off"
            xp = enc.xp_driven_off or 0
            self._claim_reward_once(enc.reward_event, "driven_off", xp=xp, gp=0)
            return {"resolved": True, "method": "driven_off", "xp": xp, "regenerated": False}

        # Verify SRD 5.2 Troll Regeneration rule (p. 330): a 0-HP Troll without Fire/Acid
        # regenerates +15 HP at start of its turn instead of dying!
        from types import SimpleNamespace

        troll_unit = SimpleNamespace(hp=0, hp_max=TROLL.hp, size=TROLL.size, dead=False)
        tracker = TrollCombatTracker()
        if used_fire_or_acid:
            record_troll_damage(tracker, TROLL, damage_type="fire", amount=10)
        else:
            record_troll_damage(tracker, TROLL, damage_type="slashing", amount=18)
            resolve_troll_loathsome_limbs(troll_unit, TROLL, tracker)
        regen = resolve_troll_start_of_turn(troll_unit, TROLL, tracker)
        if not regen.died:
            return {
                "resolved": False,
                "method": "combat",
                "xp": 0,
                "regenerated": True,
                "troll_hp_after_regen": regen.new_hp,
            }

        self.state.encounters[encounter_id] = "combat"
        self._claim_reward_once(enc.reward_event, "combat", xp=enc.xp_combat, gp=0)
        return {"resolved": True, "method": "combat", "xp": enc.xp_combat, "regenerated": False}

    def collect_muncaester_ledger(self) -> str:
        if self.state.location != "loc.bmb1.caravan_wagons":
            raise ValueError("must_be_at_caravan_wagons")
        if self.state.encounters["encounter.bmb1.troll_wagon_pack"] == "unresolved":
            raise ValueError("wagon_trolls_blocking_ledger")
        if "item.bmb1.muncaester_ledger" not in self.state.inventory:
            self.state.inventory.append("item.bmb1.muncaester_ledger")
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.0702.muncaester_ledger",
                declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                evidence_note="Recovered oiled leather caravan manifest sealed by House Caedwine of Muncaester.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
        return self.texts[self.docs_by_id["doc.bmb1.muncaester_ledger"].text.text_id]

    def inspect_caravan_cache(self, *, best_perception_total: int) -> str | None:
        cache = self.caches_by_id["cache.bmb1.caravan_strongbox"]
        if self.state.location != cache.location:
            raise ValueError("must_be_at_caravan_wagons")
        if self.state.encounters["encounter.bmb1.troll_wagon_pack"] == "unresolved":
            raise ValueError("wagon_trolls_blocking_cache")
        if self.state.cache_attempted.get(cache.id):
            return self.texts[cache.found_message.text_id] if self.state.cache_revealed.get(cache.id) else None
        self.state.cache_attempted[cache.id] = True
        if best_perception_total >= cache.perception_dc:
            self.state.cache_revealed[cache.id] = True
            return self.texts[cache.found_message.text_id]
        self.state.cache_revealed[cache.id] = False
        return None

    def settle_caravan_commission(self) -> dict[str, int]:
        if self.state.location != "loc.bmb1.blackoak_hall":
            raise ValueError("must_be_at_blackoak_hall")
        if self.state.quests["quest.bmb1.caravan_smoke"] != "active":
            raise ValueError("caravan_commission_not_active")
        if "item.bmb1.muncaester_ledger" not in self.state.inventory:
            raise ValueError("muncaester_ledger_required")

        wagon = self.state.encounters["encounter.bmb1.troll_wagon_pack"]
        prowler = self.state.encounters["encounter.bmb1.troll_prowlers"]
        carrion = self.state.encounters["encounter.bmb1.troll_carrion_pair"]

        if wagon == "combat" and prowler == "combat" and carrion == "combat":
            variant = "full"
            qstate = "cleared_full"
        elif wagon == "combat" and carrion == "driven_off":
            variant = "driven_off"
            qstate = "driven_off"
        else:
            variant = "partial"
            qstate = "ledger_recovered_partial"

        row = self.fixture.rewards["reward.bmb1.caravan_settlement"][variant]
        self._claim_reward_once("reward.bmb1.caravan_settlement", variant, xp=row["xp"], gp=row["gp"])
        self.state.inventory.remove("item.bmb1.muncaester_ledger")
        self.state.quests["quest.bmb1.caravan_smoke"] = qstate
        apply_standing_delta(
            self.state.k1_factions,
            faction_id="faction.bm.rangers",
            delta=row["rangers_delta"],
            event_id=f"evt.caravan_settlement.rangers.{variant}",
            current_round=self.state.elapsed_rounds,
            reason=f"Settled Muncaester caravan commission ({variant}).",
            factions=BLACKMARSH_ALL_FACTIONS,
        )
        return dict(row)

    # ------------------------------------------------------------------
    # Internal once-only reward helper
    # ------------------------------------------------------------------

    def _claim_reward_once(self, event_id: str, variant: str, *, xp: int, gp: int) -> None:
        if event_id in self.state.claimed_rewards:
            raise ValueError(f"reward_already_claimed:{event_id}")
        self.state.claimed_rewards[event_id] = variant
        self.state.party_xp += xp
        self.state.party_gp += gp


# ---------------------------------------------------------------------------
# Slice 2 Fixture, State & Operations (`0309`, `0107`, `1316`)
# ---------------------------------------------------------------------------


class Slice2Fixture(_Strict):
    schema_version: Literal[1]
    profile: str
    id: str
    campaign: str
    package_version: int
    optional_entry: bool
    entry_level_band: list[int]
    text_catalog: str
    title: TextRef
    sites: list[SiteDecl]
    locations: list[LocationDecl]
    travel_legs: list[str]
    encounters: list[EncounterDecl]
    jorvik_market: DoranStoreDecl
    rewards: dict[str, dict[str, dict[str, int]]]
    reward_review: dict[str, Any]


@lru_cache(maxsize=4)
def load_slice2_fixture(
    fixture_path: Path = SLICE2_FIXTURE_PATH,
    *,
    text_root: Path = TEXT_ROOT,
) -> tuple[Slice2Fixture, TextCatalog]:
    """Load and strictly validate the Slice 2 fixture against its approved text catalog & SRD blocks."""
    raw = read_yaml(fixture_path)
    fixture = Slice2Fixture.model_validate(raw)
    catalog = load_catalog(fixture.text_catalog, root=text_root, approved=True)
    known_text_ids = {a.id for a in catalog.assets}

    def _require_text(ref: TextRef | None) -> None:
        if ref is not None and ref.text_id not in known_text_ids:
            raise ValueError(f"fixture_unknown_text_id:{ref.text_id}")

    _require_text(fixture.title)
    site_ids = {s.id for s in fixture.sites}
    loc_ids = {loc.id for loc in fixture.locations}
    for loc in fixture.locations:
        if loc.site not in site_ids:
            raise ValueError(f"fixture_unknown_site:{loc.site}")
        _require_text(loc.name)
        _require_text(loc.description)
        _require_text(loc.relayed_description)
        _require_text(loc.cleared_description)
        for ex in loc.local_exits:
            if ex not in loc_ids:
                raise ValueError(f"fixture_unknown_local_exit:{ex}")

    for leg_id in fixture.travel_legs:
        if leg_id not in BLACKMARSH_BORDERS_ALL_LEGS:
            raise ValueError(f"fixture_unknown_travel_leg:{leg_id}")

    for enc in fixture.encounters:
        if enc.location not in loc_ids:
            raise ValueError(f"fixture_unknown_encounter_location:{enc.location}")
        for c in enc.combatants:
            resolve_border_creature(c.srd_ref)

    return fixture, catalog


class Slice2State(_Strict):
    """Serializable Schema-13-compatible session state for Borders Slice 2 (`0309`, `0107`, `1316`)."""

    location: str = "loc.bmb1.blackoak_gate"
    elapsed_rounds: int = 0
    party_xp: int = 0
    party_gp: int = 150
    inventory: list[str] = Field(default_factory=list)
    k1_factions: FactionLedgerState
    k3_travel: TravelLedgerState
    encounters: dict[str, Literal["unresolved", "combat", "sabotage", "parley_surrender", "resolved"]] = Field(
        default_factory=dict
    )
    corroded_weapons: dict[str, CorrodedWeaponState] = Field(default_factory=dict)
    corroded_armors: dict[str, CorrodedArmorState] = Field(default_factory=dict)
    salvage_pool: dict[str, list[str]] = Field(default_factory=dict)
    claimed_rewards: dict[str, str] = Field(default_factory=dict)
    keep_plaque_inspected: bool = False
    ooze_bounty_settled: bool = False
    sigrun_dispatch_accepted: bool = False
    sigrun_bounty_settled: bool = False
    jorvik_intel_verified: bool = False
    jorvik_resolution: Literal["evidence", "accord", "confrontation"] | None = None
    slice1_quests: dict[str, str] = Field(default_factory=dict)
    slice1_flags: dict[str, bool] = Field(default_factory=dict)
    slice1_cache_attempted: dict[str, bool] = Field(default_factory=dict)
    slice1_cache_revealed: dict[str, bool] = Field(default_factory=dict)
    slice1_cache_collected: dict[str, bool] = Field(default_factory=dict)


BORDERS_SLICE2_P5_CARRYOVER_FIELDS: tuple[str, ...] = (
    "slice1_quests",
    "slice1_flags",
    "slice1_cache_attempted",
    "slice1_cache_revealed",
    "slice1_cache_collected",
)


def slice2_lossless_baseline_19d20985_dict(state: Slice2State) -> dict[str, Any]:
    """Convert a `Slice2State` to a baseline `19d20985`-compatible dict iff conversion is lossless.

    P5 introduced five Slice 1->2 carry-over fields (`BORDERS_SLICE2_P5_CARRYOVER_FIELDS`) that
    baseline `19d20985`'s strict `Slice2State` rejects (`extra="forbid"`). When all five fields
    are empty (fresh or progressed non-promoted Slice 2), omitting those five empty keys is
    demonstrably lossless. When any of the five fields carries progression data (promoted Slice 2),
    refuse downgrade cleanly rather than silently discarding player progress.
    """
    from storage_records import RecordUnavailable

    populated = [name for name in BORDERS_SLICE2_P5_CARRYOVER_FIELDS if getattr(state, name)]
    if populated:
        raise RecordUnavailable(
            "reverse_export_incompatible_with_baseline_19d20985: Borders Slice 2 carries "
            f"post-baseline Slice 1 progression ({', '.join(populated)}) that baseline 19d20985 "
            "cannot represent losslessly; source preserved. Use forward recovery on the post-R6 engine."
        )
    dumped = state.model_dump(mode="python")
    for name in BORDERS_SLICE2_P5_CARRYOVER_FIELDS:
        dumped.pop(name, None)
    return dumped


class BordersSlice2Session:
    """Isolated deterministic runtime exercising Slice 2 (`0309`, `0107`, `1316`) + K1/K3 + SRD 5.2."""

    def __init__(
        self,
        *,
        fixture: Slice2Fixture | None = None,
        catalog: TextCatalog | None = None,
        state: Slice2State | None = None,
        units: dict[str, Any] | None = None,
        party_size: int = 4,
        party_gp: int = 150,
        seed: int = 107,
    ) -> None:
        if fixture is None or catalog is None:
            fixture, catalog = load_slice2_fixture()
        self.fixture = fixture
        self.catalog = catalog
        self.texts = {a.id: a.text for a in catalog.assets}
        self.locs_by_id = {loc.id: loc for loc in fixture.locations}
        self.encs_by_id = {enc.id: enc for enc in fixture.encounters}
        self.offers_by_id = {o.id: o for o in fixture.jorvik_market.offers}
        self.units = units if units is not None else {}
        self.party_size = party_size
        self.rng = random.Random(seed)

        if state is None:
            factions = initialize_faction_ledger(BLACKMARSH_FACTIONS)
            travel = initialize_travel_ledger(
                clocks=BLACKMARSH_BORDERS_CLOCKS,
                signals=BLACKMARSH_BORDERS_SIGNALS,
                large_forces={"force.bm.0107.sigrun": (115, "clock.bm.0107.sigrun_march")},
                initial_rations_days=8,
                initial_water_days=8,
            )
            self.state = Slice2State(
                location="loc.bmb1.blackoak_gate",
                party_gp=party_gp,
                k1_factions=factions,
                k3_travel=travel,
                encounters={enc.id: "unresolved" for enc in fixture.encounters},
            )
        else:
            validate_faction_ledger(
                state.k1_factions,
                factions=BLACKMARSH_ALL_FACTIONS,
                declarations=BLACKMARSH_ALL_KNOWLEDGE,
            )
            validate_travel_ledger(
                state.k3_travel,
                clock_specs=BLACKMARSH_ALL_CLOCKS,
                signal_specs=BLACKMARSH_BORDERS_SIGNALS,
            )
            if "force.bm.0107.sigrun" not in state.k3_travel.large_forces:
                state.k3_travel.large_forces["force.bm.0107.sigrun"] = LargeForceState(
                    force_id="force.bm.0107.sigrun",
                    nominal_force_size=115,
                    clock_id="clock.bm.0107.sigrun_march",
                )
            self.state = state

    @classmethod
    def from_slice1_snapshot(
        cls,
        slice1_snapshot_json: str,
        *,
        units: dict[str, Any] | None = None,
        party_size: int | None = None,
        seed: int = 107,
    ) -> BordersSlice2Session:
        """Continue directly from a completed or in-progress Slice 1 Schema-13 snapshot."""
        s1 = BordersSlice1State.model_validate_json(slice1_snapshot_json)
        fixture, catalog = load_slice2_fixture()
        k1_factions = s1.k1_factions.model_copy(deep=True)
        k3_travel = s1.k3_travel.model_copy(deep=True)
        if "force.bm.0107.sigrun" not in k3_travel.large_forces:
            k3_travel.large_forces["force.bm.0107.sigrun"] = LargeForceState(
                force_id="force.bm.0107.sigrun",
                nominal_force_size=115,
                clock_id="clock.bm.0107.sigrun_march",
            )
        state = Slice2State(
            location="loc.bmb1.blackoak_gate",
            elapsed_rounds=s1.elapsed_rounds,
            party_xp=s1.party_xp,
            party_gp=s1.party_gp,
            inventory=list(s1.inventory),
            k1_factions=k1_factions,
            k3_travel=k3_travel,
            encounters={enc.id: "unresolved" for enc in fixture.encounters},
            salvage_pool={k: list(v) for k, v in s1.salvage_pool.items()},
            claimed_rewards=dict(s1.claimed_rewards),
            slice1_quests=dict(s1.quests),
            slice1_flags=dict(s1.flags),
            slice1_cache_attempted=dict(s1.cache_attempted),
            slice1_cache_revealed=dict(s1.cache_revealed),
            slice1_cache_collected=dict(s1.cache_collected),
        )
        resolved_size = s1.party_size if party_size is None else max(1, min(4, int(party_size)))
        return cls(
            fixture=fixture,
            catalog=catalog,
            state=state,
            units=units,
            party_size=resolved_size,
            seed=seed,
        )

    # ------------------------------------------------------------------
    # Serialization & Narration
    # ------------------------------------------------------------------

    def dump_snapshot_json(self) -> str:
        return json.dumps(self.state.model_dump(mode="json"), sort_keys=True)

    def to_snapshot_json(self) -> str:
        return self.dump_snapshot_json()

    @classmethod
    def from_snapshot_json(
        cls,
        raw_json: str,
        *,
        units: dict[str, Any] | None = None,
        party_size: int = 4,
        seed: int = 107,
    ) -> BordersSlice2Session:
        state = Slice2State.model_validate_json(raw_json)
        return cls(state=state, units=units, party_size=party_size, seed=seed)

    def current_description(self) -> str:
        loc = self.locs_by_id[self.state.location]
        if (
            loc.id == "loc.bmb2.keep_alembic_wing"
            and self.state.encounters["encounter.bmb2.ochre_jellies"] != "unresolved"
            and loc.cleared_description
        ):
            return self.texts[loc.cleared_description.text_id]
        if (
            loc.id == "loc.bmb2.keep_great_hall"
            and self.state.encounters["encounter.bmb2.black_pudding"] != "unresolved"
            and loc.cleared_description
        ):
            return self.texts[loc.cleared_description.text_id]
        if (
            loc.id == "loc.bmb2.march_baggage"
            and self.state.encounters["encounter.bm.0107.supply_train"] != "unresolved"
            and loc.cleared_description
        ):
            return self.texts[loc.cleared_description.text_id]
        return self.texts[loc.description.text_id]

    # ------------------------------------------------------------------
    # Navigation, Time & Camp
    # ------------------------------------------------------------------

    def move_local(self, target_location: str) -> str:
        cur = self.locs_by_id[self.state.location]
        if target_location not in cur.local_exits:
            raise ValueError(f"illegal_local_exit:{self.state.location}->{target_location}")
        self.state.location = target_location
        return self.current_description()

    def travel_regional(self, leg_id: str, *, reverse: bool = False) -> TravelLegReceipt:
        if leg_id not in BLACKMARSH_BORDERS_ALL_LEGS:
            raise ValueError(f"unknown_travel_leg:{leg_id}")
        spec = BLACKMARSH_BORDERS_ALL_LEGS[leg_id]
        if reverse:
            spec = spec.model_copy(update={"origin": spec.destination, "destination": spec.origin})
        if self.state.location != spec.origin:
            raise ValueError(f"travel_origin_mismatch:at={self.state.location},expected={spec.origin}")
        if spec.destination not in self.locs_by_id:
            raise ValueError(f"unsupported_slice2_destination:{spec.destination}")
        receipt, new_round = execute_travel_leg(
            self.state.k3_travel,
            spec,
            current_round=self.state.elapsed_rounds,
            party_gp=self.state.party_gp,
            party_size=self.party_size,
            units=self.units,
            clock_specs=BLACKMARSH_ALL_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
            rng=self.rng,
        )
        self.state.elapsed_rounds = new_round
        self.state.party_gp -= receipt.charter_gp_spent
        self.state.location = spec.destination
        return receipt

    def advance_time(self, delta_rounds: int) -> tuple[list[str], list[str]]:
        if delta_rounds < 0:
            raise ValueError("negative_time_advance")
        self.state.elapsed_rounds += delta_rounds
        return advance_clocks_and_signals(
            self.state.k3_travel,
            delta_rounds=delta_rounds,
            new_current_round=self.state.elapsed_rounds,
            clock_specs=BLACKMARSH_ALL_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
        )

    # ------------------------------------------------------------------
    # 0309 Ruined Wizard's Keep (Ochre Jellies, Black Pudding & Mending)
    # ------------------------------------------------------------------

    def inspect_keep_plaque(self) -> str:
        if self.state.location != "loc.bmb2.keep_portico":
            raise ValueError("must_be_at_keep_portico")
        if not self.state.keep_plaque_inspected:
            self.state.keep_plaque_inspected = True
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.0309.bright_empire_containment",
                declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                evidence_note="Chiselled Bright Empire warning warns Slashing/Lightning splits oozes and Mending repairs corroded steel.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.0309.ooze_spillover",
                declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                evidence_note="Confirmed acidic oozes infest the crumbling Bright Empire keep at 0309.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            row = self.fixture.rewards["reward.bmb2.keep_plaque"]["inspected"]
            self._claim_reward_once("reward.bmb2.keep_plaque", "inspected", xp=row["xp"], gp=row["gp"])
        return self.texts["bmb2.keep_plaque.document"]

    def resolve_ochre_jelly_encounter(self, *, primary_damage_type: str = "bludgeoning") -> dict[str, Any]:
        """Resolve `0309` Alembic Wing Ochre Jellies using exact SRD 5.2 p. 309 Split mechanics."""
        from types import SimpleNamespace

        enc_id = "encounter.bmb2.ochre_jellies"
        if self.state.location != "loc.bmb2.keep_alembic_wing":
            raise ValueError("must_be_at_keep_alembic_wing")
        if self.state.encounters[enc_id] != "unresolved":
            raise ValueError(f"encounter_already_resolved:{enc_id}")

        jelly = SimpleNamespace(hp=OCHRE_JELLY.hp, hp_max=OCHRE_JELLY.hp, size=OCHRE_JELLY.size)
        split = resolve_ooze_split(jelly, OCHRE_JELLY, trigger_damage_type=primary_damage_type)

        enc = self.encs_by_id[enc_id]
        self.state.encounters[enc_id] = "combat"
        self._claim_reward_once(enc.reward_event, "combat", xp=enc.xp_combat, gp=50)
        for item in ("item.bmb2.scroll_mending", "item.bmb2.acid_vial_1", "item.bmb2.acid_vial_2"):
            if item not in self.state.inventory:
                self.state.inventory.append(item)
        return {
            "resolved": True,
            "xp": enc.xp_combat,
            "gp": 50,
            "split_occurred": split.split,
            "split_reason": split.reason,
            "split_children": len(split.children),
            "child_hp": split.children[0].hp if split.children else None,
        }

    def resolve_black_pudding_encounter(
        self,
        *,
        split_damage_type: str = "bludgeoning",
        melee_nonmagical_hits: int = 0,
        pseudopod_hits_on_armor: int = 0,
        weapon_id: str = "longsword",
        armor_id: str = "chain_mail",
        armor_base_ac: int = 16,
    ) -> dict[str, Any]:
        """Resolve `0309` Old Great Hall Black Pudding with exact SRD 5.2 pp. 262–263 Split + Corrosion."""
        from types import SimpleNamespace

        enc_id = "encounter.bmb2.black_pudding"
        if self.state.location != "loc.bmb2.keep_great_hall":
            raise ValueError("must_be_at_keep_great_hall")
        if self.state.encounters[enc_id] != "unresolved":
            raise ValueError(f"encounter_already_resolved:{enc_id}")

        pudding = SimpleNamespace(hp=BLACK_PUDDING.hp, hp_max=BLACK_PUDDING.hp, size=BLACK_PUDDING.size)
        split = resolve_ooze_split(pudding, BLACK_PUDDING, trigger_damage_type=split_damage_type)

        weapon_state: CorrodedWeaponState | None = None
        if melee_nonmagical_hits > 0:
            weapon_state = self.state.corroded_weapons.get(
                weapon_id, CorrodedWeaponState(item_id=weapon_id, is_magical=False)
            )
            for _ in range(melee_nonmagical_hits):
                resolve_corrosive_form_melee_hit(weapon_state, acid_roll_d8=4, dealt_damage=True)
            self.state.corroded_weapons[weapon_id] = weapon_state

        armor_state: CorrodedArmorState | None = None
        if pseudopod_hits_on_armor > 0:
            armor_state = self.state.corroded_armors.get(
                armor_id,
                CorrodedArmorState(item_id=armor_id, base_ac=armor_base_ac, is_magical=False),
            )
            for _ in range(pseudopod_hits_on_armor):
                resolve_dissolving_pseudopod_armor(armor_state)
            self.state.corroded_armors[armor_id] = armor_state

        enc = self.encs_by_id[enc_id]
        self.state.encounters[enc_id] = "combat"
        self._claim_reward_once(enc.reward_event, "combat", xp=enc.xp_combat, gp=100)
        if "item.bmb2.containment_ledger" not in self.state.inventory:
            self.state.inventory.append("item.bmb2.containment_ledger")
        return {
            "resolved": True,
            "xp": enc.xp_combat,
            "gp": 100,
            "split_occurred": split.split,
            "weapon_penalty": weapon_state.attack_penalty if weapon_state else 0,
            "weapon_destroyed": weapon_state.destroyed if weapon_state else False,
            "armor_ac": armor_state.effective_ac if armor_state else armor_base_ac,
            "armor_destroyed": armor_state.destroyed if armor_state else False,
        }

    def cast_mending_on_gear(
        self,
        *,
        weapon_id: str | None = None,
        armor_id: str | None = None,
    ) -> dict[str, bool]:
        """Repair non-destroyed corroded gear via SRD 5.2 Mending (p. 146 / Black Pudding pp. 262–263)."""
        result: dict[str, bool] = {}
        if weapon_id is not None:
            if weapon_id not in self.state.corroded_weapons:
                raise ValueError(f"unknown_corroded_weapon:{weapon_id}")
            result[weapon_id] = mend_corroded_weapon(self.state.corroded_weapons[weapon_id])
        if armor_id is not None:
            if armor_id not in self.state.corroded_armors:
                raise ValueError(f"unknown_corroded_armor:{armor_id}")
            result[armor_id] = mend_corroded_armor(self.state.corroded_armors[armor_id])
        return result

    def settle_ooze_bounty(self) -> dict[str, Any]:
        if self.state.location != "loc.bmb1.blackoak_hall":
            raise ValueError("must_be_at_blackoak_hall")
        if "item.bmb2.containment_ledger" not in self.state.inventory:
            raise ValueError("containment_ledger_required")
        row = self.fixture.rewards["reward.bmb2.ooze_bounty"]["settled"]
        self._claim_reward_once("reward.bmb2.ooze_bounty", "settled", xp=row["xp"], gp=row["gp"])
        self.state.inventory.remove("item.bmb2.containment_ledger")
        self.state.ooze_bounty_settled = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bm.0407.rangers_multiracial_accord",
            declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
            evidence_note="Served alongside Blackoak's multiracial garrison (50 elves, 60 humans, 40 dwarves, 20 halflings).",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        apply_standing_delta(
            self.state.k1_factions,
            faction_id="faction.bm.rangers",
            delta=row["rangers_delta"],
            event_id="evt.bmb2.ooze_bounty.rangers",
            current_round=self.state.elapsed_rounds,
            reason="Scoured Bright Empire ooze keep (0309) and returned containment ledger.",
            factions=BLACKMARSH_ALL_FACTIONS,
        )
        return {"xp": row["xp"], "gp": row["gp"], "dialogue": self.texts["bmb2.sinerian.ooze_bounty"]}

    # ------------------------------------------------------------------
    # 0107 Sigrun's Brigand March (3-Stage Bounded Skirmishes + Clock)
    # ------------------------------------------------------------------

    def accept_sigrun_dispatch(self) -> str:
        if self.state.location != "loc.bmb1.blackoak_hall":
            raise ValueError("must_be_at_blackoak_hall")
        if not self.state.sigrun_dispatch_accepted:
            self.state.sigrun_dispatch_accepted = True
            clk = self.state.k3_travel.clocks["clock.bm.0107.sigrun_march"]
            if clk.status == "dormant":
                activate_clock(
                    self.state.k3_travel,
                    "clock.bm.0107.sigrun_march",
                    current_round=self.state.elapsed_rounds,
                )
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.0107.sigrun_march_spotted",
                declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                evidence_note="Ranger outriders reported Sigrun the Boneless marching east with 115 brigands and 5 officers.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.0407.rangers_multiracial_accord",
                declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                evidence_note="Observed Blackoak's combined elven, human, dwarven, and halfling Ranger garrison muster.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
        return self.texts["bmb2.sinerian.sigrun_dispatch"]

    def resolve_sigrun_stage1_vanguard(self) -> dict[str, Any]:
        enc_id = "encounter.bm.0107.vanguard"
        if self.state.location != "loc.bmb2.march_ridge":
            raise ValueError("must_be_at_march_ridge")
        if self.state.encounters[enc_id] != "unresolved":
            raise ValueError(f"encounter_already_resolved:{enc_id}")
        clk = self.state.k3_travel.clocks["clock.bm.0107.sigrun_march"]
        if clk.status == "expired":
            raise ValueError("sigrun_clock_expired_defend_blackoak_palisade")
        if clk.status == "dormant":
            activate_clock(self.state.k3_travel, "clock.bm.0107.sigrun_march", current_round=self.state.elapsed_rounds)

        enc = self.encs_by_id[enc_id]
        assert len(enc.combatants) <= 5
        ranger_ambush = has_standing_at_least(self.state.k1_factions, "faction.bm.rangers", "cordial")
        force = record_large_force_stage(
            self.state.k3_travel,
            force_id="force.bm.0107.sigrun",
            stage=SIGRUN_THREE_STAGE_FORCE[0],
        )
        self.state.encounters[enc_id] = "combat"
        self.state.salvage_pool[enc_id] = [g for c in enc.combatants for g in c.recoverable_gear]
        self._claim_reward_once(enc.reward_event, "combat", xp=enc.xp_combat, gp=0)
        return {
            "stage": SIGRUN_THREE_STAGE_FORCE[0].stage_id,
            "tactical_enemies": len(enc.combatants),
            "enemy_surprised_by_rangers": ranger_ambush,
            "morale_disruption": force.morale_disruption,
            "xp": enc.xp_combat,
        }

    def resolve_sigrun_stage2_baggage(
        self,
        *,
        method: Literal["combat", "sabotage"] = "combat",
        stealth_total: int = 0,
        use_oil_or_fire: bool = False,
    ) -> dict[str, Any]:
        enc_id = "encounter.bm.0107.supply_train"
        if self.state.location != "loc.bmb2.march_baggage":
            raise ValueError("must_be_at_march_baggage")
        if self.state.encounters["encounter.bm.0107.vanguard"] == "unresolved":
            raise ValueError("sigrun_stage1_required_first")
        if self.state.encounters[enc_id] != "unresolved":
            raise ValueError(f"encounter_already_resolved:{enc_id}")
        if self.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "expired":
            raise ValueError("sigrun_clock_expired_defend_blackoak_palisade")

        enc = self.encs_by_id[enc_id]
        if method == "sabotage":
            if stealth_total < 15 and not use_oil_or_fire:
                raise ValueError("sabotage_requires_stealth_15_or_oil_fire")
            if use_oil_or_fire and "oil_flask" in self.state.inventory:
                self.state.inventory.remove("oil_flask")
            self.state.encounters[enc_id] = "sabotage"
            self.state.salvage_pool[enc_id] = []
            xp = enc.xp_deterred or enc.xp_combat
        else:
            self.state.encounters[enc_id] = "combat"
            self.state.salvage_pool[enc_id] = [g for c in enc.combatants for g in c.recoverable_gear]
            xp = enc.xp_combat

        force = record_large_force_stage(
            self.state.k3_travel,
            force_id="force.bm.0107.sigrun",
            stage=SIGRUN_THREE_STAGE_FORCE[1],
        )
        self._claim_reward_once(enc.reward_event, method, xp=xp, gp=0)
        return {
            "stage": SIGRUN_THREE_STAGE_FORCE[1].stage_id,
            "method": method,
            "tactical_enemies": 0 if method == "sabotage" else len(enc.combatants),
            "morale_disruption": force.morale_disruption,
            "xp": xp,
            "narration": self.texts["bmb2.march_baggage.sabotaged"],
        }

    def resolve_sigrun_stage3_command(
        self,
        *,
        method: Literal["combat", "parley_surrender"] = "combat",
        captains_down: bool = True,
        sigrun_bloodied: bool = True,
    ) -> dict[str, Any]:
        enc_id = "encounter.bm.0107.sigrun_command"
        if self.state.location != "loc.bmb2.march_command":
            raise ValueError("must_be_at_march_command")
        if self.state.encounters["encounter.bm.0107.supply_train"] == "unresolved":
            raise ValueError("sigrun_stage2_required_first")
        if self.state.encounters[enc_id] != "unresolved":
            raise ValueError(f"encounter_already_resolved:{enc_id}")
        if self.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "expired":
            raise ValueError("sigrun_clock_expired_defend_blackoak_palisade")

        enc = self.encs_by_id[enc_id]
        if method == "parley_surrender":
            if not (captains_down or sigrun_bloodied):
                raise ValueError("sigrun_will_not_yield_unpressured")
            self.state.encounters[enc_id] = "parley_surrender"
            xp = enc.xp_driven_off or enc.xp_combat
            dialogue = self.texts["bmb2.sigrun.parley_surrender"]
            apply_standing_delta(
                self.state.k1_factions,
                faction_id="faction.bm.rangers",
                delta=5,
                event_id="evt.bmb2.sigrun_taken_alive",
                current_round=self.state.elapsed_rounds,
                reason="Captured Sigrun the Boneless alive for Blackoak trial.",
                factions=BLACKMARSH_ALL_FACTIONS,
            )
        else:
            self.state.encounters[enc_id] = "combat"
            self.state.salvage_pool[enc_id] = [g for c in enc.combatants for g in c.recoverable_gear]
            xp = enc.xp_combat
            dialogue = self.texts["bmb2.sigrun.challenge"]

        force = record_large_force_stage(
            self.state.k3_travel,
            force_id="force.bm.0107.sigrun",
            stage=SIGRUN_THREE_STAGE_FORCE[2],
        )
        self._claim_reward_once(enc.reward_event, method, xp=xp, gp=0)
        return {
            "stage": SIGRUN_THREE_STAGE_FORCE[2].stage_id,
            "method": method,
            "tactical_enemies": len(enc.combatants),
            "clock_status": self.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status,
            "force_resolved": force.resolved,
            "xp": xp,
            "dialogue": dialogue,
        }

    def settle_sigrun_bounty(self) -> dict[str, Any]:
        if self.state.location != "loc.bmb1.blackoak_hall":
            raise ValueError("must_be_at_blackoak_hall")
        if self.state.k3_travel.clocks["clock.bm.0107.sigrun_march"].status != "resolved":
            raise ValueError("sigrun_march_not_resolved")
        row = self.fixture.rewards["reward.bmb2.sigrun_bounty"]["resolved"]
        self._claim_reward_once("reward.bmb2.sigrun_bounty", "resolved", xp=row["xp"], gp=row["gp"])
        self.state.sigrun_bounty_settled = True
        apply_standing_delta(
            self.state.k1_factions,
            faction_id="faction.bm.rangers",
            delta=row["rangers_delta"],
            event_id="evt.bmb2.sigrun_bounty.rangers",
            current_round=self.state.elapsed_rounds,
            reason="Broke Sigrun the Boneless's brigand march before it struck Blackoak.",
            factions=BLACKMARSH_ALL_FACTIONS,
        )
        return {"xp": row["xp"], "gp": row["gp"], "dialogue": self.texts["bmb2.sinerian.sigrun_bounty"]}

    def resolve_blackoak_palisade_defense(self) -> dict[str, Any]:
        """Fail-forward resolution when `clock.bm.0107.sigrun_march` expires before Stage 3 finishes."""
        if self.state.location != "loc.bmb1.blackoak_gate":
            raise ValueError("must_be_at_blackoak_gate")
        clk = self.state.k3_travel.clocks["clock.bm.0107.sigrun_march"]
        if clk.status != "expired":
            raise ValueError("palisade_defense_only_when_clock_expired")
        row = self.fixture.rewards["reward.bmb2.sigrun_bounty"]["palisade_defense"]
        self._claim_reward_once("reward.bmb2.sigrun_bounty", "palisade_defense", xp=row["xp"], gp=row["gp"])
        self.state.sigrun_bounty_settled = True
        force = self.state.k3_travel.large_forces["force.bm.0107.sigrun"]
        force.resolved = True
        force.outcome = "palisade_repelled"
        apply_standing_delta(
            self.state.k1_factions,
            faction_id="faction.bm.rangers",
            delta=row["rangers_delta"],
            event_id="evt.bmb2.palisade_defense.rangers",
            current_round=self.state.elapsed_rounds,
            reason="Repelled Sigrun's assault at Blackoak Castle's outer palisade.",
            factions=BLACKMARSH_ALL_FACTIONS,
        )
        return {
            "xp": row["xp"],
            "gp": row["gp"],
            "outcome": "palisade_repelled",
            "ending": self.texts["bmb2.palisade_defense.outcome"],
        }

    # ------------------------------------------------------------------
    # 1316 Jorvik & Lord Maracan (Market, Evidence, Accord, Confrontation)
    # ------------------------------------------------------------------

    def inspect_jorvik_market(self) -> str:
        if self.state.location != "loc.bmb2.jorvik_market":
            raise ValueError("must_be_at_jorvik_market")
        if not self.state.jorvik_intel_verified:
            self.state.jorvik_intel_verified = True
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bm.1316.maracan_propaganda",
                declarations=BLACKMARSH_BORDERS_KNOWLEDGE,
                evidence_note="Witnessed Lord Maracan's criers pitching anti-elf/anti-Ranger claims to Grand Kingdom scouts.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            row = self.fixture.rewards["reward.bmb2.jorvik_intel"]["verified"]
            self._claim_reward_once("reward.bmb2.jorvik_intel", "verified", xp=row["xp"], gp=row["gp"])
        return self.texts["bmb2.corin.inquiry"]

    def buy_jorvik_market_item(self, offer_id: str) -> dict[str, Any]:
        """Non-blocking K1 Jorvik Market purchase modulated by `faction.bm.jorvik` standing."""
        if self.state.location != "loc.bmb2.jorvik_market":
            raise ValueError("must_be_at_jorvik_market")
        if offer_id not in self.offers_by_id:
            raise ValueError(f"unknown_jorvik_offer:{offer_id}")
        offer = self.offers_by_id[offer_id]
        price = adjusted_service_cost_gp(
            self.state.k1_factions,
            self.fixture.jorvik_market.faction_id,
            offer.base_gp,
        )
        if self.state.party_gp < price:
            raise ValueError("insufficient_gold")
        self.state.party_gp -= price
        if offer.rations_days or offer.water_days:
            restock_supplies(
                self.state.k3_travel,
                rations_days=offer.rations_days,
                water_days=offer.water_days,
            )
        else:
            self.state.inventory.append(offer.item)
        return {"item": offer.item, "paid_gp": price, "remaining_gp": self.state.party_gp}

    def brief_grand_kingdom_envoy(self) -> dict[str, Any]:
        """Evidence-backed counter-briefing to Master Corin refuting Maracan without violence."""
        if self.state.location != "loc.bmb2.jorvik_market":
            raise ValueError("must_be_at_jorvik_market")
        if self.state.jorvik_resolution is not None:
            raise ValueError(f"jorvik_already_resolved:{self.state.jorvik_resolution}")
        required = ("fact.bm.1316.maracan_propaganda", "fact.bm.0407.rangers_multiracial_accord")
        for kid in required:
            entry = self.state.k1_factions.knowledge.get(kid)
            if entry is None or entry.status not in {"verified_true", "witnessed"}:
                raise ValueError(f"missing_verified_evidence:{kid}")

        row = self.fixture.rewards["reward.bmb2.jorvik_outcome"]["evidence"]
        self._claim_reward_once("reward.bmb2.jorvik_outcome", "evidence", xp=row["xp"], gp=row["gp"])
        self.state.jorvik_resolution = "evidence"
        for fid, key in (
            ("faction.bm.grand_kingdom", "grand_kingdom_delta"),
            ("faction.bm.rangers", "rangers_delta"),
            ("faction.bm.greywood_court", "greywood_delta"),
            ("faction.bm.jorvik", "jorvik_delta"),
        ):
            if row[key]:
                apply_standing_delta(
                    self.state.k1_factions,
                    faction_id=fid,
                    delta=row[key],
                    event_id=f"evt.bmb2.jorvik_evidence.{fid}",
                    current_round=self.state.elapsed_rounds,
                    reason="Countered Maracan's propaganda with verified K1 border facts before Grand Kingdom envoy.",
                    factions=BLACKMARSH_ALL_FACTIONS,
                )
        return {
            "resolution": "evidence",
            "xp": row["xp"],
            "gp": row["gp"],
            "dialogue": self.texts["bmb2.corin.verdict"],
            "ending": self.texts["bmb2.jorvik.ending_evidence"],
        }

    def negotiate_maracan_accord(self) -> dict[str, Any]:
        """Pragmatic Cold-Peace Trade Accord directly with Lord Maracan in Jorvik Manor."""
        if self.state.location != "loc.bmb2.jorvik_manor":
            raise ValueError("must_be_at_jorvik_manor")
        if self.state.jorvik_resolution is not None:
            raise ValueError(f"jorvik_already_resolved:{self.state.jorvik_resolution}")
        row = self.fixture.rewards["reward.bmb2.jorvik_outcome"]["accord"]
        self._claim_reward_once("reward.bmb2.jorvik_outcome", "accord", xp=row["xp"], gp=row["gp"])
        self.state.jorvik_resolution = "accord"
        for fid, key in (
            ("faction.bm.jorvik", "jorvik_delta"),
            ("faction.bm.grand_kingdom", "grand_kingdom_delta"),
            ("faction.bm.greywood_court", "greywood_delta"),
        ):
            if row[key]:
                apply_standing_delta(
                    self.state.k1_factions,
                    faction_id=fid,
                    delta=row[key],
                    event_id=f"evt.bmb2.jorvik_accord.{fid}",
                    current_round=self.state.elapsed_rounds,
                    reason="Signed pragmatic cold-peace trade accord with Lord Maracan at Jorvik.",
                    factions=BLACKMARSH_ALL_FACTIONS,
                )
        return {
            "resolution": "accord",
            "xp": row["xp"],
            "gp": row["gp"],
            "ending": self.texts["bmb2.jorvik.ending_accord"],
        }

    def confront_maracan_retainers(self) -> dict[str, Any]:
        """Bounded 4-unit manor-court confrontation against Lord Maracan, Knight champion, and 2 Guards."""
        enc_id = "encounter.bmb2.maracan_court"
        if self.state.location != "loc.bmb2.jorvik_manor":
            raise ValueError("must_be_at_jorvik_manor")
        if self.state.jorvik_resolution is not None:
            raise ValueError(f"jorvik_already_resolved:{self.state.jorvik_resolution}")
        enc = self.encs_by_id[enc_id]
        row = self.fixture.rewards["reward.bmb2.jorvik_outcome"]["confrontation"]
        self._claim_reward_once("reward.bmb2.jorvik_outcome", "confrontation", xp=row["xp"], gp=row["gp"])
        self.state.encounters[enc_id] = "combat"
        self.state.salvage_pool[enc_id] = [g for c in enc.combatants for g in c.recoverable_gear]
        self.state.jorvik_resolution = "confrontation"
        for fid, key in (
            ("faction.bm.jorvik", "jorvik_delta"),
            ("faction.bm.grand_kingdom", "grand_kingdom_delta"),
            ("faction.bm.greywood_court", "greywood_delta"),
            ("faction.bm.rangers", "rangers_delta"),
        ):
            if row[key]:
                apply_standing_delta(
                    self.state.k1_factions,
                    faction_id=fid,
                    delta=row[key],
                    event_id=f"evt.bmb2.jorvik_confrontation.{fid}",
                    current_round=self.state.elapsed_rounds,
                    reason="Defeated Lord Maracan's armed retainers and exposed forged briefs.",
                    factions=BLACKMARSH_ALL_FACTIONS,
                )
        return {
            "resolution": "confrontation",
            "tactical_enemies": len(enc.combatants),
            "xp": row["xp"],
            "gp": row["gp"],
            "ending": self.texts["bmb2.jorvik.ending_confrontation"],
        }

    def _claim_reward_once(self, event_id: str, variant: str, *, xp: int, gp: int) -> None:
        if event_id in self.state.claimed_rewards:
            raise ValueError(f"reward_already_claimed:{event_id}")
        self.state.claimed_rewards[event_id] = variant
        self.state.party_xp += xp
        self.state.party_gp += gp


# ---------------------------------------------------------------------------
# Non-Destructive Borders Slice Entry, Resume & Promotion Resolver (R6 P5)
# ---------------------------------------------------------------------------

BordersSliceName = Literal["slice1", "slice2"]
BordersEntryOutcome = Literal[
    "created_slice1",
    "created_slice2",
    "resumed_slice1",
    "promoted_slice1_to_slice2",
    "resumed_slice2",
    "preserved_slice2_over_slice1",
]
VALID_BORDERS_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})


def resolve_borders_slice_entry(
    *,
    current_slice: str | None,
    current_snapshot_json: str | None,
    requested_slice: str,
    units: dict[str, Any] | None = None,
    party_gp: int = 100,
    party_size: int = 4,
    seed: int | None = None,
) -> tuple[BordersSlice1Session | BordersSlice2Session, BordersSliceName, BordersEntryOutcome]:
    """Resolve Borders entry, resume, or Slice 1 -> Slice 2 promotion without data loss.

    Guarantees:
    - Explicit first entry (no existing snapshot) creates either supported slice cleanly.
    - Re-entering Slice 1 resumes the existing Slice 1 snapshot without resetting it.
    - Advancing Slice 1 -> Slice 2 upgrades losslessly (preserving K1/K3 ledgers,
      inventory, discoveries/flags/caches, quests, salvage, and one-time claimed rewards).
    - Re-entering Slice 2 or repeating advancement when already in Slice 2 is strictly
      idempotent (returns the existing progressed Slice 2 snapshot without resetting).
    - Requesting Slice 1 when a Slice 2 snapshot already exists NEVER overwrites or
      downgrades; it preserves and resumes the existing progressed Slice 2 snapshot.
    - Unknown requested slices or inconsistent stored `(slice, snapshot)` pairs fail closed.
    """
    if type(requested_slice) is not str or requested_slice not in VALID_BORDERS_SLICES:
        raise ValueError(f"invalid_borders_slice:{requested_slice!r}")

    has_snapshot = bool(current_snapshot_json)
    if has_snapshot and current_slice not in VALID_BORDERS_SLICES:
        raise ValueError(f"invalid_stored_borders_slice:{current_slice!r}")
    if not has_snapshot and current_slice is not None:
        raise ValueError(f"missing_stored_borders_snapshot:{current_slice!r}")

    resolved_size = max(1, min(4, int(party_size)))

    if not has_snapshot:
        if requested_slice == "slice1":
            sess1 = BordersSlice1Session(
                units=units,
                party_gp=party_gp,
                party_size=resolved_size,
                seed=42 if seed is None else seed,
            )
            return sess1, "slice1", "created_slice1"
        sess2 = BordersSlice2Session(
            units=units,
            party_gp=party_gp,
            party_size=resolved_size,
            seed=107 if seed is None else seed,
        )
        return sess2, "slice2", "created_slice2"

    assert current_snapshot_json is not None
    if current_slice == "slice1":
        if requested_slice == "slice1":
            sess1 = BordersSlice1Session.from_snapshot_json(
                current_snapshot_json,
                units=units,
                seed=42 if seed is None else seed,
            )
            return sess1, "slice1", "resumed_slice1"
        sess2 = BordersSlice2Session.from_slice1_snapshot(
            current_snapshot_json,
            units=units,
            party_size=resolved_size,
            seed=107 if seed is None else seed,
        )
        return sess2, "slice2", "promoted_slice1_to_slice2"

    # current_slice == "slice2": always prefer and resume the progressed Slice 2 snapshot.
    sess2 = BordersSlice2Session.from_snapshot_json(
        current_snapshot_json,
        units=units,
        party_size=resolved_size,
        seed=107 if seed is None else seed,
    )
    outcome: BordersEntryOutcome = (
        "resumed_slice2" if requested_slice == "slice2" else "preserved_slice2_over_slice1"
    )
    return sess2, "slice2", outcome

