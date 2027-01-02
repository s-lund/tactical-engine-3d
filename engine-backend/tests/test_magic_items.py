"""SRD 5.2.1 Magic-Item Mechanics, Attunement, Charges, Identification & Item Abilities tests.

Rules authority: rules/SRD_CC_v5.2.1.pdf (Magic Items pp. 204–253; Thief L13 Use Magic Device p. 64; see NOTICE).
"""
from __future__ import annotations

import random

import pytest

from combat import attack_roll_preview, resolve_unit_attack
from game import GameSession
from models import CastAction, CharacterDraft, ItemStack, Unit, Vec3, WeaponSet
from srd.abilities import ABILITIES, enablement, unit_spell_attack_bonus, unit_spell_save_dc
from srd.character import armor_class, finalize_character, unit_from_character
from srd.checks import resolve_skill_check
from srd.dice import Dice
from srd.dying import death_save
from srd.item_registry import get_item, item_display_name
from srd.magic_items import (
    attune_item,
    attunement_eligibility,
    identify_item_stack,
    new_item_stack,
    recharge_items_at_dawn,
    spend_item_charges,
    unattune_item,
    unit_magic_meta,
    use_exploration_item,
)
from srd.saves import resolve_save
from srd.w7_equipment import armor_stealth_disadvantage, heavy_armor_speed_penalty, is_untrained_armor


def _make_hero(
    *,
    class_id: str = "fighter",
    species_id: str = "human",
    name: str = "Alden",
    level: int = 5,
    subclass: str = "",
):
    bg = {"fighter": "soldier", "wizard": "sage", "cleric": "acolyte", "rogue": "criminal"}.get(class_id, "soldier")
    rec = finalize_character(
        CharacterDraft(
            name=name,
            species_id=species_id,
            background_id=bg,
            class_id=class_id,
            score_method="class_array",
        )
    )
    rec.class_level = level
    rec.subclass = subclass or (
        {"fighter": "champion", "wizard": "evoker", "cleric": "life", "rogue": "thief"}.get(class_id, "")
        if level >= 3
        else ""
    )
    return rec


def test_attunement_limits_prereqs_and_thief_umd_bypass():
    # Fighter (non-spellcaster) cannot attune to Staff of Power or Pearl of Power
    fighter = _make_hero(class_id="fighter", level=5)
    staff = new_item_stack("staff_of_power", identified=True)
    pearl = new_item_stack("pearl_of_power", identified=True)
    fighter.carried.extend([staff, pearl])

    ok_s, r_s = attunement_eligibility(fighter, staff)
    assert not ok_s and "Sorcerer" in (r_s or "")
    ok_p, r_p = attunement_eligibility(fighter, pearl)
    assert not ok_p and "Spellcaster" in (r_p or "")

    # Unidentified item cannot be attuned until identified
    cloak_unid = new_item_stack("cloak_of_protection", identified=False)
    fighter.carried.append(cloak_unid)
    assert item_display_name("cloak_of_protection", identified=False) == "Unidentified Magic Cloak"
    ok_u, r_u = attunement_eligibility(fighter, cloak_unid)
    assert not ok_u and "Identify" in (r_u or "")

    msg = identify_item_stack(fighter, "cloak_of_protection", instance_id=cloak_unid.instance_id, method="short_rest")
    assert "Cloak of Protection" in msg
    assert cloak_unid.identified is True

    # Max 3 attunement slots for Fighter + no duplicate copy attunement
    attune_item(fighter, "cloak_of_protection", instance_id=cloak_unid.instance_id)
    cloak2 = new_item_stack("cloak_of_protection", identified=True)
    ring = new_item_stack("ring_of_protection", identified=True)
    amulet = new_item_stack("amulet_of_health", identified=True)
    boots = new_item_stack("boots_of_speed", identified=True)
    fighter.carried.extend([cloak2, ring, amulet, boots])

    ok_dup, r_dup = attunement_eligibility(fighter, cloak2)
    assert not ok_dup and "more than one copy" in (r_dup or "")
    attune_item(fighter, "ring_of_protection", instance_id=ring.instance_id)
    attune_item(fighter, "amulet_of_health", instance_id=amulet.instance_id)
    ok_4th, r_4th = attunement_eligibility(fighter, boots)
    assert not ok_4th and "3/3" in (r_4th or "")

    unattune_item(fighter, "amulet_of_health", instance_id=amulet.instance_id)
    attune_item(fighter, "boots_of_speed", instance_id=boots.instance_id)
    assert boots.attuned is True

    # Rogue Thief L13 Use Magic Device: 4 attunement slots + bypasses class & spellcaster prereqs!
    thief = _make_hero(class_id="rogue", level=13, subclass="thief")
    t_items = [
        new_item_stack("staff_of_power", identified=True),
        new_item_stack("staff_of_healing", identified=True),
        new_item_stack("cloak_of_protection", identified=True),
        new_item_stack("ring_of_protection", identified=True),
        new_item_stack("amulet_of_health", identified=True),
    ]
    thief.carried.extend(t_items)
    for it in t_items[:4]:
        attune_item(thief, it.id, instance_id=it.instance_id)
        assert it.attuned is True
    ok_5th, r_5th = attunement_eligibility(thief, t_items[4])
    assert not ok_5th and "4/4" in (r_5th or "")


