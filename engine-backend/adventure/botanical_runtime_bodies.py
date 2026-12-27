"""Actual creature bodies for released runtime consumers in a mixed roster.

The original geometry frames stay frozen. Native Web is a validated non-solid
object projection, not a hero or a creature support surface. Unknown scenery
requires its own declared physical geometry before measured movement admission.
"""
from adventure.botanical_flight import (BotanicalFallPlan, FlightWaypoint,
    FlightBody, _body, _cells, _context, _hero_body_height, _overlap, _support,
    _QUARTET)
from consumables import ConsumableStock
from models import CharacterRecord, Unit
from srd.feature_rules import incapacitated


def measured_room_party_supported(state) -> bool:
    """True iff every hero in `state.party` satisfies the measured room-map body contract."""
    from adventure.progression import LEVEL_FIVE_SUBCLASSES

    units = getattr(getattr(state, 'party', None), 'units', None)
    records = getattr(getattr(state, 'party', None), 'records', None)
    if not isinstance(units, dict) or not isinstance(records, dict):
        return False
    if not 1 <= len(units) <= 4 or set(units) != set(records):
        return False
    for uid, unit in units.items():
        record = records.get(uid)
        if not isinstance(record, CharacterRecord) or record.id != uid:
            return False
        if (
            unit.kind != record.kind
            or unit.class_kit != record.class_id
            or unit.class_level != record.class_level
            or unit.subclass != record.subclass
            or unit.controller != 'player'
            or unit.size != record.size
            or unit.wild_shape_backup
            or getattr(unit, 'stat_block', '')
            or getattr(unit, 'species_id', '') not in ('', record.species_id)
            or unit.footprint_w != 1
            or unit.footprint_h != 1
        ):
            return False
        if record.class_id in _QUARTET and record.class_level not in (1, 2):
            if unit.subclass != _QUARTET[record.class_id] or not 3 <= unit.class_level <= 5:
                return False
            continue
        expected_subclass = '' if record.class_level in (1, 2) else LEVEL_FIVE_SUBCLASSES.get(record.class_id)
        if (
            record.class_id not in LEVEL_FIVE_SUBCLASSES
            or expected_subclass is None
            or record.subclass != expected_subclass
            or not 1 <= record.class_level <= 5
        ):
            return False
        if record.class_level in (1, 2) and unit.movement_mode != 'ground':
            return False
    return True


def _runtime_hero_body_height(game, unit):
    """Retain real lower-level and all-ten-class heroes alongside frozen flight.

    Five-foot hero bodies are the reviewed authored geometry choice. The
    original L3–5 quartet flight preparation frame in botanical_flight.py
    remains frozen; this runtime seam also admits L1–L5 supported ten-class
    heroes under the same strict record-identity and body checks.
    """
    from adventure.progression import LEVEL_FIVE_SUBCLASSES

    stock = game.consumable_stock
    record = stock.characters.get(unit.id) if isinstance(stock, ConsumableStock) else None
    if not isinstance(record, CharacterRecord):
        return _hero_body_height(game, unit)
    if record.class_id in _QUARTET and record.class_level not in (1, 2):
        return _hero_body_height(game, unit)
    expected_subclass = '' if record.class_level in (1, 2) else LEVEL_FIVE_SUBCLASSES.get(record.class_id)
    if (record.id != unit.id or record.class_id not in LEVEL_FIVE_SUBCLASSES
            or unit.class_kit != record.class_id
            or expected_subclass is None
            or record.subclass != expected_subclass or unit.subclass != expected_subclass
            or unit.class_level != record.class_level or not 1 <= unit.class_level <= 5
            or unit.kind != record.kind
            or unit.controller != 'player' or unit.size != record.size
            or unit.wild_shape_backup or getattr(unit, 'stat_block', '')
            or getattr(unit, 'species_id', '') != record.species_id
            or unit.footprint_w != 1 or unit.footprint_h != 1):
        raise ValueError('botanical_runtime_checked_ground_hero_required')
    if record.class_level in (1, 2) and unit.movement_mode != 'ground':
        raise ValueError('botanical_runtime_lower_level_ground_only')
    return 5


