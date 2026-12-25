"""Level 5 spell coverage closeout (TKT-115).

Character Creation, class spell lists, and Spell Descriptions,
rules/SRD_CC_v5.2.pdf pp. 108-173. Every row is chosen in a real level-up,
cast from that selection, and reloaded.
"""
from __future__ import annotations

import pytest

from adventure.resources import recover
from game import _scenery_prop
from l4_closeout_support import (
    FULL_CASTERS, FixedRandom, advancement, cast, drain, enter_fight, foes, learned_world, level_choices,
    recommended_world, restore, save, select_spell,
)
from models import CastAction, EndTurnAction, LevelUpAction
from srd import spell_access
from srd.abilities import ABILITIES
from srd.geas import DURATION_ROUNDS, geas_source, punish_defiance
from srd.spell_matrix import load_facts, load_rows
from srd.status import sync_status

# Read from the class list printed in each spell's heading, rules/SRD_CC_v5.2.pdf.
CLASS_LISTS = {
    "animate_objects": "bard sorcerer wizard",
    "antilife_shell": "druid",
    "arcane_hand": "sorcerer wizard",
    "awaken": "bard druid",
    "cloudkill": "sorcerer wizard",
    "commune": "cleric",
    "commune_with_nature": "druid ranger",
    "cone_of_cold": "druid sorcerer wizard",
    "conjure_elemental": "druid wizard",
    "contact_other_plane": "warlock wizard",
    "contagion": "cleric druid",
    "creation": "sorcerer wizard",
    "dispel_evil_and_good": "cleric paladin",
    "dominate_person": "bard sorcerer wizard",
    "dream": "bard warlock wizard",
    "flame_strike": "cleric",
    "geas": "bard cleric druid paladin wizard",
    "greater_restoration": "bard cleric druid paladin ranger",
    "hallow": "cleric",
    "hold_monster": "bard sorcerer warlock wizard",
    "insect_plague": "cleric druid sorcerer",
    "legend_lore": "bard cleric wizard",
    "mass_cure_wounds": "bard cleric druid",
    "mislead": "bard warlock wizard",
    "modify_memory": "bard wizard",
    "passwall": "wizard",
    "planar_binding": "bard cleric druid warlock wizard",
    "raise_dead": "bard cleric paladin",
    "reincarnate": "druid",
    "scrying": "bard cleric druid warlock wizard",
    "seeming": "bard sorcerer wizard",
    "summon_dragon": "wizard",
    "telekinesis": "sorcerer wizard",
    "telepathic_bond": "bard wizard",
    "teleportation_circle": "bard sorcerer warlock wizard",
    "tree_stride": "druid ranger",
    "wall_of_force": "wizard",
    "wall_of_stone": "druid sorcerer wizard",
}
CLASS_LISTS = {spell: frozenset(classes.split()) for spell, classes in CLASS_LISTS.items()}
ROWS = load_rows()
COMBAT = sorted(s for s in CLASS_LISTS if ROWS[s]["contexts"]["combat"]["status"] == "supported")
ACCESS = [(kit, spell) for spell, classes in sorted(CLASS_LISTS.items()) for kit in FULL_CASTERS if kit in classes]
TOUCH = {"contagion", "modify_memory"}  # Contagion needs reach; memory edits need a nearby mind.


def first_class(spell):
    return next(kit for kit in FULL_CASTERS if kit in CLASS_LISTS[spell])


def beside(world, unit_id):
    """Free cells next to a unit."""
    spot = world.game.units[unit_id].position
    taken = {cell for u in world.game.units.values() for cell in u.occupied_cells()}
    return [(x, y) for x in range(spot.x - 1, spot.x + 2) for y in range(spot.y - 1, spot.y + 2)
            if (x, y) not in taken and world.game.grid.in_bounds(x, y)
            and world.game.grid.is_walkable(x, y, taken | world.game.void_tiles)]


