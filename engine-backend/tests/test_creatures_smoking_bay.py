"""Tests for exact SRD 5.2 Smoking Bay aquatic/elemental stat blocks & traits."""
from __future__ import annotations

from combat import attack_roll_preview
from models import Unit, Vec3
from srd.creatures_legacy import block_for_any
from srd.creatures_smoking_bay import (
    ARCHMAGE,
    AZURE_KING,
    CHUUL,
    CRYSTALLINE_SKELETON_COLOSSUS,
    CRYSTALLINE_SKELETON_PARTIAL,
    DRAGON_TURTLE,
    GIANT_OCTOPUS,
    GIANT_SEA_SERPENT,
    GIANT_SHARK,
    HARPY,
    HUNTER_SHARK,
    MAELSTROM_WATER_ELEMENTAL,
    MERFOLK_SKIRMISHER,
    MERROW,
    PLESIOSAURUS,
    REEF_SHARK,
    SMOKING_BAY_BY_ID,
    SMOKING_BAY_EXACT_BLOCKS,
    SMOKING_BAY_X1_BLOCKS,
    STONE_GOLEM,
    WATER_ELEMENTAL,
    apply_smoking_bay_block,
    blood_frenzy_active,
    resolve_smoking_bay_parry,
)
from srd.sheets import apply_sheet


def test_exact_srd_52_stat_blocks_and_pages():
    # Water Elemental p. 334
    assert WATER_ELEMENTAL.page == 334
    assert WATER_ELEMENTAL.hp == 114 and WATER_ELEMENTAL.armor_class == 14
    assert WATER_ELEMENTAL.swim_feet == 90 and WATER_ELEMENTAL.cr == "5" and WATER_ELEMENTAL.xp == 1800
    assert WATER_ELEMENTAL.freeze_on_cold and WATER_ELEMENTAL.water_form and WATER_ELEMENTAL.whelm is not None
    assert not WATER_ELEMENTAL.is_x1_adaptation

    # Dragon Turtle p. 278 (NEVER downscaled!)
    assert DRAGON_TURTLE.page == 278
    assert DRAGON_TURTLE.hp == 356 and DRAGON_TURTLE.armor_class == 20
    assert DRAGON_TURTLE.cr == "17" and DRAGON_TURTLE.xp == 18000 and DRAGON_TURTLE.proficiency_bonus == 6
    assert DRAGON_TURTLE.swim_feet == 50 and DRAGON_TURTLE.amphibious
    assert DRAGON_TURTLE.bypasses_underwater_fire_resistance
    assert DRAGON_TURTLE.steam_breath is not None and DRAGON_TURTLE.steam_breath.save_dc == 19
    assert not DRAGON_TURTLE.is_x1_adaptation

    # Sharks, Merfolk, Merrow, Octopus, Plesiosaurus, Chuul, Harpy, Archmage, Stone Golem
    assert REEF_SHARK.page == 356 and REEF_SHARK.hp == 22 and REEF_SHARK.pack_tactics
    assert HUNTER_SHARK.page == 353 and HUNTER_SHARK.hp == 45 and HUNTER_SHARK.blood_frenzy
    assert GIANT_SHARK.page == 350 and GIANT_SHARK.hp == 92 and GIANT_SHARK.blood_frenzy
    assert MERFOLK_SKIRMISHER.page == 305 and MERFOLK_SKIRMISHER.hp == 11 and MERFOLK_SKIRMISHER.amphibious
    assert MERROW.page == 305 and MERROW.hp == 45 and MERROW.harpoon_pull_feet == 15
    assert GIANT_OCTOPUS.page == 349 and GIANT_OCTOPUS.hp == 45 and GIANT_OCTOPUS.ink_cloud_per_day == 1
    assert PLESIOSAURUS.page == 355 and PLESIOSAURUS.hp == 68
    assert CHUUL.page == 270 and CHUUL.hp == 76 and CHUUL.armor_class == 16
    assert HARPY.page == 294 and HARPY.luring_song is not None and HARPY.luring_song.save_dc == 11
    assert ARCHMAGE.page == 302 and ARCHMAGE.hp == 170 and ARCHMAGE.cr == "12"
    assert STONE_GOLEM.page == 327 and STONE_GOLEM.hp == 220 and STONE_GOLEM.cr == "10"

    assert len(SMOKING_BAY_EXACT_BLOCKS) == 13
    assert len(SMOKING_BAY_X1_BLOCKS) == 10
    for blk in SMOKING_BAY_X1_BLOCKS.values():
        assert blk.is_x1_adaptation and blk.adaptation_basis


def test_block_for_any_and_blood_frenzy_live():
    shark = apply_sheet(Unit(id="s1", name="Hunter Shark", kind="fighter", controller="ai", position=Vec3(x=3, y=2, z=0), facing="W"))
    apply_smoking_bay_block(shark, HUNTER_SHARK)
    shark.kind = "giant_crab"
    assert block_for_any(shark) is HUNTER_SHARK

    hero = apply_sheet(Unit(id="h1", name="Ada", kind="fighter", controller="player", position=Vec3(x=2, y=2, z=0), facing="E"))
    hero.hp = hero.hp_max = 60
    assert not blood_frenzy_active(shark, hero)
    p_full = attack_roll_preview(shark, hero, [shark, hero])
    assert not p_full.advantage

    hero.hp = 50
    assert blood_frenzy_active(shark, hero)
    p_blood = attack_roll_preview(shark, hero, [shark, hero])
    assert p_blood.advantage


def test_x1_adaptations_and_azure_king_parry():
    assert MAELSTROM_WATER_ELEMENTAL.cr == "9" and MAELSTROM_WATER_ELEMENTAL.hp == 184
    assert GIANT_SEA_SERPENT.cr == "8" and GIANT_SEA_SERPENT.hp == 152
    assert "bludgeoning" in CRYSTALLINE_SKELETON_PARTIAL.damage_vulnerabilities
    assert "bludgeoning" in CRYSTALLINE_SKELETON_COLOSSUS.damage_vulnerabilities

    king = apply_sheet(Unit(id="ak", name="Azure King", kind="fighter", controller="ai", position=Vec3(x=4, y=4, z=0), facing="S"))
    apply_smoking_bay_block(king, AZURE_KING)
    king.kind = "vasan_huscarl"
    assert block_for_any(king) is AZURE_KING
    parried, bonus = resolve_smoking_bay_parry(king, 19)  # AC 18 + 3 = 21
    assert parried and bonus == 3 and not king.reaction_available
    assert len(SMOKING_BAY_BY_ID) == 23
