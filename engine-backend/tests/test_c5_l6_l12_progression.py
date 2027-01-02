"""C5 L6–L12 Progression, Slots 1–6, Multi-Level Feats, Durable Choices & Schema-12 Tests.

Canonical source: rules/SRD_CC_v5.2.pdf (Character Advancement p. 23, Classes pp. 28–82,
Feats pp. 87–88, Cantrips pp. 107–170); attribution in NOTICE.
"""
from __future__ import annotations

from copy import deepcopy
import json

import pytest

from adventure.advancement import preview
from adventure.campaign_state import (
    CURRENT_SCHEMA,
    RECORD_V11_TO_V12,
    RECORD_V12_TO_V13,
    SCHEMA13_STATE_DEFAULTS,
    CampaignRecord,
)
from adventure.campaign_store import CampaignStore
from adventure.district_services import arcane_rest
from adventure.progression import (
    LEVEL_FIVE_SUBCLASSES,
    XP_TO_LEVEL,
    advancement_cap,
    apply_class_level,
    level_for_xp,
    proficiency_bonus_for_level,
    spell_slots_for_level,
)
from adventure.resources import (
    advance_level,
    arcane_recovery_options_l5,
    feature_capacity,
    natural_recovery_options,
    recover,
    recover_short_rest,
    use_arcane_recovery,
    use_natural_recovery,
)
from adventure.world import WorldSession
from combat import resolve_unit_attack
from game import GameSession
from game_c5_actions import AttackActionBudget
from game_spell_slot_turn import SpellSlotTurn
from models import (
    SCHEMA12_RECORD_DEFAULTS,
    SCHEMA12_UNIT_DEFAULTS,
    AttackAction,
    CastAction,
    CharacterDraft,
    LevelUpAction,
    SettleCombatAction,
    Unit,
    Vec3,
    WorldSnapshot,
)
from srd.abilities import ABILITIES
from srd.barbarian import frenzy_damage, rage_capacity, rage_damage_bonus
from srd.c5_cantrips import damage_count, effective_definition
from srd.c5_classes import available_slot_ranks, bardic_inspiration_die, extra_attack_limit
from srd.c5_fighter import attack_limit
from srd.c5_selected_spells import font_cost
from srd.c5_slots import SlotContext, available_ranks, paid_definition
from srd.character import finalize_character, unit_from_character
from srd.dice import Dice, ScriptedRng
from srd.feature_rules import feat_at_level, feat_levels_for, has_feat
from srd.mastery import capacity as mastery_capacity
from srd.spell_access import always_prepared, eligible, limits
from srd.wave_c import shillelagh_die, true_strike_extra_dice
from storage_records import RecordUnavailable

ALL_TEN_CLASSES = tuple(sorted(LEVEL_FIVE_SUBCLASSES))
FULL_CASTERS = ("wizard", "cleric", "druid", "bard", "sorcerer")
HALF_CASTERS = ("paladin", "ranger")


def _confirm(world: WorldSession, index: int = 0, overrides: dict[str, list[str]] | None = None):
    view = world.to_state().advancement[index]
    choices = {
        group.id: list(group.recommended)
        for group in view.choices
        if not group.requires_option and group.recommended
    }
    if overrides:
        choices.update(overrides)
    action = LevelUpAction(
        unit_id=view.unit_id,
        target_level=view.target_level,
        revision=view.revision,
        selection=view.spells.recommended if view.spells else None,
        choices=choices,
    )
    world.apply(action)
    return view, action


def _level_single_class_to(kit: str, target_level: int) -> tuple[WorldSession, Unit]:
    record = finalize_character(CharacterDraft(name=f"Hero {kit}", species_id="human", background_id="sage", class_id=kit))
    world = WorldSession(party=[record])
    world._award("test_xp", XP_TO_LEVEL[target_level])
    for expected in range(2, target_level + 1):
        view, _ = _confirm(world, 0)
        assert view.target_level == expected
    unit = next(iter(world._resource_units().values()))
    assert unit.class_level == target_level
    return world, unit


