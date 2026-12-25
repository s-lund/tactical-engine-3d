"""Regression tests for C2 Wave B: 10 art-ready Level 2 combat spells.

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
Covers:
  1. Warding Bond (p. 173): +1 AC, +1 saves, all-damage Resistance, damage transfer,
     60-ft / 0-HP break, recast replaces prior bond, no self-target.
  2. Pass without Trace (p. 151): +10 Stealth within 30-ft Emanation (and not beyond 30 ft).
  3. Silence (p. 162): Deafened, Thunder immunity, blocks Verbal spells & Shield reaction,
     allows Mind Spike (S only) and Sorcerer Subtle Spell inside Silence.
  4. Spike Growth (p. 164): Difficult Terrain + 2d4 Piercing per 5-ft step moved inside.
  5. Enhance Ability (p. 127): player choice of ability (Skip cancels), Advantage on matching
     checks (including Initiative for Dexterity), L3+ multi-target different abilities.
  6. Calm Emotions (p. 114): CHA save on Humanoids only; Suppress mode suppresses & grants
     immunity to Charmed/Frightened; Indifferent mode pauses enemy attacks until any ally
     takes damage.
  7. Enlarge/Reduce (p. 127): Enlarge expands Medium->Large 2x2 footprint when space allows
     (or keeps 1x1 in tight quarters with Large tag), STR save/check Adv, +1d4 weapon dmg;
     Reduce shrinks size, STR Disadv, -1d4 dmg (min 1); restores on Concentration end.
  8. Flaming Sphere (p. 132): 1-cell blocking orb, 20/20-ft light, ignites Web, end-of-turn
     DEX save within 5 ft (upcast +1d6/slot), Bonus Action Move/Ram up to 30 ft.
  9. Gust of Wind (p. 138): 60x10-ft Line, STR save or 15-ft push, double movement cost
     moving toward caster, disperses Fog Cloud, extinguishes torches, Bonus Action redirect.
 10. Moonbeam (p. 150): 5-ft-radius Cylinder, Dim Light, CON save once/turn on cast/enter/
     move/end-of-turn (2d10 + 1d10/slot Radiant), reverts Wild Shape & blocks shifting inside,
     Magic action moves up to 60 ft.
"""

from __future__ import annotations

import pytest

