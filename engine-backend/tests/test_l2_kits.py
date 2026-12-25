"""Level 2 kits: OA, Disengage, styles, features, and the L2 spell catalog.

Cite rules/SRD_CC_v5.2.pdf.
"""

from __future__ import annotations

import pytest

from adventure.progression import apply_class_level
from combat import apply_kind_stats, can_afford_attack, resolve_unit_attack
from game import GameSession, _hero
from models import (
    AttackAction,
    CastAction,
    DisengageAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES, NO_L2_SLOTS_REASON, get_ability
from srd.attack import resolve_attack
from srd.dice import Dice, ScriptedRng
from srd.kits import CLASS_SPECS
from srd.l2_catalog import CLASS_L2_SPELLS, unique_l2_spell_ids


def _bare(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10] * 200))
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


def _skeleton(unit_id: str, x: int, y: int) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name="Skeleton",
            kind="skeleton",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def test_every_pdf_l2_spell_has_ability_def() -> None:
    for spell_id in unique_l2_spell_ids():
        assert spell_id in ABILITIES
        assert get_ability(spell_id).slot_level == 2


def test_l1_sandbox_bar_has_no_l2_spells() -> None:
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    assert "misty_step" not in mage.granted_abilities
    assert mage.spell_slots_2 == 0


def test_l2_spells_disabled_without_second_level_slots() -> None:
    session = _bare()
    mage = apply_class_level(_hero("mage-1", "Mage", "mage", (7, 12), "N"), 2)
    session.units = {mage.id: mage}
    state = session.apply(SelectAction(unit_id="mage-1"))
    misty = next(item for item in state.combat_actions if item.id == "misty_step")
    assert misty.enabled is False
    assert misty.reason == NO_L2_SLOTS_REASON
    assert mage.spell_slots_2 == 0
    # Scholar is chosen during advancement and inspected there; it is not a cast.
    assert "scholar" not in {item.id for item in state.combat_actions}


def test_l3_full_caster_enables_resolved_l2_spells() -> None:
    session = _bare()
    mage = apply_class_level(_hero("mage-1", "Mage", "mage", (7, 12), "N"), 3)
    session.units = {mage.id: mage}
    assert mage.spell_slots_2 == 2
    state = session.apply(SelectAction(unit_id="mage-1"))
    misty = next(item for item in state.combat_actions if item.id == "misty_step")
    assert misty.enabled is True
    shatter = next(item for item in state.combat_actions if item.id == "shatter")
    assert shatter.enabled is True
    assert shatter.target_filter == 'area'


def test_opportunity_attack_on_leave_reach() -> None:
    session = _bare([15, 4] * 20)
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    goblin = _goblin("spear-1", 7, 11)
    goblin.hp = 40
    goblin.hp_max = 40
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    session._recompute_reachable(fighter)
    session.apply(MoveAction(unit_id="fighter-1", target=Vec2(x=7, y=14)))
    state = session.to_state()
    assert state.playback is not None
    assert state.playback.kind == "combat"
    assert goblin.reaction_available is False
    session.apply(SettleCombatAction())
    if session._pending is not None:
        session.apply(SettleMoveAction())


def test_disengage_prevents_opportunity() -> None:
    session = _bare([15, 4] * 20)
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    goblin = _goblin("spear-1", 7, 11)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(DisengageAction(unit_id="fighter-1"))
    assert "disengage" in fighter.conditions
    session._recompute_reachable(fighter)
    session.apply(MoveAction(unit_id="fighter-1", target=Vec2(x=7, y=14)))
    state = session.to_state()
    assert state.playback is None or state.playback.kind == "move"
    assert goblin.reaction_available is True


def test_misty_step_does_not_provoke() -> None:
    session = _bare()
    mage = apply_class_level(_hero("mage-1", "Mage", "mage", (7, 12), "N"), 3)
    goblin = _goblin("spear-1", 7, 11)
    session.units = {mage.id: mage, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    before = (mage.position.x, mage.position.y)
    session.apply(
        CastAction(
            unit_id="mage-1",
            ability_id="misty_step",
            target=Vec2(x=4, y=12),
        )
    )
    session.apply(SettleCombatAction())
    assert (mage.position.x, mage.position.y) != before
    assert goblin.reaction_available is True
    assert mage.spell_slots_2 == 1


def test_channel_divinity_and_divine_spark() -> None:
    session = _bare([8, 8] * 10)
    cleric = apply_class_level(_hero("cleric-1", "Cleric", "cleric", (7, 12), "N"), 2)
    cleric.hp = 4
    ally = _hero("ally", "Ally", "fighter", (8, 12), "N")
    ally.hp = 4
    session.units = {cleric.id: cleric, ally.id: ally}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="divine_spark_heal",
            target_id="ally",
        )
    )
    session.apply(SettleCombatAction())
    assert cleric.feature_uses["channel_divinity"] == 1
    assert ally.hp > 4 and cleric.hp == 4


