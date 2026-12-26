"""TKT-128: the autosave preference and validated recovery choices over HTTP.

Contract: docs/live-combat-checkpoints.md, Sections 3, 5 and 6.
"""
from contextlib import closing
from copy import deepcopy
import json
import sqlite3
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from adventure.campaign_live_storage import payload_sha256
from adventure.campaign_store import CampaignStore
from campaign_live_checkpoint import LIVE_RECOVERY_UNAVAILABLE, REASONS, REPLAY_FAILED
from persist import get_store
from session_runtime import SessionMiddleware
from test_campaign_api import accept, client, combat_action, current, execute, ready_turn, start, travel
from test_campaign_regional_live_checkpoint import _launch_smoking_bay_maelstrom
from test_session_runtime import Tab


def put(tab, path, body):
    response = tab.client.put(path, json=body, headers=tab.headers())
    tab.revision = response.headers['x-state-revision']
    return response


def prefer(tab, cid, enabled):
    response = put(tab, f'/campaigns/{cid}/live-combat-autosave', {'enabled': enabled})
    assert response.status_code == 200, response.text
    return response.json()


def listed(client, cid):
    response = client.get('/campaigns')
    assert response.status_code == 200, response.text
    return next(row for row in response.json() if row['id'] == cid)


def options(row):
    return {option['kind']: option for option in row['recovery_options']}


def live_body(row):
    option = options(row)['live_checkpoint']
    return {'recovery': 'live_checkpoint', 'revision': option['revision'], 'checkpoint_id': option['checkpoint_id']}


def arena(view):
    result = deepcopy(view['combat'])
    for key in ('playback_epoch', 'state_revision', 'session_instance', 'saved_party_id'):
        result.pop(key, None)
    return result


def dump(root):
    """Every durable campaign row, to prove a read or refusal wrote nothing."""
    with closing(sqlite3.connect(CampaignStore(root).path)) as connection:
        return list(connection.iterdump())


def sql(root, statement, *params):
    with closing(sqlite3.connect(CampaignStore(root).path)) as connection:
        assert connection.execute(statement, params).rowcount == 1
        connection.commit()


@pytest.fixture
def fight(client):
    """A district fight with one accepted action and autosaving on."""
    tab = Tab(client)
    view = start(tab)
    prefer(tab, view['id'], True)
    execute(tab, 'attack', confirmed=True, view=accept(tab, view=view))
    return tab, combat_action(tab, {'type': 'confirm_deployment'})


@pytest.fixture(scope='module')
def _regional_template(tmp_path_factory):
    template_root = tmp_path_factory.mktemp('regional_maelstrom_template')
    _, _, cid = _launch_smoking_bay_maelstrom(template_root)
    return template_root, cid


@pytest.fixture
def regional(client, _regional_template):
    """A regional fight held only by the store, as after a restart."""
    import shutil
    template_root, cid = _regional_template
    dest = get_store().root
    for item in template_root.iterdir():
        if item.is_file():
            shutil.copy2(item, dest / item.name)
    return CampaignStore(dest), cid


