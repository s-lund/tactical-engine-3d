"""R6 Task P4: Regional combat revision, session protocol, and arena staging regressions.

Verifies `docs/restructuring/save-compatibility.md` Section 5 (`P4`),
`docs/session-protocol.md`, and `docs/restructuring/tasks.yaml` (`P4`):
- Smoking Bay `encounter.bmsb.0909_maelstrom` stale campaign revision `4` against `5`
  with fresh, valid tab headers (`If-Match: 6`, valid `X-Game-Incarnation`, fresh
  `X-Request-Id`) returns HTTP `409` while leaving `deployment_pending=True`,
  pending events, active unit, RNG, campaign revision `5`, and tab revision `6`
  100% untouched; subsequent valid `revision: 5` succeeds exactly once.
- Stale second tab (`If-Match` mismatch, `X-Game-Incarnation` mismatch, and
  cross-tab durable `CampaignStore` owner drift) returns HTTP `409` before
  touching the arena, while preserving safe rejoin and recovery rules.
- Delayed / stale playback acknowledgments (`playback_id`, `playback_epoch`,
  boolean `playback_id=True`, late ack after settlement) return HTTP `409`
  without mutating the arena; duplicate old-`If-Match` ack replays safely
  without settling the next animation; stale campaign revision on a valid
  playback ack leaves the animation pending and uncached.
- Exact `X-Request-Id` replay returns the cached committed response without
  re-executing or awarding twice (including victory settlement); reusing the
  same `X-Request-Id` with a changed retry body returns HTTP `409`; failed
  `409` responses are never cached.
- Rejection after staged arena mutation, failed outgoing projection, failed
  settlement SQLite write/commit, and late ASGI response failure never leak
  mutations into live `_arc_combat`, RNG, deployment, pending state, or revisions.
- Successful settlement advances campaign progress once and clears `_arc_combat`
  only after durable commit; district combat, manual saves, retreat, concession,
  and interrupted-combat recovery rules remain preserved.

Section A runs pure non-HTTP `unit` tests (including real `SessionMiddleware`
via a zero-socket sync ASGI driver) cleanly inside restricted environments
(`-m "not api"`). Section B runs the full FastAPI `TestClient` `api` suite.

All tests run on isolated `tmp_path` directories and exercise existing SRD 5.2
consumers unchanged (see repository `NOTICE`).
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import random
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from starlette.responses import JSONResponse

from adventure import district_state as d
from adventure.campaign_state import RandomState
from adventure.campaign_store import CampaignConflict, CampaignStore
from adventure.district import IntentError
import campaign_api
import campaign_api_models as m
import campaign_arcs
from campaign_arcs import ArcPlaybackConflict, execute_regional_arc_intent
import campaign_combat
import campaign_manual_saves as manual
import campaign_packages
import campaign_player
from campaign_player import PlayerCampaignSession, project
from models import (
    CharacterDraft,
    ConfirmDeploymentAction,
    EndTurnAction,
    SettleMoveAction,
)
from persist import JsonStore, set_store
import session_runtime
from session_runtime import SessionMiddleware
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from storage_records import RecordUnavailable
from test_campaign_api import accept, current, execute, start
from test_session_runtime import Tab


# ---------------------------------------------------------------------------
# Shared builders and state-snapshot helpers (zero TestClient references)
# ---------------------------------------------------------------------------


def _make_l8_smoking_bay_campaign(
    root: Path, *, seed: int = 504
) -> tuple[PlayerCampaignSession, CampaignStore]:
    """Build the exact Level-8 Smoking Bay quartet from save-compatibility.md Section 5 (P4)."""
    store = CampaignStore(root)
    ir, catalog, bindings, _ = campaign_packages.package()
    specs = [
        ("h1", "Ada", "fighter", "champion", "soldier"),
        ("h2", "Ember", "sorcerer", "draconic_sorcery", "sage"),
        ("h3", "Dawn", "cleric", "life_domain", "acolyte"),
        ("h4", "Shade", "rogue", "thief", "criminal"),
    ]
    records = {}
    units = {}
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = 8
        rec.subclass = subclass
        rec.hp = rec.hp_max = 76 if cls_id == "fighter" else 62
        rec.xp = 34000
        rec.gold_gp = 1500 if idx == 0 else 0
        if cls_id in {"cleric", "sorcerer"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            rec.spell_selection = recommended(
                cls_id,
                level=8,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 8
        records[hid] = rec
        u = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        u.hp = u.hp_max = rec.hp_max
        units[hid] = u
    party = d.Party(records=records, units=units, currency_gp=1500, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="P4 Smoking Bay Quartet",
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    return session, store


def _snapshot_regional_arena(session: PlayerCampaignSession) -> dict[str, Any]:
    """Capture every live arena, RNG, pending, and campaign-revision field for exact equality checks."""
    ctx = getattr(session, "_arc_combat", None)
    work_rng = RandomState.capture(session.rng_state()).model_dump(mode="json")
    if ctx is None:
        return {
            "campaign_revision": session.state.revision,
            "record_revision": session.saved_record().revision,
            "work_rng": work_rng,
            "has_arc_combat": False,
        }
    g = ctx.game
    pending = getattr(g, "_pending", None)
    return {
        "campaign_revision": session.state.revision,
        "record_revision": session.saved_record().revision,
        "work_rng": work_rng,
        "has_arc_combat": True,
        "encounter_id": ctx.encounter_id,
        "deployment_pending": g.deployment_pending,
        "combat_over": g.combat_over,
        "combat_wiped": g.combat_wiped,
        "round_number": g.round_number,
        "active_unit_id": g.active_unit_id,
        "selected_unit_id": g.selected_unit_id,
        "initiative_order": list(g.initiative_order),
        "initiative_ties": [list(t) for t in g.initiative_ties],
        "pending_decision": g.pending_decision.model_dump(mode="json") if g.pending_decision else None,
        "pending_playback": (
            {"id": pending.id, "kind": pending.kind} if pending is not None else None
        ),
        "playback_epoch": g._playback_epoch,
        "combat_log_len": len(g.combat_log),
        "arena_rng": RandomState.capture(g.rng.getstate()).model_dump(mode="json"),
        "units": {
            uid: u.model_dump(mode="json")
            for uid, u in sorted(g.units.items())
        },
    }


def _snapshot_disk_state(root: Path, instance_id: str) -> dict[str, Any]:
    rec, region = CampaignStore(root).get_with_region(instance_id)
    st = rec.snapshot.state
    return {
        "revision": rec.revision,
        "state_revision": st.revision,
        "elapsed_rounds": st.elapsed_rounds,
        "party_gp": st.party.currency_gp,
        "party_xp": {hid: r.xp for hid, r in sorted(st.party.records.items())},
        "rng": rec.snapshot.rng.model_dump(mode="json"),
        "region": region.canonical_dump() if region is not None else None,
    }


def _run_coro_sync(coro):
    """Drive an uncontended ASGI coroutine synchronously without spawning sockets/event loops."""
    try:
        while True:
            yielded = coro.send(None)
            raise AssertionError(f"Unexpected async suspension in sync ASGI driver: {yielded!r}")
    except StopIteration as stop:
        return stop.value


@dataclass
class _SyncResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")


class _SyncCampaignASGIApp:
    """Minimal zero-socket ASGI dispatcher invoking real `campaign_api` endpoints under `SessionMiddleware`."""

    def __init__(self, *, after_combat_hook=None):
        self.after_combat_hook = after_combat_hook

    async def __call__(self, scope, receive, send):
        method = scope["method"]
        path = scope["path"]
        raw_body = b""
        if method not in {"GET", "HEAD", "OPTIONS"}:
            while True:
                ev = await receive()
                raw_body += ev.get("body", b"")
                if not ev.get("more_body", False):
                    break
        payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        try:
            if method == "GET" and path == "/game/state":
                rt = session_runtime.current_runtime()
                data = {
                    "state_revision": rt.revision,
                    "session_instance": rt.incarnation,
                }
            elif method == "GET" and path == "/campaigns/active":
                res = campaign_api.active_campaign()
                data = res.model_dump(mode="json") if res is not None else None
            elif method == "POST" and path.startswith("/campaigns/") and path.endswith("/resume"):
                cid = path[len("/campaigns/") : -len("/resume")]
                res = campaign_api.resume_campaign(cid, m.ResumeRequest.model_validate(payload))
                data = res.model_dump(mode="json")
            elif method == "POST" and path.startswith("/campaigns/") and path.endswith("/intent"):
                cid = path[len("/campaigns/") : -len("/intent")]
                res = campaign_api.campaign_intent(cid, m.IntentRequest.model_validate(payload))
                data = res.model_dump(mode="json")
            elif method == "POST" and path.startswith("/campaigns/") and path.endswith("/combat"):
                cid = path[len("/campaigns/") : -len("/combat")]
                res = campaign_api.campaign_combat(cid, m.CombatRequest.model_validate(payload))
                if self.after_combat_hook is not None:
                    self.after_combat_hook(cid, res)
                data = res.model_dump(mode="json")
            elif method == "POST" and path.startswith("/campaigns/") and path.endswith("/saves"):
                cid = path[len("/campaigns/") : -len("/saves")]
                res = campaign_api.save_campaign(cid, manual.SaveRequest.model_validate(payload))
                data = res.model_dump(mode="json")
            else:
                raise HTTPException(404, f"Unknown path: {method} {path}")
            await JSONResponse(data, 200)(scope, receive, send)
        except HTTPException as exc:
            await JSONResponse({"detail": exc.detail}, exc.status_code)(scope, receive, send)
        except ValidationError as exc:
            await JSONResponse({"detail": exc.errors()}, 422)(scope, receive, send)
        except RecordUnavailable as exc:
            await JSONResponse({"detail": str(exc)}, 409)(scope, receive, send)
        except OSError:
            await JSONResponse(
                {"detail": "Could not read or save progress. Check storage and retry; existing records were preserved."},
                503,
            )(scope, receive, send)
        except RuntimeError as exc:
            await JSONResponse({"detail": str(exc)}, 500)(scope, receive, send)


class _SyncTab:
    """Zero-socket tab client exercising real `SessionMiddleware` headers (`X-Game-Session`, `If-Match`, `X-Request-Id`, `X-Game-Incarnation`)."""

    def __init__(self, middleware: SessionMiddleware, session_id: str | None = None):
        self.middleware = middleware
        self.session_id = session_id or str(uuid4())
        self.revision = "0"
        self.incarnation = ""
        self.read()

    def request(
        self,
        method: str,
        path: str,
        body: Any = None,
        *,
        headers: dict[str, str] | None = None,
        update_revision: bool = True,
    ) -> _SyncResponse:
        raw_body = b"" if body is None else json.dumps(body).encode("utf-8")
        hdrs = dict(headers or {"X-Game-Session": self.session_id})
        if raw_body and "Content-Type" not in hdrs:
            hdrs["Content-Type"] = "application/json"
        raw_headers = [(k.lower().encode("ascii"), v.encode("utf-8")) for k, v in hdrs.items()]
        delivered = False

        async def receive():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": raw_body, "more_body": False}
            return {"type": "http.disconnect"}

        out: list[dict[str, Any]] = []

        async def send(msg):
            out.append(msg)

        scope = {
            "type": "http",
            "method": method,
            "path": path,
            "query_string": b"",
            "headers": raw_headers,
        }
        _run_coro_sync(self.middleware(scope, receive, send))
        start_msg = next(m for m in out if m["type"] == "http.response.start")
        resp_body = b"".join(m.get("body", b"") for m in out if m["type"] == "http.response.body")
        resp_headers = {k.decode("ascii").lower(): v.decode("utf-8") for k, v in start_msg.get("headers", [])}
        if update_revision and "x-state-revision" in resp_headers:
            self.revision = resp_headers["x-state-revision"]
        if "x-game-incarnation" in resp_headers:
            self.incarnation = resp_headers["x-game-incarnation"]
        return _SyncResponse(status_code=start_msg["status"], headers=resp_headers, body=resp_body)

    def read(self) -> dict[str, Any]:
        resp = self.request("GET", "/game/state")
        assert resp.status_code == 200, resp.text
        return resp.json()

    def active(self) -> dict[str, Any] | None:
        resp = self.request("GET", "/campaigns/active")
        assert resp.status_code == 200, resp.text
        return resp.json()

    def headers(self, *, request_id: str | None = None, if_match: str | None = None, incarnation: str | None = None) -> dict[str, str]:
        return {
            "X-Game-Session": self.session_id,
            "X-Game-Incarnation": self.incarnation if incarnation is None else incarnation,
            "If-Match": self.revision if if_match is None else if_match,
            "X-Request-Id": str(uuid4()) if request_id is None else request_id,
        }

    def post(self, path: str, body: Any = None, *, headers: dict[str, str] | None = None, update_revision: bool = True) -> _SyncResponse:
        return self.request(
            "POST",
            path,
            body if body is not None else {},
            headers=self.headers() if headers is None else headers,
            update_revision=update_revision,
        )

    def runtime(self) -> session_runtime.Runtime:
        return self.middleware.sessions[self.session_id]


def _setup_maelstrom_combat_sync(
    tmp_path: Path, *, seed: int = 504, after_combat_hook=None
) -> tuple[SessionMiddleware, _SyncTab, str, dict[str, Any]]:
    """Run the exact Smoking Bay P4 setup through real `SessionMiddleware`, stopping at rev 5 / tab rev 6."""
    set_store(JsonStore(tmp_path))
    created, _ = _make_l8_smoking_bay_campaign(tmp_path, seed=seed)
    cid = created.instance_id
    mw = SessionMiddleware(_SyncCampaignASGIApp(after_combat_hook=after_combat_hook))
    tab = _SyncTab(mw)
    assert tab.post(f"/campaigns/{cid}/resume", {}).status_code == 200

    steps = [
        ("hub", "enter_smoking_bay", {"slice": "slice1"}),
        ("smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"}),
        ("smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True}),
        ("smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"}),
        ("smoking_bay", "start_tactical_combat", {"encounter_id": "encounter.bmsb.0909_maelstrom"}),
    ]
    view: dict[str, Any] = {}
    for rev, (arc, method, params) in enumerate(steps):
        resp = tab.post(
            f"/campaigns/{cid}/intent",
            {
                "revision": rev,
                "intent": {"type": "regional_arc", "arc": arc, "method": method, "params": params},
            },
        )
        assert resp.status_code == 200, resp.text
        view = resp.json()
    return mw, tab, cid, view


def _advance_to_player_move_playback(
    post_combat,
    view: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Advance combat to a player hero turn and issue a real `move`, returning (moved_view, hero)."""
    for _ in range(80):
        combat = view["combat"]
        assert combat is not None
        if combat["deployment_pending"]:
            action: dict[str, Any] = {"type": "confirm_deployment"}
            extra: dict[str, Any] = {}
        elif combat["playback"] is not None:
            action = {"type": "settle_move" if combat["playback"]["kind"] == "move" else "settle_combat"}
            extra = {"playback_id": combat["playback"]["id"], "playback_epoch": combat["playback_epoch"]}
        elif combat["pending_decision"] is not None:
            opts = combat["pending_decision"]["options"]
            opt_id = "skip" if any(o["id"] == "skip" for o in opts) else opts[0]["id"]
            action = {"type": "decide", "decision_id": combat["pending_decision"]["id"], "option_id": opt_id}
            extra = {}
        elif combat["initiative_ties"]:
            action = {"type": "initiative_order", "unit_ids": combat["initiative_ties"][0]}
            extra = {}
        else:
            active_id = combat["active_unit_id"]
            hero = next((u for u in combat["units"] if u["id"] == active_id), None)
            if hero is not None and hero["controller"] == "player" and hero["hp"] > 0:
                sel = post_combat({"revision": view["revision"], "action": {"type": "select", "unit_id": hero["id"]}})
                tiles = sel["combat"]["reachable_tiles"]
                if tiles:
                    target = min(
                        tiles,
                        key=lambda t: abs(t["x"] - hero["position"]["x"]) + abs(t["y"] - hero["position"]["y"]),
                    )
                    moved = post_combat(
                        {
                            "revision": sel["revision"],
                            "action": {"type": "move", "unit_id": hero["id"], "target": target},
                        }
                    )
                    if moved["combat"] is not None and moved["combat"]["playback"] is not None:
                        return moved, hero
                    view = moved
                    continue
            action = {"type": "end_turn"}
            extra = {}
        view = post_combat({"revision": view["revision"], "action": action, **extra})
    raise AssertionError("Could not reach a player movement playback in regional combat")


