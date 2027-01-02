"""Shared surfaces and joinery. Workshop coordinates are metres, Z up, front -Y."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

GAME = Path(__file__).resolve().parents[2]
SHOP = GAME.parent / "workshop-3d"
sys.path.insert(0, str(SHOP / "battle-map/tools/scenery"))
import kit as k
import goods

TAU = np.pi * 2
UP = np.array([0., 0., 1.])


def radial(angle):
    return np.array([np.cos(angle), np.sin(angle), 0.])


def rgb(code):
    return k.lin(k.hexa(code)) if isinstance(code, str) else np.asarray(code)


@lru_cache(None)
def surface(name):
    """Tileable albedo and tangent-space relief. Wood grain runs along V."""
    n = 384
    broad = k.tiled(n, n, 54, 6, 2, 2)
    grain = k.tiled(n, n, 8, 5, 23, 21)
    grit = np.random.default_rng(16).normal(size=(n, n))
    height = .004 * broad + .0013 * grain + .0005 * grit
    light = .81 + .09 * broad + .065 * grain + .06 * grit
    rough, metal = .92, 0
    if name == "wood":
        fibres = k.tiled(n, n, 27, 5, 34, 2)
        y, x = np.mgrid[:n, :n] / n
        rings = np.sin(TAU * (x * 19 + .52 * broad + .11 * fibres))
        split = k.smooth(fibres, 1, 2.4)
        light = .78 + .13 * fibres + .064 * rings - .34 * split + .05 * grain + .045 * grit
        height = .001 * fibres + .0006 * rings - .003 * split + .0002 * grit
    elif name == "ice":
        veins = np.exp(-abs(broad + .06 * grain) * 32)
        light = .87 + .042 * broad + .12 * veins + .016 * grit
        height = .001 * broad + .00025 * veins
        rough = .26
    elif name in ("iron", "bronze"):
        rough, metal = .52, .56
        height *= .28
    elif name == "coral":
        pores = k.smooth(grain + .28 * grit, .65, 1.5)
        height = .001 * broad - .0015 * pores + .0002 * grit
        light = .88 - .27 * pores + .045 * grit + .05 * broad
    elif name == "cloth":
        weave = np.sin(np.arange(n) * TAU / 4)
        warp = weave[:, None] + weave[None, :]
        height = .00032 * warp + .00023 * grain
        light = .81 + .065 * warp + .055 * broad + .05 * grit
    colour = np.repeat(light[:, :, None], 3, axis=2)
    if name == "stone":
        colour *= 1 - k.smooth(broad + .32 * grain, .8, 1.35)[:, :, None] * [.22, .15, .31]
    if name == "iron":
        colour *= 1 - k.smooth(broad, .15, 1.5)[:, :, None] * [.06, .30, .39]
    return dict(colour=k.picture(colour), normal=k.relief(height, (.68, .68)), rough=rough, metal=metal)


class Piece:
    def __init__(self, name):
        self.model = k.Model(name)
        self.rng = np.random.default_rng(sum((i+1)*ord(c) for i, c in enumerate(name)))
        self.parts = defaultdict(k.Mesh)

    def finish(self):
        for material, mesh in self.parts.items():
            if not mesh.n:
                continue
            options = surface(material) if material != "flame" else dict(glow=(1., .42, .09))
            if material not in ("flame", "ice", "coral"):
                k.shade(mesh, dark=.52)
            self.model.part(material, (mesh, self.model.surface(material, **options)))
        return self.model

    def face(self, mat, points, colour, uv=None):
        v = np.array(points)
        normal = k.unit(np.cross(v[1] - v[0], v[2] - v[0]))
        if uv is None:
            uv = np.delete(v, np.argmax(abs(normal)), axis=1) / .68
        f = [[0, j, j+1] for j in range(1, len(v)-1)]
        self.parts[mat].add(v, normal, uv, f, rgb(colour))

    def block(self, pos, size, colour, mat="stone", edge=.024, angles=(0, 0, 0), wear=0):
        """Chamfer all twelve edges. Use the same chipped corner for adjoining faces."""
        r = Rotation.from_euler("xyz", angles).as_matrix()
        half = np.array(size) / 2
        edge = min(edge, half.min() * .65)
        axis = np.argmax(half)
        uv_shift = self.rng.random(2)
        corners = {}
        for i in range(8):
            signs = np.array([1 if (i >> j) & 1 else -1 for j in range(3)])
            chip = self.rng.uniform(-1, 1, 3) * wear
            corners[i] = signs * (half - edge + np.eye(3) * edge + chip)
        def panel(v, light):
            v = np.array(v)
            normal = np.cross(v[1]-v[0], v[2]-v[0])
            if normal @ v.mean(0) < 0:
                v = v[::-1]
            axes = [j for j in range(3) if j != np.argmax(abs(normal))]
            if mat == "wood" and axes[0] == axis:
                axes.reverse()
            self.face(mat, v @ r.T + pos, rgb(colour) * light, v[:, axes] / .68 + uv_shift)
        for i, v in corners.items():
            panel(v, 1.08)
            for a in range(3):
                b, c = (a+1) % 3, (a+2) % 3
                if i & (1 << a):
                    continue
                q = corners[i | (1 << a)]
                panel([v[b], q[b], q[c], v[c]], 1.12)
                if i == 0:
                    for side in [0, 1 << a]:
                        panel([corners[side | j][a] for j in [0, 1 << b, (1 << b) | (1 << c), 1 << c]], 1)

    def timber(self, pos, size, colour="95623d", **kw):
        self.block(pos, size, colour, "wood", .009, **kw)

    def rod(self, points, radii, colour, mat="iron", sides=8):
        k.tube(self.parts[mat], points, radii, sides, (.5, 2), rgb(colour) if not callable(colour) else colour)

    def ring(self, pos, radius, thick, colour, mat="iron", vertical=False):
        a = np.linspace(0, TAU, 27)
        circle = np.c_[np.cos(a), np.sin(a), a*0]
        self.rod(pos + radius * (circle[:, [0, 2, 1]] if vertical else circle), thick, colour, mat)

    def turned(self, pos, profile, colour, mat="stone", sides=32):
        mesh = self.parts[mat]
        start = len(mesh.C)
        goods.lathe(mesh, profile, sides=sides, at=pos, scale=1.6)
        for i in range(start, len(mesh.C)):
            mesh.C[i] = mesh.C[i] * rgb(colour)

    def bead(self, pos, radii, colour, mat="iron", n=4):
        v, uv, f = k.blob(n)
        self.parts[mat].add(pos + v * radii, k.unit(v / radii), uv, f, rgb(colour))

    def hull(self, points, colour, mat="stone"):
        points = np.array(points)
        h = ConvexHull(points)
        faces = h.simplices.copy()
        p, q, r = points[faces].transpose(1, 0, 2)
        reverse = np.sum(np.cross(q-p, r-p) * h.equations[:, :3], axis=1) < 0
        faces[reverse] = faces[reverse, ::-1]
        v = points[faces].reshape(-1, 3)
        normal = np.repeat(h.equations[:, :3], 3, 0)
        uv = np.stack([v[:, 0] + .55*v[:, 1], v[:, 2] + .67*v[:, 1]], 1)
        tint = colour(v, normal) if callable(colour) else rgb(colour)
        self.parts[mat].add(v, normal, uv, np.arange(len(v)).reshape(-1, 3), tint)

    def rock(self, pos, radii, colour, mat="stone", count=19):
        d = k.unit(self.rng.normal(size=(count, 3)))
        self.hull(pos + np.sign(d) * abs(d)**.78 * radii, colour, mat)

    def scatter(self, rx, ry, count=35, colour="817a69", size=.10):
        for i in range(count):
            angle = i * 2.4
            w = self.rng.uniform(.25, 1) * size
            p = radial(angle) * [rx, ry, 0] * self.rng.uniform(.71, 1.12)
            self.rock(p + UP*w*.18, [w, .75*w, .48*w], rgb(colour)*self.rng.uniform(.5, 1.35), count=11)


class CappedPiece(Piece):
    """For scenery with both ends of a rod visible, including broken timbers."""

    def rod(self, points, radii, colour, mat="iron", sides=8):
        mesh = self.parts[mat]
        k.tube(mesh, points, radii, sides, (.5, 2), rgb(colour), cap=False)
        rims = mesh.V[-1].reshape(-1, sides+1, 3)
        rims[:, -1] = rims[:, 0]
        self.face(mat, rims[0, :-1][::-1], colour)
        self.face(mat, rims[-1, :-1], colour)

    def finish(self):
        # A full revolution can leave a tiny nonzero sine at the UV seam.
        for mesh in self.parts.values():
            for points in mesh.V:
                points[abs(points) < 1e-12] = 0
        return super().finish()
