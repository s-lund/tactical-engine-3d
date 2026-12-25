"""Declared cabinet scene for actual object-owner and visual inspection.

Breaking Objects p178, rules/SRD_CC_v5.2.pdf; see NOTICE. Synthetic scene
coordinates and roll seed are diagnostics, never botanical/earned admission.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine-backend/tests'))


def make_cabinet():
    from adventure import candidate_v6 as c
    from adventure.botanical_arena import build_botanical_arena
    from adventure.district import DistrictSession
    from game import GameSession
    from game_authored_object_attack import ObjectPlacement
    from models import Vec3
    from test_bm26b_contract import cabinet_package
    from test_bm29a_arena import active
    from test_candidate import catalog

    old, _ = active()
    raw = old.ir.model_dump(mode='json')
    cabinet = cabinet_package()
    raw['items'].append(cabinet['items'][-1])
    raw['item_sources'].append(cabinet['item_sources'][-1])
    raw['containers'] = cabinet['containers']
    raw['authored_objects'] = cabinet['authored_objects']
    host = DistrictSession(c.Candidate.model_validate(raw),
        list(old.state.party.records.values()), catalog=catalog())
    state = host.state
    state.location = 'room'
    state.visited_locations.add('room')
    state.known_locations.add('room')
    state.mode, state.active_encounter = 'combat', 'encounter.probe'
    game = build_botanical_arena(host.program, state, host._work.rng,
        lambda key: host.texts[key].text)
    assert type(game) is GameSession
    game.deployment_pending = False
    game.show_deployment_zone = False
    game._start_individual_turn(game.units['fighter'])
    game.selected_unit_id = 'fighter'
    game.units['fighter'].position = Vec3(x=5, y=11)
    game.bind_authored_objects(host.program, state, {'object.cabinet': ObjectPlacement(
        position=Vec3(x=5, y=10), footprint_w=1, footprint_h=1)})
    game.bind_monster_web_state(host.program, state)
    game.rng.seed(5)  # Actual critical strike, without changing object HP/dice.
    return game
