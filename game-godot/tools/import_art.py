#!/usr/bin/env python3
"""Copies the other pictures and sounds the Godot version uses into game-godot/art.  Originals are only read; art/ is left out of Git.
python game-godot/tools/import_art.py"""
import json, os, re, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.dirname(HERE); PROJECT = os.path.dirname(GAME); J = os.path.join; OUT = J(GAME, "art"); PUBLIC = J(PROJECT, "map-visualizer", "public")
FLAT = '[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode={mode}\ncompress/lossy_quality=0.9\nmipmaps/generate=true\nprocess/fix_alpha_border=true\ndetect_3d/compress_to=0\n'

# The pictures of the story: places, people, items and pages to read, and how wide they are kept.
STORY = {"LOCATION_ART": ("places", None), "NPC_PORTRAITS": ("people", 384), "ITEM_ICONS": ("items", 128), "DOCUMENT_PAGES": ("pages", None)}
CAMPAIGN = ("blackmarsh", "scenes")


def new(src, dst):
    return not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)

def picture(src, dst, mode=1, size=None, quality=80):
    """mode 0: kept exactly, 1: small file, for pictures of the controls.  Without this note Godot would compress them for 3D, which shows in flat pictures."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if new(src, dst):
        im = Image.open(src)
        if size and im.width > size: im = im.convert("RGBA" if "A" in im.getbands() else "RGB").resize((size, round(im.height * size / im.width)), Image.Resampling.LANCZOS)
        im.save(dst, quality=quality)
    if not os.path.exists(dst + ".import"): open(dst + ".import", "w", newline="\n").write(FLAT.format(mode=mode))


def _save(dst, sound, rate):
    import array, wave
    with wave.open(dst, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(rate); f.writeframes(array.array("h", (int(max(-1, min(1, x)) * 32767) for x in sound)).tobytes())


def beds(folder, rate=32000):
    """The sounds the browser version works out while it runs (audioEngine.ts): wind, the hush of a room, crackling, rain as noise through a filter, each long enough for two breaths of the wind and closed to a ring; and the short tones of the controls."""
    import math
    os.makedirs(folder, exist_ok=True)
    long = round(rate * 2 / .14); over = rate // 2; state = 0x51a7b3cd; noise = []
    if not os.path.exists(J(folder, "bed_rain.wav")):
        for _ in range(long + over): state = (state * 1664525 + 1013904223) & 0xffffffff; noise.append(state / 0xffffffff * 2 - 1)
        for name, low, middle, q in (("wind", False, 260, 1.6), ("room", True, 145, 10 ** (1 / 20)), ("fire", False, 1650, 2.4), ("rain", False, 1850, .7)):      # Web Audio counts the Q of a low-pass in decibels
            out = []; x1 = x2 = y1 = y2 = 0.0
            for i, x in enumerate(noise):
                if i % 64 == 0:
                    w = math.tau * (middle + (95 * math.sin(math.tau * .14 * i / rate) if name == "wind" else 0)) / rate; c = math.cos(w); a = math.sin(w) / 2 / q; n = 1 + a
                    b0, b1, b2 = ((1 - c) / 2 / n, (1 - c) / n, (1 - c) / 2 / n) if low else (a / n, 0, -a / n); a1 = -2 * c / n; a2 = (1 - a) / n
                y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x; y2 = y1; y1 = y; out.append(y)
            for i in range(over): t = i / over; out[i] = out[i] * math.sin(t * math.pi / 2) + out[long + i] * math.cos(t * math.pi / 2)
            _save(J(folder, f"bed_{name}.wav"), out[:long], rate)

    def tone(kind, start, end, lasts, peak, attack=.008, delay=0.0):
        r = [0.0] * round(rate * delay); turn = 0.0
        for i in range(round(rate * lasts)):
            t = i / rate; turn += start * (end / start) ** (t / lasts) / rate; p = turn % 1
            r.append((math.sin(math.tau * p) if kind == "sine" else 4 * abs((p + .75) % 1 - .5) - 1) * (peak * t / attack if t < attack else peak * (.0001 / peak) ** ((t - attack) / (lasts - attack))))
        return r
    both = [tone("triangle", 523.25, 518, .34, .14), tone("sine", 698.46, 690, .36, .1, delay=.07)]
    _save(J(folder, "ui_reaction.wav"), [sum(x[i] for x in both if i < len(x)) for i in range(max(map(len, both)))], rate)
    _save(J(folder, "ui_end_turn.wav"), tone("triangle", 220, 165, .22, .12), rate)
    _save(J(folder, "ui_confirm.wav"), tone("triangle", 330, 440, .14, .1), rate)
    _save(J(folder, "drip.wav"), tone("sine", 980, 980 * 1.45, .14, .5, .01), rate)
    state = 7; click = []; y1 = y2 = x1 = x2 = 0.0
    for i in range(round(rate * .04)):
        state = (state * 1664525 + 1013904223) & 0xffffffff; x = state / 0xffffffff * 2 - 1; t = i / rate; w = math.tau * 950 * (420 / 950) ** min(1, t / .035) / rate; a = math.sin(w) / 4; n = 1 + a
        y = (a * x - a * x2 + 2 * math.cos(w) * y1 - (1 - a) * y2) / n; x2 = x1; x1 = x; y2 = y1; y1 = y
        click.append(y * (.06 * t / .002 if t < .002 else .06 * (.0001 / .06) ** min(1, (t - .002) / .033)))
    _save(J(folder, "ui_click.wav"), click, rate)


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


def traces(folder):
    """What fights leave on the ground: pools, sprays, splinters and burnt places, twice each, in white (the game colours them).  Shapes as in map-visualizer/components/BattleDecals.tsx."""
    import math, random
    from PIL import ImageChops, ImageDraw, ImageFilter
    S = 512; os.makedirs(folder, exist_ok=True)
    blank = lambda: Image.new("L", (S, S), 0)
    for v in (1, 2):
        r = random.Random(40 + v).random; around = lambda a, d: (S / 2 + math.cos(a) * d * S, S / 2 + math.sin(a) * d * S)
        def oval(d, x, y, rx, ry, turn, fill): d.polygon([(x + math.cos(t) * rx * math.cos(turn) - math.sin(t) * ry * math.sin(turn), y + math.cos(t) * rx * math.sin(turn) + math.sin(t) * ry * math.cos(turn)) for t in (i * math.pi / 12 for i in range(24))], fill=fill)
        pool = blank(); d = ImageDraw.Draw(pool)
        for i in range(13): x, y = around(i / 13 * math.tau + r() * .45, .04 + r() * .2); q = (.10 + r() * .12) * S; oval(d, x, y, q, q * (.7 + r() * .3), r() * 3, 255)
        pool = pool.filter(ImageFilter.GaussianBlur(9)).point(lambda p: 0 if p < 96 else min(235, (p - 96) * 4))
        d = ImageDraw.Draw(pool)
        for i in range(22): a = r() * math.tau; x, y = around(a, .27 + r() * .2); q = (.006 + r() * r() * .028) * S; oval(d, x, y, q * (1 + r()), q, a, 215)
        spray = blank(); d = ImageDraw.Draw(spray)
        for i in range(34): a = (r() - .5) * 1.35; k = r(); x, y = around(a, .02 + k * .45); q = (.03 - k * .02) * (.35 + r()) * S; oval(d, x, y, q * (1.6 + 2 * k), q, a, int(150 + r() * 90))
        bones = blank(); d = ImageDraw.Draw(bones)
        for i in range(60): x, y = around(r() * math.tau, r() * .42); q = (.003 + r() * .008) * S; oval(d, x, y, q, q * .7, r() * 3, int(90 + 120 * r()))
        for i in range(12):
            x, y = around(r() * math.tau, .05 + r() * .33); l = (.04 + r() * .07) * S; w = (.008 + r() * .009) * S; t = r() * math.pi; c, s = math.cos(t), math.sin(t); f = int(200 + r() * 50)
            oval(d, x, y, l, w, t, f)
            for e in (-1, 1): oval(d, x + c * l * e - s * w * .7, y + s * l * e + c * w * .7, w * 1.3, w * 1.3, 0, f); oval(d, x + c * l * e + s * w * .7, y + s * l * e - c * w * .7, w * 1.3, w * 1.3, 0, f)
        burnt = blank(); d = ImageDraw.Draw(burnt)
        for i in range(46): a = i / 46 * math.tau + r() * .2; l = .2 + r() * .27; w = .02 + r() * .05; d.polygon([around(a - w * 2, .05), around(a, l), around(a + w * 2, .05)], fill=int(60 + 80 * r()))
        core = blank(); d = ImageDraw.Draw(core)
        for i in range(40): q = .36 * (1 - i / 40) * S; oval(d, S / 2, S / 2, q, q * .94, v, int(235 * (i / 40) ** .7))
        burnt = ImageChops.lighter(burnt.filter(ImageFilter.GaussianBlur(5)), core.filter(ImageFilter.GaussianBlur(10)))
        grain = Image.effect_noise((S // 4, S // 4), 90).resize((S, S), Image.Resampling.BICUBIC).point(lambda p: min(255, 120 + p))
        for name, m in (("pool", pool), ("spray", spray), ("bones", bones), ("scorch", ImageChops.multiply(burnt, grain))):
            out = J(folder, f"{name}_{v}.png"); light = Image.new("L", (S, S), 255) if name != "bones" else m.point(lambda p: 150 + p * 105 // 255)
            Image.merge("RGBA", (light, light, light, m.filter(ImageFilter.GaussianBlur(1)))).resize((256, 256), Image.Resampling.LANCZOS).save(out); open(out + ".import", "w", newline="\n").write(FLAT.format(mode=0))
    r = random.Random(9).random; glow = Image.new("RGB", (S, S)); d = ImageDraw.Draw(glow)
    for i in range(170): a = r() * math.tau; l = r() ** .7 * .34 * S; q = 1.2 + r() * 3.4; x, y = S / 2 + math.cos(a) * l, S / 2 + math.sin(a) * l; k = r(); d.ellipse((x - q, y - q, x + q, y + q), fill=(255, int(70 + 90 * k), int(10 + 40 * k)))
    out = J(folder, "embers.png"); ImageChops.lighter(glow, glow.filter(ImageFilter.GaussianBlur(6))).resize((256, 256), Image.Resampling.LANCZOS).save(out); open(out + ".import", "w", newline="\n").write(FLAT.format(mode=0))


if __name__ == "__main__":
    n = 0; index = json.load(open(J(PROJECT, "assets_index.json"), encoding="utf8"))
    for k in ("albedo", "normal", "rough_height"): picture(J(PUBLIC, "textures", "terrain", f"terrain_{k}_atlas.webp"), J(OUT, "ground", k + ".png"), 0); n += 1
    creatures = {b["id"] for e in index.values() if isinstance(e, dict) for b in e.get("frontend_bindings", []) if b["group"] == "PORTRAITS"}
    for path, e in index.items():
        if not isinstance(e, dict): continue
        if e.get("role") == "portrait" and e.get("category") == "player_portrait":
            pid = e.get("portrait_id")
            if isinstance(pid, str) and pid: picture(J(PROJECT, "assets", path), J(OUT, "portraits", pid + ".webp"), 1, 384); n += 1
        for b in e.get("frontend_bindings", []):
            if b["group"] == "PORTRAITS": picture(J(PROJECT, "assets", path), J(OUT, "portraits", b["id"] + ".webp"), 1, 384); n += 1
            if b["group"] == "PROJECTILES": picture(J(PROJECT, "assets", path), J(OUT, "projectiles", b["id"] + ".png"), 0); n += 1
            if b["group"] == "ABILITY_ICONS": picture(J(PROJECT, "assets", path), J(OUT, "icons", b["id"] + ".webp"), 1, 128); n += 1
            if b["group"] in STORY: folder, size = STORY[b["group"]]; picture(J(PROJECT, "assets", path), J(OUT, folder, b["id"] + ".webp"), 1, size, 92); n += 1
            if b["group"] == "NPC_PORTRAITS" and path.startswith("sprites/portraits/"):      # the regions of the campaign name them by their folder
                who = path.split("/")[2]
                if who not in creatures: picture(J(PROJECT, "assets", path), J(OUT, "portraits", who + ".webp"), 1, 384); n += 1
    for f in os.listdir(J(PUBLIC, "assets", "site-maps")): picture(J(PUBLIC, "assets", "site-maps", f), J(OUT, "maps", f[:-4] + ".webp"), 1, None, 92); n += 1
    for top in CAMPAIGN:      # the server names these pictures by their address: /assets/blackmarsh/inn.png lies in art/campaign/blackmarsh/inn.webp
        for d, _, files in os.walk(J(PROJECT, "assets", top)):
            for f in sorted(files):
                if f.endswith((".png", ".webp", ".jpg")): picture(J(d, f), J(OUT, "campaign", os.path.relpath(d, J(PROJECT, "assets")), os.path.splitext(f)[0] + ".webp"), 1, None, 92); n += 1
    for room in sorted(os.listdir(J(PROJECT, "assets", "sprites", "terrain", "ground"))): picture(J(PROJECT, "assets", "sprites", "terrain", "ground", room, room + "_tile.png"), J(OUT, "floors", room + ".png"), 0); n += 1
    picture(J(PROJECT, "assets", "sprites", "abilities", "areas", "wall_of_ice.png"), J(OUT, "areas", "wall_of_ice.png"), 0); n += 1
    blades(J(OUT, "ground", "blades.png")); traces(J(OUT, "effects")); n += 9
    os.makedirs(J(OUT, "sfx"), exist_ok=True)
    for f in os.listdir(J(PUBLIC, "sfx")): shutil.copy2(J(PUBLIC, "sfx", f), J(OUT, "sfx", f)); n += 1
    beds(J(OUT, "sfx")); n += 9
    print(n, "pictures and sounds")
