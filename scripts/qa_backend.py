"""ASGI entry point used only by the disposable QA harness."""

import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine-backend"))

from fastapi import Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from main import app as engine_app
import main as engine
from qa_fixtures import CASES, make_case

token = os.environ["TACTICAL_QA_TOKEN"]
origin = os.environ["TACTICAL_QA_ORIGIN"]
assert os.environ.get("ENGINE_DATA_DIR"), "QA requires disposable data"
_base_data_dir = Path(os.environ["ENGINE_DATA_DIR"]).resolve()


class _BatchPrepareRequest(BaseModel):
    case: str = ""
    data_subdir: str


@engine_app.get("/_qa/health")
def health():
    return {"token": token}


@engine_app.get("/_qa/cases")
def cases():
    return CASES


@engine_app.post('/_qa/bm22/{stage}')
def bm22_seed(stage: str):
    if stage not in {'gate', 'arrival', 'dark-ring', 'drained-combat'}:
        raise HTTPException(404, 'Unknown BM22 review stage')
    from qa_bm22_fixtures import seed
    return seed(stage)


@engine_app.post('/_qa/bm29-study/{stage}')
def bm29_study_seed(stage: str):
    if stage not in {'study', 'cache-light', 'cache-dark'}:
        raise HTTPException(404, 'Unknown disposable study stage')
    from qa_bm29_study_fixture import seed
    return seed(stage)


@engine_app.post('/_qa/w7/{scenario}/{size}/{kind}')
def w7_seed(scenario: str, size: int, kind: str):
    if scenario not in ('drowned_mill', 'hollowbeck') or size not in range(1, 5) or kind not in ('cache', 'combat'):
        raise HTTPException(404, 'Unknown W7 journey')
    from qa_w7_fixtures import seed
    seed(engine.current_runtime(), scenario, size, kind)
    return engine.decorate(engine.current_runtime().world_session.to_state())


@engine_app.post('/_qa/spells-l6/{surface}/{spell}')
def spells_l6_seed(surface: str, spell: str):
    """A caster who learned `spell` in a real level 11 level-up, standing where it is legal."""
    from qa_spells_l6 import seed
    try:
        world = seed(surface, spell)
    except KeyError as exc:
        raise HTTPException(404, 'Unknown level 6 spell setup') from exc
    runtime = engine.current_runtime()
    runtime.world_session, runtime.session = world, world.game
    runtime.active_scenario_id, runtime.active_save_id = world.ir.adventure.id, None
    return engine.decorate(world.to_state())


@engine_app.get("/_qa/resources")
def resources():
    """Read-only durable resource inspection for isolated acceptance assertions."""
    runtime = engine.current_runtime()
    units = runtime.world_session._resource_units() if runtime.world_session else runtime.session.units
    return {key: unit.model_dump(mode='json') for key, unit in units.items()}


@engine_app.post('/_qa/restoration/{missing}')
def restoration_seed(missing: int):
    if missing not in (1, 2, 5):
        raise HTTPException(404, 'Unknown disposable restoration setup')
    from qa_restoration_fixture import seed
    return seed(missing)


@engine_app.post('/_qa/fighter/{stage}')
def fighter_stage(stage: str):
    """Seed only XP/check rolls/encounter setup; progression and use stay UI actions."""
    from srd.dice import Dice, ScriptedRng
    world = engine.current_runtime().world_session
    if world is None or world.game.pending_decision is not None:
        raise HTTPException(409, 'Start an adventure and resolve its pending decisions first.')
    if stage == 'xp':
        world._award('qa.fighter.progression', 2700)
    elif stage == 'checks':
        world.location_id = 'loc.sluice_gate'
        world.dice = Dice(ScriptedRng([10, 8, 1, 1, 10] + [20] * 100))
    elif stage in {'combat', 'champion'}:
        world.location_id = 'loc.grain_store'
        # Actual authored opponents, formation, Initiative and combat rules.
        world._start_combat(world.ir.encounter('encounter.bandits'))
        world.game.rng = (ScriptedRng([8, 12, 13, 19] + [1] * 100)
                          if stage == 'champion' else __import__('random').Random(8))
    else:
        raise HTTPException(404, 'Unknown Fighter QA stage.')
    return engine.decorate(world.to_state())


