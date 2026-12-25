"""Comprehensive pytest suite for all Level 6–12 class & subclass features (all 10 classes).

Canonical source: rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
Uses a lightweight harness subclassing `C5L6To12ClassMixin` + `GameSession` so
zero shared engine files need edits prior to integration.
"""
from __future__ import annotations

import pytest

from game import GameSession
from game_c5_l6_12_classes import C5L6To12ClassMixin
from models import SpellSelection, Unit, Vec3
from srd.abilities import ABILITIES, AbilityDef
from srd.barbarian import enter_rage
from srd.c5_l6_12_classes import (
    L6_12_CLASS_ICON_IDS,
    SUPREME_SNEAK_OPTION_ID,
    additional_fighting_style_ac_bonus,
    additional_fighting_style_attack_bonus,
    all_fighting_styles,
    aura_grants_charmed_immunity,
    aura_grants_frightened_immunity,
    aura_of_protection_bonus,
    bard_l6_12_inspiration_die,
    circle_spells_for,
    effective_mastery_property,
    exhaustion_level,
    has_fighting_style,
    has_heroic_inspiration,
    install_c5_l6_12_class_abilities,
    is_abjured,
    lands_aid_dice_count,
    l6_12_cunning_strike_dice,
    l6_12_cunning_strike_options,
    l6_12_extra_attack_limit,
    magical_discoveries,
    magical_secrets_pool,
    max_cunning_strike_effects,
    max_metamagic_per_spell,
    natural_recovery_slot_budget,
    relentless_rage_dc,
    replace_magical_discovery,
    roving_has_climb_speed,
    roving_has_swim_speed,
    set_additional_fighting_style,
    set_blessed_strikes_choice,
    set_defensive_tactic,
    set_draconic_affinity_element,
    set_druid_land_type,
    set_elemental_fury_choice,
    set_exhaustion_level,
    set_magical_discoveries,
)
from srd.dice import Dice, ScriptedRng
from srd.saves import SaveResult


class L6To12Game(GameSession):
    """Test harness over integrated GameSession (C5L6To12ClassMixin included)."""


@pytest.fixture(autouse=True)
def _install_l6_12_abilities_for_test():
    """Install L6–L12 abilities into ABILITIES for test duration, then restore cleanly."""
    added_keys = [k for k in L6_12_CLASS_ICON_IDS if k not in ABILITIES]
    install_c5_l6_12_class_abilities(ABILITIES, AbilityDef)
    try:
        yield
    finally:
        for key in added_keys:
            ABILITIES.pop(key, None)


def _make_catalog() -> dict[str, AbilityDef]:
    catalog = dict(ABILITIES)
    install_c5_l6_12_class_abilities(catalog, AbilityDef)
    return catalog


def _unit(
    uid: str,
    name: str,
    kit: str,
    subclass: str,
    x: int,
    y: int,
    *,
    level: int = 11,
    controller: str = "player",
    kind: str = "fighter",
    **kwargs,
) -> Unit:
    base = dict(
        id=uid,
        name=name,
        kind=kind,
        controller=controller,
        position=Vec3(x=x, y=y, z=0),
        class_kit=kit,
        subclass=subclass,
        class_level=level,
        proficiency_bonus=4 if level >= 9 else 3,
        hp=70,
        hp_max=70,
        armor_class=16,
        armor_category="medium",
        strength=16,
        dexterity=14,
        constitution=14,
        intelligence=12,
        wisdom=14,
        charisma=14,
        attack_name="Longsword",
        attack_kind="melee",
        attack_bonus=7,
        damage_dice=1,
        damage_die=8,
        damage_modifier=3,
        damage_type="slashing",
        range_feet=5,
        movement_max=6.0,
        movement_remaining=6.0,
    )
    base.update(kwargs)
    return Unit(**base)


def _game(units: list[Unit], rolls: list[int] | None = None) -> L6To12Game:
    game = L6To12Game(rng=ScriptedRng(rolls or [10] * 200))
    game.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    game.initiative_order = order
    game.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    game.initiative_rolls = {uid: [15] for uid in order}
    game.initiative_index = 0
    game.active_unit_id = units[0].id
    game.selected_unit_id = units[0].id
    game.show_deployment_zone = False
    game.deployment_pending = False
    game._refresh_visibility()
    return game


# ===========================================================================
# 0. Catalog & Icon Exports
# ===========================================================================


def test_icon_ids_and_ability_installer():
    expected_icons = {
        "abjure_foes",
        "brutal_strike",
        "tactical_master",
        "tireless",
        "divine_intervention",
        "natural_recovery_cast",
        "sorcery_incarnate",
        "indomitable",
        "countercharm",
        "retaliation",
    }
    assert set(L6_12_CLASS_ICON_IDS) == expected_icons
    catalog = _make_catalog()
    for icon_id in expected_icons:
        assert icon_id in catalog
        assert catalog[icon_id].icon == icon_id
        # Verify zero trademark leakage in labels/descriptions.
        assert "D&D" not in catalog[icon_id].description
        assert "Dungeons & Dragons" not in catalog[icon_id].description


# ===========================================================================
# 1. Fighter (Champion) — pp. 48–49
# ===========================================================================


def test_fighter_additional_fighting_style_l7():
    """Fighter → Champion → Level 7: Additional Fighting Style, rules/SRD_CC_v5.2.pdf p. 49."""
    champ = _unit(
        "f1", "Alden", "fighter", "champion", 5, 5, level=7,
        fighting_style="great_weapon_fighting", armor_category="heavy",
    )
    with pytest.raises(ValueError, match="different"):
        set_additional_fighting_style(champ, "great_weapon_fighting")

    set_additional_fighting_style(champ, "defense")
    assert all_fighting_styles(champ) == ("great_weapon_fighting", "defense")
    assert has_fighting_style(champ, "defense")
    assert additional_fighting_style_ac_bonus(champ) == 1

    champ.armor_category = "none"
    assert additional_fighting_style_ac_bonus(champ) == 0

    set_additional_fighting_style(champ, "archery")
    assert additional_fighting_style_attack_bonus(champ, "ranged_weapon") == 2
    assert additional_fighting_style_attack_bonus(champ, "melee") == 0


def test_fighter_indomitable_l9():
    """Fighter → Level 9: Indomitable, rules/SRD_CC_v5.2.pdf p. 48."""
    fighter = _unit(
        "f1", "Alden", "fighter", "champion", 5, 5, level=9, wisdom=10,
    )
    game = _game([fighter], rolls=[4, 8, 2])
    # First roll d20=4 (fail vs DC 16); Indomitable rerolls d20=8 + 9 (Fighter level) = 17 >= 16!
    res = game._l6_12_resolve_save(
        fighter, score=fighter.wisdom, dc=16, ability="WIS", auto_indomitable=True,
    )
    assert res.success is True
    assert res.d20 == 8
    assert res.total == 17
    assert fighter.feature_uses["indomitable"] == 0

    # No uses left -> second failed save stays failed.
    res2 = game._l6_12_resolve_save(
        fighter, score=fighter.wisdom, dc=16, ability="WIS", auto_indomitable=True,
    )
    assert res2.success is False

    # Long Rest refills Indomitable.
    game._l6_12_apply_long_rest(fighter)
    assert fighter.feature_uses["indomitable"] == 1


