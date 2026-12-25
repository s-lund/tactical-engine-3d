"""The rules server for tests/same_choices.mjs: server/serve.py with one more way to begin a fight, POST /game/case/<name>, for the named test cases of scripts/qa_fixtures.py.
Takes the same arguments.  engine-backend is not changed; the game itself never starts this file."""
import argparse, os, sys
from pathlib import Path

game = Path(__file__).resolve().parent.parent
p = argparse.ArgumentParser()
p.add_argument("--backend", required=True)
p.add_argument("--data", required=True)
a, _ = p.parse_known_args()
backend = Path(a.backend).resolve()
Path(a.data).resolve().mkdir(parents=True, exist_ok=True)
os.environ["ENGINE_DATA_DIR"] = str(Path(a.data).resolve())
sys.argv = [x if i == 0 or not Path(x).exists() else str(Path(x).resolve()) for i, x in enumerate(sys.argv)]
sys.path[:0] = [str(game / "server"), str(backend), str(backend.parent / "scripts")]
os.chdir(backend)
import main as engine
import serve
from qa_fixtures import make_case, make_reliability_world


@engine.app.post("/game/case/{name}")
def named_case(name: str):
    now = engine.current_runtime()
    if name.startswith("reliability"):
        now.world_session = make_reliability_world(name)
        now.session, now.active_scenario_id, now.active_save_id = now.world_session.game, "drowned_mill", None
        return engine.decorate(now.world_session.to_state())
    now.session, now.world_session, now.active_scenario_id = make_case(name), None, "sandbox"
    return engine.decorate(now.session.to_state())


serve.main()
