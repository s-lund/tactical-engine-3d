"""BM07 filtered map projections; illustrations and UI inspection are separate.

The map geometry below is synthetic test data, not reviewed source geography.
Existing SRD services retain repository NOTICE.
"""
import json
import hashlib
import random
import runpy

import pytest
from pydantic import ValidationError

from adventure.district import IntentError
from adventure.district_presentation import (AssetBinding, Presentation, build_maps, build_scene,
                                             load_presentation, validate_presentation)
from test_campaign import campaign, resume
from test_district import opening, accept, execute, travel, ROOT


def manifest(session):
    ir = session.ir
    requests = [row for row in ir.assets if row.role in {'region_map', 'town_map', 'site_map'}]
    assets = [{'request': row.id, 'url': '/assets/test/' + row.id.replace('.', '-') + '.png'}
              for row in requests]
    maps = []
    for site in ir.sites:
        locations = [row for row in ir.locations if row.site == site.id]
        nodes = []
        for i, location in enumerate(locations):
            image = next((row.id for row in requests if location.id in row.subjects
                          and row.visibility == ('revealed_interior' if location.map_layer == 'interior'
                                                 else 'exterior')
                          and (location.map_layer != 'interior' or
                               set(row.subjects) & {loc.id for loc in ir.locations} == {location.id})), None)
            nodes.append({'location': location.id, 'x': 15 + i * 15, 'y': 30 + i * 10, 'image': image})
        ids = {row.id for row in locations}
        maps.append({'id': site.id, 'site': site.id, 'title_text_id': site.name.text_id,
                     'background': site.map_asset, 'nodes': nodes,
                     'edges': [{'route': r.id, 'via': [[88, 89]]} for r in ir.routes
                               if {r.start, r.end} <= ids]})
    region = next(row for row in requests if row.role == 'region_map')
    charter = next(row for row in ir.routes if row.kind == 'charter')
    maps.insert(0, {'id': 'region', 'title_text_id': ir.title.text_id, 'background': region.id,
                   'nodes': [{'location': charter.start, 'x': 20, 'y': 30},
                             {'location': charter.end, 'x': 70, 'y': 60}],
                   'edges': [{'route': charter.id}]})
    return Presentation(package_id=ir.id, assets=assets, maps=maps)


def payload(session, data):
    return json.dumps([row.model_dump(mode='json') for row in build_maps(session, data)])


def nodes(session, data):
    return {n.id: n for row in build_maps(session, data) for n in row.nodes}


def complete_manifest(session):
    data = manifest(session)
    included = {row.request for row in data.assets}
    data.assets.extend(AssetBinding(request=row.id, url='/assets/test/' + row.id.replace('.', '-') + '.png')
                       for row in session.ir.assets if row.id not in included)
    return data


@pytest.mark.parametrize('run', range(1, 6))
def test_fresh_all_five_no_hidden_ids_geometry_or_interior_art(run):
    session = opening(run)
    data = manifest(session)
    before, rng = session.state, session.rng_state()
    text = payload(session, data)
    assert set(nodes(session, data)) == {'loc.bm.harbor', 'loc.bm.temple', 'loc.bm.inn', 'loc.bm.landing'}
    for secret in ('loc.bm.tower', 'loc.bm.beacon', 'loc.bm.lower', 'loc.bm.store', 'tower_map', 'beacon_map', 'lower_map', 'store_map'):
        assert secret not in text
    lighthouse = next(row for row in build_maps(session, data) if row.site == 'site.bm.lighthouse')
    assert not lighthouse.edges and (lighthouse.cols, lighthouse.rows) == (1, 1)
    assert all(not row.reveals for row in build_maps(session, data))
    assert session.state == before and session.rng_state() == rng


def test_history_then_entering_reveals_only_entered_room():
    session = opening()
    data = manifest(session)
    travel(session, 'temple')
    execute(session, 'history')
    assert 'loc.bm.lower' not in payload(session, data)
    execute(session, 'accept')
    travel(session, 'harbor')
    travel(session, 'landing')
    execute(session, 'agree')
    travel(session, 'tower')
    shown = nodes(session, data)
    assert shown['loc.bm.tower'].image_url.endswith('tower_map.png')
    assert shown['loc.bm.tower'].mapped and shown['loc.bm.tower'].visited
    assert {'loc.bm.beacon', 'loc.bm.lower', 'loc.bm.store'}.isdisjoint(shown)
    assert len(next(row for row in build_maps(session, data) if row.site == 'site.bm.lighthouse').edges) == 1


