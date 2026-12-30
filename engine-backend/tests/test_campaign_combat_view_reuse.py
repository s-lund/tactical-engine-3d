"""A district fight answers with the view it validated before the commit; it must equal a fresh one."""
from __future__ import annotations

import campaign_api
import campaign_combat
from campaign_player import project
from test_campaign_api import accept, client, combat_action, execute, start  # noqa: F401
from test_session_runtime import Tab


def _choice(combat: dict) -> dict:
    if combat['deployment_pending']:
        return {'type': 'confirm_deployment'}
    if combat['playback']:
        return {'type': 'settle_move' if combat['playback']['kind'] == 'move' else 'settle_combat'}
    if combat['pending_decision']:
        return {'type': 'decide', 'decision_id': combat['pending_decision']['id'], 'option_id': 'skip'}
    if combat['initiative_ties']:
        return {'type': 'initiative_order', 'unit_ids': combat['initiative_ties'][0]}
    hero = next((u for u in combat['units'] if u['id'] == combat['active_unit_id']), None)
    if hero is None or hero['controller'] != 'player':
        return {'type': 'end_turn'}
    if combat['selected_unit_id'] != hero['id']:
        return {'type': 'select', 'unit_id': hero['id']}
    if combat['attackable_unit_ids'] and hero['action_available']:
        return {'type': 'attack', 'unit_id': hero['id'],
                'target_id': combat['attackable_unit_ids'][0]['unit_id']}
    foes = [u['position'] for u in combat['units'] if u['controller'] != 'player' and u['hp'] > 0]
    if foes and combat['reachable_tiles'] and hero['action_available']:
        tile = min(combat['reachable_tiles'],
                   key=lambda t: min(max(abs(t['x'] - f['x']), abs(t['y'] - f['y'])) for f in foes))
        return {'type': 'move', 'unit_id': hero['id'], 'target': tile}
    return {'type': 'end_turn'}


def test_every_reply_of_a_district_fight_equals_a_fresh_projection(client, monkeypatch):  # noqa: F811
    original = campaign_combat.execute_campaign_combat
    reused = []

    def checked(session, request, **kwargs):
        seen = []
        publish = type(session)._before_publish

        def watch(self, work):
            publish(self, work)
            seen.append(self.__dict__.get('_published_combat_view'))

        with monkeypatch.context() as patch:
            patch.setattr(type(session), '_before_publish', watch)
            view = original(session, request, **kwargs)
        assert '_published_combat_view' not in session.__dict__
        assert view.model_dump_json() == project(session).model_dump_json()
        reused.append(bool(seen and seen[-1] and seen[-1][1] is view))
        return view

    monkeypatch.setattr(campaign_api, 'execute_campaign_combat', checked)
    tab = Tab(client)
    start(tab)
    accept(tab)
    state = execute(tab, 'attack', confirmed=True)
    kinds = set()
    for _ in range(60):
        if state['combat'] is None:
            break
        action = _choice(state['combat'])
        kinds.add(action['type'])
        state = combat_action(tab, action, view=state)
    assert len(reused) >= 30
    assert {'confirm_deployment', 'move', 'settle_move', 'attack', 'end_turn'} <= kinds
    assert sum(reused) >= len(reused) - 1  # Only the reply that ends the fight is projected afresh.


def test_another_projector_is_still_called(client, monkeypatch):  # noqa: F811
    tab = Tab(client)
    start(tab)
    accept(tab)
    execute(tab, 'attack', confirmed=True)
    calls = []

    def mine(session):
        calls.append(session)
        return project(session)

    monkeypatch.setattr(campaign_api, 'project', mine)
    combat_action(tab, {'type': 'confirm_deployment'})
    assert len(calls) >= 1
