"""Standalone FastAPI router for Blackmarsh Borders (Slice 1 & Slice 2).

Mounts under `/borders/*` without modifying existing `/campaigns/*` or `/game/*`
contracts. Uses deterministic `BordersSlice1Session` and `BordersSlice2Session`
backed by Schema-13 K1/K3 ledgers and exact SRD 5.2 creatures.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from adventure.borders_operations import BordersSlice1Session, BordersSlice2Session

router = APIRouter(prefix="/borders", tags=["blackmarsh-borders"])


class _StrictReq(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BordersStartRequest(_StrictReq):
    party_gp: int = Field(default=100, ge=0)
    seed: int = 42
    from_slice1_snapshot: str | None = None


class BordersActionRequest(_StrictReq):
    method: str = Field(min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)


class BordersStateResponse(BaseModel):
    slice: Literal["slice1", "slice2"]
    location: str
    description: str
    elapsed_rounds: int
    party_xp: int
    party_gp: int
    state: dict[str, Any]
    snapshot_json: str


_SESSIONS: dict[str, BordersSlice1Session | BordersSlice2Session] = {}

_SLICE1_ALLOWED_METHODS = frozenset({
    "move_local",
    "travel_regional",
    "camp_rest",
    "camp_wilderness",
    "cast_create_food_and_water",
    "accept_signal_watch",
    "light_south_signal_tower",
    "resolve_shore_scouts",
    "settle_signal_watch",
    "hear_causari_rumor10",
    "inspect_inuacus_muster",
    "question_sir_causari",
    "file_causari_witness_report",
    "accept_caravan_commission",
    "claim_ranger_scout_intel",
    "buy_from_doran",
    "buy_doran_item",
    "resolve_troll_pack_with_srd_check",
    "resolve_troll_encounter",
    "collect_muncaester_ledger",
    "inspect_caravan_cache",
    "settle_caravan_commission",
})

_SLICE1_METHOD_ALIASES: dict[str, str] = {
    "camp_wilderness": "camp_rest",
    "buy_doran_item": "buy_from_doran",
    "resolve_troll_encounter": "resolve_troll_pack_with_srd_check",
}

_SLICE2_ALLOWED_METHODS = frozenset({
    "move_local",
    "travel_regional",
    "advance_time",
    "inspect_keep_plaque",
    "resolve_ochre_jelly_encounter",
    "resolve_black_pudding_encounter",
    "cast_mending_on_gear",
    "settle_ooze_bounty",
    "accept_sigrun_dispatch",
    "resolve_sigrun_stage1_vanguard",
    "resolve_sigrun_stage2_baggage",
    "resolve_sigrun_stage3_command",
    "settle_sigrun_bounty",
    "resolve_blackoak_palisade_defense",
    "inspect_jorvik_market",
    "buy_jorvik_market_item",
    "brief_grand_kingdom_envoy",
    "negotiate_maracan_accord",
    "confront_maracan_retainers",
})


def _serialize(slice_name: Literal["slice1", "slice2"], sess: BordersSlice1Session | BordersSlice2Session) -> BordersStateResponse:
    return BordersStateResponse(
        slice=slice_name,
        location=sess.state.location,
        description=sess.current_description(),
        elapsed_rounds=sess.state.elapsed_rounds,
        party_xp=sess.state.party_xp,
        party_gp=sess.state.party_gp,
        state=sess.state.model_dump(mode="json"),
        snapshot_json=sess.dump_snapshot_json(),
    )


@router.post("/slice1/start", response_model=BordersStateResponse)
def start_slice1(body: BordersStartRequest | None = None) -> BordersStateResponse:
    req = body or BordersStartRequest()
    sess = BordersSlice1Session(party_gp=req.party_gp, seed=req.seed)
    _SESSIONS["slice1"] = sess
    return _serialize("slice1", sess)


@router.get("/slice1/state", response_model=BordersStateResponse)
def get_slice1_state() -> BordersStateResponse:
    sess = _SESSIONS.get("slice1")
    if not isinstance(sess, BordersSlice1Session):
        raise HTTPException(404, "No active Borders Slice 1 session. Call POST /borders/slice1/start first.")
    return _serialize("slice1", sess)


@router.post("/slice1/action")
def act_slice1(body: BordersActionRequest) -> dict[str, Any]:
    sess = _SESSIONS.get("slice1")
    if not isinstance(sess, BordersSlice1Session):
        raise HTTPException(404, "No active Borders Slice 1 session.")
    if body.method not in _SLICE1_ALLOWED_METHODS:
        raise HTTPException(400, f"Unknown or disallowed Slice 1 action: {body.method}")
    fn = getattr(sess, _SLICE1_METHOD_ALIASES.get(body.method, body.method))
    try:
        result = fn(**body.params)
    except (TypeError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc
    if hasattr(result, "model_dump"):
        result = result.model_dump(mode="json")
    return {"result": result, "session": _serialize("slice1", sess).model_dump(mode="json")}


@router.post("/slice2/start", response_model=BordersStateResponse)
def start_slice2(body: BordersStartRequest | None = None) -> BordersStateResponse:
    req = body or BordersStartRequest(party_gp=150, seed=107)
    try:
        if req.from_slice1_snapshot:
            sess = BordersSlice2Session.from_slice1_snapshot(req.from_slice1_snapshot, seed=req.seed)
        else:
            sess = BordersSlice2Session(party_gp=req.party_gp, seed=req.seed)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    _SESSIONS["slice2"] = sess
    return _serialize("slice2", sess)


@router.get("/slice2/state", response_model=BordersStateResponse)
def get_slice2_state() -> BordersStateResponse:
    sess = _SESSIONS.get("slice2")
    if not isinstance(sess, BordersSlice2Session):
        raise HTTPException(404, "No active Borders Slice 2 session. Call POST /borders/slice2/start first.")
    return _serialize("slice2", sess)


@router.post("/slice2/action")
def act_slice2(body: BordersActionRequest) -> dict[str, Any]:
    sess = _SESSIONS.get("slice2")
    if not isinstance(sess, BordersSlice2Session):
        raise HTTPException(404, "No active Borders Slice 2 session.")
    if body.method not in _SLICE2_ALLOWED_METHODS:
        raise HTTPException(400, f"Unknown or disallowed Slice 2 action: {body.method}")
    fn = getattr(sess, body.method)
    try:
        result = fn(**body.params)
    except (TypeError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc
    if hasattr(result, "model_dump"):
        result = result.model_dump(mode="json")
    return {"result": result, "session": _serialize("slice2", sess).model_dump(mode="json")}
