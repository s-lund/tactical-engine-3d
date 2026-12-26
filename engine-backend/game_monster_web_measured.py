"""Measured native Web admission; Giant Spider pp350–351, SRD_CC_v5.2.pdf.

See NOTICE. The existing native Action, save, recharge, HP owner and transaction
remain authoritative. This module derives geometry from actual owner objects;
it grants neither flight nor Spell Web escape, expiration, depth or burning.
"""
from __future__ import annotations

from adventure.botanical_flight import FlightBody, _context, _support
from adventure.botanical_runtime_bodies import _runtime_body as _body
from adventure.district_state import MonsterWebState, WebContactCell
from models import Unit
from srd.feature_rules import incapacitated
from srd.monsters_v6 import GIANT_SPIDER, block_for


def _facts(game, *, _validated_objects=None):
    """Use the real initialized owner and unchanged measured body primitives."""
    from adventure.botanical_navigation import _arena_geometry_equal
    from game import GameSession
    from game_monster_web import MonsterWebObject

    if not isinstance(game, GameSession):
        raise ValueError('native_web_measured_actual_game_required')
    owner = game._native_web_context()
    arena = game.botanical_context
    context = _context(game)
    from game_botanical_scene_elapsed import require_native_timer, native_timer_location
    detached = require_native_timer(game)
    location = native_timer_location(game, owner.state)
    if detached is not None and (detached.program is not owner.program
            or detached.state is not owner.state or detached.encounter_id != owner.encounter):
        raise ValueError('native_web_measured_actual_timer_binding_required')
    encounter = next((e for e in owner.program.encounters if e.id == owner.encounter), None)
    if (encounter is None or owner.state.package_id != owner.program.id
            or game.arena_encounter_id != owner.encounter
            or location not in {encounter.location, *encounter.noise_locations}
            or arena.location != location or not _arena_geometry_equal(arena.geometry, encounter.geometry)
            or owner.program.owner.get(arena.location) != owner.program.owner.get(encounter.id)
            or owner.state.mode not in {'combat', 'explore'}
            or (detached is None and owner.state.mode == 'combat' and
                (owner.state.active_encounter != owner.encounter
                 or owner.state.encounters.get(owner.encounter) != 'unresolved'))
            or (detached is None and not set(owner.state.party.units) <= game.units.keys())):
        raise ValueError('native_web_measured_actual_local_geometry_required')
    if any(not isinstance(unit, Unit) or key != unit.id
           for key, unit in game.units.items()):
        raise ValueError('native_web_measured_roster_identity')
    declarations = {row.actor: row for row in encounter.combatants}
    bodies = {}
    for unit in game.units.values():
        if unit.controller == 'scenery':
            from game_authored_object_measured import _projection_type, validate_measured_object_projection
            if type(unit) is _projection_type():
                if _validated_objects is None or unit.id not in _validated_objects:
                    validate_measured_object_projection(game, unit)
                continue  # Object body is not a Web recipient or creature.
            if not isinstance(unit, MonsterWebObject):
                raise ValueError('native_web_measured_scenery_geometry_not_released')
            continue
        if unit.position.z != 0:
            raise ValueError('native_web_measured_ground_position_sentinel_required')
        if unit.controller == 'player':
            if unit.id not in owner.state.party.units:
                from game_district_summons import is_arena_summon, validate_arena_summon
                if is_arena_summon(unit):
                    validate_arena_summon(unit, owner.state.party.units)
                else:
                    raise ValueError('native_web_measured_actual_party_recipient_required')
        else:
            declared = declarations.get(unit.id)
            block = block_for(unit)
            if (declared is None or block is None
                    or getattr(declared.creature, 'srd_ref', None) != block.srd_ref
                    or owner.program.owner.get(unit.id) != owner.program.owner.get(encounter.id)):
                raise ValueError('native_web_measured_actual_creature_owner_required')
        bodies[unit.id] = _body(game, context, unit)
    return owner, context, bodies


def measured_native_geometry(game):
    """Validate actual measured geometry without rebuilding a damaged roster.

    Called by the proposed native geometry dispatch. Contact equality is checked
    on binding by existing reconciliation and before action by retained admission.
    Real movement refresh can derive new contacts before projection reconciliation.
    """
    _, context, bodies = _facts(game)
    return context, tuple(bodies.values())


