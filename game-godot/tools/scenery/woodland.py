"""New silhouettes with the same bark and leaf atlases as the workshop trees."""
import numpy as np
from craft import UP, SHOP, TAU, rgb, radial, k
from glb import Glb
import trees
import bushes


def foliage(p, source):
    src = Glb(SHOP / "library/scenery" / source / (source+".glb"))
    wood, leaves = k.Mesh(), k.Mesh()
    for name in ("bark", "leaves"):
        mat = next(m for m in src.j["materials"] if m["name"] == name)
        for group, slot in [(mat["pbrMetallicRoughness"], "baseColorTexture"), (mat, "normalTexture")]:
            if slot in group:
                ref = group[slot]
                image = src.j["images"][src.j["textures"][ref["index"]]["source"]]
                ref.update(p.model.w.picture(src.view(image["bufferView"]), image["mimeType"], name+slot))
        p.model.w.j["materials"].append(mat)
    cells = np.array([[x/4, y/4, .25, .25] for y in range(4) for x in range(4)])
    return wood, leaves, cells


def tree(p, i):
    wood, leaves, cells = foliage(p, ["oak_tree", "birch_tree", "pine_tree"][i])
    rng = p.rng
    def branch(a, b, r, thin=.019, bend=.14):
        return trees.limb(wood, a, b, r, thin, rng, bend=bend, n=10, sides=9, uv=(1, 1.3))
    radius = [.52, .18, .19][i]
    for j in range(9):
        d = radial(2.4*j)
        k.tube(wood, [UP*.42, d*radius*.86+UP*.13, d*radius*1.78-UP*.04],
               [radius*.36, radius*.32, .03], 8, (1, 1.4))
    puffs = []
    if i == 0:
        k.tube(wood, k.curve([[0, 0, -.05], [.12, 0, .66], [-.08, .05, 1.45], [0, 0, 1.94]], 16),
               np.interp(np.linspace(0, 1, 16), [0, .31, .76, 1], [.64, .41, .40, .54]), 27, (2, .75),
               shape=lambda th, n: 1+.08*np.cos(th*7+n*.18))
        for j in range(12):
            d = radial(j*2.4)
            end = d*rng.uniform(1.36, 2.12)+UP*rng.uniform(2.51, 3.25)
            main = branch(UP*1.61, end, .176, .046)
            for sign in [-1, 1]:
                tip = end+radial(j*2.4+sign*1.27)*.62+UP*rng.uniform(-.19, .49)
                branch(main[6], tip, .082)
                puffs.append([*tip, rng.uniform(.56, .87)])
        for j in range(9):
            tip = radial(j*2.4)*.79+UP*rng.uniform(3.21, 3.97)
            branch(UP*1.79, tip, .119)
            puffs.append([*tip, .79])
        trees.foliage(leaves, rng, np.array(puffs), cells, .54, [0, 0, 2.65], 118, dark=.27)
    elif i == 1:
        for side in [-1, 1]:
            end = np.array([side*.81, -.12*side, 5.94 if side==1 else 4.65])
            trunk = k.curve([[0, 0, -.05], [.24*side, .12*side, 1.34], [.71*side, 0, 3.54], end], 23)
            k.tube(wood, trunk, np.linspace(.153, .022, len(trunk)), 14, (1, .84))
            for j in range(23):
                f = j/23
                a = j*2.4
                d = radial(a)
                d[0] *= .73
                start = trunk[9+int(f*12)]
                tip = start + d*(1.26-.68*f)+UP*(.89-.46*f)
                limb = branch(start, tip, .045, .008, .08)
                puffs.append([*tip, rng.uniform(.34, .55)])
                for n in range(2):
                    twig = tip + radial(a+.73*n)*.25 - UP*rng.uniform(.34, .78)
                    branch(limb[8], twig, .013, .003)
                    puffs.append([*twig, .25])
        trees.foliage(leaves, rng, np.array(puffs), cells, .45, [0, 0, 3.5], 114, low=-.96, flat=1.09)
        leaves.C = [c*[1., .74, .40] for c in leaves.C]
    else:
        trunk = k.curve([[0, 0, -.05], [.04, -.11, 1.48], [-.48, 0, 2.67], [-.61, 0, 4], [-1.17, 0, 5.63]], 31)
        k.tube(wood, trunk, np.linspace(.201, .016, len(trunk)), 15, (1, 1))
        for j in range(94):
            f = j/94
            d = radial(j*2.4)
            start = trunk[8+int(f*23)]
            length = (.97-.66*d[0])*(1-f)**.62+.23
            tip = start + d*length+UP*(.2-.17*length)
            limb = branch(start, tip, .047, .007, .08)
            for q in range(3, 10):
                for sign in [-1, 1]:
                    at = limb[q]+radial(j*2.4+sign*1.23)*.12
                    k.cards(leaves, at[None], k.unit(d+UP)[None], [.58-.28*f], cells[[rng.integers(16)]],
                            turn=np.array([rng.uniform(-.65, .65)]), colour=np.full((1, 3), .50+.04*q), lift=.22)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def shrub(p, i):
    rng = p.rng
    if i == 2:
        for j in range(14):
            d = radial(j*2.4)
            start = d*.134-UP*.024
            end = d*rng.uniform(.21, .71)+UP*rng.uniform(.34, 1.31)
            limb = trees.limb(p.parts["wood"], start, end, .048, .012, rng, colour=rgb("584436"))
            for k1 in range(3, 8):
                tip = limb[k1]+radial(j+k1*1.6)*rng.uniform(.09, .24)+UP*.19
                twig = trees.limb(p.parts["wood"], limb[k1], tip, .015, .003, rng, colour=rgb("715747"), n=5)
                p.rod([twig[3], tip+UP*.12+d*.05], [.008, .001], "392d2a", "wood", 4)
        p.scatter(.44, .44, colour="483a36")
        return
    wood, leaves, cells = foliage(p, ["round_shrub", "thorny_hedge"][i])
    puffs = []
    for j in range(24):
        d = radial(j*2.4)
        tip = d*rng.uniform(.24, .58)*([1.62, .55, 1] if i else [1, 1, 1])+UP*rng.uniform(.31, .76)
        puffs.append([*tip, .34])
        trees.limb(wood, tip*.20-UP*.17, tip, .023, .009, rng, uv=(1, 4))
        if i:
            end = tip+d*.37+UP*rng.uniform(.12, .48)
            vine = trees.limb(wood, tip, end, .017, .004, rng, bend=.28)
            bushes.thorns(wood, vine, .009, rng, long=.055)
    trees.foliage(leaves, rng, np.array(puffs), cells, .28, [0, 0, .21], 430, low=-.81, dark=.36)
    if not i:
        for q in rng.choice(leaves.n//5, 65, replace=False):
            at = leaves.V[0][q*5+4]
            for j in range(4):
                p.bead(at+radial(j*2.4)*.029, .029, "c03f24", "coral", 3)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))


