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


def tuft(s, p, n, way, length, height, width, rings=5, tip=.12):
    """A short lock that leaves the skin, for hair that stands instead of lying."""
    way = s.nrm(way)
    t = np.linspace(0, 1, rings)
    points = [p + way * length * a + n * height * math.sin(a * 1.75) for a in t]
    s.L.strand(points, np.array([tuple(n)] * rings), width, flat=.42, tipw=tip)


def over_head(s, start, middle, end, lift=0., step=.0036):
    """A path on the skin between two (azimuth, elevation) places, drawn towards a third."""
    def ray(at):
        u, e = np.radians(at)
        return np.array((math.sin(u) * math.cos(e), -math.cos(u) * math.cos(e), math.sin(e)))
    a, b, c = ray(start), ray(middle), ray(end)
    for count in (24, None):
        if count is None:
            count = max(12, int(np.linalg.norm(np.diff(path, axis=0), axis=1).sum() / (step * s.K)))
        path, up = [], []
        for t in np.linspace(0, 1, count):
            d = s.nrm(s.T(a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t))
            p, n = s.smoothed.ray_cast(s.f.centre + d * .3, -d, .3)[:2]
            path.append(tuple(p + n * lift * s.K))
            up.append(tuple(n))
        path, up = np.array(path), np.array(up)
    return path, up


def weave(s, path, up, half, pitch, hairs=6, thick=.0024, piece=26):
    """A plait that lies flat along a path, `half` as wide to each side. Its
    strands are cut into overlapping locks so that no end thins the whole plait."""
    side = np.cross(up, np.gradient(path, axis=0))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    ends = np.interp(along / along[-1], [0, .05, .92, 1], [.55, 1, 1, .7])[:, None]
    for q in range(3):
        phase = math.tau * (along / (pitch * s.K) + q / 3)
        for i in range(hairs):
            spin = phase / 3 + math.tau * i / hairs
            across = .62 * np.sin(phase) + .36 * np.cos(spin)
            out = .72 + .30 * np.sin(phase * 2) + .32 * np.sin(spin)
            points = path + half * s.K * ends * (side * across[:, None] + up * out[:, None])
            outside = up * np.sin(spin)[:, None] + side * np.cos(spin)[:, None]
            for first in range((7 * i + 11 * q) % piece - piece, len(path) - 4, piece):
                cut = slice(max(0, first), first + piece + 8)
                if len(points[cut]) > 5:
                    s.L.strand(points[cut], outside[cut], thick * s.K, flat=.64, tipw=.5)


def on_top(s, path, up, room=.001):
    """Lift a path out of the hair that has been grown so far, so that a plait lies on it."""
    k = s.K
    center = np.array(s.f.centre)
    hair = np.concatenate([line[0] for line in s.L.lines]) - center
    out = path - center
    far = np.linalg.norm(out, axis=1)
    height = []
    for d, own in zip(out / far[:, None], far):
        r = hair @ d
        near = r[(r > 0) & (np.linalg.norm(hair - r[:, None] * d, axis=1) < .013 * k)]
        height.append(min(np.quantile(near, .75), own + .045 * k) if len(near) else own)
    smooth_ = np.convolve(np.pad(height, 8, mode="edge"), np.hanning(19)[1:-1] / np.hanning(19).sum(), "valid")
    return center + out / far[:, None] * (np.maximum(smooth_, far) + room * k)[:, None], up


def shoulder(s, x, y, room):
    """The place above the shoulder at x, y that a plait can rest on."""
    q = s.V(x * s.K, s.f.yc + y * s.K, s.f.mz)
    hit = s.f.bvh.ray_cast(q, s.V(0, 0, -1), 1)[0]
    q.z = (hit.z if hit else s.drop(.02)) + room * s.K
    return q


def chest(s, x, drop, room, before):
    """The place in front of the chest at x, `drop` below the chin, no further back than `before`."""
    z = s.drop(drop)
    hit = s.f.tree_front(x * s.K, z)
    return s.V(x * s.K, min(hit.y - room * s.K, before) if hit else before, z)


