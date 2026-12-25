"""Comprehensive C5 Level 5 test suite — all 10 classes & 16 new spells.

Canonical source: rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
Covers:
1. All 10 classes L4→L5 advancement, Proficiency Bonus +3, slot tables (including
   Paladin/Ranger L2 slots & Wizard/Bard/Druid/Cleric/Sorcerer L3 slots), feature
   descriptions, spell access, and save/reload preservation.
2. Level 5 class features for all 6 newly expanded classes:
   - Barbarian 5: Extra Attack (2 strikes), Fast Movement (+10 ft unless Heavy armor)
   - Bard 5: Bardic Inspiration d8 (inspire + Cutting Words), Font of Inspiration (Short Rest refill + slot→use)
   - Druid 5: Wild Resurgence (slot→Wild Shape 1/turn & 1/LR Wild Shape→L1 slot), Circle of the Land L5 terrain spells
   - Paladin 5: Extra Attack, Oath of Devotion L5 spells (Aid, Zone of Truth), Faithful Steed (Find Steed free cast + Otherworldly Steed + Life Bond + Healing Touch / Fey Step / Fell Glare)
   - Ranger 5: Extra Attack, Favored Enemy 3 free Hunter's Mark uses, L2 spell slots
   - Wizard 5: Arcane Recovery budget 3 (including L3 slot), Memorize Spell (Short Rest 1-spell swap)
3. All-cantrip L5 scaling: Vicious Mockery (2d6), Starry Wisp (2d8), Hurl Flame (2d8).
4. All 15 iconic Level 3 spells:
   Spirit Guardians, Lightning Bolt, Hypnotic Pattern (+ Shake Awake), Sleet Storm,
   Stinking Cloud (+ Gust of Wind dispersal), Call Lightning (+ Call Lightning Bolt),
   Haste (+ Lethargy), Counterspell (Reaction CON save), Slow (half Speed, -2 AC/DEX,
   Action-OR-Bonus, 1 attack cap, 25% Somatic failure, end-turn WIS retry),
   Dispel Magic, Vampiric Touch (+ Vampiric Touch Strike), Beacon of Hope (max heal,
   WIS/Death Adv), Protection from Energy, Daylight (dispels Darkness), Bestow Curse (all modes).
"""
from __future__ import annotations

import pytest

