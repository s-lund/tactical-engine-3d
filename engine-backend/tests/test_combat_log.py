"""Combat log is backend-owned. Visualizer paints `text`; no IR unit ids."""

from __future__ import annotations

from combat import apply_kind_stats
from combat_log import format_attack_line
from game import GameSession, _hero
from models import (
    AttackAction,
    CastAction,
    EndTurnAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec3,
)
from srd.dice import ScriptedRng
import pytest


@pytest.mark.parametrize("ability_id,die,count,extra", [
    ("second_wind", 10, 1, 1),
    ("healing_word", 4, 2, 3),
    ("cure_wounds", 8, 2, 3),
    ("potion_healing", 4, 2, 2),
])
def test_heal_log_uses_the_resolved_die(ability_id, die, count, extra):
    # Exercise the resolver, not just the formatter: healing dice already come
    # from the existing catalog dispatch. This regression changes no rules.
    from srd.abilities import ABILITIES
    session = _bare([die] * count)
    hero = session.units['fighter-1']
    hero.hp, hero.hp_max = 1, 100
    hero.granted_abilities = [ability_id]
    hero.feature_uses.update(second_wind=2, potion_healing=1)
    hero.spell_slots_1 = 2
    if ability_id in {'healing_word', 'cure_wounds'}:
        hero.class_kit = 'cleric'
        hero.spellcasting_ability = 'wisdom'
        hero.wisdom = 16
    session._resolve_ability(hero, ABILITIES[ability_id], [hero])
    heal = next(row for row in session.combat_log if row.kind == 'heal')
    assert f'{count}d{die}' in heal.text
    assert heal.heal == count * die + extra


def test_capped_heal_log_distinguishes_roll_from_hit_points_restored():
    from srd.abilities import ABILITIES
    session = _bare([9])
    hero = session.units['fighter-1']
    hero.hp = hero.hp_max - 3
    session._resolve_ability(hero, ABILITIES['second_wind'], [hero])
    heal = next(row for row in session.combat_log if row.kind == 'heal')
    assert '1d10+1 = 9+1 = 10 rolled; 3 HP restored' in heal.text
    assert heal.heal == 3 and hero.hp == hero.hp_max


def _bare(rolls: list[int] | None = None) -> GameSession:
    session = GameSession(rng=ScriptedRng(rolls or [15, 4, 4, 4, 4]))
    session.show_deployment_zone = False
    session.deployment_zone = frozenset()
    session._reachable = {}
    session._pending = None
    session._playback_queue = []
    session.selected_unit_id = None
    session.active_side = "player"
    session.clear_combat_log()
    return session


def _goblin(
    unit_id: str, kind: str, x: int, y: int, *, name: str | None = None
) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=name or "Goblin spear",
            kind=kind,  # type: ignore[arg-type]
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )


def _texts(session: GameSession) -> list[str]:
    return [item.text for item in session.combat_log]


def _kinds(session: GameSession) -> list[str]:
    return [item.kind for item in session.combat_log]


def test_attack_line_shows_kept_die_bonus_parts_and_disadvantage() -> None:
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    bandit = apply_kind_stats(
        Unit(
            id="bandit-1",
            name="Bandit",
            kind="bandit_short_sword",
            controller="ai",
            position=Vec3(x=6, y=12, z=0),
        )
    )
    kind, text = format_attack_line(
        mage,
        bandit,
        d20=8,
        d20_other=14,
        attack_bonus=5,
        d20_total=13,
        target_ac=12,
        hit=True,
        critical=False,
        disadvantage=True,
        disadvantage_reason="enemy within 5 ft",
    )
    assert kind == "spell"
    assert text == (
        "Mage casts Fire Bolt at Bandit — hit\n"
        "2d20 8/14 keep 8 +5 (INT +3, PB +2) = 13 vs AC 12"
        " · Disadvantage (enemy within 5 ft)"
    )
    assert "-5" not in text
    assert "at Disadvantage" not in text