def down_back(s, p, n, end, lie, spread=1.35, reach=.078):
    """Way points for hair that falls from p behind the shoulders."""
    k = s.K
    x = math.copysign(min(abs(p.x), reach * k), p.x)
    low = s.drop(end)
    # Above the shoulder a look from behind finds no back. Stay behind the neck there.
    neck = s.back_y(s.drop(0))
    behind = lambda z: max(s.back_y(z, x), neck - .006 * k) + .014 * k + lie
    return [p + n * (.007 * k + lie) + s.V(0, .006, -.030) * k,
            s.V(x * 1.04, max(p.y, neck) + .010 * k + lie, s.f.chin[2] + .012 * k),
            s.V(x * (1 + spread) / 2, behind(s.drop(end / 2)), s.drop(end / 2)),
            s.V(x * spread, behind(low), low)]


def brushed_up(s):
    """Chief Bjarni. Clipped sides, the top pushed over to one side and off the brow."""
    k = s.K

    def flow(p, n):
        # Behind the crown it falls straight, or it would part above the clipped nape.
        top = s.Z_(.035, .075, p) * (1 - .92 * s.Y(.015, .075, p))
        return s.tangent(s.V(-.85 * top, .30 + .35 * top, -.95 + .95 * top), n)

    for u, e, p, n in s.roots(3900, margin=lambda u, e: .4):
        top = s.Z_(.046, .084, p)
        d = flow(p, n)
        d = d + n.cross(d) * s.rng.normal(0, .17 + .12 * top)
        if top < .12:
            s.L.add(p, d + n * .25, s.rng.uniform(.010, .016) * k, s.rng.uniform(.0013, .0020) * k,
                    s.rng.uniform(.0025, .0045) * k, 3, 3, None, .1, .5)
        elif s.rng.random() < .96:
            s.L.add(p, d, s.rng.uniform(.030, .052) * (.55 + .45 * top) * k, s.rng.uniform(.0021, .0037) * k,
                    s.rng.uniform(.004, .013) * (.4 + .6 * top) * k, 6, 4, flow, .04, .42,
                    s.rng.normal(0, .08), free=.24)
    for u in np.radians(np.linspace(-40, 40, 190)):      # lifted off the brow
        p, n = s.f.on_skull(u + s.rng.normal(0, .01), s.line(u) + abs(s.rng.normal(0, 5)))
        d = s.tangent(s.V(-.75 + s.rng.normal(0, .25), .62, .25), n)
        tuft(s, p, n, d, s.rng.uniform(.026, .043) * k, s.rng.uniform(.006, .017) * k, s.rng.uniform(.0019, .0033) * k)


def loose_curls(s):
    """Ealdorman Paddock. Loose locks that coil as they fall from the crown."""
    k = s.K
    crown_ = s.L.near(s.f.centre + s.V(0, .030, .10) * k)[0]

    def flow(p, n):
        r = p - crown_
        return s.tangent(s.V(r.x * 7 / k, r.y * 7 / k, -.35 - .75 * (1 - s.Z_(.02, .08, p))), n)

    for u, e, p, n in s.roots(800, margin=lambda u, e: 1):
        s.L.add(p, flow(p, n), s.rng.uniform(.026, .044) * k, s.rng.uniform(.0030, .0044) * k,
                s.rng.uniform(.004, .009) * k, 5, 4, flow, .05, .42, s.rng.normal(0, .16))
    # Extra locks close the crown, where neighbours fall away from each other.
    places = list(s.roots(195, margin=lambda u, e: 1.5)) + list(s.roots(34, low=62, margin=lambda u, e: 1.5))
    for u, e, p, n in places:
        front = float(s.smooth(62, 30, abs(math.degrees(u))) * s.smooth(75, 45, e))
        length = s.rng.uniform(.044, .066) * (1 - .34 * front) * k
        size = s.rng.uniform(.78, 1.2) * k
        phase = s.rng.uniform(0, math.tau)
        turn = s.rng.choice((-1, 1)) * s.rng.uniform(1.35, 1.95) * math.tau
        q, frames = p, []
        way = s.rng.uniform(-.9, .9) if e > 62 else 0
        for t in np.linspace(0, 1, 12):
            m, mn = s.L.near(q)
            d = flow(m, mn)
            d = s.nrm(d + mn.cross(d) * way)
            frames.append((m + mn * (.003 + .014 * math.sin(min(1, t * 1.7) * 1.57)) * k, mn, mn.cross(d)))
            q = m + d * length / 11
        for _ in range(4):
            own = phase + s.rng.normal(0, .42)
            wide = s.rng.uniform(.80, 1.1)
            points, normals = [], []
            for t, (c, up, side) in zip(np.linspace(0, 1, 12), frames):
                a = own + turn * t
                ring = side * math.cos(a) + up * math.sin(a)
                points.append(c + ring * (.0088 * min(1, t * 2.6) * (1 - .25 * t)) * size * wide)
                normals.append(tuple(s.nrm(ring + up * .35)))
            s.L.strand(points, np.array(normals), s.rng.uniform(.0032, .0048) * k, flat=.5, tipw=.22)