# ---------------------------------------------------------------------------
# 1. XP Thresholds, Proficiency Bonus, and Slot Tables (L1–L12)
# ---------------------------------------------------------------------------

def test_srd_xp_thresholds_and_proficiency_bonus_through_level_12():
    expected_xp = {
        2: 300, 3: 900, 4: 2700, 5: 6500, 6: 14000,
        7: 23000, 8: 34000, 9: 48000, 10: 64000, 11: 85000, 12: 100000,
    }
    assert {lvl: XP_TO_LEVEL[lvl] for lvl in expected_xp} == expected_xp
    for lvl, threshold in expected_xp.items():
        assert level_for_xp(threshold - 1, 1) == lvl - 1
        assert level_for_xp(threshold, 1) == lvl
    assert level_for_xp(500000, 1) == 20

    for lvl in range(1, 5):
        assert proficiency_bonus_for_level(lvl) == 2
    for lvl in range(5, 9):
        assert proficiency_bonus_for_level(lvl) == 3
    for lvl in range(9, 13):
        assert proficiency_bonus_for_level(lvl) == 4


def test_full_and_half_caster_spell_slot_tables_l6_to_l12():
    full_expected = {
        6:  (4, 3, 3, 0, 0, 0),
        7:  (4, 3, 3, 1, 0, 0),
        8:  (4, 3, 3, 2, 0, 0),
        9:  (4, 3, 3, 3, 1, 0),
        10: (4, 3, 3, 3, 2, 0),
        11: (4, 3, 3, 3, 2, 1),
        12: (4, 3, 3, 3, 2, 1),
    }
    half_expected = {
        6:  (4, 2, 0, 0, 0, 0),
        7:  (4, 3, 0, 0, 0, 0),
        8:  (4, 3, 0, 0, 0, 0),
        9:  (4, 3, 2, 0, 0, 0),
        10: (4, 3, 2, 0, 0, 0),
        11: (4, 3, 3, 0, 0, 0),
        12: (4, 3, 3, 0, 0, 0),
    }
    for kit in FULL_CASTERS:
        for lvl, expected in full_expected.items():
            assert spell_slots_for_level(lvl, kit)[:6] == expected
    for kit in HALF_CASTERS:
        for lvl, expected in half_expected.items():
            assert spell_slots_for_level(lvl, kit)[:6] == expected
    for kit in ("fighter", "barbarian", "rogue"):
        for lvl in range(1, 13):
            assert spell_slots_for_level(lvl, kit)[:6] == (0, 0, 0, 0, 0, 0)


def test_prepared_counts_and_l10_cantrip_increases():
    full_prepared = {6: 10, 7: 11, 8: 12, 9: 14, 10: 15, 11: 16, 12: 16}
    half_prepared = {6: 6, 7: 7, 8: 7, 9: 9, 10: 9, 11: 10, 12: 10}
    l10_cantrips = {"bard": 4, "cleric": 5, "druid": 4, "sorcerer": 6, "wizard": 5}
    for kit in FULL_CASTERS:
        for lvl, expected_prep in full_prepared.items():
            nc, np, nb = limits(kit, lvl)
            assert np == expected_prep
            if lvl >= 10:
                assert nc == l10_cantrips[kit]
            else:
                assert nc == l10_cantrips[kit] - 1
            if kit == "wizard":
                assert nb == 6 + 2 * (lvl - 1)
    for kit in HALF_CASTERS:
        for lvl, expected_prep in half_prepared.items():
            assert limits(kit, lvl) == (0, expected_prep, 0)


