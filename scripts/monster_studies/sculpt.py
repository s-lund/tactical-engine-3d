"""Sculpt in fractions of the card height. +Z points out of the face."""

import numpy as np
from numpy import exp, sin, cos, pi


def ramp(v, low, high):
    t = np.clip((v - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def bell(v, center, width):
    return exp(-(((v - center) / width) ** 2))


def flow(x, y, z):
    # Three scales of folds, pulled up the back and over the crest.
    return (
        sin(56 * x + 5 * sin(y * 5) + 10 * z)
        + 0.56 * cos(z * 46 + y * 12 + x * 35)
        + 0.35 * sin(118 * x - 12 * z + 4 * sin(7 * y))
    )


def reshape(kind, p):
    x, y, z = p.T
    a = abs(x)
    X, Y, Z = x, y, z
    if kind in ("black_pudding", "ochre_jelly"):
        tar = kind == "black_pudding"
        # Narrow the skirts, undercut the lip and let the upper wave break off-axis.
        crest = ramp(y, 0.54, 0.93)
        fold = flow(x, y, z) * 0.043 * ramp(y, 0, 0.14)
        X = x * ((0.73 if tar else 0.79) + 0.32 * crest + 0.1 * bell(y, 0.46, 0.13) + fold)
        X = X + (0.095 if tar else 0.055) * crest - 0.05 * bell(y, 0.42, 0.18)
        Z = z * (0.72 + 0.26 * crest + fold) - 0.11 * bell(y, 0.59, 0.22) + crest * 0.045
        Y = y + y * (1 - y) * (0.031 * flow(z, y, x) + 0.095 * cos(5 * x + 3 * z))
        if tar:
            Y = Y + 0.075 * bell(y, 0.39, 0.2) * ramp(a, 0.13, 0.42)
        else:
            # Broaden the roots of the two amber pseudopods.
            X = X * (1 + 0.11 * bell(y, 0.19, 0.1) * ramp(z, 0, 0.45))
    elif kind == "draconic_spirit":
        # Sweep the outer wing fingers back towards the tail, open the chest.
        wing = ramp(y, 0.36, 0.78) * ramp(a, 0.13, 0.37)
        X = x * (1 - 0.23 * wing + 0.1 * bell(z, 0.24, 0.25) * bell(y, 0.39, 0.19))
        Z = z - 0.14 * wing + 0.05 * ramp(z, 0.23, 0.55)
        Y = y - 0.07 * ramp(-z, 0.31, 0.59) * ramp(y, 0.4, 0.7) + 0.04 * ramp(z, 0.19, 0.45)
    elif kind == "dragon_turtle":
        shelf = bell(y, 0.43, 0.13) * ramp(np.hypot(x, z + 0.075), 0.32, 0.52)
        X = x * (1 + 0.19 * shelf + 0.055 * ramp(y, 0.45, 0.74) + 0.12 * ramp(z, 0.52, 0.79))
        Z = z * (1 + 0.09 * shelf) - 0.13 * ramp(z, 0.35, 0.98)
        Y = y - 0.065 * ramp(z, 0.44, 0.88)
    elif kind == "familiar_owl":
        # Turn the flat wing fans back in depth, tuck the dangling legs.
        span = ramp(a, 0.10, 0.9)
        Z = z - 0.13 * span + 0.65 * (y - 0.66) * ramp(a, 0.1, 0.41)
        X = x * (1 - 0.14 * span + 0.065 * ramp(z, 0.05, 0.17))
        Y = y + 0.091 * ramp(0.28 - y, 0, 0.18) * ramp(z, -0.1, 0.07) - 0.16 * span
    elif kind == "giant_crab":
        # Thinner domed shield, less space between the forward claws.
        X = x * (1 + 0.14 * bell(y, 0.69, 0.085) * ramp(a, 0.38, 0.68) - 0.13 * ramp(z, 0.4, 0.88))
        Z = z * (1 - 0.17 * ramp(z, 0.28, 1.14) + 0.08 * bell(y, 0.71, 0.13))
        Y = y + 0.052 * ramp(z, 0.54, 0.88)
    elif kind == "giant_sea_serpent":
        # Ground coils continue past the neck bend. Pull the chin out of the chest.
        base = ramp(y, 0.46, 0.08)
        X = x * (1 + 0.37 * base + 0.17 * bell(y, 0.7, 0.21))
        Z = z * (1 + 0.25 * base) + 0.052 * ramp(z, 0.09, 0.33) * ramp(y, 0.35, 0.6)
        Y = y + 0.04 * ramp(z, 0.09, 0.32) * ramp(y, 0.35, 0.65)
    elif kind == "giant_spider_natural":
        # Splay the distal legs and draw in the heavy rear abdomen.
        X = x * (1 + 0.18 * ramp(a, 0.25, 0.68) * ramp(y, 0.92, 0.19) - 0.10 * ramp(-z, 0.16, 0.51))
        Y = y - 0.11 * bell(y, 0.72, 0.24) * ramp(a, 0.29, 0.57)
        Z = z * (1 - 0.19 * ramp(-z, 0.07, 0.86)) + 0.07 * ramp(z, 0.21, 0.56)
    elif kind == "hydra":
        # Give each pair its own bow. Keep the throat roots joined.
        fan = ramp(y, 0.28, 0.59)
        X = x * (1 + fan * (0.21 + 0.085 * sin(10 * y))) + 0.036 * sin(10 * y) * fan * bell(
            x, 0, 0.13
        )
        Y = y - 0.095 * bell(y, 0.59, 0.19) * ramp(a, 0.14, 0.35)
        Z = z - 0.07 * fan + 0.07 * bell(y, 0.58, 0.21) * ramp(a, 0.1, 0.39)
    elif kind == "otherworldly_steed":
        # Arch the neck over the peytral, bring the nose down into the rein.
        head = ramp(z, 0.24, 0.51) * ramp(y, 0.53, 0.74)
        X = x * (1 + 0.095 * bell(z, 0.24, 0.21) * bell(y, 0.57, 0.23))
        Y = (
            y
            - 0.119 * head
            + 0.035 * bell(z, 0.17, 0.13) * ramp(y, 0.63, 0.95)
            - 0.051 * bell(y, 0.42, 0.25)
        )
        Z = z * 1.13 - 0.028 * head - 0.04 * ramp(-z, 0.42, 0.55)
    elif kind == "rat_swarm":
        # Taper the stack towards the crown and break its radial symmetry.
        theta = np.arctan2(z, x)
        r = 1 - 0.16 * y + 0.044 * sin(theta * 5 + 6 * y) * ramp(np.hypot(x, z), 0.14, 0.6)
        X, Z = x * r, z * r
        Y = y + 0.27 * y * (1 - y)
    elif kind == "reef_crab_matriarch":
        # Raise and flare the shell skirt. The crusher is on the animal's right.
        flange = bell(y, 0.5, 0.102) * ramp(np.hypot(x, z), 0.21, 0.38)
        X = x * (1 + 0.175 * flange + 0.092 * ramp(-x, 0.28, 0.5) * ramp(z, 0.02, 0.22))
        Z = z * (1 + 0.09 * flange) + 0.10 * ramp(-x, 0.28, 0.5) * ramp(y, 0.4, 0.73)
        Y = y + 0.071 * bell(y, 0.45, 0.26)
    elif kind.startswith("scavenger_dog"):
        heavy = kind.endswith("brindle")
        shoulder = bell(z, 0.31, 0.22) * bell(y, 0.63, 0.25)
        waist = bell(z, -0.15, 0.18) * bell(y, 0.63, 0.22)
        head = ramp(z, 0.39, 0.83) * ramp(y, 0.37, 0.71)
        X = x * (1 + (0.145 if heavy else 0.08) * shoulder - (0.065 if heavy else 0.14) * waist)
        Y = y + (0.023 if heavy else 0.057) * waist - (0.093 if heavy else 0.085) * head
        Z = z - (0.032 if heavy else 0.083) * head
        if heavy:
            X = X * (1 + 0.075 * ramp(z, 0.71, 0.95))
    elif kind == "wild_shape_black_bear":
        # High shoulders, sloping rump, heavier forelegs and a lowered muzzle.
        X = x * (1 + 0.135 * bell(z, 0.305, 0.24) * bell(y, 0.56, 0.41))
        Y = (
            y
            + 0.059 * bell(z, 0.25, 0.22) * ramp(y, 0.4, 0.91)
            - 0.092 * ramp(z, 0.37, 0.76)
            - 0.044 * ramp(-z, 0.22, 0.59) * y
        )
        Z = z * 0.965
    elif kind == "wild_shape_rat":
        cheeks = ramp(z, 0.36, 0.64)
        X = x * (1 + 0.12 * cheeks - 0.095 * ramp(-z, 0.07, 0.54))
        Y = y - 0.123 * cheeks * ramp(y, 0.06, 0.36)
        Z = z + 0.055 * cheeks
    else:
        raise KeyError(kind)
    return np.column_stack((X, Y, Z))


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-10)


def sculpt(kind, position, normal, tangent, field=reshape):
    # Transport the original smooth normals, including the normals on fur cards.
    delta = np.eye(3) * 0.0001
    jac = np.stack(
        [(field(kind, position + d) - field(kind, position - d)) / 0.0002 for d in delta],
        axis=2,
    )
    if tangent is not None:
        tangent[:, :3] = unit(np.einsum("ijk,ik->ij", jac, tangent[:, :3]))
    cof = np.cross(jac[:, :, [1, 2, 0]], jac[:, :, [2, 0, 1]], axis=1)
    normal[:] = unit(np.einsum("ijk,ik->ij", cof, normal))
    return field(kind, position)