def thinning(s):
    """Shaman Gmung. A bare brow, thin hair combed back and long behind."""
    k = s.K
    s.LINE = s.steps((0, 60), (15, 58), (30, 51), (44, 38), (56, 25), (67, 9), (80, -13),
                     (92, 2), (104, 4), (116, -22), (135, -41), (180, -45))

    def flow(p, n):
        low = 1 - s.Z_(-.05, .03, p)
        return s.tangent(s.V(-p.x * 1.4 / k, .95 - .45 * low, .05 - 1.1 * low), n)

    for u, e, p, n in s.roots(1250, margin=lambda u, e: .3 + abs(s.rng.normal(0, 2.4))):
        d = flow(p, n)
        s.L.add(p, d + n.cross(d) * s.rng.normal(0, .12), s.rng.uniform(.050, .092) * k,
                s.rng.uniform(.0019, .0032) * k, s.rng.uniform(.003, .010) * k,
                7, 4, flow, .03, .40, s.rng.normal(0, .04))
    s.rim(flow, 108, 120, length=(.045, .080), w=(.0016, .0027), lift=(.002, .005))
    for u, e, p, n in s.roots(560, margin=lambda u, e: 0 if abs(u) > 1.45 and e < s.rng.uniform(4, 40) else None):
        lie = s.rng.uniform(.001, .015) * k
        s.free(p, down_back(s, p, n, s.rng.uniform(.060, .150), lie, 1.3, .064),
               s.rng.uniform(.0018, .0033) * k, 10, .008, .0065 * k)
    for sign in (-1, 1):      # a few strands that slipped past the ear
        for _ in range(26):
            p, n = s.f.on_skull(math.radians(sign * s.rng.uniform(98, 118)), s.rng.uniform(6, 20))
            x = sign * (s.W_ + s.rng.uniform(.002, .012) * k)
            s.free(p, [p + n * .010 * k + s.V(sign * .004, .002, -.045) * k,
                       s.V(x, s.f.yc + s.rng.uniform(.004, .026) * k, s.f.chin[2] + .015 * k),
                       s.V(x * 1.06, s.f.yc + s.rng.uniform(-.026, .020) * k, s.drop(s.rng.uniform(.03, .09)))],
                   s.rng.uniform(.0014, .0025) * k, 9, .008, .006 * k)
    p, n = s.f.on_skull(math.radians(103), 1)
    way = [s.V(.094 * k, s.f.yc + .016 * k, s.f.mz - .012 * k), shoulder(s, .094, .000, .013),
           shoulder(s, .092, -.032, .013)]
    way += [chest(s, x, d, .014, way[-1].y - .010 * k) for x, d in ((.089, .115), (.086, .160))]
    s.braid(p, n, way, .025 * k, .034 * k, 7, .66, .026 * k, rings=(26,))


