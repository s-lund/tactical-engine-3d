"""K3 Campaign Primitives — Regional Travel, Supplies, Clocks, Signals & Wilderness Camp.

Framework-independent Pydantic v2 models and pure deterministic resolvers for
Schema-13 campaign saves (reusable across Blackmarsh Borders, Atacyl's Legacy,
Raven, Vasan, and Smoking Bay arcs). Zero imports from `campaign_state.py`,
`district.py`, or any external client module.

Canonical rules:
- Travel Pace, Exhaustion, Short Rest, Long Rest, Dehydration/Malnutrition,
  and Surprise, `rules/SRD_CC_v5.2.pdf` (Playing the Game / Rules Glossary).
- Spell Descriptions: Alarm (p. 107), Create Food and Water (p. 120),
  Create or Destroy Water (p. 121), Goodberry (p. 137), Rope Trick (p. 159),
  Tiny Hut (p. 169), `rules/SRD_CC_v5.2.pdf`; attribution in `NOTICE`.
- Blackmarsh geography: 5-mile hexes, `Blackmarsh_Ver_11.rtf.txt` (L12, L152–153,
  L204–205, L218–219), Robert S. Conley (CC BY 4.0).
"""
from __future__ import annotations

import math
import random
from typing import Annotated, Any, Iterable, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Exact SRD 5.2 round conversions (1 round = 6 seconds).
ROUNDS_PER_MINUTE = 10
ROUNDS_PER_HOUR = 600
ROUNDS_PER_SHORT_REST = 600       # 1 hour
ROUNDS_PER_LONG_REST = 4_800      # 8 hours
ROUNDS_PER_TRAVEL_DAY = 4_800     # 8-hour march (24 miles normal pace, SRD 5.2)
ROUNDS_PER_DAY = 14_400           # 24 hours
MILES_PER_BLACKMARSH_HEX = 5      # Blackmarsh_Ver_11.rtf.txt L12

# SRD 5.2 Create Food and Water (p. 120): sustains up to 15 Humanoids for 24 hours.
CREATE_FOOD_AND_WATER_MAX_HUMANOIDS = 15
# SRD 5.2 Goodberry (p. 137): 1 berry sustains 1 creature for 1 day (24 hr).
GOODBERRY_DURATION_ROUNDS = ROUNDS_PER_DAY

TravelMode = Literal["overland_road", "overland_wilderness", "coastal_charter", "forced_march"]
ClockStatus = Literal["dormant", "active", "paused", "resolved", "expired"]
TriggerMode = Literal["hook_triggered", "global_tick"]
SignalStatus = Literal["unlit", "lit", "relayed", "extinguished", "intercepted"]
ShelterKind = Literal["open_camp", "alarm_only", "rope_trick", "tiny_hut", "fortified"]
ApproachDirection = Literal["N", "S", "E", "W"]
ScoutingOutcome = Literal["undetected", "spotted_distant", "ambushed", "mutual_sight"]

