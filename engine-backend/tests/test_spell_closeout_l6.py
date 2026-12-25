"""Level 6 spell coverage closeout (TKT-116).

Character Creation, class spell lists, and Spell Descriptions,
rules/SRD_CC_v5.2.pdf pp. 113-175. Every row is chosen in a real level-up,
cast from that selection, and reloaded.
"""
from __future__ import annotations

import re

import pytest

from adventure.catalog import load_adventure
from adventure.resources import recover
from adventure.world import WorldSession
from combat import attack_roll_preview
from combat_preview import ability_target_preview
from game import _scenery_prop
from l4_closeout_support import (
    FULL_CASTERS, FixedRandom, advancement, cast, drain, enter_fight, foes, learned_world, level_choices,
    recommended_world, restore, save, select_spell,
)
from models import ArmAction, CastAction, LevelUpAction
from srd import spell_access
from srd.abilities import ABILITIES
from srd.spell_matrix import load_facts, load_rows
from srd.status import damage_after_traits, sync_status

# Read from the class list printed in each spell's heading, rules/SRD_CC_v5.2.pdf.
CLASS_LISTS = {
    "blade_barrier": "cleric",
    "chain_lightning": "sorcerer wizard",
    "circle_of_death": "sorcerer warlock wizard",
    "conjure_fey": "druid",
    "contingency": "wizard",
    "create_undead": "cleric warlock wizard",
    "disintegrate": "sorcerer wizard",
    "eyebite": "bard sorcerer warlock wizard",
    "find_the_path": "bard cleric druid",
    "flesh_to_stone": "druid sorcerer wizard",
    "forbiddance": "cleric",
    "freezing_sphere": "sorcerer wizard",
    "globe_of_invulnerability": "sorcerer wizard",
    "guards_and_wards": "bard wizard",
    "harm": "cleric",
    "heal": "cleric druid",
    "heroes_feast": "bard cleric druid",
    "instant_summons": "wizard",
    "irresistible_dance": "bard wizard",
    "magic_jar": "wizard",
    "mass_suggestion": "bard sorcerer wizard",
    "move_earth": "druid sorcerer wizard",
    "planar_ally": "cleric",
    "programmed_illusion": "bard wizard",
    "sunbeam": "cleric druid sorcerer wizard",
    "transport_via_plants": "druid",
    "true_seeing": "bard cleric sorcerer warlock wizard",
    "wall_of_ice": "wizard",
    "wall_of_thorns": "druid",
    "wind_walk": "druid",
    "word_of_recall": "cleric",
}
CLASS_LISTS = {spell: frozenset(classes.split()) for spell, classes in CLASS_LISTS.items()}
ROWS = load_rows()
SLOT_CASTERS = tuple(kit for kit in FULL_CASTERS if kit != "warlock")
ARCANUM = sorted(spell for spell, classes in CLASS_LISTS.items() if "warlock" in classes)
COMBAT = sorted(s for s in CLASS_LISTS if ROWS[s]["contexts"]["combat"]["status"] == "supported")
ACCESS = [(kit, spell) for spell, classes in sorted(CLASS_LISTS.items()) for kit in SLOT_CASTERS if kit in classes]


def first_class(spell):
    return next(kit for kit in SLOT_CASTERS if kit in CLASS_LISTS[spell])


def beside(world, unit_id):
    """Free cells next to a unit."""
    spot = world.game.units[unit_id].position
    taken = {cell for u in world.game.units.values() for cell in u.occupied_cells()}
    return [(x, y) for x in range(spot.x - 1, spot.x + 2) for y in range(spot.y - 1, spot.y + 2)
            if (x, y) not in taken and world.game.grid.in_bounds(x, y)
            and world.game.grid.is_walkable(x, y, taken | world.game.void_tiles)]