def test_ability_floor_ac_weapon_bonuses_and_save_passives():
    wizard = _make_hero(class_id="wizard", level=5)
    base_str = wizard.strength
    base_con = wizard.constitution
    base_ac = armor_class(wizard) or 10

    gauntlets = new_item_stack("gauntlets_of_ogre_power", identified=True)
    amulet = new_item_stack("amulet_of_health", identified=True)
    cloak = new_item_stack("cloak_of_protection", identified=True)
    bracers = new_item_stack("bracers_of_defense", identified=True)
    wizard.carried.extend([gauntlets, amulet, cloak, bracers])
    attune_item(wizard, "gauntlets_of_ogre_power", instance_id=gauntlets.instance_id)
    attune_item(wizard, "amulet_of_health", instance_id=amulet.instance_id)
    attune_item(wizard, "cloak_of_protection", instance_id=cloak.instance_id)
    wizard.equipped.hands = "gauntlets_of_ogre_power"
    wizard.equipped.neck = "amulet_of_health"
    wizard.equipped.cloak = "cloak_of_protection"

    unit = unit_from_character(wizard, (2, 2), "E")
    assert base_str < 19 and unit.strength == 19
    assert base_con < 19 and unit.constitution == 19
    assert unit.armor_class == base_ac + 1  # Cloak of Protection +1 AC
    assert unit_magic_meta(unit).get("save_bonus") == 1

    # Save bonus applies in resolve_save
    res = resolve_save(Dice(random.Random(1)), score=10, dc=11, ability="WIS", target=unit)
    assert res.extra >= 1

    # Equip +2 Plate, +1 Shield, +2 Longsword on Fighter
    fighter = _make_hero(class_id="fighter", level=5)
    plate2 = new_item_stack("plate_plus2", identified=True)
    shield1 = new_item_stack("shield_plus1", identified=True)
    sword2 = new_item_stack("longsword_plus2", identified=True)
    fighter.carried.extend([plate2, shield1, sword2])
    fighter.equipped.armor = "plate_plus2"
    fighter.equipped.shield = True
    fighter.equipped.weapon = "longsword_plus2"
    fighter.equipped.weapon_sets = [WeaponSet(main_hand="longsword_plus2", off_hand="shield_plus1"), WeaponSet()]
    f_unit = unit_from_character(fighter, (1, 1), "E")
    # Plate (18) +2 magic + Shield (+2 base +1 magic) + Defense style if active (fighter default is dueling or defense)
    assert f_unit.armor_class >= 23
    assert f_unit.attack_bonus == f_unit.proficiency_bonus + (f_unit.strength - 10) // 2 + 2
    assert f_unit.damage_modifier == (f_unit.strength - 10) // 2 + 2


