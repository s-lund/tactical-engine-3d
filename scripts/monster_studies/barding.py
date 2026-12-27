"""Plate borders, a fitted bridle, nostrils, horn and a loose tail brush."""

import numpy as np
from numpy import pi, sin, cos
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline, PchipInterpolator
from detail import Detail
from anatomy import HORSE
from finish import color, mix, relief
from sculpt import unit, bell, ramp


def finish_horse(i, a, p, mat):
    c = a["COLOR_0"]
    x, y, z = p.T
    nx, ny, nz = a["NORMAL"].T
    g = relief(p * 0.01)
    pbr = mat["pbrMetallicRoughness"]
    if i in (0, 5, 6, 9):
        # Soft-edged dapples on a smoke ground. Keep light off the nose leather.
        cloud = sin(1.63 * y + 0.65 * x + g) * cos(1.12 * z + 1.04 * y) + 0.45 * g
        c *= color(0.86 + 0.46 * cloud, [1, 0.98, 0.95])
        if i == 0:
            mix(c, color(0.75 + 0.48 * g, [0.014, 0.013, 0.012]), ramp(y, 37, 18) * 0.78)
            dapples = bell(sin(1.33 * z + 0.49 * y) + cos(1.84 * x + 1.65 * y + g), 1.24, 0.42)
            c *= (1 + 0.94 * dapples * ramp(y, 36, 55))[:, None]
        else:
            mix(c, color(0.84 + 0.29 * g, [0.008, 0.007, 0.006]), ramp(y, 67, 62))
            c *= (1 - 0.76 * bell(y, 80.5, 2.1) * bell(z, 46, 2.7))[:, None]
    elif 1 <= i <= 4:
        # Pale wear at the toe and a dark water line under the coronet.
        c[:] = color(
            (0.67 + 0.27 * g + 0.12 * sin(19 * x + 9 * z)) * (0.36 + 0.84 * ramp(y, 5, 0)),
            [0.032, 0.024, 0.016],
        )
        pbr.update(roughnessFactor=0.79, metallicFactor=0.01)
    elif i in (11, 12):
        c *= color(0.13 + 0.64 * ramp(nz, 0.85, -0.06), [0.92, 0.98, 1])
    elif i in (13, 17, 20, 24):
        pbr.update(roughnessFactor=0.58, metallicFactor=0.45)
        mat["normalTexture"]["scale"] = 0.63
        c *= color(0.92 + 0.22 * g, [1.05, 1.04, 0.96])
        if i == 13:
            c *= color(0.81 + 0.19 * g + 0.18 * bell(x, 0, 1.3), [0.97, 0.99, 1])
        elif i == 17:
            # 9 lames with 6 by 22 vertex rows on each face.
            u = np.arange(len(c)) % 132
            border = u // 22
            c *= np.where(border == 0, 1.43, np.where(border >= 4, 0.5, 1.06))[:, None]
        elif i == 20:
            c *= 0.82
    elif i in (15, 18, 23, 26, 30):
        c *= [0.72, 0.83, 1.06]
    elif i in (14, 16, 22, 28, 29):
        c *= color(1.46 + 0.33 * g, [1.22, 1.06, 0.92])
        pbr["roughnessFactor"] = 0.67
    elif i in (19, 32):
        c *= color(1.48 + 0.92 * g, [0.90, 1, 1.06])


def strip(detail, a, idx, points, normals, colors):
    """Connect successive cross sections with a consistent outward winding."""
    nr, ns = points.shape[:2]
    faces = []
    for j in range(nr - 1):
        for i in range(ns):
            lo = j * ns + i
            hi = j * ns + (i + 1) % ns
            faces.extend([[lo, hi, lo + ns], [hi, hi + ns, lo + ns]])
    faces = np.array(faces)
    v = points.reshape(-1, 3)
    normal = normals.reshape(-1, 3)
    aa, bb, cc = v[faces].transpose(1, 0, 2)
    if (np.cross(bb - aa, cc - aa) * normal[faces[:, 0]]).sum() < 0:
        faces = faces[:, ::-1]
    d = {
        "POSITION": v,
        "NORMAL": normal,
        "COLOR_0": np.broadcast_to(colors, points.shape).reshape(-1, 3),
    }
    for key in ["JOINTS_0", "WEIGHTS_0"]:
        d[key] = np.repeat(a[key][idx], ns, axis=0)
    detail.parts.append((d, faces.reshape(-1, 1)))


