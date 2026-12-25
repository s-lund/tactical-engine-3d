"""TKT-124: opt-in live combat checkpoint contract, storage rules and recovery models.

Contract: docs/live-combat-checkpoints.md. Covers the executable state table
(off, on, toggled, interrupted, pending choice/playback, defeat, exit, stale,
incompatible build), the optional storage spec, read-only classification with
corrupt-payload isolation, a real district capture bound to its committed
revision, and strict request/summary models with legacy compatibility.
Combat rules are unchanged; SRD-derived consumers retain repository NOTICE.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import sqlite3
from uuid import NAMESPACE_URL, uuid5

import pytest
from pydantic import ValidationError

import campaign_api_models as m
import campaign_live_checkpoint as live
from adventure import campaign_live_storage as storage
from adventure.campaign_store import CampaignStore
from persist import get_store
from test_campaign_api import accept, client, current, execute, party, ready_turn, start  # noqa: F401
from test_session_runtime import Tab


# ---------------------------------------------------------------------------
# AC1: executable state table
# ---------------------------------------------------------------------------

# (scenario, events, expected rows) where a row is
# (event, live_status, live_revision, precombat_revision, replaceable_by, published, retired).
STATE_TABLE = [
    ('off', [], ['start_district_combat', 'district_action', 'restart'], [
        ('start_district_combat', None, None, 0, 'none', False, False),
        ('district_action', None, None, 0, 'none', False, False),
        ('restart', None, None, 0, 'none', False, False),
    ]),
    ('on', ['enable'], ['start_district_combat', 'district_action', 'restart', 'live_resume', 'district_action'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('district_action', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('restart', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('live_resume', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('district_action', 'available', (3, 3), 0, 'owner_successor', True, False),
    ]),
    ('toggled', ['enable'], ['start_district_combat', 'disable', 'district_action', 'enable',
                             'district_action', 'restart'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('disable', None, None, 0, 'none', False, True),
        ('district_action', None, None, 0, 'none', False, False),
        ('enable', None, None, 0, 'none', False, False),
        ('district_action', 'available', (3, 3), 0, 'owner_successor', True, False),
        ('restart', 'available', (3, 3), 0, 'owner_successor', False, False),
    ]),
    ('interrupted', ['enable'], ['start_district_combat', 'district_action', 'failed_write', 'restart'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('district_action', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('failed_write', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('restart', 'available', (2, 2), 0, 'owner_successor', False, False),
    ]),
    ('pending_choice', ['enable'], ['start_district_combat', 'pending_decision', 'restart', 'live_resume',
                                    'district_action'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('pending_decision', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('restart', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('live_resume', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('district_action', 'available', (3, 3), 0, 'owner_successor', True, False),
    ]),
    ('pending_playback', ['enable'], ['start_district_combat', 'playback', 'restart', 'live_resume',
                                      'playback_ack'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('playback', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('restart', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('live_resume', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('playback_ack', 'available', (3, 3), 0, 'owner_successor', True, False),
    ]),
    ('defeat', ['enable'], ['start_district_combat', 'district_action', 'defeat', 'restart',
                            'default_resume', 'recover_defeat'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('district_action', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('defeat', None, None, 0, 'none', False, True),
        ('restart', None, None, 0, 'none', False, False),
        ('default_resume', None, None, 0, 'none', False, False),
        ('recover_defeat', None, None, None, 'none', False, False),
    ]),
    ('exit_victory', ['enable'], ['start_district_combat', 'district_action', 'victory'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('district_action', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('victory', None, None, None, 'none', False, True),
    ]),
    ('exit_concede', ['enable'], ['start_district_combat', 'concede'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('concede', None, None, None, 'none', False, True),
    ]),
    ('exit_precombat', ['enable'], ['start_district_combat', 'district_action', 'restart', 'precombat_recover'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('district_action', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('restart', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('precombat_recover', None, None, None, 'none', False, True),
    ]),
    ('regional_on', ['enable'], ['start_regional_combat', 'regional_action', 'regional_action', 'restart',
                                 'live_resume', 'withdraw'], [
        ('start_regional_combat', 'available', (1, 1), None, 'owner_successor', True, False),
        ('regional_action', 'available', (1, 2), None, 'owner_successor', True, False),
        ('regional_action', 'available', (1, 3), None, 'owner_successor', True, False),
        ('restart', 'available', (1, 3), None, 'owner_successor', False, False),
        ('live_resume', 'available', (1, 3), None, 'owner_successor', False, False),
        ('withdraw', None, None, None, 'none', False, True),
    ]),
    ('regional_off', [], ['start_regional_combat', 'regional_action', 'restart', 'default_resume'], [
        ('start_regional_combat', None, None, None, 'none', False, False),
        ('regional_action', None, None, None, 'none', False, False),
        ('restart', None, None, None, 'none', False, False),
        ('default_resume', None, None, None, 'none', False, False),
    ]),
    ('regional_precombat', ['enable'], ['start_regional_combat', 'regional_action', 'restart',
                                        'precombat_recover'], [
        ('start_regional_combat', 'available', (1, 1), None, 'owner_successor', True, False),
        ('regional_action', 'available', (1, 2), None, 'owner_successor', True, False),
        ('restart', 'available', (1, 2), None, 'owner_successor', False, False),
        ('precombat_recover', None, None, None, 'none', False, True),
    ]),
    ('regional_default_supersede', ['enable'], ['start_regional_combat', 'regional_action', 'restart',
                                                'default_resume', 'start_district_combat'], [
        ('start_regional_combat', 'available', (1, 1), None, 'owner_successor', True, False),
        ('regional_action', 'available', (1, 2), None, 'owner_successor', True, False),
        ('restart', 'available', (1, 2), None, 'owner_successor', False, False),
        ('default_resume', 'available', (1, 2), None, 'owner_successor', False, False),
        ('start_district_combat', 'available', (2, 1), 1, 'owner_successor', True, False),
    ]),
    ('regional_incompatible_supersede', ['enable'], ['start_regional_combat', 'regional_action', 'build_change',
                                                     'default_resume', 'start_regional_combat'], [
        ('start_regional_combat', 'available', (1, 1), None, 'owner_successor', True, False),
        ('regional_action', 'available', (1, 2), None, 'owner_successor', True, False),
        ('build_change', 'incompatible_build', None, None, 'any_owner_commit', False, False),
        ('default_resume', 'incompatible_build', None, None, 'any_owner_commit', False, False),
        ('start_regional_combat', 'available', (2, 1), None, 'owner_successor', True, False),
    ]),
    ('stale', ['enable'], ['start_district_combat', 'district_action', 'restart', 'old_build_write',
                           'default_resume', 'start_district_combat'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('district_action', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('restart', 'available', (2, 2), 0, 'owner_successor', False, False),
        ('old_build_write', 'stale', None, None, 'any_owner_commit', False, False),
        ('default_resume', 'stale', None, None, 'any_owner_commit', False, False),
        ('start_district_combat', 'available', (4, 1), 3, 'owner_successor', True, False),
    ]),
    ('incompatible_build', ['enable'], ['start_district_combat', 'district_action', 'build_change',
                                        'precombat_recover'], [
        ('start_district_combat', 'available', (1, 1), 0, 'owner_successor', True, False),
        ('district_action', 'available', (2, 2), 0, 'owner_successor', True, False),
        ('build_change', 'incompatible_build', None, 0, 'any_owner_commit', False, False),
        ('precombat_recover', None, None, None, 'none', False, True),
    ]),
]


@pytest.mark.parametrize('scenario,setup,events,expected', STATE_TABLE, ids=[row[0] for row in STATE_TABLE])
def test_state_table_names_recoverable_revision_and_replacer(scenario, setup, events, expected):
    state = live.run_model(setup)[-1].state if setup else live.CheckpointModel()
    steps = live.run_model(events, state)
    actual = [(s.event, s.live_status, s.live_revision, s.precombat_revision, s.replaceable_by,
               s.published, s.retired) for s in steps]
    assert actual == expected

    # Cross-check every published transition against `storage.may_replace`.
    def _to_idx(cp: live.StoredCheckpoint) -> storage.LiveCheckpointIndex:
        return storage.LiveCheckpointIndex(
            campaign_id=UUID_A,
            party_id=UUID_B,
            revision=cp.revision,
            event_count=cp.event_count,
            checkpoint_id=str(uuid5(NAMESPACE_URL, cp.checkpoint_id)),
            owner=cp.owner,
            engine_fingerprint=hashlib.sha256(cp.build.encode('utf-8')).hexdigest(),
            payload_sha256='b' * 64,
        )

    prev = state
    for step in steps:
        if step.published:
            assert step.state.checkpoint is not None
            existing_cp = prev.checkpoint
            parent_uuid = str(uuid5(NAMESPACE_URL, prev.session_parent)) if prev.session_parent else None
            assert storage.may_replace(
                _to_idx(existing_cp) if existing_cp is not None else None,
                existing_row_present=existing_cp is not None,
                existing_available=prev.live_status() == 'available',
                proposed=_to_idx(step.state.checkpoint),
                durable_revision_before=prev.revision,
                durable_revision_after=step.state.revision,
                durable_party_id=UUID_B,
                parent_checkpoint_id=parent_uuid,
            )
        prev = step.state


def test_state_table_covers_every_required_scenario_and_event():
    names = {row[0] for row in STATE_TABLE}
    for required in ('off', 'on', 'toggled', 'interrupted', 'pending_choice', 'pending_playback',
                     'defeat', 'exit_victory', 'stale', 'incompatible_build'):
        assert required in names
    used = {event for _, setup, events, _ in STATE_TABLE for event in (*setup, *events)}
    # manual_branch is asserted separately below; every other model event appears in the table.
    assert set(live.MODEL_EVENTS) - used == {'manual_branch'}


@pytest.mark.parametrize('events,refused,code', [
    (['start_district_combat', 'restart'], 'default_resume', 'interrupted_combat_requires_explicit_recovery'),
    (['start_district_combat', 'restart'], 'live_resume', 'live_checkpoint_missing'),
    (['enable', 'start_district_combat', 'district_action', 'restart', 'old_build_write'], 'live_resume',
     'live_checkpoint_stale'),
    (['enable', 'start_district_combat', 'build_change'], 'live_resume', 'live_checkpoint_incompatible_build'),
    (['enable', 'start_district_combat', 'defeat', 'restart'], 'live_resume', 'live_checkpoint_missing'),
    (['enable', 'start_district_combat', 'victory'], 'live_resume', 'live_checkpoint_missing'),
    (['enable', 'start_district_combat', 'concede'], 'live_resume', 'live_checkpoint_missing'),
    (['enable', 'start_district_combat'], 'live_resume', 'live_arena_already_active'),
    (['enable', 'start_district_combat'], 'precombat_recover', 'precombat_recovery_requires_interrupted_combat'),
    (['enable', 'start_district_combat', 'playback', 'restart', 'live_resume', 'playback_ack'], 'playback_ack',
     'playback_already_settled'),
    (['enable', 'start_district_combat', 'playback'], 'district_action', 'playback_pending'),
    (['enable', 'start_regional_combat', 'restart'], 'regional_action', 'no_active_combat'),
    (['enable', 'start_regional_combat', 'restart'], 'start_district_combat', 'combat_requires_quiet_exploration'),
    (['enable', 'start_regional_combat'], 'start_district_combat', 'combat_requires_quiet_exploration'),
    (['enable', 'start_district_combat', 'restart'], 'district_action', 'no_active_combat'),
    (['start_district_combat', 'restart'], 'failed_write', 'no_live_session'),
])
def test_model_refuses_stale_or_reopening_transitions(events, refused, code):
    state = live.run_model(events)[-1].state
    with pytest.raises(live.TransitionRefused, match=code):
        live.apply_event(state, refused)


def test_live_resume_restores_pending_playback_with_fresh_epoch_and_publishes_nothing():
    steps = live.run_model(['enable', 'start_district_combat', 'playback', 'restart', 'live_resume'])
    before, resumed = steps[-2].state, steps[-1].state
    assert resumed.revision == before.revision == 2  # reconstruction commits nothing
    assert resumed.checkpoint == before.checkpoint
    assert resumed.pending == 'playback' and resumed.playback_epoch == before.playback_epoch + 1
    assert resumed.session_parent == before.checkpoint.checkpoint_id and resumed.stream == 2


def test_successor_chain_and_retirement_rules():
    steps = live.run_model(['enable', 'start_district_combat', 'district_action', 'restart', 'live_resume',
                            'district_action'])
    first, second, final = steps[1].state.checkpoint, steps[2].state.checkpoint, steps[-1].state.checkpoint
    assert first.order_key() < second.order_key() < final.order_key()
    assert len({first.checkpoint_id, second.checkpoint_id, final.checkpoint_id}) == 3
    # Defeat keeps precombat for explicit in-game recovery but no live row survives.
    defeated = live.run_model(['enable', 'start_district_combat', 'defeat'])[-1].state
    assert defeated.phase == 'defeated' and defeated.checkpoint is None and defeated.precombat_revision == 0


def test_manual_branch_leaves_source_untouched_and_branch_defaults_off():
    source = live.run_model(['enable', 'start_district_combat', 'district_action'])[-1].state
    step = live.apply_event(source, 'manual_branch')
    assert step.state == source and step.live_revision == (2, 2) and step.precombat_revision == 0
    branch = live.CheckpointModel()
    assert branch.setting is None and not branch.setting_on and branch.live_status() is None


def test_classification_precedence_is_single_and_explicit():
    assert live.classify(row_present=False) is None
    assert live.classify(row_present=True) == 'available'
    assert live.classify(row_present=True, index_ok=False, owner_ok=False) == 'damaged'
    assert live.classify(row_present=True, owner_ok=False, revision_ok=False) == 'owner_mismatch'
    assert live.classify(row_present=True, revision_ok=False, build_ok=False) == 'stale'
    assert live.classify(row_present=True, build_ok=False, payload_ok=False) == 'incompatible_build'
    assert live.classify(row_present=True, payload_ok=False, binding_ok=False) == 'damaged'
    assert live.classify(row_present=True, binding_ok=False, packages_ok=False) == 'stale'
    assert live.classify(row_present=True, packages_ok=False, setting_on=False) == 'incompatible_packages'
    assert live.classify(row_present=True, setting_on=False) == 'disabled'


# ---------------------------------------------------------------------------
# AC2: versioned optional storage, replacement rule, corrupt-payload isolation
# ---------------------------------------------------------------------------

UUID_A = '11111111-1111-4111-8111-111111111111'
UUID_B = '22222222-2222-4222-8222-222222222222'
UUID_C = '33333333-3333-4333-8333-333333333333'
UUID_D = '44444444-4444-4444-8444-444444444444'


def _index(**changes):
    data = dict(campaign_id=UUID_A, party_id=UUID_B, revision=5, event_count=3, checkpoint_id=UUID_C,
                owner='district', engine_fingerprint='a' * 64, payload_sha256='b' * 64)
    data.update(changes)
    return storage.LiveCheckpointIndex(**data)


def test_preferences_absent_damaged_or_foreign_read_as_off():
    assert storage.decode_preferences(None, UUID_A).preferences.live_combat_autosave is False
    on = storage.CampaignPreferences(campaign_id=UUID_A, live_combat_autosave=True)
    read = storage.decode_preferences(on.canonical_json(), UUID_A)
    assert read.source == 'stored' and read.preferences.live_combat_autosave is True
    for raw in ('{', '[]', on.canonical_json().replace('true', '1'),
                on.canonical_json().replace('"schema_version":1', '"schema_version":2'),
                '{"format":"campaign-preferences","schema_version":1,"campaign_id":"%s",'
                '"live_combat_autosave":true,"live_combat_autosave":true}' % UUID_A,
                on.canonical_json()[:-1] + ',"extra":1}', 12):
        damaged = storage.decode_preferences(raw, UUID_A)
        assert damaged.source == 'damaged' and damaged.preferences.live_combat_autosave is False
        assert 'before-combat checkpoint' in damaged.reason
    assert storage.decode_preferences(on.canonical_json(), UUID_D).source == 'damaged'


def test_replacement_rule_only_lets_the_owning_successor_replace_a_valid_row():
    current = _index()
    successor = _index(revision=6, event_count=4, checkpoint_id=UUID_D)
    kwargs = dict(durable_revision_before=5, durable_revision_after=6, durable_party_id=UUID_B)
    assert storage.may_replace(current, existing_row_present=True, proposed=successor,
                               parent_checkpoint_id=UUID_C, **kwargs)
    # Without naming the stored row as parent (another session/tab), refused.
    assert not storage.may_replace(current, existing_row_present=True, proposed=successor,
                                   parent_checkpoint_id=None, **kwargs)
    # Proposal not bound to the revision this transaction commits, or another owner: refused.
    assert not storage.may_replace(None, existing_row_present=False, proposed=_index(revision=7),
                                   parent_checkpoint_id=None, **kwargs)
    assert not storage.may_replace(None, existing_row_present=False, proposed=successor,
                                   parent_checkpoint_id=None, durable_revision_before=5,
                                   durable_revision_after=6, durable_party_id=UUID_D)
    # Missing, damaged (unreadable index) or stale rows are always replaceable by the owner.
    for existing, present in ((None, False), (None, True), (_index(revision=3), True),
                              (_index(party_id=UUID_D), True)):
        assert storage.may_replace(existing, existing_row_present=present, proposed=successor,
                                   parent_checkpoint_id=None, **kwargs)
    # Regional: same launch revision, strictly advancing event count from its parent.
    regional = _index(owner='regional', revision=5, event_count=2)
    same_rev = dict(durable_revision_before=5, durable_revision_after=5, durable_party_id=UUID_B)
    assert storage.may_replace(regional, existing_row_present=True, parent_checkpoint_id=UUID_C,
                               proposed=_index(owner='regional', event_count=3, checkpoint_id=UUID_D), **same_rev)
    assert not storage.may_replace(regional, existing_row_present=True, parent_checkpoint_id=UUID_C,
                                   proposed=_index(owner='regional', event_count=2, checkpoint_id=UUID_D),
                                   **same_rev)
    # Same-revision (N -> N) regional update without parent_checkpoint_id is refused...
    assert not storage.may_replace(regional, existing_row_present=True, parent_checkpoint_id=None,
                                   proposed=_index(owner='regional', event_count=3, checkpoint_id=UUID_D),
                                   **same_rev)
    # ...whereas any revision-advancing commit (N -> N+1, e.g. new district or regional combat after
    # read-only default_resume) supersedes the abandoned regional row at launch revision N.
    for next_owner in ('district', 'regional'):
        assert storage.may_replace(
            regional,
            existing_row_present=True,
            parent_checkpoint_id=None,
            proposed=_index(owner=next_owner, revision=6, event_count=1, checkpoint_id=UUID_D),
            **kwargs,
        )
    # Incompatible build (`engine_fingerprint` mismatch) at durable_revision_before is replaceable
    # by any_owner_commit (`parent_checkpoint_id=None`), even from index columns alone.
    incompatible = _index(revision=5, engine_fingerprint='c' * 64)
    assert storage.may_replace(incompatible, existing_row_present=True, parent_checkpoint_id=None,
                               proposed=successor, **kwargs)
    assert storage.may_replace(
        _index(owner='regional', revision=5, engine_fingerprint='c' * 64),
        existing_row_present=True,
        parent_checkpoint_id=None,
        proposed=_index(owner='regional', revision=5, event_count=1, checkpoint_id=UUID_D),
        **same_rev,
    )
    # Non-available rows at durable_revision_before with intact index columns (e.g. damaged JSON
    # payload, payload_sha256 mismatch, incompatible_packages, or disabled) are replaceable when
    # the caller passes `existing_available=False`, while still rejecting bad proposal revisions/owners.
    assert storage.may_replace(current, existing_row_present=True, existing_available=False,
                               proposed=successor, parent_checkpoint_id=None, **kwargs)
    assert not storage.may_replace(current, existing_row_present=True, existing_available=False,
                                   proposed=_index(revision=7), parent_checkpoint_id=None, **kwargs)
    assert not storage.may_replace(current, existing_row_present=True, existing_available=False,
                                   proposed=successor, parent_checkpoint_id=None,
                                   durable_revision_before=5, durable_revision_after=6, durable_party_id=UUID_D)


def test_index_rejects_damaged_columns():
    row = _index().model_dump()
    assert storage.index_from_row(row) == _index()
    for key, value in (('revision', '5'), ('revision', -1), ('event_count', 0), ('owner', 'arena'),
                       ('checkpoint_id', 'not-a-uuid'), ('engine_fingerprint', 'A' * 64), ('payload_sha256', None)):
        assert storage.index_from_row({**row, key: value}) is None
    assert storage.index_from_row({k: v for k, v in row.items() if k != 'party_id'}) is None


def test_optional_tables_are_versioned_validated_and_ignored_by_the_record_store(tmp_path):
    store = CampaignStore(tmp_path)
    with sqlite3.connect(store.path) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0] == storage.REQUIRED_DB_VERSION
        for table in storage.OPTIONAL_TABLES:
            assert storage.check_optional_table(db, table) == 'absent'
            storage.create_optional_table(db, table)
            assert storage.check_optional_table(db, table) == 'ok'
        db.execute('DROP TABLE campaign_preferences')
        db.execute('CREATE TABLE campaign_preferences (campaign_id TEXT PRIMARY KEY NOT NULL, payload TEXT)')
        assert storage.check_optional_table(db, 'campaign_preferences') == 'damaged'
        db.execute('DROP TABLE campaign_live_checkpoints')
        db.execute(storage.LIVE_CHECKPOINT_DDL.replace(' REFERENCES campaigns(id)', ''))
        assert storage.check_optional_table(db, 'campaign_live_checkpoints') == 'damaged'
        assert db.execute('PRAGMA user_version').fetchone()[0] == storage.REQUIRED_DB_VERSION
    # Present (even damaged) optional tables never make the campaign database unavailable.
    assert CampaignStore(tmp_path).list_entries() == []
    assert CampaignStore.open_readonly(tmp_path).list_records() == []


# --- Real district combat capture -------------------------------------------------


def _tab_session(tab):
    import main
    from session_runtime import SessionMiddleware
    node = main.app.middleware_stack
    while node is not None:
        if isinstance(node, SessionMiddleware):
            return node.sessions[tab.session_id].campaign_session
        node = getattr(node, 'app', None)
    raise AssertionError('SessionMiddleware not found')


def _district_combat(client):
    tab = Tab(client)
    view = accept(tab, view=start(tab))
    view = execute(tab, 'attack', confirmed=True, view=view)
    assert view['combat']['deployment_pending']
    ready_turn(tab, view=view)
    return tab, current(tab)


def _assess(record, region, checkpoint, *, payload=None, fingerprint=None, setting_on=True, index=None,
            row_present=True):
    payload = checkpoint.canonical_json() if payload is None else payload
    return live.assess_live_checkpoint(
        record, region, index=checkpoint.index(checkpoint.canonical_json()) if index is None else index,
        row_present=row_present, payload=payload,
        current_engine_fingerprint=fingerprint or checkpoint.engine_fingerprint, setting_on=setting_on)


def test_real_district_checkpoint_binds_committed_revision_and_replays(client):
    import campaign_api
    import campaign_manual_saves as manual
    from campaign_packages import package
    import campaign_packages
    from campaign_player import PlayerCampaignSession
    from runtime_ids import identities

    tab, view = _district_combat(client)
    session = _tab_session(tab)
    checkpoint = live.build_district_checkpoint(session)
    record, region = CampaignStore(get_store().root).get_with_region(view['id'])
    assert record.interrupted_combat and record.precombat is not None
    assert checkpoint.revision == record.revision == view['revision']
    assert checkpoint.origin.revision < checkpoint.revision and len(checkpoint.events) >= 2
    assert checkpoint.engine_fingerprint == manual.engine_fingerprint()
    assert checkpoint.record_sha256 == live.canonical_sha256(record)

    raw = checkpoint.canonical_json()
    assert live.decode_checkpoint(raw) == checkpoint
    assert checkpoint.index(raw).order_key() == (record.revision, len(checkpoint.events))
    assessment = _assess(record, region, checkpoint)
    assert assessment.status == 'available' and assessment.encounter_id == session.state.active_encounter
    assert record.snapshot.state.active_encounter is None
    options = live.recovery_options(record, assessment)
    assert [(o.kind, o.available, o.rewinds_combat) for o in options] == [
        ('live_checkpoint', True, False), ('precombat', True, True)]

    # Reference replay (productionized by TKT-126): isolated store, no publication,
    # reproduces the durable record, RNG and digest at the bound revision.
    ir, catalog, bindings, _ = package()
    replay = PlayerCampaignSession.resume(
        manual.ReplayStore(checkpoint.origin, region=checkpoint.origin_region), checkpoint.origin.id, ir,
        catalog=catalog, bindings=bindings, districts=campaign_packages.readable_districts())
    for event in checkpoint.events:
        with identities(event.identities):
            campaign_api.dispatch(replay, event.request)
    assert replay.saved_record() == record
    assert live.RandomState.capture(replay.rng_state()) == checkpoint.rng
    assert manual.digest(replay, regional=region) == checkpoint.digest
    assert CampaignStore(get_store().root).get(view['id']) == record  # nothing published


def test_corrupt_stale_foreign_or_other_build_live_data_never_hides_precombat(client):
    tab, view = _district_combat(client)
    checkpoint = live.build_district_checkpoint(_tab_session(tab))
    record, region = CampaignStore(get_store().root).get_with_region(view['id'])
    raw = checkpoint.canonical_json()

    def status(**kwargs):
        return _assess(record, region, checkpoint, **kwargs).status

    assert status(fingerprint='f' * 64) == 'incompatible_build'
    assert status(setting_on=False) == 'disabled'
    assert status(payload=raw.replace('"district"', '"District"', 1)) == 'damaged'  # hash mismatch
    garbage = '{"format": "campaign-live-combat-checkpoint", "schema_version": NaN}'
    assert status(payload=garbage, index=checkpoint.index(raw).model_copy(
        update={'payload_sha256': storage.payload_sha256(garbage)})) == 'damaged'
    assert status(index=checkpoint.index(raw).model_copy(update={'party_id': UUID_D})) == 'owner_mismatch'
    assert status(index=checkpoint.index(raw).model_copy(update={'revision': record.revision - 1})) == 'stale'
    damaged_index = live.assess_live_checkpoint(record, region, index=None, row_present=True, payload=raw,
                                                current_engine_fingerprint=checkpoint.engine_fingerprint,
                                                setting_on=True)
    assert damaged_index.status == 'damaged'
    other_record = record.model_copy(deep=True)
    other_record.party_name = 'Renamed elsewhere'  # same revision, different durable content
    assert _assess(other_record, region, checkpoint).status == 'stale'
    repinned = checkpoint.model_copy(deep=True)
    pins = [pin.model_copy(update={'fingerprint': 'c' * 64}) if i == 0 else pin
            for i, pin in enumerate(repinned.packages)]
    repinned = live.LiveCombatCheckpoint.model_validate(
        {**repinned.model_dump(mode='json'), 'packages': [p.model_dump() for p in pins],
         'origin': {**repinned.origin.model_dump(mode='json'), 'packages': [p.model_dump() for p in pins]}})
    assert _assess(record, region, repinned).status == 'incompatible_packages'

    for bad in ('damaged', 'stale', 'incompatible_build', 'owner_mismatch', 'disabled', 'incompatible_packages'):
        options = live.recovery_options(record, live.LiveAssessment(status=bad, checkpoint_id=checkpoint.checkpoint_id))
        live_opt, pre = options
        assert live_opt.kind == 'live_checkpoint' and not live_opt.available and live_opt.reason
        assert pre.kind == 'precombat' and pre.available and pre.revision == record.revision

    # After an explicit precombat recovery elsewhere, the old live row is stale.
    other = Tab(client)
    recovered = other.post(f"/campaigns/{view['id']}/resume", {'recovery': 'precombat', 'revision': view['revision']})
    assert recovered.status_code == 200, recovered.text
    advanced, advanced_region = CampaignStore(get_store().root).get_with_region(view['id'])
    assert _assess(advanced, advanced_region, checkpoint).status == 'stale'
    assert live.recovery_options(advanced) == []


def test_checkpoint_payload_shape_is_strict(client):
    tab, _ = _district_combat(client)
    checkpoint = live.build_district_checkpoint(_tab_session(tab))
    data = json.loads(checkpoint.canonical_json())
    for mutate, code in (
        (lambda d: d.update(owner='regional'), 'live_checkpoint_regional_shape'),
        (lambda d: d.update(revision=d['origin']['revision']), 'live_checkpoint_district_revision'),
        (lambda d: d.update(party_id=UUID_D), 'live_checkpoint_origin_owner'),
        (lambda d: d.update(parent_checkpoint_id=d['checkpoint_id']), 'live_checkpoint_self_parent'),
        (lambda d: d.update(events=[]), 'too_short'),
        (lambda d: d.update(schema_version=2), 'literal_error'),
        (lambda d: d.update(unexpected=True), 'extra_forbidden'),
    ):
        broken = deepcopy(data)
        mutate(broken)
        with pytest.raises(ValidationError, match=code):
            live.LiveCombatCheckpoint.model_validate_json(json.dumps(broken))
    with pytest.raises(ValueError, match='invalid_live_checkpoint_schema_version'):
        live.decode_checkpoint(json.dumps({**data, 'schema_version': True}))
    with pytest.raises(ValueError, match='duplicate_json_key'):
        live.decode_checkpoint('{"format":1,"format":2}')
    with pytest.raises(ValueError, match='regional_combat_uses_regional_checkpoint|requires'):
        session = _tab_session(tab)
        session._manual_events = []
        live.build_district_checkpoint(session)


# ---------------------------------------------------------------------------
# AC3: strict request and summary models, legacy compatibility
# ---------------------------------------------------------------------------

CHECKPOINT_UUID = '0f8fad5b-d9cb-469f-a165-70867728950e'


@pytest.mark.parametrize('body,path', [
    ({}, 'default'),
    ({'recover_interrupted': False}, 'default'),
    ({'recover_interrupted': True}, 'precombat'),
    ({'recovery': 'precombat'}, 'precombat'),
    ({'recovery': 'precombat', 'revision': 4}, 'precombat'),
    ({'recover_interrupted': True, 'recovery': 'precombat', 'revision': 4}, 'precombat'),
    ({'recover_interrupted': True, 'revision': 4}, 'precombat'),
    ({'recovery': 'live_checkpoint', 'revision': 4, 'checkpoint_id': CHECKPOINT_UUID}, 'live_checkpoint'),
])
def test_resume_request_paths(body, path):
    assert m.ResumeRequest.model_validate(body).resume_path() == path


@pytest.mark.parametrize('body', [
    {'recover_interrupted': True, 'recovery': 'live_checkpoint', 'revision': 4, 'checkpoint_id': CHECKPOINT_UUID},
    {'recovery': 'live_checkpoint', 'revision': 4},
    {'recovery': 'live_checkpoint', 'checkpoint_id': CHECKPOINT_UUID},
    {'recovery': 'precombat', 'checkpoint_id': CHECKPOINT_UUID},
    {'checkpoint_id': CHECKPOINT_UUID},
    {'revision': 4},
    {'recovery': 'continue'},
    {'recovery': 'precombat', 'revision': '4'},
    {'recovery': 'precombat', 'revision': -1},
    {'recovery': 'live_checkpoint', 'revision': 4, 'checkpoint_id': 'not-a-uuid'},
    {'recover_interrupted': True, 'unexpected': 1},
])
def test_resume_request_rejects_contradictory_or_malformed_bodies(body):
    with pytest.raises(ValidationError):
        m.ResumeRequest.model_validate(body)


def test_summary_and_preference_models_are_additive_and_strict():
    legacy = m.CampaignSummary(id='x')
    assert legacy.live_combat_autosave is False and legacy.recovery_options == []
    assert m.CampaignSummary.model_validate({'id': 'x', 'interrupted_combat': True}).recovery_options == []
    assert m.LiveCombatAutosaveRequest.model_validate({'enabled': True}).enabled is True
    for bad in ({'enabled': 1}, {'enabled': 'true'}, {}, {'enabled': True, 'revision': 1}):
        with pytest.raises(ValidationError):
            m.LiveCombatAutosaveRequest.model_validate(bad)
    with pytest.raises(ValidationError):
        m.RecoveryOption(kind='rewind', available=True, revision=1, rewinds_combat=True)


def test_resume_api_keeps_legacy_requests_and_rejects_stale_or_unavailable_choices(client):
    tab, view = _district_combat(client)
    cid = view['id']
    root = get_store().root
    listing = {row['id']: row for row in client.get('/campaigns').json()}[cid]
    assert listing['interrupted_combat'] and listing['live_combat_autosave'] is False
    assert listing['recovery_options'] == [{
        'kind': 'precombat', 'available': True, 'revision': view['revision'], 'checkpoint_id': None,
        'owner': 'district', 'encounter_id': None, 'rewinds_combat': True, 'status': None, 'reason': None}]

    other = Tab(client)
    durable = CampaignStore(root).get(cid)
    path = f'/campaigns/{cid}/resume'
    assert other.post(path, {}).status_code == 409  # default still requires an explicit choice
    for body in ({'recover_interrupted': True, 'recovery': 'live_checkpoint', 'revision': view['revision'],
                  'checkpoint_id': CHECKPOINT_UUID}, {'revision': view['revision']}):
        assert other.post(path, body).status_code == 422
    unavailable = other.post(path, {'recovery': 'live_checkpoint', 'revision': view['revision'],
                                    'checkpoint_id': CHECKPOINT_UUID})
    assert unavailable.status_code == 409 and 'No live combat save' in unavailable.text
    stale = other.post(path, {'recovery': 'precombat', 'revision': view['revision'] - 1})
    assert stale.status_code == 409 and 'expedition changed' in stale.text
    assert CampaignStore(root).get(cid) == durable  # rejected before any mutation
    recovered = other.post(path, {'recovery': 'precombat', 'revision': view['revision']})
    assert recovered.status_code == 200, recovered.text
    assert recovered.json()['combat'] is None and recovered.json()['revision'] == view['revision'] + 1
    after = {row['id']: row for row in client.get('/campaigns').json()}[cid]
    assert after['recovery_options'] == [] and not after['interrupted_combat']


def test_legacy_recover_interrupted_request_matches_explicit_precombat(client):
    results = []
    for body in ({'recover_interrupted': True}, {'recovery': 'precombat'}):
        tab, view = _district_combat(client)
        response = Tab(client).post(f"/campaigns/{view['id']}/resume", body)
        assert response.status_code == 200, response.text
        result = response.json()
        results.append((result['revision'] - view['revision'], result['view']['mode'], result['combat'],
                        result['view']['location']))
    assert results[0] == results[1] == (1, 'explore', None, 'loc.bm.landing')


def test_historical_interrupted_autosave_lists_precombat_and_no_live_choice(tmp_path):
    from test_campaign_replay_compat import MANIFEST, _copy_fixture_bundle
    entry = MANIFEST['fixtures']['combat_deployment']
    _copy_fixture_bundle('combat_deployment', tmp_path)
    before = (tmp_path / 'campaigns.sqlite3').read_bytes()
    records = CampaignStore.open_readonly(tmp_path).list_records()
    interrupted = [r for r in records if r.interrupted_combat]
    assert interrupted, entry
    for record in interrupted:
        assessment = live.assess_live_checkpoint(record, None, index=None, row_present=False, payload=None,
                                                 current_engine_fingerprint='0' * 64, setting_on=False)
        assert assessment.status is None
        options = live.recovery_options(record, assessment)
        assert [(o.kind, o.available, o.revision) for o in options] == [('precombat', True, record.revision)]
    with sqlite3.connect(tmp_path / 'campaigns.sqlite3') as db:
        for table in storage.OPTIONAL_TABLES:
            assert storage.check_optional_table(db, table) == 'absent'
    assert (tmp_path / 'campaigns.sqlite3').read_bytes() == before


def test_real_regional_checkpoint_binds_staged_owner_survives_rotated_epoch_and_replays(tmp_path):
    from uuid import uuid4
    import campaign_api
    from campaign_combat import execute_regional_combat_action
    import campaign_manual_saves as manual
    import campaign_packages
    from campaign_packages import package
    from campaign_player import PlayerCampaignSession
    from persist import JsonStore, set_store
    from runtime_ids import identities
    from test_campaign_regional_combat_api import _make_l8_smoking_bay_campaign, _snapshot_regional_arena

    set_store(JsonStore(tmp_path))
    try:
        session, store = _make_l8_smoking_bay_campaign(tmp_path, seed=504)
        cid = session.instance_id
        setup_steps = [
            ('hub', 'enter_smoking_bay', {'slice': 'slice1'}),
            ('smoking_bay', 'travel_to', {'destination': 'loc.bmsb.neptar_grotto'}),
            ('smoking_bay', 'attend_neptar_funeral', {'pledge_vengeance': True}),
            ('smoking_bay', 'travel_to', {'destination': 'loc.bmsb.maelstrom_0909'}),
        ]
        for rev, (arc, method, params) in enumerate(setup_steps):
            req = m.IntentRequest.model_validate(
                {'revision': rev, 'intent': {'type': 'regional_arc', 'arc': arc, 'method': method, 'params': params}}
            )
            manual.record_event(session, req, campaign_api.dispatch)

        # Capture pre-launch origin + authoritative regional snapshot (before combat launch mutates region).
        origin, origin_region = store.get_with_region(cid)
        assert origin_region is not None and origin.revision == 4

        launch_req = m.IntentRequest.model_validate({
            'revision': origin.revision,
            'intent': {
                'type': 'regional_arc',
                'arc': 'smoking_bay',
                'method': 'start_tactical_combat',
                'params': {'encounter_id': 'encounter.bmsb.0909_maelstrom'},
            },
        })
        with identities() as launch_ids:
            campaign_api.dispatch(session, launch_req)
        regional_events: list[manual.Event] = [
            manual.IntentEvent(request=launch_req.model_copy(deep=True), identities=launch_ids)
        ]
        district_manual_len_before = len(getattr(session, '_manual_events', ()))

        def _record_regional_combat(action_dict: dict):
            ctx = session._arc_combat
            body: dict = {'revision': session.state.revision, 'action': action_dict}
            if action_dict['type'] in {'settle_move', 'settle_combat', 'cancel_move'}:
                body['playback_id'] = ctx.game._pending.id
                body['playback_epoch'] = ctx.game._playback_epoch
            creq = m.CombatRequest.model_validate(body)
            with identities() as cids:
                execute_regional_combat_action(session, creq)
            regional_events.append(manual.CombatEvent(request=creq.model_copy(deep=True), identities=cids))

        # Advance past deployment and any initial playback/decisions, then rotate _playback_epoch
        # (simulating an earlier live resume) before executing and settling a real hero move!
        for _ in range(40):
            g = session._arc_combat.game
            if g.deployment_pending:
                _record_regional_combat({'type': 'confirm_deployment'})
            elif g._pending is not None:
                _record_regional_combat({'type': 'settle_move' if g._pending.kind == 'move' else 'settle_combat'})
            elif g.pending_decision is not None:
                _record_regional_combat({'type': 'decide', 'decision_id': g.pending_decision.id, 'option_id': 'skip'})
            elif g.initiative_ties:
                _record_regional_combat({'type': 'initiative_order', 'unit_ids': list(g.initiative_ties[0])})
            else:
                break
        session._arc_combat.game._playback_epoch = str(uuid4())
        active_id = session._arc_combat.game.active_unit_id
        _record_regional_combat({'type': 'select', 'unit_id': active_id})
        tile = deepcopy(session._arc_combat.game).to_state().reachable_tiles[0]
        _record_regional_combat({'type': 'move', 'unit_id': active_id, 'target': {'x': tile.x, 'y': tile.y}})
        if session._arc_combat.game._pending is not None:
            _record_regional_combat({'type': 'settle_move'})

        # District manual history was NOT polluted by regional combat actions.
        assert len(getattr(session, '_manual_events', ())) == district_manual_len_before

        checkpoint = live.build_regional_checkpoint(
            session, origin=origin, origin_region=origin_region, events=regional_events,
        )
        record, region = store.get_with_region(cid)
        assert region is not None and not record.interrupted_combat
        assert checkpoint.owner == 'regional' and checkpoint.arc == 'smoking_bay'
        assert checkpoint.revision == record.revision == origin.revision + 1 == 5
        assert checkpoint.event_count == len(regional_events) >= 4

        assessment = _assess(record, region, checkpoint)
        assert assessment.status == 'available'
        opts = live.recovery_options(record, assessment)
        assert [(o.kind, o.available, o.owner, o.rewinds_combat) for o in opts] == [
            ('live_checkpoint', True, 'regional', False),
            ('precombat', True, 'regional', True),
        ]
        # Damaged regional live data still offers the precombat regional fallback!
        damaged_assess = _assess(record, region, checkpoint, payload='{bad')
        assert damaged_assess.status == 'damaged'
        assert [(o.kind, o.available) for o in live.recovery_options(record, damaged_assess)] == [
            ('live_checkpoint', False),
            ('precombat', True),
        ]

        # Reference replay in isolated ReplayStore: zero disk writes, rotated playback_epoch handled cleanly.
        ir, catalog, bindings, _ = package()
        replay = PlayerCampaignSession.resume(
            manual.ReplayStore(checkpoint.origin, region=checkpoint.origin_region),
            checkpoint.origin.id, ir, catalog=catalog, bindings=bindings,
            districts=campaign_packages.readable_districts(),
        )
        first, *combat_events = checkpoint.events
        with identities(first.identities):
            campaign_api.dispatch(replay, first.request)
        for event in combat_events:
            if event.request.action.type in {'settle_move', 'settle_combat', 'cancel_move'}:
                assert replay._arc_combat.game._pending is not None
                assert event.request.playback_id == replay._arc_combat.game._pending.id
            with identities(event.identities):
                execute_regional_combat_action(replay, event.request, validate_playback=False)
        replay._arc_combat.game._playback_epoch = str(uuid4())

        expected_snap = _snapshot_regional_arena(session)
        actual_snap = _snapshot_regional_arena(replay)
        assert actual_snap['playback_epoch'] != expected_snap['playback_epoch']
        expected_snap.pop('playback_epoch')
        actual_snap.pop('playback_epoch')
        assert actual_snap == expected_snap
        assert replay.saved_record() == record
        assert replay.saved_region() == region
        assert live.RandomState.capture(replay._arc_combat.game.rng.getstate()) == checkpoint.rng
        assert live.regional_combat_digest(replay, region=region) == checkpoint.digest
        assert store.get_with_region(cid) == (record, region)
    finally:
        set_store(None)


def test_optional_tables_preserve_legacy_v1_rollback_export(tmp_path):
    from adventure.campaign_store import export_campaigns_to_legacy_v1
    from persist import JsonStore, set_store
    from test_campaign_regional_combat_api import _make_l8_smoking_bay_campaign

    src = tmp_path / 'src'
    dst = tmp_path / 'dst'
    set_store(JsonStore(src))
    try:
        session, store = _make_l8_smoking_bay_campaign(src, seed=77)
        cid = session.instance_id
        with sqlite3.connect(store.path) as db:
            for table in storage.OPTIONAL_TABLES:
                storage.create_optional_table(db, table)
            db.execute('INSERT INTO campaign_preferences (campaign_id, payload) VALUES (?, ?)',
                       (cid, '{corrupt_preferences'))
            db.execute(
                'INSERT INTO campaign_live_checkpoints '
                '(campaign_id, party_id, revision, event_count, checkpoint_id, owner, '
                'engine_fingerprint, payload_sha256, payload) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                (cid, session.party_id, 0, 1, UUID_C, 'district', 'a' * 64, 'b' * 64, '{corrupt_live_payload'),
            )
            db.commit()
        exported = export_campaigns_to_legacy_v1(src, dst)
        assert exported.campaign_ids == [cid]
        assert exported.target_db_user_version == 1
        assert CampaignStore.open_readonly(dst).get(cid) == store.get(cid)
    finally:
        set_store(None)

