"""Recomb the bear and two dog coats on the resculpted, skinned surfaces."""

import numpy as np
from numpy import sin, cos
from scipy.spatial import cKDTree
from detail import Detail
from barding import tube, strip
from anatomy import BEAR, BRINDLE
from finish import mix, color, relief
from sculpt import bell, ramp, unit


def pelt(kind, idx, a, p):
    x, y, z = p.T
    c = a["COLOR_0"]
    nx, ny, nz = a["NORMAL"].T
    g = relief(p * 0.01)
    if kind == BEAR:
        if idx in (4, 5, 6):
            # Brown-black at the extremities. Light catches the crest in
            # staggered clumps rather than regular bands around the body.
            fall = z + 2.8 * sin(y * 0.14 + x * 0.1) + 1.7 * cos(x * 0.44 + z * 0.13)
            lock = 0.85 + 0.21 * sin(fall * 0.81) + 0.11 * cos(fall * 1.7) + 0.23 * g
            c[:] = color(lock * (0.78 + 0.35 * ny), [0.0071, 0.0062, 0.0064])
            if idx != 4:
                bib = ramp(z, 60, 72) * ramp(y, 69, 60)
                mix(c, color(0.96 + 0.39 * g - 0.13 * ny, [0.086, 0.055, 0.039]), bib)
                arc = bell(abs(x), 7, 3) * bell(y, 70, 2) * ramp(z, 56, 62)
                mix(c, [0.040, 0.025, 0.016], arc * 0.56)
                c *= (1 - 0.7 * bell(abs(x), 7, 2.4) * bell(y, 67, 2) * ramp(z, 57, 62))[:, None]
        elif idx in (16, 17):
            c *= color(0.23 + 2.35 * ramp(abs(nz), 0.94, 0.13), [1.2, 0.98, 0.85])
        elif idx < 4:
            c *= [0.42, 0.38, 0.35]
        elif idx == 12:
            pupil = bell(abs(x), 6.72, 0.76) * bell(y, 66.8, 0.74)
            c *= color(1 - 0.93 * pupil, [5.5, 3.8, 2.4])
        return

    heavy = kind == BRINDLE
    if idx in (17, 19):
        # The pale turned edge follows the perimeter of each ear cross-section.
        sides = 26 if heavy else 24
        edge = abs(cos(2 * np.pi * np.arange(len(c)) / sides))
        c[:] = color(
            (0.86 + 0.25 * g + 0.23 * ny) * (0.54 + 2 * ramp(edge, 0.82, 0.99)),
            [0.023, 0.012, 0.008] if heavy else [0.059, 0.036, 0.024],
        )
        return
    if idx == 13:
        c *= [0.63, 0.54, 0.52] if heavy else [0.50, 0.45, 0.43]
        return
    if idx not in (4, 5, 6, 7):
        return
    a = abs(x)
    if heavy:
        # Fork and bend the stripes towards the spine. Carry narrower Vs
        # from the ear roots to the stop between the eyes.
        sweep = (
            0.9 * z
            + 0.38 * y
            - 0.22 * a
            + 1.29 * sin(0.166 * y + 0.08 * z)
            + 0.54 * cos(0.33 * x + 0.18 * y)
        )
        if idx in (6, 7):
            sweep = 1.46 * a + 0.59 * y + 0.77 * z + 1.1 * sin(0.32 * y + 0.24 * a + 0.28 * z)
        sweep += 1.35 * cos(0.24 * y + 0.25 * z + 0.12 * x) + 0.67 * sin(0.46 * a - 0.25 * y)
        mark = sin(sweep) + 0.59 * sin(1.82 * sweep + 0.15 * z) + 1.1 * g
        dark = ramp(mark, -0.58, 0.48)
        stripe = color((0.94 + 0.16 * ny + 0.25 * g) * (1 - 0.81 * dark), [0.078, 0.041, 0.020])
        blend = ramp(y, 24, 64) if idx == 4 else ramp(y, 65, 88) * ramp(z, 94, 77)
        mix(c, stripe, blend * 0.78)
        if idx in (6, 7):
            mask = ramp(z, 80, 95)
            mix(c, color(1 + 0.36 * g, [0.017, 0.010, 0.008]), mask * 0.67)
            brow = bell(a, 8, 4) * bell(y, 81.4, 1.6) * ramp(z, 73, 81)
            mix(c, [0.094, 0.043, 0.019], brow * 0.76)
            c *= (1 - 0.81 * bell(a, 8, 3.8) * bell(y, 77, 2.7) * ramp(z, 75, 82))[:, None]
        if idx == 4:
            bib = ramp(nz, 0.5, 1) * bell(y, 50, 12) * bell(x, 0, 9)
            mix(c, color(1 + 0.31 * g, [0.132, 0.080, 0.045]), bib * 0.68)
    else:
        if idx == 4:
            rib = bell(z, 9, 23) * bell(y, 65, 22) * ramp(a, 5, 12)
            groove = cos(1.03 * z + 0.32 * y + 0.004 * (y - 62) ** 2)
            sinew = cos(a * 1.45 + y * 0.13 + g)
            c[:] = color(
                (0.81 + 0.24 * g + 0.25 * ny) * (0.90 + 0.79 * rib * groove + 0.13 * sinew),
                [0.091, 0.056, 0.037],
            )
            c *= (1 - 0.5 * ramp(y, 56, 16))[:, None]
            mix(c, [0.028, 0.012, 0.008], bell(z, 36, 5) * bell(y, 73, 8) * ramp(a, 10, 19) * 0.65)
            mix(c, [0.141, 0.089, 0.056], bell(x, 0, 2) * ramp(y, 79, 93) * 0.61)
        else:
            c *= [1.06, 1.0, 1.0]
            c *= (1 - 0.46 * ramp(y, 87, 68))[:, None]
            mix(c, [0.16, 0.11, 0.08], bell(x, 0, 1.15) * ramp(y, 76, 88) * 0.85)
            mix(
                c, [0.155, 0.10, 0.055], bell(a, 7, 3.6) * bell(y, 87, 1.4) * ramp(z, 84, 91) * 0.75
            )
            c *= (1 - 0.75 * bell(a, 7, 3.4) * bell(y, 83, 2.8) * ramp(z, 84, 91))[:, None]


