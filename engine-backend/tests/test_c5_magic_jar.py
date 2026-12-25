"""Wizard Spell List and Spell Descriptions → Magic Jar, rules/SRD_CC_v5.2.pdf p. 146."""

import random

import pytest

import adventure.world_spells_l4_l6.magic_jar as world_jar
import game_spells_l4_l6.magic_jar as combat_jar
from adventure.equipment import borrowed_body
from adventure.catalog import load_adventure
from adventure.progression import LEVEL_FIVE_SUBCLASSES
from adventure.resources import advance_level, spend_hit_die
from adventure.world import WorldSession
from campaign_player import portable_party
from game import GameSession
from models import (
    AreaEffect, AttackAction, CastAction, CharacterDraft, ConfirmDeploymentAction, DeployAction,
    DodgeAction, SelectAction, Vec2, WorldDoAction, WorldSnapshot,
)
from parties import begin_adventure, capture, new_party
from srd.abilities import get_ability, unit_spell_save_dc, legal_targets
from srd.c5_l4_l6_spells import set_spell_slots
from srd.character import finalize_character
from srd.dice import Dice
from srd.mastery import effective_speed
from srd.opportunity import can_make_opportunity
from srd.saves import SaveResult
from srd.spell_access import apply_choices, pending_view
from srd.spells_l4_l6.magic_jar import (
    BODY, COMBAT_REASON, EMPTY, FATES, GEM, ID, POSSESS, RETURN, begin, phase, possess_block,
    soul_only, state,
)

CID = "mage-1"
PREFIX = f"spell-w5:{ID}:{CID}:"
FORM = "spell-magic-jar:"
GUARD = "encounter.pen_guard:hb-1"
CAPTAIN = "encounter.vale:hb-1"
RETAINED = ("intelligence", "wisdom", "charisma", "proficiency_bonus", "class_level", "class_kit",
            "spell_slots_1", "spell_slots_3", "granted_abilities", "save_advantages", "damage_resistances")


@pytest.fixture
def saves(monkeypatch):
    """Script the next Charisma saves in order. Anything else fails the test."""
    queue = []

    def scripted(_dice, *, dc, ability, **kwargs):
        assert ability == "CHA"
        success = queue.pop(0)
        return SaveResult(10, None, 0, 0, dc if success else dc - 1, dc, success, "CHA", False, False)

    monkeypatch.setattr(world_jar, "resolve_save", scripted)
    monkeypatch.setattr(combat_jar, "resolve_save", scripted)
    return queue


def expedition(place="loc.m5"):
    """The ready-made party beside a waiting guard. Its Mage gets the spell, a slot and 500 GP."""
    world = WorldSession(ir=load_adventure("hollowbeck"), rng=random.Random(4))
    world.location_id = place
    world.currency = 500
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


def mage(world):
    return (world.game.units if world.mode == "combat" else world._resource_units())[CID]


def enter(world):
    for op in ("buy", "open", "cast"):
        do(world, PREFIX + op)
    return mage(world)


def take(world, saves, key=GUARD):
    saves.append(False)
    do(world, f"{FORM}possess:{CID}:{key}")
    return mage(world)


def one_owner(world):
    """Every body has one owner: no hero, host or empty body appears twice."""
    assert sorted(world._resource_units()) == sorted(slot.id for slot in world.party_slots)
    row = state(mage(world))
    if row is not None:
        assert (row["host"] is None) == (row["body"] is None) == (row["phase"] == "vessel")
    if world.mode == "combat":
        units = world.game.units
        order = world.game.initiative_order
        assert len(order) == len(set(order)) and set(order) <= set(units)
        if row and row["host"]:
            encounter, uid = row["host"]["key"].rsplit(":", 1)
            assert encounter != world.game.arena_encounter_id or uid not in units
        assert len([u for u in units.values() if EMPTY in u.spell_modifiers]) <= 1
    return row


# --- Selection, cost and cancellation ---------------------------------------

def test_wizard_selects_the_spell_and_combat_casting_is_restricted():
    game = GameSession()
    record = finalize_character(CharacterDraft(
        name="Mira", species_id="human", class_id="wizard", background_id="criminal"))
    game.reset(party=[record])
    caster = game.units[record.id]
    for level in range(2, 12):
        if level == 3:
            caster.subclass = LEVEL_FIVE_SUBCLASSES["wizard"]
        advance_level(caster, level)
        view = pending_view(caster)
        selection = view.recommended.model_copy(deep=True)
        assert (ID in {o.id for o in view.options}) == (level == 11)
        if level == 11:
            if ID not in selection.spellbook:
                selection.spellbook[-1] = ID
            if ID not in selection.prepared:
                selection.prepared[-1] = ID
        apply_choices(caster, selection, view.revision)
    game.active_unit_id = game.selected_unit_id = caster.id
    game.deployment_pending = game.show_deployment_zone = False
    row = next(a for a in game._combat_actions(caster) if a.id == ID)
    assert not row.enabled and row.reason == COMBAT_REASON
    with pytest.raises(ValueError):
        game.apply(CastAction(unit_id=caster.id, ability_id=ID, confirm=True))
    assert caster.spell_slots_6 == 1


