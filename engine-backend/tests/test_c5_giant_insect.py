"""TKT-73: Giant Insect (Level 4 Conjuration, Druid).

Grounded strictly in Spell Descriptions -> Giant Insect (pp. 135-136),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from combat import apply_kind_stats
from game import GameSession, _hero
from game_spells_l4_l6.giant_insect import on_damage, on_turn_start
from models import (
    CastAction,
    DecideAction,
    DecisionOption,
    PendingDecisionView,
    SelectAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import granted_ability_ids_for
from srd.dice import ScriptedRng
from srd.spell_access import eligible
from srd.spells_l4_l6.giant_insect import giant_insect_stats


def _make_druid_session(
    *,
    rolls: list[int] | None = None,
    slot4: int = 2,
    slot5: int = 1,
    slot6: int = 1,
    enemy_pos: tuple[int, int] = (7, 4),
) -> tuple[GameSession, Unit, Unit]:
    game = GameSession(rng=ScriptedRng(rolls or [15, 4, 3, 15, 4, 3, 15, 4, 3]))
    game.deployment_pending = False
    game.show_deployment_zone = False
    druid = _hero("druid-1", "Sylvia", "woodland_druid", (4, 6), "N", class_kit="druid")
    druid.class_level = 11
    druid.proficiency_bonus = 4
    druid.wisdom = 18  # +4 mod -> spell atk +8, DC 16
    druid.spellcasting_ability = "WIS"
    druid.spell_slots_4 = slot4
    druid.spell_slots_4_max = max(slot4, 1)
    druid.spell_slots_5 = slot5
    druid.spell_slots_5_max = max(slot5, 1)
    druid.spell_slots_6 = slot6
    druid.spell_slots_6_max = max(slot6, 1)
    druid.granted_abilities = [*druid.granted_abilities, "giant_insect"]
    druid.action_available = True
    druid.bonus_available = True

    enemy = apply_kind_stats(
        Unit(
            id="goblin-1",
            name="Goblin",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=enemy_pos[0], y=enemy_pos[1], z=0),
            facing="S",
        )
    )
    enemy.hp = enemy.hp_max = 80
    enemy.armor_class = 12
    game.units = {druid.id: druid, enemy.id: enemy}
    game.active_side = "player"
    game.initiative_order = [druid.id, enemy.id]
    game.initiative_counts = {druid.id: 16, enemy.id: 10}
    game.initiative_rolls = {druid.id: [14], enemy.id: [8]}
    game.active_unit_id = druid.id
    game.apply(SelectAction(unit_id=druid.id))
    return game, druid, enemy


def _cast_giant_insect(game: GameSession, druid: Unit, form: str, *, aim: Vec2, slot_level: int = 4) -> Unit:
    state = game.apply(
        CastAction(
            unit_id=druid.id,
            ability_id="giant_insect",
            target=aim,
            slot_level=slot_level,
            confirm=True,
        )
    )
    assert state.pending_decision is not None
    assert {opt.id for opt in state.pending_decision.options} >= {"centipede", "spider", "wasp"}
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id=form))
    insect = game.units[f"giant_insect_{druid.id}"]
    return insect


# ---------------------------------------------------------------------------
# AC1: Three forms, named stat block, legal placement & upcast scaling
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "form,slot_level,expected_ac,expected_hp,expected_attacks,expected_fly,expected_special",
    [
        ("centipede", 4, 15, 30, 2, 0, "giant_insect_venomous_spew"),
        ("spider", 5, 16, 40, 2, 0, "giant_insect_web_bolt"),
        ("wasp", 6, 17, 50, 3, 40, None),
    ],
)
def test_giant_insect_three_forms_stat_block_and_upcast_scaling(
    form, slot_level, expected_ac, expected_hp, expected_attacks, expected_fly, expected_special
):
    """Giant Insect (pp. 135-136): Centipede, Spider, Wasp stat blocks & upcast scaling."""
    assert giant_insect_stats(slot_level) == {
        "slot_level": slot_level,
        "ac": expected_ac,
        "hp_max": expected_hp,
        "attacks": expected_attacks,
        "damage_bonus": 3 + slot_level,
    }
    game, druid, _enemy = _make_druid_session()
    insect = _cast_giant_insect(game, druid, form, aim=Vec2(x=5, y=5), slot_level=slot_level)

    assert insect.size == "large"
    assert (insect.footprint_w, insect.footprint_h) == (2, 2)
    assert insect.creature_type == "beast"
    assert insect.armor_class == expected_ac
    assert insect.hp == insect.hp_max == expected_hp
    assert (insect.strength, insect.dexterity, insect.constitution) == (17, 13, 15)
    assert (insect.intelligence, insect.wisdom, insect.charisma) == (4, 14, 3)
    assert insect.speed_feet == 40
    assert insect.darkvision_feet == 60
    assert insect.proficiency_bonus == druid.proficiency_bonus
    meta = insect.spell_modifiers["giant_insect_meta"]
    assert meta["form"] == form
    assert meta["attacks"] == expected_attacks
    assert meta["climb_speed_feet"] == 40
    assert meta["fly_speed_feet"] == expected_fly
    assert "giant_insect_poison_jab" in insect.granted_abilities
    if expected_special:
        assert expected_special in insect.granted_abilities
    else:
        assert "giant_insect_web_bolt" not in insect.granted_abilities
        assert "giant_insect_venomous_spew" not in insect.granted_abilities
        assert "flying_capable" in insect.conditions


def test_giant_insect_form_specific_actions_poison_jab_web_bolt_venomous_spew():
    """Giant Insect (p. 136): Poison Jab, Web Bolt (Spider), Venomous Spew (Centipede)."""
    # 1. Centipede at slot 4: Poison Jab (2 attacks: 1d6+7 Piercing + 1d4 Poison) + Venomous Spew (Bonus, CON save).
    # Rolls: atk1 d20=15, pierce=4, poison=3 -> 14; atk2 d20=15, pierce=2, poison=1 -> 10; spew CON save d20=2 -> fail.
    game, druid, enemy = _make_druid_session(rolls=[15, 4, 3, 15, 2, 1, 2], enemy_pos=(7, 5))
    centipede = _cast_giant_insect(game, druid, "centipede", aim=Vec2(x=5, y=5), slot_level=4)
    enemy = game.units[enemy.id]
    game.active_unit_id = centipede.id
    game.apply(SelectAction(unit_id=centipede.id))
    game.apply(CastAction(unit_id=centipede.id, ability_id="giant_insect_poison_jab", target_id=enemy.id))
    enemy = game.units[enemy.id]
    assert enemy.hp == 80 - (4 + 7 + 3) - (2 + 7 + 1)

    # Centipede cannot use Spider's Web Bolt.
    with pytest.raises(ValueError, match="Spider|not available"):
        centipede = game.units[centipede.id]
        centipede.action_available = True
        game.apply(CastAction(unit_id=centipede.id, ability_id="giant_insect_web_bolt", target_id=enemy.id))

    # Centipede Bonus Action: Venomous Spew -> Poisoned until start of insect's next turn.
    game.apply(CastAction(unit_id=centipede.id, ability_id="giant_insect_venomous_spew", target_id=enemy.id))
    enemy = game.units[enemy.id]
    centipede = game.units[centipede.id]
    assert "poisoned" in enemy.conditions
    assert centipede.bonus_available is False
    # Start of centipede's next turn clears Venomous Spew Poisoned.
    on_turn_start(game, centipede)
    assert "poisoned" not in enemy.conditions

    # 2. Spider at slot 6: Web Bolt (3 attacks: 1d10+9 Bludgeoning, Speed=0 until insect's next turn).
    game2, druid2, enemy2 = _make_druid_session(rolls=[15, 5, 15, 6, 15, 4], enemy_pos=(11, 5))
    spider = _cast_giant_insect(game2, druid2, "spider", aim=Vec2(x=5, y=5), slot_level=6)
    enemy2 = game2.units[enemy2.id]
    game2.active_unit_id = spider.id
    game2.apply(SelectAction(unit_id=spider.id))
    game2.apply(CastAction(unit_id=spider.id, ability_id="giant_insect_web_bolt", target_id=enemy2.id))
    enemy2 = game2.units[enemy2.id]
    spider = game2.units[spider.id]
    assert enemy2.hp == 80 - (5 + 9) - (6 + 9) - (4 + 9)
    assert enemy2.movement_remaining == 0.0
    assert "web_bolt_pinned" in enemy2.conditions
    # Enemy turn start keeps Speed=0 while pinned; Spider next turn start clears it.
    enemy2.movement_remaining = 6.0
    on_turn_start(game2, enemy2)
    assert enemy2.movement_remaining == 0.0
    on_turn_start(game2, spider)
    assert "web_bolt_pinned" not in enemy2.conditions


# ---------------------------------------------------------------------------
# AC2: Turn order, verbal command, default Dodge/avoid, cleanup on death/Conc
# ---------------------------------------------------------------------------


def test_giant_insect_initiative_command_and_default_dodge_avoid_danger():
    """Giant Insect (p. 135): shared Initiative after caster, verbal command, default Dodge."""
    game, druid, enemy = _make_druid_session(enemy_pos=(7, 5))
    wasp = _cast_giant_insect(game, druid, "wasp", aim=Vec2(x=5, y=5), slot_level=4)
    druid = game.units[druid.id]

    # Shares caster's Initiative count, immediately after caster in initiative_order.
    assert game.initiative_order == [druid.id, wasp.id, enemy.id]
    assert game.initiative_counts[wasp.id] == game.initiative_counts[druid.id]
    assert "giant_insect_command" in granted_ability_ids_for(druid)

    # 1. Uncommanded turn start: takes canonical Dodge (timed_conditions['dodge']=1) and moves away.
    from combat import _attack_roll_flags, is_dodging

    start_pos = (wasp.position.x, wasp.position.y)
    on_turn_start(game, wasp)
    assert "dodge" in wasp.conditions
    assert "dodging" not in wasp.conditions
    assert wasp.timed_conditions.get("dodge") == 1
    assert is_dodging(wasp) is True
    assert wasp.action_available is False
    # Incoming attack against the dodging insect has Disadvantage (combat.py:288).
    _adv, dis = _attack_roll_flags(
        enemy,
        wasp,
        list(game.units.values()),
        kind="melee",
        strength_attack=True,
        shillelagh_on=False,
        advantage=False,
        extra_disadvantage=False,
        botanical_context=None,
    )
    assert dis is True
    end_pos = (wasp.position.x, wasp.position.y)
    assert end_pos != start_pos

    # Timed condition expires at the start of the insect's next turn.
    game._tick_timed_conditions("player", unit_id=wasp.id)
    assert "dodge" not in wasp.conditions
    assert is_dodging(wasp) is False

    # 2. Verbal command (no action required by caster): directs attack so insect keeps its Action.
    druid.action_available = False
    wasp.action_available = True
    st = game.apply(CastAction(unit_id=druid.id, ability_id="giant_insect_command"))
    assert st.pending_decision is not None
    game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="attack"))
    wasp = game.units[wasp.id]
    on_turn_start(game, wasp)
    assert "dodge" not in wasp.conditions
    assert is_dodging(wasp) is False
    assert wasp.action_available is True


def test_giant_insect_cleanup_on_death_and_lost_concentration():
    """Giant Insect (p. 135): disappears on 0 HP or lost Concentration, clearing pending actions."""
    # 1. Death at 0 HP removes unit, initiative entry, and pending decision.
    game, druid, _enemy = _make_druid_session()
    insect = _cast_giant_insect(game, druid, "centipede", aim=Vec2(x=5, y=5), slot_level=4)
    game.pending_decision = PendingDecisionView(
        id=99, unit_id=insect.id, label="Pending", detail="Pending", options=[DecisionOption(id="ok", label="OK")]
    )
    game.selected_unit_id = insect.id
    insect.hp = 0
    insect.dead = True
    on_damage(game, insect, 35)
    assert insect.id not in game.units
    assert insect.id not in game.initiative_order
    assert game.pending_decision is None
    assert game.selected_unit_id is None

    # 2. Lost Concentration removes summon and clears caster metadata.
    game2, druid2, _enemy2 = _make_druid_session()
    insect2 = _cast_giant_insect(game2, druid2, "spider", aim=Vec2(x=5, y=5), slot_level=4)
    druid2 = game2.units[druid2.id]
    assert insect2.id in game2.units
    game2._end_concentration(druid2.id)
    assert insect2.id not in game2.units
    assert insect2.id not in game2.initiative_order
    assert "giant_insect" not in druid2.spell_modifiers


# ---------------------------------------------------------------------------
# AC3: Eligible Druid access, cost, rejection & cancellation without spend
# ---------------------------------------------------------------------------


def test_giant_insect_eligible_druid_access_placement_cost_rejection_and_cancel(monkeypatch):
    """Giant Insect (p. 135): Druid L7+ access, 4th-level slot cost, reject/cancel zero spend."""
    from srd import spell_access
    from srd.spells_l4_l6.giant_insect import CLASS_LIST_ENTRIES

    monkeypatch.setitem(spell_access.SPELLS, "giant_insect", CLASS_LIST_ENTRIES["giant_insect"])
    assert "giant_insect" in eligible("druid", 7)
    assert "giant_insect" not in eligible("druid", 6)
    assert "giant_insect" not in eligible("wizard", 7)
    assert "giant_insect" not in eligible("cleric", 7)

    game, druid, enemy = _make_druid_session(slot4=1, slot5=0, slot6=0, enemy_pos=(6, 6))
    # 1. Occupied 2x2 space (overlaps enemy at 6,6) rejects before spending Action or slot.
    with pytest.raises(ValueError, match="clear path|occupied|beyond 60 feet|Cannot"):
        game.apply(CastAction(unit_id=druid.id, ability_id="giant_insect", target=Vec2(x=5, y=5), slot_level=4, confirm=True))
    assert druid.action_available is True
    assert druid.spell_slots_4 == 1
    assert not druid.concentrating_ability

    # 2. Cancel at form selection ("skip") spends nothing.
    st = game.apply(CastAction(unit_id=druid.id, ability_id="giant_insect", target=Vec2(x=1, y=5), slot_level=4, confirm=True))
    assert st.pending_decision is not None
    game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="skip"))
    assert druid.action_available is True
    assert druid.spell_slots_4 == 1
    assert not druid.concentrating_ability
    assert f"giant_insect_{druid.id}" not in game.units

    # 3. Successful cast spends Action and 1 4th-level slot.
    _cast_giant_insect(game, druid, "wasp", aim=Vec2(x=1, y=5), slot_level=4)
    druid = game.units[druid.id]
    assert druid.action_available is False
    assert druid.spell_slots_4 == 0
    assert druid.concentrating_ability == "giant_insect"
