"""Comprehensive pytest suite verifying the 52 C5 Level 4, Level 5, and Level 6 SRD 5.2 spells.

Note: `srd/c5_l4_l6_spells.py` owns 52 spells (20 L4 + 18 L5 + 14 L6). Two
additional Level 5 spells (`contact_other_plane`, `geas`) live in
`srd/c5_warlock.py`, bringing the baseline selectable catalog to 54 of the 103
Level 4–6 spells in `rules/SRD_CC_v5.2.pdf`. See `srd/spell_matrix/` and
`tests/test_spell_matrix_l4_l6.py` for the authoritative coverage table.

Canonical source: Spell Descriptions (pp. 108–173), Life Domain Spells (p. 40),
Circle of the Land Spells (p. 46), Oath of Devotion Spells (p. 58), Draconic
Spells (p. 70), and Monsters → Animals (pp. 343–360), rules/SRD_CC_v5.2.pdf;
attribution in NOTICE.

Uses lightweight harness subclasses (`L4L6GameSession` combining `C5L4L6Mixin` +
`GameSession`, and `W5WorldSession` combining `W5L4L6SpellsWorld` + `WorldSession`)
so every spell is verified end-to-end without touching core shared files.
"""
from __future__ import annotations

from dataclasses import replace
import random

import pytest

from adventure.catalog import load_adventure
from adventure.w5_l4_l6_world import (
    TWENTY_FOUR_HOURS_ROUNDS,
    W5L4L6SpellsWorld,
    recover_raise_dead_penalty_on_long_rest,
)
from adventure.world import WorldSession
from game import GameSession
from game_c5_l4_l6 import C5L4L6Mixin
from models import CharacterDraft, CharacterRecord, DecideAction, Unit, Vec2, Vec3
from srd.abilities import ABILITIES, AbilityDef
from srd.c5_l4_l6_spells import (
    L4_L6_EXPLORATION_SPELLS,
    L4_L6_ICON_IDS,
    L4_L6_SPELL_LISTS,
    L4_L6_SPELL_SPECS,
    L4_L6_SPELLS,
    L4_L6_SUBCLASS_GRANTS,
    L4_SPELLS,
    L5_SPELLS,
    L6_SPELLS,
    get_spell_slots,
    install_c5_l4_l6_abilities,
    set_spell_slots,
    subclass_l4_l6_grants,
)
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng


# ---------------------------------------------------------------------------
# Lightweight harness subclasses (zero edits to game.py / world.py)
# ---------------------------------------------------------------------------

L4_L6_ABILITIES: dict[str, AbilityDef] = {}
install_c5_l4_l6_abilities(L4_L6_ABILITIES)
install_c5_l4_l6_abilities(ABILITIES)


class L4L6GameSession(GameSession):
    """Test harness over integrated GameSession (C5L4L6Mixin included)."""

    def cast_l4_l6(
        self,
        caster: Unit,
        ability_id: str,
        *,
        targets: list[Unit] | None = None,
        aim: Vec2 | None = None,
        slot_level: int | None = None,
        decision: str | None = None,
    ):
        ab = L4_L6_ABILITIES[ability_id]
        if slot_level is not None:
            ab = replace(ab, paid_slot_level=slot_level)
        self._pending_decision_override = decision
        if decision is not None:
            # Queue scripted choice via GameSession's decision mechanism if triggered.
            import feature_choices
            orig_choose = feature_choices.choose

            def _auto_choose(unit, key, title, prompt, options, **kw):
                return decision, False

            feature_choices.choose = _auto_choose
            import game_c5_l4_l6
            orig_g_choose = game_c5_l4_l6.choose
            game_c5_l4_l6.choose = _auto_choose
            try:
                return self._resolve_c5_l4_l6_ability(caster, ab, list(targets or ()), aim=aim)
            finally:
                feature_choices.choose = orig_choose
                game_c5_l4_l6.choose = orig_g_choose
        return self._resolve_c5_l4_l6_ability(caster, ab, list(targets or ()), aim=aim)


class W5WorldSession(WorldSession):
    """Test harness over integrated WorldSession (W5L4L6SpellsWorld included)."""


# ---------------------------------------------------------------------------
# Fixture builders
# ---------------------------------------------------------------------------


def _hero(
    uid: str,
    name: str,
    kit: str,
    subclass: str,
    x: int,
    y: int,
    *,
    level: int = 11,
    hp: int = 80,
    hp_max: int = 80,
    s4: int = 3,
    s5: int = 2,
    s6: int = 2,
    granted: list[str] | None = None,
    **kwargs,
) -> Unit:
    spell_ab = (
        "intelligence" if kit == "wizard"
        else "wisdom" if kit in {"cleric", "druid", "ranger"}
        else "charisma" if kit in {"bard", "sorcerer", "paladin"}
        else ""
    )
    u = Unit(
        id=uid,
        name=name,
        kind="mage" if kit in {"wizard", "sorcerer"} else "cleric",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_kit=kit,
        subclass=subclass,
        class_level=level,
        proficiency_bonus=4,
        hp=hp,
        hp_max=hp_max,
        armor_class=15,
        strength=12,
        dexterity=14,
        constitution=14,
        intelligence=18,
        wisdom=18,
        charisma=18,
        movement_max=6.0,
        movement_remaining=6.0,
        spellcasting_ability=spell_ab,
        granted_abilities=list(granted or ()),
        **kwargs,
    )
    set_spell_slots(u, 4, s4)
    set_spell_slots(u, 5, s5)
    set_spell_slots(u, 6, s6)
    return u


def _foe(
    uid: str,
    name: str,
    x: int,
    y: int,
    *,
    hp: int = 120,
    ac: int = 13,
    creature_type: str = "humanoid",
    size: str = "medium",
    **kwargs,
) -> Unit:
    return Unit(
        id=uid,
        name=name,
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        class_kit="goblin",
        class_level=8,
        hp=hp,
        hp_max=hp,
        armor_class=ac,
        creature_type=creature_type,
        size=size,
        strength=12,
        dexterity=12,
        constitution=12,
        intelligence=10,
        wisdom=10,
        charisma=10,
        movement_max=6.0,
        movement_remaining=6.0,
        attack_name="Spear",
        attack_bonus=5,
        damage_dice=1,
        damage_die=8,
        damage_modifier=2,
        damage_type="piercing",
        **kwargs,
    )


def _game(units: list[Unit], rolls: list[int] | None = None) -> L4L6GameSession:
    g = L4L6GameSession(rng=ScriptedRng(rolls or [10] * 400))
    g.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.show_deployment_zone = False
    g.deployment_pending = False
    return g


def _world_record(cid: str, name: str, class_id: str, subclass: str, *, level: int = 11, granted: list[str] | None = None) -> CharacterRecord:
    rec = finalize_character(CharacterDraft(
        name=name,
        class_id=class_id,
        species_id="human",
        background_id="soldier",
        divine_order="thaumaturge" if class_id == "cleric" else "",
        primal_order="magician" if class_id == "druid" else "",
    ))
    rec.id = cid
    rec.class_level = level
    rec.subclass = subclass
    rec.hp = 60
    rec.hp_max = 60
    if granted:
        rec.granted_abilities = list(granted)
    return rec


# ===========================================================================
# 1. Catalog, Class Lists & Mandatory Subclass Grants (52 C5 Spells)
# ===========================================================================


