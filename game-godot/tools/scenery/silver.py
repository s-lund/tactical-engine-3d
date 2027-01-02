"""Burnt settlement and mine furniture. Use only one courier bag per site."""
import numpy as np

from craft import rgb


def fused_footing(p):
    for j, cuts in enumerate([(-2.21, -1.34, -.22, .76, 1.48, 2.21),
                              (-2.21, -1.81, -.85, .32, 1.12, 2.21),
                              (-2.16, -1.32, -.12, .78)]):
        for x, end in zip(cuts, cuts[1:]):
            p.block(((x+end)/2, .032, .177+j*.342), (end-x-.008, 1.216-j*.161, .35),
                    p.rng.choice(["685955", "736865", "584e4c", "8b7464"]), edge=.061, wear=.027)
    # Glass is a thin, uneven skin over the fireward face of the foundations.
    for x, end, high, y in [(-2.141, -1.32, 1.029, -.317), (-1.285, -.14, 1.028, -.317),
                            (-.107, .744, 1.031, -.318), (.822, 1.088, .68, -.357),
                            (1.14, 2.084, .683, -.357)]:
        # Islands of vitrified stone in the joints, broken up by char and grit.
        for i in range(15):
            a = p.rng.uniform(x+.074, end-.074)
            w = min(p.rng.uniform(.058, .26), a-x, end-a)
            tint = p.rng.choice(["475554", "365154", "433833", "344145", "5a726b", "7c897c"])
            p.rock([a, y+.054, high-.022], [w, .168, .083], tint, "ice", count=13)
            if i%2:
                p.rock([a, y+.003, high-.074], [w*.813, .039, .129], tint, "ice", count=10)
        for i in range(10):
            a = p.rng.uniform(x, end)
            p.rock([a, y-.043, high-.036], [.043, .03, .049],
                   p.rng.choice(["c1b78a", "97bca8", "6e8079"]), "ice", count=10)
    for x, z, length, angle in [(-1.61, 1.179, .92, .17), (.42, 1.19, 2.16, .182)]:
        p.timber((x, .12, z), (length, .291, .269), "392b29", angles=(0, angle, 0), wear=.023)
    for x, h in [(-1.42, 1.82), (-1.09, 1.46)]:
        p.timber((x, .33, (h+.99)/2), (.266, .255, h-.99), "392b28", angles=(0, .13, 0), wear=.02)
        for i in range(8):
            pos = np.array([x+p.rng.uniform(-.05, .15), p.rng.uniform(.23, .42), h-.084])
            p.rod([pos, pos+[.04, 0, p.rng.uniform(.12, .34)]], [.039, .002], "554037", "wood", 4)
    for i in range(26):
        p.rock([p.rng.uniform(-1.99, 2.), -.491, .044], [.138, .12, .116],
               p.rng.choice(["443c3a", "615352", "8a7a65"]), count=9)


def wrecked_tub(p):
    # A low wheelbase and a broken wagon end, spilling ore on one side.
    for y in (-.43, .43):
        for x in (-.91, .195):
            p.rod([(x, y-.087, .309), (x, y+.087, .309)], .31, "544641", "iron", 14)
            p.rod([(x, y-.123, .309), (x, y+.123, .309)], .114, "af6837", "iron", 8)
            for s in (-1, 1):
                p.bead([x, y+s*.122, .309], [.054, .019, .054], "342f30")
                p.ring(np.array([x, y+s*.082, .309]), .251, .027, "98623d", vertical=True)
        for i in range(4):
            length = 1.845 if y > 0 else 1.681-.179*i
            p.timber((-1.216+length/2, y*(.889+.082*i), .692+i*.186),
                     (length, .102, .183), rgb("946044")*p.rng.uniform(.75, 1.16), wear=.009)
        for x in (-1.132, -.334, .489):
            if y < 0 and x > 0: continue
            p.block((x, y*1.126, .94), (.121, .062, .844), "624b3d", "iron",
                    angles=(-np.sign(y)*.187, 0, 0))
            for z in (.68, .99, 1.208):
                p.bead([x, y*1.224+np.sign(y)*(z-.94)*.183, z], .033, "cb9456")
    p.timber((-.314, 0, .545), (1.972, .82, .17), "57392a")
    for i in range(4):
        p.timber((-1.194-i*.032, 0, .694+i*.186), (.097, .792+i*.061, .175), "8d6447")
    for i in range(3):
        p.timber((.68+.168*i, -.075, .49-.135*i), (.242, 1.08, .134), "ab7654", angles=(0, .67, .11))
    for i in range(76):
        x = p.rng.uniform(-1.06, 1.235)
        y = p.rng.uniform(-.336, .331)
        h = max(.109, min(1.302, .975-x*.742)-.61*abs(y))
        r = p.rng.uniform(.088, .192)
        p.rock([x, y, h+p.rng.uniform(-.052, .08)], [r, r, r*.927],
               p.rng.choice(["686772", "504946", "938980", "5a5755", "a09688"]), count=12)


