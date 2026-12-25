"""Unit tests for Atacyl's Legacy SRD 5.2 creatures and X1 adaptations.

Rules citations (``rules/SRD_CC_v5.2.pdf``; see repo-root ``NOTICE``):
- Monsters → Wraith (pp. 339–340)
- Monsters → Mages → Mage (p. 302)
- Monsters → Specter (p. 324), Wight (p. 338), Skeleton (p. 322), Zombie (p. 340),
  Cultist & Cultist Fanatic (p. 275)
- Playing the Game → Hit Point Maximum of 0 (p. 17)
- Spells → Aura of Life (p. 111), Daylight (p. 122), Death Ward (p. 122), Sunbeam (pp. 166–167)
"""
from __future__ import annotations

import random

import pytest

from models import Unit, Vec3
from srd.creatures_legacy import (
    COVEN_WARLOCK,
    DARKHEART_WRAITH,
    LEGACY_BY_ID,
    MAGE,
    WRAITH,
    SunlightZone,
    apply_legacy_block,
    check_commanders_order,
    check_create_specter,
    has_sunlight_sensitivity,
    incorporeal_object_damage,
    is_incorporeal,
    legacy_block_for,
    resolve_legacy_creature,
    resolve_life_drain,
    resolve_parry,
    sunlight_sensitivity_disadvantage,
    validate_multiattack_choice,
)
from srd.dice import Dice, ability_modifier


def _dummy_unit(unit_id: str = "u1") -> Unit:
    return Unit(
        id=unit_id,
        name="Test Monster",
        kind="specter",
        controller="ai",
        position=Vec3(x=5, y=5, z=0),
        hp=10,
        hp_max=10,
        armor_class=10,
        melee_defense=10,
        movement_max=6,
        movement_remaining=6,
    )


def test_wraith_matches_exact_srd_5_2_pp339_340():
    """Verify every printed numeric value and trait of Wraith (pp. 339–340, SRD 5.2)."""
    assert WRAITH.srd_ref == "Wraith"
    assert WRAITH.page == 339
    assert WRAITH.is_x1_adaptation is False
    assert WRAITH.creature_type == "undead"
    assert WRAITH.armor_class == 13
    assert WRAITH.hp == 67
    assert WRAITH.hit_dice == "9d8 + 27"
    assert WRAITH.speed_feet == 5
    assert WRAITH.fly_feet == 60
    assert WRAITH.hover is True
    assert WRAITH.scores == (6, 16, 16, 12, 14, 15)
    assert WRAITH.saves == {"STR": -2, "DEX": 3, "CON": 3, "INT": 1, "WIS": 2, "CHA": 2}
    assert WRAITH.initiative == 3
    assert WRAITH.cr == "5"
    assert WRAITH.xp == 1800
    assert WRAITH.proficiency_bonus == 3
    # Crucial SRD 5.2 verification: Wraith resists Acid/B/Cold/Fire/P/S (NOT Lightning/Thunder).
    assert set(WRAITH.damage_resistances) == {
        "acid",
        "bludgeoning",
        "cold",
        "fire",
        "piercing",
        "slashing",
    }
    assert "lightning" not in WRAITH.damage_resistances
    assert "thunder" not in WRAITH.damage_resistances
    assert set(WRAITH.damage_immunities) == {"necrotic", "poison"}
    assert set(WRAITH.condition_immunities) == {
        "charmed",
        "exhaustion",
        "grappled",
        "paralyzed",
        "petrified",
        "poisoned",
        "prone",
        "restrained",
        "unconscious",
    }
    assert WRAITH.darkvision_feet == 60
    assert WRAITH.passive_perception == 12
    assert "incorporeal_movement" in WRAITH.traits
    assert "sunlight_sensitivity" in WRAITH.traits

    # Life Drain (p. 340): Melee +6, reach 5 ft, 4d8 + 3 (avg 21) Necrotic, no CON save.
    assert len(WRAITH.attacks) == 1
    drain = WRAITH.attacks[0]
    assert drain.id == "life_drain"
    assert drain.bonus == 6
    assert (drain.dice, drain.die, drain.modifier) == (4, 8, 3)
    assert drain.damage_type == "necrotic"
    assert WRAITH.save_drain is None
    assert WRAITH.drain_attacks == ("life_drain",)

    # Create Specter (p. 340)
    assert WRAITH.create_specter is not None
    assert WRAITH.create_specter.range_feet == 10
    assert WRAITH.create_specter.max_corpse_age_rounds == 10
    assert WRAITH.create_specter.max_controlled == 7