def clearing(world, unit_id):
    """The nearest free 2x2 corner to a unit: room for a Large tree."""
    grid, spot = world.game.grid, world.game.units[unit_id].position
    taken = {cell for u in world.game.units.values() for cell in u.occupied_cells()} | world.game.void_tiles
    corners = [(x, y) for x in range(grid.width - 1) for y in range(grid.height - 1)
               if all(grid.in_bounds(a, b) and grid.is_walkable(a, b, taken) for a in (x, x + 1) for b in (y, y + 1))]
    return min(corners, key=lambda c: max(abs(c[0] - spot.x), abs(c[1] - spot.y)))


def arcanum_world(spell):
    """A Warlock who picked `spell` as Mystic Arcanum in the real level 11 level-up."""
    world, caster_id, ally_id = recommended_world("warlock", 10)
    world.party_level = 11
    view = advancement(world, caster_id)
    choices = level_choices(view) | {"mystic_arcanum_6": [spell]}
    world.apply(LevelUpAction(unit_id=caster_id, target_level=11, revision=view.revision,
                              selection=view.spells.recommended, choices=choices))
    return world, caster_id, ally_id


def stage(world, caster_id, ally_id, spell):
    """Start the mill fight and make the scene legal for the spell's target rule."""
    enter_fight(world, caster_id)
    if spell == "transport_via_plants":
        for name, near in (("oak", caster_id), ("birch", foes(world)[0].id)):
            tree = _scenery_prop(f"{name}-tree", f"{name.title()} tree", f"{name}_tree", clearing(world, near))
            tree.footprint_w = tree.footprint_h = 2
            world.game.units[tree.id] = tree
    if spell == "move_earth":
        world.game.move_earth_surface = "dirt"
    if spell == "heal":
        world.game.units[caster_id].hp = world.game.units[ally_id].hp = 1
    if spell == "programmed_illusion":
        world.game.units[caster_id].spell_modifiers["jade_dust"] = {"gp": 25}
    world.game._refresh_visibility()
    return world, caster_id, ally_id


def ready(spell):
    return stage(*learned_world(first_class(spell), spell, 11, 11), spell)


def test_level_six_ids_and_classes_match_the_printed_lists():
    facts = {s: frozenset(f["classes"]) for s, f in load_facts()["spells"].items() if f["level"] == 6}
    assert facts == CLASS_LISTS and len(CLASS_LISTS) == 31


# --- access -----------------------------------------------------------------

@pytest.mark.parametrize("kit,spell", ACCESS)
def test_every_listed_slot_caster_can_select_it(kit, spell):
    world, caster_id, _ = learned_world(kit, spell, 11, 11)
    unit = world._resource_units()[caster_id]
    chosen = unit.spell_selection
    assert spell in chosen.prepared and spell in unit.granted_abilities
    assert unit.spell_slots_6 == unit.spell_slots_6_max == 1
    if kit == "wizard":
        assert spell in chosen.spellbook + chosen.savant


@pytest.mark.parametrize("kit", SLOT_CASTERS)
def test_level_up_offers_only_the_class_list_and_rejects_other_spells(kit):
    world, caster_id, _ = recommended_world(kit, 10)
    world.party_level = 11
    view = advancement(world, caster_id)
    # Bard, Magical Secrets: prepared spells may come from four lists.
    lists = {"bard", "cleric", "druid", "wizard"} if kit == "bard" else {kit}
    listed = {s for s, classes in CLASS_LISTS.items() if lists & classes}
    assert {o.id for o in view.spells.options} & set(CLASS_LISTS) == listed

    outsiders = sorted(set(CLASS_LISTS) - listed)
    assert outsiders or kit == "bard"
    for outsider in outsiders[:1]:
        before = save(world)[0]
        old = world._resource_units()[caster_id].spell_selection
        with pytest.raises(ValueError):
            world.apply(LevelUpAction(
                unit_id=caster_id, target_level=11, revision=view.revision,
                selection=select_spell(view, old, kit, outsider), choices=level_choices(view)))
        assert save(world)[0] == before


@pytest.mark.parametrize("kit", FULL_CASTERS)
def test_no_one_reaches_level_six_spells_before_class_level_eleven(kit):
    assert not set(spell_access.eligible(kit, 10)) & set(CLASS_LISTS)
    assert not set(spell_access.always_prepared(kit, 12)) & set(CLASS_LISTS)


