"""Spell Descriptions → Wall of Ice, rules/SRD_CC_v5.2.pdf pp. 172–173."""
from math import dist

from combat import has_ranged_disadvantage
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from los import has_los
from models import AreaEffect, CombatTargetResult, DecisionOption, ImpactSpec, Vec2
from srd.abilities import (ABILITIES, granted_ability_ids_for, is_weapon_attack,
                           unit_spell_attack_bonus, unit_spell_save_dc)
from srd.attack import resolve_attack
from srd.c5_cantrips import damage_count
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l4_l6.wall_of_ice import ID, LABEL, STRIKE, solid


def walls(session):
    from game_botanical_scene_elapsed import local_source_areas
    return [(u, a) for u, a in local_source_areas(session) if a.ability_id == ID]


def obstacles(session):
    blocked = set(session.void_tiles) | set(session.grid.swimming_tiles)
    if session.botanical_context:
        blocked.update((p.x, p.y) for p in session.botanical_context.geometry.blocked_cells)
    for u in session.units.values():
        if u.controller == "scenery":
            blocked.update(u.occupied_cells())
        for a in u.area_effects:
            if a.ability_id in {"wall_of_force", "wall_of_stone"}:
                blocked.update((t.x, t.y) for t in a.tiles)
            elif a.ability_id == ID:
                blocked.update(solid(a))
    return blocked


