"""Remaining L1 class kits. Cite rules/SRD_CC_v5.2.pdf."""

from __future__ import annotations

import pytest

from combat import apply_kind_stats, effective_ac
from game import GameSession, _hero
from models import (
    ArmAction,
    AttackAction,
    CastAction,
    DeselectAction,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec3,
)
from srd.abilities import (
    MAGE_ARMOR_ARMORED_REASON,
    NO_FLAME_REASON,
    NO_USES_REASON,
    NO_WEAPON_HIT_REASON,
    SELF_FULL_HP_REASON,
)
from srd.dice import ScriptedRng
from srd.sneak import has_sneak_attack


def _bare(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10] * 80))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.clear_combat_log()
    return session


def _goblin(unit_id: str, x: int, y: int) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name="Goblin spear",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def _kit(
    unit_id: str,
    name: str,
    kind: str,
    kit: str,
    start: tuple[int, int],
) -> Unit:
    return _hero(unit_id, name, kind, start, "N", class_kit=kit)


def test_wizard_bar_keeps_disabled_area_and_utility() -> None:
    session = _bare()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    session.units = {mage.id: mage}
    state = session.apply(SelectAction(unit_id="mage-1"))
    by_id = {item.id: item for item in state.combat_actions if item.group == "spell"}
    assert by_id["light"].enabled is False
    assert by_id["light"].reason == "No objects to light in this fight."
    assert by_id["mage_hand"].enabled is False
    assert by_id["sleep"].enabled is True
    assert by_id["thunderwave"].enabled is True
    assert 'arcane_recovery' not in by_id  # Offered after a Short Rest, not as a combat cast.
    assert by_id["mage_armor"].enabled is True
    assert by_id["magic_missile"].enabled is True
    session.apply(ArmAction(unit_id="mage-1", action_id="sleep"))
    assert mage.spell_slots_1 == 2
    assert mage.action_available is True


def test_mage_armor_sets_thirteen_plus_dex_and_spends_slot() -> None:
    """Spell Descriptions → Mage Armor, rules/SRD_CC_v5.2.pdf."""
    session = _bare()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    session.units = {mage.id: mage}
    assert mage.armor_class == 11
    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(
        CastAction(unit_id="mage-1", ability_id="mage_armor", target_id="mage-1")
    )
    assert mage.spell_slots_1 == 1
    assert mage.action_available is False
    assert "mage_armor" in mage.conditions
    assert mage.timed_conditions["mage_armor"] == 4800
    assert effective_ac(mage) == 14
    view = next(unit for unit in state.units if unit.id == "mage-1")
    assert any(item.id == "mage_armor" for item in view.effects)


def test_mage_armor_refuses_armored_cleric_before_spend() -> None:
    session = _bare()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    session.units = {mage.id: mage, cleric.id: cleric}
    session.apply(SelectAction(unit_id="mage-1"))
    with pytest.raises(ValueError, match=MAGE_ARMOR_ARMORED_REASON):
        session.apply(
            CastAction(
                unit_id="mage-1",
                ability_id="mage_armor",
                target_id="cleric-1",
            )
        )
    assert mage.spell_slots_1 == 2