Nat = Annotated[int, Field(strict=True, ge=0)]
PosInt = Annotated[int, Field(strict=True, ge=1)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Specifications (authoring / route / clock declarations)
# ---------------------------------------------------------------------------


class TravelLegSpec(StrictModel):
    """Authored regional overland or coastal crossing between two locales."""

    leg_id: str = Field(pattern=r"^leg\.[a-z0-9_.-]+$")
    origin: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    mode: TravelMode
    hexes: PosInt
    duration_rounds: PosInt
    charter_cost_gp: Nat = 0
    rations_per_day: Nat = 1
    interrupt_chance_pct: Annotated[int, Field(strict=True, ge=0, le=100)] = 0
    interrupt_encounter_id: str | None = None
    approach_direction: ApproachDirection = "S"
    distant_warning_note: str | None = None  # e.g., 0702 2-mile smoke plume


class AwayClockSpec(StrictModel):
    """Regional away-time clock (Grill Q2: explicit trigger-on-hook default)."""

    clock_id: str = Field(pattern=r"^clock\.[a-z0-9_.-]+$")
    label: str = Field(min_length=1)
    source_anchor: str = Field(min_length=1)
    trigger_mode: TriggerMode = "hook_triggered"
    deadline_rounds: PosInt
    stage_thresholds_rounds: tuple[int, ...] = ()
    stage_ids: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _matching_stages(self) -> AwayClockSpec:
        if len(self.stage_thresholds_rounds) != len(self.stage_ids):
            raise ValueError("clock_stage_threshold_length_mismatch")
        prev = 0
        for t in self.stage_thresholds_rounds:
            if t <= prev or t > self.deadline_rounds:
                raise ValueError("clock_stage_thresholds_must_strictly_increase_within_deadline")
            prev = t
        return self


class SignalBeaconSpec(StrictModel):
    """Coastal or border signal tower relay (e.g., 0912 Fishing Island -> 0913)."""

    signal_id: str = Field(pattern=r"^signal\.[a-z0-9_.-]+$")
    origin_hex: str = Field(min_length=1)
    relay_destinations: tuple[str, ...] = Field(min_length=1)
    relay_delay_rounds: PosInt = 30  # 3 minutes to ignite & relay across sightline towers


class LargeForceStageSpec(StrictModel):
    """One bounded tactical intervention against a large source force (never 115 units)."""

    stage_id: str = Field(min_length=1)
    kind: Literal["vanguard_outriders", "supply_or_signal_sabotage", "command_tent_strike"]
    encounter_id: str | None = None
    morale_impact: PosInt = 1
    max_tactical_enemies: Annotated[int, Field(strict=True, ge=1, le=8)] = 6


# ---------------------------------------------------------------------------
# Durable Schema-13 state models (`State.k3_travel`)
# ---------------------------------------------------------------------------


class SupplyLedger(StrictModel):
    rations_days: Nat = 0
    water_days: Nat = 0
    conjured_food_until_round: Nat | None = None
    conjured_water_until_round: Nat | None = None
    days_without_food: Nat = 0
    days_without_water: Nat = 0
    travel_exhaustion: dict[str, Annotated[int, Field(strict=True, ge=0, le=6)]] = Field(default_factory=dict)


class AwayClockState(StrictModel):
    clock_id: str = Field(pattern=r"^clock\.[a-z0-9_.-]+$")
    status: ClockStatus = "dormant"
    trigger_mode: TriggerMode = "hook_triggered"
    started_round: Nat | None = None
    elapsed_rounds: Nat = 0
    deadline_rounds: PosInt
    stage: Nat = 0
    max_stages: Nat = 0
    stages_fired: list[str] = Field(default_factory=list)
    resolution_outcome: str | None = None

    @model_validator(mode="after")
    def _clock_invariants(self) -> AwayClockState:
        if self.status == "dormant" and self.elapsed_rounds != 0:
            raise ValueError(f"dormant_clock_has_elapsed_rounds:{self.clock_id}")
        if self.stage > self.max_stages:
            raise ValueError(f"clock_stage_exceeds_max:{self.clock_id}")
        if len(self.stages_fired) != len(set(self.stages_fired)):
            raise ValueError(f"duplicate_clock_stage_fired:{self.clock_id}")
        return self


class SignalBeaconState(StrictModel):
    signal_id: str = Field(pattern=r"^signal\.[a-z0-9_.-]+$")
    status: SignalStatus = "unlit"
    lit_round: Nat | None = None
    relay_delay_rounds: PosInt = 30
    arrived_destinations: list[str] = Field(default_factory=list)


class LargeForceState(StrictModel):
    """Reusable abstraction for large regional forces (e.g. 0107's 115 brigands)."""

    force_id: str = Field(pattern=r"^force\.[a-z0-9_.-]+$")
    nominal_force_size: PosInt
    clock_id: str | None = None
    completed_stages: list[str] = Field(default_factory=list)
    morale_disruption: Nat = 0
    signal_warned: bool = False
    resolved: bool = False
    outcome: str | None = None


class CampSessionState(StrictModel):
    location_id: str = Field(min_length=1)
    shelter_kind: ShelterKind
    watch_order: list[str] = Field(default_factory=list)
    interrupt_encounter_id: str | None = None
    interrupt_resolved: bool = False
    interrupt_blocked_by: str | None = None
    surprise_prevented_by: str | None = None
    started_round: Nat = 0


class TravelApproachContext(StrictModel):
    """Backend-owned approach payload feeding into `deployment.py` & Surprise."""

    route_id: str = Field(min_length=1)
    encounter_id: str = Field(min_length=1)
    approach_direction: ApproachDirection = "S"
    party_surprised: bool = False
    enemy_surprised: bool = False
    scouting_outcome: ScoutingOutcome = "mutual_sight"
    distance_note: str = ""
    prep_window_available: bool = False


class TravelLegReceipt(StrictModel):
    leg_id: str = Field(min_length=1)
    origin: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    mode: TravelMode
    hexes: PosInt
    rounds_elapsed: PosInt
    charter_gp_spent: Nat = 0
    rations_spent: Nat = 0
    provision_source: Literal["none", "rations", "goodberry", "create_food_and_water", "starving"] = "none"
    interrupt_triggered: bool = False
    clock_transitions: list[str] = Field(default_factory=list)
    signals_relayed: list[str] = Field(default_factory=list)
    completed_round: Nat = 0


class TravelLedgerState(StrictModel):
    """Exact Schema-13 payload for `State.k3_travel`."""

    supplies: SupplyLedger = Field(default_factory=SupplyLedger)
    clocks: dict[str, AwayClockState] = Field(default_factory=dict)
    signals: dict[str, SignalBeaconState] = Field(default_factory=dict)
    large_forces: dict[str, LargeForceState] = Field(default_factory=dict)
    active_camp: CampSessionState | None = None
    pending_approach: TravelApproachContext | None = None
    travel_log: list[TravelLegReceipt] = Field(default_factory=list)

    @model_validator(mode="after")
    def _matching_keys(self) -> TravelLedgerState:
        for key, clock in self.clocks.items():
            if key != clock.clock_id:
                raise ValueError(f"k3_clock_key_mismatch:{key}")
        for key, sig in self.signals.items():
            if key != sig.signal_id:
                raise ValueError(f"k3_signal_key_mismatch:{key}")
        for key, force in self.large_forces.items():
            if key != force.force_id:
                raise ValueError(f"k3_force_key_mismatch:{key}")
        return self


# ---------------------------------------------------------------------------
# Spell & Camp Protection Inspection (duck-typed against Unit.spell_modifiers)
# ---------------------------------------------------------------------------


class CampSpellProtection(StrictModel):
    """Snapshot of active SRD 5.2 camp & survival spells read from party units."""

    tiny_hut_active: bool = False
    rope_trick_active: bool = False
    alarm_active: bool = False
    alarm_mode: str | None = None
    goodberries_available: Nat = 0
    create_food_active: bool = False
    create_water_active: bool = False


def inspect_party_camp_spells(
    units: Any,
    *,
    location_id: str,
    current_round: int,
    supplies: SupplyLedger,
) -> CampSpellProtection:
    """Read existing `district_w4.py` spell modifiers + `SupplyLedger` conjured food/water.

    Compatible with `dict[str, models.Unit]`, `list[Unit]`, or lightweight test doubles
    carrying `.dead`, `.hp`, and `.spell_modifiers`.
    """
    rows = list(units.values()) if isinstance(units, dict) else list(units)
    tiny_hut = False
    rope_trick = False
    alarm_active = False
    alarm_mode: str | None = None
    goodberries = 0

    for unit in rows:
        dead = bool(getattr(unit, "dead", False))
        hp = int(getattr(unit, "hp", 1))
        mods = getattr(unit, "spell_modifiers", None) or {}
        if not isinstance(mods, dict):
            continue
        if not dead and hp > 0:
            shelter = mods.get("district_shelter")
            if (
                isinstance(shelter, dict)
                and shelter.get("location") == location_id
                and int(shelter.get("expires_round", 0)) > current_round
            ):
                if shelter.get("kind") == "tiny_hut":
                    tiny_hut = True
                elif shelter.get("kind") == "rope_trick":
                    rope_trick = True
        if not dead:
            alarm = mods.get("district_alarm")
            if (
                isinstance(alarm, dict)
                and alarm.get("location") == location_id
                and int(alarm.get("expires_round", 0)) > current_round
            ):
                alarm_active = True
                alarm_mode = str(alarm.get("mode", "mental"))
            berries = mods.get("goodberries")
            if isinstance(berries, dict) and int(berries.get("expires_round", 0)) > current_round:
                goodberries += max(0, int(berries.get("count", 0)))

    create_food = (
        supplies.conjured_food_until_round is not None
        and supplies.conjured_food_until_round > current_round
    )
    create_water = (
        supplies.conjured_water_until_round is not None
        and supplies.conjured_water_until_round > current_round
    )
    return CampSpellProtection(
        tiny_hut_active=tiny_hut,
        rope_trick_active=rope_trick,
        alarm_active=alarm_active,
        alarm_mode=alarm_mode,
        goodberries_available=goodberries,
        create_food_active=create_food,
        create_water_active=create_water,
    )


def _consume_goodberries(units: Any, count_needed: int, current_round: int) -> bool:
    """Atomically deduct `count_needed` unexpired goodberries across party units."""
    rows = list(units.values()) if isinstance(units, dict) else list(units)
    available = 0
    eligible: list[dict] = []
    for unit in rows:
        if getattr(unit, "dead", False):
            continue
        mods = getattr(unit, "spell_modifiers", None)
        if not isinstance(mods, dict):
            continue
        berries = mods.get("goodberries")
        if isinstance(berries, dict) and int(berries.get("expires_round", 0)) > current_round:
            c = max(0, int(berries.get("count", 0)))
            if c > 0:
                available += c
                eligible.append(berries)
    if available < count_needed:
        return False
    remaining = count_needed
    for berries in eligible:
        take = min(remaining, int(berries["count"]))
        berries["count"] = int(berries["count"]) - take
        remaining -= take
        if remaining == 0:
            break
    return True


def register_create_food_and_water(
    ledger: TravelLedgerState,
    *,
    current_round: int,
) -> None:
    """Record a Create Food and Water casting (SRD 5.2 p. 120: 24-hr nourishment for <=15)."""
    ledger.supplies.conjured_food_until_round = current_round + ROUNDS_PER_DAY
    ledger.supplies.conjured_water_until_round = current_round + ROUNDS_PER_DAY


def restock_supplies(
    ledger: TravelLedgerState,
    *,
    rations_days: int = 0,
    water_days: int = 0,
) -> SupplyLedger:
    if rations_days < 0 or water_days < 0:
        raise ValueError("restock_must_be_non_negative")
    ledger.supplies.rations_days += rations_days
    ledger.supplies.water_days += water_days
    return ledger.supplies


def consume_daily_provisions(
    ledger: TravelLedgerState,
    *,
    units: Any,
    party_size: int,
    days: int,
    current_round: int,
    hero_ids: list[str] | tuple[str, ...] = (),
    water_available_locally: bool = True,
) -> tuple[int, Literal["none", "rations", "goodberry", "create_food_and_water", "starving"]]:
    """Consume food/water for `days` of travel or wilderness camping (strict SRD 5.2).

    Priority:
    1. Active `Create Food and Water` (SRD 5.2 p. 120, <= 15 Humanoids, 24 hr)
    2. Unexpired `Goodberry` berries (SRD 5.2 p. 137, 1 berry per hero per day)
    3. Mundane `SupplyLedger.rations_days`
    4. Otherwise increments `days_without_food` and applies travel Exhaustion after 3+ days
       (SRD 5.2 Malnutrition threshold) or immediate Dehydration on dry routes.
    """
    if days <= 0 or party_size <= 0:
        return 0, "none"

    supplies = ledger.supplies
    rations_spent = 0
    source_used: Literal["none", "rations", "goodberry", "create_food_and_water", "starving"] = "none"

    for _ in range(days):
        food_satisfied = False
        water_satisfied = water_available_locally

        if (
            supplies.conjured_food_until_round is not None
            and supplies.conjured_food_until_round > current_round
            and party_size <= CREATE_FOOD_AND_WATER_MAX_HUMANOIDS
        ):
            food_satisfied = True
            water_satisfied = True
            source_used = "create_food_and_water"
        elif _consume_goodberries(units, party_size, current_round):
            food_satisfied = True
            source_used = "goodberry"
        elif supplies.rations_days > 0:
            supplies.rations_days -= 1
            rations_spent += 1
            food_satisfied = True
            source_used = "rations"

        if not water_satisfied:
            if (
                supplies.conjured_water_until_round is not None
                and supplies.conjured_water_until_round > current_round
            ):
                water_satisfied = True
            elif supplies.water_days > 0:
                supplies.water_days -= 1
                water_satisfied = True

        if food_satisfied:
            supplies.days_without_food = 0
        else:
            supplies.days_without_food += 1
            source_used = "starving"
            if supplies.days_without_food > 3:
                for hid in hero_ids:
                    cur = supplies.travel_exhaustion.get(hid, 0)
                    supplies.travel_exhaustion[hid] = min(6, cur + 1)

        if water_satisfied:
            supplies.days_without_water = 0
        else:
            supplies.days_without_water += 1
            for hid in hero_ids:
                cur = supplies.travel_exhaustion.get(hid, 0)
                supplies.travel_exhaustion[hid] = min(6, cur + 1)

    return rations_spent, source_used


# ---------------------------------------------------------------------------
# Away-time clocks, signal relays & large-force abstractions
# ---------------------------------------------------------------------------


def initialize_travel_ledger(
    *,
    clocks: dict[str, AwayClockSpec] | None = None,
    signals: dict[str, SignalBeaconSpec] | None = None,
    large_forces: dict[str, tuple[int, str | None]] | None = None,
    initial_rations_days: int = 4,
    initial_water_days: int = 4,
) -> TravelLedgerState:
    clock_states: dict[str, AwayClockState] = {}
    for cid, spec in (clocks or {}).items():
        clock_states[cid] = AwayClockState(
            clock_id=cid,
            status="active" if spec.trigger_mode == "global_tick" else "dormant",
            trigger_mode=spec.trigger_mode,
            started_round=0 if spec.trigger_mode == "global_tick" else None,
            elapsed_rounds=0,
            deadline_rounds=spec.deadline_rounds,
            stage=0,
            max_stages=len(spec.stage_ids),
        )
    signal_states: dict[str, SignalBeaconState] = {}
    for sid, spec in (signals or {}).items():
        signal_states[sid] = SignalBeaconState(
            signal_id=sid,
            status="unlit",
            relay_delay_rounds=spec.relay_delay_rounds,
        )
    force_states: dict[str, LargeForceState] = {}
    for fid, (size, cid) in (large_forces or {}).items():
        force_states[fid] = LargeForceState(
            force_id=fid,
            nominal_force_size=size,
            clock_id=cid,
        )
    return TravelLedgerState(
        supplies=SupplyLedger(rations_days=initial_rations_days, water_days=initial_water_days),
        clocks=clock_states,
        signals=signal_states,
        large_forces=force_states,
    )


def activate_clock(
    ledger: TravelLedgerState,
    clock_id: str,
    *,
    current_round: int,
) -> AwayClockState:
    """Trigger a dormant hook-triggered clock when the party discovers/accepts the hook."""
    if clock_id not in ledger.clocks:
        raise ValueError(f"unknown_clock:{clock_id}")
    clock = ledger.clocks[clock_id]
    if clock.status in {"resolved", "expired"}:
        raise ValueError(f"cannot_reactivate_terminal_clock:{clock_id}")
    if clock.status == "dormant":
        clock.status = "active"
        clock.started_round = current_round
    elif clock.status == "paused":
        clock.status = "active"
    return clock


def resolve_clock(
    ledger: TravelLedgerState,
    clock_id: str,
    *,
    outcome: str,
) -> AwayClockState:
    if clock_id not in ledger.clocks:
        raise ValueError(f"unknown_clock:{clock_id}")
    clock = ledger.clocks[clock_id]
    if clock.status == "expired":
        raise ValueError(f"clock_already_expired:{clock_id}")
    clock.status = "resolved"
    clock.resolution_outcome = outcome
    return clock


def light_signal_beacon(
    ledger: TravelLedgerState,
    signal_id: str,
    *,
    current_round: int,
) -> SignalBeaconState:
    """Ignite a watchtower signal fire (e.g., 0912 Fishing Island)."""
    if signal_id not in ledger.signals:
        raise ValueError(f"unknown_signal:{signal_id}")
    beacon = ledger.signals[signal_id]
    if beacon.status == "intercepted":
        raise ValueError(f"signal_intercepted:{signal_id}")
    if beacon.status in {"unlit", "extinguished"}:
        beacon.status = "lit"
        beacon.lit_round = current_round
    return beacon


def advance_clocks_and_signals(
    ledger: TravelLedgerState,
    *,
    delta_rounds: int,
    new_current_round: int,
    clock_specs: dict[str, AwayClockSpec],
    signal_specs: dict[str, SignalBeaconSpec] | None = None,
) -> tuple[list[str], list[str]]:
    """Deterministically advance ONLY active clocks and lit signal relays by `delta_rounds`.

    Dormant clocks never tick. Wall-clock time is never read.
    Returns `(clock_transitions, signals_relayed)`.
    """
    if delta_rounds < 0:
        raise ValueError("negative_round_delta")
    transitions: list[str] = []
    relayed: list[str] = []
    if delta_rounds == 0:
        return transitions, relayed

    for cid, clock in ledger.clocks.items():
        if clock.status != "active":
            continue
        spec = clock_specs.get(cid)
        clock.elapsed_rounds += delta_rounds
        if spec is not None:
            for idx, (threshold, sid) in enumerate(zip(spec.stage_thresholds_rounds, spec.stage_ids), start=1):
                if clock.elapsed_rounds >= threshold and sid not in clock.stages_fired:
                    clock.stages_fired.append(sid)
                    clock.stage = max(clock.stage, idx)
                    transitions.append(f"{cid}:{sid}")
        if clock.elapsed_rounds >= clock.deadline_rounds:
            clock.status = "expired"
            clock.resolution_outcome = clock.resolution_outcome or "deadline_expired"
            transitions.append(f"{cid}:expired")

    specs = signal_specs or {}
    for sid, beacon in ledger.signals.items():
        if beacon.status != "lit" or beacon.lit_round is None:
            continue
        if new_current_round - beacon.lit_round >= beacon.relay_delay_rounds:
            beacon.status = "relayed"
            sspec = specs.get(sid)
            if sspec is not None:
                for dest in sspec.relay_destinations:
                    if dest not in beacon.arrived_destinations:
                        beacon.arrived_destinations.append(dest)
            relayed.append(sid)

    return transitions, relayed


def record_large_force_stage(
    ledger: TravelLedgerState,
    *,
    force_id: str,
    stage: LargeForceStageSpec,
    signal_warned: bool = False,
) -> LargeForceState:
    """Record completion of one bounded tactical stage against a large force (e.g. 0107)."""
    if force_id not in ledger.large_forces:
        raise ValueError(f"unknown_large_force:{force_id}")
    force = ledger.large_forces[force_id]
    if stage.stage_id in force.completed_stages:
        raise ValueError(f"large_force_stage_already_completed:{stage.stage_id}")
    force.completed_stages.append(stage.stage_id)
    force.morale_disruption += stage.morale_impact
    if signal_warned:
        force.signal_warned = True
    if stage.kind == "command_tent_strike":
        force.resolved = True
        force.outcome = "command_broken"
        if force.clock_id and force.clock_id in ledger.clocks:
            if ledger.clocks[force.clock_id].status == "active":
                resolve_clock(ledger, force.clock_id, outcome="command_broken")
    return force


# ---------------------------------------------------------------------------
# Overland / Coastal Travel Execution & Wilderness Camping
# ---------------------------------------------------------------------------


def execute_travel_leg(
    ledger: TravelLedgerState,
    spec: TravelLegSpec,
    *,
    current_round: int,
    units: Any,
    party_size: int,
    party_gp: int,
    clock_specs: dict[str, AwayClockSpec],
    signal_specs: dict[str, SignalBeaconSpec] | None = None,
    rng: random.Random | None = None,
    hero_ids: list[str] | tuple[str, ...] = (),
    scouting_check_succeeded: bool = False,
) -> tuple[TravelLegReceipt, int]:
    """Execute one authored regional travel leg atomically.

    Returns `(receipt, new_current_round)`. Charter fee validation happens before
    any state mutation. Travel-derived approach context is stored in
    `ledger.pending_approach` when an interrupt or distant-warning encounter applies.
    """
    if party_gp < spec.charter_cost_gp:
        raise ValueError(f"insufficient_charter_gp:need={spec.charter_cost_gp},have={party_gp}")

    new_round = current_round + spec.duration_rounds
    travel_days = max(1, math.ceil(spec.duration_rounds / ROUNDS_PER_DAY)) if spec.rations_per_day > 0 else 0
    rations_spent, prov_source = consume_daily_provisions(
        ledger,
        units=units,
        party_size=party_size,
        days=travel_days,
        current_round=current_round,
        hero_ids=hero_ids,
        water_available_locally=(spec.mode != "forced_march"),
    )
    clock_transitions, signals_relayed = advance_clocks_and_signals(
        ledger,
        delta_rounds=spec.duration_rounds,
        new_current_round=new_round,
        clock_specs=clock_specs,
        signal_specs=signal_specs,
    )

    # Clear active stationary camp when departing.
    ledger.active_camp = None

    interrupt_triggered = False
    if spec.interrupt_chance_pct > 0 and spec.interrupt_encounter_id is not None:
        roller = rng if rng is not None else random.Random(0)
        roll_100 = roller.randint(1, 100)
        if roll_100 <= spec.interrupt_chance_pct:
            interrupt_triggered = True
            ledger.pending_approach = TravelApproachContext(
                route_id=spec.leg_id,
                encounter_id=spec.interrupt_encounter_id,
                approach_direction=spec.approach_direction,
                party_surprised=not scouting_check_succeeded,
                enemy_surprised=False,
                scouting_outcome="mutual_sight" if scouting_check_succeeded else "ambushed",
                distance_note=f"Encountered along {spec.leg_id} ({spec.mode}).",
                prep_window_available=scouting_check_succeeded,
            )
    elif spec.distant_warning_note and spec.interrupt_encounter_id:
        # Non-random visible landmark approach (e.g., 0702 2-mile Troll cooking smoke).
        ledger.pending_approach = TravelApproachContext(
            route_id=spec.leg_id,
            encounter_id=spec.interrupt_encounter_id,
            approach_direction=spec.approach_direction,
            party_surprised=False,
            enemy_surprised=scouting_check_succeeded,
            scouting_outcome="spotted_distant",
            distance_note=spec.distant_warning_note,
            prep_window_available=True,
        )

    receipt = TravelLegReceipt(
        leg_id=spec.leg_id,
        origin=spec.origin,
        destination=spec.destination,
        mode=spec.mode,
        hexes=spec.hexes,
        rounds_elapsed=spec.duration_rounds,
        charter_gp_spent=spec.charter_cost_gp,
        rations_spent=rations_spent,
        provision_source=prov_source,
        interrupt_triggered=interrupt_triggered,
        clock_transitions=clock_transitions,
        signals_relayed=signals_relayed,
        completed_round=new_round,
    )
    ledger.travel_log.append(receipt)
    return receipt, new_round


class CampRestOutcome(StrictModel):
    rest_kind: Literal["short", "long"]
    shelter_kind: ShelterKind
    rounds_elapsed: PosInt
    completed_undisturbed: bool
    interrupt_triggered: bool = False
    interrupt_blocked_by: str | None = None
    surprise_prevented_by: str | None = None
    rations_spent: Nat = 0
    provision_source: Literal["none", "rations", "goodberry", "create_food_and_water", "starving"] = "none"
    approach: TravelApproachContext | None = None
    clock_transitions: list[str] = Field(default_factory=list)
    signals_relayed: list[str] = Field(default_factory=list)


def resolve_wilderness_camp(
    ledger: TravelLedgerState,
    *,
    location_id: str,
    rest_kind: Literal["short", "long"],
    fortified: bool,
    current_round: int,
    units: Any,
    party_size: int,
    clock_specs: dict[str, AwayClockSpec],
    signal_specs: dict[str, SignalBeaconSpec] | None = None,
    interrupt_chance_pct: int = 25,
    interrupt_encounter_id: str | None = None,
    watch_perception_succeeded: bool = False,
    watch_order: list[str] | tuple[str, ...] = (),
    hero_ids: list[str] | tuple[str, ...] = (),
    rng: random.Random | None = None,
) -> tuple[CampRestOutcome, int]:
    """Resolve a wilderness or fortified rest with strict SRD 5.2 camp spell rules (Grill Q3).

    - `Tiny Hut`: blocks random non-magical night ambushes during Long/Short Rest.
    - `Rope Trick`: blocks random interrupts during Short Rest (1 hr duration).
    - `Alarm`: does not stop foes approaching, but guarantees `party_surprised=False`.
    - `Goodberry` / `Create Food and Water`: satisfy daily Long Rest rations cleanly.
    """
    protection = inspect_party_camp_spells(
        units,
        location_id=location_id,
        current_round=current_round,
        supplies=ledger.supplies,
    )
    if fortified:
        shelter: ShelterKind = "fortified"
    elif protection.tiny_hut_active:
        shelter = "tiny_hut"
    elif rest_kind == "short" and protection.rope_trick_active:
        shelter = "rope_trick"
    elif protection.alarm_active:
        shelter = "alarm_only"
    else:
        shelter = "open_camp"

    rounds = ROUNDS_PER_LONG_REST if rest_kind == "long" else ROUNDS_PER_SHORT_REST
    roller = rng if rng is not None else random.Random(0)

    interrupt_rolled = (
        not fortified
        and interrupt_chance_pct > 0
        and interrupt_encounter_id is not None
        and roller.randint(1, 100) <= interrupt_chance_pct
    )

    blocked_by: str | None = None
    surprise_prevented_by: str | None = None
    approach: TravelApproachContext | None = None
    interrupt_triggered = False

    if interrupt_rolled:
        if shelter == "tiny_hut":
            blocked_by = "tiny_hut"
        elif shelter == "rope_trick" and rest_kind == "short":
            blocked_by = "rope_trick"
        else:
            interrupt_triggered = True
            # Interrupt hits midway through camp watch (half rest duration).
            rounds = rounds // 2
            if protection.alarm_active:
                party_surprised = False
                surprise_prevented_by = f"alarm:{protection.alarm_mode or 'mental'}"
            elif watch_perception_succeeded:
                party_surprised = False
                surprise_prevented_by = "watch_perception"
            else:
                party_surprised = True
            approach = TravelApproachContext(
                route_id=f"camp:{location_id}",
                encounter_id=interrupt_encounter_id,
                approach_direction="N",
                party_surprised=party_surprised,
                enemy_surprised=False,
                scouting_outcome="mutual_sight" if not party_surprised else "ambushed",
                distance_note=(
                    f"Camp watch alerted by {surprise_prevented_by}."
                    if surprise_prevented_by
                    else "Night raiders strike the open camp before the watch reacts."
                ),
                prep_window_available=False,
            )
            ledger.pending_approach = approach

    new_round = current_round + rounds
    rations_spent = 0
    prov_source: Literal["none", "rations", "goodberry", "create_food_and_water", "starving"] = "none"
    if rest_kind == "long" and not interrupt_triggered:
        rations_spent, prov_source = consume_daily_provisions(
            ledger,
            units=units,
            party_size=party_size,
            days=1,
            current_round=current_round,
            hero_ids=hero_ids,
        )

    clock_transitions, signals_relayed = advance_clocks_and_signals(
        ledger,
        delta_rounds=rounds,
        new_current_round=new_round,
        clock_specs=clock_specs,
        signal_specs=signal_specs,
    )

    ledger.active_camp = CampSessionState(
        location_id=location_id,
        shelter_kind=shelter,
        watch_order=list(watch_order),
        interrupt_encounter_id=interrupt_encounter_id if interrupt_triggered else None,
        interrupt_resolved=not interrupt_triggered,
        interrupt_blocked_by=blocked_by,
        surprise_prevented_by=surprise_prevented_by,
        started_round=current_round,
    )

    outcome = CampRestOutcome(
        rest_kind=rest_kind,
        shelter_kind=shelter,
        rounds_elapsed=rounds,
        completed_undisturbed=not interrupt_triggered,
        interrupt_triggered=interrupt_triggered,
        interrupt_blocked_by=blocked_by,
        surprise_prevented_by=surprise_prevented_by,
        rations_spent=rations_spent,
        provision_source=prov_source,
        approach=approach,
        clock_transitions=clock_transitions,
        signals_relayed=signals_relayed,
    )
    return outcome, new_round


resolve_wilderness_rest = resolve_wilderness_camp


def validate_travel_ledger(
    ledger: TravelLedgerState,
    *,
    clock_specs: dict[str, AwayClockSpec],
    signal_specs: dict[str, SignalBeaconSpec] | None = None,
    force_specs: dict[str, tuple[int, str | None]] | None = None,
    required_clocks: Iterable[str] | None = None,
    required_signals: Iterable[str] | None = None,
    required_forces: Iterable[str] | None = None,
) -> None:
    """Validate a deserialized Schema-13 `k3_travel` ledger against registered specs."""
    for cid, clock in ledger.clocks.items():
        if cid not in clock_specs:
            raise ValueError(f"k3_unknown_clock_in_state:{cid}")
        spec = clock_specs[cid]
        if clock.deadline_rounds != spec.deadline_rounds:
            raise ValueError(f"k3_clock_deadline_mismatch:{cid}")
        if not set(clock.stages_fired) <= set(spec.stage_ids):
            raise ValueError(f"k3_clock_unknown_stage_fired:{cid}")
    if required_clocks is not None:
        missing_clocks = sorted(set(required_clocks) - set(ledger.clocks.keys()))
        if missing_clocks:
            raise ValueError(f"k3_missing_required_clocks:{','.join(missing_clocks)}")
    sspecs = signal_specs or {}
    for sid in ledger.signals:
        if sspecs and sid not in sspecs:
            raise ValueError(f"k3_unknown_signal_in_state:{sid}")
    if required_signals is not None:
        missing_signals = sorted(set(required_signals) - set(ledger.signals.keys()))
        if missing_signals:
            raise ValueError(f"k3_missing_required_signals:{','.join(missing_signals)}")
    for fid, force in ledger.large_forces.items():
        if force_specs is not None:
            if fid not in force_specs:
                raise ValueError(f"k3_unknown_large_force_in_state:{fid}")
            expected_size, expected_clock_id = force_specs[fid]
            if force.nominal_force_size != expected_size:
                raise ValueError(f"k3_large_force_size_mismatch:{fid}")
            if force.clock_id != expected_clock_id:
                raise ValueError(f"k3_large_force_clock_mismatch:{fid}")
        elif force.clock_id is not None and force.clock_id not in clock_specs:
            raise ValueError(f"k3_large_force_unknown_clock:{fid}:{force.clock_id}")
    if required_forces is not None:
        missing_forces = sorted(set(required_forces) - set(ledger.large_forces.keys()))
        if missing_forces:
            raise ValueError(f"k3_missing_required_large_forces:{','.join(missing_forces)}")


# ---------------------------------------------------------------------------
# Canonical Blackmarsh Borders K3 Specs (Slice 1 + reusable 0107 Slice 2 hook)
# ---------------------------------------------------------------------------


BLACKMARSH_BORDERS_CLOCKS: dict[str, AwayClockSpec] = {
    c.clock_id: c
    for c in (
        AwayClockSpec(
            clock_id="clock.bm.0912.raider_watch",
            label="Fishing Island Coastal Raider Sighting",
            source_anchor="0912 Fishing Island & Signal Towers (RTF L218–219)",
            trigger_mode="hook_triggered",
            deadline_rounds=ROUNDS_PER_DAY * 2,  # 48 hours once triggered
            stage_thresholds_rounds=(ROUNDS_PER_LONG_REST, ROUNDS_PER_DAY),
            stage_ids=("longship_sails_spotted", "coastal_landing_imminent"),
        ),
        AwayClockSpec(
            clock_id="clock.bm.0107.sigrun_march",
            label="Sigrun's Brigand Column Marching on Blackoak",
            source_anchor="0107 Sigrun's Brigands (RTF L152–153)",
            trigger_mode="hook_triggered",
            deadline_rounds=ROUNDS_PER_DAY * 3,  # 3 days across 3 hexes (~15 mi) with baggage
            stage_thresholds_rounds=(ROUNDS_PER_DAY, ROUNDS_PER_DAY * 2),
            stage_ids=("vanguard_crosses_holmes_water", "column_encamps_outside_blackoak"),
        ),
    )
}

BLACKMARSH_BORDERS_SIGNALS: dict[str, SignalBeaconSpec] = {
    s.signal_id: s
    for s in (
        SignalBeaconSpec(
            signal_id="signal.bm.0912.south_tower",
            origin_hex="0912",
            relay_destinations=("0913", "1113"),
            relay_delay_rounds=30,
        ),
    )
}

SIGRUN_THREE_STAGE_FORCE: tuple[LargeForceStageSpec, ...] = (
    LargeForceStageSpec(
        stage_id="stage.0107.vanguard_outriders",
        kind="vanguard_outriders",
        encounter_id="encounter.bm.0107.vanguard",
        morale_impact=1,
        max_tactical_enemies=4,
    ),
    LargeForceStageSpec(
        stage_id="stage.0107.supply_sabotage",
        kind="supply_or_signal_sabotage",
        encounter_id="encounter.bm.0107.supply_train",
        morale_impact=1,
        max_tactical_enemies=4,
    ),
    LargeForceStageSpec(
        stage_id="stage.0107.command_tent",
        kind="command_tent_strike",
        encounter_id="encounter.bm.0107.sigrun_command",
        morale_impact=2,
        max_tactical_enemies=5,
    ),
)

BLACKMARSH_BORDERS_SLICE1_LEGS: dict[str, TravelLegSpec] = {
    leg.leg_id: leg
    for leg in (
        TravelLegSpec(
            leg_id="leg.bm.0913_to_0912",
            origin="loc.bm.harbor",
            destination="loc.bmb1.fishing_dock",
            mode="coastal_charter",
            hexes=1,
            duration_rounds=ROUNDS_PER_HOUR * 2,  # 2-hour coastal boat crossing (5 mi)
            charter_cost_gp=5,
            rations_per_day=0,
            interrupt_chance_pct=0,
            approach_direction="S",
        ),
        TravelLegSpec(
            leg_id="leg.bm.0913_to_1113",
            origin="loc.bm.harbor",
            destination="loc.bmb1.inuacus_gate",
            mode="overland_road",
            hexes=2,
            duration_rounds=ROUNDS_PER_HOUR * 4,  # 10 miles coastal road
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=10,
            interrupt_encounter_id="encounter.bmb1.road_outriders",
            approach_direction="W",
        ),
        TravelLegSpec(
            leg_id="leg.bm.0913_to_0407",
            origin="loc.bm.harbor",
            destination="loc.bmb1.blackoak_gate",
            mode="overland_wilderness",
            hexes=7,
            duration_rounds=ROUNDS_PER_DAY * 2,  # ~35 miles northwest frontier road/marsh edge
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=20,
            interrupt_encounter_id="encounter.bmb1.frontier_raiders",
            approach_direction="S",
        ),
        TravelLegSpec(
            leg_id="leg.bm.0407_to_0702",
            origin="loc.bmb1.blackoak_gate",
            destination="loc.bmb1.caravan_ridge",
            mode="overland_wilderness",
            hexes=6,
            duration_rounds=ROUNDS_PER_DAY * 2,  # ~30 miles northeast toward Rednut/Muncaester road
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            interrupt_encounter_id="encounter.bmb1.troll_wagon_pack",
            approach_direction="S",
            distant_warning_note="A dark pillar of cooking smoke rises two miles ahead above the broken Muncaester wagons.",
        ),
    )
}

BLACKMARSH_BORDERS_SLICE2_LEGS: dict[str, TravelLegSpec] = {
    leg.leg_id: leg
    for leg in (
        TravelLegSpec(
            leg_id="leg.bm.0407_to_0309",
            origin="loc.bmb1.blackoak_gate",
            destination="loc.bmb2.keep_portico",
            mode="overland_wilderness",
            hexes=2,
            duration_rounds=ROUNDS_PER_HOUR * 4,  # 10 miles southwest toward crumbling Bright Empire keep
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="N",
            distant_warning_note="Acrid vinegar-sharp vapor hangs over the collapsed pale arches of the thousand-year keep.",
        ),
        TravelLegSpec(
            leg_id="leg.bm.0407_to_0107",
            origin="loc.bmb1.blackoak_gate",
            destination="loc.bmb2.march_ridge",
            mode="overland_wilderness",
            hexes=3,
            duration_rounds=ROUNDS_PER_HOUR * 6,  # 15 miles west to intercept Sigrun's marching column
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            interrupt_encounter_id="encounter.bm.0107.vanguard",
            approach_direction="E",
            distant_warning_note="Fresh wagon ruts and parallel wisps of wet pine smoke trace a warband marching east on Blackoak.",
        ),
        TravelLegSpec(
            leg_id="leg.bm.0913_to_1316",
            origin="loc.bm.harbor",
            destination="loc.bmb2.jorvik_gate",
            mode="overland_road",
            hexes=5,
            duration_rounds=ROUNDS_PER_DAY,  # ~25 miles south-southeast to Jorvik palisade
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=10,
            interrupt_encounter_id="encounter.bmb2.road_tollmen",
            approach_direction="W",
        ),
        TravelLegSpec(
            leg_id="leg.bm.1113_to_1316",
            origin="loc.bmb1.inuacus_gate",
            destination="loc.bmb2.jorvik_gate",
            mode="overland_road",
            hexes=3,
            duration_rounds=ROUNDS_PER_HOUR * 6,  # 15 miles south along the eastern bay shore
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=10,
            interrupt_encounter_id="encounter.bmb2.road_tollmen",
            approach_direction="N",
        ),
    )
}

BLACKMARSH_BORDERS_ALL_LEGS: dict[str, TravelLegSpec] = {
    **BLACKMARSH_BORDERS_SLICE1_LEGS,
    **BLACKMARSH_BORDERS_SLICE2_LEGS,
}

BLACKMARSH_LEGACY_LEGS: dict[str, TravelLegSpec] = {
    leg.leg_id: leg
    for leg in (
        TravelLegSpec(
            leg_id="leg.bm.0913_to_0918",
            origin="loc.bmu.gate",
            destination="loc.bml.bluff_overlook",
            mode="overland_wilderness",
            hexes=5,
            duration_rounds=ROUNDS_PER_HOUR * 3,  # 1,800 rounds (3 hr overland ridge to lake bluff)
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="N",
            distant_warning_note="Wind-scoured limestone arches rise above the ink-dark lake bluff; shadows pool beneath the shuttered conclave domes.",
        ),
        TravelLegSpec(
            leg_id="leg.bm.0913_to_1214",
            origin="loc.bm.temple",
            destination="loc.bml.coven_landing",
            mode="coastal_charter",
            hexes=3,
            duration_rounds=ROUNDS_PER_HOUR * 2,  # 1,200 rounds (2 hr marsh-skiff crossing)
            charter_cost_gp=0,
            rations_per_day=0,
            interrupt_chance_pct=0,
            approach_direction="W",
            distant_warning_note="Pale willow-and-bone ward chimes sway along a low timber jetty amidst mist-choked marsh reeds.",
        ),
    )
}

BLACKMARSH_RAVEN_CLOCKS: dict[str, AwayClockSpec] = {
    c.clock_id: c
    for c in (
        AwayClockSpec(
            clock_id="clock.bmr.hydra_drive",
            label="Rinisar's Hydra Drive",
            source_anchor="1905 / 1701 Hydra Drive (RTF L345–346, L359–360)",
            trigger_mode="hook_triggered",
            deadline_rounds=ROUNDS_PER_DAY * 4,
            stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 3),
            stage_ids=("hydra_penned_by_raven_scouts", "hydra_loosed_toward_wessex"),
        ),
    )
}

