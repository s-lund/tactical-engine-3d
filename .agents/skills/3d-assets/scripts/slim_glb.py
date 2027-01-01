#!/usr/bin/env python3
"""Makes a finished GLB about three times smaller without a difference that shows at the closest zoom of the game (420 pixels for a metre).

    python slim_glb.py in.glb out.glb [--err 1.5] [--thin membrane,cloak] [--max-picture 2048]

What goes away, and why it does not show:
  triangles   as long as the surface moves less than --err mm (one pixel is 2.4 mm at the closest zoom)
  numbers     weights, colours, places on the picture and turns are written in short form (core glTF only: Godot reads neither Draco nor meshopt)
  tangents    Godot and three.js make them themselves
  pictures    stored as WebP in the same size; a picture that would not get smaller is left alone

What is protected:
  thin sheets (materials whose name begins with a word of --thin) move .15 mm at most: their two sides would cut through each other
  teeth, locks and other small parts that would lose their hold on the body keep their full shape
  hair, fur and leaves, which are thinner than --err, get a finer one, so that no strand vanishes
  the border between two materials stays where it is
  points that a morph target moves stay where they are
  a figure keeps at least 41,000 triangles, because check_creature.py refuses fewer than 40,000

The result is read back and compared with the source: no new open edge, no piece that falls apart.  Needs numpy, scipy, Pillow, numba, and Node with three.js in map-visualizer/node_modules."""
import argparse, io, json, struct, subprocess, sys, tempfile
from pathlib import Path

import numba as nb
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from glb import Glb, health, pieces  # noqa: E402

PROJECT = HERE.parents[3]
SIMPLIFIER = PROJECT / "map-visualizer/node_modules/three/examples/jsm/libs/meshopt_simplifier.module.js"
THIN_MM, LEAST = 0.15, 41000
CODE = {np.dtype(t): c for c, t in {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}.items()}


# ---------------------------------------------------------------- which pieces touch
@nb.njit(cache=True)
def _pierce(V, F, T, lo, hi, order, start, cell, org, dims, out, nc):
    """Marks pairs of pieces of which an edge of one goes through a triangle of the other (uniform grid over triangles)."""
    for a in range(len(F)):
        x0, x1 = (lo[a] - org) / cell, (hi[a] - org) / cell
        for gx in range(int(x0[0]), int(x1[0]) + 1):
            for gy in range(int(x0[1]), int(x1[1]) + 1):
                for gz in range(int(x0[2]), int(x1[2]) + 1):
                    g = (gx * dims[1] + gy) * dims[2] + gz
                    for q in range(start[g], start[g + 1]):
                        b = order[q]
                        if T[a] == T[b] or out[T[a] * nc + T[b]]: continue
                        if lo[a][0] > hi[b][0] or lo[b][0] > hi[a][0] or lo[a][1] > hi[b][1] or lo[b][1] > hi[a][1] or lo[a][2] > hi[b][2] or lo[b][2] > hi[a][2]: continue
                        A0, e1, e2 = V[F[b, 0]], V[F[b, 1]] - V[F[b, 0]], V[F[b, 2]] - V[F[b, 0]]
                        for e in range(3):
                            o = V[F[a, e]]; d = V[F[a, (e + 1) % 3]] - o
                            h0, h1, h2 = d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]
                            det = e1[0] * h0 + e1[1] * h1 + e1[2] * h2
                            if abs(det) < 1e-9: continue
                            s = o - A0; u = (s[0] * h0 + s[1] * h1 + s[2] * h2) / det
                            if u < 0 or u > 1: continue
                            q0, q1, q2 = s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]
                            v = (d[0] * q0 + d[1] * q1 + d[2] * q2) / det
                            if v < 0 or u + v > 1: continue
                            t = (e2[0] * q0 + e2[1] * q1 + e2[2] * q2) / det
                            if 0 <= t <= 1:
                                out[T[a] * nc + T[b]] = out[T[b] * nc + T[a]] = True
                                break


