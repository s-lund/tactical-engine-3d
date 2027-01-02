#!/usr/bin/env python3
"""Brings bodies, faces, hair, clothes, weapons and movements for heroes made by the player into the Godot version.
python game-godot/tools/import_bodies.py              everything, then lets Godot read it: about two minutes
      --no-godot   do not start Godot at the end      --only shapes | moves   only that half (both keep heroes.json)
      --only styles   refresh hair, beards and their cards on already imported bodies

Everything goes to game-godot/heroes/, which is left out of Git; this script brings it back.  workshop-3d/ is only read.
  heroes.json           what there is: types of body, sliders, hair, colours, what each class wears and holds
  shapes/, heads/, held/   points, shape keys and triangles in files of their own (see shelf() below and scripts/shelf.gd): a third of what they would need as GLB
  pictures/             the pictures on them, each once, at most 1024 pixels wide (the faces 2048)
  moves/<type>_<height>_<weapons>/   skeleton with movements as GLB and a card, as models/<kind>/ has them, but without a body and with empty hands
  styles/               small pictures to choose hair, beards and faces by
Needs numpy and Pillow."""
import base64, concurrent.futures as cf, functools, glob, hashlib, io, json, os, shutil, struct, subprocess, sys, re, zlib
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from glb import Glb, KIND
import import_models as IM, moves as M
from import_models import GAME, HIDDEN, J, SHOP

OUT = J(GAME, "heroes"); BODIES = J(SHOP, "bodies", "out"); HEADS = J(SHOP, "library", "heads"); REGISTRY = J(os.path.dirname(GAME), "content", "items", "registry.json"); TYPES = ("male", "female", "dwarf"); HEIGHTS = ("small", "normal", "tall")
# Armors, unarmored class clothes, 18 complete 9/9 holds, and held meshes for step 8.  Names from workshop-3d/bodies/out: gear.json and holds.json.
ARMORS = dict(leather="as_elf_rogue", studded_leather="studded", chain_shirt="tunic_mail", chain_mail="mail_gambeson")
EXTRA_ARMORS = dict(
    isle_wizard_robe="wizard_of_the_isle",
    naomi_raiment="naomi",
    lake_king_scale="lake_king",
    shelleater_shell_armor="shelleater_chief",
    brass_plate_armor="cee_three",
    kinkaris_chain_mail="kinkaris",
    suduk_chain_mail="king_suduk",
    gmung_hide_vest="shaman_gmung",
    assassin_doublet="honorable_assassin",
    warlord_half_plate="hobgoblin_warlord",
    centaur_breastplate="centaur_trooper",
    dryad_garb="dryad",
    kobold_fang_harness="kobold_warrior",
    salamander_girdle_bracers="salamander",
)
CLASSES = dict(barbarian=("as_barbarian", "axe"), bard=("bard", "daggers"), cleric=("tunic", "sword_shield"), druid=("woodland_druid", "quarterstaff"), fighter=("tunic", "sword_shield"), monk=("monk", "quarterstaff"), paladin=("tunic", "sword_shield"),
               ranger=("tunic", "bow"), rogue=("tunic", "daggers"), sorcerer=("sorcerer", "unarmed_cast"), warlock=("coven_warlock", "unarmed_cast"), wizard=("as_mage", "quarterstaff"))
LOADOUTS = ("axe", "bow", "crossbow", "daggers", "flail_round_shield", "greatsword", "handaxes", "morningstar_shield", "quarterstaff", "scimitar", "spear", "spear_palm", "sword_dagger", "sword_long", "sword_shield", "trident_shield", "unarmed_cast", "unarmed_slam")
HELD = ("axe_two_handed", "sword_great", "bow_long", "crossbow_light", "sword_long", "sword_arming", "sword_short", "scimitar", "dagger_long", "dagger_parrying", "axe_hand", "mace_flanged", "flail", "spear_winged", "staff_quarter", "club", "javelin", "sickle", "shield_round", "arrow", "bolt", "goat_lever", "goat_claw", "flail_ball",
        "staff_orrery", "staff_emerald", "spear_shelleater", "shield_shell", "cleaver_orc", "staff_skull", "blade_assassin", "dagger_assassin", "hammer_hobgoblin", "shield_heater_warlord", "bow_recurve", "spear_hunting", "bow_woodland", "staff_blossom", "staff_lily", "shortblade_kobold", "shield_kobold", "spear_magma")
OFF = ("head", "head_under")      # nothing on the head: hair does not lie under hoods and helmets here
PLAIN = dict(shirt="shirt_olive", hose="hose_wool"); CLOTH = dict(shirt=("Linen", 0x857b68), hose=("Wool", 0x4d4036))      # who has no clothes yet stands in these two, in plain linen and wool
SHAPES = ("small", "tall", "thin", "strong", "small_thin", "small_strong", "tall_thin", "tall_strong")
IRIS = ((.7065, .2975), (.2915, .7085)); REACH = .1165      # where the two irises lie in the picture of the eyes, and how large they are

load = lambda *p: json.load(open(J(*p), encoding="utf8")); bits = lambda s: np.unpackbits(np.frombuffer(base64.b64decode(s), np.uint8)).astype(bool)
linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
half = lambda x: np.floor(np.asarray(x, float) + .5)      # rounds as JavaScript does


# ---------------------------------------------------------------- the files
def shelf(path, meta, blocks):
    """One file with many arrays: length of the head (4 bytes), the head as JSON, then every array packed for itself, so that a face need not unpack sliders that nobody moved.
    blocks: name -> array.  Whole numbers are kept as int32, u8 as bytes, everything else as float32: that is what Godot's packed arrays are."""
    head, body = {}, bytearray()
    for name, a in blocks.items():
        a = np.ascontiguousarray(a); a = a if a.dtype == np.uint8 else a.astype("<i4") if a.dtype.kind in "iu" else a.astype("<f4"); z = zlib.compress(a.tobytes(), 9); head[name] = [len(body), len(z), a.nbytes]; body.extend(z)
    h = json.dumps(dict(meta, blocks=head), separators=(",", ":"), ensure_ascii=False).encode(); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f: f.write(struct.pack("<I", len(h)) + h + body)
    os.replace(path + ".part", path); return 4 + len(h) + len(body)

def fine(x, n): return np.round(np.asarray(x, float) * n) / n      # few digits in twos: packs well and stays exact as float32

def turned(ix): return ix.reshape(-1, 3)[:, [0, 2, 1]].ravel()      # Godot wants the corners of a triangle the other way round

def weights(j, w, to):
    """Bones by our numbers, weights in steps of 1/256 that add up to one."""
    w = np.maximum(w.astype(float), 0); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); q = np.round(w * 256); q[np.arange(len(q)), q.argmax(1)] += 256 - q.sum(1); return np.asarray(to)[j.astype(int)] * (q > 0), q / 256