def ready(spell, slot=5):
    """Learn `spell`, start the mill fight, and make the scene legal for its target rule."""
    world, caster_id, ally_id = learned_world(first_class(spell), spell, 9 if slot == 5 else 11, 9)
    enter_fight(world, caster_id)
    if spell == "dominate_person":
        for foe in foes(world):
            foe.creature_type = "humanoid"
    if spell in TOUCH:
        foe = foes(world)[0]
        foe.position.x, foe.position.y = beside(world, caster_id)[0]
        foe.languages = ["common"]
    if spell == "passwall":
        world.game.units["wall"] = _scenery_prop("wall", "Wall", "cracked_menhir", beside(world, caster_id)[0])
    if spell == "mass_cure_wounds":
        world.game.units[caster_id].hp = world.game.units[ally_id].hp = 1
    if spell == "greater_restoration":
        world.game.units[caster_id].feature_uses["exhaustion"] = 1
    world.game._refresh_visibility()
    return world, caster_id, ally_id


def test_level_five_ids_and_classes_match_the_printed_lists():
    facts = {s: frozenset(f["classes"]) for s, f in load_facts()["spells"].items() if f["level"] == 5}
    assert facts == CLASS_LISTS and len(CLASS_LISTS) == 38


# --- access -----------------------------------------------------------------

@pytest.mark.parametrize("kit,spell", ACCESS)
def test_every_listed_full_caster_can_select_it(kit, spell):
    world, caster_id, _ = learned_world(kit, spell, 9, 9)
    unit = world._resource_units()[caster_id]
    chosen = unit.spell_selection
    prepared = set(chosen.prepared) | set(spell_access.always_prepared(kit, 9, chosen.land))
    assert spell in prepared and spell in unit.granted_abilities
    if kit == "wizard":
        assert spell in chosen.spellbook + chosen.savant


@pytest.mark.parametrize("kit", FULL_CASTERS)
def test_level_up_offers_only_the_class_list_and_rejects_other_spells(kit):
    world, caster_id, _ = recommended_world(kit, 8)
    world.party_level = 9
    view = advancement(world, caster_id)
    listed = {s for s, classes in CLASS_LISTS.items() if kit in classes}
    granted = set(view.spells.always_prepared) & set(CLASS_LISTS)
    offered = {o.id for o in view.spells.options} & set(CLASS_LISTS)
    assert listed - granted <= offered <= listed | granted

    outsider = sorted(set(CLASS_LISTS) - listed - granted)[0]
    before = save(world)[0]
    old = world._resource_units()[caster_id].spell_selection
    with pytest.raises(ValueError):
        world.apply(LevelUpAction(
            unit_id=caster_id, target_level=9, revision=view.revision,
            selection=select_spell(view, old, kit, outsider), choices=level_choices(view)))
    assert save(world)[0] == before


@pytest.mark.parametrize("kit", FULL_CASTERS)
def test_no_full_caster_reaches_level_five_spells_before_class_level_nine(kit):
    assert not set(spell_access.eligible(kit, 8)) & set(CLASS_LISTS)


@pytest.mark.parametrize("kit", ["paladin", "ranger"])
def test_half_casters_stay_below_level_five_at_the_supported_cap(kit):
    """Paladin and Ranger Features tables: level 5 slots start at class level 17."""
    for level in range(1, 13):
        assert not set(spell_access.eligible(kit, level)) & set(CLASS_LISTS)


@pytest.mark.parametrize("kit,land,granted", [
    ("cleric", (), {"greater_restoration", "mass_cure_wounds"}),
    ("sorcerer", (), {"legend_lore", "summon_dragon"}),
    # Fiend Patron, and Contact Patron from the class itself.
    ("warlock", (), {"geas", "insect_plague", "contact_other_plane"}),
    ("druid", ("arid",), {"wall_of_stone"}),
    ("druid", ("polar",), {"cone_of_cold"}),
    ("druid", ("temperate",), {"tree_stride"}),
    ("druid", ("tropical",), {"insect_plague"}),
])
def test_subclass_grants_name_only_their_own_spells(kit, land, granted):
    assert set(spell_access.always_prepared(kit, 9, land)) & set(CLASS_LISTS) == granted
    assert not set(spell_access.always_prepared(kit, 8, land)) & set(CLASS_LISTS)


# --- combat -----------------------------------------------------------------

