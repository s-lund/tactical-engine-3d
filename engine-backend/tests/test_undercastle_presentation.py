"""BM14 composed-package disclosure; art fixtures are not player journeys.

SRD-derived existing runtime mechanics retain repository NOTICE.
"""
import hashlib
import json
from pathlib import Path
import runpy

import pytest

from adventure.district_presentation import build_maps, build_scene, validate_presentation
from campaign_packages import registered_districts

ROOT = Path(__file__).resolve().parents[2]
PREVIEW = runpy.run_path(str(ROOT / 'scripts/preview_undercastle.py'))


@pytest.fixture
def s():
    return PREVIEW['session']()


def manifest(s):
    return PREVIEW['presentation'](s)


def validate(s, p):
    catalog = s.catalog.model_copy(update={'assets': list(s.texts.values())})
    validate_presentation(p, s.program, catalog, require_complete=True)


def projected(s, p):
    return json.dumps(dict(maps=[m.model_dump(mode='json') for m in build_maps(s, p)],
                           scene=build_scene(s, p).model_dump(mode='json')))


def test_town_markers_without_any_undercastle_disclosure(s):
    p = manifest(s)
    before, rng, pins = s.state, s.rng_state(), [p.fingerprint() for p in s.packages]
    maps = build_maps(s, p)
    castle = next(m for m in maps if m.id == 'castle')
    assert {'loc.bmu.gate', 'loc.bmu.dax'} <= {n.id for n in castle.nodes}
    assert all(n.travel_action for n in castle.nodes if n.id in {'loc.bmu.gate', 'loc.bmu.dax'})
    text = projected(s, p)
    for secret in ('stair', 'ossuary', 'gallery', 'study', 'pens', 'chapel', 'ilvaren.png', 'wenna.png'):
        assert secret not in text
    assert s.state == before and s.rng_state() == rng
    assert [p.fingerprint() for p in s.packages] == pins
    # BM15 registers exactly this unchanged run-01 import for players.
    assert registered_districts()[0].fingerprint() == s.packages[1].fingerprint()


def test_failed_entry_adds_no_discovery(s):
    p = manifest(s)
    PREVIEW['go'](s, 'loc.bmu.gate')
    before = projected(s, p)
    with pytest.raises(ValueError):
        PREVIEW['go'](s, 'loc.bmu.stair')
    assert projected(s, p) == before


def test_entrance_only_then_dark_room_then_owned_light(s):
    p = manifest(s)
    PREVIEW['admit'](s)
    PREVIEW['go'](s, 'loc.bmu.stair')
    m = next(m for m in build_maps(s, p) if m.id == 'undercastle')
    assert [n.id for n in m.nodes] == ['loc.bmu.stair'] and not m.edges
    assert m.art_url.endswith('/undercastle.png')
    assert 'ossuary.png' not in projected(s, p)
    PREVIEW['go'](s, 'loc.bmu.ossuary')
    assert build_scene(s, p).background_url is None
    assert 'ossuary.png' not in projected(s, p)
    PREVIEW['light'](s)
    before, rng = s.state, s.rng_state()
    assert build_scene(s, p).background_url.endswith('/ossuary.png')
    m = next(m for m in build_maps(s, p) if m.id == 'undercastle')
    assert len(m.edges) == 1 and len(m.nodes) == 2
    assert not next(n for n in m.nodes if n.current).cleared
    assert s.state == before and s.rng_state() == rng
    PREVIEW['light'](s, 'snuff')
    assert 'ossuary.png' not in projected(s, p)
    assert 'gallery' not in projected(s, p)


def test_visited_dark_rooms_withhold_art_when_party_leaves(s):
    p = manifest(s)
    PREVIEW['admit'](s)
    PREVIEW['go'](s, 'loc.bmu.stair')
    PREVIEW['go'](s, 'loc.bmu.ossuary')
    PREVIEW['light'](s)
    PREVIEW['go'](s, 'loc.bmu.stair')
    node = next(n for m in build_maps(s, p) for n in m.nodes if n.id == 'loc.bmu.ossuary')
    assert node.visited and node.image_url is None and node.art_source == 'unknown'


