"""Presentation must describe actual resource access rather than catalog membership."""
from adventure.advancement import preview
from adventure.resources import advance_level
from adventure.loader import load_hollowbeck
from adventure.world import WorldSession


def test_level_two_review_does_not_advertise_second_rank_spells():
    unit = WorldSession(ir=load_hollowbeck())._resource_units()['mage-1']
    view = preview(unit, 2, 300, 1, True)
    assert 'Mirror Image' not in view.gains
    assert not any('Arcane Lock' in line for line in view.limitations)
    advance_level(unit, 2)
    view = preview(unit, 3, 900, 1, True)
    assert 'Mirror Image' in view.gains
