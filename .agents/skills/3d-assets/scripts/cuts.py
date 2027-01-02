"""Where one part of a figure really cuts another, in every movement: edges through triangles, 12 looks a second.

python cuts.py KIND "hand_*" "skirt_*,pelvis"            all movements
python cuts.py KIND "hand_*" "skirt_*,pelvis" attack,hit  only these

`a3d.py through` looks at nearest points: quick, good for finding places, but it can be wrong on thin cloth and between two hands.  This one is exact.
It names the time, the length of the cut and its middle (mm; left +x, up +y, ahead +z).  Parts are chosen by the bone that leads them.  A cut of a few mm for one look is a touch."""
import concurrent.futures as cf, fnmatch, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))


def cuts(P, E, T):
    """Points where the edges E go through the triangles T."""
    none = np.zeros((0, 3)); el, eh, tl, th = P[E].min(1), P[E].max(1), P[T].min(1), P[T].max(1)
    for _ in range(2):      # only what lies near each other
        if not len(E) or not len(T): return none
        k = ((tl <= eh.max(0)) & (th >= el.min(0))).all(1); T, tl, th = T[k], tl[k], th[k]
        if not len(T): return none
        k = ((el <= th.max(0)) & (eh >= tl.min(0))).all(1); E, el, eh = E[k], el[k], eh[k]
    if not len(E): return none
    a = P[T[:, 0]]; u_, v_ = P[T[:, 1]] - a, P[T[:, 2]] - a; out = [none]
    for i in range(0, len(E), 150):
        p = P[E[i:i + 150, 0]]; d = P[E[i:i + 150, 1]] - p; h = np.cross(d[:, None], v_[None]); det = (u_[None] * h).sum(-1); ok = np.abs(det) > 1e-9; f = 1 / np.where(ok, det, 1)
        s = p[:, None] - a[None]; q = np.cross(s, u_[None]); u, v, t = f * (s * h).sum(-1), f * (d[:, None] * q).sum(-1), f * (v_[None] * q).sum(-1)
        y, z = np.nonzero(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)); out.append(p[y] + t[y, z][:, None] * d[y])
    return np.concatenate(out)


def clip_cuts(path, one, two, clip):
    from glb import Glb, Moving
    m = Moving(Glb(path)); names = np.array([n.lower() for n in m.names]); own = names[m.J[np.arange(len(m.J)), m.W.argmax(1)]]
    part = lambda p: m.F[np.isin(own, [n for n in names if any(fnmatch.fnmatch(n, q) for q in p.lower().split(","))])[m.F].all(1)]
    edges = lambda F: np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0)
    A, B = part(one), part(two); Ea, Eb = edges(A), edges(B); hit = []
    if not len(A) or not len(B): return clip, None
    for t in np.arange(0, m.length(clip) + 1e-6, 1 / 12):
        P = m.at(clip, min(float(t), m.length(clip))) * 1000; c = np.concatenate([cuts(P, Ea, B), cuts(P, Eb, A)])
        if len(c): hit.append((round(float(t), 2), round(float(np.ptp(c, 0).max())), c.mean(0).round().astype(int).tolist()))
    return clip, hit


if __name__ == "__main__":
    if len(sys.argv) < 4: raise SystemExit(__doc__)
    import a3d
    kind, one, two = sys.argv[1:4]; path = str(a3d.home(kind) / f"{kind}.glb"); clips = sys.argv[4].split(",") if len(sys.argv) > 4 else list(a3d.card_of(kind, "shop")["animations"])
    with cf.ProcessPoolExecutor(min(5, len(clips))) as ex:
        for clip, hit in ex.map(clip_cuts, *zip(*[(path, one, two, c) for c in clips])):
            if hit is None: print(f"no such part: {one} or {two}"); break
            print(f"{kind} {clip}: " + (f"{one} never cuts {two}" if not hit else f"{one} CUTS {two} at {len(hit)} looks, longest: " + "; ".join(f"{h[1]} mm at {h[0]} s {h[2]}" for h in sorted(hit, key=lambda h: -h[1])[:3])))