def measured_native_cells(game, target: Unit, *, _facts_tuple=None) -> list[WebContactCell]:
    _, _, bodies = _facts(game) if _facts_tuple is None else _facts_tuple
    if game.units.get(target.id) is not target or target.id not in bodies:
        raise ValueError('native_web_measured_actual_contact_body_required')
    feet = bodies[target.id].foot_feet
    return [WebContactCell(x=x, y=y, height_feet=feet)
            for x, y in sorted(target.occupied_cells())]


def measured_native_sight_points(game, target: Unit):
    """G1 observer policy: exactly+5 feet, never the body's top or size."""
    from los import tile_samples
    return tuple((x*5, y*5, cell.height_feet + 5)
                 for cell in measured_native_cells(game, target)
                 for x, y in tile_samples((cell.x, cell.y)))


def measured_native_distance(game, actor: Unit, target: Unit, *, _facts_tuple=None) -> int:
    """Actual full-footprint max-axis XYZ metric; no XY flattening."""
    facts = _facts(game) if _facts_tuple is None else _facts_tuple
    a = measured_native_cells(game, actor, _facts_tuple=facts)
    b = measured_native_cells(game, target, _facts_tuple=facts)
    return min(max(5*abs(x.x-y.x), 5*abs(x.y-y.y), abs(x.height_feet-y.height_feet))
               for x in a for y in b)


def _actual_row(game, key: str, *, _facts_tuple=None):
    owner, context, bodies = _facts(game) if _facts_tuple is None else _facts_tuple
    row = game._native_web_row(key)
    if not isinstance(row, MonsterWebState):
        raise ValueError('native_web_measured_actual_record_required')
    # Validation is a read-only shape check, never a replacement durable owner.
    MonsterWebState.model_validate(row.model_dump())
    source = game.units.get(row.owner_actor)
    target = game.units.get(row.target_hero)
    if (source is None or block_for(source) is not GIANT_SPIDER
            or source.kind != 'giant_spider_natural' or source.controller != 'ai'
            or target is None or target.controller != 'player'
            or target.id not in owner.state.party.units):
        raise ValueError('native_web_measured_actual_record_provenance_required')
    actual = {(cell.x, cell.y, cell.height_feet) for cell in row.contact_cells}
    heights = {height for _, _, height in actual}
    xs, ys = {x for x, _, _ in actual}, {y for _, y, _ in actual}
    if (not actual or len(actual) != len(row.contact_cells) or len(heights) != 1
            or max(xs)-min(xs)+1 != target.footprint_w
            or max(ys)-min(ys)+1 != target.footprint_h
            or {(x, y) for x, y, _ in actual} !=
                {(x, y) for x in range(min(xs), max(xs)+1)
                 for y in range(min(ys), max(ys)+1)}):
        raise ValueError('native_web_measured_full_contact_required')
    feet = heights.pop()
    body = bodies[target.id]
    contact_body = FlightBody(key, min(xs), min(ys), target.footprint_w,
        target.footprint_h, feet, body.body_feet, 'scenery', target.size, False)
    support = _support(context, contact_body, contact_body.x, contact_body.y)
    if (feet < support or feet % 5
            or (context.ceiling_feet is not None and feet + body.body_feet > context.ceiling_feet)):
        raise ValueError('native_web_measured_invalid_contact_height')
    if row.hp and actual != {(x, y, body.foot_feet) for x, y in target.occupied_cells()}:
        raise ValueError('native_web_measured_actual_live_contact_required')
    # A destroyed row retains its destruction-site contacts; moving the released
    # hero later cannot rewrite that tombstone or turn it into a solid body.
    return row, support


def _projection_for_row(key: str, row: MonsterWebState, support: int):
    from game_monster_web import _projection

    unit = _projection(key, row)
    feet = row.contact_cells[0].height_feet
    # These existing fields encode the object's physical projection. They grant
    # no Fly source, speed, action or movement permission to the native object.
    if feet > support:
        unit.movement_mode, unit.flight_altitude_feet = 'flight', feet
    return unit


def measured_native_projection(game, key: str, row: MonsterWebState, *, _facts_tuple=None):
    """Derive one disposable projection with actual absolute object height."""
    actual, support = _actual_row(game, key, _facts_tuple=_facts_tuple)
    if actual is not row:
        raise ValueError('native_web_measured_actual_row_identity_required')
    return _projection_for_row(key, row, support)


_NATIVE_PROJECTION_FIELDS = (
    'kind', 'controller', 'creature_type', 'position', 'footprint_w',
    'footprint_h', 'hp', 'hp_max', 'armor_class', 'damage_immunities',
    'damage_vulnerabilities', 'damage_resistances', 'cover_degree',
    'object_damageable', 'object_magical', 'object_unsecured',
    'object_flammable', 'object_burning', 'movement_mode', 'flight_altitude_feet',
    'dead', 'speed_feet', 'movement_max', 'movement_remaining', 'action_available',
    'bonus_available', 'reaction_available', 'recoverable_gear',
)


