"""Level 4 spell coverage closeout (TKT-114).

Character Creation, class spell lists, and Spell Descriptions,
rules/SRD_CC_v5.2.pdf pp. 110-172. Every row is chosen in a real level-up,
cast from that selection, and reloaded.
"""
from __future__ import annotations

import random
import re

import pytest

from adventure.progression import advancement_cap
from game import _scenery_prop
from game_movement import compute_move_layers
from l4_closeout_support import (
    FULL_CASTERS, FixedRandom, advancement, cast, drain, enter_fight, foes, learned_world, level_choices, level_six_world,
    restore, save, select_spell, start_turn, step,
)
from models import CastAction, ConfirmDeploymentAction, EndTurnAction, ItemStack, LevelUpAction
from srd import spell_access
from srd.abilities import ABILITIES
from srd.spell_matrix import load_facts, load_rows

# Read from the class list printed in each spell's heading, rules/SRD_CC_v5.2.pdf.
CLASS_LISTS = {
    "arcane_eye": "wizard",
    "aura_of_life": "cleric paladin",
    "banishment": "cleric paladin sorcerer warlock wizard",
    "black_tentacles": "wizard",
    "blight": "druid sorcerer warlock wizard",
    "charm_monster": "bard druid sorcerer warlock wizard",
    "compulsion": "bard",
    "confusion": "bard druid sorcerer wizard",
    "conjure_minor_elementals": "druid wizard",
    "conjure_woodland_beings": "druid ranger",
    "control_water": "cleric druid wizard",
    "death_ward": "cleric paladin",
    "dimension_door": "bard sorcerer warlock wizard",
    "divination": "cleric druid wizard",
    "dominate_beast": "druid ranger sorcerer",
    "fabricate": "wizard",
    "faithful_hound": "wizard",
    "fire_shield": "druid sorcerer wizard",
    "freedom_of_movement": "bard cleric druid ranger",
    "giant_insect": "druid",
    "greater_invisibility": "bard sorcerer wizard",
    "guardian_of_faith": "cleric",
    "hallucinatory_terrain": "bard druid warlock wizard",
    "ice_storm": "druid sorcerer wizard",
    "locate_creature": "bard cleric druid paladin ranger wizard",
    "phantasmal_killer": "bard wizard",
    "polymorph": "bard druid sorcerer wizard",
    "private_sanctum": "wizard",
    "resilient_sphere": "wizard",
    "secret_chest": "wizard",
    "stone_shape": "cleric druid wizard",
    "stoneskin": "druid ranger sorcerer wizard",
    "vitriolic_sphere": "sorcerer wizard",
    "wall_of_fire": "druid sorcerer wizard",
}
CLASS_LISTS = {spell: frozenset(classes.split()) for spell, classes in CLASS_LISTS.items()}
ROWS = load_rows()
COMBAT = sorted(s for s in CLASS_LISTS if ROWS[s]["contexts"]["combat"]["status"] == "supported")
ACCESS = [(kit, spell) for spell, classes in sorted(CLASS_LISTS.items()) for kit in FULL_CASTERS if kit in classes]


def first_class(spell):
    return next(kit for kit in FULL_CASTERS if kit in CLASS_LISTS[spell])


