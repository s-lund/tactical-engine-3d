"""Druid Spell List and Spell Descriptions → Wind Walk, rules/SRD_CC_v5.2.pdf p. 174."""

import pytest

from adventure.catalog import load_adventure
from adventure.progression import LEVEL_FIVE_SUBCLASSES
from adventure.resources import advance_level
from adventure.world import WorldSession
from game import GameSession
from models import (
    ArmAction, AttackAction, CastAction, CharacterDraft, ConfirmDeploymentAction, DashAction, DecideAction,
    DodgeAction, EndTurnAction, Vec3, WorldDoAction, WorldSnapshot,
)
from srd.abilities import get_ability
from srd.c5_l4_l6_spells import set_spell_slots
from srd.character import finalize_character
from srd.mastery import effective_speed
from srd.opportunity import can_make_opportunity, split_path_at_opportunity
from srd.spell_access import apply_choices, pending_view
from srd.spells_l4_l6.wind_walk import (
    CLOUD, COMBAT_REASON, DURATION_ROUNDS, FORM_REASON, HEIGHT, ID, REVERT, advance, set_height,
    state,
)
from srd.status import damage_after_traits, remove_status

CID = "cleric-1"
PREFIX = f"spell-w5:{ID}:{CID}:"


def prepare_druid(session: GameSession):
    record = finalize_character(CharacterDraft(
        name="Mira", species_id="human", class_id="druid", background_id="criminal"))
    session.reset(party=[record])
    caster = session.units[record.id]
    for level in range(2, 12):
        if level == 3:
            caster.subclass = LEVEL_FIVE_SUBCLASSES["druid"]
        advance_level(caster, level)
        view = pending_view(caster)
        assert view is not None and view.level == level
        assert (ID in {option.id for option in view.options}) == (level == 11)
        selection = view.recommended.model_copy(deep=True)
        if level == 11 and ID not in selection.prepared:
            selection.prepared[-1] = ID
        apply_choices(caster, selection, view.revision)
    session.active_unit_id = session.selected_unit_id = caster.id
    session.deployment_pending = session.show_deployment_zone = False
    return caster


def expedition():
    """The ready-made party. Its caster gets the prepared spell and one slot."""
    world = WorldSession(ir=load_adventure("hollowbeck"))
    caster = world._resource_units()[CID]
    caster.granted_abilities = [*caster.granted_abilities, ID]
    set_spell_slots(caster, 6, 1)
    return world


def reload_world(world):
    snapshot = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    return WorldSession(ir=world.ir, snapshot=snapshot)


def do(world, action_id):
    world.apply(WorldDoAction(action_id=action_id))


def rows(world):
    return {a.id: a for a in world._available_actions()}


def cast_all(world):
    do(world, PREFIX + "open")
    do(world, PREFIX + "cast")
    return world._resource_units()


def phases(world):
    return {uid: (state(u) or {}).get("phase") for uid, u in world._resource_units().items()}


def test_druid_selects_the_spell_and_combat_casting_is_restricted():
    game = GameSession()
    caster = prepare_druid(game)
    assert ID in caster.granted_abilities
    row = next(a for a in game._combat_actions(caster) if a.id == ID)
    assert not row.enabled and row.reason == COMBAT_REASON
    with pytest.raises(ValueError):
        game.apply(CastAction(unit_id=caster.id, ability_id=ID, confirm=True))
    assert game.units[caster.id].spell_slots_6 == 1


def test_cast_chooses_willing_companions_and_cancel_is_free():
    world = expedition()
    start = world.elapsed_rounds
    do(world, PREFIX + "open")
    do(world, PREFIX + "cancel")
    assert world.elapsed_rounds == start
    assert world._resource_units()[CID].spell_slots_6 == 1
    with pytest.raises(ValueError):
        do(world, PREFIX + "cast")
    do(world, PREFIX + "open")
    world = reload_world(world)
    do(world, PREFIX + "toggle:fighter-1")  # Unwilling creatures stay behind.
    with pytest.raises(ValueError):
        do(world, PREFIX + "toggle:stranger")
    do(world, PREFIX + "cast")
    units = world._resource_units()
    assert phases(world) == {uid: None if uid == "fighter-1" else "cloud" for uid in units}
    assert units[CID].spell_slots_6 == 0 and world.elapsed_rounds == start + 10
    assert state(units[CID])["expires_round"] == start + 10 + DURATION_ROUNDS
    assert PREFIX + "open" not in {k for k, a in rows(world).items() if a.enabled}


def test_no_slot_rejects():
    world = expedition()
    set_spell_slots(world._resource_units()[CID], 6, 0)
    assert rows(world)[PREFIX + "open"].reason == "No level 6 spell slot remaining."
    with pytest.raises(ValueError):
        do(world, PREFIX + "open")


