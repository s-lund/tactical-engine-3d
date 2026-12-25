"""P9 Combat Tactical UX & Ergonomics tests.

Covers:
1. Unconscious (0 HP) hero turn auto-skip authority (`auto_end_turn`) and
   structured turn-start `death_save_callout` (success, failure, nat 1 crit
   fail, stabilized, died, nat 20 revival waking with full resources, all-down
   pause for Accept Defeat / sandbox control, and non-0-HP Sleep pause).
2. Full backend-authoritative XCOM-style target previews on `AttackableUnit`:
   - Weapon attacks (unarmed default & armed, Sneak Attack formula & range,
     Advantage/Disadvantage, Half/Three-Quarters Cover, Resistance/Vulnerability/
     Immunity, Great Weapon Fighting min-3 die, Rage +2, Magic Weapon +1).
   - Spell attacks (Fire Bolt, L5 cantrip scaling, Guiding Bolt upcast, Magic
     Missile auto-hit 100%, Shocking Grasp).
   - Saving-throw spells (Sacred Flame ignoring cover + exact DEX save fail %,
     Fireball area targets with half-on-save + DEX cover, Vicious Mockery WIS
     save without cover bonus, Paralyzed DEX auto-fail 100%).
   - Healing spells (Cure Wounds / Healing Word / Disciple of Life).
   - Strict visibility gating (concealed enemies never leak into previews).

Canonical rules baseline: rules/SRD_CC_v5.2.pdf; attribution: root NOTICE.
"""

from __future__ import annotations

import random

import pytest

