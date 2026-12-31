"""Snow-free river and coastal vegetation, clay dens and washed-up freight."""
import numpy as np

from craft import UP, TAU, k, radial, rgb
from woodland import foliage, trees, bushes
from wilds import trunk
from stores import crate


def rednut_tree(p):
    """High fork and exposed roots. Keep the low limbs inside a two-cell base."""
    wood, leaves, cells = foliage(p, "oak_tree")
    stem = trunk(wood, [[0, 0, -.05], [.12, 0, .9], [-.2, .06, 1.8], [-.05, 0, 2.8],
                        [.65, -.1, 3.75], [.84, .15, 4.65]], .39)
    crowns = []
    for i in range(16):
        d = radial(i*2.4)
        start = stem[12+i]
        tip = d*(1.71-i*.047) + UP*(3.25+.094*i+p.rng.uniform(-.3, .32))
        limb = trees.limb(wood, start, tip, .18-i*.007, .03, p.rng, n=14, sides=10, start=UP+d*.6)
        crowns.append([*tip, p.rng.uniform(.66, .97)])
        for s in (-1, 1):
            end = limb[9]+radial(i*2.4+1.23*s)*.56+UP*p.rng.uniform(.3, 1.07)
            trees.limb(wood, limb[7], end, .074, .008, p.rng)
            crowns.append([*end, p.rng.uniform(.45, .73)])
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .51, UP*4, 161, flat=.82)
    for i, v in enumerate(leaves.V):
        f = .5+.5*np.sin(v[:, 0]*1.7+v[:, 2]*2.4+v[:, 1]*1.33)
        leaves.C[i] = leaves.C[i]*np.stack([3.45+.7*f, .046+.18*f, .28+.3*f], 1)
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))
    for j in range(24):
        pos = radial(j*2.4)*p.rng.uniform(.44, 1.12)
        p.bead(pos+UP*.04, [.054, .05, .06], "a0431f", "wood", 3)
        p.bead(pos+UP*.077, [.046, .044, .019], "deb678", "wood", 3)


def flood_log(p):
    """A water-stripped snag with torn fibres and a splayed root ball."""
    wood, _, _ = foliage(p, "oak_tree")
    centre = k.curve([[-1.53, 0, .46], [-1.03, .04, .42], [.28, .01, .35],
                      [1.35, -.11, .26], [1.86, -.09, .25]], 25)
    k.tube(wood, centre, np.linspace(.54, .24, 25), 27, (2, .92),
           shape=lambda a, i: 1+.08*np.sin(a*7+i*.16), cap=False)
    for j in range(13):
        d = radial(j*2.4)[[2, 0, 1]]
        a = centre[0]+d*.28
        tip = centre[0]+d*[0, .58, .78]+[-p.rng.uniform(.29, .60), 0, .12]
        tip[2] = max(.03, tip[2])
        elbow = (a+tip)*.5+UP*.19
        k.tube(wood, [a+[.21, 0, 0], a, elbow, tip], [.16, .15, .076, .014], 9)
        splinter = centre[-1]+d*.19
        p.rod([splinter-[.12, 0, 0], splinter, splinter+[p.rng.uniform(.09, .35), 0, .03]],
              [.063, .056, .005], "d5a261", "wood")
    for pos, sign in ((centre[-1], 1), (centre[0], -1)):
        p.bead(pos, [.057, .235 if sign > 0 else .44, .235 if sign > 0 else .44], "96623a", "wood", 9)
    for i, d in ((6, 1), (10, -1), (17, 1)):
        pt = centre[i]
        end = pt+[.48, d*.44, .75]
        trees.limb(wood, pt, end, .168, .083, p.rng, bend=.1)
        p.rod([end-UP*.05, end+[.067, .02, .112]], [.075, .018], "d6a467", "wood")
    for j in range(40):
        v = centre[p.rng.integers(3, 18)]
        p.rock(v+[0, p.rng.uniform(-.2,.2), v[2]*.94], [.17,.12,.08], "797b37", count=12)
    p.model.part("wood", (wood, 0))


