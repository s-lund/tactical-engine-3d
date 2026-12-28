"""Validate and zip this set only, using the local library and Godot copies."""
from hashlib import sha256
import json
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image

from build import GAME, GROUPS, LIB, OUT, RECIPES, VARIANTS, Glb


def check():
    if len(RECIPES) != 42 or len(VARIANTS) != 12 or any(len(names.split()) != 3 for _, names in GROUPS.values()):
        raise ValueError("Expected three of each new group and one of every original scenery kind")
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


if __name__ == "__main__":
    check()
    target = GAME / "build/scenery-42.zip"
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for key in RECIPES:
            for file in (key+".glb", key+".json", "preview.png"):
                archive.write(LIB / key / file, key+"/"+file)
    with ZipFile(target) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != len(RECIPES)*3:
            raise ValueError("Invalid archive")
    print(f"{len(RECIPES)} distinct models, cards and previews verified in {target}")