def test_turn_undead_frightens_skeleton() -> None:
    session = _bare([5] * 20)
    cleric = apply_class_level(_hero("cleric-1", "Cleric", "cleric", (7, 12), "N"), 2)
    skeleton = _skeleton("skeleton-1", 7, 10)
    session.units = {cleric.id: cleric, skeleton.id: skeleton}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(CastAction(unit_id="cleric-1", ability_id="turn_undead", confirm=True, target_ids=[skeleton.id]))
    session.apply(SettleCombatAction())
    assert "frightened" in skeleton.conditions
    assert "incapacitated" in skeleton.conditions
    assert skeleton.creature_type == "undead"


def test_font_of_magic_creates_slot() -> None:
    session = _bare()
    sorcerer = apply_class_level(
        _hero("sorcerer-1", "Sorcerer", "mage", (7, 12), "N", class_kit="sorcerer"),
        2,
    )
    sorcerer.spell_slots_1 = 1
    session.units = {sorcerer.id: sorcerer}
    session.apply(SelectAction(unit_id="sorcerer-1"))
    session.apply(CastAction(unit_id="sorcerer-1", ability_id="font_create_slot"))
    session.apply(SettleCombatAction())
    assert sorcerer.spell_slots_1 == 2
    assert sorcerer.feature_uses["sorcery_points"] == 0


def test_quickened_and_empowered_flags() -> None:
    session = _bare()
    sorcerer = apply_class_level(
        _hero("sorcerer-1", "Sorcerer", "mage", (7, 12), "N", class_kit="sorcerer"),
        2,
    )
    sorcerer.feature_uses["sorcery_points"] = 4
    session.units = {sorcerer.id: sorcerer}
    session.apply(SelectAction(unit_id="sorcerer-1"))
    session.apply(CastAction(unit_id="sorcerer-1", ability_id="metamagic_quickened"))
    session.apply(SettleCombatAction())
    assert "quickened" in sorcerer.conditions
    session.apply(CastAction(unit_id="sorcerer-1", ability_id="metamagic_empowered"))
    session.apply(SettleCombatAction())
    assert "empowered" in sorcerer.conditions


def test_divine_smite_after_melee_hit() -> None:
    session = _bare([18, 6, 6, 6, 6] * 10)
    paladin = apply_class_level(
        _hero("paladin-1", "Paladin", "fighter", (7, 12), "N", class_kit="paladin"),
        2,
    )
    goblin = _goblin("spear-1", 7, 11)
    goblin.hp = 40
    goblin.hp_max = 40
    session.units = {paladin.id: paladin, goblin.id: goblin}
    session.apply(SelectAction(unit_id="paladin-1"))
    session.apply(AttackAction(unit_id="paladin-1", target_id="spear-1"))
    session.apply(SettleCombatAction())
    assert paladin.last_weapon_hit_id == "spear-1"
    before = goblin.hp
    session.apply(
        CastAction(
            unit_id="paladin-1",
            ability_id="divine_smite",
            target_id="spear-1",
        )
    )
    session.apply(SettleCombatAction())
    assert goblin.hp < before
    assert paladin.feature_uses["divine_smite_free"] == 0


def test_wild_shape_wolf_swaps_stats_and_blocks_spells() -> None:
    session = _bare()
    druid = apply_class_level(
        _hero("druid-1", "Druid", "cleric", (7, 12), "N", class_kit="druid"),
        2,
    )
    session.units = {druid.id: druid}
    session.apply(SelectAction(unit_id="druid-1"))
    session.apply(CastAction(unit_id="druid-1", ability_id="wild_shape"))
    session.apply(SettleCombatAction())
    assert druid.kind == "wild_shape_wolf"
    assert druid.strength == 14
    assert druid.creature_type == "humanoid"
    state = session.to_state()
    produce = next(
        (item for item in state.combat_actions if item.id == "produce_flame"),
        None,
    )
    if produce is not None:
        assert produce.enabled is False
        assert "Wild Shape" in (produce.reason or "")