# ===========================================================================
# SECTION A — Direct non-HTTP unit & sync-ASGI SessionMiddleware tests
# (Run cleanly inside restricted sandboxes via `-m "not api"`)
# ===========================================================================


def test_p4_smoking_bay_maelstrom_stale_revision_4_against_5_rejected_and_rev_5_succeeds_once(tmp_path: Path):
    """Exact P4 Smoking Bay reproducer: valid tab headers + stale body rev 4 against 5 -> HTTP 409."""
    try:
        _mw, tab, cid, started = _setup_maelstrom_combat_sync(tmp_path, seed=504)
        assert started["revision"] == 5
        assert tab.revision == "6"
        assert started["combat"]["deployment_pending"] is True

        live_session = tab.runtime().campaign_session
        before_arena = _snapshot_regional_arena(live_session)
        before_disk = _snapshot_disk_state(tmp_path, cid)

        # Send stale campaign revision 4 against 5 with fresh, valid tab headers (If-Match: 6).
        stale_req_id = str(uuid4())
        stale_hdrs = tab.headers(request_id=stale_req_id)
        stale_resp = tab.post(
            f"/campaigns/{cid}/combat",
            {"revision": 4, "action": {"type": "confirm_deployment"}},
            headers=stale_hdrs,
        )
        assert stale_resp.status_code == 409, stale_resp.text
        assert stale_resp.headers["x-state-revision"] == "6"
        assert tab.revision == "6"
        assert stale_req_id not in tab.runtime().responses

        # Every live arena field, pending state, RNG, campaign rev, tab rev, and disk state stays unchanged.
        assert _snapshot_regional_arena(live_session) == before_arena
        assert _snapshot_disk_state(tmp_path, cid) == before_disk
        active_after_stale = tab.active()
        assert active_after_stale["revision"] == 5
        assert active_after_stale["combat"]["deployment_pending"] is True

        # Subsequent valid request (revision: 5) succeeds exactly once.
        valid_resp = tab.post(
            f"/campaigns/{cid}/combat",
            {"revision": 5, "action": {"type": "confirm_deployment"}},
        )
        assert valid_resp.status_code == 200, valid_resp.text
        valid_view = valid_resp.json()
        assert valid_view["revision"] == 5
        assert valid_view["state_revision"] == 7
        assert valid_resp.headers["x-state-revision"] == "7"
        assert valid_view["combat"]["deployment_pending"] is False
        assert live_session._arc_combat.game.deployment_pending is False
    finally:
        set_store(None)