def _terrain_body(game, context, unit):
    if unit.controller != 'player':
        return _body(game, context, unit)
    from game_district_summons import is_arena_summon, validate_arena_summon
    if is_arena_summon(unit):
        stock = game.consumable_stock
        if not isinstance(stock, ConsumableStock):
            raise ValueError('district_summon_actual_party_stock_required')
        body_feet = validate_arena_summon(unit, stock.characters.keys())
        if game.units.get(unit.id) is not unit:
            raise ValueError('botanical_flight_body_identity')
        body = FlightBody(unit.id, unit.position.x, unit.position.y,
            unit.footprint_w, unit.footprint_h, 0, body_feet,
            unit.controller, unit.size, incapacitated(unit))
        support = _support(context, body, body.x, body.y)
        if context.ceiling_feet is not None and support + body_feet > context.ceiling_feet:
            raise ValueError('botanical_flight_current_body_penetrates_ceiling')
        return FlightBody(body.id, body.x, body.y, body.width, body.height,
            support, body_feet, body.side, body.size, body.incapacitated)
    body_feet = _runtime_hero_body_height(game, unit)
    if unit.class_level >= 3 and unit.class_kit in _QUARTET:
        return _body(game, context, unit)
    if (game.units.get(unit.id) is not unit
            or any(type(value) is not int or value < 0 for value in
                   (unit.position.x, unit.position.y, unit.flight_altitude_feet))):
        raise ValueError('botanical_flight_body_identity')
    body = FlightBody(unit.id, unit.position.x, unit.position.y,
        unit.footprint_w, unit.footprint_h, 0, body_feet,
        unit.controller, unit.size, incapacitated(unit))
    support = _support(context, body, body.x, body.y)
    if unit.movement_mode == 'ground':
        if unit.flight_altitude_feet != 0:
            raise ValueError('botanical_flight_ground_sentinel')
        feet = support
    elif unit.movement_mode == 'flight':
        feet = unit.flight_altitude_feet
        if feet <= support or feet % 5:
            raise ValueError('botanical_flight_invalid_airborne_height')
    else:
        raise ValueError('botanical_flight_invalid_mode')
    if context.ceiling_feet is not None and feet + body_feet > context.ceiling_feet:
        raise ValueError('botanical_flight_current_body_penetrates_ceiling')
    return FlightBody(body.id, body.x, body.y, body.width, body.height,
        feet, body_feet, body.side, body.size, body.incapacitated)


def _runtime_body(game, context, unit):
    from game_district_summons import is_arena_summon
    body = _terrain_body(game, context, unit)
    if unit.controller == 'player' and not is_arena_summon(unit) and unit.movement_mode == 'ground':
        from game_botanical_object_support import supported_foot_feet
        from dataclasses import replace
        feet = None
        if getattr(game, '_botanical_scene_owner', None) is not None:
            from game_botanical_support_egress import committed_step_feet
            feet = committed_step_feet(game, unit)
        body = replace(body, foot_feet=(supported_foot_feet(game, unit, body.foot_feet)
            if feet is None else feet))
        if context.ceiling_feet is not None and body.foot_feet + body.body_feet > context.ceiling_feet:
            raise ValueError('botanical_runtime_supported_body_exceeds_ceiling')
    return body