def test_gem_slot_and_cancel():
    world = expedition()
    world.currency = 499
    assert rows(world)[PREFIX + "buy"].reason == "Requires 500 gp."
    with pytest.raises(ValueError):
        do(world, PREFIX + "buy")
    world.currency = 510
    start = world.elapsed_rounds
    do(world, PREFIX + "buy")
    assert world.currency == 10 and GEM in mage(world).spell_modifiers
    do(world, PREFIX + "open")
    world = reload_world(world)
    do(world, PREFIX + "cancel")
    assert mage(world).spell_slots_6 == 1 and world.elapsed_rounds == start
    with pytest.raises(ValueError):
        do(world, PREFIX + "cast")
    do(world, PREFIX + "open")
    do(world, PREFIX + "cast")
    assert mage(world).spell_slots_6 == 0 and world.elapsed_rounds == start + 10
    assert GEM not in mage(world).spell_modifiers and one_owner(world)["phase"] == "vessel"


def test_no_slot_rejects():
    world = expedition()
    do(world, PREFIX + "buy")
    set_spell_slots(mage(world), 6, 0)
    assert rows(world)[PREFIX + "open"].reason == "No level 6 spell slot remaining."


# --- In the container -------------------------------------------------------

def test_the_soul_only_projects_and_the_party_still_acts():
    world = expedition()
    enter(world)
    enabled = {k: a for k, a in rows(world).items() if a.enabled}
    assert f"{FORM}possess:{CID}:{GUARD}" in enabled and f"{FORM}body:{CID}" in enabled
    assert not world._w4_caster_eligible(mage(world))
    assert any(k.startswith("travel:") for k in enabled)
    for uid in ("fighter-1", "cleric-1", "rogue-1"):
        world.party_hp[uid] = (0, world.party_hp[uid][1])
    travel = [a for k, a in rows(world).items() if k.startswith("travel:")]
    assert travel and not any(a.enabled for a in travel)


def test_legal_targets_wards_and_resistance():
    world = expedition("loc.m7")
    enter(world)
    offered = [k for k in rows(world) if k.startswith(f"{FORM}possess")]
    assert offered == [f"{FORM}possess:{CID}:{CAPTAIN}"]  # Zombies and Skeletons are not Humanoids.
    caster, host = mage(world), world_jar.hosts(world)[CAPTAIN]
    assert possess_block(caster, host, 0, CAPTAIN) is None
    host.conditions = ["protection_from_evil_and_good"]
    assert "wards" in possess_block(caster, host, 0, CAPTAIN)
    host.conditions = []
    cleric = world._resource_units()["cleric-1"].model_copy(deep=True)
    cleric.area_effects = [AreaEffect(
        id="ring", ability_id="magic_circle", source_id=cleric.id, slot_level=3,
        origin=Vec2(x=host.position.x, y=host.position.y),
        tiles=[Vec2(x=host.position.x, y=host.position.y)])]
    assert "Magic Circle" in possess_block(caster, host, 0, CAPTAIN, units=[cleric])
    host.creature_type = "undead"
    assert possess_block(caster, host, 0, CAPTAIN) == "Only a Humanoid can be possessed."
    host.creature_type, host.controller = "humanoid", "player"
    assert possess_block(caster, host, 0, CAPTAIN)


def test_a_successful_save_blocks_retries_for_24_hours(saves):
    world = expedition()
    enter(world)
    saves.append(True)
    action = f"{FORM}possess:{CID}:{GUARD}"
    tried = world.elapsed_rounds
    do(world, action)
    assert phase(mage(world)) == "vessel" and not rows(world)[action].enabled
    world = reload_world(world)
    world._elapse(tried + 14399 - world.elapsed_rounds)
    assert not rows(world)[action].enabled
    world._elapse(1)
    assert rows(world)[action].enabled


# --- In a host --------------------------------------------------------------

def test_host_statistics_replace_the_body_and_the_rest_is_retained(saves):
    world = expedition()
    caster = enter(world)
    before = caster.model_copy(deep=True)
    host = world_jar.hosts(world)[GUARD]
    caster = take(world, saves)
    for field in ("hp", "hp_max", "strength", "dexterity", "constitution", "speed_feet", "size",
                  "senses", "armor_class", "attack_name", "damage_die", "kind"):
        assert getattr(caster, field) == getattr(host, field), field
    for field in RETAINED:
        assert getattr(caster, field) == getattr(before, field), field
    assert caster.attack_bonus == host.attack_bonus - host.proficiency_bonus + caster.proficiency_bonus
    assert world.party_hp[CID] == (host.hp, host.hp_max) and one_owner(world)["phase"] == "host"
    assert unit_spell_save_dc(caster, ID) == unit_spell_save_dc(before, ID)
    assert world._w4_caster_eligible(caster)
    assert GUARD not in world_jar.hosts(world)


def test_borrowed_bodies_keep_their_gear_and_hit_dice(saves):
    world = expedition()
    enter(world)
    caster = take(world, saves)
    caster.hp -= 1
    with pytest.raises(ValueError, match="normal form"):
        spend_hit_die(caster, Dice(random.Random(1)))
    assert borrowed_body(world, CID) and not borrowed_body(world, "rogue-1")


