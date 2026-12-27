"""Animal silhouettes and landmarks, in hundredths of the previous bind height."""

import numpy as np
from numpy import sin, cos
from sculpt import bell, ramp

HORSE = "otherworldly_steed"
BEAR = "wild_shape_black_bear"
BRINDLE = "scavenger_dog_brindle"
LEAN = "scavenger_dog_lean"
ANIMALS = (HORSE, BRINDLE, LEAN, BEAR)


def legs(x, y, z, *, front, rear, wide, upper, paw, height, reach):
    """Expand around the shank, not the animal's centreline. Plant the toes forward."""
    a = abs(x)
    s = np.sign(x)
    fore = ramp(z, -12, 14)
    width = rear + (front - rear) * fore
    foot = ramp(y, height + 5, height * 0.38)
    leg = ramp(y, upper, 15) * ramp(a, 1, 7)
    dx = (a - width) * (wide * leg + (paw - wide) * foot)
    dy = y * foot * 0.18
    dz = (z - (reach[1] + fore * (reach[0] - reach[1]))) * (wide * leg + (0.18 - wide) * foot)
    return s * dx, dy, dz


def horse(x, y, z):
    a, s = abs(x), np.sign(x)
    dx, dy, dz = legs(
        x, y, z, front=9.5, rear=9.8, wide=0.23, upper=42, paw=0.32, height=7, reach=(24, -37)
    )
    # Fill the pastern, the upper forearm and the tendons above the hock.
    limb = ramp(abs(z), 9, 22) * ramp(-z, 54, 45)
    muscle = 0.095 * bell(y, 35, 9) * ramp(a, 1, 6) * limb
    dx *= limb
    dz *= limb
    dx += s * (a - 10) * muscle
    dz += (z - np.where(z > 0, 24, -33)) * muscle
    # Tuck the hock under the thigh instead of pushing it out behind the horse.
    dz -= ramp(-z, 14, 30) * ramp(y, 49, 18) * 1.1
    dz += bell(y, 25, 11) * ramp(-z, 27, 42) * 3.2
    dz -= 5.2 * bell(y, 37, 8) * bell(z, -26, 13)
    dz += 1.4 * bell(y, 18, 8) * ramp(z, 8, 18)
    pastern = bell(y, 6.4, 3.2) * limb
    dx += s * (a - 9.6) * 0.44 * pastern
    dz += ((z - np.where(z > 0, 22, -39)) * 0.21 + 0.92) * pastern
    dx += s * ramp(y, 58, 24) * ramp(a, 2, 8) * 0.75
    # More barrel below the saddle. The point of the breastplate dips centrally.
    barrel = bell(z, 0, 23) * bell(y, 42, 13)
    point = bell(x, 0, 9) * bell(z, 40, 6) * bell(y, 46, 10)
    dy -= 5.2 * barrel + 3.6 * point
    dx += x * (0.061 * bell(y, 52, 18) + 0.065 * bell(y, 60, 17) * bell(z, -32, 15))
    # A long descending topline from the poll. Slide the whole bridle and
    # mandible with the head, keeping air between the throat and the reins.
    high = ramp(y, 60, 92)
    head = ramp(z, 35, 48) * ramp(y, 46, 60)
    mane = ramp(z, 11, 40) * high
    chin = ramp(z, 39, 51) * ramp(y, 43, 61)
    dz += 10.8 * mane + (1 - mane) * (7.8 * head + 3.7 * chin)
    dz += 4.5 * ramp(z, 41, 58) + z * 0.041
    dy -= high * (4.4 * ramp(z, 4, 27) + 4.2 * ramp(z, 29, 42))
    dy -= (1 - high) * (7.0 * head + 2.2 * chin)
    dy -= 2.2 * ramp(y, 50, 79) * bell(z, -1, 13)
    # Flare the muzzle, expose the cheek and preserve the narrow bridge.
    muzzle = bell(y, 61, 4.6) * ramp(z, 44, 51)
    dx += x * (0.20 * head + 0.15 * bell(y, 79, 6) * head + 0.23 * muzzle)
    dz += (z - 54) * 0.21 * muzzle
    dy += (y - 62) * 0.19 * muzzle
    # A slight sweep at the end of the tail.
    tail = ramp(-z, 52, 61)
    dx += x * 0.42 * tail + tail * (2.5 * sin(y * 0.13) - 2)
    return np.column_stack((x + dx, y + dy, z + dz))


