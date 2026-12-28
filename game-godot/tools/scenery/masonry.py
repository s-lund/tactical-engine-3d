"""Hollowbeck, keep ruins and the pillars of Blackmarsh."""
import numpy as np
from craft import UP, TAU, radial, rgb


def voussoir(p, centre, inner, outer, a, b, depth, colour):
    """Individual wedge of a vault, with an open centre unless inner is zero."""
    rim = [radial(t)[[0, 2, 1]] * r for t, r in [(a, outer), (b, outer), (b, inner), (a, inner)]]
    if not inner:
        rim.pop()
    v = np.array(rim) + centre
    offset = np.array([0, depth / 2, 0])
    p.face("stone", v-offset, colour)
    p.face("stone", v[::-1]+offset, colour)
    for x, y in zip(v, np.roll(v, -1, axis=0)):
        p.face("stone", [x-offset, x+offset, y+offset, y-offset], colour)


def arch(p, centre, inner, outer, depth, colour, pieces=11):
    for i in range(pieces):
        a = np.pi / pieces
        key = i == pieces // 2
        voussoir(p, centre, inner - .055*key, outer + .06*key, i*a+.004, (i+1)*a-.004,
                  depth + .07*key, rgb(colour) * p.rng.uniform(.72, 1.18))


def emblem(p, x, y, z, radius, colour):
    p.ring([x, y, z], radius, .012, colour, "stone", True)
    for i in range(8):
        d = radial(i*TAU/8)[[0, 2, 1]]
        o = np.array([x, y, z])
        p.rod([o, o + d*radius*.38, o + d*radius*.88], [.012, .023, .004], colour, "stone")


def headstone(p, i):
    stone = ["a8a598", "888d90", "958c76"][i]
    p.block([0, 0, .065], [.93, .53, .16], "726f62", wear=.014)
    p.block([0, 0, .17], [.78, .40, .10], stone)
    if i == 0:
        p.block([0, 0, .57], [.67, .22, .76], stone)
        for j in range(24):
            voussoir(p, [0, 0, .93], 0, .333, j*np.pi/24, (j+1)*np.pi/24, .22, stone)
        emblem(p, 0, -.116, .96, .184, "6c6d62")
        for x in [-.28, .28]:
            p.block([x, -.115, .59], [.04, .035, .66], "bcb7a4")
    elif i == 1:
        p.block([0, 0, .56], [.56, .34, .70], stone)
        p.block([0, 0, .94], [.68, .43, .12], "afa890")
        p.hull([[x*r, y*r, z] for x in [-1, 1] for y in [-1, 1]
                for r, z in [(.21, 1.), (.115, 1.48), (.012, 1.66)]], stone)
        p.block([0, -.178, .60], [.416, .04, .46], "646568")
        emblem(p, 0, -.20, .698, .078, "c4bd9f")
    else:
        # Fracture through one shoulder and a matching fragment at the foot.
        p.hull([[x, y, z] for y in [-.125, .125] for x, z in
                [(-.32, .20), (.32, .20), (.30, .67), (-.12, 1.04), (-.34, 1.05)]], stone)
        p.rod([[-.10, -.127, 1.01], [-.17, -.127, .81], [-.11, -.127, .78], [-.14, -.127, .63]],
              [.024, .012, .009, .001], "39362c", "stone")
        p.rock([.28, -.35, .065], [.23, .14, .10], stone)
    for j in range(3):
        w = [.165, .143, .095][j] * (.75 if i == 1 else 1)
        for x in [-1, 1]:
            p.block([x*w*.57, [-.112, -.20, -.127][i], .60-.065*j], [w, .014, .016],
                    "4e4b42", edge=.003, wear=.002)
    p.scatter(.46, .28, colour="696956")


