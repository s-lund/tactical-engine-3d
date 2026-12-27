"""Additional recipes for heads/tools/bl/styles.py in the 3D workshop.

s is the workshop's running strand builder. Its lengths are in metres, with
+Z up and -Y forward. The same recipe is grown anew on each scaled skull.
"""
import math
from functools import partial

import numpy as np


def names(hair, beards):
    for table, recipes in ((hair, HAIR), (beards, BEARDS)):
        table.update({key: dict(name=label) for key, (label, _) in recipes.items()})


def register(dispatch, studio):
    for kind, recipes in (("hair", HAIR), ("beards", BEARDS)):
        dispatch[kind].update({k: partial(fn, studio) for k, (_, fn) in recipes.items()})


def receding(s):
    """Kellow. Two dwindling temples, a bare crown and a fuller nape."""
    edge = s.steps((0, -50), (36, -36), (57, 14), (70, 20), (75, 29),
                   (92, 40), (116, 48), (150, 53), (180, 54))

    def flow(p, n):
        return s.tangent(s.V(-p.x * 2, .8, -.32 - .65 * s.Y(-.02, .08, p)), n)

    for u, e, p, n in s.roots(1850, margin=lambda u, e: .3 if e < edge(u) + s.rng.normal(0, 3.4) else None):
        d = flow(p, n)
        s.L.add(p, d + n.cross(d) * s.rng.normal(0, .21),
                s.rng.uniform(.028, .059) * s.K, s.rng.uniform(.0015, .0031) * s.K,
                s.rng.uniform(.002, .008) * s.K, 6, 4, flow, .08, .39)
    return dict(low=lambda u, e: float(s.smooth(edge(u) + 2, edge(u) - 6, e)))


def curls(s):
    """The sorcerer's close coils. Each tuft curves back towards the skin."""
    for u, e, p, n in s.roots(1830, margin=lambda u, e: 1):
        a = n.orthogonal().normalized()
        b = n.cross(a)
        phase = s.rng.uniform(0, math.tau)
        reach = s.K * (.77 + .23 * s.Z_(0, .095, p))
        height = s.rng.uniform(.012, .022) * reach
        radius = s.rng.uniform(.008, .015) * reach
        points, normals = [], []
        for t in np.linspace(0, 1, 7):
            theta = phase + t * 3.95
            radial = a * math.cos(theta) + b * math.sin(theta)
            rise = height * math.sin(t * 2.65)
            points.append(p + n * rise + radial * radius * min(1, t * 2.5))
            normals.append(tuple(s.nrm(n + radial * .55)))
        s.L.strand(points, np.array(normals), .0045 * reach, flat=.67, tipw=.24)


def locks(s, side, azimuth, end, spread=.005, count=28):
    """A loose sweep over the temple terminating beside the cheek."""
    for _ in range(count):
        u = math.radians(side * s.rng.uniform(azimuth - 4, azimuth + 4))
        p, n = s.f.on_skull(u, s.line(u) + s.rng.uniform(1, 8))
        swing = s.rng.uniform(-spread, spread)
        x = side * (s.W_ + swing * s.K)
        y = s.f.yc + (-.045 + swing) * s.K
        s.free(p, [p + n * .014 * s.K + s.V(side * .009, .004, -.026) * s.K,
                   s.V(x, y, s.f.ez + .008 * s.K),
                   s.V(x - side * .005 * s.K, y - .007 * s.K, end + .019 * s.K),
                   s.V(x, y, end + s.rng.uniform(-.015, .015) * s.K)],
               s.rng.uniform(.00085, .0019) * s.K, 11, .004, .003 * s.K)


