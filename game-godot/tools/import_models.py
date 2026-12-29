#!/usr/bin/env python3
"""Brings figures, scenery and drawings into the Godot version.
python game-godot/tools/import_models.py                     all: 23 models, drawings of all 80 kinds, then lets Godot read them
python game-godot/tools/import_models.py troll fighter       only these
      --models or --sprites   only that half            --no-godot   do not start Godot at the end

Models: the light copies in workshop-3d/battle-map/assets, with their movements packed in, go to game-godot/models/<kind>/<kind>.glb with a card <kind>.json.  A model that somebody else delivered in that
form is not touched: only the kinds listed in FIGURES and MODELS below are written, and only while the card's `source` still says it came from here (--force writes anyway).
Drawings: game-godot/sprites/<kind>/<pose>.webp, eight views side by side, with a card sprite.json.  The 23 finished kinds have cut sheets in the workshop; the others are cut from assets/sprites/**/source_renders in
the same way.  assets/sprites is only read.  Both folders are left out of Git; this script brings them back.  Needs numpy, scipy and Pillow."""
import concurrent.futures as cf, glob, json, os, re, shutil, subprocess, sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.dirname(HERE); PROJECT = os.path.dirname(GAME); J = os.path.join; SHOP = J(PROJECT, "workshop-3d"); LIGHT = J(SHOP, "battle-map", "assets"); ART = J(PROJECT, "assets", "sprites")
sys.path[:0] = [HERE, J(SHOP, "battle-map", "tools")]
from glb import Glb, textures
from kinds import CUT, GREEN, KINDS, POSES, SCENERY, STAND
import moves as M

FIGURES = {**{k: "heroes" for k in "fighter barbarian cleric ranger mage elf_rogue".split()}, **{k: "monsters" for k in "goblin_spear goblin_club_shield goblin_shaman orc_warrior troll wild_shape_wolf".split()}}
MODELS = {k: "lantern_post" if k == "hanging_lantern" else k for k in SCENERY}
SOURCE = lambda kind: "workshop-3d/library/" + ("characters" if FIGURES.get(kind) == "heroes" else "monsters" if kind in FIGURES else "scenery") + "/" + MODELS.get(kind, kind)
HIDDEN = .001      # a thing that is not there has this size: a size of nothing cannot be turned


def bindings():
    """kind -> pose -> the sheet of the game, from the manifest of all pictures."""
    out = {}
    for path, e in json.load(open(J(PROJECT, "assets_index.json"), encoding="utf8")).items():
        for b in e.get("frontend_bindings", []) if isinstance(e, dict) else []:
            if b["group"] in ("IDLE", "POSES"): out.setdefault(b["id"], {})[b.get("pose", "idle")] = path
    return out


# ---------------------------------------------------------------- figures
def place(q, p): return dict(rotation=[float(x) for x in M.unit(np.asarray(q, float))], translation=[float(x) for x in p])

def steady(q):
    q = M.unit(np.asarray(q, float)).copy(); q[1:] *= np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))[:, None]; return q

def grade(g, by):
    """The monsters' colours were set by eye against their drawings: contrast, saturation, red, green, blue.  The demo does it while drawing; here it goes into the pictures, so that a model looks right wherever it is shown."""
    c, sat, tint = by[0], by[1], np.array(by[2:]); lum = np.array([.2126, .7152, .0722]); lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); back = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
    def full(x): x = tint * np.maximum(x, 1e-4) ** c; return np.clip((x * lum).sum(-1, keepdims=True) * (1 - sat) + x * sat, 0, 1)
    seen = {}
    for m in g.g["materials"]:
        p = m.setdefault("pbrMetallicRoughness", {}); f = np.array(p.get("baseColorFactor", [1, 1, 1, 1.]))
        if "baseColorTexture" in p:
            i = g.g["textures"][p["baseColorTexture"]["index"]]["source"]
            if i not in seen: im = g.picture(i); a = np.asarray(im.convert("RGB")) / 255.; g.set_picture(i, Image.fromarray((back(full(lin(a))) * 255).round().astype(np.uint8))); seen[i] = 1
            f[:3] = np.maximum(f[:3], 1e-4) ** c
        elif not any("COLOR_0" in q["attributes"] and q.get("material") is not None and g.g["materials"][q["material"]] is m for x in g.g["meshes"] for q in x["primitives"]): f[:3] = full(f[:3])
        p["baseColorFactor"] = f.tolist()
    for x in g.g["meshes"]:
        for q in x["primitives"]:
            if "COLOR_0" not in q["attributes"]: continue
            col = g.read(q["attributes"]["COLOR_0"]).astype(float); own = "baseColorTexture" not in g.g["materials"][q["material"]]["pbrMetallicRoughness"]; col[:, :3] = full(col[:, :3]) if own else np.maximum(col[:, :3], 1e-4) ** c
            q["attributes"]["COLOR_0"] = g.write((np.clip(col, 0, 1) * 65535).round().astype(np.uint16), f"VEC{col.shape[1]}", True)