def test_reload_in_each_phase_and_wounds_follow_the_host(saves):
    world = expedition()
    body = (mage(world).hp, mage(world).hp_max, mage(world).kind)
    enter(world)
    world = reload_world(world)
    caster = take(world, saves)
    caster.hp -= 3
    world.party_hp[CID] = (caster.hp, caster.hp_max)
    wounded = caster.hp
    world = reload_world(world)
    assert mage(world).hp == wounded and one_owner(world)["phase"] == "host"
    do(world, f"{FORM}return:{CID}")
    world = reload_world(world)
    caster = mage(world)
    assert (caster.hp, caster.hp_max, caster.kind) == body and one_owner(world)["phase"] == "vessel"
    assert world_jar.hosts(world)[GUARD].hp == wounded
    do(world, f"{FORM}body:{CID}")
    caster = mage(world)
    assert state(caster) is None and GEM not in caster.spell_modifiers and not caster.dead
    assert "magic_jar_soul" not in caster.conditions and "prone" not in caster.conditions


def test_conditions_stay_with_their_body_and_catch_up(saves):
    world = expedition()
    caster = enter(world)
    caster.status_sources.append({
        "spell": "mage_armor", "source": CID, "side": "player", "conditions": ["mage_armor"],
        "rounds": 50, "concentration": False, "slot": 1})
    caster.conditions.append("mage_armor")
    caster.managed_conditions.append("mage_armor")
    caster = take(world, saves)
    assert "mage_armor" not in caster.conditions
    world._elapse(20)
    do(world, f"{FORM}return:{CID}")
    left = next(e["rounds"] for e in mage(world).status_sources if e["spell"] == "mage_armor")
    assert 25 <= left <= 30 and "mage_armor" in mage(world).conditions
    take(world, saves)
    world._elapse(60)
    do(world, f"{FORM}return:{CID}")
    assert "mage_armor" not in mage(world).conditions


# --- Endings ----------------------------------------------------------------

@pytest.mark.parametrize("saved,jar_here,lives", [(True, True, True), (False, True, False), (True, False, False)])
def test_host_death(saves, saved, jar_here, lives):
    world = expedition()
    enter(world)
    caster = take(world, saves)
    if not jar_here:
        do(world, f"{FORM}leave-jar:{CID}")
        world.location_id = "loc.m3"
        world._elapse(1)
    saves.append(saved)
    simulation = GameSession(rng=random.Random(1))
    simulation.clear_arena()
    simulation.units = world._resource_units()
    simulation._hurt(caster, 99, Dice(random.Random(1)), damage_type="fire")
    world.party_hp[CID] = (caster.hp, caster.hp_max)
    world = reload_world(world)
    caster = mage(world)
    assert caster.dead is not lives and (caster.hp > 0) is lives
    assert phase(caster) == ("vessel" if lives else None)
    assert caster.spell_modifiers[FATES][GUARD]["dead"]
    world.location_id = "loc.m5"
    assert GUARD not in world_jar.hosts(world)
    one_owner(world)


def test_direct_hit_point_loss_also_kills_the_host(saves):
    world = expedition()
    enter(world)
    caster = take(world, saves)
    caster.hp = 0
    world.party_hp[CID] = (0, caster.hp_max)
    saves.append(True)
    world._elapse(1)
    assert phase(mage(world)) == "vessel" and mage(world).hp > 0


@pytest.mark.parametrize("left,lives,host_lives", [
    ("", True, True), ("body", False, True), ("jar", True, False)])
def test_breaking_and_distance(saves, left, lives, host_lives):
    """Everyone within reach goes home. A soul more than 100 feet from its body dies."""
    world = expedition()
    enter(world)
    take(world, saves)
    if left == "jar":
        # The companions break the abandoned container by dispelling the caster's side of it.
        do(world, f"{FORM}leave-jar:{CID}")
        world.location_id = "loc.m3"
        world._elapse(1)
        assert not rows(world)[f"{FORM}return:{CID}"].enabled
        assert f"{FORM}break:{CID}" not in rows(world)
        caster = mage(world)
        caster.status_sources = [e for e in caster.status_sources if e["spell"] != ID]
        world._elapse(1)
    else:
        if left:
            do(world, f"{FORM}leave-{left}:{CID}")
            world.location_id = "loc.m3"
            world._elapse(1)
        label = rows(world)[f"{FORM}break:{CID}"].label
        assert ("dies" in label) is not lives
        do(world, f"{FORM}break:{CID}")
    world = reload_world(world)
    assert mage(world).dead is not lives and state(mage(world)) is None
    assert mage(world).spell_modifiers[FATES][GUARD]["dead"] is not host_lives
    one_owner(world)


def test_a_distant_body_blocks_return_but_not_the_soul():
    world = expedition()
    enter(world)
    do(world, f"{FORM}leave-body:{CID}")
    world.location_id = "loc.m3"
    world._elapse(1)
    assert soul_only(mage(world)) and not rows(world)[f"{FORM}body:{CID}"].enabled
    world.location_id = "loc.m5"
    world._elapse(1)
    do(world, f"{FORM}take-body:{CID}")
    do(world, f"{FORM}body:{CID}")
    assert not mage(world).dead


def test_exploration_dispel_needs_a_check_below_level_six(saves, monkeypatch):
    world = expedition()
    enter(world)
    take(world, saves)
    cleric = world._resource_units()["cleric-1"]
    cleric.granted_abilities = [*cleric.granted_abilities, "dispel_magic"]
    set_spell_slots(cleric, 3, 2)
    set_spell_slots(cleric, 6, 1)
    monkeypatch.setattr(world.rng, "randint", lambda _a, _b: 2)
    do(world, f"{FORM}dispel:{CID}:cleric-1:3")
    assert phase(mage(world)) == "host" and cleric.spell_slots_3 == 1
    do(world, f"{FORM}dispel:{CID}:cleric-1:6")
    assert state(mage(world)) is None and not mage(world).dead
    assert GUARD in world_jar.hosts(world)