def picture(data, most=1024):
    """Puts a picture where all can use it; the same one only once.  Returns its name."""
    name = hashlib.md5(data).hexdigest()[:12]; there = glob.glob(J(OUT, "pictures", name + ".*"))
    if there: return os.path.basename(there[0])
    im = Image.open(io.BytesIO(data)); ext = "png" if im.format == "PNG" else "jpg"; path = J(OUT, "pictures", f"{name}.{ext}"); os.makedirs(J(OUT, "pictures"), exist_ok=True); part = J(OUT, "pictures", f"part{os.getpid()}_{name}")      # a name that another process does not take for the finished picture
    if max(im.size) <= most:
        with open(part, "wb") as f: f.write(data)
    else: im = im.resize([max(4, round(x * most / max(im.size))) for x in im.size], Image.LANCZOS); im.save(part, "PNG" if ext == "png" else "JPEG", **({} if ext == "png" else dict(quality=95, subsampling=0)))
    try: os.replace(part, path)
    except PermissionError:
        if os.path.exists(path): os.remove(part)
        else: raise
    return os.path.basename(path)

def material(g, folder, i, most=1024):
    """What a surface looks like: pictures by name, factors as they are (linear)."""
    m = g.g["materials"][i]; p = m.get("pbrMetallicRoughness", {})
    def pic(t):
        if not t: return None
        im = g.g["images"][g.g["textures"][t["index"]]["source"]]
        if "uri" in im: return picture(open(J(folder, im["uri"]), "rb").read(), most)
        v = g.g["bufferViews"][im["bufferView"]]; at = v.get("byteOffset", 0); return picture(bytes(g.b[at:at + v["byteLength"]]), most)
    f = p.get("baseColorFactor", [1, 1, 1, 1]); out = dict(name=m["name"], colour=[round(x, 4) for x in f[:3]], rough=round(p.get("roughnessFactor", 1), 3), metal=round(p.get("metallicFactor", 1), 3), albedo=pic(p.get("baseColorTexture")), orm=pic(p.get("metallicRoughnessTexture")), normal=pic(m.get("normalTexture")))
    if out["normal"]: out["bump"] = round(m["normalTexture"].get("scale", 1), 3)
    em = m.get("emissiveFactor")
    if em and any(x > 0 for x in em[:3]): out["emissive"] = [round(float(x), 3) for x in em[:3]]
    return out

def parts(g):
    """All primitives of a file: name, extras, primitive."""
    for n in g.g["nodes"]:
        if "mesh" in n:
            m = g.g["meshes"][n["mesh"]]
            for p in m["primitives"]: yield n.get("name", m.get("name")), {**n.get("extras", {}), **m.get("extras", {})}, p

def bones_of(g, names): return [names.index(g.g["nodes"][j]["name"]) for j in g.g["skins"][0]["joints"]] if g.g.get("skins") else None

def numbers(g, i):
    """Like Glb.read(), also for shape keys that name only the points they move."""
    a = g.g["accessors"][i]; out = g.read(i).astype(float) if "bufferView" in a else np.zeros((a["count"], 3)); s = a.get("sparse")
    if s:
        at = lambda x, t, n: np.frombuffer(g.b, t, n, g.g["bufferViews"][x["bufferView"]].get("byteOffset", 0) + x.get("byteOffset", 0)); out[at(s["indices"], KIND[s["indices"]["componentType"]], s["count"])] = at(s["values"], KIND[a["componentType"]], 3 * s["count"]).reshape(-1, 3)
    return out

def tangents(V, N, uv, ix):
    """Which way the picture runs on the surface, as Godot's own import works it out.  Kept from the middle body for all others: they differ too little to see it."""
    T = ix.reshape(-1, 3); a, b, c = (V[T[:, k]].astype(float) for k in range(3)); p, q, r = (uv[T[:, k]].astype(float) for k in range(3)); d1, d2, u1, u2 = b - a, c - a, q - p, r - p; area = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]; way = np.where(area < 0, -1., 1.)[:, None]
    t = M.unit((d1 * u2[:, 1:] - d2 * u1[:, 1:]) * way); s = M.unit((d2 * u1[:, :1] - d1 * u2[:, :1]) * way); at, bt = np.zeros_like(N, float), np.zeros_like(N, float)
    for k, (x, y, z) in enumerate(((a, b, c), (b, c, a), (c, a, b))): f = np.arccos(np.clip((M.unit(y - x) * M.unit(z - x)).sum(1), -1, 1))[:, None]; np.add.at(at, T[:, k], t * f); np.add.at(bt, T[:, k], s * f)
    at -= N * (at * N).sum(1, keepdims=True); lost = np.linalg.norm(at, axis=1) < 1e-6; at[lost] = np.cross(N[lost], [.577, .577, .577]); return np.c_[M.unit(at), np.where((np.cross(N, at) * bt).sum(1) > 0, -1., 1.)]

def mesh(g, p, extras, to, blocks, k, step, normals=False):
    """The arrays of one primitive as blocks 'k/...'.  Returns the names of its shape keys."""
    a = p["attributes"]; V = g.read(a["POSITION"]); blocks[f"{k}/v"] = fine(V, step); blocks[f"{k}/n"] = fine(g.read(a["NORMAL"]), 512); blocks[f"{k}/ix"] = turned(g.read(p["indices"])[:, 0].astype(int))
    if "TEXCOORD_0" in a: blocks[f"{k}/uv"] = fine(g.read(a["TEXCOORD_0"]), 8192)
    if "material" in p and g.g["materials"][p["material"]].get("normalTexture"): blocks[f"{k}/t"] = fine(tangents(V, g.read(a["NORMAL"]), g.read(a["TEXCOORD_0"]), g.read(p["indices"])[:, 0].astype(int)), 128)
    if to is not None: blocks[f"{k}/j"], blocks[f"{k}/w"] = weights(g.read(a["JOINTS_0"]), g.read(a["WEIGHTS_0"]), to)
    if "COLOR_0" in a: c = g.read(a["COLOR_0"]); c = c if c.shape[1] == 4 else np.c_[c, np.ones(len(c))]; blocks[f"{k}/c"] = fine(c, 512)
    names = extras.get("targetNames", []); there = []
    for name, t in zip(names, p.get("targets", [])):
        d = fine(numbers(g, t["POSITION"]), step)
        if not d.any(): continue
        blocks[f"{k}/{name}"] = d; there.append(name)
        if normals and "NORMAL" in t: blocks[f"{k}/{name}.n"] = fine(numbers(g, t["NORMAL"]), 512)
    return there


# ---------------------------------------------------------------- clothes, bodies, weapons
def cloth(job):
    t, key, names = job; f = J(BODIES, "gear", t, key + ".glb"); g = Glb(f); blocks, meshes = {}, []
    for k, (name, ex, p) in enumerate(parts(g)): meshes.append(dict(name=name, look=material(g, os.path.dirname(f), p["material"]), shapes=mesh(g, p, ex, bones_of(g, names), blocks, k, 8192)))
    return shelf(J(OUT, "shapes", t, key + ".bin"), dict(meshes=meshes), blocks)