def shelf(p, i):
    w = 2.12 if i == 1 else 1.84
    levels = [[.22, .78, 1.34], [.24, .89], [.23, .72, 1.21, 1.70]][i]
    for x in [-1, 1]:
        p.block([x*(w/2-.16), 0, .09], [.34, .84, .19], "70675c")
        for z, top in zip(levels, levels[1:]):
            p.block([x*(w/2-.16), .07, (z+top)/2], [.20, .59, top-z-.09], "756f68", wear=.009)
    for j, z in enumerate(levels):
        p.block([0, 0, z], [w, .78, .12], "a59b85", wear=.009)
        p.block([0, -.388, z], [w-.075, .052, .061], "7e7568", edge=.009)
        if i == 1 and j == 1:
            continue
        if i == 0:
            continue
        # Ossuary vessels. Leave some niches empty.
        if (j+i) % 2:
            for x in [-.44, .08, .39]:
                c = p.rng.choice(["936247", "8c8778", "785541"])
                p.turned([x, -.06, z+.059], [(0, 0), (.074, 0), (.122, .16), (.103, .22),
                          (.067, .24), (.067, .27), (.09, .28), (.09, .30), (0, .31)], c)
                p.ring([x, -.06, z+.23], .092, .01, "b4945d", "bronze")
    if i == 1:
        p.block([0, 0, .995], [1.94, .72, .12], "746958")
        p.block([0, 0, 1.155], [1.85, .68, .23], "968b76")
        p.block([0, 0, 1.30], [2, .78, .12], "b5a68b")
        for x in [-.72, 0, .72]:
            emblem(p, x, -.348, 1.15, .09, "665d4e")
    if i == 2:
        for x in [-.64, .64]:
            p.turned([x, 0, 1.755], [(0, 0), (.115, 0), (.095, .09), (.052, .12), (.085, .19),
                      (.08, .22), (0, .23)], "82755b")
    p.scatter(w/2, .42, 18, size=.055)


def pillar(p, i):
    if i == 0:  # Forest temple
        p.block([0, 0, .11], [1.1, 1.1, .24], "777768")
        p.turned([0, 0, 0], [(.52, .22), (.52, .34), (.40, .39), (.44, .47), (.35, .54),
                  (.30, 2.68), (.39, 2.76), (.45, 2.9), (.47, 2.95), (0, 2.95)], "9d9c89")
        for a in range(16):
            d = radial(a*TAU/16)
            p.rod([d*.346+UP*.51, d*.298+UP*2.7], [.034, .028], "a8a48e", "stone")
        p.block([0, 0, 3.03], [1.04, 1.04, .19], "918f78")
        for j in range(3):
            t = np.linspace(0, 1, 55)
            angle = j*2.1 + (4+j)*t + .21*np.sin(t*12)
            trail = [radial(a) * (.38-.055*s) + UP*(.43+s*2.34) for a, s in zip(angle, t)]
            p.rod(trail, .016, "606537", "wood")
            for n in range(55):
                # Individual lobed ivy leaves with a folded midrib.
                for side in [-1, 1]:
                    out = radial(angle[n])
                    origin = trail[n]+out*.026
                    u = radial(angle[n]+np.pi/2)
                    size = p.rng.uniform(.058, .143)
                    v = (u*side + UP*p.rng.uniform(-1.3, .32))*size
                    w = (UP*side - u*.24)*size
                    rim = [origin+v*x+w*y for x,y in [(0,0), (.04,-.29), (.51,-.47), (.46,-.20),
                                                       (1,0), (.46,.20), (.51,.47), (.04,.29)]]
                    c = p.rng.choice(["72883b", "647837", "8e9847", "4f6931"])
                    for a, b in zip(rim, rim[1:]+rim[:1]):
                        fan = [origin+v*.39+out*.022, a, b]
                        p.face("stone", fan, c)
                        p.face("stone", fan[::-1], c)
    elif i == 1:  # Socketed black stone, six metres tall
        for z, w, h in [(.16, 1.4, .34), (.42, 1.19, .18), (5.74, 1.14, .28), (5.94, 1.32, .16)]:
            p.block([0, 0, z], [w, w, h], "535459", edge=.052)
        for j in range(6):
            z = .5 + .855*j
            p.block([0, 0, z+.425], [.90, .90, .86], "43494b", edge=.082)
            for a in range(4):
                d = radial(a*np.pi/2)
                centre = d*.45 + UP*(z+.433)
                p.rod([centre, centre+d*.004], .155, "142428", "stone", 8)
                # Raised rim and shaded inner faces around each empty Viz socket.
                tangent = radial(a*np.pi/2+np.pi/2)
                rim = [tangent*np.cos(t)+UP*np.sin(t) for t in np.linspace(0, TAU, 9)]
                for l, r in zip(rim, rim[1:]):
                    at = centre + d*.095
                    p.face("stone", [at+l*.153, at+r*.153, at+r*.207, at+l*.207][::-1], "808479")
                    p.face("stone", [centre+l*.153, centre+r*.153, at+r*.153, at+l*.153][::-1], "30393b")
                    p.face("stone", [centre+l*.207, centre+r*.207, at+r*.207, at+l*.207], "585f5f")
                for side in [-1, 1]:
                    at = d*.465 + radial(a*np.pi/2+1.57)*side*.28
                    p.rod([at+UP*(z+.05), at+UP*(z+.8)], .023, "689083", "bronze")
            p.block([0, 0, z], [.955, .955, .06], "828578", edge=.016)
    else:  # Carved ash
        p.block([0, 0, .16], [.88, .88, .34], "827d71")
        p.turned([0, 0, 0], [(.35, .3), (.35, .51), (.25, .61), (.23, 2.69),
                 (.33, 2.81), (.33, 3.03), (0, 3.03)], "98603c", "wood", 12)
        for z in [.41, .56, .72, 2.56, 2.72, 2.90]:
            p.ring([0, 0, z], .35 if z in [.41, 2.90] else .285, .035, "80684a", "bronze")
        for a in range(8):
            line = [radial(a*np.pi/4 + .32*(j%2))*(.25-.003*j) + UP*(.73+.225*j) for j in range(9)]
            p.rod(line, .026, "c18e54", "wood")
        for x in [-1, 1]:
            p.timber([x*.46, 0, 2.74], [.17, .24, 1.1], angles=(0, x*.79, 0))
        p.timber([0, 0, 3.12], [1.98, .51, .27], "745136")
    p.scatter(.56, .54, 29)