def test_combined_preview_scenes_and_living_portraits():
    scenes = {v['id']: v for v in PREVIEW['generate']()['scenes']}
    assert len(scenes) == 16
    assert scenes['dax']['scene']['portrait_names'] == {'actor.bmu.wenna': 'Wenna Dax'}
    assert scenes['refused']['scene']['portrait_names'] == {'actor.bmu.ilvaren': 'Warden Ilvaren Sael'}
    assert scenes['chapel']['scene']['portraits']['actor.bmu.sefton'].endswith('/blackmarsh/undercastle/sefton.png')
    assert scenes['departed']['scene']['portraits'] == {}
    assert scenes['darkstudy']['scene']['background_url'] is None
    text = json.dumps(scenes['darkstudy']['maps'])
    assert '/study.png' not in text and '/gallery.png' not in text
    for key in ('stair', 'ossuary', 'gallery', 'study', 'pens', 'chapel'):
        assert scenes[key]['scene']['background_url'].endswith(f'/{key}.png')


@pytest.mark.parametrize('damage,code', [
    (lambda p: setattr(p.supplemental_assets[0], 'id', 'asset.bm.region_map'), 'request_override'),
    (lambda p: setattr(p.supplemental_assets[0], 'subjects', ['loc.missing']), 'subject_reference'),
    (lambda p: setattr(p.supplemental_assets[2], 'visibility', 'exterior'), 'background_visibility'),
    (lambda p: setattr(p.maps[-1], 'entrance', None), 'public_background'),
    (lambda p: setattr(p.maps[-1], 'entrance', 'loc.bmu.gate'), 'entrance_reference'),
    (lambda p: setattr(p.maps[-1], 'background', 'art.bmu.study'), 'entrance_background'),
    (lambda p: setattr(p.maps[-1].nodes[1], 'image', 'art.bmu.study'), 'image_subject'),
    (lambda p: setattr(p.maps[-1].edges[0], 'route', 'route.bmu.harbor_dax'), 'edge_endpoints'),
    (lambda p: p.assets.pop(), 'missing_assets'),
])
def test_invalid_companion_rejected(s, damage, code):
    p = manifest(s)
    damage(p)
    with pytest.raises(ValueError, match=code):
        validate(s, p)


def test_no_shared_concealed_room_or_public_image(s):
    p = manifest(s)
    rows = {b.request: b for b in p.assets}
    rows['art.bmu.study'].url = rows['art.bmu.gallery'].url
    with pytest.raises(ValueError, match='shared_room_image'):
        validate(s, p)
    p = manifest(s)
    rows = {b.request: b for b in p.assets}
    rows['art.bmu.study'].url = rows['asset.bmu.undercastle_map'].url
    with pytest.raises(ValueError, match='shared_room_image|shared_hidden_asset'):
        validate(s, p)


def test_committed_bindings_and_reused_combatants(s):
    p = manifest(s)
    index = json.loads((ROOT / 'assets_index.json').read_text())
    public = ROOT / 'map-visualizer/public/assets'
    assert index == json.loads((public / 'assets_index.json').read_text())
    assert len(p.assets) == 31
    for b in p.assets:
        key = b.url.removeprefix('/assets/')
        assert key in index
        assert hashlib.sha256((ROOT / 'assets' / key).read_bytes()).digest() == hashlib.sha256((public / key).read_bytes()).digest()
    creatures = {c.creature.srd_ref for e in s.packages[1].ir.encounters for c in e.combatants}
    assert creatures == {'Skeleton', 'Zombie', 'Ghoul', 'Cultist', 'Cultist Fanatic'}
    kinds = {'skeleton', 'zombie', 'ghoul', 'cultist', 'cultist_fanatic'}
    for kind in kinds:
        bindings = [b for v in index.values() for b in v.get('frontend_bindings', []) if b['id'] == kind]
        assert any(b['group'] == 'IDLE' for b in bindings), kind
        assert {'attack', 'defend', 'hit'} <= {b.get('pose') for b in bindings if b['group'] == 'POSES'}, kind
        assert any(b['group'] == 'PORTRAITS' for b in bindings), kind