def plain(job):
    """Shirt and hose for somebody without clothes, as Figure.tuck() and collar() in workshop-3d/character-creator/figure.js make them: the shirt tucked in, the tab at the back of its neck laid down."""
    t, names, neck = job; got = {}
    for part, key in PLAIN.items(): g = Glb(J(BODIES, "gear", t, key + ".glb")); got[part] = (g, [(n, ex, p, g.read(p["attributes"]["POSITION"]).astype(float), g.read(p["indices"])[:, 0].astype(int)) for n, ex, p in parts(g)])
    A = 32; way = lambda V: np.floor((np.arctan2(V[:, 0], V[:, 2]) / 2 / np.pi + .5) * A).astype(int) % A; top = np.full(A, -9.)
    for *_, V, _ in got["hose"][1]: np.maximum.at(top, way(V), V[:, 1])
    low = np.minimum(np.minimum(top, np.roll(top, -1)), np.roll(top, 1)) - .022; size = 0
    for part, (g, all_) in got.items():
        blocks, meshes = {}, []
        for k, (name, ex, p, V, ix) in enumerate(all_):
            if part == "shirt":
                T = ix.reshape(-1, 3); T = T[((np.abs(V[:, 0]) > .245) | (V[:, 1] > low[way(V)]))[T].any(1)]; ang = np.degrees(np.arctan2(V[:, 0] - neck[0], neck[2] - V[:, 2])); r = np.hypot(V[:, 0] - neck[0], V[:, 2] - neck[2]); edge = [[-9., 0, 0] for _ in range(12)]
                for i in np.flatnonzero(r < .1):
                    e = int(np.floor(ang[i] / 8)) + 6
                    if 0 <= e < 12 and V[i, 1] > edge[e][0]: edge[e] = [V[i, 1], r[i], ang[i]]
                (y0, r0, a0), (y1, r1, a1) = (min(l, key=lambda x: x[0]) for l in (edge[:4], edge[8:]))
                if y0 >= 0 and y1 >= 0:
                    f = (ang - a0) / (a1 - a0); y = y0 * (1 - f) + y1 * f; flat = (r <= .1) & (ang >= a0) & (ang <= a1) & (V[:, 1] > y); q = np.maximum(1, (r0 * (1 - f) + r1 * f - .002) / np.maximum(r, 1e-6)); V = V.copy()
                    V[flat, 0] = neck[0] + (V[flat, 0] - neck[0]) * q[flat]; V[flat, 2] = neck[2] + (V[flat, 2] - neck[2]) * q[flat]; V[flat, 1] = y[flat]; T = T[~flat[T].all(1)]
                ix = T.ravel()
            shapes = mesh(g, p, ex, bones_of(g, names), blocks, k, 8192); blocks[f"{k}/v"] = fine(V, 8192); blocks[f"{k}/ix"] = turned(ix)
            if part == "shirt":      # what is tucked in lies a little further in than in the workshop, or a tip of it shows through the hose
                inside = (np.abs(V[:, 0]) <= .245) & (V[:, 1] < top[way(V)] - .004) & (V[:, 1] > .5); go = np.zeros_like(V); go[inside] = -M.unit((V * [1, 0, 1])[inside]) * .008; blocks[f"{k}/tucked"] = fine(go, 8192); shapes.append("tucked")
            normal = material(g, J(BODIES, "gear", t), p["material"])["normal"]; name, c = CLOTH[part]
            meshes.append(dict(name=name, look=dict(name=name, colour=[round(float(linear((c >> s & 255) / 255)), 4) for s in (16, 8, 0)], rough=.95, metal=0, albedo=None, orm=None, normal=normal, bump=.35), shapes=shapes))
        size += shelf(J(OUT, "shapes", t, f"plain_{part}.bin"), dict(meshes=meshes), blocks)
    return size

def body_uvs(V, joints):
    """Deterministic continuous rest-pose UVs for Body so bare torso/shoulder/arm markings map cleanly with zero seams.
    Normalized by body proportions so one marking mask works on male, female, and dwarf bodies."""
    pelvis_y = float(joints["pelvis"][1])
    neck_y = float(joints["neck_01"][1])
    head_y = float(joints["head"][1])
    span_x = max(float(abs(joints["hand_l"][0])), float(abs(V[:, 0]).max()), 0.30)
    top_y = max(head_y, neck_y + 0.08)
    u = np.clip(0.5 + 0.46 * (V[:, 0] / span_x), 0.0, 1.0)
    v = np.clip(0.05 + 0.90 * ((top_y - V[:, 1]) / max(top_y - pelvis_y, 0.25)), 0.0, 1.0)
    return np.stack([u, v], axis=1)


def body(job):
    """Bare skin: which skin point each of its points is, and how light it is there.  Underclothes are never seen: everybody wears something."""
    t, names, joint_list = job; g = Glb(J(BODIES, t + ".glb")); blocks, meshes = {}, []
    joints = {names[i]: joint_list[i] for i in range(len(names))}
    for name, ex, p in parts(g):
        if name != "Body": continue
        shapes = mesh(g, p, ex, bones_of(g, names), blocks, 0, 8192, normals=True); blocks["0/at"] = np.frombuffer(base64.b64decode(ex["skin"]), "<u2").astype(int); blocks["0/shade"] = blocks.pop("0/c")[:, 0]
        V = g.read(p["attributes"]["POSITION"]).astype(float); N = g.read(p["attributes"]["NORMAL"]).astype(float); ix = g.read(p["indices"])[:, 0].astype(int)
        uv = body_uvs(V, joints); blocks["0/uv"] = fine(uv, 8192); blocks["0/t"] = fine(tangents(V, N, uv, ix), 128)
        meshes.append(dict(name="Body", shapes=shapes))
    S = load(SHOP, "character-creator", "skin.json")
    for f in TYPES: blocks["edge/" + f] = np.frombuffer(base64.b64decode(S["edge"][f]), np.uint8)
    return shelf(J(OUT, "shapes", t, "body.bin"), dict(meshes=meshes, mean=S["mean"], under=S["under"]), blocks)

def weapon(item):
    f = J(BODIES, "held", item + ".glb"); g = Glb(f); blocks, meshes = {}, []
    for k, (name, ex, p) in enumerate(parts(g)): meshes.append(dict(name=name, look=material(g, os.path.dirname(f), p["material"]), shapes=mesh(g, p, ex, None, blocks, k, 65536, normals=True)))
    return shelf(J(OUT, "held", item + ".bin"), dict(meshes=meshes), blocks)


# ---------------------------------------------------------------- heads
def smooth(V, ix, weld, spots):
    a, b, c = V[ix[0::3]], V[ix[1::3]], V[ix[2::3]]; n = np.cross(b - a, c - a); s = np.zeros((spots, 3))
    for k in range(3): np.add.at(s, weld[ix[k::3]], n)
    return M.unit(s[weld])