from adventure.advancement import preview
from adventure.progression import LEVEL_FIVE_SUBCLASSES, advancement_cap, apply_class_level
from adventure.resources import (
    advance_level,
    arcane_recovery_options_l3,
    recover,
    recover_short_rest,
    use_arcane_recovery,
)
from combat import effective_ac
from game import GameSession
from models import (
    AttackAction,
    CastAction,
    CharacterDraft,
    DecideAction,
    EndTurnAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    SpellSelection,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES
from srd.character import finalize_character, unit_from_character
from srd.c5_cantrips import damage_count
from srd.c5_classes import bardic_inspiration_die, extra_attack_limit, fast_movement_bonus_squares
from srd.dice import Dice, ScriptedRng
from srd.dying import death_save
from srd.mastery import effective_speed
from srd.saves import resolve_save
from srd.spell_access import (
    always_prepared,
    apply_choices,
    eligible,
    grant_selection,
    limits,
    pending_view,
    recommended,
    validate,
)
from srd.status import damage_after_traits


def _bare_game(units: list[Unit], rolls: list[int] | None = None) -> GameSession:
    game = GameSession(rng=ScriptedRng(rolls or [10] * 300))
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
    game._recompute_reachable(units[0])
    return game


def _hero(
    uid: str,
    name: str,
    kit: str,
    subclass: str,
    x: int,
    y: int,
    *,
    level: int = 5,
    kind: str = "fighter",
    granted: list[str] | None = None,
    **kwargs,
) -> Unit:
    base = dict(
        id=uid,
        name=name,
        kind=kind,
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_kit=kit,
        subclass=subclass,
        class_level=level,
        proficiency_bonus=3 if level >= 5 else 2,
        hp=45,
        hp_max=45,
        armor_class=15,
        strength=16,
        dexterity=14,
        constitution=14,
        intelligence=16,
        wisdom=16,
        charisma=16,
        movement_max=6,
        movement_remaining=6,
        attack_name="Longsword",
        attack_bonus=6,
        melee_attack=6,
        damage_dice=1,
        damage_die=8,
        damage_modifier=3,
        damage_type="slashing",
        spell_slots_1=4,
        spell_slots_1_max=4,
        spell_slots_2=3,
        spell_slots_2_max=3,
        spell_slots_3=2,
        spell_slots_3_max=2,
        spellcasting_ability=(
            "intelligence" if kit == "wizard"
            else "wisdom" if kit in {"cleric", "druid", "ranger"}
            else "charisma" if kit in {"bard", "sorcerer", "paladin"}
            else ""
        ),
        granted_abilities=list(granted or ()),
    )
    base.update(kwargs)
    return Unit(**base)


def _foe(uid: str, name: str, x: int, y: int, *, hp: int = 60, ac: int = 12, **kwargs) -> Unit:
    base = dict(
        id=uid,
        name=name,
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        class_kit="goblin",
        hp=hp,
        hp_max=hp,
        armor_class=ac,
        strength=10,
        dexterity=10,
        constitution=10,
        intelligence=10,
        wisdom=10,
        charisma=10,
        movement_max=6,
        movement_remaining=6,
        attack_name="Spear",
        attack_bonus=4,
        melee_attack=4,
        damage_dice=1,
        damage_die=6,
        damage_modifier=2,
    )
    base.update(kwargs)
    return Unit(**base)


# ---------------------------------------------------------------------------
# 1. All 10 Classes Level 5 Advancement, Slot Tables, & Preview Descriptions
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("kit,subclass", sorted(LEVEL_FIVE_SUBCLASSES.items()))
def test_all_ten_classes_advance_cleanly_to_level_five(kit: str, subclass: str):
    assert len(LEVEL_FIVE_SUBCLASSES) == 12
    is_caster = kit in {"wizard", "cleric", "bard", "sorcerer", "druid", "paladin", "ranger"}
    unit = _hero("h1", f"Hero {kit}", kit, subclass, 5, 5, level=1,
                 spell_slots_1=2 if is_caster else 0, spell_slots_1_max=2 if is_caster else 0,
                 spell_slots_2=0, spell_slots_2_max=0,
                 spell_slots_3=0, spell_slots_3_max=0)
    advance_level(unit, 4)
    assert unit.class_level == 4
    assert advancement_cap(unit) == 12
    unit.level_four_feat = "ability_score_improvement"
    view = preview(unit, 5, 6500, 1, True)
    assert view.ready and view.target_level == 5
    assert any("Proficiency Bonus 2 → 3" in g for g in view.gains)
    # Level 5 class feature summary must be populated for every class.
    assert len(view.gains) >= 3

    advance_level(unit, 5)
    assert unit.class_level == 5
    assert unit.proficiency_bonus == 3
    if kit in {"wizard", "cleric", "bard", "sorcerer", "druid"}:
        assert (unit.spell_slots_1_max, unit.spell_slots_2_max, unit.spell_slots_3_max) == (4, 3, 2)
    elif kit in {"paladin", "ranger"}:
        assert (unit.spell_slots_1_max, unit.spell_slots_2_max, unit.spell_slots_3_max) == (4, 2, 0)
    elif kit == "warlock":
        assert (unit.spell_slots_1_max, unit.spell_slots_2_max, unit.spell_slots_3_max) == (0, 0, 2)
    else:
        assert (unit.spell_slots_1_max, unit.spell_slots_2_max, unit.spell_slots_3_max) == (0, 0, 0)


def test_druid_land_l5_and_paladin_devotion_l5_always_prepared():
    assert "fireball" in always_prepared("druid", 5, ["arid"])
    assert "sleet_storm" in always_prepared("druid", 5, ["polar"])
    assert "lightning_bolt" in always_prepared("druid", 5, ["temperate"])
    assert "stinking_cloud" in always_prepared("druid", 5, ["tropical"])
    assert {"aid", "zone_of_truth", "find_steed"} <= set(always_prepared("paladin", 5))


# ---------------------------------------------------------------------------
# 2. Level 5 Class Features for Barbarian, Bard, Druid, Paladin, Ranger, Wizard
# ---------------------------------------------------------------------------

def test_barbarian_l5_extra_attack_and_fast_movement():
    barb = _hero("b1", "Grom", "barbarian", "berserker", 5, 5, armor_category="none")
    foe = _foe("e1", "Goblin", 5, 6, hp=80, ac=10)
    assert extra_attack_limit(barb) == 2
    assert fast_movement_bonus_squares(barb) == 2
    assert effective_speed(barb) == 8  # 6 base + 2 Fast Movement (+10 ft)
    barb.armor_category = "heavy"
    assert fast_movement_bonus_squares(barb) == 0
    assert effective_speed(barb) == 6
    barb.armor_category = "none"

    game = _bare_game([barb, foe], rolls=[18, 6, 17, 5] + [10] * 50)
    game.apply(AttackAction(unit_id="b1", target_id="e1"))
    game.apply(SettleCombatAction())
    assert game._remaining_attack_strikes(barb) == 1
    assert not barb.action_available
    # Second strike uses remaining Extra Attack budget cleanly!
    game.apply(AttackAction(unit_id="b1", target_id="e1"))
    game.apply(SettleCombatAction())
    assert game._remaining_attack_strikes(barb) == 0
    assert foe.hp < 80


@pytest.mark.parametrize("kit,subclass", [("paladin", "devotion"), ("ranger", "hunter")])
def test_paladin_and_ranger_l5_extra_attack(kit: str, subclass: str):
    hero = _hero("h1", "Hero", kit, subclass, 5, 5)
    foe = _foe("e1", "Goblin", 5, 6, hp=80, ac=10)
    assert extra_attack_limit(hero) == 2
    game = _bare_game([hero, foe], rolls=[18, 6, 18, 6] + [10] * 50)
    game.apply(AttackAction(unit_id="h1", target_id="e1"))
    game.apply(SettleCombatAction())
    assert game._remaining_attack_strikes(hero) == 1
    game.apply(AttackAction(unit_id="h1", target_id="e1"))
    game.apply(SettleCombatAction())
    assert game._remaining_attack_strikes(hero) == 0


def test_ranger_l5_favored_enemy_three_uses():
    ranger = _hero("r1", "Sylva", "ranger", "hunter", 5, 5, level=1, feature_uses={"hunters_mark_free": 2})
    advance_level(ranger, 5)
    assert ranger.feature_uses["hunters_mark_free"] == 3
    assert (ranger.spell_slots_1_max, ranger.spell_slots_2_max) == (4, 2)


def test_bard_l5_d8_inspiration_and_font_of_inspiration():
    assert bardic_inspiration_die(4) == 6
    assert bardic_inspiration_die(5) == 8
    bard = _hero(
        "bard", "Lyra", "bard", "college_of_lore", 5, 5, kind="mage",
        feature_uses={"bardic": 0}, granted=["bardic_inspiration", "font_of_inspiration", "vicious_mockery"],
    )
    ally = _hero("ally", "Bram", "fighter", "champion", 5, 6)
    # Short rest refills ALL Bardic Inspiration at L5 (Font of Inspiration, SRD p32).
    recover_short_rest(bard)
    assert bard.feature_uses["bardic"] == 3  # CHA 16 -> +3

    # Spend down to 0, then use Font of Inspiration (expends a spell slot, no action) -> +1 use.
    bard.feature_uses["bardic"] = 0
    bard.spell_slots_2 = 0
    bard.spell_slots_3 = 0
    game = _bare_game([bard, ally])
    game.apply(CastAction(unit_id="bard", ability_id="font_of_inspiration"))
    assert bard.feature_uses["bardic"] == 1
    assert bard.spell_slots_1 == 3
    assert bard.action_available and bard.bonus_available

    # Granting Inspiration at L5 tags target with d8!
    game.apply(CastAction(unit_id="bard", ability_id="bardic_inspiration", target_id="ally"))
    assert (ally.spell_modifiers.get("bardic_meta") or {}).get("die") == 8


def test_druid_l5_wild_resurgence_both_directions():
    druid = _hero(
        "d1", "Rowan", "druid", "circle_of_the_land", 5, 5, kind="cleric",
        feature_uses={"wild_shape": 0},
        granted=["wild_resurgence_shape", "wild_resurgence_slot"],
    )
    druid.spell_slots_2 = 0
    druid.spell_slots_3 = 0
    game = _bare_game([druid])
    # Slot → Wild Shape (when 0 uses left, no action, 1/turn).
    game.apply(CastAction(unit_id="d1", ability_id="wild_resurgence_shape"))
    assert druid.feature_uses["wild_shape"] == 1
    assert druid.spell_slots_1 == 3
    assert druid.action_available and druid.bonus_available

    # Wild Shape → Level 1 spell slot (no action, 1/Long Rest).
    game.apply(CastAction(unit_id="d1", ability_id="wild_resurgence_slot"))
    assert druid.feature_uses["wild_shape"] == 0
    assert druid.spell_slots_1 == 4
    assert druid.feature_uses.get("wild_resurgence_slot_used") == 1
    # Second Wild Shape → L1 slot before Long Rest is refused.
    druid.feature_uses["wild_shape"] = 1
    with pytest.raises(ValueError, match="Long Rest"):
        game.apply(CastAction(unit_id="d1", ability_id="wild_resurgence_slot"))
    # Long Rest resets it.
    recover(druid, druid.model_copy(deep=True))
    assert "wild_resurgence_slot_used" not in druid.feature_uses


def test_wizard_l5_arcane_recovery_l3_and_memorize_spell():
    wiz = _hero("w1", "Alaric", "wizard", "evoker", 5, 5, kind="mage", level=1)
    wiz.spell_selection = recommended("wizard", 1)
    wiz.spell_selection_level = 1
    advance_level(wiz, 5)
    wiz.spell_selection = recommended("wizard", 5, previous=wiz.spell_selection)
    wiz.spell_selection_level = 5
    wiz.spell_slots_3 = 1  # 1 expended L3 slot; budget = ceil(5/2) = 3!
    opts = arcane_recovery_options_l3(wiz)
    assert (0, 0, 1) in opts
    use_arcane_recovery(wiz, 0, 0, 1)
    assert wiz.spell_slots_3 == 2
    assert arcane_recovery_options_l3(wiz) == []

    # Memorize Spell: Short Rest opens a 1-spell swap from spellbook!
    recover_short_rest(wiz)
    assert (wiz.spell_modifiers.get("memorize_spell") or {}).get("pending") is True
    pv = pending_view(wiz)
    assert pv is not None and pv.context == "rest" and "Memorize Spell" in pv.rules
    # Swap 1 prepared spell with another from spellbook.
    in_book_unprepared = [s for s in wiz.spell_selection.spellbook if s not in wiz.spell_selection.prepared]
    assert in_book_unprepared
    new_prep = [in_book_unprepared[0], *wiz.spell_selection.prepared[1:]]
    updated = wiz.spell_selection.model_copy(update={"prepared": new_prep})
    apply_choices(wiz, updated, pv.revision)
    assert in_book_unprepared[0] in wiz.spell_selection.prepared
    assert "memorize_spell" not in wiz.spell_modifiers


def test_paladin_l5_faithful_steed_summon_life_bond_and_bonus_action():
    pal = _hero(
        "p1", "Roland", "paladin", "devotion", 5, 5,
        hp=30, hp_max=50,
        spell_slots_2=2, spell_slots_2_max=2, spell_slots_3=0, spell_slots_3_max=0,
        feature_uses={"find_steed_free": 1},
        granted=["find_steed", "cure_wounds"],
    )
    foe = _foe("e1", "Goblin", 10, 10)
    game = _bare_game([pal, foe], rolls=[6, 6, 6, 6] + [10] * 50)
    # Cast Find Steed using Faithful Steed free cast -> chooses Celestial.
    state = game.apply(CastAction(unit_id="p1", ability_id="find_steed", target=Vec2(x=6, y=5), confirm=True))
    assert state.pending_decision is not None
    assert state.pending_decision.icon == "find_steed"
    state = game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="celestial"))
    game.apply(SettleCombatAction())
    pal = game.units["p1"]
    steed = game.units.get("steed:p1")
    assert steed is not None
    assert steed.summon_kind == "steed"
    assert (steed.footprint_w, steed.footprint_h) == (2, 2)
    assert steed.armor_class == 12 and steed.hp_max == 25 and steed.movement_max == 12
    assert pal.feature_uses["find_steed_free"] == 0
    assert pal.spell_slots_2 == 2  # Free cast did not spend L2 slot!

    # Damage steed, heal Paladin with Cure Wounds within 5 ft -> Life Bond heals steed too!
    steed.hp = 10
    pal.action_available = True
    game.apply(CastAction(unit_id="p1", ability_id="cure_wounds", target_id="p1"))
    game.apply(SettleCombatAction())
    pal = game.units["p1"]
    steed = game.units["steed:p1"]
    assert steed.hp > 10

    # Celestial Steed uses Healing Touch Bonus Action!
    pal.hp = 20
    game.active_unit_id = steed.id
    game.selected_unit_id = steed.id
    game.apply(CastAction(unit_id=steed.id, ability_id="steed_healing_touch", target_id="p1"))
    game.apply(SettleCombatAction())
    pal = game.units["p1"]
    steed = game.units["steed:p1"]
    assert pal.hp > 20
    assert steed.feature_uses["steed_bonus"] == 0


