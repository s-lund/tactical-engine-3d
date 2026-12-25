"""Coarse map knowledge. Exterior visibility is authored, not inferred from graph depth."""
from models import SiteMapRevealView

# Structures can be seen from outside; this grants no interior plan.
EXTERIORS = {
    "village": {"loc.tavern", "loc.street", "loc.chapel", "loc.smithy"},
    "cemetery": {"loc.grounds", "loc.desecrated_row", "loc.shed", "loc.crypt"},
    "mine": {"loc.m1"},
    "mill": {"loc.mill_floor", "loc.loft", "loc.sluice_gate", "loc.wheel_pit"},
}
OUTDOORS = {"loc.street", "loc.grounds", "loc.desecrated_row", "loc.sluice_gate"}
EXTERIOR_NAMES = {"loc.crypt": "Crypt entrance", "loc.loft": "Upper storey", "loc.wheel_pit": "Waterwheel"}
EXTERIOR_ANCHORS = {"loc.crypt": (62, 20)}

# Landmark-centred thumbnail windows, independent of where the map pin sits.
# Keep the gate, roof, doorway and disturbed graves recognisable at HUD size.
EXTERIOR_THUMBNAILS = {
    "loc.grounds": (24, 50, 18, 23),
    "loc.shed": (36, 13, 21, 25),
    "loc.crypt": (61, 18, 14, 19),
    "loc.desecrated_row": (72, 40, 19, 21),
}

# Rectangular illustration sections, deliberately bounded to avoid neighbouring rooms.
# Coordinates are percentages of the registered full image, not gameplay geometry.
ROOM_ART = {
    "loc.mill_floor": (33, 27, 30, 23), "loc.loft": (34, 3, 50, 22),
    "loc.millers_room": (65, 28, 22, 22), "loc.grain_store": (38, 53, 28, 19),
    "loc.undercroft": (42, 75, 42, 23), "loc.wheel_pit": (9, 57, 30, 40),
    "loc.crypt": (26, 66, 60, 31),
    "loc.m2": (34, 25, 29, 16), "loc.m3": (29, 45, 34, 15),
    "loc.m4": (66, 25, 13, 16), "loc.m5": (71, 45, 22, 15),
    "loc.m6": (29, 63, 45, 15), "loc.m7": (18, 82, 59, 15),
}


def knowledge(world):
    """Pure projection from durable visits, acquired facts and remembered maps."""
    mapped = set(world.visited_locations) | world.map_mapped | {world.location_id}
    known = mapped | set(world.map_known)
    names = dict(world.map_known)
    origins = {}
    for actor in world.ir.actors:
        for fact in actor.knowledge:
            if fact.id in world.knowledge:
                for reveal in fact.map_reveals:
                    known.add(reveal.location)
                    names[reveal.location] = reveal.label or world.ir.location(reveal.location).name
                    if reveal.detail == "mapped":
                        mapped.add(reveal.location)
    exterior = set()
    for location_id in sorted(world.visited_locations | {world.location_id}):
        for reveal in world.ir.location(location_id).map_reveals:
            known.add(reveal.location)
            names[reveal.location] = reveal.label or world.ir.location(reveal.location).name
            if reveal.detail == "mapped":
                mapped.add(reveal.location)
        site = world.ir.site_of(location_id)
        site_key = site.id.removeprefix("site.") if site else "mill"
        exterior.update(EXTERIORS.get(site_key, set()))
        for exit_spec in world.ir.location(location_id).exits:
            destination_site = world.ir.site_of(exit_spec.to)
            if (site.id if site else None) != (destination_site.id if destination_site else None):
                continue
            known.add(exit_spec.to)
            origins.setdefault(exit_spec.to, location_id)
    known |= exterior
    mapped |= exterior & OUTDOORS
    return known, mapped, names, origins, exterior


def apply_discovery(world, view):
    known, mapped, names, origins, exterior = knowledge(world)
    by_id = {node.id: node for node in view.nodes}
    view.nodes = [node for node in view.nodes if node.id in known]
    visible_ids = {node.id for node in view.nodes}
    # A plan can disclose links between mapped rooms. An exit seen on a visit also
    # discloses its connection; two rumours alone do not disclose a hidden route.
    observed = world.visited_locations | {world.location_id}
    view.edges = [edge for edge in view.edges if edge.a in visible_ids and edge.b in visible_ids
                  and (edge.a in observed or edge.b in observed
                       or (edge.a in mapped and edge.b in mapped))]
    view.reveals = [SiteMapRevealView(x=box[0], y=box[1], width=box[2], height=box[3])
                    for location_id, box in ROOM_ART.items() if location_id in mapped and location_id in visible_ids]
    unmapped_by_origin = {}
    for node in view.nodes:
        node.mapped = node.id in mapped
        node.art_x, node.art_y = node.x, node.y
        if node.mapped:
            node.art_source = "interior"
            if node.id in ROOM_ART:
                x, y, width, height = ROOM_ART[node.id]
                node.art_x, node.art_y = x + width / 2, y + height / 2
                node.art_width, node.art_height = width, height
            continue
        node.art_source = "exterior"
        node.art = ""
        node.water = "none"  # An unseen room's depth is not party knowledge.
        node.level = "Interior unknown"
        if node.id in exterior:
            node.name = EXTERIOR_NAMES.get(node.id, node.name)
            node.x, node.y = EXTERIOR_ANCHORS.get(node.id, (node.x, node.y))
            node.art_x, node.art_y = node.x, node.y
            if node.id == "loc.loft":
                node.level = "Visible upper storey"
        else:
            origin = origins.get(node.id, world.location_id)
            anchor = by_id.get(origin) or by_id[world.location_id]
            # Unknown exits cluster beside the room they were seen from, without
            # exposing the destination's real depth or footprint.
            siblings = unmapped_by_origin.setdefault(origin, [])
            offset = len(siblings)
            siblings.append(node.id)
            node.x = max(10, min(88, anchor.x + (20 if offset % 2 == 0 else -20)))
            node.y = max(12, min(87, anchor.y + 8 + 18 * (offset // 2)))
            node.art_x, node.art_y = anchor.x, anchor.y
            node.name = names.get(node.id, "Unexplored passage")
        if node.id in names:
            node.name = names[node.id]
        if node.id not in exterior:
            node.art_source = "unknown"
    for node in view.nodes:
        if node.id in EXTERIOR_THUMBNAILS and (node.id != "loc.crypt" or not node.mapped):
            node.art_source = "exterior"
            node.art_x, node.art_y, node.art_width, node.art_height = EXTERIOR_THUMBNAILS[node.id]
    # The pictured door is the entrance to the crypt, not a second playable room.
    # Route the connection through it once the underground chamber is known.
    for edge in view.edges:
        if {edge.a, edge.b} == {"loc.grounds", "loc.crypt"} and "loc.crypt" in mapped:
            edge.via = [(62, 20)]
    # Do not leak hidden graph extent via rows/columns in the public map payload.
    if not all(location_id in mapped for location_id in by_id):
        for index, node in enumerate(view.nodes):
            node.col, node.row = index, 0
        view.cols, view.rows = len(view.nodes), 1
    view.perspective = "Known places"
    return view
