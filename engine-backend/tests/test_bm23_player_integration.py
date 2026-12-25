"""BM23 exact import registration, migration order and public player disclosure.

Genuine BM15-engine fixture saves have labelled seeded ossuary setup; they prove
upgrade/join compatibility, not earned journeys. Those use normal UI separately.
Existing SRD 5.2 consumers: rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from copy import deepcopy

import pytest

import campaign_packages
from adventure.campaign import pin
from adventure.campaign_store import CampaignStore
from campaign_manual_saves import ManualStore
from campaign_packages import primary_package, presentation_for
from campaign_presentation_l2 import CANDIDATE, level_two_package
from persist import get_store
from test_bm15_player_integration import bm23_registry  # noqa: F401 (fixture)
from test_bm17_upgrade import install, install_manual, stored, MARKER
from test_campaign_api import client, start  # noqa: F401
from test_session_runtime import Tab

JOIN = 'join-district-v1:blackmarsh_undercastle_l2@1'
pytestmark = pytest.mark.usefixtures('bm23_registry')


def test_new_campaign_pins_exact_accepted_import_without_disclosing_lower_rooms(client):
    view = start(Tab(client))
    record = CampaignStore(get_store().root).get(view['id'])
    assert record.packages == [pin(primary_package()), *(pin(p) for p in campaign_packages.registered_districts())]
    assert record.packages[-1] == pin(level_two_package())
    assert CANDIDATE.as_posix().endswith('undercastle-l2-v2/run-01/candidate.yaml')
    assert len(campaign_packages.registered_districts()) == 2
    assert not any(q['id'].startswith('quest.bmu2.') for q in view['view']['quests'])
    assert not any(m['id'] == 'lower_works' for m in view['maps'])
    assert 'bmu2' not in str(view['scene'])


@pytest.mark.parametrize('name', ['study_stranded', 'statue_wedged'])
def test_bm15_autosave_upgrades_then_joins_once_with_prior_state_intact(client, name):
    root = get_store().root
    record_id = install(root, name)
    before = CampaignStore(root).get(record_id)
    response = Tab(client).post(f'/campaigns/{record_id}/resume', {})
    assert response.status_code == 200, response.text
    after = CampaignStore(root).get(record_id)
    assert after.migrations.index(MARKER) < after.migrations.index(JOIN)
    assert after.packages[-1] == pin(level_two_package())
    old, new = before.snapshot.state, after.snapshot.state
    assert new.party == old.party and new.location == old.location
    assert new.elapsed_rounds == old.elapsed_rounds and new.visited_locations == old.visited_locations
    assert after.snapshot.rng == before.snapshot.rng
    for field in ('quests', 'flags', 'traps', 'containers', 'encounters', 'sources'):
        assert all(getattr(new, field)[k] == v for k, v in getattr(old, field).items())
    revision = after.revision
    assert Tab(client).post(f'/campaigns/{record_id}/resume', {}).status_code == 200
    assert CampaignStore(root).get(record_id).revision == revision


def test_interrupted_save_does_not_join_until_after_explicit_recovery(client):
    root = get_store().root
    record_id = install(root, 'pens_interrupted_combat')
    original = stored(root, record_id)
    tab = Tab(client)
    assert tab.post(f'/campaigns/{record_id}/resume', {}).status_code == 409
    assert stored(root, record_id) == original
    assert tab.post(f'/campaigns/{record_id}/resume', {'recover_interrupted': True}).status_code == 200
    recovered = CampaignStore(root).get(record_id)
    assert JOIN not in recovered.migrations and MARKER not in recovered.migrations
    assert tab.post(f'/campaigns/{record_id}/resume', {}).status_code == 200
    assert CampaignStore(root).get(record_id).migrations[-2:] == [MARKER, JOIN]


def test_bm15_manual_save_branches_with_all_three_pins_and_keeps_source(client):
    root = get_store().root
    save_id = install_manual(root, 'statue_wedged')
    original = ManualStore(root).get(save_id)
    view = Tab(client).post(f'/campaign-saves/{save_id}/load', {})
    assert view.status_code == 200, view.text
    record = CampaignStore(root).get(view.json()['id'])
    assert record.id != original.origin.id
    assert record.packages[-1] == pin(level_two_package())
    assert record.migrations[-2:] == [MARKER, JOIN]
    assert ManualStore(root).get(save_id) == original
    assert record.snapshot.state.traps['trap.bmu.statue'].status == 'disarmed'


def test_companion_requires_exact_whole_district_pin_set(tmp_path):
    from test_bm15_player_integration import player_session
    s = player_session(tmp_path)
    assert len(presentation_for(s).maps) == 5
    s.packages = deepcopy(s.packages)
    # A different binding fingerprint must not receive the lower-works companion.
    s.packages[-1].bindings.quest_visibility.clear()
    assert len(presentation_for(s).maps) == 3
