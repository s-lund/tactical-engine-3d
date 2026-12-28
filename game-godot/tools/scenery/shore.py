"""Waterline plants, coral colonies and wind-fractured ice."""
import numpy as np
from craft import UP, TAU, rgb, radial, k


def reeds(p, i):
    rng = p.rng
    for j in range([22, 38, 29][i]):
        d = radial(2.4*j)
        base = d * rng.uniform(.04, .47) - UP*.025
        lean = d*rng.uniform(.04, .29)+[.075*i, 0, 0]
        height = rng.uniform(.70, 1.10) * [1.32, .91, 1.66][i]
        stem = k.curve([base, base+UP*.43*height, base+UP*height+lean], 7)
        p.rod(stem, np.linspace(.013, .006, 7), ["a7a04e", "63693b", "c6a567"][i], "wood", 5)
        if i == 0:
            end = stem[-1]
            p.rod([end-UP*.24, end-UP*.212, end-UP*.077, end-UP*.06],
                  [.014, .042, .039, .015], "864729", "cloth")
        elif i == 2:
            for a in range(7):
                start = stem[-1]-UP*(.08+.017*a)
                p.rod([start, start+UP*.065+radial(a*2.4)*.03, start+UP*.13+radial(a*2.4)*.08],
                      [.008, .016, .001], "e4c487", "cloth", 4)
        for q in range(6):
            a = q*2.4+j
            tip = radial(a)*rng.uniform(.24, .54)
            side = radial(a+np.pi/2)
            v = np.linspace(0, 1, 8)
            path = base + (v**1.8)[:, None]*(tip+lean*.6) + np.outer(v-.48*v**3, UP*height*rng.uniform(.76, 1.68))
            w = (.022 if i!=1 else .034)*(1-v**2)
            verts = np.stack([path-w[:, None]*side, path+UP*.009, path+w[:, None]*side], 1).reshape(-1, 3)
            uv = np.stack(np.meshgrid([0, .04, .08], v), -1)
            faces = k.grid(3, len(v))
            normals = k.normals(verts, faces)
            tint = rgb(rng.choice([["94a144", "748239", "c9aa57"], ["668342", "798c3c", "4f7144"],
                                   ["a88542", "ceb665", "a19d55"]][i]))
            tone = np.outer(np.repeat(.38+.61*v, 3), tint)
            for sign in [1, -1]:
                p.parts["wood"].add(verts, sign*normals, uv, faces[:, ::sign], tone)


def coral(p, i):
    rng = p.rng
    p.rock([0, 0, .06], [.61, .46, .22], "787367")
    p.scatter(.58, .48, colour="b19b7c", size=.12)
    if i == 2:
        # Funnel mouths have a pale lip, dark throat and an actual inner wall.
        for j in range(12):
            at = radial(2.4*j)*np.sqrt(j)*.162
            h = rng.uniform(.45, .95) * (1-.036*j)
            r = rng.uniform(.083, .136)
            c = rng.choice(["e49652", "c76541", "b35748"])
            p.turned(at, [(.075, .04), (r*.68, h*.44), (r, h), (r*.72, h), (r*.5, h-.13), (0, h-.18)], c, "coral", 15)
            p.ring(at+UP*h, r*.90, .015, "ffcc91", "coral")
            p.bead(at+UP*(h-.096), [r*.59, r*.59, .018], "502735", "coral")
        return

    def grow(start, direction, length, radius, depth):
        end = start+direction*length
        mid = (start+end)*.5+rng.normal(0, length*.06, 3)
        tone = rgb(("c24839" if i==0 else "cc724b") if depth else ("ff8c65" if i==0 else "efba88"))
        p.rod([start, mid, end], [radius*1.12, radius*.92, radius*.73], tone, "coral", 7)
        if not depth:
            p.bead(end, radius*.82, "ffcb96", "coral", 3)
            return
        for sign in [-1, 1]:
            split = np.array([sign, rng.uniform(-.24, .24), .21]) if i==0 else radial(rng.uniform(0, TAU))
            d = k.unit(direction*.8 + split*rng.uniform(.3, .67) + UP*.23)
            grow(end-direction*.015, d, length*rng.uniform(.71, .91), radius*.73, depth-1)

    for j in range(5 if i==0 else 10):
        d = np.array([j*.5-1, .10*np.sin(j), 1.3-.17*abs(j-2)]) if i==0 else radial(2.4*j)+UP*rng.uniform(.47, 2.)
        grow(k.unit(d)*.16+UP*.025, k.unit(d), .33 if not i else .24, .052 if not i else .067, 4 if not i else 3)


def ice(p, i):
    rng = p.rng
    def shard(base, w, d, height, lean, tilt):
        low, high = [], []
        for j in range(8):
            rim = radial(2*np.pi*j/8+tilt)*[w, d, 0]*rng.uniform(.86, 1.10)
            low.append(base+rim-UP*.04)
            high.append(base+rim*rng.uniform(.48, .98)+lean+UP*height*rng.uniform(.76, 1.10))
        def glaze(v, normals):
            t = np.clip(v[:, 2]/height + .23*normals[:, 2], 0, 1)[:, None]
            return rgb("34748a")*(1-t) + rgb("d2eef5")*t
        p.hull(low+high, glaze, "ice")
        p.hull(high + [q+UP*.04 for q in high], "ebf8ff", "ice")
    if i == 0:
        shard(np.zeros(3), 1.28, .96, .39, np.array([.03, .04, 0]), .15)
    elif i == 1:
        for j in range(10):
            d = radial(j*2.4)
            shard(d*.23, .23, .27, 1.84-j*.137, d*(.2+.06*j), j*.98)
    else:
        for j in range(5):
            shard(np.array([.46*(j-2), .18*np.cos(j), 0]), .38, .56,
                  [.73, 1.17, 1.36, 1.02, .61][j], np.array([.14, -.12, 0]), j*.37)
    for j in range(24):
        d = radial(j*2.4)
        r = rng.uniform(.066, .18)
        offset = d*[1.22 if i!=1 else .82, .84, 0]*rng.uniform(.66, 1.24)
        p.rock(offset+UP*r*.53, [r*1.31, r, r*.77],
               rng.choice(["9dcdd8", "d8edf4", "76adc2"]), "ice", 10)
