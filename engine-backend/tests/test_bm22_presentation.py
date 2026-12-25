"""BM22 presentation of the accepted BM21 import; seeded wins are art fixtures.

Life Drain marker: Wight, rules/SRD_CC_v5.2.pdf p.338; see NOTICE.
Actual drain resolution and persistence remain covered by BM20/BM21 tests.
"""
import json
from pathlib import Path
import runpy

import pytest

import campaign_packages
from adventure.district_presentation import (build_maps, build_scene,
    imported_description_ids, validate_presentation)
from test_bm15_player_integration import bm23_registry  # noqa: F401 (fixture)

ROOT = Path(__file__).resolve().parents[2]
PREVIEW = runpy.run_path(str(ROOT / 'scripts/preview_undercastle_l2.py'))


@pytest.fixture(scope='module')
def snapshots():
    return {row['id']: row for row in PREVIEW['generate']()['scenes']}


def test_entry_withholds_future_rooms(snapshots):
    assert not any(m['id'] == 'lower_works' for m in snapshots['admitted']['maps'])
    lower = next(m for m in snapshots['descent']['maps'] if m['id'] == 'lower_works')
    assert [n['id'] for n in lower['nodes']] == ['loc.bmu2.descent']
    assert not lower['edges']
    assert lower['art_url'].endswith('/lower_works.png')
    wire = json.dumps(dict(maps=snapshots['descent']['maps'], scene=snapshots['descent']['scene']))
    for secret in ('archive.png', 'ring.png', 'cistern.png', 'castellan.png', 'workroom.png', 'wight_portrait'):
        assert secret not in wire


@pytest.mark.parametrize('key,room', [('dark-hall', 'hall'), ('dark-ring', 'ring')])
def test_darkness_withholds_scene_and_remembered_thumbnail(snapshots, key, room):
    row = snapshots[key]
    assert row['scene']['background_url'] is None
    lower = next(m for m in row['maps'] if m['id'] == 'lower_works')
    node = next(n for n in lower['nodes'] if n['id'] == f'loc.bmu2.{room}')
    assert node['visited'] and node['image_url'] is None
    assert f'/{room}.png' not in json.dumps(dict(maps=row['maps'], scene=row['scene']))


def test_all_seven_rooms_and_chapel_variant(snapshots):
    lower = next(m for m in snapshots['workroom']['maps'] if m['id'] == 'lower_works')
    assert len(lower['nodes']) == 7
    assert all(n['visited'] for n in lower['nodes'])
    # A held torch lights the current room; remembered dark rooms keep their
    # marker but not an interior thumbnail when their own light is absent.
    assert next(n for n in lower['nodes'] if n['current'])['image_url'].endswith('/workroom.png')
    chapel = snapshots['chapel-unsealed']
    assert chapel['scene']['background_url'].endswith('/chapel_unsealed.png')
    node = next(n for m in chapel['maps'] for n in m['nodes'] if n['id'] == 'loc.bmu.chapel')
    assert node['image_url'] == chapel['scene']['background_url']


def test_arrival_is_owned_once_and_after_defeat(snapshots):
    assert snapshots['castellan-arrival']['scene']['arrival_actor'] == 'actor.bmu2.thale'
    assert snapshots['challenge']['scene']['arrival_actor'] is None
    assert snapshots['castellan-cleared']['scene']['arrival_actor'] is None
    assert snapshots['challenge']['scene']['portraits']['actor.bmu2.thale'].endswith('/wight_portrait.png')


def test_chapel_art_follows_admission_but_never_bypasses_darkness():
    s = PREVIEW['session']()
    driver = PREVIEW['driver']
    driver.level_one(s)
    for room in ('loc.bmu.stair', 'loc.bmu.ossuary', 'loc.bmu.chapel'):
        driver.go(s, room)
    driver.light(s)
    assert build_scene(s, PREVIEW['presentation'](s)).background_url.endswith('/undercastle/chapel.png')
    driver.back_to_gate(s)
    driver.promote(s)
    driver.talk(s, 'actor.bmu.ilvaren')
    PREVIEW['pick'](s, 'bmu2.choice.ask_seal')
    PREVIEW['pick'](s, 'bmu2.choice.accept_commission')
    for room in ('loc.bmu.stair', 'loc.bmu.ossuary', 'loc.bmu.chapel'):
        driver.go(s, room)
    assert build_scene(s, PREVIEW['presentation'](s)).background_url.endswith('/chapel_unsealed.png')
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    # The authored chapel is dim and has its own light; snuffing a torch does
    # not darken it. A synthetic dark lighting probe covers variant filtering.
    assert build_scene(s, PREVIEW['presentation'](s)).background_url.endswith('/chapel_unsealed.png')
    s.locations['loc.bmu.chapel'].lighting = 'dark'
    assert build_scene(s, PREVIEW['presentation'](s)).background_url is None


