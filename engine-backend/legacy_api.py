"""Standalone FastAPI router for Blackmarsh — Atacyl's Legacy (Slice 1: 0918 + 1214).

Mounts under `/legacy/*` without modifying existing `/campaigns/*`, `/borders/*`, or
`/game/*` contracts. Uses deterministic `LegacySlice1Session` backed by shared Schema-13
K1/K3 ledgers, approved `content/text/blackmarsh_legacy.yaml`, and exact SRD 5.2 rules.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from adventure.legacy_operations import LegacySlice1Session, emit_k1_faction_hooks

router = APIRouter(prefix="/legacy", tags=["blackmarsh-legacy"])

ROOT = Path(__file__).resolve().parents[1]
LEGACY_DOCS = ROOT / "docs" / "adventures" / "blackmarsh" / "legacy"


class _StrictReq(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LegacyStartRequest(_StrictReq):
    party_level: int = Field(default=6, ge=1, le=12)
    party_gp: int = Field(default=500, ge=0)
    no_cleric: bool = False
    seed: int = 918
    from_snapshot_json: str | None = None


class LegacyActionRequest(_StrictReq):
    method: str = Field(min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)


class LegacyStateResponse(BaseModel):
    package_id: str = "blackmarsh_legacy_slice1"
    location: str
    description: str
    clock_rounds: int
    party_xp: int
    party_gp: int
    state: dict[str, Any]
    k1_factions: dict[str, Any]
    k1_hooks: list[dict[str, str]]
    k3_travel: dict[str, Any]
    snapshot_json: str


_SESSIONS: dict[str, LegacySlice1Session] = {}

_SLICE1_ALLOWED_METHODS = frozenset({
    "offer_commission",
    "accept_commission",
    "travel",
    "observe_location",
    "operate_sun_shutter",
    "retreat_to_bluff_overlook",
    "take_rest",
    "temple_restore_max_hp",
    "buy_temple_counter_scroll",
    "coven_parley_pact",
    "coven_marsh_restoration",
    "activate_coven_ward_boon",
    "resolve_encounter",
    "collect_document",
    "collect_cache",
    "deliver_document",
    "settle_commission",
})


def _serialize(sess: LegacySlice1Session) -> LegacyStateResponse:
    hooks = [
        {"key": h.key, "kind": h.kind, "status": h.status, "source_anchor": h.source_anchor}
        for h in emit_k1_faction_hooks(sess.state)
    ]
    return LegacyStateResponse(
        location=sess.state.location,
        description=sess.current_description(),
        clock_rounds=sess.state.clock_rounds,
        party_xp=sess.state.party_xp_earned,
        party_gp=sess.state.gold_gp,
        state=sess.state.model_dump(mode="json"),
        k1_factions=sess.k1_factions.model_dump(mode="json"),
        k1_hooks=hooks,
        k3_travel=sess.k3_travel.model_dump(mode="json"),
        snapshot_json=sess.dump_snapshot_json(),
    )


@router.post("/slice1/start", response_model=LegacyStateResponse)
def start_legacy_slice1(body: LegacyStartRequest | None = None) -> LegacyStateResponse:
    req = body or LegacyStartRequest()
    try:
        if req.from_snapshot_json:
            sess = LegacySlice1Session.from_snapshot_json(req.from_snapshot_json)
        else:
            sess = LegacySlice1Session(
                party_level=req.party_level,
                party_gp=req.party_gp,
                no_cleric=req.no_cleric,
                seed=req.seed,
            )
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(400, str(exc)) from exc
    _SESSIONS["slice1"] = sess
    return _serialize(sess)


@router.get("/slice1/state", response_model=LegacyStateResponse)
def get_legacy_slice1_state() -> LegacyStateResponse:
    sess = _SESSIONS.get("slice1")
    if sess is None:
        raise HTTPException(404, "No active Legacy Slice 1 session. Call POST /legacy/slice1/start first.")
    return _serialize(sess)


@router.post("/slice1/action")
def act_legacy_slice1(body: LegacyActionRequest) -> dict[str, Any]:
    sess = _SESSIONS.get("slice1")
    if sess is None:
        raise HTTPException(404, "No active Legacy Slice 1 session.")
    if body.method not in _SLICE1_ALLOWED_METHODS:
        raise HTTPException(400, f"Unknown or disallowed Legacy Slice 1 action: {body.method}")
    fn = getattr(sess, body.method)
    try:
        res = fn(**body.params)
    except (TypeError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc
    return {
        "result": {
            "text_ids": res.text_ids,
            "texts": sess.resolve_texts(res.text_ids),
            "xp_awarded": res.xp_awarded,
            "gold_delta": res.gold_delta,
            "clock_delta": res.clock_delta,
            "details": res.details,
        },
        "session": _serialize(sess).model_dump(mode="json"),
    }


@router.get("/slice1/bindings")
def get_legacy_slice1_bindings() -> dict[str, Any]:
    return json.loads((LEGACY_DOCS / "proposed_bindings.json").read_text(encoding="utf-8"))


@router.get("/slice1/presentation")
def get_legacy_slice1_presentation() -> dict[str, Any]:
    return json.loads((LEGACY_DOCS / "proposed_presentation.json").read_text(encoding="utf-8"))