def solid(g, p, ex, to, blocks, k):
    """Face or eyes: sliders as shape keys; points on a seam of the picture are the same spot; N0: what the made normals have that worked out ones do not."""
    shapes = mesh(g, p, ex, to, blocks, k, 65536); V = g.read(p["attributes"]["POSITION"]).astype(float); ix = g.read(p["indices"])[:, 0].astype(int); q = half(V * 2e5).astype(np.int64); _, first, weld = np.unique(q, axis=0, return_index=True, return_inverse=True); weld = weld.ravel()
    blocks[f"{k}/weld"] = weld; blocks[f"{k}/n0"] = fine(blocks.pop(f"{k}/n") - smooth(V, ix, weld, len(first)), 1024); return dict(shapes=shapes, spots=len(first), look=material(g, HEADS, p["material"], 2048))

def strands(g, p, ex, blocks, k):
    """Hair: rings of four points.  c: the middle of each ring, o: its four points seen from there, glue: the four points of the face it goes along with, much: how much each counts."""
    a = p["attributes"]; V = g.read(a["POSITION"]).astype(float); C = V.reshape(-1, 4, 3).mean(1); rings = np.frombuffer(base64.b64decode(ex["rings"]), np.uint8); assert rings.sum() == len(C)
    blocks[f"{k}/c"] = fine(C, 65536); blocks[f"{k}/o"] = fine(V - C.repeat(4, 0), 1 << 18); blocks[f"{k}/n"] = fine(g.read(a["NORMAL"]), 128); blocks[f"{k}/uv"] = fine(g.read(a["TEXCOORD_0"]), 4096); ix = g.read(p["indices"])[:, 0].astype(int); blocks[f"{k}/ix"] = turned(ix); blocks[f"{k}/rings"] = rings; blocks[f"{k}/t"] = fine(tangents(V, g.read(a["NORMAL"]), g.read(a["TEXCOORD_0"]), ix), 64)
    blocks[f"{k}/glue"] = g.read(a["_BIND"])[::4].astype(int); blocks[f"{k}/much"] = g.read(a["_BINDW"])[::4].astype(float)
    if ex.get("plait"): blocks[f"{k}/plait"] = np.frombuffer(base64.b64decode(ex["plait"]), np.uint8)
    return dict(look=material(g, HEADS, p["material"]), plait=bool(ex.get("plait"))), C

def irises(data):
    """How light the middle of each iris is: the colour that the player chooses is laid on relative to it."""
    a = np.asarray(Image.open(io.BytesIO(data)).convert("RGB")).max(2); n = a.shape[0]; out = []
    for u, v in IRIS:
        r = int(np.ceil(REACH * n * 1.05)); x0, y0 = int(half(u * n)) - r, int(half(v * n)) - r; y, x = np.mgrid[0:2 * r, 0:2 * r]; q = np.hypot(x - r, y - r) / (REACH * n); ring = np.sort(a[y0:y0 + 2 * r, x0:x0 + 2 * r][(q > .5) & (q < .75)]); out.append(int(ring[len(ring) >> 1]) or 40)
    return out

class _GridBallIndex:
    """Exact pure-NumPy fixed-radius neighbor index fallback when scipy is unavailable."""
    def __init__(self, pts):
        self.pts = np.ascontiguousarray(pts, dtype=np.float64)

    def query_ball_point(self, q, r):
        q = np.ascontiguousarray(q, dtype=np.float64)
        n = len(q)
        out = [[] for _ in range(n)]
        if n == 0 or len(self.pts) == 0: return out
        inv_r = 1.0 / float(r)
        pcell = np.floor(self.pts * inv_r).astype(np.int64)
        qcell = np.floor(q * inv_r).astype(np.int64)
        lo = np.minimum(pcell.min(axis=0), qcell.min(axis=0)) - 1
        hi = np.maximum(pcell.max(axis=0), qcell.max(axis=0)) + 2
        span = hi - lo
        sy, sz = int(span[1]), int(span[2])
        sxy = sy * sz
        ps = pcell - lo
        pkeys = ps[:, 0] * sxy + ps[:, 1] * sz + ps[:, 2]
        order = np.argsort(pkeys, kind="mergesort")
        pkeys_s = pkeys[order]
        u_pk, starts, counts = np.unique(pkeys_s, return_index=True, return_counts=True)
        buckets = {int(k): order[st:st + ct] for k, st, ct in zip(u_pk, starts, counts)}
        qs = qcell - lo
        qkeys = qs[:, 0] * sxy + qs[:, 1] * sz + qs[:, 2]
        qorder = np.argsort(qkeys, kind="mergesort")
        qkeys_s = qkeys[qorder]
        u_qk, qstarts, qcounts = np.unique(qkeys_s, return_index=True, return_counts=True)
        offsets = [dx * sxy + dy * sz + dz for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)]
        r2 = float(r) * float(r)
        pts = self.pts
        for qk, st, ct in zip(u_qk, qstarts, qcounts):
            qk_i = int(qk)
            cands = [buckets[qk_i + off] for off in offsets if (qk_i + off) in buckets]
            if not cands: continue
            cidx = cands[0] if len(cands) == 1 else np.concatenate(cands)
            qidx = qorder[st:st + ct]
            cp = pts[cidx]
            for s0 in range(0, len(qidx), 128):
                sub = qidx[s0:s0 + 128]
                d = cp[None, :, :] - q[sub][:, None, :]
                hits = (d * d).sum(axis=2) <= r2
                for row_i, qi in enumerate(sub):
                    h = cidx[hits[row_i]]
                    if len(h): out[qi] = h.tolist()
        return out

def _ball_index(pts):
    try:
        from scipy.spatial import cKDTree
        return cKDTree(pts)
    except ImportError:
        return _GridBallIndex(pts)

@functools.cache
def clothes(t, pieces):
    """Points of everything worn, on the body as it was made, for the question: what lies under it?"""
    cloth = []
    for k in pieces:
        c = Glb(J(BODIES, "gear", t, PLAIN.get(k.removeprefix("plain_"), k) + ".glb"))
        for *_, p in parts(c): V = c.read(p["attributes"]["POSITION"]).astype(float); T = c.read(p["indices"])[:, 0].astype(int).reshape(-1, 3); cloth += [V, V[T].mean(1)]
    cloth = np.concatenate(cloth); return cloth, _ball_index(cloth)

def under(V, N, t, pieces):
    """Which points of skin have cloth within 4 cm in front of them."""
    cloth, tree = clothes(t, tuple(pieces)); r = np.zeros(len(V), bool)
    for i, near in enumerate(tree.query_ball_point(V, .042)):
        if near: d = cloth[near] - V[i]; out = d @ N[i]; r[i] = ((out > -.004) & (np.linalg.norm(d - out[:, None] * N[i], axis=1) < .012)).any()
    return r