@engine_app.post("/_qa/cases/{name}")
def load_case(name: str):
    if name not in CASES:
        raise HTTPException(404, "Unknown named QA case")
    if name == 'f4-lighting':
        from qa_f4_fixtures import make_lighting
        runtime = engine.current_runtime()
        runtime.world_session = make_lighting()
        from persist import get_store
        get_store().put_party(runtime.world_session.saved_party)
        runtime.session = runtime.world_session.game
        runtime.active_scenario_id = 'hollowbeck'
        runtime.active_save_id = None
        return engine.decorate(runtime.world_session.to_state())
    if name == 'f2-rewards':
        from qa_f2_fixtures import make_rewards
        runtime = engine.current_runtime()
        runtime.world_session = make_rewards()
        from persist import get_store
        get_store().put_party(runtime.world_session.saved_party)
        runtime.session = runtime.world_session.game
        runtime.active_scenario_id = 'drowned_mill'
        runtime.active_save_id = None
        return engine.decorate(runtime.world_session.to_state())
    if name == 'c2-access':
        from qa_c2_fixtures import make_access
        engine.current_runtime().world_session = make_access()
        engine.current_runtime().session = engine.current_runtime().world_session.game
        engine.current_runtime().active_scenario_id = 'drowned_mill'
        return engine.decorate(engine.current_runtime().world_session.to_state())
    if name in {'reliability-supplies', 'reliability-capacity'}:
        from qa_fixtures import make_reliability_world
        engine.current_runtime().world_session = make_reliability_world(name)
        engine.current_runtime().session = engine.current_runtime().world_session.game
        engine.current_runtime().active_scenario_id = 'drowned_mill'
        engine.current_runtime().active_save_id = None
        return engine.decorate(engine.current_runtime().world_session.to_state())
    if name in {'presentation-surrender','presentation-departure'}:
        from qa_presentation_fixtures import make_presentation_world
        engine.current_runtime().world_session=make_presentation_world(name)
        engine.current_runtime().session=engine.current_runtime().world_session.game
        engine.current_runtime().active_scenario_id='drowned_mill'
        return engine.decorate(engine.current_runtime().world_session.to_state())
    if name == 'reliability-settlement':
        from qa_fixtures import make_settlement_case
        engine.current_runtime().world_session = make_settlement_case()
        engine.current_runtime().session = engine.current_runtime().world_session.game
        engine.current_runtime().active_scenario_id = 'hollowbeck'
        return engine.decorate(engine.current_runtime().world_session.to_state())
    if name in {'level-four-advancement', 'short-rest'}:
        from qa_fixtures import make_advancement_case, make_short_rest_case
        engine.current_runtime().world_session = make_advancement_case() if name == 'level-four-advancement' else make_short_rest_case()
        engine.current_runtime().session = engine.current_runtime().world_session.game
        engine.current_runtime().active_scenario_id = 'drowned_mill'
        return engine.decorate(engine.current_runtime().world_session.to_state())
    engine.current_runtime().session = make_case(name)
    engine.current_runtime().world_session = None
    engine.current_runtime().active_scenario_id = "sandbox"
    return engine.decorate(engine.current_runtime().session.to_state())


@engine_app.middleware("http")
async def named_case_init(request, call_next):
    name = os.environ.get("TACTICAL_QA_CASE")
    if name and request.method == "POST" and request.url.path == "/game/init":
        if name == 'w7':
            return JSONResponse(engine.decorate(engine.current_runtime().world_session.to_state()).model_dump(mode='json'))
        return JSONResponse(load_case(name).model_dump(mode="json"))
    return await call_next(request)


@engine_app.post("/_qa/batch/prepare")
def batch_prepare(body: _BatchPrepareRequest, x_qa_token: str = Header(default="")):
    """Switch active QA case and isolate disposable storage/sessions for batched runs."""
    if x_qa_token != token:
        raise HTTPException(403, "QA ownership token mismatch")
    if body.case and body.case not in CASES:
        raise HTTPException(404, f"Unknown named QA case: {body.case}")
    if not re.fullmatch(r"[a-z0-9-]+", body.data_subdir):
        raise HTTPException(400, "Invalid disposable data_subdir")
    target = (_base_data_dir / body.data_subdir).resolve()
    if not target.is_relative_to(_base_data_dir):
        raise HTTPException(400, "data_subdir escapes QA data root")
    target.mkdir(parents=True, exist_ok=True)
    os.environ["ENGINE_DATA_DIR"] = str(target)
    os.environ["TACTICAL_QA_CASE"] = body.case
    from persist import set_store
    set_store(None)
    _session_middleware.sessions.clear()
    from game import GameSession
    engine.session = GameSession()
    engine.world_session = None
    engine.campaign_session = None
    engine.active_save_id = None
    engine.active_scenario_id = None
    return {"ok": True, "case": body.case, "data_dir": str(target)}


# Wrap rather than change production CORS policy. Production main:app never
# imports this module or exposes the QA ownership endpoint.
from session_runtime import SessionMiddleware
_session_middleware = SessionMiddleware(engine_app)
app = CORSMiddleware(_session_middleware, allow_origins=[origin],
                     allow_methods=["*"], allow_headers=["*"],
                     expose_headers=["X-State-Revision", "X-Game-Incarnation"])