def validate_measured_native_projection(game, unit: Unit, *, _facts_tuple=None, _row_support=None) -> None:
    """Validate live and pending-HP0 projections before excluding non-solids."""
    from game_monster_web import MonsterWebObject

    if not isinstance(unit, MonsterWebObject) or game.units.get(unit.id) is not unit:
        raise ValueError('native_web_measured_actual_projection_required')
    if _row_support is None:
        row, support = _actual_row(game, unit.id, _facts_tuple=_facts_tuple)
    else:
        row, support = _row_support
    expected = _projection_for_row(unit.id, row, support)
    if any(getattr(unit, field) != getattr(expected, field) for field in _NATIVE_PROJECTION_FIELDS):
        raise ValueError('native_web_measured_stale_projection')


def validate_measured_native_records(game, *, _facts_tuple=None, _validated_objects=None) -> None:
    """Fail before spending on corrupt existing contact/source projections."""
    from game_monster_web import MonsterWebObject
    from game_botanical_creatures import is_web_walker

    facts = _facts(game, _validated_objects=_validated_objects) if _facts_tuple is None else _facts_tuple
    rows = dict(game._native_web_rows())
    for key, row in rows.items():
        actual, support = _actual_row(game, key, _facts_tuple=facts)
        target = game.units[row.target_hero]
        effects = [effect for effect in target.status_sources
                   if effect.get('spell') == 'monster_web' and effect.get('source') == key]
        required = bool(row.hp and not is_web_walker(target)
                        and 'restrained' not in target.condition_immunities)
        expected = dict(spell='monster_web', source=key, side='ai',
                        conditions=['restrained'], rounds=0, dc=GIANT_SPIDER.web.save_dc)
        if effects != ([expected] if required else []):
            raise ValueError('native_web_measured_actual_status_projection_required')
        projection = game.units.get(key)
        if row.hp and projection is None:
            raise ValueError('native_web_measured_live_projection_required')
        if projection is not None:
            validate_measured_native_projection(game, projection, _facts_tuple=facts, _row_support=(actual, support))
    for unit in game.units.values():
        if isinstance(unit, MonsterWebObject) and unit.id not in rows:
            raise ValueError('native_web_measured_dangling_projection')


def measured_native_target_legal(game, actor: Unit, target: Unit) -> bool:
    """Existing bounded AI policy, with genuine measured range/sight/energy.

    Downed/immunity exclusions remain AI choices, not printed target bans. Real
    public native resolution rechecks this function before Action/use/save RNG.
    Root installs its measured sight helpers through the reviewed shared joins.
    """
    from game_monster_web import monster_web_available

    facts = _facts(game)
    owner = facts[0]
    validate_measured_native_records(game, _facts_tuple=facts)
    encounter = next(e for e in owner.program.encounters if e.id == owner.encounter)
    if (game.units.get(actor.id) is not actor or block_for(actor) is not GIANT_SPIDER
            or actor.kind != 'giant_spider_natural'
            or actor.id not in {c.actor for c in encounter.combatants
                               if getattr(c.creature, 'srd_ref', None) == GIANT_SPIDER.srd_ref}
            or owner.program.owner.get(actor.id) != owner.program.owner.get(encounter.id)
            or owner.state.actor_outcomes.get(actor.id) != 'alive'
            or owner.state.mode != 'combat' or actor.dead or actor.hp <= 0
            or incapacitated(actor) or not monster_web_available(actor)
            or game.units.get(target.id) is not target
            or target.id not in owner.state.party.units or target.controller != 'player'
            or target.dead or target.hp <= 0 or 'restrained' in target.condition_immunities):
        return False
    if measured_native_distance(game, actor, target, _facts_tuple=facts) > GIANT_SPIDER.web.range_feet:
        return False
    try:
        from adventure.botanical_sight import clear_path, measured_cover
    except ImportError as error:
        raise ValueError('native_web_measured_sight_consumer_not_installed') from error
    from srd.hide import observer_can_see

    roster = game.units.values()  # Actual Unit references, never a replacement roster.
    return (observer_can_see(actor, target, roster, botanical_context=game.botanical_context)
            and measured_cover(game.botanical_context, actor, target, game.units.values()) != 'total'
            and clear_path(game.botanical_context, actor, target, game.units.values()))