# ---------------------------------------------------------------------------
# 2. Sequential L1→L12 Advancement Across All 10 Classes + Persistence
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("kit", ALL_TEN_CLASSES)
def test_all_ten_classes_advance_sequentially_l1_to_l12_and_round_trip(kit: str):
    world, unit = _level_single_class_to(kit, 12)
    assert advancement_cap(unit) == 20
    assert unit.class_level == 12
    assert unit.proficiency_bonus == 4
    assert unit.subclass == LEVEL_FIVE_SUBCLASSES[kit]

    # Verify slot maxima match SRD 5.2 L12 exact table.
    expected_slots = spell_slots_for_level(12, kit)[:6]
    actual_slots = tuple(getattr(unit, f"spell_slots_{r}_max") for r in range(1, 7))
    assert actual_slots == expected_slots

    # Verify multi-level feats recorded at every expected ASI level through L12 and L4 synced.
    expected_feat_levels = [lv for lv in feat_levels_for(kit) if lv <= 12]
    for lv in expected_feat_levels:
        assert feat_at_level(unit, lv), f"{kit} missing feat at level {lv}"
    assert unit.level_four_feat == unit.advancement_feats["4"]

    # Verify L12 view is not yet ready for L13 (100,000 < 120,000 XP) and shows next threshold.
    end_view = world.to_state().advancement[0]
    assert end_view.current_level == 12
    assert not end_view.ready
    assert end_view.next_level_xp == 120000

    # Verify WorldSnapshot + CharacterRecord round-trip preserves all L6–L12 state.
    record = world.party_slots[0].record
    assert record is not None
    assert record.class_level == 12
    assert record.advancement_feats == unit.advancement_feats
    assert record.level_choices == unit.level_choices
    assert record.magical_discoveries == unit.magical_discoveries

    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[record], snapshot=snap)
    restored_unit = restored._resource_units()[unit.id]
    assert restored_unit.class_level == 12
    assert restored_unit.advancement_feats == unit.advancement_feats
    assert restored_unit.level_choices == unit.level_choices
    assert restored_unit.magical_discoveries == unit.magical_discoveries

    rebuilt = unit_from_character(record, (0, 0), "S")
    assert rebuilt.class_level == 12
    assert rebuilt.proficiency_bonus == 4
    assert rebuilt.advancement_feats == unit.advancement_feats
    assert rebuilt.level_choices == unit.level_choices
    assert rebuilt.magical_discoveries == unit.magical_discoveries


# ---------------------------------------------------------------------------
# 3. Multi-Level ASI / Feats & Durable L6–L12 Class Choices
# ---------------------------------------------------------------------------

def test_multi_level_feats_alert_at_l6_and_magic_initiate_at_l8():
    record = finalize_character(CharacterDraft(name="Ada", species_id="human", background_id="soldier", class_id="fighter"))
    world = WorldSession(party=[record])
    world._award("test", 150000)
    # L2, L3
    _confirm(world)
    _confirm(world)
    # L4: ASI
    _confirm(world)
    # L5
    _confirm(world)
    # L6 Fighter bonus feat: Alert
    _confirm(world, overrides={"ability_score_improvement": ["Alert"]})
    unit = next(iter(world._resource_units().values()))
    assert unit.advancement_feats["6"] == "alert"
    assert has_feat(unit, "alert")
    assert unit.level_four_feat == "ability_score_improvement"

    # L7: Additional Fighting Style (distinct from primary style)
    view7 = world.to_state().advancement[0]
    style_group = next(g for g in view7.choices if g.id == "additional_fighting_style")
    assert unit.fighting_style not in style_group.options
    chosen_style = "two_weapon_fighting" if unit.fighting_style != "two_weapon_fighting" else "archery"
    _confirm(world, overrides={"additional_fighting_style": [chosen_style]})
    unit = next(iter(world._resource_units().values()))
    assert unit.level_choices["additional_fighting_style"] == chosen_style

    # L8: Magic Initiate (Cleric)
    view8 = world.to_state().advancement[0]
    mi_group = next(g for g in view8.choices if g.id == "ability_score_improvement")
    assert "Magic Initiate (Cleric)" in mi_group.options
    c_cantrips = next(g for g in view8.choices if g.id == "magic_initiate_cleric_cantrips").recommended
    c_spell = next(g for g in view8.choices if g.id == "magic_initiate_cleric_spell").recommended
    _confirm(world, overrides={
        "ability_score_improvement": ["Magic Initiate (Cleric)"],
        "magic_initiate_cleric_ability": ["wisdom"],
        "magic_initiate_cleric_cantrips": c_cantrips,
        "magic_initiate_cleric_spell": c_spell,
    })
    unit = next(iter(world._resource_units().values()))
    assert unit.advancement_feats["8"] == "magic_initiate_cleric"
    assert has_feat(unit, "magic_initiate_cleric")
    assert c_spell[0] in unit.granted_abilities

    # L10: Fighter Weapon Mastery 4 -> 5 and Second Wind 3 -> 4
    _confirm(world)  # L9
    view10 = world.to_state().advancement[0]
    assert any(g.id == "mastery_add" for g in view10.choices)
    _confirm(world)  # L10
    unit = next(iter(world._resource_units().values()))
    assert len(unit.mastery_weapons) == 5
    assert unit.feature_uses["second_wind"] == 4
    assert unit.feature_uses["indomitable"] == 1