def shapes(grid, center, blocked):
    """Clockwise perimeter pairs form independent 10-foot sections."""
    x, y = center
    for radius in (1, 2):
        r = radius
        ring = [(x+i, y-r) for i in range(-r, r)] + [(x+r, y+i) for i in range(-r, r)]
        ring += [(x-i, y+r) for i in range(-r, r)] + [(x-r, y-i) for i in range(-r, r)]
        if all(grid.in_bounds(*p) and p not in blocked for p in ring):
            for form in ("dome", "globe"):
                yield f"{form}{r}", f"{form.title()} · {5*r} ft radius", ring
    for key, label, size, axis in (("ew", "East–west", grid.width, x),
                                   ("ns", "North–south", grid.height, y)):
        width = min(size // 2, 10) * 2
        start = min(max(axis - width // 2, 0), size - width)
        line = [(i, y) if key == "ew" else (x, i) for i in range(start, start + width)]
        if line and not blocked.intersection(line):
            yield key, f"{label} · {width*5} ft long · 10 panels", line


def sides(key, center, unit, grid, reserved):
    x, y = center
    p = unit.position
    footprint = unit.occupied_cells()
    if key == "ew":
        choices = {"North": lambda a, b: b < y, "South": lambda a, b: b > y}
    elif key == "ns":
        choices = {"West": lambda a, b: a < x, "East": lambda a, b: a > x}
    else:
        radius = int(key[-1])
        choices = {"Inside": lambda a, b: max(abs(a-x), abs(b-y)) < radius,
                   "Outside": lambda a, b: max(abs(a-x), abs(b-y)) > radius}
    # Nearest free footprint on each side, never across a second barrier.
    options = {}
    bound = max(unit.footprint_w, unit.footprint_h)
    for dx in range(-bound, bound+1):
        for dy in range(-bound, bound+1):
            cells = {(a+dx, b+dy) for a, b in footprint}
            if reserved.intersection(cells) or not all(grid.in_bounds(*c) for c in cells):
                continue
            for side, fits in choices.items():
                if all(fits(*c) for c in cells):
                    score = dx*dx + dy*dy
                    if side not in options or score < options[side][0]:
                        options[side] = score, Vec2(x=p.x+dx, y=p.y+dy), cells
    return options


def methods(actor, point, blocked, height, weapon, fire_bolt):
    origin = (actor.position.x, actor.position.y)
    if not has_los(origin, point, blocked - {point}):
        return {}
    result = {}
    distance = dist((*origin, 0), (*point, height / 5))
    if weapon and (distance*5 <= actor.range_feet or (actor.attack_kind == "melee" and distance < 1.5)):
        result["weapon"] = actor.attack_name
    if distance <= 24 and fire_bolt:
        result["fire_bolt"] = "Fire Bolt"
    return result


def attack_options(session, actor):
    blocked = obstacles(session)
    weapon = (is_weapon_attack(actor) and not actor.dropped_weapon
              and (actor.action_available or actor.extra_action or session._remaining_attack_strikes(actor)))
    fire_bolt = ("fire_bolt" in granted_ability_ids_for(actor)
                 and session._ability_enablement(actor, ABILITIES["fire_bolt"], session.units.values())[0])
    for _, area in walls(session):
        for section in area.meta["sections"]:
            if not section["hp"]:
                continue
            for cell in section["cells"]:
                point = tuple(cell)
                options = methods(actor, point, blocked, section["height"], weapon, fire_bolt)
                if options:
                    yield point, area, section, options


def valid_area_origins(session, caster, ability):
    if ability.id not in (ID, STRIKE):
        return None
    if ability.id == STRIKE:
        return sorted({p for p, *_ in attack_options(session, caster)})
    blocked = obstacles(session)
    grid = session.grid
    origin = caster.position.x, caster.position.y
    return [p for x in range(grid.width) for y in range(grid.height) for p in [(x, y)]
            if dist(origin, p) <= 24 and p not in blocked
            and (p == origin or has_los(origin, p, blocked))
            and next(shapes(grid, p, blocked), None)]


def area_preview(session, caster, ability, aim):
    if ability.id not in (ID, STRIKE):
        return None
    point = aim.x, aim.y
    if ability.id == STRIKE:
        for _, area in walls(session):
            for section in area.meta["sections"]:
                if list(point) in section["cells"] and section["hp"]:
                    return list(map(tuple, section["cells"])), []
        return [], []
    # Only the anchor is committed before the shape decision.
    return [point], []


def cold(session, caster, target, area, *, initial):
    dice = Dice(session.rng)
    stat = "DEX" if initial else "CON"
    dc = area.meta["dc"]
    save = resolve_save(dice, target=target, score=target.dexterity if initial else target.constitution,
                        dc=dc, ability=stat, source=caster, units=session.units.values())
    raw = dice.roll((5 + area.slot_level - 6) * (2 if initial else 1), 6)
    dealt = session._l4_l6_hurt(target, raw//2 if save.success else raw, dice,
                                damage_type="cold", source=caster, spell=ID)
    session._push_log("damage", actor=caster.name, target=target.name, damage=dealt, attack_name=LABEL,
                      text=f"{target.name} takes {dealt} Cold damage ({stat} {save.total} vs DC {dc}).")
    return CombatTargetResult(unit_id=target.id, damage=dealt, damage_type="cold")


def create(session, caster, ability, aim):
    center = aim.x, aim.y
    blocked = obstacles(session)
    forms = {key: (label, cells) for key, label, cells in shapes(session.grid, center, blocked)}
    if not forms:
        raise ValueError("Choose clear, solid ground for the wall.")
    key, _ = choose(caster, ID, LABEL, "Choose a shape. Skip cancels the spell.",
                    [DecisionOption(id=k, label=v[0]) for k, v in forms.items()])
    if key == "skip":
        return
    label, cells = forms[key]
    reserved = blocked.union(cells)
    targets = []
    for u in session.units.values():
        if u.controller == "scenery" or u.dead:
            continue
        if set(cells).intersection(u.occupied_cells()):
            targets.append(u)
        else:
            reserved.update(u.occupied_cells())
    pushes = []
    for u in targets:
        options = sides(key, center, u, session.grid, reserved)
        if not options:
            raise ValueError(f"No free space to push {u.name}. Choose another shape.")
        side, _ = choose(caster, ID, LABEL, f"Which way should the ice push {u.name}?",
                         [DecisionOption(id=s.lower(), label=f"{s} ({p.x}, {p.y})", target=p)
                          for s, (_, p, _) in options.items()])
        if side == "skip":
            return
        _, destination, taken = options[side.title()]
        reserved.update(taken)
        pushes.append((u, destination))
    rank = session._spend_l4_l6_cast(caster, ability)
    session._begin_concentration(caster, ability, [caster])
    sections = [{"cells": [list(a), list(b)], "hp": 30, "height": 0}
                for a, b in zip(cells[::2], cells[1::2])]
    if key in ("ew", "ns"):
        # Ground sections come first. Stacked panels never block an open ground passage.
        width = len(sections)
        sections = [dict(sections[i % width], height=10 * (i // width)) for i in range(10)]
    area = AreaEffect(id=f"{ID}:{caster.id}", source_id=caster.id, ability_id=ID, origin=aim,
                      tiles=[Vec2(x=x, y=y) for x, y in cells], slot_level=rank,
                      meta={"shape": key, "sections": sections, "breaches": [],
                            "dc": unit_spell_save_dc(caster, ID), "rounds_left": 100})
    caster.area_effects.append(area)
    for u in session.units.values():
        if u.controller == "player":
            u.spell_modifiers[STRIKE] = {"available": True}
    for u, p in pushes:
        u.position = u.position.model_copy(update={"x": p.x, "y": p.y})
    session._push_log("spell", actor=caster.name, attack_name=LABEL,
                      text=f"{caster.name} raises a Wall of Ice. {label}.")
    results = [cold(session, caster, u, area, initial=True) for u in targets]
    session._queue_ability_playback(
        caster, targets[0] if targets else None, ability=ability, outcome="hit",
        target_ids=[u.id for u in targets], target_results=results,
        impact=ImpactSpec(style="column", asset=ID, origin=aim, target=aim, tiles=area.tiles),
    )


def damage_section(area, section, raw, kind):
    amount = 0 if kind in {"cold", "poison", "psychic"} else raw * (2 if kind == "fire" else 1)
    amount = min(section["hp"], max(0, amount))
    section["hp"] -= amount
    if amount and not section["hp"] and not section["height"]:
        area.meta["breaches"].extend(section["cells"])
    return amount


def attack(session, actor, ability, aim):
    point = aim.x, aim.y
    options = {}
    for cell, area, section, available in attack_options(session, actor):
        if cell != point:
            continue
        h = section["height"]
        level = f"{h} ft up" if h else "Ground"
        for key, name in available.items():
            option = f"{key}_{h}" if h else key
            label = f"{name} · {level} · {section['hp']}/30 HP"
            options[option] = (area, section, key, name, label)
    if not options:
        raise ValueError("Choose an intact ice section in reach.")
    choice, _ = choose(actor, STRIKE, "Attack ice", "Choose an attack and section. AC 12.",
                       [DecisionOption(id=k, label=v[-1]) for k, v in options.items()])
    if choice == "skip":
        return
    area, section, key, name, _ = options[choice]
    if key == "fire_bolt":
        session._spend_cast(actor, ABILITIES[key])
        bonus, count, die, mod = unit_spell_attack_bonus(actor, key), damage_count(key, actor.class_level, 1), 10, 0
        kind, attack_kind = "fire", "ranged_spell"
    else:
        session._consume_attack_strike(actor)
        bonus, count, die, mod = actor.attack_bonus, actor.damage_dice, actor.damage_die, actor.damage_modifier
        kind, attack_kind = actor.damage_type, actor.attack_kind
    roll = resolve_attack(Dice(session.rng), attack_bonus=bonus, target_ac=12, damage_dice=count,
                          damage_die=die, damage_modifier=mod,
                          disadvantage=has_ranged_disadvantage(actor, session.units.values(),
                              attack_kind=attack_kind, botanical_context=session.botanical_context))
    damage = damage_section(area, section, roll.damage, kind)
    result = f"{section['hp']}/30 HP remain." if section["hp"] else "Frigid air fills the breach."
    session._push_log("attack", actor=actor.name, attack_name=name, damage=damage,
                      text=f"{actor.name} rolls {roll.d20_total} against AC 12. {damage} damage. {result}")
    session._queue_ability_playback(actor, None, ability=ability, outcome=roll.outcome,
        d20=roll.d20, d20_total=roll.d20_total, target_ac=12, critical=roll.critical,
        impact=ImpactSpec(style="column", asset=ID, origin=aim, target=aim, tiles=[aim]))


def resolve(session, caster, ability, _targets=(), *, aim=None):
    if aim is None:
        raise ValueError("Choose a tile.")
    (create if ability.id == ID else attack)(session, caster, ability, aim)
    session._disarm()
    session._refresh_area_projection()
    session._refresh_visibility()
    session._recompute_reachable(caster)
    return session.to_state()


def on_unit_moved(session, unit):
    for caster, area in walls(session):
        if unit.id not in area.triggered and any(list(p) in area.meta["breaches"] for p in unit.occupied_cells()):
            area.triggered[unit.id] = 1
            cold(session, caster, unit, area, initial=False)


def on_turn_start(session, unit):
    for _, area in walls(session):
        area.triggered.clear()


def on_end_concentration(session, caster_id, ability_id, **kwargs):
    if ability_id == ID and not any(u.id != caster_id for u, _ in walls(session)):
        for u in session.units.values():
            u.spell_modifiers.pop(STRIKE, None)


RESOLVERS = tuple(ResolverEntry(
    name=f"c5_l4_l6:{key}", phase="mixin", order=220,
    match=lambda ability, key=key: ability.id == key, resolve=resolve,
    group="c5_l4_l6", catalog_ids=(key,),
) for key in (ID, STRIKE))
