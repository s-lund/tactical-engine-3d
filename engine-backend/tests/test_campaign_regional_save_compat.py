"""Multi-shape regional manual-save checksum compatibility and live-checkpoint binding checks.

Verifies all three regional snapshot shapes for quiet named saves:
- v1 (before 1a178fd): without ostrobard and without dragon_mountain
- v2 (since 1a178fd): with ostrobard, without dragon_mountain
- v3 (current): with both ostrobard and dragon_mountain

Also proves that older shapes are accepted ONLY when every omitted arc is strictly empty
(arc snapshot is None AND its message queue is empty), that newly written saves keep the
full v3 checksum without stripping empty fields, and that LiveCombatCheckpoint stays
strictly build-bound while decoding older origin_region shapes cleanly.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from uuid import uuid4

from adventure.campaign_live_storage import LiveCheckpointIndex
from adventure.campaign_store import CampaignStore
import campaign_live_checkpoint as live
from campaign_manual_saves import (
    ManualStore,
    _exploration_origin_digest,
    engine_fingerprint,
)
from persist import get_store
from test_campaign_api import client, intent, start  # noqa: F401
from test_campaign_manual_saves import load, save
from test_session_runtime import Tab


def _rewrite_saved_payload(store: ManualStore, save_id: str, payload: dict) -> None:
    with sqlite3.connect(store.path) as db:
        db.execute('UPDATE saves SET payload=? WHERE id=?', (json.dumps(payload), save_id))


def test_regional_manual_saves_accept_all_three_checksum_shapes_and_guard_non_empty_arcs(client):
    """Quiet regional saves load across v1 (pre-1a178fd), v2 (1a178fd), and v3 (current) shapes,
    but older shapes are accepted ONLY when every omitted arc is strictly empty (null + no messages)."""
    tab = Tab(client)
    start(tab)
    # Enter Borders (Slice 1) so regional_snapshot is populated while ostrobard & dragon_mountain stay empty.
    view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_borders',
        'params': {'slice': 'slice1'},
    })
    assert view['regional_arcs']['active_arc'] == 'borders'

    saved_v3 = save(tab, 'Borders v3 current')
    store = ManualStore(get_store().root)
    record_v3 = store.get(saved_v3['id'])
    assert record_v3.regional_snapshot is not None
    region = record_v3.regional_snapshot
    assert region.ostrobard is None and not region.messages.ostrobard
    assert region.dragon_mountain is None and not region.messages.dragon_mountain

    # Fresh saves MUST keep the full v8 checksum (empty fields are not dropped from new checksums).
    d_v8 = _exploration_origin_digest(record_v3.origin, record_v3.version, regional=region, region_shape='v8')
    d_v7 = _exploration_origin_digest(record_v3.origin, record_v3.version, regional=region, region_shape='v7')
    d_v6 = _exploration_origin_digest(record_v3.origin, record_v3.version, regional=region, region_shape='v6')
    d_v5 = _exploration_origin_digest(record_v3.origin, record_v3.version, regional=region, region_shape='v5')
    d_v4 = _exploration_origin_digest(record_v3.origin, record_v3.version, regional=region, region_shape='v4')
    d_v3 = _exploration_origin_digest(record_v3.origin, record_v3.version, regional=region, region_shape='v3')
    d_v2 = _exploration_origin_digest(record_v3.origin, record_v3.version, regional=region, region_shape='v2')
    d_v1 = _exploration_origin_digest(record_v3.origin, record_v3.version, regional=region, region_shape='v1')
    assert len({d_v8, d_v7, d_v6, d_v5, d_v4, d_v3, d_v2, d_v1}) == 8
    assert record_v3.digest == d_v8

    # Shape 8 (current: with all 12 arcs through castle_intrigue) loads cleanly.
    loaded_v3 = load(tab, saved_v3)
    assert loaded_v3['regional_arcs']['active_arc'] == 'borders'

    # Shape 7 (without castle_intrigue) loads cleanly when castle_intrigue is empty.
    saved_v7_hist = save(tab, 'Borders v7 pre-castle-intrigue')
    rec_v7_hist = store.get(saved_v7_hist['id'])
    raw_v7_hist = rec_v7_hist.model_dump(mode='json')
    raw_v7_hist['regional_snapshot'].pop('castle_intrigue')
    raw_v7_hist['regional_snapshot']['messages'].pop('castle_intrigue')
    raw_v7_hist['digest'] = _exploration_origin_digest(
        rec_v7_hist.origin, rec_v7_hist.version, regional=rec_v7_hist.regional_snapshot, region_shape='v7',
    )
    _rewrite_saved_payload(store, saved_v7_hist['id'], raw_v7_hist)
    loaded_v7_hist = load(tab, saved_v7_hist)
    assert loaded_v7_hist['regional_arcs']['active_arc'] == 'borders'

    # Shape 6 (without northeast_wilds or castle_intrigue) loads cleanly when empty.
    saved_v6_hist = save(tab, 'Borders v6 pre-northeast-wilds')
    rec_v6_hist = store.get(saved_v6_hist['id'])
    raw_v6_hist = rec_v6_hist.model_dump(mode='json')
    for k in ('northeast_wilds', 'castle_intrigue'):
        raw_v6_hist['regional_snapshot'].pop(k)
        raw_v6_hist['regional_snapshot']['messages'].pop(k)
    raw_v6_hist['digest'] = _exploration_origin_digest(
        rec_v6_hist.origin, rec_v6_hist.version, regional=rec_v6_hist.regional_snapshot, region_shape='v6',
    )
    _rewrite_saved_payload(store, saved_v6_hist['id'], raw_v6_hist)
    loaded_v6_hist = load(tab, saved_v6_hist)
    assert loaded_v6_hist['regional_arcs']['active_arc'] == 'borders'

    # Shape 5 (without greywoods_shire or later arcs) loads cleanly when empty.
    saved_v5_hist = save(tab, 'Borders v5 pre-greywoods-shire')
    rec_v5_hist = store.get(saved_v5_hist['id'])
    raw_v5_hist = rec_v5_hist.model_dump(mode='json')
    for k in ('greywoods_shire', 'northeast_wilds', 'castle_intrigue'):
        raw_v5_hist['regional_snapshot'].pop(k)
        raw_v5_hist['regional_snapshot']['messages'].pop(k)
    raw_v5_hist['digest'] = _exploration_origin_digest(
        rec_v5_hist.origin, rec_v5_hist.version, regional=rec_v5_hist.regional_snapshot, region_shape='v5',
    )
    _rewrite_saved_payload(store, saved_v5_hist['id'], raw_v5_hist)
    loaded_v5_hist = load(tab, saved_v5_hist)
    assert loaded_v5_hist['regional_arcs']['active_arc'] == 'borders'

    # Shape 4 (without southern_frontier or later arcs) loads cleanly when empty.
    saved_v4_hist = save(tab, 'Borders v4 pre-southern-frontier')
    rec_v4_hist = store.get(saved_v4_hist['id'])
    raw_v4_hist = rec_v4_hist.model_dump(mode='json')
    for k in ('southern_frontier', 'greywoods_shire', 'northeast_wilds', 'castle_intrigue'):
        raw_v4_hist['regional_snapshot'].pop(k)
        raw_v4_hist['regional_snapshot']['messages'].pop(k)
    raw_v4_hist['digest'] = _exploration_origin_digest(
        rec_v4_hist.origin, rec_v4_hist.version, regional=rec_v4_hist.regional_snapshot, region_shape='v4',
    )
    _rewrite_saved_payload(store, saved_v4_hist['id'], raw_v4_hist)
    loaded_v4_hist = load(tab, saved_v4_hist)
    assert loaded_v4_hist['regional_arcs']['active_arc'] == 'borders'

    # Shape 3 (without western_wilds or later arcs) loads cleanly when empty.
    saved_v3_hist = save(tab, 'Borders v3 pre-western-wilds')
    rec_v3_hist = store.get(saved_v3_hist['id'])
    raw_v3_hist = rec_v3_hist.model_dump(mode='json')
    for k in ('western_wilds', 'southern_frontier', 'greywoods_shire', 'northeast_wilds', 'castle_intrigue'):
        raw_v3_hist['regional_snapshot'].pop(k)
        raw_v3_hist['regional_snapshot']['messages'].pop(k)
    raw_v3_hist['digest'] = _exploration_origin_digest(
        rec_v3_hist.origin, rec_v3_hist.version, regional=rec_v3_hist.regional_snapshot, region_shape='v3',
    )
    _rewrite_saved_payload(store, saved_v3_hist['id'], raw_v3_hist)
    loaded_v3_hist = load(tab, saved_v3_hist)
    assert loaded_v3_hist['regional_arcs']['active_arc'] == 'borders'

    # Shape 2 (since 1a178fd: with ostrobard, without later arcs) loads cleanly when empty.
    saved_v2 = save(tab, 'Borders v2 ostrobard-era')
    rec_v2 = store.get(saved_v2['id'])
    raw_v2 = rec_v2.model_dump(mode='json')
    for k in ('dragon_mountain', 'western_wilds', 'southern_frontier', 'greywoods_shire', 'northeast_wilds', 'castle_intrigue'):
        raw_v2['regional_snapshot'].pop(k)
        raw_v2['regional_snapshot']['messages'].pop(k)
    raw_v2['digest'] = _exploration_origin_digest(
        rec_v2.origin, rec_v2.version, regional=rec_v2.regional_snapshot, region_shape='v2',
    )
    _rewrite_saved_payload(store, saved_v2['id'], raw_v2)
    loaded_v2 = load(tab, saved_v2)
    assert loaded_v2['regional_arcs']['active_arc'] == 'borders'

    # Shape 1 (before 1a178fd: without ostrobard or later arcs) loads cleanly when empty.
    saved_v1 = save(tab, 'Borders v1 pre-ostrobard')
    rec_v1 = store.get(saved_v1['id'])
    raw_v1 = rec_v1.model_dump(mode='json')
    for k in ('ostrobard', 'dragon_mountain', 'western_wilds', 'southern_frontier', 'greywoods_shire', 'northeast_wilds', 'castle_intrigue'):
        raw_v1['regional_snapshot'].pop(k)
        raw_v1['regional_snapshot']['messages'].pop(k)
    raw_v1['digest'] = _exploration_origin_digest(
        rec_v1.origin, rec_v1.version, regional=rec_v1.regional_snapshot, region_shape='v1',
    )
    _rewrite_saved_payload(store, saved_v1['id'], raw_v1)
    loaded_v1 = load(tab, saved_v1)
    assert loaded_v1['regional_arcs']['active_arc'] == 'borders'

    # Guard: if ostrobard messages are non-empty (even with ostrobard=None), v1 shape MUST be refused!
    saved_ost_msg = save(tab, 'Borders with ostrobard msg')
    rec_ost_msg = store.get(saved_ost_msg['id'])
    raw_ost_msg = rec_ost_msg.model_dump(mode='json')
    v1_digest_before_msg = _exploration_origin_digest(
        rec_ost_msg.origin, rec_ost_msg.version, regional=rec_ost_msg.regional_snapshot, region_shape='v1',
    )
    raw_ost_msg['regional_snapshot']['messages']['ostrobard'] = ['tampered note']
    raw_ost_msg['digest'] = v1_digest_before_msg
    _rewrite_saved_payload(store, saved_ost_msg['id'], raw_ost_msg)
    assert tab.post(f"/campaign-saves/{saved_ost_msg['id']}/load", {}).status_code == 400

    # Guard: if dragon_mountain messages are non-empty (even with dragon_mountain=None), v2 shape MUST be refused!
    saved_dm_msg = save(tab, 'Borders with dm msg')
    rec_dm_msg = store.get(saved_dm_msg['id'])
    raw_dm_msg = rec_dm_msg.model_dump(mode='json')
    v2_digest_before_msg = _exploration_origin_digest(
        rec_dm_msg.origin, rec_dm_msg.version, regional=rec_dm_msg.regional_snapshot, region_shape='v2',
    )
    raw_dm_msg['regional_snapshot']['messages']['dragon_mountain'] = ['tampered dm note']
    raw_dm_msg['digest'] = v2_digest_before_msg
    _rewrite_saved_payload(store, saved_dm_msg['id'], raw_dm_msg)
    assert tab.post(f"/campaign-saves/{saved_dm_msg['id']}/load", {}).status_code == 400

    # Ostrobard-populated save from since 1a178fd: v7..v2 load, v1 refused.
    intent(tab, {'type': 'regional_arc', 'arc': 'hub', 'method': 'return_to_castle', 'params': {}})
    ost_view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_ostrobard',
        'params': {'slice': 'slice1'},
    })
    assert ost_view['regional_arcs']['active_arc'] == 'ostrobard'
    saved_ost = save(tab, 'Ostrobard v2 populated')
    rec_ost = store.get(saved_ost['id'])
    assert rec_ost.regional_snapshot is not None
    assert rec_ost.regional_snapshot.historical_digest_shapes() == ('v7', 'v6', 'v5', 'v4', 'v3', 'v2')
    raw_ost_v2 = rec_ost.model_dump(mode='json')
    for k in ('dragon_mountain', 'western_wilds', 'southern_frontier', 'greywoods_shire', 'northeast_wilds', 'castle_intrigue'):
        raw_ost_v2['regional_snapshot'].pop(k)
        raw_ost_v2['regional_snapshot']['messages'].pop(k)
    raw_ost_v2['digest'] = _exploration_origin_digest(
        rec_ost.origin, rec_ost.version, regional=rec_ost.regional_snapshot, region_shape='v2',
    )
    _rewrite_saved_payload(store, saved_ost['id'], raw_ost_v2)
    loaded_ost_v2 = load(tab, saved_ost)
    assert loaded_ost_v2['regional_arcs']['active_arc'] == 'ostrobard'

    # Dragon Mountain-populated save: v7..v3 eligible, v2 and v1 refused.
    intent(tab, {'type': 'regional_arc', 'arc': 'hub', 'method': 'return_to_castle', 'params': {}})
    dm_view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_dragon_mountain',
        'params': {'slice': 'slice1'},
    })
    assert dm_view['regional_arcs']['active_arc'] == 'dragon_mountain'
    saved_dm = save(tab, 'Dragon Mountain v3 populated')
    rec_dm = store.get(saved_dm['id'])
    assert rec_dm.regional_snapshot is not None
    assert rec_dm.regional_snapshot.historical_digest_shapes() == ('v7', 'v6', 'v5', 'v4', 'v3')
    loaded_dm = load(tab, saved_dm)
    assert loaded_dm['regional_arcs']['active_arc'] == 'dragon_mountain'

    # Western Wilds-populated save: v7..v4 eligible, v3/v2/v1 refused.
    intent(tab, {'type': 'regional_arc', 'arc': 'hub', 'method': 'return_to_castle', 'params': {}})
    ww_view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_western_wilds',
        'params': {'slice': 'slice1'},
    })
    assert ww_view['regional_arcs']['active_arc'] == 'western_wilds'
    saved_ww = save(tab, 'Western Wilds v4 populated')
    rec_ww = store.get(saved_ww['id'])
    assert rec_ww.regional_snapshot is not None
    assert rec_ww.regional_snapshot.historical_digest_shapes() == ('v7', 'v6', 'v5', 'v4')
    loaded_ww = load(tab, saved_ww)
    assert loaded_ww['regional_arcs']['active_arc'] == 'western_wilds'

    # Southern Frontier-populated save: v7..v5 eligible, v4..v1 refused.
    intent(tab, {'type': 'regional_arc', 'arc': 'hub', 'method': 'return_to_castle', 'params': {}})
    sf_view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_southern_frontier',
        'params': {'slice': 'slice1'},
    })
    assert sf_view['regional_arcs']['active_arc'] == 'southern_frontier'
    saved_sf = save(tab, 'Southern Frontier v5 populated')
    rec_sf = store.get(saved_sf['id'])
    assert rec_sf.regional_snapshot is not None
    assert rec_sf.regional_snapshot.historical_digest_shapes() == ('v7', 'v6', 'v5')
    loaded_sf = load(tab, saved_sf)
    assert loaded_sf['regional_arcs']['active_arc'] == 'southern_frontier'

    # Greywoods & Halfling Shire-populated save: v7..v6 eligible, v5..v1 refused.
    intent(tab, {'type': 'regional_arc', 'arc': 'hub', 'method': 'return_to_castle', 'params': {}})
    gw_view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_greywoods_shire',
        'params': {'slice': 'slice1'},
    })
    assert gw_view['regional_arcs']['active_arc'] == 'greywoods_shire'
    saved_gw = save(tab, 'Greywoods Shire v6 populated')
    rec_gw = store.get(saved_gw['id'])
    assert rec_gw.regional_snapshot is not None
    assert rec_gw.regional_snapshot.historical_digest_shapes() == ('v7', 'v6')
    loaded_gw = load(tab, saved_gw)
    assert loaded_gw['regional_arcs']['active_arc'] == 'greywoods_shire'

    # Northeast Wilds & Crimson Hills-populated save: v7 eligible (castle_intrigue empty), v6..v1 refused.
    intent(tab, {'type': 'regional_arc', 'arc': 'hub', 'method': 'return_to_castle', 'params': {}})
    nw_view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_northeast_wilds',
        'params': {'slice': 'slice1'},
    })
    assert nw_view['regional_arcs']['active_arc'] == 'northeast_wilds'
    saved_nw = save(tab, 'Northeast Wilds v7 populated')
    rec_nw = store.get(saved_nw['id'])
    assert rec_nw.regional_snapshot is not None
    assert rec_nw.regional_snapshot.historical_digest_shapes() == ('v7',)
    loaded_nw = load(tab, saved_nw)
    assert loaded_nw['regional_arcs']['active_arc'] == 'northeast_wilds'

    # Castle Blackmarsh Intrigue & Deeper Undercastle-populated save: ONLY v8 shape is eligible (v7..v1 all refused).
    intent(tab, {'type': 'regional_arc', 'arc': 'hub', 'method': 'return_to_castle', 'params': {}})
    ci_view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_castle_intrigue',
        'params': {'slice': 'slice1'},
    })
    assert ci_view['regional_arcs']['active_arc'] == 'castle_intrigue'
    saved_ci = save(tab, 'Castle Intrigue v8 populated')
    rec_ci = store.get(saved_ci['id'])
    assert rec_ci.regional_snapshot is not None
    assert rec_ci.regional_snapshot.historical_digest_shapes() == ()
    loaded_ci = load(tab, saved_ci)
    assert loaded_ci['regional_arcs']['active_arc'] == 'castle_intrigue'


def test_live_checkpoint_stays_build_bound_and_decodes_older_origin_region_shapes(client):
    """Live combat checkpoints are strictly engine-build-bound (v3 on this build; cross-build
    checkpoints from older builds classify as incompatible_build without failing decode)."""
    tab = Tab(client)
    start(tab)
    view = intent(tab, {
        'type': 'regional_arc',
        'arc': 'hub',
        'method': 'enter_borders',
        'params': {'slice': 'slice1'},
    })
    store = CampaignStore(get_store().root)
    record, region = store.get_with_region(view['id'])
    assert region is not None
    # Verify canonical_sha256(region) matches v3 canonical JSON bytes.
    assert live.canonical_sha256(region) == hashlib.sha256(region.canonical_json().encode('utf-8')).hexdigest()
    # A v1-shaped origin_region payload decodes cleanly inside LiveCombatCheckpoint.
    raw_v1_region = region.canonical_dump_for_shape('v1')
    assert 'ostrobard' not in raw_v1_region and 'dragon_mountain' not in raw_v1_region
    decoded = live.decode_regional_snapshot_dict(raw_v1_region)
    assert decoded.ostrobard is None and decoded.dragon_mountain is None
    assert decoded.canonical_json_for_shape('v1') == region.canonical_json_for_shape('v1')
    # Cross-build checkpoint row with an older fingerprint classifies as incompatible_build.
    old_fp = 'a' * 64 if engine_fingerprint() != 'a' * 64 else 'b' * 64
    idx = LiveCheckpointIndex(
        campaign_id=record.id,
        party_id=record.party_id,
        revision=record.revision,
        event_count=1,
        checkpoint_id=str(uuid4()),
        owner='regional',
        engine_fingerprint=old_fp,
        payload_sha256='c' * 64,
    )
    assessment = live.assess_live_checkpoint(
        record,
        region,
        index=idx,
        row_present=True,
        payload='{}',
        current_engine_fingerprint=engine_fingerprint(),
        setting_on=True,
    )
    assert assessment.status == 'incompatible_build'