# --- Fights -----------------------------------------------------------------

def fight(world, encounter="encounter.vale"):
    """Start the real encounter and give the Mage the turn."""
    if world.mode != "combat":
        world._start_combat(world.ir.encounter(encounter))
    world.apply(ConfirmDeploymentAction())
    game = world.game
    from l4_closeout_support import drain
    drain(world, game.to_state())
    my_turn(game)
    return game


def my_turn(game):
    unit = game.units[CID]
    game.pending_decision = None
    game._decision_queue.clear()
    game._playback_queue.clear()
    game._pending = None
    game.initiative_index = game.initiative_order.index(CID)
    game.active_unit_id = game.selected_unit_id = CID
    game.active_side = "player"
    unit.action_available = unit.bonus_available = True
    combat_jar.on_turn_start(game, unit)
    return unit


def cast(game, ability_id, target=None):
    game.apply(CastAction(unit_id=CID, ability_id=ability_id, target_id=target, confirm=True))
    return game.units[CID]


def arena(darkvision=120):
    """The unlit vault. Possession needs sight, so the Mage normally gets Darkvision."""
    world = expedition("loc.m7")
    mage(world).darkvision_feet = darkvision
    enter(world)
    return world, fight(world)


def test_a_soul_in_a_fight_can_only_project():
    world, game = arena()
    caster = game.units[CID]
    enabled = {a.id for a in game.to_state().combat_actions if a.enabled}
    assert enabled <= {POSSESS, BODY} and BODY in enabled
    assert effective_speed(caster) == 0 and not can_make_opportunity(caster) and not caster.reaction_available
    foe = next(u for u in game.units.values() if u.controller == "ai")
    for action in (AttackAction(unit_id=CID, target_id=foe.id), DodgeAction(unit_id=CID),
                   CastAction(unit_id=CID, ability_id="fire_bolt", target_id=foe.id)):
        with pytest.raises(ValueError, match="soul is in the container"):
            game.apply(action)
    one_owner(world)


def test_possess_fight_and_return_in_combat(saves):
    world, game = arena()
    caster = game.units[CID]
    own_hp, home = caster.hp, (caster.position.x, caster.position.y)
    captain = game.units["hb-1"].model_copy(deep=True)
    targets = legal_targets(caster, get_ability(POSSESS), game.units.values())
    assert [u.id for u in targets] == ["hb-1"]
    saves.append(False)
    caster = cast(game, POSSESS, "hb-1")
    assert caster.hp == captain.hp and (caster.position.x, caster.position.y) == (captain.position.x, captain.position.y)
    assert "hb-1" not in game.units and "hb-1" not in game.initiative_order
    body = game.units[f"{CID}-body"]
    assert (body.position.x, body.position.y) == home and body.hp == own_hp and body.bystander
    assert game.active_unit_id == CID and not caster.action_available and caster.movement_remaining > 0
    assert body not in game._living("player") and caster in game._living("player")
    one_owner(world)
    caster.hp -= 7
    my_turn(game)
    caster = cast(game, RETURN)
    host = game.units["hb-1"]
    assert host.hp == captain.hp - 7 and host.controller == "ai" and "hb-1" in game.initiative_order
    assert host.attack_bonus == captain.attack_bonus and host.charisma == captain.charisma
    assert caster.hp == own_hp and (caster.position.x, caster.position.y) == home
    assert f"{CID}-body" not in game.units
    one_owner(world)
    my_turn(game)
    caster = cast(game, BODY)
    assert state(caster) is None and effective_speed(caster) > 0 and not caster.dead
    one_owner(world)


def test_an_unseen_humanoid_cannot_be_possessed():
    _world, game = arena(darkvision=0)
    assert legal_targets(game.units[CID], get_ability(POSSESS), game.units.values()) == []
    with pytest.raises(ValueError, match="Cannot target"):
        cast(game, POSSESS, "hb-1")


def test_a_resisted_host_is_no_longer_a_target(saves):
    _world, game = arena()
    saves.append(True)
    caster = cast(game, POSSESS, "hb-1")
    assert phase(caster) == "vessel" and not caster.action_available
    my_turn(game)
    assert legal_targets(caster, get_ability(POSSESS), game.units.values()) == []
    row = next(a for a in game.to_state().combat_actions if a.id == POSSESS)
    assert not row.enabled


def test_combat_range_is_measured_from_the_container(saves):
    _world, game = arena()
    saves.append(False)
    caster = cast(game, POSSESS, "hb-1")
    row = state(caster)
    here = (caster.position.x, caster.position.y)
    row["tile"] = [here[0] - 20, here[1]]
    assert combat_jar.jar_near(game, caster)
    row["tile"] = [here[0] - 21, here[1]]
    assert not combat_jar.jar_near(game, caster)
    my_turn(game)
    with pytest.raises(ValueError, match="100 feet"):
        cast(game, RETURN)


@pytest.mark.parametrize("saved", [True, False])
def test_host_death_in_combat(saves, saved):
    world, game = arena()
    saves.append(False)
    caster = cast(game, POSSESS, "hb-1")
    saves.append(saved)
    game._hurt(caster, 200, Dice(random.Random(2)), damage_type="fire")
    corpse = game.units["hb-1"]
    assert corpse.dead and corpse.hp == 0 and f"{CID}-body" not in game.units
    assert caster.dead is not saved and phase(caster) == ("vessel" if saved else None)
    one_owner(world)


