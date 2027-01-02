"""Comprehensive SRD 5.2 Level 7–9 spell tests (all 35+1 implemented spells & hooks).

Canonical rules authority: Spell Descriptions (pp. 108–175), Longer Casting Times (p. 105),
Classes -> Bard Words of Creation (p. 33) & Warlock Mystic Arcanum (pp. 74–76),
rules/SRD_CC_v5.2.pdf (SRD 5.2); verbatim CC-BY-4.0 attribution in repo-root NOTICE.
"""
from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace

import pytest

from adventure.world_spells_l7_l9 import (
    collect_utility_actions,
    dispatch_l7_l9_world_action,
    tick_effects,
)
from combat import apply_kind_stats, attack_roll_preview, can_attack_target, resolve_unit_attack
from game import GameSession, _hero
from game_movement import compute_move_layers
from models import (
    CastAction,
    DecideAction,
    EndTurnAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES, enablement, get_ability, granted_ability_ids_for
from srd.checks import resolve_skill_check
from srd.dice import Dice, ScriptedRng
from srd.saves import estimated_save_fail_chance, resolve_save
from srd.status import damage_after_traits


class _L7L9Session(GameSession):
    """GameSession harness that automatically acknowledges completed playbacks between actions."""

    def apply(self, action):  # type: ignore[override]
        if not isinstance(action, (SettleCombatAction, SettleMoveAction)):
            while self._pending is not None or self._playback_queue:
                if self._pending is not None and self._pending.kind == "move":
                    super().apply(SettleMoveAction())
                else:
                    super().apply(SettleCombatAction())
        return super().apply(action)


def _make_l7_l9_session(
    *,
    rolls: list[int],
    caster_kit: str = "wizard",
    caster_abilities: list[str] = (),
    caster_pos: tuple[int, int] = (7, 7),
    ally_pos: tuple[int, int] = (6, 7),
    enemy_specs: list[tuple[str, tuple[int, int], int, str]] | None = None,
) -> tuple[GameSession, Unit, Unit, list[Unit]]:
    game = _L7L9Session(rng=ScriptedRng(rolls))
    caster_kind = "cleric" if caster_kit == "cleric" else "mage"
    caster = _hero("caster", "Elara", caster_kind, caster_pos, "N", class_kit=caster_kit)
    caster.class_kit = caster_kit
    caster.class_level = 20
    caster.proficiency_bonus = 6
    caster.intelligence = 20
    caster.wisdom = 20
    caster.charisma = 20
    caster.constitution = 16
    caster.dexterity = 16
    caster.spellcasting_ability = (
        "intelligence" if caster_kit == "wizard" else "wisdom" if caster_kit in {"cleric", "druid"} else "charisma"
    )
    caster.granted_abilities = list(caster_abilities)
    for r in range(1, 10):
        setattr(caster, f"spell_slots_{r}", 3)
        setattr(caster, f"spell_slots_{r}_max", 3)
    caster.hp = caster.hp_max = 150
    caster.action_available = True
    caster.bonus_available = True
    caster.reaction_available = True
    caster.leveled_spell_this_turn = False

    ally = _hero("ally", "Rowan", "fighter", ally_pos, "N", class_kit="fighter")
    ally.class_level = 20
    ally.hp = ally.hp_max = 120
    ally.creature_type = "humanoid"

    units: dict[str, Unit] = {caster.id: caster, ally.id: ally}
    enemies: list[Unit] = []
    specs = enemy_specs if enemy_specs is not None else [
        ("foe1", (7, 5), 200, "humanoid"),
        ("foe2", (8, 5), 90, "undead"),
    ]
    for eid, pos, hp, ctype in specs:
        foe = apply_kind_stats(
            Unit(
                id=eid,
                name=f"Foe {eid}",
                kind="goblin_spear",
                controller="ai",
                position=Vec3(x=pos[0], y=pos[1], z=0),
                facing="S",
            )
        )
        foe.hp = foe.hp_max = hp
        foe.creature_type = ctype
        foe.armor_class = foe.melee_defense = 14
        foe.dexterity = 10
        foe.constitution = 10
        foe.wisdom = 10
        foe.charisma = 10
        foe.intelligence = 10
        foe.strength = 12
        units[eid] = foe
        enemies.append(foe)
    game.units = units
    game.show_deployment_zone = False
    game.apply(SelectAction(unit_id=caster.id))
    return game, caster, ally, enemies


def _fresh_turn(game: GameSession, unit: Unit) -> None:
    unit.action_available = True
    unit.bonus_available = True
    unit.leveled_spell_this_turn = False
    game._spell_slot_turn.reset()


def _cast_area(game: GameSession, caster_id: str, ability_id: str, aim: Vec2, *, slot_level: int | None = None):
    game.apply(CastAction(unit_id=caster_id, ability_id=ability_id, target=aim, slot_level=slot_level))
    return game.apply(CastAction(unit_id=caster_id, ability_id=ability_id, confirm=True, slot_level=slot_level))


# ---------------------------------------------------------------------------
# Level 7 Spells (11 + Etherealness)
# ---------------------------------------------------------------------------


def test_l7_arcane_sword_and_conjure_celestial():
    # Arcane Sword: attack roll 18 (hit), 4d12 (5,6,7,8 = 26) + 5 mod = 31 Force
    game, caster, ally, [foe1, foe2] = _make_l7_l9_session(
        rolls=[18, 5, 6, 7, 8, 17, 4, 5, 6, 7, 10, 10],
        caster_abilities=["arcane_sword"],
    )
    _cast_area(game, caster.id, "arcane_sword", Vec2(x=7, y=6))
    assert caster.spell_slots_7 == 2
    assert caster.concentrating_ability == "arcane_sword"
    assert foe1.hp == 200 - 31
    assert "arcane_sword_strike" in granted_ability_ids_for(caster)

    # Bonus Action move & strike
    _cast_area(game, caster.id, "arcane_sword_strike", Vec2(x=8, y=6))
    assert caster.bonus_available is False
    assert foe1.hp + foe2.hp < 290 - 31

    # Conjure Celestial: Healing Light (ally) + Searing Light (foe, upcast L8 = +1d12)
    game2, cleric, ally2, [foe_c] = _make_l7_l9_session(
        rolls=[3, 4, 5, 6, 7, 2, 5, 5, 5, 5, 5, 5, 5, 10, 10],
        caster_kit="cleric",
        caster_abilities=["conjure_celestial"],
        ally_pos=(7, 6),
        enemy_specs=[("foe_c", (7, 5), 200, "humanoid")],
    )
    ally2.hp = 40
    _cast_area(game2, cleric.id, "conjure_celestial", Vec2(x=7, y=5), slot_level=8)
    assert cleric.spell_slots_8 == 2
    assert cleric.concentrating_ability == "conjure_celestial"
    assert ally2.hp > 40  # Healed by 5d12 + 5 (upcast L8)
    assert foe_c.hp < 200  # Scorched by 7d12 Radiant (upcast L8)
    # Next turn allows free relocate via conjure_celestial_move
    game2._c5_l4_l6_turn_start(cleric)
    assert "conjure_celestial_move" in granted_ability_ids_for(cleric)


def test_l7_delayed_blast_fireball_charge_detonate_and_throw():
    # Base 12d6 + 1d6 from 1 turn end = 13d6 Fire
    rolls = [3] * 40  # fail DEX saves (roll 3), 3 per d6
    game, caster, _ally, [foe1, _foe2] = _make_l7_l9_session(
        rolls=rolls,
        caster_abilities=["delayed_blast_fireball"],
    )
    _cast_area(game, caster.id, "delayed_blast_fireball", Vec2(x=7, y=5))
    assert caster.concentrating_ability == "delayed_blast_fireball"
    bead = next(a for a in caster.area_effects if a.ability_id == "delayed_blast_fireball")
    assert bead.meta["dice"] == 12
    assert foe1.hp == 200  # Hasn't detonated yet!

    # End of caster's turn charges +1d6
    game._c5_l4_l6_turn_end(caster)
    assert bead.meta["dice"] == 13

    # Manual detonation drops concentration and deals 13d6 = 39 Fire
    assert "delayed_blast_fireball_detonate" in granted_ability_ids_for(caster)
    game.apply(CastAction(unit_id=caster.id, ability_id="delayed_blast_fireball_detonate"))
    assert caster.concentrating_ability == ""
    assert foe1.hp == 200 - 39

    # Grab & Throw by adjacent unit (succeeds DEX save 20 -> hurls bead to (4, 5))
    game2, caster2, ally2, [foe_t] = _make_l7_l9_session(
        rolls=[20] + [4] * 30,
        caster_abilities=["delayed_blast_fireball"],
        ally_pos=(7, 6),
        enemy_specs=[("foe_t", (4, 5), 200, "humanoid")],
    )
    _cast_area(game2, caster2.id, "delayed_blast_fireball", Vec2(x=7, y=5))
    assert "delayed_blast_fireball_throw" in granted_ability_ids_for(ally2)
    ally2.action_available = True
    game2.apply(SelectAction(unit_id=ally2.id))
    _cast_area(game2, ally2.id, "delayed_blast_fireball_throw", Vec2(x=4, y=5))
    assert foe_t.hp < 200
    assert caster2.concentrating_ability == ""


def test_l7_divine_word_hp_tiers_and_banishment():
    # Hybrid no-op check when no hostile is within 30 ft
    game_empty, cleric_e, _a, _e = _make_l7_l9_session(
        rolls=[1] * 10,
        caster_kit="cleric",
        caster_abilities=["divine_word"],
        enemy_specs=[("far", (0, 0), 15, "humanoid")],
    )
    ok, reason, _ = enablement(cleric_e, get_ability("divine_word"), game_empty.units.values())
    assert ok is False and reason is not None

    # All 4 HP tiers + Extraplanar banishment (Fiend at 150 HP still banished on failed CHA save!)
    game, cleric, _a, foes = _make_l7_l9_session(
        rolls=[1] * 20,
        caster_kit="cleric",
        caster_abilities=["divine_word"],
        enemy_specs=[
            ("f_dead", (7, 5), 18, "humanoid"),
            ("f_30", (8, 5), 28, "humanoid"),
            ("f_40", (6, 5), 38, "humanoid"),
            ("f_50", (7, 4), 48, "humanoid"),
            ("f_fiend", (8, 4), 150, "fiend"),
        ],
    )
    game.apply(CastAction(unit_id=cleric.id, ability_id="divine_word"))
    assert cleric.bonus_available is False
    assert cleric.spell_slots_7 == 2
    assert foes[0].dead is True
    assert {"blinded", "deafened", "stunned"} <= set(foes[1].conditions)
    assert {"blinded", "deafened"} <= set(foes[2].conditions) and "stunned" not in foes[2].conditions
    assert "deafened" in foes[3].conditions and "blinded" not in foes[3].conditions
    assert foes[4].dead is True and "divine_word_banished" in foes[4].conditions


def test_l7_etherealness_tier4_cast_and_dismiss():
    game, caster, _a, _e = _make_l7_l9_session(
        rolls=[10] * 10,
        caster_abilities=["etherealness"],
    )
    game.apply(CastAction(unit_id=caster.id, ability_id="etherealness"))
    assert caster.spell_slots_7 == 2
    assert "etherealness" in caster.conditions
    assert "end_etherealness" in granted_ability_ids_for(caster)
    game.apply(CastAction(unit_id=caster.id, ability_id="end_etherealness"))
    assert "etherealness" not in caster.conditions


def test_l7_finger_of_death_and_fire_storm():
    # Finger of Death kills 40-HP Humanoid -> Zombie rises at start of caster's next turn
    game, caster, _a, [foe] = _make_l7_l9_session(
        rolls=[1, 4, 4, 4, 4, 4, 4, 4],  # fail CON save -> 28+30 = 58 Necrotic
        caster_abilities=["finger_of_death"],
        enemy_specs=[("victim", (7, 5), 40, "humanoid")],
    )
    game.apply(CastAction(unit_id=caster.id, ability_id="finger_of_death", target_id=foe.id))
    assert foe.dead is True
    assert caster.spell_slots_7 == 2
    before_count = len(game.units)
    game._c5_l4_l6_turn_start(caster)
    assert len(game.units) == before_count + 1
    zombies = [u for u in game.units.values() if u.summon_kind == "finger_of_death"]
    assert len(zombies) == 1 and zombies[0].controller == "player"

    # Fire Storm: 7d10 Fire (choose pattern -> fail save = 7*5 = 35 Fire)
    game2, cleric, _a2, [foe2] = _make_l7_l9_session(
        rolls=[5, 5, 5, 5, 5, 5, 5, 1, 1, 1, 1],
        caster_kit="cleric",
        caster_abilities=["fire_storm"],
        enemy_specs=[("foe2", (7, 5), 100, "humanoid")],
    )
    paused = _cast_area(game2, cleric.id, "fire_storm", Vec2(x=7, y=5))
    assert paused.pending_decision is not None
    game2.apply(DecideAction(decision_id=paused.pending_decision.id, option_id="cluster"))
    cleric, foe2 = game2.units[cleric.id], game2.units[foe2.id]
    assert cleric.spell_slots_7 == 2
    assert foe2.hp == 100 - 35


def test_l7_forcecage_cage_vs_box_blocks_and_teleport_save():
    # Solid Box traps foe1 inside (7,5), blocks ranged & melee attacks across walls, blocks spells, immune to Dispel Magic
    game, caster, ally, [foe1] = _make_l7_l9_session(
        rolls=[1, 20],  # 1st teleport CHA save fails (1), 2nd succeeds (20)
        caster_abilities=["forcecage", "fire_bolt", "dispel_magic"],
        enemy_specs=[("foe1", (7, 5), 120, "humanoid")],
    )
    paused = _cast_area(game, caster.id, "forcecage", Vec2(x=7, y=5))
    assert paused.pending_decision is not None
    game.apply(DecideAction(decision_id=paused.pending_decision.id, option_id="box"))
    caster, ally, foe1 = game.units[caster.id], game.units[ally.id], game.units[foe1.id]
    assert caster.concentrating_ability == "forcecage"
    area = next(a for a in caster.area_effects if a.ability_id == "forcecage")
    assert area.meta["form"] == "box"
    assert foe1.id in area.meta["trapped_ids"]

    # Blocked movement cannot leave cage
    blocked, _, _ = compute_move_layers(game, foe1)
    assert (0, 0) in blocked

    # Solid box blocks attacks and spells across walls
    assert can_attack_target(game.grid, ally, foe1, set(), game.units.values()) is False
    _fresh_turn(game, caster)
    with pytest.raises(ValueError, match="Forcecage"):
        game.apply(CastAction(unit_id=caster.id, ability_id="fire_bolt", target_id=foe1.id))
    caster, ally, foe1 = game.units[caster.id], game.units[ally.id], game.units[foe1.id]

    # Dispel Magic cannot dispel Forcecage!
    _fresh_turn(game, caster)
    game.apply(CastAction(unit_id=caster.id, ability_id="dispel_magic", target_id=caster.id))
    assert caster.concentrating_ability == "forcecage"

    # Teleport CHA save fail wastes Misty Step; CHA save success escapes!
    foe1.granted_abilities = ["misty_step"]
    foe1.spell_slots_2 = 2
    _fresh_turn(game, foe1)
    game._resolve_misty_step(foe1, get_ability("misty_step"), Vec2(x=2, y=2))
    assert (foe1.position.x, foe1.position.y) == (7, 5)  # Failed CHA save -> stayed inside!
    _fresh_turn(game, foe1)
    game._resolve_misty_step(foe1, get_ability("misty_step"), Vec2(x=2, y=2))
    assert (foe1.position.x, foe1.position.y) == (2, 2)  # Rolled 20 -> escaped!


def test_l7_prismatic_spray_all_rays_and_special_double():
    # Cone northward toward foe at (7, 5): fail DEX (roll 2), ray 8 (Special!) -> ray 1 (Red 12d6 Fire) + ray 7 (Violet Blinded -> WIS banish next turn)
    rolls = [2, 8, 1, 7] + [4] * 12 + [1]  # 12*4=48 Fire, then WIS save 1 -> banished!
    game, caster, _a, [foe] = _make_l7_l9_session(
        rolls=rolls,
        caster_abilities=["prismatic_spray"],
        enemy_specs=[("foe", (7, 5), 180, "humanoid")],
    )
    _cast_area(game, caster.id, "prismatic_spray", Vec2(x=7, y=4))
    assert caster.spell_slots_7 == 2
    assert foe.hp == 180 - 48
    assert "prismatic_violet" in foe.conditions and "blinded" in foe.conditions
    # Start of caster's next turn: Violet WIS save fails -> banished!
    game._c5_l4_l6_turn_start(caster)
    assert foe.dead is True and "planar_banished" in foe.conditions


def test_l7_regenerate_and_resurrection_exploration_and_wish():
    # Direct combat cast of 1-min Regenerate and 1-hr Resurrection is restricted
    assert get_ability("regenerate").disabled_reason is not None
    assert get_ability("resurrection").disabled_reason is not None

    # Exploration cast of Regenerate heals 4d8+15 and ticks +1 HP/round
    game, cleric, ally, _e = _make_l7_l9_session(
        rolls=[4, 4, 4, 4],
        caster_kit="cleric",
        caster_abilities=["regenerate", "resurrection"],
    )
    ally.hp = 50
    world = SimpleNamespace(
        units={cleric.id: cleric, ally.id: ally},
        rng=ScriptedRng([4, 4, 4, 4]),
        currency={"gp": 5000},
        elapsed_rounds=0,
    )
    actions = collect_utility_actions(world, world.units)
    assert any(a.id == f"spell-l7:regenerate:{cleric.id}:{ally.id}" for a in actions)
    assert dispatch_l7_l9_world_action(world, f"spell-l7:regenerate:{cleric.id}:{ally.id}") is True
    assert ally.hp == 50 + (16 + 15) + 10  # 4d8+15 + 10 rounds elapsed during 1-min cast
    assert "regenerate" in ally.conditions

    # Turn-start combat regeneration restores 1 HP even from 0 HP if alive
    ally.hp = 0
    game._c5_l4_l6_turn_start(ally)
    assert ally.hp == 1

    # Exploration Resurrection revives dead ally at full HP with -4 penalty and consumes 1,000 GP
    ally.dead = True
    ally.hp = 0
    assert dispatch_l7_l9_world_action(world, f"spell-l7:resurrection:{cleric.id}:{ally.id}") is True
    assert ally.dead is False and ally.hp == ally.hp_max
    assert ally.feature_uses["raise_dead_penalty"] == 4
    assert world.currency["gp"] == 4000


def test_l7_reverse_gravity_lift_and_drop_fall_damage():
    # Unanchored foe rises to 100 ft; dropping Concentration deals 10d6 Bludgeoning + Prone
    game, caster, _a, [foe] = _make_l7_l9_session(
        rolls=[4] * 60,
        caster_abilities=["reverse_gravity"],
        caster_pos=(1, 14),
        ally_pos=(0, 14),
        enemy_specs=[("foe", (14, 1), 150, "humanoid")],
    )
    _cast_area(game, caster.id, "reverse_gravity", Vec2(x=14, y=1))
    assert foe.flight_altitude_feet == 100
    assert caster.concentrating_ability == "reverse_gravity"
    game._end_concentration(caster.id)
    assert foe.flight_altitude_feet == 0
    assert foe.hp == 150 - 40  # 10d6 (all 4s)
    assert "prone" in foe.conditions


# ---------------------------------------------------------------------------
# Level 8 Spells (13)
# ---------------------------------------------------------------------------


def test_l8_antimagic_field_blocks_spells_and_teleport():
    game, caster, ally, [foe] = _make_l7_l9_session(
        rolls=[10] * 10,
        caster_abilities=["antimagic_field", "fire_bolt", "dispel_magic"],
        ally_pos=(7, 6),
        enemy_specs=[("foe", (7, 3), 100, "humanoid")],
    )
    game.apply(CastAction(unit_id=caster.id, ability_id="antimagic_field"))
    assert caster.concentrating_ability == "antimagic_field"
    assert caster.spell_slots_8 == 2

    # Caster inside Antimagic Field cannot cast spells
    caster.action_available = True
    caster.leveled_spell_this_turn = False
    ok, reason, _ = enablement(caster, get_ability("fire_bolt"), game.units.values())
    assert ok is False and "Antimagic Field" in (reason or "")

    # Outsider cannot target ally inside Antimagic Field with spells
    from game_spells_l7_l9 import check_spell_blocked
    blocked_msg = check_spell_blocked(game, foe, get_ability("fire_bolt"), set(ally.occupied_cells()), targets=[ally])
    assert blocked_msg is not None and "Antimagic Field" in blocked_msg

    # Teleporting into an empty tile inside Antimagic Field is blocked
    foe.granted_abilities.append("misty_step")
    foe.spell_slots_2 = 1
    _fresh_turn(game, foe)
    game._resolve_misty_step(foe, get_ability("misty_step"), Vec2(x=8, y=7))
    assert (foe.position.x, foe.position.y) == (7, 3)


def test_l8_antipathy_sympathy_and_tsunami_exploration_and_wish():
    assert get_ability("antipathy_sympathy").disabled_reason is not None
    assert get_ability("tsunami").disabled_reason is not None

    # Exploration Antipathy ward carries into combat & Frightens Undead within 120 ft
    game, druid, _a, [undead] = _make_l7_l9_session(
        rolls=[1] * 10,
        caster_kit="druid",
        caster_abilities=["antipathy_sympathy", "tsunami"],
        enemy_specs=[("u1", (7, 4), 100, "undead")],
    )
    world = SimpleNamespace(units={druid.id: druid}, rng=ScriptedRng([1] * 5), currency={"gp": 0}, elapsed_rounds=0)
    assert dispatch_l7_l9_world_action(world, f"spell-l7:antipathy_sympathy:{druid.id}:{druid.id}:antipathy") is True
    assert "antipathy_sympathy" in druid.conditions
    game._c5_l4_l6_turn_start(undead)
    assert "frightened" in undead.conditions

    # Exploration Tsunami channels surge; Wish-duplicated Tsunami in combat creates 6d10 moving wave shrinking by 50ft/turn
    assert dispatch_l7_l9_world_action(world, f"spell-l7:tsunami:{druid.id}:{druid.id}") is True
    assert "tsunami_prepared" in druid.spell_modifiers
    # Direct Wish duplication bypasses 1-min casting time cleanly
    game._wish_duplicating = True
    try:
        from game_spells_l7_l9.l8_spells import resolve_tsunami
        resolve_tsunami(game, druid, get_ability("tsunami"), [], aim=Vec2(x=7, y=4))
    finally:
        game._wish_duplicating = False
    wave = next(a for a in druid.area_effects if a.ability_id == "tsunami")
    assert wave.meta["height_ft"] == 300
    assert undead.hp < 100
    game._c5_l4_l6_turn_end(druid)
    assert wave.meta["height_ft"] == 250


def test_l8_befuddlement_blocks_magic_and_cured_by_heal_or_gr():
    # Fail INT save (1) -> 10d12 Psychic (5*10=50) + befuddlement blocks spells
    game, caster, ally, [foe] = _make_l7_l9_session(
        rolls=[1] + [5] * 10,
        caster_abilities=["befuddlement", "heal", "greater_restoration"],
        enemy_specs=[("foe", (7, 5), 150, "humanoid")],
    )
    game.apply(CastAction(unit_id=caster.id, ability_id="befuddlement", target_id=foe.id))
    assert foe.hp == 150 - 50
    assert "befuddlement" in foe.conditions

    foe.granted_abilities = ["fire_bolt"]
    ok, reason, _ = enablement(foe, get_ability("fire_bolt"), game.units.values())
    assert ok is False and "Befuddlement" in (reason or "")

    # Heal cures Befuddlement (SRD p. 112)
    ally.conditions.append("befuddlement")
    _fresh_turn(game, caster)
    game.apply(CastAction(unit_id=caster.id, ability_id="heal", target_id=ally.id))
    assert "befuddlement" not in ally.conditions

    # Greater Restoration also cures Befuddlement
    ally.conditions.append("befuddlement")
    _fresh_turn(game, caster)
    game.apply(CastAction(unit_id=caster.id, ability_id="greater_restoration", target_id=ally.id))
    assert "befuddlement" not in ally.conditions


def test_l8_dominate_monster_command_damage_retry_and_l9_upcast():
    # Combat Advantage (2 rolls: 1, 2 -> fail WIS save), L9 upcast = 4800 rounds (8 hours)
    game, caster, _a, [foe] = _make_l7_l9_session(
        rolls=[1, 2, 20],  # 1 & 2 fail initial WIS save; 20 breaks domination on damage!
        caster_abilities=["dominate_monster"],
        enemy_specs=[("foe", (7, 5), 180, "dragon")],
    )
    game.apply(CastAction(unit_id=caster.id, ability_id="dominate_monster", target_id=foe.id, slot_level=9))
    assert caster.spell_slots_9 == 2
    assert "dominate_monster" in foe.conditions and "charmed" in foe.conditions
    assert foe.spell_modifiers["dominate_monster"]["duration_rounds"] == 4800
    assert "dominate_monster_command" in granted_ability_ids_for(caster)

    # Command follow-up
    paused = game.apply(CastAction(unit_id=caster.id, ability_id="dominate_monster_command"))
    assert paused.pending_decision is not None
    game.apply(DecideAction(decision_id=paused.pending_decision.id, option_id="dodge"))
    caster, foe = game.units[caster.id], game.units[foe.id]
    assert foe.spell_modifiers["dominate_monster"]["command"] == "dodge"

    # Taking damage triggers repeat WIS save (roll 20 -> breaks free!)
    game._c5_l4_l6_on_damage(foe, 10, source=caster)
    assert "dominate_monster" not in foe.conditions


def test_l8_earthquake_difficult_terrain_prone_structures_fissures():
    # Fail DEX saves (roll 1), open 2 fissures (roll 2), depth 30 ft (roll 3), fall dmg 3d6 (4,4,4=12)
    game, cleric, _a, [foe] = _make_l7_l9_session(
        rolls=[1, 1, 1, 2, 3, 3, 1] + [4] * 30,
        caster_kit="cleric",
        caster_abilities=["earthquake"],
        enemy_specs=[("foe", (7, 5), 150, "humanoid")],
    )
    _cast_area(game, cleric.id, "earthquake", Vec2(x=7, y=5))
    assert cleric.concentrating_ability == "earthquake"
    assert "prone" in foe.conditions
    _, _, difficult = compute_move_layers(game, foe)
    assert (7, 5) in difficult

    # End of caster turn opens fissures
    game._c5_l4_l6_turn_end(cleric)
    area = next(a for a in cleric.area_effects if a.ability_id == "earthquake")
    assert area.meta["fissures_opened"] is True
    assert len(area.meta["fissures"]) > 0


def test_l8_glibness_mind_blank_and_holy_aura_d20_hooks():
    # Glibness floors Charisma d20 below 15 to 15 (p. 136)
    game, bard, ally, [fiend] = _make_l7_l9_session(
        rolls=[2, 2, 2, 15, 1, 1],
        caster_kit="bard",
        caster_abilities=["glibness", "mind_blank", "holy_aura"],
        ally_pos=(7, 6),
        enemy_specs=[("fiend", (7, 5), 180, "fiend")],
    )
    game.apply(CastAction(unit_id=bard.id, ability_id="glibness"))
    chk = resolve_skill_check(Dice(ScriptedRng([2])), bard, "persuasion", dc=20)
    assert chk.d20 == 15 and chk.success is True

    # Mind Blank grants Psychic immunity & Charmed immunity (p. 149)
    _fresh_turn(game, bard)
    game.apply(CastAction(unit_id=bard.id, ability_id="mind_blank", target_id=ally.id))
    assert damage_after_traits(ally, 60, "psychic") == 0
    prev = estimated_save_fail_chance(score=10, dc=20, ability="WIS", target=ally, condition="charmed")
    assert prev.fail_chance == 0

    # Holy Aura grants Adv on saves, attacker Disadv, and Blinds melee Fiend/Undead attacker on failed CON save (p. 141)
    _fresh_turn(game, bard)
    game.apply(CastAction(unit_id=bard.id, ability_id="holy_aura"))
    save_prev = estimated_save_fail_chance(score=10, dc=15, ability="DEX", target=ally, units=game.units.values())
    assert save_prev.target_advantage is True
    atk_prev = attack_roll_preview(fiend, ally, game.units.values())
    assert atk_prev.disadvantage is True
    # Fiend hits ally in melee -> fails CON save (roll 1) -> Blinded!
    from game_spells_l7_l9 import run_attack_hit
    run_attack_hit(game, fiend, ally, dice=Dice(ScriptedRng([1])), melee=True)
    assert "blinded" in fiend.conditions and "holy_aura_blind" in fiend.conditions


def test_l8_incendiary_cloud_drift_and_sunburst_darkness_dispel():
    # Incendiary Cloud: 10d8 Fire on cast + drifts 10 ft on caster's turn start
    game, caster, _a, [foe, undead] = _make_l7_l9_session(
        rolls=[1] + [4] * 10 + [1] + [4] * 10 + [4] * 40,
        caster_abilities=["incendiary_cloud", "sunburst"],
        caster_pos=(1, 14),
        ally_pos=(0, 14),
        enemy_specs=[("foe", (10, 5), 200, "humanoid"), ("undead", (11, 5), 200, "undead")],
    )
    _cast_area(game, caster.id, "incendiary_cloud", Vec2(x=10, y=5))
    area = next(a for a in caster.area_effects if a.ability_id == "incendiary_cloud")
    start_origin = (area.origin.x, area.origin.y)
    assert foe.hp == 200 - 40
    game._c5_l4_l6_turn_start(caster)
    assert (area.origin.x, area.origin.y) != start_origin

    # Sunburst: 12d6 Radiant, Undead saves with Disadvantage, Blinded 1 min, dispels Darkness
    from models import AreaEffect
    foe.area_effects.append(
        AreaEffect(id="dark:1", source_id=foe.id, ability_id="darkness", origin=Vec2(x=10, y=5), tiles=[Vec2(x=10, y=5)], slot_level=2)
    )
    _fresh_turn(game, caster)
    game.rng = ScriptedRng([4] * 12 + [1, 18, 2, 20, 20])  # 12*4=48 Radiant; foe fails (1); undead rolls 18 & 2 (Disadv -> 2 fails!)
    _cast_area(game, caster.id, "sunburst", Vec2(x=10, y=5))
    assert not any(a.ability_id == "darkness" for a in foe.area_effects)
    assert "blinded" in undead.conditions and "sunburst_blind" in undead.conditions


def test_l8_maze_banish_and_dc20_investigation_escape():
    game, caster, _a, [foe] = _make_l7_l9_session(
        rolls=[20],  # Investigation 20 escapes!
        caster_abilities=["maze"],
        enemy_specs=[("foe", (7, 5), 150, "humanoid")],
    )
    game.apply(CastAction(unit_id=caster.id, ability_id="maze", target_id=foe.id))
    assert "maze_banished" in foe.conditions
    assert (foe.position.x, foe.position.y) == (-99, -99)
    assert "maze_escape" in granted_ability_ids_for(foe)
    # AI attempts Investigation DC 20 on turn start -> roll 20 succeeds and returns!
    game._c5_l4_l6_turn_start(foe)
    assert "maze_banished" not in foe.conditions
    assert (foe.position.x, foe.position.y) == (7, 5)


def test_l8_power_word_stun_thresholds_and_con_retry():
    # <= 150 HP -> Stunned (ends on end-of-turn CON save)
    # > 150 HP -> Speed 0 until start of caster's next turn (SRD 5.2 addition!)
    game, caster, _a, [boss, grunt] = _make_l7_l9_session(
        rolls=[20],  # CON save 20 breaks Stunned
        caster_abilities=["power_word_stun"],
        enemy_specs=[("boss", (7, 5), 180, "humanoid"), ("grunt", (8, 5), 140, "humanoid")],
    )
    game.apply(CastAction(unit_id=caster.id, ability_id="power_word_stun", target_id=boss.id))
    assert "stunned" not in boss.conditions
    assert "power_word_stun_slowed" in boss.conditions and boss.movement_remaining == 0
    game._c5_l4_l6_turn_start(caster)
    assert "power_word_stun_slowed" not in boss.conditions

    _fresh_turn(game, caster)
    game.apply(CastAction(unit_id=caster.id, ability_id="power_word_stun", target_id=grunt.id))
    assert "stunned" in grunt.conditions
    game._c5_l4_l6_turn_end(grunt)
    assert "stunned" not in grunt.conditions


# ---------------------------------------------------------------------------
# Level 9 Spells (11 incl. Wish)
# ---------------------------------------------------------------------------


def test_l9_foresight_and_true_resurrection_exploration_and_combat_hooks():
    assert get_ability("foresight").disabled_reason is not None
    assert get_ability("true_resurrection").disabled_reason is not None

    game, druid, ally, [foe] = _make_l7_l9_session(
        rolls=[10] * 10,
        caster_kit="druid",
        caster_abilities=["foresight", "true_resurrection"],
        enemy_specs=[("foe", (7, 5), 100, "humanoid")],
    )
    world = SimpleNamespace(units={druid.id: druid, ally.id: ally}, rng=ScriptedRng([10]), currency={"gp": 30000}, elapsed_rounds=0)
    assert dispatch_l7_l9_world_action(world, f"spell-l7:foresight:{druid.id}:{ally.id}") is True
    assert "foresight" in ally.conditions

    # Foresight grants Advantage on D20 Tests & incoming attack Disadvantage
    assert attack_roll_preview(ally, foe, game.units.values()).advantage is True
    assert attack_roll_preview(foe, ally, game.units.values()).disadvantage is True
    assert estimated_save_fail_chance(score=10, dc=15, ability="WIS", target=ally).target_advantage is True

    # True Resurrection revives dead ally (even Undead -> restores non-Undead form) with ZERO penalty
    ally.dead = True
    ally.hp = 0
    ally.creature_type = "undead"
    ally.feature_uses["raise_dead_penalty"] = 4
    assert dispatch_l7_l9_world_action(world, f"spell-l7:true_resurrection:{druid.id}:{ally.id}") is True
    assert ally.dead is False and ally.hp == ally.hp_max
    assert ally.creature_type == "humanoid"
    assert ally.feature_uses.get("raise_dead_penalty", 0) == 0
    assert world.currency["gp"] == 5000


def test_l9_mass_heal_power_word_heal_and_power_word_kill():
    # Mass Heal: 700 HP pool + cures Blinded/Deafened/Poisoned
    game, cleric, ally, [weak, boss] = _make_l7_l9_session(
        rolls=[5] * 12,  # 12d12 Psychic on boss (>100 HP) = 60
        caster_kit="cleric",
        caster_abilities=["mass_heal", "power_word_heal", "power_word_kill"],
        enemy_specs=[("weak", (7, 5), 95, "humanoid"), ("boss", (8, 5), 180, "humanoid")],
    )
    cleric.spell_slots_9 = cleric.spell_slots_9_max = 4
    ally.hp = 20
    ally.conditions = ["blinded", "poisoned", "prone"]
    game.apply(CastAction(unit_id=cleric.id, ability_id="mass_heal"))
    assert ally.hp == ally.hp_max
    assert "blinded" not in ally.conditions and "poisoned" not in ally.conditions

    # Power Word Heal: full HP + cures Stunned/Frightened + stands up via Reaction
    ally.hp = 10
    ally.conditions = ["stunned", "frightened", "prone"]
    ally.reaction_available = True
    _fresh_turn(game, cleric)
    game.apply(CastAction(unit_id=cleric.id, ability_id="power_word_heal", target_id=ally.id))
    assert ally.hp == ally.hp_max
    assert not ({"stunned", "frightened", "prone"} & set(ally.conditions))
    assert ally.reaction_available is False

    # Power Word Kill: <=100 HP dies instantly; >100 HP takes 12d12 Psychic (SRD 5.2 p. 154)
    _fresh_turn(game, cleric)
    game.apply(CastAction(unit_id=cleric.id, ability_id="power_word_kill", target_id=weak.id))
    assert weak.dead is True

    _fresh_turn(game, cleric)
    game.apply(CastAction(unit_id=cleric.id, ability_id="power_word_kill", target_id=boss.id))
    assert boss.dead is False and boss.hp == 180 - 60


def test_l9_meteor_swarm_four_spheres_single_hit_and_weird():
    # Meteor Swarm: 20d6 Fire + 20d6 Bludgeoning (all 3s -> 60 + 60 = 120), each creature hit AT MOST ONCE
    rolls = [3] * 40 + [1, 1, 20, 20, 20]  # 40 damage dice + failed DEX saves for foes
    game, caster, _a, [foe1, foe2] = _make_l7_l9_session(
        rolls=rolls,
        caster_abilities=["meteor_swarm", "weird"],
        caster_pos=(1, 14),
        ally_pos=(0, 14),
        enemy_specs=[("foe1", (11, 3), 250, "humanoid"), ("foe2", (12, 3), 250, "humanoid")],
    )
    paused = _cast_area(game, caster.id, "meteor_swarm", Vec2(x=11, y=3))
    assert paused.pending_decision is not None
    game.apply(DecideAction(decision_id=paused.pending_decision.id, option_id="foes"))
    caster, foe1, foe2 = game.units[caster.id], game.units[foe1.id], game.units[foe2.id]
    assert foe1.hp == 250 - 120
    assert foe2.hp == 250 - 120  # Affected only ONCE despite overlapping spheres!

    # Weird: 10d10 Psychic + Frightened; end-of-turn fail WIS deals 5d10 Psychic
    _fresh_turn(game, caster)
    game.rng = ScriptedRng([4] * 10 + [1, 1] + [1] + [3] * 5)  # 40 Psychic initial, then 15 Psychic at turn end
    _cast_area(game, caster.id, "weird", Vec2(x=11, y=3))
    assert caster.concentrating_ability == "weird"
    assert "frightened" in foe1.conditions and "weird" in foe1.conditions
    hp_after_cast = foe1.hp
    game._c5_l4_l6_turn_end(foe1)
    assert foe1.hp == hp_after_cast - 15


def test_l9_prismatic_wall_layers_blocking_and_ordered_destruction():
    game, caster, _a, [foe] = _make_l7_l9_session(
        rolls=[20, 20, 20],
        caster_abilities=["prismatic_wall", "fire_bolt", "dispel_magic"],
        caster_pos=(7, 8),
        enemy_specs=[("foe", (7, 3), 200, "humanoid")],
    )
    # Place East-West wall along y=5 (empty row between caster y=8 and foe y=3)
    paused = _cast_area(game, caster.id, "prismatic_wall", Vec2(x=7, y=5))
    assert paused.pending_decision is not None
    game.apply(DecideAction(decision_id=paused.pending_decision.id, option_id="ew"))
    caster, foe = game.units[caster.id], game.units[foe.id]
    wall = next(a for a in caster.area_effects if a.ability_id == "prismatic_wall")
    assert wall.meta["layers"] == [1, 2, 3, 4, 5, 6, 7]
    assert caster.concentrating_ability == ""  # Non-Concentration!

    # Layer 6 (Indigo) blocks spells cast through the wall
    _fresh_turn(game, caster)
    with pytest.raises(ValueError, match="Indigo"):
        game.apply(CastAction(unit_id=caster.id, ability_id="fire_bolt", target_id=foe.id))
    caster, foe = game.units[caster.id], game.units[foe.id]
    wall = next(a for a in caster.area_effects if a.ability_id == "prismatic_wall")

    # Layers MUST be destroyed strictly in order 1..7! Trying Orange before Red fails.
    from game_spells_l7_l9.l9_spells import counter_prismatic_wall_layer
    ok_wrong, _ = counter_prismatic_wall_layer(game, wall, "strong_wind")
    assert ok_wrong is False and wall.meta["layers"] == [1, 2, 3, 4, 5, 6, 7]
    for method in ("cold_25", "strong_wind", "force_60", "passwall", "fire_25", "daylight", "dispel_magic"):
        ok, _ = counter_prismatic_wall_layer(game, wall, method)
        assert ok is True
    assert not any(a.ability_id == "prismatic_wall" for a in caster.area_effects)


def test_l9_storm_of_vengeance_five_escalating_turns():
    # Turn 1 Thunder+Deafened, T2 Acid, T3 Lightning, T4 Hail, T5+ Cold + Difficult Terrain + blocks ranged weapons
    game, druid, _a, [foe] = _make_l7_l9_session(
        rolls=[1] + [3] * 120,
        caster_kit="druid",
        caster_abilities=["storm_of_vengeance"],
        enemy_specs=[("foe", (7, 5), 400, "humanoid")],
    )
    druid.hp = druid.hp_max = 400
    foe.attack_kind = "ranged_weapon"
    foe.range_feet = 80
    _cast_area(game, druid.id, "storm_of_vengeance", Vec2(x=7, y=5))
    area = next(a for a in druid.area_effects if a.ability_id == "storm_of_vengeance")
    assert area.meta["stage"] == 1 and "deafened" in foe.conditions

    hp_after = [foe.hp]
    for expected_stage in (2, 3, 4, 5):
        game.rng = ScriptedRng([3] * 80)
        game._c5_l4_l6_turn_start(druid)
        assert area.meta["stage"] == expected_stage
        assert foe.hp < hp_after[-1]
        hp_after.append(foe.hp)

    # At Turn 5+, ground is Difficult Terrain and ranged weapon attacks are impossible!
    _, _, difficult = compute_move_layers(game, foe)
    assert (7, 5) in difficult
    assert can_attack_target(game.grid, foe, druid, set(), game.units.values()) is False


def test_l9_time_stop_consecutive_turns_and_early_break():
    # Roll 2 on 1d4 -> 2 + 1 = 3 extra consecutive turns!
    game, caster, _a, [foe] = _make_l7_l9_session(
        rolls=[2, 18, 5, 5, 5, 5, 5, 5, 5, 5],
        caster_abilities=["time_stop", "fire_bolt", "mind_blank"],
        enemy_specs=[("foe", (7, 5), 100, "humanoid")],
    )
    game.apply(CastAction(unit_id=caster.id, ability_id="time_stop"))
    assert caster.spell_modifiers["time_stop"]["turns_left"] == 3
    assert caster.action_available is False

    # End turn 1 -> caster immediately gets consecutive extra turn (turns_left: 3 -> 2), active_side stays player!
    game.apply(EndTurnAction())
    assert game.active_side == "player"
    assert caster.action_available is True
    assert caster.spell_modifiers["time_stop"]["turns_left"] == 2

    # Self-buff during stopped time does NOT break Time Stop
    game.apply(CastAction(unit_id=caster.id, ability_id="mind_blank", target_id=caster.id))
    assert "time_stop" in caster.spell_modifiers

    # Affecting another creature (casting Fire Bolt at foe) ends Time Stop immediately!
    game.apply(EndTurnAction())
    assert caster.spell_modifiers["time_stop"]["turns_left"] == 1
    game.apply(CastAction(unit_id=caster.id, ability_id="fire_bolt", target_id=foe.id))
    assert "time_stop" not in caster.spell_modifiers


def test_l9_wish_primary_mode_duplicates_any_l0_to_l8_spell():
    # Cancel before commit spends ZERO slots!
    game, caster, ally, _e = _make_l7_l9_session(
        rolls=[4, 4, 4, 4],
        caster_abilities=["wish"],
    )
    p1 = game.apply(CastAction(unit_id=caster.id, ability_id="wish"))
    assert p1.pending_decision is not None and p1.pending_decision.icon == "wish"
    game.apply(DecideAction(decision_id=p1.pending_decision.id, option_id="skip"))
    caster, ally = game.units[caster.id], game.units[ally.id]
    assert caster.spell_slots_9 == 3 and caster.action_available is True

    # Duplicate Level 7 Resurrection (1-hr cast, normally disabled in combat & 1,000 GP diamond) in 1 Action with 0 L7 slot spent!
    ally.dead = True
    ally.hp = 0
    caster.spell_slots_7 = 0
    s1 = game.apply(CastAction(unit_id=caster.id, ability_id="wish"))
    assert s1.pending_decision is not None
    s2 = game.apply(DecideAction(decision_id=s1.pending_decision.id, option_id="lvl_7"))
    assert s2.pending_decision is not None
    s3 = game.apply(DecideAction(decision_id=s2.pending_decision.id, option_id="resurrection"))
    assert s3.pending_decision is not None
    game.apply(DecideAction(decision_id=s3.pending_decision.id, option_id=ally.id))
    caster, ally = game.units[caster.id], game.units[ally.id]
    assert caster.spell_slots_9 == 2
    assert caster.spell_slots_7 == 0  # Did NOT require or spend an L7 slot!
    assert ally.dead is False and ally.hp == ally.hp_max


def test_l7_l9_snapshot_reload_persistence():
    """Verify L7–L9 slots, persistent areas, and spell modifiers survive full JSON round-trip."""
    game, caster, _a, [foe] = _make_l7_l9_session(
        rolls=[1] * 20,
        caster_abilities=["prismatic_wall", "delayed_blast_fireball", "mind_blank"],
        caster_pos=(7, 8),
        enemy_specs=[("foe", (7, 3), 200, "humanoid")],
    )
    paused = _cast_area(game, caster.id, "prismatic_wall", Vec2(x=7, y=5))
    game.apply(DecideAction(decision_id=paused.pending_decision.id, option_id="ew"))
    caster = game.units[caster.id]
    _fresh_turn(game, caster)
    game.apply(CastAction(unit_id=caster.id, ability_id="mind_blank", target_id=caster.id))

    dumped = game.to_state().model_dump_json()
    from models import GameState
    reloaded = GameState.model_validate_json(dumped)
    re_caster = next(u for u in reloaded.units if u.id == caster.id)
    assert re_caster.spell_slots_9 == 2
    assert re_caster.spell_slots_8 == 2
    assert "mind_blank" in re_caster.conditions
    wall = next(a for a in reloaded.areas if a.ability_id == "prismatic_wall")
    assert wall.meta["layers"] == [1, 2, 3, 4, 5, 6, 7]


def test_l7_l9_demo_multi_zone_full_end_turn_cycle():
    """Regression: casting multiple L7-L9 zones in ?check=c5_l7_l9 and ending turn ticks status clocks cleanly."""
    import random

    game = _L7L9Session(rng=random.Random(11))
    game.place_c5_l7_l9_demo()

    def _drain(pref: str | None = None) -> None:
        for _ in range(32):
            if game.pending_decision is not None:
                opts = game.pending_decision.options
                pick = next((o for o in opts if o.id == pref), None) if pref else None
                if pick is None:
                    pick = next((o for o in opts if o.id != "skip"), opts[0])
                game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=pick.id))
                continue
            if game._pending is not None:
                if game._pending.kind == "move":
                    game.apply(SettleMoveAction())
                else:
                    game.apply(SettleCombatAction())
                continue
            break

    for uid, aid, xy, pref in (
        ("mage-1", "forcecage", (9, 7), "cage"),
        ("cleric-1", "conjure_celestial", (6, 7), None),
        ("fighter-1", "reverse_gravity", (8, 5), None),
        ("rogue-1", "prismatic_wall", (7, 9), "ew"),
    ):
        game.apply(SelectAction(unit_id=uid))
        _drain()
        _cast_area(game, uid, aid, Vec2(x=xy[0], y=xy[1]))
        _drain(pref)

    # Every status_sources entry created by L7-L9 spells must carry valid side + rounds for turn ticking.
    for u in game.units.values():
        for eff in u.status_sources:
            assert "side" in eff and "rounds" in eff, f"Missing clock fields in {eff}"

    game.apply(EndTurnAction())
    _drain()
    assert game.active_side == "player"
    assert game.units["mage-1"].action_available is True


