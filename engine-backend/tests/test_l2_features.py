"""L2 class features and Hollowbeck item abilities. Cite rules/SRD_CC_v5.2.pdf."""

from __future__ import annotations

import pytest

from adventure.progression import apply_class_level
from combat import apply_kind_stats, can_afford_attack
from game import GameSession, _hero
from models import (
    AttackAction,
    CastAction,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec3,
)
from srd.abilities import ACTION_SURGE_MAGIC_REASON
from srd.dice import ScriptedRng
from srd.sheets import squares_from_speed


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


def test_action_surge_grants_extra_attack() -> None:
    """Fighter Features → Level 2: Action Surge, rules/SRD_CC_v5.2.pdf."""
    session = _bare([12, 4] * 40)
    fighter = apply_class_level(_hero("fighter-1", "Fighter", "fighter", (7, 12), "N"), 2)
    goblin = _goblin("spear-1", 7, 11)
    goblin.hp = 40
    goblin.hp_max = 40
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    fighter.action_available = False
    surge = next(item for item in session.to_state().combat_actions if item.id == "action_surge")
    assert surge.enabled is True
    session.apply(CastAction(unit_id="fighter-1", ability_id="action_surge"))
    session.apply(SettleCombatAction())
    assert fighter.extra_action is True
    assert fighter.feature_uses["action_surge"] == 0
    assert fighter.action_available is False
    assert can_afford_attack(fighter) is True
    with pytest.raises(ValueError, match="already used Action Surge"):
        session.apply(CastAction(unit_id="fighter-1", ability_id="action_surge"))


def test_action_surge_cannot_be_magic() -> None:
    session = _bare([12, 4] * 40)
    mage = apply_class_level(_hero("mage-1", "Mage", "mage", (7, 12), "N"), 2)
    mage.granted_abilities = [*mage.granted_abilities, "action_surge"]
    mage.feature_uses["action_surge"] = 1
    goblin = _goblin("spear-1", 7, 9)
    session.units = {mage.id: mage, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    session.apply(CastAction(unit_id="mage-1", ability_id="fire_bolt", target_id="spear-1"))
    session.apply(SettleCombatAction())
    session.apply(CastAction(unit_id="mage-1", ability_id="action_surge"))
    session.apply(SettleCombatAction())
    with pytest.raises(ValueError, match=ACTION_SURGE_MAGIC_REASON):
        session.apply(CastAction(unit_id="mage-1", ability_id="fire_bolt", target_id="spear-1"))


def test_surge_nonmagic_action_preserves_normal_action_for_magic():
    """Fighter → Action Surge, rules/SRD_CC_v5.2.pdf; no ordering trap."""
    from models import DashAction
    session = _bare([12, 4] * 40)
    fighter = apply_class_level(_hero('f', 'Fighter', 'fighter', (7, 12), 'N'), 2)
    # A granted cantrip isolates the action economy from C1 Magic Initiate access.
    fighter.granted_abilities.append('fire_bolt')
    fighter.spellcasting_ability = 'intelligence'
    enemy = _goblin('e', 7, 9)
    session.units = {fighter.id: fighter, enemy.id: enemy}
    session.apply(SelectAction(unit_id=fighter.id))
    session.apply(CastAction(unit_id=fighter.id, ability_id='action_surge'))
    session.apply(SettleCombatAction())
    session.apply(DashAction(unit_id=fighter.id))
    assert fighter.action_available and not fighter.extra_action
    session.apply(CastAction(unit_id=fighter.id, ability_id='fire_bolt', target_id=enemy.id))
    assert not fighter.action_available


def test_cunning_action_bonus_dash() -> None:
    """Rogue Features → Level 2: Cunning Action, rules/SRD_CC_v5.2.pdf."""
    session = _bare()
    rogue = apply_class_level(_hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 12), "N"), 2)
    session.units = {rogue.id: rogue}
    before = rogue.movement_remaining
    extra = squares_from_speed(rogue.speed_feet)
    session.apply(SelectAction(unit_id="rogue-1"))
    session.apply(CastAction(unit_id="rogue-1", ability_id="cunning_action"))
    session.apply(SettleCombatAction())
    assert rogue.bonus_available is False
    assert rogue.action_available is True
    assert rogue.movement_remaining == pytest.approx(before + extra)