BLACKMARSH_RAVEN_LEGS: dict[str, TravelLegSpec] = {
    leg.leg_id: leg
    for leg in (
        TravelLegSpec(
            leg_id="leg.bmr.0913_to_1602",
            origin="loc.bm.harbor",
            destination="loc.bmr.wessex_keep",
            mode="coastal_charter",
            hexes=7,
            duration_rounds=ROUNDS_PER_LONG_REST,
            charter_cost_gp=0,
            rations_per_day=0,
            interrupt_chance_pct=0,
            approach_direction="W",
            distant_warning_note="Timber palisades and marsh-watch beacons mark Atheling Bedewald's Ostrobard seat at Wessex Keep.",
        ),
        TravelLegSpec(
            leg_id="leg.bmr.1602_to_1905",
            origin="loc.bmr.wessex_keep",
            destination="loc.bmr.rinisar_ridge",
            mode="overland_wilderness",
            hexes=3,
            duration_rounds=ROUNDS_PER_HOUR * 6,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="W",
            distant_warning_note="Raven pennants flutter above mossy hummocks where Rinisar's scouts herd a swamp-beast east of the fen.",
        ),
        TravelLegSpec(
            leg_id="leg.bmr.1602_to_1701",
            origin="loc.bmr.wessex_keep",
            destination="loc.bmr.hydra_approach",
            mode="overland_wilderness",
            hexes=2,
            duration_rounds=ROUNDS_PER_HOUR * 3,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="S",
            distant_warning_note="Brackish sea-spray and churned skeletal silt funnel into a half-flooded limestone tide-cave.",
        ),
        TravelLegSpec(
            leg_id="leg.bmr.1905_to_1701",
            origin="loc.bmr.rinisar_ridge",
            destination="loc.bmr.hydra_approach",
            mode="overland_wilderness",
            hexes=4,
            duration_rounds=ROUNDS_PER_HOUR * 5,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="E",
        ),
        TravelLegSpec(
            leg_id="leg.bmr.1602_to_1911",
            origin="loc.bmr.wessex_keep",
            destination="loc.bmr.bateater_hollow",
            mode="overland_wilderness",
            hexes=10,
            duration_rounds=ROUNDS_PER_DAY,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="N",
            distant_warning_note="Bone cairns and charred peat pits announce the Bateater Orc clan holding the eastern reeds.",
        ),
        TravelLegSpec(
            leg_id="leg.bmr.1911_to_2109",
            origin="loc.bmr.bateater_hollow",
            destination="loc.bmr.tribute_gate",
            mode="overland_wilderness",
            hexes=3,
            duration_rounds=ROUNDS_PER_HOUR * 4,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="W",
            distant_warning_note="Iron-bound coffers and Orc enforcers crowd Kinkaris's timber-palisade Tribute Place.",
        ),
        TravelLegSpec(
            leg_id="leg.bmr.2109_to_2207",
            origin="loc.bmr.tribute_gate",
            destination="loc.bmr.bloodcrusher_ledge",
            mode="overland_wilderness",
            hexes=3,
            duration_rounds=ROUNDS_PER_HOUR * 4,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="S",
        ),
        TravelLegSpec(
            leg_id="leg.bmr.2109_to_1807",
            origin="loc.bmr.tribute_gate",
            destination="loc.bmr.raven_ravines",
            mode="overland_wilderness",
            hexes=4,
            duration_rounds=ROUNDS_PER_HOUR * 6,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
            approach_direction="E",
            distant_warning_note="Black-feathered banners and chained work-gangs mark Autarch Elana's cliff-locked Raven citadel.",
        ),
    )
}

