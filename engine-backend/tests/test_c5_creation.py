"""TKT-85: Spell Descriptions → Creation, rules/SRD_CC_v5.2.pdf, p. 121; see NOTICE.

Adaptation: docs/c5-l4-l6-spell-adaptations.md (A3 — bounded catalog).
Covers:
- AC1: Size (5-ft Cube at L5, +5 ft/slot above 5), all 5 material durations, familiarity checks,
  and mixed-material shortest-duration rule.
- AC2: Spell Material component failure rule; exclusive transfer to another party member;
  WorldSnapshot reload without duplication; timed expiry removing the object even after transfer + reload.
- AC3: Eligible Wizard/Sorcerer selection/casting, cost & atomic rejection, and matrix structure.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.creation import (
    cast_creation,
    handle_action,
    tick_effects,
    transfer_created_object,
    use_as_spell_component,
    utility_actions,
)
from models import CharacterDraft, WorldSnapshot
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.spells_l4_l6.creation import (
    CAST_TIME_ROUNDS,
    CLASS_LIST_ENTRIES,
    MATERIAL_DURATION_ROUNDS,
    SPELL_ID,
    SPELL_SPEC,
    duration_rounds_for_materials,
    max_cube_feet,
)


def _party_world():
    wiz_rec = finalize_character(
        CharacterDraft(name="Lira", species_id="human", background_id="sage", class_id="wizard")
    )
    ftr_rec = finalize_character(
        CharacterDraft(name="Bram", species_id="human", background_id="soldier", class_id="fighter")
    )
    world = WorldSession(party=[wiz_rec, ftr_rec])
    units = world._resource_units()
    wiz, ftr = units[wiz_rec.id], units[ftr_rec.id]
    wiz.class_level = 11
    wiz.spell_slots_5 = 2
    wiz.spell_slots_5_max = 2
    wiz.spell_slots_6 = 1
    wiz.spell_slots_6_max = 1
    wiz.granted_abilities.append(SPELL_ID)
    return wiz_rec, ftr_rec, world, wiz, ftr


def test_auto_discovery_spec_materials_table_and_matrix_structure() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "creation"
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "illusion"
    assert SPELL_SPEC.srd_page == 121
    assert SPELL_SPEC.casting_time == "1 minute"
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["sorcerer", "wizard"]
    assert SPELL_ID in ABILITIES and ABILITIES[SPELL_ID].disabled_reason is not None
    # Exact Materials table (SRD p. 121)
    assert MATERIAL_DURATION_ROUNDS == {
        "vegetable_matter": 14400,    # 24 hours
        "stone_or_crystal": 7200,     # 12 hours
        "precious_metals": 600,       # 1 hour
        "gems": 100,                  # 10 minutes
        "adamantine_or_mithral": 10,  # 1 minute
    }
    assert max_cube_feet(5) == 5 and max_cube_feet(6) == 10
    assert duration_rounds_for_materials(("vegetable_matter", "gems")) == 100
    assert duration_rounds_for_materials(("stone_or_crystal", "adamantine_or_mithral")) == 10
    assert validate_structure(load_facts(), load_rows()) == []


def test_size_upcasting_familiarity_and_mixed_material_shortest_duration() -> None:
    _, _, world, wiz, _ = _party_world()
    start_round = world.elapsed_rounds

    # 10-ft Cube rejected at L5 atomically (keeps slot & clock untouched)
    with pytest.raises(ValueError, match="10-foot Cube"):
        cast_creation(world, wiz, "stone_bridge_span", slot_level=5)
    assert wiz.spell_slots_5 == 2 and world.elapsed_rounds == start_round

    # Familiarity check rejects unseen form or unseen material atomically
    with pytest.raises(ValueError, match="not seen the form"):
        cast_creation(world, wiz, "mithral_chain", slot_level=5, seen_forms={"hemp_rope"})
    with pytest.raises(ValueError, match="not seen required material"):
        cast_creation(world, wiz, "mithral_chain", slot_level=5, seen_forms={"mithral_chain"}, seen_materials={"vegetable_matter"})
    assert wiz.spell_slots_5 == 2

    # 10-ft Cube succeeds when upcast with L6 slot (12 hours = 7,200 rounds)
    span = cast_creation(world, wiz, "stone_bridge_span", slot_level=6, object_id="span-1")
    assert wiz.spell_slots_6 == 0 and wiz.spell_slots_5 == 2
    assert span["cube_feet"] == 10 and span["duration_rounds"] == 7200
    assert world.elapsed_rounds == start_round + CAST_TIME_ROUNDS

    # Mixed-material jeweled_box (vegetable_matter 24h + gems 10 min) uses shortest = 100 rounds!
    box = cast_creation(world, wiz, "jeweled_box", slot_level=5, object_id="box-1")
    assert wiz.spell_slots_5 == 1
    assert box["duration_rounds"] == 100


def test_spell_component_failure_and_expiry_after_transfer_and_reload() -> None:
    wiz_rec, ftr_rec, world, wiz, ftr = _party_world()
    # Create a diamond_prism (gems -> 10 min = 100 rounds)
    prism = cast_creation(world, wiz, "diamond_prism", slot_level=5, object_id="prism-1")
    assert prism["duration_rounds"] == 100

    # Using created object as another spell's Material component causes that spell to fail!
    comp_check = use_as_spell_component(wiz, "prism-1")
    assert comp_check["ok"] is False and comp_check["spell_failed"] is True
    assert use_as_spell_component(wiz, "real-diamond")["ok"] is True

    # Transfer exclusively to Fighter (removed from Wizard, present on Fighter — no duplication)
    transfer_created_object(wiz, ftr, "prism-1")
    assert "prism-1" not in wiz.spell_modifiers["created_objects"]
    assert "prism-1" in ftr.spell_modifiers["created_objects"]
    assert use_as_spell_component(ftr, "prism-1")["spell_failed"] is True

    # Save & reload WorldSnapshot -> still exclusively on Fighter
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[s.record for s in world.party_slots], snapshot=snap)
    runits = restored._resource_units()
    rwiz, rftr = runits[wiz_rec.id], runits[ftr_rec.id]
    assert "prism-1" not in rwiz.spell_modifiers.get("created_objects", {})
    assert "prism-1" in rftr.spell_modifiers["created_objects"]

    # Advance 100 rounds -> expiry removes the transferred object after reload!
    restored.elapsed_rounds += 100
    tick_effects(restored, 100)
    assert "prism-1" not in rftr.spell_modifiers["created_objects"]


def test_world_utility_actions_and_atomic_slot_rejection() -> None:
    _, _, world, wiz, _ = _party_world()
    actions = utility_actions(world, {wiz.id: wiz})
    assert len(actions) == 1 and actions[0].enabled is True
    assert handle_action(world, f"spell-w5:{SPELL_ID}:{wiz.id}:silver_key", spell_id=SPELL_ID, caster=wiz, target=None, units={wiz.id: wiz}) is True
    assert wiz.spell_slots_5 == 1
    assert any(obj["template_id"] == "silver_key" and obj["duration_rounds"] == 600 for obj in wiz.spell_modifiers["created_objects"].values())

    # Without L5/L6 slots, casting rejects cleanly
    wiz.spell_slots_5 = 0
    wiz.spell_slots_6 = 0
    with pytest.raises(ValueError, match="no eligible level"):
        cast_creation(world, wiz, "hemp_rope")


def test_live_world_do_action_catalog_selection_unknown_rejection_and_runtime_familiarity() -> None:
    """TKT-85 rework: selectable catalog submenu, unknown-template rejection, and runtime familiarity gating."""
    from adventure.world_spells_l4_l6.creation import record_creation_familiarity
    from models import WorldDoAction

    wiz_rec, _, world, wiz, _ = _party_world()
    start_round = world.elapsed_rounds

    # 1. Idle state exposes open action (no idle cancel); opening lists all catalog templates + cancel.
    idle_rows = [a for a in world._w5_l4_l6_utility_actions() if a.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert [a.id for a in idle_rows] == [f"spell-w5:{SPELL_ID}:{wiz.id}:open"]

    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:open"))
    open_rows = {
        a.id: a for a in world._w5_l4_l6_utility_actions() if a.id.startswith(f"spell-w5:{SPELL_ID}:")
    }
    assert f"spell-w5:{SPELL_ID}:{wiz.id}:cast:jeweled_box" in open_rows
    assert f"spell-w5:{SPELL_ID}:{wiz.id}:cast:stone_bridge_span" in open_rows
    assert f"spell-w5:{SPELL_ID}:{wiz.id}:cast:mithral_chain" in open_rows
    assert f"spell-w5:{SPELL_ID}:{wiz.id}:cancel" in open_rows
    # Exotic mithral_chain is disabled by runtime familiarity (not yet seen!).
    assert open_rows[f"spell-w5:{SPELL_ID}:{wiz.id}:cast:mithral_chain"].enabled is False
    assert "not seen" in (open_rows[f"spell-w5:{SPELL_ID}:{wiz.id}:cast:mithral_chain"].reason or "")

    # Cancel spends zero slots and zero time.
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:cancel"))
    assert wiz.spell_slots_5 == 2 and wiz.spell_slots_6 == 1 and world.elapsed_rounds == start_round

    # 2. Unknown template ID is rejected strictly (NEVER silently replaced with hemp_rope!).
    with pytest.raises(ValueError, match="Action is not available"):
        world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:cast:nonexistent_relic"))
    with pytest.raises(ValueError, match="Unknown Creation template: nonexistent_relic"):
        handle_action(
            world,
            f"spell-w5:{SPELL_ID}:{wiz.id}:cast:nonexistent_relic",
            spell_id=SPELL_ID,
            caster=wiz,
            target=None,
            units={wiz.id: wiz},
        )
    with pytest.raises(ValueError, match="Unknown Creation template: bogus_item"):
        handle_action(
            world,
            f"spell-w5:{SPELL_ID}:{wiz.id}:bogus_item",
            spell_id=SPELL_ID,
            caster=wiz,
            target=None,
            units={wiz.id: wiz},
        )
    assert wiz.spell_slots_5 == 2 and world.elapsed_rounds == start_round
    assert wiz.spell_modifiers.get("created_objects", {}) == {}

    # 3. Runtime familiarity blocks mithral_chain until the party encounters/carries mithral!
    with pytest.raises(ValueError, match="not seen"):
        cast_creation(world, wiz, "mithral_chain")
    assert wiz.spell_slots_5 == 2

    # Carrying a mithral item or recording familiarity unlocks mithral_chain across reload.
    record_creation_familiarity(world, forms={"mithral_chain"}, materials={"adamantine_or_mithral"})
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    reloaded = WorldSession(party=[s.record for s in world.party_slots], snapshot=snap)
    rwiz = reloaded._resource_units()[wiz_rec.id]
    reloaded.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{rwiz.id}:open"))
    reloaded_rows = {
        a.id: a for a in reloaded._w5_l4_l6_utility_actions() if a.id.startswith(f"spell-w5:{SPELL_ID}:")
    }
    assert reloaded_rows[f"spell-w5:{SPELL_ID}:{rwiz.id}:cast:mithral_chain"].enabled is True

    # Cast non-hemp_rope templates via live WorldDoAction: jeweled_box (L5, 100r) and mithral_chain (L5, 10r).
    reloaded.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{rwiz.id}:cast:jeweled_box"))
    assert rwiz.spell_slots_5 == 1
    assert any(
        o["template_id"] == "jeweled_box" and o["duration_rounds"] == 100
        for o in rwiz.spell_modifiers["created_objects"].values()
    )

    reloaded.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{rwiz.id}:open"))
    reloaded.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{rwiz.id}:cast:mithral_chain"))
    assert rwiz.spell_slots_5 == 0
    assert any(
        o["template_id"] == "mithral_chain" and o["duration_rounds"] == 10
        for o in rwiz.spell_modifiers["created_objects"].values()
    )

    # Strict familiarity override restricts runtime casts even for common templates.
    record_creation_familiarity(reloaded, forms={"hemp_rope"}, materials={"vegetable_matter"}, replace=True)
    with pytest.raises(ValueError, match="not seen the form"):
        cast_creation(reloaded, rwiz, "silver_key")
