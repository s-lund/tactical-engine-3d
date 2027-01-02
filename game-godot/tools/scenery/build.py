"""Build the scenery collection, install library copies and publish Godot cards.

Run with Python 3.12, numpy, scipy and Pillow. No arguments builds the whole set,
including the shallow mine boxes. --placement updates or installs the battle set.
Give model IDs to rebuild just those pieces. --previews also renders library thumbnails.
"""
import argparse
from functools import partial
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from craft import GAME, SHOP, CappedPiece, Piece
from glb import Glb
import masonry
import shore
import stores
import woodland
import relics
import trades
import tidelands
import wilds
import sanctuary
import caravan
import waterline
import copse
import workings
import crossings
import bay
import river_island
import scriptorium
import roadstead
import warrens
import farm
import silver
import forge

LIB = SHOP / "library/scenery"
OUT = SHOP / "battle-map/assets/scenery"
GROUPS = {
    "headstone": (masonry.headstone, "sun_headstone spire_headstone split_headstone"),
    "shelf": (masonry.shelf, "empty_crypt_shelves tomb_shelf urn_shelves"),
    "crate": (stores.crate, "braced_crate ore_crate stacked_crates"),
    "pillar": (masonry.pillar, "ivy_pillar viz_pillar ash_pillar"),
    "ruined_wall": (masonry.wall, "fallen_wall broken_arch keep_corner"),
    "iron_door": (stores.door, "iron_door barred_gate ironbound_door"),
    "spoil": (stores.spoil, "mine_spoil shored_spoil rail_spoil"),
    "reeds": (shore.reeds, "cattails river_sedge golden_reeds"),
    "coral": (shore.coral, "fan_coral staghorn_coral cup_coral"),
    "ice": (shore.ice, "ice_floe ice_spires pressure_ridge"),
}
VARIANTS = {
    "oak_tree": (woodland.tree, "pollard_oak", 0),
    "birch_tree": (woodland.tree, "twin_birch", 1),
    "pine_tree": (woodland.tree, "windswept_pine", 2),
    "round_shrub": (woodland.shrub, "berry_shrub", 0),
    "thorny_hedge": (woodland.shrub, "briar_hedge", 1),
    "dead_scrub": (woodland.shrub, "burnt_scrub", 2),
    "huge_boulder": (woodland.stone, "split_boulder", 0),
    "mossy_cobble": (woodland.stone, "lichen_cobble", 1),
    "cracked_menhir": (woodland.stone, "forked_menhir", 2),
    "grain_sacks": (stores.sacks, "loft_sacks", None),
    "hanging_lantern": (stores.lantern, "hand_lantern", False),
    "lantern_post": (stores.lantern, "beacon_post", True),
}
RECIPES = {key: (group, fn, i) for group, (fn, names) in GROUPS.items()
           for i, key in enumerate(names.split())}