def test_fighter_tactical_master_l9():
    """Fighter → Level 9: Tactical Master, rules/SRD_CC_v5.2.pdf p. 48."""
    catalog = _make_catalog()
    fighter = _unit(
        "f1", "Alden", "fighter", "champion", 5, 5, level=9,
        attack_name="Longsword", mastery_weapons=["longsword"],
    )
    goblin = _unit("g1", "Goblin", "goblin", "", 6, 5, level=1, controller="ai", kind="goblin_spear")
    game = _game([fighter, goblin])

    assert effective_mastery_property(fighter) == "sap"
    game._resolve_c5_l6_12_ability(fighter, catalog["tactical_master"], [], mastery_property="push")
    assert effective_mastery_property(fighter) == "push"

    with pytest.raises(ValueError, match="Push, Sap, or Slow"):
        game._resolve_c5_l6_12_ability(fighter, catalog["tactical_master"], [], mastery_property="topple")

    mods = game._l6_12_prepare_attack_modifiers(fighter, goblin, own_turn=True, has_disadvantage=False)
    assert mods["mastery_property"] == "push"
    assert mods["tactical_master_override"] == "push"
    # Cleared after single attack.
    assert effective_mastery_property(fighter) == "sap"


def test_fighter_heroic_warrior_l10_and_two_extra_attacks_l11():
    """Champion L10 Heroic Warrior (p. 49) & Fighter L11 Two Extra Attacks (p. 48)."""
    champ = _unit("f1", "Alden", "fighter", "champion", 5, 5, level=11)
    game = _game([champ], rolls=[18])

    assert not has_heroic_inspiration(champ)
    game._l6_12_turn_start(champ)
    assert has_heroic_inspiration(champ)

    reroll = game._l6_12_spend_heroic_inspiration(champ, 20)
    assert reroll == 18
    assert not has_heroic_inspiration(champ)

    # Next combat turn start grants it again.
    game._l6_12_turn_start(champ)
    assert has_heroic_inspiration(champ)

    # Fighter L11 Two Extra Attacks: 3 attacks per Attack action; Haste / Slow still 1.
    assert game._l6_12_attack_action_capacity(champ) == 3
    assert game._l6_12_attack_action_capacity(champ, haste_action=True) == 1
    champ.conditions.append("slowed")
    assert l6_12_extra_attack_limit(champ) == 1
    champ.conditions.clear()
    champ.class_level = 10
    assert l6_12_extra_attack_limit(champ) == 2


# ===========================================================================
# 2. Barbarian (Berserker) — pp. 29–30
# ===========================================================================


def test_barbarian_mindless_rage_l6_feral_instinct_l7_instinctive_pounce_l7():
    """Berserker L6 Mindless Rage (p. 30), Barbarian L7 Feral Instinct & Instinctive Pounce (p. 29)."""
    barb = _unit(
        "b1", "Krag", "barbarian", "berserker", 4, 5, level=7,
        conditions=["charmed", "frightened"], frightened_of="g1",
        feature_uses={"rage": 3},
    )
    goblin = _unit("g1", "Goblin", "goblin", "", 10, 5, level=1, controller="ai", kind="goblin_spear")
    game = _game([barb, goblin], rolls=[2])

    assert game._l6_12_initiative_advantage(barb) is True

    # Enter Rage -> Mindless Rage ends Charmed & Frightened + Instinctive Pounce moves half Speed (3 sq + 1 Fast Movement = 4).
    enter_rage(barb)
    res = game._l6_12_on_rage_entered(barb, pounce_dest=(7, 5))
    assert set(res["mindless_rage_ended"]) == {"charmed", "frightened"}
    assert "charmed" not in barb.conditions
    assert "frightened" not in barb.conditions
    assert barb.frightened_of == ""
    assert (barb.position.x, barb.position.y) == (7, 5)

    # While Raging, Mindless Rage makes Barbarian immune to Frightened / Charmed saves.
    save = game._l6_12_resolve_save(
        barb, score=barb.wisdom, dc=25, ability="WIS", condition="frightened",
    )
    assert save.success is True


def test_barbarian_brutal_strike_l9_forceful_and_hamstring():
    """Barbarian → Level 9: Brutal Strike (Forceful Blow & Hamstring Blow), rules/SRD_CC_v5.2.pdf pp. 29–30."""
    catalog = _make_catalog()
    barb = _unit(
        "b1", "Krag", "barbarian", "berserker", 4, 5, level=9,
        conditions=["rage", "reckless_attack"], attack_name="Greataxe", damage_type="slashing",
    )
    foe = _unit("g1", "Ogre", "goblin", "", 5, 5, level=1, controller="ai", kind="goblin_spear", movement_max=6.0)
    game = _game([barb, foe], rolls=[7, 6])
    dice = Dice(game.rng)

    # Arm Forceful Blow -> consumes Reckless Advantage, adds +1d10 slashing, pushes 15 ft (3 sq), advances half speed (no OA).
    game._resolve_c5_l6_12_ability(barb, catalog["brutal_strike"], [], effect="forceful_blow")
    mods = game._l6_12_prepare_attack_modifiers(barb, foe, own_turn=True, has_disadvantage=False)
    assert mods["forgo_advantage"] is True
    assert mods["brutal_strike_effect"] == "forceful_blow"

    bonuses = game._l6_12_weapon_hit_bonuses(
        barb, foe, dice, brutal_effect=mods["brutal_strike_effect"],
    )
    assert bonuses == [(7, "slashing", "Brutal Strike (forceful_blow)")]
    assert (foe.position.x, foe.position.y) == (8, 5)  # pushed 3 squares (15 ft) straight away
    assert (barb.position.x, barb.position.y) == (7, 5)  # followed straight toward pushed foe (stopped adjacent)

    # Cannot arm a second Brutal Strike on the same turn.
    with pytest.raises(ValueError, match="one attack roll per turn"):
        game._resolve_c5_l6_12_ability(barb, catalog["brutal_strike"], [], effect="hamstring_blow")

    # Next turn: Hamstring Blow (-15 ft = -3 sq Speed until start of Barbarian's next turn, non-stacking).
    game._l6_12_turn_start(barb)
    barb.conditions = ["rage", "reckless_attack"]
    game._resolve_c5_l6_12_ability(barb, catalog["brutal_strike"], [], effect="hamstring_blow")
    mods2 = game._l6_12_prepare_attack_modifiers(barb, foe, own_turn=True, has_disadvantage=False)
    bonuses2 = game._l6_12_weapon_hit_bonuses(barb, foe, dice, brutal_effect=mods2["brutal_strike_effect"])
    assert bonuses2[0][0] == 6
    assert game._l6_12_effective_speed(foe) == 3  # 6 - 3 squares (15 ft reduction)
    # Verify to_state() serializes cleanly with Hamstring Blow active.
    assert game.to_state() is not None

    # Expires at start of Barbarian's next turn.
    game._l6_12_turn_start(barb)
    assert game._l6_12_effective_speed(foe) == 6


