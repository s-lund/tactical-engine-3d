"""Fabricate (Level 4 Transmutation, Wizard) — SRD 5.2 verification tests.

Canonical source: Spell Descriptions → Fabricate (p. 129),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A3, A4).
"""
from __future__ import annotations

from dataclasses import replace
import pytest

from adventure.resources import advance_level
from adventure.world import WorldSession
from models import CharacterDraft, ItemStack, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import L4_L6_EXPLORATION_SPELLS, L4_L6_SPELLS
from srd.character import finalize_character
from srd.spells_l4_l6.fabricate import (
    CLASS_LIST_ENTRIES,
    FABRICATE_CASTING_ROUNDS,
    FABRICATE_RECIPES,
    SPELL_SPEC,
    validate_fabricate_constraints,
)


def _wizard_world(*, tools: list[str] | None = None, carried: list[ItemStack] | None = None):
    record = finalize_character(
        CharacterDraft(
            name="Maren",
            species_id="human",
            background_id="sage",
            class_id="wizard",
        )
    )
    if tools:
        record.tools = list(dict.fromkeys([*record.tools, *tools]))
    if carried:
        record.carried = [*record.carried, *carried]
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    unit.subclass = "evoker"
    advance_level(unit, 7)
    unit.tools = list(record.tools)
    if "fabricate" not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, "fabricate"]
    unit.spell_slots_4 = max(1, unit.spell_slots_4)
    unit.spell_slots_4_max = max(1, unit.spell_slots_4_max)
    return world, unit, record


def test_fabricate_metadata_registration_and_matrix_structure():
    """Verify auto-discovered Spec, Wizard access, combat restriction, and matrix row."""
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "fabricate"
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.school == "transmutation"
    assert SPELL_SPEC.srd_page == 129
    assert SPELL_SPEC.range_feet == 120
    assert CLASS_LIST_ENTRIES["fabricate"]["classes"] == ["wizard"]
    assert "fabricate" in L4_L6_SPELLS
    assert "fabricate" in L4_L6_EXPLORATION_SPELLS
    assert "fabricate" in ABILITIES
    assert "10 minutes" in (ABILITIES["fabricate"].disabled_reason or "")
    rows = load_rows()
    assert rows["fabricate"]["status"] == "implemented"
    assert validate_structure(load_facts(), rows) == []


def test_fabricate_constraints_material_volume_visibility_craftsmanship_and_tools():
    """Spell Descriptions → Fabricate, rules/SRD_CC_v5.2.pdf p. 129."""
    bridge = FABRICATE_RECIPES["wooden_bridge"]
    stone = FABRICATE_RECIPES["stone_barricade"]
    sword = FABRICATE_RECIPES["iron_longsword"]

    # Valid non-mineral Large (8 connected 5-ft cubes) & mineral Medium (1 5-ft cube).
    assert validate_fabricate_constraints(bridge, caster_tools=[], available_qty=2, quality="fine") is None
    assert validate_fabricate_constraints(stone, caster_tools=[], available_qty=1, quality="poor") is None

    # Material mismatch rejected.
    assert "wood" in (validate_fabricate_constraints(bridge, caster_tools=[], available_qty=2, input_material="metal") or "")

    # Volume limits: non-mineral > 8 cubes rejected; mineral > 1 cube (Large metal/stone) rejected.
    assert "Large" in (validate_fabricate_constraints(bridge, caster_tools=[], available_qty=2, cubes_5ft=9) or "")
    assert "Medium" in (validate_fabricate_constraints(stone, caster_tools=[], available_qty=2, cubes_5ft=2) or "")
    assert "Medium" in (validate_fabricate_constraints(sword, caster_tools=["smiths_tools"], available_qty=2, cubes_5ft=2) or "")

    # Visibility & range constraints.
    assert "see" in (validate_fabricate_constraints(bridge, caster_tools=[], available_qty=2, can_see_material=False) or "")
    assert "see" in (validate_fabricate_constraints(bridge, caster_tools=[], available_qty=2, caster_blinded=True) or "")
    assert "120 feet" in (validate_fabricate_constraints(bridge, caster_tools=[], available_qty=2, distance_feet=125) or "")

    # Creatures & magic items forbidden.
    assert "creatures" in (validate_fabricate_constraints(bridge, caster_tools=[], available_qty=2, is_creature=True) or "")
    assert "magic items" in (validate_fabricate_constraints(bridge, caster_tools=[], available_qty=2, is_magic_item=True) or "")

    # Craftsmanship / Artisan's Tools proficiency required for weapons & armor.
    assert "Smiths Tools" in (validate_fabricate_constraints(sword, caster_tools=[], available_qty=2) or "")
    assert validate_fabricate_constraints(sword, caster_tools=["smiths_tools"], available_qty=2) is None

    # Insufficient quantity rejected.
    assert "Requires 2× Iron Ingot" in (validate_fabricate_constraints(sword, caster_tools=["smiths_tools"], available_qty=1) or "")