def test_mage_matches_exact_srd_5_2_p302():
    """Verify every printed numeric value and spell of Mage (p. 302, SRD 5.2)."""
    assert MAGE.srd_ref == "Mage"
    assert MAGE.page == 302
    assert MAGE.is_x1_adaptation is False
    assert MAGE.armor_class == 15
    assert MAGE.hp == 81
    assert MAGE.hit_dice == "18d8"
    assert MAGE.scores == (9, 14, 11, 17, 12, 11)
    assert MAGE.saves == {"STR": -1, "DEX": 2, "CON": 0, "INT": 6, "WIS": 4, "CHA": 0}
    assert MAGE.skills == {"arcana": 6, "history": 6, "perception": 4}
    assert MAGE.cr == "6"
    assert MAGE.xp == 2300
    assert MAGE.proficiency_bonus == 3
    assert len(MAGE.multiattack) == 3
    burst = MAGE.attacks[0]
    assert (burst.bonus, burst.dice, burst.die, burst.modifier, burst.damage_type) == (
        6,
        3,
        8,
        3,
        "force",
    )
    assert MAGE.spellcasting is not None
    assert MAGE.spellcasting.save_dc == 14
    assert MAGE.spellcasting.per_day["fireball"] == 2
    assert MAGE.spellcasting.per_day["cone_of_cold"] == 1
    assert MAGE.spellcasting.bonus_per_day["misty_step"] == 3
    assert MAGE.reaction_spell is not None
    assert set(MAGE.reaction_spell.spells) == {"counterspell", "shield"}
    assert MAGE.reaction_spell.uses_per_day == 3


def test_darkheart_wraith_x1_contract_and_no_double_drain():
    """Verify Q2-approved Sir Autse Darkheart CR 8 Wraith Martial Commander X1 adaptation."""
    assert DARKHEART_WRAITH.is_x1_adaptation is True
    assert "SRD 5.2 Wraith" in DARKHEART_WRAITH.adaptation_basis
    assert DARKHEART_WRAITH.cr == "8"
    assert DARKHEART_WRAITH.xp == 3900
    assert DARKHEART_WRAITH.armor_class == 16
    assert DARKHEART_WRAITH.hp == 127
    assert DARKHEART_WRAITH.fly_feet == 60 and DARKHEART_WRAITH.hover is True
    # Preserves exact Wraith defenses & traits (never downscaled or stripped of Sunlight Sensitivity)
    assert set(DARKHEART_WRAITH.damage_resistances) == set(WRAITH.damage_resistances)
    assert set(DARKHEART_WRAITH.damage_immunities) == set(WRAITH.damage_immunities)
    assert set(WRAITH.condition_immunities).issubset(set(DARKHEART_WRAITH.condition_immunities))
    assert "frightened" in DARKHEART_WRAITH.condition_immunities
    assert has_sunlight_sensitivity(DARKHEART_WRAITH)
    assert is_incorporeal(DARKHEART_WRAITH)

    # Save proficiency math: STR +4+3=+7, CON +4+3=+7, WIS +2+3=+5
    str_s, dex_s, con_s, int_s, wis_s, cha_s = DARKHEART_WRAITH.scores
    assert DARKHEART_WRAITH.saves["STR"] == ability_modifier(str_s) + DARKHEART_WRAITH.proficiency_bonus
    assert DARKHEART_WRAITH.saves["CON"] == ability_modifier(con_s) + DARKHEART_WRAITH.proficiency_bonus
    assert DARKHEART_WRAITH.saves["WIS"] == ability_modifier(wis_s) + DARKHEART_WRAITH.proficiency_bonus
    assert DARKHEART_WRAITH.saves["DEX"] == ability_modifier(dex_s)

    # Explicit Life Drain cap: max 1 Life Drain per turn (never double Life Drain!)
    assert DARKHEART_WRAITH.max_drain_per_turn == 1
    assert validate_multiattack_choice(DARKHEART_WRAITH, ("spectral_greatsword", "spectral_greatsword"))
    assert validate_multiattack_choice(DARKHEART_WRAITH, ("spectral_greatsword", "life_drain"))
    assert not validate_multiattack_choice(DARKHEART_WRAITH, ("life_drain", "life_drain"))

    # Parry +3 reaction (Gladiator p. 286)
    assert resolve_parry(DARKHEART_WRAITH, attack_total=18, base_ac=16).turned_into_miss is True
    assert resolve_parry(DARKHEART_WRAITH, attack_total=19, base_ac=16).turned_into_miss is False
    assert resolve_parry(DARKHEART_WRAITH, attack_total=18, base_ac=16, is_critical=True).triggered is False
    assert resolve_parry(DARKHEART_WRAITH, attack_total=18, base_ac=16, is_melee_attack=False).triggered is False

    # Commander's Order bonus action (30 ft undead ally)
    assert check_commanders_order(
        DARKHEART_WRAITH,
        commander_pos=(5, 5),
        ally_pos=(8, 8),
        ally_creature_type="undead",
        ally_alive=True,
    ).allowed is True
    assert check_commanders_order(
        DARKHEART_WRAITH,
        commander_pos=(5, 5),
        ally_pos=(12, 12),
        ally_creature_type="undead",
        ally_alive=True,
    ).reason == "ally_out_of_30ft_range"
    assert check_commanders_order(
        DARKHEART_WRAITH,
        commander_pos=(5, 5),
        ally_pos=(6, 5),
        ally_creature_type="humanoid",
        ally_alive=True,
    ).reason == "ally_must_be_undead"