def test_p4_stale_second_tab_headers_and_cross_tab_durable_owner_drift_reject_before_arena(tmp_path: Path):
    """Stale If-Match, stale X-Game-Incarnation, and cross-tab durable owner drift all return 409 before touching arena."""
    try:
        mw, tab_a, cid, started = _setup_maelstrom_combat_sync(tmp_path, seed=504)
        assert started["revision"] == 5
        assert tab_a.revision == "6"
        live_a = tab_a.runtime().campaign_session
        before_a = _snapshot_regional_arena(live_a)

        # 1. Stale tab revision (`If-Match: 5` against live tab revision `6`) -> 409 before touching arena.
        stale_if_match = tab_a.post(
            f"/campaigns/{cid}/combat",
            {"revision": 5, "action": {"type": "confirm_deployment"}},
            headers=tab_a.headers(if_match="5"),
        )
        assert stale_if_match.status_code == 409
        assert stale_if_match.headers["x-state-revision"] == "6"
        assert _snapshot_regional_arena(live_a) == before_a

        # 2. Stale `X-Game-Incarnation` (restarted backend / retired tab) -> 409 before touching arena.
        stale_inc = tab_a.post(
            f"/campaigns/{cid}/combat",
            {"revision": 5, "action": {"type": "confirm_deployment"}},
            headers=tab_a.headers(incarnation=str(uuid4())),
        )
        assert stale_inc.status_code == 409
        assert "checkpoint" in stale_inc.json()["detail"].lower()
        assert _snapshot_regional_arena(live_a) == before_a

        # 3. Same tab cannot discard its own unchanged active regional arena via `/resume`.
        assert tab_a.post(f"/campaigns/{cid}/resume", {}).status_code == 409
        assert tab_a.post(f"/campaigns/{cid}/resume", {"recover_interrupted": True}).status_code == 409
        assert _snapshot_regional_arena(live_a) == before_a

        # 4. Second independent tab resumes the same expedition and advances durable `CampaignStore` 5 -> 6.
        tab_b = _SyncTab(mw)
        resumed_b = tab_b.post(f"/campaigns/{cid}/resume", {})
        assert resumed_b.status_code == 200, resumed_b.text
        assert resumed_b.json()["revision"] == 5
        moved_b = tab_b.post(
            f"/campaigns/{cid}/intent",
            {
                "revision": 5,
                "intent": {
                    "type": "regional_arc",
                    "arc": "smoking_bay",
                    "method": "travel_to",
                    "params": {"destination": "loc.bmsb.neptar_grotto"},
                },
            },
        )
        assert moved_b.status_code == 200, moved_b.text
        assert moved_b.json()["revision"] == 6

        # 5. Tab A's obsolete arena STILL has valid Tab A headers (`If-Match: 6`) and body rev 5,
        #    but durable owner moved to 6 -> HTTP 409 BEFORE touching Tab A's arena!
        cross_tab = tab_a.post(
            f"/campaigns/{cid}/combat",
            {"revision": 5, "action": {"type": "confirm_deployment"}},
        )
        assert cross_tab.status_code == 409, cross_tab.text
        assert _snapshot_regional_arena(live_a) == before_a

        # 6. Obsolete Tab A still cannot switch to an unrelated expedition, but CAN rejoin the same durable owner.
        assert tab_a.post(f"/campaigns/{uuid4()}/resume", {}).status_code == 409
        rejoined = tab_a.post(f"/campaigns/{cid}/resume", {})
        assert rejoined.status_code == 200, rejoined.text
        rejoined_view = rejoined.json()
        assert rejoined_view["revision"] == 6
        assert rejoined_view["combat"] is None
        assert rejoined_view["regional_arcs"]["smoking_bay"]["location_id"] == "loc.bmsb.neptar_grotto"
    finally:
        set_store(None)