def test_the_empty_body_can_die_and_strands_the_soul(saves):
    world, game = arena()
    saves.append(False)
    caster = cast(game, POSSESS, "hb-1")
    game._hurt(game.units[f"{CID}-body"], 200, Dice(random.Random(2)), damage_type="fire")
    assert state(caster)["body_dead"]
    my_turn(game)
    caster = cast(game, RETURN)
    assert soul_only(caster) and caster not in game._living("player")
    hp = caster.hp
    assert game._hurt(caster, 50, Dice(random.Random(2)), damage_type="fire") == 0 and caster.hp == hp
    my_turn(game)
    with pytest.raises(ValueError, match="dead"):
        cast(game, BODY)
    one_owner(world)


def test_the_body_dies_around_the_container():
    world, game = arena()
    caster = game.units[CID]
    game._hurt(caster, 200, Dice(random.Random(2)), damage_type="fire")
    assert phase(caster) == "vessel" and not caster.dead and soul_only(caster)
    assert "downed" not in caster.conditions
    one_owner(world)


def test_combat_dispel_uses_the_check(saves, monkeypatch):
    world, game = arena()
    saves.append(False)
    caster = cast(game, POSSESS, "hb-1")
    cleric = game.units["cleric-1"]
    ability = get_ability("dispel_magic")
    monkeypatch.setattr(combat_jar, "_log", lambda *a, **k: None)
    monkeypatch.setattr("srd.spells_l4_l6.programmed_illusion.dispel_succeeds", lambda *_a: False)
    set_spell_slots(cleric, 3, 2)
    game._resolve_dispel_magic(cleric, ability, caster)
    assert phase(caster) == "host" and any(e["spell"] == ID for e in caster.status_sources)
    monkeypatch.setattr("srd.spells_l4_l6.programmed_illusion.dispel_succeeds", lambda *_a: True)
    game._spell_slot_turn.paid_casts.clear()  # A later turn.
    cleric.action_available = True
    game._resolve_dispel_magic(cleric, ability, game.units[f"{CID}-body"])
    assert state(caster) is None and not caster.dead and not game.units["hb-1"].dead
    one_owner(world)


def test_reload_between_fight_and_exploration_keeps_one_of_everybody(saves):
    world = expedition("loc.m7")
    enter(world)
    take(world, saves, CAPTAIN)
    game = fight(world)
    assert "hb-1" not in game.units  # The possessed captain is not also a foe.
    assert f"{CID}-body" in game.units
    one_owner(world)
    game.units[f"{CID}-body"].hp -= 4
    hurt = game.units[f"{CID}-body"].hp
    for unit in game.units.values():
        if unit.controller == "ai":
            unit.hp, unit.dead = 0, True
    world._finish_combat()
    world = reload_world(world)
    assert phase(mage(world)) == "host" and one_owner(world)["body"]["fields"]["hp"] == hurt
    do(world, f"{FORM}return:{CID}")
    assert mage(world).hp == hurt


def test_a_host_taken_before_the_fight_joins_it_when_freed(saves):
    world = expedition("loc.m7")
    enter(world)
    take(world, saves, CAPTAIN)
    game = fight(world)
    cast(game, RETURN)
    world.to_state()
    assert "hb-1" in game.initiative_order
    one_owner(world)


def test_a_possessed_or_dead_person_cannot_talk(saves):
    world = expedition("loc.m7")
    enter(world)
    assert rows(world)["talk:actor.vale"].enabled
    take(world, saves, CAPTAIN)
    talk = rows(world)["talk:actor.vale"]
    assert not talk.enabled and "controlling Corrin Vale" in talk.reason
    saves.append(True)
    mage(world).hp = 0
    world.party_hp[CID] = (0, 44)
    world._elapse(1)
    assert rows(world)["talk:actor.vale"].reason == "Corrin Vale is dead."


def test_possessing_the_only_guard_empties_its_post(saves):
    world = expedition()
    enter(world)
    world.currency = 100
    assert rows(world)["bribe:encounter.pen_guard"].enabled
    take(world, saves)
    bribe = rows(world)["bribe:encounter.pen_guard"]
    assert not bribe.enabled and "controlling this guard" in bribe.reason
    with pytest.raises(ValueError, match="controlling this guard"):
        world._bribe("encounter.pen_guard")
    assert world.currency == 100
    world._start_combat(world.ir.encounter("encounter.pen_guard"))
    assert world.mode == "explore" and "encounter.pen_guard" in world.cleared_encounters
    one_owner(world)


def test_status_text_names_the_host(saves):
    world, game = arena()
    saves.append(False)
    cast(game, POSSESS, "hb-1")
    view = next(u for u in world.to_state().units if u.id == CID)
    effect = next(e for e in view.effects if e.id == ID)
    assert "Cultist Fanatic" in effect.detail and effect.remaining_rounds is None


# --- One owner per body: QA rework, 22 December 2026 -------------------------