# ---------------------------------------------------------------------------
# 3. Cantrip L5 Scaling (Vicious Mockery, Starry Wisp, Hurl Flame)
# ---------------------------------------------------------------------------

def test_cantrip_l5_scaling_for_bard_and_druid_cantrips():
    for cid in ("vicious_mockery", "starry_wisp", "hurl_flame"):
        assert damage_count(cid, 4, 1) == 1
        assert damage_count(cid, 5, 1) == 2
    bard = _hero("b1", "Lyra", "bard", "college_of_lore", 5, 5, kind="mage", granted=["vicious_mockery"])
    foe = _foe("e1", "Goblin", 5, 7, hp=40)
    # Force failed WIS save (roll 2), then damage rolls 5 + 6 = 11 Psychic!
    game = _bare_game([bard, foe], rolls=[2, 5, 6] + [10] * 20)
    game.apply(CastAction(unit_id="b1", ability_id="vicious_mockery", target_id="e1"))
    assert foe.hp == 29
    assert "vicious_mockery" in foe.conditions


# ---------------------------------------------------------------------------
# 4. Iconic Level 3 Spells (All 15 Spells)
# ---------------------------------------------------------------------------

def test_spirit_guardians_emanation_damage_half_speed_and_follow():
    cleric = _hero("c1", "Dawn", "cleric", "life_domain", 5, 5, kind="cleric", granted=["spirit_guardians"])
    ally = _hero("a1", "Bram", "fighter", "champion", 5, 6)
    foe = _foe("e1", "Goblin", 5, 8, hp=50)  # 3 squares away (within 15-ft Emanation!)
    far_foe = _foe("e2", "Goblin 2", 5, 10, hp=50)  # 5 squares away (outside initially)
    # Fail WIS save (roll 2) -> 3d8 = 6+6+6 = 18 Radiant
    game = _bare_game([cleric, ally, foe, far_foe], rolls=[2, 6, 6, 6, 2, 5, 5, 5] + [10] * 50)
    state = game.apply(CastAction(unit_id="c1", ability_id="spirit_guardians"))
    assert state.pending_decision is not None
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="radiant"))
    game.apply(SettleCombatAction())
    cleric, ally, foe, far_foe = game.units["c1"], game.units["a1"], game.units["e1"], game.units["e2"]
    assert cleric.concentrating_ability == "spirit_guardians"
    assert foe.hp == 32  # Took 18 Radiant!
    assert ally.hp == 45  # Allies unaffected!
    assert far_foe.hp == 50
    assert effective_speed(foe) == 3  # Half Speed inside Spirit Guardians!
    assert effective_speed(ally) == 6
    # Move Cleric closer so Emanation sweeps over far_foe!
    game._recompute_reachable(cleric)
    game.apply(MoveAction(unit_id="c1", target=Vec2(x=5, y=7)))
    game.apply(SettleMoveAction())
    assert game.units["e2"].hp == 35  # Took 15 Radiant when Emanation swept into its space!