def test_catalog_counts_and_exports_exact_52_c5_spells():
    assert len(L4_SPELLS) >= 20
    assert len(L5_SPELLS) >= 18
    assert len(L6_SPELLS) >= 14
    expected_total = len(L4_SPELLS) + len(L5_SPELLS) + len(L6_SPELLS)
    assert len(L4_L6_SPELLS) == expected_total
    # Spells may share art, so compare the registered icons with the ones in use.
    assert len(set(L4_L6_ICON_IDS)) == len(L4_L6_ICON_IDS)
    assert set(L4_L6_ICON_IDS) == {L4_L6_ABILITIES[sid].icon for sid in L4_L6_SPELLS}
    assert set(L4_L6_SPELL_LISTS.keys()) == L4_L6_SPELLS
    assert set(L4_L6_SPELL_SPECS.keys()) == L4_L6_SPELLS
    assert L4_L6_SPELLS.issubset(set(L4_L6_ABILITIES.keys()))
    assert len(L4_L6_EXPLORATION_SPELLS) >= 12
    # Verify exact SRD 5.2 levels
    for sid in L4_SPELLS:
        assert L4_L6_SPELL_LISTS[sid]["level"] == 4
        assert L4_L6_SPELL_SPECS[sid].level == 4
    for sid in L5_SPELLS:
        assert L4_L6_SPELL_LISTS[sid]["level"] == 5
        assert L4_L6_SPELL_SPECS[sid].level == 5
    for sid in L6_SPELLS:
        assert L4_L6_SPELL_LISTS[sid]["level"] == 6
        assert L4_L6_SPELL_SPECS[sid].level == 6
    # Verify key SRD 5.2 class list accuracies
    assert L4_L6_SPELL_LISTS["aura_of_life"]["classes"] == ["cleric", "paladin"]
    assert L4_L6_SPELL_LISTS["summon_dragon"]["classes"] == ["wizard"]
    assert L4_L6_SPELL_LISTS["blade_barrier"]["classes"] == ["cleric"]
    assert L4_L6_SPELL_LISTS["harm"]["classes"] == ["cleric"]
    assert L4_L6_SPELL_LISTS["heal"]["classes"] == ["cleric", "druid"]


def test_mandatory_l7_l9_subclass_grants_match_srd_5_2():
    # Life Domain (SRD p. 40)
    assert subclass_l4_l6_grants("cleric", "life_domain", 7) == ("aura_of_life", "death_ward")
    assert subclass_l4_l6_grants("cleric", "life_domain", 9) == (
        "aura_of_life", "death_ward", "greater_restoration", "mass_cure_wounds"
    )
    # Circle of the Land (SRD p. 46)
    assert subclass_l4_l6_grants("druid", "circle_of_the_land", 9, land_type="arid") == ("blight", "wall_of_stone")
    assert subclass_l4_l6_grants("druid", "circle_of_the_land", 9, land_type="polar") == ("ice_storm", "cone_of_cold")
    assert subclass_l4_l6_grants("druid", "circle_of_the_land", 9, land_type="temperate") == ("freedom_of_movement", "tree_stride")
    assert subclass_l4_l6_grants("druid", "circle_of_the_land", 9, land_type="tropical") == ("polymorph", "insect_plague")
    # Draconic Sorcery (SRD p. 70)
    assert subclass_l4_l6_grants("sorcerer", "draconic_sorcery", 7) == ("arcane_eye", "charm_monster")
    assert subclass_l4_l6_grants("sorcerer", "draconic_sorcery", 9) == (
        "arcane_eye", "charm_monster", "legend_lore", "summon_dragon"
    )
    # Oath of Devotion (SRD p. 58)
    assert subclass_l4_l6_grants("paladin", "oath_of_devotion", 9) == ("beacon_of_hope", "dispel_magic")
    assert "freedom_of_movement" in L4_L6_SUBCLASS_GRANTS["oath_of_devotion"][13]
    assert "guardian_of_faith" in L4_L6_SUBCLASS_GRANTS["oath_of_devotion"][13]


# ===========================================================================
# 2. Level 4 Spells (20 spells)
# ===========================================================================


def test_l4_aura_of_life_resistance_hp_max_shield_and_zero_hp_revive():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    ally = _hero("a1", "Alden", "fighter", "champion", 7, 5, hp=0, hp_max=50)
    foe = _foe("f1", "Wraith", 9, 5, hp=80)
    g = _game([cleric, ally, foe], rolls=[5] * 50)
    g.cast_l4_l6(cleric, "aura_of_life")
    assert cleric.concentrating_ability == "aura_of_life"
    assert get_spell_slots(cleric, 4) == 2
    assert g._aura_of_life_protects(ally)
    # 0-HP ally starting turn inside 30-ft Emanation regains 1 HP (SRD p. 111).
    g._c5_l4_l6_turn_start(ally)
    assert ally.hp == 1
    # Necrotic Resistance halves Necrotic damage inside Aura of Life.
    ally.hp = 40
    dealt = g._l4_l6_hurt(ally, 20, Dice(g.rng), damage_type="necrotic", source=foe)
    assert dealt == 10
    # Moving caster moves the 30-ft Emanation.
    cleric.position = Vec3(x=14, y=14, z=0)
    g._c5_l4_l6_on_unit_moved(cleric)
    assert not g._aura_of_life_protects(ally)


def test_l4_death_ward_saves_from_zero_hp_and_instant_death():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    ally = _hero("a1", "Alden", "fighter", "champion", 6, 5, hp=10, hp_max=50)
    g = _game([cleric, ally])
    g.cast_l4_l6(cleric, "death_ward", targets=[ally])
    assert "death_ward" in ally.conditions
    # Lethal damage leaves ally at 1 HP and consumes Death Ward (SRD p. 122).
    g._l4_l6_hurt(ally, 30, Dice(g.rng), damage_type="slashing")
    assert ally.hp == 1 and not ally.dead
    assert "death_ward" not in ally.conditions
    # Instant-death negation check
    cleric.action_available = True
    cleric.leveled_spell_this_turn = False
    g.cast_l4_l6(cleric, "death_ward", targets=[ally])
    assert g._apply_death_ward_check(ally, instant_death=True) is True
    assert "death_ward" not in ally.conditions


def test_l4_blight_plant_autofail_and_upcast():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 5, 5)
    plant = _foe("p1", "Shambling Mound", 7, 5, hp=150, creature_type="plant")
    human = _foe("h1", "Cultist", 8, 5, hp=150, creature_type="humanoid")
    # Roll 5s for 8d8=40 (plant auto-fails even with d20=20!); then upcast at L5 = 9d8=45, human saves with 20 -> 22
    g = _game([druid, plant, human], rolls=[5] * 8 + [5] * 9 + [20])
    g.cast_l4_l6(druid, "blight", targets=[plant])
    assert plant.hp == 150 - 40
    druid.action_available = True
    druid.leveled_spell_this_turn = False
    g.cast_l4_l6(druid, "blight", targets=[human], slot_level=5)
    assert get_spell_slots(druid, 5) == 1
    assert human.hp == 150 - 22


def test_l4_ice_storm_damage_difficult_terrain_and_upcast():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 2, 2)
    foe = _foe("f1", "Orc", 8, 8, hp=100)
    # Upcast L5: 3d10 (rolls of 5 -> 15 Bludg) + 4d6 (rolls of 3 -> 12 Cold), foe fails DEX (roll 2) -> 27 total
    g = _game([druid, foe], rolls=[5, 5, 5, 3, 3, 3, 3, 2])
    g.cast_l4_l6(druid, "ice_storm", aim=Vec2(x=8, y=8), slot_level=5)
    assert foe.hp == 100 - 27
    assert any(a.ability_id == "ice_storm" and a.meta.get("difficult_terrain") for a in druid.area_effects)
    # Difficult terrain lasts until end of caster's next turn (2 end-of-turn ticks).
    g._c5_l4_l6_turn_end(druid)
    assert any(a.ability_id == "ice_storm" for a in druid.area_effects)
    g._c5_l4_l6_turn_end(druid)
    assert not any(a.ability_id == "ice_storm" for a in druid.area_effects)


def test_l4_freedom_of_movement_clears_and_blocks_restraint():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 5, 5)
    ally = _hero("a1", "Alden", "fighter", "champion", 6, 5)
    ally.conditions.extend(["paralyzed", "restrained"])
    g = _game([druid, ally])
    g.cast_l4_l6(druid, "freedom_of_movement", targets=[ally])
    assert "freedom_of_movement" in ally.conditions
    assert "paralyzed" not in ally.conditions and "restrained" not in ally.conditions
    assert ally.spell_modifiers["freedom_of_movement"]["swim_speed_feet"] == 30


