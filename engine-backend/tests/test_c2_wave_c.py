"""C2 Wave C tests: 11 cantrips & Level 1 combat spells (SRD 5.2).

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import json
from pathlib import Path
import random

from combat import can_attack_target, resolve_unit_attack
from game import GameSession
from models import (
    AttackAction,
    CastAction,
    DecideAction,
    EndTurnAction,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SpellSelection,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES, enablement, get_ability, granted_ability_ids_for
from srd.dice import Dice
from srd.mastery import effective_speed
from srd.saves import resolve_save
from srd.spell_access import eligible
from srd.wave_b import in_silence_sphere
from srd.wave_c import WAVE_C_SPELLS, choose_preferred_damage_type, shillelagh_active, shillelagh_die


def _settle(session: GameSession) -> None:
    while session._pending is not None or session._playback_queue:
        session.apply(SettleCombatAction(type="settle_combat"))


def _flat_session(*, seed: int = 7) -> GameSession:
    session = GameSession(rng=random.Random(seed))
    session.reset()
    # Keep a clean open board without scenery for deterministic geometry tests.
    session.units = {
        uid: u for uid, u in session.units.items() if u.controller != "scenery"
    }
    session.show_deployment_zone = False
    session.deployment_pending = False
    session._recompute_reachable(session.units["fighter-1"])
    return session


def _prep_caster(
    session: GameSession,
    unit_id: str,
    *,
    kit: str,
    level: int = 4,
    spells: list[str] | None = None,
    cantrips: list[str] | None = None,
    pos: tuple[int, int] = (5, 5),
    slots_1: int = 4,
    slots_2: int = 2,
):
    unit = session.units[unit_id]
    unit.class_kit = kit
    unit.class_level = level
    unit.position = Vec3(x=pos[0], y=pos[1], z=0)
    unit.spell_slots_1 = slots_1
    unit.spell_slots_1_max = max(slots_1, unit.spell_slots_1_max)
    unit.spell_slots_2 = slots_2
    unit.spell_slots_2_max = max(slots_2, unit.spell_slots_2_max)
    unit.action_available = True
    unit.bonus_available = True
    unit.reaction_available = True
    if unit.spell_selection is None:
        unit.spell_selection = SpellSelection()
    if spells:
        unit.spell_selection.prepared = list(dict.fromkeys([*unit.spell_selection.prepared, *spells]))
    if cantrips:
        unit.spell_selection.cantrips = list(dict.fromkeys([*unit.spell_selection.cantrips, *cantrips]))
    unit.granted_abilities = list(dict.fromkeys([*unit.granted_abilities, *(spells or []), *(cantrips or [])]))
    session.apply(SelectAction(type="select", unit_id=unit_id))
    return unit


def _place_enemy(session: GameSession, unit_id: str, pos: tuple[int, int], *, hp: int = 30, ac: int = 12):
    enemy = session.units[unit_id]
    enemy.position = Vec3(x=pos[0], y=pos[1], z=0)
    enemy.hp = hp
    enemy.hp_max = max(hp, enemy.hp_max)
    enemy.armor_class = ac
    enemy.melee_defense = ac
    enemy.dead = False
    enemy.conditions = []
    enemy.status_sources = []
    return enemy


def test_wave_c_catalog_icons_and_spell_access():
    root = Path(__file__).resolve().parents[2]
    manifest = json.loads((root / "assets_index.json").read_text(encoding="utf-8"))
    for spell_id in sorted(WAVE_C_SPELLS):
        ability = get_ability(spell_id)
        assert ability.disabled_reason is None, f"{spell_id} should be enabled"
        assert ability.icon == spell_id
        asset_key = f"sprites/abilities/icons/{spell_id}.png"
        assert asset_key in manifest, f"{asset_key} missing from assets_index.json"
        bindings = manifest[asset_key].get("frontend_bindings", [])
        assert any(b.get("group") == "ABILITY_ICONS" and b.get("id") == spell_id for b in bindings)
        assert (root / "assets" / asset_key).exists()
        assert (root / "map-visualizer/public/assets" / asset_key).exists()

    # Spell access pools automatically include Wave C spells.
    assert "resistance" in eligible("cleric", 1, cantrip=True)
    assert "shillelagh" in eligible("druid", 1, cantrip=True)
    assert "true_strike" in eligible("wizard", 1, cantrip=True)
    assert "bane" in eligible("cleric", 1, cantrip=False)
    assert "divine_favor" in eligible("paladin", 1, cantrip=False)
    assert "grease" in eligible("wizard", 1, cantrip=False)
    assert "ice_knife" in eligible("sorcerer", 1, cantrip=False)
    assert "sanctuary" in eligible("cleric", 1, cantrip=False)


def test_resistance_reduces_chosen_damage_type_once_per_turn():
    session = _flat_session(seed=11)
    cleric = _prep_caster(session, "cleric-1", kit="cleric", cantrips=["resistance"], pos=(5, 5))
    fighter = session.units["fighter-1"]
    fighter.position = Vec3(x=6, y=5, z=0)
    fighter.hp = 40
    fighter.hp_max = 40

    state = session.apply(CastAction(type="cast", unit_id="cleric-1", ability_id="resistance", target_id="fighter-1"))
    assert state.pending_decision is not None
    assert state.pending_decision.icon == "resistance"
    state = session.apply(DecideAction(type="decide", decision_id=state.pending_decision.id, option_id="fire"))
    assert state.pending_decision is None
    cleric = session.units["cleric-1"]
    fighter = session.units["fighter-1"]
    assert cleric.concentrating_ability == "resistance"
    assert "resistance" in fighter.conditions

    # Non-matching damage type is NOT reduced.
    dealt_cold = session._hurt(fighter, 10, Dice(random.Random(1)), damage_type="cold")
    assert dealt_cold == 10
    assert "fighter-1" not in session._resistance_used_this_turn

    # Matching damage type IS reduced by 1d4 (1..4).
    dealt_fire_1 = session._hurt(fighter, 10, Dice(random.Random(2)), damage_type="fire")
    assert 6 <= dealt_fire_1 <= 9
    assert "fighter-1" in session._resistance_used_this_turn

    # Second hit of same type in same turn is NOT reduced again.
    dealt_fire_2 = session._hurt(fighter, 10, Dice(random.Random(3)), damage_type="fire")
    assert dealt_fire_2 == 10


def test_shillelagh_club_or_quarterstaff_only_and_upgrades_weapon():
    session = _flat_session(seed=5)
    druid = _prep_caster(session, "cleric-1", kit="druid", level=5, cantrips=["shillelagh"], pos=(5, 5))
    druid.wisdom = 18  # +4 mod
    druid.strength = 10  # +0 mod
    druid.proficiency_bonus = 3
    druid.attack_name = "Longsword"
    druid.attack_bonus = 3
    druid.damage_dice = 1
    druid.damage_die = 8
    druid.damage_modifier = 0
    druid.damage_type = "slashing"

    ok, reason, _ = enablement(druid, get_ability("shillelagh"), session.units.values())
    assert not ok and "Club or Quarterstaff" in (reason or "")

    # Equip Quarterstaff: now enabled.
    druid.attack_name = "Quarterstaff"
    druid.damage_die = 6
    druid.damage_type = "bludgeoning"
    ok, _, _ = enablement(druid, get_ability("shillelagh"), session.units.values())
    assert ok

    session.apply(CastAction(type="cast", unit_id="cleric-1", ability_id="shillelagh"))
    assert druid.concentrating_ability == ""  # No Concentration!
    assert shillelagh_active(druid) is not None
    assert shillelagh_die(5) == (1, 10)

    gob = _place_enemy(session, "spear-1", (6, 5), hp=30, ac=5)
    res = resolve_unit_attack(druid, gob, Dice(random.Random(10)), session.units.values())
    assert res.outcome == "hit"
    # L5 d10 + WIS(+4) -> minimum non-crit damage is 5 (1+4), attack bonus is +7 (4+3).
    assert res.d20_total - res.d20 == 7
    assert res.damage >= 5

    # Preferred damage type auto-falls back from Force to Bludgeoning vs Force-immune target.
    assert choose_preferred_damage_type(gob, "force", "bludgeoning") == "force"
    gob.damage_immunities = ["force"]
    assert choose_preferred_damage_type(gob, "force", "bludgeoning") == "bludgeoning"

    # Dropping weapon ends Shillelagh.
    druid.dropped_weapon = True
    assert shillelagh_active(druid) is None


def test_true_strike_non_verbal_in_silence_and_radiant_upgrade():
    session = _flat_session(seed=13)
    wizard = _prep_caster(session, "mage-1", kit="wizard", level=5, cantrips=["true_strike"], pos=(5, 5))
    wizard.intelligence = 18  # +4
    wizard.strength = 8  # -1
    wizard.proficiency_bonus = 3
    wizard.attack_name = "Quarterstaff"
    wizard.attack_kind = "melee"
    wizard.attack_bonus = 2
    wizard.damage_dice = 1
    wizard.damage_die = 6
    wizard.damage_modifier = -1
    wizard.damage_type = "bludgeoning"
    wizard.range_feet = 5

    gob = _place_enemy(session, "spear-1", (6, 5), hp=40, ac=5)
    # Place wizard inside Silence — True Strike has S/M (no Verbal) so it stays enabled!
    cleric = _prep_caster(session, "cleric-1", kit="cleric", spells=["silence"], pos=(4, 5))
    session.apply(CastAction(type="cast", unit_id="cleric-1", ability_id="silence", target=Vec2(x=5, y=5), confirm=True))
    _settle(session)
    assert in_silence_sphere(wizard, session.units.values())
    ok, _, _ = enablement(wizard, get_ability("true_strike"), session.units.values())
    assert ok

    session.apply(SelectAction(type="select", unit_id="mage-1"))
    hp_before = gob.hp
    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="true_strike", target_id="spear-1"))
    _settle(session)
    assert gob.hp < hp_before
    # Level 5 True Strike deals weapon(1d6+4) + upgrade(1d6 Radiant) >= 6 damage on hit.
    assert hp_before - gob.hp >= 6


def test_bane_penalizes_attacks_and_saves():
    session = _flat_session(seed=2)
    cleric = _prep_caster(session, "cleric-1", kit="cleric", spells=["bane"], pos=(5, 5))
    cleric.wisdom = 20  # high DC so targets fail CHA save
    g1 = _place_enemy(session, "spear-1", (7, 5), hp=20)
    g2 = _place_enemy(session, "spear-2", (8, 5), hp=20)
    g1.charisma = 2
    g2.charisma = 2

    session.apply(
        CastAction(type="cast", unit_id="cleric-1", ability_id="bane", target_ids=["spear-1", "spear-2"], confirm=True)
    )
    assert cleric.concentrating_ability == "bane"
    assert "bane" in g1.conditions or "bane" in g2.conditions
    baned = g1 if "bane" in g1.conditions else g2

    # Save roll with identical seed is strictly lower with Bane (-1d4).
    save_baned = resolve_save(Dice(random.Random(42)), score=10, dc=15, ability="DEX", target=baned)
    baned.conditions = [c for c in baned.conditions if c != "bane"]
    save_clean = resolve_save(Dice(random.Random(42)), score=10, dc=15, ability="DEX", target=baned)
    assert 1 <= save_clean.total - save_baned.total <= 4

    # Attack roll with identical seed is strictly lower with Bane (-1d4).
    baned.conditions.append("bane")
    atk_baned = resolve_unit_attack(baned, cleric, Dice(random.Random(42)), session.units.values())
    baned.conditions = [c for c in baned.conditions if c != "bane"]
    atk_clean = resolve_unit_attack(baned, cleric, Dice(random.Random(42)), session.units.values())
    assert 1 <= atk_clean.d20_total - atk_baned.d20_total <= 4


def test_divine_favor_no_concentration_adds_radiant_on_weapon_hit():
    session = _flat_session(seed=9)
    paladin = _prep_caster(session, "fighter-1", kit="paladin", level=2, spells=["divine_favor", "shield_of_faith"], pos=(5, 5))
    paladin.charisma = 16
    paladin.attack_bonus = 20  # guaranteed hit
    gob = _place_enemy(session, "spear-1", (6, 5), hp=40, ac=5)

    session.apply(CastAction(type="cast", unit_id="fighter-1", ability_id="divine_favor"))
    _settle(session)
    assert "divine_favor" in paladin.conditions
    assert paladin.concentrating_ability == ""  # SRD 5.2: NO Concentration!

    # Attack goblin and verify Divine Favor Radiant log & damage.
    session.apply(AttackAction(type="attack", unit_id="fighter-1", target_id="spear-1"))
    _settle(session)
    assert any("Divine Favor:" in e.text and "Radiant" in e.text for e in session.combat_log)


def test_expeditious_retreat_dashes_now_and_grants_bonus_dash_later():
    session = _flat_session(seed=3)
    wizard = _prep_caster(session, "mage-1", kit="wizard", spells=["expeditious_retreat"], pos=(5, 5))
    start_move = wizard.movement_remaining

    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="expeditious_retreat"))
    _settle(session)
    assert wizard.concentrating_ability == "expeditious_retreat"
    assert wizard.movement_remaining == start_move + effective_speed(wizard)
    assert "expeditious_dash" in granted_ability_ids_for(wizard)

    # Next turn: bonus action Expeditious Dash works!
    wizard.bonus_available = True
    before = wizard.movement_remaining
    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="expeditious_dash"))
    _settle(session)
    assert wizard.movement_remaining == before + effective_speed(wizard)
    assert not wizard.bonus_available

    # Ending Concentration removes expeditious_dash.
    session._end_concentration("mage-1")
    assert "expeditious_dash" not in granted_ability_ids_for(wizard)


def test_grease_non_concentration_difficult_terrain_and_prone_triggers():
    session = _flat_session(seed=17)
    wizard = _prep_caster(session, "mage-1", kit="wizard", spells=["grease", "fog_cloud"], pos=(2, 5))
    wizard.intelligence = 20  # high DC
    gob = _place_enemy(session, "spear-1", (7, 5), hp=30)
    gob.dexterity = 2

    # Cast Grease on (7, 5) -> 2x2 tiles (7,5),(8,5),(7,6),(8,6)
    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="grease", target=Vec2(x=7, y=5), confirm=True))
    _settle(session)
    assert wizard.concentrating_ability == ""  # Non-Concentration!
    grease_areas = [a for a in wizard.area_effects if a.ability_id == "grease"]
    assert len(grease_areas) == 1
    assert len(grease_areas[0].tiles) == 4
    assert "prone" in gob.conditions

    # Grease tiles are Difficult Terrain.
    _, _, difficult = session._move_layers(gob)
    assert (7, 5) in difficult and (8, 6) in difficult

    # Casting and dropping a Concentration spell (Fog Cloud) on next turn does NOT erase Grease!
    session._spell_slot_turn.reset()
    wizard.action_available = True
    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="fog_cloud", target=Vec2(x=2, y=2), confirm=True))
    _settle(session)
    assert wizard.concentrating_ability == "fog_cloud"
    session._end_concentration("mage-1")
    assert any(a.ability_id == "grease" for a in wizard.area_effects)

    # Walking into Grease triggers entry DEX save!
    gob2 = _place_enemy(session, "spear-2", (6, 5), hp=30)
    gob2.dexterity = 2
    session._wave_c_walk_step(gob2, (6, 5), (7, 5))
    assert "prone" in gob2.conditions

    # Fire damage does NOT ignite nonflammable Grease.
    session._hurt(gob, 5, Dice(random.Random(1)), damage_type="fire")
    assert any(a.ability_id == "grease" for a in wizard.area_effects)

    # Grease expires cleanly after 10 rounds.
    for _ in range(10):
        session._tick_non_concentration_areas("player", unit_id="mage-1")
    assert not any(a.ability_id == "grease" for a in wizard.area_effects)


def test_hideous_laughter_prone_incapacitated_blocks_stand_and_repeats_on_damage():
    session = _flat_session(seed=21)
    wizard = _prep_caster(session, "mage-1", kit="wizard", spells=["hideous_laughter"], pos=(5, 5))
    wizard.intelligence = 20
    gob = _place_enemy(session, "spear-1", (7, 5), hp=40)
    gob.wisdom = 2

    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="hideous_laughter", target_id="spear-1"))
    assert wizard.concentrating_ability == "hideous_laughter"
    assert "prone" in gob.conditions and "incapacitated" in gob.conditions

    # Cannot stand up while affected by Hideous Laughter.
    ok, reason, _ = enablement(gob, get_ability("stand"), session.units.values())
    assert not ok and "Hideous Laughter" in (reason or "")

    # Damage triggers a repeat WIS save with Advantage.
    gob.wisdom = 28  # guaranteed success on repeat save
    session._hurt(gob, 4, Dice(random.Random(5)), damage_type="bludgeoning", source=wizard)
    assert "incapacitated" not in gob.conditions
    assert wizard.concentrating_ability == ""


def test_ice_knife_explodes_hit_or_miss_and_works_in_silence():
    session = _flat_session(seed=33)
    wizard = _prep_caster(session, "mage-1", kit="wizard", spells=["ice_knife"], pos=(5, 5))
    wizard.intelligence = 20  # DC 15
    target = _place_enemy(session, "spear-1", (9, 5), hp=40, ac=30)  # impossible AC -> guaranteed miss!
    bystander = _place_enemy(session, "spear-2", (10, 5), hp=40, ac=12)  # within 5 ft of target
    target.dexterity = 2
    bystander.dexterity = 2

    # Even inside Silence, Ice Knife (S/M, no Verbal) can be cast!
    cleric = _prep_caster(session, "cleric-1", kit="cleric", spells=["silence"], pos=(4, 5))
    session.apply(CastAction(type="cast", unit_id="cleric-1", ability_id="silence", target=Vec2(x=5, y=5), confirm=True))
    _settle(session)
    assert in_silence_sphere(wizard, session.units.values())
    session.apply(SelectAction(type="select", unit_id="mage-1"))

    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="ice_knife", target_id="spear-1"))
    _settle(session)
    # Primary attack missed AC 30, YET the 2d6 Cold explosion still hit target and adjacent bystander!
    assert target.hp < 40
    assert bystander.hp < 40
    assert any("Ice Knife explodes" in e.text for e in session.combat_log)


def test_longstrider_increases_speed_and_upcasts():
    session = _flat_session(seed=4)
    wizard = _prep_caster(session, "mage-1", kit="wizard", spells=["longstrider"], pos=(5, 5))
    fighter = session.units["fighter-1"]
    fighter.position = Vec3(x=6, y=5, z=0)
    base_speed = effective_speed(wizard)
    base_rem = wizard.movement_remaining

    # Upcast with L2 slot onto both wizard and fighter!
    session.apply(
        CastAction(
            type="cast",
            unit_id="mage-1",
            ability_id="longstrider",
            slot_level=2,
            target_ids=["mage-1", "fighter-1"],
            confirm=True,
        )
    )
    assert wizard.concentrating_ability == ""  # Non-Concentration!
    assert "longstrider" in wizard.conditions and "longstrider" in fighter.conditions
    assert effective_speed(wizard) == base_speed + 2
    assert wizard.movement_remaining == base_rem + 2


def test_sanctuary_redirects_ai_blocks_player_bypasses_aoe_and_breaks_on_offense():
    session = _flat_session(seed=19)
    cleric = _prep_caster(session, "cleric-1", kit="cleric", spells=["sanctuary"], pos=(5, 5))
    cleric.wisdom = 22  # high DC
    fighter = session.units["fighter-1"]
    fighter.position = Vec3(x=6, y=6, z=0)
    fighter.hp = 40
    fighter.hp_max = 40
    gob = _place_enemy(session, "spear-1", (6, 5), hp=30, ac=10)
    gob.wisdom = 2  # fails WIS save

    # Ward cleric with Sanctuary (Bonus Action, no Concentration).
    session.apply(CastAction(type="cast", unit_id="cleric-1", ability_id="sanctuary", target_id="cleric-1"))
    _settle(session)
    assert "sanctuary" in cleric.conditions
    assert cleric.concentrating_ability == ""

    # 1) AI enemy targeting warded cleric fails WIS save and auto-redirects to adjacent fighter!
    fighter_hp_before = fighter.hp
    cleric_hp_before = cleric.hp
    gob.action_available = True
    gob.attack_bonus = 20  # guaranteed hit on redirected target
    pc = session._resolve_held_weapon("spear-1", "cleric-1")
    assert pc is not None
    assert pc.defender_id == "fighter-1"
    assert cleric.hp == cleric_hp_before
    assert fighter.hp < fighter_hp_before
    assert any("redirects to" in e.text for e in session.combat_log)

    # 2) If NO alternate target is in range, AI loses the attack!
    fighter.position = Vec3(x=14, y=14, z=0)
    gob.action_available = True
    pc2 = session._resolve_held_weapon("spear-1", "cleric-1")
    assert pc2 is not None and pc2.outcome == "miss" and pc2.damage == 0
    assert not gob.action_available

    # 3) Player targeting a Sanctuary-warded enemy with Fire Bolt who fails WIS save loses the spell!
    session._add_status(cleric, gob, "sanctuary", ["sanctuary"], rounds=10, concentration=False)
    wizard = _prep_caster(session, "mage-1", kit="wizard", cantrips=["fire_bolt"], pos=(4, 5))
    wizard.wisdom = 2
    gob_hp_before = gob.hp
    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="fire_bolt", target_id="spear-1"))
    _settle(session)
    assert gob.hp == gob_hp_before
    assert not wizard.action_available
    assert any("loses Fire Bolt" in e.text for e in session.combat_log)

    # 4) AoE spell (Grease) bypasses Sanctuary!
    wizard.action_available = True
    wizard.intelligence = 26  # DC 18 so DEX 2 (-4) cannot succeed
    wizard.spell_selection.prepared.append("grease")
    wizard.granted_abilities.append("grease")
    gob.dexterity = 2
    session.apply(CastAction(type="cast", unit_id="mage-1", ability_id="grease", target=Vec2(x=6, y=5), confirm=True))
    _settle(session)
    assert "prone" in gob.conditions

    # 5) Casting another spell breaks Sanctuary on the warded creature!
    assert "sanctuary" in cleric.conditions
    cleric.action_available = True
    cleric.spell_selection.cantrips.append("sacred_flame")
    cleric.granted_abilities.append("sacred_flame")
    session.apply(SelectAction(type="select", unit_id="cleric-1"))
    session.apply(CastAction(type="cast", unit_id="cleric-1", ability_id="sacred_flame", target_id="spear-1"))
    _settle(session)
    assert "sanctuary" not in cleric.conditions
