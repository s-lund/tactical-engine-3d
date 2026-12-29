"""Marsh flowers, meandering brain coral and a glacier lip on the shore."""
import numpy as np
from craft import UP, TAU, rgb, radial, k


def blade(p, midrib, side, widths, tint, mat="cloth"):
    # Double-sided with a raised midrib, narrow at the root and tip.
    n = len(midrib)
    w = np.array(widths)[:, None]
    fold = k.unit(np.cross(side, np.gradient(midrib, axis=0)))
    v = np.stack([midrib-w*side, midrib+w*.32*fold, midrib+w*side], axis=1).reshape(-1, 3)
    f = k.grid(3, n)
    uv = np.stack(np.meshgrid([0, .068, .136], np.linspace(0, 1, n)), axis=-1)
    normals = k.normals(v, f)
    c = np.outer(np.repeat(np.linspace(.547, 1.16, n), 3), rgb(tint))
    for sign in [-1, 1]:
        p.parts[mat].add(v, normals*sign, uv, f[:, ::sign], c)


def marsh_irises(p):
    for i in range(19):
        root = radial(2.4*i)*.114*np.sqrt(i)-UP*.032
        h = p.rng.uniform(.822, 1.263)
        a = i*2.4
        for j in range(8):
            b = a+.48*j+np.pi*(j%2)
            d = radial(b)
            mid = k.curve([root, root+d*.067+UP*h*.347,
                           root+d*.189+UP*h*.615, root+d*p.rng.uniform(.194, .502)+UP*h*p.rng.uniform(.412, .931)], 10)
            blade(p, mid, radial(b+TAU/4), [.013, .027, .035, .043, .047, .044, .038, .029, .015, .001],
                  p.rng.choice(["3e724c", "548252", "829644", "738c56"]), "wood")
        if i%4 == 2:
            continue
        tip = root+radial(a)*.144+UP*h
        stem = k.curve([root, root+UP*h*.52, tip], 7)
        p.rod(stem, np.linspace(.016, .009, 7), "859441", "wood", 6)
        for q in range(3):
            b = a+q*TAU/3
            d, side = radial(b), radial(b+TAU/4)
            low = k.curve([tip, tip+d*.055+UP*.049, tip+d*.107+UP*.014, tip+d*.114-UP*.055], 8)
            blade(p, low, side, [.008, .016, .025, .049, .053, .049, .047, .012], "9c60bd")
            p.rod(low[:5]+UP*.011, [.006, .009, .011, .009, .001], "ffd267", "cloth", 5)
            v = radial(b+.97)
            high = k.curve([tip, tip+v*.028+UP*.054, tip+v*.05+UP*.123, tip+UP*.145], 7)
            blade(p, high, radial(b+.97+TAU/4), [.009, .016, .026, .039, .035, .028, .009], "bc99e0")
        p.bead(tip, .027, "ccab4d", "cloth", 3)


def brain_coral(p):
    # Corrugate a dome along warped meridians. Raised, scalloped walls surround contrasting valleys.
    def colony(at, radii, count, colour, groove, phase):
        a, t = np.meshgrid(np.linspace(0, TAU, count*8+1), np.linspace(-.387, np.pi/2, 47))
        curve = a+.107*np.sin(7*t+2*a+phase)+.073*np.cos(14*t-3*a)+.027*np.sin(27*t+4*a)
        vein = (1+np.cos(count*a+phase))*.5
        ridge = (1-vein)**.624
        normal = np.stack([np.cos(t)*np.cos(curve), np.cos(t)*np.sin(curve), np.sin(t)], -1)
        size = 1+.038*np.cos(4*a+phase)*np.cos(t)+.037*np.cos(6*t+phase)
        size += (.076*ridge+.013*np.cos(74*t+2*a))*np.cos(t)**.6
        v = normal*size[:, :, None]*radii+at
        f = k.grid(a.shape[1], a.shape[0])
        weld = np.arange(a.size).reshape(a.shape)
        weld[:, -1] = weld[:, 0]
        weld[-1, :] = weld[-1, 0]
        n = k.normals(v.reshape(-1, 3), f, weld.ravel())
        band = k.smooth(ridge, .13, .87)[:, :, None]
        c = rgb(groove)*(1-band)+rgb(colour)*band
        c *= (.87+.11*np.sin(t*82)+.073*np.cos(a*3+phase))[:, :, None]
        p.parts["coral"].add(v, n, np.stack([a*.529, t*1.173], -1), f, c.reshape(-1, 3))
    p.rock([0, 0, .058], [.938, .677, .224], "847b6c", count=36)
    colony([-.139, .084, .219], [.692, .579, .684], 28, "e3ad52", "803d35", .1)
    colony([.513, -.299, .159], [.349, .368, .351], 19, "60c8b7", "225663", 2.8)
    colony([-.546, -.364, .114], [.241, .264, .25], 15, "96d5bd", "245667", 1.3)
    p.scatter(.92, .726, 45, colour="a38e74", size=.116)


def calving_shelf(p):
    # Irregular front lip over the darker, undercut waterline. The crown fractures in steps.
    def glaze(v, normals):
        f = np.clip(v[:, 2]*.502+.23*normals[:, 2], 0, 1)[:, None]
        return rgb("175a78")*(1-f)+rgb("c8edf0")*f

    for j, (x, w, h) in enumerate([(-1.468, .664, .627), (-.881, .647, 1.254), (-.179, .787, 1.847),
                                    (.542, .741, 1.658), (1.263, .742, 1.079)]):
        rim = [radial(t*TAU/8+.345)*[w*.651, .756, 0] for t in range(8)]
        foot = [v*[1.136, .881, 0]+[x, .129, -.052] for v in rim]
        neck = [v*[.919, .744, 0]+[x, .18, h*.61] for v in rim]
        ledge = [v*[1.033, 1.122, 0]+[x, 0, h*.727+.069*v[0]] for v in rim]
        crown = [v+[x+.086, .052, h+v[1]*.157+p.rng.uniform(-.041, .041)] for v in rim]
        p.hull(foot+neck, glaze, "ice")
        p.hull(neck+ledge, "5698ac", "ice")
        p.hull(ledge+crown, glaze, "ice")
        p.hull(crown+[v+UP*.071 for v in crown], "e3f4fb", "ice")
        for side in [4, 5, 6]:
            for t in p.rng.uniform(.04, .96, p.rng.integers(3, 10)):
                start = (1-t)*ledge[side]+t*ledge[side+1]+UP*.063
                length = p.rng.uniform(.169, .519)*h
                radius = p.rng.uniform(.03, .065)
                p.rod([start, start-UP*.093, start-UP*length],
                      [radius, radius*.706, .002], "9dd7e6" if j%2 else "b6dfeb", "ice", 6)
    for i in range(37):
        d = radial(i*2.4)
        r = p.rng.uniform(.081, .254)
        p.rock(d*[1.736, 1.143, 0]+UP*r*.24, [r*1.271, r, .551*r],
               p.rng.choice(["b4dce6", "88bed1", "deebed"]), "ice", 11)