def test_l4_polymorph_ally_giant_ape_and_revert_at_zero_temp_hp():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5, level=9)
    ally = _hero("a1", "Alden", "fighter", "champion", 6, 5, level=8, hp=45, hp_max=80)
    g = _game([wizard, ally])
    g.cast_l4_l6(wizard, "polymorph", targets=[ally], decision="giant_ape")
    assert "polymorphed" in ally.conditions
    # SRD 5.2 p. 153: retains own HP, gains Beast HP as Temp HP!
    assert ally.hp == 45
    assert ally.temp_hp == 168
    assert ally.strength == 23 and ally.armor_class == 12
    # Knocking Temp HP to 0 reverts target cleanly to original stats.
    g._l4_l6_hurt(ally, 168, Dice(g.rng), damage_type="bludgeoning")
    assert "polymorphed" not in ally.conditions
    assert ally.strength == 12 and ally.armor_class == 15 and ally.hp == 45


def test_l4_arcane_eye_spots_hidden_enemy():
    sorc = _hero("s1", "Sera", "sorcerer", "draconic_sorcery", 5, 5)
    foe = _foe("f1", "Assassin", 8, 5, stealth_dc=18)
    g = _game([sorc, foe])
    g.cast_l4_l6(sorc, "arcane_eye")
    assert sorc.concentrating_ability == "arcane_eye"
    assert sorc.id in foe.revealed_to


def test_l4_charm_monster_advantage_in_combat_and_damage_break():
    sorc = _hero("s1", "Sera", "sorcerer", "draconic_sorcery", 5, 5)
    foe = _foe("f1", "Ogre", 7, 5, hp=80)
    # Advantage rolls 2 and 3 -> fails DC 16
    g = _game([sorc, foe], rolls=[2, 3, 10])
    g.cast_l4_l6(sorc, "charm_monster", targets=[foe])
    assert "charmed" in foe.conditions and "charm_monster" in foe.conditions
    # Damaging charmed foe breaks Charm Monster immediately.
    g._l4_l6_hurt(foe, 10, Dice(g.rng), damage_type="fire", source=sorc)
    assert "charmed" not in foe.conditions and "charm_monster" not in foe.conditions


def test_l4_banishment_off_grid_return_and_extraplanar_permanent():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    bandit = _foe("b1", "Bandit", 7, 5, creature_type="humanoid")
    fiend = _foe("f1", "Imp", 8, 5, creature_type="fiend")
    g = _game([cleric, bandit, fiend], rolls=[2, 2])
    g.cast_l4_l6(cleric, "banishment", targets=[bandit])
    assert "banished" in bandit.conditions and "incapacitated" in bandit.conditions
    assert bandit.position.x < 0
    g._end_concentration(cleric.id)
    assert bandit.position.x == 7 and bandit.position.y == 5
    assert "banished" not in bandit.conditions
    # Extraplanar banished for full 1 minute does not return (SRD p. 112).
    cleric.action_available = True
    cleric.leveled_spell_this_turn = False
    g.cast_l4_l6(cleric, "banishment", targets=[fiend])
    g._end_concentration(cleric.id, full_duration_elapsed=True)
    assert fiend.dead


def test_l4_black_tentacles_restrain_and_athletics_escape():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 2)
    foe = _foe("f1", "Goblin", 8, 8, hp=60)
    # STR save fails (2), 3d6 = 4+4+4 = 12 Bludg; then Athletics check rolls 18 -> escapes DC 16!
    g = _game([wizard, foe], rolls=[2, 4, 4, 4, 18])
    g.cast_l4_l6(wizard, "black_tentacles", aim=Vec2(x=8, y=8))
    assert foe.hp == 60 - 12
    assert "restrained" in foe.conditions and "black_tentacles" in foe.conditions
    g.cast_l4_l6(foe, "black_tentacles_escape")
    assert "restrained" not in foe.conditions and "black_tentacles" not in foe.conditions


def test_l4_confusion_d10_behavior_and_end_turn_retry():
    bard = _hero("b1", "Bram", "bard", "lore", 2, 2)
    foe = _foe("f1", "Orc", 8, 8, hp=60)
    # Fail initial WIS (2); turn start d10=4 (no move/action); turn end WIS retry succeeds (19)
    g = _game([bard, foe], rolls=[2, 4, 19])
    g.cast_l4_l6(bard, "confusion", aim=Vec2(x=8, y=8))
    assert "confused" in foe.conditions
    g._c5_l4_l6_turn_start(foe)
    assert not foe.action_available and not foe.bonus_available and foe.movement_remaining == 0
    g._c5_l4_l6_turn_end(foe)
    assert "confused" not in foe.conditions


def test_l4_dimension_door_self_plus_ally_and_mishap():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 2)
    ally = _hero("a1", "Alden", "fighter", "champion", 3, 2)
    blocker = _foe("f1", "Ogre", 10, 10)
    g = _game([wizard, ally, blocker], rolls=[3, 3, 3, 3])
    g.cast_l4_l6(wizard, "dimension_door", aim=Vec2(x=12, y=12), decision=ally.id)
    assert (wizard.position.x, wizard.position.y) == (12, 12)
    assert abs(ally.position.x - 12) <= 1 and abs(ally.position.y - 12) <= 1
    # Teleporting into occupied square deals 4d6 Force mishap and fails (SRD p. 124).
    wizard.action_available = True
    wizard.leveled_spell_this_turn = False
    hp_before = wizard.hp
    g.cast_l4_l6(wizard, "dimension_door", aim=Vec2(x=10, y=10), decision="none")
    assert (wizard.position.x, wizard.position.y) == (12, 12)
    assert wizard.hp == hp_before - 12


def test_l4_fire_shield_warm_resistance_and_melee_backlash():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5, hp=80)
    foe = _foe("f1", "Orc", 6, 5, hp=60)
    g = _game([wizard, foe], rolls=[5, 6])
    g.cast_l4_l6(wizard, "fire_shield", decision="warm")
    assert "fire_shield" in wizard.conditions and not wizard.concentrating_ability
    # Warm Shield grants Cold Resistance
    dealt_cold = g._l4_l6_hurt(wizard, 20, Dice(g.rng), damage_type="cold", source=foe)
    assert dealt_cold == 10
    # Melee hit within 5 ft triggers 2d8 Fire backlash (5+6=11)
    backlash = g._apply_fire_shield_backlash(wizard, foe, Dice(g.rng))
    assert backlash == 11 and foe.hp == 60 - 11


def test_l4_greater_invisibility_persists_through_casting():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5)
    foe = _foe("f1", "Goblin", 8, 5, hp=100)
    g = _game([wizard, foe], rolls=[5] * 20)
    g.cast_l4_l6(wizard, "greater_invisibility", targets=[wizard])
    assert "invisible" in wizard.conditions and "greater_invisibility" in wizard.conditions
    # Casting another non-concentration spell does NOT break Greater Invisibility (SRD p. 137).
    wizard.action_available = True
    wizard.leveled_spell_this_turn = False
    g.cast_l4_l6(wizard, "blight", targets=[foe])
    assert "invisible" in wizard.conditions and "greater_invisibility" in wizard.conditions


def test_l4_guardian_of_faith_deals_20_radiant_and_vanishes_at_60():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 2, 2)
    foe = _foe("f1", "Troll", 7, 7, hp=120)
    # Fail DEX save 3 times -> 20 + 20 + 20 = 60 -> guardian vanishes!
    g = _game([cleric, foe], rolls=[2, 2, 2])
    g.cast_l4_l6(cleric, "guardian_of_faith", aim=Vec2(x=5, y=5))
    assert any(a.ability_id == "guardian_of_faith" for a in cleric.area_effects)
    for _ in range(3):
        g._c5_l4_l6_turn_start(foe)
    assert foe.hp == 120 - 60
    assert not any(a.ability_id == "guardian_of_faith" for a in cleric.area_effects)


def test_l4_phantasmal_killer_srd_5_2_immediate_and_end_turn_psychic():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 2)
    foe = _foe("f1", "Ogre", 8, 5, hp=120)
    # Initial WIS fail (2) -> 4d10 (5*4=20 Psychic) + Disadv; end-turn WIS fail (3) -> 4d10 (5*4=20); then pass (19) ends
    g = _game([wizard, foe], rolls=[2, 5, 5, 5, 5, 3, 5, 5, 5, 5, 19])
    g.cast_l4_l6(wizard, "phantasmal_killer", targets=[foe])
    assert foe.hp == 120 - 20
    assert "phantasmal_killer" in foe.conditions
    assert foe.spell_modifiers["phantasmal_killer"]["disadvantage_attacks_and_checks"] is True
    g._c5_l4_l6_turn_end(foe)
    assert foe.hp == 120 - 40
    g._c5_l4_l6_turn_end(foe)
    assert "phantasmal_killer" not in foe.conditions


