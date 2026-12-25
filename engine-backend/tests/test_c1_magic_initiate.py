"""Feats → Origin Feats → Magic Initiate, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from __future__ import annotations

import random

import pytest

from adventure.district_healing import heal as district_heal, reason as district_heal_reason
from adventure.district_state import Party, State
from adventure.resources import advance_level, recover, recover_short_rest
from adventure.world import WorldSession
from game import GameSession
from models import (
    AttackAction,
    CastAction,
    CharacterDraft,
    CharacterRecord,
    DecideAction,
    LevelUpAction,
    MagicInitiateGrant,
    SelectAction,
    SettleCombatAction,
    SpellChoicesAction,
    Unit,
    Vec3,
    WorldSnapshot,
)
from parties import begin_adventure, capture, new_party
from srd.abilities import ABILITIES, enablement, get_ability, slot_detail, unit_spell_attack_bonus, unit_spell_save_dc
from srd.character import character_options, finalize_character, unit_from_character
from srd.dice import ScriptedRng
from srd.magic_initiate import free_use_key, grants_of, set_grants


def _fighter_with_mi(
    *,
    background_id: str = "sage",
    spell_list: str = "wizard",
    ability: str = "charisma",
    cantrips: list[str] | None = None,
    level_1_spell: str = "magic_missile",
    scores: dict[str, int] | None = None,
) -> CharacterRecord:
    grant = MagicInitiateGrant(
        spell_list=spell_list,  # type: ignore[arg-type]
        ability=ability,  # type: ignore[arg-type]
        cantrips=cantrips or ["fire_bolt", "ray_of_frost"],
        level_1_spell=level_1_spell,
    )
    return finalize_character(
        CharacterDraft(
            name="Initiate",
            species_id="human",
            background_id=background_id,
            class_id="fighter",
            score_method="standard" if scores else "class_array",
            scores=scores,
            magic_initiate=grant,
        )
    )


def test_options_and_character_creation_with_magic_initiate():
    options = character_options()
    backgrounds = {bg.id: bg for bg in options.backgrounds}
    assert backgrounds["acolyte"].feat_wired is True
    assert backgrounds["sage"].feat_wired is True
    assert set(options.magic_initiate_options) == {"cleric", "druid", "wizard"}
    assert "fire_bolt" in {c.id for c in options.magic_initiate_options["wizard"].cantrips}
    assert "cure_wounds" in {s.id for s in options.magic_initiate_options["cleric"].level_1_spells}

    record = _fighter_with_mi()
    assert len(record.magic_initiate) == 1
    assert record.magic_initiate[0].ability == "charisma"
    assert "fire_bolt" in record.granted_abilities
    assert "ray_of_frost" in record.granted_abilities
    assert "magic_missile" in record.granted_abilities

    reloaded = CharacterRecord.model_validate_json(record.model_dump_json())
    assert reloaded.magic_initiate == record.magic_initiate

    unit = unit_from_character(reloaded, (5, 5), "N")
    assert len(grants_of(unit)) == 1
    assert unit.feature_uses[free_use_key("wizard")] == 1
    assert {"fire_bolt", "ray_of_frost", "magic_missile"} <= set(unit.granted_abilities)

    # Non-MI characters omit the magic_initiate key cleanly to protect historical digests.
    soldier = finalize_character(
        CharacterDraft(name="Plain", species_id="human", background_id="soldier", class_id="fighter")
    )
    assert "magic_initiate" not in soldier.model_dump(mode="json")
    soldier_unit = unit_from_character(soldier, (5, 5), "N")
    assert "magic_initiate" not in soldier_unit.spell_modifiers


def test_magic_initiate_forbids_overlap_with_class_spells_and_wrong_background():
    with pytest.raises(ValueError, match="does not grant Magic Initiate"):
        finalize_character(
            CharacterDraft(
                name="Bad",
                species_id="human",
                background_id="soldier",
                class_id="fighter",
                magic_initiate=MagicInitiateGrant(
                    spell_list="wizard",
                    ability="intelligence",
                    cantrips=["fire_bolt", "ray_of_frost"],
                    level_1_spell="magic_missile",
                ),
            )
        )

    # User decision (25 Nov 2026): forbid choosing MI spells already known/prepared by class.
    with pytest.raises(ValueError, match="duplicate"):
        finalize_character(
            CharacterDraft(
                name="Overlap",
                species_id="human",
                background_id="sage",
                class_id="wizard",
                cantrips=["fire_bolt", "shocking_grasp", "acid_splash"],
                spellbook=["magic_missile", "mage_armor", "shield", "sleep", "thunderwave", "burning_hands"],
                prepared=["magic_missile", "mage_armor", "shield", "sleep"],
                magic_initiate=MagicInitiateGrant(
                    spell_list="wizard",
                    ability="intelligence",
                    cantrips=["fire_bolt", "ray_of_frost"],
                    level_1_spell="chromatic_orb",
                ),
            )
        )

    # Class spell rest/level-up choice also rejects duplicating owned MI spells.
    wizard = finalize_character(
        CharacterDraft(
            name="CleanWiz",
            species_id="human",
            background_id="sage",
            class_id="wizard",
            cantrips=["fire_bolt", "shocking_grasp", "acid_splash"],
            spellbook=["magic_missile", "mage_armor", "shield", "sleep", "thunderwave", "burning_hands"],
            prepared=["magic_missile", "mage_armor", "shield", "sleep"],
            magic_initiate=MagicInitiateGrant(
                spell_list="wizard",
                ability="intelligence",
                cantrips=["ray_of_frost", "chill_touch"],
                level_1_spell="chromatic_orb",
            ),
        )
    )
    world = WorldSession(party=[wizard])
    unit = world._resource_units()[wizard.id]
    unit.spell_rest_pending = True
    view = world.to_state().spell_choices[0]
    assert "ray_of_frost" not in {o.id for o in view.options}
    assert "chromatic_orb" not in {o.id for o in view.options}
    bad_sel = unit.spell_selection.model_copy(deep=True)
    bad_sel.cantrips[0] = "ray_of_frost"
    with pytest.raises(ValueError, match="duplicate"):
        world.apply(SpellChoicesAction(unit_id=unit.id, revision=view.revision, selection=bad_sel))


def test_per_spell_casting_ability_and_innate_sorcery_scope():
    # Fighter (no class spellcasting_ability) with CHA 16 via Magic Initiate (Wizard).
    record = _fighter_with_mi(
        ability="charisma",
        cantrips=["fire_bolt", "acid_splash"],
        level_1_spell="burning_hands",
        scores={"strength": 15, "dexterity": 12, "constitution": 14, "intelligence": 8, "wisdom": 10, "charisma": 13},
    )
    unit = unit_from_character(record, (5, 5), "N")
    unit.charisma, unit.intelligence, unit.wisdom = 16, 8, 10
    assert unit.spellcasting_ability == ""
    assert unit_spell_attack_bonus(unit, "fire_bolt") == 5  # +3 CHA + 2 PB
    assert unit_spell_save_dc(unit, "burning_hands") == 13  # 8 + 3 CHA + 2 PB

    # Cleric (WIS 16, INT 14) with Magic Initiate (Wizard, INT): each spell uses its own ability.
    cleric_rec = finalize_character(
        CharacterDraft(
            name="ArcaneCleric",
            species_id="human",
            background_id="sage",
            class_id="cleric",
            magic_initiate=MagicInitiateGrant(
                spell_list="wizard",
                ability="intelligence",
                cantrips=["fire_bolt", "ray_of_frost"],
                level_1_spell="burning_hands",
            ),
        )
    )
    cleric = unit_from_character(cleric_rec, (5, 5), "N")
    cleric.wisdom, cleric.intelligence = 18, 14
    assert unit_spell_save_dc(cleric, "sacred_flame") == 14  # WIS +4 + 2 PB + 8
    assert unit_spell_attack_bonus(cleric, "fire_bolt") == 4  # INT +2 + 2 PB
    assert unit_spell_save_dc(cleric, "burning_hands") == 12  # INT +2 + 2 PB + 8

    # Sorcerer Innate Sorcery (+1 DC) applies to Sorcerer spells, NOT Magic Initiate (Cleric) spells.
    sorc_rec = finalize_character(
        CharacterDraft(
            name="Sorc",
            species_id="human",
            background_id="acolyte",
            class_id="sorcerer",
            magic_initiate=MagicInitiateGrant(
                spell_list="cleric",
                ability="wisdom",
                cantrips=["sacred_flame", "spare_the_dying"],
                level_1_spell="bless",
            ),
        )
    )
    sorc = unit_from_character(sorc_rec, (5, 5), "N")
    sorc.charisma, sorc.wisdom = 16, 14
    sorc.conditions.append("innate_sorcery")
    assert unit_spell_save_dc(sorc, "burning_hands") == 14  # 8 + 3 + 2 + 1 Innate
    assert unit_spell_save_dc(sorc, "sacred_flame") == 12  # 8 + 2 WIS + 2 PB (no Innate)


def test_fighter_free_cast_once_per_long_rest_not_short_rest():
    record = _fighter_with_mi(level_1_spell="magic_missile")
    unit = unit_from_character(record, (5, 5), "N")
    enemy = Unit(
        id="goblin",
        name="Goblin",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=5, y=3, z=0),
        hp=40,
        hp_max=40,
        armor_class=12,
    )
    game = GameSession(rng=ScriptedRng([3, 3, 3]))
    game.units = {unit.id: unit, enemy.id: enemy}
    game.apply(SelectAction(unit_id=unit.id))

    mm = get_ability("magic_missile")
    assert "1 free (Long Rest)" in (slot_detail(unit, mm) or "")
    ok, reason, _ = enablement(unit, mm, game.units.values())
    assert ok and reason is None

    game.apply(CastAction(unit_id=unit.id, ability_id="magic_missile", target_id=enemy.id))
    game.apply(SettleCombatAction())
    assert enemy.hp < 40
    assert unit.feature_uses[free_use_key("wizard")] == 0

    # Refresh Action on next turn: free cast is gone, Fighter has no spell slots.
    unit.action_available = True
    unit.leveled_spell_this_turn = False
    ok2, reason2, _ = enablement(unit, mm, game.units.values())
    assert not ok2 and "Long Rest" in (reason2 or "")

    # Short Rest does NOT restore Magic Initiate free cast; Long Rest DOES.
    recover_short_rest(unit)
    assert unit.feature_uses[free_use_key("wizard")] == 0
    recover(unit, unit_from_character(record, (5, 5), "N"))
    assert unit.feature_uses[free_use_key("wizard")] == 1


def test_free_cast_first_at_l1_upcast_preserves_free_and_disciple_of_life_requires_slot():
    # Life Cleric L3 with Magic Initiate (Druid, WIS): Healing Word via MI.
    record = finalize_character(
        CharacterDraft(
            name="Healer",
            species_id="human",
            background_id="soldier",
            class_id="cleric",
            cantrips=["sacred_flame", "guidance", "spare_the_dying"],
            prepared=["bless", "guiding_bolt", "shield_of_faith", "command"],
        )
    )
    unit = unit_from_character(record, (5, 5), "N")
    advance_level(unit, 3)
    grant = MagicInitiateGrant(
        spell_list="druid",
        ability="wisdom",
        cantrips=["produce_flame", "starry_wisp"],
        level_1_spell="healing_word",
    )
    set_grants(unit, [grant])
    unit.feature_uses[free_use_key("druid")] = 1
    from srd.magic_initiate import sync_unit_grants
    sync_unit_grants(unit)
    assert "hurl_flame" in unit.granted_abilities

    unit.wisdom = 14  # +2
    unit.hp, unit.hp_max = 1, 100
    ally = Unit(id="ally", name="Ally", kind="fighter", controller="player", position=Vec3(x=5, y=4, z=0), hp=1, hp_max=100)
    game = GameSession(rng=ScriptedRng([2, 2, 2, 2, 2, 2, 2, 2]))
    game.units = {unit.id: unit, ally.id: ally}
    game.apply(SelectAction(unit_id=unit.id))

    # 1) Explicit L2 upcast spends L2 slot and PRESERVES the L1 free cast (D2), AND triggers Disciple of Life (+4)!
    l2_before = unit.spell_slots_2
    game.apply(CastAction(unit_id=unit.id, ability_id="healing_word", target_id=ally.id, slot_level=2))
    game.apply(SettleCombatAction())
    assert unit.spell_slots_2 == l2_before - 1
    assert unit.feature_uses[free_use_key("druid")] == 1
    assert ally.hp == 1 + (2 + 2 + 2 + 2) + 2 + 4  # 4d4(8) + 2 WIS + 4 Disciple of Life (L2 slot)

    # 2) Next turn, L1 cast uses FREE cast first, does NOT spend L1 slot, and does NOT add Disciple of Life!
    unit.bonus_available = True
    unit.action_available = True
    unit.leveled_spell_this_turn = False
    game._spell_slot_turn.reset()
    l1_before = unit.spell_slots_1
    ally.hp = 1
    game.apply(CastAction(unit_id=unit.id, ability_id="healing_word", target_id=ally.id))
    game.apply(SettleCombatAction())
    assert unit.spell_slots_1 == l1_before
    assert unit.feature_uses[free_use_key("druid")] == 0
    assert ally.hp == 1 + (2 + 2) + 2  # 2d4(4) + 2 WIS + 0 Disciple (cast without spell slot)

    # 3) Next turn, free cast is spent → spends L1 slot AND adds Disciple of Life (+3)!
    unit.bonus_available = True
    unit.leveled_spell_this_turn = False
    game._spell_slot_turn.reset()
    ally.hp = 1
    game.apply(CastAction(unit_id=unit.id, ability_id="healing_word", target_id=ally.id))
    game.apply(SettleCombatAction())
    assert unit.spell_slots_1 == l1_before - 1
    assert ally.hp == 1 + (2 + 2) + 2 + 3  # 2d4(4) + 2 WIS + 3 Disciple (L1 slot)


def test_magic_initiate_shield_reaction_for_zero_slot_fighter():
    record = _fighter_with_mi(level_1_spell="shield")
    fighter = unit_from_character(record, (5, 5), "N")
    fighter.armor_class = 15
    enemy = Unit(
        id="gob",
        name="Goblin",
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=5, y=4, z=0),
        hp=20,
        hp_max=20,
        attack_name="Spear",
        attack_kind="melee",
        attack_bonus=4,
        damage_dice=1,
        damage_die=6,
        damage_modifier=2,
        damage_type="piercing",
    )
    # Roll 13 + 4 = 17 (hits AC 15, misses AC 20 with Shield).
    game = GameSession(rng=ScriptedRng([13, 5]))
    game.units = {fighter.id: fighter, enemy.id: enemy}
    game.active_side = "enemy"
    beat = game._resolve_held_weapon(enemy.id, fighter.id)
    assert beat is None
    assert game.pending_decision is not None
    assert [opt.id for opt in game.pending_decision.options] == ["use_free", "skip"]

    before_hp = fighter.hp
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="use_free"))
    assert fighter.hp == before_hp
    assert "shield" in fighter.conditions
    assert fighter.feature_uses[free_use_key("wizard")] == 0
    assert not fighter.reaction_available


def test_magic_initiate_exploration_healing_uses_free_cast_and_mi_ability():
    record = _fighter_with_mi(
        background_id="acolyte",
        spell_list="cleric",
        ability="wisdom",
        cantrips=["sacred_flame", "guidance"],
        level_1_spell="cure_wounds",
    )
    unit = unit_from_character(record, (0, 0), "N")
    unit.wisdom = 16  # +3
    unit.hp = 1
    state = State(
        instance_id="inst",
        package_id="pkg",
        location="loc",
        quests={},
        flags={},
        encounters={},
        actor_outcomes={},
        party=Party(records={record.id: record}, units={record.id: unit}),
    )
    assert district_heal_reason(state, "bright", record.id, "cure_wounds", record.id) is None
    outcome = district_heal(state, "bright", record.id, "cure_wounds", record.id, random.Random(7))
    assert outcome.healed > 0
    assert unit.feature_uses[free_use_key("cleric")] == 0
    unit.hp = 1
    assert "Long Rest" in (district_heal_reason(state, "bright", record.id, "cure_wounds", record.id) or "")


def test_level_four_repeatable_spell_change_and_legacy_backfill_persistence():
    # 1) Sage Fighter advances L1→L2 (optional Spell Change) → L3 → L4 (repeatable on Druid, Wizard forbidden).
    record = _fighter_with_mi(
        background_id="sage",
        spell_list="wizard",
        ability="intelligence",
        cantrips=["fire_bolt", "ray_of_frost"],
        level_1_spell="magic_missile",
    )
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    # Spend the free cast and one Second Wind before leveling — must NOT be refunded.
    unit.feature_uses[free_use_key("wizard")] = 0
    unit.feature_uses["second_wind"] = 1
    world.hero_xp = {unit.id: 300}  # L2

    v2 = world.to_state().advancement[0]
    swap_group = next(g for g in v2.choices if g.id == "magic_initiate_swap_wizard")
    assert swap_group.optional and swap_group.recommended == []
    swap_opt = next(opt for opt in swap_group.options if opt.startswith("ray_of_frost -> "))
    world.apply(
        LevelUpAction(
            unit_id=unit.id,
            target_level=2,
            revision=v2.revision,
            choices={"magic_initiate_swap_wizard": [swap_opt]},
        )
    )
    u2 = world._resource_units()[record.id]
    assert u2.class_level == 2
    assert u2.feature_uses[free_use_key("wizard")] == 0  # Not refunded on swap/level-up!
    assert u2.feature_uses["second_wind"] == 1
    assert "ray_of_frost" not in grants_of(u2)[0].cantrips

    world.hero_xp[unit.id] = 900  # L3
    v3 = world.to_state().advancement[0]
    world.apply(LevelUpAction(unit_id=unit.id, target_level=3, revision=v3.revision, choices={}))

    world.hero_xp[unit.id] = 2700  # L4
    v4 = world.to_state().advancement[0]
    feat_group = next(g for g in v4.choices if g.id == "ability_score_improvement")
    assert "Magic Initiate (Wizard)" not in feat_group.options  # Repeatable requires different list!
    assert "Magic Initiate (Druid)" in feat_group.options
    assert "Magic Initiate (Cleric)" in feat_group.options

    world.apply(
        LevelUpAction(
            unit_id=unit.id,
            target_level=4,
            revision=v4.revision,
            choices={
                "ability_score_improvement": ["Magic Initiate (Druid)"],
                "magic_initiate_druid_ability": ["wisdom"],
                "magic_initiate_druid_cantrips": ["produce_flame", "starry_wisp"],
                "magic_initiate_druid_spell": ["entangle"],
            },
        )
    )
    u4 = world._resource_units()[record.id]
    assert u4.level_four_feat == "magic_initiate_druid"
    assert {g.spell_list for g in grants_of(u4)} == {"wizard", "druid"}
    assert u4.feature_uses[free_use_key("wizard")] == 0  # Still spent!
    assert u4.feature_uses[free_use_key("druid")] == 1  # New L4 grant starts ready!
    assert {"entangle", "produce_flame", "hurl_flame", "starry_wisp"} <= set(u4.granted_abilities)

    # Survives WorldSnapshot + SavedParty round-trip!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    ru = restored._resource_units()[record.id]
    assert {g.spell_list for g in grants_of(ru)} == {"wizard", "druid"}
    assert ru.feature_uses[free_use_key("druid")] == 1
    assert ru.feature_uses[free_use_key("wizard")] == 0

    party = new_party("MI Party", [world.party_slots[0].record])
    captured = capture(world, party, "save-1")
    assert {g.spell_list for g in captured.members[0].magic_initiate} == {"wizard", "druid"}
    next_world = begin_adventure(captured, "hollowbeck")
    nu = next_world._resource_units()[record.id]
    assert {g.spell_list for g in grants_of(nu)} == {"wizard", "druid"}

    # 2) Legacy saved Sage character (magic_initiate=[]) gets nonblocking pending review.
    legacy = finalize_character(
        CharacterDraft(name="LegacySage", species_id="human", background_id="sage", class_id="fighter")
    )
    legacy.magic_initiate = []
    legacy_world = WorldSession(party=[legacy])
    lu = legacy_world._resource_units()[legacy.id]
    lu.hp -= 3
    lu.feature_uses["second_wind"] = 0
    legacy_world.party_hp[lu.id] = (lu.hp, lu.hp_max)
    lv = legacy_world.to_state().advancement[0]
    assert lv.ready and lv.target_level == 1
    ids = {g.id for g in lv.choices}
    assert {"magic_initiate_origin_ability", "magic_initiate_origin_cantrips", "magic_initiate_origin_spell"} <= ids

    # Must submit all 3 origin MI fields together atomically.
    with pytest.raises(ValueError, match="together"):
        legacy_world.apply(
            LevelUpAction(
                unit_id=lu.id,
                target_level=1,
                revision=lv.revision,
                choices={"magic_initiate_origin_ability": ["intelligence"]},
            )
        )

    legacy_world.apply(
        LevelUpAction(
            unit_id=lu.id,
            target_level=1,
            revision=lv.revision,
            choices={
                "magic_initiate_origin_ability": ["intelligence"],
                "magic_initiate_origin_cantrips": ["fire_bolt", "ray_of_frost"],
                "magic_initiate_origin_spell": ["shield"],
            },
        )
    )
    lu_after = legacy_world._resource_units()[legacy.id]
    assert lu_after.hp == lu.hp and lu_after.feature_uses["second_wind"] == 0
    assert grants_of(lu_after)[0].level_1_spell == "shield"
    assert lu_after.feature_uses[free_use_key("wizard")] == 1


def test_default_ability_prefers_highest_mental_score_and_class_selection_precedence():
    from srd.metamagic import sorcerer_spell

    # Default Sage Sorcerer chooses its highest mental ability (Charisma), not Intelligence.
    sorc_rec = finalize_character(
        CharacterDraft(
            name="Draconic Sorcerer",
            species_id="human",
            background_id="sage",
            class_id="sorcerer",
        )
    )
    assert sorc_rec.magic_initiate[0].ability == "charisma"

    # Even if an explicit INT Magic Initiate grant exists alongside a direct fixture
    # override of class spell_selection, class spells keep class spellcasting ability.
    unit = unit_from_character(sorc_rec, (5, 5), "N")
    set_grants(
        unit,
        [
            MagicInitiateGrant(
                spell_list="wizard",
                ability="intelligence",
                cantrips=["fire_bolt", "chill_touch"],
                level_1_spell="magic_missile",
            )
        ],
    )
    unit.spell_selection.cantrips = ["fire_bolt", "ray_of_frost", "sorcerous_burst", "shocking_grasp"]
    assert unit_spell_attack_bonus(unit, "fire_bolt") == unit.proficiency_bonus + (unit.charisma - 10) // 2
    assert sorcerer_spell(unit, "fire_bolt") is True
    assert unit_spell_attack_bonus(unit, "chill_touch") == unit.proficiency_bonus + (unit.intelligence - 10) // 2
    assert sorcerer_spell(unit, "chill_touch") is False