def half_tail(s):
    """The elf mage. The upper half tied high, the rest straight down the back."""
    k = s.K
    split = s.steps((0, 0), (54, 0), (64, 17), (90, 19), (125, 15), (180, 12))
    above = lambda u: float(split(np.array(u)))
    tie, tn = s.f.on_skull(math.pi, 46)
    flow = s.pulled(tie + tn * .006 * k, ((950, .0035, .0032, .042), (1000, .0080, .0027, .055)),
                    shave=above, up=.22)
    s.rim(flow, 62, 110, lift=(.003, .006))
    knot_ = tie + tn * .010 * k
    s.band(knot_, tn, .0125 * k, .0021 * k, 5)
    s.tail_from(knot_, tn, 230, .035, .015, .007)
    # The lower half starts well above the split, so that no scalp shows between the two.
    beside = lambda u, e: 1 if e < above(u) + s.rng.uniform(2, 17 + 15 * float(s.smooth(2.3, 2.8, abs(u)))) * min(1, abs(u) - .9) and abs(u) > 1.02 else None
    for u, e, p, n in s.roots(900, margin=beside):
        lie = s.rng.uniform(.001, .014) * k
        s.free(p, down_back(s, p, n, s.rng.uniform(.075, .125), lie, 1.15, .062),
               s.rng.uniform(.0021, .0037) * k, 10, .008, .0045 * k)
    for sign in (-1, 1):
        locks(s, sign, 60, s.f.chin[2] - .012 * k, count=13)


def crest(s):
    """A stiff strip from brow to nape between shaved sides."""
    k = s.K
    tall = lambda a: np.interp(a, [30, 48, 90, 135, 175, 206], [.027, .043, .050, .043, .029, .013])
    n_ = 0
    while n_ < 1500:
        a = s.rng.uniform(31, 207)
        x = s.rng.triangular(-.0235, 0, .0235) if s.rng.random() < .55 else s.rng.uniform(-.0235, .0235)
        d = s.V(0, -math.cos(math.radians(a)), math.sin(math.radians(a)))
        p, n = s.smoothed.ray_cast(s.f.centre + d * .3 + s.V(x * k, 0, 0), -d, .3)[:2]
        if p is None or a < 60 and p.z < s.f.centre.z + s.line(math.atan2(x, .08)) * .0016 * k:
            continue
        n_ += 1
        back = s.V(0, math.sin(math.radians(a)), math.cos(math.radians(a)))
        height = tall(a) * s.rng.uniform(.62, 1.06) * (1 - .30 * abs(x) / .0235) * k
        lean = s.rng.normal(.30, .16)
        points = [p + d * height * t + back * lean * height * t ** 1.6
                  + s.V((-.50 * x * t + s.rng.normal(0, .0011) * t) * k, 0, 0) for t in np.linspace(0, 1, 5)]
        s.L.strand(points, np.array([(math.copysign(1, x), 0, 0)] * 5), s.rng.uniform(.0021, .0036) * k,
                   flat=.45, tipw=.10)
    for u, e, p, n in s.roots(1500, margin=lambda u, e: .4):
        if abs(p.x) > .021 * k:
            d = s.tangent(s.V(0, .7, -.6), n)
            s.L.add(p, d + n * .3 + n.cross(d) * s.rng.normal(0, .22), s.rng.uniform(.0025, .0045) * k,
                    .00040 * k, .0010, 2, 3, None, .1, .5)
    strip = lambda u, e: abs(math.sin(u) * math.cos(math.radians(e))) * .098
    return dict(dots=True, low=lambda u, e: .64 + .36 * float(s.smooth(.027, .021, strip(u, e))))


