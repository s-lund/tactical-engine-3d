from __future__ import annotations

import pytest

from combat import apply_kind_stats, hit_chance, is_dodging
from game import GameSession, _hero
from models import (
    ArmAction,
    AttackAction,
    CastAction,
    DodgeAction,
    EndTurnAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec3,
)
from srd.abilities import DODGE_DESCRIPTION


def _bare_session() -> GameSession:
    session = GameSession()
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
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


def test_dodge_spends_action_and_adds_condition() -> None:
    """Rules Glossary → Dodge [Action], rules/SRD_CC_v5.2.pdf."""
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    session.units = {fighter.id: fighter}
    session.apply(SelectAction(unit_id="fighter-1"))

    state = session.apply(DodgeAction(unit_id="fighter-1"))
    hero = next(u for u in state.units if u.id == "fighter-1")
    assert hero.action_available is False
    assert "dodge" in hero.conditions
    assert hero.timed_conditions.get("dodge") == 1
    assert is_dodging(hero) is True

    # Effects list includes Dodge badge
    dodge_effect = next(e for e in hero.effects if e.id == "dodge")
    assert dodge_effect.label == "Dodge"
    assert "Disadvantage" in dodge_effect.detail
    assert "Advantage" in dodge_effect.detail

    # Combat actions show Dodge disabled with reason
    dodge_action = next(a for a in state.combat_actions if a.id == "dodge")
    assert dodge_action.enabled is False
    assert dodge_action.group == "dodge"
    assert dodge_action.description == DODGE_DESCRIPTION


def test_attacks_against_dodging_unit_have_disadvantage() -> None:
    """Rules Glossary → Dodge [Action], rules/SRD_CC_v5.2.pdf."""
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}

    # Fighter dodges
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(DodgeAction(unit_id="fighter-1"))

    # Pass turn to enemy
    session.apply(EndTurnAction())
    # Settle any move/combat from AI turn
    while session._pending is not None:
        if session._pending.kind == "combat":
            session.apply(SettleCombatAction())
        else:
            session.apply(SettleMoveAction())

    # Check combat log for disadvantage reason mentioning dodge
    attack_logs = [e for e in session.combat_log if e.kind == "attack"]
    assert len(attack_logs) > 0
    logged = attack_logs[0]
    assert logged.disadvantage is True
    assert "target is dodging" in logged.text


def test_dex_saves_for_dodging_unit_have_advantage() -> None:
    """Rules Glossary → Dodge [Action], rules/SRD_CC_v5.2.pdf: Advantage on Dex saves."""
    session = _bare_session()
    # Cleric will cast Sacred Flame (DEX save) at an AI target that is dodging
    cleric = _hero("cleric-1", "Cleric", "cleric", (5, 5), "N")
    goblin = _goblin("spear-1", 5, 3)
    # Give goblin dodge condition
    goblin.conditions.append("dodge")
    goblin.timed_conditions["dodge"] = 1
    session.units = {cleric.id: cleric, goblin.id: goblin}

    session.apply(SelectAction(unit_id="cleric-1"))
    session.apply(ArmAction(unit_id="cleric-1", action_id="sacred_flame"))
    session.apply(
        CastAction(
            unit_id="cleric-1",
            ability_id="sacred_flame",
            target_id="spear-1",
        )
    )

    save_logs = [e for e in session.combat_log if e.kind == "save"]
    assert len(save_logs) == 1
    assert "Advantage" in save_logs[0].text


def test_dodge_expires_at_start_of_next_turn() -> None:
    """Rules Glossary → Dodge [Action]: lasts until the start of your next turn."""
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (0, 14), "N")
    goblin = _goblin("spear-1", 14, 0)
    session.units = {fighter.id: fighter, goblin.id: goblin}

    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(DodgeAction(unit_id="fighter-1"))
    hero = session.units["fighter-1"]
    assert "dodge" in hero.conditions

    # End player turn
    session.apply(EndTurnAction())
    # Settle AI moves
    while session._pending is not None:
        if session._pending.kind == "combat":
            session.apply(SettleCombatAction())
        else:
            session.apply(SettleMoveAction())

    # Player turn starts again
    assert session.active_side == "player"
    hero_refreshed = session.units["fighter-1"]
    assert "dodge" not in hero_refreshed.conditions
    assert is_dodging(hero_refreshed) is False
    assert hero_refreshed.action_available is True


def test_dodge_benefit_lost_when_speed_is_zero_or_incapacitated() -> None:
    """Rules Glossary → Dodge [Action]: lose benefits if Incapacitated or Speed is 0."""
    hero = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    hero.conditions.append("dodge")
    assert is_dodging(hero) is True

    # Speed 0 via restrained
    hero.conditions.append("restrained")
    assert is_dodging(hero) is False

    hero.conditions.remove("restrained")
    assert is_dodging(hero) is True

    # Incapacitated
    hero.conditions.append("incapacitated")
    assert is_dodging(hero) is False

    hero.conditions.remove("incapacitated")
    assert is_dodging(hero) is True

    # Downed (0 HP)
    hero.hp = 0
    hero.conditions.append("downed")
    assert is_dodging(hero) is False