def test_fabricate_world_conversion_low_and_high_skill_spends_slot_and_clock():
    """Playable WorldSession route: valid low-skill and high-skill conversions consume inputs once."""
    world, wizard, record = _wizard_world(
        tools=["smiths_tools"],
        carried=[
            ItemStack(id="raw_hemp", name="Raw Hemp", qty=1),
            ItemStack(id="raw_iron_ingot", name="Iron Ingot", qty=3),
        ],
    )
    wizard.spell_slots_4 = 2
    wizard.spell_slots_4_max = 2
    actions = world.to_state().world.actions
    rope_action = next(a for a in actions if a.id == f"spell-w5:fabricate:{wizard.id}:hempen_rope")
    sword_action = next(a for a in actions if a.id == f"spell-w5:fabricate:{wizard.id}:iron_longsword")
    assert rope_action.enabled and sword_action.enabled

    round_before = world.elapsed_rounds
    world.equipment_state["fabricate_material_quality"] = {"raw_hemp": "fine"}
    world.apply(WorldDoAction(action_id=f"spell-w5:fabricate:{wizard.id}:hempen_rope"))
    assert wizard.spell_slots_4 == 1
    assert world.elapsed_rounds == round_before + FABRICATE_CASTING_ROUNDS
    carried_map = {item.id: item.qty for item in world.party_slots[0].record.carried}
    assert "raw_hemp" not in carried_map
    assert carried_map["rope"] == 1
    assert world.equipment_state["fabricated_objects"][-1]["quality"] == "fine"

    world.apply(WorldDoAction(action_id=f"spell-w5:fabricate:{wizard.id}:iron_longsword"))
    assert wizard.spell_slots_4 == 0
    assert world.elapsed_rounds == round_before + 2 * FABRICATE_CASTING_ROUNDS
    carried_map = {item.id: item.qty for item in world.party_slots[0].record.carried}
    assert carried_map["raw_iron_ingot"] == 1  # 3 - 2 consumed once
    assert carried_map["longsword"] == 1


def test_fabricate_cancel_and_rejections_preserve_slots_clock_and_inventory():
    """Rejected or cancelled Fabricate choices never spend slots, time, or raw materials."""
    world, wizard, _record = _wizard_world(
        tools=[],  # No smith's tools proficiency!
        carried=[ItemStack(id="raw_iron_ingot", name="Iron Ingot", qty=2)],
    )
    before_slots = wizard.spell_slots_4
    before_round = world.elapsed_rounds
    before_carried = [(i.id, i.qty) for i in world.party_slots[0].record.carried]

    # Explicit cancel spends nothing.
    world.apply(WorldDoAction(action_id=f"spell-w5:fabricate:{wizard.id}:cancel"))
    assert wizard.spell_slots_4 == before_slots
    assert world.elapsed_rounds == before_round
    assert [(i.id, i.qty) for i in world.party_slots[0].record.carried] == before_carried

    # Missing tool proficiency rejected before mutation (both via WorldDoAction and direct handler).
    from adventure.world_spells_l4_l6.fabricate import handle_action
    units = world._resource_units()
    with pytest.raises(ValueError):
        world.apply(WorldDoAction(action_id=f"spell-w5:fabricate:{wizard.id}:iron_longsword"))
    with pytest.raises(ValueError, match="Smiths Tools"):
        handle_action(world, f"spell-w5:fabricate:{wizard.id}:iron_longsword",
                      spell_id="fabricate", caster=wizard, target=None, units=units)

    # Forged recipe rejected before mutation.
    with pytest.raises(ValueError, match="Unknown Fabricate recipe"):
        handle_action(world, f"spell-w5:fabricate:{wizard.id}:vorpal_sword",
                      spell_id="fabricate", caster=wizard, target=None, units=units)

    # Blinded caster rejected before mutation.
    wizard.conditions.append("blinded")
    with pytest.raises(ValueError, match="see"):
        handle_action(world, f"spell-w5:fabricate:{wizard.id}:hempen_rope",
                      spell_id="fabricate", caster=wizard, target=None, units=units)
    wizard.conditions.remove("blinded")

    # Missing raw material rejected before mutation.
    with pytest.raises(ValueError, match="Raw Hemp"):
        handle_action(world, f"spell-w5:fabricate:{wizard.id}:hempen_rope",
                      spell_id="fabricate", caster=wizard, target=None, units=units)

    # Exhausted L4+ slots rejected before mutation.
    wizard.spell_slots_4 = 0
    with pytest.raises(ValueError, match="No level 4\\+ spell slots"):
        handle_action(world, f"spell-w5:fabricate:{wizard.id}:hempen_rope",
                      spell_id="fabricate", caster=wizard, target=None, units=units)

    assert world.elapsed_rounds == before_round
    assert [(i.id, i.qty) for i in world.party_slots[0].record.carried] == before_carried


def test_fabricate_reload_preserves_inventory_without_duplication():
    """TKT-71 AC2: converted inventory survives WorldSnapshot reload with no duplication."""
    world, wizard, record = _wizard_world(
        tools=[],
        carried=[ItemStack(id="raw_timber", name="Raw Timber", qty=3)],
    )
    world.apply(WorldDoAction(action_id=f"spell-w5:fabricate:{wizard.id}:wooden_bridge"))
    # Follow with a rejected attempt (only 1 timber left, bridge needs 2).
    with pytest.raises(ValueError):
        world.apply(WorldDoAction(action_id=f"spell-w5:fabricate:{wizard.id}:wooden_bridge"))

    saved = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[record], snapshot=saved)
    restored_unit = restored._resource_units()[record.id]
    carried_map = {item.id: item.qty for item in restored.party_slots[0].record.carried}
    assert carried_map["raw_timber"] == 1
    assert carried_map["wooden_bridge"] == 1
    assert sum(1 for item in restored.party_slots[0].record.carried if item.id == "wooden_bridge") == 1
    assert restored_unit.spell_slots_4 == 0
    assert restored.elapsed_rounds == world.elapsed_rounds
    assert len(restored.equipment_state.get("fabricated_objects", [])) == 1