@pytest.mark.parametrize("spell", COMBAT)
def test_combat_cast_costs_one_slot_and_survives_the_fight_and_reload(spell):
    world, caster_id, _ = ready(spell)
    selection = world.game.units[caster_id].spell_selection.model_copy(deep=True)
    row = next(a for a in world.to_state().combat_actions if a.id == spell)
    assert row.enabled and row.icon, row.reason
    before, logged = world.game.units[caster_id].spell_slots_5, len(world.game.combat_log)
    cast(world, caster_id, spell, 5)
    assert any(ABILITIES[spell].label in (entry.attack_name or "") + entry.text or "Caster" in entry.text for entry in world.game.combat_log[logged:])
    caster = world.game.units[caster_id]
    assert caster.spell_slots_5 == before - 1
    assert not caster.action_available
    assert world.to_state().armed_action_id is None  # No targeting strip left over from the cast.
    # A caster standing in its own cloud can lose Concentration to the damage.
    if ABILITIES[spell].concentration and spell not in {"cloudkill", "insect_plague"}:
        assert caster.concentrating_ability == spell

    world._finish_combat()
    after = world._resource_units()[caster_id]
    assert (after.spell_slots_5, after.spell_selection) == (before - 1, selection)
    reloaded = restore(*save(world))._resource_units()[caster_id]
    assert (reloaded.spell_slots_5, reloaded.spell_selection) == (before - 1, selection)
    assert spell in reloaded.granted_abilities


@pytest.mark.parametrize("spell", COMBAT)
def test_combat_cast_without_a_slot_is_refused_before_anything_is_spent(spell):
    world, caster_id, _ = ready(spell)
    world.game.units[caster_id].spell_slots_5 = 0
    row = next(a for a in world.to_state().combat_actions if a.id == spell)
    assert not row.enabled and row.reason
    with pytest.raises(ValueError):
        world.apply(CastAction(unit_id=caster_id, ability_id=spell, target_id=caster_id, slot_level=5, confirm=True))
    caster = world.game.units[caster_id]
    assert caster.action_available and not caster.concentrating_ability


@pytest.mark.parametrize("spell", sorted(set(CLASS_LISTS) - set(COMBAT)))
def test_long_casts_are_unavailable_in_combat_with_a_reason(spell):
    world, caster_id, _ = ready(spell)
    row = next((a for a in world.to_state().combat_actions if a.id == spell), None)
    assert row is None or (not row.enabled and row.reason)
    for target in (caster_id, foes(world)[0].id):
        with pytest.raises(ValueError):
            world.apply(CastAction(unit_id=caster_id, ability_id=spell, target_id=target, slot_level=5, confirm=True))
    assert world.game.units[caster_id].spell_slots_5 == 1


# Average of the extra dice each spell gains from a level 6 slot (d6=3, d8=4, d10=5).
@pytest.mark.parametrize("spell,extra", [
    ("cloudkill", 4), ("cone_of_cold", 4), ("flame_strike", 6), ("insect_plague", 5),
])
def test_higher_slot_adds_the_printed_damage(spell, extra):
    damage = []
    for slot in (5, 6):
        world, caster_id, _ = ready(spell, slot)
        cast(world, caster_id, spell, slot)
        damage.append(max(200 - foe.hp for foe in foes(world)))
    assert damage[0] > 0 and damage[1] - damage[0] == extra


def test_higher_slot_changes_healing_duration_and_summon_statistics():
    results = {}
    for slot in (5, 6):
        world, caster_id, ally_id = ready("mass_cure_wounds", slot)
        world.game.units[ally_id].hp_max = 200
        cast(world, caster_id, "mass_cure_wounds", slot)
        healed = world.game.units[ally_id].hp
        world, caster_id, _ = ready("dominate_person", slot)
        cast(world, caster_id, "dominate_person", slot)
        rounds = world.game.units[caster_id].concentration_rounds_left
        world, caster_id, _ = ready("summon_dragon", slot)
        known = set(world.game.units)
        cast(world, caster_id, "summon_dragon", slot)
        dragon = next(u for u in world.game.units.values() if u.id not in known)
        results[slot] = (healed, rounds, dragon.hp_max, dragon.armor_class)
    assert results[5][1:] == (10, 50, 19) and results[6][1:] == (100, 60, 20)
    # Compare the dice only: a level 11 caster may also have a higher modifier.
    assert results[6][0] - results[5][0] >= 4


