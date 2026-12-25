"""Disposable L5/Fly diagnostic; ordinary controls, no earned-player claim."""
from pathlib import Path
import sys


def make_flight():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend/tests'))
    from test_bm29a_flight_consumers import ready
    game, _, _ = ready()
    return game