def parted_to(s, tie, layers, puff=0.):
    """Comb both halves from a middle part over the temples to tie(side)."""
    k = s.K

    def flow(p, n):
        side = 1 if p.x > 0 else -1
        w = tie(side) - p
        back = s.Y(-.062, .040, p)
        away = float(s.smooth(.015 * k, .10 * k, w.length))
        return s.tangent(s.V(side * (1 - .85 * back), .30 + .45 * back, -.72 * (1 - back)) * away
                         + s.nrm(w) * (.28 + 1.25 * back), n)

    def lay(p, n, lift, width, length):
        far = (tie(1 if p.x > 0 else -1) - p).length
        d = flow(p, n)
        soft = 1 + puff * s.Z_(-.01, .05, p) * float(s.smooth(.02 * k, .07 * k, abs(p.x)))
        s.L.add(p, d + n.cross(d) * s.rng.normal(0, .07), min(s.rng.uniform(length, length + .035) * k, far),
                width * s.rng.uniform(.7, 1.2) * k,
                lift * s.rng.uniform(.6, 1.2) * soft * (.3 + .7 * float(s.smooth(0, .05 * k, far))) * k,
                7, 4, flow, 0, .32, s.rng.normal(0, .02))

    for count, lift, width, length in layers:
        for u, e, p, n in s.roots(count, low=-42, margin=lambda u, e: 1.2):
            if abs(p.x) > .0009 * k:
                lay(p, n, lift, width, length)
    for sign in (-1, 1):      # an even row beside the part
        for a in np.radians(np.linspace(31, 118, 120)):
            d = s.V(0, -math.cos(a), math.sin(a))
            p, n = s.smoothed.ray_cast(s.f.centre + d * .3 + s.V(sign * s.rng.uniform(.0008, .004) * k, 0, 0), -d, .3)[:2]
            if p:
                lay(p, n, .006, .0024, .045)
    s.rim(flow, 112, 140, lift=(.003, .007))


def nape_bun(s):
    """Bettan and the human cleric. Softly parted, with a low knot at the nape."""
    k = s.K
    p, n = s.f.on_skull(math.pi, -13)
    parted_to(s, lambda side: p + n * .006 * k,
              ((1450, .0045, .0032, .042), (1500, .0095, .0027, .054)), puff=.55)
    axis = s.nrm(n + s.V(0, .10, .02))
    s.knot(p + axis * .025 * k, axis, .037 * k, turns=3.1, hairs=300)
    for sign in (-1, 1):
        locks(s, sign, 55, s.f.mz + .004 * k, count=9)
        for _ in range(7):
            q, m = s.f.on_skull(math.radians(sign * s.rng.uniform(128, 160)), s.rng.uniform(-38, -30))
            end = s.V(q.x * 1.05, q.y + .010 * k, q.z - s.rng.uniform(.025, .045) * k)
            s.free(q, [q + m * .007 * k, end], .0011 * k, 7, wave=.004 * k)
    return dict(part=True)


def half_crown(s):
    """Lady Aerindel. A plait from each temple meets behind the head, the rest hangs loose."""
    k = s.K
    s.falling(850, .135, 0., .0095, 1.0, False, .07)
    s.f.tree = s.L.tree = s.smoothed
    for _, _, widths, _, _ in s.L.lines:
        widths *= 1.22
    plaits = []
    for sign in (-1, 1):
        path, up = over_head(s, (sign * 47, 24), (sign * 108, 21), (180 - sign * 3, 7), lift=.004, step=.0048)
        plaits.append(on_top(s, path, up, room=-.006))
    for path, up in plaits:
        first = len(s.L.lines)
        weave(s, path, up, .0165, .042, hairs=4, thick=.0044, piece=30)
        # The packer leaves out what is seen least. Loose hair would win over a plait.
        s.plaits.append((first, len(s.L.lines)))
    p, n = s.f.on_skull(math.pi, 6)
    s.knot(p + n * .024 * k, n, .018 * k, hairs=70)
    way = [s.V(0, max(s.back_y(s.drop(d)), s.back_y(s.drop(0)) - .010 * k) + .050 * k, s.drop(d))
           for d in (-.030, .015, .062, .105)]
    s.braid(p + n * .022 * k, n, way, .040 * k, .046 * k, 9, .62, .035 * k, bands=4)
    return dict(part=True)