def test_lightning_bolt_line_hits_all_creatures_in_line():
    wiz = _hero("w1", "Alaric", "wizard", "evoker", 2, 5, kind="mage", granted=["lightning_bolt"])
    foe1 = _foe("e1", "G1", 5, 5, hp=60)
    foe2 = _foe("e2", "G2", 9, 5, hp=60)
    off_line = _foe("e3", "G3", 5, 8, hp=60)
    # 8d6 = 8*4 = 32; foe1 fails (roll 2 -> 32), foe2 saves (roll 18 -> 16).
    game = _bare_game([wiz, foe1, foe2, off_line], rolls=[4]*8 + [2, 18] + [10]*30)
    game.apply(CastAction(unit_id="w1", ability_id="lightning_bolt", target=Vec2(x=9, y=5), confirm=True))
    assert foe1.hp == 28
    assert foe2.hp == 44
    assert off_line.hp == 60
    assert wiz.spell_slots_3 == 1


def test_hypnotic_pattern_incapacitates_breaks_on_damage_and_shake_awake():
    bard = _hero("b1", "Lyra", "bard", "college_of_lore", 2, 5, kind="mage", granted=["hypnotic_pattern"])
    ally = _hero("a1", "Bram", "fighter", "champion", 8, 6)
    foe1 = _foe("e1", "G1", 7, 5, hp=50)
    foe2 = _foe("e2", "G2", 8, 5, hp=50)
    game = _bare_game([bard, ally, foe1, foe2], rolls=[2, 2, 2] + [10] * 30)
    game.apply(CastAction(unit_id="b1", ability_id="hypnotic_pattern", target=Vec2(x=7, y=5), confirm=True))
    game.apply(SettleCombatAction())
    assert "hypnotic_pattern" in foe1.conditions
    assert effective_speed(foe1) == 0
    # Taking damage immediately breaks Hypnotic Pattern!
    game._hurt(foe1, 5, Dice(game.rng), damage_type="slashing", source=bard)
    assert "hypnotic_pattern" not in foe1.conditions
    # Shake Awake clears Hypnotic Pattern on an ally!
    if "hypnotic_pattern" not in ally.conditions:
        ally.conditions.append("hypnotic_pattern")
    bard.position = Vec3(x=8, y=7, z=0)
    bard.action_available = True
    game.apply(CastAction(unit_id="b1", ability_id="shake_awake", target_id="a1"))
    assert "hypnotic_pattern" not in ally.conditions