def test_hold_monster_reaches_one_more_creature_from_the_live_picker():
    """Using a Higher-Level Spell Slot, rules/SRD_CC_v5.2.pdf p. 141."""
    world, caster_id, _ = ready("hold_monster", 6)
    targets = [foe.id for foe in foes(world)][:2]
    state = world.apply(CastAction(unit_id=caster_id, ability_id="hold_monster", slot_level=6))
    assert (state.cast_target_limit, state.cast_requires_confirmation) == (2, True)
    cast(world, caster_id, "hold_monster", 6, targets=targets)
    assert all("paralyzed" in world.game.units[t].conditions for t in targets)
    world, caster_id, _ = ready("hold_monster")
    state = world.apply(CastAction(unit_id=caster_id, ability_id="hold_monster", slot_level=5))
    assert state.cast_target_limit == 1


def test_dominate_person_offers_only_humanoids():
    world, caster_id, _ = ready("dominate_person")
    beast, *people = foes(world)
    beast.creature_type = "beast"
    state = world.apply(CastAction(unit_id=caster_id, ability_id="dominate_person", slot_level=5))
    assert {row.unit_id for row in state.attackable_unit_ids} == {foe.id for foe in people}


@pytest.mark.parametrize("element,damage", [("air", "Lightning"), ("earth", "Thunder"), ("fire", "Fire"), ("water", "Cold")])
def test_conjure_elemental_asks_for_its_element(element, damage):
    """Conjure Elemental, rules/SRD_CC_v5.2.pdf p. 118: "Choose the spirit's element"."""
    world, caster_id, _ = ready("conjure_elemental")
    _, prompts = cast(world, caster_id, "conjure_elemental", 5, answers=(element,))
    assert prompts[0] == ("Conjure Elemental", element)
    assert world.game.units[caster_id].spell_modifiers["conjure_elemental"]["damage_type"] == damage.lower()


def test_cancelling_the_element_prompt_spends_nothing():
    world, caster_id, _ = ready("conjure_elemental")
    cast(world, caster_id, "conjure_elemental", 5, answers=("skip",))
    caster = world.game.units[caster_id]
    assert caster.spell_slots_5 == 1 and caster.action_available and not caster.concentrating_ability


@pytest.mark.parametrize("mode,effect", [
    ("clenched_fist", "damage"), ("grasping_hand", "grappled"), ("interposing_hand", ""), ("skip", "cancel"),
])
def test_arcane_hand_offers_its_effects_when_cast_beside_an_enemy(mode, effect):
    """Arcane Hand, rules/SRD_CC_v5.2.pdf p. 110: "When you cast the spell"."""
    world, caster_id, _ = ready("arcane_hand")
    game = world.game
    foe, *others = foes(world)
    for other in others:
        other.hp, other.dead = 0, True
    game.rng = FixedRandom(1 if effect == "grappled" else 15)
    armed = world.apply(CastAction(unit_id=caster_id, ability_id="arcane_hand", slot_level=5))
    legal = {(tile.x, tile.y) for tile in armed.area_aim_tiles}
    x, y = next(cell for cell in beside(world, foe.id) if cell in legal)
    aim = {"x": x, "y": y}
    world.apply(CastAction(unit_id=caster_id, ability_id="arcane_hand", slot_level=5, target=aim))
    state = world.apply(CastAction(unit_id=caster_id, ability_id="arcane_hand", slot_level=5, target=aim, confirm=True))
    assert {o.id for o in state.pending_decision.options} >= {
        "clenched_fist", "forceful_hand", "grasping_hand", "interposing_hand"}
    drain(world, state, (mode,))
    foe = game.units[foe.id]
    assert (foe.hp < 200) == (effect == "damage")
    assert ("grappled" in foe.conditions) == (effect == "grappled")
    assert game.units[caster_id].spell_slots_5 == (1 if effect == "cancel" else 0)


def test_winning_with_an_arcane_hand_ends_the_fight_cleanly():
    """The hand is a unit: removing it while the fight closes used to crash the victory."""
    world, caster_id, _ = ready("arcane_hand")
    cast(world, caster_id, "arcane_hand", 5)
    world._finish_combat()
    assert world.mode == "explore" and not world._resource_units()[caster_id].concentrating_ability


