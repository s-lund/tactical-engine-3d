"""Conjure Elemental (Level 5 Conjuration, Druid, Wizard) — SRD 5.2 verification tests.

Canonical source: Spell Descriptions → Conjure Elemental (p. 118),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from game_spells_l4_l6.conjure_elemental import (
    on_end_concentration,
    on_turn_start,
    on_unit_moved,
    resolve_conjure_elemental,
    trigger_elemental_on_creature,
)
from models import Vec2
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import L4_L6_SPELLS
from srd.spells_l4_l6.conjure_elemental import (
    CLASS_LIST_ENTRIES,
    ELEMENT_DAMAGE_TYPE,
    SPELL_SPEC,
    initial_damage_dice,
    repeat_damage_dice,
)
from test_status_spells import battle


def _druid_battle(rolls=None):
    game, hero, enemy = battle(rolls or [1, 5, 5, 5, 5, 5, 5, 5, 5, 5] * 20)
    hero.class_kit = "druid"
    hero.class_level = 9
    hero.proficiency_bonus = 4
    hero.wisdom = 18  # +4 mod -> DC 16
    hero.spellcasting_ability = "wisdom"
    hero.spell_slots_5 = hero.spell_slots_5_max = 1
    hero.spell_slots_6 = hero.spell_slots_6_max = 1
    hero.granted_abilities = [*hero.granted_abilities, "conjure_elemental"]
    enemy.hp = enemy.hp_max = 150
    enemy.dexterity = 10
    enemy.position.x, enemy.position.y = 7, 5
    hero.position.x, hero.position.y = 7, 9
    return game, hero, enemy


def test_conjure_elemental_metadata_elements_and_matrix_structure():
    """Verify auto-discovered Spec, Druid/Wizard access, element-to-damage mapping, and matrix row."""
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "conjure_elemental"
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "conjuration"
    assert SPELL_SPEC.srd_page == 118
    assert CLASS_LIST_ENTRIES["conjure_elemental"]["classes"] == ["druid", "wizard"]
    assert ELEMENT_DAMAGE_TYPE == {
        "air": "lightning",
        "earth": "thunder",
        "fire": "fire",
        "water": "cold",
    }
    assert initial_damage_dice(5) == 8 and initial_damage_dice(6) == 9
    assert repeat_damage_dice(5) == 4 and repeat_damage_dice(6) == 5
    assert "conjure_elemental" in L4_L6_SPELLS
    assert "conjure_elemental" in ABILITIES
    rows = load_rows()
    assert rows["conjure_elemental"]["status"] == "implemented"
    assert validate_structure(load_facts(), rows) == []


@pytest.mark.parametrize("element,dtype", [
    ("air", "lightning"),
    ("earth", "thunder"),
    ("fire", "fire"),
    ("water", "cold"),
])
def test_entry_and_turn_start_triggers_save_outcomes_and_upcasting(element, dtype):
    """TKT-84 AC1: each element uses its damage type; entry & turn-start triggers, pass/fail saves, L6 upcast."""
    # Successful save -> 0 damage and NOT Restrained.
    game, hero, enemy = _druid_battle([20] * 20)
    resolve_conjure_elemental(
        game, hero, ABILITIES["conjure_elemental"],
        target_tile=Vec2(x=5, y=5), element=element, slot_level=5,
    )
    assert hero.spell_slots_5 == 0 and not hero.action_available
    on_turn_start(game, enemy)  # Within 5 ft of spirit at (5,5)-(6,6)
    assert enemy.hp == 150 and "restrained" not in enemy.conditions

    # Failed save on entry at L6 -> 9d8 damage of `dtype` and Restrained!
    game, hero, enemy = _druid_battle([1, 4, 4, 4, 4, 4, 4, 4, 4, 4] * 10)
    resolve_conjure_elemental(
        game, hero, ABILITIES["conjure_elemental"],
        target_tile=Vec2(x=5, y=5), element=element, slot_level=6,
    )
    assert hero.spell_slots_6 == 0 and hero.spell_slots_5 == 1
    enemy.position.x, enemy.position.y = 5, 5  # Enters spirit space
    on_unit_moved(game, enemy)
    assert enemy.hp == 150 - 36  # 9 * 4 = 36
    assert "restrained" in enemy.conditions
    assert hero.spell_modifiers["conjure_elemental"]["damage_type"] == dtype


def test_one_restrained_at_a_time_repeat_damage_release_and_cleanup():
    """TKT-84 AC2: at most one Restrained creature, repeat 4d8 damage on fail, release on success, cleanup on end."""
    game, hero, enemy = _druid_battle([1, 5, 5, 5, 5, 5, 5, 5, 5] * 10)
    second = enemy.model_copy(deep=True, update={"id": "enemy2", "name": "Bandit 2"})
    second.position.x, second.position.y = 6, 4
    game.units[second.id] = second

    resolve_conjure_elemental(
        game, hero, ABILITIES["conjure_elemental"],
        target_tile=Vec2(x=5, y=5), element="fire", slot_level=5,
    )
    # First creature fails initial DEX save (8d8 = 40 Fire) and becomes Restrained.
    res1 = trigger_elemental_on_creature(game, hero, enemy, force_trigger=True)
    assert res1 is not None and res1["restrained"] and enemy.hp == 110

    # Spirit holds at most ONE creature: second creature cannot be triggered while enemy is Restrained!
    assert trigger_elemental_on_creature(game, hero, second, force_trigger=True) is None
    assert second.hp == 150 and "restrained" not in second.conditions

    # Start of enemy's turn: Restrained imposes Disadvantage on DEX saves (2 d20s: 1, 1), then 4d8 (4 * 3 = 12 Fire).
    game.rng = type(game.rng)([1, 1, 3, 3, 3, 3] * 10)
    on_turn_start(game, enemy)
    assert enemy.hp == 110 - 12 and "restrained" in enemy.conditions

    # Next turn start: succeeds repeat DEX save -> 0 damage and freed!
    game.rng = type(game.rng)([20] * 10)
    on_turn_start(game, enemy)
    assert enemy.hp == 98 and "restrained" not in enemy.conditions
    assert hero.spell_modifiers["conjure_elemental"]["restrained_target_id"] is None

    # Now that spirit is free, it CAN restrain `second`!
    game.rng = type(game.rng)([1, 2, 2, 2, 2, 2, 2, 2, 2] * 10)
    res2 = trigger_elemental_on_creature(game, hero, second, force_trigger=True)
    assert res2 is not None and res2["restrained"] and "restrained" in second.conditions

    # Ending Concentration releases `second` and removes AreaEffect + spell_modifiers.
    on_end_concentration(game, hero.id, "conjure_elemental")
    assert "conjure_elemental" not in hero.spell_modifiers
    assert "restrained" not in second.conditions
    assert not any(a.ability_id == "conjure_elemental" for a in hero.area_effects)


def test_conjure_elemental_atomic_rejections_and_optional_skip():
    """TKT-84 AC3: occupied tile, invalid element, missing slot reject atomically; optional trigger can skip."""
    game, hero, enemy = _druid_battle()
    # Occupied space rejected before Action or slot spend.
    with pytest.raises(ValueError, match="unoccupied space"):
        resolve_conjure_elemental(
            game, hero, ABILITIES["conjure_elemental"],
            target_tile=Vec2(x=enemy.position.x, y=enemy.position.y), element="fire",
        )
    assert hero.action_available and hero.spell_slots_5 == 1

    # Invalid element rejected before Action or slot spend.
    with pytest.raises(ValueError, match="Unknown elemental type"):
        resolve_conjure_elemental(
            game, hero, ABILITIES["conjure_elemental"],
            target_tile=Vec2(x=5, y=5), element="aether",
        )
    assert hero.action_available and hero.spell_slots_5 == 1

    # Missing L5+ slot rejected before Action spend.
    hero.spell_slots_5 = hero.spell_slots_6 = 0
    with pytest.raises(ValueError, match="No level 5\\+ spell slots"):
        resolve_conjure_elemental(
            game, hero, ABILITIES["conjure_elemental"],
            target_tile=Vec2(x=5, y=5), element="fire",
        )
    assert hero.action_available

    # Optional trigger skip leaves target unharmed.
    hero.spell_slots_5 = 1
    resolve_conjure_elemental(
        game, hero, ABILITIES["conjure_elemental"],
        target_tile=Vec2(x=5, y=5), element="water",
    )
    assert trigger_elemental_on_creature(game, hero, enemy, force_trigger=False) is None
    assert enemy.hp == 150 and "restrained" not in enemy.conditions


def test_conjure_elemental_live_cast_action():
    """Live CastAction + area dispatch summons the elemental spirit cleanly."""
    from models import CastAction, DecideAction

    game, hero, _enemy = _druid_battle()
    hero.spell_slots_5 = 1
    game.apply(
        CastAction(
            unit_id=hero.id,
            ability_id="conjure_elemental",
            target=Vec2(x=5, y=5),
            confirm=True,
        )
    )
    # The element prompt comes first and nothing is spent until it is answered.
    assert hero.spell_slots_5 == 1
    decision = game.to_state().pending_decision
    game.apply(DecideAction(decision_id=decision.id, option_id="water"))
    hero = game.units[hero.id]
    assert hero.spell_slots_5 == 0
    assert hero.concentrating_ability == "conjure_elemental"
    assert any(a.ability_id == "conjure_elemental" for a in hero.area_effects)


def test_conjure_elemental_damage_routes_through_hurt_temp_hp_and_concentration():
    """TKT-84 regression: elemental initial & repeat damage route through session._hurt so
    temp HP absorbs damage, Concentration saves run, and log uses correct article ('a Fire')."""
    # Rolls: DEX save=1 (fail), 8d8=[5]*8=40 Fire, Concentration CON save=2 (fail vs DC 20).
    game, hero, enemy = _druid_battle([1, 5, 5, 5, 5, 5, 5, 5, 5, 2] * 5)
    enemy.hp = enemy.hp_max = 150
    enemy.temp_hp = 20
    enemy.constitution = 10
    enemy.concentrating_ability = "bless"
    enemy.concentration_rounds_left = 10
    enemy.concentration_target_ids = [enemy.id]

    resolve_conjure_elemental(
        game, hero, ABILITIES["conjure_elemental"],
        target_tile=Vec2(x=5, y=5), element="fire", slot_level=5,
    )
    assert any("conjures a Fire Elemental Spirit" in entry.text for entry in game.combat_log)

    res = trigger_elemental_on_creature(game, hero, enemy, force_trigger=True)
    assert res is not None and res["damage"] == 40
    # 20 temp HP absorbed -> 20 remaining damage hits HP (150 - 20 = 130), and Concentration drops!
    assert enemy.temp_hp == 0
    assert enemy.hp == 130
    assert not enemy.concentrating_ability

    # Repeat turn-start damage also routes through _hurt (temp HP + Concentration save).
    enemy.temp_hp = 10
    enemy.concentrating_ability = "bless"
    enemy.concentration_rounds_left = 10
    enemy.concentration_target_ids = [enemy.id]
    # Restrained -> Disadvantage on DEX save (1, 1), 4d8=[4]*4=16 Fire, CON save=2 (fail).
    game.rng = type(game.rng)([1, 1, 4, 4, 4, 4, 2] * 5)
    on_turn_start(game, enemy)
    assert enemy.temp_hp == 0
    assert enemy.hp == 124
    assert not enemy.concentrating_ability
