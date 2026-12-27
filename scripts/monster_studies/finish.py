"""Second study. Linear-space vertex pigments, relief, attached details and surface response."""

import numpy as np
from numpy import pi, sin, cos

from detail import Detail
from scales import scales
from sculpt import bell, flow, ramp


def color(weight, rgb):
    return weight[:, None] * np.asarray(rgb)


def mix(c, target, weight):
    c[:] += (target - c) * np.clip(weight, 0, 1)[:, None]


def relief(p):
    x, y, z = p.T
    return (
        0.47 * sin(85 * x + 29 * y + 31 * z) * cos(51 * y - 49 * z)
        + 0.33 * cos(163 * z + 61 * y) * sin(120 * x - 60 * z)
        + 0.20 * cos(350 * x + 230 * y + 154 * z)
    )


def owl(style, a, p):
    c = a["COLOR_0"]
    x, y, z = p.T
    if style == "owl_body":
        r = np.hypot((abs(x) - 0.078) * 0.9, y - 0.75)
        mask = ramp(z, 0.08, 0.15) * ramp(y, 0.57, 0.65)
        # Work relative to the eyes after the wing sweep and height refit.
        ring = bell(r, 0.086, 0.016)
        mix(
            c,
            color(0.58 + 0.18 * sin(140 * y + 30 * abs(x)), [0.66, 0.47, 0.29]),
            mask * bell(r, 0.065, 0.046),
        )
        c *= (1 - 0.81 * mask * ring)[:, None]
        c *= (1 - 0.65 * mask * bell(r, 0.036, 0.009))[:, None]
        c *= (1 - 0.44 * bell(y, 0.23, 0.12))[:, None]
    if style == "eyes":
        forward = a["NORMAL"][:, 2]
        c[:] = [0.009, 0.004, 0.002]
        mix(c, [0.25, 0.086, 0.009], bell(forward, 0.62, 0.18))
    if style in ("beak", "talons"):
        c *= 0.14
    if style == "wing_feathers":
        # The primary, secondary and covert vanes are separate double grids.
        offset = 0
        for i, rows in enumerate([14, 12] * 8 + [14] * 7):
            count = rows * 7 * 2
            j = np.arange(count)
            along = ((j // 7) % rows) / (rows - 1)
            across = abs(j % 7 - 3) / 3
            bars = sin(2 * pi * (along * (2.5 if rows == 14 else 1.65) + 0.12 * across + 0.11 * i))
            shade = (
                (0.62 + 0.42 * bars + 0.09 * cos(i * 4.4))
                * (1 - 0.64 * across**4)
                * (1 - 0.21 * along)
            )
            base = [0.31, 0.255, 0.197] if rows == 14 else [0.24, 0.156, 0.085]
            blend = color(shade, base)
            c[offset : offset + count] = c[offset : offset + count] * 0.11 + blend * 0.89
            offset += count
        assert offset == len(c)
    if style == "wing_coverts":
        c *= 1.33


def reptiles(model, prim, a, mat, p, style, kind, cache):
    x, y, z = p.T
    c = a["COLOR_0"]
    n = a["NORMAL"]
    pbr = mat["pbrMetallicRoughness"]
    if style == "serpent_body" or style.startswith("neck_"):
        sea = kind == "giant_sea_serpent"
        uv = a["TEXCOORD_0"]
        mid = abs(uv[:, 0] / (4.5 if sea else 3.5) - 0.5)
        pale = ramp(mid, 0.185, 0.115)
        # Dark transitional border at the flanks, a broad run of light scutes.
        pigment = [0.052, 0.128, 0.145] if sea else [0.086, 0.108, 0.073]
        tint = 0.86 + 0.19 * sin(uv[:, 1] * 3.1) + 0.14 * relief(p)
        mix(c, color(tint, pigment), 0.64 * (1 - pale))
        mix(
            c,
            color(1 + 0.12 * relief(p), [0.256, 0.224, 0.152] if sea else [0.208, 0.20, 0.153]),
            0.75 * pale,
        )
        c *= (0.86 + 0.25 * n[:, 1] - 0.37 * bell(mid, 0.14, 0.026))[:, None]
        scales(model, prim, a, mat, "coil" if sea else "throat", cache)
    elif style.endswith("_scales"):
        c *= (0.86 + 0.31 * n[:, 1] + 0.17 * relief(p))[:, None]
        if style == "head_scales":
            c *= 1.3
        if style == "dragon_scales":
            chest = (
                bell(x, 0, 0.165)
                * bell(z, 0.36, 0.19)
                * bell(y, 0.434, 0.25)
                * ramp(n[:, 2], -0.3, 0.5)
            )
            mix(c, [0.22, 0.175, 0.113], chest * 0.88)
        scales(model, prim, a, mat, "hide", cache)
    elif style == "shell":
        # Deep outlines between the six-by-six staggered plates of the dome.
        u, v = (a["TEXCOORD_0"] * 6).T
        candidates = []
        for i in [-1, 0, 1]:
            row = np.round(v) + i
            du = (u + 0.5 * (row % 2) + 0.5) % 1 - 0.5
            candidates.extend([np.hypot(du, v - row), np.hypot(1 - abs(du), v - row)])
        d0, d1 = np.sort(candidates, axis=0)[:2]
        gap = d1 - d0
        c *= color(
            0.72
            - 0.56 * bell(gap, 0, 0.061)
            + 0.54 * bell(gap, 0.105, 0.047)
            + 0.14 * cos(65 * d0),
            [0.88, 0.97, 1.08],
        )
        c *= (1 + 0.8 * bell(y, 0.431, 0.039))[:, None]
        mat["normalTexture"]["scale"] = 1.18
        pbr["roughnessFactor"] = 0.67
    elif style == "eyes":
        # Recess the amber eye in a dark perimeter with a vertical pupil.
        nx, ny, nz = n.T
        c *= color(
            0.012
            + 0.52 * ramp(nz + 0.44 * abs(nx), 0.44, 1.0) * ramp(abs(nx) - 0.35 * nz, 0.05, 0.35),
            [1, 0.74, 0.5],
        )
        pbr["roughnessFactor"] = 0.25
    elif style == "wing_membrane":
        c *= [1.26, 1.02, 0.92]
        pbr["roughnessFactor"] = 0.83
    elif style in ("horns", "dorsal_fin"):
        c *= color(0.77 + 0.96 * ramp(n[:, 1], -0.45, 0.8) + 0.22 * relief(p), [1.13, 1.06, 1.04])
        pbr["roughnessFactor"] = 0.62
    elif style == "barnacles":
        c *= 1.95


def creatures(kind, a, p, style, index):
    c = a["COLOR_0"]
    x, y, z = p.T
    nx, ny, nz = a["NORMAL"].T
    grain = relief(p)
    hair = style.startswith("fur")
    coat = style in ("coat", "mask", "chin", "ear", "tail") or hair
    if kind == "otherworldly_steed":
        if style in ("hoof", "leather", "saddle_pad"):
            c *= [0.44, 0.50, 0.53]
        if style == "steel":
            c *= color(1.28 + 0.21 * grain + 0.31 * ny, [0.99, 1.0, 1.02])
            if index == 17:
                c *= 1.63
        if style == "bronze_trim":
            c *= 1.42
        if style in ("coat", "head_coat"):
            dapples = bell(
                sin(72 * x + 24 * y) * cos(92 * y + 4 * sin(27 * z)) + sin(88 * z + 30 * y),
                1.02,
                0.47,
            )
            c *= color(
                (0.15 + 0.61 * ramp(y, 0.15, 0.57)) * (0.88 + 0.84 * dapples), [0.91, 0.99, 1.06]
            )
    elif kind == "rat_swarm":
        if hair or style == "coat":
            rat = int(style.split("_")[1]) if hair else (index - 1) // 7
            c *= color(
                (0.66 + 0.22 * cos(3.8 * rat) + 0.20 * grain) * (0.94 + 0.55 * ny),
                [1.07, 0.95, 0.93],
            )
            if hair:
                c[2::3] *= 1.36
        if style in ("core", "tail", "paw"):
            c *= 0.54
        if style in ("ear", "nose"):
            c *= [1.12, 0.8, 0.71]
    elif kind == "wild_shape_rat":
        if style in ("paw", "ear", "nose"):
            c *= [0.67, 0.51, 0.49]
        if style == "tail":
            c *= color(0.48 + 0.09 * sin(108 * a["TEXCOORD_0"][:, 0]), [1, 0.84, 0.83])
        if style == "whiskers":
            c *= 0.24
        if style in ("coat", "mask", "chin") or hair:
            c *= color(
                (0.73 - 0.41 * bell(x, 0, 0.15) * ramp(y, 0.41, 0.88) + 0.18 * grain),
                [0.88, 0.98, 1.21],
            )
            if hair:
                c[2::3] *= 1.27
    elif kind == "wild_shape_black_bear":
        if coat:
            lock = 0.98 + 0.32 * sin(88 * z + 5 * sin(9 * y) + 34 * x) + 0.38 * grain
            snout = ramp(z, 0.61, 0.8) * ramp(y, 0.83, 0.68)
            c *= color(lock * (0.9 + 0.3 * ny), [0.92, 1.07, 1.24])
            mix(c, color(0.85 + 0.26 * grain, [0.094, 0.056, 0.035]), snout * 0.63)
            if hair and index in (18, 19):
                # The root edge stays in place. Extend the guard hair along its comb.
                v = a["POSITION"].reshape(-1, 3, 3)
                extension = 0.74 * ramp(y[2::3], 0.15, 0.42) * ramp(y[2::3], 1, 0.82)
                v[:, 2] += (v[:, 2] - v[:, :2].mean(1)) * extension[:, None]
                c[2::3] *= 1.46
        if style == "claw":
            c *= 0.27
        if style == "iris":
            c *= 3.1
    elif kind.endswith("brindle") and coat:
        # Keep local hair variation but use coherent brindling down the ribs.
        phase = (
            54 * z + 19 * y + 3.1 * sin(8 * y + 5 * z) + 1.2 * sin(21 * z + 5 * x) + 0.62 * grain
        )
        dark = ramp(sin(phase) + 0.35 * sin(phase * 2.7), -0.48, 0.55)
        shaft = 0.93 + 0.26 * ny + 0.24 * grain
        banded = color(shaft * (1 - 0.77 * dark), [0.070, 0.036, 0.016])
        torso = ramp(z, 0.63, 0.24) * ramp(y, 0.21, 0.56)
        mix(c, banded, 0.84 * torso)
        c *= color(
            0.84 - 0.50 * ramp(z, 0.70, 0.9) - 0.23 * bell(x, 0, 0.06) * torso, [1.0, 1.0, 1.1]
        )
    elif kind.endswith("lean") and coat:
        ribs = bell(z, 0.095, 0.24) * bell(y, 0.62, 0.18) * ramp(abs(x), 0.055, 0.13)
        tone = 0.70 + 0.1 * ny + 0.10 * grain
        tone *= 1 + ribs * (0.59 * cos(81 * z + 14 * y + 4 * sin(6 * y)) - 0.17)
        tone *= 1 - 0.54 * ramp(z, 0.78, 1.02) - 0.28 * ramp(y, 0.57, 0.22)
        c *= color(tone, [1.0, 0.945, 0.84])


def finish(model, kind, height):
    detail = Detail()
    cache = {}
    for prim in model.primitives:
        idx = prim["material"]
        mat = model.doc["materials"][idx]
        style = mat["name"].rsplit("_", 1)[0]
        a = model.mesh(prim)
        p = a["POSITION"] / height
        x, y, z = p.T
        n = a["NORMAL"]
        c = a["COLOR_0"]
        pbr = mat["pbrMetallicRoughness"]
        if kind in ("hydra", "draconic_spirit", "dragon_turtle", "giant_sea_serpent"):
            reptiles(model, prim, a, mat, p, style, kind, cache)
        elif kind == "familiar_owl":
            owl(style, a, p)
        elif kind in ("black_pudding", "ochre_jelly"):
            tar = kind == "black_pudding"
            f = flow(x, y, z)
            stripe = bell(f, 0.68, 0.26) + 0.45 * bell(f, -0.74, 0.19)
            edge = ramp(n[:, 1], 0.2, 0.95)
            c *= color(
                0.48 + 0.53 * edge + 0.41 * stripe, [0.87, 0.93, 1.0] if tar else [1, 0.92, 0.62]
            )
            c += color(
                (edge + 0.25) * stripe, [0.033, 0.043, 0.053] if tar else [0.19, 0.105, 0.008]
            )
            pbr.update(roughnessFactor=0.205 if tar else 0.24, metallicFactor=0.14 if tar else 0.04)
            mat["normalTexture"]["scale"] = 0.68
            detail.clusters(a, height, style)
        elif kind == "giant_spider_natural":
            if style in ("body_fur", "legs_fur", "bristles"):
                mix(c, color(0.9 + 0.42 * relief(p), [0.065, 0.044, 0.032]), np.full(len(c), 0.41))
                c *= color(0.8 + 0.55 * relief(p) + 0.15 * n[:, 1], [1, 0.93, 1.01])
                pbr["roughnessFactor"] = 0.94
            if style == "legs_fur" and idx >= 6:
                detail.clusters(
                    a, height, "bristles", triangles=model.array(prim["indices"]).reshape(-1, 3)
                )
        elif kind in ("giant_crab", "reef_crab_matriarch"):
            reef = kind == "reef_crab_matriarch"
            band = bell(y, 0.57 if reef else 0.69, 0.04)
            stain = relief(p * (1.8 if reef else 1.1))
            crust = ramp(stain, 0.22, 0.58)
            if style in ("carapace", "claws", "legs"):
                c *= color((0.75 + 0.48 * stain + 0.2 * n[:, 1]), [0.95, 1.05, 1.14])
                mix(
                    c,
                    [0.133, 0.043, 0.023],
                    (0.51 * band if style == "carapace" else 0.2) * ramp(stain, -0.6, 0.24),
                )
                mix(c, [0.218, 0.182, 0.123], crust * 0.53)
                pbr["roughnessFactor"] = 0.60
                if style == "claws":
                    if reef:
                        tip = ramp(y, 0.82, 0.99) if x.mean() < 0 else ramp(x, 0.13, 0.02)
                    else:
                        tip = ramp(abs(x), 0.37, 0.19)
                    c *= (1 - tip * 0.83)[:, None]
                if idx == 0 or (style == "claws" and len(x) > 3000):
                    detail.clusters(a, height, style, reef)
            if style == "barnacles":
                c *= 2.15
            if style == "kelp":
                c *= [0.64, 0.92, 0.52]
        else:
            creatures(kind, a, p, style, idx)
            if kind == "otherworldly_steed" and style == "steel":
                pbr.update(roughnessFactor=0.48, metallicFactor=0.60)
        np.clip(c, 0, 1, out=c)
    detail.store(model, kind)
