"""Drive normal Initiative intents in integration fixtures that need a hero turn."""
from pydantic import TypeAdapter
from models import GameAction


def until_turn(read, act, unit_id):
    for _ in range(100):
        state = read()
        if state.get('pending_decision'):
            act(type='decide', decision_id=state['pending_decision']['id'], option_id='skip')
        elif state.get('initiative_ties'):
            act(type='initiative_order', unit_ids=state['initiative_ties'][0])
        elif state.get('playback'):
            act(type='settle_move' if state['playback']['kind'] == 'move' else 'settle_combat')
        elif state.get('active_unit_id') == unit_id or not state.get('initiative_order'):
            return
        else:
            assert state.get('active_unit_id'), 'Combat ended before the requested turn'
            act(type='end_turn')
    raise AssertionError('Did not reach the requested turn')


def world_turn(world, unit_id):
    until_turn(lambda: world.to_state().model_dump(),
               lambda **action: world.apply(TypeAdapter(GameAction).validate_python(action)), unit_id)


def api_turn(client, unit_id):
    def act(**action):
        response = client.post('/game/action', json={'action': action})
        assert response.status_code == 200, response.text
    until_turn(lambda: client.get('/game/state').json(), act, unit_id)
