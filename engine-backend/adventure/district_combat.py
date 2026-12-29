"""Candidate arenas using the existing combat engine, without fixture policy.

No rewards or entry triggers live here. SRD-derived sheets and durable-resource
helpers retain their existing rules/NOTICE provenance; the bandit variant is the
reviewed adaptation of Monsters → Bandits, rules/SRD_CC_v5.2.pdf, not PDF Bandit.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable
import random

import gear
from adventure.candidate import Candidate, Encounter, ExactCreature
from adventure.candidate_validation import CREATURE_VARIANTS
from adventure.district_state import State
from adventure.resources import arena_copy, durable_copy, stand_outside_combat
from adventure.srd_ref import resolve_creature
from consumables import ConsumableStock
from deployment import deployment_origin, party_spawn_slots
from game import GameSession
from models import Unit, Vec3
from srd.carried_light import projection
from srd.monsters import BLOCKS, apply_block
from srd.monsters_v5 import V5_BLOCKS, V5_KINDS, apply_v5_block
from srd.sheets import SHEETS, apply_sheet


def _encounter(ir: Candidate, state: State) -> Encounter:
    if state.package_id != ir.id or state.mode != 'combat' or not state.active_encounter:
        raise ValueError('No active district encounter.')
    encounter = next((e for e in ir.encounters if e.id == state.active_encounter), None)
    if encounter is None or state.encounters.get(encounter.id) != 'unresolved':
        raise ValueError('The district encounter is not unresolved.')
    if state.location not in {encounter.location, *getattr(encounter, 'noise_locations', ())}:
        raise ValueError('The encounter is not at the current location.')
    return encounter


def exact_blocks(ir, encounter) -> bool:
    """Candidate v2 declares exact SRD stat blocks; v1 keeps its reviewed sheets."""
    from adventure.composition import is_v2
    owner = getattr(ir, 'owner', {}).get(encounter.id)
    package = next((p for p in getattr(ir, 'packages', []) if p.id == owner), None)
    return package is not None and is_v2(package.ir)


def build_arena(ir: Candidate, state: State, rng: random.Random,
                text_lookup: Callable[[str], str], *, work=None) -> GameSession:
    """Build only an explicitly started encounter; retain the portable party.

    Construction and deployment spend no gameplay RNG, heal no hero and grant no
    rewards. The caller owns transaction publication, combat clock/light ticking,
    and explicit checkpoint recovery. Consumables use isolated record copies and
    are reconciled by collect_aftermath, never fresh starting equipment.
    """
    encounter = _encounter(ir, state)
    from adventure.candidate_v6 import Encounter as BotanicalEncounter
    if isinstance(encounter, BotanicalEncounter):
        from adventure.botanical_arena import build_botanical_arena
        return build_botanical_arena(ir, state, rng, text_lookup, work=work)
    party = state.party
    if not 1 <= len(party.units) <= 4 or set(party.units) != set(party.records):
        raise ValueError('A district party needs matching portable heroes and records.')
    if not any(u.hp > 0 and not u.dead for u in party.units.values()):
        raise ValueError('A conscious hero is required to enter combat.')
    if any(uid != u.id or u.controller != 'player' or party.records[uid].id != uid
           for uid, u in party.units.items()):
        raise ValueError('Portable party identities do not match.')
    actors = {a.id: a for a in ir.actors}
    if set(party.units) & {c.actor for c in encounter.combatants}:
        raise ValueError('Party and actor identities must be distinct.')
    # GameSession's constructor builds its sandbox. Use a private RNG for that
    # discarded setup, so entering an authored arena cannot consume hidden rolls.
    game = GameSession(random.Random(0))
    game.reset_arena(encounter.width, encounter.height)
    game.ai_policy = "tactical"
    game.rng = rng
    game.campaign_round_origin = state.elapsed_rounds
    origin = deployment_origin(encounter.width, encounter.height,
                               encounter.deployment, encounter.approach)
    slots = party_spawn_slots(origin, encounter.deployment, encounter.approach)
    records = [r.model_copy(deep=True) for r in party.records.values()]
    record_by_id = {r.id: r for r in records}
    for saved, (tile, facing) in zip(party.units.values(), slots):
        placement = saved.model_copy(update={'position': Vec3(x=tile[0], y=tile[1], z=0),
                                             'facing': facing})
        unit = arena_copy(saved, placement)
        record = record_by_id[unit.id]
        # Gear updates only gear-derived fields, preserving spent resources.
        if not unit.wild_shape_backup:
            gear.apply_stats(record, unit, record)
        unit.carried_light = projection(record)
        unit.species_id = record.species_id  # arena-only; Ghoul Claw spares elves
        from adventure.wand_campaign import project_wand_to_unit
        project_wand_to_unit(record, unit)
        game.units[unit.id] = unit
    exact = exact_blocks(ir, encounter)
    for spec in encounter.combatants:
        if state.actor_outcomes.get(spec.actor) != 'alive':
            raise ValueError('An encounter actor is no longer alive.')
        # Candidate v5 (BM20): exact Specter/Wight blocks; Borders & Legacy L5+ exact
        # SRD 5.2 blocks use documented synced stand-in kinds where art is quota-paused.
        from srd.creatures_borders import BORDERS_BLOCKS, BORDERS_STANDIN_KINDS, apply_borders_block
        from srd.creatures_legacy import LEGACY_BLOCKS, LEGACY_STANDIN_KINDS, apply_legacy_block
        v5 = exact and isinstance(spec.creature, ExactCreature) and spec.creature.srd_ref in V5_BLOCKS
        is_borders = (
            exact
            and isinstance(spec.creature, ExactCreature)
            and spec.creature.srd_ref in BORDERS_BLOCKS
            and spec.creature.srd_ref not in BLOCKS
            and not v5
        )
        is_legacy = (
            exact
            and isinstance(spec.creature, ExactCreature)
            and spec.creature.srd_ref in LEGACY_BLOCKS
            and spec.creature.srd_ref not in BLOCKS
            and not v5
            and not is_borders
        )
        kind = (V5_KINDS[spec.creature.srd_ref] if v5 else
                BORDERS_STANDIN_KINDS[spec.creature.srd_ref] if is_borders else
                LEGACY_STANDIN_KINDS[spec.creature.srd_ref] if is_legacy else
                resolve_creature(spec.creature.srd_ref) if isinstance(spec.creature, ExactCreature)
                else CREATURE_VARIANTS[spec.creature.variant]['kind'])
        named = actors[spec.actor].name
        # A v5/L5+ kind without a frozen sandbox sheet (the Wight/Troll/Darkheart) starts from a
        # neutral sheet that its exact block then replaces field by field.
        base = 'zombie' if (v5 or is_borders or is_legacy) and kind not in SHEETS else kind
        unit = apply_sheet(Unit(id=spec.actor, name=text_lookup(named.text_id) if named else spec.creature.srd_ref,
                                kind=base, controller='ai',
                                position=Vec3(x=spec.x, y=spec.y, z=0), facing=spec.facing))
        if v5:
            apply_v5_block(unit, V5_BLOCKS[spec.creature.srd_ref])
            unit.kind = kind
        elif is_borders:
            apply_borders_block(unit, BORDERS_BLOCKS[spec.creature.srd_ref])
            unit.kind = kind
        elif is_legacy:
            apply_legacy_block(unit, LEGACY_BLOCKS[spec.creature.srd_ref])
            unit.kind = kind
        elif exact and isinstance(spec.creature, ExactCreature):
            apply_block(unit, BLOCKS[spec.creature.srd_ref])
        unit.recoverable_gear = list(spec.recoverable_gear)
        game.units[unit.id] = unit
    game.consumable_stock = ConsumableStock({}, records)
    game._refresh_consumables()
    game.clear_combat_log()
    game.arena_encounter_id = encounter.id
    game.mark_arena_started()
    pending_approach = state.k3_travel.pending_approach
    approach_dir = (
        pending_approach.approach_direction
        if pending_approach is not None and pending_approach.encounter_id == encounter.id
        else encounter.approach
    )
    game.begin_deployment(encounter=encounter.deployment, approach=approach_dir)
    if pending_approach is not None and pending_approach.encounter_id == encounter.id:
        if pending_approach.party_surprised:
            game.surprised_unit_ids |= set(state.party.units)
        if pending_approach.enemy_surprised:
            enemy_ids = {u.id for u in game.units.values() if u.controller == 'ai'}
            game.surprised_unit_ids |= enemy_ids
        state.k3_travel.pending_approach = None
    game._spawn_party_familiars()
    game._spawn_party_steeds()
    from adventure.district_w4 import alarm_active_at
    alarm = alarm_active_at(state, state.location)
    if alarm is not None:
        player_ids = set(state.party.units)
        if game.surprised_unit_ids & player_ids:
            game.surprised_unit_ids -= player_ids
            game._push_log(
                'spell',
                actor='Alarm',
                text=f"{str(alarm.get('mode', 'mental')).title()} Alarm alerts the party in time — no hero is Surprised!",
            )
    from adventure import district_w5_spells
    district_w5_spells.prepare_combat_arena(ir, state, game, encounter)
    return game


def resolved(game: GameSession) -> bool:
    """A settled terminal engine result, including defeat, never a success flag.

    Downed heroes still taking death saves are unfinished. A completed battle
    must also drain playback and decisions before portable state is collected.
    """
    if (not game.arena_encounter_id or not game.combat_over or game.deployment_pending
            or game._pending is not None or game._playback_queue
            or game.pending_decision is not None or game._decision_queue):
        return False
    from game_district_summons import is_arena_summon
    heroes = [u for u in game.units.values() if u.controller == 'player' and not is_arena_summon(u)]
    if not heroes:
        return False
    if game.combat_wiped:
        return all(u.dead for u in heroes)
    return (any(u.hp > 0 and not u.dead for u in heroes)
            and all(u.surrendered for u in game._living('ai')))


def refresh_equipment(state: State, game: GameSession) -> None:
    """Reproject portable equipment after clock-driven torch exhaustion.

    The clock owner expires fuel/consumes the torch first. This does not tick
    statuses, spend RNG, refill resources or replace the arena's spent stash.
    """
    from game_c5_fear import reconcile_held_records
    reconcile_held_records(game, state.party.records)
    for uid, record in state.party.records.items():
        unit = game.units.get(uid)
        if unit is None:
            continue
        if not unit.wild_shape_backup:
            gear.apply_stats(record, unit, record)
        unit.carried_light = projection(record)


def collect_aftermath(ir: Candidate, state: State, game: GameSession, *, work=None) -> None:
    """Collect actual results, leaving resolution effects/reward to the caller.

    Defeat persists lost resources and sets mode='defeated'; it never resolves
    the encounter, unlocks progress, salvages gear or resurrects anyone. Success
    sets mode='explore'. The interpreter must atomically run its declared combat
    callback and clear active_encounter after this function, and only on success.
    """
    encounter = _encounter(ir, state)
    if game.arena_encounter_id != encounter.id or not resolved(game):
        raise ValueError('Wait for the active encounter and all playback to resolve.')
    measured = any(row.location == state.location
                   for row in getattr(ir, 'measured_scenes', ()))
    if measured:
        from adventure.district import Work
        if (not isinstance(work, Work) or work.state is not state
                or work.game is not game or work.rng is not game.rng):
            raise ValueError('scene_aftermath_actual_work_capture_consumer_required')
    from adventure import district_w5_spells
    district_w5_spells.collect_combat_aftermath(ir, state, game, encounter)
    expected = set(state.party.units) | {c.actor for c in encounter.combatants}
    if not expected <= game.units.keys():
        raise ValueError('The resolved arena is missing declared combatants.')
    if getattr(game, '_monster_web_context', None) is not None:
        game.capture_monster_web_aftermath()
    party_ids = set(state.party.units)
    # Match the existing world boundary cleanup: arena targets/terrain do not
    # travel, but durable conditions, HP, slots and feature spending do.
    from srd.status import remove_status
    for unit in game.units.values():
        if unit.area_effects or unit.id not in party_ids:
            game._end_concentration(unit.id)
        elif unit.concentration_target_ids:
            unit.concentration_target_ids = [i for i in unit.concentration_target_ids if i in party_ids]
            if not unit.concentration_target_ids:
                game._end_concentration(unit.id)
        remove_status(unit, spell='grapple')
        unit.dragging = False
        unit.mastery_marks = []
        unit.mastery_used = []
        if unit.id in party_ids:
            for condition in ('dodge', 'disengage'):
                unit.conditions = [c for c in unit.conditions if c != condition]
                unit.timed_conditions.pop(condition, None)
            unit.guiding_bolt_advantage_sides = 0
            stand_outside_combat(unit)  # Toppled or revived heroes stand once combat ends.
    from game_c5_fear import reconcile_held_records
    reconcile_held_records(game, state.party.records)
    for uid in party_ids:
        unit = game.units[uid]
        record = state.party.records[uid]
        record.hp, record.hp_max = unit.hp, unit.hp_max
        record.hp_max_reduction = unit.hp_max_reduction  # BM20 drain survives the fight.
        from adventure.wand_campaign import reconcile_wand_from_unit
        reconcile_wand_from_unit(record, unit)
        if game.consumable_stock is not None and uid in game.consumable_stock.characters:
            # Copy only stash: clock/services may already have advanced the
            # authoritative record's light fuel while combat was running.
            record.stash = [i.model_copy(deep=True) for i in game.consumable_stock.characters[uid].stash]
    loot: Counter[str] = Counter()
    for spec in encounter.combatants:
        unit = game.units[spec.actor]
        state.actor_outcomes[spec.actor] = ('dead' if unit.dead else
            'unconscious' if unit.hp <= 0 or 'unconscious' in unit.conditions else 'alive')
        if unit.dead:
            loot.update(spec.recoverable_gear)
    from game_district_summons import retire_arena_summons
    retire_arena_summons(game)
    spatial = native = None
    if measured:
        from adventure.botanical_scene_positions import (capture_scene_positions,
            capture_native_scene_receipt)
        context = game.botanical_context
        # Genuine cleanup and outcomes above are complete. The same actual
        # combat Game remains registered until BOTH captures have validated.
        spatial = capture_scene_positions(ir, work, game, location=state.location,
            encounter_id=encounter.id, geometry=context.geometry)
        native = capture_native_scene_receipt(ir, work, game)
        state.scene_positions[spatial.location] = spatial
        state.native_scene_receipts[native.location] = native
    # Preserve the active native owner's portable aliases through both captures.
    # The canonical adoption below validates and retires their replacement.
    for uid in party_ids:
        state.party.units[uid] = durable_copy(game.units[uid])
    from game_botanical_scene_elapsed import adopt_native_combat_aftermath
    adopt_native_combat_aftermath(ir, work, game, spatial, native)
    state.mode = 'defeated' if game.combat_wiped else 'explore'
    if state.mode == 'explore':
        # Assignment is idempotent; never add equipment a second time.
        state.salvage[encounter.id] = dict(loot)