# ---------------------------------------------------------------------------
# Blackmarsh Vasan Succession & Coastal Conflict K3 Specs (L6–10)
# ---------------------------------------------------------------------------

BLACKMARSH_VASAN_LEGS: dict[str, TravelLegSpec] = {
    leg.leg_id: leg
    for leg in (
        TravelLegSpec(
            leg_id="leg.bmv.0913_to_2411",
            origin="loc.bm.harbor",
            destination="loc.bmv.ysby_harbor",
            mode="coastal_charter",
            hexes=15,
            duration_rounds=7_200,
            charter_cost_gp=15,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2411_to_1515",
            origin="loc.bmv.ysby_harbor",
            destination="loc.bmv.tavis_shrine",
            mode="coastal_charter",
            hexes=10,
            duration_rounds=4_800,
            charter_cost_gp=10,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2411_to_2707",
            origin="loc.bmv.ysby_harbor",
            destination="loc.bmv.kostbera_hut",
            mode="coastal_charter",
            hexes=5,
            duration_rounds=2_400,
            charter_cost_gp=5,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2411_to_2706",
            origin="loc.bmv.ysby_harbor",
            destination="loc.bmv.crab_shoals",
            mode="coastal_charter",
            hexes=6,
            duration_rounds=2_400,
            charter_cost_gp=5,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.1515_to_2015",
            origin="loc.bmv.tavis_shrine",
            destination="loc.bmv.supply_cove",
            mode="coastal_charter",
            hexes=5,
            duration_rounds=2_400,
            charter_cost_gp=5,
            rations_per_day=1,
            interrupt_chance_pct=0,
            interrupt_encounter_id="encounter.bmv.supply_guards",
            distant_warning_note="Smoke from a driftwood kettle marks ten Vasan supply guards in the shingle cove.",
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2015_to_1406",
            origin="loc.bmv.supply_cove",
            destination="loc.bmv.egil_anchorage",
            mode="coastal_charter",
            hexes=11,
            duration_rounds=4_800,
            charter_cost_gp=10,
            rations_per_day=1,
            interrupt_chance_pct=0,
            interrupt_encounter_id="encounter.bmv.egil_vanguard",
            distant_warning_note="Dragon-prowed longships hold lee current off the outer reefs.",
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2411_to_2509",
            origin="loc.bmv.ysby_harbor",
            destination="loc.bmv.gamla_thingstead",
            mode="overland_wilderness",
            hexes=2,
            duration_rounds=2_400,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2509_to_2505",
            origin="loc.bmv.gamla_thingstead",
            destination="loc.bmv.taldane_hall",
            mode="coastal_charter",
            hexes=4,
            duration_rounds=2_400,
            charter_cost_gp=5,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2505_to_2704",
            origin="loc.bmv.taldane_hall",
            destination="loc.bmv.daretop_hall",
            mode="coastal_charter",
            hexes=2,
            duration_rounds=1_800,
            charter_cost_gp=5,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.taldane_to_moot",
            origin="loc.bmv.taldane_hall",
            destination="loc.bmv.thingstead_council",
            mode="coastal_charter",
            hexes=1,
            duration_rounds=600,
            charter_cost_gp=0,
            rations_per_day=0,
            interrupt_chance_pct=0,
        ),
        # Return/cross legs so players never become stranded
        TravelLegSpec(
            leg_id="leg.bmv.1515_to_2411",
            origin="loc.bmv.tavis_shrine",
            destination="loc.bmv.ysby_harbor",
            mode="coastal_charter",
            hexes=10,
            duration_rounds=4_800,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2707_to_2411",
            origin="loc.bmv.kostbera_hut",
            destination="loc.bmv.ysby_harbor",
            mode="coastal_charter",
            hexes=5,
            duration_rounds=2_400,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2706_to_2411",
            origin="loc.bmv.crab_shoals",
            destination="loc.bmv.ysby_harbor",
            mode="coastal_charter",
            hexes=6,
            duration_rounds=2_400,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.1406_to_2411",
            origin="loc.bmv.egil_anchorage",
            destination="loc.bmv.ysby_harbor",
            mode="coastal_charter",
            hexes=14,
            duration_rounds=6_000,
            charter_cost_gp=0,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2704_to_2509",
            origin="loc.bmv.daretop_hall",
            destination="loc.bmv.gamla_thingstead",
            mode="coastal_charter",
            hexes=5,
            duration_rounds=2_400,
            charter_cost_gp=5,
            rations_per_day=1,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2704_to_moot",
            origin="loc.bmv.daretop_hall",
            destination="loc.bmv.thingstead_council",
            mode="coastal_charter",
            hexes=2,
            duration_rounds=1_200,
            charter_cost_gp=0,
            rations_per_day=0,
            interrupt_chance_pct=0,
        ),
        TravelLegSpec(
            leg_id="leg.bmv.2509_to_moot",
            origin="loc.bmv.gamla_thingstead",
            destination="loc.bmv.thingstead_council",
            mode="coastal_charter",
            hexes=3,
            duration_rounds=1_200,
            charter_cost_gp=0,
            rations_per_day=0,
            interrupt_chance_pct=0,
        ),
    )
}

