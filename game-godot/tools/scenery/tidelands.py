"""Marsh cotton, scalloped coral and a sea arch broken through the glacier."""
import numpy as np
from craft import UP, TAU, rgb, radial, k


def cotton_reeds(p):
    for j in range(29):
        d = radial(2.4*j)
        root = d*p.rng.uniform(.06, .425)-UP*.026
        height = p.rng.uniform(.84, 1.46)
        lean = d*p.rng.uniform(.176, .373)+[.11, 0, 0]
        top = root+lean+UP*height
        p.rod(k.curve([root, root+UP*height*.56+lean*.19, top], 10),
              np.linspace(.012, .006, 10), "8d9952", "wood", 5)
        for q in range(3):
            v = radial(q*TAU/3+j)
            at = top+v*.046+UP*(.08-.046*q)
            p.rod([top-UP*.064, at], .004, "bdab67", "wood", 4)
            p.bead(at, [.038, .038, .067], "e4d7b6", "cloth", 4)
            for i in range(5):
                t = at+radial(i*2.4)*.027
                p.rod([t-UP*.031, t+UP*.04, t+UP*p.rng.uniform(.06, .099)+v*.034],
                      [.012, .019, .001], "fff0cf", "cloth", 4)
        for q in range(5):
            a = q*2.4+j
            tip = radial(a)*p.rng.uniform(.23, .6)
            side = radial(a+TAU/4)
            path = k.curve([root, root+UP*height*.34+tip*.14, root+UP*height*.52+tip*.61,
                            root+UP*height*p.rng.uniform(.28, .53)+tip], 9)
            # Fold along the midrib. Give each blade a dark upper edge and a lighter reverse.
            w = np.linspace(.042, .002, 9)[:, None]
            v = np.stack([path-w*side, path+w*.55*UP, path+w*side], axis=1).reshape(-1, 3)
            f = k.grid(3, len(path))
            n = k.normals(v, f)
            uv = np.stack(np.meshgrid([0, .04, .08], np.linspace(0, 1, len(path))), -1)
            tint = rgb(p.rng.choice(["5d8547", "80994b", "79945b", "b19e54"]))
            for s in [-1, 1]:
                p.parts["wood"].add(v, n*s, uv, f[:, ::s], tint*(1+s*.12))


def scroll_coral(p):
    p.rock([0, 0, .067], [.598, .471, .184], "726f61")
    p.scatter(.647, .51, colour="a69680", size=.121)
    for j in range(9):
        # Each plate curves up from a narrow foot to a paper-thin wavy margin.
        d = radial(j*2.4)
        o = d*(.422-.046*j)+UP*.112
        h = .115+j*.109
        w = .468-.019*j
        p.rod([o, o+UP*h*.59, o+UP*h], [.098, .069, .045], "803653", "coral", 12)
        a, t = np.meshgrid(np.linspace(0, TAU, 65), np.linspace(.016, 1., 10))
        ripple = np.sin(7*a+j)*.58+np.sin(13*a-j)*.22+np.sin(4*a)*.69
        r = w*t*(1+.131*ripple)
        z = h+t**2*(.202+.071*ripple)+.064*t*np.cos(a-j)
        v = np.stack([r*np.cos(a), r*np.sin(a), z], -1)+o
        f = k.grid(65, 10)
        n = k.normals(v.reshape(-1, 3), f)
        uv = np.stack([a*.39, t], axis=-1)
        mix = t.reshape(-1, 1)**1.55
        tint = rgb("6e265a")*(1-mix)+rgb("eb788f" if j%2 else "c77ac4")*mix
        # The grid winds inward above the plate. Flip it for the top surface.
        for s in [-1, 1]:
            p.parts["coral"].add(v.reshape(-1, 3)+s*UP*.009, -s*n, uv, f[:, ::-s], tint*(.85+.15*s))
        p.rod(v[-1], .016, "ffceb0", "coral", 6)
        for q in range(0, 64, 3):
            p.bead(v[-2, q]+UP*.011, [.014, .014, .011], "f9bd9a", "coral", 2)


def ice_bridge(p):
    # Continuous uneven arch with a colder core, a snow cap and icicles below the lip.
    def glaze(v, normals):
        q = np.clip(v[:, 2]/3.06+normals[:, 2]*.26, 0, 1)[:, None]
        return rgb("237998")*(1-q)+rgb("bfe9f3")*q

    # Along each side of the opening, chart the inner edge and the weathered outer surface.
    outline = [(-1.06, -.071, -1.99, -.071), (-.88, .53, -1.82, .93),
               (-.86, 1.192, -1.63, 1.87), (-.58, 1.56, -1.02, 2.45),
               (-.19, 1.737, -.336, 2.69), (.297, 1.696, .29, 2.534),
               (.64, 1.47, 1.10, 2.16), (.834, .997, 1.49, 1.536),
               (.798, .47, 1.606, .834), (.694, -.051, 1.881, -.051)]
    edges = []
    for x, z, u, v in outline:
        depth = p.rng.uniform(.44, .658)
        edges.append([np.array([x+q*(u-x), depth*t, z+q*(v-z)]) for q, t in
                      [(0, -.62), (.25, -1), (.83, -.81), (1, -.41),
                       (.961, .56), (.74, .94), (.13, .78), (0, .36)]])
    for i, (start, end) in enumerate(zip(edges, edges[1:])):
        p.hull(start+end, glaze, "ice")
        if 2 <= i <= 6:
            top = start[2:6]+end[2:6]
            p.hull(top+[v+UP*.062 for v in top], "e8f4fa", "ice")
        if 3 <= i <= 5:
            for j in range(6):
                t = j/6.
                top = (1-t)*start[0]+t*end[0]+UP*.164
                length = p.rng.uniform(.333, .67)
                p.rod([top, top-UP*.214, top-UP*length], [.071, .047, .002], "9bd7e8", "ice", 6)
    for s in [-1, 1]:
        for j in range(29):
            d = radial(j*2.4)
            pt = d*[.621, .67, 0]+[s*1.287, 0, .054]
            r = p.rng.uniform(.106, .285)
            p.rock(pt, [r, r*.82, r*.76], "bfdee6" if j%3 else "6daaba", "ice", 12)
