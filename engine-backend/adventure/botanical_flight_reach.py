"""Released absolute-flight extension of G1's footprint distance metric.

Range/reach use the reviewed minimum cell-pair maximum grid metric. Authored
supports/collision heights are separate from rules. Fly p133, Speed p188,
rules/SRD_CC_v5.2.pdf; see NOTICE. No source or movement is granted by distance.
"""
from adventure.botanical_geometry import footprint_cells, stand_height
from game_botanical_support_actions import scoped_physical_feet as _support_feet_reader


def physical_foot_height(geometry, actor):
    supported = _support_feet_reader(geometry, actor)
    if supported is not None:
        return supported
    if actor.movement_mode == 'ground':
        return stand_height(geometry, actor)
    if actor.movement_mode != 'flight':
        raise ValueError('Unknown measured movement mode.')
    altitude = actor.flight_altitude_feet
    if type(altitude) is not int or altitude <= 0 or altitude % 5:
        raise ValueError('Airborne feet require a positive measured absolute height.')
    supports = {(row.x, row.y): row.height_feet for row in geometry.surfaces}
    walls = {(row.x, row.y) for row in geometry.blocked_cells}
    cells = footprint_cells(actor)
    if cells & walls or not cells <= supports.keys():
        raise ValueError('The measured airborne footprint has no declared support.')
    feet = {supports[cell] for cell in cells}
    if len(feet) != 1 or altitude <= next(iter(feet)):
        raise ValueError('Airborne height must clear the full uniform support.')
    return altitude


def footprint_distance_feet(geometry, a, b):
    vertical = abs(physical_foot_height(geometry, a) - physical_foot_height(geometry, b))
    return min(max(5 * abs(ax - bx), 5 * abs(ay - by), vertical)
        for ax, ay in footprint_cells(a) for bx, by in footprint_cells(b))