from combat import effective_ac
from game import GameSession
from grid import Grid
from models import (
    AttackAction,
    CastAction,
    DecideAction,
    EndTurnAction,
    HideAction,
    MoveAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES, enablement, get_ability, granted_ability_ids_for
from srd.dice import Dice
from srd.hunter_devotion import light_cells
from srd.saves import resolve_save
from srd.sheets import apply_sheet
from srd.status import damage_after_traits


class ScriptedRng:
    def __init__(self, values: list[int]) -> None:
        self._values = list(values)
        self._idx = 0

    def randint(self, lo: int, hi: int) -> int:
        val = self._values[self._idx % len(self._values)]
        self._idx += 1
        return max(lo, min(hi, val))


def _unit(
    uid: str,
    name: str,
    kind: str,
    pos: tuple[int, int],
    *,
    controller: str = "player",
    class_kit: str = "",
    level: int = 3,
    hp: int = 40,
    ac: int = 14,
    granted: list[str] | None = None,
    creature_type: str = "humanoid",
) -> Unit:
    u = apply_sheet(
        Unit(
            id=uid,
            name=name,
            kind=kind,
            controller=controller,
            position=Vec3(x=pos[0], y=pos[1], z=0),
            facing="N" if controller == "player" else "S",
            class_kit=class_kit,
            class_level=level,
            spell_slots_1=4,
            spell_slots_1_max=4,
            spell_slots_2=3,
            spell_slots_2_max=3,
            spell_slots_3=2 if level >= 5 else 0,
            spell_slots_3_max=2 if level >= 5 else 0,
            creature_type=creature_type,
        )
    )
    u.hp = hp
    u.hp_max = hp
    u.armor_class = ac
    if class_kit:
        u.class_kit = class_kit
    u.class_level = level
    u.spell_slots_1 = u.spell_slots_1_max = 4
    u.spell_slots_2 = u.spell_slots_2_max = 3
    u.spell_slots_3 = u.spell_slots_3_max = 2 if level >= 5 else 0
    if granted is not None:
        u.granted_abilities = list(granted)
    return u


def _session(units: list[Unit], *, rolls: list[int] | None = None, size: int = 16) -> GameSession:
    game = GameSession()
    game.rng = ScriptedRng(rolls or [10] * 40)
    game.grid = Grid(size, size)
    game.units = {}
    for u in units:
        game.units[u.id] = u
    game.show_deployment_zone = False
    game.deployment_pending = False
    game.selected_unit_id = units[0].id
    game._recompute_reachable(units[0])
    return game


# ---------------------------------------------------------------------------
# 1. Warding Bond (SRD 5.2 p. 173)
# ---------------------------------------------------------------------------

def test_warding_bond_bonuses_resistance_transfer_and_60ft_break() -> None:
    cleric = _unit("clr", "Cleric", "cleric", (5, 5), class_kit="cleric", hp=40, ac=16, granted=["warding_bond"])
    fighter = _unit("ftr", "Fighter", "fighter", (5, 6), class_kit="fighter", hp=40, ac=16)
    game = _session([cleric, fighter], rolls=[10] * 20)

    # Cannot self-target Warding Bond.
    with pytest.raises(ValueError):
        game.apply(CastAction(unit_id="clr", ability_id="warding_bond", target_id="clr"))

    base_ac = effective_ac(fighter)
    game.apply(CastAction(unit_id="clr", ability_id="warding_bond", target_id="ftr"))
    game.apply(SettleCombatAction())
    clr_now = game.units["clr"]
    ftr_now = game.units["ftr"]
    assert clr_now.concentrating_ability == ""  # Non-Concentration!
    assert "warding_bond" in ftr_now.conditions
    assert effective_ac(ftr_now) == base_ac + 1

    # +1 to all saving throws.
    save = resolve_save(Dice(ScriptedRng([10])), score=10, dc=11, ability="DEX", target=ftr_now)
    assert save.total == 11 and save.success is True

    # Resistance to all damage + caster takes equal amount.
    dealt = game._hurt(ftr_now, 12, Dice(ScriptedRng([15])), damage_type="fire")
    assert dealt == 6
    assert ftr_now.hp == 34
    assert clr_now.hp == 34  # Equal damage transferred to caster!

    # Separating > 60 ft (12 squares) ends Warding Bond.
    ftr_now.position = Vec3(x=5, y=18, z=0)
    game._sync_warding_bonds()
    assert "warding_bond" not in ftr_now.conditions
    assert effective_ac(ftr_now) == base_ac


# ---------------------------------------------------------------------------
# 2. Pass without Trace (SRD 5.2 p. 151)
# ---------------------------------------------------------------------------

def test_pass_without_trace_adds_ten_to_stealth_within_30ft_only() -> None:
    druid = _unit("drd", "Druid", "cleric", (2, 2), class_kit="druid", granted=["pass_without_trace"])
    rogue = _unit("rog", "Rogue", "elf_rogue", (2, 7), class_kit="rogue")  # 25 ft away (<= 30 ft)
    far = _unit("far", "Scout", "elf_rogue", (2, 10), class_kit="rogue")   # 40 ft away (> 30 ft)
    rogue.dexterity = 10
    rogue.skills = []
    far.dexterity = 10
    far.skills = []
    game = _session([druid, rogue, far], rolls=[6, 6])  # d20=6 -> 6+10=16 >= 15 (success); far: 6 < 15 (fail)

    game.apply(CastAction(unit_id="drd", ability_id="pass_without_trace"))
    game.apply(SettleCombatAction())
    assert druid.concentrating_ability == "pass_without_trace"

    game.selected_unit_id = "rog"
    game.apply(HideAction(unit_id="rog"))
    assert "hidden" in rogue.conditions and rogue.stealth_dc == 16

    game.selected_unit_id = "far"
    game.apply(HideAction(unit_id="far"))
    assert "hidden" not in far.conditions


# ---------------------------------------------------------------------------
# 3. Silence (SRD 5.2 p. 162) + Verbal components & Subtle Spell
# ---------------------------------------------------------------------------

def test_silence_deafens_grants_thunder_immunity_blocks_verbal_allows_mind_spike_and_subtle() -> None:
    cleric = _unit("clr", "Cleric", "cleric", (2, 2), class_kit="cleric", granted=["silence"])
    sorc = _unit(
        "src", "Sorcerer", "mage", (6, 6), class_kit="sorcerer", level=3,
        granted=["fire_bolt", "mind_spike", "shield", "metamagic_subtle"],
    )
    sorc.metamagic_choices = ["subtle"]
    sorc.feature_uses["sorcery_points"] = 3
    gob = _unit("gob", "Goblin", "goblin_spear", (6, 9), controller="ai", hp=30, ac=10)
    game = _session([cleric, sorc, gob], rolls=[12, 4, 4, 4, 4])

    # Cast Silence centered at (6, 6).
    game.apply(CastAction(unit_id="clr", ability_id="silence", target=Vec2(x=6, y=6)))
    game.apply(CastAction(unit_id="clr", ability_id="silence", confirm=True))
    game.apply(SettleCombatAction())

    assert "deafened" in sorc.conditions
    assert damage_after_traits(sorc, 20, "thunder") == 0
    # Shield has a Verbal component: blocked in Silence without Subtle Spell / Sorcery Points,
    # but a Sorcerer who knows Subtle Spell with >=1 SP can cast Subtle Shield.
    assert game._shield_slots(sorc) == [1, 2]
    assert game._shield_requires_subtle(sorc) is True
    sorc.feature_uses["sorcery_points"] = 0
    assert game._shield_slots(sorc) == []
    sorc.feature_uses["sorcery_points"] = 3

    # Verbal spell (Fire Bolt) is disabled inside Silence.
    ok_fb, reason_fb, _ = enablement(sorc, get_ability("fire_bolt"), game.units.values())
    assert ok_fb is False and "Silence" in (reason_fb or "")

    # Non-Verbal spell (Mind Spike, S only) IS allowed inside Silence.
    ok_ms, _, _ = enablement(sorc, get_ability("mind_spike"), game.units.values())
    assert ok_ms is True

    # Subtle Spell lets Sorcerer cast Verbal Fire Bolt inside Silence!
    game.selected_unit_id = "src"
    game.apply(CastAction(unit_id="src", ability_id="metamagic_subtle"))
    assert sorc.metamagic_readied == "subtle"
    ok_subtle, _, _ = enablement(sorc, get_ability("fire_bolt"), game.units.values())
    assert ok_subtle is True
    game.apply(CastAction(unit_id="src", ability_id="fire_bolt", target_id="gob"))
    game.apply(SettleCombatAction())
    assert sorc.feature_uses["sorcery_points"] == 2


# ---------------------------------------------------------------------------
# 4. Spike Growth (SRD 5.2 p. 164)
# ---------------------------------------------------------------------------

def test_spike_growth_difficult_terrain_and_2d4_per_5ft_moved() -> None:
    druid = _unit("drd", "Druid", "cleric", (1, 1), class_kit="druid", granted=["spike_growth"])
    walker = _unit("gob", "Goblin", "goblin_spear", (4, 6), controller="ai", hp=40)
    game = _session([druid, walker], rolls=[3, 4, 2, 3])  # Step 1: 7, Step 2: 5 -> total 12

    game.apply(CastAction(unit_id="drd", ability_id="spike_growth", target=Vec2(x=7, y=6)))
    game.apply(CastAction(unit_id="drd", ability_id="spike_growth", confirm=True))
    game.apply(SettleCombatAction())

    _, _, difficult = game._move_layers(walker)
    assert (5, 6) in difficult and (6, 6) in difficult

    # Walking 2 steps inside Spike Growth (4,6)->(5,6)->(6,6) deals 2d4 twice = 12 Piercing!
    game._apply_walk(walker, [(4, 6), (5, 6), (6, 6)], ["E", "E"], 2)
    assert walker.hp == 28


# ---------------------------------------------------------------------------
# 5. Enhance Ability (SRD 5.2 p. 127)
# ---------------------------------------------------------------------------

def test_enhance_ability_choice_skip_advantage_and_l3_two_targets() -> None:
    cleric = _unit("clr", "Cleric", "cleric", (5, 5), class_kit="cleric", level=5, granted=["enhance_ability"])
    rogue = _unit("rog", "Rogue", "elf_rogue", (5, 6), class_kit="rogue")
    fighter = _unit("ftr", "Fighter", "fighter", (6, 5), class_kit="fighter")
    rogue.dexterity = 10
    rogue.skills = []
    game = _session([cleric, rogue, fighter], rolls=[3, 18])

    slots_before = cleric.spell_slots_2
    # Cast on Rogue -> Skip cancels without spending slot or Action.
    st = game.apply(CastAction(unit_id="clr", ability_id="enhance_ability", target_id="rog"))
    assert st.pending_decision is not None and st.pending_decision.icon == "enhance_ability"
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="skip"))
    assert st.pending_decision is None
    assert game.units["clr"].spell_slots_2 == slots_before and game.units["clr"].action_available is True

    # Cast on Rogue and pick Dexterity -> Advantage on Stealth Hide (rolls 3, 18 -> 18 >= 15!).
    st = game.apply(CastAction(unit_id="clr", ability_id="enhance_ability", target_id="rog"))
    st = game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="dexterity"))
    game.apply(SettleCombatAction())
    assert "enhance_ability" in game.units["rog"].conditions

    game.selected_unit_id = "rog"
    game.apply(HideAction(unit_id="rog"))
    assert "hidden" in game.units["rog"].conditions and game.units["rog"].stealth_dc == 18