def test_l6_l10_durable_choices_across_classes():
    # Rogue: L6 Expertise (+2), L10 extra feat
    _, rogue = _level_single_class_to("rogue", 10)
    assert len(rogue.expertise_skills) == 4  # 2 at L1 + 2 at L6
    assert "4" in rogue.advancement_feats and "8" in rogue.advancement_feats and "10" in rogue.advancement_feats

    # Sorcerer: L6 Elemental Affinity (resistance + choice) & L10 +2 Metamagic (total 4)
    _, sorc = _level_single_class_to("sorcerer", 10)
    elem = sorc.level_choices.get("elemental_affinity")
    assert elem in {"acid", "cold", "fire", "lightning", "poison"}
    assert elem in sorc.damage_resistances
    assert len(sorc.metamagic_choices) == 4
    assert sorc.feature_uses["sorcery_points"] == 10

    # Bard: L6 Magical Discoveries (2 Cleric/Druid/Wizard spells always prepared), L9 Expertise (+2), L10 Magical Secrets
    _, bard = _level_single_class_to("bard", 10)
    assert len(bard.magical_discoveries) == 2
    for spell_id in bard.magical_discoveries:
        assert spell_id in always_prepared("bard", 10, magical_discoveries=bard.magical_discoveries)
        assert spell_id in bard.granted_abilities
    assert len(bard.expertise_skills) == 4  # 2 at L2 + 2 at L9
    # Magical Secrets at L10 exposes non-Bard spells (e.g. Fireball / Revivify) in eligible('bard', 10)
    assert "fireball" in eligible("bard", 10)
    assert "revivify" in eligible("bard", 10)
    assert bardic_inspiration_die(10) == 10

    # Cleric: L6 Channel Divinity 3, L7 Blessed Strikes
    _, cleric = _level_single_class_to("cleric", 10)
    assert cleric.level_choices["blessed_strikes"] in {"divine_strike", "potent_spellcasting"}
    assert cleric.feature_uses["channel_divinity"] == 3
    assert cleric.feature_uses["divine_intervention"] == 1

    # Druid: L6 Wild Shape 3, L7 Elemental Fury
    _, druid = _level_single_class_to("druid", 7)
    assert druid.level_choices["elemental_fury"] in {"potent_spellcasting", "primal_strike"}
    assert druid.feature_uses["wild_shape"] == 3

    # Ranger: L7 Defensive Tactics (swappable on Short Rest), L9 Expertise (+2) & Favored Enemy 4
    w_ranger, ranger = _level_single_class_to("ranger", 9)
    assert ranger.level_choices["defensive_tactics"] in {"escape_the_horde", "multiattack_defense"}
    assert len(ranger.expertise_skills) == 3  # 1 at L2 + 2 at L9
    assert ranger.feature_uses["hunters_mark_free"] == 4
    # Short rest allows swapping Defensive Tactics
    recover_short_rest(ranger)
    assert ranger.hunter_rest_pending is True
    rest_view = preview(ranger, 9, 48000, 1, True)
    assert any(g.id == "defensive_tactics" for g in rest_view.choices)

    # Paladin: L9 Devotion spells (Beacon of Hope, Dispel Magic), L11 Channel Divinity 3 & Lay On Hands 55
    _, paladin = _level_single_class_to("paladin", 12)
    assert {"beacon_of_hope", "dispel_magic"} <= set(always_prepared("paladin", 9))
    assert paladin.feature_uses["channel_divinity"] == 3
    assert paladin.feature_uses["lay_on_hands"] == 60

    # Barbarian: L6 Rage 4, L9 Rage Damage +3, L10 Mastery 4, L12 Rage 5
    _, barb = _level_single_class_to("barbarian", 12)
    assert barb.feature_uses["rage"] == 5
    assert len(barb.mastery_weapons) == 4
    assert mastery_capacity("barbarian", 10) == 4
    assert mastery_capacity("fighter", 10) == 5


