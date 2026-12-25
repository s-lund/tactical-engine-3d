"""Verbatim SRD 5.2 stat-block verification for Dragon Alliances & the Mountain (L10–12).

Rules authority: rules/SRD_CC_v5.2.pdf (pp. 270, 279, 283, 302, 303, 310, 315–316, 320, 340);
attribution in NOTICE. Zero downscaling of unmodified SRD 5.2 creatures.
"""
from __future__ import annotations

import pytest

from srd.creatures_dragon_mountain import (
    ADULT_RED_DRAGON,
    ANCIENT_RED_DRAGON,
    CEE_THREE,
    CHIMERA,
    DM_ARCHMAGE,
    DRYAD,
    GARGOYLE,
    MANTICORE,
    NAOMI_SORCERESS,
    PEGASUS,
    RED_DRAGON_WYRMLING,
    SHIELD_GUARDIAN,
    WIZARD_OF_THE_ISLE,
    WYVERN,
    YOUNG_RED_DRAGON,
    resolve_dragon_mountain_creature,
)


def test_exact_srd_52_red_dragons_verbatim():
    # Red Dragon Wyrmling p. 315
    assert (RED_DRAGON_WYRMLING.cr, RED_DRAGON_WYRMLING.armor_class, RED_DRAGON_WYRMLING.hp) == ("4", 17, 75)
    assert RED_DRAGON_WYRMLING.fire_breath.save_dc == 13 and RED_DRAGON_WYRMLING.fire_breath.damage_dice == 7
    assert not RED_DRAGON_WYRMLING.is_x1_adaptation

    # Young Red Dragon p. 315
    assert (YOUNG_RED_DRAGON.cr, YOUNG_RED_DRAGON.armor_class, YOUNG_RED_DRAGON.hp) == ("10", 18, 178)
    assert (YOUNG_RED_DRAGON.size, YOUNG_RED_DRAGON.footprint_squares, YOUNG_RED_DRAGON.fly_feet) == ("large", 2, 80)
    assert YOUNG_RED_DRAGON.fire_breath.save_dc == 17 and YOUNG_RED_DRAGON.fire_breath.damage_dice == 16
    assert len(YOUNG_RED_DRAGON.multiattack) == 3

    # Adult Red Dragon pp. 315–316 (Dakack)
    assert (ADULT_RED_DRAGON.cr, ADULT_RED_DRAGON.armor_class, ADULT_RED_DRAGON.hp) == ("17", 19, 256)
    assert (ADULT_RED_DRAGON.size, ADULT_RED_DRAGON.footprint_squares, ADULT_RED_DRAGON.initiative) == ("huge", 3, 12)
    assert ADULT_RED_DRAGON.fire_breath.save_dc == 21 and ADULT_RED_DRAGON.fire_breath.damage_dice == 17
    assert ADULT_RED_DRAGON.legendary.resistance_uses == 3 and ADULT_RED_DRAGON.legendary.resistance_uses_lair == 4
    assert ADULT_RED_DRAGON.legendary.action_uses == 3 and ADULT_RED_DRAGON.legendary.action_uses_lair == 4

    # Ancient Red Dragon p. 316 (Scytheback)
    assert (ANCIENT_RED_DRAGON.cr, ANCIENT_RED_DRAGON.armor_class, ANCIENT_RED_DRAGON.hp) == ("24", 22, 507)
    assert (ANCIENT_RED_DRAGON.size, ANCIENT_RED_DRAGON.footprint_squares, ANCIENT_RED_DRAGON.initiative) == ("gargantuan", 4, 14)
    assert ANCIENT_RED_DRAGON.fire_breath.save_dc == 24 and ANCIENT_RED_DRAGON.fire_breath.damage_dice == 26
    assert ANCIENT_RED_DRAGON.legendary.resistance_uses == 4 and ANCIENT_RED_DRAGON.legendary.resistance_uses_lair == 5


def test_exact_srd_52_mountain_flyers_and_guardians():
    assert (GARGOYLE.cr, GARGOYLE.hp, GARGOYLE.fly_feet, GARGOYLE.flyby) == ("2", 67, 60, True)
    assert (MANTICORE.cr, MANTICORE.hp, MANTICORE.fly_feet, len(MANTICORE.multiattack)) == ("3", 68, 50, 3)
    assert (CHIMERA.cr, CHIMERA.hp, CHIMERA.fire_breath.save_dc, CHIMERA.fire_breath.damage_dice) == ("6", 114, 15, 7)
    assert (WYVERN.cr, WYVERN.hp, WYVERN.fly_feet, WYVERN.wyvern_sting.attack_id) == ("6", 127, 80, "sting")
    assert (PEGASUS.cr, PEGASUS.hp, PEGASUS.fly_feet) == ("2", 59, 90)
    assert (DRYAD.cr, DRYAD.hp, DRYAD.magic_resistance, DRYAD.charm_monster_dc) == ("1", 22, True, 14)
    assert (SHIELD_GUARDIAN.cr, SHIELD_GUARDIAN.hp, SHIELD_GUARDIAN.armor_class) == ("7", 142, 17)
    assert (DM_ARCHMAGE.cr, DM_ARCHMAGE.hp, DM_ARCHMAGE.armor_class, DM_ARCHMAGE.magic_resistance) == ("12", 170, 17, True)


def test_x1_named_adaptations_explicitly_labeled():
    for block in (WIZARD_OF_THE_ISLE, CEE_THREE, NAOMI_SORCERESS):
        assert block.is_x1_adaptation is True
        assert block.adaptation_basis
        assert block.source_anchor
    assert WIZARD_OF_THE_ISLE.hp == DM_ARCHMAGE.hp == 170
    assert CEE_THREE.hp == SHIELD_GUARDIAN.hp == 142
    with pytest.raises(KeyError, match="unknown_dragon_mountain_creature"):
        resolve_dragon_mountain_creature("nonexistent_dragon")
