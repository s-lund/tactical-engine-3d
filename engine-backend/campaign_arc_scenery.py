"""Static half-cover objects in regional campaign battles."""

from models import Unit, Vec3


# Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Each connected
# obstacle is one static object. Its full footprint blocks movement and
# supplies directional half cover. Treasure still belongs to the arc reward.
# ID, name, northwest cell, width and depth in squares, facing.
_OBSTACLES = {
    "encounter.bmsb.1112_wreck": (
        ("fleet-frames", "Broken galley", 4, 6, 3, 1, "S"),
        ("fleet-port", "Sealed cargo", 3, 7, 1, 1, "S"),
        ("fleet-hold", "Spilled cargo", 7, 6, 1, 1, "N"),
    ),
    "encounter.bmsb.2416_azure_trial": (
        ("garden-west", "West reef", 3, 6, 2, 2, "S"),
        ("garden-east", "East reef", 8, 5, 2, 2, "N"),
    ),
    "encounter.bmsb.2714_skeleton": (
        ("trench-ribs", "Crystal ribs", 2, 5, 3, 3, "S"),
        ("trench-spine", "Broken spine", 5, 6, 2, 1, "S"),
        ("trench-drift", "Drifting vertebrae", 8, 5, 2, 1, "N"),
    ),
    "encounter.bmgw.0302_rednut_snakes": (
        ("rednut-stranded-trunk", "Stranded trunk", 6, 6, 3, 1, "S"),
        ("rednut-rooted-rednut", "Rooted Rednut", 0, 8, 2, 2, "S"),
    ),
    "encounter.bmci.thornbrush_boars": (
        ("thornbrush-trail-fork", "Trail fork", 6, 6, 2, 1, "S"),
        ("thornbrush-west-spur", "West spur", 3, 5, 1, 2, "E"),
        ("thornbrush-west-thicket", "West thicket", 1, 6, 2, 1, "N"),
        ("thornbrush-east-spur", "East spur", 10, 5, 2, 1, "S"),
        ("thornbrush-east-thicket", "East thicket", 10, 6, 1, 2, "W"),
        ("thornbrush-north-thicket", "North thicket", 4, 1, 1, 2, "E"),
    ),
    "encounter.bmci.deep_vault_scriptorium": (
        ("scriptorium-writing-table", "Writing table", 5, 6, 3, 1, "S"),
    ),
    "encounter.bmb1.troll_wagon_pack": (
        ("wagons-overturned-wagon", "Overturned wagon", 6, 5, 3, 2, "S"),
        ("wagons-broken-axle", "Broken axle", 2, 6, 2, 3, "E"),
        ("wagons-east-wagon", "East wagon", 11, 3, 2, 3, "W"),
    ),
    "encounter.bmv.supply_guards": (
        ("cove-long-screen", "Long screen", 5, 6, 3, 1, "S"),
        ("cove-water-and-oars", "Water and oars", 5, 5, 2, 1, "S"),
        ("cove-shore-screen", "Shore screen", 9, 4, 1, 3, "W"),
        ("cove-pork-barrels", "Pork barrels", 10, 5, 1, 2, "W"),
    ),
    "encounter.bmnw.2401_ant_queen_chamber": (
        ("brood-central-rib", "Central rib", 5, 6, 2, 1, "S"),
        ("brood-east-rib", "East rib", 10, 5, 1, 2, "W"),
        ("brood-west-rib", "West rib", 2, 8, 2, 1, "N"),
    ),
}


def regional_obstacles(encounter_id: str) -> list[Unit]:
    return [
        Unit(
            id=key, name=name, kind="authored_object", controller="scenery",
            position=Vec3(x=x, y=y, z=0), footprint_w=w, footprint_h=h,
            facing=facing, cover_degree="half",
        )
        for key, name, x, y, w, h, facing in _OBSTACLES.get(encounter_id, ())
    ]
