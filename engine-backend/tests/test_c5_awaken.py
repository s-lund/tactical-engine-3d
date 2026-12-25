"""TKT-81: Spell Descriptions → Awaken, rules/SRD_CC_v5.2.pdf, pp. 111–112; see NOTICE.

Adaptation: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
Covers:
- AC1: Eligible Beast, Plant creature, and natural plant (Shrub / Tree) paths; INT <= 3 and
  Huge-or-smaller limits; 8-hour casting time (combat-restricted); consumed 1,000+ GP agate.
- AC2: Permanent awakened traits (INT 10, caster language, Plant stats) survive WorldSnapshot
  reload; both 30-day timed expiry and damage by caster/allies end Charmed WITHOUT undoing awakening.
- AC3: Eligible Druid/Bard selection/casting, slot cost & atomic rejection, and matrix structure.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.awaken import (
    add_agate_component,
    cast_awaken,
    damage_awakened_creature,
    handle_action,
    register_awaken_target,
    tick_effects,
    utility_actions,
)
from models import CharacterDraft, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.spells_l4_l6.awaken import (
    CAST_TIME_ROUNDS,
    CHARM_DURATION_ROUNDS,
    CLASS_LIST_ENTRIES,
    SPELL_ID,
    SPELL_SPEC,
    AwakenTarget,
)


def _druid_world():
    record = finalize_character(
        CharacterDraft(
            name="Sylva",
            species_id="human",
            background_id="sage",
            class_id="druid",
        )
    )
    world = WorldSession(party=[record])
    druid = world._resource_units()[record.id]
    druid.class_level = 9
    druid.spell_slots_5 = 2
    druid.spell_slots_5_max = 2
    druid.languages = ["common", "druidic", "sylvan"]
    druid.granted_abilities.append(SPELL_ID)
    return record, world, druid


def test_auto_discovery_spec_and_matrix_structure() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "awaken"
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "transmutation"
    assert SPELL_SPEC.srd_page == 111
    assert SPELL_SPEC.casting_time == "8 hours"
    assert SPELL_SPEC.material_cost_gp == 1000
    assert SPELL_SPEC.material_consumed is True
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["bard", "druid"]
    assert SPELL_ID in ABILITIES
    assert ABILITIES[SPELL_ID].disabled_reason is not None  # combat-restricted (8h)
    assert validate_structure(load_facts(), load_rows()) == []


def test_beast_plant_and_natural_plant_paths_plus_int_size_and_agate_limits() -> None:
    _, world, druid = _druid_world()
    start_round = world.elapsed_rounds

    # Missing agate or cheap agate (<1000 GP) rejects atomically
    add_agate_component(druid, 999)
    with pytest.raises(ValueError, match="1,000"):
        cast_awaken(world, druid, AwakenTarget("wolf-1", "Wolf", "beast", "medium", 3))
    assert druid.spell_slots_5 == 2 and world.elapsed_rounds == start_round

    # Add valid 1,000 GP agate; invalid creature type, INT > 3, Gargantuan size, unknown language reject atomically
    add_agate_component(druid, 1000)
    for bad_target, lang, msg in (
        (AwakenTarget("h1", "Bandit", "humanoid", "medium", 3), "common", "Beast or Plant"),
        (AwakenTarget("b1", "Smart Ape", "beast", "medium", 6), "common", "Intelligence 3 or less"),
        (AwakenTarget("g1", "Titan Whale", "beast", "gargantuan", 2), "common", "Huge or smaller"),
        (AwakenTarget("w1", "Wolf", "beast", "medium", 3), "infernal", "does not know"),
    ):
        with pytest.raises(ValueError, match=msg):
            cast_awaken(world, druid, bad_target, language=lang)
        assert druid.spell_slots_5 == 2
        assert 1000 in druid.spell_modifiers["awaken_agates"]["values_gp"]
        assert world.elapsed_rounds == start_round

    # 1) Eligible Beast (INT 3) -> consumes 1,000 GP agate, spends L5 slot, advances 8h (4,800 rounds)
    beast_rec = cast_awaken(world, druid, AwakenTarget("wolf-1", "Grey Wolf", "beast", "medium", 3), language="sylvan")
    assert druid.spell_slots_5 == 1
    assert 1000 not in druid.spell_modifiers["awaken_agates"]["values_gp"]
    assert world.elapsed_rounds == start_round + CAST_TIME_ROUNDS
    assert beast_rec["intelligence"] == 10 and beast_rec["language"] == "sylvan"
    assert beast_rec["charmed"] is True and beast_rec["creature_type"] == "beast"

    # 2) Eligible natural plant (Huge oak) -> becomes Awakened Tree Plant creature with human senses
    add_agate_component(druid, 1200)
    tree_rec = cast_awaken(world, druid, AwakenTarget("oak-1", "Old Oak", "natural_plant", "huge", None), language="common")
    assert tree_rec["creature_type"] == "plant"
    assert tree_rec["stat_block"] == "awakened_tree"
    assert tree_rec["human_senses"] is True and tree_rec["intelligence"] == 10
    assert druid.spell_slots_5 == 0

    # 3) Eligible Plant creature (INT 2) also works
    druid.spell_slots_5 = 1
    add_agate_component(druid, 1000)
    plant_rec = cast_awaken(world, druid, AwakenTarget("vine-1", "Blight", "plant", "small", 2), language="druidic")
    assert plant_rec["intelligence"] == 10 and plant_rec["language"] == "druidic"


def test_permanent_traits_language_reload_and_charm_expiry_without_undoing_awakening() -> None:
    record, world, druid = _druid_world()
    add_agate_component(druid, 1000)
    cast_awaken(world, druid, AwakenTarget("shrub-1", "Briar", "natural_plant", "small", None), language="sylvan")

    # Reload through WorldSnapshot -> awakened traits & Charmed clock survive intact
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    rdruid = restored._resource_units()[record.id]
    rec = rdruid.spell_modifiers["awakened_creatures"]["shrub-1"]
    assert rec["awakened"] is True and rec["intelligence"] == 10 and rec["language"] == "sylvan"
    assert rec["stat_block"] == "awakened_shrub" and rec["charmed"] is True

    # Advance 29 days -> still Charmed
    restored.elapsed_rounds += CHARM_DURATION_ROUNDS - 10
    tick_effects(restored, CHARM_DURATION_ROUNDS - 10)
    assert rdruid.spell_modifiers["awakened_creatures"]["shrub-1"]["charmed"] is True

    # Pass 30 days -> Charmed ends, attitude updates, permanent awakening remains intact!
    restored.elapsed_rounds += 10
    tick_effects(restored, 10)
    after = rdruid.spell_modifiers["awakened_creatures"]["shrub-1"]
    assert after["charmed"] is False
    assert after["charm_end_reason"] == "30_day_duration_expired"
    assert after["awakened"] is True and after["intelligence"] == 10 and after["language"] == "sylvan"


def test_damage_by_party_ends_charm_early_without_undoing_awakening() -> None:
    _, world, druid = _druid_world()
    add_agate_component(druid, 1000)
    cast_awaken(world, druid, AwakenTarget("bear-1", "Brown Bear", "beast", "large", 2), language="common")

    # Non-ally damage does not break caster's Charmed condition
    damage_awakened_creature(world, druid, "bear-1", by_caster_or_ally=False)
    assert druid.spell_modifiers["awakened_creatures"]["bear-1"]["charmed"] is True

    # Damage by caster or allies ends Charmed early & turns hostile, keeping INT 10 + language
    rec = damage_awakened_creature(world, druid, "bear-1", by_caster_or_ally=True)
    assert rec["charmed"] is False
    assert rec["attitude"] == "hostile"
    assert rec["charm_end_reason"] == "damaged_by_caster_or_ally"
    assert rec["awakened"] is True and rec["intelligence"] == 10 and rec["language"] == "common"


def test_world_utility_actions_and_slot_rejection() -> None:
    _, world, druid = _druid_world()
    # Without agate, acquire_agate and open actions are exposed (open disabled with 1,000 GP reason)
    actions = utility_actions(world, {druid.id: druid})
    assert all(a.verb == "utility_spell" for a in actions)
    open_action = next(a for a in actions if a.id == f"spell-w5:{SPELL_ID}:{druid.id}:open")
    assert open_action.enabled is False and "1,000" in (open_action.reason or "")

    add_agate_component(druid, 1000)
    actions2 = utility_actions(world, {druid.id: druid})
    open_action2 = next(a for a in actions2 if a.id == f"spell-w5:{SPELL_ID}:{druid.id}:open")
    assert open_action2.enabled is True
    assert handle_action(world, f"spell-w5:{SPELL_ID}:{druid.id}", spell_id=SPELL_ID, caster=druid, target=None, units={druid.id: druid}) is True
    assert druid.spell_slots_5 == 1

    # Without L5+ slots, casting rejects cleanly
    druid.spell_slots_5 = 0
    add_agate_component(druid, 1000)
    with pytest.raises(ValueError, match="no level 5\\+ spell slot"):
        cast_awaken(world, druid, AwakenTarget("w2", "Wolf", "beast", "medium", 3))


def test_world_do_action_acquire_agate_open_cancel_location_id_and_elapse(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rework regressions: real inventory agate acquisition, open/cancel submenu, distinct location_id keys, and session._elapse."""
    record, world, druid = _druid_world()
    world.currency = 50000  # Plenty for two 1,000 GP agates in GP or SP-scaled adventures

    elapse_calls: list[int] = []
    orig_elapse = world._elapse

    def _spy_elapse(rounds: int) -> None:
        elapse_calls.append(rounds)
        orig_elapse(rounds)

    monkeypatch.setattr(world, "_elapse", _spy_elapse)

    # 1) Acquire real agate into world.inventory via WorldDoAction
    cur_before = world.currency
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:acquire_agate"))
    assert world.currency < cur_before
    assert world.inventory.get("awaken_agate") == 1

    # 2) Open submenu -> Cancel spends ZERO slots, ZERO agates, ZERO rounds
    rounds_before = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:open"))
    submenu = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert all(r.verb == "utility_spell" for r in submenu)
    assert any(r.id == f"spell-w5:{SPELL_ID}:{druid.id}:cancel" and r.enabled for r in submenu)
    assert any(r.id == f"spell-w5:{SPELL_ID}:{druid.id}:cast:tree:sylvan" and r.enabled for r in submenu)
    assert any(r.id == f"spell-w5:{SPELL_ID}:{druid.id}:cast:shrub:druidic" and r.enabled for r in submenu)

    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:cancel"))
    assert druid.spell_slots_5 == 2
    assert world.inventory.get("awaken_agate") == 1
    assert world.elapsed_rounds == rounds_before
    assert elapse_calls == []

    # 3) Open + confirm Tree (Sylvan) at first location -> consumes world.inventory agate & calls _elapse(4800)
    loc_a = world.location_id
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:open"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:cast:tree:sylvan"))
    assert druid.spell_slots_5 == 1
    assert "awaken_agate" not in world.inventory
    assert elapse_calls == [CAST_TIME_ROUNDS]
    assert f"natural_plant:{loc_a}:tree" in druid.spell_modifiers["awakened_creatures"]
    rec_a = druid.spell_modifiers["awakened_creatures"][f"natural_plant:{loc_a}:tree"]
    assert rec_a["location_id"] == loc_a and rec_a["stat_block"] == "awakened_tree" and rec_a["language"] == "sylvan"

    # 4) Move to a real second location and awaken a Shrub (Druidic) -> preserves BOTH without overwriting!
    loc_b = next(loc.id for loc in world.ir.locations if loc.id != loc_a)
    world.location_id = loc_b
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:acquire_agate"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:open"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:cast:shrub:druidic"))
    assert druid.spell_slots_5 == 0
    assert elapse_calls == [CAST_TIME_ROUNDS, CAST_TIME_ROUNDS]
    awakened = druid.spell_modifiers["awakened_creatures"]
    assert f"natural_plant:{loc_a}:tree" in awakened
    assert f"natural_plant:{loc_b}:shrub" in awakened
    assert awakened[f"natural_plant:{loc_b}:shrub"]["location_id"] == loc_b
    assert awakened[f"natural_plant:{loc_b}:shrub"]["stat_block"] == "awakened_shrub"
    assert awakened[f"natural_plant:{loc_b}:shrub"]["language"] == "druidic"

    # 5) Reload WorldSnapshot -> both awakened plants persist cleanly!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    rdruid = restored._resource_units()[record.id]
    assert set(rdruid.spell_modifiers["awakened_creatures"].keys()) == {
        f"natural_plant:{loc_a}:tree",
        f"natural_plant:{loc_b}:shrub",
    }

    # 6) Registered Beast target at current location also appears in submenu
    register_awaken_target(world, AwakenTarget("wolf-9", "Timber Wolf", "beast", "medium", 3))
    druid.spell_slots_5 = 1
    add_agate_component(druid, 1000)
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{druid.id}:open"))
    target_rows = [r for r in world._w5_l4_l6_utility_actions() if ":cast:target:wolf-9:" in r.id]
    assert target_rows and all(r.verb == "utility_spell" and r.enabled for r in target_rows)
