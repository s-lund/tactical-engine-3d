"""Level 1 Cleric kit. Cite rules/SRD_CC_v5.2.pdf."""

from __future__ import annotations

from copy import deepcopy

import pytest

from adventure.progression import apply_class_level
from game_spell_slot_turn import PAID_SPELL_SLOT_TURN_REASON

from combat import apply_kind_stats, effective_ac
from game import GameSession, _hero
from models import (
    ArmAction,
    AttackAction,
    CastAction,
    EndTurnAction,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec3,
)
from srd.abilities import NO_INJURED_REASON
from srd.dice import ScriptedRng
from srd.saves import spell_save_dc


def _bare(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [10] * 40))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.clear_combat_log()
    return session


def _goblin(unit_id: str, x: int, y: int, *, name: str = "Goblin spear") -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=name,
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def test_cleric_sheet_has_protector_and_slots() -> None:
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    assert cleric.divine_order == "protector"
    assert cleric.spellcasting_ability == "wisdom"
    assert cleric.spell_slots_1 == 2
    assert cleric.spell_slots_1_max == 2
    assert spell_save_dc(cleric.proficiency_bonus, 3) == 13


def test_wizard_has_first_level_slots_and_fire_bolt_is_a_spell() -> None:
    session = _bare()
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    session.units = {mage.id: mage}
    state = session.apply(SelectAction(unit_id="mage-1"))
    attacks = [item for item in state.combat_actions if item.group == "attack"]
    spells = [item for item in state.combat_actions if item.group == "spell"]
    assert attacks == []
    assert spells[0].id == "fire_bolt"
    assert [item.id for item in spells] == [
        "fire_bolt",
        "light",
        "mage_hand",
        "mage_armor",
        "magic_missile",
        "sleep",
        "thunderwave",
    ]
    assert spells[0].label == "Fire Bolt"
    assert spells[0].icon == "fire_bolt"
    assert mage.spell_slots_1 == 2


def test_cleric_bar_keeps_mace_and_lists_kit() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    session.units = {cleric.id: cleric}
    state = session.apply(SelectAction(unit_id="cleric-1"))
    attacks = [item for item in state.combat_actions if item.group == "attack"]
    spells = [item for item in state.combat_actions if item.group == "spell"]
    assert [item.id for item in attacks] == ["mace"]
    assert [item.id for item in spells] == [
        "sacred_flame",
        "guidance",
        "thaumaturgy",
        "bless",
        "cure_wounds",
        "guiding_bolt",
        "shield_of_faith",
    ]
    guidance = next(item for item in spells if item.id == "guidance")
    assert guidance.enabled is True
    assert "spear-1" not in (guidance.reason or "")


def test_sacred_flame_save_fail_deals_radiant_and_no_travel() -> None:
    """Spell Descriptions → Sacred Flame, rules/SRD_CC_v5.2.pdf."""
    # DEX 15 goblin: mod +2. d20 10 +2 = 12 vs DC 13 fail. 1d8 → 5.
    session = _bare([10, 5])
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    goblin = _goblin("spear-1", 8, 8)
    session.units = {cleric.id: cleric, goblin.id: goblin}
    session.apply(SelectAction(unit_id="cleric-1"))
    state = session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="sacred_flame",
            target_id="spear-1",
        )
    )
    playback = state.playback
    assert playback is not None and playback.kind == "combat"
    assert playback.delivery == "column"
    assert playback.projectile is None
    assert playback.impact is not None
    assert playback.impact.style == "column"
    assert playback.damage == 5
    assert playback.save_success is False
    assert playback.save_dc == 13
    assert goblin.hp == goblin.hp_max - 5
    assert cleric.action_available is False
    assert cleric.spell_slots_1 == 2
    assert "Goblin spear" in session.combat_log[0].text
    assert "spear-1" not in session.combat_log[0].text


def test_sacred_flame_save_success_no_damage_still_spends_action() -> None:
    session = _bare([18])
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    goblin = _goblin("spear-1", 8, 8)
    session.units = {cleric.id: cleric, goblin.id: goblin}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="sacred_flame",
            target_id="spear-1",
        )
    )
    assert goblin.hp == goblin.hp_max
    assert cleric.action_available is False
    assert session.combat_log[0].save_success is True