def comb(kind, section, source, tri, hair, original, old_roots, height, rng):
    # Re-root every existing hair inside a *deformed triangle*. Warping
    # fine cards independently leaves floating roots over the ribs.
    nearest = cKDTree(original[tri].mean(1)).query(old_roots)[1]
    faces = tri[nearest]
    count = len(faces)
    uvw = rng.uniform(0.14, 1, (count, 3))
    uvw /= uvw.sum(1, keepdims=True)

    def sample(field):
        return np.einsum("ni,nij->nj", uvw, source[field][faces])

    base = sample("POSITION")
    n = unit(sample("NORMAL"))
    x, y, z = (base * 100 / height).T
    shoulder = bell(z, 30, 18) * bell(y, 63, 29)
    down = ramp(y, 92, 42)
    noise = rng.normal(0, 1, (count, 3))
    if kind == BEAR:
        swirl = sin(z * 0.52 + y * 0.18 + 1.6 * sin(0.27 * x)) + 0.31 * noise[:, 0]
        if section == 4:
            # Turn loose shoulder locks outward, hang the skirt down
            # past the belly. Keep the hair short across the foot pads.
            wave = sin(0.48 * x + 0.24 * z + cos(0.23 * y))
            groom = np.column_stack(
                (
                    0.23 * wave + 0.2 * np.sign(x),
                    -0.25 - 1.6 * down - 0.5 * shoulder,
                    -0.85 + 0.75 * down + 0.42 * swirl,
                )
            )
            size = (5.4 + 1.7 * shoulder + 0.97 * wave) * (0.25 + 0.75 * ramp(y, 6, 36))
            spread = 0.072
        elif section == 5:
            groom = np.column_stack((0.52 * np.sign(x), -0.78 + 0.23 * swirl, -1.23 + down))
            size = (0.61 + 3.9 * ramp(z, 63, 48)) * (0.71 + 0.29 * ramp(y, 84, 62))
            spread = 0.087
        else:
            groom = np.column_stack((0.32 * swirl, 0.22 * swirl - 0.34, -0.43 * swirl))
            size = np.full(count, 1.08)
            spread = 0.12
        strength = 0.21
        value = rng.uniform(0.46, 1.86, (count, 1)) * (0.96 + 0.26 * swirl[:, None])
    else:
        groom = hair["POSITION"].reshape(-1, 3, 3)
        groom = unit(groom[:, 2] - groom[:, :2].mean(1))
        size = np.full(count, 0.91 if section == 4 else 0.61)
        if section == 4:
            size += shoulder * (1.63 if kind == BRINDLE else 0.64)
            size += 0.56 * bell(y, 53, 8) * bell(z, 46, 9)
        elif section in (17, 19):
            size *= 0.48
        spread = 0.095
        strength = 0.18
        value = rng.uniform(0.52, 1.67, (count, 1))
    tangent = unit(groom - n * (n * groom).sum(1, keepdims=True) + 0.105 * noise)
    vector = unit(tangent + strength * n)
    side = unit(np.cross(vector, n))
    size = size[:, None] * height * 0.01 * rng.uniform(0.61, 1.34, (count, 1))
    edge = size * spread * (side + 0.22 * n)
    points = hair["POSITION"].reshape(-1, 3, 3)
    points[:, 0] = base - edge
    points[:, 1] = base + edge
    points[:, 2] = base + size * vector
    # Winding and normals face outwards, including on the left side.
    hair["NORMAL"].reshape(-1, 3, 3)[:] = unit(n + 0.088 * noise)[:, None]
    hair["COLOR_0"].reshape(-1, 3, 3)[:] = (sample("COLOR_0") * value)[:, None] * np.array(
        [0.56, 0.84, 1.38]
    )[None, :, None]
    # Interpolate then keep the strongest four skin influences.
    joints = source["JOINTS_0"][faces]
    weights = uvw[:, :, None] * source["WEIGHTS_0"][faces]
    sums = np.zeros((count, int(joints.max()) + 1))
    np.add.at(sums, (np.arange(count)[:, None, None], joints), weights)
    indices = np.argsort(-sums)[:, :4]
    w = np.take_along_axis(sums, indices, axis=1)
    hair["WEIGHTS_0"].reshape(count, 3, 4)[:] = (w / w.sum(1, keepdims=True))[:, None]
    hair["JOINTS_0"].reshape(count, 3, 4)[:] = indices[:, None]


