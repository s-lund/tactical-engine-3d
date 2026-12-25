"""Closed G1 record probes only; no actual State6/runtime acceptance.

SRD_CC_v5.2.pdf: Giant Spider pp350–351; see NOTICE.
"""
from copy import deepcopy

import pytest
from pydantic import ValidationError

from adventure.botanical_state import AuthoredObjectState, AuthoredSpanState, MonsterWebState, RepairAttempt
from adventure.district_state import Roll


def test_shared_roll_is_one_reexported_authority_with_identical_legacy_shape():
    from adventure import district_record_base, district_state
    assert district_state.Model is district_record_base.Model
    assert district_state.Roll is district_record_base.Roll
    original = dict(hero='actual-hero', d20=8, total=10, success=True)
    roll = district_state.Roll.model_validate(original)
    assert roll.model_dump() == original
    assert RepairAttempt(revision=0, roll=roll, ended_round=100).roll is roll


def attempt(revision=0, success=False, ended_round=100):
    return dict(revision=revision, roll=dict(hero='actual-hero', d20=8, total=8, success=success),
        ended_round=ended_round)


def web():
    return dict(owner_actor='actor.spider', encounter='encounter.herbarium', location='location.herbarium',
        target_hero='actual-hero', contact_cells=[dict(x=1, y=2, height_feet=0)], hp=5,
        created_round=11, destroyed_round=None)


def test_span_preserves_failure_real_preparation_and_terminal_success():
    initial = AuthoredSpanState(phase='prepared', preparation_revision=0, attempts=[])
    first = attempt()
    failed = AuthoredSpanState(phase='needs_preparation', preparation_revision=0, attempts=[first])
    prepared = AuthoredSpanState(phase='prepared', preparation_revision=1, attempts=[first])
    success = AuthoredSpanState(phase='repaired', preparation_revision=1,
        attempts=[first, attempt(1, True, 300)])
    for row in (initial, failed, prepared, success):
        assert AuthoredSpanState.model_validate_json(row.model_dump_json()) == row
    assert isinstance(failed.attempts[0].roll, Roll)


@pytest.mark.parametrize('changes', [dict(phase='prepared'), dict(preparation_revision=1),
    dict(attempts=[]), dict(attempts=[attempt(1)]), dict(attempts=[attempt(), attempt()]),
    dict(attempts=[attempt(success=True)])])
def test_corrupt_failed_revision_cannot_forget_or_reuse_attempt(changes):
    raw = dict(phase='needs_preparation', preparation_revision=0, attempts=[attempt()])
    raw.update(changes)
    with pytest.raises(ValidationError):
        AuthoredSpanState.model_validate(raw)


@pytest.mark.parametrize('field,value', [('revision', True), ('ended_round', '100')])
def test_attempt_integers_reject_coercion(field, value):
    raw = attempt()
    raw[field] = value
    with pytest.raises(ValidationError):
        RepairAttempt.model_validate(raw)


@pytest.mark.parametrize('field,value', [('d20', True), ('d20', 0), ('d20', 21),
    ('total', '15'), ('success', 1), ('hero', '')])
def test_existing_nested_roll_is_strict_in_a_new_durable_record(field, value):
    raw = attempt()
    raw['roll'][field] = value
    with pytest.raises(ValidationError):
        RepairAttempt.model_validate(raw)


def test_actual_roll_object_is_reused_without_a_new_roll_or_shape():
    roll = Roll(hero='actual-hero', d20=10, total=12, success=True)
    assert RepairAttempt(revision=0, roll=roll, ended_round=100).roll is roll


@pytest.mark.parametrize('changes', [dict(hp=True), dict(hp=6), dict(hp=0), dict(destroyed_round=12),
    dict(hp=0, destroyed_round=10), dict(hidden_expiry=100),
    dict(contact_cells=[dict(x=1, y=2, height_feet=0), dict(x=1, y=2, height_feet=0)]),
    dict(contact_cells=[dict(x=1, y=2, height_feet=0), dict(x=2, y=2, height_feet=10)])])
def test_web_contact_hp_and_tombstone_refuse_corruption(changes):
    raw = web()
    raw.update(changes)
    with pytest.raises(ValidationError):
        MonsterWebState.model_validate(raw)


def test_destroyed_web_keeps_source_identity_and_contact_for_monotonic_tombstones():
    raw = web()
    raw.update(hp=0, destroyed_round=13)
    row = MonsterWebState.model_validate(raw)
    assert MonsterWebState.model_validate_json(row.model_dump_json()) == row
    assert row.owner_actor == raw['owner_actor'] and row.target_hero == raw['target_hero']
    broken = deepcopy(raw)
    del broken['destroyed_round']
    with pytest.raises(ValidationError):
        MonsterWebState.model_validate(broken)


@pytest.mark.parametrize('value', [True, '10', -1, 11])
def test_cabinet_hp_has_no_structural_refill_or_coercion(value):
    with pytest.raises(ValidationError):
        AuthoredObjectState(hp=value)
    with pytest.raises(ValidationError):
        AuthoredObjectState()