def test_barbarian_retaliation_l10_and_relentless_rage_l11():
    """Berserker L10 Retaliation & Barbarian L11 Relentless Rage, rules/SRD_CC_v5.2.pdf p. 30."""
    barb = _unit(
        "b1", "Krag", "barbarian", "berserker", 5, 5, level=11,
        hp=10, hp_max=110, constitution=16, conditions=["rage"],
        attack_bonus=8, damage_dice=1, damage_die=12, damage_modifier=4,
    )
    foe = _unit("g1", "Orc", "goblin", "", 6, 5, level=1, controller="ai", kind="goblin_spear", hp=40, hp_max=40, armor_class=13)
    # Rolls: CON save d20=10 (+3 CON +4 PB = 17 >= DC 10), Retaliation hit d20=15 (+8 = 23 >= 13), dmg 1d12=8 (+4 = 12)
    game = _game([barb, foe], rolls=[10, 15, 8, 5, 10])
    dice = Dice(game.rng)

    # Drop to 0 HP while Raging -> Relentless Rage DC 10 succeeds -> HP becomes 2 * 11 = 22, AND Retaliation fires!
    barb.hp = 0
    info = game._l6_12_on_damage_taken(
        barb, foe, 15, dice, hp_before=10, was_raging=True, auto_retaliation=True,
    )
    assert info["relentless_rage_saved"] is True
    assert barb.hp == 22
    assert relentless_rage_dc(barb) == 15  # DC increased by +5
    assert info["retaliation_available"] is True
    assert info["retaliation_result"]["damage"] == 12
    assert foe.hp == 28
    assert barb.reaction_available is False

    # Second drop to 0 HP: DC is now 15. Roll d20=5 (+3 +4 = 12 < 15) -> fails!
    barb.hp = 0
    info2 = game._l6_12_on_damage_taken(
        barb, foe, 22, dice, hp_before=22, was_raging=True, auto_retaliation=False,
    )
    assert info2["relentless_rage_saved"] is False
    assert barb.hp == 0
    assert relentless_rage_dc(barb) == 20

    # Short Rest resets Relentless Rage DC back to 10.
    game._l6_12_apply_short_rest(barb)
    assert relentless_rage_dc(barb) == 10


# ===========================================================================
# 3. Paladin (Oath of Devotion) — pp. 55–56
# ===========================================================================


def test_paladin_auras_l6_l7_l10_and_radiant_strikes_l11():
    """Aura of Protection (p. 55), Aura of Devotion (p. 56), Aura of Courage (p. 55), Radiant Strikes (p. 55)."""
    pal = _unit(
        "p1", "Sera", "paladin", "devotion", 5, 5, level=11, charisma=18,  # +4 CHA
    )
    pal2 = _unit(
        "p2", "Bram", "paladin", "devotion", 5, 6, level=6, charisma=14,  # +2 CHA
    )
    ally_near = _unit("a1", "Lyra", "wizard", "evoker", 7, 5, level=11, wisdom=10)  # dist 2 (10 ft)
    ally_far = _unit("a2", "Tarn", "rogue", "thief", 8, 5, level=11, wisdom=10)  # dist 3 (15 ft)
    foe = _unit("g1", "Cultist", "goblin", "", 6, 5, level=1, controller="ai", kind="goblin_spear")
    game = _game([pal, pal2, ally_near, ally_far, foe], rolls=[10, 6, 5, 7])
    dice = Dice(game.rng)

    # Aura of Protection: +4 (non-stacking with pal2's +2), excludes far ally and enemies.
    assert aura_of_protection_bonus(pal, game.units.values()) == 4
    assert aura_of_protection_bonus(ally_near, game.units.values()) == 4
    assert aura_of_protection_bonus(ally_far, game.units.values()) == 0
    assert aura_of_protection_bonus(foe, game.units.values()) == 0

    # Saving throw includes +4 Aura bonus (Wizard WIS proficient: d20=10 + 0 WIS + 4 PB + 4 Aura = 18).
    save = game._l6_12_resolve_save(ally_near, score=10, dc=14, ability="WIS", dice=dice)
    assert save.success is True
    assert save.extra == 4
    assert save.total == 18
    # Non-proficient CON save also gains +4 Aura bonus (d20=10 + 0 CON + 4 Aura = 14 >= 14).
    save_con = game._l6_12_resolve_save(ally_near, score=10, dc=14, ability="CON", dice=Dice(ScriptedRng([10])))
    assert save_con.success is True
    assert save_con.total == 14

    # Aura of Devotion (L7) & Aura of Courage (L10) grant Charmed & Frightened immunity in aura.
    assert aura_grants_charmed_immunity(ally_near, game.units.values()) is True
    assert aura_grants_frightened_immunity(ally_near, game.units.values()) is True
    assert aura_grants_charmed_immunity(ally_far, game.units.values()) is False

    # Inactive when Paladin is Incapacitated (pal2 at L6 only grants +2 Aura of Protection, no Devotion/Courage).
    pal.conditions.append("stunned")
    assert aura_of_protection_bonus(ally_near, game.units.values()) == 2
    assert aura_grants_charmed_immunity(ally_near, game.units.values()) is False
    assert aura_grants_frightened_immunity(ally_near, game.units.values()) is False
    pal.conditions.clear()

    # Radiant Strikes (L11): +1d8 Radiant on EVERY melee hit (and 2d8 on crit), 0 on ranged.
    hit1 = game._l6_12_weapon_hit_bonuses(pal, foe, dice, attack_kind="melee")
    hit2 = game._l6_12_weapon_hit_bonuses(pal, foe, dice, attack_kind="melee", critical=True)
    hit_ranged = game._l6_12_weapon_hit_bonuses(pal, foe, dice, attack_kind="ranged_weapon")
    assert hit1 == [(6, "radiant", "Radiant Strikes")]
    assert hit2 == [(12, "radiant", "Radiant Strikes")]  # 5 + 7
    assert hit_ranged == []