# --- exploration ------------------------------------------------------------

# Steps after `spell-w5:<spell>:<caster>`; the last one spends the slot. `log` is what the player reads.
EXPLORATION = {
    "awaken": ([":acquire_agate", ":open", ":cast:shrub:common"], "gains Intelligence 10"),
    "commune": ([":open:paid", ":confirm:paid"], "a divine proxy answers"),
    "commune_with_nature": ([":open", ":toggle:settlements", ":cast:paid"], "Locations of settlements"),
    "contact_other_plane": ([":open:paid", ":confirm"], "holds firm"),
    "creation": ([":open", ":cast:hemp_rope"], "creates Hemp Rope"),
    "dream": ([":open", ":target:actor.wren", ":preset:peaceful_warn"], "Wren Halloway"),
    "geas": ([":open:actor.wren", ":cast:keep_silent"], "Charmed for 30 days"),
    "greater_restoration": ([":{ally}"], "removing 1 level of Exhaustion"),
    "hallow": ([""], "completes Hallow at Mill Floor"),
    "legend_lore": ([""], "Site: Mill Floor"),
    "mass_cure_wounds": ([""], "Ally +"),
    "mislead": ([":cast"], "becomes Invisible"),
    "modify_memory": ([":open", ":cast:erase_intrusion"], "alters Local Witness's memory"),
    "passwall": ([":surface:loc.mill_floor"], "wall in Mill Floor"),
    "planar_binding": ([":begin:steed_{caster}:5:accompany", ":complete"], "binds"),
    "raise_dead": ([":{ally}"], "Ally returns to life"),
    "reincarnate": ([":{ally}", ":confirm:{ally}", ":pick:lineage:forest_gnome",
                     ":pick:species_spell_ability:intelligence"], "Ally returns to life in a new Gnome body"),
    "scrying": ([":open", ":location:loc.mill_floor"], "Mill Floor"),
    "seeming": ([":town_guard"], "Town Guard Uniform"),
    "telepathic_bond": ([":open", ":paid"], "linking 2 allies"),
    "teleportation_circle": ([":open", ":link:circle.mill.sluice"], "Sluice Gate Weir Circle"),
    "tree_stride": ([""], "linking toward: Grain Store"),
}
# The save that decides each of these is rolled by someone resisting, except the caster's own.
ROLLS = {"contact_other_plane": 20}


def explorer(spell, d20=None):
    """Learn `spell` and give the party what its target rule and materials ask for."""
    world, caster_id, ally_id = learned_world(first_class(spell), spell, 9, 9)
    world.rng = FixedRandom(d20 or ROLLS.get(spell, 1))
    world.currency = 600_000
    ally = world._resource_units()[ally_id]
    if spell in {"raise_dead", "reincarnate"}:
        ally.hp, ally.dead = 0, True
        world._w5_sync_hp(ally)
    if spell == "mass_cure_wounds":
        ally.hp = 1
        world._w5_sync_hp(ally)
    if spell == "greater_restoration":
        ally.feature_uses["exhaustion"] = 1
    if spell == "planar_binding":
        world._resource_units()[caster_id].spell_modifiers["find_steed"] = {"active": True, "creature_type": "celestial"}
    return world, caster_id, ally_id


def walk(world, spell, caster_id, ally_id="", steps=None):
    for step in EXPLORATION[spell][0] if steps is None else steps:
        world.do(f"spell-w5:{spell}:{caster_id}" + step.format(ally=ally_id, caster=caster_id))


def menu(world, spell):
    return {row.id.split(":", 3)[-1]: row for row in world.to_state().world.actions if f":{spell}:" in row.id}


def test_every_exploration_context_is_walked():
    assert set(EXPLORATION) == {s for s in CLASS_LISTS
                                if ROWS[s]["contexts"]["exploration"]["status"] == "supported"}