def test_preference_persists_and_reopened_campaign_lists_only_its_valid_choices(client):
    import main
    tab = Tab(client)
    view = start(tab)
    cid, path = view['id'], f"/campaigns/{view['id']}/live-combat-autosave"
    assert listed(client, cid)['live_combat_autosave'] is False
    on = prefer(tab, cid, True)
    assert on == listed(client, cid)
    assert on['live_combat_autosave'] is True and on['recovery_options'] == []
    assert on['revision'] == view['revision']  # A preference is not an expedition change.

    for bad in ({}, {'enabled': 1}, {'enabled': 'true'}, {'enabled': False, 'revision': 0}):
        assert put(tab, path, bad).status_code == 422
    assert put(tab, f'/campaigns/{uuid4()}/live-combat-autosave', {'enabled': True}).status_code == 404
    assert listed(client, cid) == on

    execute(tab, 'attack', confirmed=True, view=accept(tab))
    fighting = combat_action(tab, {'type': 'confirm_deployment'})
    root = get_store().root
    before = dump(root)
    with TestClient(SessionMiddleware(main.app)) as restarted:
        row = listed(restarted, cid)
        choices = options(row)
        assert set(choices) == {'live_checkpoint', 'precombat'} and row['live_combat_autosave'] is True
        assert choices['live_checkpoint']['available'] and not choices['live_checkpoint']['rewinds_combat']
        assert choices['live_checkpoint']['reason'] is None
        assert choices['precombat']['available'] and choices['precombat']['rewinds_combat']

        fresh = Tab(restarted, tab.session_id)
        assert current(fresh) is None
        assert fresh.post(f'/campaigns/{cid}/resume', {}).status_code == 409  # Never chosen for the player.
        resumed = fresh.post(f'/campaigns/{cid}/resume', live_body(row))
        assert resumed.status_code == 200, resumed.text
        assert arena(resumed.json()) == arena(fighting)
        assert resumed.json()['party'] == fighting['party'] and resumed.json()['view'] == fighting['view']
        assert resumed.json()['revision'] == fighting['revision']
        assert dump(root) == before  # Restoring replays in isolation and publishes nothing.
        ready_turn(fresh)
        advanced = combat_action(fresh, {'type': 'end_turn'})
        again = Tab(restarted).post(f'/campaigns/{cid}/resume', live_body(listed(restarted, cid)))
        assert again.status_code == 200, again.text
        assert arena(again.json()) == arena(advanced)


def test_memory_continuation_stays_distinct_and_turning_off_retires_only_the_saved_fight(client, fight):
    tab, view = fight
    cid, path = view['id'], f"/campaigns/{view['id']}/resume"
    row = listed(client, cid)
    for body in ({}, {'recover_interrupted': True}, live_body(row)):
        assert tab.post(path, body).status_code == 409
        assert current(tab)['combat'] == view['combat']

    off = prefer(tab, cid, False)
    assert off['live_combat_autosave'] is False and set(options(off)) == {'precombat'}
    assert off['revision'] == view['revision'] and arena(current(tab)) == arena(view)
    refused = Tab(client).post(path, live_body(row))
    assert refused.status_code == 409 and refused.json()['detail'] == LIVE_RECOVERY_UNAVAILABLE

    # The arena in memory is still playable and can publish again once re-enabled.
    prefer(tab, cid, True)
    assert set(options(listed(client, cid))) == {'precombat'}
    ready_turn(tab)
    combat_action(tab, {'type': 'end_turn'})
    assert options(listed(client, cid))['live_checkpoint']['available']


DAMAGE = {
    'stale': ('UPDATE campaign_live_checkpoints SET revision=revision-1',),
    'incompatible_build': ('UPDATE campaign_live_checkpoints SET engine_fingerprint=?', '0' * 64),
    'damaged': ("UPDATE campaign_live_checkpoints SET payload=substr(payload, 1, 40)",),
    'disabled': ("UPDATE campaign_preferences SET payload='{'",),
}


@pytest.mark.parametrize('status', DAMAGE)
@pytest.mark.parametrize('recovery', [{'recover_interrupted': True}, {'recovery': 'precombat'}])
def test_unusable_live_data_explains_itself_and_keeps_the_precombat_checkpoint(client, fight, status, recovery):
    _, view = fight
    cid, root = view['id'], get_store().root
    request = live_body(listed(client, cid))
    sql(root, *DAMAGE[status])
    before = dump(root)

    choices = options(listed(client, cid))
    assert choices['live_checkpoint']['status'] == status and not choices['live_checkpoint']['available']
    assert choices['live_checkpoint']['reason'] == REASONS[status]
    assert choices['precombat']['available']
    other = Tab(client)
    refused = other.post(f'/campaigns/{cid}/resume', request)
    assert refused.status_code == 409 and refused.json()['detail'] == REASONS[status]
    assert current(other) is None and dump(root) == before

    recovered = other.post(f'/campaigns/{cid}/resume', recovery)
    assert recovered.status_code == 200, recovered.text
    assert recovered.json()['combat'] is None and recovered.json()['revision'] == view['revision'] + 1
    after = listed(client, cid)
    assert after['recovery_options'] == [] and not after['interrupted_combat']