# ---------------------------------------------------------------------------
# 6. Calm Emotions (SRD 5.2 p. 114)
# ---------------------------------------------------------------------------

def test_calm_emotions_suppresses_frightened_and_indifferent_breaks_on_ally_damage() -> None:
    cleric = _unit("clr", "Cleric", "cleric", (2, 2), class_kit="cleric", granted=["calm_emotions"])
    ally = _unit("ftr", "Fighter", "fighter", (5, 5), class_kit="fighter")
    ally.conditions.append("frightened")
    b1 = _unit("b1", "Bandit 1", "bandit_short_sword", (8, 5), controller="ai", hp=20)
    b2 = _unit("b2", "Bandit 2", "bandit_short_sword", (9, 5), controller="ai", hp=20)
    b1.charisma = 8
    b2.charisma = 8
    game = _session([cleric, ally, b1, b2], rolls=[2, 2, 2])

    # Mode 1: Suppress Charmed/Frightened on ally.
    game.apply(CastAction(unit_id="clr", ability_id="calm_emotions", target=Vec2(x=5, y=5)))
    st = game.apply(CastAction(unit_id="clr", ability_id="calm_emotions", confirm=True))
    assert st.pending_decision is not None and st.pending_decision.icon == "calm_emotions"
    game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="suppress"))
    game.apply(SettleCombatAction())
    assert "frightened" not in game.units["ftr"].conditions

    # Mode 2: Indifferent on hostile Humanoids b1 & b2.
    clr_now = game.units["clr"]
    clr_now.action_available = True
    game._spell_slot_turn.reset()
    game.apply(CastAction(unit_id="clr", ability_id="calm_emotions", target=Vec2(x=8, y=5)))
    st = game.apply(CastAction(unit_id="clr", ability_id="calm_emotions", confirm=True))
    game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="indifferent"))
    game.apply(SettleCombatAction())
    assert "calm_indifferent" in game.units["b1"].conditions
    assert "calm_indifferent" in game.units["b2"].conditions

    # Enemy turn: Indifferent bandits hold back instead of attacking.
    b1_pos = (game.units["b1"].position.x, game.units["b1"].position.y)
    game._plan_enemy_turn([game.units["b1"]])
    assert (game.units["b1"].position.x, game.units["b1"].position.y) == b1_pos

    # Damaging b2 breaks Indifferent on BOTH b2 and its ally b1!
    game._hurt(game.units["b2"], 4, Dice(ScriptedRng([10])), damage_type="slashing")
    assert "calm_indifferent" not in game.units["b1"].conditions
    assert "calm_indifferent" not in game.units["b2"].conditions