BLACKMARSH_VASAN_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.1406.sunrise_raid": AwayClockSpec(
        clock_id="clock.bm.1406.sunrise_raid",
        label="Egil Longhair's Sunrise Raid",
        source_anchor="1406 (RTF L324–325): 'plans to raid at sunrise'",
        trigger_mode="hook_triggered",
        deadline_rounds=21_600,
        stage_thresholds_rounds=(7_200, 14_400),
        stage_ids=("longships_rowing", "dawn_squall_forming"),
    ),
    "clock.bm.2704.daretop_succession": AwayClockSpec(
        clock_id="clock.bm.2704.daretop_succession",
        label="Chief Kalfvald's Failing Heart & Daretop Grain Crisis",
        source_anchor="2704 (RTF L406–409): aging chief & Hamdir's shifting loyalties",
        trigger_mode="hook_triggered",
        deadline_rounds=28_800,
        stage_thresholds_rounds=(14_400, 21_600),
        stage_ids=("kalfvald_faltering", "hamdir_musters_kin"),
    ),
}


BLACKMARSH_SMOKING_BAY_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.2714.crystalline_rebuild": AwayClockSpec(
        clock_id="clock.bm.2714.crystalline_rebuild",
        label="Crystalline Skeleton Reconstruction",
        source_anchor="2714 (RTF L414): crystalline skeleton growing more complete",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 28,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 10, ROUNDS_PER_DAY * 20),
        stage_ids=("stage.2714.coalescing", "stage.2714.near_complete"),
    ),
    "clock.bm.2618.ochre_search": AwayClockSpec(
        clock_id="clock.bm.2618.ochre_search",
        label="Ochre Search Ship Patrol",
        source_anchor="2618 (RTF L404): Lord Travvarn searching for 1816 expedition",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 14,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 7,),
        stage_ids=("stage.2618.lagoon_sweep",),
    ),
}