@pytest.mark.parametrize("kit", ["paladin", "ranger", "warlock"])
def test_half_casters_and_pact_slots_never_reach_level_six(kit):
    """Paladin and Ranger stop at level 5 slots; Pact Magic stops at level 5."""
    for level in range(1, 13):
        assert not set(spell_access.eligible(kit, level)) & set(CLASS_LISTS)


def test_mystic_arcanum_offers_exactly_the_warlock_level_six_spells():
    world, caster_id, _ = recommended_world("warlock", 10)
    world.party_level = 11
    view = advancement(world, caster_id)
    choice = next(c for c in view.choices if c.id == "mystic_arcanum_6")
    assert sorted(choice.options) == ARCANUM and not choice.optional
    before = save(world)[0]
    with pytest.raises(ValueError):
        world.apply(LevelUpAction(
            unit_id=caster_id, target_level=11, revision=view.revision, selection=view.spells.recommended,
            choices=level_choices(view) | {"mystic_arcanum_6": ["chain_lightning"]}))
    assert save(world)[0] == before


# --- combat -----------------------------------------------------------------

@pytest.mark.parametrize("spell", COMBAT)
def test_combat_cast_costs_one_slot_and_survives_the_fight_and_reload(spell):
    world, caster_id, _ = ready(spell)
    selection = world.game.units[caster_id].spell_selection.model_copy(deep=True)
    row = next(a for a in world.to_state().combat_actions if a.id == spell)
    assert row.enabled and row.icon, row.reason
    logged = len(world.game.combat_log)
    cast(world, caster_id, spell, 6)
    text = [entry.text for entry in world.game.combat_log[logged:]]
    assert text and not [t for t in text if re.search(r"\b(loc|actor|encounter)\.|_", t)], text
    caster = world.game.units[caster_id]
    assert caster.spell_slots_6 == 0 and not caster.action_available
    assert world.to_state().armed_action_id is None  # No targeting strip left over from the cast.
    if ABILITIES[spell].concentration:
        assert caster.concentrating_ability == spell

    if world.mode == "combat":
        world._finish_combat()
    for current in (world, restore(*save(world))):
        unit = current._resource_units()[caster_id]
        assert (unit.spell_slots_6, unit.spell_selection) == (0, selection)
        assert spell in unit.granted_abilities


@pytest.mark.parametrize("spell", COMBAT)
def test_combat_cast_without_a_slot_is_refused_before_anything_is_spent(spell):
    world, caster_id, _ = ready(spell)
    world.game.units[caster_id].spell_slots_6 = 0
    row = next(a for a in world.to_state().combat_actions if a.id == spell)
    assert not row.enabled and row.reason
    with pytest.raises(ValueError):
        world.apply(CastAction(unit_id=caster_id, ability_id=spell, target_id=caster_id, slot_level=6, confirm=True))
    caster = world.game.units[caster_id]
    assert caster.action_available and not caster.concentrating_ability


@pytest.mark.parametrize("spell", sorted(set(CLASS_LISTS) - set(COMBAT)))
def test_long_casts_are_unavailable_in_combat_with_a_reason(spell):
    world, caster_id, _ = ready(spell)
    row = next((a for a in world.to_state().combat_actions if a.id == spell), None)
    assert row is None or (not row.enabled and row.reason)
    for target in (caster_id, foes(world)[0].id):
        with pytest.raises(ValueError):
            world.apply(CastAction(unit_id=caster_id, ability_id=spell, target_id=target, slot_level=6, confirm=True))
    assert world.game.units[caster_id].spell_slots_6 == 1


def unit_ready(world, caster_id, state):
    return world.game.units[caster_id].action_available and state.pending_decision is None