def test_paladin_abjure_foes_l9():
    """Paladin → Level 9: Abjure Foes, rules/SRD_CC_v5.2.pdf p. 55."""
    catalog = _make_catalog()
    pal = _unit(
        "p1", "Sera", "paladin", "devotion", 5, 5, level=9,
        charisma=16,  # +3 -> up to 3 targets, DC = 8 + 4 + 3 = 15
        feature_uses={"channel_divinity": 2},
    )
    foe1 = _unit("g1", "Raider A", "goblin", "", 8, 5, level=1, controller="ai", kind="goblin_spear", wisdom=10)
    foe2 = _unit("g2", "Raider B", "goblin", "", 9, 5, level=1, controller="ai", kind="goblin_spear", wisdom=10)
    game = _game([pal, foe1, foe2], rolls=[5, 16])  # foe1 fails, foe2 succeeds

    game._resolve_c5_l6_12_ability(pal, catalog["abjure_foes"], [foe1, foe2])
    assert pal.action_available is False
    assert pal.feature_uses["channel_divinity"] == 1
    assert is_abjured(foe1) is True
    assert "frightened" in foe1.conditions
    assert is_abjured(foe2) is False

    # Frightened foe can do ONLY ONE of move, action, or Bonus Action per turn.
    game._l6_12_check_abjure_foes_budget(foe1, "move")
    with pytest.raises(ValueError, match="Abjure Foes"):
        game._l6_12_check_abjure_foes_budget(foe1, "action")

    # Taking any damage ends Abjure Foes immediately.
    game._l6_12_on_damage_taken(foe1, pal, 4, Dice(game.rng), hp_before=foe1.hp)
    assert is_abjured(foe1) is False
    assert "frightened" not in foe1.conditions


# ===========================================================================
# 4. Ranger (Hunter) — pp. 59–61
# ===========================================================================


def test_ranger_roving_l6_and_defensive_tactics_l7():
    """Ranger L6 Roving (p. 59) & Hunter L7 Defensive Tactics (p. 61)."""
    ranger = _unit(
        "r1", "Vael", "ranger", "hunter", 5, 5, level=7,
        armor_category="medium", movement_max=6.0,
    )
    foe = _unit("g1", "Orc", "goblin", "", 6, 5, level=1, controller="ai", kind="goblin_spear")
    game = _game([ranger, foe])

    # Roving: +10 ft (+2 squares) when not in Heavy armor + Climb & Swim speeds.
    assert game._l6_12_effective_speed(ranger) == 8
    assert roving_has_climb_speed(ranger) is True
    assert roving_has_swim_speed(ranger) is True
    ranger.armor_category = "heavy"
    assert game._l6_12_effective_speed(ranger) == 6

    # Defensive Tactics: Escape the Horde (OAs have Disadvantage).
    set_defensive_tactic(ranger, "escape_the_horde")
    assert game._l6_12_incoming_attack_disadvantage(foe, ranger, is_opportunity_attack=True) is True
    assert game._l6_12_incoming_attack_disadvantage(foe, ranger, is_opportunity_attack=False) is False

    # Swap to Multiattack Defense: after creature hits, Disadvantage on further attacks this turn.
    set_defensive_tactic(ranger, "multiattack_defense")
    assert game._l6_12_incoming_attack_disadvantage(foe, ranger) is False
    game._l6_12_on_attack_hit_defender(foe, ranger)
    assert game._l6_12_incoming_attack_disadvantage(foe, ranger) is True
    game._l6_12_turn_end(foe)
    assert game._l6_12_incoming_attack_disadvantage(foe, ranger) is False


def test_ranger_tireless_l10_and_superior_hunters_prey_l11():
    """Ranger L10 Tireless (p. 59) & Hunter L11 Superior Hunter's Prey (p. 61)."""
    catalog = _make_catalog()
    ranger = _unit(
        "r1", "Vael", "ranger", "hunter", 2, 5, level=11, wisdom=16,  # +3 WIS -> 3 uses
        concentrating_ability="hunters_mark", concentration_target_ids=["g1"],
    )
    marked = _unit("g1", "Wolf A", "goblin", "", 5, 5, level=1, controller="ai", kind="goblin_spear", hp=30, hp_max=30)
    second = _unit("g2", "Wolf B", "goblin", "", 9, 5, level=1, controller="ai", kind="goblin_spear", hp=30, hp_max=30)  # 20 ft from g1
    far = _unit("g3", "Wolf C", "goblin", "", 13, 5, level=1, controller="ai", kind="goblin_spear", hp=30, hp_max=30)  # 40 ft from g1
    game = _game([ranger, marked, second, far], rolls=[6, 5])
    dice = Dice(game.rng)

    # Tireless Temp HP: 1d8 (6) + 3 WIS = 9 Temp HP; spends Action + 1 use.
    game._resolve_c5_l6_12_ability(ranger, catalog["tireless"], [])
    assert ranger.temp_hp == 9
    assert ranger.action_available is False
    assert ranger.feature_uses["tireless"] == 2

    # Tireless Short Rest reduces Exhaustion by 1.
    set_exhaustion_level(ranger, 2)
    game._l6_12_apply_short_rest(ranger)
    assert exhaustion_level(ranger) == 1

    # Superior Hunter's Prey: 1/turn deal Hunter's Mark Force damage (1d6=5) to 2nd visible creature within 30 ft.
    dealt = game._l6_12_superior_hunters_prey(ranger, marked, second, dice)
    assert dealt == 5
    assert second.hp == 25

    # Once per turn.
    with pytest.raises(ValueError, match="not available"):
        game._l6_12_superior_hunters_prey(ranger, marked, second, dice)

    # Next turn: out-of-range (>30 ft) secondary target rejected.
    game._l6_12_turn_start(ranger)
    with pytest.raises(ValueError, match="30 feet"):
        game._l6_12_superior_hunters_prey(ranger, marked, far, dice)


# ===========================================================================
# 5. Rogue (Thief) — pp. 63–64
# ===========================================================================


def test_rogue_evasion_l7_and_reliable_talent_l7():
    """Rogue L7 Evasion & Reliable Talent, rules/SRD_CC_v5.2.pdf p. 63."""
    rogue = _unit(
        "rg1", "Nyra", "rogue", "thief", 5, 5, level=7,
        dexterity=18,  # +4
        skills=["stealth"],
        tools=["thieves_tools"],
    )
    game = _game([rogue], rolls=[2, 3, 2])

    # Evasion: DEX half-damage save -> 0 on pass, half on fail; disabled if Incapacitated.
    assert game._l6_12_save_damage(rogue, 28, save_ability="DEX", save_succeeded=True) == 0
    assert game._l6_12_save_damage(rogue, 28, save_ability="DEX", save_succeeded=False) == 14
    assert game._l6_12_save_damage(rogue, 28, save_ability="CON", save_succeeded=False) == 28
    rogue.conditions.append("stunned")
    assert game._l6_12_save_damage(rogue, 28, save_ability="DEX", save_succeeded=False) == 28
    rogue.conditions.clear()

    # Reliable Talent: d20 <= 9 -> 10 on proficient skill/tool; normal on non-proficient skill.
    chk_stealth = game._l6_12_resolve_skill_check(rogue, "stealth", dc=15)
    assert chk_stealth.d20 == 10
    assert chk_stealth.success is True  # 10 + 4 DEX + 3 PB = 17

    chk_tools = game._l6_12_resolve_skill_check(rogue, "thieves_tools", dc=15)
    assert chk_tools.d20 == 10

    chk_arcana = game._l6_12_resolve_skill_check(rogue, "arcana", dc=15)
    assert chk_arcana.d20 == 2  # not proficient -> untouched


