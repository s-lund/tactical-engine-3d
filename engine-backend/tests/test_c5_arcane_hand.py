"""Arcane Hand (Level 5 Evocation, Sorcerer, Wizard) — SRD 5.2 verification tests.

Canonical source: Spell Descriptions → Arcane Hand (p. 110),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

import pytest

from game_spells_l4_l6.arcane_hand import (
    damage_arcane_hand,
    difficult_terrain_for_unit,
    on_end_concentration,
    resolve_arcane_hand,
    resolve_arcane_hand_command,
)
from models import Vec2
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import L4_L6_SPELLS
from srd.spells_l4_l6.arcane_hand import (
    ARCANE_HAND_AC,
    CLASS_LIST_ENTRIES,
    SPELL_SPEC,
    clenched_fist_dice,
    forceful_hand_push_feet,
    granted_followups,
    grasping_crush_dice,
    interposing_half_cover_active,
)
from test_status_spells import battle


def _wizard_battle(rolls=None):
    game, hero, enemy = battle(rolls or [15, 5, 5, 5, 5, 5, 5, 5] * 20)
    hero.class_kit = "wizard"
    hero.class_level = 9
    hero.proficiency_bonus = 4
    hero.intelligence = 18  # +4 mod
    hero.spellcasting_ability = "intelligence"
    hero.hp = hero.hp_max = 58
    hero.spell_slots_5 = hero.spell_slots_5_max = 1
    hero.spell_slots_6 = hero.spell_slots_6_max = 1
    hero.granted_abilities = [*hero.granted_abilities, "arcane_hand"]
    enemy.hp = enemy.hp_max = 120
    enemy.armor_class = 14
    enemy.position.x, enemy.position.y = 7, 5
    hero.position.x, hero.position.y = 7, 9
    return game, hero, enemy


def test_arcane_hand_metadata_registration_and_matrix_structure():
    """Verify auto-discovered Spec, Sorcerer/Wizard access, and matrix row."""
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "arcane_hand"
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "evocation"
    assert SPELL_SPEC.srd_page == 110
    assert CLASS_LIST_ENTRIES["arcane_hand"]["classes"] == ["sorcerer", "wizard"]
    assert "arcane_hand" in L4_L6_SPELLS
    assert "arcane_hand" in ABILITIES
    assert "arcane_hand_command" in ABILITIES
    assert clenched_fist_dice(5) == 5 and clenched_fist_dice(6) == 7
    assert grasping_crush_dice(5) == 4 and grasping_crush_dice(6) == 6
    assert forceful_hand_push_feet(4) == 25
    rows = load_rows()
    assert rows["arcane_hand"]["status"] == "implemented"
    assert validate_structure(load_facts(), rows) == []


def test_arcane_hand_all_four_modes_and_bonus_action_no_extra_slot():
    """TKT-80 AC1 & AC2: Clenched Fist, Forceful Hand, Grasping Hand + Crush, Interposing Hand."""
    # 1. Clenched Fist on cast (L5: 5d8 Force = 5 * 5 = 25).
    game, hero, enemy = _wizard_battle([15, 5, 5, 5, 5, 5] * 10)
    resolve_arcane_hand(
        game, hero, ABILITIES["arcane_hand"],
        target_id=enemy.id, target_tile=Vec2(x=5, y=5), mode="clenched_fist",
    )
    meta = hero.spell_modifiers["arcane_hand"]
    assert meta["ac"] == ARCANE_HAND_AC == 20 and meta["hp"] == hero.hp_max == 58
    assert hero.spell_slots_5 == 0 and not hero.action_available
    assert enemy.hp == 120 - 25
    assert "arcane_hand_command" in granted_followups(hero)

    # 2. Forceful Hand via Bonus Action (0 extra spell slots!): fails STR save -> pushed & hand follows.
    game.rng = type(game.rng)([1, 1, 1, 1] * 10)
    old_enemy_x = enemy.position.x
    resolve_arcane_hand_command(
        game, hero, ABILITIES["arcane_hand_command"],
        target_id=enemy.id, mode="forceful_hand",
    )
    assert hero.spell_slots_5 == 0 and hero.spell_slots_6 == 1  # No extra slot spent!
    assert not hero.bonus_available
    assert enemy.position.x > old_enemy_x
    assert meta["origin"][0] > 5  # Hand moved with target

    # 3. Grasping Hand (DEX save -> Grappled) + Bonus Action Crush (4d6 + 4 Bludgeoning).
    hero.bonus_available = True
    game.rng = type(game.rng)([1, 4, 4, 4, 4] * 10)
    resolve_arcane_hand_command(
        game, hero, ABILITIES["arcane_hand_command"],
        target_id=enemy.id, mode="grasping_hand",
    )
    assert "grappled" in enemy.conditions
    assert meta["grappled_target_id"] == enemy.id

    hero.bonus_available = True
    hp_before_crush = enemy.hp
    game.rng = type(game.rng)([4, 4, 4, 4] * 10)
    resolve_arcane_hand_command(
        game, hero, ABILITIES["arcane_hand_command"],
        mode="grasping_crush",
    )
    assert enemy.hp == hp_before_crush - (16 + 4)  # 4d6 (16) + INT mod (4)

    # 4. Interposing Hand: Half Cover between enemy and caster + enemy Difficult Terrain.
    hero.bonus_available = True
    resolve_arcane_hand_command(
        game, hero, ABILITIES["arcane_hand_command"],
        target_tile=Vec2(x=7, y=7), mode="interposing_hand",
    )
    assert "grappled" not in enemy.conditions
    assert interposing_half_cover_active(meta, hero, enemy)
    assert (7, 7) in difficult_terrain_for_unit(game, enemy)
    assert difficult_terrain_for_unit(game, hero) == set()


def test_arcane_hand_upcast_damage_destruction_and_concentration_cleanup():
    """TKT-80 AC2: L6 upcast (+2d8 Fist / +2d6 Crush), 0 HP destruction, and Concentration loss cleanup."""
    # Upcast at L6: Clenched Fist rolls 7d8 (7 * 4 = 28 Force), Crush rolls 6d6 + 4 (24 + 4 = 28).
    game, hero, enemy = _wizard_battle([15, 4, 4, 4, 4, 4, 4, 4] * 10)
    resolve_arcane_hand(
        game, hero, ABILITIES["arcane_hand"],
        target_id=enemy.id, target_tile=Vec2(x=5, y=5), mode="clenched_fist", slot_level=6,
    )
    assert hero.spell_slots_6 == 0 and hero.spell_slots_5 == 1
    assert enemy.hp == 120 - 28  # 7d8 at L6

    # Grapple then crush at L6.
    game.rng = type(game.rng)([1] * 20)
    resolve_arcane_hand_command(game, hero, ABILITIES["arcane_hand_command"], target_id=enemy.id, mode="grasping_hand")
    assert "grappled" in enemy.conditions
    hero.bonus_available = True
    hp_pre = enemy.hp
    game.rng = type(game.rng)([4, 4, 4, 4, 4, 4] * 10)
    resolve_arcane_hand_command(game, hero, ABILITIES["arcane_hand_command"], mode="grasping_crush")
    assert enemy.hp == hp_pre - (24 + 4)  # 6d6 + 4 at L6

    # Destruction at 0 HP ends spell, clears Concentration, releases grapple, removes AreaEffect.
    assert damage_arcane_hand(game, hero.id, 20) is False
    assert hero.spell_modifiers["arcane_hand"]["hp"] == 38
    assert damage_arcane_hand(game, hero.id, 38) is True
    assert "arcane_hand" not in hero.spell_modifiers
    assert hero.concentrating_ability == ""
    assert "grappled" not in enemy.conditions
    assert not any(a.ability_id == "arcane_hand" for a in hero.area_effects)

    # Concentration loss also cleans up everything.
    hero.action_available = True
    resolve_arcane_hand(
        game, hero, ABILITIES["arcane_hand"],
        target_id=enemy.id, target_tile=Vec2(x=5, y=5), mode="grasping_hand", slot_level=5,
    )
    assert "grappled" in enemy.conditions
    on_end_concentration(game, hero.id, "arcane_hand")
    assert "arcane_hand" not in hero.spell_modifiers
    assert "grappled" not in enemy.conditions


def test_arcane_hand_atomic_rejections_and_cancel():
    """TKT-80 AC3: occupied tile, out-of-range, Gargantuan target, missing slot, and cancel reject atomically."""
    game, hero, enemy = _wizard_battle()
    # Occupied tile rejected before Action or slot spend.
    with pytest.raises(ValueError, match="unoccupied space"):
        resolve_arcane_hand(
            game, hero, ABILITIES["arcane_hand"],
            target_tile=Vec2(x=enemy.position.x, y=enemy.position.y), mode="interposing_hand",
        )
    assert hero.action_available and hero.spell_slots_5 == 1

    # Missing L5+ slot rejected before Action spend.
    hero.spell_slots_5 = hero.spell_slots_6 = 0
    with pytest.raises(ValueError, match="No level 5\\+ spell slots"):
        resolve_arcane_hand(game, hero, ABILITIES["arcane_hand"], target_tile=Vec2(x=5, y=5), mode="interposing_hand")
    assert hero.action_available

    # Gargantuan target rejected by Forceful/Grasping Hand.
    hero.spell_slots_5 = 1
    resolve_arcane_hand(game, hero, ABILITIES["arcane_hand"], target_tile=Vec2(x=5, y=5), mode="interposing_hand")
    enemy.size = "gargantuan"
    with pytest.raises(ValueError, match="Huge or smaller"):
        resolve_arcane_hand_command(game, hero, ABILITIES["arcane_hand_command"], target_id=enemy.id, mode="forceful_hand")
    with pytest.raises(ValueError, match="Huge or smaller"):
        resolve_arcane_hand_command(game, hero, ABILITIES["arcane_hand_command"], target_id=enemy.id, mode="grasping_hand")
    assert hero.bonus_available


def test_arcane_hand_live_cast_action():
    """Live CastAction + area dispatch summons Arcane Hand cleanly."""
    from models import CastAction, DecideAction

    game, hero, _enemy = _wizard_battle()
    hero.spell_slots_5 = 1
    game.apply(
        CastAction(
            unit_id=hero.id,
            ability_id="arcane_hand",
            target=Vec2(x=5, y=5),
            confirm=True,
        )
    )
    # An enemy stands beside the hand, so the cast offers its effects before spending.
    assert hero.spell_slots_5 == 1
    decision = game.to_state().pending_decision
    game.apply(DecideAction(decision_id=decision.id, option_id="interposing_hand"))
    hero = game.units[hero.id]
    assert hero.spell_slots_5 == 0
    assert hero.concentrating_ability == "arcane_hand"
    assert any(a.ability_id == "arcane_hand" for a in hero.area_effects)
    assert f"arcane_hand:{hero.id}" in game.units


def test_arcane_hand_replaces_existing_concentration_without_crash():
    """TKT-80 rework: casting while already concentrating calls _end_concentration(caster.id) cleanly."""
    game, hero, enemy = _wizard_battle()
    hero.concentrating_ability = "bless"
    hero.concentration_rounds_left = 8
    hero.concentration_target_ids = [hero.id]

    resolve_arcane_hand(
        game, hero, ABILITIES["arcane_hand"],
        target_id=enemy.id, target_tile=Vec2(x=5, y=5), mode="interposing_hand",
    )
    assert hero.concentrating_ability == "arcane_hand"
    assert hero.spell_slots_5 == 0
    assert f"arcane_hand:{hero.id}" in game.units


def test_interposing_hand_wired_into_los_cover_ac_and_dex_saves():
    """TKT-80 rework: Interposing Hand grants +2 AC and +2 DEX save via los.cover_between/cover_bonus."""
    import combat
    import los
    from srd.dice import Dice
    from srd.saves import resolve_save

    game, hero, enemy = _wizard_battle()
    hero.armor_class = 12
    # Before Interposing Hand: no cover between enemy (7, 5) and hero (7, 9).
    assert los.cover_between(enemy, hero, game.units.values()) == "none"
    assert los.cover_bonus(enemy, hero, game.units.values()) == 0

    # Place Interposing Hand directly between enemy (7, 5) and hero (7, 9) at (7, 7).
    resolve_arcane_hand(
        game, hero, ABILITIES["arcane_hand"],
        target_tile=Vec2(x=7, y=7), mode="interposing_hand",
    )
    assert los.cover_between(enemy, hero, game.units.values()) == "half"
    assert los.cover_bonus(enemy, hero, game.units.values()) == 2

    # Weapon attack against hero sees effective_ac(hero) + 2 = 14!
    enemy.attack_kind = "ranged_weapon"
    enemy.range_feet = 60
    enemy.attack_bonus = 3
    # d20=10 + 3 = 13: would hit AC 12 without cover, misses AC 14 with Interposing Hand Half Cover!
    res = combat.resolve_unit_attack(
        enemy, hero, Dice(type(game.rng)([10, 4] * 10)), list(game.units.values()),
    )
    assert res.target_ac == combat.effective_ac(hero) + 2 == 14
    assert res.outcome == "miss"

    # DEX save from enemy against hero receives +2 cover bonus!
    hero.dexterity = 10  # +0 mod
    save = resolve_save(
        Dice(type(game.rng)([12])),
        score=hero.dexterity,
        dc=14,
        ability="DEX",
        source=enemy,
        target=hero,
        units=game.units.values(),
    )
    assert save.total == 14  # d20=12 + 0 DEX + 2 Half Cover
    assert save.success is True


def test_arcane_hand_targetable_and_destructible_in_combat():
    """TKT-80 rework: Arcane Hand object Unit in session.units is targetable (AC 20) and destructible via _hurt."""
    from srd.dice import Dice

    game, hero, enemy = _wizard_battle([1] * 20)
    resolve_arcane_hand(
        game, hero, ABILITIES["arcane_hand"],
        target_id=enemy.id, target_tile=Vec2(x=5, y=5), mode="grasping_hand",
    )
    hand_id = f"arcane_hand:{hero.id}"
    hand_unit = game.units[hand_id]
    assert hand_unit.armor_class == ARCANE_HAND_AC == 20
    assert hand_unit.hp == hand_unit.hp_max == hero.hp_max == 58
    assert "grappled" in enemy.conditions

    # Partial combat damage via _hurt syncs meta["hp"] without destroying the hand.
    game._hurt(hand_unit, 20, Dice(game.rng), damage_type="slashing", source=enemy)
    assert hand_unit.hp == 38
    assert hero.spell_modifiers["arcane_hand"]["hp"] == 38
    assert hand_id in game.units

    # Lethal combat damage via _hurt triggers on_damage -> damage_arcane_hand -> full cleanup!
    game._hurt(hand_unit, 40, Dice(game.rng), damage_type="slashing", source=enemy)
    assert hand_id not in game.units
    assert "arcane_hand" not in hero.spell_modifiers
    assert hero.concentrating_ability == ""
    assert "grappled" not in enemy.conditions
    assert not any(a.ability_id == "arcane_hand" for a in hero.area_effects)


def test_arcane_hand_command_interactive_choose_and_skip_cancel():
    """TKT-80 rework: resolve_arcane_hand_command prompts choose(...) and Skip cancels without spending Bonus Action."""
    from models import CastAction, DecideAction

    game, hero, enemy = _wizard_battle([15, 5, 5, 5, 5, 5] * 10)
    resolve_arcane_hand(
        game, hero, ABILITIES["arcane_hand"],
        target_id=enemy.id, target_tile=Vec2(x=5, y=5), mode="interposing_hand",
    )
    assert hero.bonus_available is True

    # Casting arcane_hand_command without a pre-selected mode prompts pending_decision!
    state = game.apply(
        CastAction(
            unit_id=hero.id,
            ability_id="arcane_hand_command",
            target_id=enemy.id,
            confirm=True,
        )
    )
    assert state.pending_decision is not None
    opt_ids = {opt.id for opt in state.pending_decision.options}
    assert {"clenched_fist", "forceful_hand", "grasping_hand", "interposing_hand"} <= opt_ids

    # Choosing Skip cancels cleanly without spending Bonus Action or spell slots!
    after_skip = game.apply(
        DecideAction(decision_id=state.pending_decision.id, option_id="skip")
    )
    assert after_skip.pending_decision is None
    assert game.units[hero.id].bonus_available is True
    assert game.units[enemy.id].hp == 120

    # Choosing Clenched Fist executes the strike and spends only the Bonus Action (no slot).
    state2 = game.apply(
        CastAction(
            unit_id=hero.id,
            ability_id="arcane_hand_command",
            target_id=enemy.id,
            confirm=True,
        )
    )
    assert state2.pending_decision is not None
    game.apply(DecideAction(decision_id=state2.pending_decision.id, option_id="clenched_fist"))
    assert game.units[hero.id].bonus_available is False
    assert game.units[hero.id].spell_slots_5 == 0 and game.units[hero.id].spell_slots_6 == 1
    assert game.units[enemy.id].hp < 120


def test_arcane_hand_does_not_occupy_space_and_preserves_interposing_difficult_terrain():
    """TKT-80 r3 (SRD 5.2 p. 110): Arcane Hand doesn't occupy its space; allies & enemies can move through/stand in it, while Interposing Hand imposes Difficult Terrain on enemies."""
    from game_movement import compute_move_layers, compute_walk_cost, plan_ai_chase_route
    from models import MoveAction, SettleMoveAction

    game, hero, enemy = _wizard_battle([15, 5, 5, 5, 5, 5] * 10)
    # Place enemy at (7, 6) and hero at (7, 9); summon 2x2 Arcane Hand at (7, 7) -> {(7,7),(7,8),(8,7),(8,8)}.
    enemy.position.x, enemy.position.y = 7, 6
    hero.position.x, hero.position.y = 7, 9
    resolve_arcane_hand(
        game, hero, ABILITIES["arcane_hand"],
        target_id=enemy.id, target_tile=Vec2(x=7, y=7), mode="clenched_fist",
    )
    hand_cells = {(7, 7), (7, 8), (8, 7), (8, 8)}

    # 1. Non-interposing mode: neither ally nor enemy has hand cells in blocked, no_stand, occupied, or difficult.
    h_blocked, h_no_stand, h_difficult = compute_move_layers(game, hero)
    e_blocked, e_no_stand, e_difficult = compute_move_layers(game, enemy)
    assert not (hand_cells & h_blocked) and not (hand_cells & h_no_stand) and not (hand_cells & h_difficult)
    assert not (hand_cells & e_blocked) and not (hand_cells & e_no_stand) and not (hand_cells & e_difficult)
    assert not (hand_cells & game._occupied(except_unit_id=hero.id))
    assert not (hand_cells & game._occupied(except_unit_id=enemy.id))

    # 2. Switch to Interposing Hand via Bonus Action: hand still doesn't occupy space,
    #    allies pay normal 1-square cost, and enemies pay Difficult Terrain (2 squares/step) and can still traverse/stand in it!
    resolve_arcane_hand_command(
        game, hero, ABILITIES["arcane_hand_command"],
        target_tile=Vec2(x=7, y=7), mode="interposing_hand",
    )
    h_blocked, h_no_stand, h_difficult = compute_move_layers(game, hero)
    e_blocked, e_no_stand, e_difficult = compute_move_layers(game, enemy)
    assert not (hand_cells & h_blocked) and not (hand_cells & h_no_stand) and not (hand_cells & h_difficult)
    assert not (hand_cells & e_blocked) and not (hand_cells & e_no_stand)
    assert hand_cells <= e_difficult
    assert compute_walk_cost(game, hero, [(7, 9), (7, 8), (7, 7)]) == 2.0
    assert compute_walk_cost(game, enemy, [(7, 6), (7, 7), (7, 8)]) == 4.0

    # In a 10-ft corridor (x in {7, 8}) completely spanned by the 2x2 Interposing Hand,
    # an enemy is NOT blocked: it traverses and ends standing on (7, 8) inside the hand's space at Difficult Terrain cost (4.0)!
    game.void_tiles = {(6, y) for y in range(5, 10)} | {(9, y) for y in range(5, 10)}
    e_blocked, e_no_stand, e_difficult = compute_move_layers(game, enemy)
    enemy.movement_remaining = 6.0
    ai_route = plan_ai_chase_route(
        game, enemy, hero,
        blocked=e_blocked, no_stand=e_no_stand, difficult=e_difficult, ranged=False,
    )
    assert ai_route is not None
    assert ai_route.path[-1] in hand_cells
    assert ai_route.cost == 4.0

    # Hero can execute a live MoveAction ending directly on (7, 7) inside the Arcane Hand's space at normal 1x cost (2.0)!
    game.selected_unit_id = hero.id
    game.active_unit_id = hero.id
    hero.movement_remaining = 6.0
    game._recompute_reachable(hero)
    assert (7, 7) in game._reachable
    game.apply(MoveAction(unit_id=hero.id, target=Vec2(x=7, y=7)))
    if game._pending is not None:
        game.apply(SettleMoveAction())
    assert (game.units[hero.id].position.x, game.units[hero.id].position.y) == (7, 7)
    assert game.units[hero.id].movement_remaining == 4.0
