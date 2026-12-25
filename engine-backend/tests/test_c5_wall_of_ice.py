"""Wizard Spell List and Spell Descriptions → Wall of Ice, rules/SRD_CC_v5.2.pdf pp. 172–173."""
import pytest

from game_spells_l4_l6.wall_of_ice import damage_section, on_turn_start, on_unit_moved, solid, walls
from game_movement import compute_move_layers
from los import cover_between
from l4_closeout_support import FixedRandom, drain, enter_fight, learned_world, restore, save, start_turn, step
from models import CastAction, Vec2
from srd.spells_l4_l6.wall_of_ice import ID, STRIKE


def encounter():
    world, cid, ally = learned_world("wizard", ID, 11, 11)
    enter_fight(world, cid)
    return world, cid, ally


def cast(world, cid, x=4, y=4, ability=ID):
    return world.apply(CastAction(unit_id=cid, ability_id=ability, target=Vec2(x=x, y=y), confirm=True))


def test_select_cast_push_and_cancel():
    w, cid, _ = encounter()
    assert ID in w.game.units[cid].granted_abilities
    with pytest.raises(ValueError):
        cast(w, cid, -1)
    first = step(w, cast(w, cid), ["ew"])
    assert "push" in first.pending_decision.detail
    step(w, first, ["skip"])
    assert w.game.units[cid].action_available and w.game.units[cid].spell_slots_6 == 1
    assert not walls(w.game)
    drain(w, cast(w, cid), ["ew", "south"])
    caster, area = walls(w.game)[0]
    assert caster.spell_slots_6 == 0 and not caster.action_available
    assert len(area.meta["sections"]) == 10 and len(solid(area)) == 8
    assert w.game.units["dog-2"].position.y == 5
    assert w.game.units["dog-2"].hp == 170


@pytest.mark.parametrize("shape", ["globe1", "dome2", "dome1", "globe2", "ns"])
def test_shapes(shape):
    w, cid, _ = encounter()
    drain(w, cast(w, cid, 3, 2), [shape, "outside", "west"])
    area = walls(w.game)[0][1]
    assert area.meta["shape"] == shape
    assert len(area.tiles) == (16 if shape.endswith("2") else 8)
    assert all(not solid(area).intersection(u.occupied_cells()) for u in w.game.units.values())


def test_section_reload_and_crossing():
    w, cid, ally = encounter()
    drain(w, cast(w, cid), ["ew", "north"])
    area = walls(w.game)[0][1]
    assert cover_between(w.game.units[cid], w.game.units["dog-3"], w.game.units.values()) == "total"
    for kind in ("poison", "psychic", "cold"):
        assert not damage_section(area, area.meta["sections"][0], 50, kind)
    w.game.rng = FixedRandom(16)
    start_turn(w, cid)
    drain(w, cast(w, cid, 2, 4, STRIKE), ["fire_bolt"])
    assert (2, 4) not in solid(walls(w.game)[0][1])
    assert (0, 4) in solid(walls(w.game)[0][1])
    g = w.game
    target = g.units[ally]
    assert cover_between(g.units[cid], g.units["dog-3"], g.units.values()) != "total"
    blocked = compute_move_layers(g, target)[0]
    assert (2, 4) not in blocked and (0, 4) in blocked
    target.hp = target.hp_max = 100
    g.rng = FixedRandom(1)
    g._apply_walk(target, [(3, 5), (3, 4), (2, 4), (1, 3)], ["N", "W", "NW"], 3)
    assert target.hp == 85
    on_turn_start(g, target)
    g._apply_walk(target, [(1, 3), (2, 4)], ["SE"], 1)
    assert target.hp == 70
    g._end_concentration(cid)
    assert not walls(g) and STRIKE not in target.spell_modifiers
    assert (0, 4) not in compute_move_layers(g, target)[0]
    on_unit_moved(g, target)
    assert target.hp == 70
    w._finish_combat()
    reloaded = restore(*save(w))._resource_units()[cid]
    assert reloaded.spell_slots_6 == 0 and ID in reloaded.granted_abilities


def test_stacked_sections_weapon_and_cancel():
    w, cid, _ = encounter()
    drain(w, cast(w, cid), ["ew", "north"])
    w.game.rng = FixedRandom(16)
    start_turn(w, cid)
    drain(w, cast(w, cid, 2, 4, STRIKE), ["skip"])
    assert w.game.units[cid].action_available
    drain(w, cast(w, cid, 2, 4, STRIKE), ["weapon"])
    sections = walls(w.game)[0][1].meta["sections"]
    assert 0 < sections[1]["hp"] < 30 and sections[5]["hp"] == 30
    assert not w.game.units[cid].action_available
    start_turn(w, cid)
    drain(w, cast(w, cid, 2, 4, STRIKE), ["fire_bolt_10"])
    area = walls(w.game)[0][1]
    assert area.meta["sections"][5]["hp"] == 0 and (2, 4) in solid(area)
    assert not area.meta["breaches"]


def test_independent_sides_and_half_damage():
    w, cid, ally = encounter()
    w.game.rng = FixedRandom(20)
    state = step(w, cast(w, cid, 3, 2), ["ns"])
    state = step(w, state, ["east"])
    state = step(w, state, ["west"])
    drain(w, state, ["west"])
    assert w.game.units["dog-1"].position.x == 2
    assert w.game.units["dog-3"].position.x == 2
    assert w.game.units["dog-1"].hp == 185
    assert w.game.units[ally].position.x == 4


def test_empty_wall_expires_and_void_is_rejected():
    w, cid, _ = encounter()
    w.game.void_tiles.add((0, 0))
    with pytest.raises(ValueError):
        cast(w, cid, 0, 0)
    assert w.game.units[cid].spell_slots_6 == 1
    drain(w, cast(w, cid, 4, 6), ["ew"])
    caster, area = walls(w.game)[0]
    assert caster.concentration_rounds_left == 100
    assert len(solid(area)) == 8
    caster.concentration_rounds_left = 1
    w.game._tick_concentration("player", unit_id=cid)
    assert not walls(w.game)
    assert all(STRIKE not in u.spell_modifiers for u in w.game.units.values())