def test_wild_shape_revert_clamps_movement_remaining() -> None:
    session = _bare()
    druid = apply_class_level(
        _hero("druid-1", "Druid", "cleric", (7, 12), "N", class_kit="druid"),
        2,
    )
    session.units = {druid.id: druid}
    session.apply(SelectAction(unit_id="druid-1"))
    session.apply(CastAction(unit_id="druid-1", ability_id="wild_shape"))
    session.apply(SettleCombatAction())
    assert druid.movement_max == 8.0
    druid.movement_remaining = druid.movement_max
    druid.bonus_available = True
    session.apply(CastAction(unit_id="druid-1", ability_id="wild_shape_end"))
    session.apply(SettleCombatAction())
    assert not druid.wild_shape_backup
    assert druid.movement_max == 6.0
    assert druid.movement_remaining == 6.0


def test_archery_plus_two_on_ranged_weapon() -> None:
    ranger = apply_kind_stats(
        Unit(
            id="ranger-1",
            name="Ranger",
            kind="elf_rogue",
            class_kit="ranger",
            fighting_style="archery",
            class_level=2,
            controller="player",
            position=Vec3(x=6, y=12, z=0),
            facing="N",
        )
    )
    goblin = _goblin("spear-1", 6, 6)
    dice = Dice(ScriptedRng([10, 4, 4, 4]))
    result = resolve_unit_attack(
        ranger,
        goblin,
        dice,
        [ranger, goblin],
        attack_kind="ranged_weapon",
    )
    assert result.extra_bonus >= 2


def test_great_weapon_fighting_treats_1_and_2_as_3() -> None:
    result = resolve_attack(
        Dice(ScriptedRng([15, 1, 2])),
        attack_bonus=5,
        target_ac=10,
        damage_dice=2,
        damage_die=6,
        damage_modifier=0,
        great_weapon_fighting=True,
    )
    assert result.outcome == "hit"
    assert result.damage_faces == (3, 3)


def test_light_extra_attack_and_twf() -> None:
    session = _bare([18, 3, 18, 3] * 10)
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 12), "N")
    rogue.fighting_style = "two_weapon_fighting"
    goblin = _goblin("spear-1", 7, 11)
    goblin.hp = 40
    goblin.hp_max = 40
    session.units = {rogue.id: rogue, goblin.id: goblin}
    session.apply(SelectAction(unit_id="rogue-1"))
    session.apply(AttackAction(unit_id="rogue-1", target_id="spear-1"))
    session.apply(SettleCombatAction())
    assert rogue.light_extra_ready is True
    assert can_afford_attack(rogue) is True
    session.apply(AttackAction(unit_id="rogue-1", target_id="spear-1"))
    session.apply(SettleCombatAction())
    assert rogue.bonus_available is False
    assert rogue.light_extra_ready is False


def test_fighting_styles_are_live() -> None:
    assert "archery" in CLASS_SPECS["fighter"].fighting_styles_live
    assert "great_weapon_fighting" in CLASS_SPECS["fighter"].fighting_styles_live
    assert "two_weapon_fighting" in CLASS_SPECS["fighter"].fighting_styles_live
    assert CLASS_SPECS["fighter"].fighting_styles_unwired == ()
    assert "blessed_warrior" in CLASS_SPECS["paladin"].fighting_style_extras
    assert "druidic_warrior" in CLASS_SPECS["ranger"].fighting_style_extras


def test_class_l2_lists_are_registered() -> None:
    for kit, names in CLASS_L2_SPELLS.items():
        for spell_id in names:
            assert spell_id in ABILITIES, f"{kit} missing {spell_id}"


def test_tactical_mind_is_contextual_not_a_manual_cast() -> None:
    session = _bare()
    fighter = apply_class_level(_hero("fighter-1", "Fighter", "fighter", (7, 12), "N"), 2)
    session.units = {fighter.id: fighter}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    mind = next(item for item in state.combat_actions if item.id == "tactical_mind")
    assert mind.enabled is False
    assert "failed ability check" in (mind.reason or "").lower()


def test_empty_settle_combat_is_idempotent() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {fighter.id: fighter}
    session.apply(SelectAction(unit_id="fighter-1"))
    state = session.apply(SettleCombatAction())
    assert state.playback is None
