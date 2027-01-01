"""Reads GLB files for the other tools of this skill: numbers of an accessor, connected pieces, and the shape of a skinned figure at any moment of a movement."""
import json, struct
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
FULL = {np.int8: 127.0, np.uint8: 255.0, np.int16: 32767.0, np.uint16: 65535.0}


class Glb:
    def __init__(self, path):
        b = Path(path).read_bytes(); n = struct.unpack_from("<I", b, 12)[0]
        self.path, self.size, self.doc, self.bin = Path(path), len(b), json.loads(b[20:20 + n]), b[28 + n:]

    def raw(self, i):
        """The numbers as they are stored."""
        a = self.doc["accessors"][i]; k, t = NC[a["type"]], CT[a["componentType"]]
        if "sparse" in a or "bufferView" not in a: raise ValueError(f"{self.path.name}: sparse numbers are not supported")
        v = self.doc["bufferViews"][a["bufferView"]]; at = v.get("byteOffset", 0) + a.get("byteOffset", 0); w = np.dtype(t).itemsize * k; step = v.get("byteStride") or w
        if step == w: x = np.frombuffer(self.bin, t, a["count"] * k, at)
        else: x = np.lib.stride_tricks.as_strided(np.frombuffer(self.bin, np.uint8, step * (a["count"] - 1) + w, at), (a["count"], w), (step, 1)).copy().view(t).ravel()
        return x.reshape(-1, k) if k > 1 else x

    def read(self, i):
        """The numbers as they are meant: whole numbers that stand for 0 to 1 become fractions."""
        x = self.raw(i); a = self.doc["accessors"][i]
        return np.maximum(x / FULL[x.dtype.type], -1).astype(np.float32) if a.get("normalized") else x

    def picture(self, i):
        v = self.doc["bufferViews"][self.doc["images"][i]["bufferView"]]; o = v.get("byteOffset", 0); return self.bin[o:o + v["byteLength"]]

    def parts(self): return [p for m in self.doc.get("meshes", []) for p in m["primitives"]]

    def triangles(self):
        return sum(self.doc["accessors"][p["indices"] if "indices" in p else p["attributes"]["POSITION"]]["count"] // 3 for p in self.parts())

    def whole(self):
        """All parts as one: points, triangles, bones and weights (None without a skin)."""
        V, F, J, W, n = [], [], [], [], 0
        for p in self.parts():
            a = p["attributes"]; v = self.read(a["POSITION"]); V.append(v); F.append((self.raw(p["indices"]).astype(int) if "indices" in p else np.arange(len(v))).reshape(-1, 3) + n); n += len(v)
            if "JOINTS_0" in a: J.append(self.raw(a["JOINTS_0"]).astype(int)); W.append(self.read(a["WEIGHTS_0"]))
        skinned = len(J) == len(V) and len(J) > 0
        return np.vstack(V), np.vstack(F), np.vstack(J) if skinned else None, np.vstack(W) if skinned else None


def pieces(F, n):
    """A number for every point: points that hang together by triangles have the same one."""
    return connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n)))


def health(V, F):
    """Counts what a viewer may see as holes or loose parts: open edges by place, and pieces by number and by place."""
    w = np.unique(V, axis=0, return_inverse=True)[1].ravel(); f = w[F]; g = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    e = np.unique(np.sort(np.vstack([g[:, :2], g[:, 1:], g[:, ::2]]), 1), axis=0, return_counts=True)[1]; used = lambda q, n: len(np.unique(pieces(q, n)[1][q[:, 0]]))
    return dict(open_edges=int((e % 2).sum()), by_number=used(F, len(V)), by_place=used(g, int(w.max()) + 1))


class Moving:
    """A skinned figure in motion.  m = Moving(glb); m.at("attack", .9) gives all points in metres."""
    def __init__(self, g):
        self.g, d = g, g.doc; self.nodes = d["nodes"]; self.V, self.F, self.J, self.W = g.whole(); self.joints = d["skins"][0]["joints"]; self.names = [self.nodes[j].get("name", str(j)) for j in self.joints]
        self.inverse = g.read(d["skins"][0]["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); up = {c: i for i, n in enumerate(self.nodes) for c in n.get("children", [])}; self.up = up; self.order = []
        def visit(i):
            if i in self.order: return
            if i in up: visit(up[i])
            self.order.append(i)
        for i in range(len(self.nodes)): visit(i)
        if self.J is None:      # a weapon that hangs on the hand as a thing of its own: its node counts as one more bone
            J, W = [], []; at = {n["mesh"]: i for i, n in enumerate(self.nodes) if "mesh" in n}; self.joints = list(self.joints)
            for m, mesh in enumerate(d["meshes"]):
                for p in mesh["primitives"]:
                    a = p["attributes"]; n = d["accessors"][a["POSITION"]]["count"]
                    if "JOINTS_0" in a: J.append(g.raw(a["JOINTS_0"]).astype(int)); W.append(g.read(a["WEIGHTS_0"])); continue
                    if at[m] not in self.joints: self.joints.append(at[m]); self.names.append("held " + self.nodes[at[m]].get("name", str(m))); self.inverse = np.concatenate([self.inverse, np.eye(4)[None]])
                    J.append(np.tile([self.joints.index(at[m]), 0, 0, 0], (n, 1))); W.append(np.tile([1.0, 0, 0, 0], (n, 1)))
            self.J, self.W = np.vstack(J), np.vstack(W)
        self.clips = {}
        for a in d.get("animations", []):
            self.clips[a["name"]] = [(c["target"]["node"], c["target"]["path"], g.read(a["samplers"][c["sampler"]]["input"]).ravel(), g.read(a["samplers"][c["sampler"]]["output"]).astype(float)) for c in a["channels"] if c["target"]["path"] in ("rotation", "translation", "scale")]

    def length(self, clip): return max(float(t[-1]) for _, _, t, _ in self.clips[clip])

    def at(self, clip, when):
        now = {i: dict(t=np.array(n.get("translation", [0, 0, 0]), float), r=np.array(n.get("rotation", [0, 0, 0, 1]), float), s=np.array(n.get("scale", [1, 1, 1]), float)) for i, n in enumerate(self.nodes)}
        for node, path, t, x in self.clips[clip]:
            k = int(np.clip(np.searchsorted(t, when) - 1, 0, max(len(t) - 2, 0))); a, b = x[k], x[min(k + 1, len(t) - 1)]; f = 0 if len(t) < 2 else float(np.clip((when - t[k]) / max(t[k + 1] - t[k], 1e-9), 0, 1))
            if path == "rotation" and a @ b < 0: b = -b
            v = a + (b - a) * f; now[node][path[0]] = v / np.linalg.norm(v) if path == "rotation" else v
        M = {}
        for i in self.order:
            x, y, z, w = now[i]["r"]; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            m = np.eye(4); m[:3, :3] = R * now[i]["s"]; m[:3, 3] = now[i]["t"]; M[i] = M[self.up[i]] @ m if i in self.up else m
        B = np.stack([M[j] for j in self.joints]) @ self.inverse; P = np.c_[self.V, np.ones(len(self.V))]; out = np.zeros((len(P), 3))
        for k in range(4): out += self.W[:, k:k + 1] * np.einsum("nij,nj->ni", B[self.J[:, k], :3, :], P)
        return out