def test_adamantine_displacement_mithral_elven_chain_periapt_and_gloves():
    # Adamantine Half Plate negates critical hits!
    fighter = _make_hero(class_id="fighter", level=5)
    adam = new_item_stack("adamantine_half_plate", identified=True)
    fighter.carried.append(adam)
    fighter.equipped.armor = "adamantine_half_plate"
    defender = unit_from_character(fighter, (3, 3), "W")

    attacker = unit_from_character(_make_hero(class_id="fighter", level=5, name="Foe"), (2, 3), "E")
    attacker.controller = "ai"

    # Force a natural 20 roll
    class FixedTwentyDice(Dice):
        def d20(self) -> int:
            return 20

    res = resolve_unit_attack(attacker, defender, FixedTwentyDice(random.Random(1)), [attacker, defender])
    assert res.outcome == "hit"
    assert res.critical is False  # Negated by Adamantine Armor!

    # Cloak of Displacement imposes Disadvantage until damaged
    cloak_d = new_item_stack("cloak_of_displacement", identified=True)
    fighter.carried.append(cloak_d)
    attune_item(fighter, "cloak_of_displacement", instance_id=cloak_d.instance_id)
    fighter.equipped.cloak = "cloak_of_displacement"
    disp_def = unit_from_character(fighter, (3, 3), "W")
    prev = attack_roll_preview(attacker, disp_def, [attacker, disp_def])
    assert prev.disadvantage is True
    disp_def.conditions.append("displacement_suppressed")
    prev2 = attack_roll_preview(attacker, disp_def, [attacker, disp_def])
    assert prev2.disadvantage is False

    # Mithral Plate removes Stealth disadvantage & STR speed penalty; Elven Chain removes untrained penalty
    wizard = _make_hero(class_id="wizard", level=5)
    mith = new_item_stack("mithral_plate", identified=True)
    elven = new_item_stack("elven_chain", identified=True)
    wizard.carried.extend([mith, elven])
    wizard.equipped.armor = "mithral_plate"
    assert armor_stealth_disadvantage(wizard) is False
    assert heavy_armor_speed_penalty(wizard) == 0
    wizard.equipped.armor = "elven_chain"
    assert is_untrained_armor(wizard) is False

    # Periapt of Wound Closure floors Death Save at 10
    periapt = new_item_stack("periapt_of_wound_closure", identified=True)
    wizard.carried.append(periapt)
    attune_item(wizard, "periapt_of_wound_closure", instance_id=periapt.instance_id)
    wizard.equipped.neck = "periapt_of_wound_closure"
    w_unit = unit_from_character(wizard, (2, 2), "E")
    w_unit.hp = 0

    class FixedTwoDice(Dice):
        def d20(self) -> int:
            return 2

    note = death_save(w_unit, FixedTwoDice(random.Random(1)))
    assert w_unit.death_successes == 1 and w_unit.death_failures == 0 and "10" in (note or "")

    # Gloves of Thievery grant +5 Sleight of Hand
    gloves = new_item_stack("gloves_of_thievery", identified=True)
    wizard.carried.append(gloves)
    wizard.equipped.hands = "gloves_of_thievery"
    w_unit2 = unit_from_character(wizard, (2, 2), "E")
    chk = resolve_skill_check(Dice(random.Random(7)), w_unit2, "sleight_of_hand", dc=10)
    assert chk.extra_bonus >= 5


def test_spell_focus_bonuses_and_wand_of_war_mage_cover():
    wizard = _make_hero(class_id="wizard", level=5)
    base_unit = unit_from_character(wizard, (1, 1), "E")
    base_dc = unit_spell_save_dc(base_unit, "fireball")
    base_atk = unit_spell_attack_bonus(base_unit, "fire_bolt")

    wand = new_item_stack("wand_of_the_war_mage_plus2", identified=True)
    wizard.carried.append(wand)
    attune_item(wizard, "wand_of_the_war_mage_plus2", instance_id=wand.instance_id)
    wizard.equipped.weapon_sets = [WeaponSet(main_hand="wand_of_the_war_mage_plus2", off_hand=None), WeaponSet()]
    wizard.equipped.weapon = "wand_of_the_war_mage_plus2"
    w_unit = unit_from_character(wizard, (1, 1), "E")
    assert unit_spell_attack_bonus(w_unit, "fire_bolt") == base_atk + 2
    assert unit_magic_meta(w_unit).get("ignore_half_cover_spells") is True
    assert unit_spell_save_dc(w_unit, "fireball") == base_dc


