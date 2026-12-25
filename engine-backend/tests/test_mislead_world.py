"""Spell Descriptions → Mislead, rules/SRD_CC_v5.2.pdf p. 150."""

import pytest

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from models import SpellSelection, WorldDoAction
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.spell_access import grant_selection
from srd.spells_l4_l6.mislead import active_mislead_double


def _wizard():
    world = WorldSession(ir=load_adventure("drowned_mill"))
    caster = next(iter(world._resource_units().values()))
    caster.class_kit = "wizard"
    caster.class_level = 9
    caster.spell_selection = SpellSelection(spellbook=["mislead"], prepared=["mislead"])
    grant_selection(caster)
    set_spell_slots(caster, 5, 2)
    return world, caster, f"spell-w5:mislead:{caster.id}:"


def test_book_only_mislead_rejected():
    world, caster, prefix = _wizard()
    caster.spell_selection.prepared.clear()
    grant_selection(caster)
    assert not any(a.id.startswith(prefix) for a in world._w5_l4_l6_utility_actions())
    with pytest.raises(ValueError):
        world.apply(WorldDoAction(action_id=prefix + "cast"))
    assert get_spell_slots(caster, 5) == 2
    assert "mislead_state" not in world.equipment_state


def test_mislead_scout_uses_real_exit_and_world_clock():
    world, caster, prefix = _wizard()
    world.apply(WorldDoAction(action_id=prefix + "cast"))
    before = world.elapsed_rounds
    for action in ("cast", "scout:missing", "scout:loc.loft:spoof"):
        with pytest.raises(ValueError):
            world.apply(WorldDoAction(action_id=prefix + action))
    assert get_spell_slots(caster, 5) == 1
    assert world.elapsed_rounds == before
    visited = set(world.visited_locations)
    world.apply(WorldDoAction(action_id=prefix + "scout:loc.loft"))
    assert world.ir.location("loc.loft").description_seed in world.log[-1]
    assert world.visited_locations == visited
    assert world.location_id == "loc.mill_floor"
    assert world.elapsed_rounds == before + 1
    assert world.equipment_state["mislead_state"]["rounds_left"] == caster.concentration_rounds_left == 599
    world.apply(WorldDoAction(action_id=prefix + "end"))
    assert "mislead_state" not in world.equipment_state
    assert "invisible" not in caster.conditions
    assert not caster.concentrating_ability


def test_world_cast_breaks_only_invisibility_unless_it_replaces_concentration():
    world, caster, prefix = _wizard()
    caster.spell_selection.cantrips = ["light", "dancing_lights"]
    grant_selection(caster)
    world.apply(WorldDoAction(action_id=prefix + "cast"))
    world.apply(WorldDoAction(action_id=f"spell-light:cast:{caster.id}"))
    assert "invisible" not in caster.conditions
    assert caster.concentrating_ability == "mislead"
    assert not world.equipment_state["mislead_state"]["invisibility_active"]
    world.apply(WorldDoAction(action_id=f"spell-dlights:cast:{caster.id}"))
    assert caster.concentrating_ability == "dancing_lights"
    assert "mislead_state" not in world.equipment_state
    assert "mislead" not in caster.conditions


@pytest.mark.parametrize("ended", [True, False])
def test_mislead_arena_exit_never_revives_ended_effects(ended):
    world, caster, prefix = _wizard()
    world.apply(WorldDoAction(action_id=prefix + "cast"))
    world._elapse(10)
    world._start_combat(world.ir.encounters[0])
    hero = world.game.units[caster.id]
    assert active_mislead_double(hero) is not None
    world.game._status_break_invisibility(hero)
    world.game._tick_concentration("player")
    if ended:
        world.game._end_concentration(hero.id)
    world._finish_combat()
    saved = world._resource_units()[caster.id]
    assert "invisible" not in saved.conditions
    assert not saved.area_effects
    if ended:
        assert "mislead_state" not in world.equipment_state
        return
    state = world.equipment_state["mislead_state"]
    assert state["rounds_left"] == saved.concentration_rounds_left == 589
    assert not state["invisibility_active"]
    world._start_combat(world.ir.encounters[0])
    reloaded = world.game.units[caster.id]
    assert "invisible" not in reloaded.conditions
    assert active_mislead_double(reloaded) is not None