def test_damaged_live_columns_never_hide_the_expedition(client, fight):
    _, view = fight
    sql(get_store().root, "UPDATE campaign_live_checkpoints SET checkpoint_id='broken'")
    choices = options(listed(client, view['id']))
    assert choices['live_checkpoint']['status'] == 'damaged' and choices['precombat']['available']
    refused = Tab(client).post(f"/campaigns/{view['id']}/resume", {
        'recovery': 'live_checkpoint', 'revision': view['revision'], 'checkpoint_id': str(uuid4())})
    assert refused.status_code == 409 and refused.json()['detail'] == REASONS['damaged']


def test_contradictory_and_stale_commands_are_rejected_before_mutation(client, fight):
    _, view = fight
    cid, path, root = view['id'], f"/campaigns/{view['id']}/resume", get_store().root
    good = live_body(listed(client, cid))
    other = Tab(client)
    held = travel(other, 'temple', view=start(other))
    before = dump(root)
    cases = [
        (422, {**good, 'recover_interrupted': True}),
        (422, {**good, 'recovery': 'precombat'}),
        (422, {'recovery': 'live_checkpoint', 'revision': good['revision']}),
        (409, {**good, 'revision': good['revision'] - 1}),
        (409, {**good, 'checkpoint_id': str(uuid4())}),
        (409, {'recovery': 'precombat', 'revision': good['revision'] - 1}),
    ]
    for status, body in cases:
        response = other.post(path, body)
        assert response.status_code == status, (body, response.text)
        if status == 409:
            assert 'expedition changed' in response.text
        assert dump(root) == before and current(other)['id'] == held['id']
    missing = other.post(f'/campaigns/{uuid4()}/resume', good)
    assert missing.status_code == 404

    # The untouched listing still works, and the older fight's identity then expires.
    resumed = other.post(path, good)
    assert resumed.status_code == 200, resumed.text
    ready_turn(other)
    combat_action(other, {'type': 'end_turn'})
    assert Tab(client).post(path, good).status_code == 409


def test_regional_fight_resumes_live_or_rewinds_and_retires_its_save(client, regional):
    store, cid = regional
    path = f'/campaigns/{cid}/resume'
    row = listed(client, cid)
    assert not row['interrupted_combat'] and set(options(row)) == {'live_checkpoint', 'precombat'}
    assert options(row)['live_checkpoint']['owner'] == 'regional'
    tab = Tab(client)
    resumed = tab.post(path, live_body(row))
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()['combat']['deployment_pending'] and resumed.json()['revision'] == row['revision']
    advanced = combat_action(tab, {'type': 'confirm_deployment'})
    assert not advanced['combat']['deployment_pending']

    # Regional actions keep the launch revision, so the checkpoint identity catches this stale choice.
    assert Tab(client).post(path, live_body(row)).status_code == 409
    other = Tab(client)
    rewound = other.post(path, {'recovery': 'precombat', 'revision': row['revision']})
    assert rewound.status_code == 200, rewound.text
    assert rewound.json()['combat'] is None and rewound.json()['revision'] == row['revision']
    assert not store.get_live_checkpoint(cid).row_present and listed(client, cid)['recovery_options'] == []


def test_regional_play_over_http_survives_a_restart_after_every_request(client, regional):
    """Projected views refresh sight; replay must still reproduce the played arena."""
    _, cid = regional
    path = f'/campaigns/{cid}/resume'
    tab = Tab(client)
    assert tab.post(path, live_body(listed(client, cid))).status_code == 200
    kinds = set()
    for _ in range(12):
        combat = current(tab)['combat']
        if combat['deployment_pending']:
            action = {'type': 'confirm_deployment'}
        elif combat['playback']:
            action = {'type': 'settle_move' if combat['playback']['kind'] == 'move' else 'settle_combat'}
        elif combat['pending_decision']:
            action = {'type': 'decide', 'decision_id': combat['pending_decision']['id'],
                      'option_id': combat['pending_decision']['options'][0]['id']}
        elif combat['initiative_ties']:
            action = {'type': 'initiative_order', 'unit_ids': combat['initiative_ties'][0]}
        else:
            action = {'type': 'end_turn'}
        kinds.add(action['type'])
        played = combat_action(tab, action)
        tab = Tab(client)
        resumed = tab.post(path, live_body(listed(client, cid)))
        assert resumed.status_code == 200, (action, resumed.text)
        assert arena(resumed.json()) == arena(played) and resumed.json()['party'] == played['party']
    assert {'confirm_deployment', 'end_turn'} <= kinds