def braided_rows(s):
    """The Sapphire Enchantress. Rows plaited close to the head that swing free behind it.
    Seven rows with few, broad strands: more would be thinned out to stay within the mesh budget."""
    k = s.K
    rows = ((0, 180, 90, 0), (25, 157, 80, .031), (48, 133, 60, .060), (69, 110, 44, .082))
    for i, (at, to, over, x) in enumerate(rows):
        for sign in ((1,) if at == 0 else (-1, 1)):
            start = float(s.LINE(np.array(math.radians(at)))) + 1.2
            middle = (0, 89.9) if at == 0 else (sign * (at + to) / 2, over)
            path, up = over_head(s, (sign * at, start), middle, (sign * to, -5), step=.0043)
            weave(s, path, up, .0150, .034, hairs=4, thick=.0040, piece=30)
            p, n = s.T(path[-1]), s.T(up[-1])
            if i == 3:      # the outer two come forward over the shoulders
                way = [s.V(sign * .095 * k, s.f.yc + .018 * k, s.f.mz - .010 * k),
                       shoulder(s, sign * .093, .004, .014), shoulder(s, sign * .091, -.030, .014)]
                way += [chest(s, sign * a, d, .015, way[-1].y - .010 * k) for a, d in ((.087, .11), (.083, .155))]
            else:
                end = (.150, .135, .145)[i]
                way = [s.V(sign * x * (1 + d) * k, s.back_y(s.drop(d), sign * x * k) + .019 * k, s.drop(d))
                       for d in (-.012, end * .35, end * .7, end)]
                way[0].y = max(way[0].y, p.y + .004 * k)
            s.braid(p, n, way, .031 * k, .037 * k, 4, .74, .020 * k, rings=(22 + 5 * i,))


def ragged_bob(s):
    """Wren. Hacked off between jaw and shoulder, with a broken fringe."""
    k = s.K
    s.falling(900, .024, .020 * k, .0050, .99, True, .085)
    for points, _, _, _, _ in s.L.lines:      # wet hair hangs in pieces
        u = math.atan2(points[-1, 0], s.f.yc - points[-1, 1])
        turn = (round(u / .17) * .17 + .05 * math.sin(9 * u) - u) * .72
        a = turn * np.linspace(0, 1, len(points)) ** 1.6
        x, y = points[:, 0].copy(), points[:, 1] - s.f.yc
        points[:, 0], points[:, 1] = x * np.cos(a) - y * np.sin(a), s.f.yc + x * np.sin(a) + y * np.cos(a)
    s.f.tree = s.L.tree = s.smoothed

    def flow(p, n):
        return s.tangent(s.V((-.50 if p.x < .020 * k else .55) - 2 * p.x / k * .3, -1.0, -.75), n)

    for u, e, p, n in s.roots(620, low=34, margin=lambda u, e: 1 if abs(u) < .98 and e < 80 else None):
        d = flow(p, n)
        s.L.add(p, d + n.cross(d) * s.rng.normal(0, .17), s.rng.uniform(.052, .108) * k,
                s.rng.uniform(.0021, .0038) * k, s.rng.uniform(.006, .016) * k, 9, 4, flow, .10, .42,
                s.rng.normal(0, .05), free=.20)
        points = s.L.lines[-1][0]
        if points[-1, 1] < s.f.yc - .045 * k:
            x = points[-1, 0] / k
            floor = s.f.ez + (.020 - .013 * math.sin(83 * x + .6) - .010 * math.sin(37 * x)
                              + s.rng.uniform(-.011, .008)) * k
            if points[-1, 2] < floor:
                points[:, 2] += np.linspace(0, 1, len(points)) ** 1.6 * (floor - points[-1, 2])
    for sign in (-1, 1):
        locks(s, sign, 54, s.f.mz - .008 * k, spread=.009, count=20)