def test_rogue_supreme_sneak_l9_and_improved_cunning_strike_l11():
    """Thief L9 Supreme Sneak (p. 64) & Rogue L11 Improved Cunning Strike (p. 63)."""
    rogue = _unit(
        "rg1", "Nyra", "rogue", "thief", 5, 5, level=11,
        conditions=["invisible"], stealth_dc=19,
    )
    foe = _unit("g1", "Guard", "goblin", "", 6, 5, level=1, controller="ai", kind="goblin_spear")
    game = _game([rogue, foe])

    options = l6_12_cunning_strike_options(rogue, foe, sneak_dice=6, has_personal_kit=False)
    option_ids = {o.id for o in options}
    assert SUPREME_SNEAK_OPTION_ID in option_ids
    assert max_cunning_strike_effects(rogue) == 2

    # L11 Improved Cunning Strike: apply 2 effects (Trip + Stealth Attack), costs 2d6 -> 4d6 remain.
    remaining = l6_12_cunning_strike_dice(rogue, 6, ["cunning_strike_trip", SUPREME_SNEAK_OPTION_ID])
    assert remaining == 4

    # Cannot apply 3 effects.
    with pytest.raises(ValueError, match="at most 2"):
        l6_12_cunning_strike_dice(
            rogue, 6, ["cunning_strike_trip", "cunning_strike_withdraw", SUPREME_SNEAK_OPTION_ID]
        )

    # Supreme Sneak preserves Hide Invisible if ending turn behind 3/4 or Total Cover.
    game._l6_12_mark_stealth_attack(rogue)
    assert game._l6_12_turn_end(rogue, end_of_turn_cover="three_quarters") is True
    assert "invisible" in rogue.conditions and rogue.stealth_dc == 19

    # Ending turn without 3/4 or Total Cover ends Hide Invisible.
    game._l6_12_mark_stealth_attack(rogue)
    assert game._l6_12_turn_end(rogue, end_of_turn_cover="half") is False
    assert "invisible" not in rogue.conditions and rogue.stealth_dc is None


# ===========================================================================
# 6. Wizard (Evoker) — p. 82
# ===========================================================================


def test_wizard_sculpt_spells_l6_and_empowered_evocation_l10():
    """Evoker L6 Sculpt Spells & L10 Empowered Evocation, rules/SRD_CC_v5.2.pdf p. 82."""
    wiz = _unit("w1", "Elara", "wizard", "evoker", 2, 5, level=10, intelligence=20)  # +5 INT
    ally1 = _unit("a1", "Ally 1", "fighter", "champion", 6, 5, level=10)
    ally2 = _unit("a2", "Ally 2", "cleric", "life_domain", 6, 6, level=10)
    foe = _unit("g1", "Orc", "goblin", "", 7, 5, level=1, controller="ai", kind="goblin_spear", dexterity=10)
    game = _game([wiz, ally1, ally2, foe], rolls=[5])

    # Sculpt Spells on L3 Fireball allows protecting up to 1 + 3 = 4 other visible creatures (never self).
    with pytest.raises(ValueError, match="other creatures"):
        game._l6_12_sculpt_evocation(wiz, "fireball", 3, [wiz.id], [wiz, ally1, ally2, foe])

    protected = game._l6_12_sculpt_evocation(wiz, "fireball", 3, [ally1.id, ally2.id], [ally1, ally2, foe])
    assert protected == [ally1.id, ally2.id]

    # Sculpted ally auto-succeeds save AND takes 0 damage on half-damage save.
    s_ally = game._l6_12_resolve_save(ally1, score=10, dc=17, ability="DEX", source=wiz)
    assert s_ally.success is True
    assert game._l6_12_save_damage(ally1, 30, save_ability="DEX", save_succeeded=True, caster=wiz) == 0

    # Unsculpted foe fails and takes full damage.
    s_foe = game._l6_12_resolve_save(foe, score=10, dc=17, ability="DEX", source=wiz)
    assert s_foe.success is False
    assert game._l6_12_save_damage(foe, 30, save_ability="DEX", save_succeeded=False, caster=wiz) == 30

    # Empowered Evocation: +INT mod (+5) once per Wizard Evocation spell cast.
    assert game._l6_12_spell_damage_bonus(wiz, "fireball", "fire") == 5
    assert game._l6_12_spell_damage_bonus(wiz, "fireball", "fire", already_applied_empowered=True) == 0
    assert game._l6_12_spell_damage_bonus(wiz, "vampiric_touch", "necrotic") == 0  # Necromancy, not Evocation


# ===========================================================================
# 7. Cleric (Life Domain) — pp. 38, 40
# ===========================================================================


def test_cleric_blessed_healer_l6_blessed_strikes_l7_divine_intervention_l10():
    """Life Domain L6 Blessed Healer (p. 40), Cleric L7 Blessed Strikes & L10 Divine Intervention (p. 38)."""
    catalog = _make_catalog()
    cleric = _unit(
        "c1", "Maren", "cleric", "life_domain", 5, 5, level=10,
        wisdom=18, hp=40, hp_max=70,  # +4 WIS
    )
    ally = _unit("a1", "Alden", "fighter", "champion", 6, 5, level=10, hp=20, hp_max=80)
    foe = _unit("g1", "Zombie", "goblin", "", 6, 6, level=1, controller="ai", kind="goblin_spear")
    game = _game([cleric, ally, foe], rolls=[7, 4, 6])
    dice = Dice(game.rng)

    # Blessed Healer (L6): casting L3 slotted heal on ally heals self for 2 + 3 = 5.
    assert game._l6_12_on_slotted_heal(cleric, slot_level=3, healed_recipient_ids=[ally.id]) == 5
    assert cleric.hp == 45
    # Self-only heal or non-slotted heal does NOT trigger Blessed Healer.
    assert game._l6_12_on_slotted_heal(cleric, slot_level=3, healed_recipient_ids=[cleric.id]) == 0
    assert game._l6_12_on_slotted_heal(cleric, slot_level=0, healed_recipient_ids=[ally.id]) == 0

    # Blessed Strikes (L7): Divine Strike (+1d8 Radiant/Necrotic 1/turn weapon hit).
    set_blessed_strikes_choice(cleric, "divine_strike")
    hit1 = game._l6_12_weapon_hit_bonuses(cleric, foe, dice, divine_strike_type="necrotic")
    hit2 = game._l6_12_weapon_hit_bonuses(cleric, foe, dice, divine_strike_type="radiant")
    assert hit1 == [(7, "necrotic", "Divine Strike")]
    assert hit2 == []  # 1/turn cap

    # Blessed Strikes (L7): Potent Spellcasting (+WIS mod to Cleric cantrips only).
    set_blessed_strikes_choice(cleric, "potent_spellcasting")
    assert game._l6_12_spell_damage_bonus(cleric, "sacred_flame", "radiant", is_cantrip=True) == 4
    assert game._l6_12_spell_damage_bonus(cleric, "fire_bolt", "fire", is_cantrip=True) == 0

    # Divine Intervention (L10): Magic action, 1/LR, non-Reaction Cleric spell L<=5 free (no slot/Material).
    with pytest.raises(ValueError, match="Cleric spell"):
        game._resolve_c5_l6_12_ability(cleric, catalog["divine_intervention"], [], spell_id="fireball")

    game._resolve_c5_l6_12_ability(cleric, catalog["divine_intervention"], [ally], spell_id="revivify")
    assert cleric.action_available is False
    assert cleric.feature_uses["divine_intervention"] == 0
    assert cleric.spell_modifiers["c5_l6_12"]["divine_intervention_cast"] == {
        "spell_id": "revivify",
        "free_slot": True,
        "ignore_material": True,
    }
    game._l6_12_apply_long_rest(cleric)
    assert cleric.feature_uses["divine_intervention"] == 1