def bake_shape(g, mesh, shape):
    """Sets a handle or shield to the fist that holds it for good.  Shapes that move (the drawn bow) stay."""
    m = g.g["meshes"][mesh]; names = m.get("extras", {}).get("targetNames", []); stay = [i for i, n in enumerate(names) if n not in shape and n == "drawn"]
    for p in m["primitives"]:
        ts = p.get("targets", [])
        for k in ("POSITION", "NORMAL"):
            a = g.read(p["attributes"][k]).astype(float)
            for i, n in enumerate(names):
                if n in shape and k in ts[i]: a = a + shape[n] * g.read(ts[i][k])
            p["attributes"][k] = g.write((a if k == "POSITION" else M.unit(a)).astype(np.float32), "VEC3", bounds=k == "POSITION")
        if stay: p["targets"] = [ts[i] for i in stay]
        else: p.pop("targets", None)
    m.pop("weights", None); m.pop("extras", None)
    if stay: m["weights"] = [0.] * len(stay); m["extras"] = dict(targetNames=[names[i] for i in stay])
    return [names[i] for i in stay]

def newest(card):
    """The heroes' fights from the recordings of the bodies: some were solved again after the demo had taken its copies, and three heroes could not get up there."""
    if card.get("type") in ("male", "female", "dwarf"):
        new = json.load(open(J(SHOP, "bodies", "out", "attacks", f"{card['type']}_{card['height']}.json"), encoding="utf8")); assert new["fps"] == card["fps"]
        for k in [*card["attacks"], "defend", "hit", "down", "rise"]: card["clips"][k] = new["clips"][f"{card['weapons']}/{k}"]
        card["held"] = json.load(open(J(SHOP, "bodies", "out", "holds.json"), encoding="utf8"))["holds"][card["type"]][card["height"]][card["weapons"]]["held"]
    return card

