"""Tests for the additive SRD 5.2 gear pool (`srd/gear_pool.py`).

Rules authority: rules/SRD_CC_v5.2.pdf (Equipment -> Armor & Weapons pp. 91-92,
Adventuring Gear pp. 95-98, Weapon Mastery pp. 91-92 / classes).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import gear
from models import CharacterDraft, EquippedGear, ItemStack, WeaponSet
from srd.character import armor_class, finalize_character, unit_from_character
from srd.gear_pool import (
    ENCOUNTER_LOOT_DROPS,
    EXTRA_ARMOR,
    EXTRA_ITEM_NAMES,
    EXTRA_SHIELDS,
    EXTRA_WEAPONS,
    REGIONAL_MERCHANT_STOCK,
    WEAPON_META,
    gear_summary,
    install_runtime_hooks,
    is_shield,
    is_unarmored_attire,
    item_cost_gp,
    item_name,
    item_weight,
    mastery_base_weapon,
)
from srd import mastery, w7_equipment as w7


install_runtime_hooks()


def _make_hero(class_id: str, *, name: str = "Test", species_id: str = "human", scores: dict[str, int] | None = None):
    draft = CharacterDraft(
        name=name,
        species_id=species_id,
        size="medium",
        class_id=class_id,
        background_id="soldier",
        score_method="standard",
        scores=scores or {"strength": 15, "dexterity": 14, "constitution": 13, "intelligence": 12, "wisdom": 10, "charisma": 8},
        class_equipment="A",
        background_equipment="A",
    )
    return finalize_character(draft)


def test_catalog_counts_and_blackmarsh_coverage():
    assert len(EXTRA_ARMOR) == 14
    assert len(EXTRA_WEAPONS) == 15
    assert len(EXTRA_SHIELDS) == 3
    assert len(EXTRA_ITEM_NAMES) == 32
    assert {i for stock in REGIONAL_MERCHANT_STOCK.values() for i in stock} == set(EXTRA_ITEM_NAMES)
    assert {i for drops in ENCOUNTER_LOOT_DROPS.values() for i in drops} == set(EXTRA_ITEM_NAMES)
    for item_id in EXTRA_ITEM_NAMES:
        assert item_cost_gp(item_id) > 0
        assert item_weight(item_id) > 0
        assert item_name(item_id)
        assert gear_summary(item_id)
        assert gear.WEIGHTS[item_id] == item_weight(item_id)


def test_unarmored_attire_keeps_unarmored_defense_and_no_training_penalty():
    for class_id, expected_base in (("wizard", 10), ("monk", 10), ("barbarian", 10)):
        scores = {"strength": 12, "dexterity": 14, "constitution": 13, "intelligence": 10, "wisdom": 15, "charisma": 8}
        hero = _make_hero(class_id, scores=scores)
        hero.carried.append(ItemStack(id="isle_wizard_robe", name=item_name("isle_wizard_robe")))
        hero.carried.append(ItemStack(id="naomi_raiment", name=item_name("naomi_raiment")))
        hero.carried.append(ItemStack(id="dryad_garb", name=item_name("dryad_garb")))
        hero.equipped = EquippedGear(armor="isle_wizard_robe", shield=False, weapon_sets=[WeaponSet(), WeaponSet()])
        gear.validate(hero)
        assert is_unarmored_attire("isle_wizard_robe")
        assert not w7.is_untrained_armor(hero)
        assert "isle_wizard_robe" in gear.options(hero, "armor")
        unit = unit_from_character(hero, (1, 1), "S")
        assert unit.armor_category == "none"
        dex_mod = (hero.dexterity - 10) // 2
        if class_id == "barbarian":
            expected_ac = expected_base + dex_mod + (hero.constitution - 10) // 2
        elif class_id == "monk":
            expected_ac = expected_base + dex_mod + (hero.wisdom - 10) // 2
        else:
            expected_ac = expected_base + dex_mod
        assert armor_class(hero) == expected_ac
        assert unit.armor_class == expected_ac
        assert "Unarmored attire" in w7.armor_timing_note("isle_wizard_robe")
        assert "blocked in combat" in w7.armor_don_doff_reason("isle_wizard_robe", "leather")


def test_armor_ac_strength_stealth_and_training_match_srd_52():
    fighter = _make_hero("fighter", scores={"strength": 15, "dexterity": 14, "constitution": 13, "intelligence": 10, "wisdom": 12, "charisma": 8})
    fighter.strength = 14
    fighter.fighting_style = ""
    expected = [
        ("kobold_fang_harness", 11 + 2, 0, False),
        ("salamander_girdle_bracers", 11 + 2, 0, False),
        ("shelleater_shell_armor", 12 + 2, 0, False),
        ("assassin_doublet", 12 + 2, 0, False),
        ("gmung_hide_vest", 12 + 2, 0, False),
        ("lake_king_scale", 14 + 2, 0, True),
        ("centaur_breastplate", 14 + 2, 0, False),
        ("warlord_half_plate", 15 + 2, 0, True),
        ("kinkaris_chain_mail", 16, 0, True),
        ("suduk_chain_mail", 16, 0, True),
        ("brass_plate_armor", 18, 10, True),  # STR 14 < 15 -> -10 ft speed
    ]
    for armor_id, exp_ac, exp_pen, exp_stealth in expected:
        fighter.carried.append(ItemStack(id=armor_id, name=item_name(armor_id)))
        fighter.equipped.armor = armor_id
        fighter.equipped.shield = False
        assert armor_class(fighter) == exp_ac, armor_id
        assert w7.heavy_armor_speed_penalty(fighter) == exp_pen, armor_id
        assert w7.armor_stealth_disadvantage(fighter) is exp_stealth, armor_id
        unit = unit_from_character(fighter, (1, 1), "S")
        assert unit.armor_class == exp_ac, armor_id
        assert w7.unit_stealth_disadvantage(unit) is exp_stealth, armor_id

    # Low STR reduces speed on chain mail too (STR 12 < 13).
    weak_fighter = _make_hero("fighter", scores={"strength": 12, "dexterity": 14, "constitution": 13, "intelligence": 10, "wisdom": 15, "charisma": 8})
    weak_fighter.strength = 12
    weak_fighter.equipped.armor = "kinkaris_chain_mail"
    assert w7.heavy_armor_speed_penalty(weak_fighter) == 10

    # Wizard wearing brass_plate_armor is untrained.
    wizard = _make_hero("wizard")
    wizard.carried.append(ItemStack(id="brass_plate_armor", name=item_name("brass_plate_armor")))
    wizard.equipped.armor = "brass_plate_armor"
    assert w7.is_untrained_armor(wizard)
    assert "brass_plate_armor" not in gear.options(wizard, "armor")
    assert any(e["id"] == "brass_plate_armor" and e["untrained"] for e in w7.slot_option_entries(wizard, "armor"))


def test_named_shields_and_two_handed_bows_validation():
    fighter = _make_hero("fighter")
    wizard = _make_hero("wizard")
    for sid in EXTRA_SHIELDS:
        assert is_shield(sid)
        fighter.carried.append(ItemStack(id=sid, name=item_name(sid)))
        wizard.carried.append(ItemStack(id=sid, name=item_name(sid)))
        fighter.equipped.weapon_sets = [WeaponSet(main_hand="hammer_hobgoblin", off_hand=sid), WeaponSet()]
        fighter.carried.append(ItemStack(id="hammer_hobgoblin", name=item_name("hammer_hobgoblin")))
        gear.validate(fighter)
        assert fighter.equipped.shield is True
        assert sid in gear.options(fighter, "off_hand")
        assert sid not in gear.options(wizard, "off_hand")
        fighter.equipped.armor = None
        assert armor_class(fighter) == 10 + (fighter.dexterity - 10) // 2 + 2
        wizard.equipped.armor = None
        wizard.equipped.weapon_sets = [WeaponSet(main_hand=None, off_hand=sid), WeaponSet()]
        gear.validate(wizard)
        assert wizard.equipped.shield is True
        assert w7.is_untrained_shield(wizard)
        assert armor_class(wizard) == 10 + (wizard.dexterity - 10) // 2

    # Two-handed named bows must reject off-hand items.
    for bow_id in ("bow_recurve", "bow_woodland"):
        fighter.carried.append(ItemStack(id=bow_id, name=item_name(bow_id)))
        fighter.equipped.weapon_sets = [WeaponSet(main_hand=bow_id, off_hand="shield_shell"), WeaponSet()]
        with pytest.raises(ValueError, match="two-handed"):
            gear.validate(fighter)
        fighter.equipped.weapon_sets = [WeaponSet(main_hand=bow_id, off_hand=None), WeaponSet()]
        gear.validate(fighter)
        unit = unit_from_character(fighter, (0, 0), "S")
        assert unit.free_hands == 0
        assert unit.attack_kind == "ranged_weapon"
        assert unit.equipped_weapon_id == bow_id


def test_weapon_mastery_mapping_preserves_eligible_list():
    eligible = mastery.eligible("fighter")
    for extra_id in EXTRA_WEAPONS:
        assert extra_id not in eligible
    expected_props = {
        "hammer_hobgoblin": "push",
        "cleaver_orc": "topple",
        "bow_recurve": "slow",
        "bow_woodland": "vex",
        "blade_assassin": "vex",
        "dagger_assassin": "nick",
        "shortblade_kobold": "nick",
        "staff_orrery": "topple",
        "spear_magma": "sap",
    }
    fighter = _make_hero("fighter")
    for wid, expected_prop in expected_props.items():
        base = WEAPON_META[wid].mastery_base
        assert mastery_base_weapon(wid) == base
        assert mastery_base_weapon(EXTRA_WEAPONS[wid].name) == base
        fighter.mastery_weapons = [base]
        fighter.carried.append(ItemStack(id=wid, name=item_name(wid)))
        fighter.equipped.weapon_sets = [WeaponSet(main_hand=wid), WeaponSet()]
        gear.validate(fighter)
        unit = unit_from_character(fighter, (0, 0), "S")
        assert mastery.property_for(unit) == expected_prop


def test_campaign_player_exposes_and_equips_new_pool_gear(tmp_path: Path):
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession, portable_party, project
    import campaign_packages
    from models import SavedParty

    hero = _make_hero(
        "fighter",
        name="Vanguard",
        scores={"strength": 15, "dexterity": 14, "constitution": 13, "intelligence": 10, "wisdom": 12, "charisma": 8},
    )
    hero.fighting_style = ""
    party = SavedParty(id="p-gear-pool", name="Gear Pool Testers", members=[hero], revision=1, updated_at="2026-12-31T00:00:00Z")
    ir, catalog, bindings, _ = campaign_packages.package()
    store_path = tmp_path / "gear_pool_store.sqlite3"
    store = CampaignStore(store_path)
    session = PlayerCampaignSession.create(
        store,
        ir,
        portable_party(party),
        catalog=catalog,
        bindings=bindings,
        party_name=party.name,
        districts=campaign_packages.registered_districts(),
    )
    # Grant awarded pool items directly via state update inside transaction
    def _grant(work):
        rec = work.state.party.records[hero.id]
        for iid in ("warlord_half_plate", "hammer_hobgoblin", "shield_heater_warlord"):
            rec.carried.append(ItemStack(id=iid, name=item_name(iid)))

    session._transaction(session.state.revision, _grant)
    view = project(session)
    eq_row = next(e for e in view.equipment if e.id == hero.id)
    assert any(c.id == "warlord_half_plate" for c in eq_row.options["armor"])
    assert any(c.id == "hammer_hobgoblin" for c in eq_row.options["main_hand"])
    assert any(c.id == "shield_heater_warlord" for c in eq_row.options["off_hand"])

    session.equip(hero.id, "armor", "warlord_half_plate", expected_revision=session.state.revision)
    session.equip(hero.id, "main_hand", "hammer_hobgoblin", expected_revision=session.state.revision, preset=0)
    session.equip(hero.id, "off_hand", "shield_heater_warlord", expected_revision=session.state.revision, preset=0)
    after = project(session)
    u = next(p.unit for p in after.party if p.record.id == hero.id)
    assert u.attack_name == "Rune-Etched Warhammer"
    assert u.armor_class == 15 + 2 + 2  # half plate 15 + DEX +2 + shield +2