def test_guidance_arms_until_skill_chosen() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {cleric.id: cleric, fighter.id: fighter}
    session.apply(SelectAction(unit_id="cleric-1"))
    state = session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="guidance",
            target_id="fighter-1",
        )
    )
    assert cleric.action_available is True
    assert "athletics" in state.skill_choices


def test_thaumaturgy_logs_sound_and_spends_action() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    session.units = {cleric.id: cleric}
    session.apply(SelectAction(unit_id="cleric-1"))
    state = session.apply(
        CastAction(unit_id="cleric-1", ability_id="thaumaturgy")
    )
    assert cleric.action_available is False
    assert "thunder" in session.combat_log[0].text.lower()
    assert state.playback is not None
    assert state.playback.delivery == "sound"


def test_bless_toggle_does_not_spend_until_confirm() -> None:
    """Spell Descriptions → Bless, rules/SRD_CC_v5.2.pdf."""
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    mage = _hero("mage-1", "Mage", "mage", (6, 12), "N")
    session.units = {cleric.id: cleric, fighter.id: fighter, mage.id: mage}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(ArmAction(unit_id="cleric-1", action_id="bless"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="bless",
            target_id="fighter-1",
        )
    )
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="bless",
            target_id="cleric-1",
        )
    )
    assert cleric.action_available is True
    assert cleric.spell_slots_1 == 2
    state = session.to_state()
    assert set(state.selected_target_ids) == {"fighter-1", "cleric-1"}
    confirmed = session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="bless",
            confirm=True,
        )
    )
    assert cleric.action_available is False
    assert cleric.spell_slots_1 == 1
    assert "blessed" in fighter.conditions
    assert "blessed" in cleric.conditions
    assert "blessed" not in mage.conditions
    assert confirmed.playback is not None
    assert confirmed.playback.delivery == "buff"
    assert "Fighter" in session.combat_log[0].text
    assert "fighter-1" not in session.combat_log[0].text


def test_bless_adds_d4_to_attack_roll() -> None:
    session = _bare([3, 10, 4, 4, 1, 1])
    cleric = _hero("cleric-1", "Cleric", "cleric", (5, 5), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 6), "N")
    goblin = _goblin("spear-1", 5, 7)
    session.units = {cleric.id: cleric, fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="bless",
            target_ids=["fighter-1"],
            confirm=True,
        )
    )
    session.apply(SettleCombatAction())
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(
        AttackAction(unit_id="fighter-1", target_id="spear-1")
    )
    playback = session.to_state().playback
    assert playback is not None
    assert playback.d20 == 10
    assert playback.d20_total == 10 + 5 + 3
    assert "Bless" in session.combat_log[-2].text or "Bless" in session.combat_log[-1].text or any(
        "Bless" in item.text for item in session.combat_log
    )


def test_cure_wounds_heals_and_caps() -> None:
    """Spell Descriptions → Cure Wounds; Playing the Game → Healing."""
    session = _bare([8, 8])
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    fighter.hp = 10
    session.units = {cleric.id: cleric, fighter.id: fighter}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="cure_wounds",
            target_id="fighter-1",
        )
    )
    # 2d8=8+8 + WIS 3 = 19, cap = 12-10 = 2
    assert fighter.hp == 12
    assert cleric.spell_slots_1 == 1
    assert cleric.action_available is False


def test_cure_wounds_full_hp_refuses_before_spend() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {cleric.id: cleric, fighter.id: fighter}
    session.apply(SelectAction(unit_id="cleric-1"))
    bar = next(
        item
        for item in session.to_state().combat_actions
        if item.id == "cure_wounds"
    )
    assert bar.enabled is False
    assert bar.reason == NO_INJURED_REASON
    with pytest.raises(ValueError, match="full Hit Points|injured"):
        session.apply(
            CastAction(
                unit_id="cleric-1",
                ability_id="cure_wounds",
                target_id="fighter-1",
            )
        )
    assert cleric.action_available is True
    assert cleric.spell_slots_1 == 2


def test_cure_wounds_stands_up_downed_by_restoring_hp() -> None:
    session = _bare([8, 8])
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    fighter.hp = 0
    fighter.conditions.append("downed")
    session.units = {cleric.id: cleric, fighter.id: fighter}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="cure_wounds",
            target_id="fighter-1",
        )
    )
    assert fighter.hp > 0
    assert "downed" not in fighter.conditions


