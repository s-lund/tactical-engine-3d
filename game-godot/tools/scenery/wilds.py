"""The Greywoods in late autumn, hedgerows and stones along the marsh path."""
import numpy as np
from craft import UP, TAU, rgb, radial, k
from woodland import foliage, outcrop, trees, bushes


def trunk(wood, points, radius):
    for j in range(9):
        d = radial(2.4*j)
        k.tube(wood, [UP*radius, d*radius*1.14+UP*.093, d*radius*2.08-UP*.043],
               [radius*.46, radius*.347, .023], 8, (1, 1.2))
    t = k.curve(points, 32)
    width = np.interp(np.linspace(0, 1, len(t)), [0, .13, .52, .87, 1], [1.32, .92, .74, .44, .137])
    k.tube(wood, t, radius*width, 23, (2, .93), shape=lambda a, i: 1+.067*np.sin(7*a+.13*i))
    return t


def copper_oak(p):
    wood, leaves, cells = foliage(p, "oak_tree")
    stem = trunk(wood, [[0, 0, -.048], [-.097, .08, .74], [.241, 0, 1.86], [.86, 0, 3.27],
                        [.7, .17, 4.49], [1.07, .35, 5.29]], .449)
    fork = trees.limb(wood, stem[10], [-1.25, -.41, 4.34], .292, .104, p.rng, n=20, sides=14)
    crowns = []
    for i in range(22):
        a = i*2.4
        d = radial(a)
        limb = stem if d[0] > 0 else fork
        t = i/22
        origin = limb[int((.42+.5*t)*len(limb))]
        tip = origin+d*(1.71-t*1.22)+UP*(.54+.34*np.sin(i))
        branch = trees.limb(wood, origin, tip, .141-.069*t, .029, p.rng, n=11, sides=9, start=d+.51*UP)
        crowns.append([*tip, .627+.19*p.rng.random()])
        for s in [-1, 1]:
            end = branch[6]+radial(a+s*1.25)*.57+UP*p.rng.uniform(.27, .93)
            trees.limb(wood, branch[5], end, .074, .013, p.rng)
            crowns.append([*end, p.rng.uniform(.46, .71)])
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .574, [.0, 0, 3.78], 107, flat=.89)
    # Amber through russet, varying by branch rather than tinting the trunk.
    for i, v in enumerate(leaves.V):
        f = np.sin(v[:, 0]*2.22+v[:, 2]*1.61)*.5+.5
        leaves.C[i] = leaves.C[i]*np.stack([2.31+.42*f, .26+.32*f, .19+.095*f], 1)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def river_birch(p):
    wood, leaves, cells = foliage(p, "birch_tree")
    stem = trunk(wood, [[0, 0, -.041], [.33, -.05, 1.22], [.38, .08, 2.26],
                        [.763, .136, 3.63], [1.49, .0, 4.15], [2.26, -.28, 4.21]], .189)
    crowns = []
    for j in range(26):
        d = radial(j*2.4)
        start = stem[11+int(j*.77)]
        tip = start+d*p.rng.uniform(.69, 1.49)+UP*p.rng.uniform(.13, .84)
        branch = trees.limb(wood, start, tip, .052, .012, p.rng, start=d+.85*UP)
        crowns.append([*tip, .483])
        for q in range(3):
            off = radial(j*2.4+(q-1)*1.32)
            pos = branch[5+q]
            length = p.rng.uniform(.69, 1.67)
            path = k.curve([pos, pos+off*.33+UP*.19, pos+off*.522-UP*length*.28, pos+off*.623-UP*length], 14)
            k.tube(wood, path, np.linspace(.016, .003, 14), 5, (1, .95))
            # Loose pendants of leaves follow the ends of the hanging switches.
            for n in range(3, 14):
                normal = k.unit(radial(2.4*n+j)+UP*.287)
                k.cards(leaves, path[n:n+1], normal[None], [.247], cells[[p.rng.integers(16)]],
                        turn=np.array([p.rng.uniform(-.51, .51)]), stretch=1.38,
                        colour=np.full((1, 3), .61+.024*n))
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .427, [.87, 0, 3.62], 144, flat=.81)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def snow_pine(p):
    """Keep the original asset ID for maps that reference this now snow-free pine."""
    wood, leaves, cells = foliage(p, "pine_tree")
    stem = trunk(wood, [[0, 0, -.03], [.061, 0, 2.091], [-.07, .06, 3.58],
                        [0, .03, 4.78], [.043, 0, 5.62]], .201)
    for level in range(10):
        f = level/10
        start = stem[3+level*3]
        count = 11-level//2
        for j in range(count):
            a = j*TAU/count+level*2.4
            d = radial(a)
            length = (1.58-1.42*f)*p.rng.uniform(.82, 1.14)
            tip = start+d*length+UP*(.165-length*.29)
            branch = trees.limb(wood, start, tip, .056-.026*f, .009, p.rng, n=11, sag=.124, bend=.065)
            for q in range(2, 11):
                for sign in [-1, 1]:
                    at = branch[q]+radial(a+1.23*sign)*.127
                    k.cards(leaves, at[None], k.unit(d+UP*1.48)[None], [.613-.23*f],
                            cells[[p.rng.integers(16)]], turn=np.array([p.rng.uniform(-.87, .87)]),
                            colour=np.array([[.576, .717, .745]])*(.63+.04*q), lift=.22)
    for j in range(7):
        tip = stem[-1]+radial(2.4*j)*.126
        k.cards(leaves, tip[None], radial(j*2.4)[None], [.502], cells[[j]], turn=np.array([.13*j]))
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def wild_rose(p):
    wood, leaves, cells = foliage(p, "round_shrub")
    crowns = []
    for i in range(24):
        d = radial(i*2.4)
        tip = d*p.rng.uniform(.257, .612)+UP*p.rng.uniform(.393, .961)
        trees.limb(wood, d*.147-UP*.021, tip, .024, .007, p.rng, start=d*.376+UP)
        crowns.append([*tip, .289])
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .304, UP*.35, 535, dark=.33, low=-.755)
    for j in p.rng.choice(leaves.n//5, 65, replace=False):
        at = leaves.V[0][j*5+4]
        normal = k.unit(at-UP*.307)
        stem = min(crowns, key=lambda crown: np.linalg.norm(crown[:3]-at))
        k.tube(wood, [stem[:3], at+normal*.037], [.009, .004], 5)
        a, b = k.frame(normal)
        pink = p.rng.choice(["e58b93", "fff0de", "c65b65"])
        for t in np.arange(5)*TAU/5:
            d = a*np.cos(t)+b*np.sin(t)
            p.bead(at+normal*.037+d*.035, .031, pink, "coral", 3)
        p.bead(at+normal*.059, .02, "f3b041", "coral", 3)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def laid_hedge(p):
    wood, leaves, cells = foliage(p, "thorny_hedge")
    puffs = []
    for i in range(6):
        x = -.996+i*.399
        h = p.rng.uniform(.923, 1.236)
        p.rod([[x, 0, -.039], [x-.016, 0, h*.86], [x, 0, h]], [.051, .042, .027], "785231", "wood")
    for j in range(8):
        line = [[x, .087*np.cos(x*7.86+j*np.pi), .096+j*.093+.038*np.sin(x*5+j)] for x in np.linspace(-1.11, 1.11, 34)]
        k.tube(wood, line, np.linspace(.034, .017, len(line)), 7, (1, 1.37))
        for i in [3, 10, 17, 24, 30]:
            start = np.array(line[i])
            tip = start+[p.rng.uniform(-.18, .24), (-1)**j*.166, p.rng.uniform(.18, .479)]
            vine = trees.limb(wood, start, tip, .019, .003, p.rng, bend=.23)
            bushes.thorns(wood, vine, .009, p.rng, long=.061)
            puffs.append([*tip, .218])
    trees.foliage(leaves, p.rng, np.array(puffs), cells, .25, UP*.54, 411, flat=.788)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def drowned_scrub(p):
    for i in range(8):
        d = radial(2.4*i)
        root = k.curve([UP*.39, d*.381+UP*.253, d*.512+UP*.093, d*.79-UP*.03], 12)
        p.rod(root, np.linspace(.09, .018, len(root)), "675744", "wood")
    stem = k.curve([[0, 0, -.03], [.034, -.007, .312], [-.156, -.037, .601],
                    [.006, .047, .99], [-.063, .04, 1.246]], 17)
    p.rod(stem, np.linspace(.233, .037, len(stem)), "766550", "wood", 14)
    for j in range(11):
        d = radial(2.4*j)
        pos = stem[4+j]
        tip = pos+d*(.866-.042*j)+UP*.259
        branch = trees.limb(p.parts["wood"], pos, tip, .052, .009, p.rng, bend=.39, colour=rgb("826d55"))
        for q in [2, 4, 6, 8]:
            at = branch[q]
            v = radial(q*2.4+j)
            p.rod([at, at+v*.106+UP*.074, at+v*.196+UP*p.rng.uniform(.138, .417)],
                  [.019, .012, .002], "978369", "wood", 5)
    p.scatter(.58, .54, size=.071)


def balanced_boulder(p):
    outcrop(p, [-.095, .061, .437], [.862, .747, .646], 94, "6f716c")
    outcrop(p, [.156, -.04, 1.441], [1.436, 1.033, .73], 93, "958d7b", -.253)
    outcrop(p, [.854, -.386, .193], [.361, .431, .354], 31, "948e7b")
    p.scatter(1.134, .914, size=.207)


def toadstool_cobble(p):
    outcrop(p, [-.084, .088, .24], [.583, .432, .43], 64, "817865", mossy=True)
    outcrop(p, [.271, -.23, .141], [.299, .221, .253], 84, "817e6e", mossy=True)
    for i, a in enumerate([-3.16, -2.937, -2.818, -2.14, -1.919, -1.754, -1.68, -.94, -.54]):
        at = radial(a)*[.628, .458, 0]*p.rng.uniform(.91, 1.33)
        h = p.rng.uniform(.119, .304)
        r = h*.367
        p.turned(at, [(.028, -.015), (.016, h*.86), (.038, h)], "d3c199", "cloth", 10)
        p.turned(at, [(0, h), (r, h*.836), (.84*r, h), (.43*r, 1.112*h), (0, 1.13*h)],
                 "c45629" if i%2 else "9d3e21", "coral", 14)
        for q in range(5):
            p.bead(at+radial(q*2.4)*r*.58+UP*1.078*h, .009, "e3d3b0", "coral", 3)
    p.scatter(.59, .47, size=.082)


def eye_menhir(p):
    # Broken granite with a real opening through its upper third.
    centre = UP*1.957
    last = None
    for j in range(33):
        a = j*TAU/32
        d = radial(a)[[0, 2, 1]]
        rim = centre+d*[.272, 0, .332]*(1+.066*np.sin(7*a))
        far = centre+d*[.653, 0, .87]*(1+.059*np.cos(5*a))
        if d[2] < -.563:
            far[2] = -.035
            far[0] *= 1.36
        section = [rim+[0, -.186, 0], rim*.827+far*.173+[0, -.319, 0],
                   far*.798+rim*.202+[0, -.314+.044*np.cos(6*a), 0], far+[0, -.135, 0],
                   far+[0, .228, 0], far*.52+rim*.48+[0, .335, 0], rim+[0, .187, 0]]
        if last:
            p.hull(last+section, rgb("8b8b7b")*(.84+.067*np.cos(4*a)))
        last = section
    for s in [-1, 1]:
        p.rod([[.06, .321*s, 1.49], [-.075, .326*s, 1.29], [.026, .334*s, 1.16],
               [-.117, .32*s, .95]], [.025, .017, .011, .001], "454438", "stone")
    p.scatter(.754, .448, size=.19)
