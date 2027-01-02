"""Static half-cover objects in regional campaign battles."""

from models import Unit, Vec3


# Northwest anchors in combatant order. Other regional encounters keep
# their original 14 by 12 arena and northern deployment.
_DEFAULT_SPAWNS = ((5, 2), (8, 2), (2, 3), (10, 3), (2, 1), (9, 4), (4, 4), (11, 2))
_FORMATIONS = {
    "encounter.bmgw.0409_strangeholms_oozes": (24, 24, ((7, 3), (14, 6), (4, 8))),
    "encounter.bmgw.0608_ashdown_creek": (24, 24, ((16, 7), (20, 12), (10, 8))),
    "encounter.bmsf.1709_weretiger_monolith": (18, 18, ((8, 2), (14, 6), (2, 5))),
    "encounter.bmsb.1112_wreck": (24, 24, ((8, 5), (17, 7), (3, 8))),
    "encounter.bmsb.2416_azure_trial": (18, 16, ((8, 2), (12, 3), (3, 3))),
    "encounter.bmsb.2714_skeleton": (18, 24, ((5, 4), (12, 7))),
    "encounter.bmgw.0302_rednut_snakes": (24, 24, ((3, 5), (10, 7), (1, 10), (6, 3), (18, 5))),
    "encounter.bmci.thornbrush_boars": (18, 18, ((6, 3), (11, 4), (3, 3), (14, 6))),
    "encounter.bmb1.troll_wagon_pack": (24, 18, ((9, 5), (16, 4))),
    "encounter.bmv.supply_guards": (18, 24, ((7, 7), (10, 6), (3, 9), (13, 7), (6, 4))),
    "encounter.bmnw.2401_ant_queen_chamber": (14, 16, ((5, 2), (9, 3), (2, 4), (11, 5), (1, 1))),
    "encounter.bmo.1503_hippogriffs": (24, 24, ((9, 2), (13, 2), (4, 6), (18, 6))),
    "encounter.bmdm.1902_silver_mines": (24, 24, ((9, 3), (16, 3))),
    "encounter.bmww.0105_daur_anthar_guardian": (24, 24, ((9, 3), (13, 3))),
}


def regional_formation(encounter_id: str) -> tuple[int, int, tuple[tuple[int, int], ...]]:
    return _FORMATIONS.get(encounter_id, (14, 12, _DEFAULT_SPAWNS))


# Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Each connected
# obstacle is one static object. Its full footprint blocks movement and
# supplies directional half cover. Treasure still belongs to the arc reward.
# ID, name, northwest cell, width and depth in squares, facing.
_OBSTACLES = {
    "encounter.bmgw.0409_strangeholms_oozes": (
        ("holms-west-fence", "West outer hurdle", 5, 12, 2, 1, "S"),
        ("holms-west-gap", "West inner hurdle", 7, 12, 2, 1, "S"),
        ("holms-east-gap", "East inner hurdle", 12, 12, 2, 1, "S"),
        ("holms-east-fence", "East outer hurdle", 14, 12, 2, 1, "S"),
        ("holms-tree", "Orchard oak", 16, 11, 2, 2, "S"),
    ),
    "encounter.bmgw.0608_ashdown_creek": (
        ("ashdown-timber", "Cut timber", 14, 16, 1, 2, "E"),
        ("ashdown-stack", "Spare logs", 14, 14, 1, 2, "E"),
        ("ashdown-log", "Fallen trunk", 7, 11, 3, 1, "S"),
    ),
    "encounter.bmsb.1112_wreck": (
        ("fleet-frames", "Broken galley", 8, 12, 3, 1, "S"),
        ("fleet-port", "Sealed cargo", 7, 13, 1, 1, "S"),
        ("fleet-hold", "Spilled cargo", 12, 12, 1, 1, "N"),
    ),
    "encounter.bmsb.2416_azure_trial": (
        ("garden-west", "West reef", 5, 8, 2, 2, "S"),
        ("garden-east", "East reef", 10, 7, 2, 2, "N"),
    ),
    "encounter.bmsb.2714_skeleton": (
        ("trench-ribs", "Crystal ribs", 5, 11, 3, 3, "S"),
        ("trench-spine", "Broken spine", 8, 12, 2, 1, "S"),
        ("trench-drift", "Drifting vertebrae", 11, 11, 2, 1, "N"),
    ),
    "encounter.bmgw.0302_rednut_snakes": (
        ("rednut-stranded-trunk", "Stranded trunk", 10, 12, 3, 1, "S"),
        ("rednut-rooted-rednut", "Rooted Rednut", 1, 15, 2, 2, "S"),
    ),
    "encounter.bmci.thornbrush_boars": (
        ("thornbrush-trail-fork", "Trail fork", 8, 9, 2, 1, "S"),
        ("thornbrush-west-spur", "West spur", 5, 8, 1, 2, "E"),
        ("thornbrush-west-thicket", "West thicket", 3, 9, 2, 1, "N"),
        ("thornbrush-east-spur", "East spur", 12, 8, 2, 1, "S"),
        ("thornbrush-east-thicket", "East thicket", 12, 9, 1, 2, "W"),
        ("thornbrush-north-thicket", "North thicket", 6, 5, 1, 2, "E"),
    ),
    "encounter.bmb1.troll_wagon_pack": (
        ("wagons-overturned-wagon", "Overturned wagon", 11, 8, 3, 2, "S"),
        ("wagons-broken-axle", "Broken axle", 5, 9, 2, 3, "E"),
        ("wagons-east-wagon", "East wagon", 18, 5, 2, 3, "W"),
    ),
    "encounter.bmv.supply_guards": (
        ("cove-long-screen", "Long screen", 7, 12, 3, 1, "S"),
        ("cove-water-and-oars", "Water and oars", 7, 11, 2, 1, "S"),
        ("cove-shore-screen", "Shore screen", 12, 9, 1, 3, "W"),
        ("cove-pork-barrels", "Pork barrels", 13, 10, 1, 2, "W"),
    ),
    "encounter.bmnw.2401_ant_queen_chamber": (
        ("brood-central-rib", "Central rib", 5, 8, 2, 1, "S"),
        ("brood-east-rib", "East rib", 10, 7, 1, 2, "W"),
        ("brood-west-rib", "West rib", 2, 10, 2, 1, "N"),
    ),
    "encounter.bmci.deep_vault_scriptorium": (
        ("scriptorium-writing-table", "Writing table", 5, 6, 3, 1, "S"),
    ),
    "encounter.bmo.1503_hippogriffs": (
        ("farm-broken-pigsty", "Broken pigsty", 10, 11, 3, 2, "S"),
        ("farm-west-coop", "West coop", 5, 10, 1, 2, "E"),
        ("farm-east-coop", "East coop", 17, 14, 2, 1, "N"),
        ("farm-west-pen", "West pen", 3, 10, 2, 1, "S"),
        ("farm-east-pen", "East pen", 19, 13, 1, 2, "W"),
    ),
    "encounter.bmdm.1902_silver_mines": (
        ("silver-glazed-foundation", "Glazed foundation", 10, 11, 3, 1, "S"),
        ("silver-spilled-ore-cart", "Spilled ore cart", 12, 9, 1, 2, "E"),
        ("silver-west-return", "West return", 10, 8, 1, 3, "E"),
        ("silver-west-cart", "West cart", 5, 15, 2, 1, "S"),
        ("silver-east-foundation", "East foundation", 17, 12, 1, 3, "W"),
        ("silver-east-return", "East return", 18, 14, 3, 1, "N"),
    ),
    "encounter.bmww.0105_daur_anthar_guardian": (
        ("forge-cold-anvil", "Cold anvil", 11, 11, 2, 2, "S"),
        ("forge-west-tool-bench", "West tool bench", 5, 9, 2, 1, "S"),
        ("forge-east-tool-bench", "East tool bench", 17, 9, 2, 1, "S"),
        ("forge-west-workbench", "West workbench", 5, 14, 2, 1, "N"),
        ("forge-east-workbench", "East workbench", 17, 14, 2, 1, "N"),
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