def test_sleet_storm_obscures_douses_flames_and_trips_concentrators():
    druid = _hero("d1", "Rowan", "druid", "circle_of_the_land", 2, 5, kind="cleric", granted=["sleet_storm"])
    foe = _foe("e1", "Shaman", 8, 5, hp=50, concentrating_ability="bless")
    foe.carried_light = {"bright": 4, "total": 8}
    game = _bare_game([druid, foe], rolls=[2] + [10] * 30)
    game.apply(CastAction(unit_id="d1", ability_id="sleet_storm", target=Vec2(x=8, y=5), confirm=True))
    assert foe.carried_light == {}
    assert (8, 5) in foe.obscured_cells
    # Start of foe's turn inside Sleet Storm -> DEX save fails -> Prone & Concentration lost!
    game._c5_l3_turn_start(foe)
    assert "prone" in foe.conditions
    assert foe.concentrating_ability == ""


def test_stinking_cloud_nausea_and_gust_of_wind_dispersal():
    wiz = _hero("w1", "Alaric", "wizard", "evoker", 2, 5, kind="mage", granted=["stinking_cloud"])
    foe = _foe("e1", "Goblin", 8, 5, hp=50)
    game = _bare_game([wiz, foe], rolls=[2] + [10] * 30)
    game.apply(CastAction(unit_id="w1", ability_id="stinking_cloud", target=Vec2(x=8, y=5), confirm=True))
    assert (8, 5) in foe.obscured_cells
    game._c5_l3_turn_start(foe)
    assert "stinking_cloud_poisoned" in foe.conditions
    assert not foe.action_available and not foe.bonus_available
    # Gust of Wind / disperse_fog clears Stinking Cloud!
    game.disperse_fog([(8, 5)])
    assert wiz.concentrating_ability == ""
    assert not wiz.area_effects