def test_p4_delayed_and_stale_playback_acknowledgments_and_duplicate_ack_replay(tmp_path: Path):
    """Late/wrong playback acks (including bool playback_id and stale campaign rev) return 409 without mutating arena."""
    try:
        _mw, tab, cid, started = _setup_maelstrom_combat_sync(tmp_path, seed=504)

        def post_ok(body: dict[str, Any]) -> dict[str, Any]:
            r = tab.post(f"/campaigns/{cid}/combat", body)
            assert r.status_code == 200, r.text
            return r.json()

        moved, _hero = _advance_to_player_move_playback(post_ok, started)
        live = tab.runtime().campaign_session
        pb1 = moved["combat"]["playback"]
        epoch1 = moved["combat"]["playback_epoch"]
        assert pb1 is not None and pb1["kind"] == "move"
        before_ack = _snapshot_regional_arena(live)
        tab_rev_before = tab.revision

        # 1. Wrong playback_id -> 409, animation stays pending.
        wrong_id = tab.post(
            f"/campaigns/{cid}/combat",
            {
                "revision": moved["revision"],
                "action": {"type": "settle_move"},
                "playback_id": pb1["id"] + 99,
                "playback_epoch": epoch1,
            },
        )
        assert wrong_id.status_code == 409
        assert _snapshot_regional_arena(live) == before_ack
        assert tab.revision == tab_rev_before

        # 2. Wrong playback_epoch -> 409, animation stays pending.
        wrong_epoch = tab.post(
            f"/campaigns/{cid}/combat",
            {
                "revision": moved["revision"],
                "action": {"type": "settle_move"},
                "playback_id": pb1["id"],
                "playback_epoch": str(uuid4()),
            },
        )
        assert wrong_epoch.status_code == 409
        assert _snapshot_regional_arena(live) == before_ack

        # 3. Boolean playback_id=True (Python True == 1 trap!) -> 409 via middleware AND direct operation!
        bool_resp = tab.post(
            f"/campaigns/{cid}/combat",
            {
                "revision": moved["revision"],
                "action": {"type": "settle_move"},
                "playback_id": True,
                "playback_epoch": epoch1,
            },
        )
        assert bool_resp.status_code == 409
        assert _snapshot_regional_arena(live) == before_ack
        # Direct Python bypass of Pydantic/middleware also rejects bool playback_id with ArcPlaybackConflict.
        fake_bool_req = SimpleNamespace(
            revision=moved["revision"],
            action=SettleMoveAction(),
            playback_id=True,
            playback_epoch=epoch1,
        )
        with pytest.raises(ArcPlaybackConflict):
            campaign_combat.execute_regional_combat_action(live, fake_bool_req)
        assert _snapshot_regional_arena(live) == before_ack

        # 4. Valid playback_id & epoch WITH stale campaign body revision 4 against 5 -> 409, animation stays pending & uncached!
        stale_rev_ack = tab.post(
            f"/campaigns/{cid}/combat",
            {
                "revision": moved["revision"] - 1,
                "action": {"type": "settle_move"},
                "playback_id": pb1["id"],
                "playback_epoch": epoch1,
            },
        )
        assert stale_rev_ack.status_code == 409
        assert tab.revision == tab_rev_before
        assert _snapshot_regional_arena(live) == before_ack
        assert len(tab.runtime().acknowledgments) == 0

        # 5. Valid settle_move succeeds once!
        ack1_headers = tab.headers()
        ack1_body = {
            "revision": moved["revision"],
            "action": {"type": "settle_move"},
            "playback_id": pb1["id"],
            "playback_epoch": epoch1,
        }
        settled1 = tab.post(f"/campaigns/{cid}/combat", ack1_body, headers=ack1_headers)
        assert settled1.status_code == 200, settled1.text
        settled1_view = settled1.json()
        assert settled1_view["combat"]["playback"] is None

        # 6. Direct call with settle_move when NO animation is pending raises ArcPlaybackConflict -> HTTP 409.
        with pytest.raises(ArcPlaybackConflict):
            campaign_combat.execute_regional_combat_action(
                live,
                m.CombatRequest(
                    revision=settled1_view["revision"],
                    action=SettleMoveAction(),
                    playback_id=pb1["id"],
                    playback_epoch=epoch1,
                ),
            )

        # 7. Start a second movement animation; verify duplicate old-If-Match ack replays cached 200 without
        #    touching the new walk, while a late ack with current If-Match returns 409 without touching the new walk!
        moved2, _ = _advance_to_player_move_playback(post_ok, settled1_view)
        pb2 = moved2["combat"]["playback"]
        assert pb2 is not None and pb2["id"] != pb1["id"]
        before_late = _snapshot_regional_arena(live)

        dup_old_headers = {**ack1_headers, "X-Request-Id": str(uuid4())}
        dup_resp = tab.post(f"/campaigns/{cid}/combat", ack1_body, headers=dup_old_headers, update_revision=False)
        assert dup_resp.status_code == 200
        assert dup_resp.json() == settled1_view
        assert _snapshot_regional_arena(live) == before_late

        late_current = tab.post(f"/campaigns/{cid}/combat", ack1_body)
        assert late_current.status_code == 409
        assert _snapshot_regional_arena(live) == before_late
    finally:
        set_store(None)