# ===========================================================================
# 8. Druid (Circle of the Land) — pp. 43, 46
# ===========================================================================


def test_druid_natural_recovery_l6_elemental_fury_l7_natures_ward_l10_lands_aid():
    """Land Druid L6 Natural Recovery, L7 Elemental Fury, L10 Nature's Ward & Land's Aid 3d6 (pp. 43, 46)."""
    catalog = _make_catalog()
    druid = _unit(
        "d1", "Rowan", "druid", "circle_of_the_land", 5, 5, level=10,
        wisdom=18,  # +4 WIS
        spell_selection=SpellSelection(land=["arid"]),
        spell_slots_1=2, spell_slots_1_max=4,
        spell_slots_2=1, spell_slots_2_max=3,
        spell_slots_3=1, spell_slots_3_max=3,
    )
    foe = _unit("g1", "Cultist", "goblin", "", 6, 5, level=1, controller="ai", kind="goblin_spear")
    game = _game([druid, foe], rolls=[6])
    dice = Dice(game.rng)

    # Land's Aid L10 scaling: 3d6 (was 2d6 at L9).
    assert lands_aid_dice_count(druid) == 3
    druid.class_level = 9
    assert lands_aid_dice_count(druid) == 2
    druid.class_level = 10

    # Natural Recovery (L6): 1/LR free Circle Spell (L1+ only, cantrip fire_bolt rejected).
    assert "fireball" in circle_spells_for("arid", 10, leveled_only=True)
    with pytest.raises(ValueError, match="level 1\\+"):
        game._resolve_c5_l6_12_ability(druid, catalog["natural_recovery_cast"], [], spell_id="fire_bolt")
    game._resolve_c5_l6_12_ability(druid, catalog["natural_recovery_cast"], [], spell_id="fireball")
    assert druid.feature_uses["natural_recovery_cast"] == 0

    # Natural Recovery Short Rest slot recovery: budget ceil(10/2) = 5, max slot rank 5.
    assert natural_recovery_slot_budget(druid) == 5
    with pytest.raises(ValueError, match="levels 1 through 5"):
        game._resolve_natural_recovery_short_rest(druid, [6])
    recovered = game._resolve_natural_recovery_short_rest(druid, [3, 2])
    assert recovered == [2, 3]
    assert druid.spell_slots_3 == 2 and druid.spell_slots_2 == 2
    with pytest.raises(ValueError, match="already been used"):
        game._resolve_natural_recovery_short_rest(druid, [1])
    game._l6_12_apply_long_rest(druid)
    assert druid.feature_uses["natural_recovery_cast"] == 1

    # Elemental Fury (L7): Potent Spellcasting (+WIS Druid cantrips) & Primal Strike (+1d8 1/turn weapon/Wild Shape).
    set_elemental_fury_choice(druid, "potent_spellcasting")
    assert game._l6_12_spell_damage_bonus(druid, "produce_flame", "fire", is_cantrip=True) == 4
    assert game._l6_12_spell_damage_bonus(druid, "sacred_flame", "radiant", is_cantrip=True) == 0

    set_elemental_fury_choice(druid, "primal_strike")
    beast_hit = game._l6_12_weapon_hit_bonuses(
        druid, foe, dice, is_weapon_attack=False, is_beast_attack=True, primal_strike_type="lightning",
    )
    assert beast_hit == [(6, "lightning", "Primal Strike")]
    assert game._l6_12_weapon_hit_bonuses(druid, foe, dice, is_beast_attack=True) == []  # 1/turn

    # Nature's Ward (L10): Immune Poisoned + Land Resistance (Arid=Fire, Polar=Cold, Temperate=Lightning, Tropical=Poison).
    save_poison = game._l6_12_resolve_save(druid, score=10, dc=25, ability="CON", condition="poisoned")
    assert save_poison.success is True
    assert game._l6_12_damage_after_traits(druid, 20, "fire") == 10  # Arid -> Fire Resistance

    druid.spell_selection = None
    for land, elem in (("polar", "cold"), ("temperate", "lightning"), ("tropical", "poison")):
        set_druid_land_type(druid, land)
        assert game._l6_12_damage_after_traits(druid, 20, elem) == 10


# ===========================================================================
# 9. Bard (College of Lore) — pp. 31, 33, 35
# ===========================================================================


def test_bard_magical_discoveries_l6_countercharm_l7_magical_secrets_l10():
    """Lore Bard L6 Magical Discoveries (p. 35), L7 Countercharm (p. 33), L10 Magical Secrets & d10 (pp. 31, 33)."""
    bard = _unit("bd1", "Cael", "bard", "college_of_lore", 5, 5, level=10, charisma=18)
    ally = _unit("a1", "Alden", "fighter", "champion", 10, 5, level=10, wisdom=10)  # 25 ft (<= 30 ft)
    far_ally = _unit("a2", "Far", "fighter", "champion", 13, 5, level=10, wisdom=10)  # 40 ft (> 30 ft)
    game = _game([bard, ally, far_ally], rolls=[4, 6, 17, 3])

    # Magical Discoveries (L6): 2 always-prepared Cleric/Druid/Wizard spells.
    picks = set_magical_discoveries(bard, ["fireball", "revivify"])
    assert picks == ("fireball", "revivify")
    assert "fireball" in bard.granted_abilities and "revivify" in bard.granted_abilities
    assert magical_discoveries(bard) == ("fireball", "revivify")
    assert replace_magical_discovery(bard, "revivify", "counterspell") == ("fireball", "counterspell")

    # Countercharm (L7): Reaction reroll with Advantage when self or ally within 30 ft fails Charmed/Frightened save.
    # Ally rolls d20=4 (fail vs DC 16); Countercharm rerolls Advantage (6, 17 -> 17 >= 16)!
    res = game._l6_12_resolve_save(
        ally, score=10, dc=16, ability="WIS", condition="charmed", auto_countercharm=True,
    )
    assert res.success is True
    assert res.advantage is True
    assert res.d20 == 17
    assert bard.reaction_available is False

    # Out-of-range ally (>30 ft) cannot receive Countercharm even with Reaction refreshed.
    bard.reaction_available = True
    res_far = game._l6_12_resolve_save(
        far_ally, score=10, dc=16, ability="WIS", condition="frightened", auto_countercharm=True,
    )
    assert res_far.success is False
    assert bard.reaction_available is True

    # Magical Secrets (L10) + d10 Bardic Die.
    assert bard_l6_12_inspiration_die(9) == 8
    assert bard_l6_12_inspiration_die(10) == 10
    secrets = magical_secrets_pool(10)
    assert "fireball" in secrets and "revivify" in secrets