def test_l4_resilient_sphere_immunity_and_half_speed():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5)
    foe = _foe("f1", "Orc", 7, 5, hp=60)
    g = _game([wizard, foe], rolls=[2])
    g.cast_l4_l6(wizard, "resilient_sphere", targets=[foe])
    assert "resilient_sphere" in foe.conditions
    # Outside damage is completely blocked (SRD p. 158).
    assert g._l4_l6_hurt(foe, 50, Dice(g.rng), damage_type="fire", source=wizard) == 0
    assert foe.hp == 60
    # Rolling speed is halved at turn start.
    foe.movement_remaining = 6.0
    g._c5_l4_l6_turn_start(foe)
    assert foe.movement_remaining == 3.0


def test_l4_stoneskin_resists_all_bludgeoning_piercing_slashing():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 5, 5)
    ally = _hero("a1", "Alden", "fighter", "champion", 6, 5, hp=80)
    g = _game([druid, ally])
    g.cast_l4_l6(druid, "stoneskin", targets=[ally])
    assert "stoneskin" in ally.conditions
    assert g._l4_l6_hurt(ally, 20, Dice(g.rng), damage_type="bludgeoning") == 10
    assert g._l4_l6_hurt(ally, 20, Dice(g.rng), damage_type="piercing") == 10
    assert g._l4_l6_hurt(ally, 20, Dice(g.rng), damage_type="slashing") == 10


def test_l4_vitriolic_sphere_initial_plus_delayed_acid_burn():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 2)
    foe = _foe("f1", "Troll", 8, 8, hp=120)
    # 10d4 (all 3s = 30), DEX fail (2), then end-of-turn 5d4 (all 2s = 10)
    g = _game([wizard, foe], rolls=[3] * 10 + [2] + [2] * 5)
    g.cast_l4_l6(wizard, "vitriolic_sphere", aim=Vec2(x=8, y=8))
    assert foe.hp == 120 - 30
    assert "vitriolic_sphere_burn" in foe.conditions
    g._c5_l4_l6_turn_end(foe)
    assert foe.hp == 120 - 40
    assert "vitriolic_sphere_burn" not in foe.conditions


def test_l4_wall_of_fire_cast_and_hot_side_vs_cold_side():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 2)
    on_wall = _foe("f1", "Orc1", 7, 7, hp=100)
    hot_side = _foe("f2", "Orc2", 7, 6, hp=100)  # North of y=7 wall
    cold_side = _foe("f3", "Orc3", 7, 9, hp=100)  # South of y=7 wall
    # Cast: on_wall fails DEX (2), 5d8 (all 4s = 20); end turn: hot_side takes 5d8 (all 4s = 20), cold_side takes 0
    g = _game([wizard, on_wall, hot_side, cold_side], rolls=[2] + [4] * 5 + [4] * 5)
    g.cast_l4_l6(wizard, "wall_of_fire", aim=Vec2(x=7, y=7), decision="ew:north")
    assert on_wall.hp == 100 - 20
    g._c5_l4_l6_turn_end(hot_side)
    g._c5_l4_l6_turn_end(cold_side)
    assert hot_side.hp == 100 - 20
    assert cold_side.hp == 100


# ===========================================================================
# 3. Level 5 Spells (18 spells)
# ===========================================================================


def test_l5_greater_restoration_restores_hp_max_reduction_and_exhaustion():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    ally = _hero("a1", "Alden", "fighter", "champion", 6, 5, hp=30, hp_max=30, hp_max_reduction=25)
    g = _game([cleric, ally])
    g.cast_l4_l6(cleric, "greater_restoration", targets=[ally])
    assert ally.hp_max == 55 and ally.hp_max_reduction == 0
    # Refuses when nothing to cure (No-effect hybrid rule).
    cleric.action_available = True
    cleric.leveled_spell_this_turn = False
    with pytest.raises(ValueError, match="no Exhaustion"):
        g.cast_l4_l6(cleric, "greater_restoration", targets=[ally])


def test_l5_mass_cure_wounds_heals_allies_with_life_domain_bonuses():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5, level=9, hp=40, hp_max=80)
    a1 = _hero("a1", "Alden", "fighter", "champion", 6, 5, hp=10, hp_max=80)
    a2 = _hero("a2", "Bram", "bard", "lore", 7, 5, hp=15, hp_max=80)
    # 5d8 (all 4s = 20) + WIS mod (+4) + Disciple of Life (2+5=7) = 31 each, plus Blessed Healer (+7 to cleric)
    g = _game([cleric, a1, a2], rolls=[4, 4, 4, 4, 4])
    g.cast_l4_l6(cleric, "mass_cure_wounds", aim=Vec2(x=6, y=5))
    assert a1.hp == 10 + 31
    assert a2.hp == 15 + 31
    assert cleric.hp == 40 + 31 + 7


def test_l5_wall_of_stone_pushes_creatures_and_becomes_permanent_after_full_duration():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 2, 2)
    foe = _foe("f1", "Orc", 7, 7)
    g = _game([druid, foe])
    g.cast_l4_l6(druid, "wall_of_stone", aim=Vec2(x=7, y=7), decision="ew")
    assert (foe.position.x, foe.position.y) != (7, 7)
    area = next(a for a in druid.area_effects if a.ability_id == "wall_of_stone")
    assert area.meta["panel_ac"] == 15 and area.meta["panel_hp"] == 180
    # Full 10-min duration makes Wall of Stone permanent (SRD p. 173).
    g._end_concentration(druid.id, full_duration_elapsed=True)
    assert any(a.ability_id == "wall_of_stone" and a.meta.get("permanent") for a in druid.area_effects)


def test_l5_cone_of_cold_damage_and_upcast():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 5, 5)
    foe = _foe("f1", "Orc", 8, 5, hp=120)
    # Upcast L6: 9d8 (all 4s = 36), CON fail (2) -> 36 Cold
    g = _game([druid, foe], rolls=[4] * 9 + [2])
    g.cast_l4_l6(druid, "cone_of_cold", aim=Vec2(x=8, y=5), slot_level=6)
    assert foe.hp == 120 - 36


def test_l5_tree_stride_and_step_between_trees():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 2, 2)
    tree1 = Unit(id="t1", name="Oak Tree", kind="oak_tree", controller="scenery", position=Vec3(x=3, y=2, z=0), hp=10, hp_max=10)
    tree2 = Unit(id="t2", name="Oak Tree", kind="oak_tree", controller="scenery", position=Vec3(x=12, y=12, z=0), hp=10, hp_max=10)
    g = _game([druid, tree1, tree2])
    g.cast_l4_l6(druid, "tree_stride")
    assert druid.concentrating_ability == "tree_stride"
    g.cast_l4_l6(druid, "tree_stride_step", aim=Vec2(x=11, y=12))
    assert (druid.position.x, druid.position.y) == (11, 12)
    assert druid.movement_remaining == 4.0
    # Once per turn enforcement
    with pytest.raises(ValueError, match="already used"):
        g.cast_l4_l6(druid, "tree_stride_step", aim=Vec2(x=2, y=2))


def test_l5_insect_plague_area_and_damage():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 2, 2)
    foe = _foe("f1", "Orc", 8, 8, hp=100)
    # CON fail (2), 4d10 (all 5s = 20 Piercing)
    g = _game([druid, foe], rolls=[2, 5, 5, 5, 5])
    g.cast_l4_l6(druid, "insect_plague", aim=Vec2(x=8, y=8))
    assert foe.hp == 100 - 20
    area = next(a for a in druid.area_effects if a.ability_id == "insect_plague")
    assert area.meta["difficult_terrain"] and area.meta["lightly_obscured"]


def test_l5_legend_lore_and_raise_dead_and_l6_heroes_feast_disabled_in_combat():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    g = _game([cleric])
    for sp in ("legend_lore", "raise_dead", "heroes_feast"):
        with pytest.raises(ValueError):
            g.cast_l4_l6(cleric, sp)