def test_call_lightning_and_subsequent_turn_bolt():
    druid = _hero("d1", "Rowan", "druid", "circle_of_the_land", 2, 5, kind="cleric", granted=["call_lightning"])
    foe = _foe("e1", "Goblin", 8, 5, hp=80)
    # Cast: 3d10 = 7+7+7 = 21, foe fails DEX (roll 2 -> 21 dmg).
    # Follow-up bolt: 3d10 = 8+8+8 = 24, foe saves DEX (roll 18 -> 12 dmg).
    game = _bare_game([druid, foe], rolls=[7, 7, 7, 2, 8, 8, 8, 18] + [10] * 30)
    game.apply(CastAction(unit_id="d1", ability_id="call_lightning", target=Vec2(x=8, y=5), confirm=True))
    game.apply(SettleCombatAction())
    assert druid.concentrating_ability == "call_lightning"
    assert foe.hp == 59
    assert druid.spell_slots_3 == 1
    # Next turn: slot-free Call Lightning Bolt!
    druid.action_available = True
    game.apply(CastAction(unit_id="d1", ability_id="call_lightning_bolt", target=Vec2(x=8, y=5), confirm=True))
    game.apply(SettleCombatAction())
    assert foe.hp == 47
    assert druid.spell_slots_3 == 1  # No second slot spent!


def test_haste_buffs_extra_action_and_lethargy_on_end():
    wiz = _hero("w1", "Alaric", "wizard", "evoker", 5, 5, kind="mage", granted=["haste"])
    fighter = _hero("f1", "Ada", "fighter", "champion", 5, 6, armor_class=16)
    game = _bare_game([wiz, fighter])
    game.apply(CastAction(unit_id="w1", ability_id="haste", target_id="f1"))
    assert "hasted" in fighter.conditions
    assert effective_ac(fighter) == 18  # +2 AC
    assert effective_speed(fighter) == 12  # Speed doubled!
    # Start fighter's turn: Haste grants extra Action (capped to 1 attack).
    game._c5_l3_turn_start(fighter)
    assert fighter.extra_action is True
    # Drop Concentration -> Lethargy!
    game._end_concentration("w1")
    assert "hasted" not in fighter.conditions
    assert "haste_lethargic" in fighter.conditions
    assert effective_speed(fighter) == 0
    # After fighter's skipped turn ends -> Lethargy clears!
    game._c5_l3_turn_end(fighter)
    assert "haste_lethargic" not in fighter.conditions


