#!/usr/bin/env python3
"""Copies the other pictures and sounds the Godot version uses into game-godot/art.  Originals are only read; art/ is left out of Git.
python game-godot/tools/import_art.py"""
import json, os, re, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.dirname(HERE); PROJECT = os.path.dirname(GAME); J = os.path.join; OUT = J(GAME, "art"); PUBLIC = J(PROJECT, "map-visualizer", "public")
FLAT = '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode={mode}\ncompress/lossy_quality=0.9\nmipmaps/generate=true\nprocess/fix_alpha_border=true\ndetect_3d/compress_to=0\n'


def new(src, dst):
    return not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)

def picture(src, dst, mode=1, size=None):
    """mode 0: kept exactly, 1: small file, for pictures of the controls.  Without this note Godot would compress them for 3D, which shows in flat pictures."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if new(src, dst):
        im = Image.open(src)
        if size and im.width > size: im = im.convert("RGBA" if "A" in im.getbands() else "RGB").resize((size, round(im.height * size / im.width)), Image.Resampling.LANCZOS)
        im.save(dst)
    if not os.path.exists(dst + ".import"): open(dst + ".import", "w", newline="\n").write(FLAT.format(mode=mode))


def blades(dst):
    """The tufts of dead grass: bent strokes, as the demo draws them."""
    import random
    from PIL import ImageDraw
    r = random.Random(5).random; Z = 8; im = Image.new("RGBA", (256 * Z, 128 * Z), (104, 101, 66, 0)); d = ImageDraw.Draw(im)
    for _ in range(46):
        a = 60 + r() * 136; l = 34 + r() * 86 * (1 - abs(a - 128) / 130); b = (r() - .5) * 40 + (a - 128) * .35; c = r(); w = 1.5 + r() * 1.6; p = []
        for i in range(25): t = i / 24; p.append(((a + b * (.3 * t * (1 - t) + t * t)) * Z, (128 - l * (1.2 * t * (1 - t) + t * t)) * Z))
        d.line(p, fill=(int(86 + 50 * c), int(84 + 46 * c), int(56 + 34 * c), 255), width=round(w * Z), joint="curve")
    im = im.resize((256, 128), Image.Resampling.BOX); os.makedirs(os.path.dirname(dst), exist_ok=True); im.save(dst); open(dst + ".import", "w", newline="\n").write(FLAT.format(mode=0))


if __name__ == "__main__":
    n = 0; index = json.load(open(J(PROJECT, "assets_index.json"), encoding="utf8"))
    for k in ("albedo", "normal", "rough_height"): picture(J(PUBLIC, "textures", "terrain", f"terrain_{k}_atlas.webp"), J(OUT, "ground", k + ".png"), 0); n += 1
    for path, e in index.items():
        if not isinstance(e, dict): continue
        for b in e.get("frontend_bindings", []):
            if b["group"] == "PORTRAITS": picture(J(PROJECT, "assets", path), J(OUT, "portraits", b["id"] + ".webp"), 1, 384); n += 1
            if b["group"] == "PROJECTILES": picture(J(PROJECT, "assets", path), J(OUT, "projectiles", b["id"] + ".png"), 0); n += 1
            if b["group"] == "ABILITY_ICONS": picture(J(PROJECT, "assets", path), J(OUT, "icons", b["id"] + ".webp"), 1, 128); n += 1
    blades(J(OUT, "ground", "blades.png")); n += 1
    os.makedirs(J(OUT, "sfx"), exist_ok=True)
    for f in os.listdir(J(PUBLIC, "sfx")): shutil.copy2(J(PUBLIC, "sfx", f), J(OUT, "sfx", f)); n += 1
    print(n, "pictures and sounds")