def animal_details(m, kind, meshes, h):
    """Individual toe knuckles, rolled pinnae and short hairs on the muzzle."""
    detail = Detail()
    bear = kind == BEAR
    heavy = kind == BRINDLE
    # Model the gum beneath the lower incisors. The curved ridge follows
    # the jaw, preventing a gap when the lips pull back during the bite.
    teeth = meshes[9 if bear else 10]
    stride = len(teeth["POSITION"]) // 2
    bases = np.r_[np.arange(105, -1, -35), stride + np.arange(0, 140, 35)]
    gum = teeth["POSITION"][bases].astype(float)
    gum[:, 1] -= 0.67 * h
    tube(detail, teeth, gum, bases, h * (1.12 if heavy else 0.84), [0.013, 0.004, 0.003])
    toe_shade = np.array(
        [0.008, 0.006, 0.005] if bear else [0.023, 0.013, 0.008] if heavy else [0.038, 0.023, 0.015]
    )
    for a in meshes[:4]:
        claws = a["POSITION"].reshape(5 if bear else 4, -1, 3)
        for i, claw in enumerate(claws):
            # Hump and taper each toe at the corresponding nail bed.
            z = np.linspace(-1.54, 1.54, 11)
            t = np.arange(12) * np.pi / 6
            n = np.stack(
                (cos(z[:, None]) * cos(t), cos(z[:, None]) * sin(t), sin(z[:, None]) + t * 0),
                axis=-1,
            )
            dimensions = np.array([1.93, 2.1, 4.35] if bear else [1.71, 2.01, 4.38])
            if not (heavy or bear):
                dimensions *= 0.89
            offset = np.array([0, 2.3, -4.04] if bear else [0, 1.56, -3.84])
            center = claw.mean(0) + offset * h
            p = center + n * dimensions * h
            p[:, :, 1] -= 0.24 * (p[:, :, 2] - center[2])
            colors = (
                toe_shade
                * (0.83 + 0.41 * n[:, :, 1:2])
                * detail.rng.uniform(0.86, 1.12, (len(z), len(t), 1))
            )
            strip(detail, a, [i * len(claw)] * len(z), p, unit(n / dimensions), colors)
    if not bear:
        # A folded helix gives the silhouette a sharp turn at the tip.
        for a in (meshes[17], meshes[19]):
            sides = 26 if heavy else 24
            for offset in (0, sides // 2):
                line = np.arange(offset, len(a["POSITION"]), sides)
                radius = h * np.linspace(0.43, 0.11, len(line))
                tube(
                    detail,
                    a,
                    a["POSITION"][line],
                    line,
                    radius,
                    [0.065, 0.034, 0.019] if heavy else [0.11, 0.068, 0.045],
                )
    else:
        a = meshes[5]
        p = a["POSITION"] / h
        x, y, z = p.T
        # Short muzzle whiskers growing out to each side, well below the eyes.
        valid = np.flatnonzero((abs(x) > 3.6) & (z > 74) & (y < 51) & (a["NORMAL"][:, 2] > 0))
        if len(valid):
            for i in detail.rng.choice(valid, 32):
                n = a["NORMAL"][i]
                t = np.linspace(0, 1, 6)
                side = np.sign(x[i])
                direction = [side * 2.7, -1.2, detail.rng.uniform(-2, 1.5)]
                curve = p[i] + n * (t[:, None] - 0.24) + t[:, None] * direction
                curve[:, 1] -= t * t * 0.83
                tube(
                    detail, a, curve * h, [i] * 6, h * (0.065 - 0.055 * t), [0.068, 0.045, 0.028], 5
                )
    detail.store(m, kind)