def test_attack_hit_logs_roll_and_damage() -> None:
    session = _bare([15, 4, 5, 1, 1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    goblin.hp = 40
    goblin.hp_max = 40
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    state = session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    assert _kinds(session) == ["attack", "damage"]
    attack, damage = session.combat_log
    assert attack.actor == "Fighter"
    assert attack.target == "Goblin spear"
    assert attack.d20 == 15
    assert attack.attack_bonus == 5
    assert attack.d20_total == 20
    assert attack.target_ac == 15
    assert attack.hit is True
    assert attack.text == (
        "Fighter attacks Goblin spear with Greatsword — hit\n"
        "d20 15 +5 (STR +3, PB +2) = 20 vs AC 15"
    )
    assert damage.damage == 4 + 5 + 3
    assert damage.damage_faces == [4, 5]
    assert "Greatsword 2d6+3 = 4+5+3 = 12 slashing" in damage.text
    assert state.combat_log == session.to_state().combat_log
    joined = " ".join(_texts(session))
    assert "fighter-1" not in joined
    assert "spear-1" not in joined


def test_attack_miss_logs_roll_without_damage() -> None:
    session = _bare([1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    assert _kinds(session) == ["attack"]
    line = session.combat_log[0]
    assert line.hit is False
    assert line.text == (
        "Fighter attacks Goblin spear with Greatsword — miss\n"
        "d20 1 +5 (STR +3, PB +2) = 6 vs AC 15 · natural 1"
    )


def test_spell_logs_cast_line() -> None:
    session = _bare([15, 7])
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    goblin = _goblin("spear-1", "goblin_spear", 7, 10)
    goblin.hp = 40
    session.units = {mage.id: mage, goblin.id: goblin}
    session.apply(SelectAction(unit_id="mage-1"))
    session.apply(
        CastAction(unit_id="mage-1", ability_id="fire_bolt", target_id="spear-1")
    )
    assert session.combat_log[0].kind == "spell"
    assert session.combat_log[0].text == (
        "Mage casts Fire Bolt at Goblin spear — hit\n"
        "d20 15 +5 (INT +3, PB +2) = 20 vs AC 15"
    )
    assert session.combat_log[1].kind == "damage"
    assert "Fire Bolt 1d10 = 7 fire" in session.combat_log[1].text


def test_downed_logs_when_hp_hits_zero() -> None:
    session = _bare([15, 4, 5, 1, 1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    goblin.hp = 4
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    assert "downed" in _kinds(session)
    downed = next(item for item in session.combat_log if item.kind == "downed")
    assert downed.text == "Goblin spear is down"
    assert "spear-1" not in downed.text


def test_end_turn_logs_and_enemy_attack() -> None:
    session = _bare([5])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4, name="Goblin spear")
    session.units = {fighter.id: fighter, goblin.id: goblin}
    state = session.apply(EndTurnAction())
    assert state.combat_log[0].kind == "end_turn"
    assert state.combat_log[0].text == "End Turn"
    enemy = next(item for item in state.combat_log if item.kind == "attack")
    assert enemy.actor == "Goblin spear"
    assert enemy.target == "Fighter"
    assert "Goblin spear attacks Fighter" in enemy.text
    assert "+4 (DEX +2, PB +2)" in enemy.text
    assert "spear-1" not in enemy.text


def test_init_clears_combat_log() -> None:
    session = _bare([1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    assert session.combat_log
    session.reset()
    assert session.combat_log == []
    assert session.to_state().combat_log == []


def test_clear_arena_keeps_log_until_new_encounter() -> None:
    session = _bare([1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    kept = list(session.combat_log)
    session.clear_arena()
    assert session.combat_log == kept
    session.clear_combat_log()
    assert session.combat_log == []


def test_move_does_not_append_combat_log() -> None:
    session = _bare()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    session.units = {fighter.id: fighter}
    state = session.apply(SelectAction(unit_id="fighter-1"))
    dest = state.reachable_tiles[0]
    session.apply(MoveAction(unit_id="fighter-1", target=dest))
    assert session.combat_log == []
    session.apply(SettleMoveAction())
    assert session.combat_log == []


def test_log_survives_in_session_to_state() -> None:
    session = _bare([1])
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "N")
    goblin = _goblin("spear-1", "goblin_spear", 5, 4)
    session.units = {fighter.id: fighter, goblin.id: goblin}
    session.apply(SelectAction(unit_id="fighter-1"))
    session.apply(AttackAction(unit_id="fighter-1", target_id="spear-1"))
    session.apply(SettleCombatAction())
    later = session.to_state()
    assert later.combat_log
    assert later.combat_log[0].kind == "attack"
    session.apply(SelectAction(unit_id="fighter-1"))
    assert session.to_state().combat_log[0].text == later.combat_log[0].text