# ---------------------------------------------------------------------------
# 4. Slots 1–6 Spending, Font of Magic L4/L5, Arcane & Natural Recovery
# ---------------------------------------------------------------------------

def test_slots_1_to_6_spending_upcasting_and_long_rest_recovery():
    wiz = Unit(
        id="w1", name="Alaric", kind="mage", controller="player",
        position=Vec3(x=5, y=5), class_kit="wizard", subclass="evoker",
        class_level=11, proficiency_bonus=4, intelligence=20, hp=60, hp_max=60,
        spellcasting_ability="intelligence",
        spell_slots_1=0, spell_slots_1_max=4,
        spell_slots_2=0, spell_slots_2_max=3,
        spell_slots_3=0, spell_slots_3_max=3,
        spell_slots_4=1, spell_slots_4_max=3,
        spell_slots_5=1, spell_slots_5_max=2,
        spell_slots_6=1, spell_slots_6_max=1,
        granted_abilities=["magic_missile"],
    )
    foe = Unit(
        id="e1", name="Ogre", kind="goblin_spear", controller="ai",
        position=Vec3(x=5, y=8), hp=100, hp_max=100, armor_class=11,
    )
    assert available_slot_ranks(wiz) == [4, 5, 6]
    assert available_ranks(wiz, 1, ability_id="magic_missile") == [4, 5, 6]
    ctx = SlotContext(paid_rank=6, effective_rank=6)
    assert ctx.paid_rank == 6
    turn = SpellSlotTurn()
    turn.record("w1", 6)
    assert turn.paid_casts["w1"] == 6

    # Live GameSession cast using slot_level=6 (upcast Magic Missile -> 2+6 = 8 darts!)
    game = GameSession(rng=ScriptedRng([3] * 40))
    game.units = {"w1": wiz, "e1": foe}
    game.initiative_order = ["w1", "e1"]
    game.initiative_counts = {"w1": 20, "e1": 10}
    game.initiative_rolls = {"w1": [15], "e1": [10]}
    game.initiative_index = 0
    game.active_unit_id = "w1"
    game.selected_unit_id = "w1"
    game.show_deployment_zone = False
    game.deployment_pending = False
    game._refresh_visibility()

    game.apply(CastAction(unit_id="w1", ability_id="magic_missile", target_id="e1", slot_level=6))
    game.apply(SettleCombatAction())
    assert wiz.spell_slots_6 == 0
    assert foe.hp == 100 - 8 * 4  # 8 darts * (3 + 1) = 32 Force damage!

    # Advancing L11 -> L12 preserves spent slots across all 6 ranks!
    advance_level(wiz, 12)
    assert (wiz.spell_slots_4, wiz.spell_slots_5, wiz.spell_slots_6) == (1, 1, 0)
    assert (wiz.spell_slots_4_max, wiz.spell_slots_5_max, wiz.spell_slots_6_max) == (3, 2, 1)

    # Long Rest recovers all 6 slot ranks!
    recover(wiz, wiz.model_copy(deep=True))
    assert (wiz.spell_slots_1, wiz.spell_slots_2, wiz.spell_slots_3,
            wiz.spell_slots_4, wiz.spell_slots_5, wiz.spell_slots_6) == (4, 3, 3, 3, 2, 1)