def test_direct_eligible_routes_only_and_failed_travel_no_discovery():
    session = opening()
    data = manifest(session)
    shown = nodes(session, data)
    assert shown['loc.bm.temple'].travel_action and shown['loc.bm.inn'].travel_action
    assert not shown['loc.bm.landing'].travel_action
    before, rng, map_before = session.state, session.rng_state(), payload(session, data)
    with pytest.raises(IntentError):
        travel(session, 'landing')
    assert session.state == before and session.rng_state() == rng and payload(session, data) == map_before
    travel(session, 'temple')
    assert not nodes(session, data)['loc.bm.inn'].travel_action  # No inferred multi-hop travel.
    with pytest.raises(IntentError):
        session.travel(next(r.id for r in session.ir.routes if r.kind == 'charter'), expected_revision=0)
    assert 'loc.bm.lower' not in payload(session, data)


def test_dark_store_visit_does_not_publish_room_image_or_discover_loot():
    session = opening()
    data = complete_manifest(session)
    accept(session)
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'lower')
    assert 'loc.bm.store' not in payload(session, data)
    execute(session, 'clear')
    travel(session, 'store')
    before, rng = session.state, session.rng_state()
    node = nodes(session, data)['loc.bm.store']
    assert node.visited and node.mapped and node.art_source == 'unknown' and node.image_url is None
    assert 'store_map.png' not in payload(session, data)
    assert build_scene(session, data).background_url is None
    assert session.state == before and session.rng_state() == rng
    assert all(not row.attempted for row in session.state.caches.values())
    assert all(row.status == 'hidden' for row in session.state.sources.values())
    from srd.carried_light import PACK_LIGHTS
    hero = 'hero-0'
    pack = next(i.id for i in session.state.party.records[hero].carried if i.id in PACK_LIGHTS)
    session.light('unpack', hero, pack, expected_revision=session.state.revision)
    session.equip(hero, 'main_hand', 'torch', expected_revision=session.state.revision)
    session.light('ignite', hero, 'torch', expected_revision=session.state.revision)
    assert nodes(session, data)['loc.bm.store'].image_url.endswith('store_map.png')
    assert build_scene(session, data).background_url.endswith('store_background.png')
    assert all(not row.attempted for row in session.state.caches.values())
    assert all(row.status == 'hidden' for row in session.state.sources.values())
    session.light('snuff', hero, 'torch', expected_revision=session.state.revision)
    assert nodes(session, data)['loc.bm.store'].image_url is None
    assert build_scene(session, data).background_url is None


def test_scene_only_current_background_and_present_dialogue_portraits():
    session = opening()
    data = complete_manifest(session)
    before, rng = session.state, session.rng_state()
    scene = build_scene(session, data)
    assert scene.background_url.endswith('harbor_background.png')
    assert not scene.portraits
    assert session.state == before and session.rng_state() == rng
    travel(session, 'temple')
    session.talk('actor.bm.mara', expected_revision=session.state.revision)
    scene = build_scene(session, data)
    assert scene.background_url.endswith('temple_background.png')
    assert set(scene.portraits) == {'actor.bm.mara'}
    assert scene.portrait_names == {'actor.bm.mara': session.texts[session.actors['actor.bm.mara'].name.text_id].text}
    assert scene.portraits['actor.bm.mara'].endswith('mara_portrait.png')
    assert 'oren' not in scene.model_dump_json() and 'store' not in scene.model_dump_json()
    # Synthetic authored-light variation: audible dialogue alone grants no image.
    session.locations['loc.bm.temple'].lighting = 'dark'
    scene = build_scene(session, data)
    assert scene.background_url is None and not scene.portraits and not scene.portrait_names


def test_optional_complete_binding_gate_and_map_dimensions():
    session = opening()
    with pytest.raises(ValueError, match='presentation_missing_assets'):
        validate_presentation(manifest(session), session.ir, session.catalog, require_complete=True)
    data = complete_manifest(session)
    validate_presentation(data, session.ir, session.catalog, require_complete=True)
    data.maps[0].aspect_ratio, data.maps[0].marker_size = 1.294, 2.5
    result = build_maps(session, data)[0]
    assert result.aspect_ratio == 1.294 and result.marker_size == 2.5
    raw = data.model_dump(mode='json')
    raw['maps'][0]['marker_size'] = 1
    with pytest.raises(ValidationError):
        Presentation.model_validate(raw)


def test_pending_optional_decision_removes_travel_and_cancel_restores_it():
    session = opening()
    data = manifest(session)
    accept(session)
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'lower')
    # Synthetic L2 resource fixture to exercise the existing optional decision.
    session._work.state.party.units['hero-0'].class_level = 2
    session._work.rng = random.Random(1)
    before, rng, map_before = session.state, session.rng_state(), payload(session, data)
    result = execute(session, 'investigate', hero='hero-0')
    assert result.pending_check is not None
    assert all(not n.travel_action for n in nodes(session, data).values())
    assert session.state == before and session.rng_state() == rng
    session.cancel(expected_revision=session.state.revision)
    assert payload(session, data) == map_before
    assert session.state == before and session.rng_state() == rng