def ready(spell, slot=4):
    """Learn `spell`, start the mill fight, and make the scene legal for its target rule."""
    kit = first_class(spell)
    world, caster_id, ally_id = learned_world(kit, spell, 7 if slot == 4 else 9)
    enter_fight(world, caster_id)
    if spell == "dominate_beast":
        for foe in foes(world):
            foe.creature_type = "beast"
    if spell == "stone_shape":  # Touch: a Medium stone beside the caster.
        spot = world.game.units[caster_id].position
        taken = {cell for u in world.game.units.values() for cell in u.occupied_cells()}
        cell = next((spot.x + dx, spot.y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (spot.x + dx, spot.y + dy) not in taken and world.game.grid.in_bounds(spot.x + dx, spot.y + dy))
        world.game.units["cobble"] = _scenery_prop("cobble", "Cobble", "mossy_cobble", cell)
    if spell == "secret_chest":  # A4 linked 5,000 GP chest & 50 GP Tiny replica.
        from adventure.world_spells_l4_l6.secret_chest import set_linked_components
        from srd.spells_l4_l6.secret_chest import ChestComponentPair

        set_linked_components(
            world.game.units[caster_id],
            ChestComponentPair("chest-l4", 5000, "replica-l4", 50, True, True),
        )
    return world, caster_id, ally_id


def test_level_four_ids_and_classes_match_the_printed_lists():
    facts = {s: frozenset(f["classes"]) for s, f in load_facts()["spells"].items() if f["level"] == 4}
    assert facts == CLASS_LISTS and len(CLASS_LISTS) == 34


@pytest.mark.parametrize("kit,spell", ACCESS)
def test_every_listed_full_caster_can_select_it(kit, spell):
    world, caster_id, _ = learned_world(kit, spell)
    unit = world._resource_units()[caster_id]
    chosen = unit.spell_selection
    prepared = set(chosen.prepared) | set(spell_access.always_prepared(kit, unit.class_level, chosen.land))
    assert spell in prepared and spell in unit.granted_abilities
    if kit == "wizard":
        assert spell in chosen.spellbook + chosen.savant


@pytest.mark.parametrize("spell", COMBAT)
def test_combat_cast_costs_one_slot_and_survives_the_fight_and_reload(spell):
    world, caster_id, _ = ready(spell)
    kit = first_class(spell)
    selection = world.game.units[caster_id].spell_selection.model_copy(deep=True)
    row = next(a for a in world.to_state().combat_actions if a.id == spell)
    assert row.enabled and row.icon, row.reason
    before, logged = world.game.units[caster_id].spell_slots_4, len(world.game.combat_log)
    cast(world, caster_id, spell, 4)
    assert any(ABILITIES[spell].label in (entry.attack_name or "") + entry.text
               for entry in world.game.combat_log[logged:]), world.game.combat_log[logged:]
    caster = world.game.units[caster_id]
    assert caster.spell_slots_4 == before - 1, kit
    assert not caster.action_available
    if ABILITIES[spell].concentration:
        assert caster.concentrating_ability == spell

    world._finish_combat()
    after = world._resource_units()[caster_id]
    assert (after.spell_slots_4, after.spell_selection) == (before - 1, selection)
    reloaded = restore(*save(world))._resource_units()[caster_id]
    assert (reloaded.spell_slots_4, reloaded.spell_selection) == (before - 1, selection)
    assert spell in reloaded.granted_abilities


@pytest.mark.parametrize("spell", ["blight", "ice_storm", "phantasmal_killer", "vitriolic_sphere", "wall_of_fire"])
def test_a_lethal_failed_save_is_never_reported_as_a_success(spell):
    world, caster_id, _ = ready(spell)
    # The party can survive its own blast, so judge only the enemies.
    enemy = foes(world)[0].name
    for foe in foes(world):
        foe.hp = 1
    logged = len(world.game.combat_log)
    cast(world, caster_id, spell, 4)
    lines = [entry.text for entry in world.game.combat_log[logged:]]
    assert any(unit.hp <= 0 for unit in world.game.units.values() if unit.controller == "ai") or not foes(world)
    rolls = [(line, *map(int, m.groups())) for line in lines
             if enemy in line and (m := re.search(r"\((\d+) vs DC (\d+)\)", line))]
    assert rolls, lines
    for line, total, dc in rolls:
        assert total < dc and "saves" not in line and "next turn" not in line, line
    if spell == "phantasmal_killer":
        assert "fails WIS save" in rolls[0][0] and "drops" in rolls[0][0]
        assert not world.game.units[caster_id].concentrating_ability


@pytest.mark.parametrize("spell", ["confusion", "wall_of_fire"])
def test_an_area_that_catches_nobody_still_reports_the_cast(spell):
    world, caster_id, _ = ready(spell)
    for foe in foes(world):
        foe.hp, foe.dead = 0, True
    game, logged = world.game, len(world.game.combat_log)
    state = world.apply(CastAction(unit_id=caster_id, ability_id=spell, slot_level=4))
    caster = game.units[caster_id]
    aim = max(state.area_aim_tiles, key=lambda p: abs(p.x - caster.position.x) + abs(p.y - caster.position.y))
    for confirm in (False, True):
        if caster.spell_slots_4 and game.pending_decision is None:
            state = world.apply(CastAction(unit_id=caster_id, ability_id=spell, slot_level=4, target=aim, confirm=confirm))
    drain(world, state)
    assert game.units[caster_id].spell_slots_4 == 0
    assert any(ABILITIES[spell].label in entry.text for entry in game.combat_log[logged:])


@pytest.mark.parametrize("answer", ["use", "skip"])
def test_cutting_words_during_an_enemy_move_never_deadlocks(answer):
    """Bard, College of Lore, Cutting Words, rules/SRD_CC_v5.2.pdf.

    The attack rolls while its walk settles, so the prompt and that walk are both pending.
    """
    world, caster_id, _ = learned_world("bard", "compulsion")
    enter_fight(world, caster_id)
    game = world.game
    # Every enemy acts next and rolls a 15, which hits, so the first one to walk up must prompt.
    enemies = [foe.id for foe in foes(world)]
    game.initiative_order = [caster_id, *enemies,
                             *(i for i in game.initiative_order if i not in {caster_id, *enemies})]
    game.rng = FixedRandom(15)
    uses = game.units[caster_id].feature_uses["bardic"]

    state = world.apply(EndTurnAction())
    for _ in range(40):
        if state.pending_decision is not None:
            break
        assert state.playback is not None, "no enemy attack offered Cutting Words"
        state = step(world, state)
    move = game._pending
    assert state.pending_decision.label == "Cutting Words"
    assert move is not None and move.kind == "move" and len(move.path) > 1
    assert state.playback is None and state.move_playback is None
    # The walker is shown where it attacks from, without moving it before the walk settles.
    walker = next(unit for unit in state.units if unit.id == move.unit_id)
    assert (walker.position.x, walker.position.y) == tuple(move.path[-1])
    actual = game.units[move.unit_id].position
    assert (actual.x, actual.y) == tuple(move.path[0])
    assert world.to_state().pending_decision.id == state.pending_decision.id

    drain(world, step(world, state, answers=(answer,)), answers=(answer,))
    assert game._pending is None
    assert (game.units[move.unit_id].position.x, game.units[move.unit_id].position.y) == tuple(move.path[-1])
    assert game.units[caster_id].feature_uses["bardic"] == uses - (answer == "use")


@pytest.mark.parametrize("answer", ["use", "skip"])
def test_a_lore_bards_opening_rounds_always_settle(answer):
    """Enemies may act before the bard; whatever they roll, `drain` must reach a player turn."""
    for seed in range(12):
        world, _, _ = learned_world("bard", "compulsion")
        world.game.rng = random.Random(seed)
        world.do("travel:loc.grain_store")
        state = world.to_state()
        if state.deployment_pending:
            state = world.apply(ConfirmDeploymentAction())
        drain(world, state, answers=(answer,))


# --- access -----------------------------------------------------------------

@pytest.mark.parametrize("kit", FULL_CASTERS)
def test_level_up_offers_only_the_class_list_and_rejects_other_spells(kit):
    world, caster_id, _ = level_six_world(kit)
    world.party_level = 7
    view = advancement(world, caster_id)
    listed = {s for s, classes in CLASS_LISTS.items() if kit in classes}
    granted = set(view.spells.always_prepared) & set(CLASS_LISTS)
    offered = {o.id for o in view.spells.options} & set(CLASS_LISTS)
    # Always-prepared grants are free, so they are not offered as a paid choice.
    assert listed - granted <= offered <= listed | granted

    outsider = sorted(set(CLASS_LISTS) - listed - granted)[0]
    before = save(world)[0]
    old = world._resource_units()[caster_id].spell_selection
    with pytest.raises(ValueError):
        world.apply(LevelUpAction(
            unit_id=caster_id, target_level=7, revision=view.revision,
            selection=select_spell(view, old, kit, outsider), choices=level_choices(view)))
    assert save(world)[0] == before


def test_a_wizard_cannot_prepare_a_spell_missing_from_the_spellbook():
    world, caster_id, _ = level_six_world("wizard")
    world.party_level = 7
    view = advancement(world, caster_id)
    selection = view.spells.recommended.model_copy(deep=True)
    missing = next(s for s in sorted(CLASS_LISTS)
                   if "wizard" in CLASS_LISTS[s] and s not in selection.spellbook + selection.savant)
    selection.prepared[-1] = missing
    with pytest.raises(ValueError):
        world.apply(LevelUpAction(unit_id=caster_id, target_level=7, revision=view.revision,
                                  selection=selection, choices=level_choices(view)))


@pytest.mark.parametrize("kit", ["paladin", "ranger"])
def test_half_casters_stay_below_level_four_at_the_supported_cap(kit):
    """Paladin and Ranger Features tables: level 4 slots start at class level 13."""
    for level in range(1, 13):
        assert not set(spell_access.eligible(kit, level)) & set(CLASS_LISTS)


@pytest.mark.parametrize("kit,land,granted", [
    ("cleric", (), {"aura_of_life", "death_ward"}),
    ("sorcerer", (), {"arcane_eye", "charm_monster"}),
    ("warlock", (), {"fire_shield", "wall_of_fire"}),
    ("druid", ("arid",), {"blight"}),
    ("druid", ("polar",), {"ice_storm"}),
    ("druid", ("temperate",), {"freedom_of_movement"}),
    ("druid", ("tropical",), {"polymorph"}),
])
def test_subclass_grants_name_only_their_own_spells(kit, land, granted):
    assert set(spell_access.always_prepared(kit, 7, land)) & set(CLASS_LISTS) == granted
    assert not set(spell_access.always_prepared(kit, 6, land)) & set(CLASS_LISTS)


# --- combat rules -----------------------------------------------------------

@pytest.mark.parametrize("spell", COMBAT)
def test_combat_cast_without_a_slot_is_refused_before_anything_is_spent(spell):
    world, caster_id, _ = ready(spell)
    caster = world.game.units[caster_id]
    caster.spell_slots_4 = 0
    row = next(a for a in world.to_state().combat_actions if a.id == spell)
    assert not row.enabled and row.reason
    with pytest.raises(ValueError):
        world.apply(CastAction(unit_id=caster_id, ability_id=spell, target_id=caster_id, slot_level=4, confirm=True))
    caster = world.game.units[caster_id]
    assert caster.action_available and not caster.concentrating_ability


@pytest.mark.parametrize("spell", sorted(set(CLASS_LISTS) - set(COMBAT)))
def test_long_casts_are_unavailable_in_combat_with_a_reason(spell):
    world, caster_id, _ = ready(spell)
    row = next((a for a in world.to_state().combat_actions if a.id == spell), None)
    assert row is None or (not row.enabled and row.reason)
    with pytest.raises(ValueError):
        world.apply(CastAction(unit_id=caster_id, ability_id=spell, target_id=caster_id, slot_level=4, confirm=True))
    assert world.game.units[caster_id].spell_slots_4 == 1


# Average of the extra dice each spell gains from a level 5 slot (d4=2, d8=4, d10=5).
@pytest.mark.parametrize("spell,extra", [
    ("blight", 4), ("ice_storm", 5), ("phantasmal_killer", 5), ("vitriolic_sphere", 4), ("wall_of_fire", 4),
])
def test_higher_slot_adds_the_printed_damage(spell, extra):
    damage = []
    for slot in (4, 5):
        world, caster_id, _ = ready(spell, slot)
        cast(world, caster_id, spell, slot)
        damage.append(max(200 - foe.hp for foe in foes(world)))
    assert damage[0] > 0 and damage[1] - damage[0] == extra


def test_higher_slot_changes_duration_size_and_summon_statistics():
    results = {}
    for slot in (4, 5):
        world, caster_id, _ = ready("dominate_beast", slot)
        cast(world, caster_id, "dominate_beast", slot)
        rounds = world.game.units[caster_id].concentration_rounds_left
        world, caster_id, _ = ready("giant_insect", slot)
        known = set(world.game.units)
        cast(world, caster_id, "giant_insect", slot)
        insect = next(u for u in world.game.units.values() if u.id not in known)
        results[slot] = (rounds, insect.hp_max, insect.armor_class)
    assert results == {4: (10, 30, 15), 5: (100, 40, 16)}


def test_higher_slot_widens_confusion_by_five_feet():
    for slot, reached in ((4, False), (5, True)):
        world, caster_id, _ = ready("confusion", slot)
        state = world.apply(CastAction(unit_id=caster_id, ability_id="confusion", slot_level=slot))
        edge = foes(world)[0]
        aim = next(p for p in state.area_aim_tiles
                   if max(abs(p.x - edge.position.x), abs(p.y - edge.position.y)) == 3
                   and 0 in (p.x - edge.position.x, p.y - edge.position.y))
        world.apply(CastAction(unit_id=caster_id, ability_id="confusion", slot_level=slot, target=aim))
        drain(world, world.apply(CastAction(
            unit_id=caster_id, ability_id="confusion", slot_level=slot, target=aim, confirm=True)))
        assert ("confused" in world.game.units[edge.id].conditions) is reached


@pytest.mark.parametrize("spell", ["conjure_minor_elementals", "conjure_woodland_beings"])
def test_higher_slot_is_carried_by_the_emanation(spell):
    for slot in (4, 5):
        world, caster_id, _ = ready(spell, slot)
        cast(world, caster_id, spell, slot)
        assert [a.slot_level for a in world.game.units[caster_id].area_effects] == [slot]


@pytest.mark.parametrize("spell,effect", [
    ("banishment", "banished"), ("charm_monster", "charmed"), ("freedom_of_movement", "freedom_of_movement"),
])
def test_higher_slot_reaches_one_more_creature_from_the_live_picker(spell, effect):
    """Using a Higher-Level Spell Slot, rules/SRD_CC_v5.2.pdf pp. 112, 114, 134."""
    world, caster_id, ally_id = ready(spell, 5)
    if spell == "freedom_of_movement":
        spot = world.game.units[caster_id].position
        taken = {cell for u in world.game.units.values() for cell in u.occupied_cells()}
        ally = world.game.units[ally_id]
        ally.position.x, ally.position.y = next(
            (spot.x + dx, spot.y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            if (spot.x + dx, spot.y + dy) not in taken and world.game.grid.in_bounds(spot.x + dx, spot.y + dy))
        targets = [caster_id, ally_id]
    else:
        targets = [foe.id for foe in foes(world)][:2]
    state = world.apply(CastAction(unit_id=caster_id, ability_id=spell, slot_level=5))
    assert (state.cast_target_limit, state.cast_requires_confirmation) == (2, True)
    cast(world, caster_id, spell, 5, targets=targets)
    assert [effect in world.game.units[t].conditions for t in targets] == [True, True]
    # A level 4 slot still takes exactly one creature.
    world, caster_id, _ = ready(spell)
    assert world.apply(CastAction(unit_id=caster_id, ability_id=spell, slot_level=4)).cast_target_limit == 1


def test_compulsion_never_offers_its_caster():
    world, caster_id, _ = ready("compulsion")
    state = world.apply(CastAction(unit_id=caster_id, ability_id="compulsion", slot_level=4))
    legal = {row.unit_id for row in state.attackable_unit_ids}
    assert legal and caster_id not in legal


# --- Control Water ----------------------------------------------------------

def test_control_water_floods_parts_and_switches_the_mill_water():
    """Control Water, rules/SRD_CC_v5.2.pdf pp. 119-120."""
    world, caster_id, _ = ready("control_water")
    game = world.game
    _, prompts = cast(world, caster_id, "control_water", 4, answers=("flood",))
    assert prompts[0][1] == "flood"
    caster = game.units[caster_id]
    area = next(a for a in caster.area_effects if a.ability_id == "control_water")
    cells = {(t.x, t.y) for t in area.tiles}
    assert cells and cells <= game.water_tiles
    assert cells <= compute_move_layers(game, caster)[2]

    caster = start_turn(world, caster_id)
    slots = caster.spell_slots_4
    row = next(a for a in world.to_state().combat_actions if a.id == "control_water_repeat")
    assert row.enabled, row.reason
    drain(world, world.apply(CastAction(unit_id=caster_id, ability_id="control_water_repeat",
                                        target_id=caster_id, confirm=True)), ("part_water",))
    caster = game.units[caster_id]
    assert caster.spell_slots_4 == slots and not caster.action_available
    others = {cell for u in game.units.values() for cell in u.occupied_cells()}
    assert not (cells - others) & compute_move_layers(game, caster)[2]


def test_control_water_from_exploration_reloads_and_follows_the_party_into_the_fight():
    world, caster_id, _ = learned_world("druid", "control_water")
    # Water in an unvisited room must not be named before the party has seen it.
    assert not [a for a in world.to_state().world.actions if "control_water" in a.id]
    world.visited_locations.add("loc.grain_store")
    actions = {a.id for a in world.to_state().world.actions if "control_water" in a.id}
    prefix = f"spell-w5:control_water:{caster_id}"
    assert actions == {f"{prefix}:cast:flood:loc.grain_store", f"{prefix}:cast:part_water:loc.grain_store"}
    with pytest.raises(ValueError):
        world.do(f"{prefix}:cast:whirlpool:loc.grain_store")
    assert world._resource_units()[caster_id].spell_slots_4 == 1

    world.do(f"{prefix}:cast:part_water:loc.grain_store")
    world.do(f"{prefix}:switch:flood")
    caster = world._resource_units()[caster_id]
    assert (caster.spell_slots_4, caster.concentrating_ability) == (0, "control_water")
    left = caster.concentration_rounds_left

    world = restore(*save(world))
    caster = world._resource_units()[caster_id]
    assert (caster.spell_slots_4, caster.concentration_rounds_left) == (0, left)
    enter_fight(world, caster_id)
    area = next(a for a in world.game.units[caster_id].area_effects if a.ability_id == "control_water")
    assert area.meta["mode"] == "flood" and area.tiles

    world._finish_combat()
    caster = world._resource_units()[caster_id]
    assert caster.concentrating_ability == "control_water" and not caster.area_effects
    world.do(f"{prefix}:end")
    caster = world._resource_units()[caster_id]
    assert not caster.concentrating_ability and "control_water" not in caster.conditions
    assert "control_water" not in world.equipment_state
    restore(*save(world))


def test_control_water_in_exploration_ends_with_its_ten_minutes():
    world, caster_id, _ = learned_world("druid", "control_water")
    world.visited_locations.add("loc.grain_store")
    world.do(f"spell-w5:control_water:{caster_id}:cast:flood:loc.grain_store")
    world._elapse(100)
    assert not world._resource_units()[caster_id].concentrating_ability
    assert not [a for a in world.to_state().world.actions if a.id.endswith(":end") and "control_water" in a.id]
    enter_fight(world, caster_id)
    assert not world.game.units[caster_id].area_effects


# --- exploration ------------------------------------------------------------

EXPLORATION = {
    "arcane_eye": [""], "aura_of_life": [""], "death_ward": [":{ally}"], "faithful_hound": [""],
    "control_water": [":cast:flood:loc.grain_store"],
    "divination": [":paid", ":ask:paid:current_site_omen"],
    "fabricate": [":wooden_bridge"],
    "freedom_of_movement": [":{ally}"],
    "hallucinatory_terrain": [":open", ":cast:swamp"],
    "locate_creature": [":open", ":track:actor.wren"],
    "private_sanctum": [":open", ":full"],
    "secret_chest": [":acquire_components", ""],
    "stone_shape": [":mill_masonry:open_passage"],
}


def test_every_exploration_context_is_walked():
    assert set(EXPLORATION) == {s for s in CLASS_LISTS
                                if ROWS[s]["contexts"]["exploration"]["status"] == "supported"}


@pytest.mark.parametrize("spell", sorted(EXPLORATION))
def test_exploration_cast_costs_one_slot_and_reloads(spell):
    world, caster_id, ally_id = learned_world(first_class(spell), spell)
    world.visited_locations.add("loc.grain_store")
    world.currency = 60_000  # Silver: covers incense, and the chest with its replica.
    record = next(slot.record for slot in world.party_slots if slot.id == caster_id)
    record.carried.append(ItemStack(id="raw_timber", name="Raw Timber", qty=2))
    selection = world._resource_units()[caster_id].spell_selection.model_copy(deep=True)
    for step in EXPLORATION[spell]:
        assert world._resource_units()[caster_id].spell_slots_4 == 1
        world.do(f"spell-w5:{spell}:{caster_id}{step.format(ally=ally_id)}")
        # Internal ids never reach the player.
        shown = [action.label for action in world.to_state().world.actions] + world.log
        assert not [text for text in shown if "loc." in text or "mill_" in text]
    for current in (world, restore(*save(world))):
        caster = current._resource_units()[caster_id]
        assert (caster.spell_slots_4, caster.spell_selection) == (0, selection)
        if ABILITIES[spell].concentration:
            assert caster.concentrating_ability == spell


def test_exploration_freedom_of_movement_shares_a_higher_slot():
    world, caster_id, ally_id = learned_world("druid", "freedom_of_movement", 9)
    units = world._resource_units()
    units[caster_id].spell_slots_4 = 0
    world.do(f"spell-w5:freedom_of_movement:{caster_id}:{ally_id}")
    units = world._resource_units()
    assert units[caster_id].spell_slots_5 == 0
    assert all("freedom_of_movement" in units[i].conditions for i in (caster_id, ally_id))