def movements(g, fig, card, bones, slots, lids=()):
    """Writes everything a figure can do as animations into g.  slots: the things in its hands.  Returns what its card says about them, and weapons that go far from the hand."""
    nodes = g.g["nodes"]; idle, T = fig.idle(); walk, Tw, far = fig.walk(); first = fig.first
    def track(an, node, path, t, v):
        v = np.asarray(v, float); v = steady(v) if path == "rotation" else v; still = np.abs(v - v[:1]).max() < (2e-4 if path == "rotation" else 2e-5); step = path == "scale"
        if still: t, v = t[:1] * 0, v[:1]
        elif step: keep = np.r_[True, (v[1:] != v[:-1]).any(1)]; t, v = t[keep], v[keep]      # only where it changes
        out = g.write((v * 32767).round().astype(np.int16), "VEC4", True) if path == "rotation" else g.write(v.astype(np.float32), "SCALAR" if path == "weights" else "VEC3")
        an["samplers"].append(dict(input=clock(t), output=out, interpolation="STEP" if step else "LINEAR")); an["channels"].append(dict(sampler=len(an["samplers"]) - 1, target=dict(node=node, path=path)))
    clocks = {}
    def clock(t):
        k = t.astype(np.float32).tobytes()
        if k not in clocks: clocks[k] = g.write(t.astype(np.float32), "SCALAR", bounds=True)
        return clocks[k]
    def movement(name, p, t, items, rows, shut=None):
        an = dict(name=name, samplers=[], channels=[]); clock(t)
        for i in sorted(bones): track(an, i, "rotation", t, p.rot[i])
        track(an, fig.top, "translation", t, p.pos[fig.top])
        for s in slots:
            k = next((e for e in items if e and e["item"] == s["item"] and e["bone"] == s["bone"]), None) or next((e for e in items if e and e["item"] == s["item"]), None); there = np.ones(len(t), bool)
            if k: q, at = k["place"][rows, 3:], k["place"][rows, :3]
            elif s["h"]: q, at = [s["h"]["rotation_xyzw"]] * len(t), [s["h"]["position"]] * len(t)
            else: q, at, there = [[0, 0, 0, 1.]] * len(t), [[0, 0, 0.]] * len(t), ~there
            if k and k["seen"] and len(rows) == len(t) and rows[-1] > 0: there = (t >= k["seen"][0]) & (t < k["seen"][1])
            elif k and k["seen"]: there = np.full(len(t), k["seen"][0] <= 0, bool)
            track(an, s["node"], "rotation", t, q); track(an, s["node"], "translation", t, at)
            if not s["h"]: track(an, s["node"], "scale", t, np.where(there, 1., HIDDEN)[:, None].repeat(3, 1))
            for shape in s["moving"]: track(an, s["mesh"], "weights", t, (k["shape"][shape][rows] if k and shape in k["shape"] else np.zeros(len(t)))[:, None])
        for e in lids: track(an, e, "scale", t, np.where(t >= shut if shut is not None else t < -1, HIDDEN, 1.)[:, None].repeat(3, 1))
        g.g["animations"].append(an)
    said = {}
    n = idle.n; movement("idle", idle, np.linspace(0, T, n), first["items"], np.zeros(n, int)); said["idle"] = dict(title="Standing", seconds=round(T, 3))
    n = walk.n; movement("walk", walk, np.linspace(0, Tw, n), first["items"], np.zeros(n, int)); said["walk"] = dict(title="Walking", seconds=round(Tw, 3), metres=round(float(far), 3))
    names = {**{a: "attack" if i == 0 else f"attack_{i + 1}" for i, a in enumerate(card["attacks"])}, "defend": "defend", "hit": "hit", "down": "down", "rise": "rise"}; checks = []
    for a, name in names.items():
        c = fig.clips.get(a)
        if not c: continue
        rows = np.arange(c["frames"]); hit = list(c["hit"])
        if c.get("stay"):      # the guard that waits: raised, struck, lowered; the quiet time between is cut out
            i, k = (round(x * c["fps"]) for x in c["stay"][:2]); rows = np.r_[rows[:i], rows[k:]]; hit = [round(h - (k - i) / c["fps"], 3) for h in hit]
        t = np.arange(len(rows)) / c["fps"]; p, _ = fig.pose(c, rows); movement(name, p, t, c["items"], rows, .8 if a == "down" else None)
        said[name] = dict(title=c["name"], seconds=round(float(t[-1]), 3), **(dict(hit=hit) if hit else {}))
        if a == "down":      # from when on it lies still: the last moment at which a bone still turns by more than half a degree
            off = np.max([2 * np.degrees(np.arccos(np.clip(np.abs((p.rot[i] * p.rot[i][-1:]).sum(1)), 0, 1))) for i in bones], 0); said[name]["lies"] = float(c["lies"][0]) if c.get("lies") else round(float(t[min(len(t) - 1, np.flatnonzero(off > .5)[-1] + 1)]), 3)
        for s in slots:      # a weapon that leaves the hand
            k = next((e for e in c["items"] if e and e["item"] == s["item"] and e["bone"] == s["bone"]), None) or next((e for e in c["items"] if e and e["item"] == s["item"]), None)
            if k and s["h"] and a not in ("down", "rise"): d = np.linalg.norm(k["place"][rows, :3], axis=1).max(); checks.append(f"{name}/{s['item']} {d:.2f}") if d > .35 else None
    return said, checks, idle


