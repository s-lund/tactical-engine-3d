"""C2 Wave D1 tests: Darkness, Darkvision, Heat Metal, Suggestion, Jump, Prayer of Healing, Levitate.

Canonical rules: Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import random

from combat import can_attack_target, hit_chance
from game import GameSession
from models import CastAction, DecideAction, SettleCombatAction, Vec2, WorldDoAction
from srd.abilities import ABILITIES, enablement, granted_ability_ids_for, legal_targets


def _settle(g: GameSession) -> None:
    while g._pending is not None or g._playback_queue:
        g.apply(SettleCombatAction())
from srd.hide import observer_can_see
from srd.hunter_devotion import light_cells
from srd.wave_d import (
    PRAYER_OF_HEALING_COMBAT_REASON,
    WAVE_D_FOLLOWUPS,
    WAVE_D_SPELLS,
    metal_options_for,
)


def _fresh_game(seed: int = 7) -> GameSession:
    g = GameSession(rng=random.Random(seed))
    g.deployment_pending = False
    g.show_deployment_zone = False
    g.initiative_order = []
    g.active_side = "player"
    return g


def _give_spell(unit, spell_id: str, *, level: int = 3, slots_1: int = 4, slots_2: int = 3, slots_3: int = 2):
    unit.class_level = max(unit.class_level, level)
    unit.spell_slots_1 = unit.spell_slots_1_max = max(unit.spell_slots_1_max, slots_1)
    unit.spell_slots_2 = unit.spell_slots_2_max = max(unit.spell_slots_2_max, slots_2)
    unit.spell_slots_3 = unit.spell_slots_3_max = max(unit.spell_slots_3_max, slots_3)
    if spell_id not in unit.granted_abilities:
        unit.granted_abilities = [*granted_ability_ids_for(unit), spell_id]


def _clear_scenery(g: GameSession) -> None:
    for uid in [k for k, u in g.units.items() if u.controller == "scenery"]:
        del g.units[uid]


def test_wave_d1_catalog_enabled_and_followups():
    for sid in WAVE_D_SPELLS:
        ab = ABILITIES[sid]
        assert ab.disabled_reason is None, f"{sid} should be enabled"
    for fid in WAVE_D_FOLLOWUPS:
        assert fid in ABILITIES
        assert ABILITIES[fid].disabled_reason is None


def test_darkness_blocks_darkvision_allows_truesight_dispels_l2_light_and_preserves_grease():
    g = _fresh_game(11)
    _clear_scenery(g)
    mage = g.units["mage-1"]
    fighter = g.units["fighter-1"]
    goblin = g.units["spear-1"]
    _give_spell(mage, "darkness")
    _give_spell(mage, "grease")
    mage.position.x, mage.position.y = 4, 8
    fighter.position.x, fighter.position.y = 5, 8
    goblin.position.x, goblin.position.y = 7, 8

    # First cast non-Concentration Grease at (2, 2) so we verify Darkness preserves it.
    g.selected_unit_id = mage.id
    g.apply(CastAction(unit_id=mage.id, ability_id="grease", target=Vec2(x=2, y=2)))
    g.apply(CastAction(unit_id=mage.id, ability_id="grease", confirm=True))
    _settle(g)
    mage.action_available = True
    g._spell_slot_turn.paid_casts.clear()

    # Give goblin Darkvision (60 ft) + Produce Flame + mundane lantern + Sacred Weapon (non-spell).
    fighter.darkvision_feet = 60
    goblin.darkvision_feet = 60
    goblin.conditions.append("produce_flame")
    goblin.carried_light = {"bright": 4, "total": 8}
    goblin.sacred_weapon = {"weapon": "Spear", "weapon_id": ""}
    goblin.timed_conditions["sacred_weapon"] = 10

    # Cast Darkness centered on goblin (7, 8)
    g.apply(CastAction(unit_id=mage.id, ability_id="darkness", target=Vec2(x=7, y=8)))
    g.apply(CastAction(unit_id=mage.id, ability_id="darkness", confirm=True))

    area_ids = {a.ability_id for a in mage.area_effects}
    assert "darkness" in area_ids
    assert "grease" in area_ids  # non-Concentration Grease preserved!

    # Produce Flame (L0 light spell) dispelled; Sacred Weapon (Channel Divinity, non-spell) kept.
    assert "produce_flame" not in goblin.conditions
    assert goblin.timed_conditions.get("sacred_weapon", 0) > 0

    # Nonmagical light cannot illuminate inside Darkness.
    bright, dim = light_cells(g)
    assert (7, 8) not in bright and (7, 8) not in dim

    # Darkvision cannot see into Darkness.
    assert not observer_can_see(fighter, goblin, g.units.values())

    # Truesight CAN see through magical Darkness.
    fighter.senses.append("truesight")
    g._refresh_area_projection()
    assert observer_can_see(fighter, goblin, g.units.values())

    # Blindsight CAN also see through magical Darkness.
    fighter.senses = ["blindsight"]
    g._refresh_area_projection()
    assert observer_can_see(fighter, goblin, g.units.values())


def test_darkvision_grants_150ft_vision_without_concentration():
    g = _fresh_game(12)
    _clear_scenery(g)
    g.arena_dark = True
    mage = g.units["mage-1"]
    fighter = g.units["fighter-1"]
    goblin = g.units["spear-1"]
    _give_spell(mage, "darkvision")
    mage.darkvision_feet = 0
    fighter.darkvision_feet = 0
    mage.position.x, mage.position.y = 2, 2
    fighter.position.x, fighter.position.y = 3, 2
    goblin.position.x, goblin.position.y = 12, 2
    g._refresh_area_projection()
    assert not observer_can_see(fighter, goblin, g.units.values())

    g.selected_unit_id = mage.id
    g.apply(CastAction(unit_id=mage.id, ability_id="darkvision", target_id=fighter.id))
    assert "darkvision" in fighter.conditions
    assert mage.concentrating_ability == ""  # No Concentration!
    assert observer_can_see(fighter, goblin, g.units.values())


def test_heat_metal_weapon_vs_armor_choice_drop_disadv_and_reburn():
    g = _fresh_game(15)
    _clear_scenery(g)
    caster = g.units["cleric-1"]
    _give_spell(caster, "heat_metal", level=5, slots_2=3, slots_3=2)
    caster.position.x, caster.position.y = 5, 5

    # Non-metal goblin (Club) cannot be targeted.
    club_goblin = g.units["club-1"]
    club_goblin.position.x, club_goblin.position.y = 7, 5
    assert metal_options_for(club_goblin) == []

    # Dual-metal target: medium/heavy armor + metal sword -> prompts caster to choose!
    armored_foe = g.units["spear-1"]
    armored_foe.position.x, armored_foe.position.y = 8, 5
    armored_foe.armor_category = "heavy"
    armored_foe.attack_name = "Longsword"
    armored_foe.hp = armored_foe.hp_max = 60
    opts = metal_options_for(armored_foe)
    assert [k for k, _ in opts] == ["armor", "weapon"]

    legal_ids = {u.id for u in legal_targets(caster, ABILITIES["heat_metal"], g.units.values())}
    assert armored_foe.id in legal_ids
    assert club_goblin.id not in legal_ids

    # Cast Heat Metal -> triggers choice dialog (armor vs weapon)
    g.selected_unit_id = caster.id
    state = g.apply(CastAction(unit_id=caster.id, ability_id="heat_metal", target_id=armored_foe.id))
    assert state.pending_decision is not None
    assert state.pending_decision.label == "Heat Metal"
    assert state.pending_decision.icon == "heat_metal"
    assert [o.id for o in state.pending_decision.options] == ["armor", "weapon", "skip"]

    # Pick Armor -> deals 2d8 Fire, cannot drop armor -> Disadvantage on attacks!
    hp_before = armored_foe.hp
    g.apply(DecideAction(decision_id=state.pending_decision.id, option_id="armor"))
    _settle(g)
    caster = g.units["cleric-1"]
    armored_foe = g.units["spear-1"]
    assert armored_foe.hp < hp_before
    assert not armored_foe.dropped_weapon
    assert "heat_metal" in armored_foe.conditions
    assert "heat_metal_disadv" in armored_foe.conditions
    assert "heat_metal_burn" in granted_ability_ids_for(caster)

    # Disadvantage reduces hit_chance vs normal
    disadv_chance = hit_chance(armored_foe, caster, g.units.values())
    armored_foe.conditions.remove("heat_metal_disadv")
    normal_chance = hit_chance(armored_foe, caster, g.units.values())
    assert disadv_chance < normal_chance
    armored_foe.conditions.append("heat_metal_disadv")

    # Cannot re-burn on the same turn
    ok_same_turn, reason, _ = enablement(caster, ABILITIES["heat_metal_burn"], g.units.values())
    assert not ok_same_turn
    assert "later turns" in (reason or "").lower()

    # Next turn: Bonus Action re-burn works!
    caster.mastery_used.clear()
    caster.bonus_available = True
    ok_next, _, _ = enablement(caster, ABILITIES["heat_metal_burn"], g.units.values())
    assert ok_next
    hp_mid = armored_foe.hp
    g.apply(CastAction(unit_id=caster.id, ability_id="heat_metal_burn"))
    assert armored_foe.hp < hp_mid


def test_heat_metal_weapon_drop_on_failed_con_save():
    g = _fresh_game(2)
    _clear_scenery(g)
    caster = g.units["cleric-1"]
    _give_spell(caster, "heat_metal")
    caster.wisdom = 20  # High DC so goblin fails CON save reliably
    caster.position.x, caster.position.y = 5, 5

    spear_gob = g.units["spear-1"]
    spear_gob.position.x, spear_gob.position.y = 7, 5
    spear_gob.hp = spear_gob.hp_max = 40
    spear_gob.constitution = 4  # -3 CON save -> guaranteed fail vs DC 15

    # Only weapon is metal -> no choice prompt, directly burns & drops weapon!
    g.selected_unit_id = caster.id
    state = g.apply(CastAction(unit_id=caster.id, ability_id="heat_metal", target_id=spear_gob.id))
    assert state.pending_decision is None
    assert spear_gob.hp < 40
    assert spear_gob.dropped_weapon is True


def test_suggestion_modes_allied_damage_break_and_deafened():
    g = _fresh_game(21)
    _clear_scenery(g)
    mage = g.units["mage-1"]
    fighter = g.units["fighter-1"]
    goblin = g.units["spear-1"]
    _give_spell(mage, "suggestion")
    mage.intelligence = 26  # DC 18 vs goblin WIS 4 (-3) -> guaranteed fail
    mage.position.x, mage.position.y = 5, 8
    fighter.position.x, fighter.position.y = 4, 8
    goblin.position.x, goblin.position.y = 7, 8
    goblin.wisdom = 4  # -3 WIS -> reliably fails

    # Deafened target cannot be targeted by Suggestion
    goblin.conditions.append("deafened")
    assert goblin not in legal_targets(mage, ABILITIES["suggestion"], g.units.values())
    goblin.conditions.remove("deafened")
    assert goblin in legal_targets(mage, ABILITIES["suggestion"], g.units.values())

    # Cast Suggestion -> prompt with 3 modes
    g.selected_unit_id = mage.id
    state = g.apply(CastAction(unit_id=mage.id, ability_id="suggestion", target_id=goblin.id))
    assert state.pending_decision is not None
    assert state.pending_decision.label == "Suggestion"
    assert state.pending_decision.icon == "suggestion"
    assert [o.id for o in state.pending_decision.options] == ["retreat", "stand_down", "drop_withdraw", "skip"]

    # Choose drop_withdraw -> goblin is Charmed + obeys on AI turn, drops weapon, retreats, and Suggestion ends!
    g.apply(DecideAction(decision_id=state.pending_decision.id, option_id="drop_withdraw"))
    _settle(g)
    mage = g.units["mage-1"]
    fighter = g.units["fighter-1"]
    goblin = g.units["spear-1"]
    assert "charmed" in goblin.conditions
    assert "suggestion" in goblin.conditions
    start_dist = max(abs(goblin.position.x - mage.position.x), abs(goblin.position.y - mage.position.y))

    assert g._obey_suggestion(goblin) is True
    assert goblin.dropped_weapon is True
    end_dist = max(abs(goblin.position.x - mage.position.x), abs(goblin.position.y - mage.position.y))
    assert end_dist > start_dist
    assert "suggestion" not in goblin.conditions
    assert mage.concentrating_ability == ""

    # Allied damage breaks Stand Down Suggestion immediately!
    mage.action_available = True
    g._spell_slot_turn.paid_casts.clear()
    goblin.position.x, goblin.position.y = 7, 8
    state2 = g.apply(CastAction(unit_id=mage.id, ability_id="suggestion", target_id=goblin.id))
    g.apply(DecideAction(decision_id=state2.pending_decision.id, option_id="stand_down"))
    _settle(g)
    mage = g.units["mage-1"]
    fighter = g.units["fighter-1"]
    goblin = g.units["spear-1"]
    assert "suggestion" in goblin.conditions
    g._status_damage(goblin, 5, source=fighter)
    assert "suggestion" not in goblin.conditions
    assert mage.concentrating_ability == ""


def test_jump_upcast_and_leap_skips_intermediate_hazards_once_per_turn():
    g = _fresh_game(33)
    _clear_scenery(g)
    mage = g.units["mage-1"]
    fighter = g.units["fighter-1"]
    _give_spell(mage, "jump", level=3, slots_1=4, slots_2=3)
    _give_spell(mage, "spike_growth", level=3, slots_2=3)
    mage.position.x, mage.position.y = 1, 8
    fighter.position.x, fighter.position.y = 1, 7
    for u in g.units.values():
        if u.controller == "ai" and (u.position.x, u.position.y) == (7, 5):
            u.position.x, u.position.y = 14, 0

    # Cast Spike Growth centered at (6, 10) -> covers x=2..10, y=6..14.
    # Leaping from (1, 7) to (7, 5) clears the intervening spiky tiles and lands safely outside!
    g.selected_unit_id = mage.id
    g.apply(CastAction(unit_id=mage.id, ability_id="spike_growth", target=Vec2(x=6, y=10)))
    g.apply(CastAction(unit_id=mage.id, ability_id="spike_growth", confirm=True))
    _settle(g)

    # Upcast Jump at L2 on both mage and fighter (no Concentration; Spike Growth stays active!)
    mage.bonus_available = True
    g._spell_slot_turn.paid_casts.clear()
    g.apply(CastAction(unit_id=mage.id, ability_id="jump", slot_level=2, target_ids=[mage.id, fighter.id], confirm=True))
    _settle(g)
    assert "jump" in mage.conditions
    assert "jump" in fighter.conditions
    assert mage.concentrating_ability == "spike_growth"  # Jump is NOT Concentration!
    assert "jump_leap" in granted_ability_ids_for(fighter)

    # Fighter leaps 6 squares (30 ft) from (1, 7) to (7, 5) over the Spike Growth corner!
    hp_before = fighter.hp
    move_before = fighter.movement_remaining
    g.selected_unit_id = fighter.id
    g.apply(CastAction(unit_id=fighter.id, ability_id="jump_leap", target=Vec2(x=7, y=5)))
    assert (fighter.position.x, fighter.position.y) == (7, 5)
    assert fighter.hp == hp_before  # Skipped intermediate Spike Growth!
    assert fighter.movement_remaining == move_before - 2.0  # Spent 10 ft (2 squares)

    # Once per turn: second Jump Leap on same turn is disabled!
    ok_second, reason, _ = enablement(fighter, ABILITIES["jump_leap"], g.units.values())
    assert not ok_second
    assert "already used" in (reason or "").lower()


def test_prayer_of_healing_disabled_in_combat_and_works_in_exploration_with_long_rest_lock():
    # 1) Disabled in combat with truthful 10-min out-of-combat reason.
    g = _fresh_game(41)
    cleric = g.units["cleric-1"]
    _give_spell(cleric, "prayer_of_healing", level=3, slots_2=2)
    ok, reason, _ = enablement(cleric, ABILITIES["prayer_of_healing"], g.units.values())
    assert not ok
    assert reason == PRAYER_OF_HEALING_COMBAT_REASON

    # 2) Exploration WorldSession: 10-minute Short Rest + 2d8 HP + 1/Long Rest lock!
    from adventure.world import WorldSession

    world = WorldSession(rng=random.Random(42))
    units = world._resource_units()
    cleric_w = next(u for u in units.values() if u.class_kit == "cleric" or u.kind == "cleric")
    fighter_w = next(u for u in units.values() if u.id != cleric_w.id)
    _give_spell(cleric_w, "prayer_of_healing", level=3, slots_2=2)
    cleric_w.subclass = "life_domain"  # Verify Disciple of Life (+4 HP at L2)!
    fighter_w.hp = max(1, fighter_w.hp_max - 15)
    world.party_hp[fighter_w.id] = (fighter_w.hp, fighter_w.hp_max)
    fighter_w.feature_uses["second_wind"] = 0

    # Ensure current location allows rest
    loc = world._location()
    loc.rest_allowed = True

    actions = world._short_rest_actions()
    prayer_acts = [a for a in actions if a.id.startswith("short-rest:prayer_of_healing:")]
    assert prayer_acts
    assert prayer_acts[0].enabled

    rounds_before = world.elapsed_rounds
    slots_before = cleric_w.spell_slots_2
    hp_before = fighter_w.hp

    world.apply(WorldDoAction(action_id=prayer_acts[0].id))

    assert world.elapsed_rounds == rounds_before + 100  # 10 minutes = 100 rounds!
    assert cleric_w.spell_slots_2 == slots_before - 1
    assert fighter_w.hp > hp_before
    assert fighter_w.feature_uses["second_wind"] >= 1  # Short Rest recovery!
    assert fighter_w.feature_uses.get("prayer_of_healing_rested") == 1
    assert fighter_w.id in world.short_rest_unit_ids  # Can still spend Hit Dice!

    # Finish resting -> Prayer of Healing now disabled until Long Rest!
    world.apply(WorldDoAction(action_id="short-rest:finish"))
    actions_after = [a for a in world._short_rest_actions() if a.id.startswith("short-rest:prayer_of_healing:")]
    assert actions_after and not actions_after[0].enabled
    assert "Long Rest" in (actions_after[0].reason or "")

    # Long Rest clears prayer_of_healing_rested lock!
    world._long_rest()
    assert fighter_w.feature_uses.get("prayer_of_healing_rested", 0) == 0
    actions_recharged = [a for a in world._short_rest_actions() if a.id.startswith("short-rest:prayer_of_healing:")]
    assert actions_recharged and actions_recharged[0].enabled


def test_levitate_aloft_melee_block_movement_lock_altitude_toggle_and_gentle_descent():
    g = _fresh_game(55)
    _clear_scenery(g)
    mage = g.units["mage-1"]
    fighter = g.units["fighter-1"]
    goblin = g.units["spear-1"]
    _give_spell(mage, "levitate")
    mage.intelligence = 22
    mage.position.x, mage.position.y = 4, 8
    fighter.position.x, fighter.position.y = 6, 8
    goblin.position.x, goblin.position.y = 7, 8
    goblin.constitution = 4  # Fails CON save

    # Before Levitate: fighter (melee) can attack adjacent goblin.
    occ = g._occupied(except_unit_id=fighter.id)
    assert can_attack_target(g.grid, fighter, goblin, occ, g.units.values())

    # Cast Levitate on hostile goblin -> rises 20 ft aloft (hover_z = 2)
    g.selected_unit_id = mage.id
    g.apply(CastAction(unit_id=mage.id, ability_id="levitate", target_id=goblin.id))
    _settle(g)
    assert "levitate" in goblin.conditions
    assert goblin.flight_altitude_feet == 20
    assert goblin.hover_z == 2
    assert "levitate_altitude" in granted_ability_ids_for(mage)

    # Melee attacks cannot bridge 20-ft vertical gap (either direction); ranged still hits!
    assert not can_attack_target(g.grid, fighter, goblin, occ, g.units.values())
    occ_g = g._occupied(except_unit_id=goblin.id)
    assert not can_attack_target(g.grid, goblin, fighter, occ_g, g.units.values())
    occ_m = g._occupied(except_unit_id=mage.id)
    assert can_attack_target(g.grid, mage, goblin, occ_m, g.units.values())

    # Free horizontal walk blocked while suspended away from scenery.
    g._recompute_reachable(goblin)
    assert g._reachable == {}

    # Next turn: caster uses Action levitate_altitude to lower goblin to 0 ft
    mage.action_available = True
    g.apply(CastAction(unit_id=mage.id, ability_id="levitate_altitude"))
    _settle(g)
    assert goblin.flight_altitude_feet == 0
    assert goblin.hover_z == 0
    assert can_attack_target(g.grid, fighter, goblin, occ, g.units.values())

    # Raise goblin back to 20 ft, then drop Concentration -> gentle descent with 0 fall damage!
    mage.action_available = True
    g.apply(CastAction(unit_id=mage.id, ability_id="levitate_altitude"))
    _settle(g)
    assert goblin.flight_altitude_feet == 20
    hp_before = goblin.hp
    g._end_concentration(mage.id)
    assert goblin.flight_altitude_feet == 0
    assert goblin.hover_z == 0
    assert goblin.hp == hp_before  # Gentle descent: 0 fall damage!

    # Self-Levitate: auto-succeeds (no save) & levitate_altitude costs Free!
    mage.action_available = True
    g._spell_slot_turn.paid_casts.clear()
    g.apply(CastAction(unit_id=mage.id, ability_id="levitate", target_id=mage.id))
    _settle(g)
    assert mage.flight_altitude_feet == 20
    assert mage.hover_z == 2
    eff = g._effective_ability(mage, ABILITIES["levitate_altitude"])
    assert eff.cost == "free"
    mage.action_available = False  # Even with no Action left, self-altitude toggle works!
    g.apply(CastAction(unit_id=mage.id, ability_id="levitate_altitude"))
    assert mage.flight_altitude_feet == 0
    assert mage.hover_z == 0