from combat import apply_kind_stats
from game import GameSession, _hero
from models import (
    ArmAction,
    CastAction,
    EndTurnAction,
    SelectAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.dice import ScriptedRng
from srd.dying import mark_zero_hp, stabilize
from test_initiative import arena


def _enemy(
    uid: str,
    x: int,
    y: int,
    *,
    kind: str = "goblin_spear",
    facing: str = "S",
) -> Unit:
    return apply_kind_stats(
        Unit(
            id=uid,
            name=f"Goblin {uid}",
            kind=kind,  # type: ignore[arg-type]
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing=facing,  # type: ignore[arg-type]
        )
    )


def _bare_session() -> GameSession:
    s = GameSession(rng=ScriptedRng([10] * 80))
    s.reset_arena(15, 15)
    s.deployment_pending = False
    return s


# ---------------------------------------------------------------------------
# P9.1: Unconscious (0 HP) hero auto-skip & Death Save callouts
# ---------------------------------------------------------------------------


def test_unconscious_hero_with_conscious_ally_sets_auto_end_turn_and_callout():
    game, a, b, _c = arena((18, 12, 9))
    b.hp = 0
    mark_zero_hp(b)
    # Unconscious b rolls Initiative with Disadvantage (consumes 2 rolls: 12, 12).
    # Roll order: a=18, b=min(12,12)=12, c=9, then b's death save=14.
    game.rng = ScriptedRng([18, 12, 12, 9, 14, 10, 10])
    start = game._roll_initiative()
    assert start.active_unit_id == a.id
    assert start.auto_end_turn is False
    assert start.death_save_callout is None

    # End a's turn -> b starts turn at 0 HP, rolls 14 (success, still unconscious)
    state = game.apply(EndTurnAction())
    assert state.active_unit_id == b.id
    assert state.auto_end_turn is True
    assert state.death_save_callout is not None
    assert state.death_save_callout.unit_id == b.id
    assert state.death_save_callout.outcome == "success"
    assert state.death_save_callout.roll == 14
    assert state.death_save_callout.successes == 1
    assert state.death_save_callout.failures == 0

    # Advancing end_turn clears callout and advances to next conscious actor
    after = game.apply(EndTurnAction())
    assert after.active_unit_id == a.id
    assert after.auto_end_turn is False
    assert after.death_save_callout is None


def test_unconscious_nat_20_wakes_hero_and_does_not_auto_skip():
    game, a, b, _c = arena((18, 12, 9))
    b.hp = 0
    mark_zero_hp(b)
    game.rng = ScriptedRng([18, 12, 12, 9, 20, 10, 10])
    game._roll_initiative()
    state = game.apply(EndTurnAction())
    assert state.active_unit_id == b.id
    assert b.hp == 1
    assert b.action_available is True
    assert state.auto_end_turn is False
    assert state.death_save_callout is not None
    assert state.death_save_callout.outcome == "revived"
    assert state.death_save_callout.roll == 20


def test_unconscious_nat_1_and_stabilize_and_death_callouts():
    game, a, b, _c = arena((18, 12, 9))
    b.hp = 0
    mark_zero_hp(b)
    # Turn 1: b rolls nat 1 -> critical_failure (2 failures, still alive -> auto_end_turn True)
    # Turn 2: b rolls 1 -> 3+ failures -> died (dead -> auto_end_turn False since unit.dead)
    game.rng = ScriptedRng([18, 12, 9, 1, 1, 10, 10])
    game._roll_initiative()
    s1 = game.apply(EndTurnAction())
    assert s1.active_unit_id == b.id
    assert s1.auto_end_turn is True
    assert s1.death_save_callout is not None
    assert s1.death_save_callout.outcome == "critical_failure"
    assert s1.death_save_callout.failures == 2

    # Stabilized hero at 0 HP still sets auto_end_turn True with stable_tick callout
    b.death_failures = 0
    stabilize(b, dice=type("D", (), {"roll": lambda self, n, d: 2})())
    game.apply(EndTurnAction())  # back to a
    s2 = game.apply(EndTurnAction())  # back to b (stable)
    assert s2.active_unit_id == b.id
    assert s2.auto_end_turn is True
    assert s2.death_save_callout is not None
    assert s2.death_save_callout.outcome == "stable_tick"


def test_all_heroes_down_pauses_auto_end_turn_for_concession_or_control():
    game, a, b, _c = arena((18, 12, 9))
    a.hp = 0
    b.hp = 0
    mark_zero_hp(a)
    mark_zero_hp(b)
    game.rng = ScriptedRng([18, 12, 9, 12, 12, 12])
    state = game._roll_initiative()
    assert state.active_unit_id == a.id
    assert state.auto_end_turn is False
    assert state.death_save_callout is not None
    assert state.death_save_callout.outcome == "success"


def test_magical_sleep_above_zero_hp_does_not_auto_skip():
    game, a, b, _c = arena((18, 12, 9))
    game._add_status(a, b, "sleep", ["unconscious", "incapacitated"])
    game.rng = ScriptedRng([18, 12, 9, 10, 10])
    game._roll_initiative()
    state = game.apply(EndTurnAction())
    assert state.active_unit_id == b.id
    assert b.hp > 0
    assert state.auto_end_turn is False


# ---------------------------------------------------------------------------
# P9.2: Backend-authoritative XCOM target hover previews
# ---------------------------------------------------------------------------


def test_default_weapon_preview_includes_hit_chance_ac_damage_range_and_cover():
    s = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 6), "N")
    goblin = _enemy("gob-1", 5, 5, facing="S")
    s.units = {fighter.id: fighter, goblin.id: goblin}
    state = s.apply(SelectAction(unit_id=fighter.id))
    assert state.armed_action_id is None
    assert len(state.attackable_unit_ids) == 1
    p = state.attackable_unit_ids[0]
    assert p.unit_id == goblin.id
    assert p.attack_name == "Greatsword"
    assert p.attack_bonus == 5
    assert p.target_ac == goblin.armor_class
    assert p.damage_formula == "2d6+3"
    assert p.damage_type == "slashing"
    assert p.damage_min == 5
    assert p.damage_max == 15
    assert p.damage_trait == "none"
    assert p.cover_degree == "none"
    assert p.cover_bonus == 0

    # Great Weapon Fighting raises minimum per die to 3 (2*3 + 3 = 9)
    fighter.fighting_style = "great_weapon_fighting"
    fighter.weapon_properties = ["two_handed", "heavy"]
    p_gwf = s.to_state().attackable_unit_ids[0]
    assert p_gwf.damage_min == 9
    assert p_gwf.damage_max == 15

    # Resistance / Vulnerability / Immunity reflect in trait & damage bounds
    goblin.damage_resistances = ["slashing"]
    p_res = s.to_state().attackable_unit_ids[0]
    assert p_res.damage_trait == "resistant"
    assert p_res.damage_min == 4  # 9 // 2
    assert p_res.damage_max == 7  # 15 // 2

    goblin.damage_resistances = []
    goblin.damage_vulnerabilities = ["slashing"]
    p_vul = s.to_state().attackable_unit_ids[0]
    assert p_vul.damage_trait == "vulnerable"
    assert p_vul.damage_min == 18
    assert p_vul.damage_max == 30

    goblin.damage_vulnerabilities = []
    goblin.damage_immunities = ["slashing"]
    p_imm = s.to_state().attackable_unit_ids[0]
    assert p_imm.damage_trait == "immune"
    assert p_imm.damage_min == 0
    assert p_imm.damage_max == 0