def test_discovery_and_maps_survive_disk_restart_without_new_save_fields(tmp_path):
    session = campaign(tmp_path)
    data = manifest(session)
    accept(session)
    execute(session, 'agree')
    travel(session, 'tower')
    travel(session, 'beacon')
    travel(session, 'tower')
    travel(session, 'landing')
    travel(session, 'harbor')
    before = payload(session, data)
    restored = resume(session, tmp_path)
    assert payload(restored, data) == before
    assert restored.saved_record() == session.saved_record()
    assert 'beacon_map.png' in before and 'lower_map.png' not in before


def test_combat_and_recovery_never_grant_map_travel(tmp_path):
    session = campaign(tmp_path)
    data = manifest(session)
    accept(session)
    before = payload(session, data)
    execute(session, 'attack', confirmed=True)
    assert all(not n.travel_action for n in nodes(session, data).values())
    restored = resume(session, tmp_path, recover_interrupted=True)
    assert payload(restored, data) == before


@pytest.mark.parametrize('damage,code', [
    (lambda d: d.update(package_id='other'), 'presentation_package'),
    (lambda d: d['assets'].append(d['assets'][0]), 'presentation_duplicate_asset'),
    (lambda d: d['assets'][0].update(request='missing'), 'presentation_asset_reference'),
    (lambda d: d['maps'].append(d['maps'][0]), 'presentation_duplicate_map'),
    (lambda d: d['maps'][0].update(title_text_id='bm.choice.accept'), 'presentation_title_reference'),
    (lambda d: d['maps'][0].update(background='asset.bm.tower_map'), 'presentation_public_background'),
    (lambda d: d['maps'][0]['nodes'][0].update(location='missing'), 'presentation_location_reference'),
    (lambda d: d['maps'][0]['nodes'].append(d['maps'][0]['nodes'][0]), 'presentation_duplicate_node'),
    (lambda d: d['maps'][0]['nodes'][1].update(x=20, y=30), 'presentation_duplicate_anchor'),
    (lambda d: d['maps'][0]['nodes'][0].update(image='asset.bm.tower_map'), 'presentation_image_subject'),
    (lambda d: d['maps'][0]['edges'][0].update(route='missing'), 'presentation_route_reference'),
    (lambda d: d['maps'][0]['edges'].append(d['maps'][0]['edges'][0]), 'presentation_duplicate_edge'),
])
def test_invalid_manifest_fails_closed(damage, code):
    session = opening()
    data = manifest(session).model_dump(mode='json')
    damage(data)
    with pytest.raises(ValueError, match=code):
        validate_presentation(Presentation.model_validate(data), session.ir, session.catalog)


@pytest.mark.parametrize('url', ['https://host/x.png', '/assets/../secret.png', '/assets/test.png?hidden=1', '/assets/a\\b.png'])
def test_asset_urls_reject_external_traversal_and_query(url):
    data = manifest(opening()).model_dump(mode='json')
    data['assets'][0]['url'] = url
    with pytest.raises(ValidationError, match='presentation_asset_url'):
        Presentation.model_validate(data)


def test_hidden_image_cannot_also_be_loaded_as_public_background():
    session = opening()
    data = manifest(session)
    data.assets[-1].url = data.assets[0].url
    with pytest.raises(ValueError, match='presentation_shared_hidden_asset'):
        validate_presentation(data, session.ir, session.catalog)


def test_shared_interior_sheet_rejected_until_individual_room_assets_exist():
    session = opening()
    data = manifest(session)
    request = next(row for row in session.ir.assets if row.id == 'asset.bm.tower_map')
    request.subjects.append('loc.bm.lower')  # Synthetic admission probe; frozen source untouched.
    with pytest.raises(ValueError, match='presentation_shared_room_image'):
        validate_presentation(data, session.ir, session.catalog)


def test_different_room_requests_cannot_bind_the_same_image_file():
    session = opening()
    data = manifest(session)
    tower = next(row for row in data.assets if row.request == 'asset.bm.tower_map')
    beacon = next(row for row in data.assets if row.request == 'asset.bm.beacon_map')
    beacon.url = tower.url
    with pytest.raises(ValueError, match='presentation_shared_room_image'):
        validate_presentation(data, session.ir, session.catalog)


