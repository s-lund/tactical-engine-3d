"""Disposable diagnostic authored arena for actual native movement inspection."""
from pathlib import Path
import sys


def make_navigation(*, tree=False, down=False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine-backend/tests'))
    from test_bm29_navigation_consumers import selected
    game, _hero = selected(tree=tree)
    if down:
        native = game.units['enemy']
        native.hp = 0
        native.dead = True
        native.conditions.append('downed')
    return game
