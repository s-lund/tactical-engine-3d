#!/usr/bin/env python3
"""Tries poses on the real skin of a finished model in seconds, without building it again.

For builders on the winged kit that have body() -> (m, D) and rig(m, D) -> (M, P, W), and whose model was built once.

    import sys; sys.path.insert(0, ".agents/skills/3d-assets/scripts")
    from poses import Lab
    lab = Lab("gargoyle")                                   # about 20 s, once
    arms, head = "hand_L,grip_L,fore_L", "head,jaw"
    pose = lab.P.pose(lab.trunk(-10, 0, 0, (-22, -18)), lab.W.rest, **lab.g.CROSSED, head=(11, 0, 0))
    print(lab.cuts(pose, [(arms, "hand_R,grip_R,fore_R"), (arms, head)]))      # [] = nothing goes through anything
    print(lab.search(lambda q: lab.P.pose(..., L=q["L"], R=q["R"]), dict(L=..., R=...), pairs, cost))

search() varies directions (and plain numbers) around a start until nothing cuts, as near to the start as it gets.  `cost`, if given, is
extra mm-like trouble for a pose (bones -> number): "the wrists must cross the middle".  Run two or three seeds at once in separate
processes and take the best.  Afterwards build, and let `a3d.py through` judge the finished movement: it also sees the moments between."""
import fnmatch, functools, importlib.util, sys, time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; SHOP = ROOT / "workshop-3d" / "monsters"
sys.path[:0] = [str(HERE), str(SHOP / "black_dragon")]


class Lab:
    def __init__(self, kind):
        import winged_kit as kit
        from a3d import home
        from glb import Glb, Moving
        from slim_glb import islands
        for n in ("bake", "unwrap", "paint"): setattr(kit.Model, n, lambda self, *a, **k: None)      # only the skeleton is needed
        spec = importlib.util.spec_from_file_location(f"{kind}_build", SHOP / kind / "build.py"); self.g = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.g)
        m, self.D = self.g.body(); self.M, self.P, self.W = self.g.rig(m, self.D); self.trunk, self.islands = kit.trunk, islands
        v = self.v = Moving(Glb(home(kind) / f"{kind}.glb")); self.names = np.array(v.names); self.own = self.names[v.J[np.arange(len(v.J)), v.W.argmax(1)]]; self.strong = v.W.max(1) > .6
        at = {n: np.linalg.inv(v.inverse[i])[:3, 3] * 1000 for i, n in enumerate(v.names)}; ks = [n for n in at if n in self.M.b]; a, b = np.array([at[n] for n in ks]), np.array([self.M.b[n][1] for n in ks])
        self.size = np.linalg.norm(a - a.mean(0)) / np.linalg.norm(b - b.mean(0)); move = b.mean(0) - a.mean(0) / self.size      # the finished file is scaled to the height on its card, the builder is not
        if np.abs(a / self.size + move - b).max() > 2: raise SystemExit(f"{kind}: the skeleton of the builder is not the one in the file. Build it first.")
        self.V = v.V * 1000 / self.size + move

    def skin(self, pose):
        """Places of all points in a pose (mm of the builder), and of the bones."""
        _, _, R, X = self.M.solve(self.M.spread(pose)); used = [n in X for n in self.names]; B = np.zeros((len(self.names), 3, 4))
        for j, n in enumerate(self.names):
            if used[j]: B[j, :, :3] = R[n]; B[j, :, 3] = X[n] - R[n] @ self.M.b[n][1]
        T = np.einsum("nk,nkij->nij", self.v.W, B[self.v.J]); return np.einsum("nij,nj->ni", T[:, :, :3], self.V) + T[:, :, 3], X

    @functools.lru_cache(None)
    def part(self, names):
        w = np.array([any(fnmatch.fnmatch(n, q) for q in names.split(",")) for n in self.own]) & self.strong; return self.v.F[w[self.v.F].all(1)]

    def cuts(self, pose, pairs, P=None):
        P = self.skin(pose)[0] if P is None else P; out = []
        for a, b in pairs:
            A, B = self.part(a), self.part(b)
            if len(set(self.islands(P, np.vstack([A, B]), np.r_[np.zeros(len(A), int), np.ones(len(B), int)], 2).tolist())) == 1: out.append((a, b))
        return out

    def search(self, make, start, pairs, cost=None, seconds=40, seed=1, wide=.20):
        """start: {name: direction, list of directions + optional grip, or number}.  Returns (trouble, cuts, values), best first."""
        rng = np.random.default_rng(seed); unit = lambda v: np.array(v, float) / np.linalg.norm(v)
        def vary(x, s):
            if np.isscalar(x): return float(x + rng.normal(0, 25 * s))
            return tuple(vary(q, s) if not np.isscalar(q) else q for q in x) if not all(np.isscalar(q) for q in x) else tuple(unit(unit(x) + rng.normal(0, s, 3)).round(2))
        def far(x, y): return abs(x - y) if np.isscalar(x) else sum(far(a, b) for a, b in zip(x, y)) if not all(np.isscalar(q) for q in x) else 30 * float(np.linalg.norm(unit(x) - unit(y)))
        best, top, found, end = start, 1e9, [], time.time() + seconds
        while time.time() < end:
            q = {k: vary(x, wide) for k, x in best.items()}; pose = make(q); P, X = self.skin(pose); t = sum(far(q[k], start[k]) for k in q) + (cost(X) if cost else 0)
            if t > top + 30: continue      # cannot become the best any more
            c = self.cuts(pose, pairs, P); t += 200 * len(c); found.append((round(t, 1), c, q))
            if t < top: top, best, wide = t, q, .12
        return sorted(found, key=lambda x: x[0])
