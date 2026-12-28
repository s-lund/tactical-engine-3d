"""Mining tools, mill stores and lights for the second review."""
import numpy as np
from craft import UP, TAU, rgb, radial, goods, k
from masonry import arch


def tool_crate(p):
    for i in range(5):
        p.timber([0, (i-2)*.14, .037], [1.12, .133, .08], "815c37")
    for s in [-1, 1]:
        for j in range(3):
            z = .125+.179*j
            p.timber([0, s*.331, z], [1.12, .061, .147], "a07043")
            p.timber([s*.523, 0, z], [.061, .598, .147], "91613f")
        for t in [-1, 1]:
            p.timber([s*.456, t*.247, .295], [.098, .103, .593], "b38a5e")
            p.block([s*.473, t*.37, .294], [.075, .037, .547], "575049", "iron")
            for z in [.126, .306, .485]:
                p.bead([s*.473, t*.391, z], .021, "b5935f", "bronze")
        p.timber([s*.52, 0, .577], [.09, .701, .091], "af8652")
        p.rod([[s*.574, y, z] for y, z in [(-.143, .46), (-.112, .33), (0, .29), (.112, .33), (.143, .46)]],
              .024, "c4a16d", "cloth")
    # Two tools braced against opposite sides. Forged pick and sledge with steel end caps.
    for s in [-1, 1]:
        hub = np.array([s*.40, s*.13, .942-.117*s])
        p.rod([[-s*.075, s*.13, .091], hub, hub+UP*.078], [.036, .029, .034], "cda16b", "wood", 10)
        p.block(hub, [.159, .104, .129], "48433e", "iron", angles=(0, s*.21, 0))
        if s == -1:
            for t in [-1, 1]:
                p.rod([hub, hub+[t*.136, 0, .008], hub+[t*.25, 0, -.021], hub+[t*.379, 0, -.095]],
                      [.056, .044, .031, .005], "888481", "iron", 6)
        else:
            p.block(hub, [.366, .147, .146], "707071", "iron", angles=(0, .21, 0))
            for t in [-1, 1]:
                p.block(hub+[.158*t, 0, -.034*t], [.048, .157, .155], "a19992", "iron", angles=(0, .21, 0))
    for j in range(6):
        p.ring([-.05, -.099, .12+.049*j], .169, .027, "cca769", "cloth")


def cart_spoil(p):
    # A wheel and broken axle in a heap of shale. A vein of exposed copper on one side.
    for j in range(166):
        d = np.sqrt(j/166)
        pt = radial(j*2.4)*[1.04, .69, 0]*d+UP*.69*(1-d**1.62)
        r = p.rng.uniform(.093, .25)*(1.26-.55*d)
        c = p.rng.choice(["4c4a4b", "5a5650", "736965", "87817c"])
        p.rock(pt, [1.13*r, r, .84*r], c, count=13)
        if pt[0] > .18 and pt[1] < -.23 and j%2:
            p.rock(pt+UP*.74*r, [.74*r, r*.49, r*.38], "a66839" if j%3 else "6d9281", "bronze")
    hub = np.array([-.31, -.34, .78])
    for radius, thick, mat, tint in [(.401, .055, "wood", "9e693e"), (.46, .023, "iron", "7c7472")]:
        p.ring(hub, radius, thick, tint, mat, True)
    for j in range(9):
        d = radial(j*TAU/9)[[0, 2, 1]]
        p.rod([hub, hub+d*.245, hub+d*.402], [.039, .026, .033], "9c7248", "wood")
        p.bead(hub+d*.419+[0, -.053, 0], .019, "484443")
    p.rod([hub+[0, .672, 0], hub+[0, -.102, 0]], .094, "886345", "wood", 12)
    p.rod([hub+[0, -.064, 0], hub+[0, -.116, 0]], .116, "625957", "iron", 14)
    p.timber([.314, .115, .742], [1.36, .141, .11], "71503d", angles=(.21, .342, -.43))
    p.scatter(1.11, .77, 69, size=.14)


def mill_door(p):
    # Paired leaves following the crown of the stone arch.
    arch(p, [0, 0, 1.65], .874, 1.145, .48, "938979", 13)
    for s in [-1, 1]:
        for j in range(6):
            p.block([s*1.01, 0, j*.275+.135], [.273, .478, .274], "80786b", wear=.011)
            x = s*(j+.5)*.145
            h = 1.66+np.sqrt(.874**2-x*x)
            p.timber([x, 0, h/2], [.14, .174, h], p.rng.choice(["8e5732", "7c492e", "97643b"]))
        for t in [-1, 1]:
            for z in [.33, 1.67]:
                p.block([.51*s, .106*t, z], [.72, .048, .121], "514b47", "iron")
                for i in range(5):
                    p.bead([(.21+.144*i)*s, .136*t, z], .024, "b39865", "bronze")
            p.block([.049*s, t*.11, 1.219], [.077, .046, 2.45], "63574b", "iron")
            p.ring([.19*s, t*.20, .894], .097, .019, "c69d60", "bronze", True)
            p.bead([.19*s, t*.154, .987], [.046, .069, .046], "9c7744", "bronze")
            # The wheel separates at the centre seam.
            for j in range(6):
                arc = np.linspace((j-3)*TAU/12+.039, (j-2)*TAU/12-.039, 9)
                pts = [[s*.372*np.cos(a), t*.145, 1.51+.372*np.sin(a)] for a in arc]
                p.rod(pts, .028, "b3864e", "bronze")
                p.rod([[s*.036, t*.145, 1.51], pts[4]], .018, "ad8451", "bronze")
    p.scatter(1.13, .328, 38, size=.077)