BLACKMARSH_OSTROBARD_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.1103.centaur_rustlers": AwayClockSpec(
        clock_id="clock.bm.1103.centaur_rustlers",
        label="Centaur Cattle Rustling Drive",
        source_anchor="1103 (RTF L282–283): two herders galloping back to Wedmor for help",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 3,
        stage_thresholds_rounds=(ROUNDS_PER_DAY, ROUNDS_PER_DAY * 2),
        stage_ids=("stage.1103.herd_scattered", "stage.1103.herd_driven_north"),
    ),
    "clock.bm.1503.hippogriff_flock": AwayClockSpec(
        clock_id="clock.bm.1503.hippogriff_flock",
        label="Hippogriff Flock at Egbert's Farm",
        source_anchor="1503 (RTF L326–327): nine hippogriffs devouring pigs and chickens",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 2,
        stage_thresholds_rounds=(ROUNDS_PER_DAY,),
        stage_ids=("stage.1503.pens_broken",),
    ),
    "clock.bm.1706.roc_feast": AwayClockSpec(
        clock_id="clock.bm.1706.roc_feast",
        label="Rocs Feasting on Fallen Young Dragon",
        source_anchor="1706 (RTF L347–348): four rocs feasting on sub-adult red dragon carcass",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 5,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 4),
        stage_ids=("stage.1706.rocs_gorged", "stage.1706.carcass_stripped"),
    ),
}