def test_manifest_roundtrip_and_percent_bounds(tmp_path):
    session = opening()
    data = manifest(session)
    path = tmp_path / 'presentation.json'
    path.write_text(data.model_dump_json(), encoding='utf-8')
    assert load_presentation(path, session.ir, session.catalog) == data
    raw = data.model_dump(mode='json')
    raw['maps'][0]['edges'][0]['via'] = [[101, 20]]
    with pytest.raises(ValidationError):
        Presentation.model_validate(raw)


def test_preview_generator_uses_real_intents_and_keeps_dark_snapshot_dark(tmp_path):
    manifest_path = tmp_path / 'presentation.json'
    manifest_path.write_text(complete_manifest(opening()).model_dump_json(), encoding='utf-8')
    generate = runpy.run_path(str(ROOT / 'scripts/preview_blackmarsh.py'))['generate']
    evidence = generate(manifest_path)
    scenes = {row['id']: row for row in evidence['scenes']}
    assert len(scenes) == 10 and not scenes['fresh']['intents']
    assert scenes['darkstore']['view']['location'] == 'loc.bm.store'
    assert scenes['darkstore']['scene']['background_url'] is None
    assert scenes['litstore']['scene']['background_url'].endswith('store_background.png')
    assert scenes['litstore']['view']['revision'] > scenes['darkstore']['view']['revision']
    assert any(row['kind'] == 'light' for row in scenes['litstore']['intents'])


def test_committed_blackmarsh_presentation_covers_every_request_and_route():
    session = opening()
    path = ROOT / 'engine-backend/adventure/fixtures/blackmarsh_opening.presentation.json'
    data = load_presentation(path, session.ir, session.catalog, require_complete=True)
    assert len(data.assets) == 19
    assert {edge.route for row in data.maps for edge in row.edges} == set(session.routes)
    assert {node.location for row in data.maps for node in row.nodes} == set(session.locations)
    assert {row.id for row in data.maps} == {'region', 'castle', 'lighthouse'}
    # Retained source-reviewed portrait town geometry is presentation only.
    assert next(row for row in data.maps if row.id == 'castle').aspect_ratio == 0.647
    initial = payload(session, data)
    assert '/assets/blackmarsh/region.png' in initial
    assert '/assets/blackmarsh/tower.png' not in initial
    assert '/assets/blackmarsh/store.png' not in initial
    assert build_scene(session, data).background_url == '/assets/blackmarsh/harbor.png'


def test_authored_levels_hide_until_visit_and_exterior_crops_use_their_anchors():
    session = opening()
    path = ROOT / 'engine-backend/adventure/fixtures/blackmarsh_opening.presentation.json'
    data = load_presentation(path, session.ir, session.catalog)
    for row in build_maps(session, data):
        assert all((n.art_x, n.art_y) == (n.x, n.y) for n in row.nodes)
    assert 'Upper floor' not in payload(session, data)
    assert 'Lower floor' not in payload(session, data)
    accept(session)
    execute(session, 'agree')
    travel(session, 'tower')
    assert 'Upper floor' not in payload(session, data)
    assert 'Lower floor' not in payload(session, data)
    travel(session, 'beacon')
    assert nodes(session, data)['loc.bm.beacon'].level == 'Upper floor'
    assert 'Lower floor' not in payload(session, data)
    travel(session, 'tower')
    travel(session, 'lower')
    assert nodes(session, data)['loc.bm.lower'].level == 'Lower floor'
    assert 'loc.bm.store' not in nodes(session, data)


def test_committed_asset_bindings_are_indexed_and_mirrored():
    session = opening()
    data = load_presentation(ROOT / 'engine-backend/adventure/fixtures/blackmarsh_opening.presentation.json',
                             session.ir, session.catalog, require_complete=True)
    source_index = json.loads((ROOT / 'assets_index.json').read_text(encoding='utf-8'))
    public_root = ROOT / 'map-visualizer/public/assets'
    public_index = json.loads((public_root / 'assets_index.json').read_text(encoding='utf-8'))
    requests = {row.id: row for row in session.ir.assets}
    paths = set()
    for binding in data.assets:
        key = binding.url.removeprefix('/assets/')
        assert key in source_index and key in public_index, binding.request
        assert source_index[key] == public_index[key], binding.request
        if requests[binding.request].role == 'portrait':
            assert source_index[key]['role'] == 'portrait', binding.request
        paths.add(key)
    assert len(paths) == 14  # Dedicated tavin.png and bera.png portraits; intentional map/background and bandit reuse.
    for key in paths:
        source = (ROOT / 'assets' / key).read_bytes()
        public = (public_root / key).read_bytes()
        assert hashlib.sha256(source).digest() == hashlib.sha256(public).digest(), key
