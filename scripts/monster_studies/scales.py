"""Procedural tiled relief for horns, throat scutes and overlapping body scales."""

from io import BytesIO

import numpy as np
from numpy import pi, sin, cos
from PIL import Image

from sculpt import unit, ramp, bell


def tile(style):
    size = 1024 if style in ("coil", "throat") else 512
    y, x = np.mgrid[:size, :size] / size
    cols, rows = {"coil": (24, 18), "throat": (16, 12), "hide": (8, 8)}[style]
    u, v = x * cols, y * rows
    # Stagger the rows. The ridge runs to a pointed tip and a recessed lower seam.
    edge = np.full_like(x, 10)
    for i in [-1, 0, 1]:
        row = np.floor(v) + i
        du = abs((u + 0.5 * row) % 1 - 0.5)
        dv = v - row - 0.5
        dist = np.maximum(du * 2, (abs(dv) + du * 0.79) / 0.70)
        edge = np.minimum(edge, dist)
    groove = ramp(edge, 0.78, 1.0)
    relief = 0.82 - 0.46 * edge - 0.29 * groove + 0.09 * bell(edge, 0.73, 0.11)
    value = (
        0.78 - 0.16 * edge + 0.20 * bell(edge, 0.71, 0.12) - 0.4 * groove + 0.05 * cos(2 * pi * u)
    )
    if style != "hide":
        mid = abs(x - 0.5)
        belly = ramp(mid, 0.165, 0.119)
        plate = (y * rows * 0.5 + 0.32 * abs(x - 0.5) * 8 + 0.047 * cos(x * pi * 14)) % 1
        seam = abs(plate - 0.5) * 2
        value = value * (1 - belly) + belly * (
            0.87 + 0.09 * sin(plate * 2 * pi) - 0.57 * ramp(seam, 0.78, 1.0)
        )
        relief = relief * (1 - belly) + belly * (0.71 - 0.33 * ramp(seam, 0.68, 1.0) - 0.18 * plate)
        value *= 1 - 0.56 * bell(mid, 0.14, 0.006)
    noise = np.random.default_rng(413).normal(size=x.shape)
    value += 0.027 * noise + 0.037 * sin(2 * pi * (8 * x + 7 * y)) * cos(2 * pi * (11 * x - 6 * y))
    dy, dx = [np.roll(relief, -1, i) - np.roll(relief, 1, i) for i in [0, 1]]
    factor = size / cols * 0.23
    normals = unit(np.stack([-dx * factor, dy * factor, np.ones_like(x)], axis=-1))
    return np.repeat(value[:, :, None], 3, axis=2), 0.5 + 0.5 * normals


def texture(model, image):
    data = BytesIO()
    Image.fromarray((np.clip(image, 0, 1) * 255).astype("uint8")).save(data, format="PNG")
    doc = model.doc
    doc["images"].append(dict(bufferView=model.add_view(data.getvalue()), mimeType="image/png"))
    doc["textures"].append(dict(source=len(doc["images"]) - 1))
    return len(doc["textures"]) - 1


def scales(model, prim, a, mat, style, cache):
    # The source maps many repeats per centimetre. Use one circumferential wrap
    # and duplicate the dorsal boundary so the last strip never spans the belly.
    if style not in cache:
        cache[style] = [texture(model, t) for t in tile(style)]
    base, normal = cache[style]
    mat["pbrMetallicRoughness"].update(baseColorTexture=dict(index=base), roughnessFactor=0.51)
    mat["normalTexture"] = dict(index=normal, scale=0.84)
    uv = a["TEXCOORD_0"]
    if style == "hide":
        uv *= 1.24 if mat["name"].startswith("head_") else 0.91
        return
    coil = style == "coil"
    uv[:, 0] /= 4.5 if coil else 3.5
    uv[:, 1] *= 0.56 if coil else 0.40
    tri = model.array(prim["indices"]).reshape(-1, 3)
    spans = np.ptp(uv[tri, 0], axis=1) > 0.5
    mask = spans[:, None] & (uv[tri, 0] < 0.5)
    extra, remap = np.unique(tri[mask], return_inverse=True)
    tri[mask] = len(uv) + remap
    for name, array in a.items():
        new = np.concatenate((array, array[extra]))
        if name == "TEXCOORD_0":
            new[len(array) :, 0] += 1
        prim["attributes"][name] = model.add_accessor(new, "u1" if name == "JOINTS_0" else "<f4")