def covered(job):
    """The points of the body under an outfit.  The game sets them a little further in, or a bent back would come through a thin tunic."""
    outfit, t, pieces = job; g = Glb(J(BODIES, t + ".glb")); bits = np.zeros(19200, bool)
    for name, ex, p in parts(g):
        if name == "Body": bits[np.frombuffer(base64.b64decode(ex["skin"]), "<u2").astype(int)[under(g.read(p["attributes"]["POSITION"]).astype(float), M.unit(g.read(p["attributes"]["NORMAL"]).astype(float)), t, pieces)]] = True
    return outfit, t, base64.b64encode(np.packbits(bits).tobytes()).decode()

def collar(job):
    """The neck of a face reaches far down below the collar.  For one outfit: 1 = under cloth, 2 = so far under it that nobody can ever look in there."""
    face, t, o, pieces, chin = job; g = Glb(J(HEADS, "faces", face + ".glb")); p = next(p for part, _, p in parts(g) if part == "Head"); V, N = (g.read(p["attributes"][x]).astype(float) for x in ("POSITION", "NORMAL"))
    n = load(HEADS, "necks", f"{t}_normal_normal.json"); f = n["faces"][face]; P = np.array(f["place"], float); V[np.frombuffer(base64.b64decode(f["points"]), "<u2").astype(int)] += np.frombuffer(base64.b64decode(f["shift"]), "<i2").reshape(-1, 3) * n["unit"]
    V, N = V @ P[:3, :3].T + P[:3, 3], M.unit(N @ P[:3, :3].T); low = np.flatnonzero(V[:, 1] < (P[:3, :3] @ np.array(chin) + P[:3, 3])[1] + .02); tree = _ball_index(V[low]); u = under(V[low], N[low], t, pieces); r = np.zeros(len(V), np.uint8); r[low] = u
    for i, near in enumerate(tree.query_ball_point(V[low], .028)): r[low[i]] += u[i] and u[near].all()
    return face, f"{t}/{o}", r