def test_p4_exact_request_id_replay_and_changed_retry_body_conflict(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Exact X-Request-Id replay returns cached response without re-running; changed retry body returns 409."""
    try:
        _mw, tab, cid, started = _setup_maelstrom_combat_sync(tmp_path, seed=504)
        calls = {"count": 0}
        orig_exec = campaign_combat.execute_regional_combat_action

        def counting_exec(*args, **kwargs):
            calls["count"] += 1
            return orig_exec(*args, **kwargs)

        monkeypatch.setattr(campaign_combat, "execute_regional_combat_action", counting_exec)

        req_id = str(uuid4())
        headers = tab.headers(request_id=req_id)
        body = {"revision": started["revision"], "action": {"type": "confirm_deployment"}}

        first = tab.post(f"/campaigns/{cid}/combat", body, headers=headers)
        assert first.status_code == 200, first.text
        assert calls["count"] == 1
        after_first = _snapshot_regional_arena(tab.runtime().campaign_session)

        # Exact same X-Request-Id + identical body -> replays cached 200 without touching arena!
        replay = tab.post(f"/campaigns/{cid}/combat", body, headers=headers)
        assert replay.status_code == 200
        assert replay.json() == first.json()
        assert replay.headers["x-state-revision"] == first.headers["x-state-revision"]
        assert calls["count"] == 1
        assert _snapshot_regional_arena(tab.runtime().campaign_session) == after_first

        # Same X-Request-Id + changed retry body -> HTTP 409 conflict!
        changed_action = tab.post(
            f"/campaigns/{cid}/combat",
            {"revision": started["revision"], "action": {"type": "end_turn"}},
            headers=headers,
        )
        assert changed_action.status_code == 409
        assert "different action" in changed_action.json()["detail"].lower()
        assert calls["count"] == 1
        assert _snapshot_regional_arena(tab.runtime().campaign_session) == after_first

        changed_rev = tab.post(
            f"/campaigns/{cid}/combat",
            {"revision": started["revision"] - 1, "action": {"type": "confirm_deployment"}},
            headers={**headers, "If-Match": tab.revision},
        )
        assert changed_rev.status_code == 409
        assert calls["count"] == 1
        assert _snapshot_regional_arena(tab.runtime().campaign_session) == after_first
    finally:
        set_store(None)


def test_p4_rejection_after_staged_mutation_failed_projection_and_late_asgi_failure_never_leak(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Rejected staged mutations, failed projection, failed settlement SQL/commit, and late ASGI errors leak zero state."""
    try:
        hook_state = {"fail_after": False}

        def after_combat_hook(_cid, _res):
            if hook_state["fail_after"]:
                raise RuntimeError("Injected late response serialization failure")

        _mw, tab, cid, started = _setup_maelstrom_combat_sync(
            tmp_path, seed=504, after_combat_hook=after_combat_hook
        )
        live = tab.runtime().campaign_session
        before_arena = _snapshot_regional_arena(live)
        before_disk = _snapshot_disk_state(tmp_path, cid)
        tab_rev_before = tab.revision
        game_cls = live._arc_combat.game.__class__
        orig_apply = game_cls.apply

        # 1. Action mutates staged arena (deployment, round, HP, RNG) before raising ValueError -> 400, zero leak!
        def mutate_then_reject(game_self, action):
            game_self.deployment_pending = False
            game_self.round_number = 99
            game_self.rng.random()
            first_hero = next(u for u in game_self.units.values() if u.controller == "player")
            first_hero.hp = 1
            raise ValueError("synthetic_invalid_after_mutation")

        monkeypatch.setattr(game_cls, "apply", mutate_then_reject)
        rejected = tab.post(
            f"/campaigns/{cid}/combat",
            {"revision": started["revision"], "action": {"type": "confirm_deployment"}},
        )
        monkeypatch.setattr(game_cls, "apply", orig_apply)
        assert rejected.status_code == 400
        assert tab.revision == tab_rev_before
        assert _snapshot_regional_arena(live) == before_arena
        assert _snapshot_disk_state(tmp_path, cid) == before_disk

        # 2. Failed outgoing `CampaignView` projection -> 500, zero leak!
        def fail_project(*args, **kwargs):
            raise RuntimeError("Injected outgoing projection failure")

        with monkeypatch.context() as mp:
            mp.setattr(campaign_player, "project", fail_project)
            proj_fail = tab.post(
                f"/campaigns/{cid}/combat",
                {"revision": started["revision"], "action": {"type": "confirm_deployment"}},
            )
        assert proj_fail.status_code == 500
        assert tab.revision == tab_rev_before
        assert _snapshot_regional_arena(live) == before_arena
        assert _snapshot_disk_state(tmp_path, cid) == before_disk

        # 3. Late ASGI error AFTER ongoing staged arena published -> SessionMiddleware.restore_campaign rolls back!
        hook_state["fail_after"] = True
        late_fail = tab.post(
            f"/campaigns/{cid}/combat",
            {"revision": started["revision"], "action": {"type": "confirm_deployment"}},
        )
        hook_state["fail_after"] = False
        assert late_fail.status_code == 500
        assert tab.revision == tab_rev_before
        assert _snapshot_regional_arena(live) == before_arena
        assert _snapshot_disk_state(tmp_path, cid) == before_disk

        # 4. Settlement SQL (`_write_region`) and pre-commit (`_commit`) faults leave live arena & disk untouched!
        def finish_victory_on_end_turn(game_self, action):
            if getattr(action, "type", None) == "end_turn":
                game_self.deployment_pending = False
                for u in game_self.units.values():
                    if u.controller == "ai":
                        u.hp = 0
                        u.dead = True
                game_self._check_combat_over()
                return game_self.to_state()
            return orig_apply(game_self, action)

        for fault_attr in ("_write_region", "_commit"):
            with monkeypatch.context() as mp:
                mp.setattr(game_cls, "apply", finish_victory_on_end_turn)
                mp.setattr(
                    CampaignStore,
                    fault_attr,
                    lambda *args, **kwargs: (_ for _ in ()).throw(OSError(f"Injected {fault_attr} failure")),
                )
                sql_fail = tab.post(
                    f"/campaigns/{cid}/combat",
                    {"revision": started["revision"], "action": {"type": "end_turn"}},
                )
            assert sql_fail.status_code == 503
            assert tab.revision == tab_rev_before
            assert _snapshot_regional_arena(live) == before_arena
            assert _snapshot_disk_state(tmp_path, cid) == before_disk
    finally:
        set_store(None)


def test_p4_successful_settlement_advances_once_replays_safely_and_preserves_retreat_and_concede(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Victory settlement advances Smoking Bay progress once, replays safely, and preserves manual save/retreat/concede."""
    try:
        # Part 1: Victory settlement + exact X-Request-Id replay + manual save + disk reload.
        root1 = tmp_path / "victory"
        _mw, tab, cid, started = _setup_maelstrom_combat_sync(root1, seed=504)
        live = tab.runtime().campaign_session
        assert started["regional_arcs"]["smoking_bay"]["viz_total"] == 3
        xp_before = {p["record"]["id"]: p["record"]["xp"] for p in started["party"]}

        game_cls = live._arc_combat.game.__class__
        orig_apply = game_cls.apply

        def finish_victory_on_end_turn(game_self, action):
            if getattr(action, "type", None) == "end_turn":
                game_self.deployment_pending = False
                for u in game_self.units.values():
                    if u.controller == "ai":
                        u.hp = 0
                        u.dead = True
                game_self._check_combat_over()
                return game_self.to_state()
            return orig_apply(game_self, action)

        win_req_id = str(uuid4())
        win_headers = tab.headers(request_id=win_req_id)
        win_body = {"revision": started["revision"], "action": {"type": "end_turn"}}

        with monkeypatch.context() as mp:
            mp.setattr(game_cls, "apply", finish_victory_on_end_turn)
            win_resp = tab.post(f"/campaigns/{cid}/combat", win_body, headers=win_headers)
        assert win_resp.status_code == 200, win_resp.text
        win_view = win_resp.json()
        assert win_view["revision"] == 6
        assert win_view["combat"] is None
        assert getattr(live, "_arc_combat", None) is None
        assert win_view["regional_arcs"]["smoking_bay"]["site_status"]["0909_maelstrom"] == "defeated"
        assert win_view["regional_arcs"]["smoking_bay"]["viz_total"] == 9  # 3 + 6 once only
        assert win_view["regional_arcs"]["smoking_bay"]["viz_club_invited"] is True
        xp_after = {p["record"]["id"]: p["record"]["xp"] for p in win_view["party"]}
        assert all(xp_after[hid] > xp_before[hid] for hid in xp_before)
        disk_after_win = _snapshot_disk_state(root1, cid)
        assert disk_after_win["revision"] == 6

        # Exact replay of victory settlement returns cached 200 and NEVER awards XP/Viz/revision twice!
        replay_win = tab.post(f"/campaigns/{cid}/combat", win_body, headers=win_headers)
        assert replay_win.status_code == 200
        assert replay_win.json() == win_view
        assert _snapshot_disk_state(root1, cid) == disk_after_win

        # Reusing win_req_id with a changed body returns 409!
        assert (
            tab.post(
                f"/campaigns/{cid}/combat",
                {"revision": 6, "action": {"type": "confirm_deployment"}},
                headers=win_headers,
            ).status_code
            == 409
        )
        # Fresh post-settlement combat request with stale rev 5 returns 409!
        assert (
            tab.post(f"/campaigns/{cid}/combat", {"revision": 5, "action": {"type": "end_turn"}}).status_code == 409
        )
        assert _snapshot_disk_state(root1, cid) == disk_after_win

        # Manual save immediately after settlement succeeds cleanly.
        saved = tab.post(f"/campaigns/{cid}/saves", {"name": "After Maelstrom Victory", "revision": 6})
        assert saved.status_code == 200, saved.text

        # Part 2: Retreat & Concede preserve revision validation and clean recovery.
        root2 = tmp_path / "retreat_concede"
        _mw2, tab2, cid2, started2 = _setup_maelstrom_combat_sync(root2, seed=505)
        live2 = tab2.runtime().campaign_session
        before_retreat = _snapshot_regional_arena(live2)

        # Stale revision on retreat returns 409 and keeps arena live.
        stale_retreat = tab2.post(
            f"/campaigns/{cid2}/intent",
            {
                "revision": started2["revision"] - 1,
                "intent": {"type": "regional_arc", "arc": "smoking_bay", "method": "retreat_active_combat", "params": {}},
            },
        )
        assert stale_retreat.status_code == 409
        assert _snapshot_regional_arena(live2) == before_retreat

        # Valid retreat clears `_arc_combat` atomically and advances revision once (5 -> 6).
        ok_retreat = tab2.post(
            f"/campaigns/{cid2}/intent",
            {
                "revision": started2["revision"],
                "intent": {"type": "regional_arc", "arc": "smoking_bay", "method": "retreat_active_combat", "params": {}},
            },
        )
        assert ok_retreat.status_code == 200, ok_retreat.text
        assert ok_retreat.json()["revision"] == 6
        assert ok_retreat.json()["combat"] is None
        assert getattr(live2, "_arc_combat", None) is None

        # Relaunch combat (6 -> 7), down all party heroes, reject stale concede, then confirm valid concede (7 -> 8).
        relaunch = tab2.post(
            f"/campaigns/{cid2}/intent",
            {
                "revision": 6,
                "intent": {
                    "type": "regional_arc",
                    "arc": "smoking_bay",
                    "method": "start_tactical_combat",
                    "params": {"encounter_id": "encounter.bmsb.0909_maelstrom"},
                },
            },
        )
        assert relaunch.status_code == 200, relaunch.text
        assert relaunch.json()["revision"] == 7
        for u in live2._arc_combat.game.units.values():
            if u.controller == "player":
                u.hp = 0
        assert (
            tab2.post(
                f"/campaigns/{cid2}/intent",
                {"revision": 6, "intent": {"type": "accept_defeat", "confirmed": True}},
            ).status_code
            == 409
        )
        assert live2._arc_combat is not None
        conceded = tab2.post(
            f"/campaigns/{cid2}/intent",
            {"revision": 7, "intent": {"type": "accept_defeat", "confirmed": True}},
        )
        assert conceded.status_code == 200, conceded.text
        assert conceded.json()["revision"] == 8
        assert conceded.json()["combat"] is None
        assert getattr(live2, "_arc_combat", None) is None
        assert all(u.hp >= 1 for u in live2.state.party.units.values())
    finally:
        set_store(None)


def test_p4_preserves_district_combat_playback_and_animation_game_isolation(tmp_path: Path):
    """Non-regional district combat, manual event recording, and `_animation_game` isolation stay intact."""
    # 1. `_animation_game` never leaks sandbox `runtime.session` onto `/campaigns/{id}/combat` routes.
    rt = session_runtime.Runtime()
    rt.campaign_session = None
    assert session_runtime._animation_game(rt, campaign_combat=True) is None
    assert session_runtime._animation_game(rt, campaign_combat=True, instance_id="camp-1") is None
    assert session_runtime._animation_game(rt, campaign_combat=False) is rt.session

    fake_arc = SimpleNamespace(_pending=SimpleNamespace(id=7), _playback_epoch="ep-arc")
    fake_work = SimpleNamespace(_pending=SimpleNamespace(id=3), _playback_epoch="ep-work")
    rt.campaign_session = SimpleNamespace(
        instance_id="camp-1",
        _work=SimpleNamespace(game=fake_work),
        _arc_combat=SimpleNamespace(game=fake_arc),
    )
    assert session_runtime._animation_game(rt, campaign_combat=True) is fake_arc
    assert session_runtime._animation_game(rt, campaign_combat=True, instance_id="camp-1") is fake_arc
    assert session_runtime._animation_game(rt, campaign_combat=True, instance_id="camp-other") is None
    rt.campaign_session._arc_combat = None
    assert session_runtime._animation_game(rt, campaign_combat=True, instance_id="camp-1") is fake_work

    # 2. Direct district combat playback conflict maps through `campaign_combat.execute_campaign_combat` -> 409.
    set_store(JsonStore(tmp_path))
    try:
        session, _store = _make_l8_smoking_bay_campaign(tmp_path, seed=506)
        campaign_api.activate(session)
        # No active district combat game -> playback ack raises ArcPlaybackConflict -> HTTP 409.
        with pytest.raises(ArcPlaybackConflict):
            campaign_combat.execute_campaign_combat(
                session,
                m.CombatRequest(
                    revision=session.state.revision,
                    action=SettleMoveAction(),
                    playback_id=1,
                    playback_epoch="missing",
                ),
                dispatch=campaign_api.dispatch,
            )
        # Non-playback combat action with stale revision on non-regional session -> IntentError('stale_revision') -> 409.
        with pytest.raises(HTTPException) as exc_info:
            campaign_api.campaign_combat(
                session.instance_id,
                m.CombatRequest(revision=99, action=ConfirmDeploymentAction()),
            )
        assert exc_info.value.status_code == 409
    finally:
        set_store(None)


# ===========================================================================
# SECTION B — Full HTTP `TestClient` `api` integration tests
# (Auto-marked `api` by `suite_registry.py`; run with loopback access)
# ===========================================================================


@pytest.fixture
def isolated_http_client(tmp_path: Path):
    import main

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(main.app, raise_server_exceptions=False) as client:
            yield client, tmp_path
    finally:
        set_store(None)


def _send_regional_http(
    tab: Tab,
    cid: str,
    rev: int,
    arc: str,
    method: str,
    params: dict[str, Any] | None = None,
    *,
    expected_status: int | None = 200,
):
    resp = tab.post(
        f"/campaigns/{cid}/intent",
        {
            "revision": rev,
            "intent": {"type": "regional_arc", "arc": arc, "method": method, "params": params or {}},
        },
    )
    if expected_status is not None:
        assert resp.status_code == expected_status, resp.text
    return resp


def _setup_maelstrom_http(client: TestClient, root: Path, *, seed: int = 504) -> tuple[Tab, str, dict[str, Any]]:
    created, _ = _make_l8_smoking_bay_campaign(root, seed=seed)
    cid = created.instance_id
    tab = Tab(client)
    assert tab.post(f"/campaigns/{cid}/resume", {}).status_code == 200
    _send_regional_http(tab, cid, 0, "hub", "enter_smoking_bay", {"slice": "slice1"})
    _send_regional_http(tab, cid, 1, "smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"})
    _send_regional_http(tab, cid, 2, "smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True})
    _send_regional_http(tab, cid, 3, "smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"})
    started = _send_regional_http(
        tab, cid, 4, "smoking_bay", "start_tactical_combat", {"encounter_id": "encounter.bmsb.0909_maelstrom"}
    ).json()
    return tab, cid, started


def test_http_p4_smoking_bay_maelstrom_stale_revision_409_and_valid_rev5_once(isolated_http_client):
    """Full HTTP P4 scenario: rev 4 against 5 with valid If-Match 6 -> 409, deployment still pending, rev 5 succeeds once."""
    client, root = isolated_http_client
    tab, cid, started = _setup_maelstrom_http(client, root, seed=504)
    assert started["revision"] == 5
    assert tab.revision == "6"
    assert started["combat"]["deployment_pending"] is True
    disk_before = _snapshot_disk_state(root, cid)

    stale = tab.post(
        f"/campaigns/{cid}/combat",
        {"revision": 4, "action": {"type": "confirm_deployment"}},
    )
    assert stale.status_code == 409, stale.text
    assert stale.headers["x-state-revision"] == "6"
    assert tab.revision == "6"
    after_stale = current(tab)
    assert after_stale["revision"] == 5
    assert after_stale["combat"]["deployment_pending"] is True
    assert after_stale["combat"]["active_unit_id"] == started["combat"]["active_unit_id"]
    assert _snapshot_disk_state(root, cid) == disk_before

    valid = tab.post(
        f"/campaigns/{cid}/combat",
        {"revision": 5, "action": {"type": "confirm_deployment"}},
    )
    assert valid.status_code == 200, valid.text
    assert valid.json()["combat"]["deployment_pending"] is False
    assert valid.headers["x-state-revision"] == "7"


def test_http_p4_stale_second_tab_and_cross_tab_owner_rejoin(isolated_http_client):
    """Full HTTP check for stale If-Match, stale X-Game-Incarnation, and cross-tab durable owner drift + safe rejoin."""
    client, root = isolated_http_client
    tab_a, cid, started = _setup_maelstrom_http(client, root, seed=504)
    assert started["revision"] == 5

    # Stale If-Match and stale incarnation rejected before touching arena.
    bad_match_headers = {**tab_a.headers(), "If-Match": "5"}
    assert client.post(
        f"/campaigns/{cid}/combat",
        json={"revision": 5, "action": {"type": "confirm_deployment"}},
        headers=bad_match_headers,
    ).status_code == 409
    bad_inc_headers = {**tab_a.headers(), "X-Game-Incarnation": str(uuid4())}
    assert client.post(
        f"/campaigns/{cid}/combat",
        json={"revision": 5, "action": {"type": "confirm_deployment"}},
        headers=bad_inc_headers,
    ).status_code == 409
    assert current(tab_a)["combat"]["deployment_pending"] is True

    # Tab B resumes and advances durable CampaignStore 5 -> 6.
    tab_b = Tab(client)
    assert tab_b.post(f"/campaigns/{cid}/resume", {}).status_code == 200
    _send_regional_http(tab_b, cid, 5, "smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"})

    # Tab A's combat action now hits durable owner conflict -> 409, arena untouched, and rejoin succeeds.
    assert tab_a.post(
        f"/campaigns/{cid}/combat",
        {"revision": 5, "action": {"type": "confirm_deployment"}},
    ).status_code == 409
    assert current(tab_a)["combat"]["deployment_pending"] is True
    assert tab_a.post(f"/campaigns/{uuid4()}/resume", {}).status_code == 409
    rejoined = tab_a.post(f"/campaigns/{cid}/resume", {})
    assert rejoined.status_code == 200, rejoined.text
    assert rejoined.json()["revision"] == 6
    assert rejoined.json()["combat"] is None


def test_http_p4_delayed_playback_ack_exact_replay_and_changed_retry_body(isolated_http_client):
    """Full HTTP check for exact X-Request-Id replay, changed retry body 409, and delayed/duplicate playback acks."""
    client, root = isolated_http_client
    tab, cid, started = _setup_maelstrom_http(client, root, seed=504)

    # Exact replay vs changed retry body on confirm_deployment.
    hdrs = tab.headers()
    deploy_body = {"revision": started["revision"], "action": {"type": "confirm_deployment"}}
    first = client.post(f"/campaigns/{cid}/combat", json=deploy_body, headers=hdrs)
    assert first.status_code == 200, first.text
    replay = client.post(f"/campaigns/{cid}/combat", json=deploy_body, headers=hdrs)
    assert replay.status_code == 200 and replay.json() == first.json()
    changed = client.post(
        f"/campaigns/{cid}/combat",
        json={"revision": started["revision"], "action": {"type": "end_turn"}},
        headers=hdrs,
    )
    assert changed.status_code == 409
    tab.read()

    def post_ok(body: dict[str, Any]) -> dict[str, Any]:
        r = tab.post(f"/campaigns/{cid}/combat", body)
        assert r.status_code == 200, r.text
        return r.json()

    moved, _ = _advance_to_player_move_playback(post_ok, current(tab))
    pb1 = moved["combat"]["playback"]
    epoch1 = moved["combat"]["playback_epoch"]
    assert pb1 is not None

    # Wrong playback_epoch, wrong playback_id, and stale campaign revision all return 409.
    assert tab.post(
        f"/campaigns/{cid}/combat",
        {"revision": moved["revision"], "action": {"type": "settle_move"}, "playback_id": pb1["id"], "playback_epoch": str(uuid4())},
    ).status_code == 409
    assert tab.post(
        f"/campaigns/{cid}/combat",
        {"revision": moved["revision"] - 1, "action": {"type": "settle_move"}, "playback_id": pb1["id"], "playback_epoch": epoch1},
    ).status_code == 409
    assert current(tab)["combat"]["playback"]["id"] == pb1["id"]

    ack_hdrs = tab.headers()
    ack_body = {
        "revision": moved["revision"],
        "action": {"type": "settle_move"},
        "playback_id": pb1["id"],
        "playback_epoch": epoch1,
    }
    settled1 = client.post(f"/campaigns/{cid}/combat", json=ack_body, headers=ack_hdrs)
    assert settled1.status_code == 200, settled1.text
    tab.read()

    moved2, _ = _advance_to_player_move_playback(post_ok, current(tab))
    pb2_id = moved2["combat"]["playback"]["id"]
    assert pb2_id != pb1["id"]

    # Duplicate old-If-Match ack replays 200 without settling pb2; late ack with current If-Match returns 409!
    dup_resp = client.post(
        f"/campaigns/{cid}/combat",
        json=ack_body,
        headers={**ack_hdrs, "X-Request-Id": str(uuid4())},
    )
    assert dup_resp.status_code == 200
    assert current(tab)["combat"]["playback"]["id"] == pb2_id
    assert tab.post(f"/campaigns/{cid}/combat", ack_body).status_code == 409
    assert current(tab)["combat"]["playback"]["id"] == pb2_id


def test_http_p4_staged_rejection_projection_and_settlement_faults_and_single_victory_replay(
    isolated_http_client, monkeypatch: pytest.MonkeyPatch
):
    """Full HTTP check for staged rejection, projection failure, settlement SQL failure, and single-award victory replay."""
    client, root = isolated_http_client
    tab, cid, started = _setup_maelstrom_http(client, root, seed=504)
    from game import GameSession

    orig_apply = GameSession.apply
    tab_rev_before = tab.revision
    disk_before = _snapshot_disk_state(root, cid)

    # 1. Rejection after mutation inside staged arena -> HTTP 400, deployment_pending still True.
    def mutate_then_reject(game_self, action):
        game_self.deployment_pending = False
        raise ValueError("http_staged_reject")

    with monkeypatch.context() as mp:
        mp.setattr(GameSession, "apply", mutate_then_reject)
        r400 = tab.post(f"/campaigns/{cid}/combat", {"revision": 5, "action": {"type": "confirm_deployment"}})
    assert r400.status_code == 400
    assert tab.revision == tab_rev_before
    assert current(tab)["combat"]["deployment_pending"] is True

    # 2. Failed outgoing projection -> HTTP 500, deployment_pending still True.
    with monkeypatch.context() as mp:
        mp.setattr(
            campaign_player,
            "project",
            lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("http_proj_fail")),
        )
        r500 = client.post(
            f"/campaigns/{cid}/combat",
            json={"revision": 5, "action": {"type": "confirm_deployment"}},
            headers=tab.headers(),
        )
    assert r500.status_code == 500
    tab.read()
    assert tab.revision == tab_rev_before
    assert current(tab)["combat"]["deployment_pending"] is True

    # 3. Settlement commit failure -> HTTP 503, combat still active, disk untouched.
    def finish_on_end_turn(game_self, action):
        if getattr(action, "type", None) == "end_turn":
            game_self.deployment_pending = False
            for u in game_self.units.values():
                if u.controller == "ai":
                    u.hp = 0
                    u.dead = True
            game_self._check_combat_over()
            return game_self.to_state()
        return orig_apply(game_self, action)

    with monkeypatch.context() as mp:
        mp.setattr(GameSession, "apply", finish_on_end_turn)
        mp.setattr(
            CampaignStore,
            "_commit",
            lambda *args, **kwargs: (_ for _ in ()).throw(OSError("http_commit_fail")),
        )
        r503 = tab.post(f"/campaigns/{cid}/combat", {"revision": 5, "action": {"type": "end_turn"}})
    assert r503.status_code == 503
    assert tab.revision == tab_rev_before
    assert current(tab)["combat"] is not None
    assert _snapshot_disk_state(root, cid) == disk_before

    # 4. Retry settlement once -> HTTP 200, rev 5 -> 6, Viz 3 -> 9; exact replay returns cached 200 without double award!
    win_hdrs = tab.headers()
    win_body = {"revision": 5, "action": {"type": "end_turn"}}
    with monkeypatch.context() as mp:
        mp.setattr(GameSession, "apply", finish_on_end_turn)
        won = client.post(f"/campaigns/{cid}/combat", json=win_body, headers=win_hdrs)
    assert won.status_code == 200, won.text
    won_view = won.json()
    assert won_view["revision"] == 6
    assert won_view["combat"] is None
    assert won_view["regional_arcs"]["smoking_bay"]["viz_total"] == 9
    assert won_view["regional_arcs"]["smoking_bay"]["site_status"]["0909_maelstrom"] == "defeated"

    replayed = client.post(f"/campaigns/{cid}/combat", json=win_body, headers=win_hdrs)
    assert replayed.status_code == 200
    assert replayed.json() == won_view
    assert CampaignStore(root).get(cid).revision == 6


def test_http_p4_district_combat_recovery_rules_preserved(isolated_http_client):
    """Non-regional district combat keeps interrupted_combat explicit recovery and stale revision rejection."""
    client, _root = isolated_http_client
    tab = Tab(client)
    view = start(tab)
    view = accept(tab, view=view)
    live = execute(tab, "attack", confirmed=True, view=view)
    assert live["combat"]["deployment_pending"] is True

    # Stale campaign revision on district combat returns 409 and keeps deployment pending.
    stale = tab.post(
        f"/campaigns/{view['id']}/combat",
        {"revision": live["revision"] - 1, "action": {"type": "confirm_deployment"}},
    )
    assert stale.status_code == 409
    assert current(tab)["combat"]["deployment_pending"] is True

    # Another tab cannot silently resume interrupted district combat without explicit recovery.
    other = Tab(client)
    assert other.post(f"/campaigns/{view['id']}/resume", {}).status_code == 409
    recovered = other.post(f"/campaigns/{view['id']}/resume", {"recover_interrupted": True})
    assert recovered.status_code == 200, recovered.text
    assert recovered.json()["combat"] is None
    assert recovered.json()["view"]["mode"] == "explore"
