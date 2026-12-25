"""Spell Descriptions → Transport via Plants, rules/SRD_CC_v5.2.pdf p. 170."""
from adventure.world_spells_l4_l6.word_of_recall import arrive, travel_block
from models import WorldActionView
from srd.c5_l4_l6_spells import has_l4_l6_slot, spend_l4_l6_slot
from srd.spells_l4_l6.transport_via_plants import ID, LABEL, STEP, mobile

# Each abstract room has a single visible landmark beside the entry.
LANDMARKS = {
    "adv.hollowbeck": {
        "loc.street": ("Street oak", "material", (4, 4)),
        "loc.grounds": ("Cemetery yew", "material", (4, 4)),
        "loc.desecrated_row": ("Graveside yew", "material", (5, 9)),
    },
    "blackmarsh_opening": {
        "loc.bm.harbor": ("Harbor wind-willow", "material", (4, 4)),
        "loc.bm.landing": ("Causeway salt-pine", "material", (4, 4)),
        "loc.bmb.apron": ("Apron gnarled oak", "material", (4, 4)),
        "loc.bmb.fork": ("Forkway birch", "material", (4, 4)),
        "loc.bmb.glasshouse": ("Glasshouse ironwood", "material", (6, 6)),
        "loc.bmb.court": ("Root court elder oak", "material", (6, 6)),
        "loc.bmb.east_walk": ("Eastern walk willow", "material", (4, 4)),
        "loc.bmb.annex": ("Reserve outlet alder", "material", (6, 6)),
    },
}
SEEN = "seen_plants"


def observe(world, units):
    if world.location_id not in LANDMARKS.get(world.ir.adventure.id, {}):
        return
    for unit in units.values():
        if unit.hp > 0 and not unit.dead and "blinded" not in unit.conditions:
            unit.spell_modifiers.setdefault(SEEN, {})[world.location_id] = world.ir.adventure.id


def routes(world, caster, units, *, combat=False):
    plants = LANDMARKS.get(world.ir.adventure.id, {})
    here = world.location_id
    if here not in plants:
        return {}
    known = caster.spell_modifiers.get(SEEN, {})
    return {dest: dict(location=dest, name=name, spot=list(spot),
                       source=list(plants[here][2]), entrance=plants[here][0],
                       reason=travel_block(world, dest, units, combat=combat))
            for dest, (name, plane, spot) in plants.items()
            if dest != here and known.get(dest) == world.ir.adventure.id
            and plane == plants[here][1]}


def prepare_plants(world):
    game = world.game
    units = {uid: game.units[uid] for uid in game.recall_party if uid in game.units}
    observe(world, units)
    game.plant_departure = None
    game.plant_routes = {uid: routes(world, unit, units, combat=True)
                         for uid, unit in units.items() if ID in unit.granted_abilities}
    for owner, link in world.equipment_state.get(ID, {}).items():
        route = game.plant_routes.get(owner, {}).get(link["location"])
        remaining = link["expires"] - world.elapsed_rounds
        if route and not route["reason"] and link["origin"] == world.location_id and remaining > 0:
            for unit in units.values():
                unit.spell_modifiers.setdefault(STEP, {})[owner] = dict(route, remaining=remaining)


def save_links(world):
    """Preserve distant entrances through combat settlement without restarting their clock."""
    for uid in sorted(world.game.recall_party):
        unit = world.game.units.get(uid)
        if not unit:
            continue
        for owner, link in unit.spell_modifiers.get(STEP, {}).items():
            if "location" in link:
                links = world.equipment_state.setdefault(ID, {})
                links[owner] = dict(origin=world.location_id, location=link["location"],
                                    expires=world.elapsed_rounds + link["remaining"] - 1)
        break


def utility_actions(session, units):
    rows = []
    for caster in units.values():
        link = session.equipment_state.get(ID, {}).get(caster.id, {})
        active = (link.get("origin") == session.location_id
                  and link.get("expires", 0) > session.elapsed_rounds)
        can_cast = ID in caster.granted_abilities and session._w4_caster_eligible(caster)
        if not active and not can_cast:
            continue
        for dest, route in routes(session, caster, units).items():
            reason = route["reason"]
            path = f"{route['entrance']} → {route['name']}"
            if can_cast:
                cost = None if has_l4_l6_slot(caster, 6) else "No level 6 spell slot remaining."
                rows.append(WorldActionView(
                    id=f"spell-w5:{ID}:{caster.id}:{dest}", verb="utility_spell",
                    label=f"{LABEL} — {path} ({caster.name})", enabled=not (reason or cost),
                    reason=reason or cost))
            if active and link["location"] == dest:
                if session.escort or any(not mobile(u, u.movement_max) for u in units.values()):
                    reason = "Everyone must be able to move 5 feet together."
                rows.append(WorldActionView(
                    id=f"spell-plant-cross:{caster.id}:{dest}", verb="utility_spell",
                    label=f"Step through to {route['name']} (5 feet each)",
                    enabled=not reason, reason=reason))
    return rows


def validate(session, action_id, units):
    if not any(row.enabled and row.id == action_id for row in utility_actions(session, units)):
        raise ValueError("That plant link is unavailable.")


def handle_action(session, action_id, *, spell_id, caster, target, units):
    if spell_id != ID:
        return False
    validate(session, action_id, units)
    dest = action_id.split(":")[-1]
    spend_l4_l6_slot(caster, 6)
    session._elapse(1)
    session.equipment_state.setdefault(ID, {})[caster.id] = dict(
        origin=session.location_id, location=dest, expires=session.elapsed_rounds + 10)
    session._note_learned(f"{caster.name} opens a link to {session.ir.location(dest).name} for 1 minute.")
    return True


def handle_world_action(session, action_id):
    if not action_id.startswith("spell-plant-cross:"):
        return False
    units = session._resource_units()
    validate(session, action_id, units)
    _, cid, dest = action_id.split(":")
    route = routes(session, units[cid], units)[dest]
    session._elapse(1)
    for unit in units.values():
        unit.movement_remaining = unit.movement_max - 1
    arrive(session, cid, destination=route)
    return True


def tick_effects(session, rounds):
    links = session.equipment_state.get(ID, {})
    for cid in list(links):
        if links[cid]["expires"] <= session.elapsed_rounds + rounds:
            del links[cid]
    if not links:
        session.equipment_state.pop(ID, None)