def test_font_of_magic_ranks_4_and_5_and_convert_6():
    assert font_cost(1) == 2
    assert font_cost(2) == 3
    assert font_cost(3) == 5
    assert font_cost(4) == 6
    assert font_cost(5) == 7
    with pytest.raises(ValueError):
        font_cost(6)

    sorc = Unit(
        id="s1", name="Lyra", kind="mage", controller="player",
        position=Vec3(x=5, y=5), class_kit="sorcerer", subclass="draconic_sorcery",
        class_level=11, proficiency_bonus=4, charisma=18, hp=60, hp_max=60,
        spellcasting_ability="charisma",
        spell_slots_4=0, spell_slots_4_max=3,
        spell_slots_5=0, spell_slots_5_max=2,
        spell_slots_6=1, spell_slots_6_max=1,
        feature_uses={"sorcery_points": 7},
        granted_abilities=["font_convert_slot", "font_create_slot"],
    )
    game = GameSession(rng=ScriptedRng([10] * 20))
    game.units = {"s1": sorc}
    game.initiative_order = ["s1"]
    game.initiative_counts = {"s1": 20}
    game.initiative_rolls = {"s1": [15]}
    game.initiative_index = 0
    game.active_unit_id = "s1"
    game.selected_unit_id = "s1"
    game.show_deployment_zone = False
    game.deployment_pending = False

    # Create L5 slot (costs 7 SP, min L9)
    game.apply(CastAction(unit_id="s1", ability_id="font_create_slot_5"))
    game.apply(SettleCombatAction())
    assert sorc.spell_slots_5 == 1
    assert sorc.feature_uses["sorcery_points"] == 0
    assert not sorc.bonus_available

    # Convert L6 slot -> +6 SP (no action required)
    game.apply(CastAction(unit_id="s1", ability_id="font_convert_slot_6"))
    game.apply(SettleCombatAction())
    assert sorc.spell_slots_6 == 0
    assert sorc.feature_uses["sorcery_points"] == 6

    # Next turn: Create L4 slot (costs 6 SP, min L7)
    sorc.bonus_available = True
    game.apply(CastAction(unit_id="s1", ability_id="font_create_slot_4"))
    game.apply(SettleCombatAction())
    assert sorc.spell_slots_4 == 1
    assert sorc.feature_uses["sorcery_points"] == 0


def test_arcane_recovery_and_natural_recovery_l6_to_l12_cap_at_rank_5():
    wiz = Unit(
        id="w1", name="Alaric", kind="mage", controller="player",
        position=Vec3(x=0, y=0), class_kit="wizard", subclass="evoker",
        class_level=11, hp=60, hp_max=60,
        spell_slots_1=4, spell_slots_1_max=4,
        spell_slots_2=2, spell_slots_2_max=3,
        spell_slots_3=3, spell_slots_3_max=3,
        spell_slots_4=2, spell_slots_4_max=3,
        spell_slots_5=1, spell_slots_5_max=2,
        spell_slots_6=0, spell_slots_6_max=1,  # L6 slot CANNOT be recovered!
    )
    # Budget = ceil(11/2) = 6 -> can recover (0,1,0,1,0) = 6 or (0,0,0,0,1) = 5, never L6!
    opts = arcane_recovery_options_l5(wiz)
    assert (0, 1, 0, 1, 0) in opts
    assert (0, 0, 0, 0, 1) in opts
    assert (0, 1, 0, 0, 1) not in opts  # 2 + 5 = 7 > 6
    use_arcane_recovery(wiz, 0, 1, 0, 1, 0)
    assert wiz.spell_slots_2 == 3 and wiz.spell_slots_4 == 3 and wiz.spell_slots_6 == 0
    assert arcane_recovery_options_l5(wiz) == []

    # Druid L6+ Circle of the Land Natural Recovery: ceil(10/2) = 5, max rank 5, 1/LR!
    druid = Unit(
        id="d1", name="Rowan", kind="cleric", controller="player",
        position=Vec3(x=0, y=0), class_kit="druid", subclass="circle_of_the_land",
        class_level=10, hp=60, hp_max=60,
        spell_slots_1=4, spell_slots_1_max=4,
        spell_slots_2=3, spell_slots_2_max=3,
        spell_slots_3=3, spell_slots_3_max=3,
        spell_slots_4=3, spell_slots_4_max=3,
        spell_slots_5=1, spell_slots_5_max=2,
    )
    d_opts = natural_recovery_options(druid)
    assert (0, 0, 0, 0, 1) in d_opts
    use_natural_recovery(druid, 0, 0, 0, 0, 1)
    assert druid.spell_slots_5 == 2
    assert natural_recovery_options(druid) == []
    recover(druid, druid.model_copy(deep=True))
    assert "natural_recovery_used" not in druid.feature_uses