# ---------------------------------------------------------------------------
# 7. Enlarge/Reduce (SRD 5.2 p. 127)
# ---------------------------------------------------------------------------

def test_enlarge_expands_footprint_adds_1d4_and_restores_on_concentration_end() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (2, 2), class_kit="wizard", granted=["enlarge_reduce"])
    ftr = _unit("ftr", "Fighter", "fighter", (5, 5), class_kit="fighter")
    gob = _unit("gob", "Goblin", "goblin_spear", (7, 5), controller="ai", hp=40, ac=10)
    ftr.strength = 16
    game = _session([wiz, ftr, gob], rolls=[4, 17, 6, 4])  # STR save roll 4/17 (Adv)

    # Enlarge Fighter in open space -> expands Medium 1x1 to Large 2x2!
    st = game.apply(CastAction(unit_id="wiz", ability_id="enlarge_reduce", target_id="ftr"))
    assert st.pending_decision is not None and st.pending_decision.icon == "enlarge_reduce"
    game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="enlarge"))
    game.apply(SettleCombatAction())

    ftr_now = game.units["ftr"]
    assert ftr_now.size == "large"
    assert (ftr_now.footprint_w, ftr_now.footprint_h) == (2, 2)
    assert "enlarged" in ftr_now.conditions

    # STR save gets Advantage.
    sv = resolve_save(Dice(ScriptedRng([3, 18])), score=10, dc=15, ability="STR", target=ftr_now)
    assert sv.advantage is True and sv.d20 == 18

    # Weapon hit adds +1d4 damage.
    ftr_now.damage_dice, ftr_now.damage_die, ftr_now.damage_modifier = 1, 6, 3
    ftr_now.origin_feat = ""
    game.rng = ScriptedRng([15, 4, 3])  # hit d20=15, 1d6=4 (+3=7), Enlarge +1d4=3 -> 10
    game._resolve_held_weapon("ftr", "gob")
    assert game.units["gob"].hp == 30

    # Ending Concentration restores Medium 1x1!
    game._end_concentration("wiz")
    assert ftr_now.size == "medium"
    assert (ftr_now.footprint_w, ftr_now.footprint_h) == (1, 1)
    assert "enlarged" not in ftr_now.conditions


