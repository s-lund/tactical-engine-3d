"""Third collection. The abandoned chapel and the Hollowbeck burial ground."""
import numpy as np
from craft import UP, TAU, rgb, radial, k
from masonry import emblem, voussoir


def shrine_headstone(p):
    p.block([0, 0, .079], [1.052, .682, .183], "757667", wear=.014)
    p.block([0, 0, .274], [.841, .49, .228], "9c9983", wear=.009)
    p.block([0, .094, .775], [.78, .254, .82], "717162")
    p.block([0, -.036, .796], [.544, .052, .717], "53554f")
    for s in [-1, 1]:
        p.turned([s*.323, -.181, .387],
                 [(.095, .0), (.095, .062), (.063, .1), (.061, .663), (.096, .7), (.096, .774)],
                 "ada994", sides=12)
        p.block([s*.239, 0, 1.365], [.642, .645, .123], "979582",
                angles=(0, s*.55, 0), wear=.007)
        p.block([s*.24, 0, 1.433], [.672, .688, .054], "686e68", angles=(0, s*.55, 0))
    p.hull([[x, y, z] for x, z in [(-.451, 1.16), (.451, 1.16), (0, 1.464)]
            for y in [-.26, .26]], "9f9e89")
    p.block([0, 0, 1.159], [1.01, .599, .113], "b4aa8e")
    emblem(p, 0, -.071, .87, .185, "bcaa73")
    emblem(p, 0, .226, .862, .157, "aea992")
    p.block([0, -.251, .268], [.558, .047, .157], "777568")
    for z, w in [(.247, .252), (.293, .389)]:
        p.block([0, -.279, z], [w, .016, .016], "45473b", edge=.003)
    for x, h in [(-.106, .218), (.011, .134), (.126, .177)]:
        p.turned([x, -.153, .382], [(.051, 0), (.047, h), (.033, h-.021), (0, h-.024)], "efce99", "cloth")
        p.rod([[x, -.153, .352+h], [x+.009, -.153, .406+h]], .005, "453526", "wood")
    p.scatter(.533, .353, size=.071)