def test_fighter_l11_three_attacks_and_barbarian_l9_rage_damage_and_frenzy():
    fighter = Unit(
        id="f1", name="Bram", kind="fighter", controller="player",
        position=Vec3(x=5, y=5), class_kit="fighter", subclass="champion",
        class_level=11, proficiency_bonus=4, strength=18, hp=90, hp_max=90,
        attack_name="Longsword", attack_bonus=8, melee_attack=8,
        damage_dice=1, damage_die=8, damage_modifier=4, damage_type="slashing",
    )
    foe = Unit(
        id="e1", name="Troll", kind="goblin_spear", controller="ai",
        position=Vec3(x=5, y=6), hp=120, hp_max=120, armor_class=10,
    )
    assert extra_attack_limit(fighter) == 3
    assert attack_limit(fighter) == 3
    assert AttackActionBudget(remaining=3).remaining == 3

    game = GameSession(rng=ScriptedRng([16, 5, 16, 5, 16, 5] + [10] * 30))
    game.units = {"f1": fighter, "e1": foe}
    game.initiative_order = ["f1", "e1"]
    game.initiative_counts = {"f1": 20, "e1": 10}
    game.initiative_rolls = {"f1": [15], "e1": [10]}
    game.initiative_index = 0
    game.active_unit_id = "f1"
    game.selected_unit_id = "f1"
    game.show_deployment_zone = False
    game.deployment_pending = False
    game._refresh_visibility()

    for expected_rem in (2, 1, 0):
        game.apply(AttackAction(unit_id="f1", target_id="e1"))
        game.apply(SettleCombatAction())
        assert game._remaining_attack_strikes(fighter) == expected_rem
    assert foe.hp == 120 - 3 * 9

    # Barbarian L9 Rage Damage (+3) & Frenzy (3d6) & L6/L12 Rage capacity (4/5)
    assert rage_capacity(6) == 4 and rage_capacity(11) == 4 and rage_capacity(12) == 5
    assert rage_damage_bonus(8) == 2 and rage_damage_bonus(9) == 3 and rage_damage_bonus(12) == 3
    barb = Unit(
        id="b1", name="Grom", kind="fighter", controller="player",
        position=Vec3(x=5, y=5), class_kit="barbarian", subclass="berserker",
        class_level=9, strength=18, hp=90, hp_max=90, armor_category="none",
        attack_name="Greataxe", attack_bonus=8, damage_dice=1, damage_die=12,
        damage_modifier=4, damage_type="slashing",
        conditions=["rage", "reckless_attack"],
    )
    res = resolve_unit_attack(barb, foe, Dice(ScriptedRng([15, 15, 6])))
    assert res.damage == 6 + 4 + 3  # 1d12 (6) + STR (4) + L9 Rage (+3) = 13!
    frenzy_dmg = frenzy_damage(barb, Dice(ScriptedRng([4, 4, 4])), own_turn=True)
    assert frenzy_dmg == 12  # 3d6 at L9!