def test_the_empty_body_is_not_a_fifth_hero_and_cannot_be_deployed(saves):
    world = expedition("loc.m7")
    enter(world)
    take(world, saves, CAPTAIN)
    world._start_combat(world.ir.encounter("encounter.vale"))
    game, body_id = world.game, f"{CID}-body"
    assert sorted(m.id for m in world.to_state().party) == sorted(s.id for s in world.party_slots)
    spot = game.units[body_id].position.model_copy()
    assert world.apply(SelectAction(unit_id=body_id)).deployment_targets == []
    free = next(t for t in sorted(game.deployment_zone)
                if not any(t in u.occupied_cells() for u in game.units.values()))
    with pytest.raises(ValueError):
        world.apply(DeployAction(unit_id=body_id, target=Vec2(x=free[0], y=free[1])))
    # A hero can't swap places with it either.
    state_ = world.apply(SelectAction(unit_id="fighter-1"))
    assert (spot.x, spot.y) not in {(t.x, t.y) for t in state_.deployment_targets}
    with pytest.raises(ValueError):
        world.apply(DeployAction(unit_id="fighter-1", target=Vec2(x=spot.x, y=spot.y)))
    assert game.units[body_id].position == spot
    one_owner(world)


def heroes():
    """Four created heroes in a saved party. The Wizard knows Magic Jar."""
    members = [finalize_character(CharacterDraft(name=n, species_id="human", class_id=c, background_id="criminal"))
               for n, c in (("Mira", "wizard"), ("Tam", "fighter"), ("Ansel", "cleric"), ("Pell", "rogue"))]
    party = new_party("Quartet", members)
    world = begin_adventure(party, "hollowbeck")
    world.location_id = "loc.m7"
    wizard = members[0].id
    begin(world._resource_units()[wizard], world.location_id, world.elapsed_rounds)
    return world, party, wizard


SCORES = ("hp", "hp_max", "strength", "dexterity", "constitution", "hp_max_reduction")


def test_a_saved_party_keeps_the_casters_own_body(saves):
    world, party, wizard = heroes()
    own = {f: getattr(party.members[0], f) for f in SCORES}
    saves.append(False)
    do(world, f"{FORM}possess:{wizard}:{CAPTAIN}")
    host_hp = world.party_hp[wizard]
    assert host_hp[1] != own["hp_max"]
    saved = capture(world, party, "save-1")
    assert {f: getattr(saved.members[0], f) for f in SCORES} == own
    with pytest.raises(ValueError, match="End Magic Jar"):
        portable_party(saved.model_copy(update={"money_cp": 0, "inventory": {}, "wand_charges": 0, "wand_bearer_id": None}))
    # The next adventure keeps the host's Hit Points on the host, and has its own Vale.
    following = begin_adventure(saved, "hollowbeck")
    assert following.party_hp[wizard] == host_hp
    unit = following._resource_units()[wizard]
    assert phase(unit) == "host" and (unit.hp, unit.hp_max) == host_hp
    following.location_id = "loc.m7"
    assert CAPTAIN in world_jar.hosts(following) and rows(following)["talk:actor.vale"].enabled
    do(following, f"{FORM}return:{wizard}")
    assert following.party_hp[wizard] == (own["hp"], own["hp_max"])
    assert CAPTAIN in world_jar.hosts(following)


def test_combat_leaves_the_casters_record_alone(saves):
    world, party, wizard = heroes()
    own = (party.members[0].hp, party.members[0].hp_max)
    saves.append(False)
    do(world, f"{FORM}possess:{wizard}:{CAPTAIN}")
    world._start_combat(world.ir.encounter("encounter.vale"))
    for unit in world.game.units.values():
        if unit.controller == "ai":
            unit.hp, unit.dead = 0, True
    world._finish_combat()
    record = next(s.record for s in world.party_slots if s.id == wizard)
    assert (record.hp, record.hp_max) == own


def test_things_set_down_stay_behind_in_the_next_adventure():
    world, party, wizard = heroes()
    do(world, f"{FORM}leave-body:{wizard}")
    following = begin_adventure(capture(world, party, "save-1"), "hollowbeck")
    following.location_id = "loc.m7"
    following._elapse(1)
    assert soul_only(following._resource_units()[wizard])


def test_dispel_reaches_the_host_when_the_container_is_elsewhere(saves, monkeypatch):
    world = expedition()
    enter(world)
    take(world, saves)
    cleric = world._resource_units()["cleric-1"]
    cleric.granted_abilities = [*cleric.granted_abilities, "dispel_magic"]
    set_spell_slots(cleric, 3, 1)
    do(world, f"{FORM}leave-jar:{CID}")
    world.location_id = "loc.m3"
    world._elapse(1)
    action = f"{FORM}dispel:{CID}:cleric-1:3"
    assert "dies" in rows(world)[action].label  # The host's soul is too far from its body.
    monkeypatch.setattr(world_jar, "dispel_succeeds", lambda *_a: True)
    do(world, action)
    assert state(mage(world)) is None and not mage(world).dead
    assert mage(world).spell_modifiers[FATES][GUARD]["dead"]
    one_owner(world)


@pytest.mark.parametrize("left", ["", "jar"])
def test_a_host_taken_before_the_fight_is_bound_by_100_feet(saves, left):
    world = expedition("loc.m7")
    enter(world)
    take(world, saves, CAPTAIN)
    if left:
        do(world, f"{FORM}leave-{left}:{CID}")
    game = fight(world)
    caster, body = game.units[CID], game.units[f"{CID}-body"]
    anchor = [body.position.x, body.position.y]
    assert state(caster)["tile"] == anchor and combat_jar.jar_near(game, caster)
    caster.position = caster.position.model_copy(update={"x": anchor[0] + 21, "y": anchor[1]})
    assert not combat_jar.jar_near(game, caster) and not combat_jar.body_near(game, caster)
    with pytest.raises(ValueError, match="100 feet"):
        cast(game, RETURN)