def test_guiding_bolt_hit_grants_advantage_then_consumes() -> None:
    """Spell Descriptions → Guiding Bolt, rules/SRD_CC_v5.2.pdf."""
    # Cleric: d20 15 +5 = 20 vs AC 15 hit. 4d6 → 3+3+3+3=12.
    session = _bare([15, 3, 3, 3, 3, 8, 18, 4, 4, 1, 1])
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (6, 12), "N")
    goblin = _goblin("spear-1", 6, 11)
    goblin.hp = 40
    session.units = {cleric.id: cleric, fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="cleric-1"))
    state = session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="guiding_bolt",
            target_id="spear-1",
        )
    )
    playback = state.playback
    assert playback is not None
    assert playback.delivery == "projectile"
    assert playback.projectile is not None
    assert playback.projectile.asset == "guiding_bolt"
    assert playback.outcome == "hit"
    assert goblin.guiding_bolt_advantage_sides == 2
    session.apply(SettleCombatAction())
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    swing = session.to_state().playback
    assert swing is not None
    assert swing.advantage is True
    assert goblin.guiding_bolt_advantage_sides == 0


def test_guiding_bolt_advantage_expires_after_next_player_side() -> None:
    session = _bare([15, 3, 3, 3, 3])
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    goblin = _goblin("spear-1", 5, 8)
    goblin.hp = 40
    session.units = {cleric.id: cleric, goblin.id: goblin}
    session.ai_policy = "hold_and_shoot"
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="guiding_bolt",
            target_id="spear-1",
        )
    )
    session.apply(SettleCombatAction())
    assert goblin.guiding_bolt_advantage_sides == 2
    session.apply(EndTurnAction())
    assert goblin.guiding_bolt_advantage_sides == 1
    session.apply(EndTurnAction())
    assert goblin.guiding_bolt_advantage_sides == 0


def test_shield_of_faith_spends_bonus_not_action_and_adds_ac() -> None:
    """Spell Descriptions → Shield of Faith; Bonus Actions."""
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {cleric.id: cleric, fighter.id: fighter}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="shield_of_faith",
            target_id="fighter-1",
        )
    )
    session.apply(SettleCombatAction())
    assert cleric.bonus_available is False
    assert cleric.action_available is True
    assert cleric.spell_slots_1 == 1
    assert effective_ac(fighter) == fighter.armor_class + 2
    assert "shield_of_faith" in fighter.conditions
    # Action cantrip still legal this turn.
    goblin = _goblin("spear-1", 8, 8)
    session.units[goblin.id] = goblin
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="thaumaturgy",
        )
    )
    assert cleric.action_available is False


def test_shield_of_faith_blocked_when_bonus_spent() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    session.units = {cleric.id: cleric}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="shield_of_faith",
            target_id="cleric-1",
        )
    )
    session.apply(SettleCombatAction())
    # Spellcasting p105, rules/SRD_CC_v5.2.pdf: the earlier paid cast is also
    # a prohibition, independent of this already-spent Bonus Action.
    before, rng = deepcopy(session.units), deepcopy(session.rng.__dict__)
    paid = deepcopy(session._spell_slot_turn)
    with pytest.raises(ValueError, match=PAID_SPELL_SLOT_TURN_REASON):
        session.apply(
            CastAction(
                unit_id="cleric-1",
                ability_id="shield_of_faith",
                target_id="cleric-1",
            )
        )
    assert session.units == before and session.rng.__dict__ == rng
    assert session._spell_slot_turn == paid

    # Isolate the Bonus prohibition with actual Spiritual Weapon casting and
    # its later source-owned activation (Spell Descriptions, SRD_CC_v5.2.pdf).
    session = _bare([1] * 40)
    cleric = apply_class_level(_hero("cleric-1", "Cleric", "cleric", (8, 12), "N"), 3)
    cleric.granted_abilities.append("spiritual_weapon")
    goblin = _goblin("spear-1", 8, 11)
    session.units = {cleric.id: cleric, goblin.id: goblin}
    session.apply(SelectAction(unit_id=cleric.id))
    session.apply(CastAction(unit_id=cleric.id, ability_id="spiritual_weapon", target_id=goblin.id))
    session.apply(SettleCombatAction())
    slots = cleric.spell_slots_1, cleric.spell_slots_2
    session._end_individual_turn(cleric)
    session._start_individual_turn(cleric)
    session.apply(SelectAction(unit_id=cleric.id))
    session.apply(CastAction(unit_id=cleric.id, ability_id="spiritual_weapon", target_id=goblin.id))
    session.apply(SettleCombatAction())
    assert (cleric.spell_slots_1, cleric.spell_slots_2) == slots
    assert not session._spell_slot_turn.paid_casts
    assert cleric.action_available and not cleric.bonus_available
    assert cleric.concentrating_ability == "spiritual_weapon"
    before, rng = deepcopy(session.units), deepcopy(session.rng.__dict__)
    with pytest.raises(ValueError, match="Bonus Action"):
        session.apply(
            CastAction(
                unit_id="cleric-1",
                ability_id="shield_of_faith",
                target_id="cleric-1",
            )
        )
    assert session.units == before and session.rng.__dict__ == rng
    assert not session._spell_slot_turn.paid_casts