def windblown(s):
    """Hamdir. Lifted off the brow with loose temples and a ragged nape."""
    def flow(p, n):
        swept = s.Z_(.005, .07, p) * (1 - s.Y(-.045, .05, p))
        return s.tangent(s.V(-.5 * swept, .45 + swept, -1.05 + 1.6 * swept), n)

    for u, e, p, n in s.roots(2250, margin=lambda u, e: 1):
        d = flow(p, n)
        h = s.Z_(-.015, .08, p)
        s.L.add(p, d + n.cross(d) * s.rng.normal(0, .24),
                s.rng.uniform(.050, .096) * s.K, s.rng.uniform(.0022, .0041) * s.K,
                s.rng.uniform(.005, .015) * (1 + .68 * h) * s.K,
                8, 4, flow, .065, .4, s.rng.normal(0, .1), free=.36)
    s.rim(flow, 95, 140, lift=(.007, .014))
    for sign in (-1, 1):
        locks(s, sign, 49, s.f.ez - (.042 if sign == 1 else .018) * s.K)
    for u, e, p, n in s.roots(410, margin=lambda u, e: 0 if abs(u) > 1.82 and e < 8 else None):
        outward = s.V(math.sin(u), -math.cos(u), 0)
        q = s.V(p.x, p.y, s.drop(s.rng.uniform(-.070, -.004)))
        s.free(p, [p + n * .018 * s.K, q - outward * .006 * s.K + s.V(0, 0, .02),
                   q + outward * .010 * s.K], .0031 * s.K, 9, wave=.009 * s.K)


def fringe(s):
    """Bandit. An off-centre part and two uneven curtains clear of the eyes."""
    def flow(p, n):
        high = s.Z_(.04, .09, p)
        side = 1 if p.x > .013 * s.K else -1
        back = s.Y(-.03, .04, p)
        return s.tangent(s.V(side * high * (.62 + .25 * back),
                             -.88 + 1.43 * back, -1.15 + .7 * high), n)

    for u, e, p, n in s.roots(2400, margin=lambda u, e: 1):
        d = flow(p, n)
        fringe_weight = (1 - s.Y(-.07, -.005, p)) * s.Z_(.01, .07, p)
        length = s.rng.uniform(.040, .077) + .032 * fringe_weight
        s.L.add(p, d + n.cross(d) * s.rng.normal(0, .13), length * s.K,
                s.rng.uniform(.0024, .0041) * s.K, s.rng.uniform(.005, .016) * s.K,
                8, 4, flow, .10, .42, s.rng.normal(0, .045), free=.21)
        points = s.L.lines[-1][0]
        if points[-1, 1] < s.f.yc - .055 * s.K:
            floor = s.f.ez + (.021 - .014 * math.cos(77 * points[-1, 0] / s.K)
                              + s.rng.uniform(-.009, .006)) * s.K
            if points[-1, 2] < floor:
                points[:, 2] += np.linspace(0, 1, len(points)) ** 1.6 * (floor - points[-1, 2])

    # The part should end at a whorl. Cross the two halves behind the fringe
    # so the scalp line does not run all the way down the back.
    for angle in np.linspace(.05, 1.17, 180):
        x = s.rng.uniform(-.002, .028) * s.K
        axis = s.V(0, math.sin(angle), math.cos(angle))
        p, n = s.f.tree.ray_cast(s.f.centre + axis * .30 + s.V(x, 0, 0), -axis, .30)[:2]
        if p:
            d = s.tangent(s.V(-.6 + s.rng.normal(0, .23), .84, -.83), n)
            s.L.add(p, d, s.rng.uniform(.032, .062) * s.K, .0034 * s.K,
                    s.rng.uniform(.007, .016) * s.K, 7, 4, flow, .07, .42)


def temple_plaits(s):
    """Egil. A loose mane with two narrow plaits carried in front of the ears."""
    s.long()
    for sign in (-1, 1):
        p, n = s.f.on_skull(math.radians(sign * 69), 21)
        way = []
        for dz, x, y in ((.028, .088, .041), (-.01, .087, .039), (-.08, .083, .043),
                         (-.135, .083, .050), (-.18, .087, .059), (-.22, .086, .070)):
            q = s.V(sign * x * s.K, s.f.yc - y * s.K, s.f.ez + dz * s.K)
            hit = s.f.tree_front(q.x, q.z)
            if hit:
                q.y = min(q.y, hit.y - .012 * s.K)
            way.append(q)
        s.braid(p, n, way, .019 * s.K, .033 * s.K, 7, .69, .029 * s.K, bands=3)


