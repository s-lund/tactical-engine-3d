"""Disposable real native-Web resolution for visual review, never earned data.

Giant Spider p351, rules/SRD_CC_v5.2.pdf; see NOTICE. Uses the existing
declared ordinary-grid diagnostic package and the actual public arena builder.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine-backend/tests'))


def make_native_web():
    from test_bm29a_arena import active
    from adventure.botanical_arena import build_botanical_arena
    from models import SelectAction

    host, state = active()
    game = build_botanical_arena(host.program, state, host._work.rng,
        lambda key: host.texts[key].text)
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.rng.seed(2)  # Actual Initiative rolls, with a hero first in this diagnostic.
    game._roll_initiative()
    while game.initiative_ties:
        game.choose_initiative(game.initiative_ties[0])
    game.round_number = 1
    game.initiative_index = game.initiative_order.index('enemy')
    game._start_individual_turn(game.units['enemy'])
    game.bind_monster_web_state(host.program, state)
    game.rng.seed(1)  # Declared diagnostic roll seed; real DEX save thereafter.
    event = game.resolve_monster_web('enemy', 'fighter')
    assert event is not None and event.save_success is False
    assert state.monster_webs and 'restrained' in game.units['fighter'].conditions
    game.initiative_index = game.initiative_order.index('fighter')
    game._start_individual_turn(game.units['fighter'])
    game.apply(SelectAction(unit_id='fighter'))
    game.rng.seed(17)  # Declared visual-test seed for the next real restrained strike.
    return game