def test_all_11_l7_l9_exploration_spells_offer_cast_and_persist_in_blackmarsh(tmp_path):
    """Every Level 7–9 exploration spell offers, casts, validates GP/slots, and persists in Blackmarsh."""
    import random
    import campaign_packages
    from adventure import district_w5_spells
    from adventure.campaign_state import validate_snapshot
    from adventure.campaign_store import CampaignStore
    from adventure.district_state import Party
    from campaign_player import PlayerCampaignSession, project
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    l7_9_exp = sorted(district_w5_spells.BRIDGED_L7_L9_SPELLS)
    assert len(l7_9_exp) == 11

    ir, catalog, bindings, _ = campaign_packages.package()
    districts = campaign_packages.registered_districts()

    def _make_party(spell_id: str, *, dead_ally: bool = False, hurt_ally: bool = False, gold: int = 30000) -> Party:
        r_caster = finalize_character(
            CharacterDraft(name="Seraphina", species_id="human", background_id="acolyte", class_id="cleric", divine_order="thaumaturge"),
            character_id="hero-clr",
        )
        r_ally = finalize_character(
            CharacterDraft(name="Bram", species_id="human", background_id="soldier", class_id="fighter"),
            character_id="hero-ftr",
        )
        for rec, sub in ((r_caster, "life_domain"), (r_ally, "champion")):
            rec.class_level = 20
            rec.subclass = sub
            rec.hp = rec.hp_max = 120
            rec.gold_gp = 0
        r_caster.gold_gp = gold
        u_caster = unit_from_character(r_caster, (0, 0), "N", unit_id=r_caster.id)
        u_ally = unit_from_character(r_ally, (0, 0), "N", unit_id=r_ally.id)
        for u, rec in ((u_caster, r_caster), (u_ally, r_ally)):
            u.class_level = 20
            u.subclass = rec.subclass
            u.hp = u.hp_max = 120
        for lvl in range(1, 10):
            setattr(u_caster, f"spell_slots_{lvl}", 3)
            setattr(u_caster, f"spell_slots_{lvl}_max", 3)
        if spell_id not in u_caster.granted_abilities:
            u_caster.granted_abilities.append(spell_id)
        if dead_ally:
            u_ally.dead = True
            u_ally.hp = 0
            u_ally.death_round = 0
            r_ally.hp = 0
        elif hurt_ally:
            u_ally.hp = 25
            r_ally.hp = 25
        return Party(records={r_caster.id: r_caster, r_ally.id: r_ally}, units={u_caster.id: u_caster, u_ally.id: u_ally}, currency_gp=gold)

    store = CampaignStore(tmp_path)
    sess = PlayerCampaignSession.create(
        store, ir, _make_party("regenerate", hurt_ally=True),
        catalog=catalog, bindings=bindings, party_name="Blackmarsh L7-L9", districts=districts, rng=random.Random(42),
    )
    baseline = sess.state.model_copy(deep=True)

    for sp in l7_9_exp:
        st = baseline.model_copy(deep=True)
        st.revision = sess.state.revision
        st.party = _make_party(
            sp,
            dead_ally=(sp in {"resurrection", "true_resurrection"}),
            hurt_ally=(sp in {"regenerate", "mass_heal", "power_word_heal"}),
            gold=30000,
        )
        sess._work.state = st
        sess._work.rng = random.Random(42)
        view = project(sess)
        rows = [row for row in view.services if row.intent.type == "utility_spell" and row.intent.spell == sp and row.enabled]
        assert rows, f"Expected enabled Blackmarsh utility option for {sp}"
        pick = rows[0]
        assert pick.icon == sp
        sess.cast_utility(
            pick.intent.hero,
            pick.intent.spell,
            mode=pick.intent.mode,
            target=pick.intent.target,
            expected_revision=sess.state.revision,
        )
        if sp == "resurrection":
            assert sess.state.party.currency_gp == 29000
            assert not sess.state.party.units["hero-ftr"].dead
        elif sp == "true_resurrection":
            assert sess.state.party.currency_gp == 5000
            assert not sess.state.party.units["hero-ftr"].dead
        elif sp == "foresight":
            assert any("foresight" in u.conditions for u in sess.state.party.units.values())
        elif sp == "mind_blank":
            assert any("mind_blank" in u.conditions for u in sess.state.party.units.values())
        elif sp == "glibness":
            assert "glibness" in sess.state.party.units["hero-clr"].conditions
        elif sp == "antipathy_sympathy":
            assert "antipathy_sympathy" in sess.state.party.units["hero-clr"].conditions
        elif sp == "tsunami":
            assert "tsunami_prepared" in sess.state.party.units["hero-clr"].spell_modifiers
        elif sp in {"mass_heal", "power_word_heal"}:
            assert sess.state.party.units["hero-ftr"].hp == 120

        saved = store.get(sess.instance_id)
        validate_snapshot(saved.snapshot, sess)

    reloaded = PlayerCampaignSession.resume(
        store, sess.instance_id, ir, catalog=catalog, bindings=bindings, districts=districts,
    )
    assert project(reloaded).id == sess.instance_id