def test_cannot_dodge_when_speed_zero_or_already_spent() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    session.units = {fighter.id: fighter}
    session.apply(SelectAction(unit_id="fighter-1"))

    # Restrained hero cannot take Dodge action
    fighter.conditions.append("restrained")
    with pytest.raises(ValueError, match="Cannot Dodge when Speed is 0"):
        session.apply(DodgeAction(unit_id="fighter-1"))

    fighter.conditions.remove("restrained")
    # Take Dodge successfully
    session.apply(DodgeAction(unit_id="fighter-1"))

    # Taking Dodge again raises error (action spent / already dodging)
    with pytest.raises(ValueError, match=r"(Already Dodging|already used your Action)"):
        session.apply(DodgeAction(unit_id="fighter-1"))


def test_dodge_preserves_remaining_movement() -> None:
    session = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    session.units = {fighter.id: fighter}
    session.apply(SelectAction(unit_id="fighter-1"))

    # Fighter starts with 6 squares of movement
    assert fighter.movement_remaining == 6.0
    # Walk 2 tiles forward
    from models import Vec2
    state = session.apply(MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=3)))
    state = session.apply(SettleMoveAction())
    hero = next(u for u in state.units if u.id == "fighter-1")
    assert hero.movement_remaining == 4.0

    # Dodge spends Action, NOT movement
    state = session.apply(DodgeAction(unit_id="fighter-1"))
    hero = next(u for u in state.units if u.id == "fighter-1")
    assert hero.action_available is False
    assert hero.movement_remaining == 4.0
    assert len(state.reachable_tiles) > 0

    # Walk remaining tiles
    state = session.apply(MoveAction(unit_id="fighter-1", target=Vec2(x=5, y=1)))
    state = session.apply(SettleMoveAction())
    hero = next(u for u in state.units if u.id == "fighter-1")
    assert hero.movement_remaining == 2.0
    assert is_dodging(hero) is True


def test_hit_chance_reduced_against_dodging_unit() -> None:
    attacker = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    defender = _hero("defender-1", "Defender", "fighter", (5, 4), "S")
    normal_chance = hit_chance(attacker, defender)

    defender.conditions.append("dodge")
    dodging_chance = hit_chance(attacker, defender)
    assert dodging_chance < normal_chance

    # Advantage cancels out Disadvantage
    adv_dodge_chance = hit_chance(attacker, defender, advantage=True)
    assert adv_dodge_chance == normal_chance


@pytest.mark.parametrize("rolls", [[2, 1], [20, 20, 10, 10]])
def test_ranged_spell_against_dodging_unit_has_disadvantage(rolls) -> None:
    from srd.dice import ScriptedRng
    session = _bare_session()
    # Cover a miss and a lethal critical deterministically: the log describes
    # the target's Dodge at roll time, even after death removes its conditions.
    session.rng = ScriptedRng(rolls)
    mage = _hero("mage-1", "Mage", "mage", (5, 5), "N")
    goblin = _goblin("spear-1", 5, 2)
    goblin.conditions.append("dodge")
    goblin.timed_conditions["dodge"] = 1
    session.units = {mage.id: mage, goblin.id: goblin}

    session.apply(SelectAction(unit_id="mage-1"))
    session.apply(ArmAction(unit_id="mage-1", action_id="fire_bolt"))
    session.apply(
        CastAction(
            unit_id="mage-1",
            ability_id="fire_bolt",
            target_id="spear-1",
        )
    )

    spell_logs = [e for e in session.combat_log if e.kind == "spell"]
    assert len(spell_logs) == 1
    assert spell_logs[0].disadvantage is True
    assert "target is dodging" in spell_logs[0].text


def test_non_dex_save_does_not_gain_advantage_from_dodge() -> None:
    session = _bare_session()
    bard = _hero("bard-1", "Bard", "elf_rogue", (5, 5), "N", class_kit="bard")
    goblin = _goblin("spear-1", 5, 3)
    goblin.conditions.append("dodge")
    goblin.timed_conditions["dodge"] = 1
    session.units = {bard.id: bard, goblin.id: goblin}

    session.apply(SelectAction(unit_id="bard-1"))
    session.apply(ArmAction(unit_id="bard-1", action_id="dissonant_whispers"))
    session.apply(
        CastAction(
            unit_id="bard-1",
            ability_id="dissonant_whispers",
            target_id="spear-1",
        )
    )

    save_logs = [e for e in session.combat_log if e.kind == "save"]
    assert len(save_logs) == 1
    assert "Advantage" not in save_logs[0].text


def test_place_dodge_demo() -> None:
    session = GameSession()
    session.place_dodge_demo()
    assert session.show_deployment_zone is False
    assert session.selected_unit_id == "fighter-1"
    fighter = session.units["fighter-1"]
    assert fighter.action_available is True
    actions = session._combat_actions(fighter)
    dodge_action = next((a for a in actions if a.id == "dodge"), None)
    assert dodge_action is not None
    assert dodge_action.enabled is True