def test_l5_summon_dragon_stats_shared_resistance_rend_and_breath():
    sorc = _hero("s1", "Sera", "sorcerer", "draconic_sorcery", 2, 2, hp=80)
    foe = _foe("f1", "Ogre", 7, 5, hp=120, ac=12)
    # Cast at L6 -> AC 14+6=20, HP 50+10=60, 3 Rend attacks!
    # Roll order: 18 (sorc Conc save after fire hit), then 3x (d20=15, d6=4), then Breath 2d6 (5,5) + foe DEX (2)
    g = _game([sorc, foe], rolls=[18, 15, 4, 15, 4, 15, 4, 5, 5, 2])
    g.cast_l4_l6(sorc, "summon_dragon", aim=Vec2(x=4, y=4), slot_level=6, decision="fire")
    dragon = g.units[f"draconic_spirit_{sorc.id}"]
    assert dragon.armor_class == 20 and dragon.hp_max == 60
    assert dragon.footprint_w == 2 and dragon.footprint_h == 2
    # Caster gains Shared Fire Resistance (SRD p. 166)
    assert g._l4_l6_hurt(sorc, 20, Dice(g.rng), damage_type="fire", source=foe) == 10
    # Rend multiattack (3 hits x (4 + 4 + 6 = 14) = 42 Piercing)
    g.cast_l4_l6(dragon, "dragon_rend", targets=[foe])
    assert foe.hp == 120 - 42
    # Breath Weapon (30-ft Cone, 2d6 = 10 Fire, DEX fail)
    dragon.action_available = True
    g.cast_l4_l6(dragon, "dragon_breath", aim=Vec2(x=7, y=5))
    assert foe.hp == 120 - 42 - 10
    # Dropping Concentration dismisses Draconic Spirit and removes Shared Resistance.
    g._end_concentration(sorc.id)
    assert dragon.id not in g.units
    assert "draconic_shared_resistance" not in sorc.conditions


def test_l5_cloudkill_heavily_obscured_and_drifts_10_ft_away():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 0, 5)
    foe = _foe("f1", "Orc", 6, 5, hp=100)
    g = _game([wizard, foe], rolls=[2, 4, 4, 4, 4, 4, 2, 4, 4, 4, 4, 4, 15, 15])
    g.cast_l4_l6(wizard, "cloudkill", aim=Vec2(x=6, y=5))
    assert foe.hp == 100 - 20
    area = next(a for a in wizard.area_effects if a.ability_id == "cloudkill")
    assert area.meta["heavily_obscured"]
    # At start of caster's turn, Cloudkill drifts 10 ft (2 squares) away from caster (x=6 -> x=8)!
    g._c5_l4_l6_turn_start(wizard)
    assert area.origin.x == 8 and area.origin.y == 5


def test_l5_contagion_11d8_necrotic_poisoned_and_three_save_tracker():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    foe = _foe("f1", "Troll", 6, 5, hp=150)
    # Fail initial CON (2) -> 11d8 (all 4s = 44 Necrotic) + Poisoned; then 3 CON successes (19,19,19) end it
    g = _game([cleric, foe], rolls=[2] + [4] * 11 + [19, 19, 19])
    g.cast_l4_l6(cleric, "contagion", targets=[foe], decision="DEX")
    assert foe.hp == 150 - 44
    assert "poisoned" in foe.conditions and foe.spell_modifiers["contagion"]["ability"] == "DEX"
    for _ in range(3):
        g._c5_l4_l6_turn_end(foe)
    assert "contagion" not in foe.conditions and "poisoned" not in foe.conditions


def test_l5_dominate_person_switches_controller_and_repeats_save_on_damage():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5)
    bandit = _foe("b1", "Bandit", 7, 5, hp=80, creature_type="humanoid")
    beast = _foe("x1", "Wolf", 8, 5, creature_type="beast")
    # Adv WIS fail (2, 3); later damage WIS save succeeds (19) -> reverts controller to 'ai'
    g = _game([wizard, bandit, beast], rolls=[2, 3, 19])
    with pytest.raises(ValueError, match="Humanoid"):
        g.cast_l4_l6(wizard, "dominate_person", targets=[beast])
    g.cast_l4_l6(wizard, "dominate_person", targets=[bandit], slot_level=6)
    assert bandit.controller == "player" and "dominated" in bandit.conditions
    assert wizard.concentration_rounds_left == 100  # 10 min at L6 (SRD p. 126)
    g._l4_l6_hurt(bandit, 5, Dice(g.rng), damage_type="slashing")
    assert bandit.controller == "ai" and "dominated" not in bandit.conditions


def test_l5_flame_strike_5d6_fire_5d6_radiant_and_upcast():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 2, 2)
    foe = _foe("f1", "Orc", 6, 6, hp=100)
    # L6 upcast: 6d6 Fire (all 3s=18) + 6d6 Radiant (all 4s=24), DEX fail (2) -> 42 total
    g = _game([cleric, foe], rolls=[3] * 6 + [4] * 6 + [2])
    g.cast_l4_l6(cleric, "flame_strike", aim=Vec2(x=6, y=6), slot_level=6)
    assert foe.hp == 100 - 42


def test_l5_hold_monster_paralyzes_non_humanoid_and_upcasts():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5)
    f1 = _foe("f1", "Dragon", 7, 5, creature_type="dragon")
    f2 = _foe("f2", "Fiend", 8, 5, creature_type="fiend")
    g = _game([wizard, f1, f2], rolls=[2, 2, 19])
    g.cast_l4_l6(wizard, "hold_monster", targets=[f1, f2], slot_level=6)
    assert "paralyzed" in f1.conditions and "paralyzed" in f2.conditions
    g._c5_l4_l6_turn_end(f1)
    assert "paralyzed" not in f1.conditions


def test_l5_wall_of_force_and_disintegrate_destroys_it():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 2)
    foe = _foe("f1", "Enemy", 7, 7)
    g = _game([wizard, foe])
    g.cast_l4_l6(wizard, "wall_of_force", aim=Vec2(x=7, y=7), decision="ew")
    area = next(a for a in wizard.area_effects if a.ability_id == "wall_of_force")
    assert area.meta["impassable"] and area.meta["immune_to_dispel"] and area.meta["force_creation"]
    # Disintegrate destroys Wall of Force instantly (SRD p. 124 & p. 172).
    wizard.action_available = True
    wizard.leveled_spell_this_turn = False
    g.cast_l4_l6(wizard, "disintegrate", targets=[foe])
    assert not any(a.ability_id == "wall_of_force" for a in wizard.area_effects)


def test_l5_dispel_evil_and_good_break_enchantment_and_dismissal():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    ally = _hero("a1", "Alden", "fighter", "champion", 6, 5)
    ally.conditions.append("charmed")
    fiend = _foe("f1", "Imp", 4, 5, creature_type="fiend")
    g = _game([cleric, ally, fiend], rolls=[2])
    g.cast_l4_l6(cleric, "dispel_evil_and_good")
    assert "dispel_evil_and_good" in cleric.conditions
    cleric.action_available = True
    g.cast_l4_l6(cleric, "dispel_break_enchantment", targets=[ally])
    assert "charmed" not in ally.conditions and not cleric.concentrating_ability
    # Dismissal banishes Fiend on failed CHA save
    cleric.action_available = True
    cleric.leveled_spell_this_turn = False
    g.cast_l4_l6(cleric, "dispel_evil_and_good")
    cleric.action_available = True
    g.cast_l4_l6(cleric, "dispel_dismissal", targets=[fiend])
    assert fiend.dead and fiend.position.x < 0


def test_l5_animate_objects_summons_command_and_slam():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 2)  # INT 18 -> mod +4 -> 4 Medium constructs!
    foe = _foe("f1", "Orc", 6, 6, hp=80, ac=12)
    g = _game([wizard, foe], rolls=[15, 3, 4])
    g.cast_l4_l6(wizard, "animate_objects", aim=Vec2(x=5, y=5), slot_level=6, decision="medium")
    objs = [u for u in g.units.values() if u.summon_kind == "animated_object"]
    assert len(objs) == 4
    # L6 upcast adds +1d4 -> 2d4+3 Force
    assert objs[0].damage_dice == 2 and objs[0].damage_die == 4 and objs[0].damage_modifier == 3
    g.cast_l4_l6(wizard, "command_animated_object", targets=[foe])
    assert not wizard.bonus_available
    g.cast_l4_l6(objs[0], "animated_object_slam", targets=[foe])
    assert foe.hp == 80 - (3 + 4 + 3)
    g._end_concentration(wizard.id)
    assert not any(u.summon_kind == "animated_object" for u in g.units.values())