def runtime_body_facts(game, actor, *, require_hero=False):
    from game import GameSession
    if not isinstance(game,GameSession) or not isinstance(actor,Unit) or game.units.get(actor.id) is not actor:
        raise ValueError('botanical_runtime_actual_actor_required')
    if any(not isinstance(unit,Unit) or key != unit.id for key,unit in game.units.items()):
        raise ValueError('botanical_runtime_roster_identity')
    context=_context(game)
    from game_authored_object_measured import (
        uses_measured_objects, validate_measured_object_records, _declared_body
    )
    validated_object_rows = validate_measured_object_records(game) if uses_measured_objects(game) else None
    from game_monster_web import MonsterWebObject
    validated_native_webs = False
    if (any(isinstance(unit,MonsterWebObject) for unit in game.units.values())
            or getattr(game,'_monster_web_context',None) is not None and game._native_web_rows()):
        from game_monster_web_measured import validate_measured_native_records
        validate_measured_native_records(game, _validated_objects=validated_object_rows)
        validated_native_webs = True
    if require_hero:
        _runtime_hero_body_height(game,actor)
    bodies=[]
    for unit in game.units.values():
        if unit.controller!='scenery':
            bodies.append(_runtime_body(game,context,unit))
            continue
        from game_authored_object_measured import _projection_type, measured_object_body
        if type(unit) is _projection_type():
            if validated_object_rows is not None and unit.id in validated_object_rows:
                body = _declared_body(unit.id, unit.measured_placement) if unit.hp and unit.measured_placement.solid else None
            else:
                body = measured_object_body(game, unit)
            if body is not None:
                bodies.append(body)
            continue
        if unit.kind!='monster_web':
            raise ValueError('botanical_runtime_scenery_geometry_not_released')
        if not isinstance(unit,MonsterWebObject):
            raise ValueError('botanical_runtime_native_projection_type')
        if validated_native_webs:
            # validate_measured_native_records above already validated every
            # MonsterWebObject's projection fields and live contact cells.
            continue
        row=game._native_web_row(unit.id)
        expected=game._native_web_projection(unit.id,row)
        fields=('kind','controller','creature_type','position','footprint_w','footprint_h',
            'hp','hp_max','armor_class','damage_immunities','damage_vulnerabilities',
            'damage_resistances','cover_degree','object_damageable','movement_mode','flight_altitude_feet')
        if any(getattr(unit,key)!=getattr(expected,key) for key in fields):
            raise ValueError('botanical_runtime_stale_native_projection')
        if not row.hp:
            continue  # Validated tombstone projection is pending, never solid.
        target=game.units.get(row.target_hero)
        if target is None:
            raise ValueError('botanical_runtime_native_recipient_required')
        target_body=_runtime_body(game,context,target)
        actual={(c.x,c.y,c.height_feet) for c in row.contact_cells}
        required={(x,y,target_body.foot_feet) for x,y in target.occupied_cells()}
        if len(actual)!=len(row.contact_cells) or actual!=required:
            raise ValueError('botanical_runtime_native_contact_mismatch')
    body=next((body for body in bodies if body.id==actor.id),None)
    if body is None:
        raise ValueError('botanical_runtime_creature_actor_required')
    return context,body,tuple(other for other in bodies if other.id!=actor.id)


def runtime_fall_plan(game,actor):
    from game_authored_object_measured import uses_measured_objects
    if uses_measured_objects(game):
        from game_botanical_object_support import object_aware_fall_plan
        return object_aware_fall_plan(game,actor)
    context,body,others=runtime_body_facts(game,actor,require_hero=True)
    if actor.movement_mode!='flight':
        raise ValueError('botanical_flight_actual_airborne_fall_required')
    support=_support(context,body,body.x,body.y)
    cells=_cells(body,body.x,body.y)
    descent=tuple(sorted(other.id for other in others if cells & _cells(other,other.x,other.y)
        and _overlap(support,body.foot_feet+body.body_feet,other)))
    overlaps=tuple(sorted(other.id for other in others if cells & _cells(other,other.x,other.y)
        and _overlap(support,support+body.body_feet,other)))
    return BotanicalFallPlan(body.id,context,
        FlightWaypoint(body.x,body.y,body.foot_feet,'flight'),
        FlightWaypoint(body.x,body.y,support,'ground'),body.foot_feet-support,
        descent,overlaps)
