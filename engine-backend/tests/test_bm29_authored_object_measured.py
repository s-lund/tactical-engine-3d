"""Explicit geometry inputs bound only to actual declared source objects.

Breaking Objects pp177-178 / Shatter p161, rules/SRD_CC_v5.2.pdf; NOTICE.
Actual positive object/paidFly/Shatter composition is in the ignored stage.
"""
from copy import deepcopy

import pytest
from pydantic import ValidationError

from game import GameSession
from game_authored_object_measured import MeasuredObjectPlacement, bind_measured_authored_objects
from test_bm29_native_web_measured import actual_owner


def declaration(**changes):
    # Root relayed the user's exact cabinet geometry. These fixture IDs belong
    # to a synthetic probe; no quiet entry/origin or earned admission is claimed.
    raw = dict(object_id='object.cabinet', location_id='room',
        encounter_id='encounter.probe', position=(5,10), footprint_w=1,
        footprint_h=1, support_feet=0, foot_feet=0, body_feet=5, solid=True,
        cover_degree='total', target_sample_offset_feet=5)
    return MeasuredObjectPlacement(**dict(raw, **changes))


def test_explicit_root_reviewed_source_geometry_is_immutable_and_has_no_defaults():
    value = declaration()
    assert value.position == (5,10) and value.foot_feet == value.support_feet == 0
    assert value.body_feet == value.target_sample_offset_feet == 5
    assert value.solid and value.cover_degree == 'total'
    assert deepcopy(value) is value  # Only immutable declaration, never State/RNG.
    assert set(value.model_dump()) == {name for name, field in MeasuredObjectPlacement.model_fields.items() if field.is_required()}
    with pytest.raises(ValidationError, match='frozen'):
        value.body_feet = 10


@pytest.mark.parametrize('missing', list(MeasuredObjectPlacement.model_fields))
def test_every_physical_field_requires_an_explicit_declaration(missing):
    raw = declaration().model_dump()
    del raw[missing]
    with pytest.raises(ValidationError, match='required'):
        MeasuredObjectPlacement.model_validate(raw)


@pytest.mark.parametrize('changes', [
    {'position': (True,10)}, {'position': (5.0,10)}, {'position': (5,-1)},
    {'footprint_w': True}, {'footprint_w': 0}, {'footprint_h': 9},
    {'support_feet': True}, {'support_feet': 1, 'foot_feet': 1},
    {'foot_feet': 5}, {'body_feet': 0}, {'body_feet': 6}, {'body_feet': True},
    {'solid': 1}, {'cover_degree': 'invented'}, {'target_sample_offset_feet': 10},
    {'target_sample_offset_feet': 5.0},
    {'permission': True},
])
def test_wrong_or_implicit_geometry_cannot_become_a_body(changes):
    with pytest.raises(ValidationError):
        declaration(**changes)


def test_gallery_declaration_requires_its_actual_support_and_no_object_fly_grant():
    value = declaration(position=(5,1), support_feet=10, foot_feet=10)
    assert value.foot_feet == 10 and value.body_feet == 5
    assert 'flight' not in value.model_dump() and 'rng' not in value.model_dump()
    assert value.foot_feet + value.target_sample_offset_feet == value.foot_feet + value.body_feet
    # The target sample is on the half-open upper boundary, not inside the body.
    assert not value.foot_feet <= value.foot_feet + value.target_sample_offset_feet < value.foot_feet + value.body_feet


def test_actual_public_owner_refuses_undeclared_object_without_mutation():
    game, state = actual_owner()
    assert type(game) is GameSession and not hasattr(game, '_authored_object_owner')
    before, rng = deepcopy((game.units, state)), game.rng.getstate()
    identities = game.units, game.rng, game._native_web_context().state
    with pytest.raises(ValueError, match='measured_object_complete_explicit_placements_required'):
        bind_measured_authored_objects(game, game._native_web_context().program,
            state, {'object.cabinet': declaration()})
    assert (game.units, state) == before and game.rng.getstate() == rng
    assert not hasattr(game, '_authored_object_owner')
    assert all(a is b for a,b in zip(identities,(game.units, game.rng, game._native_web_context().state)))


def test_fake_session_cannot_receive_an_authored_object_binding():
    with pytest.raises(ValueError, match='actual_game_required'):
        bind_measured_authored_objects(object(), None, None, {'object.cabinet': declaration()})