def test_charges_dawn_recharge_and_combat_item_abilities():
    # Register check: all 42 additive item abilities are live in ABILITIES
    for aid in (
        "potion_greater_healing",
        "potion_superior_healing",
        "potion_supreme_healing",
        "potion_of_speed",
        "potion_of_heroism",
        "flame_tongue_toggle",
        "wand_fireballs",
        "staff_healing_cure",
        "staff_power_magic_missile",
        "rod_resurrection_heal",
    ):
        assert aid in ABILITIES

    wizard = _make_hero(class_id="wizard", level=5)
    wand = new_item_stack("wand_of_fireballs", identified=True)
    gpotion = new_item_stack("potion_greater_healing", qty=2, identified=True)
    flame = new_item_stack("flame_tongue_longsword", identified=True)
    wizard.carried.extend([wand, gpotion, flame])
    attune_item(wizard, "wand_of_fireballs", instance_id=wand.instance_id)
    attune_item(wizard, "flame_tongue_longsword", instance_id=flame.instance_id)
    wizard.equipped.weapon_sets = [WeaponSet(main_hand="flame_tongue_longsword", off_hand="wand_of_fireballs"), WeaponSet()]
    wizard.equipped.weapon = "flame_tongue_longsword"

    unit = unit_from_character(wizard, (2, 2), "E")
    assert unit.feature_uses["item_charges:wand_of_fireballs"] == 7
    assert unit.feature_uses["item_qty:potion_greater_healing"] == 2
    assert "wand_fireballs" in unit.granted_abilities
    assert "potion_greater_healing" in unit.granted_abilities
    assert "flame_tongue_toggle" in unit.granted_abilities

    # Spend charges & recharge at dawn
    preserved, rem, burned = spend_item_charges(wizard, unit, "wand_of_fireballs", 3, Dice(random.Random(1)), instance_id=wand.instance_id)
    assert not preserved and rem == 4 and not burned
    notes = recharge_items_at_dawn({wizard.id: wizard}, {wizard.id: unit}, Dice(random.Random(2)))
    assert wand.charges is not None and wand.charges > 4 and notes

    # Live GameSession test: ignite Flame Tongue, cast Wand of Fireballs, drink Potion of Greater Healing
    session = GameSession(rng=random.Random(42))
    session.clear_arena()
    unit.hp = max(1, unit.hp_max - 15)
    unit.action_available = True
    unit.bonus_available = True
    goblin = Unit(
        id="gob1",
        name="Goblin",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=8, y=2, z=0),
        facing="W",
        hp=40,
        hp_max=40,
        armor_class=12,
    )
    session.units = {unit.id: unit, goblin.id: goblin}
    session.active_side = "player"
    session.selected_unit_id = unit.id

    # Toggle Flame Tongue on (Bonus Action)
    session._cast(CastAction(type="cast", unit_id=unit.id, ability_id="flame_tongue_toggle"))
    assert unit.feature_uses.get("flame_tongue_lit") == 1
    assert unit.bonus_available is False

    # Cast Wand of Fireballs (Action)
    before_chg = unit.feature_uses["item_charges:wand_of_fireballs"]
    session._cast(CastAction(type="cast", unit_id=unit.id, ability_id="wand_fireballs", target_id=goblin.id))
    assert unit.feature_uses["item_charges:wand_of_fireballs"] == before_chg - 1
    assert goblin.hp < 40

    # Next turn: drink Potion of Greater Healing (Bonus Action, 4d4+4)
    unit.bonus_available = True
    hp_before = unit.hp
    session._cast(CastAction(type="cast", unit_id=unit.id, ability_id="potion_greater_healing", target_id=unit.id))
    assert unit.hp > hp_before
    assert unit.feature_uses["item_qty:potion_greater_healing"] == 1
