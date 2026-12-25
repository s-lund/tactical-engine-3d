"""W7 remaining equipment & typed SRD 5.2 trap rules.

Rules:
- Equipment → Armor / Armor Training / Donning and Doffing / Strength / Stealth (p92)
- Rules Glossary → Armor Training / Attack [Action] (Equipping and Unequipping Weapons) / Utilize (pp177, 191)
- Gameplay Toolbox → Traps (pp199–201)
Source: rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import random

import pytest

from adventure.catalog import load_adventure
from adventure.ir import Container, ContainerSolution, TrapIR
from adventure.world import WorldSession
from combat import hit_chance, resolve_unit_attack
from models import (
    CastAction,
    CharacterDraft,
    ConfirmDeploymentAction,
    HideAction,
    ItemStack,
    WorldDoAction,
)
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.components import FREE_HAND_CAST_REASON, component_block_reason
from srd.dice import Dice, ScriptedRng
from srd.saves import resolve_save
from srd.w7_equipment import (
    UNTRAINED_ARMOR_CAST_REASON,
    armor_warnings,
    unit_free_weapon_available,
    unit_stealth_disadvantage,
    unit_untrained_armor,
    unit_untrained_shield,
)


def _hero(
    class_id: str,
    *,
    name: str | None = None,
    species_id: str = "human",
    background_id: str = "soldier",
    record_id: str | None = None,
    scores: dict[str, int] | None = None,
):
    kwargs = dict(
        name=name or class_id.title(),
        species_id=species_id,
        background_id=background_id,
        class_id=class_id,
    )
    if scores is not None:
        kwargs["score_method"] = "standard"
        kwargs["scores"] = scores
    rec = finalize_character(CharacterDraft(**kwargs))
    if record_id is not None:
        rec.id = record_id
    return rec


def _start_dogs_combat(world: WorldSession, hero_first_id: str) -> None:
    world._start_combat(world.ir.encounter("encounter.dogs"))
    world.game.rng = ScriptedRng([20] + [1] * 40)
    if getattr(world.game, "deployment_pending", False):
        world.apply(ConfirmDeploymentAction())
    assert world.game.active_unit_id == hero_first_id


# ---------------------------------------------------------------------------
# 1. Untrained Armor, Untrained Shield, Heavy Armor STR 13 & Stealth Disadv
# ---------------------------------------------------------------------------


def test_untrained_armor_blocks_combat_and_exploration_spells_and_penalizes_str_dex_d20():
    wiz = _hero(
        "wizard",
        name="Mira",
        background_id="sage",
        record_id="000-mira",
        scores={
            "strength": 10,
            "dexterity": 14,
            "constitution": 12,
            "intelligence": 15,
            "wisdom": 13,
            "charisma": 8,
        },
    )
    wiz.carried.append(ItemStack(id="chain_mail", name="Chain Mail"))
    w = WorldSession(ir=load_adventure("drowned_mill"), party=[wiz], rng=random.Random(7))
    before_rounds = w.elapsed_rounds

    # Equipping untrained Chain Mail in exploration succeeds with 0 elapsed rounds (A3)
    # and projects AC 16, STR 13 speed penalty (-10 ft), Stealth disadv, and untrained penalties.
    w.apply(WorldDoAction(action_id=f"gear:equip:{wiz.id}:armor:chain_mail"))
    assert w.elapsed_rounds == before_rounds
    unit = w._resource_units()[wiz.id]
    assert unit.armor_class == 16
    assert unit.speed_feet == 20 and unit.movement_max == 4
    assert unit_untrained_armor(unit)
    assert unit_stealth_disadvantage(unit)
    warnings = armor_warnings(wiz)
    assert any("Untrained in Chain Mail" in msg for msg in warnings)
    assert any("STR 13" in msg for msg in warnings)
    assert any("Stealth" in msg for msg in warnings)

    # Combat spells (including Subtle Spell!) are blocked by untrained armor.
    assert component_block_reason(unit, ABILITIES["fire_bolt"], [unit], subtle=False) == UNTRAINED_ARMOR_CAST_REASON
    assert component_block_reason(unit, ABILITIES["fire_bolt"], [unit], subtle=True) == UNTRAINED_ARMOR_CAST_REASON

    # Exploration utility/light spells are disabled with explicit untrained-armor reason.
    w4_actions = [a for a in w._available_actions() if a.id.startswith("spell-")]
    assert w4_actions and all(not a.enabled for a in w4_actions)
    assert all(a.reason == UNTRAINED_ARMOR_CAST_REASON for a in w4_actions)

    # STR and DEX saves have Disadvantage; INT/WIS/CON saves do not.
    dex_save = resolve_save(Dice(ScriptedRng([18, 4])), score=unit.dexterity, dc=15, ability="DEX", target=unit)
    assert dex_save.disadvantage and dex_save.d20 == 4
    str_save = resolve_save(Dice(ScriptedRng([19, 3])), score=unit.strength, dc=15, ability="STR", target=unit)
    assert str_save.disadvantage and str_save.d20 == 3
    wis_save = resolve_save(Dice(ScriptedRng([16])), score=unit.wisdom, dc=15, ability="WIS", target=unit)
    assert not wis_save.disadvantage and wis_save.d20 == 16

    # STR/DEX weapon attacks have Disadvantage.
    dummy = unit.model_copy(deep=True)
    dummy.id = "dummy"
    dummy.controller = "ai"
    dummy.armor_class = 14
    atk = resolve_unit_attack(unit, dummy, Dice(ScriptedRng([19, 2])), [unit, dummy])
    assert atk.disadvantage and atk.d20 == 2
    assert hit_chance(unit, dummy, [unit, dummy]) < 50

    # Exploration STR/DEX skill checks have Disadvantage; Perception (WIS) does not.
    w.dice = Dice(ScriptedRng([19, 3]))
    ath = w._roll_party_skill("athletics", 15)
    assert ath.disadvantage and ath.d20 == 3
    w.dice = Dice(ScriptedRng([17]))
    perc = w._roll_party_skill("perception", 15)
    assert not perc.disadvantage and perc.d20 == 17

    # Save / reload preserves untrained armor penalties and Speed reduction.
    restored = WorldSession(ir=w.ir, party=[wiz.model_copy(deep=True)], snapshot=w.snapshot())
    r_unit = restored._resource_units()[wiz.id]
    assert unit_untrained_armor(r_unit) and r_unit.speed_feet == 20 and r_unit.armor_class == 16

    # Doffing armor restores full speed and clears all untrained penalties.
    restored.apply(WorldDoAction(action_id=f"gear:equip:{wiz.id}:armor:-"))
    cleared = restored._resource_units()[wiz.id]
    assert not unit_untrained_armor(cleared)
    assert cleared.speed_feet == 30 and cleared.movement_max == 6
    assert component_block_reason(cleared, ABILITIES["fire_bolt"], [cleared]) is None


def test_untrained_shield_grants_no_ac_bonus_and_trained_heavy_armor_still_imposes_stealth_disadvantage():
    wiz = _hero("wizard", name="Tamsin", background_id="sage", record_id="000-tamsin")
    wiz.carried.append(ItemStack(id="shield", name="Shield"))
    ftr = _hero("fighter", name="Bram", background_id="soldier", record_id="001-bram")
    w = WorldSession(ir=load_adventure("drowned_mill"), party=[wiz, ftr], rng=random.Random(7))

    base_wiz_ac = w._resource_units()[wiz.id].armor_class
    w.apply(WorldDoAction(action_id=f"gear:equip:{wiz.id}:off_hand:shield:0"))
    wiz_unit = w._resource_units()[wiz.id]
    assert unit_untrained_shield(wiz_unit)
    assert wiz_unit.armor_class == base_wiz_ac  # SRD p92/p177: no +2 AC without Shield training!

    # Fighter (STR 15) in trained Chain Mail keeps 30 ft Speed and NO untrained penalty,
    # yet still suffers Stealth Disadvantage in both exploration and combat Hide.
    ftr_unit = w._resource_units()[ftr.id]
    assert ftr_unit.speed_feet == 30
    assert not unit_untrained_armor(ftr_unit)
    assert unit_stealth_disadvantage(ftr_unit)

    w_ftr = WorldSession(ir=load_adventure("drowned_mill"), party=[ftr], rng=random.Random(7))
    w_ftr.dice = Dice(ScriptedRng([18, 2]))
    stealth = w_ftr._roll_party_skill("stealth", 15)
    assert stealth.disadvantage and stealth.d20 == 2

    # Initiative Disadvantage when wearing untrained armor (DEX check, SRD p92/p177).
    wiz.carried.append(ItemStack(id="leather", name="Leather Armor"))
    w_init = WorldSession(ir=load_adventure("drowned_mill"), party=[wiz], rng=random.Random(7))
    w_init.apply(WorldDoAction(action_id=f"gear:equip:{wiz.id}:armor:leather"))
    w_init._start_combat(w_init.ir.encounter("encounter.dogs"))
    w_init.game.rng = ScriptedRng([18, 4] + [10] * 20)
    w_init.apply(ConfirmDeploymentAction())
    assert w_init.game.initiative_rolls[wiz.id] == [18, 4]


def test_combat_armor_equip_blocked_with_srd_don_doff_timing():
    ftr = _hero("fighter", name="Bram", record_id="000-bram")
    ftr.carried.append(ItemStack(id="leather", name="Leather Armor"))
    w = WorldSession(ir=load_adventure("drowned_mill"), party=[ftr], rng=random.Random(7))
    _start_dogs_combat(w, ftr.id)

    with pytest.raises(ValueError, match=r"doffing Chain Mail takes 5 min.*donning Leather Armor takes 1 min"):
        w.apply(WorldDoAction(action_id=f"gear:equip:{ftr.id}:armor:leather"))


# ---------------------------------------------------------------------------
# 2. Combat Draw / Stow & Shield Don / Doff Economy (A1)
# ---------------------------------------------------------------------------


def test_combat_free_stow_enables_somatic_cast_and_second_weapon_interaction_spends_action():
    wiz = _hero("wizard", name="Mira", background_id="sage", record_id="000-mira")
    wiz.carried.append(ItemStack(id="dagger", name="Dagger"))
    w = WorldSession(ir=load_adventure("drowned_mill"), party=[wiz], rng=random.Random(7))
    # Dual-wielding two daggers occupies both hands (free_hands == 0).
    w.apply(WorldDoAction(action_id=f"gear:equip:{wiz.id}:main_hand:dagger:0"))
    w.apply(WorldDoAction(action_id=f"gear:equip:{wiz.id}:off_hand:dagger:0"))
    _start_dogs_combat(w, wiz.id)
    unit = w.game.units[wiz.id]
    assert unit.free_hands == 0
    assert component_block_reason(unit, ABILITIES["fire_bolt"], w.game.units.values()) == FREE_HAND_CAST_REASON
    assert unit_free_weapon_available(unit)

    # 1st weapon interaction on turn (stow main-hand dagger while off-hand dagger remains) is FREE
    # and MUST yield free_hands == 1 so Somatic/Material spells immediately unlock!
    w.apply(WorldDoAction(action_id=f"gear:stow:{wiz.id}:main_hand"))
    assert unit.action_available
    assert not unit_free_weapon_available(unit)
    assert unit.free_hands == 1
    assert component_block_reason(unit, ABILITIES["fire_bolt"], w.game.units.values()) is None

    # 2nd weapon interaction on the same turn (draw dagger back) spends the Action (Utilize).
    w.apply(WorldDoAction(action_id=f"gear:draw:{wiz.id}:main_hand:dagger"))
    assert not unit.action_available
    assert unit.free_hands == 0

    # A 3rd interaction with neither free interaction nor Action remaining is rejected.
    with pytest.raises(ValueError, match="available Action"):
        w.apply(WorldDoAction(action_id=f"gear:stow:{wiz.id}:off_hand"))


def test_combat_single_weapon_set_switch_is_free_while_shield_don_doff_spends_action():
    ftr = _hero("fighter", name="Bram", record_id="000-bram")
    ftr.carried.extend([ItemStack(id="longsword", name="Longsword"), ItemStack(id="shield", name="Shield")])
    w = WorldSession(ir=load_adventure("drowned_mill"), party=[ftr], rng=random.Random(7))
    # Set 0 = Empty hands; Set 1 = Longsword (single-weapon draw = 1 interaction, no shield).
    w.apply(WorldDoAction(action_id=f"gear:equip:{ftr.id}:main_hand:-:0"))
    w.apply(WorldDoAction(action_id=f"gear:equip:{ftr.id}:main_hand:longsword:1"))
    _start_dogs_combat(w, ftr.id)
    unit = w.game.units[ftr.id]
    assert w._gear_views()[0]["switch_cost"] == "free"

    # Switching Empty → Longsword uses the free weapon interaction (Action remains available!).
    w.apply(WorldDoAction(action_id=f"gear:switch:{ftr.id}:1"))
    assert unit.action_available
    assert unit.attack_name == "Longsword"
    assert not unit_free_weapon_available(unit)
    assert w._gear_views()[0]["switch_cost"] == "action"

    # Donning a Shield spends the Action (Utilize, SRD p92) and raises AC by +2.
    ac_before = unit.armor_class
    w.apply(WorldDoAction(action_id=f"gear:shield:{ftr.id}:don"))
    assert not unit.action_available
    assert unit.armor_class == ac_before + 2

    # Refresh Action on a new turn and doff Shield (Action, -2 AC).
    unit.action_available = True
    w.apply(WorldDoAction(action_id=f"gear:shield:{ftr.id}:doff"))
    assert not unit.action_available
    assert unit.armor_class == ac_before


# ---------------------------------------------------------------------------
# 3. Broader Typed SRD 5.2 Traps in WorldSession (A4)
# ---------------------------------------------------------------------------


def _trapped_world(traps: list[TrapIR] | None = None, container: Container | None = None, party=None) -> WorldSession:
    ir = load_adventure("drowned_mill").model_copy(deep=True)
    if traps:
        ir.traps = list(traps)
    if container is not None:
        ir.containers.append(container)
        ir.location(container.location).contains.append(container.id)
    if party is None:
        rogue = _hero("rogue", name="Sera", record_id="000-sera")
        wiz = _hero("wizard", name="Mira", background_id="sage", record_id="001-mira")
        cleric = _hero("cleric", name="Alden", background_id="acolyte", record_id="002-alden")
        party = [rogue, wiz, cleric]
    return WorldSession(ir=ir, party=party, rng=random.Random(11))


def test_poisoned_needle_container_trap_dwarf_resistance_and_knock_avoidance():
    needle = TrapIR(
        id="trap.lock_needle",
        kind="poisoned_needle",
        location="loc.mill_floor",
        label="strongbox poisoned needle",
        trigger="container",
        container_id="container.trapped_coffer",
    )
    coffer = Container(
        id="container.trapped_coffer",
        location="loc.mill_floor",
        locked=True,
        solutions=[
            ContainerSolution(method="pick"),
            ContainerSolution(method="key", requires_item="item.strongbox_key"),
        ],
        contents=["item.silver_sixty"],
        trap_spec=needle,
    )
    dwarf = _hero("rogue", name="Dain", species_id="dwarf", record_id="000-dain")
    w = _trapped_world(container=coffer, party=[dwarf])
    w.location_id = "loc.mill_floor"

    # Find Traps senses the poisoned lock mechanism.
    assert "poisoned lock mechanism" in w._w4_find_traps_scan()

    # Search Perception DC 15 detects the needle; failed disarm triggers CON save DC 11.
    w.dice = Dice(ScriptedRng([20]))
    w.apply(WorldDoAction(action_id="trap-search:trap.lock_needle"))
    assert w._typed_trap_state("trap.lock_needle")["detected"]

    # Failed disarm -> triggers trap: 1d10=8 poison, Dwarf fails CON save (Adv: 2, 3),
    # Dwarf Poison Resistance halves 8 -> 4 damage, and applies Poisoned (600 rounds).
    hp_before = w.party_hp[dwarf.id][0]
    w.dice = Dice(ScriptedRng([1, 8, 2, 3]))
    w.apply(WorldDoAction(action_id="trap-disarm:trap.lock_needle:disarm"))
    assert w.party_hp[dwarf.id][0] == hp_before - 4
    assert "poisoned" in w._resource_units()[dwarf.id].conditions
    assert w._resource_units()[dwarf.id].timed_conditions.get("poisoned", 0) >= 590
    assert w._typed_trap_state("trap.lock_needle")["status"] == "inert"

    # Knock spell opens a poisoned-needle lock WITHOUT triggering the trap (SRD p201)!
    wiz = _hero("wizard", name="Mira", background_id="sage", record_id="001-mira")
    wiz.class_level = 3
    wiz.spell_selection.prepared.append("knock")
    w2 = _trapped_world(container=coffer, party=[wiz])
    w2.location_id = "loc.mill_floor"
    hp_wiz = w2.party_hp[wiz.id][0]
    w2.apply(WorldDoAction(action_id=f"spell-knock:container:{wiz.id}:container.trapped_coffer"))
    assert "container.trapped_coffer" in w2.opened
    assert w2.party_hp[wiz.id][0] == hp_wiz
    assert w2._typed_trap_state("trap.lock_needle")["triggers"] == 0


def test_falling_net_and_spiked_pit_route_traps_block_travel_until_escaped_and_persist():
    net_trap = TrapIR(
        id="trap.stair_net",
        kind="falling_net",
        location="loc.mill_floor",
        label="stairway falling net",
        trigger="route",
        route_to="loc.grain_store",
    )
    w = _trapped_world(traps=[net_trap])
    w.location_id = "loc.mill_floor"

    # Crossing without searching triggers Falling Net; failed DEX DC 10 restrains point hero & blocks travel.
    w.dice = Dice(ScriptedRng([1]))
    w.apply(WorldDoAction(action_id="travel:loc.grain_store"))
    assert w.location_id == "loc.mill_floor"
    st = w._typed_trap_state("trap.stair_net")
    assert st["trapped_unit_id"] == "000-sera"
    assert "restrained" in w._resource_units()["000-sera"].conditions

    # Travel remains blocked while hero is trapped, even across save/reload.
    restored = WorldSession(ir=w.ir, party=[s.record.model_copy(deep=True) for s in w.party_slots], snapshot=w.snapshot())
    with pytest.raises(ValueError, match="Free the trapped"):
        restored._travel("loc.grain_store")

    # Cutting the net with a slashing weapon frees the hero cleanly.
    restored.party_slots[0].record.carried.append(ItemStack(id="scimitar", name="Scimitar"))
    restored.apply(WorldDoAction(action_id="trap-escape:trap.stair_net:cut"))
    assert restored._typed_trap_state("trap.stair_net")["trapped_unit_id"] is None
    assert "restrained" not in restored._resource_units()["000-sera"].conditions

    # Spiked Pit: Study Investigation DC 15 detects; crowbar/pry bar wedges lid shut;
    # otherwise stepping on it deals 1d6 bludgeoning + 2d8 piercing and traps hero until hauled out with rope.
    pit_trap = TrapIR(
        id="trap.hall_pit",
        kind="spiked_pit",
        location="loc.mill_floor",
        label="spiked trapdoor pit",
        trigger="route",
        route_to="loc.grain_store",
    )
    w_pit = _trapped_world(traps=[pit_trap])
    w_pit.location_id = "loc.mill_floor"
    hp0 = w_pit.party_hp["000-sera"][0]
    w_pit.dice = Dice(ScriptedRng([2, 2, 2]))  # 1d6=2 bludgeoning + 2d8=(2+2)=4 piercing -> 6 dmg
    w_pit.apply(WorldDoAction(action_id="travel:loc.grain_store"))
    assert w_pit.location_id == "loc.mill_floor"
    assert w_pit.party_hp["000-sera"][0] == max(0, hp0 - 6)
    assert w_pit._typed_trap_state("trap.hall_pit")["trapped_unit_id"] == "000-sera"
    w_pit.party_slots[1].record.carried.append(ItemStack(id="rope", name="Rope"))
    w_pit.apply(WorldDoAction(action_id="trap-escape:trap.hall_pit:climb"))
    assert w_pit._typed_trap_state("trap.hall_pit")["trapped_unit_id"] is None


def test_fire_casting_statue_detect_magic_rearm_and_poisoned_darts_three_shot_limit():
    statue = TrapIR(
        id="trap.fire_statue",
        kind="fire_casting_statue",
        location="loc.mill_floor",
        label="brass dragon statue",
        trigger="route",
        route_to="loc.grain_store",
    )
    w = _trapped_world(traps=[statue])
    w.location_id = "loc.mill_floor"

    # Detect Magic reveals Evocation aura on the armed Fire-Casting Statue (SRD p200).
    scan = w._w4_detect_magic_scan()
    assert any("Evocation" in line and "brass dragon statue" in line for line in scan)

    # First firing deals 2d10 Fire (half on save) and REARMS (stays 'armed').
    w.dice = Dice(ScriptedRng([5, 5, 20, 20, 20]))  # 10 fire -> all 3 save -> 5 dmg each
    w._trigger_typed_trap(statue)
    assert w._typed_trap_state("trap.fire_statue")["status"] == "armed"
    assert w._typed_trap_state("trap.fire_statue")["triggers"] == 1

    # Detect glyph (Perception DC 10) -> Study Arcana DC 15 -> Deface with sharp weapon disarms!
    w.dice = Dice(ScriptedRng([15]))
    w.apply(WorldDoAction(action_id="trap-search:trap.fire_statue"))
    w.dice = Dice(ScriptedRng([20]))
    w.apply(WorldDoAction(action_id="trap-study:trap.fire_statue"))
    w.apply(WorldDoAction(action_id="trap-disarm:trap.fire_statue:deface"))
    assert w._typed_trap_state("trap.fire_statue")["status"] == "disarmed"

    # Poisoned Darts (SRD p200): 1d3 darts x 1d6 Poison, 0 damage on DEX DC 13 save,
    # resets up to 3 triggers then goes inert.
    darts = TrapIR(
        id="trap.wall_darts",
        kind="poisoned_darts",
        location="loc.mill_floor",
        label="carved dart wall",
        trigger="route",
        route_to="loc.grain_store",
    )
    w_d = _trapped_world(traps=[darts])
    w_d.location_id = "loc.mill_floor"
    hp_all = dict(w_d.party_hp)
    for expected_count in (1, 2, 3):
        # All 3 heroes roll 20 on DEX save -> 0 damage (on_success == 'no_damage')!
        w_d.dice = Dice(ScriptedRng([2, 4, 4, 20, 20, 20]))
        w_d._trigger_typed_trap(darts)
        assert w_d._typed_trap_state("trap.wall_darts")["triggers"] == expected_count
        assert w_d.party_hp == hp_all
    assert w_d._typed_trap_state("trap.wall_darts")["status"] == "inert"

    # Collapsing Roof: Perception DC 11 detects; cutting tripwire disarms with no check required.
    roof = TrapIR(
        id="trap.weak_beams",
        kind="collapsing_roof",
        location="loc.mill_floor",
        label="rigged rafters",
        trigger="route",
        route_to="loc.grain_store",
    )
    w_r = _trapped_world(traps=[roof])
    w_r.location_id = "loc.mill_floor"
    w_r.dice = Dice(ScriptedRng([15]))
    w_r.apply(WorldDoAction(action_id="trap-search:trap.weak_beams"))
    w_r.apply(WorldDoAction(action_id="trap-disarm:trap.weak_beams:cut"))
    assert w_r._typed_trap_state("trap.weak_beams")["status"] == "disarmed"