def _ridge(p):
    # A single dipping bed, exposed in steps where the miners cut the face.
    # Shared faults carry through from the foot of the cut to the crest.
    joints = [-17.2, -15.1, -12.4, -10.7, -7.6, -5.3, -3.4, -1.65,
              .6, 2.87, 4.12, 6.93, 8.6, 11.6, 13.41, 15.58, 17.68]
    crest = [.62, 2.34, 2.7, 3.78, 4.26, 4.73, 4.35, 5.26,
             5.02, 4.08, 4.62, 4.12, 3.76, 2.73, 3.13, 1.48, .47]
    for i, (x, end) in enumerate(zip(joints, joints[1:])):
        near = -1.76 if x >= -1.65 and end <= 2.87 else p.rng.uniform(-2.87, -2.12)
        for bottom, top, shade in [
                (-.015, .326, "514949"), (.303, .394, "846e5b"),
                (.371, .71, "695b54"), (.681, 1., "665d5a")]:
            pts = []
            for side, h, direction in [(x, crest[i], -1), (end, crest[i+1], 1)]:
                for t in (bottom, top):
                    dx = .37*t+direction*.109
                    z = h*t
                    y = near+1.32*t+.58*t**4
                    pts.extend([(side+dx, y+.424, z*.93), (side+dx, 2.02, z*.88),
                                (side+dx-direction*.428, y+p.rng.uniform(-.305, .054), z),
                                (side+dx-direction*.44, 3.241-t*.93, z*.74)])
            mid = (x+end)/2
            height = (crest[i]+crest[i+1])/2
            pts.extend([(mid, near+bottom*1.41-.37, height*(bottom+.09)),
                        (mid+.14, near+top*2.35, height*top+.11),
                        (mid-.13, .78, height*top+p.rng.uniform(.04, .52))])
            p.hull(pts, rgb(shade)*p.rng.uniform(.87, 1.19), "strata")
            # Long sediment bands traversing the cut, broken by each fault.
            uv = p.parts["strata"].U[-1]
            uv *= [.21, .71]
            uv[:, 1] += .066*uv[:, 0]+p.rng.uniform(-.17, .17)
        if abs((x+end)/2) < 3.:
            continue
        for _ in range(18):
            r = p.rng.uniform(.081, .422)
            p.rock([p.rng.uniform(x, end), near-p.rng.uniform(-.21, .29), r*.62],
                   [r*1.41, r, r], p.rng.choice(["6d615e", "584d48", "8f7764"]), count=12)

    # Two sloping slag heaps left beside the haul way. The smaller
    # fragments lie on the exposed surface of each dark cinder bed.
    for x, width, h in [(-6.19, 3.28, 1.64), (5.16, 2.81, 1.22)]:
        base = np.array([x, -2.243, -.076])
        pts = [base+[0, 0, h]]
        for j in range(12):
            t = j*np.pi/6
            pts.append(base+[width*np.cos(t), 1.16*np.sin(t), 0])
        p.hull(pts, "393336", "strata")
        for _ in range(142):
            t = p.rng.uniform(np.pi, 2*np.pi)
            r = p.rng.uniform(.13, 1.01)
            size = p.rng.uniform(.098, .297)
            pos = base+[width*r*np.cos(t), 1.16*r*np.sin(t), h*(1-r)+.124]
            p.rock(pos, [size*1.3, size*.89, size],
                   p.rng.choice(["474046", "584e50", "77635b", "393638"]), "strata", count=10)


def blocked_adit(p):
    for x, h in [(-2.19, 2.93), (-1.37, 3.63), (-.34, 3.94), (.8, 3.61), (1.92, 3.15), (2.43, 2.14)]:
        r = min(.976, 2.958-abs(x))
        p.rock([x, .58, h/2-.014], [r, .905, h*.539], p.rng.choice(["70605c", "514844", "615b58"]), count=42)
    for side in (-1, 1):
        for y in (.22, -.84):
            p.timber((side*1.47, y, 1.284), (.33, .351, 2.584), "714536", angles=(0, -side*.083, 0))
            p.timber((side*1.15, y, 2.263), (.212, .29, .913), "9c6039", angles=(0, -side*.71, 0))
        p.timber((side*1.386, -.36, 2.74), (.311, 1.85, .214), "634431")
    p.timber((0, -.875, 2.692), (3.882, .435, .35), "9a6040", wear=.023)
    for x in (-1.44, 1.47):
        p.block((x, -.882, 2.691), (.247, .529, .407), "604b44", "iron")
        for z in (2.604, 2.787):
            p.bead([x, -1.159, z], .049, "c88746")
    for i in range(37):
        x, y = p.rng.uniform(-1.223, 1.21), p.rng.uniform(-.88, .056)
        z = max(.522, p.rng.uniform(.4, 2.17)-.71*abs(x)+y*.6)
        p.rock([x, y, z], [.64, .524, .637], p.rng.choice(["746454", "534c45", "8a796b"]), count=19)
    for i in range(4):
        p.timber((-.34, -.962, .743+i*.352), (2.466, .093, .229), "845538", angles=(0, -.349, 0), wear=.018)
    # The courier's shoulder strap is caught on the outer face of one post.
    p.rod([(1.55, -1.163, .492), (1.424, -1.098, .899), (1.512, -.922, 1.04),
           (1.713, -.974, .855), (1.952, -1.139, .458)], .038, "924226", "cloth")
    p.block((1.732, -1.127, .265), (.692, .323, .542), "933716", "cloth", .084, angles=(0, .153, 0))
    p.block((1.732, -1.29, .375), (.627, .057, .287), "cd6528", "cloth", angles=(0, .153, 0))
    for side in (-1, 1):
        p.hull([(1.73, -1.326, .359), (1.74, -1.326, .43), (1.748+side*.185, -1.33, .489),
                (1.74+side*.096, -1.353, .364)], "2d2726", "iron")
    p.bead([1.729, -1.334, .279], [.06, .033, .063], "e8ac48", "bronze")
    # Seat the timber set and bag in front of the exposed rock.
    for mesh in p.parts.values():
        for vertices in mesh.V:
            vertices[:, 1] -= 2.16
    _ridge(p)