@pytest.mark.parametrize("spell", sorted(EXPLORATION))
def test_exploration_cast_costs_one_slot_reads_cleanly_and_reloads(spell):
    world, caster_id, ally_id = explorer(spell)
    selection = world._resource_units()[caster_id].spell_selection.model_copy(deep=True)
    logged = len(world.log)
    walk(world, spell, caster_id, ally_id)
    text = world.log[logged:]
    assert any(EXPLORATION[spell][1] in line for line in text), text
    # Internal ids belong in action ids, never in the story log or a button label.
    shown = [*text, *(row.label for row in menu(world, spell).values())]
    assert not [line for line in shown for prefix in ("loc.", "actor.", "surface:", "circle.") if prefix in line]

    for current in (world, restore(*save(world))):
        unit = current._resource_units()[caster_id]
        assert (unit.spell_slots_5, unit.spell_selection) == (0, selection)
        assert spell in unit.granted_abilities


@pytest.mark.parametrize("spell", sorted(EXPLORATION))
def test_exploration_cast_without_a_slot_is_refused(spell):
    world, caster_id, ally_id = explorer(spell)
    world._resource_units()[caster_id].spell_slots_5 = 0
    money = world.currency
    with pytest.raises(ValueError):
        walk(world, spell, caster_id, ally_id)
    if spell != "awaken":  # Buying the agate is its own purchase.
        assert world.currency == money


# --- Contact Other Plane (p. 119) ---------------------------------------------

def test_contact_other_plane_offers_patron_ritual_and_paid_modes_by_class():
    world, caster_id, _ = learned_world("warlock", "contact_other_plane", 9, 9)
    assert {"open:patron", "open:paid"} <= set(menu(world, "contact_other_plane"))
    world, caster_id, _ = learned_world("wizard", "contact_other_plane", 9, 9)
    assert set(menu(world, "contact_other_plane")) == {"open:paid", "open:ritual"}


def test_contact_patron_is_free_once_per_long_rest_and_never_rolls():
    """Warlock Level 9: Contact Patron, rules/SRD_CC_v5.2.pdf p. 72."""
    world, caster_id, _ = learned_world("warlock", "contact_other_plane", 9, 9)
    world.rng = FixedRandom(1)
    slots = world._resource_units()[caster_id].spell_slots_5
    walk(world, "contact_other_plane", caster_id, steps=[":open:patron", ":confirm"])
    unit = world._resource_units()[caster_id]
    assert unit.spell_slots_5 == slots and "incapacitated" not in unit.conditions
    assert "automatically succeeds" in world.log[-1]
    world = restore(*save(world))
    asks = [key for key in menu(world, "contact_other_plane") if key.startswith("ask:")]
    for key in asks[:5]:
        world.do(f"spell-w5:contact_other_plane:{caster_id}:{key}")
    offered = menu(world, "contact_other_plane")
    assert "open:paid" in offered and "open:patron" not in offered


def test_contact_other_plane_ritual_spends_time_not_a_slot():
    world, caster_id, _ = explorer("contact_other_plane")
    before = world.elapsed_rounds
    walk(world, "contact_other_plane", caster_id, steps=[":open:ritual", ":confirm"])
    assert world.elapsed_rounds - before == 110
    assert world._resource_units()[caster_id].spell_slots_5 == 1


def test_failed_contact_breaks_the_mind_until_a_long_rest():
    world, caster_id, _ = explorer("contact_other_plane", d20=1)
    hp = world._resource_units()[caster_id].hp
    walk(world, "contact_other_plane", caster_id)
    for current in (world, restore(*save(world))):
        unit = current._resource_units()[caster_id]
        assert unit.hp == hp - 18 and "incapacitated" in unit.conditions
    assert not any(key.startswith("ask:") for key in menu(world, "contact_other_plane"))
    world._elapse(14_400)
    unit = world._resource_units()[caster_id]
    assert "incapacitated" in unit.conditions
    recover(unit, unit.model_copy(deep=True))
    assert "incapacitated" not in unit.conditions


# --- Geas (p. 135) --------------------------------------------------------------

def geas_kessel(command, d20=1):
    """Command the waiting pit fighter, then start that fight."""
    world, caster_id, ally_id = explorer("geas", d20)
    world.location_id = "loc.wheel_pit"
    key = next(k for k in menu(world, "geas") if k.startswith("open:encounter.kessel"))
    walk(world, "geas", caster_id, steps=[":" + key, f":cast:{command}"])
    return world, caster_id, key.rsplit(":", 1)[-1]