def harvest_sacks(p):
    # Plump cloth, folded mouth and a mound of grain. The wooden measure rests in it.
    for x, y, h, r in [(-.214, .116, .91, .259), (.247, -.105, .671, .217)]:
        at = np.array([x, y, 0])
        base = len(p.parts["cloth"].V)
        p.turned(at, [(0, 0), (.76*r, 0), (.96*r, .067), (r*1.05, .34*h), (.92*r, .69*h),
                      (.86*r, .88*h), (r, .85*h), (.93*r, .983*h), (.87*r, h), (.79*r, .99*h),
                      (.76*r, .71*h)], "c7a375", "cloth", 56)
        mesh = p.parts["cloth"]
        for i in range(base, len(mesh.V)):
            v = mesh.V[i]
            q = v-at
            a = np.arctan2(q[:, 1], q[:, 0])
            waviness = np.cos(a*7+v[:, 2]*6)+.58*np.sin(11*a)
            v[:, :2] += q[:, :2]*(.029*waviness*(.66+v[:, 2]/h))[:, None]
            v[:, 2] += .023*np.sin(4*a)*(v[:, 2]/h)**3
        p.bead(at+UP*(h-.066), [.87*r, .87*r, .082], "b78d41", "wood", 12)
        for j in range(260):
            d = np.sqrt(j/260)
            pt = at+radial(2.4*j)*(.796*r*d)+UP*(h-.067+.082*np.sqrt(1-(d*.91)**2))
            p.bead(pt, [.014, .009, .008], p.rng.choice(["d29b4a", "efc675", "c49a5e"]), "wood", 2)
    p.turned([-.29, .11, .89], [(.075, .0), (.085, .092), (.075, .095), (.066, .014), (0, .014)],
             "926239", "wood", 15)
    p.rod([[-.22, .11, .959], [.054, .147, 1.055]], [.017, .024], "af7950", "wood")
    for j in range(82):
        p.bead(p.rng.normal([-.121, -.294, .008], [.107, .063, .004]), [.014, .009, .007], "dcad5b", "wood", 2)


def cage(p, base):
    p.turned(base, [(0, 0), (.126, 0), (.151, .029), (.151, .061), (.13, .083), (0, .083)], "896234", "bronze")
    p.turned(base, [(0, .382), (.187, .382), (.186, .411), (.134, .426),
                    (.103, .497), (.06, .532), (.055, .568), (0, .57)], "876143", "bronze", 12)
    for z, r in [(.053, .154), (.233, .173), (.403, .185), (.52, .081)]:
        p.ring(base+UP*z, r, .011, "ce9b52", "bronze")
    for j in range(8):
        d = radial(TAU*j/8)
        line = [base+d*r+UP*z for r, z in [(.116, .056), (.17, .228), (.133, .393)]]
        p.rod(k.curve(line, 12), .012, "68544b")
        p.bead(line[1], .021, "cba563", "bronze")
    p.turned(base, [(.067, .082), (.067, .154), (.057, .163), (.0, .163)], "e7cb99", "cloth")
    p.rod([base+UP*z+radial(z*19)*.016 for z in [.157, .205, .251, .333]],
          [.028, .054, .037, .001], "ffd88e", "flame", 10)
    p.ring(base+UP*.647, .093, .014, "aa8750", "bronze", True)
    p.model.light = [float(base[0]), float(base[2]+.245), float(-base[1])]


def votive_lantern(p):
    cage(p, UP*.002)


def wayside_post(p):
    x = -.293
    p.block([x, 0, .133], [.59, .54, .299], "797469", wear=.019)
    p.block([x, 0, .312], [.421, .419, .116], "948d80")
    p.timber([x, 0, 1.39], [.178, .178, 2.14], "704929")
    p.timber([.071, 0, 2.133], [1.28, .169, .142], "95683e")
    p.timber([-.044, 0, 1.856], [.69, .113, .118], "875f34", angles=(0, -.785, 0))
    for z in [.395, .667, 1.589, 2.269]:
        p.block([x, 0, z], [.198, .199, .085], "676263", "iron")
    for t in [-1, 1]:
        for a in [x, .208, .582]:
            p.bead([a, t*.087, 2.133], .031, "b78c50", "bronze")
    p.turned([x, 0, 2.42], [(.151, .0), (.155, .04), (.0, .225)], "a67842", "bronze", 4)
    chain = len(p.parts["iron"].C)
    for i in range(4):
        goods.link(p.parts["iron"], [.529, 0, 2.057-.058*i], .078, .049, .01, TAU*i/4)
    for c in p.parts["iron"].C[chain:]:
        c *= rgb("746662")
    cage(p, np.array([.529, 0, 1.139]))
    p.scatter(.441, .28, 16, size=.069)