def figure(kind):
    folder = FIGURES[kind]; card = newest(json.load(open(J(LIGHT, folder, kind + ".json"), encoding="utf8"))); g = Glb(J(LIGHT, folder, kind + ".glb")); nodes = g.g["nodes"]; bones = set(g.g["skins"][0]["joints"]); fig = M.Figure(nodes, card); ix = fig.ix
    if card.get("grade"): grade(g, card["grade"])
    first = fig.first

    # ---- weapons: each in a slot below its bone, which the movements move
    slots = []; things = [(h["item"], h["bone"], h) for h in card["held"]] + ([("arrow", first["items"][1]["bone"], None)] if card["weapons"] == "bow" else [])
    for item, bone, h in things:
        mesh = g.take(Glb(J(LIGHT, "heroes", "held", item + ".glb")), 0); moving = bake_shape(g, mesh, (h or {}).get("shape", {})); nodes.append(dict(name=item, mesh=mesh)); at = place(h["rotation_xyzw"], h["position"]) if h else dict(scale=[HIDDEN] * 3)
        nodes.append(dict(name=f"slot_{item}", children=[len(nodes) - 1], **at)); nodes[ix[bone]].setdefault("children", []).append(len(nodes) - 1); slots.append(dict(item=item, bone=bone, h=h, node=len(nodes) - 1, mesh=len(nodes) - 2, moving=moving))
    # ---- eyes that close in death (the wolf): taken from the skin and hung below the head, so that a movement can hide them
    lids = []
    if fig.beast:
        inverse = g.read(g.g["skins"][0]["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); joints = g.g["skins"][0]["joints"]
        for n, x in list(enumerate(nodes)):
            if x.get("name") not in card.get("eyes", []): continue
            for p in g.g["meshes"][x["mesh"]]["primitives"]:
                a = p["attributes"]; j = g.read(a["JOINTS_0"]); w = g.read(a["WEIGHTS_0"]); bone = int(j[0][w[0].argmax()]); assert (np.take_along_axis(j, w.argmax(1)[:, None], 1) == bone).all() and w.max(1).min() > .99, "an eye that is not fixed to one bone"
                I = inverse[bone]; a["POSITION"] = g.write((g.read(a["POSITION"]) @ I[:3, :3].T + I[:3, 3]).astype(np.float32), "VEC3", bounds=True); a["NORMAL"] = g.write(M.unit(g.read(a["NORMAL"]) @ I[:3, :3].T).astype(np.float32), "VEC3"); del a["JOINTS_0"], a["WEIGHTS_0"]
            x.pop("skin", None); up = next(y for y in nodes if n in y.get("children", [])); up["children"].remove(n); nodes[joints[bone]].setdefault("children", []).append(n); lids.append(n)

    said, checks, idle = movements(g, fig, card, bones, slots, lids)
    for i in bones: nodes[i] |= place(idle.rot[i][0], idle.pos[i][0])      # without a movement it stands in its hold
    root = nodes[g.g["scenes"][0]["nodes"][0]]; root["translation"] = [a + b for a, b in zip(root.get("translation", [0, 0, 0]), (0, fig.lift, 0))]

    # ---- card
    points = {}
    if card.get("muzzle"): points["shoot"] = dict(bone=card["muzzle"]["bone"], at=[round(x, 4) for x in card["muzzle"]["at"]])
    elif card["weapons"] == "bow": points["shoot"] = dict(bone="hand_l", at=[0, 0, 0])
    elif card["weapons"] == "staff": e = first["items"][0]; r = round(first["hit"][0] * first["fps"]); points["shoot"] = dict(bone="hand_r", at=[round(float(x), 4) for x in M.rot(e["place"][r, 3:], np.array([0, .75, 0])) + e["place"][r, :3]])
    g.g["asset"]["generator"] = "game-godot import_models"; low, high = extent(g, idle, fig.lift); return g, said, points, high, low, checks


def extent(g, pose, lift):
    """Lowest and highest point of the skin in the first moment of standing, weapons left out."""
    skin = g.g["skins"][0]; I = g.read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); one = lambda i: (np.stack([pose.at(i, v)[0] for v in np.eye(3)], 1) - pose.at(i)[0][:, None], pose.at(i)[0]); B = [one(i) for i in skin["joints"]]; low, high = 9., -9.
    for n in g.g["nodes"]:
        if "skin" not in n or "mesh" not in n: continue
        for p in g.g["meshes"][n["mesh"]]["primitives"]:
            a = p["attributes"]; v = g.read(a["POSITION"])[::3]; j = g.read(a["JOINTS_0"])[::3]; w = g.read(a["WEIGHTS_0"])[::3]; y = np.zeros(len(v))
            for k in range(4):
                Y = np.stack([(R @ I[b][:3, :3])[1] for b, (R, _) in enumerate(B)]); y0 = np.array([(R @ I[b][:3, 3])[1] + t[1] for b, (R, t) in enumerate(B)]); y += w[:, k] * ((Y[j[:, k]] * v).sum(1) + y0[j[:, k]])
            low, high = min(low, y.min() + lift), max(high, y.max() + lift)
    return float(low), float(high)


def model(kind, force=False):
    out = J(GAME, "models", kind); path = J(out, kind + ".json"); old = json.load(open(path, encoding="utf8")) if os.path.exists(path) else {}
    if old and old.get("source") != SOURCE(kind) and not force: return f"{kind}: left alone, it comes from {old.get('source')}"
    checks, low = [], 0.
    if kind in FIGURES: g, said, points, tall, low, checks = figure(kind)
    else:
        g = Glb(J(LIGHT, "scenery", MODELS[kind] + ".glb")); s = json.load(open(J(LIGHT, "scenery", "scenery.json"), encoding="utf8"))[MODELS[kind]]; said, tall = {}, s["tall"]; points = dict(flame=dict(at=s["light"])) if s.get("light") else {}
    size = g.save(J(out, kind + ".glb")); tri = sum(g.g["accessors"][p["indices"]]["count"] // 3 for m in g.g["meshes"] for p in m["primitives"]); n = KINDS[kind][2]
    sheets = bindings()[kind]; card = dict(kind=kind, title=KINDS[kind][0], height_m=round(tall, 2), footprint=[n, n], triangles=tri, version=old.get("version", 1), source=SOURCE(kind), sprite=os.path.dirname(sheets["idle"]).removeprefix("sprites/"), show=old.get("show", "3d"), animations=said, points=points, vertex_shade=any("COLOR_0" in p["attributes"] for m in g.g["meshes"] for p in m["primitives"]))
    with open(path, "w", encoding="utf8", newline="\n") as f: json.dump(card, f, indent=1, ensure_ascii=False)
    return f"{kind}: {size / 1e6:.1f} MB, {tri} triangles, {tall:.2f} m, feet at {100 * low:.1f} cm, {len(said)} movements" + (f"  CHECK weapons far from the hand: {', '.join(checks)}" if checks else "")


# ---------------------------------------------------------------- drawings
def views(sheet):
    """The eight full drawings behind a sheet of the game, or None."""
    folder, name = os.path.split(J(PROJECT, "assets", sheet)); stem = name.replace("_spritesheet_2048x256.png", ""); f = [J(folder, "source_renders", f"{stem}_{i}_{v}.png") for i, v in enumerate("S SW W NW N NE E SE".split())]
    return f if all(map(os.path.exists, f)) else None

def small(sheet): im = Image.open(J(PROJECT, "assets", sheet)).convert("RGBA"); return [im.crop((256 * i, 0, 256 * i + 256, 256)) for i in range(8)]

WAYS = dict(light=(13, 4, 2.6), dark=(4, 7, 0), wispy=(13, 2.2, 2.6), solid=(13, 4, 0), cloak=(8, 5, 0))      # how dark the ground may be, how narrow it may get, how black a closed-in patch must be: see cut() in the workshop's sprites.py

def way_of(kind, sheet):
    """Dark clothes on black ground need care, or the ground eats holes into them.  Light creatures the opposite: the gaps between legs have to open."""
    import sprites as S
    if kind in CUT: return kind, CUT[kind]
    f = views(sheet)
    if not f: return kind, "light"
    a = np.asarray(S.cut(f[7], *WAYS["dark"])).astype(float); return kind, "dark" if np.median(a[..., :3].max(-1)[a[..., 3] > 127]) < 52 else "light"

def cut_flame(path, most=13, thin=2.2, closed=14.0, glow=48):
    """Cuts fiery/glowing figures whose black ground carries a faint dark-orange bloom."""
    from scipy import ndimage as nd
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32); top = a.max(-1); chroma = top - a.min(-1)
    dark = ((top <= most) & (chroma <= 10)) | ((top <= glow) & (a[..., 2] <= 8) & (a[..., 1] <= 18) & (a[..., 0] >= a[..., 1]))
    core = nd.distance_transform_edt(np.pad(dark, 1, constant_values=True))[1:-1, 1:-1] > thin
    lab, n = nd.label(core); ids = np.arange(1, n + 1); edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    if n:
        area = nd.sum(core, lab, ids); mean = nd.mean(top, lab, ids); big = a.shape[0] * a.shape[1] * .0003; edge |= {int(i) for i, s, m in zip(ids, area, mean) if s > big and m < closed}
    solid = ~((nd.distance_transform_edt(~np.isin(lab, list(edge))) < thin + 1.5) & dark); lab, n = nd.label(solid)
    if n > 1: s = nd.sum(solid, lab, np.arange(1, n + 1)); solid &= np.isin(lab, 1 + np.flatnonzero(s > max(60, s.max() * .0012)))
    al = np.clip(nd.gaussian_filter(solid.astype(np.float32), .8) * 1.6 - .3, 0, 1); ys, xs = np.where(al > .3); box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return Image.fromarray(np.dstack([a, al * 255]).round().astype(np.uint8), "RGBA").crop(box)

def cut_view(a):
    """One drawing without its black ground, or the small one of the game where there is no full one."""
    import sprites as S
    path, sheet, i, way = a
    if path: return cut_flame(path) if way == "flame" else S.cut(path, *WAYS[way])
    own = small(sheet)[i]; return own.crop(own.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox())

def drawing(kind, cut):
    """One card and the sheets of a kind.  cut: pose -> eight pictures."""
    import sprites as S
    title, metres, n = KINDS[kind]; high = 640 if metres > 4 else 480 if metres > 2.3 else 400 if metres > 1 else 260; out = J(GAME, "sprites", kind); os.makedirs(out, exist_ok=True); px = metres / high; poses, note = {}, []
    area = lambda ims: np.median([np.asarray(i.getchannel("A")).astype(float).sum() / 255 / i.height ** 2 for i in ims]); base = area(cut["idle"])
    for pose, ims in cut.items():
        f = 1. if pose == "idle" else POSES.get(kind, {}).get(pose) or float(np.clip(np.sqrt(base / area(ims)), .3, 1.25)); h = round(high * f); mid = float(np.median([im.height for im in ims])); a = [S.scaled(im, h / im.height if pose in ("idle", "downed") else h / (.5 * im.height + .5 * mid)) for im in ims]
        left = max(S.feet(x) for x in a); right = max(x.shape[1] - S.feet(x) for x in a); w = 4 * int(np.ceil((2 * max(left, right) + 8) / 4)); H = 4 * int(np.ceil((max(x.shape[0] for x in a) + S.FOOT + 6) / 4)); sheet = np.zeros((H, 8 * w, 4), np.uint8)
        for i, x in enumerate(a): x0 = round(w * i + w / 2 - S.feet(x)); y0 = H - S.FOOT - x.shape[0]; sheet[y0:y0 + x.shape[0], x0:x0 + x.shape[1]] = x
        if kind in GREEN: sheet[..., 1] = np.minimum(sheet[..., 1], np.maximum(sheet[..., 0], sheet[..., 2]))
        Image.fromarray(sheet, "RGBA").save(J(out, pose + ".webp"), quality=90, alpha_quality=95, method=3); poses[pose] = dict(w=w, h=H); note.append(f"{pose} {f:.2f}")
    return card_of(kind, px, S.FOOT, poses), ", ".join(note)

def card_of(kind, px, foot, poses):
    title, metres, n = KINDS[kind]; c = dict(kind=kind, title=title, height_m=metres, footprint=[n, n], scenery=kind in SCENERY, px=round(px, 6), foot=foot, **{**dict(front=.12, round=.17, shade=.8, sway=0), **STAND.get(kind, {})}, poses=poses)
    with open(J(GAME, "sprites", kind, "sprite.json"), "w", encoding="utf8", newline="\n") as f: json.dump(c, f, indent=1)
    return c

def drawings(kinds, pool):
    sheets = bindings(); ready = json.load(open(J(LIGHT, "sprites", "sprites.json"), encoding="utf8")); todo, ways, way, low = {}, {}, {}, []
    for k in kinds:
        if k in ready:      # finished: copied
            e = ready[k]; os.makedirs(J(GAME, "sprites", k), exist_ok=True)
            for pose, s in e["poses"].items(): shutil.copyfile(J(LIGHT, "sprites", s["file"]), J(GAME, "sprites", k, pose + ".webp"))
            card_of(k, e["px"], e["foot"], {p: dict(w=s["w"], h=s["h"]) for p, s in e["poses"].items()}); print(f"{k}: {len(e['poses'])} finished sheets"); continue
        ways[k] = pool.submit(way_of, k, sheets[k]["idle"])
    for k, w in ways.items():
        way[k] = w.result()[1]
        for pose, sheet in sheets[k].items(): f = views(sheet); low += [] if f else [f"{k} {pose}"]; todo |= {(k, pose, i): pool.submit(cut_view, (f and f[i], sheet, i, way[k])) for i in range(8)}
    got = {}
    for (k, pose, i), r in todo.items(): got.setdefault(k, {}).setdefault(pose, []).append(r.result())
    jobs = {k: pool.submit(drawing, k, dict(sorted(c.items(), key=lambda x: x[0] != "idle"))) for k, c in got.items()}
    for k, r in jobs.items(): print(f"{k} ({way[k]}): {r.result()[1]}", flush=True)
    if low: print("No full drawing, enlarged from the small sheet:", ", ".join(low))


def godot():
    """Where Godot 4.7 is: GODOT, the search path, or where winget puts it."""
    found = [os.environ.get("GODOT"), shutil.which("godot"), shutil.which("godot_console"), *sorted(glob.glob(J(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages", "GodotEngine*", "Godot*console.exe")), reverse=True)]; return next((f for f in found if f and os.path.exists(f)), None)


if __name__ == "__main__":
    a = sys.argv[1:]; words = [x for x in a if not x.startswith("--")]; both = "--models" not in a and "--sprites" not in a
    if not os.path.isdir(LIGHT): sys.exit("workshop-3d/ is not here.  It is too large for Git; see workshop-3d/MOVED.md or ask for a copy.")
    wrong = [w for w in words if w not in KINDS]
    if wrong: sys.exit(f"No such kind: {', '.join(wrong)}")
    with cf.ProcessPoolExecutor(max(2, min(24, (os.cpu_count() or 4) * 3 // 4))) as pool:
        if both or "--models" in a:
            for s in pool.map(model, [k for k in [*FIGURES, *MODELS] if not words or k in words], [("--force" in a)] * 99): print(s, flush=True)
        if both or "--sprites" in a: drawings(words or list(KINDS), pool)
    if "--no-godot" not in a:
        exe = godot()
        if not exe: sys.exit("Godot was not found.  Set GODOT to its .exe, then: godot --headless --path game-godot --import")
        r = subprocess.run([exe, "--headless", "--path", GAME, "--import"], capture_output=True, text=True, encoding="utf8", errors="replace"); bad = [l for l in (r.stdout + r.stderr).splitlines() if re.search("error|fail", l, re.I)]; print("Godot has read everything" if not bad and r.returncode == 0 else "Godot: " + "\n".join(bad[:20]))