def test_geas_on_a_waiting_enemy_is_carried_into_its_fight():
    world, caster_id, foe_id = geas_kessel("harm_none")
    world = restore(*save(world))
    world._start_combat(world.ir.encounter("encounter.kessel"))
    foe = world.game.units[foe_id]
    assert {"charmed", "geas"} <= set(foe.conditions)
    source = next(s for s in foe.status_sources if s["spell"] == "geas")
    assert source["rounds"] <= DURATION_ROUNDS and source["command"] == "harm_none"


def test_geas_can_be_resisted_and_still_costs_the_slot():
    world, caster_id, ally_id = explorer("geas", d20=20)
    walk(world, "geas", caster_id)
    assert "resists the command" in " ".join(world.log[-2:])
    assert world._resource_units()[caster_id].spell_slots_5 == 0


def commanded_foe(command="harm_none"):
    world, caster_id, ally_id = ready("hold_monster")
    foe = foes(world)[0]
    foe.status_sources.append(geas_source(world.game.units[caster_id], command, 5))
    sync_status(foe)
    return world, foe, caster_id, ally_id


def test_defying_a_geas_costs_5d10_psychic_once_a_day():
    world, foe, caster_id, ally_id = commanded_foe()
    game = world.game
    assert punish_defiance(game, foe.id, [ally_id]) == 25 and foe.hp == 175
    assert punish_defiance(game, foe.id, [ally_id]) == 0
    game.campaign_round_origin = (game.campaign_round_origin or 0) + 14_400
    assert punish_defiance(game, foe.id, [ally_id]) == 25


def test_geas_ignores_harm_the_command_does_not_forbid():
    world, foe, _, ally_id = commanded_foe("keep_silent")
    assert punish_defiance(world.game, foe.id, [ally_id]) == 0
    world, foe, _, _ = commanded_foe()
    assert punish_defiance(world.game, foe.id, [foe.id]) == 0


def test_an_enemy_attack_triggers_the_geas_penalty():
    world, foe, caster_id, ally_id = commanded_foe()
    for other in foes(world)[1:]:
        other.hp, other.dead = 0, True
    foe.position.x, foe.position.y = beside(world, ally_id)[0]
    for _ in range(2):  # The caster and the ally end their turns, then the enemy bites.
        drain(world, world.apply(EndTurnAction()))
    lines = [entry.text for entry in world.game.combat_log if "defies the Geas" in entry.text]
    assert len(lines) == 1 and f"{foe.name} defies the Geas" in lines[0]


# --- restoration and travel -------------------------------------------------------

def test_restoration_paths_charge_their_materials_once():
    for spell, price in (("raise_dead", 5_000), ("reincarnate", 10_000), ("greater_restoration", 1_000)):
        world, caster_id, ally_id = explorer(spell)
        money = world.currency
        walk(world, spell, caster_id, ally_id)
        ally = world._resource_units()[ally_id]
        assert (money - world.currency, ally.dead) == (price, False), spell
        assert not ally.feature_uses.get("exhaustion")


def test_long_casts_move_the_world_clock():
    """Raise Dead takes 1 hour and Legend Lore 10 minutes; running effects age with them."""
    for spell, rounds in (
            ("raise_dead", 600), ("legend_lore", 100), ("geas", 10), ("hallow", 14_400), ("passwall", 1)):
        world, caster_id, ally_id = explorer(spell)
        world._resource_units()[caster_id].timed_conditions["poisoned"] = rounds
        before = world.elapsed_rounds
        walk(world, spell, caster_id, ally_id)
        assert world.elapsed_rounds - before == rounds, spell
        assert not world._resource_units()[caster_id].timed_conditions, spell


def test_teleportation_circle_carries_the_party_to_the_linked_circle():
    world, caster_id, ally_id = explorer("teleportation_circle")
    walk(world, "teleportation_circle", caster_id, ally_id)
    row = menu(world, "teleportation_circle")["traverse"]
    if not row.enabled:  # The coins that paid for the inks weigh more than the party can carry.
        assert "carrying capacity" in row.reason
        world.currency = 0
        row = menu(world, "teleportation_circle")["traverse"]
    assert row.enabled, row.reason
    world.do(row.id)
    assert "Sluice" in world.ir.location(world.location_id).name