def test_tab_with_a_superseded_regional_arena_can_rejoin(client, regional):
    _, cid = regional
    path = f'/campaigns/{cid}/resume'
    first, second = Tab(client), Tab(client)
    row = listed(client, cid)
    for tab in (first, second):
        assert tab.post(path, live_body(row)).status_code == 200
    assert first.post(path, live_body(row)).status_code == 409  # Unchanged arena: Continue, not Restart.
    ahead = combat_action(second, {'type': 'confirm_deployment'})
    held = current(first)
    obsolete = first.post(f'/campaigns/{cid}/combat', {
        'revision': held['revision'], 'action': {'type': 'confirm_deployment'}})
    assert obsolete.status_code == 409 and 'Resume its latest checkpoint' in obsolete.text
    rejoined = first.post(path, live_body(listed(client, cid)))
    assert rejoined.status_code == 200, rejoined.text
    assert arena(rejoined.json()) == arena(ahead)


def test_failed_regional_replay_reports_player_text_and_keeps_the_fallback(client, regional):
    store, cid = regional
    root = get_store().root
    payload = json.loads(store.get_live_checkpoint(cid).payload)
    payload['digest'] = '0' * 64
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    sql(root, 'UPDATE campaign_live_checkpoints SET payload=?, payload_sha256=?', raw, payload_sha256(raw))
    row = listed(client, cid)
    assert options(row)['live_checkpoint']['available']  # Only replay can find a wrong digest.
    before = dump(root)
    tab = Tab(client)
    refused = tab.post(f'/campaigns/{cid}/resume', live_body(row))
    assert refused.status_code == 409 and refused.json()['detail'] == REPLAY_FAILED
    assert current(tab) is None and dump(root) == before
    assert tab.post(f'/campaigns/{cid}/resume', {'recovery': 'precombat'}).status_code == 200


def test_manual_branch_starts_off_and_leaves_the_source_fight_recoverable(client, fight):
    tab, view = fight
    cid, root = view['id'], get_store().root
    saved = tab.post(f'/campaigns/{cid}/saves', {'name': 'Mid-fight', 'revision': view['revision']})
    assert saved.status_code == 200, saved.text
    source, manuals = listed(client, cid), client.get('/campaign-saves').json()
    durable = CampaignStore(root).get_with_live_state(cid)

    other = Tab(client)
    loaded = other.post(f"/campaign-saves/{saved.json()['id']}/load")
    assert loaded.status_code == 200, loaded.text
    branch = listed(client, loaded.json()['id'])
    assert branch['id'] != cid and branch['live_combat_autosave'] is False
    assert set(options(branch)) == {'precombat'}
    prefer(other, branch['id'], True)
    ready_turn(other)
    combat_action(other, {'type': 'end_turn'})
    assert options(listed(client, branch['id']))['live_checkpoint']['available']
    assert listed(client, cid) == source and CampaignStore(root).get_with_live_state(cid) == durable
    assert client.get('/campaign-saves').json() == manuals
    assert Tab(client).post(f'/campaigns/{cid}/resume', live_body(source)).status_code == 200


@pytest.mark.parametrize('field', ['engine_fingerprint', 'digest'])
def test_manual_saves_still_require_their_exact_engine_and_digest(client, fight, field):
    tab, view = fight
    saved = tab.post(f"/campaigns/{view['id']}/saves", {'name': 'Mid-fight', 'revision': view['revision']}).json()
    path = get_store().root / 'campaign_manual_saves.sqlite3'
    with closing(sqlite3.connect(path)) as connection:
        table = connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone()[0]
        payload = json.loads(connection.execute(f'SELECT payload FROM {table}').fetchone()[0])
        assert field in payload
        payload[field] = '0' * 64
        connection.execute(f'UPDATE {table} SET payload=?', (json.dumps(payload),))
        connection.commit()
    before = dump(get_store().root)
    assert Tab(client).post(f"/campaign-saves/{saved['id']}/load").status_code in (400, 409)
    assert dump(get_store().root) == before