def test_coven_warlock_x1_aging_elder_contract():
    """Verify Q1-approved Aging Coven Warlock (1214, RTF L294–295) adaptation."""
    assert COVEN_WARLOCK.is_x1_adaptation is True
    assert COVEN_WARLOCK.cr == "4"
    assert COVEN_WARLOCK.xp == 1100
    assert COVEN_WARLOCK.hp == 65
    assert COVEN_WARLOCK.creature_type == "humanoid"
    assert COVEN_WARLOCK.spellcasting is not None
    assert COVEN_WARLOCK.spellcasting.ability == "charisma"
    assert COVEN_WARLOCK.spellcasting.save_dc == 13
    assert "dimension_door" in COVEN_WARLOCK.spellcasting.per_day
    assert "dispel_magic" in COVEN_WARLOCK.spellcasting.per_day
    assert COVEN_WARLOCK.max_drain_per_turn == 0


def test_sunlight_sensitivity_and_incorporeal_movement():
    """Verify Daylight (p. 122), Sunbeam (p. 166), Sunlight Sensitivity (p. 340), and Incorporeal Movement."""
    daylight = SunlightZone(center=(7, 7), radius_feet=60, source_spell="daylight")
    sunbeam = SunlightZone(center=(3, 3), radius_feet=30, source_spell="sunbeam")

    assert sunlight_sensitivity_disadvantage(WRAITH, (10, 10), (daylight,)) is True
    assert sunlight_sensitivity_disadvantage(DARKHEART_WRAITH, (7, 19), (daylight,)) is True  # exactly 60 ft
    assert sunlight_sensitivity_disadvantage(WRAITH, (7, 20), (daylight,)) is False  # 65 ft outside
    assert sunlight_sensitivity_disadvantage(WRAITH, (9, 3), (sunbeam,)) is True  # exactly 30 ft
    assert sunlight_sensitivity_disadvantage(WRAITH, (10, 3), (sunbeam,)) is False
    # Open bluff daylight always imposes Sunlight Sensitivity
    assert sunlight_sensitivity_disadvantage(WRAITH, (0, 0), (), exterior_daylight=True) is True
    # Mage / Coven Warlock lack Sunlight Sensitivity
    assert sunlight_sensitivity_disadvantage(MAGE, (7, 7), (daylight,), exterior_daylight=True) is False

    # Incorporeal Movement: 1d10 Force when ending turn inside object
    dice = Dice(random.Random(42))
    dmg = incorporeal_object_damage(WRAITH, ended_inside_object=True, dice=dice)
    assert 1 <= dmg <= 10
    assert incorporeal_object_damage(WRAITH, ended_inside_object=False, dice=dice) == 0
    assert incorporeal_object_damage(MAGE, ended_inside_object=True, dice=dice) == 0


def test_life_drain_aura_of_life_and_death_ward_interactions():
    """Verify SRD 5.2 Life Drain, Aura of Life (p. 111), Death Ward (p. 122), and HP Max 0 (p. 17)."""
    # 1. Unprotected hit: full Necrotic damage AND equal HP max reduction
    out = resolve_life_drain(hp=40, hp_max=40, hp_max_reduction=0, raw_necrotic=24)
    assert out.damage_taken == 24
    assert out.hp_after == 16
    assert out.hp_max_after == 16
    assert out.hp_max_reduction_delta == 24
    assert out.dead_from_hp_max_zero is False

    # 2. Aura of Life (p. 111): halves Necrotic damage AND prevents ALL HP max reduction!
    protected = resolve_life_drain(
        hp=40, hp_max=40, hp_max_reduction=0, raw_necrotic=24, aura_of_life_active=True
    )
    assert protected.damage_taken == 12
    assert protected.hp_after == 28
    assert protected.hp_max_after == 40
    assert protected.hp_max_reduction_delta == 0
    assert protected.aura_of_life_blocked_drain is True

    # 3. Death Ward (p. 122) saves a hero dropping to 0 HP while hp_max > 0
    warded = resolve_life_drain(
        hp=15, hp_max=45, hp_max_reduction=0, raw_necrotic=22, death_ward_active=True
    )
    assert warded.hp_max_after == 23
    assert warded.hp_after == 1
    assert warded.death_ward_triggered is True
    assert warded.dead_from_hp_max_zero is False

    # 4. Hit Point Maximum of 0 (p. 17): lethal even with Death Ward (Life Drain deals damage)
    lethal = resolve_life_drain(
        hp=18, hp_max=18, hp_max_reduction=22, raw_necrotic=21, death_ward_active=True
    )
    assert lethal.hp_max_after == 0
    assert lethal.hp_after == 0
    assert lethal.dead_from_hp_max_zero is True
    assert lethal.death_ward_triggered is False

    # 5. Aura of Life + Death Ward combined: Aura prevents max-HP drop, Death Ward prevents 0 HP!
    combo = resolve_life_drain(
        hp=10,
        hp_max=40,
        hp_max_reduction=0,
        raw_necrotic=30,
        aura_of_life_active=True,
        death_ward_active=True,
    )
    assert combo.damage_taken == 15
    assert combo.hp_max_after == 40
    assert combo.hp_after == 1
    assert combo.death_ward_triggered is True
    assert combo.dead_from_hp_max_zero is False