# ===========================================================================
# 10. Sorcerer (Draconic Sorcery) — pp. 66, 70
# ===========================================================================


def test_sorcerer_elemental_affinity_l6_and_sorcery_incarnate_l7():
    """Draconic L6 Elemental Affinity (p. 70) & Sorcerer L7 Sorcery Incarnate (p. 66)."""
    catalog = _make_catalog()
    sorc = _unit(
        "s1", "Zara", "sorcerer", "draconic_sorcery", 5, 5, level=7,
        charisma=18,  # +4 CHA
        metamagic_choices=["careful", "empowered", "quickened"],
        feature_uses={"innate_sorcery": 0, "sorcery_points": 7},
    )
    game = _game([sorc])

    # Elemental Affinity (L6): Resistance to chosen draconic element + CHA mod to 1 matching spell damage roll.
    set_draconic_affinity_element(sorc, "fire")
    assert game._l6_12_damage_after_traits(sorc, 24, "fire") == 12
    assert game._l6_12_damage_after_traits(sorc, 24, "cold") == 24
    assert game._l6_12_spell_damage_bonus(sorc, "fireball", "fire") == 4
    assert game._l6_12_spell_damage_bonus(sorc, "fireball", "fire", already_applied_affinity=True) == 0
    assert game._l6_12_spell_damage_bonus(sorc, "lightning_bolt", "lightning") == 0

    # Before Innate Sorcery is active, max Metamagic options per spell is 1.
    assert max_metamagic_per_spell(sorc) == 1
    with pytest.raises(ValueError, match="at most 1"):
        game._ready_sorcery_incarnate_metamagic(sorc, ["careful", "empowered"])

    # Sorcery Incarnate (L7): activate Innate Sorcery for 2 SP (Bonus Action) when uses == 0.
    game._resolve_c5_l6_12_ability(sorc, catalog["sorcery_incarnate"], [])
    assert sorc.bonus_available is False
    assert sorc.feature_uses["sorcery_points"] == 5
    assert "innate_sorcery" in sorc.conditions
    assert sorc.timed_conditions["innate_sorcery"] == 10

    # While Innate Sorcery is active, Sorcery Incarnate allows up to 2 Metamagic options per spell!
    assert max_metamagic_per_spell(sorc) == 2
    readied = game._ready_sorcery_incarnate_metamagic(sorc, ["careful", "quickened"])
    assert readied == ("careful", "quickened")
    spent = game._spend_sorcery_incarnate_metamagic(sorc)
    assert spent == ("careful", "quickened")
    assert sorc.feature_uses["sorcery_points"] == 2  # 5 - (1 careful + 2 quickened)


# ===========================================================================
# 11. Edge Cases, Negative Guards & Schema Round-Trip
# ===========================================================================


def test_edge_cases_and_negative_guards():
    """Verify SRD 5.2 negative boundaries across Fighter, Barbarian, Paladin, Rogue, Wizard, Druid, Sorcerer."""
    catalog = _make_catalog()

    # Paladin Aura of Protection minimum +1 even with CHA 8 (-1 mod).
    low_cha_pal = _unit("p_low", "LowCha", "paladin", "devotion", 5, 5, level=6, charisma=8)
    assert aura_of_protection_bonus(low_cha_pal, [low_cha_pal]) == 1

    # Fighter Heroic Warrior does not grant out of combat (empty initiative_order).
    champ = _unit("f_ooc", "Champ", "fighter", "champion", 5, 5, level=10)
    g_ooc = _game([champ])
    g_ooc.initiative_order = []
    g_ooc._l6_12_turn_start(champ)
    assert not has_heroic_inspiration(champ)

    # Barbarian Retaliation works WITHOUT Rage, fails beyond 5 ft.
    barb = _unit("b_no_rage", "Krag", "barbarian", "berserker", 5, 5, level=11, conditions=[], armor_class=14)
    near_foe = _unit("g_near", "Near", "goblin", "", 6, 5, level=1, controller="ai", kind="goblin_spear", armor_class=10)
    far_foe = _unit("g_far", "Far", "goblin", "", 8, 5, level=1, controller="ai", kind="goblin_spear", armor_class=10)
    g_barb = _game([barb, near_foe, far_foe], rolls=[15, 5])
    info_far = g_barb._l6_12_on_damage_taken(barb, far_foe, 5, Dice(g_barb.rng), hp_before=70, was_raging=False)
    assert info_far["retaliation_available"] is False
    info_near = g_barb._l6_12_on_damage_taken(
        barb, near_foe, 5, Dice(g_barb.rng), hp_before=70, was_raging=False, auto_retaliation=True,
    )
    assert info_near["retaliation_available"] is True
    assert info_near["retaliation_result"]["damage"] > 0

    # Relentless Rage does not trigger on instant death or when not Raging.
    barb.hp = 0
    info_inst = g_barb._l6_12_on_damage_taken(
        barb, near_foe, 200, Dice(g_barb.rng), hp_before=10, was_raging=True, instant_death=True,
    )
    assert info_inst["relentless_rage_saved"] is False
    assert barb.hp == 0

    # Brutal Strike cannot apply when attack has Disadvantage.
    barb.hp = 70
    barb.conditions = ["rage", "reckless_attack"]
    g_barb._resolve_c5_l6_12_ability(barb, catalog["brutal_strike"], [], effect="hamstring_blow")
    mods_dis = g_barb._l6_12_prepare_attack_modifiers(barb, near_foe, own_turn=True, has_disadvantage=True)
    assert mods_dis["brutal_strike_effect"] is None
    assert mods_dis["forgo_advantage"] is False

    # Rogue L10 capped at 1 Cunning Strike effect (L11 unlocks 2).
    rogue10 = _unit("rg10", "Rogue10", "rogue", "thief", 5, 5, level=10)
    assert max_cunning_strike_effects(rogue10) == 1
    with pytest.raises(ValueError, match="at most 1"):
        l6_12_cunning_strike_dice(rogue10, 5, ["cunning_strike_trip", "cunning_strike_withdraw"])

    # Wizard Sculpt Spells rejects non-Evocation spell and exceeding 1 + spell_level cap.
    wiz = _unit("w_edge", "Wiz", "wizard", "evoker", 2, 5, level=6)
    allies = [_unit(f"a{i}", f"A{i}", "fighter", "champion", 5 + i, 5, level=6) for i in range(4)]
    g_wiz = _game([wiz, *allies])
    with pytest.raises(ValueError, match="Evocation"):
        g_wiz._l6_12_sculpt_evocation(wiz, "web", 2, [allies[0].id], allies)
    with pytest.raises(ValueError, match="at most 2"):
        g_wiz._l6_12_sculpt_evocation(wiz, "burning_hands", 1, [a.id for a in allies[:3]], allies)

    # Sorcerer Sorcery Incarnate rejected if normal Innate Sorcery uses remain or SP < 2.
    sorc = _unit(
        "s_edge", "Sorc", "sorcerer", "draconic_sorcery", 5, 5, level=7,
        feature_uses={"innate_sorcery": 1, "sorcery_points": 7},
    )
    g_sorc = _game([sorc])
    with pytest.raises(ValueError, match="normal Innate Sorcery uses"):
        g_sorc._resolve_c5_l6_12_ability(sorc, catalog["sorcery_incarnate"], [])
    sorc.feature_uses["innate_sorcery"] = 0
    sorc.feature_uses["sorcery_points"] = 1
    with pytest.raises(ValueError, match="2 Sorcery Points"):
        g_sorc._resolve_c5_l6_12_ability(sorc, catalog["sorcery_incarnate"], [])

    # Druid Natural Recovery rejects exceeding budget or unexpended slots.
    druid = _unit(
        "d_edge", "Druid", "druid", "circle_of_the_land", 5, 5, level=6,
        spell_slots_1=4, spell_slots_1_max=4,
        spell_slots_2=2, spell_slots_2_max=3,
        spell_slots_3=2, spell_slots_3_max=3,
    )
    g_druid = _game([druid])
    with pytest.raises(ValueError, match="exceed budget"):
        g_druid._resolve_natural_recovery_short_rest(druid, [3, 2])  # sum 5 > budget 3
    with pytest.raises(ValueError, match="only 0 expended"):
        g_druid._resolve_natural_recovery_short_rest(druid, [1])

    # Schema closure: mutated units round-trip cleanly through Pydantic Unit validation.
    set_draconic_affinity_element(sorc, "lightning")
    set_druid_land_type(druid, "polar")
    for unit in (low_cha_pal, champ, barb, rogue10, wiz, sorc, druid):
        rebuilt = Unit.model_validate(unit.model_dump())
        assert rebuilt.spell_modifiers == unit.spell_modifiers
        assert rebuilt.feature_uses == unit.feature_uses