def face(job):
    name, names = job; g = Glb(J(HEADS, "faces", name + ".glb")); blocks, meta = {}, {}
    for part, ex, p in parts(g):
        if part == "Brows": meta["brows"] = strands(g, p, ex, blocks, "brows")[0]
        else: meta[part.lower()] = solid(g, p, ex, bones_of(g, names), blocks, part.lower())
        if part == "Eyes": v = g.g["bufferViews"][g.g["images"][g.g["textures"][g.g["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]["bufferView"]]; meta["iris"] = irises(bytes(g.b[v["byteOffset"]:v["byteOffset"] + v["byteLength"]]))
    necks = {}      # how this face sits on the nine bodies of each type
    for t in TYPES:
        for h in HEIGHTS:
            for b in ("thin", "normal", "strong"):
                n = load(HEADS, "necks", f"{t}_{h}_{b}.json"); f = n["faces"][name]; p = np.frombuffer(base64.b64decode(f["points"]), "<u2").astype(int); s = np.frombuffer(base64.b64decode(f["shift"]), "<i2").reshape(-1, 3) * n["unit"]; assert "neck/points" not in blocks or (blocks["neck/points"] == p).all()
                blocks["neck/points"] = p; blocks[f"neck/{t}_{h}_{b}"] = fine(s, 65536); necks[f"{t}_{h}_{b}"] = np.array(f["place"]).T.ravel().tolist()      # column by column
    return shelf(J(OUT, "heads", name + ".bin"), dict(meta, necks=necks), blocks)

def style(job):
    """Hair or beard for one face: strands, the shadow of their roots on the skin, and cords or rings that go along with the strands beside them."""
    kind, name, f = job; g = Glb(J(HEADS, kind, name, f + ".glb")); blocks, meta, C = {}, dict(ties=[]), None; all_ = {n: (ex, p) for n, ex, p in parts(g)}
    if "Strands" in all_: ex, p = all_["Strands"]; meta["strands"], C = strands(g, p, ex, blocks, "strands")
    if "Roots" in all_:
        ex, p = all_["Roots"]; a = p["attributes"]; c = g.read(a["COLOR_0"]); blocks |= {"roots/of": g.read(a["_BIND"])[:, 0].astype(int), "roots/uv": fine(g.read(a["TEXCOORD_0"]), 8192), "roots/c": fine(c if c.shape[1] == 4 else np.c_[c, np.ones(len(c))], 512), "roots/ix": turned(g.read(p["indices"])[:, 0].astype(int))}; meta["roots"] = dict(look=material(g, HEADS, p["material"]))
    for n in ("Cord", "Ring"):
        if n not in all_: continue
        ex, p = all_[n]; k = f"tie{len(meta['ties'])}"; mesh(g, p, {}, None, blocks, k, 65536); V = g.read(p["attributes"]["POSITION"]).astype(float); many = ex["solid"]; near = np.full((len(V) // many, 24), -1)
        for i in range(len(near)): d = np.linalg.norm(C - V[i * many:(i + 1) * many].mean(0), axis=1); o = np.argsort(d, kind="stable"); o = o[d[o] < .02][:24]; near[i, :len(o)] = o
        blocks[f"{k}/near"] = near; meta["ties"].append(dict(many=many, look=material(g, HEADS, p["material"])))
    return shelf(J(OUT, "heads", f"{kind}_{name}_{f}.bin"), meta, blocks)


def attachment(job):
    """Rigid skull-bound attachment (tusks or horns) for one face: mesh + 3-point face-vertex anchors."""
    slot, name, f = job; g = Glb(J(HEADS, "attachments", slot, name, f + ".glb")); blocks, meta = {}, {}
    for part_name, ex, p in parts(g):
        mesh(g, p, {}, None, blocks, "att", 65536)
        meta = dict(slot=slot, name=part_name, look=material(g, HEADS, p["material"]), anchors=ex.get("anchors", []))
        break
    return shelf(J(OUT, "heads", f"att_{slot}_{name}_{f}.bin"), meta, blocks)


# ---------------------------------------------------------------- movements
def moves(job):
    """For one type and height and every set of weapons: skeleton and movements, without a body.  In the hands are empty things (a grain of dust) that the game exchanges for the weapons."""
    t, h, loadouts = job; B = load(BODIES, "bodies.json"); rec = load(BODIES, "attacks", f"{t}_{h}.json"); holds = load(BODIES, "holds.json")["holds"][t][h]; src = Glb(J(BODIES, t + ".glb")).g["nodes"]; by = {n["name"]: n for n in src if "mesh" not in n}; T = B["types"][t]; out = []
    at = np.array(T["joints"], float) + (np.array(T["shapes"][h], float) if h != "normal" else 0); names, up = B["bones"], B["parent"]; turn = []
    for i, n in enumerate(names): q = np.array(by[n]["rotation"], float); turn.append(q if up[i] < 0 else M.mul(turn[up[i]], q))
    for l in loadouts:
        g = Glb.__new__(Glb); g.b = bytearray(); g.g = dict(asset=dict(version="2.0", generator="game-godot import_bodies"), **{k: [] for k in ("nodes", "meshes", "materials", "textures", "images", "samplers", "accessors", "bufferViews", "animations")}); nodes = g.g["nodes"]
        for i, n in enumerate(names): p = at[i] if up[i] < 0 else M.rot(M.inv(turn[up[i]]), at[i] - at[up[i]]); nodes.append(dict(name=n, translation=p.tolist(), rotation=list(by[n]["rotation"]), children=[k for k, u in enumerate(up) if u == i]))
        dust = lambda skin, shapes: dict(primitives=[dict(attributes=dict(POSITION=g.write(np.array([[0, 0, 0], [0, .0005, 0], [.0005, 0, 0]], np.float32), "VEC3", bounds=True), NORMAL=g.write(np.array([[0, 0, 1.]] * 3, np.float32), "VEC3"), TEXCOORD_0=g.write(np.array([[0, 0], [0, 1.], [1., 0]], np.float32), "VEC2"), **(dict(JOINTS_0=g.write(np.zeros((3, 4), np.uint8), "VEC4"), WEIGHTS_0=g.write(np.array([[1, 0, 0, 0.]] * 3, np.float32), "VEC4")) if skin else {})), indices=g.write(np.array([0, 1, 2], np.uint16)[:, None], "SCALAR"), **(dict(targets=[dict(POSITION=g.write(np.zeros((3, 3), np.float32) + .0001, "VEC3", bounds=True)) for _ in shapes]) if shapes else {}))], **(dict(extras=dict(targetNames=list(shapes)), weights=[0.] * len(shapes)) if shapes else {}))
        inverse = np.stack([np.linalg.inv(matrix(turn[i], at[i])).T.ravel() for i in range(len(names))]).astype(np.float32); g.g["skins"] = [dict(inverseBindMatrices=g.write(inverse, "MAT4"), joints=list(range(len(names))), skeleton=0)]; g.g["meshes"].append(dust(True, ())); nodes.append(dict(name="Skin", mesh=0, skin=0)); root = [i for i, u in enumerate(up) if u < 0]
        nodes.append(dict(name="Hero", children=[*root, len(nodes) - 1])); g.g["scenes"] = [dict(nodes=[len(nodes) - 1])]; g.g["scene"] = 0
        does = sorted(k.split("/")[1] for k in rec["clips"] if k.split("/")[0] == l and k.split("/")[1] not in ("defend", "hit", "down", "rise")); card = dict(type=t, height=h, weapons=l, attacks=does, fps=rec["fps"], held=holds[l]["held"], clips={k: rec["clips"][f"{l}/{k}"] for k in [*does, "defend", "hit", "down", "rise"] if f"{l}/{k}" in rec["clips"]})
        fig = M.Figure(nodes, card); first = fig.first; slots = []
        base = [(x["item"], x["bone"], x) for x in card["held"]]; seen_keys = {(item, bone) for item, bone, _ in base}; extras = []
        for c in fig.clips.values():
            for e in c["items"]:
                if e and (e["item"], e["bone"]) not in seen_keys:
                    seen_keys.add((e["item"], e["bone"])); extras.append((e["item"], e["bone"], None))
        for item, bone, hold in base + extras:
            moving = sorted({sk for c in fig.clips.values() for e in c["items"] if e and e["item"] == item and e["bone"] == bone for sk in e.get("shape", {})})
            node_name = f"hold_{bone}" if hold else item; slot_name = f"slot_{bone}" if hold else f"slot_{item}"
            g.g["meshes"].append(dust(False, moving)); nodes.append(dict(name=node_name, mesh=len(g.g["meshes"]) - 1)); nodes.append(dict(name=slot_name, children=[len(nodes) - 1], **(IM.place(hold["rotation_xyzw"], hold["position"]) if hold else dict(scale=[HIDDEN] * 3))))
            nodes[fig.ix[bone]]["children"].append(len(nodes) - 1); slots.append(dict(item=item, bone=bone, h=hold, node=len(nodes) - 1, mesh=len(nodes) - 2, moving=moving, node_name=node_name, slot_name=slot_name))
        for n in nodes:
            if not n.get("children", 1): del n["children"]
        said, checks, idle = IM.movements(g, fig, card, range(len(names)), slots)
        for i in range(len(names)): nodes[i] |= IM.place(idle.rot[i][0], idle.pos[i][0])
        points = dict(shoot=dict(bone="hand_l", at=[0, 0, 0])) if l == "bow" else {}
        if l == "crossbow": e = next(x for x in first["items"] if x and x["item"] == "crossbow_light"); r = round(first["hit"][0] * first["fps"]); points["shoot"] = dict(bone="hand_r", at=[round(float(x), 4) for x in M.rot(e["place"][r, 3:], np.array([0, .54, 0])) + e["place"][r, :3]])
        elif l in ("staff", "quarterstaff"): e = first["items"][0]; r = round(first["hit"][0] * first["fps"]); points["shoot"] = dict(bone="hand_r", at=[round(float(x), 4) for x in M.rot(e["place"][r, 3:], np.array([0, .72, 0])) + e["place"][r, :3]])
        name = f"{t}_{h}_{l}"; size = g.save(J(OUT, "moves", name, name + ".glb"))
        with open(J(OUT, "moves", name, name + ".json"), "w", encoding="utf8", newline="\n") as f: json.dump(dict(animations=said, points=points, legs=round(fig.legs, 6), pelvis=np.round(np.asarray(fig_rest(nodes, names, up, at, turn)), 6).tolist(), held=[dict(node=s["node_name"], slot=s["slot_name"], item=s["item"], bone=s["bone"], extra=s["h"] is None, moving=s["moving"], shape=(s["h"] or {}).get("shape", {})) for s in slots]), f, indent=1)
        out.append((name, size, checks))
    return out

def fig_rest(nodes, names, up, at, turn):
    """Where the hips are in the plain stance, seen from the bone above: the movements are told from there."""
    i = names.index("pelvis"); return M.rot(M.inv(turn[up[i]]), at[i] - at[up[i]])

def matrix(q, p): m = np.eye(4); m[:3, :3] = np.stack([M.rot(q, v) for v in np.eye(3)], 1); m[:3, 3] = p; return m


def import_markings(L):
    """Packs authored per-face head + shared body marking/scar grayscale masks into heroes/pictures/ and thumbnails into heroes/styles/."""
    out = {}
    for key, entry in L.get("markings", {}).items():
        head_entry = entry.get("head")
        if isinstance(head_entry, dict):
            head_pic = {f: picture(open(J(HEADS, p), "rb").read(), 1024) for f, p in head_entry.items() if p}
        elif isinstance(head_entry, str):
            head_pic = picture(open(J(HEADS, head_entry), "rb").read(), 1024)
        else:
            head_pic = None
        body_pic = picture(open(J(HEADS, entry["body"]), "rb").read(), 1024) if entry.get("body") else None
        if entry.get("img") and os.path.exists(J(HEADS, entry["img"])):
            os.makedirs(J(OUT, "styles"), exist_ok=True)
            shutil.copyfile(J(HEADS, entry["img"]), J(OUT, "styles", f"marking_{key}.png"))
        out[key] = dict(name=entry["name"], species=entry.get("species", []), head=head_pic, body=body_pic, rough=round(float(entry.get("rough", 0.0)), 3), strength=round(float(entry.get("strength", 0.9)), 3))
    return out


def import_attachments(L):
    """Pack skull-bound attachment GLBs + thumbnails into heroes/heads/att_* and heroes/styles/att_*."""
    out = {"tusks": {}, "horns": {}}
    jobs = []
    for slot in ("tusks", "horns"):
        for key, entry in L.get("attachments", {}).get(slot, {}).items():
            faces = list(entry.get("files", {}))
            if not faces: continue
            out[slot][key] = dict(name=entry["name"], faces=faces)
            for f in faces:
                jobs.append((slot, key, f))
                if f in entry.get("img", {}):
                    os.makedirs(J(OUT, "styles"), exist_ok=True)
                    shutil.copyfile(J(HEADS, entry["img"][f]), J(OUT, "styles", f"att_{slot}_{key}_{f}.png"))
    if jobs:
        with cf.ProcessPoolExecutor(8) as pool:
            print(f"Attachments: {len(jobs)} files, {sum(pool.map(attachment, jobs)) / 1e6:.1f} MB", flush=True)
    return out


# ---------------------------------------------------------------- what there is
def load_registry():
    if not os.path.exists(REGISTRY): return []
    data = load(REGISTRY)
    return data.get("items", []) if isinstance(data, dict) else []


def card(G, B, L, W):
    reg_items = load_registry()
    reg_outfits, reg_held, reg_head, reg_cloak = set(), set(), set(), set()
    keep_head_outfits, hide_hair_outfits, base_hose_outfits = set(), set(), set()
    registry_visuals = {}
    for it in reg_items:
        iid = it.get("id")
        if not iid: continue
        mr = it.get("mesh_ref") if isinstance(it.get("mesh_ref"), dict) else {"kind": "none", "id": None, "keep_head": False, "hide_hair": False, "non_metallic": False}
        fx = it.get("shader_fx") if isinstance(it.get("shader_fx"), dict) else {"preset": "none"}
        entry = dict(mesh_ref=mr, shader_fx=fx)
        if it.get("slot"): entry["slot"] = it["slot"]
        if it.get("category"): entry["category"] = it["category"]
        if mr.get("non_metallic"): entry["non_metallic"] = True
        w = it.get("weapon")
        if isinstance(w, dict):
            if w.get("base_weapon"): entry["base_weapon"] = w["base_weapon"]
            if w.get("two_handed"): entry["two_handed"] = True
            if w.get("versatile"): entry["versatile"] = True
        registry_visuals[iid] = entry
        mk, mid = mr.get("kind"), mr.get("id")
        if not mid: continue
        if mk == "outfit" and mid in G["sets"]:
            reg_outfits.add(mid)
            if mr.get("keep_head"): keep_head_outfits.add(mid)
            if mr.get("hide_hair"): hide_hair_outfits.add(mid)
            if mr.get("base_hose"): base_hose_outfits.add(mid)
        elif mk == "held" and os.path.exists(J(BODIES, "held", mid + ".glb")): reg_held.add(mid)
        elif mk == "head" and mid in G["pieces"]: reg_head.add(mid)
        elif mk == "cloak" and mid in G["pieces"]: reg_cloak.add(mid)

    sets = sorted({s for s, _ in CLASSES.values()} | set(ARMORS.values()) | set(EXTRA_ARMORS.values()) | reg_outfits)
    held_all = list(dict.fromkeys(list(HELD) + sorted(reg_held)))
    held_set = set(held_all)
    slot_pieces = dict(head=sorted(reg_head), cloak=sorted(reg_cloak))
    more = load(BODIES, "attacks", "skin.json"); S = load(SHOP, "character-creator", "skin.json")
    def on(s, t):
        skip = ("head_under",) if s in keep_head_outfits else OFF
        base = ["plain_hose"] if s in base_hose_outfits else []
        return list(dict.fromkeys(base + [k for k in G["sets"][s]["wears"][t] if t in G["pieces"][k]["types"] and G["items"][G["pieces"][k]["item"]]["slot"] not in skip]))
    outfits = {
        s: {
            t: dict(
                pieces=on(s, t),
                **({"skin": more[t][s]} if s in more.get(t, {}) else {}),
                **({"hide_hair": True} if s in hide_hair_outfits else {}),
            )
            for t in TYPES
        }
        for s in sets
    } | {"": {t: dict(pieces=["plain_shirt", "plain_hose"]) for t in TYPES}}
    pieces = {}
    for s in sets:
        for t in TYPES:
            for k in outfits[s][t]["pieces"]:
                if k.startswith("plain_"): continue
                x = G["pieces"][k]; y = x["types"][t]; e = pieces.setdefault(k, dict(slot=G["items"][x["item"]]["slot"], types={})); e["types"][t] = dict(hides=y["hides"], covers={a: b for a, b in y.get("covers", {}).items()})
    for k in sorted(reg_head | reg_cloak):
        x = G["pieces"][k]; e = pieces.setdefault(k, dict(slot=G["items"][x["item"]]["slot"], types={}))
        for t in TYPES:
            if t in x["types"]: y = x["types"][t]; e["types"][t] = dict(hides=y["hides"], covers={a: b for a, b in y.get("covers", {}).items()})
    for part, k in PLAIN.items(): x = G["pieces"][k]; pieces["plain_" + part] = dict(slot=G["items"][x["item"]]["slot"], types={t: dict(hides=x["types"][t]["hides"], covers={}) for t in TYPES})
    fit = {}      # body_height -> held item -> canonical grip/bar shape keys from holds.json
    for t in TYPES:
        for h in HEIGHTS:
            got = {}
            for hd in W["holds"][t][h].values():
                for x in hd["held"]:
                    if x["item"] in held_set and x.get("shape"):
                        for k, v in x["shape"].items(): got.setdefault(x["item"], {}).setdefault(k, []).append(v)
            fit[f"{t}_{h}"] = {i: {k: round(float(np.median(vs)), 3) for k, vs in sks.items()} for i, sks in sorted(got.items())}
    turns = {t: {n["name"]: n["rotation"] for n in Glb(J(BODIES, t + ".glb")).g["nodes"] if "mesh" not in n and "rotation" in n} for t in TYPES}
    return dict(version=1, bones=B["bones"], parent=B["parent"], types={t: dict(joints=B["types"][t]["joints"], shapes=B["types"][t]["shapes"], sizes=B["types"][t]["sizes"], turns=[turns[t][b] for b in B["bones"]]) for t in TYPES},
                faces={k: {a: f[a] for a in ("name", "beards", "size", "centre", "chin", "eyes")} | dict(mean=S["mean"][k]) for k, f in L["faces"].items()}, sliders=L["sliders"], hair={k: dict(name=x["name"], faces=list(x["files"])) for k, x in L["hair"].items()}, beards={k: dict(name=x["name"], faces=list(x["files"])) for k, x in L["beards"].items()}, colours=L["colours"],
                attachments={"tusks": {}, "horns": {}}, markings={}, armors=ARMORS, extra_armors=EXTRA_ARMORS, classes={k: dict(outfit=o, weapons=w) for k, (o, w) in CLASSES.items()}, holds=list(LOADOUTS), held=held_all, fit=fit, outfits=outfits, pieces=pieces, slot_pieces=slot_pieces, registry_visuals=registry_visuals)


def import_styles(L):
    """Keep the other imported parts intact while fitting new hair, beards, markings, or attachments."""
    c = load(OUT, "heroes.json")
    c["version"] = 1  # same input to the cache digest as a full import
    jobs = []
    for kind in ("hair", "beards"):
        c[kind] = {}
        for key, entry in L[kind].items():
            faces = list(entry["files"])
            if set(faces) != {f for f, face in L["faces"].items() if kind == "hair" or face["beards"]}:
                sys.exit(f"Incomplete face set for {kind}/{key}")
            c[kind][key] = dict(name=entry["name"], faces=faces)
            for f in faces:
                jobs.append((kind, key, f))
                if f in entry["img"]:
                    shutil.copyfile(J(HEADS, entry["img"][f]), J(OUT, "styles", f"{kind}_{key}_{f}.png"))
    with cf.ProcessPoolExecutor(8) as pool:
        print(f"Hair and beards: {len(jobs)} files, {sum(pool.map(style, jobs)) / 1e6:.0f} MB")
    c["attachments"] = import_attachments(L)
    c["markings"] = import_markings(L)
    return c


def main():
    a = sys.argv[1:]; only = a[a.index("--only") + 1] if "--only" in a else ""
    if not os.path.isdir(BODIES): sys.exit("workshop-3d/ is not here.  It is too large for Git; see workshop-3d/MOVED.md or ask for a copy.")
    if only == "styles":
        finish(import_styles(load(HEADS, "heads.json")), a)
        return
    G, B, L, W = load(BODIES, "gear.json"), load(BODIES, "bodies.json"), load(HEADS, "heads.json"), load(BODIES, "holds.json"); names = B["bones"]; os.makedirs(OUT, exist_ok=True); c = card(G, B, L, W)
    for d in [d for d in ("shapes", "heads", "held", "pictures", "styles") if only != "moves"] + (["moves"] if only != "shapes" else []): shutil.rmtree(J(OUT, d), ignore_errors=True)
    loadouts = sorted(LOADOUTS); items = sorted(c["held"]); MB = lambda x: f"{sum(x) / 1e6:.0f} MB"
    with cf.ProcessPoolExecutor(max(2, min(20, (os.cpu_count() or 4) * 3 // 4))) as pool:
        if only != "moves":
            outfit_jobs = {(t, k) for o in c["outfits"].values() for t, x in o.items() for k in x["pieces"] if not k.startswith("plain_")}
            slot_jobs = {(t, k) for ks in c.get("slot_pieces", {}).values() for k in ks for t in c["pieces"].get(k, {}).get("types", {})}
            jobs = sorted(outfit_jobs | slot_jobs); r = [pool.map(cloth, [(t, k, names) for t, k in jobs], chunksize=2), pool.map(plain, [(t, names, B["types"][t]["joints"][names.index("neck_01")]) for t in TYPES]), pool.map(body, [(t, names, B["types"][t]["joints"]) for t in TYPES]), pool.map(weapon, items), pool.map(face, [(f, names) for f in L["faces"]]), pool.map(style, [(kind, k, f) for kind in ("hair", "beards") for k, x in L[kind].items() for f in x["files"]])]
            for title, x in zip(("clothes", "shirt and hose", "bodies", "weapons", "faces", "hair and beards"), r): x = list(x); print(f"{title}: {len(x)} files, {MB(x)}", flush=True)
            os.makedirs(J(OUT, "styles"), exist_ok=True)
            for f, x in L["faces"].items(): shutil.copyfile(J(HEADS, x["img"]), J(OUT, "styles", f"face_{f}.png"))
            for kind in ("hair", "beards"):
                for k, x in L[kind].items():
                    for f, p in x["img"].items(): shutil.copyfile(J(HEADS, p), J(OUT, "styles", f"{kind}_{k}_{f}.png"))
            c["attachments"] = import_attachments(L)
            c["markings"] = import_markings(L)
            r = {f: {} for f in L["faces"]}
            for f, k, x in pool.map(collar, sorted(((f, t, o, [pk for pk in x["pieces"] if c["pieces"][pk]["slot"] != "head"], L["faces"][f]["chin"]) for f in L["faces"] for o, y in c["outfits"].items() for t, x in y.items()), key=lambda x: (x[1], x[2]))): r[f][k] = x
            for f, x in r.items(): shelf(J(OUT, "heads", f"collars_{f}.bin"), {}, x)
            p = glob.glob(J(OUT, "pictures", "*")); print(f"pictures: {len(p)}, {MB(map(os.path.getsize, p))} as files", flush=True)
        if only != "shapes":
            r = [y for x in pool.map(moves, [(t, h, [l]) for t in TYPES for h in HEIGHTS for l in loadouts]) for y in x]; print(f"movements: {len(r)} files, {MB(y[1] for y in r)}"); far = [f"{n}: {', '.join(k)}" for n, _, k in r if k]
            if far: print("CHECK weapons far from the hand:", "; ".join(far))
        for o, t, b in pool.map(covered, [(o, t, [pk for pk in x["pieces"] if c["pieces"][pk]["slot"] != "head"]) for o, y in c["outfits"].items() for t, x in y.items()]): c["outfits"][o][t]["press"] = b
    finish(c, a)


def finish(c, a):
    made = hashlib.md5()      # finished heroes in user:// are made anew when anything here has changed
    for f in sorted(glob.glob(J(OUT, "shapes", "*", "*.bin")) + glob.glob(J(OUT, "heads", "*.bin"))): made.update(open(f, "rb").read())
    made.update(json.dumps(c, sort_keys=True).encode())
    c["version"] = made.hexdigest()[:12]
    with open(J(OUT, "heroes.json"), "w", encoding="utf8", newline="\n") as f: json.dump(c, f, separators=(",", ":"), ensure_ascii=False)
    if "--no-godot" in a: return
    exe = IM.godot()
    if not exe: sys.exit("Godot was not found.  Set GODOT to its .exe, then: godot --headless --path game-godot --import")
    r = subprocess.run([exe, "--headless", "--path", GAME, "--import"], capture_output=True, text=True, encoding="utf8", errors="replace"); bad = [l for l in (r.stdout + r.stderr).splitlines() if re.search("error|fail", l, re.I)]; print("Godot has read everything" if not bad and r.returncode == 0 else "Godot: " + "\n".join(bad[:20]))


if __name__ == "__main__": main()