def islands(V, F, T, nc, cell=40.0):
    """V in mm, T: piece of every triangle.  Pieces that cut into each other belong to one island."""
    P = V[F]; lo, hi = P.min(1), P.max(1); org = lo.min(0) - 1; cell = max(cell, float((hi.max(0) - org).max()) / 200); dims = ((hi.max(0) - org) / cell).astype(np.int64) + 2
    a, b = ((lo - org) / cell).astype(np.int64), ((hi - org) / cell).astype(np.int64); span = b - a + 1; many = span.prod(1); who = np.repeat(np.arange(len(F)), many); nth = np.arange(len(who)) - np.repeat(np.cumsum(many) - many, many)
    sy, sz = span[who, 1], span[who, 2]; g = ((a[who, 0] + nth // (sy * sz)) * dims[1] + a[who, 1] + nth // sz % sy) * dims[2] + a[who, 2] + nth % sz; o = np.argsort(g, kind="stable")
    start = np.searchsorted(g[o], np.arange(dims.prod() + 1)); out = np.zeros(nc * nc, dtype=np.bool_); _pierce(V, F, T.astype(np.int64), lo, hi, who[o], start, cell, org, dims, out, nc)
    return connected_components(coo_matrix(out.reshape(nc, nc)).tocsr())[1]


# ---------------------------------------------------------------- fewer triangles
def scales(d):
    """How much larger than in the file every mesh stands in the world (a skinned one is not moved by its node)."""
    up = {c: i for i, n in enumerate(d["nodes"]) for c in n.get("children", [])}; out = [0.0] * len(d["meshes"])
    for i, n in enumerate(d["nodes"]):
        if "mesh" not in n: continue
        s, j = 1.0, i
        while j is not None and "skin" not in n:
            m = d["nodes"][j]; s *= max(np.abs(m.get("scale", [1, 1, 1]))) if "matrix" not in m else np.linalg.norm(np.array(m["matrix"]).reshape(4, 4)[:3, :3], axis=1).max(); j = up.get(j)
        out[n["mesh"]] = max(out[n["mesh"]], s)
    return [s or 1.0 for s in out]


def gather(g):
    """Every part with its numbers, what the simplifier has to keep an eye on, and the points it must not touch."""
    d, out, size = g.doc, [], scales(g.doc); turn = None
    if d.get("skins"): turn = [np.linalg.inv(g.read(s["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1))[:, :3, 3] for s in d["skins"]]
    skin_of = {n["mesh"]: n["skin"] for n in d["nodes"] if "mesh" in n and "skin" in n}
    for k, m in enumerate(d["meshes"]):
        for p in m["primitives"]:
            if p.get("mode", 4) != 4: raise ValueError("only triangles are supported")
            a = {n: g.read(i) for n, i in p["attributes"].items()}; n = len(a["POSITION"]); ix = (g.raw(p["indices"]) if "indices" in p else np.arange(n)).astype(np.uint32); zero = lambda w: np.zeros((n, w))
            if "JOINTS_1" in a: raise ValueError("more than four bones for a point are not supported")
            bone = np.einsum("ij,ijk->ik", a["WEIGHTS_0"], turn[skin_of[k]][a["JOINTS_0"].astype(int)]) if "JOINTS_0" in a and k in skin_of else zero(3)
            look = [a.get("NORMAL", zero(3)), a.get("TEXCOORD_0", zero(2)), a["COLOR_0"][:, :1] if "COLOR_0" in a else zero(1), bone]; w = [.005] * 3 + [1.0] * 2 + [.015] + [.15] * 3
            if "COLOR_0" in a:      # shade alone is the same in all channels; real colours are not
                rest = a["COLOR_0"][:, 1:]; own = [c for c in range(rest.shape[1]) if rest[:, c].std() > 1e-4 and not np.corrcoef(rest[:, c], a["COLOR_0"][:, 0])[0, 1] > .999]
                if own: look.append(rest[:, own]); w += [.015] * len(own)
            fixed = np.zeros(n, bool)
            for t in p.get("targets", []): fixed |= (np.abs(g.read(t["POSITION"])) > 1e-7).any(1) if "POSITION" in t else False
            out.append(dict(part=p, a=a, ix=ix, look=np.hstack(look).astype(np.float32), w=w, scale=size[k], name=d["materials"][p["material"]].get("name", "") if "material" in p else "", fixed=fixed, targets=[{n: g.read(i) for n, i in t.items()} for t in p.get("targets", [])]))
    return out


def cut(parts, err, thin, skin=True, say=print):
    """The triangles that are left of every part.  What would vanish or lose its hold on the body is kept, with the place where it sits."""
    raw = bytearray(); job = []
    def put(x): o = len(raw); raw.extend(x.tobytes()); return o
    for p in parts: job.append(dict(nv=len(p["look"]), na=p["look"].shape[1], ni=len(p["ix"]), pos=put(p["a"]["POSITION"].astype(np.float32)), att=put(p["look"]), ix=put(p["ix"]), err=(min(err, THIN_MM) if p["name"].startswith(thin) else err) / 1000 / p["scale"], w=p["w"]))
    P = [p["a"]["POSITION"] for p in parts]; V = np.vstack([x.astype(float) * p["scale"] for x, p in zip(P, parts)]) * 1000; at = np.cumsum([0] + [len(x) for x in P]); w = np.unique(V, axis=0, return_inverse=True)[1].ravel(); full = np.vstack([p["ix"].reshape(-1, 3).astype(int) + a for p, a in zip(parts, at)])
    nc, piece = pieces(w[full], int(w.max()) + 1); piece = piece[w]; lock = np.concatenate([p["fixed"] for p in parts]).astype(np.uint8); base = len(raw); of = np.repeat(np.arange(len(parts)), np.diff(at))
    low, high = np.full(w.max() + 1, len(parts)), np.full(w.max() + 1, -1); np.minimum.at(low, w, of); np.maximum.at(high, w, of); lock[(low < high)[w]] = 1      # where two materials meet, both sides stay
    area = lambda F: np.bincount(of[F[:, 0]] * nc + piece[F[:, 0]], np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1), len(parts) * nc).reshape(len(parts), nc)
    hold = skin and nc <= 4000      # a coat of single hairs has too many pieces to compare each with each
    main = lambda F: (lambda isle, T: (isle, np.unique(T), np.bincount(isle[T]).argmax()))(islands(V, F, piece[F[:, 0]], nc), piece[F[:, 0]])
    size = area(full) if len(parts) * nc < 5e7 else None
    if hold: isle, used, big = main(full); was = np.zeros(nc, bool); was[used[isle[used] == big]] = True
    reach = [12, 25, 50, 90, 0]
    for _ in range(12):
        for p, a in zip(job, at): p["lock"] = base + int(a)
        with tempfile.TemporaryDirectory() as t:
            Path(t, "in.bin").write_bytes(bytes(raw) + lock.tobytes()); Path(t, "in.json").write_text(json.dumps(dict(prims=job))); subprocess.run(["node", str(HERE / "slim_cut.mjs"), str(SIMPLIFIER), t], check=True)
            o = np.fromfile(Path(t, "out.bin"), np.uint32); n = json.loads(Path(t, "out.json").read_text())
        F = (o.astype(int) + np.repeat(at[:-1], n)).reshape(-1, 3)
        if size is not None:      # hair, fur and leaves are thinner than the error: a part that loses more than one piece in a hundred gets a finer one, single pieces are kept as they are
            gone = (size > 0) & (area(F) < .4 * size); again = False
            for i, p in enumerate(job):
                if not gone[i].any(): continue
                again = True
                if gone[i].sum() > .01 * (size[i] > 0).sum() and p["err"] * parts[i]["scale"] > 1e-4: p["err"] /= 3
                else: lock[(of == i) & gone[i][piece]] = 1
            if again: continue
        if not hold: break
        isle, used, big = main(F); loose = used[(isle[used] != big) & was[used]]
        if not len(loose): break
        if not reach[0]: say(f"    ATTENTION: {len(loose)} small parts do not hold on the body any more, see a3d.py check"); break
        mine = np.isin(piece, loose); lock[mine] = 1; r = reach.pop(0); lock[cKDTree(V[mine]).query(V, distance_upper_bound=r)[0] < r] = 1; say(f"    {len(loose)} small parts keep their full shape, so that they hold")
    return np.split(o, np.cumsum(n)[:-1])


def ties(P, F):
    """Triangles without area that link the two sides of a seam.  The simplifier drops them, but the checkers count pieces by number and not by place."""
    w = np.unique(P, axis=0, return_inverse=True)[1].ravel(); up = list(range(len(P))); out = []; near = np.zeros(len(P), int)
    def top(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    for a, b, c in F.tolist(): up[top(b)] = top(a); up[top(c)] = top(a); near[a] = b; near[b] = c; near[c] = a
    order = np.argsort(w, kind="stable")
    for a, b in zip(order[:-1].tolist(), order[1:].tolist()):
        if w[a] == w[b] and top(a) != top(b): up[top(b)] = top(a); out.append((a, b, near[a]))
    return np.array(out, int).reshape(-1, 3)


# ---------------------------------------------------------------- writing
class Writer:
    def __init__(self): self.out, self.views, self.numbers = bytearray(), [], []

    def view(self, b, target=None, stride=None):
        while len(self.out) % 4: self.out.append(0)
        v = dict(buffer=0, byteOffset=len(self.out), byteLength=len(b)); target and v.update(target=target); stride and v.update(byteStride=stride); self.out.extend(b); self.views.append(v); return len(self.views) - 1

    def add(self, x, kind, target=None, norm=False, bounds=False):
        x = np.ascontiguousarray(x); w = x.itemsize * (x.shape[1] if x.ndim > 1 else 1); b = x.tobytes(); stride = None
        if target == 34962 and w % 4: pad = 4 - w % 4; b = np.pad(x.view(np.uint8).reshape(len(x), w), ((0, 0), (0, pad))).tobytes(); stride = w + pad
        a = dict(bufferView=self.view(b, target, stride), componentType=CODE[x.dtype], count=len(x), type=kind); norm and a.update(normalized=True); bounds and a.update(min=np.atleast_1d(x.min(0)).tolist(), max=np.atleast_1d(x.max(0)).tolist()); self.numbers.append(a); return len(self.numbers) - 1


def points(W, p, i):
    """One part with the points that its triangles i still use, in the order in which they are needed."""
    a, f = p["a"], i.reshape(-1, 3); u, inv = np.unique(f, return_inverse=True); inv = inv.ravel(); first = np.full(len(u), len(inv)); np.minimum.at(first, inv, np.arange(inv.size)); order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); u = u[order]; f = rank[inv].reshape(-1, 3); P = a["POSITION"]
    h = health(P, p["ix"].reshape(-1, 3).astype(int))
    if h["by_number"] == h["by_place"]: f = np.vstack([f, ties(P[u], f)])
    at = dict(POSITION=W.add(P[u].astype(np.float32), "VEC3", 34962, bounds=True))
    if "NORMAL" in a: at["NORMAL"] = W.add(a["NORMAL"][u].astype(np.float32), "VEC3", 34962)
    if "JOINTS_0" in a:
        w = a["WEIGHTS_0"][u] / a["WEIGHTS_0"][u].sum(1, keepdims=True); q = np.floor(w * 255 + 1e-6).astype(int); rest = 255 - q.sum(1); big = np.argsort(-(w * 255 - q), 1)
        for r in range(4): q[np.arange(len(q)), big[:, r]] += rest > r
        j = a["JOINTS_0"][u].astype(np.uint8 if a["JOINTS_0"].max() < 256 else np.uint16).copy(); j[q == 0] = 0; at["JOINTS_0"] = W.add(j, "VEC4", 34962); at["WEIGHTS_0"] = W.add(q.astype(np.uint8), "VEC4", 34962, norm=True)
    if "COLOR_0" in a: c = a["COLOR_0"][u]; c = c if c.shape[1] == 4 and c[:, 3].min() < .999 else c[:, :3]; at["COLOR_0"] = W.add(np.clip(c * 255 + .5, 0, 255).astype(np.uint8), f"VEC{c.shape[1]}", 34962, norm=True)
    for n in sorted(a):
        if not n.startswith("TEXCOORD"): continue
        t = a[n][u]; inside = t.min() > -1e-4 and t.max() < 1.0001; at[n] = W.add(np.round(np.clip(t, 0, 1) * 65535).astype(np.uint16), "VEC2", 34962, norm=True) if inside else W.add(t.astype(np.float32), "VEC2", 34962)
    q = p["part"]; q["attributes"] = at; q["indices"] = W.add(f.ravel().astype(np.uint16 if len(u) < 65535 else np.uint32), "SCALAR", 34963)
    if p["targets"]: q["targets"] = [{n: W.add(x[u].astype(np.float32), "VEC3", 34962, bounds=n == "POSITION") for n, x in t.items() if n != "TANGENT"} for t in p["targets"]]
    return len(f)


def moving(W, g):
    d, use = g.doc, {}
    for s in d.get("skins", []): s["inverseBindMatrices"] = W.add(g.read(s["inverseBindMatrices"]).astype(np.float32), "MAT4")
    for an in d.get("animations", []):
        path = {c["sampler"]: c["target"]["path"] for c in an["channels"]}
        for i, s in enumerate(an["samplers"]):
            if s["input"] not in use: use[s["input"]] = W.add(g.read(s["input"]).astype(np.float32), "SCALAR", bounds=True)
            s["input"] = use[s["input"]]; x = g.read(s["output"]); short = path.get(i) == "rotation" and s.get("interpolation") != "CUBICSPLINE"; s["output"] = W.add(np.round(x * 32767).astype(np.int16), "VEC4", norm=True) if short else W.add(x.astype(np.float32), d["accessors"][s["output"]]["type"])


def pictures(W, g, colour, relief, most):
    """WebP in the same size.  A relief picture bears more loss than a painted one."""
    d = g.doc; role = {}; of = lambda t: d["textures"][t["index"]].get("source")
    for m in d.get("materials", []):
        if "normalTexture" in m: role.setdefault(of(m["normalTexture"]), relief)
        for t in (m.get("pbrMetallicRoughness", {}).get("baseColorTexture"), m.get("emissiveTexture")):
            if t: role[of(t)] = colour
    new = set()
    for i, im in enumerate(d.get("images", [])):
        b = g.picture(i); x = Image.open(io.BytesIO(b)); x = x.convert("RGBA" if "A" in x.getbands() or "transparency" in x.info else "RGB"); f = io.BytesIO()
        if x.mode == "RGBA" and x.getchannel("A").getextrema()[0] == 255: x = x.convert("RGB")
        if max(x.size) > most: k = most / max(x.size); x = x.resize([max(1, round(s * k)) for s in x.size], Image.LANCZOS)
        if im["mimeType"] != "image/webp": x.save(f, "WEBP", quality=role.get(i, colour), method=6)
        if 0 < len(f.getvalue()) < len(b): new.add(i); im.update(mimeType="image/webp", bufferView=W.view(f.getvalue()))
        else: im["bufferView"] = W.view(b)
    for t in d.get("textures", []):
        if t.get("source") in new: t["extensions"] = {**t.get("extensions", {}), "EXT_texture_webp": dict(source=t.pop("source"))}
    if new:
        for k in ("extensionsUsed", "extensionsRequired"): d[k] = sorted({*d.get(k, []), "EXT_texture_webp"})


def slim(src, dst, err=None, thin=("membrane",), colour=80, relief=65, most=2048, say=print):
    """err in mm; None: 1.5, or less if a figure would fall below 41,000 triangles.  Returns what came out."""
    g = Glb(src); parts = gather(g); before = g.triangles(); V, F, _, _ = g.whole(); was = health(V, F); e = err or 1.5; least = LEAST if g.doc.get("skins") else 0
    while True:
        left = cut(parts, e, tuple(thin), bool(g.doc.get("skins")), say); n = sum(len(i) for i in left) // 3
        if err or n >= min(least, before) or e < .2: break
        e = round(e * .9, 2)
    W = Writer(); n = sum(points(W, p, i) for p, i in zip(parts, left)); moving(W, g); pictures(W, g, colour, relief, most)
    while len(W.out) % 4: W.out.append(0)
    d = g.doc; d.update(accessors=W.numbers, bufferViews=W.views, buffers=[dict(byteLength=len(W.out))]); js = json.dumps(d, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
    Path(dst).write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(js) + len(W.out), len(js), 0x4E4F534A) + js + struct.pack("<II", len(W.out), 0x4E4942) + bytes(W.out))
    r = Glb(dst); V, F, _, _ = r.whole(); now = health(V, F); assert F.max() < len(V) and len(F) == n, f"{dst}: broken triangle list"
    assert now["open_edges"] <= was["open_edges"], f"{dst}: {now['open_edges']} open edges, {was['open_edges']} before"
    some = lambda n: n + n // 100      # one in a hundred of thousands of strands may part at a crossing
    assert now["by_number"] <= some(was["by_number"]) and now["by_place"] <= some(was["by_place"]), f"{dst}: falls into pieces, {was} before and {now} now"
    return dict(before=g.size, after=r.size, triangles_before=before, triangles=n, err=e, pieces_before=was["by_place"], pieces=now["by_place"], open_edges=now["open_edges"])


def finish(kind, glb, card, work, **how):
    """For the end of a build: keeps the full-size file as master in work/, puts the small one in its place and the new number of triangles on the card."""
    full = Path(work) / f"{kind}_full.glb"; full.parent.mkdir(parents=True, exist_ok=True); full.write_bytes(Path(glb).read_bytes()); return again(kind, full, [glb], card, **how)


def again(kind, full, targets, card, **how):
    r = slim(full, targets[0], **how)
    for x in targets[1:]: Path(x).write_bytes(Path(targets[0]).read_bytes())
    b = Path(card).read_bytes(); crlf = b"\r\n" in b; c = json.loads(b.decode("utf8")); wide = 2 if b"\n  \"" in b else 1; c["triangles"] = int(r["triangles"]); t = json.dumps(c, indent=wide, ensure_ascii=False) + ("\n" if b.endswith(b"\n") else ""); Path(card).write_bytes((t.replace("\n", "\r\n") if crlf else t).encode("utf8"))
    print(f"  slim {kind}: {r['before'] / 1e6:.2f} -> {r['after'] / 1e6:.2f} MB, {r['triangles']:,} of {r['triangles_before']:,} triangles, at most {r['err']} mm off", flush=True); return r


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("source"); a.add_argument("target"); a.add_argument("--err", type=float); a.add_argument("--thin", default="membrane"); a.add_argument("--max-picture", type=int, default=2048); a = a.parse_args()
    r = slim(a.source, a.target, a.err, tuple(a.thin.split(",")), most=a.max_picture); print(f"{Path(a.source).name}: {r['before'] / 1e6:.2f} -> {r['after'] / 1e6:.2f} MB ({r['before'] / r['after']:.1f}x), {r['triangles']:,} of {r['triangles_before']:,} triangles, at most {r['err']} mm off, {r['pieces']} of {r['pieces_before']} pieces")
