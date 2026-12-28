"""Second set. Hollowbeck memorials and remnants of the Strangeholms keep."""
import numpy as np
from craft import UP, TAU, rgb, radial
from masonry import arch, emblem, voussoir


def wheel_headstone(p):
    # A stone wheel with four open quadrants and a carved sun on each face.
    p.block([0, 0, .08], [.98, .58, .20], "747369", wear=.018)
    p.block([0, 0, .22], [.74, .41, .12], "a09a89")
    p.hull([[x*w, y*d, z] for x in [-1, 1] for y in [-1, 1]
            for w, d, z in [(.29, .16, .26), (.14, .11, .86)]], "888980")
    centre = UP*1.07
    for j in range(32):
        voussoir(p, centre, .315, .444, j*TAU/32, (j+1)*TAU/32, .195, "999b90")
    for a in range(4):
        d = radial(a*TAU/4)[[0, 2, 1]]
        p.block(centre+d*.22, [.51, .233, .142], "afa991", angles=(0, a*TAU/4, 0))
    p.bead(centre, [.183, .133, .183], "61655d", "stone", 10)
    for s in [-1, 1]:
        emblem(p, 0, .136*s, 1.07, .13, "d1bf93")
        p.ring(centre+[0, s*.098, 0], .38, .016, "777565", "stone", True)
        for z in [.38, .47, .56]:
            p.block([0, (.186-.078*z)*s, z], [.47-.35*z, .019, .025], "45483f", wear=.002)
    p.scatter(.49, .31, colour="818273")


def reliquary_shelves(p):
    # Recessed bays with arched crowns. Two open shelves, bronze coffers and seals.
    p.block([0, .28, .83], [2.28, .14, 1.68], "56514d", wear=.012)
    for z in [.11, .78, 1.94]:
        p.block([0, 0, z], [2.48, .82, .15 if z > .2 else .25], "988c77")
        p.block([0, -.415, z], [2.39, .061, .074], "b1a68b")
    for x in [-1.08, 0, 1.08]:
        for z in [.5, 1.1]:
            p.block([x, -.014, z], [.23, .674, .53], "877e71")
            p.block([x, -.038, z+.19], [.275, .71, .10], "ada18b")
    for x in [-.54, .54]:
        arch(p, [x, -.027, 1.34], .392, .544, .645, "a79e86", 9)
        for z in [.232, .855]:
            if x > 0 and z < .5:
                continue
            p.block([x, -.10, z+.115], [.594, .402, .23], "734933", "wood")
            p.block([x, -.10, z+.247], [.63, .435, .067], "a36c41", "wood")
            for s in [-1, 1]:
                p.block([x+s*.2, -.10, z+.142], [.045, .458, .286], "967145", "bronze")
            p.block([x, -.32, z+.164], [.112, .046, .119], "b68d4f", "bronze", angles=(0, .785, 0))
            p.bead([x, -.35, z+.164], .037, "923c28", "cloth")
    for x in [.38, .47, .63, .74]:
        h = p.rng.uniform(.09, .27)
        p.turned([x, -.18, .228], [(.04, 0), (.036, h), (.0, h-.012)], "e7d4a9", "cloth", 12)
        p.rod([[x, -.18, .221+h], [x, -.18, .251+h]], .005, "453526", "wood", 5)
    p.scatter(1.11, .45, size=.067)


def twist_pillar(p):
    # Spiral ribs, metal collars and a band of moss around the foot.
    for z, w, h in [(.09, 1.06, .23), (.26, .88, .14), (2.79, .87, .15), (2.96, 1.06, .19)]:
        p.block([0, 0, z], [w, w, h], "8a8b7b", wear=.013)
    p.turned(UP*.31, [(.41, 0), (.41, .10), (.315, .19), (.265, .22),
                      (.265, 2.18), (.38, 2.28), (.41, 2.41)], "737568")
    for z in [.475, .562, 2.43, 2.528]:
        p.ring(UP*z, .33, .044, "ad9158", "bronze")
    for j in range(8):
        line = [radial(t*3.4+j*TAU/8)*.262+UP*(.55+1.9*t) for t in np.linspace(0, 1, 35)]
        p.rod(line, .101, "abad99" if j%2 else "949787", "stone", 12)
        p.rod([v*[1.355, 1.355, 1] for v in line], .018, "6c7560", "stone")
    for j in range(22):
        pt = radial(j*2.4)*p.rng.uniform(.31, .49)
        p.rock(pt+UP*.167, [.099, .081, .045], "6c7937", count=12)
    p.scatter(.57, .55, size=.115)


def loophole_wall(p):
    # Stagger the joints around a narrow arrow slit, with a splayed recess on the inside.
    def course(left, right, row, count):
        breaks = np.linspace(left, right, count+1)
        breaks[1:-1] += p.rng.uniform(-.135, .135, count-1)
        for a, b in zip(breaks, breaks[1:]):
            p.block([(a+b)/2, 0, .306*row+.143], [b-a-.008, .61, .303],
                    rgb("959380")*p.rng.uniform(.58, 1.18), wear=.023, edge=.036)
    for row in range(9):
        left = [-1.74, -1.72, -1.42, -1.05, -.68, -.66, -.52, -.29, .12][row]
        right = [1.73, 1.69, 1.7, 1.68, 1.7, 1.66, 1.33, 1.02, .66][row]
        if 2 <= row <= 5:
            course(left, .085, row, 2 if row%2 == 0 else 1)
            course(.66, right, row, 2 if row%2 == 1 else 1)
            for s in [-1, 1]:
                p.hull([[.371+s*x, y, .306*row+z] for z in [.005, .297]
                        for x, y in [(.28, -.30), (.082, -.30), (.26, .3), (.29, .3)]], "b0ac95")
        else:
            course(left, right, row, [5, 6, 0, 0, 0, 0, 3, 2, 1][row])
    p.block([.37, -.31, 1.984], [.843, .145, .268], "b8ac92", wear=.016)
    emblem(p, .37, -.384, 1.98, .114, "716a59")
    for j in range(20):
        d = radial(j*2.4)
        p.rock(d*[1.55, .51, 0]+UP*.087, [.26, .18, .170], "797b66")
    for j in range(8):
        x = p.rng.uniform(-.96, -.31)
        z = 1.39+x*.55
        line = [np.array([x+.065*np.sin(9*t+j), -.327, z*(1-t)]) for t in np.linspace(0, 1, 15)]
        p.rod(line, .012, "4d582a", "wood", 5)
        for q, pt in enumerate(line):
            p.bead(pt+[.048*(-1)**q, -.013, 0], [.062, .021, .049],
                   p.rng.choice(["708437", "748e45", "586c34"]), "cloth", 3)
    p.scatter(1.82, .67, 55, size=.172)
