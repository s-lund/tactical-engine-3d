"""Install the portrait recipes in the local 3D workshop and build their face variants.

Run with the workshop's Python and Blender. Pass style IDs for a partial rebuild.
The workshop and all its generated meshes live outside Git.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import portrait_styles


HERE = Path(__file__).resolve().parent
HEADS = HERE.parents[1] / "workshop-3d" / "heads"


def insert_before(path, anchor, hook):
    source = path.read_bytes()
    if hook.encode() in source.replace(b"\r\n", b"\n"):
        return
    if source.count(anchor.encode()) != 1:
        raise ValueError(f"Check the workshop version before adding portrait styles to {path}")
    newline = b"\r\n" if b"\r\n" in source else b"\n"
    addition = hook.encode().replace(b"\n", newline) + newline
    path.write_bytes(source.replace(anchor.encode(), addition + anchor.encode()))


def main():
    ids = list(portrait_styles.HAIR) + list(portrait_styles.BEARDS)
    chosen = sys.argv[1:] or ids
    if not set(chosen) <= set(ids):
        sys.exit("Choose from " + ", ".join(ids))
    shutil.copyfile(HERE / "portrait_styles.py", HEADS / "portrait_styles.py")
    insert_before(HEADS / "recipes.py", "COLOURS = {",
                  "import portrait_styles\nportrait_styles.names(HAIR, BEARDS)")
    insert_before(HEADS / "tools/bl/styles.py", "info = DO[KIND][STYLE]()",
                  "import portrait_styles\nportrait_styles.register(DO, sys.modules[__name__])")
    tool = [sys.executable, HEADS / "tools/heads.py"]
    subprocess.run([*tool, "styles", *chosen], check=True)
    subprocess.run([*tool, "store"], check=True)


if __name__ == "__main__":
    main()
