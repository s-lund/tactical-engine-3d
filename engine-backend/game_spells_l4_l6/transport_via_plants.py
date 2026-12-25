"""Spell Descriptions → Transport via Plants, rules/SRD_CC_v5.2.pdf p. 170."""
from combat import chebyshev_distance
from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from game_spells_l4_l6.word_of_recall import place
from models import DecisionOption, ImpactSpec, Vec2, Vec3
from srd.c5_l4_l6_spells import has_l4_l6_slot
from srd.spells_l4_l6.transport_via_plants import ID, LABEL, STEP, mobile


def distance(unit, cells):
    return min(chebyshev_distance(a, b) for a in unit.occupied_cells() for b in cells)


def trees(game):
    return {u.id: u for u in game.units.values()
            if u.controller == "scenery" and u.kind in {"oak_tree", "birch_tree", "pine_tree"}
            and not u.dead and u.hp > 0}


def routes(game, caster):
    plants = trees(game)
    for source in plants.values():
        if source.footprint_w * source.footprint_h < 4 or distance(caster, source.occupied_cells()) > 2:
            continue
        for dest in plants.values():
            if dest is source:
                continue
            if "blinded" in caster.conditions or (game.visible_cells is not None and not any(
                p in game.visible_cells or p in game.discovered_cells for p in dest.occupied_cells()
            )):
                continue
            yield f"{source.id}/{dest.id}", dict(
                entry=source.id, exit=dest.id, name=dest.name, entrance=source.name)
    for key, route in game.plant_routes.get(caster.id, {}).items():
        if not route["reason"] and distance(caster, [route["source"]]) <= 2:
            yield key, route


def expire_links(game):
    for unit in game.units.values():
        links = unit.spell_modifiers.get(STEP, {})
        for owner in list(links):
            links[owner]["remaining"] -= 1
            if links[owner]["remaining"] <= 0:
                del links[owner]
        if not links:
            unit.spell_modifiers.pop(STEP, None)


def crossings(game, actor):
    plants = trees(game)
    for owner, link in actor.spell_modifiers.get(STEP, {}).items():
        if not mobile(actor, actor.movement_remaining):
            continue
        if "location" in link:
            if actor.id not in game.recall_party or not game.recall_party <= game.units.keys():
                continue
            party = [game.units[uid] for uid in game.recall_party]
            if all(mobile(u, u.movement_remaining) and distance(u, [link["source"]]) <= 1
                   for u in party):
                yield owner, (link, None)
        elif link["entry"] in plants and link["exit"] in plants:
            source, dest = plants[link["entry"]], plants[link["exit"]]
            if distance(actor, source.occupied_cells()) > 1:
                continue
            try:
                spot = place(game, (dest.position.x, dest.position.y), {actor.id: actor})[actor.id]
            except ValueError:
                continue
            if min(chebyshev_distance(spot, p) for p in dest.occupied_cells()) <= 1:
                yield owner, (link, spot)


def unavailable(game, actor, key):
    if key == ID and not any(routes(game, actor)):
        return "Move within 10 feet of a Large tree with a known destination."
    if key == STEP and not any(crossings(game, actor)):
        if any("location" in link for link in actor.spell_modifiers.get(STEP, {}).values()):
            return "Gather beside the entrance with 5 feet of movement each."
        if not mobile(actor, actor.movement_remaining):
            return "Need 5 feet of movement."
        plants = trees(game)
        if any(link["entry"] in plants and distance(actor, plants[link["entry"]].occupied_cells()) <= 1
               for link in actor.spell_modifiers.get(STEP, {}).values()):
            return "Exit blocked."
        return "Move beside the entrance."
    return None


def resolve(session, caster, ability, _targets=(), *, aim=None):
    opening = ability.id == ID
    if opening and not has_l4_l6_slot(caster, 6):
        raise ValueError("No level 6 spell slot remaining.")
    choices = (dict(routes(session, caster)) if opening else dict(crossings(session, caster)))
    options = []
    for key, value in choices.items():
        route = value if opening else value[0]
        label = f"{route['entrance']} → {route['name']}"
        if opening and "location" in route:
            x, y = route["source"]
            label = f"{route['entrance']} ({x}, {y}) → {route['name']}"
        if not opening and "location" in route:
            label = f"Leave combat together — {route['name']}"
        options.append(DecisionOption(id=key, label=label))
    detail = ("Choose a link for 1 minute." if opening else "Cross for 5 feet of movement per traveler.")
    if not options:
        raise ValueError(unavailable(session, caster, ability.id))
    key, _ = choose(caster, ability.id, ability.label, detail, options)
    if key == "skip":
        session._disarm()
        return session.to_state()
    if key not in choices:
        raise ValueError("That plant link is unavailable.")
    origin = Vec2(x=caster.position.x, y=caster.position.y)
    if opening:
        route = choices[key]
        session._spend_l4_l6_cast(caster, ability)
        for unit in session.units.values():
            if unit.controller != "scenery" and ("location" not in route or unit.id in session.recall_party):
                unit.spell_modifiers.setdefault(STEP, {})[caster.id] = dict(
                    route, remaining=10)
        text = f"{caster.name} links {route['entrance']} to {route['name']} for 1 minute."
    else:
        route, spot = choices[key]
        if spot is None:
            for uid in session.recall_party:
                session.units[uid].movement_remaining -= 1
            session.plant_departure = route
            session.recall_departure = caster.id
            return session.to_state()
        caster.movement_remaining -= 1
        caster.position = Vec3(x=spot[0], y=spot[1])
        session._refresh_area_projection()
        session._refresh_visibility()
        session._recompute_reachable(caster)
        text = f"{caster.name} emerges beside {route['name']}."
    session._disarm()
    session._push_log("spell", actor=caster.name, attack_name=LABEL, text=text)
    session._queue_ability_playback(
        caster, caster, ability=ability, outcome="hit", target_ids=[caster.id],
        impact=ImpactSpec(style="buff", asset=ID, origin=origin,
                          target=Vec2(x=caster.position.x, y=caster.position.y)),
    )
    return session.to_state()


RESOLVERS = tuple(ResolverEntry(
    name=f"c5_l4_l6:{key}", phase="mixin", order=220,
    match=lambda ability, key=key: ability.id == key, resolve=resolve,
    group="c5_l4_l6", catalog_ids=(key,),
) for key in (ID, STEP))