def clay_den(p):
    """Irregular half rings form one continuous eroded tunnel, brow and backslope."""
    angle = np.linspace(0, np.pi, 33)
    rough = p.rng.uniform(.91, 1.09, len(angle))
    prev = None
    for depth, radius, height, colour in [
        (.64,.01,.01,"160e0a"), (.48,.69,.51,"211511"), (.08,.94,.71,"402520"),
        (-.65,1.04,.83,"603223"), (-1.02,1.13,.91,"89452c"), (-1.04,1.35,1.12,"bd7043"),
        (-.78,1.89,1.43,"be7047"), (-.31,2.38,1.61,"b26337"), (.39,2.66,1.54,"a96239"),
        (.94,2.41,1.26,"965633"), (1.36,2.18,.61,"89472b"), (1.58,1.76,.013,"76452d")]:
        rr = rough*p.rng.uniform(.965, 1.035, len(angle))
        ring = np.c_[radius*np.cos(angle)*rr, depth+.122*np.cos(angle*5),
                     height*np.sin(angle)*rr-.045]
        if prev is not None:
            for a,b,c,d in zip(prev, prev[1:], ring[1:], ring):
                shade = rgb(colour)*p.rng.uniform(.84, 1.15)
                p.face("stone", [a,d,c], shade)
                p.face("stone", [a,c,b], shade)
        prev = ring
    # A dark lip leads down into the bank. Avoid a level path through the den.
    p.bead([0,-.39,.012], [.95,.50,.042], "261613","stone",12)
    for s in (-1, 1):
        for j in range(32):
            x = p.rng.uniform(1.16, 2.52)
            pos = [s*x, p.rng.uniform(-1.38, -.46), .042]
            p.rock(pos, p.rng.uniform(.06, .25, 3), p.rng.choice(["a75c38","814326","ca8751"]))
        for j in range(3):
            x = s*p.rng.uniform(.42,1.72)
            z = 1.62-.187*x*x
            tip = [x+p.rng.uniform(-.31,.31),-1.11,z-p.rng.uniform(.58,.93)]
            root = k.curve([[x,.34,z-.36], [x+.11,-.16,z], [x,-.77,z-.22],
                            [x+.08*s,-1.05,z-.46],tip],20)
            p.rod(root,np.linspace(.079,.007,20),"59402a","wood")
            for i in (9,12,16):
                end = root[i]+[p.rng.uniform(-.26,.26),-.085,-p.rng.uniform(.13,.41)]
                trees.limb(p.parts["wood"],root[i],end,.024,.002,p.rng,colour=rgb("795539"))
    for i in range(38):
        x = p.rng.uniform(-1.92,1.92)
        p.rock([x,p.rng.uniform(-.38,.46),1.5-.177*x*x],[.28,.25,.143],
               p.rng.choice(["95502c","a56138","875334","78713a"]))


def blackthorn(p):
    """A wild two-square thicket, with pale tusk scars and blue-black sloes."""
    wood, leaves, cells = foliage(p, "thorny_hedge")
    crowns = []
    for j in range(27):
        x = p.rng.uniform(-1.15, 1.15)
        root = np.array([x, p.rng.uniform(-.22, .22), -.045])
        end = np.array([np.clip(x+p.rng.uniform(-.68,.68), -1.17, 1.17),
                        p.rng.uniform(-.31,.31), p.rng.uniform(.69, 1.41)])
        cane = trees.limb(wood, root, end, .049, .008, p.rng, bend=.14)
        crowns.extend([[*end,.31], [*cane[4],.34]])
        for i in (4,7):
            tip = cane[i] + [p.rng.uniform(-.2,.2), (-1)**j*.22, .38]
            twig = trees.limb(wood, cane[i], tip, .023,.004, p.rng)
            bushes.thorns(wood, twig, .013, p.rng, long=.105)
            if j%3 == 0:
                for t in range(4):
                    p.bead(twig[4]+radial(t*2.4)*.03, .037, "44436a", "coral", 3)
    trees.foliage(leaves, p.rng, np.array(crowns), cells, .31, UP*.74, 461, flat=.87)
    leaves.C = [c*[.63,.8,.69] for c in leaves.C]
    for j in range(12):
        x = p.rng.uniform(-1.15,1.12)
        v = trees.limb(wood,[x,0,.61],[x+.26*(-1)**j,p.rng.uniform(-.52,.52),p.rng.uniform(1.33,1.94)],
                       .038,.006,p.rng,bend=.26)
        bushes.thorns(wood,v,.018,p.rng,long=.158)
        for i in (5,7):
            twig = trees.limb(wood,v[i],v[i]+[-.32,.08,.23],.017,.003,p.rng)
            bushes.thorns(wood,twig,.011,p.rng,long=.13)
    # Fit the whole thicket inside its 3 m by 1.5 m strip, even at the tips.
    for mesh in (wood, leaves, *p.parts.values()):
        for v in mesh.V:
            v[:, :2] = np.clip(v[:, :2], [-1.47,-.72], [1.47,.72])
    p.model.part("wood", (wood, 0)).part("leaves", (leaves, 1))
    p.rod([[-1,-.38,-.04],[-.79,-.49,.33],[-.51,-.47,.5],[-.29,-.26,.94]],
          [.109,.103,.08,.019],"49342a","wood")
    for j in range(3):
        p.rod([[-.87,-.545,.24+j*.065],[-.56,-.535,.32+j*.065]], [.019,.006],"d1a878","wood")


def abrams_freight(p):
    """One closed chest. A burnt A over a wave is a conjectural merchant's mark."""
    crate(p, 0)
    for z, y in ((.462, -.567), (.93, 0)):
        def point(x, h):
            return [x, y if y else h, z+h if y else z]
        p.timber(point(0,0), [.59,.041,.53] if y else [.59,.53,.041], "c89c64")
        for line in [[(-.15,-.11),(0,.187),(.15,-.11)], [(-.09,-.012),(.09,-.012)],
                     [(-.21,-.16),(-.11,-.13),(.02,-.17),(.13,-.13),(.21,-.15)]]:
            p.rod([np.array(point(x,h))+([0,-.021,0] if y else [0,0,.021]) for x,h in line],
                  .019,"301d13","wood")