def tube(detail, a, curve, idx, radius, col, sides=8):
    along = unit(np.gradient(curve, axis=0))
    u = np.cross(along[0], np.eye(3)[np.argmin(abs(along[0]))])
    axes = []
    for tangent in along:
        u = unit(u - u.dot(tangent) * tangent)
        axes.append(u)
    axes = np.array(axes)
    t = 2 * pi * np.arange(sides) / sides
    norm = axes[:, None] * cos(t)[:, None] + np.cross(along, axes)[:, None] * sin(t)[:, None]
    r = np.broadcast_to(radius, (len(curve),))
    strip(detail, a, idx, curve[:, None] + r[:, None, None] * norm, norm, np.asarray(col))


def stud(detail, a, idx, h, radius, rgb):
    center = a["POSITION"][idx]
    t = np.linspace(-1.54, 1.54, 7)
    theta = np.arange(10) * pi / 5
    normal = np.stack(
        [cos(t[:, None]) * cos(theta), sin(t[:, None]) + 0 * theta, cos(t[:, None]) * sin(theta)],
        axis=2,
    )
    strip(detail, a, [idx] * len(t), center + radius * h * normal, normal, rgb)


def crinet(meshes, h):
    """Re-loft each double-walled lame across the actual neck profile."""
    a = meshes[17]
    rivets = meshes[18]
    centerline = PchipInterpolator(
        [13, 19, 25, 32, 38, 43, 47, 51], [76, 82, 88.4, 92.4, 94.7, 95.3, 94.7, 92.7]
    )
    u = np.linspace(-np.pi / 2, np.pi / 2, 22)[None, :]
    f = np.linspace(0, 1, 6)[:, None]
    for j in range(9):
        i = j * 264
        t = (j + f * 1.27) / 9.26
        z = 13.7 + 36.2 * t + 2.7 * (1 - t) * sin(u) ** 2
        arch = centerline(z)
        edge = 63.1 + 16.9 * t + 2.1 * sin(t * pi)
        step = 0.94 * (1 - f)
        width = 17.33 - 8.98 * t + 0.04 * sin(t * pi)
        x = (width + step) * sin(u)
        y = edge + (arch + step - edge) * cos(u) ** 0.83
        # Round the lower corners of the individual plates.
        y += 1.15 * abs(2 * f - 1) ** 3 * sin(u) ** 12
        points = np.stack((x, y, z), axis=-1)
        normal = unit(np.cross(np.gradient(points, axis=0), np.gradient(points, axis=1)))
        # A softer normal across the rolled edge than on the hidden return.
        outside = points.reshape(-1, 3)
        n = normal.reshape(-1, 3)
        a["POSITION"][i : i + 264] = h * np.vstack((outside, outside - 0.88 * n))
        a["NORMAL"][i : i + 264] = np.vstack((n, -n))
        # Plates nearest the withers follow the chest, the others follow
        # the neck. Use matching weights at the rivets and seam bindings.
        bone = 3 + np.clip(t[:, 0] * 2.48, 0, 2.38)
        w = np.maximum(0, 1 - abs(bone[:, None] - np.arange(3, 7)))
        a["WEIGHTS_0"][i : i + 264] = np.tile(np.repeat(w, 22, axis=0), (2, 1))
        a["JOINTS_0"][i : i + 264] = [3, 4, 5, 6]
        for side, corner in enumerate((1, 20)):
            r = 70 * j + 35 * side
            loc = slice(r, r + 35)
            cap = rivets["POSITION"][loc]
            cap[:] = (cap - cap.mean(0)) * 1.12 + h * (points[2, corner] + 0.12 * normal[2, corner])
            rivets["WEIGHTS_0"][loc] = w[2]
            rivets["JOINTS_0"][loc] = [3, 4, 5, 6]