def stone(p, i):
    def outcrop(pos, radii, seed, tint, slope=0):
        v, _, faces = k.blob(34)
        a = np.sign(v)*abs(v)**.58
        a += v*(.14*k.fbm(a*1.96, 4, seed))[:, None]
        a[:, 0] += slope*a[:, 2]
        points = a*radii+pos
        points[:, 2] = np.maximum(points[:, 2], -.042)
        n = k.normals(points, faces)
        moss = k.smooth(k.fbm(points*3, 4, seed)+n[:, 2]*.75, .24 if i==1 else .77, 1.38)[:, None]
        c = rgb(tint)*.71*(1-moss)+rgb("61743a")*moss
        c *= (1+.24*k.noise(points*4.32, 13))[:, None]
        # A spherical UV unwrap would pinch the stone grain at the crown.
        # Keep normals smooth across the three planar projections.
        a, b, d = points[faces].transpose(1, 0, 2)
        axis = np.argmax(abs(np.cross(b-a, d-a)), axis=1)
        for j in range(3):
            ids, ix = np.unique(faces[axis == j], return_inverse=True)
            uv = np.delete(points[ids], j, axis=1) / .68
            p.parts["stone"].add(points[ids], n[ids], uv, ix.reshape(-1, 3), c[ids])
    if i == 0:
        outcrop([-.52, .06, .82], [.79, 1.01, 1.00], 52, "888589", -.19)
        outcrop([.68, -.15, .55], [.64, 1., .77], 83, "8c877f", .22)
    elif i == 1:
        outcrop([-.11, 0, .24], [.54, .49, .37], 12, "999782")
        outcrop([.36, -.23, .13], [.32, .29, .23], 14, "8f8976")
    else:
        outcrop([-.18, 0, 1.18], [.32, .38, 1.49], 5, "888786", -.32)
        outcrop([.22, .03, .86], [.25, .33, 1.17], 7, "8c8987", .34)
    p.scatter(1.27 if i==0 else .58, 1.09 if i==0 else .49, 37, size=.14)