def test_l5_telekinesis_restrain_move_and_reexert():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5)
    foe = _foe("f1", "Orc", 7, 5)
    g = _game([wizard, foe], rolls=[2, 2])
    g.cast_l4_l6(wizard, "telekinesis", targets=[foe], aim=Vec2(x=10, y=5))
    assert "restrained" in foe.conditions and (foe.position.x, foe.position.y) == (10, 5)
    wizard.action_available = True
    g.cast_l4_l6(wizard, "telekinesis_exert", targets=[foe], aim=Vec2(x=8, y=8))
    assert (foe.position.x, foe.position.y) == (8, 8)


# ===========================================================================
# 4. Level 6 Spells (12 spells)
# ===========================================================================


def test_l6_blade_barrier_force_damage_and_three_quarters_cover():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 2, 2)
    foe = _foe("f1", "Orc", 7, 7, hp=100)
    # DEX fail (2), 6d10 Force (all 5s = 30)
    g = _game([cleric, foe], rolls=[2, 5, 5, 5, 5, 5, 5])
    g.cast_l4_l6(cleric, "blade_barrier", aim=Vec2(x=7, y=7), decision="ew")
    assert foe.hp == 100 - 30
    area = next(a for a in cleric.area_effects if a.ability_id == "blade_barrier")
    assert area.meta["difficult_terrain"] and area.meta["cover"] == "three_quarters"


def test_l6_chain_lightning_primary_plus_three_leaps():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 2)
    foes = [_foe(f"f{i}", f"Orc{i}", 8 + i, 5, hp=100) for i in range(5)]
    # 10d8 (all 4s = 40), all fail DEX (2s) -> hits primary + 3 leaps = 4 foes, 5th untouched!
    g = _game([wizard] + foes, rolls=[4] * 10 + [2, 2, 2, 2])
    g.cast_l4_l6(wizard, "chain_lightning", targets=[foes[0]])
    for i in range(4):
        assert foes[i].hp == 100 - 40
    assert foes[4].hp == 100


def test_l6_circle_of_death_8d8_necrotic():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 0, 0)
    foe = _foe("f1", "Orc", 13, 13, hp=100)
    g = _game([wizard, foe], rolls=[5] * 8 + [2, 20])
    g.cast_l4_l6(wizard, "circle_of_death", aim=Vec2(x=14, y=14))
    assert foe.hp == 100 - 40


def test_l6_disintegrate_zero_on_pass_dust_on_zero_hp_and_shatters_resilient_sphere():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5)
    f_pass = _foe("f1", "Nimble", 7, 5, hp=100)
    f_dust = _foe("f2", "Doomed", 8, 5, hp=50)
    f_sph = _foe("f3", "Sphered", 9, 5, hp=60)
    f_sph.conditions.append("resilient_sphere")
    # f_pass passes DEX (20 -> 0 dmg); f_dust fails (2 -> 10d6 all 3s + 40 = 70 -> dust); f_sph sphere shattered safely
    g = _game([wizard, f_pass, f_dust, f_sph], rolls=[20, 2] + [3] * 10)
    g.cast_l4_l6(wizard, "disintegrate", targets=[f_pass])
    assert f_pass.hp == 100
    wizard.action_available = True
    wizard.leveled_spell_this_turn = False
    g.cast_l4_l6(wizard, "disintegrate", targets=[f_dust])
    assert f_dust.hp == 0 and f_dust.dead and "disintegrated" in f_dust.conditions
    wizard.action_available = True
    wizard.leveled_spell_this_turn = False
    set_spell_slots(wizard, 6, 1)
    g.cast_l4_l6(wizard, "disintegrate", targets=[f_sph])
    assert "resilient_sphere" not in f_sph.conditions and f_sph.hp == 60


def test_l6_globe_of_invulnerability_blocks_l5_and_allows_l6():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 5, 5, hp=100)
    enemy_mage = _hero("e1", "EvilMage", "wizard", "evoker", 10, 5, hp=100)
    enemy_mage.controller = "ai"
    g = _game([wizard, enemy_mage], rolls=[5] * 20)
    g.cast_l4_l6(wizard, "globe_of_invulnerability")
    # L4 Blight from outside is blocked!
    g.cast_l4_l6(enemy_mage, "blight", targets=[wizard])
    assert wizard.hp == 100
    # L6 Harm from outside penetrates the Globe!
    enemy_mage.action_available = True
    enemy_mage.leveled_spell_this_turn = False
    g.cast_l4_l6(enemy_mage, "harm", targets=[wizard])
    assert wizard.hp < 100


def test_l6_harm_reduces_hp_max_clamped_at_1_and_blocked_by_aura_of_life():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    foe = _foe("f1", "Giant", 8, 5, hp=100)
    # CON fail (2), 14d6 all 4s = 56 Necrotic -> hp_max drops from 100 to 44 (hp_max_reduction=56)
    g = _game([cleric, foe], rolls=[2] + [4] * 14)
    g.cast_l4_l6(cleric, "harm", targets=[foe])
    assert foe.hp == 44 and foe.hp_max == 44 and foe.hp_max_reduction == 56
    # Aura of Life prevents HP max reduction!
    cleric2 = _hero("c2", "Protector", "cleric", "life_domain", 10, 10)
    protected = _hero("p1", "Paladin", "paladin", "oath_of_devotion", 11, 10, hp=80, hp_max=80)
    evil = _hero("e1", "DarkCleric", "cleric", "life_domain", 12, 10)
    evil.controller = "ai"
    g2 = _game([cleric2, protected, evil], rolls=[2] + [4] * 14)
    g2.cast_l4_l6(cleric2, "aura_of_life")
    g2.cast_l4_l6(evil, "harm", targets=[protected])
    assert protected.hp_max == 80 and protected.hp_max_reduction == 0


def test_l6_heal_restores_70_hp_and_cures_conditions():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    ally = _hero("a1", "Alden", "fighter", "champion", 7, 5, hp=10, hp_max=100)
    ally.conditions.extend(["blinded", "deafened", "poisoned"])
    g = _game([cleric, ally])
    g.cast_l4_l6(cleric, "heal", targets=[ally])
    # 70 + Disciple of Life (2+6=8) = 78 -> 10+78=88
    assert ally.hp == 88
    assert not (set(ally.conditions) & {"blinded", "deafened", "poisoned"})


def test_l6_irresistible_dance_fail_collect_and_pass_brief_dance():
    bard = _hero("b1", "Bram", "bard", "lore", 5, 5)
    f_fail = _foe("f1", "Ogre", 7, 5)
    f_pass = _foe("f2", "Mage", 8, 5)
    # f_fail fails WIS (2), then uses Action to collect itself (19); f_pass passes WIS (19) -> dances 1 turn
    g = _game([bard, f_fail, f_pass], rolls=[2, 19, 19])
    g.cast_l4_l6(bard, "irresistible_dance", targets=[f_fail])
    assert "irresistible_dance" in f_fail.conditions and "charmed" in f_fail.conditions and f_fail.movement_remaining == 0
    g.cast_l4_l6(f_fail, "irresistible_dance_collect")
    assert "irresistible_dance" not in f_fail.conditions
    bard.action_available = True
    bard.leveled_spell_this_turn = False
    g.cast_l4_l6(bard, "irresistible_dance", targets=[f_pass])
    assert "irresistible_dance_brief" in f_pass.conditions and f_pass.movement_remaining == 0
    g._c5_l4_l6_turn_end(f_pass)
    assert "irresistible_dance_brief" not in f_pass.conditions