def archive_shelves(p):
    # Mortised bookcase. Separate bindings, gilt bosses and rolled deeds in a divided bay.
    for x in [-.837, .837]:
        p.timber([x, 0, 1.025], [.112, .493, 2.062], "765033")
        for z in [.171, 1.85]:
            p.block([x, -.25, z], [.101, .025, .172], "855d36", "bronze")
            p.bead([x, -.276, z], .024, "c8994c", "bronze")
    for j in range(10):
        p.timber([(j-4.5)*.156, .204, 1.052], [.152, .064, 1.938], "563824")
    for j, z in enumerate([.132, .58, 1.046, 1.508, 1.992]):
        broad = j in (0, 4)
        p.timber([0, 0, z], [1.93 if broad else 1.587, .556 if broad else .48, .082], "94643b")
        p.timber([0, -.272 if broad else -.234, z-.035], [1.882 if broad else 1.569, .037, .033], "ba8752")
    for x in [-.261, .261]:
        p.timber([x, 0, .355], [.042, .446, .384], "825330")
    for j in range(18):
        x = -.659+.524*(j//6)+.135*(j%3)
        z = .248+.137*((j//3)%2)
        y = p.rng.uniform(-.305, -.217)
        p.rod([[x, .175, z], [x, y, z]], .062, "debb80", "cloth", 15)
        p.rod([[x, y-.018, z], [x, y-.03, z]], .025, "876742", "wood", 10)
        p.ring([x, y-.018, z], .047, .005, "ae8854", "cloth", True)
    for i, z in enumerate([.618, 1.084, 1.546]):
        x = -.768
        while x < (.17 if i == 1 else .672):
            w = p.rng.uniform(.064, .127)
            h = p.rng.uniform(.261, .374)
            y = p.rng.uniform(-.245, -.167)
            tone = p.rng.choice(["793326", "5a432f", "365753", "974932", "474444", "9c703a"])
            p.block([x+w*.5, y+.139, z+h*.5], [w-.004, .287, h], tone, "cloth", edge=.008)
            p.block([x+w*.5, y+.154, z+h], [w-.02, .254, .007], "cfb383", "cloth")
            for k1 in [.061, h-.063, h-.088]:
                p.block([x+w*.5, y-.006, z+k1], [w-.013, .011, .011], "b19157", "bronze")
            x += w
    for j in range(3):
        p.timber([.473-.025*j, -.051, 1.128+.081*j], [.397, .292, .078], "714533")
        p.block([.473-.025*j, -.199, 1.128+.081*j], [.382, .01, .041], "dbbd87", "cloth")


def fractured_pillar(p):
    p.block([0, 0, .118], [1.187, 1.187, .26], "868675", wear=.018)
    p.turned(UP*.241, [(.578, 0), (.578, .124), (.467, .147), (.442, .239), (.372, .261)],
             "aba58f", sides=16)
    for z in [.421, .492]:
        p.ring(UP*z, .422, .047, "aaa38b", "stone")
    # Continue each flute up to the same fracture line on the broken top.
    def drum(at, axis, length, fracture):
        u = np.array([0., 1., 0.])
        v = np.cross(axis, u)
        a = np.linspace(0, TAU, 97)
        r = .373-.028*np.cos(12*a)
        height = length + fracture*(.313*np.sin(a)+.21*np.cos(a)+.084*np.sin(7*a)+.02*np.sin(27*a))
        edge = at + np.outer(r*np.cos(a), u)+np.outer(r*np.sin(a), v)
        top = edge+np.outer(height, axis)
        for i in range(len(a)-1):
            p.face("stone", [edge[i], edge[i+1], top[i+1], top[i]], "aaa690")
            p.face("stone", [top[i], top[i+1], at+axis*length], "ccbf9f")
            p.face("stone", [edge[i+1], edge[i], at], "888776")
    drum(UP*.479, UP, 1.537, 1.)
    drum(np.array([-.489, -.98, .356]), k.unit([1., .079, 0]), 1.072, .348)
    for j in range(23):
        d = radial(2.4*j)
        p.rock(d*.726+UP*.078, [.153, .116, .11], "958d75", count=12)
    p.scatter(.914, .921, size=.114)


# Joints measured from the centre of the lancet. Shorter upper courses leave a broken edge.
WALL = [
    (-1.84, -1.12, -.382, .361, 1.123, 1.853),
    (-1.806, -1.471, -.742, 0, .746, 1.455, 1.802),
    (-1.798, -1.124, -.546, .546, 1.103, 1.804),
    (-1.71, -1.382, -.854, -.546, .546, .854, 1.393, 1.742),
    (-1.681, -1.111, -.546, .546, 1.122, 1.64),
    (-1.57, -.854, -.546, .546, .854, 1.491),
    (-1.322, -.546, .546, 1.188),
]


def lancet_wall(p):
    for j, course in enumerate(WALL):
        for a, b in zip(course, course[1:]):
            if j >= 2 and a < 0 < b:
                continue
            is_jamb = j >= 2 and (abs(a) == .546 or abs(b) == .546)
            tint = rgb("b3aa91" if is_jamb else "898778")*p.rng.uniform(.78, 1.14)
            p.block([(a+b)/2, 0, j*.286+.136], [b-a-.007, .693 if is_jamb else .607, .284],
                    tint, edge=.025, wear=.013)
    # A two-centred arch. Wedges meet along the vertical axis at the crown.
    spring = .286*7
    for s in [-1, 1]:
        for j in range(6):
            outline = []
            for t, r in [(j, 1.075), (j, 1.404), (j+1, 1.404), (j+1, 1.075)]:
                angle = np.arccos(.53/r)*t/6
                outline.append((s*(r*np.cos(angle)-.53), spring+r*np.sin(angle)))
            p.hull([[x, y, z] for x, z in outline for y in [-.339, .339]],
                   rgb("aeaa91")*p.rng.uniform(.79, 1.13))
        p.block([s*.673, 0, spring], [.468, .771, .127], "c2b59b")
        # Paired narrow lights and an open circular eye above the mullion.
        for j in range(9):
            voussoir(p, [s*.27, 0, 1.955], .204, .288, j*np.pi/9, (j+1)*np.pi/9, .245, "a19d83")
    p.turned(UP*.587, [(.127, 0), (.126, .135), (.071, .182), (.066, 1.227), (.121, 1.274),
                       (.121, 1.39)], "9d9985", sides=10)
    p.block([0, 0, .591], [1.389, .8, .119], "bfb197")
    for j in range(24):
        voussoir(p, [0, 0, 2.425], .184, .264, j*TAU/24, (j+1)*TAU/24, .24, "aaa28d")
    for s in [-1, 1]:
        p.block([s*1.028, 0, spring+.142], [.304, .583, .283], "867f70", wear=.022)
        for j in range(8):
            p.rock([s*p.rng.uniform(1.301, 1.924), p.rng.uniform(-.582, .582), .099],
                   [.245, .186, .156], "898472")
    p.scatter(1.84, .603, 51, size=.151)


def vault_door(p):
    # A circular iron hatch seated in a thick segmented stone surround.
    hub = UP*1.282
    p.block([0, 0, .109], [2.786, .879, .24], "797264", wear=.014)
    for s in [-1, 1]:
        p.block([s*1.094, 0, .386], [.517, .726, .331], "938878", wear=.014)
        p.hull([[s*x, y, z] for x, z in [(.664, .522), (1.322, .486), (1.322, 1.28), (1., 1.28)]
                for y in [-.294, .294]], "7e7567")
    for j in range(16):
        voussoir(p, hub, .982, 1.348, j*TAU/16+.004, (j+1)*TAU/16-.004, .612,
                  rgb("8e8676")*p.rng.uniform(.71, 1.116))
    k.tube(p.parts["iron"], [hub+[0, .129, 0], hub+[0, -.129, 0]], .989, 48, colour=rgb("565353"), cap=False)
    for s in [-1, 1]:
        p.face("iron", [hub+radial(-s*j*TAU/48)[[0, 2, 1]]*.989+[0, s*.129, 0] for j in range(48)], "544d48")
        at = hub+[0, .165*s, 0]
        for j in range(12):
            x = (j-5.5)*.16
            z = np.sqrt(.96**2-x*x)
            p.block(at+[x, 0, 0], [.156, .108, z*2], "545456", "iron", edge=.012)
        for r, c in [(.941, "936438"), (.821, "8c6438"), (.493, "796544")]:
            p.ring(at+[0, s*.073, 0], r, .047, c, "bronze", True)
        for j in range(22):
            d = radial(j*TAU/22)[[0, 2, 1]]
            p.bead(at+d*.879+[0, .077*s, 0], .033, "c69953", "bronze")
        for j in range(6):
            d = radial(j*TAU/6)[[0, 2, 1]]
            p.rod([at+d*.28+[0, s*.111, 0], at+d*.86+[0, s*.111, 0]], .054, "89847a")
        p.bead(at+[0, s*.167, 0], [.329, .13, .329], "835634", "bronze", 12)
        p.ring(at+[0, s*.309, 0], .268, .029, "bb904e", "bronze", True)
        p.bead(at+[0, s*.297, 0], .112, "c69953", "bronze")
        for j in range(4):
            d = radial(j*TAU/4+.785)[[0, 2, 1]]
            p.rod([at+[0, s*.314, 0], at+d*.383+[0, s*.314, 0]], .027, "ad7e46", "bronze")
    p.scatter(1.297, .435, size=.115)