RECIPES.update({key: (source, fn, i) for source, (fn, key, i) in VARIANTS.items()})
SECOND_SET = {
    "headstone": relics.wheel_headstone,
    "shelf": relics.reliquary_shelves,
    "pillar": relics.twist_pillar,
    "ruined_wall": relics.loophole_wall,
    "crate": trades.tool_crate,
    "iron_door": trades.mill_door,
    "spoil": trades.cart_spoil,
    "grain_sacks": trades.harvest_sacks,
    "hanging_lantern": trades.votive_lantern,
    "lantern_post": trades.wayside_post,
    "reeds": tidelands.cotton_reeds,
    "coral": tidelands.scroll_coral,
    "ice": tidelands.ice_bridge,
    "oak_tree": wilds.copper_oak,
    "birch_tree": wilds.river_birch,
    "pine_tree": wilds.snow_pine,
    "round_shrub": wilds.wild_rose,
    "thorny_hedge": wilds.laid_hedge,
    "dead_scrub": wilds.drowned_scrub,
    "huge_boulder": wilds.balanced_boulder,
    "mossy_cobble": wilds.toadstool_cobble,
    "cracked_menhir": wilds.eye_menhir,
}
SECOND = {fn.__name__: (source, fn, None) for source, fn in SECOND_SET.items()}
THIRD_SET = {
    "headstone": sanctuary.shrine_headstone,
    "shelf": sanctuary.archive_shelves,
    "pillar": sanctuary.fractured_pillar,
    "ruined_wall": sanctuary.lancet_wall,
    "iron_door": sanctuary.vault_door,
    "crate": caravan.corded_crate,
    "spoil": caravan.quartz_spoil,
    "grain_sacks": caravan.sack_cart,
    "hanging_lantern": caravan.pilgrim_lantern,
    "lantern_post": caravan.shrine_post,
    "reeds": waterline.marsh_irises,
    "coral": waterline.brain_coral,
    "ice": waterline.calving_shelf,
    "oak_tree": copse.hollow_oak,
    "birch_tree": copse.fallen_birch,
    "pine_tree": copse.umbrella_pine,
    "round_shrub": copse.boxwood,
    "thorny_hedge": copse.briar_arch,
    "dead_scrub": copse.bent_scrub,
    "huge_boulder": copse.basalt_boulder,
    "mossy_cobble": copse.fern_cobble,
    "cracked_menhir": copse.bound_menhir,
}
THIRD = {fn.__name__: (source, fn, None) for source, fn in THIRD_SET.items()}
FIRST = RECIPES.copy()
RECIPES.update(SECOND)
RECIPES.update(THIRD)
# Same joinery as the display models, sized for the edge of a walkable cell.
EDGE_CRATES = {
    "adit_chest": ("crate", partial(stores.crate, narrow=True), 0),
    "adit_ore_box": ("crate", partial(stores.crate, narrow=True), 1),
}
HOLLOWBECK = {fn.__name__: (family, fn, None) for family, fn in [
    ("workbench", workings.pit_bench), ("spoil", workings.shale_crib), ("ramp", workings.haul_ramp),
    ("wall", workings.chain_wall), ("barrel", workings.powder_kegs), ("bedding", workings.straw_pallet),
    ("arch", workings.vault_bay), ("shelf", workings.shrouded_shelves), ("shelf", workings.reliquary_box),
]}
CROSSINGS = {fn.__name__: (family, fn, None) for family, fn in [
    ("ruined_wall", crossings.breached_drain), ("fence", crossings.hazel_hurdle), ("basket", crossings.orchard_baskets),
    ("ford", crossings.corduroy_ford), ("marker", crossings.ranger_blaze), ("logs", crossings.timber_stack),
    ("monolith", crossings.skyfall_monolith), ("lily", crossings.moon_lilies), ("tracks", crossings.claw_tracks),
]}
BAY = {fn.__name__: (family, fn, None) for family, fn in [
    ("wreck", bay.galley_frames), ("wreck", bay.galley_bow), ("crate", bay.sealed_cargo),
    ("coral", bay.coral_bommie), ("reef", bay.grotto_ledge), ("coral", bay.sea_plumes),
    ("vertebrae", bay.crystal_spine), ("ribs", bay.glass_ribs), ("vent", bay.vent_field),
]}
SHIRE_CASTLE = {fn.__name__: (family, fn, None) for family, fn in [
    ("oak_tree", river_island.rednut_tree), ("bank", river_island.clay_den), ("logs", river_island.flood_log),
    ("thorny_hedge", river_island.blackthorn), ("crate", river_island.abrams_freight),
    ("shelf", scriptorium.retort_bay), ("wall", scriptorium.mirror_shaft), ("workbench", scriptorium.scriptorium_table),
]}
WAGONS_COVE_WARRENS = {fn.__name__: (family, fn, None) for family, fn in [
    ("wagon", roadstead.upturned_wagon), ("wagon", roadstead.splintered_wagon), ("hearth", roadstead.ash_pit),
    ("fence", roadstead.driftwood_screen), ("barrel", roadstead.cask_rack), ("hearth", roadstead.shore_kettle),
    ("cube", warrens.sealed_cube), ("nest", warrens.brood_clutch), ("bank", warrens.clay_rib),
]}
FARM_MINES_FORGE = {fn.__name__: (family, fn, None) for family, fn in [
    ("fence", farm.broken_sty), ("coop", farm.tipped_coop), ("wall", farm.field_wall),
    ("wall", silver.fused_footing), ("cart", silver.wrecked_tub), ("adit", silver.blocked_adit),
    ("workbench", forge.cold_anvil), ("wall", forge.forge_bay), ("wall", forge.viz_seam),
]}
ALL = RECIPES | EDGE_CRATES | HOLLOWBECK | CROSSINGS | BAY | SHIRE_CASTLE | WAGONS_COVE_WARRENS | FARM_MINES_FORGE
LARGE = {"pollard_oak", "split_boulder", "ash_pillar", "ice_floe", "ice_spires", "pressure_ridge",
         "ice_bridge", "copper_oak", "balanced_boulder", "sack_cart", "fractured_pillar",
         "iron_door", "shelf", "ruined_wall", "spoil", "calving_shelf", "hollow_oak",
         "fallen_birch", "umbrella_pine", "briar_arch", "basalt_boulder", "monolith", "ford"}