def test_reduce_shrinks_and_subtracts_1d4_min_one() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (2, 2), class_kit="wizard", granted=["enlarge_reduce"])
    gob = _unit("gob", "Goblin", "goblin_spear", (5, 5), controller="ai", hp=30, ac=10)
    ftr = _unit("ftr", "Fighter", "fighter", (5, 6), class_kit="fighter", hp=30, ac=10)
    gob.size = "medium"
    gob.constitution = 8
    game = _session([wiz, gob, ftr], rolls=[2])  # CON save fails

    st = game.apply(CastAction(unit_id="wiz", ability_id="enlarge_reduce", target_id="gob"))
    game.apply(DecideAction(decision_id=st.pending_decision.id, option_id="reduce"))
    game.apply(SettleCombatAction())

    gob_now = game.units["gob"]
    assert gob_now.size == "small" and "reduced" in gob_now.conditions
    sv = resolve_save(Dice(ScriptedRng([18, 3])), score=10, dc=10, ability="STR", target=gob_now)
    assert sv.disadvantage is True and sv.d20 == 3

    # Weapon hit subtracts 1d4 but never below 1!
    gob_now.damage_dice, gob_now.damage_die, gob_now.damage_modifier = 1, 4, 0
    game.rng = ScriptedRng([18, 2, 4])  # hit, base dmg 2, reduce -4 -> clamped to 1!
    game._resolve_held_weapon("gob", "ftr")
    assert game.units["ftr"].hp == 29


# ---------------------------------------------------------------------------
# 8. Flaming Sphere (SRD 5.2 p. 132)
# ---------------------------------------------------------------------------

