"""Validate and zip this set only, using the local library and Godot copies."""
from hashlib import sha256
from itertools import pairwise
import json
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image

from build import FIRST, GAME, GROUPS, LIB, OUT, RECIPES, SECOND, THIRD, VARIANTS, Glb
from masonry import KEEP_COURSES
from sanctuary import WALL


def check_corner():
    for front, side in KEEP_COURSES:
        if side and {front[0], side[0]} != {0, .55}:
            raise ValueError("One stone must occupy the shared corner")
    for face in zip(*KEEP_COURSES):
        # Include the joint against the corner stone, but skip exposed ends.
        joints = [[x for x in row[:-1] if x > 0] for row in face]
        for lower, upper in pairwise(joints):
            if any(abs(a-b) < .20 for a in lower for b in upper):
                raise ValueError("Keep corner has insufficiently staggered joints")
    # The two sides of the window opening are exposed edges, not mortar joints.
    joints = [[x for x in row[1:-1] if abs(x) != .546] for row in WALL]
    for lower, upper in pairwise(joints):
        if any(abs(a-b) < .20 for a in lower for b in upper):
            raise ValueError("Lancet wall has insufficiently staggered joints")


def check():
    check_corner()
    if len(FIRST) != 42 or len(VARIANTS) != 12 or any(len(names.split()) != 3 for _, names in GROUPS.values()):
        raise ValueError("Expected three of each new group and one of every original scenery kind")
    if len(RECIPES) != len(FIRST)+len(SECOND)+len(THIRD):
        raise ValueError("A model ID appears in multiple rounds")
    for i, collection in enumerate((SECOND, THIRD), 2):
        if len(collection) != 22 or {group for group, _, _ in collection.values()} != GROUPS.keys() | VARIANTS.keys():
            raise ValueError(f"Expected one new model of every kind in round {i}")
    shapes = set()
    for key, (group, _, _) in RECIPES.items():
        local = GAME / "models" / key
        glb = local / (key+".glb")
        card = json.loads((local / (key+".json")).read_text(encoding="utf8"))
        if not card["scenery"] or card["group"] != group or card["kind"] != key:
            raise ValueError("Mismatched model card for " + key)
        if not glb.read_bytes() == (OUT / glb.name).read_bytes() == (LIB / key / glb.name).read_bytes():
            raise ValueError("Stale copy of " + key)
        model = Glb(glb)
        if group == "pine_tree" and any(m.get("name") == "ice" for m in model.j["materials"]):
            raise ValueError("The Greywoods pine still carries snow")
        v, f = model.solid()
        if not np.isfinite(v).all() or abs(v[:, 2].max()-card["height_m"]) > .001 or len(f) != card["triangles"]:
            raise ValueError("Invalid mesh or dimensions for " + key)
        for _, mesh, _ in model.meshes():
            size = model.j["accessors"][mesh["attributes"]["POSITION"]]["count"]
            if model.array(mesh["indices"]).max() >= size:
                raise ValueError("Out-of-range mesh index in " + key)
            for attr in mesh["attributes"].values():
                data = model.array(attr)
                if len(data) != size or not np.isfinite(data).all():
                    raise ValueError("Invalid vertex attributes for " + key)
        shapes.add(sha256(v.tobytes()).digest())
        with Image.open(LIB / key / "preview.png") as preview:
            if preview.getbbox() is None:
                raise ValueError("Empty preview for " + key)
            preview.load()
    if len(shapes) != len(RECIPES):
        raise ValueError("Duplicate geometry")


def package(names, label=None):
    target = GAME / f"build/scenery-{label or len(names)}.zip"
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for key in names:
            for file in (key+".glb", key+".json", "preview.png"):
                archive.write(LIB / key / file, key+"/"+file)
    with ZipFile(target) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != len(names)*3:
            raise ValueError("Invalid archive")
    print(f"{len(names)} distinct models, cards and previews verified in {target}")


if __name__ == "__main__":
    check()
    package(FIRST)
    package(SECOND)
    package(FIRST | SECOND)
    package(THIRD, "round-3")
    package(RECIPES)