def ear_coils(s):
    """Two plaits wound into coils over the ears, as in many a medieval portrait."""
    k = s.K
    ties = {}
    for sign in (-1, 1):
        # The nearest skin, not on_skull(): its ray can slip through a gap beside the ear.
        p, n = s.L.near(s.f.centre + s.V(sign * .097, .014, -.016) * k)
        ties[sign] = p + n * .008 * k
    parted_to(s, ties.get, ((1400, .0035, .0032, .040), (1500, .0070, .0027, .050)), puff=.25)
    for u, e, p, n in s.roots(260, low=-40, margin=lambda u, e: 1 if abs(u) > 2.5 or e > 60 else None):
        if abs(p.x) < .016 * k and p.y > s.f.yc and e > -26:      # cross the part behind the crown
            d = s.tangent(s.V(-math.copysign(.75, p.x), .1, -.8), n)
            s.L.add(p, d, s.rng.uniform(.026, .042) * k, .0034 * k, s.rng.uniform(.004, .008) * k, 5, 4, None, .05, .4)
    for sign in (-1, 1):
        axis = s.nrm(s.V(sign, .12, .04))
        a = axis.orthogonal().normalized()
        b = axis.cross(a)
        c = s.V(sign * (s.W_ - .001 * k), ties[sign].y, ties[sign].z)
        s.knot(c, axis, .026 * k, hairs=80)
        path, up = [], []
        for t in np.linspace(0, 1, 84):
            angle = 1.2 - sign * t * 1.9 * math.tau
            r = (.0375 - .0300 * t) * k
            out = a * math.cos(angle) + b * math.sin(angle)
            path.append(tuple(c + out * r + axis * (.003 + .014 * t) * k))
            up.append(tuple(s.nrm(axis + out * .55 * (1 - t))))
        weave(s, np.array(path), np.array(up), .0142, .036, hairs=7, thick=.0031, piece=30)
    return dict(part=True)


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
    "brushed_up": ("Short, brushed up", brushed_up),
    "loose_curls": ("Loose curls", loose_curls),
    "thinning": ("Thinning, long", thinning),
    "half_tail": ("Half tied up", half_tail),
    "crest": ("Crest, shaved sides", crest),
    "nape_bun": ("Low bun", nape_bun),
    "half_crown": ("Half-crown braids", half_crown),
    "braided_rows": ("Braided rows", braided_rows),
    "ragged_bob": ("Ragged bob", ragged_bob),
    "ear_coils": ("Coiled braids", ear_coils),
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


def three_braids(s):
    """The dwarf paladin. A thick middle plait between two thin ones, each with a ring."""
    s.begin()
    f, k = s.f, s.K
    s.keep(f.full_beard(3700, bottom=s.drop(.048), wide=.084 * k, deep=.028 * k,
                        locks=74, width=.0012 * k, chest=.012, mustache=0))
    s.moustache_locks(950, .034, .027)
    for x, high, drops, width, pitch, hairs in ((0, .020, (.055, .095, .140, .180), .050, .052, 11),
                                                (-.046, .006, (.045, .080, .115, .142), .026, .031, 7),
                                                (.046, .006, (.045, .080, .115, .142), .026, .031, 7)):
        root = s.V(x * k, f.chin[1] - (.015 if x == 0 else .002) * k, s.drop(high))
        way = [chest(s, x * (1.05 + d), d, .024 if x == 0 else .020, root.y) for d in drops]
        s.braid(root, s.nrm(s.V(0, -.55, -1)), way, width * k, pitch * k, hairs, .62, .026 * k,
                rings=(20,) if x else ())
    return dict(rooty=.9, beard=True)


def wild(s):
    """King Neptar. Long, uncombed locks of uneven length."""
    s.begin()
    f, k = s.f, s.K
    beard = f.full_beard(3900, bottom=s.drop(.165), wide=.094 * k, deep=.032 * k,
                         locks=38, width=.00138 * k, chest=.016, mustache=0)
    for points, _, _, _, rnd in beard.lines:
        t = np.linspace(0, 1, len(points))
        # Whiskers beside the ear stay short and smooth.
        t *= float(s.smooth(s.drop(.000), s.drop(.045), points[-1, 2]))
        group = round(points[-1, 0] / (.011 * k))      # neighbours wave together
        phase = 2.4 * group + 58 * (f.mz - points[:, 2]) / k
        swing = (.0125 + .004 * rnd) * k * t ** 1.15
        points[:, 0] += swing * np.sin(phase) + .30 * t ** 2 * points[:, 0]
        points[:, 1] -= .55 * swing * (1 + np.cos(phase))
        points[:, 2] += (.030 * (group % 3) + .012 * rnd) * k * t ** 2
    s.keep(beard)
    s.moustache_locks(820, .040, .026, .0012)
    return dict(rooty=.9, beard=True)