FOOTPRINTS = {"galley_frames": [3, 1], "coral_bommie": [2, 2], "crystal_spine": [2, 1], "glass_ribs": [3, 3]}
FOOTPRINTS.update(rednut_tree=[2, 2], clay_den=[4, 2], flood_log=[3, 1], blackthorn=[2, 1],
                  retort_bay=[2, 1], mirror_shaft=[2, 1], scriptorium_table=[3, 1])
BREEZE = {"oak_tree": .048, "birch_tree": .068, "pine_tree": .05, "reeds": .039,
          "round_shrub": .012, "thorny_hedge": .018}
FOOTPRINTS.update(upturned_wagon=[3, 2], splintered_wagon=[3, 2], ash_pit=[2, 2],
                  driftwood_screen=[3, 1], cask_rack=[2, 1], shore_kettle=[2, 2],
                  sealed_cube=[2, 2], brood_clutch=[2, 1], clay_rib=[2, 1])


FOOTPRINTS.update(broken_sty=[3, 2], tipped_coop=[2, 1], field_wall=[3, 1],
                  fused_footing=[3, 1], wrecked_tub=[2, 1], blocked_adit=[24, 5],
                  cold_anvil=[2, 2], forge_bay=[4, 1], viz_seam=[10, 1])


def write(path, data):
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf8")


def fit_card(points):
    """Local XZ bounds in Godot metres. The workshop uses Z up and -Y forward."""
    def rectangle(vertices):
        xz = vertices[:, :2] * [1, -1]
        return [*xz.min(0).round(4).tolist(), *xz.max(0).round(4).tolist()]

    ground = rectangle(points[points[:, 2] <= .22])
    return dict(ground=ground, extent=rectangle(points),
                contact=[round((ground[i] + ground[i+2]) / 2, 4) for i in range(2)],
                front="S", rotations=[0, 90, 180, 270])


def build(key):
    source, make, i = ALL[key]
    p = CappedPiece(key) if key in FARM_MINES_FORGE else Piece(key)
    make(p) if i is None else make(p, i)
    model = p.finish()
    triangles, size = model.save(OUT)
    file = OUT / (key + ".glb")
    points, faces = Glb(file).solid()
    low, high = points.min(0), points.max(0)
    width = float(max((high-low)[:2]))
    if not (-.27 < low[2] <= .025 and high[2] > .2 and len(faces) == triangles and faces.max() < len(points)):
        raise ValueError(f"{key} bounds {low} to {high}, {triangles} triangles")
    height = round(float(high[2]), 3)
    flame = getattr(model, "light", None)
    title = "Forest pine" if key == "snow_pine" else key.replace("_", " ").capitalize()
    card = dict(id=key, name=title, kind=source, file=file.name,
                height_m=height, width_m=round(width, 3), triangles=triangles,
                how="Built in 3D for the scenery maps", made_from=dict(builder="game-godot/tools/scenery"))
    if flame:
        card["flame_at"] = flame
    model_dir = GAME / "models" / key
    library = LIB / key
    for folder in (model_dir, library):
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, folder / file.name)
    write(library / (key + ".json"), card)
    n = 2 if key in LARGE or source in LARGE else 1
    write(model_dir / (key + ".json"), dict(
        kind=key, title=card["name"], height_m=height, width_m=card["width_m"], footprint=FOOTPRINTS.get(key, [n, n]),
        source=library.relative_to(GAME.parent).as_posix(), scenery=True, group=source,
        sway=BREEZE.get(source, 0), triangles=triangles, show="3d", vertex_shade=True,
        fit=fit_card(points), animations={}, points={"flame": {"at": flame}} if flame else {}))
    print(f"{key:22} {height:5.2f} m   {triangles:6} tris   {size/1e6:4.2f} MB", flush=True)
    return dict(tall=height, wide=card["width_m"], triangles=triangles, **({"light": flame} if flame else {}))


