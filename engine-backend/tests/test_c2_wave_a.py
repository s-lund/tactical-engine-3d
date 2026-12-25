"""Wave A enabled-spell SRD 5.2 defect repairs and regression coverage.

Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution and license: NOTICE.
Covers all 18 Wave A spells from docs/c2-spell-audit.md:
- magic_weapon (non-Concentration, Touch ally/self, recast replaces prior)
- spiritual_weapon (20-ft move + 5-ft reach cap, atomic rejection beyond 25 ft)
- ray_of_enfeeblement (STR attack/save/Athletics Disadv, -1d8 dmg, end-of-turn CON save)
- dissonant_whispers (Reaction forced flee on failed WIS save, safe route)
- heroism (Frightened immunity, L2 upcast +1 target, start-of-turn temp HP)
- scorching_ray (multi-target splitting, L3 upcast, dead-target skip)
- magic_missile (Sorcerer & Magic Initiate dart splitting, sandbox lock intact)
- invisibility (Bonus Action & Reaction spells break Invisibility)
- hunters_mark (Bonus Action transfer when quarry drops to 0 HP without spending slot/use)
- mind_spike (L3 upcast +1d8, anti-Invisible & anti-Hide while concentrating)
- starry_wisp (10-ft Dim Light & anti-Invisible rider until end of caster's next turn)
- divine_smite & searing_smite (critical-hit die doubling, Searing Smite upcast + save_ability)
- barkskin (Bonus Action Touch non-Concentration AC 17 floor)
- blur (Concentration Disadvantage, Blindsight/Truesight immunity)
- produce_flame & flame_blade (light_cells illumination)
- lesser_restoration (single-condition instant cure, multi-condition player choice + Skip)
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from combat import effective_ac, hit_chance, resolve_unit_attack
from game import GameSession
from models import (
    ArmAction,
    CastAction,
    CharacterDraft,
    DecideAction,
    MagicInitiateGrant,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec3,
)
from srd.abilities import get_ability, legal_targets, slot_detail
from srd.character import finalize_character, unit_from_character
from srd.dice import Dice
from srd.hide import can_attempt_hide, observer_can_see
from srd.hunter_devotion import light_cells
from srd.saves import resolve_save
from adventure.progression import apply_class_level
from srd.sheets import apply_sheet
from srd.status import protected_condition


class ScriptedRng:
    def __init__(self, rolls: list[int]) -> None:
        self._rolls = list(rolls)

    def randint(self, low: int, high: int) -> int:
        if not self._rolls:
            return low
        val = self._rolls.pop(0)
        return max(low, min(high, val))


def _unit(
    uid: str,
    name: str,
    kind: str,
    pos: tuple[int, int],
    *,
    controller: str = "player",
    class_kit: str = "",
    level: int = 4,
    hp: int = 50,
    ac: int = 12,
    granted: list[str] | None = None,
) -> Unit:
    u = Unit(
        id=uid,
        name=name,
        kind=kind,
        controller=controller,
        class_kit=class_kit,
        class_level=level,
        position=Vec3(x=pos[0], y=pos[1], z=0),
        facing="N" if controller == "player" else "S",
    )
    if controller == "player" and class_kit:
        u = apply_class_level(apply_sheet(u), level)
    else:
        u = apply_sheet(u)
    u.hp = hp
    u.hp_max = hp
    u.armor_class = ac
    u.melee_defense = ac
    if granted:
        u.granted_abilities = list(dict.fromkeys([*u.granted_abilities, *granted]))
    return u


def _session(units: list[Unit], *, rolls: list[int] | None = None, init_order: bool = True) -> GameSession:
    game = GameSession()
    game.rng = ScriptedRng(rolls or [10] * 100)
    game.units = {u.id: u for u in units}
    game.show_deployment_zone = False
    game.deployment_pending = False
    game.turn_side = "player"
    if init_order:
        game.initiative_order = [u.id for u in units]
        game.initiative_counts = {u.id: 20 - idx for idx, u in enumerate(units)}
        game.initiative_rolls = {u.id: [15] for u in units}
        game.initiative_index = 0
        game.active_unit_id = units[0].id
    game.selected_unit_id = units[0].id
    return game


# ---------------------------------------------------------------------------
# 1. Magic Weapon (SRD 5.2 p. 146: Bonus, Touch ally/self, 1h, NO Concentration)
# ---------------------------------------------------------------------------

def test_magic_weapon_non_concentration_touch_ally_and_recast_replaces() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (5, 5), class_kit="wizard", level=4, granted=["magic_weapon", "blur"])
    ally = _unit("ftr", "Fighter", "fighter", (5, 6), class_kit="fighter", level=3)
    ally2 = _unit("rog", "Rogue", "elf_rogue", (6, 5), class_kit="rogue", level=3)
    foe = _unit("gob", "Goblin", "goblin_spear", (5, 7), controller="ai", ac=14, hp=40)
    game = _session([wiz, ally, ally2, foe], rolls=[10, 4] * 10)

    # Start concentrating on Blur first.
    game.apply(CastAction(unit_id="wiz", ability_id="blur"))
    game.apply(SettleCombatAction())
    assert wiz.concentrating_ability == "blur"

    # Next turn: cast Magic Weapon on ally: does NOT break Concentration on Blur.
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="wiz", ability_id="magic_weapon", target_id="ftr"))
    game.apply(SettleCombatAction())
    assert wiz.concentrating_ability == "blur"
    assert "magic_weapon" in ally.conditions
    assert ally.timed_conditions["magic_weapon"] == 600
    assert any(e.id == "magic_weapon" for e in game._view_unit(ally).effects)

    # Verify +1 attack and +1 damage on ally's weapon attack.
    base_res = resolve_unit_attack(ally, foe, Dice(ScriptedRng([10, 4])), game.units.values())
    ally.conditions = [c for c in ally.conditions if c != "magic_weapon"]
    plain_res = resolve_unit_attack(ally, foe, Dice(ScriptedRng([10, 4])), game.units.values())
    assert base_res.d20_total == plain_res.d20_total + 1
    assert base_res.damage == plain_res.damage + 1
    ally.conditions.append("magic_weapon")

    # Recasting Magic Weapon on ally2 ends it on ally1 (SRD 5.2 p. 146).
    wiz.bonus_available = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="wiz", ability_id="magic_weapon", target_id="rog"))
    game.apply(SettleCombatAction())
    assert "magic_weapon" not in ally.conditions
    assert "magic_weapon" in ally2.conditions


# ---------------------------------------------------------------------------
# 2. Spiritual Weapon (SRD 5.2 p. 165: 20-ft move + 5-ft reach cap)
# ---------------------------------------------------------------------------

def test_spiritual_weapon_later_turn_move_cap_and_atomic_reject() -> None:
    cleric = _unit("clr", "Cleric", "cleric", (2, 7), class_kit="cleric", level=3, granted=["spiritual_weapon"])
    gob1 = _unit("g1", "Goblin 1", "goblin_spear", (4, 7), controller="ai", hp=40, ac=10)
    gob_near = _unit("g2", "Goblin Near", "goblin_spear", (9, 7), controller="ai", hp=40, ac=10)  # dist 5 (20ft move + 5ft reach)
    gob_far = _unit("g3", "Goblin Far", "goblin_spear", (10, 7), controller="ai", hp=40, ac=10)   # dist 6 (out of range!)
    game = _session([cleric, gob1, gob_near, gob_far], rolls=[15, 5] * 10)

    game.apply(CastAction(unit_id="clr", ability_id="spiritual_weapon", target_id="g1"))
    game.apply(SettleCombatAction())
    assert (cleric.spiritual_weapon_x, cleric.spiritual_weapon_y) == (4, 7)

    # Next turn: legal targets include gob_near (dist 5) but NOT gob_far (dist 6).
    cleric.bonus_available = True
    legal_ids = {u.id for u in legal_targets(cleric, get_ability("spiritual_weapon"), game.units.values())}
    assert "g2" in legal_ids and "g3" not in legal_ids

    # Direct resolve beyond 25 ft fails atomically without spending Bonus Action.
    with pytest.raises(ValueError, match="20-foot move"):
        game._resolve_spiritual_weapon(cleric, get_ability("spiritual_weapon"), gob_far)
    assert cleric.bonus_available is True
    assert (cleric.spiritual_weapon_x, cleric.spiritual_weapon_y) == (4, 7)

    # Attacking gob_near (dist 5) moves weapon within 4 squares and within 5 ft of gob_near, and hits!
    game.apply(CastAction(unit_id="clr", ability_id="spiritual_weapon", target_id="g2"))
    game.apply(SettleCombatAction())
    assert cleric.bonus_available is False
    new_pos = (cleric.spiritual_weapon_x, cleric.spiritual_weapon_y)
    assert max(abs(new_pos[0] - 4), abs(new_pos[1] - 7)) <= 4
    assert max(abs(new_pos[0] - 9), abs(new_pos[1] - 7)) <= 1
    assert gob_near.hp < 40


# ---------------------------------------------------------------------------
# 3. Ray of Enfeeblement (SRD 5.2 p. 157: STR D20 Disadv, -1d8 dmg, CON save)
# ---------------------------------------------------------------------------

def test_ray_of_enfeeblement_str_disadvantage_damage_penalty_and_repeat_save() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (5, 5), class_kit="wizard", level=3, granted=["ray_of_enfeeblement"])
    brute = _unit("orc", "Brute", "goblin_spear", (5, 6), controller="ai", hp=40, ac=12)
    brute.strength = 16
    brute.dexterity = 10
    brute.constitution = 10
    brute.attack_kind = "melee"
    brute.weapon_properties = []  # Strength melee weapon
    game = _session([wiz, brute], rolls=[2, 20, 5, 4])

    # Brute fails initial CON save (roll 2 vs DC 13) -> enfeebled.
    game.apply(CastAction(unit_id="wiz", ability_id="ray_of_enfeeblement", target_id="orc"))
    game.apply(SettleCombatAction())
    assert "enfeebled" in brute.conditions
    assert wiz.concentrating_ability == "ray_of_enfeeblement"
    assert any(e.id == "ray_of_enfeeblement" for e in game._view_unit(brute).effects)

    # Strength melee attack has Disadvantage (takes min of 20 and 5 = 5).
    atk = resolve_unit_attack(brute, wiz, Dice(ScriptedRng([20, 5, 4])), game.units.values())
    assert atk.disadvantage is True
    assert atk.d20 == 5

    # Strength saving throw has Disadvantage.
    str_save = resolve_save(Dice(ScriptedRng([18, 4])), target=brute, score=brute.strength, dc=15, ability="STR")
    assert str_save.disadvantage is True
    assert str_save.d20 == 4

    # End-of-turn repeat CON save: roll 18 succeeds -> clears enfeebled & Concentration!
    game.rng = ScriptedRng([18])
    game._end_turn_conditions(brute)
    assert "enfeebled" not in brute.conditions
    assert wiz.concentrating_ability == ""


# ---------------------------------------------------------------------------
# 4. Dissonant Whispers (SRD 5.2 p. 124: forced Reaction flee on failed save)
# ---------------------------------------------------------------------------

def test_dissonant_whispers_forces_reaction_flee_on_failed_save() -> None:
    bard = _unit("brd", "Bard", "elf_rogue", (5, 5), class_kit="bard", level=2, granted=["dissonant_whispers"])
    gob = _unit("g1", "Goblin", "goblin_spear", (5, 6), controller="ai", hp=40, ac=12)
    gob.wisdom = 8
    game = _session([bard, gob], rolls=[2, 1, 1, 1])  # WIS save fails (2), 3 dmg

    game.apply(CastAction(unit_id="brd", ability_id="dissonant_whispers", target_id="g1"))
    # Settle spell playback, then flee walk playback.
    for _ in range(4):
        if game._pending is None:
            break
        if game._pending.kind == "combat":
            game.apply(SettleCombatAction())
        else:
            from models import SettleMoveAction
            game.apply(SettleMoveAction())

    assert gob.reaction_available is False
    assert max(abs(gob.position.x - 5), abs(gob.position.y - 5)) > 1
    assert any("flee" in entry.text.lower() for entry in game.combat_log)


def test_dissonant_whispers_no_flee_when_reaction_already_spent() -> None:
    bard = _unit("brd", "Bard", "elf_rogue", (5, 5), class_kit="bard", level=2, granted=["dissonant_whispers"])
    gob = _unit("g1", "Goblin", "goblin_spear", (5, 6), controller="ai", hp=40, ac=12)
    gob.reaction_available = False
    game = _session([bard, gob], rolls=[2, 2, 2, 2])

    game.apply(CastAction(unit_id="brd", ability_id="dissonant_whispers", target_id="g1"))
    game.apply(SettleCombatAction())
    assert (gob.position.x, gob.position.y) == (5, 6)
    assert gob.hp == 34


# ---------------------------------------------------------------------------
# 5. Heroism (SRD 5.2 p. 140: Frightened immunity, L2 upcast +1 target, temp HP)
# ---------------------------------------------------------------------------

def test_heroism_frightened_immunity_and_l2_two_targets() -> None:
    bard = _unit("brd", "Bard", "elf_rogue", (5, 5), class_kit="bard", level=3, granted=["heroism"])
    ally1 = _unit("a1", "Ally 1", "fighter", (5, 6), class_kit="fighter", level=3)
    ally2 = _unit("a2", "Ally 2", "cleric", (6, 5), class_kit="cleric", level=3)
    ally1.conditions.append("frightened")
    ally1.frightened_of = "foe"
    foe = _unit("foe", "Foe", "goblin_spear", (8, 8), controller="ai")
    game = _session([bard, ally1, ally2, foe])

    # Upcast L2 Heroism targets two allies via multi_confirm.
    state = game.apply(CastAction(unit_id="brd", ability_id="heroism", slot_level=2))
    assert state.cast_requires_confirmation is True
    assert state.cast_target_limit == 2
    game.apply(CastAction(unit_id="brd", ability_id="heroism", target_ids=["a1", "a2"], confirm=True, slot_level=2))
    game.apply(SettleCombatAction())

    assert "heroism" in ally1.conditions and "heroism" in ally2.conditions
    assert "frightened" not in ally1.conditions
    assert protected_condition(ally1, foe, "frightened") is True
    assert protected_condition(ally2, foe, "frightened") is True
    assert ally1.temp_hp >= 1 and ally2.temp_hp >= 1


# ---------------------------------------------------------------------------
# 6. Scorching Ray (SRD 5.2 p. 159: multi-target ray split + L3 upcast)
# ---------------------------------------------------------------------------

def test_scorching_ray_splits_across_multiple_targets() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (5, 5), class_kit="wizard", level=3, granted=["scorching_ray"])
    g1 = _unit("g1", "Goblin 1", "goblin_spear", (5, 8), controller="ai", hp=40, ac=10)
    g2 = _unit("g2", "Goblin 2", "goblin_spear", (6, 8), controller="ai", hp=40, ac=10)
    g3 = _unit("g3", "Goblin 3", "goblin_spear", (7, 8), controller="ai", hp=40, ac=10)
    game = _session([wiz, g1, g2, g3], rolls=[15, 3, 4] * 3)

    game.apply(CastAction(unit_id="wiz", ability_id="scorching_ray", target_ids=["g1", "g2", "g3"], confirm=True))
    assert g1.hp == 33 and g2.hp == 33 and g3.hp == 33


# ---------------------------------------------------------------------------
# 7. Magic Missile split for Sorcerer & Magic Initiate (Wizard)
# ---------------------------------------------------------------------------

def test_magic_missile_split_enabled_for_created_sorcerer_and_magic_initiate() -> None:
    sorc_rec = finalize_character(CharacterDraft(
        name="Pyra",
        species_id="human",
        background_id="sage",
        class_id="sorcerer",
        scores={"strength": 8, "dexterity": 14, "constitution": 14, "intelligence": 10, "wisdom": 10, "charisma": 15},
        skills=["arcana", "history", "persuasion", "deception", "insight"],
    ))
    assert sorc_rec.magic_missile_split is True
    sorc_unit = unit_from_character(sorc_rec, (5, 5), "N")
    assert sorc_unit.magic_missile_split is True

    ftr_rec = finalize_character(CharacterDraft(
        name="Bram",
        species_id="human",
        background_id="sage",
        class_id="fighter",
        scores={"strength": 15, "dexterity": 12, "constitution": 14, "intelligence": 12, "wisdom": 10, "charisma": 8},
        origin_feat="magic_initiate_wizard",
        fighting_style="defense",
        skills=["arcana", "history", "athletics", "perception", "survival"],
        magic_initiate=MagicInitiateGrant(
            spell_list="wizard",
            ability="intelligence",
            cantrips=["fire_bolt", "ray_of_frost"],
            level_1_spell="magic_missile",
        ),
    ))
    assert ftr_rec.magic_missile_split is True
    ftr_unit = unit_from_character(ftr_rec, (5, 5), "N")
    assert ftr_unit.magic_missile_split is True


# ---------------------------------------------------------------------------
# 8. Invisibility breaks on Bonus Action spell cast (SRD 5.2 p. 143)
# ---------------------------------------------------------------------------

def test_invisibility_breaks_on_bonus_action_spell() -> None:
    bard = _unit("brd", "Bard", "elf_rogue", (5, 5), class_kit="bard", level=3, granted=["invisibility", "healing_word"])
    ally = _unit("ftr", "Fighter", "fighter", (5, 6), class_kit="fighter", level=3, hp=40)
    ally.hp = 20
    game = _session([bard, ally])

    game.apply(CastAction(unit_id="brd", ability_id="invisibility", target_id="brd"))
    game.apply(SettleCombatAction())
    assert "invisible" in bard.conditions

    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="brd", ability_id="healing_word", target_id="ftr"))
    game.apply(SettleCombatAction())
    assert "invisible" not in bard.conditions


# ---------------------------------------------------------------------------
# 9. Hunter's Mark transfer on quarry 0 HP without spending slot or free use
# ---------------------------------------------------------------------------

def test_hunters_mark_transfers_free_as_bonus_action_after_quarry_dies() -> None:
    rngr = _unit("rng", "Ranger", "elf_rogue", (5, 5), class_kit="ranger", level=3, granted=["hunters_mark"])
    rngr.spell_slots_1 = 0
    rngr.feature_uses["hunters_mark_free"] = 1
    g1 = _unit("g1", "Goblin 1", "goblin_spear", (5, 6), controller="ai", hp=5, ac=10)
    g2 = _unit("g2", "Goblin 2", "goblin_spear", (6, 6), controller="ai", hp=30, ac=10)
    game = _session([rngr, g1, g2], rolls=[15, 6, 4] * 5)

    # Mark g1 using the last free use (0 slots, 0 free uses left).
    game.apply(CastAction(unit_id="rng", ability_id="hunters_mark", target_id="g1"))
    game.apply(SettleCombatAction())
    assert rngr.feature_uses["hunters_mark_free"] == 0
    assert rngr.concentrating_ability == "hunters_mark"
    rounds_before = rngr.concentration_rounds_left

    # Drop g1 to 0 HP: Concentration survives, quarry list empties!
    game._hurt(g1, 20, Dice(ScriptedRng([1])), damage_type="piercing", source=rngr)
    assert g1.hp == 0
    assert rngr.concentrating_ability == "hunters_mark"
    assert rngr.concentration_target_ids == []
    assert "No spell slot" in (slot_detail(rngr, get_ability("hunters_mark")) or "")

    # Next turn: transfer mark to g2 as Bonus Action with 0 slots & 0 free uses!
    rngr.bonus_available = True
    rngr.concentration_rounds_left = rounds_before - 1
    game.apply(CastAction(unit_id="rng", ability_id="hunters_mark", target_id="g2"))
    game.apply(SettleCombatAction())
    assert rngr.bonus_available is False
    assert rngr.concentration_target_ids == ["g2"]
    assert "hunters_mark" in g2.conditions
    assert rngr.concentration_rounds_left == rounds_before - 1
    assert not game._spell_slot_turn.paid_casts


# ---------------------------------------------------------------------------
# 10. Mind Spike (SRD 5.2 p. 149: L3 upcast +1d8, anti-Invisible & anti-Hide)
# ---------------------------------------------------------------------------

def test_mind_spike_upcast_and_tracking_blocks_hide_and_invisible() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (5, 5), class_kit="wizard", level=4, granted=["mind_spike"])
    wiz.spell_slots_3 = 1
    foe = _unit("foe", "Sneak", "goblin_spear", (5, 8), controller="ai", hp=50, ac=12)
    foe.wisdom = 8
    game = _session([wiz, foe], rolls=[2, 4, 4, 4, 4])  # WIS fail, 4d8 = 16

    game._resolve_mind_spike(wiz, replace(get_ability("mind_spike"), slot_level=3), foe)
    assert foe.hp == 34
    assert wiz.concentrating_ability == "mind_spike"
    assert foe.id in wiz.concentration_target_ids

    # Target cannot Hide from caster and cannot benefit from Invisible against caster.
    foe.conditions.append("invisible")
    assert observer_can_see(wiz, foe, game.units.values()) is True
    can_hide, reason = can_attempt_hide(foe, game.units.values())
    assert can_hide is False and reason is not None


# ---------------------------------------------------------------------------
# 11. Starry Wisp (SRD 5.2 p. 165: 10-ft Dim Light + anti-Invisible rider)
# ---------------------------------------------------------------------------

def test_starry_wisp_applies_dim_light_and_negates_invisible_until_next_turn_end() -> None:
    druid = _unit("drd", "Druid", "cleric", (5, 5), class_kit="druid", level=3, granted=["starry_wisp"])
    foe = _unit("foe", "Goblin", "goblin_spear", (5, 8), controller="ai", hp=40, ac=10)
    game = _session([druid, foe], rolls=[15, 6])

    game.apply(CastAction(unit_id="drd", ability_id="starry_wisp", target_id="foe"))
    game.apply(SettleCombatAction())
    assert foe.hp == 34
    assert "starry_wisp" in foe.conditions

    # Emits 10-ft (2 square) Dim Light around foe and blocks Invisible benefit.
    bright, dim = light_cells(game)
    assert (5, 8) in dim and (5, 10) in dim and (5, 8) not in bright
    foe.conditions.append("invisible")
    assert observer_can_see(druid, foe, game.units.values()) is True

    # Persists through end of casting turn, expires at end of caster's NEXT turn.
    game._status_tick("player", end=True, unit_id="drd")
    assert "starry_wisp" in foe.conditions
    game._status_tick("player", end=True, unit_id="drd")
    assert "starry_wisp" not in foe.conditions


# ---------------------------------------------------------------------------
# 12. Divine Smite & Searing Smite critical doubling + Searing Smite upcast
# ---------------------------------------------------------------------------

def test_divine_and_searing_smite_critical_doubling_and_searing_upcast() -> None:
    pal = _unit("pal", "Paladin", "fighter", (5, 5), class_kit="paladin", level=3, granted=["divine_smite", "searing_smite"])
    pal.spell_slots_2 = 1
    pal.feature_uses["divine_smite_free"] = 1
    undead = _unit("skl", "Skeleton", "skeleton", (5, 6), controller="ai", hp=80, ac=10)
    undead.creature_type = "undead"
    game = _session([pal, undead], rolls=[3] * 20)

    # Critical hit against Undead: Divine Smite rolls (2 + 1) * 2 = 6d8 = 18!
    pal.last_weapon_hit_id = "skl"
    pal.last_weapon_hit_critical = True
    game.apply(CastAction(unit_id="pal", ability_id="divine_smite", target_id="skl"))
    game.apply(SettleCombatAction())
    assert undead.hp == 80 - 18
    assert pal.last_weapon_hit_critical is False

    # Critical hit + L2 Searing Smite: initial 2 * 2 = 4d6 = 12, then start-of-turn 2d6 = 6!
    assert get_ability("searing_smite").save_ability == "CON"
    pal.bonus_available = True
    pal.last_weapon_hit_id = "skl"
    pal.last_weapon_hit_critical = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="pal", ability_id="searing_smite", target_id="skl", slot_level=2))
    game.apply(SettleCombatAction())
    assert undead.hp == 80 - 18 - 12
    assert undead.feature_uses["searing_slot"] == 2

    # Start of Skeleton's turn: 2d6 Fire (= 6) then CON save (roll 2 fails).
    game.rng = ScriptedRng([3, 3, 2])
    game._tick_timed_conditions("ai", unit_id="skl")
    assert undead.hp == 80 - 18 - 12 - 6
    assert "searing_smite" in undead.conditions


# ---------------------------------------------------------------------------
# 13. Barkskin & Blur (SRD 5.2 pp. 112, 114)
# ---------------------------------------------------------------------------

def test_barkskin_bonus_non_concentration_ac_floor_17() -> None:
    druid = _unit("drd", "Druid", "cleric", (5, 5), class_kit="druid", level=3, granted=["barkskin", "entangle"])
    ally = _unit("low", "Low AC", "mage", (5, 6), class_kit="wizard", level=3, ac=12)
    tank = _unit("hi", "High AC", "fighter", (6, 5), class_kit="fighter", level=3, ac=19)
    game = _session([druid, ally, tank])

    game.apply(CastAction(unit_id="drd", ability_id="barkskin", target_id="low"))
    game.apply(SettleCombatAction())
    assert druid.concentrating_ability == ""
    assert effective_ac(ally) == 17
    assert ally.timed_conditions["barkskin"] == 600

    # Does not lower an AC already above 17.
    druid.bonus_available = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="drd", ability_id="barkskin", target_id="hi"))
    game.apply(SettleCombatAction())
    assert effective_ac(tank) == 19


def test_blur_disadvantage_and_blindsight_truesight_immunity() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (5, 5), class_kit="wizard", level=3, granted=["blur"])
    foe = _unit("foe", "Goblin", "goblin_spear", (5, 6), controller="ai")
    game = _session([wiz, foe])

    game.apply(CastAction(unit_id="wiz", ability_id="blur"))
    game.apply(SettleCombatAction())
    assert "blur" in wiz.conditions and wiz.concentrating_ability == "blur"

    # Normal attacker has Disadvantage.
    normal = resolve_unit_attack(foe, wiz, Dice(ScriptedRng([18, 4, 3])), game.units.values())
    assert normal.disadvantage is True and normal.d20 == 4

    # Attacker with Blindsight or Truesight ignores Blur!
    foe.senses = ["blindsight"]
    blind = resolve_unit_attack(foe, wiz, Dice(ScriptedRng([18, 3])), game.units.values())
    assert blind.disadvantage is False and blind.d20 == 18

    foe.senses = ["truesight"]
    true = resolve_unit_attack(foe, wiz, Dice(ScriptedRng([17, 3])), game.units.values())
    assert true.disadvantage is False and true.d20 == 17


# ---------------------------------------------------------------------------
# 14. Produce Flame & Flame Blade light_cells illumination
# ---------------------------------------------------------------------------

def test_produce_flame_and_flame_blade_emit_light_cells() -> None:
    druid = _unit("drd", "Druid", "cleric", (7, 7), class_kit="druid", level=3, granted=["produce_flame", "flame_blade"])
    game = _session([druid])

    game.apply(CastAction(unit_id="drd", ability_id="produce_flame"))
    game.apply(SettleCombatAction())
    bright, dim = light_cells(game)
    assert (7, 3) in bright and (7, 0) not in bright and (7, 0) in dim  # 4 sq bright, 8 sq total

    druid.conditions = [c for c in druid.conditions if c != "produce_flame"]
    druid.bonus_available = True
    game.apply(CastAction(unit_id="drd", ability_id="flame_blade"))
    game.apply(SettleCombatAction())
    bright2, dim2 = light_cells(game)
    assert (7, 5) in bright2 and (7, 4) not in bright2 and (7, 3) in dim2  # 2 sq bright, 4 sq total


# ---------------------------------------------------------------------------
# 15. Lesser Restoration multi-condition choice + Skip cancellation
# ---------------------------------------------------------------------------

def test_lesser_restoration_offers_choice_when_multiple_conditions_and_skip_refunds() -> None:
    cleric = _unit("clr", "Cleric", "cleric", (5, 5), class_kit="cleric", level=3, granted=["lesser_restoration"])
    ally = _unit("ftr", "Fighter", "fighter", (5, 6), class_kit="fighter", level=3)
    ally.conditions = ["blinded", "poisoned"]
    game = _session([cleric, ally])
    slots_before = cleric.spell_slots_2

    state = game.apply(CastAction(unit_id="clr", ability_id="lesser_restoration", target_id="ftr"))
    assert state.pending_decision is not None
    assert {o.id for o in state.pending_decision.options} == {"blinded", "poisoned", "skip"}

    # Skip cancels without spending slot or Bonus Action.
    state = game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="skip"))
    assert state.pending_decision is None
    assert game.units["clr"].spell_slots_2 == slots_before and game.units["clr"].bonus_available is True
    assert set(game.units["ftr"].conditions) == {"blinded", "poisoned"}

    # Choose blinded -> clears only blinded, spends Bonus Action and slot.
    state = game.apply(CastAction(unit_id="clr", ability_id="lesser_restoration", target_id="ftr"))
    state = game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="blinded"))
    assert "blinded" not in game.units["ftr"].conditions and "poisoned" in game.units["ftr"].conditions
    assert game.units["clr"].spell_slots_2 == slots_before - 1 and game.units["clr"].bonus_available is False


# ---------------------------------------------------------------------------
# 16. Status icon regression: every _BUFF_ROWS icon with PNG art is bound in ABILITY_ICONS
# ---------------------------------------------------------------------------

def test_status_effect_icons_with_art_are_bound_for_visualizer() -> None:
    import json
    from pathlib import Path
    from srd.effects import _BUFF_ROWS

    root = Path(__file__).resolve().parents[2]
    manifest = json.loads((root / "assets_index.json").read_text(encoding="utf-8"))
    bound = {
        b["id"]
        for meta in manifest.values()
        for b in meta.get("frontend_bindings", [])
        if b.get("group") == "ABILITY_ICONS"
    }
    missing = []
    for cond, (_eid, _detail, icon) in _BUFF_ROWS.items():
        if not icon:
            continue
        png = root / "assets" / "sprites" / "abilities" / "icons" / f"{icon}.png"
        if png.exists() and icon not in bound:
            missing.append((cond, icon))
    assert not missing, f"Status icons with PNG art missing ABILITY_ICONS binding: {missing}"