BLACKMARSH_DRAGON_MOUNTAIN_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.2105.raven_tribute_envoy": AwayClockSpec(
        clock_id="clock.bm.2105.raven_tribute_envoy",
        label="Raven Envoy Tribute March",
        source_anchor="2105 / 1807 Raven-Dragon Alliance (RTF L351–354, L367–370)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.2105.envoy_at_ridge",),
    ),
    "clock.bm.1309.summit_roc_patrol": AwayClockSpec(
        clock_id="clock.bm.1309.summit_roc_patrol",
        label="Summit Roc & Flyer Sweep",
        source_anchor="1309 Mountain That Fell Flyers (RTF L312–313)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 2,
        stage_thresholds_rounds=(ROUNDS_PER_DAY,),
        stage_ids=("stage.1309.rocs_circling",),
    ),
}


BLACKMARSH_WESTERN_WILDS_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.0211.newcombe_raid": AwayClockSpec(
        clock_id="clock.bm.0211.newcombe_raid",
        label="King Graptar's Pendar Raid on Newcombe",
        source_anchor="0211 King Graptar (RTF L154–155): viewing Newcombe halflings as easy prey",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 3),
        stage_ids=("stage.0211.goblin_scouts_south", "stage.0211.newcombe_border_probed"),
    ),
    "clock.bm.0214.black_dragon_hunt": AwayClockSpec(
        clock_id="clock.bm.0214.black_dragon_hunt",
        label="Black Dragon Mother & Child Feeding Window",
        source_anchor="0214 Black Dragons (RTF L156–157): consuming deer carcasses in fen meadow",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 3,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.0214.deer_carcasses_stripped",),
    ),
}