def curly(s):
    """The sorcerer. Close coils along the jaw, neat at the cheek."""
    s.begin()
    f, k = s.f, s.K
    s.keep(f.beard(1500, length=.8, width=.0011 * k))
    n_ = 0
    while n_ < 1250:
        p, n = f.on_skull(s.rng.uniform(-1.9, 1.9), s.rng.uniform(-80, 8))
        if p is None or float(f.beard_mask(p.x, p.y, p.z)) < s.rng.uniform(.0008, .004) * k:
            continue
        n_ += 1
        lip = p.z > f.mz - .004 * k and abs(p.x) < f.mhw + .008 * k
        size = s.rng.uniform(.75, 1.2) * (.62 if lip else 1) * k
        a = n.orthogonal().normalized()
        b = n.cross(a)
        phase = s.rng.uniform(0, math.tau)
        points, normals = [], []
        for t in np.linspace(0, 1, 7):
            angle = phase + 4.3 * t
            out = a * math.cos(angle) + b * math.sin(angle)
            points.append(p + (n * .0112 * math.sin(t * 2.5) + out * .0062 * min(1, t * 2.5)) * size
                          + s.V(0, 0, -.0045 * t) * size)
            normals.append(tuple(s.nrm(n + out * .6)))
        s.L.strand(points, np.array(normals), .0023 * size, flat=.6, tipw=.25)
    return dict(rooty=.92, beard=True)


def handlebar(s):
    """Duke Caedwine. A trimmed beard under a moustache with waxed, turned-up ends."""
    s.begin()
    f, k = s.f, s.K
    s.keep(f.full_beard(4200, bottom=s.drop(.036), wide=.080 * k, deep=.024 * k,
                        locks=76, width=.00115 * k, chest=.012, mustache=0))
    n_ = 0
    while n_ < 620:
        x = s.rng.uniform(-1, 1) * (f.mhw + .003 * k)
        z = s.rng.uniform(f.mz + .003 * k, f.nt[2] - .009 * k - .25 * abs(x))
        p = f.tree_front(x, z)
        if p is None:
            continue
        n_ += 1
        sign = 1 if x > 0 else -1
        off = s.rng.uniform(-1, 1, 3) * .0052 * k
        lie = s.rng.uniform(.004, .012) * k
        way = [p]
        for i, (dx, dz) in enumerate(((-.004, .0025), (.011, -.0035), (.024, .0025), (.030, .0145), (.0235, .0235))):
            gx = f.mhw + dx * k
            if gx < abs(x) + .003 * k:
                continue
            at = f.tree_front(sign * gx, f.mz + dz * k)
            y = min(at.y if at else f.corner, f.corner - .002 * k) - lie
            way.append(s.V(sign * gx, y, f.mz + dz * k) + s.T(off * (1 - .19 * i)))
        points = s.bez(way, 11)[0]
        s.L.strand([s.T(q) for q in points], np.array([(0, -1, .3)] * 11),
                   s.rng.uniform(.0011, .0019) * k, 3, .6, .16)
    return dict(rooty=.9, beard=True)


def chin_curtain(s):
    """A fringe along the jaw from ear to ear. Lip and cheeks stay bare."""
    s.begin()
    f, k = s.f, s.K
    f.beard_mask = lambda x, y, z: np.minimum(
        f.full_mask(x, y, z), f.mz - .027 * k + 1.1 * np.maximum(0, np.abs(x) - .021 * k) - z)
    s.keep(f.beard(3900, length=1.9, width=.00125 * k, long=.027 * k, point=.15, wide=1.25))
    return dict(rooty=.9, beard=True)


BEARDS = {
    "horseshoe": ("Horseshoe", horseshoe),
    "van_dyke": ("Van Dyke", van_dyke),
    "whiskers": ("Side whiskers", whiskers),
    "single_plait": ("Single plait", single_plait),
    "split": ("Forked beard", split),
    "three_braids": ("Three braids", three_braids),
    "wild": ("Wild beard", wild),
    "curly": ("Curly beard", curly),
    "handlebar": ("Handlebar beard", handlebar),
    "chin_curtain": ("Chin curtain", chin_curtain),
}