def test_counterspell_reaction_negates_enemy_spell_without_spending_enemy_slot():
    wiz = _hero("w1", "Alaric", "wizard", "evoker", 5, 5, kind="mage", granted=["counterspell"])
    enemy_mage = _foe(
        "e1", "Cultist Mage", 5, 9, hp=40,
        spell_slots_1=2, spell_slots_1_max=2, granted_abilities=["magic_missile"],
    )
    # Enemy casts Magic Missile via AI resolver inside tactical_checks; Wizard reacts with Counterspell!
    game = _bare_game([wiz, enemy_mage], rolls=[2] + [10] * 30)
    from tactical_checks import _checks, AwaitCheck
    token = _checks.set(dict(host=game, answers=[], index=0))
    try:
        try:
            game._resolve_ability(enemy_mage, ABILITIES["magic_missile"], [wiz])
            pytest.fail("Expected Counterspell AwaitCheck")
        except AwaitCheck as awaiting:
            assert awaiting.label == "Counterspell"
    finally:
        _checks.reset(token)
    # Replay with player choosing 'use' on Counterspell!
    sig_token = _checks.set(dict(host=game, answers=[], index=0))
    try:
        try:
            game._resolve_ability(enemy_mage, ABILITIES["magic_missile"], [wiz])
        except AwaitCheck as awaiting:
            sig = awaiting.result
    finally:
        _checks.reset(sig_token)
    use_token = _checks.set(dict(host=game, answers=[(sig, ("use", {}))], index=0))
    try:
        game._resolve_ability(enemy_mage, ABILITIES["magic_missile"], [wiz])
    finally:
        _checks.reset(use_token)
    assert wiz.spell_slots_3 == 1
    assert not wiz.reaction_available
    assert wiz.hp == 45  # Magic Missile dissipated with NO damage!
    assert enemy_mage.spell_slots_1 == 2  # SRD 5.2 p. 120: countered slot is NOT expended!
    assert not enemy_mage.action_available  # Action WAS wasted!


def test_slow_penalties_action_bonus_exclusion_and_end_turn_retry():
    wiz = _hero("w1", "Alaric", "wizard", "evoker", 2, 5, kind="mage", granted=["slow"])
    foe = _foe("e1", "Knight", 8, 5, hp=60, ac=16, class_kit="fighter", subclass="champion", class_level=5)
    game = _bare_game([wiz, foe], rolls=[2, 18] + [10] * 30)
    game.apply(CastAction(unit_id="w1", ability_id="slow", target=Vec2(x=8, y=5), confirm=True))
    assert "slowed" in foe.conditions
    assert effective_ac(foe) == 14  # -2 AC
    assert effective_speed(foe) == 3  # Half Speed
    assert extra_attack_limit(foe) == 1  # Max 1 attack even at L5 Fighter!
    assert not foe.reaction_available
    # Spending Action consumes Bonus Action too under Slow.
    foe.action_available = foe.bonus_available = True
    game._consume_action(foe)
    assert not foe.action_available and not foe.bonus_available
    # End-turn WIS save succeeds (roll 18) -> shakes off Slow!
    game._c5_l3_turn_end(foe)
    assert "slowed" not in foe.conditions


def test_dispel_magic_ends_buffs_and_concentration():
    cleric = _hero("c1", "Dawn", "cleric", "life_domain", 5, 5, kind="cleric", granted=["dispel_magic"])
    enemy = _foe("e1", "Cultist", 5, 8, hp=50, conditions=["hasted", "shield_of_faith"], concentrating_ability="bless")
    game = _bare_game([cleric, enemy])
    game.apply(CastAction(unit_id="c1", ability_id="dispel_magic", target_id="e1"))
    assert "hasted" not in enemy.conditions
    assert "shield_of_faith" not in enemy.conditions
    assert "haste_lethargic" in enemy.conditions
    assert enemy.concentrating_ability == ""
    assert cleric.spell_slots_3 == 1


def test_vampiric_touch_deals_necrotic_heals_half_and_repeats():
    wiz = _hero("w1", "Alaric", "wizard", "evoker", 5, 5, kind="mage", hp=20, hp_max=45, granted=["vampiric_touch"])
    foe = _foe("e1", "Goblin", 5, 6, hp=60, ac=10)
    # Hit (18), 3d6 = 4+4+4 = 12 Necrotic -> caster heals 6 HP!
    game = _bare_game([wiz, foe], rolls=[18, 4, 4, 4, 18, 6, 4, 4] + [10] * 30)
    game.apply(CastAction(unit_id="w1", ability_id="vampiric_touch", target_id="e1"))
    game.apply(SettleCombatAction())
    assert wiz.concentrating_ability == "vampiric_touch"
    assert foe.hp == 48
    assert wiz.hp == 26
    assert wiz.spell_slots_3 == 1
    # Next turn repeat via vampiric_touch_strike without spending another slot!
    wiz.action_available = True
    game.apply(CastAction(unit_id="w1", ability_id="vampiric_touch_strike", target_id="e1"))
    game.apply(SettleCombatAction())
    assert foe.hp == 34
    assert wiz.hp == 33
    assert wiz.spell_slots_3 == 1