def test_create_specter_strict_srd_5_2_p340_rules():
    """Verify Create Specter range (10 ft), corpse age (≤1 min), humanoid type, action, and cap (7)."""
    ok = check_create_specter(
        WRAITH,
        wraith_pos=(5, 5),
        corpse_pos=(7, 5),  # 10 ft
        corpse_dead=True,
        corpse_creature_type="humanoid",
        rounds_since_death=10,  # exactly 1 minute
        controlled_specters=6,
    )
    assert ok.allowed is True

    assert check_create_specter(
        WRAITH, wraith_pos=(5, 5), corpse_pos=(8, 5), corpse_dead=True,
        corpse_creature_type="humanoid", rounds_since_death=1, controlled_specters=0
    ).reason == "corpse_out_of_10ft_range"

    assert check_create_specter(
        WRAITH, wraith_pos=(5, 5), corpse_pos=(6, 5), corpse_dead=True,
        corpse_creature_type="humanoid", rounds_since_death=11, controlled_specters=0
    ).reason == "corpse_dead_longer_than_1_minute"

    assert check_create_specter(
        WRAITH, wraith_pos=(5, 5), corpse_pos=(6, 5), corpse_dead=True,
        corpse_creature_type="beast", rounds_since_death=1, controlled_specters=0
    ).reason == "target_must_be_humanoid"

    assert check_create_specter(
        WRAITH, wraith_pos=(5, 5), corpse_pos=(6, 5), corpse_dead=True,
        corpse_creature_type="humanoid", rounds_since_death=1, controlled_specters=7
    ).reason == "max_7_specters_controlled"

    assert check_create_specter(
        WRAITH, wraith_pos=(5, 5), corpse_pos=(6, 5), corpse_dead=True,
        corpse_creature_type="humanoid", rounds_since_death=1, controlled_specters=0,
        action_available=False,
    ).reason == "requires_action"


def test_apply_legacy_block_and_registry_resolution():
    """Verify Unit overlay works cleanly without modifying models.py or frozen monster registries."""
    u_wraith = apply_legacy_block(_dummy_unit("w1"), resolve_legacy_creature("Wraith"))
    assert u_wraith.stat_block == "wraith"
    assert u_wraith.hp_max == 67
    assert u_wraith.armor_class == 13
    assert u_wraith.speed_feet == 60
    assert u_wraith.feature_uses["controlled_specters"] == 0
    assert legacy_block_for(u_wraith) == WRAITH

    u_darkheart = apply_legacy_block(_dummy_unit("dh1"), resolve_legacy_creature("darkheart_wraith"))
    assert u_darkheart.stat_block == "darkheart_wraith"
    assert u_darkheart.hp_max == 127
    assert u_darkheart.armor_class == 16
    assert u_darkheart.feature_uses["parry_ac_bonus"] == 3

    u_coven = apply_legacy_block(_dummy_unit("cw1"), resolve_legacy_creature("coven_warlock"))
    assert u_coven.stat_block == "coven_warlock"
    assert u_coven.hp_max == 65
    assert u_coven.feature_uses["block:dimension_door"] == 1
    assert u_coven.feature_uses["reaction:hellish_rebuke"] == 1

    u_mage = apply_legacy_block(_dummy_unit("m1"), resolve_legacy_creature("Mage"))
    assert u_mage.stat_block == "mage"
    assert u_mage.hp_max == 81
    assert u_mage.feature_uses["reaction:protective_magic"] == 3

    # Reused exact SRD 5.2 blocks remain resolvable
    for name in ("Skeleton", "Zombie", "Specter", "Wight", "Cultist", "Cultist Fanatic", "Mage"):
        assert resolve_legacy_creature(name) is not None
    assert "wraith" in LEGACY_BY_ID
    with pytest.raises(ValueError, match="Unknown Atacyl's Legacy creature reference"):
        resolve_legacy_creature("Death Knight")