BLACKMARSH_BASELINE_CLOCKS: dict[str, AwayClockSpec] = {
    **BLACKMARSH_BORDERS_CLOCKS,
    **BLACKMARSH_RAVEN_CLOCKS,
    **BLACKMARSH_VASAN_CLOCKS,
    **BLACKMARSH_SMOKING_BAY_CLOCKS,
}

BLACKMARSH_CORE_CLOCKS: dict[str, AwayClockSpec] = {
    **BLACKMARSH_BASELINE_CLOCKS,
    **BLACKMARSH_OSTROBARD_CLOCKS,
    **BLACKMARSH_DRAGON_MOUNTAIN_CLOCKS,
}

BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.1217.giant_farm_raids": AwayClockSpec(
        clock_id="clock.bm.1217.giant_farm_raids",
        label="Westwall Hill Giant Farm Raids",
        source_anchor="1217 Hill Giant Steading (RTF L296–297): raiding farms around Jorvik and Norbury Castle",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 3),
        stage_ids=("stage.1217.norbury_barns_burned", "stage.1217.jorvik_herds_driven"),
    ),
    "clock.bm.1014.chimera_brood_flight": AwayClockSpec(
        clock_id="clock.bm.1014.chimera_brood_flight",
        label="Black Marshes Chimera Brood Foraging",
        source_anchor="1014 Chimera Nesting Island (RTF L280–281): nesting herd of chimerae",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 5,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 3,),
        stage_ids=("stage.1014.marsh_skiffs_scorched",),
    ),
}


BLACKMARSH_GREYWOODS_SHIRE_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.0605.greywood_wildfire": AwayClockSpec(
        clock_id="clock.bm.0605.greywood_wildfire",
        label="Greywoods Planar Wildfire Containment",
        source_anchor="0605 Planar Fire Breach (RTF L192–193): elves surrounding the blaze to contain it",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 3),
        stage_ids=("stage.0605.ash_canopy_ignited", "stage.0605.lynnside_threatened"),
    ),
    "clock.bm.0302.rednut_harvest_swoop": AwayClockSpec(
        clock_id="clock.bm.0302.rednut_harvest_swoop",
        label="Autumn Rednut River Barge Window",
        source_anchor="0302 Rednut River Snake Dens (RTF L164–165); Rednut River (L88–90)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 5,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 3,),
        stage_ids=("stage.0302.rednut_drift_peak",),
    ),
}


BLACKMARSH_NORTHEAST_WILDS_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.2306.ravine_encirclement": AwayClockSpec(
        clock_id="clock.bm.2306.ravine_encirclement",
        label="Bloodcrusher Encirclement on Crimson Spur",
        source_anchor="2306 Berserkers Surrounded by Orcs (RTF L382–383)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 3,
        stage_thresholds_rounds=(ROUNDS_PER_DAY, ROUNDS_PER_DAY * 2),
        stage_ids=("stage.2306.east_gully_pressed", "stage.2306.taldane_shields_cracking"),
    ),
    "clock.bm.2203.pixie_mischief_escalation": AwayClockSpec(
        clock_id="clock.bm.2203.pixie_mischief_escalation",
        label="Pixie Canopy Mischief & Bramblebough Stirring",
        source_anchor="2203 Pixie Village (RTF L378–379): gleefully torment anyone who intrudes",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.2203.pitch_snares_tightened",),
    ),
    "clock.bm.2401.ant_colony_swarm_tide": AwayClockSpec(
        clock_id="clock.bm.2401.ant_colony_swarm_tide",
        label="Giant Ant Valley Foraging Tide",
        source_anchor="2401 Giant Ant Warrens (RTF L384–385): 300 giant ants along a half-mile river valley",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 5,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 3,),
        stage_ids=("stage.2401.brood_soldiers_surfacing",),
    ),
}


BLACKMARSH_CASTLE_INTRIGUE_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bmci.honorable_men_breach": AwayClockSpec(
        clock_id="clock.bmci.honorable_men_breach",
        label="Honorable Men Deep-Vault Breach Race",
        source_anchor="0913 Town 11 Company of Honorable Men & Town 01 Deeper Undercastle (RTF L228–269)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.bmci.cellar_scouts_probing_workroom",),
    ),
    "clock.bmci.grey_sea_storm_tide": AwayClockSpec(
        clock_id="clock.bmci.grey_sea_storm_tide",
        label="Grey Sea Squall & Coaster Tide Window",
        source_anchor="Blackmarsh Grey Sea, Driftwood, Thornbrush & Sandstone Isles (RTF L79–122)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 3,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.bmci.outer_reef_swell_rising",),
    ),
}


BLACKMARSH_ALL_CLOCKS: dict[str, AwayClockSpec] = {
    **BLACKMARSH_CORE_CLOCKS,
    **BLACKMARSH_WESTERN_WILDS_CLOCKS,
    **BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS,
    **BLACKMARSH_GREYWOODS_SHIRE_CLOCKS,
    **BLACKMARSH_NORTHEAST_WILDS_CLOCKS,
    **BLACKMARSH_CASTLE_INTRIGUE_CLOCKS,
}

BLACKMARSH_BORDERS_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.0107.sigrun": (115, "clock.bm.0107.sigrun_march"),
}

BLACKMARSH_RAVEN_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bmr.bateaters_1911": (105, None),
    "force.bmr.bloodcrushers_2207": (243, None),
    "force.bmr.slaves_1807": (200, None),
    "force.bmr.raven_1807": (158, None),
}

BLACKMARSH_VASAN_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.1406.egil_fleet": (150, "clock.bm.1406.sunrise_raid"),
}

BLACKMARSH_WESTERN_WILDS_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.0211.graptar_horde": (163, "clock.bm.0211.newcombe_raid"),
    "force.bm.0413.cruk_kobolds": (197, None),
    "force.bm.0515.lake_king_court": (81, None),
}

BLACKMARSH_BASELINE_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    **BLACKMARSH_BORDERS_LARGE_FORCES,
    **BLACKMARSH_RAVEN_LARGE_FORCES,
    **BLACKMARSH_VASAN_LARGE_FORCES,
}

BLACKMARSH_SOUTHERN_FRONTIER_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.1217.hill_giant_steading": (8, "clock.bm.1217.giant_farm_raids"),
    "force.bm.1014.chimera_herd": (10, "clock.bm.1014.chimera_brood_flight"),
    "force.bm.1609.shelleater_clans": (325, None),
}

BLACKMARSH_GREYWOODS_SHIRE_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.0605.planar_flame_host": (12, "clock.bm.0605.greywood_wildfire"),
}

BLACKMARSH_NORTHEAST_WILDS_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.2306.bloodcrusher_siege": (30, "clock.bm.2306.ravine_encirclement"),
    "force.bm.2306.taldane_berserkers": (15, "clock.bm.2306.ravine_encirclement"),
    "force.bm.2203.pixie_canopy_village": (85, "clock.bm.2203.pixie_mischief_escalation"),
    "force.bm.2401.giant_ant_colony": (300, "clock.bm.2401.ant_colony_swarm_tide"),
}

BLACKMARSH_CASTLE_INTRIGUE_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bmci.honorable_men_cell": (35, "clock.bmci.honorable_men_breach"),
    "force.bmci.abrams_grey_sea_fleet": (24, None),
}

BLACKMARSH_ALL_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    **BLACKMARSH_BASELINE_LARGE_FORCES,
    **BLACKMARSH_WESTERN_WILDS_LARGE_FORCES,
    **BLACKMARSH_SOUTHERN_FRONTIER_LARGE_FORCES,
    **BLACKMARSH_GREYWOODS_SHIRE_LARGE_FORCES,
    **BLACKMARSH_NORTHEAST_WILDS_LARGE_FORCES,
    **BLACKMARSH_CASTLE_INTRIGUE_LARGE_FORCES,
}

BLACKMARSH_ALL_LEGS: dict[str, TravelLegSpec] = {
    **BLACKMARSH_BORDERS_ALL_LEGS,
    **BLACKMARSH_LEGACY_LEGS,
    **BLACKMARSH_RAVEN_LEGS,
    **BLACKMARSH_VASAN_LEGS,
}