def test_mixed_forms_change_on_the_minute():
    world = expedition()
    units = cast_all(world)
    rogue = units["rogue-1"]
    assert effective_speed(rogue) >= 60 and "prone" in rogue.condition_immunities
    assert damage_after_traits(rogue, 20, "slashing") == 10
    assert damage_after_traits(rogue, 20, "fire") == 20
    # Everyone is a cloud, so nobody can handle ordinary tasks.
    blocked = [a for a in rows(world).values() if a.reason == "Someone must return to normal form first."]
    assert blocked and all(not a.enabled for a in blocked)
    do(world, "spell-wind-walk:revert:rogue-1")
    rogue = world._resource_units()["rogue-1"]
    assert phases(world)["rogue-1"] == "solid" and phases(world)[CID] == "cloud"
    assert "stunned" not in rogue.conditions and "prone" not in rogue.condition_immunities
    assert damage_after_traits(rogue, 20, "slashing") == 20
    assert not [a for a in rows(world).values()
                if a.reason == "Someone must return to normal form first."]
    world = reload_world(world)
    do(world, "spell-wind-walk:cloud:rogue-1")
    assert set(phases(world).values()) == {"cloud"}


def test_stunned_for_exactly_one_minute():
    from srd.spells_l4_l6.wind_walk import begin, change_form
    unit = expedition()._resource_units()["rogue-1"]
    begin(unit, CID, 0)
    change_form(unit, 5)
    assert {"stunned", "incapacitated", ID} <= set(unit.conditions)
    advance(unit, 14, pytest.fail)
    assert "stunned" in unit.conditions
    advance(unit, 15, pytest.fail)
    assert not {"stunned", "incapacitated", ID} & set(unit.conditions)
    change_form(unit, 15)
    with pytest.raises(ValueError):
        change_form(unit, 15)


def test_reload_keeps_form_height_and_time():
    world = expedition()
    cast_all(world)
    do(world, "travel:loc.street")
    do(world, "spell-wind-walk:height:300")
    before = {uid: (dict(state(u)), u.flight_altitude_feet, u.hover_z, sorted(u.conditions))
              for uid, u in world._resource_units().items()}
    world = reload_world(world)
    after = {uid: (dict(state(u)), u.flight_altitude_feet, u.hover_z, sorted(u.conditions))
             for uid, u in world._resource_units().items()}
    assert after == before and after[CID][1] == 300
    left = after[CID][0]["expires_round"] - world.elapsed_rounds
    world._elapse(left - 1)
    assert phases(world)[CID] == "cloud"
    world._elapse(1)
    assert phases(world)[CID] == "descending"
    world = reload_world(world)
    world._elapse(5)
    unit = world._resource_units()[CID]
    assert state(unit) is None and unit.flight_altitude_feet == 0


@pytest.mark.parametrize(("feet", "fallen"), [(300, None), (600, None), (900, 300)])
def test_expiry_aloft_lands_safely_or_falls_the_rest(feet, fallen):
    world = expedition()
    unit = cast_all(world)[CID]
    set_height(unit, feet)
    falls = []
    end = state(unit)["expires_round"]
    advance(unit, end, lambda u, f: falls.append(f))
    assert unit.flight_altitude_feet == feet and effective_speed(unit) == 0
    advance(unit, end + 1, lambda u, f: falls.append(f))
    assert unit.flight_altitude_feet == feet - 60
    advance(unit, end + 10, lambda u, f: falls.append(f))
    assert falls == ([fallen] if fallen else [])
    assert state(unit) is None and ID not in unit.conditions


def test_world_fall_after_the_minute_deals_damage():
    world = expedition()
    for unit in cast_all(world).values():
        set_height(unit, 900)
        unit.hp = unit.hp_max = 60
        world.party_hp[unit.id] = (60, 60)
    world.dice.roll = lambda count, sides: count
    left = state(world._resource_units()[CID])["expires_round"] - world.elapsed_rounds
    world._elapse(left + 10)
    for uid, unit in world._resource_units().items():
        assert unit.hp == 40 and world.party_hp[uid] == (40, 60)


def test_dispel_starts_the_descent():
    world = expedition()
    unit = cast_all(world)[CID]
    set_height(unit, 60)
    remove_status(unit, spell=ID)
    advance(unit, world.elapsed_rounds, pytest.fail)
    assert state(unit)["phase"] == "descending"
    advance(unit, world.elapsed_rounds + 1, pytest.fail)
    assert state(unit) is None