def gathered(s, elevation, azimuth=180):
    p, n = s.f.on_skull(math.radians(azimuth), elevation)
    flow = s.pulled(p + n * .005 * s.K,
                    ((1300, .0035, .0032, .042), (1330, .008, .0027, .055)),
                    curl=.09, up=elevation / 180)
    s.rim(flow, 110, 150, lift=(.003, .006))
    return p, n


def bun(s):
    """Elana. A coiled bun with a twist covering the join."""
    p, n = gathered(s, 36)
    axis = s.nrm(n + s.V(0, .14, .26))
    center = p + axis * .032 * s.K
    s.knot(center, axis, .048 * s.K, turns=3.5, hairs=360)
    a = axis.orthogonal().normalized()
    b = axis.cross(a)
    for _ in range(90):
        phase = s.rng.uniform(0, math.tau)
        points, normals = [], []
        for t in np.linspace(0, 1, 13):
            angle = phase + 3.5 * t
            out = a * math.cos(angle) + b * math.sin(angle)
            points.append(p + (axis * (.003 + t * .026) + out * (.033 + .011 * t)) * s.K)
            normals.append(tuple(out))
        s.L.strand(points, np.array(normals), .0021 * s.K, flat=.44, tipw=.25)
    for sign in (-1, 1):
        locks(s, sign, 58, s.f.ez - .037 * s.K, count=10)


def crown(s):
    """A plait pinned around the head. Weave in the surface frame so the
    braid lies flat at the temples as well as over the top of the head."""
    p, n = gathered(s, -18)
    s.knot(p + n * .018 * s.K, n, .031 * s.K, hairs=170)
    # Tilt the loop back, from a little behind the hairline to the nape.
    positions, normals = [], []
    for angle in np.linspace(-math.pi, math.pi, 137):
        x, y = math.sin(angle), math.cos(angle)
        d = s.nrm(s.V(x, -.57 * y + .12, .80 * y + .48))
        p, n = s.smoothed.ray_cast(s.f.centre + d * .3, -d, .3)[:2]
        positions.append(tuple(p))
        normals.append(tuple(n))
    path = np.array(positions)
    up = np.array(normals)
    side = np.cross(up, np.gradient(path, axis=0))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    t = np.linspace(0, math.tau, len(path))
    # Exactly twelve repeats close the seam under the knot.
    for q in range(3):
        phase = t * 12 + q * math.tau / 3
        for i in range(10):
            spin = t * 4 + math.tau * i / 10
            width = .011 * np.sin(phase) + .006 * np.cos(spin)
            depth = .011 + .005 * np.sin(phase * 2) + .005 * np.sin(spin)
            pts = path + s.K * (side * width[:, None] + up * depth[:, None])
            exterior = up * np.sin(spin)[:, None] + side * np.cos(spin)[:, None]
            # Split the closed strand into overlapping locks, so the tips
            # never thin the whole braid on one side of the head.
            for start in range((5 * i + q) % 34, 136, 34):
                indices = np.arange(start, start + 44) % 136
                s.L.strand(pts[indices], exterior[indices], .00285 * s.K, flat=.66, tipw=.5)