def test_magic_missile_auto_hits_three_darts() -> None:
    """Spell Descriptions → Magic Missile, rules/SRD_CC_v5.2.pdf."""
    session = _bare([1, 1, 1])
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    goblin = _goblin("spear-1", 7, 8)
    session.units = {mage.id: mage, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    state = session.apply(
        CastAction(unit_id="mage-1", ability_id="magic_missile", target_id="spear-1")
    )
    assert goblin.hp == goblin.hp_max - 6
    assert mage.spell_slots_1 == 1
    playback = state.playback
    assert playback is not None and playback.kind == "combat"
    assert playback.damage == 6
    assert playback.projectile is not None


def test_second_wind_heals_and_spends_bonus() -> None:
    """Classes → Fighter → Level 1: Second Wind, rules/SRD_CC_v5.2.pdf."""
    session = _bare([7])
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    fighter.hp = 4
    session.units = {fighter.id: fighter}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    wind = next(item for item in state.combat_actions if item.id == "second_wind")
    assert wind.enabled is True
    assert wind.detail is not None and "2 uses left" in wind.detail
    session.apply(CastAction(unit_id="fighter-1", ability_id="second_wind"))
    assert fighter.hp == 12
    assert fighter.bonus_available is False
    assert fighter.action_available is True
    assert fighter.feature_uses["second_wind"] == 1


def test_second_wind_full_hp_and_cancel_do_not_spend() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {fighter.id: fighter}
    session.apply(SelectAction(unit_id="fighter-1"))
    with pytest.raises(ValueError, match=SELF_FULL_HP_REASON):
        session.apply(ArmAction(unit_id="fighter-1", action_id="second_wind"))
    fighter.hp = 6
    session.apply(ArmAction(unit_id="fighter-1", action_id="second_wind"))
    session.apply(DeselectAction())
    assert fighter.feature_uses["second_wind"] == 2
    assert fighter.bonus_available is True


def test_rogue_bar_has_no_cunning_action_or_sneak_button() -> None:
    session = _bare()
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    session.units = {rogue.id: rogue}
    state = session.apply(SelectAction(unit_id="rogue-1"))
    ids = [item.id for item in state.combat_actions]
    assert "dagger" in ids
    assert "cunning_action" not in ids
    assert "sneak_attack" not in ids
    assert "expertise" not in ids
    assert has_sneak_attack(rogue) is True


def test_ranger_demo_does_not_inherit_sneak() -> None:
    ranger = _kit("ranger-1", "Ranger", "elf_rogue", "ranger", (4, 12))
    assert ranger.class_kit == "ranger"
    assert ranger.attack_name == "Longbow"
    assert ranger.spell_slots_1 == 2
    assert ranger.feature_uses["hunters_mark_free"] == 2
    assert has_sneak_attack(ranger) is False


def test_hunters_mark_free_cast_then_weapon_extra() -> None:
    """Classes → Ranger → Level 1: Favored Enemy, rules/SRD_CC_v5.2.pdf."""
    session = _bare([15, 4, 3])
    ranger = _kit("ranger-1", "Ranger", "elf_rogue", "ranger", (5, 12))
    goblin = _goblin("spear-1", 5, 8)
    session.units = {ranger.id: ranger, goblin.id: goblin}
    session.apply(SelectAction(unit_id="ranger-1"))
    session.apply(
        CastAction(
            unit_id="ranger-1",
            ability_id="hunters_mark",
            target_id="spear-1",
        )
    )
    session.apply(SettleCombatAction())
    assert ranger.feature_uses["hunters_mark_free"] == 1
    assert ranger.spell_slots_1 == 2
    assert ranger.concentrating_ability == "hunters_mark"
    start_hp = goblin.hp
    session.apply(
        AttackAction(unit_id="ranger-1", target_id="spear-1", attack_id="longbow")
    )
    # d20 15 +5 = 20 hit, 1d8=4 +3 = 7, mark 1d6=3 → 10.
    assert goblin.hp == start_hp - 10


def test_ensnaring_strike_requires_weapon_hit() -> None:
    session = _bare()
    ranger = _kit("ranger-1", "Ranger", "elf_rogue", "ranger", (5, 12))
    session.units = {ranger.id: ranger}
    state = session.apply(SelectAction(unit_id="ranger-1"))
    ensnare = next(item for item in state.combat_actions if item.id == "ensnaring_strike")
    assert ensnare.enabled is False
    assert ensnare.reason == "Hit a creature with a weapon this turn first."


def test_lay_on_hands_spends_pool_not_slot() -> None:
    """Classes → Paladin → Level 1: Lay On Hands, rules/SRD_CC_v5.2.pdf."""
    session = _bare()
    paladin = _kit("paladin-1", "Paladin", "fighter", "paladin", (5, 12))
    paladin.hp = 4
    session.units = {paladin.id: paladin}
    assert paladin.armor_class == 18
    assert paladin.spell_slots_1 == 2
    assert paladin.feature_uses["lay_on_hands"] == 5
    session.apply(SelectAction(unit_id="paladin-1"))
    session.apply(
        CastAction(
            unit_id="paladin-1",
            ability_id="lay_on_hands",
            target_id="paladin-1",
        )
    )
    from models import DecideAction
    assert paladin.hp == 4 and session.pending_decision is not None
    session.apply(DecideAction(decision_id=session.pending_decision.id, option_id='use', allocations={paladin.id: 5}))
    assert paladin.hp == 9
    assert paladin.feature_uses["lay_on_hands"] == 0
    assert paladin.spell_slots_1 == 2
    assert paladin.bonus_available is False


def test_searing_smite_needs_weapon_hit_this_turn() -> None:
    """Spell Descriptions → Searing Smite, rules/SRD_CC_v5.2.pdf."""
    session = _bare([15, 1, 2])
    paladin = _kit("paladin-1", "Paladin", "fighter", "paladin", (5, 12))
    goblin = _goblin("spear-1", 5, 11)
    session.units = {paladin.id: paladin, goblin.id: goblin}
    session.apply(SelectAction(unit_id="paladin-1"))
    with pytest.raises(ValueError, match=NO_WEAPON_HIT_REASON):
        session.apply(ArmAction(unit_id="paladin-1", action_id="searing_smite"))
    session.apply(
        AttackAction(unit_id="paladin-1", target_id="spear-1", attack_id="longsword")
    )
    session.apply(SettleCombatAction())
    assert paladin.last_weapon_hit_id == "spear-1"
    start_hp = goblin.hp
    session.apply(
        CastAction(
            unit_id="paladin-1",
            ability_id="searing_smite",
            target_id="spear-1",
        )
    )
    assert goblin.hp == start_hp - 2
    assert "searing_smite" in goblin.conditions
    assert paladin.spell_slots_1 == 1
    assert paladin.last_weapon_hit_id == ""


def test_innate_sorcery_and_sorcerer_bar() -> None:
    """Classes → Sorcerer → Level 1: Innate Sorcery, rules/SRD_CC_v5.2.pdf."""
    session = _bare()
    sorcerer = _kit("sorcerer-1", "Sorcerer", "mage", "sorcerer", (5, 12))
    session.units = {sorcerer.id: sorcerer}
    state = session.apply(SelectAction(unit_id="sorcerer-1"))
    ids = [item.id for item in state.combat_actions if item.group == "spell"]
    assert ids == [
        "light",
        "prestidigitation",
        "shocking_grasp",
        "sorcerous_burst",
        "burning_hands",
        "detect_magic",
        "innate_sorcery",
    ]
    burning = next(item for item in state.combat_actions if item.id == "burning_hands")
    assert burning.enabled is True
    session.apply(CastAction(unit_id="sorcerer-1", ability_id="innate_sorcery"))
    assert "innate_sorcery" in sorcerer.conditions
    assert sorcerer.timed_conditions["innate_sorcery"] == 10
    assert sorcerer.feature_uses["innate_sorcery"] == 1
    assert sorcerer.bonus_available is False
    from srd.abilities import unit_spell_save_dc

    assert unit_spell_save_dc(sorcerer) == 14


def test_bard_bar_and_bardic_on_ally() -> None:
    """Classes → Bard → Level 1: Bardic Inspiration, rules/SRD_CC_v5.2.pdf."""
    session = _bare()
    bard = _kit("bard-1", "Bard", "elf_rogue", "bard", (5, 12))
    fighter = _hero("fighter-1", "Fighter", "fighter", (6, 12), "N")
    session.units = {bard.id: bard, fighter.id: fighter}
    assert bard.feature_uses["bardic"] == 3
    state = session.apply(SelectAction(unit_id="bard-1"))
    ids = [item.id for item in state.combat_actions if item.group == "spell"]
    assert ids == [
        "dancing_lights",
        "vicious_mockery",
        "charm_person",
        "color_spray",
        "dissonant_whispers",
        "healing_word",
        "bardic_inspiration",
    ]
    charm = next(item for item in state.combat_actions if item.id == "charm_person")
    assert charm.enabled is True
    session.apply(
        CastAction(
            unit_id="bard-1",
            ability_id="bardic_inspiration",
            target_id="fighter-1",
        )
    )
    assert "bardic_inspiration" in fighter.conditions
    assert bard.feature_uses["bardic"] == 2
    assert bard.bonus_available is False


def test_healing_word_bonus_and_cap() -> None:
    session = _bare([3, 4])
    bard = _kit("bard-1", "Bard", "elf_rogue", "bard", (5, 12))
    fighter = _hero("fighter-1", "Fighter", "fighter", (6, 12), "N")
    fighter.hp = 2
    session.units = {bard.id: bard, fighter.id: fighter}
    session.apply(SelectAction(unit_id="bard-1"))
    session.apply(
        CastAction(
            unit_id="bard-1",
            ability_id="healing_word",
            target_id="fighter-1",
        )
    )
    # 2d4=7 + CHA 3 = 10, cap 10 → 12.
    assert fighter.hp == 12
    assert bard.spell_slots_1 == 1
    assert bard.bonus_available is False
    assert bard.action_available is True


def test_druid_produce_flame_then_hurl() -> None:
    """Spell Descriptions → Produce Flame, rules/SRD_CC_v5.2.pdf."""
    session = _bare([18, 5])
    druid = _kit("druid-1", "Druid", "cleric", "druid", (5, 12))
    goblin = _goblin("spear-1", 5, 8)
    session.units = {druid.id: druid, goblin.id: goblin}
    assert druid.primal_order == "warden"
    state = session.apply(SelectAction(unit_id="druid-1"))
    hurl = next(item for item in state.combat_actions if item.id == "hurl_flame")
    assert hurl.enabled is False
    assert hurl.reason == NO_FLAME_REASON
    session.apply(CastAction(unit_id="druid-1", ability_id="produce_flame"))
    session.apply(SettleCombatAction())
    assert "produce_flame" in druid.conditions
    state = session.to_state()
    hurl = next(item for item in state.combat_actions if item.id == "hurl_flame")
    assert hurl.enabled is True
    session.apply(
        CastAction(unit_id="druid-1", ability_id="hurl_flame", target_id="spear-1")
    )
    assert goblin.hp == goblin.hp_max - 5


def test_druid_bar_keeps_disabled_area_and_speak() -> None:
    session = _bare()
    druid = _kit("druid-1", "Druid", "cleric", "druid", (5, 12))
    session.units = {druid.id: druid}
    state = session.apply(SelectAction(unit_id="druid-1"))
    by_id = {item.id: item for item in state.combat_actions if item.group == "spell"}
    assert by_id["faerie_fire"].enabled is True
    assert by_id["thunderwave"].enabled is True
    assert by_id["speak_with_animals"].reason == "No Beasts to talk to in this fight."
    assert by_id["animal_friendship"].reason == "No Beasts to charm in this fight."


def test_second_wind_demo_keeps_party() -> None:
    session = GameSession(rng=ScriptedRng([10] * 20))
    session.reset()
    session.place_second_wind_demo()
    assert "fighter-1" in session.units
    assert "mage-1" in session.units
    assert "cleric-1" in session.units
    fighter = session.units["fighter-1"]
    assert fighter.hp < fighter.hp_max
    assert session.selected_unit_id == "fighter-1"


def test_kit_demos_park_temp_heroes_without_replacing_party() -> None:
    session = GameSession(rng=ScriptedRng([10] * 20))
    session.reset()
    assert session.place_ability_demo("lay_on_hands") is True
    assert "paladin-1" in session.units
    assert session.units["paladin-1"].class_kit == "paladin"
    assert session.units["paladin-1"].kind == "fighter"
    assert "fighter-1" in session.units
    session.reset()
    assert session.place_ability_demo("innate_sorcery") is True
    assert session.units["sorcerer-1"].class_kit == "sorcerer"
    assert session.units["sorcerer-1"].kind == "mage"
    session.reset()
    assert session.place_ability_demo("hunters_mark") is True
    assert session.units["ranger-1"].class_kit == "ranger"
    session.reset()
    assert session.place_ability_demo("vicious_mockery") is True
    assert session.units["bard-1"].class_kit == "bard"
    session.reset()
    assert session.place_ability_demo("produce_flame") is True
    assert session.units["druid-1"].class_kit == "druid"
    assert session.units["druid-1"].kind == "cleric"


def test_second_wind_out_of_uses() -> None:
    session = _bare([8, 8])
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    fighter.hp = 1
    session.units = {fighter.id: fighter}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(CastAction(unit_id="fighter-1", ability_id="second_wind"))
    session.apply(SettleCombatAction())
    fighter.bonus_available = True
    fighter.hp = 1
    session.apply(CastAction(unit_id="fighter-1", ability_id="second_wind"))
    session.apply(SettleCombatAction())
    fighter.bonus_available = True
    fighter.hp = 1
    with pytest.raises(ValueError, match=NO_USES_REASON):
        session.apply(ArmAction(unit_id="fighter-1", action_id="second_wind"))