def test_the_party_takes_the_container_when_the_soul_returns_to_it(saves):
    """A container set down before a fight must not stay behind with the soul inside it."""
    world = expedition("loc.m7")
    enter(world)
    take(world, saves, CAPTAIN)
    do(world, f"{FORM}leave-jar:{CID}")
    game = fight(world)
    assert state(cast(game, RETURN))["jar_at"] is None


def orc(world):
    caster = mage(world)
    caster.species_id = "orc"
    caster.feature_uses["relentless_endurance"] = 1
    return caster


@pytest.mark.parametrize("saved", [True, False])
def test_relentless_endurance_keeps_the_host_up_once(saves, saved):
    world, game = arena()
    caster = orc(world)
    saves.append(False)
    cast(game, POSSESS, "hb-1")
    game._hurt(caster, caster.hp + 5, Dice(random.Random(2)), damage_type="fire")
    assert phase(caster) == "host" and caster.hp == 1 and not caster.dead
    assert caster.feature_uses["relentless_endurance"] == 0
    saves.append(saved)
    game._hurt(caster, 5, Dice(random.Random(2)), damage_type="fire")
    assert game.units["hb-1"].dead and caster.dead is not saved and (caster.hp > 0) is saved
    one_owner(world)


def test_a_dead_caster_is_never_left_at_one_hit_point(saves):
    """Damage that kills the host outright skips the trait, and the trait can't raise the dead."""
    world, game = arena()
    caster = orc(world)
    saves.append(False)
    cast(game, POSSESS, "hb-1")
    saves.append(False)
    game._hurt(caster, 500, Dice(random.Random(2)), damage_type="fire")
    assert caster.dead and caster.hp == 0 and state(caster) is None
    assert caster.feature_uses["relentless_endurance"] == 1


@pytest.mark.parametrize("why", ["dead", "distant"])
def test_nothing_heals_a_soul_without_a_body_in_combat(why):
    world, game = arena()
    caster, cleric = game.units[CID], game.units["cleric-1"]
    if why == "dead":
        game._hurt(caster, 200, Dice(random.Random(2)), damage_type="fire")
    else:
        caster.hp = 2
        state(caster)["body_at"] = "loc.m3"
    hp = caster.hp
    assert soul_only(caster) and hp < caster.hp_max
    cleric.position = caster.position.model_copy(update={"x": caster.position.x + 1})
    for ability_id in ("cure_wounds", "healing_word", "heal", "aid", "mass_healing_word"):
        assert caster not in legal_targets(cleric, get_ability(ability_id), game.units.values()), ability_id
    from srd.c1_support import preserve_recipients
    assert caster not in preserve_recipients(cleric, list(game.units.values()))
    set_spell_slots(cleric, 5, 1)
    with pytest.raises(ValueError, match="No injured allies"):
        game._resolve_mass_cure_wounds(cleric, get_ability("mass_cure_wounds"), Vec2(x=caster.position.x, y=caster.position.y))
    assert caster.hp == hp


@pytest.mark.parametrize("why", ["dead", "distant"])
def test_nothing_heals_a_soul_without_a_body_while_exploring(why):
    world = expedition()
    caster = enter(world)
    caster.hp = 2
    world.party_hp[CID] = (2, caster.hp_max)
    if why == "dead":
        world.party_hp[CID] = (0, caster.hp_max)
        world._elapse(1)
    else:
        do(world, f"{FORM}leave-body:{CID}")
    world.location_id = "loc.tavern"
    world._elapse(1)
    caster, cleric = mage(world), world._resource_units()["cleric-1"]
    hp = caster.hp
    assert soul_only(caster) and hp < caster.hp_max
    cleric.granted_abilities = [*cleric.granted_abilities, "heal", "mass_cure_wounds"]
    set_spell_slots(cleric, 6, 1)
    set_spell_slots(cleric, 5, 1)
    assert not [k for k, a in rows(world).items() if a.enabled and k.endswith(f"cleric-1:{CID}")]
    assert "spell-w5:mass_cure_wounds:cleric-1" not in rows(world)
    set_spell_slots(caster, 6, 0)
    world.currency = 5
    world._long_rest()
    caster = mage(world)
    assert (caster.hp, world.party_hp[CID][0]) == (hp, hp) and soul_only(caster)


def test_a_present_body_still_heals():
    world = expedition()
    caster = enter(world)
    world.party_hp[CID] = (2, caster.hp_max)
    world.location_id = "loc.tavern"
    world._elapse(1)
    world.currency = 5
    world._long_rest()
    assert mage(world).hp == mage(world).hp_max and phase(mage(world)) == "vessel"


# --- Effects follow the body they are on -------------------------------------

def test_the_casters_concentration_follows_the_host(saves):
    world, game = arena()
    saves.append(False)
    caster = cast(game, POSSESS, "hb-1")
    my_turn(game)
    game._begin_concentration(caster, get_ability("blur"), [caster])
    my_turn(game)
    caster = cast(game, RETURN)
    host = game.units["hb-1"]
    assert "blur" in host.conditions and "blur" not in caster.conditions
    assert caster.concentrating_ability == "blur" and caster.concentration_target_ids == ["hb-1"]
    saves.append(False)
    my_turn(game)
    caster = cast(game, POSSESS, "hb-1")
    assert "blur" in caster.conditions and caster.concentration_target_ids == [CID]
    my_turn(game)
    caster = cast(game, RETURN)
    game._end_concentration(CID)
    assert "blur" not in game.units["hb-1"].conditions