def test_live_thief_l9_supreme_sneak_and_rogue_l11_combo_cunning_strike():
    """Live combat flow: Thief L9 retains Hide via Stealth Attack; Rogue L11 pairs 2 Cunning Strike effects."""
    from models import AttackAction, DecideAction, SettleCombatAction

    # 1. Thief L9 hidden before attack -> Stealth Attack offered -> stays hidden after hit!
    thief = _unit(
        "r9", "Vex", "rogue", "thief", 5, 5, level=9,
        kind="elf_rogue", dexterity=18,
        attack_name="Shortbow", attack_kind="ranged_weapon",
        attack_bonus=8, ranged_attack=8, damage_dice=1, damage_die=6, damage_modifier=4,
        range_feet=80, conditions=["invisible"], stealth_dc=19,
    )
    foe = _unit("g1", "Bandit", "goblin", "", 8, 5, level=1, controller="ai", kind="goblin_spear", hp=90, hp_max=90, armor_class=12)
    g = _game([thief, foe], rolls=[15, 14, 4, 3, 3, 3, 3])
    g.selected_unit_id = thief.id
    g.active_unit_id = thief.id
    st = g.apply(AttackAction(unit_id=thief.id, target_id=foe.id))
    assert st.pending_decision is not None
    opt_ids = [o.id for o in st.pending_decision.options]
    assert "cunning_strike_stealth_attack" in opt_ids
    st = g.apply(DecideAction(decision_id=st.pending_decision.id, option_id="cunning_strike_stealth_attack"))
    if st.playback is not None:
        st = g.apply(SettleCombatAction())
    assert "invisible" in thief.conditions
    assert thief.stealth_dc == 19
    assert foe.hp < 90

    # 2. Rogue L11 offers 2-effect combo (Trip + Withdraw) in live attack flow
    rogue11 = _unit(
        "r11", "Sable", "rogue", "thief", 5, 5, level=11,
        kind="elf_rogue", dexterity=18,
        attack_name="Shortsword", attack_kind="melee", weapon_properties=["finesse", "light"],
        attack_bonus=8, melee_attack=8, damage_dice=1, damage_die=6, damage_modifier=4,
        range_feet=5,
    )
    ally = _unit("a1", "Bram", "fighter", "champion", 6, 4, level=11)
    foe2 = _unit("g2", "Orc", "goblin", "", 6, 5, level=1, controller="ai", kind="goblin_spear", hp=120, hp_max=120, armor_class=12)
    g2 = _game([rogue11, ally, foe2], rolls=[16, 4, 3, 3, 3, 3, 2])
    g2.selected_unit_id = rogue11.id
    g2.active_unit_id = rogue11.id
    st2 = g2.apply(AttackAction(unit_id=rogue11.id, target_id=foe2.id))
    assert st2.pending_decision is not None
    combo_id = "cunning_strike_trip+cunning_strike_withdraw"
    assert combo_id in [o.id for o in st2.pending_decision.options]
    st2 = g2.apply(DecideAction(decision_id=st2.pending_decision.id, option_id=combo_id))
    if st2.playback is not None:
        st2 = g2.apply(SettleCombatAction())
    assert "prone" in foe2.conditions
    assert foe2.hp < 120


def test_live_evoker_l10_sunbeam_and_bolt_sculpt_and_empowered_evocation():
    """Live Evoker L10 Sunbeam + Sunbeam Ray protect allies via Sculpt Spells and add +INT damage."""
    from models import Vec2
    from srd.abilities import ABILITIES

    evoker = _unit(
        "w10", "Elara", "wizard", "evoker", 2, 5, level=10,
        kind="mage", intelligence=20, spellcasting_ability="intelligence",
        granted_abilities=["sunbeam"],
    )
    evoker.spell_slots_6 = 2
    evoker.spell_slots_6_max = 2
    ally = _unit("a1", "Alden", "fighter", "champion", 5, 5, level=10, hp=80, hp_max=80)
    foe = _unit("g1", "Troll", "goblin", "", 7, 5, level=8, controller="ai", kind="goblin_spear", hp=120, hp_max=120, constitution=10)
    # Cast: 6d8 (all 4s = 24) + INT (+5) = 29; foe fails CON (2) -> 29 & Blinded; ally sculpted -> 0 & not Blinded.
    # Bolt: 6d8 (all 4s = 24) + INT (+5) = 29; foe fails CON (2) -> 29; ally sculpted -> 0.
    g = _game([evoker, ally, foe], rolls=[4] * 6 + [2] + [4] * 6 + [2])
    g._resolve_c5_l4_l6_ability(evoker, ABILITIES["sunbeam"], [], aim=Vec2(x=8, y=5))
    assert ally.hp == 80 and "blinded" not in ally.conditions
    assert foe.hp == 120 - 29 and "blinded" in foe.conditions

    evoker.action_available = True
    g._resolve_c5_l4_l6_ability(evoker, ABILITIES["sunbeam_bolt"], [], aim=Vec2(x=8, y=5))
    assert ally.hp == 80 and "blinded" not in ally.conditions
    assert foe.hp == 120 - 58