def reins(a, h):
    # Two straps per side. The outer one sweeps around the outside of
    # the breastplate to the pommel, the other rests against the throat.
    for k, s in enumerate((-1, 1)):
        for offset, count, waypoints in [
            (
                0,
                22,
                [
                    (5.3, 53.8, 66.8),
                    (9.2, 49.8, 57),
                    (15.6, 49.7, 45),
                    (20.6, 54, 34),
                    (20.2, 62, 24),
                    (12.3, 72, 16),
                    (2.5, 79, 10.5),
                ],
            ),
            (
                176,
                20,
                [
                    (5.3, 54.7, 67),
                    (8.2, 54.2, 57),
                    (13.8, 55.8, 45),
                    (19.9, 59.7, 35),
                    (19.6, 65.6, 25),
                    (11.3, 73.6, 16),
                    (2.5, 79.7, 10.7),
                ],
            ),
        ]:
            t = np.linspace(0, 1, count)
            path = CubicSpline(np.linspace(0, 1, len(waypoints)), waypoints)(t)
            path[:, 0] *= s
            axis = unit(np.gradient(path, axis=0))
            u = unit(np.cross(axis, [1, 0, 0]))
            v = np.cross(axis, u)
            sides = 7 if offset else 8
            theta = np.arange(sides) * 2 * pi / sides
            wide = u[:, None] * cos(theta)[:, None]
            thin = v[:, None] * sin(theta)[:, None]
            r = k * 316 + offset
            size = wide.shape[1] * count
            a["POSITION"][r : r + size] = h * (path[:, None] + 0.59 * wide + 0.21 * thin).reshape(
                -1, 3
            )
            a["NORMAL"][r : r + size] = unit(0.21 * wide + 0.59 * thin).reshape(-1, 3)