def arena():
    world = expedition()
    cast_all(world)
    world.location_id = "loc.desecrated_row"
    world._start_combat(world.ir.encounter_at(world.location_id))
    game = world.game
    game.deployment_pending = game.show_deployment_zone = False
    for uid, (x, y) in zip(world.party_hp, [(2, 2), (3, 2), (2, 3), (3, 3)], strict=True):
        game.units[uid].position = Vec3(x=x, y=y)
    activate(game, CID)
    return world


def activate(game, uid):
    unit = game.units[uid]
    game.active_unit_id = game.selected_unit_id = uid
    unit.action_available = unit.bonus_available = True
    unit.movement_remaining = effective_speed(unit)
    game._recompute_reachable(unit)


def test_combat_cloud_limits_and_height():
    world = arena()
    game = world.game
    caster = game.units[CID]
    foe = next(u for u in game.units.values() if u.controller == "ai")
    for action in (DodgeAction(unit_id=CID), AttackAction(unit_id=CID, target_id=foe.id)):
        with pytest.raises(ValueError):
            game.apply(action)
    assert caster.action_available and not game.to_state().attackable_unit_ids
    other = next(k for k in caster.granted_abilities if k not in {ID, HEIGHT, REVERT})
    with pytest.raises(ValueError):
        game.apply(CastAction(unit_id=CID, ability_id=other, confirm=True))
    game.wind_walk_sky = True
    game.apply(CastAction(unit_id=CID, ability_id=HEIGHT, confirm=True))
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="skip"))
    assert game.units[CID].flight_altitude_feet == 0
    before = game.units[CID].movement_remaining
    game.apply(CastAction(unit_id=CID, ability_id=HEIGHT, confirm=True))
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="60"))
    caster = game.units[CID]
    assert caster.flight_altitude_feet == 60 and caster.movement_remaining == before - 12
    from combat import can_attack_target
    foe.position = Vec3(x=caster.position.x + 1, y=caster.position.y)
    if foe.range_feet <= 5:
        assert not can_attack_target(game.grid, foe, caster, set(), game.units.values())
    game.apply(DashAction(unit_id=CID))
    assert not game.units[CID].action_available


def test_combat_revert_is_a_magic_action_and_survives_leaving():
    world = arena()
    game = world.game
    game.apply(CastAction(unit_id=CID, ability_id=REVERT, confirm=True))
    caster = game.units[CID]
    assert not caster.action_available and "stunned" in caster.conditions
    due = state(caster)["until"]
    from game_spells_l4_l6.wind_walk import clock, on_turn_start
    game.round_number = max(1, game.round_number)
    game.round_number += due - clock(game)
    on_turn_start(game, caster)
    assert state(caster)["phase"] == "solid" and "stunned" not in caster.conditions
    activate(game, CID)
    game.apply(CastAction(unit_id=CID, ability_id=CLOUD, confirm=True))
    assert state(game.units[CID])["phase"] == "forming" and ID not in game.units[CID].conditions


def test_only_an_all_cloud_party_travels_fast():
    def journey(revert):
        world = expedition()
        cast_all(world)
        world.flags.add("flag.mine_located")
        do(world, "travel:loc.street")
        if revert:
            do(world, "spell-wind-walk:revert:rogue-1")
        from adventure.world_spells_l4_l6.wind_walk import travel_rounds
        return travel_rounds(world, 1)
    assert journey(False) == 720
    assert journey(True) == 7200


def test_travel_prorates_when_the_spell_runs_out():
    from adventure.world_spells_l4_l6.wind_walk import travel_rounds
    world = expedition()
    cast_all(world)
    world._elapse(DURATION_ROUNDS - 100)
    assert travel_rounds(world, 1) == 100 + 7200 - 1000


def test_roof_limits_height():
    world = expedition()
    cast_all(world)
    offered = [k for k in rows(world) if k.startswith("spell-wind-walk:height:")]
    assert offered == ["spell-wind-walk:height:20"]
    with pytest.raises(ValueError):
        do(world, "spell-wind-walk:height:300")


def test_a_real_fight_gives_clouds_their_speed_and_shows_time_left():
    from l4_closeout_support import drain
    world = expedition()
    cast_all(world)
    world.location_id = "loc.desecrated_row"
    world._start_combat(world.ir.encounter_at(world.location_id))
    game = world.game
    for unit in game.units.values():
        if unit.controller == "player":
            unit.hp = unit.hp_max = 500
    drain(world, world.apply(ConfirmDeploymentAction()))
    assert game.initiative_order
    seen = set()
    for _ in range(8):
        unit = game.units[game.active_unit_id]
        view = next(u for u in world.to_state().units if u.id == unit.id)
        assert unit.movement_remaining >= 60 and view.movement_max == effective_speed(unit)
        effect = next(e for e in view.effects if e.id == ID)
        assert effect.remaining_rounds is None
        assert effect.detail == "Cloud form. 8 h 0 min left."
        seen.add(unit.id)
        drain(world, world.apply(EndTurnAction()))
    assert seen == set(world.party_hp)