def bear(x, y, z):
    a, s = abs(x), np.sign(x)
    dx, dy, dz = legs(
        x, y, z, front=17, rear=17, wide=0.16, upper=45, paw=0.32, height=9, reach=(31, -31)
    )
    shoulder = bell(z, 28, 17)
    hip = bell(z, -32, 20)
    middle = bell(z, -3, 21)
    # Keep a visible saddle between the shoulder blades and the round rump.
    dy += ramp(y, 56, 94) * (4.4 * hip - 2.8 * middle - 0.7 * shoulder)
    dy -= 5.7 * bell(y, 38, 13) * middle
    dx += x * (0.06 * shoulder * bell(y, 48, 18) + 0.075 * hip * bell(y, 52, 22))
    # Round out the forearm and sink the nose well below the shoulders.
    dx += s * (a - 16) * 0.25 * bell(y, 30, 12) * ramp(z, 9, 23)
    dz += (z - 28) * 0.24 * bell(y, 31, 15) * ramp(z, 10, 20)
    head = ramp(z, 31, 57) * ramp(y, 24, 55)
    cheek = bell(z, 54, 10) * bell(y, 67, 16)
    dx += x * (0.20 * cheek + 0.06 * head)
    dy -= head * (7.7 + 3.6 * ramp(z, 61, 75))
    dz += 3.4 * head + 1.0 * ramp(z, 63, 76)
    # Shorten the projecting foreclaws and set the hind paws further under the rump.
    dz -= ramp(z, 39, 48) * ramp(y, 9, 3) * 2.7
    dy += 1.0 * ramp(y, 10, 0) * ramp(z, 24, 39)
    # Leave a broad pad at the ground, with a continuous column behind it.
    paw = ramp(y, 19, 6)
    dx += s * (a - 17) * 0.09 * paw
    dz += (z - np.where(z > 0, 32, -32)) * 0.18 * paw
    dx += s * (a - 17) * 0.29 * bell(y, 16, 8) * ramp(-z, 12, 25)
    dz += (z + 32) * 0.26 * bell(y, 19, 11) * ramp(-z, 12, 23)
    dz += 3.2 * ramp(-z, 21, 36) * bell(y, 16, 8)
    dz -= 3.0 * ramp(-z, 11, 21) * bell(y, 28, 8)
    dz -= 5.5 * ramp(y, 41, 11) * ramp(-z, 6, 23)
    dx += 1.9 * s * ramp(a, 3, 13) * ramp(y, 40, 9)
    return np.column_stack((x + dx, y + dy, z + dz))


def dog(x, y, z, heavy):
    a, s = abs(x), np.sign(x)
    dx, dy, dz = legs(
        x,
        y,
        z,
        front=14 if heavy else 12,
        rear=14 if heavy else 12,
        wide=0.09 if heavy else 0.15,
        upper=45,
        paw=0.25 if heavy else 0.32,
        height=8,
        reach=(40, -44) if heavy else (44, -54),
    )
    # The upper legs support the mass. Draw the hocks back, then almost
    # vertically down to the metatarsals instead of zig-zagging forwards.
    back = ramp(-z, 3, 27) * ramp(-z, 74 if heavy else 83, 57 if heavy else 66)
    dz -= (6 if heavy else 7) * back * ramp(y, 31, 7)
    dz -= (4 if heavy else 6) * back * bell(y, 47, 12)
    dz -= 4.3 * ramp(y, 43, 11) * ramp(z, 12, 30)
    dz += (3.6 if heavy else 2.9) * s * ramp(y, 40, 10)
    dx += (1.3 if heavy else 0.7) * s * ramp(a, 2, 10) * ramp(y, 50, 12)
    skull = ramp(z, 46 if heavy else 51, 71 if heavy else 77)
    throat = bell(z, 51 if heavy else 58, 15) * bell(y, 62, 18)
    flank = bell(z, -12 if heavy else -20, 20)
    shoulder = bell(z, 32 if heavy else 38, 11)
    rib = bell(z, 9, 22) * bell(y, 65, 21)
    # Both dogs get a true rib cage with an oblique costal arch, a shoulder
    # blade behind the elbow and a visible dip in front of the hip.
    costal = 1.03 * z + 0.32 * y + 0.004 * (y - 62) ** 2
    fold = cos(costal)
    dx += x * (0.054 if heavy else 0.155) * shoulder * bell(y, 72, 21)
    dx += s * (0.33 if heavy else 0.84) * rib * fold * ramp(a, 4, 10)
    dx += x * (0.09 if heavy else 0.315) * flank * bell(y, 72, 22)
    dx += s * bell(y, 84, 5) * bell(z, -39 if heavy else -48, 7) * ramp(a, 4, 11) * 1.6
    dy -= (1.4 if heavy else 10) * flank * bell(y, 58 if heavy else 67, 18)
    dy -= (1.6 if heavy else 4.0) * rib
    dy -= (2 if heavy else 7.3) * ramp(y, 42, 87) * ramp(z, 57, 23)
    dy += (3.6 if heavy else 2.2) * bell(z, -36 if heavy else -43, 15) * ramp(y, 67, 90)
    dy -= (3.1 if heavy else 1.3) * throat
    # A wide, folded brow over a deep muzzle on the brindle. More angular
    # temples, finer stop and a longer wedge along the nose on the lean dog.
    if heavy:
        cheek = bell(z, 74, 11) * bell(y, 73, 11)
        dx += x * (0.085 * skull + 0.105 * cheek - 0.095 * throat)
        dy -= (5.0 + 1.8 * ramp(z, 79, 99)) * skull
        dy -= 2.9 * bell(z, 88, 7) * bell(y, 64, 5)
        dy -= 4 * ramp(y, 75, 97) * bell(z, 53, 24)
        dz += 5.4 * ramp(z, 81, 98) - 3.6 * skull
        dx -= x * 0.105 * bell(z, 30, 25) * ramp(y, 38, 61)
    else:
        dx += x * (0.118 * skull + 0.088 * throat + 0.046 * bell(z, 100, 14))
        dy += 2.3 * skull - 2.2 * ramp(z, 94, 116)
        dy -= 2.9 * bell(z, 108, 8) * bell(y, 71, 6)
        dz -= 7 * skull + 3.8 * ramp(z, 91, 116)
        dz -= 0.058 * z
    # Raise and gently hook the tip instead of a straight dangling rod.
    tail = ramp(-z, 52 if heavy else 67, 80 if heavy else 103)
    dx += tail * (8.0 if heavy else 8.5)
    dy += (7 if heavy else 8.6) * tail**1.5
    return np.column_stack((x + dx, y + dy, z + dz))


def shape(kind, p):
    x, y, z = p.T
    if kind == HORSE:
        return horse(x, y, z)
    if kind == BEAR:
        return bear(x, y, z)
    return dog(x, y, z, kind == BRINDLE)
