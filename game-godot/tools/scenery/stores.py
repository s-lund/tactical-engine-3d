"""Mine entrances, stores, and the grain loft."""
import numpy as np
from craft import UP, TAU, rgb, radial, goods
from masonry import arch


def crate(p, i, *, narrow=False):
    def chest(x, y, z, w, d, h, style):
        # Planks, rails, nail heads and an inset floor, also on the unseen sides.
        for j in range(6):
            xx = x + w*((j+.5)/6-.5)
            p.timber([xx, y, z+.04], [w/6-.006, d, .08])
            if style != 1:
                p.timber([xx, y, z+h-.04], [w/6-.006, d, .08], "ac7a4e")
        for a in range(4):
            u, v = radial(a*np.pi/2), radial((a-1)*np.pi/2)
            width, depth = (w, d) if a%2 == 0 else (d, w)
            origin = np.array([x, y, z]) + v*(depth/2-.034)
            def board(off, out, high, length, thick, tall, code, tilt=0):
                p.timber(origin+u*off+v*out+UP*high, [length, thick, tall], code, angles=(0, tilt, a*np.pi/2))
            for j in range(4):
                board(0, 0, (j+.5)*h/4, width-(.136 if a%2 else 0), .068, h/4-.009,
                      p.rng.choice(["885434", "98683e", "94613a", "76472d"]))
            for side in [-1, 1]:
                board(side*(width/2-.062), .071, h/2, .125, .079, h, "b18455")
                board(0, .068, h/2+side*(h/2-.05), width-.24, .075, .10, "ac7b4e")
                for level in [.066, h-.066]:
                    p.bead(origin + u*side*(width/2-.062)+v*.115+UP*level, .021, "49413a")
            if style == 0:
                board(0, .063, h/2, np.hypot(width-.29, h-.22), .051, .114, "bd8a55",
                      np.arctan2(h-.22, width-.29)*(-1 if a%2 else 1))
            if style == 2:
                for off in [-.27, .27]:
                    p.block(origin+u*width*off+v*.106+UP*h*.5, [.06, .02, h], "696059", "iron",
                            angles=(0, 0, a*np.pi/2))
        if style == 1:
            for j in range(48):
                spot = p.rng.uniform(-1, 1, 2)
                p.rock([x+spot[0]*.37, y+spot[1]*(.12 if narrow else .25), z+h-.12+.08*p.rng.random()],
                       [.14, .12, .12], p.rng.choice(["666065", "57504e", "a46f4e", "87817c"]))
        if style == 2:
            for j in [-1, 1]:
                p.block([x+j*w*.27, y, z+h+.004], [.06, d+.16, .02], "696059", "iron")
                p.block([x, y+j*d*.27, z+h+.012], [w+.16, .06, .02], "696059", "iron")
    if narrow:
        # A shallow box for the lip of an enterable square. Keep the plank,
        # nail and brace sizes of the large chests and build shorter end panels.
        chest(0, 0, 0, 1.04, .50, .72 if i == 0 else .60, i)
        p.scatter(.59, .32, 14, size=.04)
        return
    if i == 2:
        chest(.0, 0, 0, 1.14, .87, .60, 2)
        chest(-.12, .04, .62, .83, .59, .48, 0)
    else:
        chest(0, 0, 0, 1.08, .87, .91 if i == 0 else .60, i)
    p.scatter(.67, .55, 24, size=.055)


def door(p, i):
    if i == 1:
        arch(p, [0, 0, 1.73], .69, 1.00, .49, "888176")
        for j in range(-4, 5):
            x = j*.146
            p.rod([[x, 0, 0], [x, 0, 1.78 + np.sqrt(.69**2-x*x)]], .036, "5f5954")
    else:
        p.block([0, 0, 2.19], [2.09, .61, .30], "887c6d", wear=.014)
        for j in range(9):
            x = (j-4)*.154
            p.block([x, 0, 1.03], [.151, .163, 2.04], "696566" if not i else "814f30",
                    "iron" if not i else "wood", edge=.009)
    for side in [-1, 1]:
        count = 6 if i == 1 else 7
        for j in range(count):
            p.block([side*.855, 0, .29*j+.142], [.343, .55, .291], rgb("8c8576")*p.rng.uniform(.68, 1.14), wear=.012)
        for z in [.28, 1.08, 1.61]:
            p.block([0, side*.096, z], [1.385, .064, .116], "524d47", "iron")
            for x in np.linspace(-.61, .61, 8):
                p.bead([x, side*.13, z], .025, "a58b60", "bronze")
        for x in [-.642, .642]:
            p.block([x, side*.093, .99], [.091, .043, 1.98], "48433e", "iron")
        p.block([.43, side*.146, 1.02], [.22, .074, .30], "897454", "bronze")
        p.ring([.43, side*.21, .99], .096, .022, "453f37", vertical=True)
        p.bead([.43, side*.202, 1.084], .047, "ad904e", "bronze")
    if i == 2:
        p.timber([0, -.26, .72], [1.91, .16, .21], "9f704c")
        for x in [-.57, .57]:
            p.block([x, -.288, .71], [.11, .13, .32], "575049", "iron")
    p.scatter(1, .34, size=.075)