def test_cunning_hide_bonus_does_not_replace_dash() -> None:
    """Rogue Features → Level 2: Cunning Action Hide, rules/SRD_CC_v5.2.pdf."""
    from models import CunningHideAction
    from srd.hide import has_hide_condition
    from game import _scenery_prop

    session = _bare([20])
    rogue = apply_class_level(
        _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 10), "N"), 2
    )
    pine = _scenery_prop("pine-1", "Pine", "pine_tree", (7, 8))
    goblin = _goblin("spear-1", 7, 6)
    session.units = {rogue.id: rogue, pine.id: pine, goblin.id: goblin}
    session.apply(SelectAction(unit_id="rogue-1"))
    ids = [item.id for item in session.to_state().combat_actions]
    assert "cunning_action" in ids
    assert "cunning_hide" in ids
    assert "cunning_action_hide" not in ids
    session.apply(CunningHideAction(unit_id="rogue-1"))
    assert rogue.bonus_available is False
    assert rogue.action_available is True
    assert has_hide_condition(rogue)


def test_legacy_cunning_action_hide_grant_is_hidden_from_bar() -> None:
    from game import _scenery_prop

    session = _bare([20])
    rogue = apply_class_level(
        _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 10), "N"), 2
    )
    rogue.granted_abilities = [*rogue.granted_abilities, "cunning_action_hide"]
    pine = _scenery_prop("pine-1", "Pine", "pine_tree", (7, 8))
    goblin = _goblin("spear-1", 7, 6)
    session.units = {rogue.id: rogue, pine.id: pine, goblin.id: goblin}
    session.apply(SelectAction(unit_id="rogue-1"))
    ids = [item.id for item in session.to_state().combat_actions]
    assert "cunning_hide" in ids
    assert "cunning_action_hide" not in ids


def test_potion_healing_2d4_plus_2() -> None:
    """Equipment → Potion of Healing, rules/SRD_CC_v5.2.pdf."""
    session = _bare([4, 3])
    cleric = _hero("cleric-1", "Cleric", "cleric", (7, 12), "N")
    cleric.hp = 4
    cleric.granted_abilities = [*cleric.granted_abilities, "potion_healing"]
    cleric.feature_uses["potion_healing"] = 1
    session.units = {cleric.id: cleric}
    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(
        CastAction(unit_id="cleric-1", ability_id="potion_healing", target_id="cleric-1")
    )
    session.apply(SettleCombatAction())
    assert cleric.hp == min(cleric.hp_max, 4 + 9)
    assert cleric.feature_uses["potion_healing"] == 0
    assert cleric.bonus_available is False


def test_wand_magic_missiles_spends_charge_not_slot() -> None:
    """Magic Items → Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf."""
    session = _bare([4, 4, 4, 20])
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    slots = mage.spell_slots_1
    mage.granted_abilities = [*mage.granted_abilities, "wand_magic_missiles"]
    mage.feature_uses["wand_charges"] = 7
    goblin = _goblin("spear-1", 7, 8)
    session.units = {mage.id: mage, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    session.apply(
        CastAction(
            unit_id="mage-1",
            ability_id="wand_magic_missiles",
            target_id="spear-1",
        )
    )
    session.apply(SettleCombatAction())
    assert mage.spell_slots_1 == slots
    assert mage.feature_uses["wand_charges"] == 6
    assert mage.action_available is False


def test_l1_fighter_bar_has_no_action_surge() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (7, 12), "N")
    session.units = {fighter.id: fighter}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    ids = [item.id for item in state.combat_actions]
    assert "action_surge" not in ids
