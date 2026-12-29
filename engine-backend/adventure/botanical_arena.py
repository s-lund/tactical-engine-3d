"""Real GameSession construction from exact botanical blocks and geometry.

Awakened Tree p257, Giant Spider pp350–351 and Creature Size/Space p16,
rules/SRD_CC_v5.2.pdf; see NOTICE. Construction spends no gameplay RNG,
grants no items/rewards and is not complete AI/Web/climb runtime admission.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
import random

import gear
from adventure import candidate_v6 as c
from adventure.botanical_geometry import BotanicalArenaContext, footprint_cells, stand_height
from adventure.candidate_v6_validation import geometry_issues
from adventure.composition_current import Program
from adventure.district_state import State
from adventure.resources import arena_copy
from consumables import ConsumableStock
from deployment import deployment_origin, deployment_tiles, party_spawn_slots
from game import GameSession
from models import Unit, Vec2, Vec3
from srd.carried_light import projection
from srd.monsters_v6 import V6_KINDS, apply_v6_block, resolve


def _active_encounter(program: Program, state: State) -> c.Encounter:
    if (not isinstance(program, Program) or state.package_id != program.id
            or state.mode != 'combat' or not state.active_encounter):
        raise ValueError('botanical_active_encounter_required')
    encounter = next((row for row in program.encounters if row.id == state.active_encounter), None)
    if (not isinstance(encounter, c.Encounter)
            or state.encounters.get(encounter.id) != 'unresolved'
            or state.location not in {encounter.location, *encounter.noise_locations}):
        raise ValueError('botanical_unresolved_v6_encounter_required')
    owner = program.owner.get(encounter.id)
    package = next((row for row in program.packages if row.id == owner), None)
    if package is None or not isinstance(package.ir, c.Candidate):
        raise ValueError('botanical_v6_owner_required')
    return encounter


def _party_placements(encounter: c.Encounter, units: list[Unit]):
    origin = deployment_origin(encounter.width, encounter.height,
                               encounter.deployment, encounter.approach)
    zone = deployment_tiles(origin)
    slots = party_spawn_slots(origin, encounter.deployment, encounter.approach)
    placed, occupied = [], set()
    for unit, (preferred, facing) in zip(units, slots, strict=False):
        tile = None
        for x, y in [preferred, *sorted(zone - {preferred})]:
            position = Vec2(x=x, y=y)
            cells = footprint_cells(unit, position)
            if not cells <= zone or cells & occupied:
                continue
            stand_height(encounter.geometry, unit, position)
            tile = position
            occupied |= cells
            break
        if tile is None:
            raise ValueError('botanical_party_does_not_fit_deployment')
        placed.append((unit, tile, facing))
    return placed


def build_botanical_arena(program: Program, state: State, rng: random.Random,
                          text_lookup: Callable[[str], str], *, work=None) -> GameSession:
    """Build a disposable arena only after actual owner/support/deployment checks.

    The caller owns publication, Initiative, clocks, resources, aftermath and
    registered runtime admission. Solid walls stay blocked_cells in context,
    never shafts or fabricated scenery actors. Shared consumers must use them.
    """
    encounter = _active_encounter(program, state)
    issues = geometry_issues(encounter)
    if issues:
        raise ValueError('botanical_geometry_invalid: ' + '; '.join(issues))
    party = state.party
    if not 1 <= len(party.units) <= 4 or set(party.units) != set(party.records):
        raise ValueError('botanical_matching_party_required')
    if not any(unit.hp > 0 and not unit.dead for unit in party.units.values()):
        raise ValueError('botanical_conscious_hero_required')
    if any(key != unit.id or unit.controller != 'player' or party.records[key].id != key
           for key, unit in party.units.items()):
        raise ValueError('botanical_party_identity')
    actor_ids = {row.actor for row in encounter.combatants}
    if set(party.units) & actor_ids:
        raise ValueError('botanical_party_actor_identity_collision')
    owner = program.owner[encounter.id]
    actors = {row.id: row for row in program.actors}
    transferred = None
    if work is not None and (work.state is not state or work.rng is not rng):
        raise ValueError('native_scene_actual_arena_builder_work_required')
    measured = any(scene.location == state.location for scene in program.measured_scenes)
    if work is not None and measured:
        from adventure.botanical_scene_positions import native_combat_resources
        transferred = {unit.id: unit for unit in native_combat_resources(program, work)}
        if set(transferred) != actor_ids:
            raise ValueError('native_scene_complete_transferred_combatants_required')
    enemies = []
    for spec in encounter.combatants:
        if transferred is not None:
            unit = transferred[spec.actor]
            stand_height(encounter.geometry, unit)
            enemies.append(unit)
            continue
        if (state.actor_outcomes.get(spec.actor) != 'alive' or spec.actor not in actors
                or program.owner.get(spec.actor) != owner):
            raise ValueError('botanical_alive_owned_actor_required')
        if not isinstance(spec.creature, c.v1.ExactCreature):
            raise ValueError('botanical_exact_reference_required')
        block = resolve(spec.creature.srd_ref)
        if spec.recoverable_gear:
            raise ValueError('botanical_natural_attacks_are_not_loot')
        name = actors[spec.actor].name
        unit = Unit(id=spec.actor, name=text_lookup(name.text_id) if name else block.srd_ref,
            kind=V6_KINDS[block.srd_ref], controller='ai',
            position=Vec3(x=spec.x, y=spec.y, z=0), facing=spec.facing)
        apply_v6_block(unit, block, second_language=spec.second_language)
        stand_height(encounter.geometry, unit)
        enemies.append(unit)
    placements = _party_placements(encounter, list(party.units.values()))
    # The actual constructor's discarded sandbox uses a private RNG. Authored
    # construction/deployment cannot consume the campaign's gameplay rolls.
    game = GameSession(random.Random(0))
    game.reset_arena(encounter.width, encounter.height)
    game.ai_policy = "tactical"
    game.rng = rng
    game.campaign_round_origin = state.elapsed_rounds
    game.grid = replace(game.grid, heights=tuple(sorted(
        (row.x, row.y, row.height_feet) for row in encounter.geometry.surfaces)))
    game.botanical_context = BotanicalArenaContext(encounter_id=encounter.id,
        location=state.location, geometry=encounter.geometry)
    records = [row.model_copy(deep=True) for row in party.records.values()]
    record_by_id = {row.id: row for row in records}
    for saved, position, facing in placements:
        placement = saved.model_copy(update={
            'position': Vec3(x=position.x, y=position.y, z=0), 'facing': facing})
        unit = arena_copy(saved, placement)
        record = record_by_id[unit.id]
        if not unit.wild_shape_backup:
            gear.apply_stats(record, unit, record)
        unit.carried_light = projection(record)
        unit.species_id = record.species_id
        from adventure.wand_campaign import project_wand_to_unit
        project_wand_to_unit(record, unit)
        game.units[unit.id] = unit
    game.units.update({unit.id: unit for unit in enemies})
    game.consumable_stock = ConsumableStock({}, records)
    game._refresh_consumables()
    game.clear_combat_log()
    game.arena_encounter_id = encounter.id
    # Keep the real arena available for a legal landing when exploration has
    # no position frame. Fly retains its paid source and remaining duration.
    game.mark_arena_started(land_before_aftermath=not measured)
    game.begin_deployment(encounter=encounter.deployment, approach=encounter.approach)
    game._spawn_party_familiars()
    game._spawn_party_steeds()
    for unit in game.units.values():
        stand_height(encounter.geometry, unit)
    return game