def spoil(p, i):
    for j in range(108):
        d = np.sqrt(j/108)
        at = radial(j*2.4) * [.79, .55, 0] * d
        at[2] = (.47+.10*i)*(1-d**1.5)
        r = p.rng.uniform(.086, .21) * (1.2-.60*d)
        c = p.rng.choice([["615346", "6e6755", "917852"], ["786052", "b67d50", "985d3e"],
                          ["706968", "525055", "96918a"]][i])
        p.rock(at, [r*1.35, r, r*.84], c)
    if i == 1:
        for j in range(3):
            p.timber([.28*j-.31, -.53, .24], [.24, .072, .5+j*.056], angles=(-.22, .05*j, 0))
        p.timber([.02, -.59, .27], [1.27, .074, .105], angles=(-.19, .08, 0))
    if i == 2:
        p.timber([.0, .02, .78], [1.67, .16, .17], angles=(0, .22, -.35))
        for x in [-.51, .51]:
            p.block([x, -.35*x, .89-x*.24], [.08, .36, .088], "8a7a62", "iron", angles=(.18, .2, -.35))
    p.scatter(.82, .59, 57, size=.079)


def sacks(p):
    for j in range(4):
        goods.pillow(p.parts["cloth"], j+25, long=.84, wide=.265, high=.164,
                     at=(0, .237*(-1)**j, .108+.253*(j//2)), yaw=.035*(-1)**j)
    goods.tied(p.parts["cloth"], p.parts["wood"], 33, long=.70, r=.18, at=(0, 0, .61), yaw=.28)
    p.parts["wood"].C = [c*rgb("896337") for c in p.parts["wood"].C]
    cloth = p.parts["cloth"]
    cloth.C = [c*rgb("d1ac78") for c in cloth.C]
    for j in range(125):
        p.bead(p.rng.normal([.21, -.54, .012], [.089, .055, .004]), [.012, .006, .005], "d5ae61", "wood", 2)


def lantern(p, post=False):
    base = 1.38 if post else .017
    if post:
        p.block([0, 0, .106], [.59, .59, .23], "777265")
        p.block([0, 0, .26], [.44, .44, .13], "9a9688")
        p.timber([0, 0, .84], [.225, .225, 1.06], "815531")
        for z in [.41, 1.21]:
            p.block([0, 0, z], [.25, .25, .12], "59524b", "iron")
        p.block([0, 0, 1.34], [.53, .53, .09], "7b7364")
    c = "947144" if post else "656059"
    for z in [0, .41]:
        p.block([0, 0, base+z], [.386, .386, .061], c, "bronze")
    for a in range(4):
        side = radial(a*np.pi/2)
        v = radial((a+1)*np.pi/2)
        for j in [-1, 1]:
            p.rod([side*.15+v*.15+UP*base, side*.15+v*j*.15+UP*(base+.41)],
                  .023 if j==1 else .011, c, "bronze")
        p.rod([side*.15-v*.15+UP*base, side*.15+v*.15+UP*(base+.41)], .011, c, "bronze")
    p.turned(UP*base, [(.27, .43), (.26, .451), (.08, .56), (.08, .59), (0, .59)], c, "bronze", 8)
    p.turned(UP*base, [(.083, .02), (.079, .16), (.043, .17), (.0, .17)], "ecd498", "cloth")
    p.turned(UP*base, [(0, .16), (.045, .21), (.031, .25), (.001, .33)], "ffad46", "flame")
    if post:
        p.bead(UP*(base+.62), .063, "b6884b", "bronze")
    else:
        p.ring(UP*(base+.692), .123, .017, c, vertical=True)
    p.model.light = [0, base+.23, 0]