@pytest.mark.parametrize("spell", sorted(set(ARCANUM) & set(COMBAT)))
def test_mystic_arcanum_casts_once_per_long_rest_without_a_pact_slot(spell):
    world, caster_id, ally_id = arcanum_world(spell)
    stage(world, caster_id, ally_id, spell)
    unit = world.game.units[caster_id]
    slots = unit.spell_slots_5
    state = world.apply(ArmAction(unit_id=caster_id, action_id=spell))
    aim = ({"target": state.area_aim_tiles[0]} if state.area_aim_tiles
           else {"target_id": state.attackable_unit_ids[0].unit_id})
    for confirm in (False, True):
        if unit_ready(world, caster_id, state):
            state = world.apply(CastAction(unit_id=caster_id, ability_id=spell, confirm=confirm, **aim))
    drain(world, state)
    unit = world.game.units[caster_id]
    assert (unit.feature_uses["mystic_arcanum_6"], unit.spell_slots_5) == (0, slots)
    world._finish_combat()
    world = restore(*save(world))
    unit = world._resource_units()[caster_id]
    assert unit.feature_uses["mystic_arcanum_6"] == 0 and unit.level_choices["mystic_arcanum_6"] == spell
    recover(unit, unit.model_copy(deep=True))
    assert unit.feature_uses["mystic_arcanum_6"] == 1


# --- exploration ------------------------------------------------------------

# Steps after `spell-w5:<spell>:<caster>`; the last one spends the slot. `log` is what the player reads.
EXPLORATION = {
    "contingency": ([":acquire_statuette", ":open", ":pick_spell:false_life", ":cast:false_life:on_damaged"], "Contingency"),
    "create_undead": ([":animate:3"], "raising 3 Ghoul(s)"),
    "find_the_path": ([":open", ":dest:loc.mill_floor"], "Find the Path to Mill Floor"),
    "forbiddance": ([":open", ":paid"], "Forbiddance at Mill Floor"),
    "guards_and_wards": ([":acquire_focus", ":open", ":effect:gust_of_wind", ":cast"], "extra effect: Gust of Wind"),
    "heal": ([":{ally}"], "restoring 70 Hit Points"),
    "heroes_feast": ([""], "Heroes' Feast"),
    "instant_summons": ([":acquire_sapphire", ":open", ":bind:item.ration"], "inscribing 'Ration'"),
    "magic_jar": ([":buy", ":open", ":cast"], "soul enters the gem"),
    "mass_suggestion": ([":open", ":cast:assist_villagers"], "Assist Villagers"),
    "move_earth": ([":cast:west:raise"], "shapes the west plot"),
    "planar_ally": ([":call:loc.loft"], "The Keeper sends a Celestial"),
    "programmed_illusion": ([":buy", ":cast:bell:clap"], "remains hidden until its cue"),
    "transport_via_plants": ([":loc.street"], "link to Hollowbeck Street"),
    "true_seeing": ([":{ally}"], "True Seeing"),
    "wind_walk": ([":open", ":cast"], "wisps of cloud"),
    "word_of_recall": ([":designate"], "Mill Floor as a sanctuary"),
}


HOLLOWBECK = {"move_earth", "transport_via_plants"}  # These need open earth and large plants.


def explorer(spell):
    """Learn `spell` and give the party what its target rule and materials ask for."""
    world, caster_id, ally_id = learned_world(first_class(spell), spell, 11, 11)
    if spell in HOLLOWBECK:
        _, caster, ally = save(world)
        world = WorldSession(ir=load_adventure("hollowbeck"), party=[caster, ally])
        if spell == "move_earth":
            world.location_id = "loc.desecrated_row"
            world.cleared_encounters.add("encounter.row_skeletons")
        else:
            world.do("travel:loc.street")
            world.do("travel:loc.grounds")
    world.rng = FixedRandom(1)
    world.currency = 20_000
    if spell == "heal":
        ally = world._resource_units()[ally_id]
        ally.hp, ally.hp_max = 1, 200
        world._w5_sync_hp(ally)
    return world, caster_id, ally_id


def reload(world, spell):
    blob, caster, ally = save(world)
    if spell not in HOLLOWBECK:
        return restore(blob, caster, ally)
    snapshot = type(world.snapshot()).model_validate_json(blob)
    return WorldSession(ir=world.ir, party=[caster, ally], snapshot=snapshot)