# Distances from the outer corner along the two faces, in metres. The first
# stone crosses the corner on alternate faces. The other run starts a wall
# thickness in, so the two stones meet without intersecting.
KEEP_COURSES = (
    ((0, .92, 1.65, 2.28), (.55, 1.24, 1.87, 2.22)),
    ((.55, 1.29, 2.22),    (0, .89, 1.56, 2.18)),
    ((0, .91, 1.65, 2.10), (.55, 1.23, 1.68)),
    ((.55, 1.53),          (0, .88, 1.61)),
    ((0, .97),             (.55, 1.12)),
    ((.55, .91),           (0, .84)),
    ((0, .71),             ()),
    ((0, .50),             ()),
)


def keep_corner(p, colour):
    for row, runs in enumerate(KEEP_COURSES):
        z = row*.283+.133
        for side, breaks in enumerate(runs):
            for a, b in zip(breaks, breaks[1:]):
                mid = (a+b)/2
                pos = [-.655, .275-mid, z] if side else [-.93+mid, 0, z]
                size = [.55, b-a-.008, .28] if side else [b-a-.008, .55, .28]
                p.block(pos, size, rgb(colour)*p.rng.uniform(.78, 1.11), edge=.029, wear=.013)


def wall(p, i):
    colour = ["959180", "777675", "a19d8a"][i]
    if i == 1:
        for side in [-1, 1]:
            for j in range(6):
                p.block([side*.98, 0, .125+j*.25], [.54, .62, .25], colour, wear=.012)
            p.block([side*.98, 0, 1.53], [.69, .74, .15], "919187")
        arch(p, [0, 0, 1.6], .71, 1.25, .61, colour)
    elif i == 2:
        keep_corner(p, colour)
    else:
        for j, width in enumerate([2.84, 2.79, 2.5, 1.66, 1.31, .75]):
            start = -1.41
            while width > .1:
                w = width if width < .91 else p.rng.uniform(.42, .75)
                p.block([start+w/2, 0, j*.283+.133], [w-.009, .55, .28], rgb(colour)*p.rng.uniform(.67, 1.12),
                        edge=.035, wear=.016)
                width -= w
                start += w
    for j in range(22):
        x = p.rng.uniform(-1.3, 1.3)
        y = p.rng.choice([-1, 1])*p.rng.uniform(.28, .68)
        s = p.rng.uniform(.055, .22)
        p.rock([x, y, .26*s], [s, s*.78, s*.75], rgb(colour)*p.rng.uniform(.59, .93))
    p.scatter(1.54, .87)
