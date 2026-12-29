"""Durable road progress and campaign arrival memory (DESIGN.md §§3, 7, Appendix).

`RoadMemory` lives as an optional `exclude_if=None` field on `CampaignRecord` so
existing Schema-13 saves and live combat checkpoints stay byte-identical while
older builds still fail closed (`extra="forbid"`) when opening a road campaign.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.road_story_cards import ROAD_ADVENTURE_IDS

WrenState = Literal["unseen", "promised", "fed", "left_hungry"]
SouthlanderState = Literal["unseen", "returned", "freed", "not_freed"]
HollowbeckOutcome = Literal[
    "none", "saved", "vale_stopped", "bargain", "left_alone", "too_late", "abandoned"
]
StopStatus = Literal["completed", "abandoned", "failed"]


class KeepsakeRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    icon_id: str
    source_story: str


class RoadStopRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: str
    status: StopStatus
    mill_running: bool = False
    wren_state: WrenState = "unseen"
    hollowbeck_outcome: HollowbeckOutcome = "none"
    southlander_state: SouthlanderState = "unseen"
    vale_alive: bool = False
    source_save_id: str | None = None
    recorded_at: str = ""


class PartyRoadProgress(BaseModel):
    model_config = ConfigDict(extra="forbid")
    entered_via_road: bool = False
    intro_seen: bool = False
    completed_stops: dict[str, RoadStopRecord] = Field(default_factory=dict)


class RoadMemory(BaseModel):
    """Short arrival memory copied with every branch, save, and district upgrade."""
    model_config = ConfigDict(extra="forbid")
    arrived_by_barge: bool = True
    mill_played: bool = False
    mill_running: bool = False
    wren_state: WrenState = "unseen"
    hollowbeck_played: bool = False
    hollowbeck_outcome: HollowbeckOutcome = "none"
    southlander_state: SouthlanderState = "unseen"
    vale_alive: bool = False
    keepsakes: list[KeepsakeRecord] = Field(default_factory=list)
    story_outcomes: dict[str, str] = Field(default_factory=dict)


def extract_stop_record(
    scenario_id: str,
    world,
    *,
    save_id: str | None = None,
    recorded_at: str = "",
) -> RoadStopRecord:
    """Extract normalized road outcomes from a `WorldSnapshot` or `WorldSession`."""
    flags = set(getattr(world, "flags", ()) or ())
    if scenario_id == "drowned_mill":
        mill_running = "flag.wheel_running" in flags
        if "flag.promised_wren" in flags:
            wren_state: WrenState = "promised"
        elif "flag.wren_fed" in flags:
            wren_state = "fed"
        else:
            wren_state = "left_hungry"
        if "flag.party_wiped" in flags:
            status: StopStatus = "failed"
        elif flags & {"flag.quest_complete", "flag.wheel_running", "flag.kessel_dead", "flag.kessel_departed"}:
            status = "completed"
        else:
            status = "abandoned"
        return RoadStopRecord(
            scenario_id="drowned_mill",
            status=status,
            mill_running=mill_running,
            wren_state=wren_state,
            source_save_id=save_id,
            recorded_at=recorded_at,
        )

    if scenario_id == "hollowbeck":
        prisoners = dict(getattr(world, "prisoners", {}) or {})
        clock_elapsed = int(getattr(world, "clock_elapsed", 0) or 0)
        hessian_status = prisoners.get("actor.hessian")
        if hessian_status == "returned":
            southlander_state: SouthlanderState = "returned"
        elif hessian_status == "freed" or "flag.hessian_alive_freed" in flags:
            southlander_state = "freed"
        else:
            southlander_state = "not_freed"

        vale_stopped = bool(flags & {"flag.vale_dead", "flag.vale_fled"})
        vale_alive = not vale_stopped
        prisoners_home = "flag.prisoner_returned" in flags or any(
            state == "returned" for state in prisoners.values()
        )
        too_late = "flag.too_late" in flags or clock_elapsed >= 12
        bargain = "flag.vale_bargain" in flags

        if too_late:
            outcome: HollowbeckOutcome = "too_late"
            status = "failed"
        elif "flag.party_wiped" in flags:
            outcome = "abandoned" if "flag.quest_accepted" in flags else "none"
            status = "failed"
        elif bargain:
            outcome = "bargain"
            status = "completed"
        elif vale_stopped and prisoners_home:
            outcome = "saved"
            status = "completed"
        elif vale_stopped:
            outcome = "vale_stopped"
            status = "completed"
        elif "flag.quest_complete" in flags:
            outcome = "left_alone"
            status = "completed"
        elif "flag.quest_accepted" in flags:
            outcome = "abandoned"
            status = "abandoned"
        else:
            outcome = "none"
            status = "abandoned"

        return RoadStopRecord(
            scenario_id="hollowbeck",
            status=status,
            hollowbeck_outcome=outcome,
            southlander_state=southlander_state,
            vale_alive=vale_alive,
            source_save_id=save_id,
            recorded_at=recorded_at,
        )

    status = "completed" if "flag.quest_complete" in flags else "abandoned"
    return RoadStopRecord(
        scenario_id=scenario_id,
        status=status,
        source_save_id=save_id,
        recorded_at=recorded_at,
    )


def collect_party_road_stops(saved, store=None) -> dict[str, RoadStopRecord]:
    """Return known road stop outcomes, falling back to saved worlds for older parties."""
    stops: dict[str, RoadStopRecord] = {}
    if saved.road_progress is not None:
        for scenario_id, row in saved.road_progress.completed_stops.items():
            stops[scenario_id] = row.model_copy(deep=True)

    if store is None:
        return stops

    # Check active save first, then most recent saves belonging to this exact party_id.
    candidate_ids: list[str] = []
    if saved.active_save_id:
        candidate_ids.append(saved.active_save_id)
    for summary in store.list_saves():
        if summary.party_id == saved.id and summary.scenario_id in ROAD_ADVENTURE_IDS:
            if summary.id not in candidate_ids:
                candidate_ids.append(summary.id)

    for save_id in candidate_ids:
        try:
            rec = store.get_save(save_id)
        except KeyError:
            continue
        if rec.party_id != saved.id or rec.scenario_id not in ROAD_ADVENTURE_IDS or rec.world is None:
            continue
        if rec.scenario_id in stops:
            # Prefer explicitly recorded road stop unless active save is newer for same scenario
            existing = stops[rec.scenario_id]
            if existing.recorded_at and rec.updated_at <= existing.recorded_at:
                continue
        stops[rec.scenario_id] = extract_stop_record(
            rec.scenario_id,
            rec.world,
            save_id=rec.id,
            recorded_at=rec.updated_at,
        )
    return stops


def build_road_memory(
    saved,
    store=None,
    keepsakes: list[KeepsakeRecord] | None = None,
    *,
    arrived_by_barge: bool = True,
) -> RoadMemory:
    stops = collect_party_road_stops(saved, store)
    mill = stops.get("drowned_mill")
    hb = stops.get("hollowbeck")
    story_outcomes: dict[str, str] = {}
    for scenario_id, rec in sorted(stops.items()):
        if scenario_id == "drowned_mill":
            story_outcomes[scenario_id] = "mill_running" if rec.mill_running else rec.status
        elif scenario_id == "hollowbeck":
            story_outcomes[scenario_id] = rec.hollowbeck_outcome if rec.hollowbeck_outcome != "none" else rec.status
        else:
            story_outcomes[scenario_id] = rec.status
    return RoadMemory(
        arrived_by_barge=arrived_by_barge,
        mill_played=mill is not None,
        mill_running=bool(mill and mill.mill_running),
        wren_state=mill.wren_state if mill is not None else "unseen",
        hollowbeck_played=hb is not None,
        hollowbeck_outcome=hb.hollowbeck_outcome if hb is not None else "none",
        southlander_state=hb.southlander_state if hb is not None else "unseen",
        vale_alive=hb.vale_alive if hb is not None else False,
        keepsakes=list(keepsakes or ()),
        story_outcomes=story_outcomes,
    )