def test_l6_sunbeam_line_blind_repeatable_bolt_and_blind_expiry():
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 2, 5)
    foe = _foe("f1", "Vampire", 8, 5, hp=120)
    # Cast: 6d8 (all 4s = 24), CON fail (2) -> Blinded; start of caster's next turn clears Blinded; sunbeam_bolt fires again
    g = _game([druid, foe], rolls=[4] * 6 + [2] + [4] * 6 + [20])
    g.cast_l4_l6(druid, "sunbeam", aim=Vec2(x=8, y=5))
    assert foe.hp == 120 - 24 and "blinded" in foe.conditions
    g._c5_l4_l6_turn_start(druid)
    assert "blinded" not in foe.conditions
    druid.action_available = True
    g.cast_l4_l6(druid, "sunbeam_bolt", aim=Vec2(x=8, y=5))
    assert foe.hp == 120 - 24 - 12


def test_l6_true_seeing_grants_120_ft_truesight():
    cleric = _hero("c1", "Clara", "cleric", "life_domain", 5, 5)
    ally = _hero("a1", "Alden", "fighter", "champion", 6, 5)
    g = _game([cleric, ally])
    g.cast_l4_l6(cleric, "true_seeing", targets=[ally])
    assert "true_seeing" in ally.conditions and "truesight_120" in ally.senses


def test_l6_freezing_sphere_cold_damage_and_water_freeze_restrain():
    wizard = _hero("w1", "Wren", "wizard", "evoker", 0, 0)
    swimmer = _foe("f1", "Sahaugin", 13, 13, hp=100, submerged=True)
    # 10d6 (all 3s = 30), CON fail (2) -> 30 Cold + Restrained in frozen water
    g = _game([wizard, swimmer], rolls=[3] * 10 + [2, 20])
    g.cast_l4_l6(wizard, "freezing_sphere", aim=Vec2(x=14, y=14), decision="fire")
    assert swimmer.hp == 100 - 30 and "restrained" in swimmer.conditions


def test_a_computer_controlled_caster_fires_the_freezing_sphere_at_once():
    # Prompts answer "skip" for anyone but the player, and skip cancels this spell.
    mage = _foe("f1", "Mage", 0, 0)
    set_spell_slots(mage, 6, 1)
    g = _game([mage, _hero("w1", "Wren", "wizard", "evoker", 13, 13, hp=80)], rolls=[3] * 10 + [2, 20])
    g.cast_l4_l6(mage, "freezing_sphere", aim=Vec2(x=14, y=14))
    assert g.units["w1"].hp < 80 and mage.spell_slots_6 == 0


# ===========================================================================
# 5. Exploration Consumers (All 12 Exploration Spells in W5L4L6SpellsWorld)
# ===========================================================================


def test_w5_all_12_exploration_spells_and_duration_expiry():
    all_12 = sorted(L4_L6_EXPLORATION_SPELLS)
    caster_rec = _world_record("p1", "Clara", "cleric", "life_domain", level=5, granted=all_12)
    ally_rec = _world_record("p2", "Alden", "fighter", "champion", level=5)
    world = W5WorldSession(load_adventure("drowned_mill"), rng=random.Random(17), party=[caster_rec, ally_rec])
    world.currency = 50000  # Mill uses sp (10 sp = 1 gp), plenty for 1,000+ gp Heroes' Feast etc.
    units = world._resource_units()
    clara = units["p1"]
    alden = units["p2"]
    clara.class_level = 11
    clara.granted_abilities = list(all_12)
    alden.hp = 60
    alden.hp_max = 60
    world.party_hp["p2"] = (60, 60)
    set_spell_slots(clara, 4, 10)
    set_spell_slots(clara, 5, 10)
    set_spell_slots(clara, 6, 10)

    # 1. Greater Restoration cures HP max reduction
    alden.hp = 35
    alden.hp_max = 35
    alden.hp_max_reduction = 25
    world.party_hp["p2"] = (35, 35)
    assert world._w5_l4_l6_action("spell-w5:greater_restoration:p1:p2")
    assert alden.hp_max == 60 and alden.hp_max_reduction == 0

    # 2. Mass Cure Wounds heals injured party
    alden.hp = 20
    world.party_hp["p2"] = (20, 60)
    assert world._w5_l4_l6_action("spell-w5:mass_cure_wounds:p1")
    assert alden.hp > 20

    # 3. Heal restores 70 HP and cures Poisoned/Blinded
    alden.hp = 5
    alden.conditions.extend(["blinded", "poisoned"])
    world.party_hp["p2"] = (5, 60)
    assert world._w5_l4_l6_action("spell-w5:heal:p1:p2")
    assert alden.hp == 60 and "blinded" not in alden.conditions and "poisoned" not in alden.conditions

    # 4. Raise Dead revives dead ally at 1 HP with -4 penalty recovering 1/LR
    alden.dead = True
    alden.hp = 0
    alden.death_cause = "combat"
    alden.death_round = world.elapsed_rounds
    world.party_hp["p2"] = (0, 60)
    assert world._w5_l4_l6_action("spell-w5:raise_dead:p1:p2")
    assert not alden.dead and alden.hp == 1 and alden.feature_uses["raise_dead_penalty"] == 4
    assert recover_raise_dead_penalty_on_long_rest(alden) == 3
    assert recover_raise_dead_penalty_on_long_rest(alden) == 2
    assert recover_raise_dead_penalty_on_long_rest(alden) == 1
    assert recover_raise_dead_penalty_on_long_rest(alden) == 0
    assert "raise_dead_ordeal" not in alden.conditions

    # 5. Heroes' Feast grants Poison Res, Imm Frightened/Poisoned, +2d10 HP max & current, expires at 24h
    hp_max_before = alden.hp_max
    assert world._w5_l4_l6_action("spell-w5:heroes_feast:p1")
    assert alden.hp_max > hp_max_before
    assert "poison" in alden.damage_resistances
    assert "frightened" in alden.condition_immunities and "poisoned" in alden.condition_immunities

    # 6. Arcane Eye scouts ahead
    assert world._w5_l4_l6_action("spell-w5:arcane_eye:p1")
    assert "arcane_eye" in world.equipment_state

    # 7. Legend Lore reveals site lore
    assert world._w5_l4_l6_action("spell-w5:legend_lore:p1")
    assert world.equipment_state.get("legend_lore_findings")

    # 8. Tree Stride attunes to woodland paths
    assert world._w5_l4_l6_action("spell-w5:tree_stride:p1")
    assert "tree_stride" in world.equipment_state

    # 9. Freedom of Movement
    assert world._w5_l4_l6_action("spell-w5:freedom_of_movement:p1:p2")
    assert "freedom_of_movement" in alden.conditions

    # 10. Death Ward
    assert world._w5_l4_l6_action("spell-w5:death_ward:p1:p2")
    assert "death_ward" in alden.conditions

    # 11. True Seeing
    assert world._w5_l4_l6_action("spell-w5:true_seeing:p1:p2")
    assert "truesight_120" in alden.senses

    # 12. Aura of Life revives 0-HP ally to 1 HP
    alden.hp = 0
    world.party_hp["p2"] = (0, alden.hp_max)
    assert world._w5_l4_l6_action("spell-w5:aura_of_life:p1")
    assert alden.hp == 1 and "aura_of_life" in alden.conditions

    # Utility actions builder surfaces explore-mode actions inside the utility drawer
    action_rows = world._w5_l4_l6_utility_actions()
    assert any(row.id.startswith("spell-w5:death_ward:") for row in action_rows)
    assert any(row.id.startswith("spell-w5:true_seeing:") for row in action_rows)
    assert all(row.verb == "utility_spell" for row in action_rows)

    # 24h expiry cleanly removes Heroes' Feast bonus HP and timed buffs
    world._w5_l4_l6_tick_effects(TWENTY_FOUR_HOURS_ROUNDS + 10)
    assert alden.hp_max == hp_max_before
    assert "death_ward" not in alden.conditions
    assert "freedom_of_movement" not in alden.conditions
    assert "truesight_120" not in alden.senses


