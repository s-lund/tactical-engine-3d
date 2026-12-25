"""TKT-91: Spell Descriptions -> Planar Binding, rules/SRD_CC_v5.2.pdf, pp. 152-153; see NOTICE.

Also grounded in Casting a Spell -> Longer Casting Times, rules/SRD_CC_v5.2.pdf, p. 105.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A2 + A4).

Covers:
- AC1: Creature type validation (Celestial/Elemental/Fey/Fiend only), continuous 60 ft range
  throughout the 1-hour casting (including target leaving early with zero slot/GP spend),
  1,000+ GP consumed jewel cost, and Charisma saving throw via resolve_save + unit_spell_save_dc.
- AC2: Backend-supported service instructions (accompany/guard_location/deliver_message),
  hostile twist flag, post-completion reporting (same vs different plane), linked summoning
  duration extension, higher-slot duration scaling (L5 24h / L6 10d / L7 30d / L8 180d / L9 366d),
  WorldSnapshot save/reload persistence, and release on expiry.
- AC3: Eligible caster selection/casting via real WorldSession.apply(WorldDoAction) with
  verb='utility_spell', slot/GP rejection & cancellation, fail-closed combat ResolverEntry
  parity, and matrix structure validation.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.planar_binding import (
    begin_planar_binding,
    cancel_planar_binding,
    cast_planar_binding,
    complete_binding_service,
    complete_planar_binding,
    register_binding_target,
    set_binding_service,
    tick_effects,
    update_binding_target_position,
)
from game import GameSession, _hero
from game_ability_dispatch import C5_L4_L6_ABILITY_REGISTRY, DEFAULT_ABILITY_REGISTRY
from game_spells_l4_l6.planar_binding import apply_bound_companion_to_combat
from models import CastAction, CharacterDraft, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES, get_ability
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spells_l4_l6.planar_binding import (
    CASTING_TIME_ROUNDS,
    CLASS_LIST_ENTRIES,
    DURATION_DAYS_BY_SLOT,
    MATERIAL_COST_GP,
    ROUNDS_PER_DAY,
    SPELL_ID,
    SPELL_SPEC,
    BindingTarget,
    duration_rounds_for_slot,
)


def _cleric_world():
    record = finalize_character(
        CharacterDraft(
            name="Aurelia",
            species_id="human",
            background_id="acolyte",
            class_id="cleric",
        )
    )
    world = WorldSession(party=[record])
    caster = world._resource_units()[record.id]
    caster.class_level = 11
    caster.spell_slots_5 = 2
    caster.spell_slots_5_max = 2
    caster.spell_slots_6 = 1
    caster.spell_slots_6_max = 1
    caster.granted_abilities.append(SPELL_ID)
    return record, world, caster


def test_auto_discovery_spec_and_matrix_structure() -> None:
    from srd.c5_l4_l6_spells import L4_L6_EXPLORATION_SPELLS, L4_L6_SPELLS
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_ID in L4_L6_SPELLS
    assert SPELL_ID in L4_L6_EXPLORATION_SPELLS
    assert SPELL_ID in ABILITIES
    assert ABILITIES[SPELL_ID].disabled_reason is not None
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.material_cost_gp == MATERIAL_COST_GP
    assert SPELL_SPEC.material_consumed is True
    assert set(CLASS_LIST_ENTRIES[SPELL_ID]["classes"]) == {
        "bard",
        "cleric",
        "druid",
        "warlock",
        "wizard",
    }

    facts = load_facts()
    rows = load_rows()
    assert SPELL_ID in rows
    assert rows[SPELL_ID]["status"] == "implemented"
    errs = [e for e in validate_structure(facts, rows) if SPELL_ID in e]
    assert errs == []


def test_creature_type_material_cost_and_charisma_save() -> None:
    _, world, caster = _cleric_world()
    world.currency = 50000  # Plenty for 1,000 GP in GP or SP-scaled adventures

    # Non-eligible creature type (humanoid) rejected atomically with zero slot/GP spend
    register_binding_target(
        world,
        BindingTarget(target_id="bandit-1", name="River Bandit", creature_type="humanoid"),
    )
    cur_before = world.currency
    with pytest.raises(ValueError, match="celestial, elemental, fey, fiend"):
        cast_planar_binding(world, caster, "bandit-1", rng=ScriptedRng([1]))
    assert caster.spell_slots_5 == 2
    assert world.currency == cur_before

    # Insufficient 1,000 GP jewel cost rejected atomically with zero spend
    register_binding_target(
        world,
        BindingTarget(
            target_id="elem-1",
            name="Tide Elemental",
            creature_type="elemental",
            charisma_score=10,
            distance_feet=30.0,
        ),
    )
    world.currency = 500
    with pytest.raises(ValueError, match="1,000|1000|Requires"):
        cast_planar_binding(world, caster, "elem-1", rng=ScriptedRng([1]))
    assert caster.spell_slots_5 == 2
    assert world.currency == 500

    # Charisma save success: target resists, slot & 1,000 GP jewel consumed upon completion
    world.currency = 50000
    cur_before = world.currency
    binding, save = cast_planar_binding(world, caster, "elem-1", rng=ScriptedRng([20]))
    assert save.ability == "CHA"
    assert save.success is True
    assert binding is None
    assert caster.spell_slots_5 == 1
    assert world.currency < cur_before
    assert world.elapsed_rounds >= CASTING_TIME_ROUNDS

    # Charisma save failure: target is bound for 24h (L5 slot)
    cur_before = world.currency
    binding2, save2 = cast_planar_binding(world, caster, "elem-1", rng=ScriptedRng([1]))
    assert save2.ability == "CHA"
    assert save2.success is False
    assert binding2 is not None
    assert binding2["active"] is True
    assert binding2["creature_type"] == "elemental"
    assert binding2["duration_days"] == 1
    assert caster.spell_slots_5 == 0
    assert world.currency < cur_before


def test_target_leaves_early_or_cancelled_spends_zero_resources() -> None:
    """SRD p. 153 + Longer Casting Times (p. 105): leaving 60 ft range early or cancelling spends 0 slots/GP."""
    _, world, caster = _cleric_world()
    world.currency = 50000
    register_binding_target(
        world,
        BindingTarget(
            target_id="fiend-1",
            name="Imp Scout",
            creature_type="fiend",
            distance_feet=20.0,
            hostile=True,
        ),
    )

    # Start 1-hour casting; target flees beyond 60 ft before completion -> fails with ZERO spend
    begin_planar_binding(world, caster, "fiend-1", slot_level=5, service_id="guard_location")
    assert caster.spell_slots_5 == 2
    assert world.currency == 50000
    update_binding_target_position(world, "fiend-1", distance_feet=75.0)
    with pytest.raises(ValueError, match="60 feet"):
        complete_planar_binding(world, caster, rng=ScriptedRng([1]))
    assert caster.spell_slots_5 == 2
    assert world.currency == 50000
    assert "planar_binding_casting" not in world.equipment_state

    # Target returns to range; start casting and cancel before completion -> ZERO spend
    update_binding_target_position(world, "fiend-1", distance_feet=30.0)
    begin_planar_binding(world, caster, "fiend-1", slot_level=5)
    assert cancel_planar_binding(world, caster) is True
    assert caster.spell_slots_5 == 2
    assert world.currency == 50000

    # Target leaves the location entirely during casting -> fails with ZERO spend
    begin_planar_binding(world, caster, "fiend-1", slot_level=5)
    update_binding_target_position(world, "fiend-1", same_location=False)
    with pytest.raises(ValueError, match="left the location"):
        complete_planar_binding(world, caster, rng=ScriptedRng([1]))
    assert caster.spell_slots_5 == 2
    assert world.currency == 50000


def test_higher_slot_durations_linked_summon_and_service_reporting() -> None:
    """SRD p. 153: L5-L9 slot durations, linked summoning extension, hostile twist, and post-service reporting."""
    assert DURATION_DAYS_BY_SLOT == {5: 1, 6: 10, 7: 30, 8: 180, 9: 366}
    assert duration_rounds_for_slot(6) == 10 * ROUNDS_PER_DAY
    assert duration_rounds_for_slot(9) == 366 * ROUNDS_PER_DAY

    _, world, caster = _cleric_world()
    world.currency = 50000
    register_binding_target(
        world,
        BindingTarget(
            target_id="fey-1",
            name="Summoned Dryad",
            creature_type="fey",
            charisma_score=10,
            distance_feet=15.0,
            hostile=True,
            summoning_spell="conjure_fey",
            summon_expires_round=600,  # Originally 1 hour
            plane="material",
        ),
    )

    # Cast at L6 -> 10 days (144,000 rounds), extending conjure_fey duration to match
    binding, save = cast_planar_binding(
        world,
        caster,
        "fey-1",
        slot_level=6,
        service_id="deliver_message",
        rng=ScriptedRng([1]),
    )
    assert not save.success and binding is not None
    assert binding["slot_level"] == 6
    assert binding["duration_days"] == 10
    assert binding["duration_rounds"] == 10 * ROUNDS_PER_DAY
    assert binding["hostile_twist"] is True
    assert binding["extended_summon_spell"] == "conjure_fey"
    assert binding["extended_summon_expires_round"] == binding["expires_round"]
    assert world.equipment_state["planar_binding_targets"]["fey-1"]["summon_expires_round"] == binding["expires_round"]

    # Invalid service instruction rejected cleanly
    with pytest.raises(ValueError, match="Unsupported Planar Binding service"):
        set_binding_service(world, caster, binding["binding_id"], "conquer_world")

    # Service completion on same plane -> reporting_to_caster; on different plane -> waiting_at_binding_site
    complete_binding_service(world, caster, binding["binding_id"], caster_plane="material")
    assert binding["state"] == "reporting_to_caster"
    complete_binding_service(world, caster, binding["binding_id"], caster_plane="ethereal")
    assert binding["state"] == "waiting_at_binding_site"


def test_world_do_action_e2e_reload_expiry_and_combat_carryover() -> None:
    """Real WorldSession.apply(WorldDoAction) flow -> WorldSnapshot reload -> combat carryover -> clock expiry."""
    record, world, caster = _cleric_world()
    world.rng = ScriptedRng([1])  # Deterministic failed CHA save on WorldDoAction cast
    world.currency = 50000
    register_binding_target(
        world,
        BindingTarget(
            target_id="cel-1",
            name="Lesser Deva",
            creature_type="celestial",
            charisma_score=10,
            distance_feet=25.0,
            summoning_spell="summon_celestial",
            summon_expires_round=600,
        ),
    )

    # All emitted Planar Binding actions use verb="utility_spell" and expose begin -> complete/cancel
    rows = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert rows and all(r.verb == "utility_spell" for r in rows)
    l6_begin = f"spell-w5:{SPELL_ID}:{caster.id}:begin:cel-1:6:accompany"
    assert any(r.id == l6_begin and r.enabled for r in rows)

    # Begin + Complete at L6 via real WorldDoAction
    world.apply(WorldDoAction(action_id=l6_begin))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{caster.id}:complete"))
    assert caster.spell_slots_6 == 0
    bindings = world.equipment_state["planar_bindings"]
    assert len(bindings) == 1
    bid = next(iter(bindings))
    assert bindings[bid]["duration_days"] == 10
    assert bindings[bid]["service_id"] == "accompany"

    # Switch service instruction via real WorldDoAction, then switch back to accompany
    svc_rows = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert svc_rows and all(r.verb == "utility_spell" for r in svc_rows)
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{caster.id}:service:{bid}:guard_location"))
    assert bindings[bid]["service_id"] == "guard_location"
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{caster.id}:service:{bid}:accompany"))
    assert bindings[bid]["service_id"] == "accompany"

    # Save + reload WorldSnapshot -> zero duplication, intact expiry & extended summon duration
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    rbindings = restored.equipment_state["planar_bindings"]
    assert list(rbindings.keys()) == [bid]
    assert rbindings[bid]["active"] is True
    assert rbindings[bid]["extended_summon_expires_round"] == rbindings[bid]["expires_round"]

    # Active 'accompany' binding carries into combat without duplication
    combat = GameSession()
    added_first = apply_bound_companion_to_combat(restored, combat)
    added_second = apply_bound_companion_to_combat(restored, combat)
    assert added_first == [f"planar_bound:{bid}"]
    assert added_second == []
    assert f"planar_bound:{bid}" in combat.units

    # Advance single campaign clock past 10 days -> tick_effects releases the binding cleanly
    restored.elapsed_rounds = rbindings[bid]["expires_round"]
    tick_effects(restored, 1)
    assert rbindings[bid]["active"] is False
    assert rbindings[bid]["state"] == "released"
    assert rbindings[bid]["release_reason"] == "duration_expired"


def test_combat_registry_parity_and_fail_closed_combat_rejection() -> None:
    """Planar Binding maps to an explicit combat ResolverEntry that fails closed with zero spend."""
    ability = get_ability(SPELL_ID)
    entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
    sub_entry = C5_L4_L6_ABILITY_REGISTRY.lookup(ability, phase="mixin")
    assert entry is not None and not entry.is_batch
    assert entry.name == "c5_l4_l6:planar_binding"
    assert entry.group == "c5_l4_l6"
    assert sub_entry is not None and sub_entry.name == entry.name

    session = GameSession()
    cleric = _hero("cleric-1", "Aurelia", "cleric", (2, 2), "E")
    cleric.class_level = 9
    cleric.spell_slots_5 = 2
    cleric.spell_slots_5_max = 2
    cleric.granted_abilities.append(SPELL_ID)
    gob = _hero("gob-1", "Goblin", "goblin_spear", (5, 2), "W")
    gob.controller = "ai"
    session.units = {cleric.id: cleric, gob.id: gob}
    session.turn_order = [cleric.id, gob.id]
    session.active_index = 0
    session.selected_unit_id = cleric.id
    session.phase = "combat"

    with pytest.raises(ValueError, match="(?i)1-hour|outside combat|Planar Binding"):
        session.apply(CastAction(unit_id=cleric.id, ability_id=SPELL_ID, target_id=gob.id))
    assert cleric.spell_slots_5 == 2
    assert cleric.action_available is True


def test_runtime_target_discovery_begin_cancel_and_start_combat_carryover() -> None:
    """Rework regression: normal Cleric discovers runtime targets without register_binding_target, cancels cleanly, and deploys into _start_combat."""
    record, world, caster = _cleric_world()
    world.rng = ScriptedRng([1])
    world.currency = 50000

    # 1) With no eligible extraplanar creature present, drawer still surfaces an informative disabled row
    empty_rows = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert len(empty_rows) == 1
    assert empty_rows[0].verb == "utility_spell" and empty_rows[0].enabled is False
    assert "Celestial, Elemental, Fey, or Fiend" in (empty_rows[0].reason or "")

    # 2) Without calling register_binding_target(), an active Celestial Find Steed is auto-discovered
    caster.spell_modifiers["find_steed"] = {
        "active": True,
        "name": "Radiant Charger",
        "creature_type": "celestial",
    }
    steed_tid = f"steed_{caster.id}"
    rows = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert all(r.verb == "utility_spell" for r in rows)
    begin_id = f"spell-w5:{SPELL_ID}:{caster.id}:begin:{steed_tid}:5:accompany"
    assert any(r.id == begin_id and r.enabled for r in rows)

    # 3) Begin -> Cancel spends ZERO slots, ZERO GP, ZERO rounds
    cur_before = world.currency
    rounds_before = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=begin_id))
    pending_rows = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert any(r.id == f"spell-w5:{SPELL_ID}:{caster.id}:complete" and r.enabled for r in pending_rows)
    assert any(r.id == f"spell-w5:{SPELL_ID}:{caster.id}:cancel" and r.enabled for r in pending_rows)
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{caster.id}:cancel"))
    assert caster.spell_slots_5 == 2
    assert world.currency == cur_before
    assert world.elapsed_rounds == rounds_before

    # 4) Begin -> Complete binds the steed via real 1,000 GP spend + CHA save
    world.apply(WorldDoAction(action_id=begin_id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{caster.id}:complete"))
    assert caster.spell_slots_5 == 1
    assert world.currency < cur_before
    bindings = world.equipment_state["planar_bindings"]
    assert len(bindings) == 1
    bid = next(iter(bindings))

    # 5) Reload WorldSnapshot -> enter live WorldSession._start_combat -> bound companion deploys automatically!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    enc = restored.ir.encounters[0]
    restored._start_combat(enc)
    assert f"planar_bound:{bid}" in restored.game.units
    assert restored.game.units[f"planar_bound:{bid}"].controller == "player"
