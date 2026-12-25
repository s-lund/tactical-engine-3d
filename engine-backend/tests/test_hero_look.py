"""A hero's own body, face, hair and colours (HeroLook): stored, handed out, and read by no rule."""
import json

import pytest
from fastapi.testclient import TestClient

import main
from models import CharacterDraft, CharacterRecord
from persist import JsonStore, set_store
from srd.character import finalize_character

LOOK = dict(body='female', face='female', height=-.4, build=.25, sliders={'jaw': .5, 'ear_point': 1}, hair='braid',
            beard=None, hair_colour='#c6a26c', skin='#7d5238', eyes='#4f7a45')
HERO = dict(name='Look', species_id='human', class_id='fighter', background_id='soldier')


@pytest.fixture
def store(tmp_path):
    return JsonStore(tmp_path)


@pytest.fixture
def client(store, monkeypatch):
    set_store(store)
    monkeypatch.setattr(main, 'world_session', None)
    monkeypatch.setattr(main, 'session', main.GameSession())
    monkeypatch.setattr(main, 'active_save_id', None)
    monkeypatch.setattr(main, 'active_scenario_id', None)
    yield TestClient(main.app)
    set_store(None)


def test_a_look_changes_nothing_but_itself():
    plain = finalize_character(CharacterDraft(**HERO), character_id='same')
    made = finalize_character(CharacterDraft(**HERO, look=LOOK), character_id='same')
    assert plain.look is None and made.look == LOOK
    assert 'look' not in plain.model_dump() and 'look' not in plain.model_dump_json()
    assert made.model_dump(exclude={'look'}) == plain.model_dump()


def test_records_without_a_look_are_written_as_before(store):
    record = finalize_character(CharacterDraft(**HERO))
    store.put_character(record)
    path = next(store.characters_dir.glob('*.json'))
    before = path.read_bytes()
    assert b'"look"' not in before
    store.put_character(store.get_character(record.id))
    assert path.read_bytes() == before


def test_a_look_survives_closing_and_opening(store, tmp_path):
    record = finalize_character(CharacterDraft(**HERO, look=LOOK))
    store.put_character(record)
    again = JsonStore(tmp_path).get_character(record.id)
    assert again == record and again.look == LOOK
    assert again.model_copy(deep=True).look == LOOK


def test_a_look_goes_with_its_hero_through_party_and_fight(client):
    """The unit on the map has the id of the hero, so a client finds the look there; the fight itself does not know it."""
    ids = {}
    for name, more in (('Plain', {}), ('Made', {'look': LOOK})):
        answer = client.post('/characters', json={**HERO, 'name': name, **more})
        assert answer.status_code == 200, answer.text
        ids[name] = answer.json()['id']
        assert answer.json().get('look') == more.get('look') and ('look' in answer.json()) == bool(more)
    assert client.post('/characters/preview', json={**HERO, 'look': LOOK}).json()['record']['look'] == LOOK
    listed = {h['id']: h.get('look') for h in client.get('/characters').json()}
    assert listed == {ids['Plain']: None, ids['Made']: LOOK}
    party = client.post('/parties', json={'name': 'Two', 'character_ids': list(ids.values())})
    assert party.status_code == 200, party.text
    members = {m['id']: m.get('look') for m in party.json()['members']}
    assert members == listed
    state = client.post('/game/start', json={'scenario_id': 'sandbox', 'party_ids': list(ids.values())})
    assert state.status_code == 200, state.text
    units = {u['id']: u for u in state.json()['units']}
    assert set(ids.values()) <= set(units) and all('look' not in u for u in units.values())
    assert units[ids['Made']]['kind'] == units[ids['Plain']]['kind']
    assert client.get('/characters').json()[0]['look'] == LOOK


@pytest.mark.parametrize('wrong', [
    {'body': '../male'}, {'body': None}, {'height': 1.5}, {'build': float('nan')}, {'height': 'tall'},
    {'sliders': {'jaw': 3}}, {'sliders': {'Jaw Bone': .1}}, {'sliders': {f's{i}': 0 for i in range(65)}},
    {'hair_colour': 'red'}, {'skin': '#12345'}, {'eyes': '#GGGGGG'}, {'rule': 'advantage'},
])
def test_nonsense_is_refused(wrong):
    with pytest.raises(ValueError):
        CharacterDraft(**HERO, look={**LOOK, **wrong})
    with pytest.raises(ValueError):
        CharacterRecord(**finalize_character(CharacterDraft(**HERO)).model_dump(), look={**LOOK, **wrong})


def test_the_browser_client_is_told_nothing_about_looks():
    schema = json.dumps(main.app.openapi())
    assert 'HeroLook' not in schema and '"look"' not in schema