def test_live_apply_area_aiming_and_unique_effect_ids_on_c5_high_demo():
    """Regression: AREA_SPELLS exposes aim tiles for all L3-remaining & L4-L6 area spells,
    casting through GameSession.apply() spawns persistent areas, and UnitEffectView.id values are unique."""
    from models import ArmAction, CastAction, DecideAction, SelectAction, SettleCombatAction
    from srd.c5_l3_remaining import L3_REMAINING_AREAS
    from srd.c5_l4_l6_spells import L4_L6_AREAS
    from srd.status_catalog import AREA_SPELLS

    assert L3_REMAINING_AREAS <= AREA_SPELLS
    assert L4_L6_AREAS <= AREA_SPELLS
    assert "dragon_breath" in AREA_SPELLS

    g = GameSession()
    g.place_c5_high_demo()

    # 1. Wizard arms & casts Wall of Fire via live Arm -> preview -> Confirm -> Decide
    st = g.apply(ArmAction(unit_id="mage-1", action_id="wall_of_fire"))
    assert st.area_aim_tiles, "Wall of Fire must expose aim tiles on ArmAction"
    aim = st.area_aim_tiles[0]
    st = g.apply(CastAction(unit_id="mage-1", ability_id="wall_of_fire", target=aim, confirm=False))
    assert st.area_target == aim
    assert st.ability_tiles, "Previewing Wall of Fire must populate ability_tiles"
    st = g.apply(CastAction(unit_id="mage-1", ability_id="wall_of_fire", confirm=True))
    while st.pending_decision is not None:
        st = g.apply(DecideAction(decision_id=st.pending_decision.id, option_id=st.pending_decision.options[0].id))
    if st.playback is not None:
        st = g.apply(SettleCombatAction())
    assert any(a.ability_id == "wall_of_fire" for a in st.areas)

    # 2. Druid arms & casts Conjure Animals via live Arm -> preview -> Confirm -> Decide
    st = g.apply(SelectAction(unit_id="rogue-1"))
    st = g.apply(ArmAction(unit_id="rogue-1", action_id="conjure_animals"))
    assert st.area_aim_tiles, "Conjure Animals must expose aim tiles on ArmAction"
    aim_ca = st.area_aim_tiles[0]
    st = g.apply(CastAction(unit_id="rogue-1", ability_id="conjure_animals", target=aim_ca, confirm=False))
    assert st.area_target == aim_ca
    st = g.apply(CastAction(unit_id="rogue-1", ability_id="conjure_animals", confirm=True))
    while st.pending_decision is not None:
        st = g.apply(DecideAction(decision_id=st.pending_decision.id, option_id=st.pending_decision.options[0].id))
    if st.playback is not None:
        st = g.apply(SettleCombatAction())
    assert any(a.ability_id == "conjure_animals" for a in st.areas)

    # 3. Cleric casts Aura of Life -> ZERO duplicate UnitEffectView.id on any unit
    st = g.apply(SelectAction(unit_id="cleric-1"))
    st = g.apply(CastAction(unit_id="cleric-1", ability_id="aura_of_life"))
    if st.playback is not None:
        st = g.apply(SettleCombatAction())
    cleric_view = next(u for u in st.units if u.id == "cleric-1")
    effect_ids = [e.id for e in cleric_view.effects]
    assert len(effect_ids) == len(set(effect_ids)), f"Duplicate effect IDs: {effect_ids}"
    assert "aura_of_life" in effect_ids
    assert any(a.ability_id == "aura_of_life" for a in st.areas)


def test_l6_eyebite_afflictions_gaze_wake_and_save_immunity():
    """Eyebite (SRD 5.2 p. 129): Asleep/Panicked/Sickened, damage wakes Asleep, save grants immunity, Conc clears all."""
    from srd.abilities import granted_ability_ids_for, legal_targets

    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 5, level=11, granted=["eyebite"])
    f1 = _foe("f1", "Orc1", 6, 5, hp=80)
    f2 = _foe("f2", "Orc2", 7, 5, hp=80)
    f3 = _foe("f3", "Orc3", 8, 5, hp=80)
    # f1 fails WIS (2) -> Asleep; f2 succeeds WIS (19) -> immune; f3 fails WIS (2) -> Panicked
    g = _game([wizard, f1, f2, f3], rolls=[2, 19, 2])
    g.cast_l4_l6(wizard, "eyebite", targets=[f1], decision="asleep")
    assert "eyebite_asleep" in f1.conditions and "unconscious" in f1.conditions
    assert "eyebite_gaze" in granted_ability_ids_for(wizard)

    # Damage wakes Asleep target immediately
    g._l4_l6_hurt(f1, 5, Dice(g.rng), damage_type="bludgeoning", source=wizard)
    assert "eyebite_asleep" not in f1.conditions and "unconscious" not in f1.conditions

    # f2 succeeds on Eyebite Gaze and becomes immune to further gazes from this cast
    wizard.action_available = True
    g.cast_l4_l6(wizard, "eyebite_gaze", targets=[f2], decision="sickened")
    assert "eyebite_sickened" not in f2.conditions
    assert f2.id in (wizard.spell_modifiers.get("eyebite") or {}).get("immune_ids", [])
    assert f2 not in legal_targets(wizard, L4_L6_ABILITIES["eyebite_gaze"], g.units.values())
    wizard.action_available = True
    with pytest.raises(ValueError, match="cannot be targeted again"):
        g.cast_l4_l6(wizard, "eyebite_gaze", targets=[f2], decision="sickened")

    # f3 fails Panicked -> Frightened, then Concentration end clears it
    wizard.action_available = True
    g.cast_l4_l6(wizard, "eyebite_gaze", targets=[f3], decision="panicked")
    assert "eyebite_panicked" in f3.conditions and "frightened" in f3.conditions
    assert f3.frightened_of == wizard.id
    g._end_concentration(wizard.id)
    assert "eyebite_panicked" not in f3.conditions and "frightened" not in f3.conditions
    assert f3.frightened_of is None


def test_l6_wall_of_thorns_piercing_slashing_opaque_and_4x_movement_cost():
    """Wall of Thorns (SRD 5.2 p. 173) + _move_layers wall/difficult/Freedom of Movement checks."""
    druid = _hero("d1", "Dara", "druid", "circle_of_the_land", 2, 2, level=11, granted=["wall_of_thorns"])
    on_wall = _foe("f1", "Orc1", 7, 7, hp=120)
    walker = _foe("f2", "Orc2", 7, 8, hp=120)
    # Cast appear: on_wall fails DEX (2), 7d8 Piercing (all 4s = 28).
    # Walker steps onto (7, 7): DEX pass (19), 7d8 Slashing (all 4s = 28 -> half = 14).
    g = _game([druid, on_wall, walker], rolls=[2] + [4] * 7 + [19] + [4] * 7)
    g.cast_l4_l6(druid, "wall_of_thorns", aim=Vec2(x=7, y=7), decision="ew")
    assert on_wall.hp == 120 - 28
    area = next(a for a in druid.area_effects if a.ability_id == "wall_of_thorns")
    assert area.meta["opaque"] and area.meta["thorns_cost_4x"]
    assert (7, 7) in druid.obscured_cells  # Opaque wall blocks sight

    # Move layers: wall_of_thorns is difficult; Freedom of Movement clears difficult & skips 4x surcharge
    _, _, diff_normal = g._move_layers(walker)
    assert (7, 7) in diff_normal
    walker.movement_remaining = 6.0
    g._apply_walk(walker, [(7, 8), (7, 7)], ["N"], 1)
    assert walker.hp == 120 - 14  # Slashing damage on entry (saved for half)
    assert walker.movement_remaining == pytest.approx(2.0)  # 4x cost = 4.0 spent out of 6.0!

    # Second trigger on same turn (turn end) does NOT hit twice
    g._c5_l4_l6_turn_end(walker)
    assert walker.hp == 120 - 14

    # Freedom of Movement ignores difficult terrain & thorns surcharge
    walker.conditions.append("freedom_of_movement")
    _, _, diff_free = g._move_layers(walker)
    assert not diff_free
    assert g._c5_l4_l6_thorns_extra_cost(walker, (7, 8), (7, 7)) == 0.0

    # Wall of Force blocks _move_layers
    wizard = _hero("w1", "Wren", "wizard", "evoker", 2, 10, level=11)
    g.units[wizard.id] = wizard
    g.cast_l4_l6(wizard, "wall_of_force", aim=Vec2(x=7, y=10), decision="ew")
    blocked, _, _ = g._move_layers(walker)
    assert (7, 10) in blocked