def walk(world, spell, caster_id, ally_id=""):
    for step in EXPLORATION[spell][0]:
        world.do(f"spell-w5:{spell}:{caster_id}" + step.format(ally=ally_id))


def menu(world, spell):
    return {row.id.split(":", 3)[-1]: row for row in world.to_state().world.actions if f":{spell}:" in row.id}


def test_every_exploration_context_is_walked():
    assert set(EXPLORATION) == {s for s in CLASS_LISTS
                                if ROWS[s]["contexts"]["exploration"]["status"] == "supported"}


@pytest.mark.parametrize("spell", sorted(EXPLORATION))
def test_exploration_cast_costs_one_slot_reads_cleanly_and_reloads(spell):
    world, caster_id, ally_id = explorer(spell)
    selection = world._resource_units()[caster_id].spell_selection.model_copy(deep=True)
    logged, shown = len(world.log), []
    for step in EXPLORATION[spell][0]:
        shown += [row.label for row in menu(world, spell).values()]
        world.do(f"spell-w5:{spell}:{caster_id}" + step.format(ally=ally_id))
    text = world.log[logged:]
    assert any(EXPLORATION[spell][1] in line for line in text), text
    # Internal ids belong in action ids, never in the story log or a button label.
    shown += [*text, *(row.label for row in menu(world, spell).values())]
    assert not [line for line in shown if re.search(r"\b(loc|actor|item|encounter)\.\w|_", line, re.I)]

    for current in (world, reload(world, spell)):
        unit = current._resource_units()[caster_id]
        assert (unit.spell_slots_6, unit.spell_selection) == (0, selection)
        assert spell in unit.granted_abilities


@pytest.mark.parametrize("spell", sorted(EXPLORATION))
def test_exploration_cast_without_a_slot_is_refused(spell):
    world, caster_id, ally_id = explorer(spell)
    world._resource_units()[caster_id].spell_slots_6 = 0
    logged = len(world.log)
    with pytest.raises(ValueError):
        walk(world, spell, caster_id, ally_id)
    assert not any(EXPLORATION[spell][1] in line for line in world.log[logged:] if "acquires" not in line)


@pytest.mark.parametrize("spell", sorted(set(ARCANUM) & set(EXPLORATION)))
def test_mystic_arcanum_works_while_exploring(spell):
    world, caster_id, ally_id = arcanum_world(spell)
    world.currency = 20_000
    slots = world._resource_units()[caster_id].spell_slots_5
    walk(world, spell, caster_id, ally_id)
    unit = restore(*save(world))._resource_units()[caster_id]
    assert (unit.feature_uses["mystic_arcanum_6"], unit.spell_slots_5) == (0, slots)
    money = world.currency
    with pytest.raises(ValueError):
        walk(world, spell, caster_id, ally_id)
    assert world.currency == money


# --- Heroes' Feast (p. 140) ---------------------------------------------------

def test_heroes_feast_takes_70_minutes_and_ages_running_effects():
    world, caster_id, _ = explorer("heroes_feast")
    world._resource_units()[caster_id].timed_conditions["poisoned"] = 650
    before, money = world.elapsed_rounds, world.currency
    walk(world, "heroes_feast", caster_id)
    assert world.elapsed_rounds - before == 700 and money - world.currency == 10_000
    assert not world._resource_units()[caster_id].timed_conditions


def test_heroes_feast_benefits_end_after_a_day_and_leave_own_traits():
    world, caster_id, ally_id = explorer("heroes_feast")
    world._resource_units()[ally_id].damage_resistances.append("poison")  # A Dwarf's own trait.
    maximum = {uid: u.hp_max for uid, u in world._resource_units().items()}
    walk(world, "heroes_feast", caster_id)
    for current in (world, restore(*save(world))):
        for uid in (caster_id, ally_id):
            unit = current._resource_units()[uid]
            assert unit.hp_max == maximum[uid] + 10
            assert {"frightened", "poisoned"} <= set(unit.condition_immunities)
            assert damage_after_traits(unit, 20, "poison") == 10
    world._elapse(14_400)
    units = world._resource_units()
    assert {uid: units[uid].hp_max for uid in maximum} == maximum
    assert not units[caster_id].condition_immunities and "poison" not in units[caster_id].damage_resistances
    assert "poison" in units[ally_id].damage_resistances