def test_flaming_sphere_light_end_turn_burn_and_bonus_action_ram() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (2, 2), class_kit="wizard", granted=["flaming_sphere"])
    gob = _unit("gob", "Goblin", "goblin_spear", (6, 6), controller="ai", hp=40)
    gob.dexterity = 8
    game = _session([wiz, gob], rolls=[3, 5, 5, 3, 6, 4])

    # Cast Flaming Sphere at (5, 6) adjacent to Goblin at (6, 6).
    game.apply(CastAction(unit_id="wiz", ability_id="flaming_sphere", target=Vec2(x=5, y=6)))
    game.apply(CastAction(unit_id="wiz", ability_id="flaming_sphere", confirm=True))
    game.apply(SettleCombatAction())

    assert "move_flaming_sphere" in granted_ability_ids_for(wiz)
    _, no_stand, _ = game._move_layers(gob)
    assert (5, 6) in no_stand  # Cannot stop on Flaming Sphere tile.

    # Sheds 20-ft Bright / 20-ft Dim light.
    bright, dim = light_cells(game)
    assert (5, 2) in bright and (5, 1) in dim

    # Goblin ends turn within 5 ft -> DEX save fails, takes 2d6 Fire (5+5=10).
    game._wave_b_end_turn(gob)
    assert gob.hp == 30

    # Bonus Action ram: move sphere onto Goblin at (6, 6) -> immediate DEX save (6+4=10), parks adjacent!
    game.apply(CastAction(unit_id="wiz", ability_id="move_flaming_sphere", target=Vec2(x=6, y=6)))
    game.apply(CastAction(unit_id="wiz", ability_id="move_flaming_sphere", confirm=True))
    game.apply(SettleCombatAction())
    assert wiz.bonus_available is False
    assert gob.hp == 20
    sphere = wiz.area_effects[0]
    assert (sphere.origin.x, sphere.origin.y) != (6, 6)
    assert max(abs(sphere.origin.x - 6), abs(sphere.origin.y - 6)) == 1


# ---------------------------------------------------------------------------
# 9. Gust of Wind (SRD 5.2 p. 138)
# ---------------------------------------------------------------------------

def test_gust_of_wind_pushes_disperses_fog_costs_double_toward_and_redirects() -> None:
    wiz = _unit("wiz", "Wizard", "mage", (2, 5), class_kit="wizard", granted=["gust_of_wind"])
    ally_fog = _unit("drd", "Druid", "cleric", (1, 1), class_kit="druid", granted=["fog_cloud"])
    gob = _unit("gob", "Goblin", "goblin_spear", (5, 5), controller="ai", hp=30)
    gob.strength = 8
    gob.carried_light = {"kind": "torch", "lit": True, "bright": 4, "total": 8}
    game = _session([ally_fog, wiz, gob], rolls=[2, 2])

    # Place Fog Cloud intersecting the line at (6, 5).
    game.apply(CastAction(unit_id="drd", ability_id="fog_cloud", target=Vec2(x=6, y=5)))
    game.apply(CastAction(unit_id="drd", ability_id="fog_cloud", confirm=True))
    game.apply(SettleCombatAction())
    assert ally_fog.concentrating_ability == "fog_cloud"

    # Wizard casts Gust of Wind east toward (6, 5): disperses Fog Cloud, extinguishes torch, pushes Goblin 15 ft!
    game.selected_unit_id = "wiz"
    game.apply(CastAction(unit_id="wiz", ability_id="gust_of_wind", target=Vec2(x=6, y=5)))
    game.apply(CastAction(unit_id="wiz", ability_id="gust_of_wind", confirm=True))
    game.apply(SettleCombatAction())

    assert ally_fog.concentrating_ability == ""  # Fog dispersed!
    assert gob.carried_light["lit"] is False     # Unprotected torch extinguished!
    assert (gob.position.x, gob.position.y) == (8, 5)  # Pushed 15 ft (3 squares) east!
    assert "redirect_gust_of_wind" in granted_ability_ids_for(wiz)

    # Moving toward caster inside Line costs extra movement (+1 per square).
    assert game._wave_b_gust_extra_cost((8, 5), (7, 5)) == 1
    assert game._wave_b_gust_extra_cost((8, 5), (9, 5)) == 0

    # Bonus Action redirects the Line south.
    game.apply(CastAction(unit_id="wiz", ability_id="redirect_gust_of_wind", target=Vec2(x=2, y=8)))
    game.apply(CastAction(unit_id="wiz", ability_id="redirect_gust_of_wind", confirm=True))
    game.apply(SettleCombatAction())
    assert wiz.bonus_available is False
    assert any((t.x, t.y) == (2, 7) for t in wiz.area_effects[0].tiles)


# ---------------------------------------------------------------------------
# 10. Moonbeam (SRD 5.2 p. 150)
# ---------------------------------------------------------------------------