def previews(names):
    sys.path.insert(0, str(SHOP / "library/tools"))
    import store
    renderer = SHOP / "battle-map/tools/scenery/keep.py"
    jobs = [[str(LIB / key / (key+".glb")), str(LIB / key / "preview.png")] for key in names]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "previews.json"
        write(path, jobs)
        subprocess.run([store.blender(), "-b", "--factory-startup", "--python-exit-code", "1",
                        "-P", str(renderer), "--", str(path)], check=True)
    store.catalogue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--previews", action="store_true")
    sets = parser.add_mutually_exclusive_group()
    sets.add_argument("--second", action="store_const", const=SECOND, dest="collection", help="Build just the second set")
    sets.add_argument("--third", action="store_const", const=THIRD, dest="collection", help="Build just the third set")
    sets.add_argument("--hollowbeck", action="store_const", const=HOLLOWBECK, dest="collection",
                      help="Build the nine dig, pen and crypt models")
    sets.add_argument("--crossings", action="store_const", const=CROSSINGS, dest="collection",
                      help="Build the nine ridge, ford and tidal marsh models")
    sets.add_argument("--bay", action="store_const", const=BAY, dest="collection",
                      help="Build the nine Smoking Bay models")
    sets.add_argument("--shire-castle", "--proposals", action="store_const", const=SHIRE_CASTLE, dest="collection",
                      help="Build the models for live encounters 13–15")
    sets.add_argument("--wagons-cove-warrens", "--review-16", action="store_const",
                      const=WAGONS_COVE_WARRENS, dest="collection",
                      help="Build the nine models for live encounters 16–18")
    sets.add_argument("--farm-mines-forge", "--review-19", action="store_const", const=FARM_MINES_FORGE, dest="collection",
                      help="Build the nine models for live encounters 19–21")
    sets.add_argument("--placement", action="store_true", help="Measure installed scenery and build missing battle models")
    args = parser.parse_args()
    if args.placement:
        missing = []
        for key, (family, _, _) in RECIPES.items():
            path = GAME / "models" / key / (key + ".json")
            if not path.exists() or not path.with_suffix(".glb").exists():
                if family in {"headstone", "crate", "grain_sacks"} or key in {
                    "cup_coral", "fan_coral", "staghorn_coral", "scroll_coral", "brain_coral",
                    "copper_oak", "wild_rose", "berry_shrub", "laid_hedge", "pollard_oak", "sack_cart",
                    "hollow_oak", "twin_birch", "fallen_birch", "river_birch", "umbrella_pine", "snow_pine",
                    "fern_cobble", "cattails", "river_sedge", "cotton_reeds", "marsh_irises", "golden_reeds",
                    "bent_scrub", "drowned_scrub",
                    "fractured_pillar", "fallen_wall", "shored_spoil",
                    "iron_door", "empty_crypt_shelves", "quartz_spoil", "mine_spoil", "rail_spoil",
                    "split_boulder", "basalt_boulder", "briar_hedge", "burnt_scrub", "lichen_cobble",
                }:
                    missing.append(key)
                continue
            vertices, _ = Glb(path.with_suffix(".glb")).solid()
            write(path, json.loads(path.read_text(encoding="utf8")) | {"fit": fit_card(vertices)})
        args.names = missing + list(EDGE_CRATES) + list(HOLLOWBECK) + list(CROSSINGS) + list(BAY) + list(SHIRE_CASTLE)
        args.names.extend(WAGONS_COVE_WARRENS)
        args.names.extend(FARM_MINES_FORGE)
    names = args.names or list(args.collection or ALL)
    for name in names:
        if name not in ALL:
            parser.error("Unknown scenery model " + name)
    OUT.mkdir(parents=True, exist_ok=True)
    index = OUT / "scenery.json"
    installed = json.loads(index.read_text(encoding="utf8")) if index.exists() else {}
    records = {name: build(name) for name in names}
    write(index, installed | records)
    if args.previews:
        previews(names)
