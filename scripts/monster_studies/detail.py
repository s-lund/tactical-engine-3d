"""Small forms rooted to a skinned surface, with the same weights as their root."""

import numpy as np
from numpy import pi, sin, cos

from sculpt import unit


def axes(direction):
    u = unit(
        np.cross(direction, np.where((abs(direction[:, 1]) > 0.85)[:, None], [1, 0, 0], [0, 1, 0]))
    )
    return u, np.cross(direction, u)


class Detail:
    def __init__(self):
        self.parts = []
        self.rng = np.random.default_rng(576)

    def clusters(self, a, height, style, reef=False, triangles=None):
        rng = self.rng
        n = a["NORMAL"]
        p = a["POSITION"] / height
        x, y, z = p.T
        if style == "bristles":
            # A point contact at an edge can leave a blade floating. Pass the
            # short edge of each blade through the interior of a skin triangle.
            candidates = triangles[
                (y[triangles].min(1) > 0.06) & (abs(x[triangles]).mean(1) > 0.16)
            ]
            tri = candidates[rng.integers(len(candidates), size=1350)]
            idx = tri[:, 0]
            va, vb, vc = a["POSITION"][tri].transpose(1, 0, 2)
            face = unit(np.cross(vb - va, vc - va))
            root = (va + vb + vc) / 3
            d = unit(face * 0.68 + rng.normal(0, 0.33, (len(idx), 3)) + [0, -0.5, -0.22])
            width = height * rng.uniform(0.0006, 0.002, (len(idx), 1))
            length = height * rng.uniform(0.011, 0.043, (len(idx), 1))
            side = unit(np.cross(d, face)) + 0.9 * face
            points = np.stack((root - width * side, root + width * side, root + length * d), axis=1)
            shade = rng.uniform(0.32, 2.4, (len(idx), 1)) * a["COLOR_0"][idx]
            self.add(
                a,
                idx,
                points,
                np.repeat(n[idx, None], 3, 1),
                shade[:, None] * np.array([0.56, 0.74, 1.3])[None, :, None],
                [[0, 1, 2]],
            )
            return
        if style in ("tar_ooze", "amber_gel"):
            # Hang droplets from the undersides of outward lips, away from the floor.
            eligible = (y > 0.24) & (n[:, 1] < -0.54) & (z > -0.15)
            count = 45 if style == "tar_ooze" else 24
            rings = [
                (-0.11, 0.85, 0.66),
                (0.09, 1, 0.97),
                (0.43, 0.36, 0.78),
                (0.76, 0.33, 0.92),
                (0.86, 0.49, 1.4),
                (0.95, 0.36, 1.2),
                (1, 0.02, 0.7),
            ]
            color = [0.016, 0.023, 0.032] if style == "tar_ooze" else [0.36, 0.127, 0.006]
            radius = 0.012
        else:
            # Calcified tubes, pale broken lip and deeply recessed dark centre.
            eligible = (n[:, 1] > 0.22) & (y < 0.94)
            count = (68 if reef else 42) if style == "carapace" else 10
            radius = 0.016 if reef else 0.022
            rings = [
                (-0.45, 1, 0.15),
                (0.20, 0.93, 0.58),
                (0.74, 0.67, 1.05),
                (0.83, 0.5, 1.25),
                (0.7, 0.36, 0.23),
                (0.31, 0.03, 0.01),
            ]
            color = [0.18, 0.148, 0.098]
        candidates = np.flatnonzero(eligible)
        if not len(candidates):
            return
        idx = rng.choice(candidates, min(count, len(candidates)), replace=False)
        root = a["POSITION"][idx]
        size = height * radius * rng.uniform(0.44, 1.48, (len(idx), 1))
        if style in ("tar_ooze", "amber_gel"):
            d = unit(n[idx] * 0.21 + [0, -1.0, 0])
            length = size * rng.uniform(3.0, 7.0, (len(idx), 1))
        else:
            d = unit(n[idx] + rng.normal(0, 0.13, root.shape))
            length = size
        u, v = axes(d)
        m = 9
        theta = 2 * pi * np.arange(m) / m
        radial = cos(theta)[None, :, None] * u[:, None] + sin(theta)[None, :, None] * v[:, None]
        points = [root[:, None]]
        shades = [np.broadcast_to(color, (len(idx), 1, 3))]
        normals = [n[idx, None]]
        faces = []
        for i, (h, r, shade) in enumerate(rings):
            points.append((root + h * d * length)[:, None] + radial * r * size[:, None])
            slope = 0 if not i else (rings[i - 1][1] - r) * 0.83
            normals.append(unit(radial + d[:, None] * slope))
            shades.append(rng.uniform(0.82, 1.16, (len(idx), m, 1)) * color * shade)
            for k in range(m):
                lo = 1 + m * i + k
                hi = 1 + m * i + (k + 1) % m
                if i == 0:
                    faces.append([0, hi, lo])
                else:
                    faces.extend([[lo - m, hi - m, lo], [hi - m, hi, lo]])
        self.add(
            a,
            idx,
            np.concatenate(points, 1),
            np.concatenate(normals, 1),
            np.concatenate(shades, 1),
            faces,
        )

    def add(self, a, idx, p, n, c, faces):
        count, width, _ = p.shape
        data = {
            "POSITION": p.reshape(-1, 3),
            "NORMAL": n.reshape(-1, 3),
            "COLOR_0": c.reshape(-1, 3),
        }
        for name in ["JOINTS_0", "WEIGHTS_0"]:
            data[name] = np.repeat(a[name][idx], width, axis=0)
        self.parts.append(
            (data, (np.array(faces)[None] + width * np.arange(count)[:, None, None]).reshape(-1, 1))
        )

    def store(self, model, kind):
        if not self.parts:
            return
        doc = model.doc
        ooze = kind in ["black_pudding", "ochre_jelly"]
        rough = 0.2 if ooze else 0.8
        prim = dict(attributes={}, material=len(doc["materials"]))
        doc["materials"].append(
            dict(
                name="surface_details",
                doubleSided=True,
                pbrMetallicRoughness=dict(
                    roughnessFactor=rough, metallicFactor=0.06 if ooze else 0
                ),
            )
        )
        for key in self.parts[0][0]:
            data = np.concatenate([a[key] for a, f in self.parts])
            prim["attributes"][key] = model.add_accessor(data, "u1" if key == "JOINTS_0" else "<f4")
        start = 0
        faces = []
        for a, f in self.parts:
            faces.append(f + start)
            start += len(a["POSITION"])
        prim["indices"] = model.add_accessor(np.concatenate(faces), "<u4")
        doc["meshes"][0]["primitives"].append(prim)