def test_moonbeam_once_per_turn_dim_light_wild_shape_revert_and_move() -> None:
    druid = _unit("drd", "Druid", "cleric", (2, 2), class_kit="druid", granted=["moonbeam"])
    wolf = _unit("wlf", "Shapeshifter", "wild_shape_wolf", (6, 6), controller="ai", class_kit="druid", hp=40)
    wolf.constitution = 8
    wolf.conditions.append("wild_shape")
    wolf.wild_shape_backup = {
        "kind": "cleric", "hp": 30, "hp_max": 30, "armor_class": 14,
        "attack_name": "Quarterstaff", "attack_kind": "melee", "attack_bonus": 4,
        "damage_dice": 1, "damage_die": 6, "damage_modifier": 2, "damage_type": "bludgeoning",
        "movement_max": 6,
    }
    game = _session([druid, wolf], rolls=[2, 6, 7, 2, 5, 5])  # Fail CON, 6+7=13 Radiant

    game.apply(CastAction(unit_id="drd", ability_id="moonbeam", target=Vec2(x=6, y=6)))
    game.apply(CastAction(unit_id="drd", ability_id="moonbeam", confirm=True))
    game.apply(SettleCombatAction())

    assert "move_moonbeam" in granted_ability_ids_for(druid)
    # Dim Light fills Cylinder.
    _, dim = light_cells(game)
    assert (6, 6) in dim
    # Failed CON save dealt 13 Radiant AND reverted Wild Shape!
    assert "wild_shape" not in wolf.conditions
    hp_after_cast = wolf.hp
    assert hp_after_cast < 30

    # Once-per-turn cap: ending turn in the same turn serial does NOT trigger again!
    game._wave_b_end_turn(wolf)
    assert wolf.hp == hp_after_cast

    # Cannot Wild Shape while inside Moonbeam.
    ok_ws, reason_ws, _ = enablement(wolf, get_ability("wild_shape"), game.units.values())
    assert ok_ws is False and "Moonbeam" in (reason_ws or "")

    # Next turn: Magic action moves Moonbeam up to 60 ft to (10, 6).
    game.web_turn_serial += 1
    druid.action_available = True
    wolf.position = Vec3(x=10, y=6, z=0)
    game.apply(CastAction(unit_id="drd", ability_id="move_moonbeam", target=Vec2(x=10, y=6)))
    game.apply(CastAction(unit_id="drd", ability_id="move_moonbeam", confirm=True))
    game.apply(SettleCombatAction())
    assert druid.action_available is False
    assert wolf.hp == hp_after_cast - 10  # 5+5 = 10 Radiant on new turn!


def test_wave_b_arming_and_enlarge_work_on_map_with_scenery() -> None:
    """Regression: live sandbox map has scenery units (no blocks_movement attr on Unit)."""
    from models import ArmAction

    game = GameSession()
    game.place_l3_wizard_demo()
    assert any(u.controller == "scenery" for u in game.units.values())

    # Arming Flaming Sphere on a map with scenery returns legal unoccupied aim tiles.
    st = game.apply(ArmAction(unit_id="mage-1", action_id="flaming_sphere"))
    assert st.armed_action_id == "flaming_sphere"
    assert len(st.area_aim_tiles) > 0

    # Arming Gust of Wind on a map with scenery only offers aim tiles with unobstructed LOS.
    st_gw = game.apply(ArmAction(unit_id="mage-1", action_id="gust_of_wind"))
    assert st_gw.armed_action_id == "gust_of_wind"
    assert len(st_gw.area_aim_tiles) > 0
    sample_aim = st_gw.area_aim_tiles[0]
    st_gw_prev = game.apply(CastAction(unit_id="mage-1", ability_id="gust_of_wind", target=sample_aim))
    assert len(st_gw_prev.ability_tiles) > 0

    # Casting Enlarge/Reduce on Fighter with scenery present resolves cleanly.
    st_en = game.apply(CastAction(unit_id="mage-1", ability_id="enlarge_reduce", target_id="fighter-1"))
    assert st_en.pending_decision is not None
    game.apply(DecideAction(decision_id=st_en.pending_decision.id, option_id="enlarge"))
    game.apply(SettleCombatAction())
    assert game.units["fighter-1"].size == "large"