def test_new_concentration_replaces_previous() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {cleric.id: cleric, fighter.id: fighter}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="bless",
            target_ids=["fighter-1"],
            confirm=True,
        )
    )
    session.apply(SettleCombatAction())
    assert "blessed" in fighter.conditions
    # Spellcasting p105, rules/SRD_CC_v5.2.pdf: a second paid cast must wait.
    before, rng = deepcopy(session.units), deepcopy(session.rng.__dict__)
    paid = deepcopy(session._spell_slot_turn)
    with pytest.raises(ValueError, match=PAID_SPELL_SLOT_TURN_REASON):
        session.apply(CastAction(unit_id=cleric.id, ability_id="shield_of_faith", target_id=fighter.id))
    assert session.units == before and session.rng.__dict__ == rng
    assert session._spell_slot_turn == paid
    cleric, fighter = session.units[cleric.id], session.units[fighter.id]
    # No enemies are present: the real side end immediately starts a new side.
    session.apply(EndTurnAction())
    session.apply(SelectAction(unit_id=cleric.id))
    assert cleric.spell_slots_1 == before[cleric.id].spell_slots_1
    assert "blessed" in fighter.conditions and cleric.concentration_rounds_left == 9
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="shield_of_faith",
            target_id="fighter-1",
        )
    )
    assert "blessed" not in fighter.conditions
    assert "shield_of_faith" in fighter.conditions
    assert cleric.concentrating_ability == "shield_of_faith"
    assert cleric.spell_slots_1 == before[cleric.id].spell_slots_1 - 1
    assert cleric.action_available and not cleric.bonus_available


def test_bless_duration_expires_after_ten_caster_side_starts() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {cleric.id: cleric, fighter.id: fighter}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="bless",
            target_ids=["fighter-1"],
            confirm=True,
        )
    )
    session.apply(SettleCombatAction())
    assert cleric.concentration_rounds_left == 10
    for _ in range(10):
        session._tick_concentration("player")
    assert "blessed" not in fighter.conditions
    assert cleric.concentrating_ability == ""


def test_cancel_arm_does_not_spend() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    goblin = _goblin("spear-1", 8, 8)
    session.units = {cleric.id: cleric, goblin.id: goblin}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(ArmAction(unit_id="cleric-1", action_id="sacred_flame"))
    session.apply(ArmAction(unit_id="cleric-1", action_id=None))
    assert cleric.action_available is True
    assert session.armed_action_id is None


def test_no_slots_disables_leveled_spells() -> None:
    session = _bare()
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    cleric.spell_slots_1 = 0
    session.units = {cleric.id: cleric}
    state = session.apply(SelectAction(unit_id="cleric-1"))
    bless = next(item for item in state.combat_actions if item.id == "bless")
    assert bless.enabled is False
    assert "slot" in (bless.reason or "").lower()


def test_cleric_mace_is_still_a_weapon_attack() -> None:
    session = _bare([15, 4])
    cleric = _hero("cleric-1", "Cleric", "cleric", (5, 5), "N")
    goblin = _goblin("spear-1", 5, 4)
    session.units = {cleric.id: cleric, goblin.id: goblin}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(AttackAction(unit_id="cleric-1", target_id="spear-1"))
    playback = session.to_state().playback
    assert playback is not None
    assert playback.delivery == "melee"
    assert playback.attack_name == "Mace"