def waves(s, bob=False):
    """Group neighbours into waves below the part, with finer flyaways."""
    part = -.020 * s.K if bob else 0
    s.falling(1250, -.004 if bob else .176, part, .004, .98 if bob else 1.04,
              False, .034 if bob else .062)
    for i, (points, normals, widths, flat, rnd) in enumerate(s.L.lines):
        # Keep the roots fixed. Use the same phase across nearby locks.
        rings = 20 if bob else 26
        t = np.linspace(0, 1, rings)
        old = np.linspace(0, 1, len(points))
        points, _ = s.bez([s.T(q) for q in points], rings)
        normals = np.stack([np.interp(t, old, a) for a in normals.T], axis=1)
        widths = np.interp(t, old, widths) * 1.18
        gap = points[:, 0] - part
        points[:, 0] -= .76 * gap * np.exp(-(gap / (.014 * s.K)) ** 2)
        u = math.atan2(points[-1, 0], s.f.yc - points[-1, 1])
        radial = np.array([math.sin(u), -math.cos(u), 0])
        across = np.array([math.cos(u), math.sin(u), 0])
        height = (s.f.ez + .076 * s.K - points[:, 2]) / s.K
        phase = height * (68 if bob else 51) + 1.08 * math.sin(7 * u) + .8 * rnd
        strength = s.smooth(-.015, .099, height) * np.minimum(1, t * 3)
        curl = np.sin(phase) * (.010 if bob else .013)
        lift = (.008 if bob else .009) * (1.1 + np.cos(phase))
        if bob:
            lift -= .011 * s.smooth(.74, 1, t)
        points += s.K * strength[:, None] * (across * curl[:, None] + radial * lift[:, None])
        s.L.lines[i] = points, normals, widths, flat, rnd
    # Short crossing strands fill the gaps at the parting without adding
    # more full-length locks to the shoulder drape.
    for u, e, p, n in s.roots(440, low=24, margin=lambda u, e: 1):
        if abs(p.x - part) > .042 * s.K:
            continue
        sign = 1 if p.x > part else -1
        p.x = part + (p.x - part) * .12
        d = s.tangent(s.V(sign, .24, -.35), n)
        s.L.add(p, d, s.rng.uniform(.041, .070) * s.K, .0036 * s.K,
                s.rng.uniform(.005, .012) * s.K, 6, 4, flat=.44)
    return dict(rooty=1.0)


def side_braid(s):
    """Sela. Gather behind one ear, cross that shoulder and fall down the chest."""
    p, n = gathered(s, -19, 122)
    k = s.K
    way = []
    for x, y in ((.087, .035), (.096, .008), (.097, -.026), (.093, -.057)):
        q = s.V(x * k, s.f.yc + y * k, s.f.mz)
        hit = s.f.bvh.ray_cast(q, s.V(0, 0, -1), 1)[0]
        q.z = (hit.z if hit else s.drop(.02)) + .019 * k
        way.append(q)
    start = way[-1]
    for x, drop in ((.090, .042), (.083, .098), (.074, .146), (.067, .178)):
        z = start.z - drop * k
        hit = s.f.tree_front(x * k, z)
        y = min(hit.y - .021 * k, start.y - .012 * k) if hit else start.y
        way.append(s.V(x * k, y, z))
    s.braid(p, n, way, .057 * k, .069 * k, 13, .57, .046 * k, bands=4)
    for sign in (-1, 1):
        locks(s, sign, 56, s.f.mz + .013 * k, count=20)


HAIR = {
    "windblown": ("Windblown", windblown),
    "receding": ("Receding", receding),
    "tight_curls": ("Tight curls", curls),
    "split_fringe": ("Parted fringe", fringe),
    "temple_plaits": ("Temple braids", temple_plaits),
    "coiled_bun": ("Coiled bun", bun),
    "wavy_bob": ("Wavy bob", partial(waves, bob=True)),
    "side_braid": ("Side braid", side_braid),
    "braided_crown": ("Braided crown", crown),
    "long_waves": ("Long waves", waves),
}