def test_ledger_and_chart_progress_are_independent(snapshots):
    quests = lambda key: {q['id']: q for q in snapshots[key]['view']['quests']}
    before, after = quests('archive'), quests('ledger')
    assert before['quest.bmu2.chart'] == after['quest.bmu2.chart']
    assert after['quest.bmu2.ledger']['status'] == 'active'
    assert len(after['quest.bmu2.chart']['progress']) == 7
    assert not any(p['done'] for p in after['quest.bmu2.ledger']['progress'])


def test_manifest_projection_is_pure_and_matches_bm23_registration(bm23_registry):
    s = PREVIEW['session']()
    manifest = PREVIEW['presentation'](s)
    state, rng, pins = s.state.model_copy(deep=True), s.rng_state(), [p.fingerprint() for p in s.packages]
    build_maps(s, manifest)
    build_scene(s, manifest)
    assert s.state == state and s.rng_state() == rng
    assert [p.fingerprint() for p in s.packages] == pins
    assert [p.fingerprint() for p in campaign_packages.registered_districts()] == pins[1:]


def test_variant_cannot_select_another_rooms_description_or_hide_in_public_art():
    s = PREVIEW['session']()
    p = PREVIEW['presentation'](s)
    catalog = s.catalog.model_copy(update={'assets': list(s.texts.values())})
    chapel = next(a for a in p.assets if a.request == 'art.bmu.chapel')
    chapel.variants[0].description_text_id = 'bmu2.name.lower_site'
    with pytest.raises(ValueError, match='presentation_variant_description'):
        validate_presentation(p, s.program, catalog, require_complete=True,
                              description_variants=imported_description_ids(s))
    chapel.variants[0].description_text_id = 'bmu2.chapel.unsealed'
    chapel.variants[0].url = next(a.url for a in p.assets if a.request == 'asset.bmu2.lower_map')
    with pytest.raises(ValueError, match='presentation_shared_(hidden_asset|room_image)'):
        validate_presentation(p, s.program, catalog, require_complete=True,
                              description_variants=imported_description_ids(s))


def test_equivalent_dismissal_is_collapsed_only_in_player_projection(snapshots):
    # Both frozen imports still offer their actions; only the opted-in companion
    # removes a repeated no-effect dismissal with the same displayed label.
    s = PREVIEW['session']()
    PREVIEW['driver'].level_one(s)
    PREVIEW['driver'].promote(s)
    PREVIEW['driver'].talk(s, 'actor.bmu.ilvaren')
    PREVIEW['pick'](s, 'bmu2.choice.ask_seal')
    assert sum(a.label.text == 'Leave' for a in s.view().actions) == 2
    from adventure.district_presentation import coalesce_dismiss_choices
    view = s.view()
    coalesce_dismiss_choices(s, view, PREVIEW['presentation'](s))
    assert sum(a.label.text == 'Leave' for a in view.actions) == 1
    assert sum(a.label.text == 'Leave' for a in s.view().actions) == 2
    # A same-label dismissal that costs time must remain a distinct choice.
    dismissal = next(a for a in s.view().actions if a.label.text == 'Leave')
    s.actions[dismissal.id].duration_rounds = 1
    view = s.view()
    coalesce_dismiss_choices(s, view, PREVIEW['presentation'](s))
    assert sum(a.label.text == 'Leave' for a in view.actions) == 2


def test_drain_fixture_keeps_reduced_maximum_and_ordinary_heroes_unmarked(snapshots):
    party = snapshots['drained']['campaign']['party']
    drained = next(row['unit'] for row in party if row['unit']['id'] == 'ember')
    before = next(row['unit'] for row in snapshots['workroom']['campaign']['party'] if row['unit']['id'] == 'ember')
    assert drained['hp_max_reduction'] == 7
    assert drained['hp_max'] == before['hp_max'] - 7
    assert all(row['unit']['hp_max_reduction'] == 0 for row in party if row['unit']['id'] != 'ember')