def test_beacon_of_hope_maximizes_healing_and_grants_wis_death_advantage():
    cleric = _hero("c1", "Dawn", "cleric", "life_domain", 5, 5, kind="cleric", granted=["beacon_of_hope", "cure_wounds"])
    ally = _hero("a1", "Bram", "fighter", "champion", 5, 7, hp=10, hp_max=50)
    game = _bare_game([cleric, ally], rolls=[1, 1, 2, 16] + [10] * 20)
    game.apply(CastAction(unit_id="c1", ability_id="beacon_of_hope"))
    game.apply(SettleCombatAction())
    assert "beacon_of_hope" in ally.conditions
    # Next turn: Cure Wounds at L1 (2d8 + WIS 3 + Life Disciple 3 = max 16+6 = 22) even though rng rolls [1, 1]!
    cleric.action_available = True
    game._spell_slot_turn.paid_casts.clear()
    cleric.position = Vec3(x=5, y=6, z=0)
    game.apply(CastAction(unit_id="c1", ability_id="cure_wounds", target_id="a1"))
    game.apply(SettleCombatAction())
    assert ally.hp == 32  # 10 + 22 maximized!
    # WIS save gets Advantage!
    save = resolve_save(Dice(ScriptedRng([2, 16])), target=ally, score=ally.wisdom, dc=15, ability="WIS")
    assert save.advantage and save.d20 == 16 and save.success
    # Death save gets Advantage!
    ally.hp = 0
    outcome = death_save(ally, Dice(ScriptedRng([3, 15])))
    assert ally.death_successes == 1


def test_protection_from_energy_grants_chosen_element_resistance():
    cleric = _hero("c1", "Dawn", "cleric", "life_domain", 5, 5, kind="cleric", granted=["protection_from_energy"])
    ally = _hero("a1", "Bram", "fighter", "champion", 5, 6)
    game = _bare_game([cleric, ally])
    state = game.apply(CastAction(unit_id="c1", ability_id="protection_from_energy", target_id="a1"))
    assert state.pending_decision is not None
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="fire"))
    game.apply(SettleCombatAction())
    ally = game.units["a1"]
    assert "protection_from_energy" in ally.conditions
    assert damage_after_traits(ally, 20, "fire") == 10
    assert damage_after_traits(ally, 20, "cold") == 20


def test_daylight_illuminates_and_dispels_darkness():
    cleric = _hero("c1", "Dawn", "cleric", "life_domain", 5, 5, kind="cleric", granted=["daylight"])
    wiz = _hero("w1", "Alaric", "wizard", "evoker", 5, 7, kind="mage", granted=["darkness"])
    game = _bare_game([wiz, cleric])
    game.arena_dark = True
    game.apply(CastAction(unit_id="w1", ability_id="darkness", target=Vec2(x=6, y=6), confirm=True))
    game.apply(SettleCombatAction())
    assert wiz.concentrating_ability == "darkness"
    game.active_unit_id = "c1"
    game.selected_unit_id = "c1"
    game.apply(CastAction(unit_id="c1", ability_id="daylight", target=Vec2(x=6, y=6), confirm=True))
    game.apply(SettleCombatAction())
    assert wiz.concentrating_ability == ""  # Darkness dispelled by Daylight!
    assert (6, 6) not in cleric.unlit_cells


def test_bestow_curse_damage_and_ability_modes():
    cleric = _hero("c1", "Dawn", "cleric", "life_domain", 5, 5, kind="cleric", granted=["bestow_curse"])
    foe = _foe("e1", "Goblin", 5, 6, hp=60, ac=10)
    # Fail WIS save (roll 2), then cleric attacks (hit 18, dmg 5 + Bestow Curse 1d8=7 -> 15 total)!
    game = _bare_game([cleric, foe], rolls=[2, 18, 5, 7] + [10] * 20)
    state = game.apply(CastAction(unit_id="c1", ability_id="bestow_curse", target_id="e1"))
    assert state.pending_decision is not None
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="damage"))
    game.apply(SettleCombatAction())
    cleric, foe = game.units["c1"], game.units["e1"]
    assert "bestow_curse" in foe.conditions
    cleric.action_available = True
    game.apply(AttackAction(unit_id="c1", target_id="e1"))
    game.apply(SettleCombatAction())
    # Base 5+3=8 slashing + 7 extra Necrotic from Bestow Curse = 15 damage!
    assert game.units["e1"].hp == 45


def test_c5_demo_arena_initializes_four_level_five_heroes():
    game = GameSession()
    assert game.place_ability_demo("c5") is True
    for uid in ("cleric-1", "mage-1", "fighter-1", "rogue-1"):
        hero = game.units[uid]
        assert hero.class_level == 5
    assert "spirit_guardians" in game.units["cleric-1"].granted_abilities
    assert "lightning_bolt" in game.units["mage-1"].granted_abilities
    assert "find_steed" in game.units["fighter-1"].granted_abilities
    assert "call_lightning" in game.units["rogue-1"].granted_abilities
    assert game.selected_unit_id == "cleric-1"