def fittings(m, meshes, h):
    crinet(meshes, h)
    reins(meshes[16], h)
    steel = Detail()
    trim = Detail()
    hair = Detail()
    # Rolled seams and small iron studs on the articulated neck guard.
    a = meshes[17]
    for j in range(9):
        first = j * 264
        # Leather-lined sliding rivets pass through the inner return of each
        # plate and end in the neck padding, following the plate's weights.
        for u in (1, 20):
            root = first + 44 + u
            anchor = a["POSITION"][root]
            axis = np.array([np.sign(anchor[0]), 0.24, 0.0])
            tube(
                trim,
                a,
                anchor - h * np.array([0.0, 0.61, 1.1, 3.8, 6.1])[:, None] * axis,
                [root] * 5,
                h * np.array([0.32, 0.37, 0.76, 0.83, 0.68]),
                [0.024, 0.012, 0.007],
            )
        lip = first + np.arange(22)
        edge = first + np.array([0, 22, 44, 66, 88, 110])
        for indices in (lip, edge, edge + 21):
            tube(steel, a, a["POSITION"][indices], indices, 0.155 * h, [0.182, 0.172, 0.143])
        for i in (first + 48, first + 61):
            stud(steel, a, i, h, 0.325, [0.26, 0.224, 0.16])
    # Parallel leather welts and rivets on the breast and rump skirts.
    a = meshes[20]
    for row in (2, 15):
        border = row * 34 + np.arange(34)
        tube(trim, a, a["POSITION"][border], border, 0.34 * h, [0.025, 0.012, 0.007])
        for i in border[1:-1:3]:
            stud(steel, a, i, h, 0.33, [0.212, 0.177, 0.125])
    # Straps down the stepped rump guard.
    a = meshes[24]
    for row in (3, 6, 9, 12):
        arch = row * 38 + np.arange(38)
        tube(steel, a, a["POSITION"][arch], arch, h * 0.155, [0.155, 0.146, 0.119])
        for i in arch[2:-1:6]:
            stud(steel, a, i, h, 0.24, [0.23, 0.186, 0.126])
    a = meshes[13]
    # A shallow, folded steel lozenge set on the curvature of the chanfron.
    # Sample the plate grid so the embossed rim follows the bridge exactly.
    from scipy.ndimage import map_coordinates

    corners = np.array([[0.7, 12.5], [3.1, 18.3], [6.1, 18.3], [9.1, 12.5], [6.1, 6.7], [3.1, 6.7]])
    outline = np.concatenate(
        [
            np.linspace(u, v, 6, endpoint=False)
            for u, v in zip(corners, np.roll(corners, -1, axis=0))
        ]
    )
    center = np.array([4.75, 12.5])
    rings = []
    tones = []
    for r, depth, tone in [
        (1.02, -0.35, 0.055),
        (1, 0.19, 0.09),
        (0.91, 0.42, 0.165),
        (0.81, 0.43, 0.075),
        (0.07, 1.07, 0.116),
    ]:
        uv = center + r * (outline - center)
        grid = a["POSITION"][:572].reshape(22, 26, 3)
        base = np.stack(
            [map_coordinates(c, uv.T, order=1) for c in grid.transpose(2, 0, 1)], axis=1
        )
        rings.append(base + h * depth * np.array([0, 0.49, 0.87]))
        tones.append([tone, tone * 0.98, tone * 0.91])
    surface = np.array(rings)
    normal = unit(
        np.cross(
            np.roll(surface, -1, axis=1) - np.roll(surface, 1, axis=1), np.gradient(surface, axis=0)
        )
    )
    if normal[:, :, 2].mean() < 0:
        normal = -normal
    strip(steel, a, [0] * len(rings), surface, normal, np.array(tones)[:, None])
    line = 26 * np.arange(9, 22)
    ridge = 0.5 * (a["POSITION"][line + 12] + a["POSITION"][line + 13])
    tube(steel, a, ridge, line, 0.17 * h, [0.134, 0.135, 0.126])
    for side in (0, 25):
        s = 1 if side else -1
        # Raised return sweeping back over the orbit.
        hook = a["POSITION"][5 * 26 + side]
        end = meshes[15]["POSITION"]
        end = end[np.argmax(end[:, 0] * s + end[:, 1] * 0.45)]
        t = np.linspace(0, 1, 14)[:, None]
        arch = (1 - t) * hook + t * end + h * np.sin(t * pi) * np.array([0.78 * s, 0.81, 0.38])
        tube(steel, a, arch, [0] * len(t), 0.4 * h, [0.129, 0.119, 0.10])
        line = side + 26 * np.arange(22)
        tube(steel, a, a["POSITION"][line], line, 0.145 * h, [0.22, 0.215, 0.190])
        for i in line[1:-1:6]:
            stud(steel, a, i, h, 0.24, [0.23, 0.186, 0.126])
    # Recessed, oblique nostril cups with raised alar rims.
    a = meshes[5]
    for s in (-1, 1):
        p = a["POSITION"] / h
        idx = np.argmin(np.linalg.norm(p - [s * 2.76, 51.25, 74], axis=1))
        n = unit(np.array([s * 0.46, 0.46, 0.79]))
        u = unit(np.cross([s * 0.18, 1, 0.04], n))
        v = np.cross(n, u)
        t = np.arange(24) * pi / 12
        radial = cos(t)[:, None] * u + sin(t)[:, None] * v
        ellipse = cos(t)[:, None] * u * 1.08 + sin(t)[:, None] * v * 1.47
        points = []
        norms = []
        colors = []
        for r, l, d, f in [
            (1.48, -1.2, 0.92, 0.6),
            (1.2, 0.28, 0.66, 1),
            (0.98, 0.64, 0.04, 1.4),
            (0.8, 0.55, -0.6, 0.59),
            (0.58, 0.14, -0.94, 0.09),
            (0.06, -0.24, -0.08, 0.04),
        ]:
            points.append(a["POSITION"][idx] + h * (ellipse * r + n * l * 0.71))
            norms.append(unit(d * radial + (0.95 - abs(d) * 0.8) * n))
            colors.append(np.array([0.017, 0.014, 0.013]) * f)
        strip(
            trim,
            a,
            [idx] * len(points),
            np.array(points),
            np.array(norms),
            np.array(colors)[:, None],
        )
    # Layered coronet and a fine, dark sole around each hoof.
    for a in meshes[1:5]:
        p = a["POSITION"]
        for row, rad, col in [(0, 0.31, [0.015, 0.013, 0.012]), (3, 0.13, [0.04, 0.036, 0.031])]:
            ring = row * 20 + np.arange(21) % 20
            tube(trim, a, p[ring], ring, rad * h, col)
        # Sloped, feathered coronet from the fetlock down over the hoof wall.
        top = p[:20]
        center = top.mean(0)
        rim = top - center
        pts = []
        norms = []
        col = []
        for level, radius, back, value in [
            (4.1, 0.59, 2.1, 0.62),
            (2.6, 0.72, 1.9, 0.86),
            (1.3, 0.96, 1.15, 0.92),
            (0.12, 1.10, 0.26, 1.15),
            (-0.34, 1.1, 0.19, 0.75),
            (-0.31, 0.91, 0.12, 0.43),
        ]:
            pts.append(center + radius * rim + h * np.array([0, level, -back]))
            norms.append(unit(rim + [0, h * 0.88, 0]))
            col.append(
                hair.rng.uniform(0.6, 1.37, (20, 1)) * [0.022, 0.020, 0.017] * np.array(value)
            )
        strip(hair, a, [0] * len(pts), np.array(pts), np.array(norms), np.array(col))
    # Splay individual, tapered locks below the bound braid. Start inside
    # its actual rings and carry the original tail influences along each lock.
    a = meshes[32]
    p = a["POSITION"] / h
    nearest = cKDTree(p)
    rng = hair.rng
    for _ in range(132):
        t = np.linspace(0, 1, 10)
        start = rng.uniform(29, 35)
        y = start - rng.uniform(9, 17) * t
        phi = rng.uniform(0, 2 * pi)
        width = rng.uniform(1, 3.8) * (0.26 + sin(2.2 * t))
        x = -3.9 + cos(phi) * width + 1.5 * t
        z = -64 + sin(phi) * width + 2.9 * t * t
        curve = np.column_stack((x, y, z))
        idx = nearest.query(curve)[1]
        curve[0] = p[idx[0]]
        curve[1] = 0.5 * (curve[0] + curve[2])
        tube(
            hair,
            a,
            h * curve,
            idx,
            h * (0.51 - 0.49 * t),
            np.array([0.006, 0.005, 0.005]) * rng.uniform(0.4, 1.9),
            5,
        )
    for detail, name, rough, metal in [
        (steel, "rolled_steel", 0.49, 0.62),
        (trim, "welts", 0.73, 0.02),
        (hair, "tail_brush", 0.9, 0),
    ]:
        detail.store(m, HORSE)
        mat = m.doc["materials"][-1]
        mat["name"] = name
        mat["pbrMetallicRoughness"].update(roughnessFactor=rough, metallicFactor=metal)


def final_profile(k, p):
    """Unify the plate and coat profiles and add depth to the masseter."""
    x, y, z = p.T
    crest = ramp(z, 17, 45) * ramp(z, 55, 49) * ramp(y, 75, 93)
    cheek = bell(y, 66, 8.2) * bell(z, 54, 9)
    jaw = bell(z, 62, 7) * bell(y, 59, 9)
    snout = ramp(z, 55, 71) * ramp(y, 73, 54)
    lower = ramp(y, 28, 9) * ramp(abs(z), 10, 20)
    # Keep the new horn cap proportionate to the legs.
    limb = ramp(y, 39, 28) * ramp(abs(z), 9, 22) * ramp(z, -54, -46)
    dx = -0.115 * limb * (x - np.sign(x) * 10.4)
    dz = -0.14 * lower * (z - np.where(z > 0, 23, -39))
    x = x * (1 + 0.295 * cheek + 0.29 * jaw + 0.071 * snout) + dx
    z = z - 2.6 * snout - 2.2 * jaw - 1.6 * cheek + dz
    y = y - 4.1 * crest + 3.45 * snout - 2.6 * cheek - 1.23 * jaw
    return np.column_stack((x, y, z))
