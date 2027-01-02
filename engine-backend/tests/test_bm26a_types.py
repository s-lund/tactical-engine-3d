"""Typed L5 structural boundary; no mechanical flight or revival claim.

Spellcasting, Dead and Fly, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import pytest
from pydantic import ValidationError

from models import CastAction, DroppedHeldItem, Unit, Vec3


@pytest.mark.parametrize('rank', [1, 2, 3, 4, 5, 6, 7, 8, 9, None])
def test_paid_slot_request_accepts_only_supported_rank(rank):
    assert CastAction(unit_id='hero', ability_id='spell', slot_level=rank).slot_level == rank


@pytest.mark.parametrize('rank', [0, 10, True, '3', 3.0])
def test_invalid_paid_slot_is_refused_at_the_api_type_boundary(rank):
    with pytest.raises(ValidationError):
        CastAction(unit_id='hero', ability_id='spell', slot_level=rank)


@pytest.mark.parametrize('field,value', [
    ('spell_slots_3', -1), ('spell_slots_3', True), ('spell_slots_3_max', '2'),
    ('death_round', -1), ('death_round', 2.5), ('death_cause', 'invented'),
    ('flight_altitude_feet', -1), ('flight_altitude_feet', True),
    ('movement_mode', 'teleport'), ('sorcerous_restoration_used', 'false'),
])
def test_durable_structural_fields_reject_invalid_data(field, value):
    with pytest.raises(ValidationError):
        Unit(id='hero', name='Hero', kind='fighter', controller='player', position=Vec3(x=0, y=0), **{field: value})


def test_drop_is_typed_held_identity_and_flight_starts_structurally_grounded():
    with pytest.raises(ValidationError):
        DroppedHeldItem(item_id='weapon', held_slot='stash')
    with pytest.raises(ValidationError):
        DroppedHeldItem(item_id='', held_slot='main_hand')
    hero = Unit(id='hero', name='Hero', kind='fighter', controller='player', position=Vec3(x=0, y=0))
    assert hero.death_round is None and hero.movement_mode == 'ground' and hero.flight_altitude_feet == 0
    assert hero.spell_slots_3 == 0 and not hero.sorcerous_restoration_used