def test_l11_cantrip_scaling_all_named_cantrips():
    for cid in ("acid_splash", "chill_touch", "fire_bolt", "hurl_flame",
                "poison_spray", "ray_of_frost", "sacred_flame", "shocking_grasp",
                "sorcerous_burst", "starry_wisp", "vicious_mockery"):
        assert damage_count(cid, 10, 1) == 2
        assert damage_count(cid, 11, 1) == 3
    assert shillelagh_die(10) == (1, 10)
    assert shillelagh_die(11) == (1, 12)
    assert true_strike_extra_dice(10) == 1
    assert true_strike_extra_dice(11) == 2

    cleric11 = Unit(
        id="c1", name="Dawn", kind="cleric", controller="player",
        position=Vec3(x=0, y=0), class_kit="cleric", class_level=11,
    )
    eff = effective_definition(cleric11, ABILITIES["spare_the_dying"])
    assert eff.range_feet == 60


# ---------------------------------------------------------------------------
# 5. Schema-11 → Schema-12 Migration & Strict Complete-Snapshot Enforcement
# ---------------------------------------------------------------------------

def test_schema_11_to_12_migration_and_strict_validation(tmp_path):
    from test_bm26a_persistence import complete_record
    from test_campaign_store import replace_payload

    from adventure.campaign_state import RECORD_V13_TO_V14, RECORD_V14_TO_V15
    from game_botanical_scene_elapsed import _serialized_unit_rows
    from models import SCHEMA14_UNIT_DEFAULTS, SCHEMA15_ITEM_STACK_DEFAULTS
    current = complete_record()
    assert current.schema_version == CURRENT_SCHEMA == 15

    # Build a faithful v11 payload by removing schema-12..15 additions from both snapshots.
    v11 = current.model_dump(mode="json")
    v11["schema_version"] = 11
    for ckpt in ("snapshot", "precombat"):
        for field in SCHEMA13_STATE_DEFAULTS:
            v11[ckpt]["state"].pop(field, None)
        v11[ckpt]["state"].pop("merchants", None)
        v11[ckpt]["state"].pop("next_acquired_seq", None)
        for unit_row in _serialized_unit_rows(v11[ckpt]["state"]):
            for field in SCHEMA14_UNIT_DEFAULTS:
                unit_row.pop(field, None)
        for hero in v11[ckpt]["state"]["party"]["units"].values():
            hero["spell_slots_1"] = 1
            for field in SCHEMA12_UNIT_DEFAULTS:
                hero.pop(field)
            hero.pop("wild_shape_forms", None)
        for rec in v11[ckpt]["state"]["party"]["records"].values():
            for field in SCHEMA12_RECORD_DEFAULTS:
                rec.pop(field)
            rec.pop("wild_shape_forms", None)
            for stack in rec.get("carried", ()):
                for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                    stack.pop(field, None)

    migrated = CampaignRecord.model_validate(v11)
    assert migrated.schema_version == 15
    assert migrated.migrations[-4:] == [RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15]
    for ckpt in (migrated.snapshot, migrated.precombat):
        assert ckpt is not None
        for hero in ckpt.state.party.units.values():
            assert hero.spell_slots_1 == 1
            assert (hero.spell_slots_4, hero.spell_slots_5, hero.spell_slots_6) == (0, 0, 0)
            assert hero.advancement_feats == {} and hero.level_choices == {} and hero.magical_discoveries == []

    # Future-field conflict under v11 header is refused as damage.
    corrupt_v11 = deepcopy(v11)
    next(iter(corrupt_v11["snapshot"]["state"]["party"]["units"].values()))["spell_slots_4"] = 0
    with pytest.raises(ValueError, match="invalid_v11_campaign_state"):
        CampaignRecord.model_validate(corrupt_v11)

    # Missing a schema-12 key in a v12 stored record fails closed.
    store = CampaignStore(tmp_path)
    store.create(current)
    raw_v12 = current.model_dump(mode="json")
    del next(iter(raw_v12["snapshot"]["state"]["party"]["units"].values()))["spell_slots_6"]
    replace_payload(store, current.id, json.dumps(raw_v12))
    with pytest.raises(RecordUnavailable):
        store.get(current.id)