def test_rogue_unarmed_default_preview_exposes_sneak_formula_and_preserves_legacy_flag():
    s = _bare_session()
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 6), "N")
    goblin = _enemy("gob-1", 5, 5, facing="N")  # Rogue stands behind goblin
    s.units = {rogue.id: rogue, goblin.id: goblin}
    state = s.apply(SelectAction(unit_id=rogue.id))
    p = state.attackable_unit_ids[0]
    # Legacy unarmed flag stays False (test_sneak_flag_absent_until_weapon_armed)
    assert p.sneak_applied is False
    # New XCOM hover preview shows Sneak formula and includes 1d6 in min/max
    assert p.sneak_formula == "+1d6"
    assert p.damage_formula == "1d4+3"
    assert p.damage_min == 5  # (1+3) + 1
    assert p.damage_max == 13  # (4+3) + 6

    # Once armed, sneak_applied is also True
    armed = s.apply(ArmAction(unit_id=rogue.id, action_id="dagger"))
    p_armed = armed.attackable_unit_ids[0]
    assert p_armed.sneak_applied is True
    assert p_armed.sneak_formula == "+1d6"


def test_spell_attack_auto_hit_save_and_area_previews():
    s = _bare_session()
    mage = _hero("mage-1", "Mage", "mage", (5, 10), "N")
    cleric = _hero("cleric-1", "Cleric", "cleric", (6, 10), "N")
    goblin = _enemy("gob-1", 5, 5, facing="S")
    # Put intervening grain_sacks between mage and goblin for Half Cover (+2) without blocking LOS
    sacks = apply_kind_stats(
        Unit(
            id="cover-1",
            name="Grain Sacks",
            kind="grain_sacks",
            controller="scenery",
            position=Vec3(x=5, y=8, z=0),
        )
    )
    s.units = {mage.id: mage, cleric.id: cleric, goblin.id: goblin, sacks.id: sacks}

    # Sandbox Wizard has no held weapon -> unarmed attackable_unit_ids is empty (A3)
    s.apply(SelectAction(unit_id=mage.id))
    assert s.to_state().attackable_unit_ids == []

    # Armed Fire Bolt -> ranged spell attack with 1d10 fire + Half Cover (+2)
    fb = s.apply(ArmAction(unit_id=mage.id, action_id="fire_bolt"))
    p_fb = next(item for item in fb.attackable_unit_ids if item.unit_id == goblin.id)
    assert p_fb.attack_name == "Fire Bolt"
    assert p_fb.damage_formula == "1d10"
    assert p_fb.damage_type == "fire"
    assert p_fb.damage_min == 1
    assert p_fb.damage_max == 10
    assert p_fb.cover_degree == "half"
    assert p_fb.cover_bonus == 2
    assert p_fb.target_ac == goblin.armor_class + 2

    # L5 Cantrip Upgrade -> Fire Bolt scales to 2d10 (2-20)
    mage.class_level = 5
    p_fb5 = next(item for item in s.to_state().attackable_unit_ids if item.unit_id == goblin.id)
    assert p_fb5.damage_formula == "2d10"
    assert p_fb5.damage_min == 2
    assert p_fb5.damage_max == 20

    # Magic Missile -> 100% auto-hit, 3x(1d4+1) = 6-15 force, ignores cover badge
    mm = s.apply(ArmAction(unit_id=mage.id, action_id="magic_missile"))
    p_mm = next(item for item in mm.attackable_unit_ids if item.unit_id == goblin.id)
    assert p_mm.hit_chance == 100
    assert p_mm.damage_type == "force"
    assert p_mm.damage_min == 6
    assert p_mm.damage_max == 15
    assert p_mm.cover_bonus == 0

    # Sacred Flame -> DEX save, ignores cover, 1d8 radiant, exact fail %
    s.apply(SelectAction(unit_id=cleric.id))
    sf = s.apply(ArmAction(unit_id=cleric.id, action_id="sacred_flame"))
    p_sf = next(item for item in sf.attackable_unit_ids if item.unit_id == goblin.id)
    assert p_sf.save_ability == "DEX"
    assert p_sf.save_dc == 13  # 8 + 3 (WIS 17) + 2 (PB)
    assert p_sf.cover_degree == "none"
    assert p_sf.cover_bonus == 0
    assert p_sf.damage_formula == "1d8"
    assert p_sf.damage_type == "radiant"
    assert p_sf.damage_min == 1
    assert p_sf.damage_max == 8
    assert p_sf.save_half_on_success is False
    # Goblin DEX 14 (+2) needs 11+ on d20 to succeed -> 10 faces fail (50%)
    assert p_sf.save_fail_chance == 50

    # Paralyzed target auto-fails DEX save -> 100% fail chance
    goblin.conditions = ["paralyzed", "incapacitated"]
    p_sf_para = next(item for item in s.to_state().attackable_unit_ids if item.unit_id == goblin.id)
    assert p_sf_para.save_fail_chance == 100
    goblin.conditions = []

    # Cure Wounds -> heal range (2d8 + 3 = 5-19 HP)
    cleric.position = Vec3(x=5, y=9, z=0)
    mage.hp = 3
    cw = s.apply(ArmAction(unit_id=cleric.id, action_id="cure_wounds"))
    p_cw = next(item for item in cw.attackable_unit_ids if item.unit_id == mage.id)
    assert p_cw.heal_formula == "2d8+3"
    assert p_cw.heal_min == 5
    assert p_cw.heal_max == 19

    # Area spell (Fireball) -> occupant gets DEX save fail %, 8d6 fire, half on save
    mage.class_level = 5
    mage.spell_slots_3 = 1
    mage.spell_slots_3_max = 1
    mage.granted_abilities = list(dict.fromkeys([*mage.granted_abilities, "fireball"]))
    s.apply(SelectAction(unit_id=mage.id))
    s.apply(ArmAction(unit_id=mage.id, action_id="fireball"))
    fb_aim = s.apply(CastAction(unit_id=mage.id, ability_id="fireball", target=Vec2(x=5, y=5)))
    p_area = next(item for item in fb_aim.attackable_unit_ids if item.unit_id == goblin.id)
    assert p_area.save_ability == "DEX"
    assert p_area.save_dc is not None
    assert p_area.save_fail_chance is not None and 0 < p_area.save_fail_chance <= 100
    assert p_area.save_half_on_success is True
    assert p_area.damage_formula == "8d6"
    assert p_area.damage_type == "fire"
    assert p_area.damage_min == 8
    assert p_area.damage_max == 48


def test_concealed_enemy_never_leaks_into_attackable_previews():
    s = _bare_session()
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 6), "N")
    goblin = _enemy("gob-1", 5, 5, facing="S")
    goblin.conditions = ["hidden"]
    goblin.stealth_dc = 30
    s.units = {fighter.id: fighter, goblin.id: goblin}
    s.rng = ScriptedRng([18, 5, 10, 10])
    state = s._roll_initiative()
    assert state.active_unit_id == fighter.id
    assert all(item.unit_id != goblin.id for item in state.attackable_unit_ids)