def test_a_second_feast_replaces_the_first():
    world, caster_id, ally_id = explorer("heroes_feast")
    maximum = world._resource_units()[ally_id].hp_max
    for _ in range(2):
        world._resource_units()[caster_id].spell_slots_6 = 1
        walk(world, "heroes_feast", caster_id)
    ally = world._resource_units()[ally_id]
    assert ally.hp_max == maximum + 10
    assert sum(e["spell"] == "heroes_feast" for e in ally.status_sources) == 1


# --- True Seeing (p. 171) -------------------------------------------------------

def test_true_seeing_cast_in_a_fight_pierces_invisibility_and_ends_after_an_hour():
    world, caster_id, ally_id = ready("true_seeing")
    ally, foe = world.game.units[ally_id], foes(world)[0]
    foe.conditions.append("invisible")
    assert attack_roll_preview(ally, foe, world.game.units.values()).disadvantage
    cast(world, caster_id, "true_seeing", 6, targets=[ally_id])
    ally = world.game.units[ally_id]
    assert not attack_roll_preview(ally, world.game.units[foe.id], world.game.units.values()).disadvantage
    world._finish_combat()
    assert "truesight" in world._resource_units()[ally_id].senses
    world._elapse(600)
    assert not [s for s in world._resource_units()[ally_id].senses if s.startswith("truesight")]


# --- Freezing Sphere (p. 134) -----------------------------------------------------

def arm_sphere(world, caster_id, ability="freezing_sphere"):
    aim = world.apply(ArmAction(unit_id=caster_id, action_id=ability)).area_aim_tiles[0]
    return world.apply(CastAction(unit_id=caster_id, ability_id=ability, target=aim, confirm=True))


def held_globe():
    world, caster_id, ally_id = ready("freezing_sphere")
    drain(world, arm_sphere(world, caster_id), ("hold",))
    caster = world.game.units[caster_id]
    assert caster.spell_slots_6 == 0 and not caster.action_available
    assert all(foe.hp == 200 for foe in foes(world))
    return world, caster_id, ally_id


def test_a_held_globe_can_be_thrown_on_a_later_turn():
    world, caster_id, _ = held_globe()
    caster = world.game.units[caster_id]
    caster.action_available = True
    row = next(a for a in world.to_state().combat_actions if a.id == "freezing_sphere_hurl")
    assert row.enabled, row.reason
    drain(world, arm_sphere(world, caster_id, "freezing_sphere_hurl"))
    assert min(foe.hp for foe in foes(world)) == 200 - 30  # 10d6 at 3 each.
    assert "freezing_sphere_globe" not in world.game.units[caster_id].spell_modifiers


def test_a_held_globe_explodes_after_one_minute():
    world, caster_id, _ = held_globe()
    caster = world.game.units[caster_id]
    for _ in range(9):
        world.game._c5_l4_l6_turn_start(caster)
    assert caster.hp == caster.hp_max
    world.game._c5_l4_l6_turn_start(caster)
    assert caster.hp < caster.hp_max and "freezing_sphere_globe" not in caster.spell_modifiers


def test_a_held_globe_is_left_behind_once_the_party_moves_on():
    world, caster_id, _ = held_globe()
    world._finish_combat()
    world._elapse(10)
    assert "freezing_sphere_globe" not in world._resource_units()[caster_id].spell_modifiers


# --- other corrected effects --------------------------------------------------------