def horseshoe(s):
    """Kalfvald. Part the lip hair and let the ends hang beside the chin."""
    s.begin()
    f, k = s.f, s.K
    f.beard_mask = s.mus_only
    s.moustache_locks(440, .011, .018, .0011)
    for sign in (-1, 1):
        for _ in range(310):
            x = sign * f.mhw * s.rng.uniform(.31, 1.03)
            z = f.mz + s.rng.uniform(.005, .014) * k
            p = f.tree_front(x, z)
            if p is None:
                continue
            reach = sign * (f.mhw + k * s.rng.uniform(-.003, .010))
            target = f.chin[2] + s.rng.uniform(.000, .041) * k
            y = f.corner - s.rng.uniform(.005, .014) * k
            s.free(p, [s.V(reach * .86, min(p.y - .008 * k, y), z),
                       s.V(reach, y, f.mz - .012 * k),
                       s.V(reach * 1.10, y + .020 * k, target)],
                   .0013 * k, 9, room=.004 * k, wave=.003 * k, flat=.6)
    return dict(rooty=.78, beard=True)


def van_dyke(s):
    """Maracan. Neat moustache, clean cheeks and a separate pointed tuft."""
    s.begin()
    f, k = s.f, s.K

    def chin(x, y, z):
        width = .012 * k + .27 * (f.mz - z)
        return np.minimum(np.minimum(width - np.abs(x), f.mz - .012 * k - z),
                          f.full_mask(x, y, z))

    f.beard_mask = chin
    s.keep(f.beard(1500, length=1.35, long=.034 * k, point=1, width=.0011 * k))
    f.beard_mask = lambda x, y, z: np.maximum(chin(x, y, z), s.mus_only(x, y, z))
    s.moustache_locks(520, .006, .023, .0009)
    return dict(rooty=.86, beard=True)


def whiskers(s):
    """Broad side whiskers ending level with a clean chin and upper lip."""
    s.begin()
    f, k = s.f, s.K
    f.beard_mask = lambda x, y, z: np.minimum(
        f.full_mask(x, y, z), np.abs(x) - f.mhw - .012 * k - .22 * (z - f.mz))
    s.keep(f.beard(2550, length=2.35, width=.00135 * k))
    return dict(rooty=.93, beard=True)


def single_plait(s):
    """The central plait of the dwarf paladin, tucked into the chin."""
    s.begin()
    f, k = s.f, s.K
    s.keep(f.full_beard(3500, bottom=s.drop(.042), wide=.080 * k, deep=.027 * k,
                        locks=75, width=.00123 * k, chest=.012, mustache=0))
    s.moustache_locks(850, .025, .025)
    root = s.V(0, f.chin[1] - .015 * k, s.drop(.002))
    way = []
    for drop in (.045, .081, .126, .172):
        hit = f.tree_front(0, s.drop(drop))
        y = min(hit.y - .027 * k, f.chin[1] - .014 * k) if hit else root.y
        way.append(s.V(0, y, s.drop(drop)))
    s.braid(root, s.nrm(s.V(0, -.62, -1)), way, .059 * k, .062 * k,
            14, .59, .035 * k, rings=())
    return dict(rooty=.9, beard=True)


def split(s):
    """A loose fork, parted below the jaw, with the two tips left untied."""
    s.begin()
    k = s.K
    locks = s.f.full_beard(4100, bottom=s.drop(.128), wide=.084 * k, deep=.028 * k,
                           locks=92, width=.00125 * k, chest=.014, mustache=0)
    for points, _, _, _, _ in locks.lines:
        sign = 1 if points[-1, 0] > 0 else -1
        fork = s.smooth(s.drop(.012), s.drop(.109), points[:, 2])
        points[:, 0] += fork * (sign * .043 * k - .63 * points[:, 0])
    s.keep(locks)
    s.moustache_locks(740, .026, .024)
    return dict(rooty=.9, beard=True)


BEARDS = {
    "horseshoe": ("Horseshoe", horseshoe),
    "van_dyke": ("Van Dyke", van_dyke),
    "whiskers": ("Side whiskers", whiskers),
    "single_plait": ("Single plait", single_plait),
    "split": ("Forked beard", split),
}