def test_a_companions_blessing_stays_with_the_body_it_was_cast_on(saves):
    world, game = arena()
    cleric, caster = game.units["cleric-1"], game.units[CID]
    game._begin_concentration(cleric, get_ability("bless"), [caster, game.units["fighter-1"]])
    saves.append(False)
    caster = cast(game, POSSESS, "hb-1")
    assert "blessed" not in caster.conditions and "blessed" in game.units[f"{CID}-body"].conditions
    game._end_concentration(cleric.id)
    assert "blessed" not in game.units[f"{CID}-body"].conditions
    game._begin_concentration(cleric, get_ability("bless"), [caster])  # Now on the host's body.
    my_turn(game)
    caster = cast(game, RETURN)
    assert "blessed" not in caster.conditions and "blessed" in game.units["hb-1"].conditions
    game._end_concentration(cleric.id)
    assert "blessed" not in game.units["hb-1"].conditions


def test_a_blessing_that_ended_does_not_come_home(saves):
    world = expedition()
    caster = enter(world)
    cleric = world._resource_units()["cleric-1"]
    cleric.concentrating_ability, cleric.concentration_rounds_left = "bless", 10
    cleric.concentration_target_ids = [CID]
    caster.conditions.append("blessed")
    take(world, saves)
    world._elapse(20)
    do(world, f"{FORM}return:{CID}")
    assert "blessed" not in mage(world).conditions


@pytest.mark.parametrize("wait,bonus", [(10, 5), (6000, 0)])
def test_aid_stays_with_its_body_and_runs_out(saves, wait, bonus):
    from srd.c5_aid import plan_aid_cast, read_aid
    world = expedition()
    caster = enter(world)
    plain = caster.hp_max
    bare = GameSession(rng=random.Random(1))
    bare.clear_arena()
    bare._aid_apply_plan(caster, plan_aid_cast(caster, caster_id="cleric-1", effective_rank=2, duration_rounds=4800),
                         now_round=world.elapsed_rounds)
    world.party_hp[CID] = (caster.hp, caster.hp_max)
    host_max = world_jar.hosts(world)[GUARD].hp_max
    caster = take(world, saves)
    assert caster.hp_max == host_max and read_aid(caster).active_bonus == 0
    world._elapse(wait)
    assert mage(world).hp_max == host_max
    do(world, f"{FORM}return:{CID}")
    world = reload_world(world)
    assert mage(world).hp_max == plain + bonus and read_aid(mage(world)).active_bonus == bonus
    world._elapse(1)


@pytest.mark.parametrize("killed", [False, True])
def test_a_host_freed_in_another_fight_replaces_nobody(saves, killed):
    """Both encounters call their first creature hb-1."""
    world = expedition()
    mage(world).darkvision_feet = 120
    enter(world)
    take(world, saves)
    world.location_id = "loc.m7"
    world._elapse(1)
    game = fight(world)
    vale, foes = game.units["hb-1"], len(game._living("ai"))
    cast(game, RETURN)
    guard = game.units["hb-1-freed"]
    assert game.units["hb-1"] is vale and guard.name != vale.name and len(game._living("ai")) == foes + 1
    saves.append(False)
    my_turn(game)
    caster = cast(game, POSSESS, guard.id)
    assert state(caster)["host"]["key"] == GUARD and guard.id not in game.units
    my_turn(game)
    cast(game, RETURN)
    guard = game.units["hb-1-freed"]
    guard.hp, guard.dead = (0, True) if killed else (3, False)
    for unit in game._living("ai"):
        if unit is not guard:
            unit.hp, unit.dead = 0, True
    world._finish_combat()
    world.location_id = "loc.m5"
    world = reload_world(world)
    assert (GUARD in world_jar.hosts(world)) is not killed
    assert killed or world_jar.hosts(world)[GUARD].hp == 3


@pytest.mark.parametrize("where", ["vessel", "already dead", "host"])
def test_a_body_that_drops_when_aid_ends_dies_like_any_other(saves, where):
    from srd.c5_aid import plan_aid_cast
    world = expedition()
    caster = enter(world)
    if where == "host":
        caster = take(world, saves)
        saves.append(True)
    bare = GameSession(rng=random.Random(1))
    bare.clear_arena()
    bare._aid_apply_plan(caster, plan_aid_cast(caster, caster_id="cleric-1", effective_rank=2, duration_rounds=5),
                         now_round=world.elapsed_rounds)
    world.party_hp[CID] = (0 if where == "already dead" else 2, caster.hp_max)
    world._elapse(1)
    world._elapse(60)
    caster = mage(world)
    row = one_owner(world)
    assert row["phase"] == "vessel" and not caster.dead and caster.hp > 0 and "downed" not in caster.conditions
    assert row["body_dead"] is (where != "host")
    assert (GUARD in world_jar.hosts(world)) is (where != "host")


def test_concentration_on_a_freed_host_ends_outside_a_fight(saves):
    world = expedition()
    enter(world)
    caster = take(world, saves)
    caster.concentrating_ability, caster.concentration_rounds_left = "blur", 10
    caster.concentration_target_ids = [CID]
    caster.conditions.append("blur")
    do(world, f"{FORM}return:{CID}")
    assert mage(world).concentrating_ability == "" and "blur" not in mage(world).conditions
