"""Third collection. A hollow oak, a fallen birch and an open pine canopy."""
import numpy as np
from craft import UP, TAU, rgb, radial, k
from woodland import foliage, trees, bushes, outcrop
from wilds import trunk
from waterline import blade


def hollow_oak(p):
    wood, leaves, cells = foliage(p, "oak_tree")
    # Bend the edges of a bark sheet into an arched opening. Line it with a second
    # shell so the old tree can be inspected through its hollow from ground level.
    z = np.linspace(-.057, 2.763, 34)
    gap = .523*np.sqrt(np.maximum(0, 1-(np.maximum(z, 0)/1.517)**3))
    a = np.linspace(0, 1, 49)[None, :]*(TAU-2*gap[:, None])+gap[:, None]-TAU/4
    radius = np.interp(z, [-.057, .351, 1.77, 2.76], [.871, .676, .566, .418])[:, None]
    r = radius*(1+.061*np.sin(9*a+z[:, None])+.048*np.sin(5*a))
    h = z[:, None]+.28*np.sin(6*a)*np.maximum(0, z[:, None]-2.07)
    guide = np.stack([np.cos(a), np.sin(a), a*0], -1)
    centre = np.stack([.092*np.sin(h*2), .052*h, h], -1)
    skin = centre+guide*r[:, :, None]
    inside = centre+guide*(r-.178)[:, :, None]
    f = k.grid(a.shape[1], a.shape[0])
    uv = np.stack([a*.52, h*.817], -1)
    for side, v, tone in [(1, skin, .936), (-1, inside, .273)]:
        n = k.normals(v.reshape(-1, 3), f)
        wood.add(v, n*side, uv, f[:, ::side], [tone]*3)
    for i in [0, -1]:
        p.rod((skin[:19, i]+inside[:19, i])/2, .102, "694529", "wood", 9)
    for i in range(a.shape[1]-1):
        p.face("wood", [skin[-1, i], skin[-1, i+1], inside[-1, i+1], inside[-1, i]], "97734b")
    for j in range(13):
        d = radial(-TAU/4+.71+j*(TAU-1.42)/12)
        k.tube(wood, [d*.514+UP*.727, d*.712+UP*.261, d*1.012+UP*.131,
                      d*p.rng.uniform(1.279, 1.653)-UP*.041], [.167, .239, .129, .028], 11, (1, .84))
    crowns = []
    for i in range(10):
        angle = TAU*i/10
        d = radial(angle)
        pos = d*.387+UP*p.rng.uniform(1.606, 2.263)+[0, .107, 0]
        tip = d*p.rng.uniform(1.386, 2.452)+UP*(3.46+.858*d[0])
        bough = trees.limb(wood, pos, tip, .212, .071, p.rng, n=14, sides=11,
                           start=d+UP*.171, bend=.24, uv=(1, .86))
        for q in range(4):
            start = bough[6+2*q]
            end = start+radial(angle+(-1)**q*1.24)*p.rng.uniform(.36, .827)+UP*p.rng.uniform(.39, 1.012)
            trees.limb(wood, start, end, .091, .019, p.rng)
            crowns.append([*end, p.rng.uniform(.489, .777)])
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .581, [0, 0, 3.424], 123, flat=.74)
    for j in range(12):
        d = radial(-.34+.297*np.sin(j*1.09))
        at = d*(.61+.083*np.sin(j*1.584))+UP*(.398+j*.089)
        w = p.rng.uniform(.068, .17)
        p.bead(at, [w, w, .046], "b77236", "coral", 5)
        p.bead(at-UP*.019, [w*1.028, w*1.028, .028], "d5a35b", "coral", 5)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def fallen_birch(p):
    wood, leaves, cells = foliage(p, "birch_tree")
    stump = np.array([-1.662, .061, 0])
    k.tube(wood, [stump-UP*.052, stump+UP*.281, stump+UP*.901], [.293, .226, .188], 22, (1, .946), cap=False)
    for j in range(8):
        d = radial(2.4*j)
        k.tube(wood, [stump+UP*.336, stump+d*.281+UP*.088, stump+d*.536-UP*.04],
               [.087, .069, .019], 8, (1, 1.3))
        p.rod([stump+d*.122+UP*.865, stump+d*.141+UP*p.rng.uniform(.954, 1.349)],
              [.056, .005], "c79c63", "wood", 6)
    p.bead(stump+UP*.897, [.188, .188, .023], "bf9053", "wood", 9)
    line = k.curve([stump+[.175, 0, .756], [-.872, .164, .431], [-.026, .057, .207],
                    [.921, .169, .171], [1.873, .006, .319]], 35)
    k.tube(wood, line, np.linspace(.186, .053, 35), 16, (1, 1.062))
    crowns = []
    for j in range(19):
        at = line[8+j%13*2]
        side = (-1)**j
        tip = at+[p.rng.uniform(.245, .612), side*p.rng.uniform(.35, .899), p.rng.uniform(.15, .686)]
        branch = trees.limb(wood, at, tip, .051, .009, p.rng, bend=.227)
        for q in [3, 5, 7]:
            end = branch[q]+[.246, side*.198, p.rng.uniform(.054, .327)]
            trees.limb(wood, branch[q], end, .019, .003, p.rng, n=5)
            if j%4 and end[0] > .398:
                crowns.append([*end, .276])
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .316, [1.747, .061, .536], 288)
    leaves.C = [c*[1.02, .801, .367] for c in leaves.C]
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def umbrella_pine(p):
    wood, leaves, cells = foliage(p, "pine_tree")
    stem = trunk(wood, [[0, 0, -.048], [.133, 0, 1.23], [-.259, 0, 2.617], [-.371, -.149, 3.776],
                        [-.105, 0, 4.875]], .26)
    crowns = []
    for j in range(16):
        d = radial(j*2.4)
        start = stem[17+j%11]
        tip = d*p.rng.uniform(1.219, 2.218)+UP*(4.08+.31*np.sin(j))
        branch = trees.limb(wood, start, tip, .126, .027, p.rng, bend=.118, n=12, sides=9, start=d+.561*UP)
        for q in range(4):
            pos = branch[4+2*q]
            end = pos+radial(j*2.4+1.228*(-1)**q)*.392+UP*(.488+.198*np.cos(q))
            trees.limb(wood, pos, end, .047, .013, p.rng, n=7)
            crowns.append([*end, p.rng.uniform(.476, .766)])
    for j in range(9):
        d = radial(j*2.4)
        end = d*.761+UP*p.rng.uniform(5.011, 5.436)
        trees.limb(wood, stem[27], end, .071, .016, p.rng)
        crowns.append([*end, .679])
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .619, [0, 0, 4.221], 143,
                  flat=.48, stand=.567, dark=.294)
    leaves.C = [c*[.747, .975, .813] for c in leaves.C]
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def boxwood(p):
    wood, leaves, cells = foliage(p, "round_shrub")
    p.turned(UP*-.012, [(0, 0), (.351, 0), (.383, .065), (.354, .115), (.469, .53),
                        (.518, .542), (.523, .643), (.434, .638), (.433, .552), (0, .552)],
             "aa6847", "stone", 16)
    for z, r in [(.148, .36), (.461, .452), (.617, .518)]:
        p.ring(UP*z, r, .022, "d09663", "stone")
    p.bead(UP*.567, [.443, .443, .066], "483224", "stone", 10)
    k.tube(wood, [UP*.55, UP*1.542], [.074, .043], 9, (1, 1.227))
    for z, r in [(1.089, .534), (1.676, .338)]:
        puffs = []
        for j in range(12):
            d = radial(2.4*j)
            tip = d*r*.493+UP*z
            trees.limb(wood, UP*(z-.211), tip, .027, .008, p.rng, n=7)
            puffs.append([*tip, r*.566])
        puffs.append([0, 0, z+.112, r*.744])
        trees.foliage(leaves, p.rng, np.array(puffs), cells, .209, UP*z, 968, low=-.864, flat=.886)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def briar_arch(p):
    wood, leaves, cells = foliage(p, "thorny_hedge")
    crowns = []
    for j in range(7):
        a = np.linspace(0, np.pi, 35)
        pts = [np.array([np.cos(t)*(.896+.079*np.sin(8*t+j)), .191*np.cos(j+t*4),
                         -.035+np.sin(t)*(1.831+.173*np.cos(j+6*t))]) for t in a]
        k.tube(wood, pts, .036, 7, (1, 2.673))
        for i in range(1, 34, 3):
            start = pts[i]
            end = start+radial(i*2.4+j)*.258+UP*p.rng.uniform(.119, .304)
            branch = trees.limb(wood, start, end, .024, .004, p.rng, n=7)
            bushes.thorns(wood, branch, .008, p.rng, long=.064)
            if j%2 == 0:
                crowns.append([*start, .284])
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .317, UP*1.076, 496, dark=.331)
    for j in range(63):
        at = leaves.V[0][p.rng.integers(leaves.n//5)*5+4]
        p.bead(at, [.026, .026, .042], "b13e26", "coral", 3)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def bent_scrub(p):
    for j in range(12):
        d = radial(j*2.4)
        a = d*.151-UP*.023
        b = d*.442+[p.rng.uniform(.704, 1.016), 0, p.rng.uniform(.381, .934)]
        branch = trees.limb(p.parts["wood"], a, b, .053, .009, p.rng, n=10, bend=.236,
                            start=d*.56+UP, colour=rgb("725035"))
        for i in range(3, 10):
            start = branch[i]
            end = start+radial(i*2.4+j)*.166+[.269, 0, .119]
            twig = trees.limb(p.parts["wood"], start, end, .016, .003, p.rng, colour=rgb("95704a"))
            if i%2 == 0:
                p.rod([twig[6], end+[.086, 0, .106]], [.008, .001], "684229", "wood", 4)
    for j in range(42):
        d = radial(j*2.4)
        base = d*p.rng.uniform(.108, .305)
        tip = base+[.391, .083*np.sin(j), p.rng.uniform(.169, .454)]
        mid = k.curve([base, base+UP*.157, tip], 7)
        blade(p, mid, radial(j*2.4+1.2), [.004, .011, .018, .016, .009, .004, .001], "bc9254")
    p.scatter(.472, .341, size=.071)


def basalt_boulder(p):
    for j in range(14):
        d = radial(2.4*j)
        centre = d*.292*np.sqrt(j)
        h = 2.118-.107*j+p.rng.uniform(-.238, .236)
        radius = p.rng.uniform(.337, .487)
        outer = [radial(i*TAU/6+j*.609)*radius for i in range(6)]
        top = [centre+v*.897+UP*(h+.164*v[0]+.13*v[1]) for v in outer]
        base = [centre+v-UP*.061 for v in outer]
        p.hull(base+top, rgb("535660")*p.rng.uniform(.595, 1.127))
        p.hull(top+[x-v*.074+UP*.046 for x, v in zip(top, outer)], "707276")
    p.scatter(1.329, 1.188, 63, size=.177)


def fern_cobble(p):
    outcrop(p, [0, .037, .234], [.572, .493, .417], 72, "7b836e", mossy=True)
    for j in range(14):
        a = 2.4*j
        d = radial(a)
        side = radial(a+TAU/4)
        start = np.array([-.103, -.094, .576])
        mid = k.curve([start, start+d*.14+UP*.239, start+d*.398+UP*.274, start+d*.682+UP*.013], 17)
        mid[:, 2] += np.linspace(0, p.rng.uniform(-.273, .295), 17)
        p.rod(mid, np.linspace(.012, .002, 17), "718344", "wood", 5)
        for i in range(4, 16):
            for s in [-1, 1]:
                r = .127*np.sin((i-2)*np.pi/15)
                end = mid[i]+r*(s*side+.573*d)+UP*.018
                blade(p, np.linspace(mid[i], end, 4), d, [.005, .029, .017, .001],
                      p.rng.choice(["6d983f", "8ca348", "538443"]))
    p.scatter(.563, .484, size=.11)


def bound_menhir(p):
    # Two fracture faces follow the same zigzag. Bronze repair cramps span the crack.
    rows = [(-.053, .602, -.081), (.632, .533, .016), (1.214, .51, -.094),
            (1.499, .476, .078), (1.843, .429, .023), (2.483, .411, .151), (2.711, .319, .121)]
    for s in [-1, 1]:
        for i, (z, r, x) in enumerate(rows[:-1]):
            z2, r2, x2 = rows[i+1]
            p.hull([[u, y, h] for y in [-.241, .241] for u, h in
                    [(s*r, z), (x+s*.017, z), (s*r2, z2), (x2+s*.017, z2)]],
                   "8e7765" if s == 1 else "927b68")
        for z, x in [(.632, .016), (1.499, .078), (2.483, .151)]:
            p.block([x, s*.246, z], [.406, .055, .074], "92653d", "bronze")
            for u in [-.162, .162]:
                p.block([x+u, s*.247, z], [.08, .059, .162], "996831", "bronze")
                p.bead([x+u, s*.286, z], .031, "b78c55", "bronze")
        for r in [.227, .171, .069]:
            p.ring([-.053, s*.242, 2.017], r, .014, "b4a07a", "stone", True)
    p.scatter(.678, .396, 44, size=.171)