def test_irresistible_dance_hampers_attacks_and_opens_the_dancer():
    """Irresistible Dance, rules/SRD_CC_v5.2.pdf p. 143."""
    world, caster_id, ally_id = ready("irresistible_dance")
    game, foe = world.game, foes(world)[0]
    cast(world, caster_id, "irresistible_dance", 6, targets=[foe.id])
    foe, ally = game.units[foe.id], game.units[ally_id]
    assert {"charmed", "irresistible_dance"} <= set(foe.conditions)
    assert attack_roll_preview(foe, ally, game.units.values()).disadvantage
    ally.position.x, ally.position.y = beside(world, foe.id)[0]
    assert attack_roll_preview(ally, foe, game.units.values()).advantage


@pytest.mark.parametrize("mode,condition", [
    ("asleep", "unconscious"), ("panicked", "frightened"), ("sickened", "poisoned")])
def test_eyebite_applies_the_chosen_effect(mode, condition):
    world, caster_id, _ = ready("eyebite")
    foe = foes(world)[0]
    cast(world, caster_id, "eyebite", 6, targets=[foe.id], answers=(mode,))
    assert condition in world.game.units[foe.id].conditions


def test_an_ally_can_shake_an_eyebite_sleeper_awake():
    """Eyebite p. 129: "another creature takes an action to shake it awake"."""
    world, caster_id, ally_id = ready("eyebite")
    game = world.game
    ally = game.units[ally_id]
    ally.position.x, ally.position.y = beside(world, caster_id)[0]
    ally.status_sources.append({
        "spell": "eyebite", "source": foes(world)[0].id, "side": "ai", "slot": 6, "rounds": 10, "concentration": True,
        "conditions": ["eyebite_asleep", "unconscious", "incapacitated"]})
    sync_status(ally)
    row = next(a for a in world.to_state().combat_actions if a.id == "shake_awake")
    assert row.enabled, row.reason
    world.apply(CastAction(unit_id=caster_id, ability_id="shake_awake", target_id=ally_id))
    ally = game.units[ally_id]
    assert not {"unconscious", "incapacitated", "eyebite_asleep"} & set(ally.conditions)
    assert not game.units[caster_id].action_available


def test_previews_match_the_cast():
    """Circle of Death rolls d8s (p. 115), and the blade wall lands where it was drawn (p. 113)."""
    world, caster_id, _ = ready("circle_of_death")
    caster, foe = world.game.units[caster_id], foes(world)[0]
    preview = ability_target_preview(world.game, caster, ABILITIES["circle_of_death"], foe)
    assert preview.damage_max == 64

    world, caster_id, _ = ready("blade_barrier")
    aim = world.apply(CastAction(unit_id=caster_id, ability_id="blade_barrier", slot_level=6)).area_aim_tiles[0]
    state = world.apply(CastAction(unit_id=caster_id, ability_id="blade_barrier", slot_level=6, target=aim))
    drawn = {(t.x, t.y) for t in state.ability_tiles}
    state = world.apply(CastAction(unit_id=caster_id, ability_id="blade_barrier", slot_level=6, target=aim, confirm=True))
    drain(world, state, ("ew",))
    area = next(a for a in world.game.units[caster_id].area_effects if a.ability_id == "blade_barrier")
    assert drawn == {(t.x, t.y) for t in area.tiles}


def test_chain_lightning_leaps_and_a_globe_stops_lower_level_spells():
    world, caster_id, _ = ready("chain_lightning")
    cast(world, caster_id, "chain_lightning", 6)
    assert sum(foe.hp < 200 for foe in foes(world)) >= 2
    world, caster_id, ally_id = ready("globe_of_invulnerability")
    cast(world, caster_id, "globe_of_invulnerability", 6)
    game = world.game
    foe, inside = foes(world)[0], {(game.units[caster_id].position.x, game.units[caster_id].position.y)}
    assert game._is_blocked_by_globe_of_invulnerability(foe, 5, inside)
    assert not game._is_blocked_by_globe_of_invulnerability(foe, 6, inside)


def test_disintegrated_creatures_cannot_be_raised():
    world, caster_id, _ = ready("disintegrate")
    foe = foes(world)[0]
    foe.hp = 5
    cast(world, caster_id, "disintegrate", 6, targets=[foe.id])
    foe = world.game.units[foe.id]
    assert foe.dead and "disintegrated" in foe.conditions