def test_sides_without_initiative_also_restore_cloud_speed():
    from l4_closeout_support import drain
    world = arena()
    for unit in world.game.units.values():
        unit.hp = unit.hp_max = 500
    world.game.units[CID].movement_remaining = 0
    drain(world, world.apply(EndTurnAction()))
    assert world.game.units[CID].movement_remaining >= 60


def melee(unit):
    unit.attack_kind, unit.range_feet, unit.reaction_available = "melee", 5, True
    unit.damage_dice = unit.damage_dice or "1d6"
    return unit


def hostile_beside_cloud(height):
    """A foe two steps from leaving the caster's square, with everyone else out of reach."""
    game = arena().game
    caster = melee(game.units[CID])
    foe = melee(next(u for u in game.units.values() if u.controller == "ai"))
    game.units = {CID: caster, foe.id: foe}
    foe.position = Vec3(x=caster.position.x + 1, y=caster.position.y)
    set_height(caster, height)
    return game, caster, foe


@pytest.mark.parametrize("height", [0, 60])
def test_clouds_make_no_opportunity_attacks(height):
    game, caster, foe = hostile_beside_cloud(height)
    here = (foe.position.x, foe.position.y)
    path = [here, (here[0] + 1, here[1])]
    assert not can_make_opportunity(caster)
    assert split_path_at_opportunity(foe, path, game.units.values()) == []
    # The same creature in normal form on the ground does threaten that step.
    caster.conditions.remove(ID)
    set_height(caster, 0)
    assert split_path_at_opportunity(foe, path, game.units.values()) == [(0, [caster])]


def test_a_queued_opportunity_attack_is_dropped_for_a_cloud():
    from game_playback import PendingCombat
    game, caster, foe = hostile_beside_cloud(0)
    hp = foe.hp
    game._enqueue(PendingCombat(attacker_id=CID, defender_id=foe.id, opportunity=True))
    game.to_state()
    assert game.units[foe.id].hp == hp and game.units[CID].reaction_available


@pytest.mark.parametrize("height,threatens", [(0, True), (60, False)])
def test_ground_foe_threatens_only_a_cloud_in_reach(height, threatens):
    game, caster, foe = hostile_beside_cloud(height)
    here = (caster.position.x, caster.position.y)
    hits = split_path_at_opportunity(caster, [here, (here[0] - 1, here[1])], game.units.values())
    assert bool(hits) is threatens


def test_a_descending_traveler_cannot_reach_the_ground():
    _game, caster, foe = hostile_beside_cloud(300)
    caster.conditions = ["wind_walk_descent"]
    here = (foe.position.x, foe.position.y)
    path = [here, (here[0] + 1, here[1])]
    assert can_make_opportunity(caster) and split_path_at_opportunity(foe, path, [caster, foe]) == []


def test_a_cloud_cannot_retaliate():
    from srd.c5_l6_12_classes import can_retaliate
    _game, caster, foe = hostile_beside_cloud(0)
    caster.class_kit, caster.subclass, caster.class_level = "barbarian", "berserker", 10
    assert not can_retaliate(caster, foe, damage_taken=5)
    caster.conditions.remove(ID)
    assert can_retaliate(caster, foe, damage_taken=5)


@pytest.mark.parametrize("ability_id", ["cast_scroll", "authored_interaction", "action_surge", "release_grapple"])
def test_free_abilities_are_blocked_in_cloud_form(ability_id):
    game = arena().game
    caster = game.units[CID]
    caster.granted_abilities = [*caster.granted_abilities, ability_id]
    ability = get_ability(ability_id)
    assert ability.cost == "free"
    assert game._ability_enablement(caster, ability, game.units.values())[:2] == (False, FORM_REASON)
    for action in (CastAction(unit_id=CID, ability_id=ability_id, confirm=True),
                   ArmAction(unit_id=CID, action_id=ability_id)):
        with pytest.raises(ValueError, match="cloud form"):
            game.apply(action)
    row = next((a for a in game.to_state().combat_actions if a.id == ability_id), None)
    assert row is None or not row.enabled


def test_followups_stay_available_in_cloud_form():
    game = arena().game
    game.wind_walk_sky = True
    rows_by_id = {a.id: a for a in game.to_state().combat_actions}
    assert rows_by_id[HEIGHT].enabled and rows_by_id[REVERT].enabled
    assert not [a.id for a in rows_by_id.values()
                if a.enabled and a.group != "dash" and a.id not in {HEIGHT, REVERT}]
